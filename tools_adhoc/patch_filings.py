import re

with open('report/filings.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Fix SSOT link
c = c.replace('href="../output/valuation_registry.csv"', 'href="data/valuation_registry.csv"')
c = c.replace('href="output/valuation_registry.csv"', 'href="data/valuation_registry.csv"')
c = c.replace('href="#"', 'href="top-opportunities.html"')

# Update Table Headers
old_thead = '''                <th class="px-4 py-3">Hồ Sơ Mẫu Đại Diện</th>
                <th class="px-4 py-3 text-center">Lệnh Tra Cứu CLI</th>'''

new_thead = '''                <th class="px-4 py-3">Hồ Sơ Minh Bạch & Văn Bản</th>
                <th class="px-4 py-3 text-center">Báo Cáo & Tra Cứu Trực Tuyến</th>'''

if old_thead in c:
    c = c.replace(old_thead, new_thead)
    print('Updated table headers.')

# Replace the row template inside renderFilingsTable
old_row_regex = re.compile(
    r'tbody\.innerHTML\s*=\s*pageItems\.map\(item\s*=>\s*\{[\s\S]*?return\s*`[\s\S]*?`\s*;\s*\}\)\.join\([\'\"]{2}\);',
    re.MULTILINE
)

new_row_func = """tbody.innerHTML = pageItems.map(item => {
        let docBadge = '';
        if (item.audit_files > 0) {
          docBadge = '<span class="px-1.5 py-0.5 bg-amber-400/10 text-amber-300 font-mono text-[9px] rounded font-bold mr-1 whitespace-nowrap">ĐÃ KIỂM TOÁN</span>';
        } else if (item.review_files > 0) {
          docBadge = '<span class="px-1.5 py-0.5 bg-secondary/10 text-secondary font-mono text-[9px] rounded font-bold mr-1 whitespace-nowrap">SOÁT XÉT</span>';
        }
        
        let sampleDocName = 'Hồ sơ công bố thông tin điện tử UBCKNN';
        if (item.sample_files && item.sample_files.length > 0) {
          sampleDocName = item.sample_files[0].replace(/^[A-Z0-9]+_[0-9]+_/, '').replace(/\\.pdf$/i, '').replace(/_/g, ' ');
          if (sampleDocName.length > 35) sampleDocName = sampleDocName.substring(0, 33) + '...';
        }

        const linkHtml = `<a href="companies/${item.symbol}.html" class="font-bold text-primary hover:underline flex items-center gap-1 font-mono text-xs">${item.symbol} <span class="material-symbols-outlined text-[11px]">open_in_new</span></a>`;
        const exLower = (item.exchange || 'hose').toLowerCase();

        return `
          <tr class="hover:bg-surface-container-high transition-colors">
            <td class="px-4 py-2.5 whitespace-nowrap">
              <div class="flex items-center gap-1.5">
                ${linkHtml}
                <span class="text-[9px] px-1 bg-surface-container text-on-surface-variant rounded font-mono">${item.exchange}</span>
              </div>
            </td>
            <td class="px-4 py-2.5">
              <span class="text-xs text-on-surface block truncate max-w-[200px]" title="${item.company_name}">${item.company_name}</span>
            </td>
            <td class="px-4 py-2.5 whitespace-nowrap">
              <span class="text-[11px] text-on-surface-variant">${item.sector_name}</span>
            </td>
            <td class="px-4 py-2.5 text-center whitespace-nowrap">
              <span class="px-2 py-0.5 bg-secondary/10 text-secondary rounded font-mono font-bold text-xs">${item.total_files}</span>
            </td>
            <td class="px-4 py-2.5 text-center whitespace-nowrap">
              <span class="font-mono text-xs text-amber-400 font-semibold">${item.audit_files || 0}</span>
            </td>
            <td class="px-4 py-2.5 text-center whitespace-nowrap">
              <span class="font-mono text-xs text-on-surface-variant">${item.review_files || 0}</span>
            </td>
            <td class="px-4 py-2.5 text-center whitespace-nowrap">
              <span class="font-mono text-xs text-on-surface-variant">${item.quarter_files || 0}</span>
            </td>
            <td class="px-4 py-2.5 text-center whitespace-nowrap">
              <span class="font-mono text-xs text-primary font-semibold">${item.prospectus_files || 0}</span>
            </td>
            <td class="px-4 py-2.5">
              <div class="flex items-center gap-1">
                ${docBadge}
                <span class="text-[11px] text-on-surface-variant truncate max-w-[200px]" title="${sampleDocName}">${sampleDocName}</span>
              </div>
            </td>
            <td class="px-4 py-2.5 text-center whitespace-nowrap">
              <div class="flex items-center justify-center gap-1.5">
                <a href="companies/${item.symbol}.html" class="px-2 py-1 bg-primary/20 text-primary hover:bg-primary hover:text-surface rounded text-[10px] font-bold transition-colors">Xem Báo Cáo</a>
                <a href="https://s.cafef.vn/${exLower}/${item.symbol}.chn#bctc" target="_blank" rel="noopener" class="px-1.5 py-1 bg-surface-container hover:bg-surface-container-highest text-secondary rounded text-[10px] font-mono" title="Xem BCTC & Cáo bạch online trên CafeF">CafeF</a>
                <a href="https://finance.vietstock.vn/${item.symbol}/tai-chinh.htm" target="_blank" rel="noopener" class="px-1.5 py-1 bg-surface-container hover:bg-surface-container-highest text-primary rounded text-[10px] font-mono" title="Xem hồ sơ tài chính Vietstock">Vietstock</a>
              </div>
            </td>
          </tr>
        `;
      }).join('');"""

if old_row_regex.search(c):
    c = old_row_regex.sub(new_row_func, c)
    print('Updated row rendering logic.')
else:
    print('Row regex not matched!')

# Add URL parameter handling
url_handling = """    // Auto-filter by URL parameters (e.g. ?search=HPG or ?sector=BANK)
    const urlParams = new URLSearchParams(window.location.search);
    const qSearch = urlParams.get('search');
    const qSector = urlParams.get('sector');
    if (qSearch) {
      const el = document.getElementById('filing-search');
      if (el) el.value = qSearch;
    }
    if (qSector) {
      const el = document.getElementById('filing-sector');
      if (el) el.value = qSector;
    }

    applyFilingFilters();"""

if 'applyFilingFilters();' in c:
    # replace the last applyFilingFilters() with url_handling
    c = c[:c.rfind('applyFilingFilters();')] + url_handling + c[c.rfind('applyFilingFilters();') + len('applyFilingFilters();'):]
    print('Added URL parameters auto-filtering.')

with open('report/filings.html', 'w', encoding='utf-8') as f:
    f.write(c)

print('report/filings.html patched successfully!')
