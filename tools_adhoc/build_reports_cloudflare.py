# -*- coding: utf-8 -*-
"""
Script sinh trọn bộ Cổng Thông Tin Báo Cáo Phân Tích Tài Chính (Portal, BĐS, Dược Phẩm)
phục vụ upload trực tiếp lên Cloudflare Pages
Tác giả: Antigravity AI
"""

import os
import sys
import io
import json
import pandas as pd

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

REPORT_DIR = "report"
os.makedirs(REPORT_DIR, exist_ok=True)

# 1. Đọc dữ liệu
bds_df = pd.read_csv('market_data/full_market_ecosystem_comparison.csv')
bds_records = bds_df.to_dict(orient='records')
bds_json = json.dumps(bds_records, ensure_ascii=False)

pharma_df = pd.read_csv('market_data/pharma_ecosystem_comparison.csv')
pharma_records = pharma_df.to_dict(orient='records')
pharma_json = json.dumps(pharma_records, ensure_ascii=False)

print(f"Loaded {len(bds_records)} BDS records and {len(pharma_records)} Pharma records.")

# Tạo headers tối ưu cho Cloudflare Pages
with open(os.path.join(REPORT_DIR, "_headers"), "w", encoding="utf-8") as f:
    f.write("""/*
  X-Frame-Options: SAMEORIGIN
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Cache-Control: public, max-age=3600
""")
print("Created _headers")

