// Committee area filters — Meeting, Events (+ .ics feeds), Documents (the committee's Drive files: documentTabs,
// isDocItem — /documents/, the Library and the Portfolio in one page since round 41), Photos, Bulletin.
//
// Everything here is PURE data shaping: it turns the synced data files
// (data/site/events.json, drive.json, announcements.json — the Bulletin's posts —, weekly_open.json)
// into ready-to-render objects so the Nunjucks templates stay simple.
// The same functions also feed src/pages/events-ics.11ty.js, so the web
// page and the calendar feed can never disagree.
//
// Dev helper: COMMITTEE_EMPTY=1 npx @11ty/eleventy …  renders every committee
// page as if the Drive / events / bulletin data were empty (launch state).

import { monthlyRule, firstHeldDate, hhmm, ymdText, TZ, siteUrl, shareImage, shareCard, langPath, safeUrl } from "../../eleventy.config.js";
// The site's one Central-time helper (the browser runs the same code: /assets/js/central-time.js)
import { isZone, zoneParts, zoneInstant, ymdOf, toDate, nthWeekday, overnight, spansDays, ruleDate, timeRange, icsSequence, icsAlarm, alarmText, offsetMinutes } from "../central-time.js";
import { iconSvg } from "../icons.js";
import { buildWarning } from "../build-warnings.js";
// a General Service Conference folder's files: their Conference's type and words ("gsc-77", "77th General Service
// Conference" — documentTabs, round 46)
import { gscType, gscWords, gscRank } from "../conference.js";
// the kind of an event (an Area assembly …): who holds it, for search engines (eventLd); the colours of /events/'
// "Next 5 weeks" calendar, in the colour key's order (calendarWeeks)
import { eventTone, EVENT_TONES } from "./event-tone.js";
// a magazine issue's name ("November 2026", La Viña's "November–December 2026"): the magazine covers on /photos/
// are named as /read/ names those issues (coverIssueLabel)
import { issueName } from "./read.js";

export { TZ }; // config/site.yml site.timezone (America/Chicago)
const LOCALES = { en: "en-US", es: "es-US" };
const EMPTY = !!process.env.COMMITTEE_EMPTY;

// Helpers handed over by eleventy.config.js (translateKey, pickLang, fmtDate, toDate).
// They are set when the plugin loads; the fallbacks keep this module usable
// from a plain `node` script too.
let H = {
  translateKey: (k) => k,
  // Intl's Spanish "7:00 p.m." → "7:00 p. m." (no-break spaces); replaced by eleventy.config.js's esMeridiem.
  esMeridiem: (s) => String(s).replace(/\b([ap])\.\s?m\./g, "$1.\u00a0m.").replace(/(\d) (?=[ap]\.\u00a0m\.)/g, "$1\u00a0"),
  pickLang: (item, field, lang) => {
    if (!item) return "";
    const i = item.i18n && item.i18n[field];
    if (i && i[lang]) return i[lang];
    return item[field] ?? (item.extra && item.extra[field]) ?? "";
  },
  fmtDate: (v) => String(v || ""),
  toDate: (v) => toDate(v, TZ),
};
const t = (key, lang, vars) => H.translateKey(key, lang, vars);

/* ------------------------------------------------------------------ */
/*  Small utilities                                                    */
/* ------------------------------------------------------------------ */
const isYmd = (v) => typeof v === "string" && /^\d{4}-\d{2}-\d{2}$/.test(v);

export function slugify(s, max = 60) {
  return String(s || "")
    .normalize("NFKD").replace(/[\u0300-\u036f]/g, "")
    .toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "")
    .slice(0, max).replace(/-+$/, "") || "item";
}

// A wall-clock time in Chicago → the real instant (Date) — eleventy/central-time.js, right on the days the
// clocks change too.
function atChicago(y, mo, d, hhmm = "00:00") {
  const [h, mi] = String(hhmm).split(":").map(Number);
  return new Date(zoneInstant(y, mo, d, h || 0, mi || 0, TZ));
}

// "YYYY-MM-DD" of an instant, as seen in Chicago.
function chicagoYmd(date) {
  return ymdOf(date instanceof Date ? date.getTime() : Number(date), TZ);
}

function ymdAddDays(ymd, n) {
  const [y, m, d] = ymd.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10);
}

// Midnight (start of day) in Chicago for a YYYY-MM-DD string.
function chicagoMidnight(ymd) {
  const [y, m, d] = ymd.split("-").map(Number);
  return atChicago(y, m - 1, d, "00:00");
}

// The moment a day ends in Chicago (midnight after it), as ms: an all-day event whose last day is
// `ymd` is over then — not at noon UTC (7 AM Central), which is what a bare "YYYY-MM-DD" parses to.
export function chicagoDayEndMs(ymd) {
  return isYmd(ymd) ? chicagoMidnight(ymdAddDays(ymd, 1)).getTime() : NaN;
}

// An event without an end time lasts ONE HOUR: the length the calendars give it (the .ics feed, the
// add-to-calendar links), and what config/site.yml's committee meeting (src/_data/meeting.js) and its
// recurring events (build_data: a missing end is start + 1 hour) assume. content/events README: give
// `end:` for anything longer.
export const EVENT_NO_END_MS = 3600e3;

/**
 * An event's span as every page reads it — THE rule, so no two pages disagree about when an event is over,
 * not even between builds (each writes this end as the moment its browser script hides the event or marks
 * it "Over"): /events/ and /meetings/ (normalizeEvents: the card's "past", its data-cm-expire, the
 * calendars' end), the home page (home.js homeEvents, homeEventEnd → data-gv-expire), the monthly toolkit
 * (monthly.js dateRow overAt → data-mp-over) and the district report (report.js upcomingEvents).
 *   · all-day (a date-only start, or `all_day`): from midnight Central of its first day to midnight after
 *     its last day — the `end` date (an end given as an instant: its Central day, or the day before when
 *     it is exactly midnight), never before the first; an assembly Fri–Sun stays current all Sunday;
 *   · timed: from its start to its end — an `end` given as a date: midnight after that day; no end, one
 *     that cannot be read, or one not after the start: EVENT_NO_END_MS after the start.
 * → { allDay, startMs, endMs, startYmd, endYmd (the Central day of its last moment), hasEnd (a timed
 * event's end came from the data) }, or null without a readable start.
 */
export function eventSpan(it) {
  const x = (it && it.extra) || {};
  const rawStart = x.start || (it && it.date);
  const s = parseInstant(rawStart);
  if (!s) return null;
  const allDay = isYmd(rawStart) || x.all_day === true;
  if (allDay) {
    const startYmd = isYmd(rawStart) ? rawStart : chicagoYmd(s);
    let endYmd = startYmd;
    if (isYmd(x.end)) endYmd = x.end;
    else if (x.end) {
      const e = parseInstant(x.end);
      if (e) {
        const d = chicagoYmd(e);
        endYmd = e.getTime() === chicagoMidnight(d).getTime() ? chicagoYmd(new Date(e.getTime() - 1)) : d;
      }
    }
    if (endYmd < startYmd) endYmd = startYmd;
    return { allDay, startMs: chicagoMidnight(startYmd).getTime(), endMs: chicagoDayEndMs(endYmd), startYmd, endYmd, hasEnd: true };
  }
  const startMs = s.getTime();
  const e = isYmd(x.end) ? chicagoDayEndMs(x.end) : x.end ? (parseInstant(x.end)?.getTime() ?? NaN) : NaN;
  const hasEnd = e > startMs;
  const endMs = hasEnd ? e : startMs + EVENT_NO_END_MS;
  return { allDay, startMs, endMs, startYmd: chicagoYmd(s), endYmd: chicagoYmd(new Date(endMs - 1)), hasEnd };
}

/** When an event is over (ms): eventSpan's end — NaN without a readable start. */
export function eventEndMs(it) {
  const sp = eventSpan(it);
  return sp ? sp.endMs : NaN;
}

// Any IANA time zone (the Grapevine Weekly Open is hosted in Eastern time): the zone itself when it is a real
// name, else Central. (zoneParts / zoneInstant: eleventy/central-time.js)
const validZone = (tz) => (tz && isZone(String(tz)) ? String(tz) : TZ);

/**
 * A weekly meeting at a fixed local time (e.g. Noon Eastern): its first start at or after
 * `firstMs` that is not over yet (`liveMs` after it starts). Steps one calendar week at a
 * time in the host's own time zone, so a daylight-saving change never moves it by an hour.
 * `hhmm` = the local start time ("12:00"); default: the local time of `firstMs`.
 * (src/assets/js/committee.js does the same in the browser.)
 */
export function nextWeeklyStart(firstMs, nowMs, tz = TZ, hhmm = "", liveMs = 75 * 60000) {
  if (validZone(tz) !== tz) {
    tz = TZ;
    hhmm = ""; // a local time in an unknown zone means nothing in Central: keep firstMs's clock time
  }
  const p = zoneParts(firstMs, tz);
  if (!p) return firstMs;
  const m = /^(\d{1,2}):(\d{2})$/.exec(String(hhmm || "").trim());
  const h = m ? Number(m[1]) : p.h, mi = m ? Number(m[2]) : p.mi;
  let ms = firstMs;
  for (let w = 1; ms + liveMs < nowMs && w < 5000; w++) ms = zoneInstant(p.y, p.mo, p.d + 7 * w, h, mi, tz);
  return ms;
}

// A date from the data → a Date or null: central-time.js toDate, the build's one reading ("2026-10-21" at noon UTC —
// the same calendar day everywhere in the Americas —, "2026-10" October 1 the same way, a time without a zone in
// Central wall-clock time on any computer, never the zone of the computer that builds the site)
function parseInstant(v) {
  return toDate(v, TZ);
}

function fmt(date, lang, opts) {
  try {
    const s = new Intl.DateTimeFormat(LOCALES[lang] || "en-US", { timeZone: TZ, ...opts }).format(date);
    return lang === "es" ? H.esMeridiem(s) : s;
  } catch {
    return "";
  }
}

function fmtRange(a, b, lang, opts) {
  try {
    const f = new Intl.DateTimeFormat(LOCALES[lang] || "en-US", { timeZone: TZ, ...opts });
    const s = typeof f.formatRange === "function" ? f.formatRange(a, b) : `${f.format(a)} – ${f.format(b)}`;
    return lang === "es" ? H.esMeridiem(s) : s;
  } catch {
    return "";
  }
}

// "7:00 – 8:00 PM CDT"; an event that ends after midnight "7:00 PM – 1:00 AM CST" (not Intl's "12/31/2026,
// 7:00 PM – 1/1/2027, 1:00 AM"); one over 12 hours into the next day "Fri, Oct 2, 7:00 PM – Sat, Oct 3, 12:00 PM
// CDT": central-time.js timeRange, in Central time. opts: { weekday: "short" } …
export function clockRange(a, b, lang = "en", opts) {
  const s = timeRange(a, b, LOCALES[lang] || "en-US", TZ, opts);
  return lang === "es" ? H.esMeridiem(s) : s;
}

const cap = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s);

// UTC basic format for calendar URLs / ICS: 20261022T000000Z
const utcStamp = (d) => d.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, "");
const ymdCompact = (ymd) => ymd.replace(/-/g, "");

// Drive "…/view" link → "…/preview" (embeddable). Leaves other URLs alone.
export function drivePreviewUrl(url) {
  if (!url) return "";
  const m = String(url).match(/drive\.google\.com\/file\/d\/([\w-]+)/);
  if (m) return `https://drive.google.com/file/d/${m[1]}/preview`;
  const o = String(url).match(/[?&]id=([\w-]+)/);
  if (o && /drive\.google\.com/.test(url)) return `https://drive.google.com/file/d/${o[1]}/preview`;
  return url;
}

function driveFileId(url) {
  const m = String(url || "").match(/\/d\/([\w-]{10,})/) || String(url || "").match(/[?&]id=([\w-]{10,})/);
  return m ? m[1] : null;
}

/** A flyer as a card shows it — { view, preview, thumb } — from its link (null without one): the preview the
 *  site's own viewer opens (drivePreviewUrl; committee.js CM.preview, the page's {% cmPreviewDialog %}) and the
 *  picture of the card's flyer tile (ui.njk flyerThumb): the data's own `thumb` (an outside calendar's image), else
 *  the Drive's picture of the file — also for a content/events `flyer:` that links a Drive copy (a flyer on
 *  neta65.org cannot be shown by other sites, so the committee copies it to its Drive) — else null: the tile shows
 *  its own flyer icon. The tile is 7.5rem (120px) wide: a 320px copy is sharp on 2× screens. The one rule for every
 *  card with a flyer tile: the events (normalizeEvents' ev.flyer) and the weekly open meetings (weeklyFlyer). */
export function flyerLinks(view, thumb = "") {
  if (!view) return null;
  const id = driveFileId(view);
  return { view, preview: drivePreviewUrl(view), thumb: thumb || (id ? `https://lh3.googleusercontent.com/d/${id}=w320` : null) };
}

// A Drive file's id in its link ("…/file/d/<id>/view", "…open?id=<id>"): Google's picture of it, 1200 px wide, is
// an event's share picture (the card's own is 320 px — too small for a preview). As a JPEG (since round 43: "-rj"):
// WhatsApp shows a preview's picture only under 600 KB, and a flyer saved as a PNG was up to 1.4 MB — the same flyers
// are 130–340 KB as JPEGs.
const SHARE_DRIVE_ID = /drive\.google\.com\/(?:file\/d\/|open\?(?:[^#]*&)?id=|uc\?(?:[^#]*&)?id=)([\w-]{10,})/;

/** The share picture of an event (its flyer): an address, or "" (none — the committee's card). The link preview of
 *  its own page (eventPageMeta's ogImage; a monthly series' page takes its next date's: seriesPageMeta) and its
 *  picture for search engines (eventLd) — one rule for all. (Until round 37 the preview was a small share page's,
 *  src/pages/event-share.11ty.js, gone.)
 *  Since round 43 never the flyer of an event held only ONLINE that people join by a link or a code — the Grapevine
 *  Meeting, La Viña's monthly workshop, a committee meeting —: such a flyer prints the meeting's address, its code and
 *  a QR code to scan, and a link preview or a search result's picture is a copy made for machines. The page itself
 *  shows the flyer to people as before. */
export function eventSharePicture(ev) {
  const f = ev && ev.flyer;
  if (!f) return "";
  if ((ev.committee || (ev.isOnline && (ev.online || ev.meetingId))) && !heldAt(ev, ev.location)) return "";
  const id = (String(f.view || "").match(SHARE_DRIVE_ID) || [])[1];
  return id ? `https://lh3.googleusercontent.com/d/${id}=w1200-rj` : String(f.thumb || "");
}

// A decorative icon, as the global {% icon %} shortcode draws it (eleventy/icons.js: a pointer at the page's
// icon sprite) — needed because shortcodes can't call other shortcodes. "" for an unknown name, and a build
// warning, as the shortcode gives (eleventy/build-warnings.js).
export function icon(name, cls = "size-4") {
  const svg = iconSvg(name, cls);
  if (!svg) buildWarning("icon", `missing icon: ${name}`);
  return svg;
}

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

/* ------------------------------------------------------------------ */
/*  Committee meeting                                                  */
/* ------------------------------------------------------------------ */
const WD = { sunday: 0, monday: 1, tuesday: 2, wednesday: 3, thursday: 4, friday: 5, saturday: 6 };

// config/site.yml `meeting` as every page reads it: eleventy.config.js monthlyRule, the reading of
// scripts/sync/meeting.py meeting_rule and src/_data/meeting.js — "7:00 PM", "7pm" or 19 → "19:00" (never
// 7 AM or midnight), "sábado" → Saturday, a week it cannot read ("third") → the 3rd (never a missing
// "committee.ord.NaN" that stops the build), one skip date without brackets, the end as used.
const meetingCfg = (cfg) => monthlyRule(cfg && typeof cfg === "object" ? cfg : {});

// Start / end ("HH:MM", Central) of the committee meeting from config/site.yml `meeting`.
// A missing end (or one that is not after the start) means a 1-hour meeting — the same
// rule as src/_data/meeting.js and scripts/sync/meeting.py, so the hero, the event
// cards, the calendar files and the live countdown always agree. An overnight end ("22:00"–"01:00",
// central-time.js overnight) stays: the next morning.
const hhmmMinutes = (s) => {
  const [h, m] = String(s || "").split(":").map(Number);
  return (h || 0) * 60 + (m || 0);
};
function plusHour(hhmm) {
  const [h, m] = String(hhmm || "19:00").split(":").map(Number);
  return `${String(((h || 0) + 1) % 24).padStart(2, "0")}:${String(m || 0).padStart(2, "0")}`;
}
const meetingStart = (cfg = {}) => String(cfg.start || "19:00");
function meetingEnd(cfg = {}) {
  const start = meetingStart(cfg);
  return cfg.end && (hhmmMinutes(cfg.end) > hhmmMinutes(start) || overnight(start, String(cfg.end))) ? String(cfg.end) : plusHour(start);
}
// Unquoted YAML dates (skip_dates: [2026-12-16]) arrive as Date objects → "YYYY-MM-DD".
const skipDates = (cfg = {}) => (cfg.skip_dates || []).map((d) => (d instanceof Date ? d.toISOString().slice(0, 10) : String(d)));

/**
 * How far ahead the pages list the committee meeting — normalizeEvents' window (/events/, /events.ics, the event share
 * pages; meetingMonthsAhead below): this month (Central time) and the months after it through the month of
 * config/site.yml `events_until` (since round 30: "2028-12-31", the last day of Panel 77 — on Nov 13, 2026 that is
 * 25 months after this one: 26 meetings, Nov 18, 2026 … Dec 20, 2028), never fewer than MEETING_MONTHS_AHEAD (12)
 * months after this one — the floor: the lists keep rolling a year ahead once that day is near or past, or when the
 * setting is left out or is not a date — and never more than WINDOW_MONTHS_MAX (60: a slip like "2208-12-31" never
 * lists two centuries of dates). Month granularity: "2028-12-31" and "2028-12-01" both mean "through December 2028".
 * The month pages stay this month and the 12 after it (monthly.js WINDOW), inside that window always, each page's
 * calendar file with its own month's meeting. Each date's flyer comes from its events.json record, and the sync
 * writes one for every date of these months (scripts/sync/meeting.py window_months — the twin of meetingMonthsAhead:
 * the same floor, cap and month arithmetic — → build_data.committee_meetings), so no date the pages list goes without
 * its flyer, and no record of the sync falls outside them (normalizeEvents would list it as one more card, with the
 * sync's words); unit tests keep the two in step (tests/test_r24_meeting_window.py, tests/test_r30_horizon.py) — a
 * sync that counted 12 dates once left the 13th date the pages list (Nov 17, 2027 on Nov 11, 2026) without its flyer.
 */
export const MEETING_MONTHS_AHEAD = 12;
export const WINDOW_MONTHS_MAX = 60;

/**
 * The number of months after `now`'s month (Central time) the pages list the committee meeting (normalizeEvents'
 * default window, /events.ics): through `site.events_until`'s month (src/_data/site.js passes config/site.yml's
 * top-level `events_until` on — a "YYYY-MM-DD" text, or the Date an unquoted YAML date becomes: ymdText), at least
 * MEETING_MONTHS_AHEAD (12), at most WINDOW_MONTHS_MAX (60); MEETING_MONTHS_AHEAD when it is left out or is not a date
 * (the sync's run summary says so — meeting.window_notes; the pages say nothing). On Nov 13, 2026 with "2028-12-31":
 * 25; on Mar 1, 2028: 12. The twin of scripts/sync/meeting.py window_months.
 *
 * @param {object} site  the `site` global (or anything with `events_until`)
 * @param {Date|number|string} [now]  the build's clock (a Date, ms or an ISO time); the real one without it
 * @returns {number}
 */
export function meetingMonthsAhead(site, now = new Date()) {
  const until = ymdText(site?.events_until);
  if (!until) return MEETING_MONTHS_AHEAD;
  let ms = now instanceof Date ? now.getTime() : typeof now === "string" ? Date.parse(now) : Number(now);
  if (!Number.isFinite(ms)) ms = Date.now();
  // (its month in Central time: the last evening of a month is already the next month in UTC)
  const at = zoneParts(ms, TZ) || { y: new Date(ms).getUTCFullYear(), mo: new Date(ms).getUTCMonth() };
  const months = (Number(until.slice(0, 4)) - at.y) * 12 + (Number(until.slice(5, 7)) - 1 - at.mo);
  return Math.max(MEETING_MONTHS_AHEAD, Math.min(WINDOW_MONTHS_MAX, months));
}

/**
 * Committee meeting dates between `monthsBack` months ago and `monthsAhead`
 * months ahead, from config/site.yml `meeting` (same rule as src/_data/meeting.js).
 * The months are counted from `now`'s month in Central time: the caller's clock (normalizeEvents' opt.now — the
 * build's one moment, MONTHLY_NOW in a preview build or a test), else the real one.
 */
export function meetingDates(cfg = {}, monthsBack = 3, monthsAhead = MEETING_MONTHS_AHEAD, now = new Date()) {
  cfg = meetingCfg(cfg);
  const weekday = WD[String(cfg.weekday || "wednesday").toLowerCase()] ?? 3;
  const n = Number(cfg.week_of_month || 3);
  // (the countdown's rule: eleventy/central-time.js ruleDate, as src/_data/meeting.js and app.js GV.nextMeeting;
  // `starts`, a first date, when the rule has one — no date before it)
  const rule = { weekday, n, start: meetingStart(cfg), end: meetingEnd(cfg), skip: skipDates(cfg), starts: cfg.starts || "" };
  let ms = now instanceof Date ? now.getTime() : Number(now);
  if (!Number.isFinite(ms)) ms = Date.now();
  // (its month in Central time: the last evening of a month is already the next month in UTC)
  const at = zoneParts(ms, TZ) || { y: new Date(ms).getUTCFullYear(), mo: new Date(ms).getUTCMonth() };
  const out = [];
  for (let i = -monthsBack; i <= monthsAhead; i++) {
    const d = ruleDate(at.y, at.mo + i, rule, TZ);
    if (d) out.push({ ymd: d.ymd, start: new Date(d.start).toISOString(), end: new Date(d.end).toISOString() });
  }
  return out;
}

// "Every 3rd Wednesday of the month" / "Cada tercer miércoles del mes"
function meetingRuleText(cfg = {}, lang = "en") {
  cfg = meetingCfg(cfg);
  const n = Number(cfg.week_of_month || 3);
  const wd = WD[String(cfg.weekday || "wednesday").toLowerCase()] ?? 3;
  // 2023-01-01 was a Sunday → +wd days gives the right weekday name
  const weekday = fmt(new Date(Date.UTC(2023, 0, 1 + wd, 12)), lang, { weekday: "long", timeZone: "UTC" });
  const ord = t(`committee.ord.${n === -1 ? "last" : n}`, lang);
  return t("committee.rule", lang, { ord, weekday });
}

// "7:00 – 8:00 PM" (Central wall clock), from HH:MM strings; an overnight meeting "10:00 PM – 1:00 AM" (its end
// is the next morning: never Intl's "1/21/2026, 10:00 PM – 1/22/2026, 1:00 AM").
function meetingTimeRange(cfg = {}, lang = "en") {
  cfg = meetingCfg(cfg);
  const a = atChicago(2026, 0, 21, meetingStart(cfg));
  const night = overnight(meetingStart(cfg), meetingEnd(cfg));
  let b = atChicago(2026, 0, night ? 22 : 21, meetingEnd(cfg));
  if (b <= a) b = new Date(a.getTime() + 3600e3); // a 23:59 start (a 23:30 one ends at 23:59, as in the sync)
  const opts = { hour: "numeric", minute: "2-digit" };
  return night ? `${fmtRange(a, a, lang, opts)} – ${fmtRange(b, b, lang, opts)}` : fmtRange(a, b, lang, opts);
}

// The repeat line of a monthly event from config/site.yml `recurring_events:` (build_data writes its
// rule into extra.rule in the shape of `meeting:`): "Every second Saturday of the month · 5:00 – 8:00 PM
// Central time" / "Cada segundo sábado del mes · 5:00–8:00 p. m., hora del Centro" — the words and clock
// format of the committee meeting's own line on /meetings/ ("Every third Wednesday of the month · 7:00 –
// 8:00 PM Central time, on Google Meet"). Empty when the rule cannot be read (the caller then uses the data's
// recurrence_label, given its zone the same way: withZone).
export function recurrenceText(rule, lang = "en") {
  if (!rule || typeof rule !== "object") return "";
  const n = Number(rule.week_of_month);
  const hhmm = (v) => /^\d{1,2}:\d{2}$/.test(String(v || ""));
  if (![1, 2, 3, 4, 5, -1].includes(n) || !(String(rule.weekday || "").toLowerCase() in WD) || !hhmm(rule.start)) return "";
  const cfg = { week_of_month: n, weekday: rule.weekday, start: rule.start, end: hhmm(rule.end) ? rule.end : "" };
  return withZone(`${meetingRuleText(cfg, lang)} · ${meetingTimeRange(cfg, lang)}`, lang);
}

// A repeat line's time with its zone: "… · 5:00 – 8:00 PM" → "… · 5:00 – 8:00 PM Central time" / "… · 5:00–8:00
// p. m., hora del Centro" (report.c_time: the words the district report and the QR poster give the committee
// meeting's time). The line goes into the calendars' description, beside the date's own start and end, which
// a calendar shows in its reader's zone (DTSTART is an instant): without the zone, someone outside Central
// time would see "2:00 PM" there next to a workshop their calendar puts at 3:00 PM. (The search's summary
// shows the line too.) A line without " · " is left as it is.
function withZone(line, lang) {
  const i = line.lastIndexOf(" · ");
  return i < 0 ? line : line.slice(0, i + 3) + t("report.c_time", lang, { time: line.slice(i + 3) });
}

// The languages the committee wrote an item in BY HAND besides its original one: a monthly event from
// config/site.yml `recurring_events:` (title_es …) or a content/events · content/bulletin file with
// title_es / summary_es (build_data puts them in i18n and never lists them in `machine`). Text in such a
// language is not a foreign-language original: no "EN" pill and no lang="en" on it. So is a date the host
// moved that build_data took into such a series (extra.series_of: La Viña's own calendar listing of a month the
// rule skips — series_moved_dates —, or a dated Drive flyer of the series on another day, like "2026-11-18 Taller
// Mensual y Virtual de La Viña" — series_dated_flyers): it carries the series' title and summary as the committee
// wrote them, in the series' language, so it shows like the series' other dates (no "ES" pill on the English page).
export function ownLangs(it) {
  const own = it && ((it.source === "committee" && ["manual", "recurring"].includes(it.category)) || (it.extra && it.extra.series_of));
  if (!own) return [];
  const t = (it.i18n && it.i18n.title) || {};
  const machine = Array.isArray(it.machine) ? it.machine : [];
  return ["en", "es"].filter((l) => l !== it.lang && !!t[l] && t[l] !== (it.title || "") && !machine.includes(l));
}

// "NETA 65 Grapevine & La Viña Committee Meeting" / "Reunión del Comité de Grapevine y La Viña de NETA 65"
// Built from config/site.yml `site.committee(_es)` — the same words build_data.py
// uses for the committee meetings in data/site/events.json, so every page agrees.
export function meetingTitle(site, lang = "en") {
  const s = site || {};
  const name = (lang === "es" ? s.committee_es : s.committee) || t("committee.name", lang);
  return t("committee.meeting_title", lang, { committee: name });
}

// A setting as one line of text ("" for nothing, a list, a block or a yes / no) — meeting.py _line.
const oneLine = (v) => (v === null || v === undefined || typeof v === "object" || typeof v === "boolean" ? "" : String(v).replace(/\s+/g, " ").trim());

// The label of what people type into the meeting app: "Meeting code" for one with letters (a Google Meet code,
// "rva-tmst-vdb"), else "Meeting ID" (a Zoom ID, "815 9593 1777") — its i18n key.
export function meetingIdKey(id) {
  return /[a-z]/i.test(String(id ?? "")) ? "committee.meeting.code" : "committee.meeting.id";
}

/**
 * How to join one of our meetings (config/site.yml `meeting:`): THE reading every page, calendar and deck uses —
 *   platform  where it is held, in the pages' words ("Google Meet"; "Zoom" when left out, as site.js gives it)
 *   url       the link (`online_url`; an older `zoom_url` still counts)
 *   id        what people type into the app: a Google Meet code ("rva-tmst-vdb") or a Zoom ID ("815 9593 1777")
 *   idKey, idLabel  its label's i18n key and words: "Meeting code" for a code with letters, "Meeting ID" for digits
 *   copyId    what a Copy button copies: a code as it is written, a Zoom ID's digits
 *   passcode  "" without one (Google Meet has none)
 *   dialIn    callers can dial in with the ID (a Zoom ID: /accessibility/#phone, access.js); a Google Meet room on
 *             a personal account has no number to call
 */
export function meetingJoin(m, lang = "en") {
  const x = m && typeof m === "object" ? m : {};
  const id = oneLine(x.meeting_id);
  const idKey = meetingIdKey(id);
  const digits = id.replace(/\D+/g, "");
  return {
    platform: oneLine(x.platform) || "Zoom", url: oneLine(x.online_url) || oneLine(x.zoom_url), id, idKey,
    idLabel: id ? t(idKey, lang) : "", copyId: idKey === "committee.meeting.code" ? id : digits,
    passcode: oneLine(x.passcode), dialIn: idKey === "committee.meeting.id" && !!digits,
  };
}

/**
 * (round 46) Where else people find our two monthly online meetings: our listing in the meeting directory of the
 * Online Intergroup of Alcoholics Anonymous (OIAA, aa-intergroup.org) — ONE listing for the committee meeting and
 * the Grapevine Meeting, which share one room (config/site.yml `meeting: oiaa_listing`). Its https address ("www.…"
 * gets its https://), else "" — then /meetings/ shows no OIAA line (an empty setting turns it off; an http:// address,
 * a page of this site or anything else that is not an https web address is left out too, never linked).
 *   {%- set oiaa = site.meeting | cmOiaa -%}
 */
export function oiaaListing(m) {
  let s = oneLine(m && typeof m === "object" ? m.oiaa_listing : "");
  if (/^www\./i.test(s)) s = "https://" + s;
  return /^https:\/\/[^\s/?#]+\.[^\s/?#]+(?:[/?#]\S*)?$/i.test(s) ? s : "";
}

// A guest speaker's name as the site may show it: a first name (one to three words: "Rick", "Mary Jo") and the
// last initial ("W.") — anonymity: never a full last name. The same pattern as scripts/sync/meeting.py SPEAKER_NAME.
const FIRST_NAME = "[A-ZÀ-ÖØ-Þ][A-Za-zÀ-ÖØ-öø-ÿ'’-]*";
const SPEAKER_NAME = new RegExp(`^${FIRST_NAME}(?: ${FIRST_NAME}){0,2} [A-ZÀ-ÖØ-Þ]\\.$`);
const ORD_SHORT = { 1: "1st", 2: "2nd", 3: "3rd", 4: "4th", 5: "5th", "-1": "last" };     // (the chair's notes)
const DAY_NAMES_EN = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];

// config/site.yml `meeting:` → its speakers and the chair's notes, read once per settings object (every page and
// both languages read the same `site.meeting`, so each note is logged once). The notes are the chair's to act on —
// the sync puts the same ones in the run summary (status.json problems.meeting) — so they are a plain log line, never
// a build warning: a slip in the committee's settings never fails a build (scripts/ops/gate_tests.py).
const speakerReads = new WeakMap();
function readSpeakers(m) {
  const x = m && typeof m === "object" ? m : {};
  if (speakerReads.has(x)) return speakerReads.get(x);
  const cfg = meetingCfg(x);
  const weekday = WD[String(cfg.weekday || "wednesday").toLowerCase()] ?? 3;
  const n = Number(cfg.week_of_month || 3);
  const skip = new Set(skipDates(cfg));
  const nth = `${ORD_SHORT[n]} ${DAY_NAMES_EN[weekday]}`;
  const list = [];
  const notes = [];
  let raw = x.speakers;
  if (raw && typeof raw === "object" && !Array.isArray(raw) && !(raw instanceof Date)) raw = [raw];   // one, without "- "
  if (raw === null || raw === undefined || raw === "" || (Array.isArray(raw) && !raw.length)) raw = [];
  else if (!Array.isArray(raw)) {
    notes.push("speakers: not understood — it must be a list, each speaker starting with “- date:”");
    raw = [];
  }
  const byDay = new Map();
  raw.forEach((e, i) => {
    if (!e || typeof e !== "object" || Array.isArray(e) || e instanceof Date) {
      notes.push(`speakers entry ${i + 1}: not understood (its settings must be indented under “- date:”) — left out`);
      return;
    }
    const name = oneLine(e.name);
    const who = name ? `speaker “${name}”` : `speakers entry ${i + 1}`;
    const ymd = ymdText(e.date);
    if (!ymd) return void notes.push(`${who}: date “${oneLine(e.date)}” is not a date like "2027-01-20" — left out`);
    const [y, mo, d] = ymd.split("-").map(Number);
    const day = nthWeekday(y, mo - 1, weekday, n);
    if (day !== d) {
      return void notes.push(`${who}: ${ymd} is not the ${nth} of its month — left out (`
        + (day ? `that month's meeting is ${y}-${pad2(mo)}-${pad2(day)})` : `that month has no ${nth})`));
    }
    if (skip.has(ymd)) return void notes.push(`${who}: ${ymd} is one of the skip_dates (no meeting that day) — left out`);
    if (!SPEAKER_NAME.test(name)) return void notes.push(`${who} (${ymd}): the name must be a first name and a last initial, like "Rick W." — left out`);
    if (byDay.has(ymd)) return void notes.push(`${who}: ${ymd} has a speaker already (“${byDay.get(ymd).name}”) — left out`);
    const pos = [oneLine(e.position), oneLine(e.position_es)];
    const top = [oneLine(e.topic), oneLine(e.topic_es)];
    if (!top[0] && !top[1]) notes.push(`${who} (${ymd}): no topic — shown without one`);
    byDay.set(ymd, { ymd, name, position: { en: pos[0] || pos[1], es: pos[1] || pos[0] }, topic: { en: top[0] || top[1], es: top[1] || top[0] }, confirmed: e.confirmed === true });
  });
  list.push(...[...byDay.values()].sort((a, b) => a.ymd.localeCompare(b.ymd)));
  // the guest speaker's part ends by `speaker_until` (between the meeting's start and end: meeting.py speaker_until)
  let until = "";
  if (x.speaker_until !== null && x.speaker_until !== undefined && x.speaker_until !== "") {
    const u = hhmm(x.speaker_until), s = hhmmMinutes(meetingStart(cfg)), e = hhmmMinutes(meetingEnd(cfg));
    if (u && hhmmMinutes(u) > s && hhmmMinutes(u) < (e > s ? e : 24 * 60)) until = u;
    else notes.push(`speaker_until “${String(x.speaker_until)}” is not a time between the meeting's start and end — not shown`);
  }
  for (const note of notes) console.log(`[meeting] note: config/site.yml meeting: ${note}`);
  const read = { list, until, notes };
  speakerReads.set(x, read);
  return read;
}

/**
 * The committee meeting's guest speakers (config/site.yml `meeting: speakers:`), soonest first: [{ ymd, name,
 * position: { en, es }, topic: { en, es }, confirmed }] — a language left out has the other one's words. Every
 * speaker of the list is shown, but one that would be wrong to show is left out, with a note (meetingSpeakerNotes:
 * the same notes as the sync's, scripts/sync/meeting.py meeting_speakers, which puts them in the run summary): a date
 * that is not a date, not a meeting day by the rule or one of the skip_dates, a name that is not a first name and a
 * last initial ("Rick W."), a second speaker for one date; one without a topic is shown without it. `confirmed` is
 * for the chair (the run summary's reminder, the decks' notes): never shown on a page or in a calendar.
 */
export function meetingSpeakers(m) {
  return readSpeakers(m).list;
}

/** The chair's notes about the speakers and speaker_until (["speaker “Jeannie Smith” (2027-02-17): the name must be
 *  …"]), word for word the sync's (meeting.py meeting_speakers + speaker_until); [] when all is well. */
export function meetingSpeakerNotes(m) {
  return [...readSpeakers(m).notes];
}

/** The guest speaker of one meeting (its "YYYY-MM-DD") in a language → { ymd, name, position, topic }, or null (no
 *  speaker that day: Dec 16, 2026). Never `confirmed`. */
export function meetingSpeaker(m, ymd, lang = "en") {
  const s = readSpeakers(m).list.find((x) => x.ymd === String(ymd || "").slice(0, 10));
  return s ? { ymd: s.ymd, name: s.name, position: s.position[lang] || s.position.en, topic: s.topic[lang] || s.topic.en } : null;
}

/** When the guest speaker's part ends ("19:30", config/site.yml meeting.speaker_until), "" when it is not set (or not
 *  between the meeting's start and end); then coming events, workshop requests, special offers, magazine topics and
 *  GVR and RLV sharing until the meeting's end. */
export function meetingSpeakerUntil(m) {
  return readSpeakers(m).until;
}

// "7:30 PM" / "7:30 p. m." of an "HH:MM" (Central wall clock)
const clockLabel = (s, lang) => fmt(atChicago(2026, 0, 21, s), lang, { hour: "numeric", minute: "2-digit" });

// "The guest speaker's part ends by 7:30 PM; then coming events, workshop requests, special offers, magazine topics
// and GVR and RLV sharing until 8:00 PM." — "" without speaker_until
function speakerUntilLine(m, lang) {
  const until = meetingSpeakerUntil(m);
  return until ? t("committee.meeting.speaker_until", lang, { until: clockLabel(until, lang), end: clockLabel(meetingEnd(meetingCfg(m)), lang) }) : "";
}

// The meeting in a line for calendars and its card: "Monthly … committee meeting on Google Meet." and who may come
// (config/site.yml meeting.platform — Zoom when left out — and meeting.note / note_es); with `ymd`, that meeting's
// guest speaker and topic and when the speaker's part ends (the words of build_data.speaker_sentences). A meeting
// that is `over` was held "online", never on a platform: the move to Google Meet changed it for the dates before
// (the digest and the Area report say "online" too).
function meetingSummary(site, lang, ymd, over = false) {
  const m = site?.meeting || {};
  const note = String((lang !== "en" && m[`note_${lang}`]) || m.note || "").replace(/\s+/g, " ").trim();
  const sp = ymd ? meetingSpeaker(m, ymd, lang) : null;
  // (no period after a name alone: it ends in its initial's — "Rick W.")
  const speaker = sp ? [t("committee.meeting.speaker", lang, { name: sp.name }) + (sp.topic ? ` — “${sp.topic}”.` : ""), speakerUntilLine(m, lang)] : [];
  const line = over ? t("committee.meeting.cal_desc_online", lang) : t("committee.meeting.cal_desc", lang, { platform: meetingJoin(m, lang).platform });
  return [line, note, ...speaker].filter(Boolean).join(" ");
}

// Plain-text description used in calendars (Google / Outlook / .ics): the summary, that meeting's guest speaker
// (`ymd`: who, their service, the topic, until when) and how to join — never the speaker in the alarm (its title).
// A meeting that is `over`: no link, meeting code or passcode (its room may have been another).
function meetingDescription(site, lang, pageUrl, ymd, over = false) {
  const m = site.meeting || {};
  const j = over ? {} : meetingJoin(m, lang);
  const lines = [meetingSummary(site, lang, "", over)];
  const sp = ymd ? meetingSpeaker(m, ymd, lang) : null;
  if (sp) {
    lines.push("", t("committee.meeting.speaker", lang, { name: sp.name }) + (sp.position ? ` — ${sp.position}` : ""));
    if (sp.topic) lines.push(t("committee.meeting.speaker_topic", lang, { topic: sp.topic }));
    const until = speakerUntilLine(m, lang);
    if (until) lines.push(until);
  }
  if (j.url) lines.push("", `${t("committee.meeting.cal_join", lang, { platform: j.platform })}: ${j.url}`);
  if (j.id) lines.push(`${j.idLabel}: ${j.id}`);
  if (j.passcode) lines.push(`${t("committee.meeting.passcode", lang)}: ${j.passcode}`);
  if (pageUrl) lines.push("", `${t("committee.cal.details", lang)}: ${pageUrl}`);
  return lines.join("\n");
}

// "How the evening runs" at a meeting with a guest speaker: the opening (a moment of silence, the Serenity Prayer,
// the speaker's welcome and the topic's introduction) takes about 2 minutes, the talk about 20 (the chair's deck: "2
// minutes" in the chat at 18), then the questions until `speaker_until`.
const SPEAKER_OPENING_MIN = 2;
const SPEAKER_TALK_MIN = 20;
const minutesHhmm = (n) => `${pad2(Math.floor(n / 60) % 24)}:${pad2(n % 60)}`;

/**
 * The committee meeting's evening, part by part, in Central time (/meetings/ "How the evening runs"), from
 * config/site.yml `meeting:` start, speaker_until and end — the times the decks and flyers give:
 *   speaker  a meeting with a guest speaker: [{ key, at, about }] — "opening" at the start, "talk" about 2 minutes
 *            later, "questions" about 20 minutes after that (left out when that is not before speaker_until),
 *            "sharing" at speaker_until (coming events and workshop requests, special offers, the magazines'
 *            topics, GVR and RLV sharing — never committee business: the meeting is not a business meeting),
 *            "close" at the end (the Responsibility Statement, then the parking lot); `about`: an approximate time.
 *            [] without speaker_until (meetingSpeakerUntil: not set, or not between the start and the end)
 *   plain    a meeting without one (Nov 18 and Dec 16, 2026: a topic to share on until speaker_until, then the same
 *            second half): [{ key: "topic_hour", at: "7:00 – 8:00 PM" }]
 *   until, end  "7:30 PM" ("" without speaker_until), "8:00 PM"; talkMin: the talk's minutes (about 20)
 * `at` is the page language's clock ("7:02 PM", "7:02 p. m."); which one a date has is meetingSpeaker's.
 */
export function meetingEvening(m, lang = "en") {
  const cfg = meetingCfg(m);
  const start = meetingStart(cfg), end = meetingEnd(cfg), until = meetingSpeakerUntil(m);
  const plain = [{ key: "topic_hour", at: meetingTimeRange(cfg, lang) }];
  const out = { speaker: [], plain, until: until ? clockLabel(until, lang) : "", end: clockLabel(end, lang), talkMin: SPEAKER_TALK_MIN };
  if (!until) return out;
  const s = hhmmMinutes(start), u = hhmmMinutes(until);
  const at = (n) => clockLabel(minutesHhmm(n), lang);
  const talk = s + SPEAKER_OPENING_MIN, questions = talk + SPEAKER_TALK_MIN;
  out.speaker.push({ key: "opening", at: at(s), about: false });
  if (talk < u) out.speaker.push({ key: "talk", at: at(talk), about: true });
  if (questions < u) out.speaker.push({ key: "questions", at: at(questions), about: true });
  out.speaker.push({ key: "sharing", at: out.until, about: false }, { key: "close", at: out.end, about: false });
  return out;
}

/* ------------------------------------------------------------------ */
/*  Events                                                             */
/* ------------------------------------------------------------------ */
// Filter-chip groups on /events/ ("recurring" = a monthly event from config/site.yml
// `recurring_events:`, e.g. the booth at CityWide Dallas — a NETA 65 event, not a committee meeting;
// "neta65" / "ics" = an outside calendar feed from config/site.yml `sources.ics_feeds:` that lists NETA 65
// events, e.g. the neta65.org workshop calendar — shown with the NETA 65 events, not the GV/LV calendars)
const GROUP_OF = { committee: "committee", recurring: "neta", flyer: "neta", manual: "neta", ics: "neta", neta65: "neta", "gv-calendar": "calendar", "lv-calendar": "calendar" };

/**
 * Who holds an event, when it is not us: "lv" / "gv" for La Viña's or Grapevine's OWN event that the committee
 * shares (config/site.yml recurring_events `host:` — La Viña's monthly workshop on Zoom —, a content/events
 * file's `host:`, a dated flyer of such a series: build_data writes extra.host), else "" (ours: NETA 65).
 * Such an event is shown with the Grapevine / La Viña calendars (eventGroup), in that magazine's colour
 * (event-tone.js), as theirs in the search, and with them as the organizer for search engines.
 */
export function eventHost(it) {
  const h = String((it && it.extra && it.extra.host) || "").toLowerCase();
  return h === "lv" || h === "gv" ? h : "";
}

/** (round 50) Which magazine's calendar an event is from: "lv-calendar" / "gv-calendar" for a listing of La Viña's or
 *  Grapevine's own calendar (its category), and for a content/events file that writes up such a listing with `type:
 *  calendar` — its own page with the place, the days and the Spanish the listing lacked (the owner's full page for the
 *  Longview XLII Reunión, La Viña's listing, 2026-12-14): the calendar the sync matched it with (extra.also_on_calendar,
 *  build_data merge_calendar_duplicates), else the magazine its tags name (la-vina / grapevine). "" for anything else.
 *  Such a file is shown as the listing was — with the GV & LV calendars, "La Viña calendar", in La Viña's colour —
 *  never as one of ours (NETA 65), and its `organizer:` is who holds it. */
export function calendarOf(it) {
  if (!it || typeof it !== "object") return "";
  if (it.category === "lv-calendar" || it.category === "gv-calendar") return it.category;
  const x = it.extra || {};
  if (it.category !== "manual" || String(x.type || "") !== "calendar") return "";
  if (x.also_on_calendar === "lv-calendar" || x.also_on_calendar === "gv-calendar") return x.also_on_calendar;
  const tags = Array.isArray(it.tags) ? it.tags.map((t) => String(t).toLowerCase()) : [];
  return tags.includes("la-vina") ? "lv-calendar" : tags.includes("grapevine") ? "gv-calendar" : "";
}

function eventGroup(it) {
  if (eventHost(it)) return "calendar";
  if (calendarOf(it)) return "calendar";
  if (GROUP_OF[it.category]) return GROUP_OF[it.category];
  if (it.source === "calendar") return "calendar";
  return "neta";
}

function siteAbs(site, url) {
  const b = String(site?.url || "").replace(/\/$/, "");
  return b + (String(url).startsWith("/") ? url : "/" + url);
}

// One of the site's own pages or files this module writes in a language ("/events/", "/meetings/weekly-open-gv.ics",
// "/events.ics" → "/es/…": each is built in both languages)
function localPath(url, lang) {
  if (!url || /^(https?:|mailto:|tel:|#)/.test(url)) return url;
  const u = url.startsWith("/") ? url : "/" + url;
  if (/^\/(en|es)(\/|$)/.test(u)) return u; // already language-prefixed
  return lang && lang !== "en" ? `/${lang}${u}` : u;
}

// A link from the data — an event's `url:`, free text — in a language (round 39): one of our pages gets its "/es/"
// ("/events/" → "/es/events/"), a file of the site ("/bulletin/files/flyer.pdf", anything in /assets/) keeps its one
// address unless the build writes it in that language too (eleventy.config.js langPath) — never
// "/es/bulletin/files/flyer.pdf", which does not exist (a Spanish card's link, its QR code and its slide led nowhere)
function dataPath(url, lang) {
  if (!url || /^(https?:|mailto:|tel:|#)/.test(url)) return url;
  const u = url.startsWith("/") ? url : "/" + url;
  return /^\/(en|es)(\/|$)/.test(u) ? u : langPath(u, lang);
}

// Where a link to OUR committee meeting goes: its own section of the Meetings page. The weekly open meetings come
// first there, so a plain /meetings/ would open on someone else's meeting. Its cards on /events/, its calendar
// entries (the .ics URL and the "Details:" line of the description), the countdowns' calendar files, the reports
// and the monthly digest all link here (localPath / langPath add /es/; scripts/sync/build_data.py and
// scripts/notify/send_digest.py write the same). A link to the page as a whole (the menu, the search, the sitemap,
// the booth's "Meetings you can join") stays /meetings/.
export const COMMITTEE_MEETING_PATH = "/meetings/#committee-meeting";

// Element ids already used on the committee pages / layout. A bulletin post or
// manual event whose file name slug equals one of these gets a prefixed anchor
// instead, so a deep link never jumps to the wrong place.
const RESERVED_IDS = new Set([
  "main", "mobile-drawer", "subscribe", "how-docs", "how-to-post", "share-photos", "how-events", "albums",
  "ev-upcoming-title", "ev-next-title", "cm-preview", "cm-preview-title", "cm-lb-i18n", "item",
  "ev-weekly", "ev-weekly-title", "ev-weekly-gv", "ev-weekly-lv",
  // /events/' pinned section (round 30): our two monthly meetings, the next Grapevine Meeting's card
  "ev-pinned", "ev-pinned-title", "ev-next-gvm", "ev-next-gvm-title",
  // (round 37) a monthly series' own page is /events/series/<key>/ (seriesPagePath): an event whose page were
  // /events/series/ would sit on top of them
  "series",
]);
// Anchor for a hand-written item: its file-name slug (the data links to
// "/events/#<slug>" and "/bulletin/#<slug>"), else a stable fallback.
function itemAnchor(slug, fallback) {
  const s = String(slug || "");
  if (/^[a-z0-9][a-z0-9-]{0,99}$/.test(s) && !RESERVED_IDS.has(s) && !/^(month-|docs-|cm-)/.test(s)) return s;
  return fallback;
}

// A writing or recording workshop, by its title (English or Spanish) — cmWorkshops
const WORKSHOP_RE = /(writing|recording) workshop|taller de (escritura|grabaci)/i;

// The id of an event's card on /events/ ("ev-recurring-citywide-dallas-2026-10-10"), so other
// pages (home, search, the bulletin) can link straight to it.
export function eventAnchor(it) {
  return itemAnchor(it?.extra?.slug, "ev-" + slugify(String(it?.id || "").replace(/^ev:/, "")));
}

// "Zoom", "Online", "En línea"… as a location really means "online on <platform>".
const ONLINE_PLACE = /^(zoom|online|virtual|en l[ií]nea|google meet|meet|microsoft teams|teams|webex|skype|facebook live|youtube( live)?)$/i;

/**
 * An event's "Add to calendar" links → { gcal, outlook }: Google Calendar's and Outlook.com's "add an event" pages,
 * with its title, its times (an all-day event: its days), its place (calLocation) and its description (calDescription:
 * its summary, how to join, its flyer, its page). The browser builds the same addresses from the card's .ics data
 * (src/assets/js/committee.js CM.calLinks: the same fields, in the same order).
 * opt.brief (since round 35): the same links WITHOUT the description (no details=, no body=) — title, times and place.
 * /events/' cards carry these (shapeEvent: ev.gcalBrief / ev.outlookBrief, events.njk calMenu), and committee.js puts
 * the full ones in when a menu opens: ~110 cards, each with its whole description twice in its links, were about
 * three quarters of what a reader without a browser (an AI tool's fetch) took from the page — one stopped reading in
 * June 2027 and never got to the Fall Assembly. A brief link still works without JavaScript.
 */
export function calendarLinks(ev, opt = {}) {
  const text = ev.title;
  const details = ev.calDescription || "";
  const location = ev.calLocation || "";
  let gDates, oStart, oEnd;
  if (ev.allDay) {
    gDates = `${ymdCompact(ev.startYmd)}/${ymdCompact(ymdAddDays(ev.endYmd, 1))}`;
    oStart = ev.startYmd;
    oEnd = ymdAddDays(ev.endYmd, 1);
  } else {
    gDates = `${utcStamp(new Date(ev.startMs))}/${utcStamp(new Date(ev.endMs))}`;
    oStart = new Date(ev.startMs).toISOString().replace(/\.\d{3}/, "");
    oEnd = new Date(ev.endMs).toISOString().replace(/\.\d{3}/, "");
  }
  // (brief: the description's field left out, never sent empty)
  const q = (o) => Object.entries(o).filter(([k]) => !(opt.brief && (k === "details" || k === "body")))
    .map(([k, v]) => `${k}=${encodeURIComponent(v)}`).join("&");
  return {
    gcal: "https://calendar.google.com/calendar/render?" + q({ action: "TEMPLATE", text, dates: gDates, details, location, ctz: TZ }),
    outlook: "https://outlook.live.com/calendar/0/action/compose?" + q({ rru: "addevent", subject: text, startdt: oStart, enddt: oEnd, allday: ev.allDay ? "true" : "false", body: details, location }),
  };
}

/**
 * Normalize db.events items + the computed committee meetings into one list
 * of display-ready events for a language.
 *
 * @param {object[]} items   db.events.items
 * @param {object}   site    `site` global (config)
 * @param {string}   lang    "en" | "es"
 * @param {object}   [opt]   { monthsBack: 3, monthsAhead: meetingMonthsAhead(site, now) — through config/site.yml
 *                            `events_until`'s month, at least 12 (MEETING_MONTHS_AHEAD) —, now: Date }
 * @returns {object[]} sorted by start (soonest first)
 */
export function normalizeEvents(items, site, lang = "en", opt = {}) {
  const now = (opt.now || new Date()).getTime();
  const m = site?.meeting || {};
  const out = [];
  const seen = new Set();
  const meetingPage = siteAbs(site, localPath(COMMITTEE_MEETING_PATH, lang));

  // 1) Committee meetings — always computed from config/site.yml, so the
  //    calendar is right even if the daily data sync failed.
  //    (Titles/summaries are fixed human text — never machine translation.)
  //    Each date with its own guest speaker (meetingSpeaker: extra.speaker, its summary and calendar text); the
  //    title, the times and the calendar uid (ev-committee-<ymd>) stay the same with or without one. Its flyer is
  //    the one the sync found for that date on the Drive (events.json: meeting.flyer_match), when it has one.
  const mTitle = meetingTitle(site, lang);
  const join = meetingJoin(m, lang);
  const synced = new Map((items || []).filter((it) => it && it.category === "committee" && it.extra).map((it) => [it.id, it.extra]));
  //    A date that is over (the calendar files keep 90 days) was held "Online", with no link or meeting code: the
  //    move to Google Meet changed the platform for the dates before it.
  //    The months: the caller's (opt.monthsAhead), else this month and the ones after it through `events_until`'s
  //    month, at least the 12 after it (meetingMonthsAhead — the sync writes a record for each of these dates:
  //    meeting.window_months, the same number) — /events/, the events' own pages and the search take this default,
  //    /events.ics asks for the same number itself.
  const ahead = opt.monthsAhead ?? meetingMonthsAhead(site, now);
  for (const d of meetingDates(m, opt.monthsBack ?? 3, ahead, new Date(now))) {
    const id = `ev:committee:${d.ymd}`;
    seen.add(id);
    const speaker = meetingSpeaker(m, d.ymd, lang);
    const fx = synced.get(id) || {};
    const over = Date.parse(d.end) <= now;
    out.push(shapeEvent({
      id, source: "committee", kind: "event", category: "committee", lang: "en",
      url: COMMITTEE_MEETING_PATH, title: mTitle, summary: meetingSummary(site, lang, d.ymd, over),
      date: d.start, is_new: false, _i18nTitle: true,
      extra: { start: d.start, end: d.end, all_day: false, location: over ? t("committee.events.online", lang) : join.platform,
        online_url: over ? null : join.url || null,
        flyer_url: fx.flyer_url || null, flyer_thumb: fx.flyer_thumb || null, ...(speaker ? { speaker } : {}) },
    }, site, lang, now, meetingDescription(site, lang, meetingPage, d.ymd, over)));
  }

  // (round 50) The flyer each monthly series' own dates carry (build_data.pick_flyer: the series' flyer with no day in
  // its name — La Viña's "Taller Mensual … - jueves, 3 p. m. (hora del Este)"): a date the host MOVED (extra.series_of:
  // Wednesday, December 16 for Thursday, December 24) never shows it — it names the rule's weekday and time, not the
  // moved date's, and sent people to the wrong day. A flyer of its own (a dated one) stays. (Since the review of round
  // 50 each flyer's picture too: series → Map(flyer address → its picture), for the series' page — shapeEvent.)
  const ruleFlyers = new Map();
  for (const it of items || []) {
    const x = (it && it.category === "recurring" && it.extra) || null;
    if (!x || !x.series || !x.flyer_url) continue;
    if (!ruleFlyers.has(x.series)) ruleFlyers.set(x.series, new Map());
    const own = ruleFlyers.get(x.series);
    if (!own.has(String(x.flyer_url))) own.set(String(x.flyer_url), x.flyer_thumb || "");
  }

  // 2) Everything else (Drive flyers, manual events, TX GV/LV calendar, .ics feeds)
  for (const it of items || []) {
    if (!it || it.status === "gone" || it.kind !== "event") continue;
    if (it.category === "committee") {
      // Already covered above unless it is outside the computed window.
      // Compare by the meeting's date in Central time (an evening meeting is
      // already "tomorrow" in UTC).
      const raw = it.extra?.start || it.date || "";
      const inst = parseInstant(raw);
      const ymd = isYmd(raw) ? raw : inst ? chicagoYmd(inst) : "";
      if (seen.has(`ev:committee:${ymd}`) || seen.has(it.id)) continue;
    }
    if (seen.has(it.id)) continue;
    seen.add(it.id);
    const ev = shapeEvent(it, site, lang, now, undefined, { ruleFlyers });
    if (ev) out.push(ev);
  }
  return out.filter(Boolean).sort((a, b) => a.startMs - b.startMs || a.title.localeCompare(b.title));
}

/** An event's title without the spaces a calendar left inside its brackets: "XLII … ( A.A. Un camino a la vida )"
 *  → "XLII … (A.A. Un camino a la vida)" (also after "¿" / "¡"), so no ")" sits on a line of its own. The one rule
 *  for every place an event's title shows: /events/ and /events.ics (shapeEvent), the month pages — the poster,
 *  the Dates row, the message (monthly.js dateRow) — and the month's calendar file (monthIcs, from shapeEvent), the
 *  site search (library.js tidyTitle: the title and its original), and through cmTidyTitle the Tracker's list of
 *  events, Home's event cards, the /digest/ page (the month's events, an event among what is new; its texts to copy:
 *  community.js monthlyDigestText) and What's New; the district report's coming events and the Area report's events
 *  (report.js) and the RSS feeds (src/pages/feed.11ty.js) call it too; the monthly e-mail has its twin for the brackets
 *  (scripts/notify/send_digest.py tidy_brackets). Since round 43 the title gives no way in either (withoutJoinInTitle
 *  below; `lang`: the language of what a title that was nothing else says in its place). */
export function tidyBrackets(s, lang = "en") {
  return withoutJoinInTitle(String(s ?? ""), lang).replace(/([(¿¡])\s+/g, "$1").replace(/\s+\)/g, ")");
}

/**
 * Where an event (an events.json item) is held, in a language, as its card shows it → { location, locationTba,
 * platform }: the place in this language — content/events `location_es` / `location_en` → i18n.location (build_data
 * also writes "Lugar por anunciarse" for an English "Venue to be announced"), else as written, else the data's city
 * and state —; `locationTba` for a place that is not known yet (extra.location_tba); and the platform of an online
 * event — "Zoom" as the location of an online event is the platform, not a place (the location is then ""). The one
 * rule shapeEvent uses for the cards, and eventLeaf for the event's place in each language (since round 35).
 */
function eventLocation(it, lang, committee = false) {
  const x = (it && it.extra) || {};
  const locText = String(H.pickLang(it, "location", lang) || x.location || "").trim();
  let location = [locText, !locText && x.city ? [x.city, x.state].filter(Boolean).join(", ") : ""].filter(Boolean).join("");
  const locationTba = !!location && x.location_tba === true;
  let platform = committee ? "" : String(x.platform || "").trim();
  if (!committee && location && (ONLINE_PLACE.test(location.trim()) || (platform && location.trim().toLowerCase() === platform.toLowerCase()))) {
    if (!platform && !/^(online|virtual|en l[ií]nea)$/i.test(location.trim())) platform = location.trim();
    location = "";
  }
  return { location, locationTba, platform };
}

function shapeEvent(it, site, lang, now, descOverride, opt = {}) {
  const x = it.extra || {};
  // Its days and times (all-day: midnight to the midnight after its last day; a timed event without an end:
  // one hour) — eventSpan, the rule the home page, the monthly toolkit and the report use too.
  const span = eventSpan(it);
  if (!span) return null;
  const { allDay, startMs, endMs, startYmd, endYmd } = span;
  const start = new Date(startMs), end = new Date(endMs);
  const startNoon = new Date(startYmd + "T12:00:00Z");
  // An event over several days (an Area assembly, Fri–Sun): a date RANGE on the card, its tile and in the
  // calendars. A timed event that only runs past midnight (7 PM – 1 AM) is not one (central-time.js spansDays: the
  // rule of every page).
  const multiDay = spansDays(startYmd, endYmd, endMs - startMs, allDay);
  const nDays = Math.round((Date.parse(endYmd + "T12:00:00Z") - Date.parse(startYmd + "T12:00:00Z")) / 864e5) + 1;
  // content/events `tentative: true` (or STATUS:TENTATIVE in an outside calendar): details not final yet.
  const tentative = x.tentative === true;
  // content/events `cancelled: true` (since round 37; extra.cancelled — db.events.cancelled, never among the events
  // the pages list): it will not take place. Its notice page (src/pages/event-share-cancelled.njk) and the calendar
  // feeds' entry (buildIcs: STATUS:CANCELLED, "Cancelled:" before its title, no reminder) read these events.
  const cancelled = x.cancelled === true;
  const group = eventGroup(it);
  const committee = it.category === "committee";
  // A date of a monthly event from config/site.yml `recurring_events:` (build_data.recurring_events):
  // its "every month" line is written from its rule (extra.rule) exactly like the committee meeting's, with
  // the time zone; the data's own recurrence_label (both languages, no zone) is the fallback, given the zone.
  const recurring = it.category === "recurring";
  // An outside calendar (GV/LV websites, .ics feeds) that gives only a date did not list
  // a start time — and its own event page may not either (La Viña's "Taller Mensual"
  // page shows just the date and the Zoom link). So those say "Time not listed — see
  // event details", never "All day". Only Drive flyers and hand-written events are
  // really "All day".
  const timeNotListed = allDay && it.source === "calendar" && /^https?:\/\//.test(it.url || "");
  const title = tidyBrackets(it._i18nTitle ? it.title : (H.pickLang(it, "title", lang) || it.title || ""), lang);
  const summary = it._i18nTitle ? it.summary : (H.pickLang(it, "summary", lang) || "");
  const recurrence = recurring ? (recurrenceText(x.rule, lang) || withZone(String(H.pickLang(it, "recurrence_label", lang) || x.recurrence_label || ""), lang)) : "";
  // The committee wrote this event in both languages (config/site.yml title / title_es, or a
  // content/events file's title_es / summary_es): the other language's text is not a foreign-language
  // original, so no language pill and no lang="…" on it. (Anything machine-translated keeps them.)
  const ownWords = !it._i18nTitle && ownLangs(it).includes(lang);
  const past = x.past === true || endMs <= now;

  // Labels (all in Central time — the Area's time zone)
  const tileSrc = allDay ? startNoon : start;
  const tileOpts = allDay ? { timeZone: "UTC" } : {};
  const part = (d, o) => fmt(d, lang, { ...o, ...tileOpts }).replace(/\.$/, "");
  const tile = { mon: part(tileSrc, { month: "short" }), day: part(tileSrc, { day: "numeric" }), wd: part(tileSrc, { weekday: "short" }), range: false };
  if (multiDay) {
    // "MAR · 19–21 · Fri–Sun" (a range across two months: "MAR–APR · 30–2 · Tue–Fri")
    const endSrc = allDay ? new Date(endYmd + "T12:00:00Z") : new Date(endMs - 1);
    const mon2 = part(endSrc, { month: "short" });
    tile.mon = mon2 === tile.mon ? tile.mon : `${tile.mon}–${mon2}`;
    tile.day = `${tile.day}–${part(endSrc, { day: "numeric" })}`;
    tile.wd = `${tile.wd}–${part(endSrc, { weekday: "short" })}`;
    tile.range = true;
  }
  let dateLabel, timeLabel = "", rangeLabel = "";
  if (allDay) {
    const a = new Date(startYmd + "T12:00:00Z"), b = new Date(endYmd + "T12:00:00Z");
    dateLabel = startYmd === endYmd
      ? cap(fmt(a, lang, { weekday: "long", month: "long", day: "numeric", year: "numeric", timeZone: "UTC" }))
      : cap(fmtRange(a, b, lang, { weekday: "long", month: "long", day: "numeric", year: "numeric", timeZone: "UTC" }));
    // "Fri, Mar 19 – Sun, Mar 21, 2027" / "Vie, 19 de mar – dom, 21 de mar de 2027"
    if (multiDay) rangeLabel = cap(fmtRange(a, b, lang, { weekday: "short", month: "short", day: "numeric", year: "numeric", timeZone: "UTC" }));
    timeLabel = timeNotListed ? t("committee.events.time_not_listed", lang)
      : multiDay ? t("committee.events.n_days", lang, { n: nDays }) : t("committee.events.all_day", lang);
  } else {
    dateLabel = cap(fmt(start, lang, { weekday: "long", month: "long", day: "numeric", year: "numeric" }));
    if (multiDay) {
      // "Fri, Mar 19, 6:00 PM CDT – Sun, Mar 21, 12:00 PM CDT": the times are in the range itself
      rangeLabel = cap(fmtRange(start, end, lang, { weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit", timeZoneName: "short" }));
      dateLabel = cap(fmtRange(start, end, lang, { weekday: "long", month: "long", day: "numeric", year: "numeric" }));
    } else if (span.hasEnd) timeLabel = cap(clockRange(start, end, lang)); // ("Vie, 2 de oct, 7:00 p. m. – …": over 12 hours)
    // no end in the data: the start alone, as on the home page and the monthly toolkit — never the hour the
    // calendars assume presented as its end
    else timeLabel = fmt(start, lang, { hour: "numeric", minute: "2-digit", timeZoneName: "short" });
  }
  const monthKey = startYmd.slice(0, 7);
  const monthLabel = cap(fmt(new Date(monthKey + "-15T12:00:00Z"), lang, { month: "long", year: "numeric", timeZone: "UTC" }));
  // "Sep 2026" / "Sept 2026": the month jump chips on /events/
  const monthShort = cap(fmt(new Date(monthKey + "-15T12:00:00Z"), lang, { month: "short", year: "numeric", timeZone: "UTC" })).replace(/\.(?=\s|$)/, "");

  // (a committee meeting: its section on /meetings/ — also a date of events.json outside normalizeEvents' window,
  // or one an older sync wrote with plain "/meetings/")
  let link = committee ? localPath(COMMITTEE_MEETING_PATH, lang) : it.url ? dataPath(it.url, lang) : "";
  // (round 50: a moved date of a series never carries the series' own flyer — normalizeEvents' ruleFlyers; seriesFlyers:
  // that series' regular flyers, which a moved date's page never shows — not even among "Flyers of similar events")
  const seriesFlyers = !recurring && x.series_of ? opt.ruleFlyers?.get(String(x.series_of)) || null : null;
  const ruleFlyer = !!x.flyer_url && !!seriesFlyers?.has(String(x.flyer_url));
  const flyerView = ruleFlyer ? null : x.flyer_url || (it.source === "drive" && /drive\.google\.com/.test(it.url || "") ? it.url : null);
  // Its link, preview and picture (flyerLinks: the data's own picture — a Drive flyer's, an outside calendar's
  // image —, else the Drive's picture of the file; none: /events/ shows the tile's own flyer icon instead).
  const flyer = flyerLinks(flyerView, ruleFlyer ? "" : x.flyer_thumb);
  // The place in this language and the platform (eventLocation: a "Zoom" place is the platform, not a place); a
  // place that is not known yet is plain text on the card — no map pin, no address in the calendars.
  const { location, locationTba, platform } = eventLocation(it, lang, committee);
  const online = x.online_url || null;
  const isOnline = !committee && !!(online || x.online === true || platform);
  // The meeting ID or code people type into the meeting app (config/site.yml recurring_events `meeting_id:` — La
  // Viña's monthly workshop's Zoom ID, the Grapevine Meeting's Google Meet code): a line on the card and in the
  // calendars' description, "Meeting code" for a code with letters (meetingIdKey). (The committee meeting's own is
  // on /meetings/ and in its calendar text — meetingDescription.)
  const meetingId = committee ? "" : String(x.meeting_id || "").trim();
  const meetingIdLabelKey = meetingIdKey(meetingId);
  // A committee meeting's guest speaker (normalizeEvents: meetingSpeaker; an events.json date outside its window:
  // the sync's extra.speaker, in both languages) → { name, position, topic } for the cards, else null
  const sp = committee && x.speaker && typeof x.speaker === "object" && x.speaker.name ? x.speaker : null;
  const inLang = (v) => (v && typeof v === "object" ? String(v[lang] || v.en || "") : String(v || ""));
  const speaker = sp ? { name: String(sp.name), position: inLang(sp.position), topic: inLang(sp.topic) } : null;
  // Who to write to about it (recurring_events `contact:` — La Viña's workshop: lveditorial@aagrapevine.org): a line
  // of its own on the card, never only inside the summary (the card shows 3 lines of it), and a line in the
  // calendars' description. A plain e-mail address only (build_data checks the same shape): it becomes a mailto: link.
  // (round 46: a content/events file's `contact:` too)
  const contactRaw = committee ? "" : String(x.contact || "").trim();
  const contact = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$/.test(contactRaw) ? contactRaw : "";
  // (round 46) An online event whose link is shared on request: held online (a content/events file's `online: zoom` —
  // extra.online, extra.platform), no link to publish, and whom to write to (`contact:`) — the four Grapevine Area
  // Chairs Service Meetings of 2027, "write to grapevine@neta65.org for the Zoom link". Its way in is to write:
  // askLabel "Ask by e-mail for the Zoom link" ("Ask by e-mail for the link" without a platform) — it says what the
  // button does: it opens an e-mail, it is not the link —; askLink, while it is still to come and not cancelled,
  // { href (mailto: with a subject that says what is asked and names the event and its day: "Zoom link request:
  // <title> — Wednesday, January 13, 2027" / "Solicitud del enlace de Zoom: <title> — miércoles, 13 de enero de 2027",
  // no article to agree with the title), label, short (a phone's button: "Ask by e-mail" / "Pedir por correo", the
  // label's first words, with or without a platform) } — the button /events/' card and its page's hero show where an
  // online event's "Join online" would be (events.njk, partials/event-page.njk). The short words are always a part of
  // the label, as every short/full pair of the site's buttons is (WCAG 2.5.3 Label in Name: a voice-control user says
  // what the button shows, and its name — the label — must contain it; tests/test_a11y_layout.py LabelInName), and
  // they keep the verb (round 46's final review: "Zoom link" on a phone promised the link itself). Its calendar text
  // says "Online on Zoom" and "Ask by e-mail for the Zoom link: <address>" (not "Contact: <address>"), and its place
  // there is "Online on Zoom", as an event with a link has its link.
  const askFor = isOnline && !online && !!contact;
  const askLabel = !askFor ? "" : platform ? t("committee.events.ask_link", lang, { platform }) : t("committee.events.ask_link_plain", lang);
  const askWhen = lang === "es" ? dateLabel.charAt(0).toLowerCase() + dateLabel.slice(1) : dateLabel;
  const askLink = askFor && !past && !cancelled ? {
    href: `mailto:${contact}?subject=${encodeURIComponent(platform
      ? t("committee.events.ask_link_subject", lang, { platform, title, when: askWhen })
      : t("committee.events.ask_link_subject_plain", lang, { title, when: askWhen }))}`,
    label: askLabel, short: t("committee.events.ask_link_short", lang),
  } : null;
  // A hand-written event links to its own card on /events/ ("/events/#slug"):
  // no title link / "details" button for that — the calendar entry keeps it.
  const selfLink = /^\/(?:[a-z]{2}\/)?events\/?(?:#.*)?$/.test(link);
  const body = x.body_md ? String(H.pickLang(it, "body_md", lang) || x.body_md || "").trim() : "";

  // Text for calendars. Its link (the .ics URL, "Details: …" in the description, the Google / Outlook links):
  // since round 37 the event's OWN page on this site, "/events/<anchor>/" (eventPageHref: every event /events/ lists
  // has one — a date of a monthly series, one from the magazines' calendars and one that is over too, while
  // events.json keeps it: 90 days for a series' date, as long as the calendar files keep its entry), never its outside
  // page (its page links to that) nor its card on /events/. A committee meeting's page is its section on /meetings/
  // (COMMITTEE_MEETING_PATH), as before; so is a date of a monthly series whose own page is one of ours
  // (config/site.yml recurring_events `url:` — the Grapevine Meeting's "/meetings/#grapevine-meeting": its countdown,
  // how to join and its next dates are there): it keeps that link — the countdowns (/meetings/, /events/' pinned
  // card: cmSeriesNext's next date, worked out from the settings even before events.json lists it) hand ONE date's
  // link and text to every date they roll on to, so it must be the series' own, never a date's page (nor its series'
  // page, which is only written while events.json has a date of it still to come).
  // A cancelled event has no card on /events/ (since round 37): its link is its notice page while its day is still to
  // come — at the address its page had (eventPagePath) —, then the top of /events/. An anchor unfit for an address
  // (an id written by hand: no page) keeps the old rule (cardUrl).
  // cardUrl — the link before round 37, kept for the booth's countdown QR code (booth.js) and the presentations'
  // event rows and La Viña workshop slide (presentations.js), which round 37 leaves as they were: the event's own link
  // when it has one (an outside page, or one of ours), else its card on /events/ — but only while /events/ has that
  // card (a date of a monthly series that has passed is not on the page any more: events.njk lists a series' dates
  // still to come, and its "Past events" leave the series out), else the top of /events/; a cancelled event's: its
  // notice page, as detailsUrl.
  const anchor = eventAnchor(it);
  const onEventsPage = !committee && !(recurring && past) && !cancelled;
  const seriesHome = recurring && !!link && !selfLink && link.startsWith("/");
  const cardUrl = cancelled
    ? siteAbs(site, !past && EVENT_PAGE_ANCHOR.test(anchor) ? eventPagePath({ anchor }, lang) : localPath("/events/", lang))
    : link && !selfLink
      ? (link.startsWith("/") ? siteAbs(site, link) : link)
      : siteAbs(site, localPath("/events/", lang)) + (onEventsPage ? "#" + anchor : "");
  const detailsUrl = cancelled || seriesHome ? cardUrl
    : committee || EVENT_PAGE_ANCHOR.test(anchor) ? siteAbs(site, eventPageHref({ anchor, committee, past }, lang))
    : cardUrl;
  if (selfLink) link = "";
  // An event that is over (the calendar files keep it 90 days, for their subscribers) still says where it was — its
  // place, or "Online on Zoom" — but no longer how to join: no link, no meeting ID or code, and none of its summary's
  // sentences that give one (withoutJoinDetails). A room is not kept once its event is over: the committee's old
  // Zoom room, retired with the move to Google Meet, stayed in the files with the workshop of October 3, 2026 that
  // had used it. (The committee meeting's own dates that are over come as "Online": normalizeEvents.)
  const onlineLabel = platform ? t("committee.events.online_on", lang, { platform }) : t("committee.events.online", lang);
  // (a cancelled event, like one that is over: no way to join it — its place, or "Online on Zoom", stays)
  const joinLink = past || cancelled ? "" : online || "";
  // A cancelled event's own words for people (content/events `cancelled_note:`, extra.cancelled_note {lang: text}):
  // the page language's, else the other one's — never machine-translated; "" without one. cancelledNoteLang: the
  // language it is written in (the notice page marks the other language's note lang="…" for screen readers).
  const notes = cancelled && x.cancelled_note && typeof x.cancelled_note === "object" ? x.cancelled_note : {};
  const noteOf = (l) => String(notes[l] || "").replace(/\s+/g, " ").trim();
  const otherLang = lang === "en" ? "es" : "en";
  const cancelledNoteLang = !cancelled ? "" : noteOf(lang) ? lang : noteOf(otherLang) ? otherLang : "";
  const cancelledNote = cancelledNoteLang ? noteOf(cancelledNoteLang) : "";
  const descLines = [];
  if (descOverride) descLines.push(descOverride);
  else if (cancelled) {
    // A cancelled event's calendar entry (since round 37): first that it is cancelled (its own note, else "Cancelled —
    // this event will not take place."), then its summary without how to join (withoutJoinDetails), then its link
    // (its notice page) — no join link, no meeting ID, no flyer.
    descLines.push(cancelledNote ? `${t("evcancel.ics_prefix", lang)}: ${cancelledNote}` : t("evcancel.ics_note", lang));
    const safe = withoutJoinDetails(summary);
    if (safe) descLines.push("", safe);
    descLines.push("", `${t("committee.cal.details", lang)}: ${detailsUrl}`);
  } else {
    // Google / Outlook links cannot say "tentative" — the first line of the description does.
    if (tentative) descLines.push(`${t("committee.events.tentative", lang)}. ${t("committee.events.tentative_help", lang)}`, "");
    const calSummary = past ? withoutJoinDetails(summary) : summary;
    if (calSummary) descLines.push(calSummary);
    if (recurrence) descLines.push(recurrence);
    if (locationTba) descLines.push(location);
    // (round 46: an online event whose link is shared on request says so too — askFor —, and where to ask)
    if (online || askFor) descLines.push("", joinLink ? `${onlineLabel}: ${joinLink}` : onlineLabel);
    if (meetingId && !past) descLines.push(...(online ? [] : [""]), `${t(meetingIdLabelKey, lang)}: ${meetingId}`);
    if (contact) descLines.push(`${askLink ? askLabel : t("committee.events.contact", lang)}: ${contact}`);
    if (flyerView) descLines.push(`${t("committee.events.flyer", lang)}: ${flyerView}`);
    // Date-only outside event: the calendar shows it as all-day, so the note says the time was not listed — and,
    // since round 37 (its "Details:" line is its page here, which knows no more of the time), points to its own
    // outside page, the organizer's, which gives it (timeNotListed: it has one; never its flyer, listed above).
    const timeAt = timeNotListed && link !== flyerView ? link : "";
    // (round 44) the links of its own text, while it is still to come — "Agenda: https://docs.google.com/…"
    // (textLinks: the plain words above keep a link's words, not its address)
    if (!past) descLines.push(...textLinks(body, online, [flyerView, timeAt, detailsUrl]));
    if (timeAt) descLines.push("", `${t("committee.events.time_not_listed", lang)}: ${timeAt}`);
    if (detailsUrl !== flyerView) {
      descLines.push(...(timeAt ? [] : [""]), `${t(timeNotListed && !timeAt ? "committee.events.time_not_listed" : "committee.cal.details", lang)}: ${detailsUrl}`);
    }
  }
  const calDescription = descLines.join("\n").trim();
  const place = locationTba ? "" : location;
  const calLocation = committee ? (joinLink || location) : [place, !place && (online || askFor) ? joinLink || onlineLabel : ""].filter(Boolean).join("");

  const ev = {
    id: it.id,
    anchor,
    uid: slugify(String(it.id).replace(/:/g, "-"), 90),
    // (round 50: a content/events file written for a magazine's calendar listing takes that calendar's category —
    // calendarOf —: its badge, colour and lede say so as the listing's did; its record, ev.item, stays "manual")
    group, committee, category: calendarOf(it) || it.category || "", source: it.source || "",
    // "lv" / "gv": La Viña's or Grapevine's own event (eventHost) — its colour, the organizer for search engines
    host: eventHost(it), meetingId, meetingIdKey: meetingIdLabelKey, contact,
    // (round 46) an online event whose link is shared on request: "Ask by e-mail for the Zoom link" (mailto:), null
    // otherwise
    askLink,
    // a committee meeting's guest speaker { name, position, topic } (cards only: never JSON-LD, never the alarm)
    speaker,
    // recurrence: "Every second Saturday of the month · 5:00 – 8:00 PM Central time" (calendars, search);
    // the card, which already shows the time, uses only the day part: "Every second Saturday of the month".
    recurring, series: recurring ? String(x.series || "") : "", recurrence, recurrenceDay: recurrence.split(" · ")[0], ownWords,
    // a date the host moved: an outside calendar's listing of a month the series' rule skips (build_data
    // series_moved_dates) or a dated Drive flyer of the series on another day (series_dated_flyers): that
    // month's date of the series — a card of its own on /events/ with the series' other dates (since round 30 every
    // date is; cmCollapseRecurring never marks it `later`)
    seriesOf: recurring ? "" : String(x.series_of || ""),
    title, summary, body, item: it,
    platform, isOnline,
    allDay, startMs, endMs, startYmd, endYmd, multiDay, nDays,
    // (a timed event's end came from the data: without one its endMs is the hour the calendars assume — eventLd then
    // gives search engines no endDate)
    hasEnd: span.hasEnd,
    startIso: allDay ? startYmd : start.toISOString(),
    endIso: allDay ? endYmd : end.toISOString(),
    // stays listed through its last day (an all-day event until midnight Central after its last day)
    expireIso: end.toISOString(),
    tile, dateLabel, timeLabel, rangeLabel, monthKey, monthLabel, monthShort,
    // (round 50) a day only, from an outside calendar: its lists say "Time not listed — see event details"; its own
    // page says it otherwise (ownTimeLabel) — the page IS its details
    timeNotListed,
    shareWhen: [dateLabel, timeLabel].filter(Boolean).join(" · "),
    tentative, locationTba,
    // (since round 37) it will not take place; its own note ("" without one) and the note's language; its title in the
    // calendar files — "Cancelled: …" / "Cancelado: …" for a cancelled event (buildIcs), else its title
    cancelled, cancelledNote, cancelledNoteLang, calTitle: cancelled ? `${t("evcancel.ics_prefix", lang)}: ${title}` : title,
    shortLabel: cap(fmt(tileSrc, lang, { month: "short", day: "numeric", ...tileOpts })).replace(/\.(?=\s|$)/, ""),
    // One line for the next meeting: "Wednesday, October 21 · 7:00 PM CDT" (committee.js keeps it current)
    whenLabel: allDay ? dateLabel : cap(fmt(start, lang, { weekday: "long", month: "long", day: "numeric" })) + " · " + fmt(start, lang, { hour: "numeric", minute: "2-digit", timeZoneName: "short" }),
    location, online, link, linkExternal: /^https?:/.test(link || ""),
    // the calendars' link (its page here, since round 37) · the link the booth's QR code and the presentations' rows
    // keep (its own link, else its card: see above)
    detailsUrl, cardUrl,
    flyer,
    // (round 50 review) a moved date's series' regular flyers ([] for any other event: { view, preview, thumb } each,
    // flyerLinks): never shown on its page, not even among "Flyers of similar events" — a moved date with a dated flyer
    // of its own too (November 18's) —, and the series' page keeps the first as the series' flyer when that date is
    // its next and has none of its own (event-page-model.js)
    ruleFlyers: seriesFlyers ? [...seriesFlyers].map(([view, thumb]) => flyerLinks(view, thumb)).filter(Boolean) : [],
    isNew: !!it.is_new && !committee,
    past,
    calDescription, calLocation,
    dtstampSrc: it.first_seen || null,
  };
  // (round 50's acceptance) a day only, from an outside calendar: its lists — the cards, Next up, Home, the bulletin —
  // say what its own page says (ownTimeLabel: "Time not announced yet", with the series' usual time, or "Time not
  // listed — see the organizer's page"); "see event details" led to a page that said nothing more about it
  if (timeNotListed) {
    ev.timeLabel = ownTimeLabel(ev, site, lang);
    ev.shareWhen = [dateLabel, ev.timeLabel].filter(Boolean).join(" · ");
  }
  Object.assign(ev, calendarLinks(ev));
  // the same links without the description, for /events/' cards (calendarLinks brief: the browser puts the full ones
  // in when the menu opens — src/assets/js/committee.js)
  const brief = calendarLinks(ev, { brief: true });
  ev.gcalBrief = brief.gcal;
  ev.outlookBrief = brief.outlook;
  // The "Add to calendar → .ics file" download (src/assets/js/committee.js CM.downloadIcs): all-day events
  // as DATE values, end = the last day (the file gets the exclusive DTEND, the day after).
  // (a cancelled event's: "Cancelled: …" and STATUS:CANCELLED, app.js GV.icsText — `cancelled` only on such an event,
  // so the cards' data-cm-ics stays as short as before)
  ev.icsData = { uid: ev.uid + (lang !== "en" ? "-" + lang : "") + "@neta65-gvlv", title: ev.calTitle, start: ev.startIso, end: ev.endIso, allDay, tentative, ...(cancelled ? { cancelled: true } : {}), description: calDescription, location: calLocation, url: ev.detailsUrl, filename: slugify(ev.title, 40) };
  return ev;
}

/**
 * The committee meeting's guest speakers still to come, soonest first (config/site.yml `meeting: speakers:`, read
 * by meetingSpeakers) → { list: [{ ymd, start, end (ISO), name, position, topic (the page language's), description
 * (that meeting's calendar text, as /events.ics has it) }], plain: the calendar text of a meeting without one }.
 * /meetings/' "Guest speakers" list, and the countdowns' dates (src/assets/js/committee.js cmMeeting, home.js
 * homeMeeting): once a card rolls on to the next date in the browser, it shows THAT date's speaker — or none — and
 * its calendar links carry that date's text. A meeting over by `now` is not listed. Never `confirmed`.
 */
export function meetingSpeakerDates(site, lang = "en", now = new Date()) {
  const m = site?.meeting || {};
  const nowMs = now instanceof Date ? now.getTime() : Number(now);
  const page = siteAbs(site, localPath(COMMITTEE_MEETING_PATH, lang));
  // the meeting's dates (its rule, skip dates and first date), three years on: a speaker's date that is not one of
  // them is left out by meetingSpeakers already
  const dates = new Map(meetingDates(m, 1, 36, new Date(nowMs)).map((d) => [d.ymd, d]));
  const list = [];
  for (const s of meetingSpeakers(m)) {
    const d = dates.get(s.ymd);
    if (!d || Date.parse(d.end) <= nowMs) continue;
    const sp = meetingSpeaker(m, s.ymd, lang);
    list.push({ ymd: s.ymd, start: d.start, end: d.end, name: sp.name, position: sp.position, topic: sp.topic,
      description: meetingDescription(site, lang, page, s.ymd) });
  }
  return { list, plain: meetingDescription(site, lang, page) };
}

// The meeting app a link opens ("Google Meet" for meet.google.com) — scripts/sync/events_external.py platform_of
// and its PLATFORM_HOSTS, word for word (build_data names a recurring event's platform with it).
const PLATFORM_HOSTS = { "zoom.us": "Zoom", "meet.google.com": "Google Meet", "teams.microsoft.com": "Microsoft Teams",
  "teams.live.com": "Microsoft Teams", "webex.com": "Webex", "gotomeeting.com": "GoToMeeting", "skype.com": "Skype",
  "whereby.com": "Whereby", "jitsi": "Jitsi" };
export function platformOf(url) {
  let host = "";
  try { host = new URL(String(url || "")).host.toLowerCase(); } catch { return null; }
  for (const [h, name] of Object.entries(PLATFORM_HOSTS)) if (host.includes(h)) return name;
  return null;
}

// recurring_events `url:` / `online_url:` as build_data._recurring_url reads them: a web address ("www.…" gets its
// https://), or — `sitePath` — a page of this site ("/meetings/#grapevine-meeting"); else null.
function seriesUrl(v, sitePath = false) {
  let s = oneLine(v);
  if (!s) return null;
  if (sitePath && /^\/(?![/\\])\S*$/.test(s)) return s;
  if (/^www\./i.test(s)) s = "https://" + s;
  return /^https?:\/\/[^\s/]+\.\S+$/i.test(s) ? s : null;
}
// build_data._MEETING_ID: letters, digits, spaces, dots and dashes ("815 9593 1777", "rva-tmst-vdb")
const SERIES_MEETING_ID = /^[A-Za-z0-9](?:[A-Za-z0-9 .-]{1,38})[A-Za-z0-9]$/;
// a title that already names its language: "La Viña Monthly Virtual Workshop (in Spanish)", "Reunión de Grapevine
// (en inglés)" (access.js LANG_NOTE)
export const SAYS_LANG = /\((?:in|en) (?:english|spanish|inglés|español)\)/i;

/**
 * One of our monthly series (config/site.yml `recurring_events:` — the Grapevine Meeting) worked out from the
 * SETTINGS, for its own section on our pages (/meetings/#grapevine-meeting): it is right even while
 * data/site/events.json is stale (a merge day: the series not synced yet). Each date is the event /events/ and
 * /events.ics have — events.json's own record when it has that date (its flyer, its translations), else one made
 * here as build_data.recurring_events makes it (the entry read as recurring_specs reads it: monthlyRule, the link
 * and the meeting code checked the same way) — so its calendar text, links and calendar UID
 * ("ev-recurring-grapevine-meeting-2027-01-06") are the feed's: adding it twice keeps one entry.
 *   → { key, title, summary, starts (its first date that is held: firstHeldDate), rule (the countdown's: cmRuleObj),
 *       recurrence ("Every first Wednesday of the month · 7:00 – 8:00 PM Central time"), recurrenceDay ("Every first Wednesday of the month"), time ("7:00 –
 *       8:00 PM"), end ("8:00 PM"), join (meetingJoin: platform, url, meeting code …), contact, flyerMatch, uidPrefix
 *       ("ev-recurring-grapevine-meeting-"), next (the next date's event), dates (the next `n`), saysLang (its
 *       title names its language already — "Reunión de Grapevine (en inglés)": a page adds no "En inglés" of its
 *       own) }
 *   or null: no such series, or no date to come.
 */
export function seriesNext(site, key, lang = "en", items = [], opt = {}) {
  const raw = site?.recurring_events;
  const entries = Array.isArray(raw) ? raw : raw && typeof raw === "object" ? [raw] : [];
  const sp = entries.map((e) => (e && typeof e === "object" && e.enabled !== false ? monthlyRule(e, true) : null))
    .find((e) => e && e.key === key);
  if (!sp) return null;
  const now = opt.now || new Date();
  const n = Number(opt.n) || 4;
  const titles = { en: oneLine(sp.title), es: oneLine(sp.title_es) };
  const summaries = { en: oneLine(sp.summary), es: oneLine(sp.summary_es) };
  if (!titles.en && !titles.es) return null;
  const own = titles.en ? "en" : "es";
  const both = (o) => ({ en: o.en || o.es, es: o.es || o.en });
  const online = seriesUrl(sp.online_url);
  const meetingId = SERIES_MEETING_ID.test(oneLine(sp.meeting_id)) ? oneLine(sp.meeting_id) : "";
  const platform = platformOf(online);
  const rule = { week_of_month: Number(sp.week_of_month), weekday: String(sp.weekday), start: meetingStart(sp), end: meetingEnd(sp) };
  const synced = new Map((items || []).filter((it) => it && it.category === "recurring" && it.extra && it.extra.series === key && it.status !== "gone").map((it) => [it.id, it]));
  const dates = [];
  for (const d of meetingDates(sp, 0, 13, now)) {
    if (Date.parse(d.end) <= now.getTime() || dates.length >= n) continue;
    const id = `ev:recurring:${key}:${d.ymd}`;
    const it = synced.get(id) || {
      id, source: "committee", kind: "event", url: seriesUrl(sp.url, true) || "/events/",
      title: titles[own], summary: summaries[own], lang: own, date: d.start, category: "recurring", status: "ok",
      extra: { start: d.start, end: d.end, all_day: false, location: oneLine(sp.location) || null, online_url: online,
        recurring: true, series: key, rule, host: eventHost({ extra: { host: sp.host } }) || "neta", online: !!online,
        platform, meeting_id: meetingId || null, contact: oneLine(sp.contact) || null },
      i18n: { title: both(titles), summary: both(summaries) }, machine: [], is_new: false,
    };
    const ev = normalizeEvents([it], site, lang, { monthsBack: 0, monthsAhead: 0, now }).find((e) => e.id === id);
    if (ev) dates.push(ev);
  }
  if (!dates.length) return null;
  const next = dates[0];
  const day = next.uid.endsWith(next.startYmd) ? next.uid.slice(0, -next.startYmd.length) : "";
  return {
    key, title: next.title, summary: next.summary, starts: firstHeldDate(sp), saysLang: SAYS_LANG.test(next.title),
    rule: { weekday: WD[rule.weekday.toLowerCase()] ?? 3, n: rule.week_of_month, start: rule.start, end: rule.end, skip: skipDates(sp), ...(sp.starts ? { starts: sp.starts } : {}),
      // (since round 39) its cancelled dates — also in `skip`, so no list made from the rule shows them: their
      // notice pages say it (seriesNotes: "cancelled", never "Not held on")
      ...(sp.cancelled_dates && sp.cancelled_dates.length ? { cancelled: sp.cancelled_dates } : {}) },
    recurrence: recurrenceText(rule, lang), recurrenceDay: recurrenceText(rule, lang).split(" · ")[0], time: meetingTimeRange(sp, lang),
    end: clockLabel(rule.end, lang),
    // (its platform as the link names it — "" for a link of another kind: "Join online"; never the committee's Zoom default)
    join: { ...meetingJoin({ online_url: online || "", meeting_id: meetingId }, lang), platform: platform || "" },
    contact: next.contact, flyerMatch: oneLine(sp.flyer_match), uidPrefix: day, next, dates,
  };
}

/**
 * A series' first date while it is still ahead — its `starts` ("YYYY-MM-DD") after the day of `now` in Central time —
 * as the words after its rule: "from January 6, 2027" / "desde el 6 de enero de 2027" (committee.series.from); ""
 * without one, or from that day on. The Grapevine Meeting's share text on /meetings/ and its line on the /share/
 * poster say when it begins until it has (verified finding N1-3: "Every first Wednesday" alone sent people to
 * December 2, 2026); the daily builds drop the words by themselves. The countdown card names the first date already.
 */
export function seriesFrom(starts, lang = "en", now = new Date()) {
  const ymd = ymdText(starts);
  if (!ymd || ymd <= chicagoYmd(now)) return "";
  const date = fmt(new Date(ymd + "T12:00:00Z"), lang, { month: "long", day: "numeric", year: "numeric" });
  return date ? t("committee.series.from", lang, { date }) : "";
}

/* ------------------------------------------------------------------ */
/*  Structured data (schema.org) of the events                         */
/* ------------------------------------------------------------------ */
// What an event's own page tells search engines about it: one schema.org Event, when it is still to come and held at a
// place (event-page.njk writes it as the first <script type="application/ld+json"> in the page's <body>; the site-wide
// graph is in its <head>, base.njk). Google lists only events at a physical place with a postal address that the public
// may attend (its Event rules, updated 2026-09-08: "Virtual experiences that have no real-world component aren't
// supported. Events must take place in a physical location."), so an online-only event — the committee meeting's monthly
// dates (members only, on Google Meet), our Grapevine Meeting (Google Meet), La Viña's workshop on Zoom — gets none: it
// could only count as an error (Google's Event page, read again 2026-12-14: location takes a Place only; "Virtual
// experiences that have no real-world component aren't supported"). Its page, the .ics files and /events/ still show
// it, and since round 50 every event's page marks its day and time for machines with <time datetime> (its hero, Quick
// facts and lists: eleventy/event-page-model.js). A hybrid event (a place AND an online link) is "Mixed", with its
// place only: Google reads no VirtualLocation, and its link would only have been this page (round 50 kept it so: the
// audit's verifier — "Add no VirtualLocation" — and Google's Event page, which lists Place only for location). /events/
// itself, a list, gives the events' pages as an ItemList since round 43 (eleventy/filters/event-links.js eventListLd)
// — until then every event's Event, half of them with a "#card" as their address: "The event experience on Google
// only supports pages that focus on a single event".
// Only facts the data has, and no personal names: no performer (speakers' names — anonymity: a committee meeting's
// guest speaker never reaches it); offers (since round 50) only for an event the page says is free: price 0.

const US_STATES = new Set(("AL AK AZ AR CA CO CT DC DE FL GA HI IA ID IL IN KS KY LA MA MD ME MI MN MO MS MT NC ND "
  + "NE NH NJ NM NV NY OH OK OR PA PR RI SC SD TN TX UT VA VT WA WI WV WY").split(" "));
// a country at the end of a place ("…, TX, 76111, United States": the neta65.org calendar) — the US, always here
const US_COUNTRY = /^(?:united states(?: of america)?|usa?|u\.\s?s\.(?:\s?a\.)?|estados unidos|ee\.?\s?uu\.?)$/i;

// "TX" → "TX", "" when it is not a US state. Written in capitals ("in", "or", "me" are words of a venue's name),
// except Texas: "Tx", "Texas" too. `anyCase`: the data's own extra.state.
function usState(s, anyCase = false) {
  const v = String(s || "").trim().replace(/\.$/, "");
  if (/^(?:tx|texas)$/i.test(v)) return "TX";
  const up = v.toUpperCase();
  return US_STATES.has(up) && (anyCase || v === up) ? up : "";
}

// "LONGVIEW" / "FORT WORTH" → "Longview" / "Fort Worth"
const titleCase = (s) => String(s).toLowerCase().replace(/(^|[\s-])(\p{Ll})/gu, (_, a, b) => a + b.toUpperCase());

// An object without its empty values (schema.org: leave out what is not known)
const compact = (o) => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== undefined && v !== null && v !== ""));

/**
 * An event's place for search engines — { "@type": "Place", name, address: PostalAddress } — from its place as
 * /events/ shows it: "Grupo Libro Grande, 623 West Bow, Tyler, TX 75702" → name "Grupo Libro Grande", streetAddress
 * "623 West Bow", addressLocality "Tyler", addressRegion "TX", postalCode "75702", addressCountry "US". The data's
 * own city and state (extra.city / extra.state) come first. A place written without commas ("Maude Cobb .
 * Convenció center LONGVIEW TX 75604", from La Viña's calendar) gives its ZIP code, state, and a city written in
 * capitals, from its end. A text that cannot be split at all is the street address as a whole only when it starts
 * with a house number ("1802 West Division Street") — a venue's name alone ("Hilton Tyler") is its name, not its
 * street. Empty parts are left out; null without a place. The country is the US unless the data names another one (extra.country, from an
 * outside calendar): then it is left out.
 */
export function eventPlace(text, extra = {}) {
  const parts = String(text ?? "").replace(/\s+/g, " ").split(",").map((p) => p.trim()).filter(Boolean);
  while (parts.length > 1 && US_COUNTRY.test(parts[parts.length - 1])) parts.pop();
  if (!parts.length) return null;
  const whole = parts.join(", ");
  const xCity = String(extra?.city || "").replace(/\s+/g, " ").trim();
  const xCountry = String(extra?.country || "").trim();
  let zip = "", region = "", city = "", inline = false, m;
  let last = parts.pop();
  // the ZIP code at its end: a part of its own ("…, TX, 76111"), or after the state ("TX 75702")
  m = last.match(/^(.*?)\s*\b(\d{5})(?:-\d{4})?$/);
  if (m && (parts.length || usState((m[1].match(/(\S+)$/) || [])[1]))) {
    zip = m[2];
    last = m[1] || parts.pop() || "";
  }
  // the state: a part of its own ("TX"), or after the city with no comma ("Tyler TX", "LONGVIEW TX")
  m = last.match(/^(?:(.*\S)\s+)?(\S+)$/);
  if (m && usState(m[2])) {
    region = usState(m[2]);
    inline = !!m[1];
    last = m[1] || parts.pop() || "";
  }
  // the city: the part before the state or ZIP code ("…, Tyler, TX 75702") — or the end of the venue's part
  // when no comma came before the state (the data's own city, else a city in capitals: "… center LONGVIEW")
  const found = !!(zip || region);
  const words = last.split(" "), n = xCity ? xCity.split(" ").length : 0;
  if (last && xCity && foldText(last) === foldText(xCity)) {
    city = xCity;
    last = "";
  } else if (last && xCity && found && inline && words.length > n && foldText(words.slice(-n).join(" ")) === foldText(xCity)) {
    city = xCity;
    last = words.slice(0, -n).join(" ");
  } else if (last && found && !/\d/.test(last)) {
    const caps = inline && last.match(/^(.*\p{Ll}.*?)\s+((?:\p{Lu}{2,}\s+){0,2}\p{Lu}{2,})$/u);
    if (!inline || parts.length || (!caps && words.length <= 2)) {
      city = last;
      last = "";
    } else if (caps) {
      city = titleCase(caps[2]);
      last = caps[1];
    }
  }
  if (last) parts.push(last);
  // what is left: the venue, then its street ("Grupo Libro Grande" + "623 West Bow"); a first part that starts
  // with a number is the street (no venue named: the place's name is its whole text)
  const venue = parts.length && !/^\d/.test(parts[0]) ? parts[0] : "";
  let street = (venue ? parts.slice(1) : parts).join(", ");
  if (!street && !found && !city && parts.length === 1 && /^\d/.test(whole)) street = whole;   // nothing to split
  return {
    "@type": "Place",
    name: venue || whole,
    address: compact({
      "@type": "PostalAddress", streetAddress: street, addressLocality: xCity || city,
      addressRegion: usState(extra?.state, true) || region, postalCode: zip,
      addressCountry: !xCountry || US_COUNTRY.test(xCountry) ? "US" : "",
    }),
  };
}

// A summary as one plain line for search engines: no HTML (its few common entities read), single spaces, at most
// `n` characters (cut at a word, "…" — as an event page's description is cut, eventPageMeta) — and without its
// sentences that say how to join online (a meeting ID or code, a passcode, a meeting app's link, a dial-in line:
// "…join on Zoom (meeting ID 815 9593 1777, passcode …).", "…on Google Meet: meet.google.com/rva-tmst-vdb (meeting
// code rva-tmst-vdb)."). The page shows them to people; a copy made for machines only helps those who look for
// meetings to disrupt.
// What counts: "Meeting ID" / "Zoom ID" / "ID de Zoom" / "ID de (la) reunión" (never "meeting ideas"), a Zoom number
// right after the word ("Zoom 871 2036 8287", "Zoom: 815-9593-1777"), a meeting code / "código de (la) reunión", a
// passcode, password, "código de acceso" or "contraseña", a Zoom link or its pwd= token, a Google Meet link — since
// round 37 a link to any meeting app's room (JOIN_HOSTS: Teams, Webex …) and the words that say how to join by phone.
const PLAIN_ENTITIES = { "&nbsp;": " ", "&quot;": '"', "&#39;": "'", "&apos;": "'", "&lt;": "<", "&gt;": ">", "&amp;": "&" };
// (round 37) A meeting room's address on any meeting app platformOf knows (PLATFORM_HOSTS: Zoom, Google Meet,
// Microsoft Teams, Webex, GoToMeeting, Skype, Whereby, Jitsi — and the short links gotomeet.me and meet.jit.si):
// "zoom.us/j/…", "teams.microsoft.com/l/meetup-join/…", "acme.webex.com/meet/…" — the host, then a "/".
const JOIN_HOSTS = [...Object.keys(PLATFORM_HOSTS), "gotomeet.me", "meet.jit.si"]
  .map((h) => h.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|");
// … and joining by phone: "Dial +1 346 248 7799 to join by phone.", "Join by phone: …", "Marque el +1 346 …",
// "… para unirse por teléfono.", Zoom's "One tap mobile" and its "+13462487799,,81595931777#".
const JOIN_BY_PHONE = String.raw`\bdial(?:[\s-]?in)?\b|\bjoin(?:ing)?\s+by\s+(?:tele)?phone\b|\b(?:unirse|[uú]nase|[uú]nete|conectarse|entrar)\s+por\s+tel[eé]fono\b|\bmarqu(?:e|en)\b[^.!?]{0,40}?\d{3}|\bone\s+tap\s+mobile\b|,,\d{6,}`;
const JOIN_DETAILS = new RegExp(String.raw`\bmeeting\s*ids?\b|\bzoom\s*id\b|\bid de zoom\b|\bzoom\W{0,3}\d{3}[\s.-]?\d{3,4}[\s.-]?\d{3,4}\b|meeting\s*code|pass\s*code|password|\bpwd=|(?:${JOIN_HOSTS})[a-z0-9.-]*\/|id de (?:la )?reuni[oó]n|c[oó]digo de (?:la )?reuni[oó]n|c[oó]digo de acceso|contrase[ñn]a|${JOIN_BY_PHONE}`, "i");
// A summary for the calendars of an event that is over or cancelled (shapeEvent): its lines as written, without the
// sentences that say how to join online (JOIN_DETAILS) — a line left with nothing goes, and so does a blank line too
// many. Exported since round 37: a cancelled event's notice page shows its summary so (event-share-cancelled.njk).
export function withoutJoinDetails(s) {
  return String(s ?? "").split("\n").flatMap((line) => {
    if (!line.trim()) return [""];
    const kept = line.split(/(?<=[.!?])\s+/).filter((sentence) => !saysHowToJoin(sentence)).join(" ").trimEnd();
    return kept.trim() ? [kept] : [];
  }).join("\n").replace(/\n{3,}/g, "\n\n").trim();
}
// (round 54) The same sentences out of an event's text as its file writes it — MARKDOWN, the text its own page prints
// (eleventy/event-page-model.js `about`: only where the page's Details give the link or the meeting ID AND the
// passcode — a content/events file's `passcode:` —, so the text need not say them again). What withoutJoinDetails does
// to plain words would break Markdown: a list item whose first sentence goes lost its mark ("- Meeting ID …. Bring a
// pen." became a paragraph), "2." stayed behind as an empty item, a sentence could end inside a link's words or leave
// half a "**". So this one reads the text line by line, as Markdown does:
//   · a line keeps its own marks with what is left of it — its indent, a quote's ">", a list's "-" / "*" / "+" / "1."
//     (a task's "[ ]" too), a heading's "#"s; a line left with nothing goes, marks and all — and with it the "===" or
//     "---" under it that made it a heading;
//   · a sentence ends at ". ", "! " or "? ", also with a closing mark between ("**", "_", a quote, ")", "]") — never
//     inside a link's or a picture's words or a code span ("[Questions? Write to us](mailto:…)" is one piece), and
//     never at an abbreviation's dot ("p. m.", "A.A.", "St.": mdSentences);
//   · a line stays AS WRITTEN, to the character, when none of its sentences says how to join — and whenever taking
//     one out is not safe: it would leave an emphasis, a code mark, a bracket or a quote open ("**Join us. Meeting ID
//     ….**" — on its line, or in its paragraph: "**Note:" above "Meeting ID ….**" — then the paragraph stays), or the
//     sentence may really be two, joined at an abbreviation's dot, of which only one says how to join ("… opens at
//     7:00 p. m. Meeting ID …"). A meeting ID said twice does no harm; half a "**" on the page, or a sentence of the
//     event's own lost, does;
//   · left alone: a fenced code block, a table's rows (one taken out can break the table) and a link's definition
//     ("[zoom]: https://…": another sentence's link needs it);
//   · a list item whose first line goes while its next line carries on: that line moves up to the mark;
//   · a numbered list whose first item goes: the first item left takes its number ("1. Passcode ….", "2. A notebook."
//     → "1. A notebook." — alone, "2." would start the list at 2 on the page);
//   · a heading left with nothing under it — all it headed said how to join — goes too ("## How to join" right
//     above the next heading), and so does a blank line too many where lines went.
// A text with no such sentence comes back exactly as it was. The calendars never use this (they take the plain words:
// withoutJoinDetails, above).
const MD_FENCE = /^ {0,3}(`{3,}|~{3,})/;
const MD_TABLE_ROW = /^\s*\|/;
const MD_LINK_DEF = /^ {0,3}\[[^\]\n]+\]:\s*\S/;
const MD_UNDERLINE = /^ {0,3}(?:=+|-+)[ \t]*$/;
const MD_RULE = /^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$/;           // (a rule across the page: "***", "- - -", "___")
const MD_LIST_MARK = String.raw`(?:[-*+]|\d{1,9}[.)])\s+(?:\[[ xX]\]\s+)?`;
const MD_PREFIX = new RegExp(String.raw`^(\s*(?:>\s?)*\s*(?:${MD_LIST_MARK})?(?:#{1,6}\s+)?)`);
const MD_ITEM = new RegExp(String.raw`^\s*(?:>\s?)*\s*${MD_LIST_MARK}`);
const MD_NUMBERED = /^(\s*(?:>\s?)*\s*)(\d{1,9})([.)])(\s+)/;      // (its indent and quote marks, its number, "." or ")", the space)
const MD_ATOM = /`[^`\n]+`|!?\[[^\]\n]*\]\([^)\n]*\)|\[[^\]\n]*\]\[[^\]\n]*\]|<https?:\/\/[^>\s]+>/g;
const MD_END = /([.!?])([*_~"'”’»)\]]*)(\s+)/gu;
// The marks of some Markdown that come in pairs — emphasis ("**", "__", "~~", a lone "*" or "_"), code ("`"),
// straight quotes — as odd / even, and its brackets and typographic quotes as opened minus closed. Its links, pictures
// and code spans are whole pieces (set aside); an address's or a snake_case word's "_" is no emphasis. mdBroken: a
// mark that was in pairs before is not any more — what taking a sentence out must never do (a mark that was alone
// already — the "*" of a phone's "…,,,,*748714#" — may go with its line).
function mdMarks(text) {
  const s = String(text).replace(MD_ATOM, "").replace(/\uE000\d+\uE001/g, "").replace(/\\[\\*_~`()[\]"]/g, "").replace(/https?:\/\/\S+/g, "")
    .replace(/(?<=[\p{L}\p{N}])_+(?=[\p{L}\p{N}])/gu, "");
  const n = (re) => (s.match(re) || []).length;
  const strong = n(/\*\*/g), under = n(/__/g);
  return [strong % 2, under % 2, n(/~~/g) % 2, (n(/\*/g) - 2 * strong) % 2, (n(/_/g) - 2 * under) % 2, n(/`/g) % 2, n(/"/g) % 2,
    n(/\(/g) - n(/\)/g), n(/\[/g) - n(/\]/g), n(/“/g) - n(/”/g), n(/«/g) - n(/»/g)];
}
const mdBroken = (before, after) => before.some((v, i) => v === 0 && after[i] !== 0);
// The sentences of a line (`held`, as above) → [{ text, gap (the space after it), maybe }]. An abbreviation's dot ends
// no sentence — a letter alone ("p. m.", "A.A.", "P.I. & C.P.C.") or a title's or a place's (DESC_ABBR: "St.",
// "Dr.") —, but a sentence MAY end there when no small letter follows ("… at 7:00 p. m. Meeting ID …"): `maybe`
// holds the pieces the sentence would then be (one piece: no such dot in it).
function mdSentences(held) {
  const out = [];
  let from = 0, cuts = [];
  const push = (end, gap) => {
    const text = held.slice(from, end);
    const maybe = [];
    let at = 0;
    for (const [e, g] of cuts) { maybe.push(text.slice(at, e)); at = e + g; }
    maybe.push(text.slice(at));
    out.push({ text, gap, maybe });
    cuts = [];
  };
  for (const m of held.matchAll(MD_END)) {
    const end = m.index + m[1].length + m[2].length;
    const before = held.slice(from, m.index);
    const word = (/(\p{L}+)$/u.exec(before) || [])[1] || "";
    if (m[1] === "." && (/(?:^|[\s.(\[¿¡"'“‘«])\p{L}$/u.test(before) || DESC_ABBR.has(word.toLowerCase()))) {
      if (!/^\p{Ll}/u.test(held.slice(m.index + m[0].length))) cuts.push([end - from, m[3].length]);
      continue;
    }
    push(end, m[3]);
    from = m.index + m[0].length;
  }
  push(held.length, "");
  return out;
}
// One line of Markdown without its sentences that say how to join → the line as written (nothing to take out, or not
// safely: see above), what is left of it behind its own marks, or null (nothing is left).
function mdLineWithoutJoin(raw, prefix) {
  const rest = raw.slice(prefix.length);
  const tail = /\s*$/.exec(rest)[0];
  const content = rest.slice(0, rest.length - tail.length);
  if (!content) return raw;
  const atoms = [];
  const held = content.replace(MD_ATOM, (a) => `\uE000${atoms.push(a) - 1}\uE001`);
  const whole = (x) => x.replace(/\uE000(\d+)\uE001/g, (m0, i) => atoms[Number(i)]);
  let left = "", gap = "", gone = false;
  for (const s of mdSentences(held)) {
    if (saysHowToJoin(whole(s.text))) {
      if (!s.maybe.every((piece) => saysHowToJoin(whole(piece)))) return raw;
      gone = true;
    } else left += (left ? gap : "") + s.text;
    gap = s.gap;
  }
  if (!gone || mdBroken(mdMarks(held), mdMarks(left))) return raw;
  return left.trim() ? prefix + whole(left) + tail : null;
}
export function withoutJoinDetailsMd(md) {
  const text = String(md ?? "");
  const recs = [];
  let fence = "";
  for (const raw of text.replace(/\r\n?/g, "\n").split("\n")) {
    const f = MD_FENCE.exec(raw);
    if (fence) {
      if (f && f[1][0] === fence[0] && f[1].length >= fence.length && !raw.slice(f[0].length).trim()) fence = "";
      recs.push({ raw, out: raw, kind: "kept" });
    } else if (f) {
      fence = f[1];
      recs.push({ raw, out: raw, kind: "kept" });
    } else if (!raw.trim()) recs.push({ raw, out: raw, kind: "blank" });
    else if (MD_TABLE_ROW.test(raw) || MD_LINK_DEF.test(raw)) recs.push({ raw, out: raw, kind: "kept" });
    else {
      const heading = /^ {0,3}(#{1,6})\s/.exec(raw);
      const prefix = MD_PREFIX.exec(raw)[1];
      recs.push({ raw, out: mdLineWithoutJoin(raw, prefix), kind: heading ? "heading" : "text", level: heading ? heading[1].length : 0,
        prefix, mark: MD_ITEM.test(raw) ? prefix : "", quote: /^\s*>/.test(raw) });
    }
  }
  if (recs.every((r) => r.out === r.raw)) return text;
  // (a paragraph — lines in a row, a list item's mark starting a new one —: when what is left of it has a mark without
  // its pair that the paragraph had in pairs, every line of it stays as written)
  for (let i = 0; i < recs.length;) {
    let j = i + 1;
    if (recs[i].kind === "text") while (j < recs.length && recs[j].kind === "text" && !recs[j].mark) j++;
    const lines = recs.slice(i, j);
    const words = (get) => mdMarks(lines.map((r) => String(get(r) ?? "").slice(r.prefix.length)).join("\n"));
    if (recs[i].kind === "text" && lines.some((r) => r.out !== r.raw) && mdBroken(words((r) => r.raw), words((r) => r.out))) {
      for (const r of lines) r.out = r.raw;
    }
    i = j;
  }
  if (recs.every((r) => r.out === r.raw)) return text;
  recs.forEach((r, i) => {
    const next = recs[i + 1];
    // (a list item's first line went, its next line carries on — no mark of its own, no heading, no quote, no rule:
    // that line moves up to the item's mark)
    if (r.out === null && r.mark && next && next.kind === "text" && next.out !== null && !next.mark && !next.quote && !MD_UNDERLINE.test(next.raw)) {
      r.out = r.mark + next.out.trimStart();
      next.out = null;
    }
    // (the "===" / "---" under a heading's words: gone with them when no line of those words is left above it)
    if (r.kind === "text" && MD_UNDERLINE.test(r.raw)) {
      let j = i - 1, went = false;
      for (; j >= 0 && recs[j].kind === "text" && !recs[j].mark && !recs[j].quote && recs[j].out === null; j--) went = true;
      if (went && !(j >= 0 && recs[j].kind === "text" && !recs[j].mark && !recs[j].quote)) r.out = null;
    }
  });
  // (a heading with nothing left under it, from the last one up: a heading under it that stays counts as something)
  for (let i = recs.length - 1; i >= 0; i--) {
    const h = recs[i];
    if (h.kind !== "heading" || h.out === null) continue;
    let had = false, has = false;
    for (let j = i + 1; j < recs.length && !has; j++) {
      const r = recs[j];
      if (r.kind === "heading" && r.level <= h.level) break;
      if (r.kind === "blank") continue;
      had = true;
      has = r.out !== null;
    }
    if (had && !has) h.out = null;
  }
  // (a numbered list whose FIRST item went — or its first few: the first item left takes the list's own first number.
  // Left alone, "2. A notebook." starts the list at 2 on the page (<ol start="2">: round 54's third review). An item
  // that goes from the middle needs nothing: Markdown counts on from the first. "The same list": the same indent and
  // quote marks, the same "." or ")" — between two items only blank lines and an item's own indented lines.)
  const carries = (r) => r.kind === "blank" || (r.kind === "text" && !r.mark && /^\s/.test(r.raw));
  const sameList = (a, b) => !!a && !!b && a[1] === b[1] && a[3] === b[3];
  // (A line that only LOOKS like an item: a paragraph's wrapped line that happens to start with a number and a dot —
  // "Come on January 9," and under it "2027. Meeting ID …, passcode …." — is no list to Markdown: inside a paragraph
  // only the number 1 starts one. Such a line gives its number to nothing; taken for a first item it handed 2027 to
  // the list after it, and the page printed <ol start="2027"> (round 54's fourth review).
  // "Inside a paragraph": the line right above is a paragraph's line, and this line stands where that paragraph
  // stands — behind as many quote marks as the paragraph's first line (with fewer it leaves the quote, with more it
  // opens one: a list starts there with any number), and, when the paragraph is a list item's, indented at least as
  // far as the item's words (further left it leaves the item, and starts a list).)
  const quoteDepth = (raw) => (/^\s*((?:>\s?)*)/.exec(raw)[1].match(/>/g) || []).length;
  const paragraphLine = (r) => !!r && r.kind === "text" && !MD_UNDERLINE.test(r.raw) && !MD_RULE.test(r.raw) && !/#\s+$/.test(r.prefix);
  // (where the words start of the list item that the paragraph beginning at recs[p] is in — 0: it is in none. A
  // paragraph that begins on an item's own line is that item's; one that begins after a gap is the item's whose mark
  // is the nearest above it — over blank lines, indented lines and items whose own words start further right than
  // the paragraph does)
  const itemWords = (p) => {
    if (recs[p].mark) return recs[p].mark.length;
    const indent = recs[p].prefix.length;
    let k = p;
    while (k >= 0 && (carries(recs[k]) || (recs[k].kind === "text" && recs[k].mark.length > indent))) k--;
    return k >= 0 && k < p && recs[k].kind === "text" ? recs[k].mark.length : 0;
  };
  // (round 54's fifth review — two shapes where the line right above is no paragraph's, or the number is 1 after all:
  // "01." and "001)" are the number 1 to Markdown, so they start a list inside a paragraph as "1." does — taken for
  // "not 1", the list's first item went and "02. A notebook." was left as paragraph text; and lines that begin four
  // columns or more to the right of their block's words, after a gap, are an indented code block, no paragraph: under
  // it a list starts with any number — taken for a paragraph, the list began one too high.)
  const columns = (raw) => /^[ \t]*/.exec(raw)[0].replace(/\t/g, "    ").length;
  const codeBlock = (p) => !recs[p].mark && quoteDepth(recs[p].raw) === 0 && columns(recs[p].raw) >= itemWords(p) + 4;
  const onlyLooksLikeAnItem = (i, lead, number) => {
    if (Number(number) === 1 || !paragraphLine(recs[i - 1])) return false;
    let p = i - 1;                      // (up the paragraph's lines to its first)
    while (!recs[p].mark && paragraphLine(recs[p - 1])) p--;
    if (codeBlock(p)) return false;     // (those lines are code: the number starts a list)
    return quoteDepth(recs[i].raw) === quoteDepth(recs[p].raw) && lead.length >= itemWords(p);
  };
  for (let i = 0; i < recs.length; i++) {
    const first = recs[i].kind === "text" && recs[i].out === null ? MD_NUMBERED.exec(recs[i].raw) : null;
    if (!first || onlyLooksLikeAnItem(i, first[1], first[2])) continue;
    let k = i - 1;
    while (k >= 0 && carries(recs[k])) k--;
    if (k >= 0 && recs[k].kind === "text" && sameList(MD_NUMBERED.exec(recs[k].raw), first)) continue;   // (not its first item)
    for (let j = i + 1; j < recs.length; j++) {
      if (carries(recs[j])) continue;
      if (recs[j].kind !== "text" || !sameList(MD_NUMBERED.exec(recs[j].raw), first)) break;               // (the list is over)
      if (recs[j].out === null) continue;                                                                  // (that item went too)
      recs[j].out = recs[j].out.replace(MD_NUMBERED, (m0, lead, n, dot, space) => lead + first[2] + dot + space);
      break;
    }
  }
  const out = [];
  let gap = false;                    // (a line went since the last line written: one blank line there, never two)
  for (const r of recs) {
    if (r.out === null) gap = true;
    else if (r.kind === "blank" && gap && (!out.length || !out[out.length - 1].trim())) continue;
    else {
      out.push(r.out);
      if (r.kind !== "blank") gap = false;
    }
  }
  while (out.length && !out[0].trim()) out.shift();
  while (out.length && !out[out.length - 1].trim()) out.pop();
  return out.join("\n");
}
// (round 44, final review) The links of a hand-written event's text (content/events: "[Agenda](https://docs.google.com/
// …) (a Word document)."), for its calendar entry (shapeEvent, while the event is still to come): the calendars get the
// text as plain words — the sync's teaser keeps a link's words, not its address ("…Agenda (a Word document).") —, so
// each link is a line of its own, its words then its address: "Agenda: https://docs.google.com/document/d/…/edit". Only
// web links written as [words](https://…) (an address written out is in the plain words already; never an image,
// mailto: or a page of this site's), the first TEXT_LINKS_MAX, each once, none the description already gives (`known`:
// its flyer, its page), and no meeting room's link when the event has its own (`online`: the "Online on Zoom:" line
// gives how to join — never twice). The machine copies (structured data, descriptions, search) never read these.
const TEXT_LINKS_MAX = 3;
const TEXT_LINK = /(?<!!)\[([^\]\n]+)\]\(\s*<?(https?:\/\/[^\s<>()]+)>?(?:\s+(?:"[^"\n]*"|'[^'\n]*'))?\s*\)/g;
function textLinks(md, online, known = []) {
  const seen = new Set(known.filter(Boolean));
  const lines = [];
  for (const [, label, url] of String(md || "").matchAll(TEXT_LINK)) {
    if (lines.length === TEXT_LINKS_MAX) break;
    if (seen.has(url) || (online && JOIN_DETAILS.test(url))) continue;
    seen.add(url);
    // its words as plain words (announcements.py markdown_to_text's marks), without a ":" of their own
    const words = label.replace(/(\*\*|__|\*|_|~~|`)(?=\S)(.+?)(?<=\S)\1/g, "$2").replace(/\s+/g, " ").replace(/[\s:]+$/, "").trim();
    lines.push(words && words !== url ? `${words}: ${url}` : url);
  }
  return lines;
}
// (round 37) A Google Meet code that a sentence gives without the words "meeting code": "Join with the Google Meet
// code rva-tmst-vdb.", "Entra con el código rva-tmst-vdb.", "On Meet: rva-tmst-vdb" — "Meet code", or a code's
// shape (three letters, four, three) a few words after "Meet", "code" or "código" (NOSNIPPET_VALUE's Meet code; in
// any case here: one sentence too many left out of a copy made for machines is no loss). A sentence that says how to
// join is one of JOIN_DETAILS's or one of these (withoutJoinDetails, plainLine).
const MEET_CODE_SENTENCE = /\bmeet\s*code|\b(?:meet|code|c[oó]digo)\b[^.!?]{0,40}?(?<![\w-])[a-z]{3}-[a-z]{4}-[a-z]{3}(?![\w-])/i;
function saysHowToJoin(sentence) {
  return JOIN_DETAILS.test(sentence) || MEET_CODE_SENTENCE.test(sentence);
}
// (round 43) How to join an online meeting, out of an event's TITLE (tidyBrackets): a title typed on an outside calendar
// ("Open meeting Zoom ID 823 4567 8901 Passcode: 12345", "… https://us02web.zoom.us/j/82345678901?pwd=abc") is its page's
// <title>, its h1, og:title, the search's entry, a notice's and every list's. The rule is the reminders' own
// (central-time.js alarmText: a link, a meeting ID, a code or a passcode with its word go, the rest of the title stays —
// "Open meeting Zoom") and any number as long as a meeting ID or a phone number — from a title that had one of these, a
// password without a digit after its ":" too —; a title that says none of it stays as it is, letter for letter. One that
// was nothing else says what is known: "Online on Zoom" ("En línea por Zoom"), "Online".
const TITLE_NUMBER = /(?<![\w-])(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]?\d{3,4}[ .-]?\d{3,4}(?:,+\d+)*#?(?![\w-])/g;
const TITLE_PASSWORD = /\b(?:pass\s*code|password|contrase[ñn]a|c[oó]digo de acceso)\s*[:#=]\s*\S+/gi;
const TITLE_REST = /[\s()”,;:|·–—-]+/g;       // what alarmText tidies beside what it takes out
const TITLE_NOTHING = /(?<!\p{L})(?:zoom|google|meet|microsoft|teams|webex|online|virtual|en l[ií]nea|link|enlace|join|[uú]n(?:ete|irse)|id|and|con|por|the)(?!\p{L})/giu;
function withoutJoinInTitle(title, lang) {
  let safe = alarmText(alarmText(title).replace(TITLE_NUMBER, " "));
  const letters = (x) => x.replace(TITLE_REST, "");
  if (!letters(title) || letters(safe) === letters(title)) return title;
  safe = alarmText(safe.replace(TITLE_PASSWORD, " ")).replace(/[\s,;:·|–—-]+(?:and|y|e|with|con)$/i, "");
  // (alarmText's "NETA 65": nothing was left)
  if (/\p{L}{3}/u.test(safe.replace(TITLE_NOTHING, " ")) && (safe !== "NETA 65" || title.includes(safe))) return cap(safe);
  const L = typeof lang === "string" && lang ? lang : "en";
  const platform = (title.match(/https?:\/\/\S+/g) || []).map(platformOf).find(Boolean)
    || (/(?<!\p{L})zoom(?!\p{L})/iu.test(title) ? "Zoom" : /(?<!\p{L})meet(?:\.google\.|(?!\p{L}))/iu.test(title) ? "Google Meet" : "");
  return platform ? t("committee.events.online_on", L, { platform }) : t("committee.events.online", L);
}
function plainLine(s, n = 300) {
  const t = String(s ?? "").replace(/<[^>]*>/g, " ").replace(/&(?:nbsp|quot|#39|apos|lt|gt|amp);/g, (e) => PLAIN_ENTITIES[e])
    .replace(/\s+/g, " ").trim()
    .split(/(?<=[.!?])\s+/).filter((sentence) => !saysHowToJoin(sentence)).join(" ");
  if (t.length <= n) return t;
  // (round 50's acceptance) at its last whole sentence within n characters when one ends past its first third — an
  // Event's description ended "…Bilingual, with Spanish interpretation. All…" — (clipDescription's ends: never an
  // abbreviation's dot, "p. m.", "Mt."), else at a word with "…"
  let end = -1;
  for (const m of t.matchAll(SENTENCE_END)) {
    if (m.index + 1 > n) break;
    const word = m[0] === "." ? (/(?:^|[^\p{L}\p{N}])(\p{L}+)$/u.exec(t.slice(0, m.index)) || [])[1] : "";
    if (word && DESC_ABBR.has(word.toLowerCase())) continue;
    end = m.index + 1;
  }
  return end >= n / 3 ? t.slice(0, end) : t.slice(0, n).replace(/\s+\S*$/, "") + "…";
}
// (round 44 review) An event's summary cut for a card on /events/ (events.njk: a card's three lines, a series' two —
// the cmCardExcerpt filter): as the `excerpt` filter cuts (no HTML, single spaces, at most `n` characters, at a word,
// "…"), but never inside a sentence that says how to join (saysHowToJoin). "…for fellowship. Meeting ID 858 8611…"
// showed half a meeting ID — a number no one can use, and one data-nosnippet never covers (noSnippetJoin marks whole
// values only). Such a cut sentence is left out and the card ends after the sentence before it (" …"); the card's own
// line gives the meeting ID, its page the whole text. What is tested is the WHOLE sentence the cut lands in, not the
// piece of it that fits: its words may come after the number ("Use 858 8611 9524 as the meeting ID") or be cut off
// ("Zoom 858 8611 9524, passcode 748714." cut after "Zoom 858"). A sentence with a number as long as a meeting ID
// (9 to 11 digits, in groups or not: CARD_LONG_NUMBER) counts too, whatever its words ("Únete con el ID 858 8611 9524."
// has none of saysHowToJoin's) — a phone number too, which a card should not show half of either. A summary that is
// that one sentence only is cut as before.
const CARD_LONG_NUMBER = /(?<![\d])\d{3}[\s.-]?\d{3,4}[\s.-]?\d{3,4}(?![\d])/;
export function cardExcerpt(s, n = 160) {
  const text = String(s ?? "").replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim();
  if (text.length <= n) return text;
  const cut = text.slice(0, n).replace(/\s+\S*$/, "");
  const sentences = /[.!?]$/.test(cut) ? [] : cut.split(/(?<=[.!?])\s+/);
  if (sentences.length > 1) {
    // (cut is the start of text: the last piece starts where it does in text; the whole sentence runs to its end)
    const whole = text.slice(cut.length - sentences[sentences.length - 1].length).split(/(?<=[.!?])\s+/)[0];
    if (saysHowToJoin(whole) || CARD_LONG_NUMBER.test(whole)) return sentences.slice(0, -1).join(" ") + " …";
  }
  return cut + "…";
}

// The VALUES that say how to join an online meeting, as people read them in an event's text (noSnippetJoin): a meeting
// ID right after its words ("Zoom meeting ID 445 571 1924", "Meeting ID: 815 9593 1777", "ID de reunión de Zoom 445 571
// 1924"), a passcode right after its word ("passcode 051617", "código de acceso 051617", "contraseña: zz65" — never
// the sentence's full stop; a value with a digit in it, or one after a ":" or "#": "The password is required" says
// none), a Zoom or Google Meet address written out ("meet.google.com/rva-tmst-vdb", "https://us02web.zoom.us/j/…" —
// it ends before an entity of the escaped text, `&quot;` or `&#39;`, and keeps an `&amp;` of its query), a Google
// Meet code ("rva-tmst-vdb": lowercase, the group `meet` — noSnippetJoin leaves one in capitals alone) a few words
// after "Meet", "code" or "código", never one inside a longer hyphenated phrase ("a two-week-old idea", "non-stop-fun"
// are no codes). The words around them ("Meeting ID") are not values. The text is HTML text (entities, no tags).
const NOSNIPPET_VALUE = new RegExp([
  String.raw`(?<=\b(?:meeting\s*id|zoom\s*id|id de zoom|id de (?:la )?reuni[oó]n(?: de zoom)?)\s*(?:[:#]|is|es)?\s*)\d{3}[\s.-]?\d{3,4}[\s.-]?\d{3,4}\b`,
  String.raw`(?<=\b(?:pass\s*code|password|contrase[ñn]a|c[oó]digo de acceso)\s*(?:[:#]|is|es)?\s*)(?!(?:is|es)\b)(?:(?<=[:#]\s*)|(?=[^\s,;<>()&]*\d))[^\s,;<>()&]*[^\s,;<>()&.:!?]`,
  String.raw`(?:https?:\/\/)?(?:[a-z0-9-]+\.)*(?:${JOIN_HOSTS})[a-z0-9.-]*\/(?:&amp;|[^\s<>"')\]&])*[^\s<>"')\].,;:!?&]`,
  String.raw`(?<=\b(?:meet|code|c[oó]digo|pass\s*code|password|contrase[ñn]a)\b(?:[^.!?;&<>]|&(?:#\d+|#x[\da-f]+|[a-z]+);){0,30})(?<![\w-])(?<meet>[a-z]{3}-[a-z]{4}-[a-z]{3})(?![\w-])`,
].join("|"), "gi");
// The tags a value's words may sit in, just before it ("<strong>Meeting code:</strong> rva-tmst-vdb", "Passcode:<br>
// 051617"): through these the words before still count; any other tag (a new paragraph, a list item) starts afresh.
const INLINE_TAG = /^<\/?(?:a|abbr|b|br|cite|code|em|i|kbd|mark|q|s|small|span|strong|sub|sup|time|u)\b/i;

/**
 * How to join an online meeting, out of what search engines QUOTE (since round 35): in some HTML people read — an
 * event's description on /events/ and on its own page (events.njk, event-page.njk: `| cmNoSnippet`) —, each
 * value that says how to join (NOSNIPPET_VALUE) is wrapped in <span data-nosnippet>. Google and Bing then never show
 * it in a result's snippet, an AI Overview, AI Mode or a Copilot answer (Google allows data-nosnippet on a span, div
 * or section — not on li or dd); people see the page as before, and the words around it can still be quoted. Only
 * text is looked at, never a tag or its attributes (a link's address is not snippet text). The cards' own meeting ID
 * or code line carries data-nosnippet in the template. Machine-made copies (the structured data, the event pages'
 * meta descriptions) never carry these values at all: plainLine above. Plain text goes through `| escape` first.
 * A value's words may be in the text before it, through inline tags (INLINE_TAG: the last 80 characters of it are
 * read with each piece of text); a span is never opened in one piece of text and closed in another.
 */
export function noSnippetJoin(html) {
  let before = "";
  return String(html ?? "").replace(/(<[^>]*>)|([^<]+)/g, (m, tag, text) => {
    if (tag) {
      if (!INLINE_TAG.test(tag)) before = "";
      return tag;
    }
    const ctx = before.slice(-80), all = ctx + text;
    before = all;
    const re = new RegExp(NOSNIPPET_VALUE);          // (its own lastIndex) — from where this text starts
    re.lastIndex = ctx.length;
    let out = "", at = ctx.length, x;
    while ((x = re.exec(all))) {
      if (!x[0]) { re.lastIndex++; continue; }
      if (x.groups.meet && x.groups.meet !== x.groups.meet.toLowerCase()) continue;   // capitals: no Meet code
      out += all.slice(at, x.index) + `<span data-nosnippet>${x[0]}</span>`;
      at = x.index + x[0].length;
    }
    return out + all.slice(at);
  });
}

// A time, or a range of times, as an event's own words write it: "4–5 PM", "3:00 – 4:00 PM", "7-9 pm", "1–2 p. m.",
// "12 p.m." — always ending in AM / PM (a. m. / p. m.), so a date ("2027-01-13") or a count ("3–4 groups") is never
// one.
const TIME_SPAN = /\b\d{1,2}(?::\d{2})?(?:\s?[–-]\s?\d{1,2}(?::\d{2})?)?\s?(?:[AaPp]\.\s?[Mm]\.|[AP]M\b|[ap]m\b)/g;

/**
 * Times never split across two lines in an event's description people read (round 46's final review, UX-3): the Area
 * Chairs meetings' "4–5 PM Eastern · 3–4 PM Central · 2–3 PM Mountain · 1–2 PM Pacific" broke as "… 2–" | "3 PM
 * Mountain" on the /events/ card, and "1–" | "2 p. m." on the printed Spanish page — a range cut at its dash reads as
 * two times. In each TIME_SPAN every space becomes a no-break space (U+00A0) and the dash gets a word joiner (U+2060,
 * no break, nothing to see) on both sides (a line may break after a dash, even before a no-break space). Only text is
 * read, never a tag or its attributes; plain text goes through `| escape` first (the `| cmGlueTimes` filter, after
 * cmNoSnippet, in events.njk, partials/event-page.njk and event-share-cancelled.njk). The calendars, the search index
 * and the structured data keep the plain words. A glued time is at most ~15 characters: it never makes a phone's
 * line overflow, even at 150 % text.
 */
export function glueTimes(html) {
  return String(html ?? "").replace(/(<[^>]*>)|([^<]+)/g, (m, tag, text) => tag || text.replace(TIME_SPAN,
    (s) => s.replace(/\s/g, "\u00a0").replace(/[–-]/g, "\u2060$&\u2060")));
}

/** (round 50's acceptance) A title's day range kept on one line in its page's h1: "January 8 – 10, 2027", "19–21 de marzo"
 *  never broken after the dash ("…de NETA 65, 19–" | "21 de marzo" on a phone; Intl's thin spaces around an English
 *  dash are break points too) — the range in a <span class="whitespace-nowrap">, its characters as they were (no
 *  invisible joiners: the h1's words stay the tab title's and the breadcrumb's, for people and machines alike; a comma
 *  after it inside it too). Plain
 *  text in, HTML out: the text escaped (the hero prints it | safe); the tab title, the share card and the structured
 *  data keep Intl's words.
 *  (round 54's review) Two more pieces of a title stay whole, each a box of its own that moves to the next line in one
 *  piece (inline-block: a box wider than the whole line still wraps inside, so nothing is ever pushed off a phone):
 *  the long dash with the word before it — "…Intergroup Meeting —" | "Fort Worth, December 22, 2026", never a line that
 *  starts with the dash —, and the title's own language note, "(in Spanish)" / "(en inglés)" (with that dash, or the
 *  comma, after it) — never "… Gathering (in" | "Spanish) — Longview".
 *  (round 56) `last`: the title's last two words are such a box too ("de 2026", "22, 2027"; the word before a dash with
 *  them). For an event page's own title, which runs round the hero's grapes on a phone: beside a float no browser balances
 *  the lines, and the year stood alone on the last one. */
const ESC_HTML = { "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;" };
const escHtml = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ESC_HTML[c]);
// a day range ("8 – 10,", "19–21"; Intl's thin spaces too), with what follows it at once
const DAY_RANGE = "\\d+[ \\u2009\\u202f]*–[ \\u2009\\u202f]*\\d+[,.;:)]?";
const LANG_NOTE = "\\((?:in|en) (?:English|Spanish|inglés|español)\\)";
const TITLE_GLUE = new RegExp(`(${DAY_RANGE})|(?:${LANG_NOTE}|[^\\s<>]+) —(?= )|${LANG_NOTE}[,.;:]?`, "giu");
const TITLE_LAST = new RegExp(`^(.*(?<!–) )((?!— |(?:English|Spanish|inglés|español)\\))(?:${DAY_RANGE}|\\((?:in|en) [^ )]+\\)(?: —)?|[^ ]+(?: —)?) [^ ]+)$`, "su");
export function glueRange(text, last = false) {
  const end = last && String(text ?? "").match(TITLE_LAST);
  if (end) return `${glueRange(end[1])}<span class="inline-block">${glueRange(end[2])}</span>`;
  // (a comma or the like right after a range goes in too: a reader that takes a tag for a space never reads "22 , 2027")
  return escHtml(text).replace(TITLE_GLUE, (m, range) => `<span class="${range ? "whitespace-nowrap" : "inline-block"}">${m}</span>`);
}

/**
 * (round 54's review) An event's day and time as an event page writes them — its Details' "When", the line under its
 * title, the line of a small card ("Tuesday, December 22, 2026 · 6:00 – 9:00 PM CST") — in pieces that break well:
 *   · what follows each " · " (its time with its zone; "Time not announced yet …") is a box of its own (inline-block): it
 *     moves to the next line WHOLE when it does not fit behind the day — until then "… 2026 · 6:00 –" | "9:00 PM CST" in
 *     the Details' column and "… · 1:00 – 5:30 PM" | "CST" on a phone (a range cut at its dash reads as two times; the
 *     zone alone on a line as nothing) —, and wraps inside only when it is longer than a whole line (never past it);
 *   · the " · " stays at the end of the day's line (a no-break space before it), as before;
 *   · in the day's own words a range keeps its dash inside: "Friday – Sunday," and "25 – 27," are boxes too ("Friday –
 *     Sunday, June 25" | "– 27, 2027" on a phone);
 *   · inside a piece that is a sentence — "Time not announced yet (usual time: 2:00 – 3:00 PM Central time)", "Time
 *     not listed — see the event website" — a time that comes after other words is a box of its own too (the range is
 *     not cut where the sentence wraps), and a long dash keeps the word before it ("Time not listed —" | "see the event
 *     website", never a line that starts with the dash). A piece that BEGINS with its time ("8:00 – 10:00 PM CDT") is
 *     one box and no more: where even a whole line is too short for it (the Details' value column of a 320px phone is
 *     114px) it wraps as plain words do, "7:00 – 9:00 PM" | "CDT" — a box inside it would take a line for "PM" alone.
 * Plain text in, HTML out (escaped: the templates print it | safe); the words themselves are unchanged — no invisible
 * joiners, so who copies or hears the line gets what the share text and the calendars say. glueTimes (above) stays the
 * rule for a DESCRIPTION's times, which sit in running text.
 */
const WHEN_RANGE = new RegExp(`${DAY_RANGE}|[\\p{L}.]+[ \\u2009\\u202f]+–[ \\u2009\\u202f]+[\\p{L}.]+[,.;:)]?`, "gu");
// a time or a range of times with its AM / PM ("7:00 PM", "8:00 – 10:00 PM", "10:00 AM – 12:00 PM", "7:00–8:00 p. m.",
// a comma right after it too) — or a long dash with the word before it
const AM_PM = "(?:[AaPp]\\.\\s?[Mm]\\.|[AP]M\\b|[ap]m\\b)";
const WHEN_PIECE = new RegExp(`\\b\\d{1,2}(?::\\d{2})?(?:\\s?${AM_PM})?(?:\\s?[–-]\\s?\\d{1,2}(?::\\d{2})?)?\\s?${AM_PM}[,;]?|[^\\s<>]+ —(?= )`, "gu");
export function glueWhen(text) {
  const [day, ...rest] = String(text ?? "").split(" · ");
  const box = (html) => `<span class="inline-block">${html}</span>`;
  return [escHtml(day).replace(WHEN_RANGE, box),
    ...rest.map((part) => box(escHtml(part).replace(WHEN_PIECE, (m, at) => (at === 0 ? m : box(m)))))].join("&nbsp;· ");
}

/** An instant as the wall time of a time zone with its UTC offset — "2027-01-17T13:00:00-06:00" (Central Standard
 *  Time), "2027-03-19T18:00:00-05:00" (daylight time): the offset at that very instant (central-time.js zoneParts and
 *  offsetMinutes), so the night the clocks change comes out right. "" for a time or zone that cannot be read. An
 *  Event's startDate / endDate (eventLd, since round 35): the time the page shows, as Google's own example writes it
 *  ("2019-07-20T17:00:00-07:00") — a UTC time (".000Z") carries the next day's date for an evening event, and a
 *  plain reader of the data (an AI tool) repeats that date. */
export function localIso(ms, tz = TZ) {
  const zone = validZone(tz);
  const p = zoneParts(Number(ms), zone), o = offsetMinutes(Number(ms), zone);
  if (!p || !Number.isFinite(o)) return "";
  const a = Math.abs(o);
  return `${String(p.y).padStart(4, "0")}-${pad2(p.mo + 1)}-${pad2(p.d)}T${pad2(p.h)}:${pad2(p.mi)}:${pad2(p.s)}`
    + `${o < 0 ? "-" : "+"}${pad2(Math.floor(a / 60))}:${pad2(a % 60)}`;
}

// An event's place for search engines when it is held at a place with a real address → its Place (eventPlace), from
// `location` (its place in a language: ev.location, or eventLocation's for another language), else null: no place,
// one "to be announced", an online event from an outside calendar (La Viña's brings in Spanish-language ones from
// anywhere: its "place" is where to join, "Zoom ID: … Código: …"), or a place without a street or without a city, a
// state or a ZIP code (a text such as "Sala virtual" beside an online link, a venue's name alone, and since round 43 a
// city alone — "El Paso, Texas", "Maude Cobb . Convenció center LONGVIEW TX 75604" —: Google asks for "the venue's
// detailed street address", and lists a bare city under "not recommended", as the address and as the place's name).
// A place with no venue named (its text starts with the house number) has no name: Google — "If you don't know the
// name of the location, don't use this property". eventLd's rule, and eventLeaf's.
function heldAt(ev, location) {
  if (!ev || ev.locationTba || !location) return null;
  if (ev.item?.extra?.scope === "online") return null;
  const place = eventPlace(location, ev.item?.extra);
  const a = (place && place.address) || {};
  if (!a.streetAddress || !(a.addressLocality || a.addressRegion || a.postalCode)) return null;
  return /^\d/.test(place.name) ? { "@type": "Place", address: a } : place;
}

/** An event's place in words, for what an event's own page says in a sentence and in its description (since round 43):
 *  its location as its card shows it, "" when it is to be announced or only says how to join online (an outside
 *  calendar's "Zoom ID: … Código: …"). */
export function placeWords(ev) {
  const s = ev && !ev.locationTba ? String(ev.location ?? "").replace(/\s+/g, " ").trim() : "";
  return saysHowToJoin(s) ? "" : s;
}

/** A place that is only a city (or a state), no venue and no street: "El Paso, Texas" — so an English sentence says
 *  "in El Paso, Texas", not "at" (since round 43: the lede of an event's own page, a cancelled event's notice). A text
 *  the parts of which are not known ("Hilton Tyler") is a venue's name. */
export function cityAlone(location, extra) {
  const place = eventPlace(location, extra), a = (place && place.address) || {};
  if (a.streetAddress || !(a.addressLocality || a.addressRegion)) return false;
  // (with a venue, the place's name is the venue's: what comes after it is the city; without one, the whole text)
  const s = String(location).replace(/\s+/g, " ").split(",").map((x) => x.trim()).filter(Boolean).join(", ");
  const rest = s.startsWith(place.name) ? s.slice(place.name.length).replace(/^,\s*/, "") : s;
  return !rest || US_COUNTRY.test(rest);
}

// An event's own page on another site (neta65.org's event page, aalavina.org's …): its link when it is one, else "" —
// never a flyer on Google Drive / Docs, a site's home page (the CityWide booth's link is CityWide's site, not the
// booth) or a page of our own site (root: its address), nor — since round 37 — a meeting's room (a `url:` line that
// is the event's Zoom or Teams link, platformOf: how to join, with its pwd= token, is no page about the event). eventLd's
// sameAs, and since round 37 an event page's "Official page" (eleventy/event-page-model.js).
export function ownPageOf(ev, root) {
  const link = ev && ev.linkExternal ? String(ev.link || "") : "";
  try {
    const u = new URL(link);
    if (!/^(?:drive|docs)\.google\.com$/i.test(u.hostname) && u.pathname.replace(/\/+$/, "") && !link.startsWith(root)
      && !platformOf(link)) return link;
  } catch { /* no link of its own */ }
  return "";
}

/** The address of an event's own page on this site in a language: "/events/<its card's anchor>/"
 *  ("/es/events/<anchor>/") — the address its card's Share button sends. Since round 37 a full page for every event
 *  but a committee meeting (eleventy/event-pages.js eventPagePlan: src/pages/event-share-leaf.njk; a cancelled event's
 *  notice, event-share-cancelled.njk, while its day is to come), since round 43 every one of them indexable and in the
 *  sitemap. Until round 37 only a leaf (eventLeaf, since round 35) had a page there; every other event a small page
 *  that sent people on to its card (src/pages/event-share.11ty.js, gone). Where a link to an event goes is
 *  eventPageHref's answer (a committee meeting: its section of /meetings/; a cancelled event that is over: /events/). */
export function eventPagePath(ev, lang) {
  return `${lang && lang !== "en" ? "/" + lang : ""}/events/${ev.anchor}/`;
}

// an anchor fit for an address (eventAnchor makes no other; an id written by hand might)
export const EVENT_PAGE_ANCHOR = /^[a-z0-9][a-z0-9-]*$/;

/**
 * Since round 35: does an event's own page on this site carry its Event — is it a LEAF? Google's event results take
 * only such pages: "Each event MUST have a unique URL (a leaf page) and markup on that URL" and "The event experience
 * on Google only supports pages that focus on a single event" (its Event rules, 2026-11-19); and a short page about one
 * event is a far better thing for an AI answer to quote than the whole Events page. An event:
 *   - still to come, not a committee meeting (its page is /meetings/), with an anchor fit for an address;
 *   - held at a place with a real street address in EVERY language of the site (heldAt — so each page has its twin's
 *     Event too): never online only ("Virtual experiences that have no real-world component aren't supported": the
 *     Grapevine Meeting, La Viña's workshop), never a place "to be announced" or a city alone.
 * Since round 43 that is the whole rule: a date of a monthly series (the CityWide booth's Saturdays, each on its own
 * page), an event with a page of its own elsewhere (the Area's assemblies' neta65.org pages — named as sameAs) and one
 * from the magazines' own calendars are leaves too when they are held at such a place. Until then they had no Event on
 * their page, and /events/ told search engines about them in a list — which Google does not read as events.
 * One answer everywhere: the events' page plan (eleventy/event-pages.js eventPageTier: a leaf's page is tier "leaf", the
 * only one with its Event's markup) and so the pages themselves (src/pages/event-share-leaf.njk). Once the event is
 * over, the next build writes its page without it ("This event is over"). langs: the site's languages.
 */
export function eventLeaf(ev, site, langs = ["en", "es"]) {
  if (!ev || ev.past || ev.committee || !EVENT_PAGE_ANCHOR.test(ev.anchor || "")) return false;
  const ls = Array.isArray(langs) && langs.length ? langs : ["en", "es"];
  return ls.every((l) => !!heldAt(ev, eventLocation(ev.item, l).location));
}

/* ---- Round 37: every event's own page, a page per monthly series (the spine: eleventy/event-pages.js) ---- */

/** Is an event cancelled — a data item (content/events `cancelled: true` → extra.cancelled) or a /events/ event
 *  (its own `cancelled`, or its record's)? Read the same way wherever an event's page or link is worked out, so a
 *  cancelled event never gets an ordinary page or a link to one (eventPageHref, eleventy/event-pages.js). */
export function eventCancelled(x) {
  if (!x || typeof x !== "object") return false;
  return x.cancelled === true || x.extra?.cancelled === true || x.item?.cancelled === true || x.item?.extra?.cancelled === true;
}

/** The address of a monthly series' own page (config/site.yml `recurring_events:` — the CityWide booth, La Viña's
 *  monthly workshop, the Grapevine Meeting) in a language: "/events/series/<key>/" ("/es/events/series/<key>/").
 *  Two steps under /events/, so it never meets an event's own page (/events/<anchor>/: "series" is a reserved
 *  anchor). A key that is not fit for an address (letters, digits and dashes) gets no page: /events/ itself. */
export function seriesPagePath(key, lang = "en") {
  const k = String(key ?? "");
  return `${lang && lang !== "en" ? "/" + lang : ""}/events/${EVENT_PAGE_ANCHOR.test(k) ? `series/${k}/` : ""}`;
}

/**
 * Where a link to an event goes, on this site, in a language — a path without the site's address or path prefix
 * (the `url` filter / siteUrl add those). It takes a /events/ event (normalizeEvents) or a data item (db.events.items):
 *   - a committee meeting → its section of /meetings/ (COMMITTEE_MEETING_PATH): it has no page of its own;
 *   - an anchor not fit for an address (EVENT_PAGE_ANCHOR) → its card, "/events/#<anchor>" (the anchor
 *     percent-encoded: a browser decodes it again to find the card's id);
 *   - a cancelled event that is over → "/events/" (its notice page is gone, and so is its card);
 *   - anything else → its own page, "/events/<anchor>/" (eventPagePath): every event /events/ lists has one since
 *     round 37 — a date of a monthly series, an event that is over (while events.json keeps it) and an upcoming
 *     cancelled event (its notice) too.
 * opt: { now — the moment "over" is read at (a data item's; a /events/ event says it: ev.past; default: now),
 *        plan — eleventy/event-pages.js eventPagePlan's answer: an event it has no page for in this language links
 *        to its card ("/events/#<anchor>", or "/events/" once it is over) instead of a page that was never written }.
 */
export function eventPageHref(x, lang = "en", opt = {}) {
  const L = lang || "en";
  const events = localPath("/events/", L);
  if (!x || typeof x !== "object") return events;
  const rec = x.item && typeof x.item === "object" ? x.item : x;
  if (x.committee === true || rec.category === "committee") return localPath(COMMITTEE_MEETING_PATH, L);
  const anchor = typeof x.anchor === "string" ? x.anchor : eventAnchor(rec);
  if (!EVENT_PAGE_ANCHOR.test(anchor || "")) return anchor ? events + "#" + encodeURIComponent(anchor) : events;
  const o = opt || {};
  const nowMs = o.now === undefined || o.now === null ? Date.now() : new Date(o.now).getTime();
  const past = typeof x.past === "boolean" ? x.past : rec.extra?.past === true || eventEndMs(rec) <= nowMs;
  // (cancelled: its notice page while it is still to come — the plan writes no ordinary page for it)
  if (eventCancelled(x)) return past ? events : eventPagePath({ anchor }, L);
  if (o.plan && o.plan.byAnchor && !o.plan.byAnchor[anchor]?.[L]) return past ? events : events + "#" + anchor;
  return eventPagePath({ anchor }, L);
}

/**
 * What a monthly series' own page (eleventy/event-pages.js eventPagePlan's hubs; seriesPagePath) gives its layout →
 * { title, headTitle, titleTail, description, nextText, lead, ogImage }, as eventPageMeta does for an event's:
 *   title        its title and its rule, "GV/LV booth at CityWide Dallas — Every second Saturday of the month"
 *                (evkind.series_title): no date in it, so the page's title stays the same month after month. Never
 *                " · " in it (base.njk puts the tail after one);
 *   headTitle    the same for the tab, search results and share card, its name alone when that title and its tail
 *                would be over TITLE_TAB characters (seriesHeadTitle, since round 50's acceptance);
 *   titleTail    eventsTitleTail: "AA events — NETA 65" ("Eventos de AA — NETA 65"), shorter when the title names NETA
 *                65 or is long;
 *   description  its rule with its time ("Every second Saturday of the month · 5:30 – 7:30 PM Central time"), where
 *                (the next date's place in brief, "Lovers Lane United Methodist Church, Dallas", or "Online on Google
 *                Meet" — the platform's name only), its next date (nextText, since round 37's fixer) and its summary
 *                without a sentence that says how to join (plainLine) or gives its own meeting ID, code or link
 *                (withoutJoinValues), one plain line of at most EVENT_PAGE_DESC_MAX characters;
 *   nextText     its next date as a sentence, "Next: Thursday, January 28, 2027." (seriesNextText; "" none) — /llms.txt
 *                adds it even when the description had to be cut;
 *   lead         its rule with its time and where ("Every fourth Thursday of the month · 2:00 – 3:00 PM Central time ·
 *                Online on Zoom"), even when the description gives its day only (a moved next date): /llms.txt's line;
 *   ogImage      the next date's flyer (eventSharePicture: never an online meeting's), else null (the committee's card).
 * hub: a plan's hub ({ series }: its next date may be one the host moved, ev.seriesOf) or seriesNext's answer itself.
 */
export function seriesPageMeta(hub, site, lang = "en") {
  const s = (hub && hub.series) || hub || {};
  const next = s.next || {};
  const line = (v) => String(v ?? "").replace(/\s+/g, " ").trim();
  const title = line(s.title || next.title);
  // (placeWords: never a place that only says how to join — a date the host moved is its calendar's own listing)
  const place = next.locationTba ? "" : placeWords(next) ? placeInBrief(next)
    : next.isOnline ? (next.platform ? t("committee.events.online_on", lang, { platform: next.platform }) : t("committee.events.online", lang)) : "";
  const summary = withoutJoinValues(s.summary ?? next.summary, [s.join?.id, s.join?.url, next.meetingId, next.online]);
  // (round 50: a moved next date says so, and that no time is given for it — seriesNextText)
  const nextText = seriesNextText(next, lang, s.rule);
  // (round 50) a next date the host moved, or one without a time, comes FIRST — what a reader must not miss, whole
  // within the cut ("Next: Wednesday, December 16, 2026 (instead of Thursday, December 24; time not announced). Every
  // fourth Thursday of the month · Online on Zoom — …"): after the rule's line it was cut off, or cut in two. The rule
  // then gives its day only (recurrenceDay): its usual time is not that date's — the note says it has none, or it is
  // its own — and the cut took it from its zone ("… 2:00–3:00 p. m.…") and the platform after it; the page says both
  const odd = !!nextText && !next.multiDay && !!(next.seriesOf || next.timeNotListed);
  const rule = [line(odd ? s.recurrenceDay || s.recurrence : s.recurrence), place].filter(Boolean).join(" · ");
  const text = odd ? [nextText, [rule, plainLine(summary, 1000)].filter(Boolean).join(" — ")].filter(Boolean).join(" ")
    : [rule, [nextText, plainLine(summary, 1000)].filter(Boolean).join(" ")].filter(Boolean).join(" — ");
  const picture = shareImage(eventSharePicture(next), site || {});
  const pageTitle = t("evkind.series_title", lang, { title, when: line(s.recurrenceDay) }).replace(/ · /g, " — ");
  const headTitle = seriesHeadTitle(pageTitle, title, lang);
  return {
    title: pageTitle,
    headTitle,
    titleTail: eventsTitleTail(headTitle, lang),
    description: clipDescription(text),
    nextText,
    // (round 50's acceptance) its rule WITH its usual time, and where — what /llms.txt's line starts with, whole,
    // whatever the description had to leave out (a moved next date's description gives the day only)
    lead: [line(s.recurrence), place].filter(Boolean).join(" · "),
    ogImage: picture ? { src: picture.url, alt: t("committee.events.flyer_alt", lang, { title }) } : null,
  };
}

/* ---- Round 38: the committee meeting's own "All dates" page (src/pages/events-committee.njk) ----
   The monthly series each have their page (/events/series/<key>/: eleventy/event-pages.js hubs); since the events
   list's redesign /events/ shows the committee meeting as ONE card (its next date), and its later dates — those of
   2028 too — were on no page. This one lists EVERY committee meeting still to come (the same events /events/ and the
   calendar files have: normalizeEvents, through config/site.yml events_until's month), by year, each with its guest
   speaker, its own "Add to calendar", its flyer and Share (a link to it on this page: #ev-committee-YYYY-MM-DD — an
   old /events/#ev-committee-… link is sent on here, committee.js cmEvents). Indexable, in the sitemap with its twin,
   in the site search (eleventy/filters/library.js), like a series' page. Its address: the key evList gives the
   committee meeting's series ("committee-meeting") under /events/series/ — no config/site.yml recurring_events key
   may take it. */
export const COMMITTEE_DATES_KEY = "committee-meeting";
export const COMMITTEE_DATES_PATH = `/events/series/${COMMITTEE_DATES_KEY}/`;

const committeeMemo = new WeakMap();
const NO_EVENTS = [];
/**
 * The committee meeting's dates page in a language → { path ("/[es/]events/series/committee-meeting/"), dates (every
 * committee meeting still to come: /events/ events, soonest first — never a cancelled one), years ([{ year, dates }]),
 * next (its first date, or null), rule ("Every third Wednesday of the month · 7:00 – 8:00 PM Central time": the
 * settings' own line, with its zone), platform ("Google Meet"), head: { title ("<its title> — Every third Wednesday of
 * the month", as a series' page's), titleTail, description (its rule, where, its next date and what the page holds:
 * at most EVENT_PAGE_DESC_MAX characters, never how to join), nextText, ogImage (the next date's flyer — eventSharePicture:
 * none for the meeting held online, whose flyer prints how to join) } } — with no
 * date to come (no meeting: in the settings, COMMITTEE_EMPTY) dates is [] and head null: the template writes no page.
 * `now`: the build's moment (site.built).
 */
export function committeeDatesPage(items, site, lang = "en") {
  const list = Array.isArray(items) ? items : NO_EVENTS;
  const key = `${lang}|${site?.built ?? ""}|${site?.url ?? ""}`;
  const memo = committeeMemo.get(list) || {};
  if (memo[key]) return memo[key];
  const built = Date.parse(String(site?.built || ""));
  const now = Number.isFinite(built) ? new Date(built) : new Date();
  const m = site?.meeting || {};
  const dates = !Object.keys(m).length ? [] : normalizeEvents(EMPTY ? [] : list, site || {}, lang, { now })
    .filter((ev) => ev.committee && !ev.past && !eventCancelled(ev));
  const next = dates[0] || null;
  const platform = String(m.platform || "").trim() || "Zoom";
  const rule = recurrenceText(monthlyRule(m), lang) || meetingRuleText(m, lang);
  const years = [];
  for (const ev of dates) {
    const y = ev.startYmd.slice(0, 4);
    if (!years.length || years[years.length - 1].year !== y) years.push({ year: y, dates: [] });
    years[years.length - 1].dates.push(ev);
  }
  let head = null;
  if (next) {
    const title = String(next.title || "").replace(/\s+/g, " ").trim();
    const pageTitle = t("evkind.series_title", lang, { title, when: meetingRuleText(m, lang) }).replace(/ · /g, " — ");
    const nextText = seriesNextText(next, lang);
    const place = t("committee.events.online_on", lang, { platform });
    const text = `${[rule, place].filter(Boolean).join(" · ")} — ${[nextText, t("evlist.cm_dates_desc", lang)].filter(Boolean).join(" ")}`;
    const picture = shareImage(eventSharePicture(next), site || {});
    const headTitle = seriesHeadTitle(pageTitle, title, lang);
    head = {
      title: pageTitle,
      headTitle,
      titleTail: eventsTitleTail(headTitle, lang),
      description: clipDescription(text),
      nextText,
      ogImage: picture ? { src: picture.url, alt: t("committee.events.flyer_alt", lang, { title }) } : null,
    };
  }
  const page = { path: localPath(COMMITTEE_DATES_PATH, lang), dates, years, next, rule, platform, head };
  memo[key] = page;
  committeeMemo.set(list, memo);
  return page;
}

// (round 37's fixer) A series' next date as a sentence — "Next: Thursday, January 28, 2027." ("Próxima fecha: jueves,
// 28 de enero de 2027."; over several days its range): the rule alone ("Every fourth Thursday") lets a reader, or an
// AI tool, work out a date that does not happen (a month the series skips, a date the host moved, a series that has
// not started yet). The rule's line already gives the time. "" when there is no next date.
// (round 50) A date the host moved (next.seriesOf: La Viña's workshop on Wednesday, December 16 for Thursday, December
// 24) says so, and a day given without a time says that too — "Next: Wednesday, December 16, 2026 (instead of
// Thursday, December 24; time not announced)." —: the rule's line before it ("Every fourth Thursday · 2:00 – 3:00 PM")
// and a bare Wednesday read as a contradiction, or as a Wednesday at 2 PM the site does not confirm. `rule`: the
// series' { weekday, n } (seriesNext's rule) — without it no "instead of". (seriesNextWords: the words after "Next:",
// for an event page's lede, eleventy/event-page-model.js.)
function seriesNextText(next, lang, rule = null) {
  const words = seriesNextWords(next, lang, rule);
  return words ? t("evkind.series_next", lang, { next: words }) : "";
}
export function seriesNextWords(next, lang = "en", rule = null) {
  const day = String((next && (next.multiDay ? next.rangeLabel : next.dateLabel)) ?? "").replace(/\s+/g, " ").trim();
  if (!day) return "";
  const notes = [];
  const from = next.seriesOf ? movedFromYmd(next, rule) : "";
  if (from) notes.push(t("evkind.series_moved_from", lang, { day: fmt(new Date(`${from}T12:00:00Z`), lang, { weekday: "long", month: "long", day: "numeric", timeZone: "UTC" }) }));
  if (next.timeNotListed && !next.multiDay) notes.push(t("evkind.series_no_time", lang));
  const words = lang === "es" ? day.charAt(0).toLowerCase() + day.slice(1) : day;
  return notes.length ? `${words} (${notes.join("; ")})` : words;
}

// The day a moved date stands in for: its series' rule's day of its month ("2026-12-24"), "" when that is its own day
// or the rule is not known (event-list.js seriesNotes pairs them the same way).
export function movedFromYmd(ev, rule) {
  const wd = typeof rule?.weekday === "number" ? rule.weekday : WD[String(rule?.weekday ?? "").toLowerCase()];
  const n = Number(rule?.n ?? rule?.week_of_month);
  const ymd = String(ev?.startYmd || "");
  if (wd === undefined || !Number.isInteger(n) || !/^\d{4}-\d{2}-\d{2}$/.test(ymd)) return "";
  const d = nthWeekday(Number(ymd.slice(0, 4)), Number(ymd.slice(5, 7)) - 1, wd, n);
  const from = d ? `${ymd.slice(0, 7)}-${String(d).padStart(2, "0")}` : "";
  return from && from !== ymd ? from : "";
}

// A monthly series' usual time with its zone, from its settings ("2:00 – 3:00 PM Central time": the part of its rule's
// line after " · "), "" when the series or its rule cannot be read.
function seriesUsualTime(site, key, lang) {
  const raw = site?.recurring_events;
  const entries = Array.isArray(raw) ? raw : raw && typeof raw === "object" ? [raw] : [];
  const sp = entries.map((e) => (e && typeof e === "object" && e.enabled !== false ? monthlyRule(e, true) : null))
    .find((e) => e && e.key === key);
  if (!sp) return "";
  const line = recurrenceText({ week_of_month: Number(sp.week_of_month), weekday: String(sp.weekday), start: meetingStart(sp), end: meetingEnd(sp) }, lang);
  const i = line.indexOf(" · ");
  return i < 0 ? "" : line.slice(i + 3);
}

/**
 * (round 50) An event's time in the words of its OWN page (its hero, Quick facts, its head's description, its date in
 * the list of its series' dates there): as its lists give it (ev.timeLabel), but never "Time not listed — see event
 * details" — on its own page that pointed to itself. A day only from an outside calendar (ev.timeNotListed):
 *   - a date the host moved (ev.seriesOf) → "Time not announced yet", with the series' usual time when its settings
 *     give one, said as the USUAL time and never as this date's: "Time not announced yet (usual time: 2:00 – 3:00 PM
 *     Central time)";
 *   - any other → "Time not listed — see the organizer's page" (its page's "Organizer's page" button: it has one, its
 *     calendar's listing), else "Time not announced yet".
 */
export function ownTimeLabel(ev, site, lang = "en") {
  if (!ev) return "";
  if (!ev.timeNotListed) return String(ev.timeLabel ?? "");
  return timeNotListedLabel(ev, site, lang);
}
// ownTimeLabel's words for a day given without its time (normalizeEvents' lists use them too, since round 50's
// acceptance; home.js homeEventInfo for the home page's cards): { seriesOf, linkExternal } of the event.
export function timeNotListedLabel(ev, site, lang = "en") {
  if (ev.seriesOf) {
    const usual = seriesUsualTime(site, ev.seriesOf, lang);
    return usual ? t("committee.events.time_usual", lang, { time: usual }) : t("committee.events.time_not_announced", lang);
  }
  return ev.linkExternal ? t("committee.events.time_organizer", lang) : t("committee.events.time_not_announced", lang);
}
/** ownTimeLabel's whole line — its day and time, as ev.shareWhen: "Wednesday, December 16, 2026 · Time not announced
 *  yet (usual time: 2:00 – 3:00 PM Central time)". */
export function ownWhen(ev, site, lang = "en") {
  if (!ev) return "";
  return ev.timeNotListed ? [ev.dateLabel, ownTimeLabel(ev, site, lang)].filter(Boolean).join(" · ") : String(ev.shareWhen ?? "");
}

/**
 * (round 54's review) ownTimeLabel in the words an event's own PAGE shows (its hero, its Details' "When", the small
 * cards of the event pages — eleventy/event-page-model.js): a day an outside calendar gives without its time sent the
 * reader to "the organizer's page", a name no button of the page carries since round 54. It names what the page
 * really offers — `see`, from the page's own outside links:
 *   "site"  its "Event website: …" button          → "Time not listed — see the event website"
 *   "gv" / "lv"  a magazine's calendar listing     → "Time not listed — see Grapevine's calendar listing"
 *   "page"  its page on another site               → "Time not listed — see the event page"
 *   "none"  no outside page on the page at all     → "Time not announced yet"
 *   ""      as ownTimeLabel (the lists, an event's description in its page's head and the calendars keep those words).
 * Any other event — a time given, a date its host moved — reads as ownTimeLabel says it.
 */
const TIME_SEE = { site: "committee.events.time_see_site", gv: "committee.events.time_see_gv", lv: "committee.events.time_see_lv",
  page: "committee.events.time_see_page", none: "committee.events.time_not_announced" };
export function pageTimeLabel(ev, site, lang = "en", see = "") {
  const own = ownTimeLabel(ev, site, lang);
  return ev && ev.timeNotListed && !ev.seriesOf && ev.linkExternal && TIME_SEE[see] ? t(TIME_SEE[see], lang) : own;
}

/** The tail of an event page's or a series' page's <title>, after base.njk's " · " (since round 37's fixer; since round
 *  43 it says AA — "Grapevine" is also a city here and "La Viña" a vineyard: nothing else in most titles says what kind
 *  of event it is): "AA events — NETA 65" ("Eventos de AA — NETA 65"); "AA events" alone when the title already names
 *  NETA 65 ("NETA 65 Spring Assembly 2027, March 19 – 21 · AA events") or — since round 50 — when the WHOLE tab title,
 *  "<title> · AA events — NETA 65", would be over TITLE_TAB characters (a search result shows about 60: the tail was
 *  chosen from the long-month page title, so shorter titles got the longer tail, and 124 titles over 65 still ended in
 *  "— NETA 65", cut off); "Events" for "AA events" when the title itself says AA ("… A.A. Gathering") — never the same
 *  words twice, the useful part first, and never without "AA" (round 43's reason above). Since round 50's acceptance
 *  the length rule only drops "— NETA 65" from a title that names the committee's own (BRAND: "Grapevine", "La Viña",
 *  "GV/LV"): a title with none of them ("GSR/DCM Orientation 2027 — Central, January 17", "65th El Paso Jamboree, …")
 *  keeps it however long — every Area holds a GSR/DCM orientation, and a result with no site name (Bing) said nobody's.
 *  `title`: the name the tab shows (an event's headTitle — its month in short when long —, else its title);
 *  `longest` (a series' date: eventPageMeta) the longest name a date of its series can show, so every date of one
 *  series has the same tail (CityWide's May 8 had "— NETA 65", its 26 other dates not). */
const TITLE_LONG = 60;
const TITLE_TAB = 65;
const BRAND = /Grapevine|La Vi[ñn]a|GV\/LV/i;
export function eventsTitleTail(title, lang = "en", longest = "") {
  const s = String(title ?? "");
  const events = t(/(?<![\p{L}\p{N}])A\.?A(?![\p{L}\p{N}])/u.test(s) ? "nav.events" : "evpage.title_tail", lang);
  const full = `${events} — NETA 65`;
  if (/\bNETA\s*65\b/i.test(s)) return events;
  const long = String(longest || "").length > s.length ? String(longest) : s;
  return BRAND.test(s) && `${long} · ${full}`.length > TITLE_TAB ? events : full;
}

// (round 50's acceptance) A series' page's name in its tab, search results and share card (base.njk headTitle): its
// page title with its rule ("GV/LV booth at CityWide Dallas — Every second Saturday of the month") when that and its
// tail fit TITLE_TAB characters, else its name alone ("NETA 65 Grapevine & La Viña Committee Meeting · AA events": with
// its rule 98 characters, the rule cut off in a result anyway) — its h1 keeps the rule.
function seriesHeadTitle(pageTitle, name, lang) {
  return name && `${pageTitle} · ${eventsTitleTail(pageTitle, lang)}`.length > TITLE_TAB ? name : pageTitle;
}

// The longest name the tab can show for a date of `ev`'s series (eventsTitleTail's `longest`): its title on the 30th of
// September of its year — the longest month name in both languages, a two-digit day.
function longestSeriesName(ev, lang, say) {
  const year = String(ev.startYmd || "").slice(0, 4);
  if (!/^\d{4}$/.test(year)) return "";
  const d = { ...ev, multiDay: false, allDay: true, startYmd: `${year}-09-30`, endYmd: `${year}-09-30` };
  return tabName(say(eventDay(d, lang)), d, lang, say);
}

// An event's title in the browser tab, in search results and on its share card (since round 43): its page's title ("La
// Viña Workshop — Fort Worth, December 12, 2026"), and when that is long the month in short ("…, Dec 12, 2026") — its
// day is what tells two dates apart, and a search result would cut it off. `say`: the title around a day.
function tabName(pageTitle, ev, lang, say) {
  return pageTitle.length > TITLE_LONG ? say(eventDay(ev, lang, "short")) : pageTitle;
}

// A page's description cut to EVENT_PAGE_DESC_MAX characters — an event's page (eventPageMeta), a series' (seriesPageMeta,
// committeeDatesPage), a cancelled event's notice (cancelledPageMeta): its meta and share descriptions, its WebPage node,
// and /llms.txt's line for it, which is that description (src/pages/llms-txt.11ty.js). Since round 50 the cut ends at a
// whole sentence when it can: the last one of the summary — after the facts' " — " — that ends within the limit at
// least DESC_SENTENCE_MIN characters in, whole and with no "…" ("…for Area Grapevine chairs, on Zoom." where it was "…on
// Zoom. 4–5…", a second time that read as a conflict); else at a word with its "…", but never after a little word nor
// inside a name (DESC_STOP: "…para La…", "…Grapevine & La…", "…The host group and the…" became "…para…" — 90 of 205
// descriptions ended so). A sentence ends at ". ", "! " or "? " before a capital, a digit or an opening mark — never
// an abbreviation's dot ("p. m.", "A.A."; since the review of round 50 a place's or a title's too, DESC_ABBR: "…in Mt.
// Pleasant", "…St. Paul's", "Sra. …").
const DESC_SENTENCE_MIN = 100;
const DESC_ABBR = new Set(["st", "mt", "ft", "dr", "ave", "av", "rd", "blvd", "hwy", "pkwy", "ste", "mr", "mrs", "ms",
  "jr", "sr", "sra", "srta"]);
const DESC_STOP = new Set(["a", "an", "and", "at", "by", "for", "from", "in", "of", "on", "or", "the", "to", "with", "&",
  "al", "con", "de", "del", "e", "el", "en", "la", "las", "lo", "los", "o", "para", "por", "que", "su", "sus", "un", "una", "y"]);
const SENTENCE_END = /(?<![\s.]\p{L})[.!?](?=\s+[\p{Lu}\p{N}¿¡"“(])/gu;
export function clipDescription(text, max = EVENT_PAGE_DESC_MAX) {
  const s = String(text ?? "");
  if (s.length <= max) return s;
  const facts = s.indexOf(" — ");
  const from = Math.max(DESC_SENTENCE_MIN, facts < 0 ? 0 : facts + 3);
  let end = -1;
  for (const m of s.matchAll(SENTENCE_END)) {
    if (m.index + 1 > max) break;
    // (a word on its own before the dot: "1st." ends a sentence)
    const word = m[0] === "." ? (/(?:^|[^\p{L}\p{N}])(\p{L}+)$/u.exec(s.slice(0, m.index)) || [])[1] : "";
    if (word && DESC_ABBR.has(word.toLowerCase())) continue;
    if (m.index + 1 >= from) end = m.index + 1;
  }
  if (end > 0) return s.slice(0, end);
  let cut = s.slice(0, max - 1).replace(/\s+\S*$/, "");
  // (never a bracket left open: "… (instead of Thursday, December 24; time…" keeps the words before it — as the bingo
  // card's title is cut, event-pages.js cutAtWord — unless that leaves less than DESC_SENTENCE_MIN characters: then the
  // bracket is closed after the "…", "(instead of Thursday, December 24; time…)", one character kept for it)
  const open = cut.lastIndexOf("(");
  let close = "";
  if (open >= 0 && !cut.includes(")", open)) {
    if (open >= DESC_SENTENCE_MIN) cut = cut.slice(0, open);
    else { cut = s.slice(0, max - 2).replace(/\s+\S*$/, ""); close = ")"; }
  }
  for (;;) {
    const before = cut;
    cut = cut.replace(/[\s,;:·—–-]+$/, "");
    const w = /\s(\S+)$/.exec(cut);
    // (a little word, or a name's abbreviation — "…in Mt." — the name it starts cut off)
    if (w && (DESC_STOP.has(w[1].toLowerCase()) || DESC_ABBR.has(w[1].toLowerCase().replace(/\.$/, "")))) cut = cut.slice(0, w.index);
    if (cut === before) break;
  }
  return cut + "…" + (close && cut.lastIndexOf("(") > cut.lastIndexOf(")") ? close : "");
}

/**
 * A text without each sentence that gives one of an event's OWN ways in (since round 37): its meeting ID or code, its
 * online link — a /events/ event's meetingId and online, a series' join.id and join.url — however the text writes it
 * (spaces, dashes, dots and capitals aside: "815 9593 1777" is "815-9593-1777"; a link with or without its https://
 * and www.). plainLine leaves out the sentences whose WORDS say how to join (saysHowToJoin: "meeting ID", "Meet code",
 * a Zoom or Meet link …); this one also those that give the bare value ("Únete aquí: rva-tmst-vdb."). For the copies
 * made for machines: a series' page head (seriesPageMeta), an event's (eleventy/event-pages.js eventPageHead) and
 * its Event's description (eventLd), before plainLine. Sentences as plainLine cuts them, line by line; a line with nothing to leave out stays as it is. A
 * value of fewer than 6 letters and digits is not looked for (too short to tell from other words).
 */
export function withoutJoinValues(text, values) {
  const key = (v) => String(v ?? "").trim().replace(/^https?:\/\//i, "").replace(/^www\./i, "").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "");
  const own = [...new Set((Array.isArray(values) ? values : [values]).map(key).filter((k) => k.length >= 6))];
  const s = String(text ?? "");
  if (!own.length || !s) return s;
  return s.split("\n").map((line) => {
    const sentences = line.split(/(?<=[.!?])\s+/);
    const kept = sentences.filter((sentence) => !own.some((v) => key(sentence).includes(v)));
    return kept.length === sentences.length ? line : kept.join(" ");
  }).join("\n");
}

// The committee as an Organization for search engines: the site's own (base.njk, "#committee"), by its @id, with the
// same name as there (config/site.yml committee — English on every page: one @id, one name).
function committeeOrg(site) {
  const root = siteUrl("/", site || {});
  return compact({ "@type": "Organization", "@id": root + "#committee", name: String((site || {}).committee || ""), url: root });
}

/** (round 50) The groups a content/events file names as `organizer:` (in English, as its sync writes it: extra.organizer)
 *  that have a name of their own in another language — the words their own Spanish texts use (the file's summary_es) —
 *  with the article a sentence puts before it ("Lo organiza el Comité …"): { [the organizer: line]: { es: { name, the }
 *  } }. Read by eventOrganizer (its Organization's name on that language's page, and the page's "Organized by") and
 *  the page's lede (eleventy/event-page-model.js: organizerArticle). A group not listed keeps its name as written. */
const ORGANIZER_NAMES = Object.freeze({
  // content/events/2026-12-12-lv-writing-workshop-fort-worth.md (its summary_es: "Lo organiza el Comité Permanente de
  // La Viña del Distrito 90")
  "District 90 La Viña Committee": { es: { name: "Comité Permanente de La Viña del Distrito 90", the: "el" } },
  // content/events/2026-12-22-lv-intergroup-meeting-fort-worth.md (its summary_es and location_es) — "Oficina
  // Intergrupal Hispana de Fort Worth" everywhere in Spanish (the owner, 2026-12-14; config/site.yml's offices card
  // names it so too)
  "Fort Worth Spanish Intergroup": { es: { name: "Oficina Intergrupal Hispana de Fort Worth", the: "la" } },
});
/** The article a sentence puts before an organizer's name in a language ("el", "la"; "" none or not known). */
export function organizerArticle(name, lang = "en") {
  const n = String(name ?? "").trim();
  for (const v of Object.values(ORGANIZER_NAMES)) if (v[lang] && v[lang].name === n) return v[lang].the || "";
  return "";
}

/**
 * Who holds an event (a /events/ event: normalizeEvents), as eventLd tells search engines → its schema.org
 * Organization, or null when it is not ours to say. Since round 37 its own function (taken out of eventLd word for
 * word: the structured data is unchanged), for an event's own page too ("Organized by", eleventy/event-pages.js). In
 * this order:
 *   - La Viña or AA Grapevine for their own events we share (ev.host "lv" / "gv": config/site.yml links.lv_home /
 *     gv_home as their url);
 *   - null for one from their calendars (ev.group "calendar" without a host: their words, not ours);
 *   - the committee or group a content/events file names (`organizer:` — "District 87 La Viña Committee", never a
 *     person — and its optional https `organizer_url:`; only a hand-written event's: the magazines' calendars write
 *     an extra.organizer too, words read from their pages, never ours to repeat);
 *   - the Area (config/site.yml area / area_es, area_website) for its own events (eventTone "assembly": an assembly,
 *     an ACM, its town hall, its GSR/DCM orientations);
 *   - else the committee (committeeOrg: the site's Organization by its "#committee" @id — isCommitteeOrganizer).
 */
export function eventOrganizer(ev, site, lang = "en") {
  if (!ev) return null;
  const s = site || {};
  const pickS = (field) => String((lang !== "en" && s[`${field}_${lang}`]) || s[field] || "");
  if (ev.host === "lv") return compact({ "@type": "Organization", name: "La Viña", url: s.links?.lv_home || "" });
  if (ev.host === "gv") return compact({ "@type": "Organization", name: "AA Grapevine", url: s.links?.gv_home || "" });
  const x = ev.item?.extra || {};
  // (a hand-written event's: its record's category — a file written for a magazine's calendar listing is shown with
  // that calendar's, calendarOf — and its `organizer:` is said even then: the host La Viña's listing names, round 50)
  const named0 = (ev.item && typeof ev.item === "object" ? ev.item.category : ev.category) === "manual"
    ? String(x.organizer || "").replace(/\s+/g, " ").trim() : "";
  if (ev.group === "calendar" && !named0) return null;
  // (round 50) its own name in the page's language, where that group has one (ORGANIZER_NAMES — a Spanish page said
  // "Organiza: District 90 La Viña Committee"), as the Area's is (area_es)
  const named = (ORGANIZER_NAMES[named0]?.[lang] || {}).name || named0;
  if (named) return compact({ "@type": "Organization", name: named, url: /^https:\/\/[^\s/]+\.[^\s]+$/.test(String(x.organizer_url || "")) ? x.organizer_url : "" });
  if (eventTone(ev) === "assembly") return compact({ "@type": "Organization", name: pickS("area"), url: s.area_website || "" });
  return committeeOrg(s);
}

/** Is an organizer (eventOrganizer's) the committee itself — the site's Organization, by its @id? What decides the
 *  committee's card as an Event's picture and isAccessibleForFree (eventLd), and "Free" on an event's own page. */
export function isCommitteeOrganizer(org, site) {
  return !!org && org["@id"] === siteUrl("/", site || {}) + "#committee";
}

/** Is an event held in Spanish (a /events/ event; a data item too)? La Viña's own (ev.host "lv"), one from La
 *  Viña's calendar (category lv-calendar) or a content/events file tagged la-vina — never the page's language. The
 *  Event's inLanguage "es" (eventLd); since round 37 also an event page's "Language" and its bingo card's language
 *  (eleventy/event-pages.js). */
export function heldInSpanish(ev) {
  if (!ev) return false;
  const rec = ev.item && typeof ev.item === "object" ? ev.item : ev;
  const host = typeof ev.host === "string" ? ev.host : eventHost(rec);
  const tags = Array.isArray(rec.tags) ? rec.tags : [];
  return host === "lv" || (ev.category ?? rec.category) === "lv-calendar" || tags.includes("la-vina");
}

/**
 * What an event's own page (every tier since round 37 — eleventy/event-pages.js eventPageHead: src/pages/
 * event-share-leaf.njk) gives its layout → { title, headTitle, titleTail, description, ogImage }:
 *   title        its title and its day(s), "GSR/DCM Orientation 2027 — Central, January 17" (committee.events.
 *                page_title; the year once — eventDay leaves it out when the title gives it): the day is what a
 *                search result needs, and it keeps two events of one name apart (the [seo] check: no two pages of a
 *                language share a <title>). Since round 43 the page's h1 too. Never " · " in it: base.njk puts the tail
 *                after one;
 *   headTitle    the same for the browser tab, the search results and the share card (base.njk headTitle), with the
 *                month in short when the title is long (since round 43: tabName);
 *   titleTail    eventsTitleTail: "AA events — NETA 65" ("Eventos de AA — NETA 65"), "AA events" alone when the title
 *                names NETA 65 or is long;
 *   description  its day and time, where (its place in brief — the venue and its city, "Grupo Cinco, Garland":
 *                placeInBrief, the page shows the whole address —; since round 43 an online event's "Online on Google
 *                Meet": the platform's name only) and its summary, one plain line cut at a word, at most 160 characters
 *                with its "…" (what Google and Bing show whole: every page's description keeps to it, README → Search
 *                engines) — without the summary's sentences that say how to join online (plainLine: the page shows
 *                them to people; a search result's snippet is a machine's copy). Since round 43 an event with no
 *                summary (one from the magazines' own calendars, a dated flyer) says its name and whose calendar it is
 *                from in its place: a day and a city alone tell a search result nothing (committee.events.page_desc…);
 *   ogImage      its flyer, the link previews' picture ({ src, alt }: eventSharePicture, when it is a picture the
 *                previews show), else null — the committee's card (base.njk).
 */
export const EVENT_PAGE_DESC_MAX = 160;
export function eventPageMeta(ev, site, lang = "en") {
  const day = eventDay(ev, lang);
  const line = (v) => String(v ?? "").replace(/\s+/g, " ").trim();
  const title = line(ev.title);
  // (round 50: its time in its own page's words — ownWhen: never "see event details" on the details' own page)
  const when = line(ev.multiDay ? ev.rangeLabel : ownWhen(ev, site, lang));
  const words = placeWords(ev);
  const online = ev.platform ? t("committee.events.online_on", lang, { platform: line(ev.platform) }) : t("committee.events.online", lang);
  // (round 50) a hybrid event says both ways in ("Lewisville Group, Lewisville · also on Zoom": a search result and
  // /llms.txt lost "or join on Zoom" to the cut), and a place still to be announced says so ("Venue to be announced":
  // the ACMs' descriptions lost it to the cut, "The host group and the…")
  const also = !ev.isOnline ? "" : ev.platform ? t("evpage.desc_also_on", lang, { platform: line(ev.platform) }) : t("evpage.desc_also_online", lang);
  const where = words ? [placeInBrief(ev), also].filter(Boolean).join(" · ")
    : ev.locationTba ? line(ev.location) : ev.isOnline ? online : "";
  // (no summary: whose calendar it is from — the magazines' own for theirs, else the committee's)
  const outside = ev.group === "calendar" && !ev.host;
  const bare = () => t(!outside ? "committee.events.page_desc_ours" : ev.category === "gv-calendar" ? "committee.events.page_desc_gv"
    : "committee.events.page_desc_lv", lang, { title, committee: line((lang !== "en" && site?.[`committee_${lang}`]) || site?.committee) });
  const text = [[when, where].filter(Boolean).join(" · "), plainLine(ev.summary, 1000) || plainLine(bare(), 1000)]
    .filter(Boolean).join(" — ");
  const picture = shareImage(eventSharePicture(ev), site || {});
  const named = (date) => t("committee.events.page_title", lang, { title, date });
  const pageTitle = named(day);
  const headTitle = tabName(pageTitle, ev, lang, named);
  return {
    title: pageTitle,
    headTitle,
    // (round 50: from the name the tab shows — eventsTitleTail; a series' date: one tail for all of its dates, chosen
    // from the longest name one of them can show, the 30th of September of its year)
    titleTail: eventsTitleTail(headTitle, lang, ev.recurring ? longestSeriesName(ev, lang, named) : ""),
    description: clipDescription(text),
    ogImage: picture ? { src: picture.url, alt: t("committee.events.flyer_alt", lang, { title }) } : null,
  };
}

// An event's place in a few words (eventPageMeta's description): its venue and city ("Grupo Cinco, 5 Main St,
// Garland, TX 75041" → "Grupo Cinco, Garland"; a venue that names its city, "Primary Purpose Group – Arlington",
// alone), else its city ("1802 West Division Street, Arlington, TX 76012" → "Arlington"), else the place as written.
function placeInBrief(ev) {
  const whole = String(ev.location ?? "").replace(/\s+/g, " ").trim();
  const p = eventPlace(whole, ev.item?.extra);
  if (!p) return whole;
  const city = (p.address && p.address.addressLocality) || "";
  const venue = p.name !== whole ? p.name : "";
  if (venue && city) return foldText(venue).includes(foldText(city)) ? venue : `${venue}, ${city}`;
  return venue || city || whole;
}

// An event's day(s) as its page's <title> names them: "January 17, 2027", "March 19 – 21, 2027" (eventPageMeta,
// cancelledPageMeta).
// (since round 37's fixer) without its year when the title already gives it and the event is held within that year —
// "Winter ACM 2027, February 21", "NETA 65 Spring Assembly 2027, March 19 – 21": the year once is enough.
// `month`: "short" for a long title's tab ("Jan 17, 2027": tabName).
function eventDay(ev, lang, month = "long") {
  const allDay = !!ev.allDay;
  const year = String(ev.startYmd || "").slice(0, 4);
  const sameYear = /^\d{4}$/.test(year) && String(ev.endYmd || ev.startYmd || "").slice(0, 4) === year;
  const named = sameYear && new RegExp(String.raw`(?<!\d)${year}(?!\d)`).test(String(ev.title ?? ""));
  const D = { month, day: "numeric", ...(named ? {} : { year: "numeric" }), ...(allDay ? { timeZone: "UTC" } : {}) };
  const a = allDay ? new Date(ev.startYmd + "T12:00:00Z") : new Date(ev.startMs);
  const b = allDay ? new Date(ev.endYmd + "T12:00:00Z") : new Date(ev.endMs - 1);
  const day = ev.multiDay ? fmtRange(a, b, lang, D) : fmt(a, lang, D);
  // (a short month in Spanish takes no "de": "12 dic 2026", "29–31 ene 2027" — Intl writes one in a range)
  return lang === "es" && month === "short" ? day.replace(/ de /g, " ") : day;
}

// A multi-day event's first and last day, for its notice's sentence ("It was planned from Friday, March 19 to Sunday,
// March 21, 2027" — evcancel.was_range; "Estaba previsto del viernes, 19 de marzo al domingo, 21 de marzo de 2027"):
// the year once, on its last day (on both when they differ); a timed one with its start and end times ("Friday, March
// 19, 6:00 PM" … "Sunday, March 21, 2027, 1:00 PM CDT" — the zone on both when it changes in between) → { from, to }
// (cancelledPageMeta).
function dayRange(ev, lang) {
  const allDay = !!ev.allDay;
  const zone = allDay ? { timeZone: "UTC" } : {};
  const a = allDay ? new Date(ev.startYmd + "T12:00:00Z") : new Date(ev.startMs);
  const b = allDay ? new Date(ev.endYmd + "T12:00:00Z") : new Date(ev.endMs);
  const D = { weekday: "long", month: "long", day: "numeric", ...zone };
  const yearOf = (d) => fmt(d, lang, { year: "numeric", ...zone });
  let from = fmt(a, lang, yearOf(a) === yearOf(b) ? D : { ...D, year: "numeric" });
  let to = fmt(b, lang, { ...D, year: "numeric" });
  if (!allDay) {
    const T = { hour: "numeric", minute: "2-digit" };
    const zoneOf = (d) => (fmt(d, lang, { hour: "numeric", timeZoneName: "short" }).match(/\S+$/) || [""])[0];
    from += ", " + fmt(a, lang, zoneOf(a) === zoneOf(b) ? T : { ...T, timeZoneName: "short" });
    to += ", " + fmt(b, lang, { ...T, timeZoneName: "short" });
  }
  return { from, to };
}

/**
 * Since round 37: what the notice page of a CANCELLED event (content/events `cancelled: true` — db.events.cancelled;
 * src/pages/event-share-cancelled.njk, at the address its page had, eventPagePath, while its day is still to come)
 * gives its layout, and its words → { title, headTitle, titleTail, description, ogImage, was, when, place }:
 *   title        "Cancelled: <its title>, <its day(s)>" (evcancel.page_title — the day as eventPageMeta writes it:
 *                every page's <title> its own). Since round 43 the notice's h1 too, as on an event's page: two cancelled
 *                dates of one series had one h1;
 *   headTitle    the same for the tab, the search results and the share card (tabName, as eventPageMeta's);
 *   titleTail    eventsTitleTail, as eventPageMeta's ("AA events — NETA 65", "Eventos de AA — NETA 65" …);
 *   description  "Cancelled. It was planned for <its day and time> · <its place in brief>." (evcancel.desc; over
 *                several days "… planned from <first day> to <last day> · …", evcancel.desc_range; an online event:
 *                "Online on Zoom"; a place to be announced: its day alone), at most 160 characters with its "…" —
 *                never how to join;
 *   ogImage      null: the committee's card (base.njk) — never the flyer of an event that will not take place;
 *   was          the sentence that says when and where it was to be held: "It was planned for Saturday, November 28,
 *                2026, 7:00 – 9:00 PM CST at <its place, as its card writes it>." (evcancel.was; a city alone, "in El
 *                Paso, Texas": was_city, cityAlone; online: was_online; no place known: was_date) — over several days
 *                "It was planned from Friday, March 19 to Sunday, March 21, 2027 at …" (evcancel.was_range,
 *                was_range_city, was_range_online, was_range_date: dayRange — never the cards' short "Fri, Mar 19 – Sun, Mar 21", and in Spanish "del …
 *                al …", never "para el" before a range);
 *   when         its day and time in words, as that sentence writes them (an all-day event: its day; one over several
 *                days: "<first day> – <last day>") — in Spanish with its first letter small ("Estaba previsto para el
 *                sábado, …");
 *   place        its place as its card writes it ("" online only, or a place to be announced).
 */
export function cancelledPageMeta(ev, site, lang = "en") {
  const line = (v) => String(v ?? "").replace(/\s+/g, " ").trim();
  const title = line(ev.title);
  const range = ev.multiDay ? dayRange(ev, lang) : null;
  const phrase = range ? "" : line(ev.allDay ? ev.dateLabel : [ev.dateLabel, ev.timeLabel].filter(Boolean).join(", "));
  const when = range ? line(`${range.from} – ${range.to}`) : lang === "es" ? phrase.charAt(0).toLowerCase() + phrase.slice(1) : phrase;
  const v = range ? { from: line(range.from), to: line(range.to) } : { when };
  const K = range
    ? { place: "evcancel.was_range", city: "evcancel.was_range_city", online: "evcancel.was_range_online", date: "evcancel.was_range_date", desc: "evcancel.desc_range" }
    : { place: "evcancel.was", city: "evcancel.was_city", online: "evcancel.was_online", date: "evcancel.was_date", desc: "evcancel.desc" };
  const place = placeWords(ev);
  const online = ev.isOnline ? line(ev.platform ? t("committee.events.online_on", lang, { platform: ev.platform }) : t("committee.events.online", lang)) : "";
  const brief = place ? placeInBrief(ev) : online;
  const was = place ? t(cityAlone(place, ev.item?.extra) ? K.city : K.place, lang, { ...v, place }) : online ? t(K.online, lang, v) : t(K.date, lang, v);
  const named = (date) => t("evcancel.page_title", lang, { title, date });
  const pageTitle = named(eventDay(ev, lang));
  const headTitle = tabName(pageTitle, ev, lang, named);
  return {
    title: pageTitle,
    headTitle,
    titleTail: eventsTitleTail(headTitle, lang),
    description: clipDescription(brief ? t(K.desc, lang, { ...v, place: brief }) : `${t("evcancel.ics_prefix", lang)}. ${t(K.date, lang, v)}`),
    ogImage: null,
    was, when, place,
  };
}

/**
 * The schema.org Event of an event's own page (event-share-leaf.njk: `ev | cmEventPageLd(site, lang, pageAbs)`, its
 * one Event; a cancelled event's notice too, event-share-cancelled.njk) — of a list of events, those still to come that
 * have a place (not one "to be announced"), at most `max`. Each one says:
 *   - @id — its page's address and "#event" (since round 43): the page's WebPage node names it as its mainEntity
 *     (base.njk ldEvent), and mainEntityOfPage names that node — one thing, whichever block a reader takes first;
 *   - name, startDate / endDate (since round 35 the time in the site's zone with its offset, "2027-01-17T13:00:00-06:00"
 *     — localIso: the time the page shows, never a UTC time whose date is the next day's for an evening event —; an
 *     all-day event its days, "2027-03-19"; ev.startIso, the UTC time, stays for the calendar files, the pages' data
 *     and their scripts), eventStatus (EventScheduled; since round 37 EventCancelled for a cancelled event — its
 *     notice page's, event-share-cancelled.njk — which keeps every other value but `image`), url — the event's own
 *     page ("/events/<anchor>/"; `opt.url` gives it for that page itself), else — an anchor not fit for an address —
 *     its card (pageAbs#anchor);
 *   - eventAttendanceMode Offline, or Mixed for a hybrid event; location — its Place with a PostalAddress
 *     (eventPlace);
 *   - description — its summary as one plain line (≤ 300 characters); none for an event from Grapevine's or La
 *     Viña's own calendar (their words, not ours: their own page tells search engines about it);
 *   - image — its flyer (eventSharePicture, as its own page's link preview), else — only for the committee's own
 *     events — the committee's card in the page's language (an event's picture must show that event: Google's rule;
 *     the card names the committee, so it never stands for someone else's);
 *   - sameAs — its own page on another site (ownPageOf: neta65.org's event page, aalavina.org's …): never a flyer on
 *     Google Drive / Docs, a site's home page (the CityWide booth's link is CityWide's site, not the booth), our own,
 *     nor — since round 37 — a meeting's room (a `url:` that is its Zoom or Teams link, with its pwd= token);
 *   - organizer — who holds it, when we know, in this order: La Viña or Grapevine for their own events we share
 *     (ev.host); none for one from their calendars (not ours to say); since round 35 the committee or group a
 *     content/events file names (`organizer:` — "District 87 La Viña Committee", never a person — and its optional
 *     https `organizer_url:`, extra.organizer / extra.organizer_url: a district's La Viña workshop is the district's,
 *     as its own text says); the Area (config/site.yml area, area_website) for the Area's own events (eventTone
 *     "assembly": an assembly, an ACM, the Area's town hall, its GSR/DCM orientations); else the committee — by the
 *     "#committee" @id of the site's Organization, with the same name as there (base.njk: config/site.yml committee,
 *     English on every page — one @id, one name);
 *   - isAccessibleForFree only for the committee's own events (coming to one costs nothing; of the others' we do not
 *     know) — and since round 50 its offers too, for those only (the events whose page says "Cost: Free"): price 0,
 *     USD, InStock, its own page as url, from the day the site first listed it (validFrom: the data's first_seen) —
 *     Google: "If the event is available without payment … set the price to 0"; never for a cancelled one;
 *     inLanguage "es" only for an event held in Spanish (La Viña's own, a content/events file tagged la-vina, one from
 *     La Viña's calendar) — never the page's language; since round 50 an event's own page gives the language its
 *     Quick facts say (opt.held — event-list.js heldInSaid, eleventy/event-page-model.js): "both" → ["en", "es"] (the
 *     GSR/DCM orientations, "bilingual, with Spanish interpretation"), "en", "es", "" (not said: none);
 * opt: { url — the address every Event's url gets (an event's own page gives its own address); held — the language
 *   the page's Quick facts give (see inLanguage) }.
 */
export function eventLd(events, site, lang = "en", pageAbs = "", max = 30, opt = {}) {
  const s = site || {};
  const o = opt || {};
  const page = pageAbs || siteUrl(langPath("/events/", lang), s);
  const root = siteUrl("/", s);
  const tz = validZone(s.timezone);
  // (the committee's Organization once: the image and isAccessibleForFree below ask "organizer === committee")
  const committee = committeeOrg(s);
  const card = shareCard(s, lang).url;
  const out = [];
  for (const ev of events || []) {
    if (out.length >= max) break;
    if (!ev || ev.past || ev.later || ev.committee) continue;
    // held at a place with a real address (heldAt)
    const location = heldAt(ev, ev.location);
    if (!location) continue;
    // an event from Grapevine's or La Viña's own calendar (not one of theirs the committee shares: ev.host; not a
    // content/events file written for such a listing — its words are the committee's own, round 50)
    const outside = ev.group === "calendar" && !ev.host && ev.item?.category !== "manual";
    // who holds it (eventOrganizer, since round 37 its own function: an event's page says it in words too)
    const held = eventOrganizer(ev, s, lang);
    const organizer = isCommitteeOrganizer(held, s) ? committee : held;
    const spanish = heldInSpanish(ev);
    const picture = shareImage(eventSharePicture(ev), s);
    // (a timed event: the site's wall time with its offset; an unreadable one — never — its UTC time as before)
    const when = (ms, iso) => (ev.allDay ? iso : localIso(ms, tz) || iso);
    // (an anchor not fit for an address, an id written by hand: it has no page)
    const own = o.url || (EVENT_PAGE_ANCHOR.test(ev.anchor || "") ? siteUrl(eventPagePath(ev, lang), s) : "");
    const free = organizer === committee;
    // (the Offer's validFrom: the day the site first listed it — none for a series' date, which has no first_seen of
    // its own: never the build's moment, which would change the page's structured data at every build — its sitemap
    // date with it, eleventy/lastmod.js — for a "recommended" field)
    const listed = parseInstant(ev.dtstampSrc || "");
    const inLanguage = !Object.hasOwn(o, "held") ? (spanish ? "es" : "")
      : o.held === "both" ? ["en", "es"] : o.held === "en" || o.held === "es" ? o.held : "";
    out.push(compact({
      "@type": "Event",
      "@id": own ? own + "#event" : "",
      name: ev.title,
      // (since round 37 never its own meeting ID, code or link either, not even bare: withoutJoinValues)
      description: outside ? "" : plainLine(withoutJoinValues(ev.summary, [ev.meetingId, ev.online])),
      startDate: when(ev.startMs, ev.startIso),
      // (round 39: none for a timed event without an end in the data — never the hour the calendars assume after its
      // start, presented as its end; compact leaves it out)
      endDate: ev.allDay || ev.hasEnd !== false ? when(ev.endMs, ev.endIso) : "",
      // (since round 37) a cancelled event — only on its notice page: it is never among /events/' events — keeps
      // every value it had, as Google asks ("don't remove startDate or location"), with EventCancelled
      eventStatus: `https://schema.org/${ev.cancelled ? "EventCancelled" : "EventScheduled"}`,
      eventAttendanceMode: `https://schema.org/${ev.isOnline ? "Mixed" : "Offline"}EventAttendanceMode`,
      location,
      // (none for a cancelled event: its flyer advertises an event that will not take place)
      image: ev.cancelled ? "" : picture ? picture.url : free ? card : "",
      organizer,
      isAccessibleForFree: free ? true : null,
      offers: free && !ev.cancelled ? compact({ "@type": "Offer", price: 0, priceCurrency: "USD",
        availability: "https://schema.org/InStock", url: own || page + "#" + ev.anchor,
        validFrom: listed ? localIso(listed.getTime(), tz) : "" }) : null,
      inLanguage,
      sameAs: ownPageOf(ev, root),
      url: own || page + "#" + ev.anchor,
      mainEntityOfPage: own ? { "@id": own + "#webpage" } : "",
    }));
  }
  return out;
}

/* ------------------------------------------------------------------ */
/*  iCalendar (RFC 5545) writer                                        */
/* ------------------------------------------------------------------ */
// TEXT escaping (RFC 5545 §3.3.11)
export function icsEscape(s) {
  return String(s ?? "")
    .replace(/\r\n?/g, "\n")
    .replace(/\\/g, "\\\\")
    .replace(/;/g, "\\;")
    .replace(/,/g, "\\,")
    .replace(/\n/g, "\\n");
}

// Fold a content line to ≤ 75 octets per physical line, never splitting a
// UTF-8 character (RFC 5545 §3.1). Continuation lines start with one space.
export function icsFold(line) {
  const enc = new TextEncoder();
  if (enc.encode(line).length <= 75) return line;
  const parts = [];
  let cur = "", curBytes = 0, limit = 75;
  for (const ch of line) {
    const b = enc.encode(ch).length;
    if (curBytes + b > limit) {
      parts.push(cur);
      cur = "";
      curBytes = 0;
      limit = 74; // continuation lines begin with a space (1 octet)
    }
    cur += ch;
    curBytes += b;
  }
  if (cur) parts.push(cur);
  return parts.join("\r\n ");
}

/**
 * Build a complete VCALENDAR string.
 * @param {object[]} events  output of normalizeEvents()
 * @param {object}   o       { name, description, lang, url, now, categoryLabel, alarms, weekly }
 * alarms: true gives every event the site's one reminder (central-time.js icsAlarm: an hour before; 9 AM the day
 * before an all-day one) — the files a member adds once (a month's dates, /deadlines.ics). The big /events.ics
 * feeds leave it out: a subscriber would get over a hundred alarms.
 * weekly: the weekly open meetings (weeklyFeed — the /events.ics feeds, since round 36): one entry each that repeats
 * every week (RRULE) at the meeting's own clock time in its own zone (DTSTART;TZID=…), so every zone they use gets
 * its VTIMEZONE, written before every VEVENT (RFC 5545: one for each TZID; its rules are those of the build's year,
 * not of the series' first one, so a later change of a zone's rules reaches the feed). They come first, as on /events/; their
 * UID is the one of the meeting's own file (weeklyCalendar), and a UID the calendar already has is never written
 * twice (a dated event's are "ev-…": they never meet).
 */
export function buildIcs(events, o = {}) {
  const now = o.now || new Date();
  const stamp = utcStamp(now);
  // The same UID as before and a SEQUENCE that is higher in every newer file (central-time.js icsSequence: the
  // minutes since 2026 when it was made) — a calendar app takes a changed time or place instead of keeping the
  // old one (it ignores a version whose SEQUENCE is not higher than the one it has).
  const seq = icsSequence(now);
  const L = [];
  const push = (s) => L.push(icsFold(s));
  push("BEGIN:VCALENDAR");
  push("VERSION:2.0");
  push("PRODID:-//NETA 65 Grapevine La Vina Committee//Events " + String(o.lang || "en").toUpperCase() + "//EN");
  push("CALSCALE:GREGORIAN");
  push("METHOD:PUBLISH");
  push("NAME:" + icsEscape(o.name));
  push("X-WR-CALNAME:" + icsEscape(o.name));
  if (o.description) {
    push("DESCRIPTION:" + icsEscape(o.description));
    push("X-WR-CALDESC:" + icsEscape(o.description));
  }
  push("X-WR-TIMEZONE:" + TZ);
  if (o.url) push("URL:" + o.url);
  push("REFRESH-INTERVAL;VALUE=DURATION:PT12H");
  push("X-PUBLISHED-TTL:PT12H");
  const uidOf = (ev) => ev.uid + (o.lang && o.lang !== "en" ? "-" + o.lang : "") + "@neta65-gvlv";
  const uids = new Set(events.map(uidOf));
  const zones = new Map(), weekly = [];
  for (const w of o.weekly || []) {
    if (!w || !w.uid || !w.tz || !w.dtstart || !w.rrule || uids.has(w.uid)) continue;
    // the zone's rules of the build's year (or of the first meeting's, if that is later): the series' first date
    // stays put, but its zone follows the zone data the build has, so when a country changes its clock rules
    // (Mexico dropped daylight time in 2022) the next build's feed has the new ones
    if (!zones.has(w.tz)) zones.set(w.tz, vtimezone(w.tz, Math.max(Number(w.startMs) || 0, Number(now))));
    if (!zones.get(w.tz).length) continue; // (a zone without its rules: no entry that names it)
    uids.add(w.uid);
    weekly.push(w);
  }
  for (const [tz, lines] of zones) if (weekly.some((w) => w.tz === tz)) lines.forEach(push);
  for (const w of weekly) {
    push("BEGIN:VEVENT");
    push("UID:" + w.uid);
    push("DTSTAMP:" + stamp);
    push(`DTSTART;TZID=${w.tz}:${w.dtstart}`);
    push(`DTEND;TZID=${w.tz}:${w.dtend}`);
    push(w.rrule);
    push("TRANSP:OPAQUE");
    push("SUMMARY:" + icsEscape(w.title));
    if (w.description) push("DESCRIPTION:" + icsEscape(w.description));
    if (w.location) push("LOCATION:" + icsEscape(w.location));
    if (w.url) push("URL:" + w.url);
    push("CATEGORIES:" + icsEscape(o.categoryLabel ? o.categoryLabel(w) : w.group));
    push("STATUS:CONFIRMED");
    push("SEQUENCE:" + seq);
    if (o.alarms) icsAlarm(w.title, false).forEach(push);
    push("END:VEVENT");
  }
  for (const ev of events) {
    // A cancelled event (since round 37: content/events `cancelled: true`, shapeEvent ev.cancelled) keeps its UID,
    // times and place — a calendar that has it marks THAT entry cancelled (RFC 5545 STATUS:CANCELLED), and the higher
    // SEQUENCE makes it take the change —, and since not every app shows the status: "Cancelled: …" before its title
    // (ev.calTitle), free time (TRANSP:TRANSPARENT), no flyer attached and never a reminder, even in the files a member
    // adds once (alarms: the month's file) — a member who adds that month again gets it corrected.
    const off = ev.cancelled === true;
    push("BEGIN:VEVENT");
    push("UID:" + uidOf(ev));
    push("DTSTAMP:" + stamp);
    if (ev.allDay) {
      push("DTSTART;VALUE=DATE:" + ymdCompact(ev.startYmd));
      push("DTEND;VALUE=DATE:" + ymdCompact(ymdAddDays(ev.endYmd, 1)));
      push("TRANSP:TRANSPARENT");
    } else {
      push("DTSTART:" + utcStamp(new Date(ev.startMs)));
      push("DTEND:" + utcStamp(new Date(ev.endMs)));
      push(off ? "TRANSP:TRANSPARENT" : "TRANSP:OPAQUE");
    }
    push("SUMMARY:" + icsEscape(ev.calTitle || ev.title));
    if (ev.calDescription) push("DESCRIPTION:" + icsEscape(ev.calDescription));
    if (ev.calLocation) push("LOCATION:" + icsEscape(ev.calLocation));
    if (ev.detailsUrl) push("URL:" + ev.detailsUrl);
    if (!off && ev.flyer && ev.flyer.view) push("ATTACH:" + ev.flyer.view);
    push("CATEGORIES:" + icsEscape(o.categoryLabel ? o.categoryLabel(ev) : ev.group));
    // TENTATIVE: details not final yet (content/events `tentative: true`); CANCELLED: it will not take place; every
    // other event is CONFIRMED.
    push("STATUS:" + (off ? "CANCELLED" : ev.tentative ? "TENTATIVE" : "CONFIRMED"));
    push("SEQUENCE:" + seq);
    if (o.alarms && !off) icsAlarm(ev.title, ev.allDay).forEach(push);
    push("END:VEVENT");
  }
  // No event (no deadline open, a month with nothing in it, a build without data): RFC 5545 §3.6 wants at least one
  // component in a calendar — the site's zone (X-WR-TIMEZONE) as a VTIMEZONE, so a strict app or a subscriber's
  // next fetch still reads a valid, empty calendar. (A weekly open meeting is a component: its zone is there then.)
  if (!events.length && !weekly.length) vtimezone(TZ, Number(now)).forEach(push);
  push("END:VCALENDAR");
  return L.join("\r\n") + "\r\n";
}

/* ------------------------------------------------------------------ */
/*  Drive: documents & photos                                          */
/* ------------------------------------------------------------------ */
// The categories of the committee's Drive files (documentTabs: fixed order; a General Service Conference folder's files
// next, one tab per Conference — "gsc-77", round 46 —; unknown folders follow by name). Since round
// 41 no page lists them as tabs any more — the Portfolio (/portfolio/) and the Library (/library/) became ONE Documents
// page, /documents/ (src/pages/documents.njk), which files the same documents under the Library's document types
// (eleventy/filters/library.js libraryDocs) — but they still order the committee's PINNED flyers (the Documents
// list's pinned flyers and its hero card, "Flyers to share": docTeaser) and count /meetings/' notes.
export const DOC_TABS = [
  { key: "reports", icon: "file-bar-chart" },
  { key: "notes", icon: "notebook-pen" },
  { key: "slides", icon: "presentation" },
  { key: "workshops", icon: "pen-line" },
  { key: "flyers", icon: "megaphone" },
  { key: "forms", icon: "clipboard-list" },
];
const DOC_KINDS = new Set(["document", "slides", "form", "video_file", "photo"]);
const PHOTO_KINDS = new Set(["photo", "video_file"]);

/** A photo or video of an album on /photos/ (not a flyer or a slide that happens to be a picture).
 *  Also the monthly digest's rule for "photo albums" (community.js; send_digest.py is_album_media). */
export function isPhotoItem(it) {
  return PHOTO_KINDS.has(it.kind) && (it.category === "photos" || it.category === "other" || !it.category);
}
/** A committee Drive file the Documents page lists (/documents/ — since round 41 the Library and the Portfolio in
 *  one; eleventy/filters/library.js libraryDocs reads this rule, so the page lists exactly what the Portfolio did):
 *  a document, deck or Google Form in any folder but the photo albums and the bulletin, and a picture or video that
 *  sits in a documents folder (a flyer in "flyers", a picture in "reports" …) — never an album's (isPhotoItem). */
export function isDocItem(it) {
  if (!it || !DOC_KINDS.has(it.kind)) return false;
  if (it.category === "photos" || it.category === "announcements") return false;
  if (isPhotoItem(it)) return false;
  return true;
}

function fileType(it) {
  const mime = String(it.extra?.mime || "").toLowerCase();
  if (it.kind === "form" || mime.includes("google-apps.form")) return { key: "form", icon: "clipboard-list", tone: "vine" };
  if (it.kind === "slides" || /presentation|powerpoint/.test(mime)) return { key: "slides", icon: "presentation", tone: "grape" };
  if (it.kind === "video_file" || mime.startsWith("video/")) return { key: "video", icon: "file-video", tone: "grape" };
  if (it.kind === "photo" || mime.startsWith("image/")) return { key: "image", icon: "file-image", tone: "vine" };
  if (mime.includes("pdf") || it.extra?.is_pdf) return { key: "pdf", icon: "file-text", tone: "lv" };
  return { key: "doc", icon: "file-text", tone: "gv" };
}

function itemDate(it) {
  return it.date || null;
}
function sortKey(it) {
  const d = parseInstant(it.date) || parseInstant(it.first_seen);
  return d ? d.getTime() : 0;
}
const byNewest = (a, b) => sortKey(b) - sortKey(a) || String(a.title).localeCompare(String(b.title));

function panelOf(it) {
  const n = Number(it.extra?.panel) || 0;
  return { n, label: it.extra?.panel_label || (n ? `Panel ${n}` : "") };
}

function shapeDoc(it, lang) {
  const x = it.extra || {};
  const ft = fileType(it);
  const mime = String(x.mime || "");
  const googleNative = mime.startsWith("application/vnd.google-apps");
  const view = x.view_url || it.url || "";
  const preview = x.preview_url || drivePreviewUrl(view);
  // uc?export=download does not work for native Google Docs/Slides/Forms.
  const download = x.download_url && !(googleNative && /export=download/.test(x.download_url)) ? x.download_url : "";
  return {
    id: it.id,
    title: H.pickLang(it, "title", lang) || it.title || "",
    type: ft,
    date: itemDate(it),
    added: it.first_seen || null,
    panel: panelOf(it),
    view, preview: ft.key === "form" ? "" : preview, download: ft.key === "form" ? "" : download,
    thumb: x.thumb_url || it.image || "",
    isNew: !!it.is_new,
    item: it,
  };
}

/* The texts a Drive file is found by (driveMatch, the Documents page's pinned flyers): its title as uploaded, its English
   and Spanish titles (a translation the sync stored: data/translations/overrides.yml → i18n.title) and its file name
   ("Grapevine Meeting - flyer.png"). */
function driveTexts(it) {
  return [it?.title, it?.i18n?.title?.en, it?.i18n?.title?.es, it?.extra?.name].filter(Boolean).map(String);
}

/* config/site.yml drive.pinned_flyers → the patterns the site can read, in their order (capitals ignored). One
   pattern written without "- " counts too; an empty line, a value that is not text, or a pattern that is not one
   the site can read ("(" alone) is skipped — silently: the setting only orders what a page shows, so the build
   never warns about it (a warning would fail the strict build of the Code check). */
function pinPatterns(pins) {
  const out = [];
  for (const p of [].concat(pins ?? [])) {
    if (typeof p !== "string" && typeof p !== "number") continue;
    const src = String(p).trim();
    if (!src) continue;
    try { out.push(new RegExp(src, "i")); } catch { /* not a pattern: skipped */ }
  }
  return out;
}

/* Documents (shaped, newest first) → { pinned, rest }: for each pattern in its order, the newest document it finds
   that an earlier pattern did not take (one file found by two patterns shows once; a pattern that finds nothing
   leaves no gap), then the others, still newest first. */
function pinFirst(docs, patterns) {
  const pinned = [];
  const taken = new Set();
  for (const re of patterns) {
    const d = docs.find((x) => !taken.has(x) && driveTexts(x.item).some((s) => re.test(s)));
    if (d) { pinned.push(d); taken.add(d); }
  }
  return { pinned, rest: docs.filter((x) => !taken.has(x)) };
}

/**
 * Documents grouped into category tabs (+ panels inside each tab), each tab newest first — except the flyers tab's
 * pinned flyers, which come first (round 30): `pins` = config/site.yml drive.pinned_flyers (patterns, capitals
 * ignored, matched against each flyer's title, its English and Spanish titles and its file name — pinFirst), in
 * that order, each marked `pinned: true` (the Documents page's "Pinned" badge: library.js libraryDocs reads them);
 * with several panels, first within their panel's group. Without pins every tab is newest first (/meetings/' notes
 * tab calls it so).
 * Returns { tabs: [{key, label, icon, count, groups: [{panel, label, items}]}], total, multiPanel }
 */
export function documentTabs(items, lang = "en", pins = []) {
  const patterns = pinPatterns(pins);
  const docs = (items || []).filter((it) => it && it.status !== "gone" && it.source === "drive" && isDocItem(it));
  const tabs = new Map(DOC_TABS.map((d) => [d.key, { key: d.key, icon: d.icon, label: t(`committee.docs.cat.${d.key}`, lang), desc: t(`committee.docs.cat.${d.key}_desc`, lang), builtin: true, items: [] }]));
  for (const it of docs) {
    let key = it.category;
    if (!tabs.has(key) || !tabs.get(key).builtin) {
      if (it.kind === "form") key = "forms";
      else if (gscType(it)) {
        // (round 46) a General Service Conference folder's file: its Conference's tab, the Documents page's type
        // ("gsc-77", "77th General Service Conference") — never "folder-77gsc" named "77gsc"
        key = gscType(it);
        if (!tabs.has(key)) tabs.set(key, { key, icon: "landmark", label: gscWords(t, key, lang).label, desc: "", builtin: false, conf: true, items: [] });
      } else {
        const folder = (it.extra?.path && it.extra.path[0]) || t("committee.docs.cat.other", lang);
        key = "folder-" + slugify(folder, 40);
        if (!tabs.has(key)) tabs.set(key, { key, icon: "folder", label: folder, desc: "", builtin: false, items: [] });
      }
    }
    tabs.get(key).items.push(shapeDoc(it, lang));
  }
  const panels = new Set();
  for (const tab of tabs.values()) {
    tab.items.sort((a, b) => byNewest(a.item, b.item));
    if (tab.key === "flyers" && patterns.length) {
      const { pinned, rest } = pinFirst(tab.items, patterns);
      for (const d of pinned) d.pinned = true;
      tab.items = [...pinned, ...rest];
    }
    tab.count = tab.items.length;
    const g = new Map();
    for (const d of tab.items) {
      panels.add(d.panel.n);
      if (!g.has(d.panel.n)) g.set(d.panel.n, { panel: d.panel.n, label: d.panel.label || t("committee.docs.no_panel", lang), items: [] });
      g.get(d.panel.n).items.push(d);
    }
    tab.groups = [...g.values()].sort((a, b) => b.panel - a.panel);
  }
  const list = [...tabs.values()];
  // Built-in tabs keep their order; the General Service Conferences' follow (the newest first), then the extra folder
  // tabs alphabetically.
  const builtin = list.filter((x) => x.builtin);
  const conf = list.filter((x) => x.conf).sort((a, b) => gscRank(a.key) - gscRank(b.key));
  const extra = list.filter((x) => !x.builtin && !x.conf).sort((a, b) => a.label.localeCompare(b.label));
  const panelLabels = [...new Set(docs.map((it) => panelOf(it).label).filter(Boolean))];
  return { tabs: [...builtin, ...conf, ...extra], total: docs.length, multiPanel: panels.size > 1, panels: panelLabels };
}

/**
 * A committee Drive file shown on the page it is about (the Documents page stays its home): the newest
 * Drive item whose title (as uploaded or translated) or file name matches `pattern` (a regular
 * expression, case-insensitive), optionally only in one Drive `category` ("flyers", "workshops" …).
 * n = 0 (default): that item, or null — then the page shows nothing. n > 0: up to n items, newest first.
 *   {% set f = db.drive.items | driveMatch("editorial calendar|calendario editorial") %}
 */
export function driveMatch(items, pattern, category = "", n = 0) {
  let re;
  try { re = new RegExp(String(pattern || ""), "i"); } catch { return n > 0 ? [] : null; }
  if (!pattern) return n > 0 ? [] : null;
  const list = (items || [])
    .filter((it) => it && it.source === "drive" && it.status !== "gone" && (!category || it.category === category)
      && driveTexts(it).some((s) => re.test(s)))
    .sort(byNewest);
  return n > 0 ? list.slice(0, n) : list[0] || null;
}

/**
 * The Documents hero's right-hand card (/documents/: the shared hero aside; until round 41 the Portfolio's, /portfolio/)
 * — never the list's first category, which started right below the Portfolio's hero (opts.every, the Documents page:
 * any category — its list below starts with the newest files of every kind, so the first category may be the card's):
 *   "flyers"  the flyers tab, when it has files and is not that first one: "Flyers to share". With `pins`
 *             (config/site.yml drive.pinned_flyers — patterns, in their order) the committee's pinned flyers first,
 *             in that order (each the newest flyer its pattern finds that an earlier one did not: pinFirst), then the
 *             newest others — max(2, min(4, the number of patterns)) files in all, so 4 patterns show 4 and a
 *             pattern that finds nothing (the file renamed or deleted) leaves its place to the newest other flyer.
 *             A pattern the site cannot read is skipped (it counts for nothing). No pins: the 2 newest flyers.
 *   "latest"  else the file added last (first seen, else its own date) in any other category — pins play no part;
 *   null      nothing else to show.
 * Silent (no build warning): the setting only orders what the card shows.
 *   → { kind, tab, docs, pinned (how many of docs are pinned ones) }
 *   {% set teaser = dt | cmDocTeaser(site.drive.pinned_flyers) %}
 */
export function docTeaser(dt, pins = [], opts = {}) {
  const tabs = ((dt && dt.tabs) || []).filter((tb) => tb.count);
  const rest = opts && opts.every ? tabs : tabs.slice(1);
  const flyers = rest.find((tb) => tb.key === "flyers");
  if (flyers) {
    // newest first whatever order the tab came in (documentTabs puts the pinned ones first itself)
    const newest = [...(flyers.items || [])].sort((a, b) => byNewest(a.item || {}, b.item || {}));
    const patterns = pinPatterns(pins);
    if (!patterns.length) return { kind: "flyers", tab: flyers, docs: newest.slice(0, 2), pinned: 0 };
    const limit = Math.max(2, Math.min(4, patterns.length));
    const { pinned, rest: others } = pinFirst(newest, patterns);
    return { kind: "flyers", tab: flyers, docs: [...pinned, ...others].slice(0, limit), pinned: Math.min(pinned.length, limit) };
  }
  let best = null;
  for (const tab of rest) {
    for (const d of tab.items || []) {
      const k = (parseInstant(d.added) || parseInstant(d.date))?.getTime() || 0;
      if (!best || k > best.k) best = { k, doc: d, tab };
    }
  }
  return best ? { kind: "latest", tab: best.tab, docs: [best.doc], pinned: 0 } : null;
}

/* Which album a photo belongs to, and the album's anchors on /photos/. Shared by photoAlbums (the
   /photos/ page) and the monthly digest (community.js: one "Photos: <album>" row per album and month,
   linking to "/photos/#<slug>"), so a digest link always lands on its album. */
const albumFolder = (it) => { const x = it.extra || {}; return x.album || (it.category === "other" && x.path && x.path[0]) || null; };

/** The album of a photo: "f:<Drive sub-folder>" (extra.album; for a loose file in "other", its first
 *  folder), else "p:<panel number>" (the panel's own album). send_digest.py album_key copies it. */
export function photoAlbumKey(it) {
  const folder = albumFolder(it);
  return folder ? `f:${folder}` : `p:${(it.extra && it.extra.panel) || 0}`;
}

/* Each album's anchors, in the order its first photo appears in the list: `slug` ("album-<folder or
   panel>", "-2", "-3" … when two albums would share it) and `alias` (the slug build_data.py gives a What's
   New photo group, extra.album_slug — dropped when another album already has it). */
function albumAnchors(photos) {
  const firsts = new Map();
  for (const it of photos) { const k = photoAlbumKey(it); if (!firsts.has(k)) firsts.set(k, it); }
  const out = new Map();
  const taken = new Set();
  for (const [k, it] of firsts) {
    const x = it.extra || {};
    const pl = x.panel_label || (x.panel ? `Panel ${x.panel}` : "");
    const base = "album-" + slugify(albumFolder(it) || pl || "photos", 50);
    let slug = base, i = 2;
    while (taken.has(slug)) slug = `${base}-${i++}`;
    taken.add(slug);
    let alias = itemAnchor(slugify(x.album || (x.path || []).join(" / "), 80), "");
    if (alias && taken.has(alias)) alias = "";
    else if (alias) taken.add(alias);
    out.set(k, { slug, alias });
  }
  return out;
}

/* The language a Drive folder's name is written in (photoAlbums' titleLang). The sync's own words tell first: a
   picture whose album has two different names (a translation, or overrides.yml's hand-written words — build_data.py
   I18n.name_pair) keeps the folder's name, as written, in the folder's language. Else the language most of the
   album's pictures are named in (their `lang`; since round 39 the sync itself reads the folder's name alone, "en"
   when it can't tell, and an overrides.yml entry says the name's language: build_data name_fields / name_pair);
   else `fallback` (the page's). */
function folderLang(folder, items, fallback) {
  const f = foldText(folder);
  for (const it of items) {
    const al = it.i18n?.album;
    if (!al || foldText(al.en) === foldText(al.es)) continue;
    const hit = ["en", "es"].filter((l) => foldText(al[l]) === f);
    if (hit.length === 1) return hit[0];
  }
  const n = { en: 0, es: 0 };
  for (const it of items) if (it.lang === "en" || it.lang === "es") n[it.lang]++;
  return n.en === n.es ? fallback : n.en > n.es ? "en" : "es";
}

const albumPhotos = (items) => (items || []).filter((it) => it && it.status !== "gone" && it.source === "drive" && isPhotoItem(it));

/** Every album's /photos/ anchor: Map(photoAlbumKey → "album-…"), exactly the ids photoAlbums gives. */
export function photoAlbumSlugs(items) {
  return new Map([...albumAnchors(albumPhotos(items))].map(([k, a]) => [k, a.slug]));
}

/* ---------- The magazine covers on /photos/ (#covers) ----------
   The committee keeps the front covers of Grapevine and La Viña on its Drive, one folder per magazine and year
   (photos/AAGrapevine_covers/2026/GV_2026-11_November.jpg, photos/AALavina_covers/2026/LaVina_2026-06_Noviembre-
   Diciembre.jpg — README, how-to/photos-slides-reports.md). The Drive sync (scripts/sync/drive.py) marks each with
   extra.cover = { pub: "gv" | "lv", year, month (Grapevine) | issue (La Viña's bimonthly number, 1–6), months, key:
   "YYYY-MM" of the issue's first month — "" when the file name gives none } and files it in the album "Grapevine
   covers <year>" / "La Viña covers <year>" (extra.album; docs/DATA_SCHEMA.md). Here, the page's side:
     · photoAlbums groups the covers by magazine and year (extra.cover — never by Drive's folder names), one album
       each with `covers` = { pub, year, id: "covers-gv-2026" (the album's anchor), heading: "Grapevine · 2026",
       name: "Grapevine" }, after the committee's own albums: the newest year first, Grapevine before La Viña in
       a year, a cover without a year last. Its covers run newest issue first and each carries its issue's name
       (coverIssueLabel), its alt text and the lightbox's lines with the publisher's credit.
     · coverShelf is what photos.njk's covers section and its filter need: the two collections (the album index's
       "Grapevine covers · 131 covers · 2015–2026" cards), the years, the counts.
     · library.js gives the site search one entry per cover album (its words: every issue's name in English and
       Spanish), linking to /photos/?mag=gv&year=2019#covers-gv-2019.
   In the browser, committee.js cmCovers filters the albums by magazine, decade, year and month (?mag=&decade=&year=
   &month=, #covers-gv …): coverShelf gives its decades and months, photoAlbums each cover's `months`.
   A cover album keeps its generic anchors too (albumAnchors' "album-grapevine-covers-2026" and What's New's
   "grapevine-covers-2026", the twin of build_data.album_slug), so any link made the usual way still lands. */
export const COVER_PUBS = ["gv", "lv"];          // Grapevine before La Viña (the filter's order, a year's order)
const COVER_NAME = { gv: "Grapevine", lv: "La Viña" };

/** A Drive photo's magazine cover — { pub, year (a number, or null), key ("YYYY-MM" of the issue's first month,
 *  or ""), months (the months its issue covers: Grapevine's one, La Viña's two — [] without an issue) } — or null
 *  when it is not one (extra.cover missing or not Grapevine's / La Viña's). */
export function coverOf(it) {
  const c = it && it.extra && it.extra.cover;
  if (!c || typeof c !== "object" || !COVER_NAME[c.pub] || !isPhotoItem(it)) return null;
  const key = /^\d{4}-(0[1-9]|1[0-2])$/.test(String(c.key || "")) ? String(c.key) : "";
  const y = Number(c.year);
  const year = Number.isInteger(y) && y >= 1900 && y <= 2999 ? y : key ? Number(key.slice(0, 4)) : null;
  // the months of its issue (the pipeline's `months`; else the key's month alone) — none without an issue key
  const listed = Array.isArray(c.months) ? [...new Set(c.months.map(Number).filter((m) => Number.isInteger(m) && m >= 1 && m <= 12))] : [];
  const months = !key ? [] : listed.length ? listed.sort((a, b) => a - b) : [Number(key.slice(5))];
  return { pub: c.pub, year, key, months };
}

/** The decade a cover year is in: 1966 → 1960 (null without a year). */
export const coverDecade = (year) => (Number.isInteger(year) ? Math.floor(year / 10) * 10 : null);

/** A cover's issue, as /read/ names that magazine's issues: La Viña's bimonthly issue by the site's one name for it
 *  (read.js issueName: "November–December 2026" / "Noviembre–Diciembre 2026"); Grapevine's month as /read/ shows a
 *  Grapevine issue — the pipeline's rule-written label (build_data.issue_label): "November 2026" / "Noviembre 2026"
 *  (Intl's Spanish "noviembre de 2026" without the "de"). "" without an issue key. */
export function coverIssueLabel(c, lang = "en") {
  if (!c || !c.key) return "";
  if (c.pub === "lv") return issueName(c.key, "lv", lang);
  const s = issueName(c.key, "gv", lang);
  return lang === "es" ? s.replace(/\s+de\s+(\d{4})$/, " $1") : s;
}

/** A Drive picture's address at another width: the "=w600" a thumbnail (lh3.googleusercontent.com/d/<id>=w600)
 *  ends with becomes "=w<width>" — the same picture, the same shape, fewer bytes for a small tile (the covers' grid:
 *  =w400; the collection cards' mosaic: =w300; the lightbox keeps image_url's =w1600). An address without that
 *  ending is returned as it is. */
export function driveImageWidth(url, width) {
  const s = String(url || "");
  const w = Math.round(Number(width));
  return w > 0 && /=w\d+$/.test(s) ? s.replace(/=w\d+$/, `=w${w}`) : s;
}

/** (since round 50, audit uiux-12) The Read page's covers from the committee's Drive covers album, for the earlier
 *  issues whose page at the magazine gave no cover (Grapevine's June–September 2026, La Viña's July–August 2026 showed
 *  only a coloured bar): the /photos/ covers — a picture whose extra.cover is { pub, key } (scripts/sync's cover
 *  pickup), not gone, with an https address —, as Google's small picture of it (…=w120: a row shows it 36 px wide),
 *  the first such picture of an issue → { "<pub>:<key>": its address }. ONE rule for both places that show them,
 *  through the filter cmDriveCovers: the rows /read/ holds itself (src/pages/read.njk) and the older ones "Load older
 *  issues" adds (src/pages/read-archive.11ty.js, their `c`). */
const READ_DRIVE_COVER_W = 120;
export function driveCovers(drive) {
  const out = {};
  for (const it of drive && Array.isArray(drive.items) ? drive.items : []) {
    const x = (it && it.extra) || {};
    const c = x.cover;
    const src = String(x.thumb_url || (it && it.image) || "");
    if (!c || !c.pub || !c.key || it.status === "gone" || !src.startsWith("https://")) continue;
    const k = `${c.pub}:${c.key}`;
    if (!Object.hasOwn(out, k)) out[k] = driveImageWidth(src, READ_DRIVE_COVER_W);
  }
  return out;
}
const COVER_TILE_W = 400, COVER_SHELF_W = 300;
// the years /photos/ shows at first with no filter on (both magazines' blocks of each; coverShelf `earlier`)
const COVERS_FIRST_YEARS = 2;

/* The anchor of a cover album: "covers-gv-2026" ("covers-gv-undated" for covers without a year) */
const coverAlbumId = (pub, year) => `covers-${pub}-${year || "undated"}`;
// An id of the covers section (#covers, #covers-gv, #covers-lv-2026 …): never an event album's alias
const COVER_ID = /^covers(?:-|$)/;

/**
 * Photo albums: one per Drive sub-folder (extra.album), else per folder/panel; the magazine covers one per
 * magazine and year (extra.cover — see "The magazine covers on /photos/" above).
 * Returns [{key, slug, alias, title, titleLang (the language `title` is in: the page's, or the folder's for the
 * folder's own name), count, photos, videos, cover:[…], newest, oldest, panelLabel, items:[…],
 * covers (cover albums only: { pub, year, id, heading, name }), anchors (cover albums: their generic ids)}] —
 * the committee's own albums newest first, then the cover albums (newest year first, Grapevine first).
 */
/** (round 50, a11y-8) A Drive folder's name written as one hyphenated word — "International-Equivalent" — as people
 *  read it: "International Equivalent" — the headings of its album and of its card on /photos/ (photos.njk
 *  cmHumanFolder; the album's title stays the folder's name everywhere else: the search, the booth, the anchors). Only
 *  words joined by hyphens, each with a letter in it: a date ("2026-11-14"), "Covers-2026" or a name with spaces stays
 *  as written. */
export function humanFolder(name) {
  const s = String(name ?? "").trim();
  if (!/^[\p{L}\p{N}]+(?:-[\p{L}\p{N}]+)+$/u.test(s)) return s;
  const parts = s.split("-");
  return parts.every((w) => /\p{L}/u.test(w)) ? parts.join(" ") : s;
}

export function photoAlbums(items, lang = "en") {
  const photos = albumPhotos(items);
  const anchors = albumAnchors(photos);
  // the Drive albums the committee's own photos are in: a cover never takes one of their anchors (a cover
  // without its extra.album would otherwise bring the panel album's "#photos" along)
  const ownKeys = new Set(photos.filter((it) => !coverOf(it)).map(photoAlbumKey));
  const albums = new Map();
  for (const it of photos) {
    const x = it.extra || {};
    const folder = albumFolder(it);
    const pl = x.panel_label || (x.panel ? `Panel ${x.panel}` : "");
    const cv = coverOf(it);
    // a cover goes to its magazine's album of its year, whatever its Drive folder is called
    const key = cv ? `c:${cv.pub}:${cv.year || ""}` : photoAlbumKey(it);
    // (round 39) a machine translation of the committee's own names — a Drive folder's ("International-Equivallent")
    // or a photo's file name ("Colombia AA-El-Mesage 1992-06") — is never shown: the original words instead. The sync
    // no longer asks for one (build_data.py name_fields: overrides.yml's hand-written words, else the original);
    // this keeps data written before that honest too. A cover's names are written by rule (machine []).
    const mt = !cv && Array.isArray(it.machine) && it.machine.includes(lang);
    if (!albums.has(key)) {
      const albumI18n = mt ? "" : it.i18n?.album?.[lang];
      const name = cv ? COVER_NAME[cv.pub] : "";
      albums.set(key, {
        key,
        // the folder's own name shown ("2026 Displays" on /es/: no translation of it, or one the guard above leaves
        // out) — its language is the folder's (folderLang, below); a name for this language (overrides.yml's
        // "Archivo histórico", a cover's, "Panel 77 photos") is the page's
        _ownName: !cv && !!folder && (!albumI18n || albumI18n === it.i18n?.album?.[lang === "es" ? "en" : "es"]),
        // alias: the slug build_data.py gives a What's New photo group (extra.album_slug), so
        // "/photos/#<album_slug>" lands on this album too (albumAnchors). Not on a cover album: those are
        // in its `anchors` (below), and the covers section's own ids (#covers …) are never an alias.
        alias: cv ? "" : anchors.get(key).alias,
        slug: cv ? coverAlbumId(cv.pub, cv.year) : anchors.get(key).slug,
        // a cover album's name is written here (never the Drive folder's, never machine-translated):
        // "Grapevine covers 2026" / "Portadas de Grapevine 2026"
        title: cv
          ? (cv.year ? t("committee.photos.covers_album", lang, { mag: name, year: cv.year }) : t("committee.photos.covers_collection", lang, { mag: name }))
          : albumI18n || folder || (pl ? t("committee.photos.panel_album", lang, { panel: pl }) : t("committee.photos.untitled_album", lang)),
        panelLabel: pl,
        covers: cv ? {
          pub: cv.pub, year: cv.year, id: coverAlbumId(cv.pub, cv.year), name,
          heading: cv.year ? `${name} · ${cv.year}` : t("committee.photos.covers_collection", lang, { mag: name }),
        } : null,
        anchors: [],
        items: [],
      });
    }
    const a = albums.get(key);
    // a cover album's generic ids: albumAnchors' slug and alias of each Drive album its covers came from
    // ("album-grapevine-covers-2026", "grapevine-covers-2026"), so a link made the usual way lands on it
    const gk = cv && photoAlbumKey(it);
    if (gk && gk.startsWith("f:") && !ownKeys.has(gk)) {
      const g = anchors.get(gk);
      for (const id of [g && g.slug, g && g.alias]) if (id && id !== a.slug && !COVER_ID.test(id) && !a.anchors.includes(id)) a.anchors.push(id);
    }
    const isVideo = it.kind === "video_file" || x.is_video;
    const fid = x.file_id || driveFileId(it.url);
    const thumb = x.thumb_url || it.image || (fid ? `https://lh3.googleusercontent.com/d/${fid}=w600` : "");
    const title = (mt ? "" : H.pickLang(it, "title", lang)) || it.title || "";
    const p = {
      id: it.id,
      title,
      // the language of the words shown: the file's own name keeps its language ("Panel 75 Displays" on /es/: en)
      titleLang: title === it.title && (it.lang === "en" || it.lang === "es") ? it.lang : lang,
      date: it.date || null,
      thumb,
      full: isVideo ? (x.preview_url || drivePreviewUrl(it.url)) : (x.image_url || (fid ? `https://lh3.googleusercontent.com/d/${fid}=w1600` : thumb)),
      view: x.view_url || it.url,
      isVideo: !!isVideo,
      isNew: !!it.is_new,
      item: it,
    };
    if (cv) {
      // "November 2026" (the tile's caption), "Grapevine cover, November 2026" (alt), the lightbox's
      // "Grapevine — November 2026" and "Grapevine · 2026 · © The AA Grapevine, Inc."; a file whose name
      // gives no issue: its own title
      const name = a.covers.name, issue = coverIssueLabel(cv, lang) || title;
      Object.assign(p, {
        cover: cv, label: issue,
        // the months its issue covers, for the filter's Month (photos.njk data-months: "4", La Viña's "3 4")
        months: cv.months.join(" "),
        // the grid's tile (158–200 CSS px wide): the 400-px picture (driveImageWidth)
        tile: driveImageWidth(thumb, COVER_TILE_W),
        alt: t("committee.photos.cover_alt", lang, { mag: name, issue }),
        lbTitle: `${name} — ${issue}`,
        lbDesc: [name, cv.year, t("committee.photos.cover_credit", lang)].filter(Boolean).join(" · "),
      });
    }
    a.items.push(p);
  }
  const out = [...albums.values()];
  for (const a of out) {
    // covers: the newest issue first (a file without an issue last), then by title
    a.items.sort(a.covers
      ? (p, q) => (q.cover.key > p.cover.key) - (q.cover.key < p.cover.key) || String(p.title).localeCompare(String(q.title))
      : (p, q) => byNewest(p.item, q.item));
    a.count = a.items.length;
    a.videos = a.items.filter((p) => p.isVideo).length;
    a.photos = a.count - a.videos;
    a.cover = a.items.filter((p) => p.thumb).slice(0, 3);
    const times = a.items.map((p) => parseInstant(p.date)).filter(Boolean).map((d) => d.getTime());
    a.newest = times.length ? new Date(Math.max(...times)).toISOString() : null;
    a.oldest = times.length ? new Date(Math.min(...times)).toISOString() : null;
    a.sortMs = times.length ? Math.max(...times) : Math.max(0, ...a.items.map((p) => sortKey(p.item)));
    a.hasNew = a.items.some((p) => p.isNew);
    // the language of the album's name as shown: lang="" on its headings (photos.njk) and its search entry when it is
    // not the page's — the committee's English folder name on /es/ is read with an English voice
    a.titleLang = a._ownName ? folderLang(a.key.slice(2), a.items.map((p) => p.item), lang) : lang;
    delete a._ownName;
    // an event album named "Covers …" never takes an id of the covers section
    if (!a.covers && a.alias && COVER_ID.test(a.alias)) a.alias = "";
  }
  const byYear = (a, b) => (b.covers.year || 0) - (a.covers.year || 0) || COVER_PUBS.indexOf(a.covers.pub) - COVER_PUBS.indexOf(b.covers.pub);
  return [
    ...out.filter((a) => !a.covers).sort((a, b) => b.sortMs - a.sortMs || a.title.localeCompare(b.title)),
    ...out.filter((a) => a.covers).sort(byYear),
  ];
}

/**
 * What the covers section of /photos/ needs, from photoAlbums' list: { albums (the cover albums, in its order; each
 * album's covers.first: the magazine's first block, which carries #covers-gv / #covers-lv),
 * mags: [{ pub, name, id: "covers-gv", title: "Grapevine covers", count, range: "2015–2026", cover: [3 newest — their
 * thumb at =w300], hasNew }] (a magazine without covers left out), years: [{ year, count, gv, lv }] (newest first),
 * decades: [{ decade: 1960, label: "1960s" / "Años 1960", count, gv, lv }] (newest first), months: [{ month: 1–12,
 * name: "January" / "Enero", count, gv, lv }] (a month no issue covers left out; La Viña's issue counts in both of
 * its months), total, earlier: the years the page folds away at first ({ from, to, n } — cmCovers: every year but the 2 newest;
 * null when there are no more) }.
 *   {% set covers = albums | cmCovers(lang) %}
 */
export function coverShelf(albums, lang = "en") {
  const list = (albums || []).filter((a) => a && a.covers);
  // the magazine's anchor (#covers-gv) goes on its first (newest) block: `first`
  const seen = new Set();
  for (const a of list) { a.covers.first = !seen.has(a.covers.pub); seen.add(a.covers.pub); }
  const mags = COVER_PUBS.map((pub) => {
    const own = list.filter((a) => a.covers.pub === pub);
    const items = own.flatMap((a) => a.items);
    const years = own.map((a) => a.covers.year).filter(Boolean);
    const first = years.length ? Math.min(...years) : null, last = years.length ? Math.max(...years) : null;
    return {
      pub, name: COVER_NAME[pub], id: `covers-${pub}`,
      title: t("committee.photos.covers_collection", lang, { mag: COVER_NAME[pub] }),
      count: items.length,
      range: first === null ? "" : first === last ? String(first) : `${first}–${last}`,
      // the card's mosaic (3 covers of ~90–110 CSS px, near the top of the page: loaded at once): the 300-px pictures
      cover: items.filter((p) => p.thumb).slice(0, 3).map((p) => ({ ...p, thumb: driveImageWidth(p.thumb, COVER_SHELF_W) })),
      hasNew: items.some((p) => p.isNew),
    };
  }).filter((m) => m.count);
  const years = new Map();
  for (const a of list) {
    if (!a.covers.year) continue;
    if (!years.has(a.covers.year)) years.set(a.covers.year, { year: a.covers.year, count: 0, gv: 0, lv: 0 });
    const y = years.get(a.covers.year);
    y.count += a.count;
    y[a.covers.pub] += a.count;
  }
  const byYear = [...years.values()].sort((a, b) => b.year - a.year);
  // the filter's Decade chips ("1960s" / "Años 1960"), newest first, and its Month list (January … December: the
  // covers of an issue that covers that month — La Viña's two months each), with the counts the page starts with
  const decades = new Map();
  for (const y of byYear) {
    const d = coverDecade(y.year);
    if (!decades.has(d)) decades.set(d, { decade: d, label: t("committee.photos.decade", lang, { d }), count: 0, gv: 0, lv: 0 });
    const x = decades.get(d);
    for (const k of ["count", "gv", "lv"]) x[k] += y[k];
  }
  const months = Array.from({ length: 12 }, (_, i) => ({
    month: i + 1,
    name: coverIssueLabel({ pub: "gv", key: `2000-${String(i + 1).padStart(2, "0")}` }, lang).replace(/\s*\d{4}$/, ""),
    count: 0, gv: 0, lv: 0,
  }));
  for (const a of list) for (const p of a.items) for (const m of (p.cover && p.cover.months) || []) { months[m - 1].count++; months[m - 1][a.covers.pub]++; }
  // With no filter on, the page shows the 2 newest years at first (both magazines' blocks) and folds the others
  // away behind "Show earlier years (2015–2024)" (committee.js cmCovers): covers.early on those blocks — the covers
  // without a year (last) with them, when there are earlier years at all
  const recent = new Set(byYear.slice(0, COVERS_FIRST_YEARS).map((y) => y.year));
  const older = byYear.slice(COVERS_FIRST_YEARS).map((y) => y.year);
  for (const a of list) a.covers.early = a.covers.year ? !recent.has(a.covers.year) : older.length > 0;
  return {
    albums: list, mags,
    years: byYear,
    decades: [...decades.values()],
    months: months.filter((m) => m.count),
    total: list.reduce((s, a) => s + a.count, 0),
    earlier: older.length ? { from: Math.min(...older), to: Math.max(...older), n: list.filter((a) => a.covers.early).reduce((s, a) => s + a.count, 0) } : null,
  };
}

/* ------------------------------------------------------------------ */
/*  Bulletin (/bulletin/ — the data and these names say "announcement") */
/* ------------------------------------------------------------------ */
// `now` (default: the build's clock) decides which posts are over (`expires` before its Central day);
// the monthly toolkit passes its own clock (MONTHLY_NOW) — monthly.js monthNow.
export function announcementList(items, now = new Date()) {
  const today = chicagoYmd(now);
  return (items || [])
    .filter((it) => it && it.status !== "gone")
    .filter((it) => {
      const exp = it.extra?.expires;
      return !exp || String(exp).slice(0, 10) >= today;
    })
    .map((it) => ({
      ...it,
      // Data links point to "/bulletin/#<slug>" (content/bulletin/<slug>.md)
      _anchor: itemAnchor(it.extra?.slug, "ann-" + slugify(String(it.id).replace(/^ann:/, ""), 70)),
      _pinned: !!it.extra?.pinned,
    }))
    .sort((a, b) => (b._pinned - a._pinned) || sortKey(b) - sortKey(a));
}

/* ------------------------------------------------------------------ */
/*  The Bulletin's two lists of e-mails: the committee's own           */
/*  (/bulletin/#committee-emails, round 64) and, under it, the Area's  */
/*  (/bulletin/#area-emails, round 46)                                 */
/* ------------------------------------------------------------------ */
// How many each section lists before "Show all" when its `show` in config/site.yml (sources.group_emails /
// sources.area_emails) is missing or not a number of 1 or more.
export const EMAILS_SHOW = 10;

/** One list's e-mails as its section shows them: { list (the newest `show`), more (the rest, behind the native "Show
 *  all N"), total }, in the data's order (build_data: newest first). Each: { id, title (the sender's own words, never
 *  translated), url, date ("YYYY-MM-DD" or null), isNew }. An e-mail without a link or a subject is left out (db.js has
 *  already checked every link: safeUrl). */
function emailList(data, cfg) {
  const n = Number.parseInt(cfg && cfg.show, 10);
  const show = Number.isFinite(n) && n >= 1 ? n : EMAILS_SHOW;
  const all = (EMPTY ? [] : (data && Array.isArray(data.items) ? data.items : []))
    .filter((it) => it && typeof it.url === "string" && it.url && String(it.title || "").trim())
    .map((it) => ({ id: it.id, title: String(it.title).trim(), url: it.url, date: isYmd(it.date) ? it.date : null,
                    isNew: it.is_new === true }));
  return { list: all.slice(0, show), more: all.slice(show), total: all.length };
}

/** An address of the settings that a section links: http:// or https:// only (safeUrl: one pasted without https://
 *  gets it), anything else "" — so the page never prints a broken link. */
function settingsLink(v) {
  const u = typeof v === "string" ? safeUrl(v) : "";
  return /^https?:\/\//i.test(u) ? u : "";
}

/**
 * {% set ae = db.area_emails | cmAreaEmails(site) %} → what the Bulletin's "The Area's e-mails" section shows:
 *   list, more, total   the e-mails (emailList: the subjects are the Area's own words, in English)
 *   subscribeUrl        config/site.yml sources.area_emails.subscribe_url ("" = no Subscribe button)
 *   archiveUrl          … archive_url ("" = no link to the Area's archive)
 *   shown               the section has something to show (an e-mail, the button or the link); none → left out
 * `shown` is also what the hero's jump button and the site search's entry for the section follow (bulletin.njk;
 * library.js searchIndex → eleventy/search-sections.js).
 */
export function areaEmails(data, site) {
  const cfg = (site && site.sources && site.sources.area_emails) || {};
  const mails = emailList(data, cfg);
  const subscribeUrl = settingsLink(cfg.subscribe_url), archiveUrl = settingsLink(cfg.archive_url);
  return { ...mails, subscribeUrl, archiveUrl, shown: !!(mails.total || subscribeUrl || archiveUrl) };
}

/**
 * (Round 64) {% set ge = db.group_emails | cmGroupEmails(site) %} → what the Bulletin's "The committee's e-mails"
 * section shows — what the committee sent to its own Google Group:
 *   list, more, total   the e-mails (emailList: the subjects are the committee's own words)
 *   groupUrl            config/site.yml links.google_group: the group's page, where anyone reads them all ("" = none)
 *   joinUrl             where to ask for them: "/stay-updated/#group-email", the card that explains the Google account it
 *                       takes and the way in without one ("" while no group is set: that card is not there then) — the
 *                       card, not its section #groups: on /es/ La Viña's WhatsApp group is that one's first card
 *   shown               an e-mail or the group's address; none → the section is left out, as the hero's button to it and
 *                       the site search's entry are
 */
export function groupEmails(data, site) {
  const mails = emailList(data, site && site.sources && site.sources.group_emails);
  const groupUrl = settingsLink(site && site.links && site.links.google_group);
  return { ...mails, groupUrl, joinUrl: groupUrl ? "/stay-updated/#group-email" : "", shown: !!(mails.total || groupUrl) };
}

/* ------------------------------------------------------------------ */
/*  Grapevine Weekly Open: "Wednesdays" / "11 AM Central" → Spanish     */
/* ------------------------------------------------------------------ */
const ES_DAYS = {
  monday: "lunes", tuesday: "martes", wednesday: "miércoles", thursday: "jueves", friday: "viernes", saturday: "sábado", sunday: "domingo",
};
export function whenText(s, lang = "en") {
  if (!s || lang !== "es") return s || "";
  let out = String(s);
  out = out.replace(/\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday)(s)?\b/gi, (m0, d, plural) => {
    const es = ES_DAYS[d.toLowerCase()];
    return plural ? `los ${es === "sábado" || es === "domingo" ? es + "s" : es}` : es;
  });
  out = out
    .replace(/\b(\d{1,2}(?::\d{2})?)\s*a\.?\s?m\b\.?/gi, "$1\u00a0a.\u00a0m.")
    .replace(/\b(\d{1,2}(?::\d{2})?)\s*p\.?\s?m\b\.?/gi, "$1\u00a0p.\u00a0m.")
    .replace(/\bnoon\b/gi, "mediodía")
    .replace(/\b(?:central(?: time)?|CT|CST|CDT)\b/gi, "(hora del Centro)")
    .replace(/\b(?:eastern(?: time)?|ET|EST|EDT)\b/gi, "(hora del Este)")
    .replace(/\b(?:pacific(?: time)?|PT|PST|PDT)\b/gi, "(hora del Pacífico)")
    .replace(/\bevery\b/gi, "cada")
    .replace(/\bat\b/gi, "a las")
    .replace(/\band\b/gi, "y")
    .replace(/\s+/g, " ")
    .trim();
  return cap(out);
}

/**
 * Grapevine Weekly Open (data/site/weekly_open.json item) → display object.
 * Times are shown in Central time (NETA 65's time zone); the host's own time
 * ("Noon Eastern") is kept as a secondary line. `next` is rolled forward week
 * by week from extra.next_start so it is right even if the data is a few days old
 * (committee.js rolls it forward again in the browser). The weeks are counted in the
 * host's time zone (extra.timezone, extra.start_local): Noon Eastern stays 11 AM Central
 * across daylight-saving changes.
 */
export function weeklyOpen(wo, lang = "en", now = new Date()) {
  if (!wo) return null;
  const x = wo.extra || {};
  const pick = (f) => {
    const v = wo.i18n && wo.i18n[f] && wo.i18n[f][lang];
    return v ? String(v) : "";
  };
  const when = pick("when") || [whenText(x.day, lang), whenText(x.time_central || x.time, lang)].filter(Boolean).join(" · ");
  const hostTime = pick("time") || whenText(x.time, lang);
  const digits = String(x.zoom_id || "").replace(/\D+/g, "");
  let next = null;
  const n0 = parseInstant(x.next_start);
  if (n0) {
    const tz = validZone(x.timezone);
    // start_local is the host's clock time, so it only counts together with its own zone.
    const at = tz === x.timezone && /^\d{1,2}:\d{2}$/.test(String(x.start_local || "").trim()) ? String(x.start_local).trim() : "";
    // "live" for ~an hour and a quarter after it starts
    const d = new Date(nextWeeklyStart(n0.getTime(), now.getTime(), tz, at, 75 * 60000));
    next = {
      iso: d.toISOString(),
      tz, at, // for the browser's own roll-forward (committee.js)
      date: cap(fmt(d, lang, { weekday: "long", month: "long", day: "numeric" })),
      time: fmt(d, lang, { hour: "numeric", minute: "2-digit", timeZoneName: "short" }),
      // with its end (WEEKLY_OPEN_MS): "11:00 AM – 12:00 PM CDT" — the /meetings/ cards and their calendar files
      range: clockRange(d, new Date(d.getTime() + WEEKLY_OPEN_MS), lang),
    };
  }
  // A meeting that has not started yet (La Viña's, from extra.starts = "2026-11-05"): its first
  // start, in the host's zone. Until then the page says "Starts Thursday, November 5, 2026".
  let starts = null;
  if (isYmd(x.starts) && next) {
    const [y, mo, dd] = x.starts.split("-").map(Number);
    const tz = next.tz;
    const at = /^(\d{1,2}):(\d{2})$/.exec(next.at || "");
    const p = zoneParts(Date.parse(next.iso), tz); // no start_local: the clock time of next_start
    const ms = zoneInstant(y, mo - 1, dd, at ? Number(at[1]) : p.h, at ? Number(at[2]) : p.mi, tz);
    if (Number.isFinite(ms) && now.getTime() < ms) {
      const d = new Date(ms);
      // "Thursday, November 5, 2026" / "jueves 5 de noviembre de 2026" (no comma after the weekday in Spanish)
      let long = fmt(d, lang, { weekday: "long", month: "long", day: "numeric", year: "numeric" });
      if (lang === "es") long = long.replace(/^([^\d,]+),\s*/, "$1 ");
      starts = {
        iso: d.toISOString(), date: lang === "es" ? long : cap(long),
        time: fmt(d, lang, { hour: "numeric", minute: "2-digit", timeZoneName: "short" }),
        range: clockRange(d, new Date(ms + WEEKLY_OPEN_MS), lang),
      };
    }
  }
  const isLv = wo.source === "lavina" || wo.id === "weekly_open_lv";
  const own = wo.lang || (isLv ? "es" : "en");
  const title = pick("title") || String(wo.title || "");
  const words = (s) => String(s || "").replace(/\s+/g, " ").trim();
  return {
    id: wo.id || "",
    isLv,
    lang: own,
    title,
    // the language the title is written in: the meeting's own when it is its own words on the other language's page
    // (Grapevine's English title on /es/: lang="en"), else the page's — a translated one ("La Viña Open Meeting (in
    // Spanish)" on /en/) is English and never lang="es" (as monthly.js's weekly titleLang; round 41 review)
    titleLang: own !== lang && title && words(title) === words(wo.title) ? own : lang,
    summary: pick("summary") || String(wo.summary || ""),
    summaryMachine: Array.isArray(wo.machine) && wo.machine.includes(lang),
    day: pick("day") || whenText(x.day, lang),
    timeCentral: pick("time_central") || whenText(x.time_central, lang),
    when,
    hostTime: hostTime && !when.toLowerCase().includes(hostTime.toLowerCase()) ? hostTime : "",
    zoomId: x.zoom_id || "",
    zoomDigits: digits,
    passcode: x.passcode || "",
    zoomUrl: x.zoom_url || (digits ? `https://zoom.us/j/${digits}` : ""),
    detailsUrl: x.url || wo.url || "",
    playerUrl: x.player_url || "",
    next,
    starts,
  };
}

/**
 * Every weekly open meeting (data/site/weekly_open.json: the Grapevine Weekly Open, then La Viña's
 * Reunión Abierta) → display objects, the page language's meeting first (La Viña on /es/).
 */
export function weeklyOpenAll(items, lang = "en", now = new Date()) {
  const list = (items || []).filter((it) => it && it.kind === "meeting" && it.status !== "gone")
    .map((it) => weeklyOpen(it, lang, now)).filter(Boolean);
  const rank = (w) => (w.lang === lang ? 0 : 1);
  return list.map((w, i) => ({ w, i })).sort((a, b) => rank(a.w) - rank(b.w) || a.i - b.i).map((o) => o.w);
}

/**
 * /events/' "Next 5 weeks" card — the sidebar's calendar under the calendar feed (events.njk #ev-cal): the weeks to
 * come as a month-style grid, Sunday first, each day with what is on, so the next five weeks are always in view like
 * a real calendar while the list scrolls by.
 *   events  the page's upcoming events (cmEvents | cmCollapseRecurring, then where("past", false)): EVERY one of them,
 *           the committee meetings and each date of a monthly series (the Grapevine Meeting, the CityWide booth …)
 *           included, on each of its days — an event over several days (an Area assembly, Fri–Sun: ev.multiDay) on
 *           every day from its first to its last; any other on the day it starts. Its days are Central days
 *           (startYmd / endYmd): the committee meeting at 7 PM Central is on its Wednesday, never on Thursday as in UTC.
 *   wos     the weekly open meetings (cmWeeklyAll): AA Grapevine's Weekly Open and La Viña's Reunión Abierta, every
 *           week from their next date — or from their first one (w.starts: La Viña's, before November 5, 2026) —,
 *           one whose hour is over (WEEKLY_OPEN_MS; the cards keep it 15 minutes longer, as "Just ended") left out,
 *           stepped a calendar week at a time in the host's own zone at its own clock time (w.next.tz, w.next.at, as
 *           nextWeeklyStart): Noon Eastern stays 11 AM Central on the Sundays the clocks change (2027-03-14,
 *           2027-11-07). They are not events of the list; their entries lead to their "every week" cards
 *           (#ev-weekly-gv / #ev-weekly-lv).
 *   opt     { weeks: 5 — the rows shown —, spare: 3 — more rows, hidden: as each week ends, the browser drops its row
 *           and shows the next one (src/assets/js/committee.js expire() with the tbody's data-cm-max), so a page built
 *           on a Monday still shows five weeks on the Sunday after the next build should have come —, now (a Date;
 *           the build's clock when left out) }
 * The rows start on the Sunday of the build's week (Central); a day before the build's own day is `past` (no link).
 * Within a day: the list's events by their start, then the weekly meetings.
 * → { n (weeks shown), todayYmd, weekdays: 7 × { short ("Wed" / "Mié"), tiny ("We" / "Mi": a narrow card's), long
 *     ("Wednesday" / "Miércoles") },
 *     caption ("November – December 2026" / "Noviembre–diciembre de 2026": the months of the rows shown, Intl's own
 *     range — the browser writes it again the same way once a week has gone), captionFrom (the first day shown),
 *     weeks: (weeks + spare) × { endIso (the moment its Saturday ends, Central — when the browser drops the row),
 *       hidden (a spare row), days: 7 × { ymd, day (1–31), mon ("Dec": on the 1st and on the grid's first day),
 *       label ("Wednesday, November 18"), today, past, events: [{ title, tone (eventTone: its colour), weekly,
 *       anchor (its card's id), time ("7:00 PM", Central; an all-day event "All day", one whose time an outside
 *       calendar did not list nothing), endIso (when it is over) }], dots (the first 3), more (how many after them),
 *       sr (what a screen reader hears for the day: "Wednesday, November 18: Committee meeting, 7:00 PM; Grapevine
 *       Weekly Open, 11:00 AM, every week"),
 *       first (the anchor its link leads to without JavaScript) } },
 *     panel (the day whose list shows first: today when something is on today, else the next day with something on),
 *     panelToday (that day is today),
 *     kinds: [{ tone, label }] (the colours used, in the colour key's order; grey is "NETA 65" when every grey entry
 *       is one of ours, as the Grapevine Meeting is — else "Other events"), weekly (a weekly meeting is on) }
 * — or null when nothing is on in these weeks (a COMMITTEE_EMPTY build without a meeting): no card then.
 */
export function calendarWeeks(events, wos, lang = "en", opt = {}) {
  const num = (v, d) => (Number.isFinite(Number(v)) ? Math.max(0, Math.min(12, Math.floor(Number(v)))) : d);
  const n = Math.max(1, num(opt.weeks, 5)), spare = num(opt.spare, 3);
  const now = opt.now instanceof Date ? opt.now : new Date();
  const todayYmd = chicagoYmd(now);
  const firstYmd = ymdAddDays(todayYmd, -new Date(todayYmd + "T12:00:00Z").getUTCDay());
  const lastYmd = ymdAddDays(firstYmd, (n + spare) * 7 - 1);
  const noon = (ymd) => new Date(ymd + "T12:00:00Z");
  const clock = (ms) => fmt(new Date(ms), lang, { hour: "numeric", minute: "2-digit" });
  const byDay = new Map();
  const add = (ymd, e) => { if (ymd >= firstYmd && ymd <= lastYmd) (byDay.get(ymd) || byDay.set(ymd, []).get(ymd)).push(e); };
  const allDay = t("committee.events.all_day", lang);
  // the grey kind says "NETA 65" only when every grey entry is one of ours (the list's group "neta")
  let greyOurs = true;
  for (const ev of events || []) {
    if (!ev || ev.past || !isYmd(ev.startYmd) || !ev.anchor) continue;
    const tone = eventTone(ev);
    const last = ev.multiDay && isYmd(ev.endYmd) ? ev.endYmd : ev.startYmd;
    for (let ymd = ev.startYmd < firstYmd ? firstYmd : ev.startYmd; ymd <= last && ymd <= lastYmd; ymd = ymdAddDays(ymd, 1)) {
      if (tone === "other" && ev.group !== "neta") greyOurs = false;
      // all day (an outside calendar's date without a time: what its card says — nothing); a timed event over
      // several days: its start on its first day only
      // (a day only, from a calendar — ev.timeNotListed: no time, never "All day")
      const time = ev.allDay ? (ev.timeNotListed ? "" : allDay) : ymd === ev.startYmd ? clock(ev.startMs) : "";
      add(ymd, { title: ev.title, tone, weekly: false, anchor: ev.anchor, time, endIso: ev.expireIso, at: ev.startMs });
    }
  }
  let weekly = false;
  for (const w of wos || []) {
    if (!w || !w.next) continue;
    const tz = validZone(w.next.tz);
    const base = Date.parse((w.starts || w.next).iso);
    const p = Number.isFinite(base) ? zoneParts(base, tz) : null;
    if (!p) continue;
    const at = /^(\d{1,2}):(\d{2})$/.exec(String(w.next.at || ""));
    const h = at ? Number(at[1]) : p.h, mi = at ? Number(at[2]) : p.mi;
    const key = w.isLv ? "lv" : "gv";
    const title = w.title || t("committee.weekly.title", lang);
    for (let k = 0; k <= n + spare + 1; k++) {
      const ms = zoneInstant(p.y, p.mo, p.d + 7 * k, h, mi, tz);
      const ymd = chicagoYmd(ms);
      if (ymd > lastYmd) break;
      // (the next date can be one under way — the cards keep this week's date for 75 minutes, "Live now" until its
      // end —: here, once its hour is over it is not listed)
      if (ymd < firstYmd || ms + WEEKLY_OPEN_MS <= now.getTime()) continue;
      weekly = true;
      add(ymd, { title, tone: key, weekly: true, anchor: "ev-weekly-" + key, time: clock(ms),
        endIso: new Date(ms + WEEKLY_OPEN_MS).toISOString(), at: ms });
    }
  }
  if (!byDay.size) return null;
  const everyWeek = t("committee.events.badge_weekly", lang).toLowerCase();
  const monShort = (d) => cap(fmt(d, lang, { month: "short", timeZone: "UTC" })).replace(/\.$/, "");
  const seen = new Set();
  const weeks = [];
  let panel = "";
  for (let i = 0; i < (n + spare) * 7; i++) {
    const ymd = ymdAddDays(firstYmd, i), d = noon(ymd);
    const evs = (byDay.get(ymd) || []).sort((a, b) => a.weekly - b.weekly || a.at - b.at || a.title.localeCompare(b.title))
      .map(({ at, ...e }) => e);
    evs.forEach((e) => seen.add(e.tone));
    const label = cap(fmt(d, lang, { weekday: "long", month: "long", day: "numeric", timeZone: "UTC" }));
    if (!panel && evs.length && ymd >= todayYmd) panel = ymd;
    const day = {
      ymd, day: d.getUTCDate(), mon: i === 0 || d.getUTCDate() === 1 ? monShort(d) : "", label,
      today: ymd === todayYmd, past: ymd < todayYmd, events: evs, dots: evs.slice(0, 3), more: Math.max(0, evs.length - 3),
      sr: evs.length ? `${label}: ${evs.map((e) => [e.title, e.time, e.weekly ? everyWeek : ""].filter(Boolean).join(", ")).join("; ")}` : "",
      first: evs.length ? evs[0].anchor : "",
    };
    if (i % 7 === 0) weeks.push({ hidden: weeks.length >= n, days: [] });
    const wk = weeks[weeks.length - 1];
    wk.days.push(day);
    if (i % 7 === 6) wk.endIso = new Date(chicagoDayEndMs(ymd)).toISOString();
  }
  // (from a fixed Sunday, January 1, 2023; tiny: the first two letters — "We" / "Mi", one of a kind in both
  // languages — for a narrow card)
  const weekdays = [0, 1, 2, 3, 4, 5, 6].map((k) => {
    const d = new Date(Date.UTC(2023, 0, 1 + k, 12));
    const short = cap(fmt(d, lang, { weekday: "short", timeZone: "UTC" })).replace(/\.$/, "");
    return { short, tiny: short.slice(0, 2), long: cap(fmt(d, lang, { weekday: "long", timeZone: "UTC" })) };
  });
  return {
    n, todayYmd, weekdays, weeks, panel, panelToday: panel === todayYmd, weekly,
    caption: cap(fmtRange(noon(firstYmd), noon(ymdAddDays(firstYmd, n * 7 - 1)), lang, { month: "long", year: "numeric", timeZone: "UTC" })),
    captionFrom: firstYmd,
    kinds: EVENT_TONES.filter((k) => seen.has(k)).map((tone) => ({ tone,
      label: t(tone === "other" && greyOurs ? "committee.events.kind.neta" : "committee.events.kind." + tone, lang) })),
  };
}

/**
 * A weekly open meeting's official flyer (a weeklyOpen() object) → { view, preview, thumb } (flyerLinks), or null:
 * the newest file in the Drive's flyers/ folder that its settings' flyer_match finds (config/site.yml
 * grapevine_weekly_open / lavina_weekly_open → driveMatch; the Documents page stays its home). Its card on
 * /meetings/#weekly-open and its "every week" card on /events/ show it like every event's flyer (ui.njk
 * flyerThumb, flyerButton); no pattern or no match: nothing.
 */
export function weeklyFlyer(w, site, items) {
  if (!w) return null;
  const cfg = (site && (w.isLv ? site.lavina_weekly_open : site.grapevine_weekly_open)) || {};
  const f = cfg.flyer_match ? driveMatch(items, cfg.flyer_match, "flyers") : null;
  return f ? flyerLinks((f.extra && f.extra.view_url) || f.url) : null;
}

// A weekly open meeting lasts an hour (no end time is published for either; the site's rule for a time without
// an end, EVENT_NO_END_MS) — its end on the /meetings/ cards and in its calendar files. (The cards keep this week's
// date for 75 minutes, as nextWeeklyStart: a meeting can run over; since round 39 they say "Live now" only until the
// end they show, then "Just ended" — src/assets/js/committee.js weekly.)
export const WEEKLY_OPEN_MS = EVENT_NO_END_MS;
const ICS_DAYS = ["SU", "MO", "TU", "WE", "TH", "FR", "SA"];

/**
 * "Add to calendar" for a weekly open meeting (/meetings/#weekly-open; a weeklyOpen() object): every week at its
 * own clock time in its own zone (Noon Eastern), from its next date — or its first one (La Viña's, from
 * extra.starts) — for an hour; the Zoom link, meeting ID and passcode in the text.
 *   → { key ("gv" | "lv"), ics: the page's calendar file (/meetings/weekly-open-gv.ics, /es/…: its text is
 *     weeklyIcs, written by src/pages/meetings-weekly-ics.11ty.js), gcal: Google Calendar's "add" link with the
 *     weekly repeat } — null without a date. (Outlook.com's link cannot repeat an event: the file is for Outlook.)
 * The calendar feeds (/events.ics) take its words, link and UID for their own entry (weeklyFeed), with a first
 * date that never moves.
 */
export function weeklyCalendar(w, site, lang = "en") {
  if (!w || !w.next) return null;
  const tz = validZone(w.next.tz);
  const startMs = Date.parse((w.starts || w.next).iso);
  const a = zoneParts(startMs, tz), b = zoneParts(startMs + WEEKLY_OPEN_MS, tz);
  if (!a || !b) return null;
  const key = w.isLv ? "lv" : "gv";
  const local = (p) => `${p.y}${pad2(p.mo + 1)}${pad2(p.d)}T${pad2(p.h)}${pad2(p.mi)}00`;
  const rrule = `RRULE:FREQ=WEEKLY;BYDAY=${ICS_DAYS[new Date(Date.UTC(a.y, a.mo, a.d)).getUTCDay()]}`;
  const page = siteAbs(site, localPath("/meetings/", lang)) + "#weekly-open";
  const lines = [w.isLv ? w.summary : t("committee.weekly.gv_text", lang)];
  // the weekly open meetings are Zoom meetings (their join button names Zoom too)
  if (w.zoomUrl) lines.push("", `${t("committee.meeting.cal_join", lang, { platform: "Zoom" })}: ${w.zoomUrl}`);
  if (w.zoomId) lines.push(`${t("committee.meeting.id", lang)}: ${w.zoomId}`);
  if (w.passcode) lines.push(`${t("committee.meeting.passcode", lang)}: ${w.passcode}`);
  lines.push("", `${t("committee.cal.details", lang)}: ${page}`);
  // (round 50) a meeting held in the other language says so in a calendar of this one, as our own Grapevine Meeting
  // does ("Reunión de Grapevine (en inglés)"): the Spanish feeds titled AA Grapevine's Weekly Open "Grapevine Weekly
  // Open AA Meeting" with no word of its language — unless its title says it already (SAYS_LANG)
  const named = w.title || t("committee.weekly.title", lang);
  const own = w.lang === "es" || w.lang === "en" ? w.lang : w.isLv ? "es" : "en";
  const title = own === lang || SAYS_LANG.test(named) ? named
    : t(own === "es" ? "committee.weekly.title_in_es" : "committee.weekly.title_in_en", lang, { title: named });
  const description = lines.filter((s, i) => s || i > 0).join("\n").trim();
  const q = (o) => Object.entries(o).map(([k, v]) => `${k}=${encodeURIComponent(v)}`).join("&");
  return {
    key, tz, startMs, title, description, page, rrule,
    uid: `${String(w.id || "weekly-open").replace(/[^a-z0-9]+/gi, "-").toLowerCase()}${lang !== "en" ? "-" + lang : ""}@neta65-gvlv`,
    dtstart: local(a), dtend: local(b), location: w.zoomUrl || "",
    ics: localPath(`/meetings/weekly-open-${key}.ics`, lang),
    gcal: "https://calendar.google.com/calendar/render?" + q({ action: "TEMPLATE", text: title, dates: `${local(a)}/${local(b)}`, ctz: tz, recur: rrule, details: description, location: w.zoomUrl || "" }),
  };
}
const pad2 = (n) => String(n).padStart(2, "0");

// The zone's rules as an iCalendar VTIMEZONE, so a calendar app reads "DTSTART;TZID=America/New_York:…" the same
// everywhere (RFC 5545 wants one for every TZID): its offsets in the year of `ms` and the days its clocks change
// there, written as yearly rules ("the 2nd Sunday of March at 2 AM"; a day in the last week of its month: the
// last such weekday), from 1970. A zone without daylight-saving time: one offset.
export function vtimezone(tz, ms) {
  const p = zoneParts(ms, tz);
  if (!p) return [];
  const y = p.y, changes = [];
  let prev = offsetMinutes(Date.UTC(y, 0, 1, 12), tz);
  for (let day = 1; day <= 366; day++) {
    const at = Date.UTC(y, 0, 1 + day, 12), off = offsetMinutes(at, tz);
    if (off === prev) continue;
    let lo = at - 864e5, hi = at; // the minute it changes
    while (hi - lo > 60000) {
      const mid = lo + Math.max(60000, Math.floor((hi - lo) / 120000) * 60000);
      if (offsetMinutes(mid, tz) === prev) lo = mid; else hi = mid;
    }
    changes.push({ at: hi, from: prev, to: off });
    prev = off;
  }
  const hm = (m) => `${m < 0 ? "-" : "+"}${pad2(Math.floor(Math.abs(m) / 60))}${pad2(Math.abs(m) % 60)}`;
  const L = ["BEGIN:VTIMEZONE", "TZID:" + tz];
  if (!changes.length) {
    L.push("BEGIN:STANDARD", "DTSTART:19700101T000000", "TZOFFSETFROM:" + hm(prev), "TZOFFSETTO:" + hm(prev), "END:STANDARD");
  }
  for (const c of changes) {
    const wall = new Date(c.at + c.from * 60000); // the clock just before it changes, as UTC fields
    const mo = wall.getUTCMonth(), d = wall.getUTCDate(), wd = wall.getUTCDay();
    const dim = new Date(Date.UTC(y, mo + 1, 0)).getUTCDate();
    const n = d + 7 > dim ? -1 : Math.ceil(d / 7);
    const d1970 = nthWeekday1970(mo, wd, n);
    const kind = c.to > c.from ? "DAYLIGHT" : "STANDARD";
    L.push(`BEGIN:${kind}`, `DTSTART:1970${pad2(mo + 1)}${pad2(d1970)}T${pad2(wall.getUTCHours())}${pad2(wall.getUTCMinutes())}00`,
      "TZOFFSETFROM:" + hm(c.from), "TZOFFSETTO:" + hm(c.to), `RRULE:FREQ=YEARLY;BYMONTH=${mo + 1};BYDAY=${n}${ICS_DAYS[wd]}`, `END:${kind}`);
  }
  L.push("END:VTIMEZONE");
  return L;
}
function nthWeekday1970(mo, wd, n) {
  const dim = new Date(Date.UTC(1970, mo + 1, 0)).getUTCDate();
  if (n === -1) return dim - ((new Date(Date.UTC(1970, mo, dim)).getUTCDay() - wd + 7) % 7);
  return 1 + ((wd - new Date(Date.UTC(1970, mo, 1)).getUTCDay() + 7) % 7) + (n - 1) * 7;
}

/** A weekly open meeting's calendar file (weeklyCalendar → the text of /meetings/weekly-open-gv.ics …): one
 *  event that repeats every week, in the meeting's own zone (DTSTART;TZID + its VTIMEZONE), the same UID in
 *  every file of that language, SEQUENCE from the moment it was made (central-time.js icsSequence), and the
 *  site's one reminder, an hour before each meeting (icsAlarm: its title only — the Zoom passcode stays in the
 *  description). */
export function weeklyIcs(cal, now = new Date()) {
  if (!cal) return "";
  const L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//NETA 65 Grapevine La Vina Committee//Weekly open meeting//EN",
    "CALSCALE:GREGORIAN", "METHOD:PUBLISH", ...vtimezone(cal.tz, cal.startMs), "BEGIN:VEVENT",
    "UID:" + cal.uid, "DTSTAMP:" + utcStamp(now), "SEQUENCE:" + icsSequence(now),
    `DTSTART;TZID=${cal.tz}:${cal.dtstart}`, `DTEND;TZID=${cal.tz}:${cal.dtend}`, cal.rrule,
    "SUMMARY:" + icsEscape(cal.title), "DESCRIPTION:" + icsEscape(cal.description)];
  if (cal.location) L.push("LOCATION:" + icsEscape(cal.location));
  L.push("URL:" + cal.page, "STATUS:CONFIRMED", "TRANSP:OPAQUE", ...icsAlarm(cal.title, false), "END:VEVENT", "END:VCALENDAR");
  return L.map(icsFold).join("\r\n") + "\r\n";
}

/**
 * The weekly open meetings in the calendar feeds, /events.ics and /es/events.ics (src/pages/events-ics.11ty.js →
 * buildIcs `weekly`, since round 36): data/site/weekly_open.json's items (db.weekly_open.items) → one entry per
 * meeting that repeats every week, the page language's meeting first (weeklyOpenAll's order). Its words, Zoom link,
 * meeting ID, passcode, link (`url`: /meetings/#weekly-open, as its "Details:" line) and UID are the ones of the
 * meeting's own file in that language (weeklyCalendar: "weekly-open@neta65-gvlv", "weekly-open-lv-es@neta65-gvlv"
 * …), so a calendar that has both keeps one copy. Only its first date differs, and stays the same from build to
 * build (a subscribed calendar reads the feed again every 12 hours; a series whose start moved every week would be
 * rewritten each time): the meeting's first day (extra.starts: La Viña's, 2026-11-05), else its first meeting day on
 * or after the day the site first saw it (first_seen, read in the host's zone; never after its next date), else its
 * next date (w.next). Its clock time is the host's own (start_local in extra.timezone, as weeklyCalendar and
 * calendarWeeks: Noon Eastern stays 11 AM Central on the days the clocks change), an hour long (WEEKLY_OPEN_MS).
 * A meeting without a date (weeklyCalendar: null) or one that is gone: no entry.
 *   → [{ key, uid, title, description, location, url, group ("calendar": its CATEGORIES, the "GV & LV calendars"
 *       chip its card shows under on /events/), tz, startMs, dtstart, dtend ("YYYYMMDDTHHMMSS", local), rrule }]
 */
export function weeklyFeed(items, site, lang = "en", now = new Date()) {
  const list = (items || []).filter((it) => it && it.kind === "meeting" && it.status !== "gone")
    .map((it, i) => ({ it, i, w: weeklyOpen(it, lang, now) })).filter((o) => o.w);
  const rank = (w) => (w.lang === lang ? 0 : 1);
  list.sort((a, b) => rank(a.w) - rank(b.w) || a.i - b.i);
  const out = [];
  for (const { it, w } of list) {
    const cal = weeklyCalendar(w, site, lang);
    if (!cal) continue;
    const tz = cal.tz, x = it.extra || {};
    const next = zoneParts(Date.parse(w.next.iso), tz);
    if (!next) continue;
    const at = /^(\d{1,2}):(\d{2})$/.exec(String(w.next.at || ""));
    const h = at ? Number(at[1]) : next.h, mi = at ? Number(at[2]) : next.mi;
    const nextMs = zoneInstant(next.y, next.mo, next.d, h, mi, tz);
    let startMs = NaN;
    if (isYmd(x.starts)) {
      const [y, mo, d] = x.starts.split("-").map(Number);
      startMs = zoneInstant(y, mo - 1, d, h, mi, tz);
    } else {
      const seen = parseInstant(it.first_seen);
      const p = seen ? zoneParts(seen.getTime(), tz) : null;
      if (p) {
        // the meeting's weekday (its next date's) on or after that day
        const wd = new Date(Date.UTC(next.y, next.mo, next.d)).getUTCDay();
        const add = (wd - new Date(Date.UTC(p.y, p.mo, p.d)).getUTCDay() + 7) % 7;
        startMs = zoneInstant(p.y, p.mo, p.d + add, h, mi, tz);
        if (startMs > nextMs) startMs = nextMs;
      }
    }
    if (!Number.isFinite(startMs)) startMs = nextMs;
    const a = zoneParts(startMs, tz), b = zoneParts(startMs + WEEKLY_OPEN_MS, tz);
    if (!a || !b) continue;
    const local = (p) => `${p.y}${pad2(p.mo + 1)}${pad2(p.d)}T${pad2(p.h)}${pad2(p.mi)}00`;
    out.push({
      key: cal.key, uid: cal.uid, title: cal.title, description: cal.description, location: cal.location, url: cal.page,
      group: "calendar", tz, startMs, dtstart: local(a), dtend: local(b),
      rrule: `RRULE:FREQ=WEEKLY;BYDAY=${ICS_DAYS[new Date(Date.UTC(a.y, a.mo, a.d)).getUTCDay()]}`,
    });
  }
  return out;
}

/* ------------------------------------------------------------------ */
/*  District report: Book of the Month teaser + this month's toolkit   */
/* ------------------------------------------------------------------ */
// The one canonical home for prices and dates is /shop/ (data/site/shop.json → db.shop): the report
// only gives a compact teaser — title, sale price, end date — pointing there and to the official store.
// digestShop is used by report.js (the district report, /monthly/#report). The monthly digest no longer
// carries the Book of the Month (it recaps last month); the toolkit's month model has its own (monthly.js botm).
const moneyFmt = (v, lang) => {
  const n = Number(v);
  if (!Number.isFinite(n)) return "";
  try {
    return new Intl.NumberFormat(LOCALES[lang] || "en-US", { style: "currency", currency: "USD" }).format(n);
  } catch {
    return `$${n.toFixed(2)}`;
  }
};
export function digestShop(shop, lang = "en", now = new Date()) {
  const today = ymdOf(now.getTime(), TZ);
  const offers = (shop?.botm || [])
    .filter((b) => b && b.url && Number.isFinite(Number(b.sale_price)) && (!isYmd(b.ends) || b.ends >= today))
    .map((b) => {
      const isLv = b.pub === "lv";
      let host = "";
      try { host = new URL(b.url).hostname.replace(/^www\./, ""); } catch { host = isLv ? "aalavina.org" : "aagrapevine.org"; }
      return {
        pub: b.pub, isLv, host, raw: b,
        pubName: isLv ? "La Viña" : "Grapevine",
        // The title the book is sold under (a Grapevine book in English, a La Viña book in Spanish),
        // never a translation; the translation is only a small gloss under it (like /shop/).
        title: b.title || (b.i18n?.title?.[lang]) || "",
        titleLang: b.lang || (isLv ? "es" : "en"),
        gloss: b.title && b.i18n?.title?.[lang] && b.i18n.title[lang] !== b.title ? b.i18n.title[lang] : "",
        machine: Array.isArray(b.machine) && b.machine.includes(lang),
        url: b.url,
        image: b.image || "",
        pct: Number(b.discount_pct) || null,
        sale: moneyFmt(b.sale_price, lang),
        price: Number(b.price) > Number(b.sale_price) ? moneyFmt(b.price, lang) : "",
        ends: isYmd(b.ends) ? b.ends : "",
        endsLabel: isYmd(b.ends) ? fmt(parseInstant(b.ends), lang, { month: "long", day: "numeric" }) : "", // "October 14" / "14 de octubre"
      };
    })
    // the page language's magazine first
    .sort((a, b) => ((a.isLv ? "es" : "en") === lang ? 0 : 1) - ((b.isLv ? "es" : "en") === lang ? 0 : 1));
  const pcts = [...new Set(offers.map((o) => o.pct).filter(Boolean))];
  // This month's Monthly toolkit page: /monthly/YYYY-MM/ (America/Chicago)
  const ym = today.slice(0, 7);
  const monthLabel = fmt(parseInstant(`${ym}-15`), lang, { month: "long", year: "numeric" }); // "September 2026" / "septiembre de 2026"
  return { offers, pct: pcts.length === 1 ? pcts[0] : null, month: { key: ym, path: `/monthly/${ym}/`, label: monthLabel } };
}

/**
 * The committee's Google Drive, as the last sync saw it (data/site/status.json):
 * root + newest Panel folder (with a direct link), when it was last checked.
 * Used by the empty states so they can say exactly where a file goes.
 *
 * Only the current Panel folder is ever linked. The shared ROOT folder is never
 * linked from the site (it also holds old panels and loose files, such as event
 * sign-up sheets), so when the sync did not find a Panel folder, `url` is null
 * and every "Open Drive folder" button is hidden.
 */
export function driveInfo(status, site) {
  const src = (status?.sources || []).find((s) => s && s.source === "drive") || null;
  const st = (src && src.stats) || {};
  const panels = (st.panel_folders || []).filter((p) => p && p.id).sort((a, b) => (Number(b.panel) || 0) - (Number(a.panel) || 0));
  const p = panels[0] || null;
  const minPanel = Number(site?.drive?.min_panel) || null;
  const panel = p
    ? { number: Number(p.panel) || null, label: p.label || `Panel ${p.panel}`, name: p.name || p.label || `Panel ${p.panel}`, url: `https://drive.google.com/drive/folders/${p.id}` }
    : minPanel ? { number: minPanel, label: `Panel ${minPanel}`, name: `Panel ${minPanel}`, url: null } : null;
  return {
    rootName: st.root || "A65_GV",
    panel,
    // Where "Open Drive folder" goes: the current Panel folder, or nowhere (never the root).
    url: (panel && panel.url) || null,
    checked: src && src.ok !== null ? src.updated || null : null,
    ok: src ? src.ok : null,
    files: Number(st.files ?? src?.count ?? 0) || 0,
  };
}

/* ------------------------------------------------------------------ */
/*  Grapevine meetings (data/site/meetings.json → /meetings/#grapevine-meetings) */
/* ------------------------------------------------------------------ */
// "20:00" → "8:00 PM" / "8:00 p. m." (the site's Spanish spelling, no-break spaces). The feeds give
// local Central time as a wall-clock string, so no time zone math is needed (or wanted) here.
export function clock12(hhmm, lang = "en") {
  const m = /^(\d{1,2}):(\d{2})/.exec(String(hhmm || ""));
  if (!m) return "";
  const h = Number(m[1]) % 24;
  const h12 = h % 12 || 12;
  if (lang === "es") return `${h12}:${m[2]} ${h < 12 ? "a. m." : "p. m."}`;
  return `${h12}:${m[2]} ${h < 12 ? "AM" : "PM"}`;
}

// Weekday names, 0 = Sunday ("Sunday" / "Domingo" — capitalised: they are headings and options)
export function weekdayName(d, lang = "en") {
  try {
    return cap(new Intl.DateTimeFormat(LOCALES[lang] || "en-US", { weekday: "long", timeZone: "UTC" }).format(new Date(Date.UTC(2023, 0, 1 + Number(d)))));
  } catch {
    return ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"][Number(d)] || "";
  }
}

// Lower-case, accents removed: the same folding committee.js uses for the "City, county or group" box.
const foldText = (s) => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/\s+/g, " ").trim();
const hostOf = (u) => { try { return new URL(u).hostname.replace(/^www\./, ""); } catch { return ""; } };
const pickL = (o, lang) => (o && typeof o === "object" ? o[lang] || o.en || "" : String(o || ""));
// Type codes shown another way on the card (attendance line, language badge) or that repeat the section
const GVM_SKIP_TYPES = new Set(["ONL", "TC", "S", "EN", "INACTIVE"]);
const GVM_ACCESS_TYPES = new Set(["X", "XB"]);
// Short weekday names for a group's schedule (0 = Sunday): the same in every browser (no Intl quirks)
const DAY_ABBR = {
  en: ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
  es: ["Dom", "Lun", "Mar", "Mié", "Jue", "Vie", "Sáb"],
};

/**
 * A set of weekdays as a short label and a spoken one: all seven → "Every day"; three or more in a
 * row → "Mon–Fri" ("Monday to Friday"); the others one by one → "Sun, Wed" ("Sunday, Wednesday").
 */
export function dayRunLabel(days, lang = "en") {
  const L = lang === "es" ? "es" : "en";
  const ds = [...new Set((days || []).map(Number))].filter((d) => d >= 0 && d <= 6).sort((a, b) => a - b);
  if (ds.length === 7) { const s = t("committee.gvm.every_day", L); return { label: s, sr: s }; }
  const runs = [];
  for (const d of ds) {
    const r = runs[runs.length - 1];
    if (r && d === r[1] + 1) r[1] = d; else runs.push([d, d]);
  }
  const short = [], spoken = [];
  for (const [a, b] of runs) {
    if (b - a >= 2) {
      short.push(`${DAY_ABBR[L][a]}–${DAY_ABBR[L][b]}`);
      spoken.push(t("committee.gvm.day_range", L, { from: weekdayName(a, L), to: weekdayName(b, L) }));
    } else {
      for (let d = a; d <= b; d++) { short.push(DAY_ABBR[L][d]); spoken.push(weekdayName(d, L)); }
    }
  }
  return { label: short.join(", "), sr: spoken.join(", ") };
}

/**
 * How the region blocks of /meetings/#grapevine-meetings share the card columns. The regions grid has
 * 12 sub-columns and the cards show 2, 3 or 4 per row (from 640 / 1280 / 1800px — committee.css
 * .cm-gvg-regions); EVERY card is one column wide (12 / C sub-columns) at every width, so the whole
 * list reads as one even grid — a card is never stretched. For each column count C:
 *  · a region with C or more cards takes the whole row (12 sub-columns); its last row fills from the
 *    left, like any card grid;
 *  · smaller regions (fewer than C cards) take just their cards' width (n × 12 / C), so the next small
 *    region can sit beside them on the same row (CSS auto-placement puts it there when it fits).
 * Sets region.span = { s2, s3, s4 } (sub-columns of the region) and region.span.h1…h4: the grid rows
 * the region takes (its head + 4 per row of cards: every card's place · name · types · body sit on
 * rows shared across the regions grid, so cards side by side always line up).
 * committee.js (cmGvMeetings) runs the same rules on the cards left after filtering.
 */
export function packRegions(regions) {
  for (const r of regions) {
    const n = r.places.length;
    r.span = {};
    for (const C of [1, 2, 3, 4]) r.span["h" + C] = 1 + 4 * Math.max(1, Math.ceil(n / C));
    for (const C of [2, 3, 4]) r.span["s" + C] = n && n < C ? (n * 12) / C : 12;
  }
  return regions;
}

// (round 50, finders-3) a state's whole name in both languages, for the "City, county or group" box (the cards say
// "Poteau, OK": "Oklahoma" must find it too); every state the offices' lists reach, and their neighbours
const GVM_STATE_NAMES = Object.freeze({
  TX: ["Texas"], OK: ["Oklahoma"], AR: ["Arkansas"], LA: ["Louisiana", "Luisiana"], NM: ["New Mexico", "Nuevo México"],
  KS: ["Kansas"], MO: ["Missouri", "Misuri"], CO: ["Colorado"],
});
// …and the other words people use for how a meeting is attended (the card's own words are added from committee.json)
const GVM_ATT_WORDS = Object.freeze({
  in_person: ["in-person", "presencial"], online: ["virtual"], hybrid: ["hybrid", "híbrida", "híbrido", "virtual", "presencial"],
});

/**
 * The Grapevine meetings of data/site/meetings.json, ready for /meetings/:
 * our Area first, then one group per nearby region. Each region lists its PLACES (`places`: one card
 * per group and address, with its whole week on it — see place() below) and, for the site search,
 * its meetings by weekday (`days`). Our Area is also split by office region (`areaGroup.regions`:
 * [{ id, label, places, placeCount, count, span }], see below), the way the nearby areas are.
 * Nothing here decides WHICH meetings exist — the data does; this only shapes and labels them.
 */
export function gvMeetings(data, lang = "en", site = {}) {
  const d = data || {};
  const L = lang === "es" ? "es" : "en";
  const labels = d.type_labels || {};
  const sources = Array.isArray(d.sources) ? d.sources : [];
  const srcById = new Map(sources.map((s) => [s.id, s]));
  const items = (EMPTY ? [] : Array.isArray(d.items) ? d.items : []).filter((it) => it && it.attendance !== "inactive" && Number.isInteger(Number(it.day)));
  const countyWord = (c) => (L === "es" ? `condado de ${c}` : `${c} County`);

  const card = (it) => {
    const types = (it.types || []).map(String);
    const shown = types.filter((c) => !GVM_SKIP_TYPES.has(c) && !GVM_ACCESS_TYPES.has(c) && labels[c]);
    // "Grapevine" first (the reason the meeting is here), then the office's other types
    const badges = shown.sort((a, b) => (a === "GR" ? -1 : b === "GR" ? 1 : 0))
      .map((c) => ({ code: c, label: pickL(labels[c], L), gv: c === "GR" }));
    const access = types.some((c) => GVM_ACCESS_TYPES.has(c));
    const srcs = (it.sources || []).map((id) => srcById.get(id)).filter(Boolean);
    // The details link goes to the office whose site the meeting's url is on
    const host = hostOf(it.url);
    const own = srcs.find((s) => hostOf(s.url) === host) || srcs[0] || null;
    const texas = !it.state || it.state === "TX";
    const place = [it.city, texas ? "" : it.state].filter(Boolean).join(", ");
    const placeLine = [place, it.county ? countyWord(it.county) : ""].filter(Boolean).join(" · ");
    const att = ["in_person", "online", "hybrid"].includes(it.attendance) ? it.attendance : "in_person";
    const groupLabel = it.in_area ? "" : pickL(it.nearby?.label, L);
    // (round 50, finders-3) what else the box finds a group by, in both languages: its state's whole name ("Oklahoma"
    // found Duncan and Norman but not Poteau, OK; "Texas" nothing), its region's name — a nearby area's, and our Area's
    // own office regions' too ("East Texas (Tyler)", "Abilene (District 71)") —, and the words its card shows for how
    // to attend and for Open / Closed ("online", "en persona", "closed" found nothing)
    const both = (v) => (v && typeof v === "object" ? [v.en, v.es] : [v]);
    const region = it.in_area ? srcById.get((it.sources || [])[0])?.area_label : it.nearby?.label;
    const findBy = [
      ...(GVM_STATE_NAMES[texas ? "TX" : String(it.state || "").toUpperCase()] || []),
      ...both(region),
      ...(att === "hybrid" ? ["in_person", "online", "hybrid"] : [att]).flatMap((a) => ["en", "es"].map((l) => t("committee.gvm.att_" + a, l))),
      ...GVM_ATT_WORDS[att],
      ...types.filter((c) => c === "O" || c === "C").flatMap((c) => both(labels[c])),
    ];
    return {
      id: it.id,
      anchor: "mtg-" + String(it.id || "").replace(/^mtg:/, "").replace(/[^a-z0-9-]/gi, ""),
      name: it.name || "",
      day: Number(it.day),
      time: clock12(it.time, L),
      end: it.end_time ? clock12(it.end_time, L) : "",
      location: it.location || "",
      address: it.address || "",
      placeLine,
      approximate: !!it.approximate,
      attendance: att,
      spanish: it.lang === "es" || types.includes("S"),
      textLang: it.lang === "es" ? "es" : "en", // the office's own words (place notes)
      badges,
      access,
      directions: it.directions_url || "",
      url: it.url || "",
      siteHost: host,
      siteName: own ? own.name : "",
      listedBy: srcs.map((s) => s.name),
      inArea: !!it.in_area,
      // the offices that list it (config/site.yml meetings.feeds ids): the first one decides its region
      srcIds: (it.sources || []).map(String),
      // what the "City, county or group" box searches (accent- and case-insensitive)
      search: foldText([it.name, it.city, it.county, it.county ? countyWord(it.county) : "", it.region, it.district, it.state, it.address, it.location, groupLabel, ...findBy].filter(Boolean).join(" ")),
      // for sorting and grouping the places (place() below)
      timeRaw: String(it.time || ""),
      city: it.city || "",
      county: it.county || "",
      state: texas ? "" : it.state || "",
    };
  };

  /* One card per PLACE: the meetings of one group at one address (or, with no address, in one city),
     however many times a week it meets. Its week is shown as rows of weekdays with the same times
     ("Wed–Fri · 6:30 AM"): days whose meetings are alike (same times, same types) share a row.
     What every meeting of the group has (Open, Wheelchair access, In person …) is said once on the
     card; what only some have is said next to their time. */
  const usedAnchors = new Set();
  const place = (list) => {
    const week = [...list].sort((a, b) => a.day - b.day || a.timeRaw.localeCompare(b.timeRaw));
    const first = week[0];
    const codeSets = list.map((c) => new Set(c.badges.map((b) => b.code)));
    const common = first.badges.filter((b) => codeSets.every((s) => s.has(b.code)));
    const commonCodes = new Set(common.map((b) => b.code));
    const atts = [...new Set(week.map((c) => c.attendance))];
    const allAccess = list.every((c) => c.access);
    const allSpanish = list.every((c) => c.spanish);
    const extrasOf = (c) => [
      ...c.badges.filter((b) => !commonCodes.has(b.code)).map((b) => b.label),
      atts.length > 1 ? t("committee.gvm.att_" + c.attendance, L) : "",
      c.spanish && !allSpanish ? t("committee.weekly.lang_es", L) : "",
      c.access && !allAccess ? t("committee.gvm.access", L) : "",
    ].filter(Boolean);
    // weekdays with the same meetings share a row (in week order, Sunday first)
    const rowsBySig = new Map();
    for (let dd = 0; dd < 7; dd++) {
      const slots = week.filter((c) => c.day === dd).map((c) => ({ c, extras: extrasOf(c) }));
      if (!slots.length) continue;
      const sig = slots.map((s) => [s.c.timeRaw, s.c.attendance, ...s.extras].join("|")).join(";");
      if (!rowsBySig.has(sig)) {
        rowsBySig.set(sig, { days: [], slots: slots.map((s) => ({ time: s.c.time, att: s.c.attendance, extras: s.extras, ids: [] })) });
      }
      const row = rowsBySig.get(sig);
      row.days.push(dd);
      slots.forEach((s, i) => row.slots[i].ids.push(s.c.anchor));
    }
    const rows = [...rowsBySig.values()].map((r) => ({ ...r, ...dayRunLabel(r.days, L), n: r.days.length }));
    // #gvg-<group>-<city>: the card's address for links (the site search); unique on the page
    let anchor = "gvg-" + slugify(`${first.name} ${first.city || first.placeLine}`, 60);
    for (let i = 2; usedAnchors.has(anchor); i++) anchor = anchor.replace(/-\d+$/, "") + "-" + i;
    usedAnchors.add(anchor);
    list.forEach((c) => { c.groupAnchor = anchor; });
    const pick = (f) => (week.find((c) => c[f]) || {})[f] || "";
    const listedBy = [...new Set(list.flatMap((c) => c.listedBy))];
    const withUrl = week.find((c) => c.url) || first;
    return {
      anchor,
      name: first.name,
      placeLine: first.placeLine,
      city: first.city,
      county: first.county,
      state: first.state,
      address: pick("address"),
      location: pick("location"),
      approximate: list.every((c) => c.approximate),
      textLang: first.textLang,
      inArea: first.inArea,
      srcId: list.map((c) => c.srcIds[0]).find(Boolean) || "",
      badges: common,
      access: allAccess,
      spanish: allSpanish,
      attendance: atts.length === 1 ? atts[0] : "mixed",
      attLabel: atts.map((a) => t("committee.gvm.att_" + a, L)).join(" · "),
      directions: pick("directions"),
      url: withUrl.url || "",
      siteHost: withUrl.siteHost || "",
      listedBy,
      count: list.length,
      days: [...new Set(week.map((c) => c.day))],
      rows,
      ids: week.map((c) => c.anchor),
      search: [...new Set(list.map((c) => c.search))].join(" "),
    };
  };
  const placesOf = (cards, sortKey) => {
    const byKey = new Map();
    for (const c of cards) {
      const k = foldText(c.name) + "|" + foldText(c.address || c.placeLine);
      if (!byKey.has(k)) byKey.set(k, []);
      byKey.get(k).push(c);
    }
    return [...byKey.values()].map(place)
      .sort((a, b) => sortKey(a).localeCompare(sortKey(b), L) || a.name.localeCompare(b.name, L));
  };
  // Our Area: by county, then city (a county-less place after the counties); nearby: by state, then city
  const areaSort = (p) => `${p.county ? "0" : "1"} ${foldText(p.county)} ${foldText(p.city)}`;
  const nearbySort = (p) => `${foldText(p.state)} ${foldText(p.city)}`;

  const byDay = (cards) => {
    const days = [];
    for (let dd = 0; dd < 7; dd++) {
      const list = cards.filter((c) => c.day === dd);
      if (list.length) days.push({ day: dd, name: weekdayName(dd, L), count: list.length, items: list });
    }
    return days;
  };

  const all = items.map(card);
  const ours = all.filter((c) => c.inArea);
  const groups = [];
  const groupList = Array.isArray(d.groups) ? d.groups : [];
  const areaGroup = groupList.find((g) => g && g.in_area);
  const region = (id, inArea, label, list) => {
    const places = placesOf(list, inArea ? areaSort : nearbySort);
    return { id, inArea, label, count: list.length, days: byDay(list), places, placeCount: places.length };
  };
  groups.push(region(areaGroup?.id || "neta65", true, pickL(areaGroup?.label, L) || pickL(site?.meetings?.area_label, L), ours));
  // Our Area, by office region (config/site.yml meetings.feeds[].region_label, in config order — the
  // sync copies it into meetings.json sources[].area_label): a place goes under the office of its
  // first listed source; within a region, by city, then name. Places whose office is not an
  // in-Area source go to a last region, "Other places in our Area".
  const areaFeeds = (sources.length
    ? sources.map((s) => s && { id: s.id, in_area: s.in_area, region_label: s.area_label, name: s.name })
    : Array.isArray(site?.meetings?.feeds) ? site.meetings.feeds : []).filter((f) => f && f.id && f.in_area);
  const byCity = (a, b) => foldText(a.city).localeCompare(foldText(b.city), L) || a.name.localeCompare(b.name, L);
  const areaRegion = (id, label, places) => ({
    id, label, places: [...places].sort(byCity), placeCount: places.length,
    count: places.reduce((n, p) => n + p.count, 0),
  });
  const areaRegions = [];
  for (const f of areaFeeds) {
    const ps = groups[0].places.filter((p) => p.srcId === f.id);
    if (ps.length) areaRegions.push(areaRegion("area-" + f.id, pickL(f.region_label, L) || f.name || f.id, ps));
  }
  const unmapped = groups[0].places.filter((p) => !areaFeeds.some((f) => f.id === p.srcId));
  if (unmapped.length) areaRegions.push(areaRegion("area-other", t("committee.gvm.area_other", L), unmapped));
  groups[0].regions = packRegions(areaRegions);
  const nearbyCards = all.filter((c) => !c.inArea);
  const placed = new Set();
  for (const g of groupList) {
    if (!g || g.in_area) continue;
    const list = nearbyCards.filter((c) => items.find((it) => it.id === c.id)?.nearby?.id === g.id);
    if (!list.length) continue;
    list.forEach((c) => placed.add(c.id));
    groups.push(region(g.id, false, pickL(g.label, L), list));
  }
  // A nearby meeting whose group is missing from `groups` still shows (under its own label)
  const rest = nearbyCards.filter((c) => !placed.has(c.id));
  if (rest.length) {
    const lbl = pickL(items.find((it) => it.id === rest[0].id)?.nearby?.label, L) || t("committee.gvm.nearby_title", L);
    groups.push(region("nearby-other", false, lbl, rest));
  }
  packRegions(groups.slice(1));

  const okSources = sources.filter((s) => s && s.ok === true).map((s) => ({ name: s.name, url: s.url, host: hostOf(s.url) }));
  const failed = sources.filter((s) => s && s.ok === false).map((s) => s.name);
  // …and each one's line: since when it could not be updated, and that its last good list is shown (officesDown)
  const failedOffices = officesDown(d, L);
  // Where to look without our list: the offices' own sites (never a feed address)
  const offices = (sources.length ? sources : (site?.meetings?.feeds || []).map((f) => ({ name: f.name, url: f.site })))
    .filter((s) => s && s.name && /^https:\/\//.test(s.url || "")).map((s) => ({ name: s.name, url: s.url, host: hostOf(s.url) }));
  const dayCounts = [0, 1, 2, 3, 4, 5, 6].map((dd) => ({ day: dd, name: weekdayName(dd, L), count: all.filter((c) => c.day === dd).length }));

  return {
    // (round 39) config/site.yml meetings.enabled: false — the list is turned off on purpose (meetings.py build_site
    // "disabled"): /meetings/ leaves its section, its jump button and its "how a group gets on it" panel out
    disabled: d.disabled === true,
    total: all.length,
    inArea: ours.length,
    nearby: nearbyCards.length,
    // groups (places) — one card each
    places: groups.reduce((n, g) => n + g.placeCount, 0),
    nearbyPlaces: groups.slice(1).reduce((n, g) => n + g.placeCount, 0),
    // meetings held in Spanish (lang "es" or the "S" type) — /es/ points to La Viña's weekly open
    // meeting when there are none
    spanish: all.filter((c) => c.spanish).length,
    areaGroup: groups[0],
    nearbyGroups: groups.slice(1),
    updated: d.updated || null,
    okSources,
    failed,
    failedOffices,
    offices,
    dayCounts,
  };
}

/**
 * Round 39 (the owner, 2026-11-28: "we keep looking at the feed even if they can't be read and we keep the last good
 * list as well"): the offices whose meeting list the last update could not read (db.meetings sources[], ok false —
 * scripts/sync/meetings.py reads every office's list on every run that reads meetings, and keeps a failed office's
 * last good meetings, with no time limit) → [{ name, updated, line }]: `updated` its last good read, `line` in the
 * page's language — "We haven't been able to update {office} since {date} — showing its last good list." (its
 * Central day). With no good read on record (`updated` null: meetings.py never read the office well, or an older
 * file kept no day): still meetings from an earlier read (`count`, the meetings kept under its name) — the same line
 * without the date; none — "We haven't been able to read {office}'s list yet." (there is no list to show). On
 * /meetings/ and on /status/'s meetings row.
 */
export function officesDown(data, lang = "en") {
  const L = lang === "es" ? "es" : "en";
  const sources = Array.isArray(data?.sources) ? data.sources : [];
  return sources.filter((s) => s && s.ok === false && s.name).map((s) => {
    const date = s.updated ? H.fmtDate(s.updated, L, "medium") : "";
    const office = { office: s.name };
    return {
      name: String(s.name), updated: s.updated || null,
      line: date ? t("committee.gvm.failed_since", L, { ...office, date })
        : Number(s.count) > 0 ? t("committee.gvm.failed_nodate", L, office) : t("committee.gvm.failed_never", L, office),
    };
  });
}

/**
 * The upcoming events, one entry per event — the /search/ page's Events
 * tile (cmEventEnds): the moment each is over (ISO), a monthly series once (cmCollapseRecurring), until its last
 * listed date is over. Committee meetings are not counted. Not the number of cards /events/ shows: since round 30
 * that page has a card for every date of a series and for every committee meeting, and its filter chips count those.
 */
export function upcomingEventEnds(db, lang = "en") {
  const ends = new Map();
  for (const e of EMPTY ? [] : normalizeEvents(db?.events?.items || [], {}, lang, { monthsBack: 0, monthsAhead: 0 })) {
    if (e.past || e.committee) continue;
    const k = e.recurring && e.series ? `s:${e.series}` : `e:${e.id}`;
    if (!ends.has(k) || e.expireIso > ends.get(k)) ends.set(k, e.expireIso);
  }
  return [...ends.values()];
}

/**
 * /events/' months folded behind "Show more" (round 30), by whole calendar years — the owner's words: "make sure all
 * of 2027 stays visible and in show more button display the 2028 dates". Every date to come has its own card
 * (through config/site.yml events_until), so the list would run on for two years. Open: the rest of the build's year
 * (Central time) and, from EVENTS_NEXT_YEAR_FROM (November) on, all of the next year too; every later year is folded,
 * behind one button after the last open month, "Show 2028 dates (46)". Built on November 13, 2026: November 2026 …
 * December 2027 open (all of 2027), all of 2028 folded; built any day of 2027 before November: the rest of 2027 open,
 * all of 2028 still folded; from November 1, 2027: 2027 and 2028 open (nothing left to fold until events_until moves
 * on). The fold always starts in January, so the button names whole years. The page is rebuilt every day, so the
 * fold moves with it. Without JavaScript every month shows (events.njk, committee.css :root.js:not(.cm-ev-ready)
 * [data-dflt-hidden]).
 */
export const EVENTS_NEXT_YEAR_FROM = 11;

/** The first folded month of /events/ for a clock, "YYYY-MM": January of the year after the build's (Central
 *  time), or of the year after that from EVENTS_NEXT_YEAR_FROM (November) on — "2028-01" on 2026-11-13 and all of
 *  2027 until October 31, "2029-01" from 2027-11-01 (Central midnight, not UTC's). */
export function eventsFoldFrom(now = new Date()) {
  const [y, m] = chicagoYmd(now instanceof Date ? now : new Date(now)).slice(0, 7).split("-").map(Number);
  return `${y + (m >= EVENTS_NEXT_YEAR_FROM ? 2 : 1)}-01`;
}

/**
 * The fold of /events/' month list — {% set fold = upcoming | cmEventsFold %} → null when no month is folded,
 * else { from: the first folded month ("2028-01", eventsFoldFrom), keys: the folded months that have an event, in
 * order, n: how many events they hold (the "All" count; the page counts again for each filter chip), range: the
 * words of the button "Show {range} dates ({n})" — the folded year ("2028"), or, when they run into another year,
 * the first and last of them ("2028 – 2029") }.
 * A cancelled event's card (since round 55) is folded with its month but not in n, as the page's own counts leave it out
 * (committee.js moreCount); with nothing else there, nothing is folded: "(0)" hides the button, and nobody could open
 * the month to read that the event is off.
 */
export function eventsFold(events, now = new Date()) {
  const from = eventsFoldFrom(now);
  const folded = (events || []).filter((e) => e && !e.past && String(e.monthKey || "") >= from);
  const n = folded.filter((e) => !e.cancelled).length;
  if (!n) return null;
  const keys = [...new Set(folded.map((e) => e.monthKey))].sort();
  const a = keys[0].slice(0, 4), b = keys[keys.length - 1].slice(0, 4);
  return { from, keys, n, range: a === b ? a : `${a} – ${b}` };
}

/* ------------------------------------------------------------------ */
/*  Eleventy registration                                              */
/* ------------------------------------------------------------------ */
export default function (eleventyConfig, helpers) {
  if (helpers) H = { ...H, ...helpers };

  eleventyConfig.addFilter("cmEvents", (items, site, lang) => normalizeEvents(EMPTY ? [] : items, site, lang));
  // {{ ev | cmEventPageLd(site, lang, pageAbs) }} (since round 35): a leaf's own page's structured data
  // (src/_includes/partials/event-page.njk, only when the plan gives the page `ld`; since round 37 also a cancelled
  // event's notice, event-share-cancelled.njk) — its ONE Event (eventLd), its url the page itself, with its
  // @context; null when eventLd gives it none (never for a leaf: eventLeaf asks the same of it)
  // (round 50: `held` — the language its page's Quick facts give, share.m.held — its inLanguage; left out: the old rule)
  eleventyConfig.addFilter("cmEventPageLd", (ev, site, lang, pageAbs, held) => {
    const [e] = eventLd([ev], site, lang, pageAbs, 1, { url: pageAbs, ...(held === undefined ? {} : { held: held || "" }) });
    return e ? { "@context": "https://schema.org", ...e } : null;
  });
  // (round 35's cmEventLeaf is gone since round 37: every event has a page of its own, and /events/' card titles link
  // to it through evHref — eleventy/filters/event-links.js; eventLeaf itself still decides which pages carry an Event)
  // {{ ev.body | md(…) | cmNoSnippet | safe }} (since round 35): how to join an online meeting kept out of search
  // engines' snippets and AI answers — each value in <span data-nosnippet> (noSnippetJoin; plain text: `| escape` first)
  eleventyConfig.addFilter("cmNoSnippet", (html) => noSnippetJoin(html));
  // {{ ev.startMs | cmLocalIso }} (round 50): an instant as the site's wall time with its offset — a <time datetime> on
  // the committee meeting's dates page (localIso, as an Event's startDate)
  eleventyConfig.addFilter("cmLocalIso", (ms) => localIso(Number(ms), TZ));
  // {{ … | cmNoSnippet | cmGlueTimes | safe }} (round 46's final review): "4–5 PM", "1–2 p. m." never split across two
  // lines in an event's description (glueTimes)
  eleventyConfig.addFilter("cmGlueTimes", (html) => glueTimes(html));
  // {{ h1 | cmGlueRange(true) | safe }} (round 50's acceptance): an event page's h1, its day range never split after the dash
  // (round 54's review: nor a line started with its long dash, nor its "(in Spanish)" cut in two)
  eleventyConfig.addFilter("cmGlueRange", (text, last) => glueRange(text, last === true));
  // {{ when | cmGlueWhen | safe }} (round 54's review): an event page's day and time — its Details' "When", the line
  // under its title, a small card's line —, the time with its zone in one piece, a range never cut at its dash
  eleventyConfig.addFilter("cmGlueWhen", (text) => glueWhen(text));
  // {{ ev.summary | cmCardExcerpt(280) | escape | cmNoSnippet | safe }} (round 44 review): a card's few lines of its
  // summary, never half a sentence that says how to join (cardExcerpt)
  eleventyConfig.addFilter("cmCardExcerpt", (s, n) => cardExcerpt(s, n));
  // {{ db | cmEventEnds(lang) }}: the upcoming events' end moments (upcomingEventEnds) — their number is /search/'s Events tile
  eleventyConfig.addFilter("cmEventEnds", (db, lang) => upcomingEventEnds(db, lang));
  // {% set dt = db.drive.items | cmDocTabs(lang, site.drive.pinned_flyers) %}: the committee files' categories
  // (documentTabs; the pins put the committee's pinned flyers first in the flyers tab — the Documents page's hero card;
  // /meetings/ passes none)
  eleventyConfig.addFilter("cmDocTabs", (items, lang, pins) => documentTabs(EMPTY ? [] : items, lang, pins));
  // The Documents hero card (docTeaser): "Flyers to share" — the pinned flyers first (config/site.yml
  // drive.pinned_flyers), up to 4 — or "Latest upload"; `every` (the Documents page): any category, the first too.
  //   → { kind, tab, docs, pinned }        {% set teaser = dt | cmDocTeaser(site.drive.pinned_flyers, true) %}
  eleventyConfig.addFilter("cmDocTeaser", (dt, pins, every) => docTeaser(dt, pins, { every: !!every }));
  eleventyConfig.addFilter("cmAlbums", (items, lang) => photoAlbums(EMPTY ? [] : items, lang));
  eleventyConfig.addFilter("cmHumanFolder", (name) => humanFolder(name));
  // /photos/' magazine covers (coverShelf): {% set covers = albums | cmCovers(lang) %} → { albums, mags, years, total }
  eleventyConfig.addFilter("cmCovers", (albums, lang) => coverShelf(albums, lang));
  // the Read page's earlier issues without a cover of their own: their Drive cover at 120 px (driveCovers) —
  // {% set driveCoverOf = db.drive | cmDriveCovers %} … driveCoverOf[v.pub + ":" + v.key]; read-archive.11ty.js too
  eleventyConfig.addFilter("cmDriveCovers", (drive) => driveCovers(EMPTY ? null : drive));
  // A committee Drive file on the page it is about (La Viña's flyer on /meetings/, the "Share your
  // story" flyers, the editorial calendar on /monthly/) — see driveMatch
  eleventyConfig.addFilter("driveMatch", (items, pattern, category, n) => driveMatch(EMPTY ? [] : items, pattern, category || "", Number(n) || 0));
  eleventyConfig.addFilter("cmAnnouncements", (items) => announcementList(EMPTY ? [] : items));
  // (round 46) the Bulletin's "The Area's e-mails" (#area-emails) and Stay updated's sign-up card: areaEmails
  eleventyConfig.addFilter("cmAreaEmails", (data, site) => areaEmails(data, site));
  // (round 64) … and "The committee's e-mails" (#committee-emails) right above it, its Google Group's: groupEmails
  eleventyConfig.addFilter("cmGroupEmails", (data, site) => groupEmails(data, site));
  eleventyConfig.addFilter("cmRule", (cfg, lang) => meetingRuleText(cfg, lang));
  eleventyConfig.addFilter("cmTimeRange", (cfg, lang) => meetingTimeRange(cfg, lang));
  // How to join the committee meeting — {{ site.meeting | cmJoin(lang) }} → { platform, url, id, idKey, idLabel
  // ("Meeting code" for a Google Meet code, "Meeting ID" for a Zoom ID), copyId, passcode, dialIn } (meetingJoin)
  eleventyConfig.addFilter("cmJoin", (m, lang) => meetingJoin(m, lang));
  // (round 46) our listing in OIAA's meeting directory — {%- set oiaa = site.meeting | cmOiaa -%} → its https
  // address, or "" (no OIAA line on /meetings/): oiaaListing
  eleventyConfig.addFilter("cmOiaa", (m) => oiaaListing(m));
  eleventyConfig.addFilter("cmWebcal", (u) => String(u || "").replace(/^https?:\/\//, "webcal://"));
  // Both weekly open meetings (Grapevine Weekly Open + La Viña), the page language's first — /meetings/#weekly-open
  eleventyConfig.addFilter("cmWeeklyAll", (items, lang) => weeklyOpenAll(EMPTY ? [] : items, lang));
  // /events/' "Next 5 weeks" calendar: {% set cal = upcoming | cmCalWeeks(wos, lang, { weeks: 5, spare: 3 }) %} →
  // the weeks from the Sunday of this week, each day with the events and weekly meetings on it, or null (calendarWeeks)
  eleventyConfig.addFilter("cmCalWeeks", (events, wos, lang, opt) => calendarWeeks(events, wos, lang, opt || {}));
  // A weekly open meeting's flyer: {% set wf = w | cmWeeklyFlyer(site, db.drive.items) %} → { view, preview, thumb }
  // or null (weeklyFlyer) — for ui.flyerThumb / ui.flyerButton, as an event's ev.flyer
  eleventyConfig.addFilter("cmWeeklyFlyer", (w, site, items) => weeklyFlyer(w, site, EMPTY ? [] : items));
  // An event's title as /events/ shows it (tidyBrackets) — where a page takes an event's title straight from the data
  // (the Tracker's list of events): {{ title | cmTidyTitle(lang) }}
  eleventyConfig.addFilter("cmTidyTitle", (s, lang) => tidyBrackets(s, lang));
  // A weekly open meeting's "Add to calendar": {% set wc = w | cmWeeklyCal(site, lang) %} → { gcal, ics } (weeklyCalendar)
  eleventyConfig.addFilter("cmWeeklyCal", (w, site, lang) => weeklyCalendar(w, site, lang));
  // "7:00 – 8:00 PM CDT" from two instants (an end after midnight: "7:00 PM – 1:00 AM CST") — clockRange
  eleventyConfig.addFilter("cmTimeSpan", (start, end, lang) => {
    const a = parseInstant(start), b = parseInstant(end);
    return a ? clockRange(a, b || a, lang) : "";
  });
  // Grapevine meetings in our Area and nearby (db.meetings) — /meetings/#grapevine-meetings
  eleventyConfig.addFilter("cmGvMeetings", (data, lang, site) => gvMeetings(data, lang, site));
  // …the offices whose list the last update could not read, each with its line (/status/'s meetings row)
  eleventyConfig.addFilter("cmOfficesDown", (data, lang) => officesDown(data, lang));
  // Text for GLightbox's data-title / data-description. GLightbox puts those values into the
  // page with innerHTML, so plain autoescaping is not enough (the browser decodes the
  // attribute first). This returns HTML-escaped text as a normal string; autoescape then
  // escapes it a second time, and GLightbox ends up showing the name as plain text.
  // A leading "." is escaped too: GLightbox would treat such a description as a CSS selector.
  eleventyConfig.addFilter("cmLbText", (s) => esc(s).replace(/^\./, "&#46;"));
  eleventyConfig.addFilter("cmDriveInfo", (status, site) => driveInfo(status, site));

  // Where a file goes on Drive, as a breadcrumb:
  // {% cmDrivePath lang, di, "photos/2027 Spring Assembly", "booth.jpg" %}
  eleventyConfig.addShortcode("cmDrivePath", function (lang, di, folder, file = "") {
    const L = lang || "en";
    const d = di || {};
    const segs = [d.rootName || "A65_GV"];
    if (d.panel) segs.push(d.panel.name || d.panel.label);
    const target = String(folder || "").split("/").map((s) => s.trim()).filter(Boolean);
    // A <p> cannot carry an aria-label (screen readers ignore it), so the label is
    // visually hidden text at the start, and each chevron reads as "/".
    const sep = `<span class="cm-path-sep">${icon("chevron-right", "size-3.5")}<span class="sr-only"> / </span></span>`;
    const parts = segs.map((s) => `<span class="cm-path-seg">${icon("folder", "size-3.5")}<span>${esc(s)}</span></span>`);
    target.forEach((s, i) => parts.push(`<span class="cm-path-seg is-target">${icon(i === target.length - 1 && !file ? "folder-open" : "folder", "size-3.5")}<span>${esc(s)}</span></span>`));
    if (file) parts.push(`<span class="cm-path-file">${icon(/\.(jpe?g|png|heic|webp)$/i.test(file) ? "file-image" : "file-text", "size-3.5")}<span>${esc(file)}</span></span>`);
    return `<p class="cm-path"><span class="sr-only">${esc(t("committee.drive.path_aria", L))}: </span>${parts.join(sep)}</p>`;
  });

  // "Drive checked Sep 23, 2026 — nothing uploaded yet" (empty states only)
  eleventyConfig.addShortcode("cmDriveChecked", function (lang, di) {
    const L = lang || "en";
    const d = di || {};
    if (!d.checked) return "";
    const date = H.fmtDate(d.checked, L, "medium");
    const bad = d.ok === false;
    // data-lastmod="skip": the day the Drive was last read is not a change of the page (eleventy/lastmod.js)
    return `<p class="cm-checked${bad ? " is-warn" : ""}" data-lastmod="skip">${icon(bad ? "triangle-alert" : "circle-check", "size-4")}<span>${esc(t(bad ? "committee.drive.checked_problem" : "committee.drive.checked_empty", L, { date }))}</span></p>`;
  });

  // A monthly series (the CityWide booth …) by its next date: every date of it still to come after the first gets
  // `later: true`. Events must be in date order. /events/ lists every date as a card of its own since round 30 (no
  // "Show every monthly date" switch, no "Then …" line); `later` is what the places that name a series once read:
  // the page's structured data (eventLd: its next date only), "Save the date" (events.njk) and /photos/' "Next
  // chance for photos". A date the host moved (`seriesOf`: its own listing of a month the rule skips, or a dated
  // Drive flyer of the series — La Viña's workshop the week of Thanksgiving) is an event of its own, never a later date.
  eleventyConfig.addFilter("cmCollapseRecurring", (events) => {
    const first = new Set();
    for (const e of events || []) {
      if (!e || !e.recurring || e.past || !e.series) continue;
      if (first.has(e.series)) e.later = true;
      else first.add(e.series);
    }
    return events;
  });
  // /events/' months folded behind "Show 2028 dates (n)": {% set fold = upcoming | cmEventsFold %} (eventsFold, above:
  // the rest of the build's year is open, from November the next year too: eventsFoldFrom)
  eleventyConfig.addFilter("cmEventsFold", (events) => eventsFold(events));

  // Share your story (#workshop): the next `n` writing / recording workshops — from the same list
  // /events/ shows (normalizeEvents: Drive flyers, hand-written events, the GV/LV calendars), upcoming,
  // with a title like "Grapevine Writing Workshop" or "Taller de Grabación de La Viña" (the page
  // language's title or the original one). Each card links to the event's own card on /events/.
  eleventyConfig.addFilter("cmWorkshops", (items, site, lang, n = 3) =>
    normalizeEvents(EMPTY ? [] : items, site, lang, { monthsBack: 0, monthsAhead: 0 })
      .filter((e) => !e.past && !e.committee && (WORKSHOP_RE.test(e.title) || WORKSHOP_RE.test(e.item?.title || "")))
      .slice(0, n));

  // Next committee meeting as an event (for the pinned card & calendar buttons)
  eleventyConfig.addFilter("cmNextMeeting", (site, lang) => {
    const evs = normalizeEvents([], site, lang, { monthsBack: 0, monthsAhead: 14 });
    return evs.find((e) => e.committee && !e.past) || null;
  });
  // The guest speakers still to come — {% set spk = site | cmSpeakers(lang) %} → { list: [{ ymd, start, end, name,
  // position, topic, description }], plain } (meetingSpeakerDates): /meetings/' list, and each countdown's dates
  eleventyConfig.addFilter("cmSpeakers", (site, lang) => meetingSpeakerDates(site, lang));
  // "How the evening runs" — {{ site.meeting | cmEvening(lang) }} → { speaker: [{ key, at, about }], plain, until, end,
  // talkMin } (meetingEvening)
  eleventyConfig.addFilter("cmEvening", (m, lang) => meetingEvening(m, lang));
  // One of our monthly series from the settings (the Grapevine Meeting's section on /meetings/), with events.json's
  // dates where it has them — {{ site | cmSeriesNext("grapevine-meeting", lang, db.events.items) }} (seriesNext)
  eleventyConfig.addFilter("cmSeriesNext", (site, key, lang, items) => seriesNext(site, key, lang, EMPTY ? [] : items));
  // A series' first date while it is still ahead, as the words after its rule ("from January 6, 2027"; "" once the
  // day has come) — {{ gm.starts | cmSeriesFrom(lang) }} (seriesFrom)
  eleventyConfig.addFilter("cmSeriesFrom", (starts, lang) => seriesFrom(starts, lang));

  // Rule for the client-side countdown (same shape as GV.nextMeeting expects)
  // (a missing end = a 1-hour meeting, like everywhere else — see meetingEnd; a first date `starts` when the rule
  // has one — a recurring_events entry's, the Grapevine Meeting's)
  eleventyConfig.addFilter("cmRuleObj", (cfg) => {
    cfg = meetingCfg(cfg);
    return {
      weekday: WD[String(cfg.weekday || "wednesday").toLowerCase()] ?? 3,
      n: Number(cfg.week_of_month || 3),
      start: meetingStart(cfg),
      end: meetingEnd(cfg),
      skip: skipDates(cfg),
      ...(cfg.starts ? { starts: cfg.starts } : {}),
    };
  });

  // Accessible preview modal for Drive files (documents, flyers):
  // any element with data-cm-preview="<embed url>" opens it (see committee.js).
  // Uses the native <dialog> element (focus trap, Esc to close, inert page).
  // (round 50, a11y-1) The frame is out of the Tab order (tabindex="-1"): Google Drive's /preview keeps keyboard focus
  // inside its own frame once Tab enters it — Tab and Shift+Tab only cycle Drive's controls, and Escape goes to Drive,
  // so the dialog could never be left from the keyboard (WCAG 2.1.2). Tab now stays on Open (Download) and Close and
  // Escape closes; "Open" is the keyboard's way to Drive's full viewer. A mouse or a finger still uses the preview.
  // Open and Download show their words from 640px; on a phone (icons only: the title keeps the room) the words are
  // still there for screen readers (sr-only), so the link the dialog focuses first has a name — "Open" / "Abrir"
  // (it had none). The note under the preview shows Open's icon beside the word it names ({icon}), the picture a
  // phone shows. (round 54's review) Close is a 44px target (size-11; 40px until then: under the site's own rule on a
  // phone, where the viewer now opens from every event's flyer).
  eleventyConfig.addShortcode("cmPreviewDialog", function (lang) {
    const L = lang || "en";
    return `
<dialog id="cm-preview" class="cm-dialog" aria-labelledby="cm-preview-title">
  <div class="cm-dialog-inner">
    <div class="flex items-center gap-2 border-b border-line px-3 py-2.5 sm:px-4">
      <span class="hidden size-9 shrink-0 place-items-center rounded-lg bg-gv-soft text-gv sm:grid">${icon("eye", "size-4")}</span>
      <h2 id="cm-preview-title" class="min-w-0 flex-1 truncate font-display text-base font-semibold text-ink sm:text-lg">${esc(t("common.preview", L))}</h2>
      <a class="btn-secondary btn-sm" data-cm-open href="#" target="_blank" rel="noopener">${icon("external-link", "size-4")}<span class="sr-only sm:not-sr-only">${esc(t("common.open", L))}</span></a>
      <a class="btn-secondary btn-sm" data-cm-download href="#" rel="noopener" hidden>${icon("download", "size-4")}<span class="sr-only sm:not-sr-only">${esc(t("common.download", L))}</span></a>
      <button type="button" class="grid size-11 shrink-0 place-items-center rounded-full text-muted hover:bg-surface-2 hover:text-ink" data-cm-close aria-label="${esc(t("common.close", L))}">${icon("x", "size-5")}</button>
    </div>
    <div class="relative min-h-0 flex-1 bg-surface-2">
      <p class="cm-dialog-loading">${icon("loader-circle", "size-5 animate-spin")} ${esc(t("common.loading", L))}</p>
      <iframe class="relative size-full border-0" title="${esc(t("common.preview", L))}" tabindex="-1" allow="autoplay; fullscreen" referrerpolicy="no-referrer"></iframe>
    </div>
    <p class="border-t border-line px-4 py-2 text-xs text-faint">${esc(t("committee.preview.note", L)).replace("{icon}", icon("external-link", "inline size-3.5 align-[-0.15em]"))}</p>
  </div>
</dialog>`;
  });

  // "Subscribe to the calendar" card (the /events/ sidebar, #subscribe; /meetings/ links to it):
  // {% cmSubscribe lang, site %}
  // One row per calendar app (a disclosure: its subscribe button + how to set it up), then the
  // calendar address as its own full-width line with a "Copy calendar address" button, and the
  // other language's address (it wraps at any character, so it never widens the sidebar).
  // {% cmSubscribe lang, site, "deadlines" %}: the same card for the story deadlines calendar (/deadlines.ics —
  // eleventy/filters/monthly.js deadlinesIcs) under the deadlines on /contribute/ (#deadlines-calendar, an h3 in
  // that section; the three apps side by side from 768px): its own words, and under Google's and Apple's steps
  // how to keep the reminder its entries carry (Google Calendar ignores it; an iPhone removes it unless told not to).
  const SUBSCRIBE = {
    events: { path: "/events.ics", name: "committee.ics.name", eyebrow: "committee.sub.eyebrow", title: "committee.sub.title", text: "committee.sub.text" },
    deadlines: { path: "/deadlines.ics", name: "read.dlcal.name", eyebrow: "read.dlcal.eyebrow", title: "read.dlcal.title", text: "read.dlcal.text",
      id: "deadlines-calendar", h: "h3", wide: true, notes: { google: "read.dlcal.google_note", apple: "read.dlcal.apple_note" } },
  };
  eleventyConfig.addShortcode("cmSubscribe", function (lang, site, kind) {
    const L = lang || "en";
    const K = SUBSCRIBE[kind] || SUBSCRIBE.events;
    const other = L === "es" ? "en" : "es";
    const feed = siteAbs(site, localPath(K.path, L));
    const otherFeed = siteAbs(site, localPath(K.path, other));
    const webcal = feed.replace(/^https?:\/\//, "webcal://");
    const name = t(K.name, L);
    const gcal = "https://calendar.google.com/calendar/r?cid=" + encodeURIComponent(webcal);
    const outlook = "https://outlook.live.com/calendar/0/addfromweb?url=" + encodeURIComponent(feed) + "&name=" + encodeURIComponent(name);
    const ext = `<span class="sr-only"> (${esc(t("common.external", L))})</span>`;
    const rows = [
      { k: "google", ic: "calendar-plus", href: gcal, label: "Google Calendar", cls: "btn-primary" },
      { k: "apple", ic: "smartphone", href: webcal, label: t("committee.sub.apple", L), cls: "btn-secondary" },
      { k: "outlook", ic: "calendar", href: outlook, label: "Outlook", cls: "btn-secondary" },
    ];
    const h = K.h || "h2";
    const note = (k) => (K.notes && K.notes[k] ? `\n        <p>${esc(t(K.notes[k], L))}</p>` : "");
    return `
<div${K.id ? ` id="${K.id}"` : ""} class="card cm-subscribe relative overflow-hidden card-pad">
  <p class="eyebrow text-gv">${esc(t(K.eyebrow, L))}</p>
  <${h} class="card-h mt-2"><span>${icon("calendar-sync", "size-5")}</span>${esc(t(K.title, L))}</${h}>
  <p class="mt-2 text-sm leading-relaxed text-muted${K.wide ? " max-w-3xl" : ""}">${esc(t(K.text, L))}</p>
  <div class="mt-5 grid gap-2${K.wide ? " md:grid-cols-3 md:items-start" : ""}">
    ${rows.map((r) => `
    <details class="cm-howto">
      <summary>${icon(r.ic, "size-4 text-gv")} <span class="min-w-0 hyphens-auto [overflow-wrap:anywhere]">${esc(t(`committee.sub.howto_${r.k}`, L))}</span>${icon("chevron-down", "size-4 ml-auto opacity-60 cm-chev")}</summary>
      <div class="cm-howto-body">
        <a class="${r.cls} btn-sm w-full" href="${esc(r.href)}"${r.href.startsWith("http") ? ' target="_blank" rel="noopener"' : ""}>${icon(r.ic, "size-4")} ${esc(r.label)}${r.href.startsWith("http") ? ext : ""}</a>
        <p>${esc(t(`committee.sub.howto_${r.k}_text`, L))}</p>${note(r.k)}
      </div>
    </details>`).join("")}
  </div>
  <div class="mt-5 border-t border-line pt-5${K.wide ? " md:max-w-xl" : ""}">
    <p class="eyebrow">${esc(t("committee.sub.url_label", L))}</p>
    <p class="cm-feed-url mt-2" translate="no">${esc(feed)}</p>
    <button type="button" class="btn-secondary btn-sm mt-3 w-full" data-js-only data-copy="${esc(feed)}">${icon("copy", "size-4")} ${esc(t("committee.sub.copy_aria", L))}</button>
    <p class="mt-3 text-xs leading-relaxed text-muted">${esc(t("committee.sub.url_help", L))}</p>
    <p class="mt-2 text-xs leading-relaxed text-muted">${esc(t("committee.sub.other_lang", L))} <a class="link cm-feed-other" href="${esc(otherFeed)}" hreflang="${other}" translate="no">${esc(otherFeed.replace(/^https?:\/\//, ""))}</a></p>
  </div>
</div>`;
  });

  // Committee section sub-navigation: {% committeeNav lang, "events", db %} (the third argument, the page's db, is
  // accepted and not read: the bar holds the same words and links on every build).
  // Its tabs: Meetings (the top link), then the menu's Committee entries in the menu's order (src/_data/nav.js):
  // Events, Documents (round 41: the Library and the Portfolio in one page), Photos, Bulletin, Games (round 40: the hub
  // /games/, src/pages/games.njk), Tracker. The bar alone is on those seven pages, in both languages; a game's own
  // page (Bingo and every game under /games/) has it too since round 43 (owner: "to jump back to any other page from
  // committee pages"), with the games' bar under it: {% gamesNav %} below.
  // No counts on the tabs since the UX review of November 2026: "Photos 1160", "Events 17" were noise beside the
  // tab's own name, and counting them — photoAlbums() and documentTabs() over every Drive item, on each of the
  // pages that show the bar — took about 2.5 s of every build. The bar now depends only on the language and the
  // current tab, so each of its 14 versions (7 tabs × 2 languages) is made once per build and kept (navCache,
  // emptied before each build: an `npm start` rebuild after a change of the words gets the new ones).
  const navCache = new Map();
  eleventyConfig.on("eleventy.before", () => navCache.clear());
  /** One tab of the bars. on: "page" (the page you are on: its tab says aria-current="page"), "section" (the page you
   *  are on is under it: the tab stays a link and says aria-current="true" — a game's page is under Games), "" (neither). */
  const navTab = (href, ic, words, on) =>
    `<a href="${href}" class="cm-subnav-link${on === "page" ? " is-current" : on ? " is-section" : ""}"${on === "page" ? ' aria-current="page"' : on ? ' aria-current="true"' : ""}>${icon(ic, "size-4")}<span>${esc(words)}</span></a>`;
  /** The committee tabs, the current one's key marked `on`. */
  const committeeTabs = (L, current, on) => {
    const pages = [
      { key: "meetings", url: "/meetings/", icon: "calendar-clock" },
      { key: "events", url: "/events/", icon: "calendar-days" },
      // (round 41) Documents: the Library and the Portfolio in one page (src/pages/documents.njk)
      { key: "documents", url: "/documents/", icon: "folder-open" },
      { key: "photos", url: "/photos/", icon: "images" },
      { key: "bulletin", url: "/bulletin/", icon: "megaphone" },
      { key: "games", url: "/games/", icon: "dices" },
      { key: "tracker", url: "/tracker/", icon: "receipt" },
    ];
    return pages.map((p) => navTab(localPath(p.url, L), p.icon, t("committee.subnav." + p.key, L), p.key === current ? on : "")).join("");
  };
  eleventyConfig.addShortcode("committeeNav", function (lang, current) {
    const L = lang || "en";
    const key = L + " " + (current || "");
    if (navCache.has(key)) return navCache.get(key);
    // page-overlap (main.css): the pill bar lies over the hero's lower edge — the
    // shared "page start" for pages whose first block overlaps the hero. The bar (.cm-subnav) keeps
    // its frame; its inside scrolls sideways on a phone, with a fade on the side that has more
    // tabs (app.js, on every page — the Games hub loads no committee.js — marks it .is-overflow / .at-start /
    // .at-end, and brings the current tab to the middle of the bar, with its neighbours in view on both sides).
    // On paper the whole bar is left out (.cm-subnav-bar: committee.css, which main.css imports for every page).
    const html = `<nav class="cm-subnav-bar container-page page-overlap" aria-label="${esc(t("committee.subnav.aria", L))}"><div class="cm-subnav"><div class="cm-subnav-scroll">${committeeTabs(L, current, "page")}</div></div></nav>`;
    navCache.set(key, html);
    return html;
  });

  // The two bars of a game's own page (round 43): {% gamesNav lang, "word-search", games.shown %} right after its hero,
  // on the six games' pages in both languages — the committee bar above (Games marked as the section you are in: a
  // game's page is under /games/, so the tab is still a way back to it) and, in the same frame, the games' bar: "All
  // games" (the hub), then every game the hub shows (games.shown, src/_data/games.js, in the hub's order), each by its
  // short name — games.list.<key>.name, or its `tab` words when that is too long for a tab —, the page's own with
  // aria-current="page". Two <nav>s, each with its own name; one component to look at (committee.css .cm-subnav.is-two):
  // each row scrolls sideways on its own where it does not fit, with the same fades, and app.js (centerSubnav) brings
  // each one's current tab into view. The hub /games/ keeps the committee bar alone (its cards are the games). Not on
  // paper (.cm-subnav-bar), and not in a game's presentation view or full screen (they cover the page).
  eleventyConfig.addShortcode("gamesNav", function (lang, slug, shown) {
    const L = lang || "en";
    const key = L + " games " + slug;
    if (navCache.has(key)) return navCache.get(key);
    const games = (Array.isArray(shown) ? shown : []).map((g) => navTab(localPath(g.url, L), g.icon, t(g.tab || "games.list." + g.key + ".name", L), g.slug === slug ? "page" : ""));
    const row = (cls, label, tabs) => `<nav class="cm-subnav-row${cls}" aria-label="${esc(label)}"><div class="cm-subnav-scroll">${tabs}</div></nav>`;
    const html = `<div class="cm-subnav-bar container-page page-overlap"><div class="cm-subnav is-two">${row("", t("committee.subnav.aria", L), committeeTabs(L, "games", "section"))}${row(" is-games", t("games.subnav.aria", L), navTab(localPath("/games/", L), "dices", t("games.subnav.all", L), "") + games.join(""))}</div></div>`;
    navCache.set(key, html);
    return html;
  });
}
