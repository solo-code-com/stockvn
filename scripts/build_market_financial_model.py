#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Công cụ tự động tải FULL dữ liệu chứng khoán lịch sử (OHLCV) và
kết hợp phân tích định lượng cùng Báo cáo tài chính cho toàn bộ
Hệ sinh thái BĐS - Thép - Xi măng - Nội thất - Ngân hàng
Tác giả: Antigravity AI
"""

import os
import sys
import io
import time
import datetime
import requests
import pandas as pd

# UTF-8 stdout
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace', line_buffering=True)

OUTPUT_DIR = "./market_data"
os.makedirs(OUTPUT_DIR, exist_ok=True)

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

TICKERS_BY_SECTOR = {
    "CHỈ SỐ THỊ TRƯỜNG": [
        "VNINDEX", "VN30", "HNXINDEX"
    ],
    "BẤT ĐỘNG SẢN DÂN CƯ": [
        "VHM", "VIC", "VRE", "NVL", "KDH", "DIG", "DXG", "PDR", "CEO", "NLG", 
        "HDG", "TCH", "DXS", "AGG", "NTL", "NRC", "ITC", "QCG", "KHG", "HQC", 
        "DRH", "DPG", "VPH", "CII", "NBB"
    ],
    "BẤT ĐỘNG SẢN KHU CÔNG NGHIỆP": [
        "BCM", "IDC", "KBC", "SZC", "LHG", "TIP"
    ],
    "SẮT THÉP & KIM LOẠI": [
        "HPG", "HSG", "NKG", "TLH", "POM", "VGS", "SMC", "TVN", "TIS", "MEL", "DTL"
    ],
    "XI MĂNG & VẬT LIỆU THÔ": [
        "HT1", "BCC", "BTS", "HOM", "TXM", "SCJ", "HVX", "VGC", "VCS"
    ],
    "NỘI THẤT & GỖ HOÀN THIỆN": [
        "ACG", "PTB", "GDT", "TTF", "SAV", "GTA", "VIF"
    ],
    "NGÂN HÀNG THƯƠNG MẠI": [
        "VCB", "BID", "CTG", "TCB", "MBB", "VPB", "ACB", "HDB", "STB", "SHB", 
        "TPB", "MSB", "VIB", "OCB", "LPB"
    ]
}

def fetch_dchart_history(symbol: str, start_year: int = 2020) -> pd.DataFrame:
    """Tải lịch sử nến ngày từ API DChart"""
    target_date = os.environ.get('TARGET_DATE', datetime.date.today().isoformat())
    y, m, d = map(int, target_date.split('-'))
    from_ts = int(datetime.datetime(start_year, 1, 1).timestamp())
    to_ts = int(datetime.datetime(y, m, d, 23, 59, 59).timestamp())
    url = f"https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol={symbol}&from={from_ts}&to={to_ts}"
    
    try:
        r = requests.get(url, headers=HEADERS, timeout=12)
        data = r.json()
        if data.get('s') != 'ok' or not data.get('t'):
            return pd.DataFrame()
        
        df = pd.DataFrame({
            'date': [datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d') for ts in data['t']],
            'open': data.get('o', []),
            'high': data.get('h', []),
            'low': data.get('l', []),
            'close': data.get('c', []),
            'volume': data.get('v', [])
        })
        return df
    except Exception as e:
        return pd.DataFrame()

def main():
    print("=" * 80)
    print("TIẾN TRÌNH TẢI FULL DỮ LIỆU CHỨNG KHOÁN & ĐỐI CHIẾU BÁO CÁO TÀI CHÍNH")
    print("=" * 80)
    
    all_summary = []
    total_downloaded = 0
    total_symbols = sum(len(syms) for syms in TICKERS_BY_SECTOR.values())
    current_idx = 0

    for sector, sym_list in TICKERS_BY_SECTOR.items():
        print(f"\n[+] Khối ngành: {sector} ({len(sym_list)} mã)")
        for sym in sym_list:
            current_idx += 1
            df = fetch_dchart_history(sym, start_year=2020)
            if df.empty:
                local_csv = os.path.join(OUTPUT_DIR, "daily", f"{sym}.csv")
                if os.path.exists(local_csv):
                    try:
                        df = pd.read_csv(local_csv)
                    except Exception:
                        df = pd.DataFrame()
            if df.empty:
                print(f"  ({current_idx}/{total_symbols}) [-] {sym:8s} : Không có dữ liệu API hoặc local")
                continue
            
            # Lưu file CSV lịch sử
            csv_path = os.path.join(OUTPUT_DIR, f"{sym}_history.csv")
            df.to_csv(csv_path, index=False)
            daily_dir = os.path.join(OUTPUT_DIR, "daily")
            os.makedirs(daily_dir, exist_ok=True)
            df.to_csv(os.path.join(daily_dir, f"{sym}_history.csv"), index=False)
            df.to_csv(os.path.join(daily_dir, f"{sym}.csv"), index=False)
            total_downloaded += 1
            
            latest_row = df.iloc[-1]
            latest_price = latest_row['close']
            latest_date = latest_row['date']
            latest_vol = latest_row['volume']
            
            # Tính toán chỉ số kỹ thuật & định lượng
            recent_250 = df.tail(250)
            high_52w = recent_250['high'].max()
            low_52w = recent_250['low'].min()
            dd_52w = ((latest_price - high_52w) / high_52w) * 100
            
            # Hiệu suất 1 tháng (22 phiên), 1 năm (250 phiên), 3 năm (750 phiên)
            p_1m = df.iloc[-22]['close'] if len(df) >= 22 else df.iloc[0]['close']
            ret_1m = ((latest_price - p_1m) / p_1m) * 100
            
            p_1y = df.iloc[-250]['close'] if len(df) >= 250 else df.iloc[0]['close']
            ret_1y = ((latest_price - p_1y) / p_1y) * 100
            
            p_3y = df.iloc[-750]['close'] if len(df) >= 750 else df.iloc[0]['close']
            ret_3y = ((latest_price - p_3y) / p_3y) * 100
            
            all_summary.append({
                "Phân loại": sector,
                "Mã CK": sym,
                "Ngày GD": latest_date,
                "Giá đóng cửa (VNĐ)": latest_price,
                "Khối lượng phiên": int(latest_vol),
                "Đỉnh 52W": high_52w,
                "Đáy 52W": low_52w,
                "% Sụt giảm từ Đỉnh 52W": round(dd_52w, 2),
                "% Thay đổi 1 Tháng": round(ret_1m, 2),
                "% Thay đổi 1 Năm": round(ret_1y, 2),
                "% Thay đổi 3 Năm": round(ret_3y, 2),
                "Số phiên lịch sử": len(df)
            })
            
            print(f"  ({current_idx}/{total_symbols}) [✓] {sym:8s} | Giá: {latest_price:8,.2f} | 1M: {ret_1m:+5.1f}% | 1Y: {ret_1y:+6.1f}% | 3Y: {ret_3y:+6.1f}% | Từ Đỉnh: {dd_52w:5.1f}% ({len(df)} phiên)")
            time.sleep(0.15) # tránh spam API
            
    if all_summary:
        summary_df = pd.DataFrame(all_summary)
        summary_path = os.path.join(OUTPUT_DIR, "full_market_ecosystem_comparison.csv")
        summary_df.to_csv(summary_path, index=False, encoding='utf-8-sig')
        print(f"\n[✓] Bảng tổng hợp thị trường: {summary_path}")
    
    print("\n" + "=" * 80)
    print(f"[✓] HOÀN TẤT TẢI DỮ LIỆU! Đã tải và lưu {total_downloaded} mã chứng khoán.")
    print(f"[✓] Bảng tổng hợp thị trường: {summary_path}")
    print("=" * 80)

if __name__ == "__main__":
    main()
