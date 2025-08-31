"""
Keyword Matching System
Maps extracted medical keywords to ICD-10 codes using similarity scoring
"""

import re
import logging
from typing import List, Dict, Tuple, Optional
from difflib import SequenceMatcher
import numpy as np
from collections import defaultdict

from config import KEYWORD_SIMILARITY_THRESHOLD, MAX_ICD_SUGGESTIONS
from dataset_parser import dataset_parser
from clinicalbert_processor import clinicalbert_processor

logger = logging.getLogger(__name__)


class KeywordMatcher:
    """
    Matches extracted medical keywords to ICD-10 codes using various similarity algorithms
    """
    
    def __init__(self):
        """Initialize the keyword matcher"""
        self.dataset = dataset_parser
        self.clinicalbert = clinicalbert_processor
        
        # Medical term synonyms and variations
        self.synonyms = {
            'paralysis': ['palsy', 'paralyzed', 'paralytic', 'weakness', 'paralysed'],
            'guillain.barre': ['gbs', 'guillain barre', 'guillain-barré', 'acute inflammatory demyelinating polyneuropathy'],
            'poliomyelitis': ['polio', 'poliovirus', 'acute anterior poliomyelitis'],
            'parkinson': ['parkinson\'s', 'parkinsons', 'parkinson disease', 'pd'],
            'dystonia': ['dystonic', 'dystonic disorder', 'muscle dystonia'],
            'tremor': ['tremors', 'shaking', 'tremulous'],
            'asthma': ['bronchial asthma', 'asthmatic', 'reactive airway disease'],
            'copd': ['chronic obstructive pulmonary disease', 'chronic obstructive lung disease'],
            'pneumonia': ['pneumonitis', 'lung infection', 'respiratory infection'],
            'brain tumor': ['brain neoplasm', 'cerebral tumor', 'intracranial tumor', 'brain mass'],
            'meningioma': ['meningeal tumor', 'meningeal neoplasm'],
            'glioma': ['glial tumor', 'astrocytoma', 'oligodendroglioma'],
            'stroke': ['cerebrovascular accident', 'cva', 'brain attack', 'cerebral infarction'],
            'hemorrhage': ['bleeding', 'hemorrhagic', 'bleed'],
            'infarction': ['ischemic', 'ischemia', 'infarct'],
            'ventilation': ['mechanical ventilation', 'ventilator', 'respiratory support'],
            'intubation': ['endotracheal intubation', 'et tube', 'airway management'],
            'tracheostomy': ['tracheotomy', 'trach', 'surgical airway'],
            'plasmapheresis': ['plasma exchange', 'therapeutic plasma exchange', 'tpe'],
            'surgery': ['surgical', 'operation', 'operative', 'resection'],
            'radiation': ['radiotherapy', 'radiation therapy', 'irradiation'],
            'chemotherapy': ['chemo', 'cytotoxic therapy', 'antineoplastic therapy'],
            'mri': ['magnetic resonance imaging', 'mr imaging', 'mr scan'],
            'ct scan': ['computed tomography', 'ct imaging', 'cat scan'],
            'x-ray': ['radiograph', 'xray', 'chest x-ray', 'cxr'],
            'ultrasound': ['sonography', 'ultrasonography', 'echo'],
            'endoscopy': ['endoscopic', 'scope', 'bronchoscopy', 'gastroscopy'],
            'blood test': ['laboratory test', 'lab test', 'blood work', 'hematology'],
            'pathology': ['pathological', 'histopathology', 'biopsy'],
            'culture': ['microbiological culture', 'bacterial culture', 'viral culture']
        }
        
        # Medical term categories for weighted matching
        self.term_weights = {
            'conditions': 1.0,
            'symptoms': 0.8,
            'procedures': 0.9,
            'medications': 0.7,
            'general_terms': 0.5
        }
        
        # Initialize the dataset if not already loaded
        if not self.dataset.df is not None:
            self.dataset.load_dataset()
    
    def match_keywords_to_icd(self, keywords: Dict[str, List[str]], max_results: int = None) -> List[Dict]:
        """
        Match extracted keywords to ICD-10 codes
        
        Args:
            keywords: Dictionary of extracted keywords by category
            max_results: Maximum number of results to return
            
        Returns:
            List of matched ICD-10 codes with scores
        """
        if not keywords:
            return []
        
        max_results = max_results or MAX_ICD_SUGGESTIONS
        
        # Get all ICD codes from dataset
        all_icd_codes = self.dataset.get_all_icd_codes()
        
        # Calculate similarity scores for each ICD code
        icd_scores = []
        
        for icd_code in all_icd_codes:
            icd_info = self.dataset.get_icd_by_code(icd_code)
            if not icd_info:
                continue
            
            score = self._calculate_icd_similarity_score(keywords, icd_info)
            if score > 0:
                icd_scores.append({
                    'icd_code': icd_code,
                    'description': icd_info['description'],
                    'pmb_code': icd_info['pmb_code'],
                    'pmb_description': icd_info['pmb_description'],
                    'treatment_components': icd_info['treatment_components'],
                    'score': score,
                    'matching_keywords': self._get_matching_keywords(keywords, icd_info)
                })
        
        # Sort by score and return top results
        icd_scores.sort(key=lambda x: x['score'], reverse=True)
        return icd_scores[:max_results]
    
    def _calculate_icd_similarity_score(self, keywords: Dict[str, List[str]], icd_info: Dict) -> float:
        """
        Calculate similarity score between keywords and ICD-10 code
        
        Args:
            keywords: Extracted keywords dictionary
            icd_info: ICD-10 information dictionary
            
        Returns:
            Similarity score (0.0 to 1.0)
        """
        total_score = 0.0
        total_weight = 0.0
        
        # Combine all keywords with their category weights
        all_keywords = []
        for category, kw_list in keywords.items():
            weight = self.term_weights.get(category, 0.5)
            for keyword in kw_list:
                all_keywords.append((keyword, weight))
        
        if not all_keywords:
            return 0.0
        
        # Search in ICD description
        icd_desc_lower = icd_info['description'].lower()
        icd_score = self._calculate_text_similarity(all_keywords, icd_desc_lower)
        total_score += icd_score * 0.4  # 40% weight for ICD description
        total_weight += 0.4
        
        # Search in PMB description
        pmb_desc_lower = icd_info['pmb_description'].lower()
        pmb_score = self._calculate_text_similarity(all_keywords, pmb_desc_lower)
        total_score += pmb_score * 0.3  # 30% weight for PMB description
        total_weight += 0.3
        
        # Search in treatment components
        treatment_text = ' '.join([comp['name'] for comp in icd_info['treatment_components']]).lower()
        treatment_score = self._calculate_text_similarity(all_keywords, treatment_text)
        total_score += treatment_score * 0.2  # 20% weight for treatment components
        total_weight += 0.2
        
        # Search in comments
        if icd_info.get('comments'):
            comments_lower = icd_info['comments'].lower()
            comments_score = self._calculate_text_similarity(all_keywords, comments_lower)
            total_score += comments_score * 0.1  # 10% weight for comments
            total_weight += 0.1
        
        # Normalize by total weight
        if total_weight > 0:
            return total_score / total_weight
        else:
            return 0.0
    
    def _calculate_text_similarity(self, keywords: List[Tuple[str, float]], text: str) -> float:
        """
        Calculate similarity between keywords and text
        
        Args:
            keywords: List of (keyword, weight) tuples
            text: Text to search in
            
        Returns:
            Similarity score
        """
        if not keywords or not text:
            return 0.0
        
        total_score = 0.0
        total_weight = 0.0
        
        for keyword, weight in keywords:
            # Direct match
            if keyword.lower() in text:
                total_score += weight
                total_weight += weight
                continue
            
            # Synonym match
            synonyms = self.synonyms.get(keyword.lower(), [])
            for synonym in synonyms:
                if synonym.lower() in text:
                    total_score += weight * 0.8  # Slightly lower score for synonyms
                    total_weight += weight
                    break
            
            # Partial match using sequence similarity
            words_in_text = text.split()
            max_similarity = 0.0
            
            for word in words_in_text:
                similarity = SequenceMatcher(None, keyword.lower(), word.lower()).ratio()
                if similarity > KEYWORD_SIMILARITY_THRESHOLD:
                    max_similarity = max(max_similarity, similarity)
            
            if max_similarity > 0:
                total_score += weight * max_similarity * 0.6  # Lower score for partial matches
                total_weight += weight
        
        if total_weight > 0:
            return total_score / total_weight
        else:
            return 0.0
    
    def _get_matching_keywords(self, keywords: Dict[str, List[str]], icd_info: Dict) -> Dict[str, List[str]]:
        """
        Get the specific keywords that matched for an ICD code
        
        Args:
            keywords: Extracted keywords dictionary
            icd_info: ICD-10 information dictionary
            
        Returns:
            Dictionary of matching keywords by category
        """
        matching_keywords = defaultdict(list)
        
        # Combine all text to search in
        search_text = ' '.join([
            icd_info['description'],
            icd_info['pmb_description'],
            ' '.join([comp['name'] for comp in icd_info['treatment_components']]),
            icd_info.get('comments', '')
        ]).lower()
        
        for category, kw_list in keywords.items():
            for keyword in kw_list:
                # Direct match
                if keyword.lower() in search_text:
                    matching_keywords[category].append(keyword)
                    continue
                
                # Synonym match
                synonyms = self.synonyms.get(keyword.lower(), [])
                for synonym in synonyms:
                    if synonym.lower() in search_text:
                        matching_keywords[category].append(f"{keyword} (synonym: {synonym})")
                        break
        
        return dict(matching_keywords)
    
    def analyze_clinical_note(self, clinical_text: str) -> Dict:
        """
        Complete analysis of clinical note: extract keywords and match to ICD codes
        
        Args:
            clinical_text: Clinical note text
            
        Returns:
            Dictionary with analysis results
        """
        if not clinical_text:
            return {
                'keywords': {},
                'icd_suggestions': [],
                'summary': '',
                'confidence': 0.0,
                'processing_time': 0.0
            }
        
        import time
        start_time = time.time()
        
        # Extract keywords using ClinicalBERT
        keyword_analysis = self.clinicalbert.analyze_clinical_note(clinical_text)
        keywords = keyword_analysis['keywords']
        
        # Match keywords to ICD codes
        icd_suggestions = self.match_keywords_to_icd(keywords)
        
        # Calculate overall confidence
        confidence = self._calculate_overall_confidence(keyword_analysis, icd_suggestions)
        
        # Generate summary
        summary = self._generate_analysis_summary(keywords, icd_suggestions)
        
        processing_time = time.time() - start_time
        
        return {
            'keywords': keywords,
            'icd_suggestions': icd_suggestions,
            'summary': summary,
            'confidence': confidence,
            'processing_time': processing_time,
            'text_length': len(clinical_text),
            'keyword_analysis': keyword_analysis
        }
    
    def _calculate_overall_confidence(self, keyword_analysis: Dict, icd_suggestions: List[Dict]) -> float:
        """
        Calculate overall confidence score for the analysis
        
        Args:
            keyword_analysis: ClinicalBERT keyword analysis results
            icd_suggestions: ICD code suggestions
            
        Returns:
            Overall confidence score (0.0 to 1.0)
        """
        # Base confidence from keyword extraction
        keyword_confidence = keyword_analysis.get('confidence', 0.0)
        
        # Confidence from ICD matching
        icd_confidence = 0.0
        if icd_suggestions:
            # Use the score of the top suggestion
            top_score = icd_suggestions[0]['score']
            icd_confidence = min(top_score, 1.0)
        
        # Weighted combination
        overall_confidence = (keyword_confidence * 0.4) + (icd_confidence * 0.6)
        
        return min(overall_confidence, 1.0)
    
    def _generate_analysis_summary(self, keywords: Dict[str, List[str]], icd_suggestions: List[Dict]) -> str:
        """
        Generate a summary of the analysis results
        
        Args:
            keywords: Extracted keywords
            icd_suggestions: ICD code suggestions
            
        Returns:
            Summary text
        """
        summary_parts = []
        
        # Add keyword summary
        total_keywords = sum(len(kw_list) for kw_list in keywords.values())
        if total_keywords > 0:
            summary_parts.append(f"Extracted {total_keywords} medical terms")
        
        # Add top ICD suggestion
        if icd_suggestions:
            top_icd = icd_suggestions[0]
            summary_parts.append(f"Top suggestion: {top_icd['icd_code']} - {top_icd['description']}")
            summary_parts.append(f"PMB Code: {top_icd['pmb_code']} - {top_icd['pmb_description']}")
        
        # Add confidence level
        if icd_suggestions:
            confidence_level = "High" if icd_suggestions[0]['score'] > 0.7 else "Medium" if icd_suggestions[0]['score'] > 0.4 else "Low"
            summary_parts.append(f"Confidence: {confidence_level}")
        
        return '; '.join(summary_parts) if summary_parts else "No significant medical terms or ICD codes identified"
    
    def get_keyword_suggestions(self, partial_keyword: str) -> List[str]:
        """
        Get keyword suggestions based on partial input
        
        Args:
            partial_keyword: Partial keyword input
            
        Returns:
            List of suggested keywords
        """
        if not partial_keyword or len(partial_keyword) < 2:
            return []
        
        suggestions = []
        partial_lower = partial_keyword.lower()
        
        # Search in synonyms
        for main_term, synonyms in self.synonyms.items():
            if partial_lower in main_term.lower():
                suggestions.append(main_term)
            
            for synonym in synonyms:
                if partial_lower in synonym.lower():
                    suggestions.append(synonym)
        
        # Remove duplicates and sort
        suggestions = list(set(suggestions))
        suggestions.sort()
        
        return suggestions[:10]  # Return top 10 suggestions
    
    def validate_icd_code(self, icd_code: str) -> bool:
        """
        Validate if an ICD-10 code exists in the dataset
        
        Args:
            icd_code: ICD-10 code to validate
            
        Returns:
            True if code exists in dataset
        """
        return self.dataset.get_icd_by_code(icd_code) is not None
    
    def get_icd_details(self, icd_code: str) -> Optional[Dict]:
        """
        Get detailed information for an ICD-10 code
        
        Args:
            icd_code: ICD-10 code
            
        Returns:
            ICD-10 details dictionary or None
        """
        return self.dataset.get_icd_by_code(icd_code)


# Global matcher instance
keyword_matcher = KeywordMatcher()
