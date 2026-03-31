"""
Main pipeline orchestrator for DDR Report Agent.
Coordinates extraction, analysis, and report generation.
"""

import argparse
import sys
from pathlib import Path
from typing import Tuple
import json
from datetime import datetime

from src.logger import get_logger
from src.validator import InputValidator
from src.document_extractor import DocumentExtractor
from src.image_extractor import ImageExtractor
from src.report_generator import ReportGenerator
from src.pdf_builder import PDFBuilder
from src.data_models import InspectionData, ThermalData

logger = get_logger(__name__)


class DDRReportAgent:
    """Main orchestrator for the DDR Report generation pipeline."""
    
    def __init__(self, output_dir: str = './output'):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.logger = logger
        
        # Initialize components
        self.validator = InputValidator()
        self.doc_extractor = DocumentExtractor()
        self.img_extractor = ImageExtractor(output_dir=str(self.output_dir / 'images'))
        self.report_generator = ReportGenerator()
        self.pdf_builder = PDFBuilder(output_dir=str(self.output_dir))
    
    def process(self, inspection_pdf: str, thermal_pdf: str) -> Tuple[str, str]:
        """
        Process inspection and thermal reports to generate DDR PDF.
        
        Args:
            inspection_pdf: Path to inspection report PDF
            thermal_pdf: Path to thermal report PDF
        
        Returns:
            (ddr_pdf_path, metadata_json_path)
        """
        try:
            self.logger.info("=" * 70)
            self.logger.info("DDR REPORT GENERATION PIPELINE STARTED")
            self.logger.info("=" * 70)
            
            # Step 1: Validate input files
            self.logger.info("\n[Step 1/6] Validating input files...")
            is_valid, msg = self.validator.validate_pdf_files(inspection_pdf, thermal_pdf)
            if not is_valid:
                raise ValueError(msg)
            self.logger.info(f"✓ {msg}")
            
            # Step 2: Extract text from PDFs
            self.logger.info("\n[Step 2/6] Extracting text from PDFs...")
            inspection_text = self.doc_extractor.extract_text(inspection_pdf)
            thermal_text = self.doc_extractor.extract_text(thermal_pdf)
            self.logger.info(f"✓ Extraction complete: {len(inspection_text)} chars from inspection, {len(thermal_text)} chars from thermal")
            
            # Step 3: Parse structured data
            self.logger.info("\n[Step 3/6] Parsing structured data...")
            inspection_data = self.doc_extractor.parse_structured_data(inspection_pdf, is_thermal=False)
            thermal_data = self.doc_extractor.parse_structured_data(thermal_pdf, is_thermal=True)
            
            # Validate extracted data
            is_valid, warnings = self.validator.validate_extracted_data(inspection_data, thermal_data)
            if warnings:
                for warning in warnings:
                    self.logger.warning(f"  ⚠ {warning}")
            self.logger.info("✓ Data parsing complete")
            
            # Step 4: Extract images
            self.logger.info("\n[Step 4/6] Extracting images from PDFs...")
            extracted_images = self.img_extractor.batch_extract_images(inspection_pdf, thermal_pdf)
            all_images = extracted_images['inspection'] + extracted_images['thermal']
            self.logger.info(f"✓ Extracted {len(all_images)} images ({len(extracted_images['inspection'])} inspection, {len(extracted_images['thermal'])} thermal)")
            
            # Step 5: Generate DDR using LLM
            self.logger.info("\n[Step 5/6] Generating DDR using Groq AI...")
            ddr_report = self.report_generator.generate_ddr(
                inspection_data,
                thermal_data,
                all_images
            )
            self.logger.info("✓ DDR generation complete")
            
            # Embed images in appropriate sections
            self.logger.info("  Embedding images in report sections...")
            ddr_report = self.pdf_builder.embed_images_in_sections(ddr_report)
            self.logger.info("✓ Images embedded")
            
            # Step 6: Build PDF report
            self.logger.info("\n[Step 6/6] Building PDF report...")
            pdf_path = self.pdf_builder.build_report(ddr_report)
            self.logger.info(f"✓ PDF generated: {pdf_path}")
            
            # Save metadata
            metadata_path = self._save_metadata(ddr_report, inspection_pdf, thermal_pdf)
            self.logger.info(f"✓ Metadata saved: {metadata_path}")
            
            self.logger.info("\n" + "=" * 70)
            self.logger.info("DDR REPORT GENERATION COMPLETED SUCCESSFULLY")
            self.logger.info("=" * 70)
            self.logger.info(f"\nOutput files:")
            self.logger.info(f"  PDF Report: {pdf_path}")
            self.logger.info(f"  Metadata: {metadata_path}")
            
            if ddr_report.all_images:
                self.logger.info(f"  Images: {len(ddr_report.all_images)} files in {self.output_dir / 'images'}")
            
            return str(pdf_path), str(metadata_path)
        
        except Exception as e:
            self.logger.error("\n" + "=" * 70)
            self.logger.error(f"ERROR: {str(e)}")
            self.logger.error("=" * 70)
            raise
    
    def _save_metadata(self, ddr_report, inspection_pdf: str, thermal_pdf: str) -> str:
        """Save report metadata to JSON file."""
        try:
            metadata = {
                'generated_at': ddr_report.generated_at.isoformat(),
                'property_name': ddr_report.property_name,
                'inspection_date': ddr_report.inspection_date,
                'llm_model': ddr_report.llm_model_used,
                'thermal_data_integrated': ddr_report.thermal_data_integration,
                'conflicts_detected': ddr_report.conflicts_detected,
                'num_images': len(ddr_report.all_images),
                'source_files': {
                    'inspection': str(Path(inspection_pdf).name),
                    'thermal': str(Path(thermal_pdf).name)
                },
                'sections': {
                    'property_issue_summary': {'available': ddr_report.property_issue_summary.is_available},
                    'area_wise_observations': {'available': ddr_report.area_wise_observations.is_available},
                    'probable_root_cause': {'available': ddr_report.probable_root_cause.is_available},
                    'severity_assessment': {'available': ddr_report.severity_assessment.is_available},
                    'recommended_actions': {'available': ddr_report.recommended_actions.is_available},
                    'additional_notes': {'available': ddr_report.additional_notes.is_available},
                    'missing_information': {'available': ddr_report.missing_information.is_available}
                }
            }
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            metadata_path = self.output_dir / f"metadata_{timestamp}.json"
            
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            return str(metadata_path)
        
        except Exception as e:
            self.logger.warning(f"Could not save metadata: {str(e)}")
            return ""


def main():
    """Command-line entry point."""
    parser = argparse.ArgumentParser(
        description="DDR Report Agent - Generate professional inspection reports from PDF documents"
    )
    parser.add_argument(
        '--inspection',
        required=True,
        help='Path to Inspection Report PDF'
    )
    parser.add_argument(
        '--thermal',
        required=True,
        help='Path to Thermal Report PDF'
    )
    parser.add_argument(
        '--output',
        default='./output',
        help='Output directory for generated files (default: ./output)'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    try:
        # Validate paths exist
        if not Path(args.inspection).exists():
            print(f"Error: Inspection PDF not found: {args.inspection}")
            sys.exit(1)
        
        if not Path(args.thermal).exists():
            print(f"Error: Thermal PDF not found: {args.thermal}")
            sys.exit(1)
        
        # Run pipeline
        agent = DDRReportAgent(output_dir=args.output)
        pdf_path, metadata_path = agent.process(args.inspection, args.thermal)
        
        print(f"\n✓ Report generated successfully!")
        print(f"  PDF: {pdf_path}")
        print(f"  Metadata: {metadata_path}")
        
        sys.exit(0)
    
    except Exception as e:
        print(f"\n✗ Error: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
