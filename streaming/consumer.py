"""Kafka Consumer: группа потребителей, ручная фиксация оффсета.

Атомарность: оффсет фиксируется ТОЛЬКО после успешной записи в хранилище.
При ошибке записи оффсет не коммитится и сообщение будет обработано повторно.
"""
import json
import logging
import time

from kafka import KafkaConsumer
from sqlalchemy import create_engine, text

from src.utils.config import get_db_url, get_kafka_bootstrap

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("consumer")

TOPIC = "student-events"
GROUP_ID = "ml-features-consumers"


def create_consumer() -> KafkaConsumer:
    return KafkaConsumer(
        TOPIC,
        bootstrap_servers=get_kafka_bootstrap(),
        group_id=GROUP_ID,
        auto_offset_reset="earliest",
        enable_auto_commit=False,  # ручной коммит после записи
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
    )


def write_to_store(records: list[dict], engine) -> None:
    """Идемпотентная запись в online-таблицу (ON CONFLICT DO UPDATE)."""
    if not records:
        return
    stmt = text("""
        INSERT INTO features.online_features (id, hours_studied, attendance, exam_score, updated_at)
        VALUES (:id, :hours_studied, :attendance, :exam_score, now())
        ON CONFLICT (id) DO UPDATE
        SET hours_studied = EXCLUDED.hours_studied,
            attendance = EXCLUDED.attendance,
            exam_score = EXCLUDED.exam_score,
            updated_at = now()
    """)
    with engine.begin() as conn:
        for r in records:
            conn.execute(stmt, r)


def run():
    engine = create_engine(get_db_url())
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS features.online_features (
                id BIGINT PRIMARY KEY,
                hours_studied INTEGER,
                attendance INTEGER,
                exam_score NUMERIC(5,2),
                updated_at TIMESTAMPTZ DEFAULT now()
            )
        """))
    consumer = create_consumer()
    logger.info("Consumer запущен: topic=%s group=%s", TOPIC, GROUP_ID)
    while True:
        batch = consumer.poll(timeout_ms=1000)
        for tp, messages in batch.items():
            records = [m.value for m in messages]
            try:
                write_to_store(records, engine)
                consumer.commit()  # коммит только после успешной записи
                logger.info("Обработано и закоммичено сообщений: %d", len(records))
            except Exception as e:
                logger.error("Ошибка записи, оффсет НЕ коммитится: %s", e)
                time.sleep(2)


if __name__ == "__main__":
    run()
