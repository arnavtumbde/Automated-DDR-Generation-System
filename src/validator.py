"""
Input validation module for DDR Report Agent.
"""

from pathlib import Path
from typing import Tuple
from src.logger import get_logger

logger = get_logger(__name__)


class InputValidator:
    """Validates input files and parameters."""
    
    def __init__(self, max_pdf_size_mb: int = 50):
        self.max_pdf_size_mb = max_pdf_size_mb
        self.logger = logger
    
    def validate_pdf_files(self, inspection_pdf: str, thermal_pdf: str) -> Tuple[bool, str]:
        """
        Validate both PDF files.
        
        Returns:
            (is_valid, error_message)
        """
        # Validate inspection PDF
        valid, msg = self.validate_single_pdf(inspection_pdf, "Inspection Report")
        if not valid:
            return False, msg
        
        # Validate thermal PDF
        valid, msg = self.validate_single_pdf(thermal_pdf, "Thermal Report")
        if not valid:
            return False, msg
        
        self.logger.info("Both PDFs validated successfully")
        return True, "All PDFs valid"
    
    def validate_single_pdf(self, pdf_path: str, label: str = "PDF") -> Tuple[bool, str]:
        """
        Validate a single PDF file.
        
        Returns:
            (is_valid, error_message)
        """
        try:
            pdf_path = Path(pdf_path)
            
            # Check existence
            if not pdf_path.exists():
                msg = f"{label} not found: {pdf_path}"
                self.logger.error(msg)
                return False, msg
            
            # Check extension
            if pdf_path.suffix.lower() != '.pdf':
                msg = f"{label} is not a PDF file: {pdf_path}"
                self.logger.error(msg)
                return False, msg
            
            # Check file size
            file_size_mb = pdf_path.stat().st_size / (1024 * 1024)
            if file_size_mb > self.max_pdf_size_mb:
                msg = f"{label} exceeds {self.max_pdf_size_mb}MB limit ({file_size_mb:.2f}MB)"
                self.logger.error(msg)
                return False, msg
            
            # Try to open PDF to verify it's valid
            try:
                import pdfplumber
                with pdfplumber.open(pdf_path) as pdf:
                    num_pages = len(pdf.pages)
                    if num_pages == 0:
                        msg = f"{label} appears to be empty (0 pages)"
                        self.logger.error(msg)
                        return False, msg
                    
                    self.logger.info(f"{label} validated: {num_pages} pages, {file_size_mb:.2f}MB")
                    return True, f"{label} is valid"
            
            except Exception as e:
                msg = f"{label} cannot be read as PDF: {str(e)}"
                self.logger.error(msg)
                return False, msg
        
        except Exception as e:
            msg = f"Error validating {label}: {str(e)}"
            self.logger.error(msg)
            return False, msg
    
    def validate_extracted_data(self, inspection_data: dict, thermal_data: dict) -> Tuple[bool, list]:
        """
        Validate extracted data has expected content.
        
        Returns:
            (is_valid, warnings_list)
        """
        warnings = []
        
        # Check inspection data
        if not inspection_data.get('raw_text'):
            warnings.append("Inspection report: No text extracted")
        
        if len(inspection_data.get('raw_text', '')) < 100:
            warnings.append("Inspection report: Very little text extracted (< 100 chars)")
        
        if not inspection_data.get('issues_identified') or len(inspection_data['issues_identified']) == 0:
            warnings.append("Inspection report: No issues identified")
        
        # Check thermal data
        if not thermal_data.get('raw_text'):
            warnings.append("Thermal report: No text extracted")
        
        if len(thermal_data.get('raw_text', '')) < 100:
            warnings.append("Thermal report: Very little text extracted (< 100 chars)")
        
        if not thermal_data.get('thermal_anomalies') or len(thermal_data['thermal_anomalies']) == 0:
            warnings.append("Thermal report: No anomalies identified")
        
        if not thermal_data.get('temperature_readings') or len(thermal_data['temperature_readings']) == 0:
            warnings.append("Thermal report: No temperature readings extracted")
        
        # Log warnings
        for warning in warnings:
            self.logger.warning(warning)
        
        # Report is considered valid even with warnings (data may be structured differently)
        is_valid = len(inspection_data.get('raw_text', '')) > 0 and len(thermal_data.get('raw_text', '')) > 0
        
        return is_valid, warnings
    
    def validate_env_config(self) -> Tuple[bool, list]:
        """
        Validate environment configuration (API key, etc).
        
        Returns:
            (is_valid, errors_list)
        """
        import os
        from dotenv import load_dotenv
        
        load_dotenv()
        errors = []
        
        # Check API key
        api_key = os.getenv('GROQ_API_KEY')
        if not api_key:
            errors.append("GROQ_API_KEY not set in .env file")
        elif len(api_key) < 10:
            errors.append("GROQ_API_KEY appears invalid (too short)")
        else:
            self.logger.info("API key configured")
        
        # Check optional configs
        log_level = os.getenv('LOG_LEVEL', 'INFO')
        if log_level not in ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']:
            errors.append(f"Invalid LOG_LEVEL: {log_level}")
        
        is_valid = len(errors) == 0
        
        if errors:
            for error in errors:
                self.logger.error(error)
        
        return is_valid, errors


def validate_inputs(inspection_pdf: str, thermal_pdf: str, max_size_mb: int = 50) -> Tuple[bool, str]:
    """Convenience function to validate both PDFs."""
    validator = InputValidator(max_pdf_size_mb=max_size_mb)
    return validator.validate_pdf_files(inspection_pdf, thermal_pdf)


def validate_environment() -> None:
    """Validate environment configuration and raise exception if invalid."""
    validator = InputValidator()
    is_valid, errors = validator.validate_env_config()
    
    if not is_valid:
        error_msg = "; ".join(errors)
        raise ValueError(f"Environment validation failed: {error_msg}")
