"""
tests/test_ingestion.py

Tests for PDF classification and table extraction.
Run with: pytest tests/test_ingestion.py -v
"""

import os
import pytest

SAMPLE_DIR = os.path.join(os.path.dirname(__file__), "sample_pdfs")


# ── pdf_classifier tests ───────────────────────────────────────────────────────

class TestPdfClassifier:

    def test_classify_digital_pdf(self):
        """A text-embedded PDF should be classified as digital."""
        from ingestion.pdf_classifier import classify_pdf
        pdf_path = os.path.join(SAMPLE_DIR, "digital_sample.pdf")
        if not os.path.exists(pdf_path):
            pytest.skip("sample_pdfs/digital_sample.pdf not present")
        result = classify_pdf(pdf_path)
        assert result == "digital"

    def test_classify_scanned_pdf(self):
        """An image-only PDF should be classified as scanned."""
        from ingestion.pdf_classifier import classify_pdf
        pdf_path = os.path.join(SAMPLE_DIR, "scanned_sample.pdf")
        if not os.path.exists(pdf_path):
            pytest.skip("sample_pdfs/scanned_sample.pdf not present")
        result = classify_pdf(pdf_path)
        assert result == "scanned"

    def test_nonexistent_file_raises(self):
        from ingestion.pdf_classifier import classify_pdf
        with pytest.raises(Exception):
            classify_pdf("/tmp/does_not_exist.pdf")

    def test_get_page_count(self):
        from ingestion.pdf_classifier import get_page_count
        pdf_path = os.path.join(SAMPLE_DIR, "digital_sample.pdf")
        if not os.path.exists(pdf_path):
            pytest.skip("sample_pdfs/digital_sample.pdf not present")
        count = get_page_count(pdf_path)
        assert isinstance(count, int)
        assert count > 0


# ── digital_extractor tests ────────────────────────────────────────────────────

class TestDigitalExtractor:

    def test_returns_list(self):
        from ingestion.digital_extractor import extract_digital
        pdf_path = os.path.join(SAMPLE_DIR, "digital_sample.pdf")
        if not os.path.exists(pdf_path):
            pytest.skip("sample_pdfs/digital_sample.pdf not present")
        tables = extract_digital(pdf_path)
        assert isinstance(tables, list)

    def test_tables_are_nonempty(self):
        from ingestion.digital_extractor import extract_digital
        pdf_path = os.path.join(SAMPLE_DIR, "digital_sample.pdf")
        if not os.path.exists(pdf_path):
            pytest.skip("sample_pdfs/digital_sample.pdf not present")
        tables = extract_digital(pdf_path)
        assert len(tables) > 0
        for table in tables:
            assert isinstance(table, list)
            assert len(table) > 0

    def test_clean_raw_table_removes_empty_rows(self):
        from ingestion.digital_extractor import _clean_raw_table
        raw = [
            ["Revenue", "2023", "2022"],
            [None, None, None],
            ["Net income", "500", "400"],
            ["", "", ""],
        ]
        cleaned = _clean_raw_table(raw)
        assert len(cleaned) == 2
        assert cleaned[0][0] == "Revenue"
        assert cleaned[1][0] == "Net income"

    def test_clean_raw_table_strips_whitespace(self):
        from ingestion.digital_extractor import _clean_raw_table
        raw = [["  Revenue  ", " 1,234 ", "  "], ["Cost ", " 500", ""]]
        cleaned = _clean_raw_table(raw)
        assert cleaned[0][0] == "Revenue"
        assert cleaned[0][1] == "1,234"
