# QRISK3 Condition Identification Guide

## Overview

This guide explains how to identify QRISK3-relevant medical conditions from ICD-10 diagnostic codes and prescription data in TRE environments. The system creates binary flags for each condition required by the QRISK3 cardiovascular risk calculator.

## Quick Start

### 1. Create Configuration
```bash
python identify_qrisk3_conditions.py --create-config
```

### 2. Edit Configuration
Update `conditions_config.json` with your data file paths:

```json
{
  "icd10_file": "data/diagnoses.csv",
  "prescription_file": "data/prescriptions.csv",
  "settings": {
    "icd10_lookback_years": 10,
    "prescription_lookback_years": 2
  }
}
```

### 3. Identify Conditions
```bash
python identify_qrisk3_conditions.py --config conditions_config.json --output qrisk3_conditions.csv
```

## QRISK3 Conditions Covered

### Primary Conditions (from ICD-10 codes)

| QRISK3 Question | Condition | ICD-10 Codes | Description |
|-----------------|-----------|--------------|-------------|
| **Atrial fibrillation?** | `atrial_fibrillation` | I48, I48.0-I48.9 | Atrial fibrillation and flutter |
| **Chronic kidney disease (stage 3, 4 or 5)?** | `chronic_kidney_disease` | N18.3-N18.6, N19, Z49, Z94.0 | CKD stages 3-5, dialysis, transplant |
| **Rheumatoid arthritis?** | `rheumatoid_arthritis` | M05, M06, M05.0-M05.9, M06.0-M06.9 | Rheumatoid arthritis |
| **Systemic lupus erythematosus (SLE)?** | `systemic_lupus_erythematosus` | M32, M32.0-M32.9 | Systemic lupus erythematosus |
| **Do you have migraines?** | `migraine` | G43, G43.0-G43.9 | Migraine |
| **Severe mental illness?** | `severe_mental_illness` | F20, F31, F32.2-F32.3, F33.2-F33.3, F25, F28, F29 | Schizophrenia, bipolar, severe depression |
| **A diagnosis of or treatment for erectile dysfunction?** | `erectile_dysfunction` | N48.4, F52.2 | Erectile dysfunction |
| **Angina or heart attack in a 1st degree relative < 60?** | `family_history_cvd` | Z82.3, Z82.4, Z87.891 | Family history of CVD |

### Drug-Based Conditions (from prescriptions)

| QRISK3 Question | Condition | Drug Classes | BNF Codes |
|-----------------|-----------|--------------|-----------|
| **On blood pressure treatment?** | `treated_hypertension` | ACE inhibitors, ARBs, beta-blockers, CCBs, diuretics | 02.02, 02.04, 02.05, 02.06.02 |
| **On atypical antipsychotic medication?** | `atypical_antipsychotics` | Risperidone, olanzapine, quetiapine, etc. | 04.02.01 |
| **Are you on regular steroid tablets?** | `corticosteroids` | Prednisolone, hydrocortisone, etc. | 06.03.02 |
| **Treatment for erectile dysfunction?** | `erectile_dysfunction` | Sildenafil, tadalafil, etc. | 07.04.05 |

## Input Data Requirements

### ICD-10 Diagnostic Data
**Required columns:**
- `subject_id` (or LinkId, PatientId, PatId)
- `icd10_code` (or ICD10Code, DiagnosisCode, Code)

**Optional columns:**
- `diagnosis_date` (or DiagnosisDate, EventDate, Date) - for time filtering

**Example format:**
```csv
subject_id,diagnosis_date,icd10_code
12345,2023-01-15,I48.0
12345,2022-06-20,M05.9
67890,2023-03-10,N18.4
```

### Prescription Data
**Required columns:**
- `subject_id` (or LinkId, PatientId, PatId)
- `drug_name` (or DrugName, GenericName, ProductName) OR `bnf_code` (or BNFCode)

**Optional columns:**
- `prescription_date` (or PrescriptionDate, EventDate, Date) - for time filtering

