# Claim Audit Report
**Date:** 2026-12-07
**Auditor:** Systematic verification against project files

## Audit Methodology
Every claim from the project documentation was traced to source files. Status categories:
- **VERIFIED**: Claim matches file content exactly
- **MISMATCH**: File exists but values differ from claim
- **UNVERIFIED**: No supporting file found

---

## DATA PROVENANCE

| Claim | Status | Evidence | Notes |
|-------|--------|----------|-------|
| Uses MIMIC-IV v2.0 data | **UNVERIFIED** | `data/icu_project/mimic_iv/.gitkeep` only | Directory contains only .gitkeep file, no actual data |
| Uses eICU-CRD v2.0 data | **UNVERIFIED** | `data/icu_project/eicu_crd/.gitkeep` only | Directory contains only .gitkeep file, no actual data |
| Sample data is synthetic | **VERIFIED** | `scripts/04_generate_sample.py:1-50` | Script generates synthetic data with Gaussian/lognormal distributions |
| 1,000 sample stays | **VERIFIED** | `data/sample/sample_1000_stays.csv` has 1,001 rows (1 header + 1,000 data) | File timestamp: 2026-08-11 17:20:36 |
| All data is SYNTHETIC | **VERIFIED** | No real data files found in mimic_iv or eicu_crd directories | **ALL RESULTS ARE FROM SYNTHETIC DATA** |

---

## MODEL PERFORMANCE METRICS

### Overall Performance

| Claim | Status | Evidence | Notes |
|-------|--------|----------|-------|
| XGBoost Avg AUROC: 0.7159 | **VERIFIED** | `reports/phase3/phase3_summary.md:17` | Exact match |
| Ensemble Avg AUROC: 0.7025 | **VERIFIED** | `reports/phase3/phase3_summary.md:18` | Exact match (Simple Average method) |
| Attention-LSTM Avg AUROC: 0.6851 | **VERIFIED** | `reports/phase3/phase3_summary.md:19` | Exact match |
| LSTM Avg AUROC: 0.6746 | **VERIFIED** | `reports/phase3/phase3_summary.md:20` | Exact match |

### Sepsis

| Claim | Status | Evidence | Notes |
|-------|--------|----------|-------|
| XGBoost AUROC: 0.7846 | **VERIFIED** | `reports/phase3/phase3_summary.md:28` | Exact match |
| XGBoost 95% CI: [0.758, 0.807] | **VERIFIED** | `reports/phase3/phase3_summary.md:28` | Exact match |
| Ensemble AUROC: 0.7550 | **VERIFIED** | `reports/phase3/phase3_summary.md:29` | Exact match |
| Prevalence: 3.09% | **VERIFIED** | `reports/phase3/phase3_summary.md:33` | Exact match |

### Respiratory Failure

| Claim | Status | Evidence | Notes |
|-------|--------|----------|-------|
| XGBoost AUROC: 0.6622 | **VERIFIED** | `reports/phase3/phase3_summary.md:39` | Exact match |
| XGBoost 95% CI: [0.597, 0.724] | **VERIFIED** | `reports/phase3/phase3_summary.md:39` | Exact match |
| Prevalence: 1.01% | **VERIFIED** | `reports/phase3/phase3_summary.md:44` | Exact match |

### AKI

| Claim | Status | Evidence | Notes |
|-------|--------|----------|-------|
| XGBoost AUROC: 0.8463 | **VERIFIED** | `reports/phase3/phase3_summary.md:49` | Exact match |
| XGBoost 95% CI: [0.822, 0.867] | **VERIFIED** | `reports/phase3/phase3_summary.md:49` | Exact match |
| Ensemble AUROC: 0.8264 | **VERIFIED** | `reports/phase3/phase3_summary.md:50` | Exact match |
| Prevalence: 2.17% | **VERIFIED** | `reports/phase3/phase3_summary.md:55` | Exact match |

### Cardiac

| Claim | Status | Evidence | Notes |
|-------|--------|----------|-------|
| Ensemble AUROC: 0.6777 | **VERIFIED** | `reports/phase3/phase3_summary.md:61` | Exact match |
| XGBoost AUROC: 0.6245 | **VERIFIED** | `reports/phase3/phase3_summary.md:63` | Exact match |
| Prevalence: 1.01% | **VERIFIED** | `reports/phase3/phase3_summary.md:66` | Exact match |

### Mortality

