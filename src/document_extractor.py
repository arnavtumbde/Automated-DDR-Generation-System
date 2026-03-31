"""
PDF text extraction module for inspection and thermal reports.
"""

import pdfplumber
from typing import Dict, List, Optional, Tuple
from pathlib import Path
import re
from src.logger import get_logger

logger = get_logger(__name__)


class DocumentExtractor:
    """Extracts text and structured data from PDF documents."""
    
    def __init__(self, max_file_size_mb: int = 50):
        self.max_file_size_mb = max_file_size_mb
        self.logger = logger
    
    def extract_text(self, pdf_path: str) -> str:
        """Extract all text from PDF."""
        try:
            pdf_path = Path(pdf_path)
            self._validate_file(pdf_path)
            
            full_text = ""
            with pdfplumber.open(pdf_path) as pdf:
                self.logger.info(f"Extracting text from {pdf.metadata.get('Title', 'Untitled')} ({len(pdf.pages)} pages)")
                
                for i, page in enumerate(pdf.pages, 1):
                    text = page.extract_text() or ""
                    full_text += f"\n--- Page {i} ---\n{text}"
            
            self.logger.info(f"Extracted {len(full_text)} characters from {pdf_path.name}")
            return full_text.strip()
        
        except Exception as e:
            self.logger.error(f"Error extracting text from {pdf_path}: {str(e)}")
            raise
    
    def extract_text_with_positions(self, pdf_path: str) -> List[Dict]:
        """Extract text with page positions and bounds (useful for image mapping)."""
        try:
            pdf_path = Path(pdf_path)
            self._validate_file(pdf_path)
            
            text_blocks = []
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    for line in page.extract_text_and_table_structure():
                        if isinstance(line, str):
                            text_blocks.append({
                                'page': page_num,
                                'text': line,
                                'bbox': None  # Line-level bbox not available in basic extraction
                            })
            
            return text_blocks
        
        except Exception as e:
            self.logger.error(f"Error extracting positioned text from {pdf_path}: {str(e)}")
            raise
    
    def extract_metadata(self, pdf_path: str) -> Dict:
        """Extract PDF metadata."""
        try:
            pdf_path = Path(pdf_path)
            self._validate_file(pdf_path)
            
            with pdfplumber.open(pdf_path) as pdf:
                return {
                    'title': pdf.metadata.get('Title', 'Not Available'),
                    'author': pdf.metadata.get('Author', 'Not Available'),
                    'subject': pdf.metadata.get('Subject', 'Not Available'),
                    'creator': pdf.metadata.get('Creator', 'Not Available'),
                    'producer': pdf.metadata.get('Producer', 'Not Available'),
                    'creation_date': pdf.metadata.get('CreationDate', 'Not Available'),
                    'modification_date': pdf.metadata.get('ModDate', 'Not Available'),
                    'num_pages': len(pdf.pages)
                }
        
        except Exception as e:
            self.logger.error(f"Error extracting metadata from {pdf_path}: {str(e)}")
            raise
    
    def extract_tables(self, pdf_path: str) -> List[Dict]:
        """Extract tables from PDF with page and position info."""
        try:
            pdf_path = Path(pdf_path)
            self._validate_file(pdf_path)
            
            tables = []
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    page_tables = page.extract_tables()
                    if page_tables:
                        for table_idx, table in enumerate(page_tables):
                            tables.append({
                                'page': page_num,
                                'table_index': table_idx,
                                'data': table,
                                'num_rows': len(table),
                                'num_cols': len(table[0]) if table else 0
                            })
            
            self.logger.info(f"Extracted {len(tables)} tables from {pdf_path.name}")
            return tables
        
        except Exception as e:
            self.logger.error(f"Error extracting tables from {pdf_path}: {str(e)}")
            return []
    
    def parse_structured_data(self, pdf_path: str, is_thermal: bool = False) -> Dict:
        """
        Parse structured inspection or thermal data from extracted text.
        This is a heuristic parser; for production use, more sophisticated parsing needed.
        """
        try:
            full_text = self.extract_text(pdf_path)
            tables = self.extract_tables(pdf_path)
            metadata = self.extract_metadata(pdf_path)
            
            if is_thermal:
                return self._parse_thermal_report(full_text, tables, metadata)
            else:
                return self._parse_inspection_report(full_text, tables, metadata)
        
        except Exception as e:
            self.logger.error(f"Error parsing structured data: {str(e)}")
            raise
    
    def _parse_inspection_report(self, text: str, tables: List[Dict], metadata: Dict) -> Dict:
        """Parse inspection report text into structured fields."""
        data = {
            'raw_text': text,
            'metadata': metadata,
            'areas_inspected': [],
            'observations': {},
            'issues_identified': [],
            'issue_descriptions': {},
            'severity_ratings': {},
            'recommendations': []
        }
        
        # Extract common keywords and headings
        lines = text.split('\n')
        current_section = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Detect section headers (heuristic)
            if any(keyword in line.lower() for keyword in ['area', 'zone', 'room', 'location']):
                current_section = line
                data['areas_inspected'].append(line)
                data['observations'][line] = []
            
            if any(keyword in line.lower() for keyword in ['issue', 'problem', 'defect', 'damage']):
                data['issues_identified'].append(line)
            
            if any(keyword in line.lower() for keyword in ['recommend', 'action', 'repair', 'fix']):
                data['recommendations'].append(line)
            
            # Add observations to current section
            if current_section and len(line) > 10:
                data['observations'][current_section].append(line)
        
        # Parse tables if available
        for table_info in tables:
            table = table_info['data']
            # Try to extract severity ratings from tables
            for row in table:
                if len(row) >= 2:
                    try:
                        severity_keywords = ['high', 'medium', 'low', 'critical']
                        if any(keyword in str(row[-1]).lower() for keyword in severity_keywords):
                            key = str(row[0])
                            value = str(row[-1])
                            data['severity_ratings'][key] = value
                    except:
                        pass
        
        return data
    
    def _parse_thermal_report(self, text: str, tables: List[Dict], metadata: Dict) -> Dict:
        """Parse thermal report text into structured fields."""
        data = {
            'raw_text': text,
            'metadata': metadata,
            'temperature_readings': {},
            'thermal_anomalies': [],
            'anomaly_details': {},
            'thermal_observations': {},
            'risk_areas': []
        }
        
        # Extract temperature patterns (e.g., "25.5°C", "77.9°F")
        temp_pattern = r'(\d{1,3}(?:\.\d{1})?)\s*(?:°C|°F|C|F)'
        temperatures = re.findall(temp_pattern, text)
        
        # Extract anomaly keywords
        anomaly_keywords = ['anomaly', 'hotspot', 'cold spot', 'deviation', 'variance', 'unusual', 'outlier']
        lines = text.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Detect anomalies
            if any(keyword in line.lower() for keyword in anomaly_keywords):
                data['thermal_anomalies'].append(line)
            
            # Detect risk areas
            if any(keyword in line.lower() for keyword in ['risk', 'danger', 'critical', 'urgent']):
                data['risk_areas'].append(line)
        
        # Parse temperature tables
        for table_info in tables:
            table = table_info['data']
            for row in table:
                if len(row) >= 2:
                    try:
                        location = str(row[0])
                        value = str(row[1])
                        if any(char in value for char in ['°', 'C', 'F', '0123456789']):
                            data['temperature_readings'][location] = {'value': value, 'page': table_info['page']}
                    except:
                        pass
        
        return data
    
    def _validate_file(self, pdf_path: Path) -> None:
        """Validate that file exists and is readable."""
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        if not pdf_path.suffix.lower() == '.pdf':
            raise ValueError(f"File must be a PDF: {pdf_path}")
        
        file_size_mb = pdf_path.stat().st_size / (1024 * 1024)
        if file_size_mb > self.max_file_size_mb:
            raise ValueError(f"PDF exceeds {self.max_file_size_mb}MB limit: {file_size_mb:.2f}MB")


def extract_text_from_pdf(pdf_path: str) -> str:
    """Convenience function to extract text."""
    extractor = DocumentExtractor()
    return extractor.extract_text(pdf_path)


def parse_inspection_report(pdf_path: str) -> Dict:
    """Convenience function to parse inspection report."""
    extractor = DocumentExtractor()
    return extractor.parse_structured_data(pdf_path, is_thermal=False)


def parse_thermal_report(pdf_path: str) -> Dict:
    """Convenience function to parse thermal report."""
    extractor = DocumentExtractor()
    return extractor.parse_structured_data(pdf_path, is_thermal=True)
