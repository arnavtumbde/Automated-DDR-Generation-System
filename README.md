# DDR Report Agent - AI-Powered Inspection Report Generator

## Objective

Automatically generates a **Detailed Diagnostic Report (DDR)** from raw site inspection documents by combining technical inspection data with thermal analysis. The system intelligently merges observations, identifies conflicts, extracts images, and produces a professional client-ready PDF report.

## Features

✅ **Dynamic PDF Processing** — Accepts any Inspection and Thermal Report PDFs  
✅ **Intelligent Data Merging** — Uses Claude AI to combine and deduplicate observations  
✅ **Image Extraction & Placement** — Automatically embeds relevant images in the DDR  
✅ **Conflict Detection** — Explicitly marks contradictory information  
✅ **Missing Data Handling** — Flags incomplete information with "Not Available"  
✅ **Professional PDF Output** — Client-ready formatting with structured sections  
✅ **Generalizable** — Works with various inspection report formats  

## DDR Output Structure

The generated report contains:

1. **Property Issue Summary** — Overview of findings
2. **Area-wise Observations** — Detailed observations by location with images
3. **Probable Root Cause** — AI-inferred root causes
4. **Severity Assessment** — Risk levels with reasoning
5. **Recommended Actions** — Specific remediation steps
6. **Additional Notes** — Context and caveats
7. **Missing or Unclear Information** — Explicitly noted gaps

## Tech Stack

- **Python 3.9+**
- **Groq API (Free Tier)** — Intelligent text analysis and merging using Llama 3.70B
- **pdfplumber** — PDF text and image extraction
- **reportlab** — Professional PDF generation
- **Pydantic** — Data validation and modeling

## Installation

### 1. Clone Repository

```bash
git clone <repo-url>
cd "Project - AI - DDR Report Agent"
```

### 2. Create and Activate Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API Key

```bash
# Create .env file from template
cp .env.example .env

# Edit .env and add your Groq API key
# GROQ_API_KEY=gsk_your_key_here
```

Get free API key: https://console.groq.com/

## Quick Start

### Option 1: Web Interface (Recommended)

**Easy Launch (Windows):**
```bash
# Double-click this file to launch the web UI
launch_ui.bat
```

**Manual Launch:**
```bash
# 1. Activate environment
venv\Scripts\activate

# 2. Launch web UI
streamlit run app.py
```

Then open your browser to `http://localhost:8501` and upload your PDFs!

### Option 2: Command Line

```bash
# 1. Activate environment
venv\Scripts\activate

# 2. Run pipeline
python src/main.py \
  --inspection data/inspection_report.pdf \
  --thermal data/thermal_report.pdf \
  --output ./output
```

## Web Interface (Recommended)

For a professional, interactive experience with real-time progress tracking and PDF preview:

### Launch Web UI

```bash
streamlit run app.py
```

### Features

- **📤 Drag & Drop Upload** — Upload inspection and thermal PDFs directly
- **📊 Real-time Progress** — Watch the AI processing pipeline in action
- **📝 Live Logs** — See detailed processing logs as they happen
- **📄 PDF Preview** — View generated report directly in browser
- **📥 One-click Download** — Download the final DDR PDF
- **🎯 Professional UI** — Clean, modern interface for client presentations

### Web UI Workflow

1. **Upload Documents** — Drag and drop or browse for inspection and thermal PDFs
2. **Monitor Progress** — Watch real-time status updates and logs
3. **Review Results** — Preview the generated DDR PDF
4. **Download Report** — Save the professional PDF report

The web interface provides the same powerful AI capabilities as the command line but with a user-friendly experience perfect for demonstrations and client interactions.

## Architecture

```
┌─────────────────────────────────────┐
│  Input: Inspection & Thermal PDFs   │
└──────────────┬──────────────────────┘
               ↓
┌─────────────────────────────────────┐
│  PDF Extraction & Image Extraction  │
│  (document_extractor.py)            │
└──────────────┬──────────────────────┘
               ↓
┌─────────────────────────────────────┐
│  Data Structuring & Validation      │
│  (data_models.py)                   │
└──────────────┬──────────────────────┘
               ↓
┌─────────────────────────────────────┐
│  LLM Report Generation              │
│  (report_generator.py)              │
│  - Merge observations               │
│  - Detect conflicts                 │
│  - Infer root causes                │
│  - Assess severity                  │
└──────────────┬──────────────────────┘
               ↓
┌─────────────────────────────────────┐
│  PDF Report Assembly                │
│  (pdf_builder.py)                   │
│  - Embed images                     │
│  - Format sections                  │
│  - Professional styling             │
└──────────────┬──────────────────────┘
               ↓
┌─────────────────────────────────────┐
│  Output: Professional DDR PDF       │
└─────────────────────────────────────┘
```

