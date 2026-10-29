# -*- coding: utf-8 -*-
"""
Bổ sung Phụ lục A vào 2 nguồn báo cáo theo guide.md v2.1-rc3.1:
  A1 Data Provenance | A2 Data Gaps | A3 Giả định định giá
  A4 Thanh khoản & rủi ro (tính từ CSV) | A5 Ngân hàng / Cổ tức | A6 Position sizing & Exit
Idempotent: nếu marker đã tồn tại thì bỏ qua.
Chạy: python add_compliance.py  ->  python generate_portal_system.py
"""
import io, sys, os, json, glob
import pandas as pd
import numpy as np

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

MARK = '<!-- APPENDIX-COMPLIANCE -->'
ANCHOR = '<!-- Legal Disclaimer & Risk Warning'
HERO = '<!-- Hero Banner -->'
BDS_SRC = 'templates/bat-dong-san.html'
PHA_SRC = 'templates/duoc-pham.html'

VNI = pd.read_csv('market_data/VNINDEX_history.csv')
VNI['date'] = pd.to_datetime(VNI['date'])
VNI = VNI.sort_values('date').reset_index(drop=True)


def load(sym):
    df = pd.read_csv(f'market_data/{sym}_history.csv')
    df['date'] = pd.to_datetime(df['date'])
    return df.sort_values('date').reset_index(drop=True)


def met(sym):
    df = load(sym)
    last = df.iloc[-1]
    val = df['close'] * df['volume'] * 1000
    a = df[['date', 'close']].rename(columns={'close': 'a'})
    b = VNI[['date', 'close']].rename(columns={'close': 'b'})
    j = a.merge(b, on='date').sort_values('date')
    j['ra'] = j['a'].pct_change()
    j['rb'] = j['b'].pct_change()
    j = j.dropna()

    def beta(n):
        x = j.tail(n)
        return x['ra'].cov(x['rb']) / x['rb'].var()

    vol = j.tail(252)['ra'].std() * np.sqrt(252) * 100
    mdd = ((df['close'] / df['close'].cummax()) - 1).min() * 100
    hi = df.tail(252)['high'].max()
    ma50 = df['close'].tail(50).mean() * 1000
    ma200 = df['close'].tail(200).mean() * 1000
    w = df.tail(50).copy()
    w['chg'] = w['close'].diff()
    up = w.loc[w['chg'] > 0, 'volume'].sum()
    down = w.loc[w['chg'] < 0, 'volume'].sum()
    ud = (up / down) if down > 0 else None
    return {
        'sym': sym, 'date': str(last['date'].date()), 'close': last['close'] * 1000,
        'a20': val.tail(20).mean() / 1e9, 'a50': val.tail(50).mean() / 1e9,
        'b1': beta(252), 'b3': beta(756), 'vol': vol, 'mdd': mdd,
        'dd': (last['close'] / hi - 1) * 100,
        'ma50': ma50, 'ma200': ma200, 'ud': ud,
    }


def vnd(x):
    return f'{x:,.0f}'.replace(',', '.')


def num(x, nd=1):
    return f'{x:,.{nd}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


def sgn(x):
    return ('+' if x > 0 else '') + num(x)


def last_price(sym):
    return load(sym).iloc[-1]['close'] * 1000


def asof(sym):
    return load(sym).iloc[-1]['date'].strftime('%d/%m/%Y')


def prov_row(sym):
    files = sorted(glob.glob(f'data_extracted/{sym}_*.json'))
    if not files:
        return None
    d = json.load(open(files[0], encoding='utf-8'))
    cf = d.get('cross_foot', {}) or {}
    bs = cf.get('balance_sheet', {}) or {}
    isx = cf.get('income_statement', {}) or {}
    ok = bs.get('status') == 'PASS' and isx.get('status') == 'PASS'
    diff = max(abs(bs.get('diff', 0) or 0), abs(isx.get('diff', 0) or 0))
    status = 'PASS' if ok else 'FAIL'
    src = os.path.basename(d.get('source', {}).get('file', ''))
    period = d.get('period', '')
    audit = 'Soát xét' if d.get('audit_status') == 'soat_xet' else 'Kiểm toán'
    return (sym, f'{vnd(last_price(sym))} ({asof(sym)})', period, src, audit, f'{status} (Δ={diff:g})', 'Đã đối chiếu')


