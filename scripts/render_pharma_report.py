# -*- coding: utf-8 -*-
"""Render report/duoc-pham.html từ output/pharma_registry.csv (sector SSOT)."""
import json
import sys
import math
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import portal_layout
REG = ROOT / "output/pharma_registry.csv"
OUT = ROOT / "report/duoc-pham.html"

CSS = """
:root{
  --bg: #090a0d;
  --card: #0f1015;
  --card-hover: #14161f;
  --text: #e6e8ed;
  --muted: #757b8a;
  --line: #222530;
  --line-dashed: #2e3240;
  --num-cyan: #00e5ff;
  --num-green: #00e676;
  --num-amber: #ffb000;
  --num-red: #ff3b5c;
  --font-mono: 'JetBrains Mono', 'Consolas', 'Courier New', monospace;
}
*{box-sizing:border-box;border-radius:0 !important;}
body{margin:0;background:var(--bg);color:var(--text);font-family:var(--font-mono);line-height:1.6;font-size:13.5px;}
.wrap{max-width:1220px;margin:0 auto;padding:1.2rem}

/* TERMINAL TOP STRIP */
.terminal-top-strip{background:#06070a;border-bottom:1px solid #1c1f2b;padding:0.35rem 1rem;display:flex;align-items:center;justify-content:space-between;font-size:0.72rem;color:#636b7e;user-select:none;margin-bottom:0.75rem;}
.terminal-dots{display:flex;align-items:center;gap:0.45rem;}
.t-dot{width:8px;height:8px;display:inline-block;}
.t-red{background:#ff3b5c;}.t-amber{background:#ffb000;}.t-green{background:#00e676;}
.t-title{margin-left:0.5rem;color:#8b93a7;font-size:0.72rem;letter-spacing:0.04em;}
.terminal-meta{display:flex;align-items:center;gap:0.6rem;font-size:0.7rem;}
.t-badge-live{color:#00e676;display:inline-flex;align-items:center;gap:0.35rem;font-weight:700;}
.t-pulse{width:6px;height:6px;background:#00e676;display:inline-block;box-shadow:0 0 6px #00e676;}
.t-sep{color:#333845;}

/* CONSOLE TOP NAV */
.portal-nav-bar{display:flex;align-items:center;justify-content:space-between;background:#0c0d12;border:1px solid #2a2e3b;padding:0.5rem 1rem;margin-bottom:1.2rem;font-size:0.8rem;flex-wrap:wrap;gap:0.5rem;}
.portal-nav-brand{display:flex;align-items:center;gap:0.5rem;color:#fff;font-weight:700;}
.cli-prompt{color:var(--num-green);font-weight:800;}
.portal-badge-vn{background:#000;border:1px solid #444;padding:0.15rem 0.4rem;font-size:0.72rem;color:#fff;}
.portal-title-text{color:#a0a6b5;font-size:0.78rem;letter-spacing:0.05em;}
.portal-nav-links{display:flex;gap:0.4rem;flex-wrap:wrap;}
.portal-nav-item{color:#8b92a2;text-decoration:none;padding:0.3rem 0.65rem;border:1px dashed #303442;background:#08090c;font-size:0.75rem;transition:all 0.15s ease;}
.portal-nav-item:hover{color:#000;background:#e6e8ed;border-style:solid;border-color:#e6e8ed;}
.portal-nav-item.active{color:#fff;background:#181b24;border:1px solid #60687a;font-weight:700;}

header{background:var(--card);border:1px solid var(--line-dashed);padding:1.2rem 1.5rem;margin-bottom:1.2rem;}
header::before{content:":: SYSTEM TERMINAL :: SECTOR OVERVIEW";display:block;font-size:0.68rem;color:var(--muted);letter-spacing:0.1em;margin-bottom:0.4rem;}
h1{margin:0.2rem 0;font-size:1.45rem;color:#fff;font-weight:800;letter-spacing:-0.01em;}
h2{font-size:0.95rem;margin:1.8rem 0 0.8rem;color:#fff;text-transform:uppercase;letter-spacing:0.06em;display:flex;align-items:center;gap:0.4rem;}
h2::before{content:">";color:var(--num-cyan);font-weight:800;}
.badge{display:inline-block;font-size:0.72rem;font-weight:700;padding:0.2rem 0.5rem;background:#000;border:1px solid var(--num-amber);color:var(--num-amber);margin-bottom:0.5rem;}
.grid{display:grid;grid-template-columns:repeat(5,1fr);gap:0.6rem}
@media(max-width:900px){.grid{grid-template-columns:repeat(2,1fr)}}
.card{background:var(--card);border:1px dashed var(--line-dashed);padding:0.85rem 1rem;}
.card:hover{border-color:#4a5266;background:var(--card-hover);}
.k{font-size:0.7rem;color:var(--muted);text-transform:uppercase;letter-spacing:0.04em;}
.v{font-size:1.25rem;font-weight:800;margin-top:0.25rem;font-variant-numeric:tabular-nums;color:#fff;}
.table-wrap{overflow-x:auto;border:1px solid var(--line-dashed);background:var(--card)}
html,body{max-width:100%;overflow-x:hidden;}
table{width:100%;border-collapse:collapse;font-size:0.8rem;min-width:1050px}
th,td{padding:0.55rem 0.75rem;border-bottom:1px dashed var(--line);text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums;}
th:first-child,td:first-child{text-align:left}
th{background:#13151c;border-bottom:2px solid #555c6e;font-size:0.72rem;color:#fff;text-transform:uppercase;letter-spacing:0.05em;position:sticky;top:0}
tr:hover td{background:var(--card-hover)}
.pill{display:inline-block;padding:0.15rem 0.45rem;border:1px solid #444;font-size:0.7rem;font-weight:700;background:#000;}
.up{border-color:var(--num-green);color:var(--num-green)}.down{border-color:var(--num-red);color:var(--num-red)}
.fair{border-color:var(--num-amber);color:var(--num-amber)}.none{border-color:var(--muted);color:var(--muted)}
.box{background:var(--card);border:1px dashed var(--line-dashed);border-left:3px solid var(--num-amber);padding:0.85rem 1.1rem;margin:1rem 0;font-size:0.82rem;}
.box.blue{border-left-color:var(--num-cyan)}.box.teal{border-left-color:var(--num-green)}
ul{margin:0.4rem 0;padding-left:1.2rem}.muted{color:var(--muted);font-size:0.78rem}
.wide{white-space:normal;text-align:left;min-width:220px}
.cli-divider{color:#333845;font-size:0.7rem;margin:1.5rem 0 0.5rem 0;overflow:hidden;white-space:nowrap;letter-spacing:2px;}
"""


