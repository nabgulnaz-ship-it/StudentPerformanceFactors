"""Тесты REST API (FastAPI): валидация и обработка ошибок."""

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

# Позволяем импортировать src.api при запуске pytest из корня проекта
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture
def client(monkeypatch):
    """TestClient с подменёнными Redis и моделями — без реальных зависимостей."""
    import src.api as api

    fake_features = {
        "hours_studied": "31.0", "attendance": "64.0",
        "previous_scores": "81.0", "tutoring_sessions": "1.0",
        "parental_involvement_ord": "2.0", "teacher_quality_ord": "1.0",
        "family_income_ord": "1.0", "study_efficiency": "0.8158",
    }

    monkeypatch.setattr(api.r, "hgetall", lambda key: fake_features)
    monkeypatch.setattr(
        api.reg, "predict",
        lambda X: __import__("numpy").array([72.4]),
    )
    monkeypatch.setattr(api.clf, "predict", lambda X: __import__("numpy").array([0]))
    monkeypatch.setattr(
        api.clf, "predict_proba",
        lambda X: __import__("numpy").array([[0.8, 0.2]]),
    )
    monkeypatch.setattr(api.r, "ping", lambda: True)

    return TestClient(api.app)


def test_health_ok(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["redis"] is True and body["models"] is True


def test_predict_returns_valid_prediction(client):
    resp = client.get("/predict/stu_001541")
    assert resp.status_code == 200
    body = resp.json()
    # Валидация схемы ответа: все поля, корректные диапазоны
    assert body["student_id"] == "stu_001541"
    assert 0 <= body["predicted_exam_score"] <= 100
    assert isinstance(body["at_risk"], bool)
    assert 0.0 <= body["risk_probability"] <= 1.0


def test_predict_404_for_unknown_student(client, monkeypatch):
    import src.api as api
    monkeypatch.setattr(api.r, "hgetall", lambda key: {})
    resp = client.get("/predict/stu_nosuch")
    assert resp.status_code == 404
    assert "не найден" in resp.json()["detail"]


def test_features_returns_all_fields(client):
    resp = client.get("/features/stu_001541")
    assert resp.status_code == 200
    fields = resp.json()
    for name in ("hours_studied", "attendance", "study_efficiency"):
        assert name in fields
