-- ============================================================
-- Полезные аналитические запросы (EDA / проверка слоёв)
-- ============================================================

-- 1. Объём данных по слоям
SELECT 'raw' AS layer, COUNT(*) FROM raw.student_performance
UNION ALL SELECT 'cleaned', COUNT(*) FROM cleaned.student_performance
UNION ALL SELECT 'features', COUNT(*) FROM features.student_performance
UNION ALL SELECT 'enriched', COUNT(*) FROM enriched.student_features;

-- 2. Пропуски в исходных данных по ключевым колонкам
SELECT
  COUNT(*) FILTER (WHERE teacher_quality IS NULL)          AS teacher_quality_nulls,
  COUNT(*) FILTER (WHERE parental_education_level IS NULL) AS parent_edu_nulls,
  COUNT(*) FILTER (WHERE distance_from_home IS NULL)       AS distance_nulls,
  COUNT(*)                                                 AS total
FROM raw.student_performance;

-- 3. Выбросы таргета (значения выше 100)
SELECT * FROM raw.student_performance WHERE exam_score > 100;

-- 4. Дубликаты (полная строка без служебных полей)
SELECT hours_studied, attendance, previous_scores, exam_score, COUNT(*)
FROM raw.student_performance
GROUP BY 1, 2, 3, 4
HAVING COUNT(*) > 1;

-- 5. Сбалансированность целевой метки риска
SELECT at_risk_label, COUNT(*), ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct
FROM features.student_performance GROUP BY at_risk_label;

-- 6. Средний балл по вовлеченности родителей
SELECT parental_involvement, COUNT(*), ROUND(AVG(exam_score), 2) AS avg_score
FROM cleaned.student_performance GROUP BY parental_involvement ORDER BY avg_score DESC;

-- 7. Средний балл по бакетам посещаемости
SELECT width_bucket(attendance, 60, 100, 5) AS bucket,
       MIN(attendance), MAX(attendance), ROUND(AVG(exam_score), 2) AS avg_score, COUNT(*)
FROM cleaned.student_performance GROUP BY 1 ORDER BY 1;

-- 8. Корреляционный срез: балл по категориям качества учителя
SELECT teacher_quality, COUNT(*), ROUND(AVG(exam_score), 2) AS avg_score
FROM cleaned.student_performance GROUP BY teacher_quality;
