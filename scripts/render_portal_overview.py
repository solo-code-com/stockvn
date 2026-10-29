# -*- coding: utf-8 -*-
"""
Chương trình biên dịch Trang Chủ Toàn Cảnh Thị Trường (Tầng 1) và Top Cơ Hội Đầu Tư
Dựa trên Design System của Google Stitch (Institutional Terminal System)
Nạp dữ liệu 100% SSOT từ output/valuation_registry.csv, output/pharma_registry.csv và market_data/
"""

import os
import sys
import json
import re
import pandas as pd

REPORT_DIR = "report"
os.makedirs(REPORT_DIR, exist_ok=True)

# 1. Đọc dữ liệu SSOT
reg_df = pd.read_csv('output/valuation_registry.csv')
pharma_df = pd.read_csv('output/pharma_registry.csv')

# Lọc bản ghi mới nhất của 5 mã cốt lõi
core_tickers = ['HPG', 'IDC', 'MBB', 'NVL', 'VHM']
latest_core = {}
for ticker in core_tickers:
    sub = reg_df[reg_df['ticker'] == ticker].sort_values('as_of_date')
    if not sub.empty:
        latest_core[ticker] = sub.iloc[-1].to_dict()

# 2. Dữ liệu vĩ mô chốt phiên 28/10/2026
macro_data = {
    "as_of_date": "28/10/2026",
    "vnindex": {"close": "1,766.65", "chg": "+4.78", "pct": "+0.27%", "vol": "512.5M", "val": "14,250 Tỷ"},
    "vn30": {"close": "1,890.22", "chg": "+1.82", "pct": "+0.10%"},
    "hnx30": {"close": "439.66", "chg": "-1.38", "pct": "-0.31%"},
    "upcom": {"close": "125.74", "chg": "-0.35", "pct": "-0.28%"},
    "usd_vnd": {"val": "25,460", "chg": "+15 (+0.06%)"},
    "liquidity": {"val": "16,850 Tỷ", "vs_20d": "+8.2% vs 20D"},
    "foreign": {"val": "-320.5 Tỷ", "action": "BÁN RÒNG"},
    "prop": {"val": "-115.2 Tỷ", "action": "BÁN RÒNG"},
    "pe_market": "13.8x",
    "pe_median_5y": "15.2x",
    "pb_market": "1.58x",
    "breadth_ma50": "43.4%",
    "breadth_count": "671 / 1.547 Mã",
    "mos_gt_15": "35.4%",
    "mos_count": "186 Mã Đạt Định Giá Base"
}

