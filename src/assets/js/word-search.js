/* The Word Search builder on /games/word-search/ (src/pages/games-word-search.njk): the page's Alpine component,
   "wordSearchBuilder". The puzzles' logic — the settings, the pool, the seeded layout and filler, the checks, the link,
   the pages — is word-search-core.js (window.GVWordSearch; tests/test_r40_word_search.py), on games-core.js
   (window.GVGames); the browser helpers every game shares — storage, "Copy a link", printing, the live region, the
   preview's scale — are games-ui.js (window.GVGamesUI). This file is the screen:
     · the settings form (four groups: words — the sheet's language, the themes with their counts, your own words —,
       puzzle — the difficulty, Expert's list, the Custom panel, Large print —, on each sheet, sheets and paper), every
       change normalized by GVWordSearch.normalize and drawn at once in the preview — the typed words (your words, the
       title, the instructions) a moment after the last key (TYPE_WAIT);
     · the preview: the real sheet (the same DOM that prints), in inches and points, scaled to its column (beside the
       settings from 1024px, no taller than the column leaves it: scale) — "Puzzle 3 of 10" with previous / next, and
       "Show the answers" (the same sheet with its answer capsules);
     · the fitting (fitSheet): the instructions on two lines at most (GVGamesUI.twoLines: smaller, then cut — said under
       their box), then the list under the grid in columns or beside it in one column — the Meetings & contact strip
       across the page over the small print, or, beside the list in landscape, under the grid or under the list —, at
       the biggest size
       (SIZES, from 11 pt down to 8 — Large print 16 to 12) that still lets the grid's letters print at WANT pt or
       more — or a size or two (REACH) smaller, where that lets the list beside the grid or the strip under the list
       and so gives the grid ROOMIER times the room —, else the layout and size that give the grid the most room —
       nothing overflowing the page; the grid's squares at most MAX_CELL inches. A grid whose letters would come out
       under the core's floor (GVWordSearch.ROOM: a list its estimate kept a line too long) has the list smaller
       still (LAST). A grid whose letters still come out under CROWDED pt: the builder says the page is crowded
       (fewer words, a shorter list, a smaller grid);
     · the notes above the preview's sheet (a live region, role="status": a screen reader hears them): words that did
       not fit on the sheet shown ("2 words did not fit — make the grid larger or choose fewer words"), words whose
       list lines left the grid too little room on the page (the core's ROOM), a word of yours inside another one, a
       sheet short of words, the OTHER puzzles of the run that come out with fewer words (the run's check: every
       sheet made a few at a time after the preview is drawn — CHECK_MS a turn —, kept for printing; "Puzzles 3, 7
       of 10 have fewer words"), a crowded page, Large print's smaller grid; under "Your own words": each line it
       could not use, and why;
     · no words at all (every theme off, "Only my words" with none of yours): no sheet, no pager, a panel saying what
       to do (role="status"), and nothing to print;
     · printing: "Print or save as PDF" makes the sheets into #wds-print (.gm-print) CHUNK at a time (the page answers
       meanwhile: "Getting the sheets ready… 20 of 100"), each fitted as the preview is, then the answer keys
       (GVWordSearch.keyPlan: 4, 2 or 1 a page), then GVGamesUI.print (html[data-print="word-search"], the paper's
       @page, the fonts in, window.print()); the browser's own Print (Ctrl+P) makes them all at once on beforeprint
       (GVGamesUI.watchPrint: a print cannot wait). afterprint empties the container;
     · the link: "Copy a link to these settings" (GVGamesUI.copyLink with GVWordSearch.encode); a page opened with one
       makes the very same sheets (GVWordSearch.fromHash, on the defaults); while the address holds a link it follows
       every change (history.replaceState);
     · memory: the last settings in this browser (GVGamesUI.storage "gv-games:word-search": { v, page, s }); the
       sheet's language comes back only on the page language it was chosen on; everything works without storage;
     · "Start over" asks first, in the page (unless nothing differs from a fresh start but the code), then gives the
       starting settings and a new code.
   window.GVWordSearchBuilder = true says this file ran: the page's notice outside the component shows when it did not.
   The words (#wds-data: wordsearch.items, checked at build by eleventy/filters/word-search.js), the themes, the
   builder's words (wordsearch.ui.*, the page's language) and the sheet's words of BOTH languages (wordsearch.sheet.*)
   come from the page; the shared sheet words (games.sheet.*: Name, "Puzzle 1 of 10 · Code
   X", Answer key …) through GVGamesUI.sheetWord, the Meetings & contact strip and "© 2026 grapevine.neta65.org" (the
   year worked out when a sheet is drawn) through GVGamesUI.contactStrip and .copyright; the grapes from <template id="wds-icons"> (copied). Never innerHTML:
   every word the CSV or the visitor wrote goes in with textContent. */