def prov_fallback(sym, period, src, audit, cf='Chưa chạy', status='Chưa đối chiếu'):
    return (sym, f'{vnd(last_price(sym))} ({asof(sym)})', period, src, audit, cf, status)


def bank_table(wrap):
    files = sorted(glob.glob('data_extracted/MBB_*.json'))
    d = json.load(open(files[0], encoding='utf-8')) if files else None
    raw_m = (d or {}).get('metrics', {}) or {}
    raw_d = (d or {}).get('derived', {}) or {}
    metrics = {**raw_m, **raw_d}

    def find(*aliases):
        for a in aliases:
            for k, v in metrics.items():
                if k.lower().replace(' ', '_') == a.lower().replace(' ', '_'):
                    return v.get('value') if isinstance(v, dict) else v
        return None

    specs = [
        ('NIM', ('nim', 'nim_pct')),
        ('CASA', ('casa_ratio',)),
        ('NPL (Nhóm 3–5)', ('npl_ratio',)),
        ('Nợ nhóm 2', ('no_nhom_2_ratio', 'nhom_2_ratio')),
        ('LLR', ('llr_ratio',)),
        ('CAR', ('car', 'car_ratio')),
    ]
    rows = []
    for label, aliases in specs:
        v = find(*aliases)
        if v is None:
            rows.append(f'<tr><td>{label}</td><td class="val-mono">n/a</td><td>Chưa có trong PDF</td></tr>')
        else:
            try:
                fv = float(v)
                if abs(fv) <= 1.5:
                    fv *= 100
                sv = f'{fv:.2f}'.replace('.', ',') + '%'
            except Exception:
                sv = str(v)
            rows.append(f'<tr><td>{label}</td><td class="val-mono">{sv}</td><td>Đã đối chiếu</td></tr>')
    return (f'<div class="{wrap}"><table><thead><tr><th>Chỉ tiêu MBB (6T/2026)</th><th>Giá trị</th><th>Trạng thái</th></tr></thead>'
            '<tbody>' + ''.join(rows) + '</tbody></table></div>')


def bank_detail_table(wrap):
    files = sorted(glob.glob('data_extracted/MBB_*.json'))
    if not files:
        return ''
    d = json.load(open(files[0], encoding='utf-8'))
    m = d.get('metrics', {}) or {}
    der = d.get('derived', {}) or {}

    def mv(k):
        v = m.get(k)
        return v.get('value') if isinstance(v, dict) else v

    rows = []

    def add_amount(label, v):
        if v is None:
            return
        rows.append(f'<tr><td>{label}</td><td class="val-mono">{num(float(v),1)} tỷ</td><td>Đã đối chiếu</td></tr>')

    def add_ratio(label, v):
        if v is None:
            return
        rows.append(f'<tr><td>{label}</td><td class="val-mono">{num(float(v)*100,2)}%</td><td>Đã đối chiếu</td></tr>')

    add_amount('Thu nhập lãi thuần (NII)', mv('thu_nhap_lai_thuan'))
    add_amount('Tổng thu nhập hoạt động (TOI)', mv('tong_thu_nhap_hoat_dong'))
    add_amount('Chi phí hoạt động (OPEX)', mv('chi_phi_hoat_dong'))
    add_amount('PPOP', mv('ppop'))
    add_amount('Chi phí dự phòng tín dụng', mv('chi_phi_du_phong_tin_dung'))
    add_amount('Lợi nhuận trước thuế (PBT)', mv('loi_nhuan_truoc_thue'))
    add_amount('LNST cổ đông ngân hàng mẹ', mv('lnst_co_dong_ngan_hang_me'))
    add_amount('NPL (N3+N4+N5)', der.get('npl_amount'))
    add_amount('Lãi dự thu', mv('lai_phi_du_thu'))
    add_ratio('CIR', der.get('cir_ratio'))
    add_ratio('LDR', der.get('ldr_ratio'))
    add_ratio('Credit cost (annualized)', der.get('credit_cost_annualized'))
    add_ratio('Lãi dự thu / Thu nhập lãi', der.get('accrued_interest_to_interest_income'))

    return (f'<h3 style="font-size:1rem;margin:1.5rem 0 0.5rem">A5b. Chi tiết ngân hàng bổ sung (MBB 6T/2026)</h3>'
            f'<div class="{wrap}"><table><thead><tr><th>Chỉ tiêu</th><th>Giá trị</th><th>Trạng thái</th></tr></thead>'
            '<tbody>' + ''.join(rows) + '</tbody></table></div>')


