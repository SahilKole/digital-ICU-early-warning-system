import logging
from typing import Dict, Any, Optional
import psycopg2

logger = logging.getLogger(__name__)

def check_sepsis(conn, hadm_id: int, stay_id: int) -> Dict[str, Any]:
    """Check for sepsis criteria (qSOFA >= 2 + antibiotics, or ICD codes)."""
    result = {'label': 0, 'onset_time': None, 'details': 'No sepsis detected'}
    try:
        with conn.cursor() as cur:
            # Check ICD codes for sepsis
            cur.execute("""
                SELECT 1 FROM raw_data.diagnoses_icd
                WHERE hadm_id = %s AND (
                    icd_code LIKE '038%%' OR 
                    icd_code LIKE 'R65.1%%' OR 
                    icd_code LIKE 'A40%%' OR 
                    icd_code LIKE 'A41%%'
                ) LIMIT 1
            """, (hadm_id,))
            if cur.fetchone():
                result['label'] = 1
                result['details'] = 'Sepsis ICD code present'
                return result

            # Simplified qSOFA + antibiotics check
            cur.execute("""
                WITH qsofa AS (
                    SELECT charttime,
                           CASE WHEN itemid IN (220739, 223900, 223901) AND valuenum < 15 THEN 1 ELSE 0 END AS gcs_drop,
                           CASE WHEN itemid = 220050 AND valuenum <= 100 THEN 1 ELSE 0 END AS sbp_drop,
                           CASE WHEN itemid = 220210 AND valuenum >= 22 THEN 1 ELSE 0 END AS rr_high
                    FROM raw_data.chartevents
                    WHERE stay_id = %s AND itemid IN (220739, 223900, 223901, 220050, 220210)
                ),
                abx AS (
                    SELECT starttime FROM raw_data.prescriptions
                    WHERE hadm_id = %s AND (drug ILIKE '%%vancomycin%%' OR drug ILIKE '%%piperacillin%%' OR drug ILIKE '%%cefepime%%')
                )
                SELECT q.charttime FROM qsofa q, abx a
                WHERE (q.gcs_drop + q.sbp_drop + q.rr_high) >= 2
                AND q.charttime >= a.starttime - INTERVAL '3 hours'
                AND q.charttime <= a.starttime + INTERVAL '3 hours'
                ORDER BY q.charttime LIMIT 1
            """, (stay_id, hadm_id))
            row = cur.fetchone()
            if row:
                result['label'] = 1
                result['onset_time'] = row[0]
                result['details'] = 'qSOFA >= 2 and antibiotics'

    except Exception as e:
        logger.error(f"Error checking sepsis for stay_id {stay_id}: {e}")
    return result


def check_respiratory_failure(conn, hadm_id: int, stay_id: int) -> Dict[str, Any]:
    """Check for respiratory failure."""
    result = {'label': 0, 'onset_time': None, 'details': 'No respiratory failure'}
    try:
        with conn.cursor() as cur:
            # Check ICD
            cur.execute("""
                SELECT 1 FROM raw_data.diagnoses_icd
                WHERE hadm_id = %s AND (icd_code LIKE 'J96.%%' OR icd_code LIKE '518.81%%') LIMIT 1
            """, (hadm_id,))
            if cur.fetchone():
                result['label'] = 1
                result['details'] = 'Respiratory failure ICD code'
                return result

            # Check FiO2
            cur.execute("""
                SELECT charttime FROM raw_data.chartevents
                WHERE stay_id = %s AND itemid = 223835 AND valuenum >= 50
                ORDER BY charttime LIMIT 1
            """, (stay_id,))
            row = cur.fetchone()
            if row:
                result['label'] = 1
                result['onset_time'] = row[0]
                result['details'] = 'FiO2 >= 50%'
    except Exception as e:
        logger.error(f"Error checking resp failure for stay_id {stay_id}: {e}")
    return result


