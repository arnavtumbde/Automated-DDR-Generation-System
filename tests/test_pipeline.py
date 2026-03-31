"""
Integration tests for the full DDR pipeline.
"""

import pytest
from pathlib import Path
import tempfile
from src.main import DDRReportAgent
from src.validator import InputValidator


class TestPipelineIntegration:
    """Test the full pipeline end-to-end."""
    
    def test_agent_initialization(self):
        """Test that DDRReportAgent can be initialized."""
        with tempfile.TemporaryDirectory() as tmpdir:
            agent = DDRReportAgent(output_dir=tmpdir)
            assert agent.output_dir.exists()
            assert agent.validator is not None
            assert agent.doc_extractor is not None
            assert agent.report_generator is not None
    
    def test_environment_validation(self):
        """Test that environment is properly configured."""
        validator = InputValidator()
        is_valid, errors = validator.validate_env_config()
        
        # API key must be configured for actual tests
        if not is_valid:
            assert "ANTHROPIC_API_KEY" in ' '.join(errors)


class TestDataValidation:
    """Test data validation."""
    
    def test_validate_extracted_data_empty(self):
        """Test validation of empty extraction data."""
        validator = InputValidator()
        
        empty_inspection = {'raw_text': ''}
        empty_thermal = {'raw_text': ''}
        
        is_valid, warnings = validator.validate_extracted_data(empty_inspection, empty_thermal)
        assert not is_valid  # Should be invalid with empty data
        assert len(warnings) > 0
    
    def test_validate_extracted_data_with_content(self):
        """Test validation of data with actual content."""
        validator = InputValidator()
        
        inspection_data = {
            'raw_text': 'Sample inspection report with information',
            'issues_identified': ['Issue 1'],
            'observations': {'Area A': ['Observation 1']}
        }
        thermal_data = {
            'raw_text': 'Sample thermal report with data',
            'thermal_anomalies': ['Anomaly 1'],
            'temperature_readings': {'Location': '25°C'}
        }
        
        is_valid, warnings = validator.validate_extracted_data(inspection_data, thermal_data)
        assert is_valid  # Should be valid with content


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
