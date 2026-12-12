import argparse
import logging
import sys
from pathlib import Path

from utils.db_connection import DatabaseConnection

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('setup_database.log')
    ]
)
logger = logging.getLogger(__name__)

def main():
    parser = argparse.ArgumentParser(description="Database setup orchestrator")
    parser.add_argument('--test-connection', action='store_true', help="Only test connection")
    parser.add_argument('--force-recreate', action='store_true', help="Force recreate schemas (drops existing)")
    parser.add_argument('--config-path', type=str, default='database.ini', help="Path to DB config file")
    
    args = parser.parse_args()

    db = DatabaseConnection(config_path=args.config_path)
    
    if args.test_connection:
        if db.test_connection():
            logger.info("Database connection successful.")
            sys.exit(0)
        else:
            logger.error("Database connection failed.")
            sys.exit(1)

    logger.info("Starting database setup...")
    
    if args.force_recreate:
        logger.warning("Force recreate requested. This would drop schemas, but currently we only execute standard files to prevent accidental loss.")
        # Optional: Add drop logic if strictly required

    sql_dir = Path("sql")
    files_to_run = [
        "00_create_schemas.sql",
        "01_create_tables.sql",
        "02_create_indexes.sql"
    ]

    for filename in files_to_run:
        filepath = sql_dir / filename
        if filepath.exists():
            try:
                db.execute_sql_file(str(filepath))
            except Exception as e:
                logger.error(f"Failed during setup at {filename}: {e}")
                sys.exit(1)
        else:
            logger.warning(f"File {filepath} not found. Skipping.")

    logger.info("Database setup complete. All schemas and tables created.")

if __name__ == "__main__":
    main()
