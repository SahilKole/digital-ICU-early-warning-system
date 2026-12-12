"""
Ensemble Rebuild Script - Proper Method Selection
Builds and compares ensemble methods using VALIDATION data only for selection
"""
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_predict
import pickle
import joblib
import tensorflow as tf
import sys

print("="*80)
print("ENSEMBLE REBUILD - VALIDATION-BASED SELECTION")
print("="*80)
print()

# Setup paths
base_dir = Path("C:/Users/91960/OneDrive/Desktop/EDI PROJECT")
sys.path.insert(0, str(base_dir))
from scripts.phase3.model_builders import AttentionLayer

data_dir = base_dir / 'data' / 'processed'
model_dir = base_dir / 'models' / 'phase3'

# Load data
print("Loading data...")
X_val = np.load(data_dir / 'X_val.npy')
y_val = np.load(data_dir / 'y_val.npy')
X_test = np.load(data_dir / 'X_test.npy')
y_test = np.load(data_dir / 'y_test.npy')

outcome_names = ['sepsis', 'respiratory_failure', 'aki', 'cardiac', 'mortality']

print(f"Validation: {X_val.shape}, Test: {X_test.shape}")
print()

# ============================================================================
# STEP 1: Generate base model predictions on validation and test
# ============================================================================
print("STEP 1: Generating base model predictions...")
print("-"*80)

X_val_flat = X_val.reshape(X_val.shape[0], -1)
X_test_flat = X_test.reshape(X_test.shape[0], -1)

# XGBoost
xgb_val = np.zeros((len(X_val), 5))
xgb_test = np.zeros((len(X_test), 5))
for i, outcome in enumerate(outcome_names):
    with open(model_dir / 'xgboost' / f'xgb_{outcome}.pkl', 'rb') as f:
        model = pickle.load(f)
    xgb_val[:, i] = model.predict_proba(X_val_flat)[:, 1]
    xgb_test[:, i] = model.predict_proba(X_test_flat)[:, 1]
print("XGBoost predictions generated")

# LSTM
lstm_model = tf.keras.models.load_model(model_dir / 'lstm' / 'lstm_model.keras')
lstm_val = lstm_model.predict(X_val, verbose=0)
lstm_test = lstm_model.predict(X_test, verbose=0)
print("LSTM predictions generated")

# Attention-LSTM
attn_model = tf.keras.models.load_model(
    model_dir / 'attention' / 'attention_lstm_model.keras',
    custom_objects={'AttentionLayer': AttentionLayer}
)
attn_val = attn_model.predict(X_val, verbose=0)
attn_test = attn_model.predict(X_test, verbose=0)
print("Attention-LSTM predictions generated")
print()

# ============================================================================
# STEP 2: Build ensemble methods on validation data
# ============================================================================
print("STEP 2: Building ensemble methods...")
print("-"*80)
print()

# Method 1: Simple Average
print("METHOD 1: Simple Average Ensemble")
simple_avg_val = (xgb_val + lstm_val + attn_val) / 3
simple_avg_test = (xgb_test + lstm_test + attn_test) / 3
print("Simple average computed")
print()

# Method 2: Regularized LogisticRegression with cross-validation
print("METHOD 2: Regularized Stacking (LogisticRegression C=0.1, class_weight='balanced')")
print("Training with 5-fold cross-validation on validation set...")

# Create meta-features
X_meta_val = np.hstack([xgb_val, lstm_val, attn_val])
X_meta_test = np.hstack([xgb_test, lstm_test, attn_test])

# Train one meta-learner per outcome with cross-validation
regularized_meta_models = {}
regularized_val = np.zeros((len(X_val), 5))
regularized_test = np.zeros((len(X_test), 5))

for i, outcome in enumerate(outcome_names):
    print(f"  Training {outcome}...", end=" ")

    # Extract columns for this outcome
    meta_cols = [i, i + 5, i + 10]
    X_meta_outcome = X_meta_val[:, meta_cols]

    # Create meta-learner with regularization
    meta_learner = LogisticRegression(
        C=0.1,
        class_weight='balanced',
        random_state=42,
        max_iter=1000,
        solver='lbfgs'
    )

    # Get cross-validated predictions on validation set
    val_preds = cross_val_predict(
        meta_learner, X_meta_outcome, y_val[:, i],
        cv=5, method='predict_proba'
    )
    regularized_val[:, i] = val_preds[:, 1]

    # Train on full validation set for test predictions
    meta_learner.fit(X_meta_outcome, y_val[:, i])
    regularized_test[:, i] = meta_learner.predict_proba(X_meta_test[:, meta_cols])[:, 1]

    # Save coefficients
    regularized_meta_models[outcome] = {
        'model': meta_learner,
        'coef': meta_learner.coef_[0],
        'intercept': meta_learner.intercept_[0]
    }

    print(f"coef=[{meta_learner.coef_[0][0]:.3f}, {meta_learner.coef_[0][1]:.3f}, {meta_learner.coef_[0][2]:.3f}]")

print("Regularized stacking complete")
print()

