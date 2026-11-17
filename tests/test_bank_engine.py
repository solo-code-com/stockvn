# ====================================================================
# TEST SUITE: BANKING ARCHETYPE ENGINE & RULE R-05
# ====================================================================
import pytest
from scripts.engines.bank_ri_pb_engine import CommercialBankValuationEngine


@pytest.fixture
def macro_config():
    return {
        "as_of_date": "2026-10-30",
        "risk_free_rate_rf": 0.028,
        "equity_risk_premium_erp": 0.075,
        "standard_corporate_tax": 0.200,
        "valuation_blend": {
            "residual_income_weight": 0.60,
            "justified_pb_weight": 0.40
        }
    }


@pytest.fixture
def tcb_mock_setup():
    cfg = {
        "symbol": "TCB",
        "icb_sector": "Banks",
        "archetype": "BANK",
        "forensic_adjustments": {
            "deduct_nci_from_equity": True,
            "bonus_welfare_fund_haircut": 0.025,
            "include_vamc_bonds_in_npl": False,
            "include_group2_loans_weight": 0.30
        },
        "camel_thresholds": {
            "min_car": 0.140,
            "max_adjusted_npl": 0.025,
            "min_llr_coverage": 1.00,
            "min_casa": 0.35
        },
        "valuation_inputs": {
            "beta": 1.20,
            "terminal_growth_g": 0.030,
            "explicit_forecast_years": 5,
            "scenarios": {
                "base":   {"sustainable_roe": 0.155, "credit_cost_bps": 90, "ke_shift": 0.000},
                "bull":   {"sustainable_roe": 0.180, "credit_cost_bps": 65, "ke_shift": -0.005},
                "bear":   {"sustainable_roe": 0.125, "credit_cost_bps": 145, "ke_shift": 0.012},
                "severe": {"sustainable_roe": 0.095, "credit_cost_bps": 220, "ke_shift": 0.025}
            }
        }
    }
    filing = {
        "period": "2025/2026",
        "total_assets": 880500e9,
        "total_liabilities_and_equity": 880500e9,
        "total_equity": 142600e9,
        "non_controlling_interest": 0.0,
        "net_income_attributable_to_parent": 22016e9,
        "car_ratio": 0.145,
        "npl_ratio_reported": 0.014,
        "group2_special_mention_ratio": 0.012,
        "llr_loan_loss_reserve_ratio": 1.15,
        "casa_ratio": 0.40,
        "source_file": "TCB_BCTC_2025.pdf"
    }
    market = {
        "close_price": 21600.0,
        "ma50_price": 21775.0,
        "shares_outstanding": 7045024261
    }
    return cfg, filing, market


def test_r05_bank_forbids_altman_z_and_uses_camel(macro_config, tcb_mock_setup):
    cfg, filing, market = tcb_mock_setup
    engine = CommercialBankValuationEngine("TCB", macro_config, cfg, filing, market)
    res = engine.run_valuation()

    assert res.archetype == "BANK"
    assert res.z_double_prime is None  # Rule R-05: Tuyệt đối không dùng Z'' cho Ngân hàng
    assert res.camel_score is not None and res.camel_score > 70.0
    assert res.fair_value_base > 0


def test_r05_camel_low_car_triggers_gate(macro_config, tcb_mock_setup):
    cfg, filing, market = tcb_mock_setup
    # Giả lập CAR suy giảm xuống 8.5% (dưới ngưỡng 14.0%)
    filing["car_ratio"] = 0.085

    engine = CommercialBankValuationEngine("TCB", macro_config, cfg, filing, market)
    res = engine.run_valuation()

    assert "[CẢNH BÁO CAR DƯỚI NGƯỠNG AN TOÀN]" in res.flags
    assert "HIGH_LEVERAGE_RISK" in res.gate_reasons
    assert res.signal_stance == "CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI"


def test_bank_scenarios_monotonic_order(macro_config, tcb_mock_setup):
    cfg, filing, market = tcb_mock_setup
    engine = CommercialBankValuationEngine("TCB", macro_config, cfg, filing, market)
    res = engine.run_valuation()

    assert res.fair_value_bull > res.fair_value_base > res.fair_value_bear > res.fair_value_severe
    assert res.invalidation_price == res.fair_value_severe
