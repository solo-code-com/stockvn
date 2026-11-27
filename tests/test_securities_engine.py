import pytest
from scripts.engines.securities_engine import SecuritiesFVTPLValuationEngine


@pytest.fixture
def ssi_base_setup():
    macro = {
        "as_of_date": "2026-10-30",
        "risk_free_rate_rf": 0.028,
        "equity_risk_premium_erp": 0.075,
        "standard_corporate_tax": 0.200,
        "g_cap_limit": 0.028,
        "statutory_max_margin_to_equity": 2.00,
        "statutory_min_available_capital": 1.80
    }
    cfg = {
        "forensic_adjustments": {
            "deduct_nci_from_equity": True,
            "strip_unrealized_fvtpl_gains": True,
            "illiquid_fvtpl_bond_haircut": 0.050,
            "bonus_welfare_fund_haircut": 0.035,
            "esop_annual_dilution_rate": 0.010
        },
        "prudential_thresholds": {
            "min_available_capital_ratio": 2.20,
            "max_margin_to_equity_ratio": 1.85,
            "max_fvtpl_to_equity_ratio": 2.20
        },
        "valuation_inputs": {
            "beta": 1.32,
            "terminal_growth_g": 0.028,
            "explicit_forecast_years": 5,
            "ri_weight": 0.50,
            "justified_pb_weight": 0.50,
            "scenarios": {
                "base":   {"sustainable_core_roe": 0.142, "ke_shift": 0.000, "pb_cycle_multiplier": 1.00},
                "bull":   {"sustainable_core_roe": 0.175, "ke_shift": -0.005, "pb_cycle_multiplier": 1.15},
                "bear":   {"sustainable_core_roe": 0.105, "ke_shift": 0.015, "pb_cycle_multiplier": 0.85},
                "severe": {"sustainable_core_roe": 0.075, "ke_shift": 0.025, "pb_cycle_multiplier": 0.70}
            }
        }
    }
    filing = {
        "total_assets": 68000e9,
        "total_liabilities_and_equity": 68000e9,
        "total_equity": 25500e9,
        "non_controlling_interest": 100e9,
        "net_income_attributable_to_parent": 3100e9,
        "unrealized_fvtpl_revaluation_net": 650e9,   # Lãi FVTPL chưa thực hiện cần loại bỏ
        "fvtpl_assets": 34000e9,
        "margin_loans_receivable": 21000e9,
        "available_capital_ratio": 2.65
    }
    market = {
        "close_price": 24500.0,
        "ma50_price": 24000.0,
        "shares_outstanding": 1963e6
    }
    return macro, cfg, filing, market


def test_r05_securities_forbids_altman_z_and_strips_unrealized_fvtpl(ssi_base_setup):
    """
    Xác nhận:
      - z_double_prime == None theo Rule R-05.
      - EPS cốt lõi loại trừ khoản lãi đánh giá lại FVTPL chưa thực hiện (650 tỷ).
      - Thứ tự định giá 4 kịch bản chuẩn xác: Bull > Base > Bear > Severe.
    """
    macro, cfg, filing, market = ssi_base_setup
    engine = SecuritiesFVTPLValuationEngine("SSI", macro, cfg, filing, market)
    res = engine.run_valuation()

    assert res.z_double_prime is None
    assert "[Z'' KHÔNG ÁP DỤNG CÔNG TY CHỨNG KHOÁN]" in res.flags
    assert res.camel_score is not None and res.camel_score > 65.0

    expected_core_ni = (3100e9 - 650e9) * (1.0 - 0.035) * (1.0 - 0.010)
    assert res.eps_core == pytest.approx(round(expected_core_ni / 1963e6, 2), abs=0.05)
    assert res.fair_value_bull > res.fair_value_base > res.fair_value_bear > res.fair_value_severe


def test_r06_margin_cap_breach_locks_securities_signal(ssi_base_setup):
    """
    Xác nhận: Khi dư nợ cho vay Margin vượt trần luật định 200% VCSH,
    hệ thống kích hoạt cờ [VƯỢT TRẦN CHO VAY MARGIN 200% VCSH] và khóa tín hiệu.
    """
    macro, cfg, filing, market = ssi_base_setup
    filing["margin_loans_receivable"] = 53000e9  # > 200% VCSH (25,400 tỷ)

    engine = SecuritiesFVTPLValuationEngine("SSI", macro, cfg, filing, market)
    res = engine.run_valuation()

    assert "[VƯỢT TRẦN CHO VAY MARGIN 200% VCSH]" in res.flags
    assert "HIGH_LEVERAGE_RISK" in res.gate_reasons
    assert res.signal_stance == "CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI"


def test_r06_available_capital_below_180_pct_locks_signal(ssi_base_setup):
    """
    Xác nhận: Khi Tỷ lệ Vốn khả dụng dưới ngưỡng an toàn UBCKNN (1.80),
    hệ thống chặn tín hiệu giao dịch.
    """
    macro, cfg, filing, market = ssi_base_setup
    filing["available_capital_ratio"] = 1.65

    engine = SecuritiesFVTPLValuationEngine("SSI", macro, cfg, filing, market)
    res = engine.run_valuation()

    assert "[VI PHẠM NGƯỠNG VỐN KHẢ DỤNG UBCKNN < 180%]" in res.flags
    assert "HIGH_LEVERAGE_RISK" in res.gate_reasons
    assert res.signal_stance == "CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI"
