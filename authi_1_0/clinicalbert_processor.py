"""
ClinicalBERT Integration for Keyword Extraction
Handles natural language processing of clinical notes using ClinicalBERT
"""

import torch
import torch.nn as nn
from transformers import BertTokenizer, BertForSequenceClassification  # pyright: ignore[reportMissingImports]
from typing import List, Dict, Tuple, Optional
import logging
import re
import numpy as np
from pathlib import Path
import sys

# Add the clinicalBERT directory to the path
sys.path.append(str(Path(__file__).parent.parent / "clinicalBERT-master copy 2"))

from config import CLINICALBERT_MODEL_PATH, MAX_SEQUENCE_LENGTH, CLINICALBERT_PRETRAINED_PATH
from modeling_readmission import BertForSequenceClassification as ClinicalBertForSequenceClassification  # pyright: ignore[reportMissingImports]

logger = logging.getLogger(__name__)


class ClinicalBERTProcessor:
    """
    ClinicalBERT processor for extracting keywords and medical terms from clinical notes
    """
    
    def __init__(self, model_path: str = None):
        """
        Initialize ClinicalBERT processor
        
        Args:
            model_path: Path to the ClinicalBERT model
        """
        self.model_path = model_path or CLINICALBERT_PRETRAINED_PATH
        self.tokenizer = None
        self.model = None
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        # Medical terminology patterns
        self.medical_patterns = {
            'symptoms': [
                r'\b(weakness|paralysis|numbness|tingling|pain|headache|dizziness|confusion)\b',
                r'\b(shortness of breath|dyspnea|wheezing|coughing|chest pain)\b',
                r'\b(fever|chills|fatigue|nausea|vomiting|diarrhea)\b',
                r'\b(seizure|convulsion|tremor|rigidity|bradykinesia)\b'
            ],
            'conditions': [
                r'\b(poliomyelitis|guillain.barre|parkinson|dystonia|tremor)\b',
                r'\b(asthma|copd|pneumonia|respiratory failure|lung cancer)\b',
                r'\b(brain tumor|meningioma|glioma|metastasis)\b',
                r'\b(stroke|cerebrovascular|hemorrhage|infarction)\b'
            ],
            'procedures': [
                r'\b(ventilation|intubation|tracheostomy|plasmapheresis)\b',
                r'\b(surgery|operation|resection|biopsy|radiation|chemotherapy)\b',
                r'\b(mri|ct scan|x.ray|ultrasound|endoscopy)\b',
                r'\b(blood test|laboratory|pathology|culture)\b'
            ],
            'medications': [
                r'\b(levodopa|dopamine|anticholinergic|antipsychotic)\b',
                r'\b(bronchodilator|steroid|antibiotic|antiviral)\b',
                r'\b(chemotherapy|radiation therapy|immunotherapy)\b'
            ]
        }
        
        # Initialize the model
        self._load_model()
    
    def _load_model(self):
        """Load the ClinicalBERT model and tokenizer"""
        try:
            logger.info("Loading ClinicalBERT model...")
            
            # Try to load from the clinicalBERT directory first
            if Path(CLINICALBERT_MODEL_PATH).exists():
                # Use the original ClinicalBERT implementation
                from modeling_readmission import BertConfig  # pyright: ignore[reportMissingImports]
                
                config_path = Path(CLINICALBERT_MODEL_PATH) / "bert_config.json"
                if config_path.exists():
                    config = BertConfig.from_json_file(str(config_path))
                    self.model = ClinicalBertForSequenceClassification(config, num_labels=2)
                    
                    # Load pretrained weights if available
                    model_path = Path(CLINICALBERT_MODEL_PATH) / "pytorch_model.bin"
                    if model_path.exists():
                        self.model.load_state_dict(torch.load(str(model_path), map_location=self.device))
                        logger.info("Loaded ClinicalBERT pretrained weights")
                    
                    self.model.to(self.device)
                    self.model.eval()
                    
                    # Load tokenizer
                    vocab_path = Path(CLINICALBERT_MODEL_PATH) / "vocab.txt"
                    if vocab_path.exists():
                        from pytorch_pretrained_bert import BertTokenizer
                        self.tokenizer = BertTokenizer.from_pretrained(str(vocab_path))
                    else:
                        # Fallback to standard BERT tokenizer
                        self.tokenizer = BertTokenizer.from_pretrained('bert-base-uncased')
                    
                    logger.info("ClinicalBERT model loaded successfully")
                    return
            
            # Fallback to standard BERT if ClinicalBERT not available
            logger.warning("ClinicalBERT not found, using standard BERT as fallback")
            self.tokenizer = BertTokenizer.from_pretrained('bert-base-uncased')
            self.model = BertForSequenceClassification.from_pretrained(
                'bert-base-uncased',
                num_labels=2
            )
            self.model.to(self.device)
            self.model.eval()
            
        except Exception as e:
            logger.error(f"Error loading ClinicalBERT model: {str(e)}")
            # Use standard BERT as fallback
            self.tokenizer = BertTokenizer.from_pretrained('bert-base-uncased')
            self.model = BertForSequenceClassification.from_pretrained(
                'bert-base-uncased',
                num_labels=2
            )
            self.model.to(self.device)
            self.model.eval()
    
    def preprocess_text(self, text: str) -> str:
        """
        Preprocess clinical text for analysis
        
        Args:
            text: Raw clinical text
            
        Returns:
            Preprocessed text
        """
        if not text:
            return ""
        
        # Convert to lowercase
        text = text.lower()
        
        # Remove de-identified brackets
        text = re.sub(r'\[.*?\]', '', text)
        
        # Remove numbers and bullet points
        text = re.sub(r'\d+\.', '', text)
        
        # Clean up common medical abbreviations
        text = re.sub(r'\bdr\.', 'doctor', text)
        text = re.sub(r'\bm\.d\.', 'md', text)
        text = re.sub(r'\badmission date:', '', text)
        text = re.sub(r'\bdischarge date:', '', text)
        
        # Remove extra whitespace and newlines
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        return text
    
    def extract_keywords(self, clinical_text: str) -> Dict[str, List[str]]:
        """
        Extract medical keywords from clinical text
        
        Args:
            clinical_text: Clinical note text
            
        Returns:
            Dictionary of extracted keywords by category
        """
        if not clinical_text:
            return {}
        
        # Preprocess text
        processed_text = self.preprocess_text(clinical_text)
        
        extracted_keywords = {
            'symptoms': [],
            'conditions': [],
            'procedures': [],
            'medications': [],
            'general_terms': []
        }
        
        # Extract keywords using regex patterns
        for category, patterns in self.medical_patterns.items():
            for pattern in patterns:
                matches = re.findall(pattern, processed_text, re.IGNORECASE)
                extracted_keywords[category].extend(matches)
        
        # Remove duplicates while preserving order
        for category in extracted_keywords:
            seen = set()
            unique_keywords = []
            for keyword in extracted_keywords[category]:
                if keyword.lower() not in seen:
                    seen.add(keyword.lower())
                    unique_keywords.append(keyword)
            extracted_keywords[category] = unique_keywords
        
        # Extract general medical terms using tokenization
        general_terms = self._extract_general_medical_terms(processed_text)
        extracted_keywords['general_terms'] = general_terms
        
        return extracted_keywords
    
    def _extract_general_medical_terms(self, text: str) -> List[str]:
        """
        Extract general medical terms using tokenization and attention
        
        Args:
            text: Preprocessed clinical text
            
        Returns:
            List of important medical terms
        """
        if not self.tokenizer or not self.model:
            return []
        
        try:
            # Tokenize text
            tokens = self.tokenizer.tokenize(text)
            
            # Limit to max sequence length
            if len(tokens) > MAX_SEQUENCE_LENGTH - 2:
                tokens = tokens[:MAX_SEQUENCE_LENGTH - 2]
            
            # Add special tokens
            tokens = ['[CLS]'] + tokens + ['[SEP]']
            
            # Convert to IDs
            input_ids = self.tokenizer.convert_tokens_to_ids(tokens)
            segment_ids = [0] * len(input_ids)
            
            # Create tensors
            input_tensor = torch.tensor([input_ids]).to(self.device)
            segment_tensor = torch.tensor([segment_ids]).to(self.device)
            
            # Get model output
            with torch.no_grad():
                outputs = self.model(input_tensor, segment_tensor)
                logits = outputs[0]
                
                # Get attention weights if available
                if hasattr(self.model, 'bert') and hasattr(self.model.bert, 'encoder'):
                    # This would require modifying the model to return attention weights
                    # For now, we'll use a simpler approach
                    pass
            
            # Extract important terms based on medical vocabulary
            medical_terms = []
            for token in tokens[1:-1]:  # Skip CLS and SEP tokens
                if self._is_medical_term(token):
                    medical_terms.append(token)
            
            return medical_terms[:20]  # Limit to top 20 terms
            
        except Exception as e:
            logger.error(f"Error extracting general medical terms: {str(e)}")
            return []
    
    def _is_medical_term(self, token: str) -> bool:
        """
        Determine if a token is likely a medical term
        
        Args:
            token: Token to evaluate
            
        Returns:
            True if token appears to be a medical term
        """
        # Remove subword prefixes
        clean_token = token.replace('##', '')
        
        # Skip very short tokens
        if len(clean_token) < 3:
            return False
        
        # Skip common words
        common_words = {
            'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with',
            'by', 'from', 'up', 'about', 'into', 'through', 'during', 'before',
            'after', 'above', 'below', 'between', 'among', 'is', 'are', 'was',
            'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does',
            'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must',
            'can', 'this', 'that', 'these', 'those', 'a', 'an', 'patient'
        }
        
        if clean_token.lower() in common_words:
            return False
        
        # Check for medical suffixes/prefixes
        medical_indicators = [
            'itis', 'osis', 'emia', 'uria', 'pnea', 'algia', 'pathy', 'plasia',
            'trophy', 'phagia', 'phobia', 'philia', 'ectomy', 'otomy', 'ostomy',
            'scopy', 'graphy', 'therapy', 'treatment', 'syndrome', 'disease',
            'disorder', 'condition', 'abnormal', 'acute', 'chronic', 'severe',
            'mild', 'moderate', 'progressive', 'recurrent', 'bilateral', 'unilateral'
        ]
        
        for indicator in medical_indicators:
            if indicator in clean_token.lower():
                return True
        
        # Check for medical prefixes
        medical_prefixes = [
            'neuro', 'cardio', 'pulmo', 'gastro', 'hepat', 'nephro', 'derm',
            'osteo', 'arthro', 'myo', 'hemo', 'lympho', 'endo', 'exo', 'hyper',
            'hypo', 'dys', 'eu', 'anti', 'pro', 'pre', 'post', 'peri', 'intra',
            'inter', 'sub', 'super', 'trans', 'para', 'meta', 'neo', 'pseudo'
        ]
        
        for prefix in medical_prefixes:
            if clean_token.lower().startswith(prefix):
                return True
        
        return False
    
    def get_attention_weights(self, text: str) -> Optional[Dict]:
        """
        Get attention weights for text analysis (if available)
        
        Args:
            text: Clinical text to analyze
            
        Returns:
            Dictionary with attention weights and tokens
        """
        if not self.tokenizer or not self.model:
            return None
        
        try:
            # This would require modifying the ClinicalBERT model to return attention weights
            # For now, return None as this is an advanced feature
            logger.info("Attention weight extraction not implemented in this version")
            return None
            
        except Exception as e:
            logger.error(f"Error getting attention weights: {str(e)}")
            return None
    
    def analyze_clinical_note(self, clinical_text: str) -> Dict:
        """
        Comprehensive analysis of clinical note
        
        Args:
            clinical_text: Clinical note text
            
        Returns:
            Dictionary with analysis results
        """
        if not clinical_text:
            return {
                'keywords': {},
                'summary': '',
                'confidence': 0.0,
                'processing_time': 0.0
            }
        
        import time
        start_time = time.time()
        
        # Extract keywords
        keywords = self.extract_keywords(clinical_text)
        
        # Generate summary
        summary = self._generate_summary(keywords)
        
        # Calculate confidence score
        confidence = self._calculate_confidence(keywords)
        
        processing_time = time.time() - start_time
        
        return {
            'keywords': keywords,
            'summary': summary,
            'confidence': confidence,
            'processing_time': processing_time,
            'text_length': len(clinical_text),
            'preprocessed_text': self.preprocess_text(clinical_text)
        }
    
    def _generate_summary(self, keywords: Dict[str, List[str]]) -> str:
        """
        Generate a summary from extracted keywords
        
        Args:
            keywords: Extracted keywords dictionary
            
        Returns:
            Summary text
        """
        summary_parts = []
        
        # Add conditions
        if keywords.get('conditions'):
            conditions = ', '.join(keywords['conditions'][:3])  # Top 3 conditions
            summary_parts.append(f"Conditions: {conditions}")
        
        # Add symptoms
        if keywords.get('symptoms'):
            symptoms = ', '.join(keywords['symptoms'][:3])  # Top 3 symptoms
            summary_parts.append(f"Symptoms: {symptoms}")
        
        # Add procedures
        if keywords.get('procedures'):
            procedures = ', '.join(keywords['procedures'][:2])  # Top 2 procedures
            summary_parts.append(f"Procedures: {procedures}")
        
        return '; '.join(summary_parts) if summary_parts else "No specific medical terms identified"
    
    def _calculate_confidence(self, keywords: Dict[str, List[str]]) -> float:
        """
        Calculate confidence score for keyword extraction
        
        Args:
            keywords: Extracted keywords dictionary
            
        Returns:
            Confidence score (0.0 to 1.0)
        """
        total_keywords = sum(len(kw_list) for kw_list in keywords.values())
        
        if total_keywords == 0:
            return 0.0
        
        # Higher confidence for more specific medical terms
        confidence = 0.0
        
        # Conditions and procedures are more specific
        confidence += len(keywords.get('conditions', [])) * 0.3
        confidence += len(keywords.get('procedures', [])) * 0.3
        
        # Symptoms are moderately specific
        confidence += len(keywords.get('symptoms', [])) * 0.2
        
        # Medications are specific
        confidence += len(keywords.get('medications', [])) * 0.2
        
        # General terms are less specific
        confidence += len(keywords.get('general_terms', [])) * 0.1
        
        # Normalize to 0-1 range
        return min(confidence / 10.0, 1.0)  # Cap at 1.0


# Global processor instance
clinicalbert_processor = ClinicalBERTProcessor()
