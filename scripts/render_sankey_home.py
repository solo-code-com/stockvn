# -*- coding: utf-8 -*-
"""
Biên dịch Trang chủ Sankey Diagram (report/index.html) & gói JSON dữ liệu thật
(report/api/v1/sankey_capital.json) từ output/valuation_registry.csv.

Không hardcode số liệu trong HTML; mọi số liệu được đọc động qua fetch().
"""

import csv
import json
import os
import sys
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import portal_layout  # noqa: E402

REGISTRY_PATH = os.path.join(ROOT, "output", "valuation_registry.csv")
REPORT_DIR = os.path.join(ROOT, "report")
API_DIR = os.path.join(REPORT_DIR, "api", "v1")
JSON_OUT = os.path.join(API_DIR, "sankey_capital.json")
HTML_OUT = os.path.join(REPORT_DIR, "index.html")

SECTOR_META = {
    "BANK": {"label": "Ngân Hàng", "href": "sectors/bank.html", "color": "#4edea3"},
    "REAL_ESTATE": {"label": "Bất Động Sản Dân Cư", "href": "sectors/real-estate.html", "color": "#7bd0ff"},
    "INDUSTRIAL_PARK": {"label": "BĐS Khu Công Nghiệp", "href": "sectors/industrial-park.html", "color": "#38bdf8"},
    "BASIC RESOURCES - STEEL": {"label": "Thép & Kim Loại", "href": "sectors/steel.html", "color": "#f59e0b"},
    "FOOD & BEVERAGE": {"label": "Thực Phẩm & Đồ Uống", "href": "sectors/food-beverage.html", "color": "#a78bfa"},
    "RETAIL": {"label": "Bán Lẻ & Tiêu Dùng", "href": "sectors/retail.html", "color": "#fb7185"},
    "TECHNOLOGY": {"label": "Công Nghệ Thông Tin", "href": "sectors/technology.html", "color": "#34d399"},
    "SECURITIES": {"label": "Chứng Khoán", "href": "sectors.html", "color": "#f472b6"},
    "DEFAULT": {"label": "Đa Ngành & Bluechip Khác", "href": "sectors.html", "color": "#94a3b8"},
}