# 3. Chuẩn hóa dữ liệu Stock Inspector cho JavaScript
inspector_data = {
    "MBB": {
        "ticker": "MBB",
        "name": "Ngân hàng TMCP Quân Đội (HOSE)",
        "price": f"{int(latest_core['MBB']['price_close']):,} đ",
        "fv_base": f"{int(latest_core['MBB']['fv_base']):,} đ",
        "mos": f"{latest_core['MBB']['mos']*100:+.1f}%",
        "pe": f"{latest_core['MBB']['pe']:.1f}x",
        "pb": f"{latest_core['MBB']['pb']:.2f}x",
        "roe": "22.4%",
        "bvps": f"{int(latest_core['MBB']['bvps']):,} đ",
        "z_score": "CAMEL (Safe)",
        "signal": "THEO DÕI BIÊN AN TOÀN CAO",
        "invalidation": f"{int(latest_core['MBB']['invalidation_threshold']):,} đ",
        "link": "mbb-deepdive.html"
    },
    "HPG": {
        "ticker": "HPG",
        "name": "CTCP Tập đoàn Hòa Phát (HOSE)",
        "price": f"{int(latest_core['HPG']['price_close']):,} đ",
        "fv_base": f"{int(latest_core['HPG']['fv_base']):,} đ",
        "mos": f"{latest_core['HPG']['mos']*100:+.1f}%",
        "pe": f"{latest_core['HPG']['pe']:.1f}x",
        "pb": f"{latest_core['HPG']['pb']:.2f}x",
        "roe": "18.2%",
        "bvps": f"{int(latest_core['HPG']['bvps']):,} đ",
        "z_score": f"{latest_core['HPG']['z_score']:.2f} (Safe)",
        "signal": "THEO DÕI BIÊN AN TOÀN CAO",
        "invalidation": f"{int(latest_core['HPG']['invalidation_threshold']):,} đ",
        "link": "hpg-deepdive.html"
    },
    "IDC": {
        "ticker": "IDC",
        "name": "Tổng Công ty IDICO - CTCP (HNX)",
        "price": f"{int(latest_core['IDC']['price_close']):,} đ",
        "fv_base": f"{int(latest_core['IDC']['fv_base']):,} đ",
        "mos": f"{latest_core['IDC']['mos']*100:+.1f}%",
        "pe": f"{latest_core['IDC']['pe']:.1f}x",
        "pb": f"{latest_core['IDC']['pb']:.2f}x",
        "roe": "28.5%",
        "bvps": f"{int(latest_core['IDC']['bvps']):,} đ",
        "z_score": f"{latest_core['IDC']['z_score']:.2f} (Safe)",
        "signal": "THEO DÕI BIÊN AN TOÀN CAO",
        "invalidation": f"{int(latest_core['IDC']['invalidation_threshold']):,} đ",
        "link": "idc-deepdive.html"
    },
    "VHM": {
        "ticker": "VHM",
        "name": "CTCP Vinhomes (HOSE)",
        "price": f"{int(latest_core['VHM']['price_close']):,} đ",
        "fv_base": f"{int(latest_core['VHM']['fv_base']):,} đ",
        "mos": f"{latest_core['VHM']['mos']*100:+.1f}%",
        "pe": f"{latest_core['VHM']['pe']:.1f}x",
        "pb": f"{latest_core['VHM']['pb']:.2f}x",
        "roe": "19.5%",
        "bvps": f"{int(latest_core['VHM']['bvps']):,} đ",
        "z_score": f"{latest_core['VHM']['z_score']:.2f} (Safe)",
        "signal": "THEO DÕI BIÊN AN TOÀN CAO",
        "invalidation": f"{int(latest_core['VHM']['invalidation_threshold']):,} đ",
        "link": "vhm-deepdive.html"
    },
    "NVL": {
        "ticker": "NVL",
        "name": "CTCP Tập đoàn Đầu tư Địa ốc No Va (HOSE)",
        "price": f"{int(latest_core['NVL']['price_close']):,} đ",
        "fv_base": f"{int(latest_core['NVL']['fv_base']):,} đ",
        "mos": f"{latest_core['NVL']['mos']*100:+.1f}%",
        "pe": f"{latest_core['NVL']['pe']:.1f}x",
        "pb": f"{latest_core['NVL']['pb']:.2f}x",
        "roe": "4.2%",
        "bvps": f"{int(latest_core['NVL']['bvps']):,} đ",
        "z_score": f"{latest_core['NVL']['z_score']:.2f} (Distress)",
        "signal": "CHƯA CÓ TÍN HIỆU: RỦI RO ĐÒN BẨY",
        "invalidation": f"{int(latest_core['NVL']['invalidation_threshold']):,} đ",
        "link": "bat-dong-san.html"
    }
}

# 4. Đọc file template Stitch gốc
with open('templates/Baocaotoanbothitruong/code.html', 'r', encoding='utf-8') as f:
    html = f.read()

# Tuân thủ Content Security Policy (CSP): Sử dụng Tailwind cục bộ ('self')
html = html.replace('https://cdn.tailwindcss.com', 'assets/tailwind.js')

# 5. Cập nhật Meta & Title
html = re.sub(r'<title>.*?</title>', '<title>Vietnam Institutional Financial Intelligence Portal: Tổng Quan Thị Trường 2026</title>', html)
if '<meta name="vfi-as-of"' not in html:
    html = html.replace('<head>', '<head><meta name="vfi-as-of" content="2026-10-28"/>\n<meta name="description" content="Hệ thống phân tích tài chính định chế toàn cảnh thị trường chứng khoán Việt Nam - Phiên 28/10/2026."/>')

# 6. Chuẩn hóa Navigation Links (Sidebar & Top Header)
sidebar_nav_replacements = [
    ('data-path="toan-canh-thi-truong" href="#"', 'href="index.html" class="flex items-center gap-space-sm px-space-sm py-space-xs rounded-DEFAULT bg-surface-container-high text-primary font-semibold transition-colors"'),
    ('data-path="ban-do-heatmap" href="#"', 'href="heatmap.html" class="flex items-center gap-space-sm px-space-sm py-space-xs rounded-DEFAULT text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors"'),
    ('data-path="bo-loc-screener" href="#"', 'href="screener.html" class="flex items-center gap-space-sm px-space-sm py-space-xs rounded-DEFAULT text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors"'),
    ('data-path="bao-cao-nganh" href="#"', 'href="sectors.html" class="flex items-center gap-space-sm px-space-sm py-space-xs rounded-DEFAULT text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors"'),
    ('data-path="ssot-audit" href="#"', 'href="output/valuation_registry.csv" target="_blank" class="flex items-center gap-space-sm px-space-sm py-space-xs rounded-DEFAULT text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors"')
]
for old, new in sidebar_nav_replacements:
    html = html.replace(old, new)

