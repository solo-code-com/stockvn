# BÁO CÁO TRIỂN KHAI v2.1-rc3

**Ngày:** 21/10/2026  
**Phạm vi:** Hiện thực hóa CR-2026-10-001 rc2 → rc3 trên repo `F:\Project\stockvn`  
**Trạng thái:** Pipeline chạy end-to-end cho HPG; 6/6 điều kiện go-live kỹ thuật đạt, nhưng 3 điều kiện đạt ở chế độ `warn` và với dữ liệu ước tính → **chưa đủ để gọi là ĐÃ KIỂM ĐỊNH**.

---

## 1. TÓM TẮT ĐIỀU HÀNH

Đã tạo mới toàn bộ hạ tầng rc3 và chạy thực tế:

- 6 file config (`config/`), 6 script (`scripts/`), 1 bộ test (`tests/`).
- Pipeline: `preflight → build_models → build_registry → consistency → compliance` chạy **exit 0**.
- `pytest`: **17/17 pass**.
- HPG có **một** bộ số duy nhất trong registry; FV đã được điều chỉnh lại theo số CP mới.
- Consistency check đã được kiểm chứng **cả positive và negative** (sửa 31.800 → 35.000 thì FAIL đúng như thiết kế).

**Chưa làm được (và đã ghi rõ):**
- 4/4 trang HTML chưa có `data-vfi` → consistency chỉ chạy ở `warn`, chưa xác minh HTML↔registry.
- 1.521/1.522 mã chưa có số CP; chỉ HPG được định giá.
- FV HPG là **carry-forward điều chỉnh theo tỷ lệ CP**, chưa phải DCF mới.
- Chưa có `crossfoot` log; Rf/ERP/CRP còn "ĐIỀN" → `report_status = SƠ BỘ (PRELIMINARY)`.
- `account_map.csv` phần lớn TT99/TT43 còn "CẦN ÁNH XẠ".

---

## 2. CẤU TRÚC ĐÃ TẠO

```
config/
  paths.yaml                 # đường dẫn, price_multiplier=1000, price_adjusted=true
  market_params.yaml         # Rf/ERP/CRP (còn ĐIỀN), g, ngưỡng tín hiệu
  legal_refs.csv             # TT200, TT99/2025, TT202, TT43/2026, TT49
  account_map.csv            # 37 concept; TT99/TT43 phần lớn "CẦN ÁNH XẠ"
  compliance_terms.yaml      # thuật ngữ cấm + disclaimer
  catalyst_tracker.csv       # HPG Dung Quất 2 (theo hạng mục)
scripts/
  vfi_common.py              # parse_num, fmt_vn, vfi_span, load_close
  preflight_inventory.py     # kiểm kê kho + shares_master
  build_models.py            # HPG model JSON (CR-05.1)
  build_valuation_registry.py# SSOT registry
  consistency_check.py       # registry + HTML
  compliance_lint.py         # thuật ngữ + disclaimer
tests/
  test_vfi_common.py         # 17 test
output/
  models/HPG_2026-10-19.json
  valuation_registry.csv
logs/
  inventory_*.json, registry_*.json, consistency_*.json, compliance_*.json
```

Ngoài ra đã bổ sung 3 cột vào `market_data/symbols_master.csv`:
`shares_outstanding, shares_as_of, shares_source` (chỉ HPG được điền).

---

## 3. KẾT QUẢ CHẠY PIPELINE

| Bước | Lệnh | Exit | Log |
|---|---|---|---|
| Preflight | `python scripts/preflight_inventory.py` | **0** | `logs/inventory_20261021T110004-e168a9.json` |
| Build model | `python scripts/build_models.py` | **0** | `output/models/HPG_2026-10-19.json` |
| Build registry | `python scripts/build_valuation_registry.py` | **0** | `logs/registry_20261021T110043-3bf1c6.json` |
| Consistency | `python scripts/consistency_check.py` | **0** | `logs/consistency_20261021T110222-87daef.json` |
| Compliance | `python scripts/compliance_lint.py` | **0** | `logs/compliance_20261021T110053-df890d.json` |
| Unit tests | `python -m pytest tests/ -q` | **0** | 17 passed |

### Preflight

```
pdf_ssc        files=  16546  zero_byte=205
market_daily   files=   1556  zero_byte=0
shares_missing          1521 mã
shares_no_source        1521 mã
shares_as_of_invalid    1521 mã
shares_stale_90d        0 mã
[OK] preflight
```

→ 205 file 0 byte khớp thực tế; **1.521 mã còn thiếu dữ liệu số CP** (chỉ HPG có).

### Consistency

