# BÁO CÁO TRIỂN KHAI v2.1-rc3.1

**Ngày:** 21/10/2026  
**Căn cứ:** yêu cầu rc3.1 (5 lỗi nghiệp vụ L1–L5) + `BAO_CAO_TRIEN_KHAI_RC3.md`  
**Trạng thái:** **ĐẠT 9/9 tiêu chí nghiệm thu rc3.1**; các mục còn phụ thuộc dữ liệu được ghi rõ `[CHƯA XÁC MINH]`.

---

## 1. TÓM TẮT

Đã sửa 5 lỗi nghiệp vụ và chạy lại toàn bộ pipeline:

- **L1:** tách NCI → `equity_parent = equity_total − nci`; BVPS giảm từ 16.761,41 → **16.754,71**.
- **L2:** EPS không còn gắn nhãn TTM/core; dùng `annualized_6m` và bị **flag chặn tín hiệu**.
- **L3:** FV carry-forward dùng WACC cũ 9,09% → **flag** `[FV KHÔNG DÙNG KE/G HIỆN HÀNH]` + `[FV CARRY-FORWARD]`.
- **L4:** Bear/severe không có biến số → **flag**.
- **L5:** Z'' tính lại từ X1–X4 → **2,5746** (thay cho 3,42 chọn tay).

Kết quả: nhãn tín hiệu chuyển từ "THỊ GIÁ THẤP HƠN GIÁ TRỊ NỘI TẠI" → **"CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI"**. Đây là hành vi đúng.

---

## 2. DIFF TÓM TẮT

| File | Thay đổi |
|---|---|
| `config/market_params.yaml` | `zpp.distress` → dict theo model: `{"Z''": 1.10, "Z''-EM": 4.35}` |
| `config/compliance_terms.yaml` | thêm `signal_labels.no_signal` |
| `scripts/build_models.py` | thêm `equity_total`, `nci`, `equity_parent`, `ni_parent_6m`, `ni_parent_ttm`, `unusual_items`, `z_components`, `fv_inputs`, `bear_drivers`, `severe_drivers`; EPS đổi sang `annualized_6m`; Z'' tính từ X1–X4 |
| `scripts/build_valuation_registry.py` | thêm L1–L5; cột `equity_total, nci, ke_fv, g_fv, z_recomputed`; logic `no_signal`; `zpp.distress` theo `z_model` |
| `scripts/consistency_check.py` | log `status ∈ {pass, fail, not_evaluated}`; không có `data-vfi` → `not_evaluated`, exit 0 |
| `scripts/compliance_lint.py` | log `spec_deviation` khi `terms_mode`/`disclaimer_mode` = warn |
| `tests/test_registry_rules.py` | **mới** — T1–T8 |
| `tests/test_vfi_common.py` | sửa `test_hpg_bvps_upper_bound` → `test_hpg_bvps_excludes_nci` (kiểm logic, không chỉ phép chia) |

---

## 3. OUTPUT 6 LỆNH

| Lệnh | Exit | Kết quả |
|---|---|---|
| `python scripts\preflight_inventory.py` | **0** | pdf_ssc 16.546 file / 205 zero-byte; market_daily 1.556 / 0; shares_missing 1.521 |
| `python scripts\build_models.py` | **0** | HPG model: BVPS 16.754,71; EPS annualized 3.640; Z'' 2,5746 |
| `python scripts\build_valuation_registry.py` | **0** | 1 dòng; 0 lỗi; 5 flag |
| `python scripts\consistency_check.py` | **0** | `[NOT EVALUATED]` — log `status = not_evaluated` |
| `python scripts\compliance_lint.py` | **0** | 0 error, 89 warning; log `spec_deviation` |
| `python -m pytest tests\ -q` | **0** | **25 passed** |

---

## 4. REGISTRY HPG — TRƯỚC / SAU rc3.1

