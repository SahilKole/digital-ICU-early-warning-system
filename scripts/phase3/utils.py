import numpy as np
import tensorflow as tf
import random
import yaml
import logging
from pathlib import Path
import json

def set_random_seeds(seed: int = 42) -> None:
    """Set random seeds for reproducibility in numpy, tensorflow, and random module."""
    np.random.seed(seed)
    tf.random.set_seed(seed)
    random.seed(seed)

def load_config(config_path: str) -> dict:
    """Load YAML configuration file and return as dictionary."""
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)

def load_phase2_data(config: dict) -> dict:
    """Load Phase 2 numpy arrays from paths specified in config."""
    base_dir = Path.cwd()
    data = {}
    data['X_train'] = np.load(base_dir / config['data']['train_X'])
    data['y_train'] = np.load(base_dir / config['data']['train_y'])
    data['X_val'] = np.load(base_dir / config['data']['val_X'])
    data['y_val'] = np.load(base_dir / config['data']['val_y'])
    data['X_test'] = np.load(base_dir / config['data']['test_X'])
    data['y_test'] = np.load(base_dir / config['data']['test_y'])
    
    # Try loading feature names if it exists
    feature_names_path = base_dir / config['data']['feature_names']
    if feature_names_path.exists():
        with open(feature_names_path, 'r') as f:
            data['feature_names'] = json.load(f)
    else:
        data['feature_names'] = [f'f_{i}' for i in range(config['data']['n_features'])]
        
    return data

def validate_data(data_dict: dict) -> None:
    """Check data shapes, NaNs, and Infs. Raise ValueError if issues are found."""
    for key, arr in data_dict.items():
        if isinstance(arr, np.ndarray):
            print(f"{key} shape: {arr.shape}")
            if np.isnan(arr).any():
                raise ValueError(f"Data {key} contains NaN values.")
            if np.isinf(arr).any():
                raise ValueError(f"Data {key} contains Inf values.")
    print("Data validation completed successfully.")

def create_output_dirs(config: dict) -> None:
    """Create all output directories specified in the config."""
    base_dir = Path.cwd()
    for dir_key in ['model_dir', 'report_dir', 'plot_dir', 'log_dir']:
        (base_dir / config['output'][dir_key]).mkdir(parents=True, exist_ok=True)

def setup_logging(log_dir: str) -> logging.Logger:
    """Setup console and file logging."""
    logger = logging.getLogger('phase3')
    logger.setLevel(logging.INFO)
    logger.propagate = False
    
    if logger.handlers:
        logger.handlers.clear()
        
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    
    log_file = Path(log_dir) / 'phase3_training.log'
    fh = logging.FileHandler(log_file)
    fh.setFormatter(formatter)
    logger.addHandler(fh)
    
    ch = logging.StreamHandler()
    ch.setFormatter(formatter)
    logger.addHandler(ch)
    
    return logger

def flatten_sequences(X: np.ndarray) -> np.ndarray:
    """Reshape (N, timesteps, features) to (N, timesteps * features)."""
    return X.reshape(X.shape[0], -1)
