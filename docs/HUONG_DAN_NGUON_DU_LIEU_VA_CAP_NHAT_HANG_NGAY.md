# CẨM NANG NGUỒN DỮ LIỆU TÀI CHÍNH & QUY TRÌNH TỰ ĐỘNG CẬP NHẬT DỰ ÁN
> **Dành cho Financial Business Analyst (BA) & Đội ngũ Phân tích Dữ liệu**  
> *Dự án: Vietnam Financial Intelligence Portal (Hệ sinh thái BĐS & Dược phẩm)*  
> *Cập nhật lần cuối: Tháng 10/2026*

---

## PHẦN 1: BẢN ĐỒ CÁC NGUỒN DỮ LIỆU TÀI CHÍNH CHÍNH THỐNG & API MIỄN PHÍ

Để đảm bảo số liệu của dự án luôn **chính xác, khách quan, không võ đoán và cập nhật hàng ngày**, dưới đây là danh mục các nguồn dữ liệu gốc và API chất lượng cao tại Việt Nam:

### 1. Nguồn Công Bố Thông Tin & Báo Cáo Tài Chính Chính Thức (Primary Sources)

| Nguồn / Đơn vị | Địa chỉ Website / Hệ thống | Loại dữ liệu khai thác | Cách thức cập nhật |
| :--- | :--- | :--- | :--- |
| **UBCKNN (SSC)** | [congbothongtin.ssc.gov.vn](https://congbothongtin.ssc.gov.vn/) | **Bản cáo bạch**, BCTC Quý/Năm, Báo cáo thường niên, Nghị quyết ĐHCĐ, Thông tin chào bán cổ phiếu/trái phiếu | Dùng script `ssc_downloader.py` (tích hợp Playwright headless) để cào PDF tự động |
| **Sở GDCK TP.HCM (HOSE)** | [hsx.vn](https://www.hsx.vn/) | Công bố thông tin bắt buộc, Thay đổi tỷ lệ sở hữu của cổ đông lớn/nước ngoài, Lịch chi trả cổ tức, BCTC kiểm toán | Web Scraping / RSS Feed |
| **Sở GDCK Hà Nội (HNX)** | [hnx.vn](https://www.hnx.vn/) | Thông tin doanh nghiệp niêm yết HNX & UPCOM; Báo cáo giao dịch nội bộ | Tra cứu trực tiếp / RSS |
| **Chuyên trang Trái phiếu HNX** | [cbtt.hnx.vn](https://cbtt.hnx.vn/) | **Dữ liệu Trái phiếu Doanh nghiệp riêng lẻ**: Lãi suất, kỳ hạn, đỉnh đáo hạn, chậm trả gốc/lãi, tài sản bảo đảm | Tra cứu thủ công hoặc cào dữ liệu định kỳ theo quý |
| **Hiệp hội Trái phiếu VN (VBMA)** | [vbma.org.vn](https://vbma.org.vn/) | Báo cáo thị trường trái phiếu sơ cấp, thứ cấp, lịch đáo hạn trái phiếu theo ngành | Tải báo cáo tháng/quý |
| **Ngân hàng Nhà nước (SBV)** | [sbv.gov.vn](https://www.sbv.gov.vn/) | Số liệu tăng trưởng tín dụng toàn hệ thống, tín dụng BĐS, lãi suất liên ngân hàng, tỷ giá trung tâm | Cập nhật định kỳ tháng/quý |
| **Tổng cục Thống kê (GSO)** | [gso.gov.vn](https://www.gso.gov.vn/) | Tăng trưởng GDP, Chỉ số CPI, Vốn FDI giải ngân thực tế, Xuất nhập khẩu | Báo cáo tình hình KTXH ngày 29 hàng tháng |

---

### 2. Các API Dữ Liệu Giá, Khối Lượng & Chỉ Số Thị Trường (Market Data APIs)

Dự án có thể khai thác các REST API miễn phí và ổn định từ các công ty chứng khoán hàng đầu:

#### A. VNDirect DChart API (Khuyên dùng - Đang tích hợp trong repo)
* **Endpoint OHLCV lịch sử:**
  ```http
  GET https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol={SYMBOL}&from={START_TIMESTAMP}&to={END_TIMESTAMP}
  ```
* **Đặc điểm:** Hoàn toàn miễn phí, không cần API Key/Token, tốc độ phản hồi cực nhanh (<100ms), dữ liệu từ ngày chào sàn đến hiện tại.
* **Các trường trả về:**
  - `t`: Mảng timestamp (Unix epoch).
  - `o`, `h`, `l`, `c`: Giá Mở cửa, Cao nhất, Thấp nhất, Đóng cửa (Lưu ý: Giá trả về đơn vị nghìn đồng, cần nhân 1.000 nếu dùng VNĐ).
  - `v`: Khối lượng giao dịch.

#### B. TCBS Public Insight API (Techcom Securities)
* **Endpoint Lịch sử giá:**
  ```http
  GET https://apipubaws.tcbs.com.vn/stock-insight/v1/stock/bars-long-term?ticker={SYMBOL}&type=stock&resolution=D&from={TIMESTAMP}&to={TIMESTAMP}
  ```
* **Endpoint Chỉ số tài chính & Định giá cơ bản:**
  ```http
  GET https://apipubaws.tcbs.com.vn/tcanalysis/v1/finance/{SYMBOL}/financial-ratio?yearly=0&isAll=true
  ```
  *(Trả về tự động P/E, P/B, ROE, ROA, Biên gộp, D/E qua từng quý theo định dạng JSON chuẩn)*.

#### C. Thư viện Python mã nguồn mở: `vnstock`
* Cài đặt: `pip install vnstock` hoặc `vnstock3`
* Tích hợp lấy giá lịch sử, giá realtime, hồ sơ công ty, cấu trúc cổ đông ngoại, BCTC 4 bảng chuẩn (Cân đối kế toán, Kết quả KD, Lưu chuyển tiền tệ, Thuyết minh).

---

### 3. Các Nền Tảng Trực Quan Hóa & Bóc Tách BCTC Chuyên Sâu (Secondary Terminals)

1. **Simplize ([simplize.vn](https://simplize.vn/)):**
   - Rất mạnh về bóc tách cấu trúc tài chính, chu kỳ chuyển hóa tiền mặt (CCC), biên lợi nhuận, biểu đồ cơ cấu nợ vay qua các năm.
2. **VietstockFinance ([finance.vietstock.vn](https://finance.vietstock.vn/)):**
   - Kho tải file Excel BCTC gốc đầy đủ nhất Việt Nam (có sẵn các bảng biểu chỉ tiêu tài chính từ năm 2005 đến nay).
3. **CafeF ([cafef.vn](https://cafef.vn/)):**
   - Tra cứu nhanh sự kiện quyền (chia cổ tức tiền mặt, phát hành cổ phiếu thưởng), tin tức công bố thông tin tức thời theo từng mã chứng khoán.

---

## PHẦN 2: KIẾN TRÚC PIPELINE TỰ ĐỘNG HÓA DỮ LIỆU CỦA DỰ ÁN

```
                           LUỒNG DỮ LIỆU TỰ ĐỘNG HÀNG NGÀY
                           
    [VNDirect DChart API]          [UBCKNN / SSC Portal]
              │                              │
              ▼                              ▼
    [fetch_pharma_prices.py]       [ssc_downloader.py]
    [market_data_downloader.py]     (BCTC & Cáo bạch PDF)
              │                              │
              ├──────────────────────────────┘
              ▼
    [market_data/daily/*.csv]  ─── Lưu trữ dữ liệu lịch sử giá
              │
              ▼
    [build_market_financial_model.py]
    [build_pharma_model.py]    ─── Tính toán: Drawdown 52W, Margins, Cổ tức, P/E, ROE
              │
              ▼
    [generate_portal_system.py]─── Tái tạo trọn bộ HTML ECharts vào thư mục report/
              │
              ├── report/index.html (Cổng Hub tổng hợp)
              ├── report/bat-dong-san.html (75 mã BĐS & Phụ trợ)
              ├── report/duoc-pham.html (17 mã Dược phẩm)
              └── report/_headers (Cấu hình Cloudflare)
              │
              ▼
    [Git Push] ──────────────────► [Cloudflare Pages Tự Động Triển Khai Toàn Cầu]
```

---

## PHẦN 3: HƯỚNG DẪN VẬN HÀNH 1-CLICK & LÊN LỊCH CHẠY TỰ ĐỘNG

### Cách 1: Chạy Cập Nhật Bằng File Batch (1-Click Update)
Trong thư mục gốc dự án đã có sẵn file script:
👉 **`run_daily_update.bat`**

Chỉ cần **nhấp đúp chuột** vào file `run_daily_update.bat` sau 15:30 các ngày giao dịch:
1. Script sẽ tự động kết nối API tải toàn bộ giá đóng cửa mới nhất của 75 mã BĐS và 17 mã Dược phẩm.
2. Tự động tính toán lại Drawdown 52W, hiệu suất 1M, 1Y, 3Y, P/E, P/B.
3. Tự động tái tạo toàn bộ giao diện HTML và biểu đồ ECharts mới nhất trong thư mục `report/`.

---

### Cách 2: Thiết Lập Windows Task Scheduler Chạy Tự Động 16:00 Hàng Ngày

Để máy tính tự động cập nhật mà bạn không cần phải làm gì thủ công:
1. Nhấn phím `Windows + R`, gõ `taskschd.msc` và nhấn Enter.
2. Chọn **Action** > **Create Basic Task...**
3. Đặt tên: `StockVN_Daily_Financial_Update`.
4. Trigger: Chọn **Daily** (Hàng ngày), thời gian: **16:00:00** (Sau khi phiên ATC kết thúc và dữ liệu đóng cửa đã ổn định).
5. Action: Chọn **Start a program**:
   - **Program/script:** `f:\Project\stockvn\run_daily_update.bat`
   - **Start in:** `f:\Project\stockvn`
6. Nhấn **Finish**.

---

### Cách 3: Tự Động Triển Khai Lên Cloudflare Pages
Nếu bạn đã kết nối thư mục `report` này với kho mã nguồn **GitHub**:
Thêm 3 dòng sau vào cuối file `run_daily_update.bat` để sau khi cập nhật dữ liệu máy sẽ tự động đẩy lên website:
```bat
git add report/ market_data/
git commit -m "Auto daily update: %date% %time%"
git push origin main
```
Ngay khi git push thành công, **Cloudflare Pages sẽ tự động kích hoạt Webhook và cập nhật trang web public của bạn chỉ trong 30 giây!**
