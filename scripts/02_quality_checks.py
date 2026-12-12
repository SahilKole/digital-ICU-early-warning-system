import argparse
import logging
import sys
import pandas as pd
from pathlib import Path
from utils.db_connection import DatabaseConnection

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

# Colors for terminal output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
RESET = '\033[0m'

def log_result(msg: str, status: str):
    if status == 'PASS':
        logger.info(f"{GREEN}[PASS]{RESET} {msg}")
    elif status == 'FAIL':
        logger.info(f"{RED}[FAIL]{RESET} {msg}")
    else:
        logger.info(f"{YELLOW}[WARNING]{RESET} {msg}")

def main():
    parser = argparse.ArgumentParser(description="Quality validation for cohort data")
    parser.add_argument('--config', type=str, default='database.ini')
    parser.add_argument('--data-dir', type=str, default='data/raw')
    parser.add_argument('--output-dir', type=str, default='reports')
    parser.add_argument('--from-db', action='store_true', help="Check from database directly")
    parser.add_argument('--from-csv', action='store_true', help="Check from CSV files directly")
    args = parser.parse_args()

    Path(args.output_dir).mkdir(parents=True, exist_ok=True)
    report_file = Path(args.output_dir) / 'quality_check_report.txt'
    md_file = Path(args.output_dir) / 'data_summary_statistics.md'

    df = pd.DataFrame()

    if args.from_csv:
        csv_path = Path(args.data_dir) / 'eligible_icustays.csv'
        if csv_path.exists():
            df = pd.read_csv(csv_path)
        else:
            logger.error(f"CSV not found: {csv_path}")
            sys.exit(1)
    else:
        # Default to db if not specified CSV
        db = DatabaseConnection(config_path=args.config)
        try:
            engine = db.get_engine()
            df = pd.read_sql_query("SELECT * FROM processed_data.eligible_cohort", engine)
        except Exception as e:
            logger.error(f"Could not read from database: {e}")
            sys.exit(1)
            
    if df.empty:
        logger.error("No data found for quality checks.")
        sys.exit(1)

    errors_found = False

    # 1. Duplicates
    if df.duplicated(subset=['subject_id', 'hadm_id', 'stay_id']).any():
        log_result("Duplicates found in subject/hadm/stay IDs", 'FAIL')
        errors_found = True
    else:
        log_result("No duplicate stays found", 'PASS')

    # 2. Null counts
    nulls = df.isnull().sum()
    if nulls.any():
        log_result(f"Missing values found in columns: {nulls[nulls > 0].to_dict()}", 'WARNING')
    else:
        log_result("No missing values found", 'PASS')

    # 3. Value ranges
    if 'age' in df.columns:
        if df['age'].between(18, 100).all():
            log_result("Age values are within 18-100", 'PASS')
        else:
            log_result("Age values outside 18-100 found", 'FAIL')
            errors_found = True

    if 'los' in df.columns:
        if df['los'].between(0.5, 365).all(): # 12h = 0.5 days
            log_result("LOS values are within 12h-365d", 'PASS')
        else:
            log_result("LOS values outside 12h-365d found", 'FAIL')
            errors_found = True

    if 'gender' in df.columns:
        if set(df['gender'].unique()).issubset({'M', 'F'}):
            log_result("Gender values are M/F", 'PASS')
        else:
            log_result("Invalid gender values found", 'FAIL')
            errors_found = True

    # Demographics balance
    if 'gender' in df.columns:
        m_pct = (df['gender'] == 'M').mean()
        log_result(f"Gender split: {m_pct*100:.1f}% M, {(1-m_pct)*100:.1f}% F", 'PASS')
    
    # Save markdown report
    with open(md_file, 'w') as f:
        f.write("# Data Summary Statistics\n")
        f.write("## Cohort Demographics\n")
        f.write(f"- Total Stays: {len(df)}\n")
        if 'age' in df.columns:
            f.write(f"- Age: Mean {df['age'].mean():.1f}, Median {df['age'].median():.1f}\n")
    
    with open(report_file, 'w') as f:
        f.write("Quality Check Complete. Errors found: " + str(errors_found) + "\n")

    sys.exit(1 if errors_found else 0)

if __name__ == "__main__":
    main()
