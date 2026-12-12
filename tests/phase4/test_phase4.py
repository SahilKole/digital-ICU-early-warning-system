"""
Phase 4 - Pytest Test Suite
Tests all Phase 4 modules including SHAP sum verification, input validation, and API errors.
"""
import pytest
import numpy as np
import sys
from pathlib import Path

# Add project path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from scripts.phase4.inference.model_loader import ModelLoader
from scripts.phase4.inference.data_processor import DataProcessor
from scripts.phase4.inference.inference_engine import InferenceEngine
from scripts.phase4.risk_scoring.risk_scorer import RiskScorer
from scripts.phase4.risk_scoring.trend_analyzer import TrendAnalyzer
from scripts.phase4.explainability.shap_explainer import SHAPExplainer
from scripts.phase4.clinical.recommendation_engine import RecommendationEngine
from scripts.phase4.reporting.report_generator import ReportGenerator


# Fixtures
@pytest.fixture(scope="module")
def loaded_models():
    """Load models once for all tests."""
    loader = ModelLoader()
    return loader.load_all()


@pytest.fixture(scope="module")
def data_processor(loaded_models):
    """Create data processor."""
    return DataProcessor(
        scaler=loaded_models['scaler'],
        feature_names=loaded_models['feature_names']
    )


@pytest.fixture
def sample_measurements():
    """Sample valid measurements."""
    return [
        {
            'hr': 90, 'sbp': 120, 'dbp': 80, 'map_bp': 93,
            'rr': 16, 'temp': 37.0, 'spo2': 98, 'fio2': 0.21,
            'lactate': 1.5, 'creatinine': 1.0, 'bun': 20, 'ph': 7.4
        }
        for _ in range(24)
    ]


# Test Model Loader
def test_model_loader_loads_all_models(loaded_models):
    """Test that all models are loaded."""
    assert loaded_models is not None
    assert 'models' in loaded_models
    assert 'xgboost' in loaded_models['models']
    assert 'lstm' in loaded_models['models']
    assert 'attention' in loaded_models['models']
    assert loaded_models['scaler'] is not None
    assert len(loaded_models['feature_names']) == 77


def test_model_loader_missing_file_error():
    """Test that missing file raises clear error."""
    loader = ModelLoader(base_dir=Path("/nonexistent"))
    with pytest.raises(FileNotFoundError) as exc_info:
        loader.load_all()
    assert "not found" in str(exc_info.value).lower()


# Test Data Processor
def test_data_processor_valid_input(data_processor, sample_measurements):
    """Test processing valid input."""
    X, info = data_processor.validate_and_process(sample_measurements)
    assert X.shape == (1, 24, 77)
    assert info['original_length'] == 24


def test_data_processor_zero_padding(data_processor, sample_measurements):
    """Test zero-padding for short sequences."""
    short_measurements = sample_measurements[:6]
    X, info = data_processor.validate_and_process(short_measurements)
    assert X.shape == (1, 24, 77)
    assert len(info['applied_rules']) > 0
    assert 'Zero-padding' in info['applied_rules'][0]


def test_data_processor_rejects_out_of_range(data_processor, sample_measurements):
    """Test that out-of-range values are rejected."""
    bad_measurements = sample_measurements.copy()
    bad_measurements[0] = bad_measurements[0].copy()
    bad_measurements[0]['hr'] = 500  # Invalid

    with pytest.raises(ValueError) as exc_info:
        data_processor.validate_and_process(bad_measurements)
    assert 'outside valid range' in str(exc_info.value)


def test_data_processor_rejects_missing_features(data_processor):
    """Test that missing required features are rejected."""
    incomplete = [{'hr': 80}]  # Missing required features

    with pytest.raises(ValueError) as exc_info:
        data_processor.validate_and_process(incomplete)
    assert 'Missing required features' in str(exc_info.value)


def test_data_processor_rejects_too_many_rows(data_processor, sample_measurements):
    """Test that >24 rows are rejected."""
    too_many = sample_measurements + sample_measurements[:5]

    with pytest.raises(ValueError) as exc_info:
        data_processor.validate_and_process(too_many)
    assert 'maximum is 24' in str(exc_info.value)


