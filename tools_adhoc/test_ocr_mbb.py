# -*- coding: utf-8 -*-
import fitz
import pytesseract
import os
import sys
import io

if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
tessdata_dir = r"F:\Project\stockvn\tessdata"

pdf_path = r"downloads_ssc\MBB_06082026_20260806 - MBB - BCTC hop nhat soat xet ban nien 2026.pdf"
doc = fitz.open(pdf_path)
print(f"[OK] Mở thành công MBB 6T/2026: {len(doc)} trang.")

# Thử trích xuất trang 6 (Bảng cân đối kế toán)
page = doc[5]
pix = page.get_pixmap(dpi=200)
img_path = r"F:\Project\stockvn\tessdata\test_mbb_p6.png"
pix.save(img_path)

from PIL import Image
img = Image.open(img_path)
text = pytesseract.image_to_string(img, lang='vie', config='--tessdata-dir F:/Project/stockvn/tessdata')

print("="*60)
print("[OK] KẾT QUẢ OCR THỬ NGHIỆM TRANG 6 MBB BẰNG TESSERACT:")
print("="*60)
print(text[:600])
print("="*60)
