"""
output/formatter.py

Formats the raw ratios dict into human-readable display structures.
Produces both a nested display dict (for reports) and a flat printable
table string (for terminal output).
"""

from utils.logger import get_logger

logger = get_logger(__name__)

# ── Display metadata for each ratio ───────────────────────────────────────────
# Format: ratio_key → (display_name, format_type, description)
# format_type: "pct" = multiply by 100 and show %, "x" = show as "Xx", "days" = "X days", "abs" = raw number

RATIO_DISPLAY = {
    # Liquidity
    "current_ratio":      ("Current ratio",        "x",    "Current assets / current liabilities"),
    "quick_ratio":        ("Quick ratio",           "x",    "(Current assets - inventory) / current liabilities"),
    "cash_ratio":         ("Cash ratio",            "x",    "Cash & equivalents / current liabilities"),

    # Profitability
    "gross_margin":       ("Gross margin",          "pct",  "Gross profit / revenue"),
    "operating_margin":   ("Operating margin",      "pct",  "EBIT / revenue"),
    "net_margin":         ("Net margin",            "pct",  "Net income / revenue"),
    "ebitda":             ("EBITDA",                "abs",  "EBIT + depreciation & amortization"),
    "ebitda_margin":      ("EBITDA margin",         "pct",  "EBITDA / revenue"),
    "roa":                ("Return on assets",      "pct",  "Net income / total assets"),
    "roe":                ("Return on equity",      "pct",  "Net income / shareholders equity"),
    "roic":               ("Return on inv. capital","pct",  "Net income / invested capital"),

    # Leverage
    "total_debt":         ("Total debt",            "abs",  "Short-term + long-term debt"),
    "net_debt":           ("Net debt",              "abs",  "Total debt - cash & equivalents"),
    "debt_to_equity":     ("Debt / equity",         "x",    "Total debt / shareholders equity"),
    "net_debt_to_equity": ("Net debt / equity",     "x",    "Net debt / shareholders equity"),
    "debt_to_assets":     ("Debt / assets",         "pct",  "Total debt / total assets"),
    "equity_multiplier":  ("Equity multiplier",     "x",    "Total assets / shareholders equity"),
    "liabilities_to_equity": ("Liabilities / equity","x",  "Total liabilities / shareholders equity"),
    "interest_coverage":  ("Interest coverage",     "x",    "EBIT / interest expense"),

    # Efficiency
    "asset_turnover":        ("Asset turnover",        "x",    "Revenue / total assets"),
    "receivables_turnover":  ("Receivables turnover",  "x",    "Revenue / accounts receivable"),
    "inventory_turnover":    ("Inventory turnover",    "x",    "COGS / inventory"),
    "payables_turnover":     ("Payables turnover",     "x",    "COGS / accounts payable"),
    "days_sales_outstanding":   ("DSO",    "days", "365 / receivables turnover"),
    "days_inventory_outstanding":("DIO",   "days", "365 / inventory turnover"),
    "days_payable_outstanding":  ("DPO",   "days", "365 / payables turnover"),
    "cash_conversion_cycle":    ("Cash conversion cycle", "days", "DSO + DIO - DPO"),

    # Cash Flow
    "operating_cash_flow":       ("Operating cash flow",   "abs",  "Cash from operations"),
    "free_cash_flow":             ("Free cash flow",        "abs",  "OCF - capex"),
    "ocf_to_revenue":             ("OCF / revenue",         "pct",  "Operating cash flow / revenue"),
    "ocf_to_net_income":          ("OCF / net income",      "x",    "Cash earnings quality"),
    "fcf_margin":                 ("FCF margin",            "pct",  "Free cash flow / revenue"),
    "fcf_to_net_income":          ("FCF / net income",      "x",    "FCF earnings quality"),
    "ocf_to_liabilities":         ("OCF / total liabilities","pct", "Cash flow solvency ratio"),
    "ocf_to_current_liabilities": ("OCF / current liab.",  "pct",  "Short-term cash coverage"),
    "capex_to_revenue":           ("Capex / revenue",       "pct",  "Capital intensity"),
    "debt_service_coverage":      ("Debt service coverage", "x",    "OCF / (interest + principal)"),
}

CATEGORY_LABELS = {
    "liquidity":     "Liquidity",
    "profitability": "Profitability",
    "leverage":      "Leverage & solvency",
    "efficiency":    "Efficiency",
    "cash_flow":     "Cash flow quality",
}


def format_ratios(ratios: dict) -> dict:
    """
    Returns a formatted display dict:
    {
        "Liquidity": [
            {"name": "Current ratio", "value": "2.14x", "description": "...", "raw": 2.14},
            ...
        ],
        ...
    }
    """
    display = {}

    for category_key, group in ratios.items():
        category_label = CATEGORY_LABELS.get(category_key, category_key.title())
        rows = []

        for ratio_key, raw_value in group.items():
            meta = RATIO_DISPLAY.get(ratio_key)
            if meta is None:
                # Unknown ratio — display it generically
                name = ratio_key.replace("_", " ").title()
                fmt = "x"
                description = ""
            else:
                name, fmt, description = meta

            formatted_value = _format_value(raw_value, fmt)

            rows.append({
                "key":         ratio_key,
                "name":        name,
                "value":       formatted_value,
                "raw":         raw_value,
                "description": description,
                "missing":     raw_value is None,
            })

        display[category_label] = rows

    return display


def format_ratios_as_table(formatted_ratios: dict) -> str:
    """
    Produces a plain-text table for terminal output or inclusion in
    a markdown report. Column widths adjust to content.
    """
    lines = []
    col_name  = 30
    col_value = 12
    col_desc  = 45

    separator = f"{'─' * col_name}┼{'─' * col_value}┼{'─' * col_desc}"

    for category, rows in formatted_ratios.items():
        lines.append(f"\n{'━' * (col_name + col_value + col_desc + 2)}")
        lines.append(f"  {category.upper()}")
        lines.append(f"{'━' * (col_name + col_value + col_desc + 2)}")
        lines.append(
            f"{'Metric':<{col_name}}│{'Value':>{col_value}}│{'Description':<{col_desc}}"
        )
        lines.append(separator)

        for row in rows:
            name  = row["name"][:col_name - 1].ljust(col_name)
            value = row["value"].rjust(col_value)
            desc  = row["description"][:col_desc - 1].ljust(col_desc)
            lines.append(f"{name}│{value}│{desc}")

    return "\n".join(lines)


def _format_value(value, fmt: str) -> str:
    if value is None:
        return "N/A"

    try:
        v = float(value)
    except (TypeError, ValueError):
        return str(value)

    if fmt == "pct":
        return f"{v * 100:.1f}%"
    elif fmt == "x":
        return f"{v:.2f}x"
    elif fmt == "days":
        return f"{v:.1f} days"
    elif fmt == "abs":
        # Format large absolute numbers with comma separators
        if abs(v) >= 1_000_000:
            return f"{v / 1_000_000:,.1f}M"
        elif abs(v) >= 1_000:
            return f"{v / 1_000:,.1f}K"
        else:
            return f"{v:,.1f}"
    else:
        return f"{v:.2f}"
