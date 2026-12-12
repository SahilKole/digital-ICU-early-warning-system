import pytest
from unittest.mock import MagicMock
from scripts.utils.outcome_calculators import (
    check_sepsis, check_respiratory_failure, check_aki, 
    check_cardiac_event, check_mortality
)

def create_mock_conn(fetchone_results):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
    
    # fetchone will return elements from the list in order
    mock_cursor.fetchone.side_effect = fetchone_results
    return mock_conn

def test_sepsis_positive():
    # Mocking first query (ICD) returning None, second query (qSOFA+abx) returning a timestamp
    conn = create_mock_conn([None, ('2020-01-01 10:00:00',)])
    res = check_sepsis(conn, 100, 200)
    assert res['label'] == 1
    assert res['onset_time'] == '2020-01-01 10:00:00'

def test_sepsis_negative():
    # Both queries return None
    conn = create_mock_conn([None, None])
    res = check_sepsis(conn, 100, 200)
    assert res['label'] == 0
    assert res['onset_time'] is None

def test_respiratory_failure_intubation():
    # Mock ICD returning true
    conn = create_mock_conn([(1,), None])
    res = check_respiratory_failure(conn, 100, 200)
    assert res['label'] == 1
    assert 'ICD' in res['details']

def test_aki_creatinine_rise():
    # Mock ICD false, Cr rise true
    conn = create_mock_conn([None, ('2020-01-02 12:00:00',)])
    res = check_aki(conn, 100, 200)
    assert res['label'] == 1
    assert res['onset_time'] == '2020-01-02 12:00:00'

def test_cardiac_troponin():
    # Mock ICD false, Trop true
    conn = create_mock_conn([None, ('2020-01-03 08:00:00',)])
    res = check_cardiac_event(conn, 100, 200)
    assert res['label'] == 1
    assert res['onset_time'] == '2020-01-03 08:00:00'

def test_mortality_death():
    conn = create_mock_conn([('2020-01-05 15:00:00',)])
    res = check_mortality(conn, 100, 200)
    assert res['label'] == 1
    assert res['onset_time'] == '2020-01-05 15:00:00'

def test_mortality_survived():
    conn = create_mock_conn([None])
    res = check_mortality(conn, 100, 200)
    assert res['label'] == 0
    assert res['onset_time'] is None
