# Phase 3: Model Evaluation Summary

**Date:** 2026-10-16
**Test Set Size:** 6,632 windows

---

## Overall Performance

### Average AUROC Across All Outcomes

| Model | Average AUROC |
|-------|---------------|
| XGBoost | 0.7159 |
| Ensemble | 0.7025 |
| Attention-LSTM | 0.6851 |
| LSTM | 0.6746 |

---

## Performance by Outcome

### Sepsis

| Model | AUROC | 95% CI | AUPRC | Sensitivity | Specificity | PPV | NPV |
|-------|-------|--------|-------|-------------|-------------|-----|-----|
| XGBoost | 0.7846 | [0.758, 0.807] | 0.0894 | 0.883 | 0.588 | 0.064 | 0.994 |
| Ensemble | 0.7550 | [0.726, 0.783] | 0.0830 | 0.844 | 0.561 | 0.058 | 0.991 |
| LSTM | 0.7516 | [0.720, 0.780] | 0.0786 | 0.737 | 0.650 | 0.063 | 0.987 |
| Attention-LSTM | 0.7245 | [0.695, 0.754] | 0.0578 | 0.898 | 0.500 | 0.054 | 0.994 |

**Prevalence:** 3.09%

### Respiratory Failure

| Model | AUROC | 95% CI | AUPRC | Sensitivity | Specificity | PPV | NPV |
|-------|-------|--------|-------|-------------|-------------|-----|-----|
| XGBoost | 0.6622 | [0.597, 0.724] | 0.0195 | 0.806 | 0.539 | 0.018 | 0.996 |
| LSTM | 0.6262 | [0.560, 0.693] | 0.0147 | 0.836 | 0.433 | 0.015 | 0.996 |
| Ensemble | 0.6236 | [0.564, 0.681] | 0.0134 | 0.776 | 0.528 | 0.016 | 0.996 |
| Attention-LSTM | 0.5946 | [0.541, 0.648] | 0.0125 | 0.881 | 0.408 | 0.015 | 0.997 |

**Prevalence:** 1.01%

### Aki

| Model | AUROC | 95% CI | AUPRC | Sensitivity | Specificity | PPV | NPV |
|-------|-------|--------|-------|-------------|-------------|-----|-----|
| XGBoost | 0.8463 | [0.822, 0.867] | 0.0770 | 0.896 | 0.695 | 0.061 | 0.997 |
| Ensemble | 0.8264 | [0.793, 0.859] | 0.0849 | 0.882 | 0.672 | 0.056 | 0.996 |
| Attention-LSTM | 0.8231 | [0.792, 0.855] | 0.0830 | 0.806 | 0.753 | 0.067 | 0.994 |
| LSTM | 0.7715 | [0.730, 0.809] | 0.0823 | 0.694 | 0.747 | 0.057 | 0.991 |

**Prevalence:** 2.17%

### Cardiac

| Model | AUROC | 95% CI | AUPRC | Sensitivity | Specificity | PPV | NPV |
|-------|-------|--------|-------|-------------|-------------|-----|-----|
| Ensemble | 0.6777 | [0.615, 0.742] | 0.0348 | 0.940 | 0.321 | 0.014 | 0.998 |
| Attention-LSTM | 0.6732 | [0.615, 0.731] | 0.0353 | 0.940 | 0.356 | 0.015 | 0.998 |
| XGBoost | 0.6245 | [0.560, 0.687] | 0.0293 | 0.701 | 0.505 | 0.014 | 0.994 |
| LSTM | 0.5952 | [0.532, 0.651] | 0.0126 | 0.522 | 0.679 | 0.016 | 0.993 |

**Prevalence:** 1.01%

### Mortality

| Model | AUROC | 95% CI | AUPRC | Sensitivity | Specificity | PPV | NPV |
|-------|-------|--------|-------|-------------|-------------|-----|-----|
| XGBoost | 0.6622 | [0.597, 0.724] | 0.0195 | 0.806 | 0.539 | 0.018 | 0.996 |
| Ensemble | 0.6299 | [0.570, 0.688] | 0.0139 | 0.821 | 0.517 | 0.017 | 0.996 |
| LSTM | 0.6285 | [0.562, 0.694] | 0.0145 | 0.761 | 0.503 | 0.015 | 0.995 |
| Attention-LSTM | 0.6099 | [0.557, 0.663] | 0.0129 | 0.821 | 0.487 | 0.016 | 0.996 |

**Prevalence:** 1.01%

---

## Key Findings

1. **Best Overall Model:** XGBoost (Avg AUROC: 0.7159)
2. **Best Model by Outcome:**
   - Sepsis: XGBoost (AUROC: 0.7846)
   - Respiratory Failure: XGBoost (AUROC: 0.6622)
   - Aki: XGBoost (AUROC: 0.8463)
   - Cardiac: Ensemble (AUROC: 0.6777)
   - Mortality: XGBoost (AUROC: 0.6622)
3. **Ensemble Performance:** Average AUROC = 0.7025
   - Method: Simple Average (selected via validation set)
   - See ensemble_validation_selection.csv for method comparison

---

## Test Set Statistics

| Outcome | Prevalence | Positive Cases | Negative Cases |
|---------|------------|----------------|----------------|
| Sepsis | 3.09% | 205 | 6427 |
| Respiratory Failure | 1.01% | 67 | 6565 |
| Aki | 2.17% | 144 | 6488 |
| Cardiac | 1.01% | 67 | 6565 |
| Mortality | 1.01% | 67 | 6565 |

---

## Notes

- All metrics computed on independent test set (never seen during training/validation)
- Ensemble method selected based on validation set AUROC only
- Simple Average ensemble outperformed Regularized Stacking on validation
- Confidence intervals computed via bootstrap (1000 iterations)
- Thresholds optimized using Youden's J statistic
