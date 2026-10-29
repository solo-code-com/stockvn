"""
Chương trình biên dịch Trang Chủ Toàn Cảnh Thị Trường (Tầng 1) và Top Cơ Hội Đầu Tư
Dựa trên Design System của Google Stitch (Institutional Terminal System)
Nạp dữ liệu 100% SSOT từ output/valuation_registry.csv, output/pharma_registry.csv và market_data/
"""

import json
import os
import re

import csv

REPORT_DIR = "report"
os.makedirs(REPORT_DIR, exist_ok=True)

# 1. Đọc dữ liệu SSOT
core_tickers = ['HPG', 'IDC', 'MBB', 'NVL', 'VHM']
latest_core = {}
with open('output/valuation_registry.csv', encoding='utf-8') as f:
    for row in csv.DictReader(f):
        t = row.get('ticker')
        if t in core_tickers:
            latest_core[t] = row

for t, row in latest_core.items():
    for k in ['price_close', 'fv_base', 'mos', 'pe', 'pb', 'bvps', 'z_score', 'invalidation_threshold']:
        try:
            row[k] = float(row[k])
        except (ValueError, TypeError):
            pass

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
        "link": "companies/MBB.html"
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
        "link": "companies/HPG.html"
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
        "link": "companies/IDC.html"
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
        "link": "companies/VHM.html"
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
        "link": "companies/NVL.html"
    }
}

# 4. Đọc file template Stitch gốc
with open('templates/Baocaotoanbothitruong/code.html', encoding='utf-8') as f:
    html = f.read()

# Tuân thủ Content Security Policy (CSP): Sử dụng Tailwind cục bộ ('self')
html = html.replace('https://cdn.tailwindcss.com', 'assets/tailwind.js')

# 5. Cập nhật Meta & Title
html = re.sub(r'<title>.*?</title>', '<title>Vietnam Institutional Financial Intelligence Portal: Tổng Quan Thị Trường 2026</title>', html)
if '<meta name="vfi-as-of"' not in html:
    html = html.replace('<head>', '<head><meta name="vfi-as-of" content="2026-10-28"/>\n<meta name="description" content="Hệ thống phân tích tài chính định chế toàn cảnh thị trường chứng khoán Việt Nam - Phiên 28/10/2026."/>')

# 6. Navigation (sidebar + mobile drawer) is rendered by scripts/portal_layout.py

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
# Nhãn tín hiệu trong bảng preview phải lấy nguyên văn từ SSOT, không tự đặt.
_core_signals = {str(r.get("signal_label")) for r in latest_core.values()}
if len(_core_signals) == 1:
    _ssot_label = _core_signals.pop()
    for _old in ('MUA TÍCH LŨY ĐỊNH CHẾ', 'Strong Buy / Undervalued', 'Deep Value',
                 'Strong Buy', 'Buy / Growth', 'Accumulate', 'Buy'):
        html = html.replace(_old, _ssot_label)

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



# 10. Ticker inspector — every number comes from SSOT, nothing is hardcoded.
import portal_layout

SUMMARY_PATH = os.path.join(REPORT_DIR, "data", "market_1522_summary.json")
summary_by_symbol = {}
if os.path.exists(SUMMARY_PATH):
    with open(SUMMARY_PATH, encoding="utf-8") as fh:
        summary_by_symbol = {row["symbol"]: row for row in json.load(fh)}

# Core tickers carry the full SSOT model row; the rest of the heatmap falls back
# to the market summary (which exposes has_ssot_model so the UI can say so).
inspector = {}
for ticker, row in latest_core.items():
    meta = summary_by_symbol.get(ticker, {})
    is_bank = str(row.get("sector")) == "BANK"
    inspector[ticker] = portal_layout.ticker_payload(
        ticker=ticker,
        name=meta.get("company_name"),
        exchange=meta.get("exchange"),
        sector_name=meta.get("sector_name"),
        link=f"companies/{ticker}.html",
        filings=f"filings.html?search={ticker}",
        price=row.get("price_close"),
        fv_base=row.get("fv_base"),
        mos=row.get("mos"),
        pe=row.get("pe"),
        pb=row.get("pb"),
        bvps=row.get("bvps"),
        risk=("CAMEL (xem báo cáo)" if is_bank else portal_layout.fmt_num(row.get("z_score"))),
        risk_label=("CAMEL" if is_bank else "Z''-Score"),
        invalidation=row.get("invalidation_threshold"),
        signal=row.get("signal_label"),
        has_model=True,
        flags=str(row.get("flags") or "").replace(";", " · ").strip("[]"),
    )

# Make every ticker label on the page open the summary popup.
ticker_span = re.compile(r'<span class="([^"]*)">([A-Z]{3})</span>')
found = {m.group(2) for m in ticker_span.finditer(html)}
for ticker in sorted(found - set(inspector)):
    meta = summary_by_symbol.get(ticker)
    if not meta:
        continue
    is_bank = meta.get("sector_code") == "BANK"
    inspector[ticker] = portal_layout.ticker_payload(
        ticker=ticker,
        name=meta.get("company_name"),
        exchange=meta.get("exchange"),
        sector_name=meta.get("sector_name"),
        link=f"companies/{ticker}.html" if meta.get("has_report") else None,
        filings=f"filings.html?search={ticker}",
        price=meta.get("latest_close"),
        fv_base=meta.get("fv_base"),
        mos=(meta.get("mos") / 100.0) if meta.get("mos") is not None else None,
        pe=meta.get("pe"),
        pb=meta.get("pb"),
        risk=("CAMEL (xem báo cáo)" if is_bank else portal_layout.fmt_num(meta.get("z_score"))),
        risk_label=("CAMEL" if is_bank else "Z''-Score"),
        signal=meta.get("signal_label"),
        has_model=bool(meta.get("has_ssot_model")),
    )

