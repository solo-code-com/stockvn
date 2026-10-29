# AI_PLAYBOOK.md — Sổ tay Hướng dẫn AI Phân tích Cổ phiếu & Ngành

> **Mục tiêu:** Giúp AI Agent (hoặc chuyên viên phân tích) lập tức nắm bắt cách vận hành, thứ tự chạy công cụ và cấu trúc báo cáo khi nhận được yêu cầu phân tích cổ phiếu hoặc ngành trong dự án **StockVN**.

---

## 1. SƠ ĐỒ DÒNG CHẢY DỮ LIỆU (DATA FLOW)

```
[downloads_ssc/*.pdf] (BCTC gốc)
         │
         ▼ (OCR / Bóc tách kiểm toán)
[data_extracted/{TICKER}_{period}.json] (Chỉ tiêu BCTC + trang PDF)
         │
         ▼ (python scripts/build_models.py)
[output/models/{TICKER}_{date}.json] (Giả định ke, g, fv_inputs, z_components)
         │
         ▼ (python scripts/build_valuation_registry.py)
[output/valuation_registry.csv] <=== CHÂN LÝ DUY NHẤT (SSOT)
         │
         ├──────────────────────────────────────┐
         ▼                                      ▼
[scripts/query_stock.py]              [scripts/consistency_check.py]
         │ (AI đọc trực tiếp)                   │
         ▼                                      ▼
[Báo cáo Phân tích AI]                [report/*.html (Portal Web)]
```

---

## 2. BẢN ĐỒ CÔNG CỤ NHANH DÀNH CHO AI

Khi nhận được yêu cầu từ người dùng, AI hãy thực hiện lệnh tương ứng:

| Yêu cầu của Người dùng | Lệnh AI cần chạy trong terminal |
|---|---|
| Phân tích mã cổ phiếu X (VD: HPG, MBB, VHM) | `python scripts/query_stock.py --ticker X` |
| Phân tích so sánh ngành Y (VD: BANK, STEEL, REAL_ESTATE) | `python scripts/query_stock.py --sector Y --format table` |
| Xem danh sách tất cả các ngành và mã đã cấu hình | `python scripts/query_stock.py --list-sectors` |
| Kiểm tra xem hệ thống đã có những mã nào, thiếu mã nào | `python scripts/query_stock.py --audit-status` |
| Vừa thêm BCTC mới, cần build lại toàn bộ định giá | `python scripts/build_models.py`<br>`python scripts/build_valuation_registry.py` |
| Kiểm tra chất lượng code & quy tắc kiểm toán | `python -m pytest tests/ -q` |

---

## 3. HƯỚNG DẪN CHI TIẾT THEO TỪNG KỊCH BẢN

### Kịch bản 1: Người dùng yêu cầu "Phân tích mã [TICKER]"
*Ví dụ: "Hãy phân tích cổ phiếu HPG" hoặc "Đánh giá định giá MBB hiện tại".*

1. **Bước 1 — Chạy lệnh tra cứu:**
   ```bash
   python scripts/query_stock.py --ticker TICKER
   ```
2. **Bước 2 — Đọc kết quả JSON trả về:**
   * **`ssot_valuation`**: Lấy `price_close`, `bvps`, `eps_core`, `pb`, `pe`, `fv_base`, `mos`, `upside`, `z_score`, `signal_label`, `flags`, `report_status`.
   * **`model_assumptions`**: Lấy các kịch bản định giá (`bear`, `base`, `bull`, `severe`), chi phí vốn `ke`, tốc độ tăng trưởng dài hạn `g`, các khoản mục bất thường `unusual_items` và các lỗ hổng dữ liệu `data_gaps`.
   * **`extracted_bctc_summary`**: Kiểm tra nguồn PDF và kỳ BCTC bóc tách.
