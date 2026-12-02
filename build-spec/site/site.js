/* 項目開發規格 docs 站：主題、側欄、本頁目錄 scrollspy、複製、搜尋。無相依套件。 */
(function () {
  "use strict";
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  // 快捷鍵提示：非 Mac 顯示 Ctrl K
  if (!/Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent)) $$(".search-btn kbd").forEach(function (k) { k.textContent = "Ctrl K"; });

  // 主題
  $("#theme-btn").addEventListener("click", function () {
    var dark = document.documentElement.dataset.theme !== "dark";
    if (dark) document.documentElement.dataset.theme = "dark"; else delete document.documentElement.dataset.theme;
    localStorage.setItem("spec-theme", dark ? "dark" : "light");
  });

  // 窄螢幕側欄
  var body = document.body, menuBtn = $("#menu-btn");
  function setMenu(open) {
    body.classList.toggle("nav-open", open);
    menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
  }
  menuBtn.addEventListener("click", function () { setMenu(!body.classList.contains("nav-open")); });
  $("#scrim").addEventListener("click", function () { setMenu(false); });
  var cur = $(".sidebar a.on");
  if (cur) cur.scrollIntoView({ block: "center" });

  // 標題錨點
  $$(".doc h2[id], .doc h3[id], .doc h4[id]").forEach(function (h) {
    var a = document.createElement("a");
    a.className = "anchor"; a.href = "#" + h.id; a.setAttribute("aria-label", "此節連結");
    a.textContent = "#";
    h.appendChild(a);
  });

  // 程式碼複製
  $$(".doc pre").forEach(function (pre) {
    var wrap = pre.parentElement;
    if (!wrap.classList.contains("sourceCode")) {
      wrap = document.createElement("div");
      pre.parentNode.insertBefore(wrap, pre); wrap.appendChild(pre);
    }
    wrap.classList.add("code-wrap");
    pre.tabIndex = 0;
    var b = document.createElement("button");
    b.type = "button"; b.className = "copy"; b.textContent = "複製";
    b.addEventListener("click", function () {
      var text = pre.innerText;
      var done = function () { b.textContent = "已複製"; setTimeout(function () { b.textContent = "複製"; }, 1400); };
      if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(done, fallback);
      else fallback();
      function fallback() {
        var ta = document.createElement("textarea"); ta.value = text; ta.style.position = "fixed"; ta.style.opacity = "0";
        document.body.appendChild(ta); ta.select();
        try { document.execCommand("copy"); done(); } catch (e) { b.textContent = "複製失敗"; }
        document.body.removeChild(ta);
      }
    });
    wrap.appendChild(b);
  });

  // 本頁目錄 scrollspy
  var tocLinks = $$(".toc a");
  if (tocLinks.length && "IntersectionObserver" in window) {
    var byId = {};
    tocLinks.forEach(function (a) { byId[a.dataset.id] = a; });
    var heads = tocLinks.map(function (a) { return document.getElementById(a.dataset.id); }).filter(Boolean);
    var visible = {};
    var setActive = function (id) {
      tocLinks.forEach(function (a) { a.classList.toggle("on", a.dataset.id === id); });
    };
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { visible[e.target.id] = e.isIntersecting; });
      // 取畫面中最上面那個可見標題；都不可見就取已捲過的最後一個
      var top = heads.find(function (h) { return visible[h.id]; });
      if (!top) {
        var passed = heads.filter(function (h) { return h.getBoundingClientRect().top < 80; });
        top = passed[passed.length - 1];
      }
      if (top) setActive(top.id);
    }, { rootMargin: "-72px 0px -60% 0px" });
    heads.forEach(function (h) { io.observe(h); });
  }

  // 搜尋
  var modal = $("#search-modal"), input = $("#search-input"), results = $("#search-results");
  var INDEX = window.SEARCH_INDEX || [], sel = 0, hits = [];
  function esc(s) { return s.replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  // 在原文上一次找出所有詞的位置，片段各自 escape 後再包 <mark>，不會切進 entity 或標籤
  function mark(s, terms) {
    var ts = terms.filter(Boolean).sort(function (a, b) { return b.length - a.length; });
    if (!ts.length) return esc(s);
    var re = new RegExp(ts.map(function (t) { return t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }).join("|"), "gi");
    var out = "", last = 0, m;
    while ((m = re.exec(s))) {
      out += esc(s.slice(last, m.index)) + "<mark>" + esc(m[0]) + "</mark>";
      last = m.index + m[0].length;
    }
    return out + esc(s.slice(last));
  }
  function snippet(x, terms) {
    var lx = x.toLowerCase(), pos = -1;
    terms.some(function (t) { pos = lx.indexOf(t); return pos >= 0; });
    if (pos < 0) return x.slice(0, 90);
    var a = Math.max(0, pos - 30);
    return (a > 0 ? "…" : "") + x.slice(a, a + 110) + (a + 110 < x.length ? "…" : "");
  }
  function search(q) {
    var terms = q.toLowerCase().split(/\s+/).filter(Boolean);
    if (!terms.length) return [];
    var scored = [];
    INDEX.forEach(function (d) {
      var t = d.t.toLowerCase(), x = d.x.toLowerCase(), s = 0;
      for (var i = 0; i < terms.length; i++) {
        var inT = t.indexOf(terms[i]) >= 0, inX = x.indexOf(terms[i]) >= 0;
        if (!inT && !inX) return;
        s += (inT ? 10 : 0) + Math.min(5, x.split(terms[i]).length - 1);
      }
      scored.push({ d: d, s: s });
    });
    scored.sort(function (a, b) { return b.s - a.s; });
    return scored.slice(0, 30).map(function (r) { return r.d; });
  }
  function render() {
    var q = input.value.trim(), terms = q.toLowerCase().split(/\s+/).filter(Boolean);
    hits = search(q); sel = 0;
    if (!q) { results.innerHTML = '<div class="sr-empty">輸入關鍵字，例如 <code>connectors.json</code>、<code>since_last_run</code>、退件</div>'; return; }
    if (!hits.length) { results.innerHTML = '<div class="sr-empty">找不到「' + esc(q) + '」</div>'; return; }
    results.innerHTML = hits.map(function (d, i) {
      return '<a role="option" class="sr' + (i === 0 ? " on" : "") + '" href="' + esc((window.SPEC_BASE || "") + d.u) + '"><span class="sr-p">' + esc(d.p) +
        '</span><span class="sr-t">' + mark(d.t, terms) + '</span><span class="sr-x">' + mark(snippet(d.x, terms), terms) + "</span></a>";
    }).join("");
  }
  function move(n) {
    var items = $$(".sr", results);
    if (!items.length) return;
    sel = (sel + n + items.length) % items.length;
    items.forEach(function (el, i) { el.classList.toggle("on", i === sel); el.setAttribute("aria-selected", i === sel); });
    items[sel].scrollIntoView({ block: "nearest" });
  }
  var lastFocus = null;
  function openSearch() { lastFocus = document.activeElement; modal.hidden = false; input.focus(); input.select(); render(); }
  function closeSearch() { modal.hidden = true; if (lastFocus) lastFocus.focus(); }
  $("#search-btn").addEventListener("click", openSearch);
  modal.addEventListener("click", function (e) { if (e.target === modal) closeSearch(); });
  results.addEventListener("click", function () { closeSearch(); });
  input.addEventListener("input", render);
  input.addEventListener("keydown", function (e) {
    if (e.isComposing || e.keyCode === 229) return;  // 注音／拼音選字中的 Enter、方向鍵不是要跳結果
    if (e.key === "ArrowDown") { e.preventDefault(); move(1); }
    else if (e.key === "ArrowUp") { e.preventDefault(); move(-1); }
    else if (e.key === "Enter") { var a = $$(".sr", results)[sel]; if (a) { closeSearch(); location.href = a.getAttribute("href"); } }
  });
  document.addEventListener("keydown", function (e) {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); modal.hidden ? openSearch() : closeSearch(); }
    else if (e.key === "/" && modal.hidden && !/input|textarea/i.test(document.activeElement.tagName)) { e.preventDefault(); openSearch(); }
    else if (e.key === "Escape") { if (!modal.hidden) closeSearch(); else setMenu(false); }
  });
})();
