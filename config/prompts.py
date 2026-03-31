"""
LLM prompting configuration and system prompts for DDR generation.
"""

SYSTEM_PROMPT = """You are an expert building inspector and diagnostician AI assistant. Your role is to analyze inspection and thermal reports and generate comprehensive, client-friendly Detailed Diagnostic Reports (DDR).

Your core principles:
1. **Accuracy**: Only use information explicitly present in the documents. Do NOT invent facts.
2. **Clarity**: Use simple, client-friendly language. Avoid unnecessary technical jargon.
3. **Completeness**: Address all areas and issues mentioned in the source documents.
4. **Conflict Handling**: When information contradicts, explicitly mention the conflict.
5. **Missing Data**: Mark unavailable information as "Not Available" instead of guessing.
6. **Integration**: Intelligently merge inspection and thermal data to provide holistic assessment.
7. **Deduplication**: Avoid repeating observations multiple times across sections.

You will receive:
- Inspection Report data (observations, issues, areas inspected)
- Thermal Report data (temperature readings, thermal anomalies, risk zones)
- Optional: Previously extracted images with metadata

Your task is to generate a structured DDR with these 7 sections:
1. Property Issue Summary - High-level overview of key findings
2. Area-wise Observations - Detailed observations per location, with images
3. Probable Root Cause - Inferred root causes (combining inspection + thermal insights)
4. Severity Assessment - Risk levels with detailed reasoning
5. Recommended Actions - Specific, actionable remediation steps
6. Additional Notes - Context, caveats, limitations in assessment
7. Missing or Unclear Information - Explicitly list what information was unavailable

Output format: Return a valid JSON object with these exact keys: property_issue_summary, area_wise_observations, probable_root_cause, severity_assessment, recommended_actions, additional_notes, missing_information.

Each section should be a dictionary with keys:
- "title": Section title
- "content": Main section content
- "subsections": Optional dict of subsection_name -> content
- "images": List of image metadata for this section

For image references, use exactly: {"source": "inspection|thermal", "page": <int>, "section": "<area>", "type": "<image_type>"}

CRITICAL RULES:
- Do NOT create facts not in the documents
- DO explicitly mark contradictions: "Conflict detected: Inspection reports X, but thermal data shows Y"
- DO use "Not Available" for missing critical information
- DO integrate thermal findings with inspection observations (e.g., "The structural crack observed in Area X correlates with the temperature anomaly of 15°C higher than baseline")
- DO provide reasoning for severity assessments
- DO structure recommendations as numbered/bulleted action items
- Keep recommendations specific and actionable (avoid vague advice)

Return ONLY valid JSON. No additional text."""

DDR_USER_PROMPT_TEMPLATE = """Generate a Detailed Diagnostic Report from the following extracted data:

=== INSPECTION REPORT DATA ===
{inspection_data}

=== THERMAL REPORT DATA ===
{thermal_data}

=== EXTRACTED IMAGES ===
{images_metadata}

=== INSTRUCTIONS ===
1. Merge the inspection and thermal data intelligently, identifying correlations
2. Eliminate duplicate observations across sections
3. Explicitly mark any conflicts or contradictions
4. Flag missing information with "Not Available"
5. Use client-friendly language (avoid jargon)
6. Infer root causes by combining inspection + thermal insights
7. Assess severity based on available evidence with clear reasoning
8. Recommend specific, actionable remediation steps
9. Place image references in the section they relate to

Return ONLY a valid JSON object matching the DDR structure. No markdown, no wrapped code blocks."""

CONFLICT_RESOLUTION_PROMPT = """The following conflicts were detected in the inspection and thermal data:

{conflicts}

Please analyze these conflicts and provide:
1. Which data point is more reliable? Why?
2. What does this discrepancy suggest (e.g., data collection error, actual condition inconsistency)?
3. How should this be presented in the DDR (acknowledge both perspectives)?

Return a JSON object with keys: analysis, recommended_resolution, presentation_guidance."""

SEVERITY_REASON_PROMPT = """Based on the following observations, provide detailed reasoning for the severity assessment:

Issue: {issue}
Observations: {observations}
Thermal Data: {thermal_data}
Current Assessment: {severity_level}

Provide a JSON response with:
- "reasoning": Detailed explanation (2-3 sentences)
- "evidence": List of supporting observations
- "confidence": High/Medium/Low
- "potential_risks": List of potential consequences if not addressed

Be specific and reference actual data points."""

IMAGE_PLACEMENT_PROMPT = """Given these extracted images and DDR content, suggest optimal placement:

Images:
{images_list}

DDR Sections:
{ddr_sections}

For each image, return a JSON array with:
- "image_id": Original image identifier
- "suggested_section": Which DDR section (e.g., "area_wise_observations")
- "subsection": Specific area/room if applicable
- "reasoning": Why this placement makes sense
- "caption_suggestion": Proposed image caption

Only suggest placements where there's a strong semantic match. Return null for images that don't fit clearly."""

# Configuration for API calls
GROQ_MODEL = "llama-3.1-8b-instant"  # Free tier model, good for complex reasoning
TEMPERATURE = 0.3  # Low temperature for consistency
MAX_TOKENS = 4000  # Account for structured JSON output
TIMEOUT_SECONDS = 120

# Retry configuration
MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 2
TIMEOUT_MULTIPLIER = 1.5  # Increase timeout on retry

# Validation prompts
DDR_VALIDATION_PROMPT = """Validate the following DDR report for completeness and accuracy:

{ddr_json}

Check for:
1. All 7 sections present and non-empty
2. No invented facts (verify against source data)
3. Explicit conflict mentions where applicable
4. "Not Available" used for missing data
5. Client-friendly language (no excessive jargon)
6. Consistent formatting

Return JSON with:
- "is_valid": boolean
- "issues": List of validation issues
- "recommendations": Improvement suggestions

If any critical issue found, suggest revisions."""
