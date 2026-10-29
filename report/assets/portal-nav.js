(function () {
  "use strict";

  /* ---------------- Mobile drawer ---------------- */
  var sidebar = document.querySelector(".pn-sidebar");
  var burger = document.getElementById("pn-burger");
  var overlay = document.getElementById("pn-overlay");

  function closeDrawer() {
    if (!sidebar) return;
    sidebar.classList.remove("pn-open");
    if (overlay) overlay.classList.remove("pn-open");
    if (burger) burger.setAttribute("aria-expanded", "false");
  }
  function toggleDrawer() {
    if (!sidebar) return;
    var open = sidebar.classList.toggle("pn-open");
    if (overlay) overlay.classList.toggle("pn-open", open);
    if (burger) burger.setAttribute("aria-expanded", open ? "true" : "false");
  }
  if (burger) burger.addEventListener("click", toggleDrawer);
  if (overlay) overlay.addEventListener("click", closeDrawer);

  /* ---------------- Ticker inspector ---------------- */
  var data = window.__VFI_TICKERS__ || {};

  /* Promote data-ticker from a label span to its clickable host tile/row. */
  function promote() {
    Array.prototype.forEach.call(document.querySelectorAll("[data-ticker]"), function (node) {
      var host = node.closest(".cursor-pointer") || node.closest("tr");
      if (host && host !== node && !host.hasAttribute("data-ticker")) {
        host.setAttribute("data-ticker", node.getAttribute("data-ticker"));
        if (host.tagName === "TR") host.classList.add("cursor-pointer");
      }
    });
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", promote);
  } else {
    promote();
  }
  var ins = null;
  var backdrop = null;

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.textContent = text;
    return n;
  }

  function buildInspector() {
    backdrop = el("div", "pn-ins-backdrop");
    backdrop.id = "pn-ins-backdrop";
    ins = el("div", "pn-ins");
    ins.id = "pn-ins";
    ins.setAttribute("role", "dialog");
    ins.setAttribute("aria-modal", "true");
    ins.setAttribute("aria-label", "Tóm tắt định lượng cổ phiếu");
    document.body.appendChild(backdrop);
    document.body.appendChild(ins);
    backdrop.addEventListener("click", closeInspector);
  }

  function cell(label, value, tone) {
    var c = el("div", "pn-ins-cell");
    c.appendChild(el("span", null, label));
    var b = el("b", tone || null, value);
    c.appendChild(b);
    return c;
  }

  function closeInspector() {
    if (!ins) return;
    ins.classList.remove("pn-open");
    if (backdrop) backdrop.classList.remove("pn-open");
  }

  function openInspector(ticker) {
    var d = data[ticker];
    if (!d) return false;
    if (!ins) buildInspector();

    ins.textContent = "";

    var head = el("div", "pn-ins-head");
    var idBox = el("div", "pn-ins-id");
    idBox.appendChild(el("div", "pn-ins-badge", d.ticker));
    var nameBox = el("div");
    nameBox.appendChild(el("div", "pn-ins-ticker", d.ticker));
    nameBox.appendChild(el("div", "pn-ins-name", d.name || ""));
    idBox.appendChild(nameBox);
    head.appendChild(idBox);

    var close = el("button", "pn-ins-close");
    close.type = "button";
    close.setAttribute("aria-label", "Đóng");
    var _csp = document.createElement('span'); _csp.className = 'material-symbols-outlined'; _csp.textContent = 'close'; close.appendChild(_csp);
    close.addEventListener("click", closeInspector);
    head.appendChild(close);
    ins.appendChild(head);

    var grid = el("div", "pn-ins-grid");
    grid.appendChild(cell("Giá hiện tại", d.price || "—"));
    grid.appendChild(cell("Giá trị nội tại (Base)", d.fv_base || "—"));
    grid.appendChild(cell("Biên MOS", d.mos || "—", d.mos_pos === true ? "pn-pos" : (d.mos_pos === false ? "pn-neg" : null)));
    grid.appendChild(cell("P/E", d.pe || "—"));
    grid.appendChild(cell("P/B", d.pb || "—"));
    grid.appendChild(cell("BVPS", d.bvps || "—"));
    grid.appendChild(cell(d.risk_label || "Z''-Score", d.risk || "—"));
    grid.appendChild(cell("Ngưỡng vô hiệu", d.invalidation || "—"));
    grid.appendChild(cell("Sàn / Ngành", d.exchange || "—"));
    ins.appendChild(grid);

    ins.appendChild(el("span", "pn-ins-signal", d.signal || "CHƯA CÓ TÍN HIỆU: GIÁ TRỊ NỘI TẠI CHƯA ĐƯỢC TÍNH LẠI"));

    if (!d.has_model) {
      ins.appendChild(el("p", "pn-ins-note", "Mã chưa có dòng trong SSOT valuation_registry — các ô định giá để trống theo nguyên tắc không ước lượng thay."));
    } else if (d.flags) {
      ins.appendChild(el("p", "pn-ins-note", "Cờ dữ liệu: " + d.flags));
    }

    var actions = el("div", "pn-ins-actions");
    if (d.link) {
      var a = el("a", null);
      a.href = d.link;
      var _asp = document.createElement('span'); _asp.className = 'material-symbols-outlined'; _asp.style.fontSize = '15px'; _asp.textContent = 'description'; a.appendChild(_asp); a.appendChild(document.createTextNode(' Báo cáo chi tiết'));
      actions.appendChild(a);
    }
    if (d.filings) {
      var f = el("a", "pn-secondary");
      f.href = d.filings;
      var _fsp = document.createElement('span'); _fsp.className = 'material-symbols-outlined'; _fsp.style.fontSize = '15px'; _fsp.textContent = 'folder_open'; f.appendChild(_fsp); f.appendChild(document.createTextNode(' Hồ sơ BCTC'));
      actions.appendChild(f);
    }
    if (actions.childNodes.length) ins.appendChild(actions);

    ins.classList.add("pn-open");
    if (backdrop) backdrop.classList.add("pn-open");
    close.focus();
    return true;
  }

  /* Delegated: any element carrying data-ticker opens the summary. */
  document.addEventListener("click", function (e) {
    // If the user clicked directly on or inside a link with an href, allow normal navigation!
    if (e.target.closest("a[href]")) {
      return;
    }
    // If user clicked on a button or inside a button with its own handler, do not hijack
    if (e.target.closest("button") && !e.target.closest(".pn-ins-trigger")) {
      return;
    }
    var target = e.target.closest ? e.target.closest("[data-ticker]") : null;
    if (!target) return;
    if (e.target.closest(".pn-ins")) return;
    var ticker = target.getAttribute("data-ticker");
    if (!ticker) return;
    if (openInspector(ticker)) {
      e.preventDefault();
    }
  });

  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    closeInspector();
    closeDrawer();
  });

  /* ---------------- Header search ---------------- */
  var searchInput = document.getElementById("pn-search");
  if (searchInput) {
    searchInput.addEventListener("keydown", function (e) {
      if (e.key !== "Enter") return;
      var q = searchInput.value.trim();
      window.location.href = "screener.html" + (q ? "?search=" + encodeURIComponent(q) : "");
    });
  }

  /* Promote data-ticker from the label span to the whole clickable tile/row. */
  Array.prototype.forEach.call(document.querySelectorAll("[data-ticker]"), function (node) {
    var host = node.closest(".cursor-pointer") || node.closest("tr");
    if (host && !host.hasAttribute("data-ticker")) {
      host.setAttribute("data-ticker", node.getAttribute("data-ticker"));
    }
  });

  /* Close the drawer after following an in-page link on mobile. */
  if (sidebar) {
    sidebar.addEventListener("click", function (e) {
      if (e.target.closest("a") && window.innerWidth < 1024) closeDrawer();
    });
  }
})();
