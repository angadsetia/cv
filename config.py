import os

# ── Paths ──────────────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "reports")
LOG_DIR = os.path.join(BASE_DIR, "logs")

# ── PDF Classifier ─────────────────────────────────────────────────────────────
# Pages with fewer characters than this are treated as scanned
MIN_CHARS_DIGITAL = 100

# ── OCR ────────────────────────────────────────────────────────────────────────
OCR_ENGINE = "paddleocr"          # "paddleocr" | "tesseract"
OCR_LANG = "en"
OCR_USE_GPU = False
TESSERACT_CMD = "/usr/bin/tesseract"   # update for your OS

# ── Table Extraction ───────────────────────────────────────────────────────────
CAMELOT_FLAVOR = "lattice"        # "lattice" | "stream"
# Minimum rows a table must have to be considered a financial statement
MIN_TABLE_ROWS = 4

# ── LLM ────────────────────────────────────────────────────────────────────────
# Swap this path for any GGUF or HuggingFace model ID you prefer
LLM_MODEL_ID = "meta-llama/Meta-Llama-3.1-8B-Instruct"
LLM_USE_4BIT = True               # quantize to 4-bit (needs bitsandbytes)
LLM_USE_GPU = True                # set False to run on CPU via llama.cpp
LLM_MAX_NEW_TOKENS = 1024
LLM_TEMPERATURE = 0.2             # low temp for deterministic extraction
LLM_DEVICE = "auto"

# If True, uses llama.cpp (GGUF) instead of HuggingFace transformers
USE_LLAMACPP = False
LLAMACPP_MODEL_PATH = ""          # e.g. "/models/llama-3.1-8b.Q4_K_M.gguf"

# ── Schema ─────────────────────────────────────────────────────────────────────
# Canonical keys the label normalizer must map every line item to.
# Add/remove keys here; the rest of the pipeline will adapt automatically.

INCOME_STATEMENT_KEYS = [
    "revenue",
    "cost_of_goods_sold",
    "gross_profit",
    "research_and_development",
    "selling_general_administrative",
    "operating_expenses",
    "ebit",
    "interest_expense",
    "interest_income",
    "other_income_expense",
    "ebt",
    "tax_expense",
    "net_income",
    "depreciation_amortization",
    "shares_outstanding_basic",
    "shares_outstanding_diluted",
    "eps_basic",
    "eps_diluted",
]

BALANCE_SHEET_KEYS = [
    "cash_and_equivalents",
    "short_term_investments",
    "accounts_receivable",
    "inventory",
    "other_current_assets",
    "total_current_assets",
    "property_plant_equipment_net",
    "goodwill",
    "intangible_assets",
    "other_non_current_assets",
    "total_assets",
    "accounts_payable",
    "short_term_debt",
    "current_portion_long_term_debt",
    "other_current_liabilities",
    "total_current_liabilities",
    "long_term_debt",
    "deferred_tax_liabilities",
    "other_non_current_liabilities",
    "total_liabilities",
    "common_stock",
    "retained_earnings",
    "accumulated_other_comprehensive_income",
    "shareholders_equity",
    "total_liabilities_and_equity",
]

CASH_FLOW_KEYS = [
    "net_income",
    "depreciation_amortization",
    "stock_based_compensation",
    "changes_in_working_capital",
    "other_operating_activities",
    "operating_cash_flow",
    "capex",
    "acquisitions",
    "purchases_of_investments",
    "proceeds_from_investments",
    "other_investing_activities",
    "investing_cash_flow",
    "debt_issuance",
    "debt_repayment",
    "dividends_paid",
    "share_repurchases",
    "other_financing_activities",
    "financing_cash_flow",
    "net_change_in_cash",
]

# ── Ratio Thresholds (for validator flagging) ──────────────────────────────────
RATIO_FLAG_THRESHOLDS = {
    "current_ratio":      {"warn_below": 1.0,  "warn_above": None},
    "debt_to_equity":     {"warn_below": None, "warn_above": 3.0},
    "interest_coverage":  {"warn_below": 1.5,  "warn_above": None},
    "net_margin":         {"warn_below": 0.0,  "warn_above": None},
    "quick_ratio":        {"warn_below": 0.8,  "warn_above": None},
}

# ── Output ─────────────────────────────────────────────────────────────────────
REPORT_FORMAT = "markdown"        # "markdown" | "json" | "both"
