// Eleventy filters for the media area: /listen/ (podcasts), /watch/ (YouTube),
// /instagram/ and the JSON indexes written by src/pages/media-index.11ty.js.
//
// Everything here is defensive: the daily sync may deliver partial items
// (missing extra, dates, images…) and the pages must still build.
//
// What the pages read from data/site/*.json (see docs/DATA_SCHEMA.md §5):
//   episodes.json  items + `shows`     [{key, name, image, i18n.description, apple, spotify, …}]
//   videos.json    items + `playlists` [{id, title, lang, count, url, i18n.title}]
//   instagram.json items + `profiles`  {gv: {username, full_name, followers, posts, avatar}, lv: …}
//
// QA / development hooks (never set these in the GitHub workflow):
//   MEDIA_EMPTY=1          → media pages render as if nothing was synced yet
//   MEDIA_DATA_DIR=<dir>   → read <dir>/episodes.json, videos.json, instagram.json
//                            instead of data/site (for stress-testing big lists)
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { scriptJson } from "../script-json.js";
import { buildWarning } from "../build-warnings.js";
import { TZ } from "../../eleventy.config.js"; // the site's time zone (config/site.yml site.timezone)
import { ymdOf } from "../central-time.js"; // an instant's Central day (the site's one way)

const require = createRequire(import.meta.url);

/* How many items the pages render on the server (no-JS / SEO). The rest is
   loaded from the JSON index by assets/js/media.js ("Load more"). Keep in sync
   with PAGE in media.js. Watch's grid shows as many of them as fill its rows (round
   43): all 24 in one to four columns, 20 in five (watch.njk; areas/media.css's rule
   for five columns counts on 24: a test compares them). */
export const MEDIA_SSR = 24;

/* Titles arrive clean from the sync ("Gated Communities [Season 11, Episode 12]" /
   "Comunidades cerradas [Temporada 11, Episodio 12]"); the numbering is shown as
   a localized badge, so the bracket is removed from the display title. */
const SE_SUFFIX = /\s*[\[(]\s*(?:season|temporada)\s*\d+\s*[,;.·-]?\s*(?:episode|episodio|ep\.?)\s*\d+\s*[\])]\s*$/i;
const ONE_SUFFIX = /\s*[\[(]\s*(?:season|temporada|episode|episodio)\s*\d+\s*[\])]\s*$/i;
const PODCAST_TITLE = /[\[(]\s*(?:season|temporada)\s*(\d+)\s*[,;.·-]?\s*(?:episode|episodio)\s*(\d+)\s*[\])]/i;
/* The numbering without brackets ("<name> - Temporada 1, episodio 2", "<name>: Episodio 2", "<name> #2"): only taken off a
   weekly open meeting's title that is its show's name (extra.generic_title — scripts/sync/podcasts.py _SE_LOOSE_TAIL_RE) */
