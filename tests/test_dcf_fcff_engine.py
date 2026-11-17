# ====================================================================
# TEST SUITE: NON-FINANCIAL DCF ENGINE & RULES R-01 -> R-07
# ====================================================================
import pytest
from scripts.engines.dcf_fcff_engine import NonFinancialDCFEngine


@pytest.fixture
def macro_config():
    return {
        "as_of_date": "2026-10-30",
        "risk_free_rate_rf": 0.028,
        "equity_risk_premium_erp": 0.075,
        "standard_corporate_tax": 0.200,
        "customer_advance_embedded_margin": 0.250
    }


@pytest.fixture
def fpt_mock_setup():
    cfg = {
        "icb_sector": "Technology",
        "forensic_adjustments": {
            "deduct_nci_from_equity": True,
            "strip_non_operating_gains": True,
            "bonus_welfare_fund_haircut": 0.085,
            "esop_annual_dilution_rate": 0.005
        },
        "cost_of_capital": {
            "beta": 0.95,
            "pre_tax_cost_of_debt": 0.055,
            "target_debt_to_capital": 0.15,
            "effective_tax_rate": 0.155
        },
        "dcf_parameters": {
            "stage1_years": 5,
            "stage2_years": 5,
            "terminal_growth_g": 0.025,
            "reinvestment_efficiency_sales_to_capital": 2.40,
            "scenarios": {
                "base":   {"rev_cagr_s1": 0.185, "rev_cagr_s2": 0.130, "target_ebit_margin": 0.195, "wacc_shift": 0.000},
                "bull":   {"rev_cagr_s1": 0.220, "rev_cagr_s2": 0.155, "target_ebit_margin": 0.210, "wacc_shift": -0.005},
                "bear":   {"rev_cagr_s1": 0.140, "rev_cagr_s2": 0.100, "target_ebit_margin": 0.175, "wacc_shift": 0.010},
                "severe": {"rev_cagr_s1": 0.100, "rev_cagr_s2": 0.070, "target_ebit_margin": 0.155, "wacc_shift": 0.020}
            }
        },
        "risk_thresholds": {
            "invalidation_ebit_margin": 0.150,
            "max_sloan_ratio": 0.100,
            "min_z_double_prime": 2.60
        }
    }
    filing = {
        "period": "2025/2026",
        "total_assets": 65000e9,
        "total_liabilities_and_equity": 65000e9,
        "total_equity": 35000e9,
        "non_controlling_interest": 5000e9,  # VCSH cổ đông mẹ thực = 30,000 tỷ
        "current_assets": 38000e9,
        "current_liabilities": 22000e9,
        "retained_earnings": 14000e9,
        "revenue_ttm": 58000e9,
        "ebit_ttm": 11000e9,
        "net_income_attributable_to_parent": 8000e9,
        "non_operating_one_off_gains_after_tax": 500e9,  # Lãi bất thường cần loại bỏ
        "operating_cash_flow_ttm": 9200e9,
        "cash_and_equivalents": 18000e9,
        "total_debt": 9000e9
    }
    market = {
        "close_price": 115000.0,
        "ma50_price": 110000.0,
        "shares_outstanding": 1460e6
    }
    return cfg, filing, market


def test_r01_missing_filing_data_locks_signal(macro_config, fpt_mock_setup):
    cfg, filing, market = fpt_mock_setup
    del filing["operating_cash_flow_ttm"]

    engine = NonFinancialDCFEngine("FPT", macro_config, cfg, filing, market)
    res = engine.run_valuation()

    assert "[CHƯA XÁC MINH]" in res.flags
    assert "UNVERIFIED_FILING_DATA" in res.gate_reasons
    assert res.fair_value_base is None
    assert res.signal_stance == "CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI"


def test_r01_balance_sheet_cross_footing_mismatch(macro_config, fpt_mock_setup):
    cfg, filing, market = fpt_mock_setup
    filing["total_assets"] = 65500e9  # Lệch 500 tỷ so với Tổng Nguồn vốn

    engine = NonFinancialDCFEngine("FPT", macro_config, cfg, filing, market)
    res = engine.run_valuation()

    assert "[LỖI CÂN ĐỐI KẾ TOÁN CROSS-FOOTING]" in res.flags
    assert "BALANCE_SHEET_MISMATCH" in res.gate_reasons
    assert res.fair_value_base is None


def test_r02_strict_bvps_deducts_nci(macro_config, fpt_mock_setup):
    cfg, filing, market = fpt_mock_setup
    engine = NonFinancialDCFEngine("FPT", macro_config, cfg, filing, market)
    res = engine.run_valuation()

    # Total equity = 35,000 tỷ, NCI = 5,000 tỷ -> Parent equity = 30,000 tỷ
    # Shares = 1,460 triệu CP -> BVPS = 30,000 tỷ / 1,460 triệu = 20,547.95
    expected_strict_bvps = round((35000e9 - 5000e9) / 1460e6, 2)
    naive_wrong_bvps = round(35000e9 / 1460e6, 2)

    assert res.bvps_strict == expected_strict_bvps
    assert res.bvps_strict < naive_wrong_bvps


def test_r03_core_earnings_strips_one_off_and_welfare_fund(macro_config, fpt_mock_setup):
    cfg, filing, market = fpt_mock_setup
    engine = NonFinancialDCFEngine("FPT", macro_config, cfg, filing, market)
    res = engine.run_valuation()

    # LNST mẹ (8000 tỷ) - Lãi đột biến (500 tỷ) = 7500 tỷ
    # Trừ tiếp 8.5% quỹ KTPL và 0.5% pha loãng ESOP
    expected_core_ni = (8000e9 - 500e9) * (1.0 - 0.085) * (1.0 - 0.005)
    expected_eps = round(expected_core_ni / 1460e6, 2)

    assert res.eps_core == expected_eps


def test_r04_four_scenarios_monotonic_order(macro_config, fpt_mock_setup):
    cfg, filing, market = fpt_mock_setup
    engine = NonFinancialDCFEngine("FPT", macro_config, cfg, filing, market)
    res = engine.run_valuation()

    assert res.fair_value_bull > res.fair_value_base > res.fair_value_bear > res.fair_value_severe
    assert res.invalidation_price == res.fair_value_severe


def test_r06_high_sloan_accrual_locks_signal(macro_config, fpt_mock_setup):
    cfg, filing, market = fpt_mock_setup
    # Giả lập dòng tiền kinh doanh âm nặng khiến Sloan Ratio vượt trần 10%
    filing["operating_cash_flow_ttm"] = -1500e9

    engine = NonFinancialDCFEngine("FPT", macro_config, cfg, filing, market)
    res = engine.run_valuation()

    assert "[CẢNH BÁO DỒN TÍCH SLOAN CAO]" in res.flags
    assert "ACCOUNTING_ACCRUAL_WARNING" in res.gate_reasons
    assert res.signal_stance == "CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI"


def test_r07_price_below_ma50_blocks_positive_signal(macro_config, fpt_mock_setup):
    cfg, filing, market = fpt_mock_setup
    market["close_price"] = 100000.0  # Rất rẻ (MOS cao) nhưng nằm dưới MA50 (120,000)
    market["ma50_price"] = 120000.0

    engine = NonFinancialDCFEngine("FPT", macro_config, cfg, filing, market)
    res = engine.run_valuation()

    assert "PRICE_BELOW_MA50" in res.gate_reasons
    assert res.signal_stance == "CHƯA CÓ TÍN HIỆU: THỊ GIÁ DƯỚI MA50"
