/* Three on the Vine / Tres en racimo — the game's logic (Committee › Games: /games/tic-tac-toe/, /es/games/tic-tac-toe/,
   src/pages/games-tic-tac-toe.njk): window.GVTicTacToe. Tic-tac-toe grown on a vine, for 1 player (against the
   computer — never "bot") or 2 players / 2 teams on one screen: grapes (Lucide grape) and vine leaves (leaf) — or
   coffee and books — take turns to get three (on 3 × 3) or four (on 4 × 4 and 5 × 5) in a row. Three twists, each a
   switch, all combinable: QUESTIONS (every empty square hides a question card about Grapevine, La Viña, AA history,
   the books, the Steps, the Traditions, the Concepts, service or something fun: answer it right to grow your piece
   there), HARVEST (each side keeps at most K pieces — K the row length —; growing one more harvests your oldest:
   it is "wilting" on your turn) and the VINEYARD's size (3 × 3, 4 × 4, 5 × 5).
   The browser half — the board, the question dialog, the animations, the scoreboard, storage — is tic-tac-toe.js
   (Alpine "ticTacToe"); the shared game logic is games-core.js (window.GVGames, loaded first: the seeded chance, the
   link, the values); the look is src/assets/css/areas/tic-tac-toe.css (ttt-*); the words src/_i18n/tic-tac-toe.json
   (ttt.*); the question cards content/games/tic-tac-toe.csv (read and checked at build: eleventy/filters/tic-tac-toe.js,
   the `ticTacToe` global). Owner's guide: how-to/tic-tac-toe.md. The UI's own notes: aagrapevine-ops/r52/notes/game-core.md.
   Pure functions, no DOM, no clock, no storage: whatever is random comes in as `rand`, a function giving numbers in
   [0, 1) — in a test GVGames.rng(seed), in the browser randFrom(GVGamesUI.randomUint32) (crypto; never Math.random).
   The same state and the same rand give the same result (the computer too: its thinking is a NODE budget, never a
   clock). A plain script (no imports, no optional chaining or ??, no arrow functions, no let / const: an older phone
   must run it): it defines window.GVTicTacToe (globalThis.GVTicTacToe in Node). The build runs it too
   (eleventy/game-cores.js gameCore, a vm context where games-core.js ran first) for the page's no-JavaScript sample
   board. Tested in Node by tests/test_r52_tic_tac_toe_core.py (the CSV: tests/test_tic_tac_toe_csv.py).

   THE SETTINGS — normalize(raw, base) makes anything (a link, an old memory, junk) a safe settings object; base: a
   partial one put over DEFAULTS first (the /es/ page's { qlang: "es" }). Unknown keys dropped, a wrong value → base's,
   else the default; it never throws. The table SETTINGS drives normalize, encode and decode (a later stage adds rows
   to it — the PRINT stage's paper, cards … — without touching the rest):
     { v: 1,
       players: 1 | 2            1: you against the computer (you are player 0, the computer player 1); 2: two
                                 players or two teams on one screen (default 1)
       ai: "easy" | "medium" | "hard"   the computer's play AND how often it answers a card right (default "medium")
       start: "p1" | "p2" | "alternate" who starts a game (default "alternate": each game the other one — starterOf)
       pieces: "vine" | "table"  grapes & leaves (default) or coffee & books (PIECES: icons, words' keys)
       size: 3 | 4 | 5           the vineyard: 3 × 3 three in a row, 4 × 4 four, 5 × 5 four (SIZES, ROW; default 3)
       questions: true           the Questions twist (default on)
       harvest: false            the Harvest twist (default off)
       qlang: "en" | "es" | "both"  the cards' language, apart from the page's ("both": bilingual cards — only rows
                                 with both languages; default base.qlang, the page's)
       qlevel: "easy" | "medium" | "hard"  the cards' level: easy = level-1 cards, 3 choices; medium = levels 1–2, 3
                                 choices; hard = levels 2–3, 4 choices (QLEVELS, CHOICES; default "easy")
       off: [themes]             the themes switched OFF (THEMES order; default []: all on — a theme is a chip)
       best: 1 | 3 | 5           a series: best of 1, 3 or 5 (default 3)
       names: ["", ""]           the players' own names (first names or team names only: NAME_MAX characters, one
                                 line; "" = the pieces' words "Grapes" / "Leaves"). NEVER in a link
       — the PRINT stage's (PRINT_KEYS: what makes a printed table set, never a different game on the screen) —
       pwhat: "both" | "board" | "cards"  what prints: the board & pieces page, the question cards, or both (default)
       psize: 0 | 3 | 4 | 5      the printed board's size (0, the default: the game's own, s.size — printSize)
       plang: "game" | "en" | "es" | "both"  the printed set's language ("game", the default: the cards' on the screen,
                                 s.qlang — printLang; "both": every card in English and Spanish, the rules too)
       pcount: 9 | 18 | 27 | 36 | 0  how many question cards (0: every card these choices reach; default 18)
       pcode: ""                 the deal's code (GVGames.cleanCode: 4–6 of its ALPHABET; "": the page draws one) —
                                 the same code and settings print the very same cards, in the same order, with the
                                 same choices in the same places
       paper: "letter" | "a4"    (default "letter"; always portrait)
       info: true                the Meetings & contact strip on every page (in a link only when off); infoAlways
                                 (round 44, never in a link: GVGames.infoAlways — the page's base) keeps it on }
   starterOf(s, index)   → 0 | 1: who starts game number `index` (0, 1, 2 … — the page counts the games since it
                           opened): "p1" 0, "p2" 1, "alternate" index % 2
   nameOf(s, player)     → the typed name, one line (or "": the page shows its default words)

   THE LINK — encode(s) → "#ttt=1&players=1&ai=medium&start=alternate&pieces=vine&size=3&questions=1&harvest=0&qlang=en
             &qlevel=easy&off=fun,books&best=3&pwhat=cards&pcode=K7Q2" (every game key always, in the table's order;
             off only when a theme is off; a print key only when it is not its default — pcode when there is one, info
             only when off; NEVER the names, never infoAlways) · decode(hash) → the part of the settings the address holds ({} when none; only this
             game's keys; never throws) · fromHash(hash, base) → normalize(decode(hash), base) — or null when the
             address has no "ttt" marker (#main, a skip link, another game's link).

   THE BOARD — geometry(size) → { size, n, k (the row length), cells (n × n), lines: [[cell, …k]] (every row,
             column and diagonal of k squares: 8 on 3 × 3, 10 on 4 × 4, 28 on 5 × 5), through: [[line index, …]]
             a cell's lines }. Cells are numbered row by row from the top left: cell = row × n + col.

   A GAME — newGame(s, opts) → { state, events }; opts: { starter: 0 | 1, items (the cards: ticTacToe.items), rand,
             deck (the last game's state.deck: a series goes on through the same deck — reused only when it still
             holds exactly the cards these settings reach) }. The state (plain JSON — keep it, copy it, never edit it:
             every function returns a new one):
     { v: 1, size, n, k, questions, harvest, players,
       board: [-1 | 0 | 1] × cells   -1 empty, 0 player 1's piece (grapes / coffee), 1 player 2's (leaves / books)
       vines: [[cells], [cells]]     each side's pieces in the order they grew (oldest first)
       turn: 0 | 1                   whose turn; starter: who started
       turns: n                      turns played (a piece grown, or a card missed); grown: pieces grown
       over, winner (-1 | 0 | 1), line ([cells] of the winning line), draw, reason ("" | "line" | "full" | "long")
       help: [false, false]          "Ask for help" used, per player (once a game)
       helpAt: [{ cell, id, key } | null, …]  where each player's help went (the choice taken away, by its key): it
                                     stays away when that player opens the card again; gone with the card
       cards: [id | ""] × cells      the card each empty square hides (Questions; "" on a piece or without Questions)
       opts: [[keys] | null] × cells each card's choices, drawn once when it is dealt (keysFor: "a" the right answer,
                                     "x1"–"x3" the wrong ones, in the order shown) — the same every time it is opened
       choices: 3 | 4 | 0            how many choices a card shows (CHOICES[qlevel]; 0 without Questions)
       deck: { all, ids, pos, round } | null   the shuffled deck (see THE CARDS)
       last: { cell, player, harvested } | null   the last piece grown (harvested: the cell that went, or -1) }
   play(state, cell, rand) → { state, events, ok }: grow the current player's piece on an empty square (without
             Questions; with them answer() calls it for a right answer). ok false (nothing changes, events []) when the
             game is over or the square is not empty. Then, in this order: the piece grows ("grow"); with Harvest a
             side over K pieces loses its oldest ("harvest" — the square gets a fresh card: "fresh", maybe
             "reshuffle"); a full line of the player's (after the harvest) wins ("win"); else without Harvest a full
             board is a draw ("draw", reason "full"); with Harvest MOVE_LIMIT (60) turns is a draw ("draw", "long":
             "A long harvest — a draw"); else the turn passes ("turn") and, with Harvest, the next player's oldest
             piece is wilting when they hold K ("wilting").
   legalMoves(state) → the empty squares (none when over) · status(state) → { over, winner, line, draw, reason, turn }
   wilting(state, player) → the cell of that player's (default: whose turn) piece that goes when they grow one more —
             Harvest only, while they hold K pieces — or -1. Show it on their turn: a visible marker AND words.
   EVENTS — what the page shows and says, in order: { type: "grow", player, cell } · { type: "harvest", player, cell }
             (the oldest piece fades / falls) · { type: "fresh", cell, id } (a square's new card) · { type: "reshuffle",
             round } (every card was played: the deck is shuffled again — a short note) · { type: "right", player, cell,
             id, choice } · { type: "wrong", player, cell, id, choice, right } ("Not quite — the answer is …") ·
             { type: "help", player, removed } · { type: "win", player, line } · { type: "draw", reason } · { type:
             "turn", player } · { type: "wilting", player, cell } · { type: "deal", cells } (newGame: every square's card)

   THE COMPUTER (player 1 when players = 1) — think(state, s, rand) → { cell, how ("win" | "block" | "best" |
             "random"), nodes, depth, score } (cell -1 when the game is over). thinkMs(rand) → THINK_MS (400–700 ms):
             how long the page lets it "think" (the page's own timer; none under reduced motion is fine).
     3 × 3 without Harvest: perfect play (scores3: minimax, memoised; a faster win and a slower loss score better).
     Harvest, 4 × 4 and 5 × 5: negamax with alpha-beta, a transposition table and move ordering (wins, blocks, the
     table's move, centre and threats), the score of a position its open lines (OPEN: a line only one side holds,
     weighted by how full it is; a wilting piece counts for nothing); iterative deepening within a fixed NODE budget
     (BUDGET — never the clock, so it is the same move on every device; small enough for an old phone; Hard on a
     plain 5 × 5 board BUDGET_DEEP, deep enough to see a forced four-in-a-row coming, and the threats read on: two
     of the other side's are a loss, one at the horizon is blocked and searched past).
     The blend (AI): hard — always the best move; medium — a win when there is one, else a block of an immediate
     loss, else the best move 65 % of the time, else a random legal move; easy — a win 60 % of the time, else a block
     40 %, else a random legal move. With Questions the computer chooses its square the same way, then answers.
   scores3(state) → [score | null] × 9: each move's minimax score for the player to move (3 × 3 without Harvest; null
             for a taken square; [] otherwise) — the tests' and a hint's.

   THE CARDS (Questions) — items: ticTacToe.items (eleventy/filters/tic-tac-toe.js): [{ id, theme, level (1–3), q, a,
             note: { en, es }, x: { en: [3 wrong], es: [3 wrong] } }] ("" / [] in a language the row is not offered in).
   eligible(items, s) → the cards these settings reach: their theme on, their level among QLEVELS[s.qlevel], complete
             in s.qlang ("both": in both languages)
   themeCounts(items, s) → { theme: n } each theme's cards for these settings as if it were on (the chips' numbers)
   ready(items, s) → { ok, count, need (MIN_CARDS: 3) } — the builder refuses to start Questions with fewer cards
   newDeck(items, s, rand) → { all: [the eligible ids, in file order], ids: [them shuffled], pos: 0, round: 1 }
   deal(deck, rand, avoid) → { id, deck, reshuffled }: the next card — never one in `avoid` (the cards on the board)
             while another is left; a dealt card does not come back until the deck has run out, then the deck is
             shuffled again (round + 1, reshuffled true) — the cards still on the board count as dealt in the new
             round. "" from an empty deck.
   options(item, count, rand) → { choices: [{ key ("a" | "x1" | "x2" | "x3"), en, es }], right }: the right answer and
             count − 1 of the wrong ones, shuffled; right: the right one's index
   question(state, cell, items, s, rand) → the card on that square, ready to ask: { cell, id, theme, icon, level, q:
             { en, es }, choices, right, note: { en, es }, lang (s.qlang), out: [] (choices taken away by "Ask for
             help") } — or null (no card there). Its choices are the ones drawn when the card was dealt (the state's
             opts): opening it again shows the very same — and, for the player who asked for help on it, without the
             choice taken away (rand only for a state without opts)
   help(state, q, rand) → { state, question, ok, removed, events }: "Ask for help" — once a game for each player: one wrong
             choice is taken away (its index in question.out; it stays in the list, greyed out); ok false when used
   answer(state, q, choice, rand) → { state, events, ok, right }: right → the piece grows (play); not quite → the
             square gets a fresh card and the turn passes (with Harvest the 60 turns count it). ok false: a choice
             taken away, a stale question (its card is no longer on that square), a game over.
   computerAnswer(q, ai, rand) → { choice, right }: right ACCURACY[ai] of the time (55 / 75 / 90 %), else one of the
             wrong choices left
   randFrom(source) → a rand from a uint32 source (GVGamesUI.randomUint32: crypto in the browser)

   A SERIES — newSeries(s) → { best, wins: [0, 0], draws, games, over, winner } · record(series, state) → the series
             with a finished game counted: it ends after `best` games, or sooner when one side's lead can no longer
             be caught; winner the side with more wins, -1 for a tie (shared) · seriesLeft(series) → games left.

   THE NO-JS SAMPLE — sample(items, s, code) → { ok, size, n, k, cells: [{ i, piece (-1 | 0 | 1), theme, icon, win }],
             line, winner, question } — a 3 × 3 game played through play() itself (SAMPLE_MOVES: the grapes win on a
             diagonal), its empty squares with their cards' theme icons, and the first empty square's card as a
             question with its choices (the seed: GVGames.subSeed(code, "tic-tac-toe")).

   THE PRINT STAGE (SPEC §G.4: "Print a table set", for a table with no screen) — the settings' p… rows (above) and:
   printSize(s) → the printed board's size (psize, else the game's) · printLang(s) → "en" | "es" | "both" (plang,
             else the cards' qlang)
   boardPlan(size, box, strip, langs) → the board & pieces page in inches (box: GVGames.sheetBox; strip: GVGames.infoBox
             or null; langs: 1 or 2): { n, k, side (the board's), cell, how (the "How to play at the table" box beside
             it: { w, h } — LAY.how wide, LAY.how2 in two languages), gap, per (pieces of each side: a full board's and SPARES), tile (a piece's square to cut
             out), icon (its icon's side), sw (the icon's stroke, in its 24 units: about 1 pt of ink), cols, rows,
             split (the second side starts a row of its own), tiles: [{ r, c, p (0 | 1), t, l (its top / left edge is a
             cut line of its own: no piece above / before it) }], body (the page's room) }.
             The biggest board that leaves the box its width and pieces of at least PIECE.least of a square under it,
             with the biggest pieces that fit (at most PIECE.ofCell of a square) — LAY's sizes; never under BOARD_MIN /
             PIECE.min (then the smallest)
   printCards(items, s) → { pool (the cards these choices reach), want (pcount, or the pool), cards: [{ n (1, 2 …),
             id, theme, icon, level, q, choices (CHOICES[qlevel]: 3 or 4, as on the screen), right, letter ("A"…),
             note }] } — the pool shuffled by the deal's code (GVGames.rng(subSeed(pcode, "cards"))), the first `want`,
             each card's choices drawn once from the same numbers: the same code and settings, the same cards
   printPlan(items, s, opts) → the table set: { ok, paper, box, strip, langs ([lead] or [lead, other]: opts.lang, the
             page's, leads a "both" set), size, pieces, icons, code, board (boardPlan's, or null), card ({ w, h }: a
             question card's size, inches — 2 × 4 of them fill a page's body), cards, want, pool
             (the cards in reach — the "All" choice's number, whatever prints), short (fewer cards than asked), pages: [{ kind: "board" } | { kind: "cards", cards: [index …] (CARDS_PAGE:
             8 a page, 2 × 4), from, to }], total } — ok false when nothing prints (cards only, and none in reach) */
