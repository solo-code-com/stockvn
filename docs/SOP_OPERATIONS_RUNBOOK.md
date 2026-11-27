# StockVN Institutional Analytics v3.0.1 — Sổ Tay Vận Hành Chuẩn (SOP Runbook)

## 1. Quy Trình Vận Hành Hàng Ngày (Daily EOD Operations — Thứ Hai đến Thứ Sáu)
* **15:30 – 15:40 (GMT+7):** Tiến trình thu thập dữ liệu đẩy hai tệp giao dịch cuối phiên vào `market_data/staging/`:
  * `eod_YYYY-MM-DD.csv` (cột bắt buộc: `ticker,open,high,low,close,volume,foreign_net_val_vnd,prop_net_val_vnd`)
  * `corporate_actions_YYYY-MM-DD.csv` (nếu có ngày GDKHQ: `event_id,ticker,ex_date,action_type,share_ratio,issue_price,cash_per_share`)
* **15:45 (GMT+7):** GitHub Actions tự động kích hoạt `.github/workflows/daily_eod_cron.yml`:
  1. Nạp EOD và hồi tố điều chỉnh giá/số cổ phiếu qua `scripts/connectors/vn_market_feed.py`.
  2. Chạy kiểm toán chéo `scripts/audit_market_data.py` và bộ `pytest tests/`.
  3. Cập nhật định giá 1.523 mã trên DuckDB và xuất SSOT CSV.
  4. Biên dịch gói `report/api/v1/*.json` (< 3 giây), quét `compliance_lint.py` và xuất bản lên GitHub Pages.

## 2. Quy Trình Cập Nhật Mùa Báo Cáo Tài Chính Quý (Quarterly Filing Cycle)
1. **Bóc tách BCTC PDF kiểm toán/soát xét:** Đặt tệp PDF vào `data_raw_pdf/{TICKER}_{PERIOD}.pdf` và chạy `scripts/parsers/forensic_pdf_parser.py` (hoặc `pipeline_securities_batch.py` cho nhóm CTCK) để xuất JSON Tầng 3 vào `data_extracted/`.
2. **Cập nhật tham số vĩ mô đầu quý:** Rà soát lợi suất TPCP 10 năm (`risk_free_rate_rf`) và phần bù rủi ro (`erp`) trong thư mục `config/valuation_configs/*.yaml`.
3. **Tái biên dịch toàn hệ thống:** Chạy `scripts/build_models.py`, sau đó chạy `MarketWideCoverageEngine.execute_full_market_sync()`, `run_macro_stress_simulation()` và `run_point_in_time_duckdb_backtest()`.

## 3. Xử Lý Sự Cố Nhanh (Incident Response & Troubleshooting)
* **Lỗi `duckdb.IOException: Conflicting lock is held`:** Đóng toàn bộ phiên làm việc Python hoặc trình đọc DB đang mở tệp `data_warehouse/stockvn.duckdb` trước khi chạy pipeline ghi.
* **Lỗi `EXTREME_20D_PRICE_ANOMALY` tại cổng QG-00:** Xảy ra khi cổ phiếu có ngày giao dịch không hưởng quyền (chia tách/cổ tức CP) nhưng chưa khai báo trong `corporate_actions`. Bổ sung bản ghi sự kiện quyền vào `corporate_actions_YYYY-MM-DD.csv` và chạy lại `vn_market_feed.py` để hồi tố điều chỉnh giá.
* **Lỗi `COMPLIANCE LINT FAILED` (QG-03):** Phát hiện từ ngữ khuyến nghị giao dịch chủ quan trong template hoặc JSON. Chạy `python3 scripts/compliance_lint.py --paths templates --autofix` để chuẩn hóa tự động về thuật ngữ định chế.
* **Lỗi CORS khi xem giao diện cục bộ:** Luôn mở qua HTTP server (`python3 -m http.server 8080 --directory report` tại `http://localhost:8080`), không mở trực tiếp qua giao thức `file://`.