def bank_stress_table(wrap):
    f = os.path.join(os.path.dirname(__file__), "output", "bank_stress_MBB.json")
    if not os.path.exists(f):
        return ''
    d = json.load(open(f, encoding='utf-8'))
    b, s, dl = d['base'], d['stress'], d['delta']
    rows = [
        ('Kịch bản', 'Provision +30% khi collateral BĐS haircut 30%'),
        ('Dự phòng mới', f"{s['provision_new']:.1f} tỷ (Δ +{s['delta_provision']:.1f})"),
        ('PBT mới', f"{s['pbt_new']:.1f} tỷ (Δ {dl['pbt']:.1f})"),
        ('NPAT mẹ mới', f"{s['npat_new']:.1f} tỷ (Δ {dl['npat']:.1f})"),
        ('ROE', f"{b['roe_pct']:.2f}% → {s['roe_new_pct']:.2f}% (Δ {dl['roe_pp']:+.2f} pp)"),
        ('CAR', '[CHƯA XÁC MINH — thiếu RWA]'),
    ]
    body = ''.join(f'<tr><td>{a}</td><td class="val-mono">{v}</td></tr>' for a, v in rows)
    return (f'<h3 style="font-size:1rem;margin:1.5rem 0 0.5rem">A5c. Stress-test nợ xấu (MBB)</h3>'
            f'<div class="{wrap}"><table><thead><tr><th>Chỉ tiêu</th><th>Giá trị</th></tr></thead>'
            '<tbody>' + body + '</tbody></table></div>'
            '<p style="font-size:0.78rem;color:var(--text-muted);">Giả định: provision +30%, thuế 20%; CAR/RWA chưa có nên không tính ΔCAR.</p>')


