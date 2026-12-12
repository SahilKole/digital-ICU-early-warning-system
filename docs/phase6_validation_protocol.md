# Phase 6: Clinical Validation Protocol

**ICU Risk Prediction System - Prospective Clinical Validation Study**

**Protocol Version:** 1.0  
**Date:** 2026-10-17  
**Status:** DRAFT - AWAITING IRB APPROVAL

---

## 1. Objectives

### 1.1 Primary Objective

Evaluate the discrimination performance of the ICU Risk Prediction System for each of five outcomes in a prospective clinical cohort.

**Primary Endpoints:**
- Area Under the Receiver Operating Characteristic curve (AUROC) for each outcome:
  - Sepsis
  - Respiratory failure
  - Acute kidney injury (AKI)
  - Cardiac events
  - In-hospital mortality

### 1.2 Secondary Objectives

1. **Lead Time Analysis**: Measure the time interval between the first risk alert and documented clinical event occurrence
2. **False Alert Rate**: Quantify the frequency of alerts not followed by documented events within the prediction window
3. **Clinician Usability**: Assess end-user acceptance and usability via standardized questionnaire

**Secondary Endpoints:**
- Lead time in hours (median and interquartile range) per outcome
- False alert rate per 100 patient-days of observation
- System Usability Scale (SUS) score (mean and 95% CI)

---

## 2. Study Design

### 2.1 Design Type

**Prospective observational cohort study** with two phases:

**Phase 1 (Silent Mode):** 
- Duration: First 30 days or 100 patient admissions, whichever occurs first
- The system generates predictions but displays outputs **only to the research team**
- Bedside clinicians and nursing staff do **not** see predictions
- Purpose: Establish baseline performance and identify technical issues before clinical exposure

**Phase 2 (Active Monitoring - Conditional):**
- Initiated **only after** successful Phase 1 safety review
- Predictions displayed to clinical staff via the user interface
- Continued prospective data collection with clinical access

### 2.2 Rationale for Silent Mode

The model was developed and validated on retrospective data. Silent mode operation allows:
1. Verification of real-time data pipeline integrity
2. Assessment of alert frequency and system stability
3. Safety review by research team before clinical staff exposure
4. Baseline measurement without potential observer effect

### 2.3 Transition Criteria (Silent → Active)

Phase 2 will commence only if **all** of the following are met:
- Technical stability: System uptime ≥95% during Phase 1
- Data completeness: ≥90% of required features available for predictions
- Safety review: No evidence of systematic prediction errors identified by research team
- Approval: Written confirmation from study PI and safety monitor

---

## 3. Setting and Ethics

### 3.1 Study Setting

**Site:** [Institution Name], Adult Intensive Care Units  
**Unit Types:** Medical ICU (MICU), Surgical ICU (SICU), Cardiac ICU (CCU)  
**Bed Capacity:** [Specify]  
**Annual ICU Admissions:** [Specify]

### 3.2 Ethical Approval

**IRB/Research Ethics Committee Approval:** **REQUIRED BEFORE ANY PATIENT ENROLLMENT**

**Status:** Pending submission  
**Approval Number:** [PLACEHOLDER - NO ENROLLMENT WITHOUT APPROVED PROTOCOL]  
**Date of Approval:** [PENDING]

**⚠️ CRITICAL:** No patient may be enrolled, and no data collection may begin, until written IRB approval is obtained and documented in this protocol.

### 3.3 Informed Consent

**Phase 1 (Silent Mode):**
- Consent type: Waiver of informed consent (to be requested from IRB)
- Justification: Minimal risk observational study; no intervention; predictions not shown to clinical staff; does not affect clinical care
- All data de-identified for research team review

**Phase 2 (Active Monitoring):**
- Consent approach: To be determined based on IRB guidance
- Options: (a) Waiver for observational decision support, or (b) Opt-out consent posted in ICU
- Final approach subject to IRB determination

### 3.4 Protocol Registration

**ClinicalTrials.gov Registration:** Required prior to first enrollment  
**Registration Number:** [PENDING]

---

## 4. Eligibility Criteria

### 4.1 Inclusion Criteria

Consistent with `docs/cohort_criteria.md`:

