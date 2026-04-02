"""
digital_extractor.py

Extracts tables from digital-native (text-embedded) PDFs using pdfplumber
as the primary engine and camelot as a fallback for complex grid layouts.

Returns a list of raw tables, where each table is a list of rows,
and each row is a list of cell strings.
"""

import pdfplumber
from utils.logger import get_logger
import config

logger = get_logger(__name__)


def extract_digital(pdf_path: str) -> list[list[list[str]]]:
    """
    Main entry point. Tries pdfplumber first; falls back to camelot
    if pdfplumber finds no tables or very few rows.
    """
    logger.info("Attempting extraction with pdfplumber...")
    tables = _extract_with_pdfplumber(pdf_path)

    if _is_extraction_sufficient(tables):
        logger.info(f"pdfplumber found {len(tables)} usable table(s)")
        return tables

    logger.info("pdfplumber insufficient — falling back to camelot...")
    tables = _extract_with_camelot(pdf_path)
    logger.info(f"camelot found {len(tables)} usable table(s)")
    return tables


def _extract_with_pdfplumber(pdf_path: str) -> list[list[list[str]]]:
    """
    Uses pdfplumber to extract tables page by page.
    pdfplumber is best for PDFs with clearly defined table borders or
    consistent column spacing.
    """
    all_tables = []

    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages):
                # pdfplumber table settings — tuned for financial statements
                table_settings = {
                    "vertical_strategy": "lines",     # follow actual lines
                    "horizontal_strategy": "lines",
                    "snap_tolerance": 3,
                    "join_tolerance": 3,
                    "edge_min_length": 3,
                    "min_words_vertical": 1,
                    "min_words_horizontal": 1,
                }

                tables = page.extract_tables(table_settings)

                if not tables:
                    # Try text-based strategy if line-based finds nothing
                    table_settings["vertical_strategy"] = "text"
                    table_settings["horizontal_strategy"] = "text"
                    tables = page.extract_tables(table_settings)

                for table in tables:
                    # Filter out tiny/empty tables
                    cleaned = _clean_raw_table(table)
                    if len(cleaned) >= config.MIN_TABLE_ROWS:
                        all_tables.append(cleaned)
                        logger.debug(f"  Page {page_num+1}: table with {len(cleaned)} rows")

    except Exception as e:
        logger.error(f"pdfplumber extraction failed: {e}")

    return all_tables


def _extract_with_camelot(pdf_path: str) -> list[list[list[str]]]:
    """
    Uses camelot-py as a fallback. Camelot is slower but better at
    detecting tables in PDFs without explicit border lines (stream mode)
    or with complex spanning cells (lattice mode).
    """
    try:
        import camelot
    except ImportError:
        logger.warning("camelot-py not installed — skipping camelot fallback")
        return []

    all_tables = []
    flavor = config.CAMELOT_FLAVOR  # "lattice" or "stream"

    try:
        tables = camelot.read_pdf(pdf_path, pages="all", flavor=flavor)
        logger.info(f"camelot ({flavor}) found {len(tables)} table(s)")

        for i, table in enumerate(tables):
            df = table.df
            # Convert DataFrame to list-of-lists
            rows = [list(row) for row in df.values.tolist()]
            rows = [[str(cell).strip() for cell in row] for row in rows]
            cleaned = _clean_raw_table(rows)
            if len(cleaned) >= config.MIN_TABLE_ROWS:
                all_tables.append(cleaned)
                logger.debug(f"  Camelot table {i+1}: {len(cleaned)} rows, accuracy={table.parsing_report['accuracy']:.1f}%")

    except Exception as e:
        logger.error(f"camelot extraction failed: {e}")

    # If lattice failed, retry with stream
    if not all_tables and flavor == "lattice":
        logger.info("Retrying camelot with stream flavor...")
        try:
            import camelot
            tables = camelot.read_pdf(pdf_path, pages="all", flavor="stream")
            for table in tables:
                df = table.df
                rows = [[str(cell).strip() for cell in row] for row in df.values.tolist()]
                cleaned = _clean_raw_table(rows)
                if len(cleaned) >= config.MIN_TABLE_ROWS:
                    all_tables.append(cleaned)
        except Exception as e:
            logger.error(f"camelot stream fallback failed: {e}")

    return all_tables


def _clean_raw_table(table: list) -> list[list[str]]:
    """
    Cleans a raw table extracted by pdfplumber or camelot:
    - Removes fully empty rows
    - Strips whitespace from all cells
    - Replaces None with empty string
    """
    cleaned = []
    for row in table:
        if row is None:
            continue
        cleaned_row = [str(cell).strip() if cell is not None else "" for cell in row]
        # Skip rows that are entirely empty
        if any(cell != "" for cell in cleaned_row):
            cleaned.append(cleaned_row)
    return cleaned


def _is_extraction_sufficient(tables: list) -> bool:
    """
    Returns True if pdfplumber found enough content to proceed.
    'Enough' means at least one table with the minimum required rows.
    """
    if not tables:
        return False
    max_rows = max(len(t) for t in tables)
    return max_rows >= config.MIN_TABLE_ROWS