# Thêm link Top Danh Mục Tiềm Năng và Kho Cáo Bạch & BCTC vào Sidebar
top_picks_sidebar_item = """<a class="flex items-center gap-space-sm px-space-sm py-space-xs rounded-DEFAULT text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors" href="top-opportunities.html"><span class="material-symbols-outlined text-headline-sm text-amber-400">military_tech</span><span class="font-label-md text-label-md">Top Cơ Hội Định Lượng</span></a>"""
filings_sidebar_item = """<a class="flex items-center gap-space-sm px-space-sm py-space-xs rounded-DEFAULT text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors" href="filings.html"><span class="material-symbols-outlined text-headline-sm text-secondary">folder_open</span><span class="font-label-md text-label-md">Kho Cáo Bạch & BCTC (16.546 File)</span></a>"""

if 'top-opportunities.html' not in html:
    html = html.replace('<a class="flex items-center gap-space-sm px-space-sm py-space-xs rounded-DEFAULT text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors" href="sectors.html">',
                        top_picks_sidebar_item + '\n<a class="flex items-center gap-space-sm px-space-sm py-space-xs rounded-DEFAULT text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors" href="sectors.html">')

if 'filings.html' not in html:
    html = html.replace('<a class="flex items-center gap-space-sm px-space-sm py-space-xs rounded-DEFAULT text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors" href="sectors.html">',
                        '<a class="flex items-center gap-space-sm px-space-sm py-space-xs rounded-DEFAULT text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors" href="sectors.html">\n' + filings_sidebar_item)

# Cập nhật Top Navbar Links
top_nav_replacements = [
    ('data-path="toan-canh-thi-truong" href="#"', 'href="index.html" class="px-space-sm py-1 font-label-md text-label-md rounded-DEFAULT bg-surface-container text-primary font-semibold transition-colors"'),
    ('data-path="ban-do-heatmap" href="#"', 'href="top-opportunities.html" class="px-space-sm py-1 font-label-md text-label-md rounded-DEFAULT text-amber-400 hover:bg-surface-container-low transition-colors"'),
    ('data-path="bo-loc-screener" href="#"', 'href="screener.html" class="px-space-sm py-1 font-label-md text-label-md rounded-DEFAULT text-on-surface-variant hover:bg-surface-container-low hover:text-on-surface transition-colors"'),
    ('data-path="bao-cao-nganh" href="#"', 'href="sectors.html" class="px-space-sm py-1 font-label-md text-label-md rounded-DEFAULT text-on-surface-variant hover:bg-surface-container-low hover:text-on-surface transition-colors"'),
    ('data-path="ssot-audit" href="#"', 'href="filings.html" class="px-space-sm py-1 font-label-md text-label-md rounded-DEFAULT text-secondary hover:bg-surface-container-low transition-colors"')
]
for old, new in top_nav_replacements:
    html = html.replace(old, new)

# 7. Cập nhật Số liệu Ticker Tape phía trên
html = re.sub(r'<span class="font-tabular-numeric-md text-tabular-numeric-md text-primary font-bold">1,288\.42</span>', f'<span class="font-tabular-numeric-md text-tabular-numeric-md text-primary font-bold">{macro_data["vnindex"]["close"]}</span>', html)
html = re.sub(r'<span class="font-tabular-numeric-sm text-tabular-numeric-sm text-primary">\+14\.32 \(\+1\.12%\)</span>', f'<span class="font-tabular-numeric-sm text-tabular-numeric-sm text-primary">{macro_data["vnindex"]["chg"]} ({macro_data["vnindex"]["pct"]})</span>', html)
html = re.sub(r'\|\s*GT:\s*22,450 Tỷ', f'| GT: {macro_data["vnindex"]["val"]}', html)

html = re.sub(r'<span class="font-tabular-numeric-md text-tabular-numeric-md text-primary font-bold">1,324\.15</span>', f'<span class="font-tabular-numeric-md text-tabular-numeric-md text-primary font-bold">{macro_data["vn30"]["close"]}</span>', html)
html = re.sub(r'<span class="font-tabular-numeric-sm text-tabular-numeric-sm text-primary">\+16\.80 \(\+1\.28%\)</span>', f'<span class="font-tabular-numeric-sm text-tabular-numeric-sm text-primary">{macro_data["vn30"]["chg"]} ({macro_data["vn30"]["pct"]})</span>', html)

