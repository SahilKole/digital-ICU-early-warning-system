"""
Phase 4 - Model Loader
Loads Phase 3 trained models with clear error messages for missing files.
"""
import pickle
import json
from pathlib import Path
from typing import Dict, Any, Optional
import tensorflow as tf
import sys

# Add project root to path for custom layers
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    from scripts.phase3.model_builders import AttentionLayer
except ImportError:
    AttentionLayer = None


class ModelLoader:
    """Loads Phase 3 models for inference with file validation."""

    def __init__(self, base_dir: Optional[Path] = None):
        """
        Initialize model loader.

        Args:
            base_dir: Base directory for the project. Defaults to project root.
        """
        self.base_dir = base_dir or Path(__file__).parent.parent.parent.parent
        self.models = {}
        self.scaler = None
        self.feature_names = None
        self.outcome_names = ['sepsis', 'respiratory_failure', 'aki', 'cardiac', 'mortality']

    def load_all(self) -> Dict[str, Any]:
        """
        Load all Phase 3 models, scaler, and feature names.

        Returns:
            Dict containing all loaded models and metadata.

        Raises:
            FileNotFoundError: If any required model file is missing.
            ValueError: If model loading fails.
        """
        print("Loading Phase 3 models...")

        # Load XGBoost models
        self.models['xgboost'] = self._load_xgboost_models()
        print("  XGBoost models loaded")

        # Load LSTM model
        self.models['lstm'] = self._load_lstm_model()
        print("  LSTM model loaded")

        # Load Attention-LSTM model
        self.models['attention'] = self._load_attention_model()
        print("  Attention-LSTM model loaded")

        # Load scaler
        self.scaler = self._load_scaler()
        print("  Feature scaler loaded")

        # Load feature names
        self.feature_names = self._load_feature_names()
        print("  Feature names loaded")

        print(f"All models loaded successfully. {len(self.feature_names)} features.")

        return {
            'models': self.models,
            'scaler': self.scaler,
            'feature_names': self.feature_names,
            'outcome_names': self.outcome_names
        }

    def _load_xgboost_models(self) -> Dict[str, Any]:
        """Load all XGBoost models for each outcome."""
        xgb_models = {}
        xgb_dir = self.base_dir / 'models' / 'phase3' / 'xgboost'

        if not xgb_dir.exists():
            raise FileNotFoundError(
                f"XGBoost model directory not found: {xgb_dir}\n"
                f"Expected structure: models/phase3/xgboost/"
            )

        for outcome in self.outcome_names:
            model_path = xgb_dir / f'xgb_{outcome}.pkl'
            if not model_path.exists():
                raise FileNotFoundError(
                    f"XGBoost model file missing: {model_path}\n"
                    f"Required file: xgb_{outcome}.pkl in {xgb_dir}"
                )

            try:
                with open(model_path, 'rb') as f:
                    xgb_models[outcome] = pickle.load(f)
            except Exception as e:
                raise ValueError(
                    f"Failed to load XGBoost model for {outcome}: {model_path}\n"
                    f"Error: {str(e)}"
                )

        return xgb_models

    def _load_lstm_model(self) -> tf.keras.Model:
        """Load LSTM model."""
        model_path = self.base_dir / 'models' / 'phase3' / 'lstm' / 'lstm_model.keras'

        if not model_path.exists():
            raise FileNotFoundError(
                f"LSTM model file not found: {model_path}\n"
                f"Expected file: models/phase3/lstm/lstm_model.keras"
            )

        try:
            model = tf.keras.models.load_model(model_path)
            return model
        except Exception as e:
            raise ValueError(
                f"Failed to load LSTM model: {model_path}\n"
                f"Error: {str(e)}"
            )

    def _load_attention_model(self) -> tf.keras.Model:
        """Load Attention-LSTM model."""
        model_path = self.base_dir / 'models' / 'phase3' / 'attention' / 'attention_lstm_model.keras'

        if not model_path.exists():
            raise FileNotFoundError(
                f"Attention-LSTM model file not found: {model_path}\n"
                f"Expected file: models/phase3/attention/attention_lstm_model.keras"
            )

        if AttentionLayer is None:
            raise ImportError(
                "AttentionLayer not found. Ensure scripts/phase3/model_builders.py is available."
            )

        try:
            model = tf.keras.models.load_model(
                model_path,
                custom_objects={'AttentionLayer': AttentionLayer}
            )
            return model
        except Exception as e:
            raise ValueError(
                f"Failed to load Attention-LSTM model: {model_path}\n"
                f"Error: {str(e)}"
            )

    def _load_scaler(self) -> Any:
        """Load feature scaler."""
        scaler_path = self.base_dir / 'data' / 'processed' / 'feature_scaler.pkl'

        if not scaler_path.exists():
            raise FileNotFoundError(
                f"Feature scaler file not found: {scaler_path}\n"
                f"Expected file: data/processed/feature_scaler.pkl"
            )

        try:
            with open(scaler_path, 'rb') as f:
                scaler = pickle.load(f)
            return scaler
        except Exception as e:
            raise ValueError(
                f"Failed to load feature scaler: {scaler_path}\n"
                f"Error: {str(e)}"
            )

    def _load_feature_names(self) -> list:
        """Load feature names."""
        feature_path = self.base_dir / 'data' / 'processed' / 'feature_names.json'

        if not feature_path.exists():
            raise FileNotFoundError(
                f"Feature names file not found: {feature_path}\n"
                f"Expected file: data/processed/feature_names.json"
            )

        try:
            with open(feature_path, 'r') as f:
                feature_names = json.load(f)
            return feature_names
        except Exception as e:
            raise ValueError(
                f"Failed to load feature names: {feature_path}\n"
                f"Error: {str(e)}"
            )

    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about loaded models.

        Returns:
            Dict with model metadata.
        """
        if not self.models:
            return {
                'models_loaded': False,
                'message': 'Models not loaded. Call load_all() first.'
            }

        return {
            'models_loaded': True,
            'feature_count': len(self.feature_names) if self.feature_names else 0,
            'outcome_names': self.outcome_names,
            'model_types': list(self.models.keys()),
            'sequence_length': 24
        }


if __name__ == '__main__':
    # Test model loading
    loader = ModelLoader()
    try:
        results = loader.load_all()
        print("\nModel loading test successful!")
        print(f"Models loaded: {list(results['models'].keys())}")
        print(f"Features: {len(results['feature_names'])}")
        print(f"Outcomes: {results['outcome_names']}")
    except Exception as e:
        print(f"\nModel loading failed: {str(e)}")
        raise
