"""
PDF report assembly and generation using reportlab.
"""

from pathlib import Path
from datetime import datetime
from typing import List, Optional, Tuple
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Image, Table, TableStyle
from reportlab.lib import colors
from PIL import Image as PILImage
import os

from src.logger import get_logger
from src.data_models import DDRReport, ExtractedImage

logger = get_logger(__name__)


class PDFBuilder:
    """Builds professional PDF reports from DDR data."""
    
    def __init__(self, output_dir: str = './output'):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.logger = logger
        self.page_width, self.page_height = A4
    
    def build_report(self, ddr_report: DDRReport) -> str:
        """
        Build and save a professional PDF report.
        
        Args:
            ddr_report: The DDRReport object to convert to PDF
        
        Returns:
            Path to generated PDF file
        """
        try:
            # Generate filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"DDR_{timestamp}.pdf"
            output_path = self.output_dir / filename
            
            self.logger.info(f"Building PDF report: {output_path}")
            
            # Create PDF document
            doc = SimpleDocTemplate(
                str(output_path),
                pagesize=A4,
                rightMargin=0.75*inch,
                leftMargin=0.75*inch,
                topMargin=0.75*inch,
                bottomMargin=0.75*inch
            )
            
            # Build story (content)
            story = []
            
            # Add title page content
            story.extend(self._build_title_section(ddr_report))
            story.append(PageBreak())
            
            # Add each section
            story.extend(self._build_section("Property Issue Summary", ddr_report.property_issue_summary))
            story.append(PageBreak())
            
            story.extend(self._build_section("Area-wise Observations", ddr_report.area_wise_observations))
            story.append(PageBreak())
            
            story.extend(self._build_section("Probable Root Cause", ddr_report.probable_root_cause))
            story.append(PageBreak())
            
            story.extend(self._build_section("Severity Assessment", ddr_report.severity_assessment))
            story.append(PageBreak())
            
            story.extend(self._build_section("Recommended Actions", ddr_report.recommended_actions))
            story.append(PageBreak())
            
            story.extend(self._build_section("Additional Notes", ddr_report.additional_notes))
            story.append(PageBreak())
            
            story.extend(self._build_section("Missing or Unclear Information", ddr_report.missing_information))
            
            # Add conflicts if any
            if ddr_report.conflicts_detected:
                story.append(PageBreak())
                story.extend(self._build_conflicts_section(ddr_report.conflicts_detected))
            
            # Build PDF
            doc.build(story, onFirstPage=self._add_header, onLaterPages=self._add_header)
            
            self.logger.info(f"PDF report generated successfully: {output_path}")
            return str(output_path)
        
        except Exception as e:
            self.logger.error(f"Error building PDF: {str(e)}")
            raise
    
    def _build_title_section(self, ddr_report: DDRReport) -> List:
        """Build title and cover page."""
        story = []
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=26,
            textColor=colors.HexColor('#1a3a52'),
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        
        subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Normal'],
            fontSize=14,
            textColor=colors.HexColor('#555555'),
            spaceAfter=20,
            alignment=TA_CENTER
        )
        
        # Title
        story.append(Spacer(1, 1*inch))
        story.append(Paragraph("Detailed Diagnostic Report", title_style))
        story.append(Spacer(1, 0.3*inch))
        
        # Property info
        if ddr_report.property_name:
            story.append(Paragraph(f"Property: {ddr_report.property_name}", subtitle_style))
        
        if ddr_report.inspection_date:
            story.append(Paragraph(f"Inspection Date: {ddr_report.inspection_date}", subtitle_style))
        
        # Report generation date
        gen_date = ddr_report.generated_at.strftime("%Y-%m-%d %H:%M:%S")
        story.append(Paragraph(f"Report Generated: {gen_date}", subtitle_style))
        
        story.append(Spacer(1, 0.5*inch))
        story.append(Paragraph(
            "This report contains detailed findings from comprehensive site inspection and thermal analysis.",
            ParagraphStyle('Description', parent=styles['Normal'], fontSize=11, alignment=TA_CENTER)
        ))
        
        return story
    
    def _build_section(self, title: str, section_obj) -> List:
        """Build a single report section."""
        story = []
        styles = getSampleStyleSheet()
        
        section_title_style = ParagraphStyle(
            'SectionTitle',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#2c5aa0'),
            spaceAfter=12,
            spaceBefore=6,
            fontName='Helvetica-Bold'
        )
        
        body_style = ParagraphStyle(
            'BodyText',
            parent=styles['Normal'],
            fontSize=11,
            alignment=TA_JUSTIFY,
            spaceAfter=12,
            leading=14
        )
        
        # Section title
        story.append(Paragraph(title, section_title_style))
        
        # Check if section is available
        if not section_obj.is_available:
            story.append(Paragraph("<i>Information Not Available</i>", body_style))
            return story
        
        # Main content
        if section_obj.content:
            # Clean and format content
            content = self._format_text(section_obj.content)
            story.append(Paragraph(content, body_style))
            story.append(Spacer(1, 0.1*inch))
        
        # Subsections
        if section_obj.subsections:
            for subsection_title, subsection_content in section_obj.subsections.items():
                subsection_style = ParagraphStyle(
                    'Subsection',
                    parent=styles['Heading3'],
                    fontSize=12,
                    textColor=colors.HexColor('#555555'),
                    spaceAfter=8,
                    spaceBefore=8,
                    fontName='Helvetica-Bold'
                )
                story.append(Paragraph(f"• {subsection_title}", subsection_style))
                
                content = self._format_text(subsection_content)
                story.append(Paragraph(content, body_style))
                story.append(Spacer(1, 0.05*inch))
        
        # Images
        if section_obj.images:
            story.append(Spacer(1, 0.15*inch))
            for img in section_obj.images:
                story.extend(self._build_image_with_caption(img))
        
        return story
    
    def _build_image_with_caption(self, image_obj: ExtractedImage) -> List:
        """Build image with caption."""
        story = []
        styles = getSampleStyleSheet()
        
        caption_style = ParagraphStyle(
            'ImageCaption',
            parent=styles['Normal'],
            fontSize=9,
            textColor=colors.HexColor('#666666'),
            alignment=TA_CENTER,
            spaceAfter=12,
            italic=True
        )
        
        try:
            # Check if image file exists
            if not Path(image_obj.file_path).exists():
                self.logger.warning(f"Image file not found: {image_obj.file_path}")
                story.append(Paragraph("<i>Image Not Available</i>", caption_style))
                return story
            
            # Get image dimensions
            pil_image = PILImage.open(image_obj.file_path)
            img_width, img_height = pil_image.size
            
            # Scale image to fit page (max 4 inches wide)
            max_width = 4.5 * inch
            scaling_factor = max_width / img_width if img_width > 0 else 1
            new_width = min(img_width * scaling_factor, max_width)
            new_height = img_height * scaling_factor
            
            # Create reportlab Image
            img = Image(image_obj.file_path, width=new_width, height=new_height)
            story.append(img)
            
            # Add caption
            caption = image_obj.caption or f"{image_obj.source_section} ({image_obj.image_type})"
            story.append(Paragraph(f"<b>Figure:</b> {caption}", caption_style))
            story.append(Spacer(1, 0.1*inch))
        
        except Exception as e:
            self.logger.warning(f"Error embedding image {image_obj.file_path}: {str(e)}")
            story.append(Paragraph("<i>Image Not Available</i>", caption_style))
        
        return story
    
    def _build_conflicts_section(self, conflicts: List[str]) -> List:
        """Build conflicts/discrepancies section."""
        story = []
        styles = getSampleStyleSheet()
        
        section_title_style = ParagraphStyle(
            'SectionTitle',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#c85a00'),
            spaceAfter=12,
            spaceBefore=6,
            fontName='Helvetica-Bold'
        )
        
        body_style = ParagraphStyle(
            'BodyText',
            parent=styles['Normal'],
            fontSize=11,
            alignment=TA_JUSTIFY,
            spaceAfter=10,
            leading=14
        )
        
        story.append(Paragraph("Detected Conflicts/Discrepancies", section_title_style))
        story.append(Spacer(1, 0.1*inch))
        
        for conflict in conflicts:
            story.append(Paragraph(f"⚠️ {conflict}", body_style))
        
        return story
    
    def _add_header(self, canvas, doc):
        """Add header to each page."""
        canvas.saveState()
        
        # Page number
        page_num = doc.page
        canvas.setFont("Helvetica", 9)
        canvas.drawRightString(7.5*inch, 0.5*inch, f"Page {page_num}")
        
        # Footer line
        canvas.setStrokeColor(colors.HexColor('#cccccc'))
        canvas.setLineWidth(0.5)
        canvas.line(0.75*inch, 0.65*inch, 7.5*inch, 0.65*inch)
        
        canvas.restoreState()
    
    def _format_text(self, text: str) -> str:
        """Format text for safe embedding in PDF paragraphs."""
        # Escape special XML characters
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        text = text.replace('"', '&quot;')
        
        return text
    
    def embed_images_in_sections(
        self,
        ddr_report: DDRReport,
        image_mapping: dict = None
    ) -> DDRReport:
        """
        Embed images in appropriate sections based on metadata or custom mapping.
        
        Args:
            ddr_report: The DDRReport to update
            image_mapping: Optional custom mapping of {section: [image_objects]}
        
        Returns:
            Updated DDRReport with images assigned to sections
        """
        try:
            if image_mapping:
                # Use custom mapping
                if 'area_wise_observations' in image_mapping:
                    ddr_report.area_wise_observations.images = image_mapping['area_wise_observations']
                if 'probable_root_cause' in image_mapping:
                    ddr_report.probable_root_cause.images = image_mapping['probable_root_cause']
                if 'severity_assessment' in image_mapping:
                    ddr_report.severity_assessment.images = image_mapping['severity_assessment']
            else:
                # Auto-map based on image type and source
                for image in ddr_report.all_images:
                    if image.image_type == 'thermal':
                        ddr_report.severity_assessment.images.append(image)
                    else:
                        ddr_report.area_wise_observations.images.append(image)
            
            self.logger.info("Images embedded in report sections")
            return ddr_report
        
        except Exception as e:
            self.logger.warning(f"Error embedding images: {str(e)}")
            return ddr_report


def build_report(ddr_report: DDRReport, output_dir: str = './output') -> str:
    """Convenience function to build PDF report."""
    builder = PDFBuilder(output_dir=output_dir)
    return builder.build_report(ddr_report)
