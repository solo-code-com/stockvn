import copy
import glob
import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_valuation_registry as bvr  # noqa: E402
from vfi_common import load_yaml  # noqa: E402

BASE = {
    "ticker": "HPG", "as_of_date": "2026-10-19", "fs_period": "6T/2026",
    "score_period": "6T/2026", "unit": "VND", "sector": "STEEL",
    "method": "DCF", "version": "test",
    "equity_total": 1_000e9, "nci": 50e9, "equity_parent": 950e9,
    "eps_core": 3000, "eps_basis": "core_ttm",
    "ke": 0.102, "g": 0.03,
    "fv_inputs": {"ke": 0.102, "g": 0.03, "wacc": 0.102},
    "fv": {"bear": 9000, "base": 12000, "bull": 15000, "severe": 8000},
    "weights": {"bear": 0.25, "base": 0.5, "bull": 0.25},
    "weights_rationale": "test",
    "fv_used_for_signal": "base",
    "z_score": 2.5319, "z_model": "Z''",
    "z_components": {"x1": 0.05, "x2": 0.2, "x3": 0.07, "x4": 1.03},
    "f_score": 7,
    "bear_drivers": [{"bien": "a", "base": 1, "kich_ban": 0.9},
                     {"bien": "b", "base": 1, "kich_ban": 0.8}],
    "severe_drivers": [{"bien": "a", "base": 1, "kich_ban": 0.7},
                       {"bien": "b", "base": 1, "kich_ban": 0.6}],
    "invalidation_threshold": 8000, "invalidation_basis": "severe",
    "red_flags": [], "data_gaps": [],
    "sources": {"equity_parent": "[PDF:x p.1]", "eps_core": "[PDF:x p.2]",
                "z_score": "[PDF:x p.3]", "f_score": "[PDF:x p.4]",
                "nci": "[PDF:x p.1]"},
}

MASTER = pd.DataFrame({
    "shares_outstanding": ["100000000"],
    "shares_as_of": ["2026-10-19"],
    "shares_source": ["test"],
}, index=["HPG"])


def _run(mut=None, monkeypatch=None, ma=20000.0):
    m = copy.deepcopy(BASE)
    if mut:
        mut(m)
    if monkeypatch:
        monkeypatch.setattr(bvr, "load_close", lambda t, d: 20550.0)
        monkeypatch.setattr(bvr, "ma50", lambda t, window=50: ma)
    labels = load_yaml("config/compliance_terms.yaml")["signal_labels"]
    mp = load_yaml("config/market_params.yaml")
    return bvr.build_row(m, MASTER, mp, labels, "test-run")


def test_t1_nci_reduces_bvps(monkeypatch):
    row, errs, flags = _run(None, monkeypatch)
    assert not errs and row
    assert row["bvps"] < 1000e9 / 100_000_000
    assert row["bvps"] == pytest.approx(9500.0)


def test_t2_equity_parent_must_exclude_nci(monkeypatch):
    row, errs, flags = _run(lambda m: m.update(equity_parent=1_000e9), monkeypatch)
    assert row is None
    assert any("equity_parent" in e for e in errs)


def test_t3_non_core_eps_blocks_signal(monkeypatch):
    row, errs, flags = _run(lambda m: m.update(eps_basis="reported_ttm"), monkeypatch)
    assert not errs and row
    assert any(f.startswith("[EPS KHÔNG PHẢI CORE") for f in flags)
    assert row["signal_label"].startswith("CHƯA CÓ TÍN HIỆU")


def test_t4_carryforward_blocks_signal(monkeypatch):
    row, errs, flags = _run(
        lambda m: m.update(method="DCF_carryforward_share_adjusted", version="rc3"), monkeypatch)
    assert not errs and row
    assert "[FV CARRY-FORWARD]" in flags
    assert row["signal_label"].startswith("CHƯA CÓ TÍN HIỆU")


def test_t5_zscore_must_recompute(monkeypatch):
    row, errs, flags = _run(lambda m: m.update(z_score=2.50), monkeypatch)
    assert row is None
    assert any("Z'' báo cáo" in e for e in errs)


def test_t6_fv_inputs_must_match_registry_ke(monkeypatch):
    row, errs, flags = _run(
        lambda m: m.update(fv_inputs={"ke": 0.09, "g": 0.03, "wacc": 0.09}), monkeypatch)
    assert not errs and row
    assert any(f.startswith("[FV KHÔNG DÙNG KE/G") for f in flags)
    assert row["signal_label"].startswith("CHƯA CÓ TÍN HIỆU")


def test_t7_severe_requires_drivers(monkeypatch):
    row, errs, flags = _run(lambda m: m.update(severe_drivers=[]), monkeypatch)
    assert not errs and row
    assert "[SEVERE KHÔNG CÓ BIẾN SỐ]" in flags


@pytest.mark.skipif(not (ROOT / "output/valuation_registry.csv").exists(),
                    reason="registry chưa build")
def test_t8_consistency_not_evaluated():
    for f in glob.glob(str(ROOT / "report/*.html")):
        if "data-vfi" in Path(f).read_text(encoding="utf-8"):
            pytest.skip("report đã có data-vfi")
    r = subprocess.run([sys.executable, "scripts/consistency_check.py"], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0
    files = sorted(glob.glob(str(ROOT / "logs/consistency_*.json")), key=os.path.getmtime)
    d = json.loads(Path(files[-1]).read_text(encoding="utf-8"))
    assert d["status"] == "not_evaluated"

def test_t9_ma50_below_price_blocks_timing(monkeypatch):
    row, errs, flags = _run(None, monkeypatch, ma=30000.0)
    assert not errs and row
    assert "PRICE_BELOW_MA50" in row["gate_reason"]


def test_t10_watchlist_stance_does_not_replace_signal_label(monkeypatch):
    def mut(m):
        m.update(
            method="DCF_carryforward",
            fv={"bear": 25000, "base": 30000, "bull": 35000, "severe": 22000},
            invalidation_threshold=22000,
            z_score=2.6054,
            z_components={"x1": 0.05, "x2": 0.20, "x3": 0.07, "x4": 1.10},
        )

    row, errs, flags = _run(mut, monkeypatch)
    assert not errs and row
    assert row["signal_label"].startswith("CHƯA CÓ TÍN HIỆU")
    assert row["model_confidence"] == "PRELIMINARY"
    assert row["valuation_stance"] == "WATCHLIST_HIGH_MOS"
    assert "MoS" in row["stance_reason"]


def test_t11_ma50_uses_adjusted_close_in_vnd():
    assert bvr.ma50("HPG") == pytest.approx(21054.0, abs=1.0)
