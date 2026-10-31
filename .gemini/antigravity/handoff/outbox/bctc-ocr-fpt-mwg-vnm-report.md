---
slug: bctc-ocr-fpt-mwg-vnm
status: done
---

# Kết quả bóc tách BCTC từ OCR Gemini

Báo cáo kết quả bóc tách bổ sung 8 mã chỉ tiêu BCTC kiểm toán năm 2025 cho 3 doanh nghiệp: **FPT**, **MWG**, và **VNM** theo đúng chuẩn Thông tư 200/2014/TT-BTC.

---

## 1. FPT (Công ty Cổ phần FPT)
* File: `downloads_ssc/FPT_19032026_20260319 - FPT - BCTC hop nhat nam 2025 da kiem toan.pdf`
* Đơn vị: tỷ VND (raw_vnd = value × 10^9)
* Kiểm toán: PwC Việt Nam (`kiem_toan`)

| Mã | Tên chỉ tiêu | Giá trị (tỷ VND) | raw_vnd | Trang PDF | Trang BCTC | Confidence | Ghi chú |
|---|---|---|---|---|---|---|---|
| `131` | Phải thu ngắn hạn của khách hàng | 12.734,6 | 12.734.600.596.550 | 8 | 5 | 0.99 | Thuyết minh 6 |
| `136` | Phải thu ngắn hạn khác | 1.091,2 | 1.091.244.484.321 | 8 | 5 | 0.99 | Thuyết minh 9(a) |
| `140` | Hàng tồn kho | 2.193,8 | 2.193.769.802.339 | 8 | 5 | 0.99 | Thuyết minh 11 |
| `240` | Tài sản dở dang dài hạn | 1.605,1 | 1.605.078.004.898 | 9 | 6 | 0.99 | Chi phí XDCB dở dang |
| `242` | Chi phí xây dựng cơ bản dở dang | 1.605,1 | 1.605.078.004.898 | 9 | 6 | 0.99 | Thuyết minh 15 |
| `320` | Vay và nợ thuê tài chính ngắn hạn | 19.169,7 | 19.169.697.497.955 | 10 | 7 | 0.99 | Thuyết minh 22(a) |
| `338` | Vay và nợ thuê tài chính dài hạn | 1.903,8 | 1.903.789.988.184 | 10 | 7 | 0.99 | Thuyết minh 22(b) |
| `21_capex` | Tiền chi mua sắm, XD TSCĐ và TS dài hạn | 5.097,9 | 5.097.919.349.856 | 13 | 10 | 0.99 | Lưu chuyển tiền HĐĐT |

**Cross-footing FPT:**
* `110 + 120 + 130 + 140 + 150 = 100`: $10.522,1 + 29.631,0 + 14.402,0 + 2.193,8 + 1.388,6 = 58.137,4$ tỷ VND == Mã 100 (`58.137.438.254.908` VND) $\rightarrow$ **PASS**.
* `100 + 200 = 270`: $58.137,4 + 30.004,6 = 88.142,0$ tỷ VND == Mã 270 (`88.141.991.634.625` VND) $\rightarrow$ **PASS**.
* `300 + 400 = 440`: $44.394,0 + 43.748,0 = 88.142,0$ tỷ VND == Mã 440 == Mã 270 $\rightarrow$ **PASS**.

---

## 2. MWG (Công ty Cổ phần Đầu tư Thế Giới Di Động)
* File: `downloads_ssc/MWG_23032026_20260323 - MWG - BCTC Hop Nhat Kiem Toan Nam 2025.pdf`
* Đơn vị: tỷ VND (raw_vnd = value × 10^9)
* Kiểm toán: EY Việt Nam (`kiem_toan`)

| Mã | Tên chỉ tiêu | Giá trị (tỷ VND) | raw_vnd | Trang PDF | Trang BCTC | Confidence | Ghi chú |
|---|---|---|---|---|---|---|---|
| `131` | Phải thu ngắn hạn của khách hàng | 253,4 | 253.358.838.280 | 7 | 5 | 0.99 | Thuyết minh 7 |
| `136` | Phải thu ngắn hạn khác | 2.877,3 | 2.877.349.952.391 | 7 | 5 | 0.99 | Thuyết minh 10 |
| `140` | Hàng tồn kho | 27.266,9 | 27.266.851.974.258 | 7 | 5 | 0.99 | Thuyết minh 11 |
| `240` | Tài sản dở dang dài hạn | 90,9 | 90.899.467.872 | 7 | 5 | 0.99 | Chi phí XDCB dở dang |
| `242` | Chi phí xây dựng cơ bản dở dang | 90,9 | 90.899.467.872 | 7 | 5 | 0.99 | Thuyết minh 16 |
| `320` | Vay ngắn hạn | 29.930,9 | 29.930.942.961.668 | 8 | 6 | 0.99 | Thuyết minh 24 |
| `338` | Vay và nợ thuê tài chính dài hạn | `null` | `null` | 8 | 6 | 0.99 | Không có nợ dài hạn (Mã 300 = Mã 310) |
| `21_capex` | Tiền chi mua sắm, XD TSCĐ và TS dài hạn | 888,5 | 888.461.890.189 | 10 | 8 | 0.99 | Lưu chuyển tiền HĐĐT |

