"""
PDF Generator for Claim-Ready Packages
Generates comprehensive PDF reports for PMB compliance and claims submission
"""

import os
import logging
from typing import Dict, List, Optional
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
from reportlab.platypus.frames import Frame
from reportlab.platypus.doctemplate import PageTemplate, BaseDocTemplate
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY

from config import OUTPUTS_DIR, UPLOADS_DIR

logger = logging.getLogger(__name__)


class ClaimPDFGenerator:
    """
    Generates comprehensive PDF reports for claim packages
    """
    
    def __init__(self):
        """Initialize the PDF generator"""
        self.output_dir = OUTPUTS_DIR
        self.upload_dir = UPLOADS_DIR
        
        # Ensure output directory exists
        self.output_dir.mkdir(exist_ok=True)
        
        # Define styles
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Setup custom paragraph styles"""
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Title'],
            fontSize=18,
            spaceAfter=30,
            alignment=TA_CENTER,
            textColor=colors.darkblue
        ))
        
        # Heading styles
        self.styles.add(ParagraphStyle(
            name='CustomHeading1',
            parent=self.styles['Heading1'],
            fontSize=14,
            spaceAfter=12,
            textColor=colors.darkblue,
            borderWidth=1,
            borderColor=colors.darkblue,
            borderPadding=5
        ))
        
        self.styles.add(ParagraphStyle(
            name='CustomHeading2',
            parent=self.styles['Heading2'],
            fontSize=12,
            spaceAfter=8,
            textColor=colors.darkblue
        ))
        
        # Body text style
        self.styles.add(ParagraphStyle(
            name='CustomBody',
            parent=self.styles['Normal'],
            fontSize=10,
            spaceAfter=6,
            alignment=TA_JUSTIFY
        ))
        
        # Code style
        self.styles.add(ParagraphStyle(
            name='Code',
            parent=self.styles['Normal'],
            fontSize=9,
            fontName='Courier',
            backColor=colors.lightgrey,
            borderWidth=1,
            borderColor=colors.grey,
            borderPadding=3
        ))
        
        # Table header style
        self.styles.add(ParagraphStyle(
            name='TableHeader',
            parent=self.styles['Normal'],
            fontSize=10,
            fontName='Helvetica-Bold',
            textColor=colors.white,
            alignment=TA_CENTER
        ))
    
    def generate_claim_package(self, case_data: Dict) -> str:
        """
        Generate a complete claim package PDF
        
        Args:
            case_data: Complete case data dictionary
            
        Returns:
            Path to generated PDF file
        """
        try:
            # Generate filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"claim_package_{case_data['case_id'][:8]}_{timestamp}.pdf"
            filepath = self.output_dir / filename
            
            # Create PDF document
            doc = SimpleDocTemplate(
                str(filepath),
                pagesize=A4,
                rightMargin=72,
                leftMargin=72,
                topMargin=72,
                bottomMargin=18
            )
            
            # Build content
            story = []
            
            # Add title page
            story.extend(self._create_title_page(case_data))
            story.append(PageBreak())
            
            # Add case summary
            story.extend(self._create_case_summary(case_data))
            story.append(PageBreak())
            
            # Add clinical notes
            story.extend(self._create_clinical_notes_section(case_data))
            story.append(PageBreak())
            
            # Add ICD-10 and PMB mapping
            story.extend(self._create_coding_section(case_data))
            story.append(PageBreak())
            
            # Add treatment components
            story.extend(self._create_treatment_section(case_data))
            story.append(PageBreak())
            
            # Add compliance checklist
            story.extend(self._create_compliance_section(case_data))
            story.append(PageBreak())
            
            # Add documentation section
            story.extend(self._create_documentation_section(case_data))
            
            # Build PDF
            doc.build(story)
            
            logger.info(f"Generated claim package PDF: {filepath}")
            return str(filepath)
            
        except Exception as e:
            logger.error(f"Error generating claim package PDF: {str(e)}")
            raise
    
    def _create_title_page(self, case_data: Dict) -> List:
        """Create title page content"""
        story = []
        
        # Main title
        story.append(Paragraph("Authi 1.0", self.styles['CustomTitle']))
        story.append(Paragraph("Diagnostic Coding Assistant", self.styles['CustomTitle']))
        story.append(Spacer(1, 20))
        
        # Subtitle
        story.append(Paragraph("Claim Package Report", self.styles['CustomHeading1']))
        story.append(Spacer(1, 30))
        
        # Case information table
        case_info = [
            ['Case ID:', case_data['case_id']],
            ['Status:', case_data['status'].title()],
            ['Created:', case_data['created_at'][:10]],
            ['Updated:', case_data['updated_at'][:10]],
            ['User Role:', case_data['user_role']],
            ['Workflow:', case_data['workflow_type']]
        ]
        
        if case_data.get('compliance_score') is not None:
            case_info.append(['Compliance Score:', f"{case_data['compliance_score']:.1%}"])
        
        table = Table(case_info, colWidths=[2*inch, 4*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightblue),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('BACKGROUND', (1, 0), (1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(table)
        story.append(Spacer(1, 30))
        
        # Footer
        story.append(Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", 
                              self.styles['CustomBody']))
        story.append(Paragraph("SaluLink 2025 MVP Model 5 Mark 1", self.styles['CustomBody']))
        
        return story
    
    def _create_case_summary(self, case_data: Dict) -> List:
        """Create case summary section"""
        story = []
        
        story.append(Paragraph("Case Summary", self.styles['CustomHeading1']))
        story.append(Spacer(1, 12))
        
        # Summary table
        summary_data = [
            ['Field', 'Value']
        ]
        
        if case_data.get('selected_icd'):
            summary_data.append(['Selected ICD-10 Code', case_data['selected_icd']])
        
        if case_data.get('pmb_mapping'):
            pmb = case_data['pmb_mapping']
            summary_data.append(['PMB Code', pmb['pmb_code']])
            summary_data.append(['PMB Description', pmb['pmb_description']])
            summary_data.append(['Category', pmb['category']])
        
        if case_data.get('selected_treatments'):
            summary_data.append(['Selected Treatments', ', '.join(case_data['selected_treatments'])])
        
        if case_data.get('uploaded_documents'):
            summary_data.append(['Uploaded Documents', str(len(case_data['uploaded_documents']))])
        
        table = Table(summary_data, colWidths=[2*inch, 4*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(table)
        
        return story
    
    def _create_clinical_notes_section(self, case_data: Dict) -> List:
        """Create clinical notes section"""
        story = []
        
        story.append(Paragraph("Clinical Notes", self.styles['CustomHeading1']))
        story.append(Spacer(1, 12))
        
        # Clinical text
        clinical_text = case_data.get('clinical_text', 'No clinical notes available')
        story.append(Paragraph("Original Clinical Notes:", self.styles['CustomHeading2']))
        story.append(Paragraph(clinical_text, self.styles['Code']))
        
        # Analysis results if available
        if case_data.get('keyword_analysis'):
            analysis = case_data['keyword_analysis']
            story.append(Spacer(1, 12))
            story.append(Paragraph("AI Analysis Results:", self.styles['CustomHeading2']))
            
            if analysis.get('keywords'):
                keywords = analysis['keywords']
                for category, terms in keywords.items():
                    if terms:
                        story.append(Paragraph(f"{category.title()}: {', '.join(terms)}", 
                                              self.styles['CustomBody']))
            
            if analysis.get('summary'):
                story.append(Paragraph(f"Summary: {analysis['summary']}", self.styles['CustomBody']))
            
            if analysis.get('confidence'):
                story.append(Paragraph(f"Confidence Score: {analysis['confidence']:.1%}", 
                                      self.styles['CustomBody']))
        
        return story
    
    def _create_coding_section(self, case_data: Dict) -> List:
        """Create ICD-10 and PMB coding section"""
        story = []
        
        story.append(Paragraph("Diagnostic Coding", self.styles['CustomHeading1']))
        story.append(Spacer(1, 12))
        
        # ICD-10 suggestions
        if case_data.get('icd_suggestions'):
            story.append(Paragraph("ICD-10 Code Suggestions:", self.styles['CustomHeading2']))
            
            icd_data = [['ICD-10 Code', 'Description', 'PMB Code', 'Score']]
            for suggestion in case_data['icd_suggestions'][:5]:  # Top 5 suggestions
                icd_data.append([
                    suggestion['icd_code'],
                    suggestion['description'][:50] + '...' if len(suggestion['description']) > 50 else suggestion['description'],
                    suggestion['pmb_code'],
                    f"{suggestion['score']:.1%}"
                ])
            
            table = Table(icd_data, colWidths=[1*inch, 3*inch, 1*inch, 0.8*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(table)
            story.append(Spacer(1, 12))
        
        # Selected ICD and PMB mapping
        if case_data.get('pmb_mapping'):
            pmb = case_data['pmb_mapping']
            story.append(Paragraph("Selected Coding:", self.styles['CustomHeading2']))
            
            coding_data = [
                ['Code Type', 'Code', 'Description'],
                ['ICD-10', pmb['icd_code'], pmb['icd_description']],
                ['PMB', pmb['pmb_code'], pmb['pmb_description']]
            ]
            
            table = Table(coding_data, colWidths=[1*inch, 1*inch, 4*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.darkgreen),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.lightgreen),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(table)
        
        return story
    
    def _create_treatment_section(self, case_data: Dict) -> List:
        """Create treatment components section"""
        story = []
        
        story.append(Paragraph("Treatment Components", self.styles['CustomHeading1']))
        story.append(Spacer(1, 12))
        
        if case_data.get('treatment_components'):
            story.append(Paragraph("Required Treatment Components:", self.styles['CustomHeading2']))
            
            for component in case_data['treatment_components']:
                story.append(Paragraph(f"• {component['name']}", self.styles['CustomBody']))
                story.append(Paragraph(f"  Description: {component['description']}", self.styles['CustomBody']))
                
                if component['required']:
                    story.append(Paragraph("  Status: Required", self.styles['CustomBody']))
                
                if component.get('requirements'):
                    story.append(Paragraph("  Requirements:", self.styles['CustomBody']))
                    for req in component['requirements']:
                        story.append(Paragraph(f"    - {req}", self.styles['CustomBody']))
                
                story.append(Spacer(1, 6))
        
        if case_data.get('selected_treatments'):
            story.append(Paragraph("Selected Treatments:", self.styles['CustomHeading2']))
            for treatment in case_data['selected_treatments']:
                story.append(Paragraph(f"• {treatment}", self.styles['CustomBody']))
        
        return story
    
    def _create_compliance_section(self, case_data: Dict) -> List:
        """Create compliance checklist section"""
        story = []
        
        story.append(Paragraph("Compliance Checklist", self.styles['CustomHeading1']))
        story.append(Spacer(1, 12))
        
        if case_data.get('compliance_checklist'):
            compliance_data = [['Item', 'Type', 'Status', 'Details']]
            
            for item in case_data['compliance_checklist']:
                compliance_data.append([
                    item['item'],
                    item.get('type', 'N/A'),
                    item['status'].title(),
                    item.get('details', '')[:50] + '...' if item.get('details') and len(item.get('details', '')) > 50 else item.get('details', '')
                ])
            
            table = Table(compliance_data, colWidths=[2.5*inch, 1*inch, 1*inch, 1.5*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(table)
            
            # Compliance score
            if case_data.get('compliance_score') is not None:
                story.append(Spacer(1, 12))
                score = case_data['compliance_score']
                score_text = f"Overall Compliance Score: {score:.1%}"
                if score >= 0.8:
                    color = colors.green
                elif score >= 0.6:
                    color = colors.orange
                else:
                    color = colors.red
                
                story.append(Paragraph(score_text, ParagraphStyle(
                    'ComplianceScore',
                    parent=self.styles['CustomBody'],
                    fontSize=12,
                    textColor=color,
                    fontName='Helvetica-Bold'
                )))
        
        return story
    
    def _create_documentation_section(self, case_data: Dict) -> List:
        """Create documentation section"""
        story = []
        
        story.append(Paragraph("Supporting Documentation", self.styles['CustomHeading1']))
        story.append(Spacer(1, 12))
        
        if case_data.get('uploaded_documents'):
            story.append(Paragraph("Uploaded Documents:", self.styles['CustomHeading2']))
            
            doc_data = [['Document Name', 'Type', 'Uploaded By', 'Date']]
            for doc in case_data['uploaded_documents']:
                doc_data.append([
                    doc['name'],
                    doc['type'],
                    doc['uploaded_by'],
                    doc['uploaded_at'][:10]
                ])
            
            table = Table(doc_data, colWidths=[2.5*inch, 1*inch, 1*inch, 1.5*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(table)
        else:
            story.append(Paragraph("No documents uploaded for this case.", self.styles['CustomBody']))
        
        # Documentation requirements
        if case_data.get('documentation_requirements'):
            story.append(Spacer(1, 12))
            story.append(Paragraph("Required Documentation:", self.styles['CustomHeading2']))
            
            for req in case_data['documentation_requirements']:
                story.append(Paragraph(f"• {req['name']}", self.styles['CustomBody']))
        
        return story
    
    def generate_summary_report(self, cases: List[Dict]) -> str:
        """
        Generate a summary report for multiple cases
        
        Args:
            cases: List of case data dictionaries
            
        Returns:
            Path to generated PDF file
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"summary_report_{timestamp}.pdf"
            filepath = self.output_dir / filename
            
            doc = SimpleDocTemplate(str(filepath), pagesize=A4)
            story = []
            
            # Title
            story.append(Paragraph("Authi 1.0 - Summary Report", self.styles['CustomTitle']))
            story.append(Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", 
                                  self.styles['CustomBody']))
            story.append(Spacer(1, 20))
            
            # Summary statistics
            total_cases = len(cases)
            approved_cases = len([c for c in cases if c.get('status') == 'approved'])
            draft_cases = len([c for c in cases if c.get('status') == 'draft'])
            review_cases = len([c for c in cases if c.get('status') == 'under_review'])
            
            stats_data = [
                ['Metric', 'Count', 'Percentage'],
                ['Total Cases', str(total_cases), '100%'],
                ['Approved Cases', str(approved_cases), f"{approved_cases/total_cases*100:.1f}%" if total_cases > 0 else '0%'],
                ['Draft Cases', str(draft_cases), f"{draft_cases/total_cases*100:.1f}%" if total_cases > 0 else '0%'],
                ['Under Review', str(review_cases), f"{review_cases/total_cases*100:.1f}%" if total_cases > 0 else '0%']
            ]
            
            table = Table(stats_data, colWidths=[2*inch, 1*inch, 1*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(table)
            story.append(PageBreak())
            
            # Individual case summaries
            story.append(Paragraph("Case Details", self.styles['CustomHeading1']))
            story.append(Spacer(1, 12))
            
            for case in cases:
                story.append(Paragraph(f"Case ID: {case['case_id'][:8]}...", self.styles['CustomHeading2']))
                story.append(Paragraph(f"Status: {case.get('status', 'Unknown').title()}", self.styles['CustomBody']))
                story.append(Paragraph(f"ICD Code: {case.get('selected_icd', 'Not selected')}", self.styles['CustomBody']))
                story.append(Paragraph(f"Compliance: {case.get('compliance_score', 0):.1%}", self.styles['CustomBody']))
                story.append(Spacer(1, 6))
            
            doc.build(story)
            
            logger.info(f"Generated summary report PDF: {filepath}")
            return str(filepath)
            
        except Exception as e:
            logger.error(f"Error generating summary report PDF: {str(e)}")
            raise


# Global PDF generator instance
pdf_generator = ClaimPDFGenerator()
