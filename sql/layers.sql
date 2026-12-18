-- ============================================================
-- Наполнение слоёв: raw -> cleaned -> features -> enriched
-- ============================================================

-- ---------- RAW -> CLEANED ----------
-- фильтр некорректных значений таргета, нормализация категорий, пропуски -> unknown
INSERT INTO cleaned.student_performance
SELECT
    id, load_id, loaded_at,
    hours_studied, attendance, sleep_hours, previous_scores, tutoring_sessions,
    physical_activity,
    COALESCE(LOWER(TRIM(parental_involvement)),       'unknown') AS parental_involvement,
    COALESCE(LOWER(TRIM(access_to_resources)),        'unknown') AS access_to_resources,
    COALESCE(LOWER(TRIM(extracurricular_activities)), 'no')      AS extracurricular_activities,
    COALESCE(LOWER(TRIM(motivation_level)),           'unknown') AS motivation_level,
    COALESCE(LOWER(TRIM(internet_access)),            'no')      AS internet_access,
    COALESCE(LOWER(TRIM(family_income)),              'unknown') AS family_income,
    COALESCE(LOWER(TRIM(teacher_quality)),            'unknown') AS teacher_quality,
    COALESCE(LOWER(TRIM(school_type)),                'unknown') AS school_type,
    COALESCE(LOWER(TRIM(peer_influence)),             'unknown') AS peer_influence,
    COALESCE(LOWER(TRIM(learning_disabilities)),      'no')      AS learning_disabilities,
    COALESCE(LOWER(TRIM(parental_education_level)),   'unknown') AS parental_education_level,
    COALESCE(LOWER(TRIM(distance_from_home)),         'unknown') AS distance_from_home,
    COALESCE(LOWER(TRIM(gender)),                     'unknown') AS gender,
    exam_score
FROM raw.student_performance
WHERE exam_score IS NOT NULL AND exam_score <= 100;

-- ---------- CLEANED -> FEATURES ----------
INSERT INTO features.student_performance
SELECT
    id, load_id,
    hours_studied, attendance, sleep_hours, previous_scores, tutoring_sessions,
    physical_activity,
    CASE parental_involvement     WHEN 'low' THEN 1 WHEN 'medium' THEN 2 WHEN 'high' THEN 3 ELSE 0 END,
    CASE access_to_resources      WHEN 'low' THEN 1 WHEN 'medium' THEN 2 WHEN 'high' THEN 3 ELSE 0 END,
    CASE motivation_level         WHEN 'low' THEN 1 WHEN 'medium' THEN 2 WHEN 'high' THEN 3 ELSE 0 END,
    CASE family_income            WHEN 'low' THEN 1 WHEN 'medium' THEN 2 WHEN 'high' THEN 3 ELSE 0 END,
    CASE teacher_quality          WHEN 'low' THEN 1 WHEN 'medium' THEN 2 WHEN 'high' THEN 3 ELSE 0 END,
    CASE parental_education_level WHEN 'high school' THEN 2 WHEN 'college' THEN 3 WHEN 'postgraduate' THEN 4 ELSE 1 END,
    CASE distance_from_home       WHEN 'near' THEN 1 WHEN 'moderate' THEN 2 WHEN 'far' THEN 3 ELSE 0 END,
    CASE peer_influence           WHEN 'negative' THEN 1 WHEN 'neutral' THEN 2 WHEN 'positive' THEN 3 ELSE 0 END,
    CASE extracurricular_activities   WHEN 'yes' THEN 1 ELSE 0 END,
    CASE internet_access              WHEN 'yes' THEN 1 ELSE 0 END,
    CASE learning_disabilities        WHEN 'yes' THEN 1 ELSE 0 END,
    CASE school_type                  WHEN 'public' THEN 1 ELSE 0 END,
    CASE gender                       WHEN 'male' THEN 1 ELSE 0 END,
    ROUND(hours_studied::numeric / NULLIF(attendance, 0), 4),
    ROUND(tutoring_sessions::numeric / GREATEST(hours_studied, 1), 4),
    sleep_hours - physical_activity,
    exam_score,
    CASE WHEN exam_score < 60 THEN 1 ELSE 0 END
FROM cleaned.student_performance;

-- ---------- FEATURES -> ENRICHED (отбор признаков) ----------
INSERT INTO enriched.student_features
SELECT id, hours_studied, attendance, previous_scores, tutoring_sessions,
       parental_involvement_ord, teacher_quality_ord, family_income_ord,
       study_efficiency, exam_score, at_risk_label
FROM features.student_performance;