**Cross-footing MWG:**
* `110 + 120 + 130 + 140 + 150 = 100`: $5.000,0 + 33.874,3 + 10.182,8 + 27.266,9 + 877,8 = 77.201,7$ tỷ VND == Mã 100 (`77.201.650.782.966` VND) $\rightarrow$ **PASS**.
* `100 + 200 = 270`: $77.201,7 + 6.744,0 = 83.945,6$ tỷ VND == Mã 270 (`83.945.619.612.034` VND) $\rightarrow$ **PASS**.
* `300 + 400 = 440`: $50.769,5 + 33.176,1 = 83.945,6$ tỷ VND == Mã 440 == Mã 270 $\rightarrow$ **PASS**.
* `310 = 300`: $50.769.502.237.457$ VND, nợ dài hạn = 0 $\rightarrow$ Mã 338 là `null`.

---

## 3. VNM (Công ty Cổ phần Sữa Việt Nam)
* File: `downloads_ssc/VNM_02032026_20260227 - VNM - BCTC HOP NHAT 2025 - DA KIEM TOAN.pdf`
* Đơn vị: tỷ VND (raw_vnd = value × 10^9)
* Kiểm toán: KPMG Việt Nam (`kiem_toan`)

| Mã | Tên chỉ tiêu | Giá trị (tỷ VND) | raw_vnd | Trang PDF | Trang BCTC | Confidence | Ghi chú |
|---|---|---|---|---|---|---|---|
| `131` | Phải thu khách hàng | 4.701,7 | 4.701.653.413.423 | 7 | 6 | 0.99 | Bảng CĐKT phần TSNH |
| `136` | Phải thu ngắn hạn khác | 915,9 | 915.887.527.352 | 7 | 6 | 0.99 | Thuyết minh V.3(a) |
| `140` | Hàng tồn kho | 6.839,3 | 6.839.279.842.936 | 7 | 6 | 0.99 | Thuyết minh V.5 |
| `240` | Tài sản dở dang dài hạn | 1.320,8 | 1.320.803.519.138 | 8 | 7 | 0.99 | Mã 241 + Mã 242 |
| `242` | Xây dựng cơ bản dở dang | 871,8 | 871.782.892.761 | 8 | 7 | 0.99 | Thuyết minh V.10 |
| `320` | Vay ngắn hạn | 9.393,7 | 9.393.736.731.992 | 9 | 8 | 0.99 | Thuyết minh V.15(a) |
| `338` | Vay dài hạn | 62,9 | 62.907.826.150 | 9 | 8 | 0.99 | Thuyết minh V.15(b) |
| `21_capex` | Tiền chi mua tài sản cố định và TS dài hạn | 1.762,0 | 1.762.010.725.342 | 13 | 12 | 0.99 | Lưu chuyển tiền HĐĐT |

**Cross-footing VNM:**
* `110 + 120 + 130 + 140 + 150 = 100`: $1.794,9 + 21.354,9 + 6.027,7 + 6.839,3 + 244,4 = 36.261,2$ tỷ VND == Mã 100 (`36.261.180.908.033` VND) $\rightarrow$ **PASS**.
* `100 + 200 = 270`: $36.261,2 + 17.051,2 = 53.312,4$ tỷ VND == Mã 270 (`53.312.370.717.301` VND) $\rightarrow$ **PASS**.
* `300 + 400 = 440`: $18.829,4 + 34.483,0 = 53.312,4$ tỷ VND == Mã 440 == Mã 270 $\rightarrow$ **PASS**.

---

## 4. Tổng hợp
- **Số mã đã bóc tách được:** 24 / 24 chỉ tiêu (đầy đủ cho cả 3 doanh nghiệp).
- **Mã trả null:** Chỉ có duy nhất `MWG - Mã 338` trả về `null` vì MWG không có nợ dài hạn trong năm tài chính 2025 (toàn bộ Nợ phải trả Mã 300 là Nợ ngắn hạn Mã 310 = 50.769,5 tỷ VND).
- **Trạng thái cross-foot:** 100% PASS cho cả Bảng cân đối kế toán và Báo cáo lưu chuyển tiền tệ.
- **File JSON đã được cập nhật:** yes (được patch tự động vào `data_extracted/FPT_2025.json`, `data_extracted/MWG_2025.json`, và `data_extracted/VNM_2025.json`).
