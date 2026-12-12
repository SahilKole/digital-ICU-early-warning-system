import pandas as pd
import numpy as np
import argparse
import logging
from pathlib import Path
from tqdm import tqdm

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def calculate_derived_features(df):
    logging.info("Calculating basic derived features...")
    if 'hr' in df.columns and 'sbp' in df.columns:
        df['shock_index'] = df['hr'] / df['sbp'].replace(0, np.nan)
    
    if 'map_bp' not in df.columns and 'sbp' in df.columns and 'dbp' in df.columns:
        df['map_bp'] = (df['sbp'] + 2 * df['dbp']) / 3
        
    if 'sbp' in df.columns and 'dbp' in df.columns:
        df['pulse_pressure'] = df['sbp'] - df['dbp']
        
    if 'rr' in df.columns and 'sbp' in df.columns:
        df['qsofa'] = (df['rr'] >= 22).astype(int) + (df['sbp'] <= 100).astype(int)
        
    if 'bun' in df.columns and 'creatinine' in df.columns:
        df['bun_creatinine_ratio'] = df['bun'] / df['creatinine'].replace(0, np.nan)
        
    return df

def calculate_delta_features(df, cols):
    logging.info("Calculating delta features...")
    df_sorted = df.sort_values(['stay_id', 'hour_bucket'])
    for col in cols:
        if col in df.columns:
            df_sorted[f'delta_{col}'] = df_sorted.groupby('stay_id')[col].diff()
    return df_sorted.fillna(0)

def calculate_rolling_stats(df, cols):
    logging.info("Calculating rolling stats...")
    df_sorted = df.sort_values(['stay_id', 'hour_bucket'])
    
    for col in tqdm(cols, desc="Rolling Stats"):
        if col not in df.columns: continue
        
        # 3h rolling
        r3 = df_sorted.groupby('stay_id')[col].rolling(3, min_periods=1)
        df_sorted[f'{col}_rolling_mean_3h'] = r3.mean().reset_index(level=0, drop=True)
        df_sorted[f'{col}_rolling_std_3h'] = r3.std().reset_index(level=0, drop=True).fillna(0)
        
        # 6h rolling
        r6 = df_sorted.groupby('stay_id')[col].rolling(6, min_periods=1)
        df_sorted[f'{col}_rolling_mean_6h'] = r6.mean().reset_index(level=0, drop=True)
        df_sorted[f'{col}_rolling_std_6h'] = r6.std().reset_index(level=0, drop=True).fillna(0)
        
        # 12h rolling min/max
        r12 = df_sorted.groupby('stay_id')[col].rolling(12, min_periods=1)
        df_sorted[f'{col}_rolling_min_12h'] = r12.min().reset_index(level=0, drop=True)
        df_sorted[f'{col}_rolling_max_12h'] = r12.max().reset_index(level=0, drop=True)
        
    return df_sorted

def calc_slope(s):
    if len(s) < 2: return 0.0
    x = np.arange(len(s))
    return np.polyfit(x, s, 1)[0]

def calculate_trend_features(df, cols):
    logging.info("Calculating 6h trend features...")
    df_sorted = df.sort_values(['stay_id', 'hour_bucket'])
    for col in tqdm(cols, desc="Trends"):
        if col in df.columns:
            df_sorted[f'linear_trend_{col}_6h'] = df_sorted.groupby('stay_id')[col].rolling(6, min_periods=2).apply(calc_slope, raw=True).reset_index(level=0, drop=True).fillna(0)
    return df_sorted

def merge_demographics(df, stays, labels):
    logging.info("Merging demographic and temporal features...")
    stays = stays.copy()
    if 'intime' in stays.columns:
        stays['intime'] = pd.to_datetime(stays['intime'])
    
    df = df.merge(stays[['stay_id', 'age', 'gender', 'first_careunit', 'intime']], on='stay_id', how='left')
    
    df['gender_M'] = (df['gender'] == 'M').astype(int)
    
    cu_dummies = pd.get_dummies(df['first_careunit'], prefix='icu')
    df = pd.concat([df, cu_dummies], axis=1)
    
    df['hours_since_admission'] = df['hour_bucket']
    if 'intime' in df.columns:
        df['current_time'] = df['intime'] + pd.to_timedelta(df['hour_bucket'], unit='h')
        df['time_of_day'] = df['current_time'].dt.hour
        df['sin_time'] = np.sin(2 * np.pi * df['time_of_day'] / 24)
        df['cos_time'] = np.cos(2 * np.pi * df['time_of_day'] / 24)
        df['is_night'] = ((df['time_of_day'] >= 22) | (df['time_of_day'] <= 6)).astype(int)
        df.drop(columns=['current_time', 'time_of_day', 'intime', 'gender', 'first_careunit'], inplace=True, errors='ignore')
    
    return df

def main(args):
    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    logging.info("Loading processed datasets...")
    vitals = pd.read_csv(input_dir / 'vitals_hourly.csv')
    labs = pd.read_csv(input_dir / 'labs_hourly.csv')
    stays = pd.read_csv(input_dir / 'stays_clean.csv')
    labels = pd.read_csv(Path('data/sample') / 'sample_outcome_labels.csv') # Assuming sample dir for labels if not in processed
    
    df = pd.merge(vitals, labs, on=['stay_id', 'hour_bucket'], how='outer').sort_values(['stay_id', 'hour_bucket'])
    df = df.groupby('stay_id').ffill().fillna(0)
    df['stay_id'] = pd.merge(vitals, labs, on=['stay_id', 'hour_bucket'], how='outer').sort_values(['stay_id', 'hour_bucket'])['stay_id'].values
    df['hour_bucket'] = pd.merge(vitals, labs, on=['stay_id', 'hour_bucket'], how='outer').sort_values(['stay_id', 'hour_bucket'])['hour_bucket'].values
    
    df = calculate_derived_features(df)
    
    delta_cols = ['hr', 'sbp', 'map_bp', 'rr', 'temp', 'spo2', 'lactate', 'creatinine']
    df = calculate_delta_features(df, delta_cols)
    
    rolling_cols = ['hr', 'sbp', 'map_bp', 'rr', 'spo2']
    df = calculate_rolling_stats(df, rolling_cols)
    
    trend_cols = ['hr', 'sbp', 'map_bp']
    df = calculate_trend_features(df, trend_cols)
    
    df = merge_demographics(df, stays, labels)
    
    out_path = output_dir / 'features_engineered.csv'
    logging.info(f"Saving engineered features to {out_path} with shape {df.shape}")
    df.to_csv(out_path, index=False)
    logging.info("Feature engineering complete.")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Engineer features from preprocessed ICU data.')
    parser.add_argument('--input-dir', type=str, default='data/processed', help='Input directory containing processed CSVs')
    parser.add_argument('--output-dir', type=str, default='data/processed', help='Output directory for engineered features')
    args = parser.parse_args()
    main(args)
