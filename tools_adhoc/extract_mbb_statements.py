# -*- coding: utf-8 -*-
"""
Trích xuất chi tiết nội dung trang 10, 11, 12, 13 BCTC MBB 6T/2026
"""
import pymupdf
import pytesseract
import sys
from PIL import Image

if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
tessdata_dir = "F:/Project/stockvn/tessdata"

pdf_path = r"downloads_ssc\MBB_06082026_20260806 - MBB - BCTC hop nhat soat xet ban nien 2026.pdf"
doc = pymupdf.open(pdf_path)

for p_num in [10, 11, 12, 13]:
    page = doc[p_num - 1]
    pix = page.get_pixmap(dpi=250)
    img_path = f"tessdata/mbb_detail_p{p_num}.png"
    pix.save(img_path)
    img = Image.open(img_path)
    txt = pytesseract.image_to_string(img, lang='vie', config=f'--tessdata-dir {tessdata_dir}')
    
    with open(f"tessdata/mbb_p{p_num}_ocr.txt", "w", encoding="utf-8") as f:
        f.write(txt)
    print(f"[OK] Đã xuất văn bản OCR trang {p_num}: {len(txt)} ký tự.")
