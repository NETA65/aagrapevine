/* Central time: the site's ONE time-zone helper, for the build AND the browser.
     the build (Node.js)   import { zoneInstant, … } from "eleventy/central-time.js" — eleventy.config.js sets its
                           zone from config/site.yml site.timezone (America/Chicago) when it loads
     the browser           /assets/js/central-time.js → window.GVTime, made from this file by
                           src/pages/central-time.11ty.js (the same code, without the `export` line and the parts
                           between a "// (build only: …)" line and a "// (build only: end)" line — toDate and
                           spansDays, which no page script calls: the file comes with every page) and loaded
                           right before app.js; its zone is window.SITE.tz (base.njk: site.timezone)
   The Area meets, and every date on the site is shown, in Central time; the weekly open meetings are hosted in
   Eastern time — any IANA zone name works.
   Written for old browsers too (var and function; no arrow functions, ?? or ?.). A zone's offset is worked out
   from the wall clock Intl gives for an instant (formatToParts: year … second), never from a written "GMT-5":
   an iPhone on iOS 15.3 or older has no timeZoneName "shortOffset" (the committee meeting showed an hour late
   there in daylight-saving months), and a browser without formatToParts gets the same parts from format().
   No fixed −6 hours anywhere: a browser without time zones gets null / NaN, and its caller keeps the build's own
   text.
     zone() / setZone(tz)        the site's zone; an unknown name leaves it as it was → the zone
     isZone(tz)                  a zone name this JavaScript knows
     zoneParts(ms, tz)           the wall clock of an instant in a zone: { y, mo (0–11), d, h (0–23), mi, s } or null
     offsetMinutes(ms, tz)       the zone's offset from UTC at that instant (Central: −300 in summer, −360 in winter)
     zoneInstant(y, mo, d, h, mi, tz)  a wall-clock date and time in a zone → the instant (ms); month and day may
                                 run over (Date.UTC rolls them). The offset is looked up on both sides of the day
                                 and each answer is checked against it, so a time after the clocks change on that
                                 very day is right (a single look used the offset from before the change: 3:30 AM
                                 on the spring Sunday came out as 4:30 AM). A time the clocks pass twice (1:30 AM
                                 on the autumn Sunday) is the first one; one they skip (2:30 AM in spring) is read
                                 with the offset from before the change: 3:30 AM daylight time
     wallInstant("2026-10-21", "19:00", tz)  the same from text → ms, NaN when either cannot be read
     clock("19:00")              [19, 0]; null unless "H:MM" / "HH:MM" (24 h)
     ymdOf(ms, tz)               "YYYY-MM-DD" of an instant in the zone ("" without one): THE way the site turns an
                                 instant into its Central day, in the build and in the browser — never an "en-CA" Intl
                                 format, whose shape a browser may change (Chrome 110 wrote "1/24/2023" for a while;
                                 tests/test_central_time.py OneHelper)
     toDate(v, tz)               a date from the data or a template → a Date (null when it is not one) — every date the
                                 build reads (eleventy.config.js toDate: fmtDate, isoDate, year and the area filters'
                                 helpers.toDate; committee.js, community.js and monthly.js too):
                                   "2026-10-21"         that day at noon UTC: the same calendar day in Central time (and
                                                        anywhere in the Americas), so a date-only value never prints as
                                                        the day before;
                                   "2026-10", "2026"    that month / year the same way (its 1st, January 1, at noon UTC)
                                                        — not midnight UTC, still the day before in Central time;
                                   "2026-10-21T19:00", "2026-10-21 19:00:00"  a date and time without a zone: wall-clock
                                                        time in the zone (Central), whatever zone the computer that
                                                        builds the site is in (GitHub's is UTC);
                                   an instant with its zone ("…Z", "…-05:00"), a Date, ms → that instant; a value that
                                                        cannot be read ("2026-13", "soon", true, "") → null
     nthWeekday(y, mo, wd, n)    the day of the month of its nth weekday (wd 0 = Sunday; n 1–5, or −1 = the last),
                                 null when the month has no such day (a 5th Wednesday)
     overnight(start, end)       an end earlier on the clock than the start that is the next morning: the event
                                 then lasts at most OVERNIGHT_MAX_HOURS ("22:00"–"01:00" → true; "19:00"–"08:00",
                                 13 hours, is a slip of the pen → false; "19:00"–"20:00" → false). "HH:MM" or [h, mi];
                                 the rule of scripts/sync/meeting.py overnight()
     spansDays(startYmd, endYmd, ms, allDay)  an event over several days (an Area assembly, Fri–Sun): its first and
                                 last Central days differ, and it is all-day or lasts (ms) more than
                                 MULTI_DAY_MIN_HOURS. A timed event that only runs past midnight (8 PM – 1 AM, 5 hours)
                                 is one evening, on the day it starts. THE rule of /events/, the event pages, Home,
                                 What's New and the monthly toolkit (its pages, posters and messages), so no two of
                                 them show one event as two days and one day
     ruleDate(y, mo, rule, tz)   a monthly meeting's date in a month: rule { weekday 0–6, n, start "HH:MM", end,
                                 skip ["YYYY-MM-DD"], starts "YYYY-MM-DD" (optional: the first date) } (the
                                 countdown's shape: src/_data/meeting.js `rule`, committee.js cmRuleObj) → { ymd,
                                 start, end } (ms) or null (no such day, a skipped date, a date before `starts`).
                                 An overnight end is on the next day ("22:00"–"01:00" ends at 1 AM the next
                                 morning); no end, or one not after the start: one hour (the site's rule)
     timeRange(a, b, locale, tz, opts)  "7:00 – 8:00 PM CDT" (Intl formatRange); a time that ends after midnight
                                 "7:00 PM – 1:00 AM CST" — never the numeric dates Intl writes into a range over two
                                 days ("12/31/2026, 7:00 PM – 1/1/2027, 12:00 AM"); one that runs into the next day
                                 for more than OVERNIGHT_MAX_HOURS says the day at both ends, so its end never reads
                                 as earlier than its start ("Fri, Oct 2, 7:00 PM – Sat, Oct 3, 12:00 PM CDT"). The
                                 zone is said once, or at both ends when they differ — the night the clocks change,
                                 also on one day ("1:00 AM CST – 3:00 AM CDT"). opts: more Intl options for each end
                                 ({ weekday: "short" }). Spanish "p.m." is left to the caller's esMeridiem
     icsSequence(ms)             an iCalendar SEQUENCE for a file made at that moment: whole minutes since
                                 2026-01-01 UTC. Every .ics the site writes (the /events.ics feeds, the weekly open
                                 meetings' files, the browser's "Add to calendar" downloads) keeps an event's UID
                                 and gives it this number, so a newer file always counts as the newer version and a
                                 calendar app takes a changed time or place (a number made from the event's own
                                 details could come out lower after a change, and the change would be ignored).
     icsAlarm(title, allDay)     the ONE reminder an event gets in the site's calendar files (RFC 5545 VALARM,
                                 ACTION:DISPLAY) → its content lines, to fold and join like the event's own: an hour
                                 before a timed event (TRIGGER:-PT1H); for an all-day one — a story deadline, an
                                 assembly — 9 AM the day before (TRIGGER:-PT15H: 15 hours before the start of its
                                 day, which a calendar app reads in its own zone — Apple Calendar's own "1 day
                                 before at 9 AM"). Written by committee.js buildIcs when asked (the month files,
                                 /deadlines.ics — never the big /events.ics feeds: a subscriber would get ninety
                                 alarms) and weeklyIcs, and in the browser by app.js GV.icsText (every "Add to
                                 calendar → .ics file" download). Google Calendar ignores it (the pages say so).
     alarmText(title)            the reminder's words: the event's title alone — never its description, where the
                                 Zoom link, meeting ID and passcode are — and a title that carries a link, a
                                 passcode or a meeting ID loses them: the link; the word that names the passcode or
                                 the ID ("Passcode", "contraseña", "clave", "código de acceso", "ID de la reunión",
                                 since round 39 "code" and "Meet code"), the few small words after it ("de Zoom",
                                 "de Meet", "is", ":") and the value itself (a passcode: 4 characters or more with a
                                 digit, never a year alone; an ID: 8 digits or more; a Google Meet code,
                                 "rva-tmst-vdb"). The same word without such a value is an ordinary word and stays
                                 ("Conceptos clave del servicio", "El código de la calle", "Code of Conduct"). A
                                 meeting ID right after "Zoom" goes and the word stays ("Junta (Zoom: 87120368287)" →
                                 "Junta (Zoom)"); a Meet code on its own goes too, in a title that says "Meet"
                                 (lower-case letters, 3-4-3: a hyphenated word with a capital, "Fun-Fest-Day", stays,
                                 and so do "one-year-old" and "one-time-use" in a title without "Meet" — a bare code
                                 there stays too, the price of it); what is left of a "(…)" closes again or goes.
                                 "NETA 65" when nothing is left. */

