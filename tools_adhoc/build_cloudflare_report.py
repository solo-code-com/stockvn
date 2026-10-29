# -*- coding: utf-8 -*-
import sys, io, os, json, shutil
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import pandas as pd

REPORT_DIR = "report"
os.makedirs(REPORT_DIR, exist_ok=True)

# 1. Đọc dữ liệu BĐS
bds_df = pd.read_csv('market_data/full_market_ecosystem_comparison.csv')
bds_records = bds_df.to_dict(orient='records')
bds_json = json.dumps(bds_records, ensure_ascii=False)

# 2. Đọc dữ liệu Dược phẩm
pharma_df = pd.read_csv('market_data/pharma_ecosystem_comparison.csv')
pharma_records = pharma_df.to_dict(orient='records')
pharma_json = json.dumps(pharma_records, ensure_ascii=False)

print(f"Loaded {len(bds_records)} BDS records and {len(pharma_records)} Pharma records.")

# Tạo headers cho Cloudflare Pages
headers_content = """/*
  X-Frame-Options: SAMEORIGIN
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Cache-Control: public, max-age=3600
"""
with open(os.path.join(REPORT_DIR, "_headers"), "w", encoding="utf-8") as f:
    f.write(headers_content)
print("Created _headers for Cloudflare Pages.")
