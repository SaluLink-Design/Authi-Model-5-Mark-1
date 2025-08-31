"""
Compliance Engine
Guides treatment selection and documentation requirements for PMB compliance
"""

import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from enum import Enum
import json

from config import PMB_CATEGORIES, USER_ROLES
from pmb_mapper import pmb_mapper, TreatmentType, ComplianceLevel

logger = logging.getLogger(__name__)


class CaseStatus(Enum):
    """Case processing status"""
    DRAFT = "draft"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    COMPLETED = "completed"


class ComplianceEngine:
    """
    Manages PMB compliance requirements and guides users through the process
    """
    
    def __init__(self):
        """Initialize the compliance engine"""
        self.pmb_mapper = pmb_mapper
        
        # Compliance rules and requirements
        self.compliance_rules = {
            'required_documentation': {
                'medical_management': [
                    'Treatment plan',
                    'Progress notes',
                    'Medication records',
                    'Vital signs monitoring'
                ],
                'surgical': [
                    'Pre-operative assessment',
                    'Surgical consent',
                    'Operative report',
                    'Post-operative care plan'
                ],
                'respiratory': [
                    'Respiratory assessment',
                    'Ventilator settings',
                    'ICU monitoring charts',
                    'Arterial blood gas results'
                ],
                'oncology': [
                    'Oncology consultation',
                    'Treatment protocol',
                    'Response assessment',
                    'Side effect monitoring'
                ],
                'diagnostic': [
                    'Clinical assessment',
                    'Diagnostic imaging',
                    'Laboratory results',
                    'Specialist consultation'
                ]
            },
            'validation_rules': {
                'min_documentation_items': 3,
                'required_treatment_components': True,
                'specialist_approval_required': True,
                'documentation_upload_required': True
            }
        }
        
        # Active cases tracking
        self.active_cases = {}
    
    def create_case(self, case_id: str, clinical_text: str, user_role: str, workflow_type: str) -> Dict:
        """
        Create a new compliance case
        
        Args:
            case_id: Unique case identifier
            clinical_text: Clinical note text
            user_role: User role (specialist/assistant)
            workflow_type: Workflow type
            
        Returns:
            Case information dictionary
        """
        case = {
            'case_id': case_id,
            'clinical_text': clinical_text,
            'user_role': user_role,
            'workflow_type': workflow_type,
            'status': CaseStatus.DRAFT.value,
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat(),
            'icd_suggestions': [],
            'selected_icd': None,
            'pmb_mapping': None,
            'treatment_components': [],
            'selected_treatments': [],
            'documentation_requirements': [],
            'uploaded_documents': [],
            'compliance_checklist': [],
            'compliance_score': 0.0,
            'specialist_approval': None,
            'assistant_notes': '',
            'specialist_notes': '',
            'final_approval': None
        }
        
        self.active_cases[case_id] = case
        logger.info(f"Created new case: {case_id}")
        
        return case
    
    def analyze_case(self, case_id: str) -> Dict:
        """
        Analyze clinical text and suggest ICD-10 codes
        
        Args:
            case_id: Case identifier
            
        Returns:
            Analysis results
        """
        if case_id not in self.active_cases:
            return {'error': 'Case not found'}
        
        case = self.active_cases[case_id]
        clinical_text = case['clinical_text']
        
        # Import here to avoid circular imports
        from keyword_matcher import keyword_matcher
        
        # Analyze the clinical text
        analysis_results = keyword_matcher.analyze_clinical_note(clinical_text)
        
        # Update case with analysis results
        case['icd_suggestions'] = analysis_results['icd_suggestions']
        case['updated_at'] = datetime.now().isoformat()
        
        logger.info(f"Analyzed case {case_id}: {len(analysis_results['icd_suggestions'])} ICD suggestions")
        
        return {
            'case_id': case_id,
            'analysis_results': analysis_results,
            'icd_suggestions': analysis_results['icd_suggestions']
        }
    
    def select_icd_code(self, case_id: str, icd_code: str, user_role: str) -> Dict:
        """
        Select an ICD-10 code for the case
        
        Args:
            case_id: Case identifier
            icd_code: Selected ICD-10 code
            user_role: User role making the selection
            
        Returns:
            Selection results
        """
        if case_id not in self.active_cases:
            return {'error': 'Case not found'}
        
        case = self.active_cases[case_id]
        
        # Validate ICD code is in suggestions
        valid_icd_codes = [suggestion['icd_code'] for suggestion in case['icd_suggestions']]
        if icd_code not in valid_icd_codes:
            return {'error': f'ICD code {icd_code} not in suggestions'}
        
        # Get PMB mapping
        pmb_mapping = self.pmb_mapper.map_icd_to_pmb(icd_code)
        if not pmb_mapping:
            return {'error': f'No PMB mapping found for ICD code {icd_code}'}
        
        # Update case
        case['selected_icd'] = icd_code
        case['pmb_mapping'] = pmb_mapping
        case['treatment_components'] = pmb_mapping['treatment_components']
        case['documentation_requirements'] = pmb_mapping['documentation_requirements']
        case['compliance_checklist'] = pmb_mapping['compliance_checklist']
        case['updated_at'] = datetime.now().isoformat()
        
        # Update status based on user role
        if user_role == USER_ROLES['SPECIALIST']:
            case['status'] = CaseStatus.UNDER_REVIEW.value
        else:
            case['status'] = CaseStatus.DRAFT.value
        
        logger.info(f"Selected ICD code {icd_code} for case {case_id}")
        
        return {
            'case_id': case_id,
            'selected_icd': icd_code,
            'pmb_mapping': pmb_mapping,
            'treatment_components': pmb_mapping['treatment_components'],
            'documentation_requirements': pmb_mapping['documentation_requirements'],
            'compliance_checklist': pmb_mapping['compliance_checklist']
        }
    
    def select_treatments(self, case_id: str, selected_treatments: List[str], user_role: str) -> Dict:
        """
        Select treatment components for the case
        
        Args:
            case_id: Case identifier
            selected_treatments: List of selected treatment names
            user_role: User role making the selection
            
        Returns:
            Selection results
        """
        if case_id not in self.active_cases:
            return {'error': 'Case not found'}
        
        case = self.active_cases[case_id]
        
        if not case['selected_icd']:
            return {'error': 'No ICD code selected'}
        
        # Validate treatment selection
        validation = self.pmb_mapper.validate_treatment_selection(
            case['selected_icd'], 
            selected_treatments
        )
        
        if not validation['valid']:
            return {
                'error': 'Invalid treatment selection',
                'validation_errors': validation['errors'],
                'validation_warnings': validation['warnings']
            }
        
        # Update case
        case['selected_treatments'] = selected_treatments
        case['updated_at'] = datetime.now().isoformat()
        
        # Update compliance checklist
        self._update_compliance_checklist(case)
        
        logger.info(f"Selected treatments for case {case_id}: {selected_treatments}")
        
        return {
            'case_id': case_id,
            'selected_treatments': selected_treatments,
            'validation': validation,
            'compliance_checklist': case['compliance_checklist']
        }
    
    def upload_document(self, case_id: str, document_name: str, document_type: str, 
                       file_path: str, user_role: str) -> Dict:
        """
        Upload a document for the case
        
        Args:
            case_id: Case identifier
            document_name: Name of the document
            document_type: Type of document
            file_path: Path to uploaded file
            user_role: User role uploading the document
            
        Returns:
            Upload results
        """
        if case_id not in self.active_cases:
            return {'error': 'Case not found'}
        
        case = self.active_cases[case_id]
        
        # Create document record
        document = {
            'name': document_name,
            'type': document_type,
            'file_path': file_path,
            'uploaded_by': user_role,
            'uploaded_at': datetime.now().isoformat(),
            'status': 'uploaded'
        }
        
        # Add to case
        case['uploaded_documents'].append(document)
        case['updated_at'] = datetime.now().isoformat()
        
        # Update compliance checklist
        self._update_compliance_checklist(case)
        
        logger.info(f"Uploaded document {document_name} for case {case_id}")
        
        return {
            'case_id': case_id,
            'document': document,
            'total_documents': len(case['uploaded_documents'])
        }
    
    def update_compliance_item(self, case_id: str, item_name: str, status: str, 
                              details: str = '', notes: str = '', user_role: str = '') -> Dict:
        """
        Update a compliance checklist item
        
        Args:
            case_id: Case identifier
            item_name: Name of the compliance item
            status: New status (completed/pending)
            details: Additional details
            notes: Notes
            user_role: User role making the update
            
        Returns:
            Update results
        """
        if case_id not in self.active_cases:
            return {'error': 'Case not found'}
        
        case = self.active_cases[case_id]
        
        # Find and update the item
        for item in case['compliance_checklist']:
            if item['item'] == item_name:
                item['status'] = status
                item['details'] = details
                item['notes'] = notes
                item['updated_by'] = user_role
                item['updated_at'] = datetime.now().isoformat()
                break
        
        case['updated_at'] = datetime.now().isoformat()
        
        # Update compliance score
        self._calculate_compliance_score(case)
        
        logger.info(f"Updated compliance item {item_name} for case {case_id}")
        
        return {
            'case_id': case_id,
            'item_name': item_name,
            'status': status,
            'compliance_score': case['compliance_score']
        }
    
    def get_compliance_guidance(self, case_id: str) -> Dict:
        """
        Get compliance guidance for a case
        
        Args:
            case_id: Case identifier
            
        Returns:
            Compliance guidance
        """
        if case_id not in self.active_cases:
            return {'error': 'Case not found'}
        
        case = self.active_cases[case_id]
        
        if not case['selected_icd']:
            return {'error': 'No ICD code selected'}
        
        # Get treatment guidance
        guidance = self.pmb_mapper.generate_treatment_guidance(case['selected_icd'])
        
        # Get compliance score
        compliance_score = self._calculate_compliance_score(case)
        
        # Get missing items
        missing_items = [item for item in case['compliance_checklist'] if item['status'] == 'pending']
        
        return {
            'case_id': case_id,
            'guidance': guidance,
            'compliance_score': compliance_score,
            'missing_items': missing_items,
            'compliance_checklist': case['compliance_checklist'],
            'documentation_requirements': case['documentation_requirements']
        }
    
    def approve_case(self, case_id: str, user_role: str, approval_notes: str = '') -> Dict:
        """
        Approve a case (specialist only)
        
        Args:
            case_id: Case identifier
            user_role: User role (must be specialist)
            approval_notes: Approval notes
            
        Returns:
            Approval results
        """
        if case_id not in self.active_cases:
            return {'error': 'Case not found'}
        
        if user_role != USER_ROLES['SPECIALIST']:
            return {'error': 'Only specialists can approve cases'}
        
        case = self.active_cases[case_id]
        
        # Check compliance score
        compliance_score = self._calculate_compliance_score(case)
        if compliance_score < 0.8:  # 80% compliance threshold
            return {
                'error': 'Case does not meet compliance requirements',
                'compliance_score': compliance_score,
                'required_score': 0.8
            }
        
        # Update case
        case['specialist_approval'] = {
            'approved': True,
            'approved_by': user_role,
            'approved_at': datetime.now().isoformat(),
            'notes': approval_notes
        }
        case['status'] = CaseStatus.APPROVED.value
        case['updated_at'] = datetime.now().isoformat()
        
        logger.info(f"Approved case {case_id} by {user_role}")
        
        return {
            'case_id': case_id,
            'approved': True,
            'compliance_score': compliance_score,
            'approval_notes': approval_notes
        }
    
    def reject_case(self, case_id: str, user_role: str, rejection_reason: str) -> Dict:
        """
        Reject a case (specialist only)
        
        Args:
            case_id: Case identifier
            user_role: User role (must be specialist)
            rejection_reason: Reason for rejection
            
        Returns:
            Rejection results
        """
        if case_id not in self.active_cases:
            return {'error': 'Case not found'}
        
        if user_role != USER_ROLES['SPECIALIST']:
            return {'error': 'Only specialists can reject cases'}
        
        case = self.active_cases[case_id]
        
        # Update case
        case['specialist_approval'] = {
            'approved': False,
            'approved_by': user_role,
            'approved_at': datetime.now().isoformat(),
            'notes': rejection_reason
        }
        case['status'] = CaseStatus.REJECTED.value
        case['updated_at'] = datetime.now().isoformat()
        
        logger.info(f"Rejected case {case_id} by {user_role}: {rejection_reason}")
        
        return {
            'case_id': case_id,
            'approved': False,
            'rejection_reason': rejection_reason
        }
    
    def get_case_status(self, case_id: str) -> Dict:
        """
        Get current status of a case
        
        Args:
            case_id: Case identifier
            
        Returns:
            Case status information
        """
        if case_id not in self.active_cases:
            return {'error': 'Case not found'}
        
        case = self.active_cases[case_id]
        compliance_score = self._calculate_compliance_score(case)
        
        return {
            'case_id': case_id,
            'status': case['status'],
            'compliance_score': compliance_score,
            'selected_icd': case['selected_icd'],
            'pmb_mapping': case['pmb_mapping'],
            'selected_treatments': case['selected_treatments'],
            'uploaded_documents': len(case['uploaded_documents']),
            'compliance_checklist': case['compliance_checklist'],
            'created_at': case['created_at'],
            'updated_at': case['updated_at']
        }
    
    def _update_compliance_checklist(self, case: Dict):
        """Update compliance checklist based on current case state"""
        if not case['selected_icd']:
            return
        
        # Update treatment components
        for item in case['compliance_checklist']:
            if item['type'] == 'treatment':
                treatment_name = item['item'].replace('Treatment: ', '')
                if treatment_name in case['selected_treatments']:
                    item['status'] = 'completed'
                else:
                    item['status'] = 'pending'
        
        # Update documentation items
        uploaded_doc_types = [doc['type'] for doc in case['uploaded_documents']]
        for item in case['compliance_checklist']:
            if item['type'] == 'documentation':
                doc_name = item['item'].replace('Documentation: ', '')
                if doc_name in uploaded_doc_types:
                    item['status'] = 'completed'
                else:
                    item['status'] = 'pending'
    
    def _calculate_compliance_score(self, case: Dict) -> float:
        """Calculate compliance score for a case"""
        if not case['compliance_checklist']:
            return 0.0
        
        total_items = len(case['compliance_checklist'])
        completed_items = len([item for item in case['compliance_checklist'] if item['status'] == 'completed'])
        
        score = completed_items / total_items if total_items > 0 else 0.0
        case['compliance_score'] = score
        
        return score
    
    def get_all_cases(self, user_role: str = None) -> List[Dict]:
        """
        Get all cases, optionally filtered by user role
        
        Args:
            user_role: Optional user role filter
            
        Returns:
            List of case summaries
        """
        cases = []
        
        for case_id, case in self.active_cases.items():
            if user_role and case['user_role'] != user_role:
                continue
            
            cases.append({
                'case_id': case_id,
                'status': case['status'],
                'compliance_score': case['compliance_score'],
                'selected_icd': case['selected_icd'],
                'created_at': case['created_at'],
                'updated_at': case['updated_at'],
                'user_role': case['user_role'],
                'workflow_type': case['workflow_type']
            })
        
        # Sort by updated_at descending
        cases.sort(key=lambda x: x['updated_at'], reverse=True)
        
        return cases


# Global compliance engine instance
compliance_engine = ComplianceEngine()
