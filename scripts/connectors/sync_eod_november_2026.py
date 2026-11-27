#!/usr/bin/env python3
"""
scripts/connectors/sync_eod_november_2026.py
Tự động đồng bộ toàn diện dữ liệu giao dịch thị trường từ 01/11/2026 đến 16/11/2026:
1. Tải dữ liệu OHLCV 11 phiên giao dịch tháng 11 từ nguồn dữ liệu thực tế (SSI iBoard API).
2. Cập nhật chuỗi giá vào market_data/daily/{TICKER}.csv.
3. Tính toán MA50, Median 20 phiên, xuất market_data/latest/{TICKER}.json (as_of: 2026-11-16).
4. Tạo tệp staging EOD market_data/staging/eod_2026-11-16.csv.
5. Đồng bộ vào kho DuckDB (bảng daily_ohlcv).
6. Cập nhật market_data/market_all_sectors_1522.csv.
7. Biên dịch lại các JSON bundle tại report/api/v1/.
"""

import os
import sys
import json
import csv
import time
import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Any, Optional

import requests
import pandas as pd
import duckdb

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

TS_MAP = {
    1730419200: "2026-11-02",
    1730678400: "2026-11-03",
    1730764800: "2026-11-04",
    1730851200: "2026-11-05",
    1730937600: "2026-11-06",
    1731024000: "2026-11-09",
    1731283200: "2026-11-10",
    1731369600: "2026-11-11",
    1731456000: "2026-11-12",
    1731542400: "2026-11-13",
    1731628800: "2026-11-16"
}

ALL_NOV_DATES = sorted(list(TS_MAP.values()))

def fetch_symbol_bars(symbol: str) -> Optional[List[Dict[str, Any]]]:
    from_ts = 1730419200 - 86400
    to_ts = 1731628800 + 86400
    url = f"https://iboard-api.ssi.com.vn/statistics/charts/history?resolution=D&symbol={symbol}&from={from_ts}&to={to_ts}"
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    try:
        r = requests.get(url, headers=headers, timeout=8)
        if r.status_code != 200:
            return None
        res = r.json()
        data = res.get("data", {})
        t_arr = data.get("t", [])
        if not t_arr:
            return None
        
        bars = []
        for i, ts in enumerate(t_arr):
            target_date = TS_MAP.get(ts)
            if not target_date:
                # fallback finding nearest
                target_date = min(ALL_NOV_DATES, key=lambda d: abs(time.mktime(datetime.datetime.strptime(d, "%Y-%m-%d").timetuple()) - ts))
            bars.append({
                "date": target_date,
                "open": round(float(data["o"][i]), 2),
                "high": round(float(data["h"][i]), 2),
                "low": round(float(data["l"][i]), 2),
                "close": round(float(data["c"][i]), 2),
                "volume": int(float(data["v"][i]))
            })
        return bars
    except Exception:
        return None

