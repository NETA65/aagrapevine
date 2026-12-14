// The Prize Wheel (Committee › Games › Prize Wheel: /games/prize-wheel/, /es/games/prize-wheel/ — the page
// src/pages/games-prize-wheel.njk) at build time: its ready-made prizes, content/games/prize-wheel.csv, read and
// checked, and the page's no-JavaScript sample wheel. Auto-loaded by eleventy.config.js like every
// eleventy/filters/*.js: its default export registers the filter wheelSample. Owned by src/_data/prizeWheel.js (the
// `prizeWheel` global); the wheel itself is drawn by src/assets/js/prize-wheel-core.js (window.GVWheel, pure: the
// browser's wheel and this file's sample alike) and played by src/assets/js/prize-wheel.js (the Alpine page script).
// content/games/README.md ("Prize Wheel") is the owner's guide to the file; how-to/prize-wheel.md the page's.
//
//   checkWheelCsv(text, opts)  → { items, problems, rows } — every row checked and shaped. THE rules (below):
//                                tests/test_prize_wheel_csv.py is their Python twin (what the committee's Code check
//                                runs on the real file); the two must give the same lines and items. Pure.
//   loadWheel(opts)            → the `prizeWheel` global: { file, found, rows, items, problems, defaults }
//   logWheelProblems(problems) → the build log's "[prize-wheel] N problem(s) — left out:" lines
//   wheelRefusedIn(text)       → the refused words in a prize: booth.js refusedIn's, then WHEEL_REFUSED's
//   wheelSample(wheel, lang)   → the sample wheel the page shows and prints without JavaScript (below)
//
// The CSV: UTF-8 (a BOM is fine; a byte that is not UTF-8 is named), commas, RFC 4180 quotes (booth.js parseCsv, the
// reader Bingo and the booth use), the first row the header: column names in any order and capitalization, an
// unknown column ignored, a known one twice → the first one (named); the header needs id, en and es. A blank row and
// a row whose id starts with "#" (a draft, a note) are skipped. A row with any mistake is left out (every mistake of
// it listed); a row switched off (on = no) is checked like the others but not offered. Every cell is read as one
// line: Unicode NFC, every run of white space one space, nothing around it.
//   id       needed; a–z, 0–9 and dashes (no dash at either end or twice in a row), 48 at most; unique — the link
//            "Copy a link" makes names the prizes by it, so a prize keeps its id (a new id = a new prize)
//   on       yes / blank (yes) / no (yes, y, true, 1, si, sí · no, n, false, 0)
//   default  yes / blank (no) / no — yes: on a new wheel (the first 8 of them, in file order; then the others)
//   en, es   the prize's words on the wheel in each language: LABEL_MAX (28) characters at most (as a person counts
//            them: "ñ" is one); a blank language = not offered in that language; at least one of the two
//   notes    the committee's own; never shown, never checked
// Every prize says none of the refused words — booth.js refusedIn (PDF, donations, sales and urgency words …) and the
// wheel's own (WHEEL_REFUSED): nothing that costs the visitor money (a price, dollars, cash, "buy", "pay", a gift card,
// raffle tickets — AA's Seventh Tradition: nothing is sold at our table), no hugs (a high five, only with the
// person's OK, is the most), first names only (never a last or full name). Two rows that are on never have the same
// words in a language (capitals ignored: a wheel could show the same prize twice by mistake); the later one is named
// and left out.
// Problem lines are Bingo's: { where: "prize-wheel.csv row 4 (candy)", en, es } — every line in both languages.
//
// Items, in file order: { id, en, es, default } — a language the row is not offered in is "".

import fs from "node:fs";
import path from "node:path";
import { parseCsv, refusedIn } from "./booth.js";
import { gameCore } from "../game-cores.js";

/** Every column of content/games/prize-wheel.csv, in the shipped file's order (the order in a file is free). */
export const COLUMNS = ["id", "on", "default", "en", "es", "notes"];
/** The lengths: id, a prize's words (GVWheel.LABEL_MAX: what a segment can hold at 9 pt). */
export const LIMITS = Object.freeze({ id: 48, label: 28 });
const LANGS = ["en", "es"];
const NEEDED = ["id", "en", "es"];
const ID = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const W = "[\\p{L}\\p{N}_]";
// White space, spelled out (booth.js and bingo.js WS_CHARS): JavaScript's and Python's \s disagree on a few characters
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

