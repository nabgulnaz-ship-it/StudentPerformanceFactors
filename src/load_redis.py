# Загрузка признаков из PostgreSQL в Redis (online store)
import pandas as pd
import psycopg2
import redis

# --- Подключение к PostgreSQL (поправьте параметры под себя) ---
conn = psycopg2.connect(
    host="localhost",
    port=5432,
    dbname="Student Performance Factors",
    user="postgres",
    password="12345",
)

# Читаем витрину признаков
df = pd.read_sql("SELECT * FROM feature_store.student_features_v1", conn)
conn.close()
print(f"Прочитано строк: {len(df)}")

# --- Подключение к Redis ---
r = redis.Redis(host="localhost", port=6379, decode_responses=True)
r.ping()

# Список признаков (числовые колонки витрины)
features = [
    "study_hours_per_week", "attendance_ratio", "sleep_balance",
    "previous_score_norm", "parental_support_score", "resource_access_score",
    "tutoring_intensity", "effort_index", "risk_score", "at_risk_flag",
    "country_education_index",
]

# Один pipeline = один пакет команд, так быстрее
pipe = r.pipeline()
for _, row in df.iterrows():
    key = f"features:{row['student_id']}"
    for f in features:
        pipe.hset(key, f, str(row[f]))
    pipe.expire(key, 3600)  # ключ живёт 1 час — онлайн-данные не копятся вечно
pipe.execute()

print(f"Загружено студентов: {len(df)}")
print("Ключей в Redis:", r.dbsize())
