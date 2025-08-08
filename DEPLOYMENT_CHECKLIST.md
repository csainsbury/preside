# TRE Deployment Checklist

## Pre-Deployment Validation

### ✅ Package Contents
- [ ] `qrisk3_vectorized.py` - Core calculation engine
- [ ] `process_population_qrisk3.py` - Population processing script
- [ ] `prepare_tre_data_for_qrisk3.py` - Data preparation tool
- [ ] `identify_qrisk3_conditions.py` - Condition identification tool
- [ ] `merge_qrisk3_data.py` - Data merging utility
- [ ] `install_and_test.py` - Installation test script
- [ ] `sample_population_data.csv` - Test data
- [ ] `requirements.txt` - Dependencies
- [ ] `README.md` - Main documentation
- [ ] `TRE_DATA_PREPARATION_GUIDE.md` - Data prep guide
- [ ] `QRISK3_CONDITIONS_GUIDE.md` - Conditions guide
- [ ] `POPULATION_QRISK3_README.md` - Technical details

### ✅ System Requirements Check
- [ ] Python 3.8+ available
- [ ] pandas library available
- [ ] numpy library available
- [ ] Sufficient memory (4GB+ recommended)
- [ ] Write permissions in working directory

## TRE Installation Steps

### 1. Environment Setup
```bash
# Check Python version
python --version  # Should be 3.8+

# Install dependencies (if not already available)
pip install pandas numpy

# Or use conda
conda install pandas numpy
```

### 2. Package Deployment
```bash
# Extract/copy all files to TRE working directory
# Ensure all Python files have execute permissions
chmod +x *.py
```

### 3. Installation Test
```bash
# Run installation and test script
python install_and_test.py

# Expected output:
# ✓ Dependencies OK
# ✓ Sample data valid
# ✓ QRISK3 calculation successful
# ✓ Configuration files created
```

## Data Preparation Workflow

### 1. Data File Inventory
Document your available data files:
- [ ] Demographics file (age, gender, ethnicity, etc.)
- [ ] Clinical measurements files (BMI, BP, cholesterol)
- [ ] ICD-10 diagnostic codes file
- [ ] Prescription/drug codes file

### 2. Configuration Setup
```bash
# Create config templates
python prepare_tre_data_for_qrisk3.py --create-config
python identify_qrisk3_conditions.py --create-config

# Edit configurations with your file paths:
# - tre_data_config.json
# - conditions_config.json
```

### 3. Data Validation
```bash
# Test data preparation (without full processing)
python prepare_tre_data_for_qrisk3.py --config tre_data_config.json --output test.csv --validate-only
python identify_qrisk3_conditions.py --config conditions_config.json --output test.csv --summary-only
```

## Production Processing

### 1. Full Data Pipeline
```bash
# Step 1: Prepare demographic/clinical data
python prepare_tre_data_for_qrisk3.py --config tre_data_config.json --output demographics.csv

# Step 2: Identify medical conditions
python identify_qrisk3_conditions.py --config conditions_config.json --output conditions.csv

# Step 3: Merge datasets
python merge_qrisk3_data.py --demographics demographics.csv --conditions conditions.csv --output qrisk3_input.csv

# Step 4: Calculate QRISK3 scores
python process_population_qrisk3.py qrisk3_input.csv qrisk3_results.csv --chunk-size 50000
```

### 2. Quality Assurance Checks
- [ ] Verify processing logs show reasonable exclusion rates (<20%)
- [ ] Check QRISK3 score distribution (expect 60-70% <10% risk)
- [ ] Validate condition prevalence rates against population norms
- [ ] Test subset against QRISK.org calculator for validation

## Troubleshooting

### Common Issues

**Memory Errors:**
```bash
# Reduce chunk size
python process_population_qrisk3.py data.csv results.csv --chunk-size 10000
```

**Missing Data:**
```bash
# Debug with validation mode
python prepare_tre_data_for_qrisk3.py --config config.json --output test.csv --validate-only
```

**Low Processing Success Rate:**
```bash
# Check with debug logging
python process_population_qrisk3.py data.csv results.csv --log-level DEBUG
```

### Performance Optimization
- [ ] Use chunked processing for >50K subjects
- [ ] Monitor memory usage during processing
- [ ] Consider running multiple smaller batches if memory constrained

## Security & Compliance

### Data Governance
- [ ] All processing remains within TRE environment
- [ ] No external data transmission occurs
- [ ] Processing logs available for audit
- [ ] Intermediate files can be securely deleted after processing

### Output Files
- [ ] `qrisk3_results.csv` - Main output with subject_id and QRISK3 scores
- [ ] Processing logs for audit trail
- [ ] Summary statistics for quality assurance

## Validation Requirements

### Technical Validation
- [ ] Test calculation accuracy with known cases
- [ ] Verify all QRISK3 coefficients implemented correctly
- [ ] Confirm age/gender-specific calculations working
- [ ] Validate condition identification accuracy

### Clinical Validation
- [ ] Review condition prevalence rates
- [ ] Check QRISK3 score distribution reasonableness
- [ ] Validate high-risk case identification
- [ ] Compare subset results with QRISK.org calculator

## Success Criteria

### Processing Success
- [ ] >80% of input subjects successfully processed
- [ ] QRISK3 scores in valid range (0-100%)
- [ ] Reasonable risk distribution in population
- [ ] Processing completes without errors

### Data Quality
- [ ] Condition prevalence rates within expected ranges
- [ ] Age/gender distributions match source data
- [ ] Clinical measurements within physiological ranges
- [ ] Multi-morbidity patterns appear realistic

### Performance
- [ ] Processing time acceptable for dataset size
- [ ] Memory usage within system constraints
- [ ] No system crashes or resource exhaustion

## Post-Processing

### Results Analysis
- [ ] Calculate summary statistics
- [ ] Generate prevalence reports
- [ ] Identify high-risk populations
- [ ] Create visualizations if needed

### Documentation
- [ ] Document any processing exclusions
- [ ] Record data quality issues encountered
- [ ] Note any parameter modifications made
- [ ] Maintain audit trail of all processing steps

---

**Deployment Complete!** 

Your TRE environment is now ready for population-scale QRISK3 cardiovascular risk assessment.