(function (root) {
  "use strict";

  var G = root.GVGames;
  if (!G) return;      // games-core.js did not load: the page says the game could not start

  var VERSION = "1.0.0";
  var LANGS = ["en", "es"];
  var QLANGS = ["en", "es", "both"];
  var SIZES = [3, 4, 5];
  // the row length on each size: three in a row on 3 × 3, four on 4 × 4 and 5 × 5 (all draws with perfect play)
  var ROW = { 3: 3, 4: 4, 5: 4 };
  var THEMES = ["grapevine", "lavina", "history", "books", "steps", "traditions", "concepts", "service", "fun"];
  // each theme's small icon on a square (Lucide names; never the pieces' own)
  var THEME_ICONS = {
    grapevine: "newspaper", lavina: "languages", history: "history", books: "library", steps: "footprints",
    traditions: "scroll-text", concepts: "landmark", service: "hand-helping", fun: "smile",
  };
  var DIFFS = ["easy", "medium", "hard"];
  var QLEVELS = { easy: [1], medium: [1, 2], hard: [2, 3] };
  var CHOICES = { easy: 3, medium: 3, hard: 4 };
  var ACCURACY = { easy: 0.55, medium: 0.75, hard: 0.9 };
  // the blend: how often each level takes a win, blocks an immediate loss, plays its best move (else: random)
  var AI = { easy: { win: 0.6, block: 0.4, best: 0 }, medium: { win: 1, block: 1, best: 0.65 }, hard: { win: 1, block: 1, best: 1 } };
  // the search's NODE budget a move (never the clock: the same move on every device)
  var BUDGET = { easy: 800, medium: 1500, hard: 2500 };
  // (Hard on a plain 5 × 5 board: a deeper search, so it sees a forced four-in-a-row coming — with 2,500 nodes a
  // visitor who opened in the centre won every game, with 10,000 a fixed six-move line still won; 5 × 5 four-in-a-row
  // is a draw with perfect play. Its search also reads the threats (search's deep): two of the other side's lose at
  // once, one at the horizon is blocked and looked past. About 35 ms on a desktop, under 0.4 s on a slow phone. 4 × 4
  // and Harvest keep BUDGET's: their positions cost more a node.)
  var BUDGET_DEEP = 20000;
  function deepOf(state, ai) { return ai === "hard" && state.size === 5 && !state.harvest; }
  function budgetOf(state, ai) { return deepOf(state, ai) ? BUDGET_DEEP : BUDGET[ai]; }
  var STARTS = ["p1", "p2", "alternate"];
  var PIECES = {
    vine: { icons: ["grape", "leaf"], words: ["grapes", "leaves"] },
    table: { icons: ["coffee", "book-open"], words: ["coffee", "books"] },
  };
  var BEST_OF = [1, 3, 5];
  var NAME_MAX = 20;
  var MOVE_LIMIT = 60;
  var MIN_CARDS = 3;
  var THINK_MS = [400, 700];
  var COMPUTER = 1;
  var SAMPLE_MOVES = [4, 0, 2, 7, 6];
  // the open lines' weights by how many pieces a side has in a line nobody else holds (index: pieces), by row length
  var OPEN = { 3: [0, 2, 12, 0], 4: [0, 1, 6, 30, 0] };
  var WIN = 100000, MATE = 90000;
  var UINT32 = 4294967296;
  // the print stage: what prints, the board's size (0: the game's), the language ("game": the cards' on the screen), how
  // many cards (0: all that fit), the paper; the keys that make a printed set, never a different game on the screen
  var PWHAT = ["both", "board", "cards"];
  var PSIZES = [0, 3, 4, 5];
  var PLANGS = ["game", "en", "es", "both"];
  var PCOUNTS = [9, 18, 27, 36, 0];
  var PAPERS = ["letter", "a4"];
  var PRINT_KEYS = ["pwhat", "psize", "plang", "pcount", "pcode", "paper", "info"];
  var CARDS_PAGE = 8;           // question cards a page: 2 across, 4 down
  var SAMPLE_CODE = "GV65";     // a set's code when it has none (the build's sample too)
  // the board & pieces page, in inches: the head (the grapes, the 20 pt title, the line under it, the rule), the room
  // above the body, the small print, a little to spare; the "How to play" box beside the board (how2: in both
  // languages); the room between
  // the board and the pieces, the pieces' heading; a board never under BOARD_MIN; a piece's square at most PIECE.max
  // and a square's PIECE.ofCell, at least PIECE.least of a square (else a smaller board) and never under PIECE.min;
  // its icon PIECE.icon of it, drawn with about PIECE.ink points; the spares of each side (3 × 3: one; else two)
  var LAY = { head: 0.62, top: 0.12, foot: 0.3, safe: 0.06, how: 2.2, how2: 2.6, gap: 0.15, piecesHead: 0.26 };
  var BOARD_MIN = 3;
  var PIECE = { max: 1.25, ofCell: 0.9, least: 0.62, min: 0.6, icon: 0.46, ink: 1.1 };
  var SPARES = { 3: 1, 4: 2, 5: 2 };

  /* ------------------------------------------------------------------ values */
  function isMap(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function has(o, k) { return !!o && Object.prototype.hasOwnProperty.call(o, k); }
  function str(v) { return typeof v === "string" ? v : typeof v === "number" && isFinite(v) ? String(v) : ""; }
  function copy(v) { return JSON.parse(JSON.stringify(v)); }
  /** One number of rand in [0, 1) — junk as 0. */
  function unit(rand) {
    var x = Number(typeof rand === "function" ? rand() : 0);
    if (!isFinite(x)) return 0;
    return Math.abs(x) % 1;
  }
  /** A whole number in [0, n) from rand. */
  function pick(n, rand) {
    if (!(n > 0)) return 0;
    var i = Math.floor(unit(rand) * n);
    return i >= n ? n - 1 : i;
  }
  /** A rand (numbers in [0, 1)) from a uint32 source (GVGamesUI.randomUint32 — crypto in the browser). */
  function randFrom(source) {
    return function () {
      var x = typeof source === "function" ? Number(source()) : NaN;
      return isFinite(x) && x >= 0 ? (Math.floor(x) % UINT32) / UINT32 : 0;
    };
  }
  // characters nobody sees (zero-width spaces, direction marks, overrides and isolates, the BOM): a name made of them
  // would show blank, or turn the words around it backwards
  var INVISIBLE = /[\u200B\u200E\u200F\u202A-\u202E\u2060-\u2069\uFEFF]/g;
  /** Typed words as one line: control and invisible characters out, white space one space, at most max characters
   *  ("" when nothing is left to see). */
  function oneLine(v, max) {
    var s = G.text(str(v)).replace(INVISIBLE, "").replace(/\s+/g, " ").replace(/^ | $/g, "");
    if (!/[^\s\u200C\u200D]/.test(s)) return "";
    return G.text(s, max).replace(/ $/, "");
  }

  /* ------------------------------------------------------------------ the settings */
  // every setting: its key (also the link's), what it may be, its default; link false: never in a link
  var SETTINGS = [
    { k: "players", kind: "int", values: [1, 2], dflt: 1 },
    { k: "ai", kind: "enum", values: DIFFS, dflt: "medium" },
    { k: "start", kind: "enum", values: STARTS, dflt: "alternate" },
    { k: "pieces", kind: "enum", values: ["vine", "table"], dflt: "vine" },
    { k: "size", kind: "int", values: SIZES, dflt: 3 },
    { k: "questions", kind: "bool", dflt: true },
    { k: "harvest", kind: "bool", dflt: false },
    { k: "qlang", kind: "enum", values: QLANGS, dflt: "en" },
    { k: "qlevel", kind: "enum", values: DIFFS, dflt: "easy" },
    { k: "off", kind: "themes", dflt: [] },
    { k: "best", kind: "int", values: BEST_OF, dflt: 3 },
    { k: "names", kind: "names", dflt: ["", ""], link: false },
    // the print stage (print: in a link only when not the default)
    { k: "pwhat", kind: "enum", values: PWHAT, dflt: "both", print: true },
    { k: "psize", kind: "int", values: PSIZES, dflt: 0, print: true },
    { k: "plang", kind: "enum", values: PLANGS, dflt: "game", print: true },
    { k: "pcount", kind: "int", values: PCOUNTS, dflt: 18, print: true },
    { k: "pcode", kind: "code", dflt: "", print: true },
    { k: "paper", kind: "enum", values: PAPERS, dflt: "letter", print: true },
    { k: "info", kind: "bool", dflt: true, print: true },
  ];
  var MARK = "ttt";
  function defaults() {
    var d = { v: 1 };
    SETTINGS.forEach(function (row) { d[row.k] = copy(row.dflt); });
    d.infoAlways = false;
    return d;
  }
  /** One setting's value read from v — or undefined when v is none of its values. */
  function read(row, v) {
    if (row.kind === "int") {
      var n = G.num(v);
      return row.values.indexOf(n) >= 0 ? n : undefined;
    }
    if (row.kind === "enum") return typeof v === "string" && row.values.indexOf(v) >= 0 ? v : undefined;
    if (row.kind === "bool") return G.bool(v, undefined);
    if (row.kind === "themes") {
      if (!(Array.isArray(v) || typeof v === "string")) return undefined;
      var off = G.list(v);
      return THEMES.filter(function (t) { return off.indexOf(t) >= 0; });
    }
    if (row.kind === "names") {
      if (!Array.isArray(v)) return undefined;
      return [oneLine(v[0], NAME_MAX), oneLine(v[1], NAME_MAX)];
    }
    if (row.kind === "code") {
      if (v === "") return "";
      var c = G.cleanCode(v);
      return c ? c : undefined;
    }
    return undefined;
  }
  /** Anything → safe settings (the top). */
  function normalize(raw, base) {
    var r = isMap(raw) ? raw : {}, b = isMap(base) ? base : {};
    var s = { v: 1 };
    SETTINGS.forEach(function (row) {
      var v = has(r, row.k) ? read(row, r[row.k]) : undefined;
      if (v === undefined && has(b, row.k)) v = read(row, b[row.k]);
      s[row.k] = v === undefined ? copy(row.dflt) : v;
    });
    // (the owner's rule, from the page — never from a link: the strip on every printed page)
    s.infoAlways = G.infoAlways(r, b);
    if (s.infoAlways) s.info = true;
    return s;
  }
  /** Who starts game number `index` (0, 1, 2 …). */
  function starterOf(s, index) {
    var st = isMap(s) ? s.start : "";
    if (st === "p1") return 0;
    if (st === "p2") return 1;
    var i = Math.floor(G.num(index));
    return isFinite(i) && i > 0 ? i % 2 : 0;
  }
  /** The typed name of a player, one line ("" = the page's default words). */
  function nameOf(s, player) {
    return isMap(s) && Array.isArray(s.names) ? oneLine(s.names[player === 1 ? 1 : 0], NAME_MAX) : "";
  }

  /* ------------------------------------------------------------------ the link */
  /** The settings as an address #hash (never the names). */
  function encode(s) {
    var x = normalize(s), o = {};
    o[MARK] = 1;
    SETTINGS.forEach(function (row) {
      if (row.link === false) return;
      if (row.kind === "themes") { if (x[row.k].length) o[row.k] = x[row.k]; return; }
      // (a printed set's own keys only when they are not the default: the game's links stay as they were)
      if (row.print && x[row.k] === row.dflt) return;
      o[row.k] = x[row.k];
    });
    return G.encodeHash(o);
  }
  /** The part of the settings an address holds (only this game's keys; {} when none). */
  function decode(hash) {
    var d = G.decodeHash(hash), out = {};
    SETTINGS.forEach(function (row) {
      if (row.link === false || !has(d, row.k)) return;
      var v = read(row, d[row.k]);
      if (v !== undefined) out[row.k] = v;
    });
    return out;
  }
  /** A link's whole setup (on the defaults and base), or null when the address is no link of this game. */
  function fromHash(hash, base) {
    var d = G.decodeHash(hash);
    if (!has(d, MARK)) return null;
    return normalize(decode(hash), base);
  }

  /* ------------------------------------------------------------------ the board */
  var GEO = {};
  function geo(size) {
    var n = SIZES.indexOf(size) >= 0 ? size : 3;
    if (GEO[n]) return GEO[n];
    var k = ROW[n], lines = [], through = [], c, d;
    for (c = 0; c < n * n; c++) through.push([]);
    var dirs = [[0, 1], [1, 0], [1, 1], [1, -1]];
    for (var r = 0; r < n; r++) {
      for (c = 0; c < n; c++) {
        for (d = 0; d < dirs.length; d++) {
          var er = r + dirs[d][0] * (k - 1), ec = c + dirs[d][1] * (k - 1);
          if (er < 0 || er >= n || ec < 0 || ec >= n) continue;
          var line = [];
          for (var j = 0; j < k; j++) line.push((r + dirs[d][0] * j) * n + c + dirs[d][1] * j);
          for (j = 0; j < k; j++) through[line[j]].push(lines.length);
          lines.push(line);
        }
      }
    }
    // the centre-ness of each cell (move ordering): n minus its distance from the middle
    var mid = (n - 1) / 2, centre = [];
    for (c = 0; c < n * n; c++) centre.push(n - Math.abs(Math.floor(c / n) - mid) - Math.abs((c % n) - mid));
    GEO[n] = { size: n, n: n, k: k, cells: n * n, lines: lines, through: through, centre: centre };
    return GEO[n];
  }
  /** The board's lines (the top). */
  function geometry(size) {
    var g = geo(size);
    return { size: g.size, n: g.n, k: g.k, cells: g.cells, lines: copy(g.lines), through: copy(g.through) };
  }

  /* ------------------------------------------------------------------ the cards */
  function textOf(item, part, L) { return isMap(item) && isMap(item[part]) ? str(item[part][L]) : ""; }
  function wrongOf(item, L) { return isMap(item) && isMap(item.x) && Array.isArray(item.x[L]) ? item.x[L] : []; }
  /** A card complete in a language: its question, its answer and three wrong ones. */
  function offered(item, L) {
    if (!textOf(item, "q", L) || !textOf(item, "a", L)) return false;
    var x = wrongOf(item, L);
    return x.length >= 3 && !!str(x[0]) && !!str(x[1]) && !!str(x[2]);
  }
  function inLang(item, qlang) {
    if (qlang === "both") return offered(item, "en") && offered(item, "es");
    return offered(item, qlang === "es" ? "es" : "en");
  }
  function cardOk(item) { return isMap(item) && typeof item.id === "string" && !!item.id && THEMES.indexOf(item.theme) >= 0; }
  /** The cards these settings reach (the top). */
  function eligible(items, s) {
    var x = normalize(s), levels = QLEVELS[x.qlevel], seen = {};
    return (Array.isArray(items) ? items : []).filter(function (it) {
      if (!cardOk(it) || has(seen, it.id)) return false;
      seen[it.id] = 1;
      return x.off.indexOf(it.theme) < 0 && levels.indexOf(it.level) >= 0 && inLang(it, x.qlang);
    });
  }
  /** Each theme's cards for these settings, as if it were on: { theme: n }. */
  function themeCounts(items, s) {
    var x = normalize(s);
    x.off = [];
    var out = {};
    THEMES.forEach(function (t) { out[t] = 0; });
    eligible(items, x).forEach(function (it) { out[it.theme] += 1; });
    return out;
  }
  /** Enough cards to start Questions? */
  function ready(items, s) {
    var n = eligible(items, s).length;
    return { ok: n >= MIN_CARDS, count: n, need: MIN_CARDS };
  }
  function itemOf(items, id) {
    var list = Array.isArray(items) ? items : [];
    for (var i = 0; i < list.length; i++) if (cardOk(list[i]) && list[i].id === id) return list[i];
    return null;
  }
  /** A new deck of the eligible cards, shuffled. */
  function newDeck(items, s, rand) {
    var all = eligible(items, s).map(function (it) { return it.id; });
    return { all: all, ids: G.shuffle(all, rand), pos: 0, round: 1 };
  }
  function deckOk(deck) {
    return isMap(deck) && Array.isArray(deck.all) && Array.isArray(deck.ids) && deck.ids.length === deck.all.length &&
      typeof deck.pos === "number" && deck.pos >= 0 && deck.pos <= deck.ids.length && deck.round >= 1;
  }
  /** The next card, never one in avoid while another is left (the top). */
  function deal(deck, rand, avoid) {
    if (!deckOk(deck) || !deck.all.length) return { id: "", deck: deckOk(deck) ? copy(deck) : { all: [], ids: [], pos: 0, round: 1 }, reshuffled: false };
    var d = copy(deck), skip = Array.isArray(avoid) ? avoid : [], reshuffled = false;
    var free = function (from) {
      for (var i = from; i < d.ids.length; i++) if (skip.indexOf(d.ids[i]) < 0) return i;
      return -1;
    };
    var at = free(d.pos);
    if (at < 0) {
      // the deck ran out (or only cards on the board are left in it): shuffle it all again — the cards on the board
      // count as dealt in the new round (first, before pos), so one asked later does not come back before the round
      // runs out
      var on = [], rest = [];
      d.all.forEach(function (id) { (skip.indexOf(id) >= 0 ? on : rest).push(id); });
      d.ids = on.concat(G.shuffle(rest, rand));
      d.pos = on.length;
      d.round += 1;
      reshuffled = true;
      at = free(d.pos);
      if (at < 0) {
        // (fewer cards than squares, every one on the board: a card may be on two squares)
        d.ids = G.shuffle(d.all, rand);
        d.pos = 0;
        at = 0;
      }
    }
    var t = d.ids[at];
    d.ids[at] = d.ids[d.pos];
    d.ids[d.pos] = t;
    d.pos += 1;
    return { id: t, deck: d, reshuffled: reshuffled };
  }
  var KEYS = ["a", "x1", "x2", "x3"];
  /** A card's choices as keys, in the order shown: the right answer ("a") and count − 1 wrong ones, shuffled. */
  function keysFor(count, rand) {
    var n = count === 4 ? 4 : 3;
    return G.shuffle(["a"].concat(G.sample(["x1", "x2", "x3"], n - 1, rand)), rand);
  }
  /** Keys kept in a state (3 or 4 different ones, the right answer among them) — else null. */
  function keysOk(k) {
    if (!Array.isArray(k) || (k.length !== 3 && k.length !== 4) || k.indexOf("a") < 0) return null;
    for (var i = 0; i < k.length; i++) if (KEYS.indexOf(k[i]) < 0 || k.indexOf(k[i]) !== i) return null;
    return k.slice();
  }
  function choicesOf(item, keys) {
    var choices = keys.map(function (key) {
      var c = { key: key, en: "", es: "" };
      LANGS.forEach(function (L) {
        c[L] = key === "a" ? textOf(item, "a", L) : str(wrongOf(item, L)[Number(key.charAt(1)) - 1]);
      });
      return c;
    });
    return { choices: choices, right: keys.indexOf("a") };
  }
  /** The right answer and count − 1 wrong ones, shuffled (the top). */
  function options(item, count, rand) { return choicesOf(item, keysFor(count, rand)); }
  /** The card on a square, ready to ask (the top) — or null. Its choices were drawn when the card was dealt (the
   *  state's opts): the same order and the same wrong answers however often the square is opened — opening a card
   *  again never shows which answer is always there; and a choice "Ask for help" took away stays away for that player
   *  (the state's helpAt) after "Choose another square". */
  function question(state, cell, items, s, rand) {
    if (!isMap(state) || state.over || !Array.isArray(state.cards)) return null;
    var id = state.cards[cell], it = id ? itemOf(items, id) : null;
    if (!it || state.board[cell] !== -1) return null;
    var x = normalize(s), keys = Array.isArray(state.opts) ? keysOk(state.opts[cell]) : null;
    var o = keys ? choicesOf(it, keys) : options(it, CHOICES[x.qlevel], rand), out = [];
    var h = Array.isArray(state.helpAt) ? state.helpAt[state.turn] : null;
    if (keys && isMap(h) && h.cell === cell && h.id === id) {
      var gone = keys.indexOf(h.key);
      if (gone >= 0 && gone !== o.right) out.push(gone);
    }
    return {
      cell: cell, id: it.id, theme: it.theme, icon: THEME_ICONS[it.theme], level: it.level,
      q: { en: textOf(it, "q", "en"), es: textOf(it, "q", "es") }, choices: o.choices, right: o.right,
      note: { en: textOf(it, "note", "en"), es: textOf(it, "note", "es") }, lang: x.qlang, out: out,
    };
  }
  function wrongLeft(q) {
    var out = [];
    for (var i = 0; i < q.choices.length; i++) if (i !== q.right && q.out.indexOf(i) < 0) out.push(i);
    return out;
  }
  /** "Ask for help": one wrong choice taken away, once a game for each player. */
  function help(state, q, rand) {
    var st = copy(state), p = st.turn;
    if (st.over || !isMap(q) || st.help[p] || q.out.length || wrongLeft(q).length < 2) {
      return { state: st, question: isMap(q) ? copy(q) : q, ok: false, removed: -1, events: [] };
    }
    var nq = copy(q), left = wrongLeft(q), removed = left[pick(left.length, rand)];
    nq.out.push(removed);
    st.help[p] = true;
    // (kept with the square's card: the choice stays away when this player opens the card again)
    if (!Array.isArray(st.helpAt)) st.helpAt = [null, null];
    var ch = q.choices[removed];
    st.helpAt[p] = isMap(ch) && ch.key ? { cell: q.cell, id: q.id, key: ch.key } : null;
    return { state: st, question: nq, ok: true, removed: removed, events: [{ type: "help", player: p, removed: removed }] };
  }
  /** The computer's answer: right ACCURACY[ai] of the time, else one of the wrong choices left. */
  function computerAnswer(q, ai, rand) {
    var a = ACCURACY[DIFFS.indexOf(ai) >= 0 ? ai : "medium"];
    if (unit(rand) < a) return { choice: q.right, right: true };
    var left = wrongLeft(q);
    if (!left.length) return { choice: q.right, right: true };
    return { choice: left[pick(left.length, rand)], right: false };
  }

  /* ------------------------------------------------------------------ a game */
  function onBoard(st) {
    var ids = [];
    for (var i = 0; i < st.cards.length; i++) if (st.cards[i] && st.board[i] === -1) ids.push(st.cards[i]);
    return ids;
  }
  /** A square's card ("" none) and its choices, drawn once now (the state's opts: question() shows them as they are
   *  every time the square is opened); a help taken on the card that leaves goes with it. */
  function putCard(st, cell, id, rand) {
    if (!Array.isArray(st.opts)) { st.opts = []; for (var i = 0; i < st.board.length; i++) st.opts.push(null); }
    if (!Array.isArray(st.helpAt)) st.helpAt = [null, null];
    st.cards[cell] = id;
    st.opts[cell] = id && st.choices ? keysFor(st.choices, rand) : null;
    for (var p = 0; p < 2; p++) if (isMap(st.helpAt[p]) && st.helpAt[p].cell === cell) st.helpAt[p] = null;
  }
  /** A fresh card on an empty square (Questions): events "fresh" and maybe "reshuffle". also: a card that must not
   *  come straight back (the one just answered). */
  function freshCard(st, cell, rand, events, also) {
    if (!st.questions || !st.deck) return;
    putCard(st, cell, "", rand);
    var avoid = onBoard(st);
    if (also) avoid.push(also);
    var d = deal(st.deck, rand, avoid);
    st.deck = d.deck;
    putCard(st, cell, d.id, rand);
    if (d.reshuffled) events.push({ type: "reshuffle", round: d.deck.round });
    if (d.id) events.push({ type: "fresh", cell: cell, id: d.id });
  }
  /** A new game (the top). */
  function newGame(s, opts) {
    var x = normalize(s), o = isMap(opts) ? opts : {}, g = geo(x.size), rand = o.rand;
    var st = {
      v: 1, size: g.size, n: g.n, k: g.k, questions: x.questions, harvest: x.harvest, players: x.players,
      board: [], vines: [[], []], turn: o.starter === 1 ? 1 : 0, starter: o.starter === 1 ? 1 : 0, turns: 0, grown: 0,
      over: false, winner: -1, line: [], draw: false, reason: "", help: [false, false], helpAt: [null, null], cards: [],
      opts: [], choices: x.questions ? CHOICES[x.qlevel] : 0, deck: null, last: null,
    };
    for (var i = 0; i < g.cells; i++) { st.board.push(-1); st.cards.push(""); st.opts.push(null); }
    var events = [];
    if (x.questions) {
      var all = eligible(o.items, x).map(function (it) { return it.id; });
      st.deck = deckOk(o.deck) && o.deck.all.join("\n") === all.join("\n") ? copy(o.deck) : newDeck(o.items, x, rand);
      var cells = [];
      for (i = 0; i < g.cells; i++) {
        var d = deal(st.deck, rand, onBoard(st));
        st.deck = d.deck;
        putCard(st, i, d.id, rand);
        if (d.reshuffled) events.push({ type: "reshuffle", round: d.deck.round });
        cells.push(d.id);
      }
      events.push({ type: "deal", cells: cells });
    }
    events.push({ type: "turn", player: st.turn });
    return { state: st, events: events };
  }
  /** The empty squares (none when the game is over). */
  function legalMoves(state) {
    var out = [];
    if (!isMap(state) || state.over) return out;
    for (var i = 0; i < state.board.length; i++) if (state.board[i] === -1) out.push(i);
    return out;
  }
  /** The cell of a player's piece that goes when they grow one more (Harvest, holding K) — or -1. */
  function wilting(state, player) {
    if (!isMap(state) || !state.harvest || state.over) return -1;
    var p = player === 0 || player === 1 ? player : state.turn;
    return state.vines[p].length >= state.k ? state.vines[p][0] : -1;
  }
  function status(state) {
    return { over: !!state.over, winner: state.winner, line: copy(state.line), draw: !!state.draw, reason: state.reason, turn: state.turn };
  }
  /** A line of p's through cell (after the move), or null. */
  function lineAt(board, g, cell, p) {
    var ls = g.through[cell];
    for (var i = 0; i < ls.length; i++) {
      var line = g.lines[ls[i]], all = true;
      for (var j = 0; j < line.length && all; j++) if (board[line[j]] !== p) all = false;
      if (all) return line;
    }
    return null;
  }
  /** The end of a turn: the long-harvest draw, else the turn passes (and the next player's wilting piece). */
  function nextTurn(st, events) {
    if (st.harvest && st.turns >= MOVE_LIMIT) {
      st.over = true; st.draw = true; st.reason = "long";
      events.push({ type: "draw", reason: "long" });
      return;
    }
    st.turn = 1 - st.turn;
    events.push({ type: "turn", player: st.turn });
    var w = wilting(st, st.turn);
    if (w >= 0) events.push({ type: "wilting", player: st.turn, cell: w });
  }
  /** Grow the current player's piece on an empty square (the top). */
  function play(state, cell, rand) {
    var st = copy(state), events = [];
    if (st.over || !(cell >= 0 && cell < st.board.length && cell % 1 === 0) || st.board[cell] !== -1) return { state: st, events: [], ok: false };
    var g = geo(st.size), p = st.turn, gone = -1, was = st.cards[cell] || "";
    st.board[cell] = p;
    st.vines[p].push(cell);
    putCard(st, cell, "", rand);
    st.grown += 1;
    st.turns += 1;
    events.push({ type: "grow", player: p, cell: cell });
    if (st.harvest && st.vines[p].length > st.k) {
      gone = st.vines[p].shift();
      st.board[gone] = -1;
      events.push({ type: "harvest", player: p, cell: gone });
      // (never the card just answered on the new square)
      freshCard(st, gone, rand, events, was);
    }
    st.last = { cell: cell, player: p, harvested: gone };
    var line = lineAt(st.board, g, cell, p);
    if (line) {
      st.over = true; st.winner = p; st.line = line.slice(); st.reason = "line";
      events.push({ type: "win", player: p, line: line.slice() });
    } else if (!st.harvest && st.board.indexOf(-1) < 0) {
      st.over = true; st.draw = true; st.reason = "full";
      events.push({ type: "draw", reason: "full" });
    } else {
      nextTurn(st, events);
    }
    return { state: st, events: events, ok: true };
  }
  /** The current player answers the card on q.cell (the top). */
  function answer(state, q, choice, rand) {
    var st = copy(state);
    if (st.over || !isMap(q) || !(q.cell >= 0 && q.cell < st.board.length) || st.board[q.cell] !== -1 || st.cards[q.cell] !== q.id ||
        !(choice >= 0 && choice < q.choices.length && choice % 1 === 0) || q.out.indexOf(choice) >= 0) {
      return { state: st, events: [], ok: false, right: false };
    }
    var p = st.turn;
    if (choice === q.right) {
      var res = play(st, q.cell, rand);
      res.events.unshift({ type: "right", player: p, cell: q.cell, id: q.id, choice: choice });
      res.right = true;
      return res;
    }
    var events = [{ type: "wrong", player: p, cell: q.cell, id: q.id, choice: choice, right: q.right }];
    st.turns += 1;
    freshCard(st, q.cell, rand, events, q.id);
    nextTurn(st, events);
    return { state: st, events: events, ok: true, right: false };
  }

  /* ------------------------------------------------------------------ the computer */
  // 3 × 3 without Harvest: perfect play, memoised (a pure function's cache: the board and whose turn → its score)
  var MEMO3 = {};
  function solve3(board, turn, g) {
    var key = board.join("") + "|" + turn;
    if (has(MEMO3, key)) return MEMO3[key];
    var best = -Infinity;
    for (var c = 0; c < 9; c++) {
      if (board[c] !== -1) continue;
      var v = moveScore3(board, turn, c, g);
      if (v > best) best = v;
    }
    if (best === -Infinity) best = 0;
    MEMO3[key] = best;
    return best;
  }
  /** A move's score for the side that makes it: 100 a win now; a later win (or loss) a step nearer 0 for each move
   *  it takes (a faster win, a slower loss, better); 0 a draw. */
  function moveScore3(board, turn, c, g) {
    board[c] = turn;
    var v;
    if (lineAt(board, g, c, turn)) v = 100;
    else if (board.indexOf(-1) < 0) v = 0;
    else {
      v = -solve3(board, 1 - turn, g);
      v = v > 0 ? v - 1 : v < 0 ? v + 1 : 0;
    }
    board[c] = -1;
    return v;
  }
  /** Each move's perfect-play score (3 × 3 without Harvest; the top). */
  function scores3(state) {
    if (!isMap(state) || state.size !== 3 || state.harvest || !Array.isArray(state.board)) return [];
    var g = geo(3), b = state.board.slice(), out = [];
    for (var c = 0; c < 9; c++) out.push(b[c] === -1 && !state.over ? moveScore3(b, state.turn, c, g) : null);
    return out;
  }

  // the search's position: the board, each side's pieces in order, whose turn, the empty squares' count (changed and
  // changed back in place)
  function posOf(state) {
    var b = state.board.slice(), free = 0;
    for (var i = 0; i < b.length; i++) if (b[i] === -1) free++;
    return { board: b, vines: [state.vines[0].slice(), state.vines[1].slice()], turn: state.turn, free: free,
      harvest: !!state.harvest, k: state.k, g: geo(state.size) };
  }
  /** The piece p loses when it grows one more (Harvest, holding K), or -1. */
  function goneOf(pos, p) { return pos.harvest && pos.vines[p].length >= pos.k ? pos.vines[p][0] : -1; }
  function doMove(pos, c) {
    var p = pos.turn, gone = -1;
    pos.board[c] = p;
    pos.vines[p].push(c);
    pos.free -= 1;
    if (pos.harvest && pos.vines[p].length > pos.k) { gone = pos.vines[p].shift(); pos.board[gone] = -1; pos.free += 1; }
    pos.turn = 1 - p;
    return gone;
  }
  function undoMove(pos, c, gone) {
    var p = 1 - pos.turn;
    pos.turn = p;
    pos.vines[p].pop();
    pos.board[c] = -1;
    pos.free += 1;
    if (gone >= 0) { pos.vines[p].unshift(gone); pos.board[gone] = p; pos.free -= 1; }
  }
  /** One pass over the lines → { wins (the squares where the side to move wins at once — its oldest piece gone first
   *  when it holds K), threats (where the other side would), score (the open lines: OPEN's weight of each line only
   *  one side holds, the side to move's minus the other's; a wilting piece counts for nothing) } — and, given heat, each
   *  square's promise for the side to move (fuller lines of its own, blocks of the other's, the centre): move ordering. */
  function scan(pos, heat) {
    var g = pos.g, b = pos.board, k = g.k, w = OPEN[k], me = pos.turn, gm = goneOf(pos, me), go = goneOf(pos, 1 - me);
    var wins = [], threats = [], score = 0, lines = g.lines, c, j;
    if (heat) for (c = 0; c < b.length; c++) heat[c] = g.centre[c] * 0.5;
    for (var i = 0; i < lines.length; i++) {
      var line = lines[i], a = 0, z = 0, ne = 0, e = -1;
      for (j = 0; j < k; j++) {
        var x = line[j], v = b[x];
        if (v === -1) { ne++; e = x; }
        else if (v === me) { if (x !== gm) a++; }
        else if (x !== go) z++;
      }
      if (ne === 1) {
        if (a === k - 1 && wins.indexOf(e) < 0) wins.push(e);
        if (z === k - 1 && threats.indexOf(e) < 0) threats.push(e);
      }
      if (a && !z) score += w[a];
      else if (z && !a) score -= w[z];
      if (heat && ne) {
        var h = (z ? 0 : w[a + 1 > k ? k : a + 1] + 1) + (a ? 0 : w[z]);
        if (h) for (j = 0; j < k; j++) if (b[line[j]] === -1) heat[line[j]] += h;
      }
    }
    return { wins: wins, threats: threats, score: score };
  }
  function emptiesOf(b) {
    var out = [];
    for (var c = 0; c < b.length; c++) if (b[c] === -1) out.push(c);
    return out;
  }
  /** Moves best first (in place): the table's move, then by heat; the order given breaks ties (a random one at the root).
   *  (An insertion sort — at most 25 moves, nothing to allocate: the very order of a stable sort by heat.) */
  var SORT_KEYS = [];
  function sortBy(moves, heat, first) {
    var n = moves.length, keys = SORT_KEYS, i, j, c, h;
    for (i = 0; i < n; i++) {
      c = moves[i];
      h = c === first ? 1e9 : heat[c];
      for (j = i - 1; j >= 0 && keys[j] < h; j--) { keys[j + 1] = keys[j]; moves[j + 1] = moves[j]; }
      keys[j + 1] = h;
      moves[j + 1] = c;
    }
    return moves;
  }
  // the transposition table: Zobrist keys (two 30-bit numbers from a fixed seed — the same search everywhere): a piece
  // on a square (and, with Harvest, its place in its side's order), and whose turn; TT_SIZE slots, the newer kept
  var TT_SIZE = 16384, TT_MASK = TT_SIZE - 1, TURN_SLOT = 25 * 2 * 5;
  var Z1 = [], Z2 = [];
  (function () {
    var zr = G.rng("three-on-the-vine:zobrist");
    for (var i = 0; i <= TURN_SLOT; i++) { Z1.push(Math.floor(zr() * 1073741824)); Z2.push(Math.floor(zr() * 1073741824)); }
  })();
  // (the second key in HASH2: nothing to allocate)
  var HASH2 = 0;
  function hashOf(pos) {
    var h1 = 0, h2 = 0, i, s, p;
    if (pos.harvest) {
      for (p = 0; p < 2; p++) for (i = 0; i < pos.vines[p].length; i++) { s = (pos.vines[p][i] * 2 + p) * 5 + i; h1 ^= Z1[s]; h2 ^= Z2[s]; }
    } else {
      for (i = 0; i < pos.board.length; i++) if (pos.board[i] !== -1) { s = (i * 2 + pos.board[i]) * 5 + 4; h1 ^= Z1[s]; h2 ^= Z2[s]; }
    }
    if (pos.turn === 1) { h1 ^= Z1[TURN_SLOT]; h2 ^= Z2[TURN_SLOT]; }
    HASH2 = h2;
    return h1;
  }
  function toTT(v, ply) { return v > MATE ? v + ply : v < -MATE ? v - ply : v; }
  function fromTT(v, ply) { return v > MATE ? v - ply : v < -MATE ? v + ply : v; }
  /** Negamax with alpha-beta and the table (ctx: { pos, nodes, budget, limit, stop, tt, heat, deep }). A win at once
   *  scores WIN less the moves it takes (a faster win, a slower loss, better); a full board 0; at depth 0 the open lines
   *  (deep: two threats of the other side's a loss at any depth; one at depth 0 blocked and searched on). */
  function negamax(ctx, depth, alpha, beta, ply) {
    var pos = ctx.pos;
    if (ctx.limit && ctx.nodes >= ctx.budget) { ctx.stop = true; return 0; }
    ctx.nodes += 1;
    var sc = scan(pos, depth > 0 ? ctx.heat : null);
    if (sc.wins.length) return WIN - ply - 1;
    if (!pos.free) return 0;
    if (ctx.deep) {
      // (deep) two threats of the other side's: one block leaves the other — lost in two moves
      if (sc.threats.length > 1) return -(WIN - ply - 2);
      // (deep) one at the horizon: its block is forced — look on through the forced blocks, then the open lines
      if (depth <= 0 && sc.threats.length) {
        var c0 = sc.threats[0], g0 = doMove(pos, c0);
        var v0 = -negamax(ctx, depth - 1, -beta, -alpha, ply + 1);
        undoMove(pos, c0, g0);
        return ctx.stop ? 0 : v0;
      }
    }
    if (depth <= 0) return sc.score;
    var h1 = hashOf(pos), h2 = HASH2, slot = h1 & TT_MASK, e = ctx.tt[slot], first = -1;
    if (e && e.h1 === h1 && e.h2 === h2) {
      first = e.move;
      if (e.depth >= depth) {
        var tv = fromTT(e.score, ply);
        if (e.flag === 0 || (e.flag === 1 && tv >= beta) || (e.flag === 2 && tv <= alpha)) return tv;
      }
    }
    // a threat of the other side's: only blocking it does not lose at once (with two, the loss is found below)
    var moves = sortBy(sc.threats.length ? sc.threats : emptiesOf(pos.board), ctx.heat, first);
    var a0 = alpha, best = -Infinity, bestMove = moves[0];
    for (var i = 0; i < moves.length; i++) {
      var c = moves[i], gone = doMove(pos, c);
      var v = -negamax(ctx, depth - 1, -beta, -alpha, ply + 1);
      undoMove(pos, c, gone);
      if (ctx.stop) return 0;
      if (v > best) { best = v; bestMove = c; }
      if (best > alpha) alpha = best;
      if (alpha >= beta) break;
    }
    ctx.tt[slot] = { h1: h1, h2: h2, depth: depth, score: toTT(best, ply), flag: best <= a0 ? 2 : best >= beta ? 1 : 0, move: bestMove };
    return best;
  }
  /** The best move within the node budget: iterative deepening; the last depth searched in full decides (deep: Hard on
   *  a plain 5 × 5 board — negamax reads the threats, above). */
  function search(state, budget, rand, deep) {
    var pos = posOf(state), ctx = { pos: pos, nodes: 0, budget: budget, limit: false, stop: false, tt: [], heat: [], deep: !!deep };
    var sc = scan(pos, ctx.heat);
    if (sc.wins.length) return { cell: sc.wins[0], score: WIN - 1, depth: 1, nodes: 1 };
    var roots = sortBy(G.shuffle(sc.threats.length ? sc.threats : emptiesOf(pos.board), rand), ctx.heat, -1);
    var best = roots[0], bestScore = 0, done = 0, maxDepth = pos.harvest ? 30 : pos.free;
    for (var depth = 1; depth <= maxDepth; depth++) {
      ctx.limit = depth > 1;
      var alpha = -Infinity, cur = roots[0], curScore = -Infinity;
      for (var i = 0; i < roots.length; i++) {
        var c = roots[i], gone = doMove(pos, c);
        var v = -negamax(ctx, depth - 1, -Infinity, -alpha, 1);
        undoMove(pos, c, gone);
        if (ctx.stop) break;
        if (v > curScore) { curScore = v; cur = c; }
        if (curScore > alpha) alpha = curScore;
      }
      if (ctx.stop) break;
      best = cur;
      bestScore = curScore;
      done = depth;
      roots.splice(roots.indexOf(cur), 1);
      roots.unshift(cur);
      if (curScore > MATE || curScore < -MATE) break;
    }
    return { cell: best, score: bestScore, depth: done, nodes: ctx.nodes };
  }
  /** The computer's square (the top). */
  function think(state, s, rand) {
    var x = normalize(s), lvl = AI[x.ai];
    var none = { cell: -1, how: "", nodes: 0, depth: 0, score: 0 };
    var moves = legalMoves(state);
    if (!moves.length) return none;
    var sc = scan(posOf(state), null), wins = sc.wins, threats = sc.threats;
    var res = function (cell, how, r) {
      return { cell: cell, how: how, nodes: r ? r.nodes : 0, depth: r ? r.depth : 0, score: r ? r.score : 0 };
    };
    if (x.ai === "easy") {
      if (wins.length && unit(rand) < lvl.win) return res(wins[pick(wins.length, rand)], "win");
      if (threats.length && unit(rand) < lvl.block) return res(threats[pick(threats.length, rand)], "block");
      return res(moves[pick(moves.length, rand)], "random");
    }
    if (wins.length) return res(wins[pick(wins.length, rand)], "win");
    if (x.ai === "medium") {
      if (threats.length) return res(threats[pick(threats.length, rand)], "block");
      if (!(unit(rand) < lvl.best)) return res(moves[pick(moves.length, rand)], "random");
    }
    var r;
    if (state.size === 3 && !state.harvest) {
      var sc = scores3(state), top = -Infinity, cands = [];
      for (var c = 0; c < sc.length; c++) {
        if (sc[c] === null) continue;
        if (sc[c] > top) { top = sc[c]; cands = [c]; } else if (sc[c] === top) cands.push(c);
      }
      r = { cell: cands[pick(cands.length, rand)], score: top, depth: moves.length, nodes: 0 };
    } else {
      r = search(state, budgetOf(state, x.ai), rand, deepOf(state, x.ai));
    }
    return res(r.cell, threats.indexOf(r.cell) >= 0 ? "block" : "best", r);
  }
  /** How long the computer "thinks" on the screen: THINK_MS[0]…THINK_MS[1] ms. */
  function thinkMs(rand) { return THINK_MS[0] + pick(THINK_MS[1] - THINK_MS[0] + 1, rand); }

  /* ------------------------------------------------------------------ a series */
  function newSeries(s) {
    var x = normalize(s);
    return { best: x.best, wins: [0, 0], draws: 0, games: 0, over: false, winner: -1 };
  }
  function seriesOf(v) {
    var sr = isMap(v) ? v : {};
    var n = function (x) { return typeof x === "number" && x >= 0 && x % 1 === 0 ? x : 0; };
    return {
      best: BEST_OF.indexOf(sr.best) >= 0 ? sr.best : 3, wins: Array.isArray(sr.wins) ? [n(sr.wins[0]), n(sr.wins[1])] : [0, 0],
      draws: n(sr.draws), games: n(sr.games), over: sr.over === true, winner: sr.winner === 0 || sr.winner === 1 ? sr.winner : -1,
    };
  }
  /** Games left in a series. */
  function seriesLeft(series) { var sr = seriesOf(series); return Math.max(0, sr.best - sr.games); }
  /** A finished game counted in the series (the top). */
  function record(series, state) {
    var sr = seriesOf(series);
    if (sr.over || !isMap(state) || !state.over) return sr;
    sr.games += 1;
    if (state.winner === 0 || state.winner === 1) sr.wins[state.winner] += 1;
    else sr.draws += 1;
    var left = Math.max(0, sr.best - sr.games);
    if (left === 0 || Math.abs(sr.wins[0] - sr.wins[1]) > left) {
      sr.over = true;
      sr.winner = sr.wins[0] > sr.wins[1] ? 0 : sr.wins[1] > sr.wins[0] ? 1 : -1;
    }
    return sr;
  }

  /* ------------------------------------------------------------------ the print stage */
  function r2(n) { return Math.round(n * 100) / 100; }
  /** The printed board's size (the top). */
  function printSize(s) { var x = normalize(s); return x.psize || x.size; }
  /** The printed set's language: "en" | "es" | "both" (the top). */
  function printLang(s) { var x = normalize(s); return x.plang === "game" ? x.qlang : x.plang; }
  /** The board & pieces page's body: what the head, the strip and the small print leave of the area (inches). */
  function bodyRoom(box, strip) {
    var b = isMap(box) && isMap(box.area) ? box.area : G.sheetBox("letter", "portrait").area;
    return { w: b.w, h: r2(b.h - LAY.head - LAY.top - LAY.foot - LAY.safe - (isMap(strip) ? strip.room : 0)) };
  }
  /** The board & pieces page in inches (the top). */
  function boardPlan(size, box, strip, langs) {
    var n = SIZES.indexOf(size) >= 0 ? size : 3, room = bodyRoom(box, strip);
    var per = Math.ceil(n * n / 2) + SPARES[n], tiles = per * 2;
    var W = room.w, H = room.h, top = r2(W - (langs === 2 ? LAY.how2 : LAY.how) - LAY.gap), found = null;
    // (the biggest board first, then the biggest pieces under it: a piece's square at most PIECE.ofCell of a square)
    for (var B = top; B >= BOARD_MIN - 1e-9 && !found; B = r2(B - 0.05)) {
      var cell = B / n, left = H - B - LAY.gap - LAY.piecesHead;
      var least = Math.max(PIECE.min, cell * PIECE.least);
      for (var p = Math.floor(Math.min(PIECE.max, cell * PIECE.ofCell) * 100) / 100; p >= least - 1e-9; p = r2(p - 0.01)) {
        var cols = Math.floor((W + 1e-9) / p);
        var split = 2 * Math.ceil(per / cols), mixed = Math.ceil(tiles / cols);
        if (split * p <= left + 1e-9) { found = { B: B, p: p, cols: cols, rows: split, split: true }; break; }
        if (mixed * p <= left + 1e-9) { found = { B: B, p: p, cols: cols, rows: mixed, split: false }; break; }
      }
    }
    if (!found) {
      // (no room for both: the smallest of each — the page says nothing sticks out, the tests hold the papers to it)
      var c0 = Math.floor((W + 1e-9) / PIECE.min);
      found = { B: BOARD_MIN, p: PIECE.min, cols: c0, rows: Math.ceil(tiles / c0), split: false };
    }
    var list = [], i;
    for (i = 0; i < tiles; i++) {
      var side = i < per ? 0 : 1, at = found.split ? (side ? Math.ceil(per / found.cols) * found.cols + (i - per) : i) : i;
      list.push({ r: Math.floor(at / found.cols), c: at % found.cols, p: side });
    }
    // (each piece is cut along its right and bottom edges; its top and left ones too where no piece is there to share
    // them: t, l)
    var taken = {};
    list.forEach(function (t) { taken[t.r + ":" + t.c] = 1; });
    list.forEach(function (t) {
      t.t = t.r === 0 || !taken[(t.r - 1) + ":" + t.c];
      t.l = t.c === 0 || !taken[t.r + ":" + (t.c - 1)];
    });
    var icon = r2(found.p * PIECE.icon);
    return {
      n: n, k: ROW[n], side: r2(found.B), cell: r2(found.B / n), how: { w: r2(W - found.B - LAY.gap), h: r2(found.B) },
      gap: LAY.gap, per: per, tile: found.p, icon: icon, sw: r2(24 * (PIECE.ink / 72) / icon), cols: found.cols,
      rows: found.rows, split: found.split, tiles: list, body: room, langs: langs === 2 ? 2 : 1,
    };
  }
  /** The question cards a set prints (the top). */
  function printCards(items, s) {
    var x = normalize(s), L = printLang(x);
    var y = copy(x);
    y.qlang = L;
    var pool = eligible(items, y), want = x.pcount ? Math.min(x.pcount, pool.length) : pool.length;
    var rand = G.rng(G.subSeed(x.pcode || SAMPLE_CODE, "cards"));
    var order = G.shuffle(pool, rand).slice(0, want), count = CHOICES[x.qlevel];
    var cards = order.map(function (it, i) {
      var o = options(it, count, rand);
      return { n: i + 1, id: it.id, theme: it.theme, icon: THEME_ICONS[it.theme], level: it.level,
        q: { en: textOf(it, "q", "en"), es: textOf(it, "q", "es") }, choices: o.choices, right: o.right,
        letter: "ABCD".charAt(o.right), note: { en: textOf(it, "note", "en"), es: textOf(it, "note", "es") } };
    });
    return { pool: pool.length, want: x.pcount || pool.length, cards: cards };
  }
  /** The whole table set (the top). */
  function printPlan(items, s, opts) {
    var x = normalize(s), o = isMap(opts) ? opts : {};
    var lead = o.lang === "es" ? "es" : "en", L = printLang(x);
    var langs = L === "both" ? [lead, lead === "es" ? "en" : "es"] : [L];
    var box = G.sheetBox(x.paper, "portrait");
    var strip = x.info ? G.infoBox(box.area.w) : null;
    var size = printSize(x);
    var board = x.pwhat !== "cards" ? boardPlan(size, box, strip, langs.length) : null;
    var c = printCards(items, x);
    if (x.pwhat === "board") c.cards = [];
    // (a card's size in inches: a quarter of the body's height, half its width — given, not left to the browser, which
    // lays a page out again for print and sized a grid's rows by their words there)
    var room = bodyRoom(box, strip);
    var card = { w: Math.floor(room.w / 2 * 100) / 100, h: Math.floor(room.h / 4 * 100) / 100 };
    var pages = [];
    if (board) pages.push({ kind: "board" });
    for (var i = 0; i < c.cards.length; i += CARDS_PAGE) {
      var idx = [];
      for (var j = i; j < Math.min(i + CARDS_PAGE, c.cards.length); j++) idx.push(j);
      pages.push({ kind: "cards", cards: idx, from: i + 1, to: idx.length + i });
    }
    return {
      ok: pages.length > 0, paper: x.paper, box: box, strip: strip, langs: langs, lang: L, size: size, pieces: x.pieces,
      icons: PIECES[x.pieces].icons.slice(), words: PIECES[x.pieces].words.slice(), code: x.pcode || SAMPLE_CODE,
      board: board, card: card, cards: c.cards, want: x.pwhat === "board" ? 0 : c.want, pool: c.pool,
      short: x.pwhat !== "board" && x.pcount > 0 && c.pool < x.pcount, pages: pages, total: pages.length,
    };
  }

  /* ------------------------------------------------------------------ the no-JS sample */
  /** A 3 × 3 game the build draws for the page without JavaScript (the top). */
  function sample(items, s, code) {
    var x = normalize(s);
    x.size = 3;
    x.harvest = false;
    x.players = 2;
    var rand = G.rng(G.subSeed(str(code) || "GV65", "tic-tac-toe"));
    var st = newGame(x, { starter: 0, items: items, rand: rand }).state;
    for (var i = 0; i < SAMPLE_MOVES.length; i++) st = play(st, SAMPLE_MOVES[i], rand).state;
    var cells = [], q = null;
    for (i = 0; i < 9; i++) {
      var it = st.board[i] === -1 && st.cards[i] ? itemOf(items, st.cards[i]) : null;
      cells.push({ i: i, piece: st.board[i], theme: it ? it.theme : "", icon: it ? THEME_ICONS[it.theme] : "", win: st.line.indexOf(i) >= 0 });
      if (it && !q) {
        var keys = keysOk(st.opts[i]), o = keys ? choicesOf(it, keys) : options(it, CHOICES[x.qlevel], rand);
        q = { cell: i, id: it.id, theme: it.theme, icon: THEME_ICONS[it.theme], level: it.level,
          q: { en: textOf(it, "q", "en"), es: textOf(it, "q", "es") }, choices: o.choices, right: o.right,
          note: { en: textOf(it, "note", "en"), es: textOf(it, "note", "es") }, lang: x.qlang, out: [] };
      }
    }
    return { ok: true, size: 3, n: 3, k: 3, cells: cells, line: st.line.slice(), winner: st.winner, question: q,
      pieces: PIECES[x.pieces].icons.slice(), qlang: x.qlang };
  }

  /* ------------------------------------------------------------------ the module */
  root.GVTicTacToe = {
    VERSION: VERSION, LANGS: LANGS.slice(), QLANGS: QLANGS.slice(), SIZES: SIZES.slice(), ROW: copy(ROW),
    THEMES: THEMES.slice(), THEME_ICONS: copy(THEME_ICONS), DIFFS: DIFFS.slice(), QLEVELS: copy(QLEVELS),
    CHOICES: copy(CHOICES), ACCURACY: copy(ACCURACY), AI: copy(AI), BUDGET: copy(BUDGET), BUDGET_DEEP: BUDGET_DEEP, STARTS: STARTS.slice(),
    PIECES: copy(PIECES), BEST_OF: BEST_OF.slice(), NAME_MAX: NAME_MAX, MOVE_LIMIT: MOVE_LIMIT, MIN_CARDS: MIN_CARDS,
    THINK_MS: THINK_MS.slice(), COMPUTER: COMPUTER, SAMPLE_MOVES: SAMPLE_MOVES.slice(), OPEN: copy(OPEN),
    SETTINGS: copy(SETTINGS), DEFAULTS: defaults(),
    // the settings and the link
    normalize: normalize, starterOf: starterOf, nameOf: nameOf, encode: encode, decode: decode, fromHash: fromHash,
    // the board and a game
    geometry: geometry, newGame: newGame, play: play, legalMoves: legalMoves, wilting: wilting, status: status,
    // the computer
    think: think, thinkMs: thinkMs, scores3: scores3,
    // the cards
    eligible: eligible, themeCounts: themeCounts, ready: ready, newDeck: newDeck, deal: deal, options: options,
    question: question, help: help, answer: answer, computerAnswer: computerAnswer, randFrom: randFrom,
    // a series
    newSeries: newSeries, record: record, seriesLeft: seriesLeft,
    // the no-JS sample
    sample: sample,
    // the print stage
    PWHAT: PWHAT.slice(), PSIZES: PSIZES.slice(), PLANGS: PLANGS.slice(), PCOUNTS: PCOUNTS.slice(), PAPERS: PAPERS.slice(),
    PRINT_KEYS: PRINT_KEYS.slice(), CARDS_PAGE: CARDS_PAGE, SAMPLE_CODE: SAMPLE_CODE, LAY: copy(LAY), BOARD_MIN: BOARD_MIN,
    PIECE: copy(PIECE), SPARES: copy(SPARES),
    printSize: printSize, printLang: printLang, boardPlan: boardPlan, printCards: printCards, printPlan: printPlan,
  };
})(typeof window !== "undefined" ? window : globalThis);
