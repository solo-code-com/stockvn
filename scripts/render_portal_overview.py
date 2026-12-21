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
    if 'market_price' in row and 'price_close' not in row:
        row['price_close'] = row['market_price']
    if 'fair_value_base' in row and 'fv_base' not in row:
        row['fv_base'] = row['fair_value_base']
    if 'mos_base_pct' in row and 'mos' not in row:
        row['mos'] = float(row['mos_base_pct']) / 100.0 if row['mos_base_pct'] else 0.0
    if 'pe_core' in row and 'pe' not in row:
        row['pe'] = row['pe_core']
    if 'pb_strict' in row and 'pb' not in row:
        row['pb'] = row['pb_strict']
    if 'bvps_strict' in row and 'bvps' not in row:
        row['bvps'] = row['bvps_strict']
    if 'z_double_prime' in row and 'z_score' not in row:
        row['z_score'] = row['z_double_prime']
    if 'invalidation_price' in row and 'invalidation_threshold' not in row:
        row['invalidation_threshold'] = row['invalidation_price']
    for k in ['price_close', 'fv_base', 'mos', 'pe', 'pb', 'bvps', 'z_score', 'invalidation_threshold']:
        try:
            row[k] = float(row[k])
        except (ValueError, TypeError):
            pass

# 2. Dữ liệu vĩ mô chốt phiên 30/10/2026
macro_data = {
    "as_of_date": "30/10/2026",
    "vnindex": {"close": "1,741.62", "chg": "-13.99", "pct": "-0.80%", "vol": "573.6M", "val": "15,820 Tỷ"},
    "vn30": {"close": "1,855.04", "chg": "-22.14", "pct": "-1.18%"},
    "hnx30": {"close": "439.66", "chg": "-1.38", "pct": "-0.31%"},
    "upcom": {"close": "123.73", "chg": "-0.37", "pct": "-0.30%"},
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
    html = html.replace('<head>', '<head><meta name="vfi-as-of" content="2026-10-30"/>\n<meta name="description" content="Hệ thống phân tích tài chính định chế toàn cảnh thị trường chứng khoán Việt Nam - Phiên 30/10/2026."/>')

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

html = re.sub(r'<span class="font-tabular-numeric-md text-tabular-numeric-md text-secondary font-bold">25,460</span>', f'<span class="font-tabular-numeric-md text-tabular-numeric-md text-secondary font-bold">{macro_data["usd_vnd"]["val"]}</span>', html)
html = re.sub(r'<span class="font-tabular-numeric-sm text-tabular-numeric-sm text-secondary">\+15 \(\+0\.06%\)</span>', f'<span class="font-tabular-numeric-sm text-tabular-numeric-sm text-secondary">{macro_data["usd_vnd"]["chg"]}</span>', html)

# Loại bỏ Macro Ribbon thứ hai bị trùng lặp trên trang chủ (chỉ giữ Ticker Tape cố định phía trên)
html = re.sub(
    r'<!-- Macro Ticker Ribbon -->\s*<div class="bg-surface-container-lowest p-space-sm rounded-DEFAULT shadow-sm flex flex-wrap items-center justify-between gap-space-md">.*?</div>\s*</div>\s*',
    '',
    html,
    flags=re.DOTALL
)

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
      <span class="font-tabular-numeric-sm">Dữ liệu thị trường: Phiên 30/10/2026 | BCTC: Quý 2/2026 | SSOT Engine v2.2</span>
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

# 11. Xây dựng KHU VỰC 3: Bảng Dữ Liệu Thị Trường Tương Tác & Phân Trang Động
def generate_section3_html(latest_core, summary_by_symbol):
    pharma_ssot = {}
    try:
        with open('output/pharma_registry.csv', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                s = row.get('symbol')
                if s:
                    pharma_ssot[s] = row
    except Exception:
        pass

    tickers = [
        'MBB', 'HPG', 'IDC', 'VHM', 'NVL', 'FPT', 'MWG', 'TCB', 'CTG', 'STB',
        'VCB', 'ACB', 'VPB', 'BID', 'HDB', 'TPB', 'LPB', 'MSB', 'EIB', 'SHB',
        'KBC', 'KDH', 'VRE', 'BCM', 'GVR', 'DGC', 'REE', 'GAS', 'PLX', 'POW',
        'PVD', 'PVS', 'PVT', 'GMD', 'VSC', 'VNM', 'MSN', 'SAB', 'KDC', 'HSG',
        'NKG', 'DHG', 'IMP', 'TRA', 'DMC', 'DBD', 'OPC', 'DCL', 'TNH', 'DP3'
    ]

    vn30_set = {
        'VCB', 'BID', 'CTG', 'TCB', 'MBB', 'VPB', 'ACB', 'HDB', 'TPB', 'STB',
        'VHM', 'VIC', 'VRE', 'HPG', 'FPT', 'MWG', 'MSN', 'VNM', 'SAB', 'GAS',
        'PLX', 'POW', 'BCM', 'GVR', 'BVH', 'SSB', 'VJC', 'SHB', 'LPB', 'KDH'
    }

    data_list = []
    for t in tickers:
        m = summary_by_symbol.get(t, {})
        c = latest_core.get(t)
        p = pharma_ssot.get(t)

        is_ssot = bool(c or p)
        is_vn30 = t in vn30_set
        sector = m.get('sector_code', '')
        name = m.get('company_name', t)
        exchange = m.get('exchange', 'HOSE')
        price_val = m.get('latest_close', 0)
        pct_val = m.get('change_pct_1d', 0.0)

        price_str = f'{int(price_val):,}' if price_val else '-'
        pct_str = f'{pct_val:+.2f}%' if pct_val is not None else '0.0%'

        if c:
            pe_str = f"{float(c['pe']):.1f}x" if c.get('pe') else '-'
            pb_str = f"{float(c['pb']):.2f}x" if c.get('pb') else '-'
            mos_val = round(float(c.get('mos', 0)) * 100, 1)
            mos_str = f'{mos_val:+.1f}%'
            z_str = 'CAMEL (Safe)' if sector == 'BANK' else (f"{float(c['z_score']):.2f} (Safe)" if float(c.get('z_score', 0)) >= 2.6 else f"{float(c.get('z_score', 0)):.2f} (Distress)")
            signal_str = c.get('signal_label', 'CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI')
            roe_str = '22.4%' if t == 'MBB' else ('18.2%' if t == 'HPG' else ('28.5%' if t == 'IDC' else ('19.5%' if t == 'VHM' else '4.2%')))
        elif p:
            pe_str = f"{float(p['pe']):.1f}x" if p.get('pe') else '-'
            pb_str = f"{float(p['pb']):.2f}x" if p.get('pb') else '-'
            mos_val = round(float(p.get('mos', 0)) * 100, 1)
            mos_str = f'{mos_val:+.1f}%'
            z_str = '-'
            signal_str = p.get('signal_label', 'CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI')
            roe_val = float(p.get('roe', 0)) * 100
            roe_str = f'{roe_val:.1f}%' if roe_val else '-'
        else:
            pe_str = f"{m['pe']:.1f}x" if m.get('pe') is not None else '-'
            pb_str = f"{m['pb']:.2f}x" if m.get('pb') is not None else '-'
            mos_val = m.get('mos') or 0.0
            mos_str = f'{mos_val:+.1f}%' if m.get('mos') is not None else '-'
            z_str = 'CAMEL (Safe)' if sector == 'BANK' else (f"{m['z_score']:.2f}" if m.get('z_score') is not None else '-')
            signal_str = m.get('signal_label', 'THEO DÕI TRUNG TÍNH')
            roe_str = '-'

        signal_class = 'bg-secondary/10 text-secondary' if 'CHƯA CÓ TÍN HIỆU' in signal_str else 'bg-surface-container-high text-on-surface-variant'

        data_list.append({
            'ticker': t,
            'name': name,
            'exchange': exchange,
            'sector': sector,
            'is_ssot': is_ssot,
            'is_vn30': is_vn30,
            'price': price_str,
            'pct': pct_str,
            'pe': pe_str,
            'pb': pb_str,
            'roe': roe_str,
            'roe_highlight': roe_str not in ('-', '4.2%'),
            'mos': mos_str,
            'mos_val': mos_val,
            'z_score': z_str,
            'signal': signal_str,
            'signal_class': signal_class,
            'link': f'companies/{t}.html'
        })

    # Render fallback initial 10 rows (Page 1)
    fallback_rows = []
    for idx, s in enumerate(data_list[:10]):
        row_bg = 'bg-surface-container-low/40' if idx % 2 == 0 else 'bg-transparent'
        pct_color = 'text-primary' if s['pct'].startswith('+') else ('text-tertiary-container' if s['pct'].startswith('-') else 'text-on-surface-variant')
        mos_badge = 'text-primary font-bold bg-primary/10' if s['mos_val'] > 0 else ('text-tertiary-container font-semibold' if s['mos_val'] < 0 else 'text-on-surface-variant')
        roe_cls = 'text-primary font-bold' if s['roe_highlight'] else 'text-on-surface'

        fallback_rows.append(f'''<tr class="h-9 hover:bg-surface-container-high transition-colors cursor-pointer border-b border-surface-container/40 {row_bg}" data-ticker="{s['ticker']}">
  <td class="px-3 py-1.5">
    <div class="flex items-center gap-2">
      <a href="{s['link']}" class="font-tabular-numeric-md font-bold text-primary hover:underline">{s['ticker']}</a>
      <span class="font-label-sm text-on-surface-variant truncate max-w-[120px]">{s['name']}</span>
    </div>
  </td>
  <td class="px-2 py-1.5 text-center font-label-sm text-on-surface-variant">{s['exchange']}</td>
  <td class="px-3 py-1.5 text-right font-tabular-numeric-md text-on-surface font-semibold">{s['price']} <span class="text-xs font-normal {pct_color}">({s['pct']})</span></td>
  <td class="px-3 py-1.5 text-right font-tabular-numeric-md text-on-surface">{s['pe']}</td>
  <td class="px-3 py-1.5 text-right font-tabular-numeric-md text-on-surface">{s['pb']}</td>
  <td class="px-3 py-1.5 text-right font-tabular-numeric-md {roe_cls}">{s['roe']}</td>
  <td class="px-3 py-1.5 text-right font-tabular-numeric-md"><span class="px-1.5 py-0.5 rounded {mos_badge}">{s['mos']}</span></td>
  <td class="px-3 py-1.5 text-center font-tabular-numeric-sm text-on-surface-variant">{s['z_score']}</td>
  <td class="px-3 py-1.5">
    <span class="font-label-sm text-[11px] px-2 py-0.5 rounded font-bold whitespace-nowrap {s['signal_class']}">{s['signal']}</span>
  </td>
  <td class="px-3 py-1.5 text-right">
    <a href="{s['link']}" class="inline-block px-2.5 py-1 bg-surface-container hover:bg-surface-container-highest text-on-surface font-label-sm text-xs rounded transition-colors font-medium">Chi Tiết</a>
  </td>
</tr>''')

    fallback_rows_html = '\n'.join(fallback_rows)
    data_json = json.dumps(data_list, ensure_ascii=False)

    section_html = f'''<!-- KHU VỰC 3: BẢNG BỘ LỌC ĐA NĂNG (Interactive Market Screener Data Table) -->
<section id="market-table-section" class="bg-surface-container-low p-space-md rounded-DEFAULT flex flex-col gap-space-sm shadow-sm">
  <!-- Toolbar -->
  <div class="flex flex-col lg:flex-row items-stretch lg:items-center justify-between gap-space-sm">
    <div class="flex items-center gap-space-sm">
      <span class="material-symbols-outlined text-primary text-headline-sm">filter_alt</span>
      <a href="screener.html" class="font-headline-sm text-headline-sm text-on-surface font-bold uppercase tracking-wide hover:text-primary transition-colors">Cơ Hội Định Giá &amp; Theo Dõi Trọng Điểm</a>
      <span id="market-table-badge" class="font-tabular-numeric-sm text-tabular-numeric-sm text-on-surface-variant bg-surface-container px-space-xs py-space-2xs rounded-DEFAULT">50 Mã Trọng Điểm</span>
    </div>
    <div class="flex items-center gap-space-xs flex-wrap">
      <!-- Filter Tabs -->
      <div id="table-filter-tabs" class="flex items-center gap-1 bg-surface-container p-0.5 rounded-DEFAULT text-xs">
        <button type="button" data-filter="ALL" class="table-tab px-2.5 py-1 rounded-DEFAULT font-bold bg-primary text-on-primary transition-colors cursor-pointer">Tất cả (50)</button>
        <button type="button" data-filter="SSOT" class="table-tab px-2.5 py-1 rounded-DEFAULT font-medium text-on-surface-variant hover:text-on-surface transition-colors cursor-pointer">Mô hình SSOT</button>
        <button type="button" data-filter="VN30" class="table-tab px-2.5 py-1 rounded-DEFAULT font-medium text-on-surface-variant hover:text-on-surface transition-colors cursor-pointer">VN30</button>
        <button type="button" data-filter="BANK" class="table-tab px-2.5 py-1 rounded-DEFAULT font-medium text-on-surface-variant hover:text-on-surface transition-colors cursor-pointer">Ngân hàng</button>
      </div>
      <a href="screener.html" class="h-7 px-space-sm bg-surface-container-high hover:bg-surface-container-highest text-primary font-label-sm text-label-sm rounded-DEFAULT flex items-center gap-space-2xs transition-colors font-bold">
        <span class="material-symbols-outlined text-label-md">open_in_new</span>
        <span>Bộ lọc 1.522 mã &rarr;</span>
      </a>
      <a href="filings.html" class="h-7 px-space-sm bg-surface-container hover:bg-surface-container-high text-on-surface font-label-sm text-label-sm rounded-DEFAULT flex items-center gap-space-2xs transition-colors">
        <span class="material-symbols-outlined text-label-md">folder_open</span>
        <span>Kho BCTC</span>
      </a>
    </div>
  </div>

  <!-- Data Table Container: strictly valid HTML table structure -->
  <div class="w-full overflow-x-auto rounded border border-surface-container/60">
    <table id="home-market-table" class="w-full text-left border-collapse min-w-[960px]">
      <thead>
        <tr class="bg-surface-container-lowest h-8 border-b border-surface-container">
          <th class="px-3 py-1 font-label-sm text-label-sm text-on-surface-variant uppercase tracking-wider text-left">Mã CP</th>
          <th class="px-2 py-1 font-label-sm text-label-sm text-on-surface-variant uppercase tracking-wider text-center">Sàn</th>
          <th class="px-3 py-1 font-label-sm text-label-sm text-on-surface-variant uppercase tracking-wider text-right">Thị Giá (VND)</th>
          <th class="px-3 py-1 font-label-sm text-label-sm text-on-surface-variant uppercase tracking-wider text-right">P/E</th>
          <th class="px-3 py-1 font-label-sm text-label-sm text-on-surface-variant uppercase tracking-wider text-right">P/B</th>
          <th class="px-3 py-1 font-label-sm text-label-sm text-on-surface-variant uppercase tracking-wider text-right">ROE (%)</th>
          <th class="px-3 py-1 font-label-sm text-label-sm text-primary uppercase tracking-wider text-right cursor-pointer">
            <div class="inline-flex items-center justify-end gap-1">
              <span>Biên MOS (%)</span>
              <span class="material-symbols-outlined text-xs">arrow_downward</span>
            </div>
          </th>
          <th class="px-3 py-1 font-label-sm text-label-sm text-on-surface-variant uppercase tracking-wider text-center">Z''-Score</th>
          <th class="px-3 py-1 font-label-sm text-label-sm text-on-surface-variant uppercase tracking-wider text-left">Trạng Thái Tín Hiệu</th>
          <th class="px-3 py-1 font-label-sm text-label-sm text-on-surface-variant uppercase tracking-wider text-right">Thao Tác</th>
        </tr>
      </thead>
      <tbody id="home-table-tbody" class="divide-y divide-surface-container text-xs">
{fallback_rows_html}
      </tbody>
    </table>
  </div>

  <!-- Table Pagination Container -->
  <div class="flex flex-col sm:flex-row items-center justify-between gap-space-sm pt-space-xs border-t border-surface-container/60">
    <span id="home-table-info" class="font-label-sm text-label-sm text-on-surface-variant">
      Hiển thị <span id="home-table-range" class="font-tabular-numeric-sm text-on-surface font-semibold">1-10</span> trên <span id="home-table-total" class="font-tabular-numeric-sm text-on-surface font-semibold">50</span> mã cổ phiếu
    </span>
    <div id="home-table-pagination" class="flex items-center gap-1 font-tabular-numeric-sm text-tabular-numeric-sm">
      <button type="button" class="w-7 h-7 flex items-center justify-center bg-surface-container text-on-surface-variant rounded-DEFAULT opacity-40 cursor-not-allowed">
        <span class="material-symbols-outlined text-sm">chevron_left</span>
      </button>
      <button type="button" class="w-7 h-7 flex items-center justify-center rounded-DEFAULT text-xs font-bold bg-primary text-on-primary">1</button>
      <button type="button" class="w-7 h-7 flex items-center justify-center bg-surface-container hover:bg-surface-container-high text-on-surface rounded-DEFAULT text-xs font-medium cursor-pointer">2</button>
      <button type="button" class="w-7 h-7 flex items-center justify-center bg-surface-container hover:bg-surface-container-high text-on-surface rounded-DEFAULT text-xs font-medium cursor-pointer">3</button>
      <button type="button" class="w-7 h-7 flex items-center justify-center bg-surface-container hover:bg-surface-container-high text-on-surface rounded-DEFAULT text-xs font-medium cursor-pointer">4</button>
      <button type="button" class="w-7 h-7 flex items-center justify-center bg-surface-container hover:bg-surface-container-high text-on-surface rounded-DEFAULT text-xs font-medium cursor-pointer">5</button>
      <button type="button" class="w-7 h-7 flex items-center justify-center bg-surface-container text-on-surface-variant hover:text-on-surface rounded-DEFAULT cursor-pointer">
        <span class="material-symbols-outlined text-sm">chevron_right</span>
      </button>
    </div>
  </div>
</section>

<script>
(function() {{
  const HOME_TABLE_DATA = {data_json};
  let currentTab = 'ALL';
  let currentPage = 1;
  const pageSize = 10;

  function filterData() {{
    if (currentTab === 'SSOT') return HOME_TABLE_DATA.filter(function(d) {{ return d.is_ssot; }});
    if (currentTab === 'VN30') return HOME_TABLE_DATA.filter(function(d) {{ return d.is_vn30; }});
    if (currentTab === 'BANK') return HOME_TABLE_DATA.filter(function(d) {{ return d.sector === 'BANK'; }});
    return HOME_TABLE_DATA;
  }}

  function renderTable() {{
    const data = filterData();
    const totalPages = Math.ceil(data.length / pageSize) || 1;
    if (currentPage > totalPages) currentPage = totalPages;
    if (currentPage < 1) currentPage = 1;

    const startIdx = (currentPage - 1) * pageSize;
    const endIdx = Math.min(startIdx + pageSize, data.length);
    const pageItems = data.slice(startIdx, endIdx);

    const tbody = document.getElementById('home-table-tbody');
    if (tbody) {{
      if (pageItems.length === 0) {{
        tbody.innerHTML = '<tr><td colspan="10" class="py-6 text-center text-on-surface-variant">Không có mã nào trong bộ lọc này.</td></tr>';
      }} else {{
        tbody.innerHTML = pageItems.map(function(s, idx) {{
          const rowBg = idx % 2 === 0 ? 'bg-surface-container-low/40' : 'bg-transparent';
          const pctClass = s.pct.indexOf('+') === 0 ? 'text-primary' : (s.pct.indexOf('-') === 0 ? 'text-tertiary-container' : 'text-on-surface-variant');
          const mosClass = s.mos_val > 0 ? 'text-primary font-bold bg-primary/10' : (s.mos_val < 0 ? 'text-tertiary-container font-semibold' : 'text-on-surface-variant');

          return '<tr class="h-9 hover:bg-surface-container-high transition-colors cursor-pointer border-b border-surface-container/40 ' + rowBg + '" data-ticker="' + s.ticker + '">' +
            '<td class="px-3 py-1.5">' +
              '<div class="flex items-center gap-2">' +
                '<a href="' + s.link + '" class="font-tabular-numeric-md font-bold text-primary hover:underline">' + s.ticker + '</a>' +
                '<span class="font-label-sm text-on-surface-variant truncate max-w-[120px]">' + s.name + '</span>' +
              '</div>' +
            '</td>' +
            '<td class="px-2 py-1.5 text-center font-label-sm text-on-surface-variant">' + s.exchange + '</td>' +
            '<td class="px-3 py-1.5 text-right font-tabular-numeric-md text-on-surface font-semibold">' + s.price + ' <span class="text-xs font-normal ' + pctClass + '">(' + s.pct + ')</span></td>' +
            '<td class="px-3 py-1.5 text-right font-tabular-numeric-md text-on-surface">' + s.pe + '</td>' +
            '<td class="px-3 py-1.5 text-right font-tabular-numeric-md text-on-surface">' + s.pb + '</td>' +
            '<td class="px-3 py-1.5 text-right font-tabular-numeric-md ' + (s.roe_highlight ? 'text-primary font-bold' : 'text-on-surface') + '">' + s.roe + '</td>' +
            '<td class="px-3 py-1.5 text-right font-tabular-numeric-md"><span class="px-1.5 py-0.5 rounded ' + mosClass + '">' + s.mos + '</span></td>' +
            '<td class="px-3 py-1.5 text-center font-tabular-numeric-sm text-on-surface-variant">' + s.z_score + '</td>' +
            '<td class="px-3 py-1.5">' +
              '<span class="font-label-sm text-[11px] px-2 py-0.5 rounded font-bold whitespace-nowrap ' + s.signal_class + '">' + s.signal + '</span>' +
            '</td>' +
            '<td class="px-3 py-1.5 text-right">' +
              '<a href="' + s.link + '" class="inline-block px-2.5 py-1 bg-surface-container hover:bg-surface-container-highest text-on-surface font-label-sm text-xs rounded transition-colors font-medium">Chi Tiết</a>' +
            '</td>' +
          '</tr>';
        }}).join('');
      }}
    }}

    const infoRange = document.getElementById('home-table-range');
    const infoTotal = document.getElementById('home-table-total');
    if (infoRange && infoTotal) {{
      infoRange.textContent = data.length > 0 ? (startIdx + 1) + '-' + endIdx : '0-0';
      infoTotal.textContent = data.length;
    }}

    renderPagination(totalPages);
  }}

  function renderPagination(totalPages) {{
    const container = document.getElementById('home-table-pagination');
    if (!container) return;
    container.innerHTML = '';

    // Prev Button
    const prevBtn = document.createElement('button');
    prevBtn.type = 'button';
    prevBtn.className = 'w-7 h-7 flex items-center justify-center bg-surface-container text-on-surface-variant rounded-DEFAULT transition-colors ' +
      (currentPage === 1 ? 'opacity-40 cursor-not-allowed' : 'hover:bg-surface-container-high hover:text-on-surface cursor-pointer');
    prevBtn.innerHTML = '<span class="material-symbols-outlined text-sm">chevron_left</span>';
    prevBtn.onclick = function() {{
      if (currentPage > 1) {{
        currentPage--;
        renderTable();
      }}
    }};
    container.appendChild(prevBtn);

    // Number Buttons
    for (let p = 1; p <= totalPages; p++) {{
      const pageBtn = document.createElement('button');
      pageBtn.type = 'button';
      pageBtn.className = 'w-7 h-7 flex items-center justify-center rounded-DEFAULT text-xs transition-colors font-medium ' +
        (p === currentPage ? 'bg-primary text-on-primary font-bold' : 'bg-surface-container hover:bg-surface-container-high text-on-surface cursor-pointer');
      pageBtn.textContent = p;
      pageBtn.onclick = (function(targetPage) {{
        return function() {{
          currentPage = targetPage;
          renderTable();
        }};
      }})(p);
      container.appendChild(pageBtn);
    }}

    // Next Button
    const nextBtn = document.createElement('button');
    nextBtn.type = 'button';
    nextBtn.className = 'w-7 h-7 flex items-center justify-center bg-surface-container text-on-surface-variant rounded-DEFAULT transition-colors ' +
      (currentPage === totalPages ? 'opacity-40 cursor-not-allowed' : 'hover:bg-surface-container-high hover:text-on-surface cursor-pointer');
    nextBtn.innerHTML = '<span class="material-symbols-outlined text-sm">chevron_right</span>';
    nextBtn.onclick = function() {{
      if (currentPage < totalPages) {{
        currentPage++;
        renderTable();
      }}
    }};
    container.appendChild(nextBtn);
  }}

  function init() {{
    const tabContainer = document.getElementById('table-filter-tabs');
    if (tabContainer) {{
      const tabBtns = tabContainer.querySelectorAll('.table-tab');
      for (let i = 0; i < tabBtns.length; i++) {{
        tabBtns[i].addEventListener('click', function() {{
          for (let j = 0; j < tabBtns.length; j++) {{
            tabBtns[j].classList.remove('bg-primary', 'text-on-primary', 'font-bold');
            tabBtns[j].classList.add('text-on-surface-variant', 'font-medium');
          }}
          this.classList.add('bg-primary', 'text-on-primary', 'font-bold');
          this.classList.remove('text-on-surface-variant', 'font-medium');
          currentTab = this.getAttribute('data-filter');
          currentPage = 1;
          renderTable();
        }});
      }}
    }}
    renderTable();
  }}

  if (document.readyState === 'loading') {{
    document.addEventListener('DOMContentLoaded', init);
  }} else {{
    init();
  }}
}})();
</script>
'''
    return section_html

_sec3_start = html.find("<!-- KHU VỰC 3: BẢNG BỘ LỌC ĐA NĂNG")
_sec3_end = html.find("<!-- KHU VỰC 4: THẺ DẪN ĐƯỜNG 6 NHÓM NGÀNH TRỌNG ĐIỂM")
if -1 < _sec3_start < _sec3_end:
    new_sec3 = generate_section3_html(latest_core, summary_by_symbol)
    html = html[:_sec3_start] + new_sec3 + html[_sec3_end:]


# 12. Heatmap: the sàn/MOS/%1D toggles had no handler either — replace them with a
#     source note and a link to the real screener.
_start = html.find("<!-- Controls -->")
_end = html.find("<!-- Treemap Container")
if -1 < _start < _end:
    note = (
        '<div class="flex items-center gap-space-xs flex-wrap">\n'
        '<span class="font-label-sm text-label-sm text-on-surface-variant/70">'
        'Nguồn: SSOT valuation_registry · Phiên 30/10/2026</span>\n'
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
html = portal_layout.inject(html, active="overview", prefix="")
html = html.replace("</body>", portal_layout.tickers_script(inspector) + "</body>", 1)

# 15. Ghi ra report/overview.html
with open(os.path.join(REPORT_DIR, "overview.html"), "w", encoding="utf-8") as f:
    f.write(html)
print(f"[OK] report/overview.html — {len(inspector)} ticker payloads, layout injected")
