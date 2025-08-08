# TRE Data Preparation Guide for QRISK3 Population Processing

## Overview

This guide explains how to prepare TRE (Trusted Research Environment) data for QRISK3 population-scale cardiovascular risk assessment. The system handles multiple data sources with different patient IDs and extracts the required QRISK3 variables.

## Quick Start

### 1. Create Configuration File
```bash
python prepare_tre_data_for_qrisk3.py --create-config
```

### 2. Edit Configuration
Modify `tre_data_config.json` with your actual file paths:

```json
{
  "demographic_file": "path/to/your/demographics.txt",
  "clinical_files": {
    "bmi": "path/to/BMI_data.csv",
    "sbp": "path/to/SBP_data.csv", 
    "hdl_cholesterol": "path/to/HDL_data.csv",
    "ldl_cholesterol": "path/to/LDL_data.csv"
  },
  "drug_file": "path/to/prescriptions.csv"
}
```

### 3. Run Data Preparation
```bash
python prepare_tre_data_for_qrisk3.py --config tre_data_config.json --output qrisk3_ready_data.csv
```

### 4. Run QRISK3 Calculation
```bash
python process_population_qrisk3.py qrisk3_ready_data.csv qrisk3_results.csv
```

## Data Requirements

### Required Input Files

#### 1. Demographics File (e.g., `demog_all2.txt`)
**Must contain:**
- `LinkId` - Patient identifier
- `BirthDate` - For age calculation
- `CurrentGender_Mapped` - 'Male' or 'Female'
- `Postcode` - For deprivation scoring
- `Ethnicity_Mapped` - Ethnicity description
- `CurrentTobaccoNicotineConsumptionStatus_Mapped` - Smoking status

**Optional columns:**
- `BMI`, `SystolicBloodPressure` - Will be supplemented from clinical files
- `DiabetesMellitusType_Mapped` - Diabetes type
- `Hypertension_Mapped` - Hypertension status
- `DeprivationQuintile` - Townsend deprivation score

#### 2. Clinical Data Files
Each file should contain:
- `LinkId` - Patient identifier  
- `DataItemDate` - Measurement date (most recent used)
- Numeric value column (varies by file type)

**Expected files:**
- **BMI:** Columns like `bmiNumeric`, `valueNumeric`
- **SBP:** Columns like `sbpNumeric`, `MappedDataItemValue` 
- **HDL/LDL Cholesterol:** Columns like `feature_Numeric`, `MappedDataItemValue`
- **Creatinine/eGFR:** For kidney function assessment

#### 3. Drug Prescription File (e.g., `all_drugs_categorical_cols.csv`)
- `LinkId` - Patient identifier
- `PrescriptionDateTime` - Prescription date
- Binary columns for drug classes (1=prescribed, 0=not prescribed):
  - `betablockers_prescribed`
  - `ace_inhibitors_prescribed`
  - `statin_drugs_prescribed`
  - etc.

## QRISK3 Variable Mapping

### Core Demographics
| QRISK3 Variable | TRE Source | Mapping Logic |
|-----------------|------------|---------------|
| `age` | `BirthDate` | Current date - birth date |
| `gender` | `CurrentGender_Mapped` | Male→'M', Female→'F' |
| `ethnicity` | `Ethnicity_Mapped` | See ethnicity mapping table |
| `smoking_status` | `CurrentTobaccoNicotineConsumptionStatus_Mapped` | See smoking mapping table |

### Clinical Measurements
| QRISK3 Variable | TRE Source | Notes |
|-----------------|------------|-------|
| `bmi` | BMI files or demographics | Most recent value |
| `sbp` | SBP files or demographics | Systolic blood pressure |
| `cholesterol_ratio` | HDL + LDL files | Total chol / HDL ratio |

### Medical Conditions
Most conditions default to 0 (not present) unless evidence found in:
- Demographics file medical history columns
- Drug prescription patterns (e.g., antihypertensives → treated hypertension)
- Specific condition files (if available)

## Ethnicity Mapping

| TRE Description | QRISK3 Code |
|-----------------|-------------|
| White - Scottish/British/Irish/Other | 0 |
| Indian | 1 |
| Pakistani | 2 |
| Bangladeshi | 3 |
| Other Asian | 4 |
| Caribbean | 5 |
| Black African | 6 |
| Chinese | 7 |
| Other ethnic group | 8 |
| Mixed | 9 |

## Smoking Status Mapping

| TRE Description | QRISK3 Code |
|-----------------|-------------|
| Never smoked | 0 |
| Ex-smoker | 1 |
| Light smoker / Current smoker | 2 |
| Moderate smoker | 3 |
| Heavy smoker | 4 |

