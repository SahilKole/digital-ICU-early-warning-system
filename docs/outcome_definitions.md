# Clinical Outcome Definitions

## 1. SEPSIS
- **Definition:** Life-threatening organ dysfunction caused by a dysregulated host response to infection (Sepsis-3).
- **Clinical Criteria:** Suspected infection AND qSOFA score >= 2 (or SOFA score increase of >= 2).
- **Timing & Lead Time:** Diagnosis time is when antibiotics + cultures are ordered within a specific time window. Model will predict 4-12 hours in advance.
- **Data Sources:** Prescriptions, Microbiology events, Vital signs (for qSOFA/SOFA), Diagnoses (ICD codes).
- **ICD Codes:** 038.xx, R65.1x, A40, A41.
- **SQL Logic:**
  ```sql
  -- Pseudocode
  SELECT patient_id, timestamp
  FROM sepsis_labels
  WHERE qsofa_score >= 2 AND infection_flag = 1
  ```
- **Validation Rules:** Check if antibiotic administration and culture orders co-occur within 24h.
- **Example Patients:**
  - *Positive:* 65M admitted for pneumonia, RR rises to 28, SBP drops to 95 (qSOFA=2).
  - *Negative:* 40F with minor UTI, vitals stable (qSOFA=0).
- **Clinical References:** Singer M, et al. The Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). JAMA. 2016.

## 2. RESPIRATORY FAILURE
- **Definition:** Inability of the respiratory system to maintain adequate gas exchange.
- **Clinical Criteria:** Require invasive mechanical ventilation OR Non-Invasive Ventilation (NIV) OR FiO2 >= 50%.
- **Timing & Lead Time:** Event time is the first charted instance of intubation or high-flow support. Predicting 2-8 hours in advance.
- **Data Sources:** Procedure events (intubation), Chart events (ventilator settings, FiO2), Diagnoses (ICD J96.xx).
- **SQL Logic:**
  ```sql
  -- Pseudocode
  SELECT patient_id, min(charttime)
  FROM respiratory_support
  WHERE intubated = 1 OR fio2 >= 50
  ```
- **Validation Rules:** Ignore brief (<1 hour) spikes in oxygen requirements (e.g., during transport).
- **Example Patients:**
  - *Positive:* COPD patient escalating from nasal cannula to BiPAP and then intubated.
- **Clinical References:** Roussos C, Koutsoukou A. Respiratory failure. Eur Respir J. 2003.

## 3. ACUTE KIDNEY INJURY (AKI)
- **Definition:** Sudden episode of kidney failure or damage (KDIGO criteria).
- **Clinical Criteria:** Serum creatinine increase by >= 1.5x baseline within 7 days, OR Urine Output < 0.5 mL/kg/hr for 6 hours.
- **Timing & Lead Time:** Event time is when creatinine crosses the threshold or 6th hour of low UO. Predict 12-24h ahead.
- **Data Sources:** Lab events (creatinine), Output events (urine), Diagnoses (ICD N17.x).
- **SQL Logic:**
  ```sql
  -- Pseudocode
  SELECT patient_id, charttime
  FROM aki_staging
  WHERE cr_ratio >= 1.5 OR uo_6hr_avg < 0.5
  ```
- **Validation Rules:** Must establish a baseline creatinine (lowest in first 24h or pre-admission).
- **Example Patients:**
  - *Positive:* Patient's baseline Cr is 1.0, jumps to 1.6 on day 3.
- **Clinical References:** KDIGO Clinical Practice Guideline for Acute Kidney Injury. 2012.

## 4. CARDIAC COMPLICATIONS
- **Definition:** Acute myocardial infarction or life-threatening arrhythmias during ICU stay.
- **Clinical Criteria:** Troponin > 0.04 ng/mL, or new-onset atrial fibrillation/ventricular tachycardia.
- **Timing & Lead Time:** Time of first elevated troponin lab or arrhythmia charted.
- **Data Sources:** Lab events (Troponin I/T), Chart events (rhythm), Diagnoses (ICD I21.xx).
- **SQL Logic:**
  ```sql
  -- Pseudocode
  SELECT patient_id, charttime
  FROM cardiac_events
  WHERE troponin > 0.04 OR rhythm IN ('VT', 'VF', 'AFIB')
  ```
- **Validation Rules:** Exclude patients admitted specifically for MI as the primary diagnosis.
- **Example Patients:**
  - *Positive:* Sepsis patient who develops new Atrial Fibrillation with RVR.
- **Clinical References:** Thygesen K, et al. Fourth Universal Definition of Myocardial Infarction. Circulation. 2018.

## 5. MORTALITY
- **Definition:** Death occurring during the hospital stay.
- **Clinical Criteria:** Documented date of death or expired discharge status.
- **Timing & Lead Time:** Focus on predicting short-term mortality (within next 24-48h).
- **Data Sources:** Admissions/Patients table (dod/deathtime), eICU hospitaldischargestatus.
- **SQL Logic:**
  ```sql
  -- Pseudocode
  SELECT patient_id, deathtime
  FROM admissions
  WHERE hospital_expire_flag = 1
  ```
- **Validation Rules:** Exclude deaths occurring <12h after ICU admission (often beyond predictive intervention).
- **Example Patients:**
  - *Positive:* Patient transitioned to comfort care and expired.
- **Clinical References:** Standard inpatient outcome measure in critical care literature.
