/* The Word Search's logic (Committee › Games → /games/word-search/, /es/games/word-search/: "Sopa de letras" — a
   grid of letters with Grapevine and La Viña words hidden in it, for a home group, a district, an assembly, a workshop
   or our table, printed or saved as a PDF). The builder itself — the settings form, the live preview, printing — is
   src/assets/js/word-search.js (Alpine `wordSearchBuilder`); the words are content/games/word-search.csv
   (content/games/README.md "Word Search", the owner's guide), read and checked at build by
   eleventy/filters/word-search.js (the `wordsearch` global, src/_data/wordsearch.js) and embedded in the page
   (<script type="application/json" id="wds-data">). The build runs this very file once in Node
   (eleventy/game-cores.js gameCore(), in a vm context after games-core.js) for the page's no-JS sample sheet: the
   puzzle the browser would draw with the same settings and code.
   Built on games-core.js (window.GVGames: the seeded chance, the game code, letters(), the paper, the link), loaded
   just before it — without it this file defines nothing (the page then says the builder could not start).
   Pure functions, no DOM, no fetch, no storage, no clock. Tested in Node by tests/test_r40_word_search.py. A plain
   script (no imports; no optional chaining or ??; no arrow functions, let or const: an older phone must run it): it
   defines window.GVWordSearch (globalThis.GVWordSearch in Node).

   THE WORDS — wordsearch.items (eleventy/filters/word-search.js loadWordSearch: checked, `on`): [{ id, theme,
   level (1 short and common … 3 long and rare), en, es (the word or short phrase as it is written in the list —
   spaces, hyphens, apostrophes, accents —; "" = not offered in that language), hint: { en, es } (a short clue for
   the "clues" list; "" = none) }]. In a grid a word is its LETTERS (GVGames.letters(word, lang): A–Z, accents off, Ñ
   its own letter in Spanish): "La Viña" is LAVINA in an English grid and LAVIÑA in a Spanish one; MIN_LEN–MAX_LEN
   (3–20) letters.
   THEMES: the themes the builder offers, in its order (grapevine … fun); a new one in the CSV works as it is, with
   its name in src/_i18n/word-search.json (wordsearch.theme.<id>).
   Your own words (settings.mine): one a line, "WORD" or "WORD | clue" (LIMITS.mine — 40 — words, each
   LIMITS.mineWord characters, a clue LIMITS.clue). mineWords(s) → { words, bad: [{ line, word, why: "short" |
   "long" | "twice" | "many", n, max }] }.

   THE SETTINGS — DEFAULTS; normalize(raw, base) makes anything safe to use: unknown keys dropped, a wrong type or an
   unknown word replaced by the base's value (base: a partial set put on DEFAULTS first — the /es/ page's
   { lang: "es" }), every number rounded and clamped, every list cleaned; it never throws, whatever is in storage or
   the address.
     lang (the SHEET's language: en | es, chosen apart from the page's) · level (easy | medium | hard | expert |
     custom: PRESETS — the grid, how many words, the directions, the list, the filler, the crossings and the word
     levels each preset takes; custom takes the next keys) · off (the themes switched OFF: a list of ids — a theme
     the CSV adds later is on) · rows, cols (custom: 6–25 each) · words (custom: how many words a sheet hides,
     4–40) · dirs (custom: the directions — DIRS of E S SE NE W N NW SW, at least one) · list (words | clues |
     lengths | hidden — custom; Expert reads clues | lengths, "clues" for anything else) · filler (random |
     words: letters drawn from the hidden words' own, harder) · cross (allow | prefer: as many crossings as the
     words allow) · levels (custom: the word levels 1–3, at least one) · mine (your own words, the text as typed)
     · only (true: only your own words, none from the list) · title (≤ LIMITS.title; "" = the sheet's own title) ·
     intro (the instructions as typed, GVGames.introText — the sheet prints TWO lines of them at most:
     GVGamesUI.twoLines; "" = the level's own) · name (a Name line) · art (the grapes drawing) · info (the Meetings &
     contact strip, on at first: GVGames.infoBox) · infoAlways (round 44, never in a link: GVGames.infoAlways — the
     page's base says it; true keeps info on and puts the strip on the answer keys too: keyPlan) · sheets (1–100) · same
     (every sheet sheet 1's puzzle) · code (the
     game code, GVGames.cleanCode; "" until the page draws one) · key (none | end — up to 4 small keys a page — | page —
     one a page) · paper (letter | a4) · orient (portrait | landscape) · ink
     (color | bw) · large (Large print: bigger letters, the grid LIMITS.large × LIMITS.large at most, fewer words with
     it).
   plan(s) → what the sheets are made with: { rows, cols, words, dirs, list, filler, cross, levels, maxLen (the
   longest word the grid takes in those directions) } — the preset's, or the custom keys', Large print's cap applied.

   THE POOL — pool(items, s) → the list's words a sheet may hide: offered in the sheet's language, its theme on, its
   level among the plan's, MIN_LEN to maxLen letters, each spelling once (the first row with it) — [{ id, word,
   letters, clue, theme, level }] in the items' order. themeCounts(items, s) → { <theme>: n } (each theme's words for
   these settings, as if it were on: the chips' numbers).

   A SHEET — sheet(items, s, index) → { index, n, code, lang, rows, cols, dirs, list, filler, grid (rows strings of
   cols letters; Ñ one letter), words: [{ word, letters, clue, custom, r, c, d, len }] (the hidden words, in the
   list's order: alphabetical — Ñ after N —, by length for "lengths", by clue for "clues"), dropped: [{ word, why:
   "fit" | "inside" | "room", other }] (words left out: "fit", no place in this grid — the builder says "2 words did
   not fit"; "inside", one of yours inside another word of the sheet, which would show it twice; "room", their lines
   in the list would leave the grid too little room on its page: ROOM), short (how many words the pool lacked for
   the plan's number), strip ("normal" or "compact": the Meetings & contact strip's size — compact on a page too full
   for the normal one, before any word is left out) }. index counts from 0 ("Puzzle 1 of 10" is index 0); its numbers are seeded by
   GVGames.subSeed(code, index + 1) — sheet 1's for every sheet when s.same —: the same code and settings give the
   same sheets on any device. The steps:
     1. the words: your own first (all of them, up to LIMITS.mine — a word inside another one left out: ownWords),
        then, unless "only my words", the pool's in a seeded order up to the plan's number — a word inside another
        chosen one, or with another one inside it (forwards or backwards: ART in HEART), skipped; then, when the
        list's lines would leave the grid too little room on its page (ROOM: roomCell), the last words left out
        ("room") — the list's before yours;
     2. the layout, your own words first (they go on every sheet), then the list's, each longest first: every place
        each word fits (in the plan's directions, inside the grid, on empty squares or the same letter, never two
        words along the same line on more than one square, never a word entirely on others), one of them at random —
        with "prefer", one of those crossing the most words; TRIES layouts at most, the first that places every word
        kept, else the one that lost the fewest of your words, then the fewest words (the rest dropped, "fit");
     3. the filler: every empty square a letter — the language's letters as often as they come in its words
        (FREQ), or (filler "words") the hidden words' own letters;
     4. the checks, until none fails: every hidden word found EXACTLY once in the grid in all 8 directions (once:
        where it was placed — never again elsewhere, never in a direction the sheet does not use), and no word of the
        short list of rude and drinking words (BLOCKED: English and Spanish, any direction) spelled with a filler
        letter in it — the filler squares of a failing find drawn again (the words' own squares are never changed;
        a find that is only words' squares — almost never — takes the last of those words out, "fit": the list's
        before yours).
   sheets(items, s) → s.sheets sheets. supply(items, s) → { mine, list, total, need }: how many words these settings
   have for a sheet — your own (after the inside check), and the pool's that can go with them, a word inside another
   word of the pool counted once (the builder's "22 words to choose from"; a sheet that still comes out short says
   so: its `short`). howTo(s, words, sheet) → the instructions line in the sheet's words (words:
   src/_i18n/word-search.json wordsearch.sheet.* in that language, without the prefix; the typed intro when there is
   one: GVGames.introLines, its one line break kept). listEntry(w, mode) → { text, len } for the list: the word as
   written, its clue (or its lengths when it has none), or its lengths (lengthsOf: "_ _ _  _ _ _ _", one "_" a letter, a wider gap between a phrase's words).
   capsules(sheet) → the answer key's shapes: [{ x1, y1, x2, y2, len, d }] — the first and the last letter's centres
   in squares (a square is 1 × 1, the grid's top left corner 0, 0): the page draws each as a rounded outline around
   the word (readable in black and white).

   THE PAGES — keyPlan(s) → { per (answer keys on a page: 4, 2 or 1 — the most that keep the key's letters at
   GVGames.MIN_PT or more; 1 for "page"), across, down, cell (inches), pt, strip (with s.infoAlways the Meetings &
   contact strip's box across the page, over the small print — its room taken off the keys; its compact form where the
   normal one would cost them a place on the page and the compact one does not (Hard in landscape: 4 a page, not 2) —;
   else null: a key page without it, as in round 43) } · pagesOf(s) → { puzzles, keys, total }
   (keys: 0 for "none"; one key for all when every sheet is the same) · roomCell(s, p, texts) → the biggest square
   (inches) a grid gets on its page beside or under a list of these lines (ROOM: what leaves words out, "room") ·
   stripPlan(s, mode, size, grid, texts) → { full, side, left }: the Meetings & contact strip's boxes (GVGames.infoBox;
   null: none).

   THE LINK — encode(s) → "#ws=1&code=K7Q2&lang=en&level=medium&…": the code, the language and the level always,
   then only what differs from DEFAULTS. decode(hash) → the part of the settings the address holds (only this game's
   keys; never throws). fromHash(hash, base) → normalize(decode(hash), base) — a link is a whole setup, on the
   defaults — or null when the address has no "ws" marker (#main, a skip link, another game's link).

   THE REST — DIRS, STEP (each direction's [row, col] step), ARROWS, THEMES, LEVELS, PRESETS, DEFAULTS, LIMITS,
   BLOCKED (decoded at load: kept shifted by one letter below, so this file never reads as a list of rude words),
   FREQ, find(grid, rows, cols, letters) → every place a word reads in the grid ([[cell indexes]], each set once:
   a palindrome read backwards is the same place), inside(a, b) (a's letters in b's, forwards or backwards),
   mineWords, ownWords (your own words without the ones inside another of yours), letters (GVGames.letters). */
