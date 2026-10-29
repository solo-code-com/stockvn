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

# OCR kỹ lưỡng trang 14, 15, 16, 17 (Bảng cân đối & KQKD VHM 2025) ở 250 DPI
for p_num in [14, 15, 16, 17]:
    p = doc[p_num - 1]
    pix = p.get_pixmap(dpi=250)
    img_path = f"tessdata/vhm_detail_p{p_num}.png"
    pix.save(img_path)
    txt = pytesseract.image_to_string(Image.open(img_path), lang='vie', config=f'--tessdata-dir {tessdata_dir}')
    with open(f"tessdata/vhm_p{p_num}_ocr.txt", "w", encoding="utf-8") as out_f:
        out_f.write(txt)
    print(f"[OK] Đã OCR chi tiết VHM Trang {p_num}: {len(txt)} ký tự.")