const LOOSE_TAIL = /(?:\s*[-–—:|,·]\s*|\s+)(?:(?:season|temporada)\s*\d+\s*[,;.·-]?\s*)?(?:episode|episodio|ep\.?|#)\s*\d+\s*$/i;
const WEEKLY_OPEN = /weekly\s+open|reuni[oó]n\s+abierta\s+semanal|open\s+aa\s+meeting/i;
/* "Grapevine Weekly Open AA Meeting, September 16, 2026" → "Meeting of September 16, 2026"
   (the show is already shown as a badge next to the title). */
const WO_PREFIXES = ["Grapevine Weekly Open AA Meeting", "Grapevine Weekly Open Meeting", "Grapevine Weekly Open"];
/* The two weekly open meetings a show can record (config sources.podcasts[].weekly_open; data/site/weekly_open.json
   `source`): the Grapevine Weekly Open (Wednesdays, English) and La Viña's Reunión Abierta (Thursdays, Spanish).
   Each has its own short label (a row's badge, a video's): media.show_short_weekly / media.show_short_weekly_lv. */
const MEETINGS = ["grapevine", "lavina"];
const MEETING_LABEL = { grapevine: "media.show_short_weekly", lavina: "media.show_short_weekly_lv" };
/* The language a meeting's label is written in when it is not the page's: the Grapevine Weekly Open keeps its English
   name on /es/ too (lang="en" there); La Viña's is translated. */
const MEETING_LABEL_LANG = { grapevine: "en" };
const isYmd = (v) => /^\d{4}-\d{2}-\d{2}$/.test(String(v || ""));
/* An episode's day in the site's time zone (YYYY-MM-DD) — episodeOrder */
function dayOf(v) {
  const t = toTime(v); // (a bare date is its own day: toTime reads it as noon UTC)
  return t ? ymdOf(t, TZ) : "";
}

/** The lang attribute a meeting's label needs on a page in `lang` ("en" for the Grapevine Weekly Open's on /es/),
    "" when it is in the page's language. */
function meetingLabelLang(meeting, lang) {
  const own = MEETING_LABEL_LANG[meeting] || "";
  return own && own !== lang ? own : "";
}

/** The weekly open meeting a show records: its config `weekly_open`, else (a show set up before that setting) the
    Grapevine Weekly Open's key "wo", or a name like a weekly open meeting's (WEEKLY_OPEN) — La Viña's when the show
    is in Spanish. "" for any other show. */
function showMeeting(s) {
  const own = String((s && s.weekly_open) || "").trim().toLowerCase();
  if (MEETINGS.includes(own)) return own;
  const key = String((s && s.key) || ""), name = String((s && (s.name || s.title)) || "");
  if (key !== "wo" && !WEEKLY_OPEN.test(name)) return "";
  return String((s && (s.lang || s.language)) || "").toLowerCase().startsWith("es") ? "lavina" : "grapevine";
}

/** A show's language ("en" | "es" | …, two letters): its config `lang` first (a feed can say the wrong one: La Viña's
    Spanish open meeting declares <language>en</language>), else what episodes.json says of the show, else its newest
    episode's — showList, mediaShowLang. */
function showLangOf(cfg, s, latest) {
  return String((cfg && cfg.lang) || (s && (s.lang || s.language)) || (latest && latest.lang) || "en").toLowerCase().slice(0, 2);
}

/** The weekly open meeting an episode or a video records ("grapevine" | "lavina" | ""): an episode's extra.weekly_open
    (the sync copies its show's setting), else its show's name; a video of the "weekly" kind is La Viña's when it is
    La Viña's (category "lv") or in Spanish. */
function itemMeeting(item) {
  if (!item) return "";
  const x = item.extra || {};
  if (item.kind === "episode") {
    const own = String(x.weekly_open || "").toLowerCase();
    if (MEETINGS.includes(own)) return own;
    return showMeeting({ key: x.show || item.category, name: x.show_name, lang: item.lang });
  }
  if (videoKind(item) !== "weekly") return "";
  return item.category === "lv" || item.lang === "es" ? "lavina" : "grapevine";
}
const IG_GENERIC_TITLE = /^\s*(?:aa\s+grapevine|la\s+vi[ñn]a)\s*[—–-]\s*instagram\s*$/i;
const LOCALES = { en: "en-US", es: "es-US" };
/* A Spanish playlist needs at least this many videos that are not Shorts to be listed with La Viña's spoken
   stories on /listen/ (mediaSpanishStories): fewer are the apps' how-tos and one-offs. */
const SPOKEN_MIN = 3;

function toTime(v) {
  if (!v) return 0;
  const s = typeof v === "string" && /^\d{4}-\d{2}-\d{2}$/.test(v) ? v + "T12:00:00Z" : v;
  const t = new Date(s).getTime();
  return Number.isFinite(t) ? t : 0;
}

/* MEDIA_DATA_DIR: the whole site file (items + envelope keys) or null. */
function readOverride(name) {
  const dir = process.env.MEDIA_DATA_DIR;
  if (!dir) return null;
  try {
    const data = JSON.parse(fs.readFileSync(path.join(dir, `${name}.json`), "utf8"));
    return data && typeof data === "object" ? data : null;
  } catch (e) {
    console.warn(`[media] MEDIA_DATA_DIR: could not read ${name}.json: ${e.message}`);
    return null;
  }
}
function fileOf(dbFile, name) {
  if (process.env.MEDIA_EMPTY) return {};
  return readOverride(name) || (dbFile && typeof dbFile === "object" ? dbFile : {});
}

/** Published items of a db file, newest first, with deleted ("gone") items and
    duplicates removed (videos by YouTube id — list keys in media.js must be unique). */
function mediaItems(dbFile, name) {
  const f = fileOf(dbFile, name);
  const raw = Array.isArray(f.items) ? f.items : [];
  const seen = new Set();
  return raw
    .filter((i) => i && typeof i === "object" && i.status !== "gone" && i.id)
    .map((i) => ({ ...i, extra: i.extra || {} }))
    // newest publish date first; items with an unknown date go last (their
    // first_seen is just "when the bot noticed them", not a publish date)
    .sort((a, b) => toTime(b.date) - toTime(a.date) || toTime(b.first_seen) - toTime(a.first_seen))
    .filter((i) => {
      const key = name === "videos" ? i.extra.video_id || String(i.id).replace(/^yt:/, "") : i.id;
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
}

/** Episodes (mediaItems, newest first) in /listen/'s order for a page in `lang`: by day (the site's time zone), and
    among one day's episodes the page's language first, then the newest, then config order (sources.podcasts — the
    first show is Home's featured one). So far AA Grapevine's Podcast and La Viña's open meeting both came out on
    Mondays at 00:15 Eastern: on such a day /listen/'s "Latest episode" (the list's first — media.js epAt(0)) is AA
    Grapevine's on /listen/ and La Viña's on /es/listen/, never whichever the bot happened to notice last. The same
    order for the server-rendered rows and /episodes-index.json (+ /es/), which the page's "Newest first" list follows.
    Undated episodes stay last, in the order they came. */
function episodeOrder(items, cfgShows, lang) {
  const rank = new Map((cfgShows || []).filter((s) => s && s.key).map((s, n) => [String(s.key), n]));
  const keyOf = (i) => String((i.extra && i.extra.show) || i.category || "");
  return (items || [])
    .map((it, n) => ({ it, n, d: dayOf(it.date), t: toTime(it.date), l: it.lang === lang ? 0 : 1, r: rank.has(keyOf(it)) ? rank.get(keyOf(it)) : rank.size }))
    .sort((a, b) => {
      if (!a.d || !b.d) return (a.d ? 0 : 1) - (b.d ? 0 : 1) || a.n - b.n;
      return (a.d < b.d ? 1 : a.d > b.d ? -1 : 0) || a.l - b.l || b.t - a.t || a.r - b.r || a.n - b.n;
    })
    .map((x) => x.it);
}

function num(v) {
  const n = parseInt(String(v ?? "").replace(/[^\d]/g, ""), 10);
  return Number.isFinite(n) ? n : null;
}

/** Season/episode numbers: from extra (podcasts, podcast videos) or the ORIGINAL title. */
function seOf(item) {
  const x = (item && item.extra) || {};
  let se = num(x.season), ep = num(x.episode);
  if (se === null && ep === null) {
    const m = PODCAST_TITLE.exec(String((item && item.title) || ""));
    if (m) { se = num(m[1]); ep = num(m[2]); }
  }
  return { se, ep };
}

/** Remove the numbering bracket. Defensive fallback for a numbered item whose
    (translated) title ends in some other bracket that carries the SAME numbers,
    e.g. a mangled "[septiembre 11, Episodio 12]" — never strips "(Part 2)" of E5. */
function stripNumbering(t, se = null, ep = null) {
  const orig = String(t || "").trim();
  let s = orig.replace(SE_SUFFIX, "").replace(ONE_SUFFIX, "");
  if (s === orig && (se !== null || ep !== null)) {
    const m = /\s*[\[(]([^\[\]()]{1,60})[\])]\s*$/.exec(orig);
    if (m) {
      const nums = (m[1].match(/\d+/g) || []).map(Number);
      if (nums.length <= 3 && (ep === null || nums.includes(ep)) && (se === null || nums.includes(se))) s = orig.slice(0, m.index);
    }
  }
  s = s.trim();
  return s || orig;
}

function escapeRe(s) { return String(s).replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }

/* ------------------------------------------------------------------ ALL-CAPS
   A few channel playlists/titles are written in capitals ("UN DIA A LA VEZ",
   "STAYING SOBER"). Shown as "Un dia a la vez" / "Staying Sober"; acronyms and
   brand names keep their spelling. Only multi-word, all-capital strings change. */
const KEEP_UPPER = new Set(["AA", "ASL", "GVR", "RLV", "CTM", "ICYPAA", "EURYPAA", "YPAA", "NETA", "USA", "EE.UU", "TV", "PDF", "SOS", "II", "III", "IV"]);
const SMALL_EN = new Set(["a", "an", "and", "as", "at", "but", "by", "for", "from", "in", "into", "of", "on", "or", "the", "to", "with"]);
const BRANDS = [[/\bgrapevine\b/gi, "Grapevine"], [/\bla viña\b/gi, "La Viña"], [/\bla vina\b/gi, "La Viña"], [/\bzoom\b/gi, "Zoom"]];
function cap(w) { return w.replace(/^([^\p{L}]*)(\p{L})/u, (m, a, b) => a + b.toLocaleUpperCase()); }
function softCaps(s, lang = "en") {
  s = String(s || "");
  const letters = s.replace(/[^\p{L}]/gu, "");
  const words = s.split(/\s+/).filter((w) => w.replace(/[^\p{L}]/gu, "").length >= 2);
  if (letters.length < 6 || words.length < 2 || letters !== letters.toLocaleUpperCase() || letters === letters.toLocaleLowerCase()) return s;
  const loc = lang === "es" ? "es" : "en";
  let first = true, afterColon = false;
  const out = s.split(/(\s+)/).map((w) => {
    if (!w || /^\s+$/.test(w)) return w;
    const core = w.replace(/[^\p{L}.]/gu, "").replace(/\.$/, "");
    const poss = /^(.*?)([’']S)([^\p{L}]*)$/u.exec(w);
    let r;
    if (KEEP_UPPER.has(core) || /\d/.test(w)) r = w;
    else if (poss && KEEP_UPPER.has(poss[1].replace(/[^\p{L}]/gu, ""))) r = poss[1] + poss[2].toLowerCase() + poss[3];
    else {
      const lower = w.toLocaleLowerCase(loc);
      if (first || afterColon) r = cap(lower);
      else if (loc === "es") r = lower;
      else r = SMALL_EN.has(lower.replace(/[^\p{L}]/gu, "")) ? lower : cap(lower);
    }
    first = false;
    afterColon = /[:\-–—]$/.test(w);
    return r;
  }).join("");
  return BRANDS.reduce((acc, [re, v]) => acc.replace(re, v), out);
}

/** Video "type" used by the Watch filters ("video" | "short" | "weekly" | "podcast"; also Home's video strip, which
    picks from Watch's default kinds first: eleventy/filters/home.js homeVideos). */
export function videoKind(item) {
  const x = (item && item.extra) || {};
  if (x.is_short) return "short";
  const title = String(item.title || "");
  const lists = (x.playlists || []).join(" | ");
  if (WEEKLY_OPEN.test(title) || (!PODCAST_TITLE.test(title) && WEEKLY_OPEN.test(lists))) return "weekly";
  if (PODCAST_TITLE.test(title) || /podcast/i.test(lists)) return "podcast";
  return "video";
}
/** A playlist that is the same thing as a type chip (Weekly Open / Podcast). */
function isKindPlaylist(title) { return WEEKLY_OPEN.test(String(title || "")) || /podcast/i.test(String(title || "")); }
/** …and which kind it is ("weekly" | "podcast" | ""): a Watch address naming that playlist (/watch/?pl=<its id>)
    shows that kind's chip alone (media.js videoPage readUrl). Same order of tests as videoKind. */
function playlistKind(title) {
  const t = String(title || "");
  return WEEKLY_OPEN.test(t) ? "weekly" : /podcast/i.test(t) ? "podcast" : "";
}

/* ------------------------------------------------------------------ WATCH's filters (round 41)
   The owner, 2026-12-01: "On watch page lets not show weekly open meetings and podcasts that are in youtube video
   form … they can be filtered out by default, and so user can see them if they want by deselecting those filter."
   So /watch/ has a "Show" row of four toggle chips, one per kind (videoKind's four values, in this order), and shows
   the stories and the ASL shares (kind "video") and the Shorts by default; the weekly open meetings' recordings and
   the podcast's episodes — each with its own home, /meetings/ and /listen/ — are one tap away. Everything the page
   says on the server (its 24 cards, "Showing 24 of N" — 20 on a wide screen, round 43 —, the chips' and the menus' counts, the "Latest video") is of
   that default view; /videos-index.json keeps every video, so any other choice is made in the browser.
   KEEP IN SYNC with KINDS / DEFAULT_KINDS / lenOf in src/assets/js/media.js (a test compares them). */
export const WATCH_KINDS = ["video", "short", "weekly", "podcast"];
export const WATCH_DEFAULT_KINDS = ["video", "short"];
/** Watch's Length menu: "short" under 5 minutes, "medium" 5 to 20 minutes, "long" over 20 minutes; "" when the
    length is unknown (the sync could not read it) — such a video is only in "Any length". */
function lenBucket(sec) {
  const s = Math.round(Number(sec) || 0);
  if (s <= 0) return "";
  return s < 300 ? "short" : s <= 1200 ? "medium" : "long";
}
/** The year a video came out, in the site's time zone (as its card's date reads): "2026", "" when undated. Its date
    is the compact JSON's `d` (date, else first_seen). */
function videoYear(item) {
  return dayOf((item && (item.date || item.first_seen)) || "").slice(0, 4);
}
/** A video's playlists as indexes into `pls` (mediaPlaylists), the Weekly Open / Podcast ones left out (the chips
    are those): the compact JSON's `p`, the Playlist menu's counts. */
function playlistIndexes(item, pls) {
  const out = [];
  for (const n of (item && item.extra && item.extra.playlists) || []) {
    const p = (pls || []).find((q) => q.orig === n);
    if (p && !p.kind && !out.includes(p.i)) out.push(p.i);
  }
  return out;
}
/** Counts of a list of videos for Watch's filters: { k: by kind, c: by language bucket (videoLang), y: by year,
    len: by length, p: by playlist index } — keys with no video are left out. */
function watchFacets(items, pls) {
  const out = { k: {}, c: {}, y: {}, len: {}, p: {} };
  const bump = (o, key) => { if (key !== "" && key != null) o[key] = (o[key] || 0) + 1; };
  for (const i of items || []) {
    bump(out.k, videoKind(i));
    bump(out.c, videoLang(i));
    bump(out.y, videoYear(i));
    bump(out.len, lenBucket(i.extra && i.extra.duration_sec));
    for (const n of playlistIndexes(i, pls)) bump(out.p, n);
  }
  return out;
}
/** Counts of a list of videos by language, year and length together: { "lv|2019|short": 3, … } (an unknown year or
    length is ""). Watch's byKind.j (round 41 review): while the full list loads, the room a list filtered by two or
    three of those can have — the count of each alone (c, y, len) only bounds it (Spanish and 2019: 20 cards' room
    held for 1). */
function watchJoint(items) {
  const out = {};
  for (const i of items || []) {
    const key = [videoLang(i), videoYear(i) || "", lenBucket(i.extra && i.extra.duration_sec) || ""].join("|");
    out[key] = (out[key] || 0) + 1;
  }
  return out;
}

/** A weekly open meeting's episode that its feed calls only by its show's name (extra.generic_title — La Viña's), with
    its meeting's date (extra.meeting_date): { label, date } — the i18n key of its meeting's short name and the date
    (YYYY-MM-DD) — for a title that says both where no badge names the show ("La Viña Open Meeting, November 5, 2026":
    the RSS feed, the search index). null for every other item. */
export function meetingTitleParts(item) {
  const x = (item && item.extra) || {};
  if (!item || item.kind !== "episode" || x.generic_title !== true || !isYmd(x.meeting_date)) return null;
  const meeting = itemMeeting(item);
  return MEETING_LABEL[meeting] ? { label: MEETING_LABEL[meeting], date: x.meeting_date } : null;
}

/** Video language bucket: prefer the category from the sync (gv/lv), else the detected language. */
function videoLang(item) {
  if (item.category === "lv" || item.category === "gv") return item.category;
  return item.lang === "es" ? "lv" : "gv";
}

/** Human duration: "32 min", "1 h 05 min". Empty when unknown. */
function minutes(sec) {
  sec = Math.round(Number(sec) || 0);
  if (sec <= 0) return "";
  const m = Math.max(1, Math.round(sec / 60));
  if (m < 60) return `${m} min`;
  return `${Math.floor(m / 60)} h ${String(m % 60).padStart(2, "0")} min`;
}

function safeUrl(u, fallback = "#") {
  const s = String(u || "").trim();
  return /^(https?:\/\/|\/(?!\/))/i.test(s) ? s : fallback;
}

/* ------------------------------------------------------------------ icons
   Icons repeated in every list row/card (24+ times per page) come from ONE
   inline SVG sprite per page ({% mediaSprite %}) and are referenced with
   {% micon "play", "size-4" %} → <svg><use href="#mi-play"/></svg>.
   Saves ~100 KB of HTML per page vs. inlining each SVG. Other icons keep
   using the shared {% icon %} shortcode. */
const SPRITE_ICONS = ["play", "pause", "loader-circle", "clock-3", "check", "chevron-down", "languages", "headphones",
  "grapes", "users", "smartphone", "list-video", "arrow-up-right", "square-play", "x", "clapperboard", "gallery-horizontal-end", "instagram",
  "share-2", "link"];
let spriteCache = null;
function sprite() {
  if (spriteCache) return spriteCache;
  let lucideDir = "";
  try { lucideDir = path.join(path.dirname(require.resolve("lucide-static/package.json")), "icons"); } catch (e) { /* not installed */ }
  const parts = [];
  for (const name of SPRITE_ICONS) {
    const local = path.join("src/_includes/icons", `${name}.svg`);
    const file = fs.existsSync(local) ? local : path.join(lucideDir, `${name}.svg`);
    if (!fs.existsSync(file)) { buildWarning("media", `sprite: missing icon ${name}`); continue; }
    const svg = fs.readFileSync(file, "utf8").replace(/<!--.*?-->/gs, "");
    const inner = (svg.match(/<svg[^>]*>([\s\S]*)<\/svg>/) || [])[1] || "";
    const sw = (svg.match(/stroke-width="([\d.]+)"/) || [])[1] || "2";
    parts.push(`<symbol id="mi-${name}" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round">${inner.trim()}</g></symbol>`);
  }
  spriteCache = `<svg xmlns="http://www.w3.org/2000/svg" style="position:absolute;width:0;height:0;overflow:hidden" aria-hidden="true" focusable="false">${parts.join("")}</svg>`;
  return spriteCache;
}
function micon(name, cls = "size-5", label = "") {
  if (!SPRITE_ICONS.includes(name)) buildWarning("media", `micon: "${name}" is not in SPRITE_ICONS`);
  const a11y = label ? `role="img" aria-label="${String(label).replace(/"/g, "&quot;")}"` : `aria-hidden="true" focusable="false"`;
  return `<svg class="icon ${cls}" ${a11y}><use href="#mi-${name}"/></svg>`;
}

/** JSON that is safe inside <script type="application/json"> and HTML attributes (the shared serializer). */
const safeJson = scriptJson;

export default function (eleventyConfig, helpers) {
  const { translateKey, pickLang } = helpers;
  const tx = (item, field, lang) => String(pickLang(item, field, lang) || "");
  const machine = (item, lang) => !!(item && Array.isArray(item.machine) && item.machine.includes(lang));

  /* ------------------------------------------------------------ titles */

  /** "Grapevine Weekly Open AA Meeting, September 16, 2026" → "Meeting of September 16, 2026" → { t, made }: `made`
      when the words are the site's own short form ("Meeting of …"), no longer the title's. */
  function stripShowPrefix(t, prefixes, lang) {
    for (const p of prefixes) {
      if (!p || p.length < 6) continue;
      const m = new RegExp("^\\s*" + escapeRe(p) + "\\s*[,:–—-]\\s*", "i").exec(t);
      if (!m) continue;
      const rest = t.slice(m[0].length).trim();
      if (rest.length < 3) return { t, made: false };
      if (WEEKLY_OPEN.test(p) && /\b(?:19|20)\d{2}\b/.test(rest) && rest.length <= 40) return { t: translateKey("media.meeting_of", lang, { date: rest }), made: true };
      return { t: rest, made: false };
    }
    return { t, made: false };
  }

  /** Display title in the page language: numbering bracket and show-name prefix removed → { t, made, dated } (made:
      the site's own short form, stripShowPrefix; dated: that form is "Meeting of <the meeting's date>", so a row that
      shows it needs no date of its own). A weekly open meeting's episode whose title is only its show's name
      (extra.generic_title — La Viña's "<show name> [Temporada 1, episodio 1]", scripts/sync/podcasts.py) is called by
      its meeting's date (extra.meeting_date, from its description): "Meeting of November 5, 2026" / "Reunión del 5 de
      noviembre de 2026", as the Grapevine Weekly Open's are; without a date, "<title>, episode 1". */
  function titleOf(item, lang) {
    if (!item) return { t: "", made: false, dated: false };
    const { se, ep } = seOf(item);
    const x = item.extra || {};
    let r = { t: stripNumbering(tx(item, "title", lang), se, ep), made: false };
    const weekly = item.kind === "episode" ? !!itemMeeting(item) : videoKind(item) === "weekly";
    if (weekly && item.kind === "episode" && x.generic_title === true) {
      if (isYmd(x.meeting_date)) return { t: translateKey("media.meeting_of", lang, { date: helpers.fmtDate(x.meeting_date, lang, "medium") }), made: true, dated: true };
      if (ep !== null) return { t: translateKey("media.title_ep", lang, { t: softCaps(r.t.replace(LOOSE_TAIL, "").trim() || r.t, lang), e: ep }), made: true, dated: false };
    }
    if (weekly) r = stripShowPrefix(r.t, [x.show_name, ...WO_PREFIXES], lang);
    // (stripShowPrefix's only short form is "Meeting of <date>")
    return { t: softCaps(r.t, lang), made: r.made, dated: r.made };
  }
  function displayTitle(item, lang) { return titleOf(item, lang).t; }
  /** The title as its maker published it (the item's own language, cleaned the same way) — what a Share button sends
      with the official link: never our translation, which the message could not mark as one. A short form the site
      wrote itself ("Meeting of October 7, 2026" for a Weekly Open meeting) is nobody's published title: then it is
      the title the page shows, in the page's language ("Reunión del 7 de octubre de 2026" on /es/). */
  function origTitle(item, lang) {
    const own = item && (item.lang === "en" || item.lang === "es") ? item.lang : lang;
    const o = titleOf(item, own);
    return o.made ? displayTitle(item, lang) : o.t;
  }

  /* ------------------------------------------------------------ podcasts */

  function showKeyOf(i) { return (i && i.extra && i.extra.show) || (i && i.category) || "gv"; }

  /** Short label for a show badge: its weekly open meeting's ("Grapevine Weekly Open" / "La Viña Open Meeting"),
      else its name. */
  function showShort(key, name, lang, meeting = "") {
    if (MEETING_LABEL[meeting]) return translateKey(MEETING_LABEL[meeting], lang);
    return String(name || key || "");
  }

  /** Shows in config order, merged from episodes.json `shows`, config sources.podcasts
      and the items themselves. Only shows that have at least one episode. Each one's `lang` is the config's `lang`
      first (a feed can say the wrong one), else the language its texts are translated from, else its feed's;
      `meeting` the weekly open meeting it records (showMeeting) and `weekly` whether it records one; `shortLang` the
      language its `short` label is written in (a lang attribute where it is not the page's). */
  function showList(epFile, cfgShows, items, lang) {
    const f = fileOf(epFile, "episodes");
    const env = Array.isArray(f.shows) ? f.shows : f.shows && typeof f.shows === "object" ? Object.values(f.shows) : [];
    const byKey = new Map();
    const cfgByKey = new Map((cfgShows || []).filter((s) => s && s.key).map((s) => [s.key, s]));
    // envelope first (has i18n + artwork), config fills whatever the envelope lacks
    const add = (s) => {
      if (!s || !s.key) return;
      const cur = byKey.get(s.key) || {};
      for (const [k, v] of Object.entries(s)) if (cur[k] === undefined || cur[k] === null || cur[k] === "") cur[k] = v;
      byKey.set(s.key, cur);
    };
    env.forEach(add);
    (cfgShows || []).forEach(add);
    const groups = new Map();
    for (const i of items || []) {
      const k = showKeyOf(i);
      if (!groups.has(k)) groups.set(k, []);
      groups.get(k).push(i);
      if (!byKey.has(k)) byKey.set(k, { key: k, name: (i.extra && i.extra.show_name) || k });
    }
    const out = [];
    for (const [key, s] of byKey) {
      const eps = groups.get(key) || [];
      if (!eps.length) continue;
      const latest = eps[0];
      const seasons = new Map();
      for (const e of eps) { const n = num(e.extra && e.extra.season); if (n !== null) seasons.set(n, (seasons.get(n) || 0) + 1); }
      const x = latest.extra || {};
      const name = s.name || s.title || x.show_name || key;
      const image = safeUrl(s.thumb, "") || safeUrl(s.image, "") || imageFor(eps);
      const cfg = cfgByKey.get(key) || {};
      const sLang = showLangOf(cfg, s, latest);
      const meeting = showMeeting({ ...s, weekly_open: cfg.weekly_open || s.weekly_open || x.weekly_open, name, lang: sLang });
      const showLang = sLang === "es" ? "es" : "en";
      out.push({
        key,
        name,
        lang: showLang,
        meeting,
        short: showShort(key, name, lang, meeting),
        // a meeting's label is ours (in the page's language, the Grapevine Weekly Open's always English); a name, the show's
        shortLang: meeting ? meetingLabelLang(meeting, lang) || lang : showLang,
        weekly: !!meeting,
        desc: s.i18n ? tx(s, "description", lang) : String(s.description || ""),
        descMachine: machine(s, lang),
        image,
        web: safeUrl(s.web || x.show_web, ""),
        apple: safeUrl(s.apple || x.apple, ""),
        spotify: safeUrl(s.spotify || x.spotify, ""),
        amazon: safeUrl(s.amazon || x.amazon, ""),
        feed: safeUrl(s.feed, ""),
        count: eps.length,
        seasons: [...seasons.entries()].sort((a, b) => b[0] - a[0]).map(([k, count]) => ({ key: String(k), count })),
        latest,
      });
    }
    return out;
  }

  /** Most common artwork of a list of episodes. */
  function imageFor(eps) {
    const c = new Map();
    for (const e of eps) { const a = (e.extra && e.extra.thumb) || e.image; if (a) c.set(a, (c.get(a) || 0) + 1); }
    const best = [...c.entries()].sort((a, b) => b[1] - a[1])[0];
    return best ? safeUrl(best[0], "") : "";
  }

  /** {gv: {name, short, i}} for media.js (mini-player subtitle, row badges, artwork fallback). */
  function showsMeta(shows) {
    const out = {};
    // sl: the language of its short label (media.js badgeLang: a lang attribute where it is not the page's)
    for (const s of shows) out[s.key] = { name: s.name, short: s.short, sl: s.shortLang || null, i: s.image || null };
    return out;
  }

  /** Episode page (Captivate player page) — extra.link is only the show's generic page. */
  function episodePage(item) {
    const x = item.extra || {};
    return safeUrl(item.url, "") || safeUrl(x.player_url, "") || safeUrl(x.link, "") || safeUrl(x.show_web, "");
  }

  function epCompact(item, lang, shows) {
    const x = item.extra || {};
    const show = showKeyOf(item);
    const { se, ep } = seOf(item);
    const meta = shows.find((s) => s.key === show);
    const o = {
      id: item.id,
      t: displayTitle(item, lang),
      s: tx(item, "summary", lang),
      d: item.date || item.first_seen || null,
      du: Math.round(Number(x.duration_sec) || 0) || null,
      se,
      ep,
      a: safeUrl(x.audio_url, null),
      sh: show,
      l: item.lang || "und",
      u: episodePage(item) || null,
    };
    const art = (item.extra && item.extra.thumb) || item.image;
    if (art && (!meta || art !== meta.image)) o.i = safeUrl(art, null);
    if (Number(x.audio_bytes) > 0) o.b = Math.round(Number(x.audio_bytes)); // audio file size — shown while Data saver is on (pwa.js)
    if (item.is_new) o.n = 1;
    if (machine(item, lang)) o.m = 1;
    // (since round 50, finders-6) the title as its show published it, where the row shows ours (a translation:
    // "Serenidad en la calamidad" on /es/listen/) — what the podcast apps show, so Listen's search finds it too
    const ot = origTitle(item, lang);
    if (ot && ot !== o.t) o.o = ot;
    return o;
  }

  /* ------------------------------------------------------------ videos */

  /** Channel playlists (videos.json `playlists`, channel order) with display titles in
      the page language + item counts. Names used by items but missing from the
      envelope are appended so every item's playlist resolves. `alt` (since round 50, finders-6): its title in the
      other language where that differs ("American Sign Language" on /es/watch/, "Lengua de señas americana" on
      /watch/), "" where it is the same — Watch's search finds a video by either (the index's `pa`). */
  function playlistList(vidFile, items, lang) {
    const f = fileOf(vidFile, "videos");
    const env = Array.isArray(f.playlists) ? f.playlists : [];
    const counts = new Map();
    for (const i of items || []) for (const p of (i.extra && i.extra.playlists) || []) if (p) counts.set(p, (counts.get(p) || 0) + 1);
    const out = [], seen = new Set();
    const push = (orig, p) => {
      if (!orig || seen.has(orig)) return;
      seen.add(orig);
      const plang = p && (p.lang === "es" || p.lang === "en") ? p.lang : "en";
      const title = softCaps((p && p.i18n ? tx(p, "title", lang) : "") || orig, lang);
      const other = lang === "es" ? "en" : "es";
      const alt = softCaps((p && p.i18n ? tx(p, "title", other) : "") || orig, other);
      out.push({
        i: out.length,
        // the YouTube playlist id ("PL32…"): what a Watch address names (/watch/?pl=PL32…#videos, media.js)
        id: p && /^[\w-]{10,64}$/.test(String(p.id || "")) ? String(p.id) : "",
        orig,
        title,
        alt: alt.toLowerCase() !== title.toLowerCase() ? alt : "",
        lang: plang,
        count: counts.get(orig) || 0,
        url: safeUrl(p && p.url, ""),
        machine: !!(p && machine(p, lang)),
        kind: isKindPlaylist(orig),
      });
    };
    env.forEach((p) => push(p && p.title, p));
    for (const name of counts.keys()) push(name, null);
    return out.filter((p) => p.count > 0).map((p, i) => ({ ...p, i }));
  }

  /** La Viña's spoken stories, for the card on /listen/ ("Historias habladas de La Viña"): the channel's
      Spanish playlists (videos.json `playlists`, lang "es") that are not a type (Weekly Open / Podcast); a
      playlist with fewer than SPOKEN_MIN videos that are not Shorts (the apps' how-tos, one-offs) is left out.
      Each one's count and length are of every video in it — Shorts too — as Watch, which its link opens, lists
      and counts them ("15 videos" on the card opened "Showing 16 of 16"). Titles as La Viña writes them: the
      playlist's Spanish title, capitals softened ("AMOR Y SERVICIO" → "Amor y servicio") — the card shows them
      with lang="es" on both pages.
      → { lists: [{ i, id, title, count, secs }], count, secs }: count and secs over the distinct videos (a
      story in two playlists counts once); secs is 0 when the sync has no durations (YouTube's "not a bot"
      check), and the card then shows the counts alone. */
  function spanishStories(vidFile, items) {
    const lists = [], seen = new Map();
    for (const p of playlistList(vidFile, items, "es")) {
      if (p.lang !== "es" || p.kind || !p.id) continue;
      const vids = (items || []).filter((v) => (v.extra.playlists || []).includes(p.orig));
      if (vids.filter((v) => !v.extra.is_short).length < SPOKEN_MIN) continue;
      let secs = 0;
      for (const v of vids) {
        const s = Math.round(Number(v.extra.duration_sec) || 0);
        secs += s;
        seen.set(v.extra.video_id || v.id, s);
      }
      lists.push({ i: p.i, id: p.id, title: p.title, count: vids.length, secs });
    }
    let secs = 0;
    for (const s of seen.values()) secs += s;
    return { lists, count: seen.size, secs };
  }

  /** The playlist name to show on a card: the first one that isn't a type (Weekly Open/Podcast). */
  function cardPlaylist(item, pls) {
    for (const name of (item.extra && item.extra.playlists) || []) {
      const p = pls.find((q) => q.orig === name);
      if (p && !p.kind) return p;
    }
    return null;
  }

  function videoCompact(item, lang, pls) {
    const x = item.extra || {};
    const { se, ep } = seOf(item);
    const o = {
      id: x.video_id || String(item.id || "").replace(/^yt:/, ""),
      t: displayTitle(item, lang),
      d: item.date || item.first_seen || null,
      du: Math.round(Number(x.duration_sec) || 0) || null,
      c: videoLang(item),
      k: videoKind(item),
      l: item.lang || "und",
    };
    if (x.date_approx) o.a = 1;
    // y: the year in the site's time zone, only where it is not the one `d` starts with (a video put out on New
    // Year's Eve evening, Central time, is in December's year — as its card's date reads). Watch's Year menu reads
    // y, else the first four characters of d (media.js yearOf) — the index stays small.
    const y = videoYear(item);
    if (y && y !== String(o.d || "").slice(0, 4)) o.y = Number(y);
    if (o.k === "weekly" && itemMeeting(item) === "lavina") o.w = "lv"; // La Viña's open meeting: its own badge (watch.njk)
    if (se !== null) o.se = se;
    if (ep !== null) o.ep = ep;
    // playlist indexes; type playlists (Weekly Open / Podcast) are covered by the type chips
    const pl = playlistIndexes(item, pls);
    if (pl.length) o.p = pl;
    if (item.image && !/i\.ytimg\.com\/vi\//.test(item.image)) o.i = safeUrl(item.image, null);
    if (item.is_new) o.n = 1;
    if (x.no_embed) o.x = 1; // plays on YouTube only (config/site.yml no_embed): the card's link opens it there
    if (machine(item, lang)) o.m = 1;
    const ot = origTitle(item, lang);
    if (ot && ot !== o.t) o.o = ot; // the title as YouTube shows it, when the card shows ours (a Share sends o || t; origTitle)
    return o;
  }

  /* ------------------------------------------------------------ icons */
  eleventyConfig.addShortcode("mediaSprite", () => sprite());
  eleventyConfig.addShortcode("micon", (name, cls, label) => micon(name, cls, label));

  /* ------------------------------------------------------------ filters */

  eleventyConfig.addFilter("mediaItems", mediaItems);
  /** /listen/'s episodes in its order for the page language (episodeOrder):
      {{ db.episodes | mediaItems("episodes") | mediaEpisodeOrder(site.sources.podcasts, lang) }} */
  eleventyConfig.addFilter("mediaEpisodeOrder", (items, cfgShows, lang) => episodeOrder(items, cfgShows, lang));
  eleventyConfig.addFilter("mediaCleanTitle", (s) => stripNumbering(s));
  /** Item title in the page language, numbering/show prefix removed: {{ item | mediaTitle(lang) }} */
  eleventyConfig.addFilter("mediaTitle", (item, lang) => displayTitle(item, lang));
  /** Whether that title names the meeting's date ("Meeting of November 5, 2026"): a row showing it needs no date of
      its own (Home). A dateless one ("<show name>, episode 3", "Introducing …") does. */
  eleventyConfig.addFilter("mediaTitleDated", (item, lang) => titleOf(item, lang).dated);
  /** The title as published, for a Share button: {{ item | mediaOrigTitle(lang) }} (see origTitle) */
  eleventyConfig.addFilter("mediaOrigTitle", (item, lang) => origTitle(item, lang));
  eleventyConfig.addFilter("mediaVideoKind", videoKind);
  eleventyConfig.addFilter("mediaVideoLang", videoLang);
  eleventyConfig.addFilter("mediaMinutes", minutes);
  eleventyConfig.addFilter("mediaEpisodePage", (item) => (item ? episodePage(item) : ""));

  /** Shows with their episodes' stats: {{ db.episodes | mediaShowList(site.sources.podcasts, eps, lang) }} */
  eleventyConfig.addFilter("mediaShowList", (epFile, cfgShows, items, lang) => showList(epFile, cfgShows, items, lang));
  /** Short label of an episode's show ("Grapevine Weekly Open"), for row badges. */
  eleventyConfig.addFilter("mediaShowOf", (item, shows) => (shows || []).find((s) => s.key === showKeyOf(item)) || null);
  /** The language of an episode's show ("en" | "es"), as /listen/ gives it (showList) — not the episode's own, which the
      sync detects from its words: What's New marks the show's name with it. */
  eleventyConfig.addFilter("mediaShowLang", (item, cfgShows, epFile) => {
    const key = showKeyOf(item);
    const f = fileOf(epFile, "episodes");
    const env = Array.isArray(f.shows) ? f.shows : f.shows && typeof f.shows === "object" ? Object.values(f.shows) : [];
    const l = showLangOf((cfgShows || []).find((s) => s && s.key === key), env.find((s) => s && s.key === key), item);
    return l === "es" ? "es" : "en";
  });
  /** Its meeting's short name ("Grapevine Weekly Open" / "La Viña Open Meeting", in the page language), "" when it records
      none — a weekly video's badge on /watch/, Home, What's New and /digest/: {{ v | mediaMeetingLabel(lang) }} */
  eleventyConfig.addFilter("mediaMeetingLabel", (item, lang) => {
    const m = itemMeeting(item);
    return MEETING_LABEL[m] ? translateKey(MEETING_LABEL[m], lang) : "";
  });
  /** …and the lang attribute that label needs on a page in `lang`: "en" for the Grapevine Weekly Open's on /es/ (its
      name stays English), else "": {% set ll = v | mediaMeetingLang(lang) %}{% if ll %} lang="{{ ll }}"{% endif %} */
  eleventyConfig.addFilter("mediaMeetingLang", (item, lang) => meetingLabelLang(itemMeeting(item), lang));
  /** The configured show that records a weekly open meeting (config sources.podcasts[].weekly_open — `source`
      "grapevine" | "lavina" of data/site/weekly_open.json): its key, for /meetings/' "Listen to past meetings"
      (/listen/?show=<key>#episodes); "" when no show records it — and, given the episodes file, when it has no episode
      on the site yet (/listen/ only filters by a show it lists).
      {{ site.sources.podcasts | mediaMeetingShow("lavina", db.episodes) }} */
  eleventyConfig.addFilter("mediaMeetingShow", (cfgShows, source, epFile) => {
    const s = (cfgShows || []).find((c) => c && c.key && c.feed && showMeeting(c) === String(source || ""));
    if (!s) return "";
    if (epFile !== undefined && !mediaItems(epFile, "episodes").some((i) => showKeyOf(i) === String(s.key))) return "";
    return String(s.key);
  });

  /** Season chips over all episodes: [{key:"11", count}] newest season first. */
  eleventyConfig.addFilter("mediaSeasons", (items) => {
    const c = new Map();
    for (const i of items || []) { const s = num(i.extra && i.extra.season); if (s !== null) c.set(s, (c.get(s) || 0) + 1); }
    return [...c.entries()].sort((a, b) => b[0] - a[0]).map(([key, count]) => ({ key: String(key), count }));
  });

  /** Counts by an arbitrary accessor name: "lang" | "videoLang" | "videoKind". */
  eleventyConfig.addFilter("mediaCount", (items, by) => {
    const out = {};
    for (const i of items || []) {
      const k = by === "videoLang" ? videoLang(i) : by === "videoKind" ? videoKind(i) : (i[by] ?? "other");
      out[k] = (out[k] || 0) + 1;
    }
    return out;
  });

  eleventyConfig.addFilter("mediaSumDuration", (items) => (items || []).reduce((s, i) => s + (Number(i.extra && i.extra.duration_sec) || 0), 0));

  /** Watch's "Latest video" (the featured player under the hero): the newest video of the kind "video" — a story, an
      ASL share — never a Short (a 16:9 player), nor a weekly open meeting's recording or a podcast episode, which the
      list below hides by default (round 41: the page would otherwise open on a kind it hides). A channel without
      one: the newest that is not a Short, else the newest. watch.njk asks for it twice — its front matter's lcpImage
      (the poster asked for early) and the page itself — and both must name the same video. */
  eleventyConfig.addFilter("mediaFeaturedVideo", (items) => {
    // (never one YouTube plays on its own site only — config/site.yml no_embed: this one plays in the page)
    const all = items || [], here = all.filter((i) => !(i && i.extra && i.extra.no_embed)), list = here.length ? here : all;
    return list.find((i) => videoKind(i) === "video") || list.find((i) => videoKind(i) !== "short") || list[0] || null;
  });

  /** The videos Watch shows by default: the kinds of WATCH_DEFAULT_KINDS (videos and Shorts), in the list's order —
      the page's 24 server-rendered cards and its "Showing 24 of N": {{ gridVids | mediaWatchDefault }} */
  eleventyConfig.addFilter("mediaWatchDefault", (items) => (items || []).filter((i) => WATCH_DEFAULT_KINDS.includes(videoKind(i))));

  /** Everything Watch's filters say before the full list is in, from the grid (the videos under the featured one):
      {{ gridVids | mediaWatchCounts(pls, featured) }} →
        k      the "Show" chips' counts — every video of each kind in the grid (what each chip adds or takes away
               while the other filters are at their default);
        c, y, len, p   the Language buttons', the Year, Length and Playlist menus' counts — over the videos shown
               by default (the kinds of WATCH_DEFAULT_KINDS), which is what media.js counts for them in the default
               view once the full list is in (each count is of the videos that pass every OTHER filter);
        years  every year of the grid and of the featured video, newest first (the Year menu's options; a year with no
               default video is there too, at 0, for when a chip brings its videos in — or a search the featured one,
               which no count has without one: the first days of January it can be alone in its year);
        kinds  { video, short, weekly, podcast }: whether there are videos of each kind (the "Show" chips);
        langs  { gv, lv }: …in each language (the Language buttons are shown when both);
        dur    whether any video's length is known (the Length menu and the two length sorts need it) — these three
               with the featured video too: what a search can find has its chip, button and menu;
        total  how many videos the default view lists (data-total, "Showing 24 of N", the hero's first number);
        byKind each kind's own c, y, len and p over the grid, and j: its language, year and length together
               (watchJoint) (round 41 review: media.js holdRange — while the full list loads, how many cards a
               filtered list can have at most, so the grid holds that much room). */
  eleventyConfig.addFilter("mediaWatchCounts", (items, pls, featured) => {
    const grid = items || [];
    const def = grid.filter((i) => WATCH_DEFAULT_KINDS.includes(videoKind(i)));
    const all = watchFacets(grid, pls), shown = watchFacets(def, pls);
    const every = featured ? watchFacets([...grid, featured], pls) : all;
    return {
      k: all.k,
      c: shown.c,
      y: shown.y,
      len: shown.len,
      p: shown.p,
      years: Object.keys(every.y).sort().reverse(),
      kinds: Object.fromEntries(WATCH_KINDS.map((k) => [k, !!every.k[k]])),
      langs: { gv: !!every.c.gv, lv: !!every.c.lv },
      dur: Object.keys(every.len).length > 0,
      total: def.length,
      byKind: Object.fromEntries(WATCH_KINDS.filter((k) => all.k[k]).map((k) => {
        const of = grid.filter((i) => videoKind(i) === k), f = watchFacets(of, pls);
        return [k, { c: f.c, y: f.y, len: f.len, p: f.p, j: watchJoint(of) }];
      })),
    };
  });

  /** The list without one item (Watch: the grid skips the featured video shown right above it; a search there lists
      it: media.js videoPage). */
  eleventyConfig.addFilter("mediaWithout", (items, item) => (items || []).filter((i) => !item || i !== item && i.id !== item.id));

  /** Playlists for the Watch filters: {{ db.videos | mediaPlaylists(vids, lang) }} */
  eleventyConfig.addFilter("mediaPlaylists", (vidFile, items, lang) => playlistList(vidFile, items, lang));
  /** Playlists grouped by language for the <select>: [{lang, items}] page language first. */
  eleventyConfig.addFilter("mediaPlaylistGroups", (pls, lang) => {
    const want = lang === "es" ? "es" : "en";
    const groups = [want, want === "es" ? "en" : "es"].map((l) => ({ lang: l, items: (pls || []).filter((p) => !p.kind && p.lang === l) }));
    return groups.filter((g) => g.items.length);
  });
  /** La Viña's spoken-story playlists for /listen/: {{ db.videos | mediaSpanishStories(vids) }} (see spanishStories). */
  eleventyConfig.addFilter("mediaSpanishStories", (vidFile, items) => spanishStories(vidFile, items));
  /** The playlist to show on a video card (not the Weekly Open / Podcast one), or null. */
  eleventyConfig.addFilter("mediaCardPlaylist", (item, pls) => cardPlaylist(item, pls || []));

  /** "S11 · E12" / "T11 · E12" (empty when unknown). */
  eleventyConfig.addFilter("mediaSE", (item, lang) => {
    const { se: s, ep: e } = seOf(item);
    if (s !== null && e !== null) return translateKey("media.se_short", lang, { s, e });
    if (e !== null) return translateKey("media.ep_short", lang, { e });
    if (s !== null) return translateKey("media.season_n", lang, { n: s });
    return "";
  });

  /** Publish date as text; YouTube dates marked approximate show month + year only. */
  eleventyConfig.addFilter("mediaVideoDate", (item, lang, style = "short") => {
    if (!item || !item.date) return "";
    return helpers.fmtDate(item.date, lang, item.extra && item.extra.date_approx ? "month" : style);
  });

  /* ------------------------------------------------------------ instagram */

  /** Instagram caption: the summary, else a meaningful title (not the generic "AA Grapevine — Instagram"). */
  eleventyConfig.addFilter("mediaIgCaption", (item, lang) => {
    const s = tx(item, "summary", lang).trim();
    if (s) return s;
    const t = tx(item, "title", lang).trim();
    return IG_GENERIC_TITLE.test(t) || IG_GENERIC_TITLE.test(String(item.title || "")) ? "" : t;
  });

  /** Local cached thumbnail for an Instagram post (item.image or extra.thumb), else "". */
  eleventyConfig.addFilter("mediaIgImage", (item) => safeUrl((item && (item.image || (item.extra && item.extra.thumb))) || "", ""));

  /** Posts of one Instagram account (by category, extra.account or username). */
  eleventyConfig.addFilter("mediaIgFor", (items, acc) => (items || []).filter((i) => {
    const x = i.extra || {};
    return i.category === acc.key || x.account === acc.key || (acc.username && x.username === acc.username);
  }));

  /** Profile of an account from instagram.json `profiles` (avatar, followers …) merged over config. */
  eleventyConfig.addFilter("mediaIgProfile", (igFile, acc) => {
    const f = fileOf(igFile, "instagram");
    const p = (f.profiles && acc && f.profiles[acc.key]) || {};
    const n = (v) => (Number.isFinite(Number(v)) && Number(v) > 0 ? Number(v) : null);
    return {
      username: p.username || (acc && acc.username) || "",
      name: (acc && acc.name) || p.name || "",
      fullName: p.full_name && p.full_name !== ((acc && acc.name) || p.name) ? String(p.full_name) : "",
      url: safeUrl(p.url, "") || `https://www.instagram.com/${(acc && acc.username) || p.username || ""}/`,
      avatar: safeUrl(p.avatar, ""),
      followers: n(p.followers),
      posts: n(p.posts),
    };
  });

  /** ["AA Grapevine's Podcast", "Grapevine Weekly Open AA Meeting"] → "… and …" / "… y …". */
  eleventyConfig.addFilter("mediaListNames", (list, lang, attr = "name") => {
    const names = (list || []).map((x) => (attr && x && typeof x === "object" ? x[attr] : x)).filter(Boolean).map(String);
    try { return new Intl.ListFormat(LOCALES[lang] || "en-US", { type: "conjunction" }).format(names); } catch (e) { return names.join(", "); }
  });

  /** 16867 → "16.9K" (compact), 3896 → "3,896". */
  eleventyConfig.addFilter("mediaNumber", (v, lang, compact = false) => {
    const n = Number(v);
    if (!Number.isFinite(n)) return "";
    const opts = compact && n >= 10000 ? { notation: "compact", maximumFractionDigits: 1 } : {};
    try { return new Intl.NumberFormat(LOCALES[lang] || "en-US", opts).format(n); } catch (e) { return String(n); }
  });

  /** Official embed URL for a post — only ever instagram.com (never trust arbitrary URLs in an iframe). */
  eleventyConfig.addFilter("mediaIgEmbed", (item) => {
    const x = (item && item.extra) || {};
    const u = String(x.embed_url || "");
    if (/^https:\/\/www\.instagram\.com\/(?:p|reel|tv)\/[\w-]+\/embed\/?(?:captioned\/?)?$/.test(u)) return u;
    if (/^[\w-]{5,}$/.test(String(x.shortcode || ""))) return `https://www.instagram.com/p/${x.shortcode}/embed/captioned/`;
    return "";
  });

  /** Plain text → HTML with http(s) links made clickable (shown as "host/…"), safe to output with `| safe`.
      The links are found in the raw text — a link ends at a space, a quote or < > (so a link written in quotes
      keeps its quotes outside), and a closing bracket, period or quote after it is not part of it —, then every
      piece of text and every link is HTML-escaped on its own (escaping first would put "&quot" in the link). */
  eleventyConfig.addFilter("mediaLinkify", (text) => {
    const esc = (v) => String(v).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
    const s = String(text || "");
    const LINK = /https?:\/\/[^\s<>"'“”‘’«»]+/g;
    let out = "", last = 0, m;
    while ((m = LINK.exec(s))) {
      const url = m[0].replace(/[).,;:!?\]]+$/, "");
      let label = "";
      try {
        const u = new URL(url);
        if (u.hostname) label = u.hostname.replace(/^www\./, "") + (u.pathname.length > 1 ? "/…" : "");
      } catch (e) { /* not a link: stays text */ }
      if (!label) continue;
      out += esc(s.slice(last, m.index)) + `<a class="link break-all" href="${esc(url)}" target="_blank" rel="noopener">${esc(label)}</a>`;
      last = m.index + url.length;
    }
    return out + esc(s.slice(last));
  });

  /** Only http(s) or site-relative URLs make it into href/src attributes. */
  eleventyConfig.addFilter("mediaSafeUrl", (u, fallback = "#") => safeUrl(u, fallback));

  /** JSON for the first N rows rendered on the server (same format as the index).
      episodes: extra = shows list (mediaShowList); videos: extra = playlists (mediaPlaylists), counts = Watch's
      mediaWatchCounts (round 41: its filters' counts and options before the full list is in), featured = its "Latest
      video" (in the same compact form: a search lists it, media.js videoPage). */
  eleventyConfig.addFilter("mediaInitialJson", (items, kind, lang, extra, counts, featured) => {
    items = items || [];
    if (kind === "episodes") {
      const shows = extra || [];
      const latest = {};
      for (const s of shows) latest[s.key] = epCompact(s.latest, lang, shows);
      return safeJson({ shows: showsMeta(shows), latest, items: items.slice(0, MEDIA_SSR).map((i) => epCompact(i, lang, shows)) });
    }
    const pls = extra || [];
    // plIds: the YouTube playlist ids, in the same order (a Watch address names one: ?pl=PL32…, media.js videoPage);
    // plKinds: the Weekly Open / Podcast playlists' ids → their kind (?pl=<one of them> shows that kind's chip alone)
    const plKinds = {};
    for (const p of pls) if (p.kind && p.id && playlistKind(p.orig)) plKinds[p.id] = playlistKind(p.orig);
    const out = { playlists: pls.map((p) => p.title), plIds: pls.map((p) => p.id), plKinds };
    // pa: each playlist's title in the other language ("" where the same — playlistList alt): searched, never shown
    if (pls.some((p) => p.alt)) out.pa = pls.map((p) => p.alt);
    // counts (the server's, of the default view: { k, c, y, len, p }), years (the Year menu's), dur (lengths known),
    // byKind (each kind's own counts: how many cards a filtered list can have, media.js holdSlots)
    if (counts && typeof counts === "object") Object.assign(out, { counts: { k: counts.k, c: counts.c, y: counts.y, len: counts.len, p: counts.p }, years: counts.years, dur: !!counts.dur, byKind: counts.byKind });
    if (featured) out.featured = videoCompact(featured, lang, pls);
    out.items = items.slice(0, MEDIA_SSR).map((i) => videoCompact(i, lang, pls));
    return safeJson(out);
  });

  /** Full JSON index file body: /episodes-index.json, /videos-index.json (+ /es/…). */
  eleventyConfig.addFilter("mediaIndexJson", (db, kind, lang, cfgShows) => {
    const updated = new Date().toISOString();
    if (kind === "episodes") {
      // (in the page's order: the same as /listen/'s server-rendered rows — episodeOrder)
      const items = episodeOrder(mediaItems(db && db.episodes, "episodes"), cfgShows, lang);
      const shows = showList(db && db.episodes, cfgShows, items, lang);
      return JSON.stringify({ v: 2, kind, lang, updated, total: items.length, shows: showsMeta(shows), items: items.map((i) => epCompact(i, lang, shows)) });
    }
    const items = mediaItems(db && db.videos, "videos");
    const pls = playlistList(db && db.videos, items, lang);
    const pa = pls.some((p) => p.alt) ? { pa: pls.map((p) => p.alt) } : {};
    return JSON.stringify({ v: 2, kind, lang, updated, total: items.length, playlists: pls.map((p) => p.title), ...pa, items: items.map((i) => videoCompact(i, lang, pls)) });
  });

  /** A small dictionary of UI strings for media.js in the page language:
      ["media.play", "common.show_more"] → {"play": "…", "show_more": "…"} (last key segment). */
  eleventyConfig.addFilter("mediaI18n", (keys, lang) => {
    const o = {};
    for (const k of keys || []) o[k.replace(/^.*\./, "")] = translateKey(k, lang);
    return safeJson(o);
  });

  /** The weekly open meetings as ONE short line for /listen/ and /watch/, which only point to their
      canonical home (/meetings/#weekly-open — Zoom details live there only):
      db.weekly_open.items → "Wednesdays (English) and Thursdays (Spanish, from November 5)" /
      "miércoles (inglés) y jueves (español, desde el 5 de noviembre)". Weekday order; a meeting
      that has not started yet (extra.starts after today, Central time) says from when.
      source ("grapevine" | "lavina"): only that meeting, as its bare day ("Wednesdays") — for a
      card about one show (the Grapevine Weekly Open podcast on /listen/). */
  eleventyConfig.addFilter("mediaWeeklyDays", (items, lang = "en", source = "") => {
    const WD = ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"];
    const today = ymdOf(Date.now(), TZ);
    const parts = (items || [])
      .filter((it) => it && it.kind === "meeting" && it.status !== "gone" && (!source || it.source === source))
      .map((it, i) => ({ it, i, wd: WD.indexOf(String(it.extra?.weekday || "").toLowerCase()) }))
      .sort((a, b) => (a.wd < 0 ? 9 : a.wd) - (b.wd < 0 ? 9 : b.wd) || a.i - b.i)
      .map(({ it }) => {
        let day = tx(it, "day", lang);
        if (!day) return "";
        if (lang === "es") day = day.toLowerCase(); // "Miércoles" inside a sentence
        if (source) return day;
        const language = translateKey(`media.wo_lang_${it.lang === "es" ? "es" : "en"}`, lang);
        const starts = String(it.extra?.starts || "");
        if (/^\d{4}-\d{2}-\d{2}$/.test(starts) && starts > today) {
          const date = new Intl.DateTimeFormat(LOCALES[lang] || "en-US", { month: "long", day: "numeric", timeZone: "UTC" }).format(new Date(starts + "T12:00:00Z"));
          return translateKey("media.wo_day_lang_from", lang, { day, lang: language, date });
        }
        return translateKey("media.wo_day_lang", lang, { day, lang: language });
      })
      .filter(Boolean);
    if (parts.length < 2) return parts[0] || "";
    return translateKey("media.wo_days_two", lang, { a: parts.slice(0, -1).join(", "), b: parts[parts.length - 1] });
  });

}