- `errors = 0`, `warnings = 4` (mỗi trang report thiếu `data-vfi`).
- Đã kiểm chứng enforcement bằng file test tạm:
  - `<span data-vfi="HPG|fv_base">31.800</span>` → **PASS**.
  - Đổi thành `35.000` → **FAIL** với thông báo:
    `report/_vfi_test.html: HPG|fv_base HTML='35.000' vs REG=31800.0`.
  - File test đã xóa; trạng thái cuối: **PASS**.

### Compliance

- `errors = 0`, `warnings = 89`.
- Cảnh báo chính: thuật ngữ "BUY/SELL/HOLD/ACCUMULATE", "Giá mục tiêu", "Position Sizing", "Stop-loss", "PASS 100%", "Zero-Hallucination"; disclaimer dạng cũ `.disclaimer-box`; `hpg-deepdive.html` **không có disclaimer**.

---

## 4. KẾT QUẢ HPG

### 4.1 Registry (SSOT)

| Trường | Giá trị |
|---|---|
| `price_close` | **20.550** (19/10/2026) |
| `shares_out` | **8.442.964.520** |
| `shares_source` | Vietstock HPG (URL trong master) |
| `bvps` | **16.761,41** |
| `pb` | **1,226** |
| `eps_core` | **3.640** (`reported_ttm`, annualized 6T) |
| `pe` | **5,6456** |
| `ke` | **10,20%** (áp sàn CR-07) |
| `g` | **3,00%** |
| `fv_bear / base / bull / severe` | **21.800 / 31.800 / 38.200 / 18.500** |
| `fv_weighted` | **30.900** |
| `fv_signal` | **31.800** (base) |
| `mos` | **35,38%** |
| `upside` | **54,74%** |
| `z_score` / `z_model` | **3,42** / `Z''` |
| `f_score` | **7** ([ƯỚC TÍNH]) |
| `signal_label` | TÍN HIỆU ĐỊNH GIÁ: THỊ GIÁ THẤP HƠN GIÁ TRỊ NỘI TẠI (MoS > 20%) |
| `report_status` | **SƠ BỘ (PRELIMINARY)** |
| `flags` | (trống) |

### 4.2 Trước → sau

| Chỉ tiêu | Trước (v2.0) | Sau (rc3) |
|---|---|---|
| Giá | 20.900 / 20.550 (hai nơi) | **20.550** (một nơi) |
| Số CP | ~7,675 tỷ | **8.442.964.520** |
| BVPS | 18.437 | **16.761,41** |
| P/B | 1,11x | **1,226x** |
| FV base | 30.800 / 35.000 | **31.800** (một nơi) |
| Z'' | 4,51 / 3,42 | **3,42** (một nơi) |
| MoS / Upside | 41,2% / 73,9% (lẫn) | **35,38% / 54,74%** (đúng công thức) |
| Trạng thái | "PASS 100%" | **SƠ BỘ (PRELIMINARY)** |

### 4.3 Cách tính FV (minh bạch)

FV cũ (35.000) dùng số CP cũ ~7,675 tỷ. Giữ nguyên giá trị doanh nghiệp, điều chỉnh theo số CP mới:

```
shares_old = 76.754,7 tỷ (Mã 411) / 10.000 = 7.675.470.000
scale      = 7.675.470.000 / 8.442.964.520 = 0,909097
FV_base    = 35.000 × 0,909097 ≈ 31.800
FV_bull    = 42.000 × 0,909097 ≈ 38.200
FV_bear    = 24.000 × 0,909097 ≈ 21.800
```

Đây là **carry-forward điều chỉnh**, không phải DCF mới. Đã ghi `method = DCF_carryforward_share_adjusted` và đưa vào `data_gaps`.

---

## 5. GO-LIVE CHECKLIST

| # | Điều kiện rc2 | Kết quả | Ghi chú |
|---|---|---|---|
| 1 | `pytest tests/` pass | **ĐẠT** (17/17) | |
| 2 | `preflight_inventory` exit 0; zero-byte khớp | **ĐẠT** | 205 file 0 byte |
| 3 | Registry có dòng HPG; `PRELIMINARY` | **ĐẠT** | 1 dòng |
| 4 | `consistency_check` exit 0 | **ĐẠT (warn)** | 4 cảnh báo no-data-vfi |
| 5 | `compliance_lint` exit 0 | **ĐẠT (warn)** | 89 cảnh báo |
| 6 | HPG: shares, BVPS, P/B, FV mới, MoS/Upside, Z'' | **ĐẠT** | BVPS 16.761,41 (xem 6.1) |

### 6.1 Sai lệch làm tròn cần Claude quyết

