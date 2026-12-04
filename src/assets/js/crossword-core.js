/* The Grapevine & La Viña Crossword's logic (Committee › Games → /games/crossword/, /es/games/crossword/: a crossword
   about Grapevine, La Viña, the books and our history that a GVR, an RLV or a group prints — or saves as a PDF — for a
   home group, a district, an assembly, a workshop or our table). The builder itself — the settings form, the live
   preview, printing — is src/assets/js/crossword.js (Alpine `crosswordBuilder`); the clues are
   content/games/crossword.csv (content/games/README.md, the owner's guide), read and checked at build by
   eleventy/filters/crossword.js (the `crossword` global, src/_data/crossword.js) and handed to the page
   (<script type="application/json" id="xw-data">). The build runs this very file in Node (eleventy/game-cores.js
   gameCore(), a vm context where games-core.js ran first) for the page's no-JavaScript sample sheet: the sheet the
   browser draws with the same settings and code, never a copy of its rules.
   Builds on window.GVGames (src/assets/js/games-core.js: the seeded chance, the game code, letters(), the paper, the
   link). Pure functions, no DOM, no fetch, no storage, no clock. A plain script (no imports; no optional chaining or
   ??: an older phone must run it): it defines window.GVCrossword (globalThis.GVCrossword in Node). Tested in Node by
   tests/test_r40_crossword.py.

   THE CLUES — crossword.items (eleventy/filters/crossword.js loadCrossword: checked, `on`): [{ id, theme, level (1
   easy … 3 hard), answer: { en, es }, clue: { en, es } }] — a language with no answer or no clue is "" (the row is not
   offered in it). The answer is a word or a short phrase as it is written ("La Viña", "Twelve Steps"); the grid gets
   its letters (GVGames.letters: "LAVIÑA" in a Spanish grid, "LAVINA" in an English one), 3 to LIMITS.letters (15).
   The visitor's own clues: the "Your own clues" box, one a line, "ANSWER | clue" (parseMine) — in the sheet's
   language, on every sheet first (each one swapped out only when it cannot join the grid, and then named).

   THE SETTINGS — GVCrossword.DEFAULTS; normalize(raw, base) makes anything safe (unknown keys dropped, a wrong value
   replaced by the base's, numbers rounded and clamped; it never throws, whatever is in storage or the address):
     lang (the SHEET's language, apart from the page's: en | es) · level (easy | medium | hard | custom: PRESETS) ·
     off (the themes switched off: a list) · count (Custom: words 5–30) · levels (Custom: [1, 2, 3], at least one) ·
     bank (Custom: the word bank) · lengths (Custom: "(8)" or "(4,2,3)" after each clue) · first (Custom: the first
     letter of every answer printed in its square) · reveal (Custom: that many more letters printed, 0–20, at random)
     · mine ("Your own clues": the typed lines, ≤ LIMITS.mine characters) · only (only my clues) · title ("" = the
     sheet words' title; ≤ 60) · intro (the instructions as typed, GVGames.introText — the sheet prints TWO lines of
     them at most: GVGamesUI.twoLines; "" = the sheet words' own) · name (a Name line) · info (the Meetings & contact
     strip, on at first) · infoAlways (round 44, never in a link: GVGames.infoAlways — the page's base
     says it; true keeps info on, the answer keys carry the strip too — crossword.js — and no sheet is ever without it:
     fit) · sheets (1–100) · same (every sheet sheet 1) · code (the game code: GVGames.cleanCode — ""
     until the page draws one) · key (end | none: answer key pages after the puzzles) · paper (letter | a4) · orient
     (portrait | landscape) · large (Large print: fewer words, bigger squares and clues).
   rules(s) → what the level means: { count, min, levels, bank, lengths, first, reveal, large } — the preset's (Easy 10
   words, at least 8, level 1, word bank, lengths · Medium 15, at least 12, levels 1–2, lengths · Hard 22, at least 16,
   every level, nothing more), Custom's from the settings; Large print takes fewer words: LARGE_COUNT (Easy 6,
   Medium 9, Hard 12: what fits on one page at 11 pt with the committee's clues), Custom LARGE_SHARE of its words (at
   least 5), and the least words LARGE_SHARE of the preset's.

   THE POOL — pool(items, s, words) → { words, mine, problems, need, ok }: what the sheets may use, in the sheet's
   language — the typed clues first (parseMine: { items, problems }), then, unless "only", the CSV's rows offered in
   that language, of a theme that is on and a level the rules allow. Each word: { id, mine, theme, level, answer,
   clue, letters, enumeration ("8", "4,2,3": enumOf) } — two with the same letters once (the first). ok: at least
   POOL_MIN words. themeCounts(items, s) → { <theme>: n } the words of each theme at these levels (the chips' counts).

   THE LAYOUT — a standard crossword, drawn from the pool with the sheet's own numbers (rng(subSeed(code, sheet,
   count)): the same code and settings give the same sheet on any device):
     · one connected grid; words cross only on the same letter; no two words side by side except where one crosses
       the other; the square before and the square after each word empty (no word runs into another);
     · ATTEMPTS tries, each in another order (the longest first, then the words shuffled with a growing jitter on
       their lengths) — each word put where it crosses the most and the grid grows the least (toward the sheet's
       shape: ASPECT), the ones that found no place tried again once others are in;
     · the pool's words in the sheet's own shuffled order, a word that a clue before it gives away — its answer said
       by that clue, as the checker's rule says it of a row's own clue: the answer itself, its plural or possessive
       ("Bob's" for BOB, "RLVs" for RLV) or its singular (formsOf) — or whose clue gives one before it away moved to
       the end (apart; a word the pool's clues say again and again, TOPIC — Grapevine, La Viña —, is the subject and
       gives nothing away; the typed clues are never moved): no clue of a sheet says another of its answers while the
       pool has others;
     · a chosen word that cannot join is swapped for the next word of the pool (spares) — the typed clues always
       first —, else the sheet has fewer words (wanted / placed; the builder says so, and names a typed one left out);
     · the best try: the most typed words, then the most words, then the most crossings, then the smallest grid
       closest to the sheet's shape (cost), then the earliest try — and the sheet takes the best try whose grid
       leaves the clues room on ONE page (the fit below): the best, else the next runner-up with as many words
       (ALTS of them), else the same search in a tighter grid (TIGHTER: its longest words swapped for shorter ones
       of the pool — a big grid leaves the clues no room in Large print), before any word is taken off. (A tighter
       grid of more than PROBE_OVER words, and each count tried when words must come off, takes PROBE_TRIES tries:
       a sheet of 30 words stays quick to make.)
   layout(cands, target, seed, box, tries) is that search (cands: { letters, mine }, the first `target` chosen, the
   rest spares; box: { maxRows, maxCols, aspect }; tries: ATTEMPTS when left out) → { rows, cols, words: [{ k, r, c,
   dir }], crossings, cost, must, attempt, alts (the runners-up, ranked) }.
   Numbering (number): every square that starts a word, in reading order (row by row, left to right): 1, 2, 3 …;
   across and down lists in that order. verify(puzzle) → the problems of a grid (none for a good one: every run of
   two or more letters, across and down, is a word of the lists, and the other way round; one connected grid).

   THE SHEET — sheet(items, s, index, words, opts) → { index, puzzle, code, lang, rows, cols, cells, across, down,
   bank, plan, want, placed, missing, over, cut, pool, mine, squeeze } (or { error: "short", have, need }): sheet
   `index` (from 0; sheet 0's numbers for every sheet when s.same); opts.squeeze (0 …): the fit with that many times
   SQUEEZE inches less room (crossword.js makes a sheet again so when the page measured it sticking out at the
   smallest sizes) —
     cells    every letter square: { r, c, ch (its letter), n (its number or 0), show (printed on the puzzle: the
              first letter, a revealed one) }
     across, down   [{ n, answer, clue, enumeration, letters, r, c, len, mine }]
     bank     the answers as written, upper case, in alphabetical order (Ñ after N) — when the rules show a bank
     plan     the one-page fit (fit below): the sheet's sizes
     want / placed  the words asked for and the words in the grid; missing: the typed answers that could not cross
              the others; over: the typed answers a sheet of typed words only had no room for (more typed clues than
              the level's words: each sheet takes its own, in its own order); cut: words taken off so everything fits on ONE page
              at MIN_PT or more (the builder says so; missing and over are then empty); mine: the typed clues read.
   fit(puzzle, s, words, squeeze) → { mode ("below": the clues under the grid, in 2 or 3 columns | "beside": the clues
   right of it, in 1 or 2), cols, cell (inches), cluePt, numPt, letterPt, titlePt, subPt, box (GVGames.sheetBox), body
   (the room under the head, inches), room (what the parts are fitted into: the body less SLACK and the squeeze),
   strip (Meetings & contact, below: { place, box, v, h } or null), heights: { head, name, foot, strip (what one across
   the page takes), grid, bank, clues, left (the grid and its bank) }, ok } — every candidate (mode × columns × the
   strip's place and size × clue size in 0.5 pt steps) with the biggest squares it leaves room for; the best by
   squares and clue size against their good sizes (over those a little still counts: OVER); never a clue under the
   floor (MIN_PT, LARGE.pt.min in Large print) nor a square under the smallest (CELL.min). The heights are estimates
   made the way areas/crossword.css draws the sheet (Inter's letter widths, a little wider: the guess stays on the safe
   side; the clues' columns balanced as a browser balances them: columnsHeight — the page then measures and only ever
   makes things smaller, crossword.js settle). ok false: it cannot fit; sheet() then tries a tighter grid (TIGHTER), then takes words off (cut: one, two,
   three fewer — CUT_WALK —, else the most that fit) and lays the grid out again, down to POOL_MIN words.
   MEETINGS & CONTACT (s.info) — the strip of every game's sheet (GVGames.infoBox: a fixed box for its width; the words:
   GVGamesUI.contactStrip), once on each puzzle — and, while the owner requires it on every printed page (s.infoAlways),
   on its answer key too, in the very place the puzzle has it (crossword.js; round 43: never on a key). Its place is the
   one that leaves the squares and the clues biggest (plan.strip.place; areas/crossword.css draws each):
     full     across the page, over the small print — the one taken when no other place is better by more than STRIP
     corner   where the grid's place has no squares: beside a grid narrower than the page, with the empty squares of its
              corner on that side (v: top | bottom, h: left | right) — the newspaper's way, and mostly it costs nothing
              at all; not on a sheet made again with less room (squeeze: smaller squares could come under it)
     left     under the grid and its bank, beside the clues
     right    under the clues, beside the grid
     flow     after the last clue, at the end of the clues' last column
   each in the normal box or, when that is worth it, the compact one (box.compact); from STRIP.min wide (Large print
   minLarge). Words are taken off for it only when a sheet is full with it everywhere (Custom with many words, many long
   clues of your own: the builder's note then offers to switch it off — never while s.infoAlways) — the ready-made
   difficulties never lose one. A page with no room for it even then (ok false: the smallest sizes) has it all the same
   while s.infoAlways — the compact one across the page —, else none (the builder says so: note_info).
   introOf(s, words, bank) → a puzzle's line under its title: the typed instructions (two lines planned at most), else
   the sheet words' intro (with a word bank: intro_bank).
   sheets(items, s, words) → { list (s.sheets puzzles), keys (the answer keys: one a distinct puzzle, [] when key is
   "none"), pages } — pages = the puzzles + the keys, what goes on paper.

   THE LINK — encode(s) → "#lang=en&level=easy&code=K7Q2&…": the language, the level and the code always, then only
   what differs from DEFAULTS (GVGames.encodeHash). decode(hash) → the crossword's keys of a link, as written (an
   unknown key is dropped). fromHash(hash, base) → normalize(decode(hash), base) — a link is a whole setup, applied on
   the defaults —, or null when the address holds none of its keys (#main). decode(encode(s)) gives normalize(s) back.

   THE REST — enumOf(answer, lang) → "8", "4,2,3" ("Twelve-Step": "6-4"): each word's letters, as the grid counts them;
   parseMine(text, lang) → { items, problems: [{ line, why }] } (why: "pipe" — no "|" —, "answer" — fewer than 3 or
   more than 15 letters —, "clue" — none or too long —, "twice" — an answer already above —, "many" — over
   LIMITS.mineLines lines: the rest left out); wordsFor(lang, words) → the sheet words with every field there
   (WORDS[lang] under the page's); cmpLetters(a, b) the bank's order; formsOf(letters) → the ways a clue may write an
   answer (it, its plural or possessive, its singular: apart above, and the checker's own-answer rule). */
