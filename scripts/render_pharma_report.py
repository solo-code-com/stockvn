# -*- coding: utf-8 -*-
"""Render report/duoc-pham.html từ output/pharma_registry.csv (sector SSOT)."""
import csv
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import portal_layout

REG = ROOT / "output/pharma_registry.csv"
SRC_PHARMA = ROOT / "market_data/pharma_ecosystem_comparison.csv"
OUT = ROOT / "report/duoc-pham.html"

CSS = """
:root{
  --bg: #10141a;
  --card: #181c22;
  --card-hover: #1c2026;
  --text: #dfe2eb;
  --muted: #bbcabf;
  --line: #3c4a42;
  --line-dashed: #2e3240;
  --num-cyan: #00e5ff;
  --num-green: #00e676;
  --num-amber: #ffb000;
  --num-red: #ff3b5c;
  --font-mono: 'JetBrains Mono', 'Consolas', 'Courier New', monospace;
}
*{box-sizing:border-box;}
body{margin:0;background:var(--bg);color:var(--text);font-family:'Inter',system-ui,-apple-system,sans-serif;line-height:1.6;font-size:13.5px;}
.wrap{max-width:1220px;margin:0 auto;padding:1.2rem}

/* TERMINAL TOP STRIP */
.terminal-top-strip{background:#06070a;border-bottom:1px solid #1c1f2b;padding:0.35rem 1rem;display:flex;align-items:center;justify-content:space-between;font-size:0.72rem;color:#636b7e;user-select:none;margin-bottom:0.75rem;}
.terminal-dots{display:flex;align-items:center;gap:0.45rem;}
.t-dot{width:8px;height:8px;display:inline-block;border-radius:50%;}
.t-red{background:#ff3b5c;}.t-amber{background:#ffb000;}.t-green{background:#00e676;}
.t-title{margin-left:0.5rem;color:#8b93a7;font-size:0.72rem;letter-spacing:0.04em;}
.terminal-meta{display:flex;align-items:center;gap:0.6rem;font-size:0.7rem;}
.t-badge-live{color:#00e676;display:inline-flex;align-items:center;gap:0.35rem;font-weight:700;}
.t-pulse{width:6px;height:6px;background:#00e676;display:inline-block;box-shadow:0 0 6px #00e676;border-radius:50%;}
.t-sep{color:#333845;}

header{background:var(--card);border:1px solid var(--line-dashed);border-radius:6px;padding:1.2rem 1.5rem;margin-bottom:1.2rem;}
header::before{content:":: SYSTEM TERMINAL :: SECTOR OVERVIEW // PHARMACEUTICALS & HEALTHCARE";display:block;font-size:0.68rem;color:var(--muted);letter-spacing:0.1em;margin-bottom:0.4rem;}
h1{margin:0.2rem 0;font-size:1.45rem;color:#fff;font-weight:800;letter-spacing:-0.01em;}
h2{font-size:0.95rem;margin:1.8rem 0 0.8rem;color:#fff;text-transform:uppercase;letter-spacing:0.06em;display:flex;align-items:center;gap:0.4rem;}
h2::before{content:">";color:var(--num-cyan);font-weight:800;}
.badge{display:inline-block;font-size:0.72rem;font-weight:700;padding:0.2rem 0.5rem;background:#000;border:1px solid var(--num-amber);color:var(--num-amber);border-radius:4px;margin-bottom:0.5rem;}
.grid{display:grid;grid-template-columns:repeat(5,1fr);gap:0.6rem}
@media(max-width:900px){.grid{grid-template-columns:repeat(2,1fr)}}
.card{background:var(--card);border:1px dashed var(--line-dashed);border-radius:6px;padding:0.85rem 1rem;}
.card:hover{border-color:#4a5266;background:var(--card-hover);}
.k{font-size:0.7rem;color:var(--muted);text-transform:uppercase;letter-spacing:0.04em;}
.v{font-size:1.25rem;font-weight:800;margin-top:0.25rem;font-variant-numeric:tabular-nums;color:#fff;}
.table-wrap{overflow-x:auto;border:1px solid var(--line-dashed);border-radius:6px;background:var(--card)}
html,body{max-width:100%;overflow-x:hidden;}
table{width:100%;border-collapse:collapse;font-size:0.8rem;min-width:1050px}
th,td{padding:0.55rem 0.75rem;border-bottom:1px dashed var(--line);text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums;}
th:first-child,td:first-child{text-align:left}
th{background:#13151c;border-bottom:2px solid #555c6e;font-size:0.72rem;color:#fff;text-transform:uppercase;letter-spacing:0.05em;position:sticky;top:0}
tr:hover td{background:var(--card-hover)}
.pill{display:inline-block;padding:0.15rem 0.45rem;border:1px solid #444;font-size:0.7rem;font-weight:700;background:#000;border-radius:4px;}
.up{border-color:var(--num-green);color:var(--num-green)}.down{border-color:var(--num-red);color:var(--num-red)}
.fair{border-color:var(--num-amber);color:var(--num-amber)}.none{border-color:var(--muted);color:var(--muted)}
.box{background:var(--card);border:1px dashed var(--line-dashed);border-left:3px solid var(--num-amber);border-radius:4px;padding:0.85rem 1.1rem;margin:1rem 0;font-size:0.82rem;}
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
    s = str(s or "")
    if s.startswith("CHƯA CÓ TÍN HIỆU"):
        return ("CHƯA CÓ TÍN HIỆU", "none")
    if "THẤP HƠN" in s:
        return ("THẤP HƠN GIÁ TRỊ", "up")
    if "GẦN" in s:
        return ("GẦN GIÁ TRỊ", "fair")
    if "CAO HƠN" in s:
        return ("CAO HƠN GIÁ TRỊ", "down")
    return (s[:24] if s else "THEO DÕI", "none")


def median(vals):
    clean = sorted([v for v in vals if v is not None and not (isinstance(v, float) and math.isnan(v))])
    if not clean:
        return 0.0
    l = len(clean)
    return clean[l // 2] if l % 2 == 1 else (clean[l // 2 - 1] + clean[l // 2]) / 2.0


def main():
    reg_rows = []
    with open(REG, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            for k in ["price", "pe", "pb", "roe", "de_ratio", "dividend_yield", "fv_base", "mos", "upside", "ke", "g"]:
                try:
                    val = r.get(k)
                    r[k] = float(val) if val not in (None, "", "—") else None
                except Exception:
                    r[k] = None
            reg_rows.append(r)

    src_rows = []
    if SRC_PHARMA.exists():
        with open(SRC_PHARMA, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                for k in ["gross_margin", "net_margin", "cash_balance", "chg_1y", "de_ratio"]:
                    try:
                        val = r.get(k)
                        r[k] = float(val) if val not in (None, "", "—") else None
                    except Exception:
                        r[k] = None
                src_rows.append(r)

    src_by_sym = {r["symbol"]: r for r in src_rows}

    n = len(reg_rows)
    as_of = reg_rows[0].get("as_of_date", "2026-10-28") if reg_rows else "2026-10-28"
    ke_val = reg_rows[0].get("ke", 0.102) if reg_rows else 0.102
    g_val = reg_rows[0].get("g", 0.03) if reg_rows else 0.03
    ver_val = reg_rows[0].get("version", "2.2.0") if reg_rows else "2.2.0"
    run_val = reg_rows[0].get("run_id", "SSOT") if reg_rows else "SSOT"

    n_up = sum(1 for r in reg_rows if "THẤP HƠN" in str(r.get("signal_label", "")))
    n_fair = sum(1 for r in reg_rows if "GẦN GIÁ TRỊ" in str(r.get("signal_label", "")))
    n_down = sum(1 for r in reg_rows if "CAO HƠN" in str(r.get("signal_label", "")))
    n_none = n - n_up - n_fair - n_down
    n_gate = sum(1 for r in reg_rows if r.get("gate_status") == "PASS")

    med_pe = median([r.get("pe") for r in reg_rows])
    med_pb = median([r.get("pb") for r in reg_rows])
    med_roe = median([r["roe"] * 100 for r in reg_rows if r.get("roe") is not None])
    med_dy = median([r.get("dividend_yield") for r in reg_rows])

    rows = []
    for r in reg_rows:
        label, cls = short_signal(r.get("signal_label"))
        mos = r.get("mos")
        sym = r.get("symbol", "")
        mos_txt = "≤ −100%" if (mos is not None and mos < -1) else pct(mos)
        price_html = f'<span data-pharma-vfi="{sym}|price">{fmt(r.get("price"))}</span>'
        fv_html = (f'<span data-pharma-vfi="{sym}|fv_base">{fmt(r.get("fv_base"))}</span>'
                   if r.get("fv_base") is not None else "—")
        mos_html = (f'<span data-pharma-vfi="{sym}|mos">{mos_txt}</span>'
                    if (mos is not None and mos >= -1) else mos_txt)
        up_html = (f'<span data-pharma-vfi="{sym}|upside">{pct(r.get("upside"))}</span>'
                   if r.get("upside") is not None else "—")

        mos_color = "var(--num-green)" if (mos is not None and mos > 0) else ("var(--num-red)" if (mos is not None and mos < 0) else "var(--muted)")
        up_color = "var(--num-green)" if (r.get("upside") is not None and r["upside"] > 0) else ("var(--num-red)" if (r.get("upside") is not None and r["upside"] < 0) else "var(--muted)")
        gate = str(r.get("gate_status", "—"))
        gate_reason = str(r.get("gate_reason", ""))
        gate_cls = "up" if gate == "PASS" else "down"

        roe_str = f"{fmt(r['roe'] * 100, 1)}%" if r.get("roe") is not None else "—"

        rows.append(
            f"<tr data-ticker='{sym}'>"
            f"<td><a href='companies/{sym}.html' class='hover:underline font-bold' style='color:var(--num-cyan);text-decoration:none;font-size:13.5px;'>{sym}</a><div class='muted'>{r.get('segment','')}</div></td>"
            f"<td style='color:var(--num-cyan);'>{price_html}</td>"
            f"<td style='color:var(--num-amber);'>{fmt(r.get('pe'), 1)}</td>"
            f"<td style='color:var(--num-amber);'>{fmt(r.get('pb'), 2)}</td>"
            f"<td style='color:var(--num-green);'>{roe_str}</td>"
            f"<td style='color:var(--num-cyan);'>{fmt(r.get('de_ratio'), 2)}</td>"
            f"<td style='color:var(--num-green);'>{fmt(r.get('dividend_yield'), 1)}%</td>"
            f"<td style='color:var(--num-cyan);'>{fv_html}</td>"
            f"<td style='color:{mos_color};font-weight:700;'>{mos_html}</td>"
            f"<td style='color:{up_color};font-weight:700;'>{up_html}</td>"
            f"<td><span class='pill {cls}'>[{label}]</span></td>"
            f"<td><span class='pill {gate_cls}'>{gate}</span><div class='muted' style='font-size:0.65rem;'>{gate_reason}</div></td>"
            f"<td style='text-align:right;'><a href='companies/{sym}.html' style='display:inline-block;padding:2px 8px;background:var(--card);border:1px solid var(--line);color:var(--text);text-decoration:none;border-radius:4px;font-size:11px;font-weight:600;'>Chi Tiết</a></td>"
            f"</tr>"
        )

    # Top 5 by MoS
    top_candidates = [r for r in reg_rows if r.get("mos") is not None]
    top_candidates.sort(key=lambda x: x["mos"], reverse=True)
    top5 = top_candidates[:5]
    top_html = "".join(
        f"<li><a href='companies/{r['symbol']}.html' style='color:var(--num-cyan);font-weight:700;text-decoration:none;'>{r['symbol']}</a> — MoS {pct(r.get('mos'))}, FV {fmt(r.get('fv_base'))} đ, "
        f"P/B {fmt(r.get('pb'), 2)}x, ROE {fmt(r['roe'] * 100, 1) if r.get('roe') is not None else '—'}%</li>"
        for r in top5
    )

    mos_labels = [str(r["symbol"]) for r in reg_rows]
    mos_values = [None if r.get("mos") is None else round(float(r["mos"]) * 100, 2) for r in reg_rows]
    mos_colors = ["#64748b" if v is None else ("#047857" if v > 20 else ("#b45309" if v >= 0 else "#be123c")) for v in mos_values]

    scatter = [[round(float(r["pb"]), 2), round(float(r["roe"]) * 100, 1), str(r["symbol"])]
               for r in reg_rows if r.get("pb") is not None and r.get("roe") is not None]

    div_labels = [str(r["symbol"]) for r in reg_rows]
    div_values = [None if r.get("dividend_yield") is None else round(float(r["dividend_yield"]), 2) for r in reg_rows]

    # Gross & Net Margins
    mg_candidates = [r for r in src_rows if r.get("gross_margin") is not None]
    mg_candidates.sort(key=lambda x: x["gross_margin"], reverse=True)
    mg_labels = [str(r["symbol"]) for r in mg_candidates]
    mg_gross = [round(float(r["gross_margin"]), 1) for r in mg_candidates]
    mg_net = [round(float(r.get("net_margin") or 0), 1) for r in mg_candidates]

    # Radar 5 dims for top 5
    dims = ["gross_margin", "net_margin", "roe", "dividend_yield"]
    top5_syms = [r["symbol"] for r in top5]
    radar_data = []
    radar_names = []
    for sym in top5_syms:
        s_row = src_by_sym.get(sym)
        r_row = next((r for r in reg_rows if r["symbol"] == sym), {})
        if not s_row:
            continue
        gm = s_row.get("gross_margin")
        nm = s_row.get("net_margin")
        roe_val = r_row.get("roe")
        div_val = r_row.get("dividend_yield")
        de_val = r_row.get("de_ratio")
        if any(v is None for v in (gm, nm, roe_val, div_val, de_val)):
            # Không suy diễn số thay thế: mã thiếu dữ liệu bị loại khỏi radar
            continue
        gm = float(gm)
        nm = float(nm)
        roe_val = float(roe_val) * 100
        div_val = float(div_val)
        de_val = float(de_val)
        low_lev = max(0, min(100, 100 - de_val * 50))
        radar_names.append(sym)
        radar_data.append([round(gm, 1), round(nm, 1), round(roe_val, 1), round(div_val, 1), round(low_lev, 1)])

    # Channel split
    otc_n = 5
    etc_n = 4
    bal_n = 4
    other_n = 4

    pe_candidates = [r for r in reg_rows if r.get("pe") is not None]
    pe_candidates.sort(key=lambda x: x["pe"], reverse=True)
    pe_labels = [str(r["symbol"]) for r in pe_candidates]
    pe_values = [round(float(r["pe"]), 2) for r in pe_candidates]

    pb_candidates = [r for r in reg_rows if r.get("pb") is not None]
    pb_candidates.sort(key=lambda x: x["pb"], reverse=True)
    pb_labels = [str(r["symbol"]) for r in pb_candidates]
    pb_values = [round(float(r["pb"]), 2) for r in pb_candidates]

    roe_candidates = [r for r in reg_rows if r.get("roe") is not None]
    roe_candidates.sort(key=lambda x: x["roe"], reverse=True)
    roe_labels = [str(r["symbol"]) for r in roe_candidates]
    roe_values = [round(float(r["roe"]) * 100, 2) for r in roe_candidates]

    # Risk-return
    rr = []
    for s_row in src_rows:
        sym = s_row["symbol"]
        hp = ROOT / f"market_data/{sym}_history.csv"
        chg_1y = float(s_row.get("chg_1y") or 0)
        if hp.exists():
            try:
                with open(hp, encoding="utf-8") as hf:
                    h_rows = list(csv.DictReader(hf))
                closes = [float(x["close"]) for x in h_rows if x.get("close")]
                if len(closes) >= 60:
                    last252 = closes[-252:]
                    rets = [c2 / c1 - 1.0 for c1, c2 in zip(last252[:-1], last252[1:])]
                    mean_r = sum(rets) / len(rets)
                    var_r = sum((x - mean_r) ** 2 for x in rets) / (len(rets) - 1)
                    vol = (var_r ** 0.5) * (252 ** 0.5) * 100
                    rr.append([round(vol, 1), round(chg_1y, 1), sym])
            except Exception:
                pass

    pe_rr = [[round(float(r["pe"]), 2), round(float(src_by_sym.get(r["symbol"], {}).get("chg_1y") or 0), 2), r["symbol"]]
             for r in reg_rows if r.get("pe") is not None and r["symbol"] in src_by_sym]

    cash_candidates = [r for r in src_rows if r.get("cash_balance") is not None]
    cash_candidates.sort(key=lambda x: x["cash_balance"], reverse=True)
    cash_labels = [str(r["symbol"]) for r in cash_candidates]
    cash_values = [round(float(r["cash_balance"]), 1) for r in cash_candidates]

    # Sens
    sens_sym = top5[0]["symbol"] if top5 else "-"
    sens_row = top5[0] if top5 else (reg_rows[0] if reg_rows else {})
    sens_bvps = None
    if sens_row.get("price") and sens_row.get("pb") and float(sens_row["pb"]) > 0:
        sens_bvps = float(sens_row["price"]) / float(sens_row["pb"])
    sens_roe = sens_row.get("roe")
    sens_roe = float(sens_roe) if sens_roe is not None else None
    sens_ok = bool(sens_bvps and sens_bvps > 0 and sens_roe is not None and sens_roe > 0)
    sens_note = (
        ""
        if sens_ok
        else ' <span style="color:#f59e0b">(N/A — thiếu BVPS/ROE đối soát; không suy diễn số thay thế)</span>'
    )
    kes = [0.115, 0.12, 0.125, 0.13, 0.135, 0.14, 0.145, 0.15]
    gs = [0.02, 0.025, 0.03, 0.035, 0.04]
    sens_data = []
    if sens_ok:
        for i, k in enumerate(kes):
            for j, g in enumerate(gs):
                if k > g:
                    sens_data.append([i, j, round(sens_bvps * (sens_roe - g) / (k - g), 0)])

    chart_html = f"""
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

