#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Chương trình tự động tải TOÀN BỘ dữ liệu lịch sử giá chứng khoán (OHLCV)
cho tất cả các mã cổ phiếu tương ứng với dữ liệu Cáo bạch & BCTC đã tải từ UBCKNN (SSC)
Tác giả: Antigravity AI
"""

import os
import sys
import io
import csv
import time
import datetime
import argparse
import requests
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed

# UTF-8 stdout
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace', line_buffering=True)

DEFAULT_OUTPUT_DIR = "./market_data/daily"
METADATA_PATH = "./downloads_ssc/metadata.csv"

MAJOR_INDICES = [
    "VNINDEX", "VN30", "HNXINDEX", "HNX30", "UPCOM", 
    "VNALLSHARE", "VN100", "VNMIDCAP", "VNSMLCAP"
]

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

def get_symbols_from_metadata(metadata_file: str) -> dict:
    """Đọc toàn bộ danh sách mã CK, tên công ty và sàn từ metadata.csv"""
    company_info = {}
    if not os.path.exists(metadata_file):
        print(f"[!] Không tìm thấy file {metadata_file}")
        return company_info
        
    with open(metadata_file, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            sym = (row.get("Mã CK") or "").strip().upper()
            comp = (row.get("Tên đơn vị") or "").strip()
            ex = (row.get("Sàn") or "").strip()
            if sym and sym.isalnum() and len(sym) <= 8 and sym not in ['OTHER', 'NULL', 'NA', 'NONE']:
                if sym not in company_info:
                    company_info[sym] = {
                        "company_name": comp,
                        "exchange": ex
                    }
    return company_info

def fetch_symbol_ohlcv(symbol: str, from_ts: int, to_ts: int, timeout: int = 12) -> tuple:
    """Tải dữ liệu OHLCV lịch sử cho 1 mã qua API DChart"""
    url = f"https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol={symbol}&from={from_ts}&to={to_ts}"
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout)
        if r.status_code != 200:
            return symbol, None, f"HTTP {r.status_code}"
        
        data = r.json()
        if data.get("s") != "ok" or not data.get("t"):
            return symbol, None, "No data or status not ok"
            
        df = pd.DataFrame({
            "date": [datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d") for ts in data["t"]],
            "open": data.get("o", []),
            "high": data.get("h", []),
            "low": data.get("l", []),
            "close": data.get("c", []),
            "volume": data.get("v", [])
        })
        return symbol, df, "OK"
    except Exception as e:
        return symbol, None, str(e)

def process_symbol(sym: str, info: dict, output_dir: str, from_ts: int, to_ts: int, resume: bool, target_date: str = "") -> dict:
    csv_path = os.path.join(output_dir, f"{sym}.csv")
    
    # Kiểm tra resume
    if resume and os.path.exists(csv_path) and os.path.getsize(csv_path) > 500:
        try:
            df_exist = pd.read_csv(csv_path)
            if len(df_exist) > 10:
                p_latest = df_exist.iloc[-1]["close"]
                d_latest = str(df_exist.iloc[-1]["date"])
                d_first = str(df_exist.iloc[0]["date"])
                if not target_date or d_latest >= target_date:
                    return {
                        "symbol": sym,
                        "company_name": info.get("company_name", ""),
                        "exchange": info.get("exchange", ""),
                        "status": "EXISTING",
                        "total_bars": len(df_exist),
                        "start_date": d_first,
                        "end_date": d_latest,
                        "latest_close": p_latest
                    }
        except Exception:
            pass

    symbol, df, status = fetch_symbol_ohlcv(sym, from_ts, to_ts)
    if df is not None and not df.empty:
        df.to_csv(csv_path, index=False)
        p_latest = df.iloc[-1]["close"]
        d_latest = df.iloc[-1]["date"]
        d_first = df.iloc[0]["date"]
        return {
            "symbol": sym,
            "company_name": info.get("company_name", ""),
            "exchange": info.get("exchange", ""),
            "status": "DOWNLOADED",
            "total_bars": len(df),
            "start_date": d_first,
            "end_date": d_latest,
            "latest_close": p_latest
        }
    else:
        return {
            "symbol": sym,
            "company_name": info.get("company_name", ""),
            "exchange": info.get("exchange", ""),
            "status": f"FAILED ({status})",
            "total_bars": 0,
            "start_date": "",
            "end_date": "",
            "latest_close": 0.0
        }

def main():
    parser = argparse.ArgumentParser(description="Tải toàn bộ dữ liệu lịch sử giá chứng khoán Việt Nam tương ứng với tập Cáo bạch/BCTC")
    parser.add_argument("--output-dir", "-o", default=DEFAULT_OUTPUT_DIR, help="Thư mục lưu tệp CSV giá từng mã")
    parser.add_argument("--metadata", "-m", default=METADATA_PATH, help="Đường dẫn tới metadata.csv")
    parser.add_argument("--start-year", type=int, default=2000, help="Năm bắt đầu lấy lịch sử giá (Mặc định: 2000)")
    target_date_default = os.environ.get('TARGET_DATE', datetime.date.today().isoformat())
    parser.add_argument("--target-date", default=target_date_default, help="Ngày mốc lấy dữ liệu (YYYY-MM-DD)")
    parser.add_argument("--workers", "-w", type=int, default=12, help="Số luồng tải song song (Mặc định: 12)")
    parser.add_argument("--no-resume", action="store_true", help="Bắt buộc tải lại các file đã có")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    resume = not args.no_resume

    from_ts = int(datetime.datetime(args.start_year, 1, 1).timestamp())
    y, m, d = map(int, args.target_date.split('-'))
    to_ts = int(datetime.datetime(y, m, d, 23, 59, 59).timestamp())

    print("=" * 80)
    print("CHƯƠNG TRÌNH TẢI FULL DỮ LIỆU CHỨNG KHOÁN LỊCH SỬ (OHLCV)")
    print("=" * 80)
    print(f"[*] Thư mục lưu tệp   : {os.path.abspath(args.output_dir)}")
    print(f"[*] Nguồn chỉ mục      : {args.metadata}")
    print(f"[*] Giai đoạn lịch sử : từ năm {args.start_year} đến {args.target_date}")
    print(f"[*] Số luồng song song : {args.workers}")
    print(f"[*] Chế độ Resume      : {resume}")
    print("=" * 80)

    # Đọc danh sách mã từ metadata
    company_info = get_symbols_from_metadata(args.metadata)
    print(f"[+] Tìm thấy {len(company_info)} mã cổ phiếu từ metadata.csv")

    # Thêm các chỉ số thị trường chính
    for idx_name in MAJOR_INDICES:
        if idx_name not in company_info:
            company_info[idx_name] = {
                "company_name": f"Chỉ số thị trường {idx_name}",
                "exchange": "INDEX"
            }

    all_symbols = list(company_info.keys())
    total_symbols = len(all_symbols)
    print(f"[+] Tổng số mã cần xử lý (gồm cả các chỉ số): {total_symbols} mã")

    summary_records = []
    success_count = 0
    fail_count = 0
    start_time = time.time()

    print("\n[*] Đang tiến hành tải song song...")
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {
            executor.submit(
                process_symbol, 
                sym, 
                company_info[sym], 
                args.output_dir, 
                from_ts, 
                to_ts, 
                resume,
                args.target_date
            ): sym for sym in all_symbols
        }

        completed = 0
        for future in as_completed(futures):
            completed += 1
            res = future.result()
            summary_records.append(res)
            
            sym = res["symbol"]
            status = res["status"]
            bars = res["total_bars"]
            price = res["latest_close"]

            if bars > 0:
                success_count += 1
                flag = "[✓]"
            else:
                fail_count += 1
                flag = "[-]"

            if completed % 50 == 0 or completed == total_symbols:
                elapsed = time.time() - start_time
                speed = completed / elapsed if elapsed > 0 else 0
                print(f"  {flag} ({completed}/{total_symbols}) {sym:8s} | {bars:5d} phiên | Giá: {price:8,.2f} | Tốc độ: {speed:.1f} mã/giây")

    elapsed_total = time.time() - start_time
    print("\n" + "=" * 80)
    print(f"[✓] HOÀN TẤT! Đã tải thành công: {success_count}/{total_symbols} mã ({fail_count} mã không có nến/đã hủy niêm yết)")
    print(f"[*] Tổng thời gian thực hiện: {elapsed_total:.1f} giây")

    # Xuất file Master Index (bảo toàn các cột shares nếu đã có)
    master_df = pd.DataFrame(summary_records)
    master_path = os.path.join(os.path.dirname(args.output_dir), "symbols_master.csv")
    if os.path.exists(master_path):
        try:
            old_master = pd.read_csv(master_path, dtype=str)
            extra_cols = [c for c in ["shares_outstanding", "shares_as_of", "shares_source"] if c in old_master.columns]
            if extra_cols:
                master_df = master_df.merge(old_master[["symbol"] + extra_cols], on="symbol", how="left")
        except Exception:
            pass
    for col in ["shares_outstanding", "shares_as_of", "shares_source"]:
        if col not in master_df.columns:
            master_df[col] = ""
    master_df.to_csv(master_path, index=False, encoding='utf-8-sig')
    print(f"[✓] Đã tạo tệp danh mục Master: {master_path}")
    print("=" * 80)

if __name__ == "__main__":
    main()