(function (root) {
  "use strict";

  var G = root.GVGames;
  var VERSION = "1.1.0";
  var LANGS = ["en", "es"];
  var LEVELS = ["easy", "medium", "hard", "custom"];
  // the themes in the builder's order (the CSV's `theme`); a new one the CSV adds works here as it is (its name:
  // src/_i18n/crossword.json crossword.theme.<theme>)
  var THEMES = ["grapevine", "lavina", "books", "history", "service", "steps", "traditions", "concepts", "fun"];
  var THEME_ID = /^[a-z][a-z0-9-]{0,31}$/;
  // what each level means (Custom: the settings')
  var PRESETS = {
    easy: { count: 10, min: 8, levels: [1], bank: true, lengths: true, first: false, reveal: 0 },
    medium: { count: 15, min: 12, levels: [1, 2], bank: false, lengths: true, first: false, reveal: 0 },
    hard: { count: 22, min: 16, levels: [1, 2, 3], bank: false, lengths: false, first: false, reveal: 0 },
  };
  // every number and length of the settings and the clues
  var LIMITS = { count: [5, 30], sheets: [1, 100], reveal: [0, 20], letters: [3, 15], title: 60, mine: 4000,
                 mineLines: 60, answer: 40, clue: 160, off: 50 };
  // Large print: the presets' words (LARGE_COUNT: what fits on one page at 11 pt with the committee's clues — about
  // 60 %, Hard a little less: its long answers and clues need the room), Custom's this share of its words (at least
  // LARGE_MIN); the least words, this share of the preset's
  var LARGE_SHARE = 0.6, LARGE_MIN = 5, LARGE_COUNT = { easy: 6, medium: 9, hard: 12 };
  // a word some clues of the pool say (GRAPEVINE, LA VIÑA, BILL: the puzzles' subject) gives nothing away: at least
  // this share of the pool's clues, and TOPIC.min of them, say it (apart: the clues that give each other away)
  var TOPIC = { share: 0.05, min: 3 };
  // the grid's room, smaller, for the searches that follow when the best grid leaves the clues no room on the page:
  // the same number of words in a tighter grid (the longest ones swapped for shorter ones of the pool) before any word
  // is taken off
  var TIGHTER = [0.8, 0.65];
  // a sheet that must lose words first tries one, two, then this many fewer (each in the tighter grids too)
  var CUT_WALK = 3;
  // a puzzle needs at least this many words (the pool; the fit takes words off down to it)
  var POOL_MIN = 3;
  // the layout: tries per sheet; the grid's longest side in squares; the grid's shape (columns ÷ rows) on each page
  var ATTEMPTS = 24, MAX_SIDE = 25;
  // the tries of each layout in the search for the most words that fit (a sheet that must lose words: each count
  // tried is a whole layout — a third of the tries keeps a 30-word sheet quick to make)
  var PROBE_TRIES = 8, PROBE_OVER = 26;
  // the runners-up a sheet may fall back on when the best try's grid leaves the clues no room on the page
  var ALTS = 8;
  var ASPECT = { portrait: 1.2, landscape: 0.95 };
  // the sheet's sizes: a square (inches) and the clues (pt) — the smallest, a good one, the biggest; Large print's
  var CELL = { min: 0.28, good: 0.42, max: 0.5 };
  var PT = { min: G.MIN_PT, good: 10, max: 11 };
  var LARGE = { cell: { min: 0.42, good: 0.55, max: 0.68 }, pt: { min: 11, good: 13, max: 15 } };
  // the head's title and its line under it (pt) and their line heights, as areas/crossword.css draws them
  var TITLE_PT = 20, SUB_PT = 10, TITLE_PT_LARGE = 24, SUB_PT_LARGE = 12, TITLE_LH = 1.1, SUB_LH = 1.3;
  // a square's number and its answer letter: a share of the square (pt), between the floor and a top size
  var NUM_SHARE = 0.26, NUM_MAX = 10, NUM_MIN_LARGE = 9, LETTER_SHARE = 0.56;
  // the page's parts (inches; areas/games.css and areas/crossword.css): the margin (every game's), the logo, the head's line, the
  // Name line, the body's top, the footer's line, the gap after the grid, the column gap, the clues' line height
  var MARGIN = G.MARGIN, GRID_MARGIN = 0.5, LOGO = 0.44, HEAD_PAD = 0.07 + 2.25 / 72, NAME_H = 0.1 + 0.26, BODY_TOP = 0.12;
  var FOOT_PT = 7.5, FOOT_TOP = 0.1 + 0.04 + 0.5 / 72, FOOT_GAP = 1 / 72, GAP = 0.18, COL_GAP = 0.25, LH = 1.25, ITEM_GAP = 2.5 / 72;
  // the word bank's box: its padding and border (both sides), and the dot after each word with its margins (ems)
  var BANK_PAD = 0.16 + 1.5 / 72, BANK_DOT = 0.42 + 0.32;
  // the room the fit holds back from the body's height (inches): the page measures what the estimate can only guess
  // (a browser's rounding, a font's line box) — a little room spare, never a square or a clue made smaller for it;
  // and a sheet that still sticks out at the smallest sizes on some device is made again with SQUEEZE less room
  // (sheet's opts.squeeze: crossword.js)
  var SLACK = 0.04, SQUEEZE = 0.15;
  // a clue's words (weight 400) beside the table's (600): this much of their width — measured in Chrome over all the
  // committee's clues: the estimate stays 1.4 to 5 % wider than they are drawn
  var CLUE_EM = 0.96;
  // a clue column beside the grid: at least this wide (inches), its clues' lines at least this many ems (a few words)
  var COL_MIN = 1.1, COL_EMS = 8.5;
  // what a square or a clue is bigger than its good size counts for, in the fit's score: this share of what it counts up
  // to there — too little to take half a point from clues under their good size, enough that a strip's place is not
  // paid with it (Easy, whose sizes are over the good ones, lost a fifth of them to a strip across the page while there
  // was room for it under the clues)
  var OVER = 0.2;
  // the fit's search: the steps of its squares (inches; each is then found between two of them: finer)
  var CELL_STEP = 0.005;
  // the Meetings & contact strip: its least width (inches; Large print's: it says the meeting place in both languages
  // from there on); what a place other than across the page, a narrow box (the QR code under the words) and the compact
  // one (shorter words, in Spanish mostly) must win to be taken, in the fit's score (where half a point of the clues is
  // 0.05). In a corner of the grid's place: the room between it and the squares, and its width at most (inches)
  var STRIP = { min: 1.7, minLarge: 1.85, other: 0.01, narrow: 0.02, compact: 0.12 }, CORNER = { gap: 0.1, max: 4 };

  /* The words a sheet itself prints, in both languages (a sheet's language is chosen apart from the page's). The
     page passes its own — src/_i18n/crossword.json crossword.sheet.* and games.json games.sheet.* — to sheet() /
     sheets(); these are the same words, for Node, the tests and anything the page leaves out. */
  var WORDS = {
    en: {
      title: "Grapevine & La Viña Crossword",
      intro: "Write the answer to each clue in the squares, one letter a square.",
      intro_bank: "Write the answer to each clue in the squares, one letter a square. Every answer is in the word bank.",
      across: "Across", down: "Down", bank: "Word bank", name: "Name",
      puzzle_of: "Puzzle {n} of {total} · Code {code}", answers_for: "Answers · Puzzle {n} · Code {code}",
      answer_key: "Answer key", copy: "",
    },
    es: {
      title: "Crucigrama de La Viña y Grapevine",
      intro: "Escribe la respuesta de cada pista en las casillas, una letra por casilla.",
      intro_bank: "Escribe la respuesta de cada pista en las casillas, una letra por casilla. Todas las respuestas están en el banco de palabras.",
      across: "Horizontales", down: "Verticales", bank: "Banco de palabras", name: "Nombre",
      puzzle_of: "Juego {n} de {total} · Código {code}", answers_for: "Respuestas · Juego {n} · Código {code}",
      answer_key: "Respuestas", copy: "",
    },
  };

  var DEF = {
    lang: "en", level: "easy", off: [], count: 12, levels: [1, 2], bank: false, lengths: true, first: false, reveal: 0,
    mine: "", only: false, title: "", intro: "", name: true, info: true, infoAlways: false, sheets: 1, same: false, code: "", key: "end",
    paper: "letter", orient: "portrait", large: false,
  };
  // the link's keys: every setting but infoAlways (the page's own: GVGames.infoAlways)
  var KEYS = Object.keys(DEF).filter(function (k) { return k !== "infoAlways"; });

  /* ------------------------------------------------------------------ values */
  function isMap(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function has(o, k) { return !!o && Object.prototype.hasOwnProperty.call(o, k); }
  function str(v) { return G.str(v); }
  function copy(v) { return JSON.parse(JSON.stringify(v)); }
  function clamp(n, lo, hi) { return G.clamp(n, lo, hi); }
  function r3(n) { return Math.round(n * 1000) / 1000; }
  function half(n) { return Math.floor(n * 2) / 2; }
  function trim(s) { return str(s).replace(/^\s+|\s+$/g, ""); }

  /* ------------------------------------------------------------------ the settings */
  // the levels: a list of 1, 2 and 3 (numbers, or their digits from a link) — none of them: dflt
  function levelsOf(v, dflt) {
    var src = Array.isArray(v) ? v : v === undefined || v === null || v === "" ? [] : [v];
    var out = [];
    src.forEach(function (x) {
      var n = typeof x === "number" ? x : typeof x === "string" && /^\s*[123]\s*$/.test(x) ? Number(trim(x)) : NaN;
      if ((n === 1 || n === 2 || n === 3) && out.indexOf(n) < 0) out.push(n);
    });
    out.sort();
    return out.length ? out : dflt.slice();
  }
  function themesOf(v) {
    var out = [];
    (Array.isArray(v) ? v : str(v) ? [str(v)] : []).forEach(function (x) {
      var t = trim(str(x)).toLowerCase();
      if (THEME_ID.test(t) && out.indexOf(t) < 0 && out.length < LIMITS.off) out.push(t);
    });
    return out;
  }
  /** Anything (storage, a link, a test) → settings safe to use (see the top). */
  function normalize(raw, base) {
    var r = isMap(raw) ? raw : {};
    var b = isMap(base) && base !== raw ? normalize(base, null) : copy(DEF);
    var s = {};
    s.lang = G.oneOf(r.lang, LANGS, b.lang);
    s.level = G.oneOf(r.level, LEVELS, b.level);
    s.off = has(r, "off") ? themesOf(r.off) : b.off.slice();
    s.count = G.int(r.count, LIMITS.count[0], LIMITS.count[1], b.count);
    s.levels = has(r, "levels") ? levelsOf(r.levels, b.levels) : b.levels.slice();
    s.bank = G.bool(r.bank, b.bank);
    s.lengths = G.bool(r.lengths, b.lengths);
    s.first = G.bool(r.first, b.first);
    s.reveal = G.int(r.reveal, LIMITS.reveal[0], LIMITS.reveal[1], b.reveal);
    s.mine = has(r, "mine") && typeof r.mine === "string" ? G.text(r.mine, LIMITS.mine, true) : b.mine;
    s.only = G.bool(r.only, b.only);
    s.title = has(r, "title") && typeof r.title === "string" ? G.text(r.title, LIMITS.title) : b.title;
    // (a link's value with a "," as it is comes decoded as a list)
    s.intro = has(r, "intro") ? G.introText(Array.isArray(r.intro) ? r.intro.join(",") : r.intro) : b.intro;
    s.name = G.bool(r.name, b.name);
    s.info = G.bool(r.info, b.info);
    // (the owner's rule, from the page — never from a link: GVGames.infoAlways)
    s.infoAlways = G.infoAlways(r, base);
    if (s.infoAlways) s.info = true;
    s.sheets = G.int(r.sheets, LIMITS.sheets[0], LIMITS.sheets[1], b.sheets);
    s.same = G.bool(r.same, b.same);
    s.code = has(r, "code") ? (G.cleanCode(str(r.code)) || b.code) : b.code;
    s.key = G.oneOf(r.key, ["end", "none"], b.key);
    s.paper = G.oneOf(r.paper, ["letter", "a4"], b.paper);
    s.orient = G.oneOf(r.orient, G.ORIENTS, b.orient);
    s.large = G.bool(r.large, b.large);
    return s;
  }
  /** What the level means for these settings (see the top). */
  function rules(s) {
    var n = normalize(s);
    var p = n.level === "custom"
      ? { count: n.count, min: n.count, levels: n.levels.slice(), bank: n.bank, lengths: n.lengths, first: n.first, reveal: n.reveal }
      : copy(PRESETS[n.level]);
    p.large = n.large;
    if (n.large) {
      p.count = n.level === "custom" ? Math.max(LARGE_MIN, Math.round(p.count * LARGE_SHARE)) : LARGE_COUNT[n.level];
      p.min = Math.min(p.count, Math.max(LARGE_MIN, Math.round(p.min * LARGE_SHARE)));
    }
    return p;
  }

  /* ------------------------------------------------------------------ the link */
  /** The settings as an address #hash: lang, level and code always, the rest only when not the default. */
  function encode(s) {
    var n = normalize(s), o = { lang: n.lang, level: n.level, code: n.code };
    KEYS.forEach(function (k) {
      if (k === "lang" || k === "level" || k === "code") return;
      if (JSON.stringify(n[k]) !== JSON.stringify(DEF[k])) o[k] = n[k];
    });
    if (!o.code) delete o.code;
    return G.encodeHash(o);
  }
  /** The crossword's keys of a link, as written (GVGames.decodeHash: strict, never throws). */
  function decode(hash) {
    var d = G.decodeHash(hash), out = {};
    KEYS.forEach(function (k) { if (has(d, k)) out[k] = d[k]; });
    return out;
  }
  /** A link's whole setup (on the defaults and base), or null when the address holds none of its keys. */
  function fromHash(hash, base) {
    var d = decode(hash);
    if (!Object.keys(d).length) return null;
    if (has(d, "levels")) d.levels = G.list(d.levels);
    if (has(d, "off")) d.off = G.list(d.off);
    return normalize(d, base);
  }

  /* ------------------------------------------------------------------ words */
  /** "8", "4,2,3" ("Twelve-Step": "6-4"): each word's letters as the grid counts them. */
  function enumOf(answer, lang) {
    var out = [];
    str(answer).split(/\s+/).forEach(function (w) {
      var parts = [];
      w.split(/[-‐‑–]+/).forEach(function (p) {
        var n = G.letters(p, lang).length;
        if (n) parts.push(n);
      });
      if (parts.length) out.push(parts.join("-"));
    });
    return out.join(",");
  }
  // the bank's order: A–Z, Ñ right after N
  function sortKey(s) { return s.replace(/Ñ/g, "N\u007f"); }
  function cmpLetters(a, b) {
    var x = sortKey(str(a)), y = sortKey(str(b));
    return x < y ? -1 : x > y ? 1 : 0;
  }
  /** The visitor's own clues, one a line "ANSWER | clue" → { items, problems } (see the top). */
  function parseMine(text, lang) {
    var L = lang === "es" ? "es" : "en";
    var items = [], problems = [], seen = {};
    var lines = str(text).replace(/\r\n?/g, "\n").split("\n");
    var count = 0;
    for (var i = 0; i < lines.length; i++) {
      var line = trim(lines[i]);
      if (!line || line.charAt(0) === "#") continue;
      count++;
      if (count > LIMITS.mineLines) { problems.push({ line: i + 1, why: "many" }); break; }
      var at = line.indexOf("|");
      if (at < 0) at = line.indexOf("\t");
      if (at < 0) { problems.push({ line: i + 1, why: "pipe" }); continue; }
      var answer = trim(line.slice(0, at)).replace(/\s+/g, " ");
      var clue = trim(line.slice(at + 1)).replace(/\s+/g, " ");
      var letters = G.letters(answer, L);
      if (letters.length < LIMITS.letters[0] || letters.length > LIMITS.letters[1] || answer.length > LIMITS.answer) {
        problems.push({ line: i + 1, why: "answer" });
        continue;
      }
      if (!clue || clue.length > LIMITS.clue) { problems.push({ line: i + 1, why: "clue" }); continue; }
      if (has(seen, letters)) { problems.push({ line: i + 1, why: "twice" }); continue; }
      seen[letters] = 1;
      items.push({ id: "mine-" + (items.length + 1), mine: true, theme: "", level: 0, answer: answer, clue: clue, letters: letters, enumeration: enumOf(answer, L) });
    }
    return { items: items, problems: problems };
  }
  /** The sheet words in a language, every field there: the page's (words) over WORDS[lang]. */
  function wordsFor(lang, words) {
    var L = lang === "es" ? "es" : "en";
    var out = copy(WORDS[L]);
    if (isMap(words)) Object.keys(out).forEach(function (k) { if (typeof words[k] === "string" && words[k]) out[k] = words[k]; });
    return out;
  }

  /* ------------------------------------------------------------------ the pool */
  function offeredIn(it, L) {
    return isMap(it) && isMap(it.answer) && isMap(it.clue) && !!trim(it.answer[L]) && !!trim(it.clue[L]);
  }
  function wordOf(it, L) {
    var answer = trim(it.answer[L]);
    return { id: str(it.id), mine: false, theme: str(it.theme), level: G.int(it.level, 1, 3, 1), answer: answer,
             clue: trim(it.clue[L]), letters: G.letters(answer, L), enumeration: enumOf(answer, L) };
  }
  function fitsGrid(w) { return w.letters.length >= LIMITS.letters[0] && w.letters.length <= LIMITS.letters[1]; }
  /** The words the sheets may use (see the top). */
  function pool(items, s) {
    var n = normalize(s), R = rules(n), L = n.lang;
    var m = parseMine(n.mine, L);
    var words = [], seen = {};
    m.items.forEach(function (w) { seen[w.letters] = 1; words.push(w); });
    if (!n.only) {
      (Array.isArray(items) ? items : []).forEach(function (it) {
        if (!offeredIn(it, L)) return;
        if (n.off.indexOf(str(it.theme)) >= 0) return;
        var w = wordOf(it, L);
        if (R.levels.indexOf(w.level) < 0 || !fitsGrid(w) || has(seen, w.letters)) return;
        seen[w.letters] = 1;
        words.push(w);
      });
    }
    return { words: words, mine: m.items.length, problems: m.problems, need: R.count, ok: words.length >= POOL_MIN };
  }
  /** { <theme>: n } — the words of each theme in the sheet's language at these levels, the switches aside. */
  function themeCounts(items, s) {
    var n = normalize(s), R = rules(n), out = {};
    (Array.isArray(items) ? items : []).forEach(function (it) {
      if (!offeredIn(it, n.lang)) return;
      var w = wordOf(it, n.lang);
      if (R.levels.indexOf(w.level) < 0 || !fitsGrid(w)) return;
      out[w.theme] = (out[w.theme] || 0) + 1;
    });
    return out;
  }

  // what a clue says, as the grid would spell it: { 1: the letters of each of its words, 2 … 4: of each run of that
  // many words in a row } (the words split as eleventy/filters/crossword.js givesAway splits them: the checker's rule,
  // a clue never says its own answer, here between the clues of one sheet)
  var CLUE_SPLIT = /[\s\/,;:.!?¿¡()«»"“”]+/;
  function saidIn(clue, L) {
    var ws = [], out = { 1: {}, 2: {}, 3: {}, 4: {} };
    str(clue).split(CLUE_SPLIT).forEach(function (x) { var t = G.letters(x, L); if (t) ws.push(t); });
    for (var i = 0; i < ws.length; i++) {
      var run = "";
      for (var k = 1; k <= 4 && i + k <= ws.length; k++) { run += ws[i + k - 1]; out[k][run] = 1; }
    }
    return out;
  }
  /** The ways a clue may write an answer (its grid letters): the letters themselves, their plural or possessive (an
   *  apostrophe is no letter: "Bob's" is BOBS; + S, + ES, Y → IES, Spanish Z → CES) and, for an answer of 4 letters or
   *  more, its singular (− S, − ES, IES → Y, CES → Z), never under 3 letters. The checker's rule too
   *  (eleventy/filters/crossword.js givesAway: a clue never says its own answer). */
  function formsOf(letters) {
    var t = str(letters), out = [t], n = t.length;
    var add = function (f) { if (f.length >= LIMITS.letters[0] && out.indexOf(f) < 0) out.push(f); };
    if (!n) return out;
    add(t + "S");
    add(t + "ES");
    if (/Y$/.test(t)) add(t.slice(0, -1) + "IES");
    if (/Z$/.test(t)) add(t.slice(0, -1) + "CES");
    if (n >= 4) {
      if (/IES$/.test(t)) add(t.slice(0, -3) + "Y");
      if (/CES$/.test(t)) add(t.slice(0, -3) + "Z");
      if (/ES$/.test(t)) add(t.slice(0, -2));
      if (/S$/.test(t)) add(t.slice(0, -1));
    }
    return out;
  }
  // a clue (what it says: saidIn) that says an answer — its forms (formsOf), the answer's words n: a form as one word,
  // or as n words in a row
  function says(said, forms, n) {
    for (var i = 0; i < forms.length; i++) {
      if (has(said[1], forms[i]) || (n > 1 && n <= 4 && has(said[n], forms[i]))) return true;
    }
    return false;
  }
  /** The candidates in this order (the typed ones, then the pool's), with each pool word whose answer a clue before it
   *  says — or whose clue says the answer of a word before it — moved to the end, in its order (a last resort when
   *  the pool has no others): no clue gives another word of the sheet away. A word the pool's clues say again and
   *  again (TOPIC: Grapevine, La Viña …) is the puzzles' subject and gives nothing away; the typed clues stay first. */
  function apart(words, L) {
    var said = words.map(function (w) { return saidIn(w.clue, L); });
    var forms = words.map(function (w) { return formsOf(w.letters); });
    var nw = words.map(function (w) { return trim(w.answer).split(/\s+/).length; });
    var topic = words.map(function (w, i) {
      var n = 0;
      for (var j = 0; j < words.length; j++) if (j !== i && says(said[j], forms[i], nw[i])) n++;
      return n >= TOPIC.min && n >= words.length * TOPIC.share;
    });
    var keptSaid = [], keptWords = [], out = [], late = [];
    for (var i = 0; i < words.length; i++) {
      var w = words[i], clash = false;
      if (!w.mine) {
        for (var a = 0; a < keptSaid.length && !clash; a++) if (!topic[i] && says(keptSaid[a], forms[i], nw[i])) clash = true;
        for (var b = 0; b < keptWords.length && !clash; b++) if (says(said[i], forms[keptWords[b]], nw[keptWords[b]])) clash = true;
      }
      if (clash) { late.push(w); continue; }
      out.push(w);
      keptSaid.push(said[i]);
      if (!topic[i]) keptWords.push(i);
    }
    return out.concat(late);
  }

  /* ------------------------------------------------------------------ the layout */
  // a square's key in the grid's map: rows and columns from −2048 to 2047
  function key(r, c) { return (r + 2048) * 4096 + (c + 2048); }
  // (the maps have no prototype: a square is looked up directly, the layout's busiest step)
  function Grid() {
    this.cells = Object.create(null);   // key → { ch, a (an across word is on it), d (a down word) }
    this.at = Object.create(null);      // letter → [[r, c], …]
    this.n = 0;
    this.r0 = 0; this.r1 = -1; this.c0 = 0; this.c1 = -1;
  }
  Grid.prototype.get = function (r, c) { return this.cells[key(r, c)] || null; };
  /** -1: the word may not go there; else the squares it shares with words already in (crossings). */
  Grid.prototype.fits = function (w, r, c, dir, box) {
    var dr = dir ? 1 : 0, dc = dir ? 0 : 1, len = w.length;
    if (this.get(r - dr, c - dc) || this.get(r + len * dr, c + len * dc)) return -1;
    var rr0 = Math.min(this.r0, r), rr1 = Math.max(this.r1, r + (len - 1) * dr);
    var cc0 = Math.min(this.c0, c), cc1 = Math.max(this.c1, c + (len - 1) * dc);
    if (this.n && (rr1 - rr0 + 1 > box.maxRows || cc1 - cc0 + 1 > box.maxCols)) return -1;
    var cross = 0, fresh = 0;
    for (var i = 0; i < len; i++) {
      var rr = r + i * dr, cc = c + i * dc, cell = this.get(rr, cc);
      if (cell) {
        if (cell.ch !== w.charAt(i) || (dir ? cell.d : cell.a)) return -1;
        cross++;
      } else {
        fresh++;
        if (this.get(rr - dc, cc - dr) || this.get(rr + dc, cc + dr)) return -1;
      }
    }
    return fresh ? cross : -1;
  };
  Grid.prototype.put = function (w, r, c, dir) {
    var dr = dir ? 1 : 0, dc = dir ? 0 : 1;
    for (var i = 0; i < w.length; i++) {
      var rr = r + i * dr, cc = c + i * dc, k = key(rr, cc);
      if (!this.cells[k]) {
        this.cells[k] = { ch: w.charAt(i), a: false, d: false };
        (this.at[w.charAt(i)] = this.at[w.charAt(i)] || []).push([rr, cc]);
      }
      if (dir) this.cells[k].d = true; else this.cells[k].a = true;
    }
    if (!this.n) { this.r0 = r; this.c0 = c; this.r1 = r; this.c1 = c; }
    this.r0 = Math.min(this.r0, r); this.c0 = Math.min(this.c0, c);
    this.r1 = Math.max(this.r1, r + (w.length - 1) * dr); this.c1 = Math.max(this.c1, c + (w.length - 1) * dc);
    this.n++;
  };
  // how far a grid of w × h squares is from the sheet's shape: 0 when it is that shape (no log: the same number in
  // every browser)
  function shapeOff(w, h, aspect) {
    var a = w / h;
    return a > aspect ? a / aspect - 1 : aspect / a - 1;
  }
  /** The best place for word w (its letters) in the grid: { r, c, dir, cross } or null. */
  function bestPlace(g, w, box, rand) {
    var best = null, seen = Object.create(null);
    for (var i = 0; i < w.length; i++) {
      var list = g.at[w.charAt(i)] || [];
      for (var j = 0; j < list.length; j++) {
        var cell = g.get(list[j][0], list[j][1]);
        for (var dir = 0; dir < 2; dir++) {
          if (dir ? cell.d : cell.a) continue;
          var r = list[j][0] - (dir ? i : 0), c = list[j][1] - (dir ? 0 : i);
          var k = key(r, c) * 2 + dir;
          if (seen[k]) continue;
          seen[k] = 1;
          var cross = g.fits(w, r, c, dir, box);
          if (cross < 1) continue;
          var rr0 = Math.min(g.r0, r), rr1 = Math.max(g.r1, r + (dir ? w.length - 1 : 0));
          var cc0 = Math.min(g.c0, c), cc1 = Math.max(g.c1, c + (dir ? 0 : w.length - 1));
          var bw = cc1 - cc0 + 1, bh = rr1 - rr0 + 1;
          var grow = bw * bh - (g.c1 - g.c0 + 1) * (g.r1 - g.r0 + 1);
          var score = cross * 3 - grow / w.length * 0.6 - shapeOff(bw, bh, box.aspect) * 2 + rand() * 0.8;
          if (!best || score > best.score) best = { r: r, c: c, dir: dir, cross: cross, score: score };
        }
      }
    }
    return best;
  }
  /** One try: the words in this order (the first across in the middle), the others where they fit best, again for
   *  those that found no place while others went in, then the spares for the missing ones. */
  function oneTry(cands, order, spares, target, box, rand) {
    var g = new Grid(), placed = [], cross = 0, pending = [];
    var first = order[0];
    g.put(cands[first].letters, 0, 0, 0);
    placed.push({ k: first, r: 0, c: 0, dir: 0 });
    pending = order.slice(1);
    for (var pass = 0; pass < 3 && pending.length; pass++) {
      var left = [];
      for (var i = 0; i < pending.length; i++) {
        var k = pending[i], p = bestPlace(g, cands[k].letters, box, rand);
        if (!p) { left.push(k); continue; }
        g.put(cands[k].letters, p.r, p.c, p.dir);
        placed.push({ k: k, r: p.r, c: p.c, dir: p.dir });
        cross += p.cross;
      }
      if (left.length === pending.length) break;
      pending = left;
    }
    for (var j = 0; j < spares.length && placed.length < target; j++) {
      var sk = spares[j], sp = bestPlace(g, cands[sk].letters, box, rand);
      if (!sp) continue;
      g.put(cands[sk].letters, sp.r, sp.c, sp.dir);
      placed.push({ k: sk, r: sp.r, c: sp.c, dir: sp.dir });
      cross += sp.cross;
    }
    var w = g.c1 - g.c0 + 1, h = g.r1 - g.r0 + 1;
    var must = 0;
    placed.forEach(function (p) { if (cands[p.k].mine) must++; });
    return {
      rows: h, cols: w, crossings: cross, must: must,
      cost: r3(w * h * (1 + shapeOff(w, h, box.aspect))),
      words: placed.map(function (p) { return { k: p.k, r: p.r - g.r0, c: p.c - g.c0, dir: p.dir }; }),
    };
  }
  function better(a, b) {
    if (!b) return true;
    if (a.must !== b.must) return a.must > b.must;
    if (a.words.length !== b.words.length) return a.words.length > b.words.length;
    if (a.crossings !== b.crossings) return a.crossings > b.crossings;
    return a.cost < b.cost;
  }
  /** The search (see the top): cands' first `target` chosen, the rest spares; seed: a number or a word; tries: that
   *  many tries (ATTEMPTS when left out). */
  function layout(cands, target, seed, box, tries) {
    var list = Array.isArray(cands) ? cands : [];
    var T = G.int(tries, 1, ATTEMPTS, ATTEMPTS);
    var n = clamp(Math.floor(G.num(target)) || 0, 0, list.length);
    var bx = { maxRows: clamp(G.int(box && box.maxRows, 2, MAX_SIDE, MAX_SIDE), 2, MAX_SIDE),
               maxCols: clamp(G.int(box && box.maxCols, 2, MAX_SIDE, MAX_SIDE), 2, MAX_SIDE),
               aspect: box && G.num(box.aspect) > 0 ? G.num(box.aspect) : 1 };
    if (!n) return { rows: 0, cols: 0, words: [], crossings: 0, must: 0, cost: 0 };
    var rand = G.rng(seed);
    var chosen = [], spares = [];
    for (var i = 0; i < list.length; i++) {
      var w = list[i].letters;
      // (a word longer than the grid may be never goes in)
      if (w.length > Math.max(bx.maxRows, bx.maxCols)) continue;
      if (chosen.length < n) chosen.push(i); else spares.push(i);
    }
    if (!chosen.length) return { rows: 0, cols: 0, words: [], crossings: 0, must: 0, cost: 0 };
    var best = null, all = [];
    for (var a = 0; a < T; a++) {
      var jitter = a === 0 ? 0 : 1 + a / 3;
      var keyed = chosen.map(function (k, j) { return { k: k, v: list[k].letters.length + (jitter ? rand() * jitter : 0), j: j }; });
      keyed.sort(function (x, y) { return y.v - x.v || x.j - y.j; });
      // (every few tries, another long word goes first)
      if (a > 0 && a % 3 === 0 && keyed.length > 1) {
        var pick = Math.floor(rand() * Math.min(4, keyed.length));
        keyed.unshift(keyed.splice(pick, 1)[0]);
      }
      var order = keyed.map(function (x) { return x.k; });
      // a first word too long across for this grid goes down instead: the grid is turned (a word across is the
      // grid's columns)
      var t = oneTry(list, order, spares, n, list[order[0]].letters.length > bx.maxCols ? swapBox(bx) : bx, rand);
      if (list[order[0]].letters.length > bx.maxCols) t = turn(t);
      t.attempt = a;
      all.push(t);
      if (better(t, best)) best = t;
      if (best.words.length === n && best.must === countMust(list, chosen) && a >= T / 2 && best.crossings >= n) break;
    }
    // the runners-up with as many words (and typed ones): sheet() takes the first of them that fits on one page
    // when the best does not, before it takes any word off
    all.sort(function (x, y) { return better(x, y) ? -1 : better(y, x) ? 1 : x.attempt - y.attempt; });
    best.alts = all.filter(function (x) { return x !== best && x.words.length === best.words.length && x.must === best.must; }).slice(0, ALTS);
    return best;
  }
  function countMust(list, chosen) { var m = 0; chosen.forEach(function (k) { if (list[k].mine) m++; }); return m; }
  function swapBox(b) { return { maxRows: b.maxCols, maxCols: b.maxRows, aspect: 1 / b.aspect }; }
  // a grid turned a quarter (rows ↔ columns): across words become down words
  function turn(t) {
    return { rows: t.cols, cols: t.rows, crossings: t.crossings, must: t.must, cost: t.cost,
             words: t.words.map(function (w) { return { k: w.k, r: w.c, c: w.r, dir: w.dir ? 0 : 1 }; }) };
  }

  /* ------------------------------------------------------------------ numbering */
  /** A layout's words (with their entries) → { rows, cols, cells, across, down }: numbered in reading order. */
  function number(lay, cands) {
    var rows = lay.rows, cols = lay.cols, grid = [], starts = {}, r, c;
    for (r = 0; r < rows; r++) { grid.push([]); for (c = 0; c < cols; c++) grid[r].push(""); }
    lay.words.forEach(function (w) {
      var t = cands[w.k].letters;
      for (var i = 0; i < t.length; i++) grid[w.r + (w.dir ? i : 0)][w.c + (w.dir ? 0 : i)] = t.charAt(i);
      starts[w.r * 1000 + w.c] = 1;
    });
    var num = {}, next = 1, cells = [];
    for (r = 0; r < rows; r++) {
      for (c = 0; c < cols; c++) {
        if (!grid[r][c]) continue;
        var n = 0;
        if (has(starts, r * 1000 + c)) { n = next++; num[r * 1000 + c] = n; }
        cells.push({ r: r, c: c, ch: grid[r][c], n: n, show: false });
      }
    }
    var across = [], down = [];
    lay.words.forEach(function (w) {
      var e = cands[w.k];
      var entry = { n: num[w.r * 1000 + w.c], answer: e.answer, clue: e.clue, enumeration: e.enumeration, letters: e.letters,
                    r: w.r, c: w.c, len: e.letters.length, mine: !!e.mine, id: e.id };
      (w.dir ? down : across).push(entry);
    });
    var byN = function (a, b) { return a.n - b.n; };
    across.sort(byN);
    down.sort(byN);
    return { rows: rows, cols: cols, cells: cells, across: across, down: down };
  }
  /** The problems of a numbered grid (none for a good one: see the top). For the tests and a careful page. */
  function verify(p) {
    var out = [];
    if (!p || !Array.isArray(p.cells)) return ["no grid"];
    var grid = {}, r, c;
    p.cells.forEach(function (x) {
      if (x.r < 0 || x.c < 0 || x.r >= p.rows || x.c >= p.cols) out.push("a square outside the grid at " + x.r + "," + x.c);
      if (has(grid, x.r * 1000 + x.c)) out.push("two squares at " + x.r + "," + x.c);
      grid[x.r * 1000 + x.c] = x.ch;
    });
    var at = function (rr, cc) { return has(grid, rr * 1000 + cc) ? grid[rr * 1000 + cc] : ""; };
    // every run of two letters or more, across and down
    var runs = {};
    for (var dir = 0; dir < 2; dir++) {
      var outer = dir ? p.cols : p.rows, inner = dir ? p.rows : p.cols;
      for (var o = 0; o < outer; o++) {
        var run = "", start = -1;
        for (var i = 0; i <= inner; i++) {
          r = dir ? i : o; c = dir ? o : i;
          var ch = i < inner ? at(r, c) : "";
          if (ch) { if (!run) start = i; run += ch; continue; }
          if (run.length >= 2) runs[(dir ? "d" : "a") + (dir ? start : o) + ":" + (dir ? o : start)] = run;
          run = "";
        }
      }
    }
    var want = {};
    [["a", p.across || []], ["d", p.down || []]].forEach(function (pair) {
      pair[1].forEach(function (e) {
        var k = pair[0] + e.r + ":" + e.c;
        want[k] = e.letters;
        if (!has(runs, k)) out.push("the word " + e.letters + " (" + pair[0] + " " + e.n + ") is not a whole run of the grid");
        else if (runs[k] !== e.letters) out.push("the grid spells " + runs[k] + " where " + e.letters + " (" + pair[0] + " " + e.n + ") goes");
      });
    });
    Object.keys(runs).forEach(function (k) { if (!has(want, k)) out.push("the run " + runs[k] + " is no word of the lists"); });
    // the numbers: in reading order, 1 … n, on exactly the squares a word starts on
    var starts = {};
    (p.across || []).concat(p.down || []).forEach(function (e) { starts[e.r * 1000 + e.c] = e.n; });
    var next = 1;
    p.cells.slice().sort(function (x, y) { return x.r - y.r || x.c - y.c; }).forEach(function (x) {
      var k = x.r * 1000 + x.c;
      if (has(starts, k)) {
        if (x.n !== next || starts[k] !== next) out.push("square " + x.r + "," + x.c + " is numbered " + x.n + ", not " + next);
        next++;
      } else if (x.n) out.push("square " + x.r + "," + x.c + " has a number and starts no word");
    });
    // one grid: every letter square reached from the first
    if (p.cells.length) {
      var seen = {}, stack = [[p.cells[0].r, p.cells[0].c]], n = 0;
      seen[p.cells[0].r * 1000 + p.cells[0].c] = 1;
      while (stack.length) {
        var q = stack.pop();
        n++;
        [[1, 0], [-1, 0], [0, 1], [0, -1]].forEach(function (d) {
          var rr = q[0] + d[0], cc = q[1] + d[1], k = rr * 1000 + cc;
          if (at(rr, cc) && !has(seen, k)) { seen[k] = 1; stack.push([rr, cc]); }
        });
      }
      if (n !== p.cells.length) out.push("the grid is in " + (n < p.cells.length ? "pieces" : "?") + ": " + n + " of " + p.cells.length + " squares joined");
    }
    return out;
  }

  /* ------------------------------------------------------------------ the one-page fit */
  // the letters' widths in hundredths of an em: Inter (the site's font) at weight 600 — the widest the sheet uses
  // (its clues are 400: narrower) —, measured in Chrome (bingo-core.js's table); an accented letter as its letter;
  // anything else 62; then a little wider (EM_SAFE)
  var EM_LOWER = [57, 62, 58, 62, 59, 35, 63, 61, 26, 26, 57, 26, 90, 61, 61, 62, 62, 41, 55, 35, 61, 59, 84, 57, 59, 57];
  var EM_UPPER = [74, 66, 74, 72, 61, 59, 75, 75, 28, 58, 70, 57, 92, 76, 77, 65, 77, 65, 65, 66, 74, 74, 104, 72, 71, 65];
  var EM_DIGIT = [66, 42, 62, 64, 67, 61, 64, 59, 64, 64];
  var EM_OTHER = { " ": 28, ".": 32, ",": 32, ";": 33, ":": 32, "'": 33, "!": 32, "?": 54, "¿": 54, "¡": 32, "(": 37,
                   ")": 37, "&": 66, "@": 100, "%": 100, "-": 47, "–": 50, "—": 100, "·": 32, "/": 38, "#": 64,
                   "’": 29, "\"": 52, "“": 45, "”": 45, "«": 55, "»": 55, "_": 50 };
  var EM_SAFE = 1.05;
  // the display font of the title (Fraunces) runs wider than Inter: its words are counted this much wider
  var DISPLAY = 1.12;
  function charEm(ch) {
    var c = ch.charCodeAt(0);
    if (c >= 97 && c <= 122) return EM_LOWER[c - 97] / 100;
    if (c >= 65 && c <= 90) return EM_UPPER[c - 65] / 100;
    if (c >= 48 && c <= 57) return EM_DIGIT[c - 48] / 100;
    if (has(EM_OTHER, ch)) return EM_OTHER[ch] / 100;
    var base = ch;
    try { base = ch.normalize("NFD").charAt(0); } catch (e) { /* an old browser: the default width */ }
    return base !== ch ? charEm(base) : 0.62;
  }
  function wordEm(w) {
    var e = 0;
    for (var i = 0; i < w.length; i++) e += charEm(w.charAt(i));
    return e * EM_SAFE;
  }
  // a text's words as their widths in ems (wordEm): what linesOfEms lays out — worked out once a text (the fit tries
  // a clue at many sizes and widths)
  function emsOf(text) {
    var words = str(text).replace(/\s+/g, " ").replace(/^ | $/g, "").split(" ");
    return words[0] ? words.map(function (x) { return wordEm(x); }) : [];
  }
  /** The lines words take at pt in a box w inches wide (a word wider than the box breaks: its pieces' lines). */
  function linesOf(text, pt, w) { return linesOfEms(emsOf(text), pt, w); }
  function linesOfEms(ems, pt, w) {
    if (!ems.length) return 1;
    var em = pt / 72, space = 0.28 * em, lines = 1, x = 0;
    for (var i = 0; i < ems.length; i++) {
      var ww = ems[i] * em;
      if (ww > w) {
        if (x > 0) lines++;
        var pieces = Math.ceil(ww / (w * 0.9));
        lines += pieces - 1;
        x = ww - (pieces - 1) * w * 0.9;
        continue;
      }
      if (x === 0) x = ww;
      else if (x + space + ww <= w) x += space + ww;
      else { lines++; x = ww; }
    }
    return lines;
  }
  // a clue as the sheet prints it (its number apart): the clue and, with lengths, " (4,2,3)"
  function clueText(e, lengths) { return e.clue + (lengths && e.enumeration ? " (" + e.enumeration + ")" : ""); }
  // the number's column before a clue: 1.6 em and a 4 pt gap (areas/crossword.css .xw-clue > b)
  function numCol(pt) { return (1.6 * pt + 4) / 72; }
  /** The clue lists as blocks a column break never parts (inches), in a column colW wide at pt: each clue — the first of
   *  a list with its heading —, its gap above it; null when the column is too narrow. ems: { across, down } — each clue's
   *  words as their widths (emsOf of clueText). */
  function clueBlocks(ems, pt, colW) {
    var lh = pt * LH / 72, head = (pt + 1) * LH / 72 + 3 / 72, between = 6 / 72, out = [];
    var textW = colW - numCol(pt);
    if (textW <= 0.3) return null;
    [ems.across, ems.down].forEach(function (list) {
      list.forEach(function (e, i) {
        out.push(linesOfEms(e, pt, textW) * lh + (i ? ITEM_GAP : head + (out.length ? between : 0)));
      });
    });
    return out;
  }
  /** The least height of `cols` columns that hold these blocks in their order (a browser balances its columns so). */
  function columnsHeight(blocks, cols) {
    var total = 0, h = 0, i;
    for (i = 0; i < blocks.length; i++) { total += blocks[i]; if (blocks[i] > h) h = blocks[i]; }
    if (cols < 2) return total;
    h = Math.max(h, total / cols);
    for (;;) {
      // filled to h: the columns it takes, and the least a column is short of for the block after it
      var n = 1, x = 0, next = Infinity;
      for (i = 0; i < blocks.length; i++) {
        if (x + blocks[i] <= h + 1e-9) { x += blocks[i]; continue; }
        next = Math.min(next, x + blocks[i]);
        n++;
        x = blocks[i];
      }
      if (n <= cols) return h;
      h = next;
    }
  }
  /** The word bank's height in a box w inches wide at pt: its heading, then the words, each but the last with its
   *  " · " after it (areas/crossword.css .xw-bw::after: the dot and its margins, BANK_DOT ems; a word and its dot never
   *  part), a space between them where a line may break (bank: each word's width in ems, wordEm; its letters spaced
   *  0.02 em apart, the 4 % more). */
  function bankHeight(bank, pt, w) {
    if (!bank.length) return 0;
    var em = pt / 72, x = 0, lines = 1, space = 0.28 * em * EM_SAFE, dot = BANK_DOT * em * EM_SAFE, room = w - BANK_PAD;
    bank.forEach(function (b, i) {
      var ww = b * em * 1.04 + (i < bank.length - 1 ? dot : 0);
      if (x === 0) x = ww;
      else if (x + space + ww <= room) x += space + ww;
      else { lines++; x = ww; }
    });
    return (pt + 1) * LH / 72 + 3 / 72 + lines * pt * 1.4 / 72 + BANK_PAD;
  }
  /** A puzzle's line under its title: the visitor's own instructions (GVGames.introLines), else the sheet words' (with a
   *  word bank, the longer one). The page prints two lines of it at most (GVGamesUI.twoLines). */
  function introOf(s, words, bank) {
    var W = wordsFor(s && s.lang, words);
    return G.introLines(s && s.intro) || (bank ? W.intro_bank : W.intro);
  }
  /** The head's height: the logo beside the title (its lines at its size: line height TITLE_LH, as
   *  areas/crossword.css sets it on .xw-title) and the line under it (SUB_LH; two lines at most, a typed line break
   *  kept), then its rule. */
  function headHeight(title, sub, w, large) {
    var tp = large ? TITLE_PT_LARGE : TITLE_PT, sp = large ? SUB_PT_LARGE : SUB_PT;
    var tw = w - LOGO - 0.12;
    var th = Math.ceil(linesOf(title, tp, tw / DISPLAY)) * tp * TITLE_LH / 72;
    var sl = sub.indexOf("\n") >= 0 ? 2 : Math.min(2, linesOf(sub, sp, tw));
    var sh = sub ? sl * sp * SUB_LH / 72 + 2 / 72 : 0;
    return Math.max(LOGO, th + sh) + HEAD_PAD;
  }
  // the small print: its rule's top margin, padding and hairline, then its lines (the two parts wrap as one text,
  // FOOT_GAP between two lines)
  function footHeight(text, w) {
    var lines = Math.min(3, linesOf(text, FOOT_PT, w));
    return FOOT_TOP + lines * FOOT_PT * 1.25 / 72 + (lines - 1) * FOOT_GAP;
  }
  function sizesFor(large) { return large ? LARGE : { cell: CELL, pt: PT }; }
  /** The grid's empty corner, in squares: for each count c of columns from the left (or the right: h), how many whole
   *  rows from the top (or the bottom: v) have their c outer squares empty → [rows (c = 0: all of them), n1 … ncols]. */
  function cornerRows(p, v, h) {
    var free = [], out = [p.rows], r, c;
    for (r = 0; r < p.rows; r++) free.push(p.cols);
    p.cells.forEach(function (x) { free[x.r] = Math.min(free[x.r], h === "left" ? x.c : p.cols - 1 - x.c); });
    if (v === "bottom") free.reverse();
    for (c = 1; c <= p.cols; c++) {
      for (r = 0; r < p.rows && free[r] >= c;) r++;
      out.push(r);
    }
    return out;
  }
  /** The one-page fit of a numbered puzzle on these settings' paper (see the top); squeeze (0 …): that many times
   *  SQUEEZE inches less room (a sheet made again: crossword.js). */
  function fit(p, s, words, squeeze) {
    var n = normalize(s), R = rules(n), W = wordsFor(n.lang, words), Z = sizesFor(n.large);
    var box = G.sheetBox(n.paper, n.orient, MARGIN);
    var aw = box.area.w, ah = box.area.h, sq = clamp(Math.floor(G.num(squeeze)) || 0, 0, 4);
    var title = trim(n.title) || W.title;
    var head = headHeight(title, introOf(n, words, p.bank.length), aw, n.large);
    var name = n.name ? NAME_H : 0;
    var foot = footHeight(G.fmt(W.puzzle_of, { n: 100, total: 100, code: "WWWWWW" }) + "  " + W.copy, aw);
    var real = ah - head - name - foot - BODY_TOP;
    // (the room the parts are fitted into: SLACK, and the squeeze, less than the body)
    var body = real - SLACK - sq * SQUEEZE;
    var clueEms = function (e) { return emsOf(clueText(e, R.lengths)).map(function (x) { return x * CLUE_EM; }); };
    var ems = { across: p.across.map(clueEms), down: p.down.map(clueEms) };
    var bankEms = p.bank.map(function (b) { return wordEm(b); });
    var sizes = n.info ? [false, true] : [], best = null;
    // what the parts and the strip take is worked out once for a size and a width (the search asks for it again and again)
    var blockMemo = {}, infoMemo = {}, corners = null;
    var blocksAt = function (pt, w) {
      var k = pt + ":" + Math.round(w * 1e4);
      if (!has(blockMemo, k)) blockMemo[k] = clueBlocks(ems, pt, w);
      return blockMemo[k];
    };
    var infoAt = function (w, compact) {
      var k = Math.floor(w * 1000 + 1e-6);
      if (w < (n.large ? STRIP.minLarge : STRIP.min)) return null;
      var mk = k + ":" + compact;                 // (a number + true would be the next width's key)
      if (!has(infoMemo, mk)) infoMemo[mk] = G.infoBox(k / 1000, { large: n.large, compact: compact, lang: n.lang });
      return infoMemo[mk];
    };
    // how good the sizes are (squares and clues against their good sizes: OVER), and whether they could beat the best so far
    var part = function (v, good) { return (Math.min(v, good) + OVER * Math.max(0, v - good)) / good; };
    var value = function (cell, pt) { return part(cell, Z.cell.good) + part(pt, Z.pt.good) + cell / 100; };
    var hope = function (cell, pt) { return !best || value(cell, pt) > best.score + 1e-9; };
    var consider = function (c) {
      var st = c.strip, b = st && st.box;
      c.score = value(c.cell, c.pt) - (!st ? 0 : (st.place === "full" ? 0 : STRIP.other) + (b.dir === "col" ? STRIP.narrow : 0) + (b.compact ? STRIP.compact : 0));
      if (!best || c.score > best.score + 1e-9) best = c;
    };
    // the biggest square, hi at most, in steps of CELL_STEP, for which ok(cell) gives an arrangement — that, or null
    var most = function (hi, ok) {
      var a = Math.ceil(Z.cell.min / CELL_STEP - 1e-6) - 1, b = Math.floor(Math.min(Z.cell.max, hi) / CELL_STEP + 1e-6), got = null;
      var look = function (k) {
        var r = ok(k * CELL_STEP);
        if (r) { got = r; r.cell = k * CELL_STEP; r.hi = hi; r.ok = ok; }
        return !!r;
      };
      if (b <= a || look(b)) return got;
      while (b - a > 1) { var m = Math.floor((a + b) / 2); if (look(m)) a = m; else b = m; }
      return got;
    };
    // …then its square between two of those steps (so that no place wins or loses by the steps' rounding: half a step is
    // as much as a place must win by, STRIP.other) — null when it cannot beat the best so far
    var finer = function (c, pt) {
      if (!c || !hope(Math.min(c.hi, c.cell + CELL_STEP), pt)) return null;
      for (var lo = c.cell, hi = Math.min(c.hi, lo + CELL_STEP), i = 0; i < 7 && hi > lo; i++) {
        // (the upper end first: a place that can have the very squares of the others has them, not a hair less)
        var mid = i ? (lo + hi) / 2 : hi, r = c.ok(mid);
        if (!r) { hi = mid; continue; }
        lo = c.cell = mid;
        Object.keys(r).forEach(function (k) { c[k] = r[k]; });
      }
      return c;
    };
    // the strip in an empty corner of the grid's place — the squares there are none, and `free` inches beside the grid
    // are —: the widest there is, or null
    var cornerAt = function (cell, free, compact) {
      if (sq) return null;                       // (a sheet made again: no strip close to the squares)
      if (!corners) {
        corners = [["bottom", "right"], ["top", "right"], ["bottom", "left"], ["top", "left"]].map(function (c) {
          return { v: c[0], h: c[1], rows: cornerRows(p, c[0], c[1]) };
        });
      }
      var out = null;
      corners.forEach(function (k) {
        for (var c = k.rows.length - 1; c >= 0; c--) {
          var w = Math.min(free + c * cell - CORNER.gap, CORNER.max), b = k.rows[c] ? infoAt(w, compact) : null;
          if (!b || b.h + (c ? CORNER.gap : 0) > k.rows[c] * cell) continue;
          if (!out || b.w > out.box.w + 1e-6) out = { place: "corner", v: k.v, h: k.h, box: b };
          break;
        }
      });
      return out;
    };
    // below: the grid (and the bank) above, the clues in 2 or 3 columns the page's whole width
    var below = function (pt, cols) {
      var colW = (aw - (cols - 1) * COL_GAP) / cols, blocks = blocksAt(pt, colW), bh = bankHeight(bankEms, pt, aw);
      if (!blocks) return;
      var ch = columnsHeight(blocks, cols);
      var cellFor = function (clues, strip) {
        return Math.min(Z.cell.max, aw / p.cols, (body - strip - clues - GAP - (bh ? bh + GAP * 0.6 : 0)) / p.rows);
      };
      var add = function (cell, clues, strip) {
        if (cell >= Z.cell.min) consider({ mode: "below", cols: cols, pt: pt, cell: cell, clues: clues, bank: bh, strip: strip });
      };
      var c0 = cellFor(ch, 0);
      if (c0 < Z.cell.min || !hope(c0, pt)) return;
      if (!n.info) add(c0, ch, null);
      sizes.forEach(function (compact) {
        if (!hope(c0, pt)) return;
        var across = infoAt(aw, compact), col = infoAt(colW, compact);
        add(cellFor(ch, across.room), ch, { place: "full", box: across });
        // (after the last clue, at the end of the last column)
        if (col) {
          var withIt = columnsHeight(blocks.concat([col.room]), cols);
          add(cellFor(withIt, 0), withIt, { place: "flow", box: col });
        }
        // (beside the grid, or in its empty corner: at its biggest square, else a little smaller)
        var atCell = function (cell) { var k = cornerAt(cell, aw - p.cols * cell, compact); return k ? { strip: k } : null; };
        var k = atCell(c0), m = k ? null : finer(most(c0, atCell), pt);
        if (k) add(c0, ch, k.strip);
        else if (m) add(m.cell, ch, m.strip);
      });
    };
    // beside: the grid (and the bank under it) on the left, the clues on the right in 1 or 2 columns
    var beside = function (pt, cols) {
      var at = function (cell, place, compact) {
        var gw = p.cols * cell, rw = aw - gw - COL_GAP, colW = (rw - (cols - 1) * COL_GAP) / cols;
        if (colW < Math.max(COL_MIN, COL_EMS * pt / 72 + numCol(pt))) return null;
        var strip = !place ? null : place === "corner" ? cornerAt(cell, 0, compact)
          : { place: place, box: infoAt(place === "full" ? aw : place === "left" ? gw : place === "right" ? rw : colW, compact) };
        if (place && !(strip && strip.box)) return null;
        var room = body - (place === "full" ? strip.box.room : 0), bh = bankHeight(bankEms, pt, gw);
        if (p.rows * cell + (bh ? GAP * 0.6 + bh : 0) + (place === "left" ? GAP * 0.6 + strip.box.h : 0) > room) return null;
        var blocks = blocksAt(pt, colW);
        if (!blocks) return null;
        var ch = columnsHeight(place === "flow" ? blocks.concat([strip.box.room]) : blocks, cols);
        if (ch + (place === "right" ? strip.box.room : 0) > room) return null;
        return { clues: ch, bank: bh, strip: strip };
      };
      var add = function (g) {
        if (g) { g.mode = "beside"; g.cols = cols; g.pt = pt; consider(g); }
      };
      var bare = finer(most(Z.cell.max, function (cell) { return at(cell, "", false); }), pt);
      if (!bare) return;
      if (!n.info) add(bare);
      sizes.forEach(function (compact) {
        if (!hope(bare.cell, pt)) return;
        ["full", "left", "right"].concat(cols > 1 ? ["flow"] : []).forEach(function (place) {
          add(finer(most(bare.cell, function (cell) { return at(cell, place, compact); }), pt));
        });
        // (in a corner of the grid, at its biggest square only: smaller squares leave it less room there)
        var k = at(bare.cell, "corner", compact);
        if (k) { k.cell = bare.cell; add(k); }
      });
    };
    var atSize = function (pt) {
      if (!hope(Math.min(Z.cell.max, aw / p.cols), pt)) return;
      below(pt, 2);
      below(pt, 3);
      beside(pt, 1);
      beside(pt, 2);
    };
    // (the smallest clues first: a puzzle they leave no room needs no more looking)
    atSize(Z.pt.min);
    for (var pt = Z.pt.max; best && pt > Z.pt.min + 1e-9; pt -= 0.5) atSize(pt);
    var ok = !!best, minNum = n.large ? NUM_MIN_LARGE : G.MIN_PT;
    // (no room: the smallest sizes, for a page that shows it anyway — without the strip, which the builder then says;
    // while the owner requires it on every page, with its compact box across the page all the same: crossword.js settle
    // then makes the squares and the clues as small as they must be)
    if (!best) {
      best = { mode: "below", cols: 2, pt: Z.pt.min, cell: Z.cell.min, clues: 0, bank: 0,
               strip: n.infoAlways ? { place: "full", box: G.infoBox(aw, { large: n.large, compact: true, lang: n.lang }) } : null };
    }
    var strip = best.strip, under = strip && strip.place === "full" ? strip.box.room : 0;
    var cell = Math.floor(best.cell * 1000) / 1000;
    return {
      box: box, body: r3(real - under), room: r3(body - under), ok: ok, mode: best.mode, cols: best.cols, cell: cell, cluePt: best.pt,
      numPt: clamp(half(cell * 72 * NUM_SHARE), minNum, NUM_MAX), letterPt: clamp(half(cell * 72 * LETTER_SHARE), 9, 30),
      titlePt: n.large ? TITLE_PT_LARGE : TITLE_PT, subPt: n.large ? SUB_PT_LARGE : SUB_PT, minPt: Z.pt.min, minCell: Z.cell.min,
      strip: strip ? copy(strip) : null,
      // (left: the grid with its bank under it — what crossword.js settle weighs against the clues when they are stacked)
      heights: { head: r3(head), name: r3(name), foot: r3(foot), strip: r3(under), grid: r3(p.rows * cell), clues: r3(best.clues),
                 bank: r3(best.bank), left: r3(p.rows * cell + (best.bank ? GAP * 0.6 + best.bank : 0)) },
    };
  }

  /* ------------------------------------------------------------------ the sheet */
  /** The grid's room on these settings' paper: its longest sides in squares at the smallest square, and its shape —
   *  counted inside GRID_MARGIN, the sheets' margin before round 43 made it smaller: a game code (and a link) from then
   *  draws the same puzzle wherever that one fits both pages alike (Easy and Medium in normal print: how-to/crossword.md),
   *  and no grid is so tall that its clues have to be tiny. */
  function gridBox(s) {
    var n = normalize(s), Z = sizesFor(n.large), box = G.sheetBox(n.paper, n.orient, GRID_MARGIN);
    return {
      maxCols: clamp(Math.floor(box.area.w / Z.cell.min), 5, MAX_SIDE),
      maxRows: clamp(Math.floor((box.area.h - 2.2) / Z.cell.min), 5, MAX_SIDE),
      aspect: ASPECT[n.orient],
    };
  }
  /** Sheet `index` (from 0) of these settings (see the top); opts: { squeeze } (fit). */
  function sheet(items, s, index, words, opts) {
    var n = normalize(s), R = rules(n), P = pool(items, n);
    var squeeze = isMap(opts) ? clamp(Math.floor(G.num(opts.squeeze)) || 0, 0, 4) : 0;
    if (!P.ok) return { error: "short", have: P.words.length, need: POOL_MIN };
    var idx = clamp(Math.floor(G.num(index)) || 0, 0, LIMITS.sheets[1] - 1);
    var puzzleNo = n.same ? 0 : idx;
    var code = n.code || "";
    var rand = G.rng(G.subSeed(code, puzzleNo + 1));
    // the typed clues first, each sheet in its own order; then the pool's, shuffled — those a clue of an earlier word
    // gives away (or whose clue gives one away) last (apart)
    var mine = G.shuffle(P.words.filter(function (w) { return w.mine; }), rand);
    var rest = G.shuffle(P.words.filter(function (w) { return !w.mine; }), rand);
    var cands = apart(mine.concat(rest), n.lang);
    var want = Math.min(R.count, cands.length);
    var box = gridBox(n);
    // a grid of `target` words (in the grid's room `tight` steps smaller: TIGHTER), numbered, and its fit (each its
    // own numbers: the same sheet whatever was tried before it)
    var tried = {};
    var attempt = function (target, tight) {
      var tk = target + ":" + (tight || 0);
      if (!has(tried, tk)) {
        var f = tight ? TIGHTER[tight - 1] : 1;
        var bx = tight ? { maxRows: Math.max(5, Math.floor(box.maxRows * f)), maxCols: Math.max(5, Math.floor(box.maxCols * f)), aspect: box.aspect } : box;
        // (PROBE_TRIES tries for fewer words than asked — a probe of the search for the most words that fit — and for
        // a tighter grid of more than PROBE_OVER words: a sheet of 30 words stays quick to make)
        var best = layout(cands, target, tight ? G.subSeed(code, puzzleNo + 1, target, "tight", tight) : G.subSeed(code, puzzleNo + 1, target), bx,
                          target < want || (tight && target > PROBE_OVER) ? PROBE_TRIES : ATTEMPTS);
        var ranked = [best].concat(best.alts || []), pick = null;
        delete best.alts;
        // the best try that fits on one page (the best when none does)
        for (var i = 0; i < ranked.length; i++) {
          var puz = number(ranked[i], cands);
          puz.bank = R.bank ? bankOf(puz) : [];
          var got = { lay: ranked[i], puz: puz, plan: fit(puz, n, words, squeeze) };
          if (!pick) pick = got;
          if (got.plan.ok) { pick = got; break; }
        }
        tried[tk] = pick;
      }
      return tried[tk];
    };
    // the first grid of `target` words that fits on one page, in the grid's room, then in the tighter ones — with at
    // least `least` words in it and `must` typed ones (a tighter grid may take fewer: its words found no place)
    var fitting = function (target, least, must) {
      for (var t = 0; t <= TIGHTER.length; t++) {
        var a = attempt(target, t);
        if (a.plan.ok && a.lay.words.length >= least && a.lay.must >= must) return a;
      }
      return null;
    };
    var got = attempt(want), cut = 0;
    // a grid too big to leave the clues room: as many words (and typed ones) in a tighter grid, before any word is
    // taken off
    got = fitting(want, got.lay.words.length, got.lay.must) || got;
    if (!got.plan.ok && want > POOL_MIN) {
      // the most words that still fit on one page: one, two, three fewer (CUT_WALK; each in the tighter grids too — a
      // cut is mostly a word), else a binary search between POOL_MIN (taken even when it does not fit: the page shows
      // it at the smallest sizes) and those
      var lo = POOL_MIN, hi = want, fewer = null;
      for (var k = want - 1; k > POOL_MIN && k >= want - CUT_WALK && !fewer; k--) {
        fewer = fitting(k, k, 0);
        if (!fewer) hi = k;
      }
      if (fewer) got = fewer;
      else {
        if (attempt(lo).plan.ok) {
          while (hi - lo > 1) {
            var mid = Math.floor((lo + hi) / 2);
            if (attempt(mid).plan.ok) lo = mid; else hi = mid;
          }
        }
        got = attempt(lo);
      }
      cut = Math.max(1, want - got.lay.words.length);
    }
    var lay = got.lay, puz = got.puz;
    var inGrid = {};
    lay.words.forEach(function (w) { inGrid[w.k] = 1; });
    // the typed answers not in the grid (none named when words were taken off to fit: the builder says that): with
    // every word of the sheet a typed one, they had no room — more typed clues than the level's words (over: each
    // sheet takes its own `want` of them, in its own order); else they could not cross the others (missing: a typed
    // spare always goes in before a word of the pool)
    var missing = [], over = [], full = lay.must >= want;
    if (!cut) cands.forEach(function (w, k) { if (w.mine && !has(inGrid, k)) (full ? over : missing).push(w.answer); });
    revealLetters(puz, R, G.rng(G.subSeed(code, puzzleNo + 1, "reveal")));
    return {
      index: idx, puzzle: puzzleNo + 1, code: code, lang: n.lang, large: n.large,
      rows: puz.rows, cols: puz.cols, cells: puz.cells, across: puz.across, down: puz.down, bank: puz.bank,
      lengths: R.lengths, plan: got.plan, want: R.count, placed: lay.words.length, missing: missing, over: over, cut: cut,
      pool: P.words.length, mine: P.mine, squeeze: squeeze,
    };
  }
  // the word bank: every answer as written, in capitals, in the order of its letters (A–Z, Ñ after N)
  function bankOf(p) {
    return p.across.concat(p.down).slice().sort(function (a, b) { return cmpLetters(a.letters, b.letters) || cmpLetters(a.answer, b.answer); })
      .map(function (e) { return e.answer.toUpperCase(); });
  }
  // the letters printed on the puzzle: each answer's first (rules.first), then rules.reveal more at random (at most a
  // third of the squares) — never every letter of an answer
  function revealLetters(p, R, rand) {
    var at = {}, through = {}, shown = [];
    var entries = p.across.concat(p.down);
    p.cells.forEach(function (x, i) { at[x.r * 1000 + x.c] = i; through[i] = []; });
    entries.forEach(function (e, j) {
      var down = p.down.indexOf(e) >= 0;
      shown.push(0);
      for (var i = 0; i < e.len; i++) through[at[(e.r + (down ? i : 0)) * 1000 + e.c + (down ? 0 : i)]].push(j);
    });
    var show = function (i) {
      if (p.cells[i].show) return false;
      var t = through[i];
      for (var k = 0; k < t.length; k++) if (shown[t[k]] + 1 >= entries[t[k]].len) return false;
      p.cells[i].show = true;
      for (var m = 0; m < t.length; m++) shown[t[m]]++;
      return true;
    };
    if (R.first) entries.forEach(function (e) { show(at[e.r * 1000 + e.c]); });
    var most = Math.min(R.reveal, Math.floor(p.cells.length / 3)), done = 0;
    var order = G.shuffle(p.cells.map(function (x, i) { return i; }), rand);
    for (var o = 0; o < order.length && done < most; o++) if (show(order[o])) done++;
  }
  /** Every sheet of these settings: the puzzles, then their answer keys (see the top). */
  function sheets(items, s, words) {
    var n = normalize(s), list = [];
    for (var i = 0; i < n.sheets; i++) {
      var sh = sheet(items, n, i, words);
      if (sh.error) return sh;
      list.push(sh);
    }
    var keys = n.key === "none" ? [] : n.same ? [list[0]] : list.slice();
    return { list: list, keys: keys, pages: list.length + keys.length };
  }

  /* ------------------------------------------------------------------ the module */
  root.GVCrossword = {
    VERSION: VERSION, LANGS: LANGS.slice(), LEVELS: LEVELS.slice(), THEMES: THEMES.slice(), PRESETS: copy(PRESETS),
    LIMITS: copy(LIMITS), LARGE_SHARE: LARGE_SHARE, LARGE_COUNT: copy(LARGE_COUNT), POOL_MIN: POOL_MIN, ATTEMPTS: ATTEMPTS, MAX_SIDE: MAX_SIDE,
    ASPECT: copy(ASPECT), CELL: copy(CELL), PT: copy(PT), LARGE: copy(LARGE), MARGIN: MARGIN, MIN_PT: G.MIN_PT,
    WORDS: copy(WORDS), DEFAULTS: copy(DEF),
    // the settings and the link
    normalize: normalize, rules: rules, encode: encode, decode: decode, fromHash: fromHash,
    // words
    enumOf: enumOf, parseMine: parseMine, wordsFor: wordsFor, cmpLetters: cmpLetters, formsOf: formsOf,
    // the pool
    pool: pool, themeCounts: themeCounts,
    // the layout
    layout: layout, number: number, verify: verify, gridBox: gridBox,
    // the sheet
    fit: fit, introOf: introOf, linesOf: linesOf, columnsHeight: columnsHeight, sheet: sheet, sheets: sheets,
  };
})(typeof window !== "undefined" ? window : globalThis);
