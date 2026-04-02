"""ratios/liquidity.py — Liquidity ratios"""

from utils.logger import get_logger
logger = get_logger(__name__)


def calculate_liquidity(bs: dict) -> dict:
    def safe_div(a, b, name):
        if a is None or b is None:
            logger.debug(f"  {name}: missing input(s)")
            return None
        if b == 0:
            logger.warning(f"  {name}: division by zero")
            return None
        return round(a / b, 4)

    ca  = bs.get("total_current_assets")
    cl  = bs.get("total_current_liabilities")
    inv = bs.get("inventory")
    cash = bs.get("cash_and_equivalents")
    sti  = bs.get("short_term_investments") or 0

    current_ratio = safe_div(ca, cl, "current_ratio")

    quick_assets = None
    if ca is not None and inv is not None:
        quick_assets = ca - inv
    quick_ratio = safe_div(quick_assets, cl, "quick_ratio")

    cash_assets = None
    if cash is not None:
        cash_assets = cash + sti
    cash_ratio = safe_div(cash_assets, cl, "cash_ratio")

    return {
        "current_ratio": current_ratio,
        "quick_ratio": quick_ratio,
        "cash_ratio": cash_ratio,
    }
