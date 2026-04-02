"""
llm/narrative_generator.py

Feeds the computed ratios into the LLM to produce a written analytical narrative.
"""

import json
from llm.prompts import NARRATIVE_PROMPT
from llm.model_loader import run_inference
from utils.logger import get_logger

logger = get_logger(__name__)


def generate_narrative(ratios: dict, schema: dict, llm,
                        company: str, period: str,
                        flags: list | None = None) -> str:
    """
    Generates a written financial analysis narrative from the computed ratios.

    Args:
        ratios:  Output of calculate_all_ratios()
        schema:  Full schema dict (for context)
        llm:     Model handle from load_model()
        company: Company name string
        period:  Reporting period string
        flags:   List of warning strings from validate_ratios()

    Returns:
        Narrative string
    """
    flags = flags or []

    # Flatten ratios into a single readable dict for the prompt
    flat_ratios = _flatten_ratios(ratios)

    # Format percentages and round floats for readability
    formatted_ratios = _format_for_prompt(flat_ratios)

    prompt = NARRATIVE_PROMPT.format(
        company=company,
        period=period,
        ratios_json=json.dumps(formatted_ratios, indent=2),
        flags="\n".join(flags) if flags else "None",
    )

    logger.info("Generating narrative via LLM...")
    narrative = run_inference(llm, prompt)
    logger.info(f"Narrative generated ({len(narrative)} chars)")

    return narrative


def _flatten_ratios(ratios: dict) -> dict:
    """Flattens {category: {key: val}} to {key: val}"""
    flat = {}
    for category, group in ratios.items():
        for key, val in group.items():
            flat[key] = val
    return flat


def _format_for_prompt(ratios: dict) -> dict:
    """
    Formats ratio values for human-readable LLM prompting:
    - Ratios expressed as decimals (0.23) become percentages (23.0%)
    - Large absolute values (EBITDA, FCF) stay as numbers with commas
    - None stays as "N/A"
    """
    PERCENTAGE_KEYS = {
        "gross_margin", "operating_margin", "net_margin", "ebitda_margin",
        "roa", "roe", "roic", "ocf_to_revenue", "fcf_margin",
        "ocf_to_net_income", "fcf_to_net_income", "ocf_to_liabilities",
        "ocf_to_current_liabilities", "capex_to_revenue",
        "debt_to_assets",
    }

    formatted = {}
    for key, val in ratios.items():
        if val is None:
            formatted[key] = "N/A"
        elif key in PERCENTAGE_KEYS:
            formatted[key] = f"{val * 100:.1f}%"
        elif isinstance(val, float):
            formatted[key] = round(val, 2)
        else:
            formatted[key] = val

    return formatted
