"""
tests/test_parsing.py

Tests for table parsing, numeric cleaning, label normalization,
and schema building.
Run with: pytest tests/test_parsing.py -v
"""

import pytest


# ── numeric_cleaner tests ──────────────────────────────────────────────────────

class TestNumericCleaner:

    def test_plain_integer(self):
        from utils.numeric_cleaner import clean_numeric
        assert clean_numeric("1234") == 1234.0

    def test_comma_thousands(self):
        from utils.numeric_cleaner import clean_numeric
        assert clean_numeric("1,234,567") == 1_234_567.0

    def test_parenthetical_negative(self):
        from utils.numeric_cleaner import clean_numeric
        assert clean_numeric("(1,234)") == -1234.0

    def test_parenthetical_negative_with_decimal(self):
        from utils.numeric_cleaner import clean_numeric
        assert clean_numeric("(45,213.5)") == -45_213.5

    def test_currency_symbol(self):
        from utils.numeric_cleaner import clean_numeric
        assert clean_numeric("$4,521") == 4521.0

    def test_euro_symbol(self):
        from utils.numeric_cleaner import clean_numeric
        assert clean_numeric("€1,200") == 1200.0

    def test_footnote_superscript(self):
        from utils.numeric_cleaner import clean_numeric
        assert clean_numeric("4,521¹") == 4521.0

    def test_percentage_stripped(self):
        from utils.numeric_cleaner import clean_numeric
        assert clean_numeric("12.3%") == 12.3

    def test_dash_returns_zero(self):
        from utils.numeric_cleaner import clean_numeric
        assert clean_numeric("—") == 0.0
        assert clean_numeric("-") == 0.0
        assert clean_numeric("–") == 0.0

    def test_nil_returns_zero(self):
        from utils.numeric_cleaner import clean_numeric
        assert clean_numeric("nil") == 0.0
        assert clean_numeric("NIL") == 0.0

    def test_empty_string_returns_none(self):
        from utils.numeric_cleaner import clean_numeric
        assert clean_numeric("") is None

    def test_none_input_returns_none(self):
        from utils.numeric_cleaner import clean_numeric
        assert clean_numeric(None) is None

    def test_text_label_returns_none(self):
        from utils.numeric_cleaner import clean_numeric
        assert clean_numeric("Revenue") is None

    def test_asterisk_footnote(self):
        from utils.numeric_cleaner import clean_numeric
        assert clean_numeric("3,200**") == 3200.0

    def test_decimal_value(self):
        from utils.numeric_cleaner import clean_numeric
        assert clean_numeric("3.14") == pytest.approx(3.14)

    def test_negative_plain(self):
        from utils.numeric_cleaner import clean_numeric
        assert clean_numeric("-500") == -500.0


# ── table_parser tests ────────────────────────────────────────────────────────

class TestTableParser:

    def _make_raw_table(self):
        return [
            ["",          "Year ended December 31,", "",         ""],
            ["",          "2023",                    "2022",     "2021"],
            ["Revenue",   "45,213",                  "39,881",   "35,102"],
            ["Cost of goods sold", "(28,441)",        "(25,100)", "(22,400)"],
            ["Gross profit",       "16,772",          "14,781",   "12,702"],
            ["Net income", "6,517",                   "5,810",    "4,230"],
        ]

    def test_finds_periods(self):
        from parsing.table_parser import parse_raw_tables
        tables = parse_raw_tables([self._make_raw_table()])
        assert len(tables) == 1
        assert "2023" in tables[0]["periods"]
        assert "2022" in tables[0]["periods"]

    def test_parses_row_labels(self):
        from parsing.table_parser import parse_raw_tables
        tables = parse_raw_tables([self._make_raw_table()])
        labels = [row["label"] for row in tables[0]["rows"]]
        assert "Revenue" in labels

    def test_parses_numeric_values(self):
        from parsing.table_parser import parse_raw_tables
        tables = parse_raw_tables([self._make_raw_table()])
        revenue_row = next(r for r in tables[0]["rows"] if r["label"] == "Revenue")
        assert revenue_row["values"]["2023"] == pytest.approx(45_213.0)

    def test_parenthetical_negative_in_table(self):
        from parsing.table_parser import parse_raw_tables
        tables = parse_raw_tables([self._make_raw_table()])
        cogs_row = next(
            (r for r in tables[0]["rows"] if "cost" in r["label"].lower()), None
        )
        if cogs_row:
            assert cogs_row["values"]["2023"] == pytest.approx(-28_441.0)

    def test_empty_table_skipped(self):
        from parsing.table_parser import parse_raw_tables
        result = parse_raw_tables([[]])
        assert result == []

    def test_no_year_header_skipped(self):
        from parsing.table_parser import parse_raw_tables
        table = [
            ["Item", "Value", "Notes"],
            ["Revenue", "45,000", "See footnote 3"],
        ]
        result = parse_raw_tables([table])
        assert result == []


# ── label_normalizer tests ────────────────────────────────────────────────────

