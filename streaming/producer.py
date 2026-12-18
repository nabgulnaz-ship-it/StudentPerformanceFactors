"""Kafka Producer: отправка записей из БД в топик student-events.

Маршрутизация по ключу (id студента), асинхронная отправка с колбэками,
повторные попытки (retries) настраиваются на уровне продюсера.
"""
import json
import logging
import time

import pandas as pd
from kafka import KafkaProducer
from sqlalchemy import create_engine

from src.utils.config import get_db_url, get_kafka_bootstrap

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("producer")

TOPIC = "student-events"


def create_producer() -> KafkaProducer:
    return KafkaProducer(
        bootstrap_servers=get_kafka_bootstrap(),
        value_serializer=lambda v: json.dumps(v, ensure_ascii=False).encode("utf-8"),
        key_serializer=lambda k: str(k).encode("utf-8"),
        retries=5, acks="all", linger_ms=10,
    )


def stream_from_db(limit: int = 1000):
    engine = create_engine(get_db_url())
    df = pd.read_sql(
        f"SELECT id, hours_studied, attendance, exam_score FROM features.student_performance LIMIT {limit}",
        engine)
    producer = create_producer()
    for _, row in df.iterrows():
        msg = row.to_dict()
        producer.send(TOPIC, key=int(row["id"]), value=msg).add_errback(
            lambda e: logger.error("Ошибка отправки: %s", e))
    producer.flush()
    logger.info("Отправлено сообщений: %d", len(df))


if __name__ == "__main__":
    stream_from_db()
