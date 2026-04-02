# Financial Statement Analyzer

An open-source AI agent that ingests PDF financial statements (balance sheet,
P&L, cash flow), extracts structured data, calculates financial ratios, and
generates a written analytical commentary — all locally, with no paid API calls.

---

## Architecture

```
PDF → classify → extract tables → normalize labels (LLM) → build schema
    → calculate ratios (pure Python) → generate narrative (LLM) → report
```

The LLM is used for exactly two tasks: mapping company-specific line item
labels to canonical schema keys, and generating the written commentary.
All ratio arithmetic is deterministic Python — the LLM never does math.

---

## Installation

### 1. Clone and set up environment

```bash
git clone <your-repo>
cd financial_analyzer
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Install PyTorch with the right CUDA version

Visit https://pytorch.org/get-started/locally/ and pick the command for your
system. Example for CUDA 12.1:

```bash
pip install torch --index-url https://download.pytorch.org/whl/cu121
```

For CPU-only:
```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

### 3. Install Tesseract (optional, for OCR fallback)

- macOS: `brew install tesseract`
- Ubuntu: `sudo apt install tesseract-ocr`
- Windows: Download installer from https://github.com/UB-Mannheim/tesseract/wiki

Update `TESSERACT_CMD` in `config.py` to match your installation path.

---

## Configuration

All settings live in `config.py`. Key options:

| Setting | Default | Description |
|---------|---------|-------------|
| `LLM_MODEL_ID` | `meta-llama/Meta-Llama-3.1-8B-Instruct` | HuggingFace model ID |
| `LLM_USE_4BIT` | `True` | 4-bit quantization (needs bitsandbytes + CUDA) |
| `USE_LLAMACPP` | `False` | Use llama.cpp (GGUF) instead of HuggingFace |
| `OCR_ENGINE` | `paddleocr` | `paddleocr` or `tesseract` |
| `REPORT_FORMAT` | `markdown` | `markdown`, `json`, or `both` |

### Using a FinGPT model

```python
# config.py
LLM_MODEL_ID = "FinGPT/fingpt-mt_llama2-7b_lora"
# Also install: pip install peft
```

### Using llama.cpp (CPU, no GPU required)

```python
# config.py
USE_LLAMACPP = True
LLAMACPP_MODEL_PATH = "/path/to/Meta-Llama-3.1-8B-Instruct.Q4_K_M.gguf"
```

Download GGUF models from https://huggingface.co/bartowski

---

## Usage

```bash
# Basic usage
python main.py --pdf apple_10k_2023.pdf

# With company name and period specified
python main.py --pdf report.pdf --company "Apple Inc." --period "FY2023"

# Skip LLM narrative (ratios only, much faster)
python main.py --pdf report.pdf --no-narrative

# Custom output directory
python main.py --pdf report.pdf --output ./my_reports
```

Reports are saved to `./reports/` by default.

---

## Running Tests

```bash
# All tests
pytest tests/ -v

# With coverage
pytest tests/ -v --cov=. --cov-report=term-missing

# Specific test file
pytest tests/test_ratios.py -v
```

The ratio tests (`test_ratios.py`) run with no external dependencies — they
use hardcoded fixture data and verify exact arithmetic. Run these first.

The ingestion tests (`test_ingestion.py`) require sample PDFs in
`tests/sample_pdfs/`. Add your own test PDFs there.

---

## Project Structure

```
financial_analyzer/
├── main.py                    # Pipeline orchestrator
├── config.py                  # All configuration
├── ingestion/
│   ├── pdf_classifier.py      # Digital vs scanned detection
│   ├── digital_extractor.py   # pdfplumber + camelot
│   └── ocr_extractor.py       # PaddleOCR / Tesseract
├── parsing/
│   ├── table_parser.py        # Raw table → structured rows
│   ├── label_normalizer.py    # Rule-based + LLM label mapping
│   └── schema_builder.py      # Assembles BS / IS / CF dicts
├── ratios/
│   ├── liquidity.py
│   ├── profitability.py
│   ├── leverage.py
│   ├── efficiency.py
│   ├── cashflow.py
│   └── calculator.py          # Orchestrates all ratio modules
├── llm/
│   ├── model_loader.py        # Loads model once, exposes run_inference()
│   ├── prompts.py             # All prompt templates
│   └── narrative_generator.py
├── output/
│   ├── formatter.py           # Ratios → display-ready dicts
│   └── report_writer.py       # Writes markdown / JSON reports
├── utils/
│   ├── numeric_cleaner.py     # Parses raw cell strings to float
│   ├── logger.py              # Centralised logging
│   └── validators.py          # Schema and ratio sanity checks
└── tests/
    ├── test_ingestion.py
    ├── test_ratios.py
    └── test_parsing.py
```

---

## Supported Ratios

**Liquidity:** Current ratio, quick ratio, cash ratio

**Profitability:** Gross margin, operating margin, net margin, EBITDA, EBITDA margin, ROA, ROE, ROIC

**Leverage:** Total debt, net debt, debt/equity, net debt/equity, debt/assets, equity multiplier, interest coverage, debt service coverage

**Efficiency:** Asset turnover, receivables turnover, inventory turnover, payables turnover, DSO, DIO, DPO, cash conversion cycle

**Cash flow:** Operating cash flow, free cash flow, OCF/revenue, OCF/net income, FCF margin, FCF/net income, capex/revenue

---

## Common Issues

**`bitsandbytes` not working on Windows:** 4-bit quantization requires Linux/WSL2 with CUDA. Use `LLM_USE_4BIT = False` on Windows, or switch to llama.cpp.

**PaddleOCR slow on first run:** It downloads model weights (~500MB) on first use. Subsequent runs use the cache.

**Tables not extracting correctly:** Try switching `CAMELOT_FLAVOR` from `"lattice"` to `"stream"` in `config.py`. Stream mode works better for PDFs without visible grid lines.

**Low ratio coverage (many N/A):** This usually means label normalization failed for critical fields. Check `logs/financial_analyzer.log` for unmatched labels and add them to `RULE_BASED_MAP` in `label_normalizer.py`.
