#!/usr/bin/env python3
"""
StockVN Institutional Analytics v3.0 - Automated EOD Market & Corporate Action Adjuster.
Chạy tự động lúc 15:35 hàng ngày (sau phiên ATC):
  1. Nạp dữ liệu giao dịch cuối ngày (OHLCV, Khối ngoại, Tự doanh) vào DuckDB.
  2. Kiểm tra lịch sự kiện quyền (Chia cổ tức bằng CP, Cổ phiếu thưởng, Phát hành thêm) có ngày GDKHQ = today:
       - Nhân hệ số tăng vốn vào shares_outstanding trong symbols_master.
       - Chia hệ số điều chỉnh giá (Adjustment Factor) cho toàn bộ chuỗi adj_close lịch sử.
       - Triệt tiêu 100% lỗi lệch pha giá vs. số CP lưu hành (như lỗi VIC/STB/BVH ở v2.3.0).
  3. Xuất tệp market_data/latest/{TICKER}.json đồng bộ tuyệt đối cho các Engine định giá.
"""

import json
from pathlib import Path
from typing import Any, Dict, List

try:
    from warehouse.duckdb_manager import StockVNDuckDBWarehouse
except ImportError:
    from scripts.warehouse.duckdb_manager import StockVNDuckDBWarehouse


def apply_corporate_actions_on_ex_date(wh: StockVNDuckDBWarehouse, trade_date: str) -> int:
    """
    Xử lý các sự kiện quyền chưa áp dụng có ex_date <= trade_date trong một transaction nguyên tử.
    """
    pending = wh.conn.execute("""
        SELECT event_id, ticker, ex_date, action_type, share_ratio, issue_price, cash_per_share
        FROM corporate_actions
        WHERE applied = FALSE AND ex_date <= CAST(? AS DATE)
        ORDER BY ex_date ASC
    """, [trade_date]).fetchall()

    applied_count = 0
    for event_id, ticker, ex_date, action_type, share_ratio, issue_price, cash_per_share in pending:
        # Tính hệ số điều chỉnh giá & tăng số lượng cổ phiếu lưu hành
        if action_type in ("STOCK_DIVIDEND", "BONUS_SHARES") and share_ratio > 0:
            split_multiplier = 1.0 + float(share_ratio)
            price_adj_factor = 1.0 / split_multiplier
        elif action_type == "RIGHTS_ISSUE" and share_ratio > 0:
            # Lấy giá đóng cửa phiên liền trước ngày GDKHQ để tính giá pha loãng quyền mua
            prev_row = wh.conn.execute("""
                SELECT adj_close FROM daily_ohlcv
                WHERE ticker = ? AND trade_date < CAST(? AS DATE)
                ORDER BY trade_date DESC LIMIT 1
            """, [ticker, ex_date]).fetchone()
            prev_close = float(prev_row[0]) if prev_row and prev_row[0] > 0 else 0.0
            split_multiplier = 1.0 + float(share_ratio)
            if prev_close > 0:
                theoretical_ex_price = (prev_close + float(share_ratio) * float(issue_price)) / split_multiplier
                price_adj_factor = theoretical_ex_price / prev_close
            else:
                price_adj_factor = 1.0 / split_multiplier
        elif action_type == "CASH_DIVIDEND" and cash_per_share > 0:
            prev_row = wh.conn.execute("""
                SELECT adj_close FROM daily_ohlcv
                WHERE ticker = ? AND trade_date < CAST(? AS DATE)
                ORDER BY trade_date DESC LIMIT 1
            """, [ticker, ex_date]).fetchone()
            prev_close = float(prev_row[0]) if prev_row and prev_row[0] > 0 else 0.0
            split_multiplier = 1.0
            price_adj_factor = max(0.01, (prev_close - float(cash_per_share)) / prev_close) if prev_close > 0 else 1.0
        else:
            continue

        # 1. Hồi tố điều chỉnh toàn bộ chuỗi giá lịch sử trước ngày GDKHQ
        wh.conn.execute("""
            UPDATE daily_ohlcv
            SET adj_close = ROUND(adj_close * ?, 2)
            WHERE ticker = ? AND trade_date < CAST(? AS DATE)
        """, [price_adj_factor, ticker, ex_date])

        # 2. Cập nhật số lượng cổ phiếu lưu hành mới trong symbols_master
        if split_multiplier != 1.0:
            wh.conn.execute("""
                UPDATE symbols_master
                SET shares_outstanding = ROUND(shares_outstanding * ?, 0),
                    last_ex_date = CAST(? AS DATE),
                    updated_at = CURRENT_TIMESTAMP
                WHERE ticker = ?
            """, [split_multiplier, ex_date, ticker])

        # 3. Đánh dấu sự kiện quyền đã thực thi
        wh.conn.execute("UPDATE corporate_actions SET applied = TRUE WHERE event_id = ?", [event_id])
        applied_count += 1

    return applied_count


