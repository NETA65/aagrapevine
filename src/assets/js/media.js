/* Media pages — Listen (podcast), Watch (YouTube), Instagram.
   NETA 65 Grapevine / La Viña.

   Loaded with `defer` BEFORE Alpine (see layouts/base.njk), so everything is
   registered on `alpine:init`. No build step, no dependencies besides Alpine
   (and the vendored lite-youtube element on /watch/).

   Pieces:
   • Alpine.store("audio")  one shared <audio preload="none"> for the page: the
     featured player and the sticky mini-player are two views of it. Remembers
     the position of every episode (localStorage, this device only), playback
     speed, and the last episode for "Continue listening". Media Session API
     metadata + lock-screen / headset controls.
   • podcastPage / videoPage  list components: the server renders the newest 24
     items; the full list comes from /episodes-index.json or /videos-index.json
     (fetched on first filter/search/"Load more", or when the list end nears).
     Listen's rows come 24 at a time; Watch's grid as many as fill its rows (round 43:
     24 in one to four columns, 20 in five — videoPage cols, page, limit).
     /listen/?show=wo (&season=2) opens pre-filtered; the address follows the show /
     season chips (history.replaceState), so a filtered view can be shared.
     /listen/?ep=<episode id> opens ONE episode (each row's Share button): loaded into the player
     without playing, its row scrolled into view and highlighted (an older one waits for the full list —
     the page says so — and is offered instead if the visitor starts something else meanwhile).
     /watch/ shows the stories and the Shorts by default (round 41: the weekly open meetings' recordings and the
     podcast's episodes are a chip away); ?type=short (a comma list of kinds), ?pl=<YouTube playlist id>, ?lang=es|en,
     ?year, ?len, ?sort and ?q open the video list filtered (Listen's La Viña card links to its playlists); the
     address follows the filters.
   • miniPlayer, igPage  small helpers.
   • Instagram embeds: resize official embed iframes from their postMessage.

   Page-chrome contract (with the language banner, community area): while the
   sticky mini-player is visible, <html> gets class "has-player" and the CSS
   variable --player-h (its height in px, safe-area padding excluded), so the
   banner can sit above it: bottom: calc(var(--player-h, 0px) + env(safe-area-inset-bottom) + 0.75rem). */
