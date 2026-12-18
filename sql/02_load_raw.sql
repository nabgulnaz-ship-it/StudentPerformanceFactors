-- Загрузка исходного датасета в слой raw
CREATE TEMP TABLE tmp_raw (
    hours_studied INTEGER,
    attendance INTEGER,
    parental_involvement VARCHAR(32),
    access_to_resources VARCHAR(32),
    extracurricular_activities VARCHAR(8),
    sleep_hours INTEGER,
    previous_scores INTEGER,
    motivation_level VARCHAR(32),
    internet_access VARCHAR(8),
    tutoring_sessions INTEGER,
    family_income VARCHAR(32),
    teacher_quality VARCHAR(32),
    school_type VARCHAR(32),
    peer_influence VARCHAR(32),
    physical_activity INTEGER,
    learning_disabilities VARCHAR(8),
    parental_education_level VARCHAR(32),
    distance_from_home VARCHAR(32),
    gender VARCHAR(16),
    exam_score NUMERIC(5,2)
);

\copy tmp_raw FROM '/data/raw/StudentPerformanceFactors.csv' WITH (FORMAT csv, HEADER true)

INSERT INTO raw.student_performance
    (load_id, hours_studied, attendance, parental_involvement, access_to_resources,
     extracurricular_activities, sleep_hours, previous_scores, motivation_level,
     internet_access, tutoring_sessions, family_income, teacher_quality,
     school_type, peer_influence, physical_activity, learning_disabilities,
     parental_education_level, distance_from_home, gender, exam_score)
SELECT
    'student_perf_initial', hours_studied, attendance, parental_involvement,
    access_to_resources, extracurricular_activities, sleep_hours, previous_scores,
    motivation_level, internet_access, tutoring_sessions, family_income,
    teacher_quality, school_type, peer_influence, physical_activity,
    learning_disabilities, parental_education_level, distance_from_home,
    gender, exam_score
FROM tmp_raw;
