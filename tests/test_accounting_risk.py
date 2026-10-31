"""Bất biến của bảng điểm rủi ro kế toán (scripts/accounting_risk.py).

Bảng điểm này KHÔNG phải Beneish M-Score: chỉ có một kỳ nên không tính được
DSRI/GMI/AQI/SGI. Các test dưới đây khóa lại phần tính được: nội suy dải điểm,
coverage khi thiếu thành phần, và hai cổng loại trừ (BANK, NI <= 0).
"""

import json
import os
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import accounting_risk as ar  # noqa: E402

HPG_PATH = os.path.join(ROOT, "data_extracted", "HPG_6T2026.json")
IDC_PATH = os.path.join(ROOT, "data_extracted", "IDC_2025.json")
FPT_PATH = os.path.join(ROOT, "data_extracted", "FPT_2025.json")


def _payload(**values):
    return {
        "ticker": "TEST",
        "period": "2025",
        "audit_status": "kiem_toan",
        "metrics": {code: {"value": v} for code, v in values.items()},
    }


def test_band_score_kep_bien_va_noi_suy_giua():
    points = [(0.0, 20.0), (0.10, 60.0)]
    assert ar.band_score(-0.05, points) == pytest.approx(20.0)
    assert ar.band_score(0.0, points) == pytest.approx(20.0)
    assert ar.band_score(0.05, points) == pytest.approx(40.0)
    assert ar.band_score(0.10, points) == pytest.approx(60.0)
    assert ar.band_score(0.50, points) == pytest.approx(60.0)


def test_band_score_tra_none_khi_thieu_gia_tri():
    assert ar.band_score(None, [(0.0, 20.0), (0.10, 60.0)]) is None


def test_thieu_hai_thanh_phan_van_co_diem_trong_khoang():
    payload = _payload(**{"270_280": 1000.0, "60": 100.0, "20_ocf": -500.0, "400": 400.0, "140": 400.0})
    result = ar.evaluate(payload, "STEEL")
    assert result["status"] == "OK"
    assert result["coverage"] < 1.0
    assert 0.0 <= result["score"] <= 100.0


def test_evaluate_loai_ngan_hang():
    result = ar.evaluate(_payload(**{"270_280": 1000.0, "60": 100.0}), "BANK")
    assert result["status"] == "EXCLUDED"


def test_evaluate_loai_khi_loi_nhuan_khong_duong():
    result = ar.evaluate(_payload(**{"270_280": 1000.0, "60": -1.0, "20_ocf": 50.0}), "STEEL")
    assert result["status"] == "EXCLUDED"


def test_evaluate_tren_hpg_that_phu_du_thanh_phan():
    with open(HPG_PATH, encoding="utf-8") as fh:
        payload = json.load(fh)
    result = ar.evaluate(payload, "STEEL")
    assert result["status"] == "OK"
    assert 0.0 <= result["score"] <= 100.0
    assert result["coverage"] == 1.0


def test_total_assets_lay_duoc_khoa_270_khi_thieu_270_280():
    metrics = {"270": {"value": 1234.0}}
    assert ar._total_assets(metrics) == pytest.approx(1234.0)


def test_evaluate_tren_idc_that_phu_du_thanh_phan():
    with open(IDC_PATH, encoding="utf-8") as fh:
        payload = json.load(fh)
    result = ar.evaluate(payload, "INDUSTRIAL_PARK")
    assert result["status"] == "OK"
    assert result["coverage"] == 1.0


def test_evaluate_tren_fpt_thieu_thanh_phan_khong_bia():
    with open(FPT_PATH, encoding="utf-8") as fh:
        payload = json.load(fh)
    payload["metrics"].pop("320", None)
    payload["metrics"].pop("338", None)
    result = ar.evaluate(payload, "TECHNOLOGY")
    assert result["status"] == "OK"
    assert 0.0 < result["coverage"] < 1.0


def test_missing_fpt_ghi_ro_ma_chi_tieu_can_boc_tach_lai():
    with open(FPT_PATH, encoding="utf-8") as fh:
        payload = json.load(fh)
    payload["metrics"].pop("320", None)
    payload["metrics"].pop("338", None)
    payload["metrics"].pop("140", None)
    result = ar.evaluate(payload, "TECHNOLOGY")
    assert "320" in result["missing"]
    assert "140" in result["missing"]


def test_fpt_du_thanh_phan_sau_ocr():
    with open(FPT_PATH, encoding="utf-8") as fh:
        payload = json.load(fh)
    result = ar.evaluate(payload, "TECHNOLOGY")
    assert result["status"] == "OK"
    assert result["coverage"] == 1.0
    assert result["missing"] == []


def test_missing_hpg_rong_vi_du_thanh_phan():
    with open(HPG_PATH, encoding="utf-8") as fh:
        payload = json.load(fh)
    result = ar.evaluate(payload, "STEEL")
    assert result["missing"] == []


def test_moi_ma_nganh_deu_duoc_anh_xa():
    import yaml

    with open(os.path.join(ROOT, "config", "sectors.yaml"), encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    with open(os.path.join(ROOT, "report", "data", "market_1522_summary.json"), encoding="utf-8") as fh:
        market = json.load(fh)
    market = market if isinstance(market, list) else market.get("stocks")
    codes = set(cfg["sectors"]) | {s.get("sector_code") for s in market if s.get("sector_code")}
    unmapped = sorted(
        c for c in codes if c not in ar.EXCLUDED_SECTORS and c not in ar.ARCHETYPE_BY_SECTOR
    )
    assert unmapped == []


def test_hai_tu_vung_ma_nganh_cho_cung_mot_diem():
    with open(IDC_PATH, encoding="utf-8") as fh:
        payload = json.load(fh)
    a = ar.evaluate(payload, "INDUSTRIAL_PARK")
    b = ar.evaluate(payload, "BDS")
    c = ar.evaluate(payload, "KCN")
    assert a["score"] == b["score"] == c["score"]