CR ghi `BVPS ≤ 16.761`; thực tế `141.516 tỷ / 8.442.964.520 = 16.761,41`. Nếu áp cứng ngưỡng nguyên 16.761 thì **lệch 0,41đ**. Khuyến nghị dùng `≤ 16.761,5` hoặc `floor(16.761)`, vì 16.761 chỉ là giá trị làm tròn.

---

## 6. KHOẢNG TRỐNG & RỦI RO CÒN LẠI

| # | Vấn đề | Mức | Đề xuất |
|---|---|---|---|
| 1 | 4/4 trang HTML chưa có `data-vfi`; consistency chỉ warn | Cao | S2: migrate generator sang `vfi_span()` + `<meta name="vfi-as-of">`, rồi chuyển `require_vfi: fail` |
| 2 | 1.521/1.522 mã chưa có `shares_outstanding` | Cao | Bổ sung từ CBTT/Vietstock; ưu tiên 75 BĐS + 17 Dược |
| 3 | FV HPG là carry-forward, chưa phải DCF mới | Cao | Viết `build_models` cho DCF/Justified P/B thực; thay `method` |
| 4 | Chưa có `crossfoot` log; Rf/ERP/CRP còn "ĐIỀN" | Cao | S3: `crossfoot.py` + nguồn tham số; khi đó mới lên ĐÃ KIỂM ĐỊNH |
| 5 | `account_map.csv` TT99/TT43 phần lớn "CẦN ÁNH XẠ" | Trung bình | CR-01 acceptance chưa đạt; cần bảng mã chính thức |
| 6 | `hpg-deepdive.html` không có disclaimer | Trung bình | Thêm `<section id="disclaimer">` |
| 7 | Thuật ngữ khuyến nghị còn nhiều (89 cảnh báo) | Trung bình | S2: thay theo `compliance_terms.yaml` |
| 8 | `catalyst_tracker.csv` trang PDF XDCB ghi `p.11` (ước) | Thấp | Xác minh đúng trang thuyết minh |
| 9 | `market_daily` tăng từ 1.481 → 1.556 file | Thấp | Kiểm tra drift dữ liệu |
| 10 | `guide.md` chưa merge rc3 | — | Chờ go-live S2 |

---

## 7. KHUYẾN NGHỊ CHO CLAUDE (thứ tự thực hiện)

1. **S2-a:** Migrate `generate_portal_system.py` + `generate_hpg_report.py` để render mọi số định giá bằng `vfi_span()` và thêm `<meta name="vfi-as-of">`. Sau đó chuyển `require_vfi: fail`.
2. **S2-b:** Migrate disclaimer sang `<section id="disclaimer">` cho cả 4 trang; chuyển `disclaimer_mode: fail`.
3. **S2-c:** Thay thuật ngữ theo `compliance_terms.yaml`; chuyển `terms_mode: fail`.
4. **S2-d:** Điền `shares_outstanding` cho tối thiểu 92 mã đang phân tích (75 BĐS + 17 Dược), kèm nguồn + ngày.
5. **S3-a:** Viết `crossfoot.py` cho HPG/NVL/IDC; log `logs/crossfoot_*.json`.
6. **S3-b:** Thay FV carry-forward bằng mô hình thực (DCF/Justified P/B) cho HPG; sau đó cho 17 Dược + top BĐS.
7. **S3-c:** Hoàn tất `account_map.csv` với mã TT99/TT43 thực tế; xác minh `legal_refs.csv`.
8. **S3-d:** Tích hợp gate vào `daily_update.py` theo thứ tự:
   `preflight → build_models → build_registry → render → consistency → compliance`.

---

## 8. PHỤ LỤC — LỆNH TÁI LẬP

```bat
cd F:\Project\stockvn
python scripts\preflight_inventory.py
python scripts\build_models.py
python scripts\build_valuation_registry.py
python scripts\consistency_check.py
python scripts\compliance_lint.py
python -m pytest tests\ -q
```

Kết quả kỳ vọng: 6 lệnh đầu exit 0; pytest 17 passed. Consistency/compliance hiện ở `warn`; muốn `fail` thì sửa `config/paths.yaml`:
```yaml
consistency: {require_vfi: fail}
compliance:  {terms_mode: fail, disclaimer_mode: fail}
```

---

## 9. KẾT LUẬN

rc3 **đã hiện thực hóa được lõi SSOT**: một giá, một FV, một Z'', một công thức MoS/Upside, có log và có test. Đây là bước tiến thực chất so với v2.0.

Tuy nhiên, **chưa nên công bố "ĐÃ KIỂM ĐỊNH"**: HTML chưa render từ registry, 1.521 mã thiếu số CP, FV còn là carry-forward, và chưa có crossfoot log. Trạng thái đúng hiện tại là **SƠ BỘ (PRELIMINARY)** — và registry đang ghi đúng như vậy.
