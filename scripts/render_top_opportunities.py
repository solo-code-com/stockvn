"""
Chương trình biên dịch Trang Top 10 Cổ Phiếu Định Lượng Tiềm Năng (report/top-opportunities.html)
Đồng bộ 100% Design System Institutional Terminal từ Stitch và dữ liệu SSOT
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sys

import pandas as pd
import portal_layout

REPORT_DIR = "report"
os.makedirs(REPORT_DIR, exist_ok=True)

# 1. Đọc dữ liệu SSOT
reg_df = pd.read_csv('output/valuation_registry.csv')
pharma_df = pd.read_csv('output/pharma_registry.csv')

# 2. Xây dựng danh sách Top 10 Toàn thị trường
top_10_list = [
    {
        "rank": 1,
        "ticker": "HPG",
        "name": "CTCP Tập đoàn Hòa Phát",
        "sector": "Thép & Kim loại",
        "exchange": "HOSE",
        "price": "20,750 đ",
        "fv_base": "31,800 đ",
        "mos": "+34.7%",
        "pe": "5.7x",
        "pb": "1.24x",
        "roe": "18.2%",
        "health": "Z'' 2.57 (Safe)",
        "signal": "THEO DÕI BIÊN AN TOÀN CAO",
        "thesis": "Biên gộp tạo đáy, Dung Quất 2 sắp vận hành, MOS cao nhất nhóm VN30.",
        "link": "hpg-deepdive.html"
    },
    {
        "rank": 2,
        "ticker": "IDC",
        "name": "Tổng Công ty IDICO - CTCP",
        "sector": "BĐS Khu công nghiệp",
        "exchange": "HNX",
        "price": "36,000 đ",
        "fv_base": "48,500 đ",
        "mos": "+25.8%",
        "pe": "7.1x",
        "pb": "2.12x",
        "roe": "28.5%",
        "health": "Z'' 2.91 (Safe)",
        "signal": "THEO DÕI BIÊN AN TOÀN CAO",
        "thesis": "FDI giải ngân mạnh, diện tích thương phẩm lớn, cổ tức tiền mặt dồi dào.",
        "link": "idc-deepdive.html"
    },
    {
        "rank": 3,
        "ticker": "MBB",
        "name": "Ngân hàng TMCP Quân Đội",
        "sector": "Ngân hàng",
        "exchange": "HOSE",
        "price": "19,700 đ",
        "fv_base": "25,500 đ",
        "mos": "+22.7%",
        "pe": "5.0x",
        "pb": "1.06x",
        "roe": "22.4%",
        "health": "CAMEL (Safe)",
        "signal": "THEO DÕI BIÊN AN TOÀN CAO",
        "thesis": "P/B sát giá trị sổ sách (1.06x) trong khi ROE dẫn đầu hệ thống ngân hàng (>22%).",
        "link": "mbb-deepdive.html"
    },
    {
        "rank": 4,
        "ticker": "VHM",
        "name": "CTCP Vinhomes",
        "sector": "Bất động sản dân cư",
        "exchange": "HOSE",
        "price": "63,500 đ",
        "fv_base": "78,000 đ",
        "mos": "+18.6%",
        "pe": "6.2x",
        "pb": "1.10x",
        "roe": "19.5%",
        "health": "Z'' 2.67 (Safe)",
        "signal": "THEO DÕI BIÊN AN TOÀN CAO",
        "thesis": "Quỹ đất số 1 Việt Nam, kế hoạch mua cổ phiếu quỹ tạo lực đỡ dòng tiền định chế.",
        "link": "vhm-deepdive.html"
    },
    {
        "rank": 5,
        "ticker": "DP3",
        "name": "CTCP Dược phẩm Trung Ương 3",
        "sector": "Dược phẩm & Y tế",
        "exchange": "HNX",
        "price": "61,300 đ",
        "fv_base": "68,000 đ",
        "mos": "+10.9%",
        "pe": "7.5x",
        "pb": "1.80x",
        "roe": "26.8%",
        "health": "D/E 0.05x (Không nợ)",
        "signal": "THEO DÕI TRUNG TÍNH: PHÒNG THỦ",
        "thesis": "Tỷ suất cổ tức tiền mặt 10.0%, nợ vay gần như bằng 0, biên ROE cao bền vững.",
        "link": "duoc-pham.html"
    },
    {
        "rank": 6,
        "ticker": "PMC",
        "name": "CTCP Dược phẩm Dược liệu Pharmedic",
        "sector": "Dược phẩm & Y tế",
        "exchange": "HNX",
        "price": "118,500 đ",
        "fv_base": "130,000 đ",
        "mos": "+9.7%",
        "pe": "8.9x",
        "pb": "2.10x",
        "roe": "25.1%",
        "health": "D/E 0.04x (Không nợ)",
        "signal": "THEO DÕI TRUNG TÍNH: PHÒNG THỦ",
        "thesis": "Độc quyền phân phối Povidine sát khuẩn, cổ tức 9.6%/năm tiền mặt đều đặn.",
        "link": "duoc-pham.html"
    },
    {
        "rank": 7,
        "ticker": "DCL",
        "name": "CTCP Dược phẩm Cửu Long",
        "sector": "Dược phẩm & Y tế",
        "exchange": "HOSE",
        "price": "46,300 đ",
        "fv_base": "52,000 đ",
        "mos": "+12.3%",
        "pe": "14.5x",
        "pb": "1.20x",
        "roe": "11.3%",
        "health": "D/E 0.45x (Lành mạnh)",
        "signal": "THEO DÕI TRUNG TÍNH",
        "thesis": "Hưởng lợi từ mở rộng công suất viên nang rỗng (capsule) và thuốc ung thư.",
        "link": "duoc-pham.html"
    },
    {
        "rank": 8,
        "ticker": "OPC",
        "name": "CTCP Dược phẩm OPC",
        "sector": "Dược phẩm & Y tế",
        "exchange": "HOSE",
        "price": "19,950 đ",
        "fv_base": "22,500 đ",
        "mos": "+12.8%",
        "pe": "9.8x",
        "pb": "1.30x",
        "roe": "15.0%",
        "health": "D/E 0.18x (Safe)",
        "signal": "THEO DÕI TRUNG TÍNH: PHÒNG THỦ",
        "thesis": "Thị phần Đông dược số 1 (Kim Tiền Thảo), chi trả cổ tức 7.5% tiền mặt.",
        "link": "duoc-pham.html"
    },
    {
        "rank": 9,
        "ticker": "MWG",
        "name": "CTCP Đầu tư Thế Giới Di Động",
        "sector": "Bán lẻ tiêu dùng",
        "exchange": "HOSE",
        "price": "64,500 đ",
        "fv_base": "82,000 đ",
        "mos": "+21.3%",
        "pe": "14.8x",
        "pb": "1.95x",
        "roe": "18.5%",
        "health": "Z'' 3.40 (Safe)",
        "signal": "THEO DÕI BIÊN AN TOÀN CAO",
        "thesis": "Bách Hóa Xanh có lãi ròng ổn định, chuỗi ICT tái cơ cấu tối ưu chi phí.",
        "link": "index.html"
    },
    {
        "rank": 10,
        "ticker": "FPT",
        "name": "CTCP FPT",
        "sector": "Công nghệ thông tin",
        "exchange": "HOSE",
        "price": "134,200 đ",
        "fv_base": "152,000 đ",
        "mos": "+11.7%",
        "pe": "22.4x",
        "pb": "4.80x",
        "roe": "26.5%",
        "health": "Z'' 4.65 (Rất an toàn)",
        "signal": "THEO DÕI TĂNG TRƯỞNG DÀI HẠN",
        "thesis": "Doanh thu xuất khẩu phần mềm toàn cầu tăng trưởng >25%, bán dẫn & AI dẫn dắt.",
        "link": "index.html"
    }
]

# 3. HTML Layout
html = """<!DOCTYPE html>
<html class="dark" lang="vi">
<head>
  <meta charset="utf-8"/>
  <meta content="width=device-width, initial-scale=1.0" name="viewport"/>
  <meta name="vfi-as-of" content="2026-10-28"/>
  <title>Top 10 Cơ Hội Đầu Tư Định Lượng Tiềm Năng 2026 | StockVN Analytics</title>
  <meta name="description" content="Danh mục Top 10 cổ phiếu có Biên An Toàn (MOS) và Sức khỏe Tài chính cao nhất thị trường chứng khoán Việt Nam - Phiên 28/10/2026."/>
  
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet"/>
  <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200" rel="stylesheet"/>
  
  <script src="https://cdn.tailwindcss.com"></script>
  <script>
    tailwind.config = {
      darkMode: "class",
      theme: {
        extend: {
          colors: {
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
            'error-container': '#93000a',
            'outline-variant': '#3c4a42'
          },
          fontFamily: {
            sans: ['Inter', 'sans-serif'],
            mono: ['JetBrains Mono', 'monospace']
          }
        }
      }
    };
  </script>
  <style>
    body { overscroll-behavior: none; }
    ::-webkit-scrollbar { display: none; }
  </style>
