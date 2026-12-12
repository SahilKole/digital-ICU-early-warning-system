# Data Directory

This directory stores all project datasets and related resources.

## Subdirectories
- `raw/`: Raw, unprocessed data drops and manual exports.
- `sample/`: Smaller subsets of data used for testing and development.
- `icu_project/`: Main project dataset folder containing core databases.
  - `mimic_iv/`: MIMIC-IV dataset files.
  - `eicu_crd/`: eICU-CRD dataset files.

## Downloading Data
Access to MIMIC-IV and eICU-CRD requires a PhysioNet account and credentialing.
1. Complete the required CITI training on Human Research.
2. Sign the Data Use Agreement on PhysioNet.
3. Download the data using `wget` or the PhysioNet cloud instances.
4. Place the downloaded `.csv.gz` files into the respective `icu_project/mimic_iv/` and `icu_project/eicu_crd/` directories.

## Data Privacy Notice
All datasets used in this project (MIMIC-IV, eICU-CRD) are fully de-identified and conform to the HIPAA Safe Harbor provision. Strict adherence to PhysioNet's DUA is mandatory.

## File Formats
Data is predominantly stored in compressed CSV format (`.csv.gz`). Do not uncompress these files unless explicitly required for external tooling, as the pipeline handles compressed streams efficiently to conserve disk space.
