#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script phân tích dữ liệu tài chính của Hệ sinh thái Bất động sản và các ngành phụ trợ:
- Bất động sản (NVL, BCM, IDC, CII, HQC, DRH, SZC)
- Sắt Thép (HPG, DTL, POM, TVN)
- Xi măng (BTS)
- Nội thất & Vật liệu hoàn thiện (ACG, GDT, PTB)
"""

import os
import sys
import io
import re
import json

sys.path.insert(0, '/home/giangvt/.local/lib/python3.12/site-packages')
import pypdf

# UTF-8 stdout
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace', line_buffering=True)

TARGET_FILES = {
    # 1. Bất động sản
    "NVL": {
        "sector": "Bất động sản (Nhà ở & Nghỉ dưỡng)",
        "file": "downloads_ssc/NVL_14102026_20260919__NVL__Ban_cao_bach_chao_ban_co_phieu_ra_cong_chung_VN.pdf",
        "type": "PROSPECTUS"
    },
    "NVL_Q1": {
        "sector": "Bất động sản (Nhà ở & Nghỉ dưỡng)",
        "file": "downloads_ssc/NVL_30042026_20260429 - NVL - BCTC hop nhat 1Q2026 & Giai trinh LNST.pdf",
        "type": "FS"
    },
    "BCM": {
        "sector": "Bất động sản (Công nghiệp & Đô thị)",
        "file": "downloads_ssc/BCM_29082026_20260829 - BCM - BAO CAO TAI CHINH SOAT XET BAN NIEN 2026.pdf",
        "type": "FS"
    },
    "IDC": {
        "sector": "Bất động sản (Khu công nghiệp & Hạ tầng)",
        "file": "downloads_ssc/IDC_26012026_000000015783033_EN_FinancialStatementshn_Q4_2025.pdf",
        "type": "FS"
    },
    "CII": {
        "sector": "Bất động sản & Hạ tầng BOT",
        "file": "downloads_ssc/CII_30012026_20260130 - CII - Bao cao tai chinh hop nhat Q4.2025.pdf",
        "type": "FS"
    },
    "HQC": {
        "sector": "Bất động sản (Nhà ở xã hội)",
        "file": "downloads_ssc/HQC_30072026_20260730 - HQC - Bao cao tai chinh Hop nhat Quy 2.2026.pdf",
        "type": "FS"
    },
    # 2. Sắt thép
    "HPG": {
        "sector": "Sắt thép & Kim loại công nghiệp",
        "file": "downloads_ssc/HPG_28082026_20260828 - HPG - BCTC hop nhat soat xet 6 thang 2026 va giai trinh.pdf",
        "type": "FS"
    },
    "DTL": {
        "sector": "Sắt thép & Tôn mạ",
        "file": "downloads_ssc/DTL_03092026_20260903 - DTL - BCTC KIEM TOAN HOP NHAT 6 THANG DAU NAM 2026.pdf",
        "type": "FS"
    },
    "POM": {
        "sector": "Sắt thép xây dựng",
        "file": "downloads_ssc/POM_09062025_000000015045620_POMINA_BCTC_HOP_NHAT_QUY_1_2025.pdf",
        "type": "FS"
    },
    # 3. Xi măng
    "BTS": {
        "sector": "Xi măng & Vật liệu thô",
        "file": "downloads_ssc/BTS_20012026_000000015758556_EN_FinancialStatements_Q4_2025.pdf",
        "type": "FS"
    },
    # 4. Nội thất & Hoàn thiện
    "ACG": {
        "sector": "Gỗ & Vật liệu nội thất công nghiệp",
        "file": "downloads_ssc/ACG_29072026_20260729 - ACG - Bao cao tai chinh hop nhat Q2.2026.pdf SIGNED.pdf",
        "type": "FS"
    },
    "GDT": {
        "sector": "Gỗ & Đồ gia dụng nội thất xuất khẩu",
        "file": "downloads_ssc/GDT_30042025_20250430 - GDT - BCTC Q1.25 HN (TV) (Signed) Final.pdf",
        "type": "FS"
    }
}

def clean_num(s):
    if not s: return 0.0
    s = s.replace('.', '').replace(',', '.').replace('(', '-').replace(')', '').strip()
    try:
        return float(s)
    except:
        return 0.0

def analyze_company_fs(sym, info):
    path = info["file"]
    if not os.path.exists(path):
        return None
    print(f"[*] Phân tích {sym}: {os.path.basename(path)}")
    reader = pypdf.PdfReader(path)
    total_pages = len(reader.pages)
    
    data = {
        "symbol": sym,
        "sector": info["sector"],
        "file": os.path.basename(path),
        "total_pages": total_pages,
        "total_assets": None,
        "total_equity": None,
        "total_liabilities": None,
        "short_debt": None,
        "long_debt": None,
        "revenue": None,
        "gross_profit": None,
        "net_profit": None
    }
    
    # Text scanning for balance sheet and income statement
    for p_idx in range(min(25, total_pages)):
        page_text = reader.pages[p_idx].extract_text() or ""
        lines = page_text.split('\n')
        
        for l in lines:
            l_str = l.strip()
            # Look for standard VAS code matching or text matching
            # Mã số 270 hoặc 280: Tổng cộng tài sản
            m_ta = re.search(r'(?:TỔNG CỘNG TÀI SẢN|TỔNG TÀI SẢN|Tổng tài sản|TOTAL ASSETS).*?([0-9\.\,]{8,})', l_str, re.IGNORECASE)
            if not m_ta:
                m_ta = re.search(r'^(?:270|280)\s+([0-9\.\,]{8,})', l_str)
            if m_ta and not data["total_assets"]:
                data["total_assets"] = clean_num(m_ta.group(1))

            # Mã số 400: Vốn chủ sở hữu
            m_eq = re.search(r'(?:VỐN CHỦ SỞ HỮU|Vốn chủ sở hữu|TOTAL EQUITY|EQUITY).*?([0-9\.\,]{8,})', l_str, re.IGNORECASE)
            if not m_eq:
                m_eq = re.search(r'^400\s+.*?([0-9\.\,]{8,})', l_str)
            if m_eq and not data["total_equity"]:
                data["total_equity"] = clean_num(m_eq.group(1))

            # Mã số 300: Nợ phải trả
            m_liab = re.search(r'(?:NỢ PHẢI TRẢ|Nợ phải trả|LIABILITIES).*?([0-9\.\,]{8,})', l_str, re.IGNORECASE)
            if not m_liab:
                m_liab = re.search(r'^300\s+.*?([0-9\.\,]{8,})', l_str)
            if m_liab and not data["total_liabilities"]:
                data["total_liabilities"] = clean_num(m_liab.group(1))

            # Mã số 10: Doanh thu thuần
            m_rev = re.search(r'(?:Doanh thu thuần|DOANH THU THUẦN|Net revenue).*?([0-9\.\,]{8,})', l_str, re.IGNORECASE)
            if not m_rev:
                m_rev = re.search(r'^10\s+.*?([0-9\.\,]{8,})', l_str)
            if m_rev and not data["revenue"]:
                data["revenue"] = clean_num(m_rev.group(1))

            # Mã số 20: Lợi nhuận gộp
            m_gp = re.search(r'(?:Lợi nhuận gộp|LỢI NHUẬN GỘP|Gross profit).*?([0-9\.\,]{8,})', l_str, re.IGNORECASE)
            if not m_gp:
                m_gp = re.search(r'^20\s+.*?([0-9\.\,]{8,})', l_str)
            if m_gp and not data["gross_profit"]:
                data["gross_profit"] = clean_num(m_gp.group(1))

            # Mã số 60: Lợi nhuận sau thuế
            m_np = re.search(r'(?:Lợi nhuận sau thuế|LỢI NHUẬN SAU THUẾ|Net profit after tax).*?([0-9\.\,]{7,})', l_str, re.IGNORECASE)
            if not m_np:
                m_np = re.search(r'^60\s+.*?([0-9\.\,]{7,})', l_str)
            if m_np and not data["net_profit"]:
                data["net_profit"] = clean_num(m_np.group(1))

    return data

results = []
for sym, info in TARGET_FILES.items():
    res = analyze_company_fs(sym, info)
    if res:
        results.append(res)

print("\n" + "=" * 70)
print("KẾT QUẢ TRÍCH XUẤT BAN ĐẦU:")
for r in results:
    ta = f"{r['total_assets']/1e9:,.1f} tỷ" if r['total_assets'] else "N/A"
    eq = f"{r['total_equity']/1e9:,.1f} tỷ" if r['total_equity'] else "N/A"
    liab = f"{r['total_liabilities']/1e9:,.1f} tỷ" if r['total_liabilities'] else "N/A"
    rev = f"{r['revenue']/1e9:,.1f} tỷ" if r['revenue'] else "N/A"
    np = f"{r['net_profit']/1e9:,.1f} tỷ" if r['net_profit'] else "N/A"
    print(f"[{r['symbol']}] Sector: {r['sector']}")
    print(f"    Tài sản: {ta} | Nợ: {liab} | VCSH: {eq} | DT: {rev} | LNST: {np}")

with open("scratch_sector_extracted.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
