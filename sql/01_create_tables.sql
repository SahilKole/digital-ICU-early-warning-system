-- FILE: sql/01_create_tables.sql

-- ==========================================
-- RAW_DATA SCHEMA TABLES (MIMIC-IV)
-- ==========================================

DROP TABLE IF EXISTS raw_data.mimic_admissions CASCADE;
CREATE TABLE raw_data.mimic_admissions (
    subject_id INT NOT NULL,
    hadm_id INT PRIMARY KEY,
    admittime TIMESTAMP,
    dischtime TIMESTAMP,
    deathtime TIMESTAMP,
    admission_type VARCHAR(50),
    admission_location VARCHAR(100),
    discharge_location VARCHAR(100),
    insurance VARCHAR(50),
    language VARCHAR(10),
    marital_status VARCHAR(50),
    race VARCHAR(100)
);
COMMENT ON TABLE raw_data.mimic_admissions IS 'Hospital admissions from MIMIC-IV';

DROP TABLE IF EXISTS raw_data.mimic_patients CASCADE;
CREATE TABLE raw_data.mimic_patients (
    subject_id INT PRIMARY KEY,
    gender CHAR(1),
    anchor_age INT,
    anchor_year INT,
    anchor_year_group VARCHAR(20),
    dod DATE
);
COMMENT ON TABLE raw_data.mimic_patients IS 'Patient demographics from MIMIC-IV';

DROP TABLE IF EXISTS raw_data.mimic_icustays CASCADE;
CREATE TABLE raw_data.mimic_icustays (
    subject_id INT NOT NULL,
    hadm_id INT NOT NULL,
    stay_id INT PRIMARY KEY,
    first_careunit VARCHAR(100),
    last_careunit VARCHAR(100),
    intime TIMESTAMP NOT NULL,
    outtime TIMESTAMP NOT NULL,
    los NUMERIC,
    FOREIGN KEY (hadm_id) REFERENCES raw_data.mimic_admissions(hadm_id) DEFERRABLE INITIALLY DEFERRED,
    FOREIGN KEY (subject_id) REFERENCES raw_data.mimic_patients(subject_id) DEFERRABLE INITIALLY DEFERRED
);
COMMENT ON TABLE raw_data.mimic_icustays IS 'ICU stays from MIMIC-IV';

DROP TABLE IF EXISTS raw_data.mimic_chartevents CASCADE;
CREATE TABLE raw_data.mimic_chartevents (
    subject_id INT NOT NULL,
    hadm_id INT NOT NULL,
    stay_id INT NOT NULL,
    itemid INT NOT NULL,
    charttime TIMESTAMP NOT NULL,
    storetime TIMESTAMP,
    value VARCHAR(200),
    valuenum NUMERIC,
    valueuom VARCHAR(50),
    warning INT
);
COMMENT ON TABLE raw_data.mimic_chartevents IS 'Charted events (vitals, etc) from MIMIC-IV';

DROP TABLE IF EXISTS raw_data.mimic_labevents CASCADE;
CREATE TABLE raw_data.mimic_labevents (
    labevent_id INT PRIMARY KEY,
    subject_id INT NOT NULL,
    hadm_id INT,
    specimen_id INT,
    itemid INT NOT NULL,
    charttime TIMESTAMP NOT NULL,
    storetime TIMESTAMP,
    value VARCHAR(200),
    valuenum NUMERIC,
    valueuom VARCHAR(50),
    ref_range_lower NUMERIC,
    ref_range_upper NUMERIC,
    flag VARCHAR(20),
    priority VARCHAR(20),
    comments TEXT,
    FOREIGN KEY (subject_id) REFERENCES raw_data.mimic_patients(subject_id) DEFERRABLE INITIALLY DEFERRED
);
COMMENT ON TABLE raw_data.mimic_labevents IS 'Lab events from MIMIC-IV';

DROP TABLE IF EXISTS raw_data.mimic_d_items CASCADE;
CREATE TABLE raw_data.mimic_d_items (
    itemid INT PRIMARY KEY,
    label VARCHAR(200),
    abbreviation VARCHAR(100),
    linksto VARCHAR(50),
    category VARCHAR(100),
    unitname VARCHAR(100),
    param_type VARCHAR(30),
    lownormalvalue NUMERIC,
    highnormalvalue NUMERIC
);
COMMENT ON TABLE raw_data.mimic_d_items IS 'Dictionary of chart event items';

DROP TABLE IF EXISTS raw_data.mimic_d_labitems CASCADE;
CREATE TABLE raw_data.mimic_d_labitems (
    itemid INT PRIMARY KEY,
    label VARCHAR(100),
    fluid VARCHAR(100),
    category VARCHAR(100)
);
COMMENT ON TABLE raw_data.mimic_d_labitems IS 'Dictionary of lab event items';

