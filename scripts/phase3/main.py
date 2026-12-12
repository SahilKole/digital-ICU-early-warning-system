import argparse
import sys
import time
import json
from pathlib import Path

# Add project root to path if needed to allow imports
sys.path.append(str(Path(__file__).parent.parent.parent))

from scripts.phase3.utils import (set_random_seeds, load_config, load_phase2_data, 
                                 validate_data, create_output_dirs, setup_logging)
from scripts.phase3.training_pipeline import Phase3Pipeline
from scripts.phase3.evaluation import ModelEvaluator

def main():
    parser = argparse.ArgumentParser(description='Phase 3: Model Development Pipeline')
    parser.add_argument('--config', type=str, default='config/config_phase3.yaml',
                        help='Path to configuration file')
    args = parser.parse_args()

    # Load configuration
    print(f"Loading config from {args.config}...")
    config = load_config(args.config)
    
    # Setup directories and logging
    create_output_dirs(config)
    logger = setup_logging(config['output']['log_dir'])
    
    logger.info("Starting Phase 3 Pipeline")
    start_time = time.time()
    
    # Setup random seeds
    set_random_seeds(config['project'].get('random_seed', 42))
    
    # Load and validate data
    logger.info("Loading Phase 2 data...")
    data = load_phase2_data(config)
    validate_data(data)
    
    # Initialize and run training pipeline
    pipeline = Phase3Pipeline(config)
    pipeline.train_all(data)
    
    # Initialize evaluator
    evaluator = ModelEvaluator(
        outcome_names=config['data']['outcome_names'],
        plot_dir=config['output']['plot_dir'],
        report_dir=config['output']['report_dir']
    )
    
    # Extract test predictions for evaluation
    test_preds = {
        'XGBoost': pipeline.predictions['XGBoost']['test'],
        'LSTM': pipeline.predictions['LSTM']['test'],
        'Attention-LSTM': pipeline.predictions['Attention-LSTM']['test'],
        'Ensemble': pipeline.predictions['Ensemble']['test']
    }
    
    logger.info("Evaluating models on test set...")
    results_df = evaluator.evaluate_all(data['y_test'], test_preds)
    
    logger.info("Generating plots and reports...")
    
    # Generate ROC curves
    for i, outcome in enumerate(config['data']['outcome_names']):
        evaluator.plot_roc_curves(data['y_test'], test_preds, i, outcome)
        
    # Generate confusion matrices for best performing models (e.g. ensemble)
    for i, outcome in enumerate(config['data']['outcome_names']):
        row = results_df[(results_df['model'] == 'Ensemble') & (results_df['outcome'] == outcome)]
        if not row.empty:
            threshold = row.iloc[0]['optimal_threshold']
            evaluator.plot_confusion_matrices(
                data['y_test'][:, i], test_preds['Ensemble'][:, i], threshold, outcome, 'Ensemble'
            )
            
    # Plot training histories
    if pipeline.lstm_model.history:
        evaluator.plot_training_history(pipeline.lstm_model.history, 'LSTM')
    if pipeline.attn_model.history:
        evaluator.plot_training_history(pipeline.attn_model.history, 'Attention-LSTM')
        
    # Plot feature importances
    feature_importances = pipeline.xgb_model.get_feature_importance()
    feature_names = data.get('feature_names', [f'f_{i}' for i in range(config['data']['n_features'])])
    evaluator.plot_feature_importance(feature_importances, feature_names)
    
    # Generate final report
    evaluator.generate_report(results_df, pipeline.ensemble.weights)
    
    # Print summary to console
    logger.info("\n=== Final Model Performance (AUC) ===")
    try:
        pivot = results_df.pivot(index='outcome', columns='model', values='auc')
        logger.info(f"\n{pivot.to_string()}")
    except Exception as e:
        logger.info("Could not print summary table.")
        
    end_time = time.time()
    total_time = end_time - start_time
    logger.info(f"Phase 3 Pipeline completed in {total_time:.2f} seconds.")
    
if __name__ == '__main__':
    main()
