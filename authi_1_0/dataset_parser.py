"""
Dataset Parser for PMB/ICD-10 Mapping Data
Handles loading and structuring the Brain and Nervous System + Respiratory System dataset
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
import logging
from pathlib import Path
import re

from config import DATASET_PATH, PMB_CATEGORIES

logger = logging.getLogger(__name__)


class PMBDatasetParser:
    """
    Parser for PMB/ICD-10 mapping dataset
    Handles the structured data from the CSV file containing PMB codes, ICD-10 codes,
    treatment components, and documentation requirements.
    """
    
    def __init__(self, dataset_path: str = None):
        """
        Initialize the dataset parser
        
        Args:
            dataset_path: Path to the CSV dataset file
        """
        self.dataset_path = dataset_path or DATASET_PATH
        self.df = None
        self.pmb_data = {}
        self.icd_data = {}
        self.treatment_components = {}
        self.documentation_requirements = {}
        
    def load_dataset(self) -> bool:
        """
        Load and parse the PMB/ICD-10 dataset from CSV
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            logger.info(f"Loading dataset from: {self.dataset_path}")
            self.df = pd.read_csv(self.dataset_path)
            
            # Clean and structure the data
            self._clean_data()
            self._structure_data()
            
            logger.info(f"Successfully loaded dataset with {len(self.df)} records")
            return True
            
        except Exception as e:
            logger.error(f"Error loading dataset: {str(e)}")
            return False
    
    def _clean_data(self):
        """Clean the raw dataset data"""
        # Remove empty rows
        self.df = self.df.dropna(how='all')
        
        # Fill forward for category headers
        self.df['PMB Code'] = self.df['PMB Code'].fillna(method='ffill')
        self.df['PMB Description'] = self.df['PMB Description'].fillna(method='ffill')
        
        # Clean text fields
        text_columns = ['PMB Description', 'Treatment Component', 'ICD10 Description', 'Comments']
        for col in text_columns:
            if col in self.df.columns:
                self.df[col] = self.df[col].fillna('').astype(str).str.strip()
        
        # Remove category header rows (rows without ICD codes)
        self.df = self.df[self.df['ICD10 Code'].notna()]
        self.df = self.df[self.df['ICD10 Code'] != '']
    
    def _structure_data(self):
        """Structure the cleaned data into organized dictionaries"""
        # Group by PMB Code
        for pmb_code, group in self.df.groupby('PMB Code'):
            pmb_desc = group['PMB Description'].iloc[0]
            treatment_comp = group['Treatment Component'].iloc[0]
            
            # Get all ICD-10 codes for this PMB
            icd_codes = []
            for _, row in group.iterrows():
                if pd.notna(row['ICD10 Code']) and row['ICD10 Code'] != '':
                    icd_codes.append({
                        'code': row['ICD10 Code'],
                        'description': row['ICD10 Description'],
                        'comments': row.get('Comments', '')
                    })
            
            # Store PMB data
            self.pmb_data[pmb_code] = {
                'description': pmb_desc,
                'treatment_components': self._parse_treatment_components(treatment_comp),
                'icd_codes': icd_codes,
                'category': self._determine_category(pmb_desc)
            }
            
            # Store ICD-10 data for reverse lookup
            for icd_info in icd_codes:
                self.icd_data[icd_info['code']] = {
                    'description': icd_info['description'],
                    'pmb_code': pmb_code,
                    'pmb_description': pmb_desc,
                    'treatment_components': self._parse_treatment_components(treatment_comp),
                    'comments': icd_info['comments']
                }
    
    def _parse_treatment_components(self, treatment_text: str) -> List[Dict]:
        """
        Parse treatment components from text
        
        Args:
            treatment_text: Raw treatment component text
            
        Returns:
            List of structured treatment components
        """
        if not treatment_text or treatment_text == '':
            return []
        
        components = []
        
        # Split by semicolon and clean
        parts = [part.strip() for part in treatment_text.split(';')]
        
        for part in parts:
            if part:
                # Determine component type
                component_type = self._classify_treatment_type(part)
                
                components.append({
                    'name': part,
                    'type': component_type,
                    'required': True,  # Default to required
                    'details_required': self._requires_details(part)
                })
        
        return components
    
    def _classify_treatment_type(self, treatment: str) -> str:
        """
        Classify treatment component type
        
        Args:
            treatment: Treatment component text
            
        Returns:
            Treatment type classification
        """
        treatment_lower = treatment.lower()
        
        if any(word in treatment_lower for word in ['medical', 'management', 'therapy']):
            return 'medical_management'
        elif any(word in treatment_lower for word in ['surgical', 'surgery', 'operation']):
            return 'surgical'
        elif any(word in treatment_lower for word in ['ventilation', 'respiratory', 'breathing']):
            return 'respiratory'
        elif any(word in treatment_lower for word in ['radiation', 'chemotherapy', 'oncology']):
            return 'oncology'
        elif any(word in treatment_lower for word in ['diagnosis', 'initial', 'assessment']):
            return 'diagnostic'
        else:
            return 'other'
    
    def _requires_details(self, treatment: str) -> bool:
        """
        Determine if treatment component requires additional details
        
        Args:
            treatment: Treatment component text
            
        Returns:
            True if details are required
        """
        detail_indicators = ['type', 'specific', 'detailed', 'particular', 'specific type']
        treatment_lower = treatment.lower()
        
        return any(indicator in treatment_lower for indicator in detail_indicators)
    
    def _determine_category(self, pmb_description: str) -> str:
        """
        Determine PMB category from description
        
        Args:
            pmb_description: PMB description text
            
        Returns:
            Category name
        """
        desc_lower = pmb_description.lower()
        
        if any(word in desc_lower for word in ['brain', 'nervous', 'neurological', 'paralysis', 'parkinson', 'tumor']):
            return 'BRAIN_AND_NERVOUS_SYSTEM'
        elif any(word in desc_lower for word in ['respiratory', 'lung', 'breathing', 'ventilation', 'asthma']):
            return 'RESPIRATORY_SYSTEM'
        else:
            return 'UNKNOWN'
    
    def get_pmb_by_code(self, pmb_code: str) -> Optional[Dict]:
        """
        Get PMB information by code
        
        Args:
            pmb_code: PMB code to lookup
            
        Returns:
            PMB information dictionary or None
        """
        return self.pmb_data.get(pmb_code)
    
    def get_icd_by_code(self, icd_code: str) -> Optional[Dict]:
        """
        Get ICD-10 information by code
        
        Args:
            icd_code: ICD-10 code to lookup
            
        Returns:
            ICD-10 information dictionary or None
        """
        return self.icd_data.get(icd_code)
    
    def search_icd_by_keywords(self, keywords: List[str], max_results: int = 5) -> List[Dict]:
        """
        Search ICD-10 codes by keywords
        
        Args:
            keywords: List of keywords to search for
            max_results: Maximum number of results to return
            
        Returns:
            List of matching ICD-10 codes with scores
        """
        results = []
        keywords_lower = [kw.lower() for kw in keywords]
        
        for icd_code, icd_info in self.icd_data.items():
            score = self._calculate_keyword_score(keywords_lower, icd_info)
            if score > 0:
                results.append({
                    'icd_code': icd_code,
                    'description': icd_info['description'],
                    'pmb_code': icd_info['pmb_code'],
                    'pmb_description': icd_info['pmb_description'],
                    'treatment_components': icd_info['treatment_components'],
                    'score': score
                })
        
        # Sort by score and return top results
        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:max_results]
    
    def _calculate_keyword_score(self, keywords: List[str], icd_info: Dict) -> float:
        """
        Calculate keyword matching score for ICD-10 code
        
        Args:
            keywords: List of keywords to match
            icd_info: ICD-10 information dictionary
            
        Returns:
            Matching score (0.0 to 1.0)
        """
        score = 0.0
        total_keywords = len(keywords)
        
        if total_keywords == 0:
            return 0.0
        
        # Search in ICD description
        icd_desc_lower = icd_info['description'].lower()
        for keyword in keywords:
            if keyword in icd_desc_lower:
                score += 1.0
        
        # Search in PMB description
        pmb_desc_lower = icd_info['pmb_description'].lower()
        for keyword in keywords:
            if keyword in pmb_desc_lower:
                score += 0.5  # Lower weight for PMB description
        
        # Search in comments
        if icd_info.get('comments'):
            comments_lower = icd_info['comments'].lower()
            for keyword in keywords:
                if keyword in comments_lower:
                    score += 0.3  # Even lower weight for comments
        
        return score / total_keywords
    
    def get_all_pmb_codes(self) -> List[str]:
        """Get all available PMB codes"""
        return list(self.pmb_data.keys())
    
    def get_all_icd_codes(self) -> List[str]:
        """Get all available ICD-10 codes"""
        return list(self.icd_data.keys())
    
    def get_pmb_by_category(self, category: str) -> List[Dict]:
        """
        Get all PMB codes in a specific category
        
        Args:
            category: Category name
            
        Returns:
            List of PMB information dictionaries
        """
        results = []
        for pmb_code, pmb_info in self.pmb_data.items():
            if pmb_info['category'] == category:
                results.append({
                    'pmb_code': pmb_code,
                    **pmb_info
                })
        return results
    
    def get_documentation_requirements(self, pmb_code: str) -> List[str]:
        """
        Get documentation requirements for a PMB code
        
        Args:
            pmb_code: PMB code
            
        Returns:
            List of documentation requirements
        """
        pmb_info = self.get_pmb_by_code(pmb_code)
        if not pmb_info:
            return []
        
        # Generate documentation requirements based on treatment components
        requirements = []
        for component in pmb_info['treatment_components']:
            if component['type'] == 'medical_management':
                requirements.extend(['Medical records', 'Treatment plan', 'Progress notes'])
            elif component['type'] == 'surgical':
                requirements.extend(['Surgical notes', 'Operative report', 'Pre/post-operative assessments'])
            elif component['type'] == 'respiratory':
                requirements.extend(['Ventilator settings', 'Respiratory assessments', 'ICU charts'])
            elif component['type'] == 'oncology':
                requirements.extend(['Oncology reports', 'Treatment protocols', 'Response assessments'])
            elif component['type'] == 'diagnostic':
                requirements.extend(['Diagnostic reports', 'Imaging studies', 'Laboratory results'])
        
        # Remove duplicates while preserving order
        seen = set()
        unique_requirements = []
        for req in requirements:
            if req not in seen:
                seen.add(req)
                unique_requirements.append(req)
        
        return unique_requirements


# Global dataset instance
dataset_parser = PMBDatasetParser()