def build_sankey_json() -> dict:
    """Đọc output/valuation_registry.csv (lấy bản ghi mới nhất mỗi mã) và xuất JSON."""
    if not os.path.exists(REGISTRY_PATH):
        raise FileNotFoundError(f"Không tìm thấy {REGISTRY_PATH}")

    latest_by_ticker = {}
    with open(REGISTRY_PATH, "r", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            t = (row.get("ticker") or "").strip().upper()
            if not t:
                continue
            as_of = (row.get("as_of_date") or "").strip()
            if t not in latest_by_ticker or as_of > latest_by_ticker[t]["as_of_date"]:
                latest_by_ticker[t] = row

    grouped = defaultdict(list)
    as_of_dates = set()
    total_mc_bn = 0.0
    total_adtv_bn = 0.0

    for t, r in latest_by_ticker.items():
        try:
            price = float(r.get("price_close") or 0.0)
            shares = float(r.get("shares_out") or 0.0)
        except ValueError:
            price, shares = 0.0, 0.0
        try:
            adtv = float(r.get("adtv20") or 0.0)
        except ValueError:
            adtv = 0.0

        mc_bn = round((price * shares) / 1e9, 2)
        if mc_bn <= 0:
            continue

        sec = (r.get("sector") or "DEFAULT").strip() or "DEFAULT"
        as_of_dates.add((r.get("as_of_date") or "").strip())
        total_mc_bn += mc_bn
        total_adtv_bn += adtv

        company_rel = f"companies/{t}.html"
        href = company_rel if os.path.exists(os.path.join(REPORT_DIR, company_rel)) else "screener.html"
        grouped[sec].append({
            "ticker": t,
            "sector": sec,
            "market_cap_bn": mc_bn,
            "adtv20_bn": round(adtv, 2),
            "price_close": price,
            "pb": round(float(r["pb"]), 2) if r.get("pb") else None,
            "pe": round(float(r["pe"]), 2) if r.get("pe") else None,
            "href": href,
        })

    sectors_out = []
    for sec, items in grouped.items():
        items.sort(key=lambda x: x["market_cap_bn"], reverse=True)
        meta = SECTOR_META.get(sec, {"label": sec, "href": "sectors.html", "color": "#94a3b8"})
        sectors_out.append({
            "code": sec,
            "label": meta["label"],
            "href": meta["href"],
            "color": meta["color"],
            "ticker_count": len(items),
            "market_cap_bn": round(sum(x["market_cap_bn"] for x in items), 2),
            "adtv20_bn": round(sum(x["adtv20_bn"] for x in items), 2),
            "tickers": items,
        })

    sectors_out.sort(key=lambda s: s["market_cap_bn"], reverse=True)
    as_of_latest = max(as_of_dates) if as_of_dates else "2026-10-30"

    payload = {
        "as_of_date": as_of_latest,
        "source": "output/valuation_registry.csv",
        "total_tickers": sum(s["ticker_count"] for s in sectors_out),
        "total_sectors": len(sectors_out),
        "total_market_cap_bn": round(total_mc_bn, 2),
        "total_adtv20_bn": round(total_adtv_bn, 2),
        "omitted_channels": [
            "Vốn chủ sở hữu vs. Nợ vay ngân hàng vs. Trái phiếu doanh nghiệp: lược bỏ vì data_extracted/ hiện mới có 9 mã chưa đồng bộ kỳ 2026-10-30 cho toàn bộ rổ SSOT."
        ],
        "sectors": sectors_out,
    }

    os.makedirs(API_DIR, exist_ok=True)
    with open(JSON_OUT, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, separators=(",", ":"))

    return payload


HTML_TEMPLATE = """<!DOCTYPE html>
<html class="dark" lang="vi">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <meta name="vfi-as-of" content="__AS_OF__"/>
  <meta name="description" content="Bản đồ Dòng Vốn Sankey Thị trường Chứng khoán Việt Nam từ SSOT valuation_registry.csv."/>
  <title>StockVN Analytics — Bản đồ Dòng Vốn Sankey (SSOT)</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet"/>
  <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200" rel="stylesheet"/>
  <script src="assets/tailwind.js"></script>
  <script id="tailwind-config">
    tailwind.config = {
      darkMode: "class",
      theme: {
        extend: {
          colors: {
            "surface": "#10141a",
            "surface-container-lowest": "#0a0e14",
            "surface-container-low": "#181c22",
            "surface-container": "#1c2026",
            "surface-container-high": "#262a31",
            "primary": "#4edea3",
            "secondary": "#7bd0ff",
            "error": "#ffb4ab",
            "on-surface": "#dfe2eb",
            "on-surface-variant": "#bbcabf",
            "outline-variant": "#3c4a42"
          },
          fontFamily: {
            sans: ["Inter", "sans-serif"],
            mono: ["JetBrains Mono", "monospace"]
          }
        }
      }
    };
  </script>
  <link rel="stylesheet" href="assets/portal-nav.css"/>
  <script src="assets/portal-symbols.js" defer></script>
  <style>
    .sk-node { cursor: pointer; transition: opacity .15s ease; }
    .sk-node:hover { opacity: 0.9; }
    .sk-link { fill: none; transition: stroke-opacity .15s ease; cursor: pointer; }
    .sk-link:hover { stroke-opacity: 0.65 !important; }
    #sk-tooltip {
      position: fixed;
      pointer-events: none;
      z-index: 60;
      display: none;
      background: rgba(10, 14, 20, 0.96);
      border: 1px solid #3c4a42;
      border-radius: 6px;
      padding: 8px 12px;
      font-size: 12px;
      color: #dfe2eb;
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.55);
      max-width: 280px;
    }
  </style>
</head>
<body class="bg-surface text-on-surface antialiased font-sans">
  <main class="relative bg-surface min-h-screen px-4 md:px-6 pb-8 w-full" style="padding-top: 104px !important;">
    <div class="max-w-7xl mx-auto flex flex-col gap-4">

      <!-- Header & CTA sang Overview -->
      <section class="bg-surface-container-low border border-outline-variant/40 rounded-lg p-4 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <div class="flex items-center gap-2 text-xs font-mono text-primary uppercase tracking-wider mb-1">
            <span class="material-symbols-outlined text-sm">hub</span>
            <span>SSOT Capital Flow Architecture</span>
          </div>
          <h1 class="text-xl md:text-2xl font-bold text-on-surface tracking-tight">
            Bản đồ Dòng Vốn Sankey: Quy mô Thị trường → Nhóm Ngành → Top Mã SSOT
          </h1>
          <p class="text-xs md:text-sm text-on-surface-variant mt-1">
            Dữ liệu đọc động 100% từ <code class="text-primary font-mono">api/v1/sankey_capital.json</code>
            (nguồn <code class="font-mono">output/valuation_registry.csv</code>).
          </p>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          <a href="overview.html" class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded bg-primary text-[#003824] font-semibold text-xs hover:opacity-90 transition">
            <span class="material-symbols-outlined text-sm">monitoring</span>
            <span>Tổng Quan VN-Index &amp; Scatter 2D</span>
          </a>
          <a href="screener.html" class="inline-flex items-center gap-1.5 px-3 py-2 rounded bg-surface-container-high text-on-surface text-xs font-medium hover:bg-surface-container transition">
            <span class="material-symbols-outlined text-sm">filter_alt</span>
            <span>Bộ Lọc 1.522 Mã</span>
          </a>
        </div>
      </section>

      <!-- KPI Summary (Populated dynamically from JSON) -->
      <section class="grid grid-cols-2 lg:grid-cols-4 gap-3" id="sk-kpis">
        <div class="bg-surface-container-low border border-outline-variant/30 rounded p-3">
          <div class="text-[11px] font-mono uppercase text-on-surface-variant">Tổng Vốn Hóa SSOT</div>
          <div id="kpi-mc" class="text-xl font-bold font-mono text-primary mt-1">--</div>
        </div>
        <div class="bg-surface-container-low border border-outline-variant/30 rounded p-3">
          <div class="text-[11px] font-mono uppercase text-on-surface-variant">Tổng Thanh Khoản ADTV20</div>
          <div id="kpi-adtv" class="text-xl font-bold font-mono text-secondary mt-1">--</div>
        </div>
        <div class="bg-surface-container-low border border-outline-variant/30 rounded p-3">
          <div class="text-[11px] font-mono uppercase text-on-surface-variant">Số Mã / Số Ngành SSOT</div>
          <div id="kpi-count" class="text-xl font-bold font-mono text-on-surface mt-1">--</div>
        </div>
        <div class="bg-surface-container-low border border-outline-variant/30 rounded p-3">
          <div class="text-[11px] font-mono uppercase text-on-surface-variant">Ngày Chốt Dữ Liệu</div>
          <div id="kpi-asof" class="text-xl font-bold font-mono text-on-surface mt-1">--</div>
        </div>
      </section>

      <!-- Controls + Sankey Canvas -->
      <section class="bg-surface-container-low border border-outline-variant/40 rounded-lg p-4 flex flex-col gap-3">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div class="flex items-center gap-2">
            <span class="text-xs font-mono text-on-surface-variant uppercase">Chỉ tiêu dòng chảy:</span>
            <button id="btn-metric-mc" type="button" class="px-3 py-1.5 rounded text-xs font-semibold bg-primary text-[#003824]">Vốn hóa (Tỷ VND)</button>
            <button id="btn-metric-adtv" type="button" class="px-3 py-1.5 rounded text-xs font-medium bg-surface-container-high text-on-surface-variant hover:text-on-surface">Thanh khoản ADTV20 (Tỷ/phiên)</button>
          </div>
          <div class="flex items-center gap-2">
            <span class="text-xs font-mono text-on-surface-variant uppercase">Chi tiết mỗi ngành:</span>
            <button id="btn-top3" type="button" class="px-2.5 py-1 rounded text-xs font-semibold bg-secondary/20 text-secondary border border-secondary/40">Top 3 mã</button>
            <button id="btn-top5" type="button" class="px-2.5 py-1 rounded text-xs font-medium bg-surface-container-high text-on-surface-variant hover:text-on-surface">Top 5 mã</button>
          </div>
        </div>

        <div id="sk-status" class="text-xs font-mono text-on-surface-variant">Đang tải dữ liệu thật từ api/v1/sankey_capital.json...</div>
        <div class="w-full overflow-x-auto">
          <svg id="sankey-svg" viewBox="0 0 1120 640" class="w-full min-w-[780px] h-auto select-none"></svg>
        </div>
      </section>

      <!-- Minh bạch phạm vi dữ liệu & kênh lược bỏ -->
      <section class="bg-surface-container-lowest border border-outline-variant/30 rounded-lg p-4 text-xs text-on-surface-variant flex flex-col gap-1.5">
        <div class="font-semibold text-on-surface flex items-center gap-1.5">
          <span class="material-symbols-outlined text-sm text-primary">verified_user</span>
          <span>Minh bạch Nguồn Dữ liệu &amp; Phạm vi Lược bỏ</span>
        </div>
        <p id="sk-scope-note">Đang xác minh nguồn dữ liệu...</p>
        <p id="sk-omitted-note" class="text-amber-300/90"></p>
      </section>

    </div>
  </main>
  <div id="sk-tooltip"></div>

  <script>
    (function () {
      const SVG_NS = "http://www.w3.org/2000/svg";
      const svg = document.getElementById("sankey-svg");
      const tooltip = document.getElementById("sk-tooltip");
      const statusEl = document.getElementById("sk-status");

      let payload = null;
      let currentMetric = "market_cap_bn"; // or "adtv20_bn"
      let topN = 3;

      function fmtNum(val, digits) {
        return Number(val || 0).toLocaleString("vi-VN", {
          minimumFractionDigits: digits,
          maximumFractionDigits: digits
        });
      }

      function showTip(evt, html) {
        tooltip.innerHTML = html;
        tooltip.style.display = "block";
        const x = Math.min(window.innerWidth - 295, evt.clientX + 14);
        const y = Math.min(window.innerHeight - 100, evt.clientY + 14);
        tooltip.style.left = x + "px";
        tooltip.style.top = y + "px";
      }

      function hideTip() {
        tooltip.style.display = "none";
      }

      function el(tag, attrs, parent) {
        const node = document.createElementNS(SVG_NS, tag);
        for (const [k, v] of Object.entries(attrs || {})) {
          node.setAttribute(k, String(v));
        }
        if (parent) parent.appendChild(node);
        return node;
      }

      function renderSankey() {
        if (!payload) return;
        svg.innerHTML = "";

        const W = 1120, H = 640;
        const padTop = 26, padBottom = 20;
        const usableH = H - padTop - padBottom;
        const colX = [24, 430, 880];
        const nodeW = 16;

        const metricLabel = currentMetric === "market_cap_bn" ? "Tỷ VND" : "Tỷ VND/phiên";
        const sectors = payload.sectors
          .map(s => ({ ...s, value: Number(s[currentMetric] || 0) }))
          .filter(s => s.value > 0)
          .sort((a, b) => b.value - a.value);

        const totalVal = sectors.reduce((acc, s) => acc + s.value, 0);
        if (totalVal <= 0) {
          statusEl.textContent = "Không có dữ liệu hợp lệ cho chỉ tiêu đã chọn.";
          return;
        }

        // Build right-column items (Top N per sector + Others if any)
        const rightItems = [];
        sectors.forEach(s => {
          const sortedTickers = [...s.tickers]
            .map(t => ({ ...t, value: Number(t[currentMetric] || 0) }))
            .filter(t => t.value > 0)
            .sort((a, b) => b.value - a.value);

          const head = sortedTickers.slice(0, topN);
          const tail = sortedTickers.slice(topN);
          head.forEach(t => {
            rightItems.push({
              id: t.ticker,
              label: t.ticker,
              sectorCode: s.code,
              color: s.color,
              value: t.value,
              href: t.href,
              sub: `${s.label} • Giá ${fmtNum(t.price_close, 0)} đ`
            });
          });
          if (tail.length > 0) {
            const tailSum = tail.reduce((acc, x) => acc + x.value, 0);
            if (tailSum > 0) {
              rightItems.push({
                id: `${s.code}-others`,
                label: `Khác (${tail.length} mã)`,
                sectorCode: s.code,
                color: s.color,
                value: tailSum,
                href: s.href,
                sub: `${s.label}: ${tail.map(x => x.ticker).join(", ")}`
              });
            }
          }
        });

        // Compute heights & vertical positions
        const sectorGap = 10;
        const availSecH = usableH - sectorGap * Math.max(0, sectors.length - 1);
        const secScale = availSecH / totalVal;

        const rightGap = 4;
        const availRightH = usableH - rightGap * Math.max(0, rightItems.length - 1);
        const rightScale = availRightH / totalVal;

        // Column 0: Root node
        const rootH = Math.max(120, usableH * 0.85);
        const rootY = padTop + (usableH - rootH) / 2;
        const rootScale = rootH / totalVal;

        // Column 1: Sector nodes
        let curY = padTop;
        const secPos = {};
        sectors.forEach(s => {
          const h = Math.max(8, s.value * secScale);
          secPos[s.code] = { ...s, x: colX[1], y: curY, h, outOffset: 0 };
          curY += h + sectorGap;
        });

        // Column 2: Ticker nodes
        curY = padTop;
        const rightPos = [];
        rightItems.forEach(item => {
          const h = Math.max(4, item.value * rightScale);
          rightPos.push({ ...item, x: colX[2], y: curY, h });
          curY += h + rightGap;
        });

        // Column headers
        const headers = [
          { x: colX[0], text: "TỔNG THỊ TRƯỜNG SSOT" },
          { x: colX[1], text: "NHÓM NGÀNH (ICB)" },
          { x: colX[2], text: `TOP ${topN} MÃ MỖI NGÀNH` }
        ];
        headers.forEach(hd => {
          const t = el("text", {
            x: hd.x, y: 14,
            fill: "#bbcabf", "font-size": "10", "font-family": "JetBrains Mono, monospace", "font-weight": "600"
          }, svg);
          t.textContent = hd.text;
        });

        const linksG = el("g", {}, svg);
        const nodesG = el("g", {}, svg);

        // Draw Root -> Sector links
        let rootOffset = 0;
        sectors.forEach(s => {
          const sp = secPos[s.code];
          const linkH_left = s.value * rootScale;
          const y1 = rootY + rootOffset + linkH_left / 2;
          const y2 = sp.y + sp.h / 2;
          rootOffset += linkH_left;

          const x1 = colX[0] + nodeW;
          const x2 = sp.x;
          const cx = (x1 + x2) / 2;
          const strokeW = Math.max(2, Math.min(linkH_left, sp.h));
          const path = el("path", {
            d: `M ${x1} ${y1} C ${cx} ${y1}, ${cx} ${y2}, ${x2} ${y2}`,
            stroke: s.color,
            "stroke-width": strokeW,
            "stroke-opacity": 0.28,
            class: "sk-link"
          }, linksG);

          const share = (s.value / totalVal) * 100;
          path.addEventListener("mousemove", e => showTip(e, `<b>${s.label}</b><br/>Giá trị: ${fmtNum(s.value, 1)} ${metricLabel}<br/>Tỷ trọng: ${fmtNum(share, 1)}% (${s.ticker_count} mã)`));
          path.addEventListener("mouseleave", hideTip);
        });

        // Draw Sector -> Ticker links
        rightPos.forEach(rp => {
          const sp = secPos[rp.sectorCode];
          const shareInSec = rp.value / sp.value;
          const linkH_sec = sp.h * shareInSec;
          const y1 = sp.y + sp.outOffset + linkH_sec / 2;
          const y2 = rp.y + rp.h / 2;
          sp.outOffset += linkH_sec;

          const x1 = sp.x + nodeW;
          const x2 = rp.x;
          const cx = (x1 + x2) / 2;
          const strokeW = Math.max(1.5, Math.min(linkH_sec, rp.h));
          const path = el("path", {
            d: `M ${x1} ${y1} C ${cx} ${y1}, ${cx} ${y2}, ${x2} ${y2}`,
            stroke: rp.color,
            "stroke-width": strokeW,
            "stroke-opacity": 0.25,
            class: "sk-link"
          }, linksG);

          const shareTotal = (rp.value / totalVal) * 100;
          path.addEventListener("mousemove", e => showTip(e, `<b>${rp.label}</b><br/>${rp.sub}<br/>Giá trị: ${fmtNum(rp.value, 1)} ${metricLabel} (${fmtNum(shareTotal, 1)}%)`));
          path.addEventListener("mouseleave", hideTip);
          path.addEventListener("click", () => { if (rp.href) window.location.href = rp.href; });
        });

        // Draw Root Node
        const rootRect = el("rect", {
          x: colX[0], y: rootY, width: nodeW, height: rootH, rx: 3, fill: "#4edea3", class: "sk-node"
        }, nodesG);
        rootRect.addEventListener("mousemove", e => showTip(e, `<b>Tổng SSOT (${payload.total_tickers} mã)</b><br/>${fmtNum(totalVal, 1)} ${metricLabel}`));
        rootRect.addEventListener("mouseleave", hideTip);

        const rootLbl = el("text", {
          x: colX[0] + nodeW + 8, y: rootY + rootH / 2 - 4,
          fill: "#dfe2eb", "font-size": "12", "font-weight": "700"
        }, nodesG);
        rootLbl.textContent = `${payload.total_tickers} Mã SSOT`;
        const rootSub = el("text", {
          x: colX[0] + nodeW + 8, y: rootY + rootH / 2 + 12,
          fill: "#4edea3", "font-size": "11", "font-family": "JetBrains Mono, monospace"
        }, nodesG);
        rootSub.textContent = `${fmtNum(totalVal, 1)} ${metricLabel}`;

        // Draw Sector Nodes
        Object.values(secPos).forEach(sp => {
          const rect = el("rect", {
            x: sp.x, y: sp.y, width: nodeW, height: sp.h, rx: 2, fill: sp.color, class: "sk-node"
          }, nodesG);
          const share = (sp.value / totalVal) * 100;
          rect.addEventListener("mousemove", e => showTip(e, `<b>${sp.label}</b> (${sp.ticker_count} mã)<br/>${fmtNum(sp.value, 1)} ${metricLabel} (${fmtNum(share, 1)}%)`));
          rect.addEventListener("mouseleave", hideTip);
          rect.addEventListener("click", () => { if (sp.href) window.location.href = sp.href; });

          if (sp.h >= 12) {
            const lbl = el("text", {
              x: sp.x - 8, y: sp.y + sp.h / 2 + 4,
              "text-anchor": "end", fill: "#dfe2eb", "font-size": "11", "font-weight": "600"
            }, nodesG);
            lbl.textContent = `${sp.label} (${fmtNum(share, 1)}%)`;
          }
        });

        // Draw Right Ticker Nodes
        rightPos.forEach(rp => {
          const rect = el("rect", {
            x: rp.x, y: rp.y, width: nodeW, height: rp.h, rx: 2, fill: rp.color, class: "sk-node"
          }, nodesG);
          const share = (rp.value / totalVal) * 100;
          rect.addEventListener("mousemove", e => showTip(e, `<b>${rp.label}</b><br/>${rp.sub}<br/>${fmtNum(rp.value, 1)} ${metricLabel} (${fmtNum(share, 1)}%)`));
          rect.addEventListener("mouseleave", hideTip);
          rect.addEventListener("click", () => { if (rp.href) window.location.href = rp.href; });

          if (rp.h >= 9) {
            const lbl = el("text", {
              x: rp.x + nodeW + 8, y: rp.y + rp.h / 2 + 3.5,
              fill: "#dfe2eb", "font-size": "10.5", "font-family": "JetBrains Mono, monospace"
            }, nodesG);
            lbl.textContent = `${rp.label} • ${fmtNum(rp.value, 0)} (${fmtNum(share, 1)}%)`;
          }
        });

        statusEl.textContent = `Hiển thị ${payload.total_tickers} mã thuộc ${payload.total_sectors} nhóm ngành (chốt ${payload.as_of_date}). Bấm vào ngành hoặc mã để mở báo cáo chi tiết.`;
      }

      // Button bindings
      const btnMc = document.getElementById("btn-metric-mc");
      const btnAdtv = document.getElementById("btn-metric-adtv");
      const btnTop3 = document.getElementById("btn-top3");
      const btnTop5 = document.getElementById("btn-top5");

      function updateButtons() {
        btnMc.className = currentMetric === "market_cap_bn"
          ? "px-3 py-1.5 rounded text-xs font-semibold bg-primary text-[#003824]"
          : "px-3 py-1.5 rounded text-xs font-medium bg-surface-container-high text-on-surface-variant hover:text-on-surface";
        btnAdtv.className = currentMetric === "adtv20_bn"
          ? "px-3 py-1.5 rounded text-xs font-semibold bg-secondary text-[#00354a]"
          : "px-3 py-1.5 rounded text-xs font-medium bg-surface-container-high text-on-surface-variant hover:text-on-surface";
        btnTop3.className = topN === 3
          ? "px-2.5 py-1 rounded text-xs font-semibold bg-secondary/20 text-secondary border border-secondary/40"
          : "px-2.5 py-1 rounded text-xs font-medium bg-surface-container-high text-on-surface-variant hover:text-on-surface";
        btnTop5.className = topN === 5
          ? "px-2.5 py-1 rounded text-xs font-semibold bg-secondary/20 text-secondary border border-secondary/40"
          : "px-2.5 py-1 rounded text-xs font-medium bg-surface-container-high text-on-surface-variant hover:text-on-surface";
      }

      btnMc.addEventListener("click", () => { currentMetric = "market_cap_bn"; updateButtons(); renderSankey(); });
      btnAdtv.addEventListener("click", () => { currentMetric = "adtv20_bn"; updateButtons(); renderSankey(); });
      btnTop3.addEventListener("click", () => { topN = 3; updateButtons(); renderSankey(); });
      btnTop5.addEventListener("click", () => { topN = 5; updateButtons(); renderSankey(); });

      fetch("api/v1/sankey_capital.json")
        .then(r => {
          if (!r.ok) throw new Error("HTTP " + r.status);
          return r.json();
        })
        .then(data => {
          payload = data;
          document.getElementById("kpi-mc").textContent = fmtNum(data.total_market_cap_bn / 1000, 2) + " Nghìn Tỷ";
          document.getElementById("kpi-adtv").textContent = fmtNum(data.total_adtv20_bn, 1) + " Tỷ/phiên";
          document.getElementById("kpi-count").textContent = `${data.total_tickers} mã / ${data.total_sectors} ngành`;
          document.getElementById("kpi-asof").textContent = data.as_of_date;
          document.getElementById("sk-scope-note").textContent =
            `Nguồn: ${data.source} • Phạm vi: ${data.total_tickers} mã duy nhất đã có model định giá chốt ngày ${data.as_of_date}.`;
          document.getElementById("sk-omitted-note").textContent =
            "Kênh vốn đã lược bỏ: " + (data.omitted_channels || []).join(" ");
          renderSankey();
        })
        .catch(err => {
          statusEl.textContent = "Không tải được api/v1/sankey_capital.json (" + err.message + "). Hãy mở portal qua HTTP server (vd: python -m http.server -d report 8080).";
        });
    })();
  </script>
</body>
</html>
"""


def main():
    payload = build_sankey_json()
    html = HTML_TEMPLATE.replace("__AS_OF__", payload["as_of_date"])
    html = portal_layout.inject(html, active="index", prefix="")
    with open(HTML_OUT, "w", encoding="utf-8") as fh:
        fh.write(html)
    print(f"[OK] {JSON_OUT} ({payload['total_tickers']} tickers, {payload['total_sectors']} sectors, {payload['total_market_cap_bn']:,.2f} tỷ VND)")
    print(f"[OK] {HTML_OUT} (Sankey home, layout injected)")


if __name__ == "__main__":
    main()