1. **Age:** ≥18 years at time of ICU admission
2. **ICU Admission:** New admission to MICU, SICU, or CCU during study period
3. **ICU Stay Duration:** Expected stay ≥24 hours (per admitting clinician assessment)
4. **Data Availability:** Sufficient baseline data for model input:
   - At least 12 hours of vital signs monitoring
   - At least one set of laboratory values within 24 hours of admission

### 4.2 Exclusion Criteria

1. **Re-admissions:** Patients readmitted to ICU during the same hospitalization (only index ICU admission included)
2. **Transfers:** Direct transfers from another ICU with <4 hours in the study ICU
3. **End-of-Life Care:** Patients with do-not-resuscitate (DNR) or comfort-measures-only orders at the time of ICU admission
4. **Insufficient Data:** Patients for whom required vital signs or laboratory data are not available within the first 24 hours
5. **Study Withdrawal:** Patients (or legally authorized representatives) who explicitly decline participation (Phase 2 only)

### 4.3 Patient Timeline

**Enrollment Window:** From ICU admission through first 24 hours  
**Observation Period:** From enrollment until ICU discharge, hospital discharge, death, or study end date (whichever occurs first)  
**Maximum Follow-up:** 30 days from ICU admission or until hospital discharge

---

## 5. Endpoints and Definitions

### 5.1 Primary Endpoints: Discrimination Performance

#### 5.1.1 Outcome Definitions

All outcomes defined as occurring **within 72 hours** of prediction time (24-hour rolling prediction window).

**Sepsis:**
- Definition: Sepsis-3 criteria (suspected infection + SOFA score increase ≥2 points)
- Documentation: ICD-10 code (A40.x, A41.x) OR sepsis order set activation OR physician documentation of "sepsis" in clinical notes
- Onset time: Time of first documented SOFA score meeting criteria OR time of sepsis order set activation

**Respiratory Failure:**
- Definition: New requirement for invasive mechanical ventilation OR non-invasive positive pressure ventilation (NIPPV)
- Exclusion: Elective intubation for procedure
- Documentation: Ventilator start time in respiratory therapy records
- Onset time: Time of intubation or NIPPV initiation

**Acute Kidney Injury (AKI):**
- Definition: KDIGO Stage 2 or higher
  - Stage 2: Serum creatinine 2.0-2.9× baseline OR urine output <0.5 mL/kg/h for ≥12 hours
  - Stage 3: Serum creatinine ≥3.0× baseline OR initiation of renal replacement therapy
- Baseline creatinine: Lowest value in prior 7 days or at admission if no prior value
- Onset time: Time of laboratory draw showing criteria OR RRT initiation time

**Cardiac Events:**
- Definition: Any of the following:
  - Cardiac arrest (code blue activation)
  - New-onset sustained ventricular tachycardia or ventricular fibrillation
  - Acute myocardial infarction (troponin >99th percentile + ischemic symptoms/ECG changes)
  - Cardiogenic shock (SBP <90 mmHg + signs of hypoperfusion despite adequate fluid resuscitation)
- Documentation: Code blue record, ECG interpretation, cardiology consultation note, or troponin results with clinical correlation
- Onset time: Time of event documentation

**In-Hospital Mortality:**
- Definition: Death occurring during the same hospital admission, regardless of location (ICU or ward)
- Documentation: Death certificate or discharge disposition = "expired"
- Onset time: Time of death as recorded in medical record

#### 5.1.2 Performance Metrics

**Area Under the Receiver Operating Characteristic Curve (AUROC):**
- Calculated for each outcome independently
- Interpretation: Probability that a randomly selected patient with the outcome has a higher predicted risk than a randomly selected patient without the outcome
- Reported with 95% confidence interval (bootstrap with 1,000 iterations)

**Area Under the Precision-Recall Curve (AUPRC):**
- Calculated for each outcome independently
- More informative than AUROC for imbalanced outcomes
- Reported with 95% confidence interval (bootstrap with 1,000 iterations)

**Outcome Prevalence:**
- Calculated as: (Number of patients with outcome) / (Total patients enrolled)
- Reported as percentage with 95% confidence interval (Wilson score method)

**Calibration:**
- Assessed via calibration plots (predicted probability vs. observed frequency in deciles)
- Hosmer-Lemeshow goodness-of-fit test (p-value reported; p<0.05 indicates miscalibration)
- Brier score (mean squared difference between predicted probabilities and outcomes)