class TestLabelNormalizer:

    def _make_parsed_tables(self, labels):
        """Helper: creates minimal parsed table structure with given labels."""
        rows = [
            {"label": label, "values": {"2023": 1000.0}, "is_subtotal": False}
            for label in labels
        ]
        return [{"headers": ["Label", "2023"], "periods": ["2023"], "rows": rows}]

    def test_exact_match_revenue(self):
        from parsing.label_normalizer import normalize_labels
        tables = self._make_parsed_tables(["Total revenue"])
        result = normalize_labels(tables, llm=None)
        assert result[0]["rows"][0]["schema_key"] == "revenue"

    def test_case_insensitive_match(self):
        from parsing.label_normalizer import normalize_labels
        tables = self._make_parsed_tables(["TOTAL REVENUE"])
        result = normalize_labels(tables, llm=None)
        assert result[0]["rows"][0]["schema_key"] == "revenue"

    def test_substring_match(self):
        from parsing.label_normalizer import normalize_labels
        tables = self._make_parsed_tables(["Net income attributable to shareholders"])
        result = normalize_labels(tables, llm=None)
        assert result[0]["rows"][0]["schema_key"] == "net_income"

    def test_unmatched_label_returns_none_without_llm(self):
        from parsing.label_normalizer import normalize_labels
        tables = self._make_parsed_tables(["Some completely unknown line item xyz"])
        result = normalize_labels(tables, llm=None)
        assert result[0]["rows"][0]["schema_key"] is None

    def test_cogs_variations(self):
        from parsing.label_normalizer import normalize_labels
        for label in ["Cost of goods sold", "Cost of sales", "Cost of revenue", "COGS"]:
            tables = self._make_parsed_tables([label])
            result = normalize_labels(tables, llm=None)
            assert result[0]["rows"][0]["schema_key"] == "cost_of_goods_sold", \
                f"Failed for label: '{label}'"

    def test_multiple_tables(self):
        from parsing.label_normalizer import normalize_labels
        tables = [
            {
                "headers": ["Label", "2023"],
                "periods": ["2023"],
                "rows": [{"label": "Net income", "values": {"2023": 6517.0}, "is_subtotal": False}]
            },
            {
                "headers": ["Label", "2023"],
                "periods": ["2023"],
                "rows": [{"label": "Total assets", "values": {"2023": 38600.0}, "is_subtotal": False}]
            },
        ]
        result = normalize_labels(tables, llm=None)
        assert result[0]["rows"][0]["schema_key"] == "net_income"
        assert result[1]["rows"][0]["schema_key"] == "total_assets"


# ── schema_builder tests ──────────────────────────────────────────────────────

class TestSchemaBuilder:

    def _make_normalized_tables(self):
        return [
            {
                "headers": ["Label", "2023", "2022"],
                "periods": ["2023", "2022"],
                "rows": [
                    {"label": "Revenue",    "schema_key": "revenue",    "values": {"2023": 45213.0, "2022": 39881.0}, "is_subtotal": False},
                    {"label": "Net income", "schema_key": "net_income", "values": {"2023": 6517.0,  "2022": 5810.0},  "is_subtotal": False},
                    {"label": "Total assets","schema_key": "total_assets","values": {"2023": 38600.0, "2022": 35000.0},"is_subtotal": False},
                    {"label": "Op. cash flow","schema_key": "operating_cash_flow","values": {"2023": 7827.0, "2022": 6900.0},"is_subtotal": False},
                ],
            }
        ]

    def test_picks_most_recent_period(self):
        from parsing.schema_builder import build_schema
        tables = self._make_normalized_tables()
        schema = build_schema(tables)
        assert schema["period"] == "2023"

    def test_revenue_populated(self):
        from parsing.schema_builder import build_schema
        tables = self._make_normalized_tables()
        schema = build_schema(tables)
        assert schema["income_statement"]["revenue"] == pytest.approx(45_213.0)

    def test_total_assets_in_balance_sheet(self):
        from parsing.schema_builder import build_schema
        tables = self._make_normalized_tables()
        schema = build_schema(tables)
        assert schema["balance_sheet"]["total_assets"] == pytest.approx(38_600.0)

    def test_operating_cf_in_cash_flow(self):
        from parsing.schema_builder import build_schema
        tables = self._make_normalized_tables()
        schema = build_schema(tables)
        assert schema["cash_flow"]["operating_cash_flow"] == pytest.approx(7_827.0)

    def test_company_and_period_override(self):
        from parsing.schema_builder import build_schema
        tables = self._make_normalized_tables()
        schema = build_schema(tables, company="Acme Corp", period="FY2023")
        assert schema["company"] == "Acme Corp"
        assert schema["period"] == "FY2023"

    def test_all_periods_captured(self):
        from parsing.schema_builder import build_schema
        tables = self._make_normalized_tables()
        schema = build_schema(tables)
        assert "2023" in schema["all_periods"]
        assert "2022" in schema["all_periods"]
