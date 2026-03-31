"""
Unit tests for PDF extraction and image extraction modules.
"""

import pytest
from pathlib import Path
import tempfile
from src.document_extractor import DocumentExtractor
from src.image_extractor import ImageExtractor
from src.validator import InputValidator


class TestDocumentExtractor:
    """Test DocumentExtractor functionality."""
    
    def test_extractor_initialization(self):
        """Test that extractor can be initialized."""
        extractor = DocumentExtractor(max_file_size_mb=50)
        assert extractor.max_file_size_mb == 50
    
    def test_validate_nonexistent_file(self):
        """Test that validation fails for nonexistent files."""
        extractor = DocumentExtractor()
        from pathlib import Path
        
        with pytest.raises(FileNotFoundError):
            extractor._validate_file(Path('/nonexistent/file.pdf'))
    
    def test_validate_non_pdf_file(self):
        """Test that validation fails for non-PDF files."""
        extractor = DocumentExtractor()
        
        with tempfile.NamedTemporaryFile(suffix='.txt') as tmp:
            tmp_path = Path(tmp.name)
            with pytest.raises(ValueError, match="must be a PDF"):
                extractor._validate_file(tmp_path)


class TestImageExtractor:
    """Test ImageExtractor functionality."""
    
    def test_extractor_initialization(self):
        """Test that image extractor can be initialized."""
        with tempfile.TemporaryDirectory() as tmpdir:
            extractor = ImageExtractor(output_dir=tmpdir)
            assert Path(tmpdir).exists()
    
    def test_supported_formats(self):
        """Test supported image formats."""
        with tempfile.TemporaryDirectory() as tmpdir:
            extractor = ImageExtractor(output_dir=tmpdir)
            assert 'PNG' in extractor.SUPPORTED_FORMATS
            assert 'JPG' in extractor.SUPPORTED_FORMATS


class TestInputValidator:
    """Test InputValidator functionality."""
    
    def test_validator_initialization(self):
        """Test that validator can be initialized."""
        validator = InputValidator(max_pdf_size_mb=50)
        assert validator.max_pdf_size_mb == 50
    
    def test_validate_nonexistent_pdf(self):
        """Test that validation fails for nonexistent PDFs."""
        validator = InputValidator()
        is_valid, msg = validator.validate_single_pdf('/nonexistent/file.pdf')
        assert not is_valid
        assert "not found" in msg.lower()
    
    def test_validate_non_pdf_file(self):
        """Test that validation fails for non-PDF files."""
        validator = InputValidator()
        
        with tempfile.NamedTemporaryFile(suffix='.txt') as tmp:
            is_valid, msg = validator.validate_single_pdf(tmp.name)
            assert not is_valid
            assert "not a pdf" in msg.lower()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
