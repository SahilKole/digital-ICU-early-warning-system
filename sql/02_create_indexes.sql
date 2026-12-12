-- FILE: sql/02_create_indexes.sql

-- ==========================================
-- MIMIC-IV Indexes
-- ==========================================

-- Admissions
CREATE INDEX idx_mimic_admissions_subject_id ON raw_data.mimic_admissions(subject_id);
COMMENT ON INDEX idx_mimic_admissions_subject_id IS 'Index on subject_id for mimic_admissions';

-- ICU Stays
CREATE INDEX idx_mimic_icustays_subject_id ON raw_data.mimic_icustays(subject_id);
CREATE INDEX idx_mimic_icustays_hadm_id ON raw_data.mimic_icustays(hadm_id);
CREATE INDEX idx_mimic_icustays_intime ON raw_data.mimic_icustays(intime);
COMMENT ON INDEX idx_mimic_icustays_intime IS 'Index on intime for mimic_icustays';

-- Chart Events (Composite and single)
CREATE INDEX idx_mimic_chartevents_stay_id ON raw_data.mimic_chartevents(stay_id);
CREATE INDEX idx_mimic_chartevents_itemid ON raw_data.mimic_chartevents(itemid);
CREATE INDEX idx_mimic_chartevents_stay_id_time ON raw_data.mimic_chartevents(stay_id, charttime);
COMMENT ON INDEX idx_mimic_chartevents_stay_id_time IS 'Composite index on stay_id and charttime for chartevents';

-- Lab Events
CREATE INDEX idx_mimic_labevents_hadm_id ON raw_data.mimic_labevents(hadm_id);
CREATE INDEX idx_mimic_labevents_itemid ON raw_data.mimic_labevents(itemid);
CREATE INDEX idx_mimic_labevents_subject_time ON raw_data.mimic_labevents(subject_id, charttime);
COMMENT ON INDEX idx_mimic_labevents_subject_time IS 'Composite index on subject_id and charttime for labevents';

-- Prescriptions
CREATE INDEX idx_mimic_prescriptions_hadm_id ON raw_data.mimic_prescriptions(hadm_id);
CREATE INDEX idx_mimic_prescriptions_drug ON raw_data.mimic_prescriptions(drug);
COMMENT ON INDEX idx_mimic_prescriptions_drug IS 'Index on drug name for quick lookup';

-- Diagnoses/Procedures
CREATE INDEX idx_mimic_diagnoses_hadm_id ON raw_data.mimic_diagnoses_icd(hadm_id);
CREATE INDEX idx_mimic_diagnoses_icd_code ON raw_data.mimic_diagnoses_icd(icd_code);
CREATE INDEX idx_mimic_procedures_hadm_id ON raw_data.mimic_procedures_icd(hadm_id);

-- Input/Output
CREATE INDEX idx_mimic_inputevents_stay_id ON raw_data.mimic_inputevents(stay_id);
CREATE INDEX idx_mimic_inputevents_itemid ON raw_data.mimic_inputevents(itemid);
CREATE INDEX idx_mimic_outputevents_stay_id ON raw_data.mimic_outputevents(stay_id);
CREATE INDEX idx_mimic_outputevents_itemid ON raw_data.mimic_outputevents(itemid);


-- ==========================================
-- eICU Indexes
-- ==========================================

-- Patient
CREATE INDEX idx_eicu_patient_hospitalid ON raw_data.eicu_patient(hospitalid);
COMMENT ON INDEX idx_eicu_patient_hospitalid IS 'Index on hospitalid for eicu_patient';

-- Vital Periodic
CREATE INDEX idx_eicu_vitalperiodic_stay_id ON raw_data.eicu_vitalperiodic(patientunitstayid);
CREATE INDEX idx_eicu_vitalperiodic_stay_offset ON raw_data.eicu_vitalperiodic(patientunitstayid, observationoffset);
COMMENT ON INDEX idx_eicu_vitalperiodic_stay_offset IS 'Composite index for temporal vital query';

-- Labs
CREATE INDEX idx_eicu_lab_stay_id ON raw_data.eicu_lab(patientunitstayid);
CREATE INDEX idx_eicu_lab_name ON raw_data.eicu_lab(labname);
CREATE INDEX idx_eicu_lab_stay_offset ON raw_data.eicu_lab(patientunitstayid, labresultoffset);

-- Medications
CREATE INDEX idx_eicu_medication_stay_id ON raw_data.eicu_medication(patientunitstayid);
CREATE INDEX idx_eicu_medication_drugname ON raw_data.eicu_medication(drugname);

-- Diagnoses
CREATE INDEX idx_eicu_diagnosis_stay_id ON raw_data.eicu_diagnosis(patientunitstayid);
CREATE INDEX idx_eicu_diagnosis_string ON raw_data.eicu_diagnosis(diagnosisstring);
CREATE INDEX idx_eicu_diagnosis_icd9code ON raw_data.eicu_diagnosis(icd9code);


-- ==========================================
-- Processed Data Indexes
-- ==========================================
CREATE INDEX idx_eligible_cohort_source ON processed_data.eligible_cohort(source);
CREATE INDEX idx_outcome_labels_sepsis ON processed_data.outcome_labels(sepsis) WHERE sepsis = 1;
CREATE INDEX idx_vital_signs_hourly_stay_time ON features.vital_signs_hourly(stay_id, measurement_time);
CREATE INDEX idx_lab_values_stay_time ON features.lab_values(stay_id, measurement_time);
