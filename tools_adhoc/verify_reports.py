# -*- coding: utf-8 -*-
"""Verification script for report/index.html, report/bat-dong-san.html, and report/duoc-pham.html"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

def verify_file(rel_path):
    p = ROOT / rel_path
    if not p.exists():
        print(f"[FAIL] {rel_path} does not exist!")
        return False
    c = p.read_text(encoding="utf-8")
    print(f"\n=== VERIFYING {rel_path} (size: {len(c):,} bytes) ===")
    
    # 1. Date check
    old_dates = c.count("19/10/2026")
    new_dates = c.count("28/10/2026")
    print(f"- Occurrences of '19/10/2026': {old_dates}")
    print(f"- Occurrences of '28/10/2026': {new_dates}")
    
    # 2. Link check
    comp_links = c.count("companies/")
    print(f"- Occurrences of 'companies/': {comp_links}")
    
    # 3. Action button check
    chi_tiet = c.count("Chi Tiết")
    print(f"- Occurrences of 'Chi Tiết': {chi_tiet}")
    
    # 4. Table structure check
    has_table = "<table" in c
    has_tbody = "<tbody" in c
    print(f"- Contains <table>: {has_table}, contains <tbody>: {has_tbody}")
    
    # Specific checks
    if rel_path == "report/index.html":
        # Check pagination and table structure
        has_pagination = "renderPagination" in c
        has_tabs = 'data-filter="ALL"' in c and 'data-filter="BANK"' in c
        bad_flex_th = len(re.findall(r'<th[^>]*flex[^>]*>', c))
        print(f"- Has pagination engine: {has_pagination}")
        print(f"- Has filter tabs (ALL, BANK, etc.): {has_tabs}")
        print(f"- Bad flex on <th> tags: {bad_flex_th} (should be 0)")
        
    elif rel_path == "report/bat-dong-san.html":
        has_th_thao_tac = "Thao Tác</th>" in c
        has_dynamic_link = "companies/${item['Mã CK']}.html" in c
        print(f"- Has 'Thao Tác' <th>: {has_th_thao_tac}")
        print(f"- Dynamic company link in renderTable: {has_dynamic_link}")
        
    elif rel_path == "report/duoc-pham.html":
        has_th_thao_tac = "<th>Thao Tác</th>" in c or "Thao Tác</th>" in c
        pharma_stocks = ["DCL", "TNH", "DP3", "PMC", "OPC", "TRA", "DMC", "MKP", "DBD", "DHG", "IMP", "DHT", "DVN", "VMD", "PBC", "LDP", "JVC"]
        missing = [s for s in pharma_stocks if f"companies/{s}.html" not in c]
        print(f"- Has 'Thao Tác' <th>: {has_th_thao_tac}")
        print(f"- All 17 pharma tickers linked: {len(missing) == 0} (Missing: {missing})")
    
    return True

if __name__ == "__main__":
    verify_file("report/index.html")
    verify_file("report/bat-dong-san.html")
    verify_file("report/duoc-pham.html")
