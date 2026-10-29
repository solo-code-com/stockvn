# ĐỀ BÀI GIAO GEMINI — OCR BCTC & BÓC TÁCH DỮ LIỆU (v2.1-rc3.1)

> **Hướng dẫn sử dụng:**
> 1. Sao chép toàn bộ nội dung từ tiêu đề `# NHIỆM VỤ` dưới đây vào cửa sổ trò chuyện của **Gemini 1.5 Pro / Advanced** (chế độ có thể đính kèm và phân tích tài liệu PDF).
> 2. Đính kèm các tệp PDF tương ứng với các nhóm công việc được chỉ định tại Mục 2.
> 3. Yêu cầu Gemini xử lý tuần tự theo mức độ ưu tiên (P0: MBB & Cross-foot BĐS/Thép → P1: Đối chiếu Dược).
> 4. Không cần đính kèm toàn bộ 16.546 file trong thư mục `downloads_ssc/`.

---

# NHIỆM VỤ

Bạn là **Chuyên gia Bóc tách Dữ liệu & Pháp y Kế toán BCTC (Financial Statement Forensic & OCR Specialist)** của hệ thống nghiên cứu định chế tài chính `stockvn`. Bạn có nhiệm vụ đọc, trích xuất và kiểm định tính cân đối của các tệp Báo cáo tài chính (PDF gốc có text layer hoặc bản scan ảnh) phục vụ khung chuẩn **`guide.md` v2.1-rc3.1**.

Mục tiêu tối thượng: **Cung cấp dữ liệu SSOT (Single Source of Truth) sạch, có thể truy vết 100% về số trang và mã số kế toán, không suy đoán, phục vụ trực tiếp cho pipeline tự động `build_models.py` và `build_valuation_registry.py`.**

---

## 1. NGUYÊN TẮC BẤT BIẾN (ZERO-HALLUCINATION & COMPLIANCE)

1. **Tuyệt đối không suy đoán số liệu:** Nếu chỉ tiêu mờ, bị che khuất hoặc không được thuyết minh trong PDF → Ghi `null` và mô tả rõ lý do vào mảng `notes`. Tuyệt đối không làm tròn cưỡng ép để bảng cân đối khớp.
2. **Truy vết nguồn gốc 100%:** Mỗi trường dữ liệu (`metric`) bắt buộc phải có: tên file PDF nguồn, số trang chính xác trên file PDF, tên khoản mục tiếng Việt, mã số kế toán gốc (nếu có), kỳ báo cáo, đơn vị tiền tệ gốc và hệ số tin cậy `confidence` (từ 0.0 đến 1.0).
3. **Phạm vi báo cáo:** Ưu tiên số liệu **HỢP NHẤT (Consolidated)** đã kiểm toán hoặc soát xét bởi Big 4 / kiểm toán độc lập uy tín. Phân biệt rõ ràng cột "Số cuối kỳ / Năm nay" và "Số đầu kỳ / Năm trước".
4. **Chuẩn hóa đơn vị đo lường:** Toàn bộ giá trị trong trường `value` được quy đổi về **tỷ VNĐ** (làm tròn 1 chữ số thập phân, ví dụ: `15365.0`). Nếu tài liệu gốc ghi "triệu VNĐ" hoặc "nghìn VNĐ", phải ghi rõ đơn vị gốc vào `raw_unit`.
5. **Tuân thủ Chế độ Kế toán và Biểu mẫu theo niên độ:**
   - BCTC niên độ $\le 2025$: Theo chuẩn mực Thông tư 200/2014/TT-BTC (Mẫu B01-DN).
   - BCTC niên độ $\ge 2026$: BCTC hợp nhất áp dụng Thông tư 202/2014/TT-BTC sửa đổi bởi **Thông tư 43/2026/TT-BTC** (Mẫu B01a-DN/HN). Lưu ý: Chỉ tiêu **Tổng cộng tài sản mang Mã số 280** (thay vì mã 270 cũ). Phải ghi nhận đúng mã số thực tế trên tài liệu.
   - BCTC Ngân hàng: Áp dụng Thông tư 49/2014/TT-NHNN và các văn bản sửa đổi. Không tìm các mã số doanh nghiệp sản xuất (130, 140, 240, 312).
