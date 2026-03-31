"""
AI DDR Report Agent - Professional Web Interface
A Streamlit application for generating Detailed Diagnostic Reports from inspection and thermal PDFs.
"""

import streamlit as st
import os
import sys
import time
import tempfile
from pathlib import Path
import base64
from typing import Optional, Tuple

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.main import DDRReportAgent
from src.validator import validate_environment
from src.logger import get_logger

# Configure page
st.set_page_config(
    page_title="AI DDR Report Agent",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for professional styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
        padding: 1rem;
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        border-radius: 10px;
    }
    .status-box {
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
        border-left: 4px solid;
    }
    .status-success { border-left-color: #28a745; background-color: #d4edda; }
    .status-info { border-left-color: #17a2b8; background-color: #d1ecf1; }
    .status-warning { border-left-color: #ffc107; background-color: #fff3cd; }
    .status-error { border-left-color: #dc3545; background-color: #f8d7da; }
    .progress-container {
        margin: 1rem 0;
        padding: 1rem;
        background-color: #f8f9fa;
        border-radius: 8px;
    }
    .log-container {
        background-color: #1e1e1e;
        color: #d4d4d4;
        padding: 1rem;
        border-radius: 8px;
        font-family: 'Courier New', monospace;
        font-size: 0.9rem;
        max-height: 400px;
        overflow-y: auto;
    }
    .file-upload-area {
        border: 2px dashed #dee2e6;
        border-radius: 8px;
        padding: 2rem;
        text-align: center;
        background-color: #f8f9fa;
        margin: 1rem 0;
    }
    .metric-card {
        background-color: white;
        padding: 1rem;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

class StreamlitLogger:
    """Custom logger that outputs to Streamlit UI"""

    def __init__(self):
        self.logs = []

    def log(self, message: str, level: str = "INFO"):
        """Log a message with timestamp and level"""
        timestamp = time.strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] {level}: {message}"
        self.logs.append(log_entry)

        # Keep only last 100 logs to prevent memory issues
        if len(self.logs) > 100:
            self.logs = self.logs[-100:]

    def get_logs(self) -> str:
        """Get all logs as formatted string"""
        return "\n".join(self.logs)

    def clear(self):
        """Clear all logs"""
        self.logs = []

# Initialize session state
if 'logger' not in st.session_state:
    st.session_state.logger = StreamlitLogger()
if 'processing' not in st.session_state:
    st.session_state.processing = False
if 'result_pdf' not in st.session_state:
    st.session_state.result_pdf = None
if 'progress' not in st.session_state:
    st.session_state.progress = 0
if 'current_step' not in st.session_state:
    st.session_state.current_step = ""

def create_status_box(message: str, status_type: str = "info"):
    """Create a styled status box"""
    classes = {
        "success": "status-success",
        "info": "status-info",
        "warning": "status-warning",
        "error": "status-error"
    }
    return f'<div class="status-box {classes.get(status_type, "status-info")}">{message}</div>'

def display_pdf_preview(pdf_path: str):
    """Display PDF preview in Streamlit"""
    try:
        with open(pdf_path, "rb") as f:
            pdf_data = f.read()

        base64_pdf = base64.b64encode(pdf_data).decode('utf-8')

        pdf_display = f"""
        <iframe src="data:application/pdf;base64,{base64_pdf}"
                width="100%" height="600px" style="border: none;">
        </iframe>
        """

        st.markdown(pdf_display, unsafe_allow_html=True)

        # Download button
        st.download_button(
            label="📥 Download DDR Report",
            data=pdf_data,
            file_name="DDR_Report.pdf",
            mime="application/pdf",
            key="download_pdf"
        )

    except Exception as e:
        st.error(f"Error displaying PDF: {str(e)}")

def validate_api_key() -> bool:
    """Validate that GROQ_API_KEY is set"""
    api_key = os.getenv('GROQ_API_KEY')
    if not api_key:
        st.error("❌ GROQ_API_KEY environment variable not found. Please set it in your .env file.")
        return False
    return True

def main():
    # Main header
    st.markdown('<div class="main-header">🔍 AI DDR Report Agent</div>', unsafe_allow_html=True)
    st.markdown("**Professional Detailed Diagnostic Report Generation from Inspection & Thermal PDFs**")

    # Sidebar with information
    with st.sidebar:
        st.header("📋 About")
        st.markdown("""
        This AI-powered system automatically:
        - Extracts data from inspection and thermal reports
        - Intelligently merges observations
        - Detects and handles conflicts
        - Generates professional DDR PDFs with embedded images

        **Powered by Groq Llama 3.70B**
        """)

        st.header("🔧 Setup Status")
        if validate_api_key():
            st.success("✅ Groq API Key Configured")
        else:
            st.error("❌ API Key Missing")

        # Environment validation
        try:
            validate_environment()
            st.success("✅ Environment Valid")
        except Exception as e:
            st.error(f"❌ Environment Issue: {str(e)}")

    # Main content area
    col1, col2 = st.columns([1, 1])

    with col1:
        st.header("📤 Upload Documents")

        # File upload sections
        st.subheader("Inspection Report")
        inspection_file = st.file_uploader(
            "Upload inspection PDF",
            type=["pdf"],
            key="inspection",
            help="Upload the inspection report PDF file"
        )

        st.subheader("Thermal Report")
        thermal_file = st.file_uploader(
            "Upload thermal PDF",
            type=["pdf"],
            key="thermal",
            help="Upload the thermal imaging report PDF file"
        )

        # Generate button
        generate_disabled = (
            st.session_state.processing or
            not inspection_file or
            not thermal_file or
            not validate_api_key()
        )

        if st.button(
            "🚀 Generate DDR Report",
            disabled=generate_disabled,
            use_container_width=True
        ):
            # Start processing
            st.session_state.processing = True
            st.session_state.logger.clear()
            st.session_state.progress = 0
            st.session_state.current_step = "Initializing..."

            # Save uploaded files temporarily
            with tempfile.TemporaryDirectory() as temp_dir:
                inspection_path = os.path.join(temp_dir, "inspection.pdf")
                thermal_path = os.path.join(temp_dir, "thermal.pdf")

                with open(inspection_path, "wb") as f:
                    f.write(inspection_file.getbuffer())
                with open(thermal_path, "wb") as f:
                    f.write(thermal_file.getbuffer())

                # Create output directory
                output_dir = os.path.join(os.getcwd(), "output")
                os.makedirs(output_dir, exist_ok=True)

                try:
                    # Run the pipeline with progress updates
                    st.session_state.logger.log("Starting DDR Report Generation", "INFO")

                    # Step 1: Validation
                    st.session_state.progress = 10
                    st.session_state.current_step = "Validating input files..."
                    st.session_state.logger.log("Validating input files", "INFO")

                    # Step 2: Text extraction
                    st.session_state.progress = 20
                    st.session_state.current_step = "Extracting text from PDFs..."
                    st.session_state.logger.log("Extracting text from PDFs", "INFO")

                    # Step 3: Data parsing
                    st.session_state.progress = 40
                    st.session_state.current_step = "Parsing structured data..."
                    st.session_state.logger.log("Parsing structured data", "INFO")

                    # Step 4: Image extraction
                    st.session_state.progress = 50
                    st.session_state.current_step = "Extracting images..."
                    st.session_state.logger.log("Extracting images", "INFO")

                    # Step 5: AI Report Generation
                    st.session_state.progress = 70
                    st.session_state.current_step = "Generating DDR using AI..."
                    st.session_state.logger.log("Generating DDR using Groq AI", "INFO")

                    # Run the actual pipeline
                    agent = DDRReportAgent(output_dir=output_dir)
                    result_pdf, metadata_path = agent.process(inspection_path, thermal_path)

                    # Step 6: PDF Assembly
                    st.session_state.progress = 90
                    st.session_state.current_step = "Assembling final PDF..."
                    st.session_state.logger.log("Assembling final PDF", "INFO")

                    st.session_state.progress = 100
                    st.session_state.current_step = "Complete!"
                    st.session_state.result_pdf = result_pdf
                    st.session_state.logger.log(f"DDR Report generated successfully: {result_pdf}", "SUCCESS")

                except Exception as e:
                    st.session_state.logger.log(f"Error during processing: {str(e)}", "ERROR")
                    st.error(f"Processing failed: {str(e)}")
                finally:
                    st.session_state.processing = False

            st.rerun()

    with col2:
        st.header("📊 Processing Status")

        # Progress bar
        if st.session_state.processing or st.session_state.progress > 0:
            st.progress(st.session_state.progress / 100)
            st.info(f"**Current Step:** {st.session_state.current_step}")

        # Status metrics
        if st.session_state.result_pdf:
            col_a, col_b, col_c = st.columns(3)
            with col_a:
                st.metric("Status", "✅ Complete")
            with col_b:
                st.metric("Files Processed", "2")
            with col_c:
                pdf_size = os.path.getsize(st.session_state.result_pdf) / 1024 if st.session_state.result_pdf else 0
                st.metric("Report Size", ".1f")

        # Logs display
        st.subheader("📝 Processing Logs")
        log_container = st.empty()

        if st.session_state.logger.logs:
            log_content = st.session_state.logger.get_logs()
            log_container.code(log_content, language="text")
        else:
            log_container.info("No logs yet. Upload files and click 'Generate DDR Report' to start.")

    # Results section
    if st.session_state.result_pdf and os.path.exists(st.session_state.result_pdf):
        st.header("📄 Generated DDR Report")

        # Success message
        st.success("✅ DDR Report generated successfully!")

        # PDF preview
        st.subheader("Preview")
        display_pdf_preview(st.session_state.result_pdf)

        # Report summary (placeholder - could be enhanced to show actual summary)
        with st.expander("📊 Report Summary"):
            st.markdown("""
            **Generated Report Details:**
            - **Source Documents:** Inspection + Thermal Reports
            - **AI Model:** Groq Llama 3.70B
            - **Sections:** Property Issue Summary, Area-wise Observations, Probable Root Cause, Severity Assessment, Recommended Actions, Additional Notes, Missing Information
            - **Features:** Intelligent data merging, conflict detection, embedded images
            """)

    # Footer
    st.markdown("---")
    st.markdown("*AI DDR Report Agent - Powered by Groq API | Built with Streamlit*")

if __name__ == "__main__":
    main()