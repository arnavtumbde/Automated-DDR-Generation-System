"""
LLM-powered DDR report generation using Groq API (Free Tier).
"""

import json
import os
from typing import Dict, Optional, List, Tuple
from datetime import datetime
import time
from dotenv import load_dotenv
from groq import Groq

# Monkey-patch httpx to handle proxies parameter compatibility
import httpx
original_client_init = httpx.Client.__init__

def patched_client_init(self, *args, **kwargs):
    # Remove proxies parameter if present (compatibility fix for httpx 0.25.2)
    kwargs.pop('proxies', None)
    return original_client_init(self, *args, **kwargs)

httpx.Client.__init__ = patched_client_init

from src.logger import get_logger
from src.data_models import DDRReport, DDRSection, InspectionData, ThermalData, ExtractedImage
from config.prompts import (
    SYSTEM_PROMPT, DDR_USER_PROMPT_TEMPLATE, CONFLICT_RESOLUTION_PROMPT,
    GROQ_MODEL, TEMPERATURE, MAX_TOKENS, MAX_RETRIES, RETRY_DELAY_SECONDS,
    TIMEOUT_MULTIPLIER
)

logger = get_logger(__name__)

load_dotenv()


class ReportGenerator:
    """Generates DDR using Groq API with intelligent merging of inspection and thermal data."""
    
    def __init__(self):
        api_key = os.getenv('GROQ_API_KEY')
        if not api_key:
            raise ValueError("GROQ_API_KEY not set in environment")
        
        self.client = Groq(api_key=api_key)
        self.model = os.getenv('GROQ_MODEL', 'llama-3.1-8b-instant')  # Free tier model
        self.logger = logger
        self.conversation_history = []
    
    def generate_ddr(
        self,
        inspection_data: Dict,
        thermal_data: Dict,
        extracted_images: List[ExtractedImage] = None
    ) -> DDRReport:
        """
        Generate a complete DDR report from inspection and thermal data.
        
        Args:
            inspection_data: Structured inspection report data
            thermal_data: Structured thermal report data
            extracted_images: List of extracted images with metadata
        
        Returns:
            DDRReport object with all 7 sections populated
        """
        try:
            if extracted_images is None:
                extracted_images = []
            
            self.logger.info("Starting DDR generation from inspection and thermal data")
            
            # Step 1: Detect conflicts in data
            conflicts = self._detect_conflicts(inspection_data, thermal_data)
            if conflicts:
                self.logger.warning(f"Detected {len(conflicts)} conflicts in source data")
            
            # Step 2: Format data for LLM
            inspection_text = self._format_inspection_data(inspection_data)[:800]
            thermal_text = self._format_thermal_data(thermal_data)[:800]
            images_metadata = self._format_images_metadata(extracted_images)[:300]
            # Step 3: Call LLM to generate DDR
            ddr_json = self._call_llm_for_ddr(
                inspection_text, thermal_text, images_metadata, conflicts
            )
            
            # Step 4: Parse and validate response
            ddr_data = self._parse_ddr_response(ddr_json)
            
            # Step 5: Build DDRReport object
            ddr_report = self._build_ddr_report(
                ddr_data, conflicts, extracted_images, inspection_data, thermal_data
            )
            
            self.logger.info("DDR generation completed successfully")
            return ddr_report
        
        except Exception as e:
            self.logger.error(f"Error generating DDR: {str(e)}")
            raise
    
    def _detect_conflicts(self, inspection_data: Dict, thermal_data: Dict) -> List[str]:
        """Detect contradictions between inspection and thermal data."""
        conflicts = []
        
        try:
            # Check for contradictory observations
            inspection_text = inspection_data.get('raw_text', '').lower()
            thermal_text = thermal_data.get('raw_text', '').lower()
            
            # Simple heuristic: look for opposite severity assessments
            high_severity_words = ['critical', 'severe', 'urgent', 'dangerous']
            low_severity_words = ['minor', 'negligible', 'insignificant', 'acceptable']
            
            inspection_high = any(word in inspection_text for word in high_severity_words)
            thermal_high = any(word in thermal_text for word in high_severity_words)
            
            inspection_low = any(word in inspection_text for word in low_severity_words)
            thermal_low = any(word in thermal_text for word in low_severity_words)
            
            if (inspection_high and thermal_low) or (inspection_low and thermal_high):
                conflicts.append("Severity assessment differs between inspection and thermal reports")
            
            return conflicts
        
        except Exception as e:
            self.logger.warning(f"Error detecting conflicts: {str(e)}")
            return []
    
    def _format_inspection_data(self, inspection_data: Dict) -> str:
        """Format inspection data for LLM prompt."""
        lines = []
        
        lines.append("=== INSPECTION REPORT ===")
        
        #if inspection_data.get('raw_text'):
            #lines.append(f"\nFull Report Text:\n{inspection_data['raw_text'][:800]}")  # First 2000 chars
        
        if inspection_data.get('issues_identified'):
            lines.append(f"\nIdentified Issues:\n" + "\n".join(f"- {issue}" for issue in inspection_data['issues_identified'][:5]))
        
        if inspection_data.get('observations'):
            lines.append("\nArea-wise Observations:")
            for area, obs_list in inspection_data['observations'].items():
                lines.append(f"\n{area}:")
                for obs in obs_list[:2]:
                    lines.append(f"  - {obs}")
        
        if inspection_data.get('severity_ratings'):
            lines.append("\nSeverity Ratings:")
            for issue, severity in list(inspection_data['severity_ratings'].items())[:5]:
                lines.append(f"  {issue}: {severity}")
        
        if inspection_data.get('recommendations'):
            lines.append("\nRecommendations:")
            for rec in inspection_data['recommendations'][:5]:
                lines.append(f"  - {rec}")
        
        return "\n".join(lines)
    
    def _format_thermal_data(self, thermal_data: Dict) -> str:
        """Format thermal data for LLM prompt."""
        lines = []
        
        lines.append("=== THERMAL REPORT ===")
        
        #if thermal_data.get('raw_text'):
            #lines.append(f"\nFull Report Text:\n{thermal_data['raw_text'][:800]}")  # First 800 chars
        
        if thermal_data.get('temperature_readings'):
            lines.append("\nTemperature Readings:")
            for location, reading in list(thermal_data['temperature_readings'].items())[:5]:
                lines.append(f"  {location}: {reading}")
        
        if thermal_data.get('thermal_anomalies'):
            lines.append("\nThermal Anomalies:")
            for anomaly in thermal_data['thermal_anomalies'][:5]:
                lines.append(f"  - {anomaly}")
        
        if thermal_data.get('risk_areas'):
            lines.append("\nRisk Areas:")
            for risk in thermal_data['risk_areas'][:10]:
                lines.append(f"  - {risk}")
        
        if thermal_data.get('anomaly_details'):
            lines.append("\nAnomaly Details:")
            for anomaly_id, details in list(thermal_data['anomaly_details'].items())[:5]:
                lines.append(f"  {anomaly_id}: {details}")
        
        return "\n".join(lines)
    
    def _format_images_metadata(self, images: List[ExtractedImage]) -> str:
        """Format extracted images metadata for LLM."""
        if not images:
            return "No images extracted from source documents."
        
        lines = ["=== EXTRACTED IMAGES ==="]
        
        for i, img in enumerate(images):
            lines.append(f"\nImage {i+1}:")
            source = img.source_section or 'Unknown'
            lines.append(f"  Source: {source}")
            lines.append(f"  Type: {img.image_type}")
            lines.append(f"  Source Page: {img.source_page}")
            lines.append(f"  Relevance: {img.relevance_score:.2f}")
        
        return "\n".join(lines)
    
    def _call_llm_for_ddr(
        self, inspection_text: str, thermal_text: str, images_text: str, conflicts: List[str]
    ) -> str:
        """Call Groq API to generate DDR."""
        
        conflicts_text = "\n".join(f"- {c}" for c in conflicts) if conflicts else "None detected"
        
        user_prompt = DDR_USER_PROMPT_TEMPLATE.format(
            inspection_data=inspection_text,
            thermal_data=thermal_text,
            images_metadata=images_text
        ) + f"\n\nConflicts to consider:\n{conflicts_text}"
        
        # Add to conversation history
        self.conversation_history.append({
            "role": "user",
            "content": user_prompt
        })
        
        # Retry logic for API calls
        for attempt in range(MAX_RETRIES):
            try:
                self.logger.info(f"Calling Groq API (attempt {attempt + 1}/{MAX_RETRIES})")
                
                # Groq API call format
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=TEMPERATURE,
                    max_tokens=MAX_TOKENS,
                    top_p=1,
                    stream=False
                )
                
                assistant_message = response.choices[0].message.content
                
                # Add response to history
                self.conversation_history.append({
                    "role": "assistant",
                    "content": assistant_message
                })
                
                self.logger.info(f"Received response from Groq API ({len(assistant_message)} chars)")
                return assistant_message
            
            except Exception as e:
                if attempt < MAX_RETRIES - 1:
                    wait_time = RETRY_DELAY_SECONDS * (TIMEOUT_MULTIPLIER ** attempt)
                    self.logger.warning(f"API error (attempt {attempt + 1}): {str(e)}. Retrying in {wait_time:.1f}s...")
                    time.sleep(wait_time)
                else:
                    raise
    
    def _parse_ddr_response(self, response_text: str) -> Dict:
        """
        Parse LLM response into DDR structure.
        Response should be JSON with keys: property_issue_summary, area_wise_observations, etc.
        """
        try:
            # Try to extract JSON from response
            # Claude may wrap in markdown code blocks
            if '```json' in response_text:
                json_text = response_text.split('```json')[1].split('```')[0].strip()
            elif '```' in response_text:
                json_text = response_text.split('```')[1].split('```')[0].strip()
            else:
                json_text = response_text
            
            ddr_data = json.loads(json_text)
            
            self.logger.info("Successfully parsed DDR response JSON")
            return ddr_data
        
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse DDR JSON response: {str(e)}")
            self.logger.debug(f"Response text: {response_text[:500]}")
            raise ValueError("LLM did not return valid JSON structure") from e
    
    def _build_ddr_report(
        self,
        ddr_data: Dict,
        conflicts: List[str],
        extracted_images: List[ExtractedImage],
        inspection_data: Dict,
        thermal_data: Dict
    ) -> DDRReport:
        """Build complete DDRReport object from parsed data."""
        
        def create_section(key: str, title: str) -> DDRSection:
            """Create a DDRSection from parsed data."""
            content = ddr_data.get(key, {})
            
            if isinstance(content, str):
                # If LLM returned plain text, wrap it
                return DDRSection(
                    title=title,
                    content=content,
                    is_available=bool(content.strip())
                )
            elif isinstance(content, dict):
                value = content.get('content', '')

                # Ensure value is always a string
                if isinstance(value, str):
                    clean_value = value.strip()
                    is_available = bool(clean_value)
                else:
                    clean_value = str(value)   # convert dict → string
                    is_available = False       # since it's not proper text

                return DDRSection(
                    title=title,
                    content=clean_value,
                    subsections=content.get('subsections'),
                    images=[],  # Will be matched separately
                    is_available=is_available
                )
            else:
                return DDRSection(
                    title=title,
                    content="Data format error",
                    is_available=False
                )
        
        # Create sections
        ddr = DDRReport(
            property_name=inspection_data.get('property_name'),
            inspection_date=inspection_data.get('inspection_date'),
            property_issue_summary=create_section('property_issue_summary', 'Property Issue Summary'),
            area_wise_observations=create_section('area_wise_observations', 'Area-wise Observations'),
            probable_root_cause=create_section('probable_root_cause', 'Probable Root Cause'),
            severity_assessment=create_section('severity_assessment', 'Severity Assessment'),
            recommended_actions=create_section('recommended_actions', 'Recommended Actions'),
            additional_notes=create_section('additional_notes', 'Additional Notes'),
            missing_information=create_section('missing_information', 'Missing or Unclear Information'),
            all_images=extracted_images,
            conflicts_detected=conflicts,
            thermal_data_integration=len(thermal_data.get('raw_text', '')) > 0
        )
        
        return ddr


def generate_ddr(
    inspection_data: Dict,
    thermal_data: Dict,
    extracted_images: List[ExtractedImage] = None
) -> DDRReport:
    """Convenience function to generate DDR."""
    generator = ReportGenerator()
    return generator.generate_ddr(inspection_data, thermal_data, extracted_images)