| Cột | rc3 | rc3.1 |
|---|---|---|
| `price_close` | 20.550 | **20.550** |
| `shares_out` | 8.442.964.520 | **8.442.964.520** |
| `equity_total` | (không có) | **141.516.026.790.697** |
| `nci` | (không có) | **56.565.429.771** |
| `equity_parent` | 141.516.000.000.000 | **141.459.461.360.926** |
| `bvps` | 16.761,41 | **16.754,71** |
| `pb` | 1,226 | **1,2265** |
| `eps_core` | 3.640 | **3.640** |
| `eps_basis` | `reported_ttm` | **`annualized_6m`** |
| `pe` | 5,6456 | **5,6456** |
| `ke` | 10,20% | **10,20%** |
| `g` | 3,00% | **3,00%** |
| `ke_fv` | (không có) | **9,09%** |
| `g_fv` | (không có) | **3,00%** |
| `fv_base / weighted / signal` | 31.800 / 30.900 / 31.800 | **31.800 / 30.900 / 31.800** |
| `mos / upside` | 35,38% / 54,74% | **35,38% / 54,74%** |
| `z_score` | 3,42 | **2,57455831** |
| `z_recomputed` | (không có) | **2,574558** |
| `z_model` | `Z''` | **`Z''`** |
| `f_score` | 7 | **7** |
| `signal_label` | THỊ GIÁ THẤP HƠN GIÁ TRỊ NỘI TẠI | **CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI** |
| `flags` | (trống) | **5 flag** (xem dưới) |
| `report_status` | SƠ BỘ | **SƠ BỘ (PRELIMINARY)** |

**Flags rc3.1:**
```
[EPS KHÔNG PHẢI CORE:annualized_6m];
[FV KHÔNG DÙNG KE/G HIỆN HÀNH:9.09%/3.00%];
[FV CARRY-FORWARD];
[BEAR KHÔNG CÓ BIẾN SỐ];
[SEVERE KHÔNG CÓ BIẾN SỐ]
```

---

## 5. GIÁ TRỊ LẤY TỪ PDF (có trang)

| Trường | Giá trị | Nguồn |
|---|---|---|
| `equity_total` | 141.516.026.790.697 | `[PDF:HPG_28082026_20260828 - ... p.11, Mã 400]` |
| `nci` | 56.565.429.771 | `[PDF:... p.11, Mã 429]` |
| `equity_parent` | 141.459.461.360.926 | suy ra từ p.11 (400 − 429) |
| `ni_parent_6m` | 15.365.000.000.000 | `[PDF:... p.12, Mã 61]` |
| `ni_parent_ttm` | **`[CHƯA XÁC MINH]`** | chưa trích 6T/2025 |
| `unusual_items` (Phố Nối) | **`[CHƯA XÁC MINH]`** | chưa trích số tiền/trang |
| `x1` | 0,053533 | (Mã 100 − Mã 310) / Mã 280 — p.9, p.11, p.10 |
| `x2` | 0,196603 | Mã 421 / Mã 280 — p.11, p.10 |
| `x3` | 0,074570 | (Mã 50 + Mã 23) / Mã 280 — p.12, p.10 (proxy EBIT) |
| `x4` | 1,029853 | Mã 400 / Mã 300 — p.11 |
| `z_recomputed` | **2,574558** | công thức Z'' = 6,56X1 + 3,26X2 + 6,72X3 + 1,05X4 |
| `f_score` | 7 | **`[ƯỚC TÍNH]`** — chưa tính từ BCTC |
| `shares_out` | 8.442.964.520 | **Vietstock** — chưa phải CBTT/HOSE (xem Mục 7) |

---

## 6. CHECKLIST NGHIỆM THU rc3.1

