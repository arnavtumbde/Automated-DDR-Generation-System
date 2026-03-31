#!/usr/bin/env python
"""
Quick verification that the DDR Report Agent is properly set up.
Run this to check if all components are working.
"""

import sys
from pathlib import Path

def verify_setup():
    """Verify project setup."""
    print("=" * 70)
    print("DDR Report Agent - Setup Verification")
    print("=" * 70)
    
    checks = {
        "Project root": Path.cwd().exists(),
        "src/ directory": Path("src").exists(),
        "tests/ directory": Path("tests").exists(),
        "data/ directory": Path("data").exists(),
        "output/ directory": Path("output").exists(),
        "config/ directory": Path("config").exists(),
    }
    
    for check_name, result in checks.items():
        status = "✓" if result else "✗"
        print(f"{status} {check_name}")
    
    # Check Python modules
    print("\nPython Modules:")
    modules = [
        ("src.data_models", "Data models"),
        ("src.document_extractor", "Document extraction"),
        ("src.image_extractor", "Image extraction"),
        ("src.logger", "Logging"),
        ("src.validator", "Input validation"),
        ("src.report_generator", "Report generation"),
        ("src.pdf_builder", "PDF building"),
        ("src.main", "Main pipeline"),
    ]
    
    all_ok = True
    for module_name, description in modules:
        try:
            __import__(module_name)
            print(f"  ✓ {description} ({module_name})")
        except ImportError as e:
            print(f"  ✗ {description} ({module_name}): {str(e)}")
            all_ok = False
    
    # Check dependencies
    print("\nDependencies:")
    dependencies = [
        ("groq", "Groq API"),
        ("pdfplumber", "PDF extraction"),
        ("pydantic", "Data validation"),
        ("reportlab", "PDF generation"),
        ("PIL", "Image processing"),
        ("dotenv", "Environment config"),
        ("streamlit", "Web UI"),
    ]
    
    for dep_name, description in dependencies:
        try:
            __import__(dep_name)
            print(f"  ✓ {description}")
        except ImportError:
            print(f"  ✗ {description} - NOT INSTALLED")
            all_ok = False
    
    # Check environment
    print("\nEnvironment:")
    import os
    from dotenv import load_dotenv
    load_dotenv()
    
    api_key = os.getenv('GROQ_API_KEY')
    if api_key and len(api_key) > 10:
        print("  ✓ GROQ_API_KEY configured")
    else:
        print("  ✗ GROQ_API_KEY not configured - Setup .env file with your API key")
        all_ok = False
    
    print("\n" + "=" * 70)
    if all_ok:
        print("✓ Setup verification PASSED")
        print("\nNext steps:")
        print("1. Place sample PDFs in data/ directory:")
        print("   - data/inspection_report.pdf")
        print("   - data/thermal_report.pdf")
        print("\n2. Choose your interface:")
        print("   a) Web UI (Recommended):")
        print("      streamlit run app.py")
        print("   b) Command Line:")
        print("      python src/main.py \\")
        print("        --inspection data/inspection_report.pdf \\")
        print("        --thermal data/thermal_report.pdf \\")
        print("        --output ./output")
        print("\n3. Check output/DDR_*.pdf for the generated report")
    else:
        print("✗ Setup verification FAILED")
        print("Please fix the issues above and try again.")
        print("\nFor help, check README.md in the project root.")
        return 1
    
    print("=" * 70)
    return 0


if __name__ == '__main__':
    sys.exit(verify_setup())
