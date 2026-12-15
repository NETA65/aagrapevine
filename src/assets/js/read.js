/* Area script — Read / Share Your Story / Subscribe / GVR-RLV Corner / About.
   Loaded (defer) after app.js and before Alpine, so components registered on
   "alpine:init" are ready when Alpine starts. No build step, no dependencies.
   All user-visible strings come from the page (data-* attributes rendered from
   src/_i18n/read.json), never from this file. */
(function () {
  "use strict";

  var TZ = (window.SITE && window.SITE.tz) || "America/Chicago";
  function store(key, val) {
    try {
      if (val === undefined) return JSON.parse(localStorage.getItem(key) || "null");
      localStorage.setItem(key, JSON.stringify(val));
    } catch (e) { return null; }
  }
  function fill(tpl, n) { return String(tpl || "").replace("{n}", n); }
  // The recounts below run every minute: a text is written only when it changes, so a screen reader
  // reading the page is never disturbed by the same words written again.
  function setText(el, v) { if (el.textContent !== v) el.textContent = v; }

  /* ------------------------------------------------------------------
     Deadlines: <span data-deadline="2026-10-15" data-t-days="{n} days left"
       data-t-today="…" data-t-tomorrow="…" data-t-past="…">
     The site is rebuilt daily, but a visitor may open a cached page — so the
     "days left" text is recomputed in the visitor's browser (Chicago dates). */
  function todayChicago() {
    var ymd = window.GVTime ? window.GVTime.ymdOf(Date.now(), TZ) : "";      // (central-time.js, the build's own)
    if (ymd) return new Date(ymd + "T12:00:00Z").getTime();
    var d = new Date();
    return Date.UTC(d.getFullYear(), d.getMonth(), d.getDate(), 12);
  }
  function updateDeadlines() {
    var today = todayChicago();
    document.querySelectorAll("[data-deadline]").forEach(function (el) {
      var ymd = el.getAttribute("data-deadline");
      if (!/^\d{4}-\d{2}-\d{2}$/.test(ymd)) return;
      var days = Math.round((new Date(ymd + "T12:00:00Z").getTime() - today) / 864e5);
      var numEl = el.querySelector("[data-days-num]");
      if (numEl) setText(numEl, String(Math.max(0, days)));
      var unitEl = el.querySelector("[data-days-unit]");
      if (unitEl) setText(unitEl, el.getAttribute(days === 1 ? "data-t-unit1" : "data-t-unitn") || unitEl.textContent);
      var txt = days < 0 ? el.getAttribute("data-t-past") : days === 0 ? el.getAttribute("data-t-today")
        : days === 1 ? el.getAttribute("data-t-tomorrow") : fill(el.getAttribute("data-t-days"), days);
      var label = el.querySelector("[data-days-label]") || el;
      if (txt) setText(label, txt);
      var row = el.closest("[data-deadline-row]");
      if (row) row.classList.toggle("is-past", days < 0);
    });
    pickNext(today);
  }
  /* The "Next deadline" boxes (contribute.njk: each magazine's card and #next-deadlines, [data-deadline-next]): the
     build's next deadline, then the next two after it (data-deadline-alt, hidden). The first one not past is shown,
     so a cached, offline or not rebuilt copy moves on to the next deadline instead of "deadline passed · 0 days"
     (round 39). With every one past: the box's "no dated deadline" words (data-deadline-none) when it has them, else
     the last one stays, greyed (is-past). */
  function pickNext(today) {
    document.querySelectorAll("[data-deadline-next]").forEach(function (box) {
      var rows = [], none = null;
      Array.prototype.forEach.call(box.children, function (c) {
        if (c.hasAttribute("data-deadline-none")) none = c;
        else if (c.hasAttribute("data-deadline-row")) rows.push(c);
      });
      if (!rows.length) return;
      var pick = null;
      for (var i = 0; i < rows.length && !pick; i++) {
        var ymd = rows[i].getAttribute("data-deadline");
        if (/^\d{4}-\d{2}-\d{2}$/.test(ymd) && new Date(ymd + "T12:00:00Z").getTime() >= today) pick = rows[i];
      }
      var shown = pick || (none ? null : rows[rows.length - 1]);
      rows.forEach(function (r) { if (r.hidden !== (r !== shown)) r.hidden = r !== shown; });
      if (none && none.hidden !== !!shown) none.hidden = !!shown;
    });
  }

  /* ------------------------------------------------------------------
     "See who from our Area got published" card (/read/ and /contribute/): the numbers are
     counted when the site is built, so recount the "last N days" window here with the
     visitor's date (Central time) — the same rule as
     /published/: story day >= today − N days. Each number carries one date per writer
     (data-dates: that writer's newest story) and each name chip its writer's date (data-date).
     Writers can only leave the window, so this only ever hides or lowers what the server drew:
     no Area 65 writer left → the "none from our Area" text and the Texas list; no Texas writer
     left → the plain text and no numbers. */
  function ymdToday() {
    return new Date(todayChicago()).toISOString().slice(0, 10);
  }
  function ymdMinus(ymd, days) {
    var p = ymd.split("-");
    return new Date(Date.UTC(+p[0], +p[1] - 1, +p[2] - days)).toISOString().slice(0, 10);
  }
  function recountSpot(root) {
    var days = parseInt(root.getAttribute("data-spot-days"), 10);
    if (!(days > 0)) return;
    var cutoff = ymdMinus(ymdToday(), days);
    var n = { area: 0, texas: 0 };
    root.querySelectorAll("[data-spot-n]").forEach(function (dd) {
      var key = dd.getAttribute("data-spot-n"), c = 0;
      (dd.getAttribute("data-dates") || "").split(" ").forEach(function (d) { if (d && d >= cutoff) c++; });
      n[key] = c;
      setText(dd, String(c));
      var box = dd.parentNode, dt = box.querySelector("dt");
      if (dt) setText(dt, dt.getAttribute(c === 1 ? "data-one" : "data-many") || dt.textContent);
      box.hidden = !c;
    });
    root.querySelectorAll("[data-spot-list] [data-date]").forEach(function (li) {
      li.hidden = li.getAttribute("data-date") < cutoff;
    });
    var list = n.area ? "area" : "texas";
    root.querySelectorAll("[data-spot-list]").forEach(function (el) {
      el.hidden = el.getAttribute("data-spot-list") !== list || !el.querySelector("[data-date]:not([hidden])");
    });
    var nums = root.querySelector("[data-spot-nums]");
    if (nums) nums.hidden = !n.texas;
    var mode = !n.texas ? "nodata" : !n.area ? "none_area" : "main";
    root.querySelectorAll("[data-spot-text]").forEach(function (el) { el.hidden = el.getAttribute("data-spot-text") !== mode; });
  }
  function recountSpots() {
    document.querySelectorAll("[data-spot-days]").forEach(function (root) {
      try { recountSpot(root); } catch (e) { /* keep the server-rendered card */ }
    });
  }

  /* ------------------------------------------------------------------
     Share your story › "Next workshops" ([data-ws-list]): each row carries the moment its workshop
     ends ([data-cm-expire="ISO"], the same attribute as /events/ — committee.js is not loaded here).
     The page is built once a day, so a workshop that has ended hides itself, and the list with it
     when none is left — but never under the reader: a row that holds keyboard focus (its link) waits
     until focus leaves it, then goes (app.js GV.expire's rule). */
  function expireWorkshops() {
    var now = Date.now(), active = document.activeElement;
    document.querySelectorAll("[data-ws-list]").forEach(function (list) {
      var left = 0;
      list.querySelectorAll("[data-cm-expire]").forEach(function (el) {
        var t = Date.parse(el.getAttribute("data-cm-expire"));
        if (!(t && t <= now)) { left++; return; }
        if (!el.hidden && active && active !== document.body && el.contains(active)) {
          left++;
          if (!el.__wsExpireWait) {                  // try again once focus has moved on
            el.__wsExpireWait = true;
            el.addEventListener("focusout", function () {
              el.__wsExpireWait = false;
              setTimeout(expireWorkshops, 0);
            }, { once: true });
          }
          return;
        }
        el.hidden = true;
      });
      list.hidden = !left;
    });
  }

  /* ------------------------------------------------------------------
     "Did you know? / ¿Sabías que…?" (About, /gvr/: macros/question.njk): the build writes the next days'
     questions (eleventy/filters/booth.js dailyQuestions: { from, days: [[id …] …], items }); today's are the
     list of today's Central day — counted from `from`, so a page built days ago still changes every day. Past
     its last day (a page kept for offline use for longer) it goes round its days again — a day's list was made
     for an earlier day then, so dailyList leaves out each question outside its own from / until dates (a row about
     an event that is over) on the visitor's day; a clock set before `from` gets the first day. → the index of the
     day to show (0 with no days). */
  function dayIndex(from, today, n) {
    var re = /^\d{4}-\d{2}-\d{2}$/;
    if (!(n > 0) || !re.test(from || "") || !re.test(today || "")) return 0;
    var utc = function (s) { var p = s.split("-"); return Date.UTC(+p[0], +p[1] - 1, +p[2]); };
    var d = Math.round((utc(today) - utc(from)) / 864e5);
    return d < 0 ? 0 : d % n;
  }
  function dailyList(data, today) {
    if (!data || !Array.isArray(data.days) || !data.days.length || !data.items) return [];
    var ids = data.days[dayIndex(data.from, today, data.days.length)] || [];
    var day = /^\d{4}-\d{2}-\d{2}$/.test(today || "") ? today : "";
    return ids.map(function (id) { return data.items[id]; }).filter(function (it) {
      return !!it && typeof it.text === "string" && it.text !== "" &&
        !(day && typeof it.from === "string" && it.from > day) && !(day && typeof it.until === "string" && it.until < day);
    });
  }

  document.addEventListener("alpine:init", function () {
    var Alpine = window.Alpine;

    /* ---------------- Read page: publication filter + older issues ---------------- */
    Alpine.data("readPage", function (cfg) {
      cfg = cfg || {};
      return {
        pub: "all",
        older: [],
        loading: false,
        failed: false,
        remaining: Number(cfg.remaining) || 0,
        init: function () {
          var self = this;
          var saved = store("read-pub");
          // Remember the visitor's publication filter — only while the filter chips are on the page.
          if (cfg.chips && (saved === "gv" || saved === "lv")) this.pub = saved;
          // Arriving via "#gv-current" / "#lv-current": never hide the issue the visitor asked for.
          var h = (location.hash || "").replace("#", "");
          if (/^(gv|lv)-current$/.test(h) && !this.show(h.slice(0, 2))) this.pub = "all";
          // The same on the page: the hero's "This month's Grapevine" / "Current La Viña" buttons sit
          // outside this component, so a document-level listener catches them (and any other link to
          // #gv-current / #lv-current). When the saved filter hides that magazine, show both again,
          // then scroll to it once Alpine has shown it (x-show reveals on the next frame).
          document.addEventListener("click", function (e) {
            if (e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
            var a = e.target && e.target.closest ? e.target.closest('a[href^="#"]') : null;
            var id = a ? a.getAttribute("href").slice(1) : "";
            if (!/^(gv|lv)-current$/.test(id) || self.show(id.slice(0, 2))) return;   // visible: the normal jump works
            e.preventDefault();
            if (location.hash !== "#" + id) { try { history.pushState(null, "", "#" + id); } catch (err) { /* file:// etc. */ } }
            self.reveal(id);
          });
          window.addEventListener("hashchange", function () {
            var id = (location.hash || "").replace("#", "");
            if (/^(gv|lv)-current$/.test(id) && !self.show(id.slice(0, 2))) self.reveal(id);
          });
        },
        reveal: function (id) {
          this.pub = "all";
          var tries = 0;
          (function go() {
            var el = document.getElementById(id);
            if (!el) return;
            if (!el.getClientRects().length && tries++ < 20) { requestAnimationFrame(go); return; }
            el.scrollIntoView({ block: "start" });
          })();
        },
        show: function (p) { return this.pub === "all" || this.pub === p; },
        setPub: function (p) { this.pub = p; store("read-pub", p); },
        // Site-relative asset path ("/assets/cache/…") → URL that respects the site's base path.
        // a site file gets the site's base path; an https address (a cover from the committee's Drive:
        // the filter cmDriveCovers, read-archive.11ty.js) stays as it is
        assetUrl: function (p) { return p && !/^https:\/\//.test(p) && window.GV && window.GV.url ? window.GV.url(p) : p; },
        visibleCount: function () {
          var self = this, n = 0;
          (cfg.counts || []).forEach(function (c) { if (self.show(c)) n++; });
          this.older.forEach(function (i) { if (self.show(i.pub)) n++; });
          return n;
        },
        // A second tap while loading just waits for the same fetch — and a stalled connection doesn't keep it
        // waiting for good: a server that hasn't ANSWERED (the response's headers) within 20 s counts as failed
        // ("Couldn't load…", and the button works again). Only that wait is timed, never the download, which a slow
        // phone connection may need longer for (as search.js kit.fetchJson). No AbortController: waits as before.
        loadOlder: function () {
          var self = this;
          if (self.loading || !cfg.json) return;
          self.loading = true; self.failed = false;
          var ctrl = typeof window.AbortController === "function" ? new window.AbortController() : null;
          var timer = ctrl ? setTimeout(function () { ctrl.abort(); }, 20000) : 0;
          var opts = { cache: "no-cache" };
          if (ctrl) opts.signal = ctrl.signal;
          fetch(window.GV ? window.GV.url(cfg.json) : cfg.json, opts)
            .then(function (r) { clearTimeout(timer); if (!r.ok) throw new Error(r.status); return r.json(); },
                  function (e) { clearTimeout(timer); throw e; })
            .then(function (data) {
              self.older = (data && data.issues) || [];
              self.remaining = 0;
            })
            .catch(function () { self.failed = true; })
            .then(function () { self.loading = false; });
        },
      };
    });

    /* ---------------- GVR / RLV first-steps checklist (saved in this browser) ---------------- */
    Alpine.data("gvrChecklist", function (key, total) {
      return {
        key: key || "gvr-checklist-v1",
        total: Number(total) || 0,
        done: {},
        init: function () { this.done = store(this.key) || {}; },
        toggle: function (id) {
          var d = Object.assign({}, this.done);
          if (d[id]) delete d[id]; else d[id] = true;
          this.done = d;
          store(this.key, d);
        },
        isDone: function (id) { return !!this.done[id]; },
        count: function () { return Object.keys(this.done).length; },
        pct: function () { return this.total ? Math.round((this.count() / this.total) * 100) : 0; },
        reset: function () { this.done = {}; store(this.key, {}); },
      };
    });

    /* ---------------- "Did you know?": the booth's question of the day (dayIndex above) ----------------
       Tap an answer (a true or false, or one of a question's choices) or "Show the answer" (a sentence to
       complete): the answer, its explanation and source appear and the keyboard goes to them, so a screen reader
       reads them; "Another question" (the day's next one, up to its last) brings the keyboard back to the new
       question. The answers stay on screen once given (aria-disabled), marked with an icon and words. Nothing is
       stored: no score, no streak. The words come from the card (data-t-*). */
    Alpine.data("dailyQuestion", function () {
      var root = null;   // the card (kept out of Alpine's reactive data: a DOM element)
      // the card's question / answer box (inside the <template x-if>: $refs do not reach them), focused once it is
      // on screen — x-show shows an element on the next animation frame, after $nextTick (readPage.reveal's wait)
      function focusOn(sel, tries) {
        var el = root && root.querySelector(sel);
        if (!el) return;
        if (!el.getClientRects().length && (tries || 0) < 20) {
          requestAnimationFrame(function () { focusOn(sel, (tries || 0) + 1); });
          return;
        }
        el.focus();
      }
      return {
        list: [],
        i: 0,
        picked: null,
        shown: false,
        t: {},
        init: function () {
          var el = (root = this.$el), src = el.querySelector("script[data-dyk]"), data = null;
          try { data = JSON.parse(src ? src.textContent : "null"); } catch (e) { data = null; }
          this.list = dailyList(data, ymdToday());
          var t = {};
          ["true", "false", "gv", "lv", "both", "source"].forEach(function (k) { t[k] = el.getAttribute("data-t-" + k) || ""; });
          this.t = t;
        },
        cur: function () { return this.list[this.i] || null; },
        // a true or false: True, then False; a question: its choices; a sentence to complete: none
        options: function () {
          var it = this.cur();
          if (!it) return [];
          if (it.type === "truefalse") return [this.t["true"], this.t["false"]];
          return it.type === "quiz" && Array.isArray(it.choices) ? it.choices : [];
        },
        isRight: function (k) {
          var it = this.cur();
          if (!it || k === null || k === undefined) return false;
          return it.type === "truefalse" ? (k === 0) === (it.correct === true) : k === it.correct;
        },
        pubName: function () { var it = this.cur(); return it ? this.t[it.pub] || this.t.both : ""; },
        pubClass: function () { var it = this.cur(); return it && it.pub === "lv" ? "badge-lv" : it && it.pub === "gv" ? "badge-gv" : "badge-vine"; },
        answer: function (k) {
          if (this.shown) return;
          this.picked = k;
          this.reveal();
        },
        reveal: function () {
          this.shown = true;
          this.$nextTick(function () { focusOn(".read-dyk-fb", 0); });
        },
        more: function () { return this.shown && this.i < this.list.length - 1; },
        another: function () {
          if (!this.more()) return;
          this.i++;
          this.picked = null;
          this.shown = false;
          this.$nextTick(function () { focusOn(".read-dyk-q", 0); });
        },
      };
    });

    /* ---------------- GVR / RLV corner › "Pass it on" (#pass-it-on) ----------------
       The announcement and the welcome message are shown as they are copied (x-ref="announce" / "welcome": their
       lines as written — the welcome's meeting date is rolled on by app.js GV.meetingLines, so a copy says the next
       one); Copy (GV.copy: "Copied!" on the button and for a screen reader), Share (the device's own share sheet,
       only where there is one) and Print: one of the page's print-only sheets ("announce": the half-sheet,
       "handover") — html[data-print="gvr-…"] while the print dialog is open (read.css), as the share kit does. */
    Alpine.data("gvrPass", function () {
      return {
        canShare: !!(navigator && navigator.share),
        init: function () {
          window.addEventListener("afterprint", function () {
            var r = document.documentElement;
            if (/^gvr-/.test(r.getAttribute("data-print") || "")) r.removeAttribute("data-print");
          });
        },
        // the text as it is copied: each line trimmed, at most one empty line in a row
        text: function (ref) {
          var el = this.$refs[ref];
          if (!el) return "";
          return String(el.textContent || "").split("\n").map(function (l) { return l.replace(/\s+/g, " ").trim(); })
            .join("\n").replace(/\n{3,}/g, "\n\n").trim();
        },
        copy: function (ref, btn) { if (window.GV) window.GV.copy(this.text(ref), btn); },
        share: function (ref, btn) { if (window.GV) window.GV.share({ text: this.text(ref) }, btn); },
        print: function (which) {
          document.documentElement.setAttribute("data-print", "gvr-" + which);
          // Let the attribute apply before the print dialog takes its picture of the page.
          setTimeout(function () { window.print(); }, 60);
        },
      };
    });
  });

  /* ------------------------------------------------------------------
     "Add to my calendar" beside each story deadline (/contribute/: contribute.njk dlCalMenu, a <details
     class="cm-menu ct-dl-cal">): its .ics button downloads the deadline as /deadlines.ics has it (app.js GV.ics — the
     same UID and words, the reminder at 9 AM the day before). Bound on each button, not through the document:
     Chromium drops a download started from a document-level click (committee.js bindIcsButtons). One menu open at a
     time; a click elsewhere, a link chosen or Escape closes it (Escape: focus back on its button) — as committee.js
     does on its pages. A deadline that passes while the page is open loses its menu (read.css: .is-past). */
  function bindDeadlineCals() {
    document.querySelectorAll("[data-dl-ics]").forEach(function (b) {
      if (b._dlBound) return;
      b._dlBound = true;
      b.addEventListener("click", function (e) {
        e.preventDefault();
        try { if (window.GV && window.GV.ics) window.GV.ics(JSON.parse(b.getAttribute("data-dl-ics"))); } catch (err) { /* malformed data */ }
        var d = b.closest("details");
        if (d) d.removeAttribute("open");
      });
    });
  }
  function closeDlMenus(except) {
    document.querySelectorAll("details.ct-dl-cal[open]").forEach(function (d) { if (d !== except) d.removeAttribute("open"); });
  }
  document.addEventListener("click", function (e) {
    var menu = e.target && e.target.closest ? e.target.closest("details.ct-dl-cal") : null;
    closeDlMenus(menu);
    if (menu && e.target.closest(".cm-menu-panel a")) setTimeout(function () { menu.removeAttribute("open"); }, 0);
  });
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    var open = document.querySelector("details.ct-dl-cal[open]");
    if (open) { open.removeAttribute("open"); var s = open.querySelector("summary"); if (s) s.focus(); }
  });
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", bindDeadlineCals);
  else bindDeadlineCals();

  /* ------------------------------------------------------------------
     /read/'s earlier issues hold their first few stories in the page (eleventy/filters/read.js SSR_ROWS); an
     issue's "Show all N stories" button (data-read-more = the issue's id, data-json = /read-archive.json) adds the
     rest under them from the file's `more` (src/pages/read-archive.11ty.js) — or, when the page and the file come
     from different builds, from the file's older issues (`issues`: the stories after the ones the page holds) —
     each row a copy of the page's
     <template id="read-row-tpl"> filled in with plain DOM (the story lists are x-ignore: no Alpine in there). The
     file is fetched once for every issue (moreJson). While it loads the button says so; if it can't be read, the
     button says so and works again. Once the rows are in, the button goes and focus moves to the first new story
     (its title link), so the keyboard goes on from there. Every value goes in as text, never as HTML. */
  var moreJson = null;
  function readMoreData(url) {
    if (!moreJson) {
      moreJson = fetch(window.GV && window.GV.url ? window.GV.url(url) : url, { cache: "no-cache" })
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
        .catch(function (e) { moreJson = null; throw e; });
    }
    return moreJson;
  }
  function storyRow(tpl, a, is) {
    var li = tpl.content.firstElementChild.cloneNode(true);
    var f = function (k) { return li.querySelector('[data-f="' + k + '"]'); };
    var link = li.querySelector("a");
    var mag = is.pub === "lv" ? "La Viña" : "Grapevine";
    link.href = /^https?:\/\//.test(a.u || "") ? a.u : "#";
    var title = f("t");
    title.textContent = a.t || "";
    if (a.tl) title.setAttribute("lang", a.tl);
    title.classList.add(is.pub === "lv" ? "group-hover:text-lv" : "group-hover:text-gv");
    if (a.o) {
      f("o").textContent = a.o;
      if (a.ol) f("o").setAttribute("lang", a.ol);
      if (!a.m) { f("mt").remove(); f("orig").removeAttribute("title"); }
    } else f("orig").remove();
    if (a.a) f("a").textContent = String(f("a").getAttribute("data-t") || "{name}").replace("{name}", a.a);
    else f("a").remove();
    if (a.f !== 1) f("free").remove();
    if (a.f !== 0) f("sub").remove();
    if (!a.a && a.f !== 1 && a.f !== 0) f("meta").remove();
    var share = li.querySelector(".read-share");
    share.setAttribute("data-share", link.href);
    share.setAttribute("data-share-title", a.o || a.t || "");
    share.setAttribute("data-share-text", "— " + mag + (is.ls ? ", " + is.ls : ""));
    share.setAttribute("aria-label", (share.getAttribute("data-t") || "") + ": " + (a.t || ""));
    return li;
  }
  document.addEventListener("click", function (e) {
    var b = e.target && e.target.closest ? e.target.closest("[data-read-more]") : null;
    if (!b || b.getAttribute("aria-busy") === "true") return;
    var tpl = document.getElementById("read-row-tpl");
    var list = b.closest("[x-ignore], details");
    list = list && list.querySelector("[data-read-rows]");
    if (!tpl || !tpl.content || !list) return;
    var label = b._label || (b._label = b.innerHTML);
    b.setAttribute("aria-busy", "true");
    b.textContent = b.getAttribute("data-t-loading") || "…";
    readMoreData(b.getAttribute("data-json")).then(function (data) {
      var id = b.getAttribute("data-read-more");
      var is = data && data.more && data.more[id], items = is && is.items;
      // (the page and the file from different builds — a page kept offline, a file saved at another time: the issue
      //  may have moved on into the file's older issues, with all its stories — the ones after those the page holds)
      if (!Array.isArray(items) && data && Array.isArray(data.issues)) {
        is = data.issues.filter(function (x) { return x && x.id === id; })[0];
        items = is && Array.isArray(is.items) ? is.items.slice(list.children.length) : null;
      }
      // (in neither: the next tap asks for the file again)
      if (!Array.isArray(items)) { moreJson = null; throw new Error("no rows"); }
      var first = null;
      items.forEach(function (a) {
        var li = storyRow(tpl, a, is);
        if (!first) first = li;
        list.appendChild(li);
      });
      var p = b.parentNode;
      if (p && p.parentNode) p.parentNode.removeChild(p);
      var fl = first && first.querySelector("a");
      if (fl) fl.focus();
    }).catch(function () {
      b.removeAttribute("aria-busy");
      b.innerHTML = label;
      b.insertAdjacentText("beforeend", " — " + (b.getAttribute("data-t-failed") || ""));
    });
  });

  function refresh() { updateDeadlines(); recountSpots(); expireWorkshops(); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", refresh);
  else refresh();
  // A page left open: every minute (a workshop that has just ended goes, as on /events/ and the home page;
  // past midnight the days left and the writers' window move on), and when the page is shown again (a tab
  // brought back to the front, or a page restored by the Back button).
  setInterval(refresh, 60000);
  document.addEventListener("visibilitychange", function () { if (document.visibilityState === "visible") refresh(); });
  window.addEventListener("pageshow", function (e) { if (e.persisted) refresh(); });
})();

/* ---------- (since round 50) ctCv: Share your story's sections drawn as they are reached ----------
   /contribute/ (contribute.njk .ct-cv, areas/read.css): from "What you can send" down, a section far from the screen is
   skipped (content-visibility) and counts a guessed height until it is drawn. A smooth scroll to a place among or below
   them crossed them and ended above or below it as they were drawn on the way at their real heights. So, for a jump
   there, every section is drawn (html.ct-cv-all) before the browser works out where to go — an address with #… sets the
   class in the page itself (before the sections are laid out); a link on the page or a #… typed in later set it here —,
   and it goes once the page has settled: 2 s after the page has loaded (1.5 s after a later jump), and no scrolling for
   300 ms. Each section keeps the height it was drawn at ("auto"), so taking the class off moves nothing. (The Shop does
   the same: shop.js cvJump.) Nothing to do on a page without such sections (/read/ …). */
(function () {
  "use strict";
  var ALL = "ct-cv-all", root = document.documentElement;
  if (!root || !root.classList || !document.querySelector || !window.addEventListener || !document.querySelector(".ct-cv")) return;
  function byHash(h) {
    try { return h && h.length > 1 ? document.getElementById(decodeURIComponent(h.slice(1))) : null; } catch (e) { return null; }
  }
  function inOrBelow(t) {
    var first = document.querySelector(".ct-cv");
    return !!(first && t && (first === t || first.contains(t) ||
      (typeof first.compareDocumentPosition === "function" && (first.compareDocumentPosition(t) & 4))));
  }
  var scrolledAt = 0;
  window.addEventListener("scroll", function () { scrolledAt = Date.now(); }, { passive: true });
  function settle(wait) {
    clearTimeout(root.__ctCv);
    root.__ctCv = setTimeout(function later() {
      if (Date.now() - scrolledAt < 300) { root.__ctCv = setTimeout(later, 300); return; }
      root.classList.remove(ALL);
    }, wait);
  }
  function drawFor(t) {
    if (!inOrBelow(t)) return false;
    root.classList.add(ALL);
    settle(1500);
    return true;
  }
  if (root.classList.contains(ALL)) {
    if (document.readyState === "complete") settle(2000);
    else window.addEventListener("load", function () { settle(2000); });
  }
  // a link on the page (the page nav, "Record your story" …): the class goes on before the browser follows it
  document.addEventListener("click", function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a[href^="#"]') : null;
    var t = a && byHash(a.getAttribute("href"));
    if (t) drawFor(t);
  });
  // a #… typed in later, or Back / Forward between two: the place is taken again once every section is drawn
  window.addEventListener("hashchange", function () {
    var t = byHash(location.hash);
    if (t && !root.classList.contains(ALL) && drawFor(t)) requestAnimationFrame(function () { t.scrollIntoView({ block: "start" }); });
  });
})();
