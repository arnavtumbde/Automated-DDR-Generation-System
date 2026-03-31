"""
Data models for inspection data, thermal data, and DDR report generation.
"""

from typing import List, Optional, Dict, Any
from dataclasses import dataclass, field
from datetime import datetime
from pydantic import BaseModel, Field


class ExtractedImage(BaseModel):
    """Represents an image extracted from a PDF."""
    file_path: str = Field(..., description="Local file path to extracted image")
    source_page: int = Field(..., description="Page number from source PDF")
    source_section: str = Field(default="Unknown", description="Section/area of report image came from")
    image_type: str = Field(default="general", description="Type: thermal, structural, damage, etc.")
    relevance_score: float = Field(default=0.8, ge=0.0, le=1.0, description="Relevance to report (0-1)")
    caption: Optional[str] = Field(default=None, description="Auto-generated or provided image caption")
    extracted_at: datetime = Field(default_factory=datetime.now)


class InspectionData(BaseModel):
    """Extracted structured data from Inspection Report PDF."""
    property_name: Optional[str] = Field(default=None, description="Property identifier")
    address: Optional[str] = Field(default=None, description="Property address")
    inspection_date: Optional[str] = Field(default=None, description="Date inspection was conducted")
    inspector_name: Optional[str] = Field(default=None, description="Name of inspector")
    
    # Core observations
    areas_inspected: List[str] = Field(default_factory=list, description="List of areas/zones inspected")
    observations: Dict[str, List[str]] = Field(
        default_factory=dict,
        description="Area-wise observations: {area_name: [observation1, observation2, ...]}"
    )
    issues_identified: List[str] = Field(default_factory=list, description="List of identified issues")
    issue_descriptions: Dict[str, str] = Field(
        default_factory=dict,
        description="Detailed descriptions: {issue_id: description}"
    )
    
    # Assessment data
    severity_ratings: Dict[str, str] = Field(
        default_factory=dict,
        description="Severity per issue: {issue_id: 'high'/'medium'/'low'}"
    )
    recommendations: List[str] = Field(default_factory=list, description="Prescribed actions")
    
    # Metadata
    raw_text: str = Field(default="", description="Full raw text from PDF")
    extracted_at: datetime = Field(default_factory=datetime.now)
    source_file: Optional[str] = Field(default=None, description="Original PDF filename")


class ThermalData(BaseModel):
    """Extracted structured data from Thermal Report PDF."""
    thermal_image_date: Optional[str] = Field(default=None, description="Date thermal imaging was done")
    equipment_used: Optional[str] = Field(default=None, description="Thermal imaging device model")
    
    # Temperature readings
    temperature_readings: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict,
        description="Temperature data: {location: {temp_c, temp_f, status, notes}}"
    )
    
    # Thermal findings
    thermal_anomalies: List[str] = Field(default_factory=list, description="Identified anomalies")
    anomaly_details: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict,
        description="Anomaly specifics: {anomaly_id: {location, temp_diff, probable_cause}}"
    )
    
    # Analysis
    thermal_observations: Dict[str, List[str]] = Field(
        default_factory=dict,
        description="Area-wise thermal observations: {area: [observation1, ...]}"
    )
    risk_areas: List[str] = Field(default_factory=list, description="High-risk thermal zones")
    
    # Metadata
    raw_text: str = Field(default="", description="Full raw text from PDF")
    extracted_at: datetime = Field(default_factory=datetime.now)
    source_file: Optional[str] = Field(default=None, description="Original PDF filename")


class DDRSection(BaseModel):
    """Represents a section of the DDR report."""
    title: str = Field(..., description="Section title")
    content: str = Field(..., description="Section content")
    subsections: Optional[Dict[str, str]] = Field(default=None, description="Optional subsections")
    images: List[ExtractedImage] = Field(default_factory=list, description="Images for this section")
    is_available: bool = Field(default=True, description="Whether data is available for this section")


class DDRReport(BaseModel):
    """Complete Detailed Diagnostic Report (DDR)."""
    generated_at: datetime = Field(default_factory=datetime.now)
    property_name: Optional[str] = Field(default=None)
    inspection_date: Optional[str] = Field(default=None)
    
    # DDR Sections (7 required sections)
    property_issue_summary: DDRSection = Field(..., description="High-level overview")
    area_wise_observations: DDRSection = Field(..., description="Observations per location")
    probable_root_cause: DDRSection = Field(..., description="Inferred root causes")
    severity_assessment: DDRSection = Field(..., description="Risk levels with reasoning")
    recommended_actions: DDRSection = Field(..., description="Remediation steps")
    additional_notes: DDRSection = Field(..., description="Context and caveats")
    missing_information: DDRSection = Field(..., description="Explicitly marked gaps")
    
    # Metadata
    all_images: List[ExtractedImage] = Field(default_factory=list, description="All extracted images")
    conflicts_detected: List[str] = Field(default_factory=list, description="Contradictions in source data")
    llm_model_used: str = Field(default="llama-3.1-8b-instant")
    thermal_data_integration: bool = Field(default=False, description="Whether thermal data was integrated")
    
    class Config:
        json_schema_extra = {
            "example": {
                "property_issue_summary": {
                    "title": "Property Issue Summary",
                    "content": "The property shows signs of moisture intrusion in the basement..."
                }
            }
        }
