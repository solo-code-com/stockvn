"""Bất biến toán học của module Sloan Accrual.

Chống hồi quy cho 3 lỗi đã phát hiện:
  F1 nhãn "XUẤT SẮC" cho doanh nghiệp lỗ (không chặn NI <= 0),
  F2 ngưỡng dải an toàn nằm rải rác ở nhiều nơi,
  F3 guide.md và code mô tả hai công thức Sloan khác nhau,
  F7 ma trận độ nhạy sinh giá dương khi Ke <= g,
  F4 render_pharma_report.py bịa BVPS/ROE khi thiếu dữ liệu.
"""

import os
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import inject_stock_upgrades as isu  # noqa: E402


@pytest.mark.parametrize(
    "ni,ocf,ta",
    [
        (-100.0, -150.0, 1000.0),
        (-100.0, -80.0, 1000.0),
        (-1.0, 500.0, 1000.0),
        (0.0, 10.0, 1000.0),
    ],
)
def test_khong_bao_gio_xuat_sac_khi_lo(ni, ocf, ta):
    status, _, _ = isu.classify_earnings_quality(ni, ocf, ta)
    assert status != "EXCELLENT"


def test_lo_va_dot_tien_la_khong_xac_dinh():
    status, sloan, cash_real = isu.classify_earnings_quality(-100.0, -150.0, 1000.0)
    assert status == "UNKNOWN_LOSS"
    assert sloan == pytest.approx(5.0)
    assert cash_real == pytest.approx(150.0)


def test_dai_an_toan_dung_mot_nguon():
    assert isu.SLOAN_SAFE_BAND_PCT == (-10.0, 10.0)
    assert isu.CASH_REAL_EXCELLENT_PCT == 100.0


@pytest.mark.parametrize(
    "ni,ocf,ta,expected",
    [
        (200.0, 150.0, 1000.0, "HEALTHY"),
        (200.0, 50.0, 1000.0, "WARNING_HIGH_ACCRUAL"),
        (1771.6, -3611.7, 258658.0, "WARNING_NEGATIVE_OCF"),
        (100.0, 120.0, 1000.0, "EXCELLENT"),
    ],
)
def test_bon_trang_thai(ni, ocf, ta, expected):
    status, _, _ = isu.classify_earnings_quality(ni, ocf, ta)
    assert status == expected


def test_thieu_tong_tai_san_tra_ve_none():
    sloan, cash_real = isu.compute_sloan_metrics(100.0, 50.0, 0.0)
    assert sloan is None and cash_real is None


def test_cong_thuc_sloan_khop_tay():
    sloan, cash_real = isu.compute_sloan_metrics(15480.4, 12641.7, 278929.8)
    assert sloan == pytest.approx(1.0177, abs=1e-4)
    assert cash_real == pytest.approx(81.66, abs=1e-2)


def test_ma_tran_tra_na_khi_ke_nho_hon_g():
    html = isu.render_sensitivity_matrix(20550.0, 31800.0, ke=0.05, g=0.04)
    assert "N/A" in html


def test_ma_tran_khong_kep_bien():
    html = isu.render_sensitivity_matrix(20550.0, 31800.0, ke=0.06, g=0.055)
    assert html == ""


def test_ma_tran_o_trung_tam_bang_fv_base():
    html = isu.render_sensitivity_matrix(20550.0, 31800.0, ke=0.10, g=0.03)
    assert "ring-2 ring-primary" in html
    assert "31.8k" in html


def test_guide_va_code_dong_bo():
    with open(os.path.join(ROOT, "guide.md"), encoding="utf-8") as fh:
        guide = fh.read()
    assert "Sloan Accrual = (NI − OCF)/Tổng tài sản **cuối kỳ**" in guide
    assert "TA BÌNH QUÂN" in guide


def test_khong_con_hang_so_bia_trong_pharma_report():
    with open(os.path.join(ROOT, "scripts", "render_pharma_report.py"), encoding="utf-8") as fh:
        src = fh.read()
    assert "else 30000" not in src
    assert "or 0.15" not in src
