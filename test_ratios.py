"""
tests/test_ratios.py

Tests for all ratio calculators with known inputs and expected outputs.
These are the most important tests — ratio logic must be exact.
Run with: pytest tests/test_ratios.py -v
"""

import pytest


# ── Fixtures — realistic financial data ───────────────────────────────────────

@pytest.fixture
def sample_income_statement():
    return {
        "revenue":                    45_213.0,
        "cost_of_goods_sold":         28_441.0,
        "gross_profit":               16_772.0,
        "research_and_development":    2_134.0,
        "selling_general_administrative": 6_100.0,
        "operating_expenses":          8_234.0,
        "ebit":                        8_538.0,
        "interest_expense":              412.0,
        "interest_income":               180.0,
        "other_income_expense":          None,
        "ebt":                         8_306.0,
        "tax_expense":                 1_789.0,
        "net_income":                  6_517.0,
        "depreciation_amortization":   1_200.0,
        "shares_outstanding_basic":    None,
        "shares_outstanding_diluted":  None,
        "eps_basic":                   None,
        "eps_diluted":                 None,
    }


@pytest.fixture
def sample_balance_sheet():
    return {
        "cash_and_equivalents":           8_200.0,
        "short_term_investments":         1_500.0,
        "accounts_receivable":            5_800.0,
        "inventory":                      3_200.0,
        "other_current_assets":             900.0,
        "total_current_assets":          19_600.0,
        "property_plant_equipment_net":  12_400.0,
        "goodwill":                       4_100.0,
        "intangible_assets":              1_800.0,
        "other_non_current_assets":         700.0,
        "total_assets":                  38_600.0,
        "accounts_payable":               4_200.0,
        "short_term_debt":                1_000.0,
        "current_portion_long_term_debt":   500.0,
        "other_current_liabilities":      2_100.0,
        "total_current_liabilities":      7_800.0,
        "long_term_debt":                 9_500.0,
        "deferred_tax_liabilities":         600.0,
        "other_non_current_liabilities":    800.0,
        "total_liabilities":             18_700.0,
        "common_stock":                     100.0,
        "retained_earnings":             18_900.0,
        "accumulated_other_comprehensive_income": 900.0,
        "shareholders_equity":           19_900.0,
        "total_liabilities_and_equity":  38_600.0,
    }


@pytest.fixture
def sample_cash_flow():
    return {
        "net_income":                6_517.0,
        "depreciation_amortization": 1_200.0,
        "stock_based_compensation":    350.0,
        "changes_in_working_capital":  -420.0,
        "other_operating_activities":   180.0,
        "operating_cash_flow":        7_827.0,
        "capex":                     -2_100.0,
        "acquisitions":                   0.0,
        "purchases_of_investments":    -500.0,
        "proceeds_from_investments":    300.0,
        "other_investing_activities":     0.0,
        "investing_cash_flow":        -2_300.0,
        "debt_issuance":                  0.0,
        "debt_repayment":              -500.0,
        "dividends_paid":              -800.0,
        "share_repurchases":         -1_200.0,
        "other_financing_activities":     0.0,
        "financing_cash_flow":        -2_500.0,
        "net_change_in_cash":         3_027.0,
    }


# ── Liquidity tests ────────────────────────────────────────────────────────────

class TestLiquidity:

    def test_current_ratio(self, sample_balance_sheet):
        from ratios.liquidity import calculate_liquidity
        result = calculate_liquidity(sample_balance_sheet)
        expected = round(19_600 / 7_800, 4)
        assert result["current_ratio"] == pytest.approx(expected, rel=1e-3)

    def test_quick_ratio(self, sample_balance_sheet):
        from ratios.liquidity import calculate_liquidity
        result = calculate_liquidity(sample_balance_sheet)
        expected = round((19_600 - 3_200) / 7_800, 4)
        assert result["quick_ratio"] == pytest.approx(expected, rel=1e-3)

    def test_cash_ratio(self, sample_balance_sheet):
        from ratios.liquidity import calculate_liquidity
        result = calculate_liquidity(sample_balance_sheet)
        expected = round((8_200 + 1_500) / 7_800, 4)
        assert result["cash_ratio"] == pytest.approx(expected, rel=1e-3)

    def test_missing_current_liabilities_returns_none(self):
        from ratios.liquidity import calculate_liquidity
        bs = {"total_current_assets": 1000, "total_current_liabilities": None,
              "inventory": 200, "cash_and_equivalents": 500,
              "short_term_investments": 0}
        result = calculate_liquidity(bs)
        assert result["current_ratio"] is None
        assert result["quick_ratio"] is None
        assert result["cash_ratio"] is None

    def test_zero_current_liabilities_returns_none(self):
        from ratios.liquidity import calculate_liquidity
        bs = {"total_current_assets": 1000, "total_current_liabilities": 0,
              "inventory": 200, "cash_and_equivalents": 500,
              "short_term_investments": 0}
        result = calculate_liquidity(bs)
        assert result["current_ratio"] is None


