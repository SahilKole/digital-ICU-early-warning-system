import argparse
import logging
import sys
import pandas as pd
from pathlib import Path
from tqdm import tqdm
from utils.db_connection import DatabaseConnection
from utils.outcome_calculators import get_all_outcomes

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def main():
    parser = argparse.ArgumentParser(description="Extract outcomes for the cohort")
    parser.add_argument('--config', type=str, default='database.ini')
    parser.add_argument('--data-dir', type=str, default='data/raw')
    parser.add_argument('--output-dir', type=str, default='data/raw')
    parser.add_argument('--batch-size', type=int, default=1000)
    parser.add_argument('--sample', type=int, default=None, help="Process only a sample of stays")
    args = parser.parse_args()

    db = DatabaseConnection(config_path=args.config)
    csv_path = Path(args.data_dir) / 'eligible_icustays.csv'
    
    if csv_path.exists():
        df = pd.read_csv(csv_path)
    else:
        try:
            df = pd.read_sql_query("SELECT subject_id, hadm_id, stay_id FROM processed_data.eligible_cohort", db.get_engine())
        except Exception as e:
            logger.error(f"Failed to load eligible cohort: {e}")
            sys.exit(1)

    if args.sample:
        df = df.sample(min(args.sample, len(df)), random_state=42)

    logger.info(f"Processing outcomes for {len(df)} stays...")
    
    results = []
    conn = db.get_connection()

    for idx, row in tqdm(df.iterrows(), total=len(df), desc="Extracting outcomes"):
        hadm_id = int(row['hadm_id'])
        stay_id = int(row['stay_id'])
        
        try:
            outcomes = get_all_outcomes(conn, hadm_id, stay_id)
            outcomes['stay_id'] = stay_id
            outcomes['hadm_id'] = hadm_id
            results.append(outcomes)
        except Exception as e:
            logger.error(f"Error processing stay {stay_id}: {e}")

    if results:
        out_df = pd.DataFrame(results)
        # Reorder columns to ensure IDs are first
        cols = ['stay_id', 'hadm_id'] + [c for c in out_df.columns if c not in ['stay_id', 'hadm_id']]
        out_df = out_df[cols]
        
        Path(args.output_dir).mkdir(parents=True, exist_ok=True)
        out_path = Path(args.output_dir) / 'outcome_labels.csv'
        out_df.to_csv(out_path, index=False)
        logger.info(f"Saved {len(out_df)} outcome records to {out_path}")
        
        logger.info("Outcome Distributions:")
        for col in ['sepsis', 'respiratory_failure', 'aki', 'cardiac', 'mortality']:
            if col in out_df.columns:
                pos = out_df[col].sum()
                logger.info(f"  {col}: {pos} positive ({pos/len(out_df)*100:.1f}%)")
    else:
        logger.warning("No outcomes extracted.")

if __name__ == "__main__":
    main()
