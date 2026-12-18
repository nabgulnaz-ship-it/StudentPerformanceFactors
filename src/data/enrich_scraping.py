
"""
WebScraping-обогащение (Блок 4.1): признак parent_edu_salary_index.

Источник: roschart.ru — данные Росстата о средней зарплате по уровню образования
(выборочное обследование организаций, апрель соответствующего года).

Идея обогащения: в датасете StudentPerformanceFactors есть категориальный признак
Parental_Education_Level (High School / College / Postgraduate). Сайт парсится,
извлекается средняя зарплата по каждому уровню образования, нормируется на среднюю
по экономике и джойнится к студентам по уровню образования родителей.

Запуск:  python -m src.data.enrich_scraping
"""

import logging
import os
import re
from datetime import datetime, timezone

import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("enrich_scraping")

SOURCE_URL = "https://roschart.ru/blog/zarplata-i-uroven-obrazovaniya-v-rossii"
SOURCE_YEAR = 2025  # последняя строка таблицы в статье
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    )
}

# Мэппинг уровней из таблицы Росстата на значения Parental_Education_Level датасета
EDU_KEY_BY_COLUMN = {
    "Высшее": "postgraduate",
    "Среднее профессиональное": "college",
    "Среднее общее": "high_school",
}
COLUMN_ALL_WORKERS = "Все работники"


def fetch_page(timeout: int = 15) -> str:
    """Скачивает страницу-источник. Один запрос за запуск, вежливый User-Agent."""
    resp = requests.get(SOURCE_URL, headers=HEADERS, timeout=timeout)
    resp.raise_for_status()
    resp.encoding = resp.apparent_encoding
    return resp.text


def _clean_number(text: str) -> int:
    """'123 183' / '123\\xa0183' -> 123183."""
    return int(re.sub(r"[\s\xa0]", "", text))


def parse_salary_table(html: str) -> dict:
    """Достаёт из HTML-таблицы статьи зарплаты по уровню образования за SOURCE_YEAR.

    Возвращает словарь: {'Все работники': int, 'Высшее': int, 'Среднее профессиональное': int,
    'Среднее общее': int}.
    """
    try:
        from bs4 import BeautifulSoup
    except ImportError as exc:
        raise RuntimeError(
            "Не установлены beautifulsoup4/lxml. Выполните: "
            "pip install beautifulsoup4 lxml"
        ) from exc

    soup = BeautifulSoup(html, "lxml")

    # 1) находим таблицу по заголовкам колонок
    target_table = None
    for table in soup.find_all("table"):
        header_cells = [c.get_text(strip=True) for c in table.find_all("th")]
        if "Год" in header_cells and "Высшее" in header_cells and COLUMN_ALL_WORKERS in header_cells:
            target_table = table
            break
    if target_table is None:
        raise RuntimeError("Таблица 'Зарплата по уровню образования' не найдена — разметка сайта изменилась")

    # 2) индексы нужных колонок по заголовкам
    header_cells = [c.get_text(strip=True) for c in target_table.find_all("th")]
    col_idx = {name: i for i, name in enumerate(header_cells)}
    wanted = [COLUMN_ALL_WORKERS, *EDU_KEY_BY_COLUMN.keys()]

    # 3) строка нужного года
    for row in target_table.find_all("tr"):
        cells = [c.get_text(strip=True) for c in row.find_all(["td", "th"])]
        if cells and cells[0].strip() == str(SOURCE_YEAR):
            if len(cells) <= max(col_idx.values()):
                raise RuntimeError("Строка года короче заголовка таблицы")
            return {name: _clean_number(cells[col_idx[name]]) for name in wanted}

    raise RuntimeError(f"Строка {SOURCE_YEAR} года не найдена в таблице")


def build_enrichment(salary_by_level: dict) -> list:
    """Преобразует зарплаты в строки для БД: ключ датасета, зарплата, индекс к средней."""
    avg_all = salary_by_level[COLUMN_ALL_WORKERS]
    rows = []
    for column_name, salary in salary_by_level.items():
        if column_name == COLUMN_ALL_WORKERS:
            continue
        rows.append(
            {
                "education_key": EDU_KEY_BY_COLUMN[column_name],
                "level_name": column_name,
                "salary_rub": salary,
                "salary_index": round(salary / avg_all, 3),
                "source_year": SOURCE_YEAR,
                "source_url": SOURCE_URL,
            }
        )
    return rows


DDL = """
CREATE SCHEMA IF NOT EXISTS enriched;

CREATE TABLE IF NOT EXISTS enriched.parental_education_salary (
    education_key   VARCHAR(32) PRIMARY KEY,
    level_name      VARCHAR(64) NOT NULL,
    salary_rub      INTEGER NOT NULL,
    salary_index    NUMERIC(5,3) NOT NULL,
    source_year     INTEGER NOT NULL,
    source_url      TEXT NOT NULL,
    scraped_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
"""


def save_to_postgres(rows: list) -> None:
    """Записывает обогащение в Enriched Layer PostgreSQL (idempotent: upsert)."""
    try:
        import psycopg2
    except ImportError as exc:
        raise RuntimeError("Не установлен psycopg2. Выполните: pip install psycopg2-binary") from exc

    conn = psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "students"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
    )
    try:
        with conn.cursor() as cur:
            cur.execute(DDL)
            for r in rows:
                cur.execute(
                    """
                    INSERT INTO enriched.parental_education_salary
                        (education_key, level_name, salary_rub, salary_index,
                         source_year, source_url, scraped_at)
                    VALUES (%(education_key)s, %(level_name)s, %(salary_rub)s,
                            %(salary_index)s, %(source_year)s, %(source_url)s, now())
                    ON CONFLICT (education_key) DO UPDATE SET
                        salary_rub    = EXCLUDED.salary_rub,
                        salary_index  = EXCLUDED.salary_index,
                        source_year   = EXCLUDED.source_year,
                        source_url    = EXCLUDED.source_url,
                        scraped_at    = now();
                    """,
                    r,
                )
            # раскатываем признак в Features Layer
            cur.execute(
                """
                ALTER TABLE features.student_features
                    ADD COLUMN IF NOT EXISTS parent_edu_salary_index NUMERIC;

                UPDATE features.student_features f
                SET parent_edu_salary_index = s.salary_index
                FROM enriched.parental_education_salary s
                WHERE f.parental_education_level = s.education_key;
                """
            )
        conn.commit()
        log.info("Записано %d строк обогащения, признак раскатан в features.student_features", len(rows))
    finally:
        conn.close()


def get_parent_edu_salary_index(education_level: str) -> float:
    """Python API для чтения обогащения (Блок 4.1).

    education_level: 'high_school' | 'college' | 'postgraduate'.
    """
    import psycopg2  # локальный импорт, чтобы функция работала и без БД при импорте модуля

    conn = psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "students"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
    )
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT salary_index FROM enriched.parental_education_salary WHERE education_key = %s",
                (education_level,),
            )
            result = cur.fetchone()
    finally:
        conn.close()
    if result is None:
        raise ValueError(f"Нет обогащения для education_level={education_level!r}")
    return float(result[0])


def main() -> None:
    html = fetch_page()
    salary_by_level = parse_salary_table(html)
    log.info("Спарсено: %s", salary_by_level)
    rows = build_enrichment(salary_by_level)
    for r in rows:
        log.info("  %s (%s): %s руб., индекс %.3f",
                 r["level_name"], r["education_key"], r["salary_rub"], r["salary_index"])
    save_to_postgres(rows)


if __name__ == "__main__":
    main()
