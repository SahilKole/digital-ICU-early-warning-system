-- FILE: sql/03_cohort_extraction.sql
-- PURPOSE: Extract the eligible cohort based on inclusion/exclusion criteria

-- CTEs to extract candidate stays from both databases, applying exclusion rules
WITH mimic_cohort AS (
    SELECT
        i.subject_id,
        i.hadm_id,
        i.stay_id,
        p.anchor_age + (EXTRACT(YEAR FROM i.intime) - p.anchor_year) AS age,
        p.gender,
        i.los * 24 AS los_hours,
        i.intime,
        i.outtime,
        i.first_careunit,
        'mimic' AS source,
        ROW_NUMBER() OVER(PARTITION BY i.hadm_id ORDER BY i.intime) as icu_seq
    FROM raw_data.mimic_icustays i
    JOIN raw_data.mimic_patients p ON i.subject_id = p.subject_id
    WHERE i.los * 24 >= 12
      AND i.los <= 365
),
eicu_cohort AS (
    SELECT
        NULL::INT AS subject_id,
        hospitalid AS hadm_id,
        patientunitstayid AS stay_id,
        CASE
            WHEN age = '> 89' THEN 90
            WHEN age = '' THEN NULL
            ELSE CAST(age AS INT)
        END AS age,
        gender,
        unitdischargeoffset / 60.0 AS los_hours,
        -- Approximate timestamp logic for eicu if needed, typically offset-based
        -- using dummy timestamp for structural compatibility
        CURRENT_TIMESTAMP + (hospitaladmitoffset || ' minutes')::interval AS intime,
        CURRENT_TIMESTAMP + (unitdischargeoffset || ' minutes')::interval AS outtime,
        unittype AS first_careunit,
        'eicu' AS source,
        ROW_NUMBER() OVER(PARTITION BY hospitalid ORDER BY hospitaladmitoffset) as icu_seq
    FROM raw_data.eicu_patient
    WHERE (unitdischargeoffset / 60.0) >= 12
      AND (unitdischargeoffset / 60.0 / 24.0) <= 365
),
combined_cohort AS (
    SELECT * FROM mimic_cohort WHERE icu_seq = 1 AND age >= 18
    UNION ALL
    SELECT * FROM eicu_cohort WHERE icu_seq = 1 AND age >= 18
),
palliative_care_exclusions AS (
    -- Exclude MIMIC terminal/palliative care (Z51.5, V66.7)
    SELECT DISTINCT hadm_id 
    FROM raw_data.mimic_diagnoses_icd 
    WHERE icd_code IN ('Z515', 'V667', 'Z51.5', 'V66.7')
),
cohort_filtered AS (
    SELECT c.* 
    FROM combined_cohort c
    LEFT JOIN palliative_care_exclusions p ON c.hadm_id = p.hadm_id AND c.source = 'mimic'
    WHERE p.hadm_id IS NULL
)
-- Additional exclusions for vital signs density and missingness can be applied here
-- Simplified for this script structure; typically involves joining with aggregates of vitals
INSERT INTO processed_data.eligible_cohort (
    subject_id,
    hadm_id,
    stay_id,
    age,
    gender,
    los_hours,
    intime,
    outtime,
    first_careunit,
    source
)
SELECT 
    subject_id,
    hadm_id,
    stay_id,
    age,
    gender,
    los_hours,
    intime,
    outtime,
    first_careunit,
    source
FROM cohort_filtered;
