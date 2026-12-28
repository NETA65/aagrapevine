// The Word Search (Committee › Games: /games/word-search/, /es/games/word-search/) — the committee's list of words,
// read and checked once per build, exposed as `wordsearch` in every template:
//   wordsearch.file      the CSV's path ("content/games/word-search.csv")
//   wordsearch.found     false when the file is missing (then no words, and a problem says so)
//   wordsearch.rows      the rows after the header
//   wordsearch.items     [{ id, theme, level, en, es, hint: { en, es } }] — the rows that are on and have no mistake,
//                        in file order (a language the row is not offered in is "")
//   wordsearch.problems  [{ where, en, es }] — every row left out and why
//   wordsearch.themes    the themes in the builder's order (grapevine … fun, then any new one
//                        src/_i18n/word-search.json names)
// Reading and checking: eleventy/filters/word-search.js loadWordSearch (content/games/README.md "Word Search" is the
// owner's guide to the CSV; tests/test_word_search_csv.py the Python twin of its checks). Problems never stop the
// build — they are written to the log ("[word-search] 2 problem(s) — left out:"); the Code check stops on the real
// file's instead (tests/test_word_search_csv.py Real: it must have none).
// For tests and previews, another file: WORDSEARCH_CSV=…/x.csv.
// (Only the default export here: with a named one, Eleventy would hand the pages the module object instead.)
import { loadWordSearch, logWordSearchProblems } from "../../eleventy/filters/word-search.js";

export default function () {
  const ws = loadWordSearch({ csv: process.env.WORDSEARCH_CSV || "content/games/word-search.csv" });
  logWordSearchProblems(ws.problems);
  return ws;
}
