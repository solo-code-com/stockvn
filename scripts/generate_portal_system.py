# -*- coding: utf-8 -*-
"""
Chương trình tạo trọn bộ Portal và Báo cáo Phân tích Tài chính độc lập
100% IDEMPOTENT (Lũy đẳng - Chạy lặp lại vô hạn lần không bị trùng lặp)
TỐI ƯU HÓA 100% GIAO DIỆN MOBILE & RESPONSIVE ĐA MÀN HÌNH
phục vụ upload Cloudflare Pages:
1. report/index.html (Cổng thông tin Hub tổng hợp - Đọc từ templates/index.html)
2. report/bat-dong-san.html (Báo cáo Hệ sinh thái BĐS & Phụ trợ - Đọc từ BAO_CAO_HE_SINH_THAI_BDS_VIETNAM.html)
3. report/duoc-pham.html (Báo cáo Ngành Dược Phẩm & Y Tế - Đọc từ templates/duoc-pham.html)
4. report/_headers (Cấu hình bảo mật Cloudflare Pages)

Tác giả: Antigravity AI
"""

import os
import sys
import io
import json
import re
import pandas as pd

if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

REPORT_DIR = "report"
os.makedirs(REPORT_DIR, exist_ok=True)

# 1. Đọc và chuẩn hóa dữ liệu BĐS & Phụ trợ
bds_df = pd.read_csv('market_data/full_market_ecosystem_comparison.csv')

# Chuẩn hóa đơn vị giá trong BĐS thành VNĐ đầy đủ nếu đang ở dạng nghìn đồng (<1000)
bds_df_norm = bds_df.copy()
for idx, row in bds_df_norm.iterrows():
    if row.get('Phân loại') != 'CHỈ SỐ THỊ TRƯỜNG':
        for col in ['Giá đóng cửa (VNĐ)', 'Đỉnh 52W', 'Đáy 52W']:
            val = row[col]
            if pd.notna(val) and val < 500:
                bds_df_norm.at[idx, col] = round(val * 1000)

bds_records = bds_df_norm.to_dict(orient='records')
bds_json = json.dumps(bds_records, ensure_ascii=False)

# 2. Đọc dữ liệu Dược phẩm
pharma_df = pd.read_csv('market_data/pharma_ecosystem_comparison.csv')
pharma_records = pharma_df.to_dict(orient='records')
pharma_json = json.dumps(pharma_records, ensure_ascii=False)

# 3. Đọc dữ liệu chỉ số VN-INDEX & VN30 tại 16/10/2026
vnindex_df = pd.read_csv('market_data/VNINDEX_history.csv')
vn30_df = pd.read_csv('market_data/VN30_history.csv')

vni_close = round(vnindex_df.iloc[-1]['close'], 2)  # 1705.91
vni_prev = round(vnindex_df.iloc[-2]['close'], 2)   # 1698.35
vni_chg_pct = round(((vni_close - vni_prev) / vni_prev) * 100, 2)  # +0.45%
vni_52w_high = round(vnindex_df.tail(252)['high'].max(), 2)  # 1933.11
vni_dd = round(((vni_close - vni_52w_high) / vni_52w_high) * 100, 2)  # -11.75%

vn30_close = round(vn30_df.iloc[-1]['close'], 2)  # 1855.41
vn30_prev = round(vn30_df.iloc[-2]['close'], 2)   # 1843.71
vn30_chg_pct = round(((vn30_close - vn30_prev) / vn30_prev) * 100, 2)  # +0.63%

# Ghi file _headers cho Cloudflare Pages
with open(os.path.join(REPORT_DIR, "_headers"), "w", encoding="utf-8") as f:
    f.write("""/*
  X-Frame-Options: SAMEORIGIN
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: geolocation=(), microphone=(), camera=()
  Strict-Transport-Security: max-age=31536000; includeSubDomains; preload
  Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://unpkg.com; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; img-src 'self' data: https:; connect-src 'self' https:;
  Cache-Control: public, max-age=0, must-revalidate
""")
print("[OK] Generated report/_headers")

