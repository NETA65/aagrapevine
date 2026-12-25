// The [seo] check: once the pages are written (eleventy.config.js, "eleventy.after"), the build reads what search
// engines read — /sitemap.xml and the head of every page — and makes each problem a build warning
// (eleventy/build-warnings.js: the Code check's strict build fails on it; Website update only lists it):
//   * (since round 43) NO page of the build carries a robots "noindex" (or "none") — the sitemap's pages, the redirect
//     stubs, the 404 page, every one (the owner: "remove all noindex"; Search Console listed more than 200 pages as
//     "Excluded by 'noindex' tag"): a page that should not be found is not written, or is a redirect;
//   * every page the sitemap lists is built, is its own canonical (<link rel="canonical"> = its <loc>) and has a <title>
//     and a meta description;
//   * no two pages the sitemap lists IN ONE LANGUAGE share a <title>, nor (since round 43) a meta description (an English
//     page and its Spanish twin may: /instagram/ and /es/instagram/ are both "Instagram");
//   * every page that names itself as its canonical is in the sitemap (a new page whose front matter left it out by
//     mistake), or it is a redirect with a canonical elsewhere; and (since round 39) a page outside the sitemap without
//     a canonical is a problem too (a stand-alone page that forgot it), but a redirect stub (a meta refresh), the 404
//     page in both languages (NO_CANONICAL: it stands at every missing address) and Google's verification file
//     (/google<hex>.html);
//   * (since round 43) a redirect stub (a meta refresh) has a canonical to a page the sitemap lists — the one it sends
//     to, so an old address counts as the page it became — and its Open Graph tags (og:title, og:image);
//   * (since round 39) the hreflang links of every page the sitemap lists lead to pages of the build, and each one in
//     another language links back (x-default: only the first);
//   * (since round 39) a tag's attributes are read in any order (`<link href=… rel="canonical">` too: tagAttrs);
//   * (since round 35) no page the sitemap lists is over 1.8 MB of HTML (PAGE_LIMIT, counted in UTF-8 bytes as the
//     file is sent, uncompressed): Googlebot reads only the first 2 MB of a page — "any bytes that exist after that
//     2MB threshold are entirely ignored" (Google Search Central, "Inside Googlebot", March 31, 2026) — so the
//     check speaks well before anything is lost. /photos/ (1.5 MB in November 2026) grows with every cover album,
//     /events/ with every event. And ALL of a page's structured data (<script type="application/ld+json">: since
//     round 35 the site-wide graph at the end of the <head>, base.njk, then a page's own block first in its
//     <body> — the Events of /events/ and of an event's own page) ends within the first 1.5 MB (LD_LIMIT): the
//     check measures where the page's LAST block ends, so it speaks when any one block drifts down the page;
//   * (since round 35) config/site.yml search_engines.ai_training is "allow" or "disallow" (src/robots.njk): any
//     other value counts as "allow", and this says so (aiTrainingProblem);
//   * (since round 37, "[search]" warnings) the site's own search finds every page the sitemap lists (a monthly series'
//     dates by its series' page, since round 43), its links lead to pages and #anchors that exist, and each language's index stays under its 4 MB limit (searchProblems); from
//     80 % of that limit (3.2 MB) a plain "[search] note:" heads-up — never a warning — names both indexes' sizes
//     (searchSizeNotes; on GitHub Actions a ::notice, and Website update's "Check the build" lists the sizes).
// Never the lengths of titles and descriptions: what fits in a result changes with the engine and the screen, and
// a long one is a choice of words, not a fault. Not in a dev build of some pages (ONLY=), a `npm start` rebuild
// (incremental) or a build that writes no files (the tests' toJSON builds): a partial site would be all problems.
// The address the pages are checked against is site.url as the pages get it (src/_data/site.js: SITE_URL on
// GitHub, else config/site.yml site.url).
import fs from "node:fs";
import * as yaml from "js-yaml";
import { buildWarning } from "./build-warnings.js";

