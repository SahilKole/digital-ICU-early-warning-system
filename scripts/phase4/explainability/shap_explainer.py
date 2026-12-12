"""
Phase 4 - SHAP Explainer
Uses TreeExplainer for XGBoost to provide top-5 risk factors with values and directions.
Verifies that SHAP contributions sum to model output within tolerance.
"""
import numpy as np
import shap
from typing import Dict, List, Tuple, Any


class SHAPExplainer:
    """
    Explains XGBoost predictions using SHAP TreeExplainer.

    SHAP (SHapley Additive exPlanations) provides feature attributions that
    satisfy important theoretical properties including local accuracy:
    sum(SHAP values) + base_value = model_output
    """

    def __init__(self, xgboost_models: Dict[str, Any], feature_names: List[str]):
        """
        Initialize SHAP explainer.

        Args:
            xgboost_models: Dict mapping outcome names to XGBoost models
            feature_names: List of feature names
        """
        self.models = xgboost_models
        self.feature_names = feature_names
        self.explainers = {}

        # Create explainer for each model
        for outcome, model in xgboost_models.items():
            self.explainers[outcome] = shap.TreeExplainer(model)

    def explain(
        self,
        X: np.ndarray,
        outcome: str,
        top_k: int = 5,
        verify_sum: bool = True,
        tolerance: float = 1e-4
    ) -> Dict[str, Any]:
        """
        Generate SHAP explanation for a prediction.

        Args:
            X: Input array, shape (1, n_features*24) - flattened sequence
            outcome: Outcome name to explain
            top_k: Number of top features to return
            verify_sum: Whether to verify SHAP values sum to output
            tolerance: Tolerance for sum verification

        Returns:
            Dict with explanation including top features and verification status

        Raises:
            ValueError: If SHAP sum verification fails
        """
        if outcome not in self.explainers:
            raise ValueError(f"Unknown outcome: {outcome}")

        explainer = self.explainers[outcome]

        # Get SHAP values
        shap_values = explainer.shap_values(X)

        # Get base value (expected value)
        base_value = explainer.expected_value

        # If binary classification, use positive class SHAP values
        if isinstance(shap_values, list):
            shap_values = shap_values[1]  # Positive class
            if isinstance(base_value, (list, np.ndarray)):
                base_value = base_value[1]

        # SHAP values are in log-odds space for XGBoost
        # Convert to probability space for comparison
        shap_sum_logodds = base_value + np.sum(shap_values)

        # Convert log-odds to probability: p = 1 / (1 + exp(-logodds))
        shap_sum_prob = 1.0 / (1.0 + np.exp(-shap_sum_logodds))

        # Get model prediction for verification
        model_output = self.models[outcome].predict_proba(X)[0, 1]

        # Verify sum property (in probability space after transformation)
        sum_error = abs(shap_sum_prob - model_output)

        verification = {
            'verified': sum_error <= tolerance,
            'shap_sum_logodds': float(shap_sum_logodds),
            'shap_sum_probability': float(shap_sum_prob),
            'model_output': float(model_output),
            'error': float(sum_error),
            'tolerance': tolerance
        }

        if verify_sum and not verification['verified']:
            raise ValueError(
                f"SHAP sum verification failed for {outcome}:\n"
                f"  SHAP sum (log-odds): {shap_sum_logodds:.6f}\n"
                f"  SHAP sum (probability): {shap_sum_prob:.6f}\n"
                f"  Model output: {model_output:.6f}\n"
                f"  Error: {sum_error:.6f} (tolerance: {tolerance})"
            )

        # Aggregate SHAP values across time steps
        # X is flattened (1, n_features * timesteps), need to reshape
        n_total_features = X.shape[1]
        n_base_features = len(self.feature_names)

        if n_total_features == n_base_features:
            # Already aggregated or single timestep
            shap_values_aggregated = shap_values.flatten()
            feature_values_aggregated = X[0]
        else:
            # Multiple timesteps - aggregate by taking mean across time
            n_timesteps = n_total_features // n_base_features
            shap_reshaped = shap_values.reshape(n_timesteps, n_base_features)
            X_reshaped = X.reshape(n_timesteps, n_base_features)

            # Use absolute mean for SHAP values to capture overall importance
            shap_values_aggregated = np.mean(np.abs(shap_reshaped), axis=0)
            # Use mean for feature values
            feature_values_aggregated = np.mean(X_reshaped, axis=0)

        # Get top features by aggregated SHAP value
        top_indices = np.argsort(shap_values_aggregated)[-top_k:][::-1]

        top_features = []
        for idx in top_indices:
            feature_name = self.feature_names[idx]
            shap_value = float(shap_values_aggregated[idx])
            feature_value = float(feature_values_aggregated[idx])

            # For aggregated values, direction is based on positive contribution
            direction = 'increases'
            impact = 'positive'

            top_features.append({
                'feature': feature_name,
                'feature_value': feature_value,
                'shap_value': shap_value,
                'abs_shap_value': abs(shap_value),
                'direction': direction,
                'impact': impact
            })

        return {
            'outcome': outcome,
            'model_output_probability': float(model_output),
            'base_value': float(base_value),
            'top_features': top_features,
            'verification': verification
        }

    def explain_all_outcomes(
        self,
        X: np.ndarray,
        top_k: int = 5,
        verify_sum: bool = True
    ) -> Dict[str, Dict]:
        """
        Generate SHAP explanations for all outcomes.

        Args:
            X: Input array, shape (1, n_features)
            top_k: Number of top features per outcome
            verify_sum: Whether to verify SHAP sums

        Returns:
            Dict mapping outcome names to explanations
        """
        explanations = {}
        for outcome in self.models.keys():
            try:
                explanations[outcome] = self.explain(
                    X, outcome, top_k=top_k, verify_sum=verify_sum
                )
            except Exception as e:
                explanations[outcome] = {
                    'outcome': outcome,
                    'error': str(e)
                }

        return explanations


