// The Word Search (Committee › Games: /games/word-search/ and /es/games/word-search/, "Sopa de letras") at build time:
// the committee's list of words, content/games/word-search.csv, read and checked — and the page's no-JS sample sheet,
// drawn by the very core the browser runs. Auto-loaded by eleventy.config.js like every eleventy/filters/*.js: its
// default export registers the filter wordSearchSample. Owned by src/_data/wordsearch.js (the `wordsearch` global);
// the puzzles themselves are made by src/assets/js/word-search-core.js (window.GVWordSearch, pure: the browser's
// builder and this build's sample) and src/assets/js/word-search.js (the Alpine builder), on
// src/pages/games-word-search.njk. content/games/README.md "Word Search" is the owner's guide to every column;
// aagrapevine-ops/r40/SPEC.md §4 the spec.
//
//   checkWordSearchCsv(text, opts) → { items, problems, rows, rowOf } — every row checked and shaped (THE RULES
//                                    below). tests/test_word_search_csv.py is their Python twin (what the committee's
//                                    Code check runs on the real file): the two must give the same lines and items.
//                                    Pure: the text and opts only.
//   loadWordSearch(opts)           → the `wordsearch` global: { file, found, rows, items, problems, themes }
//   logWordSearchProblems(problems) → the build log's "[word-search] N problem(s) — left out:" lines
//   themeNamesOf(json)             → the themes src/_i18n/word-search.json names ("wordsearch.theme.<id>", en and es)
//   wordSearchCore()               → GVWordSearch (word-search-core.js run after games-core.js: eleventy/game-cores.js)
//   wordSearchSample(ws, lang, opts) → the no-JS sample sheet (below)
//
// THE CSV: UTF-8 (a BOM is fine; a byte that is not UTF-8 is named), commas, RFC 4180 quotes (booth.js parseCsv, the
// reader bingo.js uses too), the first row the header: column names in any order and capitalization, an unknown
// column ignored, a known one twice → the first one (named); the header needs id, theme and level. A blank row and a
// row whose id starts with "#" (a draft, a note) are skipped. A row with any mistake is left out (every mistake of it
// is listed); a row switched off (on = no) is checked like the others but not used. Every cell is read as one line:
// Unicode NFC, every run of white space one space, nothing around it. Lengths count characters as a person counts
// them.
//   id       needed; a–z, 0–9 and dashes (no dash at either end or twice in a row), 48 at most; unique
//   on       yes / blank (yes) / no (yes, y, true, 1, si, sí · no, n, false, 0)
//   theme    needed: one of THEMES (capitals ignored) — or a new theme that src/_i18n/word-search.json names
//            ("wordsearch.theme.<theme>", in English and Spanish: opts.themeNames)
//   level    needed: 1 (short and common), 2 or 3 (long and rare)
//   en, es   the word or short phrase as the list prints it — spaces, hyphens, apostrophes and accents are fine —;
//            LIMITS.word characters at most; in a grid it is its letters (GVGames.letters: A–Z, accents off, Ñ its own
//            letter in Spanish), LIMITS.letters (3–20) of them; blank = not offered in that language (a row needs
//            one of the two)
//   hint_en, hint_es  a short clue for the sheets that list clues (Expert): LIMITS.hint characters at most; only
//            with the word in that language
//   notes    the committee's own (where a fact was checked); never shown, never checked
// Every shown cell (the words and the hints) says none of the refused words (booth.js refusedIn: PDF, donations,
// sales and urgency words …). Two rows that are on never spell the same letters in a language (a sheet could list
// the same word twice): the later one is named and left out.
// Problem lines are the booth's and bingo's: { where: "word-search.csv row 14 (gv-art)", en, es } — every line in
// both languages.
//
// Items, in file order: { id, theme, level (1–3), en, es (as written; "" = not offered), hint: { en, es } }.
//
// THE SAMPLE — wordSearchSample(ws, lang, opts) → { ok, settings, plan, sheet, cells, entries, words, how, title,
// listHead, box, foot, pt } — puzzle 1 of a fixed code (SAMPLE_CODE, "GV65") at the Medium level in the page's
// language, as the builder draws it (word-search-core.js sheet()); cells: [{ x, y, ch }] (each letter's place in the
// grid's squares: its middle, its baseline);
// entries: the list's lines; words: the sheet's words (wordsearch.sheet.* of its language); how: the instructions
// line; box: the paper (GVGames.sheetBox); foot: "Puzzle 1 of 1 · Code GV65"; ok false when the list has too few
// words in that language (the page then shows no sample). opts: any settings key (normalize makes it safe).
// Nothing here makes HTML: the template puts every word in with autoescape on.