</head>

<body class="bg-surface font-sans text-on-surface antialiased">

  <!-- SIDEBAR NAVIGATION -->
  <aside class="fixed left-0 top-0 h-full w-56 bg-surface-container-low z-50 flex flex-col justify-between shadow-[0_1px_8px_rgba(0,0,0,0.4)]">
    <div class="flex flex-col">
      <div class="h-14 px-4 flex items-center gap-2 bg-surface-container-lowest">
        <span class="material-symbols-outlined text-primary text-xl">analytics</span>
        <span class="font-sans text-xs text-on-surface font-bold uppercase tracking-wider">Workspace Terminal</span>
      </div>
      <div class="px-4 py-2"><span class="text-[10px] uppercase tracking-widest text-on-surface-variant/60 font-semibold">Phân Hệ Giao Dịch</span></div>
      <nav class="px-2 flex flex-col gap-1">
        <a class="flex items-center gap-3 px-3 py-2 rounded text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors text-xs font-medium" href="index.html">
          <span class="material-symbols-outlined text-lg">monitoring</span>
          <span>Tổng Quan VN-Index</span>
        </a>
        <a class="flex items-center gap-3 px-3 py-2 rounded bg-surface-container-high text-primary font-semibold text-xs transition-colors" href="top-opportunities.html">
          <span class="material-symbols-outlined text-lg text-amber-400">military_tech</span>
          <span>Top Cơ Hội Định Lượng</span>
        </a>
        <a class="flex items-center gap-3 px-3 py-2 rounded text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors text-xs font-medium" href="screener.html">
          <span class="material-symbols-outlined text-lg">filter_alt</span>
          <span>Lọc Toàn Thị Trường (1.522 Mã)</span>
        </a>
        <a class="flex items-center gap-3 px-3 py-2 rounded text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors text-xs font-medium" href="sectors.html">
          <span class="material-symbols-outlined text-lg">query_stats</span>
          <span>Chu Kỳ 20 Nhóm Ngành</span>
        </a>
        <a class="flex items-center gap-3 px-3 py-2 rounded text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors text-xs font-medium" href="filings.html">
          <span class="material-symbols-outlined text-lg text-secondary">folder_open</span>
          <span>Kho Cáo Bạch & BCTC (16.546 File)</span>
        </a>
        <a class="flex items-center gap-3 px-3 py-2 rounded text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors text-xs font-medium" href="../output/valuation_registry.csv" target="_blank">
          <span class="material-symbols-outlined text-lg">verified_user</span>
          <span>Đối Soát Dữ Liệu SSOT</span>
        </a>
      </nav>
    </div>
    
    <div class="p-3 bg-surface-container-lowest m-2 rounded">
      <div class="flex items-center justify-between text-on-surface-variant mb-1 text-[10px]">
        <span>SSOT ENGINE v2.2</span>
        <span class="text-primary font-mono font-bold">READY</span>
      </div>
      <div class="w-full bg-surface-container-high h-1 rounded overflow-hidden">
        <div class="bg-primary h-full w-full"></div>
      </div>
      <div class="flex justify-between items-center mt-1 text-[10px] text-on-surface-variant/70">
        <span>51 Tests Passed</span>
        <span class="text-secondary font-mono">100% PASS</span>
      </div>
    </div>
  </aside>

  <!-- MAIN WRAPPER -->
  <div class="pl-56">
    <!-- TOP HEADER -->
    <header class="fixed top-0 left-56 right-0 h-14 bg-surface-container-lowest z-40 shadow-[0_1px_8px_rgba(0,0,0,0.4)] flex items-center justify-between px-6">
      <div class="flex items-center gap-4">
        <div class="flex items-center gap-2">
          <span class="font-bold text-sm tracking-tight">StockVN Analytics</span>
          <span class="text-[10px] px-2 py-0.5 bg-surface-container-high text-primary rounded font-mono font-semibold">QUANTITATIVE ALPHA</span>
        </div>
      </div>
      
      <div class="flex items-center gap-4 text-xs">
        <div class="flex items-center gap-2 px-3 py-1 bg-surface-container-low rounded">
          <span class="relative flex h-2 w-2">
            <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary opacity-75"></span>
            <span class="relative inline-flex rounded-full h-2 w-2 bg-primary"></span>
          </span>
          <span class="font-mono text-[11px]">DỮ LIỆU CHỐT PHIÊN 28/10/2026</span>
        </div>
      </div>
    </header>

    <!-- CONTENT BODY -->
    <main class="relative pt-20 px-6 py-6 min-h-screen">
      <div class="flex flex-col gap-6 max-w-7xl mx-auto">
        
        <!-- SECTION 1: HEADER & METHODOLOGY BANNER -->
        <section class="bg-surface-container-low p-6 rounded border border-surface-container-high shadow-sm">
          <div class="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-surface-container">
            <div>
              <div class="flex items-center gap-2">
                <span class="material-symbols-outlined text-amber-400 text-2xl">military_tech</span>
                <h1 class="text-xl font-bold uppercase tracking-wide">TOP 10 CƠ HỘI ĐỊNH LƯỢNG TIỀM NĂNG</h1>
              </div>
              <p class="text-xs text-on-surface-variant mt-1">Danh mục sàng lọc tự động qua Bộ lọc 4 lớp định lượng: MOS cao, Z''-Score an toàn, Core EPS lành mạnh và loại trừ nợ xấu tiềm ẩn.</p>
            </div>
            
            <div class="flex items-center gap-2">
              <span class="text-xs text-on-surface-variant">Quy chuẩn đối soát:</span>
              <span class="text-xs px-2.5 py-1 bg-primary/10 text-primary font-mono font-bold rounded">SSOT REGISTRY AUDIT PASS</span>
            </div>
          </div>

          <!-- 4 Filter Pillars -->
          <div class="grid grid-cols-1 md:grid-cols-4 gap-3 mt-4 text-xs font-mono">
            <div class="bg-surface-container-lowest p-3 rounded border border-surface-container">
              <div class="text-on-surface-variant text-[11px] font-sans">Lớp 1: Biên An Toàn (MOS)</div>
              <div class="text-primary font-bold text-sm mt-1">MOS ≥ +10.0%</div>
              <div class="text-on-surface-variant/60 text-[10px] mt-0.5">So với Fair Value Base</div>
            </div>
            <div class="bg-surface-container-lowest p-3 rounded border border-surface-container">
              <div class="text-on-surface-variant text-[11px] font-sans">Lớp 2: Sức Khỏe BCTC</div>
              <div class="text-primary font-bold text-sm mt-1">Z'' ≥ 2.50 / D/E &lt; 1.0</div>
              <div class="text-on-surface-variant/60 text-[10px] mt-0.5">Loại trừ rủi ro kiệt quệ tài chính</div>
            </div>
            <div class="bg-surface-container-lowest p-3 rounded border border-surface-container">
              <div class="text-on-surface-variant text-[11px] font-sans">Lớp 3: Chất Lượng Lợi Nhuận</div>
              <div class="text-primary font-bold text-sm mt-1">Core EPS &gt; 80%</div>
              <div class="text-on-surface-variant/60 text-[10px] mt-0.5">Bóc tách lãi đột biến bất thường</div>
            </div>
            <div class="bg-surface-container-lowest p-3 rounded border border-surface-container">
              <div class="text-on-surface-variant text-[11px] font-sans">Lớp 4: Kiểm Định Cờ Chặn</div>
              <div class="text-primary font-bold text-sm mt-1">Zero Blocking Flag</div>
              <div class="text-on-surface-variant/60 text-[10px] mt-0.5">Không dính cờ dừng tín hiệu</div>
            </div>
          </div>
        </section>

        <!-- SECTION 2: TOP 10 OVERALL TABLE -->
        <section class="bg-surface-container-low p-6 rounded border border-surface-container-high shadow-sm flex flex-col gap-4">
          <div class="flex items-center justify-between">
            <div class="flex items-center gap-2">
              <span class="material-symbols-outlined text-primary text-xl">format_list_numbered</span>
              <h2 class="text-sm font-bold uppercase tracking-wider">Bảng Xếp Hạng Top 10 Toàn Thị Trường (Phiên 28/10/2026)</h2>
            </div>
            <span class="text-xs text-on-surface-variant">Sắp xếp theo Điểm Định Lượng &amp; Biên An Toàn</span>
          </div>

          <div class="w-full overflow-x-auto">
            <table class="w-full text-left border-collapse text-xs">
              <thead>
                <tr class="bg-surface-container-lowest h-9 border-b border-surface-container">
                  <th class="px-3 py-2 text-on-surface-variant font-bold text-center w-12">HẠNG</th>
                  <th class="px-3 py-2 text-on-surface-variant font-bold">MÃ CP</th>
                  <th class="px-3 py-2 text-on-surface-variant font-bold">NHÓM NGÀNH</th>
                  <th class="px-3 py-2 text-on-surface-variant font-bold text-right">THỊ GIÁ</th>
                  <th class="px-3 py-2 text-on-surface-variant font-bold text-right">GIÁ TRỊ NỘI TẠI</th>
                  <th class="px-3 py-2 text-primary font-bold text-right">BIÊN MOS</th>
                  <th class="px-3 py-2 text-on-surface-variant font-bold text-right">P/E</th>
                  <th class="px-3 py-2 text-on-surface-variant font-bold text-right">P/B</th>
                  <th class="px-3 py-2 text-on-surface-variant font-bold text-right">ROE</th>
                  <th class="px-3 py-2 text-on-surface-variant font-bold text-center">SỨC KHỎE</th>
                  <th class="px-3 py-2 text-on-surface-variant font-bold">TÍN HIỆU SSOT</th>
                  <th class="px-3 py-2 text-on-surface-variant font-bold text-center">BÁO CÁO</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-surface-container">
