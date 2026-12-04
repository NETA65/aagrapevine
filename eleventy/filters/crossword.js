// The Grapevine & La Viña Crossword (Committee › Games: /games/crossword/ and /es/games/crossword/) — its clues at build
// time, and the page's no-JavaScript sample sheet. Auto-loaded by eleventy.config.js like every eleventy/filters/*.js:
// the default export below registers the page's one filter, crosswordSample. Owned by src/_data/crossword.js (the
// `crossword` global); the puzzles themselves are made and laid out by src/assets/js/crossword-core.js
// (window.GVCrossword, pure: the browser's builder and this build's sample) and src/assets/js/crossword.js (the Alpine
// builder), on src/pages/games-crossword.njk. content/games/README.md "Crossword" is the owner's guide to every column;
// how-to/crossword.md the guide to the page.
//
//   checkCrosswordCsv(text, opts) → { items, problems, rows } — every row checked and shaped (the rules below);
//                                  tests/test_crossword_csv.py holds the fixtures and the committee's file to them
//                                  (Real: the Code check). Pure: the text and opts only (no file, no clock).
//   loadCrossword(opts)           → the `crossword` global: { file, found, rows, items, problems, themes }
//   logCrosswordProblems(problems)→ the build log's "[crossword] N problem(s) — left out:" lines
//   themeNamesOf(json)            → the themes src/_i18n/crossword.json names ("crossword.theme.<theme>", en and es)
//   crosswordSample(crossword, lang, opts) → { ok, settings, sheet, words, intro (the line under the title) } — puzzle 1
//                                  of the game code SAMPLE_CODE ("GV65") at Easy in the page's language, made by
//                                  crossword-core.js itself (game-cores.js gameCore: the very sheet the builder draws
//                                  with those settings); ok false (sheet null) when the clues are too few or the
//                                  core is missing. opts.words: the page's
//                                  sheet words in that language (src/_i18n/crossword.json crossword.sheet.* and
//                                  games.json games.sheet.*: what is missing comes from GVCrossword.WORDS).
//
// The CSV: UTF-8 (a BOM is fine; a byte that is not UTF-8 is named), commas, RFC 4180 quotes (booth.js parseCsv: the
// booth display's reader, the one Python's csv module agrees with), the first row the header: column names in any
// order and capitalization, an unknown column ignored, a known one twice → the first one (named); the header needs
// id, theme and level. A blank row and a row whose id starts with "#" (a comment) are skipped. A row with any mistake
// is left out (every mistake of it listed); a row switched off (on = no) is checked like the others but not used.
// Every cell is read as one line: Unicode NFC, each run of white space one space, nothing around it.
//   id          needed; a–z, 0–9 and dashes (no dash at either end or twice in a row), 48 at most; unique
//   on          yes / blank (yes) / no (yes, y, true, 1, si, sí · no, n, false, 0)
//   theme       needed: one of GVCrossword.THEMES (capitals ignored) — or a new theme src/_i18n/crossword.json names
//               ("crossword.theme.<theme>" in English and Spanish: opts.themeNames)
//   level       needed: 1 (most members know it), 2 or 3 (for those who know Grapevine and La Viña well)
//   answer_*    the answer as it is written ("La Viña", "Twelve Steps"): 3 to 15 letters in the grid (GVGames.letters:
//               spaces, hyphens, apostrophes and accents do not count; Ñ is a letter of its own in Spanish), 40
//               characters at most
//   clue_*      the clue: 160 characters at most; it never says its own answer (a word of the clue the same letters
//               as the answer — "Grapevine" in a GRAPEVINE clue —, its plural or possessive, or its singular — "Steps"
//               in a STEP clue — gives it away: crossword-core.js formsOf; "____" for the blank)
//   source      where the fact was checked (a link, "history.yml", a factbase id): never shown
//   notes       the committee's own: never shown, never checked
// Languages: a row is offered in a language when it has that language's answer AND clue (one without the other is a
// mistake); a row with neither language is one too. Two rows that are on never have the same answer letters in a
// language (a puzzle could hold the same word twice): the later one is named and left out. Every shown cell says
// none of the refused words (booth.js refusedIn: no donations, no contributions to Grapevine, no sales or urgency
// words, "document" rather than PDF, no unverified claims, not "Conference-approved").
// Problem lines are the booth's and bingo's: { where: "crossword.csv row 14 (preamble)", en, es }.
// Items, in file order: { id, theme, level, answer: { en, es }, clue: { en, es } } — "" in a language the row is not
// offered in.

import fs from "node:fs";
import path from "node:path";
import { parseCsv, refusedIn } from "./booth.js";
import { gamesCore, gameCore, SAMPLE_CODE } from "../game-cores.js";

