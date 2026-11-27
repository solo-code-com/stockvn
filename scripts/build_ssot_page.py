# -*- coding: utf-8 -*-
"""
scripts/build_ssot_page.py
Xây dựng trang giao diện chuyên dụng Bảng Đối Soát Chân Lý SSOT & Kiểm Định Mô Hình
(report/ssot.html) theo chuẩn giao diện Tailwind Dark của Portal.
Thay thế việc click vào menu bị bật hộp thoại tải file CSV thô.
"""

import os
import sys
import json
import csv
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import portal_layout

WORKSPACE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPORT_DIR = os.path.join(WORKSPACE_DIR, "report")
import shutil

VALUATION_CSV = os.path.join(WORKSPACE_DIR, "output", "valuation_registry.csv")
PHARMA_CSV = os.path.join(WORKSPACE_DIR, "output", "pharma_registry.csv")
MARKET_CSV = os.path.join(WORKSPACE_DIR, "market_data", "market_all_sectors_1522.csv")


def sync_data_files():
    """Đảm bảo các file CSV SSOT trong report/data/ luôn đồng bộ với output/."""
    data_dir = os.path.join(REPORT_DIR, "data")
    os.makedirs(data_dir, exist_ok=True)
    if os.path.exists(VALUATION_CSV):
        shutil.copyfile(VALUATION_CSV, os.path.join(data_dir, "valuation_registry.csv"))
    if os.path.exists(PHARMA_CSV):
        shutil.copyfile(PHARMA_CSV, os.path.join(data_dir, "pharma_registry.csv"))


def load_ssot_core():
    """Đọc các mã cốt lõi từ output/valuation_registry.csv, trả về (latest_rows, all_rows)."""
    if not os.path.exists(VALUATION_CSV):
        return [], []
    df = pd.read_csv(VALUATION_CSV, dtype=str)
    all_rows = df.to_dict('records')
    # Lấy phiên mới nhất cho từng ticker
    as_of_col = "as_of" if "as_of" in df.columns else "as_of_date"
    latest_df = df.sort_values(as_of_col).groupby("ticker", as_index=False).last()
    latest_rows = latest_df.sort_values("ticker").to_dict('records')
    return latest_rows, all_rows


def load_pharma_ssot():
    """Đọc 18 mã ngành Dược từ output/pharma_registry.csv."""
    rows = []
    if os.path.exists(PHARMA_CSV):
        df = pd.read_csv(PHARMA_CSV, dtype=str)
        rows = df.to_dict('records')
    return rows


