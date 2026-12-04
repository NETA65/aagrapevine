/* The Missing Titles builder on /games/missing-titles/ (src/pages/games-missing-titles.njk): the page's Alpine
   component, "titlesBuilder". The game's logic — the books' pool (one a group), the settings, the seeded draw, every
   page measured in inches — is missing-titles-core.js (window.GVTitles, loaded just before this file;
   tests/test_r40_missing_titles.py); what every game shares is games-core.js (window.GVGames) and games-ui.js
   (window.GVGamesUI: storage, the link, printing, the live region). This file is the screen:
     · the settings form (four groups: the books, the game, how many, on paper), every change normalized by
       GVTitles.normalize and drawn at once in the preview — the typed title and instructions a moment after the last
       key (TYPE_WAIT);
     · the preview: the real page (the same DOM that prints), in inches and points, scaled to its column
       (GVGamesUI.fitPaper; no taller than the window leaves it where the column sticks beside the settings), with
       "Page 3 of 8 · title cards" and previous / next through every page that prints (the answer key included);
     · the fit: the core lays each page out from ESTIMATED text widths (a little wider than the fonts); here each page
       is measured once drawn and, where a word still sticks out, made to fit — a list or a title card a half point
       smaller (never under GVTitles.MIN_PT, 7 pt), the covers of a sheet or the cards of a memory page a little
       smaller (fitPage) — so a page never runs onto a second one, and nothing is cut off at its foot; the instructions
       on two lines at most (GVGamesUI.twoLines; the line under their box says what is left out: introNote) and the
       Meetings & contact strip (GVGamesUI.contactStrip, fitInfo; settings.info) in the box the core kept free for it
       — across the page over the small print, at the right of the list, or in a column at the right —, the same in the
       preview and on paper (while the owner requires it on every printed page — settings.infoAlways, GVGamesUI.infoAlways
       in the core's base — the answer keys and every page of cards have one too);
     · printing: "Print or save as PDF" fills #mtl-print (.gm-print) with every page, fits them and hands them to
       GVGamesUI.print, which waits for every cover to decode (img.decode) and the fonts before it calls
       window.print(); the browser's own Print (Ctrl+P, the menu: GVGamesUI.watchPrint) makes the same pages at once
       — the covers the pages print are fetched ahead (warm) so they are there for it too; afterprint empties
       the container;
     · the link: "Copy a link to these settings" puts them in the address's #hash (GVTitles.encode) and copies it; a
       page opened with one makes the very same pages (GVTitles.fromHash); while the address holds a link it follows
       every change (history.replaceState);
     · memory: the last settings in this browser (GVGamesUI.storage "gv-games:missing-titles": { v, page, s }); a
       first visit's game code is kept at once; everything works without storage (a private window, storage blocked).
       The sheet language comes back only on the page language it was chosen on;
     · "Start over" asks first, in the page, then forgets it all: the starting settings and a new code.
   window.GVTitlesBuilder = true says this file ran: the page's notice outside the component shows when it did not.
   The books (#mtl-data: eleventy/filters/missing-titles.js titlesBooks — id, store, language, title, art, group, the
   art's size), the sheet words of both languages (titles.sheet.*; games.sheet.* come from #gm-sheet, base.njk) and
   the builder's (titles.ui.*; games.ui.* from #gm-ui) come from the page; the grapes from <template id="mtl-icons">
   (copied). Never innerHTML: every title and every typed word goes in with textContent. A cover's alt text is
   "Cover n" ("Portada n") — never its title, the answer. */
