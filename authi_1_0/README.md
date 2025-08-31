# Authi 1.0 - Diagnostic Coding Assistant

**SaluLink 2025 MVP Model 5 Mark 1 – Diagnostic Coding Assistant for PMB-Driven Claims**

Authi 1.0 is a comprehensive AI-powered system that automates the transformation of free-text clinical notes into ICD-10 codes and PMB-aligned documentation for claims processing. It leverages ClinicalBERT for natural language processing and provides intelligent matching to PMB codes with compliance guidance.

## 🚀 Key Features

- **ClinicalBERT Integration**: Advanced NLP processing for medical text analysis
- **ICD-10 Code Matching**: Intelligent keyword matching with confidence scoring
- **PMB Compliance**: Automated PMB code mapping and treatment component guidance
- **Role-Based Workflows**: Specialist-led and assistant-supported processes
- **Documentation Management**: Upload and management of supporting evidence
- **PDF Generation**: Comprehensive claim-ready package generation
- **Modern Web Interface**: Intuitive user interface for all workflows

## 📋 Supported Categories

### Brain and Nervous System

- Acute paralysis (Guillain-Barré, Polio)
- Parkinson's disease and movement disorders
- Brain tumors and neoplasms
- Stroke and cerebrovascular conditions

### Respiratory System

- Asthma and COPD
- Pneumonia and respiratory infections
- Respiratory failure and ventilation
- Lung cancer and neoplasms

## 🏗️ System Architecture

```
Authi 1.0/
├── config.py                 # Configuration settings
├── dataset_parser.py         # PMB/ICD-10 dataset parser
├── clinicalbert_processor.py # ClinicalBERT integration
├── keyword_matcher.py        # Keyword matching system
├── pmb_mapper.py            # PMB code mapping
├── compliance_engine.py     # Compliance management
├── pdf_generator.py         # PDF report generation
├── app.py                   # Flask web application
├── main.py                  # Application entry point
├── templates/               # HTML templates
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── dashboard.html
│   ├── create_case.html
│   ├── case_detail.html
│   ├── 404.html
│   └── 500.html
├── data/                    # Dataset storage
├── models/                  # Model files
├── uploads/                 # File uploads
├── outputs/                 # Generated PDFs
└── requirements.txt         # Python dependencies
```

## 🛠️ Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Setup

1. **Clone or download the project**

   ```bash
   cd authi_1_0
   ```

2. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

3. **Prepare the dataset**
   - Ensure the PMB/ICD-10 dataset CSV file is in the parent directory
   - The system will automatically load the dataset on startup

4. **Run the application**

   ```bash
   python main.py --mode web
   ```

5. **Access the web interface**
   - Open your browser and navigate to `http://localhost:5000`

## 🎯 Usage

### Web Interface

1. **Login**: Select your role (Specialist/Assistant) and workflow type
2. **Create Case**: Enter clinical notes for analysis
3. **Review Analysis**: Review AI-generated ICD-10 suggestions
4. **Select Codes**: Choose appropriate ICD-10 codes
5. **Compliance**: Complete treatment components and documentation
6. **Approve**: Specialist approval for final claim package
7. **Generate PDF**: Download claim-ready package

### Command Line Interface

Run the CLI demo mode:

```bash
python main.py --mode cli
```

## 🔄 Workflows

### Workflow 1: Specialist-Led with Assistant Compliance

1. Specialist creates and analyzes cases
2. Assistant handles compliance requirements
3. Specialist approves final package

### Workflow 2: Assistant-Supported (Delegated Start)

1. Assistant starts case processing
2. Specialist reviews and confirms
3. Collaborative approval process

## 📊 System Components

### Dataset Parser

- Loads and structures PMB/ICD-10 mapping data
- Provides search and lookup functionality
- Handles treatment component parsing

### ClinicalBERT Processor

- Extracts medical keywords from clinical notes
- Categorizes terms (symptoms, conditions, procedures, medications)
- Provides confidence scoring

### Keyword Matcher

- Maps extracted keywords to ICD-10 codes
- Uses similarity algorithms and medical synonyms
- Returns ranked suggestions with scores

### PMB Mapper

- Links ICD-10 codes to PMB codes
- Manages treatment components
- Provides compliance requirements

### Compliance Engine

- Tracks case progress and compliance
- Manages role-based workflows
- Calculates compliance scores

### PDF Generator

- Creates comprehensive claim packages
- Includes all case information and documentation
- Generates summary reports

## 🔧 Configuration

Key configuration options in `config.py`:

- **Dataset Path**: Location of PMB/ICD-10 CSV file
- **ClinicalBERT Model**: Path to ClinicalBERT model files
- **File Upload Settings**: Allowed file types and size limits
- **Flask Configuration**: Web application settings
- **Logging Configuration**: System logging setup

## 📝 API Endpoints

### Case Management

- `POST /api/analyze_case` - Analyze clinical notes
- `POST /api/select_icd` - Select ICD-10 code
- `POST /api/select_treatments` - Select treatment components
- `POST /api/upload_document` - Upload supporting documents
- `POST /api/update_compliance` - Update compliance items

### Approval Workflow

- `POST /api/approve_case` - Approve case (specialist only)
- `POST /api/reject_case` - Reject case (specialist only)
- `GET /api/get_compliance_guidance` - Get compliance guidance

## 🧪 Testing

### System Initialization Test

The system automatically runs initialization tests on startup:

- Dataset loading verification
- ClinicalBERT processor initialization
- Keyword matcher functionality
- PMB mapper testing
- Compliance engine validation

### CLI Demo

Use the CLI demo mode to test individual components:

```bash
python main.py --mode cli
```

## 📈 Performance

- **Processing Time**: Typical clinical note analysis takes 1-3 seconds
- **Accuracy**: Keyword matching with 70%+ similarity threshold
- **Scalability**: Supports multiple concurrent users
- **Memory Usage**: Optimized for efficient resource utilization

## 🔒 Security

- **File Upload Validation**: Restricted file types and size limits
- **User Role Management**: Role-based access control
- **Session Management**: Secure user session handling
- **Input Validation**: Comprehensive input sanitization

## 🐛 Troubleshooting

### Common Issues

1. **Dataset Loading Failed**
   - Verify CSV file path in config.py
   - Check file format and encoding

2. **ClinicalBERT Model Not Found**
   - Ensure model files are in the correct directory
   - System will fallback to standard BERT if needed

3. **Web Interface Not Loading**
   - Check if port 5000 is available
   - Verify all dependencies are installed

4. **PDF Generation Failed**
   - Ensure output directory exists and is writable
   - Check reportlab installation

### Logs

System logs are available in `authi_1_0.log` for debugging.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is part of SaluLink 2025 MVP Model 5 Mark 1.

## 📞 Support

For technical support or questions:

- Check the troubleshooting section
- Review system logs
- Contact the development team

## 🔮 Future Enhancements

- Additional PMB categories support
- Advanced AI model integration
- Real-time collaboration features
- Mobile application
- API integrations with EMR systems
- Advanced analytics and reporting

---

**Authi 1.0** - Transforming clinical documentation into compliant claims with AI-powered precision.
