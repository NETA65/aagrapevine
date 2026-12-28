"""Three on the Vine's question cards (content/games/tic-tac-toe.csv → the game under Committee › Games,
/games/tic-tac-toe/ and /es/games/tic-tac-toe/): every row stays complete, true and in line with AA's principles.

The rules are the build's own checker, eleventy/filters/tic-tac-toe.js checkTicTacToeCsv (which leaves a row with a
mistake out of the game and writes it to the build's log); this file runs it in Node (tests/nodejs.py) on the fixtures
and on the committee's file — one checker, so the Code check and the build can never disagree. The rules
(aagrapevine-ops/r52/SPEC.md §Q; the owner's guide is content/games/README.md "Three on the Vine"):

  * the file: UTF-8 (a BOM is fine), commas, the first row the header; RFC 4180 quotes (booth.js parseCsv); a cell that
    opens a quote and never closes it is named, and its row left out; a row with more cells than the header is named;
  * the header: column names in any order and capitalization, unknown columns ignored, a known one twice named; id,
    theme, level and source needed;
  * each row (a blank row and a row whose id starts with "#" — a comment — skipped; one switched off with on = no
    checked all the same, never used): a unique id (a–z, 0–9, dashes, 48 at most), on, theme (the core's
    THEMES), level 1–3, a source; a language complete (q, a, x1–x3; the note optional) or wholly blank, at least one
    complete; the question 140 characters at most, each answer 48, the note 160; the four answers all different
    (capitals, accents and punctuation aside); the question never holding its answer; no refused word (tttRefusedIn:
    booth.js refusedIn — PDF, donations, contributions to Grapevine … — then prices and sales, last names, drinking,
    the site's wording); two rows that are on never with the same question in a language.

  * Fixtures — tests/fixtures/tic_tac_toe_csv/*.csv, one kind of mistake each, named line by line (good.csv has none);
  * Rules    — a few rules best shown with a few lines of CSV; the refused words on real sentences (Spanish "sale" is
               "comes out", a book title says "Free" or "a Bar"); the constants agree with the core;
  * Real     — the real content/games/tic-tac-toe.csv: no problem at all, its header exactly the columns, a source on
               every row, every theme with 4 level-1 cards in each language, every difficulty and language with enough
               cards to start (and a 3 × 3 board without a card twice), and the bank's targets (SPEC §Q: 60 rows a
               language, 30 of levels 2–3). A CONTENT test (scripts/ops/gate_tests.py): the Code check runs it, Website update leaves it out.

Skipped without Node.js or the site's npm packages (the checker imports the site's filters).

    python -m unittest tests.test_tic_tac_toe_csv -v
"""
from __future__ import annotations

import csv as pycsv
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import ROOT, run_js  # noqa: E402

CSV_FILE = ROOT / "content" / "games" / "tic-tac-toe.csv"
FIXTURES = ROOT / "tests" / "fixtures" / "tic_tac_toe_csv"
COLUMNS = ["id", "on", "theme", "level", "q_en", "a_en", "x1_en", "x2_en", "x3_en", "note_en",
           "q_es", "a_es", "x1_es", "x2_es", "x3_es", "note_es", "source", "notes"]
THEMES = ["grapevine", "lavina", "history", "books", "steps", "traditions", "concepts", "service", "fun"]
TH = ", ".join(THEMES)
SALES = "no prices or sales words: a card tells a fact, it never sells (attraction, not promotion)"