const CORE = "src/assets/js/crossword-core.js";
const LANGS = ["en", "es"];

/** Every column of content/games/crossword.csv, in the shipped file's order (the order in a file is free). */
export const COLUMNS = ["id", "on", "theme", "level", "answer_en", "clue_en", "answer_es", "clue_es", "source", "notes"];
/** The lengths: id, an answer's characters and its letters in the grid, a clue. */
export const LIMITS = Object.freeze({ id: 48, answer: 40, lettersMin: 3, lettersMax: 15, clue: 160 });

const ID = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
// white space spelled out (booth.js WS_CHARS: JavaScript's and Python's \s disagree on a few characters)
const WS_CHARS = " \\t\\n\\r\\f\\v\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000\\ufeff";
const TRIM = new RegExp(`^[${WS_CHARS}]+|[${WS_CHARS}]+$`, "g");
const SPACES = new RegExp(`[${WS_CHARS}]+`, "g");
const ON_YES = ["yes", "y", "true", "1", "si", "sí"];
const ON_NO = ["no", "n", "false", "0"];
const LANG_NAME = { en: { en: "English", es: "inglés" }, es: { en: "Spanish", es: "español" } };
const isMap = (v) => !!v && typeof v === "object" && !Array.isArray(v);
const arr = (v) => (Array.isArray(v) ? v : []);
/** A cell as the checks read it: Unicode NFC, every run of white space one space, nothing around it. */
const oneLine = (v) => String(v ?? "").normalize("NFC").replace(SPACES, " ").replace(TRIM, "");
/** Length in characters as a person counts them (code points). */
const len = (s) => [...String(s)].length;

/** The crossword's core (crossword-core.js), run once for the build after games-core.js — or null. */
export function crosswordCore() {
  return gameCore(CORE, "GVCrossword");
}
/** The themes the core knows, in the builder's order (crossword-core.js THEMES: one list for the page and here). */
export function themes() {
  const X = crosswordCore();
  return X ? [...X.THEMES] : [];
}

/** src/_i18n/crossword.json (its data) → the themes it names: every "crossword.theme.<theme>" whose English and
 *  Spanish are both filled in, in the file's order. */
export function themeNamesOf(json) {
  if (!isMap(json)) return [];
  const out = [];
  for (const [k, v] of Object.entries(json)) {
    const m = /^crossword\.theme\.([a-z][a-z0-9-]*)$/.exec(k);
    if (m && isMap(v) && oneLine(v.en) && oneLine(v.es) && !out.includes(m[1])) out.push(m[1]);
  }
  return out;
}

/**
 * content/games/crossword.csv (its text) → { items, problems, rows }: the clues the puzzles can use, in file order, a
 * problem line for each mistake — { where: "crossword.csv row 14 (preamble)", en, es } — and the number of rows after
 * the header (the rules are at the top).
 *   opts.file        the name the lines give the file ("crossword.csv")
 *   opts.themeNames  the themes src/_i18n/crossword.json names (themeNamesOf): a theme outside the core's list is
 *                    accepted when it is one of them (loadCrossword reads the file)
 */
