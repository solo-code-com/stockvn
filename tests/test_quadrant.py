"""Bất biến của ma trận 4 góc ROE vs P/B (scripts/quadrant.py).

Chống hồi quy cho lỗi hai tầng portal dùng hai định nghĩa ngưỡng khác nhau:
ngưỡng tuyệt đối 15/1.6/1.1/1.8 để lại vùng trống nên một mã (ROE 12%, P/B 1.4x)
không thuộc góc nào và biến mất khỏi mọi bộ lọc.
"""

import os
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import quadrant  # noqa: E402


def _median(roe=15.0, pb=1.2):
    return {"roe": roe, "pb": pb, "n": 10}


def test_implied_roe_pct_khop_so_hoc():
    assert quadrant.implied_roe_pct(10, 1.5) == pytest.approx(15.0)


@pytest.mark.parametrize(
    "pe,pb",
    [
        (0, 1.5),
        (10, 0),
        (-10, 1.5),
        (10, -1.5),
        (None, 1.5),
        (10, None),
    ],
)
def test_implied_roe_pct_tra_none_khi_pe_hoac_pb_khong_duong(pe, pb):
    assert quadrant.implied_roe_pct(pe, pb) is None


def test_moi_cap_hop_le_nhan_dung_mot_nhan():
    med = _median()
    for roe in (8.0, 14.9, 15.0, 22.0):
        for pb in (0.8, 1.2, 1.21, 2.0):
            label = quadrant.classify_quadrant(roe, pb, med)
            assert label in quadrant.QUADRANTS


def test_bon_nhan_roi_nhau():
    med = _median()
    pairs = [(roe, pb) for roe in (8.0, 14.9, 15.0, 22.0) for pb in (0.8, 1.2, 1.21, 2.0)]
    grouped = {label: [] for label in quadrant.QUADRANTS}
    for roe, pb in pairs:
        grouped[quadrant.classify_quadrant(roe, pb, med)].append((roe, pb))
    assigned = [pair for label in quadrant.QUADRANTS for pair in grouped[label]]
    assert len(assigned) == len(pairs)
    assert set(assigned) == set(pairs)


def test_classify_tra_none_khi_thieu_trung_vi():
    assert quadrant.classify_quadrant(12.0, 1.4, None) is None
    assert quadrant.classify_quadrant(12.0, 1.4, {}) is None
    assert quadrant.classify_quadrant(None, 1.4, _median()) is None
    assert quadrant.classify_quadrant(12.0, None, _median()) is None


def test_compute_median_map_bo_nganh_duoi_mau_toi_thieu():
    rows = [{"sector_code": "BANK", "pe": 10.0, "pb": 1.5} for _ in range(quadrant.MIN_SECTOR_SAMPLE)]
    rows += [{"sector_code": "STEEL", "pe": 10.0, "pb": 1.0} for _ in range(quadrant.MIN_SECTOR_SAMPLE - 1)]
    result = quadrant.compute_median_map(rows)
    assert "BANK" in result
    assert "STEEL" not in result
    assert quadrant.FALLBACK_KEY in result


def test_compute_median_map_luon_co_fallback_khi_du_mau():
    rows = [{"sector_code": "BANK", "pe": 10.0, "pb": 1.5}]
    result = quadrant.compute_median_map(rows)
    assert result[quadrant.FALLBACK_KEY]["n"] == 1
    assert "BANK" not in result


def test_compute_median_map_bo_dong_thieu_pe_pb():
    rows = [
        {"sector_code": "BANK", "pe": None, "pb": 1.5},
        {"sector_code": "BANK", "pe": 10.0, "pb": None},
        {"sector_code": "BANK", "pe": 0, "pb": 1.5},
    ]
    assert quadrant.compute_median_map(rows) == {}