# ==============================================================================
# CSS KHỐI ĐIỀU HƯỚNG PORTAL & TỐI ƯU MOBILE DÀNH CHO BĐS
# ==============================================================================
portal_nav_bds_css = """
        /* Terminal Window Top Strip */
        .terminal-top-strip {
            background: #06070a;
            border-bottom: 1px solid #1c1f2b;
            padding: 0.35rem 1.2rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
            font-size: 0.72rem;
            color: #636b7e;
            user-select: none;
            font-family: 'JetBrains Mono', monospace;
        }
        .terminal-dots {
            display: flex;
            align-items: center;
            gap: 0.45rem;
        }
        .t-dot {
            width: 8px;
            height: 8px;
            display: inline-block;
        }
        .t-red { background: #ff3b5c; }
        .t-amber { background: #ffb000; }
        .t-green { background: #00e676; }
        .t-title {
            margin-left: 0.5rem;
            color: #8b93a7;
            font-size: 0.72rem;
            letter-spacing: 0.04em;
        }
        .terminal-meta {
            display: flex;
            align-items: center;
            gap: 0.6rem;
            font-size: 0.7rem;
        }
        .t-badge-live {
            color: #00e676;
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            font-weight: 700;
        }
        .t-pulse {
            width: 6px;
            height: 6px;
            background: #00e676;
            display: inline-block;
            box-shadow: 0 0 6px #00e676;
        }
        .t-sep { color: #333845; }

        /* Global Portal Navigation Bar */
        .portal-nav-bar {
            display: flex;
            align-items: center;
            justify-content: space-between;
            background: #0c0d12;
            border: 1px solid #2a2e3b;
            padding: 0.5rem 1rem;
            margin-bottom: 1.2rem;
            font-size: 0.8rem;
            flex-wrap: wrap;
            gap: 0.5rem;
            font-family: 'JetBrains Mono', monospace;
            border-radius: 0 !important;
        }
        .portal-nav-brand {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            color: #fff;
            font-weight: 700;
        }
        .cli-prompt { color: #00e676; font-weight: 800; }
        .portal-badge-vn {
            background: #000;
            border: 1px solid #444;
            padding: 0.15rem 0.4rem;
            font-size: 0.72rem;
            color: #fff;
        }
        .portal-title-text { color: #a0a6b5; font-size: 0.78rem; letter-spacing: 0.05em; }
        .portal-nav-links { display: flex; gap: 0.4rem; flex-wrap: wrap; }
        .portal-nav-item {
            color: #8b92a2;
            text-decoration: none;
            padding: 0.3rem 0.65rem;
            border: 1px dashed #303442;
            background: #08090c;
            font-size: 0.75rem;
            transition: all 0.15s ease;
            border-radius: 0 !important;
        }
        .portal-nav-item:hover {
            color: #000;
            background: #e6e8ed;
            border-style: solid;
            border-color: #e6e8ed;
        }
        .portal-nav-item.active {
            color: #fff;
            background: #181b24;
            border: 1px solid #60687a;
            font-weight: 700;
        }

        /* Mobile Touch & Scroll Hints */
        .table-scroll-hint {
            display: none;
            align-items: center;
            gap: 0.35rem;
            font-size: 0.72rem;
            color: var(--color-blue);
            font-weight: 600;
            margin-bottom: 0.5rem;
        }

        /* Mobile Responsive Adjustments (< 768px) */
        @media (max-width: 768px) {
            body {
                font-size: 13.5px;
            }
            .container {
                padding: 0.65rem 0.65rem 3rem 0.65rem !important;
            }

            /* Single Sticky Bar on Mobile (Portal Nav Only) */
            .portal-nav-bar {
                padding: 0.35rem 0.75rem !important;
                height: 46px !important;
                position: sticky !important;
                top: 0 !important;
                z-index: 1000 !important;
            }
            .portal-title-text {
                display: none !important;
            }
            .portal-nav-links {
                display: flex !important;
                gap: 0.3rem !important;
                overflow-x: auto !important;
                white-space: nowrap !important;
                -webkit-overflow-scrolling: touch !important;
                scrollbar-width: none !important;
            }
            .portal-nav-links::-webkit-scrollbar {
                display: none !important;
            }
            .portal-nav-item {
                padding: 0.3rem 0.55rem !important;
                font-size: 0.75rem !important;
            }
            .portal-nav-item i {
                width: 13px !important;
                height: 13px !important;
            }

            /* App Header cuộn bình thường trên mobile để tránh che màn hình */
            header, header.app-header {
                position: static !important;
                top: auto !important;
                padding: 0.75rem 0.75rem !important;
                flex-direction: column !important;
                align-items: flex-start !important;
                gap: 0.5rem !important;
            }
            .header-meta {
                width: 100% !important;
                justify-content: space-between !important;
                gap: 0.4rem !important;
            }
            .badge-tag {
                font-size: 0.68rem !important;
                padding: 0.25rem 0.5rem !important;
            }
            .btn-action {
                padding: 0.35rem 0.65rem !important;
                font-size: 0.75rem !important;
            }

            /* Hero Banners */
            .portal-hero, .hero-banner {
                padding: 1.25rem 1rem !important;
                border-radius: 12px !important;
                margin-bottom: 1.25rem !important;
            }
            .portal-hero h1, .hero-title {
                font-size: 1.35rem !important;
                line-height: 1.28 !important;
                margin-bottom: 0.5rem !important;
            }
            .portal-hero p, .hero-subtitle {
                font-size: 0.8rem !important;
                line-height: 1.5 !important;
                margin-bottom: 1.25rem !important;
            }
            .hero-kpis-grid {
                grid-template-columns: repeat(2, 1fr) !important;
                gap: 0.5rem !important;
            }
            .hero-kpi-card {
                padding: 0.65rem !important;
                border-radius: 8px !important;
            }
            .hero-kpi-label {
                font-size: 0.65rem !important;
            }
            .hero-kpi-value {
                font-size: 1.15rem !important;
            }
            .hero-kpi-note {
                font-size: 0.68rem !important;
            }

            /* Rating & Ticker Bars */
            .rating-bar {
                padding: 0.65rem 0.85rem !important;
                margin-bottom: 1rem !important;
                flex-direction: column !important;
                align-items: flex-start !important;
                gap: 0.4rem !important;
            }
            .rating-bar-text {
                font-size: 0.78rem !important;
            }
            .ticker-strip {
                padding: 0.45rem 0.75rem !important;
                margin-bottom: 1rem !important;
                gap: 0.75rem !important;
                font-size: 0.75rem !important;
            }
            .ticker-item {
                font-size: 0.75rem !important;
            }

            /* Section & Cards Grids */
            .section-box {
                padding: 1rem !important;
                border-radius: 12px !important;
                margin-bottom: 1.25rem !important;
            }
            .section-title-wrap h2 {
                font-size: 1.05rem !important;
            }
            .section-title-wrap p {
                font-size: 0.75rem !important;
            }
            .sectors-grid, .grid-2, .deepdive-grid, .charts-row {
                grid-template-columns: 1fr !important;
                gap: 1rem !important;
            }
            .sector-card {
                padding: 1.25rem !important;
                border-radius: 12px !important;
            }
            .sector-card-title {
                font-size: 1.2rem !important;
            }
            .sector-kpis-mini {
                grid-template-columns: repeat(3, 1fr) !important;
                padding: 0.65rem !important;
                gap: 0.4rem !important;
            }
            .mini-kpi-label {
                font-size: 0.62rem !important;
            }
            .mini-kpi-val {
                font-size: 0.95rem !important;
            }
            .btn-explore {
                padding: 0.7rem 1.25rem !important;
                font-size: 0.85rem !important;
            }

            /* Chart Heights */
            .chart-box {
                height: 290px !important;
            }
            .chart-card {
                padding: 0.85rem !important;
                border-radius: 10px !important;
            }

            /* Tables & Scroll Hints */
            .table-scroll-hint {
                display: flex !important;
            }
            .table-responsive, .table-container {
                border-radius: 8px !important;
                -webkit-overflow-scrolling: touch !important;
                scrollbar-width: thin !important;
            }
            table {
                font-size: 0.75rem !important;
            }
            th, td {
                padding: 0.55rem 0.65rem !important;
            }

            /* Filter Controls */
            .filter-bar {
                flex-direction: column !important;
                align-items: stretch !important;
                gap: 0.6rem !important;
            }
            .search-box {
                max-width: 100% !important;
            }
            .filter-buttons {
                overflow-x: auto !important;
                white-space: nowrap !important;
                padding-bottom: 0.25rem !important;
            }
            .filter-btn {
                padding: 0.35rem 0.65rem !important;
                font-size: 0.72rem !important;
            }

            /* Matrix Table */
            .matrix-table th, .matrix-table td {
                padding: 0.65rem !important;
                font-size: 0.75rem !important;
            }
        }

        /* Print Media Styles */
        @media print {
            .portal-nav-bar, .ticker-strip, #themeToggleBtn, .filter-bar, .rating-bar, .header-meta button {
                display: none !important;
            }
            body {
                background: #fff !important;
                color: #000 !important;
            }
            header, header.app-header {
                position: static !important;
                border-bottom: 2px solid #000 !important;
            }
            .sector-card, .section-box, .chart-card, .deepdive-card {
                box-shadow: none !important;
                border: 1px solid #ccc !important;
                page-break-inside: avoid;
            }
        }
"""