import fs from "node:fs";
import path from "node:path";
import { parseCsv, refusedIn } from "./booth.js";
import { gamesCore, gameCore, SAMPLE_CODE } from "../game-cores.js";
import { translateKey } from "../../eleventy.config.js";

const LANGS = ["en", "es"];
/** Every column of content/games/word-search.csv, in the shipped file's order (the order in a file is free). */
export const COLUMNS = ["id", "on", "theme", "level", "en", "es", "hint_en", "hint_es", "notes"];
/** The themes, in the builder's order (word-search-core.js THEMES: the same list). */
export const THEMES = ["grapevine", "lavina", "books", "steps", "traditions", "concepts", "slogans", "service", "committee", "events", "fun"];
export const LEVELS = [1, 2, 3];
export const LIMITS = Object.freeze({ id: 48, word: 30, letters: [3, 20], hint: 60 });

const ID = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
// White space, spelled out (booth.js WS_CHARS): JavaScript's and Python's \s disagree on a few characters, and the
// two checkers must read every cell alike
const WS_CHARS = " \\t\\n\\r\\f\\v\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000\\ufeff";
const WS = `[${WS_CHARS}]`;
const TRIM = new RegExp(`^${WS}+|${WS}+$`, "g");
const SPACES = new RegExp(`${WS}+`, "g");
const ON_YES = ["yes", "y", "true", "1", "si", "sí"];
const ON_NO = ["no", "n", "false", "0"];
const LANG_NAME = { en: { en: "English", es: "inglés" }, es: { en: "Spanish", es: "español" } };
const isMap = (v) => !!v && typeof v === "object" && !Array.isArray(v);
const arr = (v) => (Array.isArray(v) ? v : []);
/** A cell as the checks read it: Unicode NFC, every run of white space one space, nothing around it. */
const oneLine = (v) => String(v ?? "").normalize("NFC").replace(SPACES, " ").replace(TRIM, "");
/** Length in characters as a person counts them (code points). */
const len = (s) => [...String(s)].length;
const list = (a) => a.join(", ");

/** The grid's letters of a word (GVGames.letters, games-core.js: the browser's own). */
export function gridLetters(word, lang) {
  return gamesCore().letters(word, lang === "es" ? "es" : "en");
}

/** src/_i18n/word-search.json (its data) → the themes it names: every key "wordsearch.theme.<id>" (<id>: a–z, 0–9,
 *  dashes) whose English and Spanish are both filled in, in the file's order. */
export function themeNamesOf(json) {
  if (!isMap(json)) return [];
  const out = [];
  for (const [k, v] of Object.entries(json)) {
    const m = /^wordsearch\.theme\.([a-z0-9]+(?:-[a-z0-9]+)*)$/.exec(k);
    if (m && isMap(v) && oneLine(v.en) && oneLine(v.es) && !out.includes(m[1])) out.push(m[1]);
  }
  return out;
}

/**
 * content/games/word-search.csv (its text) → { items, problems, rows, rowOf } (the shape is in the header comment).
 *   opts.file        the name the lines give the file ("word-search.csv")
 *   opts.themeNames  the themes src/_i18n/word-search.json names (themeNamesOf): a theme outside THEMES is accepted
 *                    when it is one of them
 */