var DEFAULT_ZONE = "America/Chicago";
var OVERNIGHT_MAX_HOURS = 12;            // scripts/sync/meeting.py OVERNIGHT_MAX_HOURS
var ZONE = DEFAULT_ZONE;
var SEQ_EPOCH = Date.UTC(2026, 0, 1);
var FMT = {};

function has(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }
function pad(n) { return (n < 10 ? "0" : "") + n; }

// One formatter per zone (null for a name Intl does not know). hour12: false is understood by every browser
// (hourCycle is newer); the hour it gives for midnight can be "24", and a browser that ignores it says "PM".
function formatter(tz) {
  var key = String(tz || "");
  if (!key) return null;
  if (!has(FMT, key)) {
    var f = null;
    try {
      f = new Intl.DateTimeFormat("en-US", { timeZone: key, hour12: false, year: "numeric", month: "numeric",
        day: "numeric", hour: "numeric", minute: "numeric", second: "numeric" });
    } catch (e) {
      f = null;
    }
    FMT[key] = f;
  }
  return FMT[key];
}

function isZone(tz) { return !!formatter(tz); }
function zone() { return ZONE; }
function setZone(tz) {
  if (tz && isZone(tz)) ZONE = String(tz);
  return ZONE;
}

function zoneParts(ms, tz) {
  var f = formatter(tz || ZONE), t = Number(ms), p = {};
  if (!f || !isFinite(t)) return null;
  try {
    if (typeof f.formatToParts === "function") {
      var parts = f.formatToParts(new Date(t));
      for (var i = 0; i < parts.length; i++) p[parts[i].type] = parts[i].value;
    } else {
      // "10/21/2026, 19:00:00"
      var m = /(\d+)\D+(\d+)\D+(\d+)\D+(\d+)\D+(\d+)\D+(\d+)/.exec(f.format(new Date(t)));
      if (m) p = { month: m[1], day: m[2], year: m[3], hour: m[4], minute: m[5], second: m[6] };
    }
  } catch (e) {
    return null;
  }
  var h = Number(p.hour);
  if (p.dayPeriod) h = (h % 12) + (/^p/i.test(p.dayPeriod) ? 12 : 0);
  var o = { y: Number(p.year), mo: Number(p.month) - 1, d: Number(p.day), h: h % 24, mi: Number(p.minute), s: Number(p.second) || 0 };
  return isNaN(o.y) || isNaN(o.mo) || isNaN(o.d) || isNaN(o.h) || isNaN(o.mi) ? null : o;
}

