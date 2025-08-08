#!/usr/bin/env python3
"""
TRE Data Preparation Script for QRISK3 Population Processing

This script extracts and combines data from multiple TRE data sources to create
a wide-format CSV file suitable for QRISK3 population processing.

Usage:
    python prepare_tre_data_for_qrisk3.py --config tre_data_config.json --output qrisk3_population_data.csv

Author: Generated for TRE QRISK3 Implementation
"""

import pandas as pd
import numpy as np
import json
import argparse
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import warnings

# Suppress pandas warnings for cleaner output
warnings.filterwarnings('ignore', category=pd.errors.PerformanceWarning)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class TREDataProcessor:
    """
    Processes TRE data files to extract QRISK3 required variables
    """
    
    def __init__(self, config_path: str):
        """Initialize with configuration file"""
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        self.demographic_data = None
        self.clinical_data = {}
        self.drug_data = None
        
        # QRISK3 required columns
        self.required_columns = [
            'subject_id', 'age', 'gender', 'bmi', 'sbp', 'cholesterol_ratio',
            'ethnicity', 'smoking_status', 'family_history_cvd', 'atrial_fibrillation',
            'rheumatoid_arthritis', 'chronic_kidney_disease', 'severe_mental_illness',
            'systemic_lupus_erythematosus', 'treated_hypertension', 'type1_diabetes',
            'type2_diabetes'
        ]
        
        # Optional columns with defaults
        self.optional_columns = {
            'migraine': 0,
            'corticosteroids': 0,
            'atypical_antipsychotics': 0,
            'erectile_dysfunction': 0,
            'sbp_variability': 0,
            'townsend_score': 0
        }

    def load_demographic_data(self, file_path: str) -> pd.DataFrame:
        """Load and process demographic data"""
        logger.info(f"Loading demographic data from {file_path}")
        
        # Read the large demographic file
        df = pd.read_csv(file_path, sep=',', low_memory=False)
        logger.info(f"Loaded {len(df)} demographic records")
        
        # Extract key demographic variables
        demo_cols = {
            'LinkId': 'subject_id',
            'BirthDate': 'birth_date',
            'CurrentGender_Mapped': 'gender',
            'Postcode': 'postcode',
            'Ethnicity_Mapped': 'ethnicity_raw',
            'DeprivationQuintile': 'townsend_score',
            'CurrentTobaccoNicotineConsumptionStatus_Mapped': 'smoking_raw',
            'DiabetesMellitusType_Mapped': 'diabetes_type',
            'BMI': 'bmi_raw',
            'SystolicBloodPressure': 'sbp_raw',
            'Hypertension_Mapped': 'hypertension_raw'
        }
        
        # Select and rename columns
        available_cols = {k: v for k, v in demo_cols.items() if k in df.columns}
        demo_df = df[list(available_cols.keys())].rename(columns=available_cols)
        
        # Process demographic variables
        demo_df = self._process_demographics(demo_df)
        
        self.demographic_data = demo_df
        logger.info(f"Processed demographic data for {len(demo_df)} subjects")
        return demo_df

    def _process_demographics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Process demographic variables into QRISK3 format"""
        
        # Calculate age from birth date
        if 'birth_date' in df.columns:
            df['birth_date'] = pd.to_datetime(df['birth_date'], errors='coerce')
            current_date = datetime.now()
            df['age'] = (current_date - df['birth_date']).dt.days / 365.25
            df['age'] = df['age'].round().astype('Int64')
        
        # Map gender
        if 'gender' in df.columns:
            gender_map = {'Male': 'M', 'Female': 'F'}
            df['gender'] = df['gender'].map(gender_map)
        
        # Map ethnicity to QRISK3 categories (0-9)
        if 'ethnicity_raw' in df.columns:
            ethnicity_map = {
                'White - Scottish': 0, 'White - Other British': 0, 'White - Irish': 0,
                'White - Other': 0, 'Indian': 1, 'Pakistani': 2, 'Bangladeshi': 3,
                'Other Asian': 4, 'Caribbean': 5, 'Black African': 6,
                'Chinese': 7, 'Other ethnic group': 8, 'Mixed': 9
            }
            df['ethnicity'] = df['ethnicity_raw'].map(ethnicity_map).fillna(0).astype(int)
        
        # Map smoking status to QRISK3 categories (0-4)
        if 'smoking_raw' in df.columns:
            smoking_map = {
                'Never smoked': 0, 'Ex-smoker': 1, 'Light smoker': 2,
                'Moderate smoker': 3, 'Heavy smoker': 4, 'Current smoker': 2
            }
            df['smoking_status'] = df['smoking_raw'].map(smoking_map).fillna(0).astype(int)
        
        # Map diabetes type
        if 'diabetes_type' in df.columns:
            df['type1_diabetes'] = (df['diabetes_type'] == 'Type 1 Diabetes Mellitus').astype(int)
            df['type2_diabetes'] = (df['diabetes_type'] == 'Type 2 Diabetes Mellitus').astype(int)
        else:
            df['type1_diabetes'] = 0
            df['type2_diabetes'] = 0
        
        # Map hypertension
        if 'hypertension_raw' in df.columns:
            df['treated_hypertension'] = (df['hypertension_raw'] == 'Yes').astype(int)
        else:
            df['treated_hypertension'] = 0
        
        return df

    def load_clinical_data(self, file_configs: Dict[str, str]) -> Dict[str, pd.DataFrame]:
        """Load clinical measurement files"""
        
        for data_type, file_path in file_configs.items():
            logger.info(f"Loading {data_type} data from {file_path}")
            
            df = pd.read_csv(file_path, low_memory=False)
            
            # Standardize clinical data format
            if 'LinkId' in df.columns:
                df = df.rename(columns={'LinkId': 'subject_id'})
            
            # Get most recent measurement per subject
            if 'DataItemDate' in df.columns:
                df['date'] = pd.to_datetime(df['DataItemDate'], errors='coerce')
                df = df.sort_values(['subject_id', 'date']).groupby('subject_id').tail(1)
            
            self.clinical_data[data_type] = df
            logger.info(f"Loaded {len(df)} {data_type} records")
        
        return self.clinical_data

    def load_drug_data(self, file_path: str) -> pd.DataFrame:
        """Load drug prescription data"""
        logger.info(f"Loading drug data from {file_path}")
        
        df = pd.read_csv(file_path, low_memory=False)
        
        # Rename LinkId to subject_id
        if 'LinkId' in df.columns:
            df = df.rename(columns={'LinkId': 'subject_id'})
        
        # Get most recent prescription per subject
        if 'PrescriptionDateTime' in df.columns:
            df['date'] = pd.to_datetime(df['PrescriptionDateTime'], errors='coerce')
            df = df.sort_values(['subject_id', 'date']).groupby('subject_id').tail(1)
        
        self.drug_data = df
        logger.info(f"Loaded drug data for {len(df)} subjects")
        return df

    def calculate_cholesterol_ratio(self) -> pd.DataFrame:
        """Calculate total cholesterol to HDL ratio"""
        
        total_chol = self.clinical_data.get('total_cholesterol')
        hdl_chol = self.clinical_data.get('hdl_cholesterol')
        ldl_chol = self.clinical_data.get('ldl_cholesterol')
        
        ratios = []
        
        if total_chol is not None and hdl_chol is not None:
            # Direct calculation from total and HDL
            merged = pd.merge(total_chol, hdl_chol, on='subject_id', how='inner', suffixes=('_total', '_hdl'))
            
            # Extract numeric values
            total_col = [col for col in merged.columns if 'total' in col.lower() and 'numeric' in col.lower()]
            hdl_col = [col for col in merged.columns if 'hdl' in col.lower() and 'numeric' in col.lower()]
            
            if total_col and hdl_col:
                merged['cholesterol_ratio'] = merged[total_col[0]] / merged[hdl_col[0]]
                ratios.append(merged[['subject_id', 'cholesterol_ratio']])
        
        elif ldl_chol is not None and hdl_chol is not None:
            # Estimate from LDL and HDL (Total ≈ LDL + HDL + 0.45*Triglycerides, assume TG=1.5)
            merged = pd.merge(ldl_chol, hdl_chol, on='subject_id', how='inner', suffixes=('_ldl', '_hdl'))
            
            ldl_col = [col for col in merged.columns if 'ldl' in col.lower() and 'numeric' in col.lower()]
            hdl_col = [col for col in merged.columns if 'hdl' in col.lower() and 'numeric' in col.lower()]
            
            if ldl_col and hdl_col:
                # Estimate total cholesterol
                estimated_total = merged[ldl_col[0]] + merged[hdl_col[0]] + 0.68  # Assume TG=1.5
                merged['cholesterol_ratio'] = estimated_total / merged[hdl_col[0]]
                ratios.append(merged[['subject_id', 'cholesterol_ratio']])
        
        if ratios:
            chol_ratio_df = pd.concat(ratios, ignore_index=True)
            # Remove outliers
            chol_ratio_df = chol_ratio_df[
                (chol_ratio_df['cholesterol_ratio'] >= 1.5) & 
                (chol_ratio_df['cholesterol_ratio'] <= 15.0)
            ]
            logger.info(f"Calculated cholesterol ratios for {len(chol_ratio_df)} subjects")
            return chol_ratio_df
        else:
            logger.warning("Could not calculate cholesterol ratios - missing required data")
            return pd.DataFrame(columns=['subject_id', 'cholesterol_ratio'])

    def extract_clinical_features(self) -> pd.DataFrame:
        """Extract clinical features from loaded data"""
        
        # Start with all unique subject IDs
        all_subjects = set()
        for df in self.clinical_data.values():
            if 'subject_id' in df.columns:
                all_subjects.update(df['subject_id'].tolist())
        
        if not all_subjects:
            return pd.DataFrame()
        
        features = pd.DataFrame({'subject_id': list(all_subjects)})
        
        # Extract BMI
        if 'bmi' in self.clinical_data:
            bmi_df = self.clinical_data['bmi']
            if 'subject_id' in bmi_df.columns:
                bmi_col = [col for col in bmi_df.columns if 'numeric' in col.lower() or 'value' in col.lower()]
                if bmi_col:
                    bmi_subset = bmi_df[['subject_id', bmi_col[0]]].rename(columns={bmi_col[0]: 'bmi'})
                    features = pd.merge(features, bmi_subset, on='subject_id', how='left')
        
        # Extract SBP
        if 'sbp' in self.clinical_data:
            sbp_df = self.clinical_data['sbp']
            if 'subject_id' in sbp_df.columns:
                sbp_col = [col for col in sbp_df.columns if 'sbp' in col.lower() and 'numeric' in col.lower()]
                if sbp_col:
                    sbp_subset = sbp_df[['subject_id', sbp_col[0]]].rename(columns={sbp_col[0]: 'sbp'})
                    features = pd.merge(features, sbp_subset, on='subject_id', how='left')
        
        # Add cholesterol ratio
        chol_ratio = self.calculate_cholesterol_ratio()
        if not chol_ratio.empty:
            features = pd.merge(features, chol_ratio, on='subject_id', how='left')
        
        return features

    def map_drug_conditions(self) -> pd.DataFrame:
        """Map drug prescriptions to clinical conditions"""
        
        if self.drug_data is None:
            return pd.DataFrame()
        
        drug_conditions = self.drug_data[['subject_id']].copy()
        
        # Map specific drug classes to conditions
        drug_mappings = {
            'treated_hypertension': [
                'betablockers_prescribed', 'calcium_channel_blockers_prescribed',
                'angiotensin_receptor_blockers_prescribed', 'ace_inhibitors_prescribed',
                'thiazide_diuretics_prescribed', 'loop_diuretics_prescribed'
            ],
            'corticosteroids': ['corticosteroids_prescribed'],  # If available in your data
        }
        
        for condition, drug_cols in drug_mappings.items():
            available_cols = [col for col in drug_cols if col in self.drug_data.columns]
            if available_cols:
                drug_conditions[condition] = self.drug_data[available_cols].sum(axis=1).clip(0, 1)
            else:
                drug_conditions[condition] = 0
        
        return drug_conditions

    def combine_all_data(self) -> pd.DataFrame:
        """Combine all data sources into final QRISK3 format"""
        
        if self.demographic_data is None:
            raise ValueError("Demographic data must be loaded first")
        
        # Start with demographic data
        final_df = self.demographic_data.copy()
        
        # Add clinical features
        clinical_features = self.extract_clinical_features()
        if not clinical_features.empty:
            final_df = pd.merge(final_df, clinical_features, on='subject_id', how='left')
        
        # Add drug-derived conditions
        drug_conditions = self.map_drug_conditions()
        if not drug_conditions.empty:
            final_df = pd.merge(final_df, drug_conditions, on='subject_id', how='left')
        
        # Fill missing values with defaults
        for col, default_val in self.optional_columns.items():
            if col not in final_df.columns:
                final_df[col] = default_val
            else:
                final_df[col] = final_df[col].fillna(default_val)
        
        # Set default values for missing required clinical conditions
        condition_defaults = {
            'family_history_cvd': 0,
            'atrial_fibrillation': 0,
            'rheumatoid_arthritis': 0,
            'chronic_kidney_disease': 0,
            'severe_mental_illness': 0,
            'systemic_lupus_erythematosus': 0,
            'migraine': 0,
            'erectile_dysfunction': 0
        }
        
        for col, default_val in condition_defaults.items():
            if col not in final_df.columns:
                final_df[col] = default_val
            else:
                final_df[col] = final_df[col].fillna(default_val)
        
        # Ensure all required columns exist
        all_required = self.required_columns + list(self.optional_columns.keys())
        for col in all_required:
            if col not in final_df.columns:
                logger.warning(f"Missing column {col}, setting to default value")
                final_df[col] = self.optional_columns.get(col, 0)
        
        # Select and order final columns
        final_columns = self.required_columns + list(self.optional_columns.keys())
        final_df = final_df[final_columns]
        
        logger.info(f"Combined data for {len(final_df)} subjects with {len(final_columns)} features")
        return final_df

    def validate_qrisk3_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Validate data meets QRISK3 requirements"""
        
        logger.info("Validating QRISK3 data requirements...")
        
        initial_count = len(df)
        
        # Age validation (25-84 years)
        df = df[(df['age'] >= 25) & (df['age'] <= 84)]
        logger.info(f"Age filter: {len(df)}/{initial_count} subjects retained")
        
        # Gender validation
        df = df[df['gender'].isin(['M', 'F'])]
        logger.info(f"Gender filter: {len(df)}/{initial_count} subjects retained")
        
        # Remove subjects with missing critical values
        critical_cols = ['age', 'gender', 'bmi', 'sbp', 'cholesterol_ratio']
        df = df.dropna(subset=critical_cols)
        logger.info(f"Critical values filter: {len(df)}/{initial_count} subjects retained")
        
        # Range validation
        df = df[
            (df['bmi'] >= 15) & (df['bmi'] <= 70) &
            (df['sbp'] >= 70) & (df['sbp'] <= 250) &
            (df['cholesterol_ratio'] >= 1.0) & (df['cholesterol_ratio'] <= 15.0)
        ]
        
        logger.info(f"Final validation: {len(df)}/{initial_count} subjects retained ({100*len(df)/initial_count:.1f}%)")
        
        return df


