"""utils/validators.py — Schema and ratio validation"""

from utils.logger import get_logger
import config

logger = get_logger(__name__)

# Critical fields — if any of these are missing, the analysis is unreliable
CRITICAL_IS_FIELDS = ["revenue", "net_income", "ebit"]
CRITICAL_BS_FIELDS = ["total_assets", "total_current_assets", "total_current_liabilities",
                       "shareholders_equity"]
CRITICAL_CF_FIELDS = ["operating_cash_flow"]


def validate_schema(schema: dict) -> list[str]:
    """
    Checks the populated schema for missing critical fields.
    Returns a list of warning strings (empty list = all good).
    """
    issues = []

    is_ = schema.get("income_statement", {})
    bs  = schema.get("balance_sheet", {})
    cf  = schema.get("cash_flow", {})

    for field in CRITICAL_IS_FIELDS:
        if is_.get(field) is None:
            issues.append(f"MISSING critical income statement field: '{field}'")

    for field in CRITICAL_BS_FIELDS:
        if bs.get(field) is None:
            issues.append(f"MISSING critical balance sheet field: '{field}'")

    for field in CRITICAL_CF_FIELDS:
        if cf.get(field) is None:
            issues.append(f"MISSING critical cash flow field: '{field}'")

    # Sanity checks: values that should always be positive
    if is_.get("revenue") and is_["revenue"] < 0:
        issues.append("ANOMALY: Revenue is negative — possible extraction error")

    if bs.get("total_assets") and bs["total_assets"] < 0:
        issues.append("ANOMALY: Total assets is negative — possible extraction error")

    # Balance sheet equation check: Assets ≈ Liabilities + Equity
    ta  = bs.get("total_assets")
    tl  = bs.get("total_liabilities")
    eq  = bs.get("shareholders_equity")
    if ta and tl and eq:
        diff = abs(ta - (tl + eq))
        tolerance = ta * 0.02  # allow 2% rounding tolerance
        if diff > tolerance:
            issues.append(
                f"BALANCE SHEET MISMATCH: Assets ({ta:,.0f}) ≠ "
                f"Liabilities + Equity ({tl + eq:,.0f}), diff={diff:,.0f}"
            )

    return issues


def validate_ratios(ratios: dict) -> list[str]:
    """
    Checks computed ratios against threshold flags defined in config.
    Returns a list of warning strings.
    """
    flags = []
    flat = {k: v for group in ratios.values() for k, v in group.items()}

    thresholds = config.RATIO_FLAG_THRESHOLDS

    for ratio_name, bounds in thresholds.items():
        value = flat.get(ratio_name)

        if value is None:
            flags.append(f"WARNING: Could not compute '{ratio_name}' — data may be missing")
            continue

        warn_below = bounds.get("warn_below")
        warn_above = bounds.get("warn_above")

        if warn_below is not None and value < warn_below:
            flags.append(
                f"WARNING: '{ratio_name}' = {value:.2f} is below threshold {warn_below} "
                f"— potential liquidity/solvency concern"
            )

        if warn_above is not None and value > warn_above:
            flags.append(
                f"WARNING: '{ratio_name}' = {value:.2f} exceeds threshold {warn_above} "
                f"— elevated risk level"
            )

    return flags
