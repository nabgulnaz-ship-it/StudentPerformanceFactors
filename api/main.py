"""REST API для инференса модели (FastAPI)."""
import logging
import time

from fastapi import FastAPI, HTTPException

from api.schemas import StudentFeatures, PredictionResponse
from src.models.predict import Predictor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("api")

app = FastAPI(title="Student Performance API", version="1.0.0")
predictor: Predictor | None = None


@app.on_event("startup")
def load_model():
    global predictor
    try:
        predictor = Predictor("classification")
        logger.info("Модель классификации загружена")
    except FileNotFoundError as e:
        logger.warning("Модель не найдена, /predict вернёт 503: %s", e)


@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": predictor is not None}


@app.post("/predict", response_model=PredictionResponse)
def predict(features: StudentFeatures):
    if predictor is None:
        raise HTTPException(503, "Модель не загружена. Обучите модель: python -m src.models.train_final")
    start = time.perf_counter()
    try:
        result = predictor.predict(features.model_dump())
    except Exception as e:
        raise HTTPException(400, f"Ошибка предсказания: {e}")
    latency = (time.perf_counter() - start) * 1000
    logger.info("Инференс: %.2f мс", latency)
    if latency > 100:
        logger.warning("Инференс превышает SLA 100 мс")
    return result