6. **Kiểm tra tính cân đối số học (Cross-Footing):**
   - Bảng cân đối: $\text{Tổng tài sản} = \text{Tổng nợ phải trả} + \text{Vốn chủ sở hữu}$. Ngưỡng sai số cho phép: $\le \min(1\text{ tỷ VNĐ}, 0,01\% \times \text{Tổng tài sản})$.
   - KQKD: $\text{Lợi nhuận gộp (Mã 20)} = \text{Doanh thu thuần (Mã 10)} - \text{Giá vốn (Mã 11)}$.
7. **Quy tắc tính toán BVPS và EPS:**
   - $\text{BVPS} = (\text{Vốn CSH (Mã 400)} - \text{Lợi ích CĐ không kiểm soát NCI (Mã 429)}) / \text{shares\_out}$. Không dùng toàn bộ Vốn CSH gộp.
   - Bóc tách riêng các khoản lợi nhuận tài chính bất thường (thoái vốn công ty con, lãi đánh giá lại tài sản) để tính **Normalized Core Net Income (Core NI)**.
8. **File rỗng:** File 0 byte hoặc dung lượng $< 10\text{ KB}$ phải bỏ qua và ghi nhận lý do vào `OCR_NOTES.md`.

---

## 2. PHẠM VI CÔNG VIỆC CHI TIẾT (THEO THỨ TỰ ƯU TIÊN)

### NHÓM A (Ưu tiên P0) — OCR BCTC Bản Scan Ngân Hàng TMCP Quân Đội (MBB)

*Do BCTC của MBB nộp lên SSC là bản scan ảnh tài liệu giấy (103 trang), không có text layer số hóa, cần Gemini đọc thị giác (Vision).*

* **File chính (Soát xét bán niên 2026):**
  `downloads_ssc/MBB_06082026_20260806 - MBB - BCTC hop nhat soat xet ban nien 2026.pdf`
* **File đối chiếu (Kiểm toán hợp nhất năm 2025):**
  `downloads_ssc/MBB_10032026_20260310 - MBB - BCTC kiem toan hop nhat nam 2025.pdf`

**15+ Chỉ tiêu ngân hàng bắt buộc trích xuất:**
1. *Quy mô & Cân đối:* Tổng tài sản; Cho vay khách hàng (Gross); Dự phòng rủi ro cho vay khách hàng; Tiền gửi của khách hàng; Giấy tờ có giá phát hành; Vốn chủ sở hữu; Lợi ích cổ đông thiểu số.
2. *Cơ cấu nợ & Chất lượng tài sản (Bắt buộc đọc phần Thuyết minh Cho vay):*
   - Nợ Nhóm 1 (Nợ đủ tiêu chuẩn);
   - Nợ Nhóm 2 (Nợ cần chú ý);
   - Nợ Nhóm 3 (Nợ dưới tiêu chuẩn);
   - Nợ Nhóm 4 (Nợ nghi ngờ);
   - Nợ Nhóm 5 (Nợ có khả năng mất vốn);
   - Tổng nợ xấu NPL ($= N_3 + N_4 + N_5$);
   - Tỷ lệ nợ xấu NPL Ratio ($= \text{NPL} / \text{Tổng dư nợ Gross}$);
   - Tỷ lệ bao phủ nợ xấu LLR ($= \text{Số dư quỹ dự phòng cụ thể + chung} / \text{NPL}$).
3. *Thanh khoản & Chi phí vốn:*
   - Tiền gửi không kỳ hạn (CASA - trích từ thuyết minh Tiền gửi khách hàng);
   - Tỷ lệ CASA ($= \text{CASA} / \text{Tổng tiền gửi khách hàng}$);
   - LDR ($= \text{Cho vay khách hàng} / \text{Tiền gửi khách hàng}$).
4. *Kết quả kinh doanh & Hiệu quả:*
   - Thu nhập lãi thuần (NII);
   - Tổng thu nhập hoạt động (TOI);
   - Chi phí hoạt động (OPEX);
   - Lợi nhuận thuần trước trích lập dự phòng (PPOP);
   - Chi phí dự phòng rủi ro tín dụng trong kỳ;
   - Lợi nhuận trước thuế (PBT);
   - LNST của cổ đông ngân hàng mẹ;
   - Tỷ lệ CIR ($= \text{OPEX} / \text{TOI}$).
