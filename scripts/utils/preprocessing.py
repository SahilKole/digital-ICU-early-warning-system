import logging
import pandas as pd
import numpy as np
from typing import Tuple, List, Dict, Optional
from sklearn.model_selection import train_test_split

logger = logging.getLogger(__name__)

PHYSIOLOGICAL_RANGES = {
    'hr': (20, 250),
    'sbp': (40, 300),
    'dbp': (20, 200),
    'rr': (4, 60),
    'temp': (30, 45),
    'spo2': (50, 100),
    'fio2': (21, 100),
    'ph': (6.5, 8.0),
    'map_bp': (30, 250),
    'lactate': (0, 30),
    'creatinine': (0, 25),
    'bun': (0, 200),
    'wbc': (0, 100),
    'hemoglobin': (0, 25),
    'platelets': (0, 1500),
    'bilirubin': (0, 50),
    'alt': (0, 10000),
    'ast': (0, 10000),
    'sodium': (100, 180),
    'potassium': (1, 10),
    'procalcitonin': (0, 200)
}

ITEMID_TO_FEATURE = {
    220045: 'hr', 220050: 'sbp', 220051: 'dbp', 220210: 'rr',
    223761: 'temp', 220277: 'spo2', 223835: 'fio2', 220228: 'ph', 220052: 'map_bp',
    50813: 'lactate', 50912: 'creatinine', 51006: 'bun', 51301: 'wbc',
    50811: 'hemoglobin', 51265: 'platelets', 50885: 'bilirubin',
    50861: 'alt', 50878: 'ast', 50824: 'sodium', 50822: 'potassium', 51007: 'procalcitonin'
}

def pivot_long_to_wide(df: pd.DataFrame, itemid_mapping: dict, time_col: str = 'charttime', 
                       value_col: str = 'valuenum', group_col: str = 'stay_id',
                       freq: str = '1h') -> pd.DataFrame:
    """
    Convert long-format (one row per measurement) to wide-format (one column per feature).
    Groups measurements into hourly buckets using floor division.
    Returns DataFrame with columns: [group_col, hour_bucket, feature1, feature2, ...]
    For multiple measurements in same hour bucket, take the mean.
    """
    df = df.copy()
    if 'itemid' in df.columns:
        df['feature'] = df['itemid'].map(itemid_mapping)
    df = df.dropna(subset=['feature', value_col, time_col])
    
    df[time_col] = pd.to_datetime(df[time_col])
    df['hour_bucket'] = df[time_col].dt.floor(freq)
    
    wide_df = df.pivot_table(index=[group_col, 'hour_bucket'],
                             columns='feature',
                             values=value_col,
                             aggfunc='mean').reset_index()
    return wide_df

def clip_outliers(df: pd.DataFrame, ranges: dict = None) -> Tuple[pd.DataFrame, dict]:
    """
    Clip values outside physiological ranges. Returns (clipped_df, stats_dict).
    stats_dict maps feature_name -> {n_clipped: int, pct_clipped: float}
    """
    if ranges is None:
        ranges = PHYSIOLOGICAL_RANGES
    
    df_clipped = df.copy()
    stats_dict = {}
    
    for feature, (min_val, max_val) in ranges.items():
        if feature in df_clipped.columns:
            series = df_clipped[feature]
            mask_outlier = (series < min_val) | (series > max_val)
            n_clipped = mask_outlier.sum()
            pct_clipped = n_clipped / len(series.dropna()) if len(series.dropna()) > 0 else 0.0
            
            df_clipped[feature] = series.clip(lower=min_val, upper=max_val)
            stats_dict[feature] = {'n_clipped': int(n_clipped), 'pct_clipped': float(pct_clipped)}
            
    return df_clipped, stats_dict

def impute_missing(df: pd.DataFrame, group_col: str = 'stay_id', 
                   method: str = 'ffill_bfill_median') -> Tuple[pd.DataFrame, dict]:
    """
    Impute missing values within each group (ICU stay).
    Strategy: forward-fill -> backward-fill -> population median.
    Returns (imputed_df, stats_dict with before/after missing counts per feature)
    """
    df_imputed = df.copy()
    
    features = [col for col in df.columns if col not in [group_col, 'hour_bucket', 'intime', 'outtime']]
    
    stats_dict = {}
    for f in features:
        stats_dict[f] = {'missing_before': df[f].isna().sum()}
    
    if method == 'ffill_bfill_median':
        # Groupby ffill and bfill
        df_imputed[features] = df_imputed.groupby(group_col)[features].ffill()
        df_imputed[features] = df_imputed.groupby(group_col)[features].bfill()
        
        # Population median fallback
        medians = df_imputed[features].median()
        df_imputed[features] = df_imputed[features].fillna(medians)
        
    for f in features:
        stats_dict[f]['missing_after'] = df_imputed[f].isna().sum()
        
    return df_imputed, stats_dict

