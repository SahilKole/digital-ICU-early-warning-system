"""
04_generate_sample.py
=====================
Generates synthetic sample data for the ICU Patient Deterioration Prediction System.
Creates synthetic ICU stays with vitals, labs, interventions, and outcome labels for pipeline testing.

Usage:
    python scripts/04_generate_sample.py --mode synthetic --output-dir data/raw --n-samples 50000 --batch-size 5000
    python scripts/04_generate_sample.py --mode sample --output-dir data/sample  # requires real data
"""

import argparse
import logging
from pathlib import Path
from datetime import datetime

import pandas as pd
import numpy as np
from tqdm import tqdm

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────
# VITAL SIGN DEFINITIONS: itemid, unit, mean, std, clip_min, clip_max
# ──────────────────────────────────────────────────────────────────────
VITAL_SIGN_DEFS = {
    'HR':   {'itemid': 220045, 'unit': 'bpm',    'mean': 82,   'std': 16,  'clip': (30, 200)},
    'SBP':  {'itemid': 220050, 'unit': 'mmHg',   'mean': 118,  'std': 20,  'clip': (60, 300)},
    'DBP':  {'itemid': 220051, 'unit': 'mmHg',   'mean': 72,   'std': 12,  'clip': (30, 150)},
    'MAP':  {'itemid': 220052, 'unit': 'mmHg',   'mean': 87,   'std': 14,  'clip': (40, 200)},
    'RR':   {'itemid': 220210, 'unit': 'insp/min','mean': 18,  'std': 4,   'clip': (5, 60)},
    'Temp': {'itemid': 223761, 'unit': 'Deg. C', 'mean': 36.9, 'std': 0.5, 'clip': (32.0, 42.0)},
    'SpO2': {'itemid': 220277, 'unit': '%',       'mean': 96,  'std': 2.5, 'clip': (70, 100)},
    'FiO2': {'itemid': 223835, 'unit': '%',       'mean': 28,  'std': 12,  'clip': (21, 100)},
    'pH':   {'itemid': 220228, 'unit': 'units',   'mean': 7.38,'std': 0.06,'clip': (6.8, 7.8)},
}

# ──────────────────────────────────────────────────────────────────────
# LAB VALUE DEFINITIONS: itemid, unit, distribution params
# ──────────────────────────────────────────────────────────────────────
LAB_VALUE_DEFS = {
    'Lactate':       {'itemid': 50813, 'unit': 'mmol/L', 'dist': 'lognormal', 'mean': 0.4,  'std': 0.5},
    'Creatinine':    {'itemid': 50912, 'unit': 'mg/dL',  'dist': 'lognormal', 'mean': 0.0,  'std': 0.4},
    'BUN':           {'itemid': 51006, 'unit': 'mg/dL',  'dist': 'normal',    'mean': 18,   'std': 10},
    'WBC':           {'itemid': 51301, 'unit': 'K/uL',   'dist': 'normal',    'mean': 9,    'std': 4},
    'Hemoglobin':    {'itemid': 50811, 'unit': 'g/dL',   'dist': 'normal',    'mean': 11.5, 'std': 2.2},
    'Platelets':     {'itemid': 51265, 'unit': 'K/uL',   'dist': 'normal',    'mean': 230,  'std': 90},
    'Bilirubin':     {'itemid': 50885, 'unit': 'mg/dL',  'dist': 'lognormal', 'mean': -0.3, 'std': 0.7},
    'ALT':           {'itemid': 50861, 'unit': 'U/L',    'dist': 'lognormal', 'mean': 3.2,  'std': 0.6},
    'AST':           {'itemid': 50878, 'unit': 'U/L',    'dist': 'lognormal', 'mean': 3.3,  'std': 0.6},
    'Sodium':        {'itemid': 50824, 'unit': 'mEq/L',  'dist': 'normal',    'mean': 139,  'std': 4},
    'Potassium':     {'itemid': 50822, 'unit': 'mEq/L',  'dist': 'normal',    'mean': 4.1,  'std': 0.5},
    'Procalcitonin': {'itemid': 51007, 'unit': 'ng/mL',  'dist': 'lognormal', 'mean': -2.5, 'std': 1.5},
}


def _generate_lab_value(definition: dict, n: int, rng: np.random.Generator) -> np.ndarray:
    """Generate lab values based on distribution type."""
    if definition['dist'] == 'lognormal':
        return rng.lognormal(mean=definition['mean'], sigma=definition['std'], size=n)
    else:
        return np.clip(
            rng.normal(loc=definition['mean'], scale=definition['std'], size=n),
            0, None
        )

