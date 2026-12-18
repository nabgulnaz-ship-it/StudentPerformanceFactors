"""Baseline + эксперименты с алгоритмами (регрессия и классификация риска).

Baseline: LinearRegression / LogisticRegression.
Эксперименты: RandomForest, GradientBoosting, SVM (+ XGBoost при наличии).
Подбор гиперпараметров: GridSearchCV (cv=5).
"""
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor, \
    RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (mean_absolute_error, mean_squared_error, r2_score,
                             precision_score, recall_score, f1_score, roc_auc_score)
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.svm import SVR, SVC

from src.data.load_data import read_csv, DATASET_FILE
from src.data.preprocess import get_xy
from src.utils.config import DATA_RAW_DIR, MODELS_DIR, REPORTS_DIR, RANDOM_STATE


def load_dataset() -> pd.DataFrame:
    path = DATA_RAW_DIR / DATASET_FILE
    if not path.exists():
        from src.data.load_data import download_csv
        path = download_csv()
    return read_csv(path)


def regression_metrics(y_true, y_pred) -> dict:
    return {
        "MAE": mean_absolute_error(y_true, y_pred),
        "RMSE": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "R2": r2_score(y_true, y_pred),
    }


def classification_metrics(y_true, y_pred, y_proba=None) -> dict:
    res = {
        "Precision": precision_score(y_true, y_pred, zero_division=0),
        "Recall": recall_score(y_true, y_pred, zero_division=0),
        "F1": f1_score(y_true, y_pred, zero_division=0),
    }
    if y_proba is not None:
        try:
            res["ROC_AUC"] = roc_auc_score(y_true, y_proba)
        except ValueError:
            pass
    return res


def get_models(task: str) -> dict:
    if task == "regression":
        return {
            "baseline_linear": (LinearRegression(), {}),
            "random_forest": (RandomForestRegressor(random_state=RANDOM_STATE),
                              {"n_estimators": [100, 300], "max_depth": [None, 10]}),
            "gradient_boosting": (GradientBoostingRegressor(random_state=RANDOM_STATE),
                                  {"n_estimators": [100, 300], "learning_rate": [0.05, 0.1]}),
            "svm": (SVR(), {"C": [1, 10], "kernel": ["rbf"]}),
        }
    return {
        "baseline_logistic": (LogisticRegression(max_iter=1000), {}),
        "random_forest": (RandomForestClassifier(random_state=RANDOM_STATE),
                          {"n_estimators": [100, 300], "max_depth": [None, 10]}),
        "gradient_boosting": (GradientBoostingClassifier(random_state=RANDOM_STATE),
                              {"n_estimators": [100, 300], "learning_rate": [0.05, 0.1]}),
        "svm": (SVC(probability=True), {"C": [1, 10], "kernel": ["rbf"]}),
    }


def run(task: str = "classification", tune: bool = True) -> pd.DataFrame:
    df = load_dataset()
    X, y = get_xy(df, task=task)
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2,
                                              random_state=RANDOM_STATE, stratify=y)
    rows, fitted = [], {}
    for name, (model, grid) in get_models(task).items():
        start = time.time()
        if tune and grid:
            gs = GridSearchCV(model, grid, cv=5, scoring="neg_root_mean_squared_error"
                              if task == "regression" else "recall", n_jobs=-1)
            gs.fit(X_tr, y_tr)
            model = gs.best_estimator_
            params = gs.best_params_
        else:
            model.fit(X_tr, y_tr)
            params = {}
        pred = model.predict(X_te)
        if task == "regression":
            metrics = regression_metrics(y_te, pred)
        else:
            proba = model.predict_proba(X_te)[:, 1] if hasattr(model, "predict_proba") else None
            metrics = classification_metrics(y_te, pred, proba)
        metrics["model"] = name
        metrics["params"] = json.dumps(params)
        metrics["fit_seconds"] = round(time.time() - start, 2)
        rows.append(metrics)
        fitted[name] = model
        logger_fmt = " | ".join(f"{k}={v:.4f}" if isinstance(v, float) else f"{k}={v}"
                                for k, v in metrics.items() if k not in ("model", "params"))
        print(f"[{task}] {name}: {logger_fmt}")

    results = pd.DataFrame(rows)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    results.to_csv(REPORTS_DIR / f"metrics_{task}.csv", index=False)
    return results


if __name__ == "__main__":
    print("=== REGRESSION ===")
    print(run("regression"))
    print("=== CLASSIFICATION ===")
    print(run("classification"))