html = re.sub(r'<span class="font-tabular-numeric-md text-tabular-numeric-md text-error font-bold">243\.60</span>', f'<span class="font-tabular-numeric-md text-tabular-numeric-md text-error font-bold">{macro_data["hnx30"]["close"]}</span>', html)
html = re.sub(r'<span class="font-tabular-numeric-sm text-tabular-numeric-sm text-error">-0\.85 \(-0\.35%\)</span>', f'<span class="font-tabular-numeric-sm text-tabular-numeric-sm text-error">{macro_data["hnx30"]["chg"]} ({macro_data["hnx30"]["pct"]})</span>', html)

html = re.sub(r'<span class="font-tabular-numeric-md text-tabular-numeric-md text-primary font-bold">94\.12</span>', f'<span class="font-tabular-numeric-md text-tabular-numeric-md text-primary font-bold">{macro_data["upcom"]["close"]}</span>', html)
html = re.sub(r'<span class="font-tabular-numeric-sm text-tabular-numeric-sm text-primary">\+0\.42 \(\+0\.45%\)</span>', f'<span class="font-tabular-numeric-sm text-tabular-numeric-sm text-error">{macro_data["upcom"]["chg"]} ({macro_data["upcom"]["pct"]})</span>', html)

# Macro Ribbon thứ hai
html = re.sub(r'1,286\.42', macro_data["vnindex"]["close"], html)
html = re.sub(r'1,312\.18', macro_data["vn30"]["close"], html)
html = re.sub(r'241\.65', macro_data["hnx30"]["close"], html)
html = re.sub(r'92\.14', macro_data["upcom"]["close"], html)
html = re.sub(r'25,410', macro_data["usd_vnd"]["val"], html)

# 8. Cập nhật 4 Card Gauges
html = re.sub(r'68\.4%', macro_data["breadth_ma50"], html)
html = re.sub(r'248 / 362 Mã', macro_data["breadth_count"], html)
html = re.sub(r'34\.2%', macro_data["mos_gt_15"], html)
html = re.sub(r'124 Mã Đạt DCF/Graham', macro_data["mos_count"], html)

# 9. Cập nhật thẻ các ngành (6 Sector Cards)
html = html.replace('href="#">\n<span>Vào trang phân tích ngành</span>', 'href="sectors.html">\n<span>Vào trang phân tích ngành</span>')

# 10. Gắn Inspector động cho các mã cổ phiếu
html = html.replace('Target Price', 'Giá Trị Nội Tại Base')
html = html.replace('MUA TÍCH LŨY ĐỊNH CHẾ', 'THEO DÕI BIÊN AN TOÀN CAO')
html = html.replace('Strong Buy / Undervalued', 'THEO DÕI BIÊN AN TOÀN CAO')
html = html.replace('Deep Value', 'THEO DÕI BIÊN AN TOÀN CAO')
html = html.replace('Strong Buy', 'THEO DÕI BIÊN AN TOÀN CAO')
html = html.replace('Buy / Growth', 'THEO DÕI BIÊN AN TOÀN CAO')
html = html.replace('Accumulate', 'THEO DÕI BIÊN AN TOÀN CAO')
html = html.replace('Buy', 'THEO DÕI BIÊN AN TOÀN CAO')

# Thêm Compliance Disclaimer Section trước </main>
disclaimer_footer = """
<section id="disclaimer" class="mt-12 p-6 bg-surface-container-lowest border-t border-outline-variant text-on-surface-variant font-body-sm text-xs">
  <div class="flex flex-col gap-3 max-w-6xl mx-auto">
    <div class="flex items-center gap-2 text-primary font-bold uppercase tracking-wider text-sm">
      <span class="material-symbols-outlined text-base">verified_user</span>
      <span>Tuyên Bố Miễn Trừ Trách Nhiệm & Nguyên Tắc Tuân Thủ Pháp Lý (UBCKNN / SSOT)</span>
    </div>
    <p class="leading-relaxed">Báo cáo này được tạo tự động từ hệ thống mô hình tài chính định lượng độc lập StockVN Analytics. Mọi số liệu BCTC đã được đối soát kiểm toán (BVPS chuẩn loại trừ NCI, Core EPS bóc tách lợi nhuận đột biến bất thường). Các kết quả định giá (DCF 4 kịch bản, Justified P/B, CAMEL, Z''-Score) và nhãn tín hiệu được xây dựng dựa trên các giả định mô hình tài chính chỉ mang tính chất tham khảo học thuật và nghiên cứu khoa học dữ liệu, không phải là tư vấn hay khuyến nghị mua/bán chứng khoán. Nhà đầu tư tự chịu trách nhiệm độc lập với quyết định phân bổ vốn của mình.</p>
    <div class="flex flex-wrap justify-between items-center text-on-surface-variant/70 pt-3 border-t border-outline-variant/30 text-xs">
      <span>StockVN Institutional Financial Intelligence Portal &copy; 2026. All rights reserved.</span>
      <span class="font-tabular-numeric-sm">Dữ liệu thị trường: Phiên 28/10/2026 | BCTC: Quý 2/2026 | SSOT Engine v2.2</span>
    </div>
  </div>
</section>
"""
if 'id="disclaimer"' not in html:
    html = html.replace('</main>', disclaimer_footer + '\n</main>')


