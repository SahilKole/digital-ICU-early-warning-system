import os
import sys
import numpy as np
import json
import logging
from datetime import datetime

# Add project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from scripts.phase4.recommendation_engine import RecommendationEngine
from scripts.phase4.report_generator import PatientReportGenerator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def run_demo():
    logger.info("Starting ICU Deterioration Prediction System Demo...")
    
    # 1. Configuration (Dummy paths for demo structure)
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
    reports_dir = os.path.join(base_dir, 'reports', 'phase4')
    plots_dir = os.path.join(base_dir, 'plots', 'phase4')
    os.makedirs(reports_dir, exist_ok=True)
    os.makedirs(plots_dir, exist_ok=True)
    
    # 2 & 3. Load Models and Data (Mocked for script execution)
    logger.info("Loading Phase 3 models and test data...")
    # In reality: models = ModelLoader.load_all(...)
    # X_test = np.load('data/processed/X_test.npy')
    
    # Generate mock test data for 5 patients (24 timesteps, 77 features)
    num_patients = 5
    X_sample = np.random.randn(num_patients, 24, 77)
    
    # Outcomes names
    outcomes = ['sepsis', 'respiratory_failure', 'aki', 'cardiac', 'mortality']
    
    recommender = RecommendationEngine()
    reporter = PatientReportGenerator()
    
    summary_table = []

    for i in range(num_patients):
        patient_id = f"PATIENT_{1000 + i}"
        logger.info(f"\nProcessing {patient_id}...")
        
        # a, b. Inference (Mocked predictions)
        risk_scores = {outcome: np.random.uniform(0.1, 0.9) for outcome in outcomes}
        
        # Determine overall risk
        max_prob = max(risk_scores.values())
        if max_prob > 0.7: risk_level = 'CRITICAL'
        elif max_prob > 0.5: risk_level = 'HIGH'
        elif max_prob > 0.3: risk_level = 'MODERATE'
        else: risk_level = 'LOW'
        
        summary_table.append({'Patient ID': patient_id, 'Risk Level': risk_level, 'Max Prob': max_prob})
        
        # c. SHAP explanations (Mocked)
        top_features = [
            {'name': 'lactate', 'value': np.random.uniform(1.0, 5.0)},
            {'name': 'heart_rate', 'value': np.random.randint(60, 140)}
        ]
        
        # Generate dummy plots
        shap_plot_path = os.path.join(plots_dir, f'shap_{patient_id}.png')
        attention_plot_path = os.path.join(plots_dir, f'attention_{patient_id}.png')
        # open(shap_plot_path, 'a').close()  # create empty file for demo
        
        # e. Recommendations
        patient_values = {f['name']: f['value'] for f in top_features}
        recommendations = []
        for out, prob in risk_scores.items():
            if prob > 0.5:
                rec = recommender.get_recommendations(out, risk_level, top_features, patient_values)
                recommendations.append(rec)
        
        # f, g. Reports
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        json_report = reporter.generate_json_report(
            patient_id, timestamp, risk_scores, top_features, recommendations, "Ensemble Model V1"
        )
        json_path = os.path.join(reports_dir, f'{patient_id}_report.json')
        reporter.save_report(json_report, json_path, format='json')
        
        html_report = reporter.generate_html_report(
            patient_id, timestamp, risk_scores, top_features, recommendations, shap_plot_path, attention_plot_path
        )
        html_path = os.path.join(reports_dir, f'{patient_id}_report.html')
        reporter.save_report(html_report, html_path, format='html')
        
        # j. Alert
        alert = reporter.generate_alert_message(patient_id, risk_scores)
        logger.info(alert)
        
    logger.info("\n--- Demo Summary ---")
    logger.info(f"{'Patient ID':<15} | {'Risk Level':<10} | {'Max Probability'}")
    logger.info("-" * 45)
    for row in summary_table:
        logger.info(f"{row['Patient ID']:<15} | {row['Risk Level']:<10} | {row['Max Prob']:.2f}")

if __name__ == "__main__":
    run_demo()
