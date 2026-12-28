"""Round 40 · the Grapevine & La Viña Crossword (Committee › Games: /games/crossword/ and /es/games/crossword/,
src/pages/games-crossword.njk) — its logic, src/assets/js/crossword-core.js (window.GVCrossword, on games-core.js's
GVGames), run in Node.js in a vm context as the build runs it (eleventy/game-cores.js gameCore), and the pages a build
makes of it. What a browser shows — the builder, the preview, printing, the PDF's pages — is
tests/browser/test_r40_crossword.py; the clues' file and its checker, tests/test_crossword_csv.py.

  * Module     — the module's names; its plain-script syntax (an older phone runs it: no ?. or ??, no arrow functions,
                 no let / const) and its purity (no page, storage, network, clock or Math.random); the build's filter
                 runs this very file.
  * Settings   — normalize: the defaults, a base (the /es/ page's), every value safe from anything (junk, the wrong
                 types, Object.prototype's names, a few hundred seeded random objects: it never throws); rules: what
                 each level means, Large print's fewer words.
  * Link       — encode / decode / fromHash: a round trip over a few hundred seeded random settings gives normalize(s)
                 back; only what differs from the defaults (and the language, the level, the code) goes in; an address
                 with none of its keys is no link; hostile hashes never throw.
  * Words      — enumOf ("(8)", "(4,2,3)", "(6-4)", Ñ one letter in Spanish); parseMine (ANSWER | clue, a tab, comments,
                 every problem by its line: no "|", the letters, the clue, twice, too many lines); the bank's order (Ñ
                 after N); wordsFor.
  * Pool       — the sheet's language only, themes off, the levels, one answer once, the typed clues first, "Only my
                 clues", the counts of each theme, too few clues.
  * Layout     — hundreds of sheets (every difficulty × both languages × Letter / A4 × portrait / landscape × Large print
                 × many codes): each a standard crossword (GVCrossword.verify: every run of letters a word of the lists
                 and the other way round, one connected grid, words crossing only on the same letter, numbers in
                 reading order), within MAX_SIDE, every word asked for placed and the level's words at the least; the
                 lists sorted by number, each entry's length and enumeration its answer's; the bank; the same code and
                 settings the same sheet (another code, another sheet; "All the same" one puzzle).
  * Swap       — a typed answer that cannot cross any word is left out and NAMED, the sheet still has every word asked
                 for (a word of the pool takes its place); with only the typed clues, the sheet has fewer words.
  * Apart      — no clue of a sheet says another of its answers (SERENITY's "Serenity Prayer" and PRAYER never on one
                 sheet, a typed clue's word never with it) while the pool has other words; a word many clues name
                 (Grapevine: the subject) stays an answer; with no other words, both are used.
  * Reveal     — the first letters, N random letters, never every letter of an answer, at most a third of the squares.
  * Fit        — the one-page fit: never a clue under 7 pt (11 in Large print), a number under 7 pt (9), a square under
                 its smallest; the parts' heights add up to the page; a sheet that cannot fit is given fewer words
                 (cut, said by the builder) and then fits; the clue lines are estimated wider than Inter draws them;
                 Large print keeps every word of Easy, Medium and Hard (6, 9, 12) on one page with clues as long as
                 the committee's (tests/fixtures/crossword_csv/long-clues.csv: a big grid is laid out again tighter
                 before a word is taken off).
  * Page       — a build of the two pages from the fixture pool (tests/fixtures/crossword_csv/pool.csv, never the
                 committee's file): the head, the breadcrumb (Home › Games › Crossword), the menu marking Committee ›
                 Games, the one stylesheet, the scripts in their order, the shared words (#gm-ui, #gm-sheet), #xw-data;
                 the no-JS SAMPLE sheet — Easy, the page's language, code GV65 — is the very sheet the core makes (its
                 sizes, its squares and numbers, its clues, its bank, its small print), in the same markup the builder
                 draws (crossword.js sheetEl); the site search and the sitemap; the Games hub's card.
  * Strings    — every crossword.* key in English and Spanish; La Viña first in Spanish; the AA wording.

Skipped without Node.js (tests/nodejs.py); the Page class also needs the site's npm packages.

    python -m unittest tests.test_r40_crossword -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import csv
import json
import random
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import ROOT, run_js  # noqa: E402

CORE = "src/assets/js/crossword-core.js"
POOL = ROOT / "tests" / "fixtures" / "crossword_csv" / "pool.csv"
# the committee's clues of round 40, frozen: clues and answers as long as the real ones (never the committee's file)
LONG = ROOT / "tests" / "fixtures" / "crossword_csv" / "long-clues.csv"
LANGS = ("en", "es")
PAGE = {"en": "/games/crossword/", "es": "/es/games/crossword/"}
HUB = {"en": "/games/", "es": "/es/games/"}
INDEX = {"en": "/search-index.json", "es": "/es/search-index.json"}
CODE = re.compile(r"^[ABCDEFGHJKMNPQRSTUVWXYZ2-9]{4,6}$")


def fixture_items(path: Path = POOL) -> list[dict]:
    """pool.csv (or another clean fixture) as the build's checker gives it (every row on, in file order)."""
    out = []
    with path.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["on"].strip().lower() == "no":
                continue
            out.append({"id": r["id"], "theme": r["theme"], "level": int(r["level"]),
                        "answer": {"en": r["answer_en"], "es": r["answer_es"]}, "clue": {"en": r["clue_en"], "es": r["clue_es"]}})
    return out


ITEMS = fixture_items()

LOAD = r"""
import vm from "node:vm";
const vmctx = vm.createContext({ console, window: {} });
vm.runInContext(fs.readFileSync("src/assets/js/games-core.js", "utf8"), vmctx, { filename: "games-core.js" });
vm.runInContext(fs.readFileSync("src/assets/js/crossword-core.js", "utf8"), vmctx, { filename: "crossword-core.js" });
const X = vmctx.window.GVCrossword, G = vmctx.window.GVGames;
const items = input.items;
const plain = (v) => JSON.parse(JSON.stringify(v));
const polluted = () => Object.keys(Object.prototype).length + vm.runInContext("Object.keys(Object.prototype).length", vmctx);
"""


def core(case: unittest.TestCase, js: str, data: dict | None = None, items: list | None = None):
    """Run `js` (it calls out(value)) with GVCrossword as X and GVGames as G, on `items` (the fixture pool)."""
    return run_js(case, LOAD + js, data={"items": ITEMS if items is None else items, **(data or {})}, needs_modules=False)


def i18n() -> dict:
    out: dict = {}
    for f in sorted((ROOT / "src" / "_i18n").glob("*.json")):
        out.update(json.loads(f.read_text(encoding="utf-8")))
    return out


# ---------------------------------------------------------------------------------------------- the module
class Module(unittest.TestCase):
    API = ["VERSION", "LANGS", "LEVELS", "THEMES", "PRESETS", "LIMITS", "LARGE_SHARE", "LARGE_COUNT", "POOL_MIN", "ATTEMPTS", "MAX_SIDE",
           "ASPECT", "CELL", "PT", "LARGE", "MARGIN", "MIN_PT", "WORDS", "DEFAULTS", "normalize", "rules", "encode",
           "decode", "fromHash", "enumOf", "parseMine", "wordsFor", "cmpLetters", "formsOf", "pool", "themeCounts", "layout",
           "number", "verify", "gridBox", "fit", "introOf", "linesOf", "columnsHeight", "sheet", "sheets"]

    def test_the_module_and_its_plain_script(self):
        r = core(self, "out({ keys: Object.keys(X), minPt: X.MIN_PT, defaults: X.DEFAULTS, levels: X.LEVELS, version: X.VERSION });")
        self.assertEqual(r["keys"], self.API)
        self.assertEqual(r["minPt"], 7)
        self.assertEqual(r["levels"], ["easy", "medium", "hard", "custom"])
        self.assertRegex(r["version"], r"^\d+\.\d+\.\d+$")
        self.assertEqual(r["defaults"]["level"], "easy")
        src = (ROOT / CORE).read_text(encoding="utf-8")
        code = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
        code = "\n".join(line.split("//")[0] for line in code.splitlines())
        self.assertNotRegex(code, r"\?\.[A-Za-z_(\[]|\?\?|^\s*(import|export)\s")
        for bad in ("=>", "let ", "const ", "class ", "async ", "document", "window.", "localStorage", "fetch(", "navigator",
                    "XMLHttpRequest", "location", "Date.now", "new Date", "innerHTML", "eval(", "Math.random", "crypto.",
                    "Math.log", "Math.pow", "Math.exp"):
            self.assertNotIn(bad, code, bad)
        self.assertIn('typeof window !== "undefined" ? window : globalThis', code)
        self.assertIn("var G = root.GVGames;", code, "built on games-core.js")

    def test_the_build_runs_this_very_file(self):
        f = (ROOT / "eleventy" / "filters" / "crossword.js").read_text(encoding="utf-8")
        self.assertIn(f'const CORE = "{CORE}";', f)
        self.assertIn('gameCore(CORE, "GVCrossword")', f)
        page = (ROOT / "src" / "pages" / "games-crossword.njk").read_text(encoding="utf-8")
        self.assertIn('pageScripts: ["/assets/js/games-core.js", "/assets/js/games-ui.js", "/assets/js/crossword-core.js", '
                      '"/assets/js/crossword.js"]', page)
        self.assertIn("gamesWords: true", page)