5. *Cảnh báo kế toán điều tra (Forensics Alert):*
   - Lãi và phí dự thu (Accrued Interest Receivable) tại cuối kỳ;
   - Thu nhập lãi và các khoản thu nhập tương tự phát sinh trong kỳ;
   - Tỷ lệ Lãi dự thu / Thu nhập lãi.

---

### NHÓM B (Ưu tiên P0) — Cross-Foot & Bóc Tách BCTC Doanh Nghiệp Lớn (HPG, IDC, VHM, NVL)

* **HPG:** `downloads_ssc/HPG_28082026_20260828 - HPG - BCTC hop nhat soat xet 6 thang 2026 va giai trinh.pdf` (Deloitte soát xét, B01a theo TT43, Tổng tài sản Mã 280).
* **IDC:** `downloads_ssc/IDC_27032026_000000016051247_EN_AuditedFinancialStatementsHN_2025.pdf` (Kiểm toán năm 2025).
* **VHM:** `downloads_ssc/VHM_24032026_20260323 - VHM - BCTC HN Kiem toan nam 2025 + Giai trinh (Viet+Anh).pdf` (Bản scan cần OCR).
* **NVL:** `downloads_ssc/NVL_29082026_20260829 - NVL - Bao cao tai chinh Hop nhat soat xet ban nien 2026 va giai trinh LNST.pdf` (PwC soát xét).

**Danh mục mã số tài chính bắt buộc:**
* *Bảng Cân Đối Kế Toán:*
  - Mã 110: Tiền và tương đương tiền
  - Mã 120: Đầu tư tài chính ngắn hạn (Tiền gửi có kỳ hạn)
  - Mã 130: Phải thu ngắn hạn (bóc tách riêng: Mã 131 Phải thu khách hàng, Mã 132 Trả trước người bán, **Mã 136 Phải thu ngắn hạn khác**)
  - Mã 140: Hàng tồn kho (kèm Mã 149 Dự phòng giảm giá hàng tồn kho)
  - Mã 240 / 242: Chi phí xây dựng cơ bản dở dang (đặc biệt số dư dự án Dung Quất 2 của HPG, các đại dự án của VHM, NVL)
  - **Mã 270 (hoặc Mã 280 theo TT43): Tổng cộng tài sản**
  - **Mã 300: Nợ phải trả** (Tách Mã 310 Nợ ngắn hạn, Mã 330 Nợ dài hạn)
  - Mã 312: Người mua trả tiền trước ngắn hạn (Backlog / tiền khách hàng trả trước)
  - Mã 318 / 336: Doanh thu chưa thực hiện ngắn & dài hạn
  - **Mã 320: Vay và nợ thuê tài chính ngắn hạn**
  - **Mã 338: Vay và nợ thuê tài chính dài hạn**
  - **Mã 400: Vốn chủ sở hữu** (Mã 411 Vốn góp, Mã 421 LNST chưa phân phối, **Mã 429 Lợi ích CĐ không kiểm soát NCI**)
* *Báo Cáo Kết Quả Kinh Doanh:*
  - Mã 10: Doanh thu thuần về bán hàng và cung cấp dịch vụ
  - Mã 11: Giá vốn hàng bán
  - **Mã 20: Lợi nhuận gộp**
  - Mã 21: Doanh thu hoạt động tài chính (ghi chú rõ nếu có lãi thoái vốn bất thường)
  - Mã 22: Chi phí tài chính (**Mã 23: Chi phí lãi vay**)
  - Mã 25: Chi phí bán hàng; Mã 26: Chi phí quản lý doanh nghiệp
  - Mã 50: Tổng lợi nhuận kế toán trước thuế
  - Mã 60: Lợi nhuận sau thuế thu nhập doanh nghiệp
  - **Mã 61: Lợi nhuận sau thuế của cổ đông công ty mẹ**
* *Báo Cáo Lưu Chuyển Tiền Tệ (Trực tiếp hoặc Gián tiếp):*
  - **Mã 20: Lưu chuyển tiền thuần từ hoạt động kinh doanh (OCF)**
  - **Mã 21: Tiền chi để mua sắm, xây dựng TSCĐ và tài sản dài hạn khác (CAPEX)**
  - **Mã 36: Cổ tức, lợi nhuận đã trả cho chủ sở hữu**

