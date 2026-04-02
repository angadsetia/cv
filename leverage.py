"""ratios/leverage.py — Leverage and solvency ratios"""

from utils.logger import get_logger
logger = get_logger(__name__)


def calculate_leverage(bs: dict, is_: dict) -> dict:
    def safe_div(a, b, name):
        if a is None or b is None:
            logger.debug(f"  {name}: missing input(s)")
            return None
        if b == 0:
            logger.warning(f"  {name}: division by zero")
            return None
        return round(a / b, 4)

    ltd  = bs.get("long_term_debt") or 0
    std  = bs.get("short_term_debt") or 0
    cpltd = bs.get("current_portion_long_term_debt") or 0
    cash = bs.get("cash_and_equivalents") or 0
    eq   = bs.get("shareholders_equity")
    ta   = bs.get("total_assets")
    tl   = bs.get("total_liabilities")
    ebit = is_.get("ebit")
    int_exp = is_.get("interest_expense")

    total_debt = ltd + std + cpltd
    net_debt = total_debt - cash

    debt_to_equity    = safe_div(total_debt, eq, "debt_to_equity")
    debt_to_assets    = safe_div(total_debt, ta, "debt_to_assets")
    net_debt_to_equity = safe_div(net_debt, eq, "net_debt_to_equity")
    equity_multiplier = safe_div(ta, eq, "equity_multiplier")
    liabilities_to_equity = safe_div(tl, eq, "liabilities_to_equity")

    interest_coverage = safe_div(ebit, int_exp, "interest_coverage")

    return {
        "total_debt":             round(total_debt, 2),
        "net_debt":               round(net_debt, 2),
        "debt_to_equity":         debt_to_equity,
        "net_debt_to_equity":     net_debt_to_equity,
        "debt_to_assets":         debt_to_assets,
        "equity_multiplier":      equity_multiplier,
        "liabilities_to_equity":  liabilities_to_equity,
        "interest_coverage":      interest_coverage,
    }
