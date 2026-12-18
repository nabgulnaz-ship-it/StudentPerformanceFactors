# Описание архитектуры (для диаграммы architecture.png)

## Компоненты
1. **Data Sources** — Kaggle dataset (CSV), платформа LMS (новые записи студентов).
2. **ETL-пайплайн** (`src/etl_pipeline.py`) — загрузка CSV -> raw слой.
3. **PostgreSQL** — 4 слоя: `raw` -> `cleaned` -> `features` -> `enriched`
   (+ `features.online_features` для потоковых данных).
4. **ML Training** (`src/models/`) — обучение baseline и ансамблей,
   подбор гиперпараметров GridSearchCV, артефакты в `models/*.joblib`.
5. **Model Registry / хранилище моделей** — папка `models/` + `model_metadata.json` (версии).
6. **API-слой** (`api/main.py`, FastAPI) — инференс, валидация pydantic,
   эндпоинты `/health`, `/predict`; SLA < 100 мс.
7. **Online Feature Store** (Redis) — материализация признаков из offline (PostgreSQL)
   для быстрого чтения при инференсе.
8. **Streaming** (Kafka) — producer публикует события о студентах в топик
   `student-events`; consumer-group пишет в `features.online_features`,
   коммит оффсета только после успешной записи (атомарность).
9. **Monitoring** — логирование latency и ошибок API; контроль дрейфа признаков
   (сравнение распределений train vs production) и периодическая переоценка модели.

## Потоки данных
- Batch: Kaggle CSV -> ETL -> PostgreSQL layers -> обучение -> артефакт.
- Serving: клиент -> FastAPI -> чтение признаков (Redis/Postgres) -> модель -> ответ.
- Realtime: LMS-событие -> Kafka -> consumer -> online_features -> API.

На диаграмме отразите: прямоугольники компонентов, стрелки потоков,
хранилища (цилиндр БД), модели (hexagon), API (layer), мониторинг (штриховая рамка).
