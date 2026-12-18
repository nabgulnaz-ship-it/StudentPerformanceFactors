-- ============================================================
-- Схемы логических слоёв данных: raw / cleaned / features / enriched
-- ============================================================
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS cleaned;
CREATE SCHEMA IF NOT EXISTS features;
CREATE SCHEMA IF NOT EXISTS enriched;

-- ---------- RAW LAYER: исходные данные как есть ----------
DROP TABLE IF EXISTS raw.student_performance;
CREATE TABLE raw.student_performance (
    id                         BIGSERIAL PRIMARY KEY,
    load_id                    VARCHAR(64) NOT NULL,
    loaded_at                  TIMESTAMPTZ DEFAULT now(),
    hours_studied              INTEGER,
    attendance                 INTEGER,
    parental_involvement       VARCHAR(32),
    access_to_resources        VARCHAR(32),
    extracurricular_activities VARCHAR(8),
    sleep_hours                INTEGER,
    previous_scores            INTEGER,
    motivation_level           VARCHAR(32),
    internet_access            VARCHAR(8),
    tutoring_sessions          INTEGER,
    family_income              VARCHAR(32),
    teacher_quality            VARCHAR(32),
    school_type                VARCHAR(32),
    peer_influence             VARCHAR(32),
    physical_activity          INTEGER,
    learning_disabilities      VARCHAR(8),
    parental_education_level   VARCHAR(32),
    distance_from_home         VARCHAR(32),
    gender                     VARCHAR(16),
    exam_score                 NUMERIC(5, 2)
);
CREATE INDEX idx_raw_load_id ON raw.student_performance (load_id);

-- ---------- CLEANED LAYER ----------
DROP TABLE IF EXISTS cleaned.student_performance;
CREATE TABLE cleaned.student_performance (
    id                         BIGINT PRIMARY KEY,
    load_id                    VARCHAR(64) NOT NULL,
    loaded_at                  TIMESTAMPTZ,
    hours_studied              INTEGER,
    attendance                 INTEGER,
    parental_involvement       VARCHAR(32),
    access_to_resources        VARCHAR(32),
    extracurricular_activities VARCHAR(8),
    sleep_hours                INTEGER,
    previous_scores            INTEGER,
    motivation_level           VARCHAR(32),
    internet_access            VARCHAR(8),
    tutoring_sessions          INTEGER,
    family_income              VARCHAR(32),
    teacher_quality            VARCHAR(32),
    school_type                VARCHAR(32),
    peer_influence             VARCHAR(32),
    physical_activity          INTEGER,
    learning_disabilities      VARCHAR(8),
    parental_education_level   VARCHAR(32),
    distance_from_home         VARCHAR(32),
    gender                     VARCHAR(16),
    exam_score                 NUMERIC(5, 2)
);

-- ---------- FEATURES LAYER ----------
DROP TABLE IF EXISTS features.student_performance;
CREATE TABLE features.student_performance (
    id                          BIGINT PRIMARY KEY,
    load_id                     VARCHAR(64) NOT NULL,
    hours_studied               INTEGER,
    attendance                  INTEGER,
    sleep_hours                 INTEGER,
    previous_scores             INTEGER,
    tutoring_sessions           INTEGER,
    physical_activity           INTEGER,
    parental_involvement_ord    SMALLINT,
    access_to_resources_ord     SMALLINT,
    motivation_level_ord        SMALLINT,
    family_income_ord           SMALLINT,
    teacher_quality_ord         SMALLINT,
    parental_education_ord      SMALLINT,
    distance_from_home_ord      SMALLINT,
    peer_influence_ord          SMALLINT,
    extracurricular_yes         SMALLINT,
    internet_access_yes         SMALLINT,
    learning_disabilities_yes   SMALLINT,
    school_type_public          SMALLINT,
    gender_male                 SMALLINT,
    study_efficiency            NUMERIC(10, 4),
    tutoring_intensity          NUMERIC(10, 4),
    sleep_activity_gap          INTEGER,
    exam_score                  NUMERIC(5, 2),
    at_risk_label               SMALLINT
);

-- ---------- ENRICHED LAYER: отобранные признаки ----------
DROP TABLE IF EXISTS enriched.student_features;
CREATE TABLE enriched.student_features (
    id                     BIGINT PRIMARY KEY,
    hours_studied          INTEGER,
    attendance             INTEGER,
    previous_scores        INTEGER,
    tutoring_sessions      INTEGER,
    parental_involvement_ord SMALLINT,
    teacher_quality_ord    SMALLINT,
    family_income_ord      SMALLINT,
    study_efficiency       NUMERIC(10, 4),
    exam_score             NUMERIC(5, 2),
    at_risk_label          SMALLINT
);

-- ============================================================
-- FEATURE STORE
-- ============================================================
CREATE SCHEMA IF NOT EXISTS feature_store;

CREATE TABLE IF NOT EXISTS feature_store.feature_history (
    history_id     BIGSERIAL PRIMARY KEY,
    student_id     TEXT        NOT NULL,
    snapshot_date  DATE        NOT NULL,
    feature_name   TEXT        NOT NULL,
    feature_value  NUMERIC     NOT NULL,
    created_at     TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_feature_history_lookup
    ON feature_store.feature_history (student_id, feature_name, snapshot_date);

CREATE TABLE IF NOT EXISTS feature_store.student_features_v1 (
    student_id              TEXT PRIMARY KEY,
    study_hours_per_week    NUMERIC,
    attendance_ratio        NUMERIC,
    sleep_balance           NUMERIC,
    previous_score_norm     NUMERIC,
    parental_support_score  NUMERIC,
    resource_access_score   NUMERIC,
    tutoring_intensity      NUMERIC,
    effort_index            NUMERIC,
    risk_score              NUMERIC,
    at_risk_flag            BOOLEAN,
    snapshot_date           DATE,
    country_education_index NUMERIC
);

CREATE TABLE IF NOT EXISTS feature_store.feature_load_log (
    load_id      BIGSERIAL PRIMARY KEY,
    load_date    DATE,
    rows_loaded  INTEGER,
    source_name  TEXT,
    status       TEXT
);

CREATE TABLE IF NOT EXISTS feature_store.feature_registry (
    feature_name     TEXT PRIMARY KEY,
    description      TEXT,
    formula_hint     TEXT,
    dtype            TEXT,
    feature_version  TEXT,
    owner_email      TEXT
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_feature_history_key ON feature_store.feature_history (student_id, snapshot_date, feature_name);
