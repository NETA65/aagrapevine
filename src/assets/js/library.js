/* NETA 65 Grapevine / La Viña — the Documents page (/documents/: since round 41 the Library, /library/, and the
   committee's Portfolio, /portfolio/, in one page under Committee; the script keeps its name).
   ------------------------------------------------------------------
   The page is server-rendered with the newest documents (works without JS).
   This script loads /library-index.json (every official document + every committee file the Portfolio listed,
   see src/pages/library-index.11ty.js) — the list this page was built with, or a newer one (load, below) — and adds:
     - instant search (MiniSearch via GV.searchKit: accent-insensitive but ñ apart, prefix, fuzzy,
       AA's words in the other language too — those matches listed last)
     - filters with live counts — Source, Type, Format, Language, Year, Panel (once the committee's files span two
       panels), multi-select within a group, every group at once; a document with editions in several languages
       (`ls`) counts in each of them — and the "Only new" toggle
     - quick collections (since round 50 their numbers follow the search and the filters), sort, card/list view, "Load
       more" paging (focus moves to the first new card); the old price sheets (`op`, "Earlier prices") after the current
       documents and, in a search, the newer of two documents first (round 50: tier, recency); the
       committee's pinned flyers first whenever the list shows flyers only (Type "Flyers" alone, or the Flyers
       collection) in the default order with no search — the Portfolio's Flyers rule
     - shareable URLs: ?q=&src=&cat=&fmt=&lang=&year=&panel=&new=1&col=&sort=&view= (comma lists; Back works)
       (view= is only written when it differs from the screen's default). Old addresses keep working (the stubs
       /library/ and /portfolio/ forward the ?query and the #anchor here): ?cat=gvr / ?cat=rlv (the crawler's kit
       categories) open the GVR / RLV kit collections; ?cat=flyers and the Portfolio's other words are this page's
       types (CAT_ALIAS); a General Service Conference's other words (?cat=77gsc, ?cat=folder-77gsc: its folder's type
       before round 46) are its type, ?cat=gsc-77, and ?cat=gsc every Conference's (GSC_WORD, readUrl);
       the Portfolio's #docs-<category> becomes that Type filter and #doc-list brings the list into
       view, as does #lib-all (the anchor of the list the page has only without JavaScript: the hero's "Committee
       files", the Meetings page's agendas link) — then the address is written in the query form; the same when the
       address changes to one while the page is open (readdress; Back is the state before); #how-docs (and any
       link to a closed disclosure) opens the committee members' how-to (again once the list is in, so a filtered
       address does not leave it off screen).
       A value the page has no word for (?cat=folder-x, ?year=1999) is dropped; one it knows with no document today
       (?cat=forms while no form is open) stays, by name, with a "nothing yet" empty state
     - a link to this same page with a query (the hero card's "All in Flyers", the hero's "Committee files") applies its
       filters in place; a link to a place on it (#lib-main, #how-docs) goes there without a new history entry (Back
       leaves the page); both move the keyboard's place with them
     - a filter group with nothing left to show hides with its heading; on phones "Show N documents" folds the filters
     - copy / share buttons, "Sign up" (a Google Form), "Present on the web" (a deck's web presentation), and the
       page's ONE Google Drive preview dialog (the cards' Preview and the hero card's pictures: data-lib-preview)
   Card markup mirrors the docCard macro in src/pages/documents.njk. */