// The zone's offset at an instant, in ms (wall clock − UTC)
function offsetMs(ms, tz) {
  var p = zoneParts(ms, tz);
  return p ? Date.UTC(p.y, p.mo, p.d, p.h, p.mi, p.s) - Math.floor(ms / 1000) * 1000 : NaN;
}
function offsetMinutes(ms, tz) {
  var o = offsetMs(Number(ms), tz);
  return isNaN(o) ? NaN : Math.round(o / 60000);
}

function zoneInstant(y, mo, d, h, mi, tz) {
  var guess = Date.UTC(y, mo, d, h || 0, mi || 0);
  if (isNaN(guess)) return NaN;
  // the zone's offset a day before and a day after: the same, except around a change of the clocks
  var before = offsetMs(guess - 864e5, tz), after = offsetMs(guess + 864e5, tz);
  if (isNaN(before) || isNaN(after)) return NaN;
  var early = guess - before, late = guess - after;
  if (before === after) return early;
  // the reading whose offset is right at its own instant: both on the night the clocks go back (the first
  // wins), neither for a time they skip (read with the offset from before the change)
  var okEarly = offsetMs(early, tz) === before, okLate = offsetMs(late, tz) === after;
  return okEarly && okLate ? Math.min(early, late) : okLate ? late : early;
}

