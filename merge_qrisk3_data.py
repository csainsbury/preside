#!/usr/bin/env python3
"""
QRISK3 Data Merging Script

Combines demographic/clinical data with identified medical conditions
to create a complete dataset for QRISK3 population processing.

Usage:
    python merge_qrisk3_data.py --demographics demo.csv --conditions cond.csv --output merged.csv

Author: Generated for TRE QRISK3 Implementation
"""

import pandas as pd
import numpy as np
import argparse
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def merge_qrisk3_datasets(demographics_file: str, conditions_file: str, output_file: str):
    """
    Merge demographic/clinical data with condition flags for QRISK3
    """
    
    logger.info("Loading demographic/clinical data...")
    demographics = pd.read_csv(demographics_file)
    logger.info(f"Loaded {len(demographics)} subjects with demographic data")
    
    logger.info("Loading condition flags...")
    conditions = pd.read_csv(conditions_file)
    logger.info(f"Loaded {len(conditions)} subjects with condition data")
    
    # Merge datasets on subject_id
    logger.info("Merging datasets...")
    merged = pd.merge(demographics, conditions, on='subject_id', how='left')
    logger.info(f"Merged dataset contains {len(merged)} subjects")
    
    # Define QRISK3 condition columns
    condition_cols = [
        'family_history_cvd', 'atrial_fibrillation', 'rheumatoid_arthritis', 
        'chronic_kidney_disease', 'severe_mental_illness', 'systemic_lupus_erythematosus',
        'treated_hypertension', 'migraine', 'corticosteroids', 'atypical_antipsychotics', 
        'erectile_dysfunction'
    ]
    
    # Fill missing condition flags with 0 (condition not present)
    for col in condition_cols:
        if col in merged.columns:
            merged[col] = merged[col].fillna(0).astype(int)
            logger.info(f"  {col}: {merged[col].sum()} subjects positive ({100*merged[col].mean():.1f}%)")
        else:
            merged[col] = 0
            logger.warning(f"  {col}: Column not found, setting all to 0")
    
    # Ensure all QRISK3 required columns exist
    required_qrisk3_cols = [
        'subject_id', 'age', 'gender', 'bmi', 'sbp', 'cholesterol_ratio',
        'ethnicity', 'smoking_status', 'family_history_cvd', 'atrial_fibrillation',
        'rheumatoid_arthritis', 'chronic_kidney_disease', 'severe_mental_illness',
        'systemic_lupus_erythematosus', 'treated_hypertension', 'type1_diabetes',
        'type2_diabetes'
    ]
    
    optional_qrisk3_cols = [
        'migraine', 'corticosteroids', 'atypical_antipsychotics', 
        'erectile_dysfunction', 'sbp_variability', 'townsend_score'
    ]
    
    all_qrisk3_cols = required_qrisk3_cols + optional_qrisk3_cols
    
    # Check for missing required columns
    missing_cols = [col for col in all_qrisk3_cols if col not in merged.columns]
    if missing_cols:
        logger.warning(f"Missing QRISK3 columns (will be set to 0): {missing_cols}")
        for col in missing_cols:
            merged[col] = 0
    
    # Select and order QRISK3 columns
    final_merged = merged[all_qrisk3_cols].copy()
    
    # Data quality summary
    logger.info("\\nData Quality Summary:")
    logger.info(f"Total subjects: {len(final_merged)}")
    logger.info(f"Complete cases (no missing critical data): {final_merged[required_qrisk3_cols].dropna().shape[0]}")
    
    # Check for potential data issues
    if 'age' in final_merged.columns:
        age_issues = final_merged[(final_merged['age'] < 25) | (final_merged['age'] > 84)]
        if len(age_issues) > 0:
            logger.warning(f"Age outside QRISK3 range (25-84): {len(age_issues)} subjects")
    
    if 'bmi' in final_merged.columns:
        bmi_issues = final_merged[(final_merged['bmi'] < 15) | (final_merged['bmi'] > 70)]
        if len(bmi_issues) > 0:
            logger.warning(f"BMI outside reasonable range (15-70): {len(bmi_issues)} subjects")
    
    # Save merged dataset
    final_merged.to_csv(output_file, index=False)
    logger.info(f"Merged QRISK3 dataset saved to {output_file}")
    
    return final_merged


def main():
    parser = argparse.ArgumentParser(description='Merge demographic and condition data for QRISK3')
    parser.add_argument('--demographics', required=True, help='Demographics/clinical CSV file')
    parser.add_argument('--conditions', required=True, help='Condition flags CSV file')  
    parser.add_argument('--output', required=True, help='Output merged CSV file')
    
    args = parser.parse_args()
    
    try:
        merged_data = merge_qrisk3_datasets(args.demographics, args.conditions, args.output)
        
        logger.info("\\nMerge completed successfully!")
        logger.info(f"Ready for QRISK3 processing: python process_population_qrisk3.py {args.output} qrisk3_results.csv")
        
    except Exception as e:
        logger.error(f"Error merging datasets: {str(e)}")
        raise


if __name__ == "__main__":
    main()