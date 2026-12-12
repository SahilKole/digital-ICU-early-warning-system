import pandas as pd
import numpy as np
import argparse
import logging
from pathlib import Path
from tqdm import tqdm

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

VITAL_IDS = {
    220045: 'hr', 220050: 'sbp', 220051: 'dbp', 220210: 'rr',
    223761: 'temp', 220277: 'spo2', 223835: 'fio2', 220228: 'ph', 220052: 'map_bp'
}

LAB_IDS = {
    50813: 'lactate', 50912: 'creatinine', 51006: 'bun', 51301: 'wbc',
    50811: 'hemoglobin', 51265: 'platelets', 50885: 'bilirubin',
    50861: 'alt', 50878: 'ast', 50824: 'sodium', 50822: 'potassium', 51007: 'procalcitonin'
}

VALID_RANGES = {
    'hr': (20, 250), 'sbp': (40, 300), 'dbp': (20, 200), 'rr': (4, 60),
    'temp': (30, 45), 'spo2': (50, 100), 'fio2': (21, 100), 'ph': (6.5, 8.0), 'map_bp': (30, 250),
    'lactate': (0, 30), 'creatinine': (0, 25), 'bun': (0, 200), 'wbc': (0, 100),
    'hemoglobin': (0, 25), 'platelets': (0, 1500), 'bilirubin': (0, 50),
    'alt': (0, 10000), 'ast': (0, 10000), 'sodium': (100, 180), 'potassium': (1, 10),
    'procalcitonin': (0, 200)
}

def load_data(input_dir: Path):
    logging.info(f"Loading data from {input_dir}...")
    stays = pd.read_csv(input_dir / 'sample_1000_stays.csv')
    vitals = pd.read_csv(input_dir / 'sample_vitals_chartevents.csv')
    labs = pd.read_csv(input_dir / 'sample_lab_values.csv')
    labels = pd.read_csv(input_dir / 'sample_outcome_labels.csv')
    
    for df in [stays, vitals, labs]:
        if 'charttime' in df.columns:
            df['charttime'] = pd.to_datetime(df['charttime'])
        if 'intime' in df.columns:
            df['intime'] = pd.to_datetime(df['intime'])
            df['outtime'] = pd.to_datetime(df['outtime'])
            
    return stays, vitals, labs, labels

def process_timeseries(df, id_map, intime_map, val_col='valuenum'):
    df = df[df['itemid'].isin(id_map.keys())].copy()
    df['feature'] = df['itemid'].map(id_map)
    df['intime'] = df['stay_id'].map(intime_map)
    df = df.dropna(subset=['intime'])
    
    df['hour_bucket'] = ((df['charttime'] - df['intime']).dt.total_seconds() / 3600).astype(int)
    df = df[df['hour_bucket'] >= 0]
    
    pivoted = df.pivot_table(index=['stay_id', 'hour_bucket'], columns='feature', values=val_col, aggfunc='mean').reset_index()
    return pivoted

def clip_outliers(df):
    clipped_counts = {}
    for col, (min_val, max_val) in VALID_RANGES.items():
        if col in df.columns:
            out_of_bounds = ((df[col] < min_val) | (df[col] > max_val)).sum()
            if out_of_bounds > 0:
                clipped_counts[col] = out_of_bounds
                df[col] = df[col].clip(lower=min_val, upper=max_val)
    logging.info(f"Clipped outliers: {clipped_counts}")
    return df

def fill_missing(df, group_col='stay_id'):
    logging.info("Filling missing values...")
    feature_cols = [c for c in df.columns if c not in [group_col, 'hour_bucket']]
    missing_before = df[feature_cols].isna().sum().to_dict()
    
    # Forward fill within each stay, then backward fill, then median
    df = df.sort_values([group_col, 'hour_bucket'])
    df[feature_cols] = df.groupby(group_col)[feature_cols].transform(lambda x: x.ffill())
    df[feature_cols] = df.groupby(group_col)[feature_cols].transform(lambda x: x.bfill())
    
    # Fill remaining NaNs with population median
    medians = df[feature_cols].median()
    df[feature_cols] = df[feature_cols].fillna(medians)
        
    missing_after = df[feature_cols].isna().sum().to_dict()
    logging.info(f"Missing before: { {k:v for k,v in missing_before.items() if v > 0} }")
    logging.info(f"Missing after:  { {k:v for k,v in missing_after.items() if v > 0} }")
    return df

def main(args):
    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    stays, vitals, labs, _ = load_data(input_dir)
    intime_map = stays.set_index('stay_id')['intime'].to_dict()
    
    # Labs may not have stay_id - map via hadm_id
    if 'stay_id' not in labs.columns and 'hadm_id' in labs.columns:
        hadm_to_stay = stays.set_index('hadm_id')['stay_id'].to_dict()
        labs['stay_id'] = labs['hadm_id'].map(hadm_to_stay)
        labs = labs.dropna(subset=['stay_id'])
        labs['stay_id'] = labs['stay_id'].astype(int)
        logging.info(f"Mapped {len(labs)} lab records to stay_id via hadm_id")
    
    logging.info("Pivoting vitals...")
    vitals_wide = process_timeseries(vitals, VITAL_IDS, intime_map)
    
    logging.info("Pivoting labs...")
    labs_wide = process_timeseries(labs, LAB_IDS, intime_map)
    
    logging.info("Clipping outliers in vitals...")
    vitals_wide = clip_outliers(vitals_wide)
    
    logging.info("Clipping outliers in labs...")
    labs_wide = clip_outliers(labs_wide)
    
    vitals_wide = fill_missing(vitals_wide)
    labs_wide = fill_missing(labs_wide)
    
    # Save
    logging.info(f"Saving processed files to {output_dir}")
    vitals_wide.to_csv(output_dir / 'vitals_hourly.csv', index=False)
    labs_wide.to_csv(output_dir / 'labs_hourly.csv', index=False)
    stays.to_csv(output_dir / 'stays_clean.csv', index=False)
    logging.info("Preprocessing complete.")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Preprocess ICU time-series data.')
    parser.add_argument('--input-dir', type=str, default='data/sample', help='Input directory containing raw CSVs')
    parser.add_argument('--output-dir', type=str, default='data/processed', help='Output directory for processed CSVs')
    args = parser.parse_args()
    main(args)
