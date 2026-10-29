import os
import re

WORKSPACE_DIR = "/mnt/f/Project/stockvn"
REPORT_DIR = os.path.join(WORKSPACE_DIR, "report")

deepdive_files = [
    ("report/hpg-deepdive.html", "HPG", "Hòa Phát", "STEEL"),
    ("report/idc-deepdive.html", "IDC", "IDICO", "INDUSTRIAL_PARK"),
    ("report/mbb-deepdive.html", "MBB", "MB Bank", "BANK"),
    ("report/vhm-deepdive.html", "VHM", "Vinhomes", "REAL_ESTATE"),
    ("report/bat-dong-san.html", "BDS", "Hệ Sinh Thái Bất Động Sản", "REAL_ESTATE"),
    ("report/duoc-pham.html", "PHARMA", "Ngành Dược Phẩm & Y Tế", "PHARMA"),
]

tailwind_script = """  <script src="assets/tailwind.js"></script>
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
            'outline-variant': '#3c4a42'
          },
          fontFamily: {
            sans: ['Inter', 'sans-serif'],
            mono: ['JetBrains Mono', 'monospace']
          }
        }
      }
    };
  </script>"""

font_inter = '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet">'

for rel_path, code, name, sector in deepdive_files:
    file_path = os.path.join(WORKSPACE_DIR, rel_path)
    if not os.path.exists(file_path):
        continue

    with open(file_path, "r", encoding="utf-8") as f:
        c = f.read()

    # 1. Add class="dark" to html
    c = re.sub(r'<html([^>]*)>', r'<html class="dark"\1>', c)
    c = c.replace('class="dark" class="dark"', 'class="dark"')

    # 2. Add tailwind and fonts if missing
    if "assets/tailwind.js" not in c:
        if "</head>" in c:
            c = c.replace("</head>", f"{font_inter}\n{tailwind_script}\n</head>")

    # 3. Fix CSS rules that break layout
    # Remove `* { box-sizing: border-box; border-radius: 0 !important; }`
    c = re.sub(r'\*\s*\{\s*box-sizing\s*:\s*border-box\s*;\s*border-radius\s*:\s*0\s*!important\s*;\s*\}',
               '* { box-sizing: border-box; }', c)
    c = re.sub(r'\*\s*\{\s*box-sizing\s*:\s*border-box\s*;\s*border-radius\s*:\s*0\s*;\s*\}',
               '* { box-sizing: border-box; }', c)
    c = c.replace('border-radius:0 !important;', '')
    c = c.replace('border-radius: 0 !important;', '')

    # 4. Update CSS variables to match system theme
    c = re.sub(r'--bg\s*:\s*#[0-9a-fA-F]+;', '--bg: #10141a;', c)
    c = re.sub(r'--bg-body\s*:\s*#[0-9a-fA-F]+;', '--bg-body: #10141a;', c)
    c = re.sub(r'--card\s*:\s*#[0-9a-fA-F]+;', '--card: #181c22;', c)
    c = re.sub(r'--bg-card\s*:\s*#[0-9a-fA-F]+;', '--bg-card: #181c22;', c)
    c = re.sub(r'--card-hover\s*:\s*#[0-9a-fA-F]+;', '--card-hover: #1c2026;', c)
    c = re.sub(r'--bg-card-hover\s*:\s*#[0-9a-fA-F]+;', '--bg-card-hover: #1c2026;', c)
    c = re.sub(r'--line\s*:\s*#[0-9a-fA-F]+;', '--line: #3c4a42;', c)
    c = re.sub(r'--border-card\s*:\s*#[0-9a-fA-F]+;', '--border-card: #3c4a42;', c)
    c = re.sub(r'--text\s*:\s*#[0-9a-fA-F]+;', '--text: #dfe2eb;', c)
    c = re.sub(r'--text-primary\s*:\s*#[0-9a-fA-F]+;', '--text-primary: #dfe2eb;', c)
    c = re.sub(r'--muted\s*:\s*#[0-9a-fA-F]+;', '--muted: #bbcabf;', c)
    c = re.sub(r'--text-secondary\s*:\s*#[0-9a-fA-F]+;', '--text-secondary: #bbcabf;', c)

    # 5. Fix body font
    c = re.sub(r'font-family\s*:\s*var\(--font-mono\)\s*;',
               "font-family: 'Inter', system-ui, -apple-system, sans-serif;", c)

    # 6. Remove redundant old portal-nav-bar
    c = re.sub(r'<nav class="portal-nav-bar"[\s\S]*?</nav>', '', c)

    # 7. Add Institutional Banner for stock deepdives linking to canonical company report
    if code in ["HPG", "IDC", "MBB", "VHM"]:
        canonical_banner = f"""
<div style="background: #181c22; border: 1px solid #3c4a42; border-left: 4px solid #4edea3; padding: 12px 16px; margin: 16px 0; border-radius: 4px; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px;">
  <div style="display: flex; align-items: center; gap: 10px;">
    <span class="material-symbols-outlined" style="color: #4edea3; font-size: 20px;">verified</span>
    <span style="font-size: 13px; color: #dfe2eb;"><strong>Báo Cáo Doanh Nghiệp Chuẩn 5 Tầng</strong> — Dữ liệu SSOT, biểu đồ phân tích và Cổng tra cứu BCTC trực tuyến đã được tích hợp đầy đủ.</span>
  </div>
  <a href="companies/{code}.html" style="background: #4edea3; color: #0a0e14; padding: 6px 14px; border-radius: 4px; font-weight: bold; font-size: 12px; text-decoration: none; display: inline-flex; align-items: center; gap: 4px;">
    <span>Xem Báo Cáo {code} Chuẩn</span>
    <span class="material-symbols-outlined" style="font-size: 14px;">arrow_forward</span>
  </a>
</div>
"""
        if "<!-- CANONICAL_BANNER -->" not in c:
            if '<div class="wrap">' in c:
                c = c.replace('<div class="wrap">', '<div class="wrap">\n<!-- CANONICAL_BANNER -->' + canonical_banner)
            elif '<main' in c:
                c = re.sub(r'(<main[^>]*>)', r'\1\n<!-- CANONICAL_BANNER -->' + canonical_banner, c)

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(c)

    print(f"Modernized {rel_path} with unified CSS and theme.")

print("All 6 deepdive/sector reports modernized successfully!")