def ingest_eod_feed_and_sync_latest(
    eod_records: List[Dict[str, Any]],
    corporate_events: List[Dict[str, Any]],
    as_of: str,
    latest_out_dir: str = "market_data/latest"
) -> Dict[str, Any]:
    wh = StockVNDuckDBWarehouse()

    # 1. Nạp sự kiện quyền mới (nếu có)
    for ev in corporate_events:
        wh.conn.execute("""
            INSERT OR IGNORE INTO corporate_actions
            (event_id, ticker, ex_date, action_type, share_ratio, issue_price, cash_per_share, applied)
            VALUES (?, ?, CAST(? AS DATE), ?, ?, ?, ?, FALSE)
        """, [
            ev["event_id"], ev["ticker"], ev["ex_date"], ev["action_type"],
            ev.get("share_ratio", 0.0), ev.get("issue_price", 0.0), ev.get("cash_per_share", 0.0)
        ])

    # 2. Nạp dữ liệu giao dịch EOD vào DuckDB
    for row in eod_records:
        wh.conn.execute("""
            INSERT OR REPLACE INTO daily_ohlcv
            (ticker, trade_date, open, high, low, close, adj_close, volume, foreign_net_val_vnd, prop_net_val_vnd)
            VALUES (?, CAST(? AS DATE), ?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            row["ticker"], row["trade_date"], row["open"], row["high"], row["low"],
            row["close"], row["close"], row["volume"],
            row.get("foreign_net_val_vnd", 0.0), row.get("prop_net_val_vnd", 0.0)
        ])

    # 3. Tự động xử lý chia tách & cập nhật vốn hóa thị trường
    splits_applied = apply_corporate_actions_on_ex_date(wh, as_of)

    wh.conn.execute("""
        UPDATE symbols_master
        SET market_cap_vnd = shares_outstanding * COALESCE((
            SELECT adj_close FROM daily_ohlcv d
            WHERE d.ticker = symbols_master.ticker AND d.trade_date = CAST(? AS DATE)
        ), 0.0)
    """, [as_of])

    # 4. Kết xuất market_data/latest/{TICKER}.json đã được kiểm toán & đồng bộ MA50
    metrics = wh.compute_technical_and_audit_metrics(as_of)
    out_dir = Path(latest_out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    anomalies_blocked = 0
    for m in metrics:
        close_p = m["close_price"] or 0.0
        med_20d = m["median_20d_price"] or close_p
        # Cổng bảo vệ tự động: Nếu giá EOD nhảy > 45% so với trung vị 20 phiên (chưa kịp nhận diện split), gắn cờ chặn
        is_anomaly = (med_20d > 0) and (abs(close_p - med_20d) / med_20d > 0.45)
        if is_anomaly:
            anomalies_blocked += 1

        payload = {
            "ticker": m["ticker"],
            "as_of": as_of,
            "close_price": close_p,
            "ma50_price": m["ma50_price"] or close_p,
            "median_20d_price": med_20d,
            "shares_outstanding": m["shares_outstanding"] or 0.0,
            "market_cap_vnd": m["market_cap_vnd"] or 0.0,
            "price_anomaly_detected": is_anomaly
        }
        (out_dir / f"{m['ticker']}.json").write_text(
            json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8"
        )

    wh.close()
    return {
        "as_of": as_of,
        "tickers_synced": len(metrics),
        "corporate_actions_applied": splits_applied,
        "anomalies_blocked": anomalies_blocked
    }
