"""
Phase 3 Model Evaluation Script
Reproduces model results on synthetic test set with bootstrap confidence intervals
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from sklearn.metrics import (
    roc_auc_score, average_precision_score, roc_curve,
    precision_recall_curve, brier_score_loss
)
try:
    from sklearn.calibration import calibration_curve
except ImportError:
    from sklearn.metrics import calibration_curve
import json
import pickle
import joblib
import logging
from tqdm import tqdm

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def bootstrap_ci(y_true, y_pred, metric_func, n_bootstrap=1000, ci=0.95, seed=42):
    """Compute bootstrap confidence intervals for a metric."""
    np.random.seed(seed)
    n_samples = len(y_true)
    scores = []

    for _ in range(n_bootstrap):
        indices = np.random.choice(n_samples, size=n_samples, replace=True)
        y_true_boot = y_true[indices]
        y_pred_boot = y_pred[indices]

        # Skip if bootstrap has only one class
        if len(np.unique(y_true_boot)) < 2:
            continue

        try:
            score = metric_func(y_true_boot, y_pred_boot)
            scores.append(score)
        except:
            continue

    scores = np.array(scores)
    alpha = 1 - ci
    lower = np.percentile(scores, alpha/2 * 100)
    upper = np.percentile(scores, (1 - alpha/2) * 100)

    return lower, upper

def find_optimal_threshold(y_true, y_pred):
    """Find optimal threshold using Youden's J statistic."""
    fpr, tpr, thresholds = roc_curve(y_true, y_pred)
    j_scores = tpr - fpr
    optimal_idx = np.argmax(j_scores)
    return thresholds[optimal_idx]

def calculate_metrics(y_true, y_pred, threshold=None):
    """Calculate comprehensive metrics."""
    if threshold is None:
        threshold = find_optimal_threshold(y_true, y_pred)

    y_binary = (y_pred >= threshold).astype(int)

    # Confusion matrix elements
    tp = np.sum((y_true == 1) & (y_binary == 1))
    tn = np.sum((y_true == 0) & (y_binary == 0))
    fp = np.sum((y_true == 0) & (y_binary == 1))
    fn = np.sum((y_true == 1) & (y_binary == 0))

    # Metrics
    sensitivity = tp / (tp + fn) if (tp + fn) > 0 else 0
    specificity = tn / (tn + fp) if (tn + fp) > 0 else 0
    ppv = tp / (tp + fp) if (tp + fp) > 0 else 0
    npv = tn / (tn + fn) if (tn + fn) > 0 else 0

    return {
        'threshold': threshold,
        'sensitivity': sensitivity,
        'specificity': specificity,
        'ppv': ppv,
        'npv': npv,
        'tp': tp, 'tn': tn, 'fp': fp, 'fn': fn
    }

def evaluate_model(model_name, y_true, y_pred, outcome_names):
    """Evaluate a single model on all outcomes."""
    results = []

    for i, outcome in enumerate(outcome_names):
        y_true_outcome = y_true[:, i]
        y_pred_outcome = y_pred[:, i]

        # Check if we have both classes
        if len(np.unique(y_true_outcome)) < 2:
            logger.warning(f"{model_name} - {outcome}: Only one class present in test set")
            continue

        # Primary metrics
        auroc = roc_auc_score(y_true_outcome, y_pred_outcome)
        auprc = average_precision_score(y_true_outcome, y_pred_outcome)

        # Bootstrap CIs
        auroc_ci = bootstrap_ci(y_true_outcome, y_pred_outcome, roc_auc_score, n_bootstrap=1000)
        auprc_ci = bootstrap_ci(y_true_outcome, y_pred_outcome, average_precision_score, n_bootstrap=1000)

        # Additional metrics
        prevalence = y_true_outcome.mean()
        n_test = len(y_true_outcome)

        # Threshold-dependent metrics
        threshold_metrics = calculate_metrics(y_true_outcome, y_pred_outcome)

        results.append({
            'model': model_name,
            'outcome': outcome,
            'auroc': auroc,
            'auroc_ci_low': auroc_ci[0],
            'auroc_ci_high': auroc_ci[1],
            'auprc': auprc,
            'auprc_ci_low': auprc_ci[0],
            'auprc_ci_high': auprc_ci[1],
            'prevalence': prevalence,
            'threshold': threshold_metrics['threshold'],
            'sensitivity': threshold_metrics['sensitivity'],
            'specificity': threshold_metrics['specificity'],
            'ppv': threshold_metrics['ppv'],
            'npv': threshold_metrics['npv'],
            'n_test': n_test,
            'tp': threshold_metrics['tp'],
            'tn': threshold_metrics['tn'],
            'fp': threshold_metrics['fp'],
            'fn': threshold_metrics['fn']
        })

        logger.info(f"{model_name} - {outcome}: AUROC={auroc:.4f} [{auroc_ci[0]:.4f}, {auroc_ci[1]:.4f}], "
                   f"AUPRC={auprc:.4f}, Prevalence={prevalence:.4f}")

    return results

