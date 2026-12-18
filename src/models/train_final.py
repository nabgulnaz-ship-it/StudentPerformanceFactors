"""Финальная модель: обучение, глубокая оценка, интерпретация, выгрузка."""
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix, mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

from src.data.preprocess import build_features, FEATURE_COLUMNS
from src.models.train import load_dataset, classification_metrics, regression_metrics
from src.utils.config import MODELS_DIR, RANDOM_STATE

RISK_THRESHOLD = 60


def train_final(task: str = "classification"):
    df = load_dataset()
    feats = build_features(df)
    X = feats[FEATURE_COLUMNS]
    y = feats["exam_score"] if task == "regression" else feats["at_risk_label"]

    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_STATE,
        stratify=None if task == "regression" else y)

    # лучший конфиг по итогам экспериментов (03_model_experiments)
    if task == "regression":
        from sklearn.ensemble import GradientBoostingRegressor
        model = GradientBoostingRegressor(n_estimators=300, learning_rate=0.1,
                                          random_state=RANDOM_STATE)
    else:
        from sklearn.ensemble import GradientBoostingClassifier
        model = GradientBoostingClassifier(n_estimators=300, learning_rate=0.1,
                                           random_state=RANDOM_STATE)
    model.fit(X_tr, y_tr)

    pred = model.predict(X_te)
    if task == "regression":
        metrics = regression_metrics(y_te, pred)
        # анализ ошибок: самые большие отклонения
        errs = pd.DataFrame({"y_true": y_te, "y_pred": pred})
        errs["abs_err"] = (errs.y_true - errs.y_pred).abs()
        print("Топ-10 ошибок регрессии:")
        print(errs.sort_values("abs_err", ascending=False).head(10))
    else:
        proba = model.predict_proba(X_te)[:, 1]
        metrics = classification_metrics(y_te, (pred > 0.5).astype(int), proba)
        print(classification_report(y_te, (pred > 0.5).astype(int)))
        print("Матрица ошибок:\n", confusion_matrix(y_te, (pred > 0.5).astype(int)))

    # интерпретация: важность признаков
    importances = pd.Series(model.feature_importances_, index=FEATURE_COLUMNS)
    print("Топ-10 признаков:\n", importances.sort_values(ascending=False).head(10))

    # замер времени инференса
    t0 = time.time()
    for _ in range(100):
        model.predict(X_te.iloc[[0]])
    latency_ms = (time.time() - t0) / 100 * 1000
    print(f"Средний инференс: {latency_ms:.2f} мс (требование < 100 мс)")

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    path = MODELS_DIR / ("model_regression.joblib" if task == "regression" else "model_classification.joblib")
    joblib.dump(model, path)

    meta = {
        "task": task,
        "model_class": model.__class__.__name__,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "features": FEATURE_COLUMNS,
        "metrics": {k: float(v) for k, v in metrics.items()},
        "latency_ms_per_sample": round(latency_ms, 2),
        "risk_threshold": RISK_THRESHOLD,
        "random_state": RANDOM_STATE,
    }
    (MODELS_DIR / (path.stem + "_meta.json")).write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Модель сохранена: {path}")
    return model, metrics


if __name__ == "__main__":
    train_final("regression")
    train_final("classification")
