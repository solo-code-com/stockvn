import os
import re
import glob

WORKSPACE_DIR = "/mnt/f/Project/stockvn"
REPORT_DIR = os.path.join(WORKSPACE_DIR, "report")
COMPANIES_DIR = os.path.join(REPORT_DIR, "companies")
DOWNLOADS_SSC = os.path.join(WORKSPACE_DIR, "downloads_ssc")

core_tickers = {
    'MBB', 'HPG', 'IDC', 'VHM', 'NVL', 'VCB', 'CTG', 'TCB', 'ACB', 'VPB',
    'HSG', 'NKG', 'VGS', 'KBC', 'BCM', 'SZC', 'KDH', 'NLG', 'PDR', 'DP3',
    'PMC', 'DCL', 'OPC', 'VCS', 'PTB', 'HT1'
}

# Quét danh sách file PDF theo mã
ticker_pdf_files = {}
if os.path.exists(DOWNLOADS_SSC):
    for fname in os.listdir(DOWNLOADS_SSC):
        if not fname.endswith('.pdf') and not fname.endswith('.pdf.pdf'):
            continue
        parts = fname.split('_')
        if not parts:
            continue
        sym = parts[0].upper()
        if sym not in ticker_pdf_files:
            ticker_pdf_files[sym] = []
        ticker_pdf_files[sym].append(fname)

def clean_filing_name(fname):
    name = re.sub(r'^[A-Z0-9]+_[0-9]+_', '', fname)
    name = re.sub(r'^[A-Z0-9]+__', '', name)
    name = re.sub(r'^[0-9]+_', '', name)
    name = re.sub(r' - [A-Z0-9]+ - ', ' - ', name)
    name = re.sub(r'\.(pdf|pdf\.pdf)$', '', name, flags=re.IGNORECASE)
    name = name.replace('_', ' ').strip()
    if not name or len(name) < 3:
        return 'Hồ sơ công bố thông tin điện tử UBCKNN'
    return name

# Map sàn cho từng mã
exchange_map = {
    'MBB': 'HOSE', 'HPG': 'HOSE', 'IDC': 'HNX', 'VHM': 'HOSE', 'NVL': 'HOSE',
    'VCB': 'HOSE', 'CTG': 'HOSE', 'TCB': 'HOSE', 'ACB': 'HOSE', 'VPB': 'HOSE',
    'HSG': 'HOSE', 'NKG': 'HOSE', 'VGS': 'HNX', 'KBC': 'HOSE', 'BCM': 'HOSE',
    'SZC': 'HOSE', 'KDH': 'HOSE', 'NLG': 'HOSE', 'PDR': 'HOSE', 'DP3': 'HNX',
    'PMC': 'HNX', 'DCL': 'HOSE', 'OPC': 'HOSE', 'VCS': 'HNX', 'PTB': 'HOSE', 'HT1': 'HOSE'
}

sector_map = {
    'MBB': ('BANK', 'Ngân hàng Thương mại'),
    'HPG': ('STEEL', 'Thép & Kim loại'),
    'IDC': ('INDUSTRIAL_PARK', 'Bất động sản Khu công nghiệp'),
    'VHM': ('REAL_ESTATE', 'Bất động sản Dân cư'),
    'NVL': ('REAL_ESTATE', 'Bất động sản Dân cư'),
    'VCB': ('BANK', 'Ngân hàng Thương mại'),
    'CTG': ('BANK', 'Ngân hàng Thương mại'),
    'TCB': ('BANK', 'Ngân hàng Thương mại'),
    'ACB': ('BANK', 'Ngân hàng Thương mại'),
    'VPB': ('BANK', 'Ngân hàng Thương mại'),
    'HSG': ('STEEL', 'Thép & Kim loại'),
    'NKG': ('STEEL', 'Thép & Kim loại'),
    'VGS': ('STEEL', 'Thép & Kim loại'),
    'KBC': ('INDUSTRIAL_PARK', 'Bất động sản Khu công nghiệp'),
    'BCM': ('INDUSTRIAL_PARK', 'Bất động sản Khu công nghiệp'),
    'SZC': ('INDUSTRIAL_PARK', 'Bất động sản Khu công nghiệp'),
    'KDH': ('REAL_ESTATE', 'Bất động sản Dân cư'),
    'NLG': ('REAL_ESTATE', 'Bất động sản Dân cư'),
    'PDR': ('REAL_ESTATE', 'Bất động sản Dân cư'),
    'DP3': ('PHARMA', 'Dược phẩm & Y tế'),
    'PMC': ('PHARMA', 'Dược phẩm & Y tế'),
    'DCL': ('PHARMA', 'Dược phẩm & Y tế'),
    'OPC': ('PHARMA', 'Dược phẩm & Y tế'),
    'VCS': ('BUILDING_MATERIALS', 'Vật liệu xây dựng'),
    'PTB': ('BUILDING_MATERIALS', 'Vật liệu xây dựng'),
    'HT1': ('BUILDING_MATERIALS', 'Xi măng & Vật liệu xây dựng')
}