### 5.2 Secondary Endpoints

#### 5.2.1 Lead Time

**Definition:** Time interval between the **first alert** and the **documented event onset**

**First Alert Definition:**
- The earliest time point at which the predicted risk score **first crosses** the pre-specified threshold for a given outcome
- Threshold values (from Phase 3 validation):
  - HIGH risk: ≥60/100
  - CRITICAL risk: ≥80/100
- Once an alert fires, subsequent alerts for the same outcome in the same patient are not counted as "first alerts"

**Lead Time Calculation:**
- Lead time (hours) = Event onset time - First alert time
- Calculated only for patients who experienced the outcome
- Negative values: Outcome occurred before alert (late detection)
- Zero: Alert and outcome occurred simultaneously (same hour)
- Positive values: Alert preceded outcome (early warning)

**Reporting:**
- Median lead time with interquartile range (IQR) per outcome
- Proportion of events with positive lead time (alert before event)
- Stratified by alert threshold (HIGH vs. CRITICAL)

#### 5.2.2 False Alert Rate

**Definition:** Rate of alerts **not followed** by the corresponding outcome within the prediction window

**False Alert:**
- An alert (risk score ≥ threshold) that is **not** followed by the corresponding outcome within 72 hours
- Example: Sepsis alert at hour 10, but no sepsis documented by hour 82 (10 + 72)

**Alert Rate Calculation:**
- **Numerator:** Total number of false alerts across all patients and outcomes
- **Denominator:** Total patient-days of observation
  - Patient-day = 24 hours of ICU monitoring
  - Partial days counted proportionally (e.g., 12 hours = 0.5 patient-days)
- **Metric:** False alerts per 100 patient-days

**Reporting:**
- Overall false alert rate per 100 patient-days (95% CI via Poisson distribution)
- Stratified by outcome
- Stratified by threshold (HIGH vs. CRITICAL)

**Alert Fatigue Assessment:**
- Alert burden: Total alerts (true + false) per patient-day
- Alert rate comparison: Phase 1 vs. Phase 2 (if different)

#### 5.2.3 Clinician Usability

**Instrument:** System Usability Scale (SUS)

**Administration:**
- Participants: Attending physicians, fellows, residents, and ICU nurses who interacted with the system during Phase 2
- Timing: End of Phase 2 participation (or end of study period)
- Method: Anonymous electronic survey

**SUS Questionnaire (10 items, 5-point Likert scale):**

1. I think that I would like to use this system frequently
2. I found the system unnecessarily complex
3. I thought the system was easy to use
4. I think that I would need the support of a technical person to be able to use this system
5. I found the various functions in this system were well integrated
6. I thought there was too much inconsistency in this system
7. I would imagine that most people would learn to use this system very quickly
8. I found the system very cumbersome to use
9. I felt very confident using the system
10. I needed to learn a lot of things before I could get going with this system

**Scoring:**
- Each item scored 0-4
- Odd items (1,3,5,7,9): Score = Response - 1
- Even items (2,4,6,8,10): Score = 5 - Response
- Total SUS score = (Sum of all items) × 2.5
- Range: 0-100 (higher is better)

**Interpretation:**
- ≥80: Excellent
- 68-79: Good
- <68: Poor

**Reporting:**
- Mean SUS score with 95% CI
- Proportion scoring ≥68 (acceptable threshold)
- Stratified by role (physician vs. nurse) and experience level

**Qualitative Feedback:**
- Optional free-text comments collected
- Thematic analysis for common usability concerns
- Not a primary endpoint; used for system improvement

---

## 6. Sample Size Determination

### 6.1 Method

Sample size calculated using the **method for confidence interval precision around AUROC estimates** (Hanley & McNeil, 1982; Obuchowski & Lieber, 1998).

### 6.2 Primary Endpoint: AUROC Precision

**Target:** 95% confidence interval half-width ≤0.05 for each outcome

**Formula** (for a single outcome):

```
n = [(Z_α/2)² × AUROC × (1 - AUROC)] / [(W² × p × (1-p))]
```

