#!/usr/bin/env python3
"""
Optimized QRISK3 Population Processing Script

This script processes large population datasets (100,000+ individuals) 
for QRISK3 cardiovascular risk assessment in TRE environments.

Usage:
    python process_population_qrisk3.py input_file.csv output_file.csv [--chunk-size 10000]
"""

import pandas as pd
import numpy as np
import argparse
import sys
import os
from typing import Optional, Tuple
import logging
from datetime import datetime

# Import the vectorized QRISK3 functions
from qrisk3_vectorized import calculate_qrisk3_population

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def validate_input_data(df: pd.DataFrame) -> Tuple[pd.DataFrame, dict]:
    """
    Validate and clean input data, return cleaned data and validation stats
    """
    logger.info("Validating input data...")
    initial_count = len(df)
    
    # Required columns mapping (CSV column -> internal column)
    column_mapping = {
        'subject_id': 'subject_id',
        'age': 'age', 
        'gender': 'gender',
        'bmi': 'bmi',
        'sbp': 'sbp',
        'cholesterol_ratio': 'cholesterol_ratio',
        'ethnicity': 'ethnicity',
        'smoking_status': 'smoking_status',
        'family_history_cvd': 'family_history_cvd',
        'atrial_fibrillation': 'atrial_fibrillation',
        'rheumatoid_arthritis': 'rheumatoid_arthritis', 
        'chronic_kidney_disease': 'chronic_kidney_disease',
        'severe_mental_illness': 'severe_mental_illness',
        'systemic_lupus_erythematosus': 'systemic_lupus_erythematosus',
        'treated_hypertension': 'treated_hypertension',
        'type1_diabetes': 'type1_diabetes',
        'type2_diabetes': 'type2_diabetes'
    }
    
    # Optional columns with defaults
    optional_columns = {
        'migraine': 'migraine',
        'corticosteroids': 'corticosteroids', 
        'atypical_antipsychotics': 'atypical_antipsychotics',
        'erectile_dysfunction': 'erectile_dysfunction',
        'sbp_variability': 'sbp_variability',
        'townsend_score': 'townsend_score'
    }
    
    # Check for required columns
    missing_required = [col for col in column_mapping.keys() if col not in df.columns]
    if missing_required:
        raise ValueError(f"Missing required columns: {missing_required}")
    
    # Rename columns to internal format
    df = df.rename(columns=column_mapping)
    
    # Add optional columns with defaults if missing
    for csv_col, internal_col in optional_columns.items():
        if csv_col in df.columns:
            df = df.rename(columns={csv_col: internal_col})
        else:
            df[internal_col] = 0
    
    # Data validation and cleaning
    validation_stats = {}
    
    # Age validation (25-84 years for QRISK3)
    age_invalid = (df['age'] < 25) | (df['age'] > 84) | df['age'].isna()
    validation_stats['age_invalid'] = age_invalid.sum()
    df = df[~age_invalid]
    
    # Gender validation
    gender_invalid = ~df['gender'].isin(['M', 'F']) | df['gender'].isna()
    validation_stats['gender_invalid'] = gender_invalid.sum()
    df = df[~gender_invalid]
    
    # BMI validation (15-50 reasonable range, will be capped at 70 in calculation)
    bmi_invalid = (df['bmi'] < 15) | (df['bmi'] > 50) | df['bmi'].isna()
    validation_stats['bmi_invalid'] = bmi_invalid.sum()
    df = df[~bmi_invalid]
    
    # SBP validation (70-250 mmHg reasonable range)
    sbp_invalid = (df['sbp'] < 70) | (df['sbp'] > 250) | df['sbp'].isna()
    validation_stats['sbp_invalid'] = sbp_invalid.sum()
    df = df[~sbp_invalid]
    
    # Cholesterol ratio validation (1-15 reasonable range)
    chol_invalid = (df['cholesterol_ratio'] < 1) | (df['cholesterol_ratio'] > 15) | df['cholesterol_ratio'].isna()
    validation_stats['cholesterol_invalid'] = chol_invalid.sum()
    df = df[~chol_invalid]
    
    # Ethnicity validation (0-9 for QRISK3 categories)
    ethnicity_invalid = (df['ethnicity'] < 0) | (df['ethnicity'] > 9) | df['ethnicity'].isna()
    validation_stats['ethnicity_invalid'] = ethnicity_invalid.sum()
    df.loc[ethnicity_invalid, 'ethnicity'] = 0  # Default to white/not recorded
    
    # Smoking status validation (0-4)
    smoking_invalid = (df['smoking_status'] < 0) | (df['smoking_status'] > 4) | df['smoking_status'].isna()
    validation_stats['smoking_invalid'] = smoking_invalid.sum()
    df.loc[smoking_invalid, 'smoking_status'] = 0  # Default to non-smoker
    
    # Ensure binary variables are 0/1
    binary_cols = [
        'family_history_cvd', 'atrial_fibrillation', 'rheumatoid_arthritis',
        'chronic_kidney_disease', 'severe_mental_illness', 'systemic_lupus_erythematosus',
        'treated_hypertension', 'type1_diabetes', 'type2_diabetes', 'migraine',
        'corticosteroids', 'atypical_antipsychotics', 'erectile_dysfunction'
    ]
    
    for col in binary_cols:
        df[col] = df[col].fillna(0).astype(int).clip(0, 1)
    
    # Fill missing values for continuous optional variables
    df['sbp_variability'] = df['sbp_variability'].fillna(0)
    df['townsend_score'] = df['townsend_score'].fillna(0)
    
    validation_stats['initial_count'] = initial_count
    validation_stats['final_count'] = len(df)
    validation_stats['excluded_count'] = initial_count - len(df)
    
    logger.info(f"Validation complete. {len(df)}/{initial_count} records retained.")
    
    return df, validation_stats


