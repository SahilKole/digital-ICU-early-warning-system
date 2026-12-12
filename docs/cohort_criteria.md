# Cohort Selection Criteria

## Inclusion Criteria

1. **Age >= 18**
   - *Rationale:* Pediatric patients have vastly different baseline physiology, vital sign ranges, and deterioration patterns.
   - *Expected Impact:* Removes ~5% of MIMIC/eICU patients.
   - *SQL:* `WHERE age >= 18`
2. **Length of Stay (LOS) >= 12 hours**
   - *Rationale:* Models require a minimum observation window to establish baseline trends and extract meaningful temporal features.
   - *Expected Impact:* Removes ~10-15% of short-stay observational patients.
   - *SQL:* `WHERE los_icu >= 0.5` (days)
3. **>= 2 Vitals per hour**
   - *Rationale:* Ensures the patient is actually being continuously monitored and we have sufficient data density for time-series modeling.
   - *Expected Impact:* Removes ~5% of patients with sparse documentation.
   - *SQL:* `HAVING count(vital_events) >= (los_icu * 24 * 2)`
4. **>= 1 Outcome Event (For Positive Cohort)**
   - *Rationale:* Need clear positive labels for the supervised machine learning tasks.
   - *Expected Impact:* Depends on outcome (e.g., Sepsis ~15-20% prevalence).
5. **Complete Demographics**
   - *Rationale:* Age and gender are fundamental physiological baseline variables.
   - *Expected Impact:* Minimal (<1% removal).
   - *SQL:* `WHERE age IS NOT NULL AND gender IS NOT NULL`
6. **Outcome event within 24-72h of admission**
   - *Rationale:* Focuses the model on acute deterioration rather than late-stage chronic decline.

## Exclusion Criteria

1. **Planned discharge < 12h**
   - *Rationale:* Elective surgeries or routine observation patients not at risk for sudden deterioration.
2. **> 30% missing vitals**
   - *Rationale:* Highly missing data suggests broken sensors, off-unit procedures, or poor charting, which compromises prediction quality.
3. **Terminal/Palliative care only**
   - *Rationale:* Patients with DNR/DNI orders or comfort measures only (CMO) have different clinical trajectories where deterioration is expected.
   - *SQL:* Exclude patients with CMO orders in first 24h.
4. **No labs within 48h**
   - *Rationale:* Lacking basic blood work prevents assessment of renal/liver/infection status.
5. **Duplicate records**
   - *Rationale:* Ensures data integrity.
6. **LOS > 365 days**
   - *Rationale:* Extreme outliers usually indicate data entry errors or extreme chronic care facilities not representative of typical ICUs.
7. **Readmissions**
   - *Rationale:* Only the first ICU stay per hospital admission is used to prevent data leakage and correlated samples.
   - *SQL:* `WHERE icu_stay_rank = 1`

## Cohort Flow Diagram (Funnel Analysis)

```
[Total Admissions in Raw Data (MIMIC+eICU)] --> ~500,000
                      |
                      v
      (Exclude Age < 18 or Missing)
                      |
                      v
[Adult Admissions]                          --> ~475,000
                      |
                      v
      (Exclude readmissions, rank > 1)
                      |
                      v
[First ICU Stays]                           --> ~400,000
                      |
                      v
      (Exclude LOS < 12h or > 365d)
                      |
                      v
[Adequate Stay Duration]                    --> ~350,000
                      |
                      v
      (Exclude sparse vitals/labs, CMO)
                      |
                      v
[Final Study Cohort]                        --> ~310,000 patients
```

## Edge Cases
- **Transfers between ICUs (e.g., MICU to SICU):** Treated as a single continuous ICU stay if the gap is < 24 hours.
- **Missing height/weight:** Will be imputed using median values stratified by age and gender rather than excluding the patient entirely, as BMI is a secondary feature.