Where:
- **n** = required sample size (total patients)
- **Z_α/2** = 1.96 (for 95% confidence interval)
- **AUROC** = anticipated AUROC (from Phase 3 retrospective validation)
- **W** = desired half-width of confidence interval = 0.05
- **p** = anticipated outcome prevalence

### 6.3 Assumptions

Based on Phase 3 test set performance:

| Outcome | AUROC (Phase 3) | Prevalence (Phase 3) | Assumed Prevalence |
|---------|-----------------|----------------------|--------------------|
| Sepsis | 0.755 | 3.1% | 5% (conservative) |
| Respiratory Failure | 0.624 | 1.0% | 2% (conservative) |
| AKI | 0.826 | 2.2% | 3% (conservative) |
| Cardiac Events | 0.678 | 1.0% | 2% (conservative) |
| Mortality | 0.630 | 1.0% | 2% (conservative) |

**Justification for prevalence assumptions:**
- Phase 3 used retrospective data from 2019-2023 with specific inclusion criteria
- Prospective cohort may have slightly higher event rates due to real-time observation
- Conservative (higher) prevalence estimates reduce sample size requirements but increase feasibility

### 6.4 Sample Size Calculation (Example: Respiratory Failure)

Using the most stringent outcome (lowest prevalence + moderate AUROC):

**Respiratory Failure:**
- AUROC = 0.624
- Prevalence (p) = 0.02
- W = 0.05
- Z = 1.96

```
n = [(1.96)² × 0.624 × (1 - 0.624)] / [(0.05)² × 0.02 × (0.98)]
n = [3.8416 × 0.234624] / [0.0025 × 0.0196]
n = 0.9014 / 0.000049
n ≈ 18,396
```

**Events required:** 18,396 × 0.02 = **368 events**

### 6.5 Inflation for Practical Considerations

**Adjusted sample size:**

```
n_adjusted = n / (1 - dropout_rate)
```

**Dropout/Exclusion Assumptions:**
- 10% missing data or exclusions after enrollment
- Dropout rate = 0.10

```
n_adjusted = 18,396 / 0.90 ≈ 20,440
```

### 6.6 Feasibility Assessment

**Institutional ICU Volume:** [Assume 1,200 annual admissions across 3 ICUs]  
**Study Duration:** 18-24 months  
**Expected Enrollments:** 1,800 - 2,400 patients

**Conclusion:** The calculated sample size (n ≈ 20,440) for adequate precision on the least common outcome exceeds feasible enrollment. 

**Alternative Approach:**

For a **pragmatic feasibility-limited design**:
- **Target enrollment:** 1,000 patients over 12 months
- **Expected events** (at 2% prevalence): 20 events for rare outcomes
- **Resulting 95% CI half-width:** 0.12-0.15 (wider than ideal, but acceptable for initial validation)

**Justification:** 
- This is an initial single-site validation study
- The model demonstrated reasonable performance in Phase 3 (AUROC 0.62-0.83)
- Wider confidence intervals are acceptable for exploratory validation
- Results will inform sample size for future multi-site validation

**Recommended Enrollment:** **1,000 patients** (pragmatic, feasibility-based target)

### 6.7 Secondary Endpoint Power

**Lead Time & False Alert Rate:**
- Descriptive statistics; no formal power calculation
- Sufficient precision expected with 1,000 patients and ~20-50 events per outcome

**Usability (SUS Score):**
- Target: 40-60 clinician respondents
- Precision: 95% CI half-width ≈ ±8 points (adequate for SUS)

---

## 7. Statistical Analysis Plan

### 7.1 Analysis Populations

**Full Analysis Set (FAS):**
- All enrolled patients meeting eligibility criteria with at least one prediction generated
- Primary population for efficacy analyses

**Per-Protocol (PP):**
- Subset of FAS excluding patients with major protocol violations:
  - <12 hours of monitoring data
  - Missing outcome ascertainment
  - Data quality issues preventing valid predictions

**Safety Population:**
- All patients enrolled in Phase 2 (active monitoring) exposed to displayed predictions

### 7.2 Primary Analysis

**AUROC Calculation:**
- Computed using DeLong method (nonparametric)
- 95% CI via bootstrap (1,000 iterations, bias-corrected percentile method)
- Performed independently for each of five outcomes
- Reported with point estimate, 95% CI, and p-value for comparison against null AUROC = 0.5

