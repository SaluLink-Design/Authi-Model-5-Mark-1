"""
Authi 1.0 Main Application Runner
Entry point for the diagnostic coding assistant
"""

import os
import sys
import logging
from pathlib import Path

# Add the current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from config import LOGGING_CONFIG
from dataset_parser import dataset_parser
from clinicalbert_processor import clinicalbert_processor
from keyword_matcher import keyword_matcher
from pmb_mapper import pmb_mapper
from compliance_engine import compliance_engine
from pdf_generator import pdf_generator

# Configure logging
logging.config.dictConfig(LOGGING_CONFIG)
logger = logging.getLogger(__name__)


def initialize_system():
    """Initialize all system components"""
    logger.info("Initializing Authi 1.0 system...")
    
    try:
        # Load dataset
        logger.info("Loading PMB/ICD-10 dataset...")
        if not dataset_parser.load_dataset():
            logger.error("Failed to load dataset")
            return False
        
        logger.info(f"Dataset loaded successfully: {len(dataset_parser.get_all_icd_codes())} ICD codes, {len(dataset_parser.get_all_pmb_codes())} PMB codes")
        
        # Initialize ClinicalBERT processor
        logger.info("Initializing ClinicalBERT processor...")
        # The processor will load automatically in its __init__
        
        # Test keyword matcher
        logger.info("Testing keyword matcher...")
        test_keywords = {
            'symptoms': ['weakness', 'paralysis'],
            'conditions': ['guillain.barre'],
            'procedures': ['plasmapheresis'],
            'medications': [],
            'general_terms': []
        }
        test_results = keyword_matcher.match_keywords_to_icd(test_keywords)
        logger.info(f"Keyword matcher test: {len(test_results)} ICD suggestions found")
        
        # Test PMB mapper
        logger.info("Testing PMB mapper...")
        test_icd = "G61.0"  # Guillain-Barré syndrome
        test_pmb = pmb_mapper.map_icd_to_pmb(test_icd)
        if test_pmb:
            logger.info(f"PMB mapper test: ICD {test_icd} mapped to PMB {test_pmb['pmb_code']}")
        else:
            logger.warning(f"PMB mapper test: No mapping found for ICD {test_icd}")
        
        # Test compliance engine
        logger.info("Testing compliance engine...")
        test_case_id = "test-case-001"
        test_case = compliance_engine.create_case(
            case_id=test_case_id,
            clinical_text="Test clinical notes for system initialization",
            user_role="Specialist",
            workflow_type="Specialist-Led with Assistant Compliance"
        )
        logger.info(f"Compliance engine test: Case {test_case_id} created")
        
        # Clean up test case
        if test_case_id in compliance_engine.active_cases:
            del compliance_engine.active_cases[test_case_id]
        
        logger.info("System initialization completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f"System initialization failed: {str(e)}")
        return False


def run_web_application():
    """Run the Flask web application"""
    from app import app
    
    logger.info("Starting Authi 1.0 web application...")
    
    # Initialize system before starting web app
    if not initialize_system():
        logger.error("System initialization failed. Exiting.")
        return
    
    # Run the Flask app
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=False,  # Set to False for production
        threaded=True
    )


def run_cli_demo():
    """Run a command-line interface demo"""
    logger.info("Starting Authi 1.0 CLI demo...")
    
    # Initialize system
    if not initialize_system():
        logger.error("System initialization failed. Exiting.")
        return
    
    print("\n" + "="*60)
    print("Authi 1.0 - Diagnostic Coding Assistant")
    print("CLI Demo Mode")
    print("="*60)
    
    while True:
        print("\nOptions:")
        print("1. Analyze clinical notes")
        print("2. Search ICD codes")
        print("3. Get PMB mapping")
        print("4. Generate sample case")
        print("5. Exit")
        
        choice = input("\nEnter your choice (1-5): ").strip()
        
        if choice == '1':
            analyze_notes_cli()
        elif choice == '2':
            search_icd_cli()
        elif choice == '3':
            get_pmb_mapping_cli()
        elif choice == '4':
            generate_sample_case_cli()
        elif choice == '5':
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Please try again.")


def analyze_notes_cli():
    """CLI function to analyze clinical notes"""
    print("\n" + "-"*40)
    print("Clinical Notes Analysis")
    print("-"*40)
    
    # Sample clinical notes
    sample_notes = """
    Patient presents with acute onset of weakness in both lower extremities. 
    Loss of deep tendon reflexes noted. History of recent viral infection. 
    Suspected Guillain-Barré syndrome. Requires immediate neurological assessment 
    and potential plasmapheresis.
    """
    
    print("Sample clinical notes:")
    print(sample_notes)
    
    # Analyze the notes
    analysis = keyword_matcher.analyze_clinical_note(sample_notes)
    
    print("\nAnalysis Results:")
    print(f"Confidence Score: {analysis['confidence']:.1%}")
    print(f"Processing Time: {analysis['processing_time']:.2f} seconds")
    
    print("\nExtracted Keywords:")
    for category, keywords in analysis['keywords'].items():
        if keywords:
            print(f"  {category.title()}: {', '.join(keywords)}")
    
    print("\nTop ICD-10 Suggestions:")
    for i, suggestion in enumerate(analysis['icd_suggestions'][:3], 1):
        print(f"  {i}. {suggestion['icd_code']} - {suggestion['description']}")
        print(f"     PMB: {suggestion['pmb_code']} - {suggestion['pmb_description']}")
        print(f"     Score: {suggestion['score']:.1%}")


