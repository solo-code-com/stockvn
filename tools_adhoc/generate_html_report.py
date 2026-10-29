# -*- coding: utf-8 -*-
import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import pandas as pd

df = pd.read_csv('market_data/full_market_ecosystem_comparison.csv')
records = df.to_dict(orient='records')
json_data = json.dumps(records, ensure_ascii=False)

html_template = f"""<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Báo Cáo Phân Tích Tài Chính Chiến Lược: Hệ Sinh Thái Bất Động Sản Việt Nam 2026</title>
    <!-- Google Fonts -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
    <!-- ECharts CDN -->
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <!-- Lucide Icons -->
    <script src="https://unpkg.com/lucide@latest"></script>
    <style>
        :root {{
            /* Light Institutional Theme (Mặc định chuẩn ngân hàng đầu tư) */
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
            --header-bg: rgba(255, 255, 255, 0.92);
            --card-shadow: 0 4px 20px -2px rgba(0, 0, 0, 0.05), 0 2px 6px -1px rgba(0, 0, 0, 0.02);
            --table-head-bg: #f1f5f9;
            --table-hover: #f8fafc;
            --font-sans: 'Plus Jakarta Sans', 'Inter', -apple-system, sans-serif;
            --font-mono: 'JetBrains Mono', monospace;
        }}

        [data-theme="dark"] {{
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
            --color-rose: #f43f5e;
            --color-purple: #a855f7;
            --header-bg: rgba(7, 9, 14, 0.88);
            --card-shadow: 0 12px 24px -10px rgba(0, 0, 0, 0.5);
            --table-head-bg: rgba(15, 23, 42, 0.85);
            --table-hover: rgba(255, 255, 255, 0.03);
        }}

        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            transition: background-color 0.25s ease, border-color 0.25s ease, color 0.25s ease;
        }}

        body {{
            background-color: var(--bg-body);
            color: var(--text-primary);
            font-family: var(--font-sans);
            line-height: 1.6;
            overflow-x: hidden;
        }}

        /* Scrollbar */
        ::-webkit-scrollbar {{
            width: 8px;
            height: 8px;
        }}
        ::-webkit-scrollbar-track {{
            background: rgba(0, 0, 0, 0.05);
        }}
        ::-webkit-scrollbar-thumb {{
            background: rgba(100, 116, 139, 0.3);
            border-radius: 4px;
        }}
        ::-webkit-scrollbar-thumb:hover {{
            background: rgba(100, 116, 139, 0.5);
        }}

        /* Header Navigation */
        header {{
            position: sticky;
            top: 0;
            z-index: 100;
            backdrop-filter: blur(20px);
            background: var(--header-bg);
            border-bottom: 1px solid var(--border-card);
            padding: 0.9rem 2rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
            box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.05);
        }}

        .logo-area {{
            display: flex;
            align-items: center;
            gap: 1rem;
        }}

        .logo-badge {{
            width: 44px;
            height: 44px;
            border-radius: 12px;
            background: linear-gradient(135deg, #1d4ed8, #4338ca);
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 800;
            font-size: 1.25rem;
            color: #ffffff;
            box-shadow: 0 4px 14px rgba(29, 78, 216, 0.35);
        }}

        .logo-text h1 {{
            font-size: 1.12rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            color: var(--text-primary);
        }}

        .logo-text p {{
            font-size: 0.75rem;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 0.08em;
            font-weight: 600;
        }}

        .header-meta {{
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }}

        .badge-tag {{
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            padding: 0.35rem 0.75rem;
            border-radius: 9999px;
            font-size: 0.75rem;
            font-weight: 600;
            background: rgba(29, 78, 216, 0.08);
            border: 1px solid rgba(29, 78, 216, 0.2);
            color: var(--color-blue);
        }}

        .btn-action {{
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
        }}

        .btn-action:hover {{
            background: var(--bg-card-hover);
            border-color: rgba(100, 116, 139, 0.3);
            transform: translateY(-1px);
        }}

        /* Theme Toggle Button */
        .btn-theme-toggle {{
            background: linear-gradient(135deg, rgba(29, 78, 216, 0.08), rgba(99, 102, 241, 0.08));
            border: 1px solid var(--border-card);
            color: var(--text-primary);
        }}

        /* Container */
        .container {{
            max-width: 1440px;
            margin: 0 auto;
            padding: 2rem;
        }}

        /* Rating / Strategic Stance Banner */
        .rating-bar {{
            background: linear-gradient(90deg, #1e3a8a 0%, #1e40af 50%, #0f172a 100%);
            color: #ffffff;
            border-radius: 12px;
            padding: 0.75rem 1.5rem;
            margin-bottom: 1.5rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 1rem;
            box-shadow: 0 4px 15px rgba(30, 58, 138, 0.25);
        }}

        .rating-bar-left {{
            display: flex;
            align-items: center;
            gap: 1rem;
        }}

        .rating-badge {{
            background: #f59e0b;
            color: #0f172a;
            font-weight: 800;
            font-size: 0.75rem;
            padding: 0.25rem 0.65rem;
            border-radius: 6px;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }}

        .rating-bar-text {{
            font-size: 0.88rem;
            font-weight: 600;
        }}

        /* Hero Banner */
        .hero-banner {{
            margin-bottom: 2rem;
            padding: 2.25rem;
            border-radius: 16px;
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
            color: #ffffff;
            border: 1px solid rgba(255, 255, 255, 0.1);
            position: relative;
            overflow: hidden;
            box-shadow: 0 10px 25px -5px rgba(15, 23, 42, 0.3);
        }}

        .hero-banner::before {{
            content: '';
            position: absolute;
            top: -50%;
            right: -20%;
            width: 450px;
            height: 450px;
            background: radial-gradient(circle, rgba(59, 130, 246, 0.2), transparent 70%);
            pointer-events: none;
        }}

        .hero-title {{
            font-size: 2.1rem;
            font-weight: 800;
            line-height: 1.25;
            letter-spacing: -0.03em;
            margin-bottom: 0.75rem;
            color: #ffffff;
        }}

        .hero-subtitle {{
            font-size: 1rem;
            color: #cbd5e1;
            max-width: 950px;
            margin-bottom: 1.5rem;
            line-height: 1.6;
        }}

        .hero-stats {{
            display: flex;
            gap: 2.5rem;
            flex-wrap: wrap;
            padding-top: 1.25rem;
            border-top: 1px solid rgba(255, 255, 255, 0.12);
        }}

        .hero-stat-item {{
            display: flex;
            flex-direction: column;
        }}

        .hero-stat-label {{
            font-size: 0.72rem;
            color: #94a3b8;
            text-transform: uppercase;
            font-weight: 700;
            letter-spacing: 0.06em;
            margin-bottom: 0.25rem;
        }}

        .hero-stat-value {{
            font-size: 1.55rem;
            font-weight: 800;
            font-family: var(--font-mono);
            color: #ffffff;
        }}

        /* KPI Grid */
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
            gap: 1.25rem;
            margin-bottom: 2rem;
        }}

        .kpi-card {{
            background: var(--bg-card);
            border: 1px solid var(--border-card);
            border-radius: 14px;
            padding: 1.35rem;
            box-shadow: var(--card-shadow);
            transition: all 0.25s ease;
            position: relative;
            overflow: hidden;
        }}

        .kpi-card:hover {{
            background: var(--bg-card-hover);
            transform: translateY(-2px);
            border-color: rgba(37, 99, 235, 0.3);
        }}

        .kpi-card::before {{
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            width: 4px;
            height: 100%;
            background: var(--card-accent, var(--color-blue));
        }}

        .kpi-header {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.65rem;
        }}

        .kpi-title {{
            font-size: 0.8rem;
            font-weight: 700;
            color: var(--text-secondary);
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }}

        .kpi-icon-wrap {{
            width: 34px;
            height: 34px;
            border-radius: 8px;
            background: rgba(100, 116, 139, 0.08);
            display: flex;
            align-items: center;
            justify-content: center;
            color: var(--card-accent, var(--color-blue));
        }}

        .kpi-value {{
            font-size: 1.8rem;
            font-weight: 800;
            font-family: var(--font-mono);
            letter-spacing: -0.03em;
            margin-bottom: 0.4rem;
            color: var(--text-primary);
        }}

        .kpi-desc {{
            font-size: 0.8rem;
            color: var(--text-muted);
            display: flex;
            align-items: center;
            gap: 0.4rem;
        }}

        .pill-neg {{
            color: var(--color-rose);
            background: rgba(220, 38, 38, 0.1);
            padding: 0.15rem 0.45rem;
            border-radius: 6px;
            font-weight: 700;
            font-family: var(--font-mono);
            font-size: 0.75rem;
        }}

        .pill-pos {{
            color: var(--color-emerald);
            background: rgba(5, 150, 105, 0.1);
            padding: 0.15rem 0.45rem;
            border-radius: 6px;
            font-weight: 700;
            font-family: var(--font-mono);
            font-size: 0.75rem;
        }}

        .pill-neutral {{
            color: var(--color-amber);
            background: rgba(217, 119, 6, 0.1);
            padding: 0.15rem 0.45rem;
            border-radius: 6px;
            font-weight: 700;
            font-family: var(--font-mono);
            font-size: 0.75rem;
        }}

        /* Section Layout */
        .section-box {{
            background: var(--bg-card);
            border: 1px solid var(--border-card);
            border-radius: 16px;
            padding: 1.75rem;
            margin-bottom: 2rem;
            box-shadow: var(--card-shadow);
        }}

        .section-header {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 1.5rem;
            padding-bottom: 0.9rem;
            border-bottom: 1px solid var(--border-card);
            flex-wrap: wrap;
            gap: 1rem;
        }}

        .section-title-wrap h2 {{
            font-size: 1.25rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            color: var(--text-primary);
            display: flex;
            align-items: center;
            gap: 0.6rem;
        }}

        .section-title-wrap p {{
            font-size: 0.85rem;
            color: var(--text-secondary);
            margin-top: 0.25rem;
        }}

        /* Switch Tabs for Charts */
        .chart-tabs {{
            display: flex;
            gap: 0.4rem;
            background: rgba(100, 116, 139, 0.08);
            padding: 0.25rem;
            border-radius: 8px;
            border: 1px solid var(--border-card);
        }}

        .chart-tab-btn {{
            padding: 0.35rem 0.75rem;
            font-size: 0.75rem;
            font-weight: 700;
            border: none;
            background: transparent;
            color: var(--text-secondary);
            cursor: pointer;
            border-radius: 6px;
            transition: all 0.2s;
        }}

        .chart-tab-btn:hover {{
            color: var(--text-primary);
        }}

        .chart-tab-btn.active {{
            background: var(--color-blue);
            color: #ffffff;
            box-shadow: 0 2px 8px rgba(29, 78, 216, 0.3);
        }}

        /* Chart Wrappers */
        .chart-container {{
            width: 100%;
            height: 520px;
        }}

        .grid-2 {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(380px, 1fr));
            gap: 1.5rem;
            width: 100%;
        }}

        .grid-2 > * {{
            min-width: 0;
            overflow: hidden;
        }}

        @media (max-width: 1024px) {{
            .grid-2 {{
                grid-template-columns: 1fr;
            }}
        }}

        /* Interactive Filter Bar for Table */
        .filter-bar {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
            margin-bottom: 1.25rem;
            flex-wrap: wrap;
        }}

        .search-box {{
            position: relative;
            flex: 1;
            max-width: 320px;
        }}

        .search-box input {{
            width: 100%;
            background: var(--bg-card-hover);
            border: 1px solid var(--border-card);
            border-radius: 8px;
            padding: 0.6rem 1rem 0.6rem 2.4rem;
            color: var(--text-primary);
            font-size: 0.85rem;
            outline: none;
            transition: all 0.2s;
        }}

        .search-box input:focus {{
            border-color: var(--color-blue);
            box-shadow: 0 0 0 3px rgba(29, 78, 216, 0.15);
        }}

        .search-box i {{
            position: absolute;
            left: 0.85rem;
            top: 50%;
            transform: translateY(-50%);
            color: var(--text-muted);
            width: 16px;
            height: 16px;
        }}

        .sector-filters {{
            display: flex;
            gap: 0.4rem;
            flex-wrap: wrap;
        }}

        .filter-btn {{
            padding: 0.4rem 0.85rem;
            border-radius: 8px;
            font-size: 0.78rem;
            font-weight: 600;
            border: 1px solid var(--border-card);
            background: var(--bg-card);
            color: var(--text-secondary);
            cursor: pointer;
            transition: all 0.2s;
        }}

        .filter-btn:hover {{
            color: var(--text-primary);
            background: var(--bg-card-hover);
        }}

        .filter-btn.active {{
            background: var(--color-blue);
            color: #ffffff;
            border-color: var(--color-blue);
            box-shadow: 0 2px 8px rgba(29, 78, 216, 0.3);
        }}

        /* Table */
        .table-responsive {{
            overflow-x: auto;
            border-radius: 10px;
            border: 1px solid var(--border-card);
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.85rem;
            text-align: left;
        }}

        thead {{
            background: var(--table-head-bg);
        }}

        th {{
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
        }}

        th:hover {{
            color: var(--text-primary);
        }}

        td {{
            padding: 0.8rem 1rem;
            border-bottom: 1px solid var(--border-card);
            white-space: nowrap;
            color: var(--text-primary);
        }}

        tbody tr:hover {{
            background: var(--table-hover);
        }}

        .sym-badge {{
            font-weight: 700;
            font-family: var(--font-mono);
            color: var(--color-blue);
            background: rgba(29, 78, 216, 0.08);
            border: 1px solid rgba(29, 78, 216, 0.15);
            padding: 0.2rem 0.5rem;
            border-radius: 6px;
            display: inline-block;
        }}

        .val-mono {{
            font-family: var(--font-mono);
            font-weight: 600;
        }}

        /* Insights Cards */
        .insights-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
            gap: 1.25rem;
            margin-top: 1.25rem;
        }}

        .insight-card {{
            background: var(--bg-card-hover);
            border: 1px solid var(--border-card);
            border-radius: 12px;
            padding: 1.25rem;
            position: relative;
            min-width: 0;
            overflow: hidden;
            width: 100%;
        }}

        .insight-card h3 {{
            font-size: 1rem;
            font-weight: 800;
            margin-bottom: 0.6rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
            color: var(--text-primary);
        }}

        .insight-card p {{
            font-size: 0.85rem;
            color: var(--text-secondary);
            line-height: 1.6;
        }}

        .tag-pill {{
            font-size: 0.7rem;
            padding: 0.2rem 0.5rem;
            border-radius: 4px;
            font-weight: 700;
            text-transform: uppercase;
        }}

        /* Table Mini */
        .table-mini {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.78rem;
            margin-top: 0.5rem;
        }}

        .table-mini th {{
            padding: 0.5rem 0.6rem;
            background: var(--table-head-bg);
            border-bottom: 1px solid var(--border-card);
            color: var(--text-secondary);
            font-weight: 700;
            white-space: nowrap;
        }}

        .table-mini td {{
            padding: 0.5rem 0.6rem;
            border-bottom: 1px solid var(--border-card);
            color: var(--text-primary);
            word-break: normal;
            line-height: 1.4;
        }}

        /* Footer */
        footer {{
            border-top: 1px solid var(--border-card);
            padding: 2.5rem 2rem;
            text-align: center;
            color: var(--text-muted);
            font-size: 0.85rem;
            margin-top: 3rem;
            background: var(--bg-card);
        }}

        /* Print styles */
        @media print {{
            header, .filter-bar, .btn-action, .chart-tabs, .rating-bar {{
                display: none !important;
            }}
            body {{
                background: #ffffff !important;
                color: #000000 !important;
            }}
            .section-box, .kpi-card, .hero-banner {{
                background: #ffffff !important;
                color: #000000 !important;
                border: 1px solid #cbd5e1 !important;
                box-shadow: none !important;
            }}
            .hero-title, .hero-subtitle, .hero-stat-value {{
                color: #000000 !important;
            }}
        }}
    </style>
</head>
<body data-theme="light">

    <!-- Header Navigation -->
    <header>
        <div class="logo-area">
            <div class="logo-badge">VN</div>
            <div class="logo-text">
                <h1>VIETNAM REAL ESTATE & AUXILIARY ECOSYSTEM</h1>
                <p>Institutional Financial Research & Advisory</p>
            </div>
        </div>
        <div class="header-meta">
            <span class="badge-tag"><i data-lucide="calendar"></i> Dữ liệu: Tháng 10/2026</span>
            <span class="badge-tag"><i data-lucide="layers"></i> 75 Cổ Phiếu Khảo Sát</span>
            <!-- Theme Toggle Button -->
            <button class="btn-action btn-theme-toggle" id="themeToggleBtn" onclick="toggleTheme()">
                <i data-lucide="moon" id="themeIcon"></i> <span id="themeText">Chế độ Tối</span>
            </button>
            <button class="btn-action" onclick="window.print()"><i data-lucide="printer"></i> In / Xuất PDF</button>
        </div>
    </header>

    <div class="container">

        <!-- Rating / Strategic Stance Banner -->
        <div class="rating-bar">
            <div class="rating-bar-left">
                <span class="rating-badge">KHUYẾN NGHỊ TỔNG THỂ</span>
                <span class="rating-bar-text">PHÂN HÓA PHÒNG THỦ (SELECTIVE DEFENSE) | TRỌNG TÂM: BĐS KHU CÔNG NGHIỆP & SẮT THÉP HRC</span>
            </div>
            <div style="font-size: 0.78rem; opacity: 0.9;">
                Rủi ro hệ thống: <b>TRUNG BÌNH - CAO (Áp lực đáo hạn trái phiếu 2026)</b>
            </div>
        </div>

        <!-- Hero Banner -->
        <div class="hero-banner">
            <h1 class="hero-title">BÁO CÁO TOÀN DIỆN HỆ SINH THÁI BẤT ĐỘNG SẢN VIỆT NAM</h1>
            <p class="hero-subtitle">
                Phân tích định lượng chuỗi giá trị liên thông: Bất Động Sản (Dân Cư & KCN) - Sắt Thép - Xi Măng - Nội Thất 
                và Tác động lan truyền nguồn vốn tín dụng từ Hệ thống Ngân hàng Thương mại.
            </p>
            <div class="hero-stats">
                <div class="hero-stat-item">
                    <span class="hero-stat-label">Tổng Dư Nợ Tín Dụng BĐS</span>
                    <span class="hero-stat-value" style="color: #60a5fa;">5.230.000 Tỷ VNĐ</span>
                </div>
                <div class="hero-stat-item">
                    <span class="hero-stat-label">Tỷ trọng trong Tổng Dư Nợ</span>
                    <span class="hero-stat-value" style="color: #fbbf24;">25,39%</span>
                </div>
                <div class="hero-stat-item">
                    <span class="hero-stat-label">Tài sản đảm bảo bằng BĐS</span>
                    <span class="hero-stat-value" style="color: #f472b6;">71,4%</span>
                </div>
                <div class="hero-stat-item">
                    <span class="hero-stat-label">Drawdown TB BĐS Dân Cư</span>
                    <span class="hero-stat-value" style="color: #f87171;">-46,90%</span>
                </div>
            </div>
        </div>

        <!-- KPI Metric Cards Grid -->
        <div class="kpi-grid">
            <div class="kpi-card" style="--card-accent: var(--color-rose);">
                <div class="kpi-header">
                    <span class="kpi-title">BĐS Dân Cư (Tâm Chấn)</span>
                    <div class="kpi-icon-wrap"><i data-lucide="trending-down"></i></div>
                </div>
                <div class="kpi-value" style="color: var(--color-rose);">-35,06%</div>
                <div class="kpi-desc">
                    <span class="pill-neg">Drawdown -46,9%</span> So với đỉnh 52 tuần
                </div>
            </div>

            <div class="kpi-card" style="--card-accent: var(--color-emerald);">
                <div class="kpi-header">
                    <span class="kpi-title">BĐS Khu Công Nghiệp</span>
                    <div class="kpi-icon-wrap"><i data-lucide="shield-check"></i></div>
                </div>
                <div class="kpi-value" style="color: var(--color-emerald);">Phòng Thủ</div>
                <div class="kpi-desc">
                    <span class="pill-pos">IDC +8,65% (1Y)</span> Dòng tiền FDI ổn định
                </div>
            </div>

            <div class="kpi-card" style="--card-accent: var(--color-amber);">
                <div class="kpi-header">
                    <span class="kpi-title">Xi Măng (Tổn Thương Kép)</span>
                    <div class="kpi-icon-wrap"><i data-lucide="alert-triangle"></i></div>
                </div>
                <div class="kpi-value" style="color: var(--color-amber);">-23,07%</div>
                <div class="kpi-desc">
                    <span class="pill-neg">3Y: -24,75%</span> Dư cung hơn 50 triệu tấn
                </div>
            </div>

            <div class="kpi-card" style="--card-accent: var(--color-blue);">
                <div class="kpi-header">
                    <span class="kpi-title">Sắt Thép (Phân Hóa)</span>
                    <div class="kpi-icon-wrap"><i data-lucide="hammer"></i></div>
                </div>
                <div class="kpi-value" style="color: var(--color-blue);">HPG Dẫn Đầu</div>
                <div class="kpi-desc">
                    <span class="pill-pos">3Y: +19,78%</span> Động lực Dung Quất 2
                </div>
            </div>

            <div class="kpi-card" style="--card-accent: var(--color-indigo);">
                <div class="kpi-header">
                    <span class="kpi-title">Ngân Hàng (Trọng Tài Vốn)</span>
                    <div class="kpi-icon-wrap"><i data-lucide="landmark"></i></div>
                </div>
                <div class="kpi-value" style="color: var(--color-indigo);">+76,92%</div>
                <div class="kpi-desc">
                    <span class="pill-pos">Tăng 3 năm</span> Nợ xấu tiềm ẩn neo cao
                </div>
            </div>
        </div>

        <!-- Section 1: Interactive Sankey Flow Diagram -->
        <div class="section-box">
            <div class="section-header">
                <div class="section-title-wrap">
                    <h2><i data-lucide="git-merge" style="color: var(--color-blue);"></i> BIỂU ĐỒ SANKEY TƯƠNG TÁC: DÒNG TIỀN TÍN DỤNG & RỦI RO NỢ XẤU TOÀN HỆ THỐNG</h2>
                    <p>Mô phỏng trực quan luồng phân bổ 20.600 nghìn tỷ VNĐ tín dụng từ NHNN qua các NHTM, Chủ đầu tư, Người mua nhà và nhánh nợ xấu.</p>
                </div>
            </div>
            <div id="sankeyChart" class="chart-container"></div>
            <div class="insights-grid">
                <div class="insight-card" style="border-left: 4px solid var(--color-blue);">
                    <h3><span class="tag-pill" style="background:var(--color-blue); color:#fff;">Nghịch Lý Lệch Pha</span> Tín Dụng Chủ Đầu Tư vs Người Mua</h3>
                    <p>Tín dụng kinh doanh cho CĐT tăng trưởng nóng gần <strong>+20% - 26%</strong> do ngân hàng buộc phải giải ngân hỗ trợ dự án dở dang. Ngược lại, tín dụng người mua nhà để ở chỉ tăng <strong>+1% - 6%</strong> do mặt bằng giá nhà chung cư neo quá cao (60-120tr/m²) và lãi suất thả nổi 12-15%/năm.</p>
                </div>
                <div class="insight-card" style="border-left: 4px solid var(--color-rose);">
                    <h3><span class="tag-pill" style="background:var(--color-rose); color:#fff;">Cảnh Báo Nợ Xấu</span> Nghẽn Thanh Lý Tài Sản Bảo Đảm</h3>
                    <p>Khoảng <strong>71,4%</strong> tổng tài sản thế chấp tại các ngân hàng là BĐS. Nợ xấu tuyệt đối tăng hai chữ số, trong khi các đợt phát mãi, bán đấu giá dự án BĐS chiết khấu 20-40% vẫn gặp bế tắc thanh khoản do vướng mắc pháp lý và định giá đất mới.</p>
                </div>
            </div>
        </div>

        <!-- Section 2: Comparative Bar & Structure Charts -->
        <div class="grid-2">
            <div class="section-box">
                <div class="section-header">
                    <div class="section-title-wrap">
                        <h2><i data-lucide="bar-chart-3" style="color: var(--color-rose);"></i> SO SÁNH DRAWDOWN 52W VÀ HIỆU SUẤT</h2>
                        <p>Mức sụt giảm trung bình từ đỉnh và hiệu suất theo phân lớp ngành</p>
                    </div>
                </div>
                <div id="barCompareChart" style="width: 100%; height: 380px;"></div>
            </div>

            <!-- Enhanced Structure & Collateral Donut Chart with Title % & Switch Tabs -->
            <div class="section-box">
                <div class="section-header">
                    <div class="section-title-wrap">
                        <h2><i data-lucide="pie-chart" style="color: var(--color-purple);"></i> CƠ CẤU DƯ NỢ & TÀI SẢN BẢO ĐẢM (%)</h2>
                        <p id="structureSubtitle">Tỷ trọng phân bổ 5.230 nghìn tỷ VNĐ tín dụng vào các phân khúc BĐS</p>
                    </div>
                    <div class="chart-tabs">
                        <button id="tabCredit" class="chart-tab-btn active" onclick="switchStructureChart('CREDIT')">Cơ Cấu Dư Nợ BĐS</button>
                        <button id="tabCollateral" class="chart-tab-btn" onclick="switchStructureChart('COLLATERAL')">Tài Sản Bảo Đảm</button>
                    </div>
                </div>
                <div id="donutChart" style="width: 100%; height: 380px;"></div>
            </div>
        </div>

        <!-- Section 2B: Bond Maturity Wall & Financial Health Radar -->
        <div class="grid-2">
            <!-- Bond Maturity Chart -->
            <div class="section-box">
                <div class="section-header">
                    <div class="section-title-wrap">
                        <h2><i data-lucide="calendar-clock" style="color: var(--color-amber);"></i> ÁP LỰC ĐÁO HẠN TRÁI PHIẾU BĐS (2024 - 2027)</h2>
                        <p>Khối lượng trái phiếu doanh nghiệp BĐS đến hạn thanh toán (Nghìn tỷ VNĐ)</p>
                    </div>
                </div>
                <div id="bondMaturityChart" style="width: 100%; height: 380px;"></div>
            </div>

            <!-- Financial Leverage & Health Radar -->
            <div class="section-box">
                <div class="section-header">
                    <div class="section-title-wrap">
                        <h2><i data-lucide="activity" style="color: var(--color-emerald);"></i> RADAR SỨC KHỎE TÀI CHÍNH & ĐÒN BẨY CÁC NHÓM NGÀNH</h2>
                        <p>So sánh tương quan: Đòn bẩy (D/E), Tồn kho/Tổng TS, Biên EBIT, Tiền mặt</p>
                    </div>
                </div>
                <div id="radarHealthChart" style="width: 100%; height: 380px;"></div>
            </div>
        </div>

        <!-- Section 3: Interactive Stock Table -->
        <div class="section-box">
            <div class="section-header">
                <div class="section-title-wrap">
                    <h2><i data-lucide="database" style="color: var(--color-emerald);"></i> BẢNG DỮ LIỆU ĐỊNH LƯỢNG 75 CỔ PHIẾU HỆ SINH THÁI</h2>
                    <p>Tra cứu nhanh giá đóng cửa, mức sụt giảm từ đỉnh 52 tuần và biến động 1M, 1Y, 3Y (Cập nhật ngày 16/10/2026)</p>
                </div>
            </div>

            <div class="filter-bar">
                <div class="search-box">
                    <i data-lucide="search"></i>
                    <input type="text" id="searchInput" placeholder="Tìm theo mã CK (VHM, NVL, HPG, VCB...)" onkeyup="filterTable()">
                </div>
                <div class="sector-filters">
                    <button class="filter-btn active" onclick="setSectorFilter('ALL', this)">Tất cả (75)</button>
                    <button class="filter-btn" onclick="setSectorFilter('BẤT ĐỘNG SẢN DÂN CƯ', this)">BĐS Dân Cư (25)</button>
                    <button class="filter-btn" onclick="setSectorFilter('BẤT ĐỘNG SẢN KHU CÔNG NGHIỆP', this)">BĐS KCN (6)</button>
                    <button class="filter-btn" onclick="setSectorFilter('SẮT THÉP & KIM LOẠI', this)">Sắt Thép (11)</button>
                    <button class="filter-btn" onclick="setSectorFilter('XI MĂNG & VẬT LIỆU THÔ', this)">Xi Măng (9)</button>
                    <button class="filter-btn" onclick="setSectorFilter('NỘI THẤT & GỖ HOÀN THIỆN', this)">Nội Thất (7)</button>
                    <button class="filter-btn" onclick="setSectorFilter('NGÂN HÀNG THƯƠNG MẠI', this)">Ngân Hàng (15)</button>
                </div>
            </div>

            <div class="table-responsive">
                <table id="stockTable">
                    <thead>
                        <tr>
                            <th onclick="sortTable(0)">Phân Loại</th>
                            <th onclick="sortTable(1)">Mã CK</th>
                            <th onclick="sortTable(2)">Giá Đóng Cửa (VNĐ)</th>
                            <th onclick="sortTable(3)">Khối Lượng Khớp</th>
                            <th onclick="sortTable(4)">Đỉnh 52W</th>
                            <th onclick="sortTable(5)">Đáy 52W</th>
                            <th onclick="sortTable(6)">% Sụt Giảm 52W</th>
                            <th onclick="sortTable(7)">% 1 Tháng</th>
                            <th onclick="sortTable(8)">% 1 Năm</th>
                            <th onclick="sortTable(9)">% 3 Năm</th>
                        </tr>
                    </thead>
                    <tbody id="tableBody">
                        <!-- Populated by JavaScript -->
                    </tbody>
                </table>
            </div>
        </div>

        <!-- Section 3B: Watchlist Matrix (Top Risk vs Top Defensive) -->
        <div class="grid-2">
            <div class="insight-card" style="border-left: 4px solid var(--color-rose);">
                <h3 style="color:var(--color-rose);"><i data-lucide="alert-triangle"></i> TOP 5 DOANH NGHIỆP RỦI RO ĐÒN BẨY & NGHẼN TỒN KHO</h3>
                <p style="margin-bottom:0.75rem;">Các doanh nghiệp chịu áp lực đáo hạn trái phiếu lớn, đòn bẩy D/E > 2.0x hoặc hàng tồn kho dở dang chiếm trên 60% tổng tài sản:</p>
                <div style="overflow-x: auto; width: 100%; -webkit-overflow-scrolling: touch;">
                    <table class="table-mini">
                        <thead>
                            <tr>
                                <th>Mã CK</th>
                                <th>Lĩnh Vực</th>
                                <th>Drawdown 52W</th>
                                <th>Rủi Ro Trọng Yếu</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td><span class="sym-badge" style="color:var(--color-rose); background:rgba(220,38,38,0.1)">NVL</span></td>
                                <td>BĐS Dân Cư</td>
                                <td class="val-mono pill-neg">-45,08%</td>
                                <td>Áp lực dòng tiền trả nợ TP, dự án kẹt pháp lý tính giá đất</td>
                            </tr>
                            <tr>
                                <td><span class="sym-badge" style="color:var(--color-rose); background:rgba(220,38,38,0.1)">DIG</span></td>
                                <td>BĐS Đô Thị</td>
                                <td class="val-mono pill-neg">-59,75%</td>
                                <td>Chi phí tài chính cao, tiến độ dự án Long Tân chậm</td>
                            </tr>
                            <tr>
                                <td><span class="sym-badge" style="color:var(--color-rose); background:rgba(220,38,38,0.1)">PDR</span></td>
                                <td>BĐS Dân Cư</td>
                                <td class="val-mono pill-neg">-58,52%</td>
                                <td>Pha loãng cổ phiếu trả nợ, thanh khoản bán lẻ sơ cấp chậm</td>
                            </tr>
                            <tr>
                                <td><span class="sym-badge" style="color:var(--color-rose); background:rgba(220,38,38,0.1)">BCC</span></td>
                                <td>Xi Măng</td>
                                <td class="val-mono pill-neg">-36,47%</td>
                                <td>Lỗ gộp kéo dài, gánh nặng khấu hao & lãi vay dây chuyền</td>
                            </tr>
                            <tr>
                                <td><span class="sym-badge" style="color:var(--color-rose); background:rgba(220,38,38,0.1)">DRH</span></td>
                                <td>BĐS & Đầu Tư</td>
                                <td class="val-mono pill-neg">-69,16%</td>
                                <td>Mất khả năng sinh lời, thanh khoản thị giá đóng băng</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>

            <div class="insight-card" style="border-left: 4px solid var(--color-emerald);">
                <h3 style="color:var(--color-emerald);"><i data-lucide="shield-check"></i> TOP 5 DOANH NGHIỆP PHÒNG THỦ VÀ DÒNG TIỀN MẠNH</h3>
                <p style="margin-bottom:0.75rem;">Các doanh nghiệp có tỷ lệ vay nợ thấp, quỹ tiền mặt dồi dào, biên lợi nhuận ổn định và hưởng lợi từ dòng vốn FDI hoặc đầu tư công:</p>
                <div style="overflow-x: auto; width: 100%; -webkit-overflow-scrolling: touch;">
                    <table class="table-mini">
                        <thead>
                            <tr>
                                <th>Mã CK</th>
                                <th>Lĩnh Vực</th>
                                <th>Hiệu Suất 3Y</th>
                                <th>Lợi Thế Cốt Lõi</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td><span class="sym-badge" style="color:var(--color-emerald); background:rgba(5,150,105,0.1)">IDC</span></td>
                                <td>BĐS KCN</td>
                                <td class="val-mono pill-pos">+1,06% (1Y: +8,6%)</td>
                                <td>Quỹ đất cho thuê lớn, tiền mặt dồi dào, cổ tức tiền 30-40%</td>
                            </tr>
                            <tr>
                                <td><span class="sym-badge" style="color:var(--color-emerald); background:rgba(5,150,105,0.1)">HPG</span></td>
                                <td>Sắt Thép</td>
                                <td class="val-mono pill-pos">+19,78%</td>
                                <td>Dung Quất 2 bứt phá HRC, hưởng lợi tối đa từ giải ngân đầu tư công</td>
                            </tr>
                            <tr>
                                <td><span class="sym-badge" style="color:var(--color-emerald); background:rgba(5,150,105,0.1)">VCB</span></td>
                                <td>Ngân Hàng</td>
                                <td class="val-mono pill-pos">+0,46%</td>
                                <td>Chất lượng tài sản số 1, tỷ lệ bao phủ nợ xấu (LLR) > 200%</td>
                            </tr>
                            <tr>
                                <td><span class="sym-badge" style="color:var(--color-emerald); background:rgba(5,150,105,0.1)">VHM</span></td>
                                <td>BĐS Dân Cư</td>
                                <td class="val-mono pill-pos">+166,43%</td>
                                <td>Năng lực bán buôn (bulk sales) đối tác ngoại, dòng tiền mặt vượt trội</td>
                            </tr>
                            <tr>
                                <td><span class="sym-badge" style="color:var(--color-emerald); background:rgba(5,150,105,0.1)">ACG</span></td>
                                <td>Gỗ Nội Thất</td>
                                <td class="val-mono pill-neutral">-13,83%</td>
                                <td>Biên gộp >25%, thị phần số 1 ván gỗ CN, cơ cấu tài chính lành mạnh</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        </div>

        <!-- Section 4: Strategic Recommendations & Scenarios -->
        <div class="section-box" style="margin-top: 1.5rem;">
            <div class="section-header">
                <div class="section-title-wrap">
                    <h2><i data-lucide="compass" style="color: var(--color-amber);"></i> KỊCH BẢN THỊ TRƯỜNG & KHUYẾN NGHỊ ĐẦU TƯ 2026 - 2027</h2>
                    <p>Định hướng phân bổ vốn và chiến lược hành động cho các định chế tài chính</p>
                </div>
            </div>

            <div class="insights-grid">
                <div class="insight-card" style="border-top: 3px solid var(--color-emerald);">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.5rem;">
                        <h3 style="color:var(--color-emerald);"><i data-lucide="check-circle"></i> KỊCH BẢN CƠ SỞ (60%)</h3>
                        <span class="tag-pill" style="background:rgba(5,150,105,0.15); color:var(--color-emerald);">Phục hồi hình chữ U</span>
                    </div>
                    <p>Pháp lý dự án tốt dần được tháo gỡ tại các thành phố lớn. Phân khúc nhà ở thực mở bán từng bước. BĐS Dân cư tạo đáy trung hạn và hồi phục 20-30% ở các mã lành mạnh (VHM, KDH). HPG bứt phá lợi nhuận nhờ Dung Quất 2. Ngân hàng kiểm soát nợ xấu dưới 3%.</p>
                </div>

                <div class="insight-card" style="border-top: 3px solid var(--color-rose);">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.5rem;">
                        <h3 style="color:var(--color-rose);"><i data-lucide="alert-octagon"></i> KỊCH BẢN CĂNG THẲNG (25%)</h3>
                        <span class="tag-pill" style="background:rgba(220,38,38,0.15); color:var(--color-rose);">Nợ Xấu Lan Rộng</span>
                    </div>
                    <p>Vướng mắc bảng giá đất theo Luật mới kéo dài; áp lực đáo hạn trái phiếu BĐS tăng nhiệt; các CĐT yếu kém buộc phải bán tháo tài sản chiết khấu 40-50% cho khối ngoại. Nợ xấu ngân hàng vượt 4%, chi phí trích lập dự phòng bào mòn lợi nhuận. Ngành xi măng đóng lò hàng loạt.</p>
                </div>

                <div class="insight-card" style="border-top: 3px solid var(--color-blue);">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.5rem;">
                        <h3 style="color:var(--color-blue);"><i data-lucide="zap"></i> KHUYẾN NGHỊ DANH MỤC</h3>
                        <span class="tag-pill" style="background:rgba(29,78,216,0.15); color:var(--color-blue);">Asset Allocation</span>
                    </div>
                    <p>
                        • <strong>TĂNG TỶ TRỌNG</strong>: BĐS Khu công nghiệp (IDC, BCM, LHG), Thép đầu ngành (HPG), Ngân hàng an toàn (VCB, ACB, CTG).<br>
                        • <strong>TÍCH LŨY DẦN</strong>: VHM, KDH (CĐT quỹ đất sạch, nợ thấp).<br>
                        • <strong>TRÁNH XA / HẠ TỶ TRỌNG</strong>: NVL, DIG, PDR, CEO (Đòn bẩy trái phiếu cao, hàng tồn kho tắc nghẽn), Xi măng thua lỗ (BCC, HT1).
                    </p>
                </div>
            </div>
        </div>

        <!-- Section 5: Real-world Corporate Case Studies (Novaland, Meyland & Headcount Rationalization) -->
        <div class="section-box" style="margin-top: 1.5rem;">
            <div class="section-header">
                <div class="section-title-wrap">
                    <h2><i data-lucide="briefcase" style="color: var(--color-blue);"></i> CASE STUDY THỰC CHIẾN: NOVALAND & MEYLAND - TÁC ĐỘNG BỘ MÁY & DÒNG TIỀN NHÂN SỰ</h2>
                    <p>Phân tích thực tế dòng tiền doanh nghiệp, rủi ro tái cấu trúc và bản chất việc cắt giảm chi phí lương 30 - 50%</p>
                </div>
            </div>

            <div class="insights-grid">
                <!-- Novaland Card -->
                <div class="insight-card" style="border-left: 4px solid var(--color-rose);">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.6rem;">
                        <h3 style="color:var(--color-rose);"><i data-lucide="building-2"></i> NOVALAND (HOSE: NVL)</h3>
                        <span class="tag-pill" style="background:rgba(220,38,38,0.15); color:var(--color-rose);">Tồn kho 61% Tổng TS</span>
                    </div>
                    <p style="font-size:0.83rem; line-height:1.6;">
                        • <strong>Tài sản kẹt thanh khoản</strong>: Tổng tài sản 258.658 tỷ đồng, trong đó Hàng tồn kho đạt <strong>157.712 tỷ đồng (60,97%)</strong> và Phải thu đạt 45.006 tỷ đồng. Gần 78,4% tài sản bị đóng băng tại Aqua City, NovaWorld Phan Thiet, NovaWorld Ho Tram.<br>
                        • <strong>Áp lực nợ vay</strong>: Nợ phải trả 193.420 tỷ (D/E = <strong>2,96x</strong>), Nợ vay tài chính 72.910 tỷ, Chi phí lãi vay cộng dồn chưa trả 19.952 tỷ.<br>
                        • <strong>Cảnh báo kiểm toán Moore AISC</strong>: Dòng tiền thuần kinh doanh (CFO) âm, tồn tại yếu tố không chắc chắn trọng yếu về <em>khả năng hoạt động liên tục</em>.
                    </p>
                </div>

                <!-- Meyland Card -->
                <div class="insight-card" style="border-left: 4px solid var(--color-blue);">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.6rem;">
                        <h3 style="color:var(--color-blue);"><i data-lucide="landmark"></i> MEYLAND (TÂN Á ĐẠI THÀNH)</h3>
                        <span class="tag-pill" style="background:rgba(29,78,216,0.15); color:var(--color-blue);">Hậu thuẫn Công nghiệp</span>
                    </div>
                    <p style="font-size:0.83rem; line-height:1.6;">
                        • <strong>Lá chắn dòng tiền</strong>: Được hậu thuẫn bởi mảng sản xuất thiết bị ngành nước số 1 Việt Nam của Tân Á Đại Thành. Dòng tiền công nghiệp có lãi thực giúp Meyland giảm thiểu nguy cơ đứt gãy thanh khoản so với các CĐT thuần túy.<br>
                        • <strong>Thách thức dự án trọng điểm</strong>: Dự án <em>Meyhomes Capital Phú Quốc (~266 - 300 ha)</em> chịu ảnh hưởng từ thanh khoản thứ cấp thị trường đảo.<br>
                        • <strong>Kiểm soát dòng tiền</strong>: Ngân hàng tài trợ (VCB, MBB...) kiểm soát chặt chẽ từng khế ước giải ngân cho nhà thầu; gánh nặng chi phí hỗ trợ lãi suất (HTLS 0%) bước vào kỳ đáo hạn.
                    </p>
                </div>

                <!-- Salary & Headcount Card -->
                <div class="insight-card" style="border-left: 4px solid var(--color-amber);">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.6rem;">
                        <h3 style="color:var(--color-amber);"><i data-lucide="user-minus"></i> CẮT GIẢM LƯƠNG 30 - 50%</h3>
                        <span class="tag-pill" style="background:rgba(217,119,6,0.15); color:var(--color-amber);">Toán học Dòng tiền</span>
                    </div>
                    <p style="font-size:0.83rem; line-height:1.6;">
                        • <strong>Thứ tự ưu tiên dòng tiền</strong>: Khi CFO âm, CĐT ưu tiên: (1) Trả nợ ngân hàng tránh nợ xấu ➔ (2) Trả nhà thầu xây dựng ➔ (3) Nộp thuế. <strong>Chi phí SG&A (lương, thưởng, hoa hồng) bắt buộc bị cắt giảm đầu tiên</strong>.<br>
                        • <strong>Phân hóa vị trí nhân sự</strong>:<br>
                        - <em>Khối Kinh doanh / Marketing (Front-Office)</em>: Hoa hồng sụt 90%, lương cứng giảm 20-40% ➔ Tổng thu nhập thực tế giảm <strong>40% - 65%</strong>.<br>
                        - <em>Khối Tài chính - Kế toán (Back-Office Lõi)</em>: Vị trí được bảo vệ cao nhất vì doanh nghiệp bắt buộc cần nhân sự kiểm soát dòng tiền tuần (13-week cash forecasting), đảo nợ ngân hàng và quyết toán công trình.
                    </p>
                </div>
            </div>
        </div>

    </div>

    <!-- Footer -->
    <footer>
        <p>Báo cáo Phân Tích Tài Chính Chiến Lược © 2026 - Dự Án Phân Tích Thị Trường Chứng Khoán Việt Nam (StockVN Analytics).</p>
        <p style="font-size: 0.75rem; margin-top: 0.4rem; color: var(--text-muted);">Dữ liệu tổng hợp từ BCTC đã kiểm toán, Bản cáo bạch UBCKNN (SSC) và Dữ liệu giao dịch khớp lệnh sàn HOSE/HNX/UPCOM.</p>
    </footer>

    <!-- Script Data & Logic -->
    <script>
        // Lucide Icons
        lucide.createIcons();

        // Theme Switcher Logic
        let currentTheme = 'light';
        function toggleTheme() {{
            const body = document.body;
            const themeText = document.getElementById('themeText');
            const themeIcon = document.getElementById('themeIcon');

            if (currentTheme === 'light') {{
                currentTheme = 'dark';
                body.setAttribute('data-theme', 'dark');
                themeText.innerText = 'Chế độ Sáng';
                themeIcon.setAttribute('data-lucide', 'sun');
            }} else {{
                currentTheme = 'light';
                body.setAttribute('data-theme', 'light');
                themeText.innerText = 'Chế độ Tối';
                themeIcon.setAttribute('data-lucide', 'moon');
            }}
            lucide.createIcons();
            updateAllChartsTheme();
        }}

        // Raw Stock Data
        const stockData = {json_data};
        let currentSector = 'ALL';

        // 1. Render Table
        function renderTable(data) {{
            const tbody = document.getElementById('tableBody');
            tbody.innerHTML = '';
            
            data.forEach(item => {{
                const tr = document.createElement('tr');
                const dd = item['% Sụt giảm từ Đỉnh 52W'];
                const m1 = item['% Thay đổi 1 Tháng'];
                const y1 = item['% Thay đổi 1 Năm'];
                const y3 = item['% Thay đổi 3 Năm'];

                const ddClass = dd <= -40 ? 'pill-neg' : (dd <= -20 ? 'pill-neutral' : 'pill-pos');
                const m1Class = m1 < 0 ? 'color: var(--color-rose);' : 'color: var(--color-emerald);';
                const y1Class = y1 < 0 ? 'color: var(--color-rose);' : 'color: var(--color-emerald);';
                const y3Class = y3 < 0 ? 'color: var(--color-rose);' : 'color: var(--color-emerald);';

                tr.innerHTML = `
                    <td style="color: var(--text-secondary); font-size: 0.8rem;">${{item['Phân loại']}}</td>
                    <td><span class="sym-badge">${{item['Mã CK']}}</span></td>
                    <td class="val-mono">${{Number(item['Giá đóng cửa (VNĐ)']).toLocaleString('vi-VN', {{minimumFractionDigits: 2}})}}</td>
                    <td class="val-mono" style="color: var(--text-muted);">${{Number(item['Khối lượng phiên']).toLocaleString('vi-VN')}}</td>
                    <td class="val-mono">${{Number(item['Đỉnh 52W']).toFixed(2)}}</td>
                    <td class="val-mono">${{Number(item['Đáy 52W']).toFixed(2)}}</td>
                    <td><span class="${{ddClass}}">${{dd.toFixed(2)}}%</span></td>
                    <td class="val-mono" style="${{m1Class}}">${{m1 > 0 ? '+' : ''}}${{m1.toFixed(2)}}%</td>
                    <td class="val-mono" style="${{y1Class}}">${{y1 > 0 ? '+' : ''}}${{y1.toFixed(2)}}%</td>
                    <td class="val-mono" style="${{y3Class}}">${{y3 > 0 ? '+' : ''}}${{y3.toFixed(2)}}%</td>
                `;
                tbody.appendChild(tr);
            }});
        }}

        function filterTable() {{
            const query = document.getElementById('searchInput').value.trim().toUpperCase();
            let filtered = stockData.filter(item => {{
                const matchSym = item['Mã CK'].toUpperCase().includes(query);
                const matchSec = (currentSector === 'ALL') || (item['Phân loại'] === currentSector);
                return matchSym && matchSec;
            }});
            renderTable(filtered);
        }}

        function setSectorFilter(sec, btn) {{
            currentSector = sec;
            document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            filterTable();
        }}

        let sortDirections = {{}};
        function sortTable(colIndex) {{
            const keyMap = [
                'Phân loại', 'Mã CK', 'Giá đóng cửa (VNĐ)', 'Khối lượng phiên',
                'Đỉnh 52W', 'Đáy 52W', '% Sụt giảm từ Đỉnh 52W',
                '% Thay đổi 1 Tháng', '% Thay đổi 1 Năm', '% Thay đổi 3 Năm'
            ];
            const key = keyMap[colIndex];
            sortDirections[key] = !sortDirections[key];
            const dir = sortDirections[key] ? 1 : -1;

            stockData.sort((a, b) => {{
                let vA = a[key];
                let vB = b[key];
                if (typeof vA === 'string') return vA.localeCompare(vB) * dir;
                return (vA - vB) * dir;
            }});

            filterTable();
        }}

        renderTable(stockData);

        // Chart Initialization helpers
        let sankeyChart, barChart, donutChart, bondChart, radarChart;

        function getChartThemeColors() {{
            const isDark = (currentTheme === 'dark');
            return {{
                text: isDark ? '#cbd5e1' : '#334155',
                subtext: isDark ? '#94a3b8' : '#64748b',
                splitLine: isDark ? 'rgba(255,255,255,0.06)' : 'rgba(0,0,0,0.06)',
                radarLine: isDark ? 'rgba(255,255,255,0.1)' : 'rgba(0,0,0,0.08)',
                radarArea: isDark ? ['rgba(255,255,255,0.02)', 'rgba(255,255,255,0.05)'] : ['rgba(0,0,0,0.01)', 'rgba(0,0,0,0.03)']
            }};
        }}

        // 2. Render Sankey Chart
        function initSankey() {{
            const dom = document.getElementById('sankeyChart');
            if (sankeyChart) sankeyChart.dispose();
            sankeyChart = echarts.init(dom);
            const tc = getChartThemeColors();
            
            sankeyChart.setOption({{
                backgroundColor: 'transparent',
                tooltip: {{
                    trigger: 'item',
                    triggerOn: 'mousemove',
                    formatter: function (params) {{
                        if (params.dataType === 'edge') {{
                            return `<b>${{params.data.source}}</b> → <b>${{params.data.target}}</b><br/>Giá trị dòng vốn: <b>${{params.data.value.toLocaleString()}}</b> Nghìn Tỷ VNĐ`;
                        }}
                        return `<b>${{params.name}}</b>`;
                    }}
                }},
                series: [{{
                    type: 'sankey',
                    layout: 'none',
                    emphasis: {{ focus: 'adjacency' }},
                    lineStyle: {{
                        color: 'gradient',
                        curveness: 0.5,
                        opacity: currentTheme === 'dark' ? 0.45 : 0.35
                    }},
                    label: {{
                        color: '#ffffff',
                        fontFamily: 'JetBrains Mono, Plus Jakarta Sans, sans-serif',
                        fontSize: 11,
                        fontWeight: 'bold'
                    }},
                    data: [
                        {{ name: 'Tổng Tín Dụng Toàn Hệ Thống (20.600k tỷ)', itemStyle: {{ color: '#1e3a8a' }} }},
                        {{ name: 'Tín Dụng Kinh Tế Khác (15.370k tỷ)', itemStyle: {{ color: '#059669' }} }},
                        {{ name: 'Tín Dụng Bất Động Sản (5.230k tỷ)', itemStyle: {{ color: '#2563eb' }} }},
                        {{ name: 'Cho Vay Chủ Đầu Tư & Dự Án (2.615k tỷ)', itemStyle: {{ color: '#d97706' }} }},
                        {{ name: 'Cho Vay Mua Nhà Cá Nhân (2.615k tỷ)', itemStyle: {{ color: '#0284c7' }} }},
                        {{ name: 'BĐS Khu Công Nghiệp (550k tỷ)', itemStyle: {{ color: '#10b981' }} }},
                        {{ name: 'BĐS Dân Cư & Đô Thị (2.065k tỷ)', itemStyle: {{ color: '#ea580c' }} }},
                        {{ name: 'Khách Mua Ở Thực (1.850k tỷ)', itemStyle: {{ color: '#10b981' }} }},
                        {{ name: 'Đầu Cơ & Mua Gom Đất (765k tỷ)', itemStyle: {{ color: '#f59e0b' }} }},
                        {{ name: 'Nợ Nhóm 1-2 CĐT (1.885k tỷ)', itemStyle: {{ color: '#059669' }} }},
                        {{ name: 'Nợ Nhóm 3-5 CĐT (180k tỷ)', itemStyle: {{ color: '#dc2626' }} }},
                        {{ name: 'Nợ Trả Đều Cá Nhân (700k tỷ)', itemStyle: {{ color: '#059669' }} }},
                        {{ name: 'Nợ Xấu Cá Nhân Nghẽn Lãi (65k tỷ)', itemStyle: {{ color: '#dc2626' }} }}
                    ],
                    links: [
                        {{ source: 'Tổng Tín Dụng Toàn Hệ Thống (20.600k tỷ)', target: 'Tín Dụng Bất Động Sản (5.230k tỷ)', value: 5230 }},
                        {{ source: 'Tổng Tín Dụng Toàn Hệ Thống (20.600k tỷ)', target: 'Tín Dụng Kinh Tế Khác (15.370k tỷ)', value: 15370 }},
                        {{ source: 'Tín Dụng Bất Động Sản (5.230k tỷ)', target: 'Cho Vay Chủ Đầu Tư & Dự Án (2.615k tỷ)', value: 2615 }},
                        {{ source: 'Tín Dụng Bất Động Sản (5.230k tỷ)', target: 'Cho Vay Mua Nhà Cá Nhân (2.615k tỷ)', value: 2615 }},
                        {{ source: 'Cho Vay Chủ Đầu Tư & Dự Án (2.615k tỷ)', target: 'BĐS Khu Công Nghiệp (550k tỷ)', value: 550 }},
                        {{ source: 'Cho Vay Chủ Đầu Tư & Dự Án (2.615k tỷ)', target: 'BĐS Dân Cư & Đô Thị (2.065k tỷ)', value: 2065 }},
                        {{ source: 'Cho Vay Mua Nhà Cá Nhân (2.615k tỷ)', target: 'Khách Mua Ở Thực (1.850k tỷ)', value: 1850 }},
                        {{ source: 'Cho Vay Mua Nhà Cá Nhân (2.615k tỷ)', target: 'Đầu Cơ & Mua Gom Đất (765k tỷ)', value: 765 }},
                        {{ source: 'BĐS Dân Cư & Đô Thị (2.065k tỷ)', target: 'Nợ Nhóm 1-2 CĐT (1.885k tỷ)', value: 1885 }},
                        {{ source: 'BĐS Dân Cư & Đô Thị (2.065k tỷ)', target: 'Nợ Nhóm 3-5 CĐT (180k tỷ)', value: 180 }},
                        {{ source: 'Đầu Cơ & Mua Gom Đất (765k tỷ)', target: 'Nợ Trả Đều Cá Nhân (700k tỷ)', value: 700 }},
                        {{ source: 'Đầu Cơ & Mua Gom Đất (765k tỷ)', target: 'Nợ Xấu Cá Nhân Nghẽn Lãi (65k tỷ)', value: 65 }}
                    ]
                }}]
            }});
        }}

        // 3. Render Bar Comparison Chart
        function initBar() {{
            const dom = document.getElementById('barCompareChart');
            if (barChart) barChart.dispose();
            barChart = echarts.init(dom);
            const tc = getChartThemeColors();
            
            const categories = ['BĐS Dân Cư', 'Xi Măng', 'BĐS KCN', 'Nội Thất', 'Sắt Thép', 'Ngân Hàng', 'VN-INDEX'];
            const drawdowns = [-46.90, -31.99, -31.88, -27.93, -32.81, -20.76, -11.75];
            const y1Vals = [-35.06, -23.07, -18.93, -16.54, -8.50, -9.26, -2.96];

            barChart.setOption({{
                backgroundColor: 'transparent',
                tooltip: {{ trigger: 'axis', axisPointer: {{ type: 'shadow' }} }},
                legend: {{
                    data: ['Drawdown 52W (%)', 'Biến Động 1 Năm (%)'],
                    textStyle: {{ color: tc.text }}
                }},
                grid: {{ left: '3%', right: '4%', bottom: '3%', containLabel: true }},
                xAxis: {{
                    type: 'category',
                    data: categories,
                    axisLabel: {{ color: tc.text, fontSize: 11, rotate: 15 }}
                }},
                yAxis: {{
                    type: 'value',
                    axisLabel: {{ formatter: '{{value}}%', color: tc.text }},
                    splitLine: {{ lineStyle: {{ color: tc.splitLine }} }}
                }},
                series: [
                    {{
                        name: 'Drawdown 52W (%)',
                        type: 'bar',
                        data: drawdowns,
                        itemStyle: {{
                            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                                {{ offset: 0, color: '#f43f5e' }},
                                {{ offset: 1, color: '#be123c' }}
                            ]),
                            borderRadius: [0, 0, 4, 4]
                        }}
                    }},
                    {{
                        name: 'Biến Động 1 Năm (%)',
                        type: 'bar',
                        data: y1Vals,
                        itemStyle: {{
                            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                                {{ offset: 0, color: '#3b82f6' }},
                                {{ offset: 1, color: '#1d4ed8' }}
                            ]),
                            borderRadius: [0, 0, 4, 4]
                        }}
                    }}
                ]
            }});
        }}

        // 4. Enhanced Donut Chart
        let currentDonutType = 'CREDIT';
        const creditData = [
            {{ value: 2065, name: 'BĐS Dân Cư & Đô Thị (39.5%)', itemStyle: {{ color: '#f43f5e' }} }},
            {{ value: 1850, name: 'Cá Nhân Mua Ở Thực (35.4%)', itemStyle: {{ color: '#10b981' }} }},
            {{ value: 765, name: 'Đầu Cơ & Gom Đất (14.6%)', itemStyle: {{ color: '#f59e0b' }} }},
            {{ value: 550, name: 'KCN & Logistics (10.5%)', itemStyle: {{ color: '#3b82f6' }} }}
        ];

        const collateralData = [
            {{ value: 71.4, name: 'Bất Động Sản & Dự Án (71.4%)', itemStyle: {{ color: '#ec4899' }} }},
            {{ value: 14.2, name: 'Giấy Tờ Có Giá & Sổ Tiết Kiệm (14.2%)', itemStyle: {{ color: '#6366f1' }} }},
            {{ value: 8.6, name: 'Phương Tiện & Máy Móc (8.6%)', itemStyle: {{ color: '#3b82f6' }} }},
            {{ value: 5.8, name: 'Tài Sản Khác & Tín Chấp (5.8%)', itemStyle: {{ color: '#64748b' }} }}
        ];

        function getDonutOption(type) {{
            const isCredit = (type === 'CREDIT');
            const tc = getChartThemeColors();
            return {{
                backgroundColor: 'transparent',
                title: {{
                    text: isCredit ? '25,39%' : '71,4%',
                    subtext: isCredit ? 'Tín Dụng BĐS / Toàn Hệ Thống' : 'Tài Sản Thế Chấp Là BĐS',
                    left: '38%',
                    top: '42%',
                    textAlign: 'center',
                    textStyle: {{
                        color: isCredit ? '#1d4ed8' : '#be185d',
                        fontSize: 26,
                        fontWeight: 'bold',
                        fontFamily: 'JetBrains Mono'
                    }},
                    subtextStyle: {{
                        color: tc.subtext,
                        fontSize: 10,
                        fontWeight: 'normal'
                    }}
                }},
                tooltip: {{
                    trigger: 'item',
                    formatter: isCredit 
                        ? '<b>{{b}}</b><br/>Quy mô: <b>{{c}} Nghìn Tỷ VNĐ</b> ({{d}}%)'
                        : '<b>{{b}}</b><br/>Tỷ trọng: <b>{{c}}%</b>'
                }},
                legend: {{
                    orient: 'vertical',
                    right: '3%',
                    top: 'center',
                    textStyle: {{ color: tc.text, fontSize: 11 }}
                }},
                series: [
                    {{
                        name: isCredit ? 'Cơ Cấu Tín Dụng BĐS' : 'Cơ Cấu Tài Sản Bảo Đảm',
                        type: 'pie',
                        radius: ['50%', '72%'],
                        center: ['40%', '50%'],
                        avoidLabelOverlap: false,
                        itemStyle: {{
                            borderRadius: 8,
                            borderColor: currentTheme === 'dark' ? '#0b0f19' : '#ffffff',
                            borderWidth: 2
                        }},
                        label: {{
                            show: true,
                            position: 'outside',
                            formatter: '{{d}}%',
                            color: tc.text,
                            fontFamily: 'JetBrains Mono',
                            fontWeight: 'bold',
                            fontSize: 11
                        }},
                        labelLine: {{
                            show: true,
                            length: 8,
                            length2: 12,
                            lineStyle: {{ color: tc.subtext }}
                        }},
                        data: isCredit ? creditData : collateralData
                    }}
                ]
            }};
        }}

        function initDonut() {{
            const dom = document.getElementById('donutChart');
            if (donutChart) donutChart.dispose();
            donutChart = echarts.init(dom);
            donutChart.setOption(getDonutOption(currentDonutType));
        }}

        function switchStructureChart(type) {{
            currentDonutType = type;
            const tabCredit = document.getElementById('tabCredit');
            const tabCollateral = document.getElementById('tabCollateral');
            const subtitle = document.getElementById('structureSubtitle');

            if (type === 'CREDIT') {{
                tabCredit.classList.add('active');
                tabCollateral.classList.remove('active');
                subtitle.innerText = 'Tỷ trọng phân bổ 5.230 nghìn tỷ VNĐ tín dụng vào các phân khúc BĐS';
                donutChart.setOption(getDonutOption('CREDIT'), true);
            }} else {{
                tabCredit.classList.remove('active');
                tabCollateral.classList.add('active');
                subtitle.innerText = 'Cơ cấu phân bổ tài sản thế chấp trong toàn hệ thống ngân hàng (71,4% là BĐS)';
                donutChart.setOption(getDonutOption('COLLATERAL'), true);
            }}
        }}

        // 5. Render Bond Maturity Chart
        function initBond() {{
            const dom = document.getElementById('bondMaturityChart');
            if (bondChart) bondChart.dispose();
            bondChart = echarts.init(dom);
            const tc = getChartThemeColors();
            
            bondChart.setOption({{
                backgroundColor: 'transparent',
                tooltip: {{
                    trigger: 'axis',
                    axisPointer: {{ type: 'cross' }},
                    formatter: function (params) {{
                        return `<b>Năm ${{params[0].name}}</b><br/>Áp lực đáo hạn: <b>${{params[0].value}} Nghìn Tỷ VNĐ</b>`;
                    }}
                }},
                grid: {{ left: '4%', right: '4%', bottom: '5%', containLabel: true }},
                xAxis: {{
                    type: 'category',
                    data: ['2024 (Đã dãn)', '2025 (Hồi phục)', '2026 (ĐỈNH ĐÁO HẠN)', '2027 (Hạ nhiệt)'],
                    axisLabel: {{ color: tc.text, fontSize: 11 }}
                }},
                yAxis: {{
                    type: 'value',
                    axisLabel: {{ formatter: '{{value}}k tỷ', color: tc.text }},
                    splitLine: {{ lineStyle: {{ color: tc.splitLine }} }}
                }},
                series: [{{
                    name: 'Đáo Hạn Trái Phiếu BĐS',
                    type: 'bar',
                    barWidth: '40%',
                    data: [
                        {{ value: 120.0, itemStyle: {{ color: '#64748b' }} }},
                        {{ value: 135.2, itemStyle: {{ color: '#f59e0b' }} }},
                        {{ 
                            value: 148.5, 
                            itemStyle: {{ 
                                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                                    {{ offset: 0, color: '#f43f5e' }},
                                    {{ offset: 1, color: '#be123c' }}
                                ])
                            }} 
                        }},
                        {{ value: 95.0, itemStyle: {{ color: '#10b981' }} }}
                    ],
                    label: {{
                        show: true,
                        position: 'top',
                        color: tc.text,
                        fontFamily: 'JetBrains Mono',
                        fontWeight: 'bold',
                        formatter: '{{c}}k tỷ'
                    }}
                }}]
            }});
        }}

        // 6. Render Financial Health Radar Chart
        function initRadar() {{
            const dom = document.getElementById('radarHealthChart');
            if (radarChart) radarChart.dispose();
            radarChart = echarts.init(dom);
            const tc = getChartThemeColors();
            
            radarChart.setOption({{
                backgroundColor: 'transparent',
                tooltip: {{ trigger: 'item' }},
                legend: {{
                    data: ['BĐS Dân Cư', 'BĐS KCN', 'Sắt Thép', 'Xi Măng'],
                    top: '0%',
                    textStyle: {{ color: tc.text, fontSize: 11 }}
                }},
                radar: {{
                    indicator: [
                        {{ name: 'Đòn Bẩy Nợ (D/E)', max: 100 }},
                        {{ name: 'Tồn Kho / Tổng TS', max: 100 }},
                        {{ name: 'Thanh Khoản Tiền Mặt', max: 100 }},
                        {{ name: 'Biên Lợi Nhuận Gộp', max: 100 }},
                        {{ name: 'Khả Năng Trả Lãi (ICR)', max: 100 }}
                    ],
                    center: ['50%', '55%'],
                    radius: '68%',
                    splitArea: {{ areaStyle: {{ color: tc.radarArea }} }},
                    axisLine: {{ lineStyle: {{ color: tc.radarLine }} }},
                    splitLine: {{ lineStyle: {{ color: tc.radarLine }} }},
                    axisName: {{ color: tc.text, fontSize: 11 }}
                }},
                series: [{{
                    type: 'radar',
                    data: [
                        {{
                            value: [90, 85, 30, 45, 35],
                            name: 'BĐS Dân Cư',
                            itemStyle: {{ color: '#dc2626' }},
                            areaStyle: {{ color: 'rgba(220,38,38,0.18)' }}
                        }},
                        {{
                            value: [35, 20, 90, 75, 88],
                            name: 'BĐS KCN',
                            itemStyle: {{ color: '#059669' }},
                            areaStyle: {{ color: 'rgba(5,150,105,0.18)' }}
                        }},
                        {{
                            value: [55, 60, 65, 55, 60],
                            name: 'Sắt Thép',
                            itemStyle: {{ color: '#1d4ed8' }},
                            areaStyle: {{ color: 'rgba(29,78,216,0.15)' }}
                        }},
                        {{
                            value: [75, 50, 25, 20, 20],
                            name: 'Xi Măng',
                            itemStyle: {{ color: '#d97706' }},
                            areaStyle: {{ color: 'rgba(217,119,6,0.18)' }}
                        }}
                    ]
                }}]
            }});
        }}

        function updateAllChartsTheme() {{
            initSankey();
            initBar();
            initDonut();
            initBond();
            initRadar();
        }}

        // Initialize all charts on load
        updateAllChartsTheme();

        // Responsive resize
        window.addEventListener('resize', () => {{
            if (sankeyChart) sankeyChart.resize();
            if (barChart) barChart.resize();
            if (donutChart) donutChart.resize();
            if (bondChart) bondChart.resize();
            if (radarChart) radarChart.resize();
        }});
    </script>
</body>
</html>
"""

with open('f:/Project/stockvn/BAO_CAO_HE_SINH_THAI_BDS_VIETNAM.html', 'w', encoding='utf-8') as f:
    f.write(html_template)

print("Exported Institutional Theme report successfully to f:/Project/stockvn/BAO_CAO_HE_SINH_THAI_BDS_VIETNAM.html")