export function checkWordSearchCsv(text, opts = {}) {
  const file = opts.file || "word-search.csv";
  const themeNames = arr(opts.themeNames);
  const items = [];
  const problems = [];
  const rowOf = {};
  const add = (where, en, es) => problems.push({ where, en, es });
  const raw = String(text ?? "");
  if (raw.includes("�")) {
    add(file, "the file is not saved as UTF-8: letters like ñ and é may be wrong (Excel: Save As → CSV UTF-8)",
      "el archivo no está guardado como UTF-8: letras como ñ y é pueden salir mal (Excel: Guardar como → CSV UTF-8)");
  }
  const { rows, unclosed } = parseCsv(raw);
  if (unclosed) {
    add(`${file} row ${unclosed}`, "a cell starts with a double quote (\") that is never closed: everything after it was read as that one cell",
      "una celda empieza con comillas dobles (\") que nunca se cierran: todo lo que sigue se leyó como esa celda");
  }
  const header = rows[0] || [];
  if (!header.some((c) => oneLine(c))) {
    add(file, "the file is empty: the first row must be the header (id,on,theme,…)",
      "el archivo está vacío: la primera fila debe ser el encabezado (id,on,theme,…)");
    return { items, problems, rows: 0, rowOf };
  }
  const col = Object.create(null);
  const twice = new Set();
  header.forEach((h, i) => {
    const k = oneLine(h).toLowerCase();
    if (!k) return;
    if (!(k in col)) col[k] = i;
    else if (COLUMNS.includes(k) && !twice.has(k)) {
      twice.add(k);
      add(`${file} header`, `column ${k} is in the header twice: the first one is used`,
        `la columna ${k} está dos veces en el encabezado: se usa la primera`);
    }
  });
  const needed = ["id", "theme", "level"];
  for (const need of needed) {
    if (!(need in col)) add(`${file} header`, `the header (first row) has no ${need} column`, `el encabezado (primera fila) no tiene la columna ${need}`);
  }
  if (needed.some((k) => !(k in col))) return { items, problems, rows: rows.length - 1, rowOf };

  const seen = new Map();                              // id → the row it was first used in
  const spelled = { en: new Map(), es: new Map() };    // a language's letters → { row, id } of the first row with them
  for (let r = 1; r < rows.length; r++) {
    const cells = rows[r];
    const rowNo = r + 1;
    if (!cells.some((c) => oneLine(c))) continue;      // a blank row
    const get = (k) => (k in col ? cells[col[k]] ?? "" : "");
    const idRaw = oneLine(get("id"));
    if (idRaw.startsWith("#")) continue;               // a draft or a note
    const where = `${file} row ${rowNo}${idRaw ? ` (${[...idRaw].slice(0, LIMITS.id).join("")})` : ""}`;
    const errs = [];
    const err = (en, es) => errs.push([en, es]);
    const flush = () => errs.forEach(([en, es]) => add(where, en, es));

    if (cells.length > header.length && cells.slice(header.length).some((c) => oneLine(c))) {
      err(`the row has ${cells.length} cells but the header has ${header.length}: a comma inside a word or a hint needs the whole cell in double quotes`,
        `la fila tiene ${cells.length} celdas pero el encabezado tiene ${header.length}: una coma dentro de una palabra o una pista necesita la celda entera entre comillas dobles`);
      flush();
      continue;
    }

    let id = "";
    if (!idRaw) err("id is empty", "falta el id");
    else if (!ID.test(idRaw) || len(idRaw) > LIMITS.id) {
      err(`id "${idRaw}": use only a–z, 0–9 and dashes (no spaces or capitals), at most ${LIMITS.id} characters`,
        `id "${idRaw}": usa solo a–z, 0–9 y guiones (sin espacios ni mayúsculas), ${LIMITS.id} caracteres como máximo`);
    } else if (seen.has(idRaw)) {
      err(`id "${idRaw}" is already used in row ${seen.get(idRaw)}`, `el id "${idRaw}" ya se usa en la fila ${seen.get(idRaw)}`);
    } else {
      id = idRaw;
      seen.set(id, rowNo);
    }
    const onRaw = oneLine(get("on"));
    let on = true;
    if (onRaw) {
      const lc = onRaw.toLowerCase();
      if (ON_NO.includes(lc)) on = false;
      else if (!ON_YES.includes(lc)) err(`on "${onRaw}": write yes or no`, `on "${onRaw}": escribe yes o no`);
    }
    const themeRaw = oneLine(get("theme"));
    const theme = themeRaw.toLowerCase();
    if (!themeRaw) err(`theme is empty (${list(THEMES)})`, `falta theme (${list(THEMES)})`);
    else if (!THEMES.includes(theme) && !themeNames.includes(theme)) {
      err(`theme "${themeRaw}" is not one of: ${list(THEMES)} — a new theme also needs its name in src/_i18n/word-search.json ("wordsearch.theme.${theme}", in English and Spanish)`,
        `theme "${themeRaw}" no es uno de: ${list(THEMES)}; un tema nuevo necesita también su nombre en src/_i18n/word-search.json ("wordsearch.theme.${theme}", en inglés y en español)`);
    }
    const levelRaw = oneLine(get("level"));
    const level = /^[123]$/.test(levelRaw) ? Number(levelRaw) : 0;
    if (!levelRaw) err("level is empty: write 1, 2 or 3", "falta level: escribe 1, 2 o 3");
    else if (!level) err(`level "${levelRaw}": write 1 (short and common), 2 or 3 (long and rare)`, `level "${levelRaw}": escribe 1 (corta y común), 2 o 3 (larga y poco común)`);

    const L = {};
    const langs = [];
    for (const lang of LANGS) {
      const word = oneLine(get(lang));
      const hint = oneLine(get(`hint_${lang}`));
      L[lang] = { word, hint, letters: "" };
      if (!word) {
        if (hint) {
          err(`hint_${lang} is filled but ${lang} is empty: write the ${LANG_NAME[lang].en} word, or empty the hint`,
            `hint_${lang} tiene texto pero ${lang} está vacío: escribe la palabra en ${LANG_NAME[lang].es} o vacía la pista`);
        }
        continue;
      }
      langs.push(lang);
      const n = len(word);
      if (n > LIMITS.word) {
        err(`${lang}: ${n} characters (${LIMITS.word} at most)`, `${lang}: ${n} caracteres (${LIMITS.word} como máximo)`);
      }
      const lt = gridLetters(word, lang);
      L[lang].letters = lt;
      if (lt.length < LIMITS.letters[0] || lt.length > LIMITS.letters[1]) {
        err(`${lang} "${word}": ${lt.length} letters in a grid (${LIMITS.letters[0]} to ${LIMITS.letters[1]})`,
          `${lang} "${word}": ${lt.length} letras en la cuadrícula (de ${LIMITS.letters[0]} a ${LIMITS.letters[1]})`);
      }
      if (hint && len(hint) > LIMITS.hint) {
        err(`hint_${lang}: ${len(hint)} characters (${LIMITS.hint} at most)`, `hint_${lang}: ${len(hint)} caracteres (${LIMITS.hint} como máximo)`);
      }
      for (const [name, v] of [[lang, word], [`hint_${lang}`, hint]]) {
        if (!v) continue;
        for (const hit of refusedIn(v)) {
          err(`${name}: “${hit.word}” is not used in the word search — ${hit.en}`, `${name}: “${hit.word}” no se usa en la sopa de letras: ${hit.es}`);
        }
      }
    }
    if (!langs.length) {
      err("the row has no word in English or Spanish: fill in en, es or both", "la fila no tiene palabra en inglés ni en español: completa en, es o los dos");
    }
    // two rows that are on with the same letters in a language: a sheet could list the same word twice (the first
    // keeps them)
    if (!errs.length && on) {
      for (const lang of langs) {
        const first = spelled[lang].get(L[lang].letters);
        if (first) {
          err(`${lang} spells ${L[lang].letters}, as row ${first.row} (${first.id}) does: a sheet could list the same word twice`,
            `${lang} se escribe ${L[lang].letters}, como la fila ${first.row} (${first.id}): una hoja podría mostrar la misma palabra dos veces`);
        }
      }
      if (!errs.length) for (const lang of langs) spelled[lang].set(L[lang].letters, { row: rowNo, id });
    }
    if (errs.length) {
      flush();
      continue;
    }
    if (!on) continue;
    items.push({
      id, theme, level,
      en: langs.includes("en") ? L.en.word : "", es: langs.includes("es") ? L.es.word : "",
      hint: { en: langs.includes("en") ? L.en.hint : "", es: langs.includes("es") ? L.es.hint : "" },
    });
    rowOf[id] = rowNo;
  }
  return { items, problems, rows: rows.length - 1, rowOf };
}