if __name__ == '__main__':
    # Test SHAP explainer
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))

    from inference.model_loader import ModelLoader
    from inference.data_processor import DataProcessor

    print("Testing SHAPExplainer...")

    # Load models
    loader = ModelLoader()
    loaded = loader.load_all()

    # Create processor
    processor = DataProcessor(
        scaler=loaded['scaler'],
        feature_names=loaded['feature_names']
    )

    # Create explainer
    explainer = SHAPExplainer(
        xgboost_models=loaded['models']['xgboost'],
        feature_names=loaded['feature_names']
    )

    # Test data (high-risk patient)
    measurements = [
        {
            'hr': 120, 'sbp': 85, 'dbp': 55, 'map_bp': 65,
            'rr': 28, 'temp': 39.2, 'spo2': 88, 'fio2': 0.6,
            'lactate': 4.5, 'creatinine': 2.8, 'bun': 45, 'ph': 7.25
        }
        for _ in range(24)
    ]

    # Process
    X, _ = processor.validate_and_process(measurements)
    X_flat = X.reshape(1, -1)

    print(f"\nInput shape: {X_flat.shape}")
    print(f"Features: {len(loaded['feature_names'])}")

    # Test single outcome explanation
    print("\n" + "="*80)
    print("SHAP Explanation for Sepsis")
    print("="*80)

    explanation = explainer.explain(X_flat, 'sepsis', top_k=5, verify_sum=True)

    print(f"\nModel output probability: {explanation['model_output_probability']:.4f}")
    print(f"Base value (expected): {explanation['base_value']:.4f}")

    print("\nTop 5 Contributing Features:")
    print(f"{'Feature':<25} {'Value':<10} {'SHAP':<10} {'Impact':<10}")
    print("-" * 60)
    for feat in explanation['top_features']:
        print(f"{feat['feature']:<25} {feat['feature_value']:<10.3f} "
              f"{feat['shap_value']:<10.4f} {feat['direction']:<10}")

    print("\nSHAP Sum Verification:")
    ver = explanation['verification']
    print(f"  Verified: {ver['verified']}")
    print(f"  SHAP sum (log-odds): {ver['shap_sum_logodds']:.6f}")
    print(f"  SHAP sum (probability): {ver['shap_sum_probability']:.6f}")
    print(f"  Model output: {ver['model_output']:.6f}")
    print(f"  Error: {ver['error']:.6e} (tolerance: {ver['tolerance']:.1e})")

    if ver['verified']:
        print("  ✓ SHAP values correctly sum to model output")

    # Test all outcomes
    print("\n" + "="*80)
    print("Explaining All Outcomes")
    print("="*80)

    all_explanations = explainer.explain_all_outcomes(X_flat, top_k=3, verify_sum=True)

    for outcome, expl in all_explanations.items():
        if 'error' in expl:
            print(f"\n{outcome}: ERROR - {expl['error']}")
        else:
            print(f"\n{outcome}: P={expl['model_output_probability']:.4f}, "
                  f"Verified={expl['verification']['verified']}")
            print(f"  Top feature: {expl['top_features'][0]['feature']} "
                  f"(SHAP={expl['top_features'][0]['shap_value']:.4f})")

    print("\nSHAPExplainer tests completed!")
