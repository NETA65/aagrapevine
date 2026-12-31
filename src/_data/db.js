// All synced content (written by scripts/sync/build_data.py into data/site/*.json).
// Templates use e.g. db.videos.items, db.status.sources …
//
// Link safety: every URL field is passed through safeUrl() (eleventy.config.js) here, once, so
// no page, filter or JSON index can print a "javascript:" link or a broken "www.example.org"
// one. Hand-edited content is the realistic source (content/events/*.md `url` / `online_url` / `flyer`, content/bulletin/*.md `url` / `image`).
// "www.x.org" and "zoom.us/j/1" are repaired to https://…; unusable values become "" (the
// templates hide empty links). An item whose own `url` is unusable points to its anchor on our
// page (committee event / bulletin post) or is left out. Every repaired or dropped value is
// written to the build log and listed in db.status.link_problems [{where, field, value, fixed}].
// A value that had to be hidden, an item left out, or any other change is a build warning
// (eleventy/build-warnings.js: the Code check fails on it). A repair that only adds the
// forgotten "https://" (or "https:" before "//host") loses nothing — the link works, and the
// committee's guides say such a link is fine — so it stays a plain log line ("[links] note: …").
import fs from "node:fs";
import path from "node:path";
import * as yaml from "js-yaml";
import { beforeFirstDate, safeUrl } from "../../eleventy.config.js";
import { buildWarning } from "../../eleventy/build-warnings.js";
// (since round 37) the cancelled events out of db.events.items, into db.events.cancelled, and their flyers out of
// the Documents page and What's New — eleventy/cancelled-events.js
import { hideCancelledFlyers, splitCancelled } from "../../eleventy/cancelled-events.js";
// (since round 39) AA Grapevine's reason for an announced price change, from config/site.yml when shop.json has none
import { fillPriceChangeWhy } from "../../eleventy/filters/shop.js";
// config/site.yml as the pages read it: a date of a monthly series before its first date (`starts:`) is left out
// below (eleventy.config.js beforeFirstDate)
import readSettings from "./site.js";

// "spotlight" = the published-writers file (Grapevine / La Viña stories by Texas writers, Area 65
// first — docs/DATA_SCHEMA.md → "spotlight.json"), read by the home page, /published/, /read/,
// /contribute/ and the search index as db.spotlight. Its links (url, image, extra.issue_url) get the
// same cleaning as every other file here. Without the file, db.spotlight is { updated: null, items: [] }.
// "shop" = the official stores' Book of the Month offers, bulk-book discounts and subscription prices
// (scripts/sync/shop.py → build_data; docs/DATA_SCHEMA.md → "shop.json"): db.shop.botm, db.shop.bulk_discounts,
// db.shop.subscriptions, db.shop.types. It has no `items` list of its own (db.js adds an empty one).
// "meetings" = Grapevine meetings (TSML type "GR") of the intergroups in and next to our Area
// (scripts/sync/meetings.py → build_data; docs/DATA_SCHEMA.md → "meetings.json"): db.meetings.items,
// db.meetings.groups, db.meetings.sources, db.meetings.type_labels.
// "audio_project" = the record-your-story phone lines of Grapevine (Audio Project) and La Viña
// ("Graba tu historia") as their official pages give them (scripts/sync/audio_project.py → build_data;
// docs/DATA_SCHEMA.md → "audio_project.json"): db.audio_project.gv / .lv (null when unknown), read by
// /contribute/#record. No `items` list of its own (an empty one is added here).
// "quote" = Grapevine's Daily Quote and La Viña's Cita Diaria as published on their home pages
// (scripts/sync/quote.py → build_data; docs/DATA_SCHEMA.md → "quote.json"): db.quote.items (the newest
// quote of each, Grapevine first; url + signup_url cleaned below), read by the home page. (The past days'
// quotes stay in data/raw/quote.json — a guard for the sync, not shown anywhere.)
// "writers_archive" = the Texas writers archive: every story by a Texas writer in the magazines' online
// archives (the owner's CSV files in content/archive/) plus every captured Texas story, any age
// (scripts/sync/build_data.py; docs/DATA_SCHEMA.md → "writers_archive.json"): db.writers_archive.items, read by
// /published/#archive, its JSON (/published/texas-archive.json), the home page's archive line and the search
// index. Without the file the archive is simply left out.
// WRITERS_ARCHIVE=tests/fixtures/writers_archive/site_sample.json reads another file instead (the sample: tests, previews).
// "area_emails" = the Area's e-mails: NETA 65's e-mails to its members, as its Mailchimp archive page lists them — every
// one ever seen, newest first (scripts/sync/area_emails.py → build_data; docs/DATA_SCHEMA.md → "area_emails.json"):
// db.area_emails.items [{id, date, title, url, first_seen, is_new}], read by /bulletin/#area-emails (through
// committee.js cmAreaEmails, with config/site.yml sources.area_emails). Without the file the section still shows the
// Subscribe button and the link to the Area's archive. (Since round 51 each e-mail is also an entry of db.whatsnew —
// kind "email", made by build_data.email_news from these rows: What's New and the RSS feeds read it there.)
// "group_emails" (round 64) = the committee's own e-mails: what it sent to its Google Group (config/site.yml
// links.google_group), newest first (scripts/sync/group_emails.py → build_data; docs/DATA_SCHEMA.md →
// "group_emails.json"): db.group_emails.items [{id, date, sent, title, url, first_seen, is_new}] — never who sent one,
// nor its text —, read by /bulletin/#committee-emails, right above the Area's (committee.js cmGroupEmails, with
// sources.group_emails), and by /stay-updated/#groups. Without the file the section still shows how to get them.
// Each is an entry of db.whatsnew too, as the Area's are (kind "email", source "committee").
const ARCHIVE_FILE = process.env.WRITERS_ARCHIVE || "";
// SITE_DATA=<folder> reads every file from that folder instead of data/site (tests: a build that must not depend on
// the day's data; a file missing there is an empty list, as here).
const DATA_DIR = process.env.SITE_DATA || path.join("data", "site");
// "events" also has `cancelled` (since round 37): the events that will not take place — always a list here, never
// among its `items` (eleventy/cancelled-events.js splitCancelled, below). CONTENT_EVENTS=<folder> reads the
// hand-written events' files for their `cancelled:` line there instead of content/events (tests).
const EVENTS_DIR = process.env.CONTENT_EVENTS || path.join("content", "events");
const FILES = [
  "episodes", "videos", "instagram", "articles", "pdfs", "drive", "events",
  "announcements", "editorial", "weekly_open", "whatsnew", "status",
  "spotlight", "shop", "meetings", "audio_project", "quote", "writers_archive", "area_emails",
  "group_emails",
];

