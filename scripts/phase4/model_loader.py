import os
import sys
import json
import pickle
import logging
import numpy as np
import tensorflow as tf
from pathlib import Path
from typing import Dict, Any

logger = logging.getLogger(__name__)

class ModelLoader:
    """Loads and manages machine learning models for the Phase 4 Inference Engine."""
    
    def __init__(self, config: Dict[str, Any], project_root: str):
        self.config = config
        self.project_root = Path(project_root)
        self.models = {
            'xgboost': {},
            'lstm': None,
            'attention': None,
            'ensemble': None
        }
        self.scaler = None
        self.feature_names = None
        
    def load_all_models(self) -> bool:
        """Loads all required models, scalers, and metadata."""
        try:
            # 1. Load XGBoost Models
            xgb_paths = self.config.get('models', {}).get('xgboost', {})
            for outcome, rel_path in xgb_paths.items():
                full_path = self.project_root / rel_path
                with open(full_path, 'rb') as f:
                    self.models['xgboost'][outcome] = pickle.load(f)
                logger.info(f"Loaded XGBoost model for {outcome}")

            # 2. Load LSTM
            lstm_path = self.project_root / self.config['models']['lstm']
            self.models['lstm'] = tf.keras.models.load_model(lstm_path)
            logger.info("Loaded standard LSTM model.")

            # 3. Load Attention LSTM (with custom AttentionLayer)
            attn_path = self.project_root / self.config['models']['attention']
            
            # Setup path to import custom layer
            sys.path.insert(0, str(self.project_root))
            from scripts.phase3.model_builders import AttentionLayer
            
            self.models['attention'] = tf.keras.models.load_model(
                attn_path, 
                custom_objects={'AttentionLayer': AttentionLayer}
            )
            logger.info("Loaded Attention-LSTM model.")

            # 4. Load Ensemble / Meta-learners
            ensemble_path = self.project_root / self.config['models']['ensemble']
            with open(ensemble_path, 'rb') as f:
                self.models['ensemble'] = pickle.load(f)
            logger.info("Loaded Ensemble Meta-learners.")

            # 5. Load Scaler
            scaler_path = self.project_root / self.config['data']['scaler']
            with open(scaler_path, 'rb') as f:
                self.scaler = pickle.load(f)
            logger.info("Loaded Feature Scaler.")

            # 6. Load Feature Names
            fn_path = self.project_root / self.config['data']['feature_names']
            with open(fn_path, 'r') as f:
                self.feature_names = json.load(f)
            logger.info(f"Loaded {len(self.feature_names)} feature names.")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to load models: {str(e)}")
            return False

    def validate_models(self) -> bool:
        """Validates all loaded models by running dummy data through them."""
        try:
            n_features = len(self.feature_names)
            dummy_3d = np.zeros((2, 24, n_features), dtype=np.float32)
            dummy_flat = dummy_3d.reshape((2, 24 * n_features))
            
            # Validate XGBoost
            for outcome, model in self.models['xgboost'].items():
                preds = model.predict_proba(dummy_flat)
                assert preds.shape[0] == 2
                
            # Validate LSTM
            lstm_preds = self.models['lstm'].predict(dummy_3d, verbose=0)
            assert lstm_preds.shape == (2, len(self.config['outcomes']))
            
            # Validate Attention
            attn_preds = self.models['attention'].predict(dummy_3d, verbose=0)
            assert attn_preds.shape == (2, len(self.config['outcomes']))
            
            # Validate Ensemble
            # For each outcome, ensemble needs predictions from xgb, lstm, attention
            for i, outcome in enumerate(self.config['outcomes']):
                meta_learner = self.models['ensemble'][outcome]
                # Dummy features for meta learner (e.g., 3 predictions)
                dummy_meta = np.zeros((2, 3), dtype=np.float32)
                ens_pred = meta_learner.predict_proba(dummy_meta)
                assert ens_pred.shape[0] == 2
                
            logger.info("Model validation successful.")
            return True
        except Exception as e:
            logger.error(f"Model validation failed: {str(e)}")
            return False

    def get_model(self, name: str) -> Any:
        """Returns a specific model by name."""
        if name in self.models:
            return self.models[name]
        return None
