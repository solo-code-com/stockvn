# -*- coding: utf-8 -*-
"""
Tìm kiếm thuyết minh về:
- Phân loại nợ 5 nhóm (Thuyết minh 9 hoặc 10)
- Tiền gửi khách hàng (Thuyết minh 20) để lấy CASA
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

print(f"[+] Tìm kiếm trang thuyết minh phân loại nợ và tiền gửi...")

# Quét nhanh trang 35 đến 60
found_pages = {}
for p_idx in range(30, 65):
    page = doc[p_idx]
    pix = page.get_pixmap(dpi=150)
    img_path = f"tessdata/temp_mbb_p{p_idx+1}.png"
    pix.save(img_path)
    img = Image.open(img_path)
    txt = pytesseract.image_to_string(img, lang='vie', config=f'--tessdata-dir {tessdata_dir}')
    
    txt_lower = txt.lower()
    if "nợ đủ tiêu chuẩn" in txt_lower or "nợ cần chú ý" in txt_lower or "phân tích chất lượng nợ" in txt_lower or "nhóm 1" in txt_lower:
        found_pages['debt_classification'] = p_idx + 1
        with open(f"tessdata/mbb_debt_p{p_idx+1}.txt", "w", encoding="utf-8") as f:
            f.write(txt)
        print(f"[*] TÌM THẤY TRANG PHÂN LOẠI NỢ: Trang {p_idx+1}")
        
    if "tiền gửi không kỳ hạn" in txt_lower and "tiền gửi có kỳ hạn" in txt_lower:
        found_pages['casa'] = p_idx + 1
        with open(f"tessdata/mbb_casa_p{p_idx+1}.txt", "w", encoding="utf-8") as f:
            f.write(txt)
        print(f"[*] TÌM THẤY TRANG CASA: Trang {p_idx+1}")

print(f"[Xong] Kết quả tìm kiếm: {found_pages}")
