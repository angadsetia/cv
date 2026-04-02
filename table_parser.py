"""
table_parser.py

Takes raw tables (list of list of str) from the extractors and produces
clean, structured tables ready for label normalization.

Responsibilities:
- Detect header rows (period columns like 2023, 2022, Q3 2024)
- Strip footnote markers from numbers
- Convert parenthetical negatives: (1,234) → -1234
- Remove thousands separators
- Identify which rows are line items vs. section headers
- Handle multi-period columns correctly
"""

import re
from utils.logger import get_logger
from utils.numeric_cleaner import clean_numeric

logger = get_logger(__name__)

# Regex patterns
YEAR_PATTERN = re.compile(r"\b(19|20)\d{2}\b")
QUARTER_PATTERN = re.compile(r"\bQ[1-4]\s*(19|20)\d{2}\b", re.IGNORECASE)
PERIOD_KEYWORDS = re.compile(
    r"\b(year|quarter|ended|ending|fiscal|fy|ytd|q[1-4]|jan|feb|mar|apr|may|jun|"
    r"jul|aug|sep|oct|nov|dec|january|february|march|april|june|july|august|"
    r"september|october|november|december)\b",
    re.IGNORECASE,
)


def parse_raw_tables(raw_tables: list[list[list[str]]]) -> list[dict]:
    """
    Processes a list of raw extracted tables.
    Returns a list of parsed table dicts, each with:
    {
        "headers": ["Label", "2023", "2022", "2021"],
        "periods": ["2023", "2022", "2021"],
        "rows": [
            {"label": "Revenue", "values": {"2023": 45213.0, "2022": 39881.0, ...}},
            ...
        ],
        "raw_row_count": int,
    }
    """
    parsed = []
    for i, table in enumerate(raw_tables):
        logger.debug(f"Parsing table {i+1} ({len(table)} rows)...")
        result = _parse_single_table(table)
        if result and result["rows"]:
            parsed.append(result)
            logger.debug(f"  → {len(result['rows'])} data rows, periods: {result['periods']}")
        else:
            logger.debug(f"  → Skipped (no usable data rows)")

    logger.info(f"Parsed {len(parsed)} usable table(s) from {len(raw_tables)} extracted")
    return parsed


def _parse_single_table(table: list[list[str]]) -> dict | None:
    if not table:
        return None

    # Find the header row (contains period/year identifiers)
    header_row_idx = _find_header_row(table)

    if header_row_idx is None:
        logger.debug("  No header row found in table")
        # Treat as a label-only table (section headers, footnotes) — skip
        return None

    headers = table[header_row_idx]
    periods = _extract_periods(headers)

    if not periods:
        logger.debug("  No period columns detected in header")
        return None

    # Map column index → period string
    col_to_period = {}
    for col_idx, cell in enumerate(headers):
        for period in periods:
            if period in cell.replace(",", "").replace(" ", ""):
                col_to_period[col_idx] = period
                break

    # Label column is assumed to be the leftmost column (index 0)
    label_col = 0

    rows = []
    for row in table[header_row_idx + 1:]:
        if not row or len(row) < 2:
            continue

        label = str(row[label_col]).strip()

        # Skip blank labels, pure separator rows, page numbers
        if not label or _is_separator_row(row) or _is_page_number(label):
            continue

        values = {}
        for col_idx, period in col_to_period.items():
            if col_idx < len(row):
                raw_val = str(row[col_idx]).strip()
                values[period] = clean_numeric(raw_val)

        # Only include rows that have at least one non-None value
        if any(v is not None for v in values.values()):
            rows.append({
                "label": _clean_label(label),
                "values": values,
                "is_subtotal": _is_subtotal_row(label),
            })

    return {
        "headers": headers,
        "periods": periods,
        "rows": rows,
        "raw_row_count": len(table),
    }


def _find_header_row(table: list[list[str]]) -> int | None:
    """
    Searches the first 5 rows for the one most likely to be the column header.
    Heuristic: the row with the most year/period matches wins.
    """
    best_idx = None
    best_score = 0

    for i, row in enumerate(table[:5]):
        score = 0
        for cell in row:
            cell_str = str(cell)
            if YEAR_PATTERN.search(cell_str):
                score += 2
            if QUARTER_PATTERN.search(cell_str):
                score += 2
            if PERIOD_KEYWORDS.search(cell_str):
                score += 1

        if score > best_score:
            best_score = score
            best_idx = i

    return best_idx if best_score > 0 else None


def _extract_periods(header_row: list[str]) -> list[str]:
    """
    Extracts period identifiers (years, quarters) from a header row.
    Returns them in the order they appear (left to right).
    """
    periods = []
    seen = set()

    for cell in header_row:
        cell_str = str(cell).strip()

        # Try quarter first (e.g. Q3 2024)
        q_match = QUARTER_PATTERN.search(cell_str)
        if q_match:
            period = q_match.group().upper().replace(" ", "")
            if period not in seen:
                periods.append(period)
                seen.add(period)
            continue

        # Then plain year
        y_match = YEAR_PATTERN.search(cell_str)
        if y_match:
            period = y_match.group()
            if period not in seen:
                periods.append(period)
                seen.add(period)

    return periods


def _clean_label(label: str) -> str:
    """
    Cleans a line item label:
    - Removes leading/trailing whitespace
    - Removes footnote superscripts (e.g. "Revenue¹" → "Revenue")
    - Collapses multiple spaces
    """
    # Remove superscript footnote markers (unicode or ascii)
    label = re.sub(r"[¹²³⁴⁵⁶⁷⁸⁹⁰]+$", "", label)
    label = re.sub(r"\s*\(\d+\)\s*$", "", label)  # trailing (1), (2)
    label = re.sub(r"\s+", " ", label)
    return label.strip()


def _is_separator_row(row: list[str]) -> bool:
    """Returns True if the row appears to be a visual separator (dashes, etc.)"""
    non_empty = [c for c in row if str(c).strip()]
    if not non_empty:
        return True
    separator_chars = set("-–—=_")
    all_separator = all(
        all(ch in separator_chars for ch in str(c).replace(" ", ""))
        for c in non_empty
    )
    return all_separator


def _is_page_number(label: str) -> bool:
    """Returns True if the label is just a page number."""
    return bool(re.match(r"^\d{1,3}$", label.strip()))


def _is_subtotal_row(label: str) -> bool:
    """
    Heuristic: rows labelled with 'Total', 'Net', 'Subtotal' are subtotals.
    Used downstream to prefer subtotal rows when multiple candidates exist
    for a schema key.
    """
    keywords = ("total", "net", "subtotal", "gross")
    return any(kw in label.lower() for kw in keywords)
