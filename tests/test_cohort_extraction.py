import pytest
import pandas as pd
import numpy as np

# In a real scenario, these tests would validate the SQL logic by running it against a test DB
# or by replicating the filtering logic on a dataframe. Here we test the equivalent dataframe filtering logic.

@pytest.fixture
def sample_cohort():
    return pd.DataFrame({
        'stay_id': [1, 2, 3, 4, 5],
        'age': [17, 45, 80, 25, 65],
        'los': [0.2, 5.0, 10.0, 400.0, 3.0], # LOS in days
        'seq_num': [1, 1, 2, 1, 1], # 1 means first stay
        'vitals_missing_pct': [0.1, 0.05, 0.0, 0.1, 0.4]
    })

def test_age_filter(sample_cohort):
    filtered = sample_cohort[sample_cohort['age'] >= 18]
    assert len(filtered) == 4
    assert 1 not in filtered['stay_id'].values

def test_los_filter(sample_cohort):
    # LOS >= 12h (0.5 days)
    filtered = sample_cohort[sample_cohort['los'] >= 0.5]
    assert len(filtered) == 4
    assert 1 not in filtered['stay_id'].values

def test_exclusion_los_too_long(sample_cohort):
    # LOS <= 365 days
    filtered = sample_cohort[sample_cohort['los'] <= 365.0]
    assert len(filtered) == 4
    assert 4 not in filtered['stay_id'].values

def test_first_stay_only(sample_cohort):
    filtered = sample_cohort[sample_cohort['seq_num'] == 1]
    assert len(filtered) == 4
    assert 3 not in filtered['stay_id'].values

def test_missing_vitals_exclusion(sample_cohort):
    # Missing vitals <= 30%
    filtered = sample_cohort[sample_cohort['vitals_missing_pct'] <= 0.3]
    assert len(filtered) == 4
    assert 5 not in filtered['stay_id'].values

def test_combined_filters(sample_cohort):
    df = sample_cohort
    filtered = df[
        (df['age'] >= 18) &
        (df['los'] >= 0.5) &
        (df['los'] <= 365.0) &
        (df['seq_num'] == 1) &
        (df['vitals_missing_pct'] <= 0.3)
    ]
    assert len(filtered) == 1
    assert 2 in filtered['stay_id'].values
