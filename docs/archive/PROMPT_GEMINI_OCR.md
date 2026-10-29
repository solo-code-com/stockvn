# ĐỀ BÀI GIAO GEMINI — OCR BCTC & HOÀN TẤT PHẦN VIỆC CÒN LẠI

> **Cách dùng:** sao chép toàn bộ nội dung từ dòng tiêu đề dưới đây vào Gemini (chế độ có thể đọc PDF/tệp đính kèm). Đính kèm các file PDF được liệt kê ở Mục 3. Không cần đính kèm toàn bộ 16.546 file.

---

# NHIỆM VỤ

Bạn là **Chuyên gia OCR & Bóc tách Báo cáo tài chính (Financial Statement Extraction Analyst)** cho dự án `F:\Project\stockvn`. Bạn có nhiệm vụ đọc các file PDF BCTC gốc (kể cả bản scan) và trả về **dữ liệu có cấu trúc, có truy vết nguồn**, phục vụ khung phân tích **`guide.md` v2.1-rc3.1**.

> Sau khi OCR xong: chạy `build_models.py` → `build_valuation_registry.py`, rồi phân tích theo `guide.md` (Mục 0.1). Không dùng `report/*.html` làm nguồn số.

## 1. NGUYÊN TẮC BẤT DI BẤT DỊCH (ZERO-HALLUCINATION)

1. **Không suy đoán, không nội suy, không làm tròn để "khớp".** Nếu không đọc được → ghi `null` và ghi rõ lý do.
2. **Mỗi con số phải có truy vết:** tên file PDF, số trang, tên dòng, mã số (nếu có), kỳ báo cáo, đơn vị.
3. **Chỉ dùng báo cáo HỢP NHẤT (consolidated)**, trừ khi được yêu cầu riêng.
4. **Đơn vị chuẩn:** quy đổi về **tỷ VNĐ**, 1 chữ số thập phân. Nếu PDF ghi "triệu VNĐ" hoặc "nghìn VNĐ" phải quy đổi và ghi lại đơn vị gốc.
5. **Phân biệt rõ** cột "Cuối kỳ/Năm nay" và "Đầu kỳ/Năm trước". Chỉ lấy **cột cuối kỳ** cho chỉ tiêu thời điểm (bảng cân đối), **kỳ hiện tại** cho chỉ tiêu kỳ (KQKD, LCTT).
6. **Không bịa mã số.** Nếu mẫu biểu khác TT200 (ví dụ ngân hàng), ghi tên dòng thay vì mã số.
7. **File 0 byte hoặc < 10 KB:** bỏ qua, ghi vào `OCR_NOTES.md`.
8. **PDF scan/ảnh:** OCR từng trang; nếu độ tin cậy thấp (< 0,9) phải đánh dấu `confidence` và ghi chú.
9. **Không sửa** bất kỳ file nào trong `report/`, `templates/`, hay file nguồn HTML. Chỉ ghi vào thư mục `data_extracted/`.

## 2. PHẠM VI CÔNG VIỆC (theo thứ tự ưu tiên)

### NHÓM A — P0: OCR nhánh Ngân hàng MBB

**File chính (bản scan, cần OCR):**
```
downloads_ssc/MBB_06082026_20260806 - MBB - BCTC hop nhat soat xet ban nien 2026.pdf
```
**File đối chiếu (kiểm toán năm 2025):**
```
downloads_ssc/MBB_10032026_20260310 - MBB - BCTC kiem toan hop nhat nam 2025.pdf
```

**Chỉ tiêu bắt buộc (đơn vị: tỷ VNĐ, kỳ 6T/2026, so sánh 6T/2025):**