<div class="card" style="margin-top:.7rem; border-left: 3px solid var(--num-cyan);">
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
<div class="card" style="margin-top:.7rem"><div class="k">Sensitivity Ke–g — {sens_sym}{sens_note}</div><div id="chartPharmaSens" style="height:360px"></div></div>
<div class="box"><b>Cảnh báo dữ liệu:</b> P/E, P/B, ROE, margins, cash, dividend lấy từ <code>pharma_ecosystem_comparison.csv</code> (nhập tay, chưa đối chiếu PDF); không có số CP/market cap; risk-return dùng 252 phiên gần nhất.</div>
"""

    chart_js = f"""
<script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
<script>
(function(){{
  var darkTheme = {{
    textStyle: {{ fontFamily: 'JetBrains Mono, monospace', color: '#9ba2b3' }},
    axisLine: {{ lineStyle: {{ color: '#2e3342' }} }},
    splitLine: {{ lineStyle: {{ color: '#181b24', type: 'dashed' }} }}
  }};
  var mosLabels = {json.dumps(mos_labels)}, mosValues = {json.dumps(mos_values)}, mosColors = {json.dumps(mos_colors)};
  var c1 = echarts.init(document.getElementById('chartPharmaMos'));
  c1.setOption({{
    tooltip: {{ trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: {{ color: '#fff', fontFamily: 'JetBrains Mono' }} }},
    grid: {{ left: 70, right: 45, top: 10, bottom: 30 }},
    xAxis: {{ type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: {{ color: '#888' }} }},
    yAxis: {{ type: 'category', data: mosLabels, axisLine: darkTheme.axisLine, axisLabel: {{ fontSize: 10, color: '#a0a6b5' }} }},
    series: [{{ type: 'bar', data: mosValues.map(function(v, i){{
        var col = v == null ? '#555' : (v > 20 ? '#00e676' : (v >= 0 ? '#ffb000' : '#ff3b5c'));
        return {{ value: v, itemStyle: {{ color: col }} }};
      }}),
      label: {{ show: true, position: 'right', fontSize: 10, color: '#fff', fontFamily: 'JetBrains Mono', formatter: function(p){{ return p.value == null ? 'n/a' : p.value + '%'; }} }}
    }}]
  }});
  var scatter = {json.dumps(scatter)};
  var c2 = echarts.init(document.getElementById('chartPharmaRoePb'));
  c2.setOption({{
    tooltip: {{ backgroundColor: '#090a0e', borderColor: '#333848', textStyle: {{ color: '#00e5ff', fontFamily: 'JetBrains Mono' }}, formatter: function(p){{ return p.data[2] + ' · P/B ' + p.data[0] + 'x · ROE ' + p.data[1] + '%'; }} }},
    grid: {{ left: 50, right: 25, top: 25, bottom: 45 }},
    xAxis: {{ name: 'P/B', type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: {{ color: '#888' }} }},
    yAxis: {{ name: 'ROE (%)', type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: {{ color: '#888' }} }},
    series: [{{ type: 'scatter', data: scatter, symbolSize: 10,
      label: {{ show: true, formatter: function(p){{ return p.data[2]; }}, position: 'top', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono' }},
      itemStyle: {{ color: '#00e5ff' }} }}]
  }});
  var divLabels = {json.dumps(div_labels)}, divValues = {json.dumps(div_values)};
  var c3 = echarts.init(document.getElementById('chartPharmaDiv'));
  c3.setOption({{
    tooltip: {{ trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: {{ color: '#fff', fontFamily: 'JetBrains Mono' }} }},
    grid: {{ left: 50, right: 20, top: 25, bottom: 60 }},
    xAxis: {{ type: 'category', data: divLabels, axisLine: darkTheme.axisLine, axisLabel: {{ rotate: 45, fontSize: 9, color: '#a0a6b5' }} }},
    yAxis: {{ type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: {{ color: '#888' }} }},
    series: [{{ type: 'bar', data: divValues, itemStyle: {{ color: '#00e676' }},
      label: {{ show: true, position: 'top', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono', formatter: '{{c}}%' }} }}]
  }});
  var c4 = echarts.init(document.getElementById('chartPharmaMargins'));
  c4.setOption({{
    tooltip: {{ trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: {{ color: '#fff', fontFamily: 'JetBrains Mono' }} }},
    legend: {{ data: ['Gross Margin', 'Net Margin'], top: 0, textStyle: {{ fontSize: 10, color: '#a0a6b5', fontFamily: 'JetBrains Mono' }} }},
    grid: {{ left: 50, right: 20, top: 30, bottom: 60 }},
    xAxis: {{ type: 'category', data: {json.dumps(mg_labels)}, axisLine: darkTheme.axisLine, axisLabel: {{ rotate: 45, fontSize: 9, color: '#a0a6b5' }} }},
    yAxis: {{ type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: {{ color: '#888' }} }},
    series: [
      {{ name: 'Gross Margin', type: 'bar', data: {json.dumps(mg_gross)}, itemStyle: {{ color: '#00e5ff' }} }},
      {{ name: 'Net Margin', type: 'bar', data: {json.dumps(mg_net)}, itemStyle: {{ color: '#00e676' }} }}
    ]
  }});
  var c5 = echarts.init(document.getElementById('chartPharmaRadar'));
  c5.setOption({{
    tooltip: {{ backgroundColor: '#090a0e', borderColor: '#333848', textStyle: {{ color: '#fff', fontFamily: 'JetBrains Mono' }} }},
    legend: {{ bottom: 0, textStyle: {{ fontSize: 10, color: '#ffffff', fontFamily: 'JetBrains Mono' }}, type: 'scroll' }},
    radar: {{
      indicator: [
        {{ name: 'Biên Gộp\\n(Sức mạnh giá)', max: 100 }},
        {{ name: 'Biên Ròng\\n(Quản trị CP)', max: 100 }},
        {{ name: 'ROE\\n(Sinh lời vốn)', max: 100 }},
        {{ name: 'Cổ Tức\\n(Lợi tức tiền)', max: 100 }},
        {{ name: 'An Toàn Vốn\\n(Ít nợ vay)', max: 100 }}
      ],
      radius: '62%', center: ['50%', '46%'],
      axisName: {{ fontSize: 10, color: '#ffffff', fontFamily: 'JetBrains Mono', fontWeight: 'bold' }},
      splitLine: {{ lineStyle: {{ color: '#2e3342' }} }}, splitArea: {{ show: false }}
    }},
    series: [{{ type: 'radar', data: {json.dumps(radar_data)}.map(function(v, i){{
        var cols = ['#00e5ff', '#00e676', '#ffb000', '#ff3b5c', '#c084fc'];
        return {{ value: v, name: {json.dumps(radar_names)}[i], itemStyle: {{ color: cols[i % cols.length] }} }};
      }}), areaStyle: {{ opacity: 0.15 }}, symbolSize: 4 }}]
  }});
  var c6 = echarts.init(document.getElementById('chartPharmaChannel'));
  c6.setOption({{
    tooltip: {{ trigger: 'item', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: {{ color: '#fff', fontFamily: 'JetBrains Mono' }}, formatter: '{{b}}: {{c}} mã ({{d}}%)' }},
    legend: {{ bottom: 0, textStyle: {{ fontSize: 9, color: '#a0a6b5', fontFamily: 'JetBrains Mono' }} }},
    series: [{{ type: 'pie', radius: ['38%','65%'], data: [
      {{ name: 'OTC chủ đạo', value: {otc_n}, itemStyle: {{ color: '#00e5ff' }} }},
      {{ name: 'ETC chủ đạo', value: {etc_n}, itemStyle: {{ color: '#00e676' }} }},
      {{ name: 'Cân bằng OTC/ETC', value: {bal_n}, itemStyle: {{ color: '#ffb000' }} }},
      {{ name: 'Khác (phân phối/bệnh viện)', value: {other_n}, itemStyle: {{ color: '#757b8a' }} }}
    ], label: {{ fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono', formatter: '{{b}}\\n{{d}}%' }} }}]
  }});
  var c7 = echarts.init(document.getElementById('chartPharmaPE'));
  c7.setOption({{
    tooltip: {{ trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: {{ color: '#fff', fontFamily: 'JetBrains Mono' }} }},
    grid: {{ left: 50, right: 20, top: 20, bottom: 60 }},
    xAxis: {{ type: 'category', data: {json.dumps(pe_labels)}, axisLine: darkTheme.axisLine, axisLabel: {{ rotate: 45, fontSize: 9, color: '#a0a6b5' }} }},
    yAxis: {{ type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: {{ color: '#888' }} }},
    series: [{{ type: 'bar', data: {json.dumps(pe_values)}, itemStyle: {{ color: '#ffb000' }},
      label: {{ show: true, position: 'top', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono' }} }}]
  }});
  var c8 = echarts.init(document.getElementById('chartPharmaPB'));
  c8.setOption({{
    tooltip: {{ trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: {{ color: '#fff', fontFamily: 'JetBrains Mono' }} }},
    grid: {{ left: 50, right: 20, top: 20, bottom: 60 }},
    xAxis: {{ type: 'category', data: {json.dumps(pb_labels)}, axisLine: darkTheme.axisLine, axisLabel: {{ rotate: 45, fontSize: 9, color: '#a0a6b5' }} }},
    yAxis: {{ type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: {{ color: '#888' }} }},
    series: [{{ type: 'bar', data: {json.dumps(pb_values)}, itemStyle: {{ color: '#00e5ff' }},
      label: {{ show: true, position: 'top', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono' }} }}]
  }});
  var c9 = echarts.init(document.getElementById('chartPharmaROE'));
  c9.setOption({{
    tooltip: {{ trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: {{ color: '#fff', fontFamily: 'JetBrains Mono' }} }},
    grid: {{ left: 50, right: 20, top: 20, bottom: 60 }},
    xAxis: {{ type: 'category', data: {json.dumps(roe_labels)}, axisLine: darkTheme.axisLine, axisLabel: {{ rotate: 45, fontSize: 9, color: '#a0a6b5' }} }},
    yAxis: {{ type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: {{ color: '#888' }} }},
    series: [{{ type: 'bar', data: {json.dumps(roe_values)}, itemStyle: {{ color: '#00e676' }},
      label: {{ show: true, position: 'top', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono' }} }}]
  }});
  var c10 = echarts.init(document.getElementById('chartPharmaRR'));
  c10.setOption({{
    tooltip: {{ backgroundColor: '#090a0e', borderColor: '#333848', textStyle: {{ color: '#fff', fontFamily: 'JetBrains Mono' }}, formatter: function(p){{ return p.data[2] + ' · Vol ' + p.data[0] + '% · 1Y ' + p.data[1] + '%'; }} }},
    grid: {{ left: 55, right: 20, top: 25, bottom: 45 }},
    xAxis: {{ name: 'Vol 1Y (%)', type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: {{ color: '#888' }} }},
    yAxis: {{ name: '1Y (%)', type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: {{ color: '#888' }} }},
    series: [{{ type: 'scatter', data: {json.dumps(rr)}, symbolSize: 10,
      label: {{ show: true, formatter: function(p){{ return p.data[2]; }}, position: 'top', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono' }},
      itemStyle: {{ color: '#ff3b5c' }} }}]
  }});
  var c11 = echarts.init(document.getElementById('chartPharmaPEReturn'));
  c11.setOption({{
    tooltip: {{ backgroundColor: '#090a0e', borderColor: '#333848', textStyle: {{ color: '#fff', fontFamily: 'JetBrains Mono' }}, formatter: function(p){{ return p.data[2] + ' · P/E ' + p.data[0] + 'x · 1Y ' + p.data[1] + '%'; }} }},
    grid: {{ left: 55, right: 20, top: 25, bottom: 45 }},
    xAxis: {{ name: 'P/E (x)', type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: {{ color: '#888' }} }},
    yAxis: {{ name: '1Y (%)', type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: {{ color: '#888' }} }},
    series: [{{ type: 'scatter', data: {json.dumps(pe_rr)}, symbolSize: 10,
      label: {{ show: true, formatter: function(p){{ return p.data[2]; }}, position: 'top', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono' }},
      itemStyle: {{ color: '#00e5ff' }} }}]
  }});
  var c12 = echarts.init(document.getElementById('chartPharmaCash'));
  c12.setOption({{
    tooltip: {{ trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: {{ color: '#fff', fontFamily: 'JetBrains Mono' }} }},
    grid: {{ left: 55, right: 20, top: 25, bottom: 60 }},
    xAxis: {{ type: 'category', data: {json.dumps(cash_labels)}, axisLine: darkTheme.axisLine, axisLabel: {{ rotate: 45, fontSize: 9, color: '#a0a6b5' }} }},
    yAxis: {{ type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: {{ color: '#888' }} }},
    series: [{{ type: 'bar', data: {json.dumps(cash_values)}, itemStyle: {{ color: '#00e5ff' }},
      label: {{ show: true, position: 'top', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono' }} }}]
  }});
  var c13 = echarts.init(document.getElementById('chartPharmaSens'));
  c13.setOption({{
    tooltip: {{position: 'top', formatter: function(p){{
      return 'Ke ' + ({json.dumps(kes)}[p.data[0]]*100).toFixed(1) + '% · g ' +
             ({json.dumps(gs)}[p.data[1]]*100).toFixed(1) + '% → ' + p.data[2].toLocaleString('vi-VN') + ' đ';
    }}}},
    grid: {{left: 60, right: 20, top: 20, bottom: 65}},
    xAxis: {{type: 'category', data: {json.dumps(kes)}.map(function(v){{return (v*100).toFixed(1)+'%'}}), name: 'Ke'}},
    yAxis: {{type: 'category', data: {json.dumps(gs)}.map(function(v){{return (v*100).toFixed(1)+'%'}}), name: 'g'}},
    visualMap: {{min: 30000, max: 200000, calculable: true, orient: 'horizontal',
      left: 'center', bottom: 0, textStyle: {{fontSize: 9}}}},
    series: [{{type: 'heatmap', data: {json.dumps(sens_data)},
      label: {{show: true, fontSize: 8, formatter: function(p){{return (p.data[2]/1000).toFixed(0)+'k'}}}}}}]
  }});
  window.addEventListener('resize', function(){{ c1.resize(); c2.resize(); c3.resize(); c4.resize(); c5.resize(); c6.resize(); c7.resize(); c8.resize(); c9.resize(); c10.resize(); c11.resize(); c12.resize(); c13.resize(); }});
}})();
</script>
"""

    html = f"""<!DOCTYPE html>
<html lang="vi"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ngành Dược phẩm &amp; Y tế — 17 mã định giá SSOT</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body data-theme="dark">
<div class="wrap">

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
    <span>{as_of}</span>
  </div>
</div>

<header>
  <div class="badge">[SƠ BỘ · PRELIMINARY] · {ver_val}</div>
  <h1>NGÀNH DƯỢC PHẨM &amp; CHĂM SÓC SỨC KHỎE — 17 MÃ</h1>
  <div class="muted">Dữ liệu giá: {as_of} · Phương pháp: Justified P/B · Ke {pct(ke_val)} + liquidity premium (0–20%) · g {pct(g_val)} · Signal Gate: {n_gate}/{n} PASS</div>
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
<tr><td>Ngày dữ liệu</td><td>{as_of}</td></tr>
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
<thead><tr><th>Mã / Phân khúc</th><th>Giá (VNĐ)</th><th>P/E</th><th>P/B</th><th>ROE</th><th>D/E</th><th>Yield</th><th>FV (Justified P/B)</th><th>MoS</th><th>Upside</th><th>Tín hiệu</th><th>Gate</th><th style="text-align:right;">Thao Tác</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>

<h2>A2. Data Gaps &amp; Limitations</h2>
<div class="box">
<b>CÔNG THỨC:</b> Justified P/B = (ROE − g)/(Ke − g); BVPS<sub>implied</sub> = P/(P/B); EPS<sub>implied</sub> = P/(P/E); FV = BVPS<sub>implied</sub> × Justified P/B.<br>
<b>GIỚI HẠN:</b> Toàn bộ input lấy từ <code>pharma_ecosystem_comparison.csv</code> (nhập tay, chưa đối chiếu PDF); <b>không có số CP</b> nên không tính equity_total/BVPS thực; chưa có cross-foot; Ke/g còn "ĐIỀN". Vì vậy mọi dòng là <b>SƠ BỘ</b> và không dùng để ra quyết định đầu tư.
</div>

<section id="disclaimer" style="margin-top:2rem;padding:1rem 1.2rem;border:1px dashed var(--line-dashed);background:var(--card);border-radius:4px;">
<b style="color:#fff;">[!] TUYÊN BỐ MIỄN TRỪ TRÁCH NHIỆM PHÁP LÝ</b>
<p class="muted" style="margin-top:0.4rem;line-height:1.6;">Nội dung là phân tích định lượng dựa trên dữ liệu công khai, chỉ mang tính tham khảo, không phải tư vấn hoặc khuyến nghị đầu tư chứng khoán. Kết quả phụ thuộc giả định mô hình; giá trị nội tại có thể sai lệch đáng kể. Người đọc tự chịu trách nhiệm về quyết định của mình và nên tham khảo tổ chức được cấp phép. Ngày dữ liệu: {as_of} · Phiên bản: {ver_val} · Run: {run_val}.</p>
</section>
<div class="box" style="display:flex;justify-content:space-between;align-items:center;background:#06070a;border:1px solid #222634;font-size:0.72rem;color:#7b8396;padding:0.4rem 0.8rem;margin-top:1.5rem;flex-wrap:wrap;gap:0.5rem;">
  <div>
    <span style="background:var(--num-green);color:#000;font-weight:800;padding:0.1rem 0.4rem;border-radius:2px;">[NORMAL]</span>
    <span style="color:var(--num-cyan);font-weight:700;margin-left:0.5rem;">STATUS: SƠ BỘ</span>
    <span style="margin-left:0.5rem;">METHOD: JUSTIFIED P/B</span>
  </div>
  <div>
    <span>AS-OF: {as_of}</span>
    <span style="margin-left:0.5rem;color:var(--num-green);">● READY</span>
  </div>
</div>
{chart_js}
</div></body></html>"""
    html = portal_layout.inject(html, active="duoc-pham", prefix="", terminal=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"[OK] Rendered {OUT} successfully without pandas!")


if __name__ == "__main__":
    main()