# ---------------------------------------------------------------------------------------------- the settings
class Settings(unittest.TestCase):
    def test_defaults_a_base_and_junk(self):
        r = core(self, r"""
          const junk = { lang: "fr", level: "expert", off: "books", count: "99", levels: ["2", 3, "x", 9, "1"], bank: "1",
                         lengths: "nope", first: 1, reveal: -4, mine: 42, only: "true", title: "A\u0007B\nC", name: "0",
                         sheets: "250", same: "1", code: "k7-q2", key: "maybe", paper: "legal", orient: "LANDSCAPE",
                         large: [], extra: "dropped", __proto__: { polluted: 1 } };
          out({ d: X.normalize(), es: X.normalize({}, { lang: "es" }), junk: X.normalize(junk), keep: X.normalize({ code: "IO01" }, { code: "GV65" }),
                levels: [X.normalize({ levels: [] }).levels, X.normalize({ levels: "3" }).levels, X.normalize({ levels: 2 }).levels],
                off: X.normalize({ off: ["Books", "books", "bad theme", "x".repeat(40), "fun"] }).off,
                long: X.normalize({ title: "t".repeat(100), mine: "m".repeat(9000) }), polluted: polluted() });""")
        d = r["d"]
        self.assertEqual(d, {"lang": "en", "level": "easy", "off": [], "count": 12, "levels": [1, 2], "bank": False, "lengths": True,
                             "first": False, "reveal": 0, "mine": "", "only": False, "title": "", "intro": "", "name": True, "info": True,
                             "infoAlways": False,     # (round 44: the page's own — never in a link)
                             "sheets": 1, "same": False, "code": "", "key": "end", "paper": "letter", "orient": "portrait", "large": False})
        self.assertEqual(r["es"]["lang"], "es")
        j = r["junk"]
        self.assertEqual((j["lang"], j["level"], j["off"], j["count"], j["levels"]), ("en", "easy", ["books"], 30, [1, 2, 3]))
        self.assertEqual((j["bank"], j["lengths"], j["first"], j["reveal"], j["mine"], j["only"]), (True, True, True, 0, "", True))
        self.assertEqual((j["title"], j["name"], j["sheets"], j["same"], j["code"]), ("A B C", False, 100, True, "K7Q2"))
        self.assertEqual((j["key"], j["paper"], j["orient"], j["large"]), ("end", "letter", "portrait", False))
        self.assertNotIn("extra", j)
        self.assertEqual(r["keep"]["code"], "GV65", "a code that is not one keeps the base's")
        self.assertEqual(r["levels"], [[1, 2], [3], [2]])
        self.assertEqual(r["off"], ["books", "fun"])
        self.assertEqual((len(r["long"]["title"]), len(r["long"]["mine"])), (60, 4000))
        self.assertEqual(r["polluted"], 0)

    def test_it_never_throws(self):
        rnd = random.Random(40)
        values = [None, True, False, 0, -1, 1.5, 10**9, float("nan"), "", "x", "__proto__", "constructor", "1", "0", "es",
                  "custom", "landscape", "a4", [], [1, "2", None], {"a": 1}, "😀" * 3]
        keys = ["lang", "level", "off", "count", "levels", "bank", "lengths", "first", "reveal", "mine", "only", "title",
                "name", "sheets", "same", "code", "key", "paper", "orient", "large", "__proto__", "constructor", "toString"]
        cases = [{k: rnd.choice(values) for k in rnd.sample(keys, rnd.randint(0, len(keys)))} for _ in range(300)]
        cases = json.loads(json.dumps(cases).replace("NaN", "null"))
        r = core(self, r"""
          let bad = 0; const keys = Object.keys(X.DEFAULTS).join(",");
          for (const c of input.cases) {
            const n = X.normalize(c);
            if (Object.keys(n).join(",") !== keys || JSON.stringify(X.normalize(n)) !== JSON.stringify(n)) bad++;
          }
          out({ bad, polluted: polluted() });""", data={"cases": cases})
        self.assertEqual(r, {"bad": 0, "polluted": 0}, "every key there, and normalize(normalize(x)) == normalize(x)")

    def test_what_each_level_means(self):
        r = core(self, r"""
          out(["easy", "medium", "hard"].map((level) => [X.rules({ level }), X.rules({ level, large: true })])
            .concat([[X.rules({ level: "custom", count: 25, levels: [3], bank: true, lengths: false, first: true, reveal: 4 }),
                      X.rules({ level: "custom", count: 5, large: true })]]));""")
        easy, medium, hard, custom = r
        self.assertEqual(easy[0], {"count": 10, "min": 8, "levels": [1], "bank": True, "lengths": True, "first": False, "reveal": 0, "large": False})
        self.assertEqual(medium[0]["count"], 15)
        self.assertEqual((medium[0]["levels"], medium[0]["bank"], medium[0]["lengths"]), ([1, 2], False, True))
        self.assertEqual((hard[0]["count"], hard[0]["min"], hard[0]["levels"], hard[0]["bank"], hard[0]["lengths"]), (22, 16, [1, 2, 3], False, False))
        for normal, large in (easy, medium, hard):
            self.assertLess(large["count"], normal["count"], "Large print: fewer words")
            self.assertGreaterEqual(large["count"], 5)
            self.assertLessEqual(large["min"], large["count"])
            self.assertEqual({k: v for k, v in large.items() if k not in ("count", "min", "large")},
                             {k: v for k, v in normal.items() if k not in ("count", "min", "large")})
        # what fits on one page at 11 pt with clues as long as the committee's (Fit: long-clues.csv)
        self.assertEqual([x[1]["count"] for x in (easy, medium, hard)], [6, 9, 12])
        self.assertEqual([x[1]["min"] for x in (easy, medium, hard)], [5, 7, 10])
        self.assertEqual(custom[0], {"count": 25, "min": 25, "levels": [3], "bank": True, "lengths": False, "first": True, "reveal": 4, "large": False})
        self.assertEqual(custom[1]["count"], 5)
        r = core(self, "out([X.rules({ level: 'custom', count: 30, large: true }), X.LARGE_COUNT]);")
        self.assertEqual(r[0]["count"], 18, "Custom in Large print: 60 % of its words")
        self.assertEqual(r[1], {"easy": 6, "medium": 9, "hard": 12})


# ---------------------------------------------------------------------------------------------- the link
class Link(unittest.TestCase):
    def test_a_round_trip_and_only_what_differs(self):
        rnd = random.Random(65)
        cases = []
        for _ in range(250):
            cases.append({
                "lang": rnd.choice(LANGS), "level": rnd.choice(["easy", "medium", "hard", "custom"]),
                "off": rnd.sample(["books", "fun", "history", "lavina", "service"], rnd.randint(0, 3)),
                "count": rnd.randint(5, 30), "levels": rnd.sample([1, 2, 3], rnd.randint(1, 3)), "bank": rnd.random() < .5,
                "lengths": rnd.random() < .5, "first": rnd.random() < .5, "reveal": rnd.randint(0, 20),
                "mine": rnd.choice(["", "SPONSOR | Someone who helps\nTEAM, WORK | a, b & c = d #1 %20 + ¿ñ?", "Ñandú | ave"]),
                "only": rnd.random() < .3, "title": rnd.choice(["", "Taller 50/50 & más #2", "A, B, C"]), "name": rnd.random() < .5,
                "intro": rnd.choice(["", "Fill it in, then pass it on.", "¿Listos?\nUna letra por casilla & ya"]), "info": rnd.random() < .5,
                "sheets": rnd.randint(1, 100), "same": rnd.random() < .5, "code": rnd.choice(["GV65", "K7Q2", "ABCDEF"]),
                "key": rnd.choice(["end", "none"]), "paper": rnd.choice(["letter", "a4"]),
                "orient": rnd.choice(["portrait", "landscape"]), "large": rnd.random() < .5})
        r = core(self, r"""
          const res = { bad: [], keys: new Set() };
          for (const c of input.cases) {
            const h = X.encode(c), back = X.fromHash(h, { lang: c.lang === "en" ? "es" : "en" });
            if (JSON.stringify(back) !== JSON.stringify(X.normalize(c))) res.bad.push([h, back, X.normalize(c)]);
            for (const k of Object.keys(G.decodeHash(h))) res.keys.add(k);
          }
          out({ bad: res.bad.slice(0, 3), keys: [...res.keys].sort(), d: X.encode({ code: "GV65" }), es: X.encode({ lang: "es", code: "GV65" }),
                none: X.fromHash("#main"), empty: X.fromHash(""), other: X.fromHash("#grid=5x5&code=K7Q2"),
                hostile: ["#%", "#lang=%E0%A4%A", "#__proto__=1&constructor=2", "#" + "a=1&".repeat(5000), "#levels=,,,&off=,%2C",
                          "#code=" + "Z".repeat(40), "#sheets=1e309&count=-0&reveal=NaN"].map((h) => { try { return X.fromHash(h); } catch (e) { return "threw " + e.message; } }),
                polluted: polluted() });""", data={"cases": cases})
        self.assertEqual(r["bad"], [])
        self.assertEqual(r["d"], "#lang=en&level=easy&code=GV65", "the defaults: the language, the level and the code")
        self.assertEqual(r["es"], "#lang=es&level=easy&code=GV65")
        self.assertTrue(set(r["keys"]) <= set(Module.API) | {"lang", "level", "off", "count", "levels", "bank", "lengths", "first",
                                                             "reveal", "mine", "only", "title", "intro", "name", "info", "sheets", "same", "code",
                                                             "key", "paper", "orient", "large"})
        self.assertIsNone(r["none"])
        self.assertIsNone(r["empty"])
        self.assertIsNotNone(r["other"], "a link with the code is one (a bingo link's other keys are dropped)")
        for h in r["hostile"]:
            self.assertFalse(isinstance(h, str) and h.startswith("threw"), h)
        self.assertEqual(r["polluted"], 0)