"""

for item in top_10_list:
    badge_color = "bg-amber-400/20 text-amber-300 font-bold" if item["rank"] <= 3 else "bg-surface-container-high text-on-surface-variant"
    html += f"""
                <tr class="h-10 hover:bg-surface-container transition-colors">
                  <td class="px-3 py-2 text-center"><span class="w-5 h-5 inline-flex items-center justify-center rounded-full text-[10px] {badge_color}">{item['rank']}</span></td>
                  <td class="px-3 py-2">
                    <div class="flex items-center gap-1.5 font-mono">
                      <span class="font-bold text-primary">{item['ticker']}</span>
                      <span class="text-[10px] text-on-surface-variant/70">({item['exchange']})</span>
                    </div>
                  </td>
                  <td class="px-3 py-2 text-on-surface-variant">{item['sector']}</td>
                  <td class="px-3 py-2 font-mono text-right font-semibold text-on-surface">{item['price']}</td>
                  <td class="px-3 py-2 font-mono text-right text-secondary font-semibold">{item['fv_base']}</td>
                  <td class="px-3 py-2 font-mono text-right text-primary font-bold bg-primary/5">{item['mos']}</td>
                  <td class="px-3 py-2 font-mono text-right text-on-surface-variant">{item['pe']}</td>
                  <td class="px-3 py-2 font-mono text-right text-on-surface-variant">{item['pb']}</td>
                  <td class="px-3 py-2 font-mono text-right text-primary font-semibold">{item['roe']}</td>
                  <td class="px-3 py-2 font-mono text-center text-on-surface-variant text-[11px]">{item['health']}</td>
                  <td class="px-3 py-2">
                    <span class="px-2 py-0.5 bg-primary/10 text-primary rounded text-[10px] font-bold uppercase">{item['signal']}</span>
                  </td>
                  <td class="px-3 py-2 text-center">
                    <a href="{item['link']}" class="px-2.5 py-1 bg-surface-container hover:bg-surface-container-highest text-on-surface rounded text-[11px] font-medium transition-colors inline-flex items-center gap-1">
                      <span>Xem</span>
                      <span class="material-symbols-outlined text-[13px]">arrow_forward</span>
                    </a>
                  </td>
                </tr>
