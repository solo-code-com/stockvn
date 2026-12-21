# -*- coding: utf-8 -*-
"""
scripts/sync_portal_chrome.py
Đồng bộ hóa khung giao diện (Chrome: Sidebar 27 mục, Header, Ticker bar, Padding-top)
cho TOÀN BỘ các trang trong thư mục report/ (report/*.html, report/sectors/*.html, report/companies/*.html).

Đảm bảo tính nhất quán 100% giữa trang chủ, các trang ngành và các trang công ty con:
- Sidebar chuẩn 27 liên kết (Phân hệ thị trường, 20 nhóm ngành ICB, SSOT).
- Tự động nhận diện prefix ("" hoặc "../").
- Tự động kích hoạt trạng thái active đúng theo trang hoặc theo ngành của mã cổ phiếu.
- Đảm bảo header và ticker bar có left-56, main có padding-top: 104px !important.
- Loại bỏ triệt để các widget dummy (ping, thông báo, user profile).
"""

import os
import sys
import glob
import re
import csv

WORKSPACE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(WORKSPACE_DIR, "scripts"))
import portal_layout

REPORT_DIR = os.path.join(WORKSPACE_DIR, "report")
MARKET_DATA_PATH = os.path.join(WORKSPACE_DIR, "market_data", "market_all_sectors_1522.csv")

# Sector code to slug mapping
SECTOR_CODE_TO_SLUG = {
    "BANK": "bank",
    "REAL_ESTATE": "real-estate",
    "INDUSTRIAL_PARK": "industrial-park",
    "STEEL": "steel",
    "PHARMA": "pharma",
    "OIL_GAS": "oil-gas",
    "TECHNOLOGY": "technology",
    "RETAIL": "retail",
    "LOGISTICS": "logistics",
    "CONSTRUCTION": "construction",
    "BUILDING_MATERIALS": "building-materials",
    "FOOD_BEVERAGE": "food-beverage",
    "POWER_ENERGY": "power-energy",
    "CHEMICALS": "chemicals",
    "AGRICULTURE": "agriculture",
    "TEXTILES": "textiles",
    "FURNITURE": "furniture",
    "INSURANCE": "insurance",
    "WATER_ENV": "water-env",
    "OTHER": "other"
}

def load_symbol_sector_map():
    mapping = {}
    if os.path.exists(MARKET_DATA_PATH):
        with open(MARKET_DATA_PATH, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                sym = r.get("symbol", "").strip().upper()
                sec_code = r.get("sector_code", "").strip()
                slug = SECTOR_CODE_TO_SLUG.get(sec_code, "other")
                mapping[sym] = slug
    return mapping

def clean_dummy_widgets(html):
    """Xóa các widget dummy như ping, thông báo, profile nếu còn sót lại."""
    ping_pat = re.compile(
        r'<div class="flex items-center gap-space-xs"><div class="flex items-center gap-space-2xs px-space-xs py-1 bg-surface-container-low rounded-DEFAULT text-on-surface-variant"><span class="material-symbols-outlined text-label-md text-secondary">network_ping</span>.*?notifications.*?3</span></button></div>',
        re.DOTALL
    )
    profile_pat = re.compile(
        r'<div class="flex items-center gap-space-xs pl-space-xs"><img alt="Profile".*?Senior Portfolio Mgr</span></div><span class="material-symbols-outlined text-on-surface-variant text-label-md cursor-pointer hover:text-on-surface">expand_more</span></div>',
        re.DOTALL
    )
    html = ping_pat.sub('', html)
    html = profile_pat.sub('', html)
    return html

def fix_content_padding(html):
    """Đảm bảo thẻ <main> có style='padding-top: 104px !important;' để không bị che khuất."""
    def repl_main(m):
        tag = m.group(0)
        if "padding-top" not in tag:
            if 'style="' in tag:
                tag = tag.replace('style="', 'style="padding-top: 104px !important; ')
            else:
                tag = tag.replace('<main', '<main style="padding-top: 104px !important;"')
        return tag

    html = re.sub(r'<main\b[^>]*>', repl_main, html, count=1)
    return html

def sync_all_portal_pages(force_all=False):
    symbol_to_sector = load_symbol_sector_map()
    html_files = glob.glob(os.path.join(REPORT_DIR, "**", "*.html"), recursive=True)
    print(f"[SYNC] Quét {len(html_files)} tệp HTML trong report/...")

    updated_count = 0

    for fpath in html_files:
        rel_path = os.path.relpath(fpath, REPORT_DIR).replace("\\", "/")
        parts = rel_path.split("/")
        
        # Determine prefix and active ID
        if len(parts) == 1:
            prefix = ""
            base = parts[0].replace(".html", "")
            if base in ["index", "overview", "screener", "top-opportunities", "top-risks", "filings", "sectors", "ssot"]:
                active = base
            elif base == "bat-dong-san":
                active = "real-estate"
            elif base == "duoc-pham":
                active = "pharma"
            elif base in ["hpg-deepdive", "steel"]:
                active = "steel"
            elif base in ["idc-deepdive", "industrial-park"]:
                active = "industrial-park"
            elif base in ["mbb-deepdive", "bank"]:
                active = "bank"
            elif base in ["vhm-deepdive", "real-estate"]:
                active = "real-estate"
            else:
                active = base
        elif len(parts) == 2 and parts[0] == "sectors":
            prefix = "../"
            sec_slug = parts[1].replace(".html", "")
            active = sec_slug
        elif len(parts) == 2 and parts[0] == "companies":
            prefix = "../"
            sym = parts[1].replace(".html", "").upper()
            active = symbol_to_sector.get(sym, "sectors")
        else:
            prefix = "../" * (len(parts) - 1)
            active = parts[-1].replace(".html", "")

        with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        # Fast-path optimization: Skip files that already have canonical layout and padding
        if not force_all and "<!-- pn-layout:v1 -->" in content and "padding-top: 104px" in content and not ("network_ping" in content):
            continue

        # Step 1: Clean dummy widgets
        cleaned = clean_dummy_widgets(content)
        # Step 2: Fix padding-top
        cleaned = fix_content_padding(cleaned)
        # Step 3: Inject canonical sidebar chrome with force=True
        is_terminal = "pn-terminal" in cleaned or "deepdive" in rel_path
        synced = portal_layout.inject(cleaned, active=active, prefix=prefix, terminal=is_terminal, force=True)

        if synced != content:
            with open(fpath, "w", encoding="utf-8") as f:
                f.write(synced)
            updated_count += 1

    print(f"[SYNC HOÀN TẤT] Đã chuẩn hóa và đồng bộ khung giao diện cho {updated_count}/{len(html_files)} tệp HTML.")

if __name__ == "__main__":
    sync_all_portal_pages(force_all="--force" in sys.argv)