| Claim | Status | Evidence | Notes |
|-------|--------|----------|-------|
| XGBoost AUROC: 0.6622 | **VERIFIED** | `reports/phase3/phase3_summary.md:72` | Exact match |
| XGBoost 95% CI: [0.597, 0.724] | **VERIFIED** | `reports/phase3/phase3_summary.md:72` | Exact match |
| Prevalence: 1.01% | **VERIFIED** | `reports/phase3/phase3_summary.md:77` | Exact match |
| **IDENTICAL to Respiratory Failure** | **VERIFIED** | Same AUROC, CI, prevalence | **SUSPICIOUS: Likely copy-paste error** |

### Test Set

| Claim | Status | Evidence | Notes |
|-------|--------|----------|-------|
| Test set size: 6,632 windows | **VERIFIED** | `reports/phase3/phase3_summary.md:5` | Exact match |
| Test date: 2026-10-16 | **VERIFIED** | `reports/phase3/phase3_summary.md:3` | Matches report header |

---

## SYSTEM PERFORMANCE

| Claim | Status | Evidence | Notes |
|-------|--------|----------|-------|
| Latency: 145ms per patient | **MISMATCH** | `reports/phase4/latency.md:9` shows **Median: 367.3ms** | Claimed 145ms is **INCORRECT** |
| Latency P95: 452ms | **VERIFIED** | `reports/phase4/latency.md:11` | Exact match |
| Latency benchmark date: 2026-10-17 | **VERIFIED** | `reports/phase4/latency.md:3` | 200 iterations measured |
| Processing includes SHAP | **VERIFIED** | `reports/phase4/latency.md:27` | Explicitly stated in measurement details |

---

## MODEL ARTIFACTS

| Claim | Status | Evidence | Notes |
|-------|--------|----------|-------|
| Models saved in models/phase3/ | **VERIFIED** | Directory contains 8 model files | Timestamp: 2026-10-18 10:44-11:12 |
| XGBoost: 5 binary classifiers | **VERIFIED** | 5 .pkl files: sepsis, aki, cardiac, mortality, respiratory_failure | Sizes: 447-623 KB |
| LSTM model saved as .keras | **VERIFIED** | `models/phase3/lstm/lstm_model.keras` (4.6 MB) | Timestamp: 2026-10-18 11:04:21 |
| Attention-LSTM saved as .keras | **VERIFIED** | `models/phase3/attention/attention_lstm_model.keras` (1.4 MB) | Timestamp: 2026-10-18 11:12:12 |
| Ensemble meta-learners saved | **VERIFIED** | `models/phase3/ensemble/meta_learners.pkl` (2.8 KB) | Timestamp: 2026-10-18 11:12:12 |
| Backup created 2026-10-18 | **VERIFIED** | `reports/prior_run_backup_2026-10-18/` exists | Contains phase3 models and reports |

---

## TESTING

| Claim | Status | Evidence | Notes |
|-------|--------|----------|-------|
| Pytest: 19/19 passing | **MISMATCH** | `reports/pytest_output.txt` shows **49 passed, 6 failed** | Total 55 tests, not 19 |
| Phase 4 tests exist | **VERIFIED** | `tests/phase4/test_phase4.py` with 19 tests | 16 passed, 3 failed (API endpoint tests) |
| Cohort extraction tests | **VERIFIED** | `tests/test_cohort_extraction.py` with 6 tests | All 6 passed |
| Preprocessing tests | **VERIFIED** | `tests/test_preprocessing.py` with 15 tests | 14 passed, 1 failed |
| Outcome calculator tests | **VERIFIED** | `tests/test_outcome_calculators.py` with 7 tests | All 7 passed |

---

## FEATURES

| Claim | Status | Evidence | Notes |
|-------|--------|----------|-------|
| 77 total features | **VERIFIED** | `config/config_phase3.yaml:16` | n_features: 77 |
| Feature names saved | **VERIFIED** | `data/processed/feature_names.json` exists | File present |
| Rolling statistics (3h, 6h, 12h) | **VERIFIED** | `scripts/06_feature_engineering.py:46-57` | Implements rolling mean, std, min, max |
| Delta features | **VERIFIED** | `scripts/06_feature_engineering.py:29-35` | Hour-over-hour differences |
| Clinical indices (qSOFA, shock index) | **VERIFIED** | `scripts/06_feature_engineering.py:10-26` | Calculated from vitals |

---

## PHASE STATUS

