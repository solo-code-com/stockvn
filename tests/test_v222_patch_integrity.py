import csv
import json
from pathlib import Path
import pytest

from scripts.engines.base_engine import (
    ValuationOutput,
    compute_canonical_mos,
    enforce_r06_distress_and_core_eps_gate,
)
from scripts.build_models import compile_ssot_from_model_artifacts

EXPECTED_CORE_16_TICKERS = {
    "FPT", "HPG", "IDC", "MBB", "MWG", "NVL", "TCB", "VHM", "VNM",  # 9 mã v2.2.1
    "VCB", "ACB", "CTG", "KDH", "NLG", "PDR", "DXG"                  # 7 mã mở rộng v2.2.2
}


# -------------------------------------------------------------------------
# 1. KIỂM ĐỊNH FIX-MOS-01: CÔNG THỨC MARGIN OF SAFETY CHUẨN (FV - P) / FV
# -------------------------------------------------------------------------

def test_fix_mos_01_hpg_canonical_formula():
    """
    Xác nhận HPG với FV_Base = 49,400 VND và Price = 31,368 VND:
    - Công thức chuẩn: (49,400 - 31,368) / 49,400 = +0.3650 (+36.50%).
    - Tuyệt đối không trả về +0.5749 (+57.49% - lỗi chia theo market_price ở v2.2.1).
    """
    mos_decimal = compute_canonical_mos(fv_base=49400.0, market_price=31368.0)
    assert mos_decimal == pytest.approx(0.3650, abs=1e-4)
    assert mos_decimal != pytest.approx(0.5749, abs=1e-3)


def test_fix_mos_01_idc_canonical_formula():
    """
    Xác nhận IDC với FV_Base = 44,900 VND và Price = 36,262 VND:
    - Công thức chuẩn: (44,900 - 36,262) / 44,900 = +0.1924 (+19.24%).
    - Tuyệt đối không trả về +0.2383 (+23.83% - lỗi chia theo market_price ở v2.2.1).
    """
    mos_decimal = compute_canonical_mos(fv_base=44900.0, market_price=36262.0)
    assert mos_decimal == pytest.approx(0.1924, abs=1e-4)
    assert mos_decimal != pytest.approx(0.2383, abs=1e-3)


def test_fix_mos_01_edge_cases():
    """Kiểm tra các biên an toàn khi FV <= 0, None hoặc thị giá vượt giá trị nội tại."""
    assert compute_canonical_mos(fv_base=None, market_price=30000.0) is None
    assert compute_canonical_mos(fv_base=0.0, market_price=30000.0) is None
    # Thị giá (63,000) > FV_Base (60,600) -> MOS âm (-3.96%)
    assert compute_canonical_mos(fv_base=60600.0, market_price=63000.0) == pytest.approx(-0.0396, abs=1e-4)


# -------------------------------------------------------------------------
# 2. KIỂM ĐỊNH FIX-R06-03: KHÓA CỨNG TÍN HIỆU KHI DISTRESS ZONE HOẶC NON-CORE EPS
# -------------------------------------------------------------------------

def test_fix_r06_03_nvl_distress_zone_and_annualized_6m_locks_signal():
    """
    Kiểm định trực tiếp trường hợp NVL ở v2.2.1:
    - Z''-Score = -0.4801 (<= 1.10 -> Distress Zone).
    - eps_basis = 'annualized_6m' (vi phạm Rule R-03).
    Hệ thống bắt buộc khóa signal_stance và đưa mos_base_pct về None (không hiển thị +8.33%).
    """
    nvl_raw = ValuationOutput(
        ticker="NVL",
        as_of="2026-10-30",
        archetype="HEAVY_ASSET",
        market_price=11000.0,
        ma50_price=10800.0,
        bvps_strict=19387.0,
        eps_core=-2150.0,
        pe_core=None,
        pb_strict=0.57,
        fair_value_base=12000.0,
        fair_value_bull=15000.0,
        fair_value_bear=8000.0,
        fair_value_severe=1000.0,
        mos_base_pct=8.33,
        invalidation_price=1000.0,
        sloan_ratio=0.04,
        z_double_prime=-0.4801,
        camel_score=None,
        flags=["[Z''-SCORE CẢNH BÁO THANH KHOẢN TIỀN MẶT < 30% NỢ NGẮN HẠN]"],
        gate_reasons=[]
    )

    locked_out = enforce_r06_distress_and_core_eps_gate(nvl_raw, eps_basis="annualized_6m")

    assert locked_out.signal_stance == "CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI"
    assert locked_out.mos_base_pct is None
    assert "NON_CORE_EPS_BASIS" in locked_out.gate_reasons
    assert "DISTRESS_ZONE_Z_SCORE" in locked_out.gate_reasons
    assert "[EPS KHÔNG PHẢI CORE:annualized_6m]" in locked_out.flags


