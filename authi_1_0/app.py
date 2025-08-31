"""
Authi 1.0 Flask Web Application
Main application entry point for the diagnostic coding assistant
"""

import os
import logging
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session
from flask_cors import CORS
from werkzeug.utils import secure_filename
import uuid
from datetime import datetime

from config import FLASK_CONFIG, ALLOWED_EXTENSIONS, MAX_FILE_SIZE, USER_ROLES, WORKFLOW_TYPES
from compliance_engine import compliance_engine, CaseStatus
from keyword_matcher import keyword_matcher
from pmb_mapper import pmb_mapper

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config.update(FLASK_CONFIG)
CORS(app)

# Global variables for session management
current_user_role = None
current_workflow_type = None


@app.route('/')
def index():
    """Main landing page"""
    return render_template('index.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login page"""
    if request.method == 'POST':
        user_role = request.form.get('user_role')
        workflow_type = request.form.get('workflow_type')
        
        if user_role in USER_ROLES.values() and workflow_type in WORKFLOW_TYPES.values():
            session['user_role'] = user_role
            session['workflow_type'] = workflow_type
            flash(f'Logged in as {user_role} using {workflow_type} workflow', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid user role or workflow type', 'error')
    
    return render_template('login.html', user_roles=USER_ROLES, workflow_types=WORKFLOW_TYPES)


@app.route('/dashboard')
def dashboard():
    """Main dashboard"""
    if 'user_role' not in session:
        return redirect(url_for('login'))
    
    user_role = session['user_role']
    workflow_type = session['workflow_type']
    
    # Get cases for the current user
    cases = compliance_engine.get_all_cases(user_role)
    
    return render_template('dashboard.html', 
                         user_role=user_role, 
                         workflow_type=workflow_type,
                         cases=cases)


@app.route('/create_case', methods=['GET', 'POST'])
def create_case():
    """Create a new case"""
    if 'user_role' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        clinical_text = request.form.get('clinical_text', '').strip()
        
        if not clinical_text:
            flash('Please enter clinical text', 'error')
            return render_template('create_case.html')
        
        # Generate unique case ID
        case_id = str(uuid.uuid4())
        
        # Create case
        case = compliance_engine.create_case(
            case_id=case_id,
            clinical_text=clinical_text,
            user_role=session['user_role'],
            workflow_type=session['workflow_type']
        )
        
        # Analyze the case
        analysis_results = compliance_engine.analyze_case(case_id)
        
        flash('Case created successfully', 'success')
        return redirect(url_for('case_detail', case_id=case_id))
    
    return render_template('create_case.html')


@app.route('/case/<case_id>')
def case_detail(case_id):
    """Case detail page"""
    if 'user_role' not in session:
        return redirect(url_for('login'))
    
    # Get case status
    case_status = compliance_engine.get_case_status(case_id)
    if 'error' in case_status:
        flash('Case not found', 'error')
        return redirect(url_for('dashboard'))
    
    # Get case details from active cases
    if case_id in compliance_engine.active_cases:
        case = compliance_engine.active_cases[case_id]
    else:
        flash('Case not found', 'error')
        return redirect(url_for('dashboard'))
    
    return render_template('case_detail.html', 
                         case=case, 
                         case_status=case_status,
                         user_role=session['user_role'])


@app.route('/api/analyze_case', methods=['POST'])
def api_analyze_case():
    """API endpoint to analyze a case"""
    if 'user_role' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    data = request.get_json()
    case_id = data.get('case_id')
    
    if not case_id:
        return jsonify({'error': 'Case ID required'}), 400
    
    try:
        results = compliance_engine.analyze_case(case_id)
        return jsonify(results)
    except Exception as e:
        logger.error(f"Error analyzing case {case_id}: {str(e)}")
        return jsonify({'error': 'Analysis failed'}), 500


@app.route('/api/select_icd', methods=['POST'])
def api_select_icd():
    """API endpoint to select an ICD code"""
    if 'user_role' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    data = request.get_json()
    case_id = data.get('case_id')
    icd_code = data.get('icd_code')
    
    if not case_id or not icd_code:
        return jsonify({'error': 'Case ID and ICD code required'}), 400
    
    try:
        results = compliance_engine.select_icd_code(case_id, icd_code, session['user_role'])
        return jsonify(results)
    except Exception as e:
        logger.error(f"Error selecting ICD code for case {case_id}: {str(e)}")
        return jsonify({'error': 'ICD selection failed'}), 500


@app.route('/api/select_treatments', methods=['POST'])
def api_select_treatments():
    """API endpoint to select treatments"""
    if 'user_role' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    data = request.get_json()
    case_id = data.get('case_id')
    selected_treatments = data.get('selected_treatments', [])
    
    if not case_id:
        return jsonify({'error': 'Case ID required'}), 400
    
    try:
        results = compliance_engine.select_treatments(case_id, selected_treatments, session['user_role'])
        return jsonify(results)
    except Exception as e:
        logger.error(f"Error selecting treatments for case {case_id}: {str(e)}")
        return jsonify({'error': 'Treatment selection failed'}), 500


@app.route('/api/upload_document', methods=['POST'])
def api_upload_document():
    """API endpoint to upload documents"""
    if 'user_role' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        case_id = request.form.get('case_id')
        document_type = request.form.get('document_type', 'general')
        
        if not case_id:
            return jsonify({'error': 'Case ID required'}), 400
        
        # Save file
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        
        try:
            results = compliance_engine.upload_document(
                case_id=case_id,
                document_name=filename,
                document_type=document_type,
                file_path=file_path,
                user_role=session['user_role']
            )
            return jsonify(results)
        except Exception as e:
            logger.error(f"Error uploading document for case {case_id}: {str(e)}")
            return jsonify({'error': 'Document upload failed'}), 500
    else:
        return jsonify({'error': 'Invalid file type'}), 400


@app.route('/api/update_compliance', methods=['POST'])
def api_update_compliance():
    """API endpoint to update compliance items"""
    if 'user_role' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    data = request.get_json()
    case_id = data.get('case_id')
    item_name = data.get('item_name')
    status = data.get('status')
    details = data.get('details', '')
    notes = data.get('notes', '')
    
    if not all([case_id, item_name, status]):
        return jsonify({'error': 'Case ID, item name, and status required'}), 400
    
    try:
        results = compliance_engine.update_compliance_item(
            case_id=case_id,
            item_name=item_name,
            status=status,
            details=details,
            notes=notes,
            user_role=session['user_role']
        )
        return jsonify(results)
    except Exception as e:
        logger.error(f"Error updating compliance for case {case_id}: {str(e)}")
        return jsonify({'error': 'Compliance update failed'}), 500


@app.route('/api/approve_case', methods=['POST'])
def api_approve_case():
    """API endpoint to approve a case (specialist only)"""
    if 'user_role' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    if session['user_role'] != USER_ROLES['SPECIALIST']:
        return jsonify({'error': 'Only specialists can approve cases'}), 403
    
    data = request.get_json()
    case_id = data.get('case_id')
    approval_notes = data.get('approval_notes', '')
    
    if not case_id:
        return jsonify({'error': 'Case ID required'}), 400
    
    try:
        results = compliance_engine.approve_case(case_id, session['user_role'], approval_notes)
        return jsonify(results)
    except Exception as e:
        logger.error(f"Error approving case {case_id}: {str(e)}")
        return jsonify({'error': 'Case approval failed'}), 500


@app.route('/api/reject_case', methods=['POST'])
def api_reject_case():
    """API endpoint to reject a case (specialist only)"""
    if 'user_role' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    if session['user_role'] != USER_ROLES['SPECIALIST']:
        return jsonify({'error': 'Only specialists can reject cases'}), 403
    
    data = request.get_json()
    case_id = data.get('case_id')
    rejection_reason = data.get('rejection_reason', '')
    
    if not case_id:
        return jsonify({'error': 'Case ID required'}), 400
    
    try:
        results = compliance_engine.reject_case(case_id, session['user_role'], rejection_reason)
        return jsonify(results)
    except Exception as e:
        logger.error(f"Error rejecting case {case_id}: {str(e)}")
        return jsonify({'error': 'Case rejection failed'}), 500


@app.route('/api/get_compliance_guidance', methods=['GET'])
def api_get_compliance_guidance():
    """API endpoint to get compliance guidance"""
    if 'user_role' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    case_id = request.args.get('case_id')
    if not case_id:
        return jsonify({'error': 'Case ID required'}), 400
    
    try:
        results = compliance_engine.get_compliance_guidance(case_id)
        return jsonify(results)
    except Exception as e:
        logger.error(f"Error getting compliance guidance for case {case_id}: {str(e)}")
        return jsonify({'error': 'Failed to get compliance guidance'}), 500


@app.route('/logout')
def logout():
    """Logout user"""
    session.clear()
    flash('Logged out successfully', 'info')
    return redirect(url_for('index'))


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.errorhandler(404)
def not_found_error(error):
    """Handle 404 errors"""
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    logger.error(f"Internal error: {str(error)}")
    return render_template('500.html'), 500


if __name__ == '__main__':
    # Initialize dataset
    try:
        from dataset_parser import dataset_parser
        dataset_parser.load_dataset()
        logger.info("Dataset loaded successfully")
    except Exception as e:
        logger.error(f"Failed to load dataset: {str(e)}")
    
    # Run the application
    app.run(debug=True, host='0.0.0.0', port=5000)
