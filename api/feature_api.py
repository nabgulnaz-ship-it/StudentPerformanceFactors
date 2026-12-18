"""
Python API для чтения online-хранилища признаков (Redis), п. 4.1

Два режима:
1) Как библиотека/класс:
     from feature_api import OnlineFeatureStore
     fs = OnlineFeatureStore()
     fs.get_features("stu_000042")
2) Как FastAPI-сервис (совместим с пунктом 5 вашего проекта):
     uvicorn feature_api:app --reload --port 8001
     GET /features/stu_000042
     GET /features/stu_000042/stu_000043   (несколько студентов)
     GET /health

Зависимости: pip install redis fastapi uvicorn
"""

import os
from typing import Dict, List, Optional

import redis

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))
ONLINE_KEY_PREFIX = "feat:"

# Признаки, которые хранятся в online-хранилище
FEATURE_COLUMNS = [
    "study_hours_per_week", "attendance_ratio", "sleep_balance",
    "previous_score_norm", "parental_support_score", "resource_access_score",
    "tutoring_intensity", "effort_index", "risk_score", "at_risk_flag",
    "country_education_index",
]


class OnlineFeatureStore:
    """Клиент online-хранилища признаков (Redis)."""

    def __init__(self, host: str = REDIS_HOST, port: int = REDIS_PORT, db: int = REDIS_DB):
        self.redis = redis.Redis(host=host, port=port, db=db, decode_responses=True)

    def get_features(self, student_id: str) -> Optional[Dict]:
        """Признаки одного студента. Возвращает None, если студента нет в online store."""
        key = ONLINE_KEY_PREFIX + student_id
        data = self.redis.hgetall(key)
        return data if data else None

    def get_features_batch(self, student_ids: List[str]) -> Dict[str, Dict]:
        """Признаки нескольких студентов за один запрос (MGET по хешам)."""
        pipe = self.redis.pipeline()
        for sid in student_ids:
            pipe.hgetall(ONLINE_KEY_PREFIX + sid)
        rows = pipe.execute()
        return {sid: row for sid, row in zip(student_ids, rows) if row}

    def get_risk_students(self, max_risk: float = 0.45) -> List[str]:
        """ID студентов с risk_score выше порога (сканирование по префиксу)."""
        result = []
        for key in self.redis.scan_iter(ONLINE_KEY_PREFIX + "*"):
            score = self.redis.hget(key, "risk_score")
            if score is not None:
                try:
                    if float(score) > max_risk:
                        result.append(key.replace(ONLINE_KEY_PREFIX, ""))
                except ValueError:
                    continue
        return result


# ------------------- FastAPI-обёртка -------------------
from fastapi import FastAPI, HTTPException

app = FastAPI(title="Student Feature Store API", version="1.0")
_fs: Optional[OnlineFeatureStore] = None


def get_store() -> OnlineFeatureStore:
    global _fs
    if _fs is None:
        _fs = OnlineFeatureStore()
    return _fs


@app.get("/health")
def health():
    try:
        get_store().redis.ping()
        return {"status": "ok", "store": "redis"}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Redis недоступен: {exc}")


@app.get("/features/{student_id}")
def read_features(student_id: str):
    data = get_store().get_features(student_id)
    if data is None:
        raise HTTPException(status_code=404, detail=f"Студент {student_id} не найден в online store")
    return {"student_id": student_id, "features": data}


@app.get("/features")
def read_features_many(ids: str):
    """ids - перечисление через запятую: /features?ids=stu_000001,stu_000002"""
    found = get_store().get_features_batch([s.strip() for s in ids.split(",") if s.strip()])
    return {"found": len(found), "features": found}


@app.get("/risk")
def read_risk_students(max_risk: float = 0.45):
    ids = get_store().get_risk_students(max_risk)
    return {"threshold": max_risk, "count": len(ids), "student_ids": ids}


if __name__ == "__main__":
    # Демонстрация работы класса (без сервера)
    print("Демо чтения из online store (нужен запущенный Redis и материализация):")
    try:
        fs = OnlineFeatureStore()
        fs.redis.ping()
        example = fs.get_features("stu_000001")
        print("  stu_000001:", example if example else "нет в online store - сначала запустите materialize_online.py")
    except Exception as exc:
        print(f"  Redis недоступен: {exc}. Поднимите Redis: docker run -p 6379:6379 redis:7")
