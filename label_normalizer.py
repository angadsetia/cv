"""
label_normalizer.py

Maps company-specific line item labels to canonical schema keys using the LLM.

Strategy:
1. First attempt a fast rule-based lookup (handles ~70% of common labels)
2. For unmatched labels, batch them into a single LLM call
3. Merge results back into the parsed table structure

This two-stage approach minimises LLM calls while handling the long tail
of unusual or verbose label names companies use.
"""

import json
import re
from utils.logger import get_logger
import config

logger = get_logger(__name__)

# ── Rule-based lookup (handles common GAAP labels without LLM) ─────────────────
# Maps lowercase substrings → canonical key. Order matters: more specific first.
RULE_BASED_MAP = {
    # Income Statement
    "total revenue": "revenue",
    "net revenue": "revenue",
    "net sales": "revenue",
    "total net revenue": "revenue",
    "revenues": "revenue",
    "revenue": "revenue",
    "cost of revenue": "cost_of_goods_sold",
    "cost of goods sold": "cost_of_goods_sold",
    "cost of sales": "cost_of_goods_sold",
    "cogs": "cost_of_goods_sold",
    "gross profit": "gross_profit",
    "gross margin": "gross_profit",
    "research and development": "research_and_development",
    "r&d": "research_and_development",
    "selling, general and administrative": "selling_general_administrative",
    "selling general and administrative": "selling_general_administrative",
    "sg&a": "selling_general_administrative",
    "general and administrative": "selling_general_administrative",
    "operating expenses": "operating_expenses",
    "total operating expenses": "operating_expenses",
    "operating income": "ebit",
    "income from operations": "ebit",
    "ebit": "ebit",
    "interest expense": "interest_expense",
    "interest income": "interest_income",
    "other income": "other_income_expense",
    "income before tax": "ebt",
    "pretax income": "ebt",
    "income before income taxes": "ebt",
    "provision for income taxes": "tax_expense",
    "income tax expense": "tax_expense",
    "income taxes": "tax_expense",
    "net income": "net_income",
    "net earnings": "net_income",
    "net income attributable": "net_income",
    "profit for the period": "net_income",
    "depreciation and amortization": "depreciation_amortization",
    "depreciation & amortization": "depreciation_amortization",
    "d&a": "depreciation_amortization",
    "basic shares": "shares_outstanding_basic",
    "diluted shares": "shares_outstanding_diluted",
    "basic eps": "eps_basic",
    "diluted eps": "eps_diluted",
    "earnings per share": "eps_diluted",

    # Balance Sheet — Assets
    "cash and cash equivalents": "cash_and_equivalents",
    "cash and equivalents": "cash_and_equivalents",
    "cash": "cash_and_equivalents",
    "short-term investments": "short_term_investments",
    "marketable securities": "short_term_investments",
    "accounts receivable": "accounts_receivable",
    "trade receivables": "accounts_receivable",
    "net receivables": "accounts_receivable",
    "inventories": "inventory",
    "inventory": "inventory",
    "other current assets": "other_current_assets",
    "total current assets": "total_current_assets",
    "property, plant and equipment": "property_plant_equipment_net",
    "property plant and equipment": "property_plant_equipment_net",
    "pp&e": "property_plant_equipment_net",
    "net ppe": "property_plant_equipment_net",
    "goodwill": "goodwill",
    "intangible assets": "intangible_assets",
    "other non-current assets": "other_non_current_assets",
    "total assets": "total_assets",

    # Balance Sheet — Liabilities
    "accounts payable": "accounts_payable",
    "trade payables": "accounts_payable",
    "short-term debt": "short_term_debt",
    "short term debt": "short_term_debt",
    "current portion of long-term debt": "current_portion_long_term_debt",
    "other current liabilities": "other_current_liabilities",
    "total current liabilities": "total_current_liabilities",
    "long-term debt": "long_term_debt",
    "long term debt": "long_term_debt",
    "deferred tax": "deferred_tax_liabilities",
    "other non-current liabilities": "other_non_current_liabilities",
    "total liabilities": "total_liabilities",
    "common stock": "common_stock",
    "retained earnings": "retained_earnings",
    "total stockholders equity": "shareholders_equity",
    "total shareholders equity": "shareholders_equity",
    "total equity": "shareholders_equity",
    "stockholders equity": "shareholders_equity",
    "total liabilities and equity": "total_liabilities_and_equity",

    # Cash Flow
    "operating cash flow": "operating_cash_flow",
    "net cash from operating": "operating_cash_flow",
    "cash from operations": "operating_cash_flow",
    "capital expenditures": "capex",
    "capex": "capex",
    "purchases of property": "capex",
    "acquisitions": "acquisitions",
    "stock-based compensation": "stock_based_compensation",
    "share-based compensation": "stock_based_compensation",
    "changes in working capital": "changes_in_working_capital",
    "investing activities": "investing_cash_flow",
    "financing activities": "financing_cash_flow",
    "dividends paid": "dividends_paid",
    "repurchase of common stock": "share_repurchases",
    "share repurchases": "share_repurchases",
    "net change in cash": "net_change_in_cash",
}


