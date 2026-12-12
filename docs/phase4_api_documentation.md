# Phase 4 API Documentation

## Overview
The ICU Risk Prediction API provides real-time, explainable predictions for patient deterioration in the intensive care unit. It utilizes a suite of Phase 3 machine learning models to forecast outcomes including sepsis, respiratory failure, AKI, cardiac events, and mortality.

**Base URL**: `http://localhost:8000`

---

## Endpoints

### 1. Health Check
`GET /health`
Returns the operational status of the API and model loading state.

**Response Example:**
```json
{
  "status": "healthy",
  "models_loaded": true
}
```

### 2. Single Patient Prediction
`POST /predict`
Submit patient data for risk prediction.

**Request Schema:**
```json
{
  "patient_id": "12345",
  "measurements": [
    {
      "lactate": 2.1,
      "heart_rate": 95,
      "...": "up to 77 features"
    }
  ] // Must contain exactly 24 dictionaries (time steps)
}
```

**Response Schema:**
```json
{
  "patient_id": "12345",
  "overall_risk": "HIGH",
  "outcomes": {
    "sepsis": 0.85,
    "respiratory_failure": 0.22,
    "aki": 0.15,
    "cardiac": 0.05,
    "mortality": 0.30
  },
  "top_risk_factors": [{"name": "lactate", "value": 2.1}],
  "recommendations": [],
  "processing_time_ms": 145.2
}
```

### 3. Batch Prediction
`POST /predict/batch`
Process multiple patients in a single request.

**Request**: Array of `PatientInput` objects.
**Response**: Array of `PredictionResponse` objects.

### 4. Model Information
`GET /models/info`
Retrieve details about the currently loaded predictive models.

**Response Example:**
```json
{
  "models_loaded": true,
  "feature_count": 77,
  "outcome_names": ["sepsis", "respiratory_failure", "aki", "cardiac", "mortality"]
}
```

---

## Error Codes
- **400 Bad Request**: Invalid input formatting or incorrect sequence length (e.g., measurements list != 24).
- **500 Internal Server Error**: Model inference failure or server configuration error.

## Rate Limits
- Standard configuration permits 100 requests per minute per IP.

## Deployment
To launch the development server, run:
```bash
uvicorn scripts.phase4.api_app:app --host 0.0.0.0 --port 8000 --reload
```