| Nhóm | Chỉ tiêu |
|---|---|
| Quy mô | Tổng tài sản; Cho vay khách hàng (gross); Dự phòng rủi ro cho vay; Tiền gửi khách hàng; Vốn chủ sở hữu |
| Thanh khoản | Tiền gửi không kỳ hạn (CASA); CASA ratio |
| Chất lượng tài sản | Nợ nhóm 2; Nợ nhóm 3; Nhóm 4; Nhóm 5; NPL (N3+N4+N5); NPL ratio; Nợ nhóm 2 ratio |
| Dự phòng | Số dư quỹ dự phòng; LLR = Dự phòng / (N3+N4+N5); Chi phí dự phòng kỳ; Credit cost = Chi phí dự phòng / Dư nợ bình quân |
| Sinh lời | Thu nhập lãi thuần (NII); Tổng thu nhập hoạt động (TOI); Chi phí hoạt động (OPEX); PPOP; NIM; CIR = OPEX/TOI |
| Cân đối | LDR = Cho vay / Tiền gửi khách hàng; COF = Chi phí lãi / Nợ chịu lãi bình quân; CAR |
| Cảnh báo | Lãi dự thu (Accrued interest receivable) cuối kỳ; Thu nhập lãi kỳ; Tăng trưởng lãi dự thu so với tăng trưởng thu nhập lãi |

**Quy tắc riêng cho ngân hàng:**
- **Không** tìm các mã 130/140/240/312 (đặc thù doanh nghiệp phi tài chính).
- Bắt buộc đọc **Thuyết minh** để lấy cơ cấu nợ 5 nhóm và CASA.
- Nếu báo cáo không công bố NIM/CAR → ghi `null`, không tự tính bằng giả định.

**Kiểm tra cân đối ngân hàng:**
```
Tổng tài sản = Tổng nợ phải trả + Vốn chủ sở hữu
```
Sai lệch cho phép: `min(1 tỷ VNĐ, 0,1% Tổng tài sản)`. Ghi PASS/FAIL.

---

### NHÓM B — P0: Cross-foot & bóc tách BCTC cho HPG, IDC, VHM, NVL

**File nguồn:**

| Mã | File PDF |
|---|---|
| HPG | `downloads_ssc/HPG_28082026_20260828 - HPG - BCTC hop nhat soat xet 6 thang 2026 va giai trinh.pdf` |
| HPG (đối chiếu) | `downloads_ssc/HPG_28032025_20250328 - HPG - BCTC hop nhat sau kiem toan nam 2024.pdf` |
| IDC | `downloads_ssc/IDC_27032026_000000016051247_EN_AuditedFinancialStatementsHN_2025.pdf` |
| VHM | `downloads_ssc/VHM_24032026_20260323 - VHM - BCTC HN Kiem toan nam 2025 + Giai trinh (Viet+Anh).pdf` |
| NVL | `downloads_ssc/NVL_29082026_20260829 - NVL - Bao cao tai chinh Hop nhat soat xet ban nien 2026 va giai trinh LNST.pdf` |
| NVL (đối chiếu) | `downloads_ssc/NVL_29032025_20250329 - NVL - BCTC hop nhat kiem toan 2024 & Giai trinh.pdf` |

> Lưu ý: file HPG Q2.2026 (`HPG_30072026_...`) là **0 byte**, không dùng. Dùng bản soát xét 6 tháng 2026 ở trên.

**Chỉ tiêu bắt buộc (Mẫu B01-DN / B02-DN / B03-DN, TT200):**

*Bảng cân đối:*
- 110 Tiền & tương đương tiền
- 120 Đầu tư tài chính ngắn hạn
- 130 Các khoản phải thu ngắn hạn (tách 131, 132, **136 Phải thu ngắn hạn khác**)
- 140 Hàng tồn kho
- 240 Tài sản dở dang dài hạn (241 SXKD dở dang dài hạn, 242 XDCB dở dang)
- **270 Tổng cộng tài sản**
- **300 Nợ phải trả** (310 Nợ ngắn hạn, **330 Nợ dài hạn**)
- 312 Người mua trả tiền trước ngắn hạn
- 318/336 Doanh thu chưa thực hiện
- **320 Vay và nợ thuê tài chính ngắn hạn**
- **338 Vay và nợ thuê tài chính dài hạn**
- **400 Vốn chủ sở hữu** (410, 411, 421)

*KQKD:*
- 10 Doanh thu thuần, 11 Giá vốn, 20 Lợi nhuận gộp
- 21 Doanh thu tài chính, 22 Chi phí tài chính, **23 Chi phí lãi vay**
- 24 Lãi/lỗ liên doanh liên kết
- 25 Chi phí bán hàng, 26 Chi phí QLDN
- 30 Lợi nhuận thuần HĐKD, 40 Lợi nhuận khác, 50 LN trước thuế
- 60 LNST, **61 LNST của cổ đông công ty mẹ**

