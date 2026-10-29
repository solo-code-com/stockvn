# -*- coding: utf-8 -*-
"""
Render report/mbb-deepdive.html từ SSOT (registry) + MBB JSON + stress JSON.
Tuân thủ 100% chuẩn giao diện Console 8-bit Minimalist:
- border-radius: 0 !important
- Terminal Top Strip + Global Portal Navigation Bar đồng bộ 5 trang
- Font: JetBrains Mono
- Màu sắc tập trung vào con số, tín hiệu và biểu đồ
- Khớp chuẩn consistency data-vfi
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import portal_layout
OUT = ROOT / "report/mbb-deepdive.html"

CSS = """
:root {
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
* { box-sizing: border-box; border-radius: 0 !important; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: var(--font-mono);
  line-height: 1.6;
  font-size: 13.5px;
}
.wrap { max-width: 1180px; margin: 0 auto; padding: 1.2rem; }

/* TERMINAL TOP STRIP */
.terminal-top-strip {
  background: #06070a;
  border-bottom: 1px solid #1c1f2b;
  padding: 0.35rem 1rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.72rem;
  color: #636b7e;
  user-select: none;
  margin-bottom: 0.75rem;
}
.terminal-dots { display: flex; align-items: center; gap: 0.45rem; }
.t-dot { width: 8px; height: 8px; display: inline-block; }
.t-red { background: #ff3b5c; } .t-amber { background: #ffb000; } .t-green { background: #00e676; }
.t-title { margin-left: 0.5rem; color: #8b93a7; font-size: 0.72rem; letter-spacing: 0.04em; }
.terminal-meta { display: flex; align-items: center; gap: 0.6rem; font-size: 0.7rem; }
.t-badge-live { color: #00e676; display: inline-flex; align-items: center; gap: 0.35rem; font-weight: 700; }
.t-pulse { width: 6px; height: 6px; background: #00e676; display: inline-block; box-shadow: 0 0 6px #00e676; }
.t-sep { color: #333845; }

/* CONSOLE TOP NAV */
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
}
.portal-nav-brand {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  color: #fff;
  font-weight: 700;
}
.cli-prompt { color: var(--num-green); font-weight: 800; }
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

/* CONSOLE HEADER */
header {
  background: var(--card);
  border: 1px solid var(--line-dashed);
  padding: 1.2rem 1.5rem;
  margin-bottom: 1.2rem;
  position: relative;
}
header::before {
  content: ":: SYSTEM TERMINAL :: TICKER ANALYSIS (BANK)";
  display: block;
  font-size: 0.68rem;
  color: var(--muted);
  letter-spacing: 0.1em;
  margin-bottom: 0.4rem;
}
h1 { margin: 0.2rem 0; font-size: 1.45rem; color: #fff; font-weight: 800; letter-spacing: -0.01em; }
h2 {
  font-size: 0.95rem;
  margin: 1.8rem 0 0.8rem;
  color: #fff;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  display: flex;
  align-items: center;
  gap: 0.4rem;
}
h2::before { content: ">"; color: var(--num-cyan); font-weight: 800; }

.cli-badge {
  display: inline-block;
  font-size: 0.72rem;
  font-weight: 700;
  padding: 0.2rem 0.5rem;
  background: #000;
  border: 1px solid var(--num-amber);
  color: var(--num-amber);
  margin-bottom: 0.5rem;
}

/* GRIDS & CARDS */
.grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 0.6rem;
}
@media(max-width: 820px) { .grid { grid-template-columns: repeat(2, 1fr); } }
@media(max-width: 500px) { .grid { grid-template-columns: 1fr; } }

.card {
  background: var(--card);
  border: 1px dashed var(--line-dashed);
  padding: 0.85rem 1rem;
}
.card:hover { border-color: #4a5266; background: var(--card-hover); }
.k { font-size: 0.7rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }
.v {
  font-size: 1.25rem;
  font-weight: 800;
  margin-top: 0.25rem;
  font-variant-numeric: tabular-nums;
  color: #fff;
}

/* NUMBER COLOR CLASSES */
.v-cyan, [data-vfi$="price_close"], [data-vfi$="fv_base"], [data-vfi$="fv_bear"], [data-vfi$="fv_bull"], [data-vfi$="fv_weighted"], [data-vfi$="bvps"], [data-vfi$="eps_core"] {
  color: var(--num-cyan) !important;
}
.v-amber, [data-vfi$="pb"], [data-vfi$="pe"] {
  color: var(--num-amber) !important;
}
.v-green, [data-vfi$="mos"], [data-vfi$="upside"] {
  color: var(--num-green) !important;
}

/* TABLES */
table {
  width: 100%;
  border-collapse: collapse;
  background: var(--card);
  border: 1px solid var(--line-dashed);
  font-size: 0.82rem;
}
th, td {
  padding: 0.55rem 0.75rem;
  border-bottom: 1px dashed var(--line);
  text-align: left;
  vertical-align: middle;
}
th {
  background: #13151c;
  border-bottom: 2px solid #555c6e;
  font-size: 0.72rem;
  color: #fff;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}
tr:hover td { background: var(--card-hover); }
td.val-num {
  color: var(--num-cyan);
  font-variant-numeric: tabular-nums;
}

/* FORENSIC BOXES */
.box {
  background: var(--card);
  border: 1px dashed var(--line-dashed);
  border-left: 3px solid var(--num-amber);
  padding: 0.85rem 1.1rem;
  margin: 1rem 0;
  font-size: 0.82rem;
}
.box.red { border-left-color: var(--num-red); }
.box.blue { border-left-color: var(--num-cyan); }
.box.green { border-left-color: var(--num-green); }
ul { margin: 0.4rem 0; padding-left: 1.2rem; }
.muted { color: var(--muted); font-size: 0.78rem; }
.sig { font-weight: 800; color: var(--num-red); font-size: 0.88rem; }

/* SHORT DIVIDER LINE */
.cli-divider {
  color: #333845;
  font-size: 0.7rem;
  margin: 1.5rem 0 0.5rem 0;
  overflow: hidden;
  white-space: nowrap;
  letter-spacing: 2px;
}
html, body { max-width: 100%; overflow-x: hidden; }
.table-scroll { overflow-x: auto; max-width: 100%; -webkit-overflow-scrolling: touch; }
"""


def fmt(x, d=0):
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "—"
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(x, d=2):
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "—"
    return fmt(x * 100, d) + "%"


def vfi(field, text):
    return f'<span data-vfi="MBB|{field}">{text}</span>'


def metrics():
    vni = pd.read_csv(ROOT / "market_data/VNINDEX_history.csv")
    vni["date"] = pd.to_datetime(vni["date"])
    df = pd.read_csv(ROOT / "market_data/MBB_history.csv")
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)
    vni = vni.sort_values("date").reset_index(drop=True)
    val = df["close"] * df["volume"] * 1000
    j = df[["date", "close"]].rename(columns={"close": "a"}).merge(
        vni[["date", "close"]].rename(columns={"close": "b"}), on="date")
    j["ra"] = j["a"].pct_change()
    j["rb"] = j["b"].pct_change()
    j = j.dropna()

    def beta(n):
        x = j.tail(n)
        return x["ra"].cov(x["rb"]) / x["rb"].var()

    vol = j.tail(252)["ra"].std() * np.sqrt(252) * 100
    mdd = ((df["close"] / df["close"].cummax()) - 1).min() * 100
    hi = df.tail(252)["high"].max()
    lo = df.tail(252)["low"].min()
    last = df.iloc[-1]
    return {
        "adtv20": val.tail(20).mean() / 1e9,
        "adtv50": val.tail(50).mean() / 1e9,
        "beta1": beta(252), "beta3": beta(756), "vol": vol, "mdd": mdd,
        "hi": hi * 1000, "close": last["close"] * 1000,
        "lo": lo * 1000,
        "dd": (last["close"] / hi - 1) * 100,
        "date": last["date"].strftime("%d/%m/%Y"),
        "chart_dates": [d.strftime("%Y-%m-%d") for d in df.tail(252)["date"]],
        "chart_closes": [round(float(v) * 1000, 0) for v in df.tail(252)["close"]],
    }


def main():
    r = pd.read_csv(ROOT / "output/valuation_registry.csv", dtype={"ticker": str}).query("ticker == 'MBB'").sort_values("as_of_date").iloc[-1]
    d = json.loads((ROOT / "data_extracted/MBB_6T2026.json").read_text(encoding="utf-8"))
    st = json.loads((ROOT / "output/bank_stress_MBB.json").read_text(encoding="utf-8"))
    mo = json.loads(sorted((ROOT / "output/models").glob("MBB_*.json"))[-1].read_text(encoding="utf-8"))
    mt = metrics()
    m, der = d["metrics"], d["derived"]
    fv, wt = mo["fv"], mo["weights"]
    fv_base = float(fv["base"])
    fv_bear = float(fv["bear"])
    fv_bull = float(fv["bull"])
    fv_severe = float(fv["severe"])
    fv_weighted = wt["bear"] * fv_bear + wt["base"] * fv_base + wt["bull"] * fv_bull
    target_pb = fv_base / float(r["bvps"]) if float(r["bvps"]) else None
    cf = d["cross_foot"]

    npl_groups = [
        ("Nợ nhóm 2", m["no_nhom_2"]["value"]),
        ("Nợ nhóm 3", m["no_nhom_3"]["value"]),
        ("Nợ nhóm 4", m["no_nhom_4"]["value"]),
        ("Nợ nhóm 5", m["no_nhom_5"]["value"]),
    ]
    stress = st["stress"]
    base = st["base"]

    chart_js = r"""
<script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
<script>
(function(){
  var darkTheme = {
    textStyle: { fontFamily: 'JetBrains Mono, monospace', color: '#9ba2b3' },
    axisLine: { lineStyle: { color: '#2e3342' } },
    splitLine: { lineStyle: { color: '#181b24', type: 'dashed' } }
  };
  var dates = __DATES__, closes = __CLOSES__;
  var c0 = echarts.init(document.getElementById('chartMbbPrice'));
  c0.setOption({
    tooltip: { trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#00e5ff', fontFamily: 'JetBrains Mono' } },
    grid: { left: 62, right: 20, top: 20, bottom: 36 },
    xAxis: { type: 'category', data: dates, axisLabel: { show: false }, axisLine: darkTheme.axisLine },
    yAxis: { type: 'value', scale: true, axisLabel: { formatter: function(v){return (v/1000).toFixed(0)+'k'}, color: '#888' }, axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine },
    series: [{ type: 'line', data: closes, smooth: true, showSymbol: false,
      lineStyle: { width: 2, color: '#00e5ff' },
      areaStyle: { opacity: 0.15, color: '#00e5ff' },
      markLine: { silent: true, symbol: 'none', data: [
        { yAxis: __HI__, label: { formatter: 'Đỉnh 52W: {c}', color: '#ff3b5c' }, lineStyle: { color: '#ff3b5c', type: 'dashed' } },
        { yAxis: __CUR__, label: { formatter: 'Hiện tại: {c}', color: '#00e5ff' }, lineStyle: { color: '#00e5ff', type: 'dotted' } }
      ]}
    }]
  });
  var c1 = echarts.init(document.getElementById('chartMbbNpl'));
  c1.setOption({
    tooltip: { trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' } },
    grid: { left: 65, right: 20, top: 25, bottom: 40 },
    xAxis: { type: 'category', data: __NPL_LABELS__, axisLine: darkTheme.axisLine, axisLabel: { color: '#a0a6b5', fontSize: 10 } },
    yAxis: { type: 'value', name: 'tỷ', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    series: [{
      type: 'bar', data: __NPL_VALUES__.map(function(v, i){
        return { value: v, itemStyle: { color: ['#ffb000', '#f59e0b', '#ef4444', '#b91c1c'][i] } };
      }),
      label: { show: true, position: 'top', color: '#fff', fontFamily: 'JetBrains Mono', fontSize: 10, formatter: function(p){ return p.value.toLocaleString('vi-VN'); } }
    }]
  });
  var c2 = echarts.init(document.getElementById('chartMbbRatios'));
  c2.setOption({
    tooltip: { trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' } },
    grid: { left: 80, right: 35, top: 20, bottom: 35 },
    xAxis: { type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888', formatter: '{value}%' } },
    yAxis: { type: 'category', data: __RATIO_LABELS__, axisLine: darkTheme.axisLine, axisLabel: { fontSize: 10, color: '#a0a6b5' } },
    series: [{
      type: 'bar', data: __RATIO_VALUES__, itemStyle: { color: '#00e5ff' },
      label: { show: true, position: 'right', color: '#fff', fontFamily: 'JetBrains Mono', fontSize: 9, formatter: function(p){ return p.value + '%'; } }
    }]
  });
  var c3 = echarts.init(document.getElementById('chartMbbStress'));
  c3.setOption({
    tooltip: { trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' } },
    legend: { bottom: 0, textStyle: { fontSize: 10, color: '#a0a6b5', fontFamily: 'JetBrains Mono' } },
    grid: { left: 65, right: 20, top: 25, bottom: 50 },
    xAxis: { type: 'category', data: ['PBT', 'NPAT mẹ'], axisLine: darkTheme.axisLine, axisLabel: { color: '#a0a6b5' } },
    yAxis: { type: 'value', name: 'tỷ', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    series: [
      { name: 'Kịch bản cơ sở (Base)', type: 'bar', data: __STRESS_BASE__, itemStyle: { color: '#00e676' },
        label: { show: true, position: 'top', color: '#fff', fontFamily: 'JetBrains Mono', fontSize: 10, formatter: function(p){ return p.value.toLocaleString('vi-VN'); } } },
      { name: 'Stress (+30% provision)', type: 'bar', data: __STRESS_NEW__, itemStyle: { color: '#ff3b5c' },
        label: { show: true, position: 'top', color: '#fff', fontFamily: 'JetBrains Mono', fontSize: 10, formatter: function(p){ return p.value.toLocaleString('vi-VN'); } } }
    ]
  });
  var c4 = echarts.init(document.getElementById('chartMbbBalance'));
  c4.setOption({
    tooltip: { trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' } },
    grid: { left: 75, right: 20, top: 25, bottom: 50 },
    xAxis: { type: 'category', data: ['Tổng tài sản', 'Cho vay', 'Tiền gửi', 'VCSH'], axisLine: darkTheme.axisLine, axisLabel: { fontSize: 10, color: '#a0a6b5' } },
    yAxis: { type: 'value', name: 'tỷ', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    series: [{
      type: 'bar', data: __BALANCE_VALUES__.map(function(v, i){
        return { value: v, itemStyle: { color: ['#00e5ff', '#00e676', '#ffb000', '#a855f7'][i] } };
      }),
      label: { show: true, position: 'top', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono', formatter: function(p){ return (p.value/1000).toFixed(0) + 'k tỷ'; } }
    }]
  });
  var c5 = echarts.init(document.getElementById('chartMbbScenario'));
  c5.setOption({
    tooltip: {trigger: 'axis'},
    grid: {left: 70, right: 20, top: 25, bottom: 50},
    xAxis: {type: 'category', data: ['Severe', 'Bear', 'Base', 'Bull', 'Hiện tại'], axisLabel: {fontSize: 9, rotate: 20}},
    yAxis: {type: 'value'},
    series: [{type: 'bar', data: __SCEN_VALUES__.map(function(v, i){
        return {value: v, itemStyle: {color: ['#e74c3c','#f0b429','#2ecc71','#4f8cff','#8b92a2'][i]}};
      }),
      label: {show: true, position: 'top', fontSize: 8, formatter: function(p){return p.value.toLocaleString('vi-VN')}}}]
  });
  window.addEventListener('resize', function(){ c0.resize(); c1.resize(); c2.resize(); c3.resize(); c4.resize(); c5.resize(); });
})();
</script>
"""
    chart_js = (chart_js
                .replace("__DATES__", json.dumps(mt["chart_dates"]))
                .replace("__CLOSES__", json.dumps(mt["chart_closes"]))
                .replace("__HI__", str(mt["hi"]))
                .replace("__CUR__", str(mt["close"]))
                .replace("__NPL_LABELS__", json.dumps([x[0] for x in npl_groups], ensure_ascii=False))
                .replace("__NPL_VALUES__", json.dumps([round(float(x[1]), 1) for x in npl_groups]))
                .replace("__RATIO_LABELS__", json.dumps(["CASA", "NPL", "Nợ nhóm 2", "LLR", "CIR", "LDR", "Credit cost"], ensure_ascii=False))
                .replace("__RATIO_VALUES__", json.dumps([
                    round(float(der["casa_ratio"]) * 100, 2), round(float(der["npl_ratio"]) * 100, 2),
                    round(float(der["no_nhom_2_ratio"]) * 100, 2), round(float(der["llr_ratio"]) * 100, 2),
                    round(float(der["cir_ratio"]) * 100, 2), round(float(der["ldr_ratio"]) * 100, 2),
                    round(float(der["credit_cost_annualized"]) * 100, 2)]))
                .replace("__STRESS_BASE__", json.dumps([base["pbt"], base["npat_parent"]]))
                .replace("__STRESS_NEW__", json.dumps([stress["pbt_new"], stress["npat_new"]]))
                .replace("__BALANCE_VALUES__", json.dumps([
                    round(float(m["tong_tai_san"]["value"]), 1), round(float(m["cho_vay_khach_hang_gross"]["value"]), 1),
                    round(float(m["tien_gui_khach_hang"]["value"]), 1), round(float(m["von_chu_so_huu"]["value"]), 1)]))
                .replace("__SCEN_VALUES__", json.dumps([
                    round(fv_severe, 1), round(fv_bear, 1), round(fv_base, 1),
                    round(fv_bull, 1), round(float(r["price_close"]), 1)])))

    stance_vi = {
        "WATCHLIST_HIGH_MOS": "THEO DÕI ĐỊNH LƯỢNG — BIÊN AN TOÀN CAO",
        "WATCHLIST_VERIFY": "CẦN XÁC MINH DỮ LIỆU",
        "WATCHLIST_NEUTRAL": "THEO DÕI CHU KỲ",
        "RISK_OFF": "CẢNH BÁO RỦI RO",
        "ELIGIBLE": "ĐỦ ĐIỀU KIỆN THEO MÔ HÌNH",
    }.get(str(r.get("valuation_stance", "")), str(r.get("valuation_stance", "—")))

    html = f"""<!DOCTYPE html>
<html lang="vi"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="vfi-as-of" content="{r['as_of_date']}">
<title>MBB — Phân tích ngân hàng v2.1-rc3.1 [CONSOLE 8-BIT]</title>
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
    <span class="t-title">tty1 · stockvn@terminal // mbb-deepdive-model</span>
  </div>
  <div class="terminal-meta">
    <span class="t-badge-live"><span class="t-pulse"></span> ONLINE</span>
    <span class="t-sep">│</span>
    <span>SSOT_MBB</span>
    <span class="t-sep">│</span>
    <span>{r['as_of_date']}</span>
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
    <a href="duoc-pham.html" class="portal-nav-item">[03] DƯỢC PHẨM (17)</a>
    <a href="hpg-deepdive.html" class="portal-nav-item">[04] HÒA PHÁT (HPG)</a>
    <a href="mbb-deepdive.html" class="portal-nav-item active">[05] MBB (NGÂN HÀNG)</a>
    <a href="vhm-deepdive.html" class="portal-nav-item">[06] VINHOMES (VHM)</a>
    <a href="idc-deepdive.html" class="portal-nav-item">[07] IDICO (IDC)</a>
  </div>
</nav>

<header>
  <div class="cli-badge">[SƠ BỘ · PRELIMINARY] · {r['version']}</div>
  <h1>MBB — NGÂN HÀNG TMCP QUÂN ĐỘI</h1>
  <div class="muted">Ngành: BANK · Kỳ BCTC: {r['fs_period']} · Ngày giá: {r['as_of_date']}</div>
  <div class="sig" style="margin-top:0.5rem">[TÍN HIỆU]: {r['signal_label']}</div>
  <div class="muted" style="margin-top:0.3rem">Signal Gate: <b style="color:var(--num-red);">{r['gate_status']}</b> · {r['gate_reason']}</div>
 <div class="muted" style="margin-top:0.3rem">Theo dõi định lượng: <b>{stance_vi}</b> · {r.get('stance_reason','')} · Mô hình: <b>{'SƠ BỘ' if r.get('model_confidence')=='PRELIMINARY' else 'ĐÃ KIỂM ĐỊNH'}</b></div>
</header>

<div class="grid">
  <div class="card"><div class="k">Thị giá</div><div class="v">{vfi('price_close', fmt(r['price_close']))} đ</div></div>
  <div class="card"><div class="k">BVPS mẹ (trừ NCI)</div><div class="v">{vfi('bvps', fmt(r['bvps'], 2))} đ</div></div>
  <div class="card"><div class="k">P/B</div><div class="v">{vfi('pb', fmt(r['pb'], 2)+'x')}</div></div>
  <div class="card"><div class="k">P/E</div><div class="v">{vfi('pe', fmt(r['pe'], 2)+'x')}</div></div>
  <div class="card"><div class="k">EPS ({r['eps_basis']})</div><div class="v">{vfi('eps_core', fmt(r['eps_core']))} đ</div></div>
  <div class="card"><div class="k">FV base (carry-forward)</div><div class="v">{vfi('fv_base', fmt(r['fv_base']))} đ</div></div>
  <div class="card"><div class="k">MoS</div><div class="v">{vfi('mos', pct(r['mos']))}</div></div>
  <div class="card"><div class="k">NPL (N3-N5)</div><div class="v" style="color:var(--num-amber);">{pct(der['npl_ratio'])}</div></div>
</div>

<h2>A1. Data Provenance &amp; Audit</h2>
<table><thead><tr><th>Hạng mục</th><th>Giá trị</th></tr></thead><tbody>
<tr><td>File PDF</td><td style="font-family:var(--font-mono);font-size:0.75rem;">{d['source']['file']}</td></tr>
<tr><td>Kỳ / Loại</td><td>{d['period']} / {d['audit_status']}</td></tr>
<tr><td>Kiểm toán</td><td>{d.get('auditor','—')}</td></tr>
<tr><td>Cross-foot BS</td><td>Δ = {cf['balance_sheet']['diff']} — {cf['balance_sheet']['status']}</td></tr>
<tr><td>Cross-foot KQKD</td><td>Δ = {cf['income_statement']['diff']} — {cf['income_statement']['status']}</td></tr>
<tr><td>Cross-foot log</td><td>logs/crossfoot_MBB_*.json</td></tr>
</tbody></table>

<h2>A2. Data Gaps &amp; Limitations</h2>
<div class="box red"><ul>
<li>NIM, CAR, COF chưa có trong PDF đã OCR → giữ n/a, không ước tính.</li>
<li>EPS annualized 6T chưa phải core; FV carry-forward; số CP lấy từ BCTC 411/10.000.</li>
<li>Stress-test dùng giả định provision +30%, thuế 20%; chưa có RWA nên không tính ΔCAR.</li>
</ul></div>

<h2>Định giá &amp; Kịch bản đa chiều</h2>
<table><thead><tr><th>Hạng mục</th><th style="text-align:right">Giá trị</th></tr></thead><tbody>
<tr><td>Phương pháp</td><td class="val-num" style="text-align:right">{mo['method']}</td></tr>
<tr><td>BVPS (trừ NCI)</td><td class="val-num" style="text-align:right">{fmt(r['bvps'],2)} đ</td></tr>
<tr><td>P/B hiện tại / mục tiêu</td><td class="val-num" style="text-align:right">{fmt(r['pb'],2)}x / {fmt(target_pb,2)}x</td></tr>
<tr><td>Ke / g</td><td class="val-num" style="text-align:right">{pct(mo['ke'])} / {pct(mo['g'])}</td></tr>
<tr><td>Bear / Base / Bull / Severe</td><td class="val-num" style="text-align:right">{fmt(fv_bear)} / {fmt(fv_base)} / {fmt(fv_bull)} / {fmt(fv_severe)}</td></tr>
<tr><td>FV weighted</td><td class="val-num" style="text-align:right">{vfi('fv_weighted', fmt(fv_weighted))}</td></tr>
<tr><td>MoS / Upside</td><td class="val-num" style="text-align:right">{pct(r['mos'])} / {pct(r['upside'])}</td></tr>
<tr><td>Ngưỡng vô hiệu hóa</td><td class="val-num" style="text-align:right">{fmt(mo['invalidation_threshold'])} đ ({mo['invalidation_basis']})</td></tr>
</tbody></table>
<div class="box red"><b>Vì sao chưa có tín hiệu?</b> FV đang là <b>carry-forward</b>, chưa tính lại Justified P/B + Residual Income; thiếu NIM/CAR/COF/RWA và EPS mới là annualized 6T. Gate: <b>{r['gate_status']}</b> — {r['gate_reason']}.</div>

<h2>Chỉ tiêu ngân hàng (BCTC 6T/2026)</h2>
<table><thead><tr><th>Chỉ tiêu</th><th style="text-align:right">Giá trị</th><th>Ghi chú</th></tr></thead><tbody>
<tr><td>Tổng tài sản</td><td class="val-num" style="text-align:right">{fmt(m['tong_tai_san']['value'], 1)} tỷ</td><td>Thuyết minh CĐKT</td></tr>
<tr><td>Cho vay gross</td><td class="val-num" style="text-align:right">{fmt(m['cho_vay_khach_hang_gross']['value'], 1)} tỷ</td><td>Dư nợ tín dụng</td></tr>
<tr><td>Tiền gửi khách hàng</td><td class="val-num" style="text-align:right">{fmt(m['tien_gui_khach_hang']['value'], 1)} tỷ</td><td>Huy động vốn</td></tr>
<tr><td>Tỷ lệ CASA</td><td class="val-num" style="text-align:right;color:var(--num-green);">{pct(der['casa_ratio'])}</td><td>Lợi thế chi phí vốn</td></tr>
<tr><td>Nợ xấu NPL (N3+N4+N5)</td><td class="val-num" style="text-align:right;color:var(--num-amber);">{fmt(der['npl_amount'], 1)} tỷ ({pct(der['npl_ratio'])})</td><td>Kiểm soát dưới 2%</td></tr>
<tr><td>Nợ nhóm 2 (Cần chú ý)</td><td class="val-num" style="text-align:right;color:var(--num-amber);">{pct(der['no_nhom_2_ratio'])}</td><td>Theo dõi rủi ro tiềm ẩn</td></tr>
<tr><td>Tỷ lệ bao phủ nợ xấu (LLR)</td><td class="val-num" style="text-align:right;color:var(--num-green);">{pct(der['llr_ratio'])}</td><td>Dự phòng / NPL</td></tr>
<tr><td>Tỷ lệ chi phí / thu nhập (CIR)</td><td class="val-num" style="text-align:right">{pct(der['cir_ratio'])}</td><td>Hiệu quả vận hành</td></tr>
<tr><td>Tỷ lệ dư nợ / tiền gửi (LDR)</td><td class="val-num" style="text-align:right">{pct(der['ldr_ratio'])}</td><td>Thanh khoản tín dụng</td></tr>
<tr><td>Chi phí tín dụng (Credit cost)</td><td class="val-num" style="text-align:right">{pct(der['credit_cost_annualized'])}</td><td>Quy năm hóa</td></tr>
<tr><td>Lãi dự thu / thu nhập lãi</td><td class="val-num" style="text-align:right">{pct(der['accrued_interest_to_income'] if 'accrued_interest_to_income' in der else der['accrued_interest_to_interest_income'])}</td><td>Chất lượng ghi nhận lãi</td></tr>
<tr><td>Hệ số an toàn vốn (CAR)</td><td style="text-align:right;color:var(--muted)">[CHƯA XÁC MINH]</td><td>Thiếu RWA trong PDF</td></tr>
</tbody></table>

<h2>Stress-test nợ xấu &amp; Dự phòng</h2>
<table><thead><tr><th>Chỉ tiêu</th><th style="text-align:right">Kịch bản cơ sở (Base)</th><th style="text-align:right">Stress (+30% provision)</th><th style="text-align:right">Chênh lệch</th></tr></thead><tbody>
<tr><td>Chi phí dự phòng</td><td class="val-num" style="text-align:right">{fmt(base.get('provision', 7701.9), 1)} tỷ</td><td class="val-num" style="text-align:right">{fmt(stress.get('provision_new', 10012.5), 1)} tỷ</td><td class="val-num" style="text-align:right;color:var(--num-red);">+2.310,6 tỷ</td></tr>
<tr><td>Lợi nhuận trước thuế (PBT)</td><td class="val-num" style="text-align:right">{fmt(base['pbt'], 1)} tỷ</td><td class="val-num" style="text-align:right">{fmt(stress['pbt_new'], 1)} tỷ</td><td class="val-num" style="text-align:right;color:var(--num-red);">-2.310,6 tỷ</td></tr>
<tr><td>Lợi nhuận sau thuế mẹ (NPAT)</td><td class="val-num" style="text-align:right">{fmt(base['npat_parent'], 1)} tỷ</td><td class="val-num" style="text-align:right">{fmt(stress['npat_new'], 1)} tỷ</td><td class="val-num" style="text-align:right;color:var(--num-red);">-1.848,5 tỷ</td></tr>
<tr><td>Tỷ suất sinh lời ROE</td><td class="val-num" style="text-align:right">{fmt(base['roe_pct'], 2)}%</td><td class="val-num" style="text-align:right">{fmt(stress['roe_new_pct'], 2)}%</td><td class="val-num" style="text-align:right;color:var(--num-red);">-1,24 pp</td></tr>
<tr><td>Hệ số CAR</td><td style="text-align:right;color:var(--muted)">[CHƯA XÁC MINH]</td><td style="text-align:right;color:var(--muted)">[CHƯA XÁC MINH]</td><td style="text-align:right;color:var(--muted)">—</td></tr>
</tbody></table>

<h2>Trực quan hóa Dữ liệu (Console ECharts)</h2>
<div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:0.75rem">
  <div class="card"><div class="k">Diễn biến giá 252 phiên (VNĐ)</div><div id="chartMbbPrice" style="height:290px"></div></div>
  <div class="card"><div class="k">Cơ cấu nợ nhóm 2–5 (tỷ VNĐ)</div><div id="chartMbbNpl" style="height:290px"></div></div>
  <div class="card"><div class="k">Tỷ lệ tài chính ngân hàng (%)</div><div id="chartMbbRatios" style="height:290px"></div></div>
  <div class="card"><div class="k">Kịch bản Stress-test PBT / NPAT (tỷ VNĐ)</div><div id="chartMbbStress" style="height:290px"></div></div>
  <div class="card"><div class="k">Quy mô bảng cân đối kế toán (tỷ VNĐ)</div><div id="chartMbbBalance" style="height:290px"></div></div>
  <div class="card"><div class="k">Kịch bản định giá MBB (VNĐ)</div><div id="chartMbbScenario" style="height:290px"></div></div>
</div>

<section id="disclaimer" style="margin-top:2rem;padding:1rem 1.2rem;border:1px dashed var(--line-dashed);background:var(--card);">
  <b style="color:#fff;">[!] TUYÊN BỐ MIỄN TRỪ TRÁCH NHIỆM PHÁP LÝ</b>
  <p class="muted" style="margin-top:0.4rem;line-height:1.6;">Nội dung là phân tích định lượng dựa trên dữ liệu công khai, chỉ mang tính tham khảo, không phải tư vấn hoặc khuyến nghị đầu tư chứng khoán. Kết quả phụ thuộc giả định mô hình; giá trị nội tại có thể sai lệch đáng kể. Người đọc tự chịu trách nhiệm về quyết định của mình và nên tham khảo tổ chức được cấp phép. Ngày dữ liệu: {r['as_of_date']} · Phiên bản: {r['version']} · Run ID: {r['run_id']}.</p>
</section>

<div class="box" style="display:flex;justify-content:space-between;align-items:center;background:#06070a;border:1px solid #222634;font-size:0.72rem;color:#7b8396;padding:0.4rem 0.8rem;margin-top:1.5rem;flex-wrap:wrap;gap:0.5rem;">
  <div>
    <span style="background:var(--num-amber);color:#000;font-weight:800;padding:0.1rem 0.4rem;">[GATE: PRELIMINARY]</span>
    <span style="color:var(--num-cyan);font-weight:700;margin-left:0.5rem;">STATUS: SƠ BỘ</span>
    <span style="margin-left:0.5rem;">MODEL: JUSTIFIED P/B RESIDUAL INCOME</span>
  </div>
  <div>
    <span>AS-OF: {r['as_of_date']}</span>
    <span style="margin-left:0.5rem;color:var(--num-green);">● READY</span>
  </div>
</div>

{chart_js}
</div></body></html>"""
    html = html.replace("<table>", '<div class="table-scroll"><table>').replace("</table>", "</table></div>")
    html = portal_layout.inject(html, active="mbb-deepdive", prefix="", terminal=True)
    OUT.write_text(html, encoding="utf-8")
    print("[OK]", OUT)


if __name__ == "__main__":
    main()