def build_ssot_page():
    print("Đang biên dịch report/ssot.html (Bảng Đối Soát Chân Lý SSOT)...")
    sync_data_files()
    core_rows, core_all_rows = load_ssot_core()
    pharma_rows = load_pharma_ssot()

    def fmt_val(v, suffix=""):
        if v is None or pd.isna(v) or str(v).strip() in ("", "nan", "None"):
            return "—"
        try:
            num = float(v)
            if suffix == "đ":
                return f"{int(round(num)):,} đ".replace(",", ".")
            elif suffix == "%":
                return f"{num * 100:+.1f}%" if abs(num) < 5 else f"{num:+.1f}%"
            elif suffix == "x":
                return f"{num:.2f}x"
            return f"{num:.2f}"
        except Exception:
            return str(v)

    def render_core_row(r):
        sym = r.get("ticker", "")
        as_of = r.get("as_of") or r.get("as_of_date", "")
        price = fmt_val(r.get("market_price") or r.get("price_close"), "đ")
        fv_base = fmt_val(r.get("fair_value_base") or r.get("fv_base"), "đ")
        fv_bear = fmt_val(r.get("fair_value_bear") or r.get("fv_bear"), "đ")
        fv_bull = fmt_val(r.get("fair_value_bull") or r.get("fv_bull"), "đ")
        mos_raw = r.get("mos_base_pct") or r.get("mos")
        if mos_raw is not None and str(mos_raw).strip() != "":
            try:
                m_f = float(mos_raw)
                mos = f"{m_f:+.1f}%" if "mos_base_pct" in r or abs(m_f) >= 1.0 else f"{m_f*100:+.1f}%"
            except Exception:
                mos = "—"
        else:
            mos = "—"
        pe = fmt_val(r.get("pe_core") or r.get("pe"), "x")
        pb = fmt_val(r.get("pb_strict") or r.get("pb"), "x")
        bvps = fmt_val(r.get("bvps_strict") or r.get("bvps"), "đ")
        eps = fmt_val(r.get("eps_core"), "đ")
        z_score = fmt_val(r.get("z_double_prime") or r.get("z_score"))
        ke = fmt_val(r.get("ke"), "%")
        g = fmt_val(r.get("g"), "%")
        signal = r.get("signal_stance") or r.get("signal_label", "CHƯA CÓ TÍN HIỆU")
        flags = r.get("flags", "")
        gate_status = "LOCKED" if r.get("gate_reasons") not in ("", "NONE", None) else r.get("gate_status", "OPEN")
        mos_color = "text-primary" if "+" in mos else "text-error"

        return f"""
        <tr class="hover:bg-surface-container-high transition-colors text-xs font-mono border-b border-outline-variant/10">
          <td class="px-3 py-2.5 whitespace-nowrap">
            <a href="companies/{sym}.html" class="font-bold text-primary hover:underline flex items-center gap-1 font-mono">
              {sym} <span class="material-symbols-outlined text-[11px]">open_in_new</span>
            </a>
          </td>
          <td class="px-3 py-2.5 text-on-surface-variant whitespace-nowrap">{as_of}</td>
          <td class="px-3 py-2.5 text-right font-bold text-on-surface">{price}</td>
          <td class="px-3 py-2.5 text-right text-primary font-bold">{fv_base}</td>
          <td class="px-3 py-2.5 text-right text-on-surface-variant/70">{fv_bear}</td>
          <td class="px-3 py-2.5 text-right text-on-surface-variant/70">{fv_bull}</td>
          <td class="px-3 py-2.5 text-right font-bold {mos_color}">{mos}</td>
          <td class="px-3 py-2.5 text-center">{pe}</td>
          <td class="px-3 py-2.5 text-center">{pb}</td>
          <td class="px-3 py-2.5 text-right text-on-surface-variant">{bvps}</td>
          <td class="px-3 py-2.5 text-right text-on-surface-variant">{eps}</td>
          <td class="px-3 py-2.5 text-center font-bold">{z_score}</td>
          <td class="px-3 py-2.5 text-center text-on-surface-variant">{ke}</td>
          <td class="px-3 py-2.5 text-center text-on-surface-variant">{g}</td>
          <td class="px-3 py-2.5 font-sans">
            <span class="px-2 py-0.5 rounded text-[10px] font-bold bg-surface-container text-on-surface border border-outline-variant/30">
              {signal}
            </span>
          </td>
          <td class="px-3 py-2.5 text-center">
            <span class="px-1.5 py-0.5 rounded text-[10px] font-mono {'bg-primary/20 text-primary' if gate_status == 'OPEN' else 'bg-amber-400/20 text-amber-400'}">
              {gate_status}
            </span>
          </td>
          <td class="px-3 py-2.5 text-[10px] text-on-surface-variant/80 max-w-[180px] truncate" title="{flags}">
            {flags or '—'}
          </td>
        </tr>
        """

    # Render bảng các mã cốt lõi (Phiên mới nhất 30/10/2026)
    core_tbody_html = [render_core_row(r) for r in core_rows]
    history_tbody_html = [render_core_row(r) for r in sorted(core_all_rows, key=lambda x: (x.get('as_of') or x.get('as_of_date', ''), x.get('ticker', '')), reverse=True)]

    # Render bảng 18 mã ngành Dược
    pharma_tbody_html = []
    for r in pharma_rows:
        sym = r.get("symbol", "")
        price = fmt_val(r.get("price"), "đ")
        fv = fmt_val(r.get("fair_value"), "đ")
        mos = fmt_val(r.get("mos"), "%")
        pe = fmt_val(r.get("pe"), "x")
        pb = fmt_val(r.get("pb"), "x")
        bvps = fmt_val(r.get("bvps"), "đ")
        roe = fmt_val(r.get("roe"), "%")
        div = fmt_val(r.get("div_yield"), "%")
        gmp = r.get("gmp_standard", "WHO-GMP")
        signal = r.get("signal_label", "PHÒNG THỦ")
        mos_color = "text-primary" if "+" in mos else "text-error"

        pharma_tbody_html.append(f"""
        <tr class="hover:bg-surface-container-high transition-colors text-xs font-mono border-b border-outline-variant/10">
          <td class="px-3 py-2.5 whitespace-nowrap">
            <a href="companies/{sym}.html" class="font-bold text-primary hover:underline flex items-center gap-1 font-mono">
              {sym} <span class="material-symbols-outlined text-[11px]">open_in_new</span>
            </a>
          </td>
          <td class="px-3 py-2.5 text-right font-bold text-on-surface">{price}</td>
          <td class="px-3 py-2.5 text-right text-primary font-bold">{fv}</td>
          <td class="px-3 py-2.5 text-right font-bold {mos_color}">{mos}</td>
          <td class="px-3 py-2.5 text-center">{pe}</td>
          <td class="px-3 py-2.5 text-center">{pb}</td>
          <td class="px-3 py-2.5 text-right">{bvps}</td>
          <td class="px-3 py-2.5 text-center text-emerald-400">{roe}</td>
          <td class="px-3 py-2.5 text-center text-amber-400">{div}</td>
          <td class="px-3 py-2.5 text-center">
            <span class="px-1.5 py-0.5 rounded text-[10px] {'bg-primary/20 text-primary font-bold' if 'EU' in gmp else 'bg-surface-container text-on-surface-variant'}">
              {gmp}
            </span>
          </td>
          <td class="px-3 py-2.5 font-sans">
            <span class="px-2 py-0.5 rounded text-[10px] font-bold bg-surface-container text-on-surface border border-outline-variant/30">
              {signal}
            </span>
          </td>
        </tr>
        """)

    html_content = f"""<!DOCTYPE html>
<html class="dark" lang="vi">
<head>
  <meta charset="utf-8"/>
  <meta content="width=device-width, initial-scale=1.0" name="viewport"/>
  <meta name="vfi-as-of" content="2026-10-30"/>
  <title>Sổ Đăng Ký Chân Lý Duy Nhất (SSOT Valuation Registry) | StockVN Analytics</title>
  <meta name="description" content="Sổ đăng ký chân lý duy nhất (Single Source of Truth) lưu trữ toàn bộ tham số mô hình định giá DCF, Justified Multiples, Z''-Score, BVPS và Gate trạng thái của hệ thống."/>
  
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet"/>
  <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200" rel="stylesheet"/>
  
  <script src="assets/tailwind.js"></script>
  <script>
    tailwind.config = {{
      darkMode: "class",
      theme: {{
        extend: {{
          colors: {{
            surface: '#10141a',
            'surface-container-lowest': '#0a0e14',
            'surface-container-low': '#181c22',
            'surface-container': '#1c2026',
            'surface-container-high': '#262a31',
            'surface-container-highest': '#31353c',
            'on-surface': '#dfe2eb',
            'on-surface-variant': '#bbcabf',
            primary: '#4edea3',
            secondary: '#7bd0ff',
            error: '#ffb4ab',
            'outline-variant': '#3c4a42'
          }},
          fontFamily: {{
            sans: ['Inter', 'sans-serif'],
            mono: ['JetBrains Mono', 'monospace']
          }}
        }}
      }}
    }};
  </script>
  <style>
    body {{ overscroll-behavior: none; }}
    ::-webkit-scrollbar {{ width: 6px; height: 6px; }}
    ::-webkit-scrollbar-thumb {{ background: #31353c; border-radius: 3px; }}
  </style>
</head>

<body class="bg-surface font-sans text-on-surface antialiased">
  <div class="pl-56">
    <!-- TOP HEADER -->
    <header class="fixed top-0 left-56 right-0 h-14 bg-surface-container-lowest z-40 shadow-[0_1px_8px_rgba(0,0,0,0.4)] flex items-center justify-between px-6">
      <div class="flex items-center gap-4">
        <div class="flex items-center gap-2">
          <span class="material-symbols-outlined text-primary text-xl">verified_user</span>
          <span class="font-bold text-sm tracking-tight">StockVN Analytics</span>
          <span class="text-[10px] px-2 py-0.5 bg-primary/10 text-primary rounded font-mono font-semibold">SSOT VALUATION REGISTRY</span>
        </div>
      </div>
      <div class="flex items-center gap-3 text-xs">
        <a href="data/valuation_registry.csv" download class="px-3 py-1.5 bg-surface-container-high hover:bg-surface-container-highest text-primary border border-primary/30 rounded font-mono font-semibold flex items-center gap-1.5 transition-colors">
          <span class="material-symbols-outlined text-sm">download</span>
          Tải File Gốc valuation_registry.csv
        </a>
      </div>
    </header>

    <!-- MAIN BODY -->
    <main class="pt-20 p-6 flex flex-col gap-6 max-w-7xl mx-auto">
      
      <!-- HERO BANNER -->
      <div class="bg-surface-container-low p-6 rounded shadow-md border border-outline-variant/30 flex flex-col gap-4">
        <div class="flex items-center justify-between flex-wrap gap-4">
          <div>
            <div class="flex items-center gap-2 mb-2">
              <span class="text-xs px-2 py-0.5 bg-primary/10 text-primary rounded font-mono font-bold">SINGLE SOURCE OF TRUTH (SSOT)</span>
              <span class="text-xs text-on-surface-variant font-mono">Phiên bản: v2.2-institutional · Chốt kiểm toán: 30/10/2026</span>
            </div>
            <h1 class="text-2xl font-bold tracking-tight text-on-surface">Sổ Đăng Ký Chân Lý Duy Nhất & Kiểm Định Mô Hình Định Giá</h1>
            <p class="text-xs text-on-surface-variant mt-2 max-w-3xl leading-relaxed">
              Toàn bộ định giá nội tại (FV), Biên an toàn (MOS), Z''-Score, BVPS và tín hiệu đầu tư của hệ thống đều bắt buộc đối soát 100% với file SSOT này. Cấm ước tính tùy tiện; mọi giá trị hiển thị trên Portal đều truy vết trực tiếp từ đây.
            </p>
          </div>

          <!-- ACTION BUTTONS -->
          <div class="flex items-center gap-2 flex-wrap">
            <a href="data/valuation_registry.csv" download class="px-3 py-2 bg-primary text-surface rounded text-xs font-bold font-mono flex items-center gap-1.5 hover:bg-primary/90 transition-colors">
              <span class="material-symbols-outlined text-base">download</span>
              Tải valuation_registry.csv
            </a>
            <a href="data/pharma_registry.csv" download class="px-3 py-2 bg-surface-container-high text-secondary border border-secondary/30 rounded text-xs font-bold font-mono flex items-center gap-1.5 hover:bg-surface-container-highest transition-colors">
              <span class="material-symbols-outlined text-base">download</span>
              Tải pharma_registry.csv
            </a>
          </div>
        </div>

        <!-- 4 INVARIANT PRINCIPLES -->
        <div class="grid grid-cols-1 md:grid-cols-4 gap-3 pt-3 border-t border-outline-variant/20">
          <div class="bg-surface-container p-3 rounded border border-outline-variant/30">
            <span class="text-[10px] text-primary uppercase font-bold block">1. NCI KHẤU TRỪ VỐN CHỦ</span>
            <span class="text-xs text-on-surface-variant mt-1 block">BVPS = (Equity - NCI) / Shares. Cấm dùng tổng VCSH gộp cổ đông thiểu số.</span>
          </div>
          <div class="bg-surface-container p-3 rounded border border-outline-variant/30">
            <span class="text-[10px] text-primary uppercase font-bold block">2. CÔNG THỨC MOS CHUẨN</span>
            <span class="text-xs text-on-surface-variant mt-1 block">MOS = (FV - Price) / FV. Biên an toàn tính trên giá trị nội tại, không tính trên thị giá.</span>
          </div>
          <div class="bg-surface-container p-3 rounded border border-outline-variant/30">
            <span class="text-[10px] text-primary uppercase font-bold block">3. TÍNH LẠI Z''-SCORE 4 BIẾN</span>
            <span class="text-xs text-on-surface-variant mt-1 block">Z'' = 6.56*X1 + 3.26*X2 + 6.72*X3 + 1.05*X4. Không áp dụng Z'' cho Ngân hàng.</span>
          </div>
          <div class="bg-surface-container p-3 rounded border border-outline-variant/30">
            <span class="text-[10px] text-primary uppercase font-bold block">4. BLOCKING FLAGS TÍN HIỆU</span>
            <span class="text-xs text-on-surface-variant mt-1 block">Có flag chặn tín hiệu → Bắt buộc nhãn "CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI".</span>
          </div>
        </div>
      </div>

      <!-- SECTION 1: CORE REGISTRY TABLE (5 CỔ PHIẾU CỐT LÕI) -->
      <div class="bg-surface-container-low rounded shadow-md border border-outline-variant/30 overflow-hidden">
        <div class="p-4 border-b border-outline-variant/30 flex items-center justify-between">
          <div class="flex items-center gap-2">
            <span class="material-symbols-outlined text-primary text-base">verified</span>
            <h2 class="text-sm font-bold text-on-surface">Mô Hình Định Giá Cốt Lõi Chi Tiết (57 Thuộc Tính SSOT) — Chốt Phiên Mới Nhất 30/10/2026</h2>
          </div>
          <span class="text-xs font-mono text-secondary">output/valuation_registry.csv</span>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-left border-collapse">
            <thead>
              <tr class="bg-surface-container text-on-surface-variant text-[10px] uppercase font-mono border-b border-outline-variant/30">
                <th class="px-3 py-3">Mã CP</th>
                <th class="px-3 py-3">Ngày Chốt</th>
                <th class="px-3 py-3 text-right">Thị Giá</th>
                <th class="px-3 py-3 text-right">FV Base</th>
                <th class="px-3 py-3 text-right">FV Bear</th>
                <th class="px-3 py-3 text-right">FV Bull</th>
                <th class="px-3 py-3 text-right">MOS (%)</th>
                <th class="px-3 py-3 text-center">P/E</th>
                <th class="px-3 py-3 text-center">P/B</th>
                <th class="px-3 py-3 text-right">BVPS</th>
                <th class="px-3 py-3 text-right">EPS Core</th>
                <th class="px-3 py-3 text-center">Z''-Score</th>
                <th class="px-3 py-3 text-center">Ke</th>
                <th class="px-3 py-3 text-center">g</th>
                <th class="px-3 py-3">Tín Hiệu SSOT</th>
                <th class="px-3 py-3 text-center">Gate</th>
                <th class="px-3 py-3">Kiểm Toán & Flags</th>
              </tr>
            </thead>
            <tbody>
              {''.join(core_tbody_html)}
            </tbody>
          </table>
        </div>

        <!-- LỊCH SỬ ĐỐI SOÁT QUA CÁC PHIÊN -->
        <div class="p-3 bg-surface-container border-t border-outline-variant/20">
          <details class="text-xs">
            <summary class="cursor-pointer font-mono font-semibold text-secondary hover:underline flex items-center gap-1.5 py-1">
              <span class="material-symbols-outlined text-sm">history</span>
              Xem Lịch Sử Đối Soát Qua Các Phiên ({len(core_all_rows)} bản ghi: 19/10, 23/10, 28/10, 30/10)
            </summary>
            <div class="overflow-x-auto mt-3">
              <table class="w-full text-left border-collapse">
                <thead>
                  <tr class="bg-surface-container-high text-on-surface-variant text-[10px] uppercase font-mono border-b border-outline-variant/30">
                    <th class="px-3 py-2">Mã CP</th>
                    <th class="px-3 py-2">Ngày Chốt</th>
                    <th class="px-3 py-2 text-right">Thị Giá</th>
                    <th class="px-3 py-2 text-right">FV Base</th>
                    <th class="px-3 py-2 text-right">FV Bear</th>
                    <th class="px-3 py-2 text-right">FV Bull</th>
                    <th class="px-3 py-2 text-right">MOS (%)</th>
                    <th class="px-3 py-2 text-center">P/E</th>
                    <th class="px-3 py-2 text-center">P/B</th>
                    <th class="px-3 py-2 text-right">BVPS</th>
                    <th class="px-3 py-2 text-right">EPS Core</th>
                    <th class="px-3 py-2 text-center">Z''-Score</th>
                    <th class="px-3 py-2 text-center">Ke</th>
                    <th class="px-3 py-2 text-center">g</th>
                    <th class="px-3 py-2">Tín Hiệu SSOT</th>
                    <th class="px-3 py-2 text-center">Gate</th>
                    <th class="px-3 py-2">Kiểm Toán & Flags</th>
                  </tr>
                </thead>
                <tbody>
                  {''.join(history_tbody_html)}
                </tbody>
              </table>
            </div>
          </details>
        </div>
      </div>

      <!-- SECTION 2: PHARMA SSOT REGISTRY (18 MÃ NGÀNH DƯỢC) -->
      <div class="bg-surface-container-low rounded shadow-md border border-outline-variant/30 overflow-hidden">
        <div class="p-4 border-b border-outline-variant/30 flex items-center justify-between">
          <div class="flex items-center gap-2">
            <span class="material-symbols-outlined text-emerald-400 text-base">medication</span>
            <h2 class="text-sm font-bold text-on-surface">Sổ Đăng Ký Định Giá Chuyên Ngành Dược Phẩm (18 Mã)</h2>
          </div>
          <span class="text-xs font-mono text-emerald-400">output/pharma_registry.csv</span>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-left border-collapse">
            <thead>
              <tr class="bg-surface-container text-on-surface-variant text-[10px] uppercase font-mono border-b border-outline-variant/30">
                <th class="px-3 py-3">Mã CP</th>
                <th class="px-3 py-3 text-right">Thị Giá</th>
                <th class="px-3 py-3 text-right">Định Giá Sơ Bộ</th>
                <th class="px-3 py-3 text-right">MOS (%)</th>
                <th class="px-3 py-3 text-center">P/E</th>
                <th class="px-3 py-3 text-center">P/B</th>
                <th class="px-3 py-3 text-right">BVPS</th>
                <th class="px-3 py-3 text-center">ROE (%)</th>
                <th class="px-3 py-3 text-center">Cổ Tức (%)</th>
                <th class="px-3 py-3 text-center">Tiêu Chuẩn GMP</th>
                <th class="px-3 py-3">Trạng Thái Khuyến Nghị</th>
              </tr>
            </thead>
            <tbody>
              {''.join(pharma_tbody_html)}
            </tbody>
          </table>
        </div>
      </div>

      <!-- DISCLAIMER COMPLIANCE UBCKNN -->
      <section id="disclaimer" class="mt-8 p-6 bg-surface-container-lowest border border-outline-variant/30 rounded text-on-surface-variant text-xs">
        <div class="flex flex-col gap-3">
          <div class="flex items-center gap-2 text-primary font-bold uppercase tracking-wider text-sm">
            <span class="material-symbols-outlined text-base">verified_user</span>
            <span>Tuyên Bố Miễn Trừ Trách Nhiệm & Nguyên Tắc Tuân Thủ Pháp Lý (UBCKNN / SSOT)</span>
          </div>
          <p class="leading-relaxed">
            Sổ đối soát chân lý định chế (SSOT) này được tạo tự động từ hệ thống mô hình tài chính định lượng độc lập StockVN Analytics. Mọi số liệu BCTC đã được đối soát kiểm toán (BVPS chuẩn loại trừ NCI, Core EPS bóc tách lợi nhuận đột biến bất thường). Các kết quả định giá và nhãn tín hiệu được xây dựng dựa trên các giả định mô hình tài chính chỉ mang tính chất tham khảo học thuật và nghiên cứu khoa học dữ liệu, không phải là tư vấn hay khuyến nghị mua/bán chứng khoán. Nhà đầu tư tự chịu trách nhiệm độc lập với quyết định phân bổ vốn của mình.
          </p>
          <div class="flex flex-wrap justify-between items-center text-on-surface-variant/70 pt-3 border-t border-outline-variant/30 text-xs font-mono">
            <span>StockVN SSOT Registry &copy; 2026. All rights reserved.</span>
            <span>Dữ liệu thị trường: Phiên 30/10/2026 | BCTC: Quý 2/2026 | SSOT Engine v2.2</span>
          </div>
        </div>
      </section>

    </main>
  </div>
</body>
</html>
"""
    injected_html = portal_layout.inject(html_content, active="ssot", prefix="")
    out_file = os.path.join(REPORT_DIR, "ssot.html")
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(injected_html)
    print(f"-> [SUCCESS] Đã tạo xong {out_file}!")

if __name__ == "__main__":
    build_ssot_page()
