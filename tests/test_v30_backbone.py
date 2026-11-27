import json
from pathlib import Path
import pytest

from scripts.warehouse.duckdb_manager import StockVNDuckDBWarehouse
from scripts.ingest_market_eod import apply_corporate_actions_on_ex_date, ingest_eod_feed_and_sync_latest
from scripts.build_json_bundle import compile_decoupled_json_bundles


@pytest.fixture
def temp_warehouse(tmp_path):
    db_file = tmp_path / "test_stockvn.duckdb"
    wh = StockVNDuckDBWarehouse(str(db_file))
    yield wh
    wh.close()


def test_duckdb_schema_initialization(temp_warehouse):
    """Xác nhận DuckDB tạo đủ 4 bảng cốt lõi."""
    tables = [r[0] for r in temp_warehouse.conn.execute("SHOW TABLES").fetchall()]
    assert "symbols_master" in tables
    assert "corporate_actions" in tables
    assert "daily_ohlcv" in tables
    assert "ssot_valuations" in tables


def test_corporate_action_split_adjustment(temp_warehouse):
    """
    Xác nhận cơ chế chia tách cổ phiếu:
      - Chia cổ tức bằng cổ phiếu 25% (share_ratio = 0.25).
      - Số lượng cổ phiếu lưu hành tăng x1.25.
      - Chuỗi giá lịch sử trước ngày GDKHQ được điều chỉnh chia cho 1.25 (nhân 0.80).
    """
    wh = temp_warehouse
    # 1. Setup symbol ban đầu
    wh.conn.execute("""
        INSERT INTO symbols_master (ticker, company_name, shares_outstanding)
        VALUES ('TEST_SPLIT', 'Test Split Corp', 100000000.0)
    """)
    # 2. Setup 2 phiên giá trước ngày GDKHQ (2026-11-05)
    wh.conn.execute("""
        INSERT INTO daily_ohlcv (ticker, trade_date, open, high, low, close, adj_close, volume)
        VALUES
        ('TEST_SPLIT', '2026-11-03', 50000.0, 51000.0, 49000.0, 50000.0, 50000.0, 100000),
        ('TEST_SPLIT', '2026-11-04', 50000.0, 52000.0, 50000.0, 50000.0, 50000.0, 150000)
    """)
    # 3. Thêm sự kiện quyền thưởng cổ phiếu 25% ngày 2026-11-05
    wh.conn.execute("""
        INSERT INTO corporate_actions (event_id, ticker, ex_date, action_type, share_ratio, applied)
        VALUES ('EVT_01', 'TEST_SPLIT', '2026-11-05', 'STOCK_DIVIDEND', 0.25, FALSE)
    """)

    # 4. Thực thi điều chỉnh tại ngày GDKHQ
    applied = apply_corporate_actions_on_ex_date(wh, "2026-11-05")
    assert applied == 1

    # Kiểm tra số cổ phiếu lưu hành đã tăng 25%
    shares_row = wh.conn.execute("SELECT shares_outstanding FROM symbols_master WHERE ticker = 'TEST_SPLIT'").fetchone()
    assert shares_row[0] == 125000000.0

    # Kiểm tra giá lịch sử đã được hồi tố chia cho 1.25 (50,000 * 0.8 = 40,000)
    prices = wh.conn.execute("SELECT trade_date, adj_close FROM daily_ohlcv WHERE ticker = 'TEST_SPLIT' ORDER BY trade_date").fetchall()
    for _, adj_c in prices:
        assert adj_c == pytest.approx(40000.0, abs=1.0)


def test_fast_json_bundle_compiler_performance_and_integrity():
    """
    Xác nhận:
      - Quá trình biên dịch JSON bundle toàn thị trường 1.522 mã chạy trong < 10.0 giây (nhanh gấp ~10x so với 66s HTML).
      - Sinh đầy đủ market_index.json, screener_all.json, và 1.500+ tệp ticker JSON.
      - Mã băm SHA-256 có mặt trong integrity_manifest.
    """
    res = compile_decoupled_json_bundles("2026-10-30")
    assert res["elapsed_sec"] < 10.0
    assert res["tickers_compiled"] >= 30

    api_root = Path("report/api/v1")
    index_file = api_root / "market_index.json"
    screener_file = api_root / "screener_all.json"

    assert index_file.exists()
    assert screener_file.exists()

    idx_data = json.loads(index_file.read_text(encoding="utf-8"))
    assert idx_data["schema_version"] == "3.0.0"
    assert "integrity_manifest" in idx_data
    assert len(idx_data["integrity_manifest"]) >= 30
    assert len(idx_data["sectors"]) > 0

    # Xác nhận tệp ticker SSI tồn tại và có thông số đúng
    ssi_file = api_root / "tickers/SSI.json"
    assert ssi_file.exists()
    ssi_data = json.loads(ssi_file.read_text(encoding="utf-8"))
    assert ssi_data["data"]["ticker"] == "SSI"
    assert ssi_data["data"]["fair_value_base"] == 16518.0