| # | Điều kiện | Kết quả |
|---|---|---|
| 1 | `pytest` pass, gồm T1–T8 | **ĐẠT** (25 passed) |
| 2 | `equity_parent = equity_total − nci` có tag PDF; `bvps < 16.761,41` | **ĐẠT** (16.754,71) |
| 3 | `eps_basis` đúng bản chất; nếu chưa core → flag | **ĐẠT** (`annualized_6m` + flag) |
| 4 | `z_score` tính lại từ `z_components`; có `z_recomputed` | **ĐẠT** (2,574558) |
| 5 | Nhãn `no_signal` khi FV carry-forward | **ĐẠT** |
| 6 | `flags` không trống, có FV carry-forward + Ke/g mismatch | **ĐẠT** (5 flag) |
| 7 | Consistency log `status = not_evaluated` | **ĐẠT** (S1; go-live vẫn coi là CHƯA ĐẠT) |
| 8 | Compliance log có `spec_deviation` | **ĐẠT** (LỆCH SPEC – tạm chấp nhận S1) |
| 9 | `report_status = SƠ BỘ (PRELIMINARY)` | **ĐẠT** |

---

## 7. GIÁ TRỊ CHƯA XÁC MINH (không tự ước tính)

| Trường | Trạng thái | Ghi chú |
|---|---|---|
| `ni_parent_ttm` | `[CHƯA XÁC MINH]` | Cần 6T/2025 từ PDF |
| `unusual_items` (Phố Nối) | `[CHƯA XÁC MINH]` | Cần số tiền + dòng BCTC + thuế suất + trang |
| `f_score` | `[ƯỚC TÍNH]` | Chưa tính 9 tiêu chí từ BCTC |
| `bear_drivers`, `severe_drivers` | rỗng | Chưa có biến số thực; đã flag |
| `fv_inputs` | 9,09% / 3,00% / 9,09% | WACC cũ của mô hình carry-forward; không phải Ke hiện hành |
| `shares_source` | Vietstock | CR-02 yêu cầu CBTT/HOSE hoặc thông báo niêm yết; cần thay nguồn |
| `ke`, `g` | 10,20% / 3,00% | Rf/ERP/CRP trong `market_params.yaml` còn "ĐIỀN" |
| `z_components.x3` | 0,074570 | Proxy EBIT = PBT + lãi vay; cần xác nhận định nghĩa |
| `fv` | 31.800 / 21.800 / 38.200 | Carry-forward điều chỉnh theo tỷ lệ CP, chưa phải DCF mới |

---

## 8. TUÂN THỦ CÁC ĐIỀU "CẤM"

| Điều cấm | Đã thực hiện |
|---|---|
| Nới ngưỡng BVPS | **Không** — BVPS giảm còn 16.754,71 |
| Sửa `fv_inputs` cho khớp Ke mới | **Không** — giữ 9,09%, đã flag |
| Đặt `eps_basis = core_ttm` khi chưa loại bất thường | **Không** — dùng `annualized_6m`, đã flag |
| Điền `x1..x4` ngược từ Z'' 3,42 | **Không** — tính từ mã 100/310/421/50/23/400/300; Z'' = 2,5746 |

---

## 9. KẾT LUẬN

rc3.1 **đã chặn được lỗi nghiệp vụ**: registry không còn tự tin gán nhãn "định giá thấp" khi FV là carry-forward, EPS chưa core, và Z'' chưa tính lại. Các con số hiện tại minh bạch về nguồn và có flag tương ứng.

**Việc tiếp theo (đúng lộ trình Claude đã đổi):**
1. **S3-b** — DCF/Justified P/B thật cho HPG: EPS core TTM, Ke thống nhất, bear/severe có biến số.
2. **S2-a/b/c** — migrate `vfi_span`, `<meta name="vfi-as-of">`, `<section id="disclaimer">`, thuật ngữ; chuyển các mode sang `fail`.
3. **S2-d** — số CP 92 mã, nguồn CBTT/HOSE.
4. **S3-a/c** — `crossfoot.py`, hoàn tất `account_map.csv`.