function clock(s) {
  var m = /^\s*(\d{1,2}):(\d{2})(?!\d)/.exec(s === null || s === undefined ? "" : String(s));
  if (!m) return null;
  var h = Number(m[1]), mi = Number(m[2]);
  return h < 24 && mi < 60 ? [h, mi] : null;
}

function wallInstant(ymd, hm, tz) {
  var d = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(ymd || "")), c = clock(hm);
  return d && c ? zoneInstant(Number(d[1]), Number(d[2]) - 1, Number(d[3]), c[0], c[1], tz) : NaN;
}

function ymdOf(ms, tz) {
  var p = zoneParts(ms, tz);
  return p ? p.y + "-" + pad(p.mo + 1) + "-" + pad(p.d) : "";
}

// (build only: no page script reads the data's dates — the browser copy leaves this out)
function toDate(v, tz) {
  if (!v || typeof v === "boolean") return null;
  if (v instanceof Date) return isNaN(v.getTime()) ? null : v;
  if (typeof v === "string") {
    var s = v.replace(/^\s+|\s+$/g, "");
    var m = /^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?$/.exec(s);
    if (m) {
      var y = Number(m[1]), mo = Number(m[2] || 1), d = Number(m[3] || 1), day = new Date(Date.UTC(y, mo - 1, d, 12));
      return day.getUTCMonth() === mo - 1 && day.getUTCDate() === d ? day : null;
    }
    m = /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})(?::(\d{2})(?:\.(\d{1,3})\d*)?)?$/.exec(s);
    if (m) {
      mo = Number(m[2]);
      d = Number(m[3]);
      var h = Number(m[4]), mi = Number(m[5]);
      if (mo < 1 || mo > 12 || d < 1 || d > 31 || h > 23 || mi > 59) return null;
      var t = zoneInstant(Number(m[1]), mo - 1, d, h, mi, tz || ZONE) + Number(m[6] || 0) * 1000 + Number(((m[7] || "") + "00").slice(0, 3));
      return isFinite(t) ? new Date(t) : null;
    }
  }
  var o = new Date(v);
  return isNaN(o.getTime()) ? null : o;
}
// (build only: end)

function nthWeekday(y, mo, weekday, n) {
  var dim = new Date(Date.UTC(y, mo + 1, 0)).getUTCDate();
  if (n === -1) return dim - ((new Date(Date.UTC(y, mo, dim)).getUTCDay() - weekday + 7) % 7);
  var day = 1 + ((weekday - new Date(Date.UTC(y, mo, 1)).getUTCDay() + 7) % 7) + (n - 1) * 7;
  return day >= 1 && day <= dim ? day : null;
}

function overnight(start, end, maxHours) {
  var s = typeof start === "object" && start ? start : clock(start), e = typeof end === "object" && end ? end : clock(end);
  if (!s || !e) return false;
  var a = s[0] * 60 + s[1], b = e[0] * 60 + e[1];
  return b < a && 24 * 60 - a + b <= (maxHours === undefined ? OVERNIGHT_MAX_HOURS : maxHours) * 60;
}

