import pandas as pd
import numpy as np
import argparse
import logging
import json
import pickle
from pathlib import Path
from tqdm import tqdm
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def create_windows_for_stay(stay_df, window_size, pred_horizon, outcomes_dict):
    X_stay, y_stay = [], []
    stay_df = stay_df.sort_values('hour_bucket')
    
    # We want features, excluding stay_id and hour_bucket
    feature_cols = [c for c in stay_df.columns if c not in ['stay_id', 'hour_bucket']]
    feats = stay_df[feature_cols].values
    
    for i in range(len(feats)):
        end_idx = i + 1
        start_idx = max(0, end_idx - window_size)
        
        window = feats[start_idx:end_idx]
        if len(window) < window_size:
            pad_len = window_size - len(window)
            window = np.pad(window, ((pad_len, 0), (0, 0)), mode='constant', constant_values=0)
            
        # Target logic: check if any outcome occurred in the NEXT P hours
        curr_hour = stay_df.iloc[i]['hour_bucket']
        targets = []
        for outcome in ['sepsis', 'respiratory_failure', 'aki', 'cardiac', 'mortality']:
            # Assuming outcome_time is provided in hours since admission for the stay in outcomes_dict
            has_outcome = 0
            if outcome in outcomes_dict and pd.notnull(outcomes_dict[outcome]):
                out_time = outcomes_dict[f'{outcome}_onset_time'] if f'{outcome}_onset_time' in outcomes_dict else outcomes_dict.get('death_time')
                if pd.notnull(out_time) and curr_hour < out_time <= (curr_hour + pred_horizon):
                    has_outcome = 1
            targets.append(has_outcome)
            
        X_stay.append(window)
        y_stay.append(targets)
        
    return np.array(X_stay), np.array(y_stay), feature_cols

def main(args):
    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    logging.info("Loading features and labels...")
    features_df = pd.read_csv(input_dir / 'features_engineered.csv')
    labels_df = pd.read_csv('data/sample/sample_outcome_labels.csv')
    stays_df = pd.read_csv(input_dir / 'stays_clean.csv')
    
    # Convert onset timestamps to hours-since-admission
    stays_df['intime'] = pd.to_datetime(stays_df['intime'])
    intime_map = stays_df.set_index('stay_id')['intime'].to_dict()
    
    onset_cols = ['sepsis_onset_time', 'resp_failure_onset_time', 'aki_onset_time', 
                  'cardiac_onset_time', 'death_time']
    for col in onset_cols:
        if col in labels_df.columns:
            labels_df[col] = pd.to_datetime(labels_df[col], errors='coerce')
            labels_df[col] = labels_df.apply(
                lambda row: (row[col] - intime_map.get(row['stay_id'], row[col])).total_seconds() / 3600
                if pd.notnull(row[col]) and row['stay_id'] in intime_map else np.nan, axis=1
            )
    
    # Stratified Group Split by Patient
    pat_labels = labels_df.groupby('stay_id')['mortality'].max().reset_index()
    
    train_val_idx, test_idx = train_test_split(
        pat_labels['stay_id'], test_size=1-args.train_ratio-args.val_ratio, 
        stratify=pat_labels['mortality'], random_state=42
    )
    
    train_val_labels = pat_labels[pat_labels['stay_id'].isin(train_val_idx)]
    val_ratio_adj = args.val_ratio / (args.train_ratio + args.val_ratio)
    
    train_idx, val_idx = train_test_split(
        train_val_labels['stay_id'], test_size=val_ratio_adj,
        stratify=train_val_labels['mortality'], random_state=42
    )
    
    stay_groups = features_df.groupby('stay_id')
    labels_dict = labels_df.set_index('stay_id').to_dict('index')
    
    splits = {'train': train_idx, 'val': val_idx, 'test': test_idx}
    
    X_dict = {'train': [], 'val': [], 'test': []}
    y_dict = {'train': [], 'val': [], 'test': []}
    
    feature_names = None
    
    logging.info("Creating sequences...")
    for split_name, p_ids in splits.items():
        for pid in tqdm(p_ids, desc=f"{split_name} split"):
            if pid not in stay_groups.groups: continue
            stay_data = stay_groups.get_group(pid)
            outcomes = labels_dict.get(pid, {})
            
            X_stay, y_stay, feats = create_windows_for_stay(stay_data, args.window_size, args.prediction_horizon, outcomes)
            X_dict[split_name].append(X_stay)
            y_dict[split_name].append(y_stay)
            if feature_names is None:
                feature_names = feats

    for k in X_dict.keys():
        if len(X_dict[k]) > 0:
            X_dict[k] = np.concatenate(X_dict[k], axis=0)
            y_dict[k] = np.concatenate(y_dict[k], axis=0)
        else:
            X_dict[k] = np.array([])
            y_dict[k] = np.array([])

    # Normalization
    logging.info("Normalizing features...")
    scaler = StandardScaler()
    
    # Reshape train to 2D for scaler fit
    if len(X_dict['train']) > 0:
        n_samples, n_steps, n_feats = X_dict['train'].shape
        X_train_2d = X_dict['train'].reshape(-1, n_feats)
        scaler.fit(X_train_2d)
        
        for k in ['train', 'val', 'test']:
            if len(X_dict[k]) > 0:
                shape = X_dict[k].shape
                X_dict[k] = scaler.transform(X_dict[k].reshape(-1, n_feats)).reshape(shape)

    # Save
    logging.info("Saving artifacts...")
    for k in ['train', 'val', 'test']:
        if len(X_dict[k]) > 0:
            np.save(output_dir / f'X_{k}.npy', X_dict[k])
            np.save(output_dir / f'y_{k}.npy', y_dict[k])
            
    with open(output_dir / 'feature_names.json', 'w') as f:
        json.dump(feature_names, f)
        
    with open(output_dir / 'feature_scaler.pkl', 'wb') as f:
        pickle.dump(scaler, f)
        
    logging.info(f"Summary:")
    logging.info(f"X_train shape: {X_dict['train'].shape}")
    logging.info(f"Number of features: {len(feature_names)}")
    for k in ['train', 'val', 'test']:
        if len(y_dict[k]) > 0:
            logging.info(f"Outcome balance {k}: {y_dict[k].mean(axis=0)}")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Create sequences from engineered features.')
    parser.add_argument('--input-dir', type=str, default='data/processed')
    parser.add_argument('--output-dir', type=str, default='data/processed')
    parser.add_argument('--window-size', type=int, default=24)
    parser.add_argument('--prediction-horizon', type=int, default=6)
    parser.add_argument('--train-ratio', type=float, default=0.7)
    parser.add_argument('--val-ratio', type=float, default=0.15)
    args = parser.parse_args()
    main(args)