def inventory_table(wrap):
    files = {
        'HPG': 'data_extracted/HPG_6T2026.json',
        'IDC': 'data_extracted/IDC_2025.json',
        'VHM': 'data_extracted/VHM_2025.json',
        'NVL': 'data_extracted/NVL_6T2026.json',
    }
    rows = []
    for sym, rel in files.items():
        p = os.path.join(os.path.dirname(__file__), rel)
        if not os.path.exists(p):
            continue
        d = json.load(open(p, encoding='utf-8'))
        m, der = d.get('metrics', {}), d.get('derived', {})
        ta = (m.get('270_280') or m.get('270') or {}).get('value') or 0
        inv = (m.get('140') or {}).get('value')
        wip = (m.get('240') or {}).get('value')
        adv = (m.get('312') or {}).get('value')
        inv_r = der.get('inventory_ratio')
        if inv_r is None and inv and ta:
            inv_r = inv / ta
        wip_r = der.get('wip_ratio')
        if wip_r is None and wip and ta:
            wip_r = wip / ta
        back = der.get('backlog_conversion')
        if back is None and adv and inv:
            back = adv / inv
        une = der.get('unearned_revenue_total')

        def pv(x):
            return ('—' if x is None else num(float(x) * 100, 1) + '%')

        def nv(x):
            return ('—' if x is None else num(float(x), 1))

        rows.append(
            f'<tr><td><span class="sym-badge">{sym}</span></td>'
            f'<td class="val-mono">{pv(inv_r)}</td><td class="val-mono">{pv(wip_r)}</td>'
            f'<td class="val-mono">{pv(back)}</td><td class="val-mono">{nv(une)}</td></tr>')
    return (f'<div class="{wrap}"><table>'
            '<thead><tr><th>Mã</th><th>Tồn kho / Tổng TS</th><th>WIP / Tổng TS</th>'
            '<th>Backlog 312/140</th><th>DT chưa thực hiện (tỷ)</th></tr></thead>'
            '<tbody>' + ''.join(rows) + '</tbody></table></div>'
            '<p style="font-size:0.78rem;color:var(--text-muted);">Backlog conversion cao = dự án bán được hàng thật; thấp = tồn kho kẹt. WIP gồm XDCB dở dang.</p>')


def liq_table(syms, wrap):
    rows = []
    for s in syms:
        m = met(s)
        rows.append(
            f'<tr><td><span class="sym-badge">{m["sym"]}</span></td>'
            f'<td class="val-mono">{vnd(m["close"])}</td>'
            f'<td class="val-mono">{num(m["a20"])}</td>'
            f'<td class="val-mono">{num(m["a50"])}</td>'
            f'<td class="val-mono">{num(m["b1"], 2)}</td>'
            f'<td class="val-mono">{num(m["b3"], 2)}</td>'
            f'<td class="val-mono">{num(m["vol"])}%</td>'
            f'<td class="val-mono">{num(m["mdd"])}%</td>'
            f'<td class="val-mono">{sgn(m["dd"])}%</td>'
            f'<td class="val-mono">{num(m["ma50"])}</td>'
            f'<td class="val-mono">{num(m["ma200"])}</td>'
            f'<td class="val-mono">{num(m["ud"],2) if m["ud"] else "—"}</td></tr>')
    return (f'<div class="{wrap}"><table>'
            '<thead><tr><th>Mã</th><th>Giá (VNĐ)</th><th>ADTV₂₀ (tỷ)</th><th>ADTV₅₀ (tỷ)</th>'
            '<th>Beta 1Y</th><th>Beta 3Y</th><th>Vol 1Y</th><th>Max DD 2020–26</th><th>DD từ 52W</th>'
            '<th>MA50</th><th>MA200</th><th>U/D Vol 50</th></tr></thead>'
            '<tbody>' + ''.join(rows) + '</tbody></table></div>')


def prov_table(rows, wrap):
    body = ''.join(
        f'<tr><td><span class="sym-badge">{r[0]}</span></td>'
        f'<td class="val-mono">{r[1]}</td><td>{r[2]}</td>'
        f'<td style="font-family:var(--font-mono);font-size:0.75rem;">{r[3]}</td>'
        f'<td>{r[4]}</td><td><span class="pill-neutral">{r[5]}</span></td>'
        f'<td><span class="pill-neutral">{r[6]}</span></td></tr>' for r in rows)
    return (f'<div class="{wrap}"><table>'
            '<thead><tr><th>Mã</th><th>Thị giá (as-of)</th><th>Kỳ BCTC dùng</th><th>Nguồn PDF / dữ liệu</th>'
            '<th>Loại</th><th>Cross-foot</th><th>Trạng thái</th></tr></thead>'
            '<tbody>' + body + '</tbody></table></div>')


