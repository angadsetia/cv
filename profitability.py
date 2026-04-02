"""ratios/profitability.py — Profitability ratios"""

from utils.logger import get_logger
logger = get_logger(__name__)


def calculate_profitability(is_: dict, bs: dict, cf: dict) -> dict:
    def safe_div(a, b, name):
        if a is None or b is None:
            logger.debug(f"  {name}: missing input(s)")
            return None
        if b == 0:
            logger.warning(f"  {name}: division by zero")
            return None
        return round(a / b, 4)

    rev  = is_.get("revenue")
    gp   = is_.get("gross_profit")
    ebit = is_.get("ebit")
    ni   = is_.get("net_income")
    da   = is_.get("depreciation_amortization") or cf.get("depreciation_amortization")
    ta   = bs.get("total_assets")
    eq   = bs.get("shareholders_equity")

    gross_margin     = safe_div(gp, rev, "gross_margin")
    operating_margin = safe_div(ebit, rev, "operating_margin")
    net_margin       = safe_div(ni, rev, "net_margin")
    roa              = safe_div(ni, ta, "roa")
    roe              = safe_div(ni, eq, "roe")

    ebitda = None
    if ebit is not None and da is not None:
        ebitda = round(ebit + da, 2)
    ebitda_margin = safe_div(ebitda, rev, "ebitda_margin")

    # Return on invested capital (ROIC) — requires net_income and total_assets + equity
    invested_capital = None
    if ta is not None and eq is not None:
        cl = bs.get("total_current_liabilities")
        if cl is not None:
            invested_capital = ta - cl  # simplified: total assets minus current liabilities
    roic = safe_div(ni, invested_capital, "roic")

    return {
        "gross_margin":     gross_margin,
        "operating_margin": operating_margin,
        "net_margin":       net_margin,
        "ebitda":           ebitda,
        "ebitda_margin":    ebitda_margin,
        "roa":              roa,
        "roe":              roe,
        "roic":             roic,
    }