**Example format:**
```csv
subject_id,prescription_date,drug_name,bnf_code
12345,2023-01-15,Lisinopril,02.05.05.01
12345,2023-02-20,Prednisolone,06.03.02
67890,2023-03-10,Risperidone,04.02.01
```

## Detailed ICD-10 Code Mappings

### Atrial Fibrillation (I48)
- **I48** - Atrial fibrillation and atrial flutter
- **I48.0** - Paroxysmal atrial fibrillation  
- **I48.1** - Persistent atrial fibrillation
- **I48.2** - Chronic atrial fibrillation
- **I48.3** - Typical atrial flutter
- **I48.4** - Atypical atrial flutter
- **I48.9** - Atrial fibrillation and atrial flutter, unspecified

### Chronic Kidney Disease (N18-N19)
- **N18.3** - Chronic kidney disease, stage 3 (moderate)
- **N18.4** - Chronic kidney disease, stage 4 (severe)  
- **N18.5** - Chronic kidney disease, stage 5 (failure)
- **N18.6** - End stage renal disease
- **N19** - Unspecified kidney failure
- **Z49** - Care involving dialysis
- **Z94.0** - Kidney transplant status

### Rheumatoid Arthritis (M05-M06)
- **M05** - Rheumatoid arthritis with rheumatoid factor
- **M06** - Other rheumatoid arthritis
- Including all subcategories (M05.0-M05.9, M06.0-M06.9)

### Severe Mental Illness
**Schizophrenia (F20):**
- F20.0 - Paranoid schizophrenia
- F20.1 - Hebephrenic schizophrenia  
- F20.2 - Catatonic schizophrenia
- F20.3 - Undifferentiated schizophrenia
- F20.5 - Residual schizophrenia
- F20.6 - Simple schizophrenia
- F20.8 - Other schizophrenia
- F20.9 - Schizophrenia, unspecified

**Bipolar Disorder (F31):**
- All subcategories F31.0-F31.9

**Severe Depression:**
- F32.2 - Severe depressive episode without psychotic symptoms
- F32.3 - Severe depressive episode with psychotic symptoms  
- F33.2 - Recurrent depressive disorder, current episode severe without psychotic symptoms
- F33.3 - Recurrent depressive disorder, current episode severe with psychotic symptoms

## Configuration Options

### Time Windows
```json
{
  "settings": {
    "icd10_lookback_years": 10,        // How far back to look for diagnoses
    "prescription_lookback_years": 2,   // How far back to look for prescriptions
    "include_family_history": true,     // Include family history codes
    "generate_summary_report": true     // Print prevalence statistics
  }
}
```

### Custom Column Mappings
```json
{
  "column_mappings": {
    "icd10_columns": {
      "subject_id": ["LinkId", "PatientId", "PatId"],
      "diagnosis_date": ["DiagnosisDate", "EventDate", "Date"],
      "icd10_code": ["ICD10Code", "DiagnosisCode", "Code"]
    },
    "prescription_columns": {
      "subject_id": ["LinkId", "PatientId", "PatId"],
      "prescription_date": ["PrescriptionDate", "EventDate", "Date"],
      "drug_name": ["DrugName", "GenericName", "ProductName"],
      "bnf_code": ["BNFCode", "BNF_Code"]
    }
  }
}
```

## Output Format

The script produces a CSV file with binary flags (0/1) for each condition:

```csv
subject_id,atrial_fibrillation,chronic_kidney_disease,rheumatoid_arthritis,systemic_lupus_erythematosus,severe_mental_illness,migraine,treated_hypertension,atypical_antipsychotics,corticosteroids,erectile_dysfunction,family_history_cvd
12345,1,0,1,0,0,0,1,0,1,0,0
67890,0,1,0,0,0,1,1,0,0,0,0
```

## Usage Examples

### Basic Usage
```bash
# Create config template
python identify_qrisk3_conditions.py --create-config

# Edit conditions_config.json with your file paths

# Identify conditions
python identify_qrisk3_conditions.py --config conditions_config.json --output conditions.csv
```

