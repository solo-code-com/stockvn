import re

# 1. Update templates/Baocaotoanbothitruong/code.html
with open('templates/Baocaotoanbothitruong/code.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Add title if missing
if '<title>' not in c:
    c = c.replace('<head>', '<head>\n<title>StockVN Analytics | Nền Tảng Phân Tích Định Lượng &amp; Định Giá Cổ Phiếu Việt Nam</title>')
    print('Added title to templates/Baocaotoanbothitruong/code.html')

# Row tickers in the preview table
tickers = ['MBB', 'VHM', 'MWG', 'KBC', 'HPG', 'STB', 'CTG', 'TCB', 'KDH', 'FPT']

for sym in tickers:
    # Replace button in the row for this symbol
    row_pat = re.compile(rf'(<!-- Row \d+: {sym} -->[\s\S]*?)<button class=\"px-space-xs py-0\.5 bg-surface-container hover:bg-surface-container-highest text-on-surface font-label-sm text-label-sm rounded-DEFAULT transition-colors\">Chi Tiết</button>', re.MULTILINE)
    if row_pat.search(c):
        c = row_pat.sub(rf'\1<a href=\"companies/{sym}.html\" class=\"inline-block px-space-xs py-0.5 bg-surface-container hover:bg-surface-container-highest text-on-surface font-label-sm text-label-sm rounded-DEFAULT transition-colors\">Chi Tiết</a>', c)
        print(f'Replaced button for {sym}')

    # Link ticker text
    sym_pat = re.compile(rf'(<!-- Row \d+: {sym} -->[\s\S]*?<span class=\"font-tabular-numeric-md text-tabular-numeric-md font-bold [^\"]*\">)({sym})(</span>)')
    if sym_pat.search(c):
        c = sym_pat.sub(rf'\1<a href=\"companies/{sym}.html\" class=\"hover:underline\">\2</a>\3', c)
        print(f'Linked symbol for {sym}')

# Replace pagination with meaningful CTA
old_pag = re.compile(r'<div class=\"flex items-center gap-space-2xs\">[\s\S]*?<button[^>]*>chevron_left</button>[\s\S]*?<button[^>]*>chevron_right</button>[\s\S]*?</div>')
new_pag = """<div class="flex items-center gap-space-sm font-label-sm text-label-sm">
<a href="screener.html" class="px-space-sm py-1 bg-primary/10 text-primary hover:bg-primary hover:text-surface font-bold rounded-DEFAULT flex items-center gap-1 transition-colors">
<span>Xem toàn bộ 1.522 mã tại Bộ Lọc Định Lượng</span>
<span class="material-symbols-outlined text-label-md">arrow_forward</span>
</a>
</div>"""

if old_pag.search(c):
    c = old_pag.sub(new_pag, c)
    print('Replaced fake pagination buttons with real CTA link in template!')

with open('templates/Baocaotoanbothitruong/code.html', 'w', encoding='utf-8') as f:
    f.write(c)

# 2. Update scripts/render_portal_overview.py
with open('scripts/render_portal_overview.py', 'r', encoding='utf-8') as f:
    r_code = f.read()

# Fix title substitution
r_code = r_code.replace(
    "html = re.sub(r'<title>.*?</title>', '<title>Vietnam Institutional Financial Intelligence Portal: Tổng Quan Thị Trường Chốt Phiên 28/10/2026</title>', html)",
    """if '<title>' in html:
    html = re.sub(r'<title>.*?</title>', '<title>Vietnam Institutional Financial Intelligence Portal: Tổng Quan Thị Trường Chốt Phiên 28/10/2026</title>', html)
else:
    html = html.replace('<head>', '<head><title>Vietnam Institutional Financial Intelligence Portal: Tổng Quan Thị Trường Chốt Phiên 28/10/2026</title>')"""
)

# Fix NVL link
r_code = r_code.replace('"link": "bat-dong-san.html"', '"link": "companies/NVL.html"')

# Fix core models links
r_code = r_code.replace('"link": "mbb-deepdive.html"', '"link": "companies/MBB.html"')
r_code = r_code.replace('"link": "hpg-deepdive.html"', '"link": "companies/HPG.html"')
r_code = r_code.replace('"link": "idc-deepdive.html"', '"link": "companies/IDC.html"')
r_code = r_code.replace('"link": "vhm-deepdive.html"', '"link": "companies/VHM.html"')

with open('scripts/render_portal_overview.py', 'w', encoding='utf-8') as f:
    f.write(r_code)

print('Updated scripts/render_portal_overview.py successfully!')
