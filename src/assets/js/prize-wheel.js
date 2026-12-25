/* The Prize Wheel on /games/prize-wheel/ (src/pages/games-prize-wheel.njk): the page's Alpine component, "prizeWheel".
   The wheel's logic — the settings, the link, the colours, the labels' fitting, the drawing, the fair spin, the pages
   to print — is prize-wheel-core.js (window.GVWheel, loaded just before this file; tests/test_r40_prize_wheel.py);
   the games' shared pieces are games-core.js (window.GVGames) and games-ui.js (window.GVGamesUI: storage, the link,
   printing, reduced motion, the wake lock, full screen, the fair random source). This file is the screen:
     · THE WHEEL — a large SVG (GVWheel.svg's nodes, built with createElementNS: never innerHTML), the pointer fixed at
       its top. The wheel is a button: a tap, Space or Enter spins it (and the Spin button, and Space / Enter anywhere
       in presentation mode). While it turns, both say aria-disabled (never disabled: a button that is disabled
       loses the keyboard's focus, which would drop to the page). The labels are fitted by the core (never under
       9 px: GVWheel.MIN_PX, worked out from the wheel's size on the screen — again when it changes) and then
       MEASURED (getBBox): a label that still sticks out of its room is made smaller, never under the floor — the
       printed pages and the preview too (fitSheet: never under 9 pt), for words the core's estimate did not see
       coming (another alphabet). One still too wide at the floor gets the red line on the screen; on paper it is cut
       short with "…" (cutLabel: nothing printed runs into the hub).
     · THE SPIN — the result first: GVWheel.spin(n, rotation, crypto) chooses the segment with GVGames.unbiasedIndex
       (every segment equally likely), then a point inside it away from its borders, the turns and the time (4–6 s);
       the wheel turns there with an ease-out (requestAnimationFrame and the clock: a hidden tab, whose frames stop,
       still gets its result from a timer at the end). With reduced motion (the device's, or the site's "Aa"
       panel's: GVGamesUI.reducedMotion) the wheel does not turn: it is at its place at once and the result fades
       in. The result line is a polite live region ("Candy!" — "¡Dulces!"), the segment under the pointer, read from
       the wheel's rotation (GVWheel.indexAt) — the very segment the spin chose. "Spin again" comes with it.
     · THE SOUND — a tick each time a peg passes the pointer (GVWheel.pegsPassed), made with WebAudio (no sound
       files), only when "Tick sound" is on (off by default); started by the visitor's own tap (a browser's rule).
     · THE HISTORY — every spin on this device since the count last started over: how many in all, each prize's
       count, and the last 20 (GVWheel.history / record / counts), kept in this browser (localStorage
       "gv-games:prize-wheel:spins"); "Start the count over" asks first (in the page), then clears it and puts the
       focus on the card's heading.
     · PRESENTATION MODE — the wheel, its result and its buttons alone and big: full screen (GVGamesUI.fullscreen), or,
       where the browser has none for an element (an iPhone), the page's own full view (.whl-play.is-own); the screen
       stays on (GVGamesUI.wakeLock) while it lasts; Esc (or "Leave presentation mode") leaves. Its layout
       (areas/prize-wheel.css): the wheel takes the room the title, the result and the buttons leave (one column), or
       the left of a short landscape screen (a phone on its side) with the rest beside it. At its foot, small and in
       a place of its own, "© 2026 grapevine.neta65.org" (the year worked out each time the mode opens).
     · THE SETTINGS — GVWheel.normalize on every change (a wrong value never gets in): the prizes (2, 4 or 8; each a
       ready-made prize or the visitor's own words, 28 characters at most; "Fill from presets", "Shuffle order" — a
       fair shuffle), the title, the wheel's language, the colours or the ink saver, what to print, "Meetings & contact"
       (info), the paper and its orientation. Kept in this browser (localStorage "gv-games:prize-wheel": { v, page, s }; the wheel's
       language comes back only on the page language it was chosen on) and, once "Copy a link" is used, in the
       address's #hash (GVWheel.encode: a page opened with one draws that very wheel; while the address holds a link
       it follows every change). "Start over" asks first, in the page.
     · PRINTING — "Print or save as PDF" (and the browser's own Print, on beforeprint: GVGamesUI.watchPrint) fills
       #whl-print with the pages of the chosen format (GVWheel.plan: the wheel; the wheel and the pointer with its
       stand; the prize sign), in inches and points, on the chosen paper (GVGamesUI.print: html[data-print=
       "prize-wheel"], one @page rule, the fonts in first). Every page has the Meetings & contact strip where its plan
       says (GVGamesUI.contactStrip, fitInfo: across the page, or — landscape — in a column beside the wheel or the
       list; none with info off) and, in its small print, which page it is and "© 2026 grapevine.neta65.org" (the year
       when it is drawn). The preview beside the settings is the page that prints, scaled to its column
       (GVGamesUI.fitPaper) — beside the settings, no taller than the sticky column leaves it.
   window.GVWheelReady = true says this file ran: the page's notice outside the component shows when it did not. The
   component's element comes with x-ignore (Alpine leaves it alone); this file takes it away on alpine:init — so a
   page whose script never arrived (offline, a first visit cut short) shows that notice, not a burst of errors.
   The ready-made prizes (#wheel-data: prizeWheel.items, checked at build by eleventy/filters/prize-wheel.js), the
   script's words (wheel.ui.*, the page's language) and the wheel's own (wheel.sheet.* and the game's name, BOTH
   languages: the wheel's language is chosen apart from the page's) come from the page; the strip's facts and QR codes
   too (#gm-info, #gm-qr-en / -es: base.njk); the grapes from <template id="whl-icons"> (copied).
   Every word the CSV or the visitor wrote goes in with textContent / x-text. */
