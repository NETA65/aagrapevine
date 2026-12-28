// Three on the Vine / Tres en racimo (Committee › Games: /games/tic-tac-toe/, /es/games/tic-tac-toe/) — its question
// cards at build time, and the page's no-JavaScript sample board and sample sheet. Auto-loaded by eleventy.config.js
// like every eleventy/filters/*.js: the default export registers the page's two filters, tttSample and
// tttPrintSample. Owned by src/_data/ticTacToe.js (the `ticTacToe` global); the game itself is src/assets/js/tic-tac-toe-core.js
// (window.GVTicTacToe, pure: the browser's game and this build's sample alike) and src/assets/js/tic-tac-toe.js (the
// Alpine page script). content/games/README.md "Three on the Vine" is the owner's guide to every column;
// how-to/tic-tac-toe.md the guide to the page.
//
//   checkTicTacToeCsv(text, opts) → { items, problems, rows } — every row checked and shaped (the rules below);
//                                  tests/test_tic_tac_toe_csv.py holds the fixtures and the committee's file to them
//                                  (Real: the Code check). Pure: the text and opts only (no file, no clock).
//   loadTicTacToe(opts)           → the `ticTacToe` global: { file, found, rows, items, problems, themes, counts,
//                                  short }
//   bankCounts(items)             → { en, es }: each language's complete rows — { rows, levels: { 1, 2, 3 }, themes:
//                                  { <theme>: { 1, 2, 3 } } }
//   bankShort(items)              → [{ lang, what ("rows" | "level1" | "upper"), theme, have, want, en, es }]: where the
//                                  bank is under TARGETS (SPEC §Q: 60 complete rows a language; 4 level-1 rows of
//                                  every theme a language; 30 rows of levels 2–3 a language — a 5 × 5 Hard game with
//                                  every theme on)
//   logTicTacToeProblems(problems, short) → the build log: "[tic-tac-toe] N problem(s) — left out:" (each row left
//                                  out), and "[tic-tac-toe] note: …" for a bank under its targets (not a warning: the
//                                  game still plays — the Code check's Real test names it)
//   tttRefusedIn(text)            → the refused words in a shown cell: booth.js refusedIn's, then GAME_REFUSED's
//   tttSample(ticTacToe, lang)    → the no-JS sample: GVTicTacToe.sample(items, { qlang: lang }, SAMPLE_CODE)
//   tttPrintSample(ticTacToe, lang) → the no-JS sample SHEET (the print stage): GVTicTacToe.printPlan's board & pieces
//                                  page — 3 × 3, grapes & leaves, Letter, the page's language, the Meetings & contact
//                                  strip's room kept — which the page draws as the script would and prints as it is
//
// The CSV: UTF-8 (a BOM is fine; a byte that is not UTF-8 is named), commas, RFC 4180 quotes (booth.js parseCsv), the
// first row the header: column names in any order and capitalization, an unknown column ignored, a known one twice →
// the first one (named); the header needs id, theme, level and source. A blank row and a row whose id starts with "#"
// (a comment) are skipped. A row with any mistake is left out (every mistake of it listed); a row switched off (on =
// no) is checked like the others but not used. Every cell is read as one line: Unicode NFC, each run of white space one
// space, nothing around it.
//   id          needed; a–z, 0–9 and dashes (no dash at either end or twice in a row), 48 at most; unique (a theme
//               prefix by custom: gv-founded-1944)
//   on          yes / blank (yes) / no (yes, y, true, 1, si, sí · no, n, false, 0)
//   theme       needed: one of GVTicTacToe.THEMES (capitals ignored)
//   level       needed: 1 (most members know it), 2 or 3
//   q_*         the question, 140 characters at most
//   a_*         the right answer; x1_* x2_* x3_* three WRONG answers — 48 characters at most each
//   note_*      optional: the "Did you know?" line after the answer, 160 at most
//   source      needed: where the fact was checked (a factbase id, a page, "P-52 p. 17" …) — never shown
//   notes       the committee's own: never shown, never checked
// A language is complete (q, a, x1, x2, x3; the note optional) or wholly blank (its note too); a row has at least one
// complete language. In a language: the four answers all differ (capitals, accents and punctuation aside); the question
// never holds its own answer (the answer's words, in a row); no shown cell says a refused word (tttRefusedIn: booth.js
// refusedIn — PDF, donations, contributions to Grapevine, sales and urgency words … — and the game's own: prices and
// sales, last names, drinking, the site's wording — never quiz, lesson, class, teach, automatically, bot …). Two rows
// that are on never ask the same question in a language (the later one is named and left out).
// Problem lines are the other games': { where: "tic-tac-toe.csv row 14 (gv-founded-1944)", en, es }.
// Items, in file order: { id, theme, level, q: { en, es }, a: { en, es }, x: { en: [x1, x2, x3], es: [...] }, note:
// { en, es } } — "" (or []) in a language the row is not offered in.