(function () {
  "use strict";

  window.GVWordSearchBuilder = true;
  var GAME = "word-search";
  var SVG_NS = "http://www.w3.org/2000/svg";
  var PX_IN = 96;
  // the list's sizes (pt), biggest first, and the grid's letters (pt) that let the list keep the biggest that gives
  // them; under CROWDED the builder says the page is crowded (the letters never go under 7 pt within the limits:
  // GVWordSearch.LIMITS — 40 words, clues of 60 characters, Large print 30 words and a 15 × 15 grid)
  var SIZES = [11, 10.5, 10, 9.5, 9, 8.5, 8], SIZES_LARGE = [16, 15, 14, 13, 12];
  var WANT = 10, WANT_LARGE = 16;
  // a list REACH sizes smaller at most (1 pt; Large print 2) when a roomier layout then gives the grid ROOMIER times the
  // room: a list a size smaller is hardly seen, a grid a fifth bigger is (a Large print Medium sheet in landscape: the
  // strip under a 15 pt list, the grid 6 in, instead of under the grid beside a 16 pt one, 4.4 in)
  var REACH = 2, ROOMIER = 1.2;
  // the list's last sizes, only for a grid that would print under the core's floor (ROOM.floor, floorLarge): the core
  // keeps words while its estimate of their lines leaves the grid room, and a Spanish clue list may take a line more
  // than that — then no layout but "below" fits at 8 pt (Large print 12), and the grid's letters came out at 6 pt
  var LAST = [7.5, 7], LAST_LARGE = [11, 10];
  var CROWDED = 8, CROWDED_LARGE = 12;
  var MAX_CELL = 0.62, MAX_CELL_LARGE = 0.85;     // inches: the grid's square at most
  var INTRO_MIN = 8, INTRO_MIN_LARGE = 11;         // pt: the instructions no smaller than this on their two lines
  var CAP_H = 0.78;                                // the answer capsule's height, in squares
  var CHUNK = 5;                                   // sheets made at a time for "Print or save as PDF"
  var TYPED = { title: 1, intro: 1, mine: 1 }, TYPE_WAIT = 250;
  var K_LEAST = 0.3;                               // the stuck preview column's sheet never smaller than this
  var CHECK_MS = 12;                               // the run's check: sheets made for at most this long a turn
  var RUN_LIST = 12;                               // the puzzles the run's note names, at most

  /* ---------------- small helpers ---------------- */
  function fmt(tpl, vars) {
    return String(tpl == null ? "" : tpl).replace(/\{(\w+)\}/g, function (m, k) { return vars && vars[k] != null ? String(vars[k]) : m; });
  }
  function clone(o) { return JSON.parse(JSON.stringify(o)); }
  function r3(n) { return Math.round(n * 1000) / 1000; }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = String(text);
    return e;
  }
  function svgEl(tag, attrs) {
    var e = document.createElementNS(SVG_NS, tag);
    Object.keys(attrs || {}).forEach(function (k) { e.setAttribute(k, String(attrs[k])); });
    return e;
  }
  /** One of the page's icons (<template id="wds-icons">), copied — or null. */
  function icon(name) {
    var t = document.getElementById("wds-icons");
    var src = t && t.content ? t.content.querySelector('[data-i="' + name + '"] svg') : null;
    return src ? src.cloneNode(true) : null;
  }

  /* ---------------- the sheet's DOM (the same markup as the page's no-JS sample: games-word-search.njk sampleSheet) ---------------- */
  /** The grid as an SVG in squares: its frame, (an answer key) the capsules around the words, the letters (o.later:
   *  added by fitSheet). o.top: the grid at the top of its box (an answer key, under its caption), else in its middle. */
  function buildGrid(W, sh, o) {
    var svg = svgEl("svg", { "class": "wds-grid", viewBox: "0 0 " + sh.cols + " " + sh.rows, preserveAspectRatio: o.top ? "xMidYMin meet" : "xMidYMid meet" });
    if (o.label) { svg.setAttribute("role", "img"); svg.setAttribute("aria-label", o.label); }
    else svg.setAttribute("aria-hidden", "true");
    svg.appendChild(svgEl("rect", { "class": "wds-frame", x: 0.04, y: 0.04, width: r3(sh.cols - 0.08), height: r3(sh.rows - 0.08), rx: 0.32, "vector-effect": "non-scaling-stroke" }));
    if (o.caps) {
      var g = svgEl("g", { "class": "wds-caps" });
      W.capsules(sh).forEach(function (c) {
        var dx = c.x2 - c.x1, dy = c.y2 - c.y1, cx = (c.x1 + c.x2) / 2, cy = (c.y1 + c.y2) / 2;
        var w = Math.sqrt(dx * dx + dy * dy) + CAP_H, ang = Math.atan2(dy, dx) * 180 / Math.PI;
        var rect = svgEl("rect", { "class": "wds-cap", x: r3(cx - w / 2), y: r3(cy - CAP_H / 2), width: r3(w), height: CAP_H, rx: CAP_H / 2,
          transform: "rotate(" + r3(ang) + " " + r3(cx) + " " + r3(cy) + ")", "vector-effect": "non-scaling-stroke" });
        rect.setAttribute("data-word", c.word);
        g.appendChild(rect);
      });
      svg.appendChild(g);
    }
    var t = svgEl("g", { "class": "wds-letters", "font-size": o.letter, "aria-hidden": "true" });
    svg.appendChild(t);
    if (!o.later) addLetters(W, t, sh, o.letter);
    return svg;
  }
  /** The grid's letters into its <g class="wds-letters">: each at its square's middle, its baseline DROP of its size
   *  lower. (A sheet is fitted before they go in — fitSheet: hundreds of letters would make every measure slower — and
   *  they change no size.) */
  function addLetters(W, g, sh, letter) {
    var dy0 = r3(0.5 + letter * W.DROP), frag = document.createDocumentFragment();
    for (var r = 0; r < sh.rows; r++) {
      var row = sh.grid[r];
      for (var c = 0; c < sh.cols; c++) {
        var tx = svgEl("text", { x: c + 0.5, y: r3(r + dy0) });
        tx.textContent = row.charAt(c);
        frag.appendChild(tx);
      }
    }
    g.appendChild(frag);
  }
  /** The paper: its size and margin (GVGames.sheetBox) as the sheet's custom properties (areas/games.css .gm-sheet). */
  function paperCss(box) { return "--pw:" + box.page.w + "in;--ph:" + box.page.h + "in;--m:" + box.margin + "in"; }
  /** (sub: the instructions — their words go in when the sheet is fitted, on two lines: fitSheet — or a key's line) */
  function head(a, v, title, sub) {
    var h = el("header", "gm-sheet-head");
    if (v.s.art) {
      var logo = el("span", "gm-sheet-logo");
      logo.setAttribute("aria-hidden", "true");
      var gr = icon("grapes");
      if (gr) logo.appendChild(gr);
      h.appendChild(logo);
    }
    var ts = el("div", "gm-sheet-titles");
    ts.appendChild(el("p", "gm-sheet-title", title));
    if (sub) ts.appendChild(el("p", "gm-sheet-intro wds-how", sub));
    h.appendChild(ts);
    a.appendChild(h);
  }
  /** The small print: which sheet it is, and "© 2026 grapevine.neta65.org". */
  function foot(a, meta, copy) {
    var f = el("footer", "gm-sheet-foot");
    f.appendChild(el("p", "gm-sheet-meta", meta));
    if (copy) f.appendChild(el("p", "gm-sheet-copy", copy));
    a.appendChild(f);
  }
  function sheetEl(v, cls) {
    var a = el("article", "gm-sheet wds-sheet" + (cls ? " " + cls : ""));
    a.lang = v.L;
    a.setAttribute("data-ink", v.s.ink);
    a.setAttribute("data-large", v.s.large ? "1" : "0");
    a.style.cssText = paperCss(v.box);
    return a;
  }
  /**
   * One puzzle → <article class="gm-sheet wds-sheet">. sh: GVWordSearch.sheet()'s; v: the run's view — { W, U, s (the
   * settings), p (the plan), L (the sheet's language), sw (its wordsearch.sheet.* words), title, box (the paper),
   * letter (the letters' size in squares), copy ("© 2026 grapevine.neta65.org") }; caps:
   * the answers drawn on it ("Show the answers"). Its grid's letters go in once it is fitted (fitSheet adds them), as do
   * its instructions' words on their two lines. The Meetings & contact strip (settings.info) is made here: across the
   * page (.is-full, over the small print) and, in landscape, under the grid (.is-left) and under the list (.is-side):
   * the layout chosen shows one of them (areas/word-search.css).
   */
  function buildSheet(sh, v, caps) {
    var W = v.W, U = v.U, s = v.s, L = v.L;
    var a = sheetEl(v);
    a.setAttribute("data-list", sh.list);
    head(a, v, v.title, W.howTo(s, v.sw, sh));
    a._wdsHow = W.howTo(s, v.sw, sh);
    if (s.name) {
      var nm = el("div", "gm-sheet-name");
      nm.appendChild(el("p", "gm-sheet-field", U.sheetWord(L, "name")));
      a.appendChild(nm);
    }
    var body = el("div", "gm-sheet-body wds-body");
    var gb = el("div", "wds-gridbox");
    gb.appendChild(buildGrid(W, sh, { letter: v.letter, caps: caps, later: true, label: fmt(v.sw.grid_label, { rows: sh.rows, cols: sh.cols }) }));
    body.appendChild(gb);
    var texts = sh.words.map(function (w) { return W.listEntry(w, sh.list, sh.lang).text; });
    var strip = W.stripPlan(s, sh.list, sh.strip, sh, texts), col = null;
    var info = function (box, cls) {
      var x = box ? U.contactStrip(L, box) : null;
      if (x) x.classList.add(cls);
      return x;
    };
    // (the layout that is tried first: fitSheet)
    a.setAttribute("data-layout", strip.side && sh.list !== "hidden" ? "side" : "below");
    if (strip.side) a.style.setProperty("--side-w", strip.side.w + "in");
    var side = info(strip.side, "is-side"), left = info(strip.left, "is-left"), full = info(strip.full, "is-full");
    if (left) body.appendChild(left);
    if (sh.list !== "hidden" || side) col = el("div", "wds-side");
    if (sh.list !== "hidden") {
      var ls = el("div", "wds-list");
      ls.appendChild(el("p", "wds-list-h", sh.list === "clues" ? v.sw.list_clues : sh.list === "lengths" ? v.sw.list_lengths : v.sw.list_words));
      var ul = el("ul", "wds-words");
      ul.setAttribute("role", "list");
      texts.forEach(function (t) { ul.appendChild(el("li", "", t)); });
      ls.appendChild(ul);
      col.appendChild(ls);
    }
    if (side) col.appendChild(side);
    if (col) body.appendChild(col);
    a.appendChild(body);
    if (full) a.appendChild(full);
    foot(a, U.sheetWord(L, "puzzle_of", { n: sh.index + 1, total: s.sheets, code: sh.code }), v.copy);
    return a;
  }
  /**
   * A puzzle's instructions, strip, list and grid fitted to its page (see the fitting at the top): data-layout ("below":
   * the list under the grid; "beside": beside it; in landscape "left": beside it, the strip under the grid, "side": the
   * strip under the list), --list-pt and the grid's size set on the sheet, then its letters added → { pt (the grid's
   * letters, points), size (the list's), layout, i (the size's place in SIZES, then LAST), intro (GVGamesUI.twoLines'
   * answer) }. from: the last sheet's result — a run's sheets are alike, so the search starts at its size (one of SIZES)
   * and finds what the preview's, which starts at the biggest, does: a smaller list never leaves the grid less room —
   * and where it leaves it no more (in landscape with the strip under the grid), the bigger one is taken. The steps
   * after it (a roomier layout REACH sizes down; LAST under the floor) start from what it found, so they do the same in
   * both. The sheet must be laid out (the preview, or #wds-print while it is measured).
   */
  function fitSheet(a, v, sh, from) {
    var body = a.querySelector(".wds-body"), gb = a.querySelector(".wds-gridbox"), list = a.querySelector(".wds-list");
    var svg = gb ? gb.querySelector("svg") : null;
    var how = v.U.twoLines(a.querySelector(".wds-how"), a._wdsHow, { minPt: v.s.large ? INTRO_MIN_LARGE : INTRO_MIN });
    if (!body || !gb || !svg) return { pt: 0, size: 0, layout: "below", i: 0, intro: how };
    var has = function (cls) { return !!a.querySelector(".gm-sheet-info." + cls); };
    var layouts = ["below"].concat(has("is-left") ? ["left"] : ["beside"], has("is-side") ? ["side"] : []);
    var rows = v.p.rows, cols = v.p.cols, large = v.s.large;
    // (sizes: SIZES, then LAST — the search goes through the first n; LAST only under the floor)
    var n = (large ? SIZES_LARGE : SIZES).length, sizes = (large ? SIZES_LARGE : SIZES).concat(large ? LAST_LARGE : LAST);
    var want = large ? WANT_LARGE : WANT, floor = large ? v.W.ROOM.floorLarge : v.W.ROOM.floor;
    var measure = function () {
      var cell = Math.min(gb.clientWidth / cols, gb.clientHeight / rows) / PX_IN;
      var fits = body.scrollHeight <= body.clientHeight + 1 && body.scrollWidth <= body.clientWidth + 1 && a.scrollHeight <= a.clientHeight + 1;
      return { fits: fits, cell: cell, pt: cell * 72 * v.letter };
    };
    // one size of the list, under the grid and beside it (lays: only these layouts): the layout that leaves the grid
    // bigger, the first of them when two leave it the same (null: none fits). The last first: with the strip under the
    // list the grid may be as tall as the page — the biggest there is, and the others need no look
    var tryAt = function (i, lays) {
      var at = null, ls = lays || layouts;
      a.style.setProperty("--list-pt", sizes[i] + "pt");
      for (var k = ls.length - 1; k >= 0; k--) {
        a.setAttribute("data-layout", ls[k]);
        var m = measure();
        if (!m.fits || !(m.cell > 0)) continue;
        m.size = sizes[i];
        m.layout = ls[k];
        m.i = i;
        if (!at || m.pt >= at.pt) at = m;
        if (m.layout === "side" && gb.clientHeight / rows <= gb.clientWidth / cols) break;
      }
      return at;
    };
    // the size found, or a list up to REACH sizes smaller in one of the layouts after its own (more room for the grid:
    // the list beside it, the strip under the list) when that gives the grid ROOMIER times its room — the squares as
    // they print (MAX_CELL): a grid already at its biggest gains nothing
    var cellOf = function (m) { return Math.min(m.cell, large ? MAX_CELL_LARGE : MAX_CELL); };
    var roomier = function (p0) {
      var more = layouts.slice(layouts.indexOf(p0.layout) + 1);
      for (var j = p0.i + 1; more.length && j < n && j <= p0.i + REACH; j++) {
        var m = tryAt(j, more);
        if (m && cellOf(m) >= cellOf(p0) * ROOMIER) return m;
      }
      return p0;
    };
    var pick = null;
    if (!list) {
      // (no list: the strip across the page, or beside the grid — whichever leaves the grid bigger)
      (has("is-side") ? ["below", "side"] : ["below"]).forEach(function (lay) {
        a.setAttribute("data-layout", lay);
        var m = measure();
        m.size = 0;
        m.layout = lay;
        m.i = 0;
        if (!pick || (m.fits && m.pt > pick.pt)) pick = m;
      });
      a.setAttribute("data-layout", pick.layout);
    } else {
      var i0 = from && from.i > 0 && from.i < n ? from.i : 0;
      var at0 = tryAt(i0), best = at0;
      if (at0 && at0.pt >= want) {
        // (a bigger list may still leave the grid big enough)
        pick = at0;
        for (var i = i0 - 1; i >= 0; i--) {
          var up = tryAt(i);
          if (up && up.pt >= want) pick = up; else break;
        }
      } else {
        for (var j = i0 + 1; j < n && !pick; j++) {
          var dn = tryAt(j);
          if (dn && (!best || dn.pt > best.pt)) best = dn;
          if (dn && dn.pt >= want) pick = dn;
        }
        // (none of them: the grid as big as it gets — with the biggest list that leaves it so)
        for (var b = i0 - 1; b >= 0 && best && !pick; b--) {
          var bigger = tryAt(b);
          if (bigger && bigger.pt >= best.pt) best = bigger; else break;
        }
      }
      if (pick) pick = roomier(pick);
      pick = pick || best || { size: sizes[n - 1], layout: "below", cell: 0, pt: 0, i: n - 1 };
      // (under the floor: the list's LAST sizes, the first that brings the grid over it — else the biggest grid of them)
      for (var x = n; x < sizes.length && pick.pt < floor; x++) {
        var less = tryAt(x);
        if (less && less.pt > pick.pt) pick = less;
      }
      a.style.setProperty("--list-pt", pick.size + "pt");
      a.setAttribute("data-layout", pick.layout);
      if (!pick.cell) { var m2 = measure(); pick.cell = m2.cell; }
    }
    var cell = Math.min(pick.cell, large ? MAX_CELL_LARGE : MAX_CELL);
    svg.style.width = r3(cell * cols) + "in";
    svg.style.height = r3(cell * rows) + "in";
    // (fitted: the grid's box hugs the grid, and the grid and its list sit together in the middle of what the page
    // leaves them — areas/word-search.css — instead of a small grid floating far from its list)
    a.setAttribute("data-fitted", "1");
    v.U.fitInfo(a);
    var g = svg.querySelector(".wds-letters");
    if (g && sh && !g.firstChild) addLetters(v.W, g, sh, v.letter);
    return { pt: r3(cell * 72 * v.letter), size: pick.size, layout: pick.layout, i: pick.i || 0, intro: how };
  }
  /** The answer keys of these sheets, on pages of keyPlan(s).per → [<article class="gm-sheet wds-sheet wds-keys">] —
   *  each with the Meetings & contact strip across the page, over the small print, while the owner requires it on every
   *  printed page (settings.infoAlways: keyPlan's strip, its room taken off the keys); its words are fitted once the page
   *  is laid out (addKeys). */
  function buildKeys(list, v) {
    var W = v.W, U = v.U, L = v.L, kp = W.keyPlan(v.s), out = [];
    var pages = Math.ceil(list.length / kp.per);
    for (var p = 0; p < pages; p++) {
      var a = sheetEl(v, "wds-keys");
      head(a, v, U.sheetWord(L, "answer_key"), v.title);
      var body = el("div", "gm-sheet-body wds-keygrid");
      body.style.cssText = "--across:" + kp.across + ";--down:" + kp.down;
      list.slice(p * kp.per, (p + 1) * kp.per).forEach(function (sh) {
        var fig = el("figure", "wds-key");
        fig.appendChild(el("figcaption", "wds-key-cap", U.sheetWord(L, "answers_for", { n: sh.index + 1, code: sh.code })));
        var box = el("div", "wds-keybox");
        box.appendChild(buildGrid(W, sh, { letter: v.letter, caps: true, label: "", top: true }));
        fig.appendChild(box);
        body.appendChild(fig);
      });
      a.appendChild(body);
      var strip = kp.strip ? U.contactStrip(L, kp.strip) : null;
      if (strip) { strip.classList.add("is-full"); a.appendChild(strip); }
      foot(a, U.sheetWord(L, "page_of", { n: p + 1, total: pages }), v.copy);
      out.push(a);
    }
    return out;
  }

  /* ---------------- the component ---------------- */
  document.addEventListener("alpine:init", function () {
    var Alpine = window.Alpine;

    Alpine.data("wordSearchBuilder", function (pageLang) {
      // outside Alpine's reactivity: the page's data, the cores, the memo (counts, supply, mine, the sheets made),
      // timers and the print run under way
      var W = null, G = null, U = null, D = null, base = null;
      var M = { rev: -1, counts: null, supply: null, mine: null, sheets: {} };
      var T = { save: 0, draw: 0, typed: 0, ro: 0, hidden: false, job: 0, check: 0, checkRev: -1 };
      var L = pageLang === "es" ? "es" : "en";

      return {
        ready: false,
        broken: false,
        rev: 0,
        s: {},
        idx: 0,
        showKey: false,
        busy: false,
        done: 0,
        asking: false,
        codeDraft: "",
        codeErr: false,
        // what the preview found on its sheet: the words left out, the words the pool lacked, the grid's letters (pt)
        last: { dropped: [], short: 0, pt: 0, intro: null },
        // the run's check: the puzzles (numbers from 1) that come out with fewer words — null until it is done
        runShort: null,

        /* ================= start-up ================= */
        init: function () {
          var self = this;
          W = window.GVWordSearch;
          G = window.GVGames;
          U = window.GVGamesUI;
          try { D = JSON.parse(document.getElementById("wds-data").textContent); } catch (e) { D = null; }
          if (!D || !W || !G || !U || typeof W.normalize !== "function" || !Array.isArray(D.items)) { this.broken = true; return; }
          // (infoAlways: the owner's rule — the strip on every printed page, whatever a link or this browser kept)
          base = { lang: L, infoAlways: U.infoAlways() };
          var s = W.fromHash(location.hash, base), fromLink = !!s;
          if (!s) {
            var saved = U.storage.get(GAME);
            if (saved && saved.s && typeof saved.s === "object") {
              var raw = saved.s;
              if (saved.page !== L) { raw = clone(raw); raw.lang = L; }
              s = W.normalize(raw, base);
            } else {
              s = W.normalize({}, base);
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
            var n = W.fromHash(location.hash, base);
            if (!n) return;
            if (!n.code) n.code = self.s.code;
            self.idx = 0;
            self.apply(n);
          });
          // the browser's own Print (Ctrl+P, the menu): every sheet made at once (a print cannot wait)
          U.watchPrint(GAME, {
            prepare: function () { return self.prepareAll() ? { paper: self.s.paper, orient: self.s.orient } : null; },
            cleanup: function () { self.cleanup(); },
          });
          // the preview's scale follows its column; a preview that could not be drawn while hidden is drawn now
          var later = window.requestAnimationFrame ? function (f) { return window.requestAnimationFrame(f); } : function (f) { return setTimeout(f, 16); };
          var resized = function () {
            if (T.ro) return;
            T.ro = later(function () { T.ro = 0; if (T.hidden) self.queueDraw(); else self.scale(); });
          };
          if (window.ResizeObserver && this.$refs.stage) {
            var ro = new ResizeObserver(resized);
            ro.observe(this.$refs.stage);
            if (this.$refs.preview) ro.observe(this.$refs.preview);
          } else {
            window.addEventListener("resize", resized);
          }
          // the fonts: the sheet fitted again once they are in
          U.onFonts(function () { self.queueDraw(); });
        },

        /* ================= the settings ================= */
        set: function (k, v) {
          var self = this;
          var raw = clone(this.s);
          raw[k] = v;
          if (!TYPED[k]) { this.apply(raw); return; }
          this.s = W.normalize(raw, base);
          clearTimeout(T.typed);
          T.typed = setTimeout(function () { T.typed = 0; self.changed(false); }, TYPE_WAIT);
        },
        flushTyped: function () {
          if (!T.typed) return;
          clearTimeout(T.typed);
          T.typed = 0;
          this.changed(false);
        },
        apply: function (raw) {
          this.s = W.normalize(raw, base);
          this.changed(false);
        },
        changed: function (first) {
          var self = this;
          clearTimeout(T.typed);
          T.typed = 0;
          this.rev++;
          M.sheets = {};
          this.stopCheck();
          this.idx = Math.max(0, Math.min(this.idx, this.s.sheets - 1));
          if (document.activeElement !== document.getElementById("wds-code")) { this.codeDraft = this.s.code; this.codeErr = false; }
          if (!first) {
            clearTimeout(T.save);
            T.save = setTimeout(function () { self.save(); }, 250);
          }
          if (this.linkInAddress()) {
            try { history.replaceState(history.state, "", location.pathname + location.search + W.encode(this.s)); } catch (e) { /* file:// */ }
          }
          this.queueDraw();
        },
        save: function () { U.storage.set(GAME, { v: 1, page: L, s: this.s }); },
        linkInAddress: function () { return !!W.fromHash(location.hash); },
        // the words: the builder's (the page's language: wordsearch.ui.*), the sheet's (its language: wordsearch.sheet.*)
        ui: function (k, vars) { return fmt((D && D.ui && D.ui[k]) || "", vars); },
        sw: function () { return (D && D.sheet && D.sheet[this.s.lang]) || {}; },
        defaultHow: function () {
          if (!W) return "";
          var raw = clone(this.s);
          raw.intro = "";
          return W.howTo(W.normalize(raw, base), this.sw());
        },
        // the line under the Instructions box: what fits on the sheet's two lines (macros/games.njk instructions)
        introNote: function () { return U ? U.introNote(this.last.intro, this.s.intro) : ""; },
        introCut: function () { return !!(this.last.intro && this.last.intro.cut); },
        // the difficulty: Custom starts from the preset it comes from; Expert keeps a list it can show
        setLevel: function (lv) {
          var raw = clone(this.s);
          if (lv === "custom" && raw.level !== "custom") {
            var p = W.plan(raw);
            ["rows", "cols", "words", "dirs", "list", "filler", "cross", "levels"].forEach(function (k) { raw[k] = p[k]; });
          }
          raw.level = lv;
          this.apply(raw);
        },
        levelLine: function () {
          if (!W) return "";
          var p = W.plan(this.s), d = p.dirs.join(","), arrows = p.dirs.map(function (x) { return W.ARROWS[x]; }).join(" ");
          var dirs = d === "E,S" ? this.ui("dirs_2") : d === "E,S,SE,NE" ? this.ui("dirs_4") : p.dirs.length === 8 ? this.ui("dirs_8")
            : this.ui(p.dirs.length === 1 ? "dirs_one" : "dirs_n", { arrows: arrows });
          return this.ui("level_line", { rows: p.rows, cols: p.cols, words: this.s.only ? this.mineCount() : p.words, dirs: dirs });
        },
        // the themes
        counts: function () {
          if (M.rev !== this.rev || !M.counts) {
            M.rev = this.rev;
            M.counts = W.themeCounts(D.items, this.s);
            M.supply = W.supply(D.items, this.s);
            M.mine = W.mineWords(this.s);
          }
          return M.counts;
        },
        themeOn: function (t) { return (this.s.off || []).indexOf(t) < 0; },
        themeN: function (t) { return (this.counts()[t]) || 0; },
        toggleTheme: function (t) {
          var off = (this.s.off || []).slice(), at = off.indexOf(t);
          if (at >= 0) off.splice(at, 1); else off.push(t);
          this.set("off", off);
        },
        // the words there are for a sheet (GVWordSearch.supply: your own after the inside check, the list's that can go
        // with them, a word inside another counted once)
        supply: function () { this.counts(); return M.supply || { mine: 0, list: 0, total: 0, need: 1 }; },
        mineCount: function () { return this.supply().mine; },
        poolOk: function () {
          if (!W || !this.ready) return true;
          var n = this.supply();
          return n.total >= n.need;
        },
        poolLine: function () {
          if (!W || !this.ready) return "";
          var n = this.supply();
          if (this.s.only && !n.mine) return this.ui("only_none");
          if (n.total >= n.need) return this.ui("pool", { n: n.total });
          return this.ui("pool_short", { have: n.total, need: n.need });
        },
        /** No word at all for a sheet (every theme off, "Only my words" with none): no sheet, nothing to print. */
        empty: function () { return !!W && this.ready && !this.broken && this.supply().total === 0; },
        emptyText: function () { return this.ui(this.s.only ? "only_none" : "empty_themes"); },
        /** Each line of your own words the builder could not use, and why. */
        mineNotes: function () {
          var self = this;
          this.counts();
          var bad = (M.mine && M.mine.bad) || [], out = [], many = false;
          bad.forEach(function (b) {
            if (b.why === "many") { many = true; return; }
            out.push(self.ui("mine_" + b.why, { word: b.word, n: b.n, max: b.max }));
          });
          if (many) out.push(this.ui("mine_many"));
          return out;
        },
        // the Custom panel
        dirOn: function (d) { return (this.s.dirs || []).indexOf(d) >= 0; },
        toggleDir: function (d) {
          var dirs = (this.s.dirs || []).slice(), at = dirs.indexOf(d);
          if (at >= 0) { if (dirs.length < 2) return; dirs.splice(at, 1); } else dirs.push(d);
          this.set("dirs", dirs);
        },
        levelOn: function (n) { return (this.s.levels || []).indexOf(n) >= 0; },
        toggleLevelN: function (n) {
          var lv = (this.s.levels || []).slice(), at = lv.indexOf(n);
          if (at >= 0) { if (lv.length < 2) return; lv.splice(at, 1); } else lv.push(n);
          this.set("levels", lv);
        },
        /** A stepper's − or + (aria-disabled at its limit, never disabled: the focus stays on it). */
        step: function (k, d, lo, hi) {
          var n = this.s[k] + d;
          if (n >= lo && n <= hi) this.set(k, n);
        },
        numInput: function (k, v, lo, hi) {
          if (/^\d{1,3}$/.test(String(v).trim())) {
            var n = +v;
            if (n >= lo && n <= hi && n !== this.s[k]) this.set(k, n);
          }
        },
        // the game code
        codeDone: function () {
          var c = G.cleanCode(this.codeDraft);
          if (!c) { this.codeErr = true; return; }
          this.codeErr = false;
          this.codeDraft = c;
          if (c !== this.s.code) this.set("code", c);
        },
        newCode: function () {
          this.codeErr = false;
          this.set("code", G.newCode());
          this.codeDraft = this.s.code;
        },

        /* ================= the lines around the preview ================= */
        /** The pager's line: "Sheet 1 of 10" — the shared words every game's pager says (games.ui.sheet_n). */
        pagerLine: function () { return U.ui("sheet_n", { n: this.idx + 1, total: this.s.sheets }); },
        pagesLine: function () {
          if (!W) return "";
          var n = W.pagesOf(this.s).total;
          var paper = U.ui(this.s.paper === "a4" ? "paper_a4" : "paper_letter");
          return U.ui(n === 1 ? "pages_one" : "pages_many", { n: n, paper: paper });
        },
        busyText: function () { return this.ui("busy_n", { done: this.done, total: this.s.sheets }); },
        previewLabel: function () {
          return this.showKey ? this.ui("key_of", { n: this.idx + 1 }) : this.ui("preview_of", { n: this.idx + 1, total: this.s.sheets });
        },
        /** The notes above the preview's sheet: this sheet's words left out or lacking, the other puzzles that come out
         *  with fewer words, a crowded page, Large print's smaller grid. */
        notes: function () {
          var self = this, out = [];
          if (!W || !this.ready || this.empty()) return out;
          var last = this.last, fit = [], room = [];
          (last.dropped || []).forEach(function (d) {
            if (d.why === "inside") out.push(self.ui("inside", { word: d.word, other: d.other }));
            else if (d.why === "room") room.push(d.word);
            else fit.push(d.word);
          });
          if (fit.length) out.push(this.ui(fit.length === 1 ? "fit_one" : "fit_many", { n: fit.length, words: fit.join(", ") }));
          if (room.length) {
            // ("Or turn off Meetings & contact" only where a visitor may: never while the owner requires it)
            out.push(this.ui(room.length === 1 ? "room_one" : "room_many", { n: room.length, words: room.join(", ") }) +
              (this.s.info && !this.s.infoAlways ? " " + this.ui("room_info") : ""));
          }
          if (last.short > 0) {
            var need = this.s.only ? this.mineCount() : W.plan(this.s).words;
            out.push(this.ui("short_sheet", { have: Math.max(0, need - last.short), need: need }));
          }
          // (the other puzzles of the run with fewer words: named only when one of them is not the sheet shown)
          var run = this.runShort || [], me = this.idx + 1;
          if (run.some(function (n) { return n !== me; })) {
            var list = run.slice(0, RUN_LIST).join(", ");
            if (run.length > RUN_LIST) list = this.ui("run_more", { list: list, n: run.length - RUN_LIST });
            out.push(this.ui(run.length === 1 ? "run_one" : "run_many", { list: list, total: this.s.sheets }));
          }
          if (last.pt > 0 && last.pt < (this.s.large ? CROWDED_LARGE : CROWDED)) out.push(this.ui("crowded"));
          if (this.s.large) {
            var p = W.plan(this.s), raw = clone(this.s);
            raw.large = false;
            var q = W.plan(W.normalize(raw, base));
            if (p.rows !== q.rows || p.cols !== q.cols) out.push(this.ui("large_capped", { rows: p.rows, cols: p.cols, words: p.words }));
          }
          return out;
        },
        go: function (d) {
          var n = Math.max(0, Math.min(this.idx + d, this.s.sheets - 1));
          if (n === this.idx) return;          // (at the first or the last: the button says aria-disabled)
          this.idx = n;
          this.draw();
        },

        /* ================= drawing ================= */
        /** The run's view for buildSheet (its header says what is in it). */
        view: function () {
          var s = this.s, sw = (D.sheet && D.sheet[s.lang]) || {};
          return {
            W: W, U: U, s: s, p: W.plan(s), L: s.lang, sw: sw, title: String(s.title || "").replace(/\s+/g, " ").trim() || sw.title,
            box: G.sheetBox(s.paper, s.orient), letter: s.large ? W.LETTER_LARGE : W.LETTER,
            copy: U.copyright(),
          };
        },
        /** Sheet i of these settings (kept until they change; "All the same": sheet 1's, numbered i). */
        sheetAt: function (i) {
          if (M.sheets[i]) return M.sheets[i];
          var sh;
          if (this.s.same && i > 0) {
            sh = clone(this.sheetAt(0));
            sh.index = i;
          } else {
            sh = W.sheet(D.items, this.s, i);
          }
          M.sheets[i] = sh;
          return sh;
        },
        queueDraw: function () {
          var self = this;
          if (T.draw) return;
          var run = function () { T.draw = 0; self.draw(); };
          T.draw = window.requestAnimationFrame ? window.requestAnimationFrame(run) : setTimeout(run, 16);
        },
        /** The preview: sheet idx (with its answers when asked), built, fitted and scaled to its column. */
        draw: function () {
          var stage = this.$refs.stage;
          if (!this.ready || !stage) return;
          if (this.empty()) {                  // (no words: the panel instead of a sheet)
            stage.textContent = "";
            this.last = { dropped: [], short: 0, pt: 0, intro: null };
            return;
          }
          T.hidden = !stage.offsetWidth;
          if (T.hidden) return;
          try {
            var sh = this.sheetAt(this.idx), v = this.view();
            var a = buildSheet(sh, v, this.showKey);
            stage.textContent = "";
            stage.appendChild(a);
            var f = fitSheet(a, v, sh);
            this.last = { dropped: sh.dropped, short: sh.short || 0, pt: f.pt, intro: f.intro };
            this.scale();
            this.startCheck();
          } catch (e) {
            if (window.console) console.error("[word-search]", e);
          }
        },
        /* ---- the run's check: every puzzle of the run made (and kept for printing) a few at a time, after the preview
           is drawn, so the notes can name the ones that come out with fewer words ---- */
        startCheck: function () {
          var self = this;
          if (T.check || T.checkRev === this.rev) return;
          T.checkRev = this.rev;
          var rev = this.rev, at = 0, end = this.s.same ? 1 : this.s.sheets;
          var turn = function () {
            T.check = 0;
            if (self.rev !== rev) return;
            var t0 = Date.now();
            try {
              while (at < end && Date.now() - t0 < CHECK_MS) self.sheetAt(at++);
            } catch (e) {
              if (window.console) console.error("[word-search]", e);
              return;
            }
            if (at < end) { T.check = setTimeout(turn, 0); return; }
            self.runFrom(end);
          };
          T.check = setTimeout(turn, 0);
        },
        stopCheck: function () {
          clearTimeout(T.check);
          T.check = 0;
          T.checkRev = -1;
          this.runShort = null;
        },
        /** The run's puzzles (numbers from 1) with words left out ("fit", "room") or lacking, from the sheets made. */
        runFrom: function (end) {
          // (a sheet short of words when the line under the themes already says there are too few is no news: only one
          // the pool should have filled is named)
          var out = [], told = !this.poolOk();
          for (var i = 0; i < end; i++) {
            var sh = M.sheets[i];
            if (!sh) return;
            var less = (sh.short > 0 && !told) || (sh.dropped || []).some(function (d) { return d.why === "fit" || d.why === "room"; });
            if (less) out.push(i + 1);
          }
          // ("All the same": every sheet is sheet 1, and the preview's own note says what it lacks)
          this.runShort = this.s.same ? [] : out;
        },
        /** The preview sheet scaled to the stage's width (never above its real size) — where the column sticks beside the
         *  settings, no taller than the column leaves it (never under K_LEAST) — and centred. */
        scale: function () {
          var stage = this.$refs.stage, a = stage && stage.firstElementChild;
          if (!a || !a.offsetWidth) return;
          var aside = stage.closest ? stage.closest(".gm-aside") : null;
          var cs = aside ? getComputedStyle(aside) : null, maxH = 0;
          if (cs && cs.position === "sticky") {
            var room = parseFloat(cs.maxHeight);
            var above = stage.getBoundingClientRect().top - aside.getBoundingClientRect().top + aside.scrollTop;
            if (room > 0) maxH = Math.max(K_LEAST * a.offsetHeight, room - above - (parseFloat(cs.paddingBottom) || 0));
          }
          var k = U.fitPaper(stage, a, { maxH: maxH });
          a.style.left = Math.max(0, Math.round((stage.clientWidth - a.offsetWidth * k) / 2)) + "px";
        },

        /* ================= printing ================= */
        /** "Print or save as PDF": the sheets CHUNK at a time into #wds-print (fitted while laid out out of sight), the
         *  answer keys, then GVGamesUI.print. A change of the settings meanwhile starts again; the browser's own Print
         *  (prepareAll) takes over a run under way. */
        printNow: function () {
          var self = this;
          this.flushTyped();
          if (this.busy || this.empty()) return;
          var root = document.getElementById("wds-print");
          if (!root) return;
          this.save();                  // (what was printed is what comes back)
          this.busy = true;
          this.done = 0;
          var job = ++T.job, at = 0, rev = -1, made = [], v = null, fit = null;
          var fail = function (e) {
            if (e && window.console) console.error("[word-search]", e);
            self.cleanup();
            self.busy = false;
          };
          var step = function () {
            if (T.job !== job) { self.busy = false; return; }
            try {
              if (rev !== self.rev) {         // (new settings: from the start)
                rev = self.rev;
                at = 0;
                made = [];
                fit = null;
                v = self.view();
                root.textContent = "";
                root.classList.add("is-measuring");
              }
              var end = Math.min(self.s.sheets, at + CHUNK);
              for (; at < end; at++) {
                var sh = self.sheetAt(at), a = buildSheet(sh, v, false);
                root.appendChild(a);
                fit = fitSheet(a, v, sh, fit);
                made.push(sh);
              }
              self.done = at;
              if (at < self.s.sheets) { setTimeout(step, 0); return; }
              self.addKeys(root, made, v);
              root.classList.remove("is-measuring");
              self.runFrom(self.s.same ? 1 : self.s.sheets);
            } catch (e) { fail(e); return; }
            self.busy = false;
            U.print(GAME, { paper: self.s.paper, orient: self.s.orient, root: root, cleanup: function () { self.cleanup(); } });
          };
          setTimeout(function () {
            var f = null;
            try { f = document.fonts && document.fonts.ready; } catch (e) { f = null; }
            if (f && typeof f.then === "function") f.then(step, step); else step();
          }, 30);
        },
        /** The answer keys after the puzzles (none; one for all when every sheet is the same). */
        addKeys: function (root, made, v) {
          if (this.s.key === "none" || !made.length) return;
          // (laid out in the measuring container: a key page's strip gets its words fitted there)
          buildKeys(this.s.same ? made.slice(0, 1) : made, v).forEach(function (a) { root.appendChild(a); U.fitInfo(a); });
        },
        /** Every sheet at once (the browser's own Print: beforeprint cannot wait) → true when there are sheets. */
        prepareAll: function () {
          if (!this.ready) return false;
          this.flushTyped();
          if (this.empty()) return false;
          var root = document.getElementById("wds-print");
          if (!root) return false;
          T.job++;
          this.busy = false;
          var v = this.view(), made = [], fit = null;
          root.textContent = "";
          root.classList.add("is-measuring");
          for (var i = 0; i < this.s.sheets; i++) {
            var sh = this.sheetAt(i), a = buildSheet(sh, v, false);
            root.appendChild(a);
            fit = fitSheet(a, v, sh, fit);
            made.push(sh);
          }
          this.addKeys(root, made, v);
          root.classList.remove("is-measuring");
          this.runFrom(this.s.same ? 1 : this.s.sheets);
          return true;
        },
        /** After the print (afterprint), or a run that failed: the container emptied. */
        cleanup: function () {
          var root = document.getElementById("wds-print");
          if (root) { root.textContent = ""; root.classList.remove("is-measuring"); }
        },

        /* ================= the link, starting over ================= */
        copyLink: function (btn) {
          this.flushTyped();
          this.save();                  // (what was shared is what comes back)
          U.copyLink(W.encode(this.s), { btn: btn, field: this.$refs.linkField });
        },
        isFresh: function () { return W.encode(this.s) === W.encode(W.normalize({ code: this.s.code }, base)); },
        askStartOver: function () {
          var self = this;
          this.flushTyped();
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
          U.clearHash();
          this.idx = 0;
          this.showKey = false;
          this.codeErr = false;
          this.s = W.normalize({ code: G.newCode() }, base);
          this.codeDraft = this.s.code;
          this.changed(true);
          this.save();
          if (asked) this.$nextTick(function () { if (self.$refs.overBtn) self.$refs.overBtn.focus(); });
        },
      };
    });
  });
})();