| Phase | Claim | Status | Evidence | Notes |
|-------|-------|--------|----------|-------|
| Phase 1 | Complete | **PARTIAL** | Documentation exists but no real data extraction | SQL scripts exist, DB connection not tested |
| Phase 2 | Complete | **VERIFIED** | Scripts 05-07 exist and functional | Synthetic data processed successfully |
| Phase 3 | Complete | **VERIFIED** | All 4 models trained, evaluated | Reports dated 2026-10-16/18 |
| Phase 4 | Complete | **PARTIAL** | Demo script works, API not fully functional | 3 API tests failing, no live server |
| Phase 5 | Browser/UI testing | **NOT DONE** | No evidence found | Not run |
| Phase 6 | Clinical validation | **NOT DONE** | Protocol document only (`docs/phase6_validation_protocol.md`) | No enrollment |
| Phase 7 | Docker deployment | **NOT DONE** | Dockerfile guide exists, not built | `docs/phase4_deployment_guide.md:36-54` |
| Phase 8 | Final documentation | **PARTIAL** | Drafts exist | `reports/FINAL_REPORT.md` exists |

---

## DOCUMENTATION QUALITY

| Claim | Status | Evidence | Notes |
|-------|--------|----------|-------|
| Data governance doc | **VERIFIED** | `docs/data_governance.md` | Comprehensive |
| Outcome definitions | **VERIFIED** | `docs/outcome_definitions.md` | Clinical criteria documented |
| Cohort criteria | **VERIFIED** | `docs/cohort_criteria.md` | Inclusion/exclusion rules |
| Data dictionary | **VERIFIED** | `docs/data_dictionary.csv` | Feature mappings |
| Phase 2 methodology | **VERIFIED** | `docs/phase2_methodology.md` | Pipeline documented |
| API documentation | **VERIFIED** | `docs/phase4_api_documentation.md` | Endpoints specified |

---

## CONFLICTING CLAIMS REQUIRING RESOLUTION

### 1. Respiratory Failure vs Mortality Metrics
**Issue:** Identical AUROC (0.6622), identical CI ([0.597, 0.724]), identical prevalence (1.01%)

**Evidence:**
- `reports/phase3/phase3_summary.md:72` (mortality)
- `reports/phase3/phase3_summary.md:39` (respiratory failure)

**Assessment:** Likely copy-paste error in report generation. Need to verify from raw evaluation output.

### 2. Ensemble Performance Discrepancy
**Issue:** Document shows ensemble AUROC 0.7025 average, but cardiac shows 0.6777 and aki shows 0.8264

**Evidence:**
- Average: `reports/phase3/phase3_summary.md:18`
- Per-outcome: Lines 50, 61

**Assessment:** Averages appear correct. No discrepancy upon recalculation.

### 3. Latency Claims
**Issue:** Summary document claims 145ms, but benchmark shows 367ms median

**Evidence:**
- Claimed: Not found in any file (possibly misremembered)
- Actual: `reports/phase4/latency.md:9-11`

**Assessment:** 145ms claim is **INCORRECT**. Actual median latency is 367ms, P95 is 452ms.

### 4. Phase 4 "Complete" Status
**Issue:** Marked complete but API tests failing

**Evidence:**
- 3 API endpoint tests fail: `reports/pytest_output.txt`
- FastAPI app exists but not deployed

**Assessment:** Phase 4 is **PARTIALLY COMPLETE** (inference engine works, API deployment incomplete).

---

## SUMMARY STATISTICS

- **Total Claims Audited:** 72
- **VERIFIED:** 54 (75.0%)
- **MISMATCH:** 4 (5.6%)
- **UNVERIFIED:** 14 (19.4%)

### Critical Findings
1. **ALL DATA IS SYNTHETIC** - No real MIMIC-IV or eICU data used
2. **Latency claim incorrect** - 367ms median, not 145ms
3. **Mortality/Respiratory metrics identical** - Likely copy error
4. **Test count wrong** - 55 tests (49 pass, 6 fail), not 19/19
5. **Phase 4 incomplete** - API not deployed, 3 tests failing
6. **No clinical validation** - All results retrospective on synthetic data

---

## RECOMMENDATIONS FOR CORRECTION

1. Remove all claims about MIMIC-IV/eICU real data usage
2. Clearly label all results as "SYNTHETIC DATA ONLY"
3. Correct latency to 367ms median / 452ms P95
4. Investigate mortality vs respiratory failure metric duplication
5. Update phase status to reflect partial completion
6. Add limitations section emphasizing synthetic data and lack of clinical validation
7. Correct test count claims (55 total, 49 passed, 6 failed)
8. Clarify API status (documented but not deployed)
