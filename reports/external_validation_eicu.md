# External Dataset Validation Report (eICU-CRD Cohort)

- **Generated:** 2026-12-09T07:00:31.868047+00:00
- **Training Cohort:** MIMIC-IV (`features_engineered.csv`)
- **External Validation Cohort:** eICU-CRD (100 independent ICU stays)
- **Architectures Evaluated:** XGBoost, LSTM, Temporal Transformer, Weighted Ensemble

## Mean Performance Across All 5 Clinical Outcomes

| Model                           |   AUROC |   AUPRC |   Brier_Score |
|:--------------------------------|--------:|--------:|--------------:|
| Ensemble (XGB+LSTM+Transformer) |  0.475  |  0.3169 |        0.2097 |
| LSTM                            |  0.447  |  0.2912 |        0.2032 |
| Transformer                     |  0.4866 |  0.3254 |        0.2232 |
| XGBoost                         |  0.4874 |  0.3206 |        0.224  |

## Detailed Per-Outcome Validation Metrics

| Model                           | Outcome             |   AUROC |   AUPRC |   Brier_Score |
|:--------------------------------|:--------------------|--------:|--------:|--------------:|
| XGBoost                         | sepsis              |  0.459  |  0.4199 |        0.2846 |
| XGBoost                         | respiratory_failure |  0.441  |  0.3563 |        0.2794 |
| XGBoost                         | aki                 |  0.5949 |  0.3906 |        0.2073 |
| XGBoost                         | cardiac             |  0.4425 |  0.1959 |        0.1838 |
| XGBoost                         | mortality           |  0.4997 |  0.2402 |        0.1649 |
| LSTM                            | sepsis              |  0.4748 |  0.4177 |        0.249  |
| LSTM                            | respiratory_failure |  0.4093 |  0.3232 |        0.2432 |
| LSTM                            | aki                 |  0.508  |  0.3627 |        0.2055 |
| LSTM                            | cardiac             |  0.4831 |  0.2024 |        0.1614 |
| LSTM                            | mortality           |  0.36   |  0.1501 |        0.1567 |
| Transformer                     | sepsis              |  0.5239 |  0.5399 |        0.2689 |
| Transformer                     | respiratory_failure |  0.3963 |  0.3052 |        0.2849 |
| Transformer                     | aki                 |  0.5576 |  0.3883 |        0.211  |
| Transformer                     | cardiac             |  0.4538 |  0.1853 |        0.1836 |
| Transformer                     | mortality           |  0.5016 |  0.2085 |        0.1677 |
| Ensemble (XGB+LSTM+Transformer) | sepsis              |  0.4813 |  0.4433 |        0.2566 |
| Ensemble (XGB+LSTM+Transformer) | respiratory_failure |  0.3997 |  0.312  |        0.2615 |
| Ensemble (XGB+LSTM+Transformer) | aki                 |  0.5998 |  0.4233 |        0.2001 |
| Ensemble (XGB+LSTM+Transformer) | cardiac             |  0.4269 |  0.1782 |        0.1721 |
| Ensemble (XGB+LSTM+Transformer) | mortality           |  0.4672 |  0.2275 |        0.1584 |
