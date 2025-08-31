"""
PMB Code Mapping System
Links ICD-10 codes to PMB codes and manages treatment components
"""

import logging
from typing import List, Dict, Optional, Tuple
from enum import Enum

from config import PMB_CATEGORIES
from dataset_parser import dataset_parser

logger = logging.getLogger(__name__)


class TreatmentType(Enum):
    """Treatment component types"""
    MEDICAL_MANAGEMENT = "medical_management"
    SURGICAL = "surgical"
    RESPIRATORY = "respiratory"
    ONCOLOGY = "oncology"
    DIAGNOSTIC = "diagnostic"
    OTHER = "other"


class ComplianceLevel(Enum):
    """Compliance requirement levels"""
    REQUIRED = "required"
    RECOMMENDED = "recommended"
    OPTIONAL = "optional"


class PMBMapper:
    """
    Maps ICD-10 codes to PMB codes and manages treatment components
    """
    
    def __init__(self):
        """Initialize the PMB mapper"""
        self.dataset = dataset_parser
        
        # Treatment component templates
        self.treatment_templates = {
            TreatmentType.MEDICAL_MANAGEMENT: {
                'name': 'Medical Management',
                'description': 'Comprehensive medical treatment and monitoring',
                'requirements': [
                    'Treatment plan documentation',
                    'Progress notes',
                    'Medication records',
                    'Vital signs monitoring',
                    'Response assessment'
                ],
                'compliance_level': ComplianceLevel.REQUIRED
            },
            TreatmentType.SURGICAL: {
                'name': 'Surgical Management',
                'description': 'Surgical intervention and post-operative care',
                'requirements': [
                    'Pre-operative assessment',
                    'Surgical consent',
                    'Operative report',
                    'Post-operative care plan',
                    'Complication monitoring'
                ],
                'compliance_level': ComplianceLevel.REQUIRED
            },
            TreatmentType.RESPIRATORY: {
                'name': 'Respiratory Support',
                'description': 'Respiratory care and ventilation management',
                'requirements': [
                    'Respiratory assessment',
                    'Ventilator settings documentation',
                    'ICU monitoring charts',
                    'Weaning protocols',
                    'Respiratory function tests'
                ],
                'compliance_level': ComplianceLevel.REQUIRED
            },
            TreatmentType.ONCOLOGY: {
                'name': 'Oncology Treatment',
                'description': 'Cancer treatment including radiation and chemotherapy',
                'requirements': [
                    'Oncology consultation',
                    'Treatment protocol documentation',
                    'Response assessment',
                    'Side effect monitoring',
                    'Follow-up care plan'
                ],
                'compliance_level': ComplianceLevel.REQUIRED
            },
            TreatmentType.DIAGNOSTIC: {
                'name': 'Diagnostic Assessment',
                'description': 'Initial diagnosis and assessment procedures',
                'requirements': [
                    'Clinical assessment',
                    'Diagnostic imaging',
                    'Laboratory results',
                    'Specialist consultation',
                    'Diagnosis confirmation'
                ],
                'compliance_level': ComplianceLevel.REQUIRED
            }
        }
        
        # Documentation requirements by treatment type
        self.documentation_requirements = {
            TreatmentType.MEDICAL_MANAGEMENT: [
                'Medical records',
                'Treatment plan',
                'Progress notes',
                'Medication list',
                'Vital signs chart'
            ],
            TreatmentType.SURGICAL: [
                'Surgical notes',
                'Operative report',
                'Pre/post-operative assessments',
                'Anesthesia records',
                'Recovery notes'
            ],
            TreatmentType.RESPIRATORY: [
                'Ventilator settings',
                'Respiratory assessments',
                'ICU charts',
                'Arterial blood gas results',
                'Chest X-rays'
            ],
            TreatmentType.ONCOLOGY: [
                'Oncology reports',
                'Treatment protocols',
                'Response assessments',
                'Side effect documentation',
                'Follow-up plans'
            ],
            TreatmentType.DIAGNOSTIC: [
                'Diagnostic reports',
                'Imaging studies',
                'Laboratory results',
                'Specialist consultations',
                'Assessment forms'
            ]
        }
    
    def map_icd_to_pmb(self, icd_code: str) -> Optional[Dict]:
        """
        Map ICD-10 code to PMB code and treatment components
        
        Args:
            icd_code: ICD-10 code
            
        Returns:
            PMB mapping information or None
        """
        icd_info = self.dataset.get_icd_by_code(icd_code)
        if not icd_info:
            logger.warning(f"ICD-10 code {icd_code} not found in dataset")
            return None
        
        pmb_code = icd_info['pmb_code']
        pmb_info = self.dataset.get_pmb_by_code(pmb_code)
        
        if not pmb_info:
            logger.warning(f"PMB code {pmb_code} not found in dataset")
            return None
        
        # Get treatment components
        treatment_components = self._process_treatment_components(
            icd_info['treatment_components'],
            pmb_info['treatment_components']
        )
        
        # Get documentation requirements
        documentation_requirements = self._get_documentation_requirements(treatment_components)
        
        return {
            'icd_code': icd_code,
            'icd_description': icd_info['description'],
            'pmb_code': pmb_code,
            'pmb_description': pmb_info['description'],
            'category': pmb_info['category'],
            'treatment_components': treatment_components,
            'documentation_requirements': documentation_requirements,
            'compliance_checklist': self._generate_compliance_checklist(treatment_components),
            'comments': icd_info.get('comments', '')
        }
    
    def _process_treatment_components(self, icd_components: List[Dict], pmb_components: List[Dict]) -> List[Dict]:
        """
        Process and enhance treatment components
        
        Args:
            icd_components: Treatment components from ICD info
            pmb_components: Treatment components from PMB info
            
        Returns:
            Enhanced treatment components list
        """
        # Use PMB components as primary source, fallback to ICD components
        primary_components = pmb_components if pmb_components else icd_components
        
        enhanced_components = []
        
        for component in primary_components:
            # Determine treatment type
            treatment_type = self._classify_treatment_type(component['name'])
            
            # Get template information
            template = self.treatment_templates.get(treatment_type, {})
            
            enhanced_component = {
                'name': component['name'],
                'type': treatment_type.value,
                'description': template.get('description', component['name']),
                'required': component.get('required', True),
                'details_required': component.get('details_required', False),
                'compliance_level': template.get('compliance_level', ComplianceLevel.REQUIRED).value,
                'requirements': template.get('requirements', []),
                'documentation_needed': self.documentation_requirements.get(treatment_type, []),
                'status': 'pending',  # Will be updated during workflow
                'details': '',  # Will be filled by user
                'notes': ''
            }
            
            enhanced_components.append(enhanced_component)
        
        return enhanced_components
    
    def _classify_treatment_type(self, treatment_name: str) -> TreatmentType:
        """
        Classify treatment component type
        
        Args:
            treatment_name: Name of treatment component
            
        Returns:
            Treatment type classification
        """
        treatment_lower = treatment_name.lower()
        
        if any(word in treatment_lower for word in ['medical', 'management', 'therapy', 'treatment']):
            return TreatmentType.MEDICAL_MANAGEMENT
        elif any(word in treatment_lower for word in ['surgical', 'surgery', 'operation', 'resection']):
            return TreatmentType.SURGICAL
        elif any(word in treatment_lower for word in ['ventilation', 'respiratory', 'breathing', 'intubation']):
            return TreatmentType.RESPIRATORY
        elif any(word in treatment_lower for word in ['radiation', 'chemotherapy', 'oncology', 'cancer']):
            return TreatmentType.ONCOLOGY
        elif any(word in treatment_lower for word in ['diagnosis', 'initial', 'assessment', 'evaluation']):
            return TreatmentType.DIAGNOSTIC
        else:
            return TreatmentType.OTHER
    
    def _get_documentation_requirements(self, treatment_components: List[Dict]) -> List[Dict]:
        """
        Get documentation requirements for treatment components
        
        Args:
            treatment_components: List of treatment components
            
        Returns:
            List of documentation requirements
        """
        all_requirements = []
        seen_requirements = set()
        
        for component in treatment_components:
            treatment_type = TreatmentType(component['type'])
            requirements = self.documentation_requirements.get(treatment_type, [])
            
            for req in requirements:
                if req not in seen_requirements:
                    seen_requirements.add(req)
                    all_requirements.append({
                        'name': req,
                        'type': treatment_type.value,
                        'required': True,
                        'status': 'pending',
                        'uploaded_files': [],
                        'notes': ''
                    })
        
        return all_requirements
    
    def _generate_compliance_checklist(self, treatment_components: List[Dict]) -> List[Dict]:
        """
        Generate compliance checklist for treatment components
        
        Args:
            treatment_components: List of treatment components
            
        Returns:
            List of compliance checklist items
        """
        checklist = []
        
        for component in treatment_components:
            # Add treatment component to checklist
            checklist.append({
                'item': f"Treatment: {component['name']}",
                'type': 'treatment',
                'required': component['required'],
                'status': 'pending',
                'details': component.get('details', ''),
                'notes': component.get('notes', '')
            })
            
            # Add documentation requirements
            for doc_req in component.get('documentation_needed', []):
                checklist.append({
                    'item': f"Documentation: {doc_req}",
                    'type': 'documentation',
                    'required': True,
                    'status': 'pending',
                    'uploaded_files': [],
                    'notes': ''
                })
        
        return checklist
    
    def get_pmb_by_category(self, category: str) -> List[Dict]:
        """
        Get all PMB codes in a specific category
        
        Args:
            category: PMB category name
            
        Returns:
            List of PMB information dictionaries
        """
        return self.dataset.get_pmb_by_category(category)
    
    def get_treatment_component_details(self, treatment_type: str) -> Optional[Dict]:
        """
        Get detailed information for a treatment component type
        
        Args:
            treatment_type: Treatment type string
            
        Returns:
            Treatment component details or None
        """
        try:
            treatment_enum = TreatmentType(treatment_type)
            return self.treatment_templates.get(treatment_enum)
        except ValueError:
            logger.warning(f"Invalid treatment type: {treatment_type}")
            return None
    
    def validate_treatment_selection(self, icd_code: str, selected_treatments: List[str]) -> Dict:
        """
        Validate selected treatments against ICD-10 requirements
        
        Args:
            icd_code: ICD-10 code
            selected_treatments: List of selected treatment names
            
        Returns:
            Validation results
        """
        pmb_mapping = self.map_icd_to_pmb(icd_code)
        if not pmb_mapping:
            return {
                'valid': False,
                'errors': [f"ICD-10 code {icd_code} not found"],
                'warnings': []
            }
        
        required_treatments = [comp['name'] for comp in pmb_mapping['treatment_components'] if comp['required']]
        selected_set = set(selected_treatments)
        required_set = set(required_treatments)
        
        errors = []
        warnings = []
        
        # Check for missing required treatments
        missing_required = required_set - selected_set
        if missing_required:
            errors.append(f"Missing required treatments: {', '.join(missing_required)}")
        
        # Check for invalid treatments
        valid_treatments = set(comp['name'] for comp in pmb_mapping['treatment_components'])
        invalid_treatments = selected_set - valid_treatments
        if invalid_treatments:
            warnings.append(f"Invalid treatments selected: {', '.join(invalid_treatments)}")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings,
            'required_treatments': required_treatments,
            'valid_treatments': list(valid_treatments)
        }
    
    def get_compliance_score(self, icd_code: str, completed_items: List[str]) -> Dict:
        """
        Calculate compliance score for a case
        
        Args:
            icd_code: ICD-10 code
            completed_items: List of completed checklist items
            
        Returns:
            Compliance score and details
        """
        pmb_mapping = self.map_icd_to_pmb(icd_code)
        if not pmb_mapping:
            return {
                'score': 0.0,
                'percentage': 0,
                'total_items': 0,
                'completed_items': 0,
                'missing_items': [],
                'compliance_level': 'Non-compliant'
            }
        
        checklist = pmb_mapping['compliance_checklist']
        total_items = len(checklist)
        completed_count = 0
        missing_items = []
        
        for item in checklist:
            if item['item'] in completed_items:
                completed_count += 1
            else:
                missing_items.append(item['item'])
        
        score = completed_count / total_items if total_items > 0 else 0.0
        percentage = int(score * 100)
        
        # Determine compliance level
        if percentage >= 90:
            compliance_level = 'Fully Compliant'
        elif percentage >= 70:
            compliance_level = 'Mostly Compliant'
        elif percentage >= 50:
            compliance_level = 'Partially Compliant'
        else:
            compliance_level = 'Non-compliant'
        
        return {
            'score': score,
            'percentage': percentage,
            'total_items': total_items,
            'completed_items': completed_count,
            'missing_items': missing_items,
            'compliance_level': compliance_level
        }
    
    def generate_treatment_guidance(self, icd_code: str) -> Dict:
        """
        Generate treatment guidance for an ICD-10 code
        
        Args:
            icd_code: ICD-10 code
            
        Returns:
            Treatment guidance dictionary
        """
        pmb_mapping = self.map_icd_to_pmb(icd_code)
        if not pmb_mapping:
            return {
                'guidance': f"No guidance available for ICD-10 code {icd_code}",
                'treatments': [],
                'documentation': [],
                'notes': []
            }
        
        guidance_parts = []
        treatments = []
        documentation = []
        notes = []
        
        # Generate guidance for each treatment component
        for component in pmb_mapping['treatment_components']:
            treatment_guidance = self._generate_treatment_guidance(component)
            guidance_parts.append(treatment_guidance['guidance'])
            treatments.append(treatment_guidance['treatment'])
            documentation.extend(treatment_guidance['documentation'])
            notes.extend(treatment_guidance['notes'])
        
        return {
            'guidance': '; '.join(guidance_parts),
            'treatments': treatments,
            'documentation': documentation,
            'notes': notes,
            'pmb_code': pmb_mapping['pmb_code'],
            'pmb_description': pmb_mapping['pmb_description']
        }
    
    def _generate_treatment_guidance(self, component: Dict) -> Dict:
        """
        Generate guidance for a specific treatment component
        
        Args:
            component: Treatment component dictionary
            
        Returns:
            Treatment guidance dictionary
        """
        treatment_type = TreatmentType(component['type'])
        name = component['name']
        
        guidance = f"Implement {name}"
        treatment = {
            'name': name,
            'type': component['type'],
            'required': component['required'],
            'details_required': component['details_required']
        }
        
        documentation = component.get('documentation_needed', [])
        notes = []
        
        # Add specific guidance based on treatment type
        if treatment_type == TreatmentType.MEDICAL_MANAGEMENT:
            guidance += " with comprehensive monitoring and documentation"
            notes.append("Ensure regular progress notes and medication records")
        elif treatment_type == TreatmentType.SURGICAL:
            guidance += " following standard surgical protocols"
            notes.append("Obtain informed consent and document pre/post-operative care")
        elif treatment_type == TreatmentType.RESPIRATORY:
            guidance += " with appropriate respiratory monitoring"
            notes.append("Document ventilator settings and respiratory assessments")
        elif treatment_type == TreatmentType.ONCOLOGY:
            guidance += " according to oncology protocols"
            notes.append("Follow treatment protocols and monitor for side effects")
        elif treatment_type == TreatmentType.DIAGNOSTIC:
            guidance += " with proper diagnostic documentation"
            notes.append("Ensure all diagnostic results are properly documented")
        
        if component['details_required']:
            guidance += " (additional details required)"
            notes.append("Please provide specific details for this treatment component")
        
        return {
            'guidance': guidance,
            'treatment': treatment,
            'documentation': documentation,
            'notes': notes
        }


# Global mapper instance
pmb_mapper = PMBMapper()