# Test Inference Engine
def test_inference_engine_predictions(loaded_models, data_processor, sample_measurements):
    """Test that inference engine returns predictions."""
    engine = InferenceEngine(
        models=loaded_models['models'],
        outcome_names=loaded_models['outcome_names']
    )

    X, _ = data_processor.validate_and_process(sample_measurements)
    predictions = engine.predict_ensemble(X)

    assert len(predictions) == 5
    assert all(0 <= p <= 1 for p in predictions.values())


# Test Risk Scorer
def test_risk_scorer_thresholds():
    """Test risk score thresholds."""
    scorer = RiskScorer()

    assert scorer.score_to_level(85) == 'CRITICAL'
    assert scorer.score_to_level(65) == 'HIGH'
    assert scorer.score_to_level(45) == 'MODERATE'
    assert scorer.score_to_level(25) == 'LOW'


def test_risk_scorer_probability_to_score():
    """Test probability to score conversion."""
    scorer = RiskScorer()

    assert scorer.probability_to_score(0.0) == 0
    assert scorer.probability_to_score(0.5) == 50
    assert scorer.probability_to_score(1.0) == 100


# Test Trend Analyzer
def test_trend_analyzer_increasing_trend():
    """Test detection of increasing trend."""
    analyzer = TrendAnalyzer()
    scores = [20, 25, 32, 40, 50]

    trend = analyzer.analyze_trend(scores, 'sepsis')
    assert trend['trend_direction'] == 'increasing'
    assert trend['rate_of_change'] > 0
    assert 'extrapolation' in trend['extrapolation_note'].lower()


def test_trend_analyzer_extrapolation_label():
    """Test that extrapolations are labeled as such, not forecasts."""
    analyzer = TrendAnalyzer()
    scores = [20, 30, 40]

    trend = analyzer.analyze_trend(scores, 'sepsis')
    note = trend['extrapolation_note'].lower()
    assert 'extrapolation' in note
    assert 'not' in note and 'forecast' in note


# Test SHAP Explainer
def test_shap_explainer_sum_verification(loaded_models, data_processor, sample_measurements):
    """Test that SHAP values sum to model output within tolerance."""
    explainer = SHAPExplainer(
        xgboost_models=loaded_models['models']['xgboost'],
        feature_names=loaded_models['feature_names']
    )

    X, _ = data_processor.validate_and_process(sample_measurements)
    X_flat = X.reshape(1, -1)

    explanation = explainer.explain(X_flat, 'sepsis', verify_sum=True)

    assert explanation['verification']['verified'] == True
    assert explanation['verification']['error'] < explanation['verification']['tolerance']


def test_shap_explainer_returns_top_features(loaded_models, data_processor, sample_measurements):
    """Test that SHAP returns top features."""
    explainer = SHAPExplainer(
        xgboost_models=loaded_models['models']['xgboost'],
        feature_names=loaded_models['feature_names']
    )

    X, _ = data_processor.validate_and_process(sample_measurements)
    X_flat = X.reshape(1, -1)

    explanation = explainer.explain(X_flat, 'sepsis', top_k=5, verify_sum=False)

    assert len(explanation['top_features']) == 5
    assert all('feature' in f for f in explanation['top_features'])
    assert all('direction' in f for f in explanation['top_features'])


# Test Recommendation Engine
def test_recommendation_engine_includes_disclaimer():
    """Test that all recommendations include review disclaimer."""
    engine = RecommendationEngine()

    risks = {
        'sepsis': {'score': 75, 'level': 'HIGH', 'probability': 0.75}
    }

    recommendations = engine.generate_recommendations(risks, {})

    assert len(recommendations) > 0
    for rec in recommendations:
        assert 'disclaimer' in rec
        assert 'Decision support only' in rec['disclaimer']
        assert 'Requires clinician review' in rec['disclaimer']


def test_recommendation_engine_includes_guideline_citations():
    """Test that recommendations include guideline citations."""
    engine = RecommendationEngine()

    risks = {
        'sepsis': {'score': 85, 'level': 'CRITICAL', 'probability': 0.85}
    }

    recommendations = engine.generate_recommendations(risks, {})

    assert len(recommendations) > 0
    for rec in recommendations:
        assert 'guideline' in rec
        assert len(rec['guideline']) > 0


