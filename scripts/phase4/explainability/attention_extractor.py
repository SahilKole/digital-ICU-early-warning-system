"""
Phase 4 - Attention Extractor
Extracts attention weights from Attention-LSTM model to show which timesteps
the model focuses on for each outcome.
"""
import numpy as np
import tensorflow as tf
from typing import Dict, List, Any


class AttentionExtractor:
    """Extracts and interprets attention weights from Attention-LSTM model."""

    def __init__(self, attention_model: tf.keras.Model):
        """
        Initialize attention extractor.

        Args:
            attention_model: Trained Attention-LSTM model
        """
        self.model = attention_model
        self.attention_layer = None

        # Find attention layer
        for layer in self.model.layers:
            if 'attention' in layer.name.lower():
                self.attention_layer = layer
                break

    def extract_attention_weights(self, X: np.ndarray) -> np.ndarray:
        """
        Extract attention weights for input sequence.

        Args:
            X: Input array, shape (1, timesteps, features)

        Returns:
            Attention weights, shape (1, timesteps)
        """
        if self.attention_layer is None:
            # Return uniform weights if no attention layer found
            timesteps = X.shape[1]
            return np.ones((1, timesteps)) / timesteps

        # Create model to output attention weights
        attention_model = tf.keras.Model(
            inputs=self.model.input,
            outputs=self.attention_layer.output
        )

        # Get attention weights
        attention_output = attention_model.predict(X, verbose=0)

        # Attention weights are typically the last dimension
        if len(attention_output.shape) == 3:
            # Take mean across feature dimension if needed
            attention_weights = np.mean(attention_output, axis=-1)
        else:
            attention_weights = attention_output

        return attention_weights

    def interpret_attention(
        self,
        X: np.ndarray,
        attention_weights: np.ndarray,
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        Interpret attention weights to identify important timesteps.

        Args:
            X: Input array, shape (1, timesteps, features)
            attention_weights: Attention weights, shape (1, timesteps)
            top_k: Number of top timesteps to return

        Returns:
            Dict with attention interpretation
        """
        timesteps = X.shape[1]
        weights = attention_weights.flatten()

        # Get top timesteps by attention weight
        top_indices = np.argsort(weights)[-top_k:][::-1]

        top_timesteps = []
        for idx in top_indices:
            # Timesteps are indexed from oldest (0) to most recent (timesteps-1)
            hours_ago = timesteps - idx - 1

            top_timesteps.append({
                'timestep_index': int(idx),
                'hours_ago': int(hours_ago),
                'attention_weight': float(weights[idx]),
                'relative_importance': float(weights[idx] / weights.sum())
            })

        return {
            'top_timesteps': top_timesteps,
            'total_timesteps': timesteps,
            'attention_distribution': weights.tolist(),
            'note': 'Attention weights show which time points the model focuses on'
        }

    def explain(self, X: np.ndarray, top_k: int = 5) -> Dict[str, Any]:
        """
        Generate complete attention explanation.

        Args:
            X: Input array, shape (1, timesteps, features)
            top_k: Number of top timesteps to return

        Returns:
            Dict with attention explanation
        """
        attention_weights = self.extract_attention_weights(X)
        interpretation = self.interpret_attention(X, attention_weights, top_k)

        return {
            'method': 'Attention',
            'model': 'Attention-LSTM',
            **interpretation
        }


if __name__ == '__main__':
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))

    from inference.model_loader import ModelLoader
    from inference.data_processor import DataProcessor

    print("Testing AttentionExtractor...")

    # Load models
    loader = ModelLoader()
    loaded = loader.load_all()

    # Create processor
    processor = DataProcessor(
        scaler=loaded['scaler'],
        feature_names=loaded['feature_names']
    )

    # Create extractor
    extractor = AttentionExtractor(loaded['models']['attention'])

    # Test data
    measurements = [
        {
            'hr': 90 + i*2, 'sbp': 120 - i, 'dbp': 80, 'map_bp': 93,
            'rr': 16, 'temp': 37.0, 'spo2': 98, 'fio2': 0.21,
            'lactate': 1.5, 'creatinine': 1.0, 'bun': 20, 'ph': 7.4
        }
        for i in range(24)
    ]

    X, _ = processor.validate_and_process(measurements)
    print(f"Input shape: {X.shape}")

    # Extract attention
    explanation = extractor.explain(X, top_k=5)

    print("\nAttention Explanation:")
    print(f"Model: {explanation['model']}")
    print(f"Total timesteps: {explanation['total_timesteps']}")

    print("\nTop 5 Timesteps by Attention:")
    print(f"{'Hours Ago':<12} {'Timestep':<10} {'Weight':<12} {'Importance':<12}")
    print("-" * 50)
    for ts in explanation['top_timesteps']:
        print(f"{ts['hours_ago']:<12} {ts['timestep_index']:<10} "
              f"{ts['attention_weight']:<12.4f} {ts['relative_importance']:<12.2%}")

    print("\nAttentionExtractor tests completed!")