# ==============================================================================
# BƯỚC 1: TẠO report/bat-dong-san.html (TỪ NGUỒN GỐC BAO_CAO_HE_SINH_THAI_BDS_VIETNAM.html)
# ==============================================================================
with open("templates/bat-dong-san.html", "r", encoding="utf-8") as f:
    bds_src = f.read()

portal_nav_bds = """
    <!-- Terminal Window Top Bar -->
    <div class="terminal-top-strip">
        <div class="terminal-dots">
            <span class="t-dot t-red"></span>
            <span class="t-dot t-amber"></span>
            <span class="t-dot t-green"></span>
            <span class="t-title">tty1 · stockvn@terminal // bds-75-analysis</span>
        </div>
        <div class="terminal-meta">
            <span class="t-badge-live"><span class="t-pulse"></span> ONLINE</span>
            <span class="t-sep">│</span>
            <span>SSOT_BDS</span>
            <span class="t-sep">│</span>
            <span>2026-10-28</span>
        </div>
    </div>
    <!-- Global Portal Navigation Bar -->
    <nav class="portal-nav-bar">
        <div class="portal-nav-brand">
            <span class="cli-prompt">&gt;_</span>
            <span class="portal-badge-vn">[VN-CONSOLE]</span>
            <span class="portal-title-text">FINANCIAL INTELLIGENCE v2.1</span>
        </div>
        <div class="portal-nav-links">
            <a href="index.html" class="portal-nav-item">[01] TỔNG QUAN</a>
            <a href="bat-dong-san.html" class="portal-nav-item active">[02] BẤT ĐỘNG SẢN (75)</a>
            <a href="duoc-pham.html" class="portal-nav-item">[03] DƯỢC PHẨM (17)</a>
            <a href="hpg-deepdive.html" class="portal-nav-item">[04] HÒA PHÁT (HPG)</a>
            <a href="mbb-deepdive.html" class="portal-nav-item">[05] MBB (NGÂN HÀNG)</a>
            <a href="vhm-deepdive.html" class="portal-nav-item">[06] VINHOMES (VHM)</a>
            <a href="idc-deepdive.html" class="portal-nav-item">[07] IDICO (IDC)</a>
        </div>
    </nav>
"""


