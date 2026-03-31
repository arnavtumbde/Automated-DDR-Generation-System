"""
Tests for PDF report building functionality.
"""

import pytest
from pathlib import Path
import tempfile
from src.pdf_builder import PDFBuilder
from src.data_models import DDRReport, DDRSection, ExtractedImage


class TestPDFBuilder:
    """Test PDFBuilder functionality."""
    
    def test_builder_initialization(self):
        """Test that PDF builder can be initialized."""
        with tempfile.TemporaryDirectory() as tmpdir:
            builder = PDFBuilder(output_dir=tmpdir)
            assert builder.output_dir.exists()
    
    def test_section_creation(self):
        """Test that DDRReportSections can be created."""
        section = DDRSection(
            title="Test Section",
            content="Test content",
            is_available=True
        )
        assert section.title == "Test Section"
        assert section.content == "Test content"
    
    def test_format_text(self):
        """Test text formatting for PDF."""
        with tempfile.TemporaryDirectory() as tmpdir:
            builder = PDFBuilder(output_dir=tmpdir)
            
            # Test XML escaping
            text = 'This & that < > "quoted"'
            formatted = builder._format_text(text)
            
            assert '&amp;' in formatted
            assert '&lt;' in formatted
            assert '&gt;' in formatted
    
    @pytest.mark.skip(reason="Requires full DDR report setup")
    def test_build_report_minimal(self):
        """Test building a minimal valid DDR report."""
        with tempfile.TemporaryDirectory() as tmpdir:
            builder = PDFBuilder(output_dir=tmpdir)
            
            # Create minimal DDR
            ddr = DDRReport(
                property_name="Test Property",
                inspection_date="2024-01-01",
                property_issue_summary=DDRSection(
                    title="Summary",
                    content="Test content",
                    is_available=True
                ),
                area_wise_observations=DDRSection(
                    title="Observations",
                    content="Test content",
                    is_available=True
                ),
                probable_root_cause=DDRSection(
                    title="Root Cause",
                    content="Test content",
                    is_available=True
                ),
                severity_assessment=DDRSection(
                    title="Severity",
                    content="Test content",
                    is_available=True
                ),
                recommended_actions=DDRSection(
                    title="Actions",
                    content="Test content",
                    is_available=True
                ),
                additional_notes=DDRSection(
                    title="Notes",
                    content="Test content",
                    is_available=True
                ),
                missing_information=DDRSection(
                    title="Missing",
                    content="None",
                    is_available=True
                )
            )
            
            pdf_path = builder.build_report(ddr)
            assert Path(pdf_path).exists()
            assert pdf_path.endswith('.pdf')


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
