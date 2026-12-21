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
    {"group": "Phân Hệ Thị Trường"},
    {"id": "index", "label": "Dòng Vốn Sankey", "href": "index.html", "icon": "hub"},
    {"id": "overview", "label": "Tổng Quan VN-Index", "href": "overview.html", "icon": "monitoring"},
    {"id": "screener", "label": "Bộ Lọc 1.522 Cổ Phiếu", "href": "screener.html", "icon": "filter_alt"},
    {"id": "top-opportunities", "label": "Top 10 Cơ Hội Biên An Toàn", "href": "top-opportunities.html",
     "icon": "military_tech", "tone": "pn-amber"},
    {"id": "top-risks", "label": "Top 10 Cảnh Báo Rủi Ro & Bẫy Nợ", "href": "top-risks.html",
     "icon": "warning", "tone": "pn-rose"},
    {"id": "filings", "label": "Kho Cáo Bạch & BCTC (16.546 file)", "href": "filings.html",
     "icon": "folder_open", "tone": "pn-cyan"},

    {"group": "Báo Cáo 20 Nhóm Ngành"},
    {"id": "sectors", "label": "Tổng Hợp 20 Ngành ICB", "href": "sectors.html", "icon": "query_stats"},
    {"id": "sec-bank", "label": "Ngân Hàng", "href": "sectors/bank.html", "icon": "account_balance"},
    {"id": "sec-real-estate", "label": "Bất Động Sản Dân Cư", "href": "sectors/real-estate.html", "icon": "apartment"},
    {"id": "sec-industrial-park", "label": "BĐS Khu Công Nghiệp", "href": "sectors/industrial-park.html", "icon": "factory"},
    {"id": "sec-steel", "label": "Thép & Kim Loại", "href": "sectors/steel.html", "icon": "construction"},
    {"id": "sec-pharma", "label": "Dược Phẩm & Y Tế", "href": "sectors/pharma.html", "icon": "medication"},
    {"id": "sec-oil-gas", "label": "Dầu Khí & Năng Lượng", "href": "sectors/oil-gas.html", "icon": "local_gas_station"},
    {"id": "sec-technology", "label": "Công Nghệ Thông Tin", "href": "sectors/technology.html", "icon": "terminal"},
    {"id": "sec-retail", "label": "Bán Lẻ & Tiêu Dùng", "href": "sectors/retail.html", "icon": "shopping_cart"},
    {"id": "sec-logistics", "label": "Vận Tải & Logistics", "href": "sectors/logistics.html", "icon": "directions_boat"},
    {"id": "sec-construction", "label": "Xây Dựng & Hạ Tầng", "href": "sectors/construction.html", "icon": "engineering"},
    {"id": "sec-building-materials", "label": "Xi Măng & VLXD", "href": "sectors/building-materials.html", "icon": "foundation"},
    {"id": "sec-food-beverage", "label": "Thực Phẩm & Đồ Uống", "href": "sectors/food-beverage.html", "icon": "restaurant"},
    {"id": "sec-power-energy", "label": "Điện & NL Tái Tạo", "href": "sectors/power-energy.html", "icon": "bolt"},
    {"id": "sec-chemicals", "label": "Hóa Chất & Phân Bón", "href": "sectors/chemicals.html", "icon": "science"},
    {"id": "sec-agriculture", "label": "Nông Nghiệp & Thủy Sản", "href": "sectors/agriculture.html", "icon": "set_meal"},
    {"id": "sec-textiles", "label": "Dệt May & Da Giày", "href": "sectors/textiles.html", "icon": "checkroom"},
    {"id": "sec-furniture", "label": "Gỗ & Nội Thất", "href": "sectors/furniture.html", "icon": "chair"},
    {"id": "sec-insurance", "label": "Bảo Hiểm", "href": "sectors/insurance.html", "icon": "shield"},
    {"id": "sec-water-env", "label": "Nước & Môi Trường", "href": "sectors/water-env.html", "icon": "water_drop"},
    {"id": "sec-other", "label": "Dịch Vụ & Đa Ngành Khác", "href": "sectors/other.html", "icon": "more_horiz"},
]