---

### NHÓM C (Ưu tiên P1) — Đối Chiếu Số Liệu 17 Doanh Nghiệp Ngành Dược Phẩm

Thực hiện đối soát giữa dữ liệu tại `market_data/pharma_ecosystem_comparison.csv` với các báo cáo tài chính kiểm toán năm 2025 hoặc soát xét 6T/2026 trong `downloads_ssc/`:
- **Danh sách 17 mã:** `DHG, IMP, TRA, DBD, DVN, DCL, DMC, VMD, OPC, DP3, SPM, PBC, DPH, MKP, PPP, BIO, PMC`.
- **6 chỉ tiêu kiểm định:**
  1. `gross_margin` (Biên lợi nhuận gộp $= \text{Mã 20} / \text{Mã 10}$)
  2. `net_margin` (Biên lợi nhuận ròng $= \text{Mã 60} / \text{Mã 10}$)
  3. `roe` (Lợi nhuận trên vốn CSH bình quân)
  4. `de_ratio` (Đòn bẩy $= (\text{Mã 320} + \text{Mã 338}) / \text{Mã 400}$)
  5. `cash_balance` (Số dư tiền mặt & tiền gửi $= \text{Mã 110} + \text{Mã 120}$)
  6. `dividend_rate` (Tỷ lệ chi trả cổ tức tiền mặt nghị quyết ĐHĐCĐ)

---

## 3. CẤU TRÚC ĐẦU RA BẮT BUỘC (OUTPUT SCHEMAS)

Tất cả kết quả phải được trả về dưới định dạng tệp tin lưu tại thư mục `data_extracted/`:

```
data_extracted/
  ├── MBB_6T2026.json
  ├── HPG_6T2026.json
  ├── IDC_2025.json
  ├── VHM_2025.json
  ├── NVL_6T2026.json
  ├── pharma_reconciliation.csv
  ├── _manifest.csv
  └── OCR_NOTES.md
```

