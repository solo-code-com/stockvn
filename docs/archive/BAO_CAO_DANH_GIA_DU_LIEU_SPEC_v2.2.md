# BÁO CÁO ĐÁNH GIÁ DỮ LIỆU THEO `SPEC-DATA-FALLBACK-v2.2`

**Ngày lập:** 22/10/2026  
**Dữ liệu chốt phiên:** 19/10/2026  
**Phạm vi:** 5 mã trọng điểm (HPG, IDC, VHM, NVL, MBB) + 17 mã Dược + 75 mã BĐS  
**Câu hỏi:** Có đủ dữ liệu để triển khai đầy đủ đặc tả `SPEC-DATA-FALLBACK-v2.2` không?

---

## 1. KẾT LUẬN

**Không đủ dữ liệu để triển khai đầy đủ "Target Schema" (Mục 1 của spec).**  
**Đủ dữ liệu để triển khai phần lớn "Fallback Matrix" (Mục 2) và một phần "Signal Gate" (Mục 3).**

Nói cách khác:

- Có thể làm **bản graceful degradation** ngay.
- Chưa thể làm **bản đầy đủ lý tưởng** cho 4 phân hệ.
- Trạng thái hiện tại của hệ thống vẫn là **SƠ BỘ (PRELIMINARY)** và **toàn bộ 5 mã đang `CHƯA CÓ TÍN HIỆU`**.

---

## 2. MỨC ĐỘ ĐÁP ỨNG THEO PHÂN HỆ

### 2.1. Ngân hàng — MBB

| Trường mục tiêu | Trạng thái | Bằng chứng |
|---|---|---|
| CAR & RWA | **THIẾU** | Không có trong JSON/PDF đã OCR; gate đã gắn `BANK_CAR_MISSING` |
| NIM & COF | **THIẾU** | Có NII/TOI nhưng không có tài sản sinh lãi/chi phí lãi chi tiết |
| NPL nhóm 3–5 | **CÓ** | 17.797,2 tỷ; 1,45% |
| Nợ nhóm 2 | **CÓ** | 0,98% |
| LLR | **CÓ** | 93,63% |
| Migration Rate (N2 → NPL) | **THIẾU** | Cần 8 quý; hiện chỉ 1 kỳ |
| Cơ cấu cho vay theo ngành | **THIẾU** | Không bóc tách BĐS/xây dựng/mua nhà |
| Pillar 3 / Basel II | **THIẾU** | Không có trong `downloads_ssc/` |

**Đáp ứng ~30% target.** Đủ cho fallback "CAR missing → khoá tín hiệu"; chưa đủ cho Residual Income/CAMEL đầy đủ.

### 2.2. Dược phẩm — 17 mã

| Trường mục tiêu | Trạng thái | Bằng chứng |
|---|---|---|
| Số CP lưu hành | **THIẾU** | 1.517/1.522 mã chưa có; 17 mã Dược dùng BVPS implied |
| BCTC kiểm toán đầy đủ | **MỘT PHẦN** | 16/17 PDF là scan; chỉ PMC có text layer; chưa cross-foot |
| EU-GMP / Japan-GMP / WHO-GMP | **MỘT PHẦN** | Có cột `factory_standard` trong CSV, nhưng nhập tay |
| Tỷ trọng ETC Nhóm 1–2 vs OTC | **MỘT PHẦN** | Có mô tả kênh dạng text, không có % doanh thu |
| P/E, P/B, ROE, D/E, cash, dividend | **CÓ** | `pharma_ecosystem_comparison.csv` |

**Đáp ứng ~35–40%.** Đủ cho fallback CSV + `[THIẾU SỐ CP]`; chưa đủ để bỏ `[CSV NHẬP TAY]`.

### 2.3. Bất động sản — 75 mã

| Trường mục tiêu | Trạng thái | Bằng chứng |
|---|---|---|
| Người mua trả trước 312 / tồn kho 140 | **CÓ** cho HPG/IDC/VHM/NVL | A4b đã hiển thị |
| Doanh thu chưa thực hiện | **CÓ** cho 4 mã | VHM 93.769,7 tỷ; IDC 5.836,5 tỷ |
| Lịch đáo hạn trái phiếu theo tenor | **THIẾU** | Không có dữ liệu từng lô |
| Nợ tiềm tàng ngoài bảng (BCC/bảo lãnh) | **THIẾU** | Chưa bóc tách thuyết minh |
| Dữ liệu 70 mã còn lại | **CHỈ GIÁ** | Không có BCTC/HTK/312 |

