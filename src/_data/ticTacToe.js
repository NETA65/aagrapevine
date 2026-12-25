// Three on the Vine / Tres en racimo (Committee › Games: /games/tic-tac-toe/, /es/games/tic-tac-toe/) — its question
// cards, read and checked once per build, exposed as `ticTacToe` in every template:
//   ticTacToe.file      the CSV's path ("content/games/tic-tac-toe.csv")
//   ticTacToe.found     false when the file is missing (then no cards: the game plays without Questions, and a
//                       problem says so)
//   ticTacToe.rows      the rows after the header
//   ticTacToe.items     [{ id, theme, level, q, a, note: { en, es }, x: { en: [3], es: [3] } }] — the rows that are on
//                       and have no mistake, in file order ("" / [] in a language the row is not offered in)
//   ticTacToe.problems  [{ where, en, es }] — every row left out and why
//   ticTacToe.themes    the themes the cards use, in the game's order (tic-tac-toe-core.js THEMES)
//   ticTacToe.counts    { en, es }: each language's complete rows, by level and by theme (filters/tic-tac-toe.js
//                       bankCounts)
//   ticTacToe.short     where the bank is under its targets (SPEC §Q: 60 complete rows a language, 4 level-1 rows of
//                       every theme, 30 of levels 2–3; [] when it holds them all)
// Reading and checking: eleventy/filters/tic-tac-toe.js loadTicTacToe (content/games/README.md "Three on the Vine" is
// the owner's guide to the CSV; tests/test_tic_tac_toe_csv.py holds the fixtures and the real file to the rules).
// Problems never stop the build — they are written to the log ("[tic-tac-toe] 2 problem(s) — left out:"); the Code
// check stops on the real file's instead (tests/test_tic_tac_toe_csv.py Real: it must have none).
// For tests and previews, another file: TTT_CSV=…/x.csv.
// (Only the default export here: with a named one, Eleventy would hand the pages the module object instead.)
import { loadTicTacToe, logTicTacToeProblems } from "../../eleventy/filters/tic-tac-toe.js";

export default function () {
  const ttt = loadTicTacToe({ csv: process.env.TTT_CSV || "content/games/tic-tac-toe.csv" });
  logTicTacToeProblems(ttt.problems, ttt.short);
  return ttt;
}