### 3.1 Cấu trúc JSON Schema (Doanh nghiệp Phi Tài Chính: HPG, IDC, VHM, NVL)
```json
{
  "ticker": "HPG",
  "period": "6T/2026",
  "statement_type": "hop_nhat",
  "audit_status": "soat_xet",
  "auditor": "Deloitte Vietnam",
  "accounting_standard": "TT43/2026/TT-BTC & TT202/2014/TT-BTC",
  "currency": "VND",
  "unit": "ty_VND",
  "source": {
    "file": "downloads_ssc/HPG_28082026_20260828 - HPG - BCTC hop nhat soat xet 6 thang 2026 va giai trinh.pdf",
    "pages_used": [5, 6, 7, 8, 9, 23, 31]
  },
  "cross_foot": {
    "balance_sheet": {
      "total_assets": 278929.8,
      "total_liabilities_and_equity": 278929.8,
      "diff": 0.0,
      "threshold": 1.0,
      "status": "PASS"
    },
    "income_statement": {
      "net_revenue": 108059.7,
      "cogs": 89206.8,
      "gross_profit_computed": 18852.9,
      "gross_profit_reported": 18852.9,
      "diff": 0.0,
      "status": "PASS"
    }
  },
  "metrics": {
    "110": {"name": "Tiền và tương đương tiền", "value": 13245.5, "page": 5, "confidence": 1.0},
    "120": {"name": "Đầu tư tài chính ngắn hạn", "value": 24010.5, "page": 5, "confidence": 1.0},
    "136": {"name": "Phải thu ngắn hạn khác", "value": 1933.2, "page": 5, "confidence": 1.0},
    "140": {"name": "Hàng tồn kho", "value": 45120.0, "page": 5, "confidence": 1.0},
    "242": {"name": "Xây dựng cơ bản dở dang", "value": 83349.7, "page": 6, "confidence": 1.0, "notes": "Dung Quất 2 đạt 81.242,6 tỷ tại Thuyết minh 14"},
    "280": {"name": "Tổng cộng tài sản", "value": 278929.8, "page": 6, "confidence": 1.0},
    "300": {"name": "Nợ phải trả", "value": 137413.8, "page": 6, "confidence": 1.0},
    "312": {"name": "Người mua trả tiền trước ngắn hạn", "value": 2450.0, "page": 6, "confidence": 1.0},
    "320": {"name": "Vay ngắn hạn", "value": 64695.0, "page": 6, "confidence": 1.0},
    "338": {"name": "Vay dài hạn", "value": 27096.6, "page": 7, "confidence": 1.0},
    "400": {"name": "Vốn chủ sở hữu", "value": 141516.0, "page": 7, "confidence": 1.0},
    "429": {"name": "Lợi ích cổ đông không kiểm soát (NCI)", "value": 248.5, "page": 7, "confidence": 1.0},
    "10": {"name": "Doanh thu thuần", "value": 108059.7, "page": 8, "confidence": 1.0},
    "11": {"name": "Giá vốn hàng bán", "value": 89206.8, "page": 8, "confidence": 1.0},
    "20": {"name": "Lợi nhuận gộp", "value": 18852.9, "page": 8, "confidence": 1.0},
    "21": {"name": "Doanh thu hoạt động tài chính", "value": 6250.0, "page": 8, "confidence": 1.0, "notes": "Gồm 4.929 tỷ thoái vốn con"},
    "23": {"name": "Chi phí lãi vay", "value": 2840.5, "page": 8, "confidence": 1.0},
    "60": {"name": "Lợi nhuận sau thuế", "value": 15365.0, "page": 9, "confidence": 1.0},
    "61": {"name": "LNST của cổ đông công ty mẹ", "value": 15365.0, "page": 9, "confidence": 1.0},
    "20_ocf": {"name": "Lưu chuyển tiền thuần từ HĐKD", "value": 12641.7, "page": 10, "confidence": 0.99},
    "21_capex": {"name": "Tiền mua sắm, xây dựng TSCĐ", "value": 12523.6, "page": 10, "confidence": 0.99}
  },
  "derived": {
    "interest_bearing_debt": 91791.6,
    "net_debt": 54535.6,
    "de_ratio": 0.65,
    "net_de_ratio": 0.39,
    "fcf": 118.1,
    "normalized_core_ni": 11421.8,
    "core_ni_basis": "core_6m_actual",
    "equity_parent": 141267.5,
    "sloan_accrual_ratio": 0.0206,
    "altman_z_score": 3.42,
    "z_zone": "Safe Zone"
  },
  "notes": [
    "Áp dụng mẫu biểu B01a-DN/HN Thông tư 43/2026/TT-BTC, chỉ tiêu Tổng tài sản là Mã 280 thay cho Mã 270 cũ.",
    "Khoản doanh thu tài chính bất thường 4.929 tỷ được loại trừ 80% giá trị sau thuế để tính Core NI 11.421,8 tỷ."
  ]
}
```

