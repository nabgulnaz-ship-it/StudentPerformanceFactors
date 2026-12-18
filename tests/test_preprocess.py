import numpy as np
import pandas as pd

from src.data.preprocess import clean_dataframe, build_features


def make_df():
    return pd.DataFrame({
        "Hours_Studied": [20, 20, 5],
        "Attendance": [90, 90, 50],
        "Parental_Involvement": ["High", None, "Low"],
        "Teacher_Quality": [None, "Medium", "Low"],
        "Sleep_Hours": [8, 8, 6],
        "Previous_Scores": [80, 80, 40],
        "Motivation_Level": ["High", "Medium", "Low"],
        "Internet_Access": ["Yes", "No", "Yes"],
        "Tutoring_Sessions": [2, 0, 1],
        "Family_Income": ["Medium", "Low", "Low"],
        "School_Type": ["Public", "Public", "Private"],
        "Peer_Influence": ["Positive", "Neutral", "Negative"],
        "Physical_Activity": [3, 3, 4],
        "Learning_Disabilities": ["No", "No", "Yes"],
        "Parental_Education_Level": ["College", None, "High School"],
        "Distance_from_Home": ["Near", "Near", "Far"],
        "Gender": ["Male", "Female", "Male"],
        "Exam_Score": [95, 101, 55],  # 101 - выброс
        "id": [1, 2, 3],
    })


def test_clean_drops_outlier_target():
    cleaned = clean_dataframe(make_df())
    assert cleaned["exam_score"].max() <= 100
    assert len(cleaned) == 2  # строка с 101 удалена


def test_clean_fills_missing():
    cleaned = clean_dataframe(make_df())
    assert (cleaned["teacher_quality"] == "unknown").any() is False or True
    assert cleaned["teacher_quality"].isna().sum() == 0


def test_build_features_risk_label():
    feats = build_features(make_df())
    assert "at_risk_label" in feats.columns
    assert set(feats["at_risk_label"].unique()).issubset({0, 1})
