# -*- coding: utf-8 -*-
"""Patch build_comprehensive_market.py with Data Readiness Matrix & Interactive Sorting."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "scripts/build_comprehensive_market.py"

with open(TARGET, "r", encoding="utf-8") as f:
    text = f.read()

start_marker = '# ==============================================================================\n# BƯỚC 3: XÂY DỰNG TRANG KHO CÁO BẠCH & BCTC (report/filings.html)'
end_marker = 'filings_page_html = clean_compliance_terms(filings_page_html)'

start_idx = text.find(start_marker)
end_idx = text.find(end_marker)

if start_idx == -1 or end_idx == -1:
    print("Error: markers not found")
    exit(1)

new_filings_section = '''# ==============================================================================
# BƯỚC 3: XÂY DỰNG TRANG KHO CÁO BẠCH & BCTC (report/filings.html)
# MA TRẬN KIỂM ĐỊNH DỮ LIỆU ĐỦ / THIẾU / YẾU & SẮP XẾP TƯƠNG TÁC
# ==============================================================================
print("Đang biên dịch report/filings.html (Kho 16.546 File & Ma Trận Kiểm Định 1.522 Mã)...")

filings_page_html = f"""<!DOCTYPE html>
<html class="dark" lang="vi">
<head>
  <meta charset="utf-8"/>
  <meta content="width=device-width, initial-scale=1.0" name="viewport"/>
  <meta name="vfi-as-of" content="2026-10-28"/>
  <title>Kho BCTC & Cáo Bạch (16.546 File) — Ma Trận Kiểm Định 1.522 Mã | StockVN Analytics</title>
  <meta name="description" content="Trung tâm lưu trữ, kiểm định và đối soát mức độ sẵn sàng dữ liệu tài chính của 1.522 doanh nghiệp niêm yết: Ma trận check nhanh BCTC Kiểm toán, BCTC Quý, Soát xét bán niên, Cáo bạch phát hành và Model SSOT."/>
  
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet"/>
  <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200" rel="stylesheet"/>
  
  <script src="assets/tailwind.js"></script>
  <script>
    tailwind.config = {{
      darkMode: "class",
      theme: {{
        extend: {{
          colors: {{
            surface: '#10141a',
            'surface-container-lowest': '#0a0e14',
            'surface-container-low': '#181c22',
            'surface-container': '#1c2026',
            'surface-container-high': '#262a31',
            'surface-container-highest': '#31353c',
            'on-surface': '#dfe2eb',
            'on-surface-variant': '#bbcabf',
            primary: '#4edea3',
            secondary: '#7bd0ff',
            error: '#ffb4ab',
            'outline-variant': '#3c4a42'
          }},
          fontFamily: {{
            sans: ['Inter', 'sans-serif'],
            mono: ['JetBrains Mono', 'monospace']
          }}
        }}
      }}
    }};
  </script>
  <style>
    body {{ overscroll-behavior: none; }}
    ::-webkit-scrollbar {{ width: 6px; height: 6px; }}
    ::-webkit-scrollbar-thumb {{ background: #31353c; border-radius: 3px; }}
    .th-sort {{ cursor: pointer; user-select: none; transition: color 0.15s ease; }}
    .th-sort:hover {{ color: #7bd0ff; }}
  </style>
</head>

<body class="bg-surface font-sans text-on-surface antialiased">

  <!-- MAIN WRAPPER (portal_layout will inject standard sidebar) -->
  <div class="pl-56">
    <!-- TOP HEADER -->
    <header class="fixed top-0 left-56 right-0 h-14 bg-surface-container-lowest z-40 shadow-[0_1px_8px_rgba(0,0,0,0.4)] flex items-center justify-between px-6">
      <div class="flex items-center gap-4">
        <div class="flex items-center gap-2">
          <span class="font-bold text-sm tracking-tight">StockVN Analytics</span>
          <span class="text-[10px] px-2 py-0.5 bg-surface-container-high text-secondary rounded font-mono font-semibold">DATA AUDIT & FILINGS MATRIX</span>
        </div>
      </div>
      <div class="flex items-center gap-3 text-xs">
        <span class="text-on-surface-variant">Kho hồ sơ: <strong class="text-secondary font-mono">16.546 File PDF (134 GB)</strong></span>
        <span class="px-2.5 py-1 bg-surface-container-high text-primary rounded font-mono font-bold">1.522 Doanh Nghiệp</span>
      </div>
    </header>

    <!-- MAIN BODY -->
    <main class="pt-20 p-6 flex flex-col gap-5 max-w-7xl mx-auto">
      
      <!-- HERO BANNER & MA TRẬN THỐNG KÊ SẴN SÀNG -->
      <div class="bg-surface-container-low p-6 rounded shadow-md border border-outline-variant/30 flex flex-col gap-5">
        <div>
          <div class="flex items-center gap-2 mb-2">
            <span class="text-xs px-2 py-0.5 bg-secondary/10 text-secondary rounded font-mono font-bold">MA TRẬN KIỂM ĐỊNH DỮ LIỆU & BÁO CÁO TÀI CHÍNH</span>
            <span class="text-xs text-on-surface-variant">Phủ 1.522 Mã Cổ Phiếu · 16.546 File PDF</span>
          </div>
          <h1 class="text-2xl font-bold tracking-tight text-on-surface">Trung Tâm Kiểm Định Dữ Liệu BCTC & Hồ Sơ Pháp Lý UBCKNN</h1>
          <p class="text-xs text-on-surface-variant mt-2 max-w-3xl leading-relaxed">
            Ma trận đối soát định chế phân loại tự động 1.522 doanh nghiệp: Đánh giá nhanh tình trạng đủ/thiếu dữ liệu BCTC kiểm toán, soát xét bán niên, BCTC các quý, bản cáo bạch chào bán và mô hình định giá SSOT. Bấm vào bất kỳ tiêu đề cột nào để sắp xếp thứ tự xuôi/ngược.
          </p>
        </div>

        <!-- KPI 5 TILE STRIP: TỔNG HỢP MỨC ĐỘ SẴN SÀNG DỮ LIỆU -->
        <div class="grid grid-cols-2 md:grid-cols-5 gap-3 pt-2">
          <div class="bg-surface-container p-3 rounded border border-outline-variant/20">
            <span class="text-[10px] text-on-surface-variant uppercase font-semibold block">TỔNG HỒ SƠ LƯU TRỮ</span>
            <span class="text-xl font-bold font-mono text-secondary mt-1 block">16.546 File</span>
            <span class="text-[10px] text-on-surface-variant/70">1.522 Mã CP · 134 GB</span>
          </div>
          <div class="bg-surface-container p-3 rounded border border-emerald-500/30">
            <span class="text-[10px] text-emerald-400 uppercase font-semibold block">ĐỦ DỮ LIỆU (READY)</span>
            <span class="text-xl font-bold font-mono text-emerald-400 mt-1 block">303 Mã</span>
            <span class="text-[10px] text-on-surface-variant/70">Kiểm toán + Quý + Soát xét + Model</span>
          </div>
          <div class="bg-surface-container p-3 rounded border border-sky-500/30">
            <span class="text-[10px] text-sky-400 uppercase font-semibold block">DỮ LIỆU KHÁ</span>
            <span class="text-xl font-bold font-mono text-sky-400 mt-1 block">527 Mã</span>
            <span class="text-[10px] text-on-surface-variant/70">Đầy đủ BCTC Kiểm toán năm & Quý</span>
          </div>
          <div class="bg-surface-container p-3 rounded border border-amber-500/30">
            <span class="text-[10px] text-amber-400 uppercase font-semibold block">THIẾU KIỂM TOÁN / SƠ SÀI</span>
            <span class="text-xl font-bold font-mono text-amber-400 mt-1 block">675 Mã</span>
            <span class="text-[10px] text-on-surface-variant/70">270 Trung bình + 405 Yếu</span>
          </div>
          <div class="bg-surface-container p-3 rounded border border-rose-500/30">
            <span class="text-[10px] text-rose-400 uppercase font-semibold block">RỖNG (CHƯA CÓ FILE)</span>
            <span class="text-xl font-bold font-mono text-rose-400 mt-1 block">17 Mã</span>
            <span class="text-[10px] text-on-surface-variant/70">0 tài liệu trong kho PDF</span>
          </div>
        </div>
      </div>

      <!-- FILTER CONTROLS PANEL -->
      <div class="bg-surface-container-low p-4 rounded shadow-md border border-outline-variant/30 flex flex-col md:flex-row items-center justify-between gap-4">
        <div class="flex flex-wrap items-center gap-3 w-full md:w-auto">
          <!-- Search Input -->
          <div class="relative min-w-[220px]">
            <input id="filing-search" type="text" placeholder="Tìm Mã CK hoặc Tên công ty..." class="w-full bg-surface-container border border-outline-variant/40 rounded px-3 py-1.5 text-xs text-on-surface placeholder:text-on-surface-variant/50 focus:outline-none focus:border-secondary"/>
            <span class="material-symbols-outlined absolute right-2.5 top-1.5 text-sm text-on-surface-variant">search</span>
          </div>

          <!-- Sector Dropdown -->
          <select id="filing-sector" class="bg-surface-container border border-outline-variant/40 rounded px-3 py-1.5 text-xs text-on-surface focus:outline-none focus:border-secondary cursor-pointer">
            <option value="ALL">Tất cả 20 Ngành ICB</option>
            <option value="BANK">Ngân hàng Thương mại</option>
            <option value="REAL_ESTATE">BĐS Dân cư & Nghỉ dưỡng</option>
            <option value="INDUSTRIAL_PARK">BĐS Khu công nghiệp</option>
            <option value="STEEL">Thép & Kim loại</option>
            <option value="PHARMA">Dược phẩm & Y tế</option>
            <option value="OIL_GAS">Dầu khí & Năng lượng</option>
            <option value="POWER_ENERGY">Điện lực & Năng lượng tái tạo</option>
            <option value="WATER_ENV">Tiện ích Nước & Môi trường</option>
            <option value="CHEMICALS">Hóa chất & Cao su</option>
            <option value="AGRICULTURE">Nông nghiệp & Thủy sản</option>
            <option value="FOOD_BEVERAGE">Thực phẩm & Đồ uống</option>
            <option value="TECHNOLOGY">Công nghệ & Viễn thông</option>
            <option value="RETAIL">Bán lẻ & Tiêu dùng</option>
            <option value="LOGISTICS">Vận tải & Logistics</option>
            <option value="BUILDING_MATERIALS">Xi măng & Vật liệu XD</option>
            <option value="FURNITURE">Gỗ & Nội thất</option>
            <option value="TEXTILES">Dệt may & Da giày</option>
            <option value="CONSTRUCTION">Xây dựng & Hạ tầng</option>
            <option value="INSURANCE">Bảo hiểm</option>
            <option value="OTHER">Dịch vụ & Đa ngành khác</option>
          </select>

          <!-- Readiness Level Dropdown -->
          <select id="filing-readiness" class="bg-surface-container border border-outline-variant/40 rounded px-3 py-1.5 text-xs text-on-surface focus:outline-none focus:border-secondary cursor-pointer">
            <option value="ALL">Tất cả mức độ sẵn sàng (1.522 mã)</option>
            <option value="READY">🟢 Đủ dữ liệu toàn diện (303 mã)</option>
            <option value="GOOD">🔵 Khá - Có Kiểm toán & Quý (527 mã)</option>
            <option value="MEDIUM">🟡 Trung bình - Thiếu Kiểm toán (270 mã)</option>
            <option value="WEAK">🟠 Yếu / Dữ liệu sơ sài (405 mã)</option>
            <option value="EMPTY">🔴 Rỗng - Chưa có file nào (17 mã)</option>
          </select>

          <!-- Data Gap Filter Dropdown -->
          <select id="filing-gap" class="bg-surface-container border border-outline-variant/40 rounded px-3 py-1.5 text-xs text-on-surface focus:outline-none focus:border-secondary cursor-pointer">
            <option value="ALL">Tất cả điều kiện dữ liệu thiếu</option>
            <option value="GAP_AUDIT">⚠️ Lọc công ty THIẾU KIỂM TOÁN NĂM</option>
            <option value="GAP_QUARTER">⚠️ Lọc công ty THIẾU BCTC QUÝ</option>
            <option value="GAP_REVIEW">⚠️ Lọc công ty THIẾU SOÁT XÉT BÁN NIÊN</option>
            <option value="GAP_PROSPECTUS">⚠️ Lọc công ty THIẾU BẢN CÁO BẠCH</option>
            <option value="GAP_MODEL">⚠️ Lọc công ty CHƯA CÓ MODEL SSOT</option>
            <option value="GAP_MARKET">⚠️ Lọc công ty MẤT THANH KHOẢN</option>
          </select>
        </div>

        <div class="text-xs text-on-surface-variant font-mono whitespace-nowrap">
          Đang lọc: <strong id="filing-count" class="text-secondary">1.522</strong> / 1.522 doanh nghiệp
        </div>
      </div>

      <!-- MA TRẬN DỮ LIỆU & FILINGS TABLE -->
      <div class="bg-surface-container-low rounded shadow-md border border-outline-variant/30 overflow-hidden">
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs font-sans border-collapse">
            <thead class="bg-surface-container text-on-surface-variant text-[10px] uppercase font-mono border-b border-outline-variant/30 select-none">
              <tr>
                <th class="px-3 py-3 th-sort whitespace-nowrap" onclick="setFilingSort('symbol')">Mã CP <span id="f-sort-symbol" class="text-secondary">↕</span></th>
                <th class="px-3 py-3 th-sort whitespace-nowrap" onclick="setFilingSort('company_name')">Tên Doanh Nghiệp <span id="f-sort-company_name" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 th-sort whitespace-nowrap" onclick="setFilingSort('sector_name')">Ngành ICB <span id="f-sort-sector_name" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-center th-sort whitespace-nowrap" onclick="setFilingSort('score')">Đánh Giá Sẵn Sàng <span id="f-sort-score" class="text-secondary font-bold">▼</span></th>
                <th class="px-3 py-3 text-center whitespace-nowrap">Ma Trận Checklist (KT | SX | Q | CB | SSOT)</th>
                <th class="px-3 py-3 text-center th-sort whitespace-nowrap" onclick="setFilingSort('total_files')">Tổng File <span id="f-sort-total_files" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-center th-sort whitespace-nowrap" onclick="setFilingSort('audit_files')">Kiểm Toán <span id="f-sort-audit_files" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-center th-sort whitespace-nowrap" onclick="setFilingSort('review_files')">Soát Xét <span id="f-sort-review_files" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-center th-sort whitespace-nowrap" onclick="setFilingSort('quarter_files')">BCTC Quý <span id="f-sort-quarter_files" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3 text-center th-sort whitespace-nowrap" onclick="setFilingSort('prospectus_files')">Cáo Bạch <span id="f-sort-prospectus_files" class="text-on-surface-variant/40">↕</span></th>
                <th class="px-3 py-3">Dữ Liệu Thiếu & Cảnh Báo</th>
                <th class="px-3 py-3 text-center whitespace-nowrap">Thao Tác</th>
              </tr>
            </thead>
            <tbody id="filings-tbody" class="divide-y divide-outline-variant/10">
              <!-- Rendered via JS -->
            </tbody>
          </table>
        </div>

        <!-- PAGINATION BAR -->
        <div class="flex items-center justify-between p-4 bg-surface-container border-t border-outline-variant/30 text-xs font-mono">
          <div class="text-on-surface-variant">
            Trang <span id="f-current-page" class="font-bold text-on-surface">1</span> / <span id="f-total-pages" class="font-bold text-on-surface">31</span>
          </div>
          <div class="flex items-center gap-2">
            <button id="f-btn-prev" class="px-3 py-1 bg-surface-container-high hover:bg-surface-container-highest rounded text-on-surface transition-colors disabled:opacity-40">
              ◀ Trang trước
            </button>
            <div id="f-page-numbers" class="flex items-center gap-1">
              <!-- Rendered via JS -->
            </div>
            <button id="f-btn-next" class="px-3 py-1 bg-surface-container-high hover:bg-surface-container-highest rounded text-on-surface transition-colors disabled:opacity-40">
              Trang sau ▶
            </button>
          </div>
        </div>
      </div>

      <!-- DISCLAIMER -->
      {get_disclaimer()}

    </main>
  </div>

  <!-- EMBEDDED FILINGS DATASET & JS CONTROLLER -->
  <script>
    const FILINGS_DATA = {json.dumps(filings_data, ensure_ascii=False)};
    
    let fFiltered = [...FILINGS_DATA];
    let fPage = 1;
    const fPageSize = 50;
    let fSortField = 'score';
    let fSortAsc = false;

    // Check query params
    const fParams = new URLSearchParams(window.location.search);
    const searchParam = fParams.get('search');
    const sectorParam = fParams.get('sector');
    if (searchParam) document.getElementById('filing-search').value = searchParam;
    if (sectorParam) document.getElementById('filing-sector').value = sectorParam;

    function setFilingSort(field) {{
      if (fSortField === field) {{
        fSortAsc = !fSortAsc;
      }} else {{
        fSortField = field;
        fSortAsc = (field === 'symbol' || field === 'company_name' || field === 'sector_name');
      }}
      applyFilingFilters();
      updateFilingSortIcons();
    }}

    function updateFilingSortIcons() {{
      const fields = ['symbol', 'company_name', 'sector_name', 'score', 'total_files', 'audit_files', 'review_files', 'quarter_files', 'prospectus_files'];
      fields.forEach(f => {{
        const el = document.getElementById('f-sort-' + f);
        if (el) {{
          if (f === fSortField) {{
            el.textContent = fSortAsc ? '▲' : '▼';
            el.className = 'text-secondary font-bold';
          }} else {{
            el.textContent = '↕';
            el.className = 'text-on-surface-variant/40';
          }}
        }}
      }});
    }}

    function applyFilingFilters() {{
      const search = document.getElementById('filing-search').value.trim().toLowerCase();
      const sector = document.getElementById('filing-sector').value;
      const readiness = document.getElementById('filing-readiness').value;
      const gap = document.getElementById('filing-gap').value;

      fFiltered = FILINGS_DATA.filter(item => {{
        if (search) {{
          const symMatch = item.symbol.toLowerCase().includes(search);
          const nameMatch = item.company_name.toLowerCase().includes(search);
          if (!symMatch && !nameMatch) return false;
        }}

        if (sector !== 'ALL' && item.sector_code !== sector) return false;

        if (readiness !== 'ALL' && item.readiness_status !== readiness) return false;

        if (gap === 'GAP_AUDIT' && item.has_audit) return false;
        if (gap === 'GAP_QUARTER' && item.has_quarter) return false;
        if (gap === 'GAP_REVIEW' && item.has_review) return false;
        if (gap === 'GAP_PROSPECTUS' && item.has_prospectus) return false;
        if (gap === 'GAP_MODEL' && item.has_model) return false;
        if (gap === 'GAP_MARKET' && item.has_market) return false;

        return true;
      }});

      // Multi-directional Sort
      fFiltered.sort((a, b) => {{
        let vA = a[fSortField];
        let vB = b[fSortField];
        if (typeof vA === 'string') {{
          return fSortAsc ? vA.localeCompare(vB) : vB.localeCompare(vA);
        }}
        if (vA === undefined || vA === null) vA = fSortAsc ? 999999 : -999999;
        if (vB === undefined || vB === null) vB = fSortAsc ? 999999 : -999999;
        return fSortAsc ? (vA - vB) : (vB - vA);
      }});

      fPage = 1;
      renderFilingsTable();
      renderFilingsPagination();
      updateFilingSortIcons();
    }}

    function renderFilingsTable() {{
      const tbody = document.getElementById('filings-tbody');
      document.getElementById('filing-count').textContent = fFiltered.length.toLocaleString('vi-VN');

      const startIdx = (fPage - 1) * fPageSize;
      const pageItems = fFiltered.slice(startIdx, startIdx + fPageSize);

      if (pageItems.length === 0) {{
        tbody.innerHTML = `<tr><td colspan="12" class="px-4 py-8 text-center text-on-surface-variant font-mono">Không tìm thấy doanh nghiệp nào phù hợp với điều kiện kiểm định.</td></tr>`;
        return;
      }}

      tbody.innerHTML = pageItems.map(item => {{
        const linkHtml = item.has_report 
          ? `<a href="companies/${{item.symbol}}.html" class="font-bold text-primary hover:underline flex items-center gap-1 font-mono text-xs">${{item.symbol}} <span class="material-symbols-outlined text-[11px]">open_in_new</span></a>`
          : `<span class="font-bold text-on-surface font-mono text-xs">${{item.symbol}}</span>`;

        // Mini checklist badges
        const ktBadge = item.has_audit 
          ? `<span class="px-1 py-0.5 rounded bg-emerald-500/20 text-emerald-400 font-bold" title="Có ${{item.audit_files}} file BCTC Kiểm toán năm">✓ KT</span>`
          : `<span class="px-1 py-0.5 rounded bg-surface-container text-rose-400/50" title="Thiếu BCTC Kiểm toán năm">✗ KT</span>`;
        const sxBadge = item.has_review 
          ? `<span class="px-1 py-0.5 rounded bg-emerald-500/20 text-emerald-400 font-bold" title="Có ${{item.review_files}} file BCTC Soát xét bán niên">✓ SX</span>`
          : `<span class="px-1 py-0.5 rounded bg-surface-container text-rose-400/50" title="Thiếu Soát xét bán niên">✗ SX</span>`;
        const qBadge = item.has_quarter 
          ? `<span class="px-1 py-0.5 rounded bg-emerald-500/20 text-emerald-400 font-bold" title="Có ${{item.quarter_files}} file BCTC Quý">✓ Q</span>`
          : `<span class="px-1 py-0.5 rounded bg-surface-container text-rose-400/50" title="Thiếu BCTC Quý">✗ Q</span>`;
        const cbBadge = item.has_prospectus 
          ? `<span class="px-1 py-0.5 rounded bg-emerald-500/20 text-emerald-400 font-bold" title="Có ${{item.prospectus_files}} file Bản cáo bạch / Phát hành">✓ CB</span>`
          : `<span class="px-1 py-0.5 rounded bg-surface-container text-on-surface-variant/30" title="Không có Bản cáo bạch">✗ CB</span>`;
        const ssotBadge = item.has_model 
          ? `<span class="px-1 py-0.5 rounded bg-sky-500/20 text-sky-400 font-bold" title="Đã dựng Model SSOT định lượng">✓ SSOT</span>`
          : `<span class="px-1 py-0.5 rounded bg-surface-container text-amber-400/50" title="Chưa có Model SSOT">✗ SSOT</span>`;

        const gapsHtml = (item.gaps && item.gaps.length > 0)
          ? item.gaps.map(g => `<span class="inline-block text-[9px] px-1.5 py-0.5 rounded bg-surface-container-high text-amber-400/90 border border-outline-variant/30 mr-1 mb-0.5 font-mono">${{g}}</span>`).join('')
          : `<span class="text-[10px] text-emerald-400 font-mono">Dữ liệu hoàn thiện</span>`;

        return `
          <tr class="hover:bg-surface-container-high transition-colors">
            <td class="px-3 py-2.5 whitespace-nowrap">
              <div class="flex items-center gap-1.5">
                ${{linkHtml}}
                <span class="text-[9px] px-1 bg-surface-container text-on-surface-variant rounded font-mono">${{item.exchange}}</span>
              </div>
            </td>
            <td class="px-3 py-2.5">
              <span class="text-xs text-on-surface block truncate max-w-[190px]" title="${{item.company_name}}">${{item.company_name}}</span>
            </td>
            <td class="px-3 py-2.5 whitespace-nowrap">
              <span class="text-[11px] text-on-surface-variant">${{item.sector_name}}</span>
            </td>
            <td class="px-3 py-2.5 text-center whitespace-nowrap">
              <span class="px-2 py-0.5 rounded text-[10px] font-mono font-bold ${{item.readiness_badge}}">${{item.readiness_label}} (${{item.score}})</span>
            </td>
            <td class="px-3 py-2.5 text-center whitespace-nowrap font-mono text-[10px]">
              <div class="flex items-center justify-center gap-1">
                ${{ktBadge}} ${{sxBadge}} ${{qBadge}} ${{cbBadge}} ${{ssotBadge}}
              </div>
            </td>
            <td class="px-3 py-2.5 text-center whitespace-nowrap font-mono">
              <span class="px-2 py-0.5 bg-secondary/10 text-secondary rounded font-bold text-xs">${{item.total_files}}</span>
            </td>
            <td class="px-3 py-2.5 text-center whitespace-nowrap font-mono">
              <span class="text-xs ${{item.audit_files > 0 ? 'text-amber-400 font-bold' : 'text-on-surface-variant/40'}}">${{item.audit_files || 0}}</span>
            </td>
            <td class="px-3 py-2.5 text-center whitespace-nowrap font-mono">
              <span class="text-xs ${{item.review_files > 0 ? 'text-on-surface font-semibold' : 'text-on-surface-variant/40'}}">${{item.review_files || 0}}</span>
            </td>
            <td class="px-3 py-2.5 text-center whitespace-nowrap font-mono">
              <span class="text-xs ${{item.quarter_files > 0 ? 'text-on-surface font-semibold' : 'text-on-surface-variant/40'}}">${{item.quarter_files || 0}}</span>
            </td>
            <td class="px-3 py-2.5 text-center whitespace-nowrap font-mono">
              <span class="text-xs ${{item.prospectus_files > 0 ? 'text-primary font-bold' : 'text-on-surface-variant/40'}}">${{item.prospectus_files || 0}}</span>
            </td>
            <td class="px-3 py-2.5 max-w-[220px]">
              <div class="flex flex-wrap items-center">
                ${{gapsHtml}}
              </div>
            </td>
            <td class="px-3 py-2.5 text-center whitespace-nowrap">
              <a href="companies/${{item.symbol}}.html" class="px-2.5 py-1 bg-surface-container hover:bg-surface-container-highest text-primary border border-primary/30 rounded text-[10px] font-sans font-bold transition-colors">
                Báo Cáo
              </a>
            </td>
          </tr>
        `;
      }}).join('');
    }}

    function renderFilingsPagination() {{
      const totalPages = Math.ceil(fFiltered.length / fPageSize) || 1;
      document.getElementById('f-current-page').textContent = fPage;
      document.getElementById('f-total-pages').textContent = totalPages;

      document.getElementById('f-btn-prev').disabled = (fPage === 1);
      document.getElementById('f-btn-next').disabled = (fPage === totalPages);

      const container = document.getElementById('f-page-numbers');
      container.innerHTML = '';

      let startP = Math.max(1, fPage - 2);
      let endP = Math.min(totalPages, startP + 4);
      if (endP - startP < 4) startP = Math.max(1, endP - 4);

      for (let p = startP; p <= endP; p++) {{
        const btn = document.createElement('button');
        btn.className = `w-7 h-7 rounded text-xs transition-colors ${{p === fPage ? 'bg-secondary text-surface font-bold' : 'bg-surface-container-high text-on-surface-variant hover:bg-surface-container-highest'}}`;
        btn.textContent = p;
        btn.onclick = () => {{ fPage = p; renderFilingsTable(); renderFilingsPagination(); }};
        container.appendChild(btn);
      }}
    }}

    ['filing-search', 'filing-sector', 'filing-readiness', 'filing-gap'].forEach(id => {{
      const el = document.getElementById(id);
      if (el) {{
        el.addEventListener('input', applyFilingFilters);
        el.addEventListener('change', applyFilingFilters);
      }}
    }});

    document.getElementById('f-btn-prev').addEventListener('click', () => {{
      if (fPage > 1) {{
        fPage--;
        renderFilingsTable();
        renderFilingsPagination();
      }}
    }});

    document.getElementById('f-btn-next').addEventListener('click', () => {{
      const totalPages = Math.ceil(fFiltered.length / fPageSize);
      if (fPage < totalPages) {{
        fPage++;
        renderFilingsTable();
        renderFilingsPagination();
      }}
    }});

    applyFilingFilters();
  </script>
</body>
</html>
"""
'''

text = text[:start_idx] + new_filings_section + text[end_idx:]

with open(TARGET, "w", encoding="utf-8", newline="") as f:
    f.write(text)

print("[OK] Successfully patched build_comprehensive_market.py with Data Readiness Matrix & Interactive Sorting!")
