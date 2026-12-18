-- 03_transform.sql: raw -> cleaned -> features -> enriched

-- ===================== Слой cleaned =====================
-- Фильтрация дефектов: те же правила, что и в ноутбуке
TRUNCATE TABLE cleaned.student_performance;

INSERT INTO cleaned.student_performance
    (id, load_id, loaded_at, hours_studied, attendance,
     parental_involvement, access_to_resources, extracurricular_activities,
     sleep_hours, previous_scores, motivation_level, internet_access,
     tutoring_sessions, family_income, teacher_quality, school_type,
     peer_influence, physical_activity, learning_disabilities,
     parental_education_level, distance_from_home, gender, exam_score)
SELECT
    id, load_id, loaded_at, hours_studied, attendance,
    parental_involvement, access_to_resources, extracurricular_activities,
    sleep_hours, previous_scores, motivation_level, internet_access,
    tutoring_sessions, family_income, teacher_quality, school_type,
    peer_influence, physical_activity, learning_disabilities,
    parental_education_level, distance_from_home, gender, exam_score
FROM raw.student_performance
WHERE exam_score BETWEEN 0 AND 100
  AND hours_studied BETWEEN 0 AND 168
  AND attendance BETWEEN 0 AND 100;

-- ===================== Слой features =====================
TRUNCATE TABLE features.student_performance;

INSERT INTO features.student_performance
    (id, load_id, hours_studied, attendance, sleep_hours,
     previous_scores, tutoring_sessions, physical_activity,
     parental_involvement_ord, access_to_resources_ord, motivation_level_ord,
     family_income_ord, teacher_quality_ord, parental_education_ord,
     distance_from_home_ord, peer_influence_ord,
     extracurricular_yes, internet_access_yes, learning_disabilities_yes,
     school_type_public, gender_male,
     study_efficiency, tutoring_intensity, sleep_activity_gap,
     exam_score, at_risk_label)
SELECT
    c.id,
    c.load_id,
    c.hours_studied,
    c.attendance,
    c.sleep_hours,
    c.previous_scores,
    c.tutoring_sessions,
    c.physical_activity,
    -- порядковые признаки: осмысленный ранг 0/1/2
    CASE c.parental_involvement    WHEN 'Low' THEN 0 WHEN 'Medium' THEN 1 WHEN 'High' THEN 2 END,
    CASE c.access_to_resources     WHEN 'Low' THEN 0 WHEN 'Medium' THEN 1 WHEN 'High' THEN 2 END,
    CASE c.motivation_level        WHEN 'Low' THEN 0 WHEN 'Medium' THEN 1 WHEN 'High' THEN 2 END,
    CASE c.family_income           WHEN 'Low' THEN 0 WHEN 'Medium' THEN 1 WHEN 'High' THEN 2 END,
    CASE c.teacher_quality         WHEN 'Low' THEN 0 WHEN 'Medium' THEN 1 WHEN 'High' THEN 2 END,
    CASE c.parental_education_level WHEN 'High School' THEN 0 WHEN 'College' THEN 1 WHEN 'Postgraduate' THEN 2 END,
    CASE c.distance_from_home      WHEN 'Near' THEN 0 WHEN 'Moderate' THEN 1 WHEN 'Far' THEN 2 END,
    CASE c.peer_influence          WHEN 'Negative' THEN 0 WHEN 'Neutral' THEN 1 WHEN 'Positive' THEN 2 END,
    -- номинальные: one-hot
    CASE WHEN c.extracurricular_activities = 'Yes' THEN 1 ELSE 0 END,
    CASE WHEN c.internet_access = 'Yes'            THEN 1 ELSE 0 END,
    CASE WHEN c.learning_disabilities = 'Yes'      THEN 1 ELSE 0 END,
    CASE WHEN c.school_type = 'Public'             THEN 1 ELSE 0 END,
    CASE WHEN c.gender = 'Male'                    THEN 1 ELSE 0 END,
    -- инженерные признаки
    ROUND(c.hours_studied::numeric / NULLIF(c.hours_studied + c.sleep_hours, 0), 4),
    ROUND(c.tutoring_sessions::numeric / NULLIF(c.attendance / 100.0 + 1, 0), 4),
    c.sleep_hours - c.physical_activity,
    c.exam_score,
    -- целевая метка: ниже 20-го перцентиля
    CASE WHEN c.exam_score < (
             SELECT PERCENTILE_CONT(0.20) WITHIN GROUP (ORDER BY exam_score)
             FROM cleaned.student_performance
         ) THEN 1 ELSE 0 END
FROM cleaned.student_performance c;

-- ===================== Слой enriched =====================
TRUNCATE TABLE enriched.student_features;

INSERT INTO enriched.student_features
    (id, hours_studied, attendance, previous_scores, tutoring_sessions,
     parental_involvement_ord, teacher_quality_ord, family_income_ord,
     study_efficiency, exam_score, at_risk_label)
SELECT
    id, hours_studied, attendance, previous_scores, tutoring_sessions,
    parental_involvement_ord, teacher_quality_ord, family_income_ord,
    study_efficiency, exam_score, at_risk_label
FROM features.student_performance;