updated_count = 0

for sym in sorted(core_tickers):
    file_path = os.path.join(COMPANIES_DIR, f"{sym}.html")
    if not os.path.exists(file_path):
        continue

    with open(file_path, "r", encoding="utf-8") as f:
        c = f.read()

    exch = exchange_map.get(sym, 'HOSE')
    ex_lower = exch.lower()
    sec_code, sec_name = sector_map.get(sym, ('OTHER', 'Doanh nghiệp Niêm yết'))

    if exch == 'HOSE':
        exchange_url = f"https://www.hsx.vn/Modules/Listed/Web/SymbolView/{sym}"
    elif exch in ['HNX', 'UPCOM']:
        exchange_url = f"https://hnx.vn/vi-vn/cophieu-etfs/chi-tiet-chung-khoan-{ex_lower}-{sym}.html"
    else:
        exchange_url = "https://congbothongtin.ssc.gov.vn"

    # Chuẩn hóa link điều hướng
    c = re.sub(r'href=[\"\'][^\"\']*output/valuation_registry\.csv[\"\']', 'href="../data/valuation_registry.csv"', c)
    c = re.sub(r'href=[\"\'][^\"\']*heatmap\.html[\"\']', 'href="../sectors.html"', c)
    c = re.sub(r'href=[\"\']index\.html[\"\']', 'href="../index.html"', c)
    c = re.sub(r'href=[\"\']top-opportunities\.html[\"\']', 'href="../top-opportunities.html"', c)
    c = re.sub(r'href=[\"\']sectors\.html[\"\']', 'href="../sectors.html"', c)
    c = re.sub(r'href=[\"\']screener\.html[\"\']', 'href="../screener.html"', c)
    c = re.sub(r'href=[\"\']filings\.html[\"\']', 'href="../filings.html"', c)
    c = c.replace('data-path="danh-muc-uy-thac" href="#"', 'data-path="danh-muc-uy-thac" href="../top-opportunities.html"')
    c = c.replace('data-path="canh-bao-rui-ro" href="#"', 'data-path="canh-bao-rui-ro" href="../screener.html"')
    c = c.replace('href="#"', 'href="../top-opportunities.html"')

    # Tạo bảng danh mục PDF
    pdf_list = ticker_pdf_files.get(sym, [])
    pdf_list_sorted = sorted(pdf_list, reverse=True)[:30]
    n_pdf = len(pdf_list)

    pdf_rows = []
    if pdf_list_sorted:
        for idx, pf in enumerate(pdf_list_sorted, 1):
            u = pf.upper()
            if 'KIEM_TOAN' in u or 'AUDITED' in u:
                doc_type_badge = '<span class="px-2 py-0.5 bg-amber-400/10 text-amber-300 font-mono text-[10px] rounded font-bold whitespace-nowrap">BCTC KIỂM TOÁN</span>'
            elif 'SOAT_XET' in u or 'BAN_NIEN' in u:
                doc_type_badge = '<span class="px-2 py-0.5 bg-secondary/10 text-secondary font-mono text-[10px] rounded font-bold whitespace-nowrap">BCTC SOÁT XÉT</span>'
            elif 'CAO_BACH' in u or 'CHAO_BAN' in u or 'PHAT_HANH' in u:
                doc_type_badge = '<span class="px-2 py-0.5 bg-primary/10 text-primary font-mono text-[10px] rounded font-bold whitespace-nowrap">BẢN CÁO BẠCH</span>'
            elif 'QUY' in u:
                doc_type_badge = '<span class="px-2 py-0.5 bg-surface-container-high text-on-surface font-mono text-[10px] rounded whitespace-nowrap">BCTC QUÝ</span>'
            else:
                doc_type_badge = '<span class="px-2 py-0.5 bg-surface-container text-on-surface-variant font-mono text-[10px] rounded whitespace-nowrap">CÔNG BỐ THÔNG TIN</span>'

            doc_title = clean_filing_name(pf)
            pdf_rows.append(f"""
<tr class="hover:bg-surface-container-high transition-colors text-xs border-b border-outline-variant/10">
  <td class="px-3 py-2 font-mono text-center text-on-surface-variant w-10">{idx}</td>
  <td class="px-3 py-2 text-on-surface font-medium break-all">
    <div class="flex flex-col gap-0.5">
      <span>{doc_title}</span>
      <span class="text-[10px] font-mono text-on-surface-variant/70">{pf}</span>
    </div>
  </td>
  <td class="px-3 py-2 text-center whitespace-nowrap">{doc_type_badge}</td>
  <td class="px-3 py-2 text-center whitespace-nowrap">
    <span class="text-xs text-on-surface-variant font-mono">UBCKNN / {exch}</span>
  </td>
  <td class="px-3 py-2 text-center whitespace-nowrap">
    <div class="flex items-center justify-center gap-1.5">
      <a href="https://s.cafef.vn/{ex_lower}/{sym}.chn#bctc" target="_blank" rel="noopener" class="px-2 py-0.5 bg-surface-container hover:bg-surface-container-highest text-secondary rounded text-[10px] font-mono" title="Xem BCTC & Cáo bạch online trên CafeF">CafeF</a>
      <a href="https://finance.vietstock.vn/{sym}/tai-chinh.htm" target="_blank" rel="noopener" class="px-2 py-0.5 bg-surface-container hover:bg-surface-container-highest text-primary rounded text-[10px] font-mono" title="Xem hồ sơ tài chính Vietstock">Vietstock</a>
    </div>
  </td>
</tr>""")
    else:
        pdf_rows.append(f"""
<tr>
  <td colspan="5" class="px-3 py-6 text-center text-on-surface-variant font-sans text-xs">
    <div class="flex flex-col items-center gap-2">
      <span>Hồ sơ PDF gốc của <strong>{sym}</strong> đang được lưu trữ tại cổng công bố thông tin UBCKNN.</span>
      <div class="flex items-center gap-2 mt-1">
        <a href="https://s.cafef.vn/{ex_lower}/{sym}.chn#bctc" target="_blank" rel="noopener" class="px-3 py-1 bg-surface-container hover:bg-surface-container-highest text-secondary rounded text-xs font-mono">Tra cứu trực tuyến trên CafeF</a>
        <a href="https://finance.vietstock.vn/{sym}/tai-chinh.htm" target="_blank" rel="noopener" class="px-3 py-1 bg-surface-container hover:bg-surface-container-highest text-primary rounded text-xs font-mono">Tra cứu trực tuyến trên Vietstock</a>
      </div>
    </div>
  </td>
</tr>""")

    pdf_rows_html = "\n".join(pdf_rows)

    disclosure_module = f"""
      <!-- OFFICIAL DISCLOSURE & LIVE FILINGS MODULE -->
      <div class="bg-surface-container-low p-6 rounded border border-outline-variant/30 flex flex-col gap-5 shadow-sm my-6">
        <div class="flex flex-wrap items-center justify-between gap-3 border-b border-outline-variant/30 pb-3">
          <div class="flex items-center gap-2">
            <span class="material-symbols-outlined text-secondary text-xl">folder_open</span>
            <h2 class="text-base font-bold text-on-surface">Cổng Tra Cứu Công Bố Thông Tin & Báo Cáo Tài Chính Trực Tuyến ({sym})</h2>
          </div>
          <div class="flex items-center gap-2 text-xs font-mono">
            <span class="text-on-surface-variant">Lưu trữ đối soát: <strong class="text-secondary">{n_pdf} văn bản</strong></span>
          </div>
        </div>

        <!-- QUICK ACCESS OFFICIAL PORTALS -->
        <div>
          <span class="text-xs font-bold text-on-surface-variant uppercase tracking-wider block mb-2 font-mono">Liên Kết Tra Cứu Trực Tuyến Chính Thức (1-Click Online Access)</span>
          <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <a href="https://congbothongtin.ssc.gov.vn" target="_blank" rel="noopener" class="p-3 bg-surface-container hover:bg-surface-container-high transition-colors rounded border border-outline-variant/30 flex items-center gap-3">
              <div class="w-8 h-8 rounded bg-primary/10 flex items-center justify-center text-primary font-bold">
                <span class="material-symbols-outlined text-lg">account_balance</span>
              </div>
              <div class="overflow-hidden">
                <span class="text-xs font-bold text-on-surface block truncate">Cổng UBCKNN</span>
                <span class="text-[10px] text-on-surface-variant truncate block">Cơ quan quản lý TTCK</span>
              </div>
            </a>

            <a href="https://s.cafef.vn/{ex_lower}/{sym}.chn#bctc" target="_blank" rel="noopener" class="p-3 bg-surface-container hover:bg-surface-container-high transition-colors rounded border border-outline-variant/30 flex items-center gap-3">
              <div class="w-8 h-8 rounded bg-secondary/10 flex items-center justify-center text-secondary font-bold">
                <span class="material-symbols-outlined text-lg">description</span>
              </div>
              <div class="overflow-hidden">
                <span class="text-xs font-bold text-on-surface block truncate">CafeF - BCTC & Cáo Bạch</span>
                <span class="text-[10px] text-on-surface-variant truncate block">Hồ sơ online {sym}</span>
              </div>
            </a>

            <a href="https://finance.vietstock.vn/{sym}/tai-chinh.htm" target="_blank" rel="noopener" class="p-3 bg-surface-container hover:bg-surface-container-high transition-colors rounded border border-outline-variant/30 flex items-center gap-3">
              <div class="w-8 h-8 rounded bg-amber-400/10 flex items-center justify-center text-amber-400 font-bold">
                <span class="material-symbols-outlined text-lg">analytics</span>
              </div>
              <div class="overflow-hidden">
                <span class="text-xs font-bold text-on-surface block truncate">Vietstock Finance</span>
                <span class="text-[10px] text-on-surface-variant truncate block">BCTC & Chỉ số tài chính</span>
              </div>
            </a>

            <a href="{exchange_url}" target="_blank" rel="noopener" class="p-3 bg-surface-container hover:bg-surface-container-high transition-colors rounded border border-outline-variant/30 flex items-center gap-3">
              <div class="w-8 h-8 rounded bg-surface-container-highest flex items-center justify-center text-on-surface font-bold">
                <span class="material-symbols-outlined text-lg">domain</span>
              </div>
              <div class="overflow-hidden">
                <span class="text-xs font-bold text-on-surface block truncate">Sở GDCK {exch}</span>
                <span class="text-[10px] text-on-surface-variant truncate block">Hồ sơ niêm yết chính thức</span>
              </div>
            </a>
          </div>
        </div>

        <!-- INTERNAL NAVIGATION CONTEXT -->
        <div class="flex flex-wrap items-center gap-3 py-2 px-3 bg-surface-container rounded border border-outline-variant/20 text-xs">
          <span class="text-on-surface-variant font-medium">Điều hướng hệ thống:</span>
          <a href="../filings.html?search={sym}" class="text-secondary hover:underline flex items-center gap-1 font-mono font-semibold">
            <span class="material-symbols-outlined text-[14px]">search</span>
            Tra cứu trong Kho 16.546 Hồ sơ BCTC
          </a>
          <span class="text-outline-variant/50">|</span>
          <a href="../sectors.html#sec-{sec_code}" class="text-primary hover:underline flex items-center gap-1 font-semibold">
            <span class="material-symbols-outlined text-[14px]">bar_chart</span>
            So sánh cùng ngành {sec_name}
          </a>
          <span class="text-outline-variant/50">|</span>
          <a href="../screener.html?sector={sec_code}" class="text-amber-400 hover:underline flex items-center gap-1 font-semibold">
            <span class="material-symbols-outlined text-[14px]">filter_list</span>
            Bộ lọc cổ phiếu ngành {sec_name}
          </a>
        </div>

        <!-- FILINGS TABLE -->
        <div>
          <span class="text-xs font-bold text-on-surface-variant uppercase tracking-wider block mb-2 font-mono">Danh Mục Văn Bản & Trạng Thái Đối Soát ({n_pdf} files)</span>
          <div class="overflow-x-auto rounded border border-outline-variant/20 max-h-[360px] overflow-y-auto">
            <table class="w-full text-left font-sans">
              <thead class="bg-surface-container text-on-surface-variant text-[10px] uppercase font-mono sticky top-0">
                <tr>
                  <th class="px-3 py-2 text-center w-10">STT</th>
                  <th class="px-3 py-2">Tên Tài Liệu & Văn Bản Công Bố</th>
                  <th class="px-3 py-2 text-center">Phân Loại Hồ Sơ</th>
                  <th class="px-3 py-2 text-center">Cơ Quan Tiếp Nhận</th>
                  <th class="px-3 py-2 text-center">Xem Trực Tuyến</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-outline-variant/10">
                {pdf_rows_html}
              </tbody>
            </table>
          </div>
        </div>
      </div>
"""

    # Nếu chưa có module này trong file, chèn vào trước <section id="disclaimer">
    if 'OFFICIAL DISCLOSURE & LIVE FILINGS MODULE' not in c:
        if '<section id="disclaimer"' in c:
            c = c.replace('<section id="disclaimer"', disclosure_module + '\n<section id="disclaimer"')
        elif '</main>' in c:
            c = c.replace('</main>', disclosure_module + '\n</main>')

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(c)
    updated_count += 1

print(f"[SUCCESS] Đã nâng cấp toàn diện và đồng bộ liên kết cho {updated_count} mã cốt lõi!")
