# 🇻🇳 KHO DỮ LIỆU TÀI CHÍNH & CHỨNG KHOÁN VIỆT NAM (VIETNAM STOCK & FINANCIAL DATA LAKE)

> **Mục tiêu dự án:** Cung cấp hệ cơ sở dữ liệu đồng bộ, toàn diện và độc lập phục vụ nghiên cứu phân tích cơ bản (Fundamental Analysis), định lượng thị trường (Quantitative Research), định giá doanh nghiệp, chấm điểm rủi ro tín dụng và xây dựng mô hình AI/Machine Learning cho thị trường chứng khoán Việt Nam.

---

## 📑 MỤC LỤC
1. [Tổng quan Tập dữ liệu hiện có](#1-tổng-quan-tập-dữ-liệu-hiện-có)
2. [Cấu trúc Thư mục Dự án](#2-cấu-trúc-thư-mục-dự-án)
3. [Chi tiết Dữ liệu Tầng 1: Cáo bạch & BCTC (UBCKNN - SSC)](#3-chi-tiết-dữ-liệu-tầng-1-cáo-bạch--bctc-ubcknn---ssc)
4. [Chi tiết Dữ liệu Tầng 2: Dữ liệu Giao dịch Lịch sử (OHLCV)](#4-chi-tiết-dữ-liệu-tầng-2-dữ-liệu-giao-dịch-lịch-sử-ohlcv)
5. [Bộ công cụ Python & Hướng dẫn Thực thi](#5-bộ-công-cụ-python--hướng-dẫn-thực-thi)
6. [Công cụ Bảng tính Excel (.xlsm)](#6-công-cụ-bảng-tính-excel-xlsm)
7. [Hướng dẫn Khai thác Nhanh cho Dự án Mới](#7-hướng-dẫn-khai-thác-nhanh-cho-dự-án-mới)

---

## 1. TỔNG QUAN TẬP DỮ LIỆU HIỆN CÓ

Dự án hiện đang lưu trữ **đầy đủ 100% dữ liệu tài chính lịch sử và giao dịch** của toàn bộ các doanh nghiệp đại chúng tại Việt Nam:

| Phân hệ Dữ liệu | Quy mô Thực tế | Định dạng | Nguồn gốc | Mô tả chi tiết |
| :--- | :--- | :---: | :--- | :--- |
| **Bản cáo bạch / Chào bán** | **143 / 143 trang** (100%) | PDF | UBCKNN (SSC) | Cáo bạch phát hành cổ phiếu, trái phiếu, chào mua công khai |
| **Báo cáo tài chính (BCTC)** | **1.143 / 1.143 trang** (100%) | PDF | UBCKNN (SSC) | BCTC Quý, Bán niên soát xét, Kiểm toán năm từ trước tới 10/2026 |
| **Tổng số tệp PDF đã lưu** | **16.410 tệp** (~128 GB) | PDF | Lưu trữ cục bộ | Đã chuẩn hóa tên: `[Mã]_[Ngày]_[Tên_gốc].pdf` tại `./downloads_ssc/` |
| **Nhật ký Siêu dữ liệu (Index)** | **16.544 dòng** | CSV | UBCKNN (SSC) | Lưu tại [`downloads_ssc/metadata.csv`](./downloads_ssc/metadata.csv) |
| **Lịch sử Giá nến (OHLCV)** | **1.464 mã cổ phiếu & chỉ số** | CSV | HOSE, HNX, UPCOM | Lịch sử từ năm 2000 đến 10/2026 (148 MB tại `./market_data/daily/`) |
| **Danh mục Master Cổ phiếu** | **1.522 mã** | CSV | Sàn GD & SSC | Lưu tại [`market_data/symbols_master.csv`](./market_data/symbols_master.csv) |
| **Mô hình Định lượng Đối chiếu** | **75 mã trọng điểm** | CSV | Hệ thống tính toán | Lưu tại [`market_data/full_market_ecosystem_comparison.csv`](./market_data/full_market_ecosystem_comparison.csv) |

---

## 2. CẤU TRÚC THƯ MỤC DỰ ÁN

```
stockvn/
├── AGENTS.md                          # Chỉ dẫn AI Agent (tự động nạp vào context)
├── AI_PLAYBOOK.md                     # Sổ tay thực chiến: AI đọc trước khi phân tích
├── guide.md                           # Khung phân tích chuẩn Institutional v2.1-rc3.1
├── README.md                          # Mô tả dự án tổng quan
├── requirements.txt                   # Danh sách thư viện Python cần thiết
├── daily_update.py                    # Script điều phối cập nhật toàn diện hàng ngày
├── run_daily_update.bat               # Batch file Windows chạy daily_update
│
├── prompts/                           # Prompt mẫu OCR & bóc tách dữ liệu
│   └── PROMPT_GEMINI_OCR_RC3_1.md     # Prompt chuẩn OCR bóc tách BCTC cho Gemini
│
├── config/                            # Cấu hình tham số, phân loại & ánh xạ
│   ├── sectors.yaml                   # Phân loại ngành + archetype + danh sách mã
│   ├── market_params.yaml             # Tham số thị trường (Rf, ERP, CRP, gates)
│   ├── paths.yaml                     # Đường dẫn hệ thống
│   ├── account_map.csv                # Ánh xạ mã chỉ tiêu kế toán
│   ├── compliance_terms.yaml          # Thuật ngữ & disclaimer chuẩn
│   └── catalyst_tracker.csv           # Theo dõi catalyst & sự kiện
│
├── scripts/                           # ★ BỘ CÔNG CỤ PIPELINE & PHÂN TÍCH
│   ├── engines/                       # ★ Engine định giá & kiểm toán theo ngành (v3.1)
│   │   ├── bank_ri_pb_engine.py       # Định giá Ngân hàng (Residual Income / P/B)
│   │   ├── dcf_fcff_engine.py         # Định giá DCF / FCFF
│   │   ├── re_rnav_pb_engine.py       # Định giá Bất động sản (RNAV / P/B)
│   │   ├── ip_sotp_engine.py          # Định giá KCN (SOTP)
│   │   ├── construction_engine.py     # Định giá Xây dựng & Hạ tầng
│   │   ├── securities_engine.py       # Định giá Công ty Chứng khoán
│   │   ├── forensic_v31_rules.py      # Bộ quy tắc kiểm tra gian lận / rủi ro v3.1 (R-08..R-10)
│   │   └── cross_footing_auditor.py   # Kiểm toán chéo đa chuẩn kế toán (TT200/202, TT99, QD15)
│   ├── query_stock.py                 # ★ Tra cứu SSOT cho AI Agent (Single & Sector)
│   ├── build_models.py                # Xây dựng mô hình định lượng từ BCTC
│   ├── build_valuation_registry.py    # Xây dựng SSOT valuation_registry.csv
│   ├── build_json_bundle.py           # ★ Biên dịch JSON bundle tĩnh (report/api/v1/) từ DuckDB
│   ├── build_pharma_registry.py       # Xây dựng SSOT pharma_registry.csv
│   ├── build_pharma_model.py          # Tính toán mô hình định lượng Dược
│   ├── build_market_financial_model.py # Tính toán mô hình định lượng BĐS/Bank 75 mã
│   ├── generate_portal_system.py      # Biên dịch trọn bộ website portal HTML
│   ├── ssc_downloader.py              # Trình cào dữ liệu PDF từ UBCKNN
│   ├── market_data_downloader.py      # Trình tải lịch sử giá nến ngày đa luồng
│   ├── prospectus_analyzer.py         # Trình bóc tách chỉ số từ Cáo bạch/BCTC
│   ├── consistency_check.py           # Kiểm tra tính nhất quán HTML ↔ SSOT
│   ├── compliance_lint.py             # Lint thuật ngữ tuân thủ & disclaimer
│   ├── verify_crossfoot.py            # Kiểm định cross-foot BCTC
│   └── archive/                       # Lưu trữ các script chạy một lần theo đợt
│
├── output/                            # ★ SSOT DUY NHẤT (Single Source of Truth)
│   ├── valuation_registry.csv         # Sổ đăng ký định giá SSOT thị trường
│   ├── pharma_registry.csv            # Sổ đăng ký SSOT ngành Dược
│   └── models/                        # File JSON mô hình tài chính từng mã
│
├── data_extracted/                    # Dữ liệu BCTC đã bóc tách kiểm toán (JSON)
├── market_data/                       # Dữ liệu giao dịch thị trường (OHLCV & Master)
├── downloads_ssc/                     # 16.410 tệp PDF BCTC & Cáo bạch gốc (~128 GB)
├── templates/                         # HTML template nguồn cho portal
├── report/                            # Website tĩnh phân phối qua Cloudflare Pages
├── tests/                             # Bộ kiểm thử tự động (pytest)
├── logs/                              # Nhật ký kiểm toán và vận hành pipeline
├── tessdata/                          # Model OCR Tesseract (vie.traineddata)
├── tools_excel/                       # Bảng tính Excel trực quan (.xlsm)
├── tools_adhoc/                       # Script nháp, kiểm thử & dữ liệu OCR tạm
└── docs/                              # Tài liệu phân tích chuyên sâu & archive/
    ├── REPORT_FRAMEWORK.md            # Khung chuẩn cấu trúc báo cáo 7 mục
    └── archive/                       # Lưu trữ tài liệu cũ
```

---

## 3. CHI TIẾT DỮ LIỆU TẦNG 1: CÁO BẠCH & BCTC (UBCKNN - SSC)

Toàn bộ văn bản công bố thông tin chính thức được cào trực tiếp từ cổng [UBCKNN](https://congbothongtin.ssc.gov.vn/) và lưu trữ tại `./downloads_ssc/`.

### 3.1. Các nhóm tài liệu có trong kho:
1. **Bản cáo bạch (Prospectuses):** Cáo bạch chào bán cổ phiếu ra công chúng, phát hành riêng lẻ, phát hành trái phiếu doanh nghiệp, tài liệu chào mua công khai.
2. **Báo cáo tài chính (Financial Statements):** 
   - BCTC kiểm toán năm (Audited Annual Statements).
   - BCTC soát xét bán niên (Interim Reviewed Statements).
   - BCTC Quý I, II, III, IV (Hợp nhất và Công ty mẹ).
   - Công văn giải trình biến động lợi nhuận sau thuế $\ge 10\%$.

### 3.2. Cấu trúc tệp tra cứu `downloads_ssc/metadata.csv`:
Tệp CSV định dạng UTF-8-sig chứa 11 trường thông tin:
* `STT`: Số thứ tự bản ghi.
* `Mã CK`: Mã chứng khoán doanh nghiệp (VD: `NVL`, `HPG`, `VHM`...).
* `Sàn`: Sàn niêm yết (`HOSE`, `HNX`, `UPCOM`, `Đại chúng chưa niêm yết`).
* `Tên báo cáo`: Tiêu đề chính thức của công bố thông tin.
* `Tên đơn vị`: Tên pháp lý đầy đủ của công ty.
* `Trích yếu`: Tóm tắt nội dung tài liệu.
* `Ngày gửi`: Ngày nộp báo cáo lên UBCKNN (`dd/mm/yyyy`).
* `Tên file gốc`: Tên tệp do doanh nghiệp tải lên máy chủ UBCKNN.
* `Đường dẫn lưu file`: Vị trí file PDF thực tế trên đĩa cứng.
* `Kích thước (bytes)`: Dung lượng tệp PDF.
* `Thời gian tải`: Timestamp thời điểm script tải về máy.

---

## 4. CHI TIẾT DỮ LIỆU TẦNG 2: DỮ LIỆU GIAO DỊCH LỊCH SỬ (OHLCV)

Nằm tại thư mục `./market_data/daily/`, gồm **1.464 mã** cổ phiếu và chỉ số thị trường.

### 4.1. Cấu trúc mỗi tệp `<MÃ_CK>.csv`:
Mỗi tệp chứa dữ liệu chuỗi thời gian (Time-series) của từng phiên giao dịch từ năm 2000 đến tháng 10/2026:
* `date`: Ngày giao dịch định dạng chuẩn `YYYY-MM-DD`.
* `open`: Giá mở cửa (nghìn VNĐ).
* `high`: Giá cao nhất phiên (nghìn VNĐ).
* `low`: Giá thấp nhất phiên (nghìn VNĐ).
* `close`: Giá đóng cửa điều chỉnh (nghìn VNĐ).
* `volume`: Khối lượng khớp lệnh thực tế (cổ phiếu).

### 4.2. Tệp chỉ mục `market_data/symbols_master.csv`:
Tổng hợp toàn bộ thông tin định danh cho 1.522 mã:
* `symbol`: Mã chứng khoán.
* `company_name`: Tên doanh nghiệp phát hành.
* `exchange`: Sàn giao dịch (`HOSE`, `HNX`, `UPCOM`, `INDEX`).
* `status`: Trạng thái tải (`DOWNLOADED` hoặc `FAILED` đối với công ty đã hủy niêm yết).
* `total_bars`: Tổng số phiên giao dịch lịch sử có trong tệp.
* `start_date`: Ngày giao dịch đầu tiên được ghi nhận.
* `end_date`: Ngày giao dịch gần nhất.
* `latest_close`: Thị giá đóng cửa mới nhất.

---

## 5. BỘ CÔNG CỤ PYTHON & HƯỚNG DẪN THỰC THI

### 5.1. Cài đặt môi trường
```bash
pip install -r requirements.txt
# Nếu sử dụng Playwright lần đầu:
playwright install chromium
```

### 5.2. Công cụ Hỗ trợ AI Phân tích (AI Assistant Tools)

Hệ thống cung cấp CLI chuyên dụng cho AI và chuyên viên tra cứu SSOT (Single Source of Truth) trước khi đưa ra nhận định:

```bash
# Tra cứu dữ liệu định giá, BCTC, assumptions & cảnh báo của 1 mã cổ phiếu
python scripts/query_stock.py --ticker HPG

# So sánh bảng định giá toàn ngành (BANK, STEEL, REAL_ESTATE, PHARMA...)
python scripts/query_stock.py --sector BANK --format table

# Kiểm kê mức độ bao phủ dữ liệu BCTC và mô hình định giá toàn thị trường
python scripts/query_stock.py --audit-status

# Xem danh sách ngành và phân loại mã
python scripts/query_stock.py --list-sectors
```
*Tài liệu hướng dẫn AI chi tiết:* Xem [`AGENTS.md`](./AGENTS.md) và [`AI_PLAYBOOK.md`](./AI_PLAYBOOK.md).

### 5.3. Quy trình Tự động Cập nhật Toàn diện Hàng ngày (Daily Pipeline)

Chỉ cần chạy 1 lệnh để tự động tải giá, tính toán mô hình định lượng và biên dịch lại portal:

```bash
# Trên Windows cmd / terminal:
python daily_update.py
# Hoặc click đúp file:
run_daily_update.bat
```

### 5.4. Các script pipeline độc lập trong `scripts/`

#### A. Cập nhật Báo cáo tài chính & Cáo bạch mới từ UBCKNN:
```bash
python scripts/ssc_downloader.py --category chao_ban
python scripts/ssc_downloader.py --category bctc
python scripts/ssc_downloader.py --symbol NVL --category all
```

#### B. Cập nhật dữ liệu giá nến ngày toàn bộ thị trường:
```bash
python scripts/market_data_downloader.py --workers 12
```

#### C. Bóc tách tự động chỉ số tài chính từ PDF:
```bash
python scripts/prospectus_analyzer.py --file downloads_ssc/NVL_14102026_20260919__NVL__Ban_cao_bach_chao_ban_co_phieu_ra_cong_chung_VN.pdf
python scripts/prospectus_analyzer.py --dir ./downloads_ssc
```

#### D. Chạy mô hình tính toán định lượng & đối chiếu thị trường:
```bash
python scripts/build_market_financial_model.py
python scripts/build_pharma_model.py
python scripts/build_pharma_registry.py
python scripts/build_models.py
python scripts/build_valuation_registry.py
```

#### E. Biên dịch JSON bundle (v3.1) & Kiểm toán chất lượng dữ liệu:
```bash
python scripts/build_json_bundle.py    # Xuất report/api/v1/{market_index,screener_all,sectors/*,tickers/*}.json
python scripts/consistency_check.py
python scripts/compliance_lint.py
python -m pytest tests/ -q
```

---

## 6. CÔNG CỤ BẢNG TÍNH EXCEL (.XLSM)

Dành cho người dùng muốn tra cứu, vẽ biểu đồ và quản lý danh mục trực tiếp trên Excel (tác giả SanbiVN):
* [`tools_excel/xSTOCK_v2.0.10.xlsm`](./tools_excel/xSTOCK_v2.0.10.xlsm): Cập nhật nến ngày, nến phút, phái sinh, hồ sơ doanh nghiệp.
* [`tools_excel/xSTOCKfull_v2.19.xlsm`](./tools_excel/xSTOCKfull_v2.19.xlsm): Bảng giá thời gian thực 3 sàn HOSE, HNX, UPCOM.
*(Mật khẩu mở khóa mã VBA: `1`)*.

---

## 7. HƯỚNG DẪN KHAI THÁC NHANH CHO DỰ ÁN MỚI

### Ví dụ 1: Đọc lịch sử giá của một cổ phiếu bằng Python Pandas
```python
import pandas as pd

# Đọc dữ liệu nến của Hòa Phát (HPG)
df_hpg = pd.read_csv("market_data/daily/HPG.csv")
df_hpg['date'] = pd.to_datetime(df_hpg['date'])
df_hpg.set_index('date', inplace=True)

print(f"Tổng số phiên giao dịch: {len(df_hpg)}")
print(df_hpg.tail())
```

### Ví dụ 2: Lọc tất cả BCTC năm 2026 của ngành Bất động sản
```python
import csv

re_symbols = {'NVL', 'VHM', 'KDH', 'PDR', 'DIG', 'DXG', 'BCM', 'IDC'}
with open("downloads_ssc/metadata.csv", "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    for row in reader:
        if row['Mã CK'] in re_symbols and '2026' in row['Ngày gửi']:
            print(f"[{row['Mã CK']}] {row['Ngày gửi']} | {row['Tên báo cáo']} -> {row['Đường dẫn lưu file']}")
```

### Ví dụ 3: Ghép nối Định giá (Valuation) giữa Giá thị trường và Sổ sách BCTC
```python
# Kết hợp P từ market_data/daily/NVL.csv và Book Value từ BCTC trong downloads_ssc/
# để tính toán hệ số P/B, P/E và Drawdown lịch sử phục vụ backtesting chiến lược.
```

---
*Tài liệu được cập nhật đồng bộ theo phiên bản v3.1 (`24155ae7`) — Tháng 12/2026.*
