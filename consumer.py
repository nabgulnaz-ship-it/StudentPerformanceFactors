"""consumer.py — приём признаков из Kafka, запись в Postgres (offline) и Redis (online)."""
import json
import os
from datetime import date

import psycopg2
import redis
from kafka import KafkaConsumer

BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "kafka:29092").split(",")
TOPIC = "student-features"
GROUP_ID = "feature-consumers"

PG = dict(
    host=os.getenv("PG_HOST", "postgres"),
    port=5432,
    dbname=os.getenv("PG_DB", "Student Performance Factors"),
    user="postgres",
    password="12345",
)

r = redis.Redis(host=os.getenv("REDIS_HOST", "redis"), port=6379, decode_responses=True)

consumer = KafkaConsumer(
    TOPIC,
    bootstrap_servers=BOOTSTRAP,
    group_id=GROUP_ID,
    enable_auto_commit=False,
    auto_offset_reset="earliest",
    value_deserializer=lambda b: json.loads(b.decode("utf-8")),
)

conn = psycopg2.connect(**PG)
conn.autocommit = False

processed = 0
for msg in consumer:
    data = msg.value
    try:
        student_id = data["student_id"]
        features = data["features"]
        snapshot_date = date.today().isoformat()

        with conn.cursor() as cur:
            for feature_name, feature_value in features.items():
                cur.execute(
                    """
                    INSERT INTO feature_store.feature_history
                         (student_id, snapshot_date, feature_name, feature_value)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (student_id, snapshot_date, feature_name)
                    DO UPDATE SET feature_value = EXCLUDED.feature_value
                    """,
                    (student_id, snapshot_date, feature_name, str(feature_value)),
                )
        conn.commit()

        # online-хранилище: последний снимок признаков студента
        r.hset(f"student:{student_id}:features", mapping={
            name: str(value) for name, value in features.items()
        })
        r.expire(f"student:{student_id}:features", 60 * 60 * 24 * 7)  # TTL 7 дней

        processed += 1
        print(f"[partition={msg.partition}] {student_id} записан в PG и Redis (offset={msg.offset})")
    except Exception as e:
        conn.rollback()
        print("Ошибка записи, offset не зафиксирован:", e)