/* ------------------------------------------------------------------ */
/*  Loading the owner's file (the `wordsearch` global)                  */
/* ------------------------------------------------------------------ */
const ROOT = process.cwd();
const readText = (p) => {
  try {
    return fs.readFileSync(path.resolve(ROOT, p), "utf8");
  } catch {
    return null;
  }
};
const readJson = (p) => {
  const s = readText(p);
  if (s === null) return null;
  try {
    return JSON.parse(s);
  } catch {
    return null;
  }
};

/**
 * The `wordsearch` global (src/_data/wordsearch.js):
 *   opts.csv / opts.csvText      the CSV's path (content/games/word-search.csv) or its text
 *   opts.i18n / opts.themeNames  src/_i18n/word-search.json's path (the default) or the themes it names
 * → { file, found, rows, items (checked, on), problems, themes (THEMES, then any other theme a word uses, in file
 *     order) }. Problems never stop the build.
 */
export function loadWordSearch(opts = {}) {
  const csvFile = opts.csv || "content/games/word-search.csv";
  const file = path.basename(csvFile);
  const csvText = typeof opts.csvText === "string" ? opts.csvText : readText(csvFile);
  const themeNames = Array.isArray(opts.themeNames) ? opts.themeNames : themeNamesOf(readJson(opts.i18n || "src/_i18n/word-search.json"));
  if (csvText === null) {
    return {
      file: csvFile, found: false, rows: 0, items: [], themes: [...THEMES],
      problems: [{ where: file, en: `${csvFile} was not found: the word search has no words`, es: `no se encontró ${csvFile}: la sopa de letras no tiene palabras` }],
    };
  }
  const checked = checkWordSearchCsv(csvText, { file, themeNames });
  const themes = [...THEMES];
  for (const it of checked.items) if (!themes.includes(it.theme)) themes.push(it.theme);
  return { file: csvFile, found: true, rows: checked.rows, items: checked.items, problems: checked.problems, themes };
}