def process_in_chunks(input_file: str, output_file: str, chunk_size: int = 10000) -> dict:
    """
    Process large CSV files in chunks to manage memory usage
    """
    logger.info(f"Starting chunked processing of {input_file}")
    logger.info(f"Chunk size: {chunk_size:,} records")
    
    total_processed = 0
    total_valid = 0
    chunk_num = 0
    header_written = False
    
    # Process file in chunks
    for chunk_df in pd.read_csv(input_file, chunksize=chunk_size, low_memory=False):
        chunk_num += 1
        chunk_initial = len(chunk_df)
        logger.info(f"Processing chunk {chunk_num} ({chunk_initial:,} records)")
        
        try:
            # Validate and clean chunk
            validated_chunk, chunk_stats = validate_input_data(chunk_df)
            chunk_valid = len(validated_chunk)
            
            if chunk_valid > 0:
                # Calculate QRISK3 scores
                results_chunk = calculate_qrisk3_population(validated_chunk)
                
                # Write results
                mode = 'w' if not header_written else 'a'
                header = not header_written
                results_chunk.to_csv(output_file, mode=mode, header=header, index=False)
                header_written = True
                
                total_valid += chunk_valid
                logger.info(f"Chunk {chunk_num}: {chunk_valid}/{chunk_initial} records processed successfully")
            else:
                logger.warning(f"Chunk {chunk_num}: No valid records after validation")
                
        except Exception as e:
            logger.error(f"Error processing chunk {chunk_num}: {str(e)}")
            continue
            
        total_processed += chunk_initial
        
        # Memory cleanup
        del chunk_df
        if 'validated_chunk' in locals():
            del validated_chunk
        if 'results_chunk' in locals():
            del results_chunk
    
    summary_stats = {
        'total_input_records': total_processed,
        'total_valid_records': total_valid,
        'total_chunks': chunk_num,
        'exclusion_rate': (total_processed - total_valid) / total_processed * 100 if total_processed > 0 else 0
    }
    
    logger.info(f"Processing complete: {total_valid:,}/{total_processed:,} records processed ({summary_stats['exclusion_rate']:.1f}% excluded)")
    
    return summary_stats


def process_entire_file(input_file: str, output_file: str) -> dict:
    """
    Process entire file at once (for smaller datasets or high-memory environments)
    """
    logger.info(f"Loading entire file: {input_file}")
    
    # Load data
    df = pd.read_csv(input_file, low_memory=False)
    logger.info(f"Loaded {len(df):,} records")
    
    # Validate data
    validated_df, validation_stats = validate_input_data(df)
    
    # Calculate QRISK3 scores
    logger.info("Calculating QRISK3 scores...")
    results_df = calculate_qrisk3_population(validated_df)
    
    # Save results
    logger.info(f"Saving results to {output_file}")
    results_df.to_csv(output_file, index=False)
    
    validation_stats['processing_method'] = 'entire_file'
    return validation_stats


def main():
    parser = argparse.ArgumentParser(
        description='Process population QRISK3 calculations',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python process_population_qrisk3.py input.csv output.csv
    python process_population_qrisk3.py input.csv output.csv --chunk-size 5000
    python process_population_qrisk3.py input.csv output.csv --no-chunking
        """
    )
    
    parser.add_argument('input_file', help='Input CSV file path')
    parser.add_argument('output_file', help='Output CSV file path')
    parser.add_argument('--chunk-size', type=int, default=10000,
                        help='Number of records per chunk (default: 10000)')
    parser.add_argument('--no-chunking', action='store_true',
                        help='Process entire file at once (not recommended for large files)')
    parser.add_argument('--log-level', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                        default='INFO', help='Logging level')
    
    args = parser.parse_args()
    
    # Set logging level
    logging.getLogger().setLevel(getattr(logging, args.log_level))
    
    # Validate input file exists
    if not os.path.exists(args.input_file):
        logger.error(f"Input file not found: {args.input_file}")
        sys.exit(1)
    
    # Create output directory if needed
    output_dir = os.path.dirname(args.output_file)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    start_time = datetime.now()
    logger.info(f"Starting QRISK3 population processing at {start_time}")
    
    try:
        if args.no_chunking:
            stats = process_entire_file(args.input_file, args.output_file)
        else:
            stats = process_in_chunks(args.input_file, args.output_file, args.chunk_size)
        
        end_time = datetime.now()
        duration = end_time - start_time
        
        logger.info(f"Processing completed in {duration}")
        logger.info(f"Final statistics: {stats}")
        
    except Exception as e:
        logger.error(f"Processing failed: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()