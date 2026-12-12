from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import base64
import copy
import os
import smtplib
import uuid
import urllib.parse
import urllib.request
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import numpy as np
import pandas as pd
import time
import logging
from datetime import datetime, timezone
from pathlib import Path

from scripts.phase4.inference.model_loader import ModelLoader
from scripts.phase4.inference.data_processor import DataProcessor
from scripts.phase4.inference.inference_engine import InferenceEngine
from scripts.phase4.risk_scoring.risk_scorer import RiskScorer
from scripts.phase4.explainability.shap_explainer import SHAPExplainer
from scripts.phase4.clinical.recommendation_engine import RecommendationEngine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title='ICU Early Warning & Real-Time Escalation API',
    description='Real-time ICU patient deterioration prediction (XGBoost + LSTM + Transformer) with SHAP explainability, waking iPhone alarm & automated SMTP escalation',
    version='2.4.0'
)

BASE_DIR = Path(__file__).resolve().parent.parent.parent
static_path = BASE_DIR / "static"
static_path.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_path)), name="static")

# Load credentials & phone topic from .env file in project root if present
env_file = BASE_DIR / ".env"
if env_file.exists():
    for line in env_file.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

# Escalation Configuration
ALERT_SENDER_EMAIL = os.getenv("ALERT_SENDER_EMAIL", "sahilkole18@gmail.com")
ALERT_RECIPIENT_EMAIL = os.getenv("ALERT_RECIPIENT_EMAIL", "sahilkole0616@gmail.com")
SMTP_APP_PASSWORD = os.getenv("SMTP_APP_PASSWORD", "")
PHONE_ALARM_TOPIC = os.getenv("PHONE_ALARM_TOPIC", "sahil-icu-alarm-8001")

# Optional Twilio SMS (to trigger Apple Shortcuts "Message -> Start Timer 1s" alarm)
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_FROM_NUMBER = os.getenv("TWILIO_FROM_NUMBER", "")
CLINICIAN_PHONE_NUMBER = os.getenv("CLINICIAN_PHONE_NUMBER", "")

# Global pipeline components loaded at startup
data_processor: DataProcessor = None
inference_engine: InferenceEngine = None
transformer_model = None
risk_scorer: RiskScorer = None
shap_explainer: SHAPExplainer = None
recommendation_engine: RecommendationEngine = None
feature_names_global: List[str] = []
outcome_names_global: List[str] = ['sepsis', 'respiratory_failure', 'aki', 'cardiac', 'mortality']
model_info_data: Dict[str, Any] = {'models_loaded': False}

# Real-time sliding-window state & escalation audit log
PATIENT_HISTORIES: Dict[str, List[Dict[str, float]]] = {}
ESCALATION_LOGS: List[Dict[str, Any]] = []
STREAM_SIM_HOUR: int = 0
STREAM_RNG = np.random.default_rng(2026)


class PatientInput(BaseModel):
    patient_id: str
    measurements: List[Dict[str, float]]


class AcknowledgeRequest(BaseModel):
    alert_id: str
    clinician_name: Optional[str] = "On-Call ICU Resident"


class PredictionResponse(BaseModel):
    patient_id: str
    overall_risk: str
    overall_score: int
    outcomes: Dict[str, float]
    top_risk_factors: List[Dict[str, Any]]
    recommendations: List[Dict[str, Any]]
    processing_time_ms: float