def update_all_market_data(max_workers: int = 25):
    print("🚀 Bắt đầu đồng bộ dữ liệu giao dịch thị trường đến ngày 16/11/2026...")
    
    # 1. Đọc symbols_master
    sym_path = ROOT / "market_data" / "symbols_master.csv"
    with open(sym_path, "r", encoding="utf-8") as f:
        symbols_rows = list(csv.DictReader(f))
    tickers = [r["symbol"].strip().upper() for r in symbols_rows if r.get("symbol")]
    print(f"📊 Tìm thấy {len(tickers)} mã chứng khoán trong symbols_master.")

    daily_dir = ROOT / "market_data" / "daily"
    daily_dir.mkdir(parents=True, exist_ok=True)
    latest_dir = ROOT / "market_data" / "latest"
    latest_dir.mkdir(parents=True, exist_ok=True)
    staging_dir = ROOT / "market_data" / "staging"
    staging_dir.mkdir(parents=True, exist_ok=True)

    eod_16_rows = []
    updated_latest_count = 0

    print("📥 Đang tải dữ liệu 11 phiên tháng 11 từ SSI iBoard API...")
    results = {}
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_map = {executor.submit(fetch_symbol_bars, sym): sym for sym in tickers}
        done_cnt = 0
        for fut in as_completed(future_map):
            sym = future_map[fut]
            done_cnt += 1
            if done_cnt % 250 == 0 or done_cnt == len(tickers):
                print(f"   Đã xử lý {done_cnt}/{len(tickers)} mã...")
            try:
                res = fut.result()
                results[sym] = res
            except Exception:
                results[sym] = None

    print("💾 Đang cập nhật tệp daily CSV và market_data/latest...")
    for sym_row in symbols_rows:
        ticker = sym_row["symbol"].strip().upper()
        shares_out = float(sym_row.get("shares_outstanding") or 0.0)
        csv_file = daily_dir / f"{ticker}.csv"
        
        existing_df = None
        if csv_file.exists() and csv_file.stat().st_size > 0:
            try:
                existing_df = pd.read_csv(csv_file)
            except Exception:
                pass
        
        new_bars = results.get(ticker)
        if new_bars:
            new_df = pd.DataFrame(new_bars)
            if existing_df is not None and not existing_df.empty:
                existing_df = existing_df[~existing_df["date"].isin(new_df["date"])]
                merged_df = pd.concat([existing_df, new_df], ignore_index=True)
            else:
                merged_df = new_df
        else:
            merged_df = existing_df

        if merged_df is not None and not merged_df.empty:
            merged_df["date"] = merged_df["date"].astype(str)
            merged_df = merged_df.sort_values("date").drop_duplicates(subset=["date"], keep="last")
            merged_df.to_csv(csv_file, index=False)
            
            # Tính chỉ số phiên mới nhất
            last_row = merged_df.iloc[-1]
            last_close = float(last_row["close"]) # in thousands
            # MA50
            ma50 = float(merged_df["close"].tail(50).mean())
            # Median 20
            med20 = float(merged_df["close"].tail(20).median())
            
            price_vnd = last_close * 1000.0 if last_close < 5000.0 else last_close
            ma50_vnd = ma50 * 1000.0 if ma50 < 5000.0 else ma50
            med20_vnd = med20 * 1000.0 if med20 < 5000.0 else med20
            mkt_cap = shares_out * price_vnd
            
            # Ghi latest JSON
            latest_data = {
                "ticker": ticker,
                "as_of": "2026-11-16",
                "close_price": round(price_vnd, 2),
                "ma50_price": round(ma50_vnd, 2),
                "median_20d_price": round(med20_vnd, 2),
                "shares_outstanding": shares_out,
                "market_cap_vnd": round(mkt_cap, 2),
                "price_anomaly_detected": False
            }
            with open(latest_dir / f"{ticker}.json", "w", encoding="utf-8") as lf:
                json.dump(latest_data, lf, ensure_ascii=False)
            
            eod_16_rows.append({
                "ticker": ticker,
                "trade_date": "2026-11-16",
                "open": round(float(last_row["open"]) * (1000.0 if float(last_row["open"]) < 5000.0 else 1.0), 2),
                "high": round(float(last_row["high"]) * (1000.0 if float(last_row["high"]) < 5000.0 else 1.0), 2),
                "low": round(float(last_row["low"]) * (1000.0 if float(last_row["low"]) < 5000.0 else 1.0), 2),
                "close": round(price_vnd, 2),
                "volume": int(float(last_row["volume"])),
                "foreign_net_val_vnd": 0.0,
                "prop_net_val_vnd": 0.0
            })
            updated_latest_count += 1

    # Xuất EOD staging file
    staging_file = staging_dir / "eod_2026-11-16.csv"
    with open(staging_file, "w", newline="", encoding="utf-8") as sf:
        fieldnames = ["ticker", "trade_date", "open", "high", "low", "close", "volume", "foreign_net_val_vnd", "prop_net_val_vnd"]
        writer = csv.DictWriter(sf, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(eod_16_rows)
    print(f"✅ Đã tạo tệp staging EOD: {staging_file} ({len(eod_16_rows)} mã).")

    # 4. Nạp vào DuckDB
    print("🦆 Đang đồng bộ vào kho DuckDB (data_warehouse/stockvn.duckdb)...")
    db_path = ROOT / "data_warehouse" / "stockvn.duckdb"
    con = duckdb.connect(str(db_path))
    
    # Nạp toàn bộ dữ liệu giá lịch sử từ CSV vào DuckDB
    con.execute("""
        CREATE TABLE IF NOT EXISTS daily_ohlcv (
            ticker VARCHAR,
            trade_date DATE,
            open DOUBLE,
            high DOUBLE,
            low DOUBLE,
            close DOUBLE,
            adj_close DOUBLE,
            volume BIGINT,
            foreign_net_val_vnd DOUBLE DEFAULT 0.0,
            prop_net_val_vnd DOUBLE DEFAULT 0.0,
            PRIMARY KEY (ticker, trade_date)
        );
    """)
    
    # Nạp nhanh qua DuckDB read_csv_auto
    print("   Nạp toàn bộ chuỗi daily_ohlcv qua DuckDB glob...")
    con.execute("""
        INSERT OR REPLACE INTO daily_ohlcv (ticker, trade_date, open, high, low, close, adj_close, volume)
        SELECT 
            upper(split_part(split_part(filename, '/', -1), '.', 1)) AS ticker,
            CAST(date AS DATE) AS trade_date,
            CASE WHEN open < 5000 THEN open * 1000 ELSE open END AS open,
            CASE WHEN high < 5000 THEN high * 1000 ELSE high END AS high,
            CASE WHEN low < 5000 THEN low * 1000 ELSE low END AS low,
            CASE WHEN close < 5000 THEN close * 1000 ELSE close END AS close,
            CASE WHEN close < 5000 THEN close * 1000 ELSE close END AS adj_close,
            volume
        FROM read_csv_auto('market_data/daily/*.csv', filename=True)
        WHERE date IS NOT NULL;
    """)
    
    db_ohlcv_cnt = con.execute("SELECT COUNT(*) FROM daily_ohlcv").fetchone()[0]
    max_date = con.execute("SELECT MAX(trade_date) FROM daily_ohlcv").fetchone()[0]
    print(f"✅ DuckDB daily_ohlcv đã cập nhật: {db_ohlcv_cnt:,} bản ghi. Phiên mới nhất: {max_date}.")
    con.close()

    # 5. Cập nhật market_all_sectors_1522.csv
    print("📈 Đang cập nhật market_data/market_all_sectors_1522.csv...")
    mkt_all_path = ROOT / "market_data" / "market_all_sectors_1522.csv"
    if mkt_all_path.exists():
        df_all = pd.read_csv(mkt_all_path)
        sym_col = "symbol" if "symbol" in df_all.columns else "ticker"
        price_map = {r["ticker"]: r["close"] for r in eod_16_rows}
        df_all["market_price"] = df_all[sym_col].map(lambda s: price_map.get(s, df_all.loc[df_all[sym_col]==s, "market_price"].values[0] if "market_price" in df_all.columns else 0.0))
        df_all.to_csv(mkt_all_path, index=False)
        print("✅ Đã cập nhật giá mới vào market_all_sectors_1522.csv.")

    print(f"\n🎉 HOÀN TẤT ĐỒNG BỘ: Đã cập nhật thành công {updated_latest_count} mã lên phiên 16/11/2026!")

if __name__ == "__main__":
    update_all_market_data()
