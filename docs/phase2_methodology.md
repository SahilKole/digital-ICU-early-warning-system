# Phase 2 Methodology: Data Preprocessing and Feature Engineering

## 1. Overview
- **Purpose**: Transform raw clinical measurements into ML-ready time-series sequences for predicting patient deterioration.
- **Pipeline**: Raw Data -> Pivot -> Clean -> Impute -> Engineer Features -> Create Sequences -> Split

## 2. Data Preprocessing
- **Pivoting Strategy**: Data is converted from long-format (one row per measurement) to wide-format. Time stamps are floored to hourly buckets, computing the mean if multiple measurements occur within the same hour.
- **Outlier Handling**: Measurements outside known physiological bounds are clipped.
- **Missing Data Imputation**: 
  1. Forward-fill: Carries forward the last known measurement.
  2. Backward-fill: Fills initial gaps using the first available subsequent measurement.
  3. Population Median: Replaces entirely missing columns for a patient with the dataset-wide median.

## 3. Feature Engineering
- **Shock Index** and **qSOFA** (and others): Engineered to provide clinical context.
- **Rolling Statistics** (mean, std, min, max): Calculated over various windows (e.g., 3, 6, 12 hours) to capture variability and trends.
- **Delta Features**: Hour-over-hour differences to capture the rate of change.
- **Trend Features**: Linear slopes calculated over rolling windows using polynomial fitting to capture trajectory directionality.
- **Temporal Features**: Hours since admission, time-of-day sine/cosine embeddings, and night shift flags to encode circadian rhythms.

## 4. Sequence Creation
- **Sliding Window**: Sequences of W=24 hours are generated using a 1-hour stride.
- **Prediction Horizon**: The target events are predicted P=6 hours into the future.
- **Padding**: For stays shorter than the 24-hour window, time steps are zero-padded at the beginning.
- **Alignment**: Labels are aligned such that the outcome occurs within [t, t+P].

## 5. Data Splitting
- **Patient-level Split**: Splitting is strictly performed on `stay_id` to prevent data leakage (since adjacent windows of the same patient are highly correlated).
- **Ratios**: 70% Train, 15% Validation, 15% Test.
- **Stratification**: The split preserves the target distribution (mortality) across the subsets.

## 6. Normalization
- **Z-score Standardization**: Using `StandardScaler`.
- **Fitted** strictly on the training data.
- **Applied** to validation and test sets using the saved scaler for inference integrity.

## 7. Expected Output
- Tensors of shape (N, 24, F) where N is the total number of windows and F is the number of features.
- A summary of feature breakdown and class distribution will be provided in model reports.

```mermaid
graph TD;
    A[Raw Data] --> B[Pivot Long to Wide];
    B --> C[Clip Outliers];
    C --> D[Impute Missing Values];
    D --> E[Engineer Features];
    E --> F[Create Sliding Sequences];
    F --> G[Patient Stratified Split];
    G --> H[Train / Val / Test Sets];
```