// (build only: the pages decide it when they are built — the browser copy leaves this out)
var MULTI_DAY_MIN_HOURS = 18;            // spansDays: longer than this, a timed event over two days is two days
function spansDays(startYmd, endYmd, ms, allDay) {
  return !!startYmd && !!endYmd && String(endYmd) > String(startYmd) && (!!allDay || Number(ms) > MULTI_DAY_MIN_HOURS * 3600e3);
}
// (build only: end)

// (the site's defaults: the 3rd Wednesday, 19:00)
function ruleDate(y, mo, rule, tz) {
  rule = rule || {};
  var base = new Date(Date.UTC(y, mo, 1));
  y = base.getUTCFullYear();
  mo = base.getUTCMonth();
  var wd = rule.weekday === undefined || rule.weekday === null || rule.weekday === "" ? 3 : Number(rule.weekday);
  var n = rule.n === undefined || rule.n === null || rule.n === "" ? 3 : Number(rule.n);
  if (!(wd >= 0 && wd <= 6) || !(n === -1 || (n >= 1 && n <= 5))) return null;
  var day = nthWeekday(y, mo, Math.floor(wd), Math.floor(n));
  if (!day) return null;
  var ymd = y + "-" + pad(mo + 1) + "-" + pad(day), skip = rule.skip || [];
  for (var i = 0; i < skip.length; i++) if (String(skip[i]).slice(0, 10) === ymd) return null;
  if (rule.starts && ymd < String(rule.starts).slice(0, 10)) return null;    // before the first date
  var s = clock(rule.start) || [19, 0], e = clock(rule.end);
  var start = zoneInstant(y, mo, day, s[0], s[1], tz);
  if (isNaN(start)) return null;
  // an overnight end is the next morning's wall clock (zoneInstant rolls the day over: DST-safe)
  var end = e ? zoneInstant(y, mo, day + (overnight(s, e) ? 1 : 0), e[0], e[1], tz) : NaN;
  return { ymd: ymd, start: start, end: end > start ? end : start + 3600e3 };
}

function timeRange(a, b, locale, tz, opts) {
  var A = Number(a instanceof Date ? a.getTime() : a), B = Number(b instanceof Date ? b.getTime() : b);
  var o = { hour: "numeric", minute: "2-digit", timeZone: tz || ZONE };
  for (var k in opts || {}) if (has(opts, k) && k !== "timeZoneName") o[k] = opts[k];
  try {
    o.timeZoneName = "short";
    var f = new Intl.DateTimeFormat(locale, o);
    if (!isFinite(A)) return "";
    if (!(B > A)) return f.format(A);
    // Intl's range names one zone: only when both ends have the same (not on the night the clocks change)
    var sameZone = zoneName(f, A) === zoneName(f, B);
    if (ymdOf(A, o.timeZone) === ymdOf(B, o.timeZone)) {
      if (sameZone && typeof f.formatRange === "function") return f.formatRange(A, B);
    } else if (B - A > OVERNIGHT_MAX_HOURS * 3600e3 && !has(o, "day")) {
      // more than a night (Friday 7 PM to Saturday noon): the day at both ends, or the end reads as before the start
      if (!has(o, "weekday")) o.weekday = "short";
      o.month = o.month || "short";
      o.day = "numeric";
      f = new Intl.DateTimeFormat(locale, o);
    }
    return (sameZone ? withoutZone(f, A) : f.format(A)) + " – " + f.format(B);
  } catch (e) {
    return "";
  }
}
function zoneName(f, ms) {
  try {
    var parts = f.formatToParts(new Date(ms));
    for (var i = 0; i < parts.length; i++) if (parts[i].type === "timeZoneName") return parts[i].value;
  } catch (e) { /* no formatToParts: the zone at both ends */ }
  return "";
}
// The same text without its zone ("Thu, 7:00 PM CST" → "Thu, 7:00 PM"), so both ends read alike
function withoutZone(f, ms) {
  try {
    var parts = f.formatToParts(new Date(ms)), out = "";
    for (var i = 0; i < parts.length; i++) {
      var next = parts[i + 1];
      if (parts[i].type === "timeZoneName" || (parts[i].type === "literal" && next && next.type === "timeZoneName")) continue;
      out += parts[i].value;
    }
    return out.replace(/^\s+|\s+$/g, "");
  } catch (e) {
    return f.format(ms);
  }
}

