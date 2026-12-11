/* The Grapevine & La Viña Crossword builder on /games/crossword/ (src/pages/games-crossword.njk): the page's Alpine
   component, "crosswordBuilder". The puzzles' logic — the settings, the pool, the seeded layout, the numbering, the
   one-page fit, the link — is crossword-core.js (window.GVCrossword, loaded just before this file;
   tests/test_r40_crossword.py) on games-core.js (window.GVGames); what every game does in a browser — storage, "Copy a
   link", printing, the live region, the paper's scale — is games-ui.js (window.GVGamesUI). This file is the screen:
     · the settings form (four groups: your puzzle, difficulty — Custom opens its own settings —, clues — the topics
       with their counts, your own clues, "Only my clues" —, sheets and paper), every change normalized by
       GVCrossword.normalize and drawn at once in the preview — the typed words (the title, the instructions, your own
       clues) a moment after the last key (TYPE_WAIT);
     · the preview: the real sheet (the same DOM that prints), in inches and points, scaled to its stage's width and
       centred (scale: where the column sticks beside the settings, no taller than the column leaves it, its foot
       above the column's faded edge — as bingo.js does); "Sheet 3 of 10" with previous / next; "Show the answers"
       draws that sheet's answer key instead; the notes under the actions say what the sheet shown could not have as
       asked (fewer clues than words asked for, your own clues that could not join the grid or that are more than
       the level's words — named —, words taken off so it fits on one page, with the ways to more room that apply — a
       sheet that could not have the Meetings & contact strip would say so too, where a visitor may turn it off);
     · on each puzzle (settled: measured the same way in the preview and for the paper): the instructions — the
       visitor's own, or the sheet words' — on two lines at most (GVGamesUI.twoLines; the line under their box says what
       is left out), and the Meetings & contact strip (GVGamesUI.contactStrip + fitInfo) where the core's fit puts it
       (plan.strip); a key has no instructions, and the strip only while the owner requires it on every printed page
       (settings.infoAlways — GVGamesUI.infoAlways in the core's base —: in the very place its puzzle has it);
     · the fit, checked: the core sizes each sheet from its estimate (crossword-core.js fit); once drawn, settle()
       measures it (from settled) and, should something stick out of the sheet's body, makes THAT part smaller — the
       squares (never under data-min-cell) when it is the grid and its word bank, the clues (0.5 pt at a time, never
       under the floor the sheet carries: data-min-pt, 7 pt — 11 in Large print) when it is the clues — and, once the
       squares are smaller, puts the clues back up toward the planned size while it all fits; never bigger than
       planned. A sheet still sticking out at the floors (this device's fonts measure wider than the estimate) is made
       again with less room (GVCrossword.sheet's squeeze: fewer words or smaller sizes; SQUEEZE_MAX times at most);
     · ahead: a moment after each change, the other sheets are made in small slices while the page is idle, so
       "Print" and the browser's own Print find them made;
     · printing: "Print or save as PDF" makes every sheet a few at a time (the page answers meanwhile; "Getting the
       sheets ready…"), then GVGamesUI.print fills #xw-print with the puzzles and, after them, their answer keys (one a
       distinct puzzle: one for "All the same"), settles each, puts the paper's @page rule and html[data-print=
       "crossword"] in place, waits for the fonts and calls the print window; the browser's own Print (Ctrl+P: on
       beforeprint, GVGamesUI.watchPrint) makes them all at once — a browser's print cannot wait; afterprint takes it
       all away again;
     · the link: "Copy a link to these settings" puts the settings in the address's #hash (GVCrossword.encode) and
       copies it (GVGamesUI.copyLink); a page opened with one makes the very same sheets (GVCrossword.fromHash, on the
       defaults); while the address holds a link it follows every change (history.replaceState);
     · memory: the last settings stay in this browser (GVGamesUI.storage "gv-games:crossword": { v, page, s }) — a
       first visit's game code at once —; everything works without it (a private window, storage blocked). The sheet's
       language comes back only on the page language it was chosen on (the other page's default is its own).
     · "Start over" asks first, in the page, then forgets it all: the starting settings and a new code.
   window.GVCrosswordBuilder = true says this file ran: the page's notice outside the component shows when it did not.
   The clues (#xw-data: crossword.items, checked at build by eleventy/filters/crossword.js), the themes, the builder's
   words (crossword.ui.*, the page's language) and the sheet words of BOTH languages (crossword.sheet.*; the ones all
   games share, games.sheet.*, through GVGamesUI.sheetWord) come from the page; the strip's facts and its QR codes from
   the layout (#gm-info, games-ui.js); the logo from <template id="xw-icons"> (copied). Never innerHTML: every word the
   CSV or the visitor wrote goes in with textContent / x-text. */
