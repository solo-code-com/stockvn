"""
Single source of truth for the portal chrome (sidebar, mobile drawer, ticker
inspector) shared by every generated page.

Why this module exists
----------------------
Before it, four different navigation systems were emitted by six generators:
`index.html` used one aside markup, `screener/sectors/filings/top-opportunities`
used a second, the deep-dive pages had no sidebar at all (a horizontal
`portal-nav-bar` instead) and `companies/*.html` used a fourth. Labels, links and
active states drifted apart on every build.

Every generator now ends with `portal_layout.inject(html, active=<page id>,
prefix=<"" | "../">)` and gets byte-identical navigation.

Assets: `report/assets/portal-nav.css` and `report/assets/portal-nav.js` are
static files (like `report/assets/tailwind.js`) and are not generated.
"""

import json
import math
import re

LAYOUT_MARKER = "<!-- pn-layout:v1 -->"

# Canonical navigation. Order, labels, icons and hrefs are defined once.
NAV = [
    {"group": "Phân Hệ Giao Dịch"},
    {"id": "index", "label": "Tổng Quan VN-Index", "href": "index.html", "icon": "monitoring"},
    {"id": "top-opportunities", "label": "Top Cơ Hội Định Lượng", "href": "top-opportunities.html",
     "icon": "military_tech", "tone": "pn-amber"},
    {"id": "screener", "label": "Lọc Định Lượng CANSLIM", "href": "screener.html", "icon": "filter_alt"},
    {"id": "sectors", "label": "Chu Kỳ Ngành ICB", "href": "sectors.html", "icon": "query_stats"},
    {"id": "filings", "label": "Kho Cáo Bạch & BCTC", "href": "filings.html",
     "icon": "folder_open", "tone": "pn-cyan"},
    {"group": "Báo Cáo Chuyên Sâu"},
    {"id": "hpg-deepdive", "label": "Hòa Phát (HPG)", "href": "companies/HPG.html", "icon": "factory"},
    {"id": "mbb-deepdive", "label": "MBB (Ngân Hàng)", "href": "companies/MBB.html", "icon": "account_balance"},
    {"id": "vhm-deepdive", "label": "Vinhomes (VHM)", "href": "companies/VHM.html", "icon": "apartment"},
    {"id": "idc-deepdive", "label": "IDICO (IDC)", "href": "companies/IDC.html", "icon": "warehouse"},
    {"id": "bat-dong-san", "label": "Bất Động Sản (75)", "href": "bat-dong-san.html", "icon": "domain"},
    {"id": "duoc-pham", "label": "Dược Phẩm (17)", "href": "duoc-pham.html", "icon": "medication"},
    {"group": "Dữ Liệu"},
    {"id": "ssot", "label": "Đối Soát Dữ Liệu SSOT", "href": "data/valuation_registry.csv",
     "icon": "verified_user", "target": "_blank"},
]

DEFAULT_STATUS = [("SSOT", "READY"), ("Buffer Sync", "99.98%")]


# ---------------------------------------------------------------------------
# Value formatting — always from SSOT, never estimated
# ---------------------------------------------------------------------------
def _is_num(value):
    if value is None:
        return False
    try:
        return not math.isnan(float(value))
    except (TypeError, ValueError):
        return False


def fmt_int(value, suffix=" đ"):
    return f"{int(round(float(value))):,}{suffix}".replace(",", ".") if _is_num(value) else None


def fmt_pct(value, digits=1):
    return f"{float(value) * 100:+.{digits}f}%" if _is_num(value) else None


def fmt_x(value, digits=1):
    return f"{float(value):.{digits}f}x" if _is_num(value) else None


def fmt_num(value, digits=2):
    return f"{float(value):.{digits}f}" if _is_num(value) else None


def ticker_payload(ticker, name, exchange, sector_name, link, filings,
                   price=None, fv_base=None, mos=None, pe=None, pb=None, bvps=None,
                   risk=None, risk_label="Z''-Score", invalidation=None,
                   signal=None, has_model=False, flags=None):
    """Build one inspector entry. Missing numbers stay None so the UI shows "—"."""
    return {
        "ticker": ticker,
        "name": f"{name} ({exchange})" if name else (exchange or ""),
        "exchange": f"{exchange or '—'} · {sector_name or '—'}",
        "price": fmt_int(price),
        "fv_base": fmt_int(fv_base),
        "mos": fmt_pct(mos),
        "mos_pos": (float(mos) >= 0) if _is_num(mos) else None,
        "pe": fmt_x(pe),
        "pb": fmt_x(pb, 2),
        "bvps": fmt_int(bvps),
        "risk": risk if risk else None,
        "risk_label": risk_label,
        "invalidation": fmt_int(invalidation),
        "signal": signal or "CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI",
        "has_model": bool(has_model),
        "flags": flags or "",
        "link": link,
        "filings": filings,
    }


