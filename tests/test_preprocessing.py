import pytest
import pandas as pd
import numpy as np
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'scripts', 'utils')))
from preprocessing import (
    pivot_long_to_wide, clip_outliers, impute_missing, compute_rolling_features,
    compute_delta_features, create_sequences, patient_stratified_split, encode_demographics
)

def test_pivot_long_to_wide():
    df = pd.DataFrame({
        'stay_id': [1, 1],
        'itemid': [220045, 220050],
        'charttime': ['2100-01-01 10:15:00', '2100-01-01 10:30:00'],
        'valuenum': [80, 120]
    })
    mapping = {220045: 'hr', 220050: 'sbp'}
    wide = pivot_long_to_wide(df, mapping)
    assert 'hr' in wide.columns
    assert 'sbp' in wide.columns
    assert wide['hr'].iloc[0] == 80
    assert wide['sbp'].iloc[0] == 120

def test_pivot_aggregation():
    df = pd.DataFrame({
        'stay_id': [1, 1],
        'itemid': [220045, 220045],
        'charttime': ['2100-01-01 10:15:00', '2100-01-01 10:45:00'],
        'valuenum': [80, 90]
    })
    mapping = {220045: 'hr'}
    wide = pivot_long_to_wide(df, mapping)
    assert len(wide) == 1
    assert wide['hr'].iloc[0] == 85

def test_clip_outliers_clips_high():
    df = pd.DataFrame({'hr': [300, 80]})
    clipped, stats = clip_outliers(df)
    assert clipped['hr'].iloc[0] == 250
    assert stats['hr']['n_clipped'] == 1

def test_clip_outliers_clips_low():
    df = pd.DataFrame({'spo2': [-5, 98]})
    clipped, stats = clip_outliers(df)
    assert clipped['spo2'].iloc[0] == 50
    assert stats['spo2']['n_clipped'] == 1

def test_clip_outliers_normal_unchanged():
    df = pd.DataFrame({'hr': [80, 90]})
    clipped, stats = clip_outliers(df)
    assert clipped['hr'].tolist() == [80, 90]
    assert stats['hr']['n_clipped'] == 0

def test_impute_forward_fill():
    df = pd.DataFrame({'stay_id': [1, 1, 1], 'hr': [80, np.nan, np.nan]})
    imputed, _ = impute_missing(df)
    assert imputed['hr'].tolist() == [80, 80, 80]

def test_impute_backward_fill():
    df = pd.DataFrame({'stay_id': [1, 1, 1], 'hr': [np.nan, np.nan, 80]})
    imputed, _ = impute_missing(df)
    assert imputed['hr'].tolist() == [80, 80, 80]

def test_impute_median_fallback():
    df = pd.DataFrame({'stay_id': [1, 1], 'hr': [np.nan, np.nan]})
    # Add another group with valid data to compute median
    df = pd.concat([df, pd.DataFrame({'stay_id': [2], 'hr': [85]})])
    imputed, _ = impute_missing(df)
    assert imputed[imputed['stay_id'] == 1]['hr'].tolist() == [85.0, 85.0]

def test_rolling_features_mean():
    df = pd.DataFrame({'stay_id': [1, 1, 1], 'hr': [80, 90, 100]})
    res = compute_rolling_features(df, ['hr'], windows=[3])
    assert 'hr_rolling_mean_3h' in res.columns
    assert res['hr_rolling_mean_3h'].iloc[2] == 90.0

def test_delta_features():
    df = pd.DataFrame({'stay_id': [1, 1, 1], 'hr': [80, 90, 85]})
    res = compute_delta_features(df, ['hr'])
    assert res['delta_hr'].tolist() == [0.0, 10.0, -5.0]

def test_create_sequences_shape():
    features = pd.DataFrame({
        'stay_id': [1]*30,
        'hour_bucket': pd.date_range('2100-01-01', periods=30, freq='h'),
        'hr': np.random.randn(30)
    })
    labels = pd.DataFrame({'stay_id': [1], 'mortality': [1]})
    X, y, stays = create_sequences(features, labels, window_size=24)
    assert X.shape == (7, 24, 1) # 30 - 24 + 1 = 7
    assert y.shape == (7, 1)
    assert len(stays) == 7

def test_create_sequences_short_stay():
    features = pd.DataFrame({
        'stay_id': [1]*10,
        'hour_bucket': pd.date_range('2100-01-01', periods=10, freq='h'),
        'hr': np.ones(10)
    })
    labels = pd.DataFrame({'stay_id': [1], 'mortality': [1]})
    X, y, stays = create_sequences(features, labels, window_size=24)
    assert X.shape == (1, 24, 1)
    # First 14 should be padded with 0
    assert (X[0, :14, 0] == 0).all()
    assert (X[0, 14:, 0] == 1).all()

def test_patient_split_no_leakage():
    stay_ids = np.array([1, 1, 2, 2, 3, 3, 4, 5, 6, 7])
    labels = np.array([1, 1, 0, 0, 1, 1, 0, 0, 1, 0])
    train, val, test = patient_stratified_split(stay_ids, labels)
    
    train_stays = set(stay_ids[train])
    val_stays = set(stay_ids[val])
    test_stays = set(stay_ids[test])
    
    assert train_stays.isdisjoint(val_stays)
    assert train_stays.isdisjoint(test_stays)
    assert val_stays.isdisjoint(test_stays)

def test_patient_split_ratios():
    stay_ids = np.arange(100)
    labels = np.random.randint(0, 2, size=100)
    train, val, test = patient_stratified_split(stay_ids, labels, train_ratio=0.7, val_ratio=0.15)
    
    # Approx ratios
    assert 60 <= len(train) <= 80
    assert 5 <= len(val) <= 25
    assert 5 <= len(test) <= 25

def test_encode_demographics():
    df = pd.DataFrame({
        'gender': ['M', 'F', 'M'],
        'first_careunit': ['MICU', 'SICU', 'MICU']
    })
    res = encode_demographics(df)
    assert 'gender_M' in res.columns
    assert 'gender_F' in res.columns
    assert 'icu_MICU' in res.columns
    assert 'icu_SICU' in res.columns
    assert res['gender_M'].iloc[0] == 1
    assert res['icu_SICU'].iloc[1] == 1