# ==============================================================================
# CSS & Nav Dùng Chung
# ==============================================================================
common_css = """
        :root {
            /* Light Institutional Theme */
            --bg-body: #f8fafc;
            --bg-card: #ffffff;
            --bg-card-hover: #f1f5f9;
            --border-card: #e2e8f0;
            --border-glow: rgba(37, 99, 235, 0.12);
            --text-primary: #0f172a;
            --text-secondary: #475569;
            --text-muted: #64748b;
            --color-blue: #1d4ed8;
            --color-indigo: #4338ca;
            --color-emerald: #059669;
            --color-amber: #d97706;
            --color-rose: #dc2626;
            --color-purple: #7e22ce;
            --color-teal: #0d9488;
            --header-bg: rgba(255, 255, 255, 0.94);
            --card-shadow: 0 4px 20px -2px rgba(0, 0, 0, 0.05), 0 2px 6px -1px rgba(0, 0, 0, 0.02);
            --table-head-bg: #f1f5f9;
            --table-hover: #f8fafc;
            --font-sans: 'Plus Jakarta Sans', 'Inter', -apple-system, sans-serif;
            --font-mono: 'JetBrains Mono', monospace;
        }

        [data-theme="dark"] {
            /* Dark Executive Terminal Theme */
            --bg-body: #07090e;
            --bg-card: rgba(18, 24, 38, 0.75);
            --bg-card-hover: rgba(26, 34, 52, 0.85);
            --border-card: rgba(255, 255, 255, 0.08);
            --border-glow: rgba(59, 130, 246, 0.3);
            --text-primary: #f8fafc;
            --text-secondary: #94a3b8;
            --text-muted: #64748b;
            --color-blue: #3b82f6;
            --color-indigo: #6366f1;
            --color-emerald: #10b981;
            --color-amber: #f59e0b;
            --color-rose: #ef4444;
            --color-purple: #a855f7;
            --color-teal: #14b8a6;
            --header-bg: rgba(11, 15, 25, 0.94);
            --card-shadow: 0 10px 30px -10px rgba(0, 0, 0, 0.5), 0 0 1px 1px rgba(255, 255, 255, 0.05);
            --table-head-bg: rgba(255, 255, 255, 0.03);
            --table-hover: rgba(255, 255, 255, 0.02);
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        body {
            font-family: var(--font-sans);
            background-color: var(--bg-body);
            color: var(--text-primary);
            line-height: 1.6;
            font-size: 14.5px;
            overflow-x: hidden;
            transition: background-color 0.25s ease, color 0.25s ease;
        }

        /* Top Navigation Bar */
        .portal-nav-bar {
            display: flex;
            align-items: center;
            justify-content: space-between;
            background: var(--header-bg);
            border-bottom: 1px solid var(--border-card);
            padding: 0.65rem 2rem;
            position: sticky;
            top: 0;
            z-index: 1000;
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
        }
        .portal-nav-brand {
            display: flex;
            align-items: center;
        }
        .portal-nav-logo {
            display: flex;
            align-items: center;
            gap: 0.65rem;
            text-decoration: none;
            color: var(--text-primary);
        }
        .portal-badge-vn {
            background: linear-gradient(135deg, #1d4ed8 0%, #4338ca 100%);
            color: #ffffff;
            font-weight: 800;
            font-size: 0.75rem;
            padding: 0.25rem 0.55rem;
            border-radius: 6px;
            letter-spacing: 0.05em;
        }
        .portal-title-text {
            font-weight: 800;
            font-size: 0.88rem;
            letter-spacing: -0.01em;
            color: var(--text-primary);
        }
        .portal-nav-links {
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }
        .portal-nav-item {
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            padding: 0.4rem 0.85rem;
            border-radius: 8px;
            font-size: 0.82rem;
            font-weight: 600;
            text-decoration: none;
            color: var(--text-secondary);
            transition: all 0.2s ease;
        }
        .portal-nav-item:hover {
            color: var(--color-blue);
            background: var(--bg-card-hover);
        }
        .portal-nav-item.active {
            color: var(--color-blue);
            background: rgba(29, 78, 216, 0.08);
            border: 1px solid rgba(29, 78, 216, 0.2);
            font-weight: 700;
        }
        .portal-nav-item i {
            width: 15px;
            height: 15px;
        }
        .portal-nav-actions {
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }
        .btn-action {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            padding: 0.45rem 0.9rem;
            border-radius: 8px;
            font-size: 0.82rem;
            font-weight: 600;
            cursor: pointer;
            border: 1px solid var(--border-card);
            background: var(--bg-card);
            color: var(--text-primary);
            box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
            transition: all 0.2s ease;
        }
        .btn-action:hover {
            background: var(--bg-card-hover);
            border-color: rgba(100, 116, 139, 0.3);
        }
        .btn-theme-toggle {
            font-family: var(--font-mono);
            font-size: 0.78rem;
        }

        .container {
            max-width: 1440px;
            margin: 0 auto;
            padding: 1.5rem 2rem 4rem 2rem;
        }

        /* Ticker Bar */
        .ticker-bar {
            background: var(--bg-card);
            border: 1px solid var(--border-card);
            border-radius: 12px;
            padding: 0.6rem 1.25rem;
            margin-bottom: 1.5rem;
            display: flex;
            align-items: center;
            gap: 1.5rem;
            overflow-x: auto;
            box-shadow: var(--card-shadow);
        }
        .ticker-label {
            font-size: 0.72rem;
            font-weight: 800;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: var(--text-muted);
            white-space: nowrap;
            display: flex;
            align-items: center;
            gap: 0.35rem;
        }
        .ticker-items {
            display: flex;
            align-items: center;
            gap: 1.5rem;
            white-space: nowrap;
        }
        .ticker-item {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            font-size: 0.82rem;
        }
        .ticker-sym {
            font-weight: 700;
            font-family: var(--font-mono);
        }
        .ticker-val {
            font-family: var(--font-mono);
            font-weight: 600;
        }
        .val-up { color: var(--color-emerald); }
        .val-down { color: var(--color-rose); }
        .val-neutral { color: var(--color-amber); }

        /* Rating Stance Banner */
        .rating-bar {
            background: linear-gradient(135deg, rgba(29, 78, 216, 0.07) 0%, rgba(67, 56, 202, 0.07) 100%);
            border: 1px solid rgba(29, 78, 216, 0.2);
            border-radius: 12px;
            padding: 0.85rem 1.25rem;
            margin-bottom: 1.75rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 1rem;
        }
        .rating-bar-left {
            display: flex;
            align-items: center;
            gap: 0.85rem;
        }
        .rating-badge {
            background: var(--color-emerald);
            color: #ffffff;
            font-size: 0.75rem;
            font-weight: 800;
            padding: 0.25rem 0.65rem;
            border-radius: 6px;
            letter-spacing: 0.05em;
        }
        .rating-badge-bds {
            background: var(--color-amber);
            color: #ffffff;
            font-size: 0.75rem;
            font-weight: 800;
            padding: 0.25rem 0.65rem;
            border-radius: 6px;
            letter-spacing: 0.05em;
        }
        .rating-bar-text {
            font-size: 0.88rem;
            font-weight: 700;
            color: var(--text-primary);
        }

        /* Hero Section */
        .hero-banner {
            background: linear-gradient(135deg, #1e3a8a 0%, #1e1b4b 100%);
            border-radius: 16px;
            padding: 2.25rem;
            color: #ffffff;
            margin-bottom: 2rem;
            position: relative;
            overflow: hidden;
            box-shadow: 0 10px 25px -5px rgba(30, 58, 138, 0.25);
        }
        .hero-banner::after {
            content: '';
            position: absolute;
            right: -50px;
            top: -50px;
            width: 320px;
            height: 320px;
            background: radial-gradient(circle, rgba(59, 130, 246, 0.25) 0%, rgba(0,0,0,0) 70%);
            border-radius: 50%;
        }
        .hero-pretitle {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            font-size: 0.75rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #93c5fd;
            margin-bottom: 0.6rem;
        }
        .hero-title {
            font-size: 1.85rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            line-height: 1.25;
            margin-bottom: 0.75rem;
        }
        .hero-subtitle {
            font-size: 0.95rem;
            color: #cbd5e1;
            max-width: 950px;
            line-height: 1.6;
            margin-bottom: 1.75rem;
        }
        .hero-kpis-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 1rem;
            position: relative;
            z-index: 2;
        }
        .hero-kpi-card {
            background: rgba(255, 255, 255, 0.08);
            border: 1px solid rgba(255, 255, 255, 0.15);
            border-radius: 12px;
            padding: 1rem;
            backdrop-filter: blur(8px);
        }
        .hero-kpi-label {
            font-size: 0.72rem;
            color: #94a3b8;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            margin-bottom: 0.25rem;
        }
        .hero-kpi-value {
            font-size: 1.45rem;
            font-weight: 800;
            font-family: var(--font-mono);
            color: #ffffff;
            letter-spacing: -0.02em;
        }
        .hero-kpi-note {
            font-size: 0.75rem;
            color: #6ee7b7;
            font-weight: 600;
            margin-top: 0.2rem;
        }

        /* Section Layout */
        .section-box {
            background: var(--bg-card);
            border: 1px solid var(--border-card);
            border-radius: 16px;
            padding: 1.75rem;
            margin-bottom: 2rem;
            box-shadow: var(--card-shadow);
        }
        .section-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 1.5rem;
            padding-bottom: 0.9rem;
            border-bottom: 1px solid var(--border-card);
            flex-wrap: wrap;
            gap: 1rem;
        }
        .section-title-wrap h2 {
            font-size: 1.25rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            color: var(--text-primary);
            display: flex;
            align-items: center;
            gap: 0.6rem;
        }
        .section-title-wrap p {
            font-size: 0.85rem;
            color: var(--text-secondary);
            margin-top: 0.25rem;
        }

        /* Cards Grid */
        .grid-2 {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(480px, 1fr));
            gap: 1.5rem;
        }
        .grid-3 {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
            gap: 1.25rem;
        }

        /* Chart Card */
        .chart-card {
            background: var(--bg-card);
            border: 1px solid var(--border-card);
            border-radius: 14px;
            padding: 1.25rem;
            box-shadow: var(--card-shadow);
        }
        .chart-card-title {
            font-size: 0.95rem;
            font-weight: 700;
            color: var(--text-primary);
            margin-bottom: 0.25rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }
        .chart-card-desc {
            font-size: 0.78rem;
            color: var(--text-muted);
            margin-bottom: 1rem;
        }
        .chart-box {
            width: 100%;
            height: 380px;
        }

        /* Table Design */
        .table-container {
            width: 100%;
            overflow-x: auto;
            border: 1px solid var(--border-card);
            border-radius: 12px;
            background: var(--bg-card);
        }
        table {
            width: 100%;
            border-collapse: collapse;
            font-size: 0.85rem;
            text-align: left;
        }
        thead {
            background: var(--table-head-bg);
        }
        th {
            padding: 0.85rem 1rem;
            font-weight: 700;
            color: var(--text-secondary);
            text-transform: uppercase;
            font-size: 0.72rem;
            letter-spacing: 0.05em;
            cursor: pointer;
            user-select: none;
            border-bottom: 1px solid var(--border-card);
            white-space: nowrap;
        }
        th:hover {
            color: var(--text-primary);
        }
        td {
            padding: 0.8rem 1rem;
            border-bottom: 1px solid var(--border-card);
            white-space: nowrap;
            color: var(--text-primary);
        }
        tbody tr:hover {
            background: var(--table-hover);
        }
        .sym-badge {
            font-weight: 700;
            font-family: var(--font-mono);
            color: var(--color-blue);
            background: rgba(29, 78, 216, 0.08);
            border: 1px solid rgba(29, 78, 216, 0.15);
            padding: 0.2rem 0.5rem;
            border-radius: 6px;
            display: inline-block;
        }
        .tag-channel {
            font-size: 0.72rem;
            font-weight: 600;
            padding: 0.2rem 0.5rem;
            border-radius: 4px;
            background: rgba(13, 148, 136, 0.1);
            color: var(--color-teal);
            border: 1px solid rgba(13, 148, 136, 0.2);
        }
        .tag-gmp {
            font-size: 0.72rem;
            font-weight: 700;
            font-family: var(--font-mono);
            padding: 0.2rem 0.5rem;
            border-radius: 4px;
            background: rgba(67, 56, 202, 0.1);
            color: var(--color-indigo);
            border: 1px solid rgba(67, 56, 202, 0.2);
        }

        /* Search & Filter Bar */
        .filter-bar {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
            margin-bottom: 1.25rem;
            flex-wrap: wrap;
        }
        .search-box {
            position: relative;
            flex: 1;
            max-width: 320px;
        }
        .search-box input {
            width: 100%;
            background: var(--bg-card-hover);
            border: 1px solid var(--border-card);
            border-radius: 8px;
            padding: 0.6rem 1rem 0.6rem 2.4rem;
            color: var(--text-primary);
            font-size: 0.85rem;
            outline: none;
            transition: all 0.2s;
        }
        .search-box input:focus {
            border-color: var(--color-blue);
            box-shadow: 0 0 0 3px rgba(29, 78, 216, 0.15);
        }
        .search-box i {
            position: absolute;
            left: 0.85rem;
            top: 50%;
            transform: translateY(-50%);
            color: var(--text-muted);
            width: 16px;
            height: 16px;
        }
        .filter-buttons {
            display: flex;
            gap: 0.4rem;
            flex-wrap: wrap;
        }
        .filter-btn {
            padding: 0.4rem 0.85rem;
            border-radius: 8px;
            border: 1px solid var(--border-card);
            background: var(--bg-card);
            font-size: 0.78rem;
            font-weight: 600;
            color: var(--text-secondary);
            cursor: pointer;
            transition: all 0.2s;
        }
        .filter-btn.active {
            background: var(--color-blue);
            border-color: var(--color-blue);
            color: #ffffff;
        }

        /* Insight Box */
        .insight-card {
            background: var(--bg-card-hover);
            border: 1px solid var(--border-card);
            border-radius: 12px;
            padding: 1.25rem;
            margin-bottom: 1rem;
        }
        .insight-card-title {
            font-size: 0.95rem;
            font-weight: 700;
            color: var(--text-primary);
            margin-bottom: 0.5rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }

        /* Footer */
        footer {
            margin-top: 3rem;
            padding-top: 2rem;
            border-top: 1px solid var(--border-card);
            text-align: center;
            color: var(--text-muted);
            font-size: 0.82rem;
        }
        footer a {
            color: var(--color-blue);
            text-decoration: none;
        }

        @media (max-width: 768px) {
            .container {
                padding: 1rem 1rem 3rem 1rem;
            }
            .grid-2 {
                grid-template-columns: 1fr;
            }
            .portal-nav-bar {
                padding: 0.5rem 1rem;
                flex-direction: column;
                gap: 0.5rem;
            }
            .portal-nav-links {
                width: 100%;
                justify-content: center;
                flex-wrap: wrap;
            }
        }
"""

print("Common CSS defined.")
