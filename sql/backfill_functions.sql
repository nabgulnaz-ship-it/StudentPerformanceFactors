-- ============================================================
-- SQL-функции для заполнения исторических данных (п. 4.1)
-- Offline store: feature_store (PostgreSQL)
-- Архитектура: витрина student_features_v1 хранит ТЕКУЩИЙ срез,
-- таблица feature_history — исторические снимки признаков.
-- ============================================================

-- Снос старых версий (нужен обязательно: CREATE OR REPLACE не меняет тип возврата)
DROP FUNCTION IF EXISTS feature_store.fs_fill_history(date, date);
DROP FUNCTION IF EXISTS feature_store.fs_backfill_feature(text, text);
DROP FUNCTION IF EXISTS feature_store.fs_feature_history(text, text);

DROP TABLE IF EXISTS feature_store.feature_history;

CREATE TABLE feature_store.feature_history (
    history_id    BIGSERIAL PRIMARY KEY,
    student_id    TEXT      NOT NULL,
    snapshot_date DATE      NOT NULL,
    feature_name  TEXT      NOT NULL,
    feature_value NUMERIC,
    created_at    TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_feature_history_lookup
    ON feature_store.feature_history (student_id, feature_name, snapshot_date);

-- 1) Заполнение истории: создаёт срезы признаков за период [p_start, p_end].
--    Текущие значения витрины раскладываются в строчки истории
--    (одна строка = один студент × один признак × одна дата).
CREATE OR REPLACE FUNCTION feature_store.fs_fill_history(
    p_start DATE,
    p_end   DATE
)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    d        DATE;
    inserted INTEGER := 0;
    v_source TEXT;
BEGIN
    IF p_start > p_end THEN
        RAISE EXCEPTION 'Дата начала % больше даты конца %', p_start, p_end;
    END IF;

    -- Текущий срез витрины: snapshot_date в таблице хранится как text (ISO)
    SELECT MAX(snapshot_date) INTO v_source
    FROM feature_store.student_features_v1;

    IF v_source IS NULL THEN
        RAISE EXCEPTION 'Витрина student_features_v1 пуста';
    END IF;

    d := p_start;
    WHILE d <= p_end LOOP
        INSERT INTO feature_store.feature_history
            (student_id, snapshot_date, feature_name, feature_value)
        SELECT
            s.student_id,
            d,
            v.feature_name,
            v.feature_value
        FROM feature_store.student_features_v1 s
        CROSS JOIN (VALUES
            ('study_hours_per_week',    s.study_hours_per_week::NUMERIC),
            ('attendance_ratio',        s.attendance_ratio::NUMERIC),
            ('sleep_balance',           s.sleep_balance::NUMERIC),
            ('previous_score_norm',     s.previous_score_norm::NUMERIC),
            ('parental_support_score',  s.parental_support_score::NUMERIC),
            ('resource_access_score',   s.resource_access_score::NUMERIC),
            ('tutoring_intensity',      s.tutoring_intensity::NUMERIC),
            ('effort_index',            s.effort_index::NUMERIC),
            ('risk_score',              s.risk_score::NUMERIC),
            ('at_risk_flag',            s.at_risk_flag::NUMERIC),
            ('country_education_index', s.country_education_index)
        ) AS v(feature_name, feature_value)
        WHERE s.snapshot_date = v_source
          AND NOT EXISTS (
              SELECT 1
              FROM feature_store.feature_history f2
              WHERE f2.student_id    = s.student_id
                AND f2.snapshot_date = d
                AND f2.feature_name  = v.feature_name
          );

        GET DIAGNOSTICS inserted = inserted + ROW_COUNT;
        d := d + 1;
    END LOOP;

    RETURN inserted;
END;
$$;

-- 2) Дозапись одного признака (backfill одной колонки в витрине)
--    Пример вызова:
--    SELECT feature_store.fs_backfill_feature('risk_score', '0.5');
CREATE OR REPLACE FUNCTION feature_store.fs_backfill_feature(
    p_feature_name TEXT,
    p_value        TEXT
)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    updated INTEGER;
BEGIN
    -- Белый список колонок — защита от SQL-инъекции через имя признака
    IF p_feature_name NOT IN (
        'study_hours_per_week', 'attendance_ratio', 'sleep_balance',
        'previous_score_norm', 'parental_support_score', 'resource_access_score',
        'tutoring_intensity', 'effort_index', 'risk_score', 'at_risk_flag',
        'country_education_index'
    ) THEN
        RAISE EXCEPTION 'Неизвестный признак: %', p_feature_name;
    END IF;

    EXECUTE format(
        'UPDATE feature_store.student_features_v1
         SET %I = $1 WHERE %I IS NULL',
        p_feature_name, p_feature_name
    ) USING p_value::NUMERIC;

    GET DIAGNOSTICS updated = ROW_COUNT;
    RETURN updated;
END;
$$;

-- 3) История признака по студенту (для анализа дрейфа)
--    Пример вызова:
--    SELECT * FROM feature_store.fs_feature_history('1', 'risk_score');
CREATE OR REPLACE FUNCTION feature_store.fs_feature_history(
    p_student_id TEXT,
    p_feature    TEXT
)
RETURNS TABLE (snapshot_date DATE, feature_value NUMERIC)
LANGUAGE plpgsql
AS $$
BEGIN
    IF p_feature NOT IN (
        'study_hours_per_week', 'attendance_ratio', 'sleep_balance',
        'previous_score_norm', 'parental_support_score', 'resource_access_score',
        'tutoring_intensity', 'effort_index', 'risk_score', 'at_risk_flag',
        'country_education_index'
    ) THEN
        RAISE EXCEPTION 'Неизвестный признак: %', p_feature;
    END IF;

    RETURN QUERY
    SELECT h.snapshot_date, h.feature_value
    FROM feature_store.feature_history h
    WHERE h.student_id   = p_student_id
      AND h.feature_name = p_feature
    ORDER BY h.snapshot_date;
END;
ALTER TABLE feature_store.feature_history ADD CONSTRAINT uq_feature_history_entry UNIQUE (student_id, snapshot_date, feature_name);
$$;

-- Примеры использования:
-- SELECT feature_store.fs_fill_history(CURRENT_DATE - 2, CURRENT_DATE);
-- SELECT * FROM feature_store.fs_feature_history('1', 'risk_score');
-- SELECT COUNT(*) FROM feature_store.feature_history;
