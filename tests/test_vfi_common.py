import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from vfi_common import fmt_vn, mos, parse_num, upside  # noqa: E402


@pytest.mark.parametrize("s,exp", [
    ("41,3%", 41.3), ("20.550 đ", 20550), ("1,23x", 1.23), ("\u22121,83%", -1.83),
    ("1.689,84", 1689.84), ("8.442.964.520", 8442964520), ("+70,3%", 70.3), ("0,5", 0.5),
])
def test_parse_num(s, exp):
    assert parse_num(s) == pytest.approx(exp)


@pytest.mark.parametrize("x,d", [(20550, 0), (1689.84, 2), (1.2261, 2),
                                 (-1830, 0), (8442964520, 0), (0.5, 1)])
def test_fmt_parse_roundtrip(x, d):
    assert parse_num(fmt_vn(x, d)) == pytest.approx(round(x, d))


def test_parse_num_rejects_text():
    with pytest.raises(ValueError):
        parse_num("N/A")


def test_mos_definition():
    """Chỉ kiểm công thức CR-04 — KHÔNG phải tiêu chí nghiệm thu HPG."""
    assert round(mos(35000, 20550), 3) == 0.413
    assert round(upside(35000, 20550), 3) == 0.703


def test_hpg_bvps_excludes_nci():
    """BVPS phải tách NCI: equity_parent = equity_total − nci, không dùng tổng VCSH."""
    equity_total = 141_516_026_790_697
    nci = 56_565_429_771
    shares = 8_442_964_520
    bvps = (equity_total - nci) / shares
    assert bvps < 16_761.41
    assert bvps == pytest.approx(16_754.71, abs=0.05)