# every fixture's problem lines: (where, the English line) — each also has a Spanish line (checked apart)
LINES = {
    "good.csv": [],
    "empty.csv": [("empty.csv", "the file is empty: the first row must be the header (id,on,theme,level,q_en,…)")],
    "bad-header.csv": [("bad-header.csv header", "the header (first row) has no source column")],
    "bad-ids.csv": [
        ("bad-ids.csv row 2", "id is empty"),
        ("bad-ids.csv row 3 (Bad Id)", 'id "Bad Id": use only a–z, 0–9 and dashes (no spaces or capitals), at most 48 characters'),
        ("bad-ids.csv row 5 (twice)", 'id "twice" is already used in row 4'),
    ],
    "bad-fields.csv": [
        ("bad-fields.csv row 2 (on-maybe)", 'on "maybe": write yes or no'),
        ("bad-fields.csv row 3 (theme-empty)", f"theme is empty ({TH})"),
        ("bad-fields.csv row 4 (theme-unknown)", f'theme "sports" is not one of: {TH}'),
        ("bad-fields.csv row 5 (level-four)", 'level "4": write 1, 2 or 3'),
        ("bad-fields.csv row 6 (level-word)", 'level "easy": write 1, 2 or 3'),
        ("bad-fields.csv row 7 (no-source)", "source is empty: say where the fact was checked (a factbase id, a page, P-52 p. 17 …)"),
    ],
    "bad-langs.csv": [
        ("bad-langs.csv row 2 (en-half)", "the English card is not complete — x3_en missing (a language is complete: q, a, x1, x2, x3 — or wholly blank)"),
        ("bad-langs.csv row 3 (note-alone)", "note_es without a card: a language is complete (q_es, a_es, x1_es–x3_es) or wholly blank"),
        ("bad-langs.csv row 4 (no-language)", "the row has no complete language (q, a, x1, x2 and x3 in English or in Spanish)"),
        ("bad-langs.csv row 5 (es-half)", "the Spanish card is not complete — a_es missing (a language is complete: q, a, x1, x2, x3 — or wholly blank)"),
    ],
    "bad-lengths.csv": [
        ("bad-lengths.csv row 2 (long-question)", "q_en: 141 characters (140 at most)"),
        ("bad-lengths.csv row 3 (long-answer)", "a_en: 49 characters (48 at most)"),
        ("bad-lengths.csv row 4 (long-note)", "note_es: 161 characters (160 at most)"),
    ],
    "bad-options.csv": [
        ("bad-options.csv row 2 (same-choice)", 'a_en and x1_en are the same answer ("cafe"): every choice must differ'),
        ("bad-options.csv row 3 (same-choice-es)", 'x1_es and x2_es are the same answer ("¡Falsa UNO!"): every choice must differ'),
        ("bad-options.csv row 4 (gives-away)", 'q_en gives its own answer away ("Grapevine")'),
    ],
    "bad-words.csv": [
        ("bad-words.csv row 2 (word-pdf)", 'q_en: "PDF" — say “document” instead'),
        ("bad-words.csv row 3 (word-donation)", 'x1_en: "donation" — Grapevine and La Viña take no donations (say “Carry the Message gift”)'),
        ("bad-words.csv row 4 (word-price)", f'q_es: "precio" — {SALES}'),
        ("bad-words.csv row 5 (word-name)", 'q_en: "Wilson" — first names only (Bill W., Dr. Bob, Lois W.), never a last name: anonymity'),
        ("bad-words.csv row 6 (word-drink)", 'note_en: "drink" — nothing about drinking itself: the cards are about Grapevine, La Viña and AA'),
        ("bad-words.csv row 7 (word-site)", "q_en: \"quiz\" — the site's wording: AA shares experience (never quiz, lesson, class, teach …), a service is a position, never a job"),
    ],
    "bad-twice.csv": [
        ("bad-twice.csv row 4 (again)", "q_en is the same question as row 2 (first)"),
        ("bad-twice.csv row 5 (again-es)", "q_es is the same question as row 2 (first)"),
    ],
    "bad-cells.csv": [
        ("bad-cells.csv row 3", 'a cell starts with a double quote (") that is never closed: everything after it was read as that one cell'),
        ("bad-cells.csv row 2 (comma)", "the row has 19 cells but the header has 18: a comma inside a text needs the whole cell in double quotes"),
    ],
}
# what a fixture keeps (the rows without a mistake, on)
KEPT = {"good.csv": ["good-both", "good-en", "good-es"], "bad-ids.csv": ["twice"], "bad-twice.csv": ["first"]}

LOAD_ALL = r"""
const { loadTicTacToe } = await imp("eleventy/filters/tic-tac-toe.js");
const res = {};
for (const f of input.files) res[f] = loadTicTacToe({ csv: f });
out(res);
"""
CHECK = r"""
const { checkTicTacToeCsv } = await imp("eleventy/filters/tic-tac-toe.js");
out(input.cases.map((c) => checkTicTacToeCsv(c.text, c.opts || {})));
"""
_LOADED: dict = {}


def load(case: unittest.TestCase, *files: Path) -> dict:
    """loadTicTacToe on each file (the build's own path: the file read, the BOM taken off) → {name: result}."""
    want = [str(f) for f in files if str(f) not in _LOADED]
    if want:
        _LOADED.update(run_js(case, LOAD_ALL, data={"files": want}))
    return {Path(f).name: _LOADED[str(f)] for f in files}


def check(case: unittest.TestCase, *texts: str) -> list[dict]:
    return run_js(case, CHECK, data={"cases": [{"text": t} for t in texts]})


def csv(*rows: str) -> str:
    return "\n".join([",".join(COLUMNS), *rows]) + "\n"


