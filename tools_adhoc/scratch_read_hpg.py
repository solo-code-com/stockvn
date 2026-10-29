# -*- coding: utf-8 -*-
import sys, io, pypdf, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

pdf_path = 'downloads_ssc/HPG_28082026_20260828 - HPG - BCTC hop nhat soat xet 6 thang 2026 va giai trinh.pdf'
reader = pypdf.PdfReader(pdf_path)

print(f"=== READING: {pdf_path} ===")
for i in range(15):
    txt = reader.pages[i].extract_text() or ''
    for line in txt.split('\n')[:4]:
        if any(term in line.lower() for term in ['bảng cân đối', 'kết quả hoạt động', 'lưu chuyển', 'báo cáo của ban', 'báo cáo soát xét']):
            print(f"Page {i+1}: {line}")

# Print pages 5, 6, 7, 8, 9, 10
for p_idx in range(4, 12):
    txt = reader.pages[p_idx].extract_text() or ''
    print(f"\n--- PAGE {p_idx+1} ---")
    lines = txt.split('\n')
    for l in lines[:25]:
        print(l)
