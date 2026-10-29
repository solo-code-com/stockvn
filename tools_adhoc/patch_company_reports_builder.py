import re

with open('scripts/build_all_company_reports.py', 'r', encoding='utf-8') as f:
    c = f.read()

# 1. Update the loop that builds pdf_rows
old_pdf_loop = re.compile(
    r'# Lấy danh sách file PDF thực tế của mã này[\s\S]*?pdf_rows_html = "\\n"\.join\(pdf_rows\)',
    re.MULTILINE
)

new_pdf_loop = """# Lấy danh sách file PDF thực tế của mã này
    pdf_list = ticker_pdf_files.get(sym, [])
    pdf_list_sorted = sorted(pdf_list, reverse=True)[:30] # Lấy tối đa 30 file gần nhất

    ex_lower = exch.lower() if exch else 'hose'
    if exch == 'HOSE':
        exchange_url = f"https://www.hsx.vn/Modules/Listed/Web/SymbolView/{sym}"
    elif exch in ['HNX', 'UPCOM']:
        exchange_url = f"https://hnx.vn/vi-vn/cophieu-etfs/chi-tiet-chung-khoan-{ex_lower}-{sym}.html"
    else:
        exchange_url = "https://congbothongtin.ssc.gov.vn"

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

            pdf_rows.append(f'''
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
      <a href="https://s.cafef.vn/{ex_lower}/{sym}.chn#bctc" target="_blank" rel="noopener" class="px-2 py-0.5 bg-surface-container hover:bg-surface-container-highest text-secondary rounded text-[10px] font-mono" title="Xem trên CafeF">CafeF</a>
      <a href="https://finance.vietstock.vn/{sym}/tai-chinh.htm" target="_blank" rel="noopener" class="px-2 py-0.5 bg-surface-container hover:bg-surface-container-highest text-primary rounded text-[10px] font-mono" title="Xem trên Vietstock">Vietstock</a>
    </div>
  </td>
</tr>
''')
    else:
        pdf_rows.append(f'''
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
</tr>
''')
    pdf_rows_html = "\\n".join(pdf_rows)"""

if old_pdf_loop.search(c):
    c = old_pdf_loop.sub(new_pdf_loop, c)
    print('Updated PDF loop logic.')
else:
    print('Failed to match old_pdf_loop!')

# 2. Update the HTML Module Disclosure in company page template
old_module_regex = re.compile(
    r'<!-- OFFICIAL DISCLOSURE & PDF FILINGS MODULE -->[\s\S]*?<!-- DISCLAIMER -->',
    re.MULTILINE
)

new_module_html = """<!-- OFFICIAL DISCLOSURE & LIVE FILINGS MODULE -->
      <div class="bg-surface-container-low p-6 rounded border border-outline-variant/30 flex flex-col gap-5 shadow-sm">
        <div class="flex flex-wrap items-center justify-between gap-3 border-b border-outline-variant/30 pb-3">
          <div class="flex items-center gap-2">
            <span class="material-symbols-outlined text-secondary text-xl">folder_open</span>
            <h2 class="text-base font-bold text-on-surface">Cổng Tra Cứu Công Bố Thông Tin & Báo Cáo Tài Chính Trực Tuyến</h2>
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
          <span class="text-xs font-bold text-on-surface-variant uppercase tracking-wider block mb-2 font-mono">Danh Mục Văn Bản & Trạng Thái Đối Soát</span>
          <div class="overflow-x-auto rounded border border-outline-variant/20 max-h-[420px] overflow-y-auto">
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

      <!-- DISCLAIMER -->"""

if old_module_regex.search(c):
    c = old_module_regex.sub(new_module_html, c)
    print('Updated Module Disclosure HTML template.')
else:
    print('Failed to match old_module_regex!')

with open('scripts/build_all_company_reports.py', 'w', encoding='utf-8') as f:
    f.write(c)

print('build_all_company_reports.py patched successfully!')