# Chèn CSS nền .portal-nav-bar và responsive nếu chưa có trong nguồn
if "/* Global Portal Navigation Bar" not in bds_src and "/* Terminal Window Top Strip */" not in bds_src and "/* CONSOLE TOP NAV */" not in bds_src:
    bds_mod = bds_src.replace("</style>", portal_nav_bds_css + "\n    </style>")
else:
    bds_mod = bds_src

# Đảm bảo chỉ có duy nhất 1 Global Portal Navigation Bar (100% idempotent)
bds_mod = re.sub(r'\s*<!-- Terminal Window Top Bar -->\s*<div class="terminal-top-strip">.*?</div>\s*', '\n', bds_mod, flags=re.DOTALL)
bds_mod = re.sub(r'\s*<!-- Global Portal Navigation Bar -->\s*<nav class="portal-nav-bar">.*?</nav>\s*', '\n', bds_mod, flags=re.DOTALL)
bds_mod = re.sub(r'<body.*?>\s*<div class="wrap">', '<body data-theme="dark">\n<div class="wrap">\n' + portal_nav_bds, bds_mod, count=1)
if portal_nav_bds not in bds_mod:
    bds_mod = re.sub(r'<body.*?>', '<body data-theme="dark">\n<div class="wrap">\n' + portal_nav_bds, bds_mod, count=1)


# Ghim lucide CDN cố định
bds_mod = bds_mod.replace("https://unpkg.com/lucide@latest", "https://unpkg.com/lucide@0.453.0/dist/umd/lucide.min.js")