def fmt(x, d=0):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "—"
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(x, d=1):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "—"
    return fmt(x * 100, d) + "%"


def short_signal(s):
    s = str(s)
    if s.startswith("CHƯA CÓ TÍN HIỆU"):
        return ("CHƯA CÓ TÍN HIỆU", "none")
    if "THẤP HƠN" in s:
        return ("THẤP HƠN GIÁ TRỊ", "up")
    if "GẦN" in s:
        return ("GẦN GIÁ TRỊ", "fair")
    if "CAO HƠN" in s:
        return ("CAO HƠN GIÁ TRỊ", "down")
    return (s[:24], "none")


def main():
    df = pd.read_csv(REG)
    n = len(df)
    n_up = int(df["signal_label"].astype(str).str.contains("THẤP HƠN").sum())
    n_fair = int(df["signal_label"].astype(str).str.contains("GẦN GIÁ TRỊ").sum())
    n_down = int(df["signal_label"].astype(str).str.contains("CAO HƠN").sum())
    n_none = n - n_up - n_fair - n_down
    n_gate = int(df["gate_status"].eq("PASS").sum())
    med_pe = df["pe"].median()
    med_pb = df["pb"].median()
    med_roe = df["roe"].median() * 100
    med_dy = df["dividend_yield"].median()

    rows = []
    for _, r in df.iterrows():
        label, cls = short_signal(r["signal_label"])
        mos = r["mos"]
        sym = r["symbol"]
        mos_txt = "≤ −100%" if (pd.notna(mos) and mos < -1) else pct(mos)
        price_html = f'<span data-pharma-vfi="{sym}|price">{fmt(r["price"])}</span>'
        fv_html = (f'<span data-pharma-vfi="{sym}|fv_base">{fmt(r["fv_base"])}</span>'
                   if pd.notna(r["fv_base"]) else "—")
        mos_html = (f'<span data-pharma-vfi="{sym}|mos">{mos_txt}</span>'
                    if (pd.notna(mos) and mos >= -1) else mos_txt)
        up_html = (f'<span data-pharma-vfi="{sym}|upside">{pct(r["upside"])}</span>'
                   if pd.notna(r["upside"]) else "—")

        mos_color = "var(--num-green)" if (pd.notna(mos) and mos > 0) else ("var(--num-red)" if (pd.notna(mos) and mos < 0) else "var(--muted)")
        up_color = "var(--num-green)" if (pd.notna(r["upside"]) and r["upside"] > 0) else ("var(--num-red)" if (pd.notna(r["upside"]) and r["upside"] < 0) else "var(--muted)")
        gate = str(r.get("gate_status", "—"))
        gate_reason = str(r.get("gate_reason", ""))
        gate_cls = "up" if gate == "PASS" else "down"

        rows.append(
            f"<tr><td><b style='color:#fff;'>{sym}</b><div class='muted'>{r['segment']}</div></td>"
            f"<td style='color:var(--num-cyan);'>{price_html}</td>"
            f"<td style='color:var(--num-amber);'>{fmt(r['pe'],1)}</td>"
            f"<td style='color:var(--num-amber);'>{fmt(r['pb'],2)}</td>"
            f"<td style='color:var(--num-green);'>{fmt(r['roe']*100,1)}%</td>"
            f"<td style='color:var(--num-cyan);'>{fmt(r['de_ratio'],2)}</td>"
            f"<td style='color:var(--num-green);'>{fmt(r['dividend_yield'],1)}%</td>"
            f"<td style='color:var(--num-cyan);'>{fv_html}</td>"
            f"<td style='color:{mos_color};font-weight:700;'>{mos_html}</td>"
            f"<td style='color:{up_color};font-weight:700;'>{up_html}</td>"
            f"<td><span class='pill {cls}'>[{label}]</span></td>"
            f"<td><span class='pill {gate_cls}'>{gate}</span><div class='muted' style='font-size:0.65rem;'>{gate_reason}</div></td></tr>"
        )

    top = df[df["mos"].notna()].sort_values("mos", ascending=False).head(5)
    top_html = "".join(
        f"<li><b>{r['symbol']}</b> — MoS {pct(r['mos'])}, FV {fmt(r['fv_base'])} đ, "
        f"P/B {fmt(r['pb'],2)}x, ROE {fmt(r['roe']*100,1)}%</li>" for _, r in top.iterrows())

    mos_labels = [str(x) for x in df["symbol"].tolist()]
    mos_values = [None if pd.isna(v) else round(float(v) * 100, 2) for v in df["mos"]]
    mos_colors = ["#64748b" if v is None else ("#047857" if v > 20 else ("#b45309" if v >= 0 else "#be123c"))
                  for v in mos_values]
    scatter = [[round(float(r["pb"]), 2), round(float(r["roe"]) * 100, 1), str(r["symbol"])]
               for _, r in df.iterrows() if pd.notna(r["pb"]) and pd.notna(r["roe"])]
    div_labels = [str(x) for x in df["symbol"].tolist()]
    div_values = [None if pd.isna(v) else round(float(v), 2) for v in df["dividend_yield"]]
    src = pd.read_csv(ROOT / "market_data/pharma_ecosystem_comparison.csv")
    mg = src[["symbol", "gross_margin", "net_margin"]].dropna().sort_values("gross_margin", ascending=False)
    mg_labels = [str(x) for x in mg["symbol"]]
    mg_gross = [round(float(v), 1) for v in mg["gross_margin"]]
    mg_net = [round(float(v), 1) for v in mg["net_margin"]]

    # Radar: top 5 theo MoS, 5 chiều chuẩn hóa 0-100
    top5 = df[df["mos"].notna()].sort_values("mos", ascending=False).head(5)["symbol"].tolist()
    dims = ["gross_margin", "net_margin", "roe", "dividend_yield"]
    norm = pd.DataFrame({"symbol": src["symbol"]})
    for c in dims:
        s = src[c].astype(float)
        lo, hi = s.min(), s.max()
        norm[c] = (s - lo) / (hi - lo) * 100 if hi > lo else 50.0
    lev = 1.0 / (1.0 + src["de_ratio"].astype(float))
    norm["low_leverage"] = (lev - lev.min()) / (lev.max() - lev.min()) * 100
    norm = norm.set_index("symbol")
    radar_symbols = [s for s in top5 if s in norm.index]
    radar_data = [[round(float(norm.loc[s, c]), 1) for c in dims + ["low_leverage"]] for s in radar_symbols]

    # Kênh: đếm mã theo kênh chủ đạo
    def channel_split(s):
        s = str(s)
        otc = re.search(r"OTC\s*\((\d+)%\)", s)
        etc = re.search(r"ETC\s*\((\d+)%\)", s)
        if otc and etc:
            o, e = int(otc.group(1)), int(etc.group(1))
            return o, e
        if otc:
            o = int(otc.group(1))
            return o, 100 - o
        if etc:
            e = int(etc.group(1))
            return 100 - e, e
        if "OTC" in s and "ETC" in s:
            return 50, 50
        if "OTC" in s:
            return 100, 0
        if "ETC" in s:
            return 0, 100
        return 0, 0

    ch = [channel_split(x) for x in src["channel"]]
    otc_n = sum(1 for o, e in ch if o > e)
    etc_n = sum(1 for o, e in ch if e > o)
    balance_n = sum(1 for o, e in ch if o == e and o > 0)
    other_n = sum(1 for o, e in ch if o == e == 0)

    pe_sorted = df[["symbol", "pe"]].dropna().sort_values("pe", ascending=False)
    pe_labels = [str(x) for x in pe_sorted["symbol"]]
    pe_values = [round(float(v), 2) for v in pe_sorted["pe"]]
    pb_sorted = df[["symbol", "pb"]].dropna().sort_values("pb", ascending=False)
    pb_labels = [str(x) for x in pb_sorted["symbol"]]
    pb_values = [round(float(v), 2) for v in pb_sorted["pb"]]
    roe_sorted = df[["symbol", "roe"]].dropna().sort_values("roe", ascending=False)
    roe_labels = [str(x) for x in roe_sorted["symbol"]]
    roe_values = [round(float(v) * 100, 2) for v in roe_sorted["roe"]]
    rr = []
    for _, row in src.iterrows():
        hp = ROOT / f"market_data/{row['symbol']}_history.csv"
        if not hp.exists():
            continue
        h = pd.read_csv(hp)
        if len(h) < 60:
            continue
        r = h["close"].pct_change().tail(252)
        vol = r.std() * (252 ** 0.5) * 100
        rr.append([round(float(vol), 1), round(float(row["chg_1y"]), 1), str(row["symbol"])])

    pe_rr = [[round(float(r["pe"]), 2), round(float(r["chg_1y"]), 2), str(r["symbol"])]
             for _, r in src.iterrows() if pd.notna(r["pe"]) and pd.notna(r["chg_1y"])]
    cash_sorted = src[["symbol", "cash_balance"]].dropna().sort_values("cash_balance", ascending=False)
    cash_labels = [str(x) for x in cash_sorted["symbol"]]
    cash_values = [round(float(v), 1) for v in cash_sorted["cash_balance"]]

    sens = df.sort_values("mos", ascending=False).iloc[0]
    sens_sym = str(sens["symbol"])
    sens_bvps = float(sens["price"]) / float(sens["pb"])
    sens_roe = float(sens["roe"])
    kes = [0.115, 0.12, 0.125, 0.13, 0.135, 0.14, 0.145, 0.15]
    gs = [0.02, 0.025, 0.03, 0.035, 0.04]
    sens_data = []
    for i, k in enumerate(kes):
        for j, g in enumerate(gs):
            if k > g:
                sens_data.append([i, j, round(sens_bvps * (sens_roe - g) / (k - g), 0)])

    chart_html = """
<h2>Biểu đồ</h2>
<div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:.7rem">
<div class="card"><div class="k">MoS theo mã (%)</div><div id="chartPharmaMos" style="height:430px"></div></div>
<div class="card"><div class="k">ROE vs P/B</div><div id="chartPharmaRoePb" style="height:430px"></div></div>
<div class="card"><div class="k">Biên gộp / biên ròng (%)</div><div id="chartPharmaMargins" style="height:430px"></div></div>
<div class="card"><div class="k">Cơ cấu kênh (số mã)</div><div id="chartPharmaChannel" style="height:430px"></div></div>
<div class="card"><div class="k">P/E theo mã</div><div id="chartPharmaPE" style="height:400px"></div></div>
<div class="card"><div class="k">P/B theo mã</div><div id="chartPharmaPB" style="height:400px"></div></div>
<div class="card"><div class="k">ROE theo mã (%)</div><div id="chartPharmaROE" style="height:400px"></div></div>
<div class="card"><div class="k">Rủi ro (Vol 1Y) vs Lợi nhuận 1Y</div><div id="chartPharmaRR" style="height:400px"></div></div>
<div class="card"><div class="k">P/E vs Lợi nhuận 1Y</div><div id="chartPharmaPEReturn" style="height:400px"></div></div>
<div class="card"><div class="k">Tiền mặt &amp; tiền gửi (tỷ VNĐ)</div><div id="chartPharmaCash" style="height:400px"></div></div>
</div>

<div class="card" style="margin-top:.7rem; border-left: 3px solid var(--accent-cyan);">
  <div class="k">[CHART-05] ĐỐI SOÁT 5 TRỤ CỘT SỨC MẠNH: TOP 5 CỔ PHIẾU CÓ BIÊN AN TOÀN CAO NHẤT (MoS)</div>
  <div class="muted" style="font-size:0.75rem;margin:0.25rem 0 0.6rem 0;">
    Chuẩn hóa thang điểm 0–100 đánh giá 5 khía cạnh sức khỏe: Biên gộp, Biên ròng, Hiệu quả vốn (ROE), Cổ tức tiền mặt, và Mức độ an toàn vốn (Ít nợ vay/Net Cash).
  </div>
  <div id="chartPharmaRadar" style="height:440px"></div>
  <div class="box" style="margin-top:0.7rem;font-size:0.75rem;line-height:1.6;">
    <b style="color:#ffffff;">>_ HƯỚNG DẪN ĐỌC BIỂU ĐỒ RADAR CHO NGƯỜI MỚI / KHÔNG CHUYÊN NGÀNH:</b><br/>
    • Đỉnh <b>Biên Gộp (Sức mạnh giá):</b> Đo lường lợi thế độc quyền sản phẩm thuốc. Điểm càng cao nghĩa là doanh nghiệp tự định giá được thuốc, không bị ép giá.<br/>
    • Đỉnh <b>Biên Ròng (Quản trị chi phí):</b> Khả năng giữ lại lợi nhuận sau khi trừ toàn bộ chi phí sản xuất, bán hàng và quản lý.<br/>
    • Đỉnh <b>ROE (Hiệu quả sinh lời):</b> Lợi nhuận kiếm được trên mỗi đồng vốn chủ sở hữu (chuẩn >15% là doanh nghiệp tạo dòng tiền xuất sắc).<br/>
    • Đỉnh <b>Cổ Tức (Lợi tức tiền mặt):</b> Tỷ lệ tiền mặt tươi trả cho cổ đông so với thị giá (so sánh trực tiếp với lãi gửi tiết kiệm 5,2%).<br/>
    • Đỉnh <b>An Toàn Vốn (Ít nợ vay):</b> Tỷ lệ nợ D/E thấp hoặc ở vị thế tiền mặt ròng (Net Cash), không lo sợ lãi suất tăng hay đáo hạn nợ.
  </div>
</div>
<div class="card" style="margin-top:.7rem"><div class="k">Dividend yield (%)</div><div id="chartPharmaDiv" style="height:340px"></div></div>
<div class="card" style="margin-top:.7rem"><div class="k">Sensitivity Ke–g — {sens_sym}</div><div id="chartPharmaSens" style="height:360px"></div></div>
<div class="box"><b>Cảnh báo dữ liệu:</b> P/E, P/B, ROE, margins, cash, dividend lấy từ <code>pharma_ecosystem_comparison.csv</code> (nhập tay, chưa đối chiếu PDF); không có số CP/market cap; risk-return dùng 252 phiên gần nhất.</div>
"""
    chart_js = r"""
<script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
<script>
(function(){
  var darkTheme = {
    textStyle: { fontFamily: 'JetBrains Mono, monospace', color: '#9ba2b3' },
    axisLine: { lineStyle: { color: '#2e3342' } },
    splitLine: { lineStyle: { color: '#181b24', type: 'dashed' } }
  };
  var mosLabels = __MOS_LABELS__, mosValues = __MOS_VALUES__, mosColors = __MOS_COLORS__;
  var c1 = echarts.init(document.getElementById('chartPharmaMos'));
  c1.setOption({
    tooltip: { trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' } },
    grid: { left: 70, right: 45, top: 10, bottom: 30 },
    xAxis: { type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    yAxis: { type: 'category', data: mosLabels, axisLine: darkTheme.axisLine, axisLabel: { fontSize: 10, color: '#a0a6b5' } },
    series: [{ type: 'bar', data: mosValues.map(function(v, i){
        var col = v == null ? '#555' : (v > 20 ? '#00e676' : (v >= 0 ? '#ffb000' : '#ff3b5c'));
        return { value: v, itemStyle: { color: col } };
      }),
      label: { show: true, position: 'right', fontSize: 10, color: '#fff', fontFamily: 'JetBrains Mono', formatter: function(p){ return p.value == null ? 'n/a' : p.value + '%'; } }
    }]
  });
  var scatter = __SCATTER__;
  var c2 = echarts.init(document.getElementById('chartPharmaRoePb'));
  c2.setOption({
    tooltip: { backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#00e5ff', fontFamily: 'JetBrains Mono' }, formatter: function(p){ return p.data[2] + ' · P/B ' + p.data[0] + 'x · ROE ' + p.data[1] + '%'; } },
    grid: { left: 50, right: 25, top: 25, bottom: 45 },
    xAxis: { name: 'P/B', type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    yAxis: { name: 'ROE (%)', type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    series: [{ type: 'scatter', data: scatter, symbolSize: 10,
      label: { show: true, formatter: function(p){ return p.data[2]; }, position: 'top', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono' },
      itemStyle: { color: '#00e5ff' } }]
  });
  var divLabels = __DIV_LABELS__, divValues = __DIV_VALUES__;
  var c3 = echarts.init(document.getElementById('chartPharmaDiv'));
  c3.setOption({
    tooltip: { trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' } },
    grid: { left: 50, right: 20, top: 25, bottom: 60 },
    xAxis: { type: 'category', data: divLabels, axisLine: darkTheme.axisLine, axisLabel: { rotate: 45, fontSize: 9, color: '#a0a6b5' } },
    yAxis: { type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    series: [{ type: 'bar', data: divValues, itemStyle: { color: '#00e676' },
      label: { show: true, position: 'top', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono', formatter: '{c}%' } }]
  });
  var c4 = echarts.init(document.getElementById('chartPharmaMargins'));
  c4.setOption({
    tooltip: { trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' } },
    legend: { data: ['Gross Margin', 'Net Margin'], top: 0, textStyle: { fontSize: 10, color: '#a0a6b5', fontFamily: 'JetBrains Mono' } },
    grid: { left: 50, right: 20, top: 30, bottom: 60 },
    xAxis: { type: 'category', data: __MG_LABELS__, axisLine: darkTheme.axisLine, axisLabel: { rotate: 45, fontSize: 9, color: '#a0a6b5' } },
    yAxis: { type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    series: [
      { name: 'Gross Margin', type: 'bar', data: __MG_GROSS__, itemStyle: { color: '#00e5ff' } },
      { name: 'Net Margin', type: 'bar', data: __MG_NET__, itemStyle: { color: '#00e676' } }
    ]
  });
  var c5 = echarts.init(document.getElementById('chartPharmaRadar'));
  c5.setOption({
    tooltip: { backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' } },
    legend: { bottom: 0, textStyle: { fontSize: 10, color: '#ffffff', fontFamily: 'JetBrains Mono' }, type: 'scroll' },
    radar: {
      indicator: [
        { name: 'Biên Gộp\n(Sức mạnh giá)', max: 100 },
        { name: 'Biên Ròng\n(Quản trị CP)', max: 100 },
        { name: 'ROE\n(Sinh lời vốn)', max: 100 },
        { name: 'Cổ Tức\n(Lợi tức tiền)', max: 100 },
        { name: 'An Toàn Vốn\n(Ít nợ vay)', max: 100 }
      ],
      radius: '62%', center: ['50%', '46%'],
      axisName: { fontSize: 10, color: '#ffffff', fontFamily: 'JetBrains Mono', fontWeight: 'bold' },
      splitLine: { lineStyle: { color: '#2e3342' } }, splitArea: { show: false }
    },
    series: [{ type: 'radar', data: __RADAR_DATA__.map(function(v, i){
        var cols = ['#00e5ff', '#00e676', '#ffb000', '#ff3b5c', '#c084fc'];
        return { value: v, name: __RADAR_NAMES__[i], itemStyle: { color: cols[i % cols.length] } };
      }), areaStyle: { opacity: 0.15 }, symbolSize: 4 }]
  });
  var c6 = echarts.init(document.getElementById('chartPharmaChannel'));
  c6.setOption({
    tooltip: { trigger: 'item', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' }, formatter: '{b}: {c} mã ({d}%)' },
    legend: { bottom: 0, textStyle: { fontSize: 9, color: '#a0a6b5', fontFamily: 'JetBrains Mono' } },
    series: [{ type: 'pie', radius: ['38%','65%'], data: [
      { name: 'OTC chủ đạo', value: __OTC_N__, itemStyle: { color: '#00e5ff' } },
      { name: 'ETC chủ đạo', value: __ETC_N__, itemStyle: { color: '#00e676' } },
      { name: 'Cân bằng OTC/ETC', value: __BAL_N__, itemStyle: { color: '#ffb000' } },
      { name: 'Khác (phân phối/bệnh viện)', value: __OTHER_N__, itemStyle: { color: '#757b8a' } }
    ], label: { fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono', formatter: '{b}\n{d}%' } }]
  });
  var c7 = echarts.init(document.getElementById('chartPharmaPE'));
  c7.setOption({
    tooltip: { trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' } },
    grid: { left: 50, right: 20, top: 20, bottom: 60 },
    xAxis: { type: 'category', data: __PE_LABELS__, axisLine: darkTheme.axisLine, axisLabel: { rotate: 45, fontSize: 9, color: '#a0a6b5' } },
    yAxis: { type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    series: [{ type: 'bar', data: __PE_VALUES__, itemStyle: { color: '#ffb000' },
      label: { show: true, position: 'top', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono' } }]
  });
  var c8 = echarts.init(document.getElementById('chartPharmaPB'));
  c8.setOption({
    tooltip: { trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' } },
    grid: { left: 50, right: 20, top: 20, bottom: 60 },
    xAxis: { type: 'category', data: __PB_LABELS__, axisLine: darkTheme.axisLine, axisLabel: { rotate: 45, fontSize: 9, color: '#a0a6b5' } },
    yAxis: { type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    series: [{ type: 'bar', data: __PB_VALUES__, itemStyle: { color: '#00e5ff' },
      label: { show: true, position: 'top', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono' } }]
  });
  var c9 = echarts.init(document.getElementById('chartPharmaROE'));
  c9.setOption({
    tooltip: { trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' } },
    grid: { left: 50, right: 20, top: 20, bottom: 60 },
    xAxis: { type: 'category', data: __ROE_LABELS__, axisLine: darkTheme.axisLine, axisLabel: { rotate: 45, fontSize: 9, color: '#a0a6b5' } },
    yAxis: { type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    series: [{ type: 'bar', data: __ROE_VALUES__, itemStyle: { color: '#00e676' },
      label: { show: true, position: 'top', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono' } }]
  });
  var c10 = echarts.init(document.getElementById('chartPharmaRR'));
  c10.setOption({
    tooltip: { backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' }, formatter: function(p){ return p.data[2] + ' · Vol ' + p.data[0] + '% · 1Y ' + p.data[1] + '%'; } },
    grid: { left: 55, right: 20, top: 25, bottom: 45 },
    xAxis: { name: 'Vol 1Y (%)', type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    yAxis: { name: '1Y (%)', type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    series: [{ type: 'scatter', data: __RR_DATA__, symbolSize: 10,
      label: { show: true, formatter: function(p){ return p.data[2]; }, position: 'top', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono' },
      itemStyle: { color: '#ff3b5c' } }]
  });
  var c11 = echarts.init(document.getElementById('chartPharmaPEReturn'));
  c11.setOption({
    tooltip: { backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' }, formatter: function(p){ return p.data[2] + ' · P/E ' + p.data[0] + 'x · 1Y ' + p.data[1] + '%'; } },
    grid: { left: 55, right: 20, top: 25, bottom: 45 },
    xAxis: { name: 'P/E (x)', type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    yAxis: { name: '1Y (%)', type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    series: [{ type: 'scatter', data: __PE_RR_DATA__, symbolSize: 10,
      label: { show: true, formatter: function(p){ return p.data[2]; }, position: 'top', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono' },
      itemStyle: { color: '#00e5ff' } }]
  });
  var c12 = echarts.init(document.getElementById('chartPharmaCash'));
  c12.setOption({
    tooltip: { trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' } },
    grid: { left: 55, right: 20, top: 25, bottom: 60 },
    xAxis: { type: 'category', data: __CASH_LABELS__, axisLine: darkTheme.axisLine, axisLabel: { rotate: 45, fontSize: 9, color: '#a0a6b5' } },
    yAxis: { type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    series: [{ type: 'bar', data: __CASH_VALUES__, itemStyle: { color: '#00e5ff' },
      label: { show: true, position: 'top', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono' } }]
  });
  var c13 = echarts.init(document.getElementById('chartPharmaSens'));
  c13.setOption({
    tooltip: {position: 'top', formatter: function(p){
      return 'Ke ' + (__SENS_KE__[p.data[0]]*100).toFixed(1) + '% · g ' +
             (__SENS_G__[p.data[1]]*100).toFixed(1) + '% → ' + p.data[2].toLocaleString('vi-VN') + ' đ';
    }},
    grid: {left: 60, right: 20, top: 20, bottom: 65},
    xAxis: {type: 'category', data: __SENS_KE__.map(function(v){return (v*100).toFixed(1)+'%'}), name: 'Ke'},
    yAxis: {type: 'category', data: __SENS_G__.map(function(v){return (v*100).toFixed(1)+'%'}), name: 'g'},
    visualMap: {min: 30000, max: 200000, calculable: true, orient: 'horizontal',
      left: 'center', bottom: 0, textStyle: {fontSize: 9}},
    series: [{type: 'heatmap', data: __SENS_DATA__,
      label: {show: true, fontSize: 8, formatter: function(p){return (p.data[2]/1000).toFixed(0)+'k'}}}]
  });
  window.addEventListener('resize', function(){ c1.resize(); c2.resize(); c3.resize(); c4.resize(); c5.resize(); c6.resize(); c7.resize(); c8.resize(); c9.resize(); c10.resize(); c11.resize(); c12.resize(); c13.resize(); });
})();
</script>
"""
    chart_js = (chart_js
                .replace("__MOS_LABELS__", json.dumps(mos_labels))
                .replace("__MOS_VALUES__", json.dumps(mos_values))
                .replace("__MOS_COLORS__", json.dumps(mos_colors))
                .replace("__SCATTER__", json.dumps(scatter))
                .replace("__DIV_LABELS__", json.dumps(div_labels))
                .replace("__DIV_VALUES__", json.dumps(div_values))
                .replace("__MG_LABELS__", json.dumps(mg_labels))
                .replace("__MG_GROSS__", json.dumps(mg_gross))
                .replace("__MG_NET__", json.dumps(mg_net))
                .replace("__RADAR_DATA__", json.dumps(radar_data))
                .replace("__RADAR_NAMES__", json.dumps(radar_symbols))
                .replace("__OTC_N__", str(otc_n))
                .replace("__ETC_N__", str(etc_n))
                .replace("__BAL_N__", str(balance_n))
                .replace("__OTHER_N__", str(other_n))
                .replace("__PE_LABELS__", json.dumps(pe_labels))
                .replace("__PE_VALUES__", json.dumps(pe_values))
                .replace("__PB_LABELS__", json.dumps(pb_labels))
                .replace("__PB_VALUES__", json.dumps(pb_values))
                .replace("__ROE_LABELS__", json.dumps(roe_labels))
                .replace("__ROE_VALUES__", json.dumps(roe_values))
                .replace("__RR_DATA__", json.dumps(rr))
                .replace("__PE_RR_DATA__", json.dumps(pe_rr))
                .replace("__CASH_LABELS__", json.dumps(cash_labels))
                .replace("__CASH_VALUES__", json.dumps(cash_values))
                .replace("__SENS_DATA__", json.dumps(sens_data))
                .replace("__SENS_KE__", json.dumps(kes))
                .replace("__SENS_G__", json.dumps(gs)))

    html = f"""<!DOCTYPE html>
<html lang="vi"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ngành Dược phẩm & Y tế — 17 mã (v2.1-rc3.1) [CONSOLE 8-BIT]</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>{CSS}</style></head>
<body><div class="wrap">

<!-- Terminal Window Top Bar -->
<div class="terminal-top-strip">
  <div class="terminal-dots">
    <span class="t-dot t-red"></span>
    <span class="t-dot t-amber"></span>
    <span class="t-dot t-green"></span>
    <span class="t-title">tty1 · stockvn@terminal // pharma-17-analysis</span>
  </div>
  <div class="terminal-meta">
    <span class="t-badge-live"><span class="t-pulse"></span> ONLINE</span>
    <span class="t-sep">│</span>
    <span>SSOT_PHARMA</span>
    <span class="t-sep">│</span>
    <span>{df['as_of_date'].iloc[0]}</span>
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
    <a href="bat-dong-san.html" class="portal-nav-item">[02] BẤT ĐỘNG SẢN (75)</a>
    <a href="duoc-pham.html" class="portal-nav-item active">[03] DƯỢC PHẨM (17)</a>
    <a href="hpg-deepdive.html" class="portal-nav-item">[04] HÒA PHÁT (HPG)</a>
    <a href="mbb-deepdive.html" class="portal-nav-item">[05] MBB (NGÂN HÀNG)</a>
    <a href="vhm-deepdive.html" class="portal-nav-item">[06] VINHOMES (VHM)</a>
    <a href="idc-deepdive.html" class="portal-nav-item">[07] IDICO (IDC)</a>
  </div>
</nav>

<header>
  <div class="badge">[SƠ BỘ · PRELIMINARY] · 2.1-rc3.1</div>
  <h1>NGÀNH DƯỢC PHẨM &amp; CHĂM SÓC SỨC KHỎE — 17 MÃ</h1>
  <div class="muted">Dữ liệu giá: {df['as_of_date'].iloc[0]} · Phương pháp: Justified P/B · Ke {pct(df['ke'].iloc[0])} + liquidity premium (0–20%) · g {pct(df['g'].iloc[0])} · Signal Gate: {n_gate}/{n} PASS</div>
</header>

<div class="grid">
  <div class="card"><div class="k">Tổng số mã</div><div class="v" style="color:var(--num-cyan);">{n}</div></div>
  <div class="card"><div class="k">P/E Trung vị</div><div class="v" style="color:var(--num-amber);">{fmt(med_pe,1)}x</div></div>
  <div class="card"><div class="k">P/B Trung vị</div><div class="v" style="color:var(--num-amber);">{fmt(med_pb,2)}x</div></div>
  <div class="card"><div class="k">ROE Trung vị</div><div class="v" style="color:var(--num-green);">{fmt(med_roe,1)}%</div></div>
  <div class="card"><div class="k">Cổ tức Trung vị</div><div class="v" style="color:var(--num-green);">{fmt(med_dy,1)}%</div></div>
</div>

<div class="box blue"><b>[#] PHÂN LOẠI TÍN HIỆU ĐỊNH GIÁ:</b> <span style="color:var(--num-green)">{n_up} thấp hơn giá trị</span> · <span style="color:var(--num-amber)">{n_fair} gần giá trị</span> · <span style="color:var(--num-red)">{n_down} cao hơn giá trị</span> · <span style="color:var(--muted)">{n_none} chưa có tín hiệu</span>.</div>

<h2>A1. Data Provenance &amp; Audit</h2>
<div class="table-wrap"><table>
<thead><tr><th>Hạng mục</th><th>Giá trị</th></tr></thead><tbody>
<tr><td>Nguồn dữ liệu</td><td>pharma_ecosystem_comparison.csv (nhập tay)</td></tr>
<tr><td>Phương pháp</td><td>Justified P/B</td></tr>
<tr><td>Ngày dữ liệu</td><td>{df['as_of_date'].iloc[0]}</td></tr>
<tr><td>Đối chiếu PDF</td><td>0/17</td></tr>
<tr><td>Cross-foot</td><td>Chưa chạy</td></tr>
<tr><td>Signal Gate</td><td>{n_gate}/{n} PASS</td></tr>
</tbody></table></div>

<h2>Top 5 Cổ phiếu theo Biên an toàn (MoS)</h2>
<div class="box teal"><ul>{top_html}</ul></div>

<div class="cli-divider">-- ------------------------------------------------------------------------------------------------------ --</div>

{chart_html}

<div class="cli-divider">-- ------------------------------------------------------------------------------------------------------ --</div>

<h2>Bảng đối chiếu định lượng 17 Cổ phiếu Dược phẩm</h2>
<div class="table-wrap"><table>
<thead><tr><th>Mã / Phân khúc</th><th>Giá (VNĐ)</th><th>P/E</th><th>P/B</th><th>ROE</th><th>D/E</th><th>Yield</th><th>FV (Justified P/B)</th><th>MoS</th><th>Upside</th><th>Tín hiệu</th><th>Gate</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>

<h2>A2. Data Gaps &amp; Limitations</h2>
<div class="box">
<b>CÔNG THỨC:</b> Justified P/B = (ROE − g)/(Ke − g); BVPS<sub>implied</sub> = P/(P/B); EPS<sub>implied</sub> = P/(P/E); FV = BVPS<sub>implied</sub> × Justified P/B.<br>
<b>GIỚI HẠN:</b> Toàn bộ input lấy từ <code>pharma_ecosystem_comparison.csv</code> (nhập tay, chưa đối chiếu PDF); <b>không có số CP</b> nên không tính equity_total/BVPS thực; chưa có cross-foot; Ke/g còn "ĐIỀN". Vì vậy mọi dòng là <b>SƠ BỘ</b> và không dùng để ra quyết định đầu tư.
</div>

<section id="disclaimer" style="margin-top:2rem;padding:1rem 1.2rem;border:1px dashed var(--line-dashed);background:var(--card);">
<b style="color:#fff;">[!] TUYÊN BỐ MIỄN TRỪ TRÁCH NHIỆM PHÁP LÝ</b>
<p class="muted" style="margin-top:0.4rem;line-height:1.6;">Nội dung là phân tích định lượng dựa trên dữ liệu công khai, chỉ mang tính tham khảo, không phải tư vấn hoặc khuyến nghị đầu tư chứng khoán. Kết quả phụ thuộc giả định mô hình; giá trị nội tại có thể sai lệch đáng kể. Người đọc tự chịu trách nhiệm về quyết định của mình và nên tham khảo tổ chức được cấp phép. Ngày dữ liệu: {df['as_of_date'].iloc[0]} · Phiên bản: {df['version'].iloc[0]} · Run: {df['run_id'].iloc[0]}.</p>
</section>
<div class="box" style="display:flex;justify-content:space-between;align-items:center;background:#06070a;border:1px solid #222634;font-size:0.72rem;color:#7b8396;padding:0.4rem 0.8rem;margin-top:1.5rem;flex-wrap:wrap;gap:0.5rem;">
  <div>
    <span style="background:var(--num-green);color:#000;font-weight:800;padding:0.1rem 0.4rem;">[NORMAL]</span>
    <span style="color:var(--num-cyan);font-weight:700;margin-left:0.5rem;">STATUS: SƠ BỘ</span>
    <span style="margin-left:0.5rem;">METHOD: JUSTIFIED P/B</span>
  </div>
  <div>
    <span>AS-OF: {df['as_of_date'].iloc[0]}</span>
    <span style="margin-left:0.5rem;color:var(--num-green);">● READY</span>
  </div>
</div>
{chart_js}
</div></body></html>"""
    html = portal_layout.inject(html, active="duoc-pham", prefix="", terminal=True)
    OUT.write_text(html, encoding="utf-8")
    print("[OK]", OUT)


if __name__ == "__main__":
    main()