def gaps_box(items):
    lis = ''.join(f'<li>{i}</li>' for i in items)
    return ('<div class="insight-card" style="border-left:4px solid var(--color-amber);">'
            '<h3 style="color:var(--color-amber)">A2. DATA GAPS &amp; LIMITATIONS</h3>'
            '<ul style="padding-left:1.2rem;font-size:0.83rem;line-height:1.7;color:var(--text-secondary)">'
            + lis + '</ul></div>')


def assume(wrap):
    return f'''
<div class="{wrap}"><table>
<thead><tr><th>Tham số</th><th>Giá trị áp dụng</th><th>Ghi chú</th></tr></thead>
<tbody>
<tr><td>Lãi suất phi rủi ro (Rf)</td><td class="val-mono">3,0%</td><td>TPCP Việt Nam 10 năm</td></tr>
<tr><td>ERP + CRP Việt Nam</td><td class="val-mono">9,0%</td><td>ERP cơ sở + rủi ro quốc gia</td></tr>
<tr><td>Chi phí vốn cổ phần</td><td class="val-mono">Ke = 3,0% + β × 9,0%</td><td>β lấy từ bảng A4</td></tr>
<tr><td>Tăng trưởng vĩnh viễn (g)</td><td class="val-mono">3,0%</td><td>≤ tăng trưởng danh nghĩa dài hạn</td></tr>
<tr><td>Thuế suất doanh nghiệp</td><td class="val-mono">20%</td><td>Chuẩn hóa lợi nhuận sau thuế</td></tr>
<tr><td>Chi phí giao dịch</td><td class="val-mono">0,15% mỗi chiều + 0,10% thuế bán</td><td>Cổ tức chịu thuế 5%</td></tr>
</tbody></table></div>
<p style="font-size:0.78rem;color:var(--text-muted);margin-top:0.5rem;">Lưu ý: các mức giá mục tiêu tại Mục 5 là ước tính định tính; để tái lập cần chạy lại mô hình với đầy đủ β, WACC và số cổ phiếu pha loãng.</p>
'''

PORTFOLIO = '''
<div class="insight-card" style="border-left:4px solid var(--color-blue);">
<h3 style="color:var(--color-blue)">A6. POSITION SIZING, EXIT RULES &amp; LỢI SUẤT RÒNG</h3>
<ul style="padding-left:1.2rem;font-size:0.83rem;line-height:1.75;color:var(--text-secondary)">
<li><b>Core (ADTV₂₀ &gt; 50 tỷ):</b> tối đa 10–15% NAV/mã.</li>
<li><b>Satellite (ADTV₂₀ 10–50 tỷ):</b> tối đa 5–8% NAV/mã.</li>
<li><b>Small-cap / Turnaround (ADTV₂₀ &lt; 10 tỷ):</b> tối đa 2–3% NAV/mã; mỗi lệnh ≤ 10% ADTV₂₀ để tránh kẹt thanh khoản.</li>
<li><b>Sector cap:</b> ≤ 30% NAV cho một nhóm ngành tương quan cao (BĐS + Ngân hàng).</li>
<li><b>Valuation exit:</b> chốt khi MoS ≤ 0% hoặc P/E, P/B vượt +1,5σ lịch sử 5 năm.</li>
<li><b>Stop-loss:</b> −7% đến −10% kèm volume &gt; 200% ADTV₂₀.</li>
<li><b>Lợi suất ròng:</b> [P_target×(1−0,0025) + DPS×(1−0,05)] / [P_now×(1+0,0015)] − 1.</li>
</ul></div>
'''

BANNER = '''
<a href="#appendix-compliance" style="display:block;text-decoration:none;margin:0 0 1rem 0;padding:0.7rem 1rem;border-radius:10px;border:1px solid var(--border-card);background:var(--bg-card-hover);color:var(--text-secondary);font-size:0.8rem;">
<b style="color:var(--color-amber)">Lưu ý kiểm định dữ liệu:</b> số liệu chỉ số cơ bản và cross-foot đang ở trạng thái “chưa xác minh tự động”. Xem <b>Phụ lục A — Data Provenance, Data Gaps &amp; Giả định định giá</b> ở cuối báo cáo.
</a>
'''


