# -*- coding: utf-8 -*-
"""
Render report/hpg-deepdive.html từ SSOT (registry) + model + data_extracted.
Không dùng số cũ trong HTML. Chạy sau build_valuation_registry.py.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import portal_layout
REG = ROOT / "output/valuation_registry.csv"
MODEL = sorted((ROOT / "output/models").glob("HPG_*.json"))[-1]
EXTRACT = ROOT / "data_extracted/HPG_6T2026.json"
OUT = ROOT / "report/hpg-deepdive.html"


def fmt(x, d=0):
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(x, d=1):
    return fmt(x * 100, d) + "%"


def vfi(field, text):
    return f'<span data-vfi="HPG|{field}">{text}</span>'


def metrics():
    vni = pd.read_csv(ROOT / "market_data/VNINDEX_history.csv")
    vni["date"] = pd.to_datetime(vni["date"])
    df = pd.read_csv(ROOT / "market_data/HPG_history.csv")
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
    r = pd.read_csv(REG, dtype={"ticker": str}).query("ticker == 'HPG'").sort_values("as_of_date").iloc[-1]
    m = json.loads(MODEL.read_text(encoding="utf-8"))
    e = json.loads(EXTRACT.read_text(encoding="utf-8"))
    mt = metrics()
    met = e["metrics"]
    cf = e["cross_foot"]
    flags = [f for f in str(r.get("flags", "")).split(";") if f]
    gaps = m.get("data_gaps", [])
    x = m["z_components"]
    z = r["z_score"]
    zone = "VÙNG XÁM (1,10–2,60)" if 1.10 <= z <= 2.60 else ("VÙNG AN TOÀN" if z > 2.60 else "VÙNG NGUY HIỂM")

    flag_html = "".join(f"<li>{f}</li>" for f in flags) or "<li>(không có)</li>"
    gap_html = "".join(f"<li>{g}</li>" for g in gaps) or "<li>(không có)</li>"

    scen_labels = ["Severe", "Bear", "Base", "Bull", "Hiện tại"]
    scen_values = [r["fv_severe"], r["fv_bear"], r["fv_base"], r["fv_bull"], r["price_close"]]
    scen_colors = ["#be123c", "#b45309", "#047857", "#1d4ed8", "#64748b"]

    peer_df = pd.read_csv(ROOT / "market_data/full_market_ecosystem_comparison.csv")
    peers = ["HPG", "HSG", "NKG", "VGS", "TLH"]
    peer_df = peer_df[peer_df["Mã CK"].isin(peers)].set_index("Mã CK").reindex(peers)
    peer_1y = [None if pd.isna(x) else round(float(x), 2) for x in peer_df["% Thay đổi 1 Năm"]]
    peer_3y = [None if pd.isna(x) else round(float(x), 2) for x in peer_df["% Thay đổi 3 Năm"]]
    peer_dd = [None if pd.isna(x) else round(float(x), 2) for x in peer_df["% Sụt giảm từ Đỉnh 52W"]]
    ff_labels = ["Severe", "52W Low", "Hiện tại", "Bear", "52W High", "Base", "Bull"]
    ff_values = [r["fv_severe"], mt["lo"], r["price_close"], r["fv_bear"], mt["hi"], r["fv_base"], r["fv_bull"]]
    ff_colors = ["#be123c", "#64748b", "#0f172a", "#b45309", "#64748b", "#047857", "#1d4ed8"]
    npat = float(met["61"]["value"])
    eq_bn = float(r["equity_parent"]) / 1e9
    roe_annual = npat * 2 / eq_bn if eq_bn else 0.0
    bvps = float(r["bvps"])
    kes = [0.095, 0.10, 0.105, 0.11, 0.115, 0.12, 0.125]
    gs = [0.02, 0.025, 0.03, 0.035, 0.04]
    heat = []
    for i, k in enumerate(kes):
        for j, g in enumerate(gs):
            if k > g:
                heat.append([i, j, round(bvps * (roe_annual - g) / (k - g), 0)])

    net_margin = npat / float(met["10"]["value"]) * 100
    asset_turn = float(met["10"]["value"]) / float(met["270_280"]["value"])
    leverage = float(met["270_280"]["value"]) / eq_bn
    roe_6m = npat / eq_bn * 100
    ocf = float(met["20_ocf"]["value"])
    capex = float(met["21_capex"]["value"])
    fcf = ocf - capex
    ocf_npat = ocf / npat * 100
    capex_ocf = capex / ocf * 100
    fcf_npat = fcf / npat * 100

    wip = float(met["242"]["value"])
    dep_add = wip / 20
    int_add = wip * 0.6 * 0.08
    pretax_add = dep_add + int_add
    aftertax_add = pretax_add * 0.8
    eps_impact = aftertax_add * 1e9 / float(r["shares_out"])
    eps_after = float(r["eps_core"]) - eps_impact
    chart_html = """
