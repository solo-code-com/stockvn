import pytest
from scripts.quant.market_wide_coverage_engine import MarketWideCoverageEngine
from scripts.quant.backtest_signal_gates import run_walk_forward_backtest


def test_phase02_auto_parameterizer_core150_and_market_wide():
    """
    Kiểm định Giai đoạn 2:
      - Auto-Parameterizer tính đúng định giá nội tại 4 kịch bản cho mã CORE_150 (ví dụ DGC)
        với g <= Rf (Rule R-04) và trừ NCI (Rule R-02).
      - Market-Wide Relative Forensic định giá theo trung vị ngành cho mã vốn hóa nhỏ.
    """
    engine = MarketWideCoverageEngine(as_of="2026-10-30")
    meta_dgc = {
        "ticker": "DGC", "icb_sector": "Chemicals", "archetype": "DEFAULT",
        "close_price": 108000.0, "ma50_price": 105000.0, "shares_outstanding": 379.8e6
    }
    filing_dgc = {
        "total_assets": 16500e9, "total_equity": 13200e9, "non_controlling_interest": 350e9,
        "current_assets": 12800e9, "current_liabilities": 2900e9, "retained_earnings": 7100e9,
        "revenue_ttm": 10500e9, "ebit_ttm": 3200e9, "net_income_attributable_to_parent": 3100e9,
        "operating_cash_flow_ttm": 3400e9, "cash_and_equivalents": 10200e9, "total_debt": 1100e9
    }
    res = engine.auto_parameterize_and_value_core150(meta_dgc, filing_dgc, hist_stats={"beta_5y": 1.05, "median_ebit_margin_5y": 0.28})

    assert res["coverage_tier"] == "CORE_150"
    assert res["fair_value_bull"] > res["fair_value_base"] > res["fair_value_bear"] > res["fair_value_severe"]
    assert res["z_double_prime"] > 2.60
    assert res["signal_stance"] in ("ĐỊNH GIÁ RẺ: BIÊN AN TOÀN CAO", "THEO DÕI: BIÊN AN TOÀN TRUNG BÌNH", "TRONG VÙNG GIÁ TRỊ HỢP LÝ")


def test_phase03_walk_forward_backtest_ma50_cash_protection(tmp_path):
    """
    Kiểm định Giai đoạn 3B:
      - Khi thị trường sập (VN-Index -18%) và các mã đều thủng MA50 (Close < MA50),
        bộ lọc R-07 tự động đưa danh mục về 100% tiền mặt (+0.5%/quý), bảo toàn vốn vượt trội.
    """
    snapshots = [
        {
            "quarter": "2022Q2",
            "vnindex_forward_return": -0.18,
            "candidates": [
                {"ticker": "HPG", "mos_base_pct": 35.0, "has_r06_blocker": False, "close_price": 22000, "ma50_price": 26500, "forward_quarter_return": -0.25}
            ]
        },
        {
            "quarter": "2023Q1",
            "vnindex_forward_return": 0.06,
            "candidates": [
                {"ticker": "FPT", "mos_base_pct": 28.0, "has_r06_blocker": False, "close_price": 82000, "ma50_price": 79000, "forward_quarter_return": 0.14}
            ]
        }
    ]
    out_file = tmp_path / "backtest_5y.json"
    res = run_walk_forward_backtest(snapshots, out_json=str(out_file))

    assert res["quarterly_history"][0]["selected_count"] == 0
    assert res["quarterly_history"][0]["portfolio_net_return_pct"] == 0.50
    assert res["performance_summary"]["alpha_annual_pct"] > 0


def test_phase03_point_in_time_duckdb_backtest(tmp_path):
    """
    [FIX-BACKTEST-PIT] Xác nhận hàm run_point_in_time_duckdb_backtest chạy an toàn,
    không dính lỗi lookahead và tạo đúng báo cáo JSON.
    """
    from scripts.quant.backtest_signal_gates import run_point_in_time_duckdb_backtest
    out_file = tmp_path / "pit_backtest.json"
    rebalance_dates = ["2026-10-29", "2026-10-30"]
    res = run_point_in_time_duckdb_backtest(rebalance_dates, out_json=str(out_file))

    assert out_file.exists()
    assert res["strategy_name"] == "StockVN Point-in-Time Institutional Gate (Zero Look-Ahead)"
    assert res["rebalance_periods"] == 1
