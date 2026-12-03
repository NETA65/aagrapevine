// The Grapevine & La Viña Crossword (Committee › Games: /games/crossword/, /es/games/crossword/) — its clues, read and
// checked once per build, exposed as `crossword` in every template:
//   crossword.file      the CSV's path ("content/games/crossword.csv")
//   crossword.found     false when the file is missing (then no clues, and a problem says so)
//   crossword.rows      the rows after the header
//   crossword.items     [{ id, theme, level, answer: { en, es }, clue: { en, es } }] — the rows that are on and have no
//                       mistake, in file order ("" in a language the row is not offered in)
//   crossword.problems  [{ where, en, es }] — every row left out and why
//   crossword.themes    the themes the clues use, in the builder's order (crossword-core.js THEMES, then a new one
//                       src/_i18n/crossword.json names)
// Reading and checking: eleventy/filters/crossword.js loadCrossword (content/games/README.md "Crossword" is the owner's
// guide to the CSV; tests/test_crossword_csv.py holds the fixtures and the real file to the rules). Problems never stop
// the build — they are written to the log ("[crossword] 2 problem(s) — left out:"); the Code check stops on the real
// file's instead (tests/test_crossword_csv.py Real: it must have none).
// For tests and previews, another file: CROSSWORD_CSV=…/x.csv.
// (Only the default export here: with a named one, Eleventy would hand the pages the module object instead.)
import { loadCrossword, logCrosswordProblems } from "../../eleventy/filters/crossword.js";

export default function () {
  const crossword = loadCrossword({ csv: process.env.CROSSWORD_CSV || "content/games/crossword.csv" });
  logCrosswordProblems(crossword.problems);
  return crossword;
}