import fs from "node:fs";
import path from "node:path";
import { parseCsv, refusedIn } from "./booth.js";
import { gamesCore, gameCore, SAMPLE_CODE } from "../game-cores.js";

const CORE = "src/assets/js/tic-tac-toe-core.js";
const LANGS = ["en", "es"];
/** Every column of content/games/tic-tac-toe.csv, in the shipped file's order (the order in a file is free). */
export const COLUMNS = ["id", "on", "theme", "level", "q_en", "a_en", "x1_en", "x2_en", "x3_en", "note_en",
  "q_es", "a_es", "x1_es", "x2_es", "x3_es", "note_es", "source", "notes"];
/** The lengths (characters as a person counts them). */
export const LIMITS = Object.freeze({ id: 48, q: 140, option: 48, note: 160 });
/** The bank's targets (SPEC §Q), each language: complete rows; level-1 rows of every theme; rows of levels 2–3. */
export const TARGETS = Object.freeze({ rows: 60, level1: 4, upper: 30 });
const PARTS = ["q", "a", "x1", "x2", "x3"];
const NEEDED = ["id", "theme", "level", "source"];
const ID = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const W = "[\\p{L}\\p{N}_]";
// white space spelled out (booth.js WS_CHARS: JavaScript's and Python's \s disagree on a few characters)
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
/** Words compared: accents, capitals and punctuation aside ("¡Café!" = "cafe"). */
export const fold = (s) => String(s ?? "").normalize("NFD").replace(/\p{M}+/gu, "").toLowerCase()
  .replace(/[^\p{L}\p{N}]+/gu, " ").trim();

/* ------------------------------------------------------------------ */
/*  Words a card never says (besides booth.js refusedIn)                */
/* ------------------------------------------------------------------ */
const word = (body) => new RegExp(`(?<!${W})(?:${body})(?!${W})`, "iu");
/** The game's own refused words: { re, en, es }; checked after refusedIn. */
export const GAME_REFUSED = [
  // (never "sale" alone: in Spanish it is "comes out" — "¿Cada cuánto sale La Viña?")
  { re: new RegExp(`\\$|(?<!${W})(?:dollars?|d[oó]lar(?:es)?|cents?|centavos?|prices?|priced|precios?|costs?|costos?|`
      + `buy|buys|bought|buying|purchas(?:e|es|ed|ing)|sells?|sold|selling|sales|(?:for|on)${WS}+sale|ventas?|vende|venden|vender|vendi[oó]|`
      + `compra|compras|comprar|compr[oó]|pay|pays|paid|paying|pagar|paga|pagan|pagos?|pag[oó]|discounts?|descuentos?|`
      + `cheap|barat[oa]s?)(?!${W})`, "iu"),
    en: "no prices or sales words: a card tells a fact, it never sells (attraction, not promotion)",
    es: "sin precios ni palabras de venta: una tarjeta cuenta un dato, nunca vende (atracción, no promoción)" },
  { re: word(`wilson|smith|thacher|burnham|snyder|mann|(?:last|full|family)${WS}*names?|surnames?|apellidos?|nombres?${WS}+completos?`),
    en: "first names only (Bill W., Dr. Bob, Lois W.), never a last name: anonymity",
    es: "solo nombres de pila (Bill W., el Dr. Bob, Lois W.), nunca un apellido: anonimato" },
  { re: word(`drink\\p{L}*|drunk\\p{L}*|booze\\p{L}*|beers?|wines?|whiske?ys?|vodka|liquors?|cocktails?|hangovers?|tipsy|`
      + `beb(?:er|ida|idas|iendo|[ií]a|[ií]an|i[oó])|tragos?|borrach\\p{L}*|emborrach\\p{L}*|cervezas?|licor(?:es)?|resacas?`),
    en: "nothing about drinking itself: the cards are about Grapevine, La Viña and AA",
    es: "nada sobre la bebida en sí: las tarjetas hablan de La Viña, Grapevine y AA" },
  // (quiz, never quiz…: Spanish "quizás" is "maybe")
  { re: word(`crawl\\p{L}*|scrap(?:e|es|ed|ing|er|ers)|robots?|bots?|automatically|autom[aá]ticamente|lessons?|`
      + `lecci[oó]n(?:es)?|trainers?|training|quiz(?:zes|zed|zing)?|courses?|curso|curriculum|class(?:es)?|clases?|teach\\p{L}*|`
      + `taught|enseñ\\p{L}*|capacitaci[oó]n|jobs?`),
    en: "the site's wording: AA shares experience (never quiz, lesson, class, teach …), a service is a position, never a job",
    es: "las palabras del sitio: AA comparte su experiencia (nunca examen, lección, clase, enseñar …), un servicio es un puesto, nunca un trabajo" },
];
/** Every refused word in a shown cell → [{ word (as written), en, es }]: booth.js refusedIn's, then the game's own. */
export function tttRefusedIn(text) {
  const s = String(text ?? "");
  const out = refusedIn(s);
  for (const r of GAME_REFUSED) {
    const m = r.re.exec(s);
    if (m) out.push({ word: m[0], en: r.en, es: r.es });
  }
  return out;
}