**Đáp ứng ~30%.** Đủ cho fallback "dùng 320/321 làm ngưỡng thanh khoản"; chưa đủ cho stress lịch đáo hạn.

### 2.4. Thép — HPG

| Trường mục tiêu | Trạng thái | Bằng chứng |
|---|---|---|
| Core earnings (loại Phố Nối/FX) | **THIẾU số tiền** | Chỉ có placeholder `[CHƯA XÁC MINH]` |
| WIP Dung Quất 2 | **CÓ** | 81.242,6 tỷ |
| Timeline chạy thử/khấu hao | **THIẾU** | Chỉ có kịch bản giả định 20 năm |
| HRC / Iron Ore / Coking Coal | **THIẾU** | Không có file commodity |
| BCTC 2021–2023 | **THIẾU** | `downloads_ssc` chủ yếu 2024–2026 |
| BCTC 6T/2026 + FY2024 | **CÓ** | HPG JSON + PDF |

**Đáp ứng ~35%.** Đủ cho fallback annualized + flag; chưa đủ cho DuPont 5 năm/mid-cycle.

---

## 3. FALLBACK MATRIX — MỨC ĐỘ ĐÃ HIỆN THỰC

| Rule | Trạng thái |
|---|---|
| CAR missing → `[CHƯA XÁC MINH]` + khoá gate | **ĐÃ CÓ** (`BANK_CAR_MISSING`) |
| NIM/COF missing → n/a | **ĐÃ CÓ** (n/a, chưa nội suy) |
| Dược thiếu CP → BVPS implied + `[THIẾU SỐ CP]` + no_signal | **ĐÃ CÓ** |
| Dược PDF lỗi → CSV + `[CSV NHẬP TAY]` | **ĐÃ CÓ** |
| BĐS thiếu lịch trái phiếu → dùng nợ ngắn hạn 320/321 | **CHƯA** (chưa có stress mode riêng) |
| BĐS thiếu 312 chi tiết → 312/140 toàn công ty | **ĐÃ CÓ** (A4b) |
| HPG thiếu lãi Phố Nối → annualized + `[EPS KHÔNG PHẢI CORE]` | **ĐÃ CÓ** |
| Mất feed room ngoại/tự doanh → tắt timing gate | **CHƯA** (chưa có mode riêng) |

**Fallback hiện thực ~75%.** Thiếu chủ yếu 2 rule BĐS và timing.

---

## 4. SIGNAL GATE — MỨC ĐỘ ĐÃ HIỆN THỰC

| Vòng | Yêu cầu | Trạng thái |
|---|---|---|
| 1 | Cross-foot PASS | **CÓ** (5/5 log PASS; MBB Δ=0,1) |
| 1 | Bóc tách NCI | **CÓ** (HPG/IDC/VHM/NVL/MBB) |
| 1 | Không blocking flag | **CÓ** |
| 2 | Z'' ≥ 2,6 | **CÓ** |
| 2 | Z'' vùng xám + OCF dương 2 năm | **CHƯA** (chưa có OCF 2 năm) |
| 2 | Red Flags ≤ 1/6 | **CHƯA** (chưa có bộ đếm 6 cờ) |
| 3 | MoS ≥ 25% | **CÓ** |
| 3 | ADTV20 ≥ 10 tỷ | **CÓ** |
| 3 | Giá ≥ MA50 | **CHƯA** (MA50 có trong bảng, chưa đưa vào gate) |

**Gate hiện thực ~70%.** Thiếu OCF 2 năm, red-flag count, MA50 condition.

### Kết quả gate hiện tại (5 mã)

| Mã | Gate | Lý do |
|---|---|---|
| HPG | FAIL | REPORT_NOT_VERIFIED; BLOCKING_FLAG; Z_LOW |
| IDC | FAIL | REPORT_NOT_VERIFIED; BLOCKING_FLAG |
| MBB | FAIL | REPORT_NOT_VERIFIED; BLOCKING_FLAG; MOS_LOW; BANK_CAR_MISSING |
| NVL | FAIL | REPORT_NOT_VERIFIED; BLOCKING_FLAG; MOS_LOW |
| VHM | FAIL | REPORT_NOT_VERIFIED; BLOCKING_FLAG; MOS_LOW |