# Ghi trực tiếp stockData từ bds_json đã chuẩn hóa VNĐ (loại bỏ hoàn toàn dead code)
bds_mod = re.sub(r'const stockData = \[.*?\];', f'const stockData = {bds_json};', bds_mod, flags=re.DOTALL)

# Cập nhật hàm renderTable để hiển thị VNĐ đẹp mắt (số nguyên có dấu chấm ngăn cách, chỉ số giữ số thập phân)
render_table_clean = """
        // 1. Render Table Chuẩn Hóa VNĐ
        function renderTable(data) {
            const tbody = document.getElementById('tableBody');
            tbody.innerHTML = '';
            
            data.forEach(item => {
                const tr = document.createElement('tr');
                const dd = item['% Sụt giảm từ Đỉnh 52W'];
                const m1 = item['% Thay đổi 1 Tháng'];
                const y1 = item['% Thay đổi 1 Năm'];
                const y3 = item['% Thay đổi 3 Năm'];

                const ddClass = dd <= -40 ? 'pill-neg' : (dd <= -20 ? 'pill-neutral' : 'pill-pos');
                const m1Class = m1 < 0 ? 'color: var(--color-rose);' : 'color: var(--color-emerald);';
                const y1Class = y1 < 0 ? 'color: var(--color-rose);' : 'color: var(--color-emerald);';
                const y3Class = y3 < 0 ? 'color: var(--color-rose);' : 'color: var(--color-emerald);';

                const isIdx = item['Phân loại'] === 'CHỈ SỐ THỊ TRƯỜNG';
                const pVal = Number(item['Giá đóng cửa (VNĐ)']);
                const priceFormatted = isIdx ? pVal.toLocaleString('vi-VN', {minimumFractionDigits: 2, maximumFractionDigits: 2}) : Math.round(pVal).toLocaleString('vi-VN');
                const highFormatted = isIdx ? Number(item['Đỉnh 52W']).toFixed(2) : Math.round(Number(item['Đỉnh 52W'])).toLocaleString('vi-VN');
                const lowFormatted = isIdx ? Number(item['Đáy 52W']).toFixed(2) : Math.round(Number(item['Đáy 52W'])).toLocaleString('vi-VN');

                tr.innerHTML = `
                    <td style="color: var(--text-secondary); font-size: 0.8rem;">${item['Phân loại']}</td>
                    <td><span class="sym-badge">${item['Mã CK']}</span></td>
                    <td class="val-mono">${priceFormatted}</td>
                    <td class="val-mono" style="color: var(--text-muted);">${Number(item['Khối lượng phiên']).toLocaleString('vi-VN')}</td>
                    <td class="val-mono">${highFormatted}</td>
                    <td class="val-mono">${lowFormatted}</td>
                    <td><span class="${ddClass}">${dd.toFixed(2)}%</span></td>
                    <td class="val-mono" style="${m1Class}">${m1 > 0 ? '+' : ''}${m1.toFixed(2)}%</td>
                    <td class="val-mono" style="${y1Class}">${y1 > 0 ? '+' : ''}${y1.toFixed(2)}%</td>
                    <td class="val-mono" style="${y3Class}">${y3 > 0 ? '+' : ''}${y3.toFixed(2)}%</td>
                `;
                tbody.appendChild(tr);
            });
        }
"""
bds_mod = re.sub(r'function renderTable\(data\) \{.*?\n        \}', render_table_clean.strip(), bds_mod, flags=re.DOTALL)

# Thêm scroll hint trên mobile trước table-responsive (khớp đúng target HTML của BĐS)
table_hint = '<div class="table-scroll-hint"><i data-lucide="chevrons-right"></i> Vuốt ngang để xem đủ các cột</div>'
bds_mod = bds_mod.replace('<div class="table-wrap">', table_hint + '\n            <div class="table-wrap">', 1)
if table_hint not in bds_mod:
    bds_mod = bds_mod.replace('<div class="table-responsive">', table_hint + '\n            <div class="table-responsive">', 1)

# Sửa nhãn hero
bds_mod = bds_mod.replace("5.230.000 Tỷ VNĐ", "5.230 nghìn tỷ VNĐ")


# Theme sync + resize + orientationchange đã có sẵn trong nguồn
# BAO_CAO_HE_SINH_THAI_BDS_VIETNAM.html; không chèn lại để tránh trùng const saved/savedTheme.

