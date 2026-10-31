---
slug: bctc-ocr-fpt-mwg-vnm
created: 2026-10-31
from: jev
status: pending
---

# Task

Bóc tách thêm **8 mã chỉ tiêu** từ **3 BCTC hợp nhất năm 2025 đã kiểm toán** của FPT, MWG, VNM để điền vào scorecard rủi ro kế toán. Chỉ cần trích xuất số liệu — không tính toán, không suy diễn.

## Context

Ba file JSON hiện có (`data_extracted/{FPT,MWG,VNM}_2025.json`) chỉ chứa 9 mã chỉ tiêu (`10,20,50,60,61,20_ocf,270,400,429`). Thiếu 8 mã còn lại nên scorecard chỉ đạt `coverage = 0.5`. Mục tiêu: đưa `coverage` lên `1.0` cho cả 3 mã.

**Nguồn PDF (đã có trong repo):**

| Mã | File | Trang BCTC đã dùng trước đó |
|---|---|---|
| FPT | `downloads_ssc/FPT_19032026_20260319 - FPT - BCTC hop nhat nam 2025 da kiem toan.pdf` | 8–13 |
| MWG | `downloads_ssc/MWG_BCTC_hop_nhat_kiem_toan_2025.pdf` | 8–13 |
| VNM | `downloads_ssc/VNM_02032026_20260227 - VNM - BCTC HOP NHAT 2025 - DA KIEM TOAN.pdf` | 8–13 |

**Đơn vị:** `ty_VND` (tỷ VND) — như các mã đã có. **Kiểm toán:** `kiem_toan` (đã kiểm toán đầy đủ, không phải soát xét).

**8 mã cần bóc tách (theo Thông tư 200/2014/TT-BTC):**

| Mã | Tên chỉ tiêu | Nằm trong phần |
|---|---|---|
| `131` | Phải thu ngắn hạn khách hàng | Bảng cân đối kế toán — Tài sản ngắn hạn |
| `136` | Phải thu ngắn hạn khác | Bảng cân đối kế toán — Tài sản ngắn hạn |
| `140` | Hàng tồn kho | Bảng cân đối kế toán — Tài sản ngắn hạn |
| `240` | Tài sản dở dang dài hạn | Bảng cân đối kế toán — Tài sản dài hạn |
| `242` | Chi phí xây dựng cơ bản dở dang | Bảng cân đối kế toán — Tài sản dài hạn |
| `320` | Vay và nợ thuê tài chính ngắn hạn | Bảng cân đối kế toán — Nợ phải trả |
| `338` | Vay và nợ thuê tài chính dài hạn | Bảng cân đối kế toán — Nợ phải trả |
| `21_capex` | Tiền chi mua sắm, xây dựng TSCĐ và TS dài hạn (CAPEX) | Lưu chuyển tiền tệ — Hoạt động đầu tư |

**Schema một entry (copy đúng từ file HPG đã có):**

```json
"131": {
  "name": "Phải thu ngắn hạn khách hàng",
  "value": 12345.6,
  "raw_vnd": 12345600000000,
  "page": 9,
  "confidence": 0.99
}
```

`raw_vnd = value × 10^9` (vì đơn vị là tỷ VND). `confidence` ∈ [0.90, 1.00].

**Ví dụ entry đã có trong HPG (`data_extracted/HPG_6T2026.json`) để tham chiếu chính xác:**

```json
"136": {"name": "Phải thu ngắn hạn khác", "value": 1933.2, "raw_vnd": 1933150942736, "page": 9, "confidence": 0.99},
"242": {"name": "Chi phí xây dựng cơ bản dở dang (Dung Quất 2)", "value": 81242.6, "raw_vnd": 81242595494949, "page": 10, "confidence": 0.98},
"21_capex": {"name": "Tiền chi mua sắm, XD TSCĐ và TS dài hạn (CAPEX)", "value": 12523.6, "raw_vnd": 12523600000000, "page": 14, "confidence": 0.99},
```

## Ràng buộc

1. **Không bịa số.** Nếu một chỉ tiêu không xuất hiện trong BCTC (ví dụ không có XDCB dở dang), ghi `null` với confidence 0.90 và ghi chú trong `notes`.
2. **Cross-footing bắt buộc.** Sau khi thêm, phải kiểm tra:
   - `110 + 120 + 130 + 140 + ... = 100` (Tài sản ngắn hạn).
   - `300 + 400 = 270` (Tổng tài sản = Nợ + VCSH).
   - Nếu sai lệch > 0,1 tỷ VND -> ghi `[CẢNH BÁO LỖI OCR]` vào `notes`, không tự sửa số.
3. **Không sửa các mã đã có** (`10, 20, 50, 60, 61, 20_ocf, 270, 400, 429`). Chỉ **thêm** 8 mã mới.
4. **Không thay đổi `source`, `cross_foot`, `audit_status`, `unit`, `period`.**
5. **Chỉ sửa 3 file:** `data_extracted/FPT_2025.json`, `data_extracted/MWG_2025.json`, `data_extracted/VNM_2025.json`.

## Expected report format (outbox/bctc-ocr-fpt-mwg-vnm-report.md)

Gemini/Antigravity trả về:

```markdown
---
slug: bctc-ocr-fpt-mwg-vnm
status: done
---

# Kết quả bóc tách BCTC

## FPT
| Mã | Giá trị (tỷ VND) | Trang | Confidence | Ghi chú |
|---|---|---|---|---|
| 131 | ... | ... | ... | ... |
| 136 | ... | ... | ... | ... |
| 140 | ... | ... | ... | ... |
| 240 | ... | ... | ... | ... |
| 242 | ... | ... | ... | ... |
| 320 | ... | ... | ... | ... |
| 338 | ... | ... | ... | ... |
| 21_capex | ... | ... | ... | ... |

Cross-foot: PASS/FAIL ...

## MWG
... (tương tự)

## VNM
... (tương tự)

## Tổng hợp
- Số mã đã thêm được: X / 24
- Mã nào trả null và lý do.
- File JSON đã được cập nhật: yes/no (nếu không tự sửa được, chỉ báo cáo số liệu để orchestrator patch).
```

**Quan trọng:** Nếu Gemini không thể sửa file JSON trực tiếp (ví dụ Antigravity không có quyền ghi), chỉ cần trả về bảng số liệu — orchestrator sẽ patch bằng Python. Không được bịa số để làm tròn.