/* ------------------------------------------------------------------ */
/*  The core                                                            */
/* ------------------------------------------------------------------ */
/** The game's core (tic-tac-toe-core.js), run once for the build after games-core.js — or null. */
export function tttCore() {
  return gameCore(CORE, "GVTicTacToe");
}
/** The themes the core knows, in the builder's order (one list for the page and here). */
export function themes() {
  const T = tttCore();
  return T ? [...T.THEMES] : [];
}

/* ------------------------------------------------------------------ */
/*  Checking the CSV                                                    */
/* ------------------------------------------------------------------ */
/**
 * content/games/tic-tac-toe.csv (its text) → { items, problems, rows }: the cards the game can deal, in file order, a
 * problem line for each mistake — { where: "tic-tac-toe.csv row 14 (gv-founded-1944)", en, es } —, and the number of
 * rows after the header. opts.file: the name the lines give the file ("tic-tac-toe.csv").
 */
export function checkTicTacToeCsv(text, opts = {}) {
  gamesCore();
  const file = opts.file || "tic-tac-toe.csv";
  const known = themes();
  const items = [];
  const problems = [];
  const add = (where, en, es) => problems.push({ where, en, es });
  const raw = String(text ?? "").replace(/^\ufeff/, "");
  if (raw.includes("\ufffd")) {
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
    add(file, "the file is empty: the first row must be the header (id,on,theme,level,q_en,…)",
      "el archivo está vacío: la primera fila debe ser el encabezado (id,on,theme,level,q_en,…)");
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
  for (const need of NEEDED) {
    if (!(need in col)) add(`${file} header`, `the header (first row) has no ${need} column`, `el encabezado (primera fila) no tiene la columna ${need}`);
  }
  if (NEEDED.some((k) => !(k in col))) return { items, problems, rows: rows.length - 1 };

  const seen = new Map();                                  // id → its row
  const asked = { en: new Map(), es: new Map() };          // a question (folded) → { row, id }
  for (let r = 1; r < rows.length; r++) {
    const cells = rows[r];
    const rowNo = r + 1;
    if (!cells.some((c) => oneLine(c))) continue;          // a blank row
    const get = (k) => (k in col ? cells[col[k]] ?? "" : "");
    const idRaw = oneLine(get("id"));
    if (idRaw.startsWith("#")) continue;                  // a comment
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
    if (!themeRaw) err(`theme is empty (${known.join(", ")})`, `falta theme (${known.join(", ")})`);
    else if (!known.includes(theme)) err(`theme "${themeRaw}" is not one of: ${known.join(", ")}`, `theme "${themeRaw}" no es uno de: ${known.join(", ")}`);
    const levelRaw = oneLine(get("level"));
    const level = /^[123]$/.test(levelRaw) ? Number(levelRaw) : 0;
    if (!level) err(`level "${levelRaw}": write 1, 2 or 3`, `level "${levelRaw}": escribe 1, 2 o 3`);
    if (!oneLine(get("source"))) {
      err("source is empty: say where the fact was checked (a factbase id, a page, P-52 p. 17 …)",
        "falta source: di dónde se comprobó el dato (un id del factbase, una página, P-52 p. 17 …)");
    }
    const q = { en: "", es: "" }, a = { en: "", es: "" }, note = { en: "", es: "" }, x = { en: [], es: [] };
    for (const L of LANGS) {
      const v = {};
      for (const p of [...PARTS, "note"]) v[p] = oneLine(get(`${p}_${L}`));
      const name = LANG_NAME[L];
      const filled = PARTS.filter((p) => v[p]);
      if (!filled.length) {
        if (v.note) {
          err(`note_${L} without a card: a language is complete (q_${L}, a_${L}, x1_${L}–x3_${L}) or wholly blank`,
            `note_${L} sin tarjeta: un idioma está completo (q_${L}, a_${L}, x1_${L}–x3_${L}) o del todo en blanco`);
        }
        continue;
      }
      if (filled.length < PARTS.length) {
        const missing = PARTS.filter((p) => !v[p]).map((p) => `${p}_${L}`).join(", ");
        err(`the ${name.en} card is not complete — ${missing} missing (a language is complete: q, a, x1, x2, x3 — or wholly blank)`,
          `la tarjeta en ${name.es} no está completa: falta ${missing} (un idioma está completo: q, a, x1, x2, x3; o del todo en blanco)`);
        continue;
      }
      let ok = true;
      const long = (cell, n, max) => {
        ok = false;
        err(`${cell}: ${n} characters (${max} at most)`, `${cell}: ${n} caracteres (${max} como máximo)`);
      };
      if (len(v.q) > LIMITS.q) long(`q_${L}`, len(v.q), LIMITS.q);
      for (const p of ["a", "x1", "x2", "x3"]) if (len(v[p]) > LIMITS.option) long(`${p}_${L}`, len(v[p]), LIMITS.option);
      if (len(v.note) > LIMITS.note) long(`note_${L}`, len(v.note), LIMITS.note);
      // the four answers all differ (capitals, accents and punctuation aside)
      const opts = ["a", "x1", "x2", "x3"];
      for (let i = 0; i < opts.length; i++) {
        for (let j = i + 1; j < opts.length; j++) {
          if (fold(v[opts[i]]) && fold(v[opts[i]]) === fold(v[opts[j]])) {
            ok = false;
            err(`${opts[i]}_${L} and ${opts[j]}_${L} are the same answer ("${v[opts[j]]}"): every choice must differ`,
              `${opts[i]}_${L} y ${opts[j]}_${L} son la misma respuesta («${v[opts[j]]}»): cada opción debe ser distinta`);
          }
        }
      }
      // the question never holds its own answer
      const fa = fold(v.a);
      if (fa && ` ${fold(v.q)} `.includes(` ${fa} `)) {
        ok = false;
        err(`q_${L} gives its own answer away ("${v.a}")`, `q_${L} revela su propia respuesta («${v.a}»)`);
      }
      for (const p of [...PARTS, "note"]) {
        if (!v[p]) continue;
        for (const hit of tttRefusedIn(v[p])) {
          ok = false;
          err(`${p}_${L}: "${hit.word}" — ${hit.en}`, `${p}_${L}: «${hit.word}»: ${hit.es}`);
        }
      }
      if (!ok) continue;
      q[L] = v.q;
      a[L] = v.a;
      x[L] = [v.x1, v.x2, v.x3];
      note[L] = v.note;
    }
    if (!errs.length && !q.en && !q.es) {
      err("the row has no complete language (q, a, x1, x2 and x3 in English or in Spanish)",
        "la fila no tiene ningún idioma completo (q, a, x1, x2 y x3 en inglés o en español)");
    }
    if (errs.length) { flush(); continue; }
    if (!on) continue;
    // the same question twice in a language: the later row is left out whole
    let same = false;
    for (const L of LANGS) {
      if (!q[L]) continue;
      const first = asked[L].get(fold(q[L]));
      if (first) {
        same = true;
        add(where, `q_${L} is the same question as row ${first.row} (${first.id})`, `q_${L} es la misma pregunta que la fila ${first.row} (${first.id})`);
      }
    }
    if (same) continue;
    for (const L of LANGS) if (q[L]) asked[L].set(fold(q[L]), { row: rowNo, id });
    items.push({ id, theme, level, q, a, x, note });
  }
  return { items, problems, rows: rows.length - 1 };
}

/* ------------------------------------------------------------------ */
/*  The bank's size                                                     */
/* ------------------------------------------------------------------ */
/** Each language's complete rows: { en, es } of { rows, levels: { 1, 2, 3 }, themes: { <theme>: { 1, 2, 3 } } }. */
export function bankCounts(items) {
  const out = {};
  for (const L of LANGS) {
    const c = { rows: 0, levels: { 1: 0, 2: 0, 3: 0 }, themes: {} };
    for (const t of themes()) c.themes[t] = { 1: 0, 2: 0, 3: 0 };
    for (const it of arr(items)) {
      if (!isMap(it) || !it.q || !it.q[L]) continue;
      c.rows += 1;
      c.levels[it.level] += 1;
      if (!c.themes[it.theme]) c.themes[it.theme] = { 1: 0, 2: 0, 3: 0 };
      c.themes[it.theme][it.level] += 1;
    }
    out[L] = c;
  }
  return out;
}
/** Where the bank is under TARGETS (see the top): [] when it holds them all. */
export function bankShort(items) {
  const counts = bankCounts(items), out = [];
  for (const L of LANGS) {
    const c = counts[L], name = LANG_NAME[L];
    if (c.rows < TARGETS.rows) {
      out.push({ lang: L, what: "rows", theme: "", have: c.rows, want: TARGETS.rows,
        en: `${name.en}: ${c.rows} complete rows (${TARGETS.rows} wanted)`, es: `${name.es}: ${c.rows} filas completas (se buscan ${TARGETS.rows})` });
    }
    for (const t of Object.keys(c.themes)) {
      const n = c.themes[t][1];
      if (n < TARGETS.level1) {
        out.push({ lang: L, what: "level1", theme: t, have: n, want: TARGETS.level1,
          en: `${name.en}: theme ${t} has ${n} level-1 rows (${TARGETS.level1} wanted)`,
          es: `${name.es}: el tema ${t} tiene ${n} filas de nivel 1 (se buscan ${TARGETS.level1})` });
      }
    }
    const upper = c.levels[2] + c.levels[3];
    if (upper < TARGETS.upper) {
      out.push({ lang: L, what: "upper", theme: "", have: upper, want: TARGETS.upper,
        en: `${name.en}: ${upper} rows of levels 2–3 (${TARGETS.upper} wanted: a 5 × 5 Hard game with every theme on)`,
        es: `${name.es}: ${upper} filas de niveles 2–3 (se buscan ${TARGETS.upper}: una partida de 5 × 5 en Difícil con todos los temas)` });
    }
  }
  return out;
}

/** The build's log lines (never fatal: a row with a mistake is left out; the Code check fails on the real file's —
 *  tests/test_tic_tac_toe_csv.py Real). short: bankShort's lines, a plain note. */
export function logTicTacToeProblems(problems, short) {
  const all = arr(problems);
  if (all.length) {
    const lines = all.slice(0, 40).map((p) => `${p.where}: ${p.en}`);
    if (all.length > 40) lines.push(`… and ${all.length - 40} more (python -m unittest tests.test_tic_tac_toe_csv lists them)`);
    console.warn(`[tic-tac-toe] ${all.length} problem(s) — left out:\n  ${lines.join("\n  ")}`);
  }
  const few = arr(short);
  if (few.length) console.log(`[tic-tac-toe] note: the question bank is under its targets:\n  ${few.map((s) => s.en).join("\n  ")}`);
}

/** The `ticTacToe` global: the file read and checked (see the top). opts: { csv (its path), csvText (its text instead) }. */
export function loadTicTacToe(opts = {}) {
  const file = opts.csv || "content/games/tic-tac-toe.csv";
  let text = typeof opts.csvText === "string" ? opts.csvText : null;
  if (text === null) {
    try {
      // (a byte that is not UTF-8 becomes U+FFFD: the checker names it)
      text = new TextDecoder("utf-8").decode(fs.readFileSync(path.resolve(file)));
    } catch {
      text = null;
    }
  }
  if (text === null) {
    return { file, found: false, rows: 0, items: [], themes: [], counts: bankCounts([]), short: [],
      problems: [{ where: path.basename(file), en: "the file is missing: no question cards (the game plays without Questions)",
        es: "falta el archivo: no hay tarjetas de preguntas (el juego se juega sin Preguntas)" }] };
  }
  const checked = checkTicTacToeCsv(text, { file: path.basename(file) });
  const order = themes();
  const used = new Set(checked.items.map((it) => it.theme));
  return {
    file, found: true, rows: checked.rows, items: checked.items, problems: checked.problems,
    themes: order.filter((t) => used.has(t)), counts: bankCounts(checked.items),
    short: bankShort(checked.items),
  };
}

/* ------------------------------------------------------------------ */
/*  The sample board (the page without JavaScript)                      */
/* ------------------------------------------------------------------ */
const plain = (v) => JSON.parse(JSON.stringify(v));
/**
 * The page's sample (what it shows without JavaScript): a 3 × 3 game played by the core itself — the grapes win on a
 * diagonal —, the empty squares' theme icons and one card asked in the page's language, its right answer marked.
 *   ticTacToe  the `ticTacToe` global ({ items }; anything else: no cards — the board alone)
 *   lang       "es" | anything else = "en"
 * → GVTicTacToe.sample's { ok, size, n, k, cells, line, winner, question, pieces, qlang } — or { ok: false } when the
 *   core could not be read (the template then says the sample is not available).
 */
export function tttSample(ticTacToe, lang = "en") {
  const T = tttCore();
  if (!T) return { ok: false };
  const L = lang === "es" ? "es" : "en";
  const items = isMap(ticTacToe) ? arr(ticTacToe.items) : [];
  return plain(T.sample(items, T.normalize({ qlang: L }), SAMPLE_CODE));
}

/**
 * The page's sample SHEET without JavaScript (the print stage, SPEC §G.4): the board & pieces page of a 3 × 3 set of
 * grapes and leaves on Letter paper, in the page's language, with the room of the Meetings & contact strip — the plan
 * the script draws its page from (GVTicTacToe.printPlan: the board's and the pieces' sizes in inches).
 *   ticTacToe  the `ticTacToe` global (its cards play no part on this page)
 *   lang       "es" | anything else = "en"
 * → { ok, lang, box (GVGames.sheetBox), strip (GVGames.infoBox), board (GVTicTacToe.boardPlan's), pieces, icons, k }
 *   — or { ok: false } when the core could not be read (the template then leaves the sample out).
 */
export function tttPrintSample(ticTacToe, lang = "en") {
  const T = tttCore();
  if (!T) return { ok: false };
  const L = lang === "es" ? "es" : "en";
  const items = isMap(ticTacToe) ? arr(ticTacToe.items) : [];
  const p = T.printPlan(items, T.normalize({ qlang: L, pwhat: "board", size: 3, pieces: "vine", paper: "letter", info: true }), { lang: L });
  if (!p || !p.board) return { ok: false };
  return plain({ ok: true, lang: L, box: p.box, strip: p.strip, board: p.board, pieces: p.pieces, icons: p.icons, k: p.board.k });
}

export default function (eleventyConfig) {
  // {% set sample = ticTacToe | tttSample(lang) %} — src/pages/games-tic-tac-toe.njk (the no-JS sample board)
  eleventyConfig.addFilter("tttSample", (ticTacToe, lang) => tttSample(ticTacToe, lang));
  // {% set sheet = ticTacToe | tttPrintSample(lang) %} — the same page's no-JS sample sheet (a board to print)
  eleventyConfig.addFilter("tttPrintSample", (ticTacToe, lang) => tttPrintSample(ticTacToe, lang));
}
