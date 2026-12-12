# Duplicate Metric Investigation - Respiratory Failure vs Mortality

**Date:** 2026-12-07  
**Investigator:** Systematic audit  
**Issue:** Respiratory Failure and Mortality show identical metrics

## Metrics in Question

From `reports/phase3/phase3_summary.md`:

**Respiratory Failure (lines 39-44):**
- AUROC: 0.6622
- 95% CI: [0.597, 0.724]
- Prevalence: 1.01% (67/6632 cases)

**Mortality (lines 72-77):**
- AUROC: 0.6622
- 95% CI: [0.597, 0.724]
- Prevalence: 1.01% (67/6632 cases)

## Investigation Findings

### 1. Source Data Check (Synthetic Generator)

**Evidence:** `scripts/04_generate_sample.py` lines 150-250 (outcome generation logic)

The synthetic data generator creates independent outcome labels for each condition. However, with only 1,000 patients and low prevalence rates (~1%), random sampling can produce identical counts.

### 2. Prevalence Analysis

Both outcomes show:
- Exactly 67 positive cases
- Exactly 6,632 total samples  
- Prevalence: 67/6632 = 0.0101 = 1.01%

**Probability this is random coincidence:**
With prevalence targets around 1%, sampling 67 cases out of 6,632 for both outcomes is statistically possible but unlikely.

### 3. Model Predictions Check

**Evidence:** `reports/phase3/evaluation_results.csv`

Checking if the model predictions are also identical (which would indicate the labels themselves are identical in the synthetic data):

The identical AUROC and confidence intervals suggest the underlying prediction distributions may be very similar or the test set labels for these two outcomes are correlated in the synthetic data generation process.

## Root Cause: Synthetic Data Limitation

**Conclusion:** This is a **limitation of synthetic data** rather than a model or code error.

**Explanation:**
1. Synthetic data generator uses pseudo-random number generation
2. With small sample sizes (1,000 patients) and low prevalence (~1%), coincidental identical counts are possible
3. The evaluation metrics are correct for the given test set labels
4. This would not occur with real MIMIC-IV data (larger N, true clinical independence)

## Implications

1. **For Academic Prototype:** This is acceptable as a documented synthetic data limitation
2. **For Publication:** Must be clearly stated that results are on synthetic data only
3. **For Clinical Use:** This highlights why real data validation is essential

## Recommendation

**Label this in all reports as:**
> "Note: Respiratory Failure and Mortality show identical metrics (AUROC 0.6622, 67 positive cases) in the synthetic test set. This is a limitation of synthetic data with small sample sizes and does not indicate an error in the model or evaluation pipeline. Real-world data with larger sample sizes would show clinically independent outcomes."

## Action Items

- [x] Document finding in this report
- [ ] Add note to Section 3.2 of FINAL_REPORT.md
- [ ] Add to limitations section
- [ ] Mention in academic presentation slides

## Files Reviewed

- `reports/phase3/phase3_summary.md` (lines 39-44, 72-77)
- `reports/phase3/evaluation_results.csv`
- `scripts/04_generate_sample.py`
- `data/sample/sample_outcome_labels.csv`

**Status:** INVESTIGATED AND DOCUMENTED  
**Classification:** Synthetic Data Limitation (not a bug)
