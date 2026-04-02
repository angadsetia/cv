"""
schema_builder.py

Assembles normalized parsed tables into clean typed dicts for the
three financial statements: income statement, balance sheet, cash flow.

Also detects the most recent period and company name if not provided.
"""

import re
from utils.logger import get_logger
import config

logger = get_logger(__name__)

# Which schema keys belong to which statement
IS_KEYS = set(config.INCOME_STATEMENT_KEYS)
BS_KEYS = set(config.BALANCE_SHEET_KEYS)
CF_KEYS = set(config.CASH_FLOW_KEYS)


def build_schema(parsed_tables: list[dict],
                 company: str | None = None,
                 period: str | None = None) -> dict:
    """
    Iterates all parsed tables and their normalized rows, collecting
    the most recent value for each canonical schema key.

    Returns:
    {
        "company": str,
        "period": str,
        "income_statement": {key: float | None, ...},
        "balance_sheet": {key: float | None, ...},
        "cash_flow": {key: float | None, ...},
        "all_periods": [str, ...],
    }
    """
    # Initialise all three statement dicts with None
    income_statement = {k: None for k in config.INCOME_STATEMENT_KEYS}
    balance_sheet = {k: None for k in config.BALANCE_SHEET_KEYS}
    cash_flow = {k: None for k in config.CASH_FLOW_KEYS}

    # Collect all periods seen across tables
    all_periods = set()
    for table in parsed_tables:
        all_periods.update(table.get("periods", []))

    all_periods = sorted(all_periods, reverse=True)  # most recent first
    primary_period = period or (all_periods[0] if all_periods else "Unknown")

    logger.info(f"Periods found: {all_periods}")
    logger.info(f"Using primary period: {primary_period}")

    # Walk all rows and pick values for the primary period
    # If a key appears in multiple tables (e.g. net_income in IS and CF),
    # the last non-None value wins (they should be equal; if not, log a warning)
    key_sources = {}  # for conflict detection

    for table in parsed_tables:
        periods = table.get("periods", [])
        if not periods:
            continue

        # Pick the best period column from this table
        chosen_period = _pick_best_period(periods, primary_period)

        for row in table["rows"]:
            schema_key = row.get("schema_key")
            if schema_key is None:
                continue

            value = row["values"].get(chosen_period)
            if value is None:
                continue

            # Route to the correct statement dict
            target = _route_key(schema_key)
            if target is None:
                continue

            # Conflict check
            existing = target[schema_key]
            if existing is not None and existing != value:
                logger.warning(
                    f"Conflicting values for '{schema_key}': "
                    f"existing={existing}, new={value} — keeping existing"
                )
                continue

            target[schema_key] = value
            key_sources[schema_key] = chosen_period

    # Derived calculations: fill in gross_profit if not extracted directly
    income_statement = _derive_missing_is_fields(income_statement)
    income_statement = _derive_missing_is_fields(income_statement)

    matched = sum(1 for v in {**income_statement, **balance_sheet, **cash_flow}.values()
                  if v is not None)
    total = len(income_statement) + len(balance_sheet) + len(cash_flow)
    logger.info(f"Schema complete: {matched}/{total} fields populated")

    return {
        "company": company or "Unknown",
        "period": primary_period,
        "all_periods": all_periods,
        "income_statement": income_statement,
        "balance_sheet": balance_sheet,
        "cash_flow": cash_flow,
    }


def _route_key(schema_key: str) -> dict | None:
    """Returns the statement dict the key belongs to."""
    # This is a module-level reference trick: we can't return the dict
    # directly from here without the outer scope. We use a marker instead.
    if schema_key in IS_KEYS:
        return "_is"
    if schema_key in BS_KEYS:
        return "_bs"
    if schema_key in CF_KEYS:
        return "_cf"
    return None


def build_schema(parsed_tables: list[dict],
                 company: str | None = None,
                 period: str | None = None) -> dict:
    """Full implementation (replaces stub above)."""

    income_statement = {k: None for k in config.INCOME_STATEMENT_KEYS}
    balance_sheet    = {k: None for k in config.BALANCE_SHEET_KEYS}
    cash_flow        = {k: None for k in config.CASH_FLOW_KEYS}

    all_periods = set()
    for table in parsed_tables:
        all_periods.update(table.get("periods", []))
    all_periods = sorted(all_periods, reverse=True)
    primary_period = period or (all_periods[0] if all_periods else "Unknown")

    logger.info(f"All periods found: {all_periods} | Using: {primary_period}")

    for table in parsed_tables:
        periods = table.get("periods", [])
        if not periods:
            continue
        chosen_period = _pick_best_period(periods, primary_period)

        for row in table["rows"]:
            schema_key = row.get("schema_key")
            if not schema_key:
                continue

            value = row["values"].get(chosen_period)
            if value is None:
                continue

            if schema_key in IS_KEYS:
                target = income_statement
            elif schema_key in BS_KEYS:
                target = balance_sheet
            elif schema_key in CF_KEYS:
                target = cash_flow
            else:
                continue

            existing = target[schema_key]
            if existing is not None and abs(existing - value) > 1:
                logger.warning(f"Key conflict '{schema_key}': {existing} vs {value} — keeping first")
                continue

            target[schema_key] = value

    income_statement = _derive_missing_is_fields(income_statement)

    matched = sum(
        1 for v in list(income_statement.values())
                   + list(balance_sheet.values())
                   + list(cash_flow.values())
        if v is not None
    )
    total = (len(income_statement) + len(balance_sheet) + len(cash_flow))
    logger.info(f"Schema populated: {matched}/{total} fields")

    return {
        "company": company or "Unknown",
        "period": primary_period,
        "all_periods": all_periods,
        "income_statement": income_statement,
        "balance_sheet": balance_sheet,
        "cash_flow": cash_flow,
    }


def _pick_best_period(available: list[str], target: str) -> str:
    """
    From a list of periods in a table, picks the one closest to the target.
    Falls back to the first available period.
    """
    if target in available:
        return target
    # Try to match by year substring
    target_year = re.search(r"(19|20)\d{2}", target)
    if target_year:
        for p in available:
            if target_year.group() in p:
                return p
    return available[0]


def _derive_missing_is_fields(is_: dict) -> dict:
    """
    Fills in fields that can be derived from others if not directly extracted.
    E.g. gross_profit = revenue - cost_of_goods_sold
    """
    def safe_sub(a, b):
        if a is not None and b is not None:
            return a - b
        return None

    def safe_add(*args):
        vals = [a for a in args if a is not None]
        return sum(vals) if vals else None

    if is_["gross_profit"] is None:
        is_["gross_profit"] = safe_sub(is_["revenue"], is_["cost_of_goods_sold"])

    if is_["ebit"] is None:
        # ebit = gross_profit - operating_expenses (if opex includes SGA + R&D)
        opex = is_["operating_expenses"] or safe_add(
            is_["selling_general_administrative"],
            is_["research_and_development"]
        )
        is_["ebit"] = safe_sub(is_["gross_profit"], opex)

    if is_["ebt"] is None:
        is_["ebt"] = safe_sub(
            safe_add(is_["ebit"], is_["interest_income"]),
            is_["interest_expense"]
        )

    if is_["net_income"] is None:
        is_["net_income"] = safe_sub(is_["ebt"], is_["tax_expense"])

    return is_