def normalize_labels(parsed_tables: list[dict], llm=None) -> list[dict]:
    """
    For each parsed table, maps each row label to a canonical schema key.
    Adds a "schema_key" field to each row dict.

    Uses rule-based matching first, then LLM for unmatched labels.
    """
    all_unmatched = {}  # label → list of (table_idx, row_idx)

    # Pass 1: Rule-based matching
    for t_idx, table in enumerate(parsed_tables):
        for r_idx, row in enumerate(table["rows"]):
            label = row["label"]
            matched_key = _rule_based_match(label)
            row["schema_key"] = matched_key

            if matched_key is None:
                if label not in all_unmatched:
                    all_unmatched[label] = []
                all_unmatched[label].append((t_idx, r_idx))

    logger.info(f"Rule-based: matched {_count_matched(parsed_tables)} rows, "
                f"{len(all_unmatched)} unique labels unmatched")

    # Pass 2: LLM matching for unmatched labels
    if all_unmatched and llm is not None:
        llm_results = _llm_batch_match(list(all_unmatched.keys()), llm)

        # Write LLM results back to rows
        for label, locations in all_unmatched.items():
            matched_key = llm_results.get(label)
            for t_idx, r_idx in locations:
                parsed_tables[t_idx]["rows"][r_idx]["schema_key"] = matched_key

        matched_by_llm = sum(1 for v in llm_results.values() if v is not None)
        logger.info(f"LLM: matched {matched_by_llm}/{len(all_unmatched)} unmatched labels")
    elif all_unmatched and llm is None:
        logger.warning("LLM not available — unmatched labels will remain None")

    return parsed_tables


def _rule_based_match(label: str) -> str | None:
    """
    Tries to match a label using the static lookup table.
    Normalises to lowercase and strips punctuation before comparing.
    """
    normalised = _normalise_label(label)

    # Exact match first
    if normalised in RULE_BASED_MAP:
        return RULE_BASED_MAP[normalised]

    # Substring match (longer keys first to prefer specific matches)
    sorted_keys = sorted(RULE_BASED_MAP.keys(), key=len, reverse=True)
    for key in sorted_keys:
        if key in normalised:
            return RULE_BASED_MAP[key]

    return None


def _normalise_label(label: str) -> str:
    """Lowercase, collapse whitespace, strip special characters."""
    label = label.lower()
    label = re.sub(r"[^a-z0-9\s&,/()%-]", " ", label)
    label = re.sub(r"\s+", " ", label).strip()
    return label


def _llm_batch_match(unmatched_labels: list[str], llm) -> dict[str, str | None]:
    """
    Sends all unmatched labels to the LLM in one batch call.
    Returns a dict mapping each label → canonical key or None.
    """
    from llm.prompts import LABEL_NORMALIZATION_PROMPT
    from llm.model_loader import run_inference

    all_keys = (
        config.INCOME_STATEMENT_KEYS
        + config.BALANCE_SHEET_KEYS
        + config.CASH_FLOW_KEYS
    )

    prompt = LABEL_NORMALIZATION_PROMPT.format(
        labels=json.dumps(unmatched_labels, indent=2),
        canonical_keys=json.dumps(all_keys, indent=2),
    )

    raw_output = run_inference(llm, prompt)

    try:
        # Strip markdown code fences if present
        clean = re.sub(r"```(?:json)?", "", raw_output).strip().strip("`")
        result = json.loads(clean)
        # Validate: only accept keys that exist in our schema
        valid_keys = set(all_keys)
        validated = {}
        for label, key in result.items():
            if key in valid_keys:
                validated[label] = key
            else:
                validated[label] = None
        return validated
    except json.JSONDecodeError as e:
        logger.error(f"LLM returned invalid JSON for label normalization: {e}")
        logger.debug(f"Raw LLM output: {raw_output[:500]}")
        return {label: None for label in unmatched_labels}


def _count_matched(parsed_tables: list[dict]) -> int:
    count = 0
    for table in parsed_tables:
        for row in table["rows"]:
            if row.get("schema_key") is not None:
                count += 1
    return count
