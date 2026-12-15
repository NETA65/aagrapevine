/* Shop page (/shop/) + the home page's Book of the Month teaser.
   Loaded with `defer` after app.js and BEFORE Alpine, so the Alpine component below is registered
   in time (alpine:init). No dependencies besides Alpine (the countdown is plain JS).

   1. Offer countdown — any element with data-shop-offer data-ends="YYYY-MM-DD" (the last day of the
      offer, in the site's time zone). Inside it:
        [data-shop-days]   text redrawn from its templates: data-t-many="{n} days left",
                           data-t-tomorrow="Ends tomorrow", data-t-last="Last day!" — counting to its own
                           data-shop-ends="YYYY-MM-DD YYYY-MM-DD" when it has them (the first one not over yet:
                           the home teaser shows both books, whose offers can end on different days)
        [data-shop-live]   shown while the offer runs
        [data-shop-ended]  shown (hidden attribute removed) once the offer is over
      The build renders the same text for the build day, so without JavaScript the page still reads right
      (the site is rebuilt daily, and the sync drops an offer once it has ended).
   2. shopSubs — the subscription price switch (publication × region radio groups). Without JavaScript
      the switch stays hidden (x-cloak) and every publication's U.S. prices show. ?pub=lv preselects.
   3. shopCost — "What it would cost" (#group-cost, in "Subscribe your home group"): the magazine, format, term
      and number of copies → the total at the store's volume price, a month (and a year), and while AA
      Grapevine's notice of a price change is up, the price from its day. The page holds the plans as numbers
      (#shop-cost-data: eleventy/filters/shop.js shopCost); GV.shopQuote does the sums here, by the clock, so a
      page built — or saved for offline use — the day before a price change is right on the day. "Print an
      information sheet" prints #shop-sheet alone (html[data-shop-print]: shop.css) in English, Spanish or both.
      Nothing is kept or sent: the choices live in the page. Without JavaScript the card links the stores.
   4. GV.shopArtGone — a store's banner that can't load leaves its card (the offers' onerror); a link's section
      below it is brought back into view if the page was still on its way there.
   5. shopBooks — the books' filter (#books: publication × kind, chips with aria-pressed) and fold (each store's first
      titles, then "Show all"); the cards are shown by shop.css from the wrapper's data-pub / data-kind / data-folding
      and each group's data-open. Without JavaScript the chips and buttons stay hidden and every book shows.
   6. (since round 50) cvJump / cvSettle — the sections from the Book of the Month down are drawn only near the screen
      (shop.css .shop-cv, content-visibility), each at a guessed height until then; a jump to a place among or below
      them draws them all for the jump (html.shop-cv-all), and the class goes once the page has settled. */
(function () {
  "use strict";
  var TZ = (window.SITE && window.SITE.tz) || "America/Chicago";
  var GV = window.GV || (window.GV = {});

  function todayYmd() {
    return (window.GVTime && window.GVTime.ymdOf(Date.now(), TZ)) || new Date().toISOString().slice(0, 10);   // (central-time.js)
  }
  function dayDiff(a, b) {
    var pa = a.split("-").map(Number), pb = b.split("-").map(Number);
    return Math.round((Date.UTC(pb[0], pb[1] - 1, pb[2]) - Date.UTC(pa[0], pa[1] - 1, pa[2])) / 864e5);
  }

  function updateOffers() {
    var today = todayYmd();
    var offers = document.querySelectorAll("[data-shop-offer][data-ends]");
    for (var i = 0; i < offers.length; i++) {
      var el = offers[i];
      var ends = el.getAttribute("data-ends");
      if (!/^\d{4}-\d{2}-\d{2}$/.test(ends)) continue;
      var n = dayDiff(today, ends);
      var ended = n < 0;
      el.classList.toggle("is-ended", ended);
      var live = el.querySelectorAll("[data-shop-live]");
      for (var j = 0; j < live.length; j++) live[j].hidden = ended;
      var gone = el.querySelectorAll("[data-shop-ended]");
      for (var k = 0; k < gone.length; k++) gone[k].hidden = !ended;
      if (ended) continue;
      var days = el.querySelectorAll("[data-shop-days]");
      for (var d = 0; d < days.length; d++) {
        var s = days[d];
        var m = n;
        var each = (s.getAttribute("data-shop-ends") || "").split(" ");
        for (var e = 0; e < each.length; e++) {
          if (!/^\d{4}-\d{2}-\d{2}$/.test(each[e])) continue;
          var left = dayDiff(today, each[e]);
          if (left >= 0 && left < m) m = left;
        }
        var txt = m === 0 ? s.getAttribute("data-t-last") : m === 1 ? s.getAttribute("data-t-tomorrow") : (s.getAttribute("data-t-many") || "").replace("{n}", m);
        if (txt && s.textContent !== txt) s.textContent = txt;
        s.classList.toggle("is-urgent", m <= 3);
      }
    }
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", updateOffers);
  else updateOffers();
  // A page left open past midnight (or brought back from the background) catches up.
  setInterval(updateOffers, 60 * 1000);
  document.addEventListener("visibilitychange", function () { if (!document.hidden) updateOffers(); });

  /* ---------------- 4. A store's banner that can't load ---------------- */
  // Its onerror (src/pages/shop.njk) calls this: the banner leaves its card. A link to a section below it
  // (/shop/#offers-holiday-gifts-2026, #subscriptions …) scrolls there smoothly, to the spot worked out with the
  // banner still in place; the banner leaving on the way would put the section under the header. So the section is
  // brought back into view — unless the reader has scrolled, tapped or typed since (never pulled away from where
  // they went). Once the page is where the link put it the browser keeps it there by itself: nothing moves.
  var readerMoved = false;
  ["wheel", "touchstart", "pointerdown", "keydown"].forEach(function (ev) {
    document.addEventListener(ev, function () { readerMoved = true; }, { passive: true, once: true, capture: true });
  });
  GV.shopArtGone = function (img) {
    var art = img && img.closest && img.closest(".shop-offer-art");
    if (!art) return;
    var target = null;
    try { target = location.hash.length > 1 ? document.getElementById(decodeURIComponent(location.hash.slice(1))) : null; } catch (e) { target = null; }
    var below = target && (art.compareDocumentPosition(target) & 4);   // Node.DOCUMENT_POSITION_FOLLOWING
    art.remove();
    if (!below || readerMoved) return;
    cvJump(target);
    var behavior = GV.reducedMotion && GV.reducedMotion() ? "auto" : "smooth";
    try { target.scrollIntoView({ behavior: behavior, block: "start" }); } catch (e) { target.scrollIntoView(); }
  };

  /* ---------------- 6. The sections drawn as they are reached (since round 50) ----------------
     shop.css .shop-cv: from the Book of the Month down, a section far from the screen is skipped (content-visibility)
     and counts a guessed height until it is drawn. A smooth scroll to a place among or below them crossed them and
     ended above or below it as they were drawn on the way at their real heights. So, for a jump there, every section is
     drawn (html.shop-cv-all) before the browser works out where to go — an address with #… sets the class in the page
     itself (shop.njk, before the sections are laid out); a link on the page, a #… typed in later or a banner that
     could not load (shopArtGone) set it here —, and it goes once the page has settled: 2 s after the page has loaded
     (1.5 s after a later jump), and no scrolling for 300 ms. Each section keeps the height it was drawn at ("auto"),
     so taking the class off moves nothing; the sections far from the screen are skipped again. */
  var CV_ALL = "shop-cv-all";
  var root = document.documentElement;
  // only on the Shop itself (the home page's Book of the Month teaser loads this file too), in a browser that has it all
  var cvOn = !!(root && root.classList && document.querySelector && window.addEventListener && document.querySelector(".shop-cv"));
  function inOrBelowCv(target) {
    var first = cvOn ? document.querySelector(".shop-cv") : null;
    return !!(first && target && (first === target || first.contains(target) ||
      (typeof first.compareDocumentPosition === "function" && (first.compareDocumentPosition(target) & 4))));
  }
  var scrolledAt = 0;
  if (cvOn) window.addEventListener("scroll", function () { scrolledAt = Date.now(); }, { passive: true });
  function cvSettle(wait) {
    clearTimeout(root.__shopCv);
    root.__shopCv = setTimeout(function later() {
      if (Date.now() - scrolledAt < 300) { root.__shopCv = setTimeout(later, 300); return; }
      root.classList.remove(CV_ALL);
    }, wait);
  }
  function cvJump(target) {
    if (!inOrBelowCv(target)) return false;
    root.classList.add(CV_ALL);
    cvSettle(1500);
    return true;
  }
  if (cvOn && root.classList.contains(CV_ALL)) {
    if (document.readyState === "complete") cvSettle(2000);
    else window.addEventListener("load", function () { cvSettle(2000); });
  }
  // a link on the page (the page nav, "Gift subscriptions", a book's "Book of the Month" chip …): the class goes on
  // before the browser follows it (this runs first: the link's own scroll comes after its click listeners)
  if (cvOn) document.addEventListener("click", function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a[href^="#"]') : null;
    if (!a || a.getAttribute("href").length < 2) return;
    var t = null;
    try { t = document.getElementById(decodeURIComponent(a.getAttribute("href").slice(1))); } catch (err) { t = null; }
    if (t) cvJump(t);
  });
  // a #… typed in later, or Back / Forward between two: the browser has already set off with the guessed heights,
  // so the place is taken again once every section is drawn
  if (cvOn) window.addEventListener("hashchange", function () {
    var t = null;
    try { t = location.hash.length > 1 ? document.getElementById(decodeURIComponent(location.hash.slice(1))) : null; } catch (err) { t = null; }
    if (t && !root.classList.contains(CV_ALL) && cvJump(t)) {
      requestAnimationFrame(function () { t.scrollIntoView({ block: "start" }); });
    }
  });

  /* ---------------- 3. What it would cost ---------------- */
  var MAX_COPIES = 999;
  function round2(n) { return Math.round(n * 100) / 100; }
  function at(iso) { var t = Date.parse(iso || ""); return isNaN(t) ? null : t; }
  // A plan's state at `now` (ms): from an announced change's day on (`after`), else the one the page was built with.
  function stateAt(plan, now) {
    var t = plan.after ? at(plan.after.at) : null;
    return t !== null && now >= t ? plan.after : plan.now;
  }
  // The store's volume tier for n copies ({ min, max — null: "or more" —, price }), or null.
  function tierFor(vol, n) {
    for (var i = 0; vol && i < vol.length; i++) {
      if (n >= vol[i].min && (!vol[i].max || n <= vol[i].max)) return vol[i];
    }
    return null;
  }
  // Does a window { from, until } (ISO instants, either may be empty) hold `now`?
  function inWindow(w, now) {
    if (!w) return false;
    var f = at(w.from), u = at(w.until);
    return (f === null || now >= f) && (u === null || now < u);
  }
  // What of the plans the clock decides at `now` — each one's state (stateAt) and its two windows (next, none): the
  // only things of a quote that move with the clock. Two instants with the same key give the same quotes.
  function clockKey(plans, now) {
    var k = "";
    for (var i = 0; i < plans.length; i++) {
      var p = plans[i];
      k += (stateAt(p, now) === p.after ? "a" : "n") + (inWindow(p.next, now) ? "x" : "-") + (inWindow(p.none, now) ? "o" : "-");
    }
    return k;
  }

  /** What `copies` copies of one plan (shopCost's plans[]) cost at `now` (ms) → { copies (1–999), months, unit (the
   *  price of one copy: the volume price when the store lists one for that many), tier, note ("vol": a volume price ·
   *  "novol": none listed for this plan or this many · "later": the price AA Grapevine announced stands in for the
   *  store's, whose volume prices are the store's to say · ""), total, perMonth, perYear, since (the change's dates
   *  while its announced price stands in), next ({ price, total, vol, date } — the announced price, while the notice
   *  is up and its day still ahead), none (the notice's dates: it names no price for this plan) }. */
  function quote(plan, copies, now) {
    var n = Math.floor(Number(copies));
    n = n >= 1 ? Math.min(n, MAX_COPIES) : 1;
    var st = stateAt(plan, now);
    var tier = n > 1 ? tierFor(st.vol, n) : null;
    var unit = tier ? tier.price : st.price;
    var total = round2(unit * n);
    var nx = inWindow(plan.next, now) ? plan.next : null;
    return {
      copies: n,
      months: plan.months,
      unit: unit,
      tier: tier,
      note: tier ? "vol" : n < 2 ? "" : plan.hasVol && !st.vol ? "later" : "novol",
      total: total,
      perMonth: round2(total / plan.months),
      perYear: round2(total * 12 / plan.months),
      since: st.subst ? st.date : null,
      next: nx ? { price: nx.price, total: round2(nx.price * n), vol: plan.hasVol && n > 1, date: nx.date } : null,
      none: inWindow(plan.none, now) ? plan.none.date : null,
    };
  }
  GV.shopQuote = quote;

  function money(v, locale) {
    try {
      return new Intl.NumberFormat(locale || "en-US", { style: "currency", currency: "USD" }).format(v);
    } catch (e) {
      return "$" + Number(v).toFixed(2);
    }
  }
  function fill(tpl, vars) {
    return String(tpl || "").replace(/\{(\w+)\}/g, function (m, k) { return vars[k] !== undefined && vars[k] !== null ? vars[k] : m; });
  }

  /** A quote in words, in one language L ("en" | "es"; s: shopCost's s[L]) — the calculator's result and each
   *  language's part of the information sheet. */
  function words(q, plan, s, L) {
    var m = function (v) { return money(v, s.locale); };
    var term = s.term[plan.months] || "";
    var copies = q.copies === 1 ? s.copies_one : fill(s.copies_n, { n: q.copies });
    var range = q.tier ? fill(q.tier.max ? s.range : s.range_plus, { a: q.tier.min, b: q.tier.max }) : "";
    var note = q.note === "vol" ? fill(s.note_vol, { range: range }) : q.note ? s["note_" + q.note] : "";
    var next = "";
    if (q.next) {
      next = q.copies === 1 ? fill(s.next_one, { date: q.next.date[L], price: m(q.next.price) })
        : fill(s.next_many, { date: q.next.date[L], price: m(q.next.price), total: m(q.next.total), copies: copies });
      if (q.next.vol) next += " " + s.next_vol;
    }
    return {
      mag: s.mag[plan.pub],
      plan: s.type[plan.type] + " · " + term,
      desc: s.desc[plan.pub + "." + plan.type] || "",
      count: String(q.copies),
      copies: copies,
      total: m(q.total),
      totalFor: plan.months === 1 ? s.each_month : fill(s.for_term, { term: term }),
      perMonth: plan.months > 1 ? fill(s.per_month, { amount: m(q.perMonth) }) : "",
      perYear: plan.months !== 12 ? fill(s.per_year, { amount: m(q.perYear) }) : "",
      unit: q.copies > 1 ? fill(s.unit, { price: m(q.unit) }) + (note ? " (" + note + ")" : "") : "",
      unitAmt: m(q.unit) + (note ? " (" + note + ")" : ""),
      since: q.since ? fill(s.since, { date: q.since[L] }) : "",
      next: next,
      none: q.none ? fill(s.next_none, { date: q.none[L] }) : "",
      store: fill(s.store, { store: plan.pub === "lv" ? "aalavina.org" : "aagrapevine.org" }),
      order: fill(s.order, { store: String(plan.url || "").replace(/^https?:\/\/(www\.)?/, "") }),
    };
  }
  GV.shopQuoteWords = words;

  document.addEventListener("alpine:init", function () {
    /* x-data="shopSubs({ first: 'gv', avail: { gv: ['us','ca','intl'], lv: [...] } })" */
    window.Alpine.data("shopSubs", function (cfg) {
      cfg = cfg || {};
      var avail = cfg.avail || {};
      return {
        pub: cfg.first || "gv",
        region: "us",
        init: function () {
          try {
            var want = new URLSearchParams(window.location.search).get("pub");
            if (want && avail[want]) this.pub = want;
          } catch (e) {}
          this.fixRegion();
          var self = this;
          this.$watch("pub", function () { self.fixRegion(); });
        },
        has: function (r) { return (avail[this.pub] || []).indexOf(r) !== -1; },
        fixRegion: function () {
          var list = avail[this.pub] || [];
          if (list.length && list.indexOf(this.region) === -1) this.region = list.indexOf("us") !== -1 ? "us" : list[0];
        },
        show: function (p, r) { return this.pub === p && this.region === r; },
      };
    });

    /* x-data="shopBooks({ n: { gv: { book: 38, set: 3, other: 1 }, lv: { … } }, fold: 8, shown: '{n} shown',
       none: 'No “{kind}” at the {mag} store.', mags: { gv, lv }, kinds: { book, set, other } })" — the books (#books):
       * the filter: pub ("all" | "gv" | "lv") and kind ("all" | "book" | "set" | "other") go on the wrapper's
         data-pub / data-kind, and shop.css shows the matching cards (no work per card); `none`: a choice with nothing
         in it, said on the page (with a button back to every kind) and in the live line;
       * the fold (review of round 40: 59 cards before the subscription prices are ten phone screens): `folding` (the
         wrapper's data-folding) shows each store's first `fold` titles — since round 50 in whole rows, so 5 to 8 by
         the grid's width (shop.css) — while every kind shows, `open[pub]` (its
         group's data-open) all of that store's — toggle, the "Show all" buttons. An address that names a card
         (/shop/#book-gv-gv22: the site search) folds nothing — the browser is already there —, and one that comes
         later (hashchange) opens that card's store, clears a filter that hides it and brings it into view.
       `said`: how many are shown now, for the polite live line. */
    window.Alpine.data("shopBooks", function (cfg) {
      cfg = cfg || {};
      var n = cfg.n || {};
      var fold = Number(cfg.fold) || 0;
      return {
        pub: "all",
        kind: "all",
        said: "",
        none: "",
        folding: false,
        open: { gv: false, lv: false },
        init: function () {
          var self = this, root = this.$el;
          var target = function () {
            var id = "";
            try { id = decodeURIComponent((location.hash || "").slice(1)); } catch (e) { id = ""; }
            var el = id ? document.getElementById(id) : null;
            var group = el && el !== root && root.contains(el) ? el.closest(".shop-books-pub") : null;
            return group ? { el: el, pub: group.getAttribute("data-pub") } : null;
          };
          this.folding = fold > 0 && !target();
          // (since round 50) the fold is in whole rows, so how many titles show depends on the grid's columns: a window
          // made narrower or wider, or a phone turned, shows another number — the live line is counted again (once it
          // has said something; the same number again changes nothing, so nothing is read out twice)
          if (typeof window.ResizeObserver === "function" && root && root.nodeType === 1) {
            new window.ResizeObserver(function () { if (self.said && !self.none) self.say(); }).observe(root);
          }
          window.addEventListener("hashchange", function () {
            var hit = target();
            if (!hit) return;
            self.open[hit.pub] = true;
            if (self.pub !== "all" && self.pub !== hit.pub) self.pub = "all";
            if (self.kind !== "all" && hit.el.getAttribute("data-kind") !== self.kind) self.kind = "all";
            self.say();
            self.$nextTick(function () { hit.el.scrollIntoView({ block: "start" }); });
          });
        },
        setPub: function (p) { this.pub = p; this.say(); },
        setKind: function (k) { this.kind = k; this.say(); },
        toggle: function (p, btn) {
          this.open[p] = !this.open[p];
          this.say();
          // folding again: the button moves up with the store's last shown title — keep it in view
          if (!this.open[p] && btn) {
            this.$nextTick(function () {
              var r = btn.getBoundingClientRect();
              if (r.top < 0 || r.bottom > window.innerHeight) btn.scrollIntoView({ block: "nearest" });
            });
          }
        },
        say: function () {
          var total = 0, self = this;
          Object.keys(n).forEach(function (p) {
            if (self.pub !== "all" && self.pub !== p) return;
            Object.keys(n[p] || {}).forEach(function (k) { if (self.kind === "all" || self.kind === k) total += Number(n[p][k]) || 0; });
          });
          this.none = total ? "" : String(cfg.none || "")
            .replace("{kind}", (cfg.kinds || {})[this.kind] || this.kind)
            .replace("{mag}", (cfg.mags || {})[this.pub] || this.pub);
          if (this.none) { this.said = this.none; return; }
          // (since round 50) how many show is counted on the page once it is drawn: the fold is in whole rows, so it
          // depends on the grid's width (shop.css — 5, 6, 7 or 8 titles a store), which only the browser knows
          var root = this.$root;
          this.$nextTick(function () {
            var cards = root.querySelectorAll(".shop-bk"), shown = 0;
            for (var i = 0; i < cards.length; i++) if (cards[i].getClientRects().length) shown++;
            self.said = String(cfg.shown || "{n}").replace("{n}", shown);
          });
        },
      };
    });

    /* x-data="shopCost('en')" — the calculator and its information sheet (#group-cost; the plans: #shop-cost-data).
       pub / type / months / copies: the choice (the page language's magazine, print, 1 year, 1 copy to start;
       ?pub=lv preselects, as for the price switch); sheet: the sheet's language ("en" | "es" | "both"). */
    window.Alpine.data("shopCost", function (lang) {
      var cfg = {};
      try { cfg = JSON.parse((document.getElementById("shop-cost-data") || {}).textContent || "{}") || {}; } catch (e) { cfg = {}; }
      var plans = cfg.plans || [], S = cfg.s || {};
      var L0 = lang === "es" ? "es" : "en";
      var find = function (pub, type, months) {
        for (var i = 0; i < plans.length; i++) {
          var p = plans[i];
          if (p.pub === pub && (type === undefined || p.type === type) && (months === undefined || p.months === months)) return p;
        }
        return null;
      };
      return {
        lang: L0,
        pub: (cfg.pubs || [])[0] || "gv",
        type: "print",
        months: 12,
        copies: 1,
        sheet: L0,
        now: Date.now(),
        init: function () {
          var self = this;
          try {
            var want = new URLSearchParams(window.location.search).get("pub");
            if (want && find(want)) this.pub = want;
          } catch (e) {}
          this.fix();
          this.$watch("pub", function () { self.fix(); });
          this.$watch("type", function () { self.fix(); });
          // a page left open past midnight (the day of a price change) catches up — `now` moves only when that
          // changes a quote (clockKey): every change of it redraws the sum, and the sum is a live region
          // (aria-live), so a screen reader would say the same total again every minute
          var tick = function () {
            var t = Date.now();
            if (clockKey(plans, t) !== clockKey(plans, self.now)) self.now = t;
          };
          setInterval(tick, 60 * 1000);
          document.addEventListener("visibilitychange", function () { if (!document.hidden) tick(); });
        },
        hasType: function (t) { return !!find(this.pub, t); },
        hasTerm: function (m) { return !!find(this.pub, this.type, m); },
        // a format or a term this magazine does not sell (La Viña's print has no monthly plan): the nearest one it does
        fix: function () {
          var i;
          if (!find(this.pub, this.type)) {
            for (i = 0; i < (cfg.types || []).length; i++) if (find(this.pub, cfg.types[i])) { this.type = cfg.types[i]; break; }
          }
          var m = Number(this.months);
          if (!find(this.pub, this.type, m)) {
            var p = find(this.pub, this.type, 12) || find(this.pub, this.type);
            if (p) this.months = p.months;
          } else if (m !== this.months) this.months = m;
        },
        // the number field once it is left: a whole number of copies, 1 to 999 (the sums already read it so)
        tidy: function () {
          var n = Math.floor(Number(this.copies));
          this.copies = n >= 1 ? Math.min(n, MAX_COPIES) : 1;
        },
        plan: function () { return find(this.pub, this.type, Number(this.months)); },
        w: function (L) {
          var p = this.plan(), s = S[L];
          return p && s ? words(quote(p, this.copies, this.now), p, s, L) : {};
        },
        // "Volume prices from 2 copies" under the number, for a plan the store lists them for
        volHint: function () {
          var p = this.plan(), s = S[this.lang], st = p && stateAt(p, this.now);
          return st && st.vol && st.vol.length && s ? fill(s.vol_hint, { n: st.vol[0].min }) : "";
        },
        // the information sheet alone, on paper or as a PDF (html[data-shop-print]: shop.css; afterwards the page
        // is as it was — Chrome and Firefox say "afterprint", Safari's print() returns once it is done)
        print: function () {
          var root = document.documentElement, was = document.title, p = this.plan(), s = S[this.sheet === "es" ? "es" : "en"];
          root.setAttribute("data-shop-print", this.sheet);
          if (p && s) document.title = s.sheet_title + " — " + s.mag[p.pub];   // the file name "Save as PDF" suggests
          var done = function () { root.removeAttribute("data-shop-print"); document.title = was; window.removeEventListener("afterprint", done); };
          window.addEventListener("afterprint", done);
          this.$nextTick(function () { setTimeout(function () { window.print(); if (!("onafterprint" in window)) done(); }, 60); });
        },
      };
    });
  });
})();