(function () {
  "use strict";

  var GV = window.GV || {};
  var LANG = GV.lang || document.documentElement.lang || "en";
  var PAGE = 24; // keep in sync with MEDIA_SSR in eleventy/filters/media.js (Watch's grid: at most this many at a time — fullRows)
  var RATES = [0.75, 1, 1.25, 1.5, 2]; // the speed button: 1 → 1.25 → 1.5 → 2 → 0.75 → 1 (0.75: slower, for older or second-language listeners)
  var K_POS = "gv:audio:pos"; // { episodeId: [seconds (-1 = finished), savedAt] }
  var K_LAST = "gv:audio:last"; // last episode played (for "Continue listening")
  var K_RATE = "gv:audio:rate";
  var MAX_POS = 150; // positions remembered per device
  var FETCH_TIMEOUT = 20000; // ms before the full-list download counts as failed

  /* ------------------------------------------------------------ helpers */

  function readJson(id) {
    var el = document.getElementById(id);
    if (!el) return null;
    try { return JSON.parse(el.textContent); } catch (e) { return null; }
  }
  var INITIAL = readJson("media-initial") || {};
  var T = readJson("media-i18n") || {};
  var SHOWS = INITIAL.shows || {};
  /* (since round 50) /listen/'s small copies of the podcast covers: [480px file, 256px copy] pairs (#media-art-sm,
     listen.njk) — artSm below */
  var ART_SM = {};
  (readJson("media-art-sm") || []).forEach(function (p) { if (p && p[0] && p[1]) ART_SM[p[0]] = p[1]; });
  var LATEST = INITIAL.latest || {}; // newest episode of each show (show cards: "Play the latest")
  var SHOW_KEYS = Object.keys(SHOWS);
  var PRIMARY = SHOW_KEYS[0] || "";
  var PL_IDS = Array.isArray(INITIAL.plIds) ? INITIAL.plIds : []; // Watch: the YouTube id of each playlist (same order as INITIAL.playlists)
  var EP_ID = /^[\w:.-]{1,80}$/; // an episode id in an address (?ep=pod:gv:c8fe55f36619)

  function fmt(s, vars) {
    return String(s || "").replace(/\{(\w+)\}/g, function (m, k) { return vars && vars[k] != null ? vars[k] : m; });
  }
  var store = {
    get: function (k) { try { return window.localStorage.getItem(k); } catch (e) { return null; } },
    set: function (k, v) { try { window.localStorage.setItem(k, v); } catch (e) { /* private mode / quota */ } },
    json: function (k, dflt) { try { var v = JSON.parse(this.get(k)); return v == null ? dflt : v; } catch (e) { return dflt; } },
  };
  function pad(n) { return String(n).padStart(2, "0"); }
  /* 1938 → "32:18", 4000 → "1:06:40" */
  function clock(sec) {
    sec = Math.max(0, Math.floor(Number(sec) || 0));
    var h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
    return h ? h + ":" + pad(m) + ":" + pad(s) : m + ":" + pad(s);
  }
  /* 1938 → "32 min", 4000 → "1 h 07 min" (same as the mediaMinutes filter) */
  function mins(sec) {
    sec = Math.round(Number(sec) || 0);
    if (sec <= 0) return "";
    var m = Math.max(1, Math.round(sec / 60));
    return m < 60 ? m + " min" : Math.floor(m / 60) + " h " + pad(m % 60) + " min";
  }
  /* lower-case, accents removed: "Reunión" → "reunion" — but ñ stays ñ (n and its tilde put back together first,
     search.js's rule): "año" never finds "anónimo"; a typographic apostrophe (a phone's keyboard types it), or the
     accent key alone (´ `: Spanish keyboards), as the plain one: "AA Grapevine’s" → "aa grapevine's"; "A.A." as "aa" */
  function norm(s) {
    s = String(s || "").toLowerCase().replace(/[\u2018\u2019\u02bc\u00b4\u0060]/g, "'");
    if (s.normalize) s = s.normalize("NFD").replace(/n\u0303/g, "\u00f1").replace(/[\u0300-\u036f]/g, "");
    return s.replace(/(^|[^a-z0-9\u00f1.])a\.(?: ?a\.|a)(?![a-z0-9\u00f1])/g, "$1aa");
  }
  function day(d, monthOnly) {
    if (!d) return "";
    if (/^\d{4}-\d{2}-\d{2}$/.test(d)) d += "T12:00:00Z"; // date-only: noon UTC (like the server)
    if (!GV.fmtDate) return String(d).slice(0, monthOnly ? 7 : 10);
    // approximate dates (some old YouTube uploads) show month + year only
    var s = GV.fmtDate(d, monthOnly ? { month: "long", year: "numeric" } : { month: "short", day: "numeric", year: "numeric" });
    return monthOnly && LANG === "es" ? s.charAt(0).toUpperCase() + s.slice(1) : s;
  }
  function safeUrl(u) { u = String(u || ""); return /^(https?:\/\/|\/(?!\/))/i.test(u) ? u : ""; }
  /* Site-relative asset path → URL under the site base (/aagrapevine/ on GitHub Pages).
     Idempotent: a path that already carries the base (the player's cur.art, or a
     "Continue listening" entry saved by an older version with the base added two or
     more times) is stripped back to the bare path first, so the base is added once. */
  function assetUrl(u) {
    u = safeUrl(u);
    if (!u || u.charAt(0) !== "/" || !GV.url) return u;
    var b = String(GV.base || "/").replace(/\/+$/, "");
    if (b) while (u.indexOf(b + "/") === 0) u = u.slice(b.length);
    return GV.url(u);
  }
  function artFor(ep) {
    if (!ep) return "";
    var s = SHOWS[ep.sh];
    return assetUrl(ep.art || ep.i || (s && s.i) || "");
  }
  /* (since round 50) The same cover where it is shown at 100px or less (the list's rows, "Continue listening", the
     mini-player, the 88px "Now playing" picture): its 256px copy when the page lists one (ART_SM: ~9 KB instead of
     ~28 KB), else the cover itself. The player keeps artFor's (cur.art: the lock screen's Media Session artwork), so
     its address is read back to the bare path (as assetUrl does) before it is looked up. */
  function artSm(ep) {
    var u = artFor(ep);
    if (!u) return "";
    var b = String(GV.base || "/").replace(/\/+$/, ""), p = u;
    if (b) while (p.indexOf(b + "/") === 0) p = p.slice(b.length);
    return ART_SM[p] ? assetUrl(ART_SM[p]) : u;
  }
  function showName(ep) { var s = ep && SHOWS[ep.sh]; return (s && s.name) || ""; }
  /* An episode's or a video's search text; with ñ, its words once more with n ("viña" and "vina"), so a search
     typed without the tilde still finds them. */
  function searchText(parts) {
    var h = norm(parts.filter(Boolean).join(" "));
    return h.indexOf("\u00f1") === -1 ? h : h + " " + h.replace(/\u00f1/g, "n");
  }
  /* Scroll an element into view: smoothly, unless the visitor asked for less motion (the Aa panel or the system). */
  function scrollInto(el, block) {
    var reduce = window.GV && window.GV.reducedMotion ? window.GV.reducedMotion() : (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
    el.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: block || "start" });
  }
  /* Words for screen readers (app.js GV.announce: the page's one polite live region) */
  function say(msg) { if (msg && window.GV && window.GV.announce) window.GV.announce(msg); }
  /* The address without changing history (no extra Back steps); ":" and "," stay readable (?ep=pod:gv:…, Watch's
     ?type=weekly,podcast — both mean the same in an address written either way). */
  function replaceQuery(p) {
    try {
      var loc = window.location, qs = p.toString().replace(/%3A/gi, ":").replace(/%2C/gi, ","), url = loc.pathname + (qs ? "?" + qs : "") + loc.hash;
      if (url !== loc.pathname + loc.search + loc.hash) window.history.replaceState(window.history.state, "", url);
    } catch (e) { /* old browser / sandboxed frame: the filter still works */ }
  }
  /* Object.assign would *call* getters; copy property descriptors instead. */
  function mix(target, src) { Object.defineProperties(target, Object.getOwnPropertyDescriptors(src)); return target; }

  /* ------------------------------------------------------------ the mini-player's keyboard (round 50, a11y-4) */
  /* whether the sticky mini-player (listen.njk .media-mini) has the keyboard */
  function miniHasFocus() {
    var box = document.querySelector(".media-mini"), a = document.activeElement;
    return !!(box && a && a !== document.body && typeof box.contains === "function" && box.contains(a));
  }
  /* drawn: not display:none, not inside a hidden part — it can take the keyboard */
  function drawn(el) { return !!el && typeof el.getClientRects === "function" && el.getClientRects().length > 0; }
  var FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';
  /* The mini-player is about to go while it has the keyboard (its × — closing —, or it hides itself because the
     latest-episode card it stands in for came on screen): the keyboard goes, before it is hidden, to
       • (hiding itself) the latest-episode card's play button, which shows the same episode;
       • else the play button of the episode's own row, when the list shows it;
       • else (a search or a filter hides the row) the episode list's heading (tabindex -1): the keyboard stays with
         the list — its next Tab is the search box —, not thrown past it to the "Tell your group" block below;
       • else (no list on the page) the first control after the player.
     A key press scrolls to it, as the browser's own Tab would; a tap or a click (the × had no visible focus ring) does
     not move the page (preventScroll) — the keyboard is simply in the right place for whoever uses it next. */
  function handOff(s, closing) {
    var id = s && s.cur && s.cur.id, box = document.querySelector(".media-mini"), el = null, i, kb = true;
    try { kb = document.activeElement.matches(":focus-visible"); } catch (e) { kb = true; }
    if (!closing) { el = document.querySelector(".listen-feature .media-play"); if (!drawn(el)) el = null; }
    if (!el && id && EP_ID.test(id)) {
      var rows = document.querySelectorAll('[data-ep="' + id + '"] .ep-art');
      for (i = 0; i < rows.length && !el; i++) if (drawn(rows[i])) el = rows[i];
    }
    if (!el) {
      el = document.getElementById("episodes-title");
      if (drawn(el)) { if (!el.hasAttribute("tabindex")) el.setAttribute("tabindex", "-1"); } else el = null;
    }
    if (!el && box && typeof box.compareDocumentPosition === "function") {
      var all = document.querySelectorAll(FOCUSABLE);
      for (i = 0; i < all.length && !el; i++) {
        var c = all[i];
        // (4: DOCUMENT_POSITION_FOLLOWING)
        if (!box.contains(c) && (box.compareDocumentPosition(c) & 4) && drawn(c) && !(c.closest && c.closest("[inert]"))) el = c;
      }
    }
    if (!el) return;
    try { el.focus({ preventScroll: !kb }); } catch (e) { try { el.focus(); } catch (e2) { /* */ } }
  }

  /* ------------------------------------------------------------ positions */

  var posMap = null; // non-reactive mirror of K_POS
  function positions() {
    if (!posMap) {
      var o = store.json(K_POS, {});
      posMap = o && typeof o === "object" && !Array.isArray(o) ? o : {};
    }
    return posMap;
  }
  function writePositions() {
    var map = positions(), ids = Object.keys(map);
    if (ids.length > MAX_POS) {
      ids.sort(function (a, b) { return (map[b][1] || 0) - (map[a][1] || 0); });
      ids.slice(MAX_POS).forEach(function (id) { delete map[id]; });
    }
    store.set(K_POS, JSON.stringify(map));
  }

  /* ------------------------------------------------------------ audio element */

  var audio = null; // the one HTMLAudioElement (created on first use)
  var pendingSeek = null; // seconds to jump to once metadata is available
  var lastSave = 0;
  function S() { return window.Alpine.store("audio"); }
  function audioDuration() { return audio && isFinite(audio.duration) && audio.duration > 0 ? audio.duration : 0; }

  /* Save the current episode's position (and "last played"). t overrides currentTime.
     Nothing while an episode a shared link loaded (?ep=) has not been touched (s.held): the visitor's own
     "Continue listening" stays until they play, skip or seek it. */
  function persist(t) {
    var s = S();
    if (!s || !s.cur || s.held) return;
    var cur = s.cur;
    var time = t != null ? Number(t) : audio ? audio.currentTime || 0 : 0;
    var dur = audioDuration() || cur.du || 0;
    var val = null;
    if (dur && time > 0 && dur - time < 20) val = -1; // finished
    else if (time >= 5) val = Math.floor(time);
    if (val !== null) {
      positions()[cur.id] = [val, Date.now()];
      writePositions();
      s.saved[cur.id] = val;
    }
    store.set(K_LAST, JSON.stringify({ id: cur.id, t: cur.t, a: cur.a, art: cur.art, du: cur.du, sh: cur.sh, u: cur.u, at: Date.now() }));
  }

  function ensureAudio() {
    if (audio) return audio;
    audio = document.createElement("audio");
    audio.setAttribute("preload", "none");
    audio.preload = "none";
    audio.id = "gv-audio";
    audio.hidden = true;
    document.body.appendChild(audio);
    var on = function (ev, fn) { audio.addEventListener(ev, fn); };
    on("play", function () { var s = S(); s.playing = true; s.error = false; session("playing"); });
    on("playing", function () { var s = S(); s.loading = false; s.playing = true; });
    on("pause", function () { var s = S(); s.playing = false; s.loading = false; session("paused"); persist(); });
    on("waiting", function () { if (!audio.paused) S().loading = true; });
    on("canplay", function () { S().loading = false; });
    on("loadedmetadata", function () {
      var s = S();
      if (audioDuration()) s.dur = audioDuration();
      if (pendingSeek != null) {
        try { audio.currentTime = Math.min(pendingSeek, Math.max(0, (audioDuration() || Infinity) - 1)); } catch (e) {}
        pendingSeek = null;
      }
    });
    on("durationchange", function () { if (audioDuration()) S().dur = audioDuration(); });
    on("timeupdate", function () {
      var s = S();
      if (!s.scrubbing) s.time = audio.currentTime || 0;
      if (Date.now() - lastSave > 5000) { lastSave = Date.now(); persist(); positionState(); }
    });
    on("ended", function () { var s = S(); s.playing = false; persist(audioDuration() || s.dur); });
    on("error", function () {
      if (!audio.getAttribute("src")) return;
      var s = S(); s.error = true; s.loading = false; s.playing = false;
    });
    setupMediaSession();
    window.addEventListener("pagehide", function () { persist(); });
    document.addEventListener("visibilitychange", function () { if (document.hidden) persist(); });
    return audio;
  }

  /* ------------------------------------------------------------ Media Session */

  function session(state) {
    try { if ("mediaSession" in navigator) navigator.mediaSession.playbackState = state; } catch (e) {}
  }
  function setMeta(cur) {
    if (!("mediaSession" in navigator) || !cur || typeof window.MediaMetadata !== "function") return;
    try {
      var art = cur.art ? new URL(cur.art, location.href).href : "";
      navigator.mediaSession.metadata = new window.MediaMetadata({
        title: cur.t || "",
        artist: showName(cur) || "AA Grapevine",
        album: "AA Grapevine",
        artwork: art ? [{ src: art, sizes: "512x512" }] : [],
      });
    } catch (e) {}
  }
  function setupMediaSession() {
    if (!("mediaSession" in navigator)) return;
    var h = function (action, fn) { try { navigator.mediaSession.setActionHandler(action, fn); } catch (e) {} };
    h("play", function () { S().play(); });
    h("pause", function () { S().pause(); });
    h("stop", function () { S().pause(); });
    h("seekbackward", function (d) { S().skip(-((d && d.seekOffset) || 15)); });
    h("seekforward", function (d) { S().skip((d && d.seekOffset) || 30); });
    h("seekto", function (d) {
      if (!d || d.seekTime == null || !audio) return;
      try { audio.currentTime = d.seekTime; } catch (e) {}
      S().time = d.seekTime;
    });
  }
  function positionState() {
    try {
      var d = audioDuration();
      if (d && navigator.mediaSession && navigator.mediaSession.setPositionState) {
        navigator.mediaSession.setPositionState({ duration: d, playbackRate: audio.playbackRate || 1, position: Math.min(audio.currentTime || 0, d) });
      }
    } catch (e) {}
  }

  /* "Continue listening": the last episode, if it was left part-way (and recently). */
  function lastResume() {
    var last = store.json(K_LAST, null);
    if (!last || !last.id || !safeUrl(last.a)) return null;
    var p = positions()[last.id];
    if (!p || !(p[0] > 30)) return null;
    if (last.at && Date.now() - last.at > 60 * 864e5) return null;
    return last;
  }

  /* ------------------------------------------------------------ page chrome
     html.has-player + --player-h while the mini-player card is on screen
     (ResizeObserver: also fires when x-show hides it → size 0 → cleared). */
  function watchPlayerChrome() {
    var card = document.querySelector(".media-mini-card");
    if (!card) return;
    var root = document.documentElement;
    var GAP = 8; // px between the card and the bottom edge (see .media-mini padding)
    function apply() {
      var h = card.getBoundingClientRect().height;
      var on = h > 0 && card.offsetParent !== null;
      root.classList.toggle("has-player", on);
      if (on) root.style.setProperty("--player-h", Math.ceil(h + GAP) + "px");
      else root.style.removeProperty("--player-h");
    }
    if ("ResizeObserver" in window) new ResizeObserver(apply).observe(card);
    else window.addEventListener("resize", apply);
    apply();
  }

  /* ------------------------------------------------------------ Alpine */

  document.addEventListener("alpine:init", function () {
    var Alpine = window.Alpine;

    /* ===== shared audio player ===== */
    Alpine.store("audio", {
      cur: null, // {id, t, a, art, du, sh, u}
      playing: false,
      loading: false,
      error: false,
      time: 0,
      dur: 0,
      rate: 1,
      scrubbing: false,
      dismissed: false,
      featuredId: null,
      featuredVisible: false,
      curEp: null, // the full list object of what is loaded (the featured card shows it as "Now playing")
      /* true from 1440px — exactly when media.css makes the featured card the right-hand column,
         sticky or not. Then that card is the ONE player: it shows whatever is loaded, and the
         mini-player stays hidden while the card is on screen (in windows under 36rem, where the
         card doesn't stick, it takes over once the card has scrolled away). */
      wide: false,
      saved: {}, // id → seconds (-1 = finished); reactive copy of positions()
      held: false, // loaded by a shared link (?ep=) and not played, skipped or seeked yet: nothing is saved (persist)

      init: function () {
        var map = positions(), sv = {};
        for (var id in map) if (Array.isArray(map[id])) sv[id] = map[id][0];
        this.saved = sv;
        var r = Number(store.get(K_RATE));
        if (RATES.indexOf(r) !== -1) this.rate = r;
        var self = this, mq = window.matchMedia ? window.matchMedia("(min-width: 90rem)") : null;
        if (mq) {
          var sync = function () { self.wide = mq.matches; };
          sync();
          if (mq.addEventListener) mq.addEventListener("change", sync); else if (mq.addListener) mq.addListener(sync);
        }
      },

      /* the sticky mini-player shows when something is loaded, not dismissed,
         and the featured card isn't already on screen showing that episode (from 1440px, "wide",
         the featured card shows whatever is loaded, so: whenever the card is on screen) */
      get mini() {
        return !!this.cur && !this.dismissed && !(this.featuredVisible && (this.wide || this.cur.id === this.featuredId));
      },
      isCurrent: function (id) { return !!this.cur && !!id && this.cur.id === id; },
      isPlaying: function (id) { return this.isCurrent(id) && this.playing; },
      isDone: function (id) { return this.saved[id] === -1 && !this.isCurrent(id); },
      resumeAt: function (ep) { var v = ep && this.saved[ep.id]; return v > 0 ? v : 0; },
      timeFor: function (ep) { return ep && this.isCurrent(ep.id) ? this.time : this.resumeAt(ep); },
      durFor: function (ep) { return ep && this.isCurrent(ep.id) && this.dur ? this.dur : (ep && ep.du) || 0; },
      pctLive: function (ep) { var d = this.durFor(ep); return d ? Math.min(100, (this.timeFor(ep) / d) * 100) : 0; },
      pct: function (ep) { return ep && this.isDone(ep.id) ? 100 : this.pctLive(ep); },

      /* Load an episode (compact index object) into the player. held: a shared link's episode (see persist). */
      load: function (ep, autoplay, start, held) {
        if (!ep || !ep.id || !safeUrl(ep.a)) { this.error = true; return; }
        var a = ensureAudio();
        if (this.cur && this.cur.id !== ep.id) persist();
        this.held = !!held && autoplay === false;
        this.cur = { id: ep.id, t: ep.t || "", a: safeUrl(ep.a), art: artFor(ep), du: ep.du || 0, sh: ep.sh || "", u: safeUrl(ep.u) };
        this.curEp = ep;
        this.error = false;
        this.dismissed = false;
        this.playing = false;
        this.dur = ep.du || 0;
        var from = start != null ? Math.max(0, Number(start) || 0) : this.resumeAt(ep);
        this.time = from;
        pendingSeek = from > 0 ? from : null;
        a.src = this.cur.a;
        a.defaultPlaybackRate = this.rate;
        a.playbackRate = this.rate;
        setMeta(this.cur);
        persist(from);
        if (autoplay !== false) this.play();
      },
      play: function () {
        if (!this.cur) return;
        var a = ensureAudio(), self = this;
        this.held = false;
        if (!a.getAttribute("src")) a.src = this.cur.a;
        this.dismissed = false;
        this.loading = a.readyState < 3;
        var p;
        try { p = a.play(); } catch (e) { self.error = true; self.loading = false; return; }
        if (p && typeof p.catch === "function") {
          p.catch(function (err) {
            self.loading = false;
            if (err && err.name === "AbortError") return; // a newer load() interrupted this one
            self.playing = false;
            if (err && err.name === "NotAllowedError") return; // autoplay policy: wait for a tap
            self.error = true;
          });
        }
      },
      pause: function () { if (audio) audio.pause(); },
      toggle: function () {
        if (!this.cur) return;
        if (!audio || audio.paused) this.play(); else this.pause();
      },
      /* play/pause button of any episode */
      toggleEp: function (ep) {
        if (!ep || !ep.id) return;
        if (!safeUrl(ep.a)) { // no playable file (feed hiccup): open the episode page instead
          if (safeUrl(ep.u)) window.open(safeUrl(ep.u), "_blank", "noopener");
          return;
        }
        if (this.isCurrent(ep.id)) { this.dismissed = false; this.toggle(); }
        else this.load(ep, true);
      },
      skip: function (delta) {
        if (!this.cur) return;
        ensureAudio();
        this.held = false;
        var max = audioDuration() || this.dur || Infinity;
        var base = audio.readyState > 0 ? audio.currentTime || 0 : pendingSeek != null ? pendingSeek : this.time;
        var t = Math.max(0, Math.min(max - 1, base + delta));
        if (audio.readyState > 0) { try { audio.currentTime = t; } catch (e) {} } else pendingSeek = t;
        this.time = t;
        persist(t);
      },
      skipFor: function (ep, delta) {
        if (!ep || !ep.id) return;
        if (this.isCurrent(ep.id)) this.skip(delta);
        else this.load(ep, true, Math.max(0, this.resumeAt(ep) + delta));
      },
      /* range input: `input` while dragging, `change` when released (also keyboard) */
      scrub: function (ep, v) {
        v = Number(v) || 0;
        if (!ep || !ep.id) return;
        if (!this.isCurrent(ep.id)) this.load(ep, false, v);
        this.scrubbing = true;
        this.time = v;
      },
      seekTo: function (ep, v) {
        v = Number(v) || 0;
        if (!ep || !ep.id) return;
        if (!this.isCurrent(ep.id)) this.load(ep, false, v);
        this.held = false;
        this.scrubbing = false;
        this.time = v;
        if (audio && audio.readyState > 0) { try { audio.currentTime = v; } catch (e) {} } else pendingSeek = v;
        persist(v);
      },
      cycleRate: function () {
        var i = RATES.indexOf(this.rate);
        this.rate = RATES[(i + 1) % RATES.length];
        if (audio) { audio.defaultPlaybackRate = this.rate; audio.playbackRate = this.rate; }
        store.set(K_RATE, String(this.rate));
      },
      /* the mini-player's ×: it goes, and the keyboard with it no longer falls to the page's <body> (round 50, a11y-4:
         WCAG 2.4.3) — handOff gives it a place first, while the player is still drawn */
      dismiss: function () {
        var held = miniHasFocus();
        this.pause();
        if (held) handOff(this, true);
        this.dismissed = true;
      },
      retry: function () {
        if (!this.cur) return;
        var a = ensureAudio(), t = this.time;
        this.error = false;
        pendingSeek = t > 0 ? t : null;
        a.src = this.cur.a;
        a.load();
        this.play();
      },
      /* Keyboard shortcuts inside a player: K / space = play-pause, J = −15 s, L = +30 s */
      onKey: function (e, ep) {
        var el = e.target || {}, tag = (el.tagName || "").toLowerCase();
        if (e.altKey || e.ctrlKey || e.metaKey) return;
        if ((tag === "input" && el.type !== "range") || tag === "select" || tag === "textarea") return;
        var k = (e.key || "").toLowerCase();
        if (k === "k" || (k === " " && tag !== "button" && tag !== "a")) { e.preventDefault(); this.toggleEp(ep); }
        else if (k === "j") { e.preventDefault(); this.skipFor(ep, -15); }
        else if (k === "l") { e.preventDefault(); this.skipFor(ep, 30); }
      },
      /* The featured player's controls report whether they're on screen: while
         at least half visible, the mini-player stays hidden for that episode. "On screen" = below
         the fixed site header (rootMargin), so controls scrolled up under the header count as
         gone and the mini-player takes over (e.g. from 1440px in windows under 36rem, where the
         player scrolls away). */
      watchFeatured: function (el, ep) {
        var self = this;
        this.featuredId = ep && ep.id;
        if (!("IntersectionObserver" in window) || !el) return;
        var hdr = document.querySelector(".site-header");
        var top = hdr ? Math.round(hdr.getBoundingClientRect().height) : 0;
        new IntersectionObserver(function (entries) {
          var e = entries[entries.length - 1];
          self.featuredVisible = e.isIntersecting && e.intersectionRatio >= 0.5;
        }, { threshold: [0, 0.5, 1], rootMargin: "-" + top + "px 0px 0px 0px" }).observe(el);
      },
    });

    /* ===== shared list behaviour (episodes + videos) ===== */
    /* prep(item, source) adds the search text; source = the index/initial JSON */
    function listBase(initial, prep) {
      var inflight = null; // fetch promise lives outside Alpine's reactive proxy
      initial.forEach(function (it) { prep(it, INITIAL); });
      return {
        T: T,
        LANG: LANG,
        initial: initial,
        all: initial,
        total: initial.length,
        indexUrl: "",
        skipId: "", // an item the list leaves out (Watch: the featured video, right above the grid — until a search)
        fallback: null, // the list while the full one could not load (none: the server's items)
        complete: function (items) { return items; }, // the full list as it came → the list (Watch: with the featured video)
        ready: false,
        loading: false,
        failed: false,
        q: "",
        shown: PAGE,

        page: PAGE, // how many "Load more" adds, and a new filter starts with (Watch: as many as fill its rows)
        get limit() { return this.shown; }, // how many are on the screen at most (Watch: `shown`, its last row filled)

        get client() { return this.ready && (this.filtering || this.shown > PAGE); },
        get visible() { return this.filtered.slice(0, this.limit); },
        get hasMore() { return this.client ? this.filtered.length > this.limit : this.total > this.initial.length; },
        get statusText() {
          if (this.client) { var n = this.filtered.length; return fmt(T.showing, { n: Math.min(this.limit, n), total: n }); }
          return fmt(T.showing, { n: this.initial.length, total: this.total });
        },
        setupList: function (watchKeys) {
          var self = this;
          this.indexUrl = this.$el.dataset.index || "";
          this.total = Number(this.$el.dataset.total) || this.initial.length;
          watchKeys.forEach(function (k) {
            self.$watch(k, function () { self.shown = self.page; if (self.filtering) self.fetchIndex(); });
          });
          // Prefetch the full index when the end of the list comes near.
          var sentinel = this.$refs.more;
          if (sentinel && "IntersectionObserver" in window && this.total > this.initial.length) {
            var io = new IntersectionObserver(function (entries) {
              if (entries.some(function (e) { return e.isIntersecting; })) { io.disconnect(); self.fetchIndex(); }
            }, { rootMargin: "600px 0px" });
            io.observe(sentinel);
          }
        },
        fetchIndex: function () {
          var self = this;
          if (this.ready) return Promise.resolve();
          if (inflight) return inflight;
          if (!this.indexUrl) { this.ready = true; return Promise.resolve(); }
          this.loading = true;
          this.failed = false;
          var url = GV.url ? GV.url(this.indexUrl) : this.indexUrl;
          // A stalled connection must not leave "Loading…" forever: give up after
          // FETCH_TIMEOUT (→ "Couldn't load the full list · Retry", filters keep working).
          var ctrl = typeof window.AbortController === "function" ? new window.AbortController() : null;
          var timer = ctrl ? setTimeout(function () { ctrl.abort(); }, FETCH_TIMEOUT) : 0;
          inflight = fetch(url, ctrl ? { credentials: "same-origin", signal: ctrl.signal } : { credentials: "same-origin" })
            .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
            .then(function (data) {
              var items = data && Array.isArray(data.items) ? data.items : [];
              if (!items.length) throw new Error("empty index");
              if (data.shows) for (var k in data.shows) SHOWS[k] = data.shows[k];
              if (data.playlists) self.playlists = data.playlists;
              items.forEach(function (it) { prep(it, data); });
              self.all = self.complete(items, data);
              self.total = items.filter(function (it) { return it.id !== self.skipId; }).length; // (skipId "": all)
            })
            .catch(function (e) {
              if (window.console) console.warn("[media] index:", e && e.message);
              self.failed = true;
              self.all = self.fallback || self.initial; // filters still work on what we have
            })
            .then(function () { clearTimeout(timer); self.ready = true; self.loading = false; inflight = null; });
          return inflight;
        },
        retryIndex: function () { this.ready = false; this.failed = false; return this.fetchIndex(); },
        more: function () {
          var self = this;
          this.fetchIndex().then(function () { self.shown += self.page; });
        },
        date: function (d, monthOnly) { return day(d, monthOnly); },
        /* a language badge's words ("Originally in Spanish": T's lang.es) — the badge shows its code ("es") to the eye
           only (since round 50, a11y-7: Listen's rows and Watch's cards) */
        langTitle: function (l) { return T[l] || l; },
        clock: clock,
        mins: mins,
        /* "S11 · E12" / "T11 · E12" */
        seLabel: function (it) {
          if (!it) return "";
          if (it.se != null && it.ep != null) return fmt(T.se_short, { s: it.se, e: it.ep });
          if (it.ep != null) return fmt(T.ep_short, { e: it.ep });
          return "";
        },
      };
    }

    /* ===== LISTEN ===== */
    /* Listen's search (round 50, finders-2): its words read as Watch reads them (queryTerms) — "season 2", "temporada
       2", "temp 2", "t2", "s02" are s2; "episode 4", "episodio 4", "ep. 4", "e04" are e4; "s1e4" is s1 e4 —, such a word
       a whole word of the episode's text (its own " s11 e22 ": prep), so "s1" is never season 11 and "season 2" never
       a "2" anywhere (it found one Season 5 episode of the 50 of Season 2); every other word anywhere in the text, as
       before, or its singular (wordForms): "holidays" finds "holiday", "stories" "story", "reuniones" "reunión". A date
       stays its words (wordsOnly: Listen keeps no index of dates). */
    function wordForms(t) {
      var f = [t], stem;
      if (t.length < 4 || t.charAt(t.length - 1) !== "s" || /(?:ss|is|us)$/.test(t)) return f;
      if (/ies$/.test(t) && t.length > 4) f.push(t.slice(0, -3) + "y"); // stories → story
      stem = t.slice(0, -2);
      if (/es$/.test(t) && stem.length >= 4 && /[lnrdjxzsh]$/.test(stem)) f.push(stem); // reuniones → reunion, mujeres → mujer, boxes
      if (t.length - 1 >= 4) f.push(t.slice(0, -1)); // holidays → holiday, padrinos → padrino (never "news" → "new")
      return f;
    }
    function heard(t, h) {
      if (SE_WORD.test(t)) return h.indexOf(" " + t + " ") !== -1;
      var f = wordForms(t);
      for (var i = 0; i < f.length; i++) if (h.indexOf(f[i]) !== -1) return true;
      return false;
    }
    Alpine.data("podcastPage", function () {
      var initial = Array.isArray(INITIAL.items) ? INITIAL.items.slice() : [];
      // the component's own element (init): a method called from a button inside it sees that button as this.$el
      var pageEl = null;
      var urlTimer = 0; // (the search's words reach the address a moment after the last key: syncUrl)
      /* an episode's search text, a space at each end: its title, the title as its show published it where the page
         shows a translation (o: "Serenity in Calamity" on /es/listen/ — what the podcast apps show), its summary, its
         show's names, its season and episode as whole words (" s11 e22 ": heard) */
      var prep = function (ep) {
        var sh = SHOWS[ep.sh] || {};
        ep._h = " " + searchText([ep.t, ep.o, ep.s, sh.name, sh.short]) + (ep.se != null ? " s" + ep.se : "") + (ep.ep != null ? " e" + ep.ep : "") + " ";
      };
      return mix(listBase(initial, prep), {
        shows: SHOWS,
        show: "",
        season: "",
        elang: "",
        sort: "new",
        resumeEp: null,
        mixed: false,
        linkEp: "", // ?ep= of the address, until that episode is found (openLinked)
        linked: "", // the shared episode's id once found: its row stays marked while it is in the player
        linkWait: false, // the full list is on its way to find it: "Opening the episode from your link…"
        linkFail: false, // the full list did not load: the link waits (?ep= stays) until "Try again"
        linkOffer: null, // found after the visitor chose something else here: offered (openOffer), never forced
        linkFrom: null, // what the visitor had chosen when the link began to wait (choice)
        shareBase: "", // this page's own address (the build's), the start of every episode's share link

        init: function () {
          var self = this;
          pageEl = this.$el;
          this.mixed = this.$el.dataset.mixed === "true";
          this.shareBase = this.$el.dataset.shareBase || "";
          var fromUrl = this.readUrl();
          this.setupList(["q", "show", "season", "elang", "sort"]);
          if (this.filtering) this.fetchIndex(); // opened with ?show=… — the watchers only see later changes
          if (fromUrl) { this.syncUrl(); this.revealChips(); } // drop values that don't apply (unknown show, …)
          ["show", "season", "elang", "sort"].forEach(function (k) { self.$watch(k, function () { self.syncUrl(); }); });
          // the search's words: a moment after the last key (the box already waits 200 ms), so typing never makes the
          // address change with every word (Safari allows 100 changes in 30 s)
          this.$watch("q", function () { clearTimeout(urlTimer); urlTimer = setTimeout(function () { self.syncUrl(); }, 400); });
          this.resumeEp = lastResume();
          if (this.linkEp) this.openLinked();
          // another episode in the player: the shared one is no longer marked, and the address forgets it
          this.$watch("$store.audio.cur", function (c) {
            if (self.linked && (!c || c.id !== self.linked)) { self.linked = ""; self.syncUrl(); }
          });
          this.$nextTick(watchPlayerChrome);
        },
        /* Filters in the address: /listen/?show=wo (the Meeting page's "Listen to past
           meetings" button) and ?show=wo&season=2. Picking a show / season updates the
           address (replaceState: no extra Back steps), so the view can be shared.
           ?ep=pod:gv:c8fe55f36619 — one episode (openLinked).
           (since round 50, finders-5) the search, the language and the order too — ?q=holidays, ?lang=es, ?sort=old —,
           as Watch, Documents and Events keep theirs: a reload, the EN/ES switch, Back or a shared link opens the same
           list. The search's words are written once no shared episode is waiting to open (linkEp): until then the
           address names that episode alone, and a reload opens it. */
        readUrl: function () {
          var p;
          try { p = new URLSearchParams(window.location.search); } catch (e) { return false; }
          var sh = p.get("show") || "", se = p.get("season") || "", ep = p.get("ep") || "";
          var q = (p.get("q") || "").slice(0, 200), lg = p.get("lang") || "", so = p.get("sort") || "";
          if (!sh && !se && !ep && !q.trim() && !lg && !so) return false;
          if (sh && SHOW_KEYS.length > 1 && SHOW_KEYS.indexOf(sh) !== -1) this.show = sh;
          // a season number only means something within one show
          if (/^\d{1,4}$/.test(se) && (this.show || SHOW_KEYS.length === 1)) this.season = String(Number(se));
          if (EP_ID.test(ep)) this.linkEp = ep;
          if (q.trim()) this.q = q;
          // (the language chips are there only while the list mixes languages: data-mixed)
          if ((lg === "en" || lg === "es") && this.mixed) this.elang = lg;
          if (so === "old") this.sort = "old";
          return true;
        },
        syncUrl: function () {
          var p, ep = this.linked || this.linkEp, q = this.q.trim();
          clearTimeout(urlTimer);
          try { p = new URLSearchParams(window.location.search); } catch (e) { return; }
          if (this.show) p.set("show", this.show); else p.delete("show");
          if (this.season) p.set("season", this.season); else p.delete("season");
          if (this.elang) p.set("lang", this.elang); else p.delete("lang");
          if (this.sort !== "new") p.set("sort", this.sort); else p.delete("sort");
          if (!this.linkEp) { if (q) p.set("q", q); else p.delete("q"); }
          if (ep) p.set("ep", ep); else p.delete("ep");
          replaceQuery(p);
        },
        /* /listen/?ep=<id>, the link a row's Share button sends: that episode is loaded into the player without
           playing (one tap plays it; until then nothing is saved — store.held — so the visitor's own "Continue
           listening" stays), its row scrolled into view and marked "From your link". Not among the newest 24 (or
           hidden by a filter of the same address): the full list loads first and shows as far as its row — the
           page says it is opening it (linkWait). Meanwhile the visitor may start an episode or search: then the
           episode, once found, is offered (linkOffer, "Go to episode") — loading it would stop what plays, and
           showing its row would empty their search and jump the page. The list did not load (offline, a weak
           signal): the page says so and the link waits, its ?ep= kept — "Try again" (the note's, or the list's
           own) looks again. An episode the list no longer has: the address forgets it, the page stays as it is.
           fresh: the visitor asked for it now (the note's "Try again"): what they chose before no longer counts. */
        openLinked: function (fresh) {
          var self = this, id = this.linkEp;
          var find = function (list) { for (var i = 0; i < list.length; i++) if (list[i] && list[i].id === id) return list[i]; return null; };
          var ep = find(this.initial);
          if (ep && this.matcher()(ep)) { this.showLinked(ep); return; }
          if (fresh || this.linkFrom === null) this.linkFrom = this.choice();
          this.linkWait = true;
          this.linkFail = false;
          this.fetchIndex().then(function () {
            if (self.linkEp !== id) return;
            var e = find(self.all), inNote = self.inNote();
            self.linkWait = false;
            if (!e && self.failed) { self.linkFail = true; say(T.link_fail); return; }
            if (!e) { self.linkEp = ""; self.syncUrl(); return; }
            if (self.choice() !== self.linkFrom) { self.linkOffer = e; say(T.from_link + ": " + (e.t || "")); return; }
            self.showLinked(e, inNote);
          });
        },
        /* what the visitor has chosen on the page: the episode in the player (unless it is the shared one) and the
           list's filters — changed while the link waited = they have moved on (openLinked) */
        choice: function () {
          var c = this.$store.audio.cur;
          return [c && c.id !== this.linkEp ? c.id : "", this.q.trim(), this.show, this.season, this.elang, this.sort].join("\n");
        },
        /* keyboard focus is in the link's note (which changes or goes away under it) */
        inNote: function () {
          var n = this.$refs.linkNote;
          return !!n && n.contains(document.activeElement);
        },
        /* the note's "Try again": the full list once more, for the episode the link names (the note keeps the focus) */
        retryLink: function () {
          var self = this, inNote = this.inNote();
          this.ready = false;
          this.failed = false;
          this.openLinked(true);
          if (inNote) this.$nextTick(function () { if (self.linkWait && self.$refs.linkNote) self.$refs.linkNote.focus(); });
        },
        /* the list's own "Try again": the full list — and, if a link still waits for it, its episode */
        retryIndex: function () {
          this.ready = false;
          this.failed = false;
          if (this.linkEp) this.openLinked(); else this.fetchIndex();
        },
        /* "Go to episode" on the offered episode: as the link would have opened it; the keyboard goes on from its row */
        openOffer: function () {
          var e = this.linkOffer;
          if (e) this.showLinked(e, true);
        },
        /* focus: the visitor asked for it from the note, which goes away — the row's play button takes the focus */
        showLinked: function (ep, focus) {
          var self = this;
          this.linkEp = "";
          this.linkWait = false;
          this.linkFail = false;
          this.linkOffer = null;
          this.linked = ep.id;
          if (!this.matcher()(ep)) this.clear(); // a filter that hides it gives way
          var s = this.$store.audio;
          if (!s.isCurrent(ep.id) && safeUrl(ep.a)) s.load(ep, false, null, true);
          this.syncUrl();
          // after the filter watchers (they reset `shown`): the list shows as far as the row, then the row is found
          // (the full list renders a moment later: x-if, then x-for) and scrolled to the middle of the window
          this.$nextTick(function () {
            var at = self.filtered.indexOf(ep);
            if (at >= self.shown) self.shown = Math.ceil((at + 1) / PAGE) * PAGE;
            var tries = 0;
            (function look() {
              var row = (pageEl || self.$el).querySelector('[data-ep="' + ep.id + '"]');
              if (row && row.offsetParent !== null) {
                scrollInto(row, "center");
                var b = focus && row.querySelector(".ep-art");
                if (b) { try { b.focus({ preventScroll: true }); } catch (e) { b.focus(); } }
                return;
              }
              if (++tries < 40) setTimeout(look, 50);
            })();
          });
        },
        /* An episode's share link: this page's address + ?ep=<id> (the build's own, so it is the same wherever it
           is shared from) */
        shareUrl: function (ep) { return ep && ep.id ? this.shareBase + "?ep=" + ep.id : this.shareBase; },
        isLinked: function (ep) { return !!this.linked && !!ep && ep.id === this.linked; },
        /* On a phone the chip rows scroll sideways: bring a chip pressed by the address into view. */
        revealChips: function () {
          var root = this.$el;
          this.$nextTick(function () {
            root.querySelectorAll(".chip-row").forEach(function (row) {
              var b = row.querySelector('[aria-pressed="true"]');
              if (!b || row.scrollWidth <= row.clientWidth) return;
              var r = b.getBoundingClientRect(), box = row.getBoundingClientRect();
              if (r.left < box.left || r.right > box.right) row.scrollLeft += r.left - box.left - 16;
            });
          });
        },
        epAt: function (i) { return this.initial[i] || { id: "" }; },
        /* newest episode of a show (from the page JSON, so it works before the index loads) */
        latestOf: function (key) { return LATEST[key] || { id: "" }; },
        get filtering() { return !!(this.q.trim() || this.show || this.season || this.elang || this.sort !== "new"); },
        /* the current filters as a test for one episode */
        matcher: function () {
          var terms = queryTerms(this.q.trim(), true), sh = this.show, se = this.season, el = this.elang;
          return function (ep) {
            if (sh && ep.sh !== sh) return false;
            if (se && String(ep.se) !== se) return false;
            if (el && ep.l !== el) return false;
            for (var i = 0; i < terms.length; i++) if (!heard(terms[i], ep._h || "")) return false;
            return true;
          };
        },
        get filtered() {
          var out = this.all.filter(this.matcher());
          return this.sort === "old" ? out.reverse() : out;
        },
        /* While the full list downloads, the server-rendered newest episodes that match
           stay visible: newest first they are exactly the top of the final list. */
        keep: function (ep) { return !this.filtering || (this.sort === "new" && this.matcher()(ep)); },
        get kept() {
          if (!this.filtering) return this.initial.length;
          return this.sort === "new" ? this.initial.filter(this.matcher()).length : 0;
        },
        get statusText() {
          if (this.client) { var n = this.filtered.length; return fmt(T.showing, { n: Math.min(this.shown, n), total: n }); }
          if (this.filtering) return ""; // total not known until the full list is here (the "Loading…" note shows)
          return fmt(T.showing, { n: this.initial.length, total: this.total });
        },
        clear: function () { this.q = ""; this.show = ""; this.season = ""; this.elang = ""; this.sort = "new"; this.shown = PAGE; },
        /* seasons belong to a show: switching show resets the season */
        setShow: function (key) { if (key !== this.show) this.season = ""; this.show = key; },
        /* show card "See episodes": filter the list to that show and scroll to it */
        pickShow: function (key) {
          this.setShow(key);
          var el = document.getElementById("episodes");
          if (el) scrollInto(el, "start");
        },
        /* show card "Play the latest": plays here; modifier-clicks keep the link (episode page) */
        playLatest: function (ep, ev) {
          if (ev && (ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey || ev.button > 0)) return;
          if (!ep || !ep.id || !safeUrl(ep.a)) return; // nothing playable → follow the link
          if (ev) ev.preventDefault();
          this.$store.audio.toggleEp(ep);
        },
        /* badge on rows of the non-primary shows ("Grapevine Weekly Open"), only when there are several shows */
        showBadge: function (ep) {
          if (!ep || SHOW_KEYS.length < 2 || !ep.sh || ep.sh === PRIMARY) return "";
          var s = SHOWS[ep.sh];
          return (s && (s.short || s.name)) || "";
        },
        /* …and its lang attribute: the badge's language where it is not the page's (the Grapevine Weekly Open's
           English name on /es/), else none (null removes the attribute) */
        badgeLang: function (ep) {
          var s = ep && SHOWS[ep.sh];
          return s && s.sl && s.sl !== LANG ? s.sl : null;
        },
        showName: showName,

        art: artFor,
        artSm: artSm,
        /* short helpers keep the 24+ server-rendered rows light */
        isCur: function (ep) { return this.$store.audio.isCurrent(ep && ep.id); },
        isOn: function (ep) { return this.$store.audio.isPlaying(ep && ep.id); },
        isBusy: function (ep) { var s = this.$store.audio; return s.loading && s.isCurrent(ep && ep.id); },
        isDone: function (ep) { return this.$store.audio.isDone(ep && ep.id); },
        pct: function (ep) { return this.$store.audio.pct(ep); },
        tog: function (ep) { this.$store.audio.toggleEp(ep); },
        rowCls: function (ep) { return (this.isCur(ep) ? "is-current " : "") + (this.isOn(ep) ? "is-playing " : "") + (this.isLinked(ep) ? "is-linked" : ""); },
        shareLabel: function (ep) { return T.share + ": " + ((ep && ep.t) || ""); },
        long: function (ep) { return !!(ep && ep.s && ep.s.length > 150); },
        /* language pill only when the list mixes languages (today every episode is in English) */
        foreign: function (ep) { return this.mixed && !!(ep && ep.l && ep.l !== LANG && ep.l !== "und"); },
        playLabel: function (ep) {
          var s = this.$store.audio;
          if (!ep) return T.play;
          var verb = s.isPlaying(ep.id) ? T.pause : s.resumeAt(ep) > 0 ? T.resume : T.play;
          return verb + ": " + (ep.t || "");
        },
        /* show card button: the visible words ("Play the latest" / "Pause") start the
           accessible name, then the episode title (WCAG 2.5.3 Label in Name) */
        latestText: function (ep) { return this.isOn(ep) ? T.pause : T.play_latest; },
        latestLabel: function (ep) { return this.latestText(ep) + (ep && ep.t ? ": " + ep.t : ""); },
        pillText: function (ep) {
          var s = this.$store.audio;
          if (!ep) return "";
          if (s.isPlaying(ep.id)) return T.playing;
          var at = s.timeFor(ep), du = s.durFor(ep);
          if (at > 0 && du > at && !s.isDone(ep.id)) return fmt(T.left, { t: mins(du - at) });
          return mins(ep.du) || T.play;
        },
        leftText: function (ep) {
          if (!ep) return "";
          var at = this.$store.audio.resumeAt(ep);
          return ep.du && at ? fmt(T.left, { t: mins(ep.du - at) }) : clock(at);
        },
        valueText: function (ep) {
          var s = this.$store.audio;
          return fmt(T.time_of, { a: clock(s.timeFor(ep)), b: clock(s.durFor(ep)) });
        },
      });
    });

    /* the sticky mini-player's `ep` is whatever is loaded. It also hides itself — the latest-episode card it stands in
       for comes on screen (a key that scrolls the page, Space or ↓, while a button of it has the keyboard): then too the
       keyboard is handed on (handOff) before it goes. */
    Alpine.data("miniPlayer", function () {
      return {
        get ep() { return this.$store.audio.cur || { id: "" }; },
        init: function () {
          var self = this;
          if (typeof this.$watch !== "function") return;
          this.$watch("$store.audio.mini", function (on) {
            if (!on && miniHasFocus()) handOff(self.$store.audio, false);
          });
        },
      };
    });

    /* ===== WATCH =====
       Round 41 (the owner: weekly open meetings and podcast episodes "can be filtered out by default, and so user can
       see them if they want by deselecting those filter … properly working set of extensive filters"):
         Show      four toggle chips, one per kind (KINDS) — the stories and ASL shares ("video") and the Shorts on by
                   default (DEFAULT_KINDS), the weekly open meetings' recordings and the podcast's episodes off; a
                   line under them says which of those two are hidden and how many (hiddenText; no line while no
                   chip is on — the empty list says what to do). Pure toggles: none on → nothing.
         Language  All / English / Español · Year · Length (under 5 min, 5–20, over 20; an unknown length is only in
                   "Any") · Playlist (the channel's own, not the two that are kinds — an AND filter of its own) ·
                   Sort (newest, oldest, title A–Z, longest, shortest) · search (title, the YouTube title, playlist
                   names, the kind's own words — its chip's and its badge's, in both languages: "weekly", "reunión
                   abierta", "podcast", a word or its beginning, never a piece inside one: "dios" is not in "episodios"
                   —, beside one of those the other words of its official names — "Grapevine Weekly Open AA Meeting",
                   "el podcast de AA Grapevine": KIND_NAMES; "aa" alone finds the titles that hold it, not every
                   recording —, a date written in either language: a recording's whole YouTube title, "…, November
                   25, 2026" or "… 25 de noviembre de 2026", finds it, "Nov. 25" too (dated, DATE_WORD: a whole date,
                   never "November 2" in "November 25"; a month's name from its fourth letter: "set" is not
                   "setiembre"; the everyday words beside one too, "el 6 de mayo" on an English page: DATE_NAMES), "A.A."
                   as "AA", a full stop or a browser tab's " - YouTube" at the end or quotes round it or not, the season and
                   episode: "season 2", "s2", "temporada 2", "t2", "episode 4", "e4", "s1e4", a
                   card's own "S11 · E22" — a season or an episode as a whole word: "s1" is never season 11;
                   queryTerms, found; "season" or "episodio" alone finds every numbered one). The "Latest video" at
                   the top of the page (skipId) is in no list and no count until there is a search: a search finds,
                   lists and counts it like any other ("Showing 1 of 1", not "No videos match" under it). Its year,
                   language, kind and length are offered all the same (the server's: mediaWatchCounts), and a list that
                   is empty only because it leaves it out says so (onlyLatest). On a phone the
                   four menus fold behind "More filters" (moreOpen) — folded on arrival too when the address chose
                   one of them, so a playlist's link has its first video on the screen; each one that is set is then
                   a pill beside the button, which names it and takes it off (applied, drop) —, and the chips and
                   the hidden line say it in fewer words (hiddenShort; watch.njk, media.css). A chosen option shows
                   its label without its count (optText).
       The default is a state like any other: `filtering` means "differs from the default", "Reset filters" returns
       to it, and the server renders it (its 24 cards, "Showing 24 of N", every count). Any other state needs the full
       list (/videos-index.json, every video); until it is in, the counts are the server's and the server's cards
       that the filter keeps stay only where they already are in the final list (keep: none moves up). Once it is in, each
       count is of the videos that pass every OTHER filter (facets: what a tap on it would show). While it loads the
       server's grid keeps the room the list will take (holdGrid / holdRange: no blank grid that the cards then push
       down, no 24 cards' room that a short list gives back; an unknown count — a search — down to the foot of the
       screen at most, an empty list's message keeping that room; "Load more" unseen: held), and the
       browser's own grid takes its place in the same frame (watch.njk :hidden, not x-show, which waits a frame), the page's scroll
       anchoring off for that frame (the first "Load more" no longer throws the view back to the first cards); "Load
       more" hands the keyboard to the first new card (more).
       The address follows every filter (shareable; replaceState): type (a comma list of kinds, only when it is not
       the default — ?type=short, the hero card's "All Shorts", is still the Shorts alone), lang, pl, year, len,
       sort, q. A playlist's link (?pl= without type: Listen's La Viña card) shows every kind in it; leaving that
       playlist ("All playlists") goes back to the default kinds unless a chip was touched (implied). Kinds the
       visitor chose beside a playlist are written (every kind too: ?type=video,short,weekly,podcast&pl=…), so the
       address opens the same state again.
       Round 43 (the owner: "when a monitor is wide it leaves a empty box … calculated dynamically from anywhere between
       15 to 24, that way whatever grid the page displays is always full"): how many cards show is worked out from the
       grid's columns, counted as the browser drew them (cols: watch.njk's ruler, an empty grid like the list's) — a
       page is the most full rows 24 cards fill (page, fullRows: 24 in one to four columns, 20 in five), "Load more"
       adds a page. While the list goes on past what shows, what shows ends in a full row — after a window is resized or
       turned, or a text size that changes the columns, too (fitGrid): the first page is then the new columns' own (24 in
       four columns, 20 in five, 24 in four again: never more than 24), and after "Load more" the last row is filled with the
       next videos, none that was asked for goes away (limit: `shown`, the last row filled up). Nor does the card that has
       the keyboard, or whose video is playing, go away: on the last four of the 24, as four columns become five, its row
       is filled up instead (25, the full list fetched for it — fillRow). Only the end of the list is a short row; a list of
       24 or fewer is shown whole. In the server's grid the cards past the limit are hidden (watch.njk :hidden), before this
       script by areas/media.css, where it has five columns.
       KINDS / DEFAULT_KINDS / lenOf: keep in sync with WATCH_KINDS / WATCH_DEFAULT_KINDS / lenBucket in
       eleventy/filters/media.js (a test compares them); KIND_WORDS with media.json's chip and badge words, KIND_NAMES
       with the names the cards' titles lose (WO_PREFIXES there) and the channel's (a test too). */
    var KINDS = ["video", "short", "weekly", "podcast"];
    var DEFAULT_KINDS = ["video", "short"];
    var LENS = ["short", "medium", "long"];
    var SORTS = ["new", "old", "az", "long", "short"];
    var WATCH_KEYS = ["q", "types", "vlang", "pl", "year", "len", "sort"]; // the filters (watched: the list, the address)
    var URL_KEYS = ["type", "pl", "lang", "year", "len", "sort", "q"];
    /* a length in seconds → "short" (< 5 min) | "medium" (5–20 min) | "long" (> 20 min) | "" (unknown) */
    function lenOf(du) {
      var s = Math.round(Number(du) || 0);
      return s <= 0 ? "" : s < 300 ? "short" : s <= 1200 ? "medium" : "long";
    }
    /* a video's year in the site's time zone: y where the server wrote one (it differs from the date's own), else
       the year its date starts with */
    function yearOf(v) {
      var y = v && v.y ? String(v.y) : String((v && v.d) || "").slice(0, 4);
      return /^\d{4}$/.test(y) ? y : "";
    }
    /* whether a Set of kinds holds exactly the kinds of a list */
    function sameKinds(set, list) {
      if (!set || set.size !== list.length) return false;
      for (var i = 0; i < list.length; i++) if (!set.has(list[i])) return false;
      return true;
    }
    function bump(o, k) { if (k !== "" && k != null) o[k] = (o[k] || 0) + 1; }
    /* A kind's own words in a video's search text, both languages (a visitor types what the page shows): its chip
       (media.kind_weekly, media.kind_podcast; a phone's shorter media.kind_*_short are words of those) and its
       badge (media.show_short_weekly / show_short_weekly_lv — the
       meeting's own, by the recording's meeting —, media.kind_podcast_badge). Keep in step with media.json (a test
       compares them), and the plural of "podcast"; norm()'d when used. */
    var KIND_WORDS = {
      weekly: "weekly open meetings reuniones abiertas semanales",
      weekly_gv: "grapevine weekly open",
      weekly_lv: "la viña open meeting reunión abierta de la viña",
      podcast: "podcast podcasts episodes episodios del podcast",
    };
    function kindWords(v) {
      if (!v) return "";
      if (v.k === "weekly") return KIND_WORDS.weekly + " " + (v.w === "lv" ? KIND_WORDS.weekly_lv : KIND_WORDS.weekly_gv);
      return v.k === "podcast" ? KIND_WORDS.podcast : "";
    }
    /* The official names of the two weekly open meetings and of the podcast, both languages — YouTube's, the podcast
       apps', the site's: no card's title says them (a recording's is "Meeting of November 25, 2026", an episode's its
       own) and their playlists are the chips, so a search for "Grapevine Weekly Open AA Meeting" found one video, for
       "AA Grapevine's Podcast" none. Most of their words are everybody's ("aa", "grapevine", "de", "the"): such a word
       finds that kind only beside one of its chip's words (kindKeys: "weekly", "open meeting", "reunión", "podcast",
       "episode" … from three letters on; for La Viña's meeting also "viña") — "aa" alone is the titles that hold it, not
       318 recordings (named). Each meeting's has the language the site says beside it ("(en inglés)", "(in Spanish)"),
       "virtual" (the site's own "reunión virtual abierta") and the "del" of a Spanish card's title ("Reunión del 25 de
       noviembre de 2026"); La Viña's also what YouTube and its own site call its recordings, "el podcast de La Viña". */
    var KIND_NAMES = {
      weekly_gv: "the grapevine's grapevine weekly virtual open aa meeting recordings of alcoholics anonymous in english " +
        "las grabaciones de la reunión virtual abierta semanal de aa alcohólicos anónimos de grapevine en inglés reunión del",
      weekly_lv: "the la viña's la viña weekly virtual open aa meeting recordings of alcoholics anonymous in spanish podcasts " +
        "las grabaciones de la reunión virtual abierta semanal de aa alcohólicos anónimos de la viña en español reunión del el podcast de la viña",
      podcast: "the aa grapevine's grapevines grapevine podcast podcasts episodes of los episodios del el podcast de aa grapevine de la grapevine",
    };
    function kindNames(v) {
      if (!v) return "";
      if (v.k === "weekly") return v.w === "lv" ? KIND_NAMES.weekly_lv : KIND_NAMES.weekly_gv;
      return v.k === "podcast" && v.c !== "lv" ? KIND_NAMES.podcast : "";
    }
    /* a kind's chip words (both languages), the short ones left out ("del"); La Viña's meeting's: its magazine's name too
       ("La Viña's", and so "Viña") */
    function kindKeys(v) {
      var words = !v || (v.k !== "weekly" && v.k !== "podcast") ? "" : KIND_WORDS[v.k] + (v.w === "lv" ? " viña's" : "");
      return words.split(" ").filter(function (w) { return w.length > 3; }).join(" ");
    }
    /* kindNames or kindKeys as a search text (prep: _n, _k), each text made once: the same few are every recording's and
       every episode's, and norm'd again for each of them they slowed the list on a slow phone */
    var KIND_TEXT = {};
    function kindText(s) { return KIND_TEXT[s] || (KIND_TEXT[s] = s ? " " + searchText([s]) + " " : ""); }
    /* The everyday words of a date, both languages (a title has them in its own only): they count beside a month or a
       date of the video's titles — "noviembre de 2026", "el 6 de mayo", "in November" (named) */
    var DATE_NAMES = " the of in on el la de del en ";
    /* A search's words (round 41 review). A season or an episode reads as the cards write it: "season 2", "temporada
       2", "temp 2", "t2", "s02" → s2; "episode 4", "episodio 4", "ep. 4", "e04" → e4; "s1e4", "s01e04", "t1e4" →
       s1 e4 (a card's own "S11 · E22": the "·" is no word). Such a word (SE_WORD) is a whole word of the search text
       — a video's carries its own " s11 e22 " (prep) —, so "s1" is never season 11 and "season 2" never "2" anywhere;
       every other word is found anywhere in its titles and playlists' names, as before, or from the start of a word
       the page adds (found). Brackets, commas and the like separate words (a title's
       "[Temporada 1, Episodio 4]" typed as it reads), a full stop after a word is none of it ("Podcast.", "Nov. 25" —
       an initial keeps its own: "Mike R." is not every Mike), quotes round words neither ("'AA Grapevine's Podcast'" —
       not the "'17" of a title's "May-Jun '17"), nor the " - YouTube" a browser tab writes after a title, with the "(3) "
       before it (YouTube's count of notifications: TAB_COUNT — a "(3) " of any other search is a 3). */
    var SE_WORD = /^[se]\d+$/;
    /* norm'd, the brackets, commas and the like as spaces, the full stops after a number or a word of two letters or
       more gone, a space at each end */
    function spaced(s) {
      return " " + (norm(s).replace(/[\[\](){},;:!?¿¡"“”«»·•|…]/g, " ") + " ").replace(/([a-z0-9\u00f1']{2}|\d)\.+(?=\s)/g, "$1");
    }
    /* A date written out in either language — "november 25 2026", "25 november", "25 de noviembre de 2026", "1.º de
       abril" (spaced: no commas), the month written short too ("nov 25", "25 dic": MONTHS_SHORT) — as one whole word
       (DATE_WORD): "d2026-11-25", without a year "d11-25". In a search it takes the place of its words (queryTerms);
       of a title it gives the words put(month, day, year, the month as written) keeps. A search's date without a year
       keeps the month as typed too ("d5-17~may": found). ("set" is no month here: an English word, "set 2".) */
    var DATE_WORD = /^(d(?:\d{4}-)?\d{1,2}-(\d{1,2}))(?:~([a-z]+))?$/;
    var MONTHS = ["january enero", "february febrero", "march marzo", "april abril", "may mayo", "june junio", "july julio",
      "august agosto", "september septiembre setiembre", "october octubre", "november noviembre", "december diciembre"];
    var MONTHS_SHORT = ["jan ene", "feb", "mar", "apr abr", "may", "jun", "jul", "aug ago", "sep sept", "oct", "nov", "dec dic"];
    var MONTH_NO = {};
    [MONTHS, MONTHS_SHORT].forEach(function (list) {
      list.forEach(function (names, i) { names.split(" ").forEach(function (w) { MONTH_NO[w] = i + 1; }); });
    });
    var MONTH = "(" + Object.keys(MONTH_NO).join("|") + ")", YEAR = "(?:\\s+(?:del?\\s+)?(\\d{4}))?(?=\\s)";
    var MONTH_DAY = new RegExp("(\\s)" + MONTH + "\\s+(\\d{1,2})(?:st|nd|rd|th)?" + YEAR, "g");
    var DAY_MONTH = new RegExp("(\\s)(\\d{1,2})(?:st|nd|rd|th|\\.?º)?\\s+(?:de\\s+|of\\s+)?" + MONTH + YEAR, "g");
    function dated(s, put) {
      var one = function (m, sp, name, day, year) {
        day = Number(day);
        return day < 1 || day > 31 ? m : sp + put(MONTH_NO[name], day, year ? Number(year) : 0, name);
      };
      return s.replace(MONTH_DAY, one).replace(DAY_MONTH, function (m, sp, day, name, year) { return one(m, sp, name, day, year); });
    }
    function dateWord(month, day, year) { return "d" + (year ? year + "-" : "") + month + "-" + day; }
    /* a title's month and number that are no written-out date — "May-Jun '17" —: each such pair (a word between them at
       most), "~may-17" and "~jun-17", so a search for "may 17" still finds the title that holds both words (not
       "mayo 17", nor May 17's recording) */
    var MONTH_NEAR = new RegExp("(\\s)" + MONTH + "(?=(?:\\s+\\S+)?\\s+'?(\\d{1,2})\\s)", "g");
    /* A title's dates → put(word, month): the written-out ones (with and without their year; a dash is no part of one:
       "November 25-26", "- May 4 -"), then, in what is left of it, the pairs (MONTH_NEAR; no month) */
    function titleDates(t, put) {
      var rest = dated(spaced(t).replace(/[-\u2010-\u2015]/g, " "), function (month, day, year) {
        put(dateWord(month, day, 0), month);
        if (year) put(dateWord(month, day, year), month);
        return "";
      });
      rest.replace(MONTH_NEAR, function (m, sp, name, day) { put("~" + name + "-" + Number(day), 0); return m; });
    }
    /* whether a video's text (norm'd: prep) has a month's name at all: only then, and with a digit, can one of its titles
       have a date (cheap: most titles have none, and reading every one slowed the list on a slow phone) */
    var ANY_MONTH = new RegExp("\\b" + MONTH + "\\b");
    var TAB_COUNT = /^\s*\(\d+\)\s+(?=\S.*\s[-\u2010-\u2015]\s+youtube\s*$)/i;
    /* (wordsOnly: Listen's — a date stays its words, each found anywhere in an episode's text, as before: Listen keeps
       no index of its titles' dates) */
    function queryTerms(q, wordsOnly) {
      var s = spaced(q.replace(TAB_COUNT, "")).replace(/(\s)'+(?!\d)/g, "$1").replace(/'+(?=\s)/g, "").replace(/(\S\s+)[-\u2010-\u2015]\s+youtube\s+$/, "$1");
      s = s.replace(/(\s)[st](\d+)[x.\-]?ep?(\d+)(?=\s)/g, function (m, sp, n, e) { return sp + "s" + Number(n) + " e" + Number(e); });
      s = s.replace(/(\s)(?:season|temporada|temp|s|t)\.?\s*(\d+)(?=\s)/g, function (m, sp, n) { return sp + "s" + Number(n); });
      s = s.replace(/(\s)(?:episode|episodio|ep|e)\.?\s*(\d+)(?=\s)/g, function (m, sp, n) { return sp + "e" + Number(n); });
      if (!wordsOnly) s = dated(s, function (month, day, year, name) { return dateWord(month, day, year) + (year ? "" : "~" + name); });
      return s.split(/\s+/).filter(function (w) { return w && !/^[\-–—.&+*\/\\#'’_~=<>]+$/.test(w); });
    }
    /* whether a video (prep: _h, _w) has a word of the search: a season or an episode (SE_WORD) as a whole word of
       its titles' text; any other word anywhere in its titles and playlists' names, or as the start of one of the
       words the page adds (its kind's, "season" …: "episod" finds "episodios", "dios" does not) — of its dates' months
       (_m, inMonths) from the fourth letter, or the whole name: "novi" and "may", not "set" or "ago" in "setiembre" and
       "agosto" on an English page —; a date (DATE_WORD) as a whole word of its titles' dates (_d), or as a pair in them as typed
       (MONTH_NEAR: "may 17", "May-Jun '17") */
    function found(t, v) {
      var h = v._h || "", date = DATE_WORD.exec(t), d = v._d || "";
      if (date) return d.indexOf(" " + date[1] + " ") !== -1 || (!!date[3] && d.indexOf(" ~" + date[3] + "-" + date[2] + " ") !== -1);
      if (SE_WORD.test(t)) return h.indexOf(" " + t + " ") !== -1;
      return h.indexOf(t) !== -1 || (v._w || "").indexOf(" " + t) !== -1 || inMonths(t, v);
    }
    function inMonths(t, v) { return (v._m || "").indexOf(" " + t + (t.length > 3 ? "" : " ")) !== -1; }
    /* …or is the start of a word of its kind's official names (_n), beside a word of the search that starts one of its
       chip's (_k, three letters at least): "grapevine weekly open aa meeting", "aa grapevine's podcast" — or that word, or
       an everyday word of a date (DATE_NAMES), beside a month or a date of its titles: "noviembre de 2026", "el 6 de mayo" */
    function named(t, v, terms) {
      var kind = (v._n || "").indexOf(" " + t) !== -1, date = !!v._m && DATE_NAMES.indexOf(" " + t + " ") !== -1;
      return (kind || date) && terms.some(function (w) {
        return DATE_WORD.test(w) ? found(w, v) : w.length > 2 && ((kind && v._k.indexOf(" " + w) !== -1) || inMonths(w, v));
      });
    }
    var PILL_LONG = 40; // a phone's pill of more characters than this is long (applied: wide)
    var RESET_FRAMES = 10; // reset(): at most this many frames for the Reset button to leave the screen
    /* the next animation frame (a hidden tab has none: a timer, as Alpine's own x-show does) */
    function nextFrame(fn) {
      if (document.visibilityState === "visible" && typeof window.requestAnimationFrame === "function") window.requestAnimationFrame(fn);
      else setTimeout(fn, 16);
    }
    /* The room under a grid down to the foot of the screen, with the grid where a link to its section (#videos)
       puts it — the section at the top of the window, under the header (html's scroll-padding-top) — or where it is
       now if that is higher up the screen (the window scrolled further down). 0 when the grid starts below it. */
    function roomBelow(grid) {
      var sec = grid.closest("section") || grid, top = grid.getBoundingClientRect().top;
      var pad = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) || 0;
      var landed = pad + top - sec.getBoundingClientRect().top;
      return Math.max(0, Math.floor((window.innerHeight || document.documentElement.clientHeight) - Math.min(top, landed)));
    }
    /* An element's height as shown — one that x-show or x-cloak hides is shown for the measure and hidden again at
       once (one task: nothing drawn between). 0 for none. */
    function boxHeight(el) {
      if (!el) return 0;
      var cloak = el.hasAttribute("x-cloak"), was = el.style.display;
      if (cloak) el.removeAttribute("x-cloak");
      el.style.display = "block";
      var h = el.getBoundingClientRect().height;
      el.style.display = was;
      if (cloak) el.setAttribute("x-cloak", "");
      return Math.max(0, Math.ceil(h));
    }
    /* The height of a grid's first n cards' rows (from its top to the n-th card's bottom), every card in its place
       for the measure — the ones x-show or the limit hides put back for it and hidden again at once (one task: nothing
       drawn between), so it is right whenever it is taken: before or after the filter hid them, at any width. */
    function slotsHeight(grid, n) {
      var cards = grid.children, back = [], h = 0;
      if (!n || !cards.length || grid.hidden) return 0;
      for (var i = 0; i < cards.length; i++) {
        var el = cards[i];
        if (el.style.display === "none" || el.hidden) { back.push([el, el.style.display, el.hidden]); el.style.display = ""; el.hidden = false; }
      }
      var last = cards[Math.min(n, cards.length) - 1];
      if (last) h = last.getBoundingClientRect().bottom - grid.getBoundingClientRect().top;
      back.forEach(function (b) { b[0].style.display = b[1]; b[0].hidden = b[2]; });
      return Math.max(0, Math.ceil(h));
    }
    /* How many columns the browser gave a grid: its computed track list, one length for each ("341.6px 341.6px …"; a grid
       that is not drawn, or has no width, has none to count: "none", "0px", or the rule as it was written). 0 when it
       cannot be told. */
    function columnsOf(grid) {
      var s = grid && typeof window.getComputedStyle === "function" ? window.getComputedStyle(grid).gridTemplateColumns || "" : "";
      var tracks = s.trim().split(/\s+/);
      return tracks.every(function (t) { return /^[\d.]+px$/.test(t) && parseFloat(t) > 0; }) ? tracks.length : 0;
    }
    /* The most cards of a page's 24 (PAGE) that fill whole rows of this many columns: 24 in one, two, three, four, six
       or eight, 21 in seven, 20 in five (0, not known: 24). */
    function fullRows(cols) { return cols > 0 && cols <= PAGE ? PAGE - (PAGE % cols) : PAGE; }

    Alpine.data("videoPage", function () {
      var initial = Array.isArray(INITIAL.items) ? INITIAL.items.slice() : [];
      var COUNTS = INITIAL.counts && typeof INITIAL.counts === "object" ? INITIAL.counts : null; // the server's (default view)
      var YEARS = Array.isArray(INITIAL.years) ? INITIAL.years.map(String) : [];
      var DUR = INITIAL.dur !== false; // some video's length is known (the Length menu and the length sorts)
      var PL_KINDS = INITIAL.plKinds && typeof INITIAL.plKinds === "object" ? INITIAL.plKinds : {};
      var BY_KIND = INITIAL.byKind && typeof INITIAL.byKind === "object" ? INITIAL.byKind : null; // (holdRange)
      var collator = null;
      try { collator = new Intl.Collator(LANG, { sensitivity: "base", numeric: true }); } catch (e) { collator = null; }
      // the list and the counts of the current filters, worked out once per state (many bindings read them)
      var memo = { key: null, list: [], facets: null };
      var ssrGrid = null; // the server's grid (data-watch-ssr): holdGrid keeps its height while the full list loads
      var wasClient = false; // (the client watcher: the swap to the browser's grid)
      var ruler = null; // an empty grid like the list's (data-watch-ruler): the columns are counted on it, whichever grid is shown
      var featured = null, featuredAt = 0; // the "Latest video" (the page's JSON) and its place among the server's cards: a search lists it
      var moreBtn = null; // "More filters" (phones): a pill that is taken off hands it the keyboard (drop)
      /* a video's search text in two parts, a space at each end of each. _h: its titles, its playlists' names, then
         its own season and episode as whole words (" s11 e22 ": queryTerms) — a word of the search is found anywhere
         in it, as before. _w: the words the page adds — its kind's (kindWords) and, for a numbered one, "season
         temporada" / "episode episodio" (each alone finds every numbered one, as the placeholder says — not only the
         titles that write them; with a number they are s2 / e4: queryTerms) — found only from the start of one of
         them ("episod", "temporada", "reunion": a word or its beginning), never inside one: "dios" is in no title of
         most podcast episodes, only inside "episodios del podcast" (round 41 review: it found all 271). A title with
         a date adds its month in both languages (_m), and the date itself to _d (DATE_WORD: " d11-25 d2026-11-25 ",
         found from a search in either language; titleDates). _n, _k: its kind's official names and its chip's words (named).
         (since round 50, finders-6) its playlists' names in BOTH languages (the index's pa: the other language's, where
         it differs): "ASL" found the 1 English title that says it on /watch/ and all 25 on /es/watch/ ("Lengua de señas
         americana (ASL)"); "women" nothing on /es/watch/ ("Mujeres en AA"). */
      var prep = function (v, src) {
        var names = (src && src.playlists) || [], alts = (src && Array.isArray(src.pa)) ? src.pa : [];
        var se = v.se != null && v.se !== "", ep = v.ep != null && v.ep !== "";
        var pls = (v.p || []).map(function (i) { return names[i]; }).concat((v.p || []).map(function (i) { return alts[i]; }));
        v._h = " " + searchText([v.t, v.o].concat(pls)) +
          (se ? " s" + Number(v.se) : "") + (ep ? " e" + Number(v.ep) : "") + " ";
        var dates = [], months = [];
        [v.t, v.o].forEach(function (t) {
          if (t && /\d/.test(t) && ANY_MONTH.test(v._h)) titleDates(t, function (w, month) { dates.push(w); if (month) months.push(MONTHS[month - 1]); });
        });
        v._d = dates.length ? " " + dates.join(" ") + " " : "";
        v._m = months.length ? " " + months.join(" ") + " " : "";
        v._w = " " + searchText([kindWords(v), se ? "season temporada" : "", ep ? "episode episodio" : ""]) + " ";
        v._n = kindText(kindNames(v));
        v._k = v._n && kindText(kindKeys(v));
      };
      /* a video's place in a list, newest first: before the first that is not newer */
      var placeOf = function (v, list) {
        var time = function (x) { return Date.parse(x.d || "") || 0; };
        var at = list.findIndex(function (x) { return time(x) <= time(v); });
        return at === -1 ? list.length : at;
      };
      return mix(listBase(initial, prep), {
        /* a full list older than the page (the HTTP cache, the service worker's saved copy on a slow connection) may
           not have the "Latest video" yet: in its place, its playlists' places by their names in that list — a search
           finds it there too (it answered "Showing 0 of 0" under the video itself) */
        complete: function (items, data) {
          if (!featured || items.some(function (v) { return v.id === featured.id; })) return items;
          var mine = INITIAL.playlists || [], theirs = data.playlists || mine, v = mix({}, featured), at = placeOf(v, items);
          v.p = (featured.p || []).map(function (i) { return theirs.indexOf(mine[i]); }).filter(function (i) { return i !== -1; });
          prep(v, { playlists: theirs, pa: data.playlists ? data.pa : INITIAL.pa });
          return items.slice(0, at).concat(v, items.slice(at));
        },
        playlists: Array.isArray(INITIAL.playlists) ? INITIAL.playlists : [],
        types: new Set(DEFAULT_KINDS), // the kinds shown (always replaced, never changed in place: the watchers see it)
        vlang: "", // "" | "gv" | "lv"
        pl: "", // a playlist's index in `playlists`, as text ("" = any)
        year: "", // "2026" …
        len: "", // "" | "short" | "medium" | "long"
        sort: "new", // SORTS
        defTotal: 0, // how many videos the default view lists (data-total: the server's "Showing 24 of N")
        implied: false, // every kind is on only because a playlist's link said nothing of kinds (readUrl)
        moreOpen: false, // phones: the Year / Length / Sort / Playlist menus unfolded ("More filters"; folded on arrival)
        cols: 0, // the grid's columns, as drawn (fitGrid; 0: not known yet — then every count is as for 24)
        own: false, // the default view stays in the browser's grid: a 25th card filled a row (fillRow)
        cur: null,
        opener: null,

        init: function () {
          var self = this;
          this.skipId = this.$el.dataset.skip || "";
          if (INITIAL.featured && INITIAL.featured.id && INITIAL.featured.id === this.skipId) {
            featured = INITIAL.featured;
            prep(featured, INITIAL);
            featuredAt = placeOf(featured, initial);
            this.fallback = initial.slice(0, featuredAt).concat(featured, initial.slice(featuredAt));
          }
          ssrGrid = this.$el.querySelector("[data-watch-ssr]");
          moreBtn = this.$el.querySelector(".watch-more-toggle");
          ruler = this.$el.querySelector("[data-watch-ruler]");
          this.fitGrid();
          var fromUrl = this.readUrl();
          this.setupList(WATCH_KEYS);
          this.defTotal = this.total;
          if (this.filtering) { this.holdGrid(); this.fetchIndex(); } // the watchers only see later changes
          if (fromUrl) this.syncUrl(); // drop values that don't apply (an unknown playlist, …)
          // leaving the playlist a link opened with every kind ("All playlists"): back to the default kinds — unless
          // a chip was touched since (before the address is written: the kinds are part of it)
          this.$watch("pl", function (v) {
            if (v === "" && self.implied) { self.implied = false; self.types = new Set(DEFAULT_KINDS); }
          });
          WATCH_KEYS.forEach(function (k) { self.$watch(k, function () { self.holdGrid(); self.syncUrl(); }); });
          // the columns counted again whenever they may have changed: the ruler's one cell is as wide as a column, so its
          // width changes with the list's and with their number — a window resized or turned, a text size (the list's own
          // width may stay) — and (round 41) a held grid measured again then: at another width (or before the page's
          // fonts were in: a title on more lines) it would be too tall or too short. A ResizeObserver: after the page's
          // own layout of the new width, not at the window's resize event, and before it is drawn (never a frame with a
          // hole); on the ruler, whose own size nothing here changes (the grids' change with the cards they show).
          var again = function () { if (ssrGrid && ssrGrid.style.minHeight) self.holdGrid(); };
          if (ruler && ruler.firstElementChild && typeof window.ResizeObserver === "function") {
            new window.ResizeObserver(function () { self.fitGrid(); again(); }).observe(ruler.firstElementChild);
          }
          if (document.fonts && document.fonts.ready) document.fonts.ready.then(again);
          this.$watch("ready", function () { self.fillRow(); });
          // The browser's grid takes the server's place (the full list in under a filter, or the first "Load more"):
          // the page's scroll anchoring off for that frame. With it on, the browser kept a card or the "Load more"
          // row where it was on the screen as the grids changed places, and the view jumped thousands of pixels up
          // (to the first cards) or down. Off, the view stays: the browser's first cards are where the server's were.
          this.$watch("client", function (on) {
            if (on && !wasClient) {
              self.handOver();
              var de = document.documentElement;
              de.style.overflowAnchor = "none";
              nextFrame(function () { nextFrame(function () { de.style.overflowAnchor = ""; }); });
              // (hidden now: its hold is over — an empty list's message keeps the room it held, so what comes after
              // it stays where it was: holdGrid; not when the list could not load: the server's cards were all it had)
              var empty = self.$el.querySelector("[data-watch-empty]");
              if (ssrGrid && ssrGrid.style.minHeight && empty && !self.failed && !self.filtered.length) empty.style.minHeight = ssrGrid.style.minHeight;
              if (ssrGrid) ssrGrid.style.minHeight = "";
            }
            wasClient = !!on;
          });
        },
        /* the browser's grid in the server's place (listBase's, and own) */
        get client() { return this.ready && (this.filtering || this.shown > PAGE || this.own); },
        /* How many cards a page is: as many full rows as 24 fill (fullRows) */
        get page() { return fullRows(this.cols); },
        /* `shown` with its last row filled up: the next multiple of the columns */
        get rounded() { var c = this.cols || 1; return Math.ceil(this.shown / c) * c; },
        /* How many cards are on the screen at most (listBase: visible, hasMore, statusText): whole rows — but a list of
           24 or fewer is shown whole, its last row the list's end (no "Load more" for one to four videos; without
           JavaScript the server's 24 are all there is). */
        get limit() {
          var n = this.rounded;
          return n < PAGE && (this.client ? this.filtered.length : this.defTotal || this.total) <= PAGE ? PAGE : n;
        },
        /* The columns counted on the ruler (as drawn: the window, the list's own width and the text size all decide them).
           Until "Load more" the cards are the first page of those columns: as the page starts, nothing drawn between
           (the stylesheet's part, data-watch-fill, is over: the cards' own :hidden says the same), and whenever they
           change — another width, another text size: 24 in four, 20 in five, 24 again, with nothing to download. After it
           the row that became short is filled up (rounded). How many show depends on what was asked for and on the
           columns only, never on the widths passed on the way — but the card in use (cardAt) stays, its row filled up. */
        fitGrid: function () {
          var n = columnsOf(ruler), first = !this.cols;
          if (!n || n === this.cols) return;
          var at = first ? -1 : this.cardAt(this.client ? this.$refs.cards : ssrGrid);
          this.cols = n;
          if (this.shown <= PAGE && at < this.page) this.shown = this.page;
          else if (at >= this.limit) this.shown = at + 1;
          if (first && ssrGrid) ssrGrid.removeAttribute("data-watch-fill");
          if (!first) this.fillRow();
        },
        /* where the keyboard is: while a video plays, the link it was opened from (the player's close gives it back) */
        keysAt: function () { return this.opener || document.activeElement; },
        /* which of a grid's cards is in use, the keyboard on it (0 the first; -1: none) */
        cardAt: function (grid) {
          var a = this.keysAt(), card = grid && a && a !== document.body && grid.contains(a) ? a.closest("article") : null;
          return card ? [].indexOf.call(grid.getElementsByTagName("article"), card) : -1;
        },
        /* The default view in the server's grid, the card in use one of the last four of its 24 as four columns become
           five: they stay, so a 25th fills the row — the full list is fetched for it (as a rule it is in already: the end
           of the list came near) and the browser's grid takes over, and stays (own: not the server's again at the next
           width). The list could not load: the 24 stay (and fillRow looks again after "Try again": the ready watcher). */
        fillRow: function () {
          if (this.own || this.filtering || this.shown > PAGE || this.rounded <= PAGE || (this.defTotal || this.total) <= PAGE) return;
          if (!this.ready) { this.fetchIndex(); return; }
          if (!this.failed) this.own = true;
        },
        /* The keyboard on a card of the server's grid (a link, its Share button) as the browser's takes its place (a
           window made wider: fillRow; the full list in): it goes on from the same card's, in the new grid — while a
           video plays, once its player closes (onClose). */
        handOver: function () {
          var self = this, a = this.keysAt(), at = this.cardAt(ssrGrid), what = a && a.tagName === "BUTTON" ? "button" : "h3 a";
          if (at === -1) return;
          this.$nextTick(function () {
            var now = document.activeElement, grid = self.$refs.cards, to = grid && grid.getElementsByTagName("article")[at];
            to = to && to.querySelector(what);
            if (!to) return;
            if (self.opener === a) { self.opener = to; return; }
            if (now && now !== a && now !== document.body) return; // (gone on elsewhere)
            try { to.focus({ preventScroll: true }); } catch (e) { to.focus(); }
          });
        },
        /* While the full list downloads under a filter, the server's grid keeps the room the list will take
           (holdRange): the cards the filter hides leave a space, not a hole the browser's cards then push everything
           down into (the "Load more" row, the footer — the page jumped once the list was in), and no more room than
           the list can fill (a held page's height that a short list then gave back pulled the footer up as far).
           Where the count is known (n = most) exactly that many cards' rows; where it is not (a search, a playlist
           beside a language, year or length) the rows of the cards it surely has (n), or more — down to the foot of
           the screen, never past the rows of the most it can have: whatever it then finds, what comes after the
           grid stays below the screen until it is in (round 41 review: ?type=podcast&q=… held 24 cards' room and
           found none — layout shift 0.2–0.27 at 1440–1920px). Measured with every card in place (slotsHeight), at
           today's width (again after a resize); back to its own height otherwise. A list that turns out empty
           gives its room to the empty state (the client watcher), so nothing under it moves up either; a list that
           surely has none holds that message's own room (boxHeight). */
        holdGrid: function () {
          var empty = this.$el.querySelector("[data-watch-empty]");
          if (empty) empty.style.minHeight = ""; // (a former empty list's room: a new state, its own)
          if (!ssrGrid) return;
          var h = 0;
          if (this.held) {
            var r = this.holdRange();
            // (none surely: the room of the empty list's message, which then takes the place — "no video matches")
            h = r.n ? slotsHeight(ssrGrid, r.n) : boxHeight(empty);
            if (r.most > r.n) h = Math.max(h, Math.min(slotsHeight(ssrGrid, r.most), roomBelow(ssrGrid)));
          }
          ssrGrid.style.minHeight = h ? h + "px" : "";
        },
        /* How many of the server's 24 places the filtered list will fill (places: a list of more than 24 starts with
           a page — 20 in five columns —, a shorter one is shown whole), from the server's counts (the page's
           JSON): { n: the cards it surely has, most: the cards it can have at most }. most: for each kind shown, its
           videos (the chip's count) — in the chosen language, year and length together (byKind.j: exactly), else
           no more than its own count in each of those (byKind: exactly the list's length for one of them) — and no
           more than its count in the chosen playlist. n is most where that is the list's length (no search, and a
           playlist alone or beside none of the three); else the server's cards that pass every filter (the list has
           those: a search finds how many more only once the list is in) — and, with a search, the "Latest video",
           which no count has. (A page JSON without byKind: the default view's counts, for the default kinds only;
           without counts, a whole page.) */
        holdRange: function () {
          var c = COUNTS, all = this.initial.length, kinds = this.kindList(), most = 0, self = this;
          var places = function (n) { return Math.min(n > PAGE ? self.page : n, all); };
          if (!c || !c.k) return { n: places(PAGE + 1), most: places(PAGE + 1) };
          var some = (this.vlang ? 1 : 0) + (this.year ? 1 : 0) + (this.len ? 1 : 0), joint = !!BY_KIND;
          var capped = function (n, f) { // n, at most f's count of each filter set (j: the three together)
            var cap = function (o, key) { n = Math.min(n, (o && o[key]) || 0); };
            if (f.j && some > 1) {
              var t = 0;
              Object.keys(f.j).forEach(function (key) {
                var p = key.split("|");
                if ((!self.vlang || p[0] === self.vlang) && (!self.year || p[1] === self.year) && (!self.len || p[2] === self.len)) t += f.j[key];
              });
              n = Math.min(n, t);
            } else {
              if (some > 1) joint = false;
              if (self.vlang) cap(f.c, self.vlang);
              if (self.year) cap(f.y, self.year);
              if (self.len) cap(f.len, self.len);
            }
            if (self.pl !== "") cap(f.p, self.pl);
            return n;
          };
          var within = kinds.every(function (k) { return DEFAULT_KINDS.indexOf(k) !== -1; });
          kinds.forEach(function (k) { most += BY_KIND ? (BY_KIND[k] ? capped(c.k[k] || 0, BY_KIND[k]) : 0) : c.k[k] || 0; });
          if (!BY_KIND && within) most = capped(most, c);
          // (a kind outside the default view's, without byKind: its chip's count is its count with no other filter)
          var known = !this.q.trim() && (BY_KIND || within ? (this.pl === "" || !some) && (some <= 1 || joint) : this.pl === "" && !some);
          if (known) return { n: places(most), most: places(most) };
          var test = this.checks(), sure = this.initial.filter(function (v) { return !test(v).n; }).length;
          if (featured && this.searching) {
            var r = test(featured);
            if (!r.n) sure++;
            if (!r.n || (r.n === 1 && r.last === "q")) most++; // (found or not: it can be in it)
          }
          return { n: Math.min(places(most), sure), most: places(most) };
        },
        /* the full list is on its way under a filter: the server's grid held, "Load more" unseen in its place */
        get held() { return this.filtering && !this.ready; },
        /* The menus that are not at their default, in their order and in the page's words: { k: the key, text: "Year:
           2025", remove: "Remove filter: Year: 2025", wide: a long one beside others (its pill a row of its own) }.
           Phones show them as pills beside "More filters" while the menus are folded (an address that chose a
           playlist lands with them folded: the visitor sees which). */
        get applied() {
          var out = [], add = function (k, label, value) {
            var text = label + ": " + value;
            out.push({ k: k, text: text, remove: fmt(T.remove_filter, { label: text }) });
          };
          if (this.year) add("year", T.filter_year, this.year);
          if (this.len) add("len", T.filter_length, T["len_" + this.len]);
          if (this.sort !== "new") add("sort", T.sort, T["sort_" + this.sort]);
          if (this.pl !== "") add("pl", T.filter_playlist, this.playlists[Number(this.pl)] || "");
          out.forEach(function (f) { f.wide = out.length > 1 && f.text.length > PILL_LONG; });
          return out;
        },
        /* how many of the folded menus (phones: "More filters") are not at their default */
        get menusSet() { return this.applied.length; },
        /* a pill's tap: that menu back to its default (a playlist's as "All playlists": implied). The pill goes: the
           keyboard goes on from "More filters", beside it (its count says how many are left). */
        drop: function (k) {
          this[k] = k === "sort" ? "new" : "";
          if (moreBtn) try { moreBtn.focus({ preventScroll: true }); } catch (e) { moreBtn.focus(); }
        },
        /* "Load more": a page more than what is on the screen (as the grid is then: a list that filled its last row, or a
           window resized while the full list came in). The keyboard goes on from the first new card — not from the
           button, now a page further down — and that card is on the screen (Listen keeps listBase's own). The full list
           could not load: the default view stays as it is (full rows, "Showing 20 of N", the button, to try once more),
           and the message says so, above the grid and under the button; a filter's list, the server's cards, goes on to
           its end. */
        more: function () {
          var self = this, btn = document.activeElement;
          (this.failed && !this.filtering ? this.retryIndex() : this.fetchIndex()).then(function () {
            if (self.failed && !self.filtering) return;
            var from = Math.min(self.limit, self.client ? self.filtered.length : self.initial.length);
            self.shown = self.limit + self.page;
            self.$nextTick(function () {
              var a = document.activeElement, grid = self.$refs && self.$refs.cards;
              if (!grid || (a && a !== btn && a !== document.body)) return; // (the visitor has gone on elsewhere)
              var card = grid.getElementsByTagName("article")[from], link = card && card.querySelector("h3 a");
              if (!link) return;
              try { link.focus({ preventScroll: true }); } catch (e) { link.focus(); }
              var r = card.getBoundingClientRect();
              if (r.top < 0 || r.bottom > (window.innerHeight || document.documentElement.clientHeight)) scrollInto(card, "nearest");
            });
          });
        },
        /* Filters in the address, so a filtered list can be linked to and shared (as on Listen):
             ?type=short (weekly, podcast, video; a comma list: ?type=weekly,podcast) — the kinds shown; without it,
                                          the default (videos and Shorts) — the hero card's "All Shorts" is ?type=short;
             ?pl=<YouTube playlist id>  — one playlist (Listen's La Viña card: /es/watch/?pl=PL32…#videos), every kind
                                          in it unless ?type says otherwise (implied: "All playlists" then goes back to
                                          the default kinds); the Weekly Open or the Podcast playlist's id shows that
                                          kind's chip alone (those two are the chips, not the menu);
             ?lang=es|en                — La Viña's videos in Spanish / Grapevine's in English (gv|lv work too);
             ?year=2026 · ?len=short|medium|long · ?sort=old|az|long|short · ?q=<search>.
           Unknown values are dropped; the filters keep the address up to date (replaceState: no extra Back steps). */
        readUrl: function () {
          var p;
          try { p = new URLSearchParams(window.location.search); } catch (e) { return false; }
          if (!URL_KEYS.some(function (k) { return p.has(k); })) return false;
          var plId = p.get("pl") || "", kindPl = plId && Object.prototype.hasOwnProperty.call(PL_KINDS, plId) ? PL_KINDS[plId] : "";
          var at = plId && !kindPl ? PL_IDS.indexOf(plId) : -1;
          if (at !== -1 && this.playlists[at]) this.pl = String(at);
          var kinds = null;
          if (KINDS.indexOf(kindPl) !== -1) kinds = [kindPl];
          else if (p.has("type")) {
            var raw = String(p.get("type") || "").toLowerCase();
            var list = raw.split(",").map(function (k) { return k.trim(); }).filter(function (k) { return KINDS.indexOf(k) !== -1; });
            if (list.length || !raw.trim()) kinds = list; // "?type=": every chip off; only unknown words: the default
          }
          if (kinds === null) { kinds = this.pl ? KINDS : DEFAULT_KINDS; this.implied = !!this.pl; } // a playlist's link shows every kind in it
          this.types = new Set(KINDS.filter(function (k) { return kinds.indexOf(k) !== -1; }));
          var lg = (p.get("lang") || "").toLowerCase();
          if (lg === "es" || lg === "lv") this.vlang = "lv";
          else if (lg === "en" || lg === "gv") this.vlang = "gv";
          var y = p.get("year") || "";
          if (YEARS.length ? YEARS.indexOf(y) !== -1 : /^\d{4}$/.test(y)) this.year = y;
          var ln = p.get("len") || "", so = p.get("sort") || "";
          if (DUR && LENS.indexOf(ln) !== -1) this.len = ln;
          if (SORTS.indexOf(so) > 0 && (DUR || (so !== "long" && so !== "short"))) this.sort = so;
          var q = String(p.get("q") || "").trim().slice(0, 120);
          if (q) this.q = q;
          return true;
        },
        syncUrl: function () {
          var p, plId = this.pl !== "" ? PL_IDS[Number(this.pl)] || "" : "";
          try { p = new URLSearchParams(window.location.search); } catch (e) { return; }
          // type only when the kinds are not what the rest of the address implies: without a playlist the default;
          // with one, every kind only while the playlist's link set them (implied) — kinds the visitor chose are
          // written, every kind too, so the address opens the same state again ("All playlists" included)
          var omit = plId ? this.implied && sameKinds(this.types, KINDS) : sameKinds(this.types, DEFAULT_KINDS);
          if (omit) p.delete("type"); else p.set("type", this.kindList().join(","));
          if (plId) p.set("pl", plId); else p.delete("pl");
          if (this.vlang) p.set("lang", this.vlang === "lv" ? "es" : "en"); else p.delete("lang");
          if (this.year) p.set("year", this.year); else p.delete("year");
          if (this.len) p.set("len", this.len); else p.delete("len");
          if (this.sort !== "new") p.set("sort", this.sort); else p.delete("sort");
          if (this.q.trim()) p.set("q", this.q.trim()); else p.delete("q");
          replaceQuery(p);
        },
        vidAt: function (i) { return this.initial[i] || { id: "" }; },
        kindList: function () { var t = this.types; return KINDS.filter(function (k) { return t.has(k); }); },
        kindOn: function (k) { return this.types.has(k); },
        /* a "Show" chip: that kind on or off (a new Set: the watchers see the change) */
        toggleKind: function (k) {
          var s = new Set(this.kindList());
          if (s.has(k)) s.delete(k); else s.add(k);
          this.implied = false; // the visitor's own choice now
          this.types = s;
        },
        /* there is a search: the "Latest video" is in the list like any other (skipId) */
        get searching() { return !!this.q.trim(); },
        /* nothing in the list, yet the "Latest video" passes every filter (without a search the list leaves it out) — a
           year whose only video it is, the first days of January —: the empty list says so and points to it */
        get onlyLatest() { return !!featured && !this.failed && !this.filtered.length && !this.checks()(featured).n; },
        /* differs from the default (the view the server rendered) */
        get filtering() {
          return !!(this.q.trim() || this.vlang || this.pl || this.year || this.len || this.sort !== "new" || !sameKinds(this.types, DEFAULT_KINDS));
        },
        /* the current filters as one function: a video → the filters it fails ({ n: how many, last: which }) */
        checks: function () {
          var terms = queryTerms(this.q.trim()), kinds = this.kindList(), lg = this.vlang;
          var pl = this.pl === "" ? null : Number(this.pl), yr = this.year, ln = this.len;
          return function (v) {
            var n = 0, last = "";
            if (kinds.indexOf(v.k) === -1) { n++; last = "k"; }
            if (lg && v.c !== lg) { n++; last = "c"; }
            if (yr && yearOf(v) !== yr) { n++; last = "y"; }
            if (ln && lenOf(v.du) !== ln) { n++; last = "len"; }
            if (pl !== null && !(v.p && v.p.indexOf(pl) !== -1)) { n++; last = "p"; }
            for (var i = 0; i < terms.length; i++) {
              if (!found(terms[i], v) && !named(terms[i], v, terms)) { n++; last = "q"; break; }
            }
            return { n: n, last: last };
          };
        },
        /* The list (filtered, sorted) and every count, once per state. Each count is of the videos that pass every
           OTHER filter (a chip's: what it would add or take away); before the full list is in (or when it could not
           load) the server's counts, which are those of the default view. The "Latest video" (skipId) is in both
           while there is a search, in neither without one (it is at the top of the page). */
        compute: function () {
          var live = this.ready && !this.failed;
          var key = [this.all.length, live, this.kindList().join(","), this.vlang, this.pl, this.year, this.len, this.sort, this.q.trim()].join("|");
          if (memo.key === key) return memo;
          var test = this.checks(), list = [], f = { k: {}, c: {}, y: {}, len: {}, p: {} }, skip = this.searching ? "" : this.skipId;
          this.all.forEach(function (v) {
            if (skip && v.id === skip) return;
            var r = test(v);
            if (!r.n) list.push(v);
            if (!live || r.n > 1) return;
            if (!r.n || r.last === "k") bump(f.k, v.k);
            if (!r.n || r.last === "c") bump(f.c, v.c);
            if (!r.n || r.last === "y") bump(f.y, yearOf(v));
            if (!r.n || r.last === "len") bump(f.len, lenOf(v.du));
            if (!r.n || r.last === "p") (v.p || []).forEach(function (i) { bump(f.p, i); });
          });
          var by = function (dir) { // length: unknown lengths last, else the newest first among equals (stable sort)
            return function (a, b) { var x = a.du || 0, y = b.du || 0; return !x || !y ? (x ? 0 : 1) - (y ? 0 : 1) : dir * (x - y); };
          };
          if (this.sort === "old") list.reverse();
          else if (this.sort === "az") list.sort(function (a, b) { return collator ? collator.compare(a.t || "", b.t || "") : String(a.t || "") < String(b.t || "") ? -1 : 1; });
          else if (this.sort === "long") list.sort(by(-1));
          else if (this.sort === "short") list.sort(by(1));
          memo = { key: key, list: list, facets: live ? f : COUNTS || f };
          return memo;
        },
        get filtered() { return this.compute().list; },
        get facets() { return this.compute().facets; },
        /* a count: n("k", "weekly"), n("y", "2026"), n("p", 3) … */
        n: function (dim, key) { var o = this.facets[dim]; return (o && o[key]) || 0; },
        /* a menu option's words: its label and its count — "2026 (28)"; the chosen option's label alone ("2026":
           the status line says how many, and a closed menu on a narrow phone at large text shows it whole) */
        optText: function (label, count, chosen) { return chosen ? label : label + " (" + count + ")"; },
        /* "Weekly open meeting recordings (47) and podcast episodes (271) are hidden — turn them on above.": the
           hidden kinds that have videos the other filters would show. None with every chip off: the four kinds are
           hidden then, not those two, and the empty list says what to do. hiddenShort: the same in a phone's words
           ("Hidden: open meetings (47) and podcast episodes (271)."; watch.njk shows one of the two). */
        hiddenWords: function (short) {
          if (!this.types.size) return "";
          var w = this.types.has("weekly") ? 0 : this.n("k", "weekly"), p = this.types.has("podcast") ? 0 : this.n("k", "podcast");
          if (w && p) return fmt(short ? T.hidden_both_short : T.hidden_both, { w: w, p: p });
          if (w) return fmt(short ? T.hidden_weekly_short : T.hidden_weekly, { n: w });
          if (p) return fmt(short ? T.hidden_podcast_short : T.hidden_podcast, { n: p });
          return "";
        },
        get hiddenText() { return this.hiddenWords(false); },
        get hiddenShort() { return this.hiddenWords(true); },
        /* While the full list downloads under a filter, a server card stays only where it already is in the final
           list: the filter only narrows the default view (no kind the server left out), the order is the newest
           first, and the filter keeps it and every server card before it — an unbroken run from the first card.
           (A card kept further down moved up into the places of the ones hidden before it: the page jumped as it
           opened — "All Shorts", ?type=short, moved its two Shorts from the 6th and 18th places to the top; a search
           that finds the "Latest video" puts it among them, the run ends at its place.) None else stays ("Loading…";
           the grid keeps its room: holdGrid). */
        keep: function (v) {
          if (!this.filtering) return true;
          if (!v || this.sort !== "new" || this.kindList().some(function (k) { return DEFAULT_KINDS.indexOf(k) === -1; })) return false;
          var test = this.checks(), list = this.initial, top = featured && this.searching && !test(featured).n ? featuredAt : -1;
          for (var i = 0; i < list.length; i++) {
            if (i === top || test(list[i]).n) return false;
            if (list[i].id === v.id) return true;
          }
          return false;
        },
        get hasMore() { return this.client ? this.filtered.length > this.limit : (this.defTotal || this.total) > Math.min(this.limit, this.initial.length); },
        get statusText() {
          if (this.client) { var n = this.filtered.length; return fmt(T.showing, { n: Math.min(this.limit, n), total: n }); }
          if (this.filtering) return ""; // the total is not known until the full list is here ("Loading…" shows)
          return fmt(T.showing, { n: Math.min(this.limit, this.initial.length), total: this.defTotal || this.total });
        },
        /* "Reset filters": back to the default view (videos and Shorts, newest first) */
        clear: function () {
          this.q = ""; this.vlang = ""; this.pl = ""; this.year = ""; this.len = ""; this.sort = "new";
          this.implied = false;
          this.types = new Set(DEFAULT_KINDS);
          this.shown = this.page;
        },
        /* …from a button that the reset hides (the status row's, the empty list's): the keyboard goes on from the
           status line ("Showing 24 of 237"). Alpine's x-show hides that button in the next animation frame, while
           $nextTick runs as a timer that comes first: there the button was still on the screen, the focus stayed
           on it and fell to the page a frame later (round 41's browser check, by keyboard, frames on time). So the
           status line takes the focus once the button has left the screen (at most RESET_FRAMES frames) — unless
           the visitor has moved the focus elsewhere meanwhile; a reset with the focus on the page moves it at once. */
        reset: function () {
          var self = this, from = document.activeElement, tries = 0;
          this.clear();
          var look = function () {
            var a = document.activeElement, s = self.$refs.status;
            if (!s || (a && a !== document.body && a !== from)) return; // (gone on elsewhere)
            if (a && a !== document.body && a.offsetParent !== null) { if (++tries <= RESET_FRAMES) nextFrame(look); return; }
            try { s.focus({ preventScroll: true }); } catch (e) { s.focus(); }
          };
          this.$nextTick(look);
        },

        thumb: function (v) {
          if (!v || !v.id) return "";
          return v.i ? assetUrl(v.i) : "https://i.ytimg.com/vi/" + encodeURIComponent(v.id) + "/hqdefault.jpg";
        },
        ytUrl: function (v) {
          if (!v || !v.id) return "#";
          var id = encodeURIComponent(v.id);
          return v.k === "short" ? "https://www.youtube.com/shorts/" + id : "https://www.youtube.com/watch?v=" + id;
        },
        plName: function (v) { return v && v.p && v.p.length ? this.playlists[v.p[0]] || "" : ""; },
        /* a card's Share button sends the official YouTube link (the video's one home) */
        shareLabel: function (v) { return T.share + ": " + ((v && v.t) || ""); },
        dur: function (v) { return v && v.du ? clock(v.du) : ""; },

        /* Play a video in the modal. Modifier-clicks keep the normal link behaviour (new tab). */
        open: function (v, ev) {
          if (ev && (ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey || ev.button > 0)) return;
          var dlg = this.$refs.dlg, frame = this.$refs.frame;
          // (v.x: a video that plays on YouTube only — config/site.yml sources.youtube.no_embed)
          if (!v || !v.id || v.x || !dlg || typeof dlg.showModal !== "function" || !frame) return; // follow the link
          if (ev) ev.preventDefault();
          this.opener = ev && ev.currentTarget ? ev.currentTarget : document.activeElement;
          this.pauseFeatured();
          this.cur = v;
          var f = document.createElement("iframe");
          // (+ captions in the page language while the visitor's "Video captions" is On: app.js GV.ytCaptions)
          var cc = GV.ytCaptions ? GV.ytCaptions() : "";
          f.src = "https://www.youtube-nocookie.com/embed/" + encodeURIComponent(v.id) + "?autoplay=1&playsinline=1&rel=0&hl=" + LANG + (cc ? "&" + cc : "");
          f.title = v.t || "YouTube";
          f.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share";
          f.allowFullscreen = true;
          f.referrerPolicy = "strict-origin-when-cross-origin";
          f.className = "absolute inset-0 size-full border-0";
          // (textContent + appendChild, not replaceChildren: Chrome before 86 has none, and the tap would do nothing)
          frame.textContent = "";
          frame.appendChild(f);
          // (Safari focuses no link it clicks, but <main>: the dialog gives the focus back to what has it now)
          var o = this.opener;
          if (o && typeof o.focus === "function") { try { o.focus({ preventScroll: true }); } catch (e) { o.focus(); } }
          dlg.showModal();
          var closeBtn = this.$refs.closeBtn;
          if (closeBtn) closeBtn.focus();
        },
        close: function () { if (this.$refs.dlg && this.$refs.dlg.open) this.$refs.dlg.close(); },
        /* <dialog> "close" event (Esc, button, backdrop): remove the iframe = stop playback. Chrome sends it with the next
           frame, the page usable already: a video opened since keeps its player, and the keyboard's place, where it has
           moved to since, stays (library.js, the same). */
        onClose: function () {
          var dlg = this.$refs.dlg, a = document.activeElement;
          if (dlg && dlg.open) return;
          if (this.$refs.frame) this.$refs.frame.textContent = "";
          this.cur = null;
          var o = this.opener;
          this.opener = null;
          if (o && typeof o.focus === "function" && document.contains(o) && (!a || a === document.body || (dlg && dlg.contains(a)))) o.focus();
        },
        /* Pause the featured <lite-youtube> player (it is created with enablejsapi=1). */
        pauseFeatured: function () {
          document.querySelectorAll("lite-youtube iframe").forEach(function (f) {
            try { f.contentWindow.postMessage(JSON.stringify({ event: "command", func: "pauseVideo", args: [] }), "*"); } catch (e) {}
          });
        },
      });
    });

    /* ===== INSTAGRAM ===== */
    /* Instagram: `first` = the account shown first (La Viña on /es/). The hero's jump
       buttons (#ig-gv / #ig-lv) also pick that account's tab on phones and tablets. */
    Alpine.data("igPage", function (first) {
      return {
        tab: first || "gv",
        shown: { gv: 12, lv: 12 },
        init: function () {
          var self = this;
          /* A jump to an account that was on the hidden tab: the browser tried to scroll while the
             target was display:none — show the tab, then scroll to it. */
          function fromHash(ev) {
            var m = /^#ig-(gv|lv)$/.exec(location.hash || "");
            if (!m) return;
            var was = self.tab;
            self.tab = m[1];
            if (ev && was !== m[1]) self.$nextTick(function () { var el = document.getElementById("ig-" + m[1]); if (el) el.scrollIntoView({ block: "start" }); });
          }
          fromHash();
          window.addEventListener("hashchange", fromHash);
        },
        /* "Show more posts": 12 more. When that shows the last of them the button hides itself, so
           keyboard focus moves to the first new post (not back to <body>). */
        more: function (k) {
          var before = this.shown[k] || 12, root = this.$root;
          this.shown[k] = before + 12;
          this.$nextTick(function () {
            var sec = root.querySelector("#ig-" + k), cards = sec ? sec.querySelectorAll("article") : [];
            var first = cards[before], btn = document.activeElement;
            if (first && (!btn || btn.offsetParent === null || btn === document.body)) {
              var link = first.querySelector("a[href], button");
              if (link) link.focus();
            }
          });
        },
      };
    });
  });

  /* (lite-youtube's privacy-enhanced mode on phones and in Safari — youtube-nocookie.com, never the full
     player script from youtube.com — is pwa.js's, on every page: the previews here, on Home and on About.) */

  /* Official Instagram embeds report their height with postMessage
     ({type:"MEASURE", details:{height}}); size the matching iframe. */
  window.addEventListener("message", function (e) {
    if (e.origin !== "https://www.instagram.com") return;
    var d = e.data;
    if (typeof d === "string") { try { d = JSON.parse(d); } catch (x) { return; } }
    if (!d || d.type !== "MEASURE" || !d.details) return;
    var h = Number(d.details.height);
    if (!(h > 120)) return;
    document.querySelectorAll("iframe[data-ig-embed]").forEach(function (f) {
      if (f.contentWindow === e.source) f.style.height = Math.min(Math.ceil(h), 1800) + "px";
    });
  });
})();
