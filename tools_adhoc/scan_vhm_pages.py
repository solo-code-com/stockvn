# -*- coding: utf-8 -*-
import pymupdf
import pytesseract
from PIL import Image
import sys

if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
tessdata_dir = "F:/Project/stockvn/tessdata"

f = r"downloads_ssc\VHM_24032026_20260323 - VHM - BCTC HN Kiem toan nam 2025 + Giai trinh (Viet+Anh).pdf"
doc = pymupdf.open(f)
print(f"VHM total pages: {len(doc)}")

for p_idx in range(7, 16):
    p = doc[p_idx]
    pix = p.get_pixmap(dpi=150)
    img_path = f"tessdata/vhm_p{p_idx+1}.png"
    pix.save(img_path)
    txt = pytesseract.image_to_string(Image.open(img_path), lang='vie', config=f'--tessdata-dir {tessdata_dir}')
    lines = [l.strip() for l in txt.split('\n') if l.strip()][:3]
    header = " | ".join(lines)
    print(f"VHM Page {p_idx+1}: {header[:120]}")