/** The site's public address without its last slash ("https://neta65.github.io/aagrapevine"), as src/_data/site.js
    works it out; "" when there is none. */
export function siteAddress(env = process.env, configFile = "config/site.yml") {
  let url = env.SITE_URL || "";
  if (!url) {
    try { url = ((yaml.load(fs.readFileSync(configFile, "utf8")) || {}).site || {}).url || ""; } catch { url = ""; }
  }
  return String(url).replace(/\/+$/, "");
}

const ENTITIES = { "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"', "&#39;": "'", "&#x27;": "'" };
/** HTML text → plain text (the few entities the templates write). */
export const unescapeHtml = (s) => String(s ?? "").replace(/&(?:amp|lt|gt|quot|#39|#x27);/g, (e) => ENTITIES[e]);

/** A tag's attributes → { name: value } (names in lower case, the first of a name wins; an attribute with no value:
    ""): `<link href="…" rel="canonical">` reads as `<link rel="canonical" href="…">` — search engines read the
    attributes in any order, and so does the check (since round 39: before, it matched one order only). A "/" before
    the ">" closes the tag (`<meta … />`) only after a space, a quote or the tag's name, as in HTML: right after an
    unquoted value it is the value's last character (`<link rel=canonical href=https://x.test/a/>` → "…/a/"). */
export function tagAttrs(tag) {
  const out = {};
  const body = String(tag ?? "").replace(/^<\s*[a-z][\w-]*/i, "").replace(/(?:(?<=^|[\s"'])\/)?\s*>$/, "");
  for (const m of body.matchAll(/([^\s"'<>/=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?/g)) {
    const k = m[1].toLowerCase();
    if (!(k in out)) out[k] = unescapeHtml(m[2] ?? m[3] ?? m[4] ?? "");
  }
  return out;
}

const relHas = (a, word) => String(a.rel || "").toLowerCase().split(/\s+/).includes(word);

/** What search engines read in a page's head: { title, description, canonical, noindex, alternates (its hreflang
    links: [{ hreflang, href }]), refresh (a <meta http-equiv="refresh">: a page that sends the visitor on), og (its
    og:title and og:image are there) } — "" / false / [] when missing. Each <meta> and <link> is read whole, its attributes in any order (tagAttrs); the first
    description and the first canonical count. */
export function pageFacts(html) {
  const text = String(html ?? "");
  const end = text.indexOf("</head>");
  const head = end < 0 ? text : text.slice(0, end);
  const title = /<title>([\s\S]*?)<\/title>/i.exec(head);
  const tags = [...head.matchAll(/<(meta|link)\b(?:[^>"']|"[^"]*"|'[^']*')*>/gi)]
    .map((m) => ({ tag: m[1].toLowerCase(), a: tagAttrs(m[0]) }));
  const metas = tags.filter((t) => t.tag === "meta").map((t) => t.a);
  const links = tags.filter((t) => t.tag === "link").map((t) => t.a);
  const desc = metas.find((a) => String(a.name || "").toLowerCase() === "description" && "content" in a);
  const canon = links.find((a) => relHas(a, "canonical") && "href" in a);
  // "noindex" or "none" in a robots meta (any robot: robots, googlebot, bingbot …)
  const noindex = metas.some((a) => /^(?:robots|googlebot|bingbot)$/i.test(String(a.name || "").trim())
    && /\b(?:noindex|none)\b/i.test(String(a.content || "")));
  return {
    title: title ? unescapeHtml(title[1]).replace(/\s+/g, " ").trim() : "",
    description: desc ? String(desc.content).trim() : "",
    canonical: canon ? String(canon.href).trim() : "",
    noindex,
    alternates: links.filter((a) => relHas(a, "alternate") && a.hreflang && a.href)
      .map((a) => ({ hreflang: String(a.hreflang).trim(), href: String(a.href).trim() })),
    refresh: metas.some((a) => String(a["http-equiv"] || "").toLowerCase() === "refresh"),
    og: ["og:title", "og:image"].every((k) => metas.some((a) => String(a.property || "").toLowerCase() === k && String(a.content || "").trim())),
  };
}

/** Google's site-verification file (/google<hex>.html: one line of text, no head) — no page, and no problem. */
const VERIFICATION = /^\/google[0-9a-f]+\.html$/;

/** The pages with no canonical of their own: "Page not found", served at every missing address (base.njk). */
const NO_CANONICAL = /^\/(?:es\/)?404\.html$/;

/** The <loc> addresses of a sitemap, in order (plain text). */
export const sitemapLocs = (xml) => [...String(xml ?? "").matchAll(/<loc>([^<]*)<\/loc>/g)].map((m) => unescapeHtml(m[1]).trim());

/** A <loc> on the site → its page's path ("/about/"), or null for an address that is not under `base`. */
export function pathOf(loc, base) {
  if (!loc.startsWith(base + "/")) return null;
  return loc.slice(base.length);
}

const langOf = (p) => (p === "/es/" || p.startsWith("/es/") ? "es" : "en");

/** The largest page the check lets pass: 1.8 MB (1,887,437 bytes) — Googlebot reads the first 2 MB (2,097,152). */
export const PAGE_LIMIT = Math.ceil(1.8 * 1024 * 1024);
/** The byte by which all of a page's structured data must have ended: 1.5 MB (1,572,864 bytes). */
export const LD_LIMIT = 1.5 * 1024 * 1024;
const MB = (bytes) => `${(bytes / 1048576).toFixed(1)} MB`;
const LD_START = '<script type="application/ld+json"';

/** A page's size problems (see the header): its HTML over PAGE_LIMIT, the end of its last ld+json block past
    LD_LIMIT, in UTF-8 bytes — each the rest of a problem's text after the page's path (" is 1.9 MB of HTML …",
    ": its structured data …"). → [] when it is fine. */
export function sizeProblems(html) {
  const text = String(html ?? "");
  const out = [];
  const bytes = Buffer.byteLength(text, "utf8");
  if (bytes > PAGE_LIMIT) {
    // (the byte count says how far over: "1.8 MB" alone can be just over the limit, 1,887,438 bytes)
    out.push(` is ${MB(bytes)} of HTML (${bytes.toLocaleString("en-US")} bytes), over the 1.8 MB limit — Googlebot reads only the first 2 MB of a page`);
  }
  // the LAST block ends last: one check covers every block (the head's graph, a page's own block in its body)
  const at = text.lastIndexOf(LD_START);
  if (at >= 0) {
    const close = text.indexOf("</script>", at);
    const end = Buffer.byteLength(text.slice(0, close < 0 ? text.length : close + "</script>".length), "utf8");
    if (end > LD_LIMIT) {
      out.push(`: its structured data (ld+json) ends at ${MB(end)} (byte ${end.toLocaleString("en-US")}) — keep all of it within the first 1.5 MB, where Googlebot surely reads it`);
    }
  }
  return out;
}

/** config/site.yml search_engines.ai_training (src/robots.njk): "" when it is "allow", "disallow", empty or left
    out; else the problem's text (the value then counts as "allow"). Read as robots.njk reads it: trimmed, any
    capitals. */
export function aiTrainingProblem(value) {
  if (value === undefined || value === null) return "";
  const v = String(value).trim().toLowerCase();
  if (v === "" || v === "allow" || v === "disallow") return "";
  return `config/site.yml search_engines.ai_training is "${String(value)}" — write "allow" or "disallow" (robots.txt allows AI training until then)`;
}

/** search_engines.ai_training as written in config/site.yml (undefined when it is left out or the file is unreadable). */
export function aiTrainingSetting(configFile = "config/site.yml") {
  try {
    const se = ((yaml.load(fs.readFileSync(configFile, "utf8")) || {}).site || {}).search_engines;
    return se && typeof se === "object" ? se.ai_training : undefined;
  } catch {
    return undefined;
  }
}

/** The problems of a built site: `results` = Eleventy's [{ url, outputPath, content }] (the "eleventy.after" event's,
    or toJSON()'s), `base` = the site's address. → ["/x/: …", …] in the order found (none: []). */
export function seoProblems(results, base) {
  const all = Array.isArray(results) ? results : [];
  const sitemap = all.find((r) => r && r.url === "/sitemap.xml");
  if (!sitemap) return [];
  const pages = new Map();
  for (const r of all) {
    if (r && typeof r.url === "string" && typeof r.content === "string" && /\.html$/.test(String(r.outputPath || ""))) pages.set(r.url, r);
  }
  const problems = [];
  const listed = new Set();
  const titles = new Map(); // "en\u0000title" → the first page with it
  const descriptions = new Map(); // "en\u0000description" → the first page with it
  const factCache = new Map();
  const facts = (p) => {
    if (!factCache.has(p)) factCache.set(p, pageFacts(pages.get(p).content));
    return factCache.get(p);
  };
  const locOf = new Map(); // a listed page → its <loc>
  for (const loc of sitemapLocs(sitemap.content)) {
    const p = pathOf(loc, base);
    if (p === null) { problems.push(`the sitemap lists ${loc}, which is not under the site's address ${base}/`); continue; }
    listed.add(p);
    const page = pages.get(p);
    if (!page) { problems.push(`${p}: in the sitemap but not built`); continue; }
    locOf.set(p, loc);
    const f = facts(p);
    if (f.canonical !== loc) problems.push(`${p}: its canonical is ${f.canonical ? `"${f.canonical}"` : "missing"} — the sitemap lists "${loc}"`);
    if (!f.title) problems.push(`${p}: no <title>`);
    if (!f.description) problems.push(`${p}: no meta description`);
    for (const s of sizeProblems(page.content)) problems.push(p + s);
    if (f.title) {
      const key = langOf(p) + "\u0000" + f.title;
      if (titles.has(key)) problems.push(`${p}: the same <title> as ${titles.get(key)} ("${f.title}")`);
      else titles.set(key, p);
    }
    if (f.description) {
      const key = langOf(p) + "\u0000" + unescapeHtml(f.description);
      if (descriptions.has(key)) problems.push(`${p}: the same meta description as ${descriptions.get(key)} ("${f.description}")`);
      else descriptions.set(key, p);
    }
  }
  // (since round 39) the language pairs of the pages the sitemap lists: each hreflang link leads to a page of the build,
  // and a page in another language links back to this one (Google ignores a pair that is not
  // mutual); x-default only needs to lead to such a page
  for (const [p, loc] of locOf) {
    for (const { hreflang, href } of facts(p).alternates) {
      const q = pathOf(href, base);
      const say = `${p}: its hreflang "${hreflang}" links ${href}`;
      if (q === null) { problems.push(`${say}, which is not under the site's address ${base}/`); continue; }
      if (!pages.has(q)) { problems.push(`${say}, a page the build has not written`); continue; }
      if (q !== p && hreflang.toLowerCase() !== "x-default" && !facts(q).alternates.some((a) => a.href === loc)) {
        problems.push(`${say}, which does not link back to ${loc} (no hreflang to it)`);
      }
    }
  }
  for (const [p] of pages) {
    const f = facts(p);
    // (since round 43) whatever the page: in the sitemap or not, a redirect, the 404 page
    if (f.noindex) problems.push(`${p}: marked noindex — no page of the site may be: take the robots "noindex" out (a page not to be found is not written, or is a redirect)`);
    if (listed.has(p)) continue;
    if (f.refresh) {
      const to = f.canonical ? pathOf(f.canonical, base) : null;
      if (to === null || !listed.has(to)) problems.push(`${p}: a redirect whose canonical is ${f.canonical ? `"${f.canonical}", not a page the sitemap lists` : "missing"} — it names the page it sends to (partials/redirect-head.njk)`);
      if (!f.og) problems.push(`${p}: a redirect without Open Graph tags (og:title, og:image) — an old link shared somewhere shows no card (partials/redirect-head.njk)`);
    } else if (f.canonical && f.canonical === base + p) {
      problems.push(`${p}: its own canonical, but not in the sitemap — list it, or make it a redirect`);
    } else if (!f.canonical && !VERIFICATION.test(p) && !NO_CANONICAL.test(p)) {
      // (since round 39) a page without one: search engines may index it under any address it is reached by, outside the
      // sitemap — a stand-alone page (layout: false) that forgot it. Google's verification file is no page to index.
      problems.push(`${p}: has no canonical, and is not in the sitemap — give it one and list it, or make it a redirect`);
    }
  }
  return problems;
}

/** The size at which an index (/search-index.json, /es/search-index.json — each language's) fails the check, in bytes
    as written (uncompressed, the same decimal unit as before): 4,000,000 — 4 MB each, the owner's choice of November 28,
    2026 ("let the search index grow for now … increase the search files technical limit to 4MB each before tests
    fails"); 1,600,000 from round 37 to round 39, 1,400,000 before. Below it nothing fails — not the build, not
    STRICT_BUILD, not the Code check, not the publish gate; at or over it the [search] check is a problem (so the Code
    check fails) and so is tests/test_r37_search.py RealIndex.test_the_size_budget. 1.21 MB in English and 1.30 MB in
    Spanish on November 27, 2026 (≈ 0.26 / 0.29 MB as a browser downloads it, compressed). /search/ downloads the whole
    file before its first result; what that costs a phone at each size, and the growth: docs/OPERATIONS.md → "The site
    search's index". */
export const SEARCH_LIMIT = 4000000;
/** From this size on (80 % of SEARCH_LIMIT: 3,200,000 bytes) the build gives a plain heads-up (searchSizeNotes), so the
    committee hears of it months before anything fails. */
export const SEARCH_NOTICE = Math.round(SEARCH_LIMIT * 0.8);

const MBd = (bytes) => `${(bytes / 1e6).toFixed(2)} MB`;
const LANG_NAME = { en: "English", es: "Spanish" };
const indexLang = (url) => (/^\/es\//.test(url) ? "es" : "en");

/** The heads-up for one index: `bytes` its size, `others` {lang: bytes} the other indexes' (named too: "both sizes"). */
export function searchSizeNote(url, bytes, others = {}) {
  const pct = Math.floor((bytes / SEARCH_LIMIT) * 100);
  const rest = Object.entries(others).filter(([, b]) => Number.isFinite(b))
    .map(([l, b]) => `the ${LANG_NAME[l] || l} index is ${MBd(b)}`).join(", ");
  return `heads-up: ${url} is ${MBd(bytes)} (${bytes.toLocaleString("en-US")} bytes), ${pct} % of its ${MBd(SEARCH_LIMIT)} limit`
    + (rest ? ` (${rest})` : "")
    + ` — nothing fails below ${MBd(SEARCH_LIMIT)}, but it is time to choose what search leaves out (docs/OPERATIONS.md → "The site search's index")`;
}

/** The heads-ups of a built site (`results` as searchProblems'): one for each index at or over SEARCH_NOTICE and still
    under SEARCH_LIMIT (one over the limit is a problem instead) → ["heads-up: …", …] (none: []). */
export function searchSizeNotes(results) {
  const all = Array.isArray(results) ? results : [];
  const sizes = {};
  for (const r of all) {
    if (r && typeof r.url === "string" && /^\/(?:[a-z]{2}\/)?search-index\.json$/.test(r.url) && typeof r.content === "string") {
      sizes[r.url] = Buffer.byteLength(r.content, "utf8");
    }
  }
  return Object.entries(sizes).filter(([, b]) => b >= SEARCH_NOTICE && b < SEARCH_LIMIT).map(([url, b]) =>
    searchSizeNote(url, b, Object.fromEntries(Object.entries(sizes).filter(([u]) => u !== url).map(([u, x]) => [indexLang(u), x]))));
}

/** The two index files of a built site in `dir` (Website update's "Check the build": `node … _site`) → {en, es}: their
    sizes in bytes (null: not there). */
export function searchIndexSizes(dir) {
  const size = (f) => { try { return fs.statSync(f).size; } catch { return null; } };
  return { en: size(`${dir}/search-index.json`), es: size(`${dir}/es/search-index.json`) };
}

/** "Check the build"'s lines for {en, es} sizes: `line` (the run summary's), `notes` (the heads-ups, as the build's). */
export function searchSizeSummary(sizes) {
  const parts = ["en", "es"].filter((l) => Number.isFinite(sizes[l])).map((l) => `${MBd(sizes[l])} (${LANG_NAME[l]})`);
  const line = parts.length
    ? `**Search index:** ${parts.join(" · ")} — the limit is ${MBd(SEARCH_LIMIT)} each, a heads-up from ${MBd(SEARCH_NOTICE)}`
    : "**Search index:** not built";
  const notes = ["en", "es"].filter((l) => Number.isFinite(sizes[l]) && sizes[l] >= SEARCH_NOTICE && sizes[l] < SEARCH_LIMIT)
    .map((l) => searchSizeNote(l === "en" ? "/search-index.json" : "/es/search-index.json", sizes[l],
      Object.fromEntries(["en", "es"].filter((o) => o !== l && Number.isFinite(sizes[o])).map((o) => [o, sizes[o]]))));
  return { line, notes };
}

/** The page of a date of a monthly series: "/events/ev-recurring-<its key>-<its day>/" (committee.js eventAnchor). */
const SERIES_DATE = /^(?:\/es)?\/events\/ev-recurring-([a-z0-9-]+)-(\d{4}-\d{2}-\d{2})\/$/;

/**
 * Since round 37, the [search] problems of a built site: what the site search (/search/: /search-index.json and
 * /es/search-index.json, eleventy/filters/library.js searchIndex) can reach — `results` and `base` as seoProblems' →
 * ["…", …] in the order found (none: []):
 *   * every page the sitemap lists is FOUND: an entry of its language's index links it — its `u` once ?… and #… are
 *     taken off (the paths of both are the site's own, without its address or path prefix: an entry's /es/… path is
 *     the Spanish index's, a <loc> under `base` is read as seoProblems reads it) —; a date of a monthly series
 *     (SERIES_DATE; none was in the sitemap until round 43) when an entry links its series' page, or another date of a
 *     series that has none — and one that is over is not looked for;
 *   * every link of an entry to one of our pages (`u`, `u2`: a path ending in "/") is a page of the build, and its
 *     #anchor an id on that page (a section renamed or removed: eleventy/search-sections.js) — a file's path (no page,
 *     a passthrough copy the results do not list) is not looked at;
 *   * each index is smaller than SEARCH_LIMIT (4,000,000 bytes); from 80 % of it a heads-up, not a problem
 *     (searchSizeNotes).
 * A monthly series' page (/events/series/<key>/) is checked like any other: the search links one only once the build
 * writes it (library.js, collections.all), so a link to one that is missing — or one the sitemap lists that no entry
 * links (its template left out of the collections) — is a problem like any other.
 */
export function searchProblems(results, base) {
  const all = Array.isArray(results) ? results : [];
  const sitemap = all.find((r) => r && r.url === "/sitemap.xml");
  const indexes = all.filter((r) => r && typeof r.url === "string" && /^\/(?:[a-z]{2}\/)?search-index\.json$/.test(r.url) && typeof r.content === "string");
  if (!sitemap || !indexes.length) return [];
  const pages = new Map();
  for (const r of all) {
    if (r && typeof r.url === "string" && typeof r.content === "string" && /\.html$/.test(String(r.outputPath || ""))) pages.set(r.url, r);
  }
  const idCache = new Map();
  const idsOf = (url) => {
    if (!idCache.has(url)) idCache.set(url, new Set([...pages.get(url).content.matchAll(/\sid="([^"]+)"/g)].map((m) => unescapeHtml(m[1]))));
    return idCache.get(url);
  };
  const locs = sitemapLocs(sitemap.content).map((loc) => pathOf(loc, base)).filter((p) => p !== null);
  const problems = [];
  for (const idx of indexes) {
    const lang = langOf(idx.url);
    const bytes = Buffer.byteLength(idx.content, "utf8");
    if (bytes >= SEARCH_LIMIT) {
      problems.push(`${idx.url} is ${bytes.toLocaleString("en-US")} bytes, at or over its ${SEARCH_LIMIT.toLocaleString("en-US")}-byte limit — /search/ downloads it whole before its first result (eleventy/seo-check.js SEARCH_LIMIT; what to do: docs/OPERATIONS.md → "The site search's index")`);
    }
    let items = [];
    try { items = JSON.parse(idx.content).items || []; } catch { problems.push(`${idx.url}: not valid JSON`); continue; }
    const found = new Set();
    for (const e of Array.isArray(items) ? items : []) {
      for (const link of [e && e.u, e && e.u2]) {
        if (typeof link !== "string" || !/^\/(?!\/)/.test(link)) continue;
        const path = link.replace(/[?#].*$/, "");
        found.add(path);
        if (!path.endsWith("/")) continue;
        const hash = (/#(.+)$/.exec(link) || [])[1] || "";
        if (!pages.has(path)) {
          problems.push(`${idx.url}: "${e.t}" (${e.id}) links ${link}, a page the build has not written`);
          continue;
        }
        let id = hash;
        try { id = decodeURIComponent(hash); } catch { /* as written */ }
        if (hash && !idsOf(path).has(id)) problems.push(`${idx.url}: "${e.t}" (${e.id}) links ${link}, but ${path} has no id="${id}"`);
      }
    }
    // (since round 43) a date of a monthly series is found by its series' page — one result for the series, which lists
    // all its dates, never 25 look-alikes —, or by another date of it (a series without a page of its own); one that is
    // over is not looked for at all (the search leaves a series' past dates out: library.js)
    const dated = new Set([...found].map((p) => (SERIES_DATE.exec(p) || [])[1]).filter(Boolean));
    const today = new Date().toISOString().slice(0, 10);
    const bySeries = (p) => {
      const [, key, day] = SERIES_DATE.exec(p) || [];
      return !!key && (day <= today || found.has(p.replace(/\/events\/.*$/, `/events/series/${key}/`)) || dated.has(key));
    };
    for (const p of locs) {
      if (langOf(p) === lang && !found.has(p) && !bySeries(p)) problems.push(`${p}: in the sitemap, but no entry of ${idx.url} links it — the site search cannot find it`);
    }
  }
  return problems;
}

/** The "eleventy.after" hook: each problem → buildWarning("seo", …), and since round 37 each of the site search's
    (searchProblems) → buildWarning("search", …). Synchronous, so it is registered before the build's summing-up
    (finishBuild) and its warnings count. Since round 39 an index past 80 % of its limit is a plain "[search] note:"
    line (searchSizeNotes) — never a warning, so it fails nothing — and on GitHub Actions a ::notice. → the problems
    ([] when skipped). */
export function seoCheck({ results, outputMode, incremental } = {}, env = process.env, configFile = "config/site.yml") {
  if (env.ONLY || incremental || (outputMode && outputMode !== "fs")) return [];
  const base = siteAddress(env, configFile);
  const problems = seoProblems(results, base);
  // (the robots.txt setting: once per build, beside the pages' problems)
  const ai = aiTrainingProblem(aiTrainingSetting(configFile));
  if (ai) problems.push(ai);
  for (const p of problems) buildWarning("seo", p);
  const search = searchProblems(results, base);
  for (const p of search) buildWarning("search", p);
  for (const n of searchSizeNotes(results)) {
    console.log(`[search] note: ${n}`);
    if (env.GITHUB_ACTIONS === "true") console.log(`::notice title=Search index::${n.replace(/%/g, "%25").replace(/\r/g, "%0D").replace(/\n/g, "%0A")}`);
  }
  return [...problems, ...search];
}
