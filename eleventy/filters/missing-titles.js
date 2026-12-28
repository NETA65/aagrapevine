// Missing Titles (Títulos escondidos, Committee › Games: /games/missing-titles/ — src/pages/games-missing-titles.njk) —
// what the BUILD gives the book-covers game: the books its builder draws from, and the page's no-JavaScript sample
// sheet. Auto-loaded by eleventy.config.js like every eleventy/filters/*.js: its default export registers the filters.
//
//   titlesBooks(shop)                 → the books of db.shop (data/site/shop.json `books`: scripts/sync/shop.py reads
//       the Grapevine and La Viña stores' books listings every day and keeps each cover and its cropped ART in
//       src/assets/cache/shop/books/; the Shop's #books shows the same books) with ONLY what the game needs, for the
//       page's JSON: [{ id, pub ("gv" | "lv"), lang ("en" | "es": the title's), short (the title the game prints —
//       config/site.yml sources.<pub>.book_titles changes one), art (the site-relative address of the square art
//       crop — sources.<pub>.book_art fixes a crop by hand —, or "": no art, the book is only ever a decoy title),
//       group (same artwork, one group: shown once), w, h (the art's pixels, read from the file), aka (the other names
//       the book goes by: the subtitle of its own title — "The Next Frontier" of Emotional Sobriety: The Next Frontier
//       — and its title in the other language — "Sobriedad Emocional" —, before any ":"; only a real translation:
//       never a title_tr that is the title itself) }] — books only (kind "book": no book sets, journals or agendas;
//       no box of several volumes either, isBox: "The Next Frontier: Emotional Sobriety I & II" holds two books that
//       are covers of their own), in the stores' order. The core joins a book whose short title is another book's aka
//       into that book's FAMILY (the same book with other art: La Viña's Sobriedad Emocional and Grapevine's
//       Emotional Sobriety; a book named by another's subtitle): one book of a family on a sheet, never a decoy for
//       another.
//       An art file that is not there (a sync that has not fetched it yet) leaves the book without art, and the build
//       log says so (never a broken picture). No
//       shop.json, or no books in it: [] (the page then says the covers are not here yet, and its builder hides).
//   titlesSample(books, lang, words, copy, site) → the no-JS sample: the sheet the builder draws for an Easy sheet of
//       SAMPLE_COVERS covers of the page language's store (English: Grapevine, Spanish: La Viña), game code
//       SAMPLE_CODE (GV65), no answer key → { ok, settings, page (GVTitles.page: the sheet in inches and points) } or
//       { ok: false, error: "none" | "short" | "core", have, need } (the page then shows no sample). words: the
//       sheet's words of that language — a list of groups merged in order (["games.sheet." | tGroup(lang),
//       "titles.sheet." | tGroup(lang)]); copy: the footer's "© 2026 grapevine.neta65.org" (games.copyright);
//       site: the address in its line about the books (games.site).
//
// The game's logic is src/assets/js/missing-titles-core.js itself (window.GVTitles, the builder's pure functions), run
// here in a vm context after games-core.js (eleventy/game-cores.js gameCore), so the sample is the very sheet the
// builder draws with the same settings and code — never a copy of its rules. Pure apart from the files it reads (the
// art's size): the same books give the same sample in every build. tests/test_r40_missing_titles.py checks it.
import { closeSync, openSync, readSync } from "node:fs";
import path from "node:path";
import { gameCore, SAMPLE_CODE } from "../game-cores.js";
import { imageSize } from "./library.js";

const CORE = "src/assets/js/missing-titles-core.js";
/** The no-JS sample's covers (Easy, the page language's books). */
export const SAMPLE_COVERS = 9;

/** GVTitles (missing-titles-core.js), run once for the build after games-core.js — or null. */
export function titlesCore() {
  return gameCore(CORE, "GVTitles");
}

// an art file's pixel size by its site address ("/assets/cache/shop/books/x.art2.webp" → src/…): { w, h }, or false
// when it is not there or not a picture this reads. Forgotten at each build's start (a sync may have added files).
const sizes = new Map();
const ART = /^\/assets\/[\w\-./]+$/;
function artSize(p) {
  if (!ART.test(p) || p.includes("..")) return false;
  if (!sizes.has(p)) {
    let r = false;
    try {
      const fd = openSync(path.join("src", p), "r");
      try {
        const b = Buffer.alloc(65536);
        const n = readSync(fd, b, 0, b.length, 0);
        r = (n > 0 && imageSize(b.subarray(0, n))) || false;
      } finally { closeSync(fd); }
    } catch { r = false; }
    sizes.set(p, r);
  }
  return sizes.get(p);
}