DROP TABLE IF EXISTS raw_data.mimic_prescriptions CASCADE;
CREATE TABLE raw_data.mimic_prescriptions (
    subject_id INT NOT NULL,
    hadm_id INT NOT NULL,
    pharmacy_id INT,
    poe_id VARCHAR(25),
    poe_seq INT,
    starttime TIMESTAMP,
    stoptime TIMESTAMP,
    drug_type VARCHAR(100),
    drug VARCHAR(200),
    formulary_drug_cd VARCHAR(100),
    gsn VARCHAR(200),
    ndc VARCHAR(25),
    prod_strength VARCHAR(200),
    form_rx VARCHAR(25),
    dose_val_rx VARCHAR(100),
    dose_unit_rx VARCHAR(50),
    form_val_disp VARCHAR(100),
    form_unit_disp VARCHAR(50),
    doses_per_24_hrs NUMERIC,
    route VARCHAR(50),
    FOREIGN KEY (hadm_id) REFERENCES raw_data.mimic_admissions(hadm_id) DEFERRABLE INITIALLY DEFERRED
);
COMMENT ON TABLE raw_data.mimic_prescriptions IS 'Prescriptions from MIMIC-IV';

DROP TABLE IF EXISTS raw_data.mimic_procedures_icd CASCADE;
CREATE TABLE raw_data.mimic_procedures_icd (
    subject_id INT NOT NULL,
    hadm_id INT NOT NULL,
    seq_num INT,
    chartdate DATE,
    icd_code VARCHAR(10),
    icd_version INT,
    FOREIGN KEY (hadm_id) REFERENCES raw_data.mimic_admissions(hadm_id) DEFERRABLE INITIALLY DEFERRED
);
COMMENT ON TABLE raw_data.mimic_procedures_icd IS 'ICD procedures from MIMIC-IV';

DROP TABLE IF EXISTS raw_data.mimic_diagnoses_icd CASCADE;
CREATE TABLE raw_data.mimic_diagnoses_icd (
    subject_id INT NOT NULL,
    hadm_id INT NOT NULL,
    seq_num INT,
    icd_code VARCHAR(10),
    icd_version INT,
    FOREIGN KEY (hadm_id) REFERENCES raw_data.mimic_admissions(hadm_id) DEFERRABLE INITIALLY DEFERRED
);
COMMENT ON TABLE raw_data.mimic_diagnoses_icd IS 'ICD diagnoses from MIMIC-IV';

DROP TABLE IF EXISTS raw_data.mimic_inputevents CASCADE;
CREATE TABLE raw_data.mimic_inputevents (
    subject_id INT NOT NULL,
    hadm_id INT NOT NULL,
    stay_id INT NOT NULL,
    starttime TIMESTAMP,
    endtime TIMESTAMP,
    storetime TIMESTAMP,
    itemid INT NOT NULL,
    amount NUMERIC,
    amountuom VARCHAR(30),
    rate NUMERIC,
    rateuom VARCHAR(30),
    orderid INT,
    linkorderid INT,
    ordercategoryname VARCHAR(100),
    secondaryordercategoryname VARCHAR(100),
    ordercomponenttypedescription VARCHAR(200),
    ordercategorydescription VARCHAR(100),
    patientweight NUMERIC,
    totalamount NUMERIC,
    totalamountuom VARCHAR(50),
    isopenbag SMALLINT,
    continueinnextdept SMALLINT,
    statusdescription VARCHAR(30),
    originalamount NUMERIC,
    originalrate NUMERIC,
    FOREIGN KEY (stay_id) REFERENCES raw_data.mimic_icustays(stay_id) DEFERRABLE INITIALLY DEFERRED
);
COMMENT ON TABLE raw_data.mimic_inputevents IS 'Input events from MIMIC-IV';

DROP TABLE IF EXISTS raw_data.mimic_outputevents CASCADE;
CREATE TABLE raw_data.mimic_outputevents (
    subject_id INT NOT NULL,
    hadm_id INT NOT NULL,
    stay_id INT NOT NULL,
    charttime TIMESTAMP NOT NULL,
    storetime TIMESTAMP,
    itemid INT NOT NULL,
    value NUMERIC,
    valueuom VARCHAR(30),
    FOREIGN KEY (stay_id) REFERENCES raw_data.mimic_icustays(stay_id) DEFERRABLE INITIALLY DEFERRED
);
COMMENT ON TABLE raw_data.mimic_outputevents IS 'Output events from MIMIC-IV';

-- ==========================================
-- RAW_DATA SCHEMA TABLES (eICU)
-- ==========================================

