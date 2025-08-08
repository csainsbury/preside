#!/usr/bin/env python3
"""
QRISK3 TRE Installation and Test Script

Quick setup and validation script for TRE environments.
Tests the QRISK3 implementation and creates example configuration files.

Usage:
    python install_and_test.py

Author: Generated for TRE QRISK3 Implementation
"""

import sys
import subprocess
import pandas as pd
import numpy as np
from pathlib import Path
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def check_dependencies():
    """Check if required packages are installed"""
    logger.info("Checking dependencies...")
    
    required_packages = ['pandas', 'numpy']
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            logger.info(f"  ✓ {package} - OK")
        except ImportError:
            missing_packages.append(package)
            logger.error(f"  ✗ {package} - MISSING")
    
    if missing_packages:
        logger.error(f"Missing required packages: {missing_packages}")
        logger.info("Install with: pip install pandas numpy")
        return False
    
    return True


def test_qrisk3_calculation():
    """Test QRISK3 calculation with sample data"""
    logger.info("Testing QRISK3 calculation...")
    
    try:
        # Run test with sample data
        result = subprocess.run([
            sys.executable, 'process_population_qrisk3.py', 
            'sample_population_data.csv', 'test_results.csv'
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            # Check output file
            if Path('test_results.csv').exists():
                results_df = pd.read_csv('test_results.csv')
                if len(results_df) > 0:
                    logger.info(f"  ✓ QRISK3 calculation successful - {len(results_df)} scores calculated")
                    logger.info(f"  ✓ Score range: {results_df['qrisk3_score'].min():.2f}% - {results_df['qrisk3_score'].max():.2f}%")
                    return True
                else:
                    logger.error("  ✗ Output file is empty")
            else:
                logger.error("  ✗ Output file not created")
        else:
            logger.error(f"  ✗ QRISK3 calculation failed: {result.stderr}")
    
    except Exception as e:
        logger.error(f"  ✗ Test failed: {str(e)}")
    
    return False


def create_configuration_files():
    """Create example configuration files"""
    logger.info("Creating configuration files...")
    
    try:
        # Create TRE data preparation config
        result1 = subprocess.run([
            sys.executable, 'prepare_tre_data_for_qrisk3.py', '--create-config'
        ], capture_output=True, text=True)
        
        if result1.returncode == 0:
            logger.info("  ✓ Created tre_data_config.json")
        else:
            logger.warning(f"  ⚠ Could not create tre_data_config.json: {result1.stderr}")
        
        # Create conditions identification config
        result2 = subprocess.run([
            sys.executable, 'identify_qrisk3_conditions.py', '--create-config'
        ], capture_output=True, text=True)
        
        if result2.returncode == 0:
            logger.info("  ✓ Created conditions_config.json")
        else:
            logger.warning(f"  ⚠ Could not create conditions_config.json: {result2.stderr}")
        
        return True
        
    except Exception as e:
        logger.error(f"Configuration creation failed: {str(e)}")
        return False


def validate_sample_data():
    """Validate sample data format"""
    logger.info("Validating sample data...")
    
    try:
        sample_df = pd.read_csv('sample_population_data.csv')
        
        required_cols = [
            'subject_id', 'age', 'gender', 'bmi', 'sbp', 'cholesterol_ratio',
            'ethnicity', 'smoking_status', 'family_history_cvd', 'atrial_fibrillation',
            'rheumatoid_arthritis', 'chronic_kidney_disease', 'severe_mental_illness',
            'systemic_lupus_erythematosus', 'treated_hypertension', 'type1_diabetes',
            'type2_diabetes'
        ]
        
        missing_cols = [col for col in required_cols if col not in sample_df.columns]
        
        if not missing_cols:
            logger.info(f"  ✓ Sample data format valid - {len(sample_df)} subjects, {len(sample_df.columns)} columns")
            return True
        else:
            logger.error(f"  ✗ Missing required columns: {missing_cols}")
            return False
            
    except Exception as e:
        logger.error(f"  ✗ Sample data validation failed: {str(e)}")
        return False


def display_system_info():
    """Display system information"""
    logger.info("System Information:")
    logger.info(f"  Python version: {sys.version}")
    logger.info(f"  Pandas version: {pd.__version__}")
    logger.info(f"  NumPy version: {np.__version__}")
    logger.info(f"  Working directory: {Path.cwd()}")


def main():
    """Main installation and test routine"""
    logger.info("QRISK3 TRE Installation and Test")
    logger.info("=" * 50)
    
    # Display system info
    display_system_info()
    
    # Check dependencies
    if not check_dependencies():
        logger.error("Installation failed - missing dependencies")
        return False
    
    # Validate sample data
    if not validate_sample_data():
        logger.error("Installation failed - invalid sample data")
        return False
    
    # Test QRISK3 calculation
    if not test_qrisk3_calculation():
        logger.error("Installation failed - QRISK3 test failed")
        return False
    
    # Create configuration files
    create_configuration_files()
    
    # Success summary
    logger.info("=" * 50)
    logger.info("✓ INSTALLATION SUCCESSFUL!")
    logger.info("")
    logger.info("Next steps:")
    logger.info("1. Edit tre_data_config.json with your data file paths")
    logger.info("2. Edit conditions_config.json with your ICD-10/prescription file paths")
    logger.info("3. Run the full pipeline:")
    logger.info("   python prepare_tre_data_for_qrisk3.py --config tre_data_config.json --output demo.csv")
    logger.info("   python identify_qrisk3_conditions.py --config conditions_config.json --output cond.csv")
    logger.info("   python merge_qrisk3_data.py --demographics demo.csv --conditions cond.csv --output merged.csv")
    logger.info("   python process_population_qrisk3.py merged.csv qrisk3_results.csv")
    logger.info("")
    logger.info("For large datasets, use: --chunk-size 50000")
    logger.info("For help, see README.md and the detailed guide files.")
    
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)