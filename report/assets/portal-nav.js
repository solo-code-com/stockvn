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

  /* ---------------- Header search & autocomplete ---------------- */
  function initHeaderSearch() {
    var searchInput = document.getElementById("pn-search");
    if (!searchInput) {
      searchInput = document.querySelector(
        'header input[type="text"], header input[type="search"], input[placeholder*="mã CP"], input[placeholder*="Mã CP"], input[placeholder*="Tìm kiếm"], input[placeholder*="Search"]'
      );
      if (searchInput && !searchInput.id) {
        searchInput.id = "pn-search";
      }
    }
    if (!searchInput) return;

    // Detect subdirectory prefix ('../' for companies/* and sectors/*)
    var isSub =
      window.location.pathname.indexOf("/companies/") !== -1 ||
      window.location.pathname.indexOf("/sectors/") !== -1 ||
      !!document.querySelector('script[src*="../assets/portal-nav.js"]') ||
      !!document.querySelector('link[href*="../assets/portal-nav.css"]');
    var prefix = isSub ? "../" : "";

    var wrap = searchInput.parentElement;
    if (wrap) {
      var computedPos = window.getComputedStyle ? window.getComputedStyle(wrap).position : "";
      if (computedPos === "static" || !computedPos) {
        wrap.style.position = "relative";
      }
      wrap.classList.add("pn-search-wrap");
    }

    var dropdown = document.getElementById("pn-search-dropdown");
    if (!dropdown && wrap) {
      dropdown = document.createElement("div");
      dropdown.id = "pn-search-dropdown";
      dropdown.className = "pn-search-dropdown";
      wrap.appendChild(dropdown);
    }

    var selectedIndex = -1;
    var currentItems = [];

    function normalizeStr(s) {
      if (!s) return "";
      return s
        .toLowerCase()
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .replace(/đ/g, "d")
        .trim();
    }

    function closeDropdown() {
      if (dropdown) {
        dropdown.classList.remove("pn-open");
        dropdown.innerHTML = "";
      }
      selectedIndex = -1;
      currentItems = [];
    }

    function navigate(url) {
      if (url) {
        window.location.href = url;
      }
    }

    function executeSearch(rawQuery) {
      var q = (rawQuery || searchInput.value || "").trim();
      if (!q) {
        navigate(prefix + "screener.html");
        return;
      }

      var qUpper = q.toUpperCase();
      var qNorm = normalizeStr(q);

      // 1. If currently highlighted dropdown item
      if (selectedIndex >= 0 && currentItems[selectedIndex]) {
        navigate(currentItems[selectedIndex].url);
        return;
      }

      // 2. Check exact ticker match
      var symbols = window.__PORTAL_SYMBOLS__ || [];
      var exactStock = symbols.find(function (item) {
        return item.s.toUpperCase() === qUpper;
      });
      if (exactStock) {
        navigate(prefix + "companies/" + exactStock.s + ".html");
        return;
      }

      // If query looks like a ticker (3-4 alphanumeric letters) and we have no exact match in symbols,
      // it might still be a ticker page
      if (/^[A-Za-z0-9]{3,4}$/.test(q) && symbols.length === 0) {
        navigate(prefix + "companies/" + qUpper + ".html");
        return;
      }

      // 3. Check sector match
      var sectors = window.__PORTAL_SECTORS__ || [];
      var matchedSector = sectors.find(function (sec) {
        var secNorm = normalizeStr(sec.name);
        var kwNorm = normalizeStr(sec.kw);
        return secNorm.indexOf(qNorm) !== -1 || kwNorm.indexOf(qNorm) !== -1 || qNorm.indexOf(sec.slug) !== -1;
      });
      if (matchedSector) {
        navigate(prefix + "sectors/" + matchedSector.slug + ".html");
        return;
      }

      // 4. Default: screener search
      navigate(prefix + "screener.html?search=" + encodeURIComponent(q));
    }

    function renderDropdown(q) {
      if (!dropdown) return;
      var raw = q.trim();
      if (!raw || raw.length < 1) {
        closeDropdown();
        return;
      }

      var qUpper = raw.toUpperCase();
      var qNorm = normalizeStr(raw);

      var symbols = window.__PORTAL_SYMBOLS__ || [];
      var sectors = window.__PORTAL_SECTORS__ || [];

      // Match sectors
      var matchingSectors = [];
      for (var i = 0; i < sectors.length; i++) {
        var sec = sectors[i];
        var sNameNorm = normalizeStr(sec.name);
        var sKwNorm = normalizeStr(sec.kw);
        if (sNameNorm.indexOf(qNorm) !== -1 || sKwNorm.indexOf(qNorm) !== -1) {
          matchingSectors.push(sec);
          if (matchingSectors.length >= 3) break;
        }
      }

      // Match stocks
      // Priority: 1) startsWith ticker, 2) includes ticker, 3) includes name
      var startsWithTicker = [];
      var includesTicker = [];
      var includesName = [];

      for (var j = 0; j < symbols.length; j++) {
        var sym = symbols[j];
        var sUpper = sym.s.toUpperCase();
        var nNorm = normalizeStr(sym.n);

        if (sUpper.startsWith(qUpper)) {
          startsWithTicker.push(sym);
        } else if (sUpper.indexOf(qUpper) !== -1) {
          includesTicker.push(sym);
        } else if (nNorm.indexOf(qNorm) !== -1) {
          includesName.push(sym);
        }

        if (startsWithTicker.length >= 8) break;
      }

      var matchedStocks = startsWithTicker.concat(includesTicker).concat(includesName).slice(0, 8);

      if (matchingSectors.length === 0 && matchedStocks.length === 0) {
        dropdown.innerHTML =
          '<div style="padding: 12px; font-size: 11px; color: var(--pn-muted); text-align: center;">Không tìm thấy mã hoặc ngành phù hợp cho &ldquo;' +
          raw.replace(/</g, "&lt;").replace(/>/g, "&gt;") +
          '&rdquo;</div>' +
          '<div class="pn-search-footer"><span>Nhấn Enter để tìm trong Screener</span><a href="' +
          prefix +
          "screener.html?search=" +
          encodeURIComponent(raw) +
          '">Bộ lọc →</a></div>';
        dropdown.classList.add("pn-open");
        currentItems = [{ url: prefix + "screener.html?search=" + encodeURIComponent(raw) }];
        selectedIndex = -1;
        return;
      }

      var html = "";
      currentItems = [];

      if (matchingSectors.length > 0) {
        html += '<div class="pn-search-section-title">Ngành / Lĩnh vực (' + matchingSectors.length + ')</div>';
        for (var si = 0; si < matchingSectors.length; si++) {
          var secItem = matchingSectors[si];
          var secUrl = prefix + "sectors/" + secItem.slug + ".html";
          currentItems.push({ url: secUrl, type: "sector" });
          html +=
            '<a class="pn-search-item" data-index="' +
            (currentItems.length - 1) +
            '" href="' +
            secUrl +
            '">' +
            '<span class="pn-search-badge pn-badge-sector"><span class="material-symbols-outlined">' +
            (secItem.icon || "category") +
            '</span></span>' +
            '<span class="pn-search-name">' +
            secItem.name +
            '</span>' +
            '<span class="pn-search-meta">Ngành</span>' +
            '</a>';
        }
      }

      if (matchedStocks.length > 0) {
        html += '<div class="pn-search-section-title">Cổ phiếu (' + matchedStocks.length + ')</div>';
        for (var mi = 0; mi < matchedStocks.length; mi++) {
          var st = matchedStocks[mi];
          var stUrl = prefix + "companies/" + st.s + ".html";
          currentItems.push({ url: stUrl, type: "stock" });
          html +=
            '<a class="pn-search-item" data-index="' +
            (currentItems.length - 1) +
            '" href="' +
            stUrl +
            '">' +
            '<span class="pn-search-badge">' +
            st.s +
            '</span>' +
            '<span class="pn-search-name">' +
            st.n +
            '</span>' +
            '<span class="pn-search-meta">' +
            (st.e || "") +
            (st.sec ? " · " + st.sec : "") +
            '</span>' +
            '</a>';
        }
      }

      html +=
        '<div class="pn-search-footer"><span>Nhấn Enter để chọn · Esc để đóng</span><a href="' +
        prefix +
        "screener.html?search=" +
        encodeURIComponent(raw) +
        '">Xem trên Screener →</a></div>';

      dropdown.innerHTML = html;
      dropdown.classList.add("pn-open");
      selectedIndex = -1;

      // Attach click events on dropdown items
      var itemEls = dropdown.querySelectorAll(".pn-search-item");
      Array.prototype.forEach.call(itemEls, function (el) {
        el.addEventListener("mousedown", function (e) {
          e.preventDefault();
          var idx = parseInt(el.getAttribute("data-index"), 10);
          if (currentItems[idx]) {
            navigate(currentItems[idx].url);
          }
        });
      });
    }

    function updateSelection(delta) {
      if (!dropdown || !dropdown.classList.contains("pn-open") || currentItems.length === 0) return;
      var itemEls = dropdown.querySelectorAll(".pn-search-item");
      if (itemEls.length === 0) return;

      if (selectedIndex >= 0 && itemEls[selectedIndex]) {
        itemEls[selectedIndex].classList.remove("pn-selected");
      }

      selectedIndex += delta;
      if (selectedIndex < 0) selectedIndex = itemEls.length - 1;
      if (selectedIndex >= itemEls.length) selectedIndex = 0;

      if (itemEls[selectedIndex]) {
        itemEls[selectedIndex].classList.add("pn-selected");
        itemEls[selectedIndex].scrollIntoView({ block: "nearest" });
      }
    }

    // Input event listeners
    var debounceTimer = null;
    searchInput.addEventListener("input", function () {
      if (debounceTimer) clearTimeout(debounceTimer);
      debounceTimer = setTimeout(function () {
        renderDropdown(searchInput.value);
      }, 120);
    });

    searchInput.addEventListener("focus", function () {
      if (searchInput.value.trim().length > 0) {
        renderDropdown(searchInput.value);
      }
    });

    searchInput.addEventListener("blur", function () {
      setTimeout(closeDropdown, 250);
    });

    searchInput.addEventListener("keydown", function (e) {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        updateSelection(1);
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        updateSelection(-1);
      } else if (e.key === "Escape") {
        closeDropdown();
      } else if (e.key === "Enter") {
        e.preventDefault();
        executeSearch();
      }
    });

    // Global shortcut Ctrl+K / Cmd+K
    document.addEventListener("keydown", function (e) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        searchInput.focus();
        searchInput.select();
        if (searchInput.value.trim().length > 0) {
          renderDropdown(searchInput.value);
        }
      }
    });

    // Click outside closes dropdown
    document.addEventListener("click", function (e) {
      if (dropdown && wrap && !wrap.contains(e.target)) {
        closeDropdown();
      }
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initHeaderSearch);
  } else {
    initHeaderSearch();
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