def compute_rolling_features(df: pd.DataFrame, feature_cols: list, 
                             windows: list = [3, 6, 12], group_col: str = 'stay_id') -> pd.DataFrame:
    """
    Compute rolling mean, std, min, max for specified features over given windows.
    Returns df with new columns like hr_rolling_mean_3h, hr_rolling_std_3h, etc.
    """
    df_feat = df.copy()
    df_grouped = df_feat.groupby(group_col)
    
    for window in windows:
        for feat in feature_cols:
            if feat in df.columns:
                rolling_obj = df_grouped[feat].rolling(window, min_periods=1)
                
                df_feat[f'{feat}_rolling_mean_{window}h'] = rolling_obj.mean().reset_index(level=0, drop=True)
                df_feat[f'{feat}_rolling_std_{window}h'] = rolling_obj.std().reset_index(level=0, drop=True)
                df_feat[f'{feat}_rolling_min_{window}h'] = rolling_obj.min().reset_index(level=0, drop=True)
                df_feat[f'{feat}_rolling_max_{window}h'] = rolling_obj.max().reset_index(level=0, drop=True)
                
    return df_feat

def compute_delta_features(df: pd.DataFrame, feature_cols: list, 
                            group_col: str = 'stay_id') -> pd.DataFrame:
    """
    Compute hour-over-hour changes (deltas) for specified features.
    Returns df with new columns like delta_hr, delta_sbp, etc.
    """
    df_feat = df.copy()
    for feat in feature_cols:
        if feat in df_feat.columns:
            df_feat[f'delta_{feat}'] = df_feat.groupby(group_col)[feat].diff()
            df_feat[f'delta_{feat}'] = df_feat[f'delta_{feat}'].fillna(0)
    return df_feat

def compute_trend_features(df: pd.DataFrame, feature_cols: list, 
                            window: int = 6, group_col: str = 'stay_id') -> pd.DataFrame:
    """
    Compute linear trend (slope) over a rolling window using numpy polyfit.
    Returns df with new columns like trend_hr_6h, trend_sbp_6h, etc.
    """
    df_feat = df.copy()
    
    def calculate_slope(y):
        if len(y) < 2:
            return 0.0
        # Time steps assumed to be equally spaced (1 hour)
        x = np.arange(len(y))
        # Mask out NaNs
        mask = ~np.isnan(y)
        if mask.sum() < 2:
            return 0.0
        slope, _ = np.polyfit(x[mask], y[mask], 1)
        return slope

    for feat in feature_cols:
        if feat in df_feat.columns:
            col_name = f'trend_{feat}_{window}h'
            df_feat[col_name] = df_feat.groupby(group_col)[feat].rolling(window, min_periods=2).apply(calculate_slope, raw=True).reset_index(level=0, drop=True)
            df_feat[col_name] = df_feat[col_name].fillna(0)
    return df_feat

def add_time_features(df: pd.DataFrame, intime_col: str = 'intime', time_col: str = 'hour_bucket') -> pd.DataFrame:
    """
    Add temporal features: hours_since_admission, time_of_day_sin, time_of_day_cos, is_night
    """
    df_feat = df.copy()
    if intime_col in df_feat.columns and time_col in df_feat.columns:
        df_feat['hours_since_admission'] = (df_feat[time_col] - pd.to_datetime(df_feat[intime_col])).dt.total_seconds() / 3600.0
        
        hours = df_feat[time_col].dt.hour
        df_feat['time_of_day_sin'] = np.sin(2 * np.pi * hours / 24)
        df_feat['time_of_day_cos'] = np.cos(2 * np.pi * hours / 24)
        df_feat['is_night'] = ((hours >= 22) | (hours < 6)).astype(int)
    return df_feat

def encode_demographics(stays_df: pd.DataFrame) -> pd.DataFrame:
    """
    One-hot encode gender and ICU type. Returns df with gender_M, icu_micu, icu_sicu, etc.
    """
    df = stays_df.copy()
    if 'gender' in df.columns:
        df = pd.get_dummies(df, columns=['gender'], prefix='gender')
    if 'first_careunit' in df.columns:
        df = pd.get_dummies(df, columns=['first_careunit'], prefix='icu')
    
    # Ensure boolean columns are integers
    for col in df.columns:
        if df[col].dtype == bool:
            df[col] = df[col].astype(int)
            
    return df