# ---------------------------------------------------------------------------------------------- words
class Words(unittest.TestCase):
    def test_enumerations(self):
        cases = [("Preamble", "en", "8"), ("La Viña", "es", "2,4"), ("La Viña", "en", "2,4"), ("Twelve-Step", "en", "6-4"),
                 ("Bill W.'s Story", "en", "4,2,5"), ("Recién llegado", "es", "6,7"), ("  Big   Book ", "en", "3,4"),
                 ("A.A. Grapevine", "en", "2,9"), ("Año", "es", "3"), ("— 2", "en", "")]
        r = core(self, "out(input.cases.map((c) => X.enumOf(c[0], c[1])));", data={"cases": cases})
        self.assertEqual(r, [c[2] for c in cases])

    def test_your_own_clues(self):
        text = ("# a comment\n\nSPONSOR | Someone who helps a newcomer\nteam\tA tab is fine too\nno pipe here\n"
                "AA | Too short\nResponsibilities | Too long\nCOFFEE |\nSponsor | Twice\nÑandú | Un ave\n" + "X" * 3 + " | " + "c" * 161 + "\n")
        r = core(self, r"""
          const many = Array.from({ length: 70 }, (_, i) => "WORD" + "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[i % 26] + "XYZ"[Math.floor(i / 26)] + " | clue " + i).join("\n");
          out({ en: X.parseMine(input.text, "en"), es: X.parseMine(input.text, "es"), many: X.parseMine(many, "en") });""",
                 data={"text": text})
        en = r["en"]
        self.assertEqual([(i["answer"], i["clue"], i["letters"], i["enumeration"], i["mine"]) for i in en["items"]],
                         [("SPONSOR", "Someone who helps a newcomer", "SPONSOR", "7", True), ("team", "A tab is fine too", "TEAM", "4", True),
                          ("Ñandú", "Un ave", "NANDU", "5", True)])
        self.assertEqual(en["problems"], [{"line": 5, "why": "pipe"}, {"line": 6, "why": "answer"}, {"line": 7, "why": "answer"},
                                          {"line": 8, "why": "clue"}, {"line": 9, "why": "twice"}, {"line": 11, "why": "clue"}])
        self.assertEqual(r["es"]["items"][2]["letters"], "ÑANDU", "Ñ is a letter of its own in a Spanish grid")
        self.assertEqual(len(r["many"]["items"]), 60, "the first 60 lines")
        self.assertEqual(r["many"]["problems"], [{"line": 61, "why": "many"}])

    def test_the_bank_order_and_the_sheet_words(self):
        r = core(self, r"""
          out({ order: ["OSO", "ÑANDU", "NUBE", "ABC", "NZ"].sort(X.cmpLetters),
                en: X.wordsFor("en"), es: X.wordsFor("es", { title: "Mi título", across: "", bogus: "x" }) });""")
        self.assertEqual(r["order"], ["ABC", "NUBE", "NZ", "ÑANDU", "OSO"])
        self.assertEqual(r["en"]["title"], "Grapevine & La Viña Crossword")
        self.assertEqual(r["es"]["title"], "Mi título")
        self.assertEqual(r["es"]["across"], "Horizontales", "an empty word keeps the core's")
        self.assertNotIn("bogus", r["es"])
        s = i18n()
        for L in LANGS:
            for k in ("title", "intro", "intro_bank", "across", "down", "bank"):
                self.assertEqual(r[L][k] if L == "en" or k not in ("title", "across") else s[f"crossword.sheet.{k}"][L],
                                 s[f"crossword.sheet.{k}"][L], f"WORDS.{L}.{k} = src/_i18n/crossword.json")
            for k in ("name", "puzzle_of", "answers_for", "answer_key"):
                if L == "en":
                    self.assertEqual(r[L][k], s[f"games.sheet.{k}"][L], f"WORDS.{L}.{k} = games.json")

    def test_the_forms_a_clue_may_write_an_answer_in(self):
        """formsOf: the answer, its plural or possessive (an apostrophe is no letter: "Bob's" is BOBS), its singular from
        4 letters on — never a form under 3 letters (apart and the checker's own-answer rule)."""
        r = core(self, "out(Object.fromEntries(input.words.map((w) => [w, X.formsOf(w)])));",
                 data={"words": ["BOB", "RLV", "STORY", "HISTORIAS", "EDITOR", "JUEGOS", "VOZ", "VOCES", "NEWS", "BUS", "ARES", "STORIES"]})
        for word, form in [("BOB", "BOBS"), ("RLV", "RLVS"), ("STORY", "STORIES"), ("HISTORIAS", "HISTORIA"), ("EDITOR", "EDITORES"),
                           ("JUEGOS", "JUEGO"), ("VOZ", "VOCES"), ("VOCES", "VOZ"), ("NEWS", "NEW"), ("STORIES", "STORY")]:
            self.assertIn(form, r[word], f"{word}: {form}")
        for word in r:
            self.assertEqual(r[word][0], word, "the answer itself first")
            self.assertTrue(all(len(f) >= 3 for f in r[word]), word)
        self.assertNotIn("BU", r["BUS"], "no singular for an answer under 4 letters")
        self.assertNotIn("AR", r["ARES"])


# ---------------------------------------------------------------------------------------------- the pool
class Pool(unittest.TestCase):
    def test_what_the_sheets_may_use(self):
        r = core(self, r"""
          const ids = (p) => p.words.map((w) => w.id);
          out({ en: ids(X.pool(items, { lang: "en", level: "custom", levels: [1, 2, 3] })),
                es: ids(X.pool(items, { lang: "es", level: "custom", levels: [1, 2, 3] })),
                easy: X.pool(items, { lang: "en", level: "easy" }).words.map((w) => w.level),
                off: ids(X.pool(items, { lang: "en", level: "hard", off: ["fun", "steps", "service", "grapevine"] })),
                mine: X.pool(items, { lang: "en", level: "easy", mine: "MEETING | My own clue\nTEAM | Another" }),
                only: X.pool(items, { lang: "en", level: "easy", mine: "TEAM | Another\nSTEPS | One more", only: true }),
                few: X.pool(items, { lang: "en", only: true, mine: "TEAM | x\nSTEPS | y" }),
                counts: X.themeCounts(items, { lang: "en", level: "easy", off: ["fun"] }),
                word: X.pool(items, { lang: "es", level: "easy" }).words.find((w) => w.id === "fx-newcomer") });""")
        self.assertNotIn("fx-es-only", r["en"])
        self.assertIn("fx-en-only", r["en"])
        self.assertNotIn("fx-en-only", r["es"])
        self.assertIn("fx-es-only", r["es"])
        self.assertNotIn("fx-off", r["en"])
        self.assertEqual(len(r["en"]), 37)
        self.assertEqual(set(r["easy"]), {1})
        self.assertEqual([i for i in r["off"] if i in ("fx-hope", "fx-sponsor", "fx-meeting", "fx-serenity")], [], "themes off")
        self.assertIn("fx-unity", r["off"])
        m = r["mine"]
        self.assertEqual([w["id"] for w in m["words"][:2]], ["mine-1", "mine-2"], "the typed clues first")
        self.assertNotIn("fx-meeting", [w["id"] for w in m["words"]], "the same answer once: the typed one")
        self.assertEqual(m["mine"], 2)
        self.assertEqual([w["answer"] for w in r["only"]["words"]], ["TEAM", "STEPS"])
        self.assertFalse(r["few"]["ok"], "fewer than POOL_MIN answers")
        self.assertEqual(r["counts"]["fun"], 2, "the counts leave the switches aside: level 1's fun clues (fx-hope, fx-en-only)")
        self.assertEqual(r["counts"]["grapevine"], 5, "fx-meeting, fx-magazine, fx-story, fx-reader, fx-podcast")
        self.assertEqual(r["word"]["letters"], "RECIENLLEGADO")
        self.assertEqual(r["word"]["enumeration"], "6,7")


