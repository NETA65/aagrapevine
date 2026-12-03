/* The Games section's browser helpers (Committee › Games, /games/<slug>/): window.GVGamesUI — what every new game's
   page script (its Alpine builder) needs from the browser, done one way for all of them. The games' shared logic is
   games-core.js (window.GVGames, loaded just before this file); the builder frame's look is areas/games.css (gm-*);
   the words are src/_i18n/games.json, handed over as JSON by the layout on a page whose front matter says
   gamesWords: true (src/_includes/layouts/base.njk: <script type="application/json" id="gm-ui"> — games.ui.* in the
   page's language — and id="gm-sheet": games.sheet.* in BOTH languages, for a sheet's own language). A plain script (no imports, no optional chaining or ??: an older
   phone must run it); every call is safe when the browser lacks what it uses (it says so in what it returns, never
   by throwing). How-to for the owner: how-to/games.md.

   STORAGE — this browser only, never sent anywhere; localStorage under "gv-games:<game>" (and "gv-games:<game>:<part>"
   for a second thing a game keeps — the raffle's drawing beside its setup). Each call is wrapped in try/catch: a
   private window, storage blocked or full gives null / false and the page goes on without it.
     storage.get(game, part?)            → the value kept (JSON), or null
     storage.set(game, value, part?)     → true when it was kept
     storage.remove(game, part?)         → true when it is gone
   THE LINK — "Copy a link" (the settings in the address's #hash, so the very same sheets come out on any device)
     copyLink(settings, opts?)           → Promise<{ ok, url }>. settings: an object (GVGames.encodeHash, or
                                           opts.encode(settings)) or a ready "#…" hash. The hash goes into the address
                                           (history.replaceState: no new history entry), then the address is copied —
                                           the Clipboard API, else the old copy command; when neither works (an old
                                           browser, a page in a frame), opts.field (an <input readonly>) gets the
                                           address, is shown and selected for the visitor to copy, and ok is false.
                                           opts.btn: the button says ui("link_copied") for a moment (its width kept);
                                           the live region says it too.
     hashSettings(decode?)               → the address's #hash decoded (GVGames.decodeHash, or decode(hash)) — null
                                           when it holds nothing (no hash, "#main", a skip link's)
     clearHash()                         → the #hash out of the address ("Start over")
   PRINTING — a page's sheets on paper, one sheet a page, only them
     print(game, opts)                   → Promise<boolean>: html[data-print="<game>"] (areas/games.css: only the
                                           .gm-print container goes on paper), ONE <style id="gm-page"> with the
                                           paper's @page rule (GVGames.sheetBox(opts.paper, opts.orient).size, margin
                                           0: each .gm-sheet carries the margin as its padding, so the print window
                                           has no room for its own headers and footers), then it waits — the fonts
                                           (document.fonts.ready) and every image in opts.root (default: the page's
                                           .gm-print) decoded (img.decode(); at most WAIT_MS in all) — and calls
                                           window.print(). opts.prepare(): fills the container first (return false: no
                                           sheets, nothing printed). The page goes back as it was on afterprint
                                           (opts.cleanup() is called then).
     watchPrint(game, opts)              → the browser's own Print (Ctrl+P, the menu): on beforeprint the same as
                                           print() at once — opts.prepare() returns { paper, orient } (or null: the
                                           page prints as it is) — a browser's print cannot wait, so the sheets must
                                           be made synchronously; afterprint cleans up. Call once.
     printing()                          → the game being printed, or ""
   A SCREEN AT THE TABLE (the Prize Wheel and the raffle)
     announce(text)                      → said by screen readers: the site's one polite live region (app.js
                                           GV.announce), or a region of this file's own when app.js is missing
     reducedMotion()                     → true when the device or the site's "Aa" panel asks for less motion (then no
                                           spinning or rolling: the result with a short fade)
     wakeLock(on)                        → Promise<boolean>: the screen stays on while true (navigator.wakeLock;
                                           asked again when the page comes back into view); false where unsupported
     fullscreen(el, on?)                 → Promise<boolean>: el full screen (on omitted: toggle). false where the
                                           browser has none for an element (an iPhone): the page shows its own
                                           presentation view instead. isFullscreen() → true while one is.
                                           onFullscreenChange(fn) → fn(isFullscreen()) on every change (Esc leaves).
     randomUint32()                      → one uint32 from crypto.getRandomValues (null without crypto)
     randomIndex(n)                      → GVGames.unbiasedIndex(n, randomUint32): a fair draw, never Math.random
   THE FOCUS ONCE ALPINE HAS SHOWN IT
     focusShown(target, opts?)           → the focus to target (an element, or a function that returns one, read when
                                           it is time) once it is on the screen. Alpine's x-show shows or hides an
                                           element in the next animation frame, while $nextTick runs as a timer that
                                           often comes first (on a phone's 60 Hz screen, and always where frames are
                                           slow): a focus() there found the question's "Keep it" still hidden and did
                                           nothing (the full suites of round 40). This waits for Alpine's next tick,
                                           then for the frame (at most FOCUS_FRAMES; a hidden tab: timers, as
                                           Alpine's own), and focuses nothing that never shows. opts:
                                           { preventScroll } (focus()'s).
     afterShown(target, fn)              → the same wait, then fn(el) — the element on the screen (not called when it
                                           never shows)
   THE PREVIEW
     fitPaper(stage, paper, opts?)       → the white sheet (drawn in inches) scaled to fit its column: paper's
                                           transform and the stage's height; opts.maxH (px) caps the height (the
                                           sticky preview column); returns the scale (≤ 1; opts.grow lets it go over)
   WORDS
     ui(key, vars?)                      → games.ui.<key> in the page's language (#gm-ui), {placeholders} filled in
     sheetWord(lang, key, vars?)         → games.sheet.<key> in a SHEET's language (#gm-sheet: both languages)
     readJson(id)                        → a <script type="application/json" id=…> parsed, or null
   window.GVGamesUIReady = true says this file ran (a page's "couldn't start" notice reads it). */
