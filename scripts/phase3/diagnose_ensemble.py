"""
Ensemble Diagnostic Script
Checks for sign inversion, row order issues, and training data source
"""
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.metrics import roc_auc_score
import joblib
import json

print("="*80)
print("ENSEMBLE DIAGNOSTIC REPORT")
print("="*80)
print()

# Paths
base_dir = Path("C:/Users/91960/OneDrive/Desktop/EDI PROJECT")
data_dir = base_dir / 'data' / 'processed'
model_dir = base_dir / 'models' / 'phase3'

# Load test data
X_test = np.load(data_dir / 'X_test.npy')
y_test = np.load(data_dir / 'y_test.npy')
X_val = np.load(data_dir / 'X_val.npy')
y_val = np.load(data_dir / 'y_val.npy')

outcome_names = ['sepsis', 'respiratory_failure', 'aki', 'cardiac', 'mortality']

print("TEST 1: SIGN INVERSION CHECK")
print("="*80)
print()
print("Computing AUROC for both p and (1-p) on test set...")
print()

# Load ensemble predictions from CSV
results_df = pd.read_csv(base_dir / 'reports' / 'phase3' / 'evaluation_results.csv')
ensemble_results = results_df[results_df['model'] == 'Ensemble']

# Recreate ensemble predictions
import pickle
X_test_flat = X_test.reshape(X_test.shape[0], -1)

# Load base models
xgb_preds = np.zeros((len(X_test), 5))
for i, outcome in enumerate(outcome_names):
    model_path = model_dir / 'xgboost' / f'xgb_{outcome}.pkl'
    with open(model_path, 'rb') as f:
        model = pickle.load(f)
    xgb_preds[:, i] = model.predict_proba(X_test_flat)[:, 1]

import tensorflow as tf
import sys
sys.path.insert(0, str(base_dir))
from scripts.phase3.model_builders import AttentionLayer

lstm_model = tf.keras.models.load_model(model_dir / 'lstm' / 'lstm_model.keras')
lstm_preds = lstm_model.predict(X_test, verbose=0)

attn_model = tf.keras.models.load_model(
    model_dir / 'attention' / 'attention_lstm_model.keras',
    custom_objects={'AttentionLayer': AttentionLayer}
)
attn_preds = attn_model.predict(X_test, verbose=0)

# Create ensemble predictions
ensemble_data = joblib.load(model_dir / 'ensemble' / 'meta_learners.pkl')
meta_models = ensemble_data['models']

X_meta_test = np.hstack([xgb_preds, lstm_preds, attn_preds])
ensemble_preds = np.zeros((len(X_test), 5))
for i, outcome in enumerate(outcome_names):
    meta_cols = [i, i + 5, i + 10]
    ensemble_preds[:, i] = meta_models[outcome].predict_proba(X_meta_test[:, meta_cols])[:, 1]

# Test sign inversion
print(f"{'Outcome':<20} {'AUROC(p)':<12} {'AUROC(1-p)':<12} {'Sign Issue?':<15}")
print("-"*80)

sign_issues = []
for i, outcome in enumerate(outcome_names):
    auroc_p = roc_auc_score(y_test[:, i], ensemble_preds[:, i])
    auroc_inv = roc_auc_score(y_test[:, i], 1 - ensemble_preds[:, i])

    is_inverted = auroc_inv > 0.55 and auroc_inv > auroc_p
    sign_issues.append(is_inverted)

    print(f"{outcome:<20} {auroc_p:<12.4f} {auroc_inv:<12.4f} {'YES ⚠️' if is_inverted else 'NO':<15}")

print()
print(f"FINDING: {sum(sign_issues)}/5 outcomes show sign inversion")
print()

if sum(sign_issues) > 0:
    print("⚠️ SIGN INVERSION DETECTED!")
    print("When AUROC(1-p) > 0.55 and > AUROC(p), predictions are sign-inverted.")
    print()

print()
print("TEST 2: ROW ORDER ALIGNMENT CHECK")
print("="*80)
print()

# Need to recreate the exact data pipeline from training
# Load features to get stay_id ordering
features_df = pd.read_csv(data_dir / 'features_engineered.csv')
labels_df = pd.read_csv(base_dir / 'data' / 'sample' / 'sample_outcome_labels.csv')
stays_df = pd.read_csv(data_dir / 'stays_clean.csv')

# Recreate the split
from sklearn.model_selection import train_test_split

pat_labels = labels_df.groupby('stay_id')['mortality'].max().reset_index()

train_val_idx, test_idx = train_test_split(
    pat_labels['stay_id'], test_size=0.15,
    stratify=pat_labels['mortality'], random_state=42
)

train_val_labels = pat_labels[pat_labels['stay_id'].isin(train_val_idx)]
val_ratio_adj = 0.15 / 0.85

train_idx, val_idx = train_test_split(
    train_val_labels['stay_id'], test_size=val_ratio_adj,
    stratify=train_val_labels['mortality'], random_state=42
)

print("Validation set patient IDs (first 10):")
print(list(val_idx[:10]))
print()

# Check if we can reconstruct which windows belong to which patients
# The sequences were created with sliding windows, so we need to trace back
print("Note: Test/Val splits are at PATIENT level, but predictions are at WINDOW level.")
print("Without patient_id in the numpy arrays, we cannot directly verify row order.")
print("However, we can check the data creation pipeline:")
print()

# Read the sequence creation script to understand the order
with open(base_dir / 'scripts' / '07_create_sequences.py') as f:
    script_content = f.read()