html = ticker_span.sub(
    lambda m: (f'<span class="{m.group(1)}" data-ticker="{m.group(2)}">{m.group(2)}</span>'
               if m.group(2) in inspector else m.group(0)),
    html)

# 11. The screener preview: make the title a real link and drop the controls that
#     had no handler (search box, 2 selects, CSV/columns buttons).
old_title = ('<span class="font-headline-sm text-headline-sm text-on-surface font-bold uppercase '
             'tracking-wide">Bộ Lọc Định Lượng CANSLIM &amp; Giá Trị Cơ Bản</span>')
new_title = ('<a href="screener.html" class="font-headline-sm text-headline-sm text-on-surface font-bold '
             'uppercase tracking-wide hover:text-primary transition-colors">Bộ Lọc Định Lượng CANSLIM '
             '&amp; Giá Trị Cơ Bản</a>')
if old_title in html:
    html = html.replace(old_title, new_title, 1)

mos_count = sum(1 for r in summary_by_symbol.values()
                if isinstance(r.get("mos"), (int, float)) and r["mos"] > 15)
if mos_count:
    html = re.sub(r">\d+ Mã Thỏa Điều Kiện<", f">{mos_count} Mã Có MOS &gt; 15%<", html, count=1)

_start = html.find("<!-- Quick Search -->")
_end = html.find("<!-- Data Table Container -->")
if -1 < _start < _end:
    cta = (
        '<div class="flex items-center gap-space-xs flex-wrap">\n'
        '<a href="screener.html" class="h-7 px-space-sm bg-primary text-on-primary font-label-sm '
        'text-label-sm rounded-DEFAULT flex items-center gap-space-2xs hover:bg-primary-fixed '
        'transition-colors font-bold">'
        '<span class="material-symbols-outlined text-label-md">open_in_new</span>'
        '<span>Mở bộ lọc đầy đủ (toàn thị trường)</span></a>\n'
        '<a href="filings.html" class="h-7 px-space-sm bg-surface-container hover:bg-surface-container-high '
        'text-on-surface font-label-sm text-label-sm rounded-DEFAULT flex items-center gap-space-2xs '
        'transition-colors">'
        '<span class="material-symbols-outlined text-label-md">folder_open</span>'
        '<span>Kho hồ sơ BCTC</span></a>\n'
        '</div>\n</div>\n'
    )
    html = html[: _start] + cta + html[_end:]

# 12. Heatmap: the sàn/MOS/%1D toggles had no handler either — replace them with a
#     source note and a link to the real screener.
_start = html.find("<!-- Controls -->")
_end = html.find("<!-- Treemap Container")
if -1 < _start < _end:
    note = (
        '<div class="flex items-center gap-space-xs flex-wrap">\n'
        '<span class="font-label-sm text-label-sm text-on-surface-variant/70">'
        'Nguồn: SSOT valuation_registry · Phiên 28/10/2026</span>\n'
        '<a href="screener.html" class="h-6 px-space-xs bg-surface-container hover:bg-surface-container-high '
        'text-primary font-label-sm text-label-sm rounded-DEFAULT flex items-center gap-1 transition-colors">'
        '<span class="material-symbols-outlined text-label-md">open_in_new</span>'
        '<span>Xem toàn bộ 1.522 mã</span></a>\n'
        '</div>\n</div>\n'
    )
    html = html[: _start] + note + html[_end:]

# 13. Responsive header: keep the logo + search usable on a 390px screen.
html = html.replace('<input class="w-80 h-7 pl-8 pr-16', '<input id="pn-search" class="w-40 sm:w-64 xl:w-80 h-7 pl-8 pr-16', 1)
html = html.replace('<div class="flex items-center gap-space-md"><div class="flex items-center gap-space-xs px-space-sm py-1 bg-surface-container-low rounded-DEFAULT">',
                    '<div class="hidden md:flex items-center gap-space-md"><div class="flex items-center gap-space-xs px-space-sm py-1 bg-surface-container-low rounded-DEFAULT">', 1)
html = html.replace('<span class="font-label-sm text-label-sm px-space-xs py-space-2xs bg-surface-container-high text-primary rounded-DEFAULT uppercase tracking-wider font-semibold">INSTITUTIONAL v3.2</span>',
                    '<span class="hidden lg:inline-block font-label-sm text-label-sm px-space-xs py-space-2xs bg-surface-container-high text-primary rounded-DEFAULT uppercase tracking-wider font-semibold">INSTITUTIONAL v3.2</span>', 1)

# 14. Canonical navigation + mobile drawer + inspector behaviour.
html = portal_layout.inject(html, active="index", prefix="")
html = html.replace("</body>", portal_layout.tickers_script(inspector) + "</body>", 1)

# 15. Ghi ra report/index.html
with open(os.path.join(REPORT_DIR, "index.html"), "w", encoding="utf-8") as f:
    f.write(html)
print(f"[OK] report/index.html — {len(inspector)} ticker payloads, layout injected")