# ── Profitability tests ────────────────────────────────────────────────────────

class TestProfitability:

    def test_gross_margin(self, sample_income_statement, sample_balance_sheet, sample_cash_flow):
        from ratios.profitability import calculate_profitability
        result = calculate_profitability(sample_income_statement, sample_balance_sheet, sample_cash_flow)
        expected = round(16_772 / 45_213, 4)
        assert result["gross_margin"] == pytest.approx(expected, rel=1e-3)

    def test_operating_margin(self, sample_income_statement, sample_balance_sheet, sample_cash_flow):
        from ratios.profitability import calculate_profitability
        result = calculate_profitability(sample_income_statement, sample_balance_sheet, sample_cash_flow)
        expected = round(8_538 / 45_213, 4)
        assert result["operating_margin"] == pytest.approx(expected, rel=1e-3)

    def test_net_margin(self, sample_income_statement, sample_balance_sheet, sample_cash_flow):
        from ratios.profitability import calculate_profitability
        result = calculate_profitability(sample_income_statement, sample_balance_sheet, sample_cash_flow)
        expected = round(6_517 / 45_213, 4)
        assert result["net_margin"] == pytest.approx(expected, rel=1e-3)

    def test_ebitda(self, sample_income_statement, sample_balance_sheet, sample_cash_flow):
        from ratios.profitability import calculate_profitability
        result = calculate_profitability(sample_income_statement, sample_balance_sheet, sample_cash_flow)
        assert result["ebitda"] == pytest.approx(8_538 + 1_200, rel=1e-3)

    def test_roa(self, sample_income_statement, sample_balance_sheet, sample_cash_flow):
        from ratios.profitability import calculate_profitability
        result = calculate_profitability(sample_income_statement, sample_balance_sheet, sample_cash_flow)
        expected = round(6_517 / 38_600, 4)
        assert result["roa"] == pytest.approx(expected, rel=1e-3)

    def test_roe(self, sample_income_statement, sample_balance_sheet, sample_cash_flow):
        from ratios.profitability import calculate_profitability
        result = calculate_profitability(sample_income_statement, sample_balance_sheet, sample_cash_flow)
        expected = round(6_517 / 19_900, 4)
        assert result["roe"] == pytest.approx(expected, rel=1e-3)

    def test_missing_revenue_returns_none_margins(self):
        from ratios.profitability import calculate_profitability
        is_ = {"revenue": None, "gross_profit": 1000, "ebit": 500,
               "net_income": 300, "depreciation_amortization": 100}
        bs  = {"total_assets": 5000, "shareholders_equity": 2000,
               "total_current_liabilities": 1000}
        cf  = {"depreciation_amortization": 100}
        result = calculate_profitability(is_, bs, cf)
        assert result["gross_margin"] is None
        assert result["operating_margin"] is None
        assert result["net_margin"] is None


# ── Leverage tests ─────────────────────────────────────────────────────────────

class TestLeverage:

    def test_total_debt(self, sample_balance_sheet, sample_income_statement):
        from ratios.leverage import calculate_leverage
        result = calculate_leverage(sample_balance_sheet, sample_income_statement)
        expected = 1_000 + 500 + 9_500  # std + cpltd + ltd
        assert result["total_debt"] == pytest.approx(expected, rel=1e-3)

    def test_net_debt(self, sample_balance_sheet, sample_income_statement):
        from ratios.leverage import calculate_leverage
        result = calculate_leverage(sample_balance_sheet, sample_income_statement)
        expected = (1_000 + 500 + 9_500) - 8_200
        assert result["net_debt"] == pytest.approx(expected, rel=1e-3)

    def test_interest_coverage(self, sample_balance_sheet, sample_income_statement):
        from ratios.leverage import calculate_leverage
        result = calculate_leverage(sample_balance_sheet, sample_income_statement)
        expected = round(8_538 / 412, 4)
        assert result["interest_coverage"] == pytest.approx(expected, rel=1e-3)

    def test_debt_to_equity(self, sample_balance_sheet, sample_income_statement):
        from ratios.leverage import calculate_leverage
        result = calculate_leverage(sample_balance_sheet, sample_income_statement)
        total_debt = 1_000 + 500 + 9_500
        expected = round(total_debt / 19_900, 4)
        assert result["debt_to_equity"] == pytest.approx(expected, rel=1e-3)


# ── Efficiency tests ───────────────────────────────────────────────────────────

