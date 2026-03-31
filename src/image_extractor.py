"""
Image extraction from PDF documents.
"""

import pdfplumber
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
import os
from io import BytesIO
from PIL import Image

from src.logger import get_logger
from src.data_models import ExtractedImage

logger = get_logger(__name__)


class ImageExtractor:
    """Extracts images from PDF documents and saves them locally."""
    
    SUPPORTED_FORMATS = ['PNG', 'JPG', 'JPEG', 'GIF']
    
    def __init__(self, output_dir: str = './output/images'):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.logger = logger
    
    def extract_images(self, pdf_path: str, source_type: str = 'inspection') -> List[ExtractedImage]:
        """
        Extract all images from PDF and save locally.
        
        Args:
            pdf_path: Path to PDF file
            source_type: 'inspection' or 'thermal'
        
        Returns:
            List of ExtractedImage objects with file paths and metadata
        """
        try:
            pdf_path = Path(pdf_path)
            if not pdf_path.exists():
                self.logger.warning(f"PDF file not found: {pdf_path}")
                return []
            
            extracted_images = []
            
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    # pdfplumber's image extraction
                    if hasattr(page, 'images'):
                        for img_idx, image_dict in enumerate(page.images):
                            try:
                                extracted_img = self._extract_single_image(
                                    page=page,
                                    image_dict=image_dict,
                                    page_num=page_num,
                                    img_idx=img_idx,
                                    source_type=source_type
                                )
                                if extracted_img:
                                    extracted_images.append(extracted_img)
                            except Exception as e:
                                self.logger.warning(f"Failed to extract image {img_idx} from page {page_num}: {str(e)}")
                                continue
            
            self.logger.info(f"Extracted {len(extracted_images)} images from {pdf_path.name}")
            return extracted_images
        
        except Exception as e:
            self.logger.error(f"Error extracting images from PDF: {str(e)}")
            return []
    
    def _extract_single_image(
        self,
        page,
        image_dict: Dict,
        page_num: int,
        img_idx: int,
        source_type: str
    ) -> Optional[ExtractedImage]:
        """Extract a single image from page and save it."""
        try:
            # Get image from page using the image rectangle
            if 'x0' in image_dict and 'top' in image_dict:
                bbox = (image_dict['x0'], image_dict['top'], image_dict['x1'], image_dict['bottom'])
                im = page.within_bbox(bbox).to_image().original
            else:
                # Fallback: try to get raw image data
                im = None
            
            if im is None:
                return None
            
            # Convert to PIL Image if needed
            if not isinstance(im, Image.Image):
                if isinstance(im, bytes):
                    im = Image.open(BytesIO(im))
                else:
                    return None
            
            # Determine image type based on source and content analysis
            image_type = self._infer_image_type(im, source_type, page_num)
            
            # Save image with descriptive filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{source_type}_p{page_num}_img{img_idx}_{image_type}_{timestamp}.png"
            file_path = self.output_dir / filename
            
            im.save(file_path, 'PNG')
            
            # Extract text near image for section context (heuristic)
            section = self._infer_section_context(page, image_dict)
            
            # Create ExtractedImage object
            extracted = ExtractedImage(
                file_path=str(file_path),
                source_page=page_num,
                source_section=section,
                image_type=image_type,
                relevance_score=0.8,
                caption=None
            )
            
            self.logger.debug(f"Saved image: {filename}")
            return extracted
        
        except Exception as e:
            self.logger.warning(f"Could not extract/save single image: {str(e)}")
            return None
    
    def _infer_image_type(self, image: Image.Image, source_type: str, page_num: int) -> str:
        """Infer image type based on image characteristics and source."""
        try:
            # If from thermal report, likely thermal
            if source_type.lower() == 'thermal':
                return 'thermal'
            
            # Analyze image characteristics
            # Thermal images often have specific color patterns (grayscale or hot/cold colors)
            mode = image.mode
            
            # Convert to RGB for analysis
            if mode != 'RGB':
                image = image.convert('RGB')
            
            # Very simple heuristic: if grayscale or limited color palette, could be thermal
            # For now, default based on source
            return 'general' if source_type.lower() == 'inspection' else 'thermal'
        
        except Exception as e:
            self.logger.debug(f"Could not infer image type: {str(e)}")
            return 'general'
    
    def _infer_section_context(self, page, image_dict: Dict) -> str:
        """Try to infer which section/area the image relates to."""
        try:
            # Get text around the image
            bbox = (image_dict['x0'], image_dict['top'], image_dict['x1'], image_dict['bottom'])
            
            # Try to extract text above and below image
            page_height = page.height
            
            # Get text from region above image
            above_bbox = (0, max(0, image_dict['top'] - 100), page.width, image_dict['top'])
            above_text = page.within_bbox(above_bbox).extract_text() or ""
            
            # Get text from region below image
            below_bbox = (0, image_dict['bottom'], page.width, min(page_height, image_dict['bottom'] + 100))
            below_text = page.within_bbox(below_bbox).extract_text() or ""
            
            context_text = (above_text + " " + below_text).strip()
            
            # Extract area/location keywords
            area_keywords = ['area', 'zone', 'room', 'location', 'basement', 'attic', 'roof', 'wall', 'floor']
            words = context_text.lower().split()
            
            for i, word in enumerate(words):
                if word in area_keywords and i + 1 < len(words):
                    location = ' '.join(words[i:i+2])
                    return location
            
            return "Unknown" if not context_text else context_text[:50]
        
        except Exception as e:
            self.logger.debug(f"Could not infer section context: {str(e)}")
            return "Unknown"
    
    def batch_extract_images(
        self,
        inspection_pdf: str,
        thermal_pdf: str
    ) -> Dict[str, List[ExtractedImage]]:
        """
        Extract images from both inspection and thermal reports.
        
        Returns:
            {
                'inspection': [...],
                'thermal': [...]
            }
        """
        result = {
            'inspection': [],
            'thermal': []
        }
        
        try:
            result['inspection'] = self.extract_images(inspection_pdf, source_type='inspection')
        except Exception as e:
            self.logger.error(f"Error extracting inspection images: {str(e)}")
        
        try:
            result['thermal'] = self.extract_images(thermal_pdf, source_type='thermal')
        except Exception as e:
            self.logger.error(f"Error extracting thermal images: {str(e)}")
        
        return result


def extract_all_images(inspection_pdf: str, thermal_pdf: str, output_dir: str = './output/images') -> Dict:
    """Convenience function to extract images from both reports."""
    extractor = ImageExtractor(output_dir=output_dir)
    return extractor.batch_extract_images(inspection_pdf, thermal_pdf)