def _onset_times(labels, stay_intimes, stay_los_hours, rng):
    """Generate onset timestamps for positive labels."""
    onsets = []
    for i in range(len(labels)):
        if labels[i] == 1:
            onset_offset_hours = float(rng.uniform(
                max(6, stay_los_hours[i] * 0.3),
                stay_los_hours[i] * 0.9
            ))
            onset_ts = stay_intimes[i] + pd.Timedelta(hours=onset_offset_hours)
            onsets.append(onset_ts.floor('s'))
        else:
            onsets.append(pd.NaT)
    return onsets


def generate_synthetic_data(output_dir: str, n_samples: int = 50000, batch_size: int = 5000) -> None:
    """
    Generate a complete synthetic ICU dataset for pipeline testing in batches.
    """
    rng = np.random.default_rng(seed=42)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    logger.info(f"Generating {n_samples} synthetic ICU stays in batches of {batch_size}...")

    # Pre-generate global properties to sort by intime
    subjects = np.arange(10001, 10001 + n_samples)
    hadms = np.arange(20001, 20001 + n_samples)
    stay_ids = np.arange(30001, 30001 + n_samples)

    start_date = pd.Timestamp('2015-01-01')
    end_date = pd.Timestamp('2018-12-31')
    total_days = (end_date - start_date).days
    random_days = rng.random(n_samples) * total_days
    intimes = start_date + pd.to_timedelta(random_days, unit='D')
    
    # Sort temporally
    sort_idx = np.argsort(intimes)
    subjects = subjects[sort_idx]
    hadms = hadms[sort_idx]
    stay_ids = stay_ids[sort_idx]
    intimes = pd.Series(intimes[sort_idx]).reset_index(drop=True)

    # Initialize tracking variables for summary
    total_sepsis = 0
    total_resp = 0
    total_aki = 0
    total_cardiac = 0
    total_mortality = 0
    total_vitals = 0
    total_labs = 0

    lab_event_id = 1000000

    n_batches = (n_samples + batch_size - 1) // batch_size

    for b in tqdm(range(n_batches), desc="Processing Batches"):
        start_idx = b * batch_size
        end_idx = min(start_idx + batch_size, n_samples)
        b_size = end_idx - start_idx
        
        b_subjects = subjects[start_idx:end_idx]
        b_hadms = hadms[start_idx:end_idx]
        b_stay_ids = stay_ids[start_idx:end_idx]
        b_intimes = intimes[start_idx:end_idx].reset_index(drop=True)

        b_age = np.clip(rng.normal(65, 15, b_size), 18, 100).astype(int)
        b_gender = rng.choice(['M', 'F'], size=b_size, p=[0.55, 0.45])
        b_los_hours = np.clip(rng.lognormal(mean=np.log(72), sigma=0.5, size=b_size), 24, 720).astype(int)
        
        icu_types = ['MICU', 'SICU', 'CCU', 'TSICU', 'CVICU']
        b_first_careunit = rng.choice(icu_types, size=b_size, p=[0.40, 0.25, 0.15, 0.10, 0.10])
        
        b_bmi = np.clip(rng.normal(27, 6, b_size), 15, 55)
        b_apache_iii = np.clip(rng.normal(55, 25, b_size), 0, 200).astype(int)
        b_charlson = np.clip(rng.normal(3, 2, b_size), 0, 15).astype(int)

        b_stays_df = pd.DataFrame({
            'subject_id': b_subjects,
            'hadm_id': b_hadms,
            'stay_id': b_stay_ids,
            'age': b_age,
            'gender': b_gender,
            'los_hours': b_los_hours,
            'first_careunit': b_first_careunit,
            'intime': b_intimes,
            'outtime': b_intimes + pd.to_timedelta(b_los_hours, unit='h'),
            'source': 'mimic',
            'bmi': np.round(b_bmi, 1),
            'apache_iii': b_apache_iii,
            'charlson_index': b_charlson
        })

        # Outcomes
        acuity_factor = (b_age - 18) / 82 * 0.3
        
        b_sepsis = (rng.random(b_size) < (0.35 + acuity_factor * 0.5)).astype(int)
        b_resp = (rng.random(b_size) < (0.30 + acuity_factor * 0.4)).astype(int)
        b_aki = (rng.random(b_size) < (0.25 + acuity_factor * 0.3)).astype(int)
        b_cardiac = (rng.random(b_size) < (0.12 + acuity_factor * 0.2)).astype(int)
        
        mortality_base = 0.08 + 0.10 * (b_sepsis + b_resp + b_aki + b_cardiac)
        b_mortality = (rng.random(b_size) < mortality_base).astype(int)
        
        total_sepsis += b_sepsis.sum()
        total_resp += b_resp.sum()
        total_aki += b_aki.sum()
        total_cardiac += b_cardiac.sum()
        total_mortality += b_mortality.sum()

        b_outcomes_df = pd.DataFrame({
            'stay_id': b_stay_ids,
            'hadm_id': b_hadms,
            'sepsis': b_sepsis,
            'respiratory_failure': b_resp,
            'aki': b_aki,
            'cardiac': b_cardiac,
            'mortality': b_mortality,
            'sepsis_onset_time': _onset_times(b_sepsis, b_intimes, b_los_hours, rng),
            'resp_failure_onset_time': _onset_times(b_resp, b_intimes, b_los_hours, rng),
            'aki_onset_time': _onset_times(b_aki, b_intimes, b_los_hours, rng),
            'cardiac_onset_time': _onset_times(b_cardiac, b_intimes, b_los_hours, rng),
            'death_time': _onset_times(b_mortality, b_intimes, b_los_hours, rng),
        })

        # Interventions
        b_vasopressor = (rng.random(b_size) < (0.1 + b_sepsis * 0.6 + b_cardiac * 0.4)).astype(int)
        b_antibiotic = (rng.random(b_size) < (0.3 + b_sepsis * 0.6)).astype(int)
        b_mech_vent = (rng.random(b_size) < (0.1 + b_resp * 0.7)).astype(int)
        b_fluid_bal = rng.normal(500, 1500, b_size) + b_sepsis * 2000 + b_aki * 1000
        b_diuretic = (rng.random(b_size) < (0.2 + b_aki * 0.5 + b_cardiac * 0.4)).astype(int)
        
        b_interventions_df = pd.DataFrame({
            'stay_id': b_stay_ids,
            'vasopressor_use': b_vasopressor,
            'antibiotic_use': b_antibiotic,
            'mechanical_ventilation': b_mech_vent,
            'fluid_balance_ml': np.round(b_fluid_bal, 1),
            'diuretic_use': b_diuretic
        })

        # Vitals — generate hourly for first 24 hours only (feature engineering window)
        vitals_rows = []
        for i in range(b_size):
            hours = int(b_los_hours[i])
            n_measurements = min(24, hours)  # First 24 hours only
            
            has_sepsis = b_sepsis[i]
            has_resp = b_resp[i]
            has_cardiac = b_cardiac[i]
            
            for h in range(n_measurements):
                time = b_intimes[i] + pd.Timedelta(hours=h)
                trend_factor = h / 24.0  # Progressive deterioration within 24h window
                
                for vital_name, vdef in VITAL_SIGN_DEFS.items():
                    shift = 0
                    if has_sepsis:
                        if vital_name in ('HR', 'RR', 'Temp'): shift += trend_factor * vdef['std'] * 1.5
                        if vital_name in ('SBP', 'MAP'): shift -= trend_factor * vdef['std'] * 1.5
                    if has_resp:
                        if vital_name == 'SpO2': shift -= trend_factor * vdef['std'] * 1.5
                        if vital_name in ('FiO2', 'RR'): shift += trend_factor * vdef['std'] * 1.5
                    if has_cardiac:
                        if vital_name == 'HR': shift += trend_factor * vdef['std'] * 1.0
                        if vital_name == 'SBP': shift -= trend_factor * vdef['std'] * 1.0

                    value = np.clip(
                        rng.normal(vdef['mean'] + shift, vdef['std']),
                        vdef['clip'][0], vdef['clip'][1]
                    )
                    vitals_rows.append({
                        'subject_id': b_subjects[i],
                        'hadm_id': b_hadms[i],
                        'stay_id': b_stay_ids[i],
                        'itemid': vdef['itemid'],
                        'charttime': time,
                        'valuenum': round(value, 2),
                        'valueuom': vdef['unit'],
                    })
        b_vitals_df = pd.DataFrame(vitals_rows)
        total_vitals += len(b_vitals_df)

        # Labs
        labs_rows = []
        for i in range(b_size):
            hours = min(24, int(b_los_hours[i]))  # First 24h only
            lab_interval = rng.integers(6, 13)
            n_lab_draws = max(1, hours // lab_interval)
            
            has_sepsis = b_sepsis[i]
            has_aki = b_aki[i]

            for draw in range(n_lab_draws):
                h = draw * lab_interval
                time = b_intimes[i] + pd.Timedelta(hours=h)

                for lab_name, ldef in LAB_VALUE_DEFS.items():
                    value = _generate_lab_value(ldef, 1, rng)[0]
                    trend = h / max(hours, 1)
                    
                    if has_aki and lab_name in ('Creatinine', 'BUN', 'Potassium'):
                        if lab_name == 'Creatinine': value += trend * 2.0
                        if lab_name == 'BUN': value += trend * 15.0
                        if lab_name == 'Potassium': value += trend * 1.5
                        
                    if has_sepsis and lab_name in ('WBC', 'Lactate', 'Procalcitonin'):
                        if lab_name == 'WBC': value += trend * 10.0
                        if lab_name == 'Lactate': value += trend * 3.0
                        if lab_name == 'Procalcitonin': value += trend * 2.0

                    labs_rows.append({
                        'labevent_id': lab_event_id,
                        'subject_id': b_subjects[i],
                        'hadm_id': b_hadms[i],
                        'stay_id': b_stay_ids[i],
                        'itemid': ldef['itemid'],
                        'charttime': time,
                        'valuenum': round(max(0, value), 2),
                        'valueuom': ldef['unit'],
                    })
                    lab_event_id += 1
        b_labs_df = pd.DataFrame(labs_rows)
        total_labs += len(b_labs_df)

        # Write/append to CSV
        mode = 'w' if b == 0 else 'a'
        header = True if b == 0 else False
        
        b_stays_df.to_csv(out_dir / 'eligible_icustays.csv', mode=mode, header=header, index=False)
        b_outcomes_df.to_csv(out_dir / 'outcome_labels.csv', mode=mode, header=header, index=False)
        b_interventions_df.to_csv(out_dir / 'interventions.csv', mode=mode, header=header, index=False)
        b_vitals_df.to_csv(out_dir / 'vitals_chartevents.csv', mode=mode, header=header, index=False)
        b_labs_df.to_csv(out_dir / 'lab_values.csv', mode=mode, header=header, index=False)

    logger.info("=" * 60)
    logger.info("SYNTHETIC DATA GENERATION COMPLETE")
    logger.info("=" * 60)
    logger.info(f"  Output directory : {out_dir.resolve()}")
    logger.info(f"  Total ICU stays  : {n_samples:,}")
    logger.info(f"  Total vitals     : {total_vitals:,}")
    logger.info(f"  Total labs       : {total_labs:,}")
    logger.info("-" * 60)
    logger.info("  Outcome Distributions:")
    logger.info(f"    Sepsis              : {total_sepsis:>6d} ({(total_sepsis/n_samples)*100:.1f}%)")
    logger.info(f"    Respiratory Failure : {total_resp:>6d} ({(total_resp/n_samples)*100:.1f}%)")
    logger.info(f"    AKI                 : {total_aki:>6d} ({(total_aki/n_samples)*100:.1f}%)")
    logger.info(f"    Cardiac             : {total_cardiac:>6d} ({(total_cardiac/n_samples)*100:.1f}%)")
    logger.info(f"    Mortality           : {total_mortality:>6d} ({(total_mortality/n_samples)*100:.1f}%)")
    logger.info("=" * 60)


def generate_sample_from_real_data(output_dir: str) -> None:
    """
    Sample from real data.
    """
    raw_csv = Path('data/raw/eligible_icustays.csv')
    if not raw_csv.exists():
        logger.warning("Real data not found at %s. Falling back to synthetic generation.", raw_csv)
        generate_synthetic_data(output_dir)
        return

    logger.info("Sampling 1,000 stays from real data...")
    cohort = pd.read_csv(raw_csv)
    sample = cohort.sample(n=min(1000, len(cohort)), random_state=42)

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    sample.to_csv(out_dir / 'eligible_icustays.csv', index=False)
    logger.info(f"  ✓ Sampled {len(sample)} stays from {len(cohort)} total")
    logger.info("  Note: Vital signs and labs require database connection (not extracted in sample mode)")


def main():
    """Main entry point for sample data generation."""
    parser = argparse.ArgumentParser(
        description='Generate sample data for ICU Deterioration Prediction System',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        '--mode', choices=['synthetic', 'sample'], default='synthetic',
        help='Generation mode: synthetic (fake data) or sample (from real data)'
    )
    parser.add_argument(
        '--output-dir', type=str, default='data/raw',
        help='Output directory for generated files'
    )
    parser.add_argument(
        '--n-samples', type=int, default=50000,
        help='Number of ICU stays to generate'
    )
    parser.add_argument(
        '--batch-size', type=int, default=5000,
        help='Batch size for generation'
    )
    args = parser.parse_args()

    start_time = datetime.now()
    logger.info(f"Starting sample data generation (mode={args.mode})...")

    if args.mode == 'synthetic':
        generate_synthetic_data(args.output_dir, args.n_samples, args.batch_size)
    else:
        generate_sample_from_real_data(args.output_dir)

    elapsed = (datetime.now() - start_time).total_seconds()
    logger.info(f"Completed in {elapsed:.1f} seconds")


if __name__ == '__main__':
    main()
