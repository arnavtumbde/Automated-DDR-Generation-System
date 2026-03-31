# Tests
Tests for DDR Report Agent components and pipeline.

Run all tests:
```bash
pytest tests/ -v
```

Run specific test suite:
```bash
pytest tests/test_extractors.py -v
pytest tests/test_pipeline.py -v
pytest tests/test_pdf_builder.py -v
```

## Test Coverage

### test_extractors.py
- PDF document extraction validation
- Image extraction from PDFs
- Input file validation

### test_pipeline.py
- End-to-end pipeline integration
- Data extraction validation
- Environment configuration checks

### test_pdf_builder.py
- PDF report generation
- Section creation and formatting
- Image embedding

Note: Full pipeline tests require actual PDF sample files and Anthropic API key configured in .env
