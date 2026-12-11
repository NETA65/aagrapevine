"""Round 40 · the Word Search (/games/word-search/ and /es/games/word-search/ — Committee › Games;
src/pages/games-word-search.njk) — the offline checks: the puzzles' logic run in Node.js, and what a real build
writes. The words' file itself (content/games/word-search.csv, its checker eleventy/filters/word-search.js) has
tests/test_word_search_csv.py; what a browser draws, fits and prints is tests/browser/test_r40_word_search.py.

  * Module      — src/assets/js/word-search-core.js (window.GVWordSearch) in a vm context after games-core.js, as
                  eleventy/game-cores.js runs it for the build: its names, in a context with a `window` and without
                  one; nothing without games-core.js; its plain-script syntax (an older phone runs it: no ?. or ??, no
                  arrow functions, no let / const) and its purity (no page, storage, network or clock); the build's
                  sample runs this very file; BLOCKED is the shifted list decoded (and has the drinking words).
  * Settings    — normalize never throws on junk (seeded random values of every type, prototype names, huge strings,
                  lists of junk) and always gives values in range; the presets' plans (Easy 10×10 8 words → ↓ …
                  Expert 20×20 22 words, all 8 directions, clues or lengths); Custom's keys; Large print's 15 × 15 cap
                  with fewer words (30 at most).
  * Sheets      — every preset × both languages × Large print on and off × a few codes: the grid's size and letters
                  (A–Z, and Ñ only in Spanish), every listed word found EXACTLY once in the grid — read in all 8
                  directions — and in one of the sheet's directions, no word of BLOCKED spelled with a filler letter
                  in it, as many words as the plan asks for, the list in its order; the same code and settings give the
                  same sheets (and sheet 3 is the same whether 3 or 30 sheets are made), another code others, "All the
                  same" sheet 1's on every sheet.
  * Drops       — your own words: a word too short, too long for the grid (measured whole, named cut with "…"),
                  typed twice or past the 40th named (mineWords); a word inside another (ART in HEART) left out
                  ("inside"); too many long words for a small grid: the same words dropped ("fit") every time, the rest
                  placed, the sheet still exact; "only my words"; a pool too small says how many it lacked (short); on
                  a crowded grid your own words go in first — never one of yours left out while the list's are placed;
                  supply() — the words there are for a sheet (yours after the inside check, the list's that can go with
                  them, a word inside another counted once: the builder's "22 words to choose from").
  * Filler      — the blocked words never come out of the filler: 120 sheets of 25 × 25 in each language (their
                  three-letter words would come up about once a grid by chance), and a filler of only two letters
                  ("Letters from the words" with your words of A and S alone), which the checks must draw again.
  * Layout      — Hard and Expert's filler is only the hidden words' letters; two words never share more than one square;
                  "prefer" crosses words far more than "allow"; one sheet (the fixture list, Medium, English, GV65)
                  pinned letter for letter — a change to the seeding, the order, the layout, the filler or BLOCKED
                  shows, so that a printed code keeps its sheets unless it is changed on purpose.
  * Pages, Link — keyPlan (4, 2 or 1 keys a page, the key's letters at 7 pt or more), pagesOf; the link: a round trip
                  gives the same settings back (seeded random settings, your words with commas, "|", line breaks and
                  emoji included), a hash without this game's marker is null, hostile hashes never throw; howTo and
                  listEntry in both languages.
  * Built       — both pages as the build writes them (the words of the fixture list tests/fixtures/word_search_csv/
                  pool.csv, never the committee's file): the language, the title, the description, the canonical
                  address and the hreflang pair, the breadcrumb (Home › Games › Word Search), the menu marking
                  Committee › Games, the scripts in their order and the ONE stylesheet; #wds-data holds exactly the
                  build's words, the themes, the builder's words and the sheet's words of BOTH languages, with no <, >
                  or & in it (the markup words of the fixture as escapes, their words given back exactly); the sample
                  sheet — Medium, the page's language, code GV65 — letter for letter the sheet the core draws in Node
                  from the page's own words, its list, its instructions, its small print, in both languages; the theme
                  chips; the Games hub lists it; both search indexes (page:games-word-search) and the sitemap.

The build: Eleventy with the site's own config and data, ONLY the games pages (games*), the search indexes and the
sitemap, the words from the fixture list (WORDSEARCH_CSV) and the bingo squares from bingo's fixture pool — so the
tests the publishing gate runs never judge the committee's files. A few seconds. Skipped without Node.js or the
site's npm packages (npm ci).

    python -m unittest tests.test_r40_word_search -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import random
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import ROOT, run_js  # noqa: E402
from test_word_search_csv import check_file, letters  # noqa: E402

CORE = "src/assets/js/word-search-core.js"
LANGS = ("en", "es")
PAGE = {"en": "/games/word-search/", "es": "/es/games/word-search/"}
HUB = {"en": "/games/", "es": "/es/games/"}
INDEX = {"en": "/search-index.json", "es": "/es/search-index.json"}
POOL = ROOT / "tests" / "fixtures" / "word_search_csv" / "pool.csv"
BINGO_POOL = ROOT / "tests" / "fixtures" / "bingo_csv" / "pool.csv"
SAMPLE_CODE = "GV65"
DIRS = ["E", "S", "SE", "NE", "W", "N", "NW", "SW"]
STEP = {"E": (0, 1), "S": (1, 0), "SE": (1, 1), "NE": (-1, 1), "W": (0, -1), "N": (-1, 0), "NW": (-1, -1), "SW": (1, -1)}
PRESETS = {"easy": (10, 10, 8, ["E", "S"], "words"), "medium": (13, 13, 12, ["E", "S", "SE", "NE"], "words"),
           "hard": (16, 16, 16, DIRS, "words"), "expert": (20, 20, 22, DIRS, "clues")}
POOL_ITEMS = check_file(POOL, theme_names=[]).items

LOAD = r"""
import vm from "node:vm";
const vmctx = vm.createContext({ console });
vm.runInContext(fs.readFileSync("src/assets/js/games-core.js", "utf8"), vmctx, { filename: "games-core.js" });
vm.runInContext(fs.readFileSync("src/assets/js/word-search-core.js", "utf8"), vmctx, { filename: "word-search-core.js" });
const G = vmctx.GVGames, W = vmctx.GVWordSearch;
const plain = (v) => JSON.parse(JSON.stringify(v));
const items = input && input.items ? input.items : [];
"""


def core(case: unittest.TestCase, js: str, data: dict | None = None):
    """Run `js` (it calls out(value)) with GVGames as G and GVWordSearch as W, input.items the words; returns the value."""
    return run_js(case, LOAD + js, data={"items": POOL_ITEMS, **(data or {})}, needs_modules=False)


def finds(grid: list[str], word: str) -> list[frozenset]:
    """Every place `word` reads in the grid, in all 8 directions, each place (set of squares) once."""
    rows, cols = len(grid), len(grid[0])
    out: set[frozenset] = set()
    for r in range(rows):
        for c in range(cols):
            for dr, dc in STEP.values():
                cells, ok = [], True
                for k, ch in enumerate(word):
                    rr, cc = r + dr * k, c + dc * k
                    if not (0 <= rr < rows and 0 <= cc < cols) or grid[rr][cc] != ch:
                        ok = False
                        break
                    cells.append(rr * cols + cc)
                if ok:
                    out.add(frozenset(cells))
    return list(out)


def path_of(w: dict, cols: int) -> frozenset:
    dr, dc = STEP[w["d"]]
    return frozenset((w["r"] + dr * k) * cols + w["c"] + dc * k for k in range(w["len"]))


def sheet_problems(case: unittest.TestCase, sh: dict, blocked: list[str], dirs: list[str]) -> list[str]:
    """What is wrong with a sheet: a listed word not found exactly once where it was placed, a direction the sheet does
    not use, a blocked word with a filler square, a letter that is not the language's."""
    out: list[str] = []
    grid, cols = sh["grid"], sh["cols"]
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ" + ("Ñ" if sh["lang"] == "es" else "")
    if len(grid) != sh["rows"] or any(len(row) != cols for row in grid):
        out.append("grid size")
    if any(ch not in alphabet for row in grid for ch in row):
        out.append("a letter not of the language: " + "".join(sorted({ch for row in grid for ch in row} - set(alphabet))))
    own = [path_of(w, cols) for w in sh["words"]]
    for w, p in zip(sh["words"], own):
        f = finds(grid, w["letters"])
        if f != [p]:
            out.append(f"{w['letters']}: found {len(f)}×" + ("" if p in f else " (not where placed)"))
        if w["d"] not in dirs:
            out.append(f"{w['letters']}: direction {w['d']}")
    for b in blocked:
        for place in finds(grid, b):
            if not any(place <= p for p in own):
                out.append(f"blocked word {len(b)} letters in the filler")
    return out


