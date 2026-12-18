"""Загрузка датасета Student Performance Factors в raw-слой PostgreSQL."""
import logging
from pathlib import Path

import pandas as pd

from src.utils.config import DATA_RAW_DIR, get_db_url

logger = logging.getLogger(__name__)

DATASET_FILE = "StudentPerformanceFactors.csv"

NUMERIC_COLS = [
    "Hours_Studied", "Attendance", "Sleep_Hours", "Previous_Scores",
    "Tutoring_Sessions", "Physical_Activity",
]
CATEGORICAL_COLS = [
    "Parental_Involvement", "Access_to_Resources", "Extracurricular_Activities",
    "Motivation_Level", "Internet_Access", "Family_Income", "Teacher_Quality",
    "School_Type", "Peer_Influence", "Learning_Disabilities",
    "Parental_Education_Level", "Distance_from_Home", "Gender",
]


def download_csv(local_path: Path | None = None) -> Path:
    """Скачивает датасет через kagglehub, если файла нет локально."""
    import kagglehub
    path = kagglehub.dataset_download("lainguyn123/student-performance-factors")
    src = Path(path) / DATASET_FILE
    dst = (local_path or DATA_RAW_DIR / DATASET_FILE)
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, dst)
    return dst


def read_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    logger.info("Загружено строк: %d, колонок: %d", len(df), df.shape[1])
    return df


def save_to_raw(df: pd.DataFrame, load_id: str, engine) -> int:
    """Запись исходных данных в raw-слой (as-is, без преобразований)."""
    import uuid
    import datetime as dt
    out = df.copy()
    out.columns = [c.lower() for c in out.columns]
    out["load_id"] = load_id
    out["loaded_at"] = dt.datetime.utcnow()
    out.to_sql("student_performance", engine, schema="raw",
               if_exists="append", index=False)
    logger.info("raw: записано %d строк (load_id=%s)", len(out), load_id)
    return len(out)
