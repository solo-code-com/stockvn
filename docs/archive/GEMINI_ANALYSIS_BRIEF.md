# GEMINI ANALYSIS BRIEF — ĐÃ HỢP NHẤT VÀO `guide.md`

> **File này không còn là nguồn chuẩn.** Toàn bộ nội dung đã được hợp nhất vào **`guide.md` v2.1-rc3.1**.

## Dùng file nào?

| Chế độ | File chuẩn |
|---|---|
| Phân tích / viết báo cáo | **`guide.md`** — đọc Mục 0.1 (thứ tự ưu tiên nguồn) |
| OCR / bóc tách BCTC | **`PROMPT_GEMINI_OCR.md`** + PDF trong `downloads_ssc/` |
| Xuất bản | `guide.md` Mục 0.3 + các script trong `scripts/` |

## Nguyên tắc bất biến (nhắc lại ngắn)

- `output/valuation_registry.csv` là **SSOT**; `report/*.html` chỉ là đầu ra, không dùng làm nguồn số.
- Blocking flag (`[FV CARRY-FORWARD]`, `[FV KHÔNG DÙNG KE/G…]`, `[EPS KHÔNG PHẢI CORE…]`, `[Z'' CHƯA TÍNH LẠI]`) → nhãn **"CHƯA CÓ TÍN HIỆU…"**.
- `report_status = SƠ BỘ (PRELIMINARY)` nếu thiếu crossfoot log, tham số còn "ĐIỀN", hoặc còn `data_gaps`.
- Số không có trong registry/PDF/CSV → ghi `[CHƯA XÁC MINH]`, không ước tính.

Chi tiết đầy đủ: xem `guide.md` Mục 0–8.