def test_recommendation_engine_no_drug_doses():
    """Test that recommendations don't include drug doses."""
    engine = RecommendationEngine()

    risks = {
        'sepsis': {'score': 95, 'level': 'CRITICAL', 'probability': 0.95}
    }

    recommendations = engine.generate_recommendations(risks, {})

    # Check that no recommendations contain dose patterns
    dose_patterns = ['mg', 'mcg', 'units', 'ml/hr', 'dose']
    for rec in recommendations:
        action = rec['action'].lower()
        # Allow "dose" in "dosing" context but not specific doses
        if 'dosing' not in action:
            assert not any(pattern in action for pattern in dose_patterns[:-1])


# Test Report Generator
def test_report_generator_json_format():
    """Test JSON report generation."""
    generator = ReportGenerator()

    predictions = {'sepsis': 0.5}
    risks = {'sepsis': {'score': 50, 'level': 'MODERATE', 'probability': 0.5}}

    report = generator.generate_json_report(
        patient_id='TEST',
        predictions=predictions,
        risks=risks,
        risk_factors={},
        recommendations=[],
        processing_time_ms=100.0
    )

    assert report['patient_id'] == 'TEST'
    assert 'timestamp' in report
    assert 'predictions' in report
    assert 'risks' in report


def test_report_generator_html_format():
    """Test HTML report generation."""
    generator = ReportGenerator()

    predictions = {'sepsis': 0.5}
    risks = {'sepsis': {'score': 50, 'level': 'MODERATE', 'probability': 0.5}}

    html = generator.generate_html_report(
        patient_id='TEST',
        predictions=predictions,
        risks=risks,
        risk_factors={},
        recommendations=[],
        processing_time_ms=100.0
    )

    assert '<!DOCTYPE html>' in html
    assert 'TEST' in html


if __name__ == '__main__':
    # Run tests
    pytest.main([__file__, '-v', '--tb=short'])


# ===== New Tests for GET Endpoints =====

def test_get_patients_endpoint():
    '''Test GET /patients endpoint returns list of patients.'''
    from scripts.phase4.api_app import app
    from fastapi.testclient import TestClient

    client = TestClient(app)
    response = client.get('/patients')

    assert response.status_code == 200
    data = response.json()
    assert 'patients' in data
    assert 'count' in data
    assert 'sample_data' in data
    assert data['sample_data'] is True
    assert len(data['patients']) > 0

    # Check first patient has required fields
    patient = data['patients'][0]
    assert 'patient_id' in patient
    assert 'bed_number' in patient
    assert 'overall_score' in patient
    assert 'risk_level' in patient
    assert 'sepsis_prob' in patient
    assert 'resp_failure_prob' in patient
    assert 'aki_prob' in patient
    assert 'cardiac_prob' in patient
    assert 'mortality_prob' in patient


def test_get_patient_by_id_found():
    '''Test GET /patients/{id} endpoint returns patient details.'''
    from scripts.phase4.api_app import app
    from fastapi.testclient import TestClient

    client = TestClient(app)
    response = client.get('/patients/P001')

    assert response.status_code == 200
    data = response.json()
    assert data['patient_id'] == 'P001'
    assert 'confidence' in data
    assert 'model_version' in data
    assert 'outcomes' in data
    assert 'top_risk_factors' in data
    assert 'recommendations' in data
    assert data['sample_data'] is True

    # Check outcomes structure
    assert 'sepsis' in data['outcomes']
    assert 'respiratory_failure' in data['outcomes']
    assert 'aki' in data['outcomes']
    assert 'cardiac' in data['outcomes']
    assert 'mortality' in data['outcomes']


def test_get_patient_by_id_not_found():
    '''Test GET /patients/{id} endpoint returns 404 for unknown patient.'''
    from scripts.phase4.api_app import app
    from fastapi.testclient import TestClient

    client = TestClient(app)
    response = client.get('/patients/UNKNOWN999')

    assert response.status_code == 404
    data = response.json()
    assert 'detail' in data
    assert 'UNKNOWN999' in data['detail']
