from scripts.engines.fs_line_mapper import resolve_b01_code, CANONICAL_B01_LINE_CODES
from scripts.quant.backtest_signal_gates import (
    compute_deflated_sharpe_ratio,
    estimate_friction_cost,
    find_exit_price_with_limit_down_lock,
    compute_daily_mark_to_market_drawdown,
    run_walk_forward_backtest,
    generate_default_5y_walk_forward_dataset,
)


def test_fs_line_mapper_corrects_legacy_b01_codes():
    assert resolve_b01_code("252_cip") == "240"
    assert resolve_b01_code("tk_337_receivable") == "134"
    assert resolve_b01_code("tk_337_payable") == "317"
    assert resolve_b01_code("3387_lt") == "336"
    assert resolve_b01_code("3387_st") == "318"
    assert CANONICAL_B01_LINE_CODES["jv_associates_investments"]["b01_code"] == "252"
    assert CANONICAL_B01_LINE_CODES["construction_in_progress"]["b01_code"] == "242"


def test_backtest_limit_down_lock_and_daily_drawdown():
    bars = [
        {"adj_close": 100.0},
        {"adj_close": 93.0},   # -7.0% sàn HOSE (signal)
        {"adj_close": 86.5},   # -7.0% sàn
        {"adj_close": 80.5},   # -6.9% sàn
        {"adj_close": 75.0},   # -6.83% sàn (T+3 vẫn khóa sàn)
        {"adj_close": 76.0},   # hồi phục thoát được
    ]
    res = find_exit_price_with_limit_down_lock(bars, signal_idx=1, exchange="HOSE", settlement_delay_days=3)
    assert res["locked_days"] >= 1
    assert res["exit_price"] == 76.0

    dd = compute_daily_mark_to_market_drawdown([1.0, 1.1, 0.88, 0.95, 1.15])
    assert dd == -20.0


def test_deflated_sharpe_and_friction_cost(tmp_path):
    cost = estimate_friction_cost(order_value_vnd=2e9, adtv20_vnd=10e9)
    assert cost > 0.004  # > 40 bps phí + thuế

    dsr = compute_deflated_sharpe_ratio([0.05, 0.02, -0.01, 0.04, 0.03, -0.02, 0.06, 0.01], sharpe_ratio=1.8)
    assert 0.0 <= dsr <= 1.0

    out_file = tmp_path / "bt.json"
    snaps = generate_default_5y_walk_forward_dataset()
    payload = run_walk_forward_backtest(snaps, out_json=str(out_file))
    assert payload["transaction_cost_bps"] == 40
    assert "deflated_sharpe_ratio" in payload["performance_summary"]
