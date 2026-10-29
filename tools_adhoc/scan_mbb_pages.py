# -*- coding: utf-8 -*-
"""
Tìm kiếm các trang Báo cáo tài chính cốt lõi của MBB:
- Bảng cân đối kế toán
- Báo cáo kết quả kinh doanh
- Báo cáo lưu chuyển tiền tệ
- Thuyết minh nợ cho vay và phân loại nợ 5 nhóm
"""
import pymupdf
import pytesseract
import os
import sys

if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
tessdata_dir = "F:/Project/stockvn/tessdata"

pdf_path = r"downloads_ssc\MBB_06082026_20260806 - MBB - BCTC hop nhat soat xet ban nien 2026.pdf"
doc = pymupdf.open(pdf_path)

print(f"[+] Đang quét mục lục / tiêu đề 15 trang đầu MBB (Trang 1 -> 15)...")

from PIL import Image

for page_idx in range(5, 14):
    page = doc[page_idx]
    pix = page.get_pixmap(dpi=150)
    img_path = f"tessdata/mbb_p{page_idx+1}.png"
    pix.save(img_path)
    img = Image.open(img_path)
    txt = pytesseract.image_to_string(img, lang='vie', config=f'--tessdata-dir {tessdata_dir}')
    
    first_lines = [l.strip() for l in txt.split('\n') if l.strip()][:4]
    header = " | ".join(first_lines)
    print(f"Trang {page_idx+1}: {header[:120]}")
