import configparser
import logging
import time
from pathlib import Path
from typing import Optional, Any

import psycopg2
from psycopg2.extensions import connection as psycopg2_connection
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)

class DatabaseConnection:
    """Manages database connections with retry logic and SQLAlchemy/psycopg2 support."""

    def __init__(self, config_path: str = 'database.ini'):
        self.config_path = config_path
        self._config = self._load_config()
        self._conn: Optional[psycopg2_connection] = None

    def _load_config(self) -> dict:
        config = configparser.ConfigParser()
        if not Path(self.config_path).exists():
            logger.warning(f"Config file {self.config_path} not found. Using defaults or environment variables if applicable.")
            return {}
        
        config.read(self.config_path)
        if 'postgresql' in config:
            return dict(config['postgresql'])
        return {}

    def get_connection(self) -> psycopg2_connection:
        """Returns a psycopg2 connection with autocommit enabled."""
        if self._conn is not None and not self._conn.closed:
            return self._conn

        max_retries = 3
        base_delay = 1

        for attempt in range(max_retries):
            try:
                logger.info(f"Connecting to database (Attempt {attempt + 1}/{max_retries})")
                self._conn = psycopg2.connect(**self._config)
                self._conn.autocommit = True
                return self._conn
            except psycopg2.OperationalError as e:
                logger.error(f"Connection failed: {e}")
                if attempt < max_retries - 1:
                    delay = base_delay * (2 ** attempt)
                    logger.info(f"Retrying in {delay} seconds...")
                    time.sleep(delay)
                else:
                    logger.critical("Max retries reached. Could not connect to database.")
                    raise

    def get_engine(self) -> Engine:
        """Returns a SQLAlchemy engine constructed from the config."""
        try:
            # Construct URI. Defaulting where necessary for robustness.
            user = self._config.get('user', 'postgres')
            password = self._config.get('password', '')
            host = self._config.get('host', 'localhost')
            port = self._config.get('port', '5432')
            dbname = self._config.get('dbname', 'postgres')
            
            uri = f"postgresql://{user}:{password}@{host}:{port}/{dbname}"
            engine = create_engine(uri)
            return engine
        except Exception as e:
            logger.error(f"Failed to create SQLAlchemy engine: {e}")
            raise

    def execute_sql_file(self, filepath: str) -> None:
        """Reads and executes a SQL file."""
        if not Path(filepath).exists():
            logger.error(f"SQL file not found: {filepath}")
            raise FileNotFoundError(f"SQL file not found: {filepath}")

        with open(filepath, 'r', encoding='utf-8') as f:
            sql_script = f.read()

        conn = self.get_connection()
        try:
            with conn.cursor() as cursor:
                logger.info(f"Executing SQL file: {filepath}")
                cursor.execute(sql_script)
                logger.info(f"Successfully executed {filepath}")
        except psycopg2.Error as e:
            logger.error(f"Error executing SQL file {filepath}: {e}")
            raise

    def test_connection(self) -> bool:
        """Tests database connectivity."""
        try:
            conn = self.get_connection()
            with conn.cursor() as cur:
                cur.execute('SELECT 1')
            return True
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False

    def __enter__(self) -> 'DatabaseConnection':
        self.get_connection()
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        if self._conn and not self._conn.closed:
            self._conn.close()
            logger.info("Database connection closed.")
            self._conn = None