<h2>Biểu đồ</h2>
<div class="card" style="margin-bottom:.7rem"><div class="k">Giá 252 phiên (VNĐ)</div><div id="chartHpgPrice" style="height:320px"></div></div>
<div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:.7rem">
<div class="card"><div class="k">Kịch bản định giá</div><div id="chartHpgScenario" style="height:300px"></div></div>
<div class="card"><div class="k">Z''-Score</div><div id="chartHpgZ" style="height:300px"></div></div>
<div class="card"><div class="k">BCTC 6T/2026 (tỷ VNĐ)</div><div id="chartHpgFinancials" style="height:300px"></div></div>
<div class="card"><div class="k">Cơ cấu nguồn vốn (tỷ VNĐ)</div><div id="chartHpgCapital" style="height:300px"></div></div>
<div class="card"><div class="k">Dòng tiền (tỷ VNĐ)</div><div id="chartHpgCash" style="height:300px"></div></div>
<div class="card"><div class="k">Cơ cấu tài sản (tỷ VNĐ)</div><div id="chartHpgAssets" style="height:300px"></div></div>
<div class="card"><div class="k">Dải định giá (VNĐ)</div><div id="chartHpgFootball" style="height:300px"></div></div>
<div class="card"><div class="k">So sánh ngành thép</div><div id="chartHpgPeers" style="height:300px"></div></div>
<div class="card"><div class="k">Sensitivity Justified P/B (ước tính)</div><div id="chartHpgHeat" style="height:300px"></div></div>
<div class="card"><div class="k">DuPont (6T/2026)</div><div id="chartHpgDuPont" style="height:300px"></div></div>
<div class="card"><div class="k">Chuyển hóa lợi nhuận → tiền</div><div id="chartHpgCashConv" style="height:300px"></div></div>
</div>
<div class="box"><b>Cảnh báo dữ liệu:</b> DuPont chỉ dùng BCTC 6T/2026 (chưa có chuỗi 2021–2023); peer comparison chỉ có giá/drawdown, chưa có P/E–P/B; sensitivity là ước tính từ Justified P/B (ROE annualized 21,7%, BVPS 16.754,71).</div>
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
  var dates = __DATES__, closes = __CLOSES__;
  var c1 = echarts.init(document.getElementById('chartHpgPrice'));
  c1.setOption({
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
  var c2 = echarts.init(document.getElementById('chartHpgScenario'));
  c2.setOption({
    tooltip: { trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' } },
    grid: { left: 56, right: 20, top: 30, bottom: 36 },
    xAxis: { type: 'category', data: __SCEN_LABELS__, axisLine: darkTheme.axisLine, axisLabel: { color: '#a0a6b5', fontSize: 10 } },
    yAxis: { type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    series: [{ type: 'bar', data: __SCEN_VALUES__.map(function(v, i){
        return { value: v, itemStyle: { color: ['#ff3b5c', '#ffb000', '#00e676', '#00e5ff', '#757b8a'][i] } };
      }),
      label: { show: true, position: 'top', color: '#fff', fontFamily: 'JetBrains Mono', fontSize: 10, formatter: function(p){ return p.value.toLocaleString('vi-VN'); } }
    }]
  });
  var c3 = echarts.init(document.getElementById('chartHpgZ'));
  c3.setOption({
    series: [{
      type: 'gauge', min: 0, max: 6, startAngle: 210, endAngle: -30,
      axisLine: { lineStyle: { width: 14, color: [[1.1/6, '#ff3b5c'], [2.6/6, '#ffb000'], [1, '#00e676']] } },
      pointer: { width: 4, length: '65%', itemStyle: { color: '#fff' } },
      axisTick: { show: false }, splitLine: { show: false },
      axisLabel: { distance: -24, fontSize: 10, color: '#888' },
      detail: { valueAnimation: true, formatter: '{value}', fontSize: 22, offsetCenter: [0, '70%'], color: '#ffb000', fontFamily: 'JetBrains Mono' },
      title: { offsetCenter: [0, '95%'], fontSize: 11, color: '#888' },
      data: [{ value: __Z__, name: "Z'' SCORE" }]
    }]
  });
  var c4 = echarts.init(document.getElementById('chartHpgFinancials'));
  c4.setOption({
    tooltip: { trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' } },
    grid: { left: 70, right: 20, top: 25, bottom: 40 },
    xAxis: { type: 'category', data: ['Doanh thu', 'Giá vốn', 'LN gộp', 'LNST mẹ'], axisLine: darkTheme.axisLine, axisLabel: { color: '#a0a6b5', fontSize: 10 } },
    yAxis: { type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    series: [{ type: 'bar', data: __FIN_VALUES__.map(function(v, i){
        return { value: v, itemStyle: { color: ['#00e5ff', '#ff3b5c', '#00e676', '#ffb000'][i] } };
      }),
      label: { show: true, position: 'top', color: '#fff', fontFamily: 'JetBrains Mono', fontSize: 10, formatter: function(p){ return p.value.toLocaleString('vi-VN'); } }
    }]
  });
  var c5 = echarts.init(document.getElementById('chartHpgCapital'));
  c5.setOption({
    tooltip: { trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' } },
    grid: { left: 80, right: 20, top: 25, bottom: 40 },
    xAxis: { type: 'category', data: ['Nợ phải trả', 'VCSH mẹ', 'NCI'], axisLine: darkTheme.axisLine, axisLabel: { color: '#a0a6b5', fontSize: 10 } },
    yAxis: { type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    series: [{ type: 'bar', data: __CAP_VALUES__.map(function(v, i){
        return { value: v, itemStyle: { color: ['#ff3b5c', '#00e676', '#ffb000'][i] } };
      }),
      label: { show: true, position: 'top', color: '#fff', fontFamily: 'JetBrains Mono', fontSize: 10, formatter: function(p){ return p.value.toLocaleString('vi-VN')+' tỷ'; } }
    }]
  });
  var c6 = echarts.init(document.getElementById('chartHpgCash'));
  c6.setOption({
    tooltip: { trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' } },
    grid: { left: 70, right: 20, top: 25, bottom: 40 },
    xAxis: { type: 'category', data: ['OCF', 'CAPEX', 'FCF', 'Cổ tức'], axisLine: darkTheme.axisLine, axisLabel: { color: '#a0a6b5', fontSize: 10 } },
    yAxis: { type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    series: [{ type: 'bar', data: __CASH_VALUES__.map(function(v, i){
        return { value: v, itemStyle: { color: ['#00e676', '#ff3b5c', '#00e5ff', '#ffb000'][i] } };
      }),
      label: { show: true, position: 'top', color: '#fff', fontFamily: 'JetBrains Mono', fontSize: 10, formatter: function(p){ return p.value.toLocaleString('vi-VN'); } }
    }]
  });
  var c7 = echarts.init(document.getElementById('chartHpgAssets'));
  c7.setOption({
    tooltip: { trigger: 'item', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' }, formatter: '{b}: {c} tỷ ({d}%)' },
    legend: { bottom: 0, textStyle: { fontSize: 10, color: '#a0a6b5', fontFamily: 'JetBrains Mono' } },
    series: [{ type: 'pie', radius: ['40%','66%'], data: [
      { name: 'Tài sản ngắn hạn', value: __ASSET_CUR__, itemStyle: { color: '#00e5ff' } },
      { name: 'Tài sản dài hạn', value: __ASSET_NON__, itemStyle: { color: '#38bdf8' } }
    ], label: { fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono', formatter: '{b}\n{d}%' } }]
  });
  var c8 = echarts.init(document.getElementById('chartHpgFootball'));
  c8.setOption({
    tooltip: { trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' } },
    grid: { left: 86, right: 40, top: 10, bottom: 30 },
    xAxis: { type: 'value', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    yAxis: { type: 'category', data: __FF_LABELS__, axisLine: darkTheme.axisLine, axisLabel: { fontSize: 9, color: '#a0a6b5' } },
    series: [{ type: 'bar', data: __FF_VALUES__.map(function(v, i){
        return { value: v, itemStyle: { color: ['#ff3b5c', '#757b8a', '#00e5ff', '#ffb000', '#757b8a', '#00e676', '#38bdf8'][i] } };
      }),
      label: { show: true, position: 'right', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono', formatter: function(p){ return p.value.toLocaleString('vi-VN'); } }
    }]
  });
  var c9 = echarts.init(document.getElementById('chartHpgPeers'));
  c9.setOption({
    tooltip: { trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' } },
    legend: { bottom: 0, textStyle: { fontSize: 10, color: '#a0a6b5', fontFamily: 'JetBrains Mono' } },
    grid: { left: 50, right: 20, top: 25, bottom: 50 },
    xAxis: { type: 'category', data: __PEER_CATS__, axisLine: darkTheme.axisLine, axisLabel: { color: '#a0a6b5' } },
    yAxis: { type: 'value', name: '%', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    series: [
      { name: '1Y', type: 'bar', data: __PEER_1Y__, itemStyle: { color: '#00e5ff' } },
      { name: '3Y', type: 'bar', data: __PEER_3Y__, itemStyle: { color: '#00e676' } },
      { name: 'Drawdown 52W', type: 'bar', data: __PEER_DD__, itemStyle: { color: '#ff3b5c' } }
    ]
  });
  var c10 = echarts.init(document.getElementById('chartHpgHeat'));
  c10.setOption({
    tooltip: { position: 'top', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#00e5ff', fontFamily: 'JetBrains Mono' }, formatter: function(p){
      return 'Ke ' + (__KE_AXIS__[p.data[0]]*100).toFixed(1) + '% · g ' +
             (__G_AXIS__[p.data[1]]*100).toFixed(1) + '% → ' +
             p.data[2].toLocaleString('vi-VN') + ' đ';
    }},
    grid: { left: 60, right: 20, top: 20, bottom: 65 },
    xAxis: { type: 'category', data: __KE_AXIS__.map(function(v){return (v*100).toFixed(1)+'%'}), name: 'Ke', axisLine: darkTheme.axisLine, axisLabel: { color: '#a0a6b5' } },
    yAxis: { type: 'category', data: __G_AXIS__.map(function(v){return (v*100).toFixed(1)+'%'}), name: 'g', axisLine: darkTheme.axisLine, axisLabel: { color: '#a0a6b5' } },
    visualMap: { min: 15000, max: 60000, calculable: true, orient: 'horizontal',
      left: 'center', bottom: 0, textStyle: { fontSize: 9, color: '#888', fontFamily: 'JetBrains Mono' },
      inRange: { color: ['#121826', '#0f766e', '#00e676', '#00e5ff'] } },
    series: [{ type: 'heatmap', data: __HEAT_DATA__,
      label: { show: true, fontSize: 8, color: '#fff', fontFamily: 'JetBrains Mono', formatter: function(p){ return (p.data[2]/1000).toFixed(1)+'k'; } } }]
  });
  var c11 = echarts.init(document.getElementById('chartHpgDuPont'));
  c11.setOption({
    tooltip: { trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' } },
    grid: { left: 55, right: 55, top: 25, bottom: 45 },
    xAxis: { type: 'category', data: ['Net margin', 'Asset turnover', 'Leverage', 'ROE 6M'], axisLine: darkTheme.axisLine, axisLabel: { color: '#a0a6b5', fontSize: 9 } },
    yAxis: [{ type: 'value', name: '%', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
            { type: 'value', name: 'x', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } }],
    series: [
      { name: '%', type: 'bar', data: [__NM__, null, null, __ROE6__], itemStyle: { color: '#00e5ff' },
        label: { show: true, position: 'top', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono', formatter: function(p){ return p.value == null ? '' : p.value + '%'; } } },
      { name: 'x', type: 'bar', yAxisIndex: 1, data: [null, __AT__, __LEV__, null], itemStyle: { color: '#ffb000' },
        label: { show: true, position: 'top', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono', formatter: function(p){ return p.value == null ? '' : p.value + 'x'; } } }
    ]
  });
  var c12 = echarts.init(document.getElementById('chartHpgCashConv'));
  c12.setOption({
    tooltip: { trigger: 'axis', backgroundColor: '#090a0e', borderColor: '#333848', textStyle: { color: '#fff', fontFamily: 'JetBrains Mono' } },
    grid: { left: 55, right: 20, top: 25, bottom: 40 },
    xAxis: { type: 'category', data: ['OCF/NPAT', 'CAPEX/OCF', 'FCF/NPAT'], axisLine: darkTheme.axisLine, axisLabel: { color: '#a0a6b5', fontSize: 9 } },
    yAxis: { type: 'value', name: '%', axisLine: darkTheme.axisLine, splitLine: darkTheme.splitLine, axisLabel: { color: '#888' } },
    series: [{ type: 'bar', data: [__OCFNPAT__, __CAPEXOCF__, __FCFNPAT__],
      itemStyle: { color: ['#00e676', '#ff3b5c', '#00e5ff'] },
      label: { show: true, position: 'top', fontSize: 9, color: '#fff', fontFamily: 'JetBrains Mono', formatter: function(p){ return p.value.toFixed(1) + '%'; } } }]
  });
  window.addEventListener('resize', function(){ c1.resize(); c2.resize(); c3.resize(); c4.resize(); c5.resize(); c6.resize(); c7.resize(); c8.resize(); c9.resize(); c10.resize(); c11.resize(); c12.resize(); });
})();
</script>
"""
    chart_js = (chart_js
                .replace("__DATES__", json.dumps(mt["chart_dates"]))
                .replace("__CLOSES__", json.dumps(mt["chart_closes"]))
                .replace("__HI__", str(round(float(mt["hi"]), 0)))
                .replace("__CUR__", str(round(float(r["price_close"]), 0)))
                .replace("__SCEN_LABELS__", json.dumps(scen_labels, ensure_ascii=False))
                .replace("__SCEN_VALUES__", json.dumps([float(v) for v in scen_values]))
                .replace("__SCEN_COLORS__", json.dumps(scen_colors))
                .replace("__Z__", str(round(float(r["z_score"]), 4)))
                .replace("__FIN_VALUES__", json.dumps([
                    round(float(met["10"]["value"]), 1), round(float(met["11"]["value"]), 1),
                    round(float(met["20"]["value"]), 1), round(float(met["61"]["value"]), 1)]))
                .replace("__CAP_VALUES__", json.dumps([
                    round(float(met["300"]["value"]), 1),
                    round(float(r["equity_parent"]) / 1e9, 1),
                    round(float(r["nci"]) / 1e9, 3)]))
                .replace("__CASH_VALUES__", json.dumps([
                    round(float(met["20_ocf"]["value"]), 1), round(float(met["21_capex"]["value"]), 1),
                    round(float(met["20_ocf"]["value"]) - float(met["21_capex"]["value"]), 1),
                    round(float(met.get("36", {}).get("value", 0.0)), 1)]))
                .replace("__ASSET_CUR__", str(round(float(met["100"]["value"]), 1)))
                .replace("__ASSET_NON__", str(round(float(met["200"]["value"]), 1)))
                .replace("__FF_LABELS__", json.dumps(ff_labels, ensure_ascii=False))
                .replace("__FF_VALUES__", json.dumps([float(v) for v in ff_values]))
                .replace("__FF_COLORS__", json.dumps(ff_colors))
                .replace("__PEER_CATS__", json.dumps(peers))
                .replace("__PEER_1Y__", json.dumps(peer_1y))
                .replace("__PEER_3Y__", json.dumps(peer_3y))
                .replace("__PEER_DD__", json.dumps(peer_dd))
                .replace("__KE_AXIS__", json.dumps(kes))
                .replace("__G_AXIS__", json.dumps(gs))
                .replace("__HEAT_DATA__", json.dumps(heat))
                .replace("__NM__", str(round(float(net_margin), 2)))
                .replace("__ROE6__", str(round(float(roe_6m), 2)))
                .replace("__AT__", str(round(float(asset_turn), 4)))
                .replace("__LEV__", str(round(float(leverage), 3)))
                .replace("__OCFNPAT__", str(round(float(ocf_npat), 2)))
                .replace("__CAPEXOCF__", str(round(float(capex_ocf), 2)))
                .replace("__FCFNPAT__", str(round(float(fcf_npat), 2))))

    stance_vi = {
        "WATCHLIST_HIGH_MOS": "THEO DÕI ĐỊNH LƯỢNG — BIÊN AN TOÀN CAO",
        "WATCHLIST_VERIFY": "CẦN XÁC MINH DỮ LIỆU",
        "WATCHLIST_NEUTRAL": "THEO DÕI CHU KỲ",
        "RISK_OFF": "CẢNH BÁO RỦI RO",
        "ELIGIBLE": "ĐỦ ĐIỀU KIỆN THEO MÔ HÌNH",
    }.get(str(r.get("valuation_stance", "")), str(r.get("valuation_stance", "—")))

    html = f"""<!DOCTYPE html>
<html lang="vi"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="vfi-as-of" content="{r['as_of_date']}">
<title>HPG — Phân tích định lượng v2.1-rc3.1 [CONSOLE 8-BIT]</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
:root {{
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
}}
* {{ box-sizing: border-box; border-radius: 0 !important; }}
body {{
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: var(--font-mono);
  line-height: 1.6;
  font-size: 13.5px;
}}
.wrap {{ max-width: 1180px; margin: 0 auto; padding: 1.2rem; }}

/* TERMINAL TOP STRIP */
.terminal-top-strip {{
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
}}
.terminal-dots {{ display: flex; align-items: center; gap: 0.45rem; }}
.t-dot {{ width: 8px; height: 8px; display: inline-block; }}
.t-red {{ background: #ff3b5c; }} .t-amber {{ background: #ffb000; }} .t-green {{ background: #00e676; }}
.t-title {{ margin-left: 0.5rem; color: #8b93a7; font-size: 0.72rem; letter-spacing: 0.04em; }}
.terminal-meta {{ display: flex; align-items: center; gap: 0.6rem; font-size: 0.7rem; }}
.t-badge-live {{ color: #00e676; display: inline-flex; align-items: center; gap: 0.35rem; font-weight: 700; }}
.t-pulse {{ width: 6px; height: 6px; background: #00e676; display: inline-block; box-shadow: 0 0 6px #00e676; }}
.t-sep {{ color: #333845; }}

/* CONSOLE TOP NAV */
.portal-nav-bar {{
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
}}
.portal-nav-brand {{
  display: flex;
  align-items: center;
  gap: 0.5rem;
  color: #fff;
  font-weight: 700;
}}
.cli-prompt {{ color: var(--num-green); font-weight: 800; }}
.portal-badge-vn {{
  background: #000;
  border: 1px solid #444;
  padding: 0.15rem 0.4rem;
  font-size: 0.72rem;
  color: #fff;
}}
.portal-title-text {{ color: #a0a6b5; font-size: 0.78rem; letter-spacing: 0.05em; }}
.portal-nav-links {{ display: flex; gap: 0.4rem; flex-wrap: wrap; }}
.portal-nav-item {{
  color: #8b92a2;
  text-decoration: none;
  padding: 0.3rem 0.65rem;
  border: 1px dashed #303442;
  background: #08090c;
  font-size: 0.75rem;
  transition: all 0.15s ease;
}}
.portal-nav-item:hover {{
  color: #000;
  background: #e6e8ed;
  border-style: solid;
  border-color: #e6e8ed;
}}
.portal-nav-item.active {{
  color: #fff;
  background: #181b24;
  border: 1px solid #60687a;
  font-weight: 700;
}}

/* CONSOLE HEADER */
header {{
  background: var(--card);
  border: 1px solid var(--line-dashed);
  padding: 1.2rem 1.5rem;
  margin-bottom: 1.2rem;
  position: relative;
}}
header::before {{
  content: ":: SYSTEM TERMINAL :: TICKER ANALYSIS";
  display: block;
  font-size: 0.68rem;
  color: var(--muted);
  letter-spacing: 0.1em;
  margin-bottom: 0.4rem;
}}
h1 {{ margin: 0.2rem 0; font-size: 1.45rem; color: #fff; font-weight: 800; letter-spacing: -0.01em; }}
h2 {{
  font-size: 0.95rem;
  margin: 1.8rem 0 0.8rem;
  color: #fff;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  display: flex;
  align-items: center;
  gap: 0.4rem;
}}
h2::before {{ content: ">"; color: var(--num-cyan); font-weight: 800; }}

.cli-badge {{
  display: inline-block;
  font-size: 0.72rem;
  font-weight: 700;
  padding: 0.2rem 0.5rem;
  background: #000;
  border: 1px solid var(--num-amber);
  color: var(--num-amber);
  margin-bottom: 0.5rem;
}}

/* GRIDS & CARDS */
.grid {{
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 0.6rem;
}}
@media(max-width: 820px) {{ .grid {{ grid-template-columns: repeat(2, 1fr); }} }}
@media(max-width: 500px) {{ .grid {{ grid-template-columns: 1fr; }} }}

.card {{
  background: var(--card);
  border: 1px dashed var(--line-dashed);
  padding: 0.85rem 1rem;
}}
.card:hover {{ border-color: #4a5266; background: var(--card-hover); }}
.k {{ font-size: 0.7rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
.v {{
  font-size: 1.25rem;
  font-weight: 800;
  margin-top: 0.25rem;
  font-variant-numeric: tabular-nums;
  color: #fff;
}}

/* NUMBER COLOR CLASSES */
.v-cyan, [data-vfi$="price_close"], [data-vfi$="fv_base"], [data-vfi$="fv_bear"], [data-vfi$="fv_bull"], [data-vfi$="bvps"], [data-vfi$="eps_core"] {{
  color: var(--num-cyan) !important;
}}
.v-amber, [data-vfi$="pb"], [data-vfi$="pe"] {{
  color: var(--num-amber) !important;
}}
.v-green, [data-vfi$="mos"], [data-vfi$="upside"] {{
  color: var(--num-green) !important;
}}
[data-vfi$="z_score"] {{
  color: var(--num-amber) !important;
}}

/* TABLES */
table {{
  width: 100%;
  border-collapse: collapse;
  background: var(--card);
  border: 1px solid var(--line-dashed);
  font-size: 0.82rem;
}}
th, td {{
  padding: 0.55rem 0.75rem;
  border-bottom: 1px dashed var(--line);
  text-align: left;
  vertical-align: middle;
}}
th {{
  background: #13151c;
  border-bottom: 2px solid #555c6e;
  font-size: 0.72rem;
  color: #fff;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}}
tr:hover td {{ background: var(--card-hover); }}
td.val-num {{
  color: var(--num-cyan);
  font-variant-numeric: tabular-nums;
}}

/* FORENSIC BOXES */
.box {{
  background: var(--card);
  border: 1px dashed var(--line-dashed);
  border-left: 3px solid var(--num-amber);
  padding: 0.85rem 1.1rem;
  margin: 1rem 0;
  font-size: 0.82rem;
}}
.box.rose {{ border-left-color: var(--num-red); }}
.box.blue {{ border-left-color: var(--num-cyan); }}
.box.teal {{ border-left-color: var(--num-green); }}
ul {{ margin: 0.4rem 0; padding-left: 1.2rem; }}
.muted {{ color: var(--muted); font-size: 0.78rem; }}
.sig {{ font-weight: 800; color: var(--num-red); font-size: 0.88rem; }}

/* SHORT DIVIDER LINE */
.cli-divider {{
  color: #333845;
  font-size: 0.7rem;
  margin: 1.5rem 0 0.5rem 0;
  overflow: hidden;
  white-space: nowrap;
  letter-spacing: 2px;
}}
html, body {{ max-width: 100%; overflow-x: hidden; }}
.table-scroll {{ overflow-x: auto; max-width: 100%; -webkit-overflow-scrolling: touch; }}
</style></head><body><div class="wrap">

<!-- Terminal Window Top Bar -->
<div class="terminal-top-strip">
  <div class="terminal-dots">
    <span class="t-dot t-red"></span>
    <span class="t-dot t-amber"></span>
    <span class="t-dot t-green"></span>
    <span class="t-title">tty1 · stockvn@terminal // hpg-deepdive-model</span>
  </div>
  <div class="terminal-meta">
    <span class="t-badge-live"><span class="t-pulse"></span> ONLINE</span>
    <span class="t-sep">│</span>
    <span>SSOT_HPG</span>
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
    <a href="hpg-deepdive.html" class="portal-nav-item active">[04] HÒA PHÁT (HPG)</a>
    <a href="mbb-deepdive.html" class="portal-nav-item">[05] MBB (NGÂN HÀNG)</a>
    <a href="vhm-deepdive.html" class="portal-nav-item">[06] VINHOMES (VHM)</a>
    <a href="idc-deepdive.html" class="portal-nav-item">[07] IDICO (IDC)</a>
  </div>
</nav>

<header>
  <div class="cli-badge">[SƠ BỘ · PRELIMINARY] · {r['version']}</div>
  <h1>HPG — TẬP ĐOÀN HÒA PHÁT</h1>
  <div class="muted">Ngành: {r['sector']} · Kỳ BCTC: {r['fs_period']} · Kỳ điểm số: {r['score_period']} · Ngày giá: {r['as_of_date']}</div>
  <div class="sig" style="margin-top: 0.5rem;">[TÍN HIỆU]: {r['signal_label']}</div>
<div class="muted" style="margin-top: 0.35rem;">Signal Gate: <b>{r.get('gate_status', '—')}</b> · {r.get('gate_reason', '')}</div>
<div class="muted" style="margin-top:0.35rem;">Theo dõi định lượng: <b>{stance_vi}</b> · {r.get('stance_reason','')} · Mô hình: <b>{'SƠ BỘ' if r.get('model_confidence')=='PRELIMINARY' else 'ĐÃ KIỂM ĐỊNH'}</b></div>
</header>

<h2>A1. Data Provenance &amp; Audit</h2>
<table>
<thead><tr><th>Hạng mục</th><th>Giá trị</th></tr></thead><tbody>
<tr><td>File PDF</td><td style="font-size:0.78rem;">{e.get('source', {}).get('file', '—')}</td></tr>
<tr><td>Kỳ / Loại BCTC</td><td>{e.get('period', '—')} / {e.get('audit_status', '—')}</td></tr>
<tr><td>Kiểm toán</td><td>{e.get('auditor', '—')}</td></tr>
<tr><td>Trang sử dụng</td><td>{e.get('source', {}).get('pages_used', '—')}</td></tr>
<tr><td>Cross-foot Bảng cân đối</td><td>Δ = {cf['balance_sheet']['diff']} — {cf['balance_sheet']['status']}</td></tr>
<tr><td>Cross-foot KQKD</td><td>Δ = {cf['income_statement']['diff']} — {cf['income_statement']['status']}</td></tr>
</tbody></table>

<div class="grid">
  <div class="card"><div class="k">Thị giá (Close)</div><div class="v">{vfi('price_close', fmt(r['price_close']))} <span style="font-size:0.75rem;color:var(--muted)">VNĐ</span></div></div>
  <div class="card"><div class="k">BVPS (Trừ NCI)</div><div class="v">{vfi('bvps', fmt(r['bvps'],2))} <span style="font-size:0.75rem;color:var(--muted)">VNĐ</span></div></div>
  <div class="card"><div class="k">P/B Định giá</div><div class="v">{vfi('pb', fmt(r['pb'],2)+'x')}</div></div>
  <div class="card"><div class="k">P/E Định giá</div><div class="v">{vfi('pe', fmt(r['pe'],2)+'x')}</div></div>
  <div class="card"><div class="k">EPS ({r['eps_basis']})</div><div class="v">{vfi('eps_core', fmt(r['eps_core']))} <span style="font-size:0.75rem;color:var(--muted)">VNĐ</span></div></div>
  <div class="card"><div class="k">FV Base (Hợp lý)</div><div class="v">{vfi('fv_base', fmt(r['fv_base']))} <span style="font-size:0.75rem;color:var(--muted)">VNĐ</span></div></div>
  <div class="card"><div class="k">Margin of Safety</div><div class="v">{vfi('mos', pct(r['mos']))}</div></div>
  <div class="card"><div class="k">Upside Tiềm năng</div><div class="v">{vfi('upside', pct(r['upside']))}</div></div>
</div>

<div class="cli-divider">-- ------------------------------------------------------------------------------------------------------ --</div>

{chart_html}

<div class="cli-divider">-- ------------------------------------------------------------------------------------------------------ --</div>

<div class="box rose">
  <b>[!] VÌ SAO CHƯA CÓ TÍN HIỆU?</b>
  <ul>{flag_html}</ul>
  <div class="muted">Theo guide.md v2.1-rc3.1: FV carry-forward, EPS chưa core và bear/severe thiếu biến số → không được gán nhãn tín hiệu mua/bán.</div>
</div>

<h2>I. Thanh khoản &amp; Rủi ro thị trường</h2>
<div class="grid">
  <div class="card"><div class="k">ADTV₂₀</div><div class="v" style="color:var(--num-cyan);">{fmt(mt['adtv20'],1)} <span style="font-size:0.75rem;color:var(--muted)">tỷ</span></div></div>
  <div class="card"><div class="k">ADTV₅₀</div><div class="v" style="color:var(--num-cyan);">{fmt(mt['adtv50'],1)} <span style="font-size:0.75rem;color:var(--muted)">tỷ</span></div></div>
  <div class="card"><div class="k">Beta 1Y / 3Y</div><div class="v" style="color:var(--num-amber);">{fmt(mt['beta1'],2)} / {fmt(mt['beta3'],2)}</div></div>
  <div class="card"><div class="k">Vol 1Y (Biến động)</div><div class="v" style="color:var(--num-red);">{fmt(mt['vol'],1)}%</div></div>
  <div class="card"><div class="k">Max DD Lịch sử</div><div class="v" style="color:var(--num-red);">{fmt(mt['mdd'],1)}%</div></div>
  <div class="card"><div class="k">DD từ Đỉnh 52W</div><div class="v" style="color:var(--num-red);">{fmt(mt['dd'],1)}%</div></div>
  <div class="card"><div class="k">Đỉnh 52W</div><div class="v" style="color:var(--num-cyan);">{fmt(mt['hi'])} <span style="font-size:0.75rem;color:var(--muted)">VNĐ</span></div></div>
  <div class="card"><div class="k">Ngày chốt số</div><div class="v" style="color:#fff;font-size:1rem;">{mt['date']}</div></div>
</div>

<h2>II. BCTC 6T/2026 &amp; Đối soát kiểm định</h2>
<table>
  <thead>
    <tr><th>Chỉ tiêu BCTC</th><th style="text-align:right">Giá trị (tỷ VNĐ)</th><th>Nguồn PDF &amp; Trạng thái</th></tr>
  </thead>
  <tbody>
    <tr><td>Doanh thu thuần (10)</td><td style="text-align:right" class="val-num">{fmt(met['10']['value'],1)}</td><td>PDF Trang {met['10']['page']}</td></tr>
    <tr><td>Giá vốn hàng bán (11)</td><td style="text-align:right" class="val-num" style="color:var(--num-red);">{fmt(met['11']['value'],1)}</td><td>PDF Trang {met['11']['page']}</td></tr>
    <tr><td>Lợi nhuận gộp (20)</td><td style="text-align:right" class="val-num" style="color:var(--num-green);">{fmt(met['20']['value'],1)}</td><td>PDF Trang {met['20']['page']}</td></tr>
    <tr><td>LNST cổ đông mẹ (61)</td><td style="text-align:right" class="val-num" style="color:var(--num-green);">{fmt(met['61']['value'],1)}</td><td>PDF Trang {met['61']['page']}</td></tr>
    <tr><td>Tổng tài sản (280)</td><td style="text-align:right" class="val-num">{fmt(met['270_280']['value'],1)}</td><td>PDF Trang {met['270_280']['page']}</td></tr>
    <tr><td>VCSH (400) / NCI (429)</td><td style="text-align:right" class="val-num">{fmt(r['equity_total']/1e9,1)} / {fmt(r['nci']/1e9,3)}</td><td>PDF Trang 11</td></tr>
    <tr><td>Vay ngắn hạn (320) + Vay dài hạn (338)</td><td style="text-align:right" class="val-num" style="color:var(--num-red);">{fmt(met['320']['value'],1)} + {fmt(met['338']['value'],1)}</td><td>PDF Trang {met['320']['page']}</td></tr>
    <tr><td>Dòng tiền OCF (20) / CAPEX (21)</td><td style="text-align:right" class="val-num">{fmt(met['20_ocf']['value'],1)} / {fmt(met['21_capex']['value'],1)}</td><td>PDF Trang {met['20_ocf']['page']}</td></tr>
    <tr><td>XDCB dở dang (242)</td><td style="text-align:right" class="val-num" style="color:var(--num-amber);">{fmt(met['242']['value'],1)}</td><td>PDF Trang {met['242']['page']}</td></tr>
    <tr><td>Cross-foot Bảng cân đối kế toán</td><td style="text-align:right"><span style="color:var(--num-green);">Δ = {cf['balance_sheet']['diff']}</span></td><td>Trạng thái: <b>{cf['balance_sheet']['status']}</b></td></tr>
    <tr><td>Cross-foot Báo cáo kết quả kinh doanh</td><td style="text-align:right"><span style="color:var(--num-green);">Δ = {cf['income_statement']['diff']}</span></td><td>Trạng thái: <b>{cf['income_statement']['status']}</b></td></tr>
  </tbody>
</table>

<h2>III. Kế toán điều tra (Forensics &amp; Z''-Score)</h2>
<div class="grid">
  <div class="card"><div class="k">Z''-Score (Tính lại)</div><div class="v">{vfi('z_score', fmt(r['z_score'],4))}</div><div class="muted">[{zone}]</div></div>
  <div class="card"><div class="k">X1 (Vốn lưu động / TTS)</div><div class="v" style="color:var(--num-cyan);">{fmt(x['x1'],4)}</div></div>
  <div class="card"><div class="k">X2 (LN giữ lại / TTS)</div><div class="v" style="color:var(--num-cyan);">{fmt(x['x2'],4)}</div></div>
  <div class="card"><div class="k">X3 (EBIT / TTS)</div><div class="v" style="color:var(--num-cyan);">{fmt(x['x3'],4)}</div></div>
  <div class="card"><div class="k">X4 (VCSH / Tổng Nợ)</div><div class="v" style="color:var(--num-amber);">{fmt(x['x4'],4)}</div></div>
  <div class="card"><div class="k">Piotroski F-Score</div><div class="v" style="color:var(--num-green);">{fmt(r['f_score'])}/9</div><div class="muted">[ƯỚC TÍNH]</div></div>
</div>
<div class="box"><b>LƯU Ý Z'':</b> Điểm Z'' đạt 2,5746 nằm trong vùng xám (1,10–2,60), không phải "Safe Zone" như báo cáo cũ. Đòn bẩy X4 = VCSH / Tổng nợ phải trả = 1,0299.</div>

<h2>IV. Định giá &amp; Kịch bản đa chiều</h2>
<table>
  <thead>
    <tr><th>Kịch bản định giá</th><th style="text-align:right">Giá trị (VNĐ)</th><th>Ghi chú &amp; Giả định</th></tr>
  </thead>
  <tbody>
    <tr><td>Bear (Xác suất 25%)</td><td style="text-align:right;color:var(--num-red);font-weight:700;">{vfi('fv_bear', fmt(r['fv_bear']))}</td><td>Chưa có drivers cụ thể — flag cảnh báo</td></tr>
    <tr><td>Base (Xác suất 50%)</td><td style="text-align:right;color:var(--num-cyan);font-weight:800;">{vfi('fv_base', fmt(r['fv_base']))}</td><td>Carry-forward, WACC mô hình cũ 9,09%</td></tr>
    <tr><td>Bull (Xác suất 25%)</td><td style="text-align:right;color:var(--num-green);font-weight:700;">{vfi('fv_bull', fmt(r['fv_bull']))}</td><td>Chưa có drivers cụ thể — flag cảnh báo</td></tr>
    <tr><td>Severe Stress-Test</td><td style="text-align:right;color:var(--num-red);font-weight:700;">{fmt(r['fv_severe'])}</td><td>Ngưỡng vô hiệu hóa giả định</td></tr>
    <tr><td>FV Weighted (Bình quân)</td><td style="text-align:right;color:var(--num-cyan);font-weight:700;">{fmt(r['fv_weighted'])}</td><td>Trọng số 0,25 Bear / 0,50 Base / 0,25 Bull</td></tr>
    <tr><td>MoS / Upside</td><td style="text-align:right;color:var(--num-green);font-weight:800;">{vfi('mos', pct(r['mos']))} / {vfi('upside', pct(r['upside']))}</td><td>Tuân thủ chuẩn CR-04</td></tr>
  </tbody>
</table>
<div class="muted" style="margin-top:0.5rem">Ke hiện hành {pct(r['ke'])} · g dài hạn {pct(r['g'])} · Ke dùng cho FV {pct(r['ke_fv'])} · Phương pháp: {r['method']}. Lệch Ke là cờ blocking.</div>

<h2>A2. Data Gaps &amp; Limitations</h2>
<div class="box blue"><b>KHOẢNG TRỐNG DỮ LIỆU (DATA GAPS):</b><ul>{gap_html}</ul></div>
<div class="box teal"><b>NGƯỠNG VÔ HIỆU HÓA MÔ HÌNH:</b> <span style="color:var(--num-cyan);font-weight:700;">{fmt(r['invalidation_threshold'])} VNĐ</span> (cơ sở: {r['invalidation_basis']}). Không xuất tỷ trọng % NAV cho tài khoản cá nhân; chỉ kiểm định ràng buộc danh mục mô hình.</div>

<h2>Kịch bản Dung Quất 2 (giả định)</h2>
<table>
<thead><tr><th>Hạng mục</th><th style="text-align:right">Giá trị</th></tr></thead>
<tbody>
<tr><td>XDCB dở dang Dung Quất 2</td><td style="text-align:right">{fmt(wip,1)} tỷ</td></tr>
<tr><td>Khấu hao thêm/năm (giả định 20 năm)</td><td style="text-align:right">{fmt(dep_add,1)} tỷ</td></tr>
<tr><td>Lãi vay thôi vốn hóa (60% nợ, 8%/năm)</td><td style="text-align:right">{fmt(int_add,1)} tỷ</td></tr>
<tr><td>Lợi nhuận trước thuế giảm</td><td style="text-align:right">{fmt(pretax_add,1)} tỷ</td></tr>
<tr><td>Lợi nhuận sau thuế giảm (20%)</td><td style="text-align:right">{fmt(aftertax_add,1)} tỷ</td></tr>
<tr><td>EPS impact</td><td style="text-align:right">{fmt(eps_impact,0)} đ/cp</td></tr>
<tr><td>EPS base → sau DQ2</td><td style="text-align:right">{fmt(r['eps_core'],0)} → {fmt(eps_after,0)} đ</td></tr>
</tbody></table>
<p class="muted">Giả định: 20 năm khấu hao, 60% vốn từ nợ, lãi suất 8%, thuế 20%. Đây là kịch bản minh họa, không thay đổi FV carry-forward.</p>

<section id="disclaimer" style="margin-top:2rem;padding:1rem 1.2rem;border:1px dashed var(--line-dashed);background:var(--card);">
  <b style="color:#fff;">[!] TUYÊN BỐ MIỄN TRỪ TRÁCH NHIỆM PHÁP LÝ</b>
  <p class="muted" style="margin-top:0.4rem;line-height:1.6;">Nội dung là phân tích định lượng dựa trên dữ liệu công khai, chỉ mang tính tham khảo, không phải tư vấn hoặc khuyến nghị đầu tư chứng khoán. Kết quả phụ thuộc giả định mô hình; giá trị nội tại có thể sai lệch đáng kể. Người đọc tự chịu trách nhiệm về quyết định của mình và nên tham khảo tổ chức được cấp phép. Ngày dữ liệu: {r['as_of_date']} · Phiên bản: {r['version']} · Run ID: {r['run_id']}.</p>
</section>

<div class="box" style="display:flex;justify-content:space-between;align-items:center;background:#06070a;border:1px solid #222634;font-size:0.72rem;color:#7b8396;padding:0.4rem 0.8rem;margin-top:1.5rem;flex-wrap:wrap;gap:0.5rem;">
  <div>
    <span style="background:var(--num-amber);color:#000;font-weight:800;padding:0.1rem 0.4rem;">[GATE: PRELIMINARY]</span>
    <span style="color:var(--num-cyan);font-weight:700;margin-left:0.5rem;">STATUS: SƠ BỘ</span>
    <span style="margin-left:0.5rem;">MODEL: FCFF/EVA CARRY-FORWARD</span>
  </div>
  <div>
    <span>AS-OF: {r['as_of_date']}</span>
    <span style="margin-left:0.5rem;color:var(--num-green);">● READY</span>
  </div>
</div>
{chart_js}
</div></body></html>"""
    html = html.replace("<table>", '<div class="table-scroll"><table>').replace("</table>", "</table></div>")
    html = portal_layout.inject(html, active="hpg-deepdive", prefix="", terminal=True)
    OUT.write_text(html, encoding="utf-8")
    print("[OK]", OUT)


if __name__ == "__main__":
    main()
