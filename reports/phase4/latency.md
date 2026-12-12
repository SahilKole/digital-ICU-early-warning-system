# Phase 4 Latency Benchmark

**Date:** 2026-10-17
**Machine:** win32 (Windows)
**Iterations:** 200

## Measured Latency

- **Median:** 367.3 ms
- **Mean:** 372.9 ms
- **P95:** 452.6 ms
- **Max:** 581.2 ms
- **Min:** 315.9 ms

## Target Assessment

Target: P95 < 500 ms

**Result:** ✓ PASSED - P95 latency (452.6 ms) is below target

## Measurement Details

Latency measured for complete prediction pipeline:
1. Input validation and preprocessing
2. Ensemble model inference (XGBoost, LSTM, Attention-LSTM)
3. Risk score computation
4. SHAP explainability (top-5 factors per outcome)
5. Clinical recommendation generation

**Note:** Model loading time is excluded from measurements.