**Handling Multiple Predictions per Patient:**
- Each prediction at each hour constitutes one observation
- ROC analysis accounts for correlation within patients
- Clustered bootstrap resampling (patient-level) preserves correlation structure

**Calibration Analysis:**
- Patients grouped into deciles by predicted probability
- Observed event rate vs. predicted probability plotted
- Hosmer-Lemeshow goodness-of-fit test (10 groups)

### 7.3 Subgroup Analyses (Pre-specified)

**Stratification Variables:**
1. **Age:** <65 years vs. ≥65 years
2. **Sex:** Male vs. Female
3. **ICU Type:** Medical vs. Surgical vs. Cardiac

**Analysis:**
- AUROC calculated within each subgroup
- Interaction tests: Compare AUROCs across subgroups using DeLong test for correlated ROC curves
- No adjustment for multiple comparisons (exploratory analyses)

**Reporting:**
- Forest plots showing AUROC (95% CI) for each subgroup
- Interaction p-values

### 7.4 Secondary Analyses

**Lead Time:**
- Median and IQR reported per outcome
- Kaplan-Meier curves: Time from alert to event
- Stratified by alert threshold (HIGH vs. CRITICAL)
- Comparison via log-rank test

**False Alert Rate:**
- Poisson regression with offset for patient-days of observation
- Rate ratio comparing outcomes, thresholds, patient subgroups
- 95% CI via profile likelihood

**Usability:**
- Mean SUS score with 95% CI (t-distribution)
- Comparison of SUS scores by clinician role (physician vs. nurse) using t-test
- Descriptive statistics for individual SUS items

### 7.5 Missing Data Handling

**Outcome Ascertainment:**
- Missing outcome data (e.g., patient transferred before 72-hour window completes): **Excluded from primary analysis**
- Sensitivity analysis: Assume all missing outcomes = "no event"

**Feature Missingness (for predictions):**
- Handled by model's feature engineering pipeline (as designed in Phase 2)
- Last-value-carried-forward for vital signs (up to 6 hours)
- Laboratory values: Use most recent value within 24 hours
- If insufficient data for prediction: Patient excluded from FAS for that time window

**Reporting:**
- Proportion of missing data by feature and outcome
- Comparison of baseline characteristics between patients with complete vs. incomplete data
- Sensitivity analyses excluding patients with >20% missing features

### 7.6 Interim Analysis

**Timing:** After 50% of target enrollment (n=500)

**Purpose:**
1. Verify event rates align with assumptions
2. Assess data quality and pipeline integrity
3. **No efficacy stopping rule** (study continues regardless of interim results)

**Access:** Interim results reviewed by study PI and statistician only; not shared with clinical staff

### 7.7 Pre-specified Thresholds

**Alert Thresholds (From Phase 3 Risk Scorer):**
- CRITICAL: ≥80/100
- HIGH: ≥60/100
- MODERATE: ≥40/100

**⚠️ CRITICAL:** These thresholds are **fixed** and **may not be changed** after data collection begins.

Any post-hoc threshold optimization invalidates prospective validation. Threshold adjustments require a new prospective study.

### 7.8 Multiple Comparison Adjustment

**Primary Endpoints:**
- Five outcomes tested independently
- **No adjustment** for multiple comparisons (each outcome is a distinct clinical question)
- Interpretation: Results should be considered in clinical context, not solely by p-values

**Subgroup Analyses:**
- Exploratory; no adjustment
- Results interpreted as hypothesis-generating

### 7.9 Statistical Software

**Primary Software:** R version ≥4.0 or Python version ≥3.8  
**Packages:** pROC (R), scikit-learn (Python), statsmodels (Python)  
**Reproducibility:** All analysis code version-controlled and archived with final report

---

## 8. Safety and Stop Rules

### 8.1 Study Pausing Criteria

The study will be **paused immediately** if any of the following occur:

#### 8.1.1 Patient Safety Concerns

1. **Adverse Event Potentially Related to System:**
   - Any event where clinical staff report that system predictions contributed to patient harm
   - Examples: Delayed treatment due to falsely reassuring low-risk score; unnecessary intervention due to false alert
   - Threshold: ≥1 event with potential relationship

