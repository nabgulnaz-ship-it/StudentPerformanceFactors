"""
Материализация признаков: offline (Postgres) -> online (Redis), п. 4.1

Запуск:    python materialize_online.py
Режимы:    обычный (нужен Redis) и --dry-run (проверка без Redis)
Зависимости: pip install redis pandas sqlalchemy psycopg2-binary
"""

import os
import sys
import json
import pandas as pd
from sqlalchemy import create_engine, text

DB_USER = os.getenv("PG_USER", "student")
DB_PASS = os.getenv("PG_PASS", "student")
DB_HOST = os.getenv("PG_HOST", "localhost")
DB_PORT = os.getenv("PG_PORT", "5432")
DB_NAME = os.getenv("PG_DB", "student_performance")

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))
FEATURE_TTL = int(os.getenv("FEATURE_TTL", str(60 * 60)))  # TTL 1 час

ONLINE_KEY_PREFIX = "feat:"          # ключ в Redis: feat:<student_id>
FEATURE_COLUMNS = [
    "study_hours_per_week", "attendance_ratio", "sleep_balance",
    "previous_score_norm", "parental_support_score", "resource_access_score",
    "tutoring_intensity", "effort_index", "risk_score", "at_risk_flag",
    "country_education_index",
]


def load_latest_snapshot() -> pd.DataFrame:
    """Читает последний срез признаков из offline store."""
    engine = create_engine(
        f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )
    with engine.connect() as conn:
        latest = conn.execute(
            text("SELECT MAX(snapshot_date) FROM feature_store.student_features_v1")
        ).scalar()
        if latest is None:
            raise RuntimeError("Offline store пуст - сначала запустите feature_etl.py")
        df = pd.read_sql(
            text("SELECT * FROM feature_store.student_features_v1 WHERE snapshot_date = :d"),
            conn, params={"d": latest},
        )
    print(f"Считан срез {latest}: {len(df)} строк")
    return df


def row_to_hash(row: pd.Series) -> dict:
    """Строка признаков -> hash-поля для Redis (float -> строка)."""
    values = {}
    for col in FEATURE_COLUMNS:
        if col in row.index and pd.notna(row[col]):
            values[col] = str(row[col])
    values["snapshot_date"] = str(row.get("snapshot_date", ""))
    return values


def materialize(df: pd.DataFrame) -> int:
    import redis
    r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=REDIS_DB, decode_responses=True)
    r.ping()

    pipe = r.pipeline()
    for _, row in df.iterrows():
        key = ONLINE_KEY_PREFIX + str(row["student_id"])
        values = row_to_hash(row)
        pipe.hset(key, mapping=values)
        pipe.expire(key, FEATURE_TTL)
    pipe.execute()

    print(f"Материализовано в Redis: {len(df)} студентов, ключ feat:<student_id>, TTL {FEATURE_TTL}s")
    return len(df)


def dry_run(df: pd.DataFrame) -> int:
    print("DRY-RUN (Redis не требуется). Пример записи, которая была бы в Redis:")
    for _, row in df.head(3).iterrows():
        print(f"  HSET {ONLINE_KEY_PREFIX}{row['student_id']} -> {json.dumps(row_to_hash(row), ensure_ascii=False)}")
    return len(df)


def main():
    df = load_latest_snapshot()
    if "--dry-run" in sys.argv:
        dry_run(df)
    else:
        try:
            materialize(df)
        except Exception as exc:
            print(f"Redis недоступен ({type(exc).__name__}: {exc}). "
                  f"Запустите с --dry-run или поднимите Redis: docker run -p 6379:6379 redis:7")


if __name__ == "__main__":
    main()