(function (root) {
  "use strict";

  var G = root.GVGames;
  if (!G) return;      // games-core.js did not load: the page says the builder could not start

  var VERSION = "1.2.0";
  var LANGS = ["en", "es"];
  var THEMES = ["grapevine", "lavina", "books", "steps", "traditions", "concepts", "slogans", "service", "committee", "events", "fun"];
  var LEVELS = ["easy", "medium", "hard", "expert", "custom"];
  // the eight directions, as [row step, column step] (rows go down): → ↓ ↘ ↗ ← ↑ ↖ ↙
  var DIRS = ["E", "S", "SE", "NE", "W", "N", "NW", "SW"];
  var STEP = { E: [0, 1], S: [1, 0], SE: [1, 1], NE: [-1, 1], W: [0, -1], N: [-1, 0], NW: [-1, -1], SW: [1, -1] };
  var ARROWS = { E: "→", S: "↓", SE: "↘", NE: "↗", W: "←", N: "↑", NW: "↖", SW: "↙" };
  var LISTS = ["words", "clues", "lengths", "hidden"];
  var FILLERS = ["random", "words"];
  var CROSSES = ["allow", "prefer"];
  var KEYS = ["none", "end", "page"];
  var INKS = ["color", "bw"];
  var PAPERS = ["letter", "a4"];
  var LIMITS = {
    rows: [6, 25], cols: [6, 25], words: [4, 40], sheets: [1, 100], len: [3, 20],
    title: 60, mine: 40, mineWord: 30, clue: 60, mineText: 4000, large: 15, largeWords: 30,
  };
  var MIN_LEN = LIMITS.len[0], MAX_LEN = LIMITS.len[1];
  var ALL8 = DIRS.slice();
  var PRESETS = {
    easy: { rows: 10, cols: 10, words: 8, dirs: ["E", "S"], list: "words", filler: "random", cross: "allow", levels: [1] },
    medium: { rows: 13, cols: 13, words: 12, dirs: ["E", "S", "SE", "NE"], list: "words", filler: "random", cross: "allow", levels: [1, 2] },
    hard: { rows: 16, cols: 16, words: 16, dirs: ALL8, list: "words", filler: "words", cross: "prefer", levels: [1, 2, 3] },
    expert: { rows: 20, cols: 20, words: 22, dirs: ALL8, list: "clues", filler: "words", cross: "prefer", levels: [2, 3] },
  };
  var DEFAULTS = {
    lang: "en", level: "medium", off: [], rows: 13, cols: 13, words: 12, dirs: ["E", "S", "SE", "NE"], list: "words",
    filler: "random", cross: "allow", levels: [1, 2], mine: "", only: false, title: "", intro: "", name: true, art: true,
    info: true, infoAlways: false, sheets: 10, same: false, code: "", key: "end", paper: "letter", orient: "portrait", ink: "color",
    large: false,
  };
  // layouts tried for a sheet (the first that places every word wins), and how many times the filler of a failing
  // find is drawn again before a layout is given up
  var TRIES = 12, FILL_TRIES = 300;
  // the letters of the random filler, each as often as it comes in the language's words (rounded; every letter at
  // least once): an English grid is not full of Q, X and Z, a Spanish one has its Ñ
  var FREQ = {
    en: "EEEEEEEEEEEEETTTTTTTTTAAAAAAAAOOOOOOOOIIIIIIINNNNNNNSSSSSSHHHHHHRRRRRRDDDDLLLLCCCUUUMMWWFFGGYYPPBBVKJXQZ",
    es: "EEEEEEEEEEEEEEAAAAAAAAAAAAOOOOOOOOOSSSSSSSSRRRRRRRNNNNNNNIIIIIIDDDDDDLLLLLCCCCCTTTTTUUUUMMMPPPBGVYQHFZJÑXKW",
  };
  // the answer key: a key's letters at least MIN_PT (GVGames.MIN_PT) — the letter is LETTER of its square
  var LETTER = 0.62, LETTER_LARGE = 0.7;
  // a letter's baseline this much of its size under its square's middle: a capital looks centred in its square
  // (about half a capital's height — 0.73 of the size in Inter, the sheets' font)
  var DROP = 0.36;
  // a key page (inches): its head and foot, the gap between keys, each key's caption line
  var KEY_HEAD = 0.62, KEY_FOOT = 0.32, KEY_GAP = 0.3, KEY_CAP = 0.26;
  // (Large print's head is taller — its title 26 pt, its line 13 pt: about 0.24 in more, measured in Chrome; counted
  // since round 44, when the strip under the keys left them no slack for it: 7.3 pt planned printed at 6.9)
  var KEY_HEAD_LARGE = 0.88;
  // ROOM — a puzzle's list must leave its grid room on ONE page: the list's lines at the list's smallest size
  // (LIST_MIN pt; the builder's fitting starts bigger and comes down: word-search.js SIZES), in columns under the grid or
  // in one column beside it, as areas/word-search.css lays them out (LIST_COL: the columns' width, --list-col; LIST_W:
  // the column beside the grid, --list-w — the same numbers), the page's other parts as tall as they come out in
  // Chrome (inches: the name line, the small print …) and the head worked out from the sheet's own title and
  // instructions (their lines beside the grapes: two of the instructions' at most, GVGamesUI.twoLines), less the
  // Meetings & contact strip's box (stripPlan: across the page over the small print; in landscape also under the grid, or
  // under the list beside it — that column as wide as the grid leaves it: SIDE_W at most, Large print SIDE_W_LARGE). A sheet
  // whose grid would get squares under ROOM.floor pt letters loses its last words until it fits (why "room"). A line's
  // width: its characters' (WIDTH, in ems — Inter's, measured in Chrome: a space, a small letter, a capital, a digit
  // or a sign), the list of words in capitals (text-transform); a line that does not fit whole takes ROOM.wrap more
  // (the room a line break leaves at a line's end); a clue's lines are ROOM.indent narrower (its bullet).
  var WIDTH = { space: 0.28, lower: 0.52, upper: 0.67, digit: 0.6, other: 0.36, blank: 0.46 };
  var LIST_MIN = 8, LIST_MIN_LARGE = 12;
  var LIST_COL = { words: 1.45, clues: 3.15, lengths: 2 }, LIST_COL_LARGE = { words: 2.2, clues: 3.5, lengths: 2.2 };
  var LIST_W = { words: 2.3, clues: 3.2, lengths: 2.5 }, LIST_W_LARGE = { words: 2.8, clues: 3.6, lengths: 2.8 };
  // (Large print's column may be wider: its strip is taller, its list's letters bigger — in a 3.4 in column (clues: 3.6)
  // neither Medium's list at 16 pt nor Expert's clues left room for the strip under them, and the strip went under the
  // grid, which then printed a quarter smaller; as wide as the grid leaves it, they have room)
  var SIDE_W = 3.4, SIDE_W_LARGE = 4.4;
  var ROOM = {
    line: 1.25, itemPt: 2.2, listHead: 0.21, listHeadLarge: 0.26, colGap: 0.24, bodyGap: 0.16, indent: 0.9, wrap: 1.08,
    // the head (inches): its title (TITLE_PT, display letters about TITLE_EM wider than the list's), its instructions
    // (INTRO_PT; INTRO_CHARS characters when the level's own: the longest of them, in Spanish), its line and padding
    titlePt: 20, titlePtLarge: 26, titleEm: 1.12, introPt: 10, introPtLarge: 13, introChars: 165, headPad: 0.21, logo: 0.56,
    name: 0.35, foot: 0.3, footLarge: 0.32, top: 0.12, floor: 7.4, floorLarge: 9,
    // the list's biggest size (word-search.js SIZES): with it, the strip under the list may be Large print's
    listTop: 11,
  };
  // the link: its marker (an address with ws=… holds this game's settings) and each setting's name in it
  var LINK = { lang: "lang", level: "level", off: "off", rows: "rows", cols: "cols", words: "words", dirs: "dirs",
    list: "list", filler: "filler", cross: "cross", levels: "levels", mine: "mine", only: "only", title: "title",
    intro: "intro", name: "name", art: "art", info: "info", sheets: "sheets", same: "same", code: "code", key: "key",
    paper: "paper", orient: "orient", ink: "ink", large: "large" };

  // BLOCKED — words no filler letter may help to spell, in any direction: rude words and slurs in English and Spanish,
  // and drinking and drug words (an AA sheet: the drinks, the slang for them — chela, peda, pisto, birra, mota —,
  // drink, shot, beber, bebida, copa). Everyday words that only sometimes mean a drink or a drug (pot, bar, coke,
  // coca, high, crack) are not on it: they would block ordinary words. Kept here with every letter moved one on
  // (A → B … Z → A; Ñ as it is), so the file never reads as such a list; decoded once at load (BLOCKED).
  var SHIFTED = "btt bstf dvou dpdl ejdl gvdl tiju qjtt uju ujut tmvu xipsf cjudi gbh gbhhpu ojhhfs ojhhb sfubse ljlf " +
    "tqjd dijol ebno ifmm dsbq qpso tfy obaj cffs xjof cppaf wpelb xijtlz xijtlfz ufrvjmb esvol hjo svn " +
    "epqf xffe nfui esvht qvub qvup njfseb dvmp dpÑp wfshb qfoefkp dbcspo dijohb kpefs kpejep nbnpo " +
    "qjodif qpmmb nbsjdpo apssb dbhbs ufub dbdb qfep dfswfab wjop usbhp cpssbdip spo esphb nbsjivbob " +
    "bmf mbhfs lfh esjol esjolt tipu esvh mte cfcfs cfcjeb dpqb difmb qfeb qjtup cjssb cpssbdib npub";
  function unshift(w) {
    var out = "";
    for (var i = 0; i < w.length; i++) {
      var ch = w.charAt(i).toUpperCase();
      if (ch >= "A" && ch <= "Z") ch = ch === "A" ? "Z" : String.fromCharCode(ch.charCodeAt(0) - 1);
      out += ch;
    }
    return out;
  }
  var BLOCKED = (function () {
    var seen = {}, out = [];
    SHIFTED.split(" ").forEach(function (w) {
      var u = unshift(w);
      if (u && !seen[u]) { seen[u] = 1; out.push(u); }
    });
    return out;
  })();

  /* ------------------------------------------------------------------ values */
  var isMap = G.isMap;
  function has(o, k) { return !!o && Object.prototype.hasOwnProperty.call(o, k); }
  function copy(v) { return JSON.parse(JSON.stringify(v)); }
  function r3(n) { return Math.round(n * 1000) / 1000; }
  function isStr(v) { return typeof v === "string"; }
  /** A list of ids from a setting (an array, one string, "a,b"): lowercase a–z, 0–9 and dashes, each once. */
  function idList(v, max) {
    var raw = Array.isArray(v) ? v : isStr(v) ? (v ? v.split(",") : []) : null;
    if (!raw) return null;
    var out = [];
    for (var i = 0; i < raw.length && out.length < max; i++) {
      var x = G.str(raw[i]).trim().toLowerCase();
      if (/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(x) && x.length <= 32 && out.indexOf(x) < 0) out.push(x);
    }
    return out;
  }
  /** The directions of a setting, in DIRS order, each once — null when none of them is one. */
  function dirList(v) {
    var raw = Array.isArray(v) ? v : isStr(v) ? v.split(",") : null;
    if (!raw) return null;
    var want = {};
    raw.forEach(function (x) { var d = G.str(x).trim().toUpperCase(); if (has(STEP, d)) want[d] = 1; });
    var out = DIRS.filter(function (d) { return want[d]; });
    return out.length ? out : null;
  }
  /** The word levels of a setting (1–3, in order, each once) — null when none is one. */
  function levelList(v) {
    var raw = Array.isArray(v) ? v : isStr(v) || typeof v === "number" ? String(v).split(",") : null;
    if (!raw) return null;
    var out = [];
    [1, 2, 3].forEach(function (n) {
      for (var i = 0; i < raw.length; i++) if (G.int(raw[i], 0, 9, 0) === n && out.indexOf(n) < 0) out.push(n);
    });
    return out.length ? out : null;
  }

  /* ------------------------------------------------------------------ the settings */
  /** One source's values put on s, each checked (a wrong one leaves s's). */
  function put(s, src) {
    if (!isMap(src)) return;
    if (has(src, "lang")) s.lang = G.oneOf(src.lang, LANGS, s.lang);
    if (has(src, "level")) s.level = G.oneOf(src.level, LEVELS, s.level);
    if (has(src, "off")) { var off = idList(src.off, 64); if (off) s.off = off; }
    if (has(src, "rows")) s.rows = G.int(src.rows, LIMITS.rows[0], LIMITS.rows[1], s.rows);
    if (has(src, "cols")) s.cols = G.int(src.cols, LIMITS.cols[0], LIMITS.cols[1], s.cols);
    if (has(src, "words")) s.words = G.int(src.words, LIMITS.words[0], LIMITS.words[1], s.words);
    if (has(src, "dirs")) s.dirs = dirList(src.dirs) || s.dirs;
    if (has(src, "list")) s.list = G.oneOf(src.list, LISTS, s.list);
    if (has(src, "filler")) s.filler = G.oneOf(src.filler, FILLERS, s.filler);
    if (has(src, "cross")) s.cross = G.oneOf(src.cross, CROSSES, s.cross);
    if (has(src, "levels")) s.levels = levelList(src.levels) || s.levels;
    if (has(src, "mine") && (isStr(src.mine) || Array.isArray(src.mine))) {
      // (a list: a link's "mine" that had a comma in a line came back in pieces — joined again)
      s.mine = G.text(Array.isArray(src.mine) ? src.mine.join(",") : src.mine, LIMITS.mineText, true);
    }
    if (has(src, "only")) s.only = G.bool(src.only, s.only);
    if (has(src, "title")) s.title = G.text(Array.isArray(src.title) ? src.title.join(",") : src.title, LIMITS.title);
    if (has(src, "intro")) s.intro = G.introText(Array.isArray(src.intro) ? src.intro.join(",") : src.intro);
    if (has(src, "name")) s.name = G.bool(src.name, s.name);
    if (has(src, "art")) s.art = G.bool(src.art, s.art);
    if (has(src, "info")) s.info = G.bool(src.info, s.info);
    if (has(src, "sheets")) s.sheets = G.int(src.sheets, LIMITS.sheets[0], LIMITS.sheets[1], s.sheets);
    if (has(src, "same")) s.same = G.bool(src.same, s.same);
    if (has(src, "code")) { var c = G.cleanCode(src.code); if (c || src.code === "") s.code = c; }
    if (has(src, "key")) s.key = G.oneOf(src.key, KEYS, s.key);
    if (has(src, "paper")) s.paper = G.oneOf(src.paper, PAPERS, s.paper);
    if (has(src, "orient")) s.orient = G.oneOf(src.orient, G.ORIENTS, s.orient);
    if (has(src, "ink")) s.ink = G.oneOf(src.ink, INKS, s.ink);
    if (has(src, "large")) s.large = G.bool(src.large, s.large);
  }
  /** Any settings → safe ones (see THE SETTINGS at the top). Never throws. */
  function normalize(raw, base) {
    var s = copy(DEFAULTS);
    try { put(s, base); } catch (e) { /* (a broken base: the defaults) */ }
    try { put(s, raw); } catch (e) { /* (what was put before stays) */ }
    // (the owner's rule, from the page — never from a link: GVGames.infoAlways)
    s.infoAlways = G.infoAlways(raw, base);
    if (s.infoAlways) s.info = true;
    return s;
  }
  /** The longest word a grid of rows × cols takes in those directions. */
  function fitLen(rows, cols, dirs) {
    var n = 0;
    (dirs || []).forEach(function (d) {
      var st = STEP[d];
      if (!st) return;
      var m = st[0] && st[1] ? Math.min(rows, cols) : st[0] ? rows : cols;
      if (m > n) n = m;
    });
    return Math.min(n, MAX_LEN);
  }
  /** What the sheets are made with (see THE SETTINGS). */
  function plan(s) {
    var p;
    if (s.level === "custom" || !has(PRESETS, s.level)) {
      p = { rows: s.rows, cols: s.cols, words: s.words, dirs: s.dirs.slice(), list: s.list, filler: s.filler, cross: s.cross, levels: s.levels.slice() };
    } else {
      p = copy(PRESETS[s.level]);
      if (s.level === "expert") p.list = s.list === "lengths" ? "lengths" : "clues";
    }
    if (s.large) {
      var R = Math.min(p.rows, LIMITS.large), C = Math.min(p.cols, LIMITS.large);
      if (R !== p.rows || C !== p.cols) p.words = Math.max(LIMITS.words[0], Math.round(p.words * (R * C) / (p.rows * p.cols)));
      p.rows = R;
      p.cols = C;
      p.words = Math.min(p.words, LIMITS.largeWords);
    }
    p.maxLen = fitLen(p.rows, p.cols, p.dirs);
    return p;
  }

  /* ------------------------------------------------------------------ the words */
  function letters(word, lang) { return G.letters(word, lang === "es" ? "es" : "en"); }
  function reversed(s) { return s.split("").reverse().join(""); }
  /** a's letters inside b's, forwards or backwards (ART in HEART, TRA in HEART read backwards) — a word inside
   *  another on a sheet would be found twice. */
  function inside(a, b) { return a.length <= b.length && (b.indexOf(a) >= 0 || reversed(b).indexOf(a) >= 0); }
  /** The words a sheet may draw from the list (see THE POOL). */
  function pool(items, s, p) {
    p = p || plan(s);
    var L = s.lang, out = [], seen = {};
    (Array.isArray(items) ? items : []).forEach(function (it) {
      if (!isMap(it) || !isStr(it.id) || !it.id) return;
      var w = G.str(it[L]).trim();
      if (!w) return;
      if (s.off.indexOf(it.theme) >= 0) return;
      if (p.levels.indexOf(it.level) < 0) return;
      var lt = letters(w, L);
      if (lt.length < MIN_LEN || lt.length > p.maxLen || has(seen, lt)) return;
      seen[lt] = 1;
      out.push({ id: it.id, word: w, letters: lt, clue: G.str(isMap(it.hint) ? it.hint[L] : "").trim(), theme: G.str(it.theme), level: it.level });
    });
    return out;
  }
  /** Each theme's words for these settings, as if it were on: { <theme>: n }. */
  function themeCounts(items, s) {
    var on = copy(s);
    on.off = [];
    var out = {};
    pool(items, on).forEach(function (w) { out[w.theme] = (out[w.theme] || 0) + 1; });
    return out;
  }
  /** Your own words (s.mine): { words: [{ id, word, letters, clue, custom }], bad: [{ line, word, why, n, max }] }. A
   *  word is measured whole (a 34-letter word "has 34 letters"); one too long for the grid is named cut to
   *  LIMITS.mineWord characters with "…". */
  function mineWords(s, p) {
    p = p || plan(s);
    var out = [], bad = [], seen = {};
    var lines = G.str(s.mine).split("\n");
    for (var i = 0; i < lines.length; i++) {
      var line = lines[i].replace(/\s+/g, " ").trim();
      if (!line) continue;
      var at = line.indexOf("|");
      var whole = G.text(at >= 0 ? line.slice(0, at) : line, LIMITS.mineText).trim();
      var word = G.text(whole, LIMITS.mineWord).trim();
      var clue = at >= 0 ? G.text(line.slice(at + 1), LIMITS.clue).trim() : "";
      if (!word) continue;
      if (out.length >= LIMITS.mine) { bad.push({ line: i + 1, word: word, why: "many", n: 0, max: LIMITS.mine }); continue; }
      var all = letters(whole, s.lang);
      if (all.length > p.maxLen) {
        bad.push({ line: i + 1, word: word === whole ? word : word + "…", why: "long", n: all.length, max: p.maxLen });
        continue;
      }
      // (a word that fits the grid but is longer than LIMITS.mineWord characters — spaces and signs, mostly — is cut
      // there, and the grid hides the letters the list shows)
      var lt = letters(word, s.lang);
      if (lt.length < MIN_LEN) bad.push({ line: i + 1, word: word, why: "short", n: lt.length, max: MIN_LEN });
      else if (has(seen, lt)) bad.push({ line: i + 1, word: word, why: "twice", n: lt.length, max: p.maxLen });
      else {
        seen[lt] = 1;
        out.push({ id: "mine-" + (out.length + 1), word: word, letters: lt, clue: clue, custom: true });
      }
    }
    return { words: out, bad: bad };
  }
  /** Your own words a sheet hides (the same on every sheet): mineWords' words without the ones inside another of yours
   *  (ART in HEART: left out, "inside") → { words, dropped: [{ word, why: "inside", other }] }. */
  function ownWords(s, p) {
    var chosen = [], dropped = [];
    mineWords(s, p).words.forEach(function (w) {
      for (var i = 0; i < chosen.length; i++) {
        var c = chosen[i];
        if (inside(w.letters, c.letters)) { dropped.push({ word: w.word, why: "inside", other: c.word }); return; }
        if (inside(c.letters, w.letters)) {
          dropped.push({ word: c.word, why: "inside", other: w.word });
          chosen.splice(i, 1);
          i--;
        }
      }
      chosen.push(w);
    });
    return { words: chosen, dropped: dropped };
  }
  /** The words of one sheet: your own, then the pool's in a seeded order (see A SHEET, step 1). */
  function chooseWords(items, s, p, rand) {
    var own = ownWords(s, p);
    var chosen = own.words.slice(), dropped = own.dropped.slice();
    var short = 0;
    if (!s.only) {
      var need = p.words - chosen.length;
      if (need > 0) {
        var order = G.shuffle(pool(items, s, p), rand);
        for (var k = 0; k < order.length && need > 0; k++) {
          var w = order[k], clash = false;
          for (var j = 0; j < chosen.length && !clash; j++) {
            if (inside(w.letters, chosen[j].letters) || inside(chosen[j].letters, w.letters)) clash = true;
          }
          if (clash) continue;
          chosen.push({ id: w.id, word: w.word, letters: w.letters, clue: w.clue, custom: false });
          need--;
        }
        short = need;
      }
    }
    return { words: chosen, dropped: dropped, short: short };
  }
  /** How many words these settings have for a sheet (the builder's "22 words to choose from" and its "Only 14 words
   *  for 22"): { mine (your own words a sheet hides: ownWords), list (the pool's words that can go with them — none
   *  with "only my words" —: not your own word again, not inside one of yours or around one, and not inside another
   *  word of the pool: VID next to VIDAS, which a sheet never hides together — so the longer one counts), total,
   *  need (the plan's words; 1 with "only my words") }. A sheet may still come out a word or two short when its draw
   *  takes the shorter word first (VID, then neither VIDAS nor DIVERSION): its `short` says so. */
  function supply(items, s, p) {
    p = p || plan(s);
    var mine = ownWords(s, p).words, list = 0;
    if (!s.only) {
      var words = pool(items, s, p);
      words.forEach(function (w, i) {
        for (var m = 0; m < mine.length; m++) if (inside(w.letters, mine[m].letters) || inside(mine[m].letters, w.letters)) return;
        for (var j = 0; j < words.length; j++) {
          var o = words[j];
          if (j === i || !inside(w.letters, o.letters)) continue;
          // (inside a longer word; of two words that read each other backwards, POTS and STOP, the first counts)
          if (o.letters.length > w.letters.length || j < i) return;
        }
        list++;
      });
    }
    return { mine: mine.length, list: list, total: mine.length + list, need: s.only ? 1 : p.words };
  }

  /* ------------------------------------------------------------------ finding words in a grid */
  /** A trie of words (their letters): { ch: node, $: [word indexes] } — nodes without a prototype (a letter is looked
   *  up straight, n[ch]: the checks walk it a few hundred thousand times a sheet). */
  function trieOf(list) {
    var t = Object.create(null);
    list.forEach(function (w, i) {
      var n = t;
      for (var k = 0; k < w.length; k++) {
        var ch = w.charAt(k);
        n = n[ch] || (n[ch] = Object.create(null));
      }
      (n.$ = n.$ || []).push(i);
    });
    return t;
  }
  // the eight steps as [row, col] pairs, in DIRS order
  var STEPS = DIRS.map(function (d) { return STEP[d]; });
  /** Every find of the trie's words in the grid (cells: an array of letters, rows × cols): [{ w (its index), cells }],
   *  each place once (a palindrome read backwards is the same place). */
  function findAll(cells, rows, cols, trie) {
    var out = [], seen = Object.create(null);
    for (var r = 0; r < rows; r++) {
      for (var c = 0; c < cols; c++) {
        var first = trie[cells[r * cols + c]];
        if (!first) continue;
        for (var di = 0; di < 8; di++) {
          var st = STEPS[di], n = trie, rr = r, cc = c, path = [];
          while (rr >= 0 && rr < rows && cc >= 0 && cc < cols) {
            var ch = cells[rr * cols + cc];
            n = ch ? n[ch] : null;
            if (!n) break;
            path.push(rr * cols + cc);
            if (n.$) {
              for (var q = 0; q < n.$.length; q++) {
                var key = n.$[q] + ":" + path.slice().sort(function (a, b) { return a - b; }).join(",");
                if (!seen[key]) { seen[key] = 1; out.push({ w: n.$[q], cells: path.slice() }); }
              }
            }
            rr += st[0];
            cc += st[1];
          }
        }
      }
    }
    return out;
  }
  /** Every place a word reads in a grid (its rows as strings, or one array of rows × cols letters): [[cell indexes]],
   *  in all 8 directions, each place once. */
  function find(grid, rows, cols, word) {
    var cells = Array.isArray(grid) && grid.length === rows * cols ? grid : gridCells(Array.isArray(grid) ? grid : []);
    return findAll(cells, rows, cols, trieOf([G.str(word)])).map(function (f) { return f.cells; });
  }
  function gridCells(rowsOfLetters) {
    var out = [];
    rowsOfLetters.forEach(function (row) { for (var i = 0; i < row.length; i++) out.push(row.charAt(i)); });
    return out;
  }

  /* ------------------------------------------------------------------ the layout */
  /** One try: the words placed longest first (see A SHEET, step 2) → { cells, owner, placed, dropped }. */
  function layout(words, p, rand) {
    var R = p.rows, C = p.cols, N = R * C;
    var cells = [], owner = [];
    for (var i = 0; i < N; i++) { cells.push(""); owner.push(null); }
    var placed = [], dropped = [];
    var dirIx = p.dirs.map(function (d) { return DIRS.indexOf(d); });
    words.forEach(function (w) {
      // every place the word fits, as one number each: (r × C + c) × 8 + its direction in DIRS
      var lt = w.letters, len = lt.length, best = [], top = -1;
      for (var di = 0; di < dirIx.length; di++) {
        var dx = dirIx[di], dr = STEPS[dx][0], dc = STEPS[dx][1];
        for (var r = 0; r < R; r++) {
          var r2 = r + dr * (len - 1);
          if (r2 < 0 || r2 >= R) continue;
          for (var c = 0; c < C; c++) {
            var c2 = c + dc * (len - 1);
            if (c2 < 0 || c2 >= C) continue;
            var ok = true, cross = 0, fresh = 0, met = null;
            for (var k = 0; k < len; k++) {
              var at = (r + dr * k) * C + (c + dc * k), ch = cells[at];
              if (ch === "") { fresh++; continue; }
              if (ch !== lt.charAt(k)) { ok = false; break; }
              cross++;
              // (never along the same line as another word on more than one square: a word met twice)
              var ow = owner[at];
              if (!met) met = [];
              for (var o = 0; o < ow.length; o++) {
                if (met.indexOf(ow[o]) >= 0) { ok = false; break; }
                met.push(ow[o]);
              }
              if (!ok) break;
            }
            if (!ok || !fresh) continue;
            var score = p.cross === "prefer" ? cross : 0;
            if (score > top) { top = score; best = [(r * C + c) * 8 + dx]; }
            else if (score === top) best.push((r * C + c) * 8 + dx);
          }
        }
      }
      if (!best.length) { dropped.push(w); return; }
      var pick = best[G.randInt(rand, 0, best.length - 1)];
      var pd = DIRS[pick % 8], pos = Math.floor(pick / 8), pr = Math.floor(pos / C), pc = pos % C, idx = placed.length;
      for (var k2 = 0; k2 < len; k2++) {
        var at2 = (pr + STEP[pd][0] * k2) * C + (pc + STEP[pd][1] * k2);
        cells[at2] = lt.charAt(k2);
        owner[at2] = (owner[at2] || []).concat([idx]);
      }
      placed.push({ id: w.id, word: w.word, letters: lt, clue: w.clue || "", custom: !!w.custom, r: pr, c: pc, d: pd, len: len });
    });
    return { cells: cells, owner: owner, placed: placed, dropped: dropped };
  }
  /** The squares of a placed word. */
  function pathOf(w, cols) {
    var out = [], st = STEP[w.d];
    for (var k = 0; k < w.len; k++) out.push((w.r + st[0] * k) * cols + (w.c + st[1] * k));
    return out;
  }
  /** The filler's letters: the language's (FREQ) or the hidden words' own (filler "words"). */
  function alphabetOf(placed, lang, filler) {
    if (filler === "words") {
      var a = placed.map(function (w) { return w.letters; }).join("");
      if (a.length) return a;
    }
    return FREQ[lang] || FREQ.en;
  }
  /** Steps 3 and 4: the filler, then the checks until none fails (see A SHEET). Changes lay; false when it gave up. */
  function fillAndCheck(lay, p, lang, rand) {
    var R = p.rows, C = p.cols, cells = lay.cells, filler = [];
    var abc = alphabetOf(lay.placed, lang, p.filler);
    var draw = function (at) { cells[at] = abc.charAt(G.randInt(rand, 0, abc.length - 1)); };
    for (var i = 0; i < cells.length; i++) {
      filler.push(cells[i] === "");
      if (filler[i]) draw(i);
    }
    // what is looked for (the hidden words, then BLOCKED) and each hidden word's own squares — again only after a word
    // is taken out
    var hidden, trie, own;
    var know = function () {
      hidden = lay.placed.map(function (w) { return w.letters; });
      trie = trieOf(hidden.concat(BLOCKED));
      own = lay.placed.map(function (w) { var o = {}; pathOf(w, C).forEach(function (x) { o[x] = 1; }); return o; });
    };
    know();
    for (var t = 0; t < FILL_TRIES; t++) {
      // (half way, a filler of the words' own letters that keeps spelling them takes every letter instead)
      if (t === FILL_TRIES >> 1) abc = FREQ[lang] || FREQ.en;
      var redo = {}, stuck = null, bad = false;
      findAll(cells, R, C, trie).forEach(function (f) {
        var inOwn = function (wi) { return f.cells.every(function (x) { return own[wi][x]; }); };
        if (f.w < hidden.length) {
          if (inOwn(f.w) && f.cells.length === lay.placed[f.w].len) return;        // the word where it was placed
        } else {
          // a blocked word inside one hidden word's own squares is that word's (ASS in ASSEMBLY)
          for (var wi = 0; wi < own.length; wi++) if (inOwn(wi)) return;
        }
        bad = true;
        var free = f.cells.filter(function (x) { return filler[x]; });
        if (free.length) free.forEach(function (x) { redo[x] = 1; });
        else if (!stuck) stuck = f;
      });
      if (!bad) return true;
      if (stuck) {
        // only the words' own squares: the last of those words out ("fit") — the list's before yours —, its own squares
        // filler again
        var last = -1, lastOwn = -1;
        stuck.cells.forEach(function (x) {
          (lay.owner[x] || []).forEach(function (o) {
            if (lay.placed[o].custom) { if (o > lastOwn) lastOwn = o; } else if (o > last) last = o;
          });
        });
        if (last < 0) last = lastOwn;
        if (last < 0) return false;
        var gone = lay.placed[last];
        pathOf(gone, C).forEach(function (x) {
          var rest = (lay.owner[x] || []).filter(function (o) { return o !== last; });
          if (!rest.length) { filler[x] = true; redo[x] = 1; }
        });
        lay.placed.splice(last, 1);
        lay.dropped.push({ id: gone.id, word: gone.word, letters: gone.letters, clue: gone.clue, custom: gone.custom });
        lay.owner = lay.owner.map(function (ow) {
          if (!ow) return ow;
          var n = ow.filter(function (o) { return o !== last; }).map(function (o) { return o > last ? o - 1 : o; });
          return n.length ? n : null;
        });
        know();
      }
      Object.keys(redo).forEach(function (x) { draw(+x); });
    }
    return false;
  }

  /* ------------------------------------------------------------------ the list */
  // the list's order: alphabetical (Ñ after N), by length for "lengths", by clue for "clues"
  function sortKey(s) { return G.str(s).replace(/Ñ/g, "N\u007f"); }
  function cmp(a, b) { return a < b ? -1 : a > b ? 1 : 0; }
  function foldKey(s) { return sortKey(letters(s, "es")); }
  function ordered(words, mode) {
    var a = words.slice();
    a.sort(function (x, y) {
      if (mode === "lengths") return y.len - x.len || cmp(sortKey(x.letters), sortKey(y.letters));
      if (mode === "clues") {
        var cx = x.clue ? foldKey(x.clue) : "￿" + sortKey(x.letters), cy = y.clue ? foldKey(y.clue) : "￿" + sortKey(y.letters);
        return cmp(cx, cy) || cmp(sortKey(x.letters), sortKey(y.letters));
      }
      return cmp(sortKey(x.letters), sortKey(y.letters)) || cmp(x.word, y.word);
    });
    return a;
  }
  /** "_ _ _  _ _ _ _": one "_" a letter, no-break spaces between them (a word's blanks never split over two lines), an
   *  em space between a phrase's words (wider, and where a long phrase may go on to the next line). */
  function lengthsOf(word, lang) {
    return G.str(word).split(/[\s\-–—/]+/).map(function (part) {
      var n = letters(part, lang).length;
      return n ? new Array(n + 1).join("_ ").slice(0, -1) : "";
    }).filter(Boolean).join(" ");
  }
  /** A word's letters a word of the phrase: "(8)", "(3, 4)". */
  function enumOf(word, lang) {
    var parts = G.str(word).split(/[\s\-–—/]+/).map(function (x) { return letters(x, lang).length; }).filter(Boolean);
    return "(" + parts.join(", ") + ")";
  }
  /** A word's line in the list: { text, len } (see A SHEET). */
  function listEntry(w, mode, lang) {
    var text = w.word;
    if (mode === "clues") text = w.clue ? w.clue + " " + enumOf(w.word, lang) : lengthsOf(w.word, lang);
    else if (mode === "lengths") text = lengthsOf(w.word, lang);
    return { text: text, len: w.len };
  }

  /* ------------------------------------------------------------------ room on the page */
  /** A line's width in ems (WIDTH). */
  function emsOf(t) {
    var w = 0;
    for (var i = 0; i < t.length; i++) {
      var ch = t.charAt(i);
      w += ch === " " || ch === "\u00a0" || ch === "\u2003" ? (ch === "\u2003" ? 1 : WIDTH.space) : ch === "_" ? WIDTH.blank
        : /[a-zñáéíóúü]/.test(ch) ? WIDTH.lower : /[A-ZÑÁÉÍÓÚÜ]/.test(ch) ? WIDTH.upper : /[0-9]/.test(ch) ? WIDTH.digit : WIDTH.other;
    }
    return w;
  }
  /** The height (inches) a page leaves its body, the head's title and instructions on the lines they take (tLines,
   *  iLines: the estimate's, or 1 and 1: the most it can leave). */
  function bodyHeight(s, tLines, iLines) {
    var large = !!s.large, tpt = large ? ROOM.titlePtLarge : ROOM.titlePt, ipt = large ? ROOM.introPtLarge : ROOM.introPt;
    var head = (tpt * 1.1 * tLines + ipt * 1.35 * iLines) / 72 + ROOM.headPad;
    return G.sheetBox(s.paper, s.orient).area.h - head - (s.name ? ROOM.name : 0) - (large ? ROOM.footLarge : ROOM.foot) - ROOM.top;
  }
  /** …as the estimate has it: the title's and the instructions' lines in the room beside the grapes. */
  function leastBody(s) {
    var large = !!s.large, tw = (G.sheetBox(s.paper, s.orient).area.w - (s.art ? ROOM.logo : 0)) * 72;
    var tpt = large ? ROOM.titlePtLarge : ROOM.titlePt, ipt = large ? ROOM.introPtLarge : ROOM.introPt;
    var title = G.str(s.title).trim() || "Sopa de letras de La Viña";
    var intro = G.introLines(s.intro) || new Array(ROOM.introChars + 1).join("n");
    var tLines = Math.max(1, Math.ceil(emsOf(title) * ROOM.titleEm * ROOM.wrap / (tw / tpt)));
    // (two lines of instructions at most, whatever is typed: GVGamesUI.twoLines)
    var iLines = Math.min(2, Math.max(intro.indexOf("\n") >= 0 ? 2 : 1, Math.ceil(emsOf(intro) * ROOM.wrap / (tw / ipt))));
    return bodyHeight(s, tLines, iLines);
  }
  /** The height of a list of these lines (texts) at pt in one column w inches wide, or in k of them. */
  function listIn(mode, texts, pt, w, k, large) {
    var room = w * 72 / pt - (mode === "clues" ? ROOM.indent : 0), n = 0;
    texts.forEach(function (t) {
      var e = emsOf(mode === "words" ? G.str(t).toUpperCase() : t);
      n += e <= room ? 1 : Math.ceil(e * ROOM.wrap / room);
    });
    return (large ? ROOM.listHeadLarge : ROOM.listHead) + (Math.ceil(n / k) + (k > 1 ? 1 : 0)) * (pt * ROOM.line + ROOM.itemPt) / 72;
  }
  /** The Meetings & contact strip's boxes (GVGames.infoBox): { full (across the page, over the small print) } — and in
   *  landscape, where the list is beside the grid, { side (under the list), left (under the grid) } — each null when the
   *  sheet has none (settings.info off) or no room. mode: the list's (its column's width); size: "normal" or "compact" (a
   *  sheet's `strip`: a full page's is the compact one, before any word is left out — makeRoom). grid: { rows, cols }:
   *  the column of the strip under the list is then as wide as the grid leaves it (it is as tall as the page there, so
   *  this takes nothing off it), SIDE_W at most (Large print SIDE_W_LARGE). texts: the list's lines: that strip is Large print's on an ordinary sheet
   *  too where they leave it room. */
  function stripPlan(s, mode, size, grid, texts) {
    if (!s.info) return { full: null, side: null, left: null };
    var box = G.sheetBox(s.paper, s.orient), large = !!s.large, compact = size === "compact", W = box.area.w;
    var lw = (large ? LIST_W_LARGE : LIST_W)[mode] || 2.5, land = box.orient === "landscape", sw = lw, side = null;
    var strip = function (w, big, less) { return G.infoBox(w, { large: big, compact: less, lang: s.lang }); };
    if (land) {
      if (grid) sw = Math.max(lw, Math.min(large ? SIDE_W_LARGE : SIDE_W, Math.floor((W - ROOM.colGap - bodyHeight(s, 1, 1) * grid.cols / grid.rows) * 100) / 100));
      // (Large print's own is too tall for a column narrower than INFO.colLarge)
      side = strip(sw, large, compact || (large && sw < G.INFO.colLarge));
      var big = large || compact || sw < G.INFO.colLarge ? null : strip(sw, true, false);
      var listH = mode === "hidden" ? 0 : texts ? listIn(mode, texts, ROOM.listTop, sw, 1, false) : Infinity;
      if (big && listH + big.room <= leastBody(s)) side = big;
    }
    return { full: strip(W, large, compact), side: side, left: land && mode !== "hidden" ? strip(W - lw - ROOM.colGap, large, compact) : null };
  }
  /** The biggest square (inches) a grid of plan p gets on its page beside or under a list of these lines (texts), at
   *  the list's smallest size (see ROOM). */
  function roomCell(s, p, texts, size) {
    var large = !!s.large, mode = p.list;
    var W = G.sheetBox(s.paper, s.orient).area.w;
    var strip = stripPlan(s, mode, size, p, texts), full = strip.full ? strip.full.room : 0;
    var H0 = leastBody(s), H = H0 - full;
    var pt = large ? LIST_MIN_LARGE : LIST_MIN;
    // under the grid: as many columns as fit, each widened to share the width
    var col = (large ? LIST_COL_LARGE : LIST_COL)[mode] || 2;
    var k = Math.max(1, Math.floor((W + ROOM.colGap) / (col + ROOM.colGap)));
    var colW = (W - ROOM.colGap * (k - 1)) / k;
    var below = Math.min(W / p.cols, (H - listIn(mode, texts, pt, colW, k, large) - ROOM.bodyGap) / p.rows);
    // beside it: one column, as tall as the body
    var lw = (large ? LIST_W_LARGE : LIST_W)[mode] || 2.5;
    var listH = listIn(mode, texts, pt, lw, 1, large);
    var beside = listH <= H ? Math.min((W - lw - ROOM.colGap) / p.cols, H / p.rows) : 0;
    // …in landscape the strip goes under the grid there (the list as tall as the page leaves it), or under the list (the
    // grid as tall as that)
    var left = strip.left && listH <= H0 ? Math.min((W - lw - ROOM.colGap) / p.cols, (H0 - strip.left.room) / p.rows) : 0;
    var sw = strip.side ? strip.side.w : lw;
    var under = strip.side && listIn(mode, texts, pt, sw, 1, large) + strip.side.room <= H0 ? Math.min((W - sw - ROOM.colGap) / p.cols, H0 / p.rows) : 0;
    return Math.max(below, beside, left, under, 0);
  }
  /** The words a sheet keeps so that its list leaves the grid room (see ROOM) → { words, strip (the Meetings & contact
   *  strip's size: "normal", or "compact" where the page is too full for that one) }: the last of the list's words left
   *  out ("room") — and when only your own words are left, the last of yours — until the grid's letters keep the floor. */
  function makeRoom(s, p, words, dropped) {
    if (p.list === "hidden") return { words: words, strip: "normal" };
    var floorIn = (s.large ? ROOM.floorLarge : ROOM.floor) / 72 / (s.large ? LETTER_LARGE : LETTER);
    var out = words.slice();
    var texts = function () { return out.map(function (w) { return listEntry({ word: w.word, clue: w.clue, len: w.letters.length }, p.list, s.lang).text; }); };
    var strip = roomCell(s, p, texts(), "normal") >= floorIn ? "normal" : "compact";
    while (out.length > 1 && roomCell(s, p, texts(), strip) < floorIn) {
      var at = -1;
      for (var i = out.length - 1; i >= 0 && at < 0; i--) if (!out[i].custom) at = i;
      if (at < 0) at = out.length - 1;
      dropped.push({ word: out[at].word, why: "room", other: "" });
      out.splice(at, 1);
    }
    return { words: out, strip: strip };
  }

  /* ------------------------------------------------------------------ a sheet */
  /** Sheet index of these settings (see A SHEET). */
  function sheet(items, s, index, opts) {
    var p = (opts && opts.plan) || plan(s);
    var i = Math.max(0, Math.floor(G.num(index)) || 0);
    var n = s.same ? 1 : i + 1;
    var rand = G.rng(G.subSeed(s.code, n));
    var pick = chooseWords(items, s, p, rand);
    var made = makeRoom(s, p, pick.words, pick.dropped), words = made.words;
    // your own words first (they go on every sheet: an empty grid has room for them), then the list's; each longest
    // first (the chosen order breaks a tie: it is already random)
    var order = words.map(function (w, k) { return [w, k]; });
    order.sort(function (a, b) {
      return (b[0].custom ? 1 : 0) - (a[0].custom ? 1 : 0) || b[0].letters.length - a[0].letters.length || a[1] - b[1];
    });
    words = order.map(function (x) { return x[0]; });
    // a layout's words left out: yours count before the list's
    var lost = function (lay) {
      var own = 0;
      lay.dropped.forEach(function (w) { if (w.custom) own++; });
      return own * 1000 + lay.dropped.length;
    };
    var best = null;
    for (var t = 0; t < TRIES; t++) {
      var lay = layout(words, p, rand);
      if (!fillAndCheck(lay, p, s.lang, rand)) continue;
      if (!best || lost(lay) < lost(best)) best = lay;
      if (!best.dropped.length) break;
    }
    if (!best) {
      // (never seen: no try came out clean — the grid without words, every word dropped)
      best = { cells: [], placed: [], dropped: words.slice(), owner: [] };
      for (var k = 0; k < p.rows * p.cols; k++) { best.cells.push(""); best.owner.push(null); }
      fillAndCheck(best, p, s.lang, rand);
    }
    var grid = [];
    for (var r = 0; r < p.rows; r++) grid.push(best.cells.slice(r * p.cols, (r + 1) * p.cols).join(""));
    var dropped = pick.dropped.concat(best.dropped.map(function (w) { return { word: w.word, why: "fit", other: "" }; }));
    return {
      index: i, n: n, code: s.code, lang: s.lang, rows: p.rows, cols: p.cols, dirs: p.dirs.slice(), list: p.list,
      filler: p.filler, grid: grid, words: ordered(best.placed, p.list), dropped: dropped, short: pick.short,
      strip: made.strip,
    };
  }
  /** Every sheet of these settings. */
  function sheets(items, s) {
    var p = plan(s), out = [], first = null;
    for (var i = 0; i < s.sheets; i++) {
      if (s.same && first) {
        var c = copy(first);
        c.index = i;
        out.push(c);
        continue;
      }
      var sh = sheet(items, s, i, { plan: p });
      if (!first) first = sh;
      out.push(sh);
    }
    return out;
  }
  /** The answer key's shapes (see A SHEET). */
  function capsules(sh) {
    return (sh && Array.isArray(sh.words) ? sh.words : []).map(function (w) {
      var st = STEP[w.d];
      return { x1: w.c + 0.5, y1: w.r + 0.5, x2: w.c + st[1] * (w.len - 1) + 0.5, y2: w.r + st[0] * (w.len - 1) + 0.5, len: w.len, d: w.d, word: w.word };
    });
  }
  /** The instructions line (see A SHEET). words: wordsearch.sheet.* of the sheet's language, without the prefix. */
  function howTo(s, words, sh) {
    var typed = G.introLines(s.intro);
    if (typed) return typed;
    var w = isMap(words) ? words : {};
    var p = plan(s);
    var n = sh && Array.isArray(sh.words) ? sh.words.length : p.words;
    var lead = p.list === "hidden" ? G.fmt(w.how_hidden, { n: n }) : p.list === "clues" ? w.how_clues : p.list === "lengths" ? w.how_lengths : w.how_find;
    var d = p.dirs.join(",");
    var dirs = d === "E,S" ? w.dirs_ad : d === "E,S,SE,NE" ? w.dirs_diag : p.dirs.length === 8 ? w.dirs_any
      : G.fmt(w.dirs_some, { arrows: p.dirs.map(function (x) { return ARROWS[x]; }).join(" ") });
    return [G.str(lead), G.str(dirs)].filter(Boolean).join(" ");
  }

  /* ------------------------------------------------------------------ the pages */
  /** The answer keys' page plan (see THE PAGES). */
  function keyPlan(s) {
    var p = plan(s), box = G.sheetBox(s.paper, s.orient), w = box.area.w;
    var land = box.orient === "landscape";
    var tries = s.key === "page" ? [[1, 1]] : [[2, 2], land ? [2, 1] : [1, 2], [1, 1]];
    // the most keys a page at MIN_PT or more, with this strip under them (null: none)
    var most = function (strip) {
      var h = box.area.h - (s.large ? KEY_HEAD_LARGE : KEY_HEAD) - KEY_FOOT - (strip ? strip.room : 0);
      var fit = function (across, down) {
        var sw = (w - KEY_GAP * (across - 1)) / across, sh = (h - KEY_GAP * (down - 1)) / down - KEY_CAP;
        var cell = Math.min(sw / p.cols, sh / p.rows);
        return { per: across * down, across: across, down: down, cell: r3(cell), pt: r3(cell * 72 * (s.large ? LETTER_LARGE : LETTER)), strip: strip };
      };
      for (var i = 0; i < tries.length - 1; i++) {
        var k = fit(tries[i][0], tries[i][1]);
        if (k.pt >= G.MIN_PT) return k;
      }
      return fit(tries[tries.length - 1][0], tries[tries.length - 1][1]);
    };
    if (!s.infoAlways) return most(null);
    var o = { large: !!s.large, lang: s.lang };
    var k = most(G.infoBox(w, o));
    // (final review) where the strip would cost the keys a place on the page (4 → 2: Hard in landscape), its compact
    // form — the shorter lines, as on a puzzle page too full for the normal one — when that keeps them as many as
    // without it: the keys a little smaller, not more pages
    if (k.per < most(null).per) {
      o.compact = true;
      var c = most(G.infoBox(w, o));
      if (c.per > k.per) return c;
    }
    return k;
  }
  /** How many pages these settings print (see THE PAGES). */
  function pagesOf(s) {
    var keys = 0;
    if (s.key !== "none") {
      var n = s.same ? 1 : s.sheets;
      keys = Math.ceil(n / keyPlan(s).per);
    }
    return { puzzles: s.sheets, keys: keys, total: s.sheets + keys };
  }

  /* ------------------------------------------------------------------ the link */
  /** The settings as an address #hash (see THE LINK). */
  function encode(s) {
    var n = normalize(s);
    var obj = { ws: 1, code: n.code, lang: n.lang, level: n.level };
    Object.keys(LINK).forEach(function (k) {
      if (k === "code" || k === "lang" || k === "level") return;
      var v = n[k], d = DEFAULTS[k];
      if (JSON.stringify(v) === JSON.stringify(d)) return;
      // (an empty list still says so: "off=" — every theme on — against a default that has some)
      obj[LINK[k]] = Array.isArray(v) ? (v.length ? v.map(String) : "") : v;
    });
    if (!obj.code) delete obj.code;
    return G.encodeHash(obj);
  }
  /** The part of the settings an address holds (see THE LINK). */
  function decode(hash) {
    var h = G.decodeHash(hash), out = {};
    Object.keys(LINK).forEach(function (k) { if (has(h, LINK[k])) out[k] = h[LINK[k]]; });
    return out;
  }
  /** A link's whole settings, or null (see THE LINK). */
  function fromHash(hash, base) {
    if (!has(G.decodeHash(hash), "ws")) return null;
    return normalize(decode(hash), base);
  }

  root.GVWordSearch = {
    VERSION: VERSION, LANGS: LANGS.slice(), THEMES: THEMES.slice(), LEVELS: LEVELS.slice(), DIRS: DIRS.slice(),
    STEP: copy(STEP), ARROWS: copy(ARROWS), LISTS: LISTS.slice(), FILLERS: FILLERS.slice(), CROSSES: CROSSES.slice(),
    KEYS: KEYS.slice(), INKS: INKS.slice(), LIMITS: copy(LIMITS), MIN_LEN: MIN_LEN, MAX_LEN: MAX_LEN, PRESETS: copy(PRESETS),
    DEFAULTS: copy(DEFAULTS), TRIES: TRIES, FILL_TRIES: FILL_TRIES, FREQ: copy(FREQ), BLOCKED: BLOCKED.slice(),
    LETTER: LETTER, LETTER_LARGE: LETTER_LARGE, DROP: DROP,
    // the settings
    normalize: normalize, plan: plan, fitLen: fitLen,
    // the words
    letters: letters, inside: inside, pool: pool, themeCounts: themeCounts, mineWords: mineWords, ownWords: ownWords, supply: supply,
    // a sheet
    sheet: sheet, sheets: sheets, find: find, capsules: capsules, howTo: howTo, listEntry: listEntry, lengthsOf: lengthsOf,
    // the pages
    keyPlan: keyPlan, pagesOf: pagesOf, roomCell: roomCell, stripPlan: stripPlan, LIST_MIN: LIST_MIN, LIST_MIN_LARGE: LIST_MIN_LARGE,
    LIST_COL: copy(LIST_COL), LIST_COL_LARGE: copy(LIST_COL_LARGE), LIST_W: copy(LIST_W), LIST_W_LARGE: copy(LIST_W_LARGE),
    ROOM: copy(ROOM), WIDTH: copy(WIDTH),
    // the link
    encode: encode, decode: decode, fromHash: fromHash,
  };
})(typeof window !== "undefined" ? window : globalThis);
