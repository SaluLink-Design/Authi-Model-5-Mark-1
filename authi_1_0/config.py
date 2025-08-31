"""
Authi 1.0 Configuration Settings
SaluLink 2025 MVP Model 5 Mark 1 – Diagnostic Coding Assistant
"""

import os
from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
UPLOADS_DIR = BASE_DIR / "uploads"
OUTPUTS_DIR = BASE_DIR / "outputs"

# Create directories if they don't exist
for directory in [DATA_DIR, MODELS_DIR, UPLOADS_DIR, OUTPUTS_DIR]:
    directory.mkdir(exist_ok=True)

# Dataset configuration
DATASET_PATH = BASE_DIR.parent / "Brain and nervous system and respiratory system copy.csv"

# ClinicalBERT configuration
CLINICALBERT_MODEL_PATH = BASE_DIR.parent / "clinicalBERT-master copy 2"
CLINICALBERT_PRETRAINED_PATH = MODELS_DIR / "clinicalbert_pretrained"

# Model parameters
MAX_SEQUENCE_LENGTH = 512
BATCH_SIZE = 16
LEARNING_RATE = 2e-5
NUM_EPOCHS = 3

# Keyword matching parameters
KEYWORD_SIMILARITY_THRESHOLD = 0.7
MAX_ICD_SUGGESTIONS = 5

# PMB categories
PMB_CATEGORIES = {
    "BRAIN_AND_NERVOUS_SYSTEM": "Brain and Nervous System",
    "RESPIRATORY_SYSTEM": "Respiratory System"
}

# Workflow types
WORKFLOW_TYPES = {
    "SPECIALIST_LED": "Specialist-Led with Assistant Compliance",
    "ASSISTANT_SUPPORTED": "Assistant-Supported (Delegated Start)"
}

# User roles
USER_ROLES = {
    "SPECIALIST": "Specialist",
    "ASSISTANT": "Assistant"
}

# File upload settings
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'doc', 'docx', 'png', 'jpg', 'jpeg'}
MAX_FILE_SIZE = 16 * 1024 * 1024  # 16MB

# Flask configuration
FLASK_CONFIG = {
    'SECRET_KEY': os.environ.get('SECRET_KEY', 'authi-1-0-secret-key-2025'),
    'UPLOAD_FOLDER': str(UPLOADS_DIR),
    'MAX_CONTENT_LENGTH': MAX_FILE_SIZE
}

# Logging configuration
LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {
            'format': '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
        },
    },
    'handlers': {
        'default': {
            'level': 'INFO',
            'formatter': 'standard',
            'class': 'logging.StreamHandler',
        },
        'file': {
            'level': 'DEBUG',
            'formatter': 'standard',
            'class': 'logging.FileHandler',
            'filename': BASE_DIR / 'authi_1_0.log',
            'mode': 'a',
        },
    },
    'loggers': {
        '': {
            'handlers': ['default', 'file'],
            'level': 'DEBUG',
            'propagate': False
        }
    }
}