(function () {
  "use strict";
  var GV = window.GV || {};
  var kit = GV.searchKit;
  var cfgEl = document.getElementById("lib-config");
  if (!cfgEl || !kit) return;
  var CFG = JSON.parse(cfgEl.textContent);
  var S = CFG.s;
  var LANG = CFG.lang;
  var esc = kit.esc;
  var icon = kit.icons("lib-icons");
  var $ = function (id) { return document.getElementById(id); };
  var numFmt = null;
  try { numFmt = new Intl.NumberFormat(CFG.locale || (LANG === "es" ? "es-US" : "en-US")); } catch (e) {}
  function num(n) { return numFmt ? numFmt.format(Number(n) || 0) : String(n); }

  /* ---------- screen-reader announcements ---------- */
  var live = document.createElement("div");
  live.className = "sr-only";
  live.setAttribute("aria-live", "polite");
  document.body.appendChild(live);
  function announce(msg) { live.textContent = ""; setTimeout(function () { live.textContent = msg; }, 30); }

  /* ================================================================ */
  /*  Card actions (work on server-rendered and JS-rendered cards)      */
  /* ================================================================ */
  function flash(btn) {
    if (!btn || btn._flash) return;
    var html = btn.innerHTML, title = btn.getAttribute("title");
    btn._flash = true;
    btn.classList.add("is-done");
    btn.innerHTML = icon("check", "size-4") + '<span class="sr-only">' + esc(S.copied) + "</span>";
    btn.setAttribute("title", S.copied);
    announce(S.copied);
    setTimeout(function () { btn.innerHTML = html; btn.classList.remove("is-done"); if (title) btn.setAttribute("title", title); btn._flash = false; }, 1600);
  }

  var dialog = $("lib-preview"), frame = $("lib-preview-frame"), lastFocus = null;
  // A card's addresses as the dialog uses them: a web address or one of the site's own; anything else
  // (javascript:, data:, the "#" kit.href makes of one) → "".
  function safeUrl(u) { u = String(u || ""); return /^https?:\/\//i.test(u) || /^\/(?!\/)/.test(u) ? u : ""; }
  // The viewer's file, the frame out of the page and in again: one that stays in it leaves an entry per file in the tab's
  // history, and Back would load it here unseen. Back leaves the page, as everywhere on it.
  function show(url) {
    var box = frame.parentNode;
    box.removeChild(frame);
    frame.src = url;
    box.appendChild(frame);
  }
  function openPreview(btn) {
    var url = safeUrl(btn.getAttribute("data-lib-preview")), open = safeUrl(btn.getAttribute("data-open")) || url;
    if (!url) return;
    if (!dialog || typeof dialog.showModal !== "function") { window.open(open, "_blank", "noopener"); return; }
    lastFocus = btn;
    $("lib-preview-title").textContent = btn.getAttribute("data-title") || "";
    ["lib-preview-open", "lib-preview-open-m"].forEach(function (id) { var a = $(id); if (a) a.href = open; });
    var dl = $("lib-preview-dl"), dlUrl = safeUrl(btn.getAttribute("data-dl"));
    if (dl) { dl.href = dlUrl || open; dl.hidden = !dlUrl; }
    show(url);
    // Safari focuses no button or link it clicks, but <main>: the dialog gives the focus back to what has it now.
    try { btn.focus({ preventScroll: true }); } catch (x) { btn.focus(); }
    dialog.showModal();
    var close = dialog.querySelector("[data-lib-close]");
    if (close) close.focus();
  }
  if (dialog) {
    // Chrome tells of it with the next frame, the page usable already: a preview opened since keeps its file, and the
    // keyboard's place, where it has moved to since ("All in Flyers" pressed: the list's heading), stays.
    dialog.addEventListener("close", function () {
      if (dialog.open) return;
      show("about:blank");
      var a = document.activeElement;
      if (lastFocus && document.contains(lastFocus) && (!a || a === document.body || dialog.contains(a))) lastFocus.focus();
    });
    // Click on the dimmed backdrop closes the dialog.
    dialog.addEventListener("click", function (e) { if (e.target === dialog) dialog.close(); });
  }

  document.addEventListener("click", function (e) {
    var b;
    if ((b = e.target.closest("[data-lib-copy]"))) {
      e.preventDefault();
      GV.copy && GV.copy(b.getAttribute("data-lib-copy"));
      flash(b);
    } else if ((b = e.target.closest("[data-lib-share]"))) {
      e.preventDefault();
      var data = { title: b.getAttribute("data-title") || document.title, url: b.getAttribute("data-lib-share") };
      if (navigator.share) navigator.share(data).catch(function () {});
      else { GV.copy && GV.copy(data.url); flash(b); }
    } else if ((b = e.target.closest("[data-lib-preview]"))) {
      // (a real link — the hero card's flyers —: a Ctrl/⌘/Shift/Alt-click opens the file itself in a new tab or
      // window, as every link does; the Portfolio did the same. The cards' Preview buttons have nothing else to do.)
      if (b.matches("a[href]") && (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button > 0)) return;
      e.preventDefault();
      openPreview(b);
    } else if ((b = e.target.closest("[data-lib-close]"))) {
      e.preventDefault();
      if (dialog && dialog.open) dialog.close();
    }
  });

  /* ---------- the committee members' how-to (#how-docs): a link to it — or to anything inside a closed <details> —
     opens it, then brings it into view (the address itself on arrival, a change of it, a click on a link to it while
     the address already says it). Was committee.js openTarget's on the Portfolio; this page loads no committee.js. ---------- */
  function openTarget(id) {
    var el = id && document.getElementById(id);
    var dt = el && el.closest && el.closest("details");
    if (!dt) return false;
    for (var x = dt; x; x = x.parentElement && x.parentElement.closest("details")) x.open = true;
    el.scrollIntoView({ block: "start" });
    return true;
  }
  function hashId() { try { return location.hash ? decodeURIComponent(location.hash.slice(1)) : ""; } catch (e) { return ""; } }
  window.addEventListener("hashchange", function () { openTarget(hashId()); });
  // The keyboard's place moves to `el` (a disclosure: its summary; a place no key reaches: it takes the focus once,
  // tabindex -1) — without scrolling (the caller has brought it into view). Tab then goes on from there, as after the
  // browser's own jump to an anchor.
  function focusAt(el) {
    var f = el && (el.matches("details") ? el.querySelector("summary") : el);
    if (!f) return;
    if (!f.matches("a[href], button, input, select, textarea, summary, [tabindex]")) f.setAttribute("tabindex", "-1");
    try { f.focus({ preventScroll: true }); } catch (x) { f.focus(); }
  }
  /* A link to a place on this page (the hero's "Browse documents" → #lib-main; the empty state's "How to add documents"
     → #how-docs) is taken here: the place in view (a disclosure opened first), the keyboard focus there — and NO new
     history entry. The browser's own jump adds one, the filters chosen after it then rewrite it (writeUrl), and Back
     cleared them all in place; now Back leaves the page, as everywhere on it. The members' how-to keeps its #how-docs in
     the address (a copied address opens it); #lib-main never goes there (writeUrl). The site's skip link (outside the
     page's own block, #documents) stays the browser's. */
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest('a[href^="#"]');
    if (!a || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var id = a.getAttribute("href").slice(1);
    var el = id && document.getElementById(id);
    if (!el || !a.closest("#documents")) return;
    e.preventDefault();
    if (el.closest("details")) {
      try { history.replaceState(null, "", location.pathname + location.search + "#" + id); } catch (x) {}
      openTarget(id);
    } else el.scrollIntoView({ block: "start" });   // (smooth, by the page's scroll-smooth — unless motion is reduced)
    focusAt(el);
  });

  /* ================================================================ */
  /*  Browse: search + facets + collections                            */
  /* ================================================================ */
  var results = $("lib-results");
  var input = $("lib-q"), form = $("lib-form");
  if (!results || !input) {
    // Empty library (nothing synced yet): the search box still works as a
    // shortcut to the site-wide search.
    if (form && input) form.addEventListener("submit", function (e) { e.preventDefault(); location.href = kit.href(CFG.search) + (input.value.trim() ? "?q=" + encodeURIComponent(input.value.trim()) : ""); });
    openTarget(hashId());
    return;
  }

  var clearBtn = $("lib-clear"), kbd = $("lib-kbd"), statusEl = $("lib-status");
  var moreWrap = $("lib-more-wrap"), moreBtn = $("lib-more"), shownEl = $("lib-shown");
  var emptyEl = $("lib-empty"), partialEl = $("lib-partial"), errorEl = $("lib-error"), activeEl = $("lib-active");
  var olderEl = $("lib-older");
  var sortSel = $("lib-sort"), facetsEl = $("lib-facets"), facetsToggle = $("lib-facets-toggle"), facetsN = $("lib-facets-n");
  var clearAllBtn = $("lib-clear-all"), siteSearch = $("lib-site-search"), doneBtn = $("lib-facets-done");
  var chips = [].slice.call(document.querySelectorAll(".lib-chip[data-f]"));
  var facetGroups = [].slice.call(document.querySelectorAll("#lib-facets .lib-facet"));
  var newChip = $("lib-only-new");
  var colBtns = [].slice.call(document.querySelectorAll(".lib-col"));
  var viewBtns = [].slice.call(document.querySelectorAll(".lib-view [data-view]"));
  var relOpt = sortSel && sortSel.querySelector('option[value="rel"]');

  // The filter groups, in the sidebar's order: Source, Type, Format, Language, Year, Panel ("Only new" is state.nw).
  var FACETS = ["src", "cat", "fmt", "lang", "year", "panel"];
  var COLS = {};
  (CFG.cols || []).forEach(function (c) { COLS[c.key] = c; });
  // The page's words for a value with no chip today (lib-config `known`: eleventy/filters/library.js libraryKnown)
  var KNOWN = CFG.known || {};
  var KNOWN_CAT = KNOWN.cat || {}, KNOWN_PANEL = KNOWN.panel || {}, DRIVE_TYPES = KNOWN.drive || [];

  var state = { q: "", src: new Set(), cat: new Set(), fmt: new Set(), lang: new Set(), year: new Set(), panel: new Set(), nw: false, col: "", sort: "", view: "grid" };
  var docs = null, refs = [], cats = {}, panels = {}, ms = null;
  var list = [], shown = CFG.pageSize, termsById = null, partial = false, hydrated = false;

  function val(f, d) {
    return f === "src" ? d.s : f === "lang" ? d.l : f === "cat" ? d.c : f === "fmt" ? d.ft || "pdf"
      : f === "panel" ? (d.pn ? String(d.pn) : "") : d.d ? d.d.slice(0, 4) : "";
  }
  // (a file no page links any more shows no "New" either, nor an old price sheet: the build never marks one so —
  // libraryDoc — and the page agrees whatever its index says)
  function isNew(d) { return !!(d.n && !d.or && !d.op); }
  // Facet values of a document: one each, except the languages of all its editions.
  function vals(f, d) { return f === "lang" && d.ls && d.ls.length ? d.ls : [val(f, d)]; }
  function passes(f, d) {
    if (!state[f].size) return true;
    var v = vals(f, d);
    for (var i = 0; i < v.length; i++) if (state[f].has(v[i])) return true;
    return false;
  }
  function filtered() { return !!(state.q.trim() || state.col || state.nw || FACETS.some(function (f) { return state[f].size; })); }
  // The list shows flyers only (Type "Flyers" alone, or the Flyers collection): the committee's pinned flyers first.
  function flyersOnly() { return state.col === "flyers" || (state.cat.size === 1 && state.cat.has("flyer")); }
  function effectiveSort() { return state.sort || (state.q.trim() ? "rel" : "new"); }

  /* ---------- URL <-> state ---------- */
  var LEGACY_CAT = { gvr: "gvr-kit", rlv: "rlv-kit" };
  // Other words for this page's types: the Portfolio's tabs (#docs-flyers, ?cat=flyers), its "Other" folder (the
  // English and the Spanish anchor), the Drive's own folder words.
  var CAT_ALIAS = { flyers: "flyer", volantes: "flyer", "folder-other": "other", "folder-otros": "other", form: "forms",
    report: "reports", minutes: "notes", workshop: "workshops", postcards: "postcard", catalogs: "catalog" };
  // (round 46) a General Service Conference by another of its words — "77gsc", "gsc77", "csg-77", the type its folder's
  // files had before the site knew the Conference ("folder-77gsc", named "77gsc") — is its Conference's type, "gsc-77"
  // ("gsc" without a number: every Conference's, readUrl)
  var GSC_WORD = /^(?:folder-)?(?:(\d{1,3})(?:st|nd|rd|th)?-?)?(?:gsc|csg)(?:-?(\d{1,3}))?$/;
  function catKey(v) {
    if (Object.prototype.hasOwnProperty.call(CAT_ALIAS, v)) return CAT_ALIAS[v];
    var g = GSC_WORD.exec(v), n = g ? Number(g[1] || g[2] || 0) : 0;
    return g ? (n ? "gsc-" + n : "gsc") : v;
  }
  function chipOf(f, v) { return chips.filter(function (c) { return c.getAttribute("data-f") === f && c.getAttribute("data-v") === v; })[0] || null; }
  function hasChip(f, v) { return !!chipOf(f, v); }
  // A filter value's words in the page language: its chip's, else the page's own for a value with no document today
  // (every type the site names and the committee's folders, the formats, languages, sources, the committee's panels);
  // "" = a value the page has no word for (a type or folder that no longer exists, a year with nothing, a typo).
  function word(f, v) {
    var c = chipOf(f, v);
    if (c) { var w = c.querySelector("span:not([data-n]):not(.lib-dot)"); return w ? w.textContent : v; }
    var m = f === "src" ? CFG.srcLong : f === "cat" ? KNOWN_CAT : f === "fmt" ? CFG.ft : f === "lang" ? CFG.langs : f === "panel" ? KNOWN_PANEL : null;
    return m && Object.prototype.hasOwnProperty.call(m, v) && m[v] ? String(m[v]) : "";
  }
  function readUrl(search) {
    var p = new URLSearchParams(search == null ? location.search : search);
    state.q = p.get("q") || "";
    FACETS.forEach(function (f) { state[f] = new Set((p.get(f) || "").split(",").map(function (s) { return s.trim(); }).filter(Boolean)); });
    state.cat = new Set(Array.from(state.cat).map(catKey));
    // ?cat=gsc (a General Service Conference without its number — round 46): every Conference the list has ("gsc-77" …)
    // while no folder without a number has files of its own
    if (state.cat.has("gsc") && !hasChip("cat", "gsc")) {
      var confs = chips.filter(function (c) { return c.getAttribute("data-f") === "cat" && /^gsc-\d+$/.test(c.getAttribute("data-v")); });
      if (confs.length) { state.cat.delete("gsc"); confs.forEach(function (c) { state.cat.add(c.getAttribute("data-v")); }); }
    }
    state.nw = p.get("new") === "1";
    state.col = COLS[p.get("col")] ? p.get("col") : "";
    // ?cat=gvr -> the GVR kit collection (links from other pages use the crawler's
    // categories; here kit PDFs are filed by document type and the kits are collections).
    if (!state.col && state.cat.size === 1) {
      var only = Array.from(state.cat)[0];
      if (LEGACY_CAT[only] && COLS[LEGACY_CAT[only]] && !hasChip("cat", only)) { state.col = LEGACY_CAT[only]; state.cat.clear(); }
    }
    // A value the page has no word for is dropped (an old ?cat=folder-x, ?year=1999, a typo — as Watch does): the list
    // is not filtered to nothing under a raw key, and the address is written without it (update → writeUrl). A value the
    // page knows but has no document of today stays, under its own name (?cat=forms while no sign-up form is open:
    // renderEmpty says "nothing yet").
    FACETS.forEach(function (f) { state[f] = new Set(Array.from(state[f]).filter(function (v) { return !!word(f, v); })); });
    var s = p.get("sort");
    state.sort = ["new", "old", "az", "rel"].indexOf(s) !== -1 ? s : "";
    var v = p.get("view");
    if (!v) { try { v = localStorage.getItem("lib-view"); } catch (e) {} }
    if (!v) v = deviceView();
    state.view = v === "list" ? "list" : "grid";
  }
  // The Portfolio's anchors (old /portfolio/ links forwarded with their #anchor, the oldest /documents/ ones):
  // #docs-<category> → that Type (when the list has it) and the list in view; #doc-list → the list in view. #lib-all,
  // the list of committee files the page has only without JavaScript (the hero's "Committee files" ?src=neta#lib-all,
  // the Meetings page's ?col=reports#lib-all, opened in a new tab or from another page): the list in view too. An
  // anchor that names something on this page is left alone (the hero card's #docs-aside-title …). → true when one was
  // read. On arrival, and when the address changes to one while the page is open (fromAddress, below).
  function oldAnchor(id) { return !!id && !document.getElementById(id) && (/^docs-(?:h-)?./.test(id) || id === "doc-list" || id === "lib-all"); }
  function legacyHash() {
    var id = hashId();
    if (!oldAnchor(id)) return false;
    var m = /^docs-(?:h-)?(.+)$/.exec(id);
    if (m) { var k = catKey(m[1]); if (hasChip("cat", k)) { state.cat = new Set([k]); state.col = ""; } }
    try { history.replaceState(null, "", location.pathname + location.search); } catch (e) {}
    return true;
  }
  // Phones default to the compact list, larger screens to the card grid.
  function deviceView() { return window.innerWidth < 640 ? "list" : "grid"; }
  function writeUrl() {
    var p = new URLSearchParams();
    if (state.q.trim()) p.set("q", state.q.trim());
    FACETS.forEach(function (f) { if (state[f].size) p.set(f, Array.from(state[f]).join(",")); });
    if (state.nw) p.set("new", "1");
    if (state.col) p.set("col", state.col);
    if (state.sort) p.set("sort", state.sort);
    // Only a view that differs from this screen's default goes in the URL, so a
    // link shared from a phone does not force list view on a desktop (and back).
    if (state.view !== deviceView()) p.set("view", state.view);
    var qs = p.toString();
    // (the address keeps its #place while it names something on this page — the members' how-to, a card —; never the
    // hero's #lib-main jump, nor an anchor this page has not got: the Meetings page's #lib-all, which only the list
    // without JavaScript has)
    var h = hashId(), hash = h && h !== "lib-main" && document.getElementById(h) ? location.hash : "";
    try { history.replaceState(null, "", location.pathname + (qs ? "?" + qs : "") + hash); } catch (e) {}
    if (siteSearch) siteSearch.href = kit.href(CFG.search) + (state.q.trim() ? "?q=" + encodeURIComponent(state.q.trim()) : "");
  }

  /* ---------- data ---------- */
  /* kit.fetchJson (search.js): a server that doesn't answer within 20 s counts as failed, so a stalled connection ends
     in the error box with its Retry — before, the cards stayed dimmed (aria-busy) under the query for good. Only the
     wait for the answer is timed, never the download (a slow phone connection still gets the whole index). `loading`:
     Retry pressed again while a request is under way doesn't start a second one. */
  var loading = false, arrivedAt = "";
  /* Which list it is (round 41b): the page says the content version of the list it was built with and its data's time
     (CFG.list: { h, at } — libIndexStamp), and each list says its own (`h`, `updated`). On a weak signal the offline
     worker answers with the copy it kept from the last visit, and the browser's HTTP cache may hold one for 10 minutes:
     the round-41 page was filled from the OLD Library's list (no committee flyers: "1 matching document" for 34). So:
       - the list is asked for by its version (?v=<h>): never an older one out of the HTTP cache, and this site's worker
         (networkFirst) waits for it unless it kept that very one, instead of handing over another version after 6 s;
       - this page's own list, or a newer one (`updated`), is drawn; anything else — an older worker's kept copy, a list
         from before lists said their version — is not: it is asked for again (REASK times, past the HTTP cache), and
         looked for in the caches (an older worker keeps the late answer there: every PAUSE for SOON_FOR, then as below),
         while the server's own cards stay on screen; the same once the answer has taken KEPT_AFTER, whatever the network
         does (the right list may be on the device under another address: the plain one, another ?v=);
       - only when this page's own cannot be had, another list OF THIS KIND (it says its version) is drawn — the worker's
         answer, or the kept copy read from the caches (offline; a server that never answers) — with a line that says so
         and "Try again"; a list from before that is never drawn: the error box;
       - and then the caches are looked in for a while longer (LATE_FOR, every LATE_EVERY; a hidden tab looks for nothing,
         and its time does not count; no more once the page is left): the good answer that comes after that is kept there,
         and the page is drawn again with it. Its filters, search, order and "Load more" stay, what the visitor reads keeps
         its place on the screen and the keyboard its own (keepPlace); never under a finger or a button held down, within a
         second of a tap, a scroll or a key (quiet), nor under an open preview. */
  var OWN = CFG.list && CFG.list.h ? CFG.list : null;
  var REASK = 3, PAUSE = 1000, SOON_FOR = 20000, KEPT_AFTER = 6000, LATE_EVERY = 5000, LATE_FOR = 120000;
  function current(json) { return !OWN || json.h === OWN.h || !!(json.h && String(json.updated || "") > String(OWN.at || "")); }
  function keptList() {
    try {
      return window.caches.match(kit.href(CFG.index), { ignoreSearch: true })
        .then(function (r) { return r ? r.json() : null; })
        .then(function (json) { return json && json.h ? json : null; }, function () { return null; });
    } catch (e) { return Promise.resolve(null); }
  }
  var looking = 0;                              // the look in the caches that goes on (0: none)
  function lookNoMore() { clearInterval(looking); looking = 0; }
  window.addEventListener("pagehide", lookNoMore);
  // Nothing held down, and no tap, key or scroll within the last second; no preview open over the list. (Down: the fingers on
  // the screen — a pan cancels their pointers, not them —, and a pressed button: a drag cancels a mouse's pointer, and the
  // button is up at the drag's end. Where the end never comes: a pointer that moves with no button, the window or the tab left.)
  var stirred = 0, fingers = 0, button = false;
  ["pointerdown", "pointerup", "pointercancel", "dragend", "touchstart", "touchend", "touchcancel", "keydown", "wheel", "scroll"].forEach(function (t) {
    window.addEventListener(t, function (e) {
      stirred = Date.now();
      if (e.touches) fingers = e.touches.length;
      if (t === "pointerdown") button = true;
      else if (t === "pointerup" || t === "dragend" || (t === "pointercancel" && e.pointerType !== "mouse")) button = false;
    }, { capture: true, passive: true });
  });
  window.addEventListener("pointermove", function (e) { if (!e.buttons) button = false; }, { capture: true, passive: true });
  function letGo() { fingers = 0; button = false; }
  window.addEventListener("blur", letGo);
  document.addEventListener("visibilitychange", letGo);
  function quiet() { return !fingers && !button && Date.now() - stirred > 1000 && !(dialog && dialog.open) && !document.hidden; }
  /* Before a list is drawn under a visitor who is reading (a late one: load) → what puts them back after it. Scrolled into
     the list (the box that says nothing matches, while the list is hidden): the card with the keyboard's place, when it is
     on the screen and the new list has it, else the first card on the screen that the new list has too, stays where it is;
     past it (its end above the middle of the screen): what follows it does; the list's beginning on the screen, or ahead:
     nothing to do. The keyboard's place: the same link or button of the same card, the same filter pill; a card that is
     gone, a button that hides ("Try again"): the list's heading. (The keyboard's card first since round 46: cards that
     come in above move the others into new rows — in a grid, rows as tall as their tallest card —, so the first card on
     the screen could stay while the one being read, further down, moved by a few pixels: 4 at 1280px with the day's data.) */
  function keepPlace() {
    var a = document.activeElement, card = a && a.closest && a.closest("#lib-results .lib-card");
    var box = card || (a && a.closest && a.closest("#lib-active, #lib-error, #lib-older, #lib-empty, #lib-more-wrap"));
    var at = box ? [].indexOf.call(box.querySelectorAll("a, button"), a) : -1, id = box && box.id;
    var into = (results.hidden ? emptyEl : results).getBoundingClientRect().top < 0;
    var end = results.parentNode.getBoundingClientRect().bottom;
    var past = into && end < window.innerHeight / 2, seen = [];
    if (into) [].forEach.call(results.children, function (c) {
      var r = c.getBoundingClientRect();
      if (c.id && r.bottom > 0 && r.top < window.innerHeight) seen.push([c.id, r.top]);
    });
    for (var i = 1; card && i < seen.length; i++) if (seen[i][0] === card.id) { seen.unshift(seen.splice(i, 1)[0]); break; }
    return function () {
      var by = 0, s = seen.filter(function (x) { return results.contains($(x[0])); })[0];
      if (past) by = results.parentNode.getBoundingClientRect().bottom - end;
      else if (s) by = $(s[0]).getBoundingClientRect().top - s[1];
      if (by) window.scrollBy({ top: by, left: 0, behavior: "instant" });   // (the page's own scrolling is smooth)
      if (!box) return;
      var now = $(id), f = now && !now.hidden ? now.querySelectorAll("a, button")[at] : null;
      if (f) f.focus({ preventScroll: true }); else focusAt($("lib-results-h"));
    };
  }
  function load() {
    if (loading) return;
    loading = true;
    lookNoMore();
    var onRetry = document.activeElement && document.activeElement.closest && document.activeElement.closest("#lib-error, #lib-older");
    errorEl.hidden = true;
    if (olderEl) olderEl.hidden = true;
    if (onRetry) focusAt($("lib-results-h"));   // (the pressed "Try again" hides with its box: the keyboard's place stays here)
    results.setAttribute("aria-busy", filtered() ? "true" : "false");
    var other = null;                           // an older list of this kind, in case this page's own cannot be had
    var over = false, drawn = false;            // over: a list is drawn, or given up (a late answer changes nothing)
    function done() { over = true; loading = false; lookNoMore(); results.removeAttribute("aria-busy"); }
    function failed() { done(); errorEl.hidden = false; lookOn(LATE_EVERY, LATE_FOR); }
    function draw(json) {
      var back = over ? keepPlace() : null;     // (given up before: the look that went on has found it)
      done();
      refs = json.refs || [];
      cats = json.cats || {};
      panels = json.panels || {};
      docs = (json.items || []).map(function (d, i) { d._i = i; return d; });
      ms = null;
      update(!OWN || json.h === OWN.h, !!back);
      errorEl.hidden = true;
      if (olderEl) olderEl.hidden = current(json);
      drawn = true;
      if (!current(json)) lookOn(LATE_EVERY, LATE_FOR);
      // the address's #how-docs, opened on arrival: brought into view again now that the list has its real length (a
      // filter in the address redraws it shorter, and the first jump — still under way, or done — aimed at where the
      // how-to was before), unless the visitor has moved on since (arrivedAt: the start, below)
      if (back) back();
      else if (arrivedAt && hashId() === arrivedAt) openTarget(arrivedAt);
      arrivedAt = "";
    }
    function settle() {
      if (drawn) return;                        // (meanwhile, from the caches: lookOn)
      if (!OWN) { failed(); return; }
      (other ? Promise.resolve(other) : keptList())
        .then(function (json) { if (drawn) return; if (json) draw(json); else failed(); }).catch(failed);
    }
    // Look in the caches, now and every `every` ms (for `ms` at most, the tab on the screen), until this page's own list or
    // a newer one is there; the fast pace (PAUSE) goes on at the slow one
    function lookOn(every, ms) {
      if (!OWN) return;
      lookNoMore();
      var left = ms / every, me = looking = setInterval(look, every);
      function look() {
        if (document.hidden) return;
        if (left-- <= 0) { if (every < LATE_EVERY) lookOn(LATE_EVERY, LATE_FOR); else lookNoMore(); return; }
        if (over && !quiet()) return;
        keptList().then(function (json) { if (json && current(json) && me === looking && (!over || quiet())) draw(json); });
      }
      look();
    }
    setTimeout(function () { if (!over && !looking) lookOn(PAUSE, SOON_FOR); }, KEPT_AFTER);
    function ask(n) {
      var opts = { credentials: "same-origin" };
      if (n) opts.cache = "no-cache";
      kit.fetchJson(kit.href(CFG.index) + (OWN ? "?v=" + encodeURIComponent(OWN.h) : ""), opts).then(function (json) {
        if (over) return;
        if (current(json)) { draw(json); return; }
        if (json.h) other = json;
        if (!looking) lookOn(PAUSE, SOON_FOR);
        if (n < REASK) setTimeout(function () { if (!over) ask(n + 1); }, PAUSE); else settle();
      }).catch(settle);
    }
    ask(0);
  }

  // Built lazily on the first query (browsing with facets alone never needs it).
  function ensureIndex() {
    if (ms) return ms;
    ms = kit.create(["t", "o", "x", "r", "c"], { t: 3, o: 2, x: 1, r: 0.6, c: 0.8 });
    ms.addAll(docs.map(function (d) {
      var ref = d.r != null && refs[d.r] ? refs[d.r][1] : "";
      return {
        id: d._i, t: d.t, o: d.o || "", x: d.x || "", r: ref,
        // (its type, source, language, year — and its format when not a PDF: "video", "imagen", "slides")
        c: [cats[d.c] || d.c, CFG.src[d.s], CFG.srcLong[d.s], CFG.langs[d.l], d.d ? d.d.slice(0, 4) : "", d.ft && d.ft !== "pdf" ? CFG.ft[d.ft] || "" : ""].join(" "),
      };
    }));
    return ms;
  }

  /* ---------- compute + render ---------- */
  /* (since round 50) A document's place before any other order: the current documents, then the files no page links any
     more, then the old price sheets (`op`: extra.old_prices, replaced by AA Grapevine's newest prices — "Earlier prices" on
     the card) — eleventy/filters/library.js libraryTier, the list's own order. A–Z is the titles' order alone. */
  function tier(d) { return (d.op ? 2 : 0) + (d.or ? 1 : 0); }
  /* (since round 50) …and in a search the newer of two documents with the same words first, as the site search ranks
     (search.js boostDocument): up to ×1.25 for today's, nothing for one two years old or undated. Before, "prices" listed
     the 2024 postcards above December 2026's price notice. */
  var DAY_MS = 864e5;
  function recency(d) {
    if (!d.d) return 1;
    var age = (Date.now() - new Date(d.d + "T12:00:00Z").getTime()) / DAY_MS;
    return isNaN(age) ? 1 : 1 + 0.25 * Math.max(0, Math.min(1, 1 - age / 730));
  }
  function compute() {
    var q = state.q.trim(), base;
    termsById = null;
    partial = false;
    if (q) {
      var r = kit.search(ensureIndex(), q);
      partial = r.partial;
      termsById = {};
      // Files no page links to any more rank below live ones with a similar score, older ones below newer ones
      // (recency); documents found only through the other language's words (h.alt: "padrino" for "sponsor") come after
      // the rest — and after all of them (since round 50) the old price sheets: "price" lists the prices of today first.
      var hits = r.hits.map(function (h, i) { var d = docs[h.id]; return { h: h, i: i, op: d.op ? 1 : 0, sc: h.score * (d.or ? 0.5 : 1) * recency(d) }; });
      hits.sort(function (a, b) { return a.op - b.op || (a.h.alt ? 1 : 0) - (b.h.alt ? 1 : 0) || b.sc - a.sc || a.i - b.i; });
      base = hits.map(function (x) { termsById[x.h.id] = x.h.terms; return docs[x.h.id]; });
    } else base = docs;
    var inCol = state.col ? COLS[state.col].code : "";
    // Faceted counts: each facet counts over items matching every OTHER facet (and "Only new"); "Only new" counts the
    // new ones among the items every facet lets through. (Since round 50) the quick collections count what each would
    // show instead of the one chosen: the search's documents that every facet and "Only new" let through (`col`, by
    // the collection's letter) — the tiles kept the whole list's numbers ("Flyers & postcards 72" for 3).
    var counts = { src: {}, cat: {}, fmt: {}, lang: {}, year: {}, panel: {}, nw: 0, col: {} }, out = [], nf = FACETS.length;
    base.forEach(function (d) {
      var pass = FACETS.map(function (f) { return passes(f, d); });
      var fresh = isNew(d), all = pass.every(Boolean), co = d.co || "";
      if (all && (fresh || !state.nw)) for (var c = 0; c < co.length; c++) if (co.indexOf(co[c]) === c) counts.col[co[c]] = (counts.col[co[c]] || 0) + 1;
      if (inCol && co.indexOf(inCol) === -1) return;
      if (all && fresh) counts.nw++;
      if (all && (fresh || !state.nw)) out.push(d);
      if (state.nw && !fresh) return;
      FACETS.forEach(function (f, i) {
        for (var j = 0; j < nf; j++) if (j !== i && !pass[j]) return;
        vals(f, d).forEach(function (v) { counts[f][v] = (counts[f][v] || 0) + 1; });
      });
    });
    var sort = effectiveSort();
    // (the default order with flyers only: the committee's pinned flyers first, in their order — `pin`)
    if (sort === "new" && !q && flyersOnly()) out.sort(function (a, b) { return (a.pin || 1e9) - (b.pin || 1e9) || tier(a) - tier(b) || a._i - b._i; });
    else if (sort === "new") out.sort(function (a, b) { return tier(a) - tier(b) || a._i - b._i; });
    else if (sort === "old") out.sort(function (a, b) { return tier(a) - tier(b) || (a.d ? 0 : 1) - (b.d ? 0 : 1) || b._i - a._i; });
    else if (sort === "az") out.sort(function (a, b) { return a.t.localeCompare(b.t, LANG, { sensitivity: "base", numeric: true }); });
    list = out;
    return counts;
  }

  function srcBadge(s) {
    if (s === "lv") return '<span class="badge-lv">' + icon("grapes", "size-3") + " La Viña</span>";
    if (s === "neta") return '<span class="badge-vine">' + icon("users", "size-3") + " NETA 65</span>";
    return '<span class="badge-gv">' + icon("grapes", "size-3") + " Grapevine</span>";
  }

  function fileSize(b) {
    b = Number(b) || 0;
    if (!b) return "";
    var u = ["B", "KB", "MB", "GB"], i = 0;
    while (b >= 1024 && i < u.length - 1) { b /= 1024; i++; }
    return b.toFixed(i ? 1 : 0) + " " + u[i];
  }

  // Language names in their own language, for the edition links ("English · Español").
  var ENDONYMS = { en: "English", es: "Español", fr: "Français" };
  function versionsRow(d) {
    if (!d.vs || d.vs.length < 2) return "";
    return '<p class="lib-versions">' + icon("languages", "size-3.5") + "<span>" + esc(S.versions) + "</span>" +
      d.vs.map(function (v) {
        var l = String(v[0] || "");
        return '<a href="' + esc(kit.href(v[1])) + '" hreflang="' + esc(l) + '" target="_blank" rel="noopener"><span lang="' + esc(l) + '">' +
          esc(ENDONYMS[l] || l.toUpperCase()) + "</span>" + (l !== LANG ? '<span class="sr-only"> (' + esc(CFG.langs[l] || l) + ")</span>" : "") + "</a>";
      }).join("") + "</p>";
  }

  /* (since round 50) A Drive picture's smaller files for a card's srcset, as the page's own cards have them (eleventy/filters/
     library.js thumbSrcset: =w240 / =w400 / =w600; sizes="auto": the width the card really draws it) — " srcset=… sizes=…"
     to put in the tag, "" for any other picture. The list view draws a first page 76 px wide on a phone, and the
     600-pixel file came for it. */
  var THUMB_WIDTHS = [240, 400, 600];
  function thumbSet(u) {
    u = String(u || "");
    if (!/^https:\/\/lh3\.googleusercontent\.com\/[\w./-]+=w\d+$/.test(u)) return "";
    return ' srcset="' + esc(THUMB_WIDTHS.map(function (w) { return u.replace(/=w\d+$/, "=w" + w) + " " + w + "w"; }).join(", ")) +
      '" sizes="auto, (min-width: 40rem) 300px, 100vw"';
  }

  function renderCard(d) {
    var terms = termsById && termsById[d._i];
    var t = d.t, title = kit.highlight(t, terms);
    // d.o only exists when d.t is a translation; else d.t IS the original title, in language tl.
    var tl = d.tl || d.l || "";
    var ft = d.ft || "pdf", ref = d.r != null ? refs[d.r] : null;
    var th = d.th ? esc(kit.href(d.th)) : "", ths = thumbSet(d.th);
    // a committee file's download is the Portfolio's (none for a form, none Drive can't hand over); a crawled PDF is its own
    var dlu = d.s === "neta" ? d.dl || "" : d.dl || d.u;
    var open = esc(kit.href(d.u)), tA = { title: t };
    var meta = [];
    // (the dates as the page writes them: its "medium" style is the long month name — search.js fmtYmd's "long")
    if (d.d) meta.push('<time datetime="' + esc(d.d) + '">' + esc(d.ad ? kit.fill(S.added, { date: kit.fmtYmd(d.d, "long") }) : kit.fmtYmd(d.d, d.dp === "m" ? "month" : "long")) + "</time>");
    if (d.pg) meta.push("<span>" + esc(d.pg === 1 ? S.pageOne : kit.fill(S.pages, { n: num(d.pg) })) + "</span>");
    if (d.sz) meta.push("<span>" + esc(fileSize(d.sz)) + "</span>");
    if (d.hx) meta.push("<span>" + esc(kit.fill(S.opensOn, { host: d.hx })) + "</span>");

    // a Google Form: one button, "Sign up" (no preview, no download)
    var actions = ft === "form"
      ? '<a class="lib-btn lib-btn-main is-go" href="' + open + '" target="_blank" rel="noopener">' + icon("clipboard-pen-line", "size-4") + "<span>" + esc(S.signUp) + '</span><span class="sr-only">: ' + esc(t) + "</span></a>"
      : d.pv
      ? '<button type="button" class="lib-btn lib-btn-main" data-js-only data-lib-preview="' + esc(kit.href(d.pv)) + '" data-title="' + esc(t) + '" data-open="' + open + '" data-dl="' + esc(d.dl ? kit.href(d.dl) : "") + '" aria-label="' + esc(kit.fill(S.previewAria, tA)) + '">' + icon("eye", "size-4") + "<span>" + esc(S.preview) + "</span></button>" +
        '<a class="lib-btn lib-icon" href="' + open + '" target="_blank" rel="noopener" aria-label="' + esc(kit.fill(S.openAria, tA)) + '" title="' + esc(S.open) + '">' + icon("external-link", "size-4") + "</a>"
      : '<a class="lib-btn lib-btn-main" href="' + open + '" target="_blank" rel="noopener" aria-label="' + esc(kit.fill(S.openAria, tA)) + '">' + icon("external-link", "size-4") + "<span>" + esc(S.open) + "</span></a>";
    actions +=
      (dlu ? '<a class="lib-btn lib-icon" href="' + esc(kit.href(dlu)) + '" download target="_blank" rel="noopener" aria-label="' + esc(kit.fill(S.downloadAria, tA)) + '" title="' + esc(S.download) + '">' + icon("download", "size-4") + "</a>" : "") +
      (d.pv ? "" : '<button type="button" class="lib-btn lib-icon" data-js-only data-lib-copy="' + open + '" aria-label="' + esc(kit.fill(S.copyAria, tA)) + '" title="' + esc(S.copyLink) + '">' + icon("link", "size-4") + "</button>") +
      '<button type="button" class="lib-btn lib-icon" data-js-only data-lib-share="' + open + '" data-title="' + esc(t) + '" aria-label="' + esc(kit.fill(S.shareAria, tA)) + '" title="' + esc(S.share) + '">' + icon("share-2", "size-4") + "</button>";

    // the type: a General Service Conference's by its short name ("77th GSC" — lib-config catShort, round 46), its whole
    // name for screen readers
    var catName = esc(cats[d.c] || d.c), short = CFG.catShort && Object.prototype.hasOwnProperty.call(CFG.catShort, d.c) ? CFG.catShort[d.c] : "";
    var catBadge = short ? '<span aria-hidden="true">' + esc(short) + '</span><span class="sr-only">' + catName + "</span>" : catName;
    var langHelp = d.l ? (CFG.langTitle && CFG.langTitle[d.l]) || (CFG.langs && CFG.langs[d.l]) || d.l : "";
    var opHelp = d.op ? kit.fill(S.oldPricesHelp, { date: kit.fmtYmd(d.op, "long") }) : "";

    // (is-deck: a deck's first slide, shown whole — in the list view its column takes what the card can spare)
    return '<article class="lib-card is-fresh' + (d.or ? " is-orphan" : "") + (ft === "slides" && th && d.tf ? " is-deck" : "") + '" id="doc-' + esc(String(d.id).replace(/:/g, "-")) + '">' +
      '<div class="lib-media"><div class="lib-tile" data-tone="' + esc(d.s) + '" aria-hidden="true"><span class="lib-sheet"><span class="lib-sheet-icon">' +
      icon(CFG.catIcons[d.c] || "file-text", "size-6") + '</span><span class="lib-sheet-lines"></span>' + (ft !== "pdf" ? '<span class="lib-sheet-ft">' + esc(CFG.ft[ft] || ft) + "</span>" : "") + "</span></div>" +
      (th && d.tf ? '<img class="lib-th-blur" src="' + th + '"' + ths + ' alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.remove()">' : "") +
      (th ? "<img" + (d.tf ? ' class="lib-th-fit"' : "") + ' src="' + th + '"' + ths + ' alt="' + esc(t) + '" aria-hidden="true" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.remove()">' : "") +
      (isNew(d) ? '<span class="badge-new lib-new">' + esc(S.isNew) + "</span>" : "") + "</div>" +
      '<div class="lib-body"><div class="lib-badges">' + srcBadge(d.s) + '<span class="badge-muted">' + catBadge + "</span>" +
      // (the document's language: its code to the eye, its words to a screen reader — since round 50, as the page's own
      // cards; an old price sheet's "Earlier prices", the day its prices were replaced in its title and for screen readers)
      (d.l && d.l !== LANG ? '<span class="badge-muted" title="' + esc(langHelp) + '"><span class="uppercase" aria-hidden="true">' + esc(d.l) + '</span><span class="sr-only">' + esc(langHelp) + "</span></span>" : "") +
      (d.op ? '<span class="badge-muted lib-old" title="' + esc(opHelp) + '">' + icon("history", "size-3") + " " + esc(S.oldPrices) + '<span class="sr-only">: ' + esc(opHelp) + "</span></span>" : "") +
      (d.pin ? '<span class="badge-lv">' + icon("pin", "size-3") + " " + esc(S.pinned) + "</span>" : "") +
      (CFG.multiPanel && d.pn && panels[d.pn] ? '<span class="badge-muted">' + icon("layers", "size-3") + " " + esc(panels[d.pn]) + "</span>" : "") + "</div>" +
      '<h3 class="lib-title"' + (!d.o && tl && tl !== LANG ? ' lang="' + esc(tl) + '"' : "") + '><a href="' + open + '" target="_blank" rel="noopener">' + title + "</a></h3>" +
      (d.o ? '<p class="lib-orig"><span class="sr-only">' + esc(S.original) + ": </span><span" + (tl ? ' lang="' + esc(tl) + '"' : "") + ">" + kit.highlight(d.o, terms) + "</span></p>" : "") +
      (d.ev ? '<p class="lib-event">' + icon("calendar-days", "size-3.5") + '<time datetime="' + esc(d.ev) + '">' + esc(kit.fill(S.eventOn, { date: kit.fmtYmd(d.ev, "long") })) + "</time></p>" : "") +
      (meta.length ? '<p class="lib-meta">' + meta.join("") + "</p>" : "") +
      versionsRow(d) +
      (ref ? '<p class="lib-ref">' + esc(S.foundOn) + ' <a href="' + esc(kit.href(ref[0])) + '" target="_blank" rel="noopener">' + esc(ref[1]) + "</a></p>" : "") +
      (d.or ? '<p class="lib-orphan">' + icon("unlink", "size-3.5") + "<span>" + esc(S.orphan) + "</span></p>" : "") +
      (d.m ? '<p class="lib-auto"><span class="auto-note" title="' + esc(S.autoHelp) + '">' + icon("languages", "size-3") + " " + esc(S.auto) + "</span></p>" : "") +
      // a committee deck that is also a web presentation: "Present on the web" — since round 50 a secondary button, the
      // fixed-copy note its title and its description (the page's one #lib-present-note — documents.njk: no longer a line in
      // every card)
      (d.wd ? '<div class="lib-web">' +
        '<a class="btn-secondary btn-sm lib-web-btn" href="' + esc(kit.href(CFG.present)) + "?present=" + encodeURIComponent(d.wd) + '" title="' + esc(S.presentNote) + '" aria-describedby="lib-present-note">' + icon("presentation", "size-4") + " " + esc(S.presentWeb) +
        '<span class="sr-only">: ' + esc(t) + "</span></a></div>" : "") +
      '<div class="lib-actions">' + actions + "</div></div></article>";
  }

  function renderPills() {
    var html = "";
    function pill(key, label) {
      return '<button type="button" class="lib-pill" data-rm="' + esc(key) + '" aria-label="' + esc(kit.fill(S.removeFilter, { label: label })) + '">' + esc(label) + icon("x", "size-3.5") + "</button>";
    }
    if (state.q.trim()) html += pill("q", "“" + state.q.trim() + "”");
    if (state.col) html += pill("col", S.collection + ": " + COLS[state.col].label);
    if (state.nw) html += pill("nw", S.onlyNew);
    // (each in the page's words — its chip's, or the page's own for a value with no document today: never a raw key)
    FACETS.forEach(function (f) { state[f].forEach(function (v) { html += pill(f + ":" + v, word(f, v) || v); }); });
    if (html) html += '<button type="button" class="btn-ghost btn-sm" data-lib-reset>' + esc(clearAllBtn ? clearAllBtn.textContent.trim() : "×") + "</button>";
    activeEl.innerHTML = html;
    activeEl.hidden = !html;
  }

  function renderStatus() {
    var n = list.length;
    var txt = filtered()
      ? (n === 1 ? S.countMatchOne : kit.fill(S.countMatch, { n: num(n) }))
      : (n === 1 ? S.countOne : kit.fill(S.countAll, { n: num(n) }));
    if (statusEl.textContent !== txt) statusEl.textContent = txt;
    var s = Math.min(shown, n);
    shownEl.textContent = kit.fill(S.countShown, { shown: num(s), n: num(n) });
    moreWrap.hidden = n <= shown;
    // the phones' "Show 12 documents" at the end of the filters: the list's own count
    var dEl = doneBtn && doneBtn.querySelector("[data-done]");
    if (dEl) dEl.textContent = !n ? S.showNone : n === 1 ? S.showOne : kit.fill(S.showN, { n: num(n) });
  }

  function renderEmpty() {
    var none = !list.length;
    emptyEl.hidden = !none;
    results.hidden = none;
    if (!none) return;
    var tEl = emptyEl.querySelector("[data-empty-title]"), xEl = emptyEl.querySelector("[data-empty-text]");
    var onlyCol = state.col && !state.q.trim() && !state.nw && !FACETS.some(function (f) { return state[f].size; });
    var reports = onlyCol && state.col === "reports";
    // …or one type alone that has no document at all today (no chip: the guides' /documents/?cat=forms while no
    // sign-up form is open) — "not yet" too, under the type's own name
    var only = !state.col && !state.q.trim() && !state.nw && state.cat.size === 1 && FACETS.every(function (f) { return f === "cat" || !state[f].size; })
      ? Array.from(state.cat)[0] : "";
    var onlyType = only && !hasChip("cat", only) ? only : "";
    // (a committee type — reports, notes, slides, workshops, flyers, forms — comes from the committee's Drive)
    var drive = reports || (onlyType && DRIVE_TYPES.indexOf(onlyType) !== -1);
    // An empty collection is "not yet", not "no match": show its own icon and color.
    var iconEl = emptyEl.querySelector("[data-empty-icon]"), col = onlyCol ? COLS[state.col] : null;
    if (iconEl) {
      iconEl.innerHTML = icon(col && col.icon ? col.icon : onlyType ? (CFG.catIcons && CFG.catIcons[onlyType]) || "file-text" : "search-x", "size-6");
      var tone = col ? col.tone : drive ? "vine" : "";
      if (tone) iconEl.setAttribute("data-tone", tone); else iconEl.removeAttribute("data-tone");
    }
    if (onlyCol || onlyType) {
      tEl.textContent = kit.fill(S.colEmptyTitle, { name: onlyCol ? COLS[state.col].label : word("cat", onlyType) });
      xEl.textContent = reports ? S.colEmptyReports : drive ? S.typeEmptyDrive : S.colEmptyText;
    } else {
      tEl.textContent = S.noneTitle;
      xEl.textContent = S.noneText;
    }
    // Committee reports (and the committee's other types) come from the committee's Drive: point to the members'
    // how-to (#how-docs, below the list — it opens: the click handler above), how a file gets here.
    var docsLink = emptyEl.querySelector("[data-lib-docs]");
    if (drive && !docsLink && $("how-docs")) {
      docsLink = document.createElement("a");
      docsLink.className = "btn-ghost btn-sm";
      docsLink.setAttribute("data-lib-docs", "");
      docsLink.href = "#how-docs";
      docsLink.innerHTML = icon("folder-open", "size-4") + " " + esc(S.howDocs);
      emptyEl.querySelector(".flex").appendChild(docsLink);
    }
    if (docsLink) docsLink.hidden = !drive;
    if (siteSearch) siteSearch.hidden = drive;
  }

  function update(fromLoad, late) {
    if (!docs) { renderControls(); return; }
    var counts = compute();
    if (!late) shown = CFG.pageSize;
    // First paint with default state: the server already rendered exactly these cards (fromLoad: the page's own list).
    var keepSsr = fromLoad && !hydrated && !filtered() && effectiveSort() === "new" && results.querySelectorAll(".lib-card").length === Math.min(CFG.pageSize, list.length);
    hydrated = true;
    if (!keepSsr) results.innerHTML = list.slice(0, shown).map(renderCard).join("");
    // (late: drawn again under a visitor who is reading — the cards do not fade in, and keepPlace measures them at rest)
    if (late) [].forEach.call(results.children, function (c) { c.classList.remove("is-fresh"); });
    chips.forEach(function (c) {
      var f = c.getAttribute("data-f"), v = c.getAttribute("data-v"), n = counts[f][v] || 0;
      var el = c.querySelector("[data-n]");
      if (el) el.textContent = num(n);
      c.toggleAttribute("data-zero", !n);
    });
    if (newChip) {
      var nEl = newChip.querySelector("[data-n]");
      if (nEl) nEl.textContent = num(counts.nw);
      newChip.toggleAttribute("data-zero", !counts.nw);
    }
    // (since round 50) the quick collections' numbers: what each would show now (compute: counts.col) — with no search
    // and no filter the whole list's, as the page was built; a tile with nothing for it dimmed (data-zero), still a button
    colBtns.forEach(function (b) {
      var c = COLS[b.getAttribute("data-col")], n = c ? counts.col[c.code] || 0 : 0;
      var el = b.querySelector(".lib-col-n");
      if (el && el.textContent !== num(n)) el.textContent = num(n);
      b.toggleAttribute("data-zero", !n);
    });
    partialEl.hidden = !partial;
    renderStatus();
    renderEmpty();
    renderControls();
    writeUrl();
  }

  function renderControls() {
    clearBtn.hidden = !input.value;
    if (kbd) kbd.hidden = !!input.value;
    chips.forEach(function (c) { c.setAttribute("aria-pressed", String(state[c.getAttribute("data-f")].has(c.getAttribute("data-v")))); });
    if (newChip) newChip.setAttribute("aria-pressed", String(state.nw));
    colBtns.forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-col") === state.col)); });
    viewBtns.forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-view") === state.view)); });
    results.setAttribute("data-view", state.view);
    if (relOpt) relOpt.hidden = !state.q.trim();
    if (sortSel) sortSel.value = effectiveSort();
    var nActive = FACETS.reduce(function (a, f) { return a + state[f].size; }, 0) + (state.nw ? 1 : 0);
    if (facetsN) { facetsN.textContent = nActive; facetsN.hidden = !nActive; }
    if (clearAllBtn) clearAllBtn.hidden = !filtered();
    // A filter group with no chip left to show (every value at 0 under the other filters, none of them chosen) hides
    // with its heading — "Only new" whenever the list holds no new document — instead of a bare title over nothing.
    facetGroups.forEach(function (g) { g.hidden = !g.querySelector('.lib-chip:not([data-zero]), .lib-chip[aria-pressed="true"]'); });
    if (docs) renderPills();
  }

  function reset() {
    state.q = ""; input.value = ""; state.col = ""; state.sort = ""; state.nw = false;
    FACETS.forEach(function (f) { state[f].clear(); });
    update();
  }

  function reducedMotion() {
    return window.GV && window.GV.reducedMotion ? window.GV.reducedMotion() : window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }
  // `now`: a jump on arrival (an old #lib-all / #doc-list / #docs-* link from another page) — at once, as every other
  // arrival on the site lands (app.js: arrival jumps never animate; round 50's acceptance: it glided for 0.4–0.8 s, from
  // ~0.8 s after the page opened); a click on this page (a filter, "Show N documents", a link here) still glides
  function revealResults(now) {
    var h = $("lib-results-h");
    if (!h) return;
    var top = h.getBoundingClientRect().top;
    if (top > window.innerHeight * 0.7 || top < 0) h.scrollIntoView({ behavior: now || reducedMotion() ? "auto" : "smooth", block: "start" });
  }

  /* ---------- events ---------- */
  var onType = kit.debounce(function () { state.q = input.value; if (state.sort === "rel" && !state.q.trim()) state.sort = ""; update(); }, 150);
  input.addEventListener("input", function () { clearBtn.hidden = !input.value; if (kbd) kbd.hidden = !!input.value; onType(); });
  input.addEventListener("keydown", function (e) { if (e.key === "Escape" && input.value) { e.preventDefault(); input.value = ""; state.q = ""; update(); } });
  form.addEventListener("submit", function (e) {
    e.preventDefault();
    state.q = input.value;
    update();
    if (window.matchMedia("(pointer: coarse)").matches) input.blur();
    revealResults();
  });
  clearBtn.addEventListener("click", function () { input.value = ""; state.q = ""; if (state.sort === "rel") state.sort = ""; update(); input.focus(); });

  chips.forEach(function (c) {
    c.addEventListener("click", function () {
      var set = state[c.getAttribute("data-f")], v = c.getAttribute("data-v");
      if (set.has(v)) set.delete(v); else set.add(v);
      update();
    });
  });
  if (newChip) newChip.addEventListener("click", function () { state.nw = !state.nw; update(); });
  colBtns.forEach(function (b) {
    b.addEventListener("click", function () {
      var k = b.getAttribute("data-col");
      state.col = state.col === k ? "" : k;
      update();
      if (state.col) revealResults();
    });
  });
  if (sortSel) sortSel.addEventListener("change", function () { state.sort = sortSel.value; update(); });
  viewBtns.forEach(function (b) {
    b.addEventListener("click", function () {
      state.view = b.getAttribute("data-view");
      try { localStorage.setItem("lib-view", state.view); } catch (e) {}
      renderControls();
      writeUrl();
    });
  });
  if (facetsToggle) facetsToggle.addEventListener("click", function () {
    var open = facetsEl.classList.toggle("hidden") === false;
    facetsToggle.setAttribute("aria-expanded", String(open));
  });
  // Phones and tablets: the filters fold above the list, so after the chips (a long panel: six groups) its last button,
  // "Show 12 documents", folds them and brings the list into view, the keyboard's place on its heading.
  if (doneBtn && facetsEl) doneBtn.addEventListener("click", function () {
    facetsEl.classList.add("hidden");
    if (facetsToggle) facetsToggle.setAttribute("aria-expanded", "false");
    var h = $("lib-results-h");
    if (!h) return;
    h.scrollIntoView({ block: "start", behavior: reducedMotion() ? "auto" : "smooth" });
    focusAt(h);
  });
  moreBtn.addEventListener("click", function () {
    if (!docs) return;
    var before = shown, had = results.children.length;
    shown += CFG.pageSize;
    results.insertAdjacentHTML("beforeend", list.slice(before, shown).map(renderCard).join(""));
    renderStatus();
    announce(shownEl.textContent);
    // Keyboard focus goes on to the first new document — on the last batch too, where "Load more" hides
    // itself and the focus would otherwise drop to the top of the page.
    var first = results.children[had], link = first && first.querySelector(".lib-title a");
    if (link) link.focus();
  });
  document.addEventListener("click", function (e) {
    var rm = e.target.closest("[data-rm]"), rs = e.target.closest("[data-lib-reset]");
    // (the pressed "Clear all" hides itself: keep keyboard focus in the search box, not on <body>)
    if (rs || (e.target.closest("#lib-clear-all"))) { e.preventDefault(); reset(); input.focus({ preventScroll: true }); return; }
    if (!rm) return;
    var k = rm.getAttribute("data-rm");
    if (k === "q") { state.q = ""; input.value = ""; if (state.sort === "rel") state.sort = ""; }
    else if (k === "col") state.col = "";
    else if (k === "nw") state.nw = false;
    else { var i = k.indexOf(":"); state[k.slice(0, i)].delete(k.slice(i + 1)); }
    update();
    input.focus({ preventScroll: true });
  });
  // A link to this same page with a query (the hero card's "All in Flyers": ?cat=flyer; the hero's "Committee files":
  // ?src=neta, its #lib-all left aside — that list exists only without JavaScript) applies its filters here, in
  // place — no reload, the list brought into view and the keyboard's place on its heading (Tab goes on to the list, not
  // back to the top of the page); the address then says them (writeUrl).
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[href]");
    if (!a || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || a.target || a.hasAttribute("download")) return;
    if (a.origin !== location.origin || a.pathname !== location.pathname || !a.search) return;
    e.preventDefault();
    var view = state.view;
    readUrl(a.search);
    state.view = view;
    input.value = state.q;
    update();
    revealResults();
    focusAt($("lib-results-h"));
  });
  $("lib-retry").addEventListener("click", load);
  if ($("lib-older-retry")) $("lib-older-retry").addEventListener("click", load);
  kit.slashFocus(input);
  // The state the address says: its ?query and an old anchor (→ true when it had one: the list is to be shown)
  function fromAddress() {
    readUrl();
    var old = legacyHash();
    input.value = state.q;
    return old;
  }
  /* The address changes while the page is open: Back and Forward — and an old anchor typed or followed here
     (/documents/#docs-flyers in the tab that shows /documents/: the browser only moves to the anchor, a history entry of
     its own) does what it does on arrival: the Type filter, the list in view, the address in the query form. Back is
     the state before. (The browser tells of such a move with popstate, then hashchange — by then the anchor has been
     read and taken out; one that only sends hashchange gets the same.) */
  function readdress() {
    var old = fromAddress();
    update();
    if (old) { writeUrl(); revealResults(); }
  }
  window.addEventListener("popstate", readdress);
  window.addEventListener("hashchange", function () { if (oldAnchor(hashId())) readdress(); });

  /* ---------- start ---------- */
  var fromHash = fromAddress();
  renderControls();
  load();
  // an old #docs-<category> / #doc-list: the list in view (once the filters are set); #how-docs: the how-to, open — and
  // again once the list is in (load, above), unless the visitor scrolls, taps or types first
  if (fromHash) { writeUrl(); revealResults(true); }
  else if (openTarget(hashId())) {
    arrivedAt = hashId();
    var movedOn = function () { arrivedAt = ""; };
    ["wheel", "touchmove", "keydown", "pointerdown"].forEach(function (t) { window.addEventListener(t, movedOn, { once: true, passive: true }); });
  }
})();