// a title's words for comparing two titles: accents and case off, letters and digits only
const fold = (t) => String(t || "").normalize("NFD").replace(/\p{M}+/gu, "").toLowerCase().replace(/[^a-z0-9ñ]+/g, " ").trim();
const head = (t) => String(t || "").split(":")[0].replace(/\s+/g, " ").trim();
/** The other names a book goes by (the header): its own title's subtitle, its title in the other language. */
export function akaOf(b, short) {
  const tr = b.title_tr && typeof b.title_tr === "object" ? b.title_tr : {};
  const own = String((typeof tr[b.lang] === "string" && tr[b.lang]) || b.title || "").replace(/\s+/g, " ").trim();
  const other = b.lang === "es" ? "en" : "es";
  const cut = own.indexOf(":");
  const names = [cut > 0 ? own.slice(cut + 1).trim() : "", typeof tr[other] === "string" && fold(tr[other]) !== fold(own) ? head(tr[other]) : ""];
  const out = [];
  for (const n of names) {
    const f = fold(n);
    if (f && f !== fold(short) && f !== fold(head(own)) && !out.some((x) => fold(x) === f)) out.push(n.slice(0, 120));
  }
  return out;
}

// A box of several books — its store title names its volumes: "The Next Frontier: Emotional Sobriety I & II",
// "The Best of the Grapevine: Volumes 1, 2, 3", "… I y II", "volúmenes 1 y 2" — is not ONE book to match: its
// volumes may be books of the game on their own (Emotional Sobriety II's cover would match the box's title too, a
// right answer the key would mark wrong). Left out of the game, as the book sets are (kind "set").
// (one volume — "Vol. 2" — is a book: only a list of volumes makes a box)
const VOLUMES = [/\bI{1,3}V?\s*(?:&|and|y|,)\s*I{1,3}V?\b/, /\b(?:volumes|vol[uú]menes|vols\.?)\s*\d+\s*(?:,|&|and|y|-|–)\s*\d/i];
/** A store title that names several volumes (a box: VOLUMES). */
export function isBox(title) {
  const t = String(title || "");
  return VOLUMES.some((rx) => rx.test(t));
}

// the books whose art file is missing, said once a build in the log (a book left as a decoy title only)
let told = null;
/** The game's books from db.shop (the header says what each has). */
export function titlesBooks(shop) {
  const list = shop && typeof shop === "object" && Array.isArray(shop.books) ? shop.books : [];
  const out = [];
  const missing = [];
  for (const b of list) {
    if (!b || typeof b !== "object" || b.kind !== "book") continue;
    const pub = b.pub === "gv" || b.pub === "lv" ? b.pub : "";
    const id = typeof b.id === "string" ? b.id.trim() : "";
    const short = String(b.short || b.title || "").replace(/\s+/g, " ").trim();
    if (!pub || !id || !short || isBox(b.title) || isBox(short)) continue;
    let art = typeof b.art === "string" ? b.art.trim() : "";
    let w = 0;
    let h = 0;
    if (art) {
      const size = artSize(art);
      if (size && size.w > 0 && size.h > 0) ({ w, h } = size);
      else { missing.push(id); art = ""; }
    }
    const lang = b.lang === "en" || b.lang === "es" ? b.lang : (pub === "lv" ? "es" : "en");
    out.push({ id, pub, lang, short, art, group: typeof b.group === "string" ? b.group : "", w, h, aka: akaOf({ ...b, lang }, short) });
  }
  const said = missing.join(",");
  if (missing.length && told !== said) {
    told = said;
    console.log(`[games] missing-titles: ${missing.length} book(s) without their art file, left as titles only: ${missing.join(", ")}`);
  }
  return out;
}

const plain = (v) => JSON.parse(JSON.stringify(v));

/** The page's no-JS sample sheet (the header says what comes back). */
export function titlesSample(books, lang = "en", words = [], copy = "", site = "") {
  const T = titlesCore();
  if (!T) return { ok: false, error: "core", have: 0, need: 0 };
  const L = lang === "es" ? "es" : "en";
  const w = Object.assign({}, ...(Array.isArray(words) ? words : [words]).filter((x) => x && typeof x === "object"));
  const settings = plain(T.normalize({ lang: L, pubs: L === "es" ? "lv" : "gv", level: "easy", format: "sheet",
    count: SAMPLE_COVERS, sheets: 1, same: false, code: SAMPLE_CODE, key: false, name: true, ink: "color" }, { lang: L }));
  const list = Array.isArray(books) ? books : [];
  const opts = { copy: String(copy || ""), site: String(site || "") };
  const info = T.plan(list, settings, w, opts);
  if (!info.ok) return { ok: false, error: info.error, have: info.have, need: info.need, settings };
  return { ok: true, settings, page: plain(T.page(list, settings, w, 0, opts)) };
}

export default function (eleventyConfig) {
  eleventyConfig.on("eleventy.before", () => { sizes.clear(); told = null; });
  // {%- set books = db.shop | titlesBooks -%} — src/pages/games-missing-titles.njk (the builder's JSON, the sample)
  eleventyConfig.addFilter("titlesBooks", (shop) => titlesBooks(shop));
  // {%- set sample = books | titlesSample(lang, [games words, titles words], games.copyright, games.site) -%} — the no-JS sample sheet
  eleventyConfig.addFilter("titlesSample", (books, lang, words, copy, site) => titlesSample(books, lang, words, copy, site));
}