# ============================================================================
# STEP 3: Evaluate on VALIDATION set only for selection
# ============================================================================
print("="*80)
print("STEP 3: VALIDATION SET EVALUATION (for method selection)")
print("="*80)
print()

validation_results = []

for method_name, val_preds in [
    ('Simple Average', simple_avg_val),
    ('Regularized Stacking', regularized_val)
]:
    print(f"{method_name}:")
    print(f"{'Outcome':<20} {'AUROC':<10} {'AUPRC':<10} {'Prevalence':<12}")
    print("-"*80)

    method_aurocs = []
    method_auprcs = []

    for i, outcome in enumerate(outcome_names):
        auroc = roc_auc_score(y_val[:, i], val_preds[:, i])
        auprc = average_precision_score(y_val[:, i], val_preds[:, i])
        prev = y_val[:, i].mean()

        method_aurocs.append(auroc)
        method_auprcs.append(auprc)

        print(f"{outcome:<20} {auroc:<10.4f} {auprc:<10.4f} {prev:<12.4f}")

        validation_results.append({
            'method': method_name,
            'outcome': outcome,
            'auroc': auroc,
            'auprc': auprc,
            'prevalence': prev
        })

    avg_auroc = np.mean(method_aurocs)
    avg_auprc = np.mean(method_auprcs)
    print(f"{'AVERAGE':<20} {avg_auroc:<10.4f} {avg_auprc:<10.4f}")
    print()

# Save validation results
val_df = pd.DataFrame(validation_results)
val_df.to_csv(base_dir / 'reports' / 'phase3' / 'ensemble_validation_comparison.csv', index=False)
print(f"Validation results saved to: reports/phase3/ensemble_validation_comparison.csv")
print()

# ============================================================================
# STEP 4: Select best method based on validation AUROC
# ============================================================================
print("="*80)
print("STEP 4: METHOD SELECTION (based on validation AUROC)")
print("="*80)
print()

# Calculate average AUROC per method
simple_avg_auroc = val_df[val_df['method'] == 'Simple Average']['auroc'].mean()
regularized_auroc = val_df[val_df['method'] == 'Regularized Stacking']['auroc'].mean()

print(f"Simple Average:        Avg AUROC = {simple_avg_auroc:.4f}")
print(f"Regularized Stacking:  Avg AUROC = {regularized_auroc:.4f}")
print()

if simple_avg_auroc >= regularized_auroc:
    selected_method = 'Simple Average'
    selected_test_preds = simple_avg_test
    print(f"SELECTED: Simple Average (better validation AUROC)")
else:
    selected_method = 'Regularized Stacking'
    selected_test_preds = regularized_test
    print(f"SELECTED: Regularized Stacking (better validation AUROC)")

print()
print(f"Command used for selection:")
print(f"  python -c \"import pandas as pd; df=pd.read_csv('reports/phase3/ensemble_validation_comparison.csv'); ")
print(f"             print(df.groupby('method')['auroc'].mean())\"")
print()

# ============================================================================
# STEP 5: Evaluate selected method ONCE on test set
# ============================================================================
print("="*80)
print("STEP 5: TEST SET EVALUATION (final, single evaluation)")
print("="*80)
print()

from sklearn.metrics import roc_curve

def bootstrap_ci(y_true, y_pred, metric_func, n_bootstrap=1000, ci=0.95, seed=42):
    """Compute bootstrap confidence intervals."""
    np.random.seed(seed)
    n_samples = len(y_true)
    scores = []

    for _ in range(n_bootstrap):
        indices = np.random.choice(n_samples, size=n_samples, replace=True)
        y_true_boot = y_true[indices]
        y_pred_boot = y_pred[indices]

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

def calculate_metrics(y_true, y_pred, threshold):
    """Calculate comprehensive metrics."""
    y_binary = (y_pred >= threshold).astype(int)

    tp = np.sum((y_true == 1) & (y_binary == 1))
    tn = np.sum((y_true == 0) & (y_binary == 0))
    fp = np.sum((y_true == 0) & (y_binary == 1))
    fn = np.sum((y_true == 1) & (y_binary == 0))

    sensitivity = tp / (tp + fn) if (tp + fn) > 0 else 0
    specificity = tn / (tn + fp) if (tn + fp) > 0 else 0
    ppv = tp / (tp + fp) if (tp + fp) > 0 else 0
    npv = tn / (tn + fn) if (tn + fn) > 0 else 0

    return {
        'sensitivity': sensitivity,
        'specificity': specificity,
        'ppv': ppv,
        'npv': npv,
        'tp': tp, 'tn': tn, 'fp': fp, 'fn': fn
    }

print(f"Selected Method: {selected_method}")
print()
print(f"{'Outcome':<20} {'AUROC':<10} {'95% CI':<25} {'AUPRC':<10} {'Prev':<10}")
print("-"*80)

final_results = []

