# BÁO CÁO PHÂN TÍCH BỔ SUNG — `SPEC-GUIDE v2.2`

**Ngày lập:** 22/10/2026  
**Dữ liệu chốt phiên:** 19/10/2026  
**Phạm vi:** 5 mã có đủ model + BCTC bóc tách (HPG, IDC, MBB, NVL, VHM)  
**Đầu ra kỹ thuật:** `config/account_mapping_v2.json`, `config/signal_gates_v2.json`, `scripts/core_evaluator.py`, `output/signal_gate_results.csv`, `output/signal_gate_details.json`  
**Lưu ý:** `output/valuation_registry.csv` vẫn là SSOT. File gate mới là **chẩn đoán độc lập**, không thay thế registry và không cấp tín hiệu mua.

---

## 1. KẾT LUẬN ĐIỀU HÀNH

1. **Cả 5/5 mã vẫn `FAIL`** dưới bộ lọc 3 tầng của v2.2. Không mã nào đủ điều kiện "KÍCH HOẠT TÍN HIỆU MUA".
2. **IDC là mã duy nhất vượt Tầng 2 và Tầng 3** (Z'' 2,9069; MoS 30,10%; ADTV20 45,45 tỷ; giá 33.900 ≥ MA50 33.044). Nút chặn duy nhất là **Tầng 1** (4 blocking flag: carry-forward, EPS non-core, Ke/g lệch, báo cáo sơ bộ).
3. **MA50 bổ sung một nút chặn mới** cho 4/5 mã (HPG, MBB, NVL, VHM) mà registry hiện chưa phản ánh. Đây là khoảng trống thực thi rõ ràng giữa v2.2 và `build_valuation_registry.py`.
4. **Z'' tính lại khớp SSOT tuyệt đối** (sai lệch ≤ 0,000011) khi dùng đúng định nghĩa **EBIT = PBT + chi phí lãi vay**, không dùng mã 30. Đồng thời lộ ra xung đột ngưỡng: v2.2 coi 1,10–2,60 là vùng xám, còn guide yêu cầu Z'' ngưỡng 1,10 và Z''-EM ngưỡng 4,35, "không trộn".
5. **Tuyên bố "NVL vi phạm 6/6 cờ đỏ" không tái lập được từ dữ liệu đã bóc tách.** Chỉ **2/6 có bằng chứng** (RF1 going-concern trong báo cáo phân tích cũ; RF3 định lượng 72,16%); evaluator tự động chỉ kích hoạt **1 cờ** (RF3) vì RF1 chưa được cấu trúc hóa. RF4 chỉ đạt **7,71%** tổng tài sản, dưới ngưỡng 10% của chính spec. Kết luận loại NVL vẫn đúng (≥2 cờ), nhưng con số 6/6 phải bỏ.
6. **Cảnh báo dữ liệu lớn nhất:** 3–5/6 tiêu chí cờ đỏ của mọi mã phi tài chính đang **chưa xác minh** vì schema bóc tách chưa lưu `audit_opinion`, `CFO_PRIOR_YEAR`, `DEBT_SWAP_DILUTION`, `RELATED_PARTY_COMPLEXITY`. Gate PASS Tầng 2 hiện chỉ có nghĩa "không phát hiện vi phạm", **không** có nghĩa "đã kiểm định đủ 6 tiêu chí".

---

## 2. ARTIFACT ĐÃ TRIỂN KHAI

| File | Vai trò |
|---|---|
| `config/account_mapping_v2.json` | Từ điển canonical key + override NVL/HPG/VHM/IDC/DIG |
| `config/signal_gates_v2.json` | 3 tầng gate, 6 cờ đỏ, fallback matrix |
| `scripts/core_evaluator.py` | Evaluator + loader `data_extracted` + MA50/ADTV20 + xuất CSV/JSON |
| `output/signal_gate_results.csv` | Kết quả gate theo mã (chẩn đoán) |
| `output/signal_gate_details.json` | Bằng chứng từng cờ đỏ, z_components, degraded flags |
| `tests/test_core_evaluator.py` | 13 test: override mã, EBIT, Z'', grey-zone OCF, blocking flag, bank CAR, NCI |

