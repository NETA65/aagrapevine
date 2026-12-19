// Area filters — Read / Share Your Story / Subscribe / GVR-RLV Corner / About.
// Auto-loaded by eleventy.config.js. All filter names are prefixed with "read"
// so they never collide with other page areas.
//
// Everything here is defensive on purpose: the synced data changes every day
// and may contain odd titles ("Read more"), missing issue keys, missing cover
// files, etc. These helpers turn whatever arrives into clean, presentable view
// models so the templates stay simple. Data shapes: docs/DATA_SCHEMA.md §5.
//
// Dev switch: READ_EMPTY=1 npx @11ty/eleventy … builds these pages as if no
// data had been synced yet (to check the empty states).

import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { buildWarning } from "../build-warnings.js";
import { siteMedia } from "../site-media.js";
// the site's time zone: config/site.yml site.timezone (America/Chicago)
import { TZ } from "../../eleventy.config.js";
import { ymdOf } from "../central-time.js";

const require = createRequire(import.meta.url);
const EMPTY = !!process.env.READ_EMPTY;
const LOCALES = { en: "en-US", es: "es-US" };

/* Titles that are really link labels, not titles ("Read", "Leer más"…). */
const GENERIC_TITLE = /^\s*(read|read more|read it|read now|more|more\.{0,3}|continue reading|click here|here|download|leer|leer m[aá]s|lee m[aá]s|m[aá]s|seguir leyendo|descargar|aqu[ií]|haga clic aqu[ií])\s*[.!…»>]*\s*$/i;
/* Link labels that merely *contain* "read more" ("lee más NOTICIAS aquí"). */
const LINKISH_TITLE = /\b(read more|lee m[aá]s|leer m[aá]s|click here|haga clic)\b/i;
/* Bylines that add nothing when repeated on every story. */
const EMPTY_AUTHOR = /^\s*(anonymous|an[oó]nimo|an[oó]nima|anon\.?|n\/a|none|staff|editor(s)?|—|-)?\s*$/i;
/* Magazine sections: the issue's theme section comes first, "In every issue" departments last. */
const FEATURED_SECTION = /featured|special section|secci[oó]n especial|destacad/i;
const EVERY_ISSUE_SECTION = /in every issue|en cada (edici[oó]n|n[uú]mero)/i;
/* Editorial-calendar entries that are reprint issues, not a call for stories. */
const CLASSIC_ISSUE = /\bclassic grapevine\b|grapevine story archive|archivo de historias/i;

/* ------------------------------------------------------------------ */
/*  small utils                                                        */
/* ------------------------------------------------------------------ */
const arr = (v) => (EMPTY ? [] : Array.isArray(v) ? v : []);
const live = (items) => arr(items).filter((i) => i && i.status !== "gone");
/** Accepts a whole site file ({items, issues…}) or a bare items array. */
const itemsOf = (v) => live(Array.isArray(v) ? v : v && v.items);

function safeDecode(s) {
  let out = String(s || "");
  for (let i = 0; i < 2 && /%[0-9a-f]{2}/i.test(out); i++) {
    try { out = decodeURIComponent(out); } catch { out = out.replace(/%20/g, " "); break; }
  }
  return out.normalize("NFC");
}

