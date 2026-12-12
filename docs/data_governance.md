# Data Governance Document
**Project:** ICU Patient Deterioration Prediction System
**Version:** v1.0
**Date:** 2026-08-11

## 1. Data Privacy & Compliance
- **MIMIC-IV:** De-identified according to HIPAA Safe Harbor guidelines. Publicly available for research via PhysioNet.
- **eICU-CRD:** De-identified according to HIPAA Safe Harbor guidelines. Publicly available for research via PhysioNet.
- **IRB Approval:** Both datasets are approved for secondary analysis without the need for Institutional Review Board (IRB) approval, provided the PhysioNet Data Use Agreement is followed.
- **Storage Requirements:** All data must be encrypted at rest (AES-256) and strictly access-controlled.
- **Access Control:** Requires username/password + 2FA for database access. Individual PhysioNet credentials are required for all team members.
- **Data Sharing:** Data must NOT be shared outside the approved research team under any circumstances.
- **Re-identification:** No attempts to re-identify patients or institutions are permitted.

## 2. Data Lineage
- **Source 1:** MIMIC-IV v2.0 (Beth Israel Deaconess Medical Center, 2008-2019, ~300K admissions)
- **Source 2:** eICU-CRD v2.0 (208 US hospitals, 2014-2015, ~200K admissions)
- **Processing Pipeline:** 
  Raw CSV → PostgreSQL (`raw_data` schema) → Filtered cohort (`processed_data` schema) → Engineered features (`features` schema)
- **Version Tracking:** All transformations are logged, version-controlled (Git), and fully reproducible.

## 3. Data Dictionary Reference
- **Location:** `/docs/data_dictionary.csv`
- **Scope:** 40+ features across 4 main categories (Vital Signs, Labs, Demographics, Interventions) plus derived features.
- **Maintenance:** Updated continuously with each phase of the project.

## 4. Ethics & Compliance
- **Research Type:** Secondary data analysis of de-identified public datasets.
- **Regulatory Exemption:** No local IRB approval required (per PhysioNet data use agreement).
- **License:** Research conducted strictly under the PhysioNet Credentialed Health Data License 1.5.0.
- **Training:** CITI training (Data or Specimens Only Research) completed for human subjects research.
- **Access Policy:** All team members must apply for and maintain individual PhysioNet access. Shared accounts are strictly prohibited.

## 5. Data Access Log Template
| Date | User | Action | Dataset | Purpose | Approved By |
|---|---|---|---|---|---|
| YYYY-MM-DD | Jane Doe | DB Import | MIMIC-IV v2.0 | Populate `raw_data` schema | PI Name |
| YYYY-MM-DD | John Smith | Cohort Extract | Processed | Train prediction model v1 | PI Name |
| | | | | | |

## 6. Data Retention & Disposal
- **Retention:** Raw data will be retained for the duration of the research project. Processed data is versioned and archived for reproducibility.
- **Disposal:** Secure deletion (wiping) of all local copies and database instances when the project officially concludes, compliant with institutional IT policies.

## 7. Incident Response
- **Procedure:** Immediate suspension of access for compromised accounts. Notify the institutional Data Privacy Officer and PhysioNet administration within 24 hours of suspected breach or misuse.
- **Contact:** Data Governance Officer (Governance_Officer@institution.edu)