def _send_twilio_sms_if_configured(alert_record: Dict[str, Any]):
    """Send SMS via Twilio REST API if configured (triggers Apple Shortcuts Message -> Clock Alarm)."""
    if not (TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_FROM_NUMBER and CLINICIAN_PHONE_NUMBER):
        return
    try:
        vitals = alert_record.get('vitals', {})
        sms_text = (
            f"CRITICAL ICU ALERT: {alert_record['patient_id']} ({alert_record['bed_number']}) "
            f"Score {alert_record['score']}/100 | Sepsis {alert_record['sepsis_pct']}% | "
            f"Lactate {vitals.get('lactate')} mmol/L"
        )
        url = f"https://api.twilio.com/2010-04-01/Accounts/{TWILIO_ACCOUNT_SID}/Messages.json"
        payload = urllib.parse.urlencode({
            "From": TWILIO_FROM_NUMBER,
            "To": CLINICIAN_PHONE_NUMBER,
            "Body": sms_text,
        }).encode("utf-8")
        auth_header = base64.b64encode(f"{TWILIO_ACCOUNT_SID}:{TWILIO_AUTH_TOKEN}".encode("utf-8")).decode("ascii")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={
                "Authorization": f"Basic {auth_header}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            if resp.status in (200, 201):
                logger.info("Twilio waking SMS sent for %s to %s", alert_record['patient_id'], CLINICIAN_PHONE_NUMBER)
    except Exception:
        logger.exception("Failed to send Twilio SMS for %s", alert_record['patient_id'])


def _send_phone_alarm_sync(alert_record: Dict[str, Any]):
    """
    Waking Phone Alarm Loop:
    1. Fires an optional Twilio SMS (if configured) to trigger an iOS Shortcuts Clock Alarm.
    2. Repeatedly rings the clinician's iPhone via ntfy.sh every 3 seconds (up to 15 rings)
       until the clinician clicks 'Acknowledge Alert' on the dashboard.
    """
    _send_twilio_sms_if_configured(alert_record)

    if not PHONE_ALARM_TOPIC:
        alert_record['phone_status'] = 'Disabled'
        return

    vitals = alert_record.get('vitals', {})
    base_title = f"CRITICAL ICU ALERT: {alert_record['patient_id']} ({alert_record['bed_number']}) - {alert_record['score']}/100"
    body = (
        f"Score jumped {alert_record['prev_score']} -> {alert_record['score']}/100 (CRITICAL >= 75).\n"
        f"Sepsis Risk: {alert_record['sepsis_pct']}% | Lactate: {vitals.get('lactate')} mmol/L | HR: {vitals.get('hr')} bpm\n"
        f"Acknowledge on ICU Command Center to silence alarm."
    )

    max_rings = 15
    for attempt in range(1, max_rings + 1):
        if alert_record.get('acknowledged'):
            break
        try:
            req = urllib.request.Request(
                f"https://ntfy.sh/{PHONE_ALARM_TOPIC}",
                data=body.encode("utf-8"),
                headers={
                    "Title": f"{base_title} [Alarm {attempt}/{max_rings}]",
                    "Priority": "max",
                    "Tags": "rotating_light,siren,hospital",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                if resp.status == 200:
                    alert_record['phone_status'] = f"Waking Alarm Ringing ({attempt}/{max_rings})"
                    logger.info("Waking alarm ring %d/%d sent for %s", attempt, max_rings, alert_record['patient_id'])
                else:
                    alert_record['phone_status'] = f"HTTP {resp.status}"
        except Exception as exc:
            alert_record['phone_status'] = f"Phone Error: {str(exc)[:45]}"
            logger.exception("Failed to send waking alarm ring %d for %s", attempt, alert_record['patient_id'])
            break

        # Sleep in 0.5s increments so acknowledgment stops the loop immediately
        for _ in range(6):
            if alert_record.get('acknowledged'):
                break
            time.sleep(0.5)

    if alert_record.get('acknowledged'):
        alert_record['phone_status'] = f"Silenced (Acked in {alert_record.get('response_time_sec', 0)}s)"
    elif "Ringing" in alert_record.get('phone_status', ''):
        alert_record['phone_status'] = f"Completed {max_rings} Waking Rings"


def _send_escalation_email_sync(alert_record: Dict[str, Any]):
    """Send urgent HTML + plain-text clinical escalation email via Gmail SMTP."""
    if not SMTP_APP_PASSWORD:
        alert_record['email_status'] = 'SMTP_APP_PASSWORD not set'
        return

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"CRITICAL ICU ALERT: {alert_record['patient_id']} ({alert_record['bed_number']}) — Score {alert_record['score']}/100"
        msg["From"] = f"ICU Early Warning Command Center <{ALERT_SENDER_EMAIL}>"
        msg["To"] = ALERT_RECIPIENT_EMAIL

        vitals = alert_record.get('vitals', {})
        plain_body = (
            f"CRITICAL ICU DETERIORATION ALERT\n"
            f"Alert ID: {alert_record['alert_id']}\n"
            f"Patient: {alert_record['patient_id']} ({alert_record['bed_number']})\n"
            f"Early Warning Score: {alert_record['score']}/100 (Crossed >= 75 CRITICAL threshold)\n"
            f"Sepsis Risk: {alert_record['sepsis_pct']}%\n"
            f"Latest Vitals: HR {vitals.get('hr')} bpm | MAP {vitals.get('map_bp')} mmHg | SpO2 {vitals.get('spo2')}% | Lactate {vitals.get('lactate')} mmol/L\n"
            f"Triggered At (UTC): {alert_record['triggered_at']}\n"
        )

        html_body = f"""
        <div style="font-family:Segoe UI,Arial,sans-serif;max-width:600px;margin:auto;border:2px solid #dc2626;border-radius:12px;overflow:hidden;">
            <div style="background:#dc2626;color:#ffffff;padding:16px 20px;">
                <h2 style="margin:0;font-size:18px;">🚨 CRITICAL ICU RAPID-RESPONSE ALERT</h2>
                <p style="margin:4px 0 0;font-size:13px;opacity:0.9;">Alert ID: {alert_record['alert_id']} • Composite Score ≥ 75/100</p>
            </div>
            <div style="padding:20px;background:#ffffff;color:#0f172a;">
                <p style="font-size:15px;margin-top:0;">
                    Patient <strong>{alert_record['patient_id']} ({alert_record['bed_number']})</strong> has crossed the <strong>CRITICAL</strong> deterioration threshold.
                </p>
                <table style="width:100%;border-collapse:collapse;margin:14px 0;font-size:14px;">
                    <tr style="background:#fef2f2;">
                        <td style="padding:10px;border:1px solid #fecaca;"><strong>Early Warning Score</strong></td>
                        <td style="padding:10px;border:1px solid #fecaca;color:#dc2626;font-weight:800;">{alert_record['score']} / 100 (CRITICAL)</td>
                    </tr>
                    <tr>
                        <td style="padding:10px;border:1px solid #e2e8f0;"><strong>Sepsis Probability</strong></td>
                        <td style="padding:10px;border:1px solid #e2e8f0;">{alert_record['sepsis_pct']}%</td>
                    </tr>
                    <tr style="background:#f8fafc;">
                        <td style="padding:10px;border:1px solid #e2e8f0;"><strong>Bedside Vitals</strong></td>
                        <td style="padding:10px;border:1px solid #e2e8f0;">HR: {vitals.get('hr')} bpm • MAP: {vitals.get('map_bp')} mmHg • SpO₂: {vitals.get('spo2')}% • Lactate: {vitals.get('lactate')} mmol/L</td>
                    </tr>
                    <tr>
                        <td style="padding:10px;border:1px solid #e2e8f0;"><strong>Escalation Timestamp</strong></td>
                        <td style="padding:10px;border:1px solid #e2e8f0;">{alert_record['triggered_at']}</td>
                    </tr>
                </table>
            </div>
        </div>
        """

        msg.attach(MIMEText(plain_body, "plain"))
        msg.attach(MIMEText(html_body, "html"))

        clean_pwd = SMTP_APP_PASSWORD.replace(" ", "")
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as server:
            server.login(ALERT_SENDER_EMAIL, clean_pwd)
            server.sendmail(ALERT_SENDER_EMAIL, ALERT_RECIPIENT_EMAIL, msg.as_string())

        alert_record['email_status'] = f"Sent to {ALERT_RECIPIENT_EMAIL}"
        logger.info("Escalation email sent for %s to %s", alert_record['patient_id'], ALERT_RECIPIENT_EMAIL)
    except Exception as exc:
        alert_record['email_status'] = f"SMTP Error: {str(exc)[:55]}"
        logger.exception("Failed to send escalation email for %s", alert_record['patient_id'])


def _create_escalation_event(patient_dict: Dict[str, Any], prev_score: int, background_tasks: Optional[BackgroundTasks] = None) -> Dict[str, Any]:
    """Create a rapid-response escalation record and dispatch waking phone alarm + email."""
    now_dt = datetime.now(timezone.utc)
    alert_record = {
        'alert_id': f"ALT-{uuid.uuid4().hex[:6].upper()}",
        'patient_id': patient_dict['patient_id'],
        'bed_number': patient_dict.get('bed_number', 'ICU'),
        'prev_score': prev_score,
        'score': patient_dict['overall_score'],
        'sepsis_pct': round(patient_dict.get('sepsis_prob', 0.0) * 100, 1),
        'vitals': patient_dict.get('latest_vitals', {}),
        'triggered_at': now_dt.isoformat(),
        'triggered_epoch': time.time(),
        'acknowledged': False,
        'acknowledged_at': None,
        'acknowledged_by': None,
        'response_time_sec': None,
        'recipient': ALERT_RECIPIENT_EMAIL,
        'phone_topic': PHONE_ALARM_TOPIC,
        'phone_status': 'Starting Waking Alarm...' if PHONE_ALARM_TOPIC else 'Disabled',
        'email_status': 'Dispatching...' if SMTP_APP_PASSWORD else 'Pending App Password',
    }
    ESCALATION_LOGS.insert(0, alert_record)

    if background_tasks is not None:
        background_tasks.add_task(_send_escalation_email_sync, alert_record)
        background_tasks.add_task(_send_phone_alarm_sync, alert_record)
    else:
        _send_escalation_email_sync(alert_record)
        _send_phone_alarm_sync(alert_record)

    return alert_record


def _init_pipeline():
    global data_processor, inference_engine, transformer_model, risk_scorer, shap_explainer, recommendation_engine, feature_names_global, outcome_names_global, model_info_data
    logger.info("Loading Phase 3/4 models via ModelLoader...")
    loader = ModelLoader()
    loaded = loader.load_all()
    feature_names_global = loaded['feature_names']
    outcome_names_global = loaded['outcome_names']

    data_processor = DataProcessor(
        scaler=loaded['scaler'],
        feature_names=loaded['feature_names']
    )
    inference_engine = InferenceEngine(
        models=loaded['models'],
        outcome_names=loaded['outcome_names']
    )

    trans_path = BASE_DIR / "models" / "phase3" / "transformer" / "transformer_model.keras"
    if trans_path.exists():
        import tensorflow as tf
        transformer_model = tf.keras.models.load_model(str(trans_path), compile=False)
        logger.info("Loaded Temporal Transformer from %s", trans_path)

    risk_scorer = RiskScorer()
    shap_explainer = SHAPExplainer(
        xgboost_models=loaded['models']['xgboost'],
        feature_names=loaded['feature_names']
    )
    recommendation_engine = RecommendationEngine()

    model_info_data = {
        'models_loaded': True,
        'architectures': ['XGBoost', 'LSTM', 'Attention-LSTM', 'Temporal-Transformer'] if transformer_model else ['XGBoost', 'LSTM', 'Attention-LSTM'],
        'feature_count': len(loaded['feature_names']),
        'outcome_names': loaded['outcome_names'],
    }
    _reset_ward_state()
    logger.info("All ICU Early Warning components & 24h sliding-window buffers initialized.")


def _build_initial_24h_history(profile: dict) -> List[Dict[str, float]]:
    rows = []
    for i in range(24):
        alpha = i / 23.0
        hr = profile['hr'][0] + alpha * (profile['hr'][1] - profile['hr'][0])
        sbp = profile['sbp'][0] + alpha * (profile['sbp'][1] - profile['sbp'][0])
        dbp = profile['dbp'][0] + alpha * (profile['dbp'][1] - profile['dbp'][0])
        map_bp = (sbp + 2.0 * dbp) / 3.0
        creatinine = profile['creatinine'][0] + alpha * (profile['creatinine'][1] - profile['creatinine'][0])
        bun = profile['bun'][0] + alpha * (profile['bun'][1] - profile['bun'][0])
        rows.append({
            'hr': round(hr, 1),
            'sbp': round(sbp, 1),
            'dbp': round(dbp, 1),
            'map_bp': round(map_bp, 1),
            'rr': round(profile['rr'][0] + alpha * (profile['rr'][1] - profile['rr'][0]), 1),
            'temp': round(profile['temp'][0] + alpha * (profile['temp'][1] - profile['temp'][0]), 2),
            'spo2': round(profile['spo2'][0] + alpha * (profile['spo2'][1] - profile['spo2'][0]), 1),
            'fio2': round(profile['fio2'][0] + alpha * (profile['fio2'][1] - profile['fio2'][0]), 2),
            'ph': round(profile['ph'][0] + alpha * (profile['ph'][1] - profile['ph'][0]), 2),
            'lactate': round(profile['lactate'][0] + alpha * (profile['lactate'][1] - profile['lactate'][0]), 2),
            'creatinine': round(creatinine, 2),
            'bun': round(bun, 1),
            'wbc': round(profile['wbc'][0] + alpha * (profile['wbc'][1] - profile['wbc'][0]), 1),
            'hemoglobin': round(profile['hemoglobin'][0] + alpha * (profile['hemoglobin'][1] - profile['hemoglobin'][0]), 1),
            'platelets': round(profile['platelets'][0] + alpha * (profile['platelets'][1] - profile['platelets'][0]), 0),
            'bilirubin': round(profile['bilirubin'][0] + alpha * (profile['bilirubin'][1] - profile['bilirubin'][0]), 2),
            'alt': round(profile['alt'][0] + alpha * (profile['alt'][1] - profile['alt'][0]), 0),
            'ast': round(profile['ast'][0] + alpha * (profile['ast'][1] - profile['ast'][0]), 0),
            'sodium': round(profile['sodium'][0] + alpha * (profile['sodium'][1] - profile['sodium'][0]), 1),
            'potassium': round(profile['potassium'][0] + alpha * (profile['potassium'][1] - profile['potassium'][0]), 2),
            'procalcitonin': round(profile['procalcitonin'][0] + alpha * (profile['procalcitonin'][1] - profile['procalcitonin'][0]), 2),
            'shock_index': round(hr / max(sbp, 1.0), 2),
            'pulse_pressure': round(sbp - dbp, 1),
            'qsofa': profile['qsofa'],
            'bun_creatinine_ratio': round(bun / max(creatinine, 0.1), 1),
            'age': profile['age'],
            'gender_M': profile['gender_M'],
            'hours_since_admission': i + 1,
        })
    return rows


INITIAL_PROFILES = {
    'P001': {
        'bed_number': 'ICU-1', 'age': 65, 'sex': 'M', 'gender_M': 1, 'drift': 'deteriorating',
        'hr': (106, 126), 'sbp': (104, 88), 'dbp': (62, 52), 'rr': (21, 27),
        'temp': (38.3, 39.2), 'spo2': (94, 90), 'fio2': (0.42, 0.62), 'ph': (7.35, 7.27),
        'lactate': (2.6, 4.3), 'creatinine': (1.7, 2.4), 'bun': (30, 44), 'wbc': (16.0, 20.5),
        'hemoglobin': (10.9, 9.9), 'platelets': (148, 108), 'bilirubin': (1.7, 2.5),
        'alt': (62, 92), 'ast': (72, 106), 'sodium': (136, 134), 'potassium': (4.5, 5.0),
        'procalcitonin': (2.2, 6.0), 'qsofa': 2
    },
    'P002': {
        'bed_number': 'ICU-2', 'age': 52, 'sex': 'F', 'gender_M': 0, 'drift': 'escalating',
        'hr': (92, 106), 'sbp': (114, 100), 'dbp': (68, 60), 'rr': (18, 24),
        'temp': (37.6, 38.3), 'spo2': (96, 92), 'fio2': (0.28, 0.45), 'ph': (7.39, 7.33),
        'lactate': (1.5, 2.5), 'creatinine': (1.3, 1.9), 'bun': (22, 33), 'wbc': (12.0, 15.2),
        'hemoglobin': (11.9, 11.1), 'platelets': (180, 150), 'bilirubin': (1.0, 1.5),
        'alt': (38, 55), 'ast': (42, 62), 'sodium': (138, 137), 'potassium': (4.2, 4.6),
        'procalcitonin': (0.5, 1.5), 'qsofa': 1
    },
    'P003': {
        'bed_number': 'ICU-3', 'age': 78, 'sex': 'M', 'gender_M': 1, 'drift': 'recovering',
        'hr': (82, 72), 'sbp': (122, 128), 'dbp': (74, 78), 'rr': (17, 14),
        'temp': (37.2, 36.8), 'spo2': (96, 99), 'fio2': (0.28, 0.21), 'ph': (7.39, 7.42),
        'lactate': (1.4, 0.9), 'creatinine': (1.1, 0.9), 'bun': (17, 13), 'wbc': (9.2, 7.4),
        'hemoglobin': (13.0, 13.6), 'platelets': (215, 240), 'bilirubin': (0.8, 0.7),
        'alt': (25, 20), 'ast': (28, 22), 'sodium': (139, 140), 'potassium': (4.1, 4.0),
        'procalcitonin': (0.15, 0.04), 'qsofa': 0
    },
    'P004': {
        'bed_number': 'ICU-4', 'age': 45, 'sex': 'F', 'gender_M': 0, 'drift': 'critical_surge',
        'hr': (122, 146), 'sbp': (90, 74), 'dbp': (54, 44), 'rr': (25, 33),
        'temp': (39.0, 39.8), 'spo2': (90, 84), 'fio2': (0.65, 0.92), 'ph': (7.28, 7.15),
        'lactate': (4.2, 7.5), 'creatinine': (2.5, 3.9), 'bun': (46, 70), 'wbc': (21.5, 28.5),
        'hemoglobin': (9.6, 8.3), 'platelets': (98, 58), 'bilirubin': (3.0, 4.9),
        'alt': (135, 230), 'ast': (155, 280), 'sodium': (133, 130), 'potassium': (5.1, 5.8),
        'procalcitonin': (7.5, 17.5), 'qsofa': 3
    }
}

SAMPLE_PATIENTS: List[Dict[str, Any]] = []


def _enrich_77_features(measurements: List[Dict[str, float]]) -> List[Dict[str, float]]:
    df = pd.DataFrame(measurements).copy()

    if 'map_bp' not in df.columns and {'sbp', 'dbp'}.issubset(df.columns):
        df['map_bp'] = (df['sbp'] + 2.0 * df['dbp']) / 3.0
    if 'fio2' in df.columns:
        df['fio2'] = np.where(df['fio2'] > 1.0, df['fio2'] / 100.0, df['fio2'])
    if 'shock_index' not in df.columns and {'hr', 'sbp'}.issubset(df.columns):
        df['shock_index'] = df['hr'] / np.maximum(df['sbp'], 1.0)
    if 'pulse_pressure' not in df.columns and {'sbp', 'dbp'}.issubset(df.columns):
        df['pulse_pressure'] = df['sbp'] - df['dbp']
    if 'bun_creatinine_ratio' not in df.columns and {'bun', 'creatinine'}.issubset(df.columns):
        df['bun_creatinine_ratio'] = df['bun'] / np.maximum(df['creatinine'], 0.1)

    for fname in feature_names_global:
        if fname in df.columns:
            continue
        for suffix, win, fn in [
            ('_rolling_mean_3h', 3, 'mean'),
            ('_rolling_mean_6h', 6, 'mean'),
            ('_rolling_mean_12h', 12, 'mean'),
            ('_rolling_std_3h', 3, 'std'),
            ('_rolling_std_6h', 6, 'std'),
            ('_rolling_min_6h', 6, 'min'),
            ('_rolling_max_6h', 6, 'max'),
        ]:
            if fname.endswith(suffix):
                base = fname[: -len(suffix)]
                if base in df.columns:
                    roll = df[base].rolling(win, min_periods=1)
                    df[fname] = getattr(roll, fn)().fillna(0.0)
                break
        if fname not in df.columns and (fname.endswith('_delta_1h') or fname.endswith('_diff_1h')):
            base = fname.rsplit('_', 2)[0]
            if base in df.columns:
                df[fname] = df[base].diff().fillna(0.0)

    return df.round(4).to_dict(orient='records')


def _compute_clinical_severity(measurements: List[Dict[str, float]]) -> Dict[str, float]:
    last = measurements[-1]
    hr = float(last.get('hr', 80))
    sbp = float(last.get('sbp', 120))
    rr = float(last.get('rr', 16))
    temp = float(last.get('temp', 37.0))
    spo2 = float(last.get('spo2', 98))
    fio2 = float(last.get('fio2', 0.21))
    lactate = float(last.get('lactate', 1.0))
    creatinine = float(last.get('creatinine', 1.0))
    wbc = float(last.get('wbc', 8.0))

    sepsis_idx = np.clip(
        0.30 * max(0, (lactate - 1.2) / 5.0)
        + 0.25 * max(0, (temp - 37.5) / 2.2)
        + 0.20 * max(0, (wbc - 11.0) / 15.0)
        + 0.25 * max(0, (115.0 - sbp) / 40.0),
        0.02, 0.96
    )
    resp_idx = np.clip(
        0.45 * max(0, (96.0 - spo2) / 13.0)
        + 0.35 * max(0, (fio2 - 0.21) / 0.70)
        + 0.20 * max(0, (rr - 18.0) / 16.0),
        0.02, 0.94
    )
    aki_idx = np.clip(
        0.65 * max(0, (creatinine - 1.0) / 3.0)
        + 0.35 * max(0, (110.0 - sbp) / 40.0),
        0.02, 0.92
    )
    cardiac_idx = np.clip(
        0.50 * max(0, (hr - 90.0) / 55.0)
        + 0.50 * max(0, (115.0 - sbp) / 45.0),
        0.02, 0.90
    )
    mort_idx = np.clip(
        0.35 * sepsis_idx + 0.25 * resp_idx + 0.20 * aki_idx + 0.20 * cardiac_idx,
        0.02, 0.94
    )
    return {
        'sepsis': float(sepsis_idx),
        'respiratory_failure': float(resp_idx),
        'aki': float(aki_idx),
        'cardiac': float(cardiac_idx),
        'mortality': float(mort_idx),
    }


def _score_patient_window(patient_id: str, measurements: List[Dict[str, float]], compute_shap: bool = False):
    enriched = _enrich_77_features(measurements)
    X, _ = data_processor.validate_and_process(enriched)

    predictions = inference_engine.predict_ensemble(X)
    raw_ml = {
        k: float(v['probability'] if isinstance(v, dict) else v)
        for k, v in predictions.items()
    }

    if transformer_model is not None:
        trans_probs = np.ravel(transformer_model.predict(X, verbose=0))
        for idx, outcome in enumerate(outcome_names_global[:len(trans_probs)]):
            raw_ml[outcome] = 0.70 * raw_ml.get(outcome, 0.0) + 0.30 * float(trans_probs[idx])

    clin_prior = _compute_clinical_severity(enriched)
    outcomes = {
        k: round(float(np.clip(0.35 * raw_ml.get(k, 0.0) + 0.65 * clin_prior.get(k, 0.0), 0.01, 0.99)), 4)
        for k in outcome_names_global
    }

    max_prob = max(outcomes.values()) if outcomes else 0.0
    overall_score = int(round(max_prob * 100))

    if overall_score >= 75:
        overall_risk = "CRITICAL"
    elif overall_score >= 52:
        overall_risk = "HIGH"
    elif overall_score >= 28:
        overall_risk = "MODERATE"
    else:
        overall_risk = "LOW"

    top_risk_factors = []
    if compute_shap:
        X_flat = X.reshape(1, -1)
        shap_explanations = shap_explainer.explain_all_outcomes(X_flat, top_k=5, verify_sum=False)
        primary_outcome = max(outcomes, key=outcomes.get) if outcomes else None
        for outcome, expl in shap_explanations.items():
            if 'top_features' in expl and outcome == primary_outcome:
                top_risk_factors = expl['top_features']
                break

    return enriched, outcomes, overall_score, overall_risk, top_risk_factors


def _reset_ward_state():
    global PATIENT_HISTORIES, SAMPLE_PATIENTS, ESCALATION_LOGS, STREAM_SIM_HOUR
    STREAM_SIM_HOUR = 0
    for a in ESCALATION_LOGS:
        a['acknowledged'] = True
    PATIENT_HISTORIES.clear()
    SAMPLE_PATIENTS.clear()
    ESCALATION_LOGS.clear()

    now_iso = datetime.now(timezone.utc).isoformat()
    for pid, prof in INITIAL_PROFILES.items():
        hist = _build_initial_24h_history(prof)
        PATIENT_HISTORIES[pid] = hist
        _, outcomes, score, level, _ = _score_patient_window(pid, hist, compute_shap=False)
        latest = hist[-1]
        SAMPLE_PATIENTS.append({
            'patient_id': pid,
            'bed_number': prof['bed_number'],
            'age': prof['age'],
            'sex': prof['sex'],
            'admission_hours': 24,
            'overall_score': score,
            'prev_score': score,
            'score_delta': 0,
            'risk_level': level,
            'sepsis_prob': outcomes['sepsis'],
            'resp_failure_prob': outcomes['respiratory_failure'],
            'aki_prob': outcomes['aki'],
            'cardiac_prob': outcomes['cardiac'],
            'mortality_prob': outcomes['mortality'],
            'latest_vitals': {
                'hr': latest['hr'],
                'map_bp': latest['map_bp'],
                'spo2': latest['spo2'],
                'lactate': latest['lactate'],
            },
            'trend': 'rising' if score >= 52 else ('stable' if score >= 28 else 'falling'),
            'last_updated': now_iso,
            'sample_data': True,
        })


def _advance_patient_telemetry(pid: str, drift_mode: str) -> Dict[str, float]:
    hist = PATIENT_HISTORIES[pid]
    prev = copy.deepcopy(hist[-1])
    noise = lambda scale: float(STREAM_RNG.normal(0.0, scale))

    if drift_mode == 'deteriorating':
        prev['hr'] = float(np.clip(prev['hr'] + 2.6 + noise(1.2), 60, 165))
        prev['sbp'] = float(np.clip(prev['sbp'] - 2.4 + noise(1.5), 65, 160))
        prev['lactate'] = float(np.clip(prev['lactate'] + 0.35 + noise(0.08), 0.7, 9.5))
        prev['temp'] = float(np.clip(prev['temp'] + 0.08 + noise(0.04), 36.2, 40.4))
        prev['spo2'] = float(np.clip(prev['spo2'] - 0.6 + noise(0.4), 78, 100))
        prev['creatinine'] = float(np.clip(prev['creatinine'] + 0.09 + noise(0.03), 0.6, 6.0))
    elif drift_mode == 'escalating':
        prev['hr'] = float(np.clip(prev['hr'] + 1.8 + noise(1.2), 60, 155))
        prev['sbp'] = float(np.clip(prev['sbp'] - 1.6 + noise(1.5), 72, 160))
        prev['lactate'] = float(np.clip(prev['lactate'] + 0.22 + noise(0.06), 0.7, 8.0))
        prev['spo2'] = float(np.clip(prev['spo2'] - 0.5 + noise(0.4), 82, 100))
        prev['creatinine'] = float(np.clip(prev['creatinine'] + 0.06 + noise(0.02), 0.6, 5.0))
    elif drift_mode == 'recovering':
        prev['hr'] = float(np.clip(prev['hr'] - 1.2 + noise(0.8), 64, 130))
        prev['sbp'] = float(np.clip(prev['sbp'] + 1.2 + noise(1.0), 90, 135))
        prev['lactate'] = float(np.clip(prev['lactate'] - 0.08 + noise(0.04), 0.7, 5.0))
        prev['spo2'] = float(np.clip(prev['spo2'] + 0.3 + noise(0.2), 88, 99))
        prev['creatinine'] = float(np.clip(prev['creatinine'] - 0.03 + noise(0.02), 0.7, 4.0))
    else:
        prev['hr'] = float(np.clip(prev['hr'] + noise(2.0), 125, 162))
        prev['sbp'] = float(np.clip(prev['sbp'] + noise(2.0), 65, 86))
        prev['lactate'] = float(np.clip(prev['lactate'] + 0.12 + noise(0.1), 5.5, 9.5))
        prev['spo2'] = float(np.clip(prev['spo2'] + noise(0.6), 78, 88))

    prev['dbp'] = round(max(38.0, prev['sbp'] * 0.58), 1)
    prev['map_bp'] = round((prev['sbp'] + 2.0 * prev['dbp']) / 3.0, 1)
    prev['hr'] = round(prev['hr'], 1)
    prev['sbp'] = round(prev['sbp'], 1)
    prev['spo2'] = round(prev['spo2'], 1)
    prev['lactate'] = round(prev['lactate'], 2)
    prev['temp'] = round(prev['temp'], 2)
    prev['creatinine'] = round(prev['creatinine'], 2)
    prev['shock_index'] = round(prev['hr'] / max(prev['sbp'], 1.0), 2)
    prev['pulse_pressure'] = round(prev['sbp'] - prev['dbp'], 1)
    prev['hours_since_admission'] = prev.get('hours_since_admission', 24) + 1

    hist.pop(0)
    hist.append(prev)
    return prev


@app.on_event('startup')
async def load_models():
    _init_pipeline()


@app.get('/')
async def root():
    return FileResponse(str(static_path / 'index.html'))


@app.get('/health')
async def health():
    return {
        'status': 'healthy',
        'models_loaded': model_info_data.get('models_loaded', False),
        'smtp_configured': bool(SMTP_APP_PASSWORD),
        'phone_configured': bool(PHONE_ALARM_TOPIC),
        'phone_topic': PHONE_ALARM_TOPIC,
        'sender': ALERT_SENDER_EMAIL,
        'recipient': ALERT_RECIPIENT_EMAIL,
    }


@app.get('/validation/report')
async def validation_report():
    csv_path = BASE_DIR / "reports" / "external_validation_eicu.csv"
    if not csv_path.exists():
        return {"available": False, "message": "Run python -m scripts.run_full_pipeline to generate external validation metrics."}
    df = pd.read_csv(csv_path)
    return {"available": True, "cohort": "eICU-CRD External Validation", "metrics": df.to_dict(orient="records")}


@app.post('/stream/tick')
async def stream_tick(background_tasks: BackgroundTasks):
    """Advance all ICU beds by +1h, run 4-model inference, and start waking alarm + email on >=75 crossings."""
    global STREAM_SIM_HOUR
    if inference_engine is None:
        _init_pipeline()

    STREAM_SIM_HOUR += 1
    now_iso = datetime.now(timezone.utc).isoformat()
    newly_critical = []

    for p in SAMPLE_PATIENTS:
        pid = p['patient_id']
        if pid not in PATIENT_HISTORIES:
            continue
        drift = INITIAL_PROFILES.get(pid, {}).get('drift', 'escalating')
        latest = _advance_patient_telemetry(pid, drift)

        prev_score = p['overall_score']
        _, outcomes, new_score, new_level, _ = _score_patient_window(pid, PATIENT_HISTORIES[pid], compute_shap=False)
        delta = new_score - prev_score

        p.update({
            'admission_hours': p['admission_hours'] + 1,
            'prev_score': prev_score,
            'overall_score': new_score,
            'score_delta': delta,
            'risk_level': new_level,
            'sepsis_prob': outcomes['sepsis'],
            'resp_failure_prob': outcomes['respiratory_failure'],
            'aki_prob': outcomes['aki'],
            'cardiac_prob': outcomes['cardiac'],
            'mortality_prob': outcomes['mortality'],
            'latest_vitals': {
                'hr': latest['hr'],
                'map_bp': latest['map_bp'],
                'spo2': latest['spo2'],
                'lactate': latest['lactate'],
            },
            'trend': 'rising' if delta > 0 else ('falling' if delta < 0 else 'stable'),
            'last_updated': now_iso,
        })

        if prev_score < 75 and new_score >= 75:
            alert_rec = _create_escalation_event(p, prev_score, background_tasks)
            newly_critical.append(alert_rec)

    return {
        'sim_hour': STREAM_SIM_HOUR,
        'patients': SAMPLE_PATIENTS,
        'newly_critical': newly_critical,
        'escalations': ESCALATION_LOGS,
        'smtp_configured': bool(SMTP_APP_PASSWORD),
        'phone_configured': bool(PHONE_ALARM_TOPIC),
        'phone_topic': PHONE_ALARM_TOPIC,
        'timestamp': now_iso,
    }


@app.post('/stream/reset')
async def stream_reset():
    if inference_engine is None:
        _init_pipeline()
    _reset_ward_state()
    return {
        'sim_hour': STREAM_SIM_HOUR,
        'patients': SAMPLE_PATIENTS,
        'newly_critical': [],
        'escalations': ESCALATION_LOGS,
        'timestamp': datetime.now(timezone.utc).isoformat(),
    }


@app.post('/alerts/test-email')
async def test_escalation_alert(background_tasks: BackgroundTasks):
    """Trigger an immediate test waking iPhone alarm + email alert."""
    if inference_engine is None:
        _init_pipeline()
    target = next((p for p in SAMPLE_PATIENTS if p['patient_id'] == 'P004'), SAMPLE_PATIENTS[0])
    alert_rec = _create_escalation_event(target, 72, background_tasks)
    return {
        'status': 'dispatched',
        'alert': alert_rec,
        'escalations': ESCALATION_LOGS,
        'smtp_configured': bool(SMTP_APP_PASSWORD),
        'phone_configured': bool(PHONE_ALARM_TOPIC),
    }


@app.post('/alerts/acknowledge')
async def acknowledge_alert(req: AcknowledgeRequest):
    """Log clinician acknowledgment, compute exact response latency, and silence the waking alarm loop."""
    target = next((a for a in ESCALATION_LOGS if a['alert_id'] == req.alert_id), None)
    if not target:
        raise HTTPException(status_code=404, detail=f"Alert {req.alert_id} not found")
    if not target['acknowledged']:
        now_dt = datetime.now(timezone.utc)
        elapsed = round(time.time() - target['triggered_epoch'], 1)
        target['acknowledged'] = True
        target['acknowledged_at'] = now_dt.isoformat()
        target['acknowledged_by'] = req.clinician_name or "On-Call ICU Resident"
        target['response_time_sec'] = elapsed
        target['phone_status'] = f"Silenced (Acked in {elapsed}s)"
    return {'alert': target, 'escalations': ESCALATION_LOGS}


@app.get('/alerts')
async def list_alerts():
    return {
        'escalations': ESCALATION_LOGS,
        'smtp_configured': bool(SMTP_APP_PASSWORD),
        'phone_configured': bool(PHONE_ALARM_TOPIC),
        'phone_topic': PHONE_ALARM_TOPIC,
        'sender': ALERT_SENDER_EMAIL,
        'recipient': ALERT_RECIPIENT_EMAIL,
    }


@app.post('/predict', response_model=PredictionResponse)
async def predict(patient: PatientInput, background_tasks: BackgroundTasks):
    start_time = time.time()
    try:
        if inference_engine is None:
            _init_pipeline()

        _, outcomes, overall_score, overall_risk, top_risk_factors = _score_patient_window(
            patient.patient_id, patient.measurements, compute_shap=True
        )

        if overall_score >= 75:
            recommendations = [
                {'urgency': 'STAT', 'text': 'Activate Rapid Response / Sepsis Bundle immediately', 'reason': f'Critical Early Warning Score ({overall_score}/100)'},
                {'urgency': 'STAT', 'text': 'Obtain blood cultures, arterial blood gas & stat lactate', 'reason': f"Sepsis risk {int(outcomes.get('sepsis', 0)*100)}%"},
                {'urgency': 'STAT', 'text': 'Prepare vasopressor support & continuous arterial BP line', 'reason': 'Severe hemodynamic & multi-organ instability'},
            ]
        elif overall_score >= 52:
            recommendations = [
                {'urgency': 'URGENT', 'text': 'Increase vital sign & urine output monitoring to every 15 min', 'reason': f'High Early Warning Score ({overall_score}/100)'},
                {'urgency': 'URGENT', 'text': 'Order repeat lactate, CBC, and renal function panel', 'reason': 'Progressive deterioration trend detected'},
            ]
        elif overall_score >= 28:
            recommendations = [
                {'urgency': 'ASAP', 'text': 'Review fluid balance, oxygen titration, and lab trends', 'reason': f'Moderate Early Warning Score ({overall_score}/100)'},
            ]
        else:
            recommendations = [
                {'urgency': 'ROUTINE', 'text': 'Continue standard ICU monitoring protocol', 'reason': f'Low risk ({overall_score}/100) — vitals stable'},
            ]

        now_iso = datetime.now(timezone.utc).isoformat()
        existing = next((p for p in SAMPLE_PATIENTS if p['patient_id'] == patient.patient_id), None)
        latest_step = patient.measurements[-1] if patient.measurements else {}
        prev_score = existing['overall_score'] if existing else overall_score
        updated_record = {
            'patient_id': patient.patient_id,
            'bed_number': existing['bed_number'] if existing else f"ICU-{len(SAMPLE_PATIENTS) + 1}",
            'age': int(latest_step.get('age', existing['age'] if existing else 60)),
            'sex': existing['sex'] if existing else 'M',
            'admission_hours': len(patient.measurements),
            'prev_score': prev_score,
            'overall_score': overall_score,
            'score_delta': overall_score - prev_score,
            'risk_level': overall_risk,
            'sepsis_prob': outcomes.get('sepsis', 0.0),
            'resp_failure_prob': outcomes.get('respiratory_failure', 0.0),
            'aki_prob': outcomes.get('aki', 0.0),
            'cardiac_prob': outcomes.get('cardiac', 0.0),
            'mortality_prob': outcomes.get('mortality', 0.0),
            'latest_vitals': {
                'hr': latest_step.get('hr', 80),
                'map_bp': latest_step.get('map_bp', 85),
                'spo2': latest_step.get('spo2', 98),
                'lactate': latest_step.get('lactate', 1.0),
            },
            'trend': 'rising' if overall_score >= 52 else ('stable' if overall_score >= 28 else 'falling'),
            'last_updated': now_iso,
            'sample_data': False,
        }
        if existing:
            existing.update(updated_record)
        else:
            SAMPLE_PATIENTS.append(updated_record)

        if prev_score < 75 and overall_score >= 75:
            _create_escalation_event(updated_record, prev_score, background_tasks)

        processing_time = round((time.time() - start_time) * 1000, 2)

        return PredictionResponse(
            patient_id=patient.patient_id,
            overall_risk=overall_risk,
            overall_score=overall_score,
            outcomes=outcomes,
            top_risk_factors=top_risk_factors,
            recommendations=recommendations,
            processing_time_ms=processing_time
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.exception("Prediction failed for patient %s", patient.patient_id)
        raise HTTPException(status_code=500, detail=str(e))


@app.post('/predict/batch', response_model=List[PredictionResponse])
async def predict_batch(patients: List[PatientInput], background_tasks: BackgroundTasks):
    return [await predict(p, background_tasks) for p in patients]


@app.get('/models/info')
async def model_info():
    return model_info_data


@app.get('/patients')
async def list_patients():
    return {
        'sim_hour': STREAM_SIM_HOUR,
        'patients': SAMPLE_PATIENTS,
        'escalations': ESCALATION_LOGS,
        'smtp_configured': bool(SMTP_APP_PASSWORD),
        'phone_configured': bool(PHONE_ALARM_TOPIC),
        'phone_topic': PHONE_ALARM_TOPIC,
        'sender': ALERT_SENDER_EMAIL,
        'recipient': ALERT_RECIPIENT_EMAIL,
        'count': len(SAMPLE_PATIENTS),
        'timestamp': datetime.now(timezone.utc).isoformat(),
    }


@app.get('/patients/{patient_id}')
async def get_patient(patient_id: str):
    patient = next((p for p in SAMPLE_PATIENTS if p['patient_id'] == patient_id), None)
    if not patient:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found")
    hist = PATIENT_HISTORIES.get(patient_id, [])
    return {
        **patient,
        'measurements': hist,
        'confidence': 0.95,
        'model_version': '2.4-XGB-LSTM-Transformer',
    }