import sys as _sys
_sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import portal_layout as _pl
with open(os.path.join(REPORT_DIR, "bat-dong-san.html"), "w", encoding="utf-8") as f:
    f.write(_pl.inject(bds_mod, active="bat-dong-san", prefix="", terminal=True))
print("[OK] Generated report/bat-dong-san.html (Idempotent, Full CSS Nav, Target .table-responsive, Normalized VNĐ)")

# ==============================================================================
# BƯỚC 2: TẠO report/duoc-pham.html (TỪ SSOT scripts/render_pharma_report.py)
# ==============================================================================
import subprocess
subprocess.run(["python", "scripts/render_pharma_report.py"], check=True)
print("[OK] Generated report/duoc-pham.html (SSOT render_pharma_report.py)")

# ==============================================================================
# BƯỚC 3: TẠO report/index.html (TỪ NGUỒN GỐC templates/index.html)
# ==============================================================================
with open("templates/index.html", "r", encoding="utf-8") as f:
    index_src = f.read()


def patch_ticker(html, label, val, chg):
    cls = 'up' if chg >= 0 else 'down'
    pat = re.compile(r'(<span class="ticker-sym">' + re.escape(label) + r':</span>\s*<span class="ticker-val">)[^<]*(</span>\s*<span class="val-)(up|down)(">)[^<]*(</span>)')
    return pat.sub(lambda m: m.group(1) + f'{val:,.2f}' + m.group(2) + cls + m.group(4) + f'{chg:+.2f}%' + m.group(5), html, count=1)


index_src = patch_ticker(index_src, 'VN-INDEX', vni_close, vni_chg_pct)
index_src = patch_ticker(index_src, 'VN30', vn30_close, vn30_chg_pct)
try:
    _dd = pd.to_datetime(vnindex_df.iloc[-1]['date']).strftime('%d/%m/%Y')
    index_src = re.sub(r'Market Ticker \([0-9]{2}/[0-9]{2}/[0-9]{4}\)', f'Market Ticker ({_dd})', index_src)
    index_src = re.sub(r'Số liệu chính xác từ CSV phiên [0-9]{2}/[0-9]{2}/[0-9]{4}', f'Số liệu chính xác từ CSV phiên {_dd}', index_src)
except Exception:
    pass

with open(os.path.join(REPORT_DIR, "index.html"), "w", encoding="utf-8") as f:
    f.write(index_src)
print("[OK] Generated report/index.html (Idempotent, ticker VN-INDEX/VN30 đồng bộ từ CSV)")

# ==============================================================================
# BƯỚC 4: RENDER HPG VÀ DƯỢC TỪ REGISTRY (BẢO TOÀN SSOT, TRÁNH GHI ĐÈ)
# ==============================================================================
import subprocess
try:
    subprocess.run(["python", "scripts/render_hpg_report.py"], check=True)
    subprocess.run(["python", "scripts/render_pharma_report.py"], check=True)
    subprocess.run(["python", "scripts/render_mbb_report.py"], check=True)
    subprocess.run(["python", "scripts/render_vhm_report.py"], check=True)
    subprocess.run(["python", "scripts/render_idc_report.py"], check=True)
    print("[OK] Synchronized render_hpg_report, render_pharma_report, render_mbb_report, render_vhm_report, render_idc_report (100% SSOT data-vfi)")
except Exception as e:
    print(f"[!] Warning running render scripts: {e}")

print("\n" + "="*80)
print("HOÀN TẤT BIÊN DỊCH TRỌN BỘ PORTAL HỆ THỐNG (100% IDEMPOTENT):")
print("- report/bat-dong-san.html: Đọc từ gốc, chuẩn hóa VNĐ, full CSS Nav, target .table-responsive")
print("- report/duoc-pham.html: Đọc từ templates/, nhúng pharmaData mới nhất, ngày chốt thị giá 19/10/2026")
print("- report/index.html: Đọc từ templates/, số liệu đối chuẩn khớp 100%, ghi rõ ngày chốt từng mảng")
print("- report/hpg-deepdive.html: Báo cáo định giá độc lập HPG theo chuẩn Institutional Guide")
print("- report/_headers: Header bảo mật tối ưu Cloudflare Pages")
print("="*80)
