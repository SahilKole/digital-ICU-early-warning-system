import argparse
import logging
import sys
import pandas as pd
from pathlib import Path
from utils.db_connection import DatabaseConnection
from utils.data_loader import BulkLoader

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def main():
    parser = argparse.ArgumentParser(description="Cohort extraction script")
    parser.add_argument('--config', type=str, default='database.ini')
    parser.add_argument('--data-dir', type=str, default='data/mimic-iv-2.2')
    parser.add_argument('--output-dir', type=str, default='data/raw')
    parser.add_argument('--skip-load', action='store_true', help="Skip loading raw CSV data")
    parser.add_argument('--sample-only', action='store_true', help="Extract a small sample only")
    args = parser.parse_args()

    db = DatabaseConnection(config_path=args.config)

    if not args.skip_load:
        logger.info("Loading MIMIC-IV CSVs into PostgreSQL...")
        loader = BulkLoader(db)
        loader.load_all_mimic_tables(args.data_dir)
    else:
        logger.info("Skipping data load step.")

    logger.info("Executing cohort extraction SQL...")
    sql_script = Path("sql/03_cohort_extraction.sql")
    if sql_script.exists():
        db.execute_sql_file(str(sql_script))
    else:
        logger.warning(f"SQL file {sql_script} not found, skipping SQL execution.")

    logger.info("Exporting results to CSV...")
    Path(args.output_dir).mkdir(parents=True, exist_ok=True)
    out_file = Path(args.output_dir) / 'eligible_icustays.csv'
    
    try:
        engine = db.get_engine()
        query = "SELECT * FROM processed_data.eligible_cohort"
        if args.sample_only:
            query += " LIMIT 100"
            
        df = pd.read_sql_query(query, engine)
        df.to_csv(out_file, index=False)
        logger.info(f"Exported {len(df)} rows to {out_file}")

        # Summary statistics
        logger.info("=== Cohort Summary ===")
        logger.info(f"Total stays extracted: {len(df)}")
        if not df.empty and 'age' in df.columns:
            logger.info(f"Age distribution - Mean: {df['age'].mean():.1f}, Median: {df['age'].median():.1f}, Std: {df['age'].std():.1f}")
        if not df.empty and 'gender' in df.columns:
            logger.info("Gender distribution:")
            for k, v in df['gender'].value_counts(normalize=True).items():
                logger.info(f"  {k}: {v*100:.1f}%")
        if not df.empty and 'los' in df.columns:
            logger.info(f"LOS distribution (days) - Mean: {df['los'].mean():.1f}, Median: {df['los'].median():.1f}")
        if not df.empty and 'first_careunit' in df.columns:
            logger.info("ICU type distribution:")
            for k, v in df['first_careunit'].value_counts(normalize=True).items():
                logger.info(f"  {k}: {v*100:.1f}%")
                
    except Exception as e:
        logger.error(f"Error during extraction/export: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        logger.info("Extraction interrupted by user.")
        sys.exit(0)

if __name__ == "__main__":
    main()