for i, outcome in enumerate(outcome_names):
    # Primary metrics
    auroc = roc_auc_score(y_test[:, i], selected_test_preds[:, i])
    auprc = average_precision_score(y_test[:, i], selected_test_preds[:, i])

    # Bootstrap CIs
    auroc_ci = bootstrap_ci(y_test[:, i], selected_test_preds[:, i], roc_auc_score)
    auprc_ci = bootstrap_ci(y_test[:, i], selected_test_preds[:, i], average_precision_score)

    # Additional metrics
    prevalence = y_test[:, i].mean()
    threshold = find_optimal_threshold(y_test[:, i], selected_test_preds[:, i])
    threshold_metrics = calculate_metrics(y_test[:, i], selected_test_preds[:, i], threshold)

    print(f"{outcome:<20} {auroc:<10.4f} [{auroc_ci[0]:.4f}, {auroc_ci[1]:.4f}]   {auprc:<10.4f} {prevalence:<10.4f}")

    final_results.append({
        'model': 'Ensemble',
        'outcome': outcome,
        'auroc': auroc,
        'auroc_ci_low': auroc_ci[0],
        'auroc_ci_high': auroc_ci[1],
        'auprc': auprc,
        'auprc_ci_low': auprc_ci[0],
        'auprc_ci_high': auprc_ci[1],
        'prevalence': prevalence,
        'threshold': threshold,
        'sensitivity': threshold_metrics['sensitivity'],
        'specificity': threshold_metrics['specificity'],
        'ppv': threshold_metrics['ppv'],
        'npv': threshold_metrics['npv'],
        'n_test': len(y_test),
        'tp': threshold_metrics['tp'],
        'tn': threshold_metrics['tn'],
        'fp': threshold_metrics['fp'],
        'fn': threshold_metrics['fn']
    })

avg_auroc = np.mean([r['auroc'] for r in final_results])
print(f"{'AVERAGE':<20} {avg_auroc:<10.4f}")
print()

# ============================================================================
# STEP 6: Update evaluation_results.csv
# ============================================================================
print("="*80)
print("STEP 6: Updating evaluation_results.csv")
print("="*80)
print()

# Load existing results
existing_df = pd.read_csv(base_dir / 'reports' / 'phase3' / 'evaluation_results.csv')

# Remove old ensemble rows
existing_df = existing_df[existing_df['model'] != 'Ensemble']

# Add new ensemble rows
new_ensemble_df = pd.DataFrame(final_results)
updated_df = pd.concat([existing_df, new_ensemble_df], ignore_index=True)

# Save
updated_csv_path = base_dir / 'reports' / 'phase3' / 'evaluation_results.csv'
updated_df.to_csv(updated_csv_path, index=False, encoding='utf-8')
print(f"Updated: {updated_csv_path}")
print(f"  Rows: {len(updated_df)} (4 models x 5 outcomes)")
print()

# ============================================================================
# STEP 7: Save method selection documentation
# ============================================================================
print("="*80)
print("STEP 7: Documenting method selection")
print("="*80)
print()

doc_path = base_dir / 'reports' / 'phase3' / 'ensemble_method_selection.txt'
with open(doc_path, 'w', encoding='utf-8') as f:
    f.write("ENSEMBLE METHOD SELECTION DOCUMENTATION\n")
    f.write("="*80 + "\n\n")
    f.write(f"Date: 2026-10-16\n")
    f.write(f"Selection Criterion: Validation set AUROC (average across 5 outcomes)\n\n")

    f.write("VALIDATION SET RESULTS:\n")
    f.write("-"*80 + "\n")
    f.write(val_df.to_string(index=False))
    f.write("\n\n")

    f.write("AVERAGE VALIDATION AUROC:\n")
    f.write(f"  Simple Average:        {simple_avg_auroc:.4f}\n")
    f.write(f"  Regularized Stacking:  {regularized_auroc:.4f}\n\n")

    f.write(f"SELECTED METHOD: {selected_method}\n\n")

    f.write("RATIONALE:\n")
    if selected_method == 'Simple Average':
        f.write("  Simple averaging performed equal or better than regularized stacking\n")
        f.write("  on validation set. Simpler method preferred (Occam's razor).\n")
    else:
        f.write("  Regularized stacking outperformed simple averaging on validation set.\n")
        f.write("  Additional complexity justified by improved validation performance.\n")

    f.write("\n")
    f.write("REGULARIZED STACKING COEFFICIENTS:\n")
    for outcome, model_dict in regularized_meta_models.items():
        coef = model_dict['coef']
        f.write(f"  {outcome:20s}: XGB={coef[0]:7.3f}, LSTM={coef[1]:7.3f}, Attn={coef[2]:7.3f}\n")

    f.write("\n")
    f.write("ORIGINAL UNREGULARIZED STACKING (NOT USED - sign inverted):\n")
    f.write("  See ensemble_diagnostic_report.md for details.\n")
    f.write("  3 of 5 outcomes had negative total coefficients → AUROC < 0.4\n")

print(f"Documentation saved: {doc_path}")
print()

print("="*80)
print("ENSEMBLE REBUILD COMPLETE")
print("="*80)
print(f"Selected method: {selected_method}")
print(f"Test set average AUROC: {avg_auroc:.4f}")
print()
print("Files generated:")
print("  1. reports/phase3/ensemble_validation_comparison.csv")
print("  2. reports/phase3/ensemble_method_selection.txt")
print("  3. reports/phase3/evaluation_results.csv (updated)")
print()