# ---------------------------------------------------------------------------------------------- the layout
SHEETS_JS = r"""
const res = [];
for (const c of input.cases) {
  const s = X.normalize(c), R = X.rules(s), sh = X.sheet(items, s, c.index || 0, null);
  if (sh.error) { res.push({ c, error: sh.error }); continue; }
  const problems = X.verify(sh);
  const entries = sh.across.concat(sh.down);
  const lists = ["across", "down"].map((k) => sh[k].map((e) => e.n));
  res.push({ c, problems, rows: sh.rows, cols: sh.cols, placed: sh.placed, want: sh.want, pool: sh.pool, cut: sh.cut,
    min: R.min, ok: sh.plan.ok, plan: sh.plan, missing: sh.missing,
    sorted: lists.every((l) => l.every((n, i) => !i || l[i - 1] < n)),
    lengths: entries.every((e) => e.len === e.letters.length && e.letters === G.letters(e.answer, s.lang) && e.enumeration === X.enumOf(e.answer, s.lang)),
    bank: sh.bank, answers: entries.map((e) => e.answer.toUpperCase()).sort(), bankOn: R.bank,
    bankSorted: sh.bank.every((b, i) => !i || X.cmpLetters(G.letters(sh.bank[i - 1], s.lang), G.letters(b, s.lang)) <= 0),
    shown: sh.cells.filter((x) => x.show).length });
}
out(res);
"""


class Layout(unittest.TestCase):
    def test_hundreds_of_sheets_are_standard_crosswords(self):
        rnd = random.Random(2026)
        codes = ["GV65", "K7Q2", "MNP3", "ABCD", "XYZ9", "QRST", "HJK4", "WV28"]
        cases = []
        for level in ("easy", "medium", "hard"):
            for lang in LANGS:
                for orient in ("portrait", "landscape"):
                    for large in (False, True):
                        for code in codes:
                            cases.append({"level": level, "lang": lang, "orient": orient, "large": large, "code": code,
                                          "paper": rnd.choice(["letter", "a4"]), "index": rnd.randint(0, 9), "sheets": 10})
        for code in codes[:4]:
            for lang in LANGS:
                cases.append({"level": "custom", "count": 30, "levels": [1, 2, 3], "lang": lang, "code": code, "first": True, "reveal": 6})
                cases.append({"level": "custom", "count": 5, "levels": [2], "lang": lang, "code": code, "orient": "landscape"})
        r = core(self, SHEETS_JS, data={"cases": cases})
        self.assertEqual(len(r), len(cases))
        for x in r:
            c = x["c"]
            with self.subTest(**{k: c[k] for k in ("level", "lang", "code")}, orient=c.get("orient"), large=c.get("large")):
                self.assertNotIn("error", x)
                self.assertEqual(x["problems"], [], "a standard crossword")
                self.assertLessEqual(max(x["rows"], x["cols"]), 25)
                self.assertTrue(x["sorted"], "Across and Down in number order")
                self.assertTrue(x["lengths"], "each entry's length and enumeration are its answer's")
                self.assertTrue(x["ok"], "on one page")
                extreme = c.get("count") == 30
                if not extreme:
                    self.assertEqual(x["cut"], 0, "nothing taken off to fit")
                if x["cut"]:
                    self.assertLess(x["placed"], min(x["want"], x["pool"]), "fewer words, said by the builder")
                    self.assertGreaterEqual(x["placed"], 3)
                else:
                    self.assertEqual(x["placed"], min(x["want"], x["pool"]), "every word asked for (swapped in when one cannot join)")
                    self.assertGreaterEqual(x["placed"], min(x["min"], x["pool"]))
                if x["bankOn"]:
                    self.assertEqual(sorted(x["bank"]), x["answers"], "the bank holds every answer, in capitals")
                    self.assertTrue(x["bankSorted"], "in the order of its letters (A–Z, Ñ after N)")
                else:
                    self.assertEqual(x["bank"], [])

    def test_the_same_code_the_same_sheet(self):
        r = core(self, r"""
          const s = { level: "medium", code: "K7Q2", sheets: 5 };
          const a = plain(X.sheet(items, s, 2, null)), b = plain(X.sheet(items, plain(s), 2, null));
          const other = plain(X.sheet(items, { ...s, code: "K7Q3" }, 2, null)), next = plain(X.sheet(items, s, 3, null));
          const same = [0, 1, 4].map((i) => JSON.stringify(plain(X.sheet(items, { ...s, same: true }, i, null)).cells));
          const all = X.sheets(items, { ...s, key: "end" }), allSame = X.sheets(items, { ...s, same: true }), none = X.sheets(items, { ...s, key: "none" });
          const grid = (sh) => sh.cells.map((c) => c.r + "," + c.c + c.ch).join(" ");
          // (the words of 8 different sheets: how many each two share, on average, against a sheet's words)
          const sets = [0, 1, 2, 3, 4, 5, 6, 7].map((i) => { const sh = X.sheet(items, s, i, null); return new Set(sh.across.concat(sh.down).map((e) => e.letters)); });
          let shared = 0, pairs = 0;
          for (let i = 0; i < sets.length; i++) for (let j = i + 1; j < sets.length; j++) { shared += [...sets[i]].filter((x) => sets[j].has(x)).length; pairs++; }
          out({ equal: JSON.stringify(a) === JSON.stringify(b), other: grid(a) !== grid(other), next: grid(a) !== grid(next),
                words: shared / pairs / sets[0].size,
                same: new Set(same).size, pages: [all.pages, all.keys.length, allSame.pages, allSame.keys.length, none.pages],
                puzzle: [a.puzzle, plain(X.sheet(items, { ...s, same: true }, 3, null)).puzzle] });""")
        self.assertTrue(r["equal"])
        self.assertTrue(r["other"], "another code, another sheet")
        self.assertTrue(r["next"], "the next sheet, another puzzle")
        self.assertLess(r["words"], 0.7, "different sheets draw different words from the pool (not one set laid out again)")
        self.assertEqual(r["same"], 1, "All the same: one puzzle")
        self.assertEqual(r["pages"], [10, 5, 6, 1, 5], "5 puzzles + 5 keys; all the same: 5 + 1; no key: 5")
        self.assertEqual(r["puzzle"], [3, 1])

    def test_the_build_and_the_browser_get_the_same_numbers(self):
        """The layout's choices use only + − × ÷, floor and comparisons (no Math.log, Math.pow: engines may round them
        apart), and every random number comes from the game code — a fixed sheet, word for word."""
        r = core(self, r"""
          const sh = X.sheet(items, { level: "easy", code: "GV65" }, 0, null);
          out({ grid: sh.cells.map((c) => c.r + "," + c.c + c.ch + (c.n || "")).join(" "), rows: sh.rows, cols: sh.cols,
                across: sh.across.map((e) => e.n + e.letters), down: sh.down.map((e) => e.n + e.letters) });""")
        again = core(self, r"""
          const sh = X.sheet(items, { level: "easy", code: "GV65" }, 0, null);
          out({ grid: sh.cells.map((c) => c.r + "," + c.c + c.ch + (c.n || "")).join(" "), rows: sh.rows, cols: sh.cols,
                across: sh.across.map((e) => e.n + e.letters), down: sh.down.map((e) => e.n + e.letters) });""")
        self.assertEqual(r, again)
        self.assertGreaterEqual(len(r["across"]) + len(r["down"]), 8)