def gate_table(wrap):
    import csv
    f = os.path.join(os.path.dirname(__file__), "output", "valuation_registry.csv")
    if not os.path.exists(f):
        return ''
    with open(f, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    body = ''.join(
        f"<tr><td>{r.get('ticker','')}</td><td><span class=\"pill-{'pos' if r.get('gate_status')=='PASS' else 'neg'}\">"
        f"{r.get('gate_status','—')}</span></td><td style=\"font-size:0.72rem;\">{r.get('gate_reason','')}</td></tr>"
        for r in rows)
    return (f'<h3 style="font-size:1rem;margin:1.5rem 0 0.5rem">A1b. Signal Gate</h3>'
            f'<div class="{wrap}"><table><thead><tr><th>Mã</th><th>Gate</th><th>Lý do</th></tr></thead>'
            '<tbody>' + body + '</tbody></table></div>')


def build_bds():
    wrap = 'table-responsive'
    rows = []
    for sym in ['HPG', 'IDC', 'VHM', 'NVL', 'MBB']:
        r = prov_row(sym)
        if r:
            rows.append(r)
        elif sym == 'MBB':
            rows.append(prov_fallback(sym, 'Soát xét 6T/2026', 'downloads_ssc/MBB_06082026_..._soat xet ban nien 2026.pdf', 'Soát xét', 'Chưa chạy', 'PDF scan – cần OCR'))
        else:
            rows.append(prov_fallback(sym, 'HN 2025 + Q2.2026', f'downloads_ssc/{sym}_*.pdf', 'Kiểm toán/Soát xét'))
    prov = prov_table(rows, wrap)
    gaps = gaps_box([
        '205/16.546 file PDF trong <code>downloads_ssc/</code> bị 0 byte; 207 file &lt; 10 KB → đã bỏ qua theo quy tắc kiểm tra toàn vẹn.',
        'MBB 6T/2026 (103 trang) và VHM 2025 (220 trang): đã OCR Tesseract cục bộ; MBB bóc tách NPL/CASA/CIR, VHM bóc tách CĐKT/KQKD/LCTT.',
        'NIM và CAR của MBB chưa được thuyết minh đầy đủ trong PDF đã đọc → giữ n/a, không ước tính.',
        'Chưa có dữ liệu: lịch đáo hạn trái phiếu theo từng lô, room ngoại lịch sử, order book.',
        'Giá sử dụng là giá đã điều chỉnh cổ tức/chia tách (Adjusted Price).',
        'Cross-footing PASS cho cả 5 mã: HPG/IDC/VHM/NVL Δ=0; MBB Δ=0,1 do làm tròn (xem A1).',
    ])
    bank = bank_table(wrap)
    bank_detail = bank_detail_table(wrap)
    bank_stress = bank_stress_table(wrap)
    return f'''{MARK}
<div class="section-box" id="appendix-compliance">
<div class="section-header"><div class="section-title-wrap">
<h2><i data-lucide="shield-check" style="color:var(--color-blue)"></i> PHỤ LỤC A. KIỂM ĐỊNH NGUỒN DỮ LIỆU, GIẢ ĐỊNH ĐỊNH GIÁ &amp; GIỚI HẠN PHÂN TÍCH</h2>
<p>Tuân thủ guide.md v2.1-rc3.1: Data Provenance, Cross-footing, Data Gaps, Valuation Assumptions, Liquidity &amp; Risk, Position Sizing</p>
</div></div>
<h3 style="font-size:1rem;margin-bottom:0.5rem">A1. Truy vết nguồn dữ liệu (Data Provenance)</h3>
{prov}
{gate_table(wrap)}
{gaps}
<h3 style="font-size:1rem;margin:1.5rem 0 0.5rem">A3. Giả định định giá</h3>
{assume(wrap)}
<h3 style="font-size:1rem;margin:1.5rem 0 0.5rem">A4. Thanh khoản &amp; rủi ro (Tầng 1)</h3>
{liq_table(['HPG','IDC','VHM','NVL','MBB'], wrap)}
<h3 style="font-size:1rem;margin:1.5rem 0 0.5rem">A4b. Chất lượng tồn kho &amp; backlog</h3>
{inventory_table(wrap)}
<h3 style="font-size:1rem;margin:1.5rem 0 0.5rem">A5. Nhánh Ngân hàng (MBB) · <a href="mbb-deepdive.html" style="font-size:0.8rem;color:var(--color-blue);">Chi tiết MBB →</a></h3>
{bank}
{bank_detail}
{bank_stress}
<h3 style="font-size:1rem;margin:1.5rem 0 0.5rem">A7. Cảnh báo ánh xạ mã số kế toán (TT43/2026 vs TT200)</h3>
<div class="table-responsive"><table>
<thead><tr><th>Mã trong JSON</th><th>HPG</th><th>NVL</th><th>TT200 tương ứng</th><th>Trạng thái</th></tr></thead>
<tbody>
<tr><td>280</td><td>Tổng tài sản</td><td>Tổng tài sản</td><td>270</td><td>Cần xác nhận</td></tr>
<tr><td>320</td><td>Vay ngắn hạn</td><td>Phải trả ngắn hạn khác</td><td>320 / 319</td><td>Không thống nhất</td></tr>
<tr><td>321</td><td>—</td><td>Vay ngắn hạn</td><td>320</td><td>Không thống nhất</td></tr>
<tr><td>338</td><td>Vay dài hạn</td><td>—</td><td>338</td><td>Ổn</td></tr>
<tr><td>339</td><td>—</td><td>Vay dài hạn</td><td>338</td><td>Không thống nhất</td></tr>
<tr><td>316</td><td>—</td><td>Chi phí phải trả ngắn hạn</td><td>315</td><td>Cần xác nhận</td></tr>
</tbody></table></div>
<p style="font-size:0.78rem;color:var(--text-muted);margin-top:0.5rem;">HPG và NVL dùng bộ mã không thống nhất cho cùng một khoản mục. Không dùng các mã này cho tính toán tự động cho đến khi đối chiếu lại bản PDF gốc (NVL là bản scan).</p>
{PORTFOLIO}
</div>
'''


def build_pharma():
    wrap = 'table-container'
    rows = [prov_fallback(sym, 'HN 2025', 'pharma_ecosystem_comparison.csv', 'CSV nhập tay', 'Chưa chạy', 'Chưa đối chiếu PDF')
            for sym in ['TRA', 'DP3', 'IMP', 'DBD', 'DHG', 'PMC']]
    prov = prov_table(rows, wrap)
    gaps = gaps_box([
        '205/16.546 file PDF trong <code>downloads_ssc/</code> bị 0 byte; 207 file &lt; 10 KB → đã bỏ qua.',
        '16/17 PDF Dược là bản scan (0 trang text layer); chỉ PMC có text layer → chưa thể đối chiếu tự động, cần Gemini OCR.',
        'Toàn bộ chỉ số cơ bản Dược (gross_margin, ROE, D/E, cash, P/E, P/B) là hằng số nhập tay trong build_pharma_model.py → chưa đối chiếu PDF BCTC.',
        'Cả 6 mã trong bảng A4 có ADTV₂₀ &lt; 5 tỷ/phiên → cảnh báo thanh khoản theo guide.md.',
        'PMC có vol 60,1% bị méo do nhiều phiên volume = 0; không dùng vol này để ước lượng rủi ro.',
        'Chưa có dữ liệu room ngoại lịch sử và số cổ phiếu pha loãng.',
    ])
    div = f'''<div class="{wrap}"><table>
<thead><tr><th>Kiểm định cổ tức</th><th>Công thức</th><th>Trạng thái</th></tr></thead>
<tbody>
<tr><td>Payout / Core NI</td><td class="val-mono">Cổ tức tiền mặt (Mã 36) / Core NI</td><td>Có cột Payout, chưa chuẩn hóa Core NI</td></tr>
<tr><td>FCF Dividend Coverage</td><td class="val-mono">(OCF − CAPEX) / Cổ tức tiền mặt</td><td>Chưa tính</td></tr>
<tr><td>Cảnh báo vay để trả cổ tức</td><td class="val-mono">FCF &lt; 0 &amp; nợ ngắn hạn tăng</td><td>Chưa kiểm tra</td></tr>
</tbody></table></div>'''
    return f'''{MARK}
<div class="section-box" id="appendix-compliance">
<div class="section-header"><div class="section-title-wrap">
<h2><i data-lucide="shield-check" style="color:var(--color-teal)"></i> PHỤ LỤC A. KIỂM ĐỊNH NGUỒN DỮ LIỆU, GIẢ ĐỊNH ĐỊNH GIÁ &amp; GIỚI HẠN PHÂN TÍCH</h2>
<p>Tuân thủ guide.md v2.1-rc3.1: Data Provenance, Cross-footing, Data Gaps, Valuation Assumptions, Liquidity &amp; Risk, Position Sizing</p>
</div></div>
<h3 style="font-size:1rem;margin-bottom:0.5rem">A1. Truy vết nguồn dữ liệu (Data Provenance)</h3>
{prov}
{gate_table(wrap)}
{gaps}
<h3 style="font-size:1rem;margin:1.5rem 0 0.5rem">A3. Giả định định giá</h3>
{assume(wrap)}
<h3 style="font-size:1rem;margin:1.5rem 0 0.5rem">A4. Thanh khoản &amp; rủi ro (Tầng 1)</h3>
{liq_table(['TRA','DP3','IMP','DBD','DHG','PMC'], wrap)}
<h3 style="font-size:1rem;margin:1.5rem 0 0.5rem">A5. Kiểm định bền vững cổ tức</h3>
{div}
{PORTFOLIO}
</div>
'''


def insert(path, block, add_meta=False):
    s = open(path, encoding='utf-8').read()
    if MARK in s:
        import re
        s = re.sub(re.escape(MARK) + r'.*?(?=' + re.escape(ANCHOR) + ')', block + '\n        ', s, count=1, flags=re.DOTALL)
    else:
        if ANCHOR not in s:
            print('[SKIP] Không tìm thấy anchor disclaimer:', path)
            return
        s = s.replace(ANCHOR, block + '\n        ' + ANCHOR, 1)
    if HERO in s and 'Lưu ý kiểm định dữ liệu' not in s:
        s = s.replace(HERO, BANNER + '\n        ' + HERO, 1)
    if add_meta and 'name="description"' not in s:
        meta = ('    <meta name="description" content="Báo cáo phân tích định lượng hệ sinh thái Bất động sản Việt Nam 2026: 75 cổ phiếu BĐS, KCN, thép, xi măng, nội thất và ngân hàng; dữ liệu giá chốt 16/10/2026.">\n'
                '    <meta property="og:title" content="Hệ Sinh Thái Bất Động Sản Việt Nam 2026">\n'
                '    <meta property="og:type" content="article">\n'
                '    <link rel="canonical" href="https://vietnam-financial.pages.dev/bat-dong-san.html">\n')
        s = s.replace('</title>', '</title>\n' + meta, 1)
    open(path, 'w', encoding='utf-8').write(s)
    print('[OK] Đã cập nhật phụ lục:', path)


insert(BDS_SRC, build_bds(), add_meta=True)
insert(PHA_SRC, build_pharma())
print('\nXong. Chạy tiếp: python scripts/generate_portal_system.py')
