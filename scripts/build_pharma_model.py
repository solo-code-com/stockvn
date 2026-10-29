# -*- coding: utf-8 -*-
import sys, io, os, glob, datetime
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import pandas as pd
import numpy as np

# Danh sách 17 mã ngành Dược & Y tế
pharma_info = [
    {
        "symbol": "DHG", "name": "CTCP Dược Hậu Giang", "exchange": "HOSE",
        "segment": "Dược phẩm (Thuốc thiết yếu & OTC)", "channel": "Chủ đạo OTC (75%), ETC (25%)",
        "foreign_partner": "Taisho Pharmaceutical (Nhật Bản - 51,01%)",
        "factory_standard": "Japan-GMP & EU-GMP",
        "gross_margin": 52.4, "net_margin": 19.8, "roe": 23.5, "de_ratio": 0.12,
        "cash_balance": 2450, # tỷ đồng
        "dividend_rate": 75.0, # 75% mệnh giá = 7,500 đ/cp
        "dividend_yield": 8.4, # %
        "pe": 13.8, "pb": 2.9
    },
    {
        "symbol": "IMP", "name": "CTCP Dược phẩm Imexpharm", "exchange": "HOSE",
        "segment": "Kháng sinh & Thuốc tiêm chất lượng cao", "channel": "Chủ đạo ETC (65%), OTC (35%)",
        "foreign_partner": "SK Group (Hàn Quốc - 64,8%)",
        "factory_standard": "EU-GMP (3 cụm nhà máy)",
        "gross_margin": 45.2, "net_margin": 15.6, "roe": 17.8, "de_ratio": 0.22,
        "cash_balance": 520,
        "dividend_rate": 20.0,
        "dividend_yield": 5.5,
        "pe": 16.2, "pb": 2.4
    },
    {
        "symbol": "DBD", "name": "CTCP Dược - TTBYT Bình Định (Bidiphar)", "exchange": "HOSE",
        "segment": "Thuốc ung thư, Dịch truyền, Thuốc đặc trị", "channel": "Cân bằng ETC (55%), OTC (45%)",
        "foreign_partner": "Đối tác chiến lược Nhật Bản / Quỹ đầu tư",
        "factory_standard": "EU-GMP (Nhà máy thuốc ung thư)",
        "gross_margin": 49.8, "net_margin": 16.2, "roe": 18.5, "de_ratio": 0.28,
        "cash_balance": 410,
        "dividend_rate": 25.0,
        "dividend_yield": 5.4,
        "pe": 13.5, "pb": 2.1
    },
    {
        "symbol": "TRA", "name": "CTCP Traphaco", "exchange": "HOSE",
        "segment": "Đông dược, Thảo dược (Boganic, Hoạt huyết)", "channel": "Chủ đạo OTC (80%), ETC (20%)",
        "foreign_partner": "Daewoong Pharmaceutical (Hàn Quốc - 15%) & Mirae Asset",
        "factory_standard": "WHO-GMP & Smart Factory Tân Ước",
        "gross_margin": 54.1, "net_margin": 12.8, "roe": 19.2, "de_ratio": 0.15,
        "cash_balance": 680,
        "dividend_rate": 40.0,
        "dividend_yield": 11.4,
        "pe": 10.5, "pb": 1.8
    },
    {
        "symbol": "DMC", "name": "CTCP XNK Y tế Domesco", "exchange": "HOSE",
        "segment": "Tim mạch, Tiểu đường, Kháng sinh", "channel": "Chủ đạo ETC (60%), OTC (40%)",
        "foreign_partner": "Abbott Laboratories (Mỹ - 51,7%)",
        "factory_standard": "WHO-GMP / Tiêu chuẩn toàn cầu Abbott",
        "gross_margin": 38.6, "net_margin": 11.5, "roe": 16.1, "de_ratio": 0.08,
        "cash_balance": 790,
        "dividend_rate": 25.0,
        "dividend_yield": 4.5,
        "pe": 12.1, "pb": 1.7
    },
    {
        "symbol": "OPC", "name": "CTCP Dược phẩm OPC", "exchange": "HOSE",
        "segment": "Đông dược (Kim Tiền Thảo, Dầu khuynh diệp)", "channel": "Chủ đạo OTC (85%), ETC (15%)",
        "foreign_partner": "Nội địa chi phối & Đối tác Đài Loan/Hàn",
        "factory_standard": "WHO-GMP",
        "gross_margin": 42.5, "net_margin": 12.1, "roe": 15.0, "de_ratio": 0.18,
        "cash_balance": 310,
        "dividend_rate": 15.0,
        "dividend_yield": 7.5,
        "pe": 9.8, "pb": 1.3
    },
    {
        "symbol": "DCL", "name": "CTCP Dược phẩm Cửu Long", "exchange": "HOSE",
        "segment": "Viên nang rỗng (Capsule), Thuốc kháng sinh & Ung thư", "channel": "Hỗn hợp OTC - ETC (50/50)",
        "foreign_partner": "FIT Group sở hữu chi phối",
        "factory_standard": "WHO-GMP & Mở rộng Capsule",
        "gross_margin": 32.8, "net_margin": 8.2, "roe": 11.3, "de_ratio": 0.45,
        "cash_balance": 180,
        "dividend_rate": 10.0,
        "dividend_yield": 2.0,
        "pe": 14.5, "pb": 1.2
    },
    {
        "symbol": "DHT", "name": "CTCP Dược phẩm Hà Tây (Hataphar)", "exchange": "HNX",
        "segment": "Sản xuất thuốc generic cao cấp & Hợp đồng gia công", "channel": "Cân bằng ETC (50%), OTC (50%)",
        "foreign_partner": "ASKA Pharmaceutical (Nhật Bản - 35,0%)",
        "factory_standard": "Nhà máy Công nghệ cao Hataphar (Japan-GMP)",
        "gross_margin": 31.5, "net_margin": 7.8, "roe": 14.2, "de_ratio": 0.35,
        "cash_balance": 260,
        "dividend_rate": 15.0,
        "dividend_yield": 3.0,
        "pe": 15.1, "pb": 1.9
    },
    {
        "symbol": "DVN", "name": "Tổng công ty Dược Việt Nam (Vinapharm)", "exchange": "UPCOM",
        "segment": "Tổng công ty vốn nhà nước, Nắm vốn tại DHG, IMP, OPC, TW1", "channel": "Đầu mối xuất nhập khẩu & Đầu tư vốn",
        "foreign_partner": "SCIC đại diện vốn nhà nước (65%)",
        "factory_standard": "Tập đoàn mẹ của các cty con GMP",
        "gross_margin": 18.2, "net_margin": 5.4, "roe": 8.5, "de_ratio": 0.10,
        "cash_balance": 1250,
        "dividend_rate": 8.0,
        "dividend_yield": 4.7,
        "pe": 18.2, "pb": 1.4
    },
    {
        "symbol": "DP3", "name": "CTCP Dược phẩm Trung Ương 3", "exchange": "HNX",
        "segment": "Sâm Nhung Bổ Thận TW3, Hoàn Bổ Thận Âm", "channel": "Chủ đạo OTC (90%)",
        "foreign_partner": "Nội địa chi phối & Ban điều hành",
        "factory_standard": "WHO-GMP",
        "gross_margin": 58.5, "net_margin": 24.2, "roe": 26.8, "de_ratio": 0.05,
        "cash_balance": 390,
        "dividend_rate": 60.0, # 6,000 đ/cp
        "dividend_yield": 10.0,
        "pe": 7.5, "pb": 1.8
    },
    {
        "symbol": "PMC", "name": "CTCP Dược phẩm Dược liệu Pharmedic", "exchange": "HNX",
        "segment": "Dung dịch sát khuẩn Povidine, Thuốc da liễu", "channel": "OTC & ETC",
        "foreign_partner": "Quỹ ngoại nắm một phần",
        "factory_standard": "WHO-GMP",
        "gross_margin": 46.2, "net_margin": 21.0, "roe": 25.1, "de_ratio": 0.04,
        "cash_balance": 480,
        "dividend_rate": 120.0, # Cổ tức cực khủng 12,000 đ/cp
        "dividend_yield": 9.6,
        "pe": 8.9, "pb": 2.1
    },
    {
        "symbol": "VMD", "name": "CTCP Y Dược phẩm Vimedimex", "exchange": "HOSE",
        "segment": "Phân phối dược phẩm & TTBYT nhập khẩu", "channel": "Phân phối sỉ & Bệnh viện",
        "foreign_partner": "Cổ đông nội địa",
        "factory_standard": "GSP/GDP Kho vận",
        "gross_margin": 8.5, "net_margin": 1.2, "roe": 4.2, "de_ratio": 1.25,
        "cash_balance": 140,
        "dividend_rate": 5.0,
        "dividend_yield": 3.3,
        "pe": 28.5, "pb": 0.9
    },
    {
        "symbol": "PBC", "name": "CTCP Dược phẩm TW I (Pharbaco)", "exchange": "UPCOM",
        "segment": "Thuốc tiêm, Kháng sinh non-betalactam", "channel": "ETC (70%), OTC (30%)",
        "foreign_partner": "Đối tác chiến lược trong nước",
        "factory_standard": "EU-GMP",
        "gross_margin": 24.5, "net_margin": 4.5, "roe": 6.8, "de_ratio": 0.85,
        "cash_balance": 95,
        "dividend_rate": 0.0,
        "dividend_yield": 0.0,
        "pe": 22.0, "pb": 0.8
    },
    {
        "symbol": "LDP", "name": "CTCP Dược Lâm Đồng (Ladophar)", "exchange": "HNX",
        "segment": "Trà Atiso, Cao Atiso, Dược liệu Lâm Đồng", "channel": "OTC & Bán lẻ",
        "foreign_partner": "Tập đoàn Dược phẩm nội địa",
        "factory_standard": "WHO-GMP",
        "gross_margin": 28.4, "net_margin": 2.1, "roe": 3.5, "de_ratio": 0.65,
        "cash_balance": 45,
        "dividend_rate": 0.0,
        "dividend_yield": 0.0,
        "pe": 35.0, "pb": 1.1
    },
    {
        "symbol": "MKP", "name": "CTCP Hóa - Dược phẩm Mekophar", "exchange": "UPCOM",
        "segment": "Kháng sinh Betalactam, Tế bào gốc Mekong Cord", "channel": "ETC & OTC",
        "foreign_partner": "Cổ đông Nhật / Singapore",
        "factory_standard": "WHO-GMP & Ngân hàng tế bào gốc",
        "gross_margin": 32.1, "net_margin": 9.5, "roe": 12.0, "de_ratio": 0.11,
        "cash_balance": 350,
        "dividend_rate": 15.0,
        "dividend_yield": 6.0,
        "pe": 10.2, "pb": 1.2
    },
    {
        "symbol": "TNH", "name": "CTCP Bệnh viện Quốc tế Thái Nguyên", "exchange": "HOSE",
        "segment": "Dịch vụ Bệnh viện tư nhân & Khám chữa bệnh", "channel": "Bệnh viện đa khoa & Sản nhi",
        "foreign_partner": "Quỹ ngoại nắm giữ (trên 20%)",
        "factory_standard": "Tiêu chuẩn Bệnh viện Bộ Y tế",
        "gross_margin": 44.0, "net_margin": 26.5, "roe": 18.2, "de_ratio": 0.40,
        "cash_balance": 180,
        "dividend_rate": 10.0,
        "dividend_yield": 1.4,
        "pe": 14.8, "pb": 1.6
    },
    {
        "symbol": "JVC", "name": "CTCP Đầu tư & PT Y tế Việt Nhật", "exchange": "HOSE",
        "segment": "Phân phối máy móc TTBYT (CT, MRI Hitachi) & Xe khám lưu động", "channel": "Cung ứng bệnh viện",
        "foreign_partner": "Quỹ đầu tư",
        "factory_standard": "Dịch vụ y tế",
        "gross_margin": 21.0, "net_margin": 3.2, "roe": 4.1, "de_ratio": 0.32,
        "cash_balance": 90,
        "dividend_rate": 0.0,
        "dividend_yield": 0.0,
        "pe": 25.0, "pb": 0.7
    }
]