class Swap(unittest.TestCase):
    def test_a_typed_answer_that_cannot_join(self):
        # QQQ shares no letter with any word: it can never cross one
        r = core(self, r"""
          const a = X.sheet(items, { level: "easy", code: "GV65", mine: "QQQ | No letter in common\nMEETING | A typed one that joins" }, 0, null);
          const b = X.sheet(items, { level: "easy", code: "GV65", only: true, mine: "QQQ | No letter in common\nMEETING | One\nSTEPS | Two\nTEAMS | Three" }, 0, null);
          out({ a: { placed: a.placed, want: a.want, missing: a.missing, problems: X.verify(a), mine: a.across.concat(a.down).filter((e) => e.mine).map((e) => e.answer) },
                b: { placed: b.placed, want: b.want, missing: b.missing, problems: X.verify(b), pool: b.pool } });""")
        a, b = r["a"], r["b"]
        self.assertEqual(a["missing"], ["QQQ"], "named: the builder says it was left out")
        self.assertEqual(a["placed"], a["want"], "a word of the pool took its place")
        self.assertEqual(a["mine"], ["MEETING"], "the typed one that can join is in")
        self.assertEqual(a["problems"], [])
        self.assertEqual((b["pool"], b["want"], b["placed"], b["missing"]), (4, 10, 3, ["QQQ"]), "only my clues: fewer words")
        self.assertEqual(b["problems"], [])

    TWELVE = ["SPONSOR", "SERVICE", "NEWCOMER", "COFFEE", "MEETING", "RECOVERY", "SERENITY", "GRATITUDE", "HONESTY",
              "TREASURER", "SECRETARY", "LITERATURE"]

    def test_more_typed_clues_than_the_level_has_words(self):
        """12 typed clues on Easy (10 words): each sheet takes 10 of them — a different 10 on each sheet —, and the 2
        left are `over` (the sheet had no room), never `missing` (could not cross): the builder says which is which."""
        mine = "\n".join(f"{w} | A typed clue for line {i + 1}" for i, w in enumerate(self.TWELVE))
        r = core(self, r"""
          const res = [];
          for (const only of [false, true]) for (const i of [0, 1, 2]) {
            const sh = X.sheet(items, { level: "easy", code: "K7Q2", sheets: 3, only, mine: input.mine }, i, null);
            res.push({ only, placed: sh.placed, want: sh.want, missing: sh.missing, over: sh.over, mine: sh.mine, problems: X.verify(sh),
                       typed: sh.across.concat(sh.down).filter((e) => e.mine).map((e) => e.letters).sort() });
          }
          out(res);""", data={"mine": mine})
        for x in r:
            with self.subTest(only=x["only"]):
                self.assertEqual(x["problems"], [])
                self.assertEqual((x["placed"], x["want"], x["mine"]), (10, 10, 12))
                self.assertEqual(x["missing"], [], "none could not cross: they had no room")
                self.assertEqual(len(x["over"]), 2)
                self.assertEqual(sorted(x["typed"] + x["over"]), sorted(self.TWELVE), "every typed clue on the sheet or named")
        self.assertGreater(len({" ".join(x["over"]) for x in r if not x["only"]}), 1, "each sheet its own 10")


class Apart(unittest.TestCase):
    """A clue that says another answer gives it away: SERENITY's clue names the Serenity Prayer, so PRAYER and SERENITY
    never share a sheet while the pool has other words; a typed clue keeps the pool's word it names off its sheets; a
    word many clues name (GRAPEVINE, the puzzles' subject) stays an answer; with no other words, both are used."""

    SHEETS_JS = r"""
      const said = (clue, a) => clue.split(/[\s\/,;:.!?¿¡()«»"“”]+/).some((w) => G.letters(w, "en") === a);
      const res = [];
      for (const c of input.cases) {
        const sh = X.sheet(input.its, c, 0, null), es = sh.across.concat(sh.down), ans = es.map((e) => e.letters);
        res.push({ code: c.code, answers: ans, placed: sh.placed, want: Math.min(sh.want, sh.pool), problems: X.verify(sh),
                   says: es.filter((e) => e.letters === "GRAPEVINE" ? false : true).some((e) => said(e.clue, "GRAPEVINE")) });
      }
      out(res);"""

    @staticmethod
    def items() -> list[dict]:
        its = [dict(i, clue=dict(i["clue"])) for i in ITEMS]
        for i in its:
            if i["id"] == "fx-serenity":
                i["clue"]["en"] = "Every issue carries the Serenity Prayer"
            if i["id"] in ("fx-story", "fx-letter", "fx-reader", "fx-cover"):
                i["clue"]["en"] = f"Fixture clue about the Grapevine ({i['id']})"
        its.append({"id": "x-prayer", "theme": "books", "level": 1, "answer": {"en": "Prayer", "es": ""},
                    "clue": {"en": "____ and Meditation, a book", "es": ""}})
        its.append({"id": "x-grapevine", "theme": "grapevine", "level": 1, "answer": {"en": "Grapevine", "es": ""},
                    "clue": {"en": "AA's magazine in English since 1944", "es": ""}})
        return its

    CODES = ["GV65", "K7Q2", "MNP3", "ABCD", "XYZ9", "QRST", "HJK4", "WV28", "BCDE", "FGH2", "JKM3", "NPQ4",
             "RST5", "UVW6", "XYZ7", "AB28", "CD39", "EF4G", "GH5J", "JK6M", "MN7P", "PQ8R", "RS9T", "TU2V"]

    def test_a_clue_never_gives_another_answer_away(self):
        cases = [{"level": "medium", "code": c} for c in self.CODES]
        r = core(self, self.SHEETS_JS, data={"cases": cases, "its": self.items()})
        both = [x["code"] for x in r if "PRAYER" in x["answers"] and "SERENITY" in x["answers"]]
        self.assertEqual(both, [], "PRAYER and SERENITY (whose clue says it) never on one sheet")
        self.assertTrue(any("PRAYER" in x["answers"] for x in r))
        self.assertTrue(any("SERENITY" in x["answers"] for x in r))
        self.assertTrue(any("GRAPEVINE" in x["answers"] and x["says"] for x in r),
                        "the subject stays an answer beside clues that name it")
        for x in r:
            with self.subTest(code=x["code"]):
                self.assertEqual(x["problems"], [])
                self.assertEqual(x["placed"], x["want"], "every word asked for")

    def test_plurals_and_possessives_give_an_answer_away_too(self):
        """A clue saying "Dr. Bob's" gives BOB away, "RLVs" gives RLV, "Stories" gives STORY (the review's cases, round
        40): never on one sheet while the pool has other words."""
        its = self.items()
        its += [{"id": "x-bob", "theme": "history", "level": 1, "answer": {"en": "Bob", "es": ""},
                 "clue": {"en": "AA co-founder who died in November 1950: Dr. ____", "es": ""}},
                {"id": "x-third", "theme": "history", "level": 1, "answer": {"en": "Legacy", "es": ""},
                 "clue": {"en": "Bill W. and Dr. Bob's December 1950 proposal: the Third ____", "es": ""}},
                {"id": "x-rlv", "theme": "service", "level": 1, "answer": {"en": "RLV", "es": ""},
                 "clue": {"en": "A La Viña representative, for short", "es": ""}},
                {"id": "x-bingo", "theme": "fun", "level": 1, "answer": {"en": "Bingo", "es": ""},
                 "clue": {"en": "A game for GVRs and RLVs at a booth", "es": ""}},
                {"id": "x-stories", "theme": "fun", "level": 1, "answer": {"en": "Website", "es": ""},
                 "clue": {"en": "Stories, the events and the shop are on the Grapevine ____", "es": ""}}]
        cases = [{"level": "medium", "code": c} for c in self.CODES]
        r = core(self, self.SHEETS_JS, data={"cases": cases, "its": its})
        for a, b in [("BOB", "LEGACY"), ("RLV", "BINGO"), ("STORY", "WEBSITE")]:
            both = [x["code"] for x in r if a in x["answers"] and b in x["answers"]]
            self.assertEqual(both, [], f"{a} and {b} (whose clue says it, as a plural or possessive) never on one sheet")
            self.assertTrue(any(a in x["answers"] for x in r), a)
            self.assertTrue(any(b in x["answers"] for x in r), b)
        for x in r:
            with self.subTest(code=x["code"]):
                self.assertEqual(x["problems"], [])
                self.assertEqual(x["placed"], x["want"], "every word asked for")

    def test_a_typed_clue_too_and_a_pool_with_no_other_words(self):
        typed = [{"level": "medium", "code": c, "mine": "TEAMS | Unlike the Podcast, typed"} for c in self.CODES[:12]]
        r = core(self, self.SHEETS_JS, data={"cases": typed, "its": self.items()})
        for x in r:
            with self.subTest(code=x["code"]):
                self.assertIn("TEAMS", x["answers"])
                self.assertNotIn("PODCAST", x["answers"], "the typed clue names it")
                self.assertEqual(x["placed"], x["want"])
        few = [i for i in self.items() if i["id"] in ("fx-serenity", "x-prayer", "fx-story", "fx-preamble")]
        r = core(self, self.SHEETS_JS, data={"cases": [{"level": "easy", "code": c} for c in self.CODES[:6]], "its": few})
        for x in r:
            with self.subTest(code=x["code"], few=True):
                self.assertEqual(sorted(x["answers"]), ["PRAYER", "PREAMBLE", "SERENITY", "STORY"], "a last resort: no others")