# ------------------------------------------------------------------------------------------------ the build
BUILD_JS = r"""
process.env.ONLY = input.only;
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r40-wds-"));
try {
  const elev = new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js" });
  const pages = await elev.toJSON();
  const site = (await imp("src/_data/site.js")).default();
  const ws = (await imp("src/_data/wordsearch.js")).default();
  const games = (await imp("src/_data/games.js")).default();
  const want = new Set(input.urls);
  out({ pages: Object.fromEntries(pages.filter((p) => want.has(p.url)).map((p) => [p.url, p.content])),
        site: { url: site.url, title: site.title, title_es: site.title_es || "" }, ws, games });
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""
URLS = [*PAGE.values(), *HUB.values(), *INDEX.values(), "/sitemap.xml"]
_BUILT: dict = {}


def built(case: unittest.TestCase) -> dict:
    """The build (once for the module): {pages, site, ws, games, soup: {url: BeautifulSoup}, data: {lang: #wds-data}}."""
    if not _BUILT:
        r = run_js(case, BUILD_JS, data={"urls": URLS, "only": "games,search-index,sitemap"}, timeout=600,
                   env={"WORDSEARCH_CSV": str(POOL), "BINGO_CSV": str(BINGO_POOL), "BINGO_WEEKLY": "", "MONTHLY_NOW": "2026-11-30",
                        "STRICT_BUILD": "", "ONLY": ""})
        from bs4 import BeautifulSoup
        missing = [u for u in URLS if u not in r["pages"]]
        case.assertEqual(missing, [], "pages the build did not write")
        r["soup"] = {u: BeautifulSoup(r["pages"][u], "lxml") for u in URLS if u.endswith("/")}
        r["data"] = {L: json.loads(r["soup"][PAGE[L]].select_one("script#wds-data").string) for L in LANGS}
        _BUILT.update(r)
    return _BUILT


def i18n() -> dict:
    out: dict = {}
    for f in sorted((ROOT / "src" / "_i18n").glob("*.json")):
        out.update(json.loads(f.read_text(encoding="utf-8")))
    return out


def random_value(r: random.Random, depth: int = 0):
    pick = r.randrange(12)
    if pick == 0:
        return None
    if pick == 1:
        return r.choice([True, False])
    if pick == 2:
        return r.choice([0, -1, 1e9, 3.7, float("nan") if False else 7, -0.5, 25, 26, 101])
    if pick == 3:
        return "".join(chr(r.randrange(0, 0x2FFF)) for _ in range(r.randrange(0, 12)))
    if pick == 4:
        return r.choice(["easy", "hard", "custom", "es", "en", "E,S", "1,2", "words", "clues", "a4", "landscape", "bw", "page"])
    if pick == 5 and depth < 2:
        return [random_value(r, depth + 1) for _ in range(r.randrange(0, 5))]
    if pick == 6 and depth < 2:
        return {"x": random_value(r, depth + 1)}
    if pick == 7:
        return "x" * r.choice([0, 61, 200, 5000])
    if pick == 8:
        return r.choice(["__proto__", "constructor", "1", "0", "true", "false", " 12 ", "-3"])
    return str(r.randrange(-5, 50))


KEYS = ["lang", "level", "off", "rows", "cols", "words", "dirs", "list", "filler", "cross", "levels", "mine", "only", "title",
        "intro", "name", "art", "info", "sheets", "same", "code", "key", "paper", "orient", "ink", "large"]


# ================================================================================================== Module
class Module(unittest.TestCase):
    API = ["VERSION", "LANGS", "THEMES", "LEVELS", "DIRS", "STEP", "ARROWS", "LISTS", "FILLERS", "CROSSES", "KEYS", "INKS",
           "LIMITS", "MIN_LEN", "MAX_LEN", "PRESETS", "DEFAULTS", "TRIES", "FILL_TRIES", "FREQ", "BLOCKED", "LETTER",
           "LETTER_LARGE", "DROP", "normalize", "plan", "fitLen", "letters", "inside", "pool", "themeCounts", "mineWords",
           "ownWords", "supply", "sheet", "sheets", "find", "capsules", "howTo", "listEntry", "lengthsOf", "keyPlan", "pagesOf", "roomCell", "stripPlan", "LIST_MIN",
           "LIST_MIN_LARGE", "LIST_COL", "LIST_COL_LARGE", "LIST_W", "LIST_W_LARGE", "ROOM", "WIDTH", "encode", "decode", "fromHash"]

    def test_the_module_its_plain_script_and_the_builds_loader(self):
        r = core(self, r"""
          const w = {};
          const bctx = vm.createContext({ window: w });
          vm.runInContext(fs.readFileSync("src/assets/js/games-core.js", "utf8"), bctx);
          vm.runInContext(fs.readFileSync("src/assets/js/word-search-core.js", "utf8"), bctx);
          const bare = vm.createContext({});
          vm.runInContext(fs.readFileSync("src/assets/js/word-search-core.js", "utf8"), bare);
          out({ keys: Object.keys(W), browser: Object.keys(w.GVWordSearch), alone: typeof vm.runInContext("typeof GVWordSearch", bare),
                aloneType: vm.runInContext("typeof GVWordSearch", bare), themes: W.THEMES, blocked: W.BLOCKED, freq: W.FREQ,
                version: W.VERSION, dirs: W.DIRS, presets: plain(W.PRESETS), defaults: plain(W.DEFAULTS) });""")
        self.assertEqual(r["keys"], self.API)
        self.assertEqual(r["browser"], self.API, "window.GVWordSearch in a browser")
        self.assertEqual(r["aloneType"], "undefined", "without games-core.js the core defines nothing (the page says so)")
        self.assertEqual(r["dirs"], DIRS)
        self.assertRegex(r["version"], r"^\d+\.\d+\.\d+$")
        for name, (rows, cols, words, dirs, lst) in PRESETS.items():
            p = r["presets"][name]
            self.assertEqual((p["rows"], p["cols"], p["words"], p["dirs"], p["list"]), (rows, cols, words, dirs, lst), name)
        self.assertEqual((r["defaults"]["level"], r["defaults"]["sheets"], r["defaults"]["key"]), ("medium", 10, "end"))
        # the filler's letters: the language's own (Ñ only in Spanish), every letter of A–Z at least once
        self.assertTrue(set("ABCDEFGHIJKLMNOPQRSTUVWXYZ") <= set(r["freq"]["en"]) and "Ñ" not in r["freq"]["en"])
        self.assertTrue(set("ABCDEFGHIJKLMNOPQRSTUVWXYZÑ") <= set(r["freq"]["es"]))
        # BLOCKED: the source's shifted list, decoded (one letter back, A from B … Z from A; Ñ as it is) — the drinking
        # words among them; every one at least 3 letters
        src = (ROOT / CORE).read_text(encoding="utf-8")
        shifted = " ".join(re.findall(r'"([a-zÑ ]+)"', src[src.index("var SHIFTED"):src.index("function unshift")]))
        back = lambda w: "".join("Z" if c == "A" else chr(ord(c) - 1) if "B" <= c <= "Z" else c for c in w.upper())  # noqa: E731
        want = list(dict.fromkeys(back(w) for w in shifted.split()))
        self.assertEqual(r["blocked"], want)
        self.assertGreaterEqual(len(want), 60)
        for drink in ("BEER", "WINE", "VODKA", "CERVEZA", "VINO", "TEQUILA", "COÑO", "ALE", "LAGER", "KEG", "DRINK", "SHOT", "DRUG",
                      "LSD", "BEBER", "BEBIDA", "COPA", "CHELA", "PEDA", "PISTO", "BIRRA", "MOTA"):
            self.assertIn(drink, r["blocked"])
        # (everyday words that only sometimes mean a drink or a drug stay off it: they would block ordinary words)
        for plain_word in ("POT", "BAR", "COKE", "COCA", "HIGH", "CRACK"):
            self.assertNotIn(plain_word, r["blocked"])
        self.assertTrue(all(len(w) >= 3 for w in want))
        # plain script, pure
        code = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
        code = "\n".join(line.split("//")[0] for line in code.splitlines())
        self.assertNotRegex(code, r"\?\.[A-Za-z_(\[]|\?\?|^\s*(import|export)\s")
        for bad in ("=>", "let ", "const ", "class ", "async ", "document", "window.", "localStorage", "sessionStorage",
                    "fetch(", "navigator", "XMLHttpRequest", "location", "Date.now", "new Date", "innerHTML", "eval(",
                    "Math.random", "crypto."):
            self.assertNotIn(bad, code, bad)
        loader = (ROOT / "eleventy" / "filters" / "word-search.js").read_text(encoding="utf-8")
        self.assertIn(f'const CORE = "{CORE}";', loader)
        self.assertIn('gameCore(CORE, "GVWordSearch")', loader)


# ================================================================================================== Settings
class Settings(unittest.TestCase):
    def test_normalize_never_throws_and_keeps_every_value_in_range(self):
        r = random.Random(4065)
        cases = [{k: random_value(r) for k in r.sample(KEYS, r.randrange(1, len(KEYS)))} for _ in range(300)]
        cases += [None, [], "x", 5, {"__proto__": {"polluted": 1}}, {"constructor": "x", "toString": 1},
                  {"dirs": [], "levels": [], "off": "a,b,,B!,c-d"}, {"mine": ["a", "b,c"], "title": ["x", "y"]}]
        res = core(self, r"""
          out(input.cases.map((c) => { try { return { s: plain(W.normalize(c)), p: plain(W.plan(W.normalize(c))) }; }
                                       catch (e) { return { err: String(e) }; } }).concat([{ polluted: ({}).polluted === undefined }]));""",
                   {"cases": cases})
        self.assertTrue(res.pop()["polluted"])
        for c, got in zip(cases, res):
            with self.subTest(case=str(c)[:120]):
                self.assertNotIn("err", got)
                s, p = got["s"], got["p"]
                # (round 44: and infoAlways, the page's own — never in a link: false unless the base says so)
                self.assertEqual(sorted(s), sorted(KEYS + ["infoAlways"]))
                self.assertIs(s["infoAlways"], False)
                self.assertIn(s["lang"], LANGS)
                self.assertIn(s["level"], ["easy", "medium", "hard", "expert", "custom"])
                self.assertTrue(6 <= s["rows"] <= 25 and 6 <= s["cols"] <= 25 and 4 <= s["words"] <= 40 and 1 <= s["sheets"] <= 100)
                self.assertTrue(s["dirs"] and set(s["dirs"]) <= set(DIRS) and s["dirs"] == [d for d in DIRS if d in s["dirs"]])
                self.assertTrue(s["levels"] and set(s["levels"]) <= {1, 2, 3})
                self.assertIn(s["list"], ["words", "clues", "lengths", "hidden"])
                self.assertTrue(all(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", t) for t in s["off"]))
                for k in ("only", "name", "art", "info", "same", "large"):
                    self.assertIsInstance(s[k], bool, k)
                self.assertLessEqual(len(s["title"]), 60)
                # (round 43: no limit of characters but the link's own — the sheet prints two lines)
                self.assertLessEqual(len(s["intro"]), 1000)
                self.assertLessEqual(len(s["mine"]), 4000)
                self.assertTrue(s["code"] == "" or re.fullmatch(r"[A-HJKMNP-Z2-9]{4,6}", s["code"]))
                self.assertTrue(3 <= p["maxLen"] <= 20 and p["rows"] <= 25 and p["words"] <= 40)
                if s["large"]:
                    self.assertTrue(p["rows"] <= 15 and p["cols"] <= 15 and p["words"] <= 30)

    def test_the_plans_custom_and_large_print(self):
        res = core(self, r"""
          const P = (raw) => plain(W.plan(W.normalize(raw)));
          out({ easy: P({ level: "easy" }), expert: P({ level: "expert" }), lengths: P({ level: "expert", list: "lengths" }),
                hidden: P({ level: "expert", list: "hidden" }), medWords: P({ level: "medium", list: "clues" }),
                custom: P({ level: "custom", rows: 8, cols: 21, words: 30, dirs: ["SE", "E"], list: "hidden", filler: "words",
                            cross: "prefer", levels: [3, 1] }),
                largeExpert: P({ level: "expert", large: true }), largeHard: P({ level: "hard", large: true }),
                largeEasy: P({ level: "easy", large: true }), largeCustom: P({ level: "custom", rows: 25, cols: 25, words: 40, large: true }),
                fit: [W.fitLen(10, 20, ["E"]), W.fitLen(10, 20, ["S"]), W.fitLen(10, 20, ["SE"]), W.fitLen(25, 25, ["E"])] });""")
        self.assertEqual((res["easy"]["rows"], res["easy"]["words"], res["easy"]["dirs"], res["easy"]["levels"], res["easy"]["maxLen"]),
                         (10, 8, ["E", "S"], [1], 10))
        self.assertEqual((res["expert"]["list"], res["lengths"]["list"], res["hidden"]["list"], res["medWords"]["list"]),
                         ("clues", "lengths", "clues", "words"))
        c = res["custom"]
        self.assertEqual((c["rows"], c["cols"], c["words"], c["dirs"], c["list"], c["filler"], c["cross"], c["levels"], c["maxLen"]),
                         (8, 21, 30, ["E", "SE"], "hidden", "words", "prefer", [1, 3], 20))
        self.assertEqual((res["largeExpert"]["rows"], res["largeExpert"]["cols"], res["largeExpert"]["words"]), (15, 15, 12))
        self.assertEqual((res["largeHard"]["rows"], res["largeHard"]["words"]), (15, 14))
        self.assertEqual((res["largeEasy"]["rows"], res["largeEasy"]["words"]), (10, 8), "an Easy grid is under the cap")
        self.assertEqual((res["largeCustom"]["rows"], res["largeCustom"]["words"]), (15, 14))
        self.assertEqual(res["fit"], [20, 10, 10, 20])


# ================================================================================================== Sheets
SHEETS_JS = r"""
const res = [];
for (const c of input.cases) {
  const s = W.normalize(c);
  const p = plain(W.plan(s));
  res.push({ c, p, sheets: plain(W.sheets(items, s)) });
}
out({ res, blocked: W.BLOCKED });
"""


class Sheets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = [{"lang": L, "level": lv, "large": large, "code": code, "sheets": 6}
                     for L in LANGS for lv in PRESETS for large in (False, True) for code in ("K7Q2", "GV65")]
        cls.cases += [{"lang": L, "level": "custom", "rows": 9, "cols": 22, "words": 14, "dirs": ["E", "W", "SW"], "list": "lengths",
                       "filler": "words", "cross": "prefer", "levels": [1, 2, 3], "code": "ZZ9X", "sheets": 4} for L in LANGS]
        cls.got = None

    def run_all(self):
        if Sheets.got is None:
            Sheets.got = core(self, SHEETS_JS, {"cases": self.cases})
        return Sheets.got

    def test_every_preset_both_languages_every_word_exactly_once(self):
        got = self.run_all()
        for r in got["res"]:
            c, p = r["c"], r["p"]
            for sh in r["sheets"]:
                with self.subTest(case=c, sheet=sh["index"]):
                    self.assertEqual((sh["rows"], sh["cols"], sh["lang"]), (p["rows"], p["cols"], c["lang"]))
                    self.assertEqual(sheet_problems(self, sh, got["blocked"], p["dirs"]), [])
                    self.assertEqual(len(sh["words"]), p["words"], "as many words as the plan asks for")
                    self.assertEqual((sh["dropped"], sh["short"]), ([], 0))
                    self.assertEqual(len({w["letters"] for w in sh["words"]}), len(sh["words"]))
                    for a in sh["words"]:
                        for b in sh["words"]:
                            if a is not b:
                                self.assertFalse(a["letters"] in b["letters"] or a["letters"] in b["letters"][::-1],
                                                 "no word inside another")
                    lt = [w["letters"] for w in sh["words"]]
                    key = lambda x: x.replace("Ñ", "N\u007f")  # noqa: E731
                    if p["list"] == "words":
                        self.assertEqual(lt, sorted(lt, key=key))
                    if p["list"] == "lengths":
                        self.assertEqual([len(x) for x in lt], sorted((len(x) for x in lt), reverse=True))
                    self.assertTrue(all(w["word"] for w in sh["words"]))

    def test_the_same_code_the_same_sheets(self):
        res = core(self, r"""
          const s = W.normalize({ lang: "es", level: "hard", code: "K7Q2", sheets: 30 });
          const s3 = W.normalize({ lang: "es", level: "hard", code: "K7Q2", sheets: 3 });
          const other = W.normalize({ lang: "es", level: "hard", code: "K7Q3", sheets: 3 });
          const same = W.normalize({ lang: "es", level: "hard", code: "K7Q2", sheets: 3, same: true });
          const a = plain(W.sheets(items, s)), b = plain(W.sheets(items, s3)), o = plain(W.sheets(items, other)),
                m = plain(W.sheets(items, same));
          out({ a: a.slice(0, 3), again: plain(W.sheets(items, s)).slice(0, 3), b, o, m, one: plain(W.sheet(items, s, 2)) });""")
        strip = lambda sh: {k: v for k, v in sh.items() if k != "index"}  # noqa: E731
        self.assertEqual(res["a"], res["again"], "the same code and settings: the same sheets")
        self.assertEqual(res["a"], res["b"], "sheet n is the same whether 3 or 30 sheets are made")
        self.assertEqual(res["one"], res["a"][2])
        self.assertNotEqual([x["grid"] for x in res["a"]], [x["grid"] for x in res["o"]], "another code: other sheets")
        self.assertEqual(len({tuple(x["grid"]) for x in res["a"]}), 3, "every sheet different")
        self.assertEqual([strip(x) for x in res["m"]], [strip(res["a"][0])] * 3, "All the same: sheet 1's on every sheet")
        self.assertEqual([x["index"] for x in res["m"]], [0, 1, 2])


# ================================================================================================== Drops
class Drops(unittest.TestCase):
    def test_your_own_words_and_the_drops(self):
        # fourteen words of 6 letters for a 6 × 6 grid, across and down: some cannot fit; the last too long for it
        long = "\n".join(["action", "spirit", "honest", "humble", "member", "growth | Yours", "smiles", "united", "kindly",
                          "letter", "minute", "orange", "purple", "window", "Language of the Heart"])
        res = core(self, r"""
          const tiny = W.normalize({ level: "custom", rows: 6, cols: 6, words: 4, dirs: ["E", "S"], code: "K7Q2", mine: input.long, only: true });
          const mine = W.normalize({ level: "custom", rows: 10, cols: 10, words: 10, code: "K7Q2", lang: "en",
                                     mine: "AA\nart | Drawings\nHEART | Love's home\nheart\nA very very long phrase indeed here\n" +
                                           Array.from({ length: 45 }, (x, i) => "word" + String.fromCharCode(97 + (i % 26)) + String.fromCharCode(97 + Math.floor(i / 26))).join("\n") });
          const onlyMine = W.normalize({ level: "medium", code: "K7Q2", only: true, mine: "grapevine | The magazine\nla viña\nart" });
          const shortPool = W.normalize({ level: "expert", code: "K7Q2", off: ["grapevine", "books", "steps", "traditions", "concepts", "slogans", "service", "lavina"] });
          out({ tiny: [plain(W.sheet(items, tiny, 0)), plain(W.sheet(items, tiny, 0)), plain(W.sheet(items, tiny, 1))],
                mine: plain(W.mineWords(mine)), mineSheet: plain(W.sheet(items, mine, 0)),
                only: plain(W.sheet(items, onlyMine, 0)), short: plain(W.sheet(items, shortPool, 0)), blocked: W.BLOCKED,
                inside: [W.inside("ART", "HEART"), W.inside("TRA", "HEART"), W.inside("ARTS", "HEART"), W.inside("HEART", "ART")] });""",
                   {"long": long})
        a, again, other = res["tiny"]
        self.assertEqual(a, again, "the same words dropped every time")
        self.assertTrue(a["dropped"] and all(d["why"] == "fit" for d in a["dropped"]))
        self.assertEqual(len(a["words"]) + len(a["dropped"]), 14, "every own word placed or dropped (the 15th is too long for 6 × 6)")
        self.assertGreaterEqual(len(a["words"]), 4)
        self.assertNotEqual(a["grid"], other["grid"])
        self.assertEqual(sheet_problems(self, a, res["blocked"], ["E", "S"]), [])
        self.assertEqual(sheet_problems(self, other, res["blocked"], ["E", "S"]), [])
        bad = {(b["word"], b["why"]) for b in res["mine"]["bad"]}
        self.assertIn(("AA", "short"), bad)
        self.assertIn(("heart", "twice"), bad)
        self.assertIn(("A very very long phrase indeed…", "long"), bad, "measured whole, named cut at 30 characters")
        self.assertEqual(next(b["n"] for b in res["mine"]["bad"] if b["why"] == "long"), 29, "every letter of it counted")
        self.assertEqual(sum(1 for b in res["mine"]["bad"] if b["why"] == "many"), 45 + 2 - 40)
        self.assertEqual(len(res["mine"]["words"]), 40)
        self.assertEqual(res["mine"]["words"][0], {"id": "mine-1", "word": "art", "letters": "ART", "clue": "Drawings", "custom": True})
        self.assertIn({"word": "art", "why": "inside", "other": "HEART"}, res["mineSheet"]["dropped"])
        self.assertEqual(res["inside"], [True, True, False, False])
        only = res["only"]
        self.assertEqual(sorted(w["letters"] for w in only["words"]), ["ART", "GRAPEVINE", "LAVINA"], "only my words: no others")
        self.assertEqual(only["short"], 0)
        self.assertEqual(next(w for w in only["words"] if w["letters"] == "GRAPEVINE")["clue"], "The magazine")
        self.assertGreater(res["short"]["short"], 0, "too few words in the themes left on: how many it lacked")
        self.assertEqual(len(res["short"]["words"]) + res["short"]["short"], 22)


    def test_your_own_words_go_in_before_the_lists(self):
        """A crowded Custom grid (12 × 12, 20 words, → ↓ ↘ ↗) with three of your words: a word of yours is never the one
        left out ("fit") — they go into the grid first, and a stuck check takes a list word out before yours. (Before:
        about 1 sheet in 8 lost one of yours while 14 list words were placed.)"""
        res = core(self, r"""
          const out1 = [];
          for (let i = 0; i < 60; i++) {
            const code = "W" + "ABCDEFGHJKMNPQRSTUVWXYZ23456789"[i % 31] + "23456789"[i % 8] + "XYZQ"[i % 4];
            const s = W.normalize({ level: "custom", rows: 12, cols: 12, words: 20, dirs: ["E", "S", "SE", "NE"], code,
                                    mine: "Rowlett\nGarland\nMesquite", sheets: 1 });
            const sh = plain(W.sheet(items, s, 0));
            out1.push({ code, lost: sh.dropped.filter((d) => d.why === "fit").map((d) => d.word), words: sh.words.map((w) => w.word),
                        fit: sh.dropped.filter((d) => d.why === "fit").length });
          }
          out({ out1 });""")
        fits = 0
        for r in res["out1"]:
            with self.subTest(code=r["code"]):
                self.assertFalse({"Rowlett", "Garland", "Mesquite"} & set(r["lost"]), r)
                self.assertTrue({"Rowlett", "Garland", "Mesquite"} <= set(r["words"]))
            fits += r["fit"]
        self.assertGreater(fits, 0, "the grid is crowded: list words are left out")

    def test_how_many_words_there_are_for_a_sheet(self):
        """supply(): your own words after the inside check, the list's that can go with them — a word inside another
        word of the pool (or a word that reads another backwards) counted once, none inside or around one of yours —
        what the builder's "22 words to choose from" says; a sheet short of words says by how many (short)."""
        mk = lambda i, en: {"id": f"t-{i}", "theme": "fun", "level": 1, "en": en, "es": "", "hint": {"en": "", "es": ""}}  # noqa: E731
        toy = [mk(i, w) for i, w in enumerate(["Vid", "Vidas", "Diversion", "Stop", "Pots", "Grapevine", "Heart", "Sponsor",
                                                "Unity", "Service", "Meeting"])]
        res = core(self, r"""
          const S = (raw) => W.normalize(Object.assign({ level: "custom", rows: 12, cols: 12, words: 12, levels: [1], code: "K7Q2" }, raw));
          const sh = plain(W.sheet(input.toy, S({}), 0));
          out({ plain: plain(W.supply(input.toy, S({}))), mine: plain(W.supply(input.toy, S({ mine: "vine\nart\nheart\nAA" }))),
                only: plain(W.supply(input.toy, S({ only: true, mine: "vine\nart\nheart" }))),
                none: plain(W.supply(input.toy, S({ only: true }))), off: plain(W.supply(input.toy, S({ off: ["fun"] }))),
                own: plain(W.ownWords(S({ mine: "art\nheart\nearth" }))), sh,
                long: plain(W.mineWords(S({ rows: 13, cols: 13, mine: "Supercalifragilisticexpialidocious" })).bad) });""",
                   {"toy": toy})
        # VID inside VIDAS (and DIVERSION backwards): it counts once; POTS reads STOP backwards: the first counts
        self.assertEqual(res["plain"], {"mine": 0, "list": 9, "total": 9, "need": 12})
        # your VINE is inside GRAPEVINE, ART inside your HEART (left out), HEART is the list's again; AA too short
        self.assertEqual(res["mine"], {"mine": 2, "list": 7, "total": 9, "need": 12})
        self.assertEqual(res["only"], {"mine": 2, "list": 0, "total": 2, "need": 1})
        self.assertEqual(res["none"], {"mine": 0, "list": 0, "total": 0, "need": 1})
        self.assertEqual(res["off"]["total"], 0)
        self.assertEqual([w["letters"] for w in res["own"]["words"]], ["HEART", "EARTH"])
        self.assertEqual(res["own"]["dropped"], [{"word": "art", "why": "inside", "other": "heart"}])
        sh = res["sh"]
        fit = [d for d in sh["dropped"] if d["why"] == "fit"]
        self.assertGreater(sh["short"], 0)
        self.assertEqual(len(sh["words"]) + len(fit) + sh["short"], 12, "a sheet short of words says by how many")
        self.assertLessEqual(len(sh["words"]), res["plain"]["total"])
        self.assertEqual(res["long"], [{"line": 1, "word": "Supercalifragilisticexpialidoc…", "why": "long", "n": 34, "max": 13}])


# ================================================================================================== Room
class Room(unittest.TestCase):
    """ROOM: a puzzle's list leaves its grid room on one page — the last words are left out ("room") only when their
    lines would not; never on a preset (any paper, orientation, Large print), and the list's widths are the
    stylesheet's."""

    def test_the_presets_never_lose_a_word_for_room(self):
        res = core(self, r"""
          const out1 = [];
          for (const lang of ["en", "es"]) for (const level of ["easy", "medium", "hard", "expert"]) for (const large of [false, true])
            for (const orient of ["portrait", "landscape"]) for (const paper of ["letter", "a4"]) {
              const s = W.normalize({ lang, level, large, orient, paper, code: "R00M".replace(/0/g, "Q"), sheets: 3 });
              W.sheets(items, s).forEach((sh) => out1.push({ c: [lang, level, large, orient, paper].join(" "),
                room: sh.dropped.filter((d) => d.why === "room").length }));
            }
          out(out1);""")
        self.assertEqual([r["c"] for r in res if r["room"]], [])
        self.assertEqual(len(res), 2 * 4 * 2 * 2 * 2 * 3)

    def test_too_many_long_clues_leave_words_out_the_same_way_every_time(self):
        clue = "A clue that is just about as long as a clue can be here ok."
        mine = "\n".join(f"word{chr(97 + i % 26)}{chr(97 + i // 26)}x | {clue}" for i in range(40))
        res = core(self, r"""
          const big = (raw) => W.normalize(Object.assign({ level: "custom", rows: 25, cols: 25, words: 40, list: "clues", only: true,
                                                         mine: input.mine, code: "K7Q2" }, raw));
          const r = {};
          for (const [k, raw] of [["portrait", {}], ["landscape", { orient: "landscape" }], ["large", { large: true }],
                                  ["largeLand", { large: true, orient: "landscape" }], ["words", { list: "words" }], ["noInfo", { info: false }]]) {
            const s = big(raw), p = W.plan(s), sh = plain(W.sheet(items, s, 0));
            const texts = sh.words.map((w) => W.listEntry(w, sh.list, s.lang).text);
            r[k] = { sh, again: plain(W.sheet(items, s, 0)), cell: W.roomCell(s, p, texts, sh.strip),
                     floor: (s.large ? W.ROOM.floorLarge : W.ROOM.floor) / 72 / (s.large ? W.LETTER_LARGE : W.LETTER) };
          }
          out({ r, blocked: W.BLOCKED });""", {"mine": mine})
        for k, v in res["r"].items():
            with self.subTest(case=k):
                sh = v["sh"]
                self.assertEqual(sh, v["again"], "the same words left out every time")
                room = [d for d in sh["dropped"] if d["why"] == "room"]
                self.assertEqual(len(sh["words"]) + len(sh["dropped"]), 40)
                self.assertGreaterEqual(v["cell"], v["floor"], "what is kept leaves the grid its floor")
                self.assertEqual(sheet_problems(self, sh, res["blocked"], DIRS[:4]), [])
                if k in ("landscape", "large", "largeLand"):
                    self.assertGreater(len(room), 0, "too many long clues for one page: some left out")
                    typed = [f"word{chr(97 + i % 26)}{chr(97 + i // 26)}x" for i in range(40)]
                    self.assertEqual([d["word"] for d in room], typed[::-1][:len(room)], "the last of your words go first")
        # (round 43: the Meetings & contact strip takes its compact size before a word is left out; without it all fit)
        self.assertEqual({k: v["sh"]["strip"] for k, v in res["r"].items()},
                         {"portrait": "compact", "landscape": "compact", "large": "compact", "largeLand": "compact", "words": "normal", "noInfo": "normal"})
        self.assertLessEqual(len([d for d in res["r"]["portrait"]["sh"]["dropped"] if d["why"] == "room"]), 6)
        self.assertEqual([d for d in res["r"]["noInfo"]["sh"]["dropped"] if d["why"] == "room"], [], "40 such clues fit a portrait Letter page")
        self.assertEqual([d for d in res["r"]["words"]["sh"]["dropped"] if d["why"] == "room"], [], "40 words fit any page")

    def test_the_lists_widths_are_the_stylesheets(self):
        res = core(self, "out({ col: W.LIST_COL, colL: W.LIST_COL_LARGE, w: W.LIST_W, wL: W.LIST_W_LARGE, min: [W.LIST_MIN, W.LIST_MIN_LARGE] });")
        css = re.sub(r"/\*.*?\*/", "", (ROOT / "src" / "assets" / "css" / "areas" / "word-search.css").read_text(encoding="utf-8"), flags=re.S)
        rules = {sel.strip(): dict(re.findall(r"(--list-(?:col|w)):\s*([\d.]+)in", body)) for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css)}
        base = rules[".wds-sheet"]
        clues = rules['.wds-sheet[data-list="clues"]']
        lengths = rules['.wds-sheet[data-list="lengths"]']
        large = rules['.wds-sheet[data-large="1"]']
        large_clues = rules['.wds-sheet[data-large="1"][data-list="clues"]']
        f = lambda d, k: float(d[k])  # noqa: E731
        self.assertEqual(res["col"], {"words": f(base, "--list-col"), "clues": f(clues, "--list-col"), "lengths": f(lengths, "--list-col")})
        self.assertEqual(res["w"], {"words": f(base, "--list-w"), "clues": f(clues, "--list-w"), "lengths": f(lengths, "--list-w")})
        self.assertEqual(res["colL"], {"words": f(large, "--list-col"), "clues": f(large_clues, "--list-col"), "lengths": f(large, "--list-col")})
        self.assertEqual(res["wL"], {"words": f(large, "--list-w"), "clues": f(large_clues, "--list-w"), "lengths": f(large, "--list-w")})
        app = (ROOT / "src" / "assets" / "js" / "word-search.js").read_text(encoding="utf-8")
        self.assertIn("var SIZES = [11, 10.5, 10, 9.5, 9, 8.5, 8], SIZES_LARGE = [16, 15, 14, 13, 12];", app)
        self.assertEqual(res["min"], [8, 12], "ROOM counts the list at the builder's smallest sizes")


# ================================================================================================== Filler
class Filler(unittest.TestCase):
    def test_the_blocked_words_never_come_out_of_the_filler(self):
        res = core(self, r"""
          const out1 = [];
          for (const lang of ["en", "es"]) {
            const s = W.normalize({ lang, level: "custom", rows: 25, cols: 25, words: 4, dirs: ["E", "S"], levels: [1], code: "BLQK", sheets: 60 });
            out1.push(...plain(W.sheets(items, s)));
          }
          // a filler of two letters: your words of A and S alone, "Letters from the words"
          const two = W.normalize({ level: "custom", rows: 12, cols: 12, words: 4, filler: "words", only: true, code: "K7Q2", sheets: 3,
                                    mine: "SAAS\nASSA\nAASS" });
          out({ big: out1, two: plain(W.sheets(items, two)), blocked: W.BLOCKED });""")
        self.assertEqual(len(res["big"]), 120)
        three = [b for b in res["blocked"] if len(b) == 3]
        chance = 0
        for sh in res["big"]:
            with self.subTest(lang=sh["lang"], sheet=sh["index"]):
                self.assertEqual(sheet_problems(self, sh, res["blocked"], ["E", "S"]), [])
            chance += sum(1 for b in three if finds(sh["grid"], b))
        for sh in res["two"]:
            with self.subTest(two_letters=sh["index"]):
                self.assertEqual(sheet_problems(self, sh, res["blocked"], DIRS[:4]), [])
                self.assertEqual(sorted(w["letters"] for w in sh["words"]), ["AASS", "ASSA", "SAAS"])
        self.assertEqual(chance, 0)


# ================================================================================================== Layout
def shared_squares(sh: dict) -> tuple[int, int]:
    """(the most squares any two placed words share, how many squares two or more words share) of a sheet."""
    paths = [path_of(w, sh["cols"]) for w in sh["words"]]
    most = max((len(a & b) for i, a in enumerate(paths) for b in paths[i + 1:]), default=0)
    seen: dict = {}
    for p in paths:
        for x in p:
            seen[x] = seen.get(x, 0) + 1
    return most, sum(1 for n in seen.values() if n > 1)


class Layout(unittest.TestCase):
    """What the layout and the filler promise, held so that a change to them has to be made on purpose: the words' own
    letters as filler (Hard, Expert), never two words along the same line on more than one square, "prefer" crossing
    more than "allow", and one sheet pinned letter for letter (the seeding and the order: the same code must keep giving
    the same sheets — a printed code is out there)."""

    # the fixture list's Medium sheet 1 of code GV65 in English (tests/fixtures/word_search_csv/pool.csv); a change to
    # the seed, the order, the layout, the filler or BLOCKED changes it — then make sure it is meant, and paste the new one
    GOLDEN = ("".join(["AOETAVEHPOMGE", "RDLAVINARNALN", "ACEEYSREAEGIE", "UTHSEUBSMDATP", "TSQKIAEIEAZEI", "OHOOYVSNDYIRS",
                       "NJMUSFTVIANAN", "OGTNTMOETTETH", "MTSIOAFNAAYUD", "OEATRHBTTTARJ", "UELYIIIOIISEH", "SQONEZLROMOEE",
                       "EOATSKLYNEART"]),
              ["ART", "AUTONOMOUS", "BESTOFBILL", "INVENTORY", "JOKES", "LAVINA", "LITERATURE", "MAGAZINE", "MEDITATION",
               "ONEDAYATATIME", "STORIES", "UNITY"])

    @classmethod
    def setUpClass(cls):
        cls.got = None

    def run_all(self):
        if Layout.got is None:
            Layout.got = core(self, r"""
              const words = [], pairs = [];
              for (const lang of ["en", "es"]) for (const level of ["hard", "expert"]) for (const code of ["K7Q2", "GV65", "ZZ9X"])
                words.push(plain(W.sheet(items, W.normalize({ lang, level, code }), 0)));
              for (const code of ["K7Q2", "GV65", "ZZ9X", "M4RT", "Q2W3", "HN7P"]) for (const cross of ["allow", "prefer"])
                pairs.push({ code, cross, sh: plain(W.sheet(items, W.normalize({ level: "custom", rows: 16, cols: 16, words: 16, dirs: W.DIRS,
                                                                                  levels: [1, 2, 3], cross, code }), 0)) });
              const golden = plain(W.sheet(items, W.normalize({ level: "medium", lang: "en", code: "GV65" }), 0));
              out({ words, pairs, golden, blocked: W.BLOCKED });""")
        return Layout.got

    def test_the_words_own_letters_as_filler(self):
        for sh in self.run_all()["words"]:
            with self.subTest(lang=sh["lang"], n=sh["n"], code=sh["code"]):
                self.assertEqual(sh["filler"], "words")
                own = set("".join(w["letters"] for w in sh["words"]))
                self.assertEqual(set("".join(sh["grid"])) - own, set(), "every letter one of the hidden words'")

    def test_two_words_share_one_square_at_most_and_prefer_crosses_more(self):
        got = self.run_all()
        for sh in got["words"] + [p["sh"] for p in got["pairs"]]:
            with self.subTest(lang=sh["lang"], code=sh["code"], rows=sh["rows"]):
                self.assertLessEqual(shared_squares(sh)[0], 1, "never two words along the same line on more than one square")
        crossings = {"allow": 0, "prefer": 0}
        for p in got["pairs"]:
            self.assertEqual(sheet_problems(self, p["sh"], got["blocked"], DIRS), [])
            crossings[p["cross"]] += shared_squares(p["sh"])[1]
        self.assertGreater(crossings["prefer"], 2 * crossings["allow"], crossings)

    def test_one_sheet_pinned(self):
        g = self.run_all()["golden"]
        self.assertEqual(sheet_problems(self, g, self.run_all()["blocked"], DIRS[:4]), [])
        self.assertEqual(("".join(g["grid"]), [w["letters"] for w in g["words"]]), self.GOLDEN)


# ================================================================================================== Pages, Link
class PagesAndLink(unittest.TestCase):
    def test_key_plans_and_page_counts(self):
        res = core(self, r"""
          const K = (raw) => plain(W.keyPlan(W.normalize(raw)));
          const N = (raw) => plain(W.pagesOf(W.normalize(raw)));
          out({ med: K({}), big: K({ level: "custom", rows: 25, cols: 25 }), bigLand: K({ level: "custom", rows: 25, cols: 25, orient: "landscape" }),
                page: K({ key: "page", level: "expert" }), a4: K({ level: "expert", paper: "a4" }),
                n: [N({}), N({ key: "none" }), N({ same: true }), N({ key: "page", sheets: 7 }), N({ sheets: 1 }),
                    N({ level: "custom", rows: 25, cols: 25, sheets: 5 })] });""")
        self.assertEqual((res["med"]["per"], res["med"]["across"], res["med"]["down"]), (4, 2, 2))
        self.assertEqual(res["big"]["per"], 2, "a 25 × 25 key needs half a page to keep its letters at 7 pt")
        self.assertEqual(res["page"]["per"], 1)
        for k in ("med", "big", "bigLand", "page", "a4"):
            self.assertGreaterEqual(res[k]["pt"], 7, k)
        self.assertEqual([n["total"] for n in res["n"]], [13, 10, 11, 14, 2, 8])

    def test_a_link_gives_the_same_settings_back(self):
        r = random.Random(65)
        cases = []
        for _ in range(150):
            c = {k: random_value(r) for k in r.sample(KEYS, r.randrange(1, len(KEYS)))}
            cases.append(c)
        cases.append({"mine": "Hola, amigo | una pista, con comas\nGrupo base | «casa» & más\n🍇 uvas\n100% | #1 & =", "title": "A, B & C #1",
                      "intro": "50% más = ¿sí?", "off": ["fun"], "dirs": ["W"], "code": "K7Q2", "lang": "es"})
        cases.append({"off": [], "level": "custom", "levels": [3], "sheets": 100})
        res = core(self, r"""
          out({ rt: input.cases.map((c) => { const s = W.normalize(c); const h = W.encode(s);
                                             return { s: plain(s), back: plain(W.fromHash(h)), h }; }),
                none: ["", "#", "#main", "#lang=es&code=K7Q2", "#grid=5x5&code=K7Q2", "#%E0%A4%A", "#ws", "#=1"].map((h) => W.fromHash(h)),
                junk: ["#ws=1&rows=%", "#ws=1&__proto__=1&constructor=x&level=hard", "#ws=1&" + "a".repeat(40000),
                       "#ws=1&rows=999&cols=-4&words=abc&dirs=Q,E&levels=7&sheets=0", "#ws=1&mine=" + "x%0A".repeat(3000)]
                      .map((h) => { try { return plain(W.fromHash(h)); } catch (e) { return "threw " + e; } }),
                proto: ({}).level === undefined });""", {"cases": cases})
        for c, got in zip(cases, res["rt"]):
            with self.subTest(case=str(c)[:100]):
                self.assertTrue(got["h"].startswith("#ws=1"))
                self.assertEqual(got["back"], got["s"], got["h"][:200])
        self.assertEqual(res["none"], [None] * 8, "a hash without this game's marker holds none of its settings")
        self.assertIsNone(res["junk"][2], "a link longer than GVGames.HASH_MAX holds nothing")
        for j in res["junk"][:2] + res["junk"][3:]:
            self.assertIsInstance(j, dict, j)
        self.assertEqual(res["junk"][1]["level"], "hard")
        self.assertEqual((res["junk"][3]["rows"], res["junk"][3]["cols"], res["junk"][3]["dirs"], res["junk"][3]["sheets"]),
                         (25, 6, ["E"], 1))
        self.assertTrue(res["proto"])

    def test_the_instructions_and_the_list_in_both_languages(self):
        strings = i18n()
        words = {L: {k[len("wordsearch.sheet."):]: v[L] for k, v in strings.items() if k.startswith("wordsearch.sheet.")} for L in LANGS}
        res = core(self, r"""
          const H = (raw, L) => W.howTo(W.normalize(Object.assign({ lang: L }, raw)), input.words[L], { words: [1, 2, 3] });
          const r = {};
          for (const L of ["en", "es"]) r[L] = [H({ level: "easy" }, L), H({ level: "medium" }, L), H({ level: "hard" }, L),
            H({ level: "expert" }, L), H({ level: "expert", list: "lengths" }, L), H({ level: "custom", list: "hidden", dirs: ["E", "W"] }, L),
            H({ intro: "  My   own  words " }, L), H({ intro: "First line\n\n and the\nrest" }, L)];
          const w = { word: "Language of the Heart", letters: "LANGUAGEOFTHEHEART", clue: "Bill W.'s writings", len: 18 };
          const n = { word: "recién llegado", letters: "RECIENLLEGADO", clue: "", len: 13 };
          out({ how: r, entries: [W.listEntry(w, "words", "en"), W.listEntry(w, "clues", "en"), W.listEntry(w, "lengths", "en"),
                                  W.listEntry(n, "clues", "es"), W.listEntry(n, "lengths", "es")].map(plain) });""", {"words": words})
        en, es = res["how"]["en"], res["how"]["es"]
        self.assertEqual(en[0], "Find the words in the list. They go across (→) and down (↓).")
        self.assertEqual(en[2], "Find the words in the list. Words can go in any direction, even backwards, and can share letters as "
                                "they cross over each other.")
        self.assertTrue(en[3].startswith("Solve each clue") and es[3].startswith("Resuelve cada pista"))
        self.assertTrue(en[4].startswith("Find the words: the list shows only"))
        self.assertEqual(en[5], "Find the 3 words hidden in the grid. They go → ←.")
        self.assertEqual(es[5], "Encuentra las 3 palabras escondidas en la cuadrícula. Van así: → ←.")
        self.assertEqual((en[6], es[6]), ("My own words", "My own words"))
        self.assertEqual(en[7], "First line\nand the rest", "a typed line break kept, at most one")
        # (a word's blanks joined by no-break spaces, a phrase's words by an em space: a line breaks only between words)
        blanks = lambda *ns: " ".join(" ".join("_" * n) for n in ns)  # noqa: E731
        self.assertEqual([e["text"] for e in res["entries"]],
                         ["Language of the Heart", "Bill W.'s writings (8, 2, 3, 5)", blanks(8, 2, 3, 5), blanks(6, 7), blanks(6, 7)])


# ================================================================================================== Built
class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.strings = i18n()

    def w(self, key, lang):
        return self.strings[key][lang]

    def test_the_head_the_breadcrumb_the_menu_and_the_assets(self):
        b = built(self)
        for L in LANGS:
            with self.subTest(lang=L):
                soup = b["soup"][PAGE[L]]
                self.assertEqual(soup.html["lang"], L)
                self.assertEqual(soup.title.string, self.w("headtitle.wordsearch.title", L) + " · NETA 65")
                self.assertEqual(soup.select_one('meta[name="description"]')["content"], self.w("wordsearch.meta_desc", L))
                canon = soup.select_one('link[rel="canonical"]')["href"]
                self.assertTrue(canon.endswith(PAGE[L]), canon)
                alts = {a["hreflang"]: a["href"] for a in soup.select('link[rel="alternate"][hreflang]')}
                self.assertTrue(alts["en"].endswith(PAGE["en"]) and alts["es"].endswith(PAGE["es"]))
                crumbs = None
                for s in soup.select('script[type="application/ld+json"]'):
                    data = json.loads(s.string)
                    for node in data.get("@graph", [data]):
                        if node.get("@type") == "BreadcrumbList":
                            crumbs = [i["name"] for i in node["itemListElement"]]
                self.assertEqual(crumbs, [self.w("nav.home", L), self.w("nav.games", L), self.w("wordsearch.title", L)])
                cur = [a.get("href") for a in soup.select('header a[aria-current="true"]')]
                self.assertTrue(cur and all(h.endswith(HUB[L]) for h in cur), cur)
                scripts = [re.sub(r"\?.*$", "", s["src"]) for s in soup.select("script[src]") if "/assets/js/" in s["src"]]
                mine = [s for s in scripts if s.rsplit("/", 1)[1] in ("games-core.js", "games-ui.js", "word-search-core.js", "word-search.js")]
                self.assertEqual([s.rsplit("/", 1)[1] for s in mine], ["games-core.js", "games-ui.js", "word-search-core.js", "word-search.js"])
                sheets = [re.sub(r"\?.*$", "", l["href"]) for l in soup.select('link[rel="stylesheet"]')]
                self.assertEqual([s.rsplit("/", 1)[1] for s in sheets if "/assets/css/" in s], ["main.css", "word-search.css"])
                self.assertIsNotNone(soup.select_one("script#gm-ui"), "gamesWords: the shared builder words")
                self.assertIsNotNone(soup.select_one("#wds-print.gm-print"))
                self.assertNotIn("{", soup.select_one("main").get_text().replace("{{", ""), "no unfilled {placeholder}")

    def test_the_scripts_data_both_languages_no_markup(self):
        b = built(self)
        for L in LANGS:
            with self.subTest(lang=L):
                raw = b["soup"][PAGE[L]].select_one("script#wds-data").string
                self.assertFalse(set("<>&") & set(raw), "no <, > or & in the JSON (escaped)")
                d = b["data"][L]
                self.assertEqual(d["items"], b["ws"]["items"])
                self.assertEqual(d["items"], POOL_ITEMS, "the build's words are the fixture list's")
                self.assertEqual(d["themes"], b["ws"]["themes"])
                self.assertEqual(d["ui"], {k[len("wordsearch.ui."):]: v[L] for k, v in self.strings.items() if k.startswith("wordsearch.ui.")})
                for SL in LANGS:
                    self.assertEqual(d["sheet"][SL], {k[len("wordsearch.sheet."):]: v[SL] for k, v in self.strings.items()
                                                      if k.startswith("wordsearch.sheet.")})
                # (the site's address for the small print's "© 2026 …" is the layout's, with the strip's facts: #gm-info)
                self.assertNotIn("site", d)
                gm = json.loads(b["soup"][PAGE[L]].select_one("script#gm-info").string)
                self.assertEqual(gm["site"], b["games"]["site"])
                mk = next(i for i in d["items"] if i["id"] == "fn-markup")
                self.assertEqual((mk["en"], mk["hint"]["en"]), ("<b>Bold</b> & Co", "</script><script>__h1=1</script>"))
                page = b["pages"][PAGE[L]]
                self.assertNotIn("<script>__h1", page)
                self.assertNotIn("<img src=x", page)

    def test_the_sample_sheet_is_the_cores(self):
        b = built(self)
        res = run_js(self, LOAD + r"""
          const r = {};
          for (const L of ["en", "es"]) {
            const s = W.normalize({ level: "medium", lang: L, sheets: 1, same: false, code: input.code });
            const sh = plain(W.sheet(input.data[L].items, s, 0));
            r[L] = { sh, how: W.howTo(s, input.data[L].sheet[L], sh), entries: sh.words.map((w) => W.listEntry(w, sh.list, L).text) };
          }
          out(r);""", data={"data": b["data"], "code": SAMPLE_CODE}, needs_modules=False)
        for L in LANGS:
            with self.subTest(lang=L):
                soup = b["soup"][PAGE[L]]
                sample = soup.select_one(".gm-nojs .gm-sample .wds-sheet")
                self.assertIsNotNone(sample, "the no-JS sample sheet")
                want = res[L]
                self.assertEqual(sample["lang"], L)
                self.assertEqual(sample["data-list"], "words")
                svg = sample.select_one("svg.wds-grid")
                self.assertEqual(svg["viewbox" if svg.has_attr("viewbox") else "viewBox"], "0 0 13 13")
                texts = svg.select(".wds-letters text")
                self.assertEqual(len(texts), 169)
                grid = ["".join(t.get_text() for t in texts[r * 13:(r + 1) * 13]) for r in range(13)]
                self.assertEqual(grid, want["sh"]["grid"], "letter for letter the core's sheet")
                self.assertEqual((texts[0]["x"], texts[0]["y"]), ("0.5", "0.723"))
                self.assertEqual([li.get_text() for li in sample.select(".wds-words li")], want["entries"])
                self.assertEqual(len(want["entries"]), 12)
                self.assertEqual(sample.select_one(".gm-sheet-title").get_text(), self.w("wordsearch.sheet.title", L))
                self.assertEqual(sample.select_one(".wds-how").get_text(), want["how"])
                self.assertEqual(sample.select_one(".wds-list-h").get_text(), self.w("wordsearch.sheet.list_words", L))
                self.assertEqual(sample.select_one(".gm-sheet-field").get_text(), self.w("games.sheet.name", L))
                meta = sample.select_one(".gm-sheet-meta").get_text()
                self.assertEqual(meta, self.w("games.sheet.puzzle_of", L).replace("{n}", "1").replace("{total}", "1")
                                                .replace("{code}", SAMPLE_CODE))
                # (round 43) "© <the build's year> <our site>" — and no "Find more at …" any more
                copy = sample.select_one(".gm-sheet-copy")
                self.assertEqual((copy.get_text(), copy["data-lastmod"]), ("©\xa02026 " + b["games"]["site"], "skip"))
                self.assertNotIn("aalavina.org", sample.get_text())
                # (round 43) the Meetings & contact strip between the body and the small print: tests/test_r43_games.py
                self.assertEqual([k["class"][0] for k in sample.find_all(recursive=False)],
                                 ["gm-sheet-head", "gm-sheet-name", "gm-sheet-body", "gm-sheet-info", "gm-sheet-foot"])
                self.assertTrue(svg.get("aria-label", "").startswith(self.w("wordsearch.sheet.grid_label", L).split("{")[0]))
                # every listed word is in the sample's grid exactly once
                for w in want["sh"]["words"]:
                    self.assertEqual(len(finds(grid, w["letters"])), 1, w["letters"])
                # the page's words: the theme chips, the difficulty, the sheet's language first in the page's
                chips = [c.get_text(" ", strip=True) for c in soup.select(".wds-chip-theme span:first-child")]
                self.assertEqual(chips, [self.w("wordsearch.theme." + t, L) for t in b["data"][L]["themes"]])
                langs = [c["lang"] for c in soup.select('[aria-labelledby="wds-lang-l"] .chip')]
                self.assertEqual(langs, [L, "es" if L == "en" else "en"])

    def test_found_the_hub_the_search_and_the_sitemap(self):
        b = built(self)
        for L in LANGS:
            with self.subTest(lang=L):
                hub = b["soup"][HUB[L]]
                card = hub.select_one('li.gm-game[data-game="word-search"] a')
                self.assertIsNotNone(card, "the hub lists the Word Search")
                self.assertTrue(card["href"].endswith(PAGE[L]))
                items = json.loads(b["pages"][INDEX[L]])["items"]
                other = "es" if L == "en" else "en"
                hit = [e for e in items if e.get("id") == "page:games-word-search"]
                self.assertEqual(len(hit), 1)
                e = hit[0]
                self.assertEqual((e["k"], e["u"], e["src"], e["ic"]),
                                 ("page", ("/es" if L == "es" else "") + "/games/word-search/", "site", "text-search"))
                self.assertEqual((e["t"], e["o"], e["ol"]), (self.w("wordsearch.title", L), self.w("wordsearch.title", other), other))
                self.assertEqual(e["s"], self.w("wordsearch.meta_desc", L))
                for word in ("word search", "sopa de letras", "puzzle", "cuadrícula"):
                    self.assertIn(word, e["x"])
        sm = b["pages"]["/sitemap.xml"]
        self.assertIn("/games/word-search/</loc>", sm)
        self.assertIn('hreflang="es" href="', sm)
        self.assertRegex(sm, r"/es/games/word-search/")

    def test_aa_wording(self):
        for L in LANGS:
            words = " ".join(v[L] for k, v in self.strings.items() if k.startswith("wordsearch.") or k == "search.kw.word_search").lower()
            for bad in ("buy", "purchase", "donat", "ticket", "compra", "boleto", "apellido", "last name", "selfie"):
                self.assertNotIn(bad, words, bad)
        self.assertTrue(self.w("wordsearch.meta_desc", "es").find("La Viña") < self.w("wordsearch.meta_desc", "es").find("Grapevine"),
                        "La Viña first in Spanish")
        self.assertTrue(self.w("wordsearch.meta_desc", "en").find("Grapevine") < self.w("wordsearch.meta_desc", "en").find("La Viña"))


if __name__ == "__main__":
    unittest.main()
