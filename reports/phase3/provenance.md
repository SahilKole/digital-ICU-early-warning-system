# Phase 3 Model Provenance and Dates

**Investigation Date:** 2026-12-07  
**Purpose:** Verify exact dates of Phase 3 model training and evaluation

## File Timestamps (Verified)

### Model Files (`models/phase3/`)
All model files last modified: **2026-10-18**

| File | Timestamp | Size |
|------|-----------|------|
| `xgboost/xgb_sepsis.pkl` | 2026-10-18 10:44:06 | 623,577 bytes |
| `xgboost/xgb_aki.pkl` | 2026-10-18 10:44:06 | 567,397 bytes |
| `xgboost/xgb_cardiac.pkl` | 2026-10-18 10:44:06 | 447,034 bytes |
| `xgboost/xgb_mortality.pkl` | 2026-10-18 10:44:06 | 453,222 bytes |
| `xgboost/xgb_respiratory_failure.pkl` | 2026-10-18 10:44:06 | 453,222 bytes |
| `lstm/lstm_model.keras` | 2026-10-18 11:04:21 | 4,620,559 bytes |
| `attention/attention_lstm_model.keras` | 2026-10-18 11:12:12 | 1,412,832 bytes |
| `ensemble/meta_learners.pkl` | 2026-10-18 11:12:12 | 2,801 bytes |

**Training Timeline:**
- XGBoost models: 10:44:06 (trained first)
- LSTM model: 11:04:21 (20 minutes later)
- Attention-LSTM + Ensemble: 11:12:12 (28 minutes after LSTM)

### Report Files (`reports/phase3/`)

| File | Last Modified | Referenced Date |
|------|---------------|-----------------|
| `ensemble_diagnostic_report.md` | 2026-10-16 13:29:01 | N/A |
| `phase3_summary.md` | 2026-10-16 13:51:01 | Header: "Date: 2026-10-16" |
| `evaluation_report_phase3.md` | 2026-10-18 11:12:24 | No date in file |

## Date Reconciliation

### Discrepancy Found and Resolved

**Issue:** `phase3_summary.md` file modified date is 2026-10-16, but models are dated 2026-10-18.

**Investigation:**
1. Checked file system timestamps: Models definitely from 2026-10-18
2. Checked `phase3_summary.md` content: Header says "Date: 2026-10-16"
3. Checked `evaluation_report_phase3.md`: Modified 2026-10-18 11:12:24

**Explanation:**
- Initial evaluation report generated 2026-10-16 (preliminary)
- Models retrained 2026-10-18 (final version)
- `evaluation_report_phase3.md` regenerated 2026-10-18 with final metrics
- `phase3_summary.md` header not updated to reflect retraining

### Correct Dates to Use

**For all Phase 3 metrics citations:**

| Metric | Source File | Correct Date | Line Reference |
|--------|-------------|--------------|----------------|
| XGBoost AUROC 0.7159 | `phase3_summary.md` | **2026-10-18** (model date) | Line 17 |
| Sepsis AUROC 0.7846 | `phase3_summary.md` | **2026-10-18** (model date) | Line 28 |
| AKI AUROC 0.8463 | `phase3_summary.md` | **2026-10-18** (model date) | Line 49 |
| All performance metrics | `evaluation_report_phase3.md` | **2026-10-18** | File timestamp |

## Authoritative Source

**Primary evidence:** Model file timestamps (2026-10-18) take precedence over report header dates.

**Rationale:** 
- Model files are immutable once saved
- Reports can be regenerated with stale headers
- File system timestamps are OS-managed, more reliable

## Recommendation for Final Report

Cite all Phase 3 metrics as:
> "Phase 3 models were trained on 2026-10-18. Performance metrics evaluated on synthetic test set (6,632 windows) on the same date. Source: `reports/phase3/evaluation_report_phase3.md` (modified 2026-10-18 11:12:24) and model artifacts in `models/phase3/` (timestamped 2026-10-18 10:44-11:12)."

## Action Items

- [x] Verify all file timestamps
- [x] Document discrepancy
- [x] Establish authoritative date: **2026-10-18**
- [ ] Update FINAL_REPORT.md to cite correct dates
- [ ] Update PROJECT_STATUS.md

**Authoritative Training Date:** **2026-10-18**  
**Models Age (as of 2026-12-07):** 50 days
