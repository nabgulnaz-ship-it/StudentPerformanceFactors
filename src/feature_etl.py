"""
Feature Store ETL (БЛОК 4, п. 4.1)
raw данные -> feature engineering -> запись в offline-хранилище (PostgreSQL)

Запуск:  python feature_etl.py
Ожидает: Postgres (схема raw) ИЛИ CSV в папке data/ (fallback)
Зависимости: pip install pandas sqlalchemy psycopg2-binary
"""

import os
import pandas as pd
from sqlalchemy import create_engine, text

# ------------------- Настройки подключения -------------------
DB_USER = os.getenv("PG_USER", "postgres")
DB_PASS = os.getenv("PG_PASS", "12345")
DB_HOST = os.getenv("PG_HOST", "localhost")
DB_PORT = os.getenv("PG_PORT", "5432")
DB_NAME = os.getenv("PG_DB", "Student Performance Factors")
CSV_FALLBACK = os.getenv("CSV_PATH", os.path.join("data", "StudentPerformanceFactors.csv"))

OWNER_EMAIL = "nabgulnaz@gmail.com"   

# ------------------- Реестр признаков (metadata) -------------------
FEATURE_REGISTRY = [
    ("study_hours_per_week",   "Часы занятий студента в неделю (из raw: Hours_Studied)", "Hours_Studied", "NUMERIC"),
    ("attendance_ratio",       "Посещаемость, нормированная к 1", "Attendance / 100", "NUMERIC"),
    ("sleep_balance",          "Баланс сна: часы сна относительно нормы 8", "Sleep_Hours / 8", "NUMERIC"),
    ("previous_score_norm",    "Прошлый балл, нормированный к 1", "Previous_Scores / 100", "NUMERIC"),
    ("parental_support_score", "Семейная поддержка: вовлечённость родителей + мотивация (1-3)", "(Parental_Involvement + Motivation_Level) / 2", "NUMERIC"),
    ("resource_access_score",  "Доступ к ресурсам: учебные ресурсы + интернет (1-3)", "(Access_to_Resources + Internet_Access) / 2", "NUMERIC"),
    ("tutoring_intensity",     "Интенсивность занятий с репетитором, нормированная на максимум", "Tutoring_Sessions / max", "NUMERIC"),
    ("effort_index",           "Эффективная нагрузка: часы занятий * посещаемость", "Hours_Studied * Attendance / 100", "NUMERIC"),
    ("risk_score",             "Композитный риск-скор: посещаемость 0.35, прошлый балл 0.25, поддержка 0.2, ресурсы 0.2", "weighted sum", "NUMERIC"),
    ("at_risk_flag",           "Флаг зоны риска: risk_score > 0.45", "risk_score > 0.45", "SMALLINT"),
]


def get_engine():
    return create_engine(
        f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )


def load_raw() -> pd.DataFrame:
    """Читает raw-слой из Postgres; если недоступен - CSV из data/."""
    try:
        engine = get_engine()
        df = pd.read_sql(
            text("SELECT * FROM raw.student_performance"), engine
        )
        print(f"Источник: Postgres raw.student_performance, строк: {len(df)}")
        return df
    except Exception as exc:
        print(f"Postgres недоступен ({type(exc).__name__}), fallback на CSV: {CSV_FALLBACK}")
        df = pd.read_csv(CSV_FALLBACK)
        print(f"Источник: CSV, строк: {len(df)}")
        return df


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Детерминированный расчёт признаков: одинаковый вход -> одинаковый выход."""
    out = pd.DataFrame(index=df.index)
    out["student_id"] = ["stu_" + str(i).zfill(6) for i in range(len(df))]

    out["study_hours_per_week"] = df["hours_studied"].astype(float)
    out["attendance_ratio"] = (df["attendance"] / 100).round(4)
    out["sleep_balance"] = (df["sleep_hours"] / 8).round(4)
    out["previous_score_norm"] = (df["previous_scores"] / 100).round(4)

    pi = df["parental_involvement"].map({"Low": 1, "Medium": 2, "High": 3})
    mo = df["motivation_level"].map({"Low": 1, "Medium": 2, "High": 3})
    out["parental_support_score"] = ((pi + mo) / 2).round(3)

    ac = df["access_to_resources"].map({"Low": 1, "Medium": 2, "High": 3})
    inet = (df["internet_access"] == "Yes").astype(int)
    out["resource_access_score"] = ((ac + inet) / 2).round(3)

    max_tutor = max(float(df["tutoring_sessions"].max()), 1.0)
    out["tutoring_intensity"] = (df["tutoring_sessions"] / max_tutor).round(4)
    out["effort_index"] = (df["hours_studied"] * df["attendance"] / 100).round(3)

    risk = (
        (1 - out["attendance_ratio"]) * 0.35
        + (1 - out["previous_score_norm"]) * 0.25
        + ((3 - out["parental_support_score"]) / 2) * 0.20
        + ((3 - out["resource_access_score"]) / 2) * 0.20
    )
    out["risk_score"] = risk.round(4)
    out["at_risk_flag"] = (out["risk_score"] > 0.45).astype(int)

    out["snapshot_date"] = pd.Timestamp.today().strftime("%Y-%m-%d")
    return out


def write_features(feat: pd.DataFrame, engine) -> int:
    """Запись в offline store: feature_store.student_features_v1 + аудит загрузки."""
    feat.to_sql(
        "student_features_v1", engine, schema="feature_store",
        if_exists="replace", index=False,
    )
    with engine.begin() as conn:
        conn.execute(text(
            "CREATE INDEX IF NOT EXISTS idx_sf_snapshot "
            "ON feature_store.student_features_v1 (snapshot_date)"
        ))
        conn.execute(text(
            "INSERT INTO feature_store.feature_load_log (rows_loaded, source_name, status) "
            "VALUES (:n, :src, :st)"
        ), {"n": int(len(feat)), "src": "feature_etl.py", "st": "OK"})
    return len(feat)


def register_features(engine) -> int:
    """Метаданные признаков -> feature_store.feature_registry."""
    reg_df = pd.DataFrame(
        FEATURE_REGISTRY, columns=["feature_name", "description", "formula_hint", "dtype"]
    )
    reg_df["feature_version"] = "v1"
    reg_df["owner_email"] = OWNER_EMAIL
    reg_df.to_sql(
        "feature_registry", engine, schema="feature_store",
        if_exists="replace", index=False,
    )
    return len(reg_df)


DDL = """
CREATE SCHEMA IF NOT EXISTS feature_store;
CREATE TABLE IF NOT EXISTS feature_store.feature_registry (
    feature_name TEXT PRIMARY KEY,
    feature_version TEXT NOT NULL DEFAULT 'v1',
    description TEXT,
    formula_hint TEXT,
    dtype TEXT,
    owner_email TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS feature_store.feature_load_log (
    load_id BIGSERIAL PRIMARY KEY,
    load_date TIMESTAMP NOT NULL DEFAULT NOW(),
    rows_loaded INTEGER,
    source_name TEXT,
    status TEXT
);
"""


def ensure_schema(engine):
    """Создаёт схему feature_store и служебные таблицы, если их ещё нет."""
    with engine.begin() as conn:
        conn.execute(text(DDL))


def main():
    engine = get_engine()
    ensure_schema(engine)
    df_raw = load_raw()
    feat = engineer_features(df_raw)

    if feat.isna().sum().sum() > 0:
        raise ValueError("NaN в признаках - проверьте качество raw-данных")

    n_rows = write_features(feat, engine)
    n_reg = register_features(engine)

    print(f"Записано признаков: {n_rows} строк x {len(feat.columns) - 2} признаков")
    print(f"Зарегистрировано в реестре: {n_reg} признаков")
    print("Offline store: feature_store.student_features_v1")
    print("Реестр:        feature_store.feature_registry")


if __name__ == "__main__":
    main()
