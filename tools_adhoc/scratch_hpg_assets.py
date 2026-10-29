# -*- coding: utf-8 -*-
import sys, io, pypdf
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

pdf_path = 'downloads_ssc/HPG_28082026_20260828 - HPG - BCTC hop nhat soat xet 6 thang 2026 va giai trinh.pdf'
reader = pypdf.PdfReader(pdf_path)

print("=== PAGE 9 DETAILS ===")
lines_p9 = reader.pages[8].extract_text().split('\n')
for l in lines_p9:
    print(l)

print("\n=== PAGE 10 DETAILS ===")
lines_p10 = reader.pages[9].extract_text().split('\n')
for l in lines_p10:
    print(l)