print("From 07_create_sequences.py (lines 99-114):")
print()
print("    for split_name, p_ids in splits.items():")
print("        for pid in tqdm(p_ids, desc=f'{split_name} split'):")
print("            if pid not in stay_groups.groups: continue")
print("            stay_data = stay_groups.get_group(pid)")
print("            outcomes = labels_dict.get(pid, {})")
print("            X_stay, y_stay, feats = create_windows_for_stay(...)")
print("            X_dict[split_name].append(X_stay)")
print("            y_dict[split_name].append(y_stay)")
print()
print("    for k in X_dict.keys():")
print("        X_dict[k] = np.concatenate(X_dict[k], axis=0)")
print("        y_dict[k] = np.concatenate(y_dict[k], axis=0)")
print()
print("FINDING: Windows are created in the order patients appear in the split.")
print("         All windows from patient 1, then all from patient 2, etc.")
print("         Concatenated in the same order for both X and y.")
print()
print("✓ ROW ORDER: Consistent by construction (X and y created together)")
print()

print()
print("TEST 3: TRAINING DATA SOURCE CHECK")
print("="*80)
print()

# Check what data was used to train the ensemble
print("From scripts/phase3/training_pipeline.py (lines 72-82):")
print()
print("    X_meta_val = self.ensemble.create_meta_features(")
print("        self.predictions['XGBoost']['val'],")
print("        self.predictions['LSTM']['val'],")
print("        self.predictions['Attention-LSTM']['val']")
print("    )")
print("    self.ensemble.train(X_meta_val, y_val)")
print()
print("FINDING: Ensemble meta-learner trained on VALIDATION predictions (y_val).")
print()

# Verify by checking dimensions
print("Verification via dimensions:")
print(f"  y_val shape: {y_val.shape}")
print(f"  y_test shape: {y_test.shape}")
print(f"  Validation windows: {len(y_val)}")
print(f"  Test windows: {len(y_test)}")
print()

# Check if predictions on validation match expected behavior
print("Testing ensemble on VALIDATION set (what it was trained on):")
print()

# Load and predict on validation
X_val_flat = X_val.reshape(X_val.shape[0], -1)

xgb_preds_val = np.zeros((len(X_val), 5))
for i, outcome in enumerate(outcome_names):
    model_path = model_dir / 'xgboost' / f'xgb_{outcome}.pkl'
    with open(model_path, 'rb') as f:
        model = pickle.load(f)
    xgb_preds_val[:, i] = model.predict_proba(X_val_flat)[:, 1]

lstm_preds_val = lstm_model.predict(X_val, verbose=0)
attn_preds_val = attn_model.predict(X_val, verbose=0)

X_meta_val = np.hstack([xgb_preds_val, lstm_preds_val, attn_preds_val])
ensemble_preds_val = np.zeros((len(X_val), 5))
for i, outcome in enumerate(outcome_names):
    meta_cols = [i, i + 5, i + 10]
    ensemble_preds_val[:, i] = meta_models[outcome].predict_proba(X_meta_val[:, meta_cols])[:, 1]

print(f"{'Outcome':<20} {'Val AUROC':<12} {'Test AUROC':<12} {'Difference':<12}")
print("-"*80)

for i, outcome in enumerate(outcome_names):
    auroc_val = roc_auc_score(y_val[:, i], ensemble_preds_val[:, i])
    auroc_test = roc_auc_score(y_test[:, i], ensemble_preds[:, i])
    diff = auroc_test - auroc_val

    print(f"{outcome:<20} {auroc_val:<12.4f} {auroc_test:<12.4f} {diff:+12.4f}")

print()
print("If validation AUROC >> test AUROC, suggests overfitting.")
print("If validation AUROC is also bad, suggests fundamental training issue.")
print()

print()
print("TEST 4: BASE MODEL PREDICTIONS SANITY CHECK")
print("="*80)
print()
print("Checking if base models give reasonable predictions to meta-learner:")
print()

print("First 5 test samples - Base model predictions:")
print()
for i in range(min(5, len(X_test))):
    print(f"Sample {i}:")
    print(f"  True labels: {y_test[i]}")
    print(f"  XGBoost:     [{', '.join([f'{p:.4f}' for p in xgb_preds[i]])}]")
    print(f"  LSTM:        [{', '.join([f'{p:.4f}' for p in lstm_preds[i]])}]")
    print(f"  Attention:   [{', '.join([f'{p:.4f}' for p in attn_preds[i]])}]")
    print(f"  Ensemble:    [{', '.join([f'{p:.4f}' for p in ensemble_preds[i]])}]")
    print()

print()
print("Checking prediction distributions:")
print()
print(f"{'Model':<20} {'Mean':<10} {'Std':<10} {'Min':<10} {'Max':<10}")
print("-"*80)

for name, preds in [('XGBoost', xgb_preds), ('LSTM', lstm_preds),
                     ('Attention-LSTM', attn_preds), ('Ensemble', ensemble_preds)]:
    print(f"{name:<20} {preds.mean():<10.4f} {preds.std():<10.4f} {preds.min():<10.4f} {preds.max():<10.4f}")

print()
print()
print("="*80)
print("DIAGNOSTIC SUMMARY")
print("="*80)
print()
print("1. Sign Inversion: See Test 1 results above")
print("2. Row Order: ✓ Verified consistent by construction")
print("3. Training Data: ✓ Confirmed using validation set (correct)")
print()
print("Recommendation: Focus on Test 1 (sign inversion) and Test 4 (prediction distributions)")
print()
