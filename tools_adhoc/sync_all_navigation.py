import os
import glob
import re
import portal_layout

WORKSPACE_DIR = "/mnt/f/Project/stockvn"
REPORT_DIR = os.path.join(WORKSPACE_DIR, "report")
COMPANIES_DIR = os.path.join(REPORT_DIR, "companies")

# 1. Update root files
root_pages = [
    ("index.html", "index"),
    ("top-opportunities.html", "top-opportunities"),
    ("screener.html", "screener"),
    ("sectors.html", "sectors"),
    ("filings.html", "filings"),
    ("bat-dong-san.html", "bat-dong-san"),
    ("duoc-pham.html", "duoc-pham"),
    ("hpg-deepdive.html", "hpg-deepdive"),
    ("idc-deepdive.html", "idc-deepdive"),
    ("mbb-deepdive.html", "mbb-deepdive"),
    ("vhm-deepdive.html", "vhm-deepdive"),
]

updated_root = 0
for filename, page_id in root_pages:
    path = os.path.join(REPORT_DIR, filename)
    if not os.path.exists(path):
        continue
    with open(path, "r", encoding="utf-8") as f:
        c = f.read()

    new_sidebar = portal_layout.sidebar_html(active=page_id, prefix="")
    old_sidebar_re = re.compile(r'<aside class=\"pn-sidebar\"[\s\S]*?</aside>', re.MULTILINE)
    if old_sidebar_re.search(c):
        c = old_sidebar_re.sub(new_sidebar, c)
    else:
        # If not present, inject via portal_layout
        c = portal_layout.inject(c, active=page_id, prefix="")

    with open(path, "w", encoding="utf-8") as f:
        f.write(c)
    updated_root += 1

print(f"Synchronized sidebar navigation across {updated_root} root pages.")

# 2. Update company files in report/companies/
company_files = glob.glob(os.path.join(COMPANIES_DIR, "*.html"))
new_company_sidebar = portal_layout.sidebar_html(active=None, prefix="../")
old_sidebar_re = re.compile(r'<aside class=\"pn-sidebar\"[\s\S]*?</aside>', re.MULTILINE)

updated_companies = 0
for path in company_files:
    with open(path, "r", encoding="utf-8") as f:
        c = f.read()

    if old_sidebar_re.search(c):
        c = old_sidebar_re.sub(new_company_sidebar, c)
    else:
        c = portal_layout.inject(c, active=None, prefix="../")

    with open(path, "w", encoding="utf-8") as f:
        f.write(c)
    updated_companies += 1

print(f"Synchronized sidebar navigation across {updated_companies} company pages.")
