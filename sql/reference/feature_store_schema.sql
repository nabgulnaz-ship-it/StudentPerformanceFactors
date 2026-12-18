-- ============================================================
-- Feature Store: схема offline-хранилища (PostgreSQL)
-- БЛОК 4, п. 4.1 — offline store
-- Слои проекта: raw -> cleaned -> features (schema feature_store)
-- ============================================================

CREATE SCHEMA IF NOT EXISTS feature_store;

-- Таблица-витрина признаков (offline store)
CREATE TABLE IF NOT EXISTS feature_store.student_features_v1 (
    student_id           TEXT PRIMARY KEY,
    snapshot_date        DATE NOT NULL,
    study_hours_per_week     NUMERIC(8, 2),
    attendance_ratio         NUMERIC(6, 4),
    sleep_balance            NUMERIC(6, 4),
    previous_score_norm      NUMERIC(6, 4),
    parental_support_score   NUMERIC(5, 3),
    resource_access_score    NUMERIC(5, 3),
    tutoring_intensity       NUMERIC(6, 4),
    effort_index             NUMERIC(8, 2),
    risk_score               NUMERIC(6, 4),
    at_risk_flag             SMALLINT NOT NULL DEFAULT 0,
    country_education_index  NUMERIC(5, 4),   -- признак обогащения (WebScraping)
    created_at               TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Реестр признаков: что считается, откуда, какая версия
CREATE TABLE IF NOT EXISTS feature_store.feature_registry (
    feature_name    TEXT PRIMARY KEY,
    feature_version TEXT NOT NULL DEFAULT 'v1',
    description     TEXT,
    formula_hint    TEXT,
    dtype           TEXT,
    owner_email     TEXT,
    created_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

-- История загрузок (аудит ETL-прогонов)
CREATE TABLE IF NOT EXISTS feature_store.feature_load_log (
    load_id     BIGSERIAL PRIMARY KEY,
    load_date   TIMESTAMP NOT NULL DEFAULT NOW(),
    rows_loaded INTEGER,
    source_name TEXT,
    status      TEXT
);

-- Индекс для быстрого чтения по дате среза
CREATE INDEX IF NOT EXISTS idx_sf_snapshot
    ON feature_store.student_features_v1 (snapshot_date);
