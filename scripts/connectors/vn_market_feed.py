#!/usr/bin/env python3
"""
[CONNECT-EOD-FEED] Đầu nối chuẩn hóa dữ liệu EOD thị trường chứng khoán Việt Nam (HOSE/HNX/UPCoM)
và lịch sự kiện quyền để nạp trực tiếp vào DuckDB Warehouse lúc 15:35 hàng ngày.
"""

import csv
from pathlib import Path
from typing import Any, Dict, List

try:
    from ingest_market_eod import ingest_eod_feed_and_sync_latest
except ImportError:
    from scripts.ingest_market_eod import ingest_eod_feed_and_sync_latest


def sync_from_staging_feeds(as_of: str, staging_dir: str = "market_data/staging") -> Dict[str, Any]:
    """Đọc tệp staging EOD và sự kiện quyền trong ngày (nếu có) để đồng bộ vào DuckDB."""
    base = Path(staging_dir)
    eod_file = base / f"eod_{as_of}.csv"
    events_file = base / f"corporate_actions_{as_of}.csv"

    eod_records: List[Dict[str, Any]] = []
    if eod_file.exists():
        with open(eod_file, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                eod_records.append({
                    "ticker": row["ticker"].upper(),
                    "trade_date": as_of,
                    "open": float(row["open"]),
                    "high": float(row["high"]),
                    "low": float(row["low"]),
                    "close": float(row["close"]),
                    "volume": int(float(row["volume"])),
                    "foreign_net_val_vnd": float(row.get("foreign_net_val_vnd", 0.0)),
                    "prop_net_val_vnd": float(row.get("prop_net_val_vnd", 0.0)),
                })

    corp_events: List[Dict[str, Any]] = []
    if events_file.exists():
        with open(events_file, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                corp_events.append({
                    "event_id": row["event_id"],
                    "ticker": row["ticker"].upper(),
                    "ex_date": row["ex_date"],
                    "action_type": row["action_type"],
                    "share_ratio": float(row.get("share_ratio", 0.0)),
                    "issue_price": float(row.get("issue_price", 0.0)),
                    "cash_per_share": float(row.get("cash_per_share", 0.0)),
                })

    return ingest_eod_feed_and_sync_latest(eod_records, corp_events, as_of=as_of)


if __name__ == "__main__":
    import sys
    target_date = sys.argv[1] if len(sys.argv) > 1 else "2026-11-17"
    summary = sync_from_staging_feeds(target_date)
    print(f"✅ EOD Sync Summary ({target_date}): {summary}")
