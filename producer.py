"""producer.py — отправка признаков студентов из Postgres в Kafka."""
import json
import os

import pandas as pd
import psycopg2
from kafka import KafkaProducer

BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "kafka:29092").split(",")
TOPIC = "student-features"

PG = dict(
    host=os.getenv("PG_HOST", "postgres"),
    port=5432,
    dbname=os.getenv("PG_DB", "Student Performance Factors"),
    user="postgres",
    password="12345",
)

producer = KafkaProducer(
    bootstrap_servers=BOOTSTRAP,
    acks="all",       # подтверждение от всех реплик
    retries=5,        # повтор при сетевых сбоях
    value_serializer=lambda v: json.dumps(v).encode("utf-8"),
)

conn = psycopg2.connect(**PG)
df = pd.read_sql("SELECT * FROM enriched.student_features", conn)
print(f"Прочитано строк из БД: {len(df)}")

sent = 0
for _, row in df.iterrows():
    msg = {
        "student_id": f"stu_{int(row['id']):06d}",
        "features": {
            c: float(row[c]) for c in df.columns
            if c not in ("id", "exam_score", "at_risk_label")
        },
    }
    producer.send(TOPIC, key=msg["student_id"].encode(), value=msg)
    sent += 1

producer.flush()
print(f"Отправлено сообщений: {sent}")