class TestEfficiency:

    def test_asset_turnover(self, sample_income_statement, sample_balance_sheet):
        from ratios.efficiency import calculate_efficiency
        result = calculate_efficiency(sample_income_statement, sample_balance_sheet)
        expected = round(45_213 / 38_600, 4)
        assert result["asset_turnover"] == pytest.approx(expected, rel=1e-3)

    def test_dso(self, sample_income_statement, sample_balance_sheet):
        from ratios.efficiency import calculate_efficiency
        result = calculate_efficiency(sample_income_statement, sample_balance_sheet)
        rt = 45_213 / 5_800
        expected = round(365 / rt, 1)
        assert result["days_sales_outstanding"] == pytest.approx(expected, rel=1e-2)

    def test_cash_conversion_cycle(self, sample_income_statement, sample_balance_sheet):
        from ratios.efficiency import calculate_efficiency
        result = calculate_efficiency(sample_income_statement, sample_balance_sheet)
        # CCC = DSO + DIO - DPO — just verify it's computed when all three present
        assert result["cash_conversion_cycle"] is not None
        assert isinstance(result["cash_conversion_cycle"], float)

    def test_missing_inventory_nulls_dio(self, sample_income_statement, sample_balance_sheet):
        from ratios.efficiency import calculate_efficiency
        bs = dict(sample_balance_sheet)
        bs["inventory"] = None
        result = calculate_efficiency(sample_income_statement, bs)
        assert result["days_inventory_outstanding"] is None
        assert result["cash_conversion_cycle"] is None


# ── Cash flow tests ────────────────────────────────────────────────────────────

class TestCashFlow:

    def test_free_cash_flow(self, sample_cash_flow, sample_income_statement, sample_balance_sheet):
        from ratios.cashflow import calculate_cashflow_ratios
        result = calculate_cashflow_ratios(sample_cash_flow, sample_income_statement, sample_balance_sheet)
        expected = round(7_827 - abs(-2_100), 2)
        assert result["free_cash_flow"] == pytest.approx(expected, rel=1e-3)

    def test_ocf_to_net_income(self, sample_cash_flow, sample_income_statement, sample_balance_sheet):
        from ratios.cashflow import calculate_cashflow_ratios
        result = calculate_cashflow_ratios(sample_cash_flow, sample_income_statement, sample_balance_sheet)
        expected = round(7_827 / 6_517, 4)
        assert result["ocf_to_net_income"] == pytest.approx(expected, rel=1e-3)

    def test_fcf_margin(self, sample_cash_flow, sample_income_statement, sample_balance_sheet):
        from ratios.cashflow import calculate_cashflow_ratios
        result = calculate_cashflow_ratios(sample_cash_flow, sample_income_statement, sample_balance_sheet)
        fcf = 7_827 - 2_100
        expected = round(fcf / 45_213, 4)
        assert result["fcf_margin"] == pytest.approx(expected, rel=1e-3)


# ── calculator integration test ───────────────────────────────────────────────

class TestCalculator:

    def test_calculate_all_ratios_returns_all_categories(
        self, sample_income_statement, sample_balance_sheet, sample_cash_flow
    ):
        from ratios.calculator import calculate_all_ratios
        schema = {
            "income_statement": sample_income_statement,
            "balance_sheet":    sample_balance_sheet,
            "cash_flow":        sample_cash_flow,
        }
        result = calculate_all_ratios(schema)
        assert "liquidity" in result
        assert "profitability" in result
        assert "leverage" in result
        assert "efficiency" in result
        assert "cash_flow" in result

    def test_no_crash_on_all_none_inputs(self):
        from ratios.calculator import calculate_all_ratios
        schema = {
            "income_statement": {k: None for k in ["revenue", "net_income", "ebit",
                                                    "gross_profit", "cost_of_goods_sold",
                                                    "interest_expense", "depreciation_amortization"]},
            "balance_sheet":    {k: None for k in ["total_assets", "total_current_assets",
                                                    "total_current_liabilities", "shareholders_equity",
                                                    "inventory", "accounts_receivable",
                                                    "accounts_payable", "cash_and_equivalents",
                                                    "long_term_debt", "short_term_debt",
                                                    "current_portion_long_term_debt",
                                                    "total_liabilities", "short_term_investments"]},
            "cash_flow":        {k: None for k in ["operating_cash_flow", "capex",
                                                    "debt_repayment", "depreciation_amortization"]},
        }
        result = calculate_all_ratios(schema)
        # All ratios should be None — no crash
        for category, group in result.items():
            for key, val in group.items():
                # total_debt and net_debt default to 0.0 when all debt fields are None
                if key not in ("total_debt", "net_debt"):
                    assert val is None, f"{category}.{key} should be None but got {val}"