Kiểm định: `pytest tests/ -q` → **37 passed, 1 skipped**; `consistency_check.py` → **PASS**; `compliance_lint.py` → **PASS**.

---

## 3. KẾT QUẢ 3 TẦNG

| Mã | Tầng 1 | Tầng 2 | Tầng 3 | Gate | MoS | Z'' | ADTV20 | Giá vs MA50 |
|---|---|---|---|---|---|---|---|---|
| **HPG** | FAIL | PASS (vùng xám, OCF +) | FAIL | **FAIL** | 35,38% | 2,5746 | 357,9 tỷ | 20.550 < 21.173 |
| **IDC** | FAIL | PASS | PASS | **FAIL** | 30,10% | 2,9069 | 45,45 tỷ | 33.900 ≥ 33.044 |
| **MBB** | FAIL | PASS (n/a bank) | FAIL | **FAIL** | 22,75% | n/a | 224,7 tỷ | 19.700 < 19.976,5 |
| **NVL** | FAIL | PASS (1 cờ) | FAIL | **FAIL** | −73,39% | 3,5391 | 291,5 tỷ | 10.750 < 12.142,6 |
| **VHM** | FAIL | PASS | FAIL | **FAIL** | 22,69% | 2,6689 | 529,3 tỷ | 60.300 < 69.676 |

**Lý do chặn theo tầng**

| Mã | Tầng 1 | Tầng 2 | Tầng 3 |
|---|---|---|---|
| HPG | `CARRY_FORWARD`, `EPS_NON_CORE_ANNUALIZED`, `FV_KE_G_MISMATCH`, `REPORT_NOT_VERIFIED` | — | `PRICE_BELOW_MA50` |
| IDC | 4 flag như HPG | — | — |
| MBB | 4 flag như HPG + `BANK_CAR_MISSING` | — (không dùng Altman) | `MOS_LOW`, `PRICE_BELOW_MA50` |
| NVL | 4 flag như HPG | — (RF=1, ngưỡng cho phép ≤1) | `MOS_LOW`, `PRICE_BELOW_MA50` |
| VHM | 4 flag như HPG | — | `MOS_LOW`, `PRICE_BELOW_MA50` |

**Đọc kết quả:** Tầng 1 là nút chặn phổ quát. Nếu chỉ gỡ blocking flag dữ liệu, **IDC sẽ PASS cả 3 tầng** theo logic v2.2 hiện hành; HPG vẫn hỏng vì MA50; MBB/NVL/VHM vẫn hỏng vì MoS và MA50. Tuy nhiên, nếu áp nguyên tắc fail-safe cho các cờ đỏ `UNVERIFIED`, IDC vẫn phải bị chặn ở Tầng 2 — đây là lựa chọn quản trị cần chốt (xem Mục 8).

---

## 4. BỘ 6 CỜ ĐỎ — BẰNG CHỨNG THỰC TẾ

| Mã | RF1 kiểm toán | RF2 CFO 2 năm | RF3 (HTK+PT)/TS | RF4 lãi dồn tích/TS | RF5 pha loãng | RF6 bên liên quan | Kết luận |
|---|---|---|---|---|---|---|---|
| HPG | Chưa xác minh | Chưa xác minh (CFO 6T +12.641,7) | 26,40% — không | Chưa xác minh (thiếu 315) | Chưa xác minh | Chưa xác minh | 0 vi phạm; 5 chưa xác minh |
| IDC | Chưa xác minh | Chưa xác minh (CFO 2025 +3.913,9) | 10,58% — không | Chưa xác minh | Chưa xác minh | Chưa xác minh | 0 vi phạm; 5 chưa xác minh |
| MBB | n/a | n/a | n/a | n/a | n/a | n/a | Ngân hàng: không áp dụng bộ cờ phi tài chính |
| NVL | **Có dấu hiệu** (going concern, Moore AISC — nằm trong `PHAN_TICH_NOVALAND...md`, chưa vào JSON) | Chưa xác minh (6T −3.611,7; thiếu năm trước) | **72,16% — VI PHẠM** | 7,71% — không vi phạm | Chưa xác minh | Chưa xác minh (136/TS = 6,75%) | **1 cờ tự động (RF3) + RF1 định tính = 2/6** → vẫn thuộc diện loại |
| VHM | Chưa xác minh | Chưa xác minh (CFO 2025 +41.189,1) | 44,60% — không | 7,72% — không | Chưa xác minh | Chưa xác minh | 0 vi phạm; 4 chưa xác minh |

