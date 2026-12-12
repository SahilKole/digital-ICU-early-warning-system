"""
Phase 4 - Data Processor
Validates input schema, units, and ranges; applies scaler; returns (1, 24, 77) tensor.
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Tuple, Optional
from pathlib import Path


class DataProcessor:
    """
    Validates and preprocesses patient data for inference.

    Zero-padding rule: If fewer than 24 hourly rows are provided, the sequence is
    zero-padded at the beginning (older timestamps) to reach 24 rows. This represents
    the clinical scenario where a patient has recently been admitted and historical
    data is not yet available. The padding approach matches the training pipeline's
    handling of sequences shorter than the window size.
    """

    # Feature ranges and units from training data analysis
    FEATURE_RANGES = {
        # Vital signs
        'hr': (0, 300, 'bpm'),  # heart rate
        'sbp': (0, 300, 'mmHg'),  # systolic blood pressure
        'dbp': (0, 200, 'mmHg'),  # diastolic blood pressure
        'map_bp': (0, 250, 'mmHg'),  # mean arterial pressure
        'rr': (0, 100, 'breaths/min'),  # respiratory rate
        'temp': (30, 45, 'celsius'),  # temperature
        'spo2': (0, 100, '%'),  # oxygen saturation
        'fio2': (0.21, 1.0, 'fraction'),  # fraction inspired oxygen

        # Lab values
        'lactate': (0, 20, 'mmol/L'),
        'creatinine': (0, 15, 'mg/dL'),
        'bun': (0, 150, 'mg/dL'),
        'ph': (6.5, 8.0, 'pH'),
        'hemoglobin': (0, 25, 'g/dL'),
        'platelets': (0, 1000, 'K/uL'),
        'wbc': (0, 100, 'K/uL'),
        'potassium': (0, 10, 'mmol/L'),
        'sodium': (100, 200, 'mmol/L'),
        'bilirubin': (0, 50, 'mg/dL'),
        'alt': (0, 5000, 'U/L'),
        'ast': (0, 5000, 'U/L'),
        'procalcitonin': (0, 200, 'ng/mL'),

        # Derived features
        'shock_index': (0, 5, 'ratio'),
        'pulse_pressure': (0, 200, 'mmHg'),
        'qsofa': (0, 3, 'score'),
        'bun_creatinine_ratio': (0, 100, 'ratio'),

        # Demographics
        'age': (18, 120, 'years'),
        'hours_since_admission': (0, 1000, 'hours'),
    }

    REQUIRED_BASE_FEATURES = [
        'hr', 'sbp', 'dbp', 'map_bp', 'rr', 'temp', 'spo2', 'fio2',
        'lactate', 'creatinine', 'bun', 'ph'
    ]

    def __init__(self, scaler: Any, feature_names: List[str]):
        """
        Initialize data processor.

        Args:
            scaler: Fitted StandardScaler from training
            feature_names: List of 77 feature names in correct order
        """
        self.scaler = scaler
        self.feature_names = feature_names
        self.n_features = len(feature_names)
        self.sequence_length = 24

    def validate_and_process(
        self,
        measurements: List[Dict[str, float]],
        patient_metadata: Optional[Dict[str, Any]] = None
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Validate input data and convert to model-ready tensor.

        Args:
            measurements: List of dictionaries, each containing hourly measurements.
                         Should contain 24 time steps. If fewer, zero-padding is applied.
            patient_metadata: Optional dict with patient info (age, gender, ICU type)

        Returns:
            Tuple of (processed_array, validation_info)
            - processed_array: shape (1, 24, 77) ready for model input
            - validation_info: dict with validation warnings and applied rules

        Raises:
            ValueError: If input is invalid or out of acceptable ranges
        """
        validation_info = {
            'warnings': [],
            'applied_rules': [],
            'original_length': len(measurements)
        }

        # Validate sequence length
        n_rows = len(measurements)
        if n_rows == 0:
            raise ValueError("measurements list cannot be empty")

        if n_rows > self.sequence_length:
            raise ValueError(
                f"measurements list has {n_rows} rows, but maximum is {self.sequence_length}. "
                f"Use only the most recent {self.sequence_length} hourly measurements."
            )

        # Apply zero-padding if needed
        if n_rows < self.sequence_length:
            padding_count = self.sequence_length - n_rows
            validation_info['applied_rules'].append(
                f"Zero-padding rule: Added {padding_count} zero-padded rows at the beginning "
                f"(representing missing historical data for recently admitted patient)"
            )
            # Create zero-padded measurements
            zero_row = {k: 0.0 for k in self.REQUIRED_BASE_FEATURES}
            measurements = [zero_row] * padding_count + measurements

        # Validate each measurement
        for i, measurement in enumerate(measurements):
            self._validate_measurement(measurement, i, validation_info)

        # Convert to feature array
        feature_array = self._build_feature_array(measurements, patient_metadata, validation_info)

        # Apply scaling
        scaled_array = self._apply_scaling(feature_array)

        # Reshape to (1, 24, 77) for model input
        final_array = scaled_array.reshape(1, self.sequence_length, self.n_features)

        return final_array, validation_info

    def _validate_measurement(
        self,
        measurement: Dict[str, float],
        index: int,
        validation_info: Dict[str, Any]
    ) -> None:
        """Validate a single measurement dictionary."""
        # Check if this is a zero-padded row (all values are zero)
        is_zero_padded = all(measurement.get(k, 0) == 0 for k in measurement.keys())

        # Skip validation for zero-padded rows
        if is_zero_padded:
            return

        # Check for required features
        missing = [f for f in self.REQUIRED_BASE_FEATURES if f not in measurement]
        if missing:
            raise ValueError(
                f"Missing required features at index {index}: {missing}. "
                f"Required base features: {self.REQUIRED_BASE_FEATURES}"
            )

        # Validate ranges for provided features (skip zeros which may be missing data)
        for feature, value in measurement.items():
            if feature in self.FEATURE_RANGES and value != 0:
                min_val, max_val, unit = self.FEATURE_RANGES[feature]
                if not (min_val <= value <= max_val):
                    raise ValueError(
                        f"Feature '{feature}' at index {index} has value {value} {unit}, "
                        f"which is outside valid range [{min_val}, {max_val}] {unit}"
                    )

    def _build_feature_array(
        self,
        measurements: List[Dict[str, float]],
        patient_metadata: Optional[Dict[str, Any]],
        validation_info: Dict[str, Any]
    ) -> np.ndarray:
        """
        Build complete feature array matching training pipeline.

        This simplified version handles base features. In production, this would
        compute all engineered features (deltas, rolling stats, trends) as in
        the training pipeline.
        """
        # Create DataFrame
        df = pd.DataFrame(measurements)

        # Add patient metadata if provided
        if patient_metadata:
            if 'age' in patient_metadata:
                df['age'] = patient_metadata['age']
            if 'gender' in patient_metadata:
                df['gender_M'] = 1 if patient_metadata['gender'] == 'M' else 0
            if 'icu_type' in patient_metadata:
                icu_type = patient_metadata['icu_type']
                for icu in ['CCU', 'CVICU', 'MICU', 'SICU', 'TSICU']:
                    df[f'icu_{icu}'] = 1 if icu_type == icu else 0

        # Compute derived features
        if 'hr' in df.columns and 'sbp' in df.columns:
            df['shock_index'] = df['hr'] / df['sbp'].replace(0, np.nan)
            df['shock_index'] = df['shock_index'].fillna(0)

        if 'sbp' in df.columns and 'dbp' in df.columns:
            df['pulse_pressure'] = df['sbp'] - df['dbp']

        if 'bun' in df.columns and 'creatinine' in df.columns:
            df['bun_creatinine_ratio'] = df['bun'] / df['creatinine'].replace(0, np.nan)
            df['bun_creatinine_ratio'] = df['bun_creatinine_ratio'].fillna(0)

        # Compute delta features (change from previous timestep)
        delta_features = ['hr', 'sbp', 'map_bp', 'rr', 'temp', 'spo2', 'lactate', 'creatinine']
        for feat in delta_features:
            if feat in df.columns:
                df[f'delta_{feat}'] = df[feat].diff().fillna(0)

        # Compute rolling features (simplified - use window size or available data)
        rolling_base = ['hr', 'sbp', 'map_bp', 'rr', 'spo2']
        for feat in rolling_base:
            if feat in df.columns:
                # 3-hour rolling (3 rows)
                df[f'{feat}_rolling_mean_3h'] = df[feat].rolling(window=3, min_periods=1).mean()
                df[f'{feat}_rolling_std_3h'] = df[feat].rolling(window=3, min_periods=1).std().fillna(0)
                # 6-hour rolling (6 rows)
                df[f'{feat}_rolling_mean_6h'] = df[feat].rolling(window=6, min_periods=1).mean()
                df[f'{feat}_rolling_std_6h'] = df[feat].rolling(window=6, min_periods=1).std().fillna(0)
                # 12-hour rolling (12 rows)
                df[f'{feat}_rolling_min_12h'] = df[feat].rolling(window=12, min_periods=1).min()
                df[f'{feat}_rolling_max_12h'] = df[feat].rolling(window=12, min_periods=1).max()

        # Compute linear trends
        for feat in ['hr', 'sbp', 'map_bp']:
            if feat in df.columns:
                df[f'linear_trend_{feat}_6h'] = df[feat].rolling(window=6, min_periods=2).apply(
                    lambda x: np.polyfit(range(len(x)), x, 1)[0] if len(x) >= 2 else 0,
                    raw=False
                ).fillna(0)

        # Add time features
        df['hours_since_admission'] = np.arange(len(df))
        df['sin_time'] = np.sin(2 * np.pi * df['hours_since_admission'] / 24)
        df['cos_time'] = np.cos(2 * np.pi * df['hours_since_admission'] / 24)
        df['is_night'] = ((df['hours_since_admission'] % 24) >= 20) | ((df['hours_since_admission'] % 24) < 6)
        df['is_night'] = df['is_night'].astype(int)

        # Compute qSOFA score
        df['qsofa'] = 0
        if 'rr' in df.columns:
            df['qsofa'] += (df['rr'] >= 22).astype(int)
        if 'sbp' in df.columns:
            df['qsofa'] += (df['sbp'] <= 100).astype(int)
        # GCS would be third component, but not in our feature set

        # Ensure all required features exist
        for feat in self.feature_names:
            if feat not in df.columns:
                df[feat] = 0
                validation_info['warnings'].append(
                    f"Feature '{feat}' not computed, filled with zeros"
                )

        # Select features in correct order
        feature_array = df[self.feature_names].values

        return feature_array

    def _apply_scaling(self, feature_array: np.ndarray) -> np.ndarray:
        """Apply StandardScaler transformation."""
        # Reshape to 2D for scaler
        original_shape = feature_array.shape
        feature_array_2d = feature_array.reshape(-1, self.n_features)

        # Apply scaling
        scaled = self.scaler.transform(feature_array_2d)

        # Reshape back
        scaled = scaled.reshape(original_shape)

        return scaled


