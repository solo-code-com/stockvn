# -*- coding: utf-8 -*-
"""
Script điều phối tự động cập nhật toàn diện hàng ngày:
1. Tải giá mới nhất từ VNDirect API cho 17 mã Dược phẩm
2. Xử lý mô hình định lượng Dược phẩm
3. Tải và xử lý mô hình định lượng 75 mã BĐS & Phụ trợ & Ngân hàng
4. Biên dịch lại toàn bộ website trong report/ (Cloudflare Pages)

Tác giả: Antigravity AI
"""

import os
import sys
import io
import time
import subprocess

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("="*80)
print(f"BẮT ĐẦU QUY TRÌNH TỰ ĐỘNG CẬP NHẬT DỮ LIỆU TÀI CHÍNH: {time.strftime('%Y-%m-%d %H:%M:%S')}")
print("="*80)

failed_steps = []

def run_step(step_name, command):
    print(f"\n[+] BƯỚC: {step_name}")
    start = time.time()
    res = subprocess.run(command, shell=True, text=True, encoding='utf-8', errors='replace')
    elapsed = round(time.time() - start, 2)
    success = (res.returncode == 0)
    if success:
        print(f"[OK] {step_name} thành công ({elapsed}s)")
    else:
        print(f"[ERR] {step_name} thất bại (Exit code: {res.returncode}, thời gian: {elapsed}s)")
        failed_steps.append((step_name, res.returncode, elapsed))
    return success

# Bước 1: Tải giá Dược phẩm mới nhất
run_step("1/4. Cập nhật giá 17 mã Dược phẩm & Y tế", "python scripts/fetch_pharma_prices.py")

# Bước 2: Tính toán mô hình định lượng Dược phẩm
run_step("2/4. Xử lý mô hình định lượng Dược phẩm (Margins, ROE, Cổ tức)", "python scripts/build_pharma_model.py")

# Bước 2.5: Xây registry Dược (sector SSOT)
run_step("2.5/4. Xây registry Dược (Justified P/B)", "python scripts/build_pharma_registry.py")

# Bước 3: Tải giá và tính toán mô hình 75 mã BĐS & Ngân hàng
run_step("3/4. Tải giá & Xử lý mô hình định lượng 75 mã BĐS, Thép, Ngân hàng", "python scripts/build_market_financial_model.py")

# Bước 3.5: Cập nhật Phụ lục A (Data Provenance, Liquidity & Risk) từ dữ liệu mới
run_step("3.5/4. Cập nhật Phụ lục kiểm định (Data Provenance & Liquidity)", "python scripts/add_compliance.py")

# Bước 3.6: Xây model định lượng 5 mã cốt lõi
ssot_ok = run_step("3.6/4. Xây model 5 mã cốt lõi (HPG, IDC, VHM, NVL, MBB)", "python scripts/build_models.py")

# Bước 3.7: Cập nhật SSOT valuation registry
ssot_ok = run_step("3.7/4. Cập nhật SSOT valuation registry", "python scripts/build_valuation_registry.py") and ssot_ok

if not ssot_ok:
    print("\n[ABORT] SSOT (model/registry) không dựng được — dừng trước khi render để tránh public số cũ.")
    sys.exit(1)

# Bước 4: Biên dịch toàn bộ website HTML trong report/
run_step("4/4. Biên dịch bộ báo cáo Cloudflare Pages (report/)", "python scripts/generate_portal_system.py")

# Bước 4.1: Render HPG từ SSOT (sau generator để không bị ghi đè)
run_step("4.1/4. Render HPG từ valuation_registry", "python scripts/render_hpg_report.py")

# Bước 4.1b: Render Dược từ pharma_registry (sau generator)
run_step("4.1b/4. Render Dược từ pharma_registry", "python scripts/render_pharma_report.py")

# Bước 4.1c: Render MBB từ MBB model
run_step("4.1c/4. Render MBB từ MBB model", "python scripts/render_mbb_report.py")

# Bước 4.1d: Render VHM từ VHM model
run_step("4.1d/4. Render VHM từ VHM model", "python scripts/render_vhm_report.py")

# Bước 4.1e: Render IDC từ IDC model
run_step("4.1e/4. Render IDC từ IDC model", "python scripts/render_idc_report.py")

# Bước 4.2: Kiểm tra HTML ↔ registry
run_step("4.2/4. Consistency check (HTML ↔ registry)", "python scripts/consistency_check.py")

# Bước 4.3: Kiểm tra thuật ngữ & disclaimer
run_step("4.3/4. Compliance lint", "python scripts/compliance_lint.py")

# Bước 4.4: Unit tests
run_step("4.4/4. Unit tests", "python -m pytest tests/ -q")

print("\n" + "="*80)
if failed_steps:
    print(f"CẢNH BÁO: CÓ {len(failed_steps)} BƯỚC THẤT BẠI TRONG QUY TRÌNH:")
    for step, code, el in failed_steps:
        print(f"  - {step}: Exit code {code} ({el}s)")
    print("="*80)
    sys.exit(1)
else:
    print("HOÀN TẤT QUY TRÌNH CẬP NHẬT HÀNG NGÀY 100% THÀNH CÔNG!")
    print("Dữ liệu mới nhất đã được đồng bộ vào thư mục 'report/' sẵn sàng public lên Cloudflare Pages.")
    print("="*80)
    sys.exit(0)