3. **Bước 3 — Biên soạn báo cáo theo 5 tầng chuẩn `guide.md`:**
   * **Tầng 1 (Forensics BCTC)**: Nêu rõ kỳ BCTC, vốn chủ sở hữu mẹ (đã trừ NCI), BVPS, cấu trúc tài sản & nợ.
   * **Tầng 2 (Lợi nhuận cốt lõi)**: Trình bày EPS cốt lõi, nêu rõ `eps_basis`. Nếu là `annualized_6m` thì phải cảnh báo chưa phải TTM chuẩn.
   * **Tầng 3 (Định giá & Biên an toàn)**: Trình bày giá trị nội tại cơ sở (`fv_base`), upside/downside, biên an toàn (`mos`).
   * **Tầng 4 (Sức khỏe tài chính & Rủi ro)**: Nêu Z''-Score (đối với SX) hoặc nợ xấu/CAR (đối với Ngân hàng). Nêu ngưỡng giá vô hiệu hóa luận điểm đầu tư (`invalidation_threshold`).
   * **Tầng 5 (Khuyến nghị & Tín hiệu)**:
     * Nếu có `flags` chặn (như carry-forward, thiếu biến số bear/severe) $\rightarrow$ ghi đúng nhãn: **"CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI"**.
     * Nêu rõ trạng thái báo cáo (`SƠ BỘ` hay `CHÍNH THỨC`).

---

### Kịch bản 2: Người dùng yêu cầu "Phân tích ngành [NGÀNH]"
*Ví dụ: "Phân tích ngành Ngân hàng", "So sánh các cổ phiếu Thép", "Ngành Bất động sản hiện tại thế nào?"*

1. **Bước 1 — Chạy lệnh tra cứu ngành:**
   ```bash
   python scripts/query_stock.py --sector <MÃ_NGÀNH> --format table
   ```
   *(Các mã ngành: `STEEL`, `BANK`, `REAL_ESTATE`, `INDUSTRIAL_PARK`, `PHARMA`, `BUILDING_MATERIALS`)*
2. **Bước 2 — Nhận diện Archetype & Rủi ro trọng yếu của ngành:**
   * Đọc cấu hình ngành từ `config/sectors.yaml`.
   * **Ngân hàng (BANK)**: Trọng tâm là chất lượng tài sản (NPL, LLR), biên lãi ròng (NIM), tỷ lệ vốn rẻ (CASA), an toàn vốn (CAR). Phương pháp định giá: **Justified P/B (Residual Income)**. Cấm dùng Z''.
   * **Thép (STEEL)**: Trọng tâm là chu kỳ biên gộp, giá HRC thế giới, tiến độ dự án lớn (như Dung Quất 2). Phương pháp: **DCF (FCFF)** và **Altman Z''**.
   * **BĐS Dân cư (REAL_ESTATE)**: Trọng tâm là áp lực nợ vay/trái phiếu, hàng tồn kho dở dang (Mã 154), tiến độ pháp lý. Phương pháp: **RNAV từng dự án**.
   * **BĐS KCN (INDUSTRIAL_PARK)**: Trọng tâm là quỹ đất thương phẩm cho thuê còn lại, doanh thu chưa thực hiện (Mã 3387), đơn giá thuê. Phương pháp: **SOTP / FCFF**.
   * **Dược (PHARMA)**: Trọng tâm là chuẩn GMP (EU/WHO), cổ tức tiền mặt, dòng tiền đều. Phương pháp: **Justified P/B**.
3. **Bước 3 — Lập bảng so sánh & Kết luận phân hóa:**
   * So sánh P/E, P/B, ROE, Vốn hóa giữa các mã trong ngành.
   * Phân loại: Mã đầu ngành an toàn, mã định giá rẻ có biên an toàn cao, mã rủi ro tài chính cần tránh.

---

### Kịch bản 3: Người dùng yêu cầu phân tích mã MỚI (chưa có trong Registry)
*Ví dụ: "Hãy phân tích cổ phiếu VCB" (hiện tại VCB chưa có trong `valuation_registry.csv`).*