def test_fix_r06_03_bank_exempt_from_z_score_distress_check():
    """
    Xác nhận Rule R-05 kết hợp R-06: Ngân hàng có z_double_prime=None không bị kích hoạt nhầm
    DISTRESS_ZONE_Z_SCORE và vẫn được tính MOS chuẩn khi đủ điều kiện.
    """
    mbb_raw = ValuationOutput(
        ticker="MBB",
        as_of="2026-10-30",
        archetype="BANK",
        market_price=25100.0,
        ma50_price=24500.0,
        bvps_strict=20354.0,
        eps_core=4542.0,
        pe_core=5.53,
        pb_strict=1.23,
        fair_value_base=28500.0,
        fair_value_bull=32000.0,
        fair_value_bear=24000.0,
        fair_value_severe=20500.0,
        mos_base_pct=None,
        invalidation_price=20500.0,
        sloan_ratio=None,
        z_double_prime=None,
        camel_score=70.3,
        flags=[],
        gate_reasons=[]
    )

    verified_out = enforce_r06_distress_and_core_eps_gate(mbb_raw, eps_basis="core_ttm")

    assert "DISTRESS_ZONE_Z_SCORE" not in verified_out.gate_reasons
    assert verified_out.mos_base_pct == pytest.approx(11.93, abs=0.05)
    assert verified_out.signal_stance == "THEO DÕI: BIÊN AN TOÀN TRUNG BÌNH"


# -------------------------------------------------------------------------
# 3. KIỂM ĐỊNH FIX-SSOT-02 & EXPANSION-04: TOÀN VẸN 16 MÃ CORE_16 TRONG SSOT
# -------------------------------------------------------------------------

def test_ssot_core_16_integrity_and_zero_carry_forward(tmp_path, monkeypatch):
    """
    Mô phỏng chạy compile_ssot_from_model_artifacts() trên đủ 16 tệp JSON trong output/models/
    và kiểm tra:
      - Đủ 16 mã CORE_16 (9 mã cũ + 7 mã mới VCB, ACB, CTG, KDH, NLG, PDR, DXG).
      - 0 cờ [FV CARRY-FORWARD] trên toàn bộ sổ đăng ký.
      - Bản sao gương report/data/valuation_registry.csv khớp 100% byte-for-byte.
    """
    monkeypatch.chdir(tmp_path)
    models_dir = tmp_path / "output" / "models"
    models_dir.mkdir(parents=True, exist_ok=True)

    for idx, ticker in enumerate(sorted(EXPECTED_CORE_16_TICKERS)):
        is_bank = ticker in {"MBB", "TCB", "VCB", "ACB", "CTG"}
        payload = {
            "ticker": ticker,
            "as_of": "2026-10-30",
            "archetype": "BANK" if is_bank else "DEFAULT",
            "market_price": 30000.0 + idx * 1000,
            "ma50_price": 29000.0 + idx * 1000,
            "bvps_strict": 20000.0,
            "eps_core": 3500.0,
            "pe_core": 8.57,
            "pb_strict": 1.50,
            "fair_value_base": 40000.0 + idx * 1000,
            "fair_value_bull": 48000.0 + idx * 1000,
            "fair_value_bear": 32000.0 + idx * 1000,
            "fair_value_severe": 25000.0 + idx * 1000,
            "mos_base_pct": 25.0,
            "invalidation_price": 25000.0 + idx * 1000,
            "sloan_ratio": None if is_bank else 0.02,
            "z_double_prime": None if is_bank else 3.10,
            "camel_score": 78.5 if is_bank else None,
            "signal_stance": "ĐỊNH GIÁ RẺ: BIÊN AN TOÀN CAO",
            "gate_reasons": [],
            "flags": []
        }
        (models_dir / f"{ticker}_2026-10-30.json").write_text(
            json.dumps(payload, ensure_ascii=False), encoding="utf-8"
        )

    ssot_path = compile_ssot_from_model_artifacts(as_of="2026-10-30")
    mirror_path = tmp_path / "report" / "data" / "valuation_registry.csv"

    assert ssot_path.exists()
    assert mirror_path.exists()
    assert ssot_path.read_bytes() == mirror_path.read_bytes()

    with open(ssot_path, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert len(rows) == 16
    recorded_tickers = {r["ticker"] for r in rows}
    assert recorded_tickers == EXPECTED_CORE_16_TICKERS

    for r in rows:
        assert "[FV CARRY-FORWARD]" not in r["flags"]
        assert r["coverage_tier"] == "CORE_16"