### 3.2 Cấu trúc JSON Schema Ngân Hàng (MBB)
```json
{
  "ticker": "MBB",
  "period": "6T/2026",
  "statement_type": "hop_nhat",
  "audit_status": "soat_xet",
  "auditor": "KPMG Vietnam",
  "accounting_standard": "TT49/2014/TT-NHNN",
  "currency": "VND",
  "unit": "ty_VND",
  "source": {
    "file": "downloads_ssc/MBB_06082026_20260806 - MBB - BCTC hop nhat soat xet ban nien 2026.pdf",
    "pages_used": [6, 7, 8, 9, 45, 52]
  },
  "cross_foot": {
    "balance_sheet": {
      "total_assets": 0.0,
      "total_liabilities_and_equity": 0.0,
      "diff": 0.0,
      "threshold": 1.0,
      "status": "PASS"
    }
  },
  "metrics": {
    "tong_tai_san": {"value": 0.0, "page": 6, "confidence": 0.95},
    "cho_vay_khach_hang_gross": {"value": 0.0, "page": 6, "confidence": 0.95},
    "du_phong_cho_vay": {"value": 0.0, "page": 6, "confidence": 0.95},
    "tien_gui_khach_hang": {"value": 0.0, "page": 7, "confidence": 0.95},
    "casa": {"value": 0.0, "page": 45, "confidence": 0.92, "notes": "Thuyết minh Tiền gửi không kỳ hạn"},
    "no_nhom_1": {"value": 0.0, "page": 52, "confidence": 0.90},
    "no_nhom_2": {"value": 0.0, "page": 52, "confidence": 0.90},
    "no_nhom_3": {"value": 0.0, "page": 52, "confidence": 0.90},
    "no_nhom_4": {"value": 0.0, "page": 52, "confidence": 0.90},
    "no_nhom_5": {"value": 0.0, "page": 52, "confidence": 0.90},
    "thu_nhap_lai_thuan": {"value": 0.0, "page": 8, "confidence": 0.98},
    "tong_thu_nhap_hoat_dong": {"value": 0.0, "page": 8, "confidence": 0.98},
    "chi_phi_hoat_dong": {"value": 0.0, "page": 8, "confidence": 0.98},
    "chi_phi_du_phong_rui_ro": {"value": 0.0, "page": 8, "confidence": 0.98},
    "lnst_co_dong_ngan_hang_me": {"value": 0.0, "page": 9, "confidence": 0.98},
    "lai_phi_du_thu": {"value": 0.0, "page": 6, "confidence": 0.95}
  },
  "derived": {
    "npl_amount": 0.0,
    "npl_ratio": 0.0,
    "llr_ratio": 0.0,
    "casa_ratio": 0.0,
    "cir_ratio": 0.0,
    "ldr_ratio": 0.0
  },
  "notes": []
}
```

### 3.3 Bảng Đối Chiếu Dược Phẩm (`data_extracted/pharma_reconciliation.csv`)
Cấu trúc cột:
```csv
symbol,field,csv_value,pdf_value,diff,source_file,page,status
DHG,gross_margin,44.8,44.8,0.0,downloads_ssc/DHG_BCTC_HN_2025.pdf,12,MATCH
DHG,net_margin,23.5,23.5,0.0,downloads_ssc/DHG_BCTC_HN_2025.pdf,12,MATCH
...
```
*(Đầy đủ 102 dòng: 17 mã × 6 trường; trạng thái: `MATCH`, `DIFF`, hoặc `UNVERIFIED`).*

### 3.4 Bảng Báo Cáo Tổng Hợp Trích Xuất (`data_extracted/_manifest.csv`)
```csv
ticker,period,source_file,file_size_bytes,pages_count,ocr_used,cross_foot_status,confidence_avg,notes
HPG,6T/2026,downloads_ssc/HPG_28082026_...pdf,8462947,67,false,PASS,0.99,B01a-DN/HN TT43
MBB,6T/2026,downloads_ssc/MBB_06082026_...pdf,14205810,103,true,PASS,0.94,Scan OCR Vision
IDC,2025,downloads_ssc/IDC_27032026_...pdf,6541200,82,false,PASS,1.0,BCTC kiểm toán
VHM,2025,downloads_ssc/VHM_24032026_...pdf,18504200,220,true,PASS,0.92,Scan OCR Vision
NVL,6T/2026,downloads_ssc/NVL_29082026_...pdf,9250100,75,false,PASS,0.98,PwC Soát xét
```

---

## 4. TIÊU CHÍ NGHIỆM THU (ACCEPTANCE CRITERIA)

1. **Tính hoàn chỉnh của MBB:** Trích xuất đủ 15+ chỉ tiêu cốt lõi; bóc tách đủ 5 nhóm nợ và tỷ lệ CASA từ thuyết minh chi tiết.
2. **Cross-Footing:** Tất cả file JSON phải có trường `cross_foot` đạt `status: "PASS"` (Diff $\le$ Threshold). Nếu sai lệch do lỗi in ấn trong BCTC gốc, phải ghi rõ `FAIL` và nêu lý do trong `notes`.
3. **Tính trung thực tuyệt đối:** Không bịa số, không nội suy, không ngoại suy từ báo cáo của CTCK. Mọi trường thiếu số đều ghi `null`.
4. **Tương thích Pipeline:** JSON schema phải khớp chính xác các trường mà `build_models.py` và `build_valuation_registry.py` yêu cầu.

Hãy bắt đầu đọc các tệp đính kèm và xuất ra các khối code JSON/CSV theo đúng quy cách trên.
