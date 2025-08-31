"""
Setup script for Authi 1.0
Installs dependencies and initializes the system
"""

import os
import sys
import subprocess
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        logger.error("Python 3.8 or higher is required")
        return False
    logger.info(f"Python version: {sys.version}")
    return True


def install_dependencies():
    """Install required Python packages"""
    logger.info("Installing dependencies...")
    
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        logger.info("Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to install dependencies: {e}")
        return False


def create_directories():
    """Create necessary directories"""
    logger.info("Creating directories...")
    
    directories = [
        "data",
        "models", 
        "uploads",
        "outputs",
        "templates"
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        logger.info(f"Created directory: {directory}")
    
    return True


def check_dataset():
    """Check if dataset file exists"""
    dataset_path = Path("../Brain and nervous system and respiratory system copy.csv")
    
    if dataset_path.exists():
        logger.info(f"Dataset found: {dataset_path}")
        return True
    else:
        logger.warning(f"Dataset not found at: {dataset_path}")
        logger.warning("Please ensure the dataset CSV file is in the parent directory")
        return False


def check_clinicalbert():
    """Check if ClinicalBERT files exist"""
    clinicalbert_path = Path("../clinicalBERT-master copy 2")
    
    if clinicalbert_path.exists():
        logger.info(f"ClinicalBERT directory found: {clinicalbert_path}")
        return True
    else:
        logger.warning(f"ClinicalBERT directory not found at: {clinicalbert_path}")
        logger.warning("System will use standard BERT as fallback")
        return False


def run_system_test():
    """Run a basic system test"""
    logger.info("Running system test...")
    
    try:
        # Import main components
        from config import FLASK_CONFIG
        from dataset_parser import dataset_parser
        from clinicalbert_processor import clinicalbert_processor
        from keyword_matcher import keyword_matcher
        from pmb_mapper import pmb_mapper
        from compliance_engine import compliance_engine
        from pdf_generator import pdf_generator
        
        logger.info("All modules imported successfully")
        
        # Test dataset loading
        if dataset_parser.load_dataset():
            logger.info("Dataset loaded successfully")
        else:
            logger.warning("Dataset loading failed")
        
        return True
        
    except Exception as e:
        logger.error(f"System test failed: {e}")
        return False


def main():
    """Main setup function"""
    logger.info("Starting Authi 1.0 setup...")
    
    # Check Python version
    if not check_python_version():
        return False
    
    # Create directories
    if not create_directories():
        return False
    
    # Install dependencies
    if not install_dependencies():
        return False
    
    # Check dataset
    check_dataset()
    
    # Check ClinicalBERT
    check_clinicalbert()
    
    # Run system test
    if not run_system_test():
        logger.warning("System test failed, but setup completed")
    
    logger.info("Setup completed successfully!")
    logger.info("You can now run the application with: python main.py --mode web")
    
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
