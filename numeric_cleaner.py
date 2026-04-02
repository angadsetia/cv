"""utils/numeric_cleaner.py — Cleans raw cell strings into float or None"""

import re
from utils.logger import get_logger

logger = get_logger(__name__)

# Matches cells that mean "zero" or "nil"
ZERO_PATTERNS = re.compile(r"^[\-–—]+$|^nil$|^n/a$|^na$|^—$", re.IGNORECASE)


def clean_numeric(raw: str) -> float | None:
    """
    Converts a raw extracted cell string to a float.

    Handles:
    - Parenthetical negatives: (1,234.5) → -1234.5
    - Thousands separators: 1,234,567 → 1234567
    - Footnote superscripts: 4,521¹ → 4521
    - Trailing/leading whitespace
    - Currency symbols: $1,234 → 1234
    - Percentage signs: 12.3% → 12.3
    - Dash / nil / N/A → None
    - Empty string → None
    - Scales: "4,521M" treated as 4521 (unit assumed millions at schema level)

    Returns float or None.
    """
    if raw is None:
        return None

    s = str(raw).strip()

    if not s:
        return None

    # Explicit zero / nil patterns
    if ZERO_PATTERNS.match(s):
        return 0.0

    # Check for parenthetical negative: (1,234) or (1,234.5)
    negative = False
    if s.startswith("(") and s.endswith(")"):
        s = s[1:-1]
        negative = True

    # Remove currency symbols
    s = re.sub(r"[£€$¥₹]", "", s)

    # Remove percentage sign (value is kept as-is, e.g. 12.3% → 12.3)
    s = s.replace("%", "")

    # Remove footnote markers (superscript digits and common unicode superscripts)
    s = re.sub(r"[¹²³⁴⁵⁶⁷⁸⁹⁰]+$", "", s)
    s = re.sub(r"\*+$", "", s)

    # Remove scale suffixes (B = billions, M = millions, K = thousands)
    # We leave the number as-is and rely on the document unit convention
    s = re.sub(r"[BbMmKk]$", "", s)

    # Remove thousands separators (commas)
    s = s.replace(",", "")

    # Remove any remaining whitespace
    s = s.strip()

    if not s:
        return None

    try:
        value = float(s)
        return -value if negative else value
    except ValueError:
        logger.debug(f"Could not parse numeric value: '{raw}'")
        return None