(function () {
  "use strict";

  var SVGNS = "http://www.w3.org/2000/svg";
  var GAME = "prize-wheel";
  var SPINS = "spins";
  var FADE_MS = 280;
  var LATE_MS = 400;          // the timer that ends a spin whose frames stopped (a hidden tab), after its time
  var TICK_GAP_MS = 28;       // ticks closer than this are one (a fast wheel)
  var PREVIEW_LEAST = 260;    // the preview's sheet beside the settings never shorter than this (px)
  var TITLE_MIN = 14;         // a page's title (24 pt) that takes more than two lines: smaller, never under this (pt)

  window.GVWheelReady = true;
  // (before Alpine walks the page: the component's x-ignore off — the page's own, src/pages/games-prize-wheel.njk)
  document.addEventListener("alpine:init", function () {
    var app = document.querySelector(".whl-app[x-ignore]");
    if (app) app.removeAttribute("x-ignore");
  });

  /* ---------------- small helpers ---------------- */
  function clone(v) { return JSON.parse(JSON.stringify(v)); }
  function fill(tpl, vars) {
    return String(tpl == null ? "" : tpl).replace(/\{(\w+)\}/g, function (m, k) {
      return vars && Object.prototype.hasOwnProperty.call(vars, k) && vars[k] != null ? String(vars[k]) : m;
    });
  }
  function now() { return window.performance && performance.now ? performance.now() : Date.now(); }
  function later(f) { return window.requestAnimationFrame ? window.requestAnimationFrame(f) : setTimeout(function () { f(now()); }, 16); }
  /** The core's drawing nodes as SVG elements (attributes and words set one by one: never markup). */
  function build(nd) {
    var el = document.createElementNS(SVGNS, nd.tag);
    var a = nd.a || {};
    Object.keys(a).forEach(function (k) { el.setAttribute(k, String(a[k])); });
    if (nd.text !== undefined) el.textContent = String(nd.text);
    (nd.kids || []).forEach(function (k) { el.appendChild(build(k)); });
    return el;
  }
  function svgEl(tag, attrs, text) {
    var el = document.createElementNS(SVGNS, tag);
    Object.keys(attrs || {}).forEach(function (k) { el.setAttribute(k, String(attrs[k])); });
    if (text !== undefined) el.textContent = text;
    return el;
  }
  function htmlEl(tag, cls, text) {
    var el = document.createElement(tag);
    if (cls) el.className = cls;
    if (text !== undefined) el.textContent = text;
    return el;
  }
  /** A fresh copy of one of the page's icons (<template id="whl-icons">). */
  function icon(name) {
    var t = document.getElementById("whl-icons");
    var src = t && t.content ? t.content.querySelector('[data-i="' + name + '"] svg') : null;
    return src ? src.cloneNode(true) : null;
  }

  /** A wheel's words (its text.whl-label elements, in segment order) measured against their rooms (lay: GVWheel.layout's):
   *  one wider than its room is made smaller, never under floor (UNITS). Returns the segments still too wide at the
   *  floor. (getBBox: the words' own size, before any transform — the preview's scale or the wheel's turn.) */
  function shrinkLabels(texts, lay, floor) {
    var still = [];
    texts.forEach(function (t, i) {
      var lb = lay && lay.segments[i] && lay.segments[i].label;
      if (!lb) return;
      var w = 0;
      try { w = t.getBBox().width; } catch (e) { w = 0; }
      var roomW = lb.room;
      if (!(w > 0) || !(roomW > 0) || w <= roomW) return;
      var f = Math.max(floor, lb.font * roomW / w);
      t.setAttribute("font-size", String(Math.ceil(f * 100) / 100));     // (up: never a hair under the floor)
      if (w * f / lb.font > roomW + 0.5) still.push(i);
    });
    return still;
  }

  /** On paper, a label still too wide at the floor (words the core's estimate did not see coming: 28 × "Ⅷ" or "Ǆ") is
   *  cut short with "…" line by line until it fits its room (lb: its segment's label, GVWheel.layout's) — never into
   *  the hub or the segment across it, where the fastener goes — and set back where the core places a label: nearer
   *  the rim than its room's middle. (A character is a code point: a pair of surrogates stays whole.) */
  var CODE_POINT = /[\uD800-\uDBFF][\uDC00-\uDFFF]|[\s\S]/g;
  function cutLabel(t, lb) {
    var room = lb && lb.room;
    if (!t || !(room > 0)) return;
    var spans = Array.prototype.slice.call(t.querySelectorAll("tspan"));
    try {
      spans.forEach(function (sp) {
        var chars = sp.textContent.match(CODE_POINT) || [];
        while (chars.length > 1 && sp.getComputedTextLength() > room) {
          chars.pop();
          sp.textContent = chars.join("").replace(/\s+$/, "") + "…";
        }
      });
      var w = t.getBBox().width;
      if (!(w > 0)) return;
      // (the room's outer end, as the core worked it out: its label's middle, the spare room's 0.4 and half its width)
      var to = Math.abs(lb.x) + Math.max(0, room - lb.w) * 0.4 + lb.w / 2;
      var mid = to - Math.max(0, room - w) * 0.4 - w / 2;
      var x = String(Math.round((lb.x < 0 ? -mid : mid) * 100) / 100);
      spans.forEach(function (sp) { sp.setAttribute("x", x); });
    } catch (e) { /* not laid out (no size to measure): the label stays as it was */ }
  }

  /** Presentation mode is a view of its own (full screen, or the page's own over everything): the rest of the page
   *  is inert meanwhile — no Tab to a button behind it, nothing read out from behind it — and given back after. */
  var madeInert = [];
  function inertAround(el, on) {
    if (!on) {
      madeInert.forEach(function (n) { n.inert = false; n.removeAttribute("inert"); });
      madeInert = [];
      return;
    }
    for (var n = el; n && n.parentElement && n !== document.body; n = n.parentElement) {
      Array.prototype.forEach.call(n.parentElement.children, function (sib) {
        if (sib === n || sib.inert || sib.hasAttribute("inert") || /^(SCRIPT|STYLE|TEMPLATE)$/.test(sib.tagName)) return;
        sib.inert = true;
        sib.setAttribute("inert", "");
        madeInert.push(sib);
      });
    }
  }

  /* ---------------- the tick sound ---------------- */
  var audio = null, lastTick = 0;
  function audioCtx() {
    if (audio) return audio;
    try {
      var A = window.AudioContext || window.webkitAudioContext;
      audio = A ? new A() : null;
    } catch (e) { audio = null; }
    return audio;
  }
  function tick() {
    var t0 = now();
    if (t0 - lastTick < TICK_GAP_MS) return;
    lastTick = t0;
    var ac = audio;
    if (!ac) return;
    try {
      var o = ac.createOscillator(), g = ac.createGain(), t = ac.currentTime;
      o.type = "square";
      o.frequency.setValueAtTime(1500, t);
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(0.08, t + 0.004);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 0.03);
      o.connect(g);
      g.connect(ac.destination);
      o.start(t);
      o.stop(t + 0.035);
    } catch (e) { /* no sound this time */ }
  }

  /* ---------------- the component ---------------- */
  document.addEventListener("alpine:init", function () {
    var Alpine = window.Alpine;

    Alpine.data("prizeWheel", function (pageLang) {
      // outside Alpine's reactivity: the core, the page's data, the drawing's elements, the spin under way, timers
      var W = null, G = null, U = null, D = null, opts = null;
      var L = pageLang === "es" ? "es" : "en";
      var R = { rotor: null, labels: [], lay: null, minFont: 0 };
      var T = { save: 0, ro: 0, run: null, late: 0, followLink: false };
      var source = function () { return U.randomUint32(); };

      return {
        broken: false,
        s: {},
        rot: 0,            // the wheel's rotation now (degrees, clockwise)
        spinning: false,
        result: null,      // the segment of the last spin (null: none yet)
        resultLabel: "",
        hist: { last: [], total: 0, by: [] },   // the spins so far (GVWheel.history)
        clearing: false,   // "Start the count over" is asking
        presenting: false,
        ownView: false,
        asking: false,
        busy: false,
        pg: 0,             // the page shown in the preview
        unfit: [],         // the prizes whose words do not fit their segment at 9 px on this screen (GVWheel.fitLabel)

        /* ================= start-up ================= */
        init: function () {
          var self = this;
          W = window.GVWheel; G = window.GVGames; U = window.GVGamesUI;
          D = U ? U.readJson("wheel-data") : null;
          if (!W || !G || !U || !D || !Array.isArray(D.presets) || U.randomUint32() === null) { this.broken = true; return; }
          // (infoAlways: the owner's rule — the strip on every printed page, whatever a link or this browser kept)
          opts = { presets: D.presets, lang: L, infoAlways: U.infoAlways() };
          var s = U.hashSettings(function (h) { return W.decode(h, opts); });
          T.followLink = !!s;
          if (!s) {
            var saved = U.storage.get(GAME);
            if (saved && saved.s && typeof saved.s === "object") {
              var raw = clone(saved.s);
              if (saved.page !== L) raw.lang = L;
              s = W.normalize(raw, opts);
            } else {
              s = W.normalize({}, opts);
            }
          }
          this.s = s;
          this.hist = W.history(U.storage.get(GAME, SPINS));
          this.draw();
          this.preview();
          // a link pasted into this tab's address (a #hash only: no reload)
          window.addEventListener("hashchange", function () {
            var n = U.hashSettings(function (h) { return W.decode(h, opts); });
            if (!n) return;
            T.followLink = true;
            self.apply(n);
          });
          // the browser's own Print (Ctrl+P, the menu): the pages of the chosen format, made at once
          U.watchPrint(GAME, {
            prepare: function () { self.fillPrint(); return { paper: self.s.paper, orient: self.s.orient }; },
            cleanup: function () { self.clearPrint(); },
          });
          // the wheel's labels follow its size on the screen (9 px at least); the preview its column
          var resized = function () {
            if (T.ro) return;
            T.ro = later(function () { T.ro = 0; self.redrawIfSmaller(); self.scalePreview(); });
          };
          if (window.ResizeObserver) {
            var ro = new ResizeObserver(resized);
            if (this.$refs.svg) ro.observe(this.$refs.svg);
            if (this.$refs.stage) ro.observe(this.$refs.stage);
            // (and the preview's card: what is above the sheet in it — the pager, the Start over question — changes
            // the room the sheet has in the sticky column)
            if (this.$refs.preview) ro.observe(this.$refs.preview);
          } else {
            window.addEventListener("resize", resized);
          }
          // (fonts that arrive change every width: measured again — in the middle of a spin too, whose next frame turns the
          // wheel on from where it was)
          U.onFonts(function () { self.draw(); self.preview(); });
          // presentation mode: Esc leaves full screen (the browser's own), and the page's own view; Space / Enter spin
          U.onFullscreenChange(function (on) { if (!on && self.presenting && !self.ownView) self.present(false); });
          window.addEventListener("keydown", function (e) { self.key(e); });
          // (the screen wake lock is asked for again when the page comes back into view: games-ui.js wakeLock)
        },

        /* ================= words ================= */
        ui: function (k, vars) { return fill(D && D.ui ? D.ui[k] : "", vars); },
        sheetWord: function (k, vars, lang) {
          var all = (D && D.sheet) || {};
          var w = all[lang || this.s.lang] || all.en || {};
          return fill(w[k], vars);
        },
        words: function (lang) { return { prize: this.sheetWord("prize", null, lang), title: this.sheetWord("title", null, lang) }; },
        labelsNow: function () { return W ? W.labels(this.s, D.presets, this.words()) : []; },
        titleNow: function () { return W && this.s.slots ? W.titleText(this.s, this.words()) : ""; },
        prizesLine: function () {
          if (!W || !this.s.slots) return "";
          return this.ui("prizes_sr", { n: this.s.n, list: this.labelsNow().join(", ") });
        },
        presentWord: function () { return U ? U.ui("present") : ""; },
        /** The small line under the wheel (worked out again when presentation mode opens or closes: the year of then). */
        copyright: function () { return this.presenting !== undefined && U ? U.copyright() : ""; },
        bannerText: function () {
          if (this.spinning) return this.ui("spinning");
          if (this.result === null) return this.ui("ready");
          return W.resultText(this.resultLabel, this.s.lang);
        },
        spinsLine: function () {
          var n = this.hist.total;
          return n === 1 ? this.ui("spins_one") : this.ui("spins_many", { n: n });
        },
        countsNow: function () { return W ? W.counts(this.hist) : []; },
        countWord: function (n) { return this.ui("count", { n: n }); },
        slotWord: function (i) { return fill(this.ui("slot"), { n: i }); },
        ownWord: function (i) { return fill(this.ui("own"), { n: i }); },
        preset: function (id) {
          for (var i = 0; i < D.presets.length; i++) if (D.presets[i].id === id) return D.presets[i];
          return null;
        },
        offered: function (id) { var p = this.preset(id); return !!(p && p[this.s.lang]); },
        presetText: function (id) {
          var p = this.preset(id);
          if (!p) return "";
          return p[this.s.lang] || p[this.s.lang === "es" ? "en" : "es"] || "";
        },
        swatch: function (i) {
          if (!W) return "";
          var c = W.colors(this.s.n, this.s.ink)[i];
          return c ? "background:" + c.fill : "";
        },

        /* ================= the settings ================= */
        set: function (k, v) {
          var raw = clone(this.s);
          raw[k] = v;
          this.apply(raw);
        },
        setPreset: function (i, id) {
          var raw = clone(this.s);
          raw.slots[i] = { p: id || "", t: id ? "" : raw.slots[i].t };
          this.apply(raw);
        },
        setText: function (i, text) {
          var raw = clone(this.s);
          raw.slots[i] = { p: "", t: text };
          this.apply(raw);
        },
        fill: function () { this.apply(W.fillFromPresets(this.s, D.presets)); },
        shuffle: function () { this.apply(W.shuffleSlots(this.s, source)); },
        apply: function (raw) {
          var n = W.normalize(raw, opts);
          var wasN = this.s.n;
          // (a spin under way is for the wheel as it was: it stops where it is, without a result)
          if (this.spinning) {
            if (T.run) T.run.done = true;
            T.run = null;
            clearTimeout(T.late);
            this.spinning = false;
            this.result = null;
          }
          this.s = n;
          if (n.n !== wasN) { this.result = null; this.rot = 0; }
          this.changed();
        },
        changed: function () {
          var self = this;
          this.draw();
          this.preview();
          clearTimeout(T.save);
          T.save = setTimeout(function () { self.save(); }, 150);
        },
        save: function () {
          U.storage.set(GAME, { v: 1, page: L, s: this.s });
          // a page opened with a link follows every change in its address (no new history entry)
          if (T.followLink) {
            try { history.replaceState(history.state, "", location.pathname + location.search + W.encode(this.s)); } catch (e) { /* the address stays */ }
          }
        },
        copyLink: function (btn) {
          T.followLink = true;
          U.copyLink(W.encode(this.s), { btn: btn, field: this.$refs.linkField });
        },
        /** Nothing to clear: a fresh page's settings — Start over then asks nothing, as every game's does (the spins'
         *  count has its own "Start the count over"). */
        isFresh: function () { return W.encode(this.s) === W.encode(W.normalize({}, opts)); },
        askStartOver: function () {
          var self = this;
          if (this.isFresh()) { this.startOver(); return; }
          this.asking = true;
          U.focusShown(function () { return self.asking ? self.$refs.overNo : null; });   // (x-show shows it in the next frame)
        },
        keepSettings: function () {
          this.asking = false;
          if (this.$refs.overBtn) this.$refs.overBtn.focus();
        },
        startOver: function () {
          this.asking = false;
          T.followLink = false;
          U.clearHash();
          U.storage.remove(GAME);
          this.result = null;
          this.rot = 0;
          this.pg = 0;
          this.s = W.normalize({}, opts);
          this.draw();
          this.preview();
          if (this.$refs.overBtn) this.$refs.overBtn.focus();
        },

        /* ================= the wheel on the screen ================= */
        /** The labels' floor in the drawing's units: 9 px at the size the wheel is shown now. */
        floorUnits: function () {
          var svg = this.$refs.svg;
          var w = svg ? svg.getBoundingClientRect().width : 0;
          // (the viewBox is 1000 wide; hidden: as on a 280 px phone)
          return W.MIN_PX * W.UNITS / (w > 40 ? w : 280);
        },
        redrawIfSmaller: function () {
          if (!W || this.spinning) return;
          if (Math.abs(this.floorUnits() - R.minFont) > 0.5) this.draw();
        },
        draw: function () {
          var svg = this.$refs.svg;
          if (!svg || !W) return;
          R.minFont = this.floorUnits();
          var lay = W.layout(this.s, this.labelsNow(), { minFont: R.minFont });
          var spec = W.svg(lay, { pointer: true, hub: "hub" });
          R.lay = lay;
          this.unfit = lay.segments.map(function (sg) { return !sg.label.fits; });
          while (svg.firstChild) svg.removeChild(svg.firstChild);
          svg.setAttribute("viewBox", spec.viewBox);
          spec.nodes.forEach(function (nd) { svg.appendChild(build(nd)); });
          R.rotor = svg.querySelector(".whl-rotor");
          R.labels = Array.prototype.slice.call(svg.querySelectorAll("text.whl-label"));
          this.measureLabels();
          this.turn(this.rot);
        },
        /** The real words measured: a label wider than its room is made smaller (never under the floor); one that is
         *  still wider at the floor (words the core's estimate did not see coming) gets the red line too. */
        measureLabels: function () {
          var unfit = this.unfit.slice(), more = false;
          shrinkLabels(R.labels, R.lay, R.minFont).forEach(function (i) { if (!unfit[i]) { unfit[i] = true; more = true; } });
          if (more) this.unfit = unfit;
        },
        /** A printed page's words measured the same way (the preview's sheet, or the pages being printed: laid out,
         *  even out of sight): its title (two lines at most), its Meetings & contact strip, the wheel's labels — never
         *  under the paper's floor (9 pt: its plan's minFont); one still too wide there cut short with "…" (cutLabel) —,
         *  the sign's lines (each prize on one line), never under GVWheel.MIN_PT. */
        fitSheet: function (art) {
          var job = art && art._whl;
          if (!job) return;
          U.twoLines(art.querySelector(".whl-sheet-title"), job.title, { minPt: TITLE_MIN });
          U.fitInfo(art);
          if (job.lay) {
            var texts = Array.prototype.slice.call(art.querySelectorAll(".whl-sheet-svg text.whl-label"));
            // (words still too wide at 9 pt: cut short with "…" — on paper nothing runs into the hub)
            shrinkLabels(texts, job.lay, job.minFont).forEach(function (i) { cutLabel(texts[i], job.lay.segments[i].label); });
            return;
          }
          var ol = job.pt ? art.querySelector(".whl-sign-list") : null;
          if (!ol) return;
          var k = 1;
          Array.prototype.forEach.call(ol.children, function (li) {
            var t = li.querySelector(".whl-sign-t"), sw = li.querySelector(".whl-sign-sw");
            var room = li.clientWidth - (sw ? sw.offsetWidth : 0) - (parseFloat(getComputedStyle(li).columnGap) || 0);
            if (t && t.scrollWidth > room && room > 0) k = Math.min(k, room / t.scrollWidth);
          });
          if (k < 1) ol.style.setProperty("--pt", Math.max(W.MIN_PT, Math.floor(job.pt * k * 2) / 2) + "pt");
        },
        turn: function (deg) {
          if (R.rotor) R.rotor.setAttribute("transform", "rotate(" + (Math.round(deg * 1000) / 1000) + " 500 500)");
        },

        /* ================= the spin ================= */
        spin: function () {
          var self = this;
          if (this.spinning || this.broken || !W) return;
          var from = this.rot;
          var plan = W.spin(this.s.n, from, source);
          this.spinning = true;
          this.result = null;
          if (this.s.sound) { var ac = audioCtx(); if (ac && ac.state === "suspended" && ac.resume) { try { ac.resume(); } catch (e) { /* silent */ } } }
          if (U.reducedMotion()) {
            // no turning: the wheel at its place at once, the result fades in
            this.turn(plan.to);
            this.finish(plan, from, true);
            return;
          }
          // ("Spin again" hides while the wheel turns — with reduced motion it never goes —, and the focus on it fell
          // to the page: a second Enter then did nothing. The focus goes on to Spin, which stays, aria-disabled while
          // the wheel turns)
          var on = document.activeElement, spinBtn = this.$refs.spinBtn;
          if (spinBtn && on && on.classList && on.classList.contains("whl-again")) {
            try { spinBtn.focus({ preventScroll: true }); } catch (e) { spinBtn.focus(); }
          }
          var t0 = now(), last = from;
          var run = { plan: plan, from: from, done: false };
          T.run = run;
          var frame = function () {
            if (run.done) return;
            var el = now() - t0;
            var r = W.rotationAt(plan, from, el);
            if (self.s.sound && W.pegsPassed(last, r, self.s.n) > 0) tick();
            last = r;
            self.turn(r);
            if (el >= plan.ms) self.finish(plan, from, false);
            else later(frame);
          };
          later(frame);
          clearTimeout(T.late);
          T.late = setTimeout(function () { if (!run.done) self.finish(plan, from, false); }, plan.ms + LATE_MS);
        },
        finish: function (plan, from, fade) {
          if (T.run) T.run.done = true;
          T.run = null;
          clearTimeout(T.late);
          var rot = ((plan.to % 360) + 360) % 360;
          this.rot = rot;
          this.turn(rot);
          // the segment under the pointer (it is the one the spin chose: GVWheel.spin lands inside it)
          var i = W.indexAt(rot, this.s.n);
          var label = this.labelsNow()[i] || "";
          this.result = i;
          this.resultLabel = label;
          this.spinning = false;
          this.hist = W.record(this.hist, { label: label, i: i });
          U.storage.set(GAME, this.hist, SPINS);
          var el = this.$refs.result;
          if (fade && el && el.animate) {
            try { el.animate([{ opacity: 0 }, { opacity: 1 }], { duration: FADE_MS, easing: "ease-out" }); } catch (e) { /* shown all the same */ }
          }
        },
        /** "Start the count over": asked first (a day's count is gone after it), in the page — Yes clears it and puts
         *  the focus on the card's heading (the button is gone with the count); No (or Esc) gives it back. */
        askClear: function () {
          var self = this;
          this.clearing = true;
          U.focusShown(function () { return self.clearing ? self.$refs.clearNo : null; });   // (x-show shows it in the next frame)
        },
        keepCount: function () {
          var self = this;
          this.clearing = false;
          // (once the button is shown again: x-show="!clearing", in the next frame — often after Alpine's next tick)
          U.focusShown(function () { return self.clearing ? null : self.$refs.clearBtn; });
        },
        clearSpins: function () {
          var self = this;
          this.clearing = false;
          this.hist = { last: [], total: 0, by: [] };
          U.storage.remove(GAME, SPINS);
          U.announce(this.ui("cleared"));
          this.$nextTick(function () { if (self.$refs.histH) self.$refs.histH.focus(); });
        },

        /* ================= presentation mode ================= */
        present: function (on) {
          var self = this;
          var el = this.$refs.play;
          if (on) {
            if (this.presenting) return;
            this.presenting = true;
            inertAround(el, true);
            U.wakeLock(true);
            U.fullscreen(el, true).then(function (ok) {
              if (!ok && self.presenting) {
                self.ownView = true;
                document.documentElement.classList.add("whl-own-view");
              }
              self.$nextTick(function () { self.draw(); if (self.$refs.wheelBtn) self.$refs.wheelBtn.focus(); });
            });
            return;
          }
          if (!this.presenting) return;
          this.presenting = false;
          this.ownView = false;
          inertAround(el, false);
          document.documentElement.classList.remove("whl-own-view");
          U.wakeLock(false);
          if (U.isFullscreen()) U.fullscreen(el, false);
          this.$nextTick(function () { self.draw(); if (self.$refs.presentBtn) self.$refs.presentBtn.focus(); });
        },
        /** Keys: Esc leaves the page's own presentation view; Space / Enter spin while presenting (a button or a
         *  box that has the focus keeps its own keys). */
        key: function (e) {
          if (!this.presenting) return;
          if (e.key === "Escape" && this.ownView) { e.preventDefault(); this.present(false); return; }
          if (e.key !== " " && e.key !== "Enter" && e.key !== "Spacebar") return;
          var t = e.target;
          if (t && t.closest && t.closest("button, a, input, select, textarea, summary")) return;
          e.preventDefault();
          this.spin();
        },

        /* ================= the pages ================= */
        planNow: function () { return W.plan(this.s, this.labelsNow()); },
        pageCount: function () { return W && this.s.slots ? this.planNow().pages.length : 1; },
        pagesLine: function () {
          if (!W || !this.s.slots) return "";
          var n = this.pageCount();
          var paper = U.ui("paper_" + this.s.paper) || this.s.paper;
          return n === 1 ? U.ui("pages_one", { paper: paper }) : U.ui("pages_many", { n: n, paper: paper });
        },
        pageLine: function () { return this.ui("page_n", { n: this.pg + 1, total: this.pageCount() }); },
        previewLabel: function () { return this.ui("preview_label", { n: this.pg + 1, total: this.pageCount() }); },
        go: function (d) {
          var n = Math.max(0, Math.min(this.pageCount() - 1, this.pg + d));
          if (n === this.pg) return;          // (at the first or the last: the button says aria-disabled, and keeps the focus)
          this.pg = n;
          this.preview();
        },
        preview: function () {
          var stage = this.$refs.stage;
          if (!stage || !W) return;
          var plan = this.planNow();
          if (this.pg > plan.pages.length - 1) this.pg = plan.pages.length - 1;
          while (stage.firstChild) stage.removeChild(stage.firstChild);
          var sheet = this.sheet(plan, plan.pages[this.pg], this.pg, plan.pages.length);
          stage.appendChild(sheet);
          this.fitSheet(sheet);
          this.scalePreview();
          // (again once x-show has shown or hidden what is above it — the pager comes with a 2-page format. x-show does
          // that in the next animation frame, which it asks for while Alpine takes up this change, in a microtask; a
          // frame asked for after that, in this same task, is that very frame: the sheet measured again before it is
          // painted. At Alpine's next tick — a timer, often before the frame — the pager was not there yet: the sheet
          // ran 58 px under the column's faded bottom for a frame)
          var self = this;
          Promise.resolve().then(function () { later(function () { self.scalePreview(); }); });
        },
        /** The preview's sheet scaled to its column — and, beside the settings (main.css sticky-aside: a max-height, its
         *  bottom 1.5rem faded), no taller than the column leaves it under what is above it (the heading, the buttons,
         *  the print help, the pager: measured, as Bingo's preview does), never under PREVIEW_LEAST px (a short window:
         *  the column scrolls); narrower than the column then, it sits in the column's middle. */
        scalePreview: function () {
          var stage = this.$refs.stage;
          var sheet = stage ? stage.querySelector(".gm-sheet") : null;
          if (!sheet) return;
          var aside = stage.closest ? stage.closest(".gm-aside") : null;
          var cs = aside ? getComputedStyle(aside) : null;
          var room = cs && cs.position === "sticky" ? parseFloat(cs.maxHeight) : 0;
          var maxH = 0;
          if (room > 0) {
            var above = stage.getBoundingClientRect().top - aside.getBoundingClientRect().top + aside.scrollTop;
            maxH = Math.max(PREVIEW_LEAST, room - above - (parseFloat(cs.paddingBottom) || 0));
          }
          var k = U.fitPaper(stage, sheet, maxH ? { maxH: maxH } : {});
          // (a sheet the column's height made narrower than the column: in its middle, as Bingo's card is — fitPaper
          // leaves it at the left)
          sheet.style.left = Math.max(0, Math.round((stage.clientWidth - sheet.offsetWidth * k) / 2)) + "px";
        },
        /** One page (GVWheel.plan's) as a sheet: the wheel, the pointer and its stand, or the prize sign. */
        sheet: function (plan, page, n, total) {
          var s = this.s, L2 = s.lang, box = plan.box;
          var labels = this.labelsNow();
          var art = htmlEl("article", "gm-sheet whl-sheet");
          art.setAttribute("data-kind", page.kind);
          art.setAttribute("data-ink", s.ink);
          art.setAttribute("lang", L2);
          art.style.setProperty("--pw", box.page.w + "in");
          art.style.setProperty("--ph", box.page.h + "in");
          art.style.setProperty("--m", box.margin + "in");
          var title = page.kind === "pointer" ? this.sheetWord("pointer_title") : page.kind === "sign" ? (s.title.trim() ? W.titleText(s, this.words()) : this.sheetWord("sign_title")) : W.titleText(s, this.words());
          var job = art._whl = { title: title };
          if (page.layout) art.setAttribute("data-layout", page.layout);
          if (page.col) art.style.setProperty("--col", page.col + "in");
          var head = htmlEl("header", "gm-sheet-head whl-sheet-head");
          var logo = htmlEl("span", "gm-sheet-logo");
          logo.setAttribute("aria-hidden", "true");
          var g = icon("grapes");
          if (g) logo.appendChild(g);
          head.appendChild(logo);
          var titles = htmlEl("div", "gm-sheet-titles");
          titles.appendChild(htmlEl("p", "gm-sheet-title whl-sheet-title", title));
          if (page.kind === "sign") titles.appendChild(htmlEl("p", "gm-sheet-sub", this.sheetWord("sign_sub")));
          head.appendChild(titles);
          art.appendChild(head);
          // (the Meetings & contact strip: across the page under the body, or in the column beside it; null: none)
          var strip = page.strip ? U.contactStrip(L2, page.strip) : null, col = null;
          var body = htmlEl("div", "whl-sheet-body");
          var foot = htmlEl("footer", "gm-sheet-foot");
          // (bare as the plan says it, not as drawn: settings with nothing to say make no strip in a column planned for one)
          if (page.layout === "side") col = htmlEl("div", "whl-sheet-col" + (page.strip ? "" : " is-bare"));
          if (page.kind === "wheel") {
            var lay = W.layout(s, labels, { minFont: page.minFont });
            var spec = W.svg(lay, { pointer: false, hub: "mark", cut: true });
            job.lay = lay;
            job.minFont = page.minFont;
            var svg = svgEl("svg", { "class": "whl-sheet-svg", viewBox: spec.viewBox, role: "img",
              "aria-label": this.sheetWord("wheel_alt", { list: labels.join(", ") }) });
            svg.style.width = page.d + "in";
            svg.style.height = page.d + "in";
            svg.style.margin = "-" + page.trim + "in";
            spec.nodes.forEach(function (nd) { svg.appendChild(build(nd)); });
            body.appendChild(svg);
            (col || body).appendChild(htmlEl("p", "whl-sheet-how", this.sheetWord("cut")));
          } else if (page.kind === "pointer") {
            body.appendChild(this.pointerArt(page));
            // (each step on a line of its own: STEPS_IN has room for the four)
            body.appendChild(htmlEl("p", "whl-steps", this.sheetWord("pointer_steps").replace(/ (?=\d\. )/g, "\n")));
          } else {
            var cols = W.colors(s.n, s.ink);
            var ol = htmlEl("ol", "whl-sign-list");
            ol.style.setProperty("--pt", page.pt + "pt");
            job.pt = page.pt;
            labels.forEach(function (w, i) {
              var li = htmlEl("li", "whl-sign-item");
              var sw = htmlEl("span", "whl-sign-sw", String(i + 1));
              sw.setAttribute("aria-hidden", "true");
              sw.style.background = cols[i].fill;
              sw.style.color = cols[i].text;
              li.appendChild(sw);
              li.appendChild(htmlEl("span", "whl-sign-t", w));
              ol.appendChild(li);
            });
            body.appendChild(ol);
          }
          if (col) body.appendChild(col);
          art.appendChild(body);
          if (strip) (col || art).appendChild(strip);
          foot.appendChild(htmlEl("p", "gm-sheet-meta", this.footLine(L2, n + 1, total)));
          foot.appendChild(htmlEl("p", "gm-sheet-copy", U.copyright()));
          art.appendChild(foot);
          return art;
        },
        /** The small print's left: the game, and which page of how many ("Prize Wheel · Page 1 of 2"). */
        footLine: function (L2, n, total) {
          var name = (D.name || {})[L2] || "";
          return total > 1 ? [name, U.sheetWord(L2, "page_of", { n: n, total: total })].filter(Boolean).join(" · ") : name;
        },
        /** The pointer page's drawing (inches, in hundredths: the core's plan gives the sizes): the arrow to cut out,
         *  the stand strip with its fold lines and its glue tab. */
        pointerArt: function (page) {
          var bw = this.s.ink === "bw";
          var a = page.arrow, st = page.stand;
          var u = function (inch) { return Math.round(inch * 100); };
          var W2 = u(page.w), H2 = u(page.h);
          var svg = svgEl("svg", { "class": "whl-pointer-svg", viewBox: "0 0 " + W2 + " " + H2, role: "img", "aria-label": this.sheetWord("pointer_title") });
          svg.style.width = page.w + "in";
          svg.style.height = page.h + "in";
          var ink = "#1d1a26", cut = "#8d879a";
          // the arrow: a box (its glue strip at the top) and its tip, pointing down
          var ax = u(a.x), ay = u(a.y), aw = u(a.w), ah = u(a.h), box = Math.round(ah * 0.58);
          var path = "M" + ax + " " + ay + "H" + (ax + aw) + "V" + (ay + box) + "L" + (ax + aw / 2) + " " + (ay + ah) + "L" + ax + " " + (ay + box) + "Z";
          svg.appendChild(svgEl("path", { d: path, fill: bw ? "#ffffff" : "#b42318", stroke: bw ? ink : "#7a170f", "stroke-width": 2 }));
          svg.appendChild(svgEl("path", { d: path, fill: "none", stroke: cut, "stroke-width": 1.5, "stroke-dasharray": "8 6", transform: "translate(0 0)" }));
          var glueY = ay + Math.round(box * 0.3);
          svg.appendChild(svgEl("line", { x1: ax, y1: glueY, x2: ax + aw, y2: glueY, stroke: bw ? ink : "#ffffff", "stroke-width": 1.2, "stroke-dasharray": "5 4" }));
          svg.appendChild(svgEl("text", { x: ax + aw / 2, y: ay + Math.round(box * 0.15), "text-anchor": "middle", "dominant-baseline": "central", "font-size": 13, fill: bw ? ink : "#ffffff", "font-weight": 600 }, this.sheetWord("glue")));
          svg.appendChild(svgEl("text", { x: ax + aw / 2, y: ay + Math.round(box * 0.66), "text-anchor": "middle", "dominant-baseline": "central", "font-size": 20, fill: bw ? ink : "#ffffff", "font-weight": 700 }, this.sheetWord("pointer")));
          // the stand: three panels and a glue tab, fold lines between them; along its length (down, or across)
          var sx = u(st.x), sy = u(st.y), sw = u(st.w), pn = u(st.panel), tb = u(st.tab), v = st.dir === "v";
          var len = pn * 3 + tb;
          var rect = v ? { x: sx, y: sy, width: sw, height: len } : { x: sx, y: sy, width: len, height: sw };
          svg.appendChild(svgEl("rect", { x: rect.x, y: rect.y, width: rect.width, height: rect.height, fill: bw ? "#ffffff" : "#f0e6f8", stroke: cut, "stroke-width": 1.5, "stroke-dasharray": "8 6" }));
          for (var k = 1; k <= 3; k++) {
            var at = k * pn;
            var ln = v ? { x1: sx, y1: sy + at, x2: sx + sw, y2: sy + at } : { x1: sx + at, y1: sy, x2: sx + at, y2: sy + sw };
            ln.stroke = ink; ln["stroke-width"] = 1.2; ln["stroke-dasharray"] = "3 4";
            svg.appendChild(svgEl("line", ln));
          }
          for (var j = 0; j < 4; j++) {
            var mid = j < 3 ? j * pn + pn / 2 : 3 * pn + tb / 2;
            var word = j < 3 ? (j === 0 ? this.sheetWord("stand") : this.sheetWord("fold")) : this.sheetWord("glue");
            var tx = v ? { x: sx + sw / 2, y: sy + mid } : { x: sx + mid, y: sy + sw / 2 };
            var tt = svgEl("text", { x: tx.x, y: tx.y, "text-anchor": "middle", "dominant-baseline": "central", "font-size": j === 0 ? 16 : 13, fill: ink, "font-weight": j === 0 ? 700 : 500 }, word);
            if (v) tt.setAttribute("transform", "rotate(-90 " + tx.x + " " + tx.y + ")");
            svg.appendChild(tt);
          }
          return svg;
        },
        fillPrint: function () {
          var box = document.getElementById("whl-print");
          if (!box) return;
          while (box.firstChild) box.removeChild(box.firstChild);
          var plan = this.planNow(), self = this;
          plan.pages.forEach(function (p, i) { box.appendChild(self.sheet(plan, p, i, plan.pages.length)); });
          // (the words measured on the pages as they print: laid out out of sight for a moment — areas/games.css)
          box.classList.add("is-measuring");
          Array.prototype.forEach.call(box.children, function (art) { self.fitSheet(art); });
          box.classList.remove("is-measuring");
        },
        clearPrint: function () {
          var box = document.getElementById("whl-print");
          if (box) while (box.firstChild) box.removeChild(box.firstChild);
          this.busy = false;
        },
        printNow: function () {
          var self = this;
          if (this.busy) return;
          this.busy = true;
          U.print(GAME, {
            paper: this.s.paper, orient: this.s.orient,
            prepare: function () { self.fillPrint(); return true; },
            cleanup: function () { self.clearPrint(); },
          }).then(function (ok) { if (!ok) self.busy = false; }, function () { self.busy = false; });
        },
      };
    });
  });
})();
