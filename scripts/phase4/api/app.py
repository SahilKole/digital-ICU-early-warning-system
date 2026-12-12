"""
Phase 4 - FastAPI Application
Provides REST API for ICU risk prediction with proper validation and error handling.

Endpoints:
- POST /predict: Single patient prediction
- POST /predict/batch: Batch predictions (max 100)
- GET /health: Health check
- GET /models/status: Model status information
"""
from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, validator
from typing import List, Dict, Any, Optional
import time
import sys
from pathlib import Path
import traceback

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from inference.model_loader import ModelLoader
from inference.data_processor import DataProcessor
from inference.inference_engine import InferenceEngine
from risk_scoring.risk_scorer import RiskScorer
from explainability.shap_explainer import SHAPExplainer
from clinical.recommendation_engine import RecommendationEngine
from reporting.report_generator import ReportGenerator

# Initialize FastAPI app
app = FastAPI(
    title="ICU Risk Prediction API",
    description="Real-time, explainable predictions for ICU patient deterioration",
    version="1.0.0"
)

# Global state
models_loaded = False
model_loader = None
data_processor = None
inference_engine = None
risk_scorer = None
shap_explainer = None
recommendation_engine = None
report_generator = None


# Pydantic models for request/response validation
class Measurement(BaseModel):
    """Single hourly measurement."""
    hr: Optional[float] = Field(None, ge=0, le=300, description="Heart rate (bpm)")
    sbp: Optional[float] = Field(None, ge=0, le=300, description="Systolic BP (mmHg)")
    dbp: Optional[float] = Field(None, ge=0, le=200, description="Diastolic BP (mmHg)")
    map_bp: Optional[float] = Field(None, ge=0, le=250, description="Mean arterial pressure (mmHg)")
    rr: Optional[float] = Field(None, ge=0, le=100, description="Respiratory rate (breaths/min)")
    temp: Optional[float] = Field(None, ge=30, le=45, description="Temperature (celsius)")
    spo2: Optional[float] = Field(None, ge=0, le=100, description="Oxygen saturation (%)")
    fio2: Optional[float] = Field(None, ge=0.21, le=1.0, description="FiO2 (fraction)")
    lactate: Optional[float] = Field(None, ge=0, le=20, description="Lactate (mmol/L)")
    creatinine: Optional[float] = Field(None, ge=0, le=15, description="Creatinine (mg/dL)")
    bun: Optional[float] = Field(None, ge=0, le=150, description="BUN (mg/dL)")
    ph: Optional[float] = Field(None, ge=6.5, le=8.0, description="pH")
    hemoglobin: Optional[float] = Field(None, ge=0, le=25, description="Hemoglobin (g/dL)")
    platelets: Optional[float] = Field(None, ge=0, le=1000, description="Platelets (K/uL)")
    wbc: Optional[float] = Field(None, ge=0, le=100, description="WBC (K/uL)")
    potassium: Optional[float] = Field(None, ge=0, le=10, description="Potassium (mmol/L)")
    sodium: Optional[float] = Field(None, ge=100, le=200, description="Sodium (mmol/L)")
    bilirubin: Optional[float] = Field(None, ge=0, le=50, description="Bilirubin (mg/dL)")
    alt: Optional[float] = Field(None, ge=0, le=5000, description="ALT (U/L)")
    ast: Optional[float] = Field(None, ge=0, le=5000, description="AST (U/L)")
    procalcitonin: Optional[float] = Field(None, ge=0, le=200, description="Procalcitonin (ng/mL)")


class PatientInput(BaseModel):
    """Patient input for prediction."""
    patient_id: str = Field(..., min_length=1, max_length=100, description="Patient identifier")
    measurements: List[Dict[str, float]] = Field(..., min_items=1, max_items=24, description="Hourly measurements (up to 24)")

    @validator('measurements')
    def validate_measurements_count(cls, v):
        if len(v) > 24:
            raise ValueError(f"measurements list has {len(v)} items, maximum is 24")
        return v


class PredictionResponse(BaseModel):
    """Prediction response."""
    patient_id: str
    overall_risk: str
    outcomes: Dict[str, float]
    top_risk_factors: List[Dict[str, Any]]
    recommendations: List[Dict[str, Any]]
    processing_time_ms: float