def plot_roc_curves(y_true, predictions, outcome_idx, outcome_name, output_dir):
    """Plot ROC curves for all models for one outcome."""
    plt.figure(figsize=(8, 6))

    for model_name, y_pred in predictions.items():
        try:
            fpr, tpr, _ = roc_curve(y_true[:, outcome_idx], y_pred[:, outcome_idx])
            auc_val = roc_auc_score(y_true[:, outcome_idx], y_pred[:, outcome_idx])
            plt.plot(fpr, tpr, label=f'{model_name} (AUC={auc_val:.3f})', linewidth=2)
        except Exception as e:
            logger.warning(f"Error plotting ROC for {model_name} - {outcome_name}: {e}")

    plt.plot([0, 1], [0, 1], 'k--', alpha=0.5, label='Random')
    plt.xlabel('False Positive Rate', fontsize=12)
    plt.ylabel('True Positive Rate', fontsize=12)
    plt.title(f'ROC Curve - {outcome_name.replace("_", " ").title()}', fontsize=14, fontweight='bold')
    plt.legend(loc='lower right', fontsize=10)
    plt.grid(alpha=0.3)
    plt.tight_layout()

    output_path = output_dir / f'roc_curve_{outcome_name}.png'
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    logger.info(f"Saved ROC curve: {output_path}")

