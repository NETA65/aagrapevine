/* The Raffle number picker on /games/raffle/ (src/pages/games-raffle.njk): the page's Alpine component, "raffleApp".
   A FREE door-prize drawing from the numbers on the registration badges — screen only, nothing prints but a plain
   results list (areas/raffle.css), at the foot of each page the games' Meetings & contact strip and "© 2026 …". The logic — reading the badges' numbers, the pool, the fair draw, the prizes, the
   drawing's steps, keeping it, the results as text and CSV — is raffle-core.js (window.GVRaffle, loaded just before
   this file; tests/test_r40_raffle.py); the browser helpers every game shares are games-ui.js (window.GVGamesUI:
   storage, the live region, reduced motion, the wake lock, full screen, the crypto source). This file is the screen:
     · the setup (three groups: the numbers on the badges — with the live count, every mistake pointed out with a
       "Show" button that selects it in its box, the overlaps and the reversed ranges said —, how the numbers look,
       the prizes — name and how many a row, up / down / remove, "Quick add", the draw order), checked as it is typed
       (TYPE_WAIT after the last key) and locked once the first number is drawn (Undo every number, or start over,
       to change it);
     · the drawing: "Draw a number" picks the number FIRST (GVRaffle.draw with GVGamesUI.randomUint32 — crypto,
       through GVGames.unbiasedIndex: never Math.random) and keeps it at once, then rolls the digits for ROLL_MS
       (they settle left to right) and shows the number big with its prize; with reduced motion (the device, or the
       site's "Aa" panel) no roll: the number with a short fade (the Web Animations API — the site's reduced-motion
       rules cut CSS animations to nothing). Then "Claimed", "Not here — draw again" (the number is out for good, the
       same prize is drawn again), "Undo last"; drawing the next number marks a waiting one claimed. When every prize
       is given it says so, and more numbers are drawn as extras. A draw makes the page `busy` — the roll, or HOLD_MS
       with reduced motion —: Draw (its button, Space), Claimed, "Not here" and Undo do nothing meanwhile, so a double
       click or a double tap never draws a second number and closes the first as claimed before anyone saw it. Those
       buttons stay focusable meanwhile (aria-disabled, not disabled: a focused button that is disabled drops the
       focus to the page). A box edited just before Draw (within TYPE_WAIT) is read first: the drawing is the
       setup on the screen. A button that goes once pressed (Claimed; Undo of the only number) hands the focus on
       (refocus); on one column the drawing's card moves above the setup with the first number and back with none,
       and what the step is about is brought into sight (reveal);
     · the history (#, number, prize, time, status — newest first, the last SHOW_ROWS on screen; the copied results,
       the CSV and the printed list have every one), the counts (drawn / left, prizes given);
     · "Copy the results" (text: the Clipboard API, else the old copy command, else a box with the text selected),
       "Download the results (CSV)" (a Blob made here: UTF-8 with a BOM, formula-like cells neutralized —
       GVRaffle.csv), "Start over" (asked in the page: clear the numbers drawn and keep the setup, or everything);
     · presentation mode: the number, its prize and the buttons big on their own (full screen where the browser can,
       else the page's own view over everything), Space draws, Esc leaves; the screen kept on (wake lock); focus
       kept inside while it is open, and given back to the button that opened it once the full screen has gone
       (while it is on, all but the full-screen view is inert: a focus() there is lost); what is said (the number
       drawn, claimed, undone) goes to a live region of the view's own (`say`: the site's is outside it, unheard); its
       last row has "© 2026 grapevine.neta65.org" (the year worked out each time the view opens);
     · the printed list's foot (round 43): the Meetings & contact strip (fillInfo: GVGamesUI.contactStrip, measured out
       of sight at PRINT_W inches, so it is ready whatever asks for the print) unless the switch under the list is off
       — a choice of its own ("gv-games:raffle:print"), not the drawing's setup: it can change at any time, also while
       the setup is locked; while the owner requires the strip on every printed page (round 44: GVGamesUI.infoAlways)
       the switch is greyed out, on, and what this browser kept counts for nothing —, and the small print: the title
       and the drawing's day, "© <the year> grapevine.neta65.org";
     · memory: the setup AND the drawing in this browser (GVGamesUI.storage "gv-games:raffle": GVRaffle.serialize —
       one key, so the two never disagree), written at once after every draw (before its roll), so a reload or a
       closed tab loses nothing; another tab's change is taken up (the storage event — one that comes during a roll
       is taken up when it ends: the last change wins). A kept drawing that does not read back
       (GVRaffle.deserialize: another version, a broken value) is said and the page starts fresh — without writing
       over it until the visitor changes something; another tab's write this tab cannot read (a tab of another
       version of the page) is left alone, and this tab's drawing stays. Storage blocked (a private window): it says
       to keep the tab open, and everything else works. Storage FULL (the site's other pages share it): the kept
       drawing, out of date from then on, is removed — a reload must never bring it back as if whole, with numbers
       already drawn back in the drawing —, the new one is tried again in its room, and failing that a few bytes
       ({ v, lost: draws }) make the next visit say what happened (restore_lost).
   window.GVRaffleApp = true says this file ran: the page's notice outside the component shows when it did not. The
   words: #raffle-data (raffle.ui.* in the page's language, the history's column names). Never innerHTML: every word
   typed goes in with textContent / x-text. */