# ---------------------------------------------------------------------------
# Markup
# ---------------------------------------------------------------------------
def sidebar_html(active=None, prefix="", status_rows=None):
    rows = status_rows or DEFAULT_STATUS
    parts = [
        '<aside class="pn-sidebar" id="pn-sidebar" aria-label="Điều hướng chính">',
        '<div class="pn-sidebar-inner">',
        '<div class="pn-brand">',
        '<span class="material-symbols-outlined">analytics</span>',
        '<span class="pn-brand-text">Workspace Terminal</span>',
        "</div>",
    ]
    nav_open = False
    for item in NAV:
        if "group" in item:
            if nav_open:
                parts.append("</nav>")
                nav_open = False
            parts.append(f'<div class="pn-group">{item["group"]}</div>')
            continue
        if not nav_open:
            parts.append('<nav class="pn-nav">')
            nav_open = True
        tone = f' {item["tone"]}' if item.get("tone") else ""
        is_active = " pn-active" if item["id"] == active else ""
        target = f' target="{item["target"]}" rel="noopener"' if item.get("target") else ""
        parts.append(
            f'<a class="pn-link{tone}{is_active}" href="{prefix}{item["href"]}"{target}>'
            f'<span class="material-symbols-outlined">{item["icon"]}</span>'
            f'<span class="pn-link-text">{item["label"]}</span></a>'
        )
    if nav_open:
        parts.append("</nav>")
    parts.append("</div>")

    parts.append('<div class="pn-status">')
    for idx, (label, value) in enumerate(rows):
        parts.append(f'<div class="pn-status-row"><span>{label}</span><b>{value}</b></div>')
        if idx == 0:
            parts.append('<div class="pn-status-bar"><span></span></div>')
    parts.append("</div>")
    parts.append("</aside>")
    return "".join(parts)


def drawer_html(active=None, prefix="", status_rows=None):
    return (
        '<button class="pn-burger" id="pn-burger" type="button" aria-label="Mở menu điều hướng" '
        'aria-controls="pn-sidebar" aria-expanded="false">'
        '<span class="material-symbols-outlined">menu</span></button>'
        '<div class="pn-overlay" id="pn-overlay"></div>'
        + sidebar_html(active, prefix, status_rows)
    )


def tickers_script(data):
    return (
        "<script>window.__VFI_TICKERS__="
        + json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        + ";</script>"
    )


# ---------------------------------------------------------------------------
# HTML surgery helpers
# ---------------------------------------------------------------------------
def _strip_tag_block(html, open_tag, close_tag):
    """Remove the first <open_tag ...> ... <close_tag> block."""
    start = html.find(open_tag)
    if start == -1:
        return html
    end = html.find(close_tag, start)
    if end == -1:
        return html
    return html[:start] + html[end + len(close_tag):]


def _strip_div_by_id(html, element_id):
    """Remove a div by id, counting nested <div> so the closing tag is correct."""
    m = re.search(r'<div[^>]*\bid="' + re.escape(element_id) + r'"', html)
    if not m:
        return html
    start = m.start()
    depth = 0
    for token in re.finditer(r"</?div\b", html[start:]):
        if token.group(0) == "</div":
            depth -= 1
            if depth == 0:
                end = html.find(">", start + token.end()) + 1
                return html[:start] + html[end:]
        else:
            depth += 1
    return html


def _add_body_class(html, cls):
    m = re.search(r"<body([^>]*)>", html)
    if not m:
        return html
    attrs = m.group(1)
    if re.search(r'\bclass="', attrs):
        attrs = re.sub(r'class="([^"]*)"', lambda mm: f'class="{mm.group(1)} {cls}"', attrs, count=1)
    else:
        attrs = f'{attrs} class="{cls}"'
    return html[:m.start()] + f"<body{attrs}>" + html[m.end():]


def _ensure_head_assets(html, prefix):
    css = f'<link rel="stylesheet" href="{prefix}assets/portal-nav.css"/>'
    if "portal-nav.css" in html:
        css = ""
    font = ""
    if "Material+Symbols+Outlined" not in html:
        font = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
                'family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap"/>')
    if css or font:
        html = html.replace("</head>", css + font + "</head>", 1)
    return html


def inject(html, active=None, prefix="", terminal=False, status_rows=None):
    """Replace any page-local navigation with the canonical one.

    Idempotent: a second call on already-injected HTML returns it unchanged.
    """
    if LAYOUT_MARKER in html:
        return html

    # 1. Drop every legacy navigation implementation.
    html = _strip_tag_block(html, "<aside", "</aside>")
    html = _strip_tag_block(html, '<nav class="portal-nav-bar"', "</nav>")
    html = _strip_tag_block(html, '<nav class="hidden xl:flex', "</nav>")
    html = _strip_div_by_id(html, "quick-inspector")
    html = html.replace("<!-- Quick Summary Modal Overlay (Simulated Inspector for MBB) -->", "")
    html = html.replace("<!-- SIDEBAR NAVIGATION -->", "")
    # Legacy per-page inspector script (superseded by assets/portal-nav.js)
    html = re.sub(
        r"<script>\s*\(function\(\)\s*\{\s*const inspector = document\.getElementById\('quick-inspector'\);.*?</script>",
        "", html, flags=re.DOTALL)

    # 2. Head assets.
    html = _ensure_head_assets(html, prefix)

    # 3. Body class + canonical chrome.
    body_class = "pn-terminal" if terminal else "pn-has-sidebar"
    html = _add_body_class(html, body_class)
    m = re.search(r"<body[^>]*>", html)
    if m:
        chrome = LAYOUT_MARKER + drawer_html(active, prefix, status_rows)
        html = html[:m.end()] + chrome + html[m.end():]

    # 4. Behaviour script (after the page's own inline data scripts).
    js = f'<script src="{prefix}assets/portal-nav.js" defer></script>'
    if "</body>" in html:
        html = html.replace("</body>", js + "</body>", 1)
    return html