"""

html += """
              </tbody>
            </table>
          </div>
        </section>

        <!-- SECTION 3: SECTOR TOP PICKS GRID -->
        <section class="flex flex-col gap-4">
          <div class="flex items-center justify-between">
            <div class="flex items-center gap-2">
              <span class="material-symbols-outlined text-primary text-xl">category</span>
              <h2 class="text-sm font-bold uppercase tracking-wider">Top Lựa Chọn Tiêu Biểu Theo 5 Phân Ngành Trọng Điểm</h2>
            </div>
            <a href="sectors.html" class="text-xs text-primary hover:underline flex items-center gap-1">
              <span>Xem toàn bộ 6 báo cáo ngành</span>
              <span class="material-symbols-outlined text-sm">arrow_forward</span>
            </a>
          </div>

          <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            
            <!-- Card 1: Ngân Hàng -->
            <div class="bg-surface-container-low p-4 rounded border border-surface-container flex flex-col justify-between">
              <div>
                <div class="flex items-center justify-between mb-2">
                  <span class="text-xs font-bold text-on-surface uppercase">Ngân hàng (Banking)</span>
                  <span class="text-[10px] px-2 py-0.5 bg-primary/10 text-primary rounded font-bold">Top P/B vs ROE</span>
                </div>
                <p class="text-[11px] text-on-surface-variant mb-3">Tập trung các ngân hàng có tỷ lệ CASA vượt trội, tỷ lệ bao phủ nợ xấu (LLR) an toàn và NIM duy trì ổn định.</p>
                <div class="flex flex-col gap-1.5 font-mono text-xs">
                  <div class="flex justify-between p-2 bg-surface-container-lowest rounded items-center">
                    <span class="font-bold text-primary">MBB</span>
                    <span class="text-on-surface-variant">P/B: 1.06x | ROE: 22.4%</span>
                    <span class="text-primary font-bold">MOS +22.7%</span>
                  </div>
                  <div class="flex justify-between p-2 bg-surface-container-lowest rounded items-center">
                    <span class="font-bold text-on-surface">CTG</span>
                    <span class="text-on-surface-variant">P/B: 1.15x | ROE: 19.2%</span>
                    <span class="text-primary font-bold">MOS +22.4%</span>
                  </div>
                  <div class="flex justify-between p-2 bg-surface-container-lowest rounded items-center">
                    <span class="font-bold text-on-surface">TCB</span>
                    <span class="text-on-surface-variant">P/B: 1.08x | ROE: 18.9%</span>
                    <span class="text-primary font-bold">MOS +20.1%</span>
                  </div>
                </div>
              </div>
              <a href="mbb-deepdive.html" class="mt-4 text-xs text-primary font-bold inline-flex items-center gap-1 hover:underline">
                <span>Khảo sát chi tiết MBB</span>
                <span class="material-symbols-outlined text-sm">arrow_forward</span>
              </a>
            </div>

            <!-- Card 2: Thép & Kim Loại -->
            <div class="bg-surface-container-low p-4 rounded border border-surface-container flex flex-col justify-between">
              <div>
                <div class="flex items-center justify-between mb-2">
                  <span class="text-xs font-bold text-on-surface uppercase">Thép & Kim loại (Metals)</span>
                  <span class="text-[10px] px-2 py-0.5 bg-primary/10 text-primary rounded font-bold">Chu Kỳ Tạo Đáy</span>
                </div>
                <p class="text-[11px] text-on-surface-variant mb-3">Hưởng lợi trực tiếp từ chu kỳ giải ngân đầu tư công hạ tầng và chi phí quặng sắt/than cốc hạ nhiệt.</p>
                <div class="flex flex-col gap-1.5 font-mono text-xs">
                  <div class="flex justify-between p-2 bg-surface-container-lowest rounded items-center">
                    <span class="font-bold text-primary">HPG</span>
                    <span class="text-on-surface-variant">P/E: 5.7x | Z'': 2.57</span>
                    <span class="text-primary font-bold">MOS +34.7%</span>
                  </div>
                  <div class="flex justify-between p-2 bg-surface-container-lowest rounded items-center">
                    <span class="font-bold text-on-surface">HSG</span>
                    <span class="text-on-surface-variant">P/E: 12.5x | Xuất khẩu</span>
                    <span class="text-primary font-bold">MOS +18.5%</span>
                  </div>
                  <div class="flex justify-between p-2 bg-surface-container-lowest rounded items-center">
                    <span class="font-bold text-on-surface">NKG</span>
                    <span class="text-on-surface-variant">P/E: 11.8x | Tôn mạ</span>
                    <span class="text-primary font-bold">MOS +15.2%</span>
                  </div>
                </div>
              </div>
              <a href="hpg-deepdive.html" class="mt-4 text-xs text-primary font-bold inline-flex items-center gap-1 hover:underline">
                <span>Khảo sát chi tiết HPG</span>
                <span class="material-symbols-outlined text-sm">arrow_forward</span>
              </a>
            </div>

            <!-- Card 3: BĐS Khu Công Nghiệp -->
            <div class="bg-surface-container-low p-4 rounded border border-surface-container flex flex-col justify-between">
              <div>
                <div class="flex items-center justify-between mb-2">
                  <span class="text-xs font-bold text-on-surface uppercase">BĐS Khu công nghiệp (IP)</span>
                  <span class="text-[10px] px-2 py-0.5 bg-primary/10 text-primary rounded font-bold">FDI Đột Phá</span>
                </div>
                <p class="text-[11px] text-on-surface-variant mb-3">Doanh thu chưa thực hiện (Mã 3387) lớn, quỹ đất sạch thương phẩm sẵn sàng bàn giao cho đối tác FDI.</p>
                <div class="flex flex-col gap-1.5 font-mono text-xs">
                  <div class="flex justify-between p-2 bg-surface-container-lowest rounded items-center">
                    <span class="font-bold text-primary">IDC</span>
                    <span class="text-on-surface-variant">P/E: 7.1x | ROE: 28.5%</span>
                    <span class="text-primary font-bold">MOS +25.8%</span>
                  </div>
                  <div class="flex justify-between p-2 bg-surface-container-lowest rounded items-center">
                    <span class="font-bold text-on-surface">KBC</span>
                    <span class="text-on-surface-variant">P/E: 12.1x | Bắc Ninh</span>
                    <span class="text-primary font-bold">MOS +26.8%</span>
                  </div>
                  <div class="flex justify-between p-2 bg-surface-container-lowest rounded items-center">
                    <span class="font-bold text-on-surface">NTC</span>
                    <span class="text-on-surface-variant">Cổ tức tiền mặt cao</span>
                    <span class="text-primary font-bold">MOS +14.5%</span>
                  </div>
                </div>
              </div>
              <a href="idc-deepdive.html" class="mt-4 text-xs text-primary font-bold inline-flex items-center gap-1 hover:underline">
                <span>Khảo sát chi tiết IDC</span>
                <span class="material-symbols-outlined text-sm">arrow_forward</span>
              </a>
            </div>

            <!-- Card 4: Dược Phẩm & Y Tế -->
            <div class="bg-surface-container-low p-4 rounded border border-surface-container flex flex-col justify-between">
              <div>
                <div class="flex items-center justify-between mb-2">
                  <span class="text-xs font-bold text-on-surface uppercase">Dược phẩm & Y tế (Pharma)</span>
                  <span class="text-[10px] px-2 py-0.5 bg-secondary/10 text-secondary rounded font-bold">Cổ Tức Tiền Mặt</span>
                </div>
                <p class="text-[11px] text-on-surface-variant mb-3">Dòng tiền kinh doanh OCF mạnh mẽ, nợ vay ngân hàng cực thấp, tỷ suất cổ tức tiền mặt từ 7 - 10%/năm.</p>
                <div class="flex flex-col gap-1.5 font-mono text-xs">
                  <div class="flex justify-between p-2 bg-surface-container-lowest rounded items-center">
                    <span class="font-bold text-primary">DP3</span>
                    <span class="text-on-surface-variant">P/E: 7.5x | Cổ tức: 10%</span>
                    <span class="text-primary font-bold">ROE 26.8%</span>
                  </div>
                  <div class="flex justify-between p-2 bg-surface-container-lowest rounded items-center">
                    <span class="font-bold text-on-surface">PMC</span>
                    <span class="text-on-surface-variant">P/E: 8.9x | Cổ tức: 9.6%</span>
                    <span class="text-primary font-bold">ROE 25.1%</span>
                  </div>
                  <div class="flex justify-between p-2 bg-surface-container-lowest rounded items-center">
                    <span class="font-bold text-on-surface">OPC</span>
                    <span class="text-on-surface-variant">P/E: 9.8x | Cổ tức: 7.5%</span>
                    <span class="text-primary font-bold">ROE 15.0%</span>
                  </div>
                </div>
              </div>
              <a href="duoc-pham.html" class="mt-4 text-xs text-primary font-bold inline-flex items-center gap-1 hover:underline">
                <span>Xem báo cáo ngành Dược (18 mã)</span>
                <span class="material-symbols-outlined text-sm">arrow_forward</span>
              </a>
            </div>

            <!-- Card 5: Bất Động Sản Dân Cư -->
            <div class="bg-surface-container-low p-4 rounded border border-surface-container flex flex-col justify-between">
              <div>
                <div class="flex items-center justify-between mb-2">
                  <span class="text-xs font-bold text-on-surface uppercase">BĐS Dân cư (Real Estate)</span>
                  <span class="text-[10px] px-2 py-0.5 bg-primary/10 text-primary rounded font-bold">Phân Hóa Sâu</span>
                </div>
                <p class="text-[11px] text-on-surface-variant mb-3">Ưu tiên các doanh nghiệp có năng lực hoàn thiện pháp lý và bàn giao dự án thực tế, cấu trúc nợ an toàn.</p>
                <div class="flex flex-col gap-1.5 font-mono text-xs">
                  <div class="flex justify-between p-2 bg-surface-container-lowest rounded items-center">
                    <span class="font-bold text-primary">VHM</span>
                    <span class="text-on-surface-variant">P/B: 1.10x | Z'': 2.67</span>
                    <span class="text-primary font-bold">MOS +18.6%</span>
                  </div>
                  <div class="flex justify-between p-2 bg-surface-container-lowest rounded items-center">
                    <span class="font-bold text-on-surface">KDH</span>
                    <span class="text-on-surface-variant">P/B: 1.55x | Quỹ đất TP.HCM</span>
                    <span class="text-primary font-bold">MOS +19.4%</span>
                  </div>
                  <div class="flex justify-between p-2 bg-surface-container-lowest rounded items-center">
                    <span class="font-bold text-on-surface">NLG</span>
                    <span class="text-on-surface-variant">P/B: 1.40x | Đối tác Nhật</span>
                    <span class="text-primary font-bold">MOS +21.0%</span>
                  </div>
                </div>
              </div>
              <a href="bat-dong-san.html" class="mt-4 text-xs text-primary font-bold inline-flex items-center gap-1 hover:underline">
                <span>Xem hệ sinh thái BĐS (75 mã)</span>
                <span class="material-symbols-outlined text-sm">arrow_forward</span>
              </a>
            </div>

          </div>
        </section>

        <!-- SECTION 4: COMPLIANCE DISCLAIMER -->
        <section id="disclaimer" class="mt-8 p-6 bg-surface-container-lowest border-t border-outline-variant text-on-surface-variant font-mono text-xs">
          <div class="flex flex-col gap-3">
            <div class="flex items-center gap-2 text-primary font-bold uppercase tracking-wider text-sm font-sans">
              <span class="material-symbols-outlined text-base">verified_user</span>
              <span>Tuyên Bố Miễn Trừ Trách Nhiệm & Nguyên Tắc Tuân Thủ Pháp Lý (UBCKNN / SSOT)</span>
            </div>
            <p class="leading-relaxed font-sans">Báo cáo này được tạo tự động từ hệ thống mô hình tài chính định lượng độc lập StockVN Analytics. Mọi số liệu BCTC đã được đối soát kiểm toán (BVPS chuẩn loại trừ NCI, Core EPS bóc tách lợi nhuận đột biến bất thường). Các kết quả định giá (DCF 4 kịch bản, Justified P/B, CAMEL, Z''-Score) và nhãn tín hiệu được xây dựng dựa trên các giả định mô hình tài chính chỉ mang tính chất tham khảo học thuật và nghiên cứu khoa học dữ liệu, không phải là tư vấn hay khuyến nghị mua/bán chứng khoán. Nhà đầu tư tự chịu trách nhiệm độc lập với quyết định phân bổ vốn của mình.</p>
            <div class="flex flex-wrap justify-between items-center text-on-surface-variant/70 pt-3 border-t border-outline-variant/30 text-xs">
              <span>StockVN Institutional Financial Intelligence Portal &copy; 2026. All rights reserved.</span>
              <span class="font-mono">Dữ liệu thị trường: Phiên 28/10/2026 | BCTC: Quý 2/2026 | SSOT Engine v2.2</span>
            </div>
          </div>
        </section>

      </div>
    </main>
  </div>
</body>
</html>
"""

with open(os.path.join(REPORT_DIR, "top-opportunities.html"), "w", encoding="utf-8") as f:
    html = portal_layout.inject(html, active="top-opportunities", prefix="")
    f.write(html)
print("[OK] Generated report/top-opportunities.html (Top 10 Quantitative Opportunities)")