# Đọc file lịch sử giá
data_dir = "market_data/daily"
summary_rows = []

for item in pharma_info:
    sym = item["symbol"]
    csv_path = os.path.join(data_dir, f"{sym}_history.csv")
    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
        if len(df) > 0:
            df['close'] = pd.to_numeric(df['close'], errors='coerce')
            df['volume'] = pd.to_numeric(df['volume'], errors='coerce')
            df = df.dropna(subset=['close']).sort_values(by='date')
            
            # Nhân 1000 nếu giá < 500 (VNDirect trả giá / 1000)
            if df['close'].iloc[-1] < 500:
                df['close'] = df['close'] * 1000
                df['open'] = df['open'] * 1000
                df['high'] = df['high'] * 1000
                df['low'] = df['low'] * 1000
            
            last_close = df['close'].iloc[-1]
            last_date = df['date'].iloc[-1]
            last_vol = df['volume'].iloc[-1]
            
            # Tính 52W High, Low, Drawdown
            df_52w = df.tail(252) if len(df) >= 252 else df
            high_52w = df_52w['high'].max()
            low_52w = df_52w['low'].min()
            dd_52w = ((last_close - high_52w) / high_52w) * 100 if high_52w > 0 else 0
            
            # 1 Month
            chg_1m = 0
            if len(df) >= 22:
                p_1m = df['close'].iloc[-22]
                chg_1m = ((last_close - p_1m) / p_1m) * 100
            
            # 1 Year
            chg_1y = 0
            if len(df) >= 252:
                p_1y = df['close'].iloc[-252]
                chg_1y = ((last_close - p_1y) / p_1y) * 100
                
            # 3 Year
            chg_3y = 0
            if len(df) >= 756:
                p_3y = df['close'].iloc[-756]
                chg_3y = ((last_close - p_3y) / p_3y) * 100
                
            item["close_price"] = round(last_close)
            item["date"] = last_date
            item["high_52w"] = round(high_52w)
            item["low_52w"] = round(low_52w)
            item["drawdown_52w"] = round(dd_52w, 2)
            item["chg_1m"] = round(chg_1m, 2)
            item["chg_1y"] = round(chg_1y, 2)
            item["chg_3y"] = round(chg_3y, 2)
            summary_rows.append(item)
        else:
            print(f"[WARN] Empty data for {sym}")
    else:
        print(f"[WARN] No CSV for {sym}")

res_df = pd.DataFrame(summary_rows)
out_csv = "market_data/pharma_ecosystem_comparison.csv"
res_df.to_csv(out_csv, index=False, encoding='utf-8-sig')
print(f"Đã lưu bảng tổng hợp 17 mã dược vào {out_csv}")
print(res_df[['symbol', 'close_price', 'gross_margin', 'roe', 'dividend_yield', 'drawdown_52w', 'chg_1y']].to_string())
