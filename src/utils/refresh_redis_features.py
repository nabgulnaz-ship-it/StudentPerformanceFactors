"""Перезаписывает online-хранилище Redis признаками из offline-витрины
enriched.student_features — теми же, на которых обучались модели."""

import pandas as pd
import psycopg2
import redis

MODEL_FEATURES = [
    "hours_studied", "attendance", "previous_scores", "tutoring_sessions",
    "parental_involvement_ord", "teacher_quality_ord", "family_income_ord",
    "study_efficiency",
]

PG = dict(host="localhost", port=5432,
          dbname="Student Performance Factors",
          user="postgres", password="12345")

r = redis.Redis(host="localhost", port=6379, decode_responses=True)

conn = psycopg2.connect(**PG)
df = pd.read_sql("SELECT * FROM enriched.student_features", conn)
print("Колонки:", list(df.columns))

missing = [c for c in MODEL_FEATURES if c not in df.columns]
if missing:
    raise SystemExit(f"В витрине нет колонок: {missing}")

pipe = r.pipeline()
for _, row in df.iterrows():
    sid = f"features:stu_{int(row['id']):06d}"   # id -> stu_000001
    pipe.delete(sid)                             # старый хэш с чужими полями
    pipe.hset(sid, mapping={c: float(row[c]) for c in MODEL_FEATURES})
pipe.execute()

print(f"Перезаписано хэшей: {len(df)}")
print("Пример ключа:", f"features:stu_{int(df['id'].iloc[0]):06d}")
