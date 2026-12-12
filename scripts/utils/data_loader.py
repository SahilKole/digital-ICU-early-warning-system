import os
import logging
import time
from pathlib import Path
from tqdm import tqdm
import psycopg2

from .db_connection import DatabaseConnection

logger = logging.getLogger(__name__)

class BulkLoader:
    """Utilities for bulk loading MIMIC-IV CSV data into PostgreSQL."""

    def __init__(self, db_connection: DatabaseConnection):
        self.db = db_connection

    def load_csv_to_table(self, csv_path: str, table_name: str, schema: str = 'raw_data', chunk_size: int = 100000) -> None:
        """Loads a CSV file into a database table using the COPY command."""
        if not os.path.exists(csv_path):
            logger.error(f"CSV file not found: {csv_path}")
            return

        file_size = os.path.getsize(csv_path)
        if file_size == 0:
            logger.warning(f"File {csv_path} is empty. Skipping.")
            return

        conn = self.db.get_connection()
        full_table_name = f"{schema}.{table_name}"
        
        # Check if table already has data
        try:
            with conn.cursor() as cur:
                cur.execute(f"SELECT COUNT(1) FROM {full_table_name} LIMIT 1;")
                count = cur.fetchone()[0]
                if count > 0:
                    logger.info(f"Table {full_table_name} already contains data. Skipping load for {csv_path}.")
                    return
        except psycopg2.Error as e:
             logger.error(f"Could not check table {full_table_name} for existing data: {e}")
             return

        logger.info(f"Loading {csv_path} into {full_table_name}...")
        start_time = time.time()
        
        try:
            # We use COPY because it's significantly faster than INSERTs
            with conn.cursor() as cur:
                # To show progress with COPY, we can read chunks manually and use copy_expert,
                # but an easier approach for raw COPY from a file object with tqdm is wrapping the file reader.
                class TqdmFile(object):
                    def __init__(self, file):
                        self.file = file
                        self.pbar = tqdm(total=file_size, unit='B', unit_scale=True, desc=f"Loading {table_name}")

                    def read(self, size):
                        chunk = self.file.read(size)
                        self.pbar.update(len(chunk))
                        return chunk

                    def readline(self, size=-1):
                        line = self.file.readline(size)
                        self.pbar.update(len(line))
                        return line

                with open(csv_path, 'r', encoding='utf-8') as f:
                    tqdm_f = TqdmFile(f)
                    sql = f"COPY {full_table_name} FROM STDIN WITH CSV HEADER DELIMITER ','"
                    cur.copy_expert(sql, tqdm_f)
                    tqdm_f.pbar.close()
            
            elapsed = time.time() - start_time
            logger.info(f"Successfully loaded {csv_path} into {full_table_name} in {elapsed:.2f} seconds.")
            
        except psycopg2.Error as e:
            logger.error(f"Failed to load {csv_path} into {full_table_name}: {e}")
            conn.rollback()

    def _get_table_mapping(self) -> dict:
        """Returns mapping of expected CSV filenames to table names."""
        return {
            'admissions.csv': 'admissions',
            'patients.csv': 'patients',
            'icustays.csv': 'icustays',
            'chartevents.csv': 'chartevents',
            'labevents.csv': 'labevents',
            'prescriptions.csv': 'prescriptions',
            'procedures_icd.csv': 'procedures_icd',
            'diagnoses_icd.csv': 'diagnoses_icd',
            'd_items.csv': 'd_items',
            'd_labitems.csv': 'd_labitems',
            'inputevents.csv': 'inputevents',
            'outputevents.csv': 'outputevents'
        }

    def load_all_mimic_tables(self, data_dir: str) -> None:
        """Loads all MIMIC-IV CSV files to corresponding tables."""
        mapping = self._get_table_mapping()
        for csv_file, table_name in mapping.items():
            csv_path = os.path.join(data_dir, csv_file)
            if os.path.exists(csv_path):
                self.load_csv_to_table(csv_path, table_name)
            else:
                logger.warning(f"File {csv_file} not found in {data_dir}. Skipping.")

    def load_all_eicu_tables(self, data_dir: str) -> None:
        """Placeholder for eICU data loading."""
        logger.info("eICU loading not yet implemented.")

    def _verify_load(self, table_name: str, expected_rows: int, schema: str = 'raw_data') -> bool:
        """Checks row counts after load."""
        conn = self.db.get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(f"SELECT COUNT(*) FROM {schema}.{table_name}")
                count = cur.fetchone()[0]
                if count == expected_rows:
                    logger.info(f"Verification passed for {table_name}: {count} rows.")
                    return True
                else:
                    logger.warning(f"Verification failed for {table_name}: expected {expected_rows}, got {count}.")
                    return False
        except psycopg2.Error as e:
            logger.error(f"Error verifying {table_name}: {e}")
            return False
