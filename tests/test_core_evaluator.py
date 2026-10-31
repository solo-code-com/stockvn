import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from core_evaluator import (  # noqa: E402
    UniversalFinancialEvaluator,
    load_extracted_raw,
    load_market_stats,
)

ROOT = Path(__file__).resolve().parents[1]
EV = UniversalFinancialEvaluator()


def _safe_raw(**overrides):
    raw = {
        "270": 100.0,
        "100": 60.0,
        "310": 40.0,
        "421": 20.0,
        "50": 4.5,
        "23": 0.5,
        "400": 50.0,
        "140": 10.0,
        "130": 10.0,
        "315": 1.0,
        "20_ocf": 2.0,
    }
    raw.update(overrides)
    return raw


def _market(**overrides):
    data = {
        "price_close": 10_000.0,
        "fv_base": 20_000.0,
        "cross_foot_delta": 0.0,
        "adtv20_billion": 20.0,
        "ma50": 9_000.0,
    }
    data.update(overrides)
    return data


def _row(**overrides):
    row = {
        "ticker": "AAA",
        "sector": "STEEL",
        "equity_total": 1000.0,
        "nci": 100.0,
        "equity_parent": 900.0,
        "flags": "",
        "report_status": "",
    }
    row.update(overrides)
    return row


def test_override_nvl_short_term_debt_uses_321():
    raw = {"320": 15_302.7, "321": 30_482.4}
    assert EV.extract_canonical_value("NVL", raw, "SHORT_TERM_DEBT") == pytest.approx(30_482.4)


def test_override_nvl_accrued_uses_316():
    raw = {"315": 1.0, "316": 19_951.5}
    assert EV.extract_canonical_value("NVL", raw, "SHORT_TERM_ACCRUED_EXPENSES") == pytest.approx(19_951.5)


def test_ebit_is_pbt_plus_interest_not_code_30():
    raw = {"30": 17_859.0, "50": 17_946.9, "23": 2_853.0}
    assert EV.extract_canonical_value("HPG", raw, "OPERATING_PROFIT_EBIT") == pytest.approx(20_799.9)


def test_z_score_matches_ssot_components_hpg():
    raw = load_extracted_raw("HPG", "6T/2026")
    z, components = EV.calculate_altman_z_score_em_components("HPG", raw)
    assert z == pytest.approx(2.574558, abs=0.001)
    assert components["x3"] == pytest.approx(0.07457, abs=0.0001)


def test_red_flag_rf3_nvl_triggered():
    raw = load_extracted_raw("NVL", "6T/2026")
    flags = {rf.id: rf for rf in EV.evaluate_red_flags("NVL", raw, "BDS")}
    assert flags["RF3"].status == "TRIGGERED"
    assert flags["RF3"].evidence == "72.16%"


def test_red_flag_rf4_nvl_below_threshold():
    raw = load_extracted_raw("NVL", "6T/2026")
    flags = {rf.id: rf for rf in EV.evaluate_red_flags("NVL", raw, "BDS")}
    assert flags["RF4"].status == "NOT_TRIGGERED"
    assert flags["RF4"].evidence == "7.71%"


def test_grey_zone_with_positive_ocf_passes_tier_2():
    raw = _safe_raw(**{"400": 30.0, "50": 1.0, "23": 0.5})  # Z'' ~ 2.51
    result = EV.evaluate("AAA", "STEEL", _market(), raw, _row())
    assert result.tier_status["tier_2"] == "PASS"
    assert result.z_score is not None and 1.10 < result.z_score < 2.60


def test_grey_zone_with_negative_ocf_fails_tier_2():
    raw = _safe_raw(
        **{"400": 30.0, "50": 1.0, "23": 0.5, "20_ocf": -1.0, "CFO_PRIOR_YEAR": 1.0}
    )
    result = EV.evaluate("AAA", "STEEL", _market(), raw, _row())
    assert "Z_GREY_ZONE_OCF_NEGATIVE" in result.tier_reasons["tier_2"]


def test_blocking_flag_locks_gate_even_when_all_tiers_clean():
    raw = _safe_raw()
    result = EV.evaluate(
        "AAA", "STEEL", _market(), raw, _row(flags="[FV CARRY-FORWARD]")
    )
    assert result.gate_status == "FAIL"
    assert result.blocking_flags == ["CARRY_FORWARD"]
    assert result.tier_status == {"tier_1": "FAIL", "tier_2": "PASS", "tier_3": "PASS"}


def test_bank_missing_car_locks_signal():
    raw = {"tong_tai_san": 100.0, "von_chu_so_huu": 10.0, "loi_ich_co_dong_thieu_so": 1.0}
    result = EV.evaluate("BBB", "BANK", _market(), raw, _row(sector="BANK"))
    assert result.gate_status == "FAIL"
    assert "BANK_CAR_MISSING" in result.tier_reasons["tier_1"]


def test_nci_must_be_deducted_from_equity_total():
    raw = _safe_raw()
    result = EV.evaluate(
        "AAA", "STEEL", _market(), raw, _row(equity_parent=950.0)
    )
    assert "NCI_NOT_DEDUCTED" in result.tier_reasons["tier_1"]


def test_missing_z_locks_tier_2():
    raw = _safe_raw(**{"400": None})
    result = EV.evaluate("AAA", "STEEL", _market(), raw, _row())
    assert "Z_NOT_COMPUTABLE" in result.tier_reasons["tier_2"]
    assert result.gate_status == "FAIL"


def test_x1_negative_after_locked_inventory_adjustment():
    raw = _safe_raw(**{"LOCKED_INVENTORIES": 25.0})
    result = EV.evaluate("AAA", "STEEL", _market(), raw, _row())
    assert any("X1 ÂM" in f for f in result.degraded_flags)


def test_market_stats_units_for_hpg():
    stats = load_market_stats("HPG")
    assert stats["ma50"] == pytest.approx(21_054.0, abs=1.0)
    assert stats["adtv20_billion"] == pytest.approx(386.0, abs=1.0)
