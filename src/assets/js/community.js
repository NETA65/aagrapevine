/* Community pages: What's New, Monthly Digest, Share Kit, Status, 404 (the /monthly/#report editor: report.js).
   Loaded (defer) before Alpine, so components register on "alpine:init".
   Everything here is a progressive enhancement: pages are fully readable
   without JavaScript. User-visible strings come from data-* attributes
   rendered by the templates (never hard-coded here). */
(function () {
  "use strict";
  var GV = window.GV || {};
  var TZ = (window.SITE && window.SITE.tz) || "America/Chicago";

  /* YYYY-MM-DD for a Date in Central time (matches the build-time grouping: GVTime.ymdOf, the build's own) — "" when
     this browser cannot say it (no badge then: never a guess such as the UTC day, already tomorrow in the evening). */
  function ymd(d) {
    return (window.GVTime && window.GVTime.ymdOf(d.getTime(), TZ)) || "";
  }
  function fill(tpl, n) { return String(tpl || "").replace("{n}", n); }
  // What's New: this device's record of its visits ("New since your last visit" — whats-new.njk)
  var SEEN_KEY = "gv-wn-seen";

  document.addEventListener("alpine:init", function () {
    var Alpine = window.Alpine;

    /* ---------------- What's New timeline ----------------
       Days: <li data-day="2026-09-23" data-counts='{"pdf":3}' data-total="5">
       Entries: <li data-kind="pdf" data-rank="0" data-rank-all="2">          */
    Alpine.data("whatsNew", function (opts) {
      opts = opts || {};
      var initialDays = opts.days || 10;
      return {
        filter: "",
        limit: initialDays,
        cap: opts.cap || 6,
        open: {},
        days: [],
        status: "",
        init: function () {
          var self = this;
          // counts/total = timeline ENTRIES (a magazine issue is one entry);
          // icounts/itotal = underlying ITEMS (what the chips and status report).
          var json = function (el, a) { try { return JSON.parse(el.getAttribute(a) || "{}"); } catch (e) { return {}; } };
          this.days = Array.prototype.map.call(this.$el.querySelectorAll("[data-day]"), function (el) {
            return {
              ymd: el.getAttribute("data-day"),
              counts: json(el, "data-counts"), total: Number(el.getAttribute("data-total")) || 0,
              icounts: json(el, "data-icounts"), itotal: Number(el.getAttribute("data-itotal")) || 0,
            };
          });
          // Shareable filtered view: /whats-new/?type=pdf
          var m = /[?&]type=([a-z]+)/.exec(location.search);
          if (m && this.days.some(function (d) { return d.counts[m[1]]; })) this.filter = m[1];
          this.updateStatus();
          this.watchBar();
          this.watchVisit();
        },
        /* "New since your last visit": the page's own script (whats-new.njk, right after the line) keeps this
           device's record of its visits — localStorage SEEN_KEY, { upto, last, base } — and shows the line and the
           "New for you" marks before the feed is drawn. Here: the visit goes on while the page stays open, so
           its time ("last") is also when the page is left or put in the background. Nothing is sent anywhere. */
        watchVisit: function () {
          var touch = function () {
            try {
              var r = JSON.parse(localStorage.getItem(SEEN_KEY));
              if (r && typeof r.last === "number") { r.last = Date.now(); localStorage.setItem(SEEN_KEY, JSON.stringify(r)); }
            } catch (e) { /* no storage: nothing is remembered */ }
          };
          window.addEventListener("pagehide", touch);
          document.addEventListener("visibilitychange", function () { if (document.hidden) touch(); });
        },
        /* The line's buttons. "Mark all as read" (forget false): this visit has seen them — the line and the marks
           go, and the next visit counts from this one. "Forget my last visit" (true): the record goes; the next
           visit is a first one again (nothing to compare with). Said to screen readers; the button that had focus
           is gone, so focus moves to the first day shown (never lost to <body>). */
        sinceDone: function (forget) {
          var box = document.getElementById("wn-since"), css = document.getElementById("wn-since-css");
          try {
            if (forget) localStorage.removeItem(SEEN_KEY);
            else {
              var r = JSON.parse(localStorage.getItem(SEEN_KEY));
              if (r && typeof r === "object") { r.base = null; localStorage.setItem(SEEN_KEY, JSON.stringify(r)); }
            }
          } catch (e) { /* no storage: the line goes all the same */ }
          if (css && css.parentNode) css.parentNode.removeChild(css);
          if (!box) return;
          box.hidden = true;
          this.status = box.getAttribute(forget ? "data-forgot" : "data-read") || "";
          var first = this.matchingDays()[0];
          var head = first && this.$root.querySelector('[data-day="' + first.ymd + '"] .cm-day-head');
          if (head) { head.setAttribute("tabindex", "-1"); head.focus(); }
        },
        /* The sticky filter bar's height while it covers the feed, as --wn-bar-h on <html>: html's
           scroll-padding-top adds it (community.css), so a link that gets keyboard focus — or a jump — never
           lands under the bar. Its chips may wrap onto a second row on a desktop, so it is measured, not
           guessed; 0 while it covers nothing: a window under 40rem tall (it scrolls away), the
           three-column layout (it is the left column), or larger text / relaxed spacing from 64rem
           (it stays in place: community.css). Measured again when its size changes, the window's, or
           a reading setting ("gvlv:prefs": the Aa panel, another tab) — that one may make it sticky
           or not at the same size. */
        watchBar: function () {
          var bar = this.$el.querySelector(".cm-chipbar"), feed = this.$el.querySelector(".cm-wn-feed");
          if (!bar || !feed) return;
          var html = document.documentElement;
          var size = function () {
            var b = bar.getBoundingClientRect(), f = feed.getBoundingClientRect();
            var covers = getComputedStyle(bar).position === "sticky" && b.height > 0 && b.left < f.right && b.right > f.left;
            html.style.setProperty("--wn-bar-h", covers ? Math.ceil(b.height) + "px" : "0px");
          };
          size();
          if (window.ResizeObserver) new ResizeObserver(size).observe(bar);
          window.addEventListener("resize", size);
          // (a frame later: the new data-text / data-spacing styles have applied)
          window.addEventListener("gvlv:prefs", function () { if (window.requestAnimationFrame) requestAnimationFrame(size); else size(); });
        },
        count: function (d) { return this.filter ? d.counts[this.filter] || 0 : d.total; },
        /* Day heading "7 updates": the day's ITEMS of the chosen type (a magazine issue
           counts its stories, like the chips and the status line), all items without a filter. */
        dayLabel: function (day) {
          var d = this.days.find(function (x) { return x.ymd === day; });
          var n = d ? (this.filter ? d.icounts[this.filter] || 0 : d.itotal) : 0;
          return fill(this.$root.getAttribute(n === 1 ? "data-day-one" : "data-day-many"), n);
        },
        matchingDays: function () { var self = this; return this.days.filter(function (d) { return self.count(d) > 0; }); },
        dayShown: function (day) {
          var list = this.matchingDays().slice(0, this.limit);
          for (var i = 0; i < list.length; i++) if (list[i].ymd === day) return true;
          return false;
        },
        entryShown: function (el) {
          var kind = el.getAttribute("data-kind");
          if (this.filter && kind !== this.filter) return false;
          var dayEl = el.closest("[data-day]");
          if (dayEl && this.open[dayEl.getAttribute("data-day")]) return true;
          return Number(el.getAttribute(this.filter ? "data-rank" : "data-rank-all")) < this.cap;
        },
        hiddenIn: function (day) {
          if (this.open[day]) return 0;
          var d = this.days.find(function (x) { return x.ymd === day; });
          return d ? Math.max(0, this.count(d) - this.cap) : 0;
        },
        moreLabel: function (day) { return fill(this.$root.getAttribute("data-more"), this.hiddenIn(day)); },
        /* The button hides itself once the day is open, so keyboard / screen-reader focus
           moves to the first entry it revealed (never lost to <body>). */
        openDay: function (day) {
          var self = this;
          var rankAttr = this.filter ? "data-rank" : "data-rank-all";
          this.open[day] = true;
          this.updateStatus();
          this.$nextTick(function () {
            var dayEl = self.$root.querySelector('[data-day="' + day + '"]');
            if (!dayEl) return;
            var first = Array.prototype.find.call(dayEl.querySelectorAll(".cm-entry"), function (el) {
              return (!self.filter || el.getAttribute("data-kind") === self.filter) && Number(el.getAttribute(rankAttr)) >= self.cap;
            });
            var target = first && first.querySelector(".cm-entry-link");
            if (!target && first) { target = first.querySelector("h3"); if (target) target.setAttribute("tabindex", "-1"); }
            if (!target) { target = dayEl.querySelector(".cm-day-head"); if (target) target.setAttribute("tabindex", "-1"); }
            if (target) target.focus();
          });
        },
        moreDays: function () { return this.matchingDays().length > this.limit; },
        showOlder: function () { this.limit += initialDays; this.updateStatus(); },
        filteredTotal: function () {
          var f = this.filter;
          return this.days.reduce(function (a, d) { return a + (f ? d.icounts[f] || 0 : d.itotal); }, 0);
        },
        /* (since round 50, finders-7) the updates the timeline shows now — of the days shown (limit), the entries the
           filter and each day's fold let through (entryShown) —, each entry counted as its items (data-items: a folded
           magazine issue is its stories, as the day headings and the chips count them) */
        shownTotal: function () {
          var self = this, n = 0;
          this.matchingDays().slice(0, this.limit).forEach(function (d) {
            var dayEl = self.$root.querySelector('[data-day="' + d.ymd + '"]');
            if (!dayEl) return;
            Array.prototype.forEach.call(dayEl.querySelectorAll(".cm-entry"), function (el) {
              if (self.entryShown(el)) n += Number(el.getAttribute("data-items")) || 1;
            });
          });
          return n;
        },
        setFilter: function (k) {
          this.filter = k;
          this.limit = initialDays;
          this.updateStatus();
          try {
            var u = new URL(location.href);
            if (k) u.searchParams.set("type", k); else u.searchParams.delete("type");
            history.replaceState(null, "", u.toString());
          } catch (e) { /* old browser: filter still works */ }
        },
        /* the status screen readers hear (an sr-only live line): "Showing 47 of 140 updates" while older days or a
           day's fold hide some (it said "Showing 140 updates" with 47 on the screen), "Showing 12 updates" when all
           show, "Showing 1 update" for one. Said again when a filter, "Show older days" or a day's "Show N more" changes it. */
        updateStatus: function () {
          var root = this.$root, n = this.filteredTotal(), shown = Math.min(n, this.shownTotal());
          var tpl = shown < n ? root.getAttribute("data-showing-of") : root.getAttribute(n === 1 ? "data-showing-one" : "data-showing");
          this.status = String(tpl || root.getAttribute("data-showing") || "").replace("{shown}", shown).replace("{n}", n);
        },
      };
    });

    /* ---------------- Monthly digest ----------------
       bi: one language or both in the texts — remembered as "gv-digest-bi", the same choice the monthly
       toolkit's "Send it as a message" uses (monthly.js mpMessage).
       stale: the page is last month's edition by now — its data-stale-after instant (midnight Central
       after the month it came out in) has passed: a copy built before the 1st (or a saved or offline one)
       says which edition it is and when the next one comes out. Checked now, every minute (a page left
       open over midnight), and when the page is shown again (a tab brought back to the front, or a page
       restored by the Back button). */
    Alpine.data("digestPage", function () {
      return {
        bi: false,
        more: false,   // phones: "More options" (e-mail, print, steps, previews) — always shown from 1024px
        stale: false,
        init: function () {
          var self = this;
          try { this.bi = localStorage.getItem("gv-digest-bi") === "1"; } catch (e) { /* ignore */ }
          this.$watch("bi", function (v) { try { localStorage.setItem("gv-digest-bi", v ? "1" : "0"); } catch (e) { /* ignore */ } });
          var after = Date.parse(this.$el.getAttribute("data-stale-after") || "");
          var check = function () { self.stale = !isNaN(after) && Date.now() >= after; };
          check();
          setInterval(check, 60000);
          document.addEventListener("visibilitychange", function () { if (!document.hidden) check(); });
          window.addEventListener("pageshow", function (e) { if (e.persisted) check(); });
        },
        src: function (kind) { return "#digest-" + kind + "-" + (this.bi ? "bi" : "one"); },
      };
    });

    /* ---------------- Share kit ---------------- */
    Alpine.data("sharePage", function (lang) {
      return {
        qrLang: lang || "en",
        posterLang: lang || "en",
        init: function () {
          window.addEventListener("afterprint", function () { document.documentElement.removeAttribute("data-print"); });
        },
        printVariant: function (which) {
          document.documentElement.setAttribute("data-print", which);
          // Let the attribute apply before the print dialog snapshots the page.
          setTimeout(function () { window.print(); }, 60);
        },
        downloadPoster: function (btn) { downloadPoster(this.posterLang, btn); },
      };
    });
  });

  /* ---------------- The poster as a picture (/share/, "Download PNG"; round 55) ----------------
     A Letter sheet at 300 dpi, 2550 × 3300, of the language picked, with the picture maker of the Monthly posters
     (html-to-image: assets/vendor/, loaded at first use from the address the button names, data-sw-keep). Never the
     preview itself, whose size, rounded corners and shadow are the page's: a copy of its sheet in a frame of its own
     (community.css .cm-frame-shot), laid out at 2550px — everything on the poster is sized by its frame — beside the
     window, where it moves nothing, is never read out or focused, and is gone once the picture is made. */
  var PNG_W = 2550, PNG_H = 3300;
  var libPromise = null, pngs = {};
  function loadPictureMaker(src) {
    if (window.htmlToImage) return Promise.resolve(window.htmlToImage);
    if (!libPromise) {
      libPromise = new Promise(function (resolve, reject) {
        var s = document.createElement("script");
        s.src = src;
        s.onload = function () { window.htmlToImage ? resolve(window.htmlToImage) : reject(new Error("html-to-image")); };
        s.onerror = function () {
          libPromise = null;
          s.remove();
          var e = new Error("html-to-image failed to load");
          e.notLoaded = true;
          reject(e);
        };
        document.head.appendChild(s);
      });
    }
    return libPromise;
  }
  // The icons and the QR code only point at their drawings (<use href="#i-…">, "#qr-sym-…"), which the picture would
  // not hold: each gets its drawing inside, and its size when the small <svg> has none of its own (the code's).
  function inlineDrawings(root) {
    Array.prototype.forEach.call(root.querySelectorAll("svg > use[href^='#']"), function (u) {
      var sym = document.getElementById(u.getAttribute("href").slice(1)), svg = u.parentNode;
      if (!sym) return;
      if (!svg.getAttribute("viewBox")) svg.setAttribute("viewBox", sym.getAttribute("viewBox"));
      Array.prototype.forEach.call(sym.childNodes, function (n) { svg.insertBefore(n.cloneNode(true), u); });
      svg.removeChild(u);
    });
  }
  // 300 dpi, said in the file (its pHYs chunk: 11811 pixels a meter): a program that places the picture on a page then
  // gives it a Letter sheet, not the 26 inches of 96 dpi. A file that is read otherwise than expected is left as it is.
  var DPI_300 = new Uint8Array([0, 0, 0, 9, 112, 72, 89, 115, 0, 0, 46, 35, 0, 0, 46, 35, 1, 120, 165, 63, 118]);
  function withDpi(blob) {
    return new Response(blob).arrayBuffer().then(function (buf) {
      var d = new DataView(buf), parts = [], from = 0, at = 8, type;
      while (at < buf.byteLength) {
        type = d.getUint32(at + 4);
        if (type === 0x70485973) { parts.push(buf.slice(from, at)); from = at + 12 + d.getUint32(at); } // (its own pHYs goes)
        if (type === 0x49444154) return new Blob(parts.concat(buf.slice(from, at), DPI_300, buf.slice(at)), { type: "image/png" });
        at += 12 + d.getUint32(at);
      }
      return blob;
    }).catch(function () { return blob; });
  }
  function posterPng(v, src) {
    if (pngs[v]) return pngs[v];
    var sheet = document.querySelector('#posters [data-poster="' + v + '"]'), shot = null;
    if (!sheet) return Promise.reject(new Error("no poster"));
    pngs[v] = loadPictureMaker(src).then(function (h2i) {
      var copy = sheet.cloneNode(true);
      // (without Alpine's attributes: the copy stands outside its component, and is always shown)
      ["x-show", "x-cloak", "style"].forEach(function (a) { copy.removeAttribute(a); });
      inlineDrawings(copy);
      shot = document.createElement("div");
      shot.className = "cm-shot cm-no-print";
      shot.setAttribute("aria-hidden", "true");
      shot.setAttribute("inert", "");
      var frame = document.createElement("div");
      frame.className = "cm-frame cm-frame-shot";
      frame.appendChild(copy);
      shot.appendChild(frame);
      document.body.appendChild(shot);
      // the copy's pictures (the logo, the app icon) and the fonts its words use, before anything is drawn
      var ready = Array.prototype.map.call(copy.querySelectorAll("img"), function (i) { return i.decode ? i.decode().catch(function () {}) : null; });
      if (document.fonts && document.fonts.ready) ready.push(document.fonts.ready);
      var opts = { width: PNG_W, height: PNG_H, canvasWidth: PNG_W, canvasHeight: PNG_H, pixelRatio: 1, backgroundColor: "#ffffff" };
      return Promise.all(ready).then(function () { return h2i.getFontEmbedCSS(frame); }).then(function (css) {
        // (the fonts once for both drawings; and the two rounded boxes: Safari 27 lists its computed styles without
        // border-radius, so the picture maker would draw their corners square)
        opts.fontEmbedCSS = css + [".cm-p-logo", ".cm-p-qr"].map(function (c) {
          return c + "{border-radius:" + getComputedStyle(copy.querySelector(c)).borderTopLeftRadius + "}";
        }).join("");
        // (twice: Safari leaves fonts and pictures out of the very first drawing)
        return h2i.toBlob(frame, opts);
      }).then(function () { return h2i.toBlob(frame, opts); });
    }).then(function (blob) {
      if (!blob) throw new Error("empty image");
      if (shot) shot.remove();
      return withDpi(blob);
    }).catch(function (err) {
      if (shot) shot.remove();
      delete pngs[v];
      throw err;
    });
    return pngs[v];
  }
  // Busy without `disabled` (a disabled button loses the keyboard's place): the button ignores clicks until it is done.
  function downloadPoster(v, btn) {
    if (!btn || btn._busy) return;
    var say = function (k) { var m = btn.getAttribute(k); if (m && GV.announce) GV.announce(m); return m; };
    btn._busy = true;
    clearTimeout(btn._back);               // (a tap while it says "Saved")
    btn.setAttribute("aria-busy", "true");
    btn.setAttribute("aria-disabled", "true");
    say("data-working");
    // (on the button itself too — it can take ten seconds and more on a slow phone —, in words shorter than its own and
    // at its own width, so nothing beside it moves)
    var words = btn.querySelector("[data-png-words]"), own = btn._own || (btn._own = words.textContent);
    btn.style.minWidth = btn.getBoundingClientRect().width + "px";
    words.textContent = words.getAttribute("data-png-words");
    posterPng(v, btn.getAttribute("data-sw-keep")).then(function (blob) {
      var a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "neta65-grapevine-lavina-poster-" + (v === "bi" ? "bilingual" : v) + ".png";
      document.body.appendChild(a);
      a.click();
      setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 4000);
      say("data-done");
      words.textContent = words.getAttribute("data-png-saved");
      return 1600;                       // ("Saved" stays on the button for as long as "Copied!" does: app.js GV.copy)
    }).catch(function (err) {
      var offline = (err && err.notLoaded) || navigator.onLine === false;
      words.textContent = own;
      window.alert(say(offline ? "data-failed-offline" : "data-failed"));
      return 0;
    }).then(function (ms) {
      btn._busy = false;
      btn.removeAttribute("aria-busy");
      btn.removeAttribute("aria-disabled");
      btn._back = setTimeout(function () { words.textContent = own; btn.style.minWidth = ""; }, ms);
    });
  }

  /* ---------------- enhancements (no Alpine needed) ---------------- */
  /* ---------------- Status page: sources delayed by now ----------------
     The page is built after every update, and says "OK" for a source whose last good update is recent then. A copy
     that stays up — the updates stopped, or an old, cached or offline copy — would say so for good. So the page holds
     each row's last good update (data-st-row, data-st-state, data-updated) and, for an OK row, its "Delayed" badge
     (data-st-late, hidden; its title's "{n}" the days); once that update is older than the card's data-stale-days
     (the build's own rule: eleventy/filters/community.js STATUS_STALE_DAYS), the row shows "Delayed". While nothing
     failed, the hero's card then shows how many sources are delayed or on hold, with the words, the icon and the
     hero's line the page holds (data-warn-label, data-warn-sr, template[data-st-warn-icon], data-st-sub data-warn) —
     never words of this file. Checked now, every minute, and when the page is shown again. */
  function put(el, v) { if (el && el.textContent !== v) el.textContent = v; }
  function statusAges() {
    var glance = document.querySelector("[data-st-glance]");
    var rows = document.querySelectorAll("[data-st-row]");
    if (!glance || !rows.length) return;
    var days = Number(glance.getAttribute("data-stale-days")) || 3;
    var now = Date.now(), state = {};
    Array.prototype.forEach.call(rows, function (b) {
      var st = b.getAttribute("data-st-state");
      var at = Date.parse(b.getAttribute("data-updated") || "");
      var age = isNaN(at) ? -1 : now - at;
      if (st === "ok" && age > days * 864e5) {
        var ok = b.querySelector("[data-st-ok]"), late = b.querySelector("[data-st-late]");
        if (ok && late) {
          ok.hidden = true;
          late.hidden = false;
          late.title = fill(late.getAttribute("data-tpl"), Math.floor(age / 864e5));
        }
        st = "stale";
      }
      state[b.getAttribute("data-st-row")] = st;   // (each source has two rows: the table's and the phone's)
    });
    var n = 0, failed = 0;
    for (var k in state) {
      if (!Object.prototype.hasOwnProperty.call(state, k)) continue;
      if (state[k] === "failed") failed++;
      else if (state[k] === "stale" || state[k] === "held") n++;
    }
    var was = glance.getAttribute("data-state");
    if (failed || !n || was === "alert" || was === "wait") return;
    var total = glance.getAttribute("data-total") || "";
    put(glance.querySelector(".hero-aside-value"), n + "/" + total);
    put(glance.querySelector(".hero-aside-label"), glance.getAttribute("data-warn-label") || "");
    put(glance.querySelector(".hero-aside-stat .sr-only"), fill(glance.getAttribute("data-warn-sr"), n).replace("{total}", total));
    var icon = glance.querySelector(".hero-aside-state"), tpl = document.querySelector("template[data-st-warn-icon]");
    if (icon && was !== "warn") {
      icon.classList.remove("is-ok");
      icon.classList.add("is-warn");
      if (tpl) icon.innerHTML = tpl.innerHTML;
    }
    var sub = document.querySelector("[data-st-sub]");
    if (sub) put(sub, sub.getAttribute("data-warn") || sub.textContent);
    glance.setAttribute("data-state", "warn");
  }

  function enhance() {
    digestColumns();
    digestPaper();
    digestImages();
    if (document.querySelector("[data-st-glance]")) {
      statusAges();
      setInterval(statusAges, 60000);
      document.addEventListener("visibilitychange", function () { if (!document.hidden) statusAges(); });
      window.addEventListener("pageshow", function (e) { if (e.persisted) statusAges(); });
    }

    // "Today" / "Yesterday" badges on What's New day headings (computed in
    // the browser so a page built yesterday still reads correctly today).
    var wrap = document.querySelector("[data-today]");
    if (wrap) {
      var now = new Date();
      var today = ymd(now), p = today.split("-");
      // the calendar day before today, not "24 hours ago" (the days the clocks change have 23 or 25 hours)
      var yest = /^\d{4}-\d{2}-\d{2}$/.test(today) ? new Date(Date.UTC(+p[0], +p[1] - 1, +p[2] - 1)).toISOString().slice(0, 10) : null;
      document.querySelectorAll("[data-rel-day]").forEach(function (el) {
        var d = el.getAttribute("data-rel-day");
        var label = d === today ? wrap.getAttribute("data-today") : d === yest ? wrap.getAttribute("data-yesterday") : "";
        if (label) el.textContent = label;
      });
    }

    // Copy the text of another element: <button data-copy-from="#id">
    document.addEventListener("click", function (e) {
      var b = e.target.closest("[data-copy-from]");
      if (!b) return;
      e.preventDefault();
      var src = document.querySelector(b.getAttribute("data-copy-from"));
      if (src && GV.copy) GV.copy("value" in src && src.tagName === "TEXTAREA" ? src.value : src.textContent, b);
    });

    // Download a QR <svg> as PNG: <button data-qr-png="#wrapper" data-filename="x.png">
    document.addEventListener("click", function (e) {
      var b = e.target.closest("[data-qr-png]");
      if (!b) return;
      e.preventDefault();
      var holder = document.querySelector(b.getAttribute("data-qr-png"));
      var svg = holder && holder.querySelector("svg");
      if (!svg) return;
      // Whole pixels per QR module, otherwise rows get hairline seams.
      var vb = (svg.viewBox && svg.viewBox.baseVal && svg.viewBox.baseVal.width) || 0;
      var size = vb ? vb * Math.max(1, Math.floor(1200 / vb)) : 1200;
      svgToPng(svg, size, b.getAttribute("data-filename") || "qr-code.png");
    });

    // 404: show the missing address and pre-fill the search box with words
    // from it ("/documents/sponsorship-flyer.pdf" → "documents sponsorship flyer").
    var nf = document.querySelector("[data-nf]");
    if (nf) {
      var base = (window.SITE && window.SITE.base) || "/";
      var path = location.pathname;
      try { path = decodeURIComponent(path); } catch (e) { /* malformed %-escape: use as-is */ }
      if (path.indexOf(base) === 0) path = path.slice(base.length);
      // An event's own page (/events/<its card's anchor>/) whose event has left the events list since: on to the
      // Events page — to that card, should it still be there. Since round 37: a date of a monthly series
      // (/events/ev-recurring-<series>-YYYY-MM-DD/, its date long over) goes on to its series' page
      // (/events/series/<series>/), and a series' page that is gone (no date to come) to the Events page itself.
      var hub = /^((?:es\/)?events\/)series(?:\/[a-z0-9][a-z0-9-]*)?\/?$/.exec(path);
      if (hub) { location.replace(base + hub[1] + location.search); return; }
      var ev = /^((?:es\/)?events\/)([a-z0-9][a-z0-9-]*)\/?$/.exec(path);
      var date = ev && /^ev-recurring-([a-z0-9][a-z0-9-]*?)-\d{4}-\d{2}-\d{2}$/.exec(ev[2]);
      if (date) { location.replace(base + ev[1] + "series/" + date[1] + "/" + location.search); return; }
      if (ev) { location.replace(base + ev[1] + location.search + "#" + ev[2]); return; }
      var words = path.replace(/^es\//, "").replace(/\.[a-z0-9]{2,5}$/i, "")  // any file extension (.html, .php, .pdf …)
        .split(/[\/\-_.+]+/).filter(function (w) { return w && w.length > 2 && !/^(index|grapevine|es|en|www|\d+)$/i.test(w); });
      var q = words.slice(-4).join(" ");
      if (q) document.querySelectorAll("[data-nf-query]").forEach(function (i) { if (!i.value) i.value = q; });
      if (!/404\.html$/.test(location.pathname)) {
        document.querySelectorAll("[data-nf-path]").forEach(function (el) { el.textContent = location.pathname; });
      }
    }
  }

  /* Monthly digest, from 1280px: the newsletter's two newspaper columns (community.css .cm-dg-body) never
     end one with a heading whose first row is in the next. Chromium keeps a heading with what follows by
     itself (break-after: avoid). Safari ignores break-after / break-before: avoid inside CSS columns, and
     Firefox a forced column break too — but all three keep an unbreakable box whole (break-inside: avoid).
     So every section title and sub-heading gets an empty box just before it (.cm-dg-keep, aria-hidden), as
     tall as the run from the heading's top to the bottom of its first row (past an opening line and a
     sub-heading: "Writers…" · its line · "Area 65" · the first story — and on to the line under the list
     when that story is the list's only one) and pulled back up by as much (a
     negative margin; it carries the heading's own top margin): it takes no room, but a column can only hold
     it whole, so the heading goes on to the next column with its first row whenever they would not fit
     together — what Chromium does anyway, and as close as Chromium's two columns end. Likewise a list's last
     row and the line(s) under it ("+ 3 more — See all 8", "See all writers…", which Chromium keeps with the
     list by itself: break-before: avoid): a box before that row (an li, inside the list). The heights are
     measured on a copy of the sections laid out in one column of the columns' width (the same lines,
     nothing split) after each layout change (the fonts, the window's width, "Both languages", the text
     size), in the next frame, never inside the ResizeObserver's own callback. One column (phones, tablets,
     130 %+ text or relaxed spacing) and on paper: the boxes take no room (and print hides them — the paper's own two
     columns, community.css "Digest print", keep a heading with its first row through digestPaper below). */
  function digestColumns() {
    var body = document.querySelector(".cm-dg-body");
    if (!body || !window.ResizeObserver || !window.requestAnimationFrame) return;
    var heads = [].slice.call(body.querySelectorAll(".cm-digest-group > h3, .cm-digest-group > h4"));
    if (!heads.length) return;
    function box(tag, parent, before) {
      var k = document.createElement(tag);
      k.className = "cm-dg-keep";
      k.setAttribute("aria-hidden", "true");
      parent.insertBefore(k, before);
      return k;
    }
    function firstRow(h) {
      for (var n = h.nextElementSibling; n; n = n.nextElementSibling) {
        if (n.classList.contains("cm-dg-keep")) continue;
        if (n.tagName === "UL" || n.tagName === "OL") return n.querySelector("li:not(.cm-dg-keep)");
        if (n.tagName !== "H3" && n.tagName !== "H4" && n.tagName !== "P") return n;
      }
      return null;
    }
    // a list's last row and the last of the lines right under the list
    function tail(p) {
      var rows = p.previousElementSibling.querySelectorAll(":scope > li:not(.cm-dg-keep)"), end = p;
      while (end.nextElementSibling && end.nextElementSibling.tagName === "P") end = end.nextElementSibling;
      return rows.length ? { row: rows[rows.length - 1], end: end } : null;
    }
    var TAILS = ".cm-digest-group > :is(ul, ol) + p";
    var keeps = heads.map(function (h) { return { k: box("div", h.parentNode, h), top: h }; });
    [].forEach.call(body.querySelectorAll(TAILS), function (p) {
      var t = tail(p);
      if (t) keeps.push({ k: box("li", t.row.parentNode, t.row), top: t.row });
    });
    function px(v) { return parseFloat(v) || 0; }
    function set(k, name, v) {
      if (k.style.getPropertyValue(name) === v) return;   // unchanged: no new layout, no new round
      if (v) k.style.setProperty(name, v); else k.style.removeProperty(name);
    }
    function fix() {
      var cs = getComputedStyle(body), n = parseInt(cs.columnCount, 10);
      var tall = keeps.map(function () { return 0; }), top = tall.slice();
      if (cs.display === "block" && n > 1) {
        // A copy of the sections in one column of the columns' width, out of sight beside the body (the body
        // itself is never switched to one column and back: Safari then put the intro and the pointer rows,
        // which span the card, in the wrong places). x-ignore: Alpine leaves the copy alone.
        var w = body.getBoundingClientRect().width - px(cs.borderLeftWidth) - px(cs.borderRightWidth) - px(cs.paddingLeft) - px(cs.paddingRight);
        var copy = document.createElement("div");
        copy.className = "cm-dg-body";
        copy.setAttribute("aria-hidden", "true");
        copy.setAttribute("x-ignore", "");
        copy.style.cssText = "position: absolute; left: 0; top: 0; visibility: hidden; pointer-events: none; display: block; columns: auto; " +
          "box-sizing: content-box; padding: 0; border: 0; width: " + (w - (n - 1) * px(cs.columnGap)) / n + "px";
        [].forEach.call(body.querySelectorAll(".cm-digest-group"), function (g) { copy.appendChild(g.cloneNode(true)); });
        [].forEach.call(copy.querySelectorAll("[id], img[onerror]"), function (e) { e.removeAttribute("id"); e.removeAttribute("onerror"); });
        body.parentNode.insertBefore(copy, body.nextSibling);
        // the copy's runs (each from its top to its end), in the same order as keeps. A heading whose first row is
        // also its list's last row, with a line under the list (a list of one: one writer from Texas, then "See all
        // writers…"), runs on to that line: the row's own box keeps the row with the line, so a heading's box that
        // ended at the row let the row and the line go on to the next column without it (the November 2026 digest,
        // where Safari and Firefox ignore "avoid": "Writers from Area 65 & Texas" and "Elsewhere in Texas" ended the
        // left column at 1280 and 1366px)
        var ends = [];
        [].forEach.call(copy.querySelectorAll(TAILS), function (p) { var t = tail(p); if (t) ends.push(t); });
        var runs = [].map.call(copy.querySelectorAll(".cm-digest-group > h3, .cm-digest-group > h4"), function (t) {
          var row = firstRow(t), end = row;
          ends.forEach(function (x) { if (x.row === row) end = x.end; });
          return [t, end];
        });
        ends.forEach(function (t) { runs.push([t.row, t.end]); });
        keeps.forEach(function (k, i) {
          var a = runs[i] && runs[i][0], b = runs[i] && runs[i][1];
          if (!b || !a.getClientRects().length || !b.getClientRects().length) return;   // hidden ("Both languages" off)
          // the run's end: its last element, or what sticks out of it — the padding that makes a link under a
          // list 24px tall (.tap-link): Safari will not end a column with a line whose link runs past the foot
          var end = b.getBoundingClientRect().bottom;
          [].forEach.call(b.querySelectorAll("a"), function (x) { end = Math.max(end, x.getBoundingClientRect().bottom); });
          // to 1/64px, rounded up (the browsers lay out in 1/64 or 1/60px): never short of the run, never a pixel more
          tall[i] = Math.ceil((end - a.getBoundingClientRect().top) * 64) / 64;
          top[i] = px(getComputedStyle(k.top).marginTop);
        });
        copy.remove();
      }
      keeps.forEach(function (k, i) {
        set(k.k, "--keep", tall[i] ? tall[i] + "px" : "");
        set(k.k, "--keep-mt", tall[i] ? top[i] + "px" : "");
      });
    }
    var queued = false;
    function queue() {
      if (queued) return;
      queued = true;
      requestAnimationFrame(function () { queued = false; fix(); });
    }
    var ro = new ResizeObserver(queue);
    ro.observe(body);
    [].forEach.call(body.querySelectorAll(".cm-digest-group"), function (g) { ro.observe(g); });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(queue);
  }

  /* Monthly digest on paper (two newspaper columns since round 47 — community.css "Digest print"): a section's title
     never alone at the foot of a column or a page, nor a list's last row without the "+ 3 more" under it, nor an
     issue's head without its first highlight. Chromium keeps them together by itself, in columns and pages alike
     (break-after / break-before: avoid); Safari and Firefox ignore "avoid" there but never split a box that must stay
     whole, in a column or a page (break-inside: avoid). So when printing starts (beforeprint — Ctrl+P and
     "Print / save a copy" alike, before any browser lays out the pages; page.pdf too) each such run is COPIED into
     one box (.cm-dg-pk) right where it starts, and the paper shows the copy instead of its parts (.cm-dg-orig): a box
     exactly as tall as the run in the paper's own type and width, at any text size and spacing, whatever the month
     holds (the round-46 review: boxes of a set height in rem fell short of the bulletin's posts, of two-line titles,
     of 130–150 % text and of relaxed spacing). The runs, as digestColumns' for the screen's columns: a title with
     the lines and sub-headings under it and its first row (an issue: its head and first highlight — an issue may
     turn the column or the page between two highlights, li.cm-dg-flow; a list of one: with the lines under it); a list's last
     row with the lines under the list that print (a box after them); each further issue's head with its first
     highlight (a box inside the issue). What goes on after a box loses the top space the box now gives
     (.cm-dg-cont). A copy whose part had something after it gets a hidden stand-in after it, so it is drawn as its
     part (Tailwind's divide-y / space-y — the line and the room under every row but a list's last — and relaxed
     spacing's room under a paragraph: :not(:last-child)); an issue's head and first highlight keep their own box
     (li.cm-dg-top: no line, no room under it — the issue goes on below). The copies keep everything that prints —
     the classes, links, the "Both languages" lines as they are now — but no id; Alpine leaves them alone (x-ignore);
     a picture is a new one that gets its address only once it is in the page, so it stays lazy as the page's own
     (a copied element would download it at once, with Data saver on too) and Chrome's print waits for it; an icon
     is its drawing (the sprite symbol's shapes), not a <use> of it: Firefox prints a <use> made at beforeprint blank. On
     screen the copies never show, and afterprint takes them away. Without JavaScript Chromium's own rules do it
     alone, and an issue stays whole. */
  function digestPaper() {
    var body = document.querySelector(".cm-digest .cm-dg-body");
    if (!body) return;
    var made = [], marked = [];
    function mark(e, cls) { e.classList.add(cls); marked.push([e, cls]); }
    function copy(e, deep) {
      if (e.tagName === "IMG") {
        // a picture: a new one with its attributes but its address (move gives it that once it is in the page) — a
        // copy of the element itself gets its address before loading="lazy" and downloads it at once
        var img = document.createElement("img");
        [].forEach.call(e.attributes, function (a) { if (a.name !== "src" && a.name !== "id") img.setAttribute(a.name, a.value); });
        if (e.hasAttribute("src")) img.setAttribute("data-dg-src", e.getAttribute("src"));
        return img;
      }
      // an icon (<use href="#i-…"> of the page's sprite): its drawing itself, the sprite's <symbol>'s shapes in a <g> —
      // Firefox prints a <use> made at beforeprint blank (the round-47 review: every section title's tile, the locks,
      // the pins in the copies were empty). Only where the symbol's viewBox is its icon's (both 0 0 24 24): the shapes
      // then sit exactly where the <use> drew them; else the <use> is copied as it is
      if (e.localName === "use") {
        var ref = e.getAttribute("href") || e.getAttribute("xlink:href") || "";
        var sym = ref.charAt(0) === "#" ? document.getElementById(ref.slice(1)) : null;
        var svg = e.ownerSVGElement, vb = sym && sym.getAttribute("viewBox");
        if (sym && svg && (!vb || vb === svg.getAttribute("viewBox"))) {
          var g = document.createElementNS("http://www.w3.org/2000/svg", "g");
          [].forEach.call(sym.childNodes, function (n) { g.appendChild(n.nodeType === 1 ? copy(n, true) : n.cloneNode(true)); });
          return g;
        }
      }
      var c = e.cloneNode(false);
      c.removeAttribute("id");
      if (deep) [].forEach.call(e.childNodes, function (n) { c.appendChild(n.nodeType === 1 ? copy(n, true) : n.cloneNode(true)); });
      return c;
    }
    // a part's copy into `into` (already in the page), and the part hidden on paper
    function move(e, into) {
      var c = copy(e, true);
      into.appendChild(c);
      [].forEach.call(c.querySelectorAll("img[data-dg-src]"), function (i) {
        i.setAttribute("src", i.getAttribute("data-dg-src"));
        i.removeAttribute("data-dg-src");
      });
      mark(e, "cm-dg-orig");
    }
    // the hidden stand-in after the last copy in `into` when its part had something after it
    function close(into, part) {
      if (!part.nextElementSibling) return;
      var s = document.createElement(/^(UL|OL)$/.test(into.tagName) ? "li" : "div");
      s.className = "cm-dg-orig";
      into.appendChild(s);
    }
    function box(parent, before) {
      var b = document.createElement("div");
      b.className = "cm-dg-pk";
      b.setAttribute("x-ignore", "");
      parent.insertBefore(b, before);
      made.push(b);
      return b;
    }
    // an empty list like `list` at the end of `into`
    function shell(list, into) { return into.appendChild(copy(list, false)); }
    function rows(list) {
      return [].filter.call(list.children, function (li) { return li.tagName === "LI" && !li.classList.contains("cm-dg-keep"); });
    }
    // the lines right under a list that print ("+ 3 more"; not "See all … on Instagram": .cm-no-print)
    function lines(list) {
      var out = [];
      for (var n = list.nextElementSibling; n && n.tagName === "P"; n = n.nextElementSibling) {
        if (!n.classList.contains("cm-no-print")) out.push(n);
      }
      return out;
    }
    // an issue with highlights: its head and its first highlight (else null)
    function issueParts(li) {
      var head = li.querySelector(":scope > div.flex"), first = li.querySelector(":scope > ul > li");
      return head && first ? [head, first] : null;
    }
    // …copied into `into`; the issue itself may then turn the column or the page between two highlights
    function issueTop(li, parts, into) {
      move(parts[0], into);
      var ul = shell(parts[1].parentNode, into);
      move(parts[1], ul);
      close(ul, parts[1]);
      mark(parts[1].parentNode, "cm-dg-cont");
      mark(li, "cm-dg-flow");
    }
    function clear() {
      made.forEach(function (b) { b.remove(); });
      marked.forEach(function (m) { m[0].classList.remove(m[1]); });
      made = [];
      marked = [];
    }
    function build() {
      clear();
      [].forEach.call(body.querySelectorAll(".cm-digest-group"), function (g) {
        var kids = [].filter.call(g.children, function (k) { return !k.classList.contains("cm-dg-keep"); });
        var issues = g.classList.contains("cm-dg-issues");
        for (var i = 0; i < kids.length; i++) {
          if (kids[i].tagName !== "H3" && kids[i].tagName !== "H4") continue;
          var j = i;
          while (j < kids.length && /^(H3|H4|P)$/.test(kids[j].tagName)) j++;
          var list = kids[j], rs = list && /^(UL|OL)$/.test(list.tagName) ? rows(list) : [];
          if (!rs.length) { i = j; continue; }
          // the title, its lines and sub-headings, and its first row
          var b = box(g, kids[i]);
          for (var k = i; k < j; k++) move(kids[k], b);
          var ul = shell(list, b), parts = issues && issueParts(rs[0]);
          if (parts) {
            var top = ul.appendChild(copy(rs[0], false));
            top.classList.add("cm-dg-top");
            issueTop(rs[0], parts, top);
            mark(rs[0], "cm-dg-cont");
          } else {
            move(rs[0], ul);
            close(ul, rs[0]);
          }
          mark(list, "cm-dg-cont");
          var ls = lines(list), end = list;
          if (rs.length === 1) {
            ls.forEach(function (p) { move(p, b); end = p; });
          } else if (ls.length) {
            // the list's last row and those lines: a box after the last of them
            var last = ls[ls.length - 1], t = box(g, last.nextSibling);
            t.classList.add("cm-dg-pk-tail");
            move(rs[rs.length - 1], shell(list, t));
            ls.forEach(function (p) { move(p, t); });
            close(t, last);
          }
          close(b, end);
          // each further issue: its head and first highlight, in a box inside it
          if (issues) {
            rs.slice(1).forEach(function (li) {
              var ps = issueParts(li);
              if (!ps) return;
              var ib = box(li, ps[0]);
              issueTop(li, ps, ib);
              close(ib, ps[1].parentNode);
            });
          }
          i = j;
        }
      });
    }
    window.addEventListener("beforeprint", build);
    window.addEventListener("afterprint", clear);
  }

  /* Monthly digest on paper: its pictures — the magazines' covers, the writers' photos — wait until the reader scrolls
     near them (loading="lazy"). Printed before that, Chrome fetches the lazy ones itself and waits for them before it
     makes the pages; a picture switched to loading="eager" is no longer lazy, and one still on its way then is NOT
     waited for: it prints as an empty box (a switch on beforeprint did exactly that — the round-46 review). So the
     page's pictures stay lazy until each one is in the browser's memory: a second after the load (never in the way
     of the page's own pictures; not while Data saver hides them — areas/pwa.css: a hidden lazy picture is never
     fetched) each is asked for on its own (new Image(): the same address and referrer policy — a writer's photo from
     another site goes without the page's address, as the page's own), and only once that copy has come back is the
     page's picture switched to eager — arrived, it shows from memory at once, so a later print (Chrome, Firefox,
     Safari) has it; failed (a writer's photo gone from its site), the page's own fails too and its onerror takes its
     frame away, as on screen, instead of an empty frame on paper. One printed before has Chrome's own wait. Printing changes no picture's loading (digestPaper's copies of the
     covers are made as their pictures are: a lazy one stays lazy). */
  function digestImages() {
    var imgs = document.querySelectorAll(".cm-digest img[loading='lazy']");
    if (!imgs.length) return;
    function warm() {
      if (document.documentElement.matches("[data-saver='on']:not(.pwa-imgs)")) return;
      [].forEach.call(imgs, function (img) {
        if (img.getAttribute("loading") !== "lazy" || !img.isConnected) return;
        var copy = new Image(), policy = img.getAttribute("referrerpolicy");
        if (policy) copy.setAttribute("referrerpolicy", policy);
        copy.decoding = "async";
        copy.onload = copy.onerror = function () { if (img.getAttribute("loading") === "lazy") img.setAttribute("loading", "eager"); };
        copy.src = img.src;
      });
    }
    function soon() { setTimeout(warm, 1000); }
    if (document.readyState === "complete") soon(); else window.addEventListener("load", soon);
  }

  function svgToPng(svg, size, filename) {
    var clone = svg.cloneNode(true);
    clone.setAttribute("width", size);
    clone.setAttribute("height", size);
    clone.setAttribute("xmlns", "http://www.w3.org/2000/svg");
    var xml = new XMLSerializer().serializeToString(clone);
    var img = new Image();
    img.onload = function () {
      var c = document.createElement("canvas");
      c.width = c.height = size;
      var ctx = c.getContext("2d");
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(0, 0, size, size);
      ctx.imageSmoothingEnabled = false;
      ctx.drawImage(img, 0, 0, size, size);
      c.toBlob(function (blob) {
        if (!blob) return;
        var a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 800);
      }, "image/png");
    };
    img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(xml);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", enhance); else enhance();
})();
