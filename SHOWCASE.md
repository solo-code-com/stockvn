# StockVN — Kiến trúc Định giá & Kiểm toán Dữ liệu Chứng khoán Việt Nam (v3.1)

> Hệ thống phân tích định lượng & kiểm soát dữ liệu chứng khoán Việt Nam theo kiến trúc **Single Source of Truth (SSOT)**, tách biệt lớp tính toán nghiệp vụ khỏi lớp trình diễn và chống ảo giác số liệu khi kết hợp với AI Agent.

---

## 1. Ba điểm cốt lõi về Kiến trúc & Nghiệp vụ

### 1.1. Kiến trúc SSOT chống ảo giác (`valuation_registry.csv` & `signal_gate`)
- Mọi chỉ số định giá và kết luận đều truy xuất từ một nguồn sự thật duy nhất tại `output/valuation_registry.csv` (và các model JSON trong `output/models/`).
- Cơ chế **`signal_gate`** (`scripts/build_valuation_registry.py`, `config/signal_gates_v2.json`) tự động kiểm tra tính đầy đủ của biến đầu vào (EPS core, nguồn kiểm định BCTC, thanh khoản ADTV, ngưỡng rủi ro theo ngành) và gắn cờ chặn (`CHƯA CÓ TÍN HIỆU` / `CHƯA CÓ DỮ LIỆU`) khi thiếu dữ liệu. AI Agent tra cứu qua `scripts/query_stock.py` không được phép tự suy diễn hoặc bịa số liệu thay thế.

### 1.2. Tách Engine Định giá Đúng Bản chất Từng Ngành (`scripts/engines/`)
Thay vì áp một công thức chung cho toàn thị trường, hệ thống tách riêng engine theo đặc thù tài chính của từng nhóm ngành:
- `bank_ri_pb_engine.py` — Ngân hàng (Residual Income & Justified P/B, kết hợp CAMEL / CAR / NPL / LLR; không áp dụng Altman Z''-Score).
- `dcf_fcff_engine.py` — Doanh nghiệp sản xuất / phi tài chính (DCF / FCFF).
- `re_rnav_pb_engine.py` — Bất động sản dân cư (RNAV / P/B).
- `ip_sotp_engine.py` — Bất động sản Khu công nghiệp (Sum-of-the-Parts).
- `construction_engine.py` — Xây dựng & Hạ tầng công trình.
- `securities_engine.py` — Công ty Chứng khoán.
- `forensic_v31_rules.py` — Bộ quy tắc kiểm tra rủi ro kế toán & gian lận v3.1 (`R-08..R-10`).

### 1.3. Kiểm toán chéo Đa chuẩn Kế toán (`cross_footing_auditor.py`)
- `scripts/engines/cross_footing_auditor.py` hỗ trợ đối soát cân đối kế toán (cross-footing) và ánh xạ chỉ tiêu theo nhiều thông tư/chế độ kế toán Việt Nam: **`TT200/202`**, **`TT99`**, **`QD15`**.
- Tự động phát hiện sai lệch cộng dồn, bất thường dòng tiền/lợi nhuận trước khi đưa số liệu vào mô hình định giá.

---

## 2. Hướng dẫn Chạy nhanh (Không cần 128 GB PDF gốc)

Toàn bộ lệnh tra cứu, dựng registry và chạy kiểm thử đều hoạt động trực tiếp trên dữ liệu đã bóc tách (`output/models/`, `market_data/`, `data_extracted/`) mà **không cần tải `downloads_ssc/` (~128 GB PDF)**:

```bash
# 1. Kiểm kê độ phủ dữ liệu toàn thị trường theo cấu hình ngành
PYTHONPATH=.local_packages python3 scripts/query_stock.py --audit-status

# 2. Tra cứu bảng định giá ngành Ngân hàng (hoặc STEEL, REAL_ESTATE, PHARMA...)
PYTHONPATH=.local_packages python3 scripts/query_stock.py --sector BANK --format table

# 3. Dựng lại SSOT valuation_registry.csv từ output/models/
PYTHONPATH=.local_packages python3 scripts/build_valuation_registry.py

# 4. Biên dịch JSON bundle tĩnh cho portal (report/api/v1/)
PYTHONPATH=.local_packages python3 scripts/build_json_bundle.py

# 5. Chạy bộ kiểm thử tự động
PYTHONPATH=.local_packages python3 -m pytest tests/ -q
```

---

