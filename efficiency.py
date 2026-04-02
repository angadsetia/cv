"""ratios/efficiency.py — Efficiency / activity ratios"""

from utils.logger import get_logger
logger = get_logger(__name__)


def calculate_efficiency(is_: dict, bs: dict) -> dict:
    def safe_div(a, b, name):
        if a is None or b is None:
            logger.debug(f"  {name}: missing input(s)")
            return None
        if b == 0:
            logger.warning(f"  {name}: division by zero")
            return None
        return round(a / b, 4)

    rev  = is_.get("revenue")
    cogs = is_.get("cost_of_goods_sold")
    ta   = bs.get("total_assets")
    ar   = bs.get("accounts_receivable")
    inv  = bs.get("inventory")
    ap   = bs.get("accounts_payable")

    asset_turnover        = safe_div(rev, ta, "asset_turnover")
    receivables_turnover  = safe_div(rev, ar, "receivables_turnover")
    inventory_turnover    = safe_div(cogs, inv, "inventory_turnover")
    payables_turnover     = safe_div(cogs, ap, "payables_turnover")

    dso  = round(365 / receivables_turnover, 1) if receivables_turnover else None
    dio  = round(365 / inventory_turnover,   1) if inventory_turnover   else None
    dpo  = round(365 / payables_turnover,    1) if payables_turnover    else None

    # Cash Conversion Cycle = DSO + DIO - DPO
    ccc = None
    if dso is not None and dio is not None and dpo is not None:
        ccc = round(dso + dio - dpo, 1)

    return {
        "asset_turnover":       asset_turnover,
        "receivables_turnover": receivables_turnover,
        "inventory_turnover":   inventory_turnover,
        "payables_turnover":    payables_turnover,
        "days_sales_outstanding":  dso,
        "days_inventory_outstanding": dio,
        "days_payable_outstanding":   dpo,
        "cash_conversion_cycle":      ccc,
    }