export function checkCrosswordCsv(text, opts = {}) {
  const G = gamesCore();
  const file = opts.file || "crossword.csv";
  const known = themes();
  const named = arr(opts.themeNames);
  const items = [];
  const problems = [];
  const add = (where, en, es) => problems.push({ where, en, es });
  const raw = String(text ?? "").replace(/^﻿/, "");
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
    add(file, "the file is empty: the first row must be the header (id,on,theme,level,…)",
      "el archivo está vacío: la primera fila debe ser el encabezado (id,on,theme,level,…)");
    return { items, problems, rows: 0 };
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
  if (needed.some((k) => !(k in col))) return { items, problems, rows: rows.length - 1 };

  const seen = new Map();                                  // id → its row
  const answers = { en: new Map(), es: new Map() };        // the grid's letters → { row, id }
  for (let r = 1; r < rows.length; r++) {
    const cells = rows[r];
    const rowNo = r + 1;
    if (!cells.some((c) => oneLine(c))) continue;          // a blank row
    const get = (k) => (k in col ? cells[col[k]] ?? "" : "");
    const idRaw = oneLine(get("id"));
    if (idRaw.startsWith("#")) continue;                   // a comment
    if (rowNo === unclosed) continue;                      // (its quote swallowed the rest: the file's line says so)
    const where = `${file} row ${rowNo}${idRaw ? ` (${[...idRaw].slice(0, LIMITS.id).join("")})` : ""}`;
    const errs = [];
    const err = (en, es) => errs.push([en, es]);
    const flush = () => errs.forEach(([en, es]) => add(where, en, es));
    if (cells.length > header.length && cells.slice(header.length).some((c) => oneLine(c))) {
      err(`the row has ${cells.length} cells but the header has ${header.length}: a comma inside a text needs the whole cell in double quotes`,
        `la fila tiene ${cells.length} celdas pero el encabezado tiene ${header.length}: una coma dentro de un texto necesita la celda entera entre comillas dobles`);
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
    const onRaw = oneLine(get("on")), onLc = onRaw.toLowerCase();
    let on = true;
    if (onRaw && ON_NO.includes(onLc)) on = false;
    else if (onRaw && !ON_YES.includes(onLc)) err(`on "${onRaw}": write yes or no`, `on "${onRaw}": escribe yes o no`);
    const themeRaw = oneLine(get("theme"));
    const theme = themeRaw.toLowerCase();
    const themeOk = known.includes(theme) || named.includes(theme);
    if (!themeRaw) err(`theme is empty (${known.join(", ")})`, `falta theme (${known.join(", ")})`);
    else if (!themeOk) {
      err(`theme "${themeRaw}" is not one of: ${known.join(", ")} — a new theme also needs its name in src/_i18n/crossword.json ("crossword.theme.${theme}", in English and Spanish)`,
        `theme "${themeRaw}" no es uno de: ${known.join(", ")}; un tema nuevo necesita también su nombre en src/_i18n/crossword.json ("crossword.theme.${theme}", en inglés y en español)`);
    }
    const levelRaw = oneLine(get("level"));
    const level = /^[123]$/.test(levelRaw) ? Number(levelRaw) : 0;
    if (!level) err(`level "${levelRaw}": write 1, 2 or 3`, `level "${levelRaw}": escribe 1, 2 o 3`);
    const answer = { en: "", es: "" };
    const clue = { en: "", es: "" };
    const letters = { en: "", es: "" };
    for (const L of LANGS) {
      const a = oneLine(get(`answer_${L}`)), c = oneLine(get(`clue_${L}`));
      const name = LANG_NAME[L];
      if (!a && !c) continue;
      if (!a || !c) {
        err(`answer_${L} and clue_${L} go together: the ${name.en} ${a ? "clue" : "answer"} is missing`,
          `answer_${L} y clue_${L} van juntas: falta ${a ? "la pista" : "la respuesta"} en ${name.es}`);
        continue;
      }
      const lt = G.letters(a, L);
      let ok = true;
      if (len(a) > LIMITS.answer) {
        ok = false;
        err(`answer_${L}: ${len(a)} characters (${LIMITS.answer} at most)`, `answer_${L}: ${len(a)} caracteres (${LIMITS.answer} como máximo)`);
      } else if (lt.length < LIMITS.lettersMin || lt.length > LIMITS.lettersMax) {
        ok = false;
        err(`answer_${L} "${a}": ${lt.length} letters in the grid (${LIMITS.lettersMin} to ${LIMITS.lettersMax})`,
          `answer_${L} "${a}": ${lt.length} letras en la cuadrícula (de ${LIMITS.lettersMin} a ${LIMITS.lettersMax})`);
      }
      if (len(c) > LIMITS.clue) {
        ok = false;
        err(`clue_${L}: ${len(c)} characters (${LIMITS.clue} at most)`, `clue_${L}: ${len(c)} caracteres (${LIMITS.clue} como máximo)`);
      }
      // a clue that says its own answer gives it away: a word of it — or, for an answer of several words, as many
      // words in a row — with the answer's letters ("La revista La Viña": LA VIÑA), its plural or possessive or its
      // singular ("the Steps" in a STEP clue: GVCrossword.formsOf — the rule a sheet keeps between its clues)
      if (lt && givesAway(c, lt, oneLine(a).split(" ").length, L, G)) {
        ok = false;
        err(`clue_${L} says its own answer (${a}): use ____ for the blank`, `clue_${L} dice su propia respuesta (${a}): usa ____ para el espacio`);
      }
      for (const [cell, v] of [[`answer_${L}`, a], [`clue_${L}`, c]]) {
        for (const x of refusedIn(v)) {
          ok = false;
          err(`${cell}: "${x.word}" — ${x.en}`, `${cell}: "${x.word}": ${x.es}`);
        }
      }
      if (!ok) continue;
      answer[L] = a;
      clue[L] = c;
      letters[L] = lt;
    }
    if (!errs.length && !answer.en && !answer.es) {
      err("the row has no answer and clue in either language (answer_en + clue_en, answer_es + clue_es)",
        "la fila no tiene respuesta y pista en ningún idioma (answer_en + clue_en, answer_es + clue_es)");
    }
    if (errs.length) { flush(); continue; }
    if (!on) continue;
    // the same answer twice in a language: the later row is left out whole (both its languages)
    let same = false;
    for (const L of LANGS) {
      if (!letters[L]) continue;
      const first = answers[L].get(letters[L]);
      if (first) {
        same = true;
        add(where, `answer_${L} "${answer[L]}" is the same answer as row ${first.row} (${first.id}): a puzzle could hold it twice`,
          `answer_${L} "${answer[L]}" es la misma respuesta que la fila ${first.row} (${first.id}): un crucigrama podría tenerla dos veces`);
      }
    }
    if (same) continue;
    for (const L of LANGS) if (letters[L]) answers[L].set(letters[L], { row: rowNo, id });
    items.push({ id, theme, level, answer, clue });
  }
  return { items, problems, rows: rows.length - 1 };
}

/** A clue that holds its own answer: one word, or n words in a row, with the answer's letters — or another of its
 *  forms (crossword-core.js formsOf: the plural or possessive, the singular). */
function givesAway(clue, letters, n, L, G) {
  const X = crosswordCore();
  const forms = new Set(X ? X.formsOf(letters) : [letters]);
  const words = clue.split(/[\s/,;:.!?¿¡()«»"“”]+/).filter(Boolean);
  for (const k of new Set([1, n])) {
    for (let i = 0; i + k <= words.length; i++) if (forms.has(G.letters(words.slice(i, i + k).join(" "), L))) return true;
  }
  return false;
}

/** The build's log lines for the problems (never fatal: the rows are left out; the Code check fails on the real
 *  file's — tests/test_crossword_csv.py Real). */
export function logCrosswordProblems(problems) {
  const all = arr(problems);
  if (!all.length) return;
  const lines = all.slice(0, 40).map((p) => `${p.where}: ${p.en}`);
  if (all.length > 40) lines.push(`… and ${all.length - 40} more (python -m unittest tests.test_crossword_csv lists them)`);
  console.warn(`[crossword] ${all.length} problem(s) — left out:\n  ${lines.join("\n  ")}`);
}

/** The `crossword` global: the file read and checked (see the top). opts: { csv (its path), i18n (the words' path) }. */
export function loadCrossword(opts = {}) {
  const file = opts.csv || "content/games/crossword.csv";
  let names = [];
  try {
    names = themeNamesOf(JSON.parse(fs.readFileSync(path.resolve(opts.i18n || "src/_i18n/crossword.json"), "utf8")));
  } catch { names = []; }
  let text = null;
  try { text = fs.readFileSync(path.resolve(file)); } catch { text = null; }
  if (text === null) {
    return { file, found: false, rows: 0, items: [], themes: [],
      problems: [{ where: path.basename(file), en: "the file is missing: no clues", es: "falta el archivo: no hay pistas" }] };
  }
  // (a byte that is not UTF-8 becomes U+FFFD: the checker names it)
  const decoded = new TextDecoder("utf-8").decode(text).replace(/^﻿/, "");
  const checked = checkCrosswordCsv(decoded, { file: path.basename(file), themeNames: names });
  const order = themes();
  const used = [];
  for (const it of checked.items) if (!used.includes(it.theme)) used.push(it.theme);
  const themesShown = [...order.filter((t) => used.includes(t)), ...used.filter((t) => !order.includes(t))];
  return { file, found: true, rows: checked.rows, items: checked.items, problems: checked.problems, themes: themesShown };
}

const plain = (v) => JSON.parse(JSON.stringify(v));

/** Puzzle 1 of SAMPLE_CODE at Easy, in the page's language (see the top). */
export function crosswordSample(crossword, lang = "en", opts = {}) {
  const X = crosswordCore();
  const L = lang === "es" ? "es" : "en";
  const items = isMap(crossword) && Array.isArray(crossword.items) ? crossword.items : [];
  if (!X) return { ok: false, settings: null, sheet: null };
  const settings = plain(X.normalize({ lang: L, level: "easy", code: SAMPLE_CODE, sheets: 1, key: "none" }));
  const words = plain(X.wordsFor(L, isMap(opts) ? opts.words : null));
  const sheet = plain(X.sheet(items, settings, 0, words));
  if (sheet.error) return { ok: false, settings, sheet: null, words };
  return { ok: true, settings, sheet, words, intro: X.introOf(settings, words, sheet.bank.length) };
}

export default function (eleventyConfig) {
  // {% set sample = crossword | crosswordSample(lang, { words: … }) %} — src/pages/games-crossword.njk (the no-JS sample)
  eleventyConfig.addFilter("crosswordSample", (crossword, lang, opts) => crosswordSample(crossword, lang, opts));
}