// Field names that hold a link or an image address: url, image, extra.online_url, extra.thumbs[],
// referrers[].url, shows[].apple, issues[].cover, profiles.gv.avatar …
// Only string values are touched (extra.is_image is a boolean); extra.host (a bare host name),
// extra.file (a repository path) and extra.link_texts do not match.
const URL_KEY = /(?:^|_)(?:url|link|image|website|thumbs?|cover|avatar|feed|web|hub|apple|spotify|amazon|permalink)$/i;

// The problems that are only a forgotten scheme (each problem object; see the header): a log line, not a warning.
const schemeOnly = new WeakSet();

function fixOne(value, field, where, problems) {
  const fixed = safeUrl(value);
  const v = value.trim();
  if (fixed !== v) {
    const pr = { where, field, value: value.slice(0, 160), fixed };
    if (fixed && (fixed === "https://" + v || fixed === "https:" + v)) schemeOnly.add(pr);
    problems.push(pr);
  }
  return fixed;
}

function cleanLinks(node, key, file, where, problems) {
  if (Array.isArray(node)) {
    node.forEach((v, i) => {
      if (typeof v === "string") { if (URL_KEY.test(key)) node[i] = fixOne(v, key, where, problems); }
      else if (v && typeof v === "object") cleanLinks(v, key, file, v.id ? `${file} ${v.id}` : where, problems);
    });
    return;
  }
  for (const [k, v] of Object.entries(node)) {
    if (k === "i18n") continue; // translated text only
    if (typeof v === "string") { if (URL_KEY.test(k)) node[k] = fixOne(v, k, where, problems); }
    else if (v && typeof v === "object") cleanLinks(v, k, file, !Array.isArray(v) && v.id ? `${file} ${v.id}` : where, problems);
  }
}