**Điểm phải sửa trong báo cáo cũ/spec:**

- Spec ghi NVL có **19.952 tỷ** lãi vay dồn tích — số bóc tách là **19.951,5 tỷ** (mã 316, tr.15): đúng.
- Nhưng **19.951,5 / 258.658 = 7,71% < 10%**, nên **RF4 KHÔNG kích hoạt**. Việc spec xếp NVL "6/6" là sai theo chính ngưỡng của spec.
- Nếu dùng tổng phải thu (130 + 215 = 45.021,8) thì tỷ lệ kẹt là **78,4%**; spec RF3 chỉ định nghĩa "phải thu ngắn hạn" nên tỷ lệ đúng là **72,16%**. Cả hai đều vượt 70%, kết luận không đổi.
- RF1 của NVL có bằng chứng trong báo cáo phân tích cũ nhưng **chưa được cấu trúc hóa** vào `data_extracted`; do đó evaluator để `UNVERIFIED`. Cần bổ sung trường `audit_opinion` + số trang trước khi coi là "đã kiểm định".

---

## 5. Z'' VÀ XUNG ĐỘT NGƯỠNG

| Mã | Registry `z_score` | Recompute từ `data_extracted` | Delta | Phân vùng theo v2.2 (1,10 / 2,60) |
|---|---:|---:|---:|---|
| HPG | 2,574558 | 2,574558 | 0,000000 | Xám (OCF + → PASS) |
| IDC | 2,906890 | 2,906879 | 0,000011 | An toàn |
| NVL | 3,539132 | 3,539137 | −0,000005 | An toàn (nhưng BĐS: chỉ tham khảo) |
| VHM | 2,668897 | 2,668895 | 0,000002 | An toàn (nhưng BĐS: chỉ tham khảo) |
| MBB | 0,0 (n/a) | None | — | Không áp dụng ngân hàng |

**Phát hiện kỹ thuật quan trọng:** registry đạt đúng Z'' chỉ khi dùng **EBIT = PBT (50) + chi phí lãi vay (23)**, không dùng mã 30. Ví dụ HPG: 17.946,9 + 2.853,0 = 20.799,9 → X3 = 7,457%. Nếu lấy mã 30 = 17.859, Z'' chỉ còn **2,5037** và lệch SSOT. Evaluator đã cố định quy tắc này và có test hồi quy.

**Xung đột cần chốt trước go-live:**

- `guide.md` v2.1-rc3.1: Z'' ngưỡng **1,10**; Z''-EM ngưỡng **4,35**; "không trộn".
- `signal_gates_v2.json`: safe_zone **2,60**, grey_zone_min **1,10** cho công thức Z''-EM.
- Hệ quả: HPG 2,5746 bị registry gắn `Z_LOW` nhưng v2.2 cho qua vùng xám nhờ OCF dương. Nếu áp đúng Z''-EM 4,35 thì **cả 4 mã phi tài chính đều FAIL Tầng 2**. Đây là quyết định quản trị, không phải lỗi code.

Ngoài ra, với BĐS, Z'' 3,54 của NVL và 2,67 của VHM **không phản ánh rủi ro tồn kho kẹt** (NVL: HTK = 60,97% tổng tài sản). Guide đã ghi "BĐS dân cư: Z'' chỉ tham khảo"; evaluator giữ nguyên tinh thần này bằng cảnh báo, nhưng gate vẫn cho qua Tầng 2 — cần bổ sung tiêu chí thanh khoản BĐS vào Tầng 2 nếu muốn chặn sớm.

---

## 6. FALLBACK & STRESS

### 6.1. Ngân hàng MBB — thiếu CAR/RWA