def create_example_config():
    """Create an example configuration file"""
    config = {
        "demographic_file": "QRISK3/data_example/demog_all2.txt",
        "clinical_files": {
            "bmi": "QRISK3/data_example/BMISetDTclean.csv",
            "sbp": "QRISK3/data_example/SBPsetDTclean.csv",
            "hdl_cholesterol": "QRISK3/data_example/HDLCholesterol_clean.csv",
            "ldl_cholesterol": "QRISK3/data_example/LDLCholesterol_clean.csv",
            "creatinine": "QRISK3/data_example/creatClean.csv",
            "egfr": "QRISK3/data_example/egfrClean.csv"
        },
        "drug_file": "QRISK3/data_example/all_drugs_categorical_cols.csv",
        "output_settings": {
            "chunk_size": 10000,
            "include_intermediate_files": False
        }
    }
    
    with open('tre_data_config.json', 'w') as f:
        json.dump(config, f, indent=2)
    
    logger.info("Created example configuration file: tre_data_config.json")


def main():
    parser = argparse.ArgumentParser(description='Prepare TRE data for QRISK3 processing')
    parser.add_argument('--config', help='JSON configuration file path')
    parser.add_argument('--output', help='Output CSV file path')
    parser.add_argument('--create-config', action='store_true', help='Create example config file')
    parser.add_argument('--validate-only', action='store_true', help='Only validate without processing')
    
    args = parser.parse_args()
    
    if args.create_config:
        create_example_config()
        return
    
    if not args.config or not args.output:
        parser.error("--config and --output are required unless using --create-config")
    
    try:
        # Initialize processor
        processor = TREDataProcessor(args.config)
        
        # Load demographic data
        processor.load_demographic_data(processor.config['demographic_file'])
        
        # Load clinical data
        if 'clinical_files' in processor.config:
            processor.load_clinical_data(processor.config['clinical_files'])
        
        # Load drug data
        if 'drug_file' in processor.config:
            processor.load_drug_data(processor.config['drug_file'])
        
        # Combine all data
        final_df = processor.combine_all_data()
        
        # Validate for QRISK3
        validated_df = processor.validate_qrisk3_data(final_df)
        
        if not args.validate_only:
            # Save output
            validated_df.to_csv(args.output, index=False)
            logger.info(f"QRISK3-ready data saved to {args.output}")
            logger.info(f"Final dataset: {len(validated_df)} subjects with {len(validated_df.columns)} features")
        
        # Print summary statistics
        logger.info("\\nSummary Statistics:")
        logger.info(f"Age range: {validated_df['age'].min():.0f}-{validated_df['age'].max():.0f} years")
        logger.info(f"Gender distribution: {validated_df['gender'].value_counts().to_dict()}")
        logger.info(f"Mean BMI: {validated_df['bmi'].mean():.1f}")
        logger.info(f"Mean SBP: {validated_df['sbp'].mean():.1f}")
        logger.info(f"Mean cholesterol ratio: {validated_df['cholesterol_ratio'].mean():.2f}")
        
    except Exception as e:
        logger.error(f"Error processing data: {str(e)}")
        raise


if __name__ == "__main__":
    main()