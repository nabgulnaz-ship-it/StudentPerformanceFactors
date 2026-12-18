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
