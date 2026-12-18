import os
import pandas as pd
import requests
from bs4 import BeautifulSoup
from sqlalchemy import create_engine, text

WIKI_URL = "https://en.wikipedia.org/wiki/Education_Index"
DEFAULT_EDU_INDEX = 0.871          # Россия, данные ОЗП (fallback офлайн)
COUNTRY_NAME = "Russia"

DB_USER = os.getenv("PG_USER", "postgres")
DB_PASS = os.getenv("PG_PASS", "12345")
DB_HOST = os.getenv("PG_HOST", "localhost")
DB_PORT = os.getenv("PG_PORT", "5432")
DB_NAME = os.getenv("PG_DB", "Student Performance Factors")


def scrape_education_index() -> float:
    """Парсит Education Index для страны. Возвращает float или fallback."""
    headers = {"User-Agent": "Mozilla/5.0 (student-feature-store; educational project)"}
    try:
        resp = requests.get(WIKI_URL, headers=headers, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        # Ищем таблицу с индексами образования по странам
        for table in soup.find_all("table", class_="wikitable"):
            for row in table.find_all("tr"):
                cells = [c.get_text(strip=True) for c in row.find_all(["th", "td"])]
                if len(cells) >= 2 and COUNTRY_NAME.lower() in cells[0].lower():
                    # значение индекса - обычно второй числовой столбец
                    for cell in cells[1:]:
                        try:
                            return round(float(cell), 4)
                        except ValueError:
                            continue
        print(f"Строка для {COUNTRY_NAME} не найдена в таблицах - использую fallback")
    except Exception as exc:
        print(f"Сеть недоступна ({type(exc).__name__}) - использую fallback {DEFAULT_EDU_INDEX}")
    return DEFAULT_EDU_INDEX


def enrich(engine, edu_index: float) -> int:
    """Добавляет признак country_education_index всем строкам последнего среза."""
    with engine.begin() as conn:
        conn.execute(text("""
            ALTER TABLE feature_store.student_features_v1
            ADD COLUMN IF NOT EXISTS country_education_index NUMERIC(5, 4)
        """))
        res = conn.execute(text("""
            UPDATE feature_store.student_features_v1
            SET country_education_index = :v
            WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM feature_store.student_features_v1)
        """), {"v": edu_index})
        updated = res.rowcount

        # Обновляем реестр признаков
        conn.execute(text("""
            INSERT INTO feature_store.feature_registry
                (feature_name, feature_version, description, formula_hint, dtype, owner_email)
            VALUES ('country_education_index', 'v1',
                    :d, :f, 'NUMERIC', :o)
            ON CONFLICT (feature_name) DO UPDATE
            SET description = EXCLUDED.description,
                formula_hint = EXCLUDED.formula_hint
        """), {
            "d": f"Индекс образования страны студента (WebScraping: Wikipedia, {COUNTRY_NAME})",
            "f": f"scrape_education_index() = {edu_index}",
            "o": os.getenv("OWNER_EMAIL", "nabgulnaz@gmail.com"),
        })
    return updated


def main():
    engine = create_engine(
        f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )
    edu_index = scrape_education_index()
    print(f"Education Index ({COUNTRY_NAME}): {edu_index}")

    n = enrich(engine, edu_index)
    print(f"Обогащено строк: {n} (признак country_education_index)")
    print("Offline store обновлён. Для попадания в Redis перезапустите materialize_online.py")


if __name__ == "__main__":
    main()
