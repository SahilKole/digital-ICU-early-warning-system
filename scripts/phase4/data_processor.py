import logging
import numpy as np
import pandas as pd
from typing import Dict, Any, Tuple, List

logger = logging.getLogger(__name__)

class DataProcessor:
    """Processes patient data for the Inference Engine."""
    
    def __init__(self, scaler: Any, feature_names: List[str], config: Dict[str, Any]):
        self.scaler = scaler
        self.feature_names = feature_names
        self.config = config
        
    def validate_input(self, patient_data: dict) -> Tuple[bool, str]:
        """
        Validates that all required features are present and within valid ranges.
        patient_data should be a dictionary mapping feature names to lists/arrays of 24 hourly values.
        """
        for feature in self.feature_names:
            if feature not in patient_data:
                return False, f"Missing required feature: {feature}"
            
            values = patient_data[feature]
            if len(values) != 24:
                return False, f"Feature {feature} must have exactly 24 hourly measurements (got {len(values)})"
                
            # Note: Add specific physiological range checks here if defined in config
            
        return True, "Valid"

    def handle_missing(self, data: np.ndarray) -> np.ndarray:
        """
        Handles missing values in the 24-hour window using forward-fill,
        backward-fill, and median imputation.
        data shape: (N, 24, 77) or (24, 77)
        """
        df = pd.DataFrame(data.reshape(-1, len(self.feature_names)), columns=self.feature_names)
        
        # Forward fill then backward fill
        df = df.ffill().bfill()
        
        # If any remain, fill with median (fallback)
        df = df.fillna(df.median().fillna(0))
        
        return df.values.reshape(data.shape)

    def normalize(self, data: np.ndarray) -> np.ndarray:
        """
        Applies standard scaler to the data.
        """
        original_shape = data.shape
        flat_data = data.reshape(-1, original_shape[-1])
        scaled = self.scaler.transform(flat_data)
        return scaled.reshape(original_shape)

    def create_tensor(self, patient_data: dict) -> np.ndarray:
        """
        Converts a dictionary of patient data into a (1, 24, 77) tensor.
        """
        # Stack into shape (24, 77) based on feature order
        data_matrix = np.column_stack([
            np.array(patient_data[feat], dtype=np.float32) for feat in self.feature_names
        ])
        
        data_matrix = self.handle_missing(data_matrix)
        data_matrix = self.normalize(data_matrix)
        
        return np.expand_dims(data_matrix, axis=0)  # Shape (1, 24, 77)
        
    def create_tensor_from_dataframe(self, df: pd.DataFrame) -> np.ndarray:
        """
        Converts a pandas DataFrame (with 24 rows, 77 columns) to tensor.
        """
        # Ensure column order
        df = df[self.feature_names]
        data_matrix = self.handle_missing(df.values)
        data_matrix = self.normalize(data_matrix)
        return np.expand_dims(data_matrix, axis=0)

    def flatten_for_xgboost(self, tensor: np.ndarray) -> np.ndarray:
        """
        Flattens a 3D tensor (N, 24, 77) to 2D (N, 1848) for XGBoost.
        """
        N, timesteps, features = tensor.shape
        return tensor.reshape(N, timesteps * features)
