# -*- coding: utf-8 -*-
"""
Unit tests cho Industrial Park SOTP Engine (scripts/engines/ip_sotp_engine.py).
Kiểm tra:
- Khấu trừ NCI khỏi Vốn CSH (Rule R-02).
- Không tính doanh thu chưa thực hiện dài hạn (Mã 336) vào nợ vay tài chính khi tính EV -> Equity.
- Định giá NPV từng dự án KCN và tiện ích thủy điện/BOT.
- Tính Z''-Score 4 biến và Sloan Accruals.
"""
import pytest
from scripts.engines.ip_sotp_engine import IndustrialParkSOTPEngine


@pytest.fixture
def sample_ip_setup():
    macro_cfg = {
        "as_of_date": "2026-10-30",
        "risk_free_rate_rf": 0.028,
        "equity_risk_premium_erp": 0.075,
        "standard_corporate_tax": 0.20,
        "g_cap_limit": 0.028,
    }
    ticker_cfg = {
        "symbol": "TEST_IDC",
        "archetype": "HEAVY_ASSET",
        "forensic_adjustments": {
            "deduct_nci_from_equity": True,
            "exclude_unearned_revenue_from_debt": True,
            "bonus_welfare_fund_haircut": 0.05,
            "esop_annual_dilution_rate": 0.0,
        },
        "cost_of_capital": {
            "beta": 1.05,
            "pre_tax_cost_of_debt": 0.07,
            "target_debt_to_capital": 0.25,
            "effective_tax_rate": 0.175,
        },
        "sotp_components": {
            "industrial_parks": [
                {
                    "id": "IP-1",
                    "name": "KCN Alpha",
                    "remaining_leasable_ha": 100.0,
                    "avg_lease_price_usd_sqm": 150.0,
                    "ebitda_margin": 0.60,
                    "absorption_years": 4,
                }
            ],
            "utilities_and_bot": [
                {
                    "id": "UT-1",
                    "name": "Thủy điện Beta",
                    "valuation_method": "DCF_FCFF",
                    "normalized_annual_fcff_bn_vnd": 200.0,
                    "terminal_growth_g": 0.02,
                }
            ],
        },
        "scenarios": {
            "base": {"usd_vnd_rate": 25400, "lease_price_growth": 0.04, "wacc_shift": 0.0, "sotp_discount": 0.10},
            "bull": {"usd_vnd_rate": 25600, "lease_price_growth": 0.06, "wacc_shift": -0.01, "sotp_discount": 0.00},
            "bear": {"usd_vnd_rate": 25000, "lease_price_growth": 0.01, "wacc_shift": 0.015, "sotp_discount": 0.20},
            "severe": {"usd_vnd_rate": 24500, "lease_price_growth": 0.0, "wacc_shift": 0.025, "sotp_discount": 0.35},
        },
        "risk_thresholds": {"max_sloan_ratio": 0.12, "min_z_double_prime": 2.0},
    }
    filing_data = {
        "period": "2025",
        "total_assets": 20_000_000_000_000.0,
        "total_liabilities_and_equity": 20_000_000_000_000.0,
        "total_equity": 8_000_000_000_000.0,
        "non_controlling_interest": 1_500_000_000_000.0,
        "revenue_ttm": 8_000_000_000_000.0,
        "net_income_attributable_to_parent": 1_800_000_000_000.0,
        "operating_cash_flow_ttm": 2_000_000_000_000.0,
        "current_assets": 9_000_000_000_000.0,
        "current_liabilities": 5_000_000_000_000.0,
        "retained_earnings": 3_000_000_000_000.0,
        "ebit_ttm": 2_500_000_000_000.0,
        "short_term_debt": 2_000_000_000_000.0,
        "long_term_debt": 3_000_000_000_000.0,
        "unearned_revenue_long_term": 5_000_000_000_000.0,
        "cash_and_equivalents": 6_000_000_000_000.0,
        "source_file": "BCTC_TEST_IDC_2025.pdf",
    }
    market_data = {
        "close_price": 45000.0,
        "ma50_price": 42000.0,
        "shares_outstanding": 330_000_000.0,
    }
    return macro_cfg, ticker_cfg, filing_data, market_data


def test_ip_strict_bvps_deducts_nci(sample_ip_setup):
    macro, ticker, filing, market = sample_ip_setup
    engine = IndustrialParkSOTPEngine("TEST_IDC", macro, ticker, filing, market)
    strict_bvps = engine.compute_strict_bvps()
    # (8T - 1.5T) / 330M = 19,696.97 VND
    assert round(strict_bvps, 2) == 19_696.97


def test_ip_sotp_valuation_monotonic(sample_ip_setup):
    macro, ticker, filing, market = sample_ip_setup
    engine = IndustrialParkSOTPEngine("TEST_IDC", macro, ticker, filing, market)
    out = engine.run_valuation()
    assert out.fair_value_base is not None
    assert out.fair_value_bull is not None
    assert out.fair_value_bear is not None
    assert out.fair_value_severe is not None
    assert out.fair_value_bull >= out.fair_value_base >= out.fair_value_bear >= out.fair_value_severe


def test_ip_altman_z_score_recomputed(sample_ip_setup):
    macro, ticker, filing, market = sample_ip_setup
    engine = IndustrialParkSOTPEngine("TEST_IDC", macro, ticker, filing, market)
    sloan, z_score = engine.evaluate_ip_forensic_health()
    # ta = 20T, ca = 9T, cl = 5T -> wc = 4T -> x1 = 0.2
    # re = 3T -> x2 = 0.15
    # ebit = 2.5T -> x3 = 0.125
    # parent_eq = 6.5T, total_liab = 12T -> x4 = 6.5/12 = 0.541667
    # z = 6.56*0.2 + 3.26*0.15 + 6.72*0.125 + 1.05*0.541667 = 1.312 + 0.489 + 0.840 + 0.56875 = 3.2098
    assert z_score > 3.0
    assert engine._last_z_components["x1"] == 0.2
