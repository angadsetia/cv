"""
main.py — entry point for the financial statement analyzer.

Usage:
    python main.py --pdf path/to/report.pdf --company "Apple Inc" --period "FY2023"
    python main.py --pdf report.pdf  # company/period auto-detected by LLM
"""

import argparse
import json
import os
import sys

from utils.logger import get_logger
from utils.validators import validate_schema, validate_ratios

from ingestion.pdf_classifier import classify_pdf
from ingestion.digital_extractor import extract_digital
from ingestion.ocr_extractor import extract_scanned

from parsing.table_parser import parse_raw_tables
from parsing.label_normalizer import normalize_labels
from parsing.schema_builder import build_schema

from ratios.calculator import calculate_all_ratios

from llm.model_loader import load_model
from llm.narrative_generator import generate_narrative

from output.formatter import format_ratios
from output.report_writer import write_report

import config

logger = get_logger(__name__)


def parse_args():
    parser = argparse.ArgumentParser(description="Financial Statement Analyzer")
    parser.add_argument("--pdf", required=True, help="Path to the financial statement PDF")
    parser.add_argument("--company", default=None, help="Company name (optional; auto-detected if omitted)")
    parser.add_argument("--period", default=None, help="Reporting period e.g. FY2023 (optional)")
    parser.add_argument("--output", default=config.OUTPUT_DIR, help="Directory to save the report")
    parser.add_argument("--no-narrative", action="store_true", help="Skip LLM narrative generation")
    return parser.parse_args()


def run_pipeline(pdf_path: str, company: str | None, period: str | None,
                 output_dir: str, skip_narrative: bool) -> dict:

    logger.info(f"Starting pipeline for: {pdf_path}")
    os.makedirs(output_dir, exist_ok=True)

    # ── Stage 1: Classify PDF ─────────────────────────────────────────────────
    logger.info("Stage 1: Classifying PDF...")
    pdf_type = classify_pdf(pdf_path)
    logger.info(f"  PDF type detected: {pdf_type}")

    # ── Stage 2: Extract raw tables ───────────────────────────────────────────
    logger.info("Stage 2: Extracting tables...")
    if pdf_type == "digital":
        raw_tables = extract_digital(pdf_path)
    else:
        raw_tables = extract_scanned(pdf_path)

    if not raw_tables:
        logger.error("No tables extracted from PDF. Exiting.")
        sys.exit(1)

    logger.info(f"  Extracted {len(raw_tables)} table(s)")

    # ── Stage 3: Parse and clean raw tables ───────────────────────────────────
    logger.info("Stage 3: Parsing tables...")
    parsed_tables = parse_raw_tables(raw_tables)

    # ── Stage 4: Load LLM (needed for label normalization + narrative) ─────────
    llm = None
    if not skip_narrative:
        logger.info("Stage 4: Loading LLM...")
        llm = load_model()
    else:
        logger.info("Stage 4: LLM skipped (--no-narrative flag set)")

    # ── Stage 5: Normalize labels → schema keys ───────────────────────────────
    logger.info("Stage 5: Normalizing line item labels...")
    normalized = normalize_labels(parsed_tables, llm)

    # ── Stage 6: Build typed schema dicts ─────────────────────────────────────
    logger.info("Stage 6: Building schema...")
    schema = build_schema(normalized, company=company, period=period)

    issues = validate_schema(schema)
    if issues:
        for issue in issues:
            logger.warning(f"  Schema issue: {issue}")

    # ── Stage 7: Calculate ratios ─────────────────────────────────────────────
    logger.info("Stage 7: Calculating ratios...")
    ratios = calculate_all_ratios(schema)

    flagged = validate_ratios(ratios)
    if flagged:
        for flag in flagged:
            logger.warning(f"  Ratio flag: {flag}")

    # ── Stage 8: Generate narrative ───────────────────────────────────────────
    narrative = ""
    if not skip_narrative and llm is not None:
        logger.info("Stage 8: Generating narrative analysis...")
        narrative = generate_narrative(
            ratios=ratios,
            schema=schema,
            llm=llm,
            company=schema.get("company", company or "Unknown"),
            period=schema.get("period", period or "Unknown"),
        )

    # ── Stage 9: Format and write report ─────────────────────────────────────
    logger.info("Stage 9: Writing report...")
    formatted_ratios = format_ratios(ratios)
    report_path = write_report(
        company=schema.get("company", company or "Unknown"),
        period=schema.get("period", period or "Unknown"),
        ratios=ratios,
        formatted_ratios=formatted_ratios,
        narrative=narrative,
        flagged=flagged,
        output_dir=output_dir,
    )

    logger.info(f"Report saved to: {report_path}")

    return {
        "schema": schema,
        "ratios": ratios,
        "flags": flagged,
        "narrative": narrative,
        "report_path": report_path,
    }


if __name__ == "__main__":
    args = parse_args()
    result = run_pipeline(
        pdf_path=args.pdf,
        company=args.company,
        period=args.period,
        output_dir=args.output,
        skip_narrative=args.no_narrative,
    )
    print(json.dumps(result["ratios"], indent=2, default=str))