## Project Structure

```
.
├── src/
│   ├── __init__.py
│   ├── main.py                 # Main pipeline orchestrator
│   ├── document_extractor.py   # PDF text extraction
│   ├── image_extractor.py      # PDF image extraction
│   ├── data_models.py          # Pydantic data structures
│   ├── report_generator.py     # Claude API integration
│   ├── pdf_builder.py          # PDF report assembly
│   ├── validator.py            # Input validation
│   └── logger.py               # Logging configuration
├── data/                       # Input PDFs (inspection & thermal)
├── output/                     # Generated DDR PDFs
├── tests/
│   ├── test_extractors.py
│   ├── test_pipeline.py
│   └── test_pdf_builder.py
├── config/
│   └── prompts.py              # LLM prompting configuration
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variables template
└── README.md                   # This file
```

## Key Design Decisions

### Why Groq API?
- **Free tier available** — No cost for basic usage
- Superior reasoning for merging, conflict detection, and root cause analysis
- Handles ambiguous/conflicting data gracefully
- Excellent instruction-following for structured output

### Why Python?
- Rich PDF processing libraries (pdfplumber, reportlab)
- Fast development and iterative refinement
- Easy integration with AI APIs

### Dynamic PDF Upload
- System accepts any matching inspection/thermal PDFs at runtime
- No hardcoded sample paths — fully generalizable
- Validates document structure before processing

### Image Extraction & Embedding
- Images extracted directly from PDFs with metadata tagging
- Semantically matched to relevant observations
- Falls back to "Image Not Available" if missing
- Improves client clarity and provides visual evidence

### Modular Architecture
- Each component independently testable
- Easy to swap LLM providers or PDF libraries
- Clear separation of concerns

## Limitations

1. **PDF Layout Variations** — System assumes standard inspection report formats; highly custom layouts may require adjustment
2. **LLM Hallucination Risk** — Claude may occasionally infer details not explicitly in documents; mitigation: explicit "Not Available" prompting
3. **Image Extraction Edge Cases** — Encoded or scanned images may not extract properly; system flags with "Image Not Available"
4. **Token Limits** — Very large inspection reports (>15k tokens) may be truncated; consider chunking for future versions
5. **Conflict Resolution** — Conflicts are explicitly marked but not auto-resolved; requires domain expertise

## Future Improvements

1. **Vision-Based Image Analysis** — Use Claude Vision or GPT-4V to auto-tag and contextualize extracted images
2. **Human-in-the-Loop** — Add review interface for experts to validate/edit AI-generated DDR
3. **Fine-tuning** — Train custom model on domain-specific inspection patterns
4. **Multi-Document Support** — Extend to handle 10+ interdependent reports
5. **Severity Classification** — Use ML model trained on historical severity assessments
6. **Report Templates** — Support multiple output formats (PDF, Word, HTML)
7. **Batch Processing** — Process multiple inspection/thermal pairs in parallel

## Testing

### Run All Tests
```bash
pytest tests/ -v
```

### Run Specific Test Suite
```bash
pytest tests/test_extractors.py -v
pytest tests/test_pipeline.py -v
```

### Run with Coverage
```bash
pytest tests/ --cov=src --cov-report=html
```

## Deployment Options

### Local CLI
```bash
python src/main.py --inspection <path> --thermal <path> --output <dir>
```

### Docker (Future)
```bash
docker build -t ddr-agent .
docker run -e ANTHROPIC_API_KEY=xxx -v $(pwd)/data:/app/data ddr-agent
```

### Web App (Future)
- FastAPI backend with async PDF processing
- React frontend for upload and report viewing
- Real-time progress updates via WebSockets

## Troubleshooting

### "Anthropic API Key not found"
- Ensure `.env` file exists and contains `ANTHROPIC_API_KEY`
- Run: `cp .env.example .env` and add your key

### "PDF parse error"
- Verify PDF is not corrupted
- Check file size < 50MB
- Try with a different PDF reader

### "No text extracted from PDF"
- PDF may be scanned image-only; requires OCR (future feature)
- Try opening PDF in Adobe Reader to verify content

### "Images not embedded in output"
- Check if PDF contains extractable images
- Review logs for extraction errors
- System will mark with "Image Not Available"
### "Groq API rate limit"
- Free tier has usage limits; wait before rerunning
- Consider upgrading to paid tier if needed
- System auto-retries; check logs for details
## Contributing

For enhancements, please:
1. Create a feature branch
2. Add tests for new functionality
3. Ensure all tests pass
4. Submit PR with clear description

## License

[Specify License]

## Contact

For questions or issues, please open a GitHub issue.

---

**Built with ❤️ for reliable AI-powered report generation**