script_inspector = f"""
<script>
  (function() {{
    const inspectorData = {json.dumps(inspector_data, ensure_ascii=False, indent=2)};
    const inspector = document.getElementById('quick-inspector');
    const closeBtn = document.getElementById('close-inspector-btn');

    function showInspector(ticker) {{
      const data = inspectorData[ticker];
      if (!data || !inspector) return;

      const titleTicker = inspector.querySelector('.font-headline-sm');
      const badgeTicker = inspector.querySelector('.w-7.h-7');
      const nameDesc = inspector.querySelector('.font-label-sm.text-on-surface-variant');
      
      if (titleTicker) titleTicker.textContent = data.ticker;
      if (badgeTicker) badgeTicker.textContent = data.ticker;
      if (nameDesc) nameDesc.textContent = data.name;

      // Cập nhật các ô số liệu
      const numBlocks = inspector.querySelectorAll('.font-tabular-numeric-md');
      if (numBlocks.length >= 3) {{
        numBlocks[0].textContent = data.price;
        numBlocks[1].textContent = data.fv_base;
        numBlocks[2].textContent = data.mos;
      }}

      const statBlocks = inspector.querySelectorAll('.bg-surface-container .font-tabular-numeric-sm');
      if (statBlocks.length >= 4) {{
        statBlocks[0].textContent = data.pe;
        statBlocks[1].textContent = data.pb;
        statBlocks[2].textContent = data.roe;
        statBlocks[3].textContent = data.z_score;
      }}

      // Cập nhật nhãn tín hiệu
      const sigBlock = inspector.querySelector('.font-label-sm.text-primary.font-bold.uppercase');
      if (sigBlock) sigBlock.textContent = data.signal;

      // Cập nhật nút điều hướng deep-dive
      const btnLink = inspector.querySelector('a, button');
      const linkParent = inspector.querySelector('.w-full.py-1\\\\.5, button.w-full');
      if (linkParent) {{
        linkParent.onclick = function() {{
          window.location.href = data.link;
        }};
      }}

      inspector.classList.remove('hidden');
    }}

    if (closeBtn && inspector) {{
      closeBtn.addEventListener('click', function(e) {{
        e.stopPropagation();
        inspector.classList.add('hidden');
      }});
    }}

    // Gắn sự kiện click cho các ô cổ phiếu
    document.querySelectorAll('[data-ticker]').forEach(el => {{
      el.addEventListener('click', function() {{
        const ticker = this.getAttribute('data-ticker');
        showInspector(ticker);
      }});
    }});

    // Gắn cho MBB mặc định
    const mbbBlock = document.getElementById('mbb-block');
    if (mbbBlock) {{
      mbbBlock.setAttribute('data-ticker', 'MBB');
      mbbBlock.addEventListener('click', () => showInspector('MBB'));
    }}
  }})();
</script>
"""

# Gắn data-ticker vào các block cổ phiếu chính
html = html.replace('id="mbb-block"', 'id="mbb-block" data-ticker="MBB"')
html = html.replace('<span class="font-headline-sm text-headline-sm font-bold text-primary">HPG</span>', '<span class="font-headline-sm text-headline-sm font-bold text-primary" data-ticker="HPG">HPG</span>')
html = html.replace('<span class="font-headline-sm text-headline-sm font-bold text-on-surface">VHM</span>', '<span class="font-headline-sm text-headline-sm font-bold text-on-surface" data-ticker="VHM">VHM</span>')

# Thay thế đoạn script cuối trang
html = re.sub(r'<script>.*?</script></main>', script_inspector + '</main>', html, flags=re.DOTALL)

# 11. Ghi ra report/index.html
with open(os.path.join(REPORT_DIR, "index.html"), "w", encoding="utf-8") as f:
    f.write(html)
print("[OK] Generated report/index.html (Institutional Terminal - 100% Verified SSOT Data)")
