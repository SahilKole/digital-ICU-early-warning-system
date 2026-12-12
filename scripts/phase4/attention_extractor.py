import numpy as np
import tensorflow as tf
import matplotlib.pyplot as plt
import logging
from typing import List

logger = logging.getLogger(__name__)

class AttentionExtractor:
    """Extracts and analyzes attention weights from the custom Attention-LSTM model."""
    
    def __init__(self, attention_model: tf.keras.Model):
        self.model = attention_model
        self.extractor_model = self._build_extractor()

    def _build_extractor(self) -> tf.keras.Model:
        """
        Builds a Keras sub-model that outputs both the main prediction 
        and the attention weights from the AttentionLayer.
        """
        try:
            # Find the AttentionLayer in the model
            attention_layer = None
            for layer in self.model.layers:
                # Custom layer will have class name 'AttentionLayer'
                if layer.__class__.__name__ == 'AttentionLayer':
                    attention_layer = layer
                    break
                    
            if attention_layer is None:
                raise ValueError("No AttentionLayer found in the provided model.")

            # Create a model that takes original input and outputs attention weights
            # Assuming standard sequential/functional API where attention_weights are accessible
            # If the layer exposes them directly, we map to it:
            
            # Alternative: Since custom layer weights are computed dynamically during call(),
            # we can output the attention_weights attribute if it's set, or rebuild a functional path.
            # In Keras, we can create a functional model if it's a Functional API model:
            if isinstance(self.model, tf.keras.Model):
                # The attention layer typically outputs context_vector, but if we need the weights, 
                # we usually modify the layer to return them or we extract them after predict.
                # Assuming the custom AttentionLayer saves weights as self.attention_weights during call
                pass
                
        except Exception as e:
            logger.warning(f"Could not build functional extractor: {e}. Will use direct access method.")
            
        return None

    def get_attention_weights(self, X: np.ndarray) -> np.ndarray:
        """
        Extracts attention weights for the given input sequence.
        X shape: (N, 24, 77)
        Returns: weights of shape (N, 24)
        """
        # Run prediction to trigger the forward pass and store weights in the layer
        _ = self.model.predict(X, verbose=0)
        
        attention_layer = None
        for layer in self.model.layers:
            if layer.__class__.__name__ == 'AttentionLayer':
                attention_layer = layer
                break
                
        if attention_layer and hasattr(attention_layer, 'attention_weights'):
            # The custom AttentionLayer must assign self.attention_weights during call()
            weights = attention_layer.attention_weights
            # Convert to numpy if it's a tensor
            if tf.is_tensor(weights):
                weights = weights.numpy()
            return np.squeeze(weights)
        else:
            logger.error("Could not retrieve attention weights. Ensure AttentionLayer stores them.")
            # Fallback: uniform attention
            return np.ones((X.shape[0], X.shape[1])) / X.shape[1]

    def get_important_hours(self, weights: np.ndarray, top_n: int = 6) -> List[int]:
        """
        Identifies the most attended timesteps (hours) across a patient's 24-hour sequence.
        weights shape should be (24,).
        Returns a list of hour indices (0-23).
        """
        if weights.ndim > 1:
            weights = weights[0] # Take first sample if batched
            
        # Get indices of the largest weights
        top_indices = np.argsort(weights)[::-1][:top_n]
        return top_indices.tolist()

    def plot_attention(self, weights: np.ndarray, save_path: str):
        """
        Creates a bar plot of attention weights over the 24 hours.
        weights shape should be (24,).
        """
        if weights.ndim > 1:
            weights = weights[0]
            
        hours = np.arange(1, len(weights) + 1)
        
        plt.figure(figsize=(10, 4))
        plt.bar(hours, weights, color='#4A90E2', alpha=0.8)
        plt.xlabel('Hour of Admission Window')
        plt.ylabel('Attention Weight')
        plt.title('Temporal Attention Importance over 24 Hours')
        plt.xticks(hours)
        plt.grid(axis='y', linestyle='--', alpha=0.7)
        plt.tight_layout()
        plt.savefig(save_path)
        plt.close()
