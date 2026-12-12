import pytest
from unittest.mock import patch, mock_open, MagicMock
from scripts.utils.db_connection import DatabaseConnection
import psycopg2

@patch('configparser.ConfigParser.read')
@patch('pathlib.Path.exists')
def test_config_loading(mock_exists, mock_read):
    mock_exists.return_value = True
    db = DatabaseConnection('dummy.ini')
    assert db.config_path == 'dummy.ini'

@patch('scripts.utils.db_connection.psycopg2.connect')
@patch('pathlib.Path.exists')
def test_connection_creation(mock_exists, mock_connect):
    mock_exists.return_value = True
    mock_conn = MagicMock()
    mock_connect.return_value = mock_conn
    
    db = DatabaseConnection()
    conn = db.get_connection()
    
    assert conn == mock_conn
    assert conn.autocommit is True
    mock_connect.assert_called_once()

@patch('scripts.utils.db_connection.time.sleep')
@patch('scripts.utils.db_connection.psycopg2.connect')
@patch('pathlib.Path.exists')
def test_connection_retry(mock_exists, mock_connect, mock_sleep):
    mock_exists.return_value = True
    mock_connect.side_effect = [psycopg2.OperationalError("Failed"), psycopg2.OperationalError("Failed"), MagicMock()]
    
    db = DatabaseConnection()
    conn = db.get_connection()
    
    assert mock_connect.call_count == 3
    assert mock_sleep.call_count == 2
    assert conn is not None

@patch('builtins.open', new_callable=mock_open, read_data="SELECT 1;")
@patch('pathlib.Path.exists')
@patch('scripts.utils.db_connection.psycopg2.connect')
@patch('configparser.ConfigParser.read')
def test_sql_file_execution(mock_config_read, mock_connect, mock_exists, mock_file):
    """Test SQL file execution with mocked database connection.

    Fix: Added mock for ConfigParser.read to prevent it from trying to parse
    the actual database.ini file (which may not have proper sections).
    The test verifies SQL execution logic, not config file parsing.
    """
    mock_exists.return_value = True
    mock_config_read.return_value = None  # Prevent reading actual config file
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
    mock_connect.return_value = mock_conn

    db = DatabaseConnection()
    db.execute_sql_file('dummy.sql')

    mock_cursor.execute.assert_called_once_with("SELECT 1;")

@patch('scripts.utils.db_connection.psycopg2.connect')
@patch('pathlib.Path.exists')
@patch('configparser.ConfigParser.read')
def test_context_manager(mock_config_read, mock_exists, mock_connect):
    """Test context manager properly closes connection on exit.

    Fix: Added mock for ConfigParser.read and set mock_conn.closed = False
    to match the actual code path in __exit__. The code checks 'not conn.closed'
    before calling close(), so the mock must have closed=False initially.
    """
    mock_exists.return_value = True
    mock_config_read.return_value = None
    mock_conn = MagicMock()
    mock_conn.closed = False  # Connection starts open
    mock_connect.return_value = mock_conn

    with DatabaseConnection() as db:
        conn = db.get_connection()
        assert conn == mock_conn

    mock_conn.close.assert_called_once()
