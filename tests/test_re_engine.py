# -*- coding: utf-8 -*-
"""
Unit tests cho Real Estate Heavy Asset Engine (RealEstateRNAVEngine)
Tuân thủ chuẩn mực kiểm toán v2.2:
- Tách NCI khỏi vốn chủ sở hữu (Rule R-02).
- Điều chỉnh pháp y tồn kho dở dang, BCC và người mua trả trước.
- Đánh giá chiết khấu pháp lý dự án (CLEAR_HANDOVER, IN_PROGRESS_1_500, LEGAL_BOTTLENECK).
- Tính đúng Z''-Score 4 biến.
"""
import pytest
from scripts.engines.re_rnav_pb_engine import RealEstateRNAVEngine


@pytest.fixture
def sample_re_setup():
    macro_cfg = {
        "as_of_date": "2026-10-30",
        "risk_free_rate_rf": 0.028,
        "equity_risk_premium_erp": 0.075,
        "standard_corporate_tax": 0.20,
        "valuation_blend": {"rnav_weight": 0.70, "adjusted_pb_weight": 0.30},
        "customer_advance_embedded_margin": 0.25,
    }
    ticker_cfg = {
        "symbol": "TEST_RE",
        "archetype": "HEAVY_ASSET",
        "forensic_adjustments": {
            "deduct_nci_from_equity": True,
            "bonus_welfare_fund_haircut": 0.02,
            "esop_annual_dilution_rate": 0.01,
            "stalled_inventory_haircut": 0.10,
            "other_receivables_provision_rate": 0.05,
        },
        "cost_of_capital": {
            "beta": 1.20,
            "pre_tax_cost_of_debt": 0.09,
            "target_debt_to_capital": 0.30,
            "terminal_growth_g": 0.03,
        },
        "forensic_thresholds": {
            "max_net_debt_to_equity": 1.0,
            "min_cash_to_short_term_debt": 0.40,
            "min_pre_sales_to_inventory": 0.10,
            "min_z_double_prime": 2.0,
        },
        "project_pipeline": [
            {
                "id": "P1",
                "name": "Project Alpha",
                "ownership_stake": 1.0,
                "legal_status": "CLEAR_HANDOVER",
                "base_npv_bn_vnd": 10000,
                "absorption_years": 3,
            },
            {
                "id": "P2",
                "name": "Project Beta",
                "ownership_stake": 0.8,
                "legal_status": "LEGAL_BOTTLENECK",
                "base_npv_bn_vnd": 5000,
                "absorption_years": 5,
            },
        ],
        "scenarios": {
            "base": {"rnav_discount": 0.15, "wacc_shift": 0.0, "delay_years": 0.0, "target_adj_pb": 1.5},
            "bull": {"rnav_discount": 0.05, "wacc_shift": -0.01, "delay_years": 0.0, "target_adj_pb": 1.8},
            "bear": {"rnav_discount": 0.30, "wacc_shift": 0.015, "delay_years": 1.0, "target_adj_pb": 1.1},
            "severe": {"rnav_discount": 0.45, "wacc_shift": 0.025, "delay_years": 2.0, "target_adj_pb": 0.8},
        },
    }
    filing_data = {
        "period": "2025",
        "total_assets": 100_000_000_000_000.0,
        "total_liabilities_and_equity": 100_000_000_000_000.0,
        "total_equity": 40_000_000_000_000.0,
        "non_controlling_interest": 5_000_000_000_000.0,
        "current_assets": 60_000_000_000_000.0,
        "current_liabilities": 30_000_000_000_000.0,
        "retained_earnings": 15_000_000_000_000.0,
        "ebit_ttm": 8_000_000_000_000.0,
        "net_income_attributable_to_parent": 6_000_000_000_000.0,
        "operating_cash_flow_ttm": 4_000_000_000_000.0,
        "inventories_real_estate": 20_000_000_000_000.0,
        "other_receivables_bcc": 5_000_000_000_000.0,
        "short_term_customer_advances": 10_000_000_000_000.0,
        "cash_and_equivalents": 8_000_000_000_000.0,
        "short_term_debt": 10_000_000_000_000.0,
        "long_term_debt": 15_000_000_000_000.0,
        "source_file": "BCTC_TEST_RE_2025.pdf",
    }
    market_data = {
        "close_price": 30000.0,
        "ma50_price": 28000.0,
        "shares_outstanding": 1_000_000_000.0,
    }
    return macro_cfg, ticker_cfg, filing_data, market_data


def test_re_strict_bvps_deducts_nci(sample_re_setup):
    macro, ticker, filing, market = sample_re_setup
    engine = RealEstateRNAVEngine("TEST_RE", macro, ticker, filing, market)
    strict_bvps = engine.compute_strict_bvps()
    # (40T - 5T) / 1B = 35,000 VND
    assert strict_bvps == 35_000.0


def test_re_forensic_adjusted_bvps(sample_re_setup):
    macro, ticker, filing, market = sample_re_setup
    engine = RealEstateRNAVEngine("TEST_RE", macro, ticker, filing, market)
    strict_bvps = engine.compute_strict_bvps()
    adj_bvps = engine.compute_forensic_adjusted_bvps(strict_bvps)
    # Strict equity = 35T
    # Inv haircut = 20T * 0.10 = 2T
    # BCC provision = 5T * 0.05 = 0.25T
    # Embedded profit = 10T * 0.25 = 2.5T
    # Adj equity = 35T - 2T - 0.25T + 2.5T = 35.25T
    # Adj BVPS = 35,250 VND
    assert adj_bvps == 35_250.0


def test_re_altman_z_score_recomputed(sample_re_setup):
    macro, ticker, filing, market = sample_re_setup
    engine = RealEstateRNAVEngine("TEST_RE", macro, ticker, filing, market)
    sloan, z_score = engine.evaluate_re_forensic_health()
    # ta = 100T, ca = 60T, inv = 20T, adv = 10T -> unbacked_inv = 10T, cl = 30T -> liquid_wc = 20T -> x1 = 0.20
    # re = 15T -> x2 = 0.15
    # ebit = 8T -> x3 = 0.08
    # parent_eq = 35T, total_liab = 60T -> x4 = 35/60 = 0.583333
    # z = 6.56*0.2 + 3.26*0.15 + 6.72*0.08 + 1.05*0.583333 = 1.312 + 0.489 + 0.5376 + 0.6125 = 2.9511
    assert z_score > 2.0
    assert engine._last_z_components["x1"] == 0.2


def test_re_valuation_scenarios(sample_re_setup):
    macro, ticker, filing, market = sample_re_setup
    engine = RealEstateRNAVEngine("TEST_RE", macro, ticker, filing, market)
    out = engine.run_valuation()
    assert out.fair_value_base is not None
    assert out.fair_value_bull is not None
    assert out.fair_value_bear is not None
    assert out.fair_value_severe is not None
    # Hierarchy: bull >= base >= bear >= severe
    assert out.fair_value_bull >= out.fair_value_base >= out.fair_value_bear >= out.fair_value_severe
    assert out.invalidation_price == out.fair_value_severe
