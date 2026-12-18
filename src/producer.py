# -*- coding: utf-8 -*-
"""
Producer: имитирует поток событий о студентах.

Читает записи из витрины enriched.student_features и отправляет их по одной
в топик student_events Kafka. В реальной системе здесь стоял бы внешний
источник (приложение, IoT, формы), в учебном проекте роль источника играет
уже готовая витрина — это честно проговаривается на защите.

Запуск:  python streaming/producer.py
"""
import json
import os
import sys

import pandas as pd
from dotenv import load_dotenv
from kafka import KafkaProducer
from sqlalchemy import create_engine

load_dotenv()

DB_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5433/student_performance",
)
BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "localhost:9092")
TOPIC = "student_events"
CHUNK = 500


def main() -> None:
    print(f"[producer] Брокер: {BOOTSTRAP}, топик: {TOPIC}")

    producer = KafkaProducer(
        bootstrap_servers=BOOTSTRAP,
        acks="all",  # ждём подтверждение от всех реплик (у нас одна) — at-least-once
        value_serializer=lambda v: json.dumps(v, ensure_ascii=False).encode("utf-8"),
    )

    engine = create_engine(DB_URL)
    sent = 0
    # читаем витрину порциями — не держим весь датасет в памяти
    for chunk in pd.read_sql_table(
        "student_features", engine, schema="enriched", chunksize=CHUNK
    ):
        # NaN -> None, чтобы JSON был валидным
        chunk = chunk.astype(object).where(pd.notnull(chunk), None)
        for record in chunk.to_dict(orient="records"):
            producer.send(TOPIC, record)
            sent += 1
        print(f"[producer] отправлено: {sent}")

    producer.flush()
    producer.close()
    print(f"[producer] Готово. Всего отправлено {sent} событий в топик {TOPIC}")


if __name__ == "__main__":
    sys.exit(main())
