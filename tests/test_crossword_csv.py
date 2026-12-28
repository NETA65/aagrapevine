"""The crossword's clues (content/games/crossword.csv → the Grapevine & La Viña Crossword under Committee › Games,
/games/crossword/ and /es/games/crossword/): every row stays complete, correct and in line with AA's principles.

The rules are the build's own checker, eleventy/filters/crossword.js checkCrosswordCsv (which leaves a row with a
mistake out of the puzzles and writes it to the build's log); this file runs it in Node (tests/nodejs.py) on the
fixtures and on the committee's file — one checker, so the Code check and the build can never disagree. The rules
(aagrapevine-ops/r40/SPEC.md §5; the owner's guide is content/games/README.md "Crossword"):

  * the file: UTF-8 (a BOM is fine), commas, the first row the header; RFC 4180 quotes (booth.js parseCsv); a cell
    that opens a quote and never closes it is named, and its row left out;
  * the header: column names in any order and capitalization, unknown columns ignored, a known one twice named;
    id, theme and level needed;
  * each row (a blank row and a row whose id starts with "#" skipped; one switched off with on = no checked all the
    same, never used): a unique id (a–z, 0–9, dashes, 48 at most), on, theme (crossword-core.js THEMES, or a new one
    src/_i18n/crossword.json names), level 1–3; a language is offered with BOTH its answer and its clue; the answer
    3–15 letters in the grid (GVGames.letters: Ñ is a letter of its own in Spanish), 40 characters at most; the clue
    160 at most and never saying its own answer (a word, or as many words in a row as the answer has); no refused
    word (booth.js refusedIn: no donations, no contributions to Grapevine, no sales words, "document" not PDF …); two
    rows that are on never with the same answer letters in a language (the later one named and left out).

  * Fixtures — tests/fixtures/crossword_csv/*.csv, one kind of mistake each, named line by line (good.csv, pool.csv
    and long-clues.csv have none: pool.csv is the pool tests/test_r40_crossword.py builds its pages from,
    long-clues.csv the committee's clues of round 40 frozen, for its Large-print fit);
  * Rules    — a few rules best shown with a few lines of CSV; the constants (the columns, the lengths, the themes and
               their names) agree with the core and the words;
  * Real     — the real content/games/crossword.csv: no problem at all, its header the columns, at least 24 clues in
               each language, a source on every row, enough clues of each level for every difficulty, and a sheet of
               every difficulty in both languages with the level's words, on one page (in Large print too, at least
               the level's least words). A CONTENT test
               (scripts/ops/gate_tests.py): the Code check runs it, Website update leaves it out.

Skipped without Node.js or the site's npm packages (the checker imports the site's filters).

    python -m unittest tests.test_crossword_csv -v
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import ROOT, run_js  # noqa: E402

CSV_FILE = ROOT / "content" / "games" / "crossword.csv"
I18N_FILE = ROOT / "src" / "_i18n" / "crossword.json"
FIXTURES = ROOT / "tests" / "fixtures" / "crossword_csv"
COLUMNS = ["id", "on", "theme", "level", "answer_en", "clue_en", "answer_es", "clue_es", "source", "notes"]
THEMES = ["grapevine", "lavina", "books", "history", "service", "steps", "traditions", "concepts", "fun"]

# every fixture's problem lines: (where, the English line) — each also has a Spanish line (checked apart)
LINES = {
    "good.csv": [],
    "pool.csv": [],
    "long-clues.csv": [],
    "empty.csv": [("empty.csv", "the file is empty: the first row must be the header (id,on,theme,level,…)")],
    "bad-header.csv": [("bad-header.csv header", "the header (first row) has no theme column")],
    "bad-ids.csv": [
        ("bad-ids.csv row 2", "id is empty"),
        ("bad-ids.csv row 3 (Bad Id)", 'id "Bad Id": use only a–z, 0–9 and dashes (no spaces or capitals), at most 48 characters'),
        ("bad-ids.csv row 5 (twice)", 'id "twice" is already used in row 4'),
    ],
    "bad-fields.csv": [
        ("bad-fields.csv row 2 (on-maybe)", 'on "maybe": write yes or no'),
        ("bad-fields.csv row 3 (theme-empty)", f"theme is empty ({', '.join(THEMES)})"),
        ("bad-fields.csv row 4 (theme-unknown)", f'theme "sports" is not one of: {", ".join(THEMES)} — a new theme also needs its name '
                                                  'in src/_i18n/crossword.json ("crossword.theme.sports", in English and Spanish)'),
        ("bad-fields.csv row 5 (level-four)", 'level "4": write 1, 2 or 3'),
        ("bad-fields.csv row 6 (level-word)", 'level "easy": write 1, 2 or 3'),
    ],
    "bad-langs.csv": [
        ("bad-langs.csv row 2 (no-clue)", "answer_en and clue_en go together: the English clue is missing"),
        ("bad-langs.csv row 3 (no-answer)", "answer_en and clue_en go together: the English answer is missing"),
        ("bad-langs.csv row 4 (no-language)", "the row has no answer and clue in either language (answer_en + clue_en, answer_es + clue_es)"),
        ("bad-langs.csv row 5 (es-half)", "answer_es and clue_es go together: the Spanish clue is missing"),
    ],
    "bad-lengths.csv": [
        ("bad-lengths.csv row 2 (two-letters)", 'answer_en "A.A.": 2 letters in the grid (3 to 15)'),
        ("bad-lengths.csv row 3 (sixteen)", 'answer_en "Responsibilities": 16 letters in the grid (3 to 15)'),
        ("bad-lengths.csv row 4 (long-answer)", "answer_en: 41 characters (40 at most)"),
        ("bad-lengths.csv row 5 (long-clue)", "clue_en: 164 characters (160 at most)"),
    ],
    "bad-words.csv": [
        ("bad-words.csv row 2 (gives-away)", "clue_en says its own answer (Grapevine): use ____ for the blank"),
        ("bad-words.csv row 3 (gives-away-es)", "clue_es says its own answer (La Viña): use ____ for the blank"),
        ("bad-words.csv row 4 (refused)", 'clue_en: "donation" — Grapevine and La Viña take no donations (say “Carry the Message gift”)'),
        ("bad-words.csv row 5 (refused-pdf)", 'clue_en: "PDF" — say “document” instead'),
    ],
    "bad-twice.csv": [
        ("bad-twice.csv row 3 (again)", 'answer_en "Lavina" is the same answer as row 2 (first): a puzzle could hold it twice'),
        ("bad-twice.csv row 4 (again-es)", 'answer_es "Laviña" is the same answer as row 2 (first): a puzzle could hold it twice'),
    ],
    "bad-cells.csv": [
        ("bad-cells.csv row 4", 'a cell starts with a double quote (") that is never closed: everything after it was read as that one cell'),
        ("bad-cells.csv row 2 (comma)", "answer_es and clue_es go together: the Spanish clue is missing"),
    ],
}

LOAD_ALL = r"""
const { loadCrossword } = await imp("eleventy/filters/crossword.js");
const res = {};
for (const f of input.files) res[f] = loadCrossword({ csv: f });
out(res);
"""
CHECK = r"""
const { checkCrosswordCsv } = await imp("eleventy/filters/crossword.js");
out(input.cases.map((c) => checkCrosswordCsv(c.text, c.opts || {})));
"""
_LOADED: dict = {}


def load(case: unittest.TestCase, *files: Path) -> dict:
    """loadCrossword on each file (the build's own path: the file read, the BOM taken off) → {name: result}."""
    want = [str(f) for f in files if str(f) not in _LOADED]
    if want:
        r = run_js(case, LOAD_ALL, data={"files": want})
        _LOADED.update(r)
    return {Path(f).name: _LOADED[str(f)] for f in files}


def check(case: unittest.TestCase, *texts: str, opts: dict | None = None) -> list[dict]:
    return run_js(case, CHECK, data={"cases": [{"text": t, "opts": opts or {}} for t in texts]})


def csv(*rows: str) -> str:
    return "\n".join(["id,on,theme,level,answer_en,clue_en,answer_es,clue_es,source,notes", *rows]) + "\n"


class Fixtures(unittest.TestCase):
    def test_every_fixture_is_listed(self):
        self.assertEqual(sorted(p.name for p in FIXTURES.glob("*.csv")), sorted(LINES))

    def test_each_fixture_line_by_line(self):
        got = load(self, *(FIXTURES / f for f in LINES))
        for name, want in LINES.items():
            with self.subTest(fixture=name):
                problems = got[name]["problems"]
                self.assertEqual([(p["where"], p["en"]) for p in problems], want)
                for p in problems:
                    self.assertTrue(p["es"].strip(), f"a Spanish line for: {p['en']}")
                    self.assertNotEqual(p["es"], p["en"], "the Spanish line is in Spanish")

    def test_what_the_good_rows_become(self):
        g = load(self, FIXTURES / "good.csv")["good.csv"]
        self.assertTrue(g["found"])
        self.assertEqual(g["rows"], 6, "the rows after the header (blank and comment rows counted, not shown)")
        self.assertEqual(g["items"], [
            {"id": "good-one", "theme": "grapevine", "level": 1, "answer": {"en": "Grapevine", "es": "Grapevine"},
             "clue": {"en": "A clue, with a comma", "es": "Una pista, con una coma"}},
            {"id": "good-two", "theme": "lavina", "level": 2, "answer": {"en": "La Viña", "es": "La Viña"},
             "clue": {"en": "A clue on two lines", "es": "Una pista"}},
            {"id": "good-four", "theme": "fun", "level": 1, "answer": {"en": "", "es": "Café"},
             "clue": {"en": "", "es": "Una pista en español"}},
        ])
        self.assertEqual(g["themes"], ["grapevine", "lavina", "fun"], "the themes used, in the builder's order")
        pool = load(self, FIXTURES / "pool.csv")["pool.csv"]
        self.assertEqual(len(pool["items"]), 38, "pool.csv: every row but the one switched off")
        self.assertNotIn("fx-off", [i["id"] for i in pool["items"]])

    def test_a_missing_file(self):
        r = run_js(self, 'const { loadCrossword } = await imp("eleventy/filters/crossword.js");'
                         'out(loadCrossword({ csv: "tests/fixtures/crossword_csv/nope.csv" }));')
        self.assertFalse(r["found"])
        self.assertEqual(r["items"], [])
        self.assertEqual([p["where"] for p in r["problems"]], ["nope.csv"])


class Rules(unittest.TestCase):
    def test_bom_crlf_capitals_and_a_column_twice(self):
        text = "﻿ID,On,Theme,LEVEL,answer_en,clue_en,answer_en\r\nbom-row,,Grapevine,2,Meeting,A clue,Other\r\n"
        r = check(self, text)[0]
        self.assertEqual([(p["where"], p["en"]) for p in r["problems"]],
                         [("crossword.csv header", "column answer_en is in the header twice: the first one is used")])
        self.assertEqual(r["items"], [{"id": "bom-row", "theme": "grapevine", "level": 2,
                                       "answer": {"en": "Meeting", "es": ""}, "clue": {"en": "A clue", "es": ""}}])

    def test_a_new_theme_needs_its_words(self):
        text = csv("new-theme,,district,1,District,A clue,,,,")
        plain, named = check(self, text)[0], check(self, text, opts={"themeNames": ["district"]})[0]
        self.assertEqual(plain["items"], [])
        self.assertIn('theme "district" is not one of', plain["problems"][0]["en"])
        self.assertEqual([i["id"] for i in named["items"]], ["new-theme"])

    def test_letters_as_the_grid_counts_them(self):
        # Ñ is one letter in a Spanish grid; spaces, hyphens, apostrophes and accents do not count
        r = check(self, csv("ano,,fun,1,,,Año,Una pista,,", "ab-c,,fun,1,A-b,A clue,,,,", "bill,,books,1,Bill W.'s,A clue,,,,"))[0]
        self.assertEqual([i["id"] for i in r["items"]], ["ano", "bill"])
        self.assertEqual([p["en"] for p in r["problems"]], ['answer_en "A-b": 2 letters in the grid (3 to 15)'])

    def test_a_row_with_a_mistake_or_off_takes_no_part_in_the_same_answer(self):
        r = check(self, csv("broken,,fun,9,Coffee,A clue,,,,", "off,no,fun,1,Coffee,A clue,,,,", "kept,,fun,1,Coffee,Another clue,,,,"))[0]
        self.assertEqual([i["id"] for i in r["items"]], ["kept"])
        self.assertEqual([p["where"] for p in r["problems"]], ["crossword.csv row 2 (broken)"])

    def test_a_clue_may_name_other_words(self):
        # a clue's word that is only PART of the answer, or the answer inside a longer word, gives nothing away
        r = check(self, csv("part,,lavina,1,La Viña,The magazine in Spanish (La ____),La Viña,La revista en español,,",
                            "inside,,grapevine,1,Vine,Grapevine's last four letters,Vid,Planta de la uva,,"))[0]
        self.assertEqual(r["problems"], [])
        self.assertEqual(len(r["items"]), 2)

    def test_the_constants_agree_with_the_core_and_the_words(self):
        r = run_js(self, r"""
          const m = await imp("eleventy/filters/crossword.js");
          const X = m.crosswordCore();
          out({ columns: m.COLUMNS, limits: m.LIMITS, themes: m.themes(), core: X.THEMES, coreLimits: X.LIMITS,
                named: m.themeNamesOf(JSON.parse(fs.readFileSync("src/_i18n/crossword.json", "utf8"))) });""")
        self.assertEqual(r["columns"], COLUMNS)
        self.assertEqual(r["themes"], THEMES)
        self.assertEqual(r["core"], THEMES)
        self.assertEqual((r["limits"]["lettersMin"], r["limits"]["lettersMax"]), tuple(r["coreLimits"]["letters"]))
        self.assertEqual(r["limits"]["clue"], r["coreLimits"]["clue"])
        self.assertEqual(r["limits"]["answer"], r["coreLimits"]["answer"])
        self.assertEqual(r["named"], THEMES, "every theme has its name in English and Spanish, in the builder's order")


class Real(unittest.TestCase):
    """content/games/crossword.csv — the committee's clues (a CONTENT test: scripts/ops/gate_tests.py)."""

    @classmethod
    def setUpClass(cls):
        cls.text = CSV_FILE.read_text(encoding="utf-8")

    def real(self) -> dict:
        return load(self, CSV_FILE)["crossword.csv"]

    def test_no_problem_at_all(self):
        self.assertEqual([f"{p['where']}: {p['en']}" for p in self.real()["problems"]], [])

    def test_the_header_and_a_source_on_every_row(self):
        lines = self.text.lstrip("﻿").splitlines()
        self.assertEqual(lines[0].split(","), COLUMNS)
        import csv as pycsv
        rows = [r for r in pycsv.DictReader(self.text.lstrip("﻿").splitlines()) if r["id"] and not r["id"].startswith("#")]
        self.assertEqual([r["id"] for r in rows if not (r.get("source") or "").strip()], [], "where each fact was checked")

    def test_enough_clues_of_each_level_in_both_languages(self):
        items = self.real()["items"]
        for L in ("en", "es"):
            with self.subTest(lang=L):
                levels = [i["level"] for i in items if i["answer"][L]]
                self.assertGreaterEqual(len(levels), 24)
                self.assertGreaterEqual(sum(1 for v in levels if v == 1), 10, "Easy's 10 words (level 1)")
                self.assertGreaterEqual(sum(1 for v in levels if v <= 2), 15, "Medium's 15 words (levels 1–2)")
                self.assertGreaterEqual(len(levels), 22, "Hard's 22 words")

    def test_every_difficulty_makes_a_sheet_on_one_page(self):
        r = run_js(self, r"""
          const m = await imp("eleventy/filters/crossword.js");
          const X = m.crosswordCore();
          const items = m.loadCrossword({}).items;
          const res = [];
          for (const lang of ["en", "es"]) for (const level of ["easy", "medium", "hard"]) for (const code of ["GV65", "K7Q2", "MNP3"])
          for (const large of [false, true]) for (const orient of large ? ["portrait", "landscape"] : ["portrait"]) {
            const s = X.normalize({ lang, level, code, large, orient });
            const sh = X.sheet(items, s, 0, null);
            res.push({ lang, level, code, large, orient, min: X.rules(s).min, placed: sh.placed, ok: sh.plan.ok, cut: sh.cut,
                       problems: X.verify(sh), clue: sh.plan.cluePt });
          }
          out(res);""")
        for x in r:
            with self.subTest(lang=x["lang"], level=x["level"], code=x["code"], large=x["large"], orient=x["orient"]):
                self.assertEqual(x["problems"], [])
                self.assertTrue(x["ok"], "on one page")
                if not x["large"]:
                    self.assertEqual(x["cut"], 0, "nothing taken off to fit")
                self.assertGreaterEqual(x["placed"], x["min"], "the level's words")
                self.assertGreaterEqual(x["clue"], 11 if x["large"] else 7)

    def test_no_sheet_holds_a_clue_that_gives_another_answer_away(self):
        """Round 40's review found 1 sheet in 7 printing a clue that says another answer of the sheet as a plural or a
        possessive ("Dr. Bob's" beside BOB, "RLVs" beside RLV, "Awakenings" beside AWAKENING): over Easy, Medium and
        Hard × both languages × many codes, no clue of a sheet says another of its answers in any of its forms
        (GVCrossword.formsOf), the subject words aside (those at least 3 clues and 5 % of the pool name)."""
        r = run_js(self, r"""
          const m = await imp("eleventy/filters/crossword.js");
          const X = m.crosswordCore(), G = (await imp("eleventy/game-cores.js")).gamesCore();
          const items = m.loadCrossword({}).items;
          const split = /[\s\/,;:.!?¿¡()«»"“”]+/;
          const says = (clue, letters, n, L) => {
            const ws = clue.split(split).map((w) => G.letters(w, L)).filter(Boolean), f = new Set(X.formsOf(letters));
            for (const k of new Set([1, n])) for (let j = 0; j + k <= ws.length; j++) if (f.has(ws.slice(j, j + k).join(""))) return true;
            return false;
          };
          const found = [], rand = G.rng("crossword-giveaways");
          let sheets = 0;
          for (let i = 0; i < 40; i++) for (const lang of ["en", "es"]) for (const level of ["easy", "medium", "hard"]) {
            const s = X.normalize({ lang, level, code: G.newCode(rand, 5) });
            const pool = X.pool(items, s).words, sh = X.sheet(items, s, i % 3, null), es = sh.across.concat(sh.down);
            sheets++;
            for (const b of es) {
              const n = b.answer.trim().split(/\s+/).length;
              const named = pool.filter((w) => w.letters !== b.letters && says(w.clue, b.letters, n, lang)).length;
              if (named >= 3 && named >= pool.length * 0.05) continue;
              for (const a of es) if (a !== b && says(a.clue, b.letters, n, lang)) found.push(`${s.lang} ${s.level} ${s.code}: "${a.clue}" gives ${b.letters} away`);
            }
          }
          out({ sheets, found });""")
        self.assertEqual(r["sheets"], 240)
        self.assertEqual(r["found"], [])


if __name__ == "__main__":
    unittest.main()
