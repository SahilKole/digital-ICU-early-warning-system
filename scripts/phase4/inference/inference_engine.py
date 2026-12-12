"""
Phase 4 - Inference Engine
Runs all models and returns per-outcome probabilities.
"""
import numpy as np
from typing import Dict, Any


class InferenceEngine:
    """Runs all Phase 3 models and returns ensemble predictions."""

    def __init__(self, models: Dict[str, Any], outcome_names: list):
        """
        Initialize inference engine.

        Args:
            models: Dict with 'xgboost', 'lstm', 'attention' models
            outcome_names: List of 5 outcome names
        """
        self.models = models
        self.outcome_names = outcome_names
        self.n_outcomes = len(outcome_names)

    def predict(self, X: np.ndarray) -> Dict[str, np.ndarray]:
        """
        Run all models and return predictions.

        Args:
            X: Input array of shape (1, 24, 77)

        Returns:
            Dict with predictions from each model and ensemble
        """
        # XGBoost predictions (needs flattened input)
        X_flat = X.reshape(1, -1)
        xgb_preds = np.zeros((1, self.n_outcomes))
        for i, outcome in enumerate(self.outcome_names):
            xgb_preds[0, i] = self.models['xgboost'][outcome].predict_proba(X_flat)[0, 1]

        # LSTM predictions
        lstm_preds = self.models['lstm'].predict(X, verbose=0)

        # Attention-LSTM predictions
        attn_preds = self.models['attention'].predict(X, verbose=0)

        # Ensemble: Simple average (as selected in Phase 3)
        ensemble_preds = (xgb_preds + lstm_preds + attn_preds) / 3

        return {
            'xgboost': xgb_preds[0],
            'lstm': lstm_preds[0],
            'attention': attn_preds[0],
            'ensemble': ensemble_preds[0]
        }

    def predict_ensemble(self, X: np.ndarray) -> Dict[str, float]:
        """
        Run ensemble prediction and return as dict.

        Args:
            X: Input array of shape (1, 24, 77)

        Returns:
            Dict mapping outcome names to probabilities
        """
        predictions = self.predict(X)
        ensemble = predictions['ensemble']

        return {
            outcome: float(prob)
            for outcome, prob in zip(self.outcome_names, ensemble)
        }


if __name__ == '__main__':
    # Test inference engine
    from model_loader import ModelLoader
    from data_processor import DataProcessor

    print("Testing InferenceEngine...")

    # Load models
    loader = ModelLoader()
    loaded = loader.load_all()

    # Create processor
    processor = DataProcessor(
        scaler=loaded['scaler'],
        feature_names=loaded['feature_names']
    )

    # Create engine
    engine = InferenceEngine(
        models=loaded['models'],
        outcome_names=loaded['outcome_names']
    )

    # Test data
    measurements = [
        {
            'hr': 95, 'sbp': 110, 'dbp': 70, 'map_bp': 83,
            'rr': 22, 'temp': 38.5, 'spo2': 94, 'fio2': 0.4,
            'lactate': 2.5, 'creatinine': 1.8, 'bun': 30, 'ph': 7.35
        }
        for _ in range(24)
    ]

    # Process
    X, _ = processor.validate_and_process(measurements)
    print(f"Input shape: {X.shape}")

    # Predict
    predictions = engine.predict(X)
    print("\nModel predictions:")
    for model_name, preds in predictions.items():
        print(f"\n{model_name}:")
        for outcome, prob in zip(loaded['outcome_names'], preds):
            print(f"  {outcome}: {prob:.4f}")

    # Ensemble prediction
    ensemble_dict = engine.predict_ensemble(X)
    print("\nEnsemble (dict format):")
    for outcome, prob in ensemble_dict.items():
        print(f"  {outcome}: {prob:.4f}")

    print("\nInferenceEngine tests completed!")