### Summary Report Only
```bash
# Generate prevalence statistics without saving file
python identify_qrisk3_conditions.py --config conditions_config.json --output temp.csv --summary-only
```

### Integration with QRISK3 Pipeline
```bash
# 1. Prepare demographic/clinical data
python prepare_tre_data_for_qrisk3.py --config tre_data_config.json --output demographics.csv

# 2. Identify conditions
python identify_qrisk3_conditions.py --config conditions_config.json --output conditions.csv

# 3. Merge datasets (using pandas or similar)
# This step combines demographics.csv and conditions.csv on subject_id

# 4. Calculate QRISK3 scores
python process_population_qrisk3.py merged_data.csv qrisk3_results.csv
```

## Data Merging Strategy

To combine condition flags with demographic data:

```python
import pandas as pd

# Load datasets
demographics = pd.read_csv('demographics.csv')
conditions = pd.read_csv('conditions.csv')

# Merge on subject_id
merged = pd.merge(demographics, conditions, on='subject_id', how='left')

# Fill missing condition flags with 0 (no condition)
condition_cols = ['atrial_fibrillation', 'chronic_kidney_disease', 'rheumatoid_arthritis', 
                  'systemic_lupus_erythematosus', 'severe_mental_illness', 'migraine',
                  'treated_hypertension', 'atypical_antipsychotics', 'corticosteroids', 
                  'erectile_dysfunction', 'family_history_cvd']

for col in condition_cols:
    if col in merged.columns:
        merged[col] = merged[col].fillna(0).astype(int)

# Save merged dataset
merged.to_csv('qrisk3_complete_data.csv', index=False)
```

## Quality Assurance

### Expected Prevalence Rates
Based on UK population studies, expect these approximate prevalence rates:

| Condition | Expected Prevalence | High-Risk Populations |
|-----------|--------------------|-----------------------|
| Atrial fibrillation | 1-2% | Higher in elderly (>75y) |
| Chronic kidney disease | 3-5% | Higher in diabetes/hypertension |
| Rheumatoid arthritis | 0.5-1% | More common in women |
| Severe mental illness | 1-3% | Varies by healthcare setting |
| Migraine | 10-15% | More common in women |
| Treated hypertension | 15-25% | Increases with age |

### Data Quality Checks
1. **Missing codes:** Check for subjects with no ICD-10 codes
2. **Code validity:** Verify ICD-10 codes follow standard format
3. **Date consistency:** Ensure diagnosis dates are reasonable
4. **Prevalence validation:** Compare against expected population rates
5. **Multi-morbidity patterns:** Check for realistic condition combinations

## Troubleshooting

### Common Issues

**1. Low condition prevalence**
- Check ICD-10 code format (remove dots: I48.0 → I480)
- Verify column name mappings in config
- Consider increasing lookback years

**2. No prescription-based conditions identified**
- Check drug name spelling and case sensitivity
- Verify BNF code format
- Check if prescription data includes generic names

**3. Column not found errors**  
- Review column_mappings in config file
- Check actual column names in your data files
- Ensure subject_id column exists and is consistent

**4. Memory issues with large datasets**
- Process ICD-10 and prescription data separately
- Use chunked processing for very large files
- Filter to relevant time periods before processing

### Performance Optimization

For large datasets (>1M records):
- **Pre-filter data:** Remove old diagnoses/prescriptions before processing
- **Use efficient data types:** Convert subject_id to category if repeated
- **Batch processing:** Process subsets of subjects if memory constrained
- **Index optimization:** Ensure subject_id columns are indexed

## Clinical Validation

### Validation Strategies
1. **Manual chart review:** Sample random subjects for manual validation
2. **Clinical expert review:** Have clinicians review condition definitions
3. **Cross-validation:** Compare with existing condition registries
4. **Temporal validation:** Check condition onset dates make clinical sense

### Documentation Requirements
- Document code selection rationale
- Record any modifications to standard ICD-10 mappings  
- Note data source limitations and exclusions
- Maintain audit trail of processing decisions

This system provides comprehensive, auditable identification of QRISK3-relevant conditions from routine healthcare data.