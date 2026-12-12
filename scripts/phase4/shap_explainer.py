import shap
import numpy as np
import matplotlib.pyplot as plt
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

class SHAPExplainer:
    """Uses SHAP to explain XGBoost model predictions."""
    
    def __init__(self, model_loader: Any, feature_names: List[str], config: Dict[str, Any]):
        self.model_loader = model_loader
        self.feature_names = feature_names
        # Flatten feature names for the 24h * 77 features matrix
        self.flat_feature_names = [
            f"{feat}_h{t}" for t in range(24) for feat in feature_names
        ]
        self.config = config
        self.explainers = {}
        
    def initialize(self, background_data: np.ndarray):
        """
        Initializes TreeExplainers for each XGBoost model using background data.
        background_data should be of shape (N, 1848).
        """
        xgb_models = self.model_loader.get_model('xgboost')
        if not xgb_models:
            logger.error("XGBoost models not found in ModelLoader.")
            return
            
        for outcome, model in xgb_models.items():
            # Use TreeExplainer for fast SHAP computation on tree-based models
            self.explainers[outcome] = shap.TreeExplainer(model, data=background_data)
        logger.info("SHAP TreeExplainers initialized for all XGBoost models.")

    def explain_prediction(self, X_flat: np.ndarray, outcome: str) -> Dict[str, Any]:
        """
        Computes SHAP values for a given prediction.
        X_flat should be of shape (1, 1848).
        """
        if outcome not in self.explainers:
            raise ValueError(f"No explainer found for outcome: {outcome}")
            
        explainer = self.explainers[outcome]
        shap_values = explainer.shap_values(X_flat)
        expected_value = explainer.expected_value
        
        # Determine the base value (handle arrays if multi-class, though binary is expected)
        if isinstance(expected_value, (list, np.ndarray)):
            expected_value = expected_value[-1] # Usually positive class
            
        if isinstance(shap_values, list):
            shap_values = shap_values[-1]
            
        return {
            'shap_values': shap_values[0],  # Single sample
            'base_value': expected_value,
            'features': X_flat[0]
        }

    def get_top_features(self, shap_values: np.ndarray, features: np.ndarray, n: int = 5) -> List[Dict[str, Any]]:
        """
        Returns the top `n` features contributing to the prediction.
        """
        # Get absolute SHAP values for ranking
        abs_shap = np.abs(shap_values)
        top_indices = np.argsort(abs_shap)[::-1][:n]
        
        top_features = []
        for idx in top_indices:
            feature_name = self.flat_feature_names[idx]
            contribution = shap_values[idx]
            top_features.append({
                'name': feature_name,
                'value': features[idx],
                'contribution': contribution,
                'direction': 'increases risk' if contribution > 0 else 'decreases risk'
            })
            
        return top_features

    def plot_waterfall(self, shap_values: np.ndarray, base_value: float, features: np.ndarray, outcome_name: str, save_path: str):
        """Generates a SHAP waterfall plot and saves it."""
        explanation = shap.Explanation(
            values=shap_values,
            base_values=base_value,
            data=features,
            feature_names=self.flat_feature_names
        )
        plt.figure()
        shap.plots.waterfall(explanation, show=False)
        plt.title(f"SHAP Waterfall - {outcome_name}")
        plt.tight_layout()
        plt.savefig(save_path)
        plt.close()

    def plot_summary(self, shap_values_all: np.ndarray, features_all: np.ndarray, outcome_name: str, save_path: str):
        """Generates a SHAP summary beeswarm plot for a batch of predictions."""
        plt.figure()
        shap.summary_plot(shap_values_all, features_all, feature_names=self.flat_feature_names, show=False)
        plt.title(f"SHAP Summary - {outcome_name}")
        plt.tight_layout()
        plt.savefig(save_path)
        plt.close()

    def plot_force(self, shap_values: np.ndarray, base_value: float, features: np.ndarray, outcome_name: str, save_path: str):
        """Generates a static SHAP force plot and saves it as HTML/image."""
        # Force plots are best saved as HTML when interactive
        p = shap.force_plot(
            base_value,
            shap_values,
            features,
            feature_names=self.flat_feature_names,
            show=False,
            matplotlib=True
        )
        plt.title(f"SHAP Force - {outcome_name}")
        plt.tight_layout()
        plt.savefig(save_path)
        plt.close()