DROP TABLE IF EXISTS raw_data.eicu_patient CASCADE;
CREATE TABLE raw_data.eicu_patient (
    patientunitstayid INT PRIMARY KEY,
    patienthealthsystemstayid INT,
    gender VARCHAR(25),
    age VARCHAR(10),
    ethnicity VARCHAR(50),
    hospitalid INT,
    wardid INT,
    apacheadmissiondx TEXT,
    admissionheight NUMERIC,
    hospitaladmittime24 VARCHAR(8),
    hospitaladmitoffset INT,
    hospitaladmitsource VARCHAR(30),
    hospitaldischargeyear INT,
    hospitaldischargeoffset INT,
    hospitaldischargelocation VARCHAR(100),
    hospitaldischargestatus VARCHAR(10),
    unittype VARCHAR(50),
    unitadmittime24 VARCHAR(8),
    unitadmitsource VARCHAR(30),
    unitvisitnumber INT,
    unitstaytype VARCHAR(15),
    admissionweight NUMERIC,
    dischargeweight NUMERIC,
    unitdischargeoffset INT,
    unitdischargelocation VARCHAR(60),
    unitdischargestatus VARCHAR(10)
);
COMMENT ON TABLE raw_data.eicu_patient IS 'Patient ICU stays from eICU';

DROP TABLE IF EXISTS raw_data.eicu_vitalperiodic CASCADE;
CREATE TABLE raw_data.eicu_vitalperiodic (
    patientunitstayid INT NOT NULL,
    vitalperiodicid INT PRIMARY KEY,
    observationoffset INT NOT NULL,
    temperature NUMERIC,
    sao2 INT,
    heartrate INT,
    respiration INT,
    cvp INT,
    etco2 INT,
    systemicsystolic INT,
    systemicdiastolic INT,
    systemicmean INT,
    pasystolic INT,
    padiastolic INT,
    pamean INT,
    st1 NUMERIC,
    st2 NUMERIC,
    st3 NUMERIC,
    icp INT,
    FOREIGN KEY (patientunitstayid) REFERENCES raw_data.eicu_patient(patientunitstayid) DEFERRABLE INITIALLY DEFERRED
);
COMMENT ON TABLE raw_data.eicu_vitalperiodic IS 'Periodic vital signs from eICU';

DROP TABLE IF EXISTS raw_data.eicu_lab CASCADE;
CREATE TABLE raw_data.eicu_lab (
    patientunitstayid INT NOT NULL,
    labid INT PRIMARY KEY,
    labresultoffset INT NOT NULL,
    labtypeid NUMERIC,
    labname VARCHAR(256),
    labresult NUMERIC,
    labresulttext VARCHAR(255),
    labmeasurenamesystem VARCHAR(255),
    labmeasurenameinterface VARCHAR(255),
    labresultrevisedoffset INT,
    FOREIGN KEY (patientunitstayid) REFERENCES raw_data.eicu_patient(patientunitstayid) DEFERRABLE INITIALLY DEFERRED
);
COMMENT ON TABLE raw_data.eicu_lab IS 'Lab results from eICU';

DROP TABLE IF EXISTS raw_data.eicu_medication CASCADE;
CREATE TABLE raw_data.eicu_medication (
    patientunitstayid INT NOT NULL,
    medicationid INT PRIMARY KEY,
    drugorderoffset INT,
    drugstartoffset INT,
    drugivadmixture VARCHAR(200),
    drugordercancelled VARCHAR(5),
    drugname VARCHAR(200),
    drughiclseqno INT,
    dosage VARCHAR(200),
    routeadmin VARCHAR(100),
    frequency VARCHAR(200),
    loadingdose VARCHAR(100),
    prn VARCHAR(5),
    drugstopoffset INT,
    FOREIGN KEY (patientunitstayid) REFERENCES raw_data.eicu_patient(patientunitstayid) DEFERRABLE INITIALLY DEFERRED
);
COMMENT ON TABLE raw_data.eicu_medication IS 'Medication orders from eICU';

DROP TABLE IF EXISTS raw_data.eicu_diagnosis CASCADE;
CREATE TABLE raw_data.eicu_diagnosis (
    patientunitstayid INT NOT NULL,
    diagnosisid INT PRIMARY KEY,
    diagnosisoffset INT,
    diagnosisstring TEXT,
    icd9code VARCHAR(100),
    diagnosispriority VARCHAR(10),
    FOREIGN KEY (patientunitstayid) REFERENCES raw_data.eicu_patient(patientunitstayid) DEFERRABLE INITIALLY DEFERRED
);
COMMENT ON TABLE raw_data.eicu_diagnosis IS 'Diagnoses from eICU';

-- ==========================================
-- PROCESSED_DATA SCHEMA TABLES
-- ==========================================