1. **Bước 1 — Kiểm tra bằng `query_stock.py`**:
   * AI sẽ thấy `has_registry_row: false` và `has_bctc_extracted: false`.
2. **Bước 2 — Trả lời trung thực & Tuân thủ quy tắc:**
   * Báo cáo cho người dùng: *"Mã VCB hiện chưa có file BCTC kiểm toán trích xuất trong `data_extracted/VCB_*.json` và chưa có model định giá chính thức trong SSOT Registry."*
   * Tuyệt đối **không tự bịa số** BVPS, EPS, hay giá trị nội tại.
   * Đưa ra dữ liệu thị trường có sẵn (giá đóng cửa gần nhất từ `market_data/daily/VCB.csv` nếu có) và nêu rõ khung định giá chuẩn cho VCB (thuộc nhóm BANK: áp dụng Justified P/B, đánh giá NIM, CASA, NPL).
   * Hướng dẫn người dùng hoặc đề xuất trích xuất BCTC theo mẫu `PROMPT_GEMINI_OCR_RC3_1.md` để nạp vào hệ thống.

---

## 4. TEMPLATE BÁO CÁO PHÂN TÍCH CHUẨN MỰC

```markdown
# BÁO CÁO PHÂN TÍCH: [TÊN CÔNG TY] ([TICKER])
**Ngày định giá:** [as_of_date] | **Trạng thái:** [report_status]
**Thị giá:** [price_close] VND | **Khuyến nghị / Tín hiệu:** [signal_label]

---

### 1. HỒ SƠ TÀI CHÍNH & KIỂM TOÁN (FORENSICS)
- **Kỳ BCTC:** [fs_period] (Nguồn: [sources])
- **Vốn chủ sở hữu công ty mẹ:** [equity_parent] VND (Tổng VCSH: [equity_total] - NCI: [nci])
- **Số cổ phiếu lưu hành:** [shares_out] (Nguồn: [shares_source])
- **BVPS chuẩn:** [bvps] VND | **P/B:** [pb]x

### 2. HIỆU QUẢ HOẠT ĐỘNG & EPS CỐT LÕI
- **EPS cốt lõi:** [eps_core] VND (Cơ sở: [eps_basis])
- **P/E:** [pe]x
- **Bóc tách bất thường (Unusual items):** [Liệt kê các khoản loại trừ hoặc ghi [CHƯA XÁC MINH]]

### 3. ĐỊNH GIÁ & BIÊN AN TOÀN (VALUATION)
- **Phương pháp định giá:** [method] (Chi phí vốn Ke: [ke] | Tăng trưởng dài hạn g: [g])
- **Kịch bản định giá (VND/CP):**
  * Kịch bản nguy cấp (Severe): [fv_severe]
  * Kịch bản thận trọng (Bear): [fv_bear]
  * Kịch bản cơ sở (Base): [fv_base]
  * Kịch bản lạc quan (Bull): [fv_bull]
- **Biên an toàn (Margin of Safety - MOS):** [mos]% so với Base
- **Tiềm năng tăng giá (Upside):** [upside]%

### 4. SỨC KHỎE TÀI CHÍNH & BỘ ĐỆM AN TOÀN
- **Chỉ số an toàn (Z'' / CAMEL):** [z_score] ([z_model]) -> [Đánh giá vùng an toàn / xám / nguy hiểm]
- **Chất lượng kiểm toán & Piotroski F-Score:** [f_score]/9
- **Ngưỡng vô hiệu hóa luận điểm (Invalidation Threshold):** [invalidation_threshold] VND (Nếu thủng ngưỡng này, luận điểm đầu tư bị phá vỡ)

### 5. KẾT LUẬN & DANH MỤC CẢNH BÁO (FLAGS)
- **Các cờ cảnh báo (Flags):** [flags]
- **Lỗ hổng dữ liệu cần bổ sung (Data gaps):** [data_gaps]
- **Kết luận:** [Nêu rõ lý do tại sao đạt hay không đạt tín hiệu đầu tư dựa trên Signal Gate]
```