def plot_calibration_curve(y_true, y_pred, model_name, outcome_name, output_dir):
    """Plot calibration curve for a single model-outcome pair."""
    try:
        fig, ax = plt.subplots(figsize=(8, 6))

        # Calculate calibration curve
        prob_true, prob_pred = calibration_curve(y_true, y_pred, n_bins=10, strategy='uniform')

        # Plot
        ax.plot([0, 1], [0, 1], 'k--', label='Perfect Calibration', alpha=0.5)
        ax.plot(prob_pred, prob_true, 's-', label=f'{model_name}', linewidth=2, markersize=8)

        ax.set_xlabel('Mean Predicted Probability', fontsize=12)
        ax.set_ylabel('Fraction of Positives', fontsize=12)
        ax.set_title(f'Calibration Curve - {model_name}\n{outcome_name.replace("_", " ").title()}',
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', fontsize=10)
        ax.grid(alpha=0.3)
        ax.set_xlim([0, 1])
        ax.set_ylim([0, 1])

        plt.tight_layout()
        output_path = output_dir / f'calibration_{model_name.lower().replace(" ", "_").replace("-", "_")}_{outcome_name}.png'
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close()

    except Exception as e:
        logger.warning(f"Error plotting calibration for {model_name} - {outcome_name}: {e}")

def main():
    logger.info("="*80)
    logger.info("PHASE 3 MODEL EVALUATION - SYNTHETIC TEST SET")
    logger.info("="*80)

    # Paths
    base_dir = Path(__file__).parent.parent.parent
    data_dir = base_dir / 'data' / 'processed'
    model_dir = base_dir / 'models' / 'phase3'
    output_dir = base_dir / 'reports' / 'phase3'
    figures_dir = output_dir / 'figures'
    figures_dir.mkdir(parents=True, exist_ok=True)

    # Load test data
    logger.info("Loading test data...")
    X_test = np.load(data_dir / 'X_test.npy')
    y_test = np.load(data_dir / 'y_test.npy')

    with open(data_dir / 'feature_names.json') as f:
        feature_names = json.load(f)

    outcome_names = ['sepsis', 'respiratory_failure', 'aki', 'cardiac', 'mortality']

    logger.info(f"Test set: X_test {X_test.shape}, y_test {y_test.shape}")
    logger.info(f"Test set prevalences:")
    for i, outcome in enumerate(outcome_names):
        prev = y_test[:, i].mean()
        logger.info(f"  {outcome}: {prev:.4f} ({y_test[:, i].sum()}/{len(y_test)})")

    # Load models
    logger.info("\nLoading models...")
    X_test_flat = X_test.reshape(X_test.shape[0], -1)

    predictions = {}

    # 1. XGBoost
    logger.info("Loading XGBoost models...")
    xgb_preds = np.zeros((len(X_test), 5))
    for i, outcome in enumerate(outcome_names):
        model_path = model_dir / 'xgboost' / f'xgb_{outcome}.pkl'
        with open(model_path, 'rb') as f:
            model = pickle.load(f)
        xgb_preds[:, i] = model.predict_proba(X_test_flat)[:, 1]
    predictions['XGBoost'] = xgb_preds

    # 2. LSTM
    logger.info("Loading LSTM model...")
    import tensorflow as tf
    lstm_model = tf.keras.models.load_model(model_dir / 'lstm' / 'lstm_model.keras')
    predictions['LSTM'] = lstm_model.predict(X_test, verbose=0)

    # 3. Attention-LSTM
    logger.info("Loading Attention-LSTM model...")
    import sys
    sys.path.insert(0, str(base_dir))
    from scripts.phase3.model_builders import AttentionLayer

    attn_model = tf.keras.models.load_model(
        model_dir / 'attention' / 'attention_lstm_model.keras',
        custom_objects={'AttentionLayer': AttentionLayer}
    )
    predictions['Attention-LSTM'] = attn_model.predict(X_test, verbose=0)

    # 4. Ensemble
    logger.info("Loading Ensemble meta-learners...")
    ensemble_data = joblib.load(model_dir / 'ensemble' / 'meta_learners.pkl')
    meta_models = ensemble_data['models']

    # Create meta-features
    X_meta_test = np.hstack([predictions['XGBoost'], predictions['LSTM'], predictions['Attention-LSTM']])
    ensemble_preds = np.zeros((len(X_test), 5))
    for i, outcome in enumerate(outcome_names):
        meta_cols = [i, i + 5, i + 10]
        ensemble_preds[:, i] = meta_models[outcome].predict_proba(X_meta_test[:, meta_cols])[:, 1]
    predictions['Ensemble'] = ensemble_preds

    # Evaluate all models
    logger.info("\n" + "="*80)
    logger.info("EVALUATING MODELS ON TEST SET")
    logger.info("="*80)

    all_results = []
    for model_name in ['XGBoost', 'LSTM', 'Attention-LSTM', 'Ensemble']:
        logger.info(f"\n{model_name}:")
        results = evaluate_model(model_name, y_test, predictions[model_name], outcome_names)
        all_results.extend(results)

    # Save results
    results_df = pd.DataFrame(all_results)
    results_csv_path = output_dir / 'evaluation_results.csv'
    results_df.to_csv(results_csv_path, index=False)
    logger.info(f"\nSaved evaluation results: {results_csv_path}")

    # Generate plots
    logger.info("\n" + "="*80)
    logger.info("GENERATING PLOTS")
    logger.info("="*80)

    # ROC curves
    for i, outcome in enumerate(outcome_names):
        plot_roc_curves(y_test, predictions, i, outcome, figures_dir)

    # Calibration curves
    for model_name in ['XGBoost', 'LSTM', 'Attention-LSTM', 'Ensemble']:
        for i, outcome in enumerate(outcome_names):
            plot_calibration_curve(
                y_test[:, i],
                predictions[model_name][:, i],
                model_name,
                outcome,
                figures_dir
            )

    logger.info("\n" + "="*80)
    logger.info("EVALUATION COMPLETE")
    logger.info("="*80)
    logger.info(f"Results saved to: {results_csv_path}")
    logger.info(f"Figures saved to: {figures_dir}")

    # Print summary
    logger.info("\n" + "="*80)
    logger.info("SUMMARY - AVERAGE AUROC BY MODEL")
    logger.info("="*80)
    avg_auroc = results_df.groupby('model')['auroc'].mean().sort_values(ascending=False)
    for model, auroc in avg_auroc.items():
        logger.info(f"{model:20s}: {auroc:.4f}")

if __name__ == '__main__':
    main()
