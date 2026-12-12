"""
Phase 4 - Latency Benchmark
Measures single-patient prediction latency on this machine.
"""
import time
import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.phase4.inference.model_loader import ModelLoader
from scripts.phase4.inference.data_processor import DataProcessor
from scripts.phase4.inference.inference_engine import InferenceEngine
from scripts.phase4.risk_scoring.risk_scorer import RiskScorer
from scripts.phase4.explainability.shap_explainer import SHAPExplainer
from scripts.phase4.clinical.recommendation_engine import RecommendationEngine


def create_sample_measurements():
    """Create sample patient measurements."""
    return [
        {
            'hr': 90 + i, 'sbp': 120, 'dbp': 80, 'map_bp': 93,
            'rr': 16, 'temp': 37.0, 'spo2': 98, 'fio2': 0.21,
            'lactate': 1.5, 'creatinine': 1.0, 'bun': 20, 'ph': 7.4
        }
        for i in range(24)
    ]


def run_single_prediction(
    data_processor,
    inference_engine,
    risk_scorer,
    shap_explainer,
    recommendation_engine,
    measurements
):
    """Run a complete prediction pipeline."""
    # Process input
    X, _ = data_processor.validate_and_process(measurements)

    # Run inference
    predictions = inference_engine.predict_ensemble(X)

    # Compute risks
    risks = risk_scorer.compute_all_risks(predictions)

    # Get risk factors (SHAP)
    X_flat = X.reshape(1, -1)
    shap_explanations = shap_explainer.explain_all_outcomes(X_flat, top_k=5, verify_sum=False)

    risk_factors_by_outcome = {}
    for outcome, expl in shap_explanations.items():
        if 'top_features' in expl:
            risk_factors_by_outcome[outcome] = expl['top_features']

    # Generate recommendations
    recommendations = recommendation_engine.generate_recommendations(
        risks, risk_factors_by_outcome
    )

    return predictions, risks, recommendations


def benchmark_latency(n_iterations=200):
    """
    Benchmark prediction latency.

    Args:
        n_iterations: Number of predictions to run
    """
    print("="*80)
    print("Phase 4 Latency Benchmark")
    print("="*80)
    print(f"Running {n_iterations} single-patient predictions...")
    print()

    # Load models (not included in timing)
    print("Loading models (not counted in latency)...")
    loader = ModelLoader()
    loaded = loader.load_all()

    data_processor = DataProcessor(
        scaler=loaded['scaler'],
        feature_names=loaded['feature_names']
    )

    inference_engine = InferenceEngine(
        models=loaded['models'],
        outcome_names=loaded['outcome_names']
    )

    risk_scorer = RiskScorer()

    shap_explainer = SHAPExplainer(
        xgboost_models=loaded['models']['xgboost'],
        feature_names=loaded['feature_names']
    )

    recommendation_engine = RecommendationEngine()

    # Warm-up run (not counted)
    print("Warm-up run...")
    measurements = create_sample_measurements()
    run_single_prediction(
        data_processor, inference_engine, risk_scorer,
        shap_explainer, recommendation_engine, measurements
    )

    # Benchmark runs
    print(f"\nRunning {n_iterations} timed predictions...")
    latencies_ms = []

    for i in range(n_iterations):
        measurements = create_sample_measurements()

        start_time = time.time()
        run_single_prediction(
            data_processor, inference_engine, risk_scorer,
            shap_explainer, recommendation_engine, measurements
        )
        end_time = time.time()

        latency_ms = (end_time - start_time) * 1000
        latencies_ms.append(latency_ms)

        if (i + 1) % 50 == 0:
            print(f"  Completed {i + 1}/{n_iterations}...")

    # Compute statistics
    latencies_ms = np.array(latencies_ms)
    median_ms = np.median(latencies_ms)
    p95_ms = np.percentile(latencies_ms, 95)
    max_ms = np.max(latencies_ms)
    min_ms = np.min(latencies_ms)
    mean_ms = np.mean(latencies_ms)

    print()
    print("="*80)
    print("Latency Results")
    print("="*80)
    print(f"Iterations:  {n_iterations}")
    print(f"Median:      {median_ms:.1f} ms")
    print(f"Mean:        {mean_ms:.1f} ms")
    print(f"P95:         {p95_ms:.1f} ms")
    print(f"Max:         {max_ms:.1f} ms")
    print(f"Min:         {min_ms:.1f} ms")
    print()

    # Target assessment
    target_ms = 500
    if p95_ms < target_ms:
        print(f"✓ P95 latency ({p95_ms:.1f} ms) is BELOW the {target_ms} ms target")
    else:
        print(f"✗ P95 latency ({p95_ms:.1f} ms) EXCEEDS the {target_ms} ms target")

    print()
    print("="*80)

    # Save results
    output_dir = Path("reports/phase4")
    output_dir.mkdir(parents=True, exist_ok=True)

    report_path = output_dir / "latency.md"
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("# Phase 4 Latency Benchmark\n\n")
        f.write(f"**Date:** 2026-10-17\n")
        f.write(f"**Machine:** {sys.platform} (Windows)\n")
        f.write(f"**Iterations:** {n_iterations}\n\n")

        f.write("## Measured Latency\n\n")
        f.write(f"- **Median:** {median_ms:.1f} ms\n")
        f.write(f"- **Mean:** {mean_ms:.1f} ms\n")
        f.write(f"- **P95:** {p95_ms:.1f} ms\n")
        f.write(f"- **Max:** {max_ms:.1f} ms\n")
        f.write(f"- **Min:** {min_ms:.1f} ms\n\n")

        f.write("## Target Assessment\n\n")
        f.write(f"Target: P95 < {target_ms} ms\n\n")

        if p95_ms < target_ms:
            f.write(f"**Result:** ✓ PASSED - P95 latency ({p95_ms:.1f} ms) is below target\n\n")
        else:
            f.write(f"**Result:** ✗ NOT MET - P95 latency ({p95_ms:.1f} ms) exceeds target\n\n")

        f.write("## Measurement Details\n\n")
        f.write("Latency measured for complete prediction pipeline:\n")
        f.write("1. Input validation and preprocessing\n")
        f.write("2. Ensemble model inference (XGBoost, LSTM, Attention-LSTM)\n")
        f.write("3. Risk score computation\n")
        f.write("4. SHAP explainability (top-5 factors per outcome)\n")
        f.write("5. Clinical recommendation generation\n\n")

        f.write("**Note:** Model loading time is excluded from measurements.\n")

    print(f"Report saved to: {report_path}")

    return {
        'median_ms': median_ms,
        'mean_ms': mean_ms,
        'p95_ms': p95_ms,
        'max_ms': max_ms,
        'min_ms': min_ms
    }


if __name__ == '__main__':
    results = benchmark_latency(n_iterations=200)
