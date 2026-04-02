"""
ratios/calculator.py

Orchestrates all ratio modules. This is the only file main.py
needs to import from the ratios package.
"""

from ratios.liquidity    import calculate_liquidity
from ratios.profitability import calculate_profitability
from ratios.leverage     import calculate_leverage
from ratios.efficiency   import calculate_efficiency
from ratios.cashflow     import calculate_cashflow_ratios
from utils.logger import get_logger

logger = get_logger(__name__)


def calculate_all_ratios(schema: dict) -> dict:
    """
    Accepts the full schema dict from schema_builder and returns a flat
    dict of all calculated ratios grouped by category.
    """
    is_ = schema.get("income_statement", {})
    bs  = schema.get("balance_sheet", {})
    cf  = schema.get("cash_flow", {})

    logger.info("Calculating liquidity ratios...")
    liquidity = calculate_liquidity(bs)

    logger.info("Calculating profitability ratios...")
    profitability = calculate_profitability(is_, bs, cf)

    logger.info("Calculating leverage ratios...")
    leverage = calculate_leverage(bs, is_)

    logger.info("Calculating efficiency ratios...")
    efficiency = calculate_efficiency(is_, bs)

    logger.info("Calculating cash flow ratios...")
    cashflow = calculate_cashflow_ratios(cf, is_, bs)

    all_ratios = {
        "liquidity":     liquidity,
        "profitability": profitability,
        "leverage":      leverage,
        "efficiency":    efficiency,
        "cash_flow":     cashflow,
    }

    total = sum(len(v) for v in all_ratios.values())
    computed = sum(
        1 for group in all_ratios.values()
        for v in group.values()
        if v is not None
    )
    logger.info(f"Ratios computed: {computed}/{total}")

    return all_ratios