class Reveal(unittest.TestCase):
    def test_first_letters_and_random_ones(self):
        r = core(self, r"""
          const res = [];
          for (const code of ["GV65", "K7Q2", "ABCD", "MNP3"]) for (const reveal of [0, 5, 20]) for (const first of [false, true]) {
            const sh = X.sheet(items, { level: "custom", count: 12, levels: [1, 2, 3], code, first, reveal }, 0, null);
            const at = {}; sh.cells.forEach((c) => { at[c.r + "," + c.c] = c; });
            const entries = sh.across.map((e) => [e, 0]).concat(sh.down.map((e) => [e, 1]));
            const full = entries.filter(([e, d]) => { for (let i = 0; i < e.len; i++) if (!at[(e.r + (d ? i : 0)) + "," + (e.c + (d ? 0 : i))].show) return false; return true; }).length;
            const firsts = entries.filter(([e]) => at[e.r + "," + e.c].show).length;
            res.push({ code, reveal, first, shown: sh.cells.filter((c) => c.show).length, cells: sh.cells.length, full, firsts, words: entries.length,
                       firstCells: new Set(entries.map(([e]) => e.r + "," + e.c)).size });
          }
          out(res);""")
        for x in r:
            with self.subTest(code=x["code"], reveal=x["reveal"], first=x["first"]):
                self.assertEqual(x["full"], 0, "never every letter of an answer")
                if not x["first"] and not x["reveal"]:
                    self.assertEqual(x["shown"], 0)
                if x["first"]:
                    self.assertGreaterEqual(x["firsts"], x["words"] - 3, "every first letter (but one that would complete a word)")
                extra = x["shown"] - (x["firstCells"] if x["first"] else 0)
                self.assertLessEqual(extra, max(x["reveal"], 0) + 1)
                if x["reveal"] and not x["first"]:
                    self.assertEqual(x["shown"], min(x["reveal"], x["cells"] // 3))
                self.assertLessEqual(x["shown"] - (x["firstCells"] if x["first"] else 0), x["cells"] // 3 + 1)


# ---------------------------------------------------------------------------------------------- the fit
FIT_JS = r"""
const res = [];
for (const c of input.cases) {
  const s = X.normalize(c), sh = X.sheet(items, s, 0, null), p = sh.plan, R = X.rules(s);
  const box = G.sheetBox(s.paper, s.orient, X.MARGIN);
  res.push({ c, placed: sh.placed, want: Math.min(R.count, sh.pool), cut: sh.cut, ok: p.ok, mode: p.mode, cols: p.cols, cell: p.cell,
    pt: p.cluePt, num: p.numPt, letter: p.letterPt, h: p.heights, body: p.body, area: box.area, gridW: sh.cols * p.cell, strip: p.strip,
    minPt: p.minPt, minCell: p.minCell, problems: X.verify(sh) });
}
out(res);
"""


class Fit(unittest.TestCase):
    def check_plan(self, x):
        h, st = x["h"], x["strip"]
        # (the Meetings & contact strip's room where it is across the page, under the grid or under the clues; its other
        # places take none of the body's — tests/test_r43_xword.py)
        under = lambda place: st["box"]["h"] + (0.108 if place == "left" else 0.1) if st and st["place"] == place else 0  # noqa: E731
        self.assertGreaterEqual(x["pt"], x["minPt"])
        self.assertGreaterEqual(x["num"], x["minPt"] if x["minPt"] == 7 else 9)
        self.assertGreaterEqual(x["cell"], x["minCell"] - 1e-9)
        self.assertGreaterEqual(x["minPt"], 7)
        self.assertAlmostEqual(h["head"] + h["name"] + h["foot"] + 0.12 + h["strip"] + x["body"], x["area"]["h"], delta=0.005)
        self.assertEqual(h["strip"], st["box"]["room"] if st and st["place"] == "full" else 0)
        self.assertLessEqual(x["gridW"], x["area"]["w"] + 1e-6)
        if x["mode"] == "below":
            gap = 0.18 + (h["bank"] + 0.108 if h["bank"] else 0)
            self.assertLessEqual(h["grid"] + h["clues"] + gap, x["body"] + 0.01)
        else:
            self.assertLessEqual(h["clues"] + under("right"), x["body"] + 1e-6)
            self.assertLessEqual(h["grid"] + (h["bank"] + 0.108 if h["bank"] else 0) + under("left"), x["body"] + 0.01)

    def test_every_plan_fits_its_page_at_7_pt_or_more(self):
        cases = []
        for level in ("easy", "medium", "hard"):
            for lang in LANGS:
                for paper in ("letter", "a4"):
                    for orient in ("portrait", "landscape"):
                        for large in (False, True):
                            cases.append({"level": level, "lang": lang, "paper": paper, "orient": orient, "large": large,
                                          "code": "GV65", "name": large})
        r = core(self, FIT_JS, data={"cases": cases})
        for x in r:
            with self.subTest(**x["c"]):
                self.assertTrue(x["ok"])
                self.check_plan(x)
                if x["c"]["large"]:
                    self.assertEqual((x["minPt"], x["minCell"]), (11, 0.42))
                    self.assertGreaterEqual(x["pt"], 11, "Large print: clues of 11 pt or more")
                    self.assertGreaterEqual(x["num"], 9)

    def test_a_sheet_that_cannot_fit_gets_fewer_words(self):
        """30 typed clues of 150 characters in Large print: no page holds them — the sheet takes words off (cut, which
        the builder says) until it fits, and a page that would still not hold POOL_MIN keeps them at the smallest
        sizes (ok false: the page measures and shrinks no further than the floor)."""
        words = ["SERENITY", "GRATITUDE", "MEETING", "SPONSOR", "SERVICE", "RECOVERY", "LETTER", "STORY", "READER",
                 "ARCHIVE", "CARTOON", "PODCAST", "PREAMBLE", "NEWCOMER", "LITERATURE", "DISTRICT", "ASSEMBLY", "DELEGATE",
                 "HONESTY", "HUMILITY", "COURAGE", "WISDOM", "FAITH", "TRUST", "UNITY", "HEART", "EDITOR", "COVER",
                 "ISSUE", "MAGAZINE"]
        mine = "\n".join(f"{w} | " + ("A long clue that goes on and on " * 5)[:150] for w in words)
        cases = [{"level": "custom", "count": 30, "levels": [1, 2, 3], "only": True, "mine": mine, "large": True, "code": "GV65"},
                 {"level": "custom", "count": 30, "levels": [1, 2, 3], "only": True, "mine": mine, "code": "K7Q2"}]
        r = core(self, FIT_JS, data={"cases": cases})
        for x in r:
            with self.subTest(large=x["c"].get("large", False)):
                self.assertGreater(x["cut"], 0, "words taken off to fit")
                self.assertLess(x["placed"], x["want"])
                self.assertTrue(x["ok"], "then it fits")
                self.assertEqual(x["problems"], [])
                self.check_plan(x)

    def test_large_print_keeps_its_words_with_long_clues(self):
        """Clues as long as the committee's (long-clues.csv, ~65 characters, up to 90) in Large print: every difficulty
        keeps all its words (6, 9, 12) on one page at 11 pt, in both orientations and papers — a grid too big to leave
        the clues room is laid out again tighter (shorter words of the pool) before any word is taken off."""
        cases = []
        for level in ("easy", "medium", "hard"):
            for lang in LANGS:
                for paper in ("letter", "a4"):
                    for orient in ("portrait", "landscape"):
                        for code in ("GV65", "K7Q2", "MNP3", "ABCD"):
                            cases.append({"level": level, "lang": lang, "paper": paper, "orient": orient, "large": True, "code": code})
        r = core(self, FIT_JS, data={"cases": cases}, items=fixture_items(LONG))
        counts = {"easy": 6, "medium": 9, "hard": 12}
        for x in r:
            with self.subTest(**x["c"]):
                self.assertEqual(x["problems"], [])
                self.assertTrue(x["ok"], "on one page")
                self.assertEqual(x["cut"], 0, "nothing taken off to fit")
                self.assertEqual(x["placed"], counts[x["c"]["level"]])
                self.assertGreaterEqual(x["pt"], 11)
                self.check_plan(x)

    def test_a_sheet_made_again_with_less_room(self):
        """sheet(…, { squeeze }): the builder's way out when the page measures a sheet sticking out at the floors — the
        fit has SQUEEZE inches less room each time (smaller sizes or a word fewer); squeeze 0 is the sheet as before."""
        r = core(self, r"""
          const s = { level: "custom", count: 26, levels: [1, 2, 3], bank: true, code: "K7Q2" };
          const at = (q) => { const sh = X.sheet(items, s, 0, null, q === null ? undefined : { squeeze: q });
            return { room: sh.plan.room, body: sh.plan.body, ok: sh.plan.ok, placed: sh.placed, pt: sh.plan.cluePt, cell: sh.plan.cell,
                     squeeze: sh.squeeze, problems: X.verify(sh), left: sh.plan.heights.left, grid: sh.plan.heights.grid, bank: sh.plan.heights.bank,
                     grid0: JSON.stringify(sh.cells) }; };
          out([at(null), at(0), at(1), at(2)]);""")
        none, zero, one, two = r
        self.assertEqual(none, zero, "no squeeze: the sheet as before")
        self.assertAlmostEqual(zero["body"] - zero["room"], 0.04, delta=0.002, msg="SLACK held back")
        self.assertAlmostEqual(zero["room"] - one["room"], 0.15, delta=0.002)
        self.assertAlmostEqual(one["room"] - two["room"], 0.15, delta=0.002)
        self.assertEqual([x["squeeze"] for x in r], [0, 0, 1, 2])
        for x in r:
            self.assertEqual(x["problems"], [])
            self.assertTrue(x["ok"])
            self.assertAlmostEqual(x["left"], x["grid"] + (x["bank"] + 0.108 if x["bank"] else 0), delta=0.002)
        self.assertTrue((two["placed"], two["pt"], two["cell"]) <= (zero["placed"], zero["pt"], zero["cell"]) or two["placed"] < zero["placed"],
                        "less room: never more words or bigger sizes")
        self.assertLessEqual(two["placed"], zero["placed"])

    def test_the_lines_are_counted_on_the_safe_side(self):
        r = core(self, r"""
          out({ one: X.linesOf("Grapevine", 10, 2), two: X.linesOf("The Grapevine and La Viña workbook", 10, 1.5),
                long: X.linesOf("Supercalifragilisticexpialidocious", 10, 0.5), empty: X.linesOf("", 10, 1) });""")
        self.assertEqual(r["one"], 1)
        self.assertEqual(r["two"], 2)
        self.assertGreaterEqual(r["long"], 4, "a word wider than the box breaks: its pieces' lines")
        self.assertEqual(r["empty"], 1)


# ---------------------------------------------------------------------------------------------- the pages
BUILD_JS = r"""
process.env.ONLY = input.only;
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r40-crossword-"));
try {
  const elev = new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js" });
  const pages = await elev.toJSON();
  const site = (await imp("src/_data/site.js")).default();
  const games = (await imp("src/_data/games.js")).default();
  const crossword = (await imp("src/_data/crossword.js")).default();
  const want = new Set(input.urls);
  out({ pages: Object.fromEntries(pages.filter((p) => want.has(p.url)).map((p) => [p.url, p.content])),
        site: { url: site.url, title: site.title, title_es: site.title_es || "" }, games, crossword });
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""
URLS = [*PAGE.values(), *HUB.values(), *INDEX.values(), "/sitemap.xml"]
_BUILT: dict = {}


def built(case: unittest.TestCase) -> dict:
    """The build (once for the module): the crossword's pages and the hub from the FIXTURE pool, the search indexes
    and the sitemap — {pages, site, games, crossword, soup}."""
    if not _BUILT:
        r = run_js(case, BUILD_JS, data={"urls": URLS, "only": "games-crossword,games.njk,search-index,sitemap"}, timeout=600,
                   env={"CROSSWORD_CSV": str(POOL), "STRICT_BUILD": "", "ONLY": ""})
        from bs4 import BeautifulSoup
        missing = [u for u in URLS if u not in r["pages"]]
        case.assertEqual(missing, [], "pages the build did not write")
        r["soup"] = {u: BeautifulSoup(r["pages"][u], "lxml") for u in URLS if u.endswith("/")}
        _BUILT.update(r)
    return _BUILT


def graph(soup) -> list:
    return json.loads(soup.select("script[type='application/ld+json']")[-1].string)["@graph"]


SAMPLE_JS = LOAD + r"""
const res = {};
for (const L of ["en", "es"]) {
  const s = X.normalize({ lang: L, level: "easy", code: "GV65", sheets: 1, key: "none" });
  res[L] = plain(X.sheet(items, s, 0, input.words[L]));
}
out(res);
"""


class Page(unittest.TestCase):
    def setUp(self):
        self.b = built(self)
        self.s = i18n()

    def test_the_head_the_breadcrumb_the_menu_and_the_scripts(self):
        site = self.b["site"]
        base = site["url"].rstrip("/")
        for L, url in PAGE.items():
            soup = self.b["soup"][url]
            with self.subTest(lang=L):
                self.assertEqual(soup.html.get("lang"), L)
                # (round 43: its name in full, src/_i18n/headtitle.json — it says both magazines, so only "NETA 65" follows)
                self.assertEqual(soup.title.string, f"{self.s['headtitle.crossword.title'][L]} · NETA 65")
                self.assertEqual(soup.select_one('meta[name="description"]')["content"], self.s["crossword.meta_desc"][L])
                self.assertEqual(soup.select_one('link[rel="canonical"]')["href"], base + url)
                alt = {a["hreflang"]: a["href"] for a in soup.select('link[rel="alternate"][hreflang]')}
                self.assertEqual(alt, {"en": base + PAGE["en"], "es": base + PAGE["es"], "x-default": base + PAGE["en"]})
                crumbs = next(n for n in graph(soup) if n["@type"] == "BreadcrumbList")
                self.assertEqual([(i["name"], i.get("item")) for i in crumbs["itemListElement"]],
                                 [(self.s["nav.home"][L], base + ("/es/" if L == "es" else "/")),
                                  (self.s["nav.games"][L], base + HUB[L]), (self.s["crossword.title"][L], None)])
                # (the menu's; the page's own tab, in the games' bar, is tests/test_r43_games.py Bars)
                self.assertEqual({a["href"] for a in soup.select('a[aria-current="true"]:not(.cm-subnav-link)')}, {HUB[L]}, "Committee › Games")
                sheets = [re.sub(r"\?.*$", "", h["href"]) for h in soup.select('link[rel="stylesheet"]')]
                self.assertEqual(sheets, ["/assets/css/main.css", "/assets/css/crossword.css"], "one area stylesheet (it carries games.css)")
                scripts = [re.sub(r"\?.*$", "", s["src"]) for s in soup.select("script[src]")]
                order = ["/assets/js/games-core.js", "/assets/js/games-ui.js", "/assets/js/crossword-core.js",
                         "/assets/js/crossword.js", "/assets/vendor/alpine.min.js"]
                self.assertEqual([x for x in scripts if x in order], order, "the cores, the builder, then Alpine")
                self.assertIsNotNone(soup.select_one("script#gm-ui"))
                self.assertIsNotNone(soup.select_one("script#gm-sheet"))
                self.assertIn("gm-page", soup.body["class"])
                main = soup.select_one("main")
                self.assertIsNotNone(main.find("div", id="xw-print", recursive=False), "the print container is a child of <main>")
                self.assertIsNotNone(main.find("section", class_="gm-builder", recursive=False))
                text = soup.select_one("main").get_text(" ")
                self.assertNotRegex(text, r"\{[a-z_]+\}", "no {placeholder} left")

    def test_the_data_the_builder_gets(self):
        for L, url in PAGE.items():
            d = json.loads(self.b["soup"][url].select_one("script#xw-data").string)
            with self.subTest(lang=L):
                self.assertEqual(d["items"], ITEMS, "the fixture pool, as the checker gives it")
                self.assertEqual(d["themes"], ["grapevine", "lavina", "books", "history", "service", "steps", "traditions", "fun"])
                self.assertEqual(set(d["ui"]), {k[len("crossword.ui."):] for k in self.s if k.startswith("crossword.ui.")})
                self.assertEqual({k: v for k, v in d["ui"].items()}, {k[len("crossword.ui."):]: v[L] for k, v in self.s.items() if k.startswith("crossword.ui.")})
                for SL in LANGS:
                    self.assertEqual(d["sheet"][SL], {k[len("crossword.sheet."):]: v[SL] for k, v in self.s.items() if k.startswith("crossword.sheet.")})
                # (the site's address for the small print's "© 2026 …": the layout's #gm-info)
                self.assertNotIn("site", d)
                chips = self.b["soup"][url].select(".gm-group .chip [x-text^='themeN']")
                self.assertEqual(len(chips), len(d["themes"]), "a chip for each theme the clues use")

    def test_the_sample_is_the_sheet_the_core_makes(self):
        words = {}
        for L in LANGS:
            w = {k: self.s[f"crossword.sheet.{k}"][L] for k in ("title", "intro", "intro_bank", "across", "down", "bank")}
            w.update({k: self.s[f"games.sheet.{k}"][L] for k in ("name", "puzzle_of", "answers_for", "answer_key")})
            w["copy"] = self.b["games"]["copyright"]
            words[L] = w
        want = run_js(self, SAMPLE_JS, data={"items": ITEMS, "words": words}, needs_modules=False)
        for L, url in PAGE.items():
            soup = self.b["soup"][url]
            sh = want[L]
            p = sh["plan"]
            with self.subTest(lang=L):
                nojs = soup.select_one(".gm-builder > .gm-nojs")
                self.assertTrue(nojs.has_attr("data-nojs-only"))
                art = nojs.select_one(".gm-sample > .gm-sample-stage > article.gm-sheet.xw-sheet")
                self.assertIsNotNone(art)
                self.assertEqual((art["lang"], art["data-kind"], art["data-mode"], art["data-large"]), (L, "puzzle", p["mode"], "0"))
                # (the Meetings & contact strip: its place and width; the strip itself, tests/test_r43_xword.py)
                st = p["strip"]
                self.assertEqual(art.get("data-strip"), st["place"])
                self.assertEqual(art.get("data-corner"), f"{st['v']}-{st['h']}" if st["place"] == "corner" else None)
                style = dict(x.split(":", 1) for x in art["style"].split(";") if x)
                self.assertEqual(style, {"--pw": f"{p['box']['page']['w']}in", "--ph": f"{p['box']['page']['h']}in", "--m": f"{p['box']['margin']}in",
                                         "--cell": f"{p['cell']}in", "--clue": f"{p['cluePt']}pt", "--num": f"{p['numPt']}pt",
                                         "--letter": f"{p['letterPt']}pt", "--title": f"{p['titlePt']}pt", "--sub": f"{p['subPt']}pt",
                                         "--rows": str(sh["rows"]), "--cols": str(sh["cols"]), "--ccols": str(p["cols"]),
                                         "--strip": f"{st['box']['w']}in"})
                self.assertGreaterEqual(p["cluePt"], 7)
                cells = [(c["style"], (c.select_one(".xw-n").string if c.select_one(".xw-n") else ""), "is-shown" in c["class"])
                         for c in art.select(".xw-grid > .xw-c")]
                self.assertEqual(cells, [(f"grid-area:{c['r'] + 1}/{c['c'] + 1}", str(c["n"]) if c["n"] else "", c["show"]) for c in sh["cells"]])
                self.assertEqual(art.select(".xw-l"), [], "Easy prints no letter in the grid")
                self.assertEqual(art.select_one(".xw-grid")["aria-label"],
                                 self.s["crossword.ui.grid_label"][L].replace("{rows}", str(sh["rows"])).replace("{cols}", str(sh["cols"])))
                lists = art.select(".xw-list")
                self.assertEqual([x.select_one(".xw-h").string for x in lists], [words[L]["across"], words[L]["down"]])
                for lst, entries in zip(lists, (sh["across"], sh["down"])):
                    got = [(li.b.string, li.span.get_text("", strip=False)) for li in lst.select("li.xw-clue")]
                    self.assertEqual(got, [(str(e["n"]), f"{e['clue']} ({e['enumeration']})") for e in entries], "Easy shows the lengths")
                self.assertEqual([b.string for b in art.select(".xw-bank .xw-bw")], sh["bank"])
                self.assertEqual(art.select_one(".xw-bank .xw-h").string, words[L]["bank"])
                self.assertEqual(art.select_one(".xw-title").string, words[L]["title"])
                self.assertEqual(art.select_one(".xw-sub").string, words[L]["intro_bank"])
                self.assertEqual(art.select_one(".gm-sheet-name span").string, words[L]["name"])
                # (as every game's sheet: the puzzle and its code on the left, "© 2026 <our site>" on the right — no "Find
                # more at …" since round 43)
                self.assertEqual(art.select_one(".gm-sheet-meta").string,
                                 words[L]["puzzle_of"].replace("{n}", "1").replace("{total}", "1").replace("{code}", "GV65"))
                self.assertRegex(words[L]["copy"], r"^©\xa0\d{4} \S+$")
                self.assertEqual([(p["class"], p.string) for p in art.select(".gm-sheet-foot p")][1:], [(["gm-sheet-copy"], words[L]["copy"])])
                self.assertIsNotNone(art.select_one(".gm-sheet-logo svg use"), "the grapes")

    def test_the_sample_and_the_builder_draw_the_same_markup(self):
        """games-crossword.njk sheetHtml and crossword.js sheetEl: the same class names (a sheet looks the same with or
        without JavaScript, and prints the same)."""
        njk = (ROOT / "src" / "pages" / "games-crossword.njk").read_text(encoding="utf-8")
        macro = njk[njk.index("{% macro sheetHtml"):njk.index("{% endmacro %}")]
        js = (ROOT / "src" / "assets" / "js" / "crossword.js").read_text(encoding="utf-8")
        fn = js[js.index("function sheetEl"):js.index("function sticksOut")]
        classes = lambda s: {c for m in re.findall(r'class="([^"]+)"', s) for c in re.sub(r"\{\{.*?\}\}|\{%.*?%\}", " ", m).split()}
        js_classes = {c for m in re.findall(r'el\("\w+", "([^"]*)"', fn) for c in m.split()}
        self.assertEqual(classes(macro) - {"xw-logo-svg"}, js_classes)
        self.assertIn("' is-shown' if c.show", macro)
        self.assertIn('" is-shown"', fn)

    def test_found_by_the_site_search_and_in_the_sitemap(self):
        base = self.b["site"]["url"].rstrip("/")
        for L, url in INDEX.items():
            items = json.loads(self.b["pages"][url])["items"]
            other = "es" if L == "en" else "en"
            pre = "/es" if L == "es" else ""
            with self.subTest(lang=L):
                e = [x for x in items if x.get("id") == "page:games-crossword"]
                self.assertEqual(len(e), 1)
                e = e[0]
                self.assertEqual((e["k"], e["u"], e["src"], e["ic"]), ("page", pre + "/games/crossword/", "site", "square-pen"))
                self.assertEqual((e["t"], e["o"], e["ol"]), (self.s["crossword.title"][L], self.s["crossword.title"][other], other))
                self.assertEqual(e["s"], self.s["crossword.meta_desc"][L])
                for word in ("crossword", "crucigrama", "puzzle", "pistas"):
                    self.assertIn(word, e["x"])
        xml = self.b["pages"]["/sitemap.xml"]
        for L, url in PAGE.items():
            block = re.search(r"<url>\s*<loc>" + re.escape(base + url) + r"</loc>(.*?)</url>", xml, re.S)
            self.assertIsNotNone(block, url)
            alt = dict(re.findall(r'<xhtml:link rel="alternate" hreflang="([\w-]+)" href="([^"]+)"/>', block.group(1)))
            self.assertEqual(alt, {"en": base + PAGE["en"], "es": base + PAGE["es"], "x-default": base + PAGE["en"]})

    def test_the_hub_lists_it(self):
        self.assertIn("crossword", self.b["games"]["slugs"])
        for L, url in HUB.items():
            card = self.b["soup"][url].select_one('li.gm-game[data-game="crossword"]')
            with self.subTest(lang=L):
                self.assertIsNotNone(card)
                self.assertEqual(card.select_one("a")["href"], PAGE[L])
                self.assertEqual(card.select_one("h3").string, self.s["games.list.crossword.name"][L])


# ---------------------------------------------------------------------------------------------- the words
class Strings(unittest.TestCase):
    def test_every_key_in_both_languages_and_the_aa_way(self):
        data = json.loads((ROOT / "src" / "_i18n" / "crossword.json").read_text(encoding="utf-8"))
        for k, v in data.items():
            with self.subTest(key=k):
                self.assertTrue(k.startswith("crossword.") or k == "search.kw.crossword", k)
                self.assertTrue(v["en"].strip() and v["es"].strip())
                self.assertEqual(re.findall(r"\{(\w+)\}", v["en"]), re.findall(r"\{(\w+)\}", v["es"]), "the same placeholders")
                for L in LANGS:
                    self.assertNotRegex(v[L], r"(?i)\b(donat|buy now|raffle ticket|last name|apellido)", "the AA way")
                if "La Viña" in v["es"] and "Grapevine" in v["es"]:
                    self.assertLess(v["es"].index("La Viña"), v["es"].index("Grapevine"), "La Viña first in Spanish")
                if "La Viña" in v["en"] and "Grapevine" in v["en"]:
                    self.assertLess(v["en"].index("Grapevine"), v["en"].index("La Viña"), "Grapevine first in English")
        self.assertEqual(data["crossword.title"], {"en": "Grapevine & La Viña Crossword", "es": "Crucigrama de La Viña y Grapevine"})


if __name__ == "__main__":
    unittest.main()