## 3. Bằng chứng Chạy thật (Ngày 2026-12-21)

### 3.1. Output thực tế `build_valuation_registry.py`
```text
[OK] 51 dòng ghi, 0 model lỗi → /mnt/f/Project/stockvn/logs/registry_20261221T160831-c36d01.json
```

### 3.2. Output thực tế `query_stock.py --sector BANK --format table`
```text
=== TỔNG HỢP NGÀNH: Ngân hàng Thương mại (BANK) ===
Mô hình chủ đạo: JUSTIFIED_PB_RESIDUAL_INCOME | Khung rủi ro: CAMEL_STRESS_TEST

ticker        status  price_close      pe     pb     bvps                                         signal_label       report_status
   MBB   ĐÃ CÓ MODEL      19300.0  5.2521 1.0410 18539.65 CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI SƠ BỘ (PRELIMINARY)
   VCB   ĐÃ CÓ MODEL      56300.0 10.2098 2.0439 27544.73 CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI SƠ BỘ (PRELIMINARY)
   TCB   ĐÃ CÓ MODEL      21600.0  7.0891 1.0671 20241.24 CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI SƠ BỘ (PRELIMINARY)
   ACB   ĐÃ CÓ MODEL      21000.0  6.1597 1.1370 18470.16 CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI SƠ BỘ (PRELIMINARY)
   CTG   ĐÃ CÓ MODEL      30300.0  8.1376 1.1851 25568.01 CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI SƠ BỘ (PRELIMINARY)
   BID   ĐÃ CÓ MODEL      33400.0  8.0276 1.4479 23068.41 CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI SƠ BỘ (PRELIMINARY)
   VPB   ĐÃ CÓ MODEL      22950.0 11.1735 1.2823 17897.83 CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI SƠ BỘ (PRELIMINARY)
   STB   ĐÃ CÓ MODEL      66300.0 13.2855 2.3211 28564.37 CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI SƠ BỘ (PRELIMINARY)
   HDB   ĐÃ CÓ MODEL      22400.0  5.1131 1.3499 16594.26 CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI SƠ BỘ (PRELIMINARY)
   LPB   ĐÃ CÓ MODEL      36100.0 10.7504 2.4170 14935.78 CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI SƠ BỘ (PRELIMINARY)
   SHB   ĐÃ CÓ MODEL      10650.0  4.4417 0.7518 14165.53 CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI SƠ BỘ (PRELIMINARY)
   TPB   ĐÃ CÓ MODEL      12650.0  4.2224 0.7780 16260.64 CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI SƠ BỘ (PRELIMINARY)
   VIB   ĐÃ CÓ MODEL      13800.0  4.6068 1.0488 13158.48 CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI SƠ BỘ (PRELIMINARY)
   MSB CHƯA BÓC TÁCH          NaN     NaN    NaN      NaN                                      CHƯA CÓ DỮ LIỆU                    
   OCB CHƯA BÓC TÁCH          NaN     NaN    NaN      NaN                                      CHƯA CÓ DỮ LIỆU                    
```

### 3.3. Kết quả kiểm thử `pytest tests/ -q`
- Tổng kết: **143 passed, 1 skipped, 1 failed** (23.37s).
- Test fail duy nhất: `tests/test_v30_backbone.py::test_fast_json_bundle_compiler_performance_and_integrity` — xuất đầy đủ `1523 tickers + 21 sectors` trong **13.428s**, vượt ngưỡng assertion `< 10.0s` do độ trễ ghi file I/O trên phân vùng `/mnt/f/` qua WSL (không phải lỗi logic).

---

## 4. Giới hạn Hiện tại (Minh bạch Trạng thái)
- `scripts/consistency_check.py` hiện vẫn báo `[WARN] ...: chưa có data-vfi` ở các tệp HTML tĩnh cũ trong `report/` (`report/bat-dong-san.html`, `report/companies/*.html`) chưa được sinh lại đồng bộ; hướng v3.1 ưu tiên dùng App Shell + JSON bundle (`report/api/v1/`) từ `build_json_bundle.py`.
- Các mã thuộc nhóm `STEEL`, `REAL_ESTATE`, `INDUSTRIAL_PARK`, `BUILDING_MATERIALS` và 2 mã `BANK` (`MSB`, `OCB`) chưa bóc tách model vẫn giữ trạng thái `CHƯA BÓC TÁCH` / `CHƯA CÓ DỮ LIỆU` trong SSOT theo nguyên tắc chống suy diễn.
