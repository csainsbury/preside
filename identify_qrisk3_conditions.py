#!/usr/bin/env python3
"""
QRISK3 Condition Identification from ICD-10 Codes

This script identifies QRISK3-relevant medical conditions from ICD-10 diagnostic codes
and prescription data to create binary flags for cardiovascular risk assessment.

Usage:
    python identify_qrisk3_conditions.py --config conditions_config.json --output qrisk3_conditions.csv

Author: Generated for TRE QRISK3 Implementation
"""

import pandas as pd
import numpy as np
import json
import argparse
import logging
from pathlib import Path
from typing import Dict, List, Set, Optional, Any
from datetime import datetime, timedelta
import warnings
import re

# Suppress pandas warnings
warnings.filterwarnings('ignore', category=pd.errors.PerformanceWarning)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class QRISK3ConditionIdentifier:
    """
    Identifies QRISK3-relevant medical conditions from ICD-10 codes and prescriptions
    """
    
    def __init__(self, config_path: str):
        """Initialize with configuration file"""
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        # Define ICD-10 code mappings for QRISK3 conditions
        self.icd10_mappings = {
            'atrial_fibrillation': {
                'codes': ['I48', 'I48.0', 'I48.1', 'I48.2', 'I48.3', 'I48.4', 'I48.9'],
                'description': 'Atrial fibrillation and flutter'
            },
            
            'chronic_kidney_disease': {
                'codes': ['N18', 'N18.3', 'N18.4', 'N18.5', 'N18.6', 'N19', 'Z49', 'Z94.0'],
                'description': 'Chronic kidney disease stages 3-5, dialysis, transplant'
            },
            
            'rheumatoid_arthritis': {
                'codes': ['M05', 'M06', 'M05.0', 'M05.1', 'M05.2', 'M05.3', 'M05.8', 'M05.9',
                         'M06.0', 'M06.8', 'M06.9'],
                'description': 'Rheumatoid arthritis'
            },
            
            'systemic_lupus_erythematosus': {
                'codes': ['M32', 'M32.0', 'M32.1', 'M32.8', 'M32.9'],
                'description': 'Systemic lupus erythematosus'
            },
            
            'severe_mental_illness': {
                'codes': [
                    # Schizophrenia
                    'F20', 'F20.0', 'F20.1', 'F20.2', 'F20.3', 'F20.5', 'F20.6', 'F20.8', 'F20.9',
                    # Bipolar disorder
                    'F31', 'F31.0', 'F31.1', 'F31.2', 'F31.3', 'F31.4', 'F31.5', 'F31.6', 'F31.7', 'F31.8', 'F31.9',
                    # Severe depression
                    'F32.2', 'F32.3', 'F33.2', 'F33.3',
                    # Other psychotic disorders
                    'F25', 'F28', 'F29'
                ],
                'description': 'Severe mental illness (schizophrenia, bipolar, severe depression)'
            },
            
            'migraine': {
                'codes': ['G43', 'G43.0', 'G43.1', 'G43.2', 'G43.3', 'G43.8', 'G43.9'],
                'description': 'Migraine'
            },
            
            'family_history_cvd': {
                'codes': ['Z82.3', 'Z82.4', 'Z87.891'],
                'description': 'Family history of ischaemic heart disease and other diseases of the circulatory system'
            },
            
            'erectile_dysfunction': {
                'codes': ['N48.4', 'F52.2'],
                'description': 'Erectile dysfunction'
            },
            
            # Additional cardiovascular conditions for context
            'myocardial_infarction': {
                'codes': ['I21', 'I22', 'I25.2'],
                'description': 'Myocardial infarction'
            },
            
            'angina': {
                'codes': ['I20', 'I20.0', 'I20.1', 'I20.8', 'I20.9'],
                'description': 'Angina pectoris'
            },
            
            'stroke': {
                'codes': ['I60', 'I61', 'I62', 'I63', 'I64', 'G93.1'],
                'description': 'Stroke and cerebrovascular disease'
            }
        }
        
        # Define drug code mappings for QRISK3 conditions
        self.drug_mappings = {
            'treated_hypertension': {
                'bnf_codes': ['02.02', '02.04', '02.05', '02.06.02'],
                'drug_names': [
                    'ACE INHIBITOR', 'ANGIOTENSIN RECEPTOR', 'BETA-BLOCKER', 'CALCIUM CHANNEL',
                    'THIAZIDE', 'DIURETIC', 'amlodipine', 'lisinopril', 'ramipril', 'atenolol',
                    'metoprolol', 'bendroflumethiazide', 'indapamide'
                ],
                'description': 'Antihypertensive medications'
            },
            
            'atypical_antipsychotics': {
                'bnf_codes': ['04.02.01'],
                'drug_names': [
                    'risperidone', 'olanzapine', 'quetiapine', 'aripiprazole', 'clozapine',
                    'paliperidone', 'amisulpride', 'haloperidol'
                ],
                'description': 'Atypical antipsychotic medications'
            },
            
            'corticosteroids': {
                'bnf_codes': ['06.03.02'],
                'drug_names': [
                    'prednisolone', 'hydrocortisone', 'dexamethasone', 'methylprednisolone',
                    'betamethasone', 'deflazacort'
                ],
                'description': 'Systemic corticosteroids'
            },
            
            'erectile_dysfunction_treatment': {
                'bnf_codes': ['07.04.05'],
                'drug_names': [
                    'sildenafil', 'tadalafil', 'vardenafil', 'avanafil'
                ],
                'description': 'Erectile dysfunction treatments'
            }
        }

    def load_icd10_data(self, file_path: str) -> pd.DataFrame:
        """Load ICD-10 diagnostic codes data"""
        logger.info(f"Loading ICD-10 data from {file_path}")
        
        df = pd.read_csv(file_path, low_memory=False)
        
        # Standardize column names
        column_mapping = {
            'LinkId': 'subject_id',
            'PatientId': 'subject_id', 
            'PatId': 'subject_id',
            'DiagnosisDate': 'diagnosis_date',
            'EventDate': 'diagnosis_date',
            'Date': 'diagnosis_date',
            'ICD10Code': 'icd10_code',
            'DiagnosisCode': 'icd10_code',
            'Code': 'icd10_code'
        }
        
        # Rename columns if they exist
        for old_name, new_name in column_mapping.items():
            if old_name in df.columns:
                df = df.rename(columns={old_name: new_name})
        
        # Convert date column
        if 'diagnosis_date' in df.columns:
            df['diagnosis_date'] = pd.to_datetime(df['diagnosis_date'], errors='coerce')
        
        # Clean ICD-10 codes (remove dots, spaces, make uppercase)
        if 'icd10_code' in df.columns:
            df['icd10_code'] = df['icd10_code'].astype(str).str.replace('.', '').str.replace(' ', '').str.upper()
        
        logger.info(f"Loaded {len(df)} ICD-10 records for {df['subject_id'].nunique()} subjects")
        return df

    def load_prescription_data(self, file_path: str) -> pd.DataFrame:
        """Load prescription/drug data"""
        logger.info(f"Loading prescription data from {file_path}")
        
        df = pd.read_csv(file_path, low_memory=False)
        
        # Standardize column names
        column_mapping = {
            'LinkId': 'subject_id',
            'PatientId': 'subject_id',
            'PatId': 'subject_id',
            'PrescriptionDate': 'prescription_date',
            'EventDate': 'prescription_date',
            'Date': 'prescription_date',
            'DrugName': 'drug_name',
            'GenericName': 'drug_name',
            'BNFCode': 'bnf_code',
            'ProductName': 'drug_name'
        }
        
        # Rename columns if they exist
        for old_name, new_name in column_mapping.items():
            if old_name in df.columns:
                df = df.rename(columns={old_name: new_name})
        
        # Convert date column
        if 'prescription_date' in df.columns:
            df['prescription_date'] = pd.to_datetime(df['prescription_date'], errors='coerce')
        
        # Clean drug names and codes
        if 'drug_name' in df.columns:
            df['drug_name'] = df['drug_name'].astype(str).str.upper()
        
        if 'bnf_code' in df.columns:
            df['bnf_code'] = df['bnf_code'].astype(str)
        
        logger.info(f"Loaded {len(df)} prescription records for {df['subject_id'].nunique()} subjects")
        return df

    def identify_icd10_conditions(self, icd10_df: pd.DataFrame, lookback_years: int = 10) -> pd.DataFrame:
        """Identify conditions from ICD-10 codes"""
        
        if icd10_df.empty:
            return pd.DataFrame()
        
        # Calculate lookback date
        cutoff_date = datetime.now() - timedelta(days=365 * lookback_years)
        
        # Filter to recent diagnoses if date available
        if 'diagnosis_date' in icd10_df.columns:
            recent_df = icd10_df[icd10_df['diagnosis_date'] >= cutoff_date].copy()
            logger.info(f"Using {len(recent_df)} ICD-10 codes from last {lookback_years} years")
        else:
            recent_df = icd10_df.copy()
            logger.info(f"Using all {len(recent_df)} ICD-10 codes (no date filtering)")
        
        # Initialize results dataframe
        subjects = recent_df['subject_id'].unique()
        results = pd.DataFrame({'subject_id': subjects})
        
        # Identify each condition
        for condition, mapping in self.icd10_mappings.items():
            logger.info(f"Identifying {condition}...")
            
            # Create pattern for partial matches
            code_patterns = []
            for code in mapping['codes']:
                # Match exact code or codes starting with this pattern
                code_patterns.append(f"^{code}")
            
            # Combine patterns
            pattern = '|'.join(code_patterns)
            
            # Find matching codes
            matching_codes = recent_df[
                recent_df['icd10_code'].str.contains(pattern, regex=True, na=False)
            ]
            
            # Get subjects with this condition
            subjects_with_condition = matching_codes['subject_id'].unique()
            
            # Create binary flag
            results[condition] = results['subject_id'].isin(subjects_with_condition).astype(int)
            
            logger.info(f"  Found {len(subjects_with_condition)} subjects with {condition}")
        
        return results

    def identify_drug_conditions(self, prescription_df: pd.DataFrame, lookback_years: int = 2) -> pd.DataFrame:
        """Identify conditions from prescription data"""
        
        if prescription_df.empty:
            return pd.DataFrame()
        
        # Calculate lookback date (shorter for prescriptions)
        cutoff_date = datetime.now() - timedelta(days=365 * lookback_years)
        
        # Filter to recent prescriptions if date available
        if 'prescription_date' in prescription_df.columns:
            recent_df = prescription_df[prescription_df['prescription_date'] >= cutoff_date].copy()
            logger.info(f"Using {len(recent_df)} prescriptions from last {lookback_years} years")
        else:
            recent_df = prescription_df.copy()
            logger.info(f"Using all {len(recent_df)} prescriptions (no date filtering)")
        
        # Initialize results dataframe
        subjects = recent_df['subject_id'].unique()
        results = pd.DataFrame({'subject_id': subjects})
        
        # Identify drug-based conditions
        for condition, mapping in self.drug_mappings.items():
            logger.info(f"Identifying {condition} from prescriptions...")
            
            matching_subjects = set()
            
            # Check BNF codes
            if 'bnf_code' in recent_df.columns and mapping.get('bnf_codes'):
                for bnf_code in mapping['bnf_codes']:
                    bnf_matches = recent_df[
                        recent_df['bnf_code'].str.startswith(bnf_code, na=False)
                    ]
                    matching_subjects.update(bnf_matches['subject_id'].tolist())
            
            # Check drug names
            if 'drug_name' in recent_df.columns and mapping.get('drug_names'):
                for drug_name in mapping['drug_names']:
                    name_matches = recent_df[
                        recent_df['drug_name'].str.contains(drug_name, case=False, na=False)
                    ]
                    matching_subjects.update(name_matches['subject_id'].tolist())
            
            # Create binary flag
            results[condition] = results['subject_id'].isin(matching_subjects).astype(int)
            
            logger.info(f"  Found {len(matching_subjects)} subjects with {condition}")
        
        return results

    def combine_condition_data(self, icd10_results: pd.DataFrame, drug_results: pd.DataFrame) -> pd.DataFrame:
        """Combine ICD-10 and prescription-based condition identification"""
        
        if icd10_results.empty and drug_results.empty:
            return pd.DataFrame()
        elif icd10_results.empty:
            return drug_results
        elif drug_results.empty:
            return icd10_results
        
        # Merge on subject_id
        combined = pd.merge(icd10_results, drug_results, on='subject_id', how='outer')
        
        # Handle overlapping conditions (take maximum - if either source identifies condition)
        overlap_conditions = set(icd10_results.columns) & set(drug_results.columns)
        overlap_conditions.discard('subject_id')
        
        for condition in overlap_conditions:
            combined[condition] = combined[[f"{condition}_x", f"{condition}_y"]].max(axis=1)
            combined = combined.drop(columns=[f"{condition}_x", f"{condition}_y"])
        
        # Special case: erectile dysfunction can come from either diagnosis or treatment
        if 'erectile_dysfunction' in combined.columns and 'erectile_dysfunction_treatment' in combined.columns:
            combined['erectile_dysfunction'] = combined[['erectile_dysfunction', 'erectile_dysfunction_treatment']].max(axis=1)
            combined = combined.drop(columns=['erectile_dysfunction_treatment'])
        
        # Fill missing values with 0
        combined = combined.fillna(0)
        
        # Ensure all values are integers
        for col in combined.columns:
            if col != 'subject_id':
                combined[col] = combined[col].astype(int)
        
        logger.info(f"Combined condition data for {len(combined)} subjects")
        return combined

    def create_qrisk3_format(self, conditions_df: pd.DataFrame) -> pd.DataFrame:
        """Convert to QRISK3-compatible format with required column names"""
        
        if conditions_df.empty:
            return pd.DataFrame()
        
        # Map internal condition names to QRISK3 column names
        qrisk3_mapping = {
            'atrial_fibrillation': 'atrial_fibrillation',
            'chronic_kidney_disease': 'chronic_kidney_disease', 
            'rheumatoid_arthritis': 'rheumatoid_arthritis',
            'systemic_lupus_erythematosus': 'systemic_lupus_erythematosus',
            'severe_mental_illness': 'severe_mental_illness',
            'migraine': 'migraine',
            'treated_hypertension': 'treated_hypertension',
            'atypical_antipsychotics': 'atypical_antipsychotics',
            'corticosteroids': 'corticosteroids',
            'erectile_dysfunction': 'erectile_dysfunction'
        }
        
        # Start with subject_id
        qrisk3_df = conditions_df[['subject_id']].copy()
        
        # Add mapped conditions
        for internal_name, qrisk3_name in qrisk3_mapping.items():
            if internal_name in conditions_df.columns:
                qrisk3_df[qrisk3_name] = conditions_df[internal_name]
            else:
                qrisk3_df[qrisk3_name] = 0
        
        # Add family history placeholder (requires special handling)
        qrisk3_df['family_history_cvd'] = conditions_df.get('family_history_cvd', 0)
        
        logger.info(f"Created QRISK3 format with {len(qrisk3_df)} subjects and {len(qrisk3_df.columns)-1} conditions")
        return qrisk3_df

    def generate_summary_report(self, conditions_df: pd.DataFrame) -> str:
        """Generate summary report of identified conditions"""
        
        if conditions_df.empty:
            return "No conditions identified - empty dataset"
        
        total_subjects = len(conditions_df)
        report_lines = [
            f"QRISK3 Condition Identification Summary",
            f"=====================================",
            f"Total subjects: {total_subjects:,}",
            f"",
            f"Condition Prevalence:"
        ]
        
        # Calculate prevalence for each condition
        for col in conditions_df.columns:
            if col != 'subject_id':
                count = conditions_df[col].sum()
                prevalence = (count / total_subjects) * 100
                report_lines.append(f"  {col.replace('_', ' ').title()}: {count:,} ({prevalence:.1f}%)")
        
        report_lines.extend([
            f"",
            f"Multi-morbidity Analysis:",
            f"  Subjects with 0 conditions: {(conditions_df.iloc[:, 1:].sum(axis=1) == 0).sum():,}",
            f"  Subjects with 1 condition: {(conditions_df.iloc[:, 1:].sum(axis=1) == 1).sum():,}",
            f"  Subjects with 2+ conditions: {(conditions_df.iloc[:, 1:].sum(axis=1) >= 2).sum():,}",
            f"  Maximum conditions per subject: {conditions_df.iloc[:, 1:].sum(axis=1).max():,}"
        ])
        
        return "\\n".join(report_lines)