def search_icd_cli():
    """CLI function to search ICD codes"""
    print("\n" + "-"*40)
    print("ICD Code Search")
    print("-"*40)
    
    search_term = input("Enter search term (e.g., 'paralysis', 'asthma'): ").strip()
    
    if not search_term:
        print("No search term provided.")
        return
    
    # Search for ICD codes
    keywords = {'general_terms': [search_term]}
    results = keyword_matcher.match_keywords_to_icd(keywords)
    
    print(f"\nSearch results for '{search_term}':")
    if results:
        for i, result in enumerate(results[:5], 1):
            print(f"  {i}. {result['icd_code']} - {result['description']}")
            print(f"     PMB: {result['pmb_code']} - {result['pmb_description']}")
            print(f"     Score: {result['score']:.1%}")
    else:
        print("  No matching ICD codes found.")


def get_pmb_mapping_cli():
    """CLI function to get PMB mapping"""
    print("\n" + "-"*40)
    print("PMB Code Mapping")
    print("-"*40)
    
    icd_code = input("Enter ICD-10 code (e.g., 'G61.0'): ").strip()
    
    if not icd_code:
        print("No ICD code provided.")
        return
    
    # Get PMB mapping
    pmb_mapping = pmb_mapper.map_icd_to_pmb(icd_code)
    
    if pmb_mapping:
        print(f"\nPMB Mapping for {icd_code}:")
        print(f"  ICD-10: {pmb_mapping['icd_code']} - {pmb_mapping['icd_description']}")
        print(f"  PMB Code: {pmb_mapping['pmb_code']} - {pmb_mapping['pmb_description']}")
        print(f"  Category: {pmb_mapping['category']}")
        
        print("\nTreatment Components:")
        for component in pmb_mapping['treatment_components']:
            print(f"  • {component['name']}")
            print(f"    Type: {component['type']}")
            print(f"    Required: {component['required']}")
        
        print("\nDocumentation Requirements:")
        for req in pmb_mapping['documentation_requirements']:
            print(f"  • {req['name']}")
    else:
        print(f"No PMB mapping found for ICD code {icd_code}")


def generate_sample_case_cli():
    """CLI function to generate a sample case"""
    print("\n" + "-"*40)
    print("Sample Case Generation")
    print("-"*40)
    
    # Create a sample case
    case_id = "sample-case-001"
    clinical_text = """
    Patient presents with acute onset of weakness in both lower extremities. 
    Loss of deep tendon reflexes noted. History of recent viral infection. 
    Suspected Guillain-Barré syndrome. Requires immediate neurological assessment 
    and potential plasmapheresis.
    """
    
    # Create case
    case = compliance_engine.create_case(
        case_id=case_id,
        clinical_text=clinical_text,
        user_role="Specialist",
        workflow_type="Specialist-Led with Assistant Compliance"
    )
    
    # Analyze case
    analysis = compliance_engine.analyze_case(case_id)
    
    # Select top ICD suggestion
    if analysis['icd_suggestions']:
        top_icd = analysis['icd_suggestions'][0]['icd_code']
        icd_selection = compliance_engine.select_icd_code(case_id, top_icd, "Specialist")
        
        print(f"Sample case created: {case_id}")
        print(f"Selected ICD code: {top_icd}")
        
        # Get compliance guidance
        guidance = compliance_engine.get_compliance_guidance(case_id)
        print(f"Compliance score: {guidance['compliance_score']:.1%}")
        
        # Generate PDF
        try:
            pdf_path = pdf_generator.generate_claim_package(case)
            print(f"PDF generated: {pdf_path}")
        except Exception as e:
            print(f"PDF generation failed: {str(e)}")
    
    # Clean up
    if case_id in compliance_engine.active_cases:
        del compliance_engine.active_cases[case_id]


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Authi 1.0 - Diagnostic Coding Assistant")
    parser.add_argument("--mode", choices=["web", "cli"], default="web", 
                       help="Run mode: web (Flask app) or cli (command line demo)")
    
    args = parser.parse_args()
    
    if args.mode == "web":
        run_web_application()
    elif args.mode == "cli":
        run_cli_demo()