/** The build log's `[word-search]` lines (as bingo.js logBingoProblems: the first 40; a plain console.warn, never a
 *  build warning — the Code check stops on the real file's instead: tests/test_word_search_csv.py Real). */
export function logWordSearchProblems(problems) {
  const all = arr(problems);
  if (!all.length) return;
  const lines = all.slice(0, 40).map((p) => `${p.where}: ${p.en}`);
  if (all.length > 40) lines.push(`… and ${all.length - 40} more (python tests/test_word_search_csv.py content/games/word-search.csv lists them all)`);
  console.warn(`[word-search] ${all.length} problem(s) — left out:\n  ${lines.join("\n  ")}`);
}

/* ------------------------------------------------------------------ */
/*  The no-JS sample sheet                                              */
/* ------------------------------------------------------------------ */
const CORE = "src/assets/js/word-search-core.js";
/** GVWordSearch (word-search-core.js run after games-core.js), once per build — or null. */
export function wordSearchCore() {
  return gameCore(CORE, "GVWordSearch");
}
// a value from the vm context as a plain object of this realm
const plain = (v) => JSON.parse(JSON.stringify(v));

/** The sheet's own words (wordsearch.sheet.*) of a language, without the prefix. */
function sheetWords(lang) {
  const out = {};
  for (const k of ["title", "how_find", "how_clues", "how_lengths", "how_hidden", "dirs_ad", "dirs_diag", "dirs_any", "dirs_some",
    "list_words", "list_clues", "list_lengths", "grid_label"]) {
    out[k] = translateKey(`wordsearch.sheet.${k}`, lang);
  }
  return out;
}

/** Puzzle 1 of the sample code, at the Medium level in the page's language (the header says what comes back). */
export function wordSearchSample(ws, lang = "en", opts = {}) {
  const W = wordSearchCore();
  const L = lang === "es" ? "es" : "en";
  if (!W) return { ok: false };
  const items = isMap(ws) && Array.isArray(ws.items) ? ws.items : [];
  const raw = { level: "medium", ...(isMap(opts) ? opts : {}), lang: L, sheets: 1, same: false };
  if (!W.normalize(raw).code) raw.code = SAMPLE_CODE;
  const settings = plain(W.normalize(raw));
  const p = plain(W.plan(settings));
  const sheet = plain(W.sheet(items, settings, 0));
  const words = sheetWords(L);
  const ok = sheet.words.length >= Math.min(4, p.words);
  const cells = [];
  // (each letter at its square's middle, its baseline DROP of its size lower: word-search.js draws them so)
  const dy = Math.round((0.5 + W.LETTER * W.DROP) * 1000) / 1000;
  sheet.grid.forEach((row, y) => [...row].forEach((ch, x) => cells.push({ x: x + 0.5, y: Math.round((y + dy) * 1000) / 1000, ch })));
  const entries = sheet.words.map((w) => plain(W.listEntry(w, p.list, L)));
  const listHead = p.list === "clues" ? words.list_clues : p.list === "lengths" ? words.list_lengths : words.list_words;
  const G = gamesCore();
  return {
    ok, settings, plan: p, sheet, cells, entries, words, listHead,
    how: W.howTo(settings, words, sheet), title: settings.title || words.title,
    box: plain(G.sheetBox(settings.paper, settings.orient)),
    foot: translateKey("games.sheet.puzzle_of", L, { n: 1, total: 1, code: settings.code }),
    gridLabel: G.fmt(words.grid_label, { rows: sheet.rows, cols: sheet.cols }),
    letter: W.LETTER,
  };
}

export default function (eleventyConfig) {
  // {% set sample = wordsearch | wordSearchSample(lang) %} — src/pages/games-word-search.njk (the no-JS sample sheet)
  eleventyConfig.addFilter("wordSearchSample", (ws, lang, opts) => wordSearchSample(ws, lang, opts));
}
