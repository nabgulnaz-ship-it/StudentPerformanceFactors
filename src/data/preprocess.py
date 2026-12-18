"""Очистка данных и построение признаков."""
import pandas as pd

from src.utils.config import RISK_THRESHOLD

ORDINAL_MAPS = {
    "parental_involvement": {"low": 1, "medium": 2, "high": 3},
    "access_to_resources": {"low": 1, "medium": 2, "high": 3},
    "motivation_level": {"low": 1, "medium": 2, "high": 3},
    "family_income": {"low": 1, "medium": 2, "high": 3},
    "teacher_quality": {"low": 1, "medium": 2, "high": 3},
    "parental_education_level": {"high school": 2, "college": 3, "postgraduate": 4},
    "distance_from_home": {"near": 1, "moderate": 2, "far": 3},
    "peer_influence": {"negative": 1, "neutral": 2, "positive": 3},
}

BOOL_MAPS = {
    "extracurricular_activities": {"yes": 1, "no": 0},
    "internet_access": {"yes": 1, "no": 0},
    "learning_disabilities": {"yes": 1, "no": 0},
}

CATEGORICAL_IMPUTE = {
    "teacher_quality": "unknown",
    "parental_education_level": "unknown",
    "distance_from_home": "unknown",
}


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Пропуски, дубликаты, выбросы, нормализация категорий."""
    out = df.copy()
    out.columns = [c.lower() for c in out.columns]

    # выбросы таргета: корректный диапазон 0..100
    out = out[out["exam_score"].notna() & (out["exam_score"] <= 100)]

    # дубликаты по содержанию (без id)
    subset = [c for c in out.columns if c != "id"]
    out = out.drop_duplicates(subset=subset, keep="first")

    # нормализация категорий
    for col in out.columns:
        if out[col].dtype == object:
            out[col] = out[col].str.lower().str.strip()

    # пропуски
    for col, val in CATEGORICAL_IMPUTE.items():
        if col in out.columns:
            out[col] = out[col].fillna(val)
    if "extracurricular_activities" in out.columns:
        out["extracurricular_activities"] = out["extracurricular_activities"].fillna("no")

    return out.reset_index(drop=True)


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Кодирование категорий + вычисляемые признаки + метка риска."""
    out = clean_dataframe(df)

    for col, mapping in ORDINAL_MAPS.items():
        if col in out.columns:
            out[col + "_ord"] = out[col].map(mapping).fillna(0).astype(int)

    for col, mapping in BOOL_MAPS.items():
        if col in out.columns:
            out[col + "_yes"] = out[col].map(mapping).fillna(0).astype(int)

    if "school_type" in out.columns:
        out["school_type_public"] = (out["school_type"] == "public").astype(int)
    if "gender" in out.columns:
        out["gender_male"] = (out["gender"] == "male").astype(int)

    out["study_efficiency"] = out["hours_studied"] / out["attendance"].clip(lower=1)
    out["tutoring_intensity"] = out["tutoring_sessions"] / out["hours_studied"].clip(lower=1)
    out["sleep_activity_gap"] = out["sleep_hours"] - out["physical_activity"]

    out["at_risk_label"] = (out["exam_score"] < RISK_THRESHOLD).astype(int)
    return out


FEATURE_COLUMNS = [
    "hours_studied", "attendance", "sleep_hours", "previous_scores",
    "tutoring_sessions", "physical_activity",
    "parental_involvement_ord", "access_to_resources_ord", "motivation_level_ord",
    "family_income_ord", "teacher_quality_ord", "parental_education_ord",
    "distance_from_home_ord", "peer_influence_ord",
    "extracurricular_activities_yes", "internet_access_yes",
    "learning_disabilities_yes", "school_type_public", "gender_male",
    "study_efficiency", "tutoring_intensity", "sleep_activity_gap",
]


def get_xy(df: pd.DataFrame, task: str = "regression"):
    """Возвращает X и y для задачи regression (exam_score) или classification (at_risk_label)."""
    feats = build_features(df)
    X = feats[FEATURE_COLUMNS]
    y = feats["exam_score"] if task == "regression" else feats["at_risk_label"]
    return X, y
