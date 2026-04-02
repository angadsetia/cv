"""
llm/prompts.py

All prompt templates as named constants.
Edit here to tune LLM behavior without touching business logic.
"""

# ── Label Normalization ────────────────────────────────────────────────────────
LABEL_NORMALIZATION_PROMPT = """
You are a financial data extraction assistant. Your job is to map company-specific
financial statement line item labels to canonical schema keys.

Below is a list of labels extracted from a company's financial statements.
Map each label to the most appropriate canonical key from the provided list.
If a label does not match any canonical key, map it to null.

Rules:
- Return ONLY valid JSON. No explanation, no markdown, no preamble.
- Every label in the input must appear as a key in the output JSON.
- Values must be canonical key strings from the list, or null.
- Use your knowledge of GAAP/IFRS accounting terminology to match labels.

Labels to map:
{labels}

Canonical keys:
{canonical_keys}

Return a JSON object like:
{{"Total revenues, net": "revenue", "Cost of products sold": "cost_of_goods_sold", "Unusual label": null}}
"""

# ── Narrative Analysis ─────────────────────────────────────────────────────────
NARRATIVE_PROMPT = """
You are a senior financial analyst at an investment bank. You have been given
the calculated financial ratios for {company} for the period {period}.

Write a structured analytical commentary covering the following five areas.
Be specific, reference the actual ratio values, and flag anything anomalous.

1. LIQUIDITY: Short-term solvency position. Can the company meet near-term obligations?
2. PROFITABILITY: Margin quality and returns. How efficiently is the company generating profit?
3. LEVERAGE: Capital structure and debt burden. Is the debt load sustainable?
4. EFFICIENCY: How well is the company managing its assets and working capital?
5. CASH FLOW QUALITY: Is reported net income backed by real cash generation?

Important:
- Do not recalculate ratios. Use the numbers provided.
- Flag ratios that appear anomalous (very high, very low, or missing).
- Keep each section to 3-5 sentences. Total response should be under 600 words.
- Write in professional analyst prose, not bullet points.

Calculated ratios:
{ratios_json}

Flagged warnings from the validator:
{flags}
"""

# ── Company / Period Extraction ────────────────────────────────────────────────
METADATA_EXTRACTION_PROMPT = """
You are reading the header section of a financial statement PDF.
Extract the company name and reporting period from the text below.

Return ONLY valid JSON with exactly two keys: "company" and "period".
If you cannot determine one of them, use null.

Example output: {{"company": "Apple Inc.", "period": "FY2023"}}

Text:
{header_text}
"""