function basename(url) {
  try { return new URL(url).pathname.split("/").filter(Boolean).pop() || ""; } catch { return String(url || "").split(/[?#]/)[0].split("/").pop() || ""; }
}

function capFirst(s) { return s ? s.charAt(0).toUpperCase() + s.slice(1) : s; }
const hasMachine = (obj, lang) => !!obj && Array.isArray(obj.machine) && obj.machine.includes(lang);
/** Words to compare: lower case, without accents, spaces or punctuation ("Steps 4–12" = "steps 4-12"; the recorder's
 *  list, and the Monthly toolkit's topics against the deadlines listed with them: monthly.js monthTopics) */
export const squash = (s) => String(s || "").toLowerCase().normalize("NFD").replace(/[^\p{L}\d]+/gu, "");
/* Degenerate machine translation ("information information information …"). */
const degenerate = (s) => /\b(\p{L}+)(\s+\1\b){2,}/iu.test(String(s || ""));

/* Site-relative cached asset ("/assets/cache/…") → the same path if the file exists. */
const assetSeen = new Map();
function localAsset(p) {
  const s = String(p || "");
  if (!/^\/assets\/[\w\-./]+$/.test(s) || s.includes("..")) return "";
  if (!assetSeen.has(s)) {
    let ok = false;
    try { ok = fs.statSync(path.join("src", s)).size > 0; } catch { ok = false; }
    assetSeen.set(s, ok);
  }
  return assetSeen.get(s) ? s : "";
}

/** "revGV_ORDER_FORM_GIFT--v52424.pdf" → "GV ORDER FORM GIFT"; "La-Vin%CC%83a-Form%5B30%5D" → "La Viña Form" */
export function cleanFileTitle(s) {
  let t = safeDecode(s);
  t = t.replace(/\.(pdf|docx?|pptx?|jpe?g|png)(\.pdf)?$/i, "");
  t = t.replace(/^rev(?=[A-Z])/, "");                 // "revSubscription…" (revision prefix)
  t = t.replace(/\s*\[\d+\]\s*$/, "");                 // "[30]" upload counters
  t = t.replace(/[_]+/g, " ");
  t = t.replace(/(?<=[\p{L}\d])-{1,2}(?=[\p{L}\d])/gu, " ");
  t = t.replace(/(?<=\p{Ll}{2})(?=\p{Lu}\p{Ll})/gu, " ").replace(/\bYou Tube\b/g, "YouTube"); // "EditorialCalendar" → "Editorial Calendar"
  t = t.replace(/\s+v?\d{5,6}$/i, "");                 // " v52424", " 082026" revision codes
  t = t.replace(/\s+0$/, "");                          // Drupal duplicate suffix "_0"
  t = t.replace(/\s{2,}/g, " ").trim().replace(/^[-–.\s]+|[-–.\s]+$/g, "");
  return capFirst(t);
}

/** "GV_Catalog_2026.pdf", "Temas-de-LV", "La-Vin%CC%83a" — a file name rather than a real title. */
const looksLikeFileName = (s) => /_|%[0-9a-f]{2}|\.(pdf|docx?|pptx?)$/i.test(String(s || "")) || !/\s/.test(String(s || "").trim());

/** Slug → readable title:".../sense-belonging" → "Sense belonging" (last-resort fallback only). */
function slugTitle(url) {
  const b = safeDecode(basename(url)).replace(/\.[a-z0-9]{2,5}$/i, "");
  return capFirst(b.replace(/[-_]+/g, " ").replace(/\s{2,}/g, " ").trim());
}

function pick(item, field, lang, helpers) {
  try { return String(helpers.pickLang(item, field, lang) || ""); } catch { return String(item?.[field] || ""); }
}

/** A translated field of any object with {i18n, lang, machine}: text + the language it is really in. */
function tr(obj, field, lang, original) {
  const orig = String(original ?? obj?.[field] ?? "").trim();
  const t = String(obj?.i18n?.[field]?.[lang] ?? "").trim();
  const srcLang = obj?.lang || "";
  if (!t || t === orig || degenerate(t)) return { text: orig, lang: srcLang || lang, machine: false, original: "" };
  const machine = srcLang !== lang && hasMachine(obj, lang);
  return { text: t, lang, machine, original: srcLang && srcLang !== lang ? orig : "" };
}

/* Today's date in Chicago as a UTC-noon Date (so day math never shifts). */
function todayChicagoNoon() {
  return new Date(ymdOf(Date.now(), TZ) + "T12:00:00Z");
}
function ymdNoon(v) {
  const m = String(v || "").match(/^(\d{4}-\d{2}-\d{2})/);
  return m ? new Date(m[1] + "T12:00:00Z") : null;
}

/* Which publication an item belongs to: "gv" (Grapevine) or "lv" (La Viña). */
export function pubOf(item) {
  if (!item) return "gv";
  const e = item.extra || {};
  const p = e.publication || item.publication || item.category;
  if (p === "gv" || p === "lv") return p;
  if (p === "rlv") return "lv";
  if (item.source === "lavina") return "lv";
  if (item.source === "grapevine") return "gv";
  const refs = (e.referrers || []).map((r) => r && r.url).join(" ");
  const host = e.host === "www.aa.org" ? refs : e.host || item.url || "";
  return /lavina/i.test(host) ? "lv" : "gv";
}

/** Language the DOCUMENT is written in (not the title): extra.doc_lang, else item.lang. */
export function docLang(item) {
  const d = (item && item.extra && item.extra.doc_lang) || (item && item.lang) || "";
  return d === "und" ? "" : d;
}

/* ------------------------------------------------------------------ */
/*  Articles & issues                                                  */
/* ------------------------------------------------------------------ */

/** View model for one magazine article in the page language. */
export function articleView(item, lang, helpers) {
  const orig = String(item.title || "").trim();
  const e = item.extra || {};
  let title, titleLang, original = "", machine = false, fallback = false;
  if (!orig || GENERIC_TITLE.test(orig)) {
    // Safety net: the sync caught a "Read" link label instead of the headline.
    title = slugTitle(item.url) || orig;
    titleLang = item.lang || "en";
    fallback = true;
  } else {
    const t = pick(item, "title", lang, helpers).trim() || orig;
    const ok = t !== orig && !degenerate(t);
    title = ok ? t : orig;
    machine = ok && hasMachine(item, lang);
    titleLang = ok ? lang : item.lang || lang;
    if (ok && item.lang && item.lang !== lang) original = orig;
  }
  let summary = pick(item, "summary", lang, helpers).trim();
  if (GENERIC_TITLE.test(summary) || degenerate(summary)) summary = "";
  const sumMachine = !!summary && summary !== String(item.summary || "").trim() && hasMachine(item, lang);
  const sectionOrig = String(e.section || "").trim();
  const sec = tr(item, "section", lang, sectionOrig);
  const author = String(e.author || "").trim();
  const dept = e.department === true || EVERY_ISSUE_SECTION.test(sectionOrig);
  return {
    id: item.id,
    url: item.url,
    pub: pubOf(item),
    title,
    titleLang,
    original,
    origLang: item.lang || "",
    summary,
    summaryLang: sumMachine ? lang : item.lang || lang,
    machine: machine || sumMachine,
    fallback,
    section: sec.text,
    sectionOrig,
    sectionLang: sec.lang,
    rank: dept ? 2 : FEATURED_SECTION.test(sectionOrig) ? 0 : 1,
    author: EMPTY_AUTHOR.test(author) ? "" : author,
    // The byline's place in the page language ("Nueva York, Nueva York" on /es/), as on /published/.
    authorLocation: EMPTY_AUTHOR.test(author) ? "" : (pick(item, "author_location", lang, helpers) || String(e.author_location || "")).trim(),
    free: e.free === true ? true : e.free === false ? false : null,
    isNew: !!item.is_new,
    date: item.date || null,
  };
}

function ymOf(v) {
  const m = String(v || "").match(/^(\d{4})-(\d{2})/);
  return m ? `${m[1]}-${m[2]}` : "";
}

/** Issue metadata (cover, theme, description…) from articles.json `issues` (list, or the raw {id: {...}} map). */
function issueMetaList(file) {
  if (EMPTY || !file || Array.isArray(file)) return [];
  const raw = file.issues;
  const list = Array.isArray(raw) ? raw : raw && typeof raw === "object" ? Object.values(raw) : [];
  return list.filter((m) => m && typeof m === "object");
}

/** Group articles into issues (newest first) and attach the issue metadata.
 *  `file` = the whole articles.json object (or a bare items array). pub = "gv" | "lv" | "" (both). */
export function groupIssues(file, pub) {
  const map = new Map();
  const ensure = (p, key) => {
    const id = `${p}-${key}`;
    if (!map.has(id)) map.set(id, { id, pub: p, key, label: "", topic: "", date: null, items: [], urls: new Set(), newCount: 0, meta: null });
    return map.get(id);
  };
  for (const it of itemsOf(file)) {
    if (it.kind && it.kind !== "article") continue;
    const p = pubOf(it);
    if (pub && p !== pub) continue;
    const e = it.extra || {};
    const key = /^\d{4}-\d{2}$/.test(e.issue_key || "") ? e.issue_key : ymOf(e.issue_key) || ymOf(e.issue_date) || ymOf(it.date) || "undated";
    const g = ensure(p, key);
    if (g.urls.has(it.url)) continue;          // same story listed twice on the source
    g.urls.add(it.url);
    g.items.push(it);
    if (!g.date && it.date) g.date = it.date;
    if (!g.label && e.issue_label) g.label = String(e.issue_label);
    if (!g.topic && (e.issue_theme || e.topic)) g.topic = String(e.issue_theme || e.topic);
    if (it.is_new) g.newCount++;
  }
  // Issues known from the magazine pages (cover + theme) even before their stories are listed.
  for (const m of issueMetaList(file)) {
    const p = m.publication === "lv" || m.publication === "gv" ? m.publication : pubOf(m);
    if (pub && p !== pub) continue;
    const key = /^\d{4}-\d{2}$/.test(m.key || "") ? m.key : ymOf(m.key) || ymOf(String(m.id || "").split(":")[1]);
    if (!key) continue;
    const g = ensure(p, key);
    if (!g.meta) g.meta = m;
    if (!g.label && m.label) g.label = String(m.label);
    if (!g.topic && m.theme) g.topic = String(m.theme);
  }
  const out = [...map.values()].map(({ urls, ...g }) => ({ ...g, count: g.items.length }));
  out.sort((a, b) => (a.key === "undated") - (b.key === "undated") || (a.key < b.key ? 1 : a.key > b.key ? -1 : a.pub.localeCompare(b.pub)));
  return out;
}

const monthName = (y, m, lang, withYear) =>
  new Intl.DateTimeFormat(LOCALES[lang] || "en-US", { month: "long", ...(withYear ? { year: "numeric" } : {}), timeZone: "UTC" }).format(new Date(Date.UTC(y, m - 1, 15)));

/** How many of those earlier issues /read/ shows itself (without JavaScript too); /read-archive.json
    (src/pages/read-archive.11ty.js) holds the rest, fetched when a visitor taps "Load older issues". The one
    number both read — the page as the global `readSsrArchive`, the JSON file by importing it — so the file
    always starts with the issue right after the page's last one. */
export const SSR_ARCHIVE = 8;

/** How many stories of each of those earlier issues the page holds itself (since November 2026: their whole tables
    of contents were 440 KB of the page's 670 KB, all inside folded rows). The rest of each issue's stories are in
    /read-archive.json (`more`, by issue id), added under its first ones by the issue's "Show all N stories" button
    (read.js); without JavaScript (no button), the rest are in a <noscript> list under the first ones (read.njk: plain
    links, never built by a browser that runs scripts), and the issue's "Read on …" link opens its table of contents
    on the magazine's site. The page reads it as the global `readSsrRows`, the JSON file by importing it. */
export const SSR_ROWS = 6;

/** Every issue that has stories, except the newest one of each publication (those are "current"). */
export function archiveIssues(file) {
  const all = groupIssues(file, "");
  const current = new Set();
  for (const p of ["gv", "lv"]) { const c = all.find((i) => i.pub === p); if (c) current.add(c.id); }
  return all.filter((i) => !current.has(i.id) && i.count > 0);
}

/** Localized issue label computed from the key: GV "October 2026"; LV "September–October 2026". */
export function issueLabel(issue, lang) {
  if (!issue) return "";
  const m = String(issue.key || "").match(/^(\d{4})-(\d{2})$/);
  if (!m) return issue.label || "";
  const y = Number(m[1]), mo = Number(m[2]);
  const lbl = issue.label || "";
  const bimonthly = issue.pub === "lv" ? !lbl || /[-–—\/]|\b(y|and)\b/i.test(lbl) : /[-–—\/]/.test(lbl);
  if (!bimonthly) return capFirst(monthName(y, mo, lang, true));
  const y2 = mo === 12 ? y + 1 : y, mo2 = mo === 12 ? 1 : mo + 1;
  const a = capFirst(monthName(y, mo, lang, false)), b = capFirst(monthName(y2, mo2, lang, false));
  return y2 === y ? `${a}–${b} ${y}` : `${a} ${y}–${b} ${y2}`;
}

/** Issue name for use inside a sentence ("For the {issue} issue"). Spanish: lower-case months and
 *  "de" before the year — "octubre de 2026", "septiembre–octubre de 2026" (as on the home page). */
function issueInSentence(key, pub, rawLabel, lang) {
  const s = issueLabel({ key, pub, label: rawLabel || (pub === "lv" ? "a-b" : "single") }, lang);
  return lang === "es" ? s.toLowerCase().replace(/(?<!\bde)\s+(\d{4})\b/g, " de $1") : s;
}

/** An issue's name from its key ("2026-09") — ONE style wherever La Viña's issues and deadlines are named
 *  (/contribute/ — themeView below —, Home, the Monthly toolkit, the district report, the monthly digest, the
 *  presentations): Grapevine "October 2026"; La Viña's bimonthly issue "September–October 2026" (Spanish
 *  "Septiembre–Octubre 2026"), inside a sentence (`sentence`) "septiembre–octubre de 2026". The data pipeline's
 *  own labels ("September / October 2026") are not used for it. "" without a key.
 *  scripts/notify/send_digest.py issue_name is the same rule. */
export function issueName(key, pub, lang, sentence = false) {
  if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(String(key || ""))) return "";
  const p = pub === "lv" ? "lv" : "gv";
  return sentence ? issueInSentence(key, p, "", lang) : issueLabel({ key, pub: p, label: p === "lv" ? "" : "single" }, lang);
}

/* Month names (EN + ES, with common abbreviations) → month number. */
const MONTHS = {
  january: 1, jan: 1, enero: 1, ene: 1, february: 2, feb: 2, febrero: 2, march: 3, mar: 3, marzo: 3,
  april: 4, apr: 4, abril: 4, abr: 4, may: 5, mayo: 5, june: 6, jun: 6, junio: 6, july: 7, jul: 7, julio: 7,
  august: 8, aug: 8, agosto: 8, ago: 8, september: 9, sept: 9, sep: 9, septiembre: 9, setiembre: 9,
  october: 10, oct: 10, octubre: 10, november: 11, nov: 11, noviembre: 11, december: 12, dec: 12, diciembre: 12, dic: 12,
};
/** "January 2027" / "Enero-Febrero 2027" → issue key "2027-01" (+ whether it spans two months). */
function parseIssueLabel(label) {
  const s = String(label || "").trim();
  const m = s.match(/^([A-Za-zÀ-ÿ]+)\.?(?:\s*(?:[-–—\/]|y|and|&)\s*([A-Za-zÀ-ÿ]+)\.?)?\s*(?:de\s+)?(\d{4})$/i);
  if (!m) return null;
  const m1 = MONTHS[m[1].toLowerCase()];
  const m2 = m[2] ? MONTHS[m[2].toLowerCase()] : null;
  if (!m1 || (m[2] && !m2)) return null;
  return { key: `${m[3]}-${String(m1).padStart(2, "0")}`, two: !!m2 };
}
/** "January 2027" / "Enero-Febrero 2027" → the same label in the page language (unchanged if unparseable). */
export function localizeIssueLabel(label, lang, pub) {
  const p = parseIssueLabel(label);
  if (!p) return String(label || "").trim();
  return issueLabel({ key: p.key, pub: pub || (p.two ? "lv" : "gv"), label: p.two ? "a-b" : "single" }, lang);
}
/** A displayed issue label ("Septiembre / Octubre 2026") for use inside a Spanish sentence or alt
 *  text → "septiembre–octubre de 2026" (same wording as the home page). English, and labels that
 *  are not a month + year, are returned unchanged. */
export function labelInSentence(label, lang, pub) {
  const s = String(label || "").trim();
  if (lang !== "es") return s;
  const p = parseIssueLabel(s);
  if (!p) return s;
  return issueInSentence(p.key, pub || (p.two ? "lv" : "gv"), p.two ? "a-b" : "single", lang);
}

/** Full view model of one issue for a language (cover, theme, description, sorted table of contents). */
export function issueView(issue, lang, helpers) {
  if (!issue) return null;
  const meta = issue.meta || null;
  const first = issue.items[0] || null;
  const views = issue.items.map((i) => articleView(i, lang, helpers));
  // Table of contents: theme section first, then the other sections (A–Z), "In every issue" last.
  const coll = new Intl.Collator(LOCALES[lang] || "en-US", { sensitivity: "base" });
  views.sort((a, b) => a.rank - b.rank || coll.compare(a.sectionOrig, b.sectionOrig) || coll.compare(a.title, b.title));

  // Label: La Viña's issue by the site's one name for it (issueName: "September–October 2026"); else the
  // rule-written i18n label from the issue metadata or the articles; else computed from the key.
  const label = (issue.pub === "lv" && issueName(issue.key, "lv", lang))
    || (meta && meta.i18n && meta.i18n.label && meta.i18n.label[lang])
    || (first && first.i18n && first.i18n.issue_label && first.i18n.issue_label[lang])
    || issueLabel(issue, lang);
  // Theme: issue metadata first, then the articles' issue_theme / topic.
  let theme = { text: "", lang: "", machine: false, original: "" };
  if (meta && meta.theme) theme = tr(meta, "theme", lang);
  else if (first && ((first.extra || {}).issue_theme || (first.extra || {}).topic)) {
    const e = first.extra;
    theme = e.issue_theme ? tr(first, "issue_theme", lang, e.issue_theme) : tr(first, "topic", lang, e.topic);
  }
  const desc = meta && meta.description ? tr(meta, "description", lang) : { text: "", lang: "", machine: false };
  const firstExtra = (first && first.extra) || {};
  const cover = meta ? localAsset(meta.cover) : "";
  return {
    id: issue.id, pub: issue.pub, key: issue.key,
    label, rawLabel: issue.label,
    topic: theme.text, topicLang: theme.lang || (issue.pub === "lv" ? "es" : "en"), topicMachine: theme.machine,
    description: desc.text, descriptionLang: desc.lang, descriptionMachine: desc.machine,
    cover,
    url: (meta && meta.url) || firstExtra.issue_url || "",
    hub: (meta && meta.hub) || "",
    count: issue.count, newCount: issue.newCount, date: issue.date,
    isNewIssue: issue.count > 0 && issue.newCount === issue.count,
    articles: views,
    featured: views.filter((v) => v.rank === 0),
    others: views.filter((v) => v.rank !== 0),
    featuredSection: (views.find((v) => v.rank === 0) || {}).section || "",
    featuredSectionLang: (views.find((v) => v.rank === 0) || {}).sectionLang || "",
    machineCount: views.filter((v) => v.machine).length,
    freeCount: views.filter((v) => v.free === true).length,
    subscriberCount: views.filter((v) => v.free === false).length,
    featuredCount: views.filter((v) => v.rank === 0).length,
  };
}

/** "2026-09" of the oldest story we saved (when the archive started), or "". */
export function archiveSince(file) {
  let min = "";
  for (const it of itemsOf(file)) {
    const ym = ymOf(it.first_seen);
    if (ym && (!min || ym < min)) min = ym;
  }
  return min;
}

/* ------------------------------------------------------------------ */
/*  PDFs: kits, catalogs, forms, related links                         */
/* ------------------------------------------------------------------ */
/* A document with language editions (extra.versions: scripts/sync/pdf_curate.py merges e.g. an English
   and a Spanish edition into ONE entry for the Documents page, search and What's New) counts here as each of
   its editions again: the GVR kit lists the English one, the RLV kit the Spanish one, and the Shop's
   catalog picks the copy in the page language. */
const EDITION_FIELDS = ["host", "filename", "size_bytes", "pages", "thumb", "upload_month", "referrers", "event_date", "orphan"];
function pdfEditions(v) {
  const out = [];
  for (const p of itemsOf(v)) {
    const vs = Array.isArray(p.extra && p.extra.versions) ? p.extra.versions.filter((e) => e && e.url) : [];
    if (vs.length < 2) { out.push(p); continue; }
    for (const e of vs) {
      const ex = { ...p.extra, doc_lang: e.lang, file_url: e.file_url || e.url };
      for (const k of EDITION_FIELDS) ex[k] = e[k] ?? null;
      delete ex.versions;
      out.push({
        ...p, id: e.id || p.id, url: e.url, title: e.title || p.title, lang: e.title_lang || e.lang,
        i18n: { ...(p.i18n || {}), title: e.i18n_title || {} }, machine: e.machine || [], date: e.date ?? p.date,
        category: e.category || p.category, tags: Array.isArray(e.tags) ? e.tags : p.tags, extra: ex,
      });
    }
  }
  return out;
}

function pdfText(item) {
  const e = item.extra || {};
  const bits = [item.title, basename(e.file_url || item.url), ...(e.link_texts || []), item.category, ...(item.tags || [])];
  return safeDecode(bits.filter(Boolean).join(" "))
    .replace(/(?<=\p{Ll})(?=\p{Lu})/gu, " ")   // "EditorialCalendar" → "Editorial Calendar"
    .replace(/[_\-.%]+/g, " ");
}
const tagsOf = (item) => [...(Array.isArray(item.tags) ? item.tags : []), item.category].filter(Boolean).map(String);
const hasTag = (item, t) => tagsOf(item).includes(t);

/** Clean, human title for a PDF.
 *  The title stays in its ORIGINAL language (it is the document's real name, and
 *  the document itself is in that language). When a translation exists for the
 *  page language it is returned separately as a small `gloss`; `machine` says
 *  whether that translation is automatic (hand-written ones from
 *  data/translations/overrides.yml are shown too, without the "Auto-translated" mark). */
export function pdfTitleInfo(item, lang, helpers) {
  const e = item.extra || {};
  const orig = String(item.title || "").trim();
  const fileTitle = cleanFileTitle(basename(e.file_url || item.url));
  const bad = !orig || GENERIC_TITLE.test(orig) || LINKISH_TITLE.test(orig);
  // Real titles keep their punctuation ("By-The-Month Order Form"); only file-name-like ones are cleaned.
  const tidy = (s) => (looksLikeFileName(s) ? cleanFileTitle(s) : safeDecode(s).replace(/\s{2,}/g, " ").trim());
  const title = bad ? fileTitle || orig : tidy(orig) || orig;
  const tLang = (item.lang && item.lang !== "und" ? item.lang : "") || docLang(item);
  let gloss = "";
  if (!bad && tLang && tLang !== lang) {
    const t = tidy(pick(item, "title", lang, helpers).trim());
    if (t && squash(t) !== squash(title) && !degenerate(t) && t.length <= title.length * 2.5 + 12) gloss = t;
  }
  return { title, lang: tLang, gloss, glossLang: lang, machine: !!gloss && hasMachine(item, lang) };
}
export function pdfTitle(item, lang, helpers) { return pdfTitleInfo(item, lang, helpers).title; }

const byDateDesc = (a, b) => String(b.date || b.extra?.upload_month || "").localeCompare(String(a.date || a.extra?.upload_month || ""));

/* Crawler sub-types (tags / category) → kit group. */
const TAG_GROUP = {
  news: "news", catalog: "news",
  guidelines: "guides", workbook: "guides", service: "guides",
  postcard: "flyers", flyer: "flyers",
  "order-form": "forms",
  literature: "other",
};
/** Sub-type of a kit PDF: the crawler's tag first, keywords in the title/file name as a fallback. */
export function kitGroup(item) {
  for (const t of tagsOf(item)) if (TAG_GROUP[t]) return TAG_GROUP[t];
  const t = pdfText(item);
  if (/\b(order|pedido|form|formulario|pagador|prices?|precios?|back issue|ediciones anteriores|by the month|por ejemplar)\b|subscri|suscri/i.test(t)) return "forms";
  if (/\b(postcard|postal|pc|flyer|volante|poster|cartel|bookmark|marcalibros?|marcador)\b/i.test(t)) return "flyers";
  if (/\b(news|noticias|newsletter|bolet[ií]n)\b|cat[aá]logo?\b/i.test(t)) return "news";
  if (/\b(play|plays|skit|obra|sketch|carol)\b|victor e|man in the bed/i.test(t)) return "other";
  if (/\b(handbook|manual|workbook|libro de trabajo|guides?|gu[ií]as?|guidelines|pautas|checklist|chequeo|today|hoy|self support|automantenimiento|autonom[ií]a|workshop|taller(es)?|pol[ií]tica|history|historia|editorial|calendar|temas|traditions?|tradiciones|12 ways|12 maneras)\b/i.test(t)) return "guides";
  if (/\b(new|nuevos?|book|libros?|audio|audiobook|audiolibro|descarga|download|app|apps|aplicaciones|ctm|carry the message|lleva el mensaje|instagram|youtube|podcast)\b/i.test(t)) return "flyers";
  return "other";
}

/** Magazine catalogs (tag/category "catalog"; or "catalog" in the name — but never postcards or forms).
 *  The same file posted on both sites (GV_Catalog_2026.pdf = LV_Catalogo_2026.pdf: same size and
 *  page count) is shown once — the copy whose title is in the page language (else the page
 *  language's magazine) wins. */
export function catalogItems(pdfs, lang) {
  const seen = new Set();
  const found = [];
  for (const p of pdfEditions(pdfs)) {
    if (hasTag(p, "postcard") || hasTag(p, "order-form") || hasTag(p, "flyer")) continue;
    const t = pdfText(p);
    const isCat = hasTag(p, "catalog") || (/cat[aá]logo?s?\b|catalogue/i.test(t) && !/\b(postcard|postal|pc|order|pedido)\b/i.test(t));
    if (!isCat || seen.has(p.url)) continue;
    seen.add(p.url);
    found.push(p);
  }
  const homePub = lang === "es" ? "lv" : "gv";
  const rank = (p) => (lang && p.lang === lang ? 0 : 2) + (pubOf(p) === homePub ? 0 : 1);
  const sameFile = (p) => {
    const e = p.extra || {};
    return Number(e.size_bytes) > 0 ? `${Number(e.size_bytes)}|${Number(e.pages) || 0}` : "";
  };
  const best = new Map();
  for (const p of found) {
    const k = sameFile(p);
    if (!k) continue;
    const cur = best.get(k);
    if (!cur || rank(p) < rank(cur) || (rank(p) === rank(cur) && byDateDesc(p, cur) < 0)) best.set(k, p);
  }
  const out = found.filter((p) => { const k = sameFile(p); return !k || best.get(k) === p; });
  return out.sort(byDateDesc);
}

/** Official order & subscription forms, split by publication: { gv: [...], lv: [...] } (newest first). */
export function formItems(pdfs) {
  const out = { gv: [], lv: [] };
  const seen = new Set();
  for (const p of pdfEditions(pdfs).slice().sort(byDateDesc)) {
    if (!(hasTag(p, "order-form") || (kitGroup(p) === "forms" && (p.category === "gvr" || p.category === "rlv")))) continue;
    const k = squash(cleanFileTitle(p.title || basename(p.url)));
    if (seen.has(p.url) || seen.has(k)) continue;
    seen.add(p.url); seen.add(k);
    out[p.category === "rlv" ? "lv" : p.category === "gvr" ? "gv" : pubOf(p)].push(p);
  }
  return out;
}

/** Newest PDFs whose name matches a keyword regex (for "related downloads" boxes). */
export function pdfsMatching(pdfs, pattern, n = 4) {
  let re;
  try { re = new RegExp(pattern, "i"); } catch { return []; }
  const seen = new Set();
  const out = [];
  const sorted = pdfEditions(pdfs).slice().sort(byDateDesc);
  for (const p of sorted) {
    if (!re.test(pdfText(p))) continue;
    const k = squash(cleanFileTitle(p.title || basename(p.url)));
    if (seen.has(p.url) || seen.has(k)) continue;
    seen.add(p.url); seen.add(k);
    out.push(p);
    if (out.length >= n) break;
  }
  return out;
}

/** Writer's toolkit for the Share-your-story page: one PDF per need, in this order. */
const WRITER_KIT = [
  /writing workshop|taller(es)? de escritura/i,
  /record your story guidelines|gu[ií]a.*graba/i,
  /guidelines for contributing|contributing to (the )?(gv|grapevine)/i,
  /pautas para colaborar|gu[ií]a para (las )?contribuciones/i,
];
export function writerKit(pdfs, n = 4) {
  const all = pdfEditions(pdfs).slice().sort(byDateDesc);
  const out = [];
  const seen = new Set();
  for (const re of WRITER_KIT) {
    const p = all.find((x) => !seen.has(x.url) && re.test(pdfText(x)) && !hasTag(x, "postcard"));
    if (p) { seen.add(p.url); out.push(p); }
    if (out.length >= n) break;
  }
  return out;
}

/* ------------------------------------------------------------------ */
/*  Editorial themes & deadlines                                       */
/* ------------------------------------------------------------------ */
function themeView(it, pub, lang, helpers) {
  const e = it.extra || {};
  const origTheme = String(it.title || e.theme || "").trim();
  const t = pick(it, "title", lang, helpers).trim();
  const ok = t && t !== origTheme && !degenerate(t);
  const theme = ok ? t : origTheme;
  const machine = ok && hasMachine(it, lang);
  let summary = pick(it, "summary", lang, helpers).trim();
  if (degenerate(summary)) summary = String(it.summary || "").trim();
  // (its words in the page's language — hand-written ones too, never only a machine's: La Viña's 2028 prompts)
  const sumOther = !!summary && summary !== String(it.summary || "").trim();
  const sumMachine = sumOther && hasMachine(it, lang);
  const key = /^\d{4}-\d{2}$/.test(e.issue_key || "") ? e.issue_key : (parseIssueLabel(e.issue_label) || {}).key || "";
  return {
    item: it, theme,
    themeLang: ok ? lang : it.lang || lang,
    original: ok && it.lang && it.lang !== lang ? origTheme : "",
    origLang: it.lang || "",
    machine,
    summary, summaryLang: sumOther ? lang : it.lang || lang, summaryMachine: sumMachine,
    issueKey: key,
    issueLabel: key ? issueInSentence(key, pub, e.issue_label, lang) : localizeIssueLabel(e.issue_label, lang, pub),
    // Grapevine's suggested topics: "department" (in every issue) or "always_needed" (scripts/sync/editorial.py)
    topicType: /^(department|always_needed)$/.test(e.topic_type || "") ? e.topic_type : "",
    url: it.url,
  };
}

/** One publication's editorial calendar for a language:
 *  { upcoming (dated, soonest first; [0].isNext), evergreen (suggested topics with no deadline — both magazines':
 *    La Viña's temas sugeridos, Grapevine's departments and what it always needs; what it "always needs" first, then
 *    in the page language's alphabetical order), past (recently closed), total, calendarPdf, guidelinesUrl }. */
export function editorialFor(items, pub, helpers, lang, pastN = 3) {
  const today = todayChicagoNoon();
  const thisMonth = today.toISOString().slice(0, 7);
  const rows = [];
  const evergreen = [];
  let calendarPdf = "", guidelinesUrl = "";
  const seen = new Set();
  for (const it of itemsOf(items)) {
    if (pubOf(it) !== pub) continue;
    const e = it.extra || {};
    if (!calendarPdf && /^https?:\/\//.test(e.pdf_url || "")) calendarPdf = e.pdf_url;
    if (!guidelinesUrl && /^https?:\/\//.test(e.guidelines_url || "")) guidelinesUrl = e.guidelines_url;
    const v = themeView(it, pub, lang, helpers);
    const dl = ymdNoon(e.deadline);
    const dedupe = `${squash(v.theme)}|${e.deadline || ""}|${v.issueKey}`;
    if (seen.has(dedupe)) continue;
    seen.add(dedupe);
    if (e.evergreen === true || (!dl && !v.issueKey)) { evergreen.push(v); continue; }
    if (!dl) {
      // Calendar entries without a deadline: reprint ("Classic") issues are not a call
      // for stories, and past issues are over. Keep only future ones.
      if (CLASSIC_ISSUE.test(`${it.title || ""} ${it.summary || ""}`) || (v.issueKey && v.issueKey < thisMonth)) continue;
      rows.push({ ...v, deadline: null, days: null, past: false });
      continue;
    }
    const days = Math.round((dl - today) / 864e5);
    // yearMark: the year a date tile says under its day, for a deadline a year or more ahead — La Viña's 2028 themes
    // came out in December 2026, so its list had two days "Apr 3" (2027's and 2028's)
    rows.push({ ...v, deadline: String(e.deadline).slice(0, 10), days, past: days < 0, yearMark: days >= 365 ? String(e.deadline).slice(0, 4) : "" });
  }
  const upcoming = rows.filter((r) => !r.past).sort((a, b) =>
    (a.deadline ? 0 : 1) - (b.deadline ? 0 : 1) || String(a.deadline || a.issueKey).localeCompare(String(b.deadline || b.issueKey)) || String(a.issueKey).localeCompare(String(b.issueKey)));
  const past = rows.filter((r) => r.past).sort((a, b) => String(b.deadline).localeCompare(String(a.deadline))).slice(0, pastN);
  if (upcoming[0] && upcoming[0].deadline) upcoming[0].isNext = true;
  const coll = new Intl.Collator(LOCALES[lang] || "en-US", { sensitivity: "base" });
  const rank = (v) => (v.topicType === "always_needed" ? 0 : 1);
  evergreen.sort((a, b) => rank(a) - rank(b) || coll.compare(a.theme, b.theme));
  return { upcoming, evergreen, past, total: upcoming.length + evergreen.length + past.length, calendarPdf, guidelinesUrl };
}

/** The story recorder's "What will you talk about?" list (partials/story-recorder.njk → #rec-config topics; recorder.js):
 *  eds = { gv: editorialFor(…"gv"…), lv: editorialFor(…"lv"…) } as Share your story has them (in the page's language)
 *  → { gv: [...], lv: [...] },
 *  each the coming issues' themes (soonest first, at most maxDated) then the suggested topics (at most maxTopics), as
 *  { i (its place), t (the magazine's own words: what is said, and goes into the e-mail — La Viña's verbatim), l (their
 *  language), g (the page language's words, "" when the same), m (g is a machine translation), d (the deadline
 *  "YYYY-MM-DD", "" for none), dated }. A theme listed twice (two issues) comes once. No count of days: the visitor's
 *  device counts them from d (recorder.js topicText), so the built page says the same every day and only a theme that
 *  comes or goes gives /contribute/ a new lastmod (eleventy/lastmod.js). */
export function recorderTopics(eds, maxDated = 8, maxTopics = 30) {
  const out = {};
  for (const pub of ["gv", "lv"]) {
    const ed = (eds && eds[pub]) || {};
    const seen = new Set();
    const list = [];
    const add = (r, dated) => {
      const t = String((r && (r.original || r.theme)) || "").replace(/\s+/g, " ").trim();
      const key = squash(t);
      if (!t || !key || seen.has(key)) return;
      seen.add(key);
      const g = r.original ? String(r.theme || "").trim() : "";
      list.push({ i: list.length, t, l: (r.original ? r.origLang : r.themeLang) || (pub === "lv" ? "es" : "en"),
        g: g && g !== t ? g : "", m: !!(g && g !== t && r.machine), d: dated && r.deadline ? String(r.deadline).slice(0, 10) : "",
        dated });
    };
    arr(ed.upcoming).filter((r) => !r.past).slice(0, maxDated).forEach((r) => add(r, true));
    arr(ed.evergreen).slice(0, maxTopics).forEach((r) => add(r, false));
    out[pub] = list;
  }
  return out;
}

/* ------------------------------------------------------------------ */
/*  Share your story: the two deadline cards side by side               */
/* ------------------------------------------------------------------ */
/* /contribute/#deadlines shows Grapevine's card and La Viña's side by side, stretched to one height (contribute.njk
   themeList, community.css .cm-dl-pair). What each holds differs — Grapevine: a long next theme, dated rows, a few
   suggested topics; La Viña: a short next theme, rows whose Spanish words come with their English ones, many topic
   tiles — and so does what the words take in each language (the magazine in the OTHER language has its own words
   under the translation, and La Viña's tiles a "Record a story on this topic" link). So how many deadline rows and
   topic tiles each card shows before its "Show all" is worked out for each page from its data (deadlineLayout): the
   numbers that make the two cards end closest together, each as near 3 rows and 10 tiles as that allows — no blank
   band under the shorter card, and no tile stretched far beyond its words (the shorter card's tiles share what is
   left: topicChip). Where a card's deadline rows run in two columns (from 42rem: bands e and f), an even number of
   them (or all it has), so the last row is never alone with half of it empty.
   It is done for each band of widths at which the cards stand side by side (DL_BANDS: the width of their section in
   rem of the reading text size — the container query of .cm-dl-pair, so a larger text setting moves the page to a
   narrower band, never breaks it); community.css hides an item marked cm-dl-hide-<band> there, "n" and "m" being one
   card under the other (the usual numbers: DL_USUAL; "m" from DL_STACKED_WIDE, a tablet's width, where the rows run
   in two columns — four of them). The heights are estimates in rem (dlCardHeight) from the cards' own layout —
   paddings, line heights, columns (@2xl rows, @md / @4xl tiles) — and each text wrapped word by word with Inter's
   character widths (textLines) — within about 1rem of each block as a browser draws it (October 2026, 1024–1920px,
   both languages). tests/test_r13_u1_gvtopics.py tests the numbers; tests/browser/test_r13_u1_deadline_cards.py that
   the two cards end together in a real browser. A change to the cards' layout (paddings, line heights, columns, the
   words under a tile) needs the same change here. */
// The section's width (rem) where each band starts — ending where the next starts, the last at the site's widest
// (container-page 120rem less its gutters): a card is (width − 1.5) / 2. Band e starts where a card reaches 42rem
// (@2xl: its deadline rows in two columns). community.css repeats these numbers (a test keeps them equal).
export const DL_BANDS = [
  { band: "a", from: 59.5 },        // 1024px at 100 % text (side by side from here)
  { band: "b", from: 66 },
  { band: "c", from: 72.5 },        // 1280px
  { band: "d", from: 79 },          // 1440px
  { band: "e", from: 85.5 },        // 1475px
  { band: "f", from: 98, to: 111 }, // 1680px; 1920px and wider: 111rem
];
const DL_USUAL = { rows: 3, tiles: 8 };      // contribute.njk: one card under the other
// One card under the other on a wider screen (band "m": the section from 42.25rem — its card from 42rem, @2xl, with
// its 1px borders to spare — up to where the cards stand side by side): the rows in two columns, so four
export const DL_STACKED_WIDE = 42.25;
const DL_TABLET = { rows: 4, tiles: 8 };
const DL_TWO_COLS = 42;                       // a card from this width (rem) has its deadline rows in two columns
const DL_WIDE = { rows: 3, tiles: 10 };      // side by side, before the cards are balanced
const DL_MAX = { rows: 8, tiles: 14 };
// The width of a character in em: Inter's (measured in a browser with the site's own font files, grouped — narrow
// i/l/punctuation, t/f/r, most lower-case letters, capitals, wide C/D/G/O…, m/w, M/W), times the face of the text
// (semibold; italic; Fraunces, the next theme's title, is narrower)
const EM = { reg: 1, semi: 1.03, ital: 1, display: 0.85 };
function charEm(c) {
  if (/[ijlI.,:;'’!¡·í|]/.test(c)) return 0.26;
  if (c === " ") return 0.28;
  if (/[tfr()/1]/.test(c)) return 0.37;
  if (/[-–?¿]/.test(c)) return 0.49;
  if (/[mw]/.test(c)) return 0.85;
  if (/[MW—]/.test(c)) return 0.96;
  if (/[CDGHNOQUÓÚ]/.test(c)) return 0.74;
  if (/\d/.test(c)) return 0.62;
  if (/\p{Lu}|&/u.test(c)) return 0.64;
  return 0.58;
}
const wordEm = (w) => [...w].reduce((s, c) => s + charEm(c), 0);

/** How many lines a text takes in a box `widthRem` wide at `sizeRem` (face: EM): wrapped word by word. */
export function textLines(text, widthRem, sizeRem, face = 1) {
  const words = String(text || "").split(/\s+/).filter(Boolean);
  if (!words.length) return 0;
  const k = sizeRem * face, space = 0.28 * k, max = Math.max(4, widthRem);
  let lines = 1, cur = 0;
  for (const w of words) {
    const ww = wordEm(w) * k;
    if (!cur) cur = ww;
    else if (cur + space + ww <= max) cur += space + ww;
    else { lines += 1; cur = ww; }
  }
  return lines;
}

/** The height (rem) of one card side by side at card width `card` (rem) — its header aside: the same in both —
 *  showing `rows` rows after the next deadline and `tiles` topic tiles. ed: editorialFor's view (+ pub); words:
 *  { note, sub, forIssue(r), due, action(r) } — the texts whose length counts (action: the line under a topic);
 *  parts (optional): filled with each block's height (next, rows, showRows, topics, past, note; total), to compare
 *  with the page in a browser. */
export function dlCardHeight(ed, card, rows, tiles, words = {}, parts = null) {
  const up = arr(ed && ed.upcoming), ev = arr(ed && ed.evergreen), past = arr(ed && ed.past);
  const next = up.filter((r) => r.isNext), rest = up.filter((r) => !r.isNext);
  const inner = card - 2.5;                                   // the body's p-5
  const P = { next: 0, rows: 0, showRows: 0, topics: 0, past: 0, note: 0 };
  for (const r of next) {                                    // the next deadline: p-5 pl-6, its eyebrow, the big number
    const w = inner - 2.75 - 4.75 - 1;
    const text = textLines(r.theme, w, 1.25, EM.display) * 1.72 + (r.original ? 1 : 0) + (r.issueLabel ? 1.5 : 0) + 1.5;
    const sum = r.summary ? 0.75 + Math.min(3, textLines(r.summary, inner - 2.75, 0.875, EM.reg)) * 1.42 : 0;
    P.next += 2.5 + 1.6 + Math.max(5.1, text) + sum + (r.summaryMachine ? 1.5 : 0) + (r.deadline ? 3 : 0);
  }
  const shownRows = rest.slice(0, rows);
  if (shownRows.length) {                                    // one or two columns (@2xl: the card from 42rem)
    const cols = card >= DL_TWO_COLS ? 2 : 1;
    const w = (inner - (cols - 1)) / cols - 0.5 - 3.5 - 0.75;
    // (the date tile: a third line, the year, for a deadline a year or more ahead)
    const h = shownRows.map((r) => Math.max(r.yearMark ? 5.6 : 4.6, 1 + textLines(r.theme, w, 1, EM.semi) * 1.375 + (r.original ? 1 : 0)
      + textLines(`${words.forIssue ? words.forIssue(r) : ""} · ${words.due || ""}`, w, 0.75, EM.reg) + (r.deadline ? 1.5 : 0)));
    for (let i = 0; i < h.length; i += cols) P.rows += Math.max(...h.slice(i, i + cols)) + (i ? 0.25 : 0);
    if (rest.length > rows) P.showRows = 2.25;               // "Show all N deadlines"
  }
  const shownTiles = ev.slice(0, tiles);
  if (shownTiles.length) {                                   // its title, the line under it, the tiles (@md / @4xl)
    const cols = card >= 56 ? 3 : card >= 28 ? 2 : 1;
    const w = (inner - 0.5 * (cols - 1)) / cols - 1.5 - 1.625;
    const h = shownTiles.map((r) => {
      const action = words.action ? words.action(r) : "";
      return 1.25 + textLines(r.theme + (r.machine ? " xx" : ""), w, 0.875, EM.semi) * 1.2
        + (r.original ? textLines(r.original, w, 0.75, EM.ital) : 0)
        // La Viña's link sits in a line box of the card's own line height; Grapevine's tag is a block
        + (action ? (ed.pub === "lv" ? 0.45 : 0.125) + textLines(`${action} xx`, w, 0.75, EM.semi) : 0);
    });
    let g = 0;
    for (let i = 0; i < h.length; i += cols) g += Math.max(...h.slice(i, i + cols)) + (i ? 0.5 : 0);
    P.topics = (up.length ? 1.25 : 0) + 1.625 + textLines(words.sub || "", inner, 0.875, EM.reg) * 1.25 + 0.75 + g
      + (ev.length > tiles ? 2.75 : 0);                      // "Show all N topics"
  }
  if (past.length) P.past = 3.3;                             // "Recently closed" (folded)
  P.note = 1.5 + textLines(words.note || "", card - 3, 0.75, EM.reg) * 1.22;
  const blocks = [P.next, P.rows, P.showRows, P.topics, P.past].filter((b) => b > 0);
  const total = 2.5 + blocks.reduce((s, b) => s + b, 0) + 0.75 * Math.max(0, blocks.length - 1) + P.note;
  if (parts) Object.assign(parts, P, { total });
  return total;
}

/** The numbers one card may show side by side: rows after the next deadline 2–8, tiles in twos from 6 to 14 (fewer than
 *  the 8 of one card under the other where that balances the two: in December 2026 Grapevine had 4 coming themes
 *  and its 8 topics, all of them shown, and La Viña with 8 tall tiles still ended a whole row of tiles below it) — or all
 *  it has; never a "Show all" that would hold back a single row, or fewer than three tiles. evenRows (its rows in two
 *  columns): an even number of rows, or all it has. */
function dlChoices(ed, evenRows = false) {
  const rest = arr(ed.upcoming).filter((r) => !r.isNext).length, ev = arr(ed.evergreen).length;
  const some = (all, opts, max) => (all <= max ? [all, ...opts.filter((n) => n <= all - (max === DL_MAX.rows ? 2 : 3))] : opts);
  const rows = some(rest, [2, 3, 4, 5, 6, 7, 8], DL_MAX.rows).filter((n) => !evenRows || n % 2 === 0 || n === rest);
  const tiles = some(ev, [6, 8, 10, 12, 14], DL_MAX.tiles);
  const out = [];
  for (const r of new Set(rows)) for (const t of new Set(tiles)) out.push({ rows: r, tiles: t });
  return out;
}

/** How many deadline rows (after the next deadline) and topic tiles each card shows before its "Show all" — one
 *  under the other ("n": the usual 3 and 8; "m", where its rows run in two columns: 4 and 8) and at each band of
 *  DL_BANDS → { gv: { rows: {n, m, a, …, f}, tiles: {…}, rowsMax, rowsMin, tilesMax, tilesMin }, lv: {…} }. For each
 *  band, of every pair of choices (dlChoices — an even number of rows where they run in two columns) the one with the
 *  least cost at three card widths in the band (its narrowest, middle and widest): the difference between the two
 *  cards' heights, plus a quarter of how far each card's height moves from what it is with 3 rows and 10 tiles
 *  (DL_WIDE) — the closest ending with the fewest changes. words: { gv, lv } → dlCardHeight's words. */
export function deadlineLayout(gvEd, lvEd, words = {}) {
  const eds = { gv: { pub: "gv", ...(gvEd || {}) }, lv: { pub: "lv", ...(lvEd || {}) } };
  const usual = (ed, U = DL_USUAL) => ({ rows: Math.min(U.rows, arr(ed.upcoming).filter((r) => !r.isNext).length),
    tiles: Math.min(U.tiles, arr(ed.evergreen).length) });
  const res = {};
  for (const pub of ["gv", "lv"]) {
    const n = usual(eds[pub]), m = usual(eds[pub], DL_TABLET);
    res[pub] = { rows: { n: n.rows, m: m.rows }, tiles: { n: n.tiles, m: m.tiles } };
  }
  DL_BANDS.forEach(({ band, from, to }, i) => {
    const end = to || DL_BANDS[i + 1].from;
    const cards = [from, (from + end) / 2, end].map((w) => (w - 1.5) / 2);
    const two = cards[0] >= DL_TWO_COLS;                  // the rows in two columns all through the band (e, f)
    const cg = dlChoices(eds.gv, two), cl = dlChoices(eds.lv, two);
    const H = (pub, c) => cards.map((card) => dlCardHeight(eds[pub], card, c.rows, c.tiles, words[pub]));
    const base = { gv: H("gv", usual(eds.gv, DL_WIDE)), lv: H("lv", usual(eds.lv, DL_WIDE)) };
    const hg = cg.map((c) => ({ c, h: H("gv", c) })), hl = cl.map((c) => ({ c, h: H("lv", c) }));
    let best = null;
    for (const g of hg) {
      for (const l of hl) {
        let cost = 0;
        for (let k = 0; k < cards.length; k++) {
          cost += Math.abs(g.h[k] - l.h[k]) + 0.25 * (Math.abs(g.h[k] - base.gv[k]) + Math.abs(l.h[k] - base.lv[k]));
        }
        if (!best || cost < best.cost - 1e-9) best = { cost, g: g.c, l: l.c };
      }
    }
    for (const [pub, c] of [["gv", best.g], ["lv", best.l]]) {
      res[pub].rows[band] = c.rows;
      res[pub].tiles[band] = c.tiles;
    }
  });
  for (const pub of ["gv", "lv"]) {                     // the most / fewest any width shows (contribute.njk's loops)
    for (const k of ["rows", "tiles"]) {
      const v = Object.values(res[pub][k]);
      res[pub][`${k}Max`] = Math.max(...v);
      res[pub][`${k}Min`] = Math.min(...v);
    }
  }
  return res;
}

/** The classes of the i-th (0-based) deadline row or topic tile (shown: deadlineLayout's rows / tiles of one card):
 *  in the card's list it hides at the bands that show fewer than i + 1; its copy under "Show all" (twin) hides at the
 *  bands that show it in the list. "Show all" itself (i = how many there are − 1, twin) hides where the list shows
 *  them all. */
export function dlHide(i, shown, twin = false) {
  return Object.keys(shown || {}).filter((band) => (twin ? i < shown[band] : i >= shown[band]))
    .map((band) => `cm-dl-hide-${band}`).join(" ");
}

/* ------------------------------------------------------------------ */
/*  Published writers (data/site/spotlight.json — docs/DATA_SCHEMA.md) */
/* ------------------------------------------------------------------ */
/* db.spotlight when the data loader provides it; otherwise the site file is read from disk
   (once per build), so the /read/ and /contribute/ link cards work either way. */
let spotlightDisk;
function spotlightFile(v) {
  if (EMPTY) return null;
  if (v && typeof v === "object" && Array.isArray(v.items) && (v.items.length || v.counts)) return v;
  if (spotlightDisk === undefined) {
    try { spotlightDisk = JSON.parse(fs.readFileSync(path.join("data", "site", "spotlight.json"), "utf8")); } catch { spotlightDisk = null; }
    if (!spotlightDisk || !Array.isArray(spotlightDisk.items)) spotlightDisk = null;
  }
  return spotlightDisk;
}

/* The day a spotlight story counts as published (YYYY-MM-DD): extra.pub_date, else its date —
   the same rule as /published/ (published.js) and the spotlight's own list (community.js). */
function spotDate(i) {
  const p = String((i && i.extra && i.extra.pub_date) || "").slice(0, 10);
  return /^\d{4}-\d{2}-\d{2}$/.test(p) ? p : (String((i && i.date) || "").match(/^\d{4}-\d{2}-\d{2}/) || [""])[0];
}

/** Link-card numbers for the /published/ page: writers from Area 65 and from all of Texas (Area 65
 *  included) whose stories came out in the last `days` days (default: spotlight.home_days, 60).
 *  Same window as the home page and /published/: counted from TODAY in Central time (the day the
 *  site is built — NOT spotlight.today, the data-build day), story date (extra.pub_date, else
 *  date) >= today − days, inclusive and open-ended at the top; articles with a link only, each
 *  story once. So a rebuild after a failed data sync, or for a code change, still agrees with
 *  the home page on the same day.
 *  → null without data, else { days, area: {stories, writers, list, dates}, texas: {…}, all }
 *  list = newest distinct named writers [{ name, place: {en, es}, pub, date }] (max 4);
 *  dates = "YYYY-MM-DD" per writer counted (writers === dates.length) for the in-browser recount. */
export function spotlightSummary(file, days) {
  const f = spotlightFile(file);
  if (!f) return null;
  const n = Math.max(1, Math.round(Number(days) || Number(f.home_days) || 60));
  const cutoff = new Date(todayChicagoNoon().getTime() - n * 864e5).toISOString().slice(0, 10);
  const seen = new Set();
  const inWindow = live(f.items)
    .filter((i) => {
      if (i.kind !== "article" || !i.url) return false;
      const d = spotDate(i);
      if (!d || d < cutoff) return false;
      const key = i.id || i.url;
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    })
    .sort((a, b) => spotDate(b).localeCompare(spotDate(a)) || String(a.title || "").localeCompare(String(b.title || "")));
  const scopeOf = (i) => (i.extra && i.extra.geo && i.extra.geo.scope) || "unknown";
  // `dates` = one entry per writer counted (the day of their NEWEST story in the window; an
  // unnamed byline counts once per story), so the browser can recount the window with the
  // visitor's own date (read.js recountSpot) — writers can only leave it, newest-last first.
  const tally = (items) => {
    const seen = new Set(), list = [], dates = [];
    for (const i of items) {
      const e = i.extra || {}, g = e.geo || {};
      const name = EMPTY_AUTHOR.test(String(e.author || "")) ? "" : String(e.author).trim();
      const where = g.city || g.label_en || e.author_location || "";
      const d = spotDate(i);
      if (!name) { dates.push(d); continue; }              // unnamed bylines: one writer per story
      const key = squash(name) + "|" + squash(where);
      if (seen.has(key)) continue;                         // items are newest first: first = newest
      seen.add(key);
      dates.push(d);
      if (list.length < 4) {
        const city = String(g.city || "").trim();
        list.push({ name, pub: pubOf(i), date: d, place: { en: city || g.label_en || "", es: city || g.label_es || g.label_en || "" } });
      }
    }
    return { stories: items.length, writers: dates.length, list, dates };
  };
  return {
    days: n,
    area: tally(inWindow.filter((i) => scopeOf(i) === "neta65")),
    texas: tally(inWindow.filter((i) => scopeOf(i) === "neta65" || scopeOf(i) === "texas")),
    all: inWindow.length,
  };
}

/* ------------------------------------------------------------------ */
/*  Icon sprite for the Read page                                      */
/* ------------------------------------------------------------------ */
/* The Read page repeats a few small icons on every story (hundreds of them): each is drawn
   once as a <symbol> ({% readSprite %}, emitted once per page) and referenced with
   {% ricon "name", "classes" %} → <svg class="icon …"><use href="#ri-name"/></svg>
   (~110 bytes instead of ~400–480 of inline SVG). Same idea as {% micon %} in media.js;
   other icons keep using the shared {% icon %} shortcode. */
const READ_SPRITE = ["arrow-up-right", "key-round", "lock-open", "languages", "share-2"];
let readSpriteCache = null;
function iconFile(name) {
  const local = path.join("src/_includes/icons", `${name}.svg`);
  if (fs.existsSync(local)) return local;
  try { return path.join(path.dirname(require.resolve("lucide-static/package.json")), "icons", `${name}.svg`); } catch { return ""; }
}
export function readSprite() {
  if (readSpriteCache) return readSpriteCache;
  const parts = [];
  for (const name of READ_SPRITE) {
    const file = iconFile(name);
    if (!file || !fs.existsSync(file)) { buildWarning("read", `sprite: missing icon ${name}`); continue; }
    const svg = fs.readFileSync(file, "utf8").replace(/<!--.*?-->/gs, "");
    const inner = (svg.match(/<svg[^>]*>([\s\S]*)<\/svg>/) || [])[1] || "";
    const sw = (svg.match(/stroke-width="([\d.]+)"/) || [])[1] || "2";
    parts.push(`<symbol id="ri-${name}" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round">${inner.trim()}</g></symbol>`);
  }
  readSpriteCache = `<svg xmlns="http://www.w3.org/2000/svg" style="position:absolute;width:0;height:0;overflow:hidden" aria-hidden="true" focusable="false">${parts.join("")}</svg>`;
  return readSpriteCache;
}
export function ricon(name, cls = "size-5") {
  if (!READ_SPRITE.includes(name)) buildWarning("read", `ricon: "${name}" is not in READ_SPRITE`);
  return `<svg class="icon ${cls}" aria-hidden="true" focusable="false"><use href="#ri-${name}"/></svg>`;
}

/* ------------------------------------------------------------------ About: the two videos
   /about/#videos — the videos that introduce the magazines (config/site.yml about_videos: the ids,
   the magazine, a title in place of one the channel writes in capitals, and our own translation of
   the title and summary into the other language). Title, summary, length and address come from
   data/site/videos.json; the summary is the video's own, in its own language, without the channel's
   sign-off ("Thank you for watching! … Visit us at https://…"). The page language's magazine first.
   → [{ id, pub, isLv, lang, title, summary, url, seconds, tr: { title, summary, machine } | null, media }]
   tr (the other-language page only): our translation, else the item's translation (machine: true).
   media (since round 39): the entry's `media:` key in config/site.yml site.media (`media`, the 4th argument) →
   eleventy/site-media.js siteMedia in the page language — the committee's own copy, in its Drive share
   (macros/media.njk magVideo plays it in GOOGLE DRIVE'S OWN PLAYER once Play is pressed, the booth display too) — or
   null: a key that isn't there, or an entry without a usable Drive id, keeps the YouTube player. Its title (in the video's own
   language) stands in when neither the entry nor the channel's list has one, its length when the list has none. */
const VIDEO_SIGNOFF = /\s*(?:thank you for watching|gracias por ver|please share|por favor,? compart|visit us (?:at|on)|vis[ií]t[ae]nos en|view us in|click here|haga clic|haz clic|https?:\/\/)/i;
export function cleanVideoSummary(s) {
  let t = String(s || "").replace(/\s+/g, " ").trim();
  const cut = t.search(VIDEO_SIGNOFF);
  if (cut > 40) t = t.slice(0, cut);
  return t.replace(/[\s…]+$/u, "").trim();
}
export function aboutVideos(cfg, videos, lang = "en", media = null) {
  const items = itemsOf(videos);
  const out = [];
  for (const c of Array.isArray(cfg) ? cfg : []) {
    const id = String((c && c.id) || "").trim();
    if (!/^[\w-]{6,20}$/.test(id)) continue;
    const it = items.find((i) => i.id === "yt:" + id || (i.extra && i.extra.video_id === id)) || null;
    const isLv = c.pub === "lv" || (!c.pub && it && it.category === "lv");
    const vLang = (it && (it.lang === "en" || it.lang === "es") && it.lang) || (isLv ? "es" : "en");
    const key = String((c && c.media) || "").trim();
    const m0 = key ? siteMedia(media, key, lang) : null;
    const m = m0 && m0.kind === "video" ? m0 : null;            // (a sound file is no About video's copy)
    const title = String(c.title || (it && it.title) || (m && siteMedia(media, key, vLang).title) || "").trim();
    if (!title) continue;
    let tr = null;
    if (vLang !== lang) {
      const own = c.tr || {};
      if (own.title || own.summary) tr = { title: String(own.title || "").trim(), summary: String(own.summary || "").trim(), machine: false };
      else if (it && it.i18n) {
        const tt = it.i18n.title && it.i18n.title[lang], ts = it.i18n.summary && it.i18n.summary[lang];
        if (tt || ts) tr = { title: String(tt || "").trim(), summary: cleanVideoSummary(ts), machine: hasMachine(it, lang) };
      }
    }
    out.push({
      id, pub: isLv ? "lv" : "gv", isLv, lang: vLang, title,
      summary: cleanVideoSummary(it && it.summary),
      url: `https://www.youtube.com/watch?v=${id}`,
      seconds: Number(it && it.extra && it.extra.duration_sec) || (m && m.seconds) || 0,
      tr,
      media: m,
    });
  }
  const rank = (v) => ((v.isLv ? "es" : "en") === lang ? 0 : 1);
  return out.map((v, i) => ({ v, i })).sort((a, b) => rank(a.v) - rank(b.v) || a.i - b.i).map((o) => o.v);
}

/* ------------------------------------------------------------------ */
export default function (eleventyConfig, helpers) {
  const h = helpers || {};
  // site.about_videos | readAboutVideos(db.videos, lang, site.media)
  eleventyConfig.addFilter("readAboutVideos", (cfg, videos, lang, media) => aboutVideos(cfg, videos, lang, media));
  eleventyConfig.addShortcode("readSprite", () => readSprite());
  eleventyConfig.addShortcode("ricon", (name, cls) => ricon(name, cls || "size-5"));
  eleventyConfig.on("eleventy.before", () => { spotlightDisk = undefined; }); // re-read on every (watch) build
  eleventyConfig.addFilter("readSpotlight", (file, days) => spotlightSummary(file, days));
  eleventyConfig.addFilter("readPub", (item) => pubOf(item));
  eleventyConfig.addFilter("readDocLang", (item) => docLang(item));
  eleventyConfig.addFilter("readIssues", (file, pub) => groupIssues(file, pub || ""));
  eleventyConfig.addFilter("readArchive", (file) => archiveIssues(file));
  eleventyConfig.addGlobalData("readSsrArchive", SSR_ARCHIVE); // the earlier issues /read/ shows itself (SSR_ARCHIVE)
  eleventyConfig.addGlobalData("readSsrRows", SSR_ROWS); // the stories of each it holds itself (SSR_ROWS)
  eleventyConfig.addFilter("readArchiveSince", (file) => archiveSince(file));
  eleventyConfig.addFilter("readIssueView", (issue, lang) => issueView(issue, lang, h));
  eleventyConfig.addFilter("readPdfTitle", (item, lang) => pdfTitle(item, lang, h));
  eleventyConfig.addFilter("readPdfTitleInfo", (item, lang) => pdfTitleInfo(item, lang, h));
  eleventyConfig.addFilter("readCatalogs", (pdfs, lang) => catalogItems(pdfs, lang));
  eleventyConfig.addFilter("readInSentence", (label, lang, pub) => labelInSentence(label, lang, pub));
  eleventyConfig.addFilter("readForms", (pdfs) => formItems(pdfs));
  eleventyConfig.addFilter("readWriterKit", (pdfs, n) => writerKit(pdfs, n || 4));
  eleventyConfig.addFilter("readPdfsMatching", (pdfs, pattern, n) => pdfsMatching(pdfs, pattern, n));
  eleventyConfig.addFilter("readEditorial", (items, pub, lang) => editorialFor(items, pub, h, lang));
  eleventyConfig.addFilter("readRecTopics", (eds) => recorderTopics(eds));
  // Share your story's two deadline cards: how many rows and tiles each shows at each width (deadlineLayout), in
  // the page's words (the notes, the line over the topics, a row's issue line)
  eleventyConfig.addFilter("readDlLayout", (gvEd, lvEd, lang) => {
    const t = (key, vars) => (h.translateKey ? h.translateKey(key, lang, vars) : "");
    const words = (pub, ed) => ({
      note: t(pub === "lv" ? (arr(ed && ed.upcoming).length || arr(ed && ed.past).length ? "read.contrib.lv_note_dated" : "read.contrib.lv_note")
        : (arr(ed && ed.evergreen).length ? "read.contrib.gv_note_topics" : "read.contrib.gv_note")),
      sub: t(`read.contrib.evergreen_sub_${pub}`),
      forIssue: (r) => (r.issueLabel ? t("read.contrib.for_issue", { issue: r.issueLabel }) : ""),
      due: t("read.contrib.due_in", { n: 100 }),
      // the line under a topic: La Viña's "Record a story on this topic", Grapevine's "In every issue" / "Always needed"
      action: (r) => (pub === "lv" ? t("community.rec.topic_here")
        : r.topicType ? t(r.topicType === "always_needed" ? "read.contrib.tag_always" : "read.contrib.tag_department") : ""),
    });
    return deadlineLayout(gvEd, lvEd, { gv: words("gv", gvEd), lv: words("lv", lvEd) });
  });
  eleventyConfig.addFilter("readDlHide", (i, shown, twin) => dlHide(i, shown, !!twin));
  eleventyConfig.addFilter("readItems", (items) => itemsOf(items));      // honours READ_EMPTY
  // "(800) 631-6025" → "tel:+18006316025"; "+1 (570) 567-0437" → "tel:+15705670437"
  eleventyConfig.addFilter("readTel", (phone) => {
    const s = String(phone || "").trim();
    const digits = s.replace(/[^\d]/g, "");
    if (!digits) return "";
    return "tel:" + (s.startsWith("+") ? "+" + digits : digits.length === 10 ? "+1" + digits : digits);
  });
  eleventyConfig.addFilter("readMonth", (ym, lang, style) => {
    // "2026-02" → "Feb 2026" / "feb 2026"; style "long" → "February 2026" / "febrero de 2026"
    const m = String(ym || "").match(/^(\d{4})-(\d{2})/);
    if (!m) return "";
    return new Intl.DateTimeFormat(LOCALES[lang] || "en-US", { month: style === "long" ? "long" : "short", year: "numeric", timeZone: "UTC" }).format(new Date(Date.UTC(+m[1], +m[2] - 1, 15)));
  });
}
