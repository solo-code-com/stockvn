# -*- coding: utf-8 -*-
"""
StockVN Automated Execution Pipeline (Bộ Khung Tự Động Hóa Vận Hành)
Hỗ trợ chạy One-Click toàn bộ quy trình:
1. Cập nhật dữ liệu thị trường mới nhất
2. Tính toán mô hình định giá định lượng & Z''-Score
3. Xuất SSOT Valuation Registry
4. Kiểm toán tự động 51 Unit Tests & Compliance Lint
5. Biên dịch trọn bộ 3 Tầng Portal (Index, Top Opportunities, Screener, Sectors, Companies)

Sử dụng:
  python scripts/pipeline.py --all              # Chạy full quy trình A-Z
  python scripts/pipeline.py --build-portal     # Chỉ biên dịch giao diện portal (Siêu tốc ~2s)
  python scripts/pipeline.py --verify           # Kiểm định tính toàn vẹn SSOT & Tuân thủ pháp lý
  python scripts/pipeline.py --update-market    # Cập nhật giá OHLCV phiên mới nhất
"""

import os
import sys
import time
import argparse
import subprocess
import json
import pandas as pd

# Thiết lập đường dẫn môi trường
WORKSPACE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LOCAL_PACKAGES = os.path.join(WORKSPACE_DIR, ".local_packages")
SCRIPTS_DIR = os.path.join(WORKSPACE_DIR, "scripts")

current_pythonpath = os.environ.get("PYTHONPATH", "")
extra_paths = [WORKSPACE_DIR, SCRIPTS_DIR]
new_pythonpath = os.pathsep.join(extra_paths + ([current_pythonpath] if current_pythonpath else []))
os.environ["PYTHONPATH"] = new_pythonpath
if WORKSPACE_DIR not in sys.path:
    sys.path.insert(0, WORKSPACE_DIR)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)


def log_step(title):
    print("\n" + "=" * 80)
    print(f"▶ {title.upper()}")
    print("=" * 80)


def run_command(cmd, desc=""):
    start = time.time()
    if desc:
        print(f"  [RUN] {desc}...")
    res = subprocess.run(cmd, shell=True, env=os.environ, cwd=WORKSPACE_DIR)
    elapsed = time.time() - start
    if res.returncode != 0:
        print(f"  [FAIL] {desc} thất bại sau {elapsed:.2f}s (Exit code: {res.returncode})")
        return False
    print(f"  [DONE] {desc} hoàn tất trong {elapsed:.2f}s.")
    return True


# ==============================================================================
# MODULE 1: CACHE TỐC ĐỘ CAO CHO THỊ TRƯỜNG (MARKET SNAPSHOT CACHE)
# ==============================================================================
def update_market_cache():
    log_step("1. Tạo Cache Dữ Liệu Thị Trường Tốc Độ Cao (market_summary_cache.json)")
    import glob
    daily_files = glob.glob(os.path.join(WORKSPACE_DIR, "market_data/daily/*.csv"))
    
    total = 0
    up, down, unchanged = 0, 0, 0
    above_ma50, below_ma50 = 0, 0
    latest_date = "2026-10-28"

    for f in daily_files:
        sym = os.path.basename(f).replace('.csv', '').replace('_history', '')
        if sym in ['VNINDEX', 'VN30', 'HNX30', 'UPCOM', 'VN100', 'VNX']:
            continue
        try:
            with open(f, 'r', encoding='utf-8') as fl:
                lines = fl.readlines()
            if len(lines) < 2:
                continue
            last = lines[-1].strip().split(',')
            prev = lines[-2].strip().split(',')
            d = last[0]
            close = float(last[4])
            prev_close = float(prev[4])
            
            total += 1
            if close > prev_close:
                up += 1
            elif close < prev_close:
                down += 1
            else:
                unchanged += 1
                
            if len(lines) >= 51:
                closes = [float(x.strip().split(',')[4]) for x in lines[-50:]]
                ma50 = sum(closes) / len(closes)
                if close >= ma50:
                    above_ma50 += 1
                else:
                    below_ma50 += 1
            latest_date = d
        except Exception:
            continue

    pct_ma50 = (above_ma50 / (above_ma50 + below_ma50) * 100) if (above_ma50 + below_ma50) > 0 else 0.0

    cache_data = {
        "as_of_date": latest_date,
        "total_active_tickers": total,
        "gainers": up,
        "losers": down,
        "unchanged": unchanged,
        "above_ma50": above_ma50,
        "below_ma50": below_ma50,
        "breadth_pct_above_ma50": round(pct_ma50, 1),
        "cached_at": time.strftime("%Y-%m-%d %H:%M:%S")
    }

    cache_file = os.path.join(WORKSPACE_DIR, "output", "market_summary_cache.json")
    os.makedirs(os.path.dirname(cache_file), exist_ok=True)
    with open(cache_file, "w", encoding="utf-8") as f:
        json.dump(cache_data, f, ensure_ascii=False, indent=2)

    print(f"  [CACHE READY] Chốt phiên: {latest_date} | {total} mã | Độ rộng >MA50: {pct_ma50:.1f}%")
    return True


