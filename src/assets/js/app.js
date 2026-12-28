/* NETA 65 Grapevine / La Viña — shared client script (loaded on every page).
   Registers Alpine components before Alpine starts (this file is loaded first). */
(function () {
  "use strict";
  var LANG = (window.SITE && window.SITE.lang) || document.documentElement.lang || "en";
  var LOCALE = LANG === "es" ? "es-US" : "en-US";
  var TZ = (window.SITE && window.SITE.tz) || "America/Chicago";

  /* ---------------- tiny utilities (window.GV) ---------------- */
  var GV = (window.GV = window.GV || {});
  GV.lang = LANG;
  GV.base = (window.SITE && window.SITE.base) || "/";
  GV.url = function (p) { return GV.base.replace(/\/$/, "") + (p.charAt(0) === "/" ? p : "/" + p); };
  GV.t = function (en, es) { return LANG === "es" ? es : en; };

  /* Smooth scrolling (html.scroll-smooth) from the visitor's first tap, click or key on (since round 50) — never while
     the page opens: a link from another page to a #part of this one jumped there as an animation from the top (up to
     11,000px in 1.5–2 s on /events/), and so did a page's own reveal of that part as it starts (committee.js). A jump
     within the page (a chip of "On this page", "Back to top") comes after a tap or a key, so it is smooth; reduced motion
     turns it off (main.css). The listeners go once the class is on. */
  (function () {
    var root = document.documentElement, evs = ["pointerdown", "keydown"], done = false;
    function on() {
      if (done) return;
      done = true;
      root.classList.add("scroll-smooth");
      if (document.removeEventListener) evs.forEach(function (t) { document.removeEventListener(t, on, true); });
    }
    evs.forEach(function (t) { document.addEventListener(t, on, true); });
  })();

  /* Chip rows (chip-row / chip-row-nowrap, main.css) that scroll sideways: once scrolled, the
     left edge fades too (.is-scrolled), so a chip cut at the left never looks like a hard edge.
     (Element scroll events don't bubble — listen in the capture phase.) */
  document.addEventListener("scroll", function (e) {
    var t = e.target;
    if (!t || !t.classList || !(t.classList.contains("chip-row") || t.classList.contains("chip-row-nowrap"))) return;
    t.classList.toggle("is-scrolled", t.scrollLeft > 4);
  }, { capture: true, passive: true });

  /* (A mouse reaches the chips such a row hides from 640 to 1023px by the row's own thin scrollbar — main.css, since
     round 50 — Shift + wheel or Tab. The vertical wheel stays the page's: turning it sideways over a row, as round 50
     first did, held the page still under the pointer until the row reached its end.) */

  /* The scrollbar's room while an overlay locks the page (since round 50; main.css .gv-sbw): the menu drawer (below), a
     flyer's preview (committee.js), the photo lightbox (GLightbox) and every modal dialog (main.css
     :root:has(dialog:modal)) hide the page's scrollbar with overflow hidden on <html>, and with a classic 15–17px one
     (Windows) the page and the header's buttons jumped sideways. Its width is measured while the page is NOT locked (as
     it opens, on a resize, as a finger, a mouse button, Enter or Space goes down — before what opens an overlay; not on
     every key, which would make the browser lay the page out at each letter typed); when <html> turns
     hidden — its style or class changes, or a dialog opens: the observers below, before the next paint — that width
     goes back as padding (--gv-sbw). 0 where scrollbars overlay the page (phones, macOS, the test browsers): nothing. */
  (function () {
    var root = document.documentElement, width = 0, locked = false;
    function measure() { if (!locked) width = Math.max(0, window.innerWidth - root.clientWidth); }
    function check() {
      var now = getComputedStyle(root).overflowY === "hidden";
      if (now === locked) return;
      locked = now;
      if (now && width > 0) { root.style.setProperty("--gv-sbw", width + "px"); root.classList.add("gv-sbw"); }
      else if (!now) { root.classList.remove("gv-sbw"); root.style.removeProperty("--gv-sbw"); }
    }
    if (!window.MutationObserver || !window.getComputedStyle) return;
    new MutationObserver(check).observe(root, { attributes: true, attributeFilter: ["style", "class"] });
    function watchDialogs() { new MutationObserver(check).observe(document.body, { subtree: true, attributes: true, attributeFilter: ["open"] }); }
    if (document.body) watchDialogs(); else document.addEventListener("DOMContentLoaded", watchDialogs);
    window.addEventListener("load", measure);
    window.addEventListener("resize", measure, { passive: true });
    document.addEventListener("pointerdown", measure, { capture: true, passive: true });
    document.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") measure(); }, { capture: true, passive: true });
    if (document.readyState !== "loading") measure(); else document.addEventListener("DOMContentLoaded", measure);
  })();

  /* …and keyboard focus in a row that scrolls sideways — a chip row, the committee pages' sub-nav
     (committee.css .cm-subnav-scroll) — is never left under the row's faded edges: the browser scrolls a focused
     chip only until it is inside the row, under the fade or out of sight behind it (0 of 131px of "Committee" on
     /events/ at 853px). Only the row's own scroll position changes, to a place its snapping keeps: a chip row puts
     the chip's start where its left fade ends (its scroll-padding, main.css), the sub-nav puts the tab in its
     middle (as centerSubnav, below, centres the current one). A chip wider than the row's clear middle starts there.
     (The Tracker's tabs: the same place as expenses.js revealTab.)
     Only focus reached with the keyboard (:focus-visible): a click or a tap focuses the chip as the button goes
     down, so a row moved then would take the click itself — the chip would not toggle, the link would not open.
     (A browser without :focus-visible: the last input decides — a key, or a mouse button / a finger going down.) */
  var lastByPointer = false;
  document.addEventListener("keydown", function () { lastByPointer = false; }, true);
  document.addEventListener("mousedown", function () { lastByPointer = true; }, true);
  document.addEventListener("touchstart", function () { lastByPointer = true; }, { capture: true, passive: true });
  document.addEventListener("focusin", function (e) {
    var el = e.target, row = el && el.closest && el.closest(".chip-row, .chip-row-nowrap, .cm-subnav-scroll");
    if (!row || row === el || row.scrollWidth <= row.clientWidth + 1) return;
    var byKeys;
    try { byKeys = el.matches(":focus-visible"); } catch (_) { byKeys = !lastByPointer; }
    if (!byKeys) return;                                               // (a click or a tap: the row stays put)
    var cs = getComputedStyle(row);
    if (cs.overflowX === "visible") return;                           // (a chip row that wraps: from 1024px)
    var item = el;
    while (item.parentElement !== row) item = item.parentElement;
    var nav = row.classList.contains("cm-subnav-scroll");
    // the fades: a chip row's as wide as its padding-right (2rem; 1rem at 150 % text below 360px), the left one
    // once scrolled (.is-scrolled); the sub-nav's 2.5rem, at most a tenth of the row and never wider than what is hidden
    // on that side (committee.css --fade; subnavEdges, below)
    var r = row.getBoundingClientRect(), c = item.getBoundingClientRect(), w = row.clientWidth;
    var fade = nav ? Math.min(2.5 * (parseFloat(getComputedStyle(document.documentElement).fontSize) || 16), w / 10) : parseFloat(cs.paddingRight) || 0;
    var lead = parseFloat(cs.scrollPaddingLeft);
    var from = c.left - r.left - row.clientLeft, to = c.right - r.left - row.clientLeft;
    var x = row.scrollLeft, max = row.scrollWidth - w;
    var fadeL = nav ? Math.min(fade, x) : x > 4 ? fade : 0, fadeR = nav ? Math.min(fade, max - x) : fade;
    if (from >= fadeL - 1 && to <= w - fadeR + 1) return;            // clear of both fades already
    // (a sub-nav tab a little wider than the clear middle — "Títulos escondidos" at 150 % text on a 320px phone — has
    // its padding under the two narrow fades, its words between them: the middle again, a snap point. Round 41 started
    // such a tab at the left fade, when the fades were 2.5rem wide everywhere: its end lay under the other one)
    x += nav ? (from + to - w) / 2 : from - (lead >= 0 ? lead : fade);
    x = Math.round(Math.max(0, Math.min(x, max)));
    if (row.scrollTo) row.scrollTo({ left: x, behavior: "instant" }); else row.scrollLeft = x;
  });

  /* ---------------- the committee sub-nav: show "you are here" ----------------
     The pill bar under the hero (eleventy/filters/committee.js committeeNav: Meetings · Events · Documents · Photos ·
     Bulletin · Games · Tracker) is on the six committee pages and the Games hub (/games/, which loads no committee.js:
     its part is here since round 40, run by enhance() on a page that has the bar) — and, since round 43, on every
     game's own page with the games' bar under it (gamesNav: two rows, each its own scroller — this runs for each). On
     phones a row scrolls sideways and the current tab (on a game's page, the committee row's Games: the section) can
     start off-screen. Center it inside the bar, so a neighbour shows on each side (the first and
     last tabs: the bar's own start / end). Only the bar's own scroll position changes (scrollIntoView would also move
     the page), at once ("instant": never the page's smooth scrolling) and with the bar's snapping off while it moves
     (a snap could carry it to the edge again). The tabs' widths change when the web font arrives and when the window
     turns, so it is done again then — and when the page comes back from the browser's back/forward cache — until the
     visitor scrolls the bar themselves. */
  function centerSubnavs() {
    var rows = document.querySelectorAll(".cm-subnav-scroll");
    for (var i = 0; i < rows.length; i++) centerSubnav(rows[i]);
  }
  function centerSubnav(nav) {
    var cur = nav.querySelector(".is-current, .is-section");
    var touched = false;
    function center() {
      if (touched || !cur || nav.scrollWidth <= nav.clientWidth + 1) return;
      var n = nav.getBoundingClientRect(), c = cur.getBoundingClientRect();
      var x = nav.scrollLeft + (c.left - n.left - nav.clientLeft) - (nav.clientWidth - c.width) / 2;
      x = Math.round(Math.max(0, Math.min(x, nav.scrollWidth - nav.clientWidth)));
      var snap = nav.style.scrollSnapType;
      nav.style.scrollSnapType = "none";
      if (nav.scrollTo) nav.scrollTo({ left: x, behavior: "instant" }); else nav.scrollLeft = x;
      nav.style.scrollSnapType = snap;
    }
    ["pointerdown", "wheel", "keydown"].forEach(function (ev) {
      nav.addEventListener(ev, function () { touched = true; }, { passive: true });
    });
    center();
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(center);
    window.addEventListener("resize", center);
    window.addEventListener("pageshow", center);
    subnavEdges(nav);
  }
  /* The bar fades out on the side(s) that still have tabs to scroll to (committee.css .cm-subnav-scroll), over no more
     than what is hidden there (--off-l, --off-r): a bar that misses one line by a few pixels keeps its last tab clear */
  function subnavEdges(nav) {
    function mark() {
      var off = Math.max(0, nav.scrollLeft), rest = Math.max(0, nav.scrollWidth - nav.clientWidth - off);
      nav.classList.toggle("is-overflow", nav.scrollWidth > nav.clientWidth + 1);
      nav.classList.toggle("at-start", off <= 1);
      nav.classList.toggle("at-end", rest <= 1);
      nav.style.setProperty("--off-l", off + "px");
      nav.style.setProperty("--off-r", rest + "px");
    }
    mark();
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(mark);   // (the site's font is a few pixels wider or narrower)
    nav.addEventListener("scroll", mark, { passive: true });
    window.addEventListener("resize", mark);
  }

  /* One shared, visually hidden live region: status messages (e.g. "Copied") are read out by
     screen readers even when a button's own label does not change (WCAG 4.1.3). */
  var liveEl = null, liveTimer = 0;
  function liveRegion() {
    if (liveEl || !document.body) return liveEl;
    liveEl = document.createElement("div");
    liveEl.className = "sr-only";
    liveEl.setAttribute("role", "status");
    liveEl.setAttribute("aria-live", "polite");
    liveEl.setAttribute("data-gv-live", "");
    document.body.appendChild(liveEl);
    return liveEl;
  }
  GV.announce = function (msg) {
    var el = liveRegion(); if (!el) return;
    el.textContent = "";                       // clear first so the same message is read again
    clearTimeout(liveTimer);
    liveTimer = setTimeout(function () { el.textContent = msg; }, 60);
  };

  // With a button: it shows "Copied!" for a moment and screen readers hear the same through the
  // live region. Without one, the caller gives its own feedback (library.js announces itself).
  // The button keeps its width meanwhile (a min-width, cleared with the label): "Copied!" is
  // shorter than most labels, and a button that shrank would let its neighbours move — a bulletin
  // post's Share would slide, or jump up beside it, right under the pointer that just clicked.
  GV.copy = function (text, btn) {
    var done = function () {
      if (!btn) return;
      GV.announce(GV.t("Copied to clipboard", "Copiado al portapapeles"));
      var prev = btn.getAttribute("data-label") || btn.innerHTML;
      btn.setAttribute("data-label", prev);
      // (a second click while it says "Copied!" keeps the first width, the label's own)
      var w = btn.style.minWidth ? 0 : btn.getBoundingClientRect().width;
      if (w) btn.style.minWidth = w + "px";
      btn.innerHTML = GV.t("Copied!", "¡Copiado!");
      btn.classList.add("is-active");
      setTimeout(function () { btn.innerHTML = prev; btn.style.minWidth = ""; btn.classList.remove("is-active"); }, 1600);
    };
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text).then(done, fallback);
    fallback();
    function fallback() {
      var back = document.activeElement; // select() moves focus to the helper; give it back after
      var ta = document.createElement("textarea");
      ta.value = text; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select();
      try { if (document.execCommand("copy") !== false) done(); } catch (e) {}
      document.body.removeChild(ta);
      if (back && back !== document.body && back.focus) back.focus({ preventScroll: true });
    }
  };

  /* The share sheet (Web Share) — or, without one, the title, the text and the link copied ("Copied!"). The spec lets a
     share target ignore `title`, and many do (iOS Messages, WhatsApp: the message is the text and the link), so the
     title goes at the start of the text too: an episode, a video or a story still arrives named ("Hot Topic:
     Sponsorship" + the link; "A Sense of Belonging\n— Grapevine, October 2026" + the link) — not when the text
     already starts with it. */
  GV.share = function (data, btn) {
    if (navigator.share) {
      var title = String(data.title || "").trim(), text = String(data.text || "").trim(), sent = Object.assign({}, data);
      if (title && text.indexOf(title) !== 0) sent.text = title + (text ? "\n" + text : "");
      return navigator.share(sent).catch(function () {});
    }
    GV.copy((data.title ? data.title + "\n" : "") + (data.text ? data.text + "\n" : "") + (data.url || location.href), btn);
  };

  /* Intl's Spanish "7:00 p.m." → "7:00 p. m.", the one spelling the whole site uses (the build
     twin is esMeridiem in eleventy.config.js). Both spaces are no-break spaces, so a narrow card
     never wraps "1:03 a." / "m.". No-op on English pages. */
  GV.esMeridiem = function (s) {
    s = s == null ? "" : String(s);
    return LANG === "es" ? s.replace(/\b([ap])\.\s?m\./g, "$1.\u00a0m.").replace(/(\d) (?=[ap]\.\u00a0m\.)/g, "$1\u00a0") : s;
  };

  /* Intl formatters, one per (kind, locale, options): building one is slow (milliseconds on a slow phone), and a
     list of hundreds of dates — the Tracker's Requests, a search's results — would build one per date. An option
     left undefined (timeZone: undefined = the device's own zone) is a key of its own. */
  var FORMATTERS = {};
  function formatter(kind, locale, opts) {
    opts = opts || {};
    var key = kind + "|" + locale + "|" + Object.keys(opts).sort().map(function (k) { return k + "=" + String(opts[k]); }).join("&");
    return FORMATTERS[key] || (FORMATTERS[key] = new Intl[kind](locale, opts));
  }

  GV.fmtDate = function (d, opts) {
    try { return GV.esMeridiem(formatter("DateTimeFormat", LOCALE, Object.assign({ timeZone: TZ }, opts || {})).format(new Date(d))); } catch (e) { return ""; }
  };

  /* "3 days ago", "in 2 hours" — or, in a browser without Intl.RelativeTimeFormat (iOS 13 and older), the plain
     date ("Oct 3, 2026"): never an error, which would stop the rest of the page's script with it (the copy and
     share buttons among it). "" for something that is not a date. */
  GV.relative = function (d) {
    var t = new Date(d).getTime();
    if (isNaN(t)) return "";
    var rtf = null;
    try { rtf = formatter("RelativeTimeFormat", LOCALE, { numeric: "auto" }); } catch (e) { rtf = null; }
    if (!rtf) return GV.fmtDate(t, { month: "short", day: "numeric", year: "numeric" });
    var diff = (t - Date.now()) / 1000, abs = Math.abs(diff);
    var units = [["year", 31536000], ["month", 2592000], ["week", 604800], ["day", 86400], ["hour", 3600], ["minute", 60]];
    try {
      for (var i = 0; i < units.length; i++) if (abs >= units[i][1] || units[i][0] === "minute") return rtf.format(Math.round(diff / units[i][1]), units[i][0]);
    } catch (e) { return GV.fmtDate(t, { month: "short", day: "numeric", year: "numeric" }); }
    return "";
  };

  /* ---------------- calendar files (.ics, RFC 5545) ----------------
     The one .ics writer for the browser. GV.ics({title, description, location, url, start, end,
     allDay, uid, filename}) downloads a single event. start/end: Date or ISO string; with allDay,
     "YYYY-MM-DD" (end = last day, inclusive). GV.icsText(ev) returns the file text. */
  // TEXT escaping: CRLF/CR → LF first, then \ ; , and newlines.
  GV.icsEsc = function (s) {
    return String(s == null ? "" : s).replace(/\r\n?/g, "\n").replace(/\\/g, "\\\\").replace(/;/g, "\\;").replace(/,/g, "\\,").replace(/\n/g, "\\n");
  };
  // Content lines longer than 75 octets are folded (CRLF + one space), never inside a UTF-8 character.
  GV.icsFold = function (line) {
    var enc = window.TextEncoder ? new TextEncoder() : null;
    var bytes = function (s) { return enc ? enc.encode(s).length : unescape(encodeURIComponent(s)).length; };
    if (bytes(line) <= 75) return line;
    var out = [], cur = "", n = 0, limit = 75;
    Array.from(line).forEach(function (ch) {
      var b = bytes(ch);
      if (n + b > limit) { out.push(cur); cur = ""; n = 0; limit = 74; } // continuation lines start with a space
      cur += ch; n += b;
    });
    if (cur) out.push(cur);
    return out.join("\r\n ");
  };
  // The same UID as the calendar feed (/events.ics) gives the event, and a SEQUENCE that is higher in every newer
  // file — GVTime.icsSequence: the minutes since 2026 when the file is made (the feed counts the same way) — so
  // adding an event again after its time or place changed moves it (a calendar app keeps the version whose
  // SEQUENCE is highest). ev.tentative → STATUS:TENTATIVE (details not final yet), else CONFIRMED. One reminder
  // (GVTime.icsAlarm, the build's own: an hour before; 9 AM the day before an all-day event or story deadline),
  // with the title only — never the description's meeting link or passcode; none without central-time.js.
  // ev.cancelled (since round 37, a cancelled event's icsData — committee.js shapeEvent): STATUS:CANCELLED, free time,
  // no reminder, as the build's calendar files write it (buildIcs).
  GV.icsText = function (ev) {
    function stamp(d) { return new Date(d).toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, ""); }
    function day(d) { return (typeof d === "string" ? d : new Date(d).toISOString()).slice(0, 10); }
    function ymd(d) { return day(d).replace(/-/g, ""); }
    function nextDay(d) { var t = new Date(day(d) + "T12:00:00Z"); t.setUTCDate(t.getUTCDate() + 1); return t.toISOString().slice(0, 10); }
    var now = Date.now(), T = window.GVTime;
    var seq = T ? T.icsSequence(now) : Math.max(0, Math.floor((now - Date.UTC(2026, 0, 1)) / 60000));
    var L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//NETA 65 Grapevine La Vina Committee//Event//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "BEGIN:VEVENT",
      "UID:" + String(ev.uid || stamp(ev.start) + "@neta65-gvlv").replace(/[\r\n]/g, ""), "DTSTAMP:" + stamp(now), "SEQUENCE:" + seq];
    if (ev.allDay) L.push("DTSTART;VALUE=DATE:" + ymd(ev.start), "DTEND;VALUE=DATE:" + ymd(nextDay(ev.end || ev.start)), "TRANSP:TRANSPARENT");
    else L.push("DTSTART:" + stamp(ev.start), "DTEND:" + stamp(ev.end || ev.start));
    if (ev.cancelled && !ev.allDay) L.push("TRANSP:TRANSPARENT");
    L.push("SUMMARY:" + GV.icsEsc(ev.title));
    if (ev.description) L.push("DESCRIPTION:" + GV.icsEsc(ev.description));
    if (ev.location) L.push("LOCATION:" + GV.icsEsc(ev.location));
    if (ev.url) L.push("URL:" + String(ev.url).replace(/[\s]/g, ""));
    L.push("STATUS:" + (ev.cancelled ? "CANCELLED" : ev.tentative ? "TENTATIVE" : "CONFIRMED"));
    if (T && T.icsAlarm && !ev.cancelled) L.push.apply(L, T.icsAlarm(ev.title, !!ev.allDay));
    L.push("END:VEVENT", "END:VCALENDAR");
    return L.map(GV.icsFold).join("\r\n") + "\r\n";
  };
  GV.ics = function (ev) {
    var blob = new Blob([GV.icsText(ev)], { type: "text/calendar;charset=utf-8" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = (ev.filename || "event") + ".ics";
    document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 800);
  };

  /* Next occurrence of an "nth weekday of month" meeting, in Central time (window.SITE.tz).
     Same rule and the same code as the build (src/_data/meeting.js: central-time.js ruleDate, window.GVTime
     here): a month without a 5th <weekday> is skipped, a missing end means one hour, an overnight end
     ("22:00"–"01:00") is the next morning (GVTime.overnight — the meeting counts until then), the offset comes from the
     wall clock Intl gives (no "shortOffset", which iOS 15.3 and older lack — and no guessed −6 hours: the
     summer meeting stays at 7 PM) and is checked again on the day the clocks change. The search starts one
     month back so an evening meeting on the last day of a month (already the next month in UTC) is still found
     while it is in progress. Without GVTime (its script did not load): null — the page keeps the build's date. */
  GV.nextMeeting = function (rule) {
    // rule: {weekday:3, n:3, start:"19:00", end:"20:00", skip:["2026-12-16"]}  (n: 1-5, or -1 = last)
    var T = window.GVTime;
    if (!T || !rule) return null;
    var now = Date.now(), p = T.zoneParts(now, TZ);
    if (!p) return null;
    for (var i = -1; i < 15; i++) {
      var d = T.ruleDate(p.y, p.mo + i, rule, TZ);
      if (d && d.end > now) return { start: new Date(d.start), end: new Date(d.end), ymd: d.ymd };
    }
    return null;
  };

  /* "Next committee meeting" lines on pages without the countdown (/gvr/, /about/, /orientation/; since round 39 /bulletin/
     and every event and series page): the build writes the next
     meeting of its day; once that one is over this rolls the line on to the next date (GV.nextMeeting) — also
     in a copy saved for offline use. Runs when the page is ready, every minute and when it is shown again.
       <span data-gv-meeting='{"weekday":3,"n":3,"start":"19:00","end":"20:00","skip":[]}' data-at="<start ISO>"
             data-tpl="Next meeting: {date} at {time}" data-date="long">…</span>
     {date}: data-date "long" (Wednesday, October 21, 2026), "medium" (October 21, 2026), "short" (Oct 21, 2026) —
     fmtDate's styles — or "weekday" (Wednesday, October 21: committee.js whenLabel's, no year; since round 39 the
     event pages' line); {time}: 7:00 PM CDT; {timerange}: 7:00 – 8:00 PM CDT (the build's clockRange; since round 39
     /bulletin/'s line). A <time> element gets the new datetime too. In Spanish a weekday that opens the line ("{date}":
     a line of its own) gets a capital, as fmtDate writes it ("Miércoles, 21 de octubre…"); one inside a sentence
     ("Próxima reunión: {date} a las {time}") stays lower case — "miércoles", as the build's midSentence.
     → how many lines it changed */
  var MEETING_DATES = {
    long: { weekday: "long", month: "long", day: "numeric", year: "numeric" },
    medium: { month: "long", day: "numeric", year: "numeric" },
    weekday: { weekday: "long", month: "long", day: "numeric" },
    short: { month: "short", day: "numeric", year: "numeric" }
  };
  GV.meetingLines = function (root) {
    var changed = 0, T = window.GVTime;
    Array.prototype.forEach.call((root || document).querySelectorAll("[data-gv-meeting]"), function (el) {
      var rule = null;
      try { rule = JSON.parse(el.getAttribute("data-gv-meeting") || "null"); } catch (e) { rule = null; }
      var n = rule ? GV.nextMeeting(rule) : null;
      if (!n || n.start.toISOString() === el.getAttribute("data-at")) return;
      var style = el.getAttribute("data-date"), tpl = String(el.getAttribute("data-tpl") || "{date}");
      if (!MEETING_DATES[style]) style = "medium";
      var date = GV.fmtDate(n.start, MEETING_DATES[style]);
      if ((style === "long" || style === "weekday") && LANG === "es") date = tpl.indexOf("{date}") === 0 ? date.charAt(0).toUpperCase() + date.slice(1) : date.charAt(0).toLowerCase() + date.slice(1);
      var time = GV.fmtDate(n.start, { hour: "numeric", minute: "2-digit", timeZoneName: "short" });
      // {timerange}: "7:00 – 8:00 PM CST" / "7:00–8:00 p. m. CST", the build's clockRange (GVTime.timeRange)
      var range = tpl.indexOf("{timerange}") < 0 ? "-" : T ? GV.esMeridiem(T.timeRange(n.start, n.end, LOCALE, TZ)) : "";
      if (!date || !time || !range) return;
      el.textContent = tpl.replace("{date}", date).replace("{timerange}", range).replace("{time}", time);
      el.setAttribute("data-at", n.start.toISOString());
      if (el.tagName === "TIME") el.setAttribute("datetime", n.start.toISOString());
      changed++;
    });
    return changed;
  };

  /* ---------------- things whose time has passed — or come (GV.expire) ----------------
     Pages are rebuilt every morning; this keeps one right between builds (and a copy kept for offline
     use): the home page's upcoming events, bulletin posts and story deadlines, /bulletin/'s posts, and
     the prices an announced price change brings on its day (/shop/ and the pages that quote a price).
       [data-gv-expire="<ISO instant>"]  a date AND a time with its zone ("2026-10-15T05:00:00.000Z" —
                                         eleventy/filters/freshness.js fsDayEnd, home.js homeEventEnd); a
                                         bare "2026-10-14" is ignored (no moment). Once passed: data-gv-expired
                                         + hidden.
       [data-gv-from="<ISO instant>"]    the counterpart: written `hidden` by the build, shown once that moment
                                         has passed (data-gv-started) — unless its own data-gv-expire has passed
                                         too. The second state of a part that changes at a set moment
                                         (eleventy/filters/shop.js shopWindow, macros/ui.njk ui.when: the new price
                                         from midnight Central on the day, "New prices as of …"). Such parts also
                                         carry data-gv-when: base.njk applies both attributes to them while the
                                         page loads, before the first paint, so a page opened after the moment
                                         never shows the old state first (nothing moves). A page left open over
                                         the moment swaps while it is open — a one-time reflow where the two
                                         states differ in height; a pair swaps together (a new state waits while
                                         its old one, right before it, holds focus).
       [data-gv-expire-list]             hidden once every [data-gv-expire-item] inside it is hidden; its
                                         data-gv-expire-empty="#id" note (if it names one) is shown instead.
       [data-gv-expire-spare="<class>"]  an item that <class> hides on some screens (the home page's 4th
                                         event, "max-sm:hidden": three on a phone). For each item of its list
                                         that has gone, one spare drops that class, so a phone keeps showing
                                         three while there are three — and the list goes only when all have.
       [data-gv-expire-count="<instant> …"]  a number of things that end (the committee pages' Events and
                                         Bulletin counts, the home page's "See the 3 upcoming themes"): one
                                         entry per thing — the ISO instant it is over, or "-" (it does not
                                         end). Its text becomes how many have not passed — in words, the
                                         data-gv-expire-one / data-gv-expire-n text ({n}) written into its
                                         [data-gv-expire-text] — and it is hidden at 0.
     The element that holds keyboard focus (or a list around it) is never hidden under the reader: it is
     hidden once focus leaves it. Runs on load, every minute and when the page is shown again.
     These attributes are GV.expire's alone: committee.js (/events/, /meetings/ — and loaded on /bulletin/
     too) and read.js (/contribute/) hide their own [data-cm-expire] — with the same focus rule, but their
     own marker (data-cm-expired), counts and lists — so they must never see these elements; and nothing
     else may hide a [data-gv-from] element (its moment would show it again).
       GV.expire(root?) → how many elements it hid or showed */
  var EXPIRE_AT = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d{1,3})?)?(?:Z|[+-]\d{2}:\d{2})$/;
  GV.expire = function (root) {
    root = root || document;
    var now = Date.now(), hid = 0, active = document.activeElement;
    var passed = function (v) { v = String(v || "").trim(); return EXPIRE_AT.test(v) && Date.parse(v) <= now; };
    var holdsFocus = function (el) { return !!(active && active !== document.body && el.contains(active)); };
    var afterFocus = function (el) {                     // try again once focus has moved on
      if (el.__gvExpireWait) return;
      el.__gvExpireWait = true;
      el.addEventListener("focusout", function () {
        el.__gvExpireWait = false;
        setTimeout(function () { GV.expire(); }, 0);
      }, { once: true });
    };
    Array.prototype.forEach.call(root.querySelectorAll("[data-gv-expire]"), function (el) {
      if (el.hidden && el.hasAttribute("data-gv-expired")) return;
      var v = String(el.getAttribute("data-gv-expire") || "").trim();
      if (!EXPIRE_AT.test(v) || !(Date.parse(v) <= now)) return;
      if (holdsFocus(el)) { afterFocus(el); return; }
      el.setAttribute("data-gv-expired", "");
      el.hidden = true;
      hid++;
    });
    // …and the parts whose moment has come (after the pass above: one whose own end has passed too stays hidden)
    Array.prototype.forEach.call(root.querySelectorAll("[data-gv-from]"), function (el) {
      if (!el.hidden || el.hasAttribute("data-gv-expired") || !passed(el.getAttribute("data-gv-from"))) return;
      if (passed(el.getAttribute("data-gv-expire"))) return;
      // its old state (the part right before it that ends at this moment) still on screen because it holds
      // focus: both swap together once focus leaves it (afterFocus above) — never two price lists at once
      var prev = el.previousElementSibling;
      if (prev && prev.hasAttribute("data-gv-when") && !prev.hidden &&
          String(prev.getAttribute("data-gv-expire") || "").trim() === String(el.getAttribute("data-gv-from") || "").trim()) return;
      el.hidden = false;
      el.setAttribute("data-gv-started", "");
      hid++;
    });
    Array.prototype.forEach.call(root.querySelectorAll("[data-gv-expire-list]"), function (list) {
      var items = list.querySelectorAll("[data-gv-expire-item]");
      if (list.hidden || !items.length) return;
      // the spares step in for the items that have gone, in page order
      var gone = 0, spares = [], i;
      for (i = 0; i < items.length; i++) {
        if (items[i].hasAttribute("data-gv-expire-spare")) { if (!items[i].hidden) spares.push(items[i]); }
        else if (items[i].hidden) gone++;
      }
      for (i = 0; i < spares.length && i < gone; i++) {
        var cls = String(spares[i].getAttribute("data-gv-expire-spare") || "").trim();
        if (cls) spares[i].classList.remove(cls);
      }
      for (i = 0; i < items.length; i++) if (!items[i].hidden) return;
      if (holdsFocus(list)) { afterFocus(list); return; }
      list.hidden = true;
      hid++;
      var sel = list.getAttribute("data-gv-expire-empty"), note = null;
      try { note = sel ? document.querySelector(sel) : null; } catch (e) { note = null; }
      // (its words wait in data-gv-say until now — GV.say, below: /bulletin/'s "Nothing on the bulletin right now")
      if (note) { GV.say(note); note.hidden = false; }
    });
    Array.prototype.forEach.call(root.querySelectorAll("[data-gv-expire-count]"), function (el) {
      var left = 0;
      String(el.getAttribute("data-gv-expire-count") || "").split(/\s+/).forEach(function (v) {
        if (v && (!EXPIRE_AT.test(v) || !(Date.parse(v) <= now))) left++;    // "-": it does not end
      });
      var tpl = el.getAttribute(left === 1 ? "data-gv-expire-one" : "data-gv-expire-n");
      var text = tpl ? tpl.replace("{n}", String(left)) : String(left);
      var target = el.querySelector("[data-gv-expire-text]") || el;
      if (target.textContent !== text) target.textContent = text;
      if (left || el.hidden) return;
      if (holdsFocus(el)) { afterFocus(el); return; }
      el.hidden = true;
      hid++;
    });
    return hid;
  };

  /* ---------------- words that only become true later (GV.say) ----------------
     Since round 35. Most AI crawlers and fetchers (GPTBot, ClaudeBot, PerplexityBot, ChatGPT-User …) read the
     page's HTML as it comes, without running a script or applying any CSS, so a message the page keeps hidden
     until a script shows it was read as part of the page — "Nothing on the bulletin right now" right next to
     two posts, "No Area 65 stories in the last 60 days" above a list of them, "Happening now" a month before
     the meeting. Such words are now in the HTML only when they are already true when the site is built;
     otherwise their element is empty and keeps them in data-gv-say="…", and the script that shows the element
     writes them in first:
       <div id="ann-empty" hidden> … <h2 data-gv-say="Nothing on the bulletin right now"></h2> …</div>
     GV.expire (above: a list's data-gv-expire-empty note), home.js (Published writers' notes, the daily quote's
     "Today" / "Yesterday"), published.js and published-archive.js (their "nothing matches" boxes) call this;
     a part an Alpine component shows writes its words with x-text instead, from the same attribute
     (x-text="live ? $el.dataset.gvSay : ''": the home page's "Happening now", /meetings/' "Live now").
     An element with data-gv-say holds its words only — no icon, no link: they replace whatever is inside it.
       GV.say(el) → el (el itself — usually still hidden: it is called just before el shows — and every
       [data-gv-say] inside it, except those in a part of it that stays hidden: Home's Published writers grid
       holds its "no Area 65 story" note, which keeps its words until it shows itself; null is fine) */
  GV.say = function (el) {
    if (!el || !el.querySelectorAll) return el;
    var all = [el].concat(Array.prototype.slice.call(el.querySelectorAll("[data-gv-say]")));
    all.forEach(function (n) {
      if (!n.hasAttribute("data-gv-say")) return;
      for (var up = n; up && up !== el; up = up.parentElement) if (up.hidden) return;
      var w = n.getAttribute("data-gv-say");
      if (n.textContent !== w) n.textContent = w;
    });
    return el;
  };

  /* ---------------- Reading & display settings (GV.prefs) ----------------
     The "Aa" panel (partials/comfort-panel.njk) edits these; base.njk's first <head> script
     applied the saved ones before the first paint. localStorage "gvlv-prefs" (this device only;
     blocked storage just means nothing is remembered):
       { text: 100|115|130|150, spacing: "normal"|"relaxed", contrast: "auto"|"normal"|"high",
         motion: "auto"|"reduce", saver: "off"|"on"|"auto", rate: "slower"|"normal"|"faster",
         captions: "off"|"on" }
     → <html data-text data-spacing data-contrast data-motion data-saver>, plus class "gv-prefs"
     while the text size is not 100% or the spacing is relaxed (the CSS's text-size and spacing
     rules all wait for it: :root:where(.gv-prefs)[data-text="130"] …). data-saver is "on" for
     saver "on", or for "auto" (the default) while the browser asks to save data, the connection
     is 2G or the device is offline. data-contrast is "high" for contrast "high", or for "auto" ("Follow
     my device", the default since round 50) while the device asks for more contrast (prefers-contrast:
     more — iOS / macOS "Increase contrast", Windows' contrast settings), else "normal". rate is read
     aloud's speed (GV.tts) and captions the videos' (GV.ytCaptions): nothing on the page changes with
     them, so no attribute. Every change fires window event "gvlv:prefs" {detail: prefs} (also when
     another tab changes them, or an automatic data saver or contrast flips).
     Saved since round 50 with v: 2. Until then every save stored the whole object, the old default contrast "normal"
     with it, so a save WITHOUT v that says "normal" is read as the default, "auto" (it was never a choice against the
     device: the site did not follow the device before); "normal" saved with v: 2 is a chosen Normal (base.njk's head
     script reads it the same way).
       GV.prefs.get() · .set({text: 130}) · .reset() · .isCustom() · .saverActive() · .defaults
       · .contrastNow(p?) → "high" | "normal": the contrast those settings (else the current ones) give on this device
       · .toggleContrast(): the Accessibility page's "High contrast" button — the other one of the two, and back to
         "Follow my device" when that is what the device gives */
  var PREF_KEY = "gvlv-prefs";
  var PREF_DEFAULTS = { text: 100, spacing: "normal", contrast: "auto", motion: "auto", saver: "auto", rate: "normal", captions: "off" };
  var PREF_VALUES = { text: [100, 115, 130, 150], spacing: ["normal", "relaxed"], contrast: ["normal", "high", "auto"], motion: ["auto", "reduce"], saver: ["off", "on", "auto"],
    rate: ["slower", "normal", "faster"], captions: ["off", "on"] };
  function cleanPrefs(p) {
    var o = {};
    p = p && typeof p === "object" ? p : {};
    Object.keys(PREF_DEFAULTS).forEach(function (k) {
      var v = k === "text" ? Number(p[k]) : p[k];
      o[k] = PREF_VALUES[k].indexOf(v) !== -1 ? v : PREF_DEFAULTS[k];
    });
    return o;
  }
  var PREF_VERSION = 2;
  function readPrefs() {
    var raw;
    try { raw = JSON.parse(localStorage.getItem(PREF_KEY) || "{}"); } catch (e) { return cleanPrefs({}); }
    // (a save from before round 50: its "normal" was the old default — above)
    if (raw && typeof raw === "object" && raw.v !== PREF_VERSION && raw.contrast === "normal") raw = Object.assign({}, raw, { contrast: "auto" });
    return cleanPrefs(raw);
  }
  var prefs = readPrefs();
  function saverActive(p) {
    p = p || prefs;
    if (p.saver === "on") return true;
    if (p.saver === "off") return false;
    var c = navigator.connection || {};
    return c.saveData === true || /^(slow-2g|2g)$/.test(c.effectiveType || "") || navigator.onLine === false;
  }
  // The device asks for more contrast (contrast "auto"). (No matchMedia — an old browser, a pretend page: no.)
  function deviceMoreContrast() {
    try { return window.matchMedia("(prefers-contrast: more)").matches; } catch (e) { return false; }
  }
  function contrastOf(p) {
    return p.contrast === "auto" ? (deviceMoreContrast() ? "high" : "normal") : p.contrast;
  }
  function applyPrefs() {
    var d = document.documentElement;
    d.setAttribute("data-text", String(prefs.text));
    d.setAttribute("data-spacing", prefs.spacing);
    // The gate of every text-size and spacing rule in the CSS (:root:where(.gv-prefs)[data-…], see
    // base.njk's head script, the only other place that sets it): ON while the size is not 100% or
    // the spacing is relaxed, OFF again at the defaults — without it a change in the Aa panel would
    // only show after a reload.
    d.classList.toggle("gv-prefs", String(prefs.text) !== "100" || prefs.spacing === "relaxed");
    d.setAttribute("data-contrast", contrastOf(prefs));
    d.setAttribute("data-motion", prefs.motion);
    d.setAttribute("data-saver", saverActive() ? "on" : "off");
  }
  function firePrefs() {
    var detail = Object.assign({}, prefs);
    try { window.dispatchEvent(new CustomEvent("gvlv:prefs", { detail: detail })); } catch (e) { /* very old browser */ }
  }
  GV.prefs = {
    key: PREF_KEY,
    defaults: Object.assign({}, PREF_DEFAULTS),
    get: function () { return Object.assign({}, prefs); },
    set: function (part) {
      prefs = cleanPrefs(Object.assign({}, prefs, part || {}));
      try {
        if (GV.prefs.isCustom()) localStorage.setItem(PREF_KEY, JSON.stringify(Object.assign({ v: PREF_VERSION }, prefs)));
        else localStorage.removeItem(PREF_KEY);
      } catch (e) { /* storage blocked: the choice still applies to this page */ }
      applyPrefs(); firePrefs();
      return GV.prefs.get();
    },
    reset: function () { return GV.prefs.set(PREF_DEFAULTS); },
    isCustom: function () {
      return Object.keys(PREF_DEFAULTS).some(function (k) { return prefs[k] !== PREF_DEFAULTS[k]; });
    },
    saverActive: function () { return saverActive(); },
    contrastNow: function (p) { return contrastOf(p ? cleanPrefs(p) : prefs); },
    toggleContrast: function () {
      var want = contrastOf(prefs) === "high" ? "normal" : "high";
      return GV.prefs.set({ contrast: want === (deviceMoreContrast() ? "high" : "normal") ? "auto" : want });
    },
  };
  // Another tab changed them → follow here too.
  window.addEventListener("storage", function (e) {
    if (e.key !== PREF_KEY && e.key !== null) return;
    prefs = readPrefs(); applyPrefs(); firePrefs();
  });
  // "Automatic" data saver follows the connection while the page is open.
  (function () {
    var onNet = function () {
      if (prefs.saver !== "auto") return;
      var was = document.documentElement.getAttribute("data-saver");
      applyPrefs();
      if (document.documentElement.getAttribute("data-saver") !== was) firePrefs();
    };
    if (navigator.connection && navigator.connection.addEventListener) navigator.connection.addEventListener("change", onNet);
    window.addEventListener("online", onNet);
    window.addEventListener("offline", onNet);
  })();
  // Contrast "Follow my device" (the default) follows the device's setting while the page is open, as Motion does.
  (function () {
    var mq = null;
    try { mq = window.matchMedia("(prefers-contrast: more)"); } catch (e) { return; }
    var onChange = function () {
      if (prefs.contrast !== "auto") return;
      var was = document.documentElement.getAttribute("data-contrast");
      applyPrefs();
      if (document.documentElement.getAttribute("data-contrast") !== was) firePrefs();
    };
    if (mq && mq.addEventListener) mq.addEventListener("change", onChange);
    else if (mq && mq.addListener) mq.addListener(onChange);              // (Safari before 14)
  })();

  /* ---------------- Video captions (GV.ytCaptions) ----------------
     The panel's "Video captions" (prefs.captions, Off by default; the Accessibility page has a one-tap
     button for it too). While it is On, every YouTube player on the site starts with captions in the
     page language — when the video has some (else YouTube's own choice), and when YouTube follows the
     request (some phones' players don't: the Accessibility page says so):
       · the lite-youtube previews (Home, About, the GVR / RLV corner, Watch, Listen: macros/ui.njk
         heroAsideVideo, macros/media.njk magVideo, index.njk, watch.njk) read their `params` attribute when
         they turn into a player: just before, in the capture phase (a click — Enter and Space on its button
         are one too —, or those keys on a link-style button), the captions' parameters go in (pwa.js
         plainPlayer does the same there);
       · the Watch page's video dialog (media.js open()) adds GV.ytCaptions() to its address.
     The booth has its own switch (booth.js SETTINGS.captions).
       GV.ytCaptions() → "cc_load_policy=1&cc_lang_pref=es" (On) | "" (Off) */
  GV.ytCaptions = function () {
    return prefs.captions === "on" ? "cc_load_policy=1&cc_lang_pref=" + encodeURIComponent(LANG.slice(0, 2)) : "";
  };
  function lytCaptions(e) {
    var el = e.target && e.target.closest && e.target.closest("lite-youtube");
    if (!el || el.classList.contains("lyt-activated") || typeof URLSearchParams !== "function") return;
    var ps = new URLSearchParams(el.getAttribute("params") || ""), cc = GV.ytCaptions();
    if (!cc && !ps.has("cc_load_policy")) return;                    // Off, and nothing of ours to take out
    ps.delete("cc_load_policy"); ps.delete("cc_lang_pref");
    new URLSearchParams(cc).forEach(function (v, k) { ps.set(k, v); });
    if (cc && !ps.has("hl")) ps.set("hl", LANG.slice(0, 2));         // (the player's own words too: Home's has none)
    el.setAttribute("params", ps.toString());
  }
  document.addEventListener("click", lytCaptions, true);
  document.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") lytCaptions(e); }, true);

  /* ---------------- The committee's own videos (GV.siteMedia) ----------------
     About's #videos and the GVR / RLV corner play the committee's own copies of AA Grapevine's videos in GOOGLE
     DRIVE'S OWN PLAYER (macros/media.njk magVideo: [data-gv-media]; config/site.yml site.media). Since 2026-11-29 —
     the owner's choice: Drive refuses to stream a file into a <video> on another site (drive.usercontent.google.com
     answers 403 to the cross-site request every browser sends; Chrome: ERR_BLOCKED_BY_ORB), while its /preview page
     plays in an <iframe> on any site. Until the visitor asks, nothing is asked of Drive: the card shows the site's
     own poster, the title and length, and a real Play button [data-gv-media-play]. Play (a click, Enter or Space):
       · an <iframe> — src the button's data-gv-embed (Drive's player, …/preview?autoplay=1: with allow="autoplay" the
         visitor's one click starts Drive's VIDEO player, with its sound — checked in Chrome; Drive's audio player
         waits for its own Play), title data-gv-frame-title, allow="autoplay; fullscreen", allowfullscreen,
         loading="eager", tabindex="-1" — goes into the same box, over the poster (which stays under it: paper prints
         the poster and the Drive link, never the player — read.css). The keyboard never goes into Drive's frame (since
         round 50): Drive's page keeps the focus once it has it — Tab and Shift+Tab only go round its own controls,
         Escape goes to Drive — a keyboard trap (WCAG 2.1.2). So the frame is out of the Tab order and the focus goes
         to the site's own "Stop the video" button under the box ([data-gv-media-stop], shown while the player is in);
         Stop — or Escape while the focus is in the card — takes the player out, the poster and Play come back, and
         Play has the focus again. "Open in Google Drive" (the card's link) is the keyboard's way to Drive's own
         controls; a click or tap inside the frame still reaches them;
       · one plays at a time: another card's player is taken out again (its poster and Play come back) — the page
         cannot pause Drive's player, and two would talk over each other;
       · on a device used by touch (GV.touchScreen) the card is marked .is-touch: Drive then lays its player out for
         touch, which needs a bigger frame (read.css).
     The line under each box says what to do when Drive's player does not load ("open it in Google Drive"): the page
     cannot see inside Drive's frame, so it never claims to know. Drive's player shows our caption files only when
     the owner has added them to the file in Drive (how-to/settings.md); the Aa panel's "Video captions" cannot reach
     it. GV.siteMedia.play(button) / .stop(box) do the same from a script. */
  GV.siteMedia = (function () {
    var OURS = "[data-gv-media]";
    function focusOn(el) {
      try { el.focus({ preventScroll: true }); } catch (x) { try { el.focus(); } catch (y) { /* an older browser: the focus stays */ } }
    }
    // Play again once the poster is back: with reduced motion the site's 0.01 ms transitions hold the facade's
    // `visibility: hidden` for a moment after .is-on goes, and a hidden button takes no focus — a few short tries
    function focusPlay(w) {
      var b = w.querySelector("[data-gv-media-play]"), n = 0;
      if (!b) return;
      (function go() {
        focusOn(b);
        if (document.activeElement !== b && b.isConnected && ++n < 10) setTimeout(go, 30);
      })();
    }
    // stop(box[, refocus]): the player out, the poster, Play and its Stop line as before Play. The focus goes back to
    // Play when it was in the card (its Stop button) or when asked (Stop, Escape).
    function stop(w, refocus) {
      if (!w) return;
      var had = w.contains(document.activeElement);
      var f = w.querySelector("iframe[data-gv-media-frame]");
      if (f) { try { f.src = "about:blank"; } catch (x) { /* gone */ } if (f.parentNode) f.parentNode.removeChild(f); }
      w.classList.remove("is-on", "is-touch");
      var line = w.querySelector("[data-gv-media-stopline]");
      if (line) line.hidden = true;
      if (refocus || had) focusPlay(w);
    }
    function play(b) {
      var w = b && b.closest ? b.closest(OURS) : null, box = w && w.querySelector("[data-gv-media-box]");
      var src = b && b.getAttribute("data-gv-embed");
      if (!box || !src || !/^https:\/\/drive\.google\.com\/file\/d\/[\w-]+\/preview(?:\?|$)/.test(src)) return null;
      document.querySelectorAll(OURS + ".is-on").forEach(function (o) { if (o !== w) stop(o); });
      var f = box.querySelector("iframe[data-gv-media-frame]");
      if (!f) {
        f = document.createElement("iframe");
        f.className = "drive-frame";
        f.setAttribute("data-gv-media-frame", "");
        f.setAttribute("allow", "autoplay; fullscreen");
        f.setAttribute("allowfullscreen", "");
        f.setAttribute("loading", "eager");
        // out of the Tab order: Drive's page never lets the keyboard out again (above)
        f.setAttribute("tabindex", "-1");
        f.setAttribute("title", b.getAttribute("data-gv-frame-title") || b.getAttribute("aria-label") || "Google Drive");
        f.src = src;
        box.appendChild(f);
      }
      w.classList.toggle("is-touch", GV.touchScreen());
      w.classList.add("is-on");
      var line = w.querySelector("[data-gv-media-stopline]"), s = line && line.querySelector("[data-gv-media-stop]");
      if (line) line.hidden = false;
      // (round 50's acceptance) …and Stop in view: Firefox's own Tab scrolling left the tall Play box with only its top
      // on screen, so the focused Stop under it (focusOn: preventScroll) was below the screen's foot — where the focus
      // went, and the player just started, out of sight (WCAG 2.4.7). The least scrolling that shows it ("nearest":
      // none when it is on screen, as it is in Chrome and Safari) — again while the box takes the player's size (it
      // grows once the player is in: Stop moved 350px down after the first scroll), for a moment, while Stop keeps
      // the focus
      if (s) {
        focusOn(s);
        var show = function () {
          if (document.activeElement !== s) return;
          try { s.scrollIntoView({ block: "nearest", inline: "nearest" }); } catch (x) { /* an older browser */ }
        };
        show();
        if (typeof ResizeObserver === "function") {
          var ro = new ResizeObserver(show);
          // (its border box: on, the box is 0 high with its size in its padding — read.css .is-on > .drive-box)
          ro.observe(box, { box: "border-box" });
          setTimeout(function () { ro.disconnect(); }, 1500);
        }
      }
      return f;
    }
    document.addEventListener("click", function (e) {
      var t = e.target && e.target.closest ? e.target : null;
      var b = t && t.closest("[data-gv-media-play]");
      if (b) { play(b); return; }
      var s = t && t.closest("[data-gv-media-stop]");
      if (s) stop(s.closest(OURS), true);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key !== "Escape" || e.defaultPrevented) return;
      var w = e.target && e.target.closest ? e.target.closest(OURS + ".is-on") : null;
      if (!w) return;
      e.preventDefault();
      stop(w, true);
    });
    return { play: play, stop: stop };
  })();

  /* A device used by touch — its main pointer a finger (a phone, a tablet, a booth screen one taps): Google Drive's
     player then lays itself out for touch — its ⏸ and ±10 s in a pill under its row of buttons — and needs a bigger
     frame (read.css, booth.css). Drive goes by the main pointer, as this does (measured against the real Drive in
     Chrome, 2026-11-29): a laptop with a touch screen and a mouse or touchpad gets Drive's desktop layout. */
  GV.touchScreen = function () {
    try { return window.matchMedia("(pointer: coarse), (hover: none)").matches; } catch (x) { return false; }
  };

  /* Reduced motion: the OS setting OR the panel's "Reduce" (html[data-motion="reduce"]). Use it for
     scrollIntoView({behavior}) and anything else that moves on its own. */
  GV.reducedMotion = function () {
    if (document.documentElement.getAttribute("data-motion") === "reduce") return true;
    try { return window.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch (e) { return false; }
  };

  /* ---------------- Read aloud (GV.tts) ----------------
     Reads the page's <main> with the browser's speech synthesis, in the page language (a voice
     whose lang matches "en" / "es", else the default voice with utterance.lang set; a block with
     its own lang="…" is read in that language). The text is split into chunks — one per heading,
     paragraph, list item, table cell … (long ones at sentence ends), so long pages work and
     Chrome's ~15 s utterance limit never cuts one short. Skipped: nav, footer, buttons and form
     fields, aria-hidden and visually hidden text, anything not shown (closed <details>, hidden
     tabs), [data-tts-skip], chips (filters, jump links — but not a [data-tts-read] list of them). The
     chunk being read gets .tts-current (areas/access.css) and is scrolled into view; the status names
     the section (the last heading read).
     Where it starts: at the top of the page, the first chunk; scrolled down, the first block whose
     top is on the screen (under the sticky header), not counting a side column stuck on the screen —
     "read from where I am" (onScreen()); the page stays where it is until reading moves past that
     block.
     Pause = cancel and remember the chunk; Resume starts that chunk again (speechSynthesis.pause()
     is unreliable on Android). Back / Next = the previous / next block (a long paragraph is several
     chunks: they move by the whole block), read at once, paused or not; Back on the first block
     starts it again, Next on the last does nothing (status.next is false: the buttons say so).
     The speed is the panel's "Reading speed" (prefs.rate: 0.8 / 1 / 1.2 × the voice's own; some
     voices ignore it); a new one starts the chunk being read again at that speed. Leaving the page
     stops it.
       GV.tts.supported · .play() · .pause() · .stop() · .toggle() · .prev() · .next() · .state() · .on(fn) → fn(status)
       status = { supported, state: "idle"|"playing"|"paused", section, index, total, next, done, empty } */
  GV.tts = (function () {
    var synth = window.speechSynthesis;
    var supported = !!(synth && window.SpeechSynthesisUtterance);
    var BLOCK = "h1,h2,h3,h4,h5,h6,p,li,dt,dd,blockquote,figcaption,caption,td,th,summary,pre";
    var SKIP = "nav,footer,button,select,textarea,input,label,legend,script,style,template,noscript,svg,canvas,iframe,audio,video,dialog:not([open])," +
      "[aria-hidden='true'],[hidden],[inert],.sr-only,[role='button'],[role='tab'],[class*='btn'],[data-tts-skip],lite-youtube," +
      "details:not([open]) > :not(summary)"; // a closed <details> still has boxes in current Chrome
    // Chips are filters and jump links ("On this page", Home's library shortcuts): skipped — except in a list
    // marked data-tts-read, where they are the content (the AA offices on the New to AA? card, ui.njk newcomerCard)
    function chipSkipped(el) { var c = el.closest(".chip"); return !!c && !c.closest("[data-tts-read]"); }
    // "has a letter or a digit" (not only punctuation or emoji). Built at run time: an older browser
    // without Unicode property escapes would reject a /\p{L}/u literal and stop this whole file.
    var WORDISH = (function () { try { return new RegExp("[\\p{L}\\p{N}]", "u"); } catch (e) { return /[A-Za-z0-9À-ɏ]/; } })();
    var chunks = [], idx = 0, state = "idle", token = 0, done = false, empty = false, cur = null, fns = [];
    var MAX = 240;
    var RATES = { slower: 0.8, normal: 1, faster: 1.2 }, rate = prefs.rate;
    var hold = null;   // the block reading started from (on the screen): not scrolled to while its top shows

    function hiddenEl(el) {
      // visually hidden (sr-only and its responsive variants): a 1px clipped box
      for (var n = el; n && n.nodeType === 1 && n.tagName !== "MAIN"; n = n.parentElement) {
        if (n.offsetWidth <= 1 && n.offsetHeight <= 1 && getComputedStyle(n).position === "absolute") return true;
      }
      return false;
    }
    function blockOf(el, root) {
      var b = el.closest(BLOCK);
      if (b && root.contains(b)) return b;
      for (var n = el; n && n !== root; n = n.parentElement) {
        var d = getComputedStyle(n).display;
        if (d && d.indexOf("inline") !== 0 && d !== "contents") return n;
      }
      return root;
    }
    function split(text) {
      if (text.length <= MAX) return [text];
      var parts = text.match(/[^.!?¿¡…:;]+[.!?…:;]*["»”’)]*\s*/g) || [text], out = [], acc = "";
      parts.forEach(function (s) {
        if ((acc + s).length > MAX && acc) { out.push(acc.trim()); acc = ""; }
        while (s.length > MAX) { var cut = s.lastIndexOf(" ", MAX); if (cut < 40) cut = MAX; out.push(s.slice(0, cut).trim()); s = s.slice(cut); }
        acc += s;
      });
      if (acc.trim()) out.push(acc.trim());
      return out;
    }
    function collect() {
      var root = document.querySelector("main") || document.body, list = [], vis = new WeakMap();
      var pageLang = (document.documentElement.lang || "en").slice(0, 2);
      var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
        acceptNode: function (n) {
          if (!/\S/.test(n.nodeValue)) return NodeFilter.FILTER_REJECT;
          var el = n.parentElement;
          if (!el || el.closest(SKIP) || chipSkipped(el)) return NodeFilter.FILTER_REJECT;
          var ok = vis.get(el);
          if (ok === undefined) {
            var cs = getComputedStyle(el);
            ok = !!el.getClientRects().length && cs.visibility !== "hidden" && !hiddenEl(el) &&
              // not rendered (inside a closed <details>, display: none, visibility: hidden …)
              !(el.checkVisibility && !el.checkVisibility({ visibilityProperty: true }));
            vis.set(el, ok);
          }
          return ok ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
        },
      });
      var n, last = null;
      while ((n = walker.nextNode())) {
        var b = blockOf(n.parentElement, root);
        // the language of this piece of text: a Spanish title inside an English sentence is read
        // by the Spanish voice (the block is split where the language changes)
        var l = n.parentElement.closest("[lang]");
        var tl = ((l && l.getAttribute("lang")) || pageLang).slice(0, 2).toLowerCase();
        // (the next piece of the same block: a space between them unless one is there already, or the
        // piece starts with punctuation — "in print" + ", here" is "in print, here", not "print , here")
        if (last && last.el === b && last.lang === tl) {
          last.text += (/\s$/.test(last.text) || /^[\s,.;:!?%)\]}»”’]/.test(n.nodeValue) ? "" : " ") + n.nodeValue;
          continue;
        }
        // a new block (or the same block again after a nested one, or another language): a new
        // chunk, in document order
        last = { el: b, text: n.nodeValue, lang: tl, heading: /^H[1-6]$/.test(b.tagName) };
        list.push(last);
      }
      var out = [], section = "";
      list.forEach(function (c) {
        var t = c.text.replace(/\s+/g, " ").trim();
        if (!t || !WORDISH.test(t)) return;
        if (c.heading) section = t;
        split(t).forEach(function (piece) { out.push({ el: c.el, text: piece, lang: c.lang, section: section }); });
      });
      return out;
    }
    function voiceFor(lang) {
      var vs = [];
      try { vs = synth.getVoices() || []; } catch (e) { return null; }
      var want = lang === "es" ? ["es-us", "es-mx", "es-419", "es-es", "es"] : ["en-us", "en-gb", "en"];
      var norm = function (v) { return String(v.lang || "").replace("_", "-").toLowerCase(); };
      for (var i = 0; i < want.length; i++) {
        var hits = vs.filter(function (v) { var l = norm(v); return l === want[i] || (want[i].length === 2 && l.indexOf(want[i] + "-") === 0); });
        if (hits.length) return hits.filter(function (v) { return v.localService; })[0] || hits[0];
      }
      return null;
    }
    // A block's chunks are side by side (one element, one after the other): where its first one is, and
    // where the next block starts (chunks.length after the last one)
    function blockStart(i) { while (i > 0 && chunks[i - 1].el === chunks[i].el) i--; return i; }
    function nextBlock(i) { var el = chunks[i] && chunks[i].el; while (i < chunks.length && chunks[i].el === el) i++; return i; }
    // Where reading starts: the first chunk at the top of the page; scrolled down, the first block in page
    // order whose top is on the screen — under the sticky header (scroll-padding-top), above the bars at
    // the bottom (scroll-padding-bottom) — or, with none (one long block fills the screen), the first one
    // that shows at all. Not a side column that stays on the screen (pinned(): the filters, the poster, the
    // player card stuck under the header): it comes before the main column in page order, so it would always
    // win, and reading would then go on to the main column's top — back up the page. Its blocks count only
    // when nothing of the page's own flow shows.
    function onScreen() {
      if ((window.pageYOffset || 0) < 48) return 0;
      var rcs = getComputedStyle(document.documentElement), root = document.querySelector("main") || document.body;
      var top = parseFloat(rcs.scrollPaddingTop) || 0, bottom = window.innerHeight - (parseFloat(rcs.scrollPaddingBottom) || 0);
      var seen = -1, side = -1, sideSeen = -1, memo = new WeakMap();
      for (var i = 0; i < chunks.length; i = nextBlock(i)) {
        var r = chunks[i].el.getBoundingClientRect(), head = r.top >= top - 2 && r.top < bottom;
        if (!head && !(r.bottom > top && r.top < bottom)) continue;
        if (pinned(chunks[i].el, root, memo)) {
          if (head && side < 0) side = i; else if (sideSeen < 0) sideSeen = i;
          continue;
        }
        if (head) return i;
        if (seen < 0) seen = i;
      }
      return seen >= 0 ? seen : side >= 0 ? side : sideSeen >= 0 ? sideSeen : 0;
    }
    // Whether el is in a box of <main> that stays put while the page scrolls: position: fixed, or sticky and
    // stuck at (or pushed past) the line it sticks to. A sticky column still in its own place (the page barely
    // scrolled) is part of the page like any other. memo: each box's answer, once per start.
    function pinned(el, root, memo) {
      for (var n = el; n && n !== root && n.nodeType === 1; n = n.parentElement) {
        var v = memo.get(n);
        if (v === undefined) {
          var cs = getComputedStyle(n);
          v = cs.position === "fixed";
          if (cs.position === "sticky") {
            var r = n.getBoundingClientRect(), t = parseFloat(cs.top), b = parseFloat(cs.bottom);
            v = (!isNaN(t) && r.top <= t + 1) || (!isNaN(b) && r.bottom >= window.innerHeight - b - 1);
          }
          memo.set(n, v);
        }
        if (v) return true;
      }
      return false;
    }
    function status() {
      var c = chunks[idx];
      return { supported: supported, state: state, section: c ? c.section : "", index: idx, total: chunks.length,
        next: state !== "idle" && nextBlock(idx) < chunks.length, done: done, empty: empty };
    }
    function emit() { var s = status(); fns.forEach(function (f) { try { f(s); } catch (e) {} }); }
    function mark(c) {
      if (cur && cur !== (c && c.el)) cur.classList.remove("tts-current");
      cur = c ? c.el : null;
      if (hold && hold !== cur) hold = null;
      if (!cur) return;
      cur.classList.add("tts-current");
      // (the bottom edge: above the read-aloud bar, the language banner and the player — scroll-padding-bottom)
      var rcs = getComputedStyle(document.documentElement), r = cur.getBoundingClientRect(), top = parseFloat(rcs.scrollPaddingTop) || 0;
      var bottom = window.innerHeight - (parseFloat(rcs.scrollPaddingBottom) || 0);
      if (hold && r.top >= top - 2 && r.top < bottom) return;     // where the visitor is: the page stays put
      if (r.top < top || r.bottom > bottom) {
        try { cur.scrollIntoView({ behavior: GV.reducedMotion() ? "auto" : "smooth", block: r.height > window.innerHeight * 0.6 ? "start" : "center" }); } catch (e) { cur.scrollIntoView(); }
      }
    }
    function speakAt(i) {
      var my = ++token;
      if (i >= chunks.length) { state = "idle"; done = true; idx = 0; mark(null); emit(); return; }
      idx = i; mark(chunks[i]); emit();
      var c = chunks[i], u = new SpeechSynthesisUtterance(c.text), v = voiceFor(c.lang);
      u.lang = c.lang === "es" ? "es-US" : c.lang === "en" ? "en-US" : c.lang;
      if (v) u.voice = v;
      u.rate = RATES[rate] || 1;
      u.onend = function () { if (my === token && state === "playing") speakAt(i + 1); };
      u.onerror = function (e) {
        if (my !== token || state !== "playing") return;
        if (e && (e.error === "interrupted" || e.error === "canceled")) return;
        speakAt(i + 1);
      };
      try { if (synth.paused) synth.resume(); synth.speak(u); } catch (e) { stop(); }
    }
    // Read from chunk i (play, resume, Back / Next, a new speed): whatever was being said stops first
    function startAt(i) {
      state = "playing"; done = false; idx = i;
      var my = ++token;
      try { synth.cancel(); } catch (e) {}
      mark(chunks[i]); emit();
      setTimeout(function () { if (my === token && state === "playing") speakAt(i); }, 60); // Chrome drops a speak() right after cancel()
    }
    function play() {
      if (!supported) return;
      done = false; empty = false;
      if (state === "playing") return;
      if (state !== "paused") { chunks = collect(); idx = onScreen(); hold = chunks[idx] ? chunks[idx].el : null; }
      if (!chunks.length) { empty = true; state = "idle"; emit(); return; }
      startAt(idx);
    }
    function prev() {
      if (state === "idle" || !chunks.length) return;
      var s = blockStart(idx);
      startAt(s > 0 ? blockStart(s - 1) : 0);
    }
    function next() {
      if (state === "idle" || !chunks.length) return;
      var n = nextBlock(idx);
      if (n < chunks.length) startAt(n);
    }
    function pause() {
      if (state !== "playing") return;
      state = "paused"; token++;
      try { synth.cancel(); } catch (e) {}
      emit();
    }
    function stop() {
      var was = state;
      state = "idle"; token++; idx = 0; done = false; chunks = [];
      try { if (supported && (was !== "idle" || synth.speaking)) synth.cancel(); } catch (e) {}
      mark(null); emit();
    }
    if (supported) {
      window.addEventListener("pagehide", stop);
      window.addEventListener("beforeunload", stop);
      try { synth.getVoices(); } catch (e) {} // starts loading the voice list (Chrome loads it lazily)
      if (synth.addEventListener) synth.addEventListener("voiceschanged", function () {});
      // a new reading speed (the panel, another tab): heard at once — the chunk being read starts again
      window.addEventListener("gvlv:prefs", function (e) {
        var r = e.detail && e.detail.rate;
        if (!r || r === rate) return;
        rate = r;
        if (state === "playing") startAt(idx);
      });
    }
    return {
      supported: supported,
      play: play, pause: pause, stop: stop, prev: prev, next: next,
      toggle: function () { if (state === "playing") pause(); else play(); },
      state: function () { return status(); },
      chunks: function () { return chunks.map(function (c) { return { text: c.text, lang: c.lang, section: c.section }; }); },
      collect: function () { return collect().map(function (c) { return { text: c.text, lang: c.lang, section: c.section }; }); },
      on: function (f) { if (typeof f === "function") fns.push(f); },
    };
  })();

  /* ---------------- Alpine components ---------------- */
  document.addEventListener("alpine:init", function () {
    var Alpine = window.Alpine;

    /* The "Aa" panel's shared state: open, who opened it (focus goes back there), whether any
       setting differs from the defaults (the dot on the "Aa" buttons) and whether the page is
       being read aloud. */
    Alpine.store("gvlv", {
      open: false, trigger: null, custom: GV.prefs.isCustom(), speaking: false,
      show: function (el) { this.trigger = el || null; this.open = true; },
      toggle: function (el) { if (this.open) this.open = false; else this.show(el); },
    });
    window.addEventListener("gvlv:prefs", function () { Alpine.store("gvlv").custom = GV.prefs.isCustom(); });
    GV.tts.on(function (s) { Alpine.store("gvlv").speaking = s.state !== "idle"; });

    /* The panel (partials/comfort-panel.njk): a non-modal dialog. Opening moves focus to the
       first control (the Pause button while reading aloud); Escape closes it and puts focus back
       on the button that opened it (or the Menu button / the visible "Aa" button); a click or
       Tab outside closes it without moving focus. */
    Alpine.data("gvlvPanel", function () {
      return {
        p: GV.prefs.get(),
        saverOn: GV.prefs.saverActive(),
        tts: GV.tts.state(),
        init: function () {
          var self = this;
          // Was the last press a pointer on an "Aa" button? (Clicking one moves focus onto it: that
          // must not close the panel before its own click toggles it. A keyboard Tab onto one must.)
          document.addEventListener("pointerdown", function (e) {
            self._ptrTrigger = !!(e.target && e.target.closest && e.target.closest('[aria-controls="gvlv-panel"]'));
          }, true);
          document.addEventListener("keydown", function () { self._ptrTrigger = false; }, true);
          window.addEventListener("gvlv:prefs", function (e) { self.p = Object.assign({}, e.detail); self.saverOn = GV.prefs.saverActive(); });
          GV.tts.on(function (s) {
            // the end of the page (or Stop elsewhere) turns off Back, Next and Stop: keyboard focus on one of
            // them goes to the main button, never to the page's start
            var a = document.activeElement, m = self.$refs.ttsMain;
            if (s.state === "idle" && a && a !== m && m && a.closest && a.closest(".gvlv-read") && self.$root.contains(a)) m.focus({ preventScroll: true });
            self.tts = s;
          });
          this.$watch("$store.gvlv.open", function (v) {
            if (!v) return;
            self.p = GV.prefs.get(); self.saverOn = GV.prefs.saverActive();
            // The focus goes in once the panel is SHOWN: x-show (no transition) shows it in the next animation frame,
            // while $nextTick runs on a timer — first in Chrome, but in Safari (and often Firefox) the timer came
            // first, focus() went to a control still display:none and did nothing, and Tab then walked the page behind
            // the open panel (round 50). So: each frame, until the panel has a box (10 frames at most).
            var tries = 0;
            (function go() {
              if (!Alpine.store("gvlv").open) return;
              if (!self.$root.getClientRects().length && ++tries < 10) { requestAnimationFrame(go); return; }
              var first = self.tts.state !== "idle" ? self.$refs.ttsMain : self.$root.querySelector('input[name="gvlv-text"]:checked');
              (first || self.$root).focus({ preventScroll: true });
            })();
          });
        },
        set: function (k, v) { var o = {}; o[k] = v; GV.prefs.set(o); },
        reset: function () {
          GV.prefs.reset();
          GV.announce(this.$root.getAttribute("data-reset-done"));
          // Reset is now disabled (nothing left to reset): keep focus in the panel
          var r = this.$root.querySelector('input[name="gvlv-text"][value="100"]');
          if (r) r.focus();
        },
        close: function (refocus) {
          var s = Alpine.store("gvlv"), a = document.activeElement;
          var inside = a && this.$root.contains(a);
          s.open = false;
          if (!(refocus || inside)) return;
          var t = s.trigger;
          if (!t || t.offsetParent === null) {
            t = [].slice.call(document.querySelectorAll('.gvlv-trigger, .site-menu-btn')).filter(function (b) { return b.offsetParent !== null; })[0];
          }
          if (t) t.focus({ preventScroll: true });
        },
        onEscape: function (e) {
          if (!Alpine.store("gvlv").open) return;
          var a = document.activeElement;
          if (a && a.closest && a.closest("#mobile-drawer")) return;
          e.preventDefault();
          this.close(!a || a === document.body || this.$root.contains(a));
        },
        onOutside: function (e) {
          if (!Alpine.store("gvlv").open) return;
          if (e.target && e.target.closest && e.target.closest('[aria-controls="gvlv-panel"]')) return;
          this.close(false);
        },
        onFocusOut: function (e) {
          var to = e.relatedTarget;
          if (!Alpine.store("gvlv").open || !to || this.$root.contains(to)) return;
          // Focus left the panel: close it, so it never hides the focused control (WCAG 2.4.11) — even
          // when that control is another "Aa" button reached with Tab (the Accessibility page has one
          // right after the panel). A pointer press on an "Aa" button is left to that button's click.
          if (this._ptrTrigger && to.closest && to.closest('[aria-controls="gvlv-panel"]')) return;
          this.close(false);
        },
        // Read aloud. On a phone the panel covers the page, so once reading starts it closes (focus back
        // on the button that opened it) and the read-aloud bar at the bottom (gvlvTtsBar) takes over.
        ttsToggle: function () {
          var starting = this.tts.state !== "playing";
          GV.tts.toggle();
          var phone = false;
          try { phone = window.matchMedia("(max-width: 39.99rem)").matches; } catch (e) {}
          if (starting && phone && GV.tts.state().state === "playing") this.close(true);
        },
        ttsStop: function () { GV.tts.stop(); var m = this.$refs.ttsMain; if (m) m.focus(); },
        ttsPrev: function () { GV.tts.prev(); },
        ttsNext: function () { GV.tts.next(); },
        statusText: function () {
          var s = this.tts, el = this.$root, sec = s.section || el.getAttribute("data-read-top");
          if (s.empty) return el.getAttribute("data-read-empty");
          if (s.state === "playing") return el.getAttribute("data-read-now").replace("{section}", sec);
          if (s.state === "paused") return el.getAttribute("data-read-paused").replace("{section}", sec);
          if (s.done) return el.getAttribute("data-read-done");
          return "";
        },
      };
    });

    /* The read-aloud bar (partials/comfort-panel.njk, areas/access.css .tts-bar): while the page is
       being read (or paused) and the panel is closed, a small bar at the bottom says what is being
       read and has Back, Pause / Resume, Next and Stop — so reading is never left running with no
       control in sight (phones close the panel when reading starts). While it is shown <html> gets
       .tts-bar-on and --tts-h (its height): the page keeps that room at its end and keyboard focus
       is never left under it (scroll-padding-bottom). */
    Alpine.data("gvlvTtsBar", function () {
      return {
        tts: GV.tts.state(),
        init: function () {
          var self = this;
          GV.tts.on(function (s) {
            // the bar goes away at the end of the page too: keyboard focus in it goes to the visible "Aa" button
            if (s.state === "idle" && self.$root.contains(document.activeElement)) self.refocus();
            self.tts = s;
          });
          if (window.ResizeObserver) new ResizeObserver(function () { self.measure(); }).observe(this.$root);
        },
        visible: function () { return this.tts.state !== "idle" && !Alpine.store("gvlv").open; },
        measure: function () {
          var root = document.documentElement, on = this.visible(), h = on ? Math.ceil(this.$root.getBoundingClientRect().height) : 0;
          root.classList.toggle("tts-bar-on", !!h);
          if (h) root.style.setProperty("--tts-h", h + "px"); else root.style.removeProperty("--tts-h");
        },
        sync: function () { var self = this; this.visible(); this.$nextTick(function () { self.measure(); }); },
        text: function () {
          var el = this.$root, sec = this.tts.section || el.getAttribute("data-read-top");
          return el.getAttribute(this.tts.state === "paused" ? "data-read-paused" : "data-read-now").replace("{section}", sec);
        },
        toggle: function () { GV.tts.toggle(); },
        prev: function () { GV.tts.prev(); },
        next: function () { GV.tts.next(); },
        stop: function () {
          GV.tts.stop();
          this.refocus();
        },
        // the bar goes away with the button that had focus: put it on the visible "Aa" button
        refocus: function () {
          var t = [].slice.call(document.querySelectorAll(".gvlv-trigger, .site-menu-btn")).filter(function (b) { return b.offsetParent !== null; })[0];
          if (t) t.focus({ preventScroll: true });
        },
      };
    });

    /* Header: transparent (white text) over the dark page hero, solid once scrolled.
       A page without a hero (no ui.pageHero) — or <body data-header="solid"> — gets the
       solid header from the start, so its white text never sits on the light page. */
    Alpine.data("siteHeader", function () {
      return {
        solid: false, drawer: false, comfortNext: false, theme: document.documentElement.getAttribute("data-theme") || "light",
        force: document.body.getAttribute("data-header") === "solid" || !document.querySelector("[data-gv-hero], .page-hero, #homeHero"),
        init: function () {
          var self = this;
          var onScroll = function () { self.solid = self.force || window.scrollY > 24; };
          onScroll();
          window.addEventListener("scroll", onScroll, { passive: true });
          /* The phone/tablet menu is a modal dialog (it is teleported to <body>, see header.njk):
             while it is open the page can't scroll, everything behind it is inert (no Tab, no
             screen-reader browsing), and focus starts on its Close button. On close, focus goes
             back to the Menu button.
             Since round 35 the page behind is locked a moment AFTER the drawer opens: in the frame that
             first paints the drawer, then on the next task (requestAnimationFrame → setTimeout 0).
             Setting overflow on <html> and `inert` on every child of <body> in the tap itself made the
             browser restyle and lay out the whole page right then — Alpine's @click.outside (the desktop
             dropdowns, header.njk) reads offsetWidth in the same click — so the menu took 220–340 ms to
             open on a phone (390 px, 4× CPU: "needs improvement" for INP); now 50–90 ms. Meanwhile (about
             one frame) the drawer's full-screen backdrop takes every tap and focus is already in the
             drawer (its Close button, through $nextTick; the drawer itself is never inert). A close before
             the lock has run cancels it (and `if (self.drawer)` in it checks again). Closing stays
             synchronous: the page is not inert any more by the time focus goes back to the Menu button. */
          var inerted = [], lockFrame = 0, lockTimer = 0;
          var lockPage = function () {
            lockFrame = 0; lockTimer = 0;
            if (!self.drawer) return;
            document.documentElement.style.overflow = "hidden";
            setInert(true);
          };
          var setInert = function (on) {
            if (!on) { inerted.forEach(function (el) { el.inert = false; }); inerted = []; return; }
            var dlg = document.getElementById("mobile-drawer");
            Array.prototype.forEach.call(document.body.children, function (el) {
              if (el === dlg || (dlg && el.contains(dlg)) || el.tagName === "SCRIPT" || el.tagName === "TEMPLATE" || el.hasAttribute("data-gv-live") || el.inert) return;
              el.inert = true; inerted.push(el);
            });
          };
          /* Back (Android's back gesture or button) closes the open drawer instead of leaving the page (since round 50):
             a CloseWatcher while it is open, where the browser has one (Chrome on Android — where Back matters; it
             takes Escape too, like the drawer's own key). Never a history entry: Search, Documents and Published writers
             re-read the address on popstate. Elsewhere Back leaves the page, as before. */
          var watcher = null;
          this.$watch("drawer", function (v) {
            if (lockFrame) cancelAnimationFrame(lockFrame);
            if (lockTimer) clearTimeout(lockTimer);
            lockFrame = lockTimer = 0;
            if (v) {
              lockFrame = requestAnimationFrame(function () { lockFrame = 0; lockTimer = setTimeout(lockPage, 0); });
              self.$nextTick(function () { var c = self.$refs.drawerClose; if (c) c.focus({ preventScroll: true }); });
              if (window.CloseWatcher && !watcher) {
                try {
                  watcher = new window.CloseWatcher();
                  watcher.onclose = function () { watcher = null; self.drawer = false; };
                } catch (e) { watcher = null; }
              }
            } else {
              if (watcher) { var w = watcher; watcher = null; try { w.destroy(); } catch (e) { /* gone already */ } }
              document.documentElement.style.overflow = "";
              setInert(false);
              var b = self.$refs.menuBtn, a = document.activeElement;
              // Only when focus would otherwise be lost (it was in the drawer, now hidden) and the
              // Menu button is still shown (below xl).
              if (b && b.offsetParent !== null && (!a || a === document.body || a.closest("#mobile-drawer"))) b.focus({ preventScroll: true });
              if (self.comfortNext) { self.comfortNext = false; window.Alpine.store("gvlv").show(b); }
            }
          });
          /* The drawer is hidden by CSS once the desktop nav shows (xl, 1280px — later with larger
             text: areas/access.css). If the window grows past that while it is open (tablet
             rotation, a widened window) or the text gets smaller, close it so the page isn't left
             scroll-locked and inert behind a menu nobody can see. The Menu button is shown exactly
             while the drawer can be, so its visibility is the test. */
          var onWide = function () {
            var b = self.$refs.menuBtn;
            if (self.drawer && b && b.offsetParent === null) self.drawer = false;
          };
          window.addEventListener("resize", onWide, { passive: true });
          window.addEventListener("gvlv:prefs", function () { requestAnimationFrame(onWide); });
          /* Light / dark follows the site's other open tabs and windows (the installed app's too): the moon / sun
             button there saves "gvlv-theme" (toggleTheme below) and this page hears of it through a "storage"
             event — like the reading settings, GV.prefs. A page brought back by Back / Forward from the browser's
             page cache re-reads it too: base.njk's head script only ran when it first loaded. A cleared storage
             (key null) is a first visit again: light. This only ever READS the key, never writes it, so two open
             tabs can't keep answering each other. pwa.js keeps the address-bar colour in step with data-theme. */
          var followTheme = function () {
            var t = null;
            try { t = localStorage.getItem("gvlv-theme"); } catch (e) {}
            t = t === "dark" ? "dark" : "light";
            self.theme = t;
            document.documentElement.setAttribute("data-theme", t);
          };
          window.addEventListener("storage", function (e) { if (e.key === "gvlv-theme" || e.key === null) followTheme(); });
          window.addEventListener("pageshow", function (e) { if (e.persisted) followTheme(); });
        },
        /* The drawer's "Aa" button: close the drawer, then open the settings panel; Escape in the
           panel brings focus back to the Menu button. */
        openComfort: function () {
          this.comfortNext = true; // the drawer watcher opens it once the page behind is no longer inert
          this.drawer = false;
        },
        toggleTheme: function () {
          this.theme = this.theme === "dark" ? "light" : "dark";
          document.documentElement.setAttribute("data-theme", this.theme);
          // "gvlv-theme": our own key (on the github.io address the origin was shared by every Pages
          // project, and a bare "theme" is a common key there; it stays with the custom domain). base.njk
          // reads it before the first paint.
          try { localStorage.setItem("gvlv-theme", this.theme); } catch (e) {}
        },
      };
    });

    /* Desktop Committee / Service dropdowns (header.njk). Escape closes the menu and, when focus
       was inside it, puts focus back on its button; tabbing out of it closes it. A focus loss
       with no new target (a click on a blank spot, or Safari not focusing a clicked link) is
       left to @click.outside, so a mouse click on a menu link is never swallowed. */
    Alpine.data("navMenu", function () {
      return {
        open: false,
        onEscape: function () {
          if (!this.open) return;
          var inside = this.$root.contains(document.activeElement);
          this.open = false;
          if (inside && this.$refs.btn) this.$refs.btn.focus();
        },
        onFocusOut: function (e) {
          if (this.open && e.relatedTarget && !this.$root.contains(e.relatedTarget)) this.open = false;
        },
      };
    });

    /* Live countdown: x-data="countdown('2026-10-21T00:00:00Z')" */
    Alpine.data("countdown", function (iso) {
      return {
        target: new Date(iso).getTime(), d: 0, h: 0, m: 0, s: 0, live: false, done: false,
        init: function () { this.tick(); var self = this; this._t = setInterval(function () { self.tick(); }, 1000); },
        destroy: function () { clearInterval(this._t); },
        tick: function () {
          var diff = Math.max(0, this.target - Date.now());
          this.done = diff === 0;
          this.d = Math.floor(diff / 864e5); this.h = Math.floor((diff % 864e5) / 36e5);
          this.m = Math.floor((diff % 36e5) / 6e4); this.s = Math.floor((diff % 6e4) / 1e3);
        },
        pad: function (n) { return String(n).padStart(2, "0"); },
      };
    });

    /* Generic client-side filter for lists rendered at build time:
       <div x-data="filterList()"> <button @click="set('kind','pdf')">…  <li x-show="match($el)" data-kind="pdf" data-text="…"> */
    Alpine.data("filterList", function (initial) {
      return {
        q: "", f: Object.assign({}, initial || {}),
        set: function (k, v) { this.f[k] = this.f[k] === v ? "" : v; },
        is: function (k, v) { return (this.f[k] || "") === v; },
        match: function (el) {
          for (var k in this.f) { if (this.f[k] && (el.dataset[k] || "").split(" ").indexOf(this.f[k]) === -1) return false; }
          if (this.q) { var t = (el.dataset.text || el.textContent || "").toLowerCase(); var terms = this.q.toLowerCase().split(/\s+/); for (var i = 0; i < terms.length; i++) if (t.indexOf(terms[i]) === -1) return false; }
          return true;
        },
      };
    });
  });

  /* ---------------- service words: the glossary's dotted terms (eleventy/filters/glossary.js gloss) ----------------
     The build marks a word's first appearance as <abbr class="gl-term" data-gl title="Its name: its meaning">GVR</abbr>
     (the browser's own tooltip, on hover, without JavaScript). Here each becomes a disclosure that works with a tap and
     the keyboard: a button (its name: the word itself, as written — the abbr inside it) that shows and hides the
     definition, a note right after it in the page (so a screen reader reads it next; aria-controls / aria-expanded say
     so). The note is drawn under the word, fixed to the window (main.css .gl-pop: never clipped by the hero, never past
     the screen's edge; it follows its word as the page scrolls). One open at a time; Escape, a tap elsewhere or resizing close it — Escape puts the
     focus back on the word. A mark inside a link or a button stays a plain <abbr> (a button may not sit in a control). */
  var glN = 0;
  GV.glossary = function (root) {
    (root || document).querySelectorAll("abbr[data-gl]").forEach(function (ab) {
      ab.removeAttribute("data-gl");
      var def = ab.getAttribute("title");
      if (!def || ab.closest("a, button, summary, label")) return;
      var id = "gl-def-" + (++glN);
      var btn = document.createElement("button"), pop = document.createElement("span");
      btn.type = "button";
      btn.className = "gl-btn";
      btn.setAttribute("aria-expanded", "false");
      btn.setAttribute("aria-controls", id);
      pop.id = id;
      pop.className = "gl-pop";
      pop.setAttribute("role", "note");
      pop.hidden = true;
      pop.textContent = def;
      ab.removeAttribute("title");
      ab.parentNode.insertBefore(btn, ab);
      btn.appendChild(ab);
      btn.parentNode.insertBefore(pop, btn.nextSibling);
    });
  };
  function glPlace(btn, pop) {
    var r = btn.getBoundingClientRect(), vw = document.documentElement.clientWidth, pad = 12;
    var w = Math.min(320, vw - 2 * pad);
    pop.style.width = w + "px";
    pop.style.left = Math.max(pad, Math.min(r.left, vw - w - pad)) + "px";
    pop.style.top = (r.bottom + 6) + "px";
    // no room under the word: above it
    var h = pop.offsetHeight;
    if (r.bottom + 6 + h > window.innerHeight - pad && r.top - 6 - h > pad) pop.style.top = (r.top - 6 - h) + "px";
  }
  function glClose(except) {
    document.querySelectorAll(".gl-btn[aria-expanded='true']").forEach(function (b) {
      if (b === except) return;
      b.setAttribute("aria-expanded", "false");
      var p = document.getElementById(b.getAttribute("aria-controls"));
      if (p) p.hidden = true;
    });
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest(".gl-btn");
    if (!b) { if (!(e.target.closest && e.target.closest(".gl-pop"))) glClose(null); return; }
    var p = document.getElementById(b.getAttribute("aria-controls"));
    if (!p) return;
    var open = b.getAttribute("aria-expanded") !== "true";
    glClose(b);
    b.setAttribute("aria-expanded", open ? "true" : "false");
    p.hidden = !open;
    if (open) glPlace(b, p);
  });
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    var b = document.querySelector(".gl-btn[aria-expanded='true']");
    if (b) { glClose(null); b.focus(); }
  });
  // scrolling carries the note along with its word (and closes it once the word has left the window)
  window.addEventListener("scroll", function () {
    var b = document.querySelector(".gl-btn[aria-expanded='true']"), p = b && document.getElementById(b.getAttribute("aria-controls"));
    if (!p) return;
    var r = b.getBoundingClientRect();
    if (r.bottom < 0 || r.top > window.innerHeight) glClose(null); else glPlace(b, p);
  }, { passive: true });
  // a new width (a phone turned, a window resized) closes it; a new height alone does not — a phone's address bar
  // showing or hiding as the page scrolls is one: the note is placed again by its word
  var glWidth = window.innerWidth;
  window.addEventListener("resize", function () {
    if (window.innerWidth !== glWidth) { glWidth = window.innerWidth; glClose(null); return; }
    var b = document.querySelector(".gl-btn[aria-expanded='true']"), p = b && document.getElementById(b.getAttribute("aria-controls"));
    if (p) glPlace(b, p);
  });

  /* ---------------- folded answers on paper (since round 50) ----------------
     A closed <details> prints only its summary: /contribute/'s questions without their answers, About's "How to use
     it at a booth", the shop's volume prices. The stylesheet opens these on paper (::details-content); a browser
     without ::details-content (Firefox, Safari before 18.4) gets them opened for the printout here and closed again
     after it — only the ones that were closed, so the page is left as the visitor had it. */
  (function () {
    // (the booth's how-to class spelled in two parts: tests/test_page_weight.py reads an area's class prefix in a script
    // as "this page uses that area's stylesheet", and app.js is on every page)
    var FOLDS = ["read-faq", "read-more", "gvb" + "-how", "shop-vol"].map(function (c) { return "details." + c + ":not([open])"; }).join(", ");
    var opened = [], cssDoes = false;
    try { cssDoes = !!(window.CSS && CSS.supports && CSS.supports("selector(::details-content)")); } catch (e) { /* no */ }
    if (cssDoes || !window.addEventListener) return;
    window.addEventListener("beforeprint", function () {
      opened = [].slice.call(document.querySelectorAll(FOLDS));
      opened.forEach(function (d) { d.setAttribute("open", ""); });
    });
    window.addEventListener("afterprint", function () {
      opened.forEach(function (d) { d.removeAttribute("open"); });
      opened = [];
    });
  })();

  /* ---------------- progressive enhancements ---------------- */
  function enhance() {
    // The glossary's dotted terms become buttons that open their definition (GV.glossary, above)
    GV.glossary();
    // The status live region exists from page load, so its first message is announced.
    liveRegion();
    // The committee sub-nav (the committee pages, the Games hub and every game's page: there the games' row too): the
    // current tab in view, the fades
    centerSubnavs();
    // Show build/update times in the visitor's local time
    document.querySelectorAll("time[data-local-time]").forEach(function (el) {
      var d = el.getAttribute("datetime"); if (!d) return;
      el.textContent = GV.fmtDate(d, { month: "short", day: "numeric", year: "numeric", hour: "numeric", minute: "2-digit", timeZone: undefined });
      el.title = GV.relative(d);
    });
    // ("" for a date it cannot read: the build's own text stays)
    document.querySelectorAll("time[data-relative]").forEach(function (el) {
      var d = el.getAttribute("datetime"), r = d ? GV.relative(d) : "";
      if (r) el.textContent = r;
    });
    // Copy buttons: <button data-copy="text">
    document.addEventListener("click", function (e) {
      var b = e.target.closest("[data-copy]");
      if (b) { e.preventDefault(); GV.copy(b.getAttribute("data-copy"), b); }
      var s = e.target.closest("[data-share]");
      if (s) { e.preventDefault(); GV.share({ title: s.getAttribute("data-share-title") || document.title, text: s.getAttribute("data-share-text") || "", url: s.getAttribute("data-share") || location.href }, s); }
    });
    // Language switch keeps the #hash and ?query
    document.querySelectorAll("[data-lang-switch]").forEach(function (a) {
      a.addEventListener("click", function () { if (location.hash || location.search) a.href = a.href.split(/[?#]/)[0] + location.search + location.hash; });
    });
    // Things whose time has passed or come (GV.expire): now, every minute, and when the page is shown again
    // (a tab brought back to the front, or a page restored by the Back button)
    if (document.querySelector("[data-gv-expire], [data-gv-expire-list], [data-gv-expire-count], [data-gv-from]")) {
      GV.expire();
      setInterval(function () { GV.expire(); }, 60000);
      document.addEventListener("visibilitychange", function () { if (document.visibilityState === "visible") GV.expire(); });
      window.addEventListener("pageshow", function (e) { if (e.persisted) GV.expire(); });
    }
    // The next committee meeting's lines (GV.meetingLines): the same moments
    if (document.querySelector("[data-gv-meeting]")) {
      GV.meetingLines();
      setInterval(function () { GV.meetingLines(); }, 60000);
      document.addEventListener("visibilitychange", function () { if (document.visibilityState === "visible") GV.meetingLines(); });
      window.addEventListener("pageshow", function (e) { if (e.persisted) GV.meetingLines(); });
    }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", enhance); else enhance();
})();