/* ------------------------------------------------------------------ */
/*  Words a prize never says (besides booth.js refusedIn)               */
/* ------------------------------------------------------------------ */
const MONEY_WHY = {
  en: "a prize never costs the visitor anything: nothing is sold at our table (AA's Seventh Tradition)",
  es: "un premio nunca le cuesta nada a quien gira: en nuestra mesa no se vende nada (Séptima Tradición de AA)",
};
const HUG_WHY = {
  en: "no hugs: a high five, only with the person's OK, is the most",
  es: "sin abrazos: chocar los cinco, solo si la persona está de acuerdo, es lo más",
};
const NAMES_WHY = {
  en: "first names only, never a last name: anonymity",
  es: "solo nombres de pila, nunca un apellido: anonimato",
};
/** The wheel's own refused words: { re, en, es }; checked after refusedIn. */
export const WHEEL_REFUSED = [
  { re: new RegExp(`\\$|(?<!${W})(?:dollars?|d[oó]lar(?:es)?|cash|money|dinero|efectivo|cents?|centavos?|pay|paid|pays|pagar|pago|pagas?|pague|buy|buys|bought|purchase|compra|comprar|compras|price|prices|precios?|gift${WS}+cards?|tarjetas?${WS}+de${WS}+regalo|raffle${WS}+tickets?|tickets?|boletos?)(?!${W})`, "iu"), ...MONEY_WHY },
  { re: new RegExp(`(?<!${W})(?:hugs?|hugging|abrazos?|abrazar|abr[aá]zame|abr[aá]zal[oa])(?!${W})`, "iu"), ...HUG_WHY },
  { re: new RegExp(`(?<!${W})(?:(?:last|full|family)${WS}*names?|surnames?|apellidos?|nombres?${WS}+completos?)(?!${W})`, "iu"), ...NAMES_WHY },
];
/** Every refused word in a prize → [{ word (as written), en, es }]: booth.js refusedIn's, then the wheel's own. */
export function wheelRefusedIn(text) {
  const s = String(text ?? "");
  const out = refusedIn(s);
  for (const r of WHEEL_REFUSED) {
    const m = r.re.exec(s);
    if (m) out.push({ word: m[0], en: r.en, es: r.es });
  }
  return out;
}

/* ------------------------------------------------------------------ */
/*  Checking the CSV — tests/test_prize_wheel_csv.py is its twin        */
/* ------------------------------------------------------------------ */
/**
 * content/games/prize-wheel.csv (its text) → { items, problems, rows }: the ready-made prizes, in file order (shape:
 * the header comment), a problem line for each mistake — { where: "prize-wheel.csv row 4 (candy)", en, es } — and
 * the number of rows after the header. opts.file: the name the lines give the file ("prize-wheel.csv").
 */
export function checkWheelCsv(text, opts = {}) {
  const file = opts.file || "prize-wheel.csv";
  const items = [];
  const problems = [];
  const add = (where, en, es) => problems.push({ where, en, es });
  const raw = String(text ?? "");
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
    add(file, "the file is empty: the first row must be the header (id,on,default,en,es,notes)",
      "el archivo está vacío: la primera fila debe ser el encabezado (id,on,default,en,es,notes)");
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

  const seen = new Map();                                  // id → the row it was first used in
  const words = { en: new Map(), es: new Map() };          // a prize's words (lower case) → { row, id }
  for (let r = 1; r < rows.length; r++) {
    const cells = rows[r];
    const rowNo = r + 1;
    if (!cells.some((c) => oneLine(c))) continue;          // a blank row
    const get = (k) => (k in col ? cells[col[k]] ?? "" : "");
    const idRaw = oneLine(get("id"));
    if (idRaw.startsWith("#")) continue;                    // a draft or a note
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
    const yesNo = (k) => {
      const v = oneLine(get(k));
      const lc = v.toLowerCase();
      if (!v) return null;
      if (ON_YES.includes(lc)) return true;
      if (ON_NO.includes(lc)) return false;
      err(`${k} "${v}": write yes or no`, `${k} "${v}": escribe yes o no`);
      return null;
    };
    const on = yesNo("on") ?? true;
    const dflt = yesNo("default") ?? false;
    const L = { en: oneLine(get("en")), es: oneLine(get("es")) };
    const langs = LANGS.filter((l) => L[l]);
    if (!langs.length) {
      err("the row has no words in English or Spanish: fill in en, es or both", "la fila no tiene palabras en inglés ni en español: completa en, es o los dos");
    }
    for (const lang of langs) {
      const n = len(L[lang]);
      if (n > LIMITS.label) {
        err(`${lang}: ${n} characters (${LIMITS.label} at most: what a segment can hold) — shorten the ${LANG_NAME[lang].en} words`,
          `${lang}: ${n} caracteres (${LIMITS.label} como máximo: lo que cabe en un segmento); acorta las palabras en ${LANG_NAME[lang].es}`);
      }
      for (const hit of wheelRefusedIn(L[lang])) {
        err(`${lang}: “${hit.word}” is not used on the Prize Wheel — ${hit.en}`, `${lang}: “${hit.word}” no se usa en la Rueda de premios: ${hit.es}`);
      }
    }
    // two rows that are on with the same words in a language: the first one keeps them
    if (!errs.length && on) {
      for (const lang of langs) {
        const first = words[lang].get(L[lang].toLowerCase());
        if (first) {
          err(`${lang} is the same as in row ${first.row} (${first.id}): a wheel could show the same prize twice`,
            `${lang} es igual que en la fila ${first.row} (${first.id}): una rueda podría mostrar el mismo premio dos veces`);
        }
      }
      if (!errs.length) for (const lang of langs) words[lang].set(L[lang].toLowerCase(), { row: rowNo, id });
    }
    if (errs.length) {
      flush();
      continue;
    }
    if (!on) continue;
    items.push({ id, en: L.en, es: L.es, default: dflt });
  }
  return { items, problems, rows: rows.length - 1 };
}