Dược: **0/17 PASS** — `REPORT_NOT_VERIFIED`, `ADTV_LOW`, `Z_MISSING`, một số `MOS_LOW`.

---

## 5. ACCOUNT MAPPING SCHEMA

- `config/account_map.csv` có 37 concept, nhưng **chưa có JSON schema** và **chưa có match_rules theo ticker**.
- A7 đã ghi nhận:
  - HPG dùng `320` (vay ngắn hạn), `338` (vay dài hạn).
  - NVL dùng `321` (vay ngắn hạn), `339` (vay dài hạn), `316` (chi phí phải trả).
- **Có thể tạo ngay** `config/account_mapping_v2.json` từ dữ liệu A7 cho 5 mã; chưa thể map toàn thị trường.

---

## 6. CÓ THỂ LÀM NGAY VỚI DỮ LIỆU HIỆN CÓ

1. **Gate MA50**: dùng MA50 đã tính trong A4.
2. **Red-flag count**: đếm 6 cờ từ dữ liệu JSON (audit, CFO, inventory+receivables, Altman, leverage, related-party) — một phần dữ liệu có.
3. **Account mapping JSON** cho HPG/NVL/IDC/VHM/MBB.
4. **NIM proxy**: NII / (cho vay + đầu tư + tiền gửi TCTD) — cần bóc tách thêm 2 dòng; có thể nội suy với flag.
5. **BĐS stress mode**: dùng 320/321 làm ngưỡng rủi ro thanh khoản.
6. **Timing gate**: đã có MA50/MA200/U-D; thêm điều kiện `price ≥ MA50`.

---

## 7. DỮ LIỆU CẦN BỔ SUNG

| Ưu tiên | Dữ liệu | Mở khoá |
|---|---|---|
| P0 | MBB Pillar 3 / CAR / RWA / NIM / COF / cơ cấu cho vay | CAMEL + Residual Income + mở gate MBB |
| P0 | Số CP 17 mã Dược + BCTC digital | Bỏ BVPS implied, mở gate Dược |
| P0 | Lịch đáo hạn trái phiếu theo tenor | Stress thanh khoản BĐS |
| P1 | BCTC 2021–2023 HPG/IDC/VHM/NVL | DuPont 5 năm, mid-cycle |
| P1 | Giá HRC/quặng/than cốc | Spread + mid-cycle Thép |
| P1 | Room ngoại/tự doanh feed | Timing gate đầy đủ |
| P2 | Migration Rate 8 quý, BCC/bảo lãnh ngoài bảng, insider/buyback | Forensics nâng cao |

---

## 8. TÌNH TRẠNG HỆ THỐNG HIỆN TẠI

| Hạng mục | Trạng thái |
|---|---|
| Registry | 5 dòng: HPG, IDC, VHM, NVL, MBB |
| Nhãn tín hiệu | **5/5 `CHƯA CÓ TÍN HIỆU`**; Dược **0/17 PASS** |
| BCTC bóc tách | 5 JSON: HPG, IDC, VHM, NVL, MBB |
| Cross-foot | 5/5 PASS (MBB Δ=0,1) |
| Stress-test MBB | ROE 10,04% → **7,69%**; CAR `[CHƯA XÁC MINH]` |
| Biểu đồ | **37** (Hub 2 · BĐS 5 · HPG 12 · Dược 13 · MBB 5) |
| Mobile 390px | **Không tràn ngang** trên 5 trang |
| Console errors | **0** (Chrome headless) |
| Consistency | **pass**, 0 lỗi |
| Compliance | **0 lỗi** |
| Pytest | **24 passed, 1 skipped** |

---

## 9. KẾT LUẬN NGẮN

- **Đủ** để làm **fallback matrix + gate cơ bản** ngay (đã làm ~70–75%).
- **Không đủ** để làm **target schema đầy đủ** cho Ngân hàng, Dược, BĐS, Thép.
- Ưu tiên tiếp theo: 6 mục ở Mục 6 (không cần dữ liệu mới), sau đó bổ sung P0 ở Mục 7.

---

## PHỤ LỤC — LỆNH KIỂM TRA

```bat
python scripts/preflight_inventory.py
python scripts/build_models.py
python scripts/build_valuation_registry.py
python scripts/build_pharma_registry.py
python scripts/bank_stress.py
python add_compliance.py
python generate_portal_system.py
python scripts/consistency_check.py
python scripts/compliance_lint.py
python -m pytest tests -q
```