(function () {
  "use strict";

  var GAME = "crossword";
  var TYPE_WAIT = 300;        // ms after the last key before a typed word redraws, is kept and goes in the link
  var SAVE_WAIT = 250;        // ms after a change before it is kept in this browser
  var SLICE_MS = 40;          // printing: the sheets are made in slices this long, the page answering in between
  var IDLE_WAIT = 400;        // ms after a change before the other sheets are made ahead, a slice at a time
  var SQUEEZE_MAX = 2;        // a sheet that still sticks out at the smallest sizes is made again with less room
  var K_LEAST = 0.3;          // the stuck preview column's sheet never smaller than this (a short window: it scrolls)
  var INTRO_MIN = 8, INTRO_MIN_LARGE = 11;   // the instructions' smallest size (points): two lines of them at most
  var TYPED = { title: 1, intro: 1, mine: 1 };

  /* ---------------- small helpers ---------------- */
  function trim(s) { return String(s == null ? "" : s).replace(/^\s+|\s+$/g, ""); }
  function clone(o) { return JSON.parse(JSON.stringify(o)); }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = String(text);
    return e;
  }
  function px(v) { return parseFloat(v) || 0; }

  /* ---------------- the sheet (the same markup as the page's no-JS sample: games-crossword.njk sheetHtml) ---------------- */
  /** A puzzle (o.kind "puzzle") or its answer key ("key") as an <article class="gm-sheet xw-sheet">.
   *  o: { kind, name (the Name line), title (typed, "" = the sheet words'), intro (a puzzle's line under it), total
   *  (puzzles in all), logo (an svg to copy), gridLabel (the grid's name for a screen reader, in the page's language:
   *  labelLang), strip (the Meetings & contact strip's element where its plan puts it: plan.strip — a puzzle's, and a
   *  key's while the owner requires it on every page: build) }. The instructions' two lines and the strip's words are
   *  measured once the sheet is laid out (settled). */
  function sheetEl(sh, W, o, G) {
    var p = sh.plan, key = o.kind === "key", strip = o.strip && p.strip ? o.strip : null;
    var art = el("article", "gm-sheet xw-sheet");
    art.setAttribute("lang", sh.lang);
    art.setAttribute("data-kind", key ? "key" : "puzzle");
    art.setAttribute("data-mode", p.mode);
    art.setAttribute("data-large", sh.large ? "1" : "0");
    // (for settle: the floors, the clue size planned, and the planned heights of the grid with its bank and of the
    // clues — inches —, which it weighs when the two are stacked)
    art.setAttribute("data-min-pt", String(p.minPt));
    art.setAttribute("data-min-cell", String(p.minCell));
    art.setAttribute("data-plan-pt", String(p.cluePt));
    art.setAttribute("data-plan-left", String(p.heights.left || 0));
    art.setAttribute("data-plan-clues", String(p.heights.clues || 0));
    var vars = { "--pw": p.box.page.w + "in", "--ph": p.box.page.h + "in", "--m": p.box.margin + "in", "--cell": p.cell + "in",
                 "--clue": p.cluePt + "pt", "--num": p.numPt + "pt", "--letter": p.letterPt + "pt", "--title": p.titlePt + "pt",
                 "--sub": p.subPt + "pt", "--rows": String(sh.rows), "--cols": String(sh.cols), "--ccols": String(p.cols) };
    if (strip) {
      art.setAttribute("data-strip", p.strip.place);
      if (p.strip.place === "corner") art.setAttribute("data-corner", p.strip.v + "-" + p.strip.h);
      vars["--strip"] = p.strip.box.w + "in";
    }
    Object.keys(vars).forEach(function (k) { art.style.setProperty(k, vars[k]); });
    // the head: the grapes, the title, the line under it
    var head = el("header", "gm-sheet-head");
    var logo = el("span", "gm-sheet-logo");
    logo.setAttribute("aria-hidden", "true");
    if (o.logo) logo.appendChild(o.logo.cloneNode(true));
    var titles = el("div", "gm-sheet-titles");
    titles.appendChild(el("p", "gm-sheet-title xw-title", o.title || W.title));
    titles.appendChild(el("p", "gm-sheet-sub xw-sub", key ? G.fmt(W.answers_for, { n: sh.puzzle, code: sh.code })
      : o.intro));
    if (!key) art._xwIntro = o.intro;
    head.appendChild(logo);
    head.appendChild(titles);
    art.appendChild(head);
    if (!key && o.name) {
      var nm = el("div", "gm-sheet-name"), f = el("p", "gm-sheet-field");
      f.appendChild(el("span", "", W.name));
      nm.appendChild(f);
      art.appendChild(nm);
    }
    // the body: the grid (its letter squares only) and the bank; the clues (a key: the answers)
    var body = el("div", "gm-sheet-body xw-body"), left = el("div", "xw-left");
    var grid = el("div", "xw-grid");
    grid.setAttribute("role", "img");
    grid.setAttribute("aria-label", o.gridLabel || "");
    // (the label is in the page's language: said with its voice inside a sheet in the other one)
    if (o.labelLang && o.labelLang !== sh.lang) grid.setAttribute("lang", o.labelLang);
    sh.cells.forEach(function (c) {
      var x = el("span", "xw-c" + (!key && c.show ? " is-shown" : ""));
      x.style.gridArea = (c.r + 1) + "/" + (c.c + 1);
      if (c.n) x.appendChild(el("span", "xw-n", c.n));
      if (key || c.show) x.appendChild(el("span", "xw-l", c.ch));
      grid.appendChild(x);
    });
    left.appendChild(grid);
    if (!key && sh.bank.length) {
      var bank = el("div", "xw-bank");
      bank.appendChild(el("p", "xw-h", W.bank));
      var words = el("p", "xw-bank-words");
      // (a space between the words: where a line may break — after a word's dot, never before it)
      sh.bank.forEach(function (b, i) {
        if (i) words.appendChild(document.createTextNode(" "));
        words.appendChild(el("span", "xw-bw", b));
      });
      bank.appendChild(words);
      left.appendChild(bank);
    }
    // (the strip: under the grid or in its empty corner, under the clues or after the last of them, else across the page)
    if (strip && (p.strip.place === "left" || p.strip.place === "corner")) left.appendChild(strip);
    body.appendChild(left);
    var clues = el("div", "xw-clues");
    [["across", sh.across], ["down", sh.down]].forEach(function (part) {
      if (!part[1].length) return;
      var list = el("div", "xw-list");
      list.appendChild(el("p", "xw-h", W[part[0]]));
      var ol = el("ol", "xw-ol");
      part[1].forEach(function (e) {
        var li = el("li", "xw-clue");
        li.appendChild(el("b", "", e.n));
        var t = el("span", "", key ? e.answer.toUpperCase() : e.clue);
        if (!key && sh.lengths && e.enumeration) {
          t.appendChild(document.createTextNode(" "));
          t.appendChild(el("span", "xw-enum", "(" + e.enumeration + ")"));
        }
        li.appendChild(t);
        ol.appendChild(li);
      });
      list.appendChild(ol);
      clues.appendChild(list);
    });
    if (strip && p.strip.place === "flow") clues.appendChild(strip);
    body.appendChild(clues);
    if (strip && p.strip.place === "right") body.appendChild(strip);
    art.appendChild(body);
    if (strip && p.strip.place === "full") art.appendChild(strip);
    // the small print, as every game's sheet has it: the puzzle and its code on the left, "© 2026 grapevine.neta65.org"
    // on the right (Word Search's)
    var foot = el("footer", "gm-sheet-foot");
    foot.appendChild(el("p", "gm-sheet-meta", G.fmt(W.puzzle_of, { n: sh.puzzle, total: o.total, code: sh.code })));
    if (W.copy) foot.appendChild(el("p", "gm-sheet-copy", W.copy));
    art.appendChild(foot);
    return art;
  }
  /** What sticks out of the sheet's body: "" (nothing), "left" (the grid and its word bank) or "clues". Beside the
   *  clues, the left column sticks out when it is lower or wider than the body, else the clues do; stacked ("below"),
   *  the part taller than the core planned it (data-plan-left, data-plan-clues: inches) by more. Layout sizes
   *  (offsetHeight …): the preview's scale is a transform, which they leave out. */
  function sticksOut(art) {
    var body = art.querySelector(".xw-body"), left = art.querySelector(".xw-left"), clues = art.querySelector(".xw-clues");
    if (!body || !left || !clues) return "";
    var bh = body.clientHeight + 1, bw = body.clientWidth + 1;
    if (body.scrollHeight <= bh && body.scrollWidth <= bw) return "";
    if (art.getAttribute("data-mode") === "beside") return left.offsetWidth > bw || left.offsetHeight > bh ? "left" : "clues";
    var overLeft = left.offsetHeight / 96 - px(art.getAttribute("data-plan-left"));
    var overClues = clues.offsetHeight / 96 - px(art.getAttribute("data-plan-clues"));
    return overLeft > overClues ? "left" : "clues";
  }
  /** The strip in the grid's empty corner (data-strip "corner") comes on a letter square: the squares are smaller than
   *  planned, so their corner is too. */
  function strikes(art) {
    var strip = art.getAttribute("data-strip") === "corner" ? art.querySelector(".gm-sheet-info") : null;
    if (!strip) return false;
    var b = strip.getBoundingClientRect(), all = art.querySelectorAll(".xw-c");
    for (var i = 0; i < all.length; i++) {
      var c = all[i].getBoundingClientRect();
      if (c.left < b.right && c.right > b.left && c.top < b.bottom && c.bottom > b.top) return true;
    }
    return false;
  }
  /** The sheet measured: while something sticks out (sticksOut), THAT part is made smaller — the squares 0.01 in
   *  (down to data-min-cell) when it is the grid and its bank, the clues 0.5 pt (down to data-min-pt) when it is
   *  the clues; a part at its floor, or squares that made the bank no shorter (narrower, it wraps more), hand over
   *  to the other (the bank's words are the clues' size). Once the squares are smaller, the clues go back up toward
   *  the planned size (data-plan-pt) while everything still fits. Never bigger than planned. Returns true when it
   *  fits; false when it still sticks out at the floors, or smaller squares would come under the strip in their
   *  corner (strikes) — the builder then makes that sheet again with less room (GVCrossword.sheet's squeeze: no strip
   *  in a corner then). */
  function settle(art) {
    if (!art.isConnected) return true;
    var pt = px(art.style.getPropertyValue("--clue")), cell = px(art.style.getPropertyValue("--cell"));
    var plan = px(art.getAttribute("data-plan-pt")) || pt;
    var minPt = px(art.getAttribute("data-min-pt")) || 7, minCell = px(art.getAttribute("data-min-cell")) || 0.28;
    var left = art.querySelector(".xw-left"), body = art.querySelector(".xw-body"), smaller = false;
    var setPt = function (v) { pt = v; art.style.setProperty("--clue", v + "pt"); };
    var setCell = function (v) { cell = Math.round(v * 1000) / 1000; art.style.setProperty("--cell", cell + "in"); };
    var canPt = function () { return pt - 0.5 >= minPt - 1e-9; };
    var canCell = function () { return cell - 0.01 >= minCell - 1e-9; };
    var part = sticksOut(art);
    for (var i = 0; part && i < 80; i++) {
      if (part === "left" && canCell()) {
        var h0 = left ? left.offsetHeight : 0, wide = left && body && left.offsetWidth > body.clientWidth + 1;
        setCell(cell - 0.01);
        // (a column too tall whose bank wrapped more than its squares gave: the bank's words smaller instead)
        if (!wide && left && left.offsetHeight >= h0 && canPt()) { setCell(cell + 0.01); setPt(pt - 0.5); }
        else smaller = true;
      } else if (part === "left" && !art.querySelector(".xw-bank")) return false;    // (squares at their floor, no bank)
      else if (canPt()) setPt(pt - 0.5);
      else if (canCell()) { setCell(cell - 0.01); smaller = true; }
      else return false;
      part = sticksOut(art);
    }
    if (part) return false;
    while (smaller && pt + 0.5 <= plan + 1e-9) {
      setPt(pt + 0.5);
      if (sticksOut(art)) { setPt(pt - 0.5); break; }
    }
    return !(smaller && strikes(art));
  }
  /** A sheet just put in its place (the preview's stage, or #xw-print while it is measured): its instructions on their
   *  two lines (GVGamesUI.twoLines → art._xwTwo, for the line under the Instructions box), everything fitted (settle), the
   *  strip's words at their size (GVGamesUI.fitInfo). Returns settle's answer. */
  function settled(art, U) {
    if (art._xwIntro) {
      var min = art.getAttribute("data-large") === "1" ? INTRO_MIN_LARGE : INTRO_MIN;
      art._xwTwo = U.twoLines(art.querySelector(".xw-sub"), art._xwIntro, { minPt: min });
    }
    var ok = settle(art);
    U.fitInfo(art);
    return ok;
  }

  document.addEventListener("alpine:init", function () {
    var Alpine = window.Alpine;

    Alpine.data("crosswordBuilder", function (pageLang) {
      // outside Alpine's reactivity: the page's data, the cores, the memo of the pool and of the sheets made, timers
      var X = null, G = null, U = null, D = null, base = null, logo = null;
      var M = { rev: -1, pool: null, counts: null, sheets: {}, squeeze: {} };
      var T = { save: 0, draw: 0, typed: 0, ro: 0, ahead: 0, job: 0 };
      var L = pageLang === "es" ? "es" : "en";

      return {
        ready: false,
        broken: false,
        rev: 0,
        s: {},
        idx: 0,
        showKey: false,
        codeDraft: "",
        codeErr: false,
        // what the instructions' two lines hold of them on the sheet shown (GVGamesUI.twoLines)
        intro: null,
        busy: false,
        done: 0,
        asking: false,

        /* ================= start-up ================= */
        init: function () {
          var self = this;
          X = window.GVCrossword;
          G = window.GVGames;
          U = window.GVGamesUI;
          D = U ? U.readJson("xw-data") : null;
          if (!X || !G || !U || !D || !Array.isArray(D.items)) { this.broken = true; return; }
          var tpl = document.getElementById("xw-icons");
          var holder = tpl && tpl.content ? tpl.content.querySelector('[data-i="grapes"] svg') : null;
          logo = holder || null;
          // (infoAlways: the owner's rule — the strip on every printed page, whatever a link or this browser kept)
          base = { lang: L, infoAlways: U.infoAlways() };
          var s = X.fromHash(location.hash, base), fromLink = !!s;
          if (!s) {
            var saved = U.storage.get(GAME);
            if (saved && saved.s && typeof saved.s === "object") {
              var raw = clone(saved.s);
              if (saved.page !== L) raw.lang = L;
              s = X.normalize(raw, base);
            } else {
              s = X.normalize({}, base);
            }
          }
          var drew = !s.code;
          if (drew) s.code = G.newCode();
          this.s = X.normalize(s, base);
          this.codeDraft = this.s.code;
          this.ready = true;
          this.changed(true);
          // a first visit: its code kept at once (a reload makes the same sheets); a link's lives in the address
          if (drew && !fromLink) this.save();
          // a link pasted into this tab's address (a #hash only: no reload)
          window.addEventListener("hashchange", function () {
            var n = X.fromHash(location.hash, base);
            if (!n) return;
            if (!n.code) n.code = self.s.code;
            self.idx = 0;
            self.apply(n);
          });
          // the browser's own Print (Ctrl+P, the menu): every sheet, made now (a browser's print cannot wait)
          U.watchPrint(GAME, {
            prepare: function () {
              if (!self.P().ok) return null;
              self.flushTyped();
              T.job++;                      // (a Print button's run under way stops: this one fills the sheets now)
              self.busy = false;
              var list = [];
              for (var i = 0; i < self.s.sheets; i++) list.push(self.sheetAt(i));
              if (!self.fill(list)) return null;
              return { paper: self.s.paper, orient: self.s.orient };
            },
            cleanup: function () { self.cleanup(); },
          });
          // the preview's scale follows its column (the window, the text size), in the next frame
          var later = window.requestAnimationFrame ? function (f) { return window.requestAnimationFrame(f); } : function (f) { return setTimeout(f, 16); };
          var resized = function () {
            if (T.ro) return;
            T.ro = later(function () { T.ro = 0; self.scale(); });
          };
          if (window.ResizeObserver && this.$refs.stage) {
            var ro = new ResizeObserver(resized);
            ro.observe(this.$refs.stage);
            if (this.$refs.preview) ro.observe(this.$refs.preview);
          }
          // (and the window: its height is the sticky column's)
          window.addEventListener("resize", resized);
          // the fonts: the sheet measured again once they are in
          U.onFonts(function () { self.queueDraw(); });
        },

        /* ================= the settings ================= */
        /** One setting changed (normalized: a wrong value never gets in). A typed one (TYPED) is in the settings at
         *  once, its preview, memory and link TYPE_WAIT ms after the last key. */
        set: function (k, v) {
          var self = this;
          var raw = clone(this.s);
          raw[k] = v;
          if (!TYPED[k]) { this.apply(raw); return; }
          this.s = X.normalize(raw, base);
          clearTimeout(T.typed);
          T.typed = setTimeout(function () { T.typed = 0; self.changed(false); }, TYPE_WAIT);
        },
        /** A typed change still waiting: done now (before a print, a link). */
        flushTyped: function () {
          if (!T.typed) return;
          clearTimeout(T.typed);
          T.typed = 0;
          this.changed(false);
        },
        apply: function (raw) {
          this.s = X.normalize(raw, base);
          this.changed(false);
        },
        changed: function (first) {
          var self = this;
          clearTimeout(T.typed);
          T.typed = 0;
          this.rev++;
          this.idx = Math.max(0, Math.min(this.idx, this.s.sheets - 1));
          if (document.activeElement !== document.getElementById("xw-code")) { this.codeDraft = this.s.code; this.codeErr = false; }
          if (!first) {
            clearTimeout(T.save);
            T.save = setTimeout(function () { self.save(); }, SAVE_WAIT);
          }
          // a link in the address follows the settings (no new history entry)
          if (this.linkInAddress()) {
            try { history.replaceState(history.state, "", location.pathname + location.search + X.encode(this.s)); } catch (e) { /* file:// */ }
          }
          this.queueDraw();
        },
        save: function () { U.storage.set(GAME, { v: 1, page: L, s: this.s }); },
        linkInAddress: function () {
          var h = location.hash || "";
          return h.length > 1 && Object.keys(X.decode(h)).length > 0;
        },
        /** A number box done (Enter, leaving it): its value, clamped to the core's limits, or the one before. */
        numDone: function (k, input) {
          var lim = X.LIMITS[k];
          var v = G.int(input.value, lim[0], lim[1], this.s[k]);
          this.set(k, v);
          input.value = this.s[k];
        },
        // the words: the builder's (the page's language) and a sheet's (the sheet's language)
        ui: function (k, vars) { return G.fmt((D && D.ui && D.ui[k]) || "", vars); },
        sw: function (lang) {
          var Lg = lang || this.s.lang || L;
          var cs = (D && D.sheet && D.sheet[Lg]) || {};
          return X.wordsFor(Lg, {
            title: cs.title, intro: cs.intro, intro_bank: cs.intro_bank, across: cs.across, down: cs.down, bank: cs.bank,
            name: U.sheetWord(Lg, "name"), puzzle_of: U.sheetWord(Lg, "puzzle_of"), answers_for: U.sheetWord(Lg, "answers_for"),
            answer_key: U.sheetWord(Lg, "answer_key"), copy: U.copyright(),
          });
        },
        /** The line under the title when nothing is typed: the box's placeholder (with a word bank, the longer one). */
        defaultIntro: function () { return X ? X.introOf({ lang: this.s.lang }, this.sw(), this.rulesNow().bank) : ""; },
        // the line under the Instructions box: what fits on the sheet's two lines (macros/games.njk instructions)
        introNote: function () { return U ? U.introNote(this.intro, this.s.intro) : ""; },
        introCut: function () { return !!(this.intro && this.intro.cut); },

        /* ================= the clues ================= */
        /** The pool of these settings (memo: once a change). */
        P: function () {
          var rev = this.rev;
          if (!X || !D) return { ok: false, words: [], mine: 0, problems: [], need: 0 };
          if (M.rev !== rev || !M.pool) {
            M.rev = rev;
            M.pool = X.pool(D.items, this.s);
            M.counts = X.themeCounts(D.items, this.s);
            M.sheets = {};
            M.squeeze = {};
          }
          return M.pool;
        },
        themeOn: function (t) { return (this.s.off || []).indexOf(t) < 0; },
        toggleTheme: function (t) {
          var off = (this.s.off || []).slice(), at = off.indexOf(t);
          if (at >= 0) off.splice(at, 1); else off.push(t);
          this.set("off", off);
        },
        themeN: function (t) { this.P(); return (M.counts && M.counts[t]) || 0; },
        levelOn: function (n) { return (this.s.levels || []).indexOf(n) >= 0; },
        toggleLevel: function (n) {
          var lv = (this.s.levels || []).slice(), at = lv.indexOf(n);
          if (at >= 0) { if (lv.length > 1) lv.splice(at, 1); } else lv.push(n);
          this.set("levels", lv);
        },
        mineN: function () { return this.P().mine; },
        mineLine: function () { var n = this.mineN(); return this.ui(n === 1 ? "mine_one" : "mine_count", { n: n }); },
        /** What the level means now (GVCrossword.rules): Large print's fewer words, said under the level. */
        rulesNow: function () { return X ? X.rules(this.s) : { count: 0 }; },
        largeLine: function () {
          var R = this.rulesNow();
          return this.s.level === "custom" ? this.ui("large_custom", { n: R.count, asked: this.s.count }) : this.ui("large_level", { n: R.count });
        },
        mineProblems: function () {
          var self = this;
          return this.P().problems.map(function (p) { return self.ui("mine_" + p.why, { n: p.line }); });
        },
        poolLine: function () { var n = this.P().words.length; return this.ui(n === 1 ? "pool_one" : "pool_line", { n: n }); },
        shortText: function () { return this.ui(this.s.only ? "short_only" : "short_text", { need: X ? X.POOL_MIN : 3 }); },

        /* ================= the code ================= */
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
          U.announce(this.s.code);
        },

        /* ================= the sheets ================= */
        /** Sheet i of these settings (memo: once a change; "All the same": puzzle 1 for each) — with less room
         *  (squeeze) once the page measured it sticking out at the smallest sizes (squeezeMore). */
        sheetAt: function (i) {
          this.P();
          var k = this.s.same ? 0 : i;
          if (!Object.prototype.hasOwnProperty.call(M.sheets, k)) M.sheets[k] = X.sheet(D.items, this.s, i, this.sw(), { squeeze: M.squeeze[k] || 0 });
          return M.sheets[k];
        },
        made: function (i) { return Object.prototype.hasOwnProperty.call(M.sheets, this.s.same ? 0 : i); },
        /** Sheet i stuck out of its body at the smallest sizes on this device: made again with less room (fewer words
         *  or smaller sizes — the notes say so). false when it was squeezed SQUEEZE_MAX times already. */
        squeezeMore: function (i) {
          var k = this.s.same ? 0 : i, q = M.squeeze[k] || 0;
          if (q >= SQUEEZE_MAX) return false;
          M.squeeze[k] = q + 1;
          delete M.sheets[k];
          return true;
        },
        /** Sheet i drawn by draw(sh) — the DOM in its place — and measured (settled); made again with less room while
         *  it sticks out (squeezeMore). Returns the sheet's element. */
        fitted: function (i, draw) {
          for (;;) {
            var art = draw(this.sheetAt(i));
            if (settled(art, U) || !this.squeezeMore(i)) return art;
          }
        },
        /** After a change, the other sheets made ahead in small slices while the page is idle (so "Print" and the
         *  browser's own Print — which cannot wait — find them made); a new change starts it over. */
        ahead: function () {
          var self = this, rev = this.rev;
          clearTimeout(T.ahead);
          var step = function () {
            T.ahead = 0;
            if (rev !== self.rev || self.busy || !self.P().ok) return;
            var t0 = Date.now(), n = self.total();
            for (var i = 0; i < n && Date.now() - t0 < SLICE_MS; i++) if (!self.made(i)) self.sheetAt(i);
            for (var j = 0; j < n; j++) if (!self.made(j)) { T.ahead = setTimeout(step, 30); return; }
          };
          T.ahead = setTimeout(step, IDLE_WAIT);
        },
        total: function () { return this.s.same ? 1 : this.s.sheets; },
        /** What the sheet shown could not have as asked, in the page's language — each hint only where it applies
         *  (landscape when it is portrait, Large print off when it is on, Meetings & contact off when the sheet has it
         *  and a visitor may turn it off, Custom's word count). The strip is never left out without a word (note_info: a
         *  sheet that could not fit at all, shown at the smallest sizes without it — never while the owner requires it:
         *  that sheet has it all the same, GVCrossword.fit). */
        notes: function () {
          if (!this.P().ok) return [];
          var sh = this.sheetAt(this.idx);
          if (!sh || sh.error) return [];
          var self = this, out = [], n = sh.puzzle, want = Math.min(sh.want, sh.pool), s = this.s;
          var list = function (ways) {
            return ways.length < 2 ? ways.join("") : ways.slice(0, -1).join(", ") + " " + self.ui("room_or") + " " + ways[ways.length - 1];
          };
          // (fewer clues than words: more topics or levels would help — not with only your own clues, which you typed)
          if (sh.pool < sh.want && !s.only) out.push(this.ui("note_pool", { n: sh.pool, want: sh.want }));
          if (sh.cut) {
            var ways = [this.ui("room_fewer")];
            if (s.orient === "portrait") ways.push(this.ui("room_landscape"));
            if (s.large) ways.push(this.ui("room_large"));
            // (never while the owner requires the strip: no way to turn it off then)
            if (s.info && !s.infoAlways && sh.plan.strip) ways.push(this.ui("room_info"));
            out.push(this.ui("note_cut", { sheet: n, n: sh.placed, want: want, pt: sh.plan.minPt }) + " " + this.ui("room", { ways: list(ways) }));
          } else if (sh.placed < want) out.push(this.ui("note_join", { sheet: n, n: sh.placed, want: want }));
          if (sh.missing.length) out.push(this.ui("note_missing", { sheet: n, words: sh.missing.join(", ") }));
          if (sh.over.length) {
            var more = s.level !== "custom" ? this.ui("over_custom") : s.large ? this.ui("over_large") : s.count < X.LIMITS.count[1] ? this.ui("over_count") : "";
            out.push(this.ui("note_over", { sheet: n, want: sh.want, n: sh.over.length, words: sh.over.join(", ") }) + (more ? " " + more : ""));
          }
          if (s.info && !sh.plan.strip) out.push(this.ui("note_info", { sheet: n }));
          return out;
        },
        keysN: function () { return this.s.key === "none" ? 0 : this.total(); },
        sheetLine: function () {
          var pages = this.s.sheets + this.keysN();
          var paper = U.ui(this.s.paper === "a4" ? "paper_a4" : "paper_letter");
          return U.ui(pages === 1 ? "pages_one" : "pages_many", { n: pages, paper: paper }) + (this.keysN() ? " · " + this.ui("note_keys") : "");
        },
        pagerLine: function () { return U.ui("sheet_n", { n: this.idx + 1, total: this.s.sheets }); },
        previewLabel: function () {
          return this.showKey ? this.ui("preview_key", { n: this.idx + 1 }) : this.ui("preview_sheet", { n: this.idx + 1, total: this.s.sheets });
        },
        go: function (d) {
          var n = Math.max(0, Math.min(this.s.sheets - 1, this.idx + d));
          if (n === this.idx) return;          // (at the first or the last: the button says aria-disabled, and keeps the focus)
          this.idx = n;
          this.queueDraw();
        },
        toggleKey: function () {
          this.showKey = !this.showKey;
          this.queueDraw();
        },
        /** The sheet's DOM, as it prints (o.kind: "puzzle" | "key"). */
        build: function (sh, kind) {
          var W = this.sw(sh.lang);
          return sheetEl(sh, W, {
            kind: kind, name: this.s.name, title: trim(this.s.title), intro: X.introOf(this.s, W, sh.bank.length), total: this.total(),
            logo: logo, gridLabel: this.ui("grid_label", { rows: sh.rows, cols: sh.cols }), labelLang: L,
            // (a key's too while the owner requires it on every printed page)
            strip: (kind === "puzzle" || this.s.infoAlways) && sh.plan.strip ? U.contactStrip(sh.lang, sh.plan.strip.box) : null,
          }, G);
        },

        /* ================= the preview ================= */
        queueDraw: function () {
          var self = this;
          if (T.draw) return;
          var later = window.requestAnimationFrame || function (f) { return setTimeout(f, 16); };
          T.draw = later(function () { T.draw = 0; self.draw(); });
        },
        draw: function () {
          var self = this, stage = this.$refs.stage;
          if (!stage || !this.ready || !this.P().ok) return;
          // (back from too few clues: x-show="P().ok" shows the stage in a frame after this one — queueDraw asked for
          // its frame first. A sheet drawn into the hidden stage measured nothing and was never fitted (settle), nor
          // scaled: it is drawn once the stage is on the screen, in that frame)
          if (!stage.getClientRects().length) {
            U.afterShown(stage, function () { if (!T.draw) self.draw(); });
            return;
          }
          var first = this.sheetAt(this.idx);
          if (!first || first.error) return;
          var show = function (art) {
            while (stage.firstChild) stage.removeChild(stage.firstChild);
            return stage.appendChild(art);
          };
          var puzzle = this.fitted(this.idx, function (sh) { return show(self.build(sh, "puzzle")); });
          this.intro = puzzle._xwTwo || null;
          // (the answers: the key of the puzzle as it ended up, as it prints)
          if (this.showKey) settled(show(this.build(this.sheetAt(this.idx), "key")), U);
          this.scale();
          this.ahead();
        },
        /** The sheet scaled to its stage's width (never above its real size) and centred in it. Where the preview
         *  column sticks beside the settings (main.css sticky-aside: position sticky, a max-height, its bottom
         *  faded) it is also no taller than the column leaves it below what is above it (the heading, the actions,
         *  the notes, the pager) — the sheet's foot stays in view; never under K_LEAST (a short window: the column
         *  scrolls). Not stuck (one column, larger text): the width alone (bingo.js scale, the same rule). */
        scale: function () {
          var stage = this.$refs.stage, art = stage && stage.firstElementChild;
          if (!art) return;
          var w = art.offsetWidth, h = art.offsetHeight, sw = stage.clientWidth;
          if (!w || !h || !sw) return;
          var k = Math.min(1, sw / w);
          try {
            var aside = stage.closest ? stage.closest(".gm-aside") : null;
            var cs = aside ? getComputedStyle(aside) : null;
            var room = cs && cs.position === "sticky" ? parseFloat(cs.maxHeight) : 0;
            if (room > 0) {
              var above = stage.getBoundingClientRect().top - aside.getBoundingClientRect().top + aside.scrollTop;
              // (the column's bottom padding is its faded edge: the sheet ends above it)
              k = Math.min(k, Math.max(K_LEAST, (room - above - (parseFloat(cs.paddingBottom) || 0)) / h));
            }
          } catch (e) { /* no getComputedStyle: the width alone */ }
          k = Math.round(k * 10000) / 10000;
          art.style.transformOrigin = "0 0";
          art.style.transform = "scale(" + k + ")";
          art.style.left = Math.max(0, Math.round((sw - w * k) / 2)) + "px";
          stage.style.height = Math.ceil(h * k) + "px";
        },

        /* ================= printing ================= */
        /** #xw-print filled with these sheets, then their answer keys; each measured (settle) — all at once (the
         *  browser's own Print: beforeprint cannot wait). The Print button's run does the same a slice at a time. */
        fill: function (list) {
          var f = this.fillStart(list);
          if (!f) return false;
          while (!this.fillStep(f, 0)) { /* all of it now */ }
          return true;
        },
        /** The fill's state ({ box, list, arts, final, keys, i, phase }), the box emptied — or null (no sheets). */
        fillStart: function (list) {
          var box = document.getElementById("xw-print");
          if (!box || !list.length || list[0].error) return null;
          while (box.firstChild) box.removeChild(box.firstChild);
          box.classList.add("is-measuring");
          return { box: box, list: list, arts: [], final: [], keys: [], i: 0, phase: "add" };
        },
        /** One slice of the fill (at least one sheet; ms = 0: to the end) → true when every sheet is in and measured.
         *  The puzzles all in first (one layout for them all, not one a sheet), then each measured — made again with
         *  less room should it stick out (squeezeMore) —, then the keys of the puzzles as they ended up, likewise. */
        fillStep: function (f, ms) {
          var self = this, t0 = Date.now(), box = f.box, list = f.list, first = true;
          var more = function () { if (first) { first = false; return true; } return !ms || Date.now() - t0 < ms; };
          while (f.phase !== "done" && more()) {
            if (f.phase === "add") {
              f.arts.push(box.appendChild(self.build(list[f.i], "puzzle")));
              if (++f.i >= list.length) { f.phase = "fit"; f.i = 0; }
            } else if (f.phase === "fit") {
              var sh = list[f.i], art = f.arts[f.i], now = self.sheetAt(sh.index);
              // (an earlier puzzle of "All the same" made again with less room: this one is that puzzle too)
              if (now !== sh) {
                var fresh = self.build(now, "puzzle");
                box.replaceChild(fresh, art);
                art = fresh;
              }
              while (!settled(art, U) && self.squeezeMore(sh.index)) {
                var again = self.build(self.sheetAt(sh.index), "puzzle");
                box.replaceChild(again, art);
                art = again;
              }
              f.final.push(self.sheetAt(sh.index));
              if (++f.i >= list.length) {
                f.i = 0;
                f.phase = this.s.key !== "none" ? "keys" : "done";
                if (f.phase === "keys") f.list = list = this.s.same ? f.final.slice(0, 1) : f.final;
              }
            } else if (f.phase === "keys") {
              f.keys.push(box.appendChild(self.build(list[f.i], "key")));
              if (++f.i >= list.length) { f.phase = "keyfit"; f.i = 0; }
            } else {
              settled(f.keys[f.i], U);
              if (++f.i >= f.keys.length) f.phase = "done";
            }
          }
          if (f.phase !== "done") return false;
          box.classList.remove("is-measuring");
          return true;
        },
        cleanup: function () {
          var box = document.getElementById("xw-print");
          if (!box) return;
          while (box.firstChild) box.removeChild(box.firstChild);
          box.classList.remove("is-measuring");
        },
        busyText: function () { return U ? U.ui("busy") : ""; },
        /** "Print or save as PDF": the sheets made, then laid out and measured into #xw-print, a slice (SLICE_MS) at a
         *  time — the page answers in between, even for 100 sheets on a slow phone (review of round 40: one task of
         *  8–16 s at 4× CPU before) —, then GVGamesUI.print. A change of the settings meanwhile stops it; the
         *  browser's own Print (watchPrint) takes over a run under way. */
        printNow: function () {
          var self = this;
          if (!this.P().ok || this.busy) return;
          this.flushTyped();
          this.busy = true;
          this.done = 0;
          var n = this.s.sheets, list = [], i = 0, rev = this.rev, job = ++T.job, f = null;
          var stop = function (e) {
            if (e && window.console) console.error("[crossword]", e);
            if (T.job === job) self.cleanup();
            self.busy = false;
          };
          var step = function () {
            if (T.job !== job) return;                                  // (the browser's own Print took over)
            if (rev !== self.rev) { stop(); return; }                   // (the settings changed meanwhile: not these)
            try {
              var t0 = Date.now();
              if (i < n) {
                while (i < n && Date.now() - t0 < SLICE_MS) { list.push(self.sheetAt(i)); i++; }
                self.done = i;
                setTimeout(step, 0);
                return;
              }
              if (!f) {
                f = self.fillStart(list);
                if (!f) { stop(); return; }
              }
              if (!self.fillStep(f, SLICE_MS)) { setTimeout(step, 0); return; }
            } catch (e) { stop(e); return; }
            U.print(GAME, {
              paper: self.s.paper, orient: self.s.orient, root: f.box,
              cleanup: function () { self.cleanup(); },
            }).then(function () { self.busy = false; }, function () { self.busy = false; });
          };
          setTimeout(step, 0);
        },

        /* ================= the link, starting over ================= */
        copyLink: function (btn) {
          this.flushTyped();
          U.copyLink(X.encode(this.s), { btn: btn, field: this.$refs.linkField });
        },
        /** Nothing to clear: the settings are a fresh page's (its game code aside) — Start over then asks nothing, as
         *  every game's does. */
        isFresh: function () { return X.encode(this.s) === X.encode(X.normalize({ code: this.s.code }, base)); },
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
          this.asking = false;
          U.storage.remove(GAME);
          U.clearHash();
          var s = X.normalize({}, base);
          s.code = G.newCode();
          this.idx = 0;
          this.showKey = false;
          this.apply(s);
          this.save();
          var self = this;
          this.$nextTick(function () { if (self.$refs.overBtn) self.$refs.overBtn.focus(); });
        },
      };
    });
  });
  window.GVCrosswordBuilder = true;
})();
