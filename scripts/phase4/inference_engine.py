import logging
import numpy as np
from typing import Dict, List, Any

logger = logging.getLogger(__name__)

class InferenceEngine:
    """Core engine for running patient data through the ensemble of models."""
    
    def __init__(self, model_loader: Any, data_processor: Any, config: Dict[str, Any]):
        self.model_loader = model_loader
        self.data_processor = data_processor
        self.config = config
        self.outcomes = config.get('outcomes', ['sepsis', 'respiratory_failure', 'aki', 'cardiac', 'mortality'])

    def predict_single(self, patient_tensor: np.ndarray) -> Dict[str, Any]:
        """
        Predicts outcomes for a single patient. 
        patient_tensor should be of shape (1, 24, 77).
        """
        result = self.predict_batch(patient_tensor)
        return result[0] if result else {}

    def predict_batch(self, batch_tensor: np.ndarray) -> List[Dict[str, Any]]:
        """
        Vectorized batch prediction. batch_tensor should be of shape (N, 24, 77).
        """
        X_flat = self.data_processor.flatten_for_xgboost(batch_tensor)
        
        # Get base predictions
        xgb_preds = self._predict_xgboost(X_flat)      # Shape: (N, 5)
        lstm_preds = self._predict_lstm(batch_tensor)  # Shape: (N, 5)
        attn_preds = self._predict_attention(batch_tensor) # Shape: (N, 5)
        
        # Get ensemble predictions
        ensemble_preds = self._predict_ensemble(xgb_preds, lstm_preds, attn_preds)
        
        N = batch_tensor.shape[0]
        results = []
        for i in range(N):
            patient_result = {
                'ensemble_probabilities': {outcome: float(ensemble_preds[i, j]) for j, outcome in enumerate(self.outcomes)},
                'model_predictions': {
                    'xgboost': {outcome: float(xgb_preds[i, j]) for j, outcome in enumerate(self.outcomes)},
                    'lstm': {outcome: float(lstm_preds[i, j]) for j, outcome in enumerate(self.outcomes)},
                    'attention': {outcome: float(attn_preds[i, j]) for j, outcome in enumerate(self.outcomes)}
                }
            }
            results.append(patient_result)
            
        return results

    def _predict_xgboost(self, X_flat: np.ndarray) -> np.ndarray:
        """Run all 5 XGBoost models."""
        N = X_flat.shape[0]
        preds = np.zeros((N, len(self.outcomes)))
        
        xgb_models = self.model_loader.get_model('xgboost')
        for i, outcome in enumerate(self.outcomes):
            model = xgb_models[outcome]
            # Probabilities for positive class
            preds[:, i] = model.predict_proba(X_flat)[:, 1]
            
        return preds

    def _predict_lstm(self, X: np.ndarray) -> np.ndarray:
        """Run standard LSTM."""
        lstm_model = self.model_loader.get_model('lstm')
        preds = lstm_model.predict(X, verbose=0)
        return preds

    def _predict_attention(self, X: np.ndarray) -> np.ndarray:
        """Run Attention-LSTM."""
        attn_model = self.model_loader.get_model('attention')
        preds = attn_model.predict(X, verbose=0)
        return preds

    def _predict_ensemble(self, xgb_preds: np.ndarray, lstm_preds: np.ndarray, attn_preds: np.ndarray) -> np.ndarray:
        """Run meta-learners to combine predictions."""
        N = xgb_preds.shape[0]
        ens_preds = np.zeros((N, len(self.outcomes)))
        
        meta_learners = self.model_loader.get_model('ensemble')
        for i, outcome in enumerate(self.outcomes):
            meta_model = meta_learners[outcome]
            
            # Combine the base model predictions for this outcome as meta-features
            # Shape: (N, 3)
            X_meta = np.column_stack([
                xgb_preds[:, i],
                lstm_preds[:, i],
                attn_preds[:, i]
            ])
            
            # Probabilities for positive class
            ens_preds[:, i] = meta_model.predict_proba(X_meta)[:, 1]
            
        return ens_preds
