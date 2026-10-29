# -*- coding: utf-8 -*-
import sys, io, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import pypdf

pdf_path = "downloads_ssc/NVL_29082026_20260829 - NVL - Bao cao tai chinh Hop nhat soat xet ban nien 2026 va giai trinh LNST.pdf"
reader = pypdf.PdfReader(pdf_path)
print(f"Total pages: {len(reader.pages)}")

# Extract first 15 pages (Balance Sheet, Income Statement, Cash Flows, Notes)
text_all = ""
for i in range(min(18, len(reader.pages))):
    p_text = reader.pages[i].extract_text() or ""
    print(f"--- PAGE {i+1} ---")
    lines = [line.strip() for line in p_text.split('\n') if line.strip()]
    for line in lines[:25]:
        print("  ", line)