export default function () {
  const out = {};
  const problems = [];
  for (const name of FILES) {
    const p = name === "writers_archive" && ARCHIVE_FILE ? ARCHIVE_FILE : path.join(DATA_DIR, `${name}.json`);
    let data = { updated: null, items: [] };
    try {
      if (fs.existsSync(p)) data = JSON.parse(fs.readFileSync(p, "utf8"));
    } catch (e) {
      console.warn(`[content] could not read ${p}: ${e.message}`);
    }
    if (!data || typeof data !== "object" || Array.isArray(data)) data = { updated: null, items: [] };
    if (!Array.isArray(data.items)) data.items = [];
    const hadUrl = new Set(data.items.filter((it) => it && typeof it.url === "string" && it.url.trim()));
    cleanLinks(data, "", `${name}.json`, `${name}.json`, problems);
    // An item whose own link was unusable: a committee event / bulletin post falls back to its
    // anchor on our page (as if no url had been given); anything else would be a card that goes
    // nowhere, so it is left out (it is listed in the log and in link_problems).
    // The bulletin was /announcements/ until 2026-09 (announcements-redirect.njk keeps that address
    // working): a link to it written before then goes straight to /bulletin/ instead.
    data.items = data.items.filter((it) => {
      if (it && typeof it.url === "string" && /^\/announcements\/(?=#|$)/.test(it.url)) it.url = "/bulletin/" + it.url.slice(15);
      if (!hadUrl.has(it) || it.url) return true;
      const slug = it.extra && typeof it.extra.slug === "string" ? encodeURIComponent(it.extra.slug) : "";
      if (slug && it.kind === "event") { it.url = `/events/#${slug}`; return true; }
      if (slug && it.kind === "announcement") { it.url = `/bulletin/#${slug}`; return true; }
      problems.push({ where: `${name}.json ${it.id || ""}`.trim(), field: "item", value: "(left out: no usable link)", fixed: "" });
      return false;
    });
    out[name] = data;
  }
  // A cancelled event that is still among the events (the sync has not read its file's `cancelled:` line yet): out of
  // them all the same, into db.events.cancelled (a plain log line: the next sync writes it so); then the flyers only
  // cancelled events use, out of the Documents page and What's New.
  const moved = splitCancelled(out.events, EVENTS_DIR);
  if (moved.length) {
    console.log(`[events] ${moved.length} cancelled event(s) left out of the lists — the next sync moves them to `
      + `data/site/events.json cancelled: ${moved.join(", ")}`);
  }
  hideCancelledFlyers(out);
  // (a plain log line, never a build warning: it only means the sync has not run since the settings changed)
  let settings = {};
  try { settings = readSettings(); } catch (e) { console.warn(`[content] could not read config/site.yml: ${e.message}`); }
  // the videos YouTube plays on its own site only (config/site.yml sources.youtube.no_embed): their cards open YouTube
  const noEmbed = new Set([settings?.sources?.youtube?.no_embed || []].flat().map(String));
  for (const v of out.videos.items) if (v && v.extra && noEmbed.has(String(v.extra.video_id || ""))) v.extra.no_embed = true;
  const { kept, dropped } = beforeFirstDate(out.events.items, settings.recurring_events);
  if (dropped.length) {
    out.events.items = kept;
    console.log(`[events] left out ${dropped.length} date(s) before their series' first date (config/site.yml starts) — `
      + `the next sync removes them from data/site/events.json: ${dropped.join(", ")}`);
  }
  // AA Grapevine's reason for an announced price change ("Why:" / "Por qué:" on /shop/ and /es/shop/): build_data
  // writes it into shop.json from config/site.yml price_changes (why / why_es); a shop.json an older build_data wrote
  // has no `why` at all, and the reason then comes from the settings here, the same way (eleventy/filters/shop.js
  // fillPriceChangeWhy) — so it shows from the first build. What the file has (null: no reason) is kept.
  let priceBlocks = null;
  try {
    priceBlocks = (yaml.load(fs.readFileSync("config/site.yml", "utf8")) || {}).price_changes;
  } catch { /* (the settings' own reader says what is wrong with the file) */ }
  const why = fillPriceChangeWhy(out.shop, priceBlocks);
  if (why) {
    console.log(`[shop] the reason of ${why} announced price change(s) taken from config/site.yml price_changes — `
      + "the next sync writes it into data/site/shop.json");
  }
  // Build warnings (eleventy/build-warnings.js: the Code check fails on them; Website update lists them) — all but
  // the scheme-only repairs, which are plain log lines.
  const warned = problems.filter((pr) => !schemeOnly.has(pr));
  if (warned.length) buildWarning("links", `${warned.length} link value(s) in data/site repaired or hidden:`);
  // The same item is often in two files (events.json + whatsnew.json): log each value once.
  for (const [list, say] of [[warned, (line) => buildWarning("links", line)],
                             [problems.filter((pr) => schemeOnly.has(pr)), (line) => console.log(`[links] note: ${line}`)]]) {
    const seen = new Set();
    for (const pr of list) {
      const k = pr.field === "item" ? pr.where : pr.field + "\u0000" + pr.value;
      if (seen.has(k)) continue;
      seen.add(k);
      if (seen.size > 25) { say("… more in db.status.link_problems"); break; }
      say(pr.field === "item" ? `${pr.where}: left out — its link is not usable`
        : pr.fixed ? `${pr.where}: ${pr.field} ${JSON.stringify(pr.value)} → ${pr.fixed}`
        : `${pr.where}: ${pr.field} ${JSON.stringify(pr.value)} is not a usable link — hidden`);
    }
  }
  out.status.link_problems = problems;
  return out;
}
