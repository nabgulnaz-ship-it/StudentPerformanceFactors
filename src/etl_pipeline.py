"""ETL-пайплайн: CSV -> raw -> cleaned -> features -> enriched (PostgreSQL)."""
import argparse
import logging
import uuid

import pandas as pd
from sqlalchemy import create_engine

from src.data.load_data import read_csv, download_csv
from src.data.preprocess import build_features, FEATURE_COLUMNS
from src.utils.config import DATA_RAW_DIR, get_db_url

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("etl")


def run(csv_path: str | None = None) -> pd.DataFrame:
    path = csv_path and __import__("pathlib").Path(csv_path) or DATA_RAW_DIR / "StudentPerformanceFactors.csv"
    if not path.exists():
        path = download_csv()

    load_id = uuid.uuid4().hex[:12]
    engine = create_engine(get_db_url())

    raw = read_csv(path)
    raw.to_sql("student_performance", engine, schema="raw", if_exists="append",
               index=False, method="multi")
    logger.info("raw слой: %d строк", len(raw))

    features = build_features(raw)
    features.to_sql("student_performance", engine, schema="features",
                    if_exists="append", index=False, method="multi")
    logger.info("features слой: %d строк", len(features))

    cleaned = features.drop(columns=[c for c in features.columns
                                     if c.endswith("_ord") or c.endswith("_yes")
                                     or c in ("school_type_public", "gender_male",
                                              "study_efficiency", "tutoring_intensity",
                                              "sleep_activity_gap", "at_risk_label")])
    cleaned.to_sql("student_performance", engine, schema="cleaned",
                   if_exists="append", index=False, method="multi")

    enriched = features[["hours_studied", "attendance", "previous_scores",
                         "tutoring_sessions", "parental_involvement_ord",
                         "teacher_quality_ord", "family_income_ord",
                         "study_efficiency", "exam_score", "at_risk_label"]]
    enriched.to_sql("student_features", engine, schema="enriched",
                    if_exists="append", index=False, method="multi")
    logger.info("enriched слой: %d строк. ETL завершён (load_id=%s)", len(enriched), load_id)
    return features


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default=None, help="путь к CSV (иначе Kaggle)")
    args = parser.parse_args()
    run(args.csv)