(function () {
  "use strict";

  window.GVRaffleApp = true;
  var KEY = "raffle";          // GVGamesUI.storage → localStorage "gv-games:raffle"
  var STORE_KEY = "gv-games:raffle";
  var PRINT = "print";         // …and the printed list's choice: "gv-games:raffle:print"
  var PRINT_W = 7.4;           // the strip is measured for a list this wide (inches): Letter's is 7.7, A4's 7.47
  var ROLL_MS = 2000;          // the digit roll (1.5–3 s by the spec)
  var SETTLE_FROM = 900;       // the first digit settles then, the last at ROLL_MS
  var FADE_MS = 250;           // reduced motion: the number fades in
  var HOLD_MS = 750;           // reduced motion: Draw / Not here / Undo wait this long after a draw (a double click)
  var TYPE_WAIT = 160;         // the boxes are checked this long after the last key
  var SHOW_ROWS = 200;         // rows of the history on screen
  var SAID_MS = 1600;          // "Results copied" on the button
  var PIECE_MAX = 40;          // a mistake's piece in its message (longer: cut, with "…")
  var REVEAL_FRAMES = 90;      // reveal(): frames waited at most for the page to settle (1.5 s; 3–5 frames as a rule)

  /** A piece's words for a message: at most PIECE_MAX characters ("…" after a cut), never half of an emoji. */
  function short(t) {
    var s = t == null ? "" : String(t);
    if (s.length <= PIECE_MAX) return s;
    var at = PIECE_MAX - 1, c = s.charCodeAt(at - 1);
    if (c >= 0xd800 && c <= 0xdbff) at--;
    return s.slice(0, at) + "…";
  }
  function fill(tpl, vars) {
    return String(tpl == null ? "" : tpl).replace(/\{(\w+)\}/g, function (m, k) {
      return vars && Object.prototype.hasOwnProperty.call(vars, k) && vars[k] != null ? String(vars[k]) : m;
    });
  }
  function two(n) { return (n < 10 ? "0" : "") + n; }

  document.addEventListener("alpine:init", function () {
    Alpine.data("raffleApp", function (pageLang) {
      // outside Alpine's reactivity: the core, the browser helpers, the page's words, the drawing itself, timers
      var RF = null, U = null, D = null, R = null;
      // timers; missed: another tab wrote while this one was busy; back: where the focus goes after presentation mode
      var T = { type: 0, raf: 0, hold: 0, said: 0, live: 0, missed: false, back: null };
      var L = pageLang === "es" ? "es" : "en";
      var LOCALE = L === "es" ? "es-US" : "en-US";
      var nextId = 1;
      var fsEntered = false;     // presentation mode went full screen (Esc leaving it leaves the mode too)
      var lastFocus = null;

      function nf(n) {
        try { return Number(n).toLocaleString(LOCALE); } catch (e) { return String(n); }
      }
      function plainSetup(s) {
        return {
          ranges: String(s.ranges || ""), out: String(s.out || ""),
          show: { mode: s.show.mode, digits: s.show.digits, prefix: s.show.prefix },
          prizes: s.prizes.map(function (p) { return { name: p.name, qty: p.qty }; }),
          order: s.order,
        };
      }
      function withIds(setup) {
        var s = JSON.parse(JSON.stringify(setup));
        s.prizes = s.prizes.map(function (p) { return { id: nextId++, name: p.name, qty: p.qty }; });
        return s;
      }
      /** "7:42 PM" (the history, the copied results). */
      function shortTime(ms) {
        try { return new Intl.DateTimeFormat(LOCALE, { hour: "numeric", minute: "2-digit" }).format(new Date(ms)); } catch (e) { return ""; }
      }
      /** "2026-11-30 19:42:05" (the CSV: sorts, and every spreadsheet reads it). */
      function isoTime(ms) {
        var d = new Date(ms);
        return d.getFullYear() + "-" + two(d.getMonth() + 1) + "-" + two(d.getDate()) + " " + two(d.getHours()) + ":" + two(d.getMinutes()) + ":" + two(d.getSeconds());
      }
      function longDate(ms) {
        try { return new Intl.DateTimeFormat(LOCALE, { year: "numeric", month: "long", day: "numeric" }).format(new Date(ms)); } catch (e) { return ""; }
      }
      function fileStamp(ms) {
        var d = new Date(ms);
        return d.getFullYear() + "-" + two(d.getMonth() + 1) + "-" + two(d.getDate()) + "-" + two(d.getHours()) + two(d.getMinutes());
      }

      return {
        broken: false,
        s: { ranges: "", out: "", show: { mode: "plain", digits: 3, prefix: "A-" }, prizes: [], order: "top" },
        chk: { ok: false, total: 0, out: 0, count: 0, errors: [], notes: [], errorsMore: 0, pool: [], max: 0 },
        st: { ready: false, size: 0, drawn: 0, left: 0, prizes: 0, given: 0, absent: 0, allGiven: false, pending: -1, next: null, extra: false },
        rowsView: [],
        lastRow: null,       // the last draw, as a row (what the stage shows)
        shownText: "",       // the number on the stage, as it looks
        rolling: false,      // the digits roll (the number not shown yet)
        busy: false,         // a draw is being shown: the roll, or HOLD_MS with reduced motion
        present: false,
        asking: false,
        notice: "",
        kept: true,
        noCrypto: false,
        copied: false,
        printAll: false,
        printHead: "",       // the printed list's first line: the title and the drawing's day
        printCopy: "",       // its small print: "© 2026 grapevine.neta65.org"
        info: true,          // the Meetings & contact strip on the printed list
        max: { prizes: 50, qty: 999 },

        /* ================= start-up ================= */
        init: function () {
          var self = this;
          RF = window.GVRaffle;
          U = window.GVGamesUI;
          try { D = JSON.parse(document.getElementById("raffle-data").textContent); } catch (e) { D = null; }
          if (!RF || !U || !window.GVGames || !D || typeof RF.drawing !== "function") { this.broken = true; return; }
          this.max = { prizes: RF.MAX_PRIZES, qty: RF.MAX_QTY };
          this.noCrypto = U.randomUint32() === null;
          var print = U.storage.get(KEY, PRINT);
          // (while the owner requires the strip on every printed page — GVGamesUI.infoAlways —, a switch this browser kept
          // off counts for nothing: the switch is greyed out, on)
          this.info = U.infoAlways() || !(print && typeof print === "object" && print.info === false);
          this.load(true);
          this.fillInfo();
          U.onFonts(function () { self.fillInfo(); });      // (a font that arrives changes every width: measured again)
          // another tab of this browser changed the drawing: take it up (in the middle of a roll: when it ends)
          window.addEventListener("storage", function (e) {
            if (e.key !== STORE_KEY) return;
            if (self.busy) T.missed = true;
            else self.load(false);
          });
          U.onFullscreenChange(function (on) {
            if (on) return;
            if (fsEntered && self.present) self.closePresent();
            else self.giveFocusBack();
          });
          // the printed list: every row, not only the last SHOW_ROWS (the browser lays the page out after this)
          window.addEventListener("beforeprint", function () { self.printAll = true; self.refresh(); self.fillInfo(); });
          window.addEventListener("afterprint", function () { self.printAll = false; self.refresh(); });
        },
        /** The drawing from this browser's memory (or a fresh one). A kept value this page cannot read (broken, or
         *  written by another version of the page — an older tab, a newer one) is never written over unasked: on
         *  opening, the page says so and starts fresh, and keeps nothing until the visitor changes something; from
         *  another tab (first = false), it is left alone and this tab's drawing stays as it is. */
        load: function (first) {
          var kept = U.storage.get(KEY);
          // (a drawing a full storage could not keep: save() left these few bytes — said, then a fresh page)
          var lost = !!kept && typeof kept === "object" && Object.prototype.hasOwnProperty.call(kept, "lost");
          var d = kept == null || lost ? null : RF.deserialize(kept);
          var unreadable = kept != null && !d;
          if (unreadable && !first) return;
          R = d || RF.drawing(RF.DEFAULTS);
          this.s = withIds(R.setup);
          this.chk = R.check;
          this.refresh();
          this.showLast(false);
          var n = R.draws.length;
          if (lost) this.notice = this.ui("restore_lost", { n: nf(Math.max(0, Math.floor(Number(kept.lost)) || 0)) });
          else if (unreadable) this.notice = this.ui("restore_bad");
          else if (first && n) this.notice = n === 1 ? this.ui("restored_one") : this.ui("restored", { n: nf(n) });
          if (!unreadable) this.save();
        },
        /** The drawing kept (kept: false when it could not be). Storage full: the drawing kept before — out of date now —
         *  is removed, never left to come back on a reload as if it were whole (with numbers already drawn back in);
         *  this one is tried again in its room, and failing that the few bytes of { v, lost } say it was lost. */
        save: function () {
          var v = RF.serialize(R);
          var ok = U.storage.set(KEY, v);
          if (!ok) {
            U.storage.remove(KEY);
            ok = U.storage.set(KEY, v);
            if (!ok && R.draws.length) U.storage.set(KEY, { v: RF.STATE_VERSION, lost: R.draws.length });
          }
          this.kept = ok;
        },

        /* ================= words ================= */
        ui: function (key, vars) {
          var w = (D && D.ui) || {};
          return fill(Object.prototype.hasOwnProperty.call(w, key) ? w[key] : "", vars);
        },
        /** A word every game shares (games.ui.*: GVGamesUI.ui), "" when games-ui.js did not load. */
        gw: function (key) { return U ? U.ui(key) : ""; },
        /** The drawing's day (its first draw's; before any, today): the copied results' and the printed list's head. */
        dayOf: function () {
          var t = R && R.draws.length ? R.draws[0].t : 0;
          return t > 0 ? t : Date.now();
        },
        resultWords: function (day) {
          var c = (D && D.cols) || {};
          return {
            head: this.ui("results_head", { date: longDate(day) }), n: c.n, number: c.number, prize: c.prize, status: c.status,
            time: c.time, claimed: this.ui("s_claimed"), absent: this.ui("s_absent"), pending: this.ui("s_pending"),
            extra: this.ui("extra"), none: "", prizeN: this.ui("prize_n"), prizeOf: this.ui("prize_of"),
          };
        },
        label: function (row) { return row ? RF.prizeLabel(row, this.resultWords(0)) : ""; },

        /* ================= the setup ================= */
        locked: function () { return this.st.drawn > 0; },
        setText: function (field, value) {
          if (this.locked()) return;
          this.s[field] = value;
          var self = this;
          clearTimeout(T.type);
          T.type = setTimeout(function () { self.recheck(); }, TYPE_WAIT);
        },
        setShow: function (key, value) {
          if (this.locked()) return;
          this.s.show[key] = value;
          this.recheck();
        },
        setOrder: function (o) {
          if (this.locked()) return;
          this.s.order = o;
          this.recheck();
        },
        /** The setup read again (the drawing rebuilt: there is none while the setup can change). */
        recheck: function () {
          clearTimeout(T.type);
          T.type = 0;
          if (R && R.draws.length) return;
          R = RF.drawing(plainSetup(this.s));
          this.chk = R.check;
          this.refresh();
          this.save();
        },
        /** A box edited less than TYPE_WAIT ago is read now (before a draw: the drawing is what the screen shows). */
        flush: function () { if (T.type) this.recheck(); },
        countLine: function () {
          var c = this.chk;
          if (c.errors.length || c.errorsMore) return this.ui("count_bad");
          if (!c.total) return this.ui("count_none");
          return c.count === 1 ? this.ui("count_one") : this.ui("count_many", { n: nf(c.count) });
        },
        countDetail: function () {
          var c = this.chk;
          return c.ok && c.out > 0 ? this.ui("count_detail", { total: nf(c.total), out: nf(c.out) }) : "";
        },
        /** The mistakes, then the notes: { key, err, text, field, start, end, piece } — a piece's words cut to
         *  PIECE_MAX characters in the message and the Show button's name (a pasted paragraph with no space in it is one
         *  piece: "Show" still selects all of it). */
        msgs: function () {
          var self = this, c = this.chk, out = [];
          var max = { big: RF.MAX_NUMBER, long: RF.MAX_TEXT, pieces: RF.MAX_PIECES, many: RF.MAX_POOL };
          (c.errors || []).forEach(function (e, i) {
            // (plain: a thousands comma's or space's piece without it — "2,500" → 2500, "10 000" → 10000 —, as the
            // message says to write it)
            var text = self.ui("err_" + e.code, { text: short(e.text), line: e.line, max: nf(max[e.code] || 0), count: nf(e.count || 0),
                                                  plain: short(String(e.text || "").replace(/[,\s]/g, "")) });
            out.push({ key: "e" + i, err: true, field: e.field, start: e.start, end: e.end, piece: short(e.text),
                       text: (e.field === "out" && e.start >= 0 ? self.ui("field_out") + " — " : "") + text });
          });
          if (c.errorsMore) out.push({ key: "more", err: true, field: "", start: -1, end: -1, piece: "", text: this.ui("err_more", { n: nf(c.errorsMore) }) });
          (c.notes || []).forEach(function (n, i) {
            var text = self.ui("note_" + n.code, { text: short(n.text), text2: short(n.text2), a: nf(n.a), b: nf(n.b) });
            out.push({ key: "n" + i, err: false, field: n.field, start: n.start, end: n.end, piece: short(n.text2 || n.text),
                       text: (n.field === "out" ? self.ui("field_out") + " — " : "") + text });
          });
          return out;
        },
        fieldBad: function (field) {
          return (this.chk.errors || []).some(function (e) { return e.field === field; });
        },
        /** A mistake's piece selected in its box. */
        showPiece: function (m) {
          var box = document.getElementById(m.field === "out" ? "rfl-out" : "rfl-ranges");
          if (!box || m.start < 0) return;
          try {
            box.focus();
            box.setSelectionRange(m.start, m.end);
          } catch (e) { /* (a box that cannot select) */ }
        },
        exampleLine: function () {
          var c = this.chk, sh = plainSetup(this.s).show;
          var a = c.ok && c.pool.length ? c.pool[0][0] : 7, b = c.ok && c.max ? c.max : 150;
          return this.ui("look_example", { a: RF.display(a, sh), b: RF.display(b, sh) });
        },
        // the prizes
        nameOf: function (i) {
          var p = this.s.prizes[i];
          return p ? (String(p.name || "").trim() || this.ui("prize_n", { n: i + 1 })) : "";
        },
        addPrize: function (name) {
          if (this.locked() || this.s.prizes.length >= this.max.prizes) return;
          var p = { id: nextId++, name: String(name || "").slice(0, RF.NAME_MAX), qty: 1 };
          this.s.prizes.push(p);
          this.recheck();
          // (its name box gets the focus once it is on the screen: the first prize shows the list, and x-show shows it
          // in the next frame, often after Alpine's next tick. A focus() before that was lost: the typing went to "Add
          // a prize", whose Space added a second prize — the Code check of round 40)
          if (!name) U.focusShown(function () { return document.getElementById("rfl-pn-" + p.id); });
        },
        setPrize: function (i, key, value) {
          if (this.locked() || !this.s.prizes[i]) return;
          if (key === "qty") {
            var n = Math.round(Number(value));
            this.s.prizes[i].qty = isFinite(n) ? Math.min(Math.max(n, 1), this.max.qty) : 1;
            this.recheck();
          } else {
            this.s.prizes[i].name = String(value == null ? "" : value).slice(0, RF.NAME_MAX);
            var self = this;
            clearTimeout(T.type);
            T.type = setTimeout(function () { self.recheck(); }, TYPE_WAIT);
          }
        },
        qtyBox: function (i, el) {
          // (the box shows the kept value again: "0", "-3" or "abc" become what was kept)
          this.setPrize(i, "qty", el.value);
          el.value = this.s.prizes[i] ? this.s.prizes[i].qty : 1;
        },
        movePrize: function (i, by, ev) {
          var j = i + by, list = this.s.prizes;
          if (this.locked() || j < 0 || j >= list.length) return;
          var p = list[i];
          list.splice(i, 1);
          list.splice(j, 0, p);
          this.recheck();
          // the focus follows the prize (the same button in its new row, or the other one at an end)
          var dir = by < 0 ? "up" : "down";
          this.$nextTick(function () {
            var row = document.querySelector('[data-prize="' + p.id + '"]');
            if (!row) return;
            var b = row.querySelector('[data-move="' + dir + '"]');
            if (!b || b.disabled) b = row.querySelector('[data-move="' + (dir === "up" ? "down" : "up") + '"]');
            if (b) b.focus();
          });
          if (ev) ev.preventDefault();
        },
        removePrize: function (i) {
          if (this.locked()) return;
          this.s.prizes.splice(i, 1);
          this.recheck();
          var self = this;
          this.$nextTick(function () {
            var rows = document.querySelectorAll("[data-prize]");
            var row = rows[Math.min(i, rows.length - 1)];
            var b = row ? row.querySelector("input") : document.getElementById("rfl-add");
            if (b) b.focus();
            else if (self.$refs.addBtn) self.$refs.addBtn.focus();
          });
        },
        orderLine: function () {
          var self = this, list = this.s.prizes;
          if (!list.length) return "";
          var idx = list.map(function (p, i) { return i; });
          if (this.s.order === "bottom") idx.reverse();
          return this.ui("order_line", { list: idx.map(function (i) {
            return self.nameOf(i) + (list[i].qty > 1 ? " ×" + list[i].qty : "");
          }).join(" → ") });
        },
        prizesLine: function () {
          var n = 0;
          this.s.prizes.forEach(function (p) { n += p.qty; });
          if (!n) return this.ui("prizes_none");
          return n === 1 ? this.ui("prizes_one") : this.ui("prizes_many", { n: nf(n) });
        },

        /* ================= the drawing ================= */
        refresh: function () {
          if (!R) return;
          this.st = RF.status(R);
          var self = this, n = R.draws.length, from = this.printAll ? 0 : Math.max(0, n - SHOW_ROWS);
          var w = this.resultWords(0);
          var rows = RF.rows(R, from, n).reverse();
          this.rowsView = rows.map(function (r) {
            return { i: r.i, show: r.show, s: r.s, prize: RF.prizeLabel(r, w) || "—", status: self.statusWord(r.s), time: shortTime(r.t) };
          });
          this.lastRow = n ? RF.rows(R, n - 1, n)[0] : null;
          this.printHead = this.ui("results_head", { date: longDate(this.dayOf()) });
          this.printCopy = U.copyright();
        },
        /** The printed list's Meetings & contact strip: made, measured out of sight (its place is on paper only) and put in
         *  the list's foot — nothing there with the switch off, or when the settings say nothing. */
        fillInfo: function () {
          var place = this.$refs.printInfo;
          if (!place) return;
          place.textContent = "";
          var strip = this.info ? U.contactStrip(L, { w: PRINT_W }) : null;
          if (!strip) return;
          var host = document.createElement("div"), paper = document.createElement("div");
          host.className = "gm-print is-measuring";
          paper.className = "gm-sheet rfl-paper";
          paper.appendChild(strip);
          host.appendChild(paper);
          document.body.appendChild(host);
          U.fitInfo(host);
          document.body.removeChild(host);
          // (the QR code's own drawing in place of its <use>: in a foot repeated on each page Chrome draws a <use> of a
          // <symbol> at 56 % of its size — a code of 0.34 in, under what a phone reads)
          var code = strip.querySelector("figure > svg"), symbol = document.getElementById("gm-qr-" + L);
          if (code && symbol) {
            code.setAttribute("viewBox", symbol.getAttribute("viewBox"));
            code.textContent = "";
            Array.prototype.forEach.call(symbol.childNodes, function (n) { code.appendChild(n.cloneNode(true)); });
          }
          place.appendChild(strip);
        },
        setInfo: function (on) {
          if (U.infoAlways()) on = true;            // (the owner's rule: never off, whatever calls this)
          this.info = !!on;
          if (this.info) U.storage.remove(KEY, PRINT);
          else U.storage.set(KEY, { v: 1, info: false }, PRINT);
          this.fillInfo();
        },
        /** The small line under the drawing and in presentation mode (worked out again when that view opens or closes: the
         *  year of then). */
        copyright: function () { return this.present !== undefined && U ? U.copyright() : ""; },
        statusWord: function (s) { return s === "c" ? this.ui("s_claimed") : s === "a" ? this.ui("s_absent") : this.ui("s_pending"); },
        /** A number can be drawn (the Draw buttons' disabled: the setup is fine, a number is left, crypto is there)… */
        drawable: function () { return this.st.ready && this.st.left > 0 && !this.noCrypto; },
        /** …and now (not while a draw is shown: busy — the buttons say aria-disabled then, and keep the focus). */
        canDraw: function () { return this.drawable() && !this.busy; },
        /** A number waits: Claimed / Not here (shown during its roll too — aria-disabled —, so the focus stays). */
        pendingNow: function () { return this.st.pending >= 0; },
        stageState: function () {
          if (this.rolling) return "rolling";
          if (!this.lastRow) return "idle";
          return { p: "pending", c: "claimed", a: "absent" }[this.lastRow.s] || "idle";
        },
        idleLine: function () {
          if (!this.chk.total && !this.chk.errors.length) return this.ui("idle_none");
          if (!this.st.ready) return this.ui("idle_bad");
          return this.ui("idle");
        },
        /** Under the number: its prize ("For: Candy (1 of 2)", "Extra draw"); before the first, the next prize. */
        forLine: function () {
          if (this.lastRow) {
            if (this.lastRow.prize) return this.ui("for_prize", { prize: this.label(this.lastRow) });
            return this.lastRow.extra ? this.ui("extra") : "";
          }
          if (this.st.next) return this.ui("next_prize", { prize: this.label({ prize: this.st.next }) });
          return "";
        },
        countsLine: function () { return this.ui("counts", { drawn: nf(this.st.drawn), left: nf(this.st.left) }); },
        givenLine: function () {
          return this.st.prizes === 1 ? this.ui("given_one", { given: nf(this.st.given) }) : this.ui("given", { given: nf(this.st.given), total: nf(this.st.prizes) });
        },
        allGivenLine: function () { return this.st.prizes === 1 ? this.ui("all_given_one") : this.ui("all_given", { n: nf(this.st.prizes) }); },
        chars: function () { return Math.max(this.shownText.length, 1); },
        /** The number on the stage (and in presentation mode): its text, without the reactivity (the roll writes it
         *  60 times a second). */
        setNum: function (text) {
          [this.$refs.num, this.$refs.pnum].forEach(function (el) { if (el) el.textContent = text; });
        },
        /** The stage shows the last draw (after a reload, an undo, another tab) — or nothing. */
        showLast: function (fade) {
          this.stopRoll();
          this.shownText = this.lastRow ? this.lastRow.show : "";
          this.setNum(this.shownText);
          if (fade) this.fadeIn();
        },
        fadeIn: function () {
          [this.$refs.num, this.$refs.pnum].forEach(function (el) {
            try { if (el && el.animate) el.animate([{ opacity: 0 }, { opacity: 1 }], { duration: FADE_MS, easing: "ease-out" }); } catch (e) { /* no fade */ }
          });
        },
        /** The digits roll and settle on `final` (left to right), then done(); with reduced motion: at once, a fade —
         *  and done() after HOLD_MS (busy meanwhile: a second press of a double click does nothing). */
        roll: function (final, done) {
          var self = this;
          this.stopRoll();
          this.shownText = final;
          this.busy = true;
          var finish = function () { T.hold = 0; self.rolling = false; self.busy = false; done(); };
          if (U.reducedMotion()) {
            this.setNum(final);
            this.fadeIn();
            T.hold = setTimeout(finish, HOLD_MS);
            return;
          }
          this.rolling = true;
          var chars = final.split(""), digits = [];
          chars.forEach(function (c, i) { if (c >= "0" && c <= "9") digits.push(i); });
          var t0 = null;
          function frame(now) {
            if (t0 === null) t0 = now;
            var t = now - t0, out = chars.slice();
            digits.forEach(function (at, k) {
              var settle = SETTLE_FROM + (ROLL_MS - SETTLE_FROM) * (digits.length > 1 ? k / (digits.length - 1) : 1);
              if (t < settle) out[at] = String((Math.floor(t / 50) + k * 3 + 7) % 10);
            });
            self.setNum(out.join(""));
            if (t >= ROLL_MS) {
              self.setNum(final);
              finish();
            } else T.raf = requestAnimationFrame(frame);
          }
          this.setNum(final.replace(/\d/g, "0"));
          T.raf = requestAnimationFrame(frame);
        },
        /** A roll (or a reduced-motion hold) stopped where it is: nothing is busy any more. */
        stopRoll: function () {
          cancelAnimationFrame(T.raf);
          clearTimeout(T.hold);
          T.hold = 0;
          this.rolling = false;
          this.busy = false;
        },
        /** After a draw: kept at once, then rolled, then said. `from`: the button that drew (its focus, below). */
        drawn: function (res, from) {
          var self = this;
          this.notice = "";
          this.save();
          this.refresh();
          var row = this.lastRow;
          this.roll(row.show, function () {
            // (another tab changed the drawing during the roll: its change is taken up now — the last change wins)
            if (T.missed) {
              T.missed = false;
              self.load(false);
              return;
            }
            self.say(self.ui("said_drawn", { n: row.show, prize: self.forLine() }));
            self.refocus(from);
          });
          return res;
        },
        /** The button pressed is gone (Claimed and Not here hidden once the number is closed; Draw disabled when every
         *  number is drawn, Undo when none is): the focus goes on to the first of Draw, Claimed, Undo that is there —
         *  never left on the page itself (the verification of round 40: Claimed, the step of every prize, dropped it
         *  to the page — in presentation mode outside the full-screen view). Only when the focus was on that button
         *  (a tap that focuses nothing moves nothing) and has not gone elsewhere since. Gone is read from the state
         *  too: Claimed and Not here go with the waiting number, but x-show hides them in the next animation frame,
         *  and this runs in Alpine's next tick — a timer that often comes first (on a phone's 60 Hz screen, and
         *  always where frames are slow): Claimed was still there, nothing moved, and the frame then hid it with the
         *  focus on it (the full suites of round 40). */
        refocus: function (from) {
          var a = document.activeElement, pend = this.pendingNow(), self = this;
          var gone = !!from && (from.disabled || from.offsetParent === null || (!pend && this.waiting(from)));
          if (!from || from === document.body || !gone || (a && a !== document.body && a !== from)) return;
          var list = this.present ? [this.$refs.pDraw, this.$refs.pClaim, this.$refs.pUndo, this.$refs.pClose]
                                  : [this.$refs.drawBtn, this.$refs.claimBtn, this.$refs.undoBtn];
          var there = function (b) { return b && !b.disabled && b.offsetParent !== null && (pend || !self.waiting(b)); };
          for (var i = 0; i < list.length; i++) {
            if (there(list[i])) { list[i].focus(); return; }
          }
        },
        /** Claimed or Not here (the page's or presentation mode's): shown only while a number waits. */
        waiting: function (el) {
          var r = this.$refs;
          return !!el && (el === r.claimBtn || el === r.pClaim || el === r.pAbsent || !!(el.closest && el.closest(".rfl-pending")));
        },
        /** One column (a phone, a tablet, larger text): the drawing's card goes above the setup with the first number
         *  drawn and back under it with none (areas/raffle.css, order −1) — 2,000 px and more on a phone. Chrome's
         *  scroll anchoring kept the place on the screen only by chance, and Safari has none: after Draw the number was
         *  far above the screen, "How it works" in its place (the verification of round 40). So after the step that
         *  moved the card, what it is about is brought into sight — the stage after the first draw, the Draw button
         *  after the Undo of the only one, the Start over button (the focus) after Start over —, centered, below the
         *  header (html's scroll-padding-top is the offset: main.css). Read once the page has settled — the same
         *  place three frames in a row, for at most REVEAL_FRAMES: with reduced motion the order changes through a
         *  0.01 ms transition (main.css), Chrome anchors the scroll a frame later, and a smooth scroll the focus began
         *  (html.scroll-smooth: Tab to Draw, Enter at once) goes on to where Draw WAS. Not where it is in sight
         *  already (two columns: the sticky aside), nor in presentation mode (the view is over the page; leaving it
         *  gives the focus back, in sight). */
        reveal: function (ref) {
          var self = this;
          this.$nextTick(function () {
            var el = self.$refs[ref], side = self.$refs.side, last = "", still = 0, frames = 0;
            if (!el || !el.getBoundingClientRect || typeof requestAnimationFrame !== "function") return;
            function settled() {
              if (self.present || el.offsetParent === null) return;
              var r = el.getBoundingClientRect(), at = Math.round(r.top) + ":" + Math.round(window.pageYOffset || 0);
              var moving = !!side && typeof side.getAnimations === "function" && side.getAnimations().length > 0;
              still = at === last && !moving ? still + 1 : 0;
              last = at;
              if (still < 2 && ++frames < REVEAL_FRAMES) { requestAnimationFrame(settled); return; }
              var top = 0, bottom = 0;
              try {
                var cs = getComputedStyle(document.documentElement);
                top = parseFloat(cs.scrollPaddingTop) || 0;
                bottom = parseFloat(cs.scrollPaddingBottom) || 0;
              } catch (e) { /* (no offsets) */ }
              if (r.top >= top && r.bottom <= window.innerHeight - bottom) return;
              try { el.scrollIntoView({ block: "center", behavior: U.reducedMotion() ? "auto" : "smooth" }); } catch (e) { el.scrollIntoView(); }
            }
            requestAnimationFrame(settled);
          });
        },
        /** Said by screen readers: the site's live region — in presentation mode the view's own (the site's is outside
         *  the full-screen view and the dialog: not heard there). */
        say: function (text) {
          var el = this.$refs.pLive;
          if (!this.present || !el) { U.announce(text); return; }
          el.textContent = "";
          clearTimeout(T.live);
          T.live = setTimeout(function () { el.textContent = text; }, 60);
        },
        source: function () { return U.randomUint32(); },
        drawNow: function () {
          this.flush();
          if (!this.canDraw()) return;
          var from = document.activeElement, first = !R.draws.length, res;
          try { res = RF.draw(R, this.source, Date.now()); } catch (e) { this.noCrypto = true; return; }
          if (!res.ok) { this.refresh(); return; }
          this.drawn(res, from);
          if (first) this.reveal("stage");
        },
        claimNow: function () {
          var from = document.activeElement, self = this;
          if (this.busy || !RF.claim(R)) return;
          this.save();
          this.refresh();
          this.say(this.ui("said_claimed", { n: this.lastRow.show }));
          // (Claimed is hidden now: the focus goes on to Draw, else Undo)
          this.$nextTick(function () { self.refocus(from); });
        },
        notHereNow: function () {
          if (this.busy || this.st.pending < 0) return;
          var from = document.activeElement, res;
          try { res = RF.notHere(R, this.source, Date.now()); } catch (e) { this.noCrypto = true; return; }
          if (res.ok) this.drawn(res, from);
          else {
            this.save();
            this.refresh();
            var self = this;
            this.$nextTick(function () { self.refocus(from); });
          }
        },
        undoNow: function () {
          if (this.busy) return;
          var from = document.activeElement, self = this;
          var res = RF.undo(R);
          if (!res.ok) return;
          this.save();
          this.refresh();
          this.showLast(true);
          this.say(this.ui("said_undone", { n: RF.display(res.entry.n, R.setup.show) }));
          // (the only number undone: Undo is disabled — the focus goes on to Draw —, and on one column the drawing's
          // card is back under the setup: its Draw button brought into sight)
          this.$nextTick(function () { self.refocus(from); });
          if (!R.draws.length) this.reveal("drawBtn");
        },

        /* ================= the results ================= */
        resultsText: function () {
          return RF.text(R, { words: this.resultWords(this.dayOf()), time: shortTime });
        },
        copyResults: function () {
          var self = this, text = this.resultsText(), field = this.$refs.copyField;
          var done = function (ok) {
            if (ok) {
              if (field) field.hidden = true;
              self.copied = true;
              clearTimeout(T.said);
              T.said = setTimeout(function () { self.copied = false; }, SAID_MS);
              U.announce(self.ui("copied"));
              return;
            }
            if (field) {
              field.value = text;
              field.hidden = false;
              try { field.focus(); field.select(); } catch (e) { /* (not focusable yet) */ }
            }
            U.announce(self.ui("copy_select"));
          };
          try {
            if (navigator.clipboard && window.isSecureContext && typeof navigator.clipboard.writeText === "function") {
              navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(self.oldCopy(text)); });
              return;
            }
          } catch (e) { /* the old way below */ }
          done(this.oldCopy(text));
        },
        oldCopy: function (text) {
          var back = document.activeElement, ok = false;
          var ta = document.createElement("textarea");
          ta.value = text;
          ta.setAttribute("readonly", "");
          ta.style.position = "fixed";
          ta.style.top = "0";
          ta.style.opacity = "0";
          document.body.appendChild(ta);
          ta.select();
          try { ok = document.execCommand("copy") === true; } catch (e) { ok = false; }
          document.body.removeChild(ta);
          if (back && back.focus) { try { back.focus({ preventScroll: true }); } catch (e) { /* (an old browser) */ } }
          return ok;
        },
        downloadCsv: function () {
          var now = Date.now();
          var csv = RF.csv(R, { words: this.resultWords(this.dayOf()), time: isoTime });
          try {
            var blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
            var href = URL.createObjectURL(blob);
            var a = document.createElement("a");
            a.href = href;
            a.download = (this.ui("file_name") || "raffle-results") + "-" + fileStamp(now) + ".csv";
            a.hidden = true;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            setTimeout(function () { URL.revokeObjectURL(href); }, 4000);
          } catch (e) { /* (a browser without Blob downloads: Copy the results still works) */ }
        },

        /* ================= start over ================= */
        askStartOver: function () {
          var self = this;
          this.asking = true;
          // (once the question is on the screen: x-show shows it in the next frame, often after Alpine's next tick)
          U.focusShown(function () { return self.asking ? self.$refs.overNo : null; });
        },
        keepIt: function () {
          this.asking = false;
          var self = this;
          this.$nextTick(function () { if (self.$refs.overBtn) self.$refs.overBtn.focus(); });
        },
        /** A new drawing on the same setup. */
        clearDraws: function () {
          R = RF.drawing(plainSetup(this.s));
          this.after();
        },
        /** Everything as on a first visit. */
        clearAll: function () {
          clearTimeout(T.type);
          R = RF.drawing(RF.DEFAULTS);
          this.s = withIds(R.setup);
          this.setInfo(true);
          this.after();
        },
        after: function () {
          this.chk = R.check;
          this.notice = "";
          this.save();
          this.refresh();
          this.showLast(false);
          this.keepIt();
          // (on one column the drawing's card is back under the setup: the focused Start over button in sight)
          this.reveal("overBtn");
        },

        /* ================= presentation mode ================= */
        openPresent: function () {
          var self = this;
          this.flush();
          lastFocus = document.activeElement;
          T.back = null;
          this.present = true;
          document.documentElement.classList.add("rfl-presenting");
          fsEntered = false;
          U.fullscreen(this.$refs.present, true).then(function (ok) {
            fsEntered = ok && self.present;
            // (left before the full screen came: it goes at once)
            if (ok && !self.present) U.fullscreen(null, false).then(function () { self.giveFocusBack(); });
          });
          U.wakeLock(true);
          this.$nextTick(function () { self.setNum(self.shownText); });
          // (once the view is on the screen — x-show shows it in the next frame, often after Alpine's next tick: a
          // focus() before that is lost. The view starts at its top — the number —, also where it is taller than the
          // screen: a phone at large text, where the focused Draw button would otherwise scroll it out of sight. A
          // focus already inside the view — a key pressed in the frame before — stays where it is)
          U.afterShown(function () { return self.present ? self.$refs.present : null; }, function (view) {
            if (!self.present) return;
            var b = self.$refs.pDraw, to = b && !b.disabled ? b : self.$refs.pClose;
            if (to && !view.contains(document.activeElement)) {
              try { to.focus({ preventScroll: true }); } catch (e) { to.focus(); }
            }
            view.scrollTop = 0;
          });
        },
        /** Presentation mode left: the focus goes back to the button that opened it (Esc, Leave, the browser's own
         *  way out of full screen). Only once the full screen has gone — until then everything else is inert and a
         *  focus() there is lost: after the exit's promise, and again on the fullscreenchange (giveFocusBack). */
        closePresent: function () {
          if (!this.present) return;
          var self = this, leaving = fsEntered && U.isFullscreen();
          this.present = false;
          document.documentElement.classList.remove("rfl-presenting");
          fsEntered = false;
          U.wakeLock(false);
          T.back = lastFocus && document.contains(lastFocus) && !lastFocus.disabled ? lastFocus : this.$refs.presentBtn;
          if (leaving) U.fullscreen(null, false).then(function () { self.giveFocusBack(); });
          else this.giveFocusBack();
        },
        giveFocusBack: function () {
          if (!T.back) return;
          this.$nextTick(function () {
            var b = T.back;
            if (!b || U.isFullscreen()) return;      // (still full screen: the fullscreenchange comes next)
            T.back = null;
            try { b.focus(); } catch (e) { /* (gone) */ }
          });
        },
        /** The keyboard in presentation mode: Space draws (Enter too, unless a button has the focus: it presses that
         *  one), Esc leaves; Tab stays inside. */
        key: function (e) {
          if (!this.present) return;
          var t = e.target, tag = t && t.tagName;
          if (e.key === "Escape" || e.key === "Esc") { e.preventDefault(); this.closePresent(); return; }
          if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
          if (e.key === " " || e.key === "Spacebar") {
            e.preventDefault();
            if (!e.repeat) this.presentDraw();
          } else if (e.key === "Enter" && tag !== "BUTTON") {
            e.preventDefault();
            if (!e.repeat) this.presentDraw();
          } else if (e.key === "Tab") this.trap(e);
        },
        keyUp: function (e) {
          // (a button with the focus would press itself on Space's keyup: Space is the Draw key here)
          if (this.present && (e.key === " " || e.key === "Spacebar")) e.preventDefault();
        },
        presentDraw: function () {
          if (this.canDraw()) this.drawNow();
        },
        trap: function (e) {
          var box = this.$refs.present;
          if (!box) return;
          var list = Array.prototype.filter.call(box.querySelectorAll("button"), function (b) { return !b.disabled && b.offsetParent !== null; });
          if (!list.length) return;
          var first = list[0], lastB = list[list.length - 1], at = list.indexOf(document.activeElement);
          if (e.shiftKey && (at <= 0)) { e.preventDefault(); lastB.focus(); }
          else if (!e.shiftKey && (at === list.length - 1 || at < 0)) { e.preventDefault(); first.focus(); }
        },
      };
    });
  });
})();