- `BANK_CAR_MISSING` kích hoạt đúng; không nội suy CAR.
- NPL nhóm 3–5: 4.622,1 + 4.428,1 + 8.747,0 = **17.797,2 tỷ**, tương đương **1,45%** dư nợ gộp 1.227.554,5 tỷ.
- LLR/NPL = **93,63%**; CASA/tiền gửi = **33,62%**.
- Stress +30% chi phí dự phòng: 7.701,9 → 10.012,5 tỷ (**+2.310,6 tỷ**); PBT 20.188,3 → **17.877,7 tỷ (−11,45%)**; NPAT (giả định thuế 20%, khớp thuế suất thực tế ~20,0%) 16.148,2 → **14.302,2 tỷ (−11,43%)**; ROE quy năm 20,60% → **18,25%**. Đây là stress một kịch bản, **không** phải CAR.

### 6.2. Bất động sản — thiếu lịch trái phiếu

| Mã | Quick liquidity (tiền + ĐT ngắn hạn / vay ngắn hạn) | Nếu tính cả vay dài hạn | Đánh giá |
|---|---:|---:|---|
| NVL | **0,79x** | 0,33x | Trên ngưỡng 0,20x → không tự động vào Distress Watchlist |
| VHM | **1,20x** | 0,36x | Trên ngưỡng |
| IDC | **2,82x** | 1,25x | Trên ngưỡng |

**Kết luận:** ngưỡng **0,20x của spec quá lỏng** với BĐS Việt Nam. NVL vẫn vượt ngưỡng dù HTK chiếm 61% tài sản và CFO 6T âm 3.611,7 tỷ. Cần bổ sung tối thiểu: (i) nợ vay ròng/HTK, (ii) Cash ICR, (iii) nghĩa vụ đáo hạn 12 tháng gồm trái phiếu và "phải trả ngắn hạn khác" (NVL mã 320 = 15.302,7 tỷ). Chỉ dùng 320/321 sẽ bỏ sót rủi ro tái cấp vốn.

### 6.3. Thép HPG — thiếu core earnings

- EPS 3.640 VNĐ là `annualized_6m`, bị chặn bởi `EPS_NON_CORE_ANNUALIZED`.
- XDCB dở dang 242 = **81.242,6 tỷ**, chiếm **29,13%** tổng tài sản; chưa có lịch chạy thử/khấu hao Dung Quất 2.
- Không có dữ liệu HRC/iron ore/coking coal để dựng mid-cycle; chưa thể bỏ nhãn SƠ BỘ.

### 6.4. Dược phẩm

Không chạy lại trong báo cáo này. Trạng thái cũ giữ nguyên: 17 mã khóa bởi `[CSV NHẬP TAY]`, `[THIẾU SỐ CP]`, `CIRCULAR_VALUATION_FLAG`; BVPS implied từ P/B chỉ để tham chiếu.

---

## 7. ĐỐI CHIẾU TUYÊN BỐ SPEC VỚI DỮ LIỆU ĐÃ BÓC TÁCH

| Tuyên bố trong spec | Bằng chứng trong repo | Kết luận |
|---|---|---|
| NVL: mã 320 là "Phải trả ngắn hạn khác", 321 là vay ngắn hạn | `NVL_6T2026.json`: 320 = 15.302,7; 321 = 30.482,4 (tr.15) | **ĐÚNG** |
| NVL: 339 là vay dài hạn | 339 = 42.428,6 (tr.15) | **ĐÚNG** |
| NVL: 316 = 19.952 tỷ lãi dồn tích | 316 = 19.951,5 (tr.15) | **ĐÚNG** (làm tròn) |
| VHM: 312 đạt 66,7% tồn kho | 312 = 87.602,7; 140 = 131.414,6 → **66,66%** (tr.14/16) | **ĐÚNG** |
| VHM: 93.770 tỷ doanh thu chưa thực hiện | 312 + 332 + 318 + 336 = **93.769,8 tỷ** (tr.16); riêng 318 + 336 = **681,1 tỷ** | **NHÃN SAI** — 93.770 là backlog gộp (người mua trả trước + doanh thu chưa thực hiện), không phải chỉ doanh thu chưa thực hiện |
| HPG: 242 = 81.242,6 tỷ Dung Quất 2 | 242 = 81.242,6 (tr.10) | **ĐÚNG** |
| NVL vi phạm 6/6 cờ đỏ | RF3 = 72,16% (vi phạm); RF4 = 7,71% (không); RF1 có dấu hiệu ngoài JSON; RF2/5/6 chưa đủ dữ liệu | **SAI** — tối đa 2/6 có bằng chứng, 1 cờ tự động; kết luận loại vẫn đúng |
| MBB đủ NPL/LLR nhưng thiếu CAR | NPL 1,45%, LLR 93,63%; không có CAR/RWA | **ĐÚNG** |