def row(cid: str, en: str = "Q?,Yes,No,Maybe,Never,", es: str = "¿P?,Sí,No,Quizás,Nunca,", theme: str = "fun", level: str = "1",
        on: str = "yes", source: str = "src") -> str:
    return f"{cid},{on},{theme},{level},{en},{es},{source},"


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
                self.assertEqual([i["id"] for i in got[name]["items"]], KEPT.get(name, []))

    def test_what_the_good_rows_become(self):
        g = load(self, FIXTURES / "good.csv")["good.csv"]
        self.assertTrue(g["found"])
        self.assertEqual(g["rows"], 6, "the rows after the header (blank and comment rows counted, not used)")
        both, en, es = g["items"]
        self.assertEqual(both, {"id": "good-both", "theme": "grapevine", "level": 1,
                                "q": {"en": "Which magazine, in English, began in 1944?", "es": "¿Qué revista en inglés nació en 1944?"},
                                "a": {"en": "Grapevine", "es": "Grapevine"},
                                "x": {"en": ["La Viña", "The Big Book", "Box, with a comma"], "es": ["La Viña", "El Libro Grande", "Una caja"]},
                                "note": {"en": "Its first issue had eight pages.", "es": ""}})
        self.assertEqual((en["theme"], en["level"], en["q"]["es"], en["x"]["es"]), ("fun", 2, "", []), "capitals ignored in a theme")
        self.assertEqual((es["level"], es["q"]["en"], es["note"]["es"]), (3, "", "Es bimestral."))
        self.assertEqual(g["themes"], ["grapevine", "lavina", "fun"], "the themes used, in the game's order")
        self.assertEqual(g["counts"]["en"]["rows"], 2)
        self.assertEqual(g["counts"]["es"]["levels"], {"1": 1, "2": 0, "3": 1})
        self.assertEqual({s["what"] for s in g["short"]}, {"rows", "level1", "upper"}, "a small file is under its targets")

    def test_a_missing_file(self):
        r = run_js(self, 'const { loadTicTacToe } = await imp("eleventy/filters/tic-tac-toe.js");'
                         'out(loadTicTacToe({ csv: "tests/fixtures/tic_tac_toe_csv/nope.csv" }));')
        self.assertFalse(r["found"])
        self.assertEqual(r["items"], [])
        self.assertEqual([p["where"] for p in r["problems"]], ["nope.csv"])


class Rules(unittest.TestCase):
    def test_bom_crlf_capitals_and_a_column_twice(self):
        head = "\ufeffID,On,Theme,LEVEL,Q_EN,A_EN,X1_EN,X2_EN,X3_EN,a_en,Source"
        r = check(self, head + "\r\nbom-row,,Fun,2,Q?,Yes,No,Maybe,Never,Other,src\r\n")[0]
        self.assertEqual([(p["where"], p["en"]) for p in r["problems"]],
                         [("tic-tac-toe.csv header", "column a_en is in the header twice: the first one is used")])
        self.assertEqual([(i["id"], i["theme"], i["level"], i["a"]["en"]) for i in r["items"]], [("bom-row", "fun", 2, "Yes")])

    def test_comment_rows_and_switched_off_rows(self):
        r = check(self, csv("#seed,,,,,,,,,,,,,,,,,a comment", row("on-row"), row("off-row", on="no", en="Q2?,Yes,No,Maybe,Never,", es="¿P2?,Sí,No,Quizás,Nunca,")),
                  csv("# a note", row("plain")), csv(row("broken-off", on="no", level="9")))
        self.assertEqual([i["id"] for i in r[0]["items"]], ["on-row"])
        self.assertEqual([i["id"] for i in r[1]["items"]], ["plain"], "a comment row is skipped")
        self.assertEqual((r[0]["problems"], r[1]["problems"]), ([], []))
        self.assertNotIn("seed", r[0], "no seed bank any more: the targets always hold")
        self.assertEqual([p["where"] for p in r[2]["problems"]], ["tic-tac-toe.csv row 2 (broken-off)"], "a row switched off is checked too")

    def test_the_answer_inside_a_longer_word_gives_nothing_away(self):
        r = check(self, csv(row("inside", en="What grows on the Grapevine’s logo?,Grape,Leaf,Rose,Oak,"),
                            row("part", en="Which magazine is La Viña’s sister?,Grapevine,Box,Book,Card,", es="¿Cuál es la revista hermana de La Viña?,Grapevine,La caja,El libro,La tarjeta,"),
                            row("accent", en="Q?,Yes,No,Maybe,Never,", es="¿Qué número sale en 1996?,1996,1950,1975,2010,")))[0]
        self.assertEqual([p["en"] for p in r["problems"]], ['q_es gives its own answer away ("1996")'])
        self.assertEqual([i["id"] for i in r["items"]], ["inside", "part"])

    def test_refused_words_on_real_sentences(self):
        r = run_js(self, r"""
          const { tttRefusedIn } = await imp("eleventy/filters/tic-tac-toe.js");
          out(input.texts.map((t) => tttRefusedIn(t).map((h) => h.word)));""", data={"texts": [
            "¿Cada cuánto sale La Viña?", "Happy, Joyous & Free", "A Rabbit Walks into a Bar", "Bill W. and Dr. Bob",
            "a desire to stop drinking", "On sale now!", "It costs $5", "La Viña vino a AA en 1996", "Grapevine", "of course",
            "una clase de AA", "the GVR job", "El precio", "subscribe now", "contributions to the Grapevine", "Smith",
            "Victor E. comes close to a drink", "the bot", "un trago", "the Self-Support card", "Quizás", "a quiz", "quizzes"]})
        self.assertEqual(r, [[], [], [], [], ["drinking"], ["On sale"], ["costs"], [], [], ["course"], ["clase"], ["job"], ["precio"],
                             ["subscribe now"], ["contributions to the Grapevine"], ["Smith"], ["drink"], ["bot"], ["trago"], [], [], ["quiz"],
                             ["quizzes"]])

    def test_the_constants_agree_with_the_core(self):
        r = run_js(self, r"""
          const m = await imp("eleventy/filters/tic-tac-toe.js");
          const T = m.tttCore();
          out({ columns: m.COLUMNS, limits: m.LIMITS, targets: m.TARGETS, themes: m.themes(), core: T.THEMES, fold: m.fold("¡Ésta, ES—la Viña!") });""")
        self.assertEqual(r["columns"], COLUMNS)
        self.assertEqual(r["themes"], THEMES)
        self.assertEqual(r["core"], THEMES)
        self.assertEqual(r["limits"], {"id": 48, "q": 140, "option": 48, "note": 160})
        self.assertEqual(r["targets"], {"rows": 60, "level1": 4, "upper": 30})
        self.assertEqual(r["fold"], "esta es la vina")