*Lưu chuyển tiền tệ:*
- **20 OCF** (Lưu chuyển tiền thuần từ HĐKD)
- **21 CAPEX** (Tiền chi mua sắm, xây dựng TSCĐ)
- **36 Cổ tức, lợi nhuận đã trả cho chủ sở hữu**

**Kiểm tra cân đối bắt buộc:**
```
|270 − (300 + 400)| < min(1 tỷ VNĐ, 0,1% × 270)
|10 − 11 − 20| < min(1 tỷ VNĐ, 0,1% × 10)
```
Ghi PASS/FAIL và sai lệch tuyệt đối.

**Chỉ tiêu phái sinh cần tính:**
- Nợ vay chịu lãi = 320 + 338
- Net debt = Nợ vay chịu lãi − (110 + 120)
- D/E = Nợ vay chịu lãi / 400
- (136 + phải thu dài hạn khác) / 270
- Tồn kho / 270; (140 + 240) / 270
- Backlog conversion = 312 / 140
- FCF = OCF − CAPEX
- Core NI (hai chiều) và Adjusted Shareholder NI theo `guide.md`
- Các đầu vào Altman Z'' (X1–X4), Sloan Accrual, Piotroski (nếu đủ dữ liệu 2 kỳ)

---

### NHÓM C — P1: Đối chiếu số liệu Dược đang nhập tay

Đối chiếu 17 mã trong `market_data/pharma_ecosystem_comparison.csv` với BCTC kiểm toán 2025 (và soát xét 6T/2026 nếu có) trong `downloads_ssc/{TICKER}_*.pdf`.

**Các trường cần xác minh:**
`gross_margin, net_margin, roe, de_ratio, cash_balance, dividend_rate`.
**Không cần xác minh lại** `pe, pb, dividend_yield` vì phụ thuộc giá — nhưng phải dùng giá chốt 19/10/2026.

**Đầu ra:** bảng `pharma_reconciliation.csv` gồm:
`symbol, field, csv_value, pdf_value, diff, source_file, page, status (MATCH/DIFF/UNVERIFIED)`

---

### NHÓM D — P2 (nếu còn thời gian): Dữ liệu cho báo cáo per-ticker

Với mỗi mã thuộc Nhóm B, xuất thêm bộ số liệu 4–5 năm (2022–2026) để điền template báo cáo per-ticker trong `guide.md`.

---

## 3. ĐỊNH DẠNG ĐẦU RA BẮT BUỘC

Ghi vào thư mục `data_extracted/` (tạo mới nếu chưa có):

```
data_extracted/
  MBB_6T2026.json
  HPG_6T2026.json
  IDC_2025.json
  VHM_2025.json
  NVL_6T2026.json
  pharma_reconciliation.csv
  _manifest.csv
  OCR_NOTES.md
```

### 3.1. Schema JSON (doanh nghiệp phi tài chính)

```json
{
  "ticker": "HPG",
  "period": "6T/2026",
  "statement_type": "hop_nhat",
  "audit_status": "soat_xet",
  "currency": "VND",
  "unit": "ty_VND",
  "source": {
    "file": "downloads_ssc/HPG_28082026_20260828 - HPG - BCTC hop nhat soat xet 6 thang 2026 va giai trinh.pdf",
    "pages_used": [5, 6, 7, 12]
  },
  "cross_foot": {
    "balance_sheet": {"lhs": 0.0, "rhs": 0.0, "diff": 0.0, "status": "PASS"},
    "income_statement": {"lhs": 0.0, "rhs": 0.0, "diff": 0.0, "status": "PASS"}
  },
  "metrics": {
    "110": {"name": "Tiền và tương đương tiền", "value": 0.0, "page": 5, "confidence": 0.99},
    "270": {"name": "Tổng cộng tài sản", "value": 0.0, "page": 5, "confidence": 0.99},
    "320": {"name": "Vay ngắn hạn", "value": 0.0, "page": 6, "confidence": 0.98},
    "338": {"name": "Vay dài hạn", "value": 0.0, "page": 6, "confidence": 0.98},
    "20_ocf": {"name": "OCF", "value": 0.0, "page": 12, "confidence": 0.97},
    "21_capex": {"name": "CAPEX", "value": 0.0, "page": 12, "confidence": 0.97},
    "61": {"name": "LNST cổ đông mẹ", "value": 0.0, "page": 7, "confidence": 0.99}
  },
  "derived": {
    "interest_bearing_debt": 0.0,
    "net_debt": 0.0,
    "de_ratio": 0.0,
    "fcf": 0.0
  },
  "notes": []
}
```