# API endpoints
@app.on_event("startup")
async def startup_event():
    """Load models on startup."""
    global models_loaded, model_loader, data_processor, inference_engine
    global risk_scorer, shap_explainer, recommendation_engine, report_generator

    try:
        print("Loading models...")
        model_loader = ModelLoader()
        loaded = model_loader.load_all()

        data_processor = DataProcessor(
            scaler=loaded['scaler'],
            feature_names=loaded['feature_names']
        )

        inference_engine = InferenceEngine(
            models=loaded['models'],
            outcome_names=loaded['outcome_names']
        )

        risk_scorer = RiskScorer()

        shap_explainer = SHAPExplainer(
            xgboost_models=loaded['models']['xgboost'],
            feature_names=loaded['feature_names']
        )

        recommendation_engine = RecommendationEngine()
        report_generator = ReportGenerator()

        models_loaded = True
        print("All models loaded successfully")

    except Exception as e:
        print(f"Error loading models: {str(e)}")
        traceback.print_exc()
        models_loaded = False


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy" if models_loaded else "unhealthy",
        "models_loaded": models_loaded,
        "timestamp": time.time()
    }


@app.get("/models/status")
async def models_status():
    """Get model status information."""
    if not models_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Models not loaded"
        )

    return model_loader.get_model_info()


@app.post("/predict", response_model=PredictionResponse)
async def predict(patient_input: PatientInput):
    """
    Predict risk for a single patient.

    Returns 422 for invalid input, 503 if models not loaded.
    """
    if not models_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Models not loaded. Service unavailable."
        )

    start_time = time.time()

    try:
        # Process input
        X, validation_info = data_processor.validate_and_process(patient_input.measurements)

        # Run inference
        predictions = inference_engine.predict_ensemble(X)

        # Compute risks
        risks = risk_scorer.compute_all_risks(predictions)
        overall_score, overall_level = risk_scorer.compute_overall_risk(predictions)

        # Get risk factors (SHAP explanations)
        X_flat = X.reshape(1, -1)
        shap_explanations = shap_explainer.explain_all_outcomes(X_flat, top_k=5, verify_sum=False)

        top_risk_factors = []
        risk_factors_by_outcome = {}
        for outcome, expl in shap_explanations.items():
            if 'top_features' in expl:
                risk_factors_by_outcome[outcome] = expl['top_features']
                for feat in expl['top_features'][:3]:  # Top 3 per outcome
                    top_risk_factors.append({
                        'outcome': outcome,
                        'feature': feat['feature'],
                        'value': feat['feature_value'],
                        'impact': feat['direction']
                    })

        # Generate recommendations
        recommendations = recommendation_engine.generate_recommendations(
            risks, risk_factors_by_outcome
        )

        processing_time_ms = (time.time() - start_time) * 1000

        return PredictionResponse(
            patient_id=patient_input.patient_id,
            overall_risk=overall_level,
            outcomes=predictions,
            top_risk_factors=top_risk_factors[:10],  # Limit to top 10
            recommendations=recommendations,
            processing_time_ms=processing_time_ms
        )

    except ValueError as e:
        # Input validation errors
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        # Internal errors
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction failed: {str(e)}"
        )


@app.post("/predict/batch")
async def predict_batch(patient_inputs: List[PatientInput]):
    """
    Predict risk for multiple patients (max 100).

    Returns 422 for invalid input, 503 if models not loaded.
    """
    if not models_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Models not loaded. Service unavailable."
        )

    if len(patient_inputs) > 100:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Batch size {len(patient_inputs)} exceeds maximum of 100"
        )

    results = []
    errors = []

    for i, patient_input in enumerate(patient_inputs):
        try:
            result = await predict(patient_input)
            results.append(result)
        except HTTPException as e:
            errors.append({
                "patient_id": patient_input.patient_id,
                "index": i,
                "error": e.detail
            })

    return {
        "results": results,
        "errors": errors,
        "total_processed": len(results),
        "total_errors": len(errors)
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