2. **Systematic Prediction Errors:**
   - System consistently misclassifies a specific patient subgroup
   - Example: All patients >80 years flagged as CRITICAL regardless of clinical status
   - Threshold: Identified pattern affecting ≥10 patients

#### 8.1.2 Technical Failures

1. **System Downtime:**
   - Unplanned system unavailability
   - Threshold: >8 hours continuous downtime OR >20% cumulative downtime over any 7-day period

2. **Data Pipeline Errors:**
   - Predictions generated with invalid or corrupted input data
   - Threshold: ≥5% of predictions flagged with data quality errors

3. **Alert Storm:**
   - Excessive alert rate suggesting system malfunction
   - Threshold: >50 alerts per patient-day (averaged across all patients in a 24-hour period)

#### 8.1.3 Study Integrity Issues

1. **Enrollment of Ineligible Patients:**
   - Systematic protocol violations in eligibility determination
   - Threshold: >10% of enrolled patients later found ineligible

2. **Outcome Ascertainment Failures:**
   - Inability to determine outcome status for enrolled patients
   - Threshold: >15% of patients with incomplete outcome data

### 8.2 Pause Procedures

**Immediate Actions:**
1. Halt new patient enrollments
2. System predictions hidden from clinical staff (revert to silent mode)
3. PI and safety monitor notified within 2 hours
4. Incident report completed within 24 hours

**Investigation:**
1. Root cause analysis by research team
2. Review of all active patient predictions
3. Assessment of potential patient impact
4. Corrective action plan developed

**Resumption Criteria:**
1. Root cause identified and corrective action implemented
2. No ongoing patient safety concerns
3. Written approval from PI and safety monitor
4. IRB notification (if required per institutional policy)

### 8.3 Study Termination Criteria

The study will be **permanently terminated** if:

1. **Serious Harm:** Any serious adverse event (SAE) attributed to the system
2. **Systematic Failure:** Recurrent technical failures despite corrective actions (≥3 pauses for same issue)
3. **Ethical Concerns:** IRB determines continued study poses unacceptable risk
4. **Futility:** Interim analysis shows impossibility of achieving study objectives (e.g., event rate <0.5% making sample size infeasible)

### 8.4 Safety Monitoring

**Safety Monitor:** [Name, Credentials]  
**Role:** Independent clinician not involved in study operations  
**Responsibilities:**
- Review all pause events
- Quarterly safety report to IRB
- Authority to recommend study termination

**Monitoring Frequency:**
- Phase 1: Daily review of system logs and predictions by research team
- Phase 2: Weekly review of alert rates and adverse event reports

---

## 9. Data Protection and Management

### 9.1 De-identification

**Data Collection:**
- All patient data collected with hospital medical record number (MRN) for outcome ascertainment
- **No** protected health information (PHI) transmitted to prediction system
- System uses **temporary study IDs** only

**De-identification Process:**
1. Research coordinator assigns unique study ID at enrollment
2. Linkage file (MRN ↔ Study ID) stored separately in secure REDCap database
3. Only research team has access to linkage file
4. Prediction system receives only study ID + de-identified clinical variables
5. All analysis datasets contain study ID only (no MRN, names, or dates)

**HIPAA Compliance:**
- 18 HIPAA identifiers removed from analysis datasets
- Dates converted to time offsets from admission (Day 0, Hour 0)
- Ages >89 coded as "90+" per HIPAA Safe Harbor

### 9.2 Data Storage

**Location:**
- **Clinical data:** Hospital Electronic Health Record (EHR) with standard institutional access controls
- **Research database:** Institutional REDCap server (HIPAA-compliant, 21 CFR Part 11)
- **Prediction logs:** Secure institutional research server with encrypted storage

**Access Controls:**
- Multi-factor authentication required
- Role-based access:
  - Research coordinators: Data entry and outcome ascertainment
  - Analysts: De-identified analysis datasets only
  - PI: All datasets
  - IT staff: System administration (no PHI access)

**Audit Trail:**
- All data access logged with timestamp and user ID
- REDCap audit trail enabled for all data changes
- Logs reviewed quarterly by study team

### 9.3 Access List

**Personnel with PHI Access:**

| Name | Role | Access Level | Justification |
|------|------|--------------|---------------|
| [PI Name] | Principal Investigator | Full | Overall study oversight |
| [Coord Name] | Research Coordinator | Enrollment, outcomes | Patient screening and data collection |
| [Fellow Name] | Clinical Fellow | Outcomes adjudication | Medical record review for endpoints |
| [Analyst Name] | Biostatistician | De-identified only | Statistical analysis |

**Access Authorization:**
- Documented in REDCap user rights log
- CITI training on human subjects research required (valid certification)
- Institutional HIPAA training completed annually
- Access revoked immediately upon role change or study completion

### 9.4 Data Retention

**Duration:**
- **Research data:** Minimum 7 years after study completion (per 21 CFR 312.62)
- **Prediction logs:** 7 years
- **Linkage file:** 7 years (destroyed after retention period)

**Destruction:**
- Electronic files: Secure deletion with overwrite verification
- Paper records (if any): Shredding with certificate of destruction
- Schedule: Year 2034 or later (7 years from anticipated study completion in 2027)

### 9.5 Data Sharing

**Public Sharing:**
- De-identified analysis datasets will be made available upon reasonable request after primary publication
- Requesters must provide:
  - IRB approval or exemption determination
  - Data use agreement (DUA)
  - Attestation of no re-identification attempts

**Restrictions:**
- No sharing of:
  - Linkage files (MRN ↔ Study ID)
  - Free-text clinical notes
  - Timestamps with date precision (only time offsets provided)

**Repository:**
- Datasets deposited in institutional data repository or Zenodo
- DOI assigned for citations

---

## 10. Limitations

### 10.1 Development Data Limitations

**Synthetic Training Data:**
- The model was developed on MIMIC-IV data (2019-2023), a publicly available de-identified dataset
- MIMIC-IV represents a **single academic medical center** (Beth Israel Deaconess Medical Center)
- Demographic distribution may differ from validation site
- Practice patterns and documentation standards may differ

**Implications:**
- Model performance may not generalize to populations with different characteristics
- Calibration (predicted probabilities) may require recalibration for new sites
- Feature distributions may shift (e.g., different laboratory normal ranges)

### 10.2 Single-Site Validation

**Study Conducted at One Institution:**
- Validation results apply only to the study site
- Cannot generalize to:
  - Community hospitals
  - Different geographic regions
  - Non-English speaking populations
  - Pediatric or specialized ICU settings

**Next Step:** Multi-site external validation required before broader implementation

### 10.3 External Validation Gap

**No External Validation Performed:**
- This study represents the **first prospective clinical evaluation**
- Model has not been tested at any site other than where it will be validated
- Risk of overfitting to MIMIC-IV characteristics

**Impact:**
- Performance estimates should be interpreted as preliminary
- Wide confidence intervals expected
- Negative results do not necessarily indicate model failure (may reflect population mismatch)

### 10.4 Feature Engineering Assumptions

**Pipeline Dependencies:**
- Model requires 24 hours of historical data for optimal performance
- Rolling statistics (e.g., 6-hour means) unavailable in first 6 hours of ICU stay
- Early predictions (first 6-12 hours) may have degraded performance

**Missing Data Handling:**
- Training data had structured missingness patterns
- Real-time missingness may differ (e.g., selective laboratory ordering)
- Model imputation strategy may not generalize well

### 10.5 Temporal Validity

**Model Development Period:** 2019-2023 MIMIC-IV data  
**Validation Period:** 2026-2027 (anticipated)

**Potential Changes:**
- Clinical practice evolution (e.g., new sepsis guidelines)
- Population changes (e.g., post-pandemic ICU demographics)
- Treatment protocols (e.g., new standard-of-care interventions)
- Technology (e.g., different monitoring devices)

**Impact:** Model may require recalibration or retraining if significant temporal drift detected

### 10.6 Outcome Definition Heterogeneity

**Phase 3 (Development) Outcome Definitions:**
- Derived from structured EHR data and ICD codes
- Retrospective adjudication

**Phase 6 (Validation) Outcome Definitions:**
- Prospective real-time ascertainment
- May have different sensitivity/specificity for outcome detection

**Potential Mismatch:**
- Apparent performance differences may reflect definition discrepancies, not true model performance change

### 10.7 Observer Effect (Phase 2)

