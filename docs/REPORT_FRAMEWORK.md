# REPORT FRAMEWORK — KHUNG CHUẨN CHO 3 BÁO CÁO

## 1. Vì sao 3 báo cáo đang khác nhau?

Có **2 loại khác biệt**:

### A. Khác biệt có chủ đích — đặc thù ngành (giữ)

| Ngành | Module bắt buộc | Lý do |
|---|---|---|
| **Bất động sản** | RNAV từng dự án, tồn kho/WIP, backlog (312/140), đáo hạn trái phiếu, pháp lý dự án | Giá trị nằm ở tài sản/dự án, không ở doanh thu kỳ |
| **Dược phẩm** | Biên gộp/ròng, OTC/ETC, GMP, cổ tức, cổ đông ngoại chi phối | Giá trị nằm ở biên ổn định + dòng tiền cổ tức |
| **Ngân hàng** | CAMEL: NIM, CASA, NPL, LLR, CAR, LDR, COF | BCTC ngân hàng không có tồn kho/phải thu |
| **Thép** | Biên mid-cycle, spread HRC–quặng, công suất | Chu kỳ, không dùng P/E một năm |

### B. Khác biệt không chủ đích — template drift (sửa)

1. **BĐS** dùng template cũ giàu narrative (159 KB, 5 chart, A1/A2/A5/A5b).
2. **Dược/HPG** dùng renderer SSOT mới (12 chart, chưa có A1/A2 đầy đủ như BĐS).
3. **MBB** không có báo cáo riêng — chỉ nằm trong A5/A5b của báo cáo BĐS.
4. Thứ tự mục, tên mục, badge, vị trí Data Gaps, disclaimer chưa đồng nhất.
5. Mức độ dữ liệu khác nhau: BĐS 75 mã chỉ có giá; Dược 17 mã CSV nhập tay; HPG có BCTC đầy đủ; MBB OCR.

→ **Khác module ngành là đúng; khác khung trình bày là lỗi thiết kế.**

## 2. Khung chung bắt buộc (7 mục)

Mọi báo cáo, mọi ngành:

1. **Header**: mã/ngành, `as_of_date`, `report_status`, badge SSOT.
2. **A1. Data Provenance & Audit**: file PDF, kỳ, cross-foot, trạng thái.
3. **A2. Data Gaps & Limitations**: dữ liệu thiếu, flag.
4. **Valuation Summary**: giá, BVPS, EPS, FV, MoS, Upside, **Signal Gate**.
5. **Sector Module** (xem mục 3).
6. **Risk & Exit**: red flags, ngưỡng vô hiệu hóa, position sizing.
7. **Disclaimer**.

## 3. Sector Module

### BĐS
- RNAV từng dự án (diện tích, giá bán, pháp lý, chiết khấu).
- Tồn kho/WIP, backlog (312/140), đáo hạn trái phiếu.
- So sánh P/B, NAV discount.

### Dược
- Biên gộp/ròng, ROE, D/E.
- OTC/ETC, GMP, cổ đông ngoại.
- Cổ tức tiền mặt, payout, FCF coverage.

### Ngân hàng
- NIM, CASA, NPL (nhóm 3–5), Nhóm 2, LLR, CAR, LDR, COF.
- Stress-test provision/collateral.
- Không dùng Altman Z''.

### Thép
- Biên mid-cycle 5–7 năm, spread HRC–quặng, công suất.
- Không dùng P/E một năm.

## 4. Signal Gate (áp dụng chung)

Chỉ gán nhãn tín hiệu khi **tất cả** điều kiện sau đạt:

1. `report_status = ĐÃ KIỂM ĐỊNH`.
2. Không có blocking flag (`[FV CARRY-FORWARD]`, `[FV KHÔNG DÙNG KE/G…]`, `[EPS KHÔNG PHẢI CORE…]`, `[Z'' CHƯA TÍNH LẠI]`).
3. `MoS ≥ 25%`.
4. `ADTV₂₀ ≥ 10 tỷ VNĐ` (cấu hình theo NAV).
5. Phi tài chính: `Z'' ≥ 2,60`.
6. Ngân hàng: `NPL ≤ 3%`, `LLR ≥ 70%`, `CAR ≥ 8%`.

Nếu bất kỳ điều kiện nào fail → nhãn:
**"CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI"** (hoặc lý do gate cụ thể).

## 5. Trạng thái hiện tại

| Trang | Chart | A1/A2 | Signal Gate | Ghi chú |
|---|---|---|---|---|
| `bat-dong-san.html` | 5 | Có | Chưa hiển thị | Template cũ |
| `hpg-deepdive.html` | 12 | Một phần | Sẽ thêm | Renderer SSOT |
| `duoc-pham.html` | 12 | Một phần | Sẽ thêm | Renderer SSOT |
| `index.html` | 2 | — | — | Hub |

## 6. Lộ trình chuẩn hóa

1. **P0**: thêm `gate_status`/`gate_reason` vào registry + hiển thị ở 3 báo cáo.
2. **P0**: thêm A1/A2 đầy đủ cho HPG/Dược (hiện chỉ có data gaps text).
3. **P1**: chuẩn hóa header/badge/disclaimer giữa 3 trang.
4. **P1**: đưa MBB thành báo cáo riêng hoặc module chuẩn trong BĐS.
5. **P2**: đồng nhất bộ chart (cùng loại chart cho cùng loại chỉ tiêu).

## 7. Nguyên tắc

- **Không ép cùng số liệu**: BĐS dùng RNAV, Dược dùng DCF/DDM, Bank dùng P/B–RI.
- **Ép cùng khung**: header, provenance, data gaps, valuation summary, risk, disclaimer.
- **Không bịa số**: thiếu dữ liệu → `[CHƯA XÁC MINH]`.
- **Không dùng MUA/BÁN**: dùng nhãn tín hiệu định giá theo CR-18.