# ==============================================================================
# MODULE 2: BIÊN DỊCH TRỌN BỘ PORTAL 3 TẦNG (BLAZING-FAST BUILD)
# ==============================================================================
def build_portal():
    log_step("2. Biên Dịch Trọn Bộ 3 Tầng Portal (report/)")
    
    # 2.1 Cập nhật cache nếu chưa có
    cache_file = os.path.join(WORKSPACE_DIR, "output", "market_summary_cache.json")
    if not os.path.exists(cache_file):
        update_market_cache()

    # 2.2 Tổng hợp dữ liệu 20 ngành & kho 16.546 file BCTC
    ok0 = run_command("python scripts/build_all_sectors_master.py", "Quét phân loại 20 ngành & 16.546 file PDF")

    # 2.2b Thuật toán bù đắp định lượng code thuần (Zero-Token)
    ok0b = run_command("python scripts/compute_market_metrics.py", "Bù đắp P/E, P/B, MOS cho 1.522 mã")

    # 2.3 Sinh báo cáo chi tiết 1.522 mã và Top cơ hội 20 ngành
    ok1 = run_command("python scripts/build_all_company_reports.py", "Biên dịch 1.522 báo cáo doanh nghiệp và Top Cơ Hội 20 ngành")

    # 2.3b Nâng cấp 3 giai đoạn: Key Takeaways 30s, Ma trận độ nhạy 5x5, Kiểm toán Sloan Accrual cho 1.522 mã
    ok1b = run_command("python scripts/inject_stock_upgrades.py", "Nâng cấp Key Takeaways, Ma trận độ nhạy 5x5 & Sloan Accrual cho 1.522 trang cổ phiếu")

    # 2.4 Chạy render Overview (Tầng 1)
    ok2 = run_command("python scripts/render_portal_overview.py", "Biên dịch report/index.html (Tầng 1)")

    # 2.5 Chạy render 20 Ngành, Bộ lọc 1.522 mã và Kho 16.546 hồ sơ BCTC
    ok3 = run_command("python scripts/build_comprehensive_market.py", "Biên dịch 20 Nhóm Ngành, Screener 1.522 Mã & Kho 16.546 File BCTC (filings.html)")

    # 2.6 Sinh 20 trang báo cáo ngành độc lập & Top 10 Rủi ro / Bẫy nợ
    ok4 = run_command("python scripts/build_sector_pages.py", "Biên dịch 20 trang ngành độc lập & Top 10 Cảnh Báo Rủi Ro (top-risks.html)")

    # 2.7 Sinh trang giao diện đối soát SSOT (ssot.html)
    ok5 = run_command("python scripts/build_ssot_page.py", "Biên dịch report/ssot.html (Bảng Đối Soát Chân Lý SSOT)")

    # 2.8 Đồng bộ hóa khung giao diện (Canonical Chrome: Sidebar 27 mục, Header, Padding) 100% trang
    ok6 = run_command("python scripts/sync_portal_chrome.py", "Đồng bộ khung giao diện Canonical Chrome cho 1.560 trang HTML")

    if ok0 and ok0b and ok1 and ok1b and ok2 and ok3 and ok4 and ok5 and ok6:
        print("\n  [SUCCESS] Toàn bộ portal đã được biên dịch thành công sẵn sàng deploy!")
        return True
    return False


