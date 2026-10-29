# -*- coding: utf-8 -*-
import sys, io, pypdf
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

pdf_path = 'downloads_ssc/HPG_28082026_20260828 - HPG - BCTC hop nhat soat xet 6 thang 2026 va giai trinh.pdf'
reader = pypdf.PdfReader(pdf_path)

print("=== BALANCE SHEET ASSETS (P9-10) ===")
print(reader.pages[8].extract_text())
print(reader.pages[9].extract_text())

print("\n=== BALANCE SHEET LIABILITIES & EQUITY (P10-11) ===")
print(reader.pages[10].extract_text())

print("\n=== INCOME STATEMENT (P11-12) ===")
print(reader.pages[11].extract_text())
print(reader.pages[12].extract_text())
