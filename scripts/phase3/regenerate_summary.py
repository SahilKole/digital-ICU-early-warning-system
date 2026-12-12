"""
Regenerate phase3_summary.md from evaluation_results.csv
"""
import pandas as pd
from pathlib import Path

base_dir = Path("C:/Users/91960/OneDrive/Desktop/EDI PROJECT")
df = pd.read_csv(base_dir / 'reports' / 'phase3' / 'evaluation_results.csv')

print(f'Total rows: {len(df)}')
print(f'Unique models: {df["model"].unique()}')
print(f'Unique outcomes: {df["outcome"].unique()}')
print()

# Generate summary report
with open(base_dir / 'reports' / 'phase3' / 'phase3_summary.md', 'w', encoding='utf-8') as f:
    f.write('# Phase 3: Model Evaluation Summary\n\n')
    f.write('**Date:** 2026-10-16\n')
    f.write('**Test Set Size:** {:,} windows\n\n'.format(int(df['n_test'].iloc[0])))

    f.write('---\n\n')
    f.write('## Overall Performance\n\n')

    # Average AUROC by model
    f.write('### Average AUROC Across All Outcomes\n\n')
    avg_auroc = df.groupby('model')['auroc'].mean().sort_values(ascending=False)
    f.write('| Model | Average AUROC |\n')
    f.write('|-------|---------------|\n')
    for model, auroc in avg_auroc.items():
        f.write(f'| {model} | {auroc:.4f} |\n')

    f.write('\n---\n\n')
    f.write('## Performance by Outcome\n\n')

    outcomes = df['outcome'].unique()
    for outcome in outcomes:
        f.write(f'### {outcome.replace("_", " ").title()}\n\n')

        outcome_df = df[df['outcome'] == outcome].sort_values('auroc', ascending=False)

        f.write('| Model | AUROC | 95% CI | AUPRC | Sensitivity | Specificity | PPV | NPV |\n')
        f.write('|-------|-------|--------|-------|-------------|-------------|-----|-----|\n')

        for _, row in outcome_df.iterrows():
            ci_str = f"[{row['auroc_ci_low']:.3f}, {row['auroc_ci_high']:.3f}]"
            f.write(f"| {row['model']} | {row['auroc']:.4f} | {ci_str} | {row['auprc']:.4f} | "
                   f"{row['sensitivity']:.3f} | {row['specificity']:.3f} | "
                   f"{row['ppv']:.3f} | {row['npv']:.3f} |\n")

        f.write(f"\n**Prevalence:** {outcome_df.iloc[0]['prevalence']:.2%}\n\n")

    f.write('---\n\n')
    f.write('## Key Findings\n\n')

    # Best model overall
    best_overall = avg_auroc.index[0]
    best_auroc = avg_auroc.iloc[0]
    f.write(f'1. **Best Overall Model:** {best_overall} (Avg AUROC: {best_auroc:.4f})\n')

    # Best per outcome
    f.write('2. **Best Model by Outcome:**\n')
    for outcome in outcomes:
        best_for_outcome = df[df['outcome'] == outcome].nlargest(1, 'auroc').iloc[0]
        f.write(f'   - {outcome.replace("_", " ").title()}: {best_for_outcome["model"]} '
               f'(AUROC: {best_for_outcome["auroc"]:.4f})\n')

    # Ensemble performance
    ensemble_avg = df[df['model'] == 'Ensemble']['auroc'].mean()
    f.write(f'3. **Ensemble Performance:** Average AUROC = {ensemble_avg:.4f}\n')
    f.write('   - Method: Simple Average (selected via validation set)\n')
    f.write('   - See ensemble_validation_selection.csv for method comparison\n')

    f.write('\n---\n\n')
    f.write('## Test Set Statistics\n\n')

    test_df = df.drop_duplicates('outcome')[['outcome', 'prevalence', 'tp', 'fp', 'fn', 'tn']]
    test_df['total_positive'] = test_df['tp'] + test_df['fn']
    test_df['total_negative'] = test_df['tn'] + test_df['fp']

    f.write('| Outcome | Prevalence | Positive Cases | Negative Cases |\n')
    f.write('|---------|------------|----------------|----------------|\n')
    for _, row in test_df.iterrows():
        f.write(f"| {row['outcome'].replace('_', ' ').title()} | {row['prevalence']:.2%} | "
               f"{int(row['total_positive'])} | {int(row['total_negative'])} |\n")

    f.write('\n---\n\n')
    f.write('## Notes\n\n')
    f.write('- All metrics computed on independent test set (never seen during training/validation)\n')
    f.write('- Ensemble method selected based on validation set AUROC only\n')
    f.write('- Simple Average ensemble outperformed Regularized Stacking on validation\n')
    f.write('- Confidence intervals computed via bootstrap (1000 iterations)\n')
    f.write('- Thresholds optimized using Youden\'s J statistic\n')

print('phase3_summary.md regenerated successfully')
