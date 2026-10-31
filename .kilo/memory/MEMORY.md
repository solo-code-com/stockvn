# Memory Index

> Persistent cross-session memory for THIS project. The AI reads this at
> session start and writes to it via `/remember`. Starts blank — Solo-Code-
> CLI's own accumulated memory is never deployed into target projects.

## Project
- [project] (add your branch naming / workflow conventions here)

## Rules
- [rules] Load AGENTS.md for all behavior rules -> [[AGENTS.md]]

## Decisions
- (record key architectural decisions here as they happen)
- [2026-10-31] Sloan Accrual canonicalized to (NI − OCF)/Tổng TS cuối kỳ, band [-10%,+10%], CR≥100%=XUẤT SẮC, NI≤0→KHÔNG XÁC ĐỊNH. Guide.md TẦNG 3.3 rewritten to match code; gap [DATA GAP: TA BÌNH QUÂN] declared.
- [2026-10-31] Ma trận độ nhạy Ke vs g: k≤g → N/A (không kẹp spread). Ma trận 4 góc ROE vs P/B hợp nhất về trung vị nội ngành qua `scripts/quadrant.py` (nguồn duy nhất); bỏ hardcode whitelist và ngưỡng tuyệt đối 15/1.6/1.1/1.8.
- [2026-10-31] `scripts/accounting_risk.py` scorecard 6 thành phần, ngưỡng theo archetype. KHÔNG phải Beneish M-Score (dữ liệu một kỳ). Nối vào cổng chặn SSOT qua `[RỦI RO KẾ TOÁN CAO]` (ngưỡng 60, hiện chưa mã nào chạm).
- [2026-10-31] `inject_stock_upgrades.py` và `sync_portal_chrome.py` chuyển từ insert-only sang upsert (quét cân bằng thẻ div + dedup class/script). Portal sinh lại: 0 trang trùng class, 1 portal-nav.js mỗi trang.
- [2026-10-31] Coverage công bố tách bạch: định giá/ROE hàm ý 1465/1522 (96,3%), chất lượng lợi nhuận 9/1522 (0,6%).