### 3.2. Schema MBB

Dùng cùng cấu trúc, nhưng `metrics` là tên chỉ tiêu (không mã số) và thêm `derived` cho NIM/CASA/NPL/LLR/CIR/Credit cost/LDR/COF/CAR.

### 3.3. `_manifest.csv`

```
ticker,period,source_file,file_size_bytes,pages,ocr_used,cross_foot_status,confidence_avg,notes
```

### 3.4. `OCR_NOTES.md`

Liệt kê:
- File 0 byte / < 10 KB đã bỏ qua.
- File scan, số trang OCR, chất lượng.
- Chỉ tiêu không tìm thấy và lý do.
- Mọi điểm mâu thuẫn giữa bản hợp nhất và bản riêng lẻ.

---

## 4. TIÊU CHÍ NGHIỆM THU

1. `MBB_6T2026.json` có **đủ 15+ chỉ tiêu** ở Mục 2A; mỗi chỉ tiêu có `page` + `confidence`.
2. `HPG/IDC/VHM/NVL` có **đủ các mã số** ở Mục 2B; **cross-foot PASS** hoặc ghi FAIL kèm sai lệch.
3. `pharma_reconciliation.csv` có **17 mã × 6 trường = 102 dòng** (MATCH/DIFF/UNVERIFIED).
4. Không có trường nào bị điền bằng suy đoán; mọi `null` đều có lý do trong `notes`.
5. `_manifest.csv` khớp 1-1 với các file JSON đã tạo.

---

## 5. CÁCH TÍCH HỢP LẠI VÀO REPO (sau khi Gemini trả kết quả)

1. Lưu các file JSON/CSV vào `F:\Project\stockvn\data_extracted\`.
2. Chạy script hợp nhất để tạo `market_data/fundamentals_verified.csv`.
3. Cập nhật `add_compliance.py`:
   - Thay `"Chưa chạy"` bằng `"PASS"`/`"FAIL"` + sai lệch cross-foot.
   - Thay tên file PDF mẫu bằng **tên file chính xác** đã dùng.
   - Thay các ô `"n/a"` của MBB bằng giá trị thật.
4. Chạy:
   ```bat
   python add_compliance.py
   python generate_portal_system.py
   ```
5. Kiểm tra: chạy `generate_portal_system.py` lần 2, hash SHA-256 của `report/*.html` phải không đổi.

---

## 6. NHỮNG VIỆC KHÔNG ĐƯỢC LÀM

- Không sửa `report/*.html`, `templates/*`, `BAO_CAO_HE_SINH_THAI_BDS_VIETNAM.html`.
- Không ghi đè `market_data/*.csv` gốc.
- Không tự tạo số cho các mã không có PDF.
- Không dùng số liệu từ internet nếu không ghi nguồn và ngày.
- Không gộp "Nợ dài hạn 330" vào "Nợ vay chịu lãi" (chỉ dùng 320 + 338).

---

## 7. THỨ TỰ THỰC HIỆN

1. **MBB** (Nhóm A) — vì đây là ô `n/a` lớn nhất trong báo cáo.
2. **HPG → NVL → VHM → IDC** (Nhóm B) — cross-foot trước, bóc tách sau.
3. **17 mã Dược** (Nhóm C).
4. **Per-ticker** (Nhóm D) nếu còn thời gian.

Bắt đầu bằng việc xác nhận bạn đã nhận đủ các file PDF ở Mục 2, sau đó thực hiện Nhóm A trước và trả kết quả theo đúng schema ở Mục 3.
