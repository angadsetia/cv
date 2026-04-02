"""ratios/cashflow.py — Cash flow quality ratios"""

from utils.logger import get_logger
logger = get_logger(__name__)


def calculate_cashflow_ratios(cf: dict, is_: dict, bs: dict) -> dict:
    def safe_div(a, b, name):
        if a is None or b is None:
            logger.debug(f"  {name}: missing input(s)")
            return None
        if b == 0:
            logger.warning(f"  {name}: division by zero")
            return None
        return round(a / b, 4)

    ocf  = cf.get("operating_cash_flow")
    capex = cf.get("capex")
    ni   = is_.get("net_income")
    rev  = is_.get("revenue")
    tl   = bs.get("total_liabilities")
    cl   = bs.get("total_current_liabilities")
    int_exp = is_.get("interest_expense")

    # Free Cash Flow
    fcf = None
    if ocf is not None and capex is not None:
        fcf = round(ocf - abs(capex), 2)  # capex may be stored as negative

    ocf_to_revenue   = safe_div(ocf, rev, "ocf_to_revenue")
    ocf_to_net_income = safe_div(ocf, ni, "ocf_to_net_income")  # cash earnings quality
    fcf_margin       = safe_div(fcf, rev, "fcf_margin")
    fcf_to_net_income = safe_div(fcf, ni, "fcf_to_net_income")
    ocf_to_liabilities = safe_div(ocf, tl, "ocf_to_liabilities")
    ocf_to_current_liabilities = safe_div(ocf, cl, "ocf_to_current_liabilities")
    capex_to_revenue = safe_div(capex, rev, "capex_to_revenue") if capex else None

    # Debt service coverage: OCF / (interest + principal repayments)
    debt_repayment = cf.get("debt_repayment") or 0
    debt_service = (int_exp or 0) + abs(debt_repayment)
    dscr = safe_div(ocf, debt_service, "dscr") if debt_service != 0 else None

    return {
        "operating_cash_flow":          ocf,
        "free_cash_flow":               fcf,
        "ocf_to_revenue":               ocf_to_revenue,
        "ocf_to_net_income":            ocf_to_net_income,
        "fcf_margin":                   fcf_margin,
        "fcf_to_net_income":            fcf_to_net_income,
        "ocf_to_liabilities":           ocf_to_liabilities,
        "ocf_to_current_liabilities":   ocf_to_current_liabilities,
        "capex_to_revenue":             capex_to_revenue,
        "debt_service_coverage":        dscr,
    }