def create_example_conditions_config():
    """Create example configuration file for condition identification"""
    config = {
        "icd10_file": "data/icd10_diagnoses.csv",
        "prescription_file": "data/prescriptions.csv",
        "settings": {
            "icd10_lookback_years": 10,
            "prescription_lookback_years": 2,
            "include_family_history": True,
            "generate_summary_report": True
        },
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
    
    with open('conditions_config.json', 'w') as f:
        json.dump(config, f, indent=2)
    
    logger.info("Created example configuration file: conditions_config.json")


def main():
    parser = argparse.ArgumentParser(description='Identify QRISK3 conditions from ICD-10 and prescription data')
    parser.add_argument('--config', help='JSON configuration file path')
    parser.add_argument('--output', help='Output CSV file path')
    parser.add_argument('--create-config', action='store_true', help='Create example config file')
    parser.add_argument('--summary-only', action='store_true', help='Generate summary report only')
    
    args = parser.parse_args()
    
    if args.create_config:
        create_example_conditions_config()
        return
    
    if not args.config or not args.output:
        parser.error("--config and --output are required unless using --create-config")
    
    try:
        # Initialize identifier
        identifier = QRISK3ConditionIdentifier(args.config)
        
        # Load data
        icd10_results = pd.DataFrame()
        drug_results = pd.DataFrame()
        
        if 'icd10_file' in identifier.config:
            icd10_data = identifier.load_icd10_data(identifier.config['icd10_file'])
            lookback_years = identifier.config.get('settings', {}).get('icd10_lookback_years', 10)
            icd10_results = identifier.identify_icd10_conditions(icd10_data, lookback_years)
        
        if 'prescription_file' in identifier.config:
            prescription_data = identifier.load_prescription_data(identifier.config['prescription_file'])
            lookback_years = identifier.config.get('settings', {}).get('prescription_lookback_years', 2)
            drug_results = identifier.identify_drug_conditions(prescription_data, lookback_years)
        
        # Combine results
        combined_results = identifier.combine_condition_data(icd10_results, drug_results)
        
        if combined_results.empty:
            logger.warning("No conditions identified from input data")
            return
        
        # Convert to QRISK3 format
        qrisk3_conditions = identifier.create_qrisk3_format(combined_results)
        
        # Generate summary report
        if identifier.config.get('settings', {}).get('generate_summary_report', True):
            summary = identifier.generate_summary_report(qrisk3_conditions)
            logger.info(f"\\n{summary}")
        
        if not args.summary_only:
            # Save output
            qrisk3_conditions.to_csv(args.output, index=False)
            logger.info(f"QRISK3 conditions saved to {args.output}")
        
    except Exception as e:
        logger.error(f"Error processing condition data: {str(e)}")
        raise


if __name__ == "__main__":
    main()