def create_sequences(features_df: pd.DataFrame, labels_df: pd.DataFrame,
                     window_size: int = 24, prediction_horizon: int = 6,
                     group_col: str = 'stay_id') -> Tuple[np.ndarray, np.ndarray, List]:
    """
    Create sliding window sequences for time-series models.
    Returns (X: ndarray of shape (n_windows, window_size, n_features),
             y: ndarray of shape (n_windows, n_outcomes),
             stay_ids: list of stay_id for each window)
    """
    X, y, stay_ids = [], [], []
    
    feature_cols = [c for c in features_df.columns if c not in [group_col, 'hour_bucket', 'intime', 'outtime', 'subject_id', 'hadm_id']]
    label_cols = [c for c in labels_df.columns if c not in [group_col, 'hadm_id'] and not c.endswith('_onset_time')]
    
    label_dict = labels_df.set_index(group_col)[label_cols].to_dict('index')
    
    for stay_id, group in features_df.groupby(group_col):
        group = group.sort_values('hour_bucket').reset_index(drop=True)
        vals = group[feature_cols].values
        
        if stay_id not in label_dict:
            continue
            
        stay_labels = np.array([label_dict[stay_id][c] for c in label_cols])
        
        if len(vals) <= window_size:
            # Pad with zeros at the beginning
            pad_len = window_size - len(vals)
            padded_vals = np.pad(vals, ((pad_len, 0), (0, 0)), mode='constant')
            X.append(padded_vals)
            y.append(stay_labels)
            stay_ids.append(stay_id)
        else:
            for i in range(len(vals) - window_size + 1):
                X.append(vals[i:i+window_size])
                y.append(stay_labels) # Assuming stay-level labels for now
                stay_ids.append(stay_id)
                
    return np.array(X), np.array(y), stay_ids

def patient_stratified_split(stay_ids: np.ndarray, labels: np.ndarray,
                              train_ratio: float = 0.7, val_ratio: float = 0.15,
                              random_state: int = 42) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Split data by patient to prevent leakage. Stratify by mortality.
    Returns (train_idx, val_idx, test_idx) arrays of indices.
    """
    # Assuming labels is 2D and mortality is a specific column or it's a binary array
    # If 2D, we just take the max across time/windows for each stay to get stay-level label
    # For simplification, we group by stay_id
    
    df = pd.DataFrame({'stay_id': stay_ids})
    # Attach first label as stratification target (e.g. mortality)
    df['stratify_target'] = labels[:, 0] if labels.ndim > 1 else labels

    unique_stays = df.drop_duplicates(subset=['stay_id'])

    # Check if stratification is possible (each class needs at least 2 members)
    # Fix: Fall back to non-stratified split when classes are too small
    stratify_col = unique_stays['stratify_target']
    min_class_size = stratify_col.value_counts().min()
    use_stratify = min_class_size >= 2

    if not use_stratify:
        logger.warning(f"Stratification not possible: smallest class has {min_class_size} member(s). Using non-stratified split.")

    stay_train, stay_temp = train_test_split(unique_stays['stay_id'],
                                             test_size=(1 - train_ratio),
                                             stratify=stratify_col if use_stratify else None,
                                             random_state=random_state)

    test_ratio_adjusted = (1 - train_ratio - val_ratio) / (1 - train_ratio)

    # For second split, check stratification again on the temp subset
    temp_stratify = unique_stays[unique_stays['stay_id'].isin(stay_temp)]['stratify_target']
    temp_min_class = temp_stratify.value_counts().min()
    use_stratify_temp = temp_min_class >= 2

    if not use_stratify_temp:
        logger.warning(f"Stratification not possible for val/test split: smallest class has {temp_min_class} member(s).")

    stay_val, stay_test = train_test_split(stay_temp,
                                           test_size=test_ratio_adjusted,
                                           stratify=temp_stratify if use_stratify_temp else None,
                                           random_state=random_state)
    
    train_idx = df.index[df['stay_id'].isin(stay_train)].values
    val_idx = df.index[df['stay_id'].isin(stay_val)].values
    test_idx = df.index[df['stay_id'].isin(stay_test)].values
    
    return train_idx, val_idx, test_idx
