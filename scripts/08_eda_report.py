import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import argparse
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def generate_eda(input_dir: Path, sample_dir: Path, output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    fig_dir = output_dir / 'figures'
    fig_dir.mkdir(parents=True, exist_ok=True)
    
    # Load data
    try:
        stays = pd.read_csv(input_dir / 'stays_clean.csv')
        vitals = pd.read_csv(input_dir / 'vitals_hourly.csv')
        labs = pd.read_csv(input_dir / 'labs_hourly.csv')
    except:
        logging.warning("Using sample dir as fallback for stays, vitals, labs (preprocessing might not be run)")
        stays = pd.read_csv(sample_dir / 'sample_1000_stays.csv')
        vitals = pd.read_csv(sample_dir / 'sample_vitals_chartevents.csv')
        labs = pd.read_csv(sample_dir / 'sample_lab_values.csv')
        
    labels = pd.read_csv(sample_dir / 'sample_outcome_labels.csv')
    
    # 1. Outcome Distribution
    outcomes = ['sepsis', 'respiratory_failure', 'aki', 'cardiac', 'mortality']
    counts = labels[outcomes].sum()
    
    plt.figure(figsize=(10, 6))
    sns.barplot(x=counts.index, y=counts.values)
    plt.title('Outcome Distribution')
    plt.ylabel('Count')
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(fig_dir / 'outcome_distribution.png')
    plt.close()
    
    # 2. Age Distribution
    plt.figure(figsize=(10, 6))
    sns.histplot(data=stays, x='age', kde=True)
    plt.title('Patient Age Distribution')
    plt.tight_layout()
    plt.savefig(fig_dir / 'age_distribution.png')
    plt.close()
    
    # 3. LOS Distribution
    plt.figure(figsize=(10, 6))
    sns.histplot(data=stays, x='los_hours', kde=True, bins=50)
    plt.title('Length of Stay (Hours) Distribution')
    plt.tight_layout()
    plt.savefig(fig_dir / 'los_distribution.png')
    plt.close()
    
    # 4. Vital Signs Time-series (sample 5 patients if vitals wide available)
    if 'hour_bucket' in vitals.columns and 'hr' in vitals.columns:
        sample_patients = vitals['stay_id'].unique()[:5]
        sample_vitals = vitals[vitals['stay_id'].isin(sample_patients)]
        
        fig, axes = plt.subplots(3, 3, figsize=(15, 15))
        axes = axes.flatten()
        v_cols = ['hr', 'sbp', 'dbp', 'rr', 'spo2', 'temp', 'map_bp', 'fio2', 'ph']
        
        for i, col in enumerate(v_cols):
            if col in sample_vitals.columns:
                sns.lineplot(data=sample_vitals, x='hour_bucket', y=col, hue='stay_id', ax=axes[i], legend=False)
                axes[i].set_title(col.upper())
        plt.tight_layout()
        plt.savefig(fig_dir / 'vital_signs_timeseries.png')
        plt.close()
        
    # 5. Correlation Heatmap
    if 'hr' in vitals.columns:
        num_cols = vitals.select_dtypes(include=[np.number]).columns
        corr = vitals[num_cols].corr()
        plt.figure(figsize=(12, 10))
        sns.heatmap(corr, cmap='coolwarm', vmin=-1, vmax=1)
        plt.title('Feature Correlation Matrix')
        plt.tight_layout()
        plt.savefig(fig_dir / 'correlation_heatmap.png')
        plt.close()

    # 6. Missing data heatmap (skip if preprocessed ffilled)
    plt.figure(figsize=(12, 6))
    sns.heatmap(vitals.isnull().sample(min(1000, len(vitals))), cbar=False, cmap='viridis')
    plt.title('Missing Data Pattern (Sample)')
    plt.tight_layout()
    plt.savefig(fig_dir / 'missing_data_heatmap.png')
    plt.close()
    
    # 7. Outcome Co-occurrence
    plt.figure(figsize=(8, 6))
    sns.heatmap(labels[outcomes].corr(), annot=True, cmap='Blues')
    plt.title('Outcome Co-occurrence (Correlation)')
    plt.tight_layout()
    plt.savefig(fig_dir / 'outcome_cooccurrence.png')
    plt.close()

    # 8. Feature distributions
    if 'hr' in vitals.columns:
        fig, axes = plt.subplots(4, 3, figsize=(15, 20))
        axes = axes.flatten()
        features_to_plot = ['hr', 'sbp', 'map_bp', 'rr', 'spo2', 'temp']
        for i, col in enumerate(features_to_plot):
            if col in vitals.columns:
                sns.boxplot(y=vitals[col], ax=axes[i])
                axes[i].set_title(col)
        plt.tight_layout()
        plt.savefig(fig_dir / 'feature_distributions.png')
        plt.close()
        
    # 9. Class balance stack (mock logic for EDA before splits)
    plt.figure(figsize=(10, 6))
    labels[outcomes].sum().plot(kind='bar', stacked=True)
    plt.title('Overall Outcome Counts')
    plt.tight_layout()
    plt.savefig(fig_dir / 'class_balance.png')
    plt.close()
    
    # Generate Report MD
    report_content = f"""# Phase 2 EDA Report

## Dataset Summary
- Total Stays: {len(stays)}
- Total Vital Records (Hourly): {len(vitals)}
- Total Lab Records (Hourly): {len(labs)}

## Outcomes Summary
{counts.to_frame('Count').to_markdown()}

## Visualizations
- ![Outcome Distribution](figures/outcome_distribution.png)
- ![Age Distribution](figures/age_distribution.png)
- ![Vital Signs Sample](figures/vital_signs_timeseries.png)
- ![Correlations](figures/correlation_heatmap.png)
- ![Outcome Co-occurrence](figures/outcome_cooccurrence.png)

## Key Findings
- Add observations here based on generated plots.
"""
    with open(output_dir / 'phase2_eda_report.md', 'w') as f:
        f.write(report_content)
    logging.info("EDA report generated.")

def main(args):
    generate_eda(Path(args.input_dir), Path(args.sample_dir), Path(args.output_dir))

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--input-dir', default='data/processed')
    parser.add_argument('--sample-dir', default='data/sample')
    parser.add_argument('--output-dir', default='reports')
    args = parser.parse_args()
    main(args)