---

## 8. KHOẢNG TRỐNG TRIỂN KHAI & KHUYẾN NGHỊ

### P0 — Chặn go-live

1. **Chốt một chuẩn Z''**: hoặc Z'' ngưỡng 1,10 (guide), hoặc Z''-EM ngưỡng 4,35. Không được để registry dùng 2,60 trong khi guide ghi 1,10/4,35. Nếu chọn Z''-EM 4,35, phải tính lại toàn bộ nhãn.
2. **Đưa MA50 vào registry gate**. Hiện registry thiếu `PRICE_BELOW_MA50` cho HPG/MBB/NVL/VHM; nếu chỉ đọc registry sẽ bỏ sót nút chặn kỹ thuật.
3. **Bổ sung schema bóc tách**: `audit_opinion`, `cfo_prior_year`, `debt_swap_dilution`, `related_party_complexity`, `locked_inventories`. Thiếu các trường này thì 3–5/6 cờ đỏ luôn `UNVERIFIED`, Tầng 2 không thể coi là "đã kiểm định". Đồng thời phải chốt chính sách: `UNVERIFIED` có chặn Tầng 2 hay không; evaluator hiện **không chặn** (theo đúng code mẫu của spec), chỉ ghi degraded flag.
4. **Sửa tuyên bố NVL 6/6** trong mọi tài liệu/báo cáo; thay bằng "2/6 có bằng chứng (RF1, RF3), trong đó 1 cờ tự động — vẫn thuộc diện loại".
5. **Sửa cách gọi "doanh thu chưa thực hiện" của VHM**: 93.769,7 tỷ = 312 + 332 + 318 + 336 (backlog gộp), không phải 318 + 336 (681,1 tỷ). Sửa nhãn khái niệm, không phủ nhận số backlog.

### P1 — Trước khi mở tín hiệu

6. **Bổ sung lịch đáo hạn trái phiếu** theo quý/lô; thay quick ratio 0,20x bằng bộ chỉ tiêu BĐS (nợ vay ròng/HTK, Cash ICR, nghĩa vụ 12 tháng).
7. **Chuẩn hóa EBIT**: mọi nơi dùng `PBT + interest`, không dùng mã 30; thêm test hồi quy (đã có).
8. **Lưu vết nguồn cho RF1–RF6**: mỗi cờ phải có `source_file`, `page`, `as_of`. Cờ định tính không được suy đoán.
9. **Phân biệt `fv_base` và `fv_signal`**: spec code dùng `fv_base`; registry dùng `fv_signal`. Với 5 mã hiện tại hai giá trị trùng, nhưng phải chốt để tránh lệch khi có `fv_weighted`.

### P2 — Quản trị danh mục

10. Spec Mục 6 (ADTV cap, sector cap 30%, stop-loss −7%…−10%, valuation exit ±1,5σ) **chưa có module thực thi** trong repo. Cần `portfolio_validator` trước khi dùng cho tài khoản thật.

---

## 9. TRẠNG THÁI CUỐI

- Registry SSOT: **5 dòng**, tất cả `report_status = SƠ BỘ (PRELIMINARY)`, nhãn `CHƯA CÓ TÍN HIỆU`.
- Gate v2.2 độc lập: **5/5 FAIL**, nhất quán với nhãn registry.
- Không có thay đổi nào đối với `output/valuation_registry.csv` hay `report/*.html`.
- Điều kiện duy nhất để một mã chuyển sang trạng thái xem xét mua: đóng đủ P0, sau đó IDC là ứng viên gần nhất (Tầng 2 + Tầng 3 đã PASS); HPG cần giá vượt MA50 và core earnings; MBB cần CAR/RWA và MoS ≥25%; NVL/VHM cần MoS ≥25% và vượt MA50, đồng thời xử lý rủi ro BĐS.
