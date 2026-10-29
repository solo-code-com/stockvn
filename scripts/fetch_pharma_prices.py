# -*- coding: utf-8 -*-
import sys, io, os, time, datetime, requests
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import pandas as pd

pharma_symbols = [
    'DHG', 'IMP', 'DBD', 'TRA', 'DMC', 'OPC', 'DCL', 'DHT', 
    'DVN', 'DP3', 'PMC', 'VMD', 'PBC', 'LDP', 'MKP', 'TNH', 'JVC'
]

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0 Safari/537.36'
}

output_dir = "market_data/daily"
os.makedirs(output_dir, exist_ok=True)

target_date = os.environ.get('TARGET_DATE', datetime.date.today().isoformat())
y, m, d = map(int, target_date.split('-'))
to_ts = int(datetime.datetime(y, m, d, 23, 59, 59).timestamp())
from_ts = to_ts - (5 * 365 * 24 * 3600) # 5 years

print(f"Bắt đầu tải dữ liệu lịch sử giá cho {len(pharma_symbols)} mã Dược & Y tế...")

results = {}
for sym in pharma_symbols:
    csv_file = os.path.join(output_dir, f"{sym}_history.csv")
    url = f"https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol={sym}&from={from_ts}&to={to_ts}"
    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        if r.status_code == 200:
            data = r.json()
            if data.get("s") == "ok" and data.get("t"):
                df = pd.DataFrame({
                    "date": [datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d") for ts in data["t"]],
                    "open": data.get("o", []),
                    "high": data.get("h", []),
                    "low": data.get("l", []),
                    "close": data.get("c", []),
                    "volume": data.get("v", [])
                })
                df.to_csv(csv_file, index=False)
                df.to_csv(os.path.join(output_dir, f"{sym}.csv"), index=False)
                # save also to market_data root for consistency
                df.to_csv(os.path.join("market_data", f"{sym}_history.csv"), index=False)
                last_price = df.iloc[-1]['close'] if len(df) > 0 else 0
                last_date = df.iloc[-1]['date'] if len(df) > 0 else ''
                print(f"[OK] {sym}: {len(df)} phiên, giá gần nhất {last_price:,.0f} ({last_date})")
                results[sym] = df
            else:
                print(f"[WARN] {sym}: Không có data từ VNDirect")
        else:
            print(f"[ERR] {sym}: HTTP {r.status_code}")
    except Exception as e:
        print(f"[ERR] {sym}: {e}")
    time.sleep(0.3)

print("Hoàn tất tải dữ liệu giá Dược phẩm.")
