# Digital ICU Early Warning & Clinical Decision Support System

An AI-powered Digital ICU Early Patient Deterioration Prediction and Clinical Decision Support System built with Python, FastAPI, PostgreSQL, and SHAP. It analyzes 24-hour physiological time-series windows (77–79 clinical features) to predict early risk for **Sepsis, Respiratory Failure, Acute Kidney Injury (AKI), Cardiac Events, and Mortality**.

## Features
- **Multi-Target Risk Inference:** Real-time clinical risk prediction served via FastAPI (`scripts/phase4/api_app.py`).
- **Explainable AI (SHAP):** Highlights the top physiological drivers (e.g., `map_bp`, `fio2`, lactate, heart rate) behind each patient's risk score.
- **What-If Clinical Simulator:** Interactive intervention sliders (`predict.html`) allowing clinicians to simulate vitals adjustments and observe updated risk scores.
- **Live Bedside Streaming Mode:** Real-time simulated patient vitals feed on the dashboard (`index.html`).
- **Automated Critical Alerts (Score ≥ 75):** Multi-channel alert escalation via SMTP Email and `ntfy` mobile push notifications.

## Tech Stack
- **Backend & ML:** Python, FastAPI, Uvicorn, Scikit-Learn / XGBoost, SHAP, Pandas, NumPy
- **Database:** PostgreSQL
- **Frontend:** HTML5, CSS3, JavaScript (`index.html`, `predict.html`)
- **Alerting:** SMTP Email, `ntfy`

## Setup & Run Locally
1. Clone the repository and create a virtual environment:
   ```powershell
   git clone [https://github.com/SahilKole/digital-ICU-early-warning-system.git](https://github.com/SahilKole/digital-ICU-early-warning-system.git)
   cd digital-ICU-early-warning-system
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt