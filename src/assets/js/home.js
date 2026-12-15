/* Home page behaviour — NETA 65 Grapevine / La Viña.
   Loaded (defer) after app.js and before Alpine, so components register on alpine:init.

   - homeMeeting: live countdown to the next committee meeting (the card in the hero from
     1024px and the one under the hero on smaller screens — one of them is displayed). If the
     last site build is older than the meeting (e.g. the daily build failed for a few days),
     it works out the next date itself from the meeting rule, so the card is never out of date —
     with that date's guest speaker, or none. The next Grapevine Meeting's compact card (round 30:
     index.njk gvmCard, under the committee meeting's) uses it too, with its series' rule (its first
     date, `starts`, in data-rule) and data-first: "First meeting" (isFirst) while it shows that date.
   - homePlayer: the featured episode's audio player, which keeps the same saved places as Listen's player
     (media.js — this device only): an episode goes on where it stopped, a finished one says "Played", and
     "Continue listening: <title> — 23 min left" offers the last one left part-way (wherever it was started)
     and loads it into the player (load; play(el) does the same for any link that carries an episode's data-*).
   - Daily quote: "Today" / "Yesterday" next to each quote (Central time), the link name for a quote
     that is not today's ("Today's quote on …"), and on phones the button that shows the other
     magazine's quote.
   The hero art (hero-canvas.js, loaded by base.njk) sizes itself; nothing to do here. */
(function () {
  "use strict";
  var TZ = (window.SITE && window.SITE.tz) || "America/Chicago";

  function locale() {
    var lang = (window.GV && window.GV.lang) || document.documentElement.lang || "en";
    return lang === "es" ? "es-US" : "en-US";
  }

  // Same wording as the server-side filters (homeMeetingDate + homeTimeRange): the time with the site's own
  // helper (GVTime.timeRange, the build's clockRange), so a meeting that ends after midnight reads
  // "10:00 PM – 1:00 AM CDT", never Intl's "10/21/2026, 10:00 PM CDT – 10/22/2026, 1:00 AM CDT".
  function meetingLabels(start, end) {
    var loc = locale(), out = { date: "", time: "" }, T = window.GVTime;
    try {
      out.date = new Intl.DateTimeFormat(loc, { weekday: "long", month: "long", day: "numeric", timeZone: TZ }).format(start);
      if (loc === "es-US") out.date = out.date.charAt(0).toUpperCase() + out.date.slice(1);
      var tf = new Intl.DateTimeFormat(loc, { hour: "numeric", minute: "2-digit", timeZone: TZ, timeZoneName: "short" });
      if (T && T.timeRange) out.time = T.timeRange(start, end && end > start ? end : start, loc, TZ);
      else out.time = end && end > start && tf.formatRange ? tf.formatRange(start, end) : tf.format(start);
      if (window.GV && GV.esMeridiem) out.time = GV.esMeridiem(out.time); // "p. m." like the rest of the site (no-op in English)
    } catch (e) { /* very old browser: keep the server text */ }
    return out;
  }

  // "2026-10-21" — the meeting's calendar date in Central time (a 7 PM meeting is
  // already the next day in UTC, which made the file name look a day off).
  function localYmd(ms) {
    return (window.GVTime && window.GVTime.ymdOf(ms, TZ)) || new Date(ms).toISOString().slice(0, 10);
  }

  /* ---------- the episode player's saved places: Listen's own (src/assets/js/media.js) — keep the two in step ----------
     gv:audio:pos   { episodeId: [seconds (-1 = finished), savedAt] }, at most 150 (the oldest go)
     gv:audio:last  the last episode played: { id, t, a, art, du, sh, u, at } (for "Continue listening")
     Same keys and rules as media.js persist() / lastResume(): finished = within 20 s of the end; a place is kept
     from 5 s in; "Continue listening" = the last episode, more than 30 s in, played in the last 60 days. */
  var K_POS = "gv:audio:pos", K_LAST = "gv:audio:last", MAX_POS = 150;
  function lsJson(k) { try { return JSON.parse(window.localStorage.getItem(k)); } catch (e) { return null; } }
  function lsSet(k, v) { try { window.localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode / quota */ } }
  function positions() { var o = lsJson(K_POS); return o && typeof o === "object" && !Array.isArray(o) ? o : {}; }
  function savePosition(id, val) {
    var map = positions(), ids;
    map[id] = [val, Date.now()];
    ids = Object.keys(map);
    if (ids.length > MAX_POS) {
      ids.sort(function (a, b) { return ((map[b] && map[b][1]) || 0) - ((map[a] && map[a][1]) || 0); });
      ids.slice(MAX_POS).forEach(function (x) { delete map[x]; });
    }
    lsSet(K_POS, map);
  }
  function safeUrl(u) { u = String(u || ""); return /^(https?:\/\/|\/(?!\/))/i.test(u) ? u : ""; }
  function lastResume() {
    var last = lsJson(K_LAST);
    if (!last || typeof last !== "object" || !last.id || !safeUrl(last.a)) return null;
    var p = positions()[last.id];
    if (!Array.isArray(p) || !(p[0] > 30)) return null;
    if (last.at && Date.now() - last.at > 60 * 864e5) return null;
    return { id: String(last.id), t: String(last.t || ""), a: safeUrl(last.a), art: safeUrl(last.art), du: Number(last.du) || 0,
             sh: String(last.sh || ""), u: safeUrl(last.u), pos: p[0] };
  }
  /* 1938 → "32 min", 4000 → "1 h 07 min" (media.js mins); 1938 → "32:18" (media.js clock) */
  function pad(n) { return n < 10 ? "0" + n : String(n); }
  function mins(sec) {
    sec = Math.round(Number(sec) || 0);
    if (sec <= 0) return "";
    var m = Math.max(1, Math.round(sec / 60));
    return m < 60 ? m + " min" : Math.floor(m / 60) + " h " + pad(m % 60) + " min";
  }
  function clock(sec) {
    sec = Math.max(0, Math.floor(Number(sec) || 0));
    var h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
    return h ? h + ":" + pad(m) + ":" + pad(s) : m + ":" + pad(s);
  }
  /* An episode as the player saves it, from an element's data-* (the <audio> = the featured one; a "More
     episodes" play button = its own) */
  function epOf(ds) {
    return { id: ds.id || "", t: ds.title || "", a: safeUrl(ds.src), art: safeUrl(ds.img), du: Number(ds.du) || 0, sh: ds.sh || "", u: safeUrl(ds.u) };
  }

  document.addEventListener("alpine:init", function () {
    var Alpine = window.Alpine;

    /* The card's guest speaker: data-speakers='[{ "ymd": "2027-01-20", "name": "Rick W.", "topic": "…" }]' (the
       speakers to come: eleventy/filters/committee.js cmSpeakers) and data-speaker-tpl="Guest speaker: {name}" —
       once the card rolls on to the next date, THAT date's speaker (none on a date without one), also in the
       calendar entry: data-cal-desc + "Guest speaker: Rick W. — “…”." + data-cal-loc (the link to join).
       data-first="2027-01-06" (a series' first date, the Grapevine Meeting's card): isFirst while the card shows
       that date ("First meeting"), false once it has rolled on; without it, never. */
    Alpine.data("homeMeeting", function () {
      var speakers = [], speakerTpl = "{name}", first = "";
      return {
        start: 0, end: 0, d: 0, h: 0, m: 0, s: 0,
        live: false, ready: false, rule: null, dateLabel: "", timeLabel: "",
        speaker: null, speakerLine: "", isFirst: false,

        init: function () {
          var ds = this.$el.dataset;
          try { this.rule = JSON.parse(ds.rule || "null"); } catch (e) { this.rule = null; }
          try { speakers = JSON.parse(ds.speakers || "[]"); } catch (e) { speakers = []; }
          if (!Array.isArray(speakers)) speakers = [];
          speakerTpl = ds.speakerTpl || "{name}";
          first = /^\d{4}-\d{2}-\d{2}$/.test(ds.first || "") ? ds.first : "";
          this.start = Date.parse(ds.start) || 0;
          this.end = Date.parse(ds.end) || (this.start ? this.start + 3600e3 : 0);
          // Start from the server-rendered text so nothing flickers.
          this.dateLabel = this.$refs.date ? this.$refs.date.textContent.trim() : "";
          this.timeLabel = this.$refs.time ? this.$refs.time.textContent.trim() : "";
          this.setSpeaker();
          this.tick();
          var self = this;
          this._timer = setInterval(function () { self.tick(); }, 1000);
          this.ready = true;
        },
        destroy: function () { clearInterval(this._timer); },

        // Move on to the next meeting once this one has ended.
        advance: function () {
          if (!this.rule || !window.GV || !window.GV.nextMeeting) return;
          var n = window.GV.nextMeeting(this.rule);
          if (!n || n.end.getTime() <= Date.now()) return;
          this.start = n.start.getTime();
          this.end = n.end.getTime();
          var l = meetingLabels(n.start, n.end);
          if (l.date) this.dateLabel = l.date;
          if (l.time) this.timeLabel = l.time;
          this.setSpeaker();
        },

        // the guest speaker of the date the card shows (its Central-time day), or none — and whether that date is
        // the series' first (data-first)
        setSpeaker: function () {
          var ymd = this.start ? localYmd(this.start) : "", sp = null;
          for (var i = 0; i < speakers.length; i++) if (speakers[i] && speakers[i].ymd === ymd && speakers[i].name) sp = speakers[i];
          this.speaker = sp ? { name: String(sp.name), topic: String(sp.topic || "") } : null;
          this.speakerLine = sp ? speakerTpl.replace("{name}", sp.name) : "";
          this.isFirst = !!first && ymd === first;
        },

        /* (since round 50, a11y-10) With motion reduced — the device's setting or the Aa panel's "Reduce", read at
           every tick (the panel can change it while the page is open) — the countdown moves once a minute: the seconds
           tile is hidden (areas/home.css) and its number stays put, so nothing on the page changes every second. The
           tick still runs every second, so the minutes and "live" change on time (as /meetings/' countdown:
           committee.js cmMeeting). */
        tick: function () {
          var now = Date.now();
          if (this.end && now >= this.end) this.advance();
          this.live = !!this.start && now >= this.start && now < this.end;
          var diff = Math.max(0, this.start - now);
          var calm = window.GV && typeof window.GV.reducedMotion === "function" ? window.GV.reducedMotion()
            : !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
          this.d = Math.floor(diff / 864e5);
          this.h = Math.floor((diff % 864e5) / 36e5);
          this.m = Math.floor((diff % 36e5) / 6e4);
          if (!calm) this.s = Math.floor((diff % 6e4) / 1e3);
        },

        pad: function (n) { return n < 10 ? "0" + n : String(n); },

        addToCalendar: function () {
          if (!window.GV || !window.GV.ics || !this.start) return;
          var ds = this.$root.dataset; // $el would be the clicked button here
          // the meeting in a line, that date's guest speaker and topic ("Guest speaker: Rick W. — “…”.", the words of
          // its calendar text on /events/; a name alone ends in its initial's period), then the link to join; the
          // entry's own link is the meeting's section, /meetings/#committee-meeting (data-cal-url)
          var sp = this.speaker ? this.speakerLine + (this.speaker.topic ? " — “" + this.speaker.topic + "”." : "") : "";
          window.GV.ics({
            title: ds.calTitle, description: [ds.calDesc, sp, ds.calLoc].filter(Boolean).join(" "), location: ds.calLoc, url: ds.calUrl || ds.calLoc,
            start: new Date(this.start), end: new Date(this.end),
            // Same UID as the Events page / calendar feed use for this meeting, so adding it
            // twice updates the entry instead of duplicating it.
            uid: "ev-committee-" + localYmd(this.start) + (locale() === "es-US" ? "-es" : "") + "@neta65-gvlv",
            filename: "neta65-grapevine-committee-" + localYmd(this.start),
          });
        },
      };
    });

    Alpine.data("homePlayer", function () {
      return {
        current: "", playing: false, title: "", meta: "",
        ep: null, // what the player holds, as it is saved ({ id, t, a, art, du, sh, u } — epOf)
        started: false, // played since the page opened (only then is a place saved)
        want: 0, // where the next file starts, once its length is known (its saved place)
        saved: {}, // id → seconds (-1 = finished): this device's places, Listen's too
        resume: null, // "Continue listening" (lastResume), until something plays here
        lastSave: 0,

        init: function () {
          this.title = this.$refs.title ? this.$refs.title.textContent.trim() : "";
          this.meta = this.$refs.meta ? this.$refs.meta.textContent.trim() : "";
          var map = positions(), sv = {};
          for (var id in map) if (Array.isArray(map[id])) sv[id] = map[id][0];
          this.saved = sv;
          this.resume = lastResume();
          var a = this.$refs.audio, self = this;
          if (!a) return;
          this.ep = epOf(a.dataset);
          this.want = this.resumeAt(this.ep.id);
          a.addEventListener("play", function () { var had = self.inResume(); self.playing = true; self.started = true; if (had) self.focusPlayer(); });
          a.addEventListener("pause", function () { self.playing = false; self.persist(); });
          a.addEventListener("ended", function () { self.playing = false; self.persist(isFinite(a.duration) ? a.duration : null); });
          // the saved place, once the file's length is known (preload="none": on the first play)
          a.addEventListener("loadedmetadata", function () {
            var at = self.want, d = isFinite(a.duration) && a.duration > 0 ? a.duration : Infinity;
            self.want = 0;
            if (at > 0) { try { a.currentTime = Math.min(at, d - 1); } catch (e) { /* not seekable yet */ } }
          });
          a.addEventListener("timeupdate", function () { if (Date.now() - self.lastSave > 5000) { self.lastSave = Date.now(); self.persist(); } });
          window.addEventListener("pagehide", function () { self.persist(); });
          document.addEventListener("visibilitychange", function () { if (document.hidden) self.persist(); });
        },

        /* Save the place in what is playing (and "last played"), as Listen does. t overrides currentTime. */
        persist: function (t) {
          var a = this.$refs.audio, ep = this.ep;
          if (!a || !ep || !ep.id || !ep.a || !this.started) return;
          var time = t != null ? Number(t) : a.currentTime || 0;
          var dur = (isFinite(a.duration) && a.duration > 0 ? a.duration : 0) || ep.du || 0;
          var val = null;
          if (dur && time > 0 && dur - time < 20) val = -1; // finished
          else if (time >= 5) val = Math.floor(time);
          if (val !== null) { savePosition(ep.id, val); this.saved[ep.id] = val; }
          lsSet(K_LAST, { id: ep.id, t: ep.t, a: ep.a, art: ep.art, du: ep.du, sh: ep.sh, u: ep.u, at: Date.now() });
        },

        /* Load an episode ({ id, t, a, art, du, sh, u }) into the player at its saved place and play it. */
        load: function (ep, meta, art) {
          var a = this.$refs.audio;
          this.persist();
          this.ep = ep;
          this.current = ep.id;
          this.title = ep.t || this.title;
          this.meta = meta || "";
          if (this.$refs.art && art) { this.$refs.art.style.visibility = ""; this.$refs.art.src = art; }
          this.want = this.resumeAt(ep.id);
          a.src = ep.a;
          a.play().catch(function () {});
        },

        // el = the play link of an episode in the list (href = mp3, works without JS too)
        play: function (el) {
          var a = this.$refs.audio;
          if (!a) { window.open(el.href, "_blank", "noopener"); return; }
          var id = el.dataset.id;
          if (this.current === id) { if (a.paused) a.play().catch(function () {}); else a.pause(); return; }
          this.load(epOf(el.dataset), el.dataset.meta, el.dataset.img);
        },

        /* "Continue listening": the last episode left part-way (on Home or on Listen) */
        resumeLast: function () {
          var r = this.resume;
          if (!r || !this.$refs.audio) return;
          var had = this.inResume();
          this.resume = null;
          if (had) this.focusPlayer();
          if (this.current === r.id) { this.$refs.audio.play().catch(function () {}); return; }
          this.load({ id: r.id, t: r.t, a: r.a, art: r.art, du: r.du, sh: r.sh, u: r.u }, "", r.art);
        },
        /* Keyboard focus is in the "Continue listening" box, which goes away (Resume pressed, or something plays) */
        inResume: function () {
          var box = this.$refs.resume;
          return !!box && box.contains(document.activeElement);
        },
        /* … so the keyboard goes on from the player's controls (the episode now in it), not from the page's start */
        focusPlayer: function () {
          var a = this.$refs.audio, t = this.$refs.title;
          this.$nextTick(function () {
            try { a.focus(); } catch (e) { /* not focusable here */ }
            if (document.activeElement !== a && t) { t.setAttribute("tabindex", "-1"); t.focus(); }
          });
        },
        /* "23 min left" (or "at 12:34" when the length is not known) — data-left: "{t} left" / "quedan {t}" (after a dash) */
        resumeLeft: function () {
          var r = this.resume;
          if (!r) return "";
          return r.du > r.pos ? String(this.$root.dataset.left || "{t}").replace("{t}", mins(r.du - r.pos)) : clock(r.pos);
        },
        resumeLabel: function () { return (this.$root.dataset.resume || "") + (this.resume ? ": " + this.resume.t : ""); },

        resumeAt: function (id) { var v = this.saved[id]; return v > 0 ? v : 0; },
        isLoaded: function (id) { return this.started && !!this.ep && this.ep.id === id; },
        isDone: function (id) { return this.saved[id] === -1 && !this.isLoaded(id); },
        isPlaying: function (id) { return this.current === id && this.playing; },
      };
    });
  });

  /* Words that wait in data-gv-say until their part shows (app.js GV.say: loaded before this file) */
  function say(el) { if (window.GV && window.GV.say) window.GV.say(el); }

  /* Today's day in Central time (the build's), and a day N days before it: the daily quote's "Today" / "Yesterday" */
  function ymdToday() {
    return localYmd(Date.now());
  }
  function ymdMinus(ymd, days) {
    var p = ymd.split("-");
    return new Date(Date.UTC(+p[0], +p[1] - 1, +p[2] - days)).toISOString().slice(0, 10);
  }
  /* Daily quote card: the "Today" / "Yesterday" badge of each quote (data-quote-day, Central time), and
     its first link: "Read it on …" for today's quote, "Today's quote on …" for an older one (the
     official page shows a newer quote by then). The server never says "today" (the page may be read
     the next morning, before the new quote is on the site); a tab left open overnight is re-checked
     when it comes back into view. The badges' words, and those of the link name the build did not
     choose, wait in data-gv-say until they show (since round 35: say). */
  function markQuoteToday() {
    var today = ymdToday(), yesterday = ymdMinus(today, 1), quotes = document.querySelectorAll("[data-quote-day]");
    for (var i = 0; i < quotes.length; i++) {
      var day = quotes[i].getAttribute("data-quote-day"), isToday = day === today;
      var t = quotes[i].querySelector("[data-quote-today]"), y = quotes[i].querySelector("[data-quote-yesterday]");
      if (t) { if (isToday) say(t); t.hidden = !isToday; }
      if (y) { if (day === yesterday) say(y); y.hidden = day !== yesterday; }
      var names = quotes[i].querySelectorAll("[data-quote-link]");
      for (var k = 0; k < names.length; k++) {
        var hide = (names[k].getAttribute("data-quote-link") === "this") !== isToday;
        if (!hide) say(names[k]);
        names[k].hidden = hide;
      }
    }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", markQuoteToday); else markQuoteToday();
  document.addEventListener("visibilitychange", function () { if (!document.hidden) markQuoteToday(); });

  /* Phones (< 640px): only the page language's quote shows; the button opens the other magazine's
     (home.css hides it while the card is not .is-open — only with JS, so nothing is ever unreachable). */
  function initQuoteToggle() {
    var btns = document.querySelectorAll("[data-quote-toggle]");
    for (var i = 0; i < btns.length; i++) {
      btns[i].addEventListener("click", function () {
        var open = this.getAttribute("aria-expanded") !== "true", grid = this.closest("[data-quote-grid]");
        this.setAttribute("aria-expanded", open ? "true" : "false");
        if (grid) grid.classList.toggle("is-open", open);
      });
    }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initQuoteToggle); else initQuoteToggle();
})();