if __name__ == '__main__':
    # Test data processor
    from model_loader import ModelLoader

    print("Testing DataProcessor...")

    # Load models to get scaler and feature names
    loader = ModelLoader()
    loaded = loader.load_all()

    processor = DataProcessor(
        scaler=loaded['scaler'],
        feature_names=loaded['feature_names']
    )

    # Test case 1: Full 24 rows
    print("\nTest 1: Full 24-hour sequence")
    measurements_24 = [
        {
            'hr': 80, 'sbp': 120, 'dbp': 80, 'map_bp': 93,
            'rr': 16, 'temp': 37.0, 'spo2': 98, 'fio2': 0.21,
            'lactate': 1.5, 'creatinine': 1.0, 'bun': 20, 'ph': 7.4
        }
        for _ in range(24)
    ]

    array_24, info_24 = processor.validate_and_process(measurements_24)
    print(f"Output shape: {array_24.shape}")
    print(f"Warnings: {len(info_24['warnings'])}")
    print(f"Applied rules: {info_24['applied_rules']}")

    # Test case 2: Short sequence (requires padding)
    print("\nTest 2: Short sequence (6 hours, requires zero-padding)")
    measurements_6 = measurements_24[:6]
    array_6, info_6 = processor.validate_and_process(measurements_6)
    print(f"Output shape: {array_6.shape}")
    print(f"Applied rules: {info_6['applied_rules']}")

    # Test case 3: Out of range value
    print("\nTest 3: Out of range value (should fail)")
    try:
        bad_measurements = [measurements_24[0].copy()]
        bad_measurements[0]['hr'] = 500  # Invalid heart rate
        processor.validate_and_process(bad_measurements)
        print("ERROR: Should have raised ValueError")
    except ValueError as e:
        print(f"Correctly rejected: {str(e)[:100]}...")

    # Test case 4: Missing required feature
    print("\nTest 4: Missing required feature (should fail)")
    try:
        incomplete = [{'hr': 80, 'sbp': 120}]  # Missing required features
        processor.validate_and_process(incomplete)
        print("ERROR: Should have raised ValueError")
    except ValueError as e:
        print(f"Correctly rejected: {str(e)[:100]}...")

    print("\nDataProcessor tests completed!")