(function () {
  "use strict";

  var G = window.GVGames || null;
  var PREFIX = "gv-games:";
  var WAIT_MS = 8000;        // print(): at most this long for the fonts and the pictures
  var SAID_MS = 1600;        // copyLink(): how long the button says "Link copied"
  var FOCUS_FRAMES = 10;     // focusShown(): at most this many frames for the element to show
  var html = document.documentElement;

  /* ---------------- words ---------------- */
  var cache = {};
  function readJson(id) {
    try {
      var el = document.getElementById(id);
      return el ? JSON.parse(el.textContent || "null") : null;
    } catch (e) {
      return null;
    }
  }
  function fill(tpl, vars) {
    return String(tpl == null ? "" : tpl).replace(/\{(\w+)\}/g, function (m, k) {
      return vars && Object.prototype.hasOwnProperty.call(vars, k) && vars[k] != null ? String(vars[k]) : m;
    });
  }
  function group(id) {
    if (!Object.prototype.hasOwnProperty.call(cache, id)) cache[id] = readJson(id) || {};
    return cache[id];
  }
  function ui(key, vars) {
    var w = group("gm-ui");
    return fill(Object.prototype.hasOwnProperty.call(w, key) ? w[key] : "", vars);
  }
  function sheetWord(lang, key, vars) {
    var all = group("gm-sheet");
    var w = (all && (all[lang] || all.en)) || {};
    return fill(Object.prototype.hasOwnProperty.call(w, key) ? w[key] : "", vars);
  }

  /* ---------------- storage ---------------- */
  function keyOf(game, part) { return PREFIX + String(game || "") + (part ? ":" + part : ""); }
  var storage = {
    get: function (game, part) {
      try {
        var raw = window.localStorage.getItem(keyOf(game, part));
        return raw == null ? null : JSON.parse(raw);
      } catch (e) {
        return null;
      }
    },
    set: function (game, value, part) {
      try {
        window.localStorage.setItem(keyOf(game, part), JSON.stringify(value));
        return true;
      } catch (e) {
        return false;
      }
    },
    remove: function (game, part) {
      try {
        window.localStorage.removeItem(keyOf(game, part));
        return true;
      } catch (e) {
        return false;
      }
    },
  };

  /* ---------------- the live region, motion ---------------- */
  var live = null, liveTimer = 0;
  function announce(text) {
    var msg = String(text == null ? "" : text);
    if (window.GV && typeof window.GV.announce === "function") { window.GV.announce(msg); return; }
    if (!live) {
      live = document.createElement("div");
      live.className = "sr-only";
      live.setAttribute("role", "status");
      live.setAttribute("aria-live", "polite");
      document.body.appendChild(live);
    }
    live.textContent = "";
    clearTimeout(liveTimer);
    liveTimer = setTimeout(function () { live.textContent = msg; }, 60);
  }
  function reducedMotion() {
    if (window.GV && typeof window.GV.reducedMotion === "function") return window.GV.reducedMotion();
    if (html.getAttribute("data-motion") === "reduce") return true;
    try { return window.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch (e) { return false; }
  }

  /* ---------------- the link ---------------- */
  function replaceHash(hash) {
    try { history.replaceState(history.state, "", location.pathname + location.search + (hash || "")); return true; } catch (e) { return false; }
  }
  function hashSettings(decode) {
    var h = location.hash || "";
    if (h.length < 2 || h.indexOf("=") < 0) return null;
    var out = null;
    try { out = typeof decode === "function" ? decode(h) : (G ? G.decodeHash(h) : null); } catch (e) { out = null; }
    return out && typeof out === "object" && Object.keys(out).length ? out : null;
  }
  function clearHash() { if (location.hash) replaceHash(""); }
  function said(btn) {
    if (!btn) return;
    var word = ui("link_copied");
    if (!word) return;
    var prev = btn.getAttribute("data-label") || btn.innerHTML;
    btn.setAttribute("data-label", prev);
    var w = btn.style.minWidth ? 0 : btn.getBoundingClientRect().width;
    if (w) btn.style.minWidth = w + "px";
    btn.textContent = word;
    btn.classList.add("is-active");
    setTimeout(function () {
      btn.innerHTML = prev;
      btn.removeAttribute("data-label");
      btn.style.minWidth = "";
      btn.classList.remove("is-active");
    }, SAID_MS);
  }
  function oldCopy(text) {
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
    if (back && back !== document.body && back.focus) { try { back.focus({ preventScroll: true }); } catch (e) { /* (an old browser) */ } }
    return ok;
  }
  function copyLink(settings, opts) {
    var o = opts || {};
    var hash = "";
    try {
      if (typeof settings === "string") hash = settings.charAt(0) === "#" || !settings ? settings : "#" + settings;
      else hash = typeof o.encode === "function" ? o.encode(settings) : (G ? G.encodeHash(settings) : "");
    } catch (e) { hash = ""; }
    replaceHash(hash);
    var url = location.href.split("#")[0] + hash;
    var finish = function (ok) {
      if (ok) {
        said(o.btn);
        announce(ui("link_copied"));
        if (o.field) o.field.hidden = true;
      } else if (o.field) {
        o.field.value = url;
        o.field.hidden = false;
        try { o.field.focus(); o.field.select(); } catch (e) { /* (not focusable yet) */ }
        announce(ui("link_select"));
      }
      return { ok: ok, url: url };
    };
    try {
      if (navigator.clipboard && window.isSecureContext && typeof navigator.clipboard.writeText === "function") {
        return navigator.clipboard.writeText(url).then(function () { return finish(true); }, function () { return finish(oldCopy(url)); });
      }
    } catch (e) { /* the old way below */ }
    return Promise.resolve(finish(oldCopy(url)));
  }

  /* ---------------- printing ---------------- */
  var job = { game: "", cleanup: null };
  var calling = false;       // print() is in its window.print() call
  function pageStyle(size) {
    var st = document.getElementById("gm-page");
    if (!st) {
      st = document.createElement("style");
      st.id = "gm-page";
      document.head.appendChild(st);
    }
    st.textContent = "@page { size: " + size + "; margin: 0; }";
  }
  function sizeOf(o) {
    if (G) return G.sheetBox(o && o.paper, o && o.orient).size;
    return (o && o.paper === "a4" ? "A4" : "letter") + " " + (o && o.orient === "landscape" ? "landscape" : "portrait");
  }
  function startPrint(game, o, cleanup) {
    pageStyle(sizeOf(o));
    html.setAttribute("data-print", String(game));
    job = { game: String(game), cleanup: typeof cleanup === "function" ? cleanup : null };
  }
  function endPrint() {
    if (!job.game) return;
    var fn = job.cleanup;
    job = { game: "", cleanup: null };
    html.removeAttribute("data-print");
    var st = document.getElementById("gm-page");
    if (st && st.parentNode) st.parentNode.removeChild(st);
    if (fn) { try { fn(); } catch (e) { /* the page is back as it was all the same */ } }
  }
  window.addEventListener("afterprint", function () { endPrint(); });
  /** Every image under root decoded (or failed), the fonts in — at most WAIT_MS in all. */
  function settle(root) {
    var waits = [];
    try { if (document.fonts && document.fonts.ready) waits.push(document.fonts.ready); } catch (e) { /* no font API */ }
    var imgs = root ? root.querySelectorAll("img") : [];
    for (var i = 0; i < imgs.length; i++) {
      (function (img) {
        if (typeof img.decode === "function") waits.push(img.decode().catch(function () {}));
        else if (!img.complete) waits.push(new Promise(function (r) { img.addEventListener("load", r); img.addEventListener("error", r); }));
      })(imgs[i]);
    }
    var all = Promise.all(waits.map(function (p) { return Promise.resolve(p).catch(function () {}); }));
    return Promise.race([all, new Promise(function (r) { setTimeout(r, WAIT_MS); })]);
  }
  function print(game, opts) {
    var o = opts || {};
    try {
      if (typeof o.prepare === "function" && o.prepare() === false) return Promise.resolve(false);
    } catch (e) {
      return Promise.resolve(false);
    }
    startPrint(game, o, o.cleanup);
    var root = o.root || document.querySelector(".gm-print");
    return settle(root).then(function () {
      if (job.game !== String(game)) return false;      // (cleaned up meanwhile)
      calling = true;
      try {
        if (typeof window.print === "function") window.print();
      } catch (e) {
        endPrint();
        return false;
      } finally {
        calling = false;
      }
      return true;
    });
  }
  function watchPrint(game, opts) {
    var o = opts || {};
    window.addEventListener("beforeprint", function () {
      // (print() above is calling window.print(): its sheets are made. Any other time — the browser's menu, Ctrl+P,
      // also after a print whose afterprint never came — the sheets are made again, as they are now)
      if (calling) return;
      var how = null;
      try { how = typeof o.prepare === "function" ? o.prepare() : null; } catch (e) { how = null; }
      if (how) startPrint(game, how, o.cleanup);
    });
  }
  function printing() { return job.game; }

  /* ---------------- a screen at the table ---------------- */
  var lock = null, wantLock = false;
  function wakeLock(on) {
    wantLock = !!on;
    if (!on) {
      var l = lock;
      lock = null;
      if (l) { try { l.release(); } catch (e) { /* gone already */ } }
      return Promise.resolve(false);
    }
    try {
      if (!navigator.wakeLock || typeof navigator.wakeLock.request !== "function") return Promise.resolve(false);
      if (lock && !lock.released) return Promise.resolve(true);
      return navigator.wakeLock.request("screen").then(function (l) {
        lock = l;
        if (!wantLock) { wakeLock(false); return false; }
        return true;
      }, function () { return false; });
    } catch (e) {
      return Promise.resolve(false);
    }
  }
  document.addEventListener("visibilitychange", function () {
    if (wantLock && document.visibilityState === "visible" && (!lock || lock.released)) wakeLock(true);
  });
  function isFullscreen() { return !!(document.fullscreenElement || document.webkitFullscreenElement); }
  function fullscreen(el, on) {
    var want = on === undefined ? !isFullscreen() : !!on;
    var done = function (p) {
      return Promise.resolve(p).then(function () { return isFullscreen() === want; }, function () { return false; });
    };
    try {
      if (want) {
        var go = el && (el.requestFullscreen || el.webkitRequestFullscreen);
        if (!go) return Promise.resolve(false);
        return done(go.call(el));
      }
      if (!isFullscreen()) return Promise.resolve(true);
      var leave = document.exitFullscreen || document.webkitExitFullscreen;
      if (!leave) return Promise.resolve(false);
      return done(leave.call(document));
    } catch (e) {
      return Promise.resolve(false);
    }
  }
  function onFullscreenChange(fn) {
    var call = function () { try { fn(isFullscreen()); } catch (e) { /* the page's own */ } };
    document.addEventListener("fullscreenchange", call);
    document.addEventListener("webkitfullscreenchange", call);
  }
  var source = null;
  try { if (window.crypto && typeof window.crypto.getRandomValues === "function" && G) source = G.uint32From(window.crypto); } catch (e) { source = null; }
  function randomUint32() { return source ? source() : null; }
  function randomIndex(n) {
    if (!source || !G) throw new Error("GVGamesUI.randomIndex: this browser has no crypto.getRandomValues");
    return G.unbiasedIndex(n, source);
  }

  /* ---------------- the focus once Alpine has shown it ---------------- */
  // (x-show asks for its frame while Alpine flushes the change — before the tick below runs —, so the first frame
  // asked for here comes after it)
  function nextFrame(fn) {
    if (document.visibilityState === "visible" && typeof window.requestAnimationFrame === "function") window.requestAnimationFrame(fn);
    else setTimeout(fn, 0);
  }
  function onScreen(el) {
    try { return !!el && el.isConnected !== false && el.getClientRects().length > 0; } catch (e) { return false; }
  }
  function afterShown(target, fn) {
    var tries = 0, A = window.Alpine;
    function look() {
      var el = typeof target === "function" ? target() : target;
      if (!el) return;
      if (!onScreen(el)) { if (++tries <= FOCUS_FRAMES) nextFrame(look); return; }
      fn(el);
    }
    if (A && typeof A.nextTick === "function") A.nextTick(look);
    else setTimeout(look, 0);
  }
  function focusShown(target, opts) {
    var o = opts || {};
    afterShown(target, function (el) {
      try { el.focus(o.preventScroll ? { preventScroll: true } : undefined); } catch (e) { try { el.focus(); } catch (e2) { /* (gone) */ } }
    });
  }

  /* ---------------- the preview ---------------- */
  function fitPaper(stage, paper, opts) {
    var o = opts || {};
    if (!stage || !paper) return 1;
    var w = paper.offsetWidth, h = paper.offsetHeight;
    if (!w || !h) return 1;
    var k = stage.clientWidth / w;
    if (o.maxH > 0) k = Math.min(k, o.maxH / h);
    if (!o.grow) k = Math.min(k, 1);
    k = Math.max(k, 0.05);
    paper.style.transformOrigin = "0 0";
    paper.style.transform = "scale(" + Math.round(k * 10000) / 10000 + ")";
    stage.style.height = Math.ceil(h * k) + "px";
    return k;
  }

  window.GVGamesUI = {
    storage: storage, copyLink: copyLink, hashSettings: hashSettings, clearHash: clearHash,
    print: print, watchPrint: watchPrint, printing: printing,
    announce: announce, reducedMotion: reducedMotion, wakeLock: wakeLock, fullscreen: fullscreen, isFullscreen: isFullscreen,
    onFullscreenChange: onFullscreenChange, randomUint32: randomUint32, randomIndex: randomIndex,
    focusShown: focusShown, afterShown: afterShown,
    fitPaper: fitPaper, ui: ui, sheetWord: sheetWord, readJson: readJson,
  };
  window.GVGamesUIReady = true;
})();
