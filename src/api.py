"""
API для прогноза успеваемости студентов.
Читает признаки из Redis (online-хранилище Feature Store),
прогоняет их через обученные модели и возвращает прогноз:
- итоговый балл (регрессор),
- флаг риска отсева (классификатор).
"""

import os
import joblib
import pandas as pd
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import redis

# ---------- Конфигурация ----------

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
MODELS_DIR = Path(os.getenv("MODELS_DIR", "/app/models"))

# ---------- Подключения и модели ----------

r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

reg = joblib.load(MODELS_DIR / "reg.pkl")
clf = joblib.load(MODELS_DIR / "clf.pkl")
print(f"Модели загружены: {type(reg).__name__}, {type(clf).__name__}")

# ---------- Pydantic-схемы (валидация) ----------


class FeatureSet(BaseModel):
    """Признаки студента из online-хранилища."""
    student_id: str = Field(..., examples=["stu_001541"])
    hours_studied: float
    attendance: float
    previous_scores: float
    tutoring_sessions: float
    parental_involvement_ord: float
    teacher_quality_ord: float
    family_income_ord: float
    study_efficiency: float


class Prediction(BaseModel):
    """Ответ эндпоинта прогноза."""
    student_id: str
    predicted_exam_score: float = Field(..., ge=0, le=100)
    at_risk: bool
    risk_probability: float = Field(..., ge=0.0, le=1.0)


class Health(BaseModel):
    redis: bool
    models: bool


# ---------- Приложение ----------

app = FastAPI(title="Student Performance API", version="1.0")

KEY_TEMPLATE = "student:{sid}:features"


def _load_features(student_id: str) -> dict:
    raw = r.hgetall(KEY_TEMPLATE.format(sid=student_id))
    if not raw:
        raise HTTPException(
            status_code=404,
            detail=f"Студент {student_id} не найден в Redis",
        )
    return {k: float(v) for k, v in raw.items()}


@app.get("/health", response_model=Health)
def health() -> Health:
    """Проверка живости: доступен ли Redis и загружены ли модели."""
    redis_ok = False
    try:
        redis_ok = bool(r.ping())
    except Exception:
        pass
    return Health(redis=redis_ok, models=True)


@app.get("/features/{student_id}", response_model=FeatureSet)
def features(student_id: str) -> FeatureSet:
    """Признаки студента из online-хранилища (Redis)."""
    return FeatureSet(student_id=student_id, **_load_features(student_id))


@app.get("/predict/{student_id}", response_model=Prediction)
def predict(student_id: str) -> Prediction:
    """Прогноз итогового балла и флага риска по признакам из Redis."""
    values = _load_features(student_id)
    X = pd.DataFrame([values])[reg.feature_names_in_]
    score = float(reg.predict(X)[0])

    Xc = X[clf.feature_names_in_]
    risk = clf.predict(Xc)[0]
    risk_prob = float(clf.predict_proba(Xc)[0][1])

    return Prediction(
        student_id=student_id,
        predicted_exam_score=round(score, 2),
        at_risk=bool(risk),
        risk_probability=round(risk_prob, 3),
    )
