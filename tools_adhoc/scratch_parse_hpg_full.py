# -*- coding: utf-8 -*-
import sys, io, pypdf
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

pdf_path = 'downloads_ssc/HPG_28082026_20260828 - HPG - BCTC hop nhat soat xet 6 thang 2026 va giai trinh.pdf'
reader = pypdf.PdfReader(pdf_path)

for p_idx in range(8, 16):
    txt = reader.pages[p_idx].extract_text() or ''
    print(f"\n==================== PAGE {p_idx+1} ====================")
    for l in txt.split('\n'):
        print(l)
