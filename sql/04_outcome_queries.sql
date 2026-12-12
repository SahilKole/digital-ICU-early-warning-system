-- FILE: sql/04_outcome_queries.sql
-- PURPOSE: Determine outcome labels for deterioration (sepsis, resp fail, aki, cardiac, mortality)

-- Initialize the labels table for the cohort
INSERT INTO processed_data.outcome_labels (stay_id)
SELECT stay_id FROM processed_data.eligible_cohort
ON CONFLICT (stay_id) DO NOTHING;

-- 1. SEPSIS (ICD code approximation)
UPDATE processed_data.outcome_labels ol
SET sepsis = 1,
    sepsis_onset_time = NOW() -- placeholder for actual onset time calculation
FROM processed_data.eligible_cohort c
JOIN raw_data.mimic_diagnoses_icd d ON c.hadm_id = d.hadm_id
WHERE ol.stay_id = c.stay_id
  AND c.source = 'mimic'
  AND (d.icd_code LIKE '038%' OR d.icd_code LIKE 'R651%' OR d.icd_code LIKE 'A40%' OR d.icd_code LIKE 'A41%');

-- (eICU Sepsis via diagnosis string)
UPDATE processed_data.outcome_labels ol
SET sepsis = 1
FROM processed_data.eligible_cohort c
JOIN raw_data.eicu_diagnosis d ON c.stay_id = d.patientunitstayid
WHERE ol.stay_id = c.stay_id
  AND c.source = 'eicu'
  AND LOWER(d.diagnosisstring) LIKE '%sepsis%';

-- 2. RESPIRATORY FAILURE
UPDATE processed_data.outcome_labels ol
SET respiratory_failure = 1
FROM processed_data.eligible_cohort c
JOIN raw_data.mimic_diagnoses_icd d ON c.hadm_id = d.hadm_id
WHERE ol.stay_id = c.stay_id
  AND c.source = 'mimic'
  AND (d.icd_code LIKE 'J96%' OR d.icd_code LIKE '51881%');

-- 3. ACUTE KIDNEY INJURY
UPDATE processed_data.outcome_labels ol
SET aki = 1
FROM processed_data.eligible_cohort c
JOIN raw_data.mimic_diagnoses_icd d ON c.hadm_id = d.hadm_id
WHERE ol.stay_id = c.stay_id
  AND c.source = 'mimic'
  AND (d.icd_code LIKE 'N17%' OR d.icd_code LIKE '584%');

-- 4. CARDIAC COMPLICATIONS
UPDATE processed_data.outcome_labels ol
SET cardiac = 1
FROM processed_data.eligible_cohort c
JOIN raw_data.mimic_diagnoses_icd d ON c.hadm_id = d.hadm_id
WHERE ol.stay_id = c.stay_id
  AND c.source = 'mimic'
  AND (d.icd_code LIKE 'I21%' OR d.icd_code LIKE 'I49%');

-- 5. MORTALITY
-- MIMIC Mortality
UPDATE processed_data.outcome_labels ol
SET mortality = 1,
    death_time = p.dod
FROM processed_data.eligible_cohort c
JOIN raw_data.mimic_patients p ON c.subject_id = p.subject_id
WHERE ol.stay_id = c.stay_id
  AND c.source = 'mimic'
  AND p.dod IS NOT NULL;

-- eICU Mortality
UPDATE processed_data.outcome_labels ol
SET mortality = 1
FROM processed_data.eligible_cohort c
JOIN raw_data.eicu_patient p ON c.stay_id = p.patientunitstayid
WHERE ol.stay_id = c.stay_id
  AND c.source = 'eicu'
  AND p.hospitaldischargestatus = 'Expired';