function icsSequence(ms) {
  var t = Number(ms instanceof Date ? ms.getTime() : ms);
  return isFinite(t) && t > SEQ_EPOCH ? Math.floor((t - SEQ_EPOCH) / 60000) : 0;
}

// links (with or without https://); a passcode's, a code's or a meeting ID's word, the small words after it ("de Zoom",
// "de Meet", "is", ":") and its value: a meeting ID's 8 digits or more ("871 2036 8287"), a Google Meet code
// ("rva-tmst-vdb"), or a run of 4 characters or more with a digit that is not a year ("clave de 1935", "clave de la
// sobriedad", "Code of Conduct" stay)
var SECRETS = /\b[a-z][\w+.-]*:\/\/[^\s"”)]+|\b[\w.-]+\.(?:us|com|org|net)\/[^\s"”)]*|\b(?:pass\s*code|password|pwd|c[oó]digo(?: de acceso)?|contrase[nñ]a|clave|(?:(?:google\s+)?meet\s+)?code|(?:meeting\s+)?id)\b(?:\s+(?:del?|of|for|the|la|el|is|es|zoom|google|meet|meeting|reuni[oó]n)\b)*\s*[:=#]?\s*(?:\d[\d -]{6,}\d|[a-z]{3}-[a-z]{4}-[a-z]{3}(?![\w-])|(?!(?:19|20)\d\d\b)(?=[\w@*!$%&+-]*\d)[\w@*!$%&+-]{4,})/gi;
// a meeting ID right after "Zoom" (9 to 11 digits: "Zoom 871 2036 8287", "Zoom: 87120368287"; the word stays) and a
// Google Meet code on its own in a title that says "Meet" (lower-case letters only: "Fun-Fest-Day" stays; without
// "Meet", "one-year-old" and "one-time-use" are words). (No lookbehind: old Safari has none.)
var ZOOM_ID = /\b(zoom)(?:\s*[:#]\s*|\s+)\d{3}[ -]?\d{3,4}[ -]?\d{3,4}(?!\d)/gi;
var MEET_CODE = /(^|[^\w-])[a-z]{3}-[a-z]{4}-[a-z]{3}(?![\w-])/g;
var MEET_WORD = /\bmeet\b/i;
// (what is left of a "(Zoom, passcode 1234)" closes again: "(Zoom)"; an empty "()" goes — also one that is empty only
// once the "," before its ")" went: "(ID …, passcode …)")
function alarmText(title) {
  var s = String(title || ""), was;
  var meet = MEET_WORD.test(s);
  s = s.replace(SECRETS, " ").replace(ZOOM_ID, "$1");
  if (meet) s = s.replace(MEET_CODE, "$1 ");
  do {
    was = s;
    s = s.replace(/\(\s*\)|[\s,;:]+(?=[)”])/g, "");
  } while (s !== was);
  return s.replace(/\s+/g, " ").replace(/^[\s:;,|·–—-]+|[\s:;,|·–—-]+$/g, "") || "NETA 65";
}
// (TEXT escaping: no line break is left in it)
function icsAlarm(title, allDay) {
  return ["BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:" + alarmText(title).replace(/[\\;,]/g, "\\$&"),
    "TRIGGER:-PT" + (allDay ? 15 : 1) + "H", "END:VALARM"];
}

export { DEFAULT_ZONE, zone, setZone, isZone, zoneParts, offsetMinutes, zoneInstant, wallInstant, clock, ymdOf, toDate, nthWeekday, overnight, spansDays, ruleDate, timeRange, icsSequence, icsAlarm, alarmText };