DEFAULT_STATUS = [("Hệ Thống", "HOẠT ĐỘNG"), ("Độ Bao Phủ", "1.522 Mã")]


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
        item_slug = item["href"].split("/")[-1].replace(".html", "")
        matches_active = (
            active == item["id"]
            or (active and active == item["id"].replace("sec-", ""))
            or (active and active == item_slug)
            or (active and active == item["href"])
        )
        is_active = " pn-active" if matches_active else ""
        target = f' target="{item["target"]}" rel="noopener"' if item.get("target") else ""
        aria_current = ' aria-current="page"' if is_active else ""
        parts.append(
            f'<a class="pn-link{tone}{is_active}" href="{prefix}{item["href"]}"{target}{aria_current}>'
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
    mcls = re.search(r'class="([^"]*)"', attrs)
    if mcls:
        classes = [c for c in mcls.group(1).split() if c != cls]
        classes.append(cls)
        joined = " ".join(classes)
        attrs = attrs.replace(mcls.group(0), f'class="{joined}"', 1)
    else:
        attrs = f'{attrs} class="{cls}"'
    return html[:m.start()] + f"<body{attrs}>" + html[m.end():]


def _ensure_head_assets(html, prefix):
    css = f'<link rel="stylesheet" href="{prefix}assets/portal-nav.css"/>'
    if "portal-nav.css" in html:
        css = ""
    symbols_js = f'<script src="{prefix}assets/portal-symbols.js" defer></script>'
    if "portal-symbols.js" in html:
        symbols_js = ""
    font = ""
    if "Material+Symbols+Outlined" not in html:
        font = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
                'family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap"/>')
    if css or symbols_js or font:
        html = html.replace("</head>", css + symbols_js + font + "</head>", 1)
    return html


def _ensure_header_search(html):
    """Ensure every page with a header has an active #pn-search input."""
    if 'id="pn-search"' in html:
        return html

    # Case 1: Header already has the search input (e.g. 26 core company pages), but lacks id="pn-search"
    if 'placeholder="Gõ mã CP' in html:
        return re.sub(
            r'<input\s+([^>]*?)placeholder="Gõ mã CP',
            r'<input id="pn-search" \1placeholder="Gõ mã CP',
            html,
            count=1,
        )

    # Case 2: Header has justify-between and 2 top-level divs (sectors, screener, top-10, filings, lightweight companies)
    m = re.search(r'(<header[^>]*class="[^"]*justify-between[^"]*"[^>]*>)(.*?)(</header>)', html, re.DOTALL)
    if not m:
        return html

    h_open, h_body, h_close = m.group(1), m.group(2), m.group(3)
    divs = []
    depth = 0
    start = -1
    for tm in re.finditer(r'</?div\b[^>]*>', h_body):
        tag = tm.group(0)
        if not tag.startswith('</'):
            if depth == 0:
                start = tm.start()
            depth += 1
        else:
            depth -= 1
            if depth == 0 and start != -1:
                divs.append((start, tm.end()))
                start = -1

    if len(divs) >= 2:
        widget = (
            '<div class="relative hidden sm:flex items-center mx-4">'
            '<span class="material-symbols-outlined absolute left-2 text-on-surface-variant text-base pointer-events-none">search</span>'
            '<input id="pn-search" class="w-48 sm:w-64 xl:w-80 h-7 pl-8 pr-16 bg-surface-container-low text-on-surface placeholder:text-on-surface-variant/60 font-body-sm text-xs rounded border border-outline-variant/30 focus:outline-none focus:border-primary transition-colors" placeholder="Gõ mã CP (VD: HPG, MBB) hoặc Ngành..." type="text"/>'
            '<span class="pn-search-kbd">Ctrl+K</span>'
            '</div>'
        )
        insert_pos = divs[1][0]
        new_h_body = h_body[:insert_pos] + widget + '\n      ' + h_body[insert_pos:]
        return html[:m.start()] + h_open + new_h_body + h_close + html[m.end():]

    return html


def inject(html, active=None, prefix="", terminal=False, status_rows=None, force=False):
    """Replace any page-local navigation with the canonical one.

    If force=True, replaces existing navigation chrome with the canonical one.
    """
    if LAYOUT_MARKER in html:
        if not force:
            return html
        html = html.replace(LAYOUT_MARKER, "")
        html = re.sub(r'<button class="pn-burger"[^>]*>.*?</button>', '', html, flags=re.DOTALL)
        html = re.sub(r'<div class="pn-overlay"[^>]*></div>', '', html)
        html = re.sub(r'<aside class="pn-sidebar"[^>]*>.*?</aside>', '', html, flags=re.DOTALL)

    # 1. Drop every legacy navigation implementation.
    html = re.sub(r'<aside\b[^>]*>.*?</aside>', '', html, flags=re.DOTALL)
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

    # 2b. Header search widget.
    html = _ensure_header_search(html)

    # 3. Body class + canonical chrome.
    body_class = "pn-terminal" if terminal else "pn-has-sidebar"
    html = _add_body_class(html, body_class)
    m = re.search(r"<body[^>]*>", html)
    if m:
        chrome = LAYOUT_MARKER + drawer_html(active, prefix, status_rows)
        html = html[:m.end()] + chrome + html[m.end():]

    # 4. Behaviour script (after the page's own inline data scripts).
    # Drop copies left by earlier runs first: a re-run must not append a second
    # tag, and earlier insert-only runs already left up to ten per page.
    js = f'<script src="{prefix}assets/portal-nav.js" defer></script>'
    html = html.replace(js, "")
    if "</body>" in html:
        html = html.replace("</body>", js + "</body>", 1)
    return html