class Real(unittest.TestCase):
    """content/games/tic-tac-toe.csv — the committee's question cards (a CONTENT test: scripts/ops/gate_tests.py)."""

    @classmethod
    def setUpClass(cls):
        cls.text = CSV_FILE.read_text(encoding="utf-8")

    def real(self) -> dict:
        return load(self, CSV_FILE)["tic-tac-toe.csv"]

    def rows(self) -> list[dict]:
        return [r for r in pycsv.DictReader(self.text.lstrip("\ufeff").splitlines()) if r["id"] and not r["id"].startswith("#")]

    def test_no_problem_at_all(self):
        self.assertEqual([f"{p['where']}: {p['en']}" for p in self.real()["problems"]], [])

    def test_the_header_and_a_source_on_every_row(self):
        self.assertEqual(self.text.lstrip("\ufeff").splitlines()[0].split(","), COLUMNS)
        self.assertEqual([r["id"] for r in self.rows() if not (r.get("source") or "").strip()], [], "where each fact was checked")

    def test_every_theme_has_four_easy_cards_in_each_language(self):
        counts = self.real()["counts"]
        for L in ("en", "es"):
            for t in THEMES:
                with self.subTest(lang=L, theme=t):
                    self.assertGreaterEqual(counts[L]["themes"][t]["1"], 4)

    def test_every_difficulty_and_language_can_start(self):
        r = run_js(self, r"""
          const m = await imp("eleventy/filters/tic-tac-toe.js");
          const T = m.tttCore(), G = (await imp("eleventy/game-cores.js")).gamesCore(), items = m.loadTicTacToe({}).items;
          const res = [];
          for (const qlang of T.QLANGS) for (const qlevel of T.DIFFS) {
            const s = T.normalize({ qlang, qlevel }), ready = T.ready(items, s);
            const g = T.newGame(s, { items, rand: G.rng(`real-${qlang}-${qlevel}`) }).state;
            res.push({ qlang, qlevel, ready, cards: g.cards });
          }
          out(res);""")
        for x in r:
            with self.subTest(qlang=x["qlang"], qlevel=x["qlevel"]):
                self.assertTrue(x["ready"]["ok"])
                self.assertGreaterEqual(x["ready"]["count"], 9, "a 3 × 3 board without a card twice")
                self.assertEqual(len(set(x["cards"])), 9)

    def test_the_bank_holds_its_targets(self):
        real = self.real()
        self.assertEqual([s["en"] for s in real["short"]], [])
        self.assertGreaterEqual(len(real["items"]), 120, "the fact-checked bank of round 52: 135 cards")


if __name__ == "__main__":
    unittest.main()