## Data Quality and Validation

### Automatic Validation Steps
1. **Age Range:** 25-84 years (QRISK3 validated range)
2. **BMI Range:** 15-70 kg/m² (removes extreme outliers)
3. **SBP Range:** 70-250 mmHg (physiologically reasonable)
4. **Cholesterol Ratio:** 1.0-15.0 (removes calculation errors)
5. **Required Fields:** Subject ID, age, gender must be present

### Data Quality Checks
- **Missing Data Handling:** Optional variables default to 0/No
- **Outlier Detection:** Extreme values are flagged and excluded
- **Date Consistency:** Most recent measurements are used when multiple exist
- **ID Matching:** Subjects must have demographic data to be included

## Common Issues and Solutions

### Issue 1: No subjects retained after validation
**Cause:** Missing critical data (BMI, SBP, cholesterol)
**Solution:** 
- Check file paths in configuration
- Verify column names match expected patterns
- Use `--validate-only` flag to debug

### Issue 2: Low cholesterol ratio calculation success
**Cause:** Different patient IDs in HDL vs LDL files
**Solution:**
- Ensure consistent LinkId across all clinical files
- Consider using total cholesterol if available
- Manually verify cholesterol data quality

### Issue 3: Age calculation errors
**Cause:** Inconsistent date formats in demographics
**Solution:**
- Check `BirthDate` format (should be YYYY-MM-DD)
- Handle missing birth dates appropriately

## Performance Considerations

### For Large Datasets (>100K subjects)
- Use chunked processing in QRISK3 calculation
- Monitor memory usage during data combination
- Consider processing subsets if memory limited

### Typical Processing Times
- **Data Preparation:** ~1-5 minutes for 100K subjects
- **QRISK3 Calculation:** ~30 seconds for 100K subjects (vectorized)
- **Total Pipeline:** ~2-10 minutes depending on data complexity

## Example Workflow

```bash
# 1. Set up configuration
python prepare_tre_data_for_qrisk3.py --create-config

# 2. Edit tre_data_config.json with your file paths

# 3. Validate data without processing (debugging)
python prepare_tre_data_for_qrisk3.py --config tre_data_config.json --output test.csv --validate-only

# 4. Full data preparation
python prepare_tre_data_for_qrisk3.py --config tre_data_config.json --output qrisk3_input.csv

# 5. Calculate QRISK3 scores
python process_population_qrisk3.py qrisk3_input.csv qrisk3_results.csv

# 6. For large datasets, use chunking
python process_population_qrisk3.py qrisk3_input.csv qrisk3_results.csv --chunk-size 50000
```

## Output Format

### Data Preparation Output (`qrisk3_input.csv`)
```csv
subject_id,age,gender,bmi,sbp,cholesterol_ratio,ethnicity,smoking_status,family_history_cvd,atrial_fibrillation,rheumatoid_arthritis,chronic_kidney_disease,severe_mental_illness,systemic_lupus_erythematosus,treated_hypertension,type1_diabetes,type2_diabetes,migraine,corticosteroids,atypical_antipsychotics,erectile_dysfunction,sbp_variability,townsend_score
2147483861,34,M,22.21,119,4.2,0,2,0,0,0,0,0,0,1,1,0,0,0,0,0,0,3
```

### QRISK3 Results Output (`qrisk3_results.csv`)
```csv
subject_id,qrisk3_score
2147483861,5.67
2147483671,12.34
```

## Support and Troubleshooting

### Log Analysis
The script provides detailed logging:
- `INFO` messages show processing progress
- `WARNING` messages indicate missing optional data
- `ERROR` messages require investigation

### Common Log Messages
- `"Missing column X, setting to default value"` → Normal for optional variables
- `"Could not calculate cholesterol ratios"` → Check HDL/LDL data availability
- `"X/Y subjects retained"` → Shows data quality filtering results

### Getting Help
1. Run with `--validate-only` to debug data issues
2. Check log messages for specific error details
3. Verify input file formats match expectations
4. Ensure all file paths in configuration are correct

## Data Privacy and Security

### TRE Compliance
- All processing happens locally within the TRE
- No external data transmission required
- Input/output files remain in secure environment
- Script can be audited for security compliance

### Recommended Practices
- Keep configuration files secure (contain file paths)
- Regularly clean up intermediate files
- Monitor disk space usage for large datasets
- Follow TRE data governance policies

This system provides a robust, scalable solution for preparing TRE data for population-scale QRISK3 cardiovascular risk assessment.