/* ------------------------------------------------------------------ */
/*  The file and the log                                                */
/* ------------------------------------------------------------------ */
const ROOT = process.cwd();
const readText = (p) => {
  try {
    return fs.readFileSync(path.resolve(ROOT, p)).toString("utf8").replace(/^\ufeff/, "");
  } catch {
    return null;
  }
};

/** The `prizeWheel` global: { file, found, rows, items, problems, defaults (the ids marked default, file order) }.
 *  opts: { csv (the file's path; default content/games/prize-wheel.csv), csvText (its text instead) }. */
export function loadWheel(opts = {}) {
  const csvFile = opts.csv || "content/games/prize-wheel.csv";
  const file = path.basename(csvFile);
  const text = typeof opts.csvText === "string" ? opts.csvText : readText(csvFile);
  if (text === null) {
    return {
      file: csvFile, found: false, rows: 0, items: [], defaults: [],
      problems: [{ where: file, en: `${csvFile} was not found: the wheel has no ready-made prizes (the visitor types them)`, es: `no se encontró ${csvFile}: la rueda no tiene premios sugeridos (quien la usa los escribe)` }],
    };
  }
  const checked = checkWheelCsv(text, { file });
  return {
    file: csvFile, found: true, rows: checked.rows, items: checked.items, problems: checked.problems,
    defaults: checked.items.filter((it) => it.default).map((it) => it.id),
  };
}

export function logWheelProblems(problems) {
  const all = arr(problems);
  if (!all.length) return;
  const lines = all.slice(0, 40).map((p) => `${p.where}: ${p.en}`);
  if (all.length > 40) lines.push(`… and ${all.length - 40} more (python tests/test_prize_wheel_csv.py content/games/prize-wheel.csv lists them all)`);
  console.warn(`[prize-wheel] ${all.length} problem(s) — left out:\n  ${lines.join("\n  ")}`);
}

/* ------------------------------------------------------------------ */
/*  The sample wheel (the page without JavaScript)                      */
/* ------------------------------------------------------------------ */
/** The core (src/assets/js/prize-wheel-core.js's GVWheel), run once for the build after games-core.js. */
export function wheelCore() {
  return gameCore("src/assets/js/prize-wheel-core.js", "GVWheel");
}
// a value from the vm context as a plain object of this realm (the templates and the tests compare them)
const plain = (v) => JSON.parse(JSON.stringify(v));
// the sample's labels: never under 9 px on a screen where the sample wheel is drawn ~270 px wide (a phone), and 9 pt
// on paper (the wheel page's own floor, plan().pages[0].minFont) — the larger of the two. The core tries a label's
// sizes on a fixed grid (prize-wheel-core.js fitLabel, FIT_STEP), never one worked out from the floor: when every
// label fits at this floor or more — the ready-made ones do — the sample is node for node the sheet the browser
// prints for a first visit, whose floor is page.minFont (tests/test_r40_prize_wheel.py Built)
const SAMPLE_MIN_UNITS = 34;

/**
 * The page's sample wheel (what it shows and prints without JavaScript): the ready-made wheel of 8 prizes in the
 * page's language, drawn by the core as the browser draws it — the "Wheel" sheet (Letter, portrait, colour).
 *   wheel  the `prizeWheel` global ({ items }; anything else = no ready-made prizes: "Prize 1" … "Prize 8")
 *   lang   "es" | anything else = "en"
 *   opts   { words: { prize, title } — the sheet words of that language (src/_i18n/prize-wheel.json wheel.sheet.*) }
 * → { ok, settings, labels, title, plan, page (the wheel page of the plan), svg: { viewBox, nodes, title } } — ok:
 *   false when the core could not be read (the template then says the sample is not available).
 */
export function wheelSample(wheel, lang = "en", opts = {}) {
  const W = wheelCore();
  const L = lang === "es" ? "es" : "en";
  if (!W) return { ok: false };
  const presets = isMap(wheel) ? arr(wheel.items) : [];
  const words = isMap(opts) && isMap(opts.words) ? opts.words : {};
  const settings = plain(W.normalize({ lang: L, n: 8 }, { presets, lang: L }));
  const labels = plain(W.labels(settings, presets, words));
  const plan = plain(W.plan(settings, labels));
  const page = plan.pages[0];
  const lay = W.layout(settings, labels, { minFont: Math.max(page.minFont, SAMPLE_MIN_UNITS) });
  const title = W.titleText(settings, words);
  const svg = plain(W.svg(lay, { pointer: false, hub: "mark", cut: true, title }));
  return { ok: true, settings, labels, title, plan, page, svg };
}

export default function (eleventyConfig) {
  // {% set sample = prizeWheel | wheelSample(lang, { words: … }) %} — src/pages/games-prize-wheel.njk (the no-JS
  // sample wheel, which prints as it is)
  eleventyConfig.addFilter("wheelSample", (wheel, lang, opts) => wheelSample(wheel, lang, opts));
}
