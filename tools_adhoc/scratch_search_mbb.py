# -*- coding: utf-8 -*-
import sys, io, pypdf
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

pdf_path = 'downloads_ssc/MBB_06082026_20260806 - MBB - BCTC hop nhat soat xet ban nien 2026.pdf'
reader = pypdf.PdfReader(pdf_path)
print(f"Total pages: {len(reader.pages)}")

for idx, page in enumerate(reader.pages[:20]):
    txt = page.extract_text() or ''
    first_line = txt.split('\n')[0] if txt else ''
    for kw in ['BẢNG CÂN ĐỐI KẾ TOÁN', 'BÁO CÁO KẾT QUẢ', 'LƯU CHUYỂN TIỀN TỆ', 'BALANCE SHEET', 'INCOME STATEMENT']:
        if kw.lower() in txt.lower():
            print(f"Page {idx+1}: matched '{kw}' -> First line: {first_line[:80]}")