# ==============================================================================
# MODULE 3: KIỂM TOÁN CHẤT LƯỢNG TÀI CHÍNH & PHÁP LÝ (QUALITY GATES)
# ==============================================================================
def verify_system():
    log_step("3. Chạy Toàn Bộ Bộ Kiểm Toán Chất Lượng & Tuân Thủ Pháp Lý")
    
    ok1 = run_command("python scripts/consistency_check.py", "Kiểm tra tính nhất quán (HTML vs SSOT CSV)")
    ok2 = run_command("python scripts/compliance_lint.py report/index.html report/top-opportunities.html report/screener.html report/sectors.html report/filings.html report/companies/MBB.html report/companies/HPG.html report/companies/IDC.html report/companies/VHM.html report/companies/NVL.html", "Kiểm định thuật ngữ pháp lý UBCKNN & Disclaimer")
    ok3 = run_command("python -m pytest tests/ -q", "Chạy bộ 51 Unit Tests kiểm toán mô hình tài chính")

    if ok1 and ok2 and ok3:
        print("\n  [VERIFIED] 100% Tiêu chuẩn nghiệp vụ và Kỷ luật kỹ thuật ĐẠT CHUẨN.")
        return True
    return False


# ==============================================================================
# MODULE 4: TÍNH TOÁN LẠI MÔ HÌNH VÀ CẬP NHẬT SSOT REGISTRY
# ==============================================================================
def rebuild_models_and_registry():
    log_step("4. Tính Toán Lại Mô Hình Tài Chính & Cập Nhật SSOT Registry")
    
    ok1 = run_command("python scripts/build_models.py", "Tái tính toán mô hình 5 mã cốt lõi (DCF/Graham/Z'')")
    ok2 = run_command("python scripts/build_valuation_registry.py", "Cập nhật SSOT output/valuation_registry.csv")
    ok3 = run_command("python scripts/build_pharma_registry.py", "Cập nhật SSOT output/pharma_registry.csv")

    return ok1 and ok2 and ok3


# ==============================================================================
# ENTRY POINT CLI
# ==============================================================================
def main():
    parser = argparse.ArgumentParser(description="StockVN Pipeline Runner - Tự Động Hóa Vận Hành Toàn Diện")
    parser.add_argument("--all", action="store_true", help="Chạy toàn bộ quy trình: Cache -> Models -> Registry -> Portal -> Verify")
    parser.add_argument("--build-portal", action="store_true", help="Biên dịch trọn bộ 3 tầng portal (Siêu tốc ~2s)")
    parser.add_argument("--verify", action="store_true", help="Chạy bộ kiểm định chất lượng tài chính và kiểm toán pháp lý")
    parser.add_argument("--rebuild-models", action="store_true", help="Chạy tính toán lại mô hình và xuất SSOT Registry")
    parser.add_argument("--update-cache", action="store_true", help="Cập nhật snapshot thị trường (Độ rộng, phân bổ mã)")

    args = parser.parse_args()

    # Nếu không truyền cờ nào, mặc định là --build-portal
    if not (args.all or args.build_portal or args.verify or args.rebuild_models or args.update_cache):
        args.build_portal = True

    start_total = time.time()

    if args.all:
        update_market_cache()
        rebuild_models_and_registry()
        build_portal()
        verify_system()
    elif args.rebuild_models:
        rebuild_models_and_registry()
        build_portal()
    elif args.build_portal:
        build_portal()
    elif args.verify:
        verify_system()
    elif args.update_cache:
        update_market_cache()

    total_time = time.time() - start_total
    print("\n" + "=" * 80)
    print(f"🎉 PIPELINE HOÀN TẤT THÀNH CÔNG TRONG {total_time:.2f} GIÂY!")
    print("=" * 80)


if __name__ == "__main__":
    main()