def check_aki(conn, hadm_id: int, stay_id: int) -> Dict[str, Any]:
    """Check for Acute Kidney Injury."""
    result = {'label': 0, 'onset_time': None, 'details': 'No AKI'}
    try:
        with conn.cursor() as cur:
            # Check ICD
            cur.execute("""
                SELECT 1 FROM raw_data.diagnoses_icd
                WHERE hadm_id = %s AND (icd_code LIKE 'N17.%%' OR icd_code LIKE '584.%%') LIMIT 1
            """, (hadm_id,))
            if cur.fetchone():
                result['label'] = 1
                result['details'] = 'AKI ICD code'
                return result
            
            # Simplified Creatinine Check
            cur.execute("""
                WITH cr AS (
                    SELECT charttime, valuenum,
                           FIRST_VALUE(valuenum) OVER(ORDER BY charttime) as baseline
                    FROM raw_data.labevents
                    WHERE hadm_id = %s AND itemid = 50912 AND valuenum IS NOT NULL
                )
                SELECT charttime FROM cr
                WHERE valuenum >= 1.5 * baseline
                ORDER BY charttime LIMIT 1
            """, (hadm_id,))
            row = cur.fetchone()
            if row:
                result['label'] = 1
                result['onset_time'] = row[0]
                result['details'] = 'Creatinine rise >= 1.5x baseline'
    except Exception as e:
        logger.error(f"Error checking AKI for stay_id {stay_id}: {e}")
    return result


def check_cardiac_event(conn, hadm_id: int, stay_id: int) -> Dict[str, Any]:
    """Check for cardiac events."""
    result = {'label': 0, 'onset_time': None, 'details': 'No cardiac event'}
    try:
        with conn.cursor() as cur:
            # Check ICD
            cur.execute("""
                SELECT 1 FROM raw_data.diagnoses_icd
                WHERE hadm_id = %s AND (
                    icd_code LIKE 'I21.%%' OR icd_code LIKE '410.%%' OR
                    icd_code LIKE 'I49.%%' OR icd_code LIKE '427.%%'
                ) LIMIT 1
            """, (hadm_id,))
            if cur.fetchone():
                result['label'] = 1
                result['details'] = 'Cardiac ICD code'
                return result
            
            # Check Troponin
            cur.execute("""
                SELECT charttime FROM raw_data.labevents
                WHERE hadm_id = %s AND itemid IN (51002, 51003) AND valuenum > 0.04
                ORDER BY charttime LIMIT 1
            """, (hadm_id,))
            row = cur.fetchone()
            if row:
                result['label'] = 1
                result['onset_time'] = row[0]
                result['details'] = 'Elevated troponin > 0.04'
    except Exception as e:
        logger.error(f"Error checking cardiac event for stay_id {stay_id}: {e}")
    return result


def check_mortality(conn, hadm_id: int, stay_id: int) -> Dict[str, Any]:
    """Check for mortality during stay."""
    result = {'label': 0, 'onset_time': None, 'details': 'Survived'}
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT deathtime FROM raw_data.admissions
                WHERE hadm_id = %s AND deathtime IS NOT NULL
            """, (hadm_id,))
            row = cur.fetchone()
            if row:
                result['label'] = 1
                result['onset_time'] = row[0]
                result['details'] = 'Patient died (admissions deathtime)'
    except Exception as e:
        logger.error(f"Error checking mortality for stay_id {stay_id}: {e}")
    return result


def get_all_outcomes(conn, hadm_id: int, stay_id: int) -> Dict[str, Any]:
    """Calculate all clinical outcomes for a patient stay."""
    sepsis = check_sepsis(conn, hadm_id, stay_id)
    resp = check_respiratory_failure(conn, hadm_id, stay_id)
    aki = check_aki(conn, hadm_id, stay_id)
    cardiac = check_cardiac_event(conn, hadm_id, stay_id)
    mort = check_mortality(conn, hadm_id, stay_id)

    return {
        'sepsis': sepsis['label'],
        'sepsis_onset_time': sepsis['onset_time'],
        'respiratory_failure': resp['label'],
        'resp_failure_onset_time': resp['onset_time'],
        'aki': aki['label'],
        'aki_onset_time': aki['onset_time'],
        'cardiac': cardiac['label'],
        'cardiac_onset_time': cardiac['onset_time'],
        'mortality': mort['label'],
        'death_time': mort['onset_time']
    }