**Prediction Visibility:**
- Phase 2 allows clinical staff to see predictions
- Risk of self-fulfilling prophecy: Clinicians may alter care based on predictions, changing natural outcome occurrence

**Examples:**
- High sepsis alert → empiric antibiotics → prevents sepsis (true positive becomes false positive)
- Low cardiac risk → less monitoring → missed early signs (false negative)

**Mitigation:**
- Predictions are decision support, not prescriptive
- Staff training emphasizes not altering care solely based on predictions during study period
- Cannot fully eliminate observer effect

**Impact on Validity:**
- AUROC may be **underestimated** if predictions influence outcomes
- Lead time may be biased if clinicians intervene before events occur
- Phase 1 (silent mode) provides unbiased baseline for comparison

### 10.8 Sample Size and Precision

**Pragmatic Enrollment Target:**
- 1,000 patients (feasibility-limited)
- Results in wider confidence intervals than ideal (95% CI half-width ≈ 0.12-0.15)

**Implications:**
- Insufficient precision to detect small differences in performance
- Rare outcomes (prevalence <2%) may have <30 events, limiting subgroup analyses
- Study is **exploratory validation**, not definitive efficacy trial

### 10.9 Usability Assessment

**SUS Limitations:**
- Measures perceived usability, not clinical impact
- Subjective metric susceptible to:
  - Response bias (staff who dislike the system may not respond)
  - Halo effect (positive overall impression inflates scores)
  - Learning curve (early users rate lower than experienced users)

**Not Assessed:**
- Impact on clinical decision-making
- Time spent reviewing predictions
- Alert fatigue (objective measurement)
- Integration with workflow

**Recommendation:** Supplement SUS with time-motion studies and qualitative interviews in future work

### 10.10 Regulatory and Implementation Limitations

**Not a Pivotal Trial:**
- This study is insufficient for FDA 510(k) clearance or De Novo authorization
- Does not meet Level 1 evidence criteria (non-randomized)
- Cannot establish causal impact on patient outcomes

**Implementation Barriers Not Addressed:**
- IT integration with existing EHR (study uses standalone system)
- Workflow integration
- Sustainability and maintenance
- Cost-effectiveness

**Scope:** This is a clinical validation study of predictive performance, not an implementation science study or randomized controlled trial of clinical efficacy.

---

## 11. References

1. Hanley JA, McNeil BJ. The meaning and use of the area under a receiver operating characteristic (ROC) curve. Radiology. 1982;143(1):29-36.

2. Obuchowski NA, Lieber ML. Confidence intervals for the receiver operating characteristic area in studies with small samples. Acad Radiol. 1998;5(8):561-571.

3. Singer M, Deutschman CS, Seymour CW, et al. The Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). JAMA. 2016;315(8):801-810.

4. Kidney Disease: Improving Global Outcomes (KDIGO) Acute Kidney Injury Work Group. KDIGO Clinical Practice Guideline for Acute Kidney Injury. Kidney Inter Suppl. 2012;2:1-138.

5. Brooke J. SUS: A "Quick and Dirty" Usability Scale. In: Jordan PW, Thomas B, Weerdmeester BA, McClelland IL (eds). Usability Evaluation in Industry. London: Taylor & Francis, 1996.

6. Collins GS, Reitsma JB, Altman DG, Moons KG. Transparent reporting of a multivariable prediction model for individual prognosis or diagnosis (TRIPOD): the TRIPOD statement. BMJ. 2015;350:g7594.

---

## 12. Protocol Amendments

All protocol amendments require IRB approval before implementation.

**Version History:**

| Version | Date | Description | Approved By |
|---------|------|-------------|-------------|
| 1.0 | 2026-10-17 | Initial protocol | [Pending] |

---

## 13. Protocol Approval

**⚠️ THIS PROTOCOL HAS NOT BEEN APPROVED**

**IRB Submission Date:** [PENDING]  
**IRB Approval Date:** [PENDING]  
**IRB Approval Number:** [PENDING]

**NO PATIENT ENROLLMENT OR DATA COLLECTION MAY BEGIN WITHOUT IRB APPROVAL**

---

**Principal Investigator Signature:** ________________________________  
**Date:** __________

**IRB Chair Signature:** ________________________________  
**Date:** __________

---

**END OF PROTOCOL**
