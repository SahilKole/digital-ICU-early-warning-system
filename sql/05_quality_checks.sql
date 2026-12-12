-- FILE: sql/05_quality_checks.sql
-- PURPOSE: Run validation checks on processed data and insert into quality_metrics

-- 1. Total cohort count by source
INSERT INTO processed_data.quality_metrics (check_name, check_category, result, details)
SELECT 'Cohort Count By Source', 'Completeness', source, COUNT(*)::TEXT
FROM processed_data.eligible_cohort
GROUP BY source;

-- 2. Duplicate stay_id check
INSERT INTO processed_data.quality_metrics (check_name, check_category, result, details)
SELECT 'Duplicate Stay ID', 'Uniqueness', 
       CASE WHEN COUNT(*) > 0 THEN 'FAIL' ELSE 'PASS' END,
       'Found ' || COUNT(*) || ' duplicate stay_ids'
FROM (
    SELECT stay_id, COUNT(*) 
    FROM processed_data.eligible_cohort 
    GROUP BY stay_id HAVING COUNT(*) > 1
) dupes;

-- 3. Age Range Validation (18-100)
INSERT INTO processed_data.quality_metrics (check_name, check_category, result, details)
SELECT 'Age Out of Range', 'Validity',
       CASE WHEN COUNT(*) > 0 THEN 'FAIL' ELSE 'PASS' END,
       COUNT(*) || ' patients outside 18-100 range'
FROM processed_data.eligible_cohort
WHERE age < 18 OR age > 100;

-- 4. Null outcomes check
INSERT INTO processed_data.quality_metrics (check_name, check_category, result, details)
SELECT 'Null Outcome Labels', 'Completeness',
       CASE WHEN COUNT(*) > 0 THEN 'FAIL' ELSE 'PASS' END,
       COUNT(*) || ' stays missing outcome labels'
FROM processed_data.outcome_labels
WHERE sepsis IS NULL OR mortality IS NULL;

-- 5. Mortality rate plausibility
INSERT INTO processed_data.quality_metrics (check_name, check_category, result, details)
SELECT 'Overall Mortality Rate', 'Plausibility',
       ROUND(AVG(mortality) * 100, 2)::TEXT || '%',
       'Check if rate is between expected 5-15%'
FROM processed_data.outcome_labels;