(function () {
  "use strict";

  window.GVTitlesBuilder = true;
  var GAME = "missing-titles";
  var TYPE_WAIT = 220;     // ms after the last key of the title before the preview is drawn again
  var FIT_STEPS = 24;      // at most this many shrinking steps a page (fitPage)
  var CELL_STEP = 0.96;    // a sheet's covers made this much smaller a step while its body sticks out
  var HOW_MIN = 8;         // pt: the instructions no smaller than this on their two lines
  var K_LEAST = 0.3;       // the stuck preview column's page never smaller than this (a short window: it scrolls)
  var SLICE_MS = 40;       // printing: the pages are drawn and fitted in slices this long, the page answering in between
  var WARM_SETS = 8;       // more sheets (or sets) than this: every cover of the chosen books is fetched ahead (warm)
  var TYPED = { title: 1, intro: 1 };
  // the settings that make other pages altogether (the preview goes back to page 1)
  var RESTART = { pubs: 1, format: 1, level: 1, count: 1, per: 1, sheets: 1, same: 1, code: 1, key: 1 };

  /* ---------------- small helpers ---------------- */
  function fmt(tpl, vars) {
    return String(tpl == null ? "" : tpl).replace(/\{(\w+)\}/g, function (m, k) { return vars && vars[k] != null ? String(vars[k]) : m; });
  }
  function clone(o) { return JSON.parse(JSON.stringify(o)); }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null && text !== "") e.textContent = String(text);
    return e;
  }
  function add(parent) {
    for (var i = 1; i < arguments.length; i++) if (arguments[i]) parent.appendChild(arguments[i]);
    return parent;
  }
  function inch(v) { return Math.round(v * 1000) / 1000 + "in"; }
  function later(f) { return window.requestAnimationFrame ? window.requestAnimationFrame(f) : setTimeout(f, 16); }

  /* ---------------- drawing a page ----------------
     A page model of GVTitles.page → its DOM: the same markup the build writes for the no-JS sample's sheet
     (games-missing-titles.njk sheetPage), and the other kinds (memory cards, show cards, the list of titles, the
     answer keys) — classes of areas/games.css (gm-sheet …) and areas/missing-titles.css (mtl-…). */
  function Drawer(base, icons, U) {
    function src(p) { return p ? base + String(p).replace(/^\/+/, "") : ""; }
    function logo() {
      var span = el("span", "gm-sheet-logo");
      span.setAttribute("aria-hidden", "true");
      var g = icons && icons.querySelector('[data-i="grapes"] svg');
      if (g) span.appendChild(g.cloneNode(true));
      return span;
    }
    function img(c, cls) {
      var i = el("img", cls || "mtl-art");
      i.src = src(c.art);
      i.alt = c.alt || "";
      if (c.w > 0 && c.h > 0) { i.width = c.w; i.height = c.h; }
      i.decoding = "async";
      return i;
    }
    function sheet(m, extra) {
      var a = el("article", "gm-sheet mtl-sheet" + (extra ? " " + extra : ""));
      a.lang = m.lang;
      a.setAttribute("data-kind", m.kind + (m.sub ? "-" + m.sub : ""));
      a.setAttribute("data-ink", m.ink === "bw" ? "bw" : "color");
      a.style.setProperty("--pw", inch(m.paper.w));
      a.style.setProperty("--ph", inch(m.paper.h));
      a.style.setProperty("--m", inch(m.paper.m));
      return a;
    }
    function head(m, keyWord) {
      var h = el("header", "gm-sheet-head");
      var t = el("div", "gm-sheet-titles");
      add(t, el("p", "gm-sheet-title", m.head.title), el("p", "gm-sheet-sub", m.head.sub));
      add(h, logo(), t);
      if (keyWord) add(h, el("p", "mtl-key-tag", keyWord));
      return h;
    }
    function foot(m) {
      // (as on every game's sheet: which page at the left, our site with its © and year at the right; between them where
      // all these books are, an address one can type; the covers' credit below)
      return add(el("footer", "gm-sheet-foot"), el("p", "gm-sheet-meta", m.foot.meta), m.foot.books ? el("p", "mtl-books", m.foot.books) : null,
        m.foot.copy ? el("p", "gm-sheet-copy", m.foot.copy) : null, el("p", "mtl-credit", m.foot.credit));
    }
    /** The instructions' line: its words go in on two lines at most once the page is laid out (fitPage). */
    function how(m, cls) {
      if (!m.head.intro) return null;
      var p = el("p", cls + " mtl-how", m.head.intro);
      p._mtlHow = m.head.intro;
      return p;
    }
    /** The Meetings & contact strip where the core kept room for it ("foot" or "side") — or null. */
    function strip(m, at) { return m.strip && m.strip.at === at ? U.contactStrip(m.lang, m.strip.box) : null; }
    /** The column at the right of a page's body: what it holds, the strip at its foot. */
    function sideCol(m, what, w) {
      var c = el("div", "mtl-side");
      c.style.setProperty("--side", inch(w));
      return add(c, what, strip(m, "side"));
    }
    /** Under a sheet's covers: the list, and the strip at its right (its place stays empty on the answer key — unless the
     *  owner requires the strip on every page: then the key has it there too). */
    function listRow(m, list) {
      var r = el("div", "mtl-row");
      r.style.setProperty("--side", inch(m.side));
      return add(r, list, strip(m, "side"));
    }
    /** Columns of titles (numbered or not): the sheet's list, the show cards' list, the show cards' answers. */
    function cols(list, numbered) {
      var box = el("div", "mtl-cols");
      list.cols.forEach(function (col) {
        var ol = el("ol", "mtl-col");
        ol.setAttribute("role", "list");
        col.forEach(function (e) {
          var li = el("li", "mtl-entry");
          if (numbered) li.appendChild(el("span", "mtl-num", e.num + "."));
          var t = el("span", "mtl-t", e.title);
          t.lang = e.lang;
          li.appendChild(t);
          ol.appendChild(li);
        });
        box.appendChild(ol);
      });
      return box;
    }

    function sheetPage(m) {
      var g = m.grid;
      var a = sheet(m);
      a.style.setProperty("--cols", String(g.cols));
      a.style.setProperty("--cell", inch(g.cell));
      a.style.setProperty("--gap", inch(g.gap));
      a.style.setProperty("--box", inch(g.box));
      a.style.setProperty("--below", inch(g.below));
      a.setAttribute("data-layout", m.layout);
      add(a, head(m, m.key ? m.keyWord : ""), how(m, "gm-sheet-intro"));
      if (m.name) {
        var f = el("p", "gm-sheet-field");
        f.appendChild(el("span", "", m.nameWord));
        a.appendChild(add(el("div", "gm-sheet-name"), f));
      }
      var body = el("div", "gm-sheet-body mtl-body");
      var grid = el("ol", "mtl-grid");
      grid.setAttribute("role", "list");
      m.covers.forEach(function (c) {
        var li = el("li", "mtl-cover");
        var box = el("span", "mtl-art-box");
        box.appendChild(img(c));
        // the number box (Easy, Medium: blank to write in, the list number on the key; Hard has no list)
        if (!g.lines) {
          var num = el("span", "mtl-box", c.answer != null ? c.answer : "");
          if (c.answer == null) num.setAttribute("aria-hidden", "true");
          box.appendChild(num);
        }
        li.appendChild(box);
        if (g.lines) {
          // Hard: the lines to write on — on the key, the title in their room instead (a rule under a title of three
          // lines would strike its words through)
          var w = el("span", "mtl-write");
          if (c.title) {
            var ans = el("span", "mtl-ans", c.title);
            ans.lang = c.lang;
            ans.style.setProperty("--pt", c.pt + "pt");
            ans.setAttribute("data-fit", "");
            w.appendChild(ans);
          } else {
            w.setAttribute("aria-hidden", "true");
            for (var i = 0; i < g.lines; i++) w.appendChild(el("span", "mtl-line"));
          }
          li.appendChild(w);
        }
        grid.appendChild(li);
      });
      body.appendChild(grid);
      var sec = null;
      if (m.list) {
        sec = el("section", "mtl-list");
        sec.style.setProperty("--pt", m.list.pt + "pt");
        sec.style.setProperty("--num", inch(m.list.numW));
        add(sec, el("p", "mtl-list-h", m.list.heading), cols(m.list, true));
      }
      add(body, m.layout === "side" ? sideCol(m, sec, m.side) : m.layout === "row" ? listRow(m, sec) : sec);
      return add(a, body, strip(m, "foot"), foot(m));
    }

    function memoryPage(m) {
      var g = m.grid;
      var a = sheet(m, "mtl-memory");
      a.style.setProperty("--cols", String(g.cols));
      a.style.setProperty("--card", inch(g.card));
      a.style.setProperty("--pad", inch(g.pad));
      var h = el("header", "mtl-mhead");
      add(h, el("p", "mtl-mtitle", m.head.title + " · " + m.head.sub), how(m, "mtl-mintro"));
      var body = el("div", "gm-sheet-body mtl-body");
      var grid = el("div", "mtl-cards");
      grid.setAttribute("role", "list");
      m.cards.forEach(function (c) {
        var card = el("div", "mtl-card");
        card.setAttribute("role", "listitem");
        card.setAttribute("data-type", c.type);
        if (c.type === "cover") {
          var i = img(c);
          // (the art's side follows the card's: the room a Hard card keeps under it stays, when fitPage makes the
          // cards smaller)
          i.style.setProperty("--side", "calc(var(--card) - 2 * var(--pad) - " + inch(Math.max(0, g.card - 2 * g.pad - c.side)) + ")");
          card.appendChild(i);
          if (c.write) {
            var w = el("span", "mtl-write");
            w.setAttribute("aria-hidden", "true");
            add(w, el("span", "mtl-line"), el("span", "mtl-line"));
            card.appendChild(w);
          }
        } else {
          var t = el("p", "mtl-ctitle", c.title);
          t.lang = c.lang;
          t.style.setProperty("--pt", c.pt + "pt");
          t.setAttribute("data-fit", "");
          card.appendChild(t);
          var mark = logo();
          mark.className = "mtl-cmark";
          card.appendChild(mark);
        }
        grid.appendChild(card);
      });
      // the cut lines: between every two cards and around them (dashed: areas/games.css .gm-cut) — placed in cards
      // (var(--card)), so they follow the cards when fitPage makes them smaller
      var rows = g.used, n = m.cards.length, colsUsed = Math.min(g.cols, n);
      var cuts = el("div", "mtl-cuts");
      cuts.setAttribute("aria-hidden", "true");
      var cards = function (k) { return "calc(var(--card) * " + k + ")"; };
      for (var x = 0; x <= colsUsed; x++) {
        var v = el("span", "gm-cut gm-cut-v");
        v.style.left = cards(x);
        v.style.top = "0";
        v.style.height = cards(rows);
        cuts.appendChild(v);
      }
      for (var y = 0; y <= rows; y++) {
        var hz = el("span", "gm-cut gm-cut-h");
        hz.style.top = cards(y);
        hz.style.left = "0";
        hz.style.width = cards(colsUsed);
        cuts.appendChild(hz);
      }
      grid.appendChild(cuts);
      body.appendChild(grid);
      // (the Meetings & contact strip outside the cut lines: at the cards' right, or under them)
      if (m.strip && m.strip.at === "side") { a.setAttribute("data-layout", "side"); body.appendChild(sideCol(m, null, m.strip.box.w)); }
      return add(a, h, body, strip(m, "foot"), foot(m));
    }

    function showPage(m) {
      var a = sheet(m, "mtl-showp");
      a.setAttribute("data-per", String(m.per));
      a.setAttribute("data-two", m.two ? "1" : "0");
      a.style.setProperty("--cover", inch(m.cover));
      var body = el("div", "gm-sheet-body mtl-body"), shows = el("div", "mtl-shows");
      m.cards.forEach(function (c) {
        var card = el("section", "mtl-scard");
        var h = el("div", "mtl-shead");
        add(h, el("span", "mtl-badge", c.n), el("p", "mtl-q", m.q));
        add(card, h, img(c));
        shows.appendChild(card);
      });
      body.appendChild(shows);
      // (the number and the question at the cover's right: the strip at that column's foot)
      a.setAttribute("data-layout", m.layout);
      a.style.setProperty("--side", inch(m.side));
      add(body, strip(m, "side"));
      return add(a, how(m, "gm-sheet-intro"), body, strip(m, "foot"), foot(m));
    }

    function listPage(m, numbered) {
      var a = sheet(m, "mtl-bigp");
      var keyed = m.kind === "key";
      add(a, head(m, keyed ? m.list.heading : ""));
      add(a, how(m, "gm-sheet-intro"));
      var body = el("div", "gm-sheet-body mtl-body");
      var sec = el("section", "mtl-big");
      sec.style.setProperty("--pt", m.list.pt + "pt");
      sec.style.setProperty("--num", inch(m.list.numW));
      // (an answer page says "Answer key" beside its title: no heading over the list again)
      if (!keyed) sec.appendChild(el("p", "mtl-big-h", m.list.heading));
      sec.appendChild(cols(m.list, numbered));
      body.appendChild(sec);
      return add(a, body, strip(m, "foot"), foot(m));
    }

    function cardsKey(m) {
      var g = m.grid;
      var a = sheet(m, "mtl-keyp");
      a.style.setProperty("--tcols", String(g.cols));
      a.style.setProperty("--thumb", inch(g.thumb));
      a.style.setProperty("--tcol", inch(g.col || g.thumb));
      a.style.setProperty("--cap", inch(g.capH));
      add(a, head(m, m.heading));
      var body = el("div", "gm-sheet-body mtl-body");
      var grid = el("ol", "mtl-thumbs");
      grid.setAttribute("role", "list");
      m.thumbs.forEach(function (t) {
        var li = el("li", "mtl-thumb" + (t.decoy ? " is-decoy" : ""));
        if (t.decoy) {
          var none = el("span", "mtl-nocover", m.noCover);
          li.appendChild(none);
        } else {
          li.appendChild(img(t));
        }
        var cap = el("p", "mtl-cap");
        if (t.n) cap.appendChild(el("span", "mtl-cap-n", t.n + ". "));
        var tt = el("span", "", t.title);
        tt.lang = t.lang;
        cap.appendChild(tt);
        li.appendChild(cap);
        grid.appendChild(li);
      });
      body.appendChild(grid);
      return add(a, body, strip(m, "foot"), foot(m));
    }

    return function (m) {
      if (!m) return null;
      if (m.kind === "sheet" || (m.kind === "key" && m.sub === "sheet")) return sheetPage(m);
      if (m.kind === "memory") return memoryPage(m);
      if (m.kind === "show") return showPage(m);
      if (m.kind === "list") return listPage(m, false);
      if (m.kind === "key" && m.sub === "cards") return cardsKey(m);
      return listPage(m, true);
    };
  }

  /* ---------------- fitting a drawn page ----------------
     The page is laid out (on the stage, or in the print container while it measures): its instructions get their two
     lines (GVGamesUI.twoLines), its Meetings & contact strip the longest words its box takes (fitInfo); every text box
     that sticks out (data-fit: a title card's title, a Hard key's title, a big list) gets a half point smaller, down to
     MIN_PT; then, while the page's body sticks out, a list in a column beside the covers that is too tall for it gets a
     half point smaller, else a sheet's covers get a little smaller (CELL_STEP), or a page of memory cards' cards do (its
     head took more lines than the core counted: the bottom row and its cut line are never cut off; the cut lines and the
     art follow --card), else its big list does — and the text boxes are fitted again in the smaller cards. Returns what
     twoLines found (null: no instructions on this page). */
  function over(e) { return e.scrollHeight > e.clientHeight + 1 || e.scrollWidth > e.clientWidth + 1; }
  function ptOf(e) { return parseFloat(e.style.getPropertyValue("--pt")) || 0; }
  function fitText(page, minPt) {
    var boxes = page.querySelectorAll("[data-fit]");
    for (var i = 0; i < boxes.length; i++) {
      var b = boxes[i], pt = ptOf(b);
      for (var n = 0; n < FIT_STEPS && pt > minPt && over(b); n++) {
        pt = Math.max(minPt, pt - 0.5);
        b.style.setProperty("--pt", pt + "pt");
      }
    }
  }
  function fitHow(page, U) {
    var p = page.querySelector(".mtl-how");
    return p ? U.twoLines(p, p._mtlHow, { minPt: HOW_MIN }) : null;
  }
  function fitPage(page, minPt, U) {
    var how = fitHow(page, U);
    U.fitInfo(page);
    fitText(page, minPt);
    var body = page.querySelector(".gm-sheet-body");
    if (!body) return how;
    var cell = parseFloat(page.style.getPropertyValue("--cell")) || 0;
    var card = parseFloat(page.style.getPropertyValue("--card")) || 0;
    var list = page.querySelector(".mtl-big"), side = page.querySelector(".mtl-side"), beside = side && side.querySelector(".mtl-list");
    var smaller = false;
    for (var k = 0; k < FIT_STEPS; k++) {
      if (beside && over(side) && ptOf(beside) > minPt) {
        beside.style.setProperty("--pt", Math.max(minPt, ptOf(beside) - 0.5) + "pt");
      } else if (!over(body)) {
        break;                          // (smaller covers would give a column beside them no room)
      } else if (cell > 0.5) {
        cell = cell * CELL_STEP;
        page.style.setProperty("--cell", inch(cell));
        var box = Math.max(0.24, Math.min(0.42, cell * 0.24));
        page.style.setProperty("--box", inch(box));
      } else if (card > 1) {
        card = card * CELL_STEP;
        page.style.setProperty("--card", inch(card));
        smaller = true;
      } else if (list && ptOf(list) > minPt) {
        list.style.setProperty("--pt", Math.max(minPt, ptOf(list) - 0.5) + "pt");
      } else {
        break;
      }
    }
    if (smaller) fitText(page, minPt);
    return how;
  }

  /* ---------------- the component ---------------- */
  document.addEventListener("alpine:init", function () {
    var Alpine = window.Alpine;

    Alpine.data("titlesBuilder", function (pageLang) {
      // outside Alpine's reactivity: the cores, the page's data, the books, the drawer, the plan of the current
      // settings (memo), timers
      var G = null, T = null, U = null, D = null, BOOKS = [], draw = null, HAVE = {};
      var M = { rev: -1, info: null, warmed: {} };
      var W = { save: 0, typed: 0, ro: 0, job: 0, how: false };
      var L = pageLang === "es" ? "es" : "en";
      var base = { lang: L };
      var siteBase = ((window.SITE && window.SITE.base) || "/").replace(/\/?$/, "/");

      return {
        ready: false,
        broken: false,
        rev: 0,
        s: {},
        idx: 0,
        codeDraft: "",
        codeErr: false,
        busy: false,
        asking: false,
        // what GVGamesUI.twoLines found for the instructions as the pages print them (the line under their box)
        how: null,

        /* ================= start-up ================= */
        init: function () {
          var self = this;
          G = window.GVGames;
          T = window.GVTitles;
          U = window.GVGamesUI;
          try { D = JSON.parse(document.getElementById("mtl-data").textContent); } catch (e) { D = null; }
          if (!D || !G || !T || !U || typeof T.normalize !== "function" || !Array.isArray(D.books)) { this.broken = true; return; }
          // (the owner's rule — the strip on every printed page, whatever a link or this browser kept)
          base.infoAlways = U.infoAlways();
          BOOKS = T.books(D.books);
          draw = Drawer(siteBase, document.getElementById("mtl-icons") && document.getElementById("mtl-icons").content, U);
          T.PUBS.forEach(function (p) { HAVE[p] = T.available(BOOKS, T.normalize({ pubs: p, lang: L }, base)); });
          var s = T.fromHash(location.hash, base), fromLink = !!s;
          if (!s) {
            var saved = U.storage.get(GAME);
            if (saved && saved.s && typeof saved.s === "object") {
              var raw = clone(saved.s);
              if (saved.page !== L) raw.lang = L;
              s = T.normalize(raw, base);
            } else {
              s = T.normalize({}, base);
            }
          }
          var drew = !s.code;
          if (drew) s.code = G.newCode();
          this.s = s;
          this.codeDraft = s.code;
          this.ready = true;
          this.changed(true);
          if (drew && !fromLink) this.save();
          // a link pasted into this tab's address (a #hash only: no reload)
          window.addEventListener("hashchange", function () {
            var n = T.fromHash(location.hash, base);
            if (!n) return;
            if (!n.code) n.code = self.s.code;
            self.idx = 0;
            self.s = n;
            self.changed(false);
          });
          // the browser's own Print (Ctrl+P, the menu): every page, made at once
          U.watchPrint(GAME, {
            prepare: function () {
              self.flushTyped();
              W.job++;                      // (a Print button's run under way stops: this one makes the pages now)
              return self.fill() ? { paper: self.s.paper, orient: self.s.orient } : null;
            },
            cleanup: function () { self.empty(); self.busy = false; },
          });
          // the preview's scale follows its column (the window, the text size), in the next frame
          var resized = function () {
            if (W.ro) return;
            W.ro = later(function () { W.ro = 0; self.scale(); });
          };
          if (window.ResizeObserver && this.$refs.preview) {
            new ResizeObserver(resized).observe(this.$refs.preview);
          }
          window.addEventListener("resize", resized);
          // the fonts: the page measured again once they are in
          U.onFonts(function () { self.drawNow(); });
        },

        /* ================= the settings ================= */
        /** One setting changed (normalized: a wrong value never gets in). The title and the instructions are in the
         *  settings at once, their preview, memory and link TYPE_WAIT ms after the last key — the preview on a page that
         *  prints them, while the instructions are typed. */
        set: function (k, v) {
          var self = this;
          var raw = clone(this.s);
          raw[k] = v;
          var n = T.normalize(raw, base);
          n.code = n.code || this.s.code;
          // (other pages altogether: the preview starts again at the first one; the look of the same pages — the
          // paper, the ink, the words — keeps the page being looked at)
          if (RESTART[k] && n[k] !== this.s[k]) this.idx = 0;
          this.s = n;
          if (!TYPED[k]) { this.changed(false); return; }
          if (k === "intro") W.how = true;
          clearTimeout(W.typed);
          W.typed = setTimeout(function () { W.typed = 0; self.changed(false); }, TYPE_WAIT);
        },
        flushTyped: function () {
          if (!W.typed) return;
          clearTimeout(W.typed);
          W.typed = 0;
          this.changed(false);
        },
        changed: function (first) {
          var self = this;
          clearTimeout(W.typed);
          W.typed = 0;
          this.rev++;
          M.rev = -1;
          this.idx = Math.max(0, Math.min(this.idx, this.total() - 1));
          if (W.how) {
            W.how = false;
            var at = this.info().pages[this.idx];
            if (at && !at.how) this.idx = Math.max(0, this.firstHow());
          }
          if (document.activeElement !== document.getElementById("mtl-code")) { this.codeDraft = this.s.code; this.codeErr = false; }
          if (!first) {
            clearTimeout(W.save);
            W.save = setTimeout(function () { self.save(); }, 250);
          }
          if (this.linkInAddress()) {
            try { history.replaceState(history.state, "", location.pathname + location.search + T.encode(this.s)); } catch (e) { /* file:// */ }
          }
          this.$nextTick(function () { self.drawNow(); self.warm(); });
        },
        save: function () { U.storage.set(GAME, { v: 1, page: L, s: this.s }); },
        linkInAddress: function () {
          var h = location.hash || "";
          return h.length > 1 && !!T.fromHash(h, base);
        },
        codeDone: function () {
          var c = G.cleanCode(this.codeDraft);
          if (!c) { this.codeErr = true; return; }
          this.codeErr = false;
          this.set("code", c);
        },
        newCode: function () {
          this.codeErr = false;
          this.set("code", G.newCode());
          this.codeDraft = this.s.code;
          U.announce(U.ui("code") + ": " + this.s.code);
        },
        countDone: function (input) {
          var v = G.int(input.value, T.MIN_COVERS, Math.max(T.MIN_COVERS, this.have()), this.k());
          input.value = String(v);
          this.set("count", v);
        },
        sheetsDone: function (input) {
          var v = G.int(input.value, 1, T.SHEETS_MAX, this.s.sheets);
          input.value = String(v);
          this.set("sheets", v);
        },

        /* ================= what the settings give ================= */
        words: function () {
          var games = (U.readJson("gm-sheet") || {})[this.s.lang] || {};
          var own = (D && D.sheet && D.sheet[this.s.lang]) || {};
          var w = {};
          Object.keys(games).forEach(function (k) { w[k] = games[k]; });
          Object.keys(own).forEach(function (k) { w[k] = own[k]; });
          return w;
        },
        // ("© 2026 …": the year when the pages are drawn; the Shop's address, to type from paper)
        opts: function () { return { copy: U ? U.copyright() : "", site: U ? (U.readJson("gm-info") || {}).site || "" : "" }; },
        info: function () {
          if (M.rev !== this.rev || !M.info) {
            M.info = T ? T.plan(BOOKS, this.s, this.words(), this.opts()) : { ok: false, have: 0, need: 6, total: 0, pages: [] };
            M.rev = this.rev;
          }
          return M.info;
        },
        ok: function () { return this.ready && this.info().ok; },
        have: function () { return HAVE[this.s.pubs] || 0; },
        haveOf: function (p) { return HAVE[p] || 0; },
        k: function () { return Math.min(this.s.count || 0, this.have()); },
        total: function () { return this.ready ? this.info().total : 0; },
        // the words: the builder's (titles.ui.* in #mtl-data, else games.ui.* of games-ui.js), a sheet's
        ui: function (k, vars) {
          var own = D && D.ui && Object.prototype.hasOwnProperty.call(D.ui, k) ? D.ui[k] : null;
          return own != null ? fmt(own, vars) : (U ? U.ui(k, vars) : "");
        },
        sw: function (k) { return (this.words() || {})[k] || ""; },
        // the Instructions box (macros/games.njk instructions): its placeholder — the game's own line for the format and
        // the level —, and the line under it: what fits on the sheet's two lines
        defaultIntro: function () { return this.ready ? this.info().intro || "" : ""; },
        introNote: function () { return U ? U.introNote(this.how, this.s.intro) : ""; },
        introCut: function () { return !!(this.how && this.how.cut); },
        /** The first page that prints the instructions, from 0 (-1: none does). */
        firstHow: function () {
          var pages = this.info().pages;
          for (var i = 0; i < pages.length; i++) if (pages[i].how) return i;
          return -1;
        },
        countLine: function () {
          var i = this.info();
          if (!i.ok) return this.shortText();
          var line = this.ui(this.s.format === "sheet" ? "covers_n" : "covers_n_cards", { n: i.k });
          if (i.decoys) line += " " + this.ui("decoys_n", { n: i.decoys });
          line += " · " + (this.s.count > i.have ? this.ui("covers_capped", { have: i.have }) : this.ui("covers_of", { have: i.have }));
          // Medium with every book of the stores shown: no title is left to be a decoy (the sheet then reads as Easy's)
          if (this.s.level === "medium" && !i.decoys) line += " " + this.ui("decoys_none");
          return line;
        },
        shortText: function () { var i = this.info(); return this.ui("short_text", { have: i.have, need: i.need }); },
        pagesLine: function () {
          var n = this.total();
          var paper = this.ui(this.s.paper === "a4" ? "paper_a4" : "paper_letter");
          return n === 1 ? this.ui("pages_one", { paper: paper }) : this.ui("pages_many", { n: n, paper: paper });
        },
        what: function () {
          var p = this.info().pages[this.idx];
          if (!p) return "";
          if (p.kind === "key") return this.ui("what_key");
          if (p.kind === "memory") return this.ui(p.sub === "covers" ? "what_covers" : "what_titles");
          return this.ui("what_" + p.kind);
        },
        pageLine: function () { return this.ui("page_n", { n: this.idx + 1, total: this.total() }) + " · " + this.what(); },
        previewLabel: function () { return this.ui("preview_label", { n: this.idx + 1, total: this.total(), what: this.what() }); },
        go: function (d) {
          var n = Math.max(0, Math.min(this.total() - 1, this.idx + d));
          if (n === this.idx) return;          // (at the first or the last: the button says aria-disabled, and keeps the focus)
          this.idx = n;
          this.drawNow();
        },

        /* ================= the preview ================= */
        drawNow: function () {
          var stage = this.$refs.stage;
          if (!stage || !this.ready) return;
          if (!this.ok()) { stage.textContent = ""; return; }
          // (back from too few covers: x-show="ok()" shows the stage in the next frame, often after Alpine's tick that
          // called this. A page put into the hidden stage measured nothing and was never fitted (fitPage), nor scaled:
          // it is drawn once the stage is on the screen)
          var self = this;
          if (!stage.getClientRects().length) { U.afterShown(stage, function () { self.drawNow(); }); return; }
          var m = T.page(BOOKS, this.s, this.words(), this.idx, this.opts());
          var page = draw(m);
          stage.textContent = "";
          if (!page) return;
          stage.appendChild(page);
          this.how = fitPage(page, T.MIN_PT, U) || this.howElsewhere();
          this.scale();
        },
        /** The page shown prints no instructions (a show card, the answers): what twoLines finds on the first page that
         *  does, laid out out of sight for a moment. */
        howElsewhere: function () {
          var i = this.s.intro ? this.firstHow() : -1, box = this.printArea();
          if (i < 0) return null;
          if (!box || box.firstChild) return this.how;          // (being printed)
          var page = draw(T.page(BOOKS, this.s, this.words(), i, this.opts()));
          box.classList.add("is-measuring");
          box.appendChild(page);
          var how = fitHow(page, U);
          this.empty();
          return how;
        },
        scale: function () {
          var stage = this.$refs.stage;
          var page = stage && stage.firstElementChild;
          if (!page) return;
          var maxH = 0;
          // beside the settings (the column sticks: from 1024px), the page fits the column's own room under its buttons
          // and lines — the sticky column's height (max-height: the window under the header), less what is above the
          // stage in it, as every game's preview (word-search.js scale). (Measured from the window's top before, the
          // footer went off screen: the column itself starts under the header.)
          try {
            var aside = stage.closest ? stage.closest(".gm-aside") : null;
            var cs = aside ? getComputedStyle(aside) : null;
            if (cs && cs.position === "sticky") {
              var room = parseFloat(cs.maxHeight);
              var above = stage.getBoundingClientRect().top - aside.getBoundingClientRect().top + aside.scrollTop;
              if (room > 0) maxH = Math.max(0, room - above - (parseFloat(cs.paddingBottom) || 0));
            }
          } catch (e) { maxH = 0; }
          var k = U.fitPaper(stage, page, maxH ? { maxH: maxH } : null);
          if (k < K_LEAST && maxH) k = U.fitPaper(stage, page, null);
          // (a page held to the window's height is narrower than its column: in the middle of it)
          page.style.left = Math.max(0, Math.floor((stage.clientWidth - page.offsetWidth * k) / 2)) + "px";
        },
        /** The covers the pages print, fetched ahead (each once), so the browser's own Print (which cannot wait) finds
         *  them: the covers of each sheet — or, for many sheets, every cover of the chosen books. A first sheet's are
         *  the preview's own. */
        warm: function () {
          if (!this.ok()) return;
          var s = this.s, sets = s.same ? 1 : s.sheets, want = [];
          if (sets > WARM_SETS) want = T.pool(BOOKS, s).covers;
          else for (var n = 1; n <= sets; n++) want = want.concat(T.draw(BOOKS, s, n).covers);
          var go = function () {
            want.forEach(function (b) {
              if (M.warmed[b.art]) return;
              M.warmed[b.art] = 1;
              var i = new Image();
              i.decoding = "async";
              i.src = siteBase + b.art.replace(/^\/+/, "");
            });
          };
          if (window.requestIdleCallback) window.requestIdleCallback(go, { timeout: 3000 }); else setTimeout(go, 600);
        },

        /* ================= printing ================= */
        printArea: function () { return document.getElementById("mtl-print"); },
        /** Every page into #mtl-print, drawn and fitted, at once (the browser's own Print: beforeprint cannot wait) →
         *  true when there are pages. The Print button's run does the same a slice at a time (fillStep). */
        fill: function () {
          var f = this.fillStart();
          if (!f) return false;
          while (!this.fillStep(f, 0)) { /* all of it now */ }
          return f.made > 0;
        },
        /** The fill's state ({ box, pages (GVTitles.maker), i, made }), the box emptied — or null (nothing to print). */
        fillStart: function () {
          var box = this.printArea();
          if (!box || !this.ok()) return null;
          box.textContent = "";
          box.classList.add("is-measuring");
          return { box: box, pages: T.maker(BOOKS, this.s, this.words(), this.opts()), i: 0, made: 0 };
        },
        /** One slice of the fill (at least one page; ms = 0: to the end): each page drawn, put in and fitted → true when
         *  every page is in. */
        fillStep: function (f, ms) {
          var t0 = Date.now();
          do {
            if (f.i >= f.pages.info.total) break;
            var p = draw(f.pages.page(f.i++));
            if (p) { f.box.appendChild(p); fitPage(p, T.MIN_PT, U); f.made++; }
          } while (!ms || Date.now() - t0 < ms);
          if (f.i < f.pages.info.total) return false;
          f.box.classList.remove("is-measuring");
          return true;
        },
        empty: function () {
          var box = this.printArea();
          if (box) { box.textContent = ""; box.classList.remove("is-measuring"); }
        },
        /** "Print or save as PDF": the pages drawn and fitted a slice (SLICE_MS) at a time — the page answers in
         *  between, even for 100 sheets on a slow phone (review of round 40: one task of 3–8 s at 4× CPU before) —, then
         *  GVGamesUI.print. A change of the settings meanwhile stops it; the browser's own Print takes over. */
        printNow: function () {
          var self = this;
          if (!this.ok() || this.busy) return;
          this.flushTyped();
          this.busy = true;
          var job = ++W.job, rev = this.rev, f = null;
          var stop = function (e) {
            if (e && window.console) console.error("[missing-titles]", e);
            if (W.job === job) self.empty();
            self.busy = false;
          };
          var step = function () {
            if (W.job !== job) return;                                  // (the browser's own Print took over)
            if (rev !== self.rev || !self.ok()) { stop(); return; }    // (the settings changed meanwhile: not these)
            try {
              if (!f) {
                f = self.fillStart();
                if (!f) { stop(); return; }
              }
              if (!self.fillStep(f, SLICE_MS)) { setTimeout(step, 0); return; }
            } catch (e) { stop(e); return; }
            if (!f.made) { stop(); return; }
            U.print(GAME, {
              paper: self.s.paper, orient: self.s.orient, root: f.box,
              cleanup: function () { self.empty(); self.busy = false; },
            }).then(function (printed) { if (!printed) { self.empty(); self.busy = false; } }, function () { self.empty(); self.busy = false; });
          };
          // (a frame for "Getting the sheets ready…" to show before the pages are made: the frame after next. In the
          // next one this callback runs before x-show shows the line — Alpine asks for its frame after this one — and
          // a slice of pages was made before the line was there; the frame after it comes once the line is painted)
          later(function () { later(step); });
        },

        /* ================= the link, starting over ================= */
        copyLink: function (btn) {
          this.flushTyped();
          U.copyLink(T.encode(this.s), { btn: btn, field: this.$refs.linkField });
        },
        isFresh: function () {
          var fresh = T.normalize({}, base);
          fresh.code = this.s.code;
          return JSON.stringify(fresh) === JSON.stringify(this.s);
        },
        askStartOver: function () {
          var self = this;
          if (this.isFresh()) { this.startOver(); return; }
          this.asking = true;
          U.focusShown(function () { return self.asking ? self.$refs.overNo : null; });   // (x-show shows it in the next frame)
        },
        keepSettings: function () {
          var self = this;
          this.asking = false;
          this.$nextTick(function () { if (self.$refs.overBtn) self.$refs.overBtn.focus(); });
        },
        startOver: function () {
          var self = this, asked = this.asking;
          this.asking = false;
          U.storage.remove(GAME);
          U.clearHash();
          var s = T.normalize({}, base);
          s.code = G.newCode();
          this.s = s;
          this.idx = 0;
          this.changed(false);
          if (asked) this.$nextTick(function () { if (self.$refs.overBtn) self.$refs.overBtn.focus(); });
        },
      };
    });
  });
})();
