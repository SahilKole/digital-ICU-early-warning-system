import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from sklearn.metrics import (roc_auc_score, brier_score_loss, 
                              roc_curve, confusion_matrix, 
                              precision_score, recall_score, f1_score)

class ModelEvaluator:
    def __init__(self, outcome_names, plot_dir, report_dir):
        self.outcome_names = outcome_names
        self.plot_dir = Path(plot_dir)
        self.report_dir = Path(report_dir)
        self.plot_dir.mkdir(parents=True, exist_ok=True)
        self.report_dir.mkdir(parents=True, exist_ok=True)
    
    def evaluate_single(self, y_true, y_pred, model_name, outcome_name):
        """Evaluate a single model on a single outcome.
        Returns dict with: auc, optimal_threshold, sensitivity, specificity,
        precision, f1, brier, tp, tn, fp, fn, npv, ppv
        Uses Youden's J-statistic for optimal threshold."""
        try:
            auc = roc_auc_score(y_true, y_pred)
            fpr, tpr, thresholds = roc_curve(y_true, y_pred)
            j_scores = tpr - fpr
            optimal_idx = np.argmax(j_scores)
            optimal_threshold = thresholds[optimal_idx]
            
            y_binary = (y_pred >= optimal_threshold).astype(int)
            cm = confusion_matrix(y_true, y_binary, labels=[0,1])
            if cm.shape == (2, 2):
                tn, fp, fn, tp = cm.ravel()
            else:
                tn, fp, fn, tp = 0, 0, 0, 0
                
            sensitivity = tp / (tp + fn) if (tp+fn) > 0 else 0
            specificity = tn / (tn + fp) if (tn+fp) > 0 else 0
            precision = tp / (tp + fp) if (tp+fp) > 0 else 0
            npv = tn / (tn + fn) if (tn+fn) > 0 else 0
            f1 = 2*precision*sensitivity/(precision+sensitivity) if (precision+sensitivity) > 0 else 0
            brier = brier_score_loss(y_true, y_pred)
        except Exception as e:
            print(f"Error evaluating {model_name} on {outcome_name}: {e}")
            return {'model': model_name, 'outcome': outcome_name}
            
        return {
            'model': model_name, 'outcome': outcome_name,
            'auc': round(auc, 4), 'optimal_threshold': round(optimal_threshold, 4),
            'sensitivity': round(sensitivity, 4), 'specificity': round(specificity, 4),
            'precision': round(precision, 4), 'f1': round(f1, 4), 'brier': round(brier, 4),
            'tp': int(tp), 'tn': int(tn), 'fp': int(fp), 'fn': int(fn),
            'npv': round(npv, 4), 'ppv': round(precision, 4)
        }
    
    def evaluate_all(self, y_test, predictions_dict):
        """Evaluate all models on all outcomes.
        predictions_dict: {'XGBoost': (N,5), 'LSTM': (N,5), 'Attention-LSTM': (N,5), 'Ensemble': (N,5)}
        Returns DataFrame with 20 rows (4 models x 5 outcomes)."""
        results = []
        for model_name, preds in predictions_dict.items():
            for i, outcome_name in enumerate(self.outcome_names):
                metrics = self.evaluate_single(y_test[:, i], preds[:, i], model_name, outcome_name)
                results.append(metrics)
        return pd.DataFrame(results)
    
    def plot_roc_curves(self, y_true, predictions_dict, outcome_idx, outcome_name):
        """Plot ROC curves for all models for one outcome. Save as PNG."""
        plt.figure(figsize=(8, 6))
        for model_name, preds in predictions_dict.items():
            try:
                fpr, tpr, _ = roc_curve(y_true[:, outcome_idx], preds[:, outcome_idx])
                auc_val = roc_auc_score(y_true[:, outcome_idx], preds[:, outcome_idx])
                plt.plot(fpr, tpr, label=f'{model_name} (AUC={auc_val:.3f})')
            except Exception as e:
                print(f"Error plotting ROC for {model_name} - {outcome_name}: {e}")
        plt.plot([0,1],[0,1], 'k--', alpha=0.5)
        plt.xlabel('False Positive Rate')
        plt.ylabel('True Positive Rate')
        plt.title(f'ROC Curve - {outcome_name}')
        plt.legend(loc='lower right')
        plt.tight_layout()
        plt.savefig(self.plot_dir / f'roc_curve_{outcome_name}.png', dpi=150)
        plt.close()
    
    def plot_confusion_matrices(self, y_true, y_pred, threshold, outcome_name, model_name):
        """Plot confusion matrix at optimal threshold."""
        y_binary = (y_pred >= threshold).astype(int)
        cm = confusion_matrix(y_true, y_binary, labels=[0,1])
        plt.figure(figsize=(6, 5))
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                    xticklabels=['Negative', 'Positive'],
                    yticklabels=['Negative', 'Positive'])
        plt.xlabel('Predicted')
        plt.ylabel('Actual')
        plt.title(f'Confusion Matrix - {model_name} - {outcome_name}')
        plt.tight_layout()
        plt.savefig(self.plot_dir / f'cm_{model_name.lower().replace("-","_")}_{outcome_name}.png', dpi=150)
        plt.close()
    
    def plot_training_history(self, history, model_name):
        """Plot loss and AUC curves from training history."""
        if not history or not hasattr(history, 'history'):
            return
            
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
        ax1.plot(history.history['loss'], label='Train Loss')
        ax1.plot(history.history['val_loss'], label='Val Loss')
        ax1.set_title(f'{model_name} - Loss')
        ax1.set_xlabel('Epoch'); ax1.set_ylabel('Loss'); ax1.legend()
        
        if 'auc' in history.history:
            ax2.plot(history.history['auc'], label='Train AUC')
            if 'val_auc' in history.history:
                ax2.plot(history.history['val_auc'], label='Val AUC')
            ax2.set_title(f'{model_name} - AUC')
            ax2.set_xlabel('Epoch'); ax2.set_ylabel('AUC'); ax2.legend()
            
        plt.tight_layout()
        plt.savefig(self.plot_dir / f'training_history_{model_name.lower().replace("-","_")}.png', dpi=150)
        plt.close()
    
    def plot_feature_importance(self, importance_dict, feature_names, top_n=20):
        """Plot top-N XGBoost feature importances per outcome."""
        n_outcomes = len(importance_dict)
        fig, axes = plt.subplots(1, n_outcomes, figsize=(5*n_outcomes, 8))
        if n_outcomes == 1: axes = [axes]
        for ax, (outcome, importances) in zip(axes, importance_dict.items()):
            top_idx = np.argsort(importances)[-top_n:]
            names = [feature_names[i] if i < len(feature_names) else f'f_{i}' for i in top_idx]
            ax.barh(range(top_n), importances[top_idx])
            ax.set_yticks(range(top_n)); ax.set_yticklabels(names)
            ax.set_title(f'{outcome}')
        plt.suptitle('XGBoost Feature Importance (Top 20)', y=1.02)
        plt.tight_layout()
        plt.savefig(self.plot_dir / 'feature_importance_xgboost.png', dpi=150, bbox_inches='tight')
        plt.close()
    
    def generate_report(self, results_df, ensemble_weights):
        """Generate markdown report."""
        report = '# Phase 3: Model Evaluation Report\n\n'
        report += '## Performance Summary\n\n'
        report += results_df.to_markdown(index=False) + '\n\n'
        
        report += '## AUC Summary by Model\n\n'
        try:
            pivot = results_df.pivot(index='outcome', columns='model', values='auc')
            report += pivot.to_markdown() + '\n\n'
        except Exception:
            pass
            
        report += '## Ensemble Weights\n\n'
        for outcome, weights in ensemble_weights.items():
            report += f'- **{outcome}**: XGB={weights.get("xgb", 0):.3f}, LSTM={weights.get("lstm", 0):.3f}, Attn={weights.get("attn", 0):.3f}\n'
        
        report += '\n## Plots\n\n'
        for outcome in self.outcome_names:
            report += f'- ROC: {outcome}\n'
        
        with open(self.report_dir / 'evaluation_report_phase3.md', 'w') as f:
            f.write(report)
        
        results_df.to_csv(self.report_dir / 'evaluation_results.csv', index=False)
