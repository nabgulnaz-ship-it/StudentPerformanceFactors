"""Загрузка модели и предсказание (с проверкой входов)."""
import joblib
import pandas as pd

from src.data.preprocess import build_features, FEATURE_COLUMNS
from src.utils.config import MODELS_DIR


class Predictor:
    def __init__(self, task: str = "classification"):
        name = "model_classification.joblib" if task == "classification" else "model_regression.joblib"
        path = MODELS_DIR / name
        if not path.exists():
            raise FileNotFoundError(f"Модель не найдена: {path}. Запустите python -m src.models.train_final")
        self.model = joblib.load(path)
        self.task = task

    def predict(self, row: dict) -> dict:
        df = pd.DataFrame([row])
        feats = build_features(df)
        missing = [c for c in FEATURE_COLUMNS if c not in feats.columns]
        if missing:
            raise ValueError(f"Отсутствуют признаки: {missing}")
        X = feats[FEATURE_COLUMNS]
        if self.task == "regression":
            score = float(self.model.predict(X)[0])
            return {"exam_score_pred": round(score, 2),
                    "at_risk": bool(score < 60)}
        proba = float(self.model.predict_proba(X)[0, 1])
        return {"risk_probability": round(proba, 4), "at_risk": bool(proba >= 0.5)}