DROP TABLE IF EXISTS processed_data.eligible_cohort CASCADE;
CREATE TABLE processed_data.eligible_cohort (
    subject_id INT,
    hadm_id INT,
    stay_id INT PRIMARY KEY,
    age INT,
    gender CHAR(1),
    los_hours NUMERIC,
    intime TIMESTAMP,
    outtime TIMESTAMP,
    first_careunit VARCHAR(100),
    source VARCHAR(10),
    created_at TIMESTAMP DEFAULT NOW()
);
COMMENT ON TABLE processed_data.eligible_cohort IS 'Final extracted patient cohort eligible for prediction modeling';

DROP TABLE IF EXISTS processed_data.outcome_labels CASCADE;
CREATE TABLE processed_data.outcome_labels (
    stay_id INT PRIMARY KEY,
    sepsis SMALLINT DEFAULT 0,
    respiratory_failure SMALLINT DEFAULT 0,
    aki SMALLINT DEFAULT 0,
    cardiac SMALLINT DEFAULT 0,
    mortality SMALLINT DEFAULT 0,
    sepsis_onset_time TIMESTAMP,
    resp_failure_onset_time TIMESTAMP,
    aki_onset_time TIMESTAMP,
    cardiac_onset_time TIMESTAMP,
    death_time TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    FOREIGN KEY (stay_id) REFERENCES processed_data.eligible_cohort(stay_id) DEFERRABLE INITIALLY DEFERRED
);
COMMENT ON TABLE processed_data.outcome_labels IS 'Deterioration outcome labels for the eligible cohort';

DROP TABLE IF EXISTS processed_data.quality_metrics CASCADE;
CREATE TABLE processed_data.quality_metrics (
    check_id SERIAL PRIMARY KEY,
    check_name VARCHAR(100),
    check_category VARCHAR(50),
    result VARCHAR(20),
    details TEXT,
    run_timestamp TIMESTAMP DEFAULT NOW()
);
COMMENT ON TABLE processed_data.quality_metrics IS 'Data quality validation results';

-- ==========================================
-- FEATURES SCHEMA TABLES
-- ==========================================

DROP TABLE IF EXISTS features.vital_signs_hourly CASCADE;
CREATE TABLE features.vital_signs_hourly (
    stay_id INT NOT NULL,
    hour_bucket INT NOT NULL,
    measurement_time TIMESTAMP,
    heart_rate NUMERIC,
    sbp NUMERIC,
    dbp NUMERIC,
    map NUMERIC,
    resp_rate NUMERIC,
    temperature NUMERIC,
    spo2 NUMERIC,
    fio2 NUMERIC,
    ph NUMERIC,
    PRIMARY KEY (stay_id, hour_bucket),
    FOREIGN KEY (stay_id) REFERENCES processed_data.eligible_cohort(stay_id) DEFERRABLE INITIALLY DEFERRED
);
COMMENT ON TABLE features.vital_signs_hourly IS 'Hourly aggregated vital signs';

DROP TABLE IF EXISTS features.lab_values CASCADE;
CREATE TABLE features.lab_values (
    stay_id INT NOT NULL,
    measurement_time TIMESTAMP,
    lactate NUMERIC,
    creatinine NUMERIC,
    bun NUMERIC,
    wbc NUMERIC,
    hemoglobin NUMERIC,
    platelets NUMERIC,
    bilirubin NUMERIC,
    alt NUMERIC,
    ast NUMERIC,
    sodium NUMERIC,
    potassium NUMERIC,
    procalcitonin NUMERIC,
    FOREIGN KEY (stay_id) REFERENCES processed_data.eligible_cohort(stay_id) DEFERRABLE INITIALLY DEFERRED
);
COMMENT ON TABLE features.lab_values IS 'Processed lab values';

DROP TABLE IF EXISTS features.demographics CASCADE;
CREATE TABLE features.demographics (
    stay_id INT PRIMARY KEY,
    age INT,
    gender CHAR(1),
    bmi NUMERIC,
    apache_iii_score NUMERIC,
    charlson_comorbidity_index INT,
    icu_type VARCHAR(50),
    FOREIGN KEY (stay_id) REFERENCES processed_data.eligible_cohort(stay_id) DEFERRABLE INITIALLY DEFERRED
);
COMMENT ON TABLE features.demographics IS 'Demographic and static clinical features';

DROP TABLE IF EXISTS features.medication_flags CASCADE;
CREATE TABLE features.medication_flags (
    stay_id INT PRIMARY KEY,
    vasopressor_use SMALLINT DEFAULT 0,
    antibiotic_use SMALLINT DEFAULT 0,
    mechanical_ventilation SMALLINT DEFAULT 0,
    iv_fluid_balance NUMERIC,
    diuretic_use SMALLINT DEFAULT 0,
    FOREIGN KEY (stay_id) REFERENCES processed_data.eligible_cohort(stay_id) DEFERRABLE INITIALLY DEFERRED
);
COMMENT ON TABLE features.medication_flags IS 'Medication and intervention flags';
