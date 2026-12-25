"""Round 40 · the Raffle number picker (/games/raffle/ and /es/games/raffle/ — Committee › Games): a FREE door-prize
drawing from the numbers on the registration badges, on a screen only. The logic, src/assets/js/raffle-core.js
(window.GVRaffle, on GVGames: games-core.js), runs here in Node.js in a vm context as the browser runs it; the page
(src/pages/games-raffle.njk) is checked as a real build writes it. What a browser shows — the setup, the draw and its
roll, Claimed / Not here / Undo, a reload, Start over, presentation mode and Space, the CSV download, offline after one
visit, a 320px phone at 150 % text — is tests/browser/test_r40_raffle.py.

  * Module     — the module's names, in a context with a `window` and without one; its plain-script syntax (an older
                 phone runs it: no ?. or ??, no arrow functions, no let / const) and its purity (no page, storage,
                 network, clock or Math.random: the random source and the moment come in as arguments).
  * Parse      — the badges' numbers as the spec writes them ("1-150, 201-260, 300") and every way to write a range (a
                 hyphen, an en or em dash, a minus sign, "to", "a", "al", "hasta", spaces around it or not), every
                 separator (commas, semicolons, spaces, new lines, CRLF), leading zeros; a reversed range read the right
                 way round and said; overlapping pieces merged and said ("overlap", "twice"), neighbours merged quietly;
                 the left-out numbers (only those on the badges count; one that is not is said); every mistake pointed
                 out by its place (start / end slice the very piece, its line) — a sign, letters, a range without its
                 first or last number, two dashes, a number over 9,999,999, a thousands comma or space, too long, too many
                 pieces, too many numbers, all left out —, listed in the order of the text; the limits exactly (100,000
                 numbers, 9,999,999; a box over 20,000 characters said "long" through drawing() too — the page's
                 path —, never read cut short); a comma after a range read the same whatever the spaces around its dash
                 or word ("1 - 150,201 - 260" is the list "1-150,201-260" is), and a thousands one when that range
                 would read backwards ("1-1,500") or when 3 digits end the piece and the one-range reading is a drawing
                 too ("1-2,500": asked, never 3 numbers in silence; "1-150,300" stays a list); a space inside a number
                 ("10 000", "1-10 000": the badge 0 never read out of it) asked, while "001 050", "1-150 300" and
                 "1-2 500" stay lists.
  * Hostile    — hundreds of seeded random texts (signs, emoji, lone surrogates, control characters, "__proto__",
                 HTML), every type of value, a megabyte of text: never an exception, never Object.prototype touched,
                 every place inside the text, the result's shape kept.
  * Pool       — the index → number mapping (numberAt, indexOf) against a brute-force set on random ranges and
                 left-outs; every draw is the very number a brute-force list of the numbers not drawn yet gives for the
                 same random value (the mapping past the drawn numbers, availAt).
  * Fair       — never a number twice until the pool is empty (several pools, left-outs among them), then "empty";
                 exactly uniform over a whole cycle of a stub source (also after numbers were drawn); within the
                 chi-square bound over a seeded stream; the biased tail and junk values rejected (unbiasedIndex); a
                 source that gives nothing ends in an Error and leaves the drawing as it was; with the real crypto
                 source (node:crypto, as the browser's): the next number and each place of a whole drawing uniform.
  * Steps      — the drawing's steps: Draw, Claimed, Not here — draw again (the number out for good, the same prize
                 again), Undo last (step by step, back to the start), Draw closing a waiting number as claimed, the
                 prizes in order top to bottom and bottom to top (grand prize last), extras after the last prize, a
                 drawing without prizes, a setup with mistakes that never draws, claimed extras never counted as prizes
                 given; on seeded random sessions, each Undo gives back exactly the drawing before the step it undoes.
  * Keep       — serialize / deserialize: a JSON round trip at every step of seeded random sessions gives the same
                 rows, the same status and the same next draws; every corrupt state is refused (null), never thrown —
                 a time no Date can hold among them —; seeded random mangling never throws, and what is accepted is a
                 sound drawing.
  * Results    — the text to copy and the CSV: a BOM (UTF-8: EF BB BF), the header, CRLF, a row a draw, accents and Ñ
                 kept, a cell that would be a formula (= + - @, a tab) neutralized with a ', commas and quotes quoted.
  * Display    — plain, zero-padded to 2–7 digits, with a prefix (cut at 8 characters).
  * Speed      — a 100,000-number pool: 1,000 draws, keeping them and reading them back, each well under its budget.
  * Built      — both pages as a build writes them: the head, the breadcrumb (Home › Games › Raffle number picker), the
                 menu, the scripts in order and the one stylesheet, the games' shared words (gamesWords), the
                 script's words (#raffle-data), the no-JS notice, NO print button, no unfilled {placeholder}; the hub's
                 card and tips; both search indexes; the sitemap with its hreflang pair.
  * Strings    — every raffle.* key the page names and every word the script asks for, in English AND Spanish, every
                 {placeholder} one the script fills in, no word for nothing; the AA wording (free, nothing sold — the
                 Seventh Tradition —, no lottery or price, La Viña first in Spanish).
  * Docs       — how-to/raffle.md and the content/games/README.md section.

Skipped without Node.js (tests/nodejs.py); the Built class needs the site's npm packages (npm ci).

    python -m unittest tests.test_r40_raffle -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import ROOT, run_js  # noqa: E402

LANGS = ("en", "es")
CORE = "src/assets/js/raffle-core.js"
APP = ROOT / "src" / "assets" / "js" / "raffle.js"
PAGE = ROOT / "src" / "pages" / "games-raffle.njk"
RAFFLE = {"en": "/games/raffle/", "es": "/es/games/raffle/"}
HUB = {"en": "/games/", "es": "/es/games/"}
INDEX = {"en": "/search-index.json", "es": "/es/search-index.json"}
BINGO_POOL = ROOT / "tests" / "fixtures" / "bingo_csv" / "pool.csv"
DAY = "2026-11-18"
ERROR_CODES = ("char", "letters", "start", "end", "shape", "big", "thousands", "spaced", "long", "pieces", "many", "empty")
NOTE_CODES = ("overlap", "twice", "reversed", "outside")

LOAD = r"""
import vm from "node:vm";
const vmctx = vm.createContext({ console });
vm.runInContext(fs.readFileSync("src/assets/js/games-core.js", "utf8"), vmctx, { filename: "games-core.js" });
vm.runInContext(fs.readFileSync("src/assets/js/raffle-core.js", "utf8"), vmctx, { filename: "raffle-core.js" });
const G = vmctx.GVGames, R = vmctx.GVRaffle;
const plain = (v) => JSON.parse(JSON.stringify(v));
// a seeded stream of uint32s: two streams of the same seed give the same numbers
const stream = (seed) => { const r = G.rng(seed); return () => Math.floor(r() * 4294967296) >>> 0; };
// every number of [[a, b] …] (small pools only)
const expand = (ranges) => { const out = []; for (const [a, b] of ranges) for (let n = a; n <= b; n++) out.push(n); return out; };
const polluted = () => Object.keys(Object.prototype).length + Object.keys(Array.prototype).length +
  vm.runInContext("Object.keys(Object.prototype).length + Object.keys(Array.prototype).length + (({}).polluted ? 1 : 0)", vmctx);
"""


def js_slice(text: str, start: int, end: int) -> str:
    """text[start:end] in JavaScript's units (UTF-16 code units: an emoji is two) — the core's places are the
    textarea's own."""
    b = text.encode("utf-16-le")
    return b[2 * start:2 * end].decode("utf-16-le")


def core(case: unittest.TestCase, js: str, data=None):
    """Run `js` (it calls out(value)) with GVGames as G and GVRaffle as R; returns the value."""
    return run_js(case, LOAD + js, data=data, needs_modules=False)


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def i18n() -> dict:
    out: dict = {}
    for f in sorted((ROOT / "src" / "_i18n").glob("*.json")):
        out.update(json.loads(read(f)))
    return out


def group(strings: dict, prefix: str, lang: str) -> dict:
    """eleventy.config.js tGroup: every string under the prefix, the prefix taken off."""
    return {k[len(prefix):]: v[lang] for k, v in strings.items() if k.startswith(prefix) and len(k) > len(prefix)}


# ------------------------------------------------------------------------------------------------ the module
class Module(unittest.TestCase):
    API = ["VERSION", "STATE_VERSION", "MAX_POOL", "MAX_NUMBER", "MAX_TEXT", "MAX_PIECES", "MAX_ERRORS", "MAX_PRIZES",
           "MAX_QTY", "NAME_MAX", "PREFIX_MAX", "MODES", "ORDERS", "DEFAULTS", "parse", "display", "normalizeSetup",
           "prizeTotal", "prizeAt", "drawing", "draw", "claim", "notHere", "undo", "status", "rows", "numberAt",
           "indexOf", "serialize", "deserialize", "text", "csv", "csvCell", "prizeLabel"]

    def test_the_module_and_its_plain_script(self):
        r = core(self, r"""
          const w = {};
          const c2 = vm.createContext({ window: w });
          vm.runInContext(fs.readFileSync("src/assets/js/games-core.js", "utf8"), c2);
          vm.runInContext(fs.readFileSync("src/assets/js/raffle-core.js", "utf8"), c2);
          out({ keys: Object.keys(R), browser: Object.keys(w.GVRaffle), limits: [R.MAX_POOL, R.MAX_NUMBER, R.STATE_VERSION],
                defaults: plain(R.DEFAULTS), modes: plain(R.MODES), orders: plain(R.ORDERS), version: R.VERSION });""")
        self.assertEqual(r["keys"], self.API)
        self.assertEqual(r["browser"], self.API, "window.GVRaffle in a browser")
        self.assertEqual(r["limits"], [100000, 9999999, 1])
        self.assertEqual(r["modes"], ["plain", "pad", "prefix"])
        self.assertEqual(r["orders"], ["top", "bottom"])
        self.assertEqual(r["defaults"]["order"], "top")
        self.assertEqual(r["defaults"]["prizes"], [])
        self.assertRegex(r["version"], r"^\d+\.\d+\.\d+$")
        src = read(ROOT / CORE)
        code = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
        code = "\n".join(line.split("//")[0] for line in code.splitlines())
        self.assertNotRegex(code, r"\?\.[A-Za-z_(\[]|\?\?|^\s*(import|export)\s")
        for bad in ("=>", "let ", "const ", "class ", "async ", "document", "window.", "localStorage", "sessionStorage",
                    "fetch(", "navigator", "XMLHttpRequest", "indexedDB", "location", "Date.now", "new Date",
                    "innerHTML", "eval(", "crypto.", "Math.random"):
            self.assertNotIn(bad, code, bad)
        self.assertIn('typeof window !== "undefined" ? window : globalThis', code)
        self.assertIn("G.unbiasedIndex(", code, "the draw is GVGames' fair draw")

    def test_the_page_loads_the_scripts_in_order(self):
        front = read(PAGE).split("---")[1]
        self.assertIn('pageScripts: ["/assets/js/games-core.js", "/assets/js/games-ui.js", "/assets/js/raffle-core.js", '
                      '"/assets/js/raffle.js"]', front)
        self.assertIn('pageStyles: ["/assets/css/raffle.css"]', front)
        self.assertIn("gamesWords: true", front)
        self.assertIn("pageKey: games", front)
        # the screen never draws with Math.random, never writes HTML from a word (its code, the comments out)
        app = "\n".join(line.split("//")[0] for line in re.sub(r"/\*.*?\*/", "", read(APP), flags=re.S).splitlines())
        self.assertNotIn("Math.random", app)
        self.assertNotIn("innerHTML", app)
        self.assertIn("U.randomUint32()", app)


# ------------------------------------------------------------------------------------------------ the numbers
class Parse(unittest.TestCase):
    def parse(self, cases: list) -> list:
        return core(self, "out(input.map(([a, b]) => plain(R.parse(a, b))));", data=cases)

    def test_the_spec_example_and_every_way_to_write_a_range(self):
        texts = ["1-150, 201-260, 300", "1 - 150; 201 – 260\n300", "1—150,201−260 , 300", "1 to 150\n201 TO 260\r\n300",
                 "1 a 150 201 al 260 300", "1 hasta 150; 201 thru 260; 300", "1 through 150, 201~260, 300",
                 "001-150, 0201-0260, 00300", "  1-150 ,, ;; 201-260 \n\n 300  ", "1‐150, 201‑260, 300", "1‒150 201-260 300"]
        for text, r in zip(texts, self.parse([[t, ""] for t in texts])):
            with self.subTest(text=text):
                self.assertTrue(r["ok"], r["errors"])
                self.assertEqual(r["ranges"], [[1, 150], [201, 260], [300, 300]])
                self.assertEqual((r["total"], r["count"], r["out"], r["max"]), (211, 211, 0, 300))
                self.assertEqual((r["errors"], r["notes"]), ([], []))

    def test_reversed_overlapping_and_neighbours(self):
        cases = [["150-1", ""], ["1-150, 100-200", ""], ["300, 300", ""], ["1-150, 151-200", ""], ["10-20, 1-5, 3-12", ""],
                 ["5-5", ""], ["0", ""], ["1-100\n50-60\n55-70", ""]]
        r = self.parse(cases)
        self.assertEqual(r[0]["ranges"], [[1, 150]])
        self.assertEqual([(n["code"], n["text"], n["a"], n["b"]) for n in r[0]["notes"]], [("reversed", "150-1", 1, 150)])
        self.assertEqual(r[1]["ranges"], [[1, 200]])
        self.assertEqual([(n["code"], n["text"], n["text2"]) for n in r[1]["notes"]], [("overlap", "1-150", "100-200")])
        self.assertEqual(r[1]["count"], 200, "the numbers in both count once")
        self.assertEqual(r[2]["ranges"], [[300, 300]])
        self.assertEqual([n["code"] for n in r[2]["notes"]], ["twice"])
        self.assertEqual((r[3]["ranges"], r[3]["notes"]), ([[1, 200]], []), "neighbours merge quietly")
        self.assertEqual(r[4]["ranges"], [[1, 20]])
        self.assertTrue(r[4]["notes"])
        self.assertEqual((r[5]["ranges"], r[5]["count"]), ([[5, 5]], 1))
        self.assertEqual((r[6]["ranges"], r[6]["ok"]), ([[0, 0]], True), "0 is a badge number too")
        self.assertEqual(r[7]["ranges"], [[1, 100]])
        # a note's place is the later piece, on its own line
        for n in r[7]["notes"]:
            self.assertEqual(js_slice(cases[7][0], n["start"], n["end"]), n["text2"])
            self.assertEqual(n["line"], cases[7][0][:n["start"]].count("\n") + 1)

    def test_left_out_numbers(self):
        r = self.parse([["1-100", "5, 10-19, 500"], ["1-100", "90-150"], ["1-10", "1-10"], ["1-10", "11-20"], ["", "5"],
                        ["1-10, 20-30", "8-22"]])
        self.assertEqual(r[0]["pool"], [[1, 4], [6, 9], [20, 100]])
        self.assertEqual((r[0]["total"], r[0]["out"], r[0]["count"]), (100, 11, 89))
        self.assertEqual([(n["code"], n["field"], n["text"]) for n in r[0]["notes"]], [("outside", "out", "500")])
        self.assertEqual((r[1]["count"], r[1]["out"], r[1]["notes"]), (89, 11, []), "partly on the badges: not said")
        self.assertFalse(r[2]["ok"])
        self.assertEqual([(e["code"], e["field"], e["start"]) for e in r[2]["errors"]], [("empty", "out", -1)])
        self.assertEqual((r[3]["count"], [n["code"] for n in r[3]["notes"]]), (10, ["outside"]))
        self.assertEqual((r[4]["ok"], r[4]["total"], r[4]["notes"]), (False, 0, []), "no badges yet: nothing to say")
        self.assertEqual(r[5]["pool"], [[1, 7], [23, 30]])

    def test_every_mistake_is_pointed_out_by_its_place(self):
        cases = {
            "char": ["1.000", "#5", "5½", "7 😀", "1-5x?", "3,5.5"],
            "letters": ["A-5", "B12", "1to5", "del 1", "uno"],
            "start": ["-5", "to 20", "– 3"],
            "end": ["5-", "5 to", "7 –"],
            "shape": ["1-5-9", "1--5", "1 - 5 - 9"],
            "big": ["10000000", "1-99999999", "00000000012345678"],
            "thousands": ["1,000", "2,500", "1-1,000", "1 to 1,000", "1,000-2,000"],
            "spaced": ["1 000", "10 000", "1-10 000", "1 050", "1 000-2 000", "10\u00a0000"],
        }
        flat = [(code, f"300, {t}\n77") for code, ts in cases.items() for t in ts]
        res = self.parse([[t, ""] for _, t in flat])
        for (code, text), r in zip(flat, res):
            with self.subTest(code=code, text=text):
                self.assertFalse(r["ok"])
                self.assertIn(code, [e["code"] for e in r["errors"]], r["errors"])
                for e in r["errors"]:
                    self.assertEqual(js_slice(text, e["start"], e["end"]), e["text"], "start / end slice the piece itself")
                    self.assertEqual(e["line"], js_slice(text, 0, e["start"]).count("\n") + 1)
                    self.assertEqual(e["field"], "ranges")
                    self.assertNotIn("\n", e["text"])
                # the good pieces around it are still read (the count shows them; the drawing waits for the fix)
                self.assertIn([300, 300], r["ranges"])
                self.assertIn([77, 77], r["ranges"])
        # in the order of the text (the thousands commas are found first, in a pass of their own: never listed first)
        text = "1-150, 201-260, 300, 1.000\n7-, A-5, 1,000 hasta"
        r = self.parse([[text, ""]])[0]
        self.assertEqual([(e["code"], e["text"], e["line"]) for e in r["errors"]],
                         [("char", "1.000", 1), ("end", "7-", 2), ("letters", "A-5", 2), ("thousands", "1,000", 2)])
        # …and the ones kept past MAX_ERRORS are the first in the text: 60 mistakes, a thousands comma the last
        r = self.parse([[", ".join(f"{n}-" for n in range(1, 60)) + ", 7,000", ""]])[0]
        self.assertEqual((len(r["errors"]), r["errorsMore"]), (50, 10))
        self.assertEqual([e["text"] for e in r["errors"]], [f"{n}-" for n in range(1, 51)])
        # a mistake in "Leave out" is that box's
        r = self.parse([["1-10", "3, 4-"]])[0]
        self.assertEqual([(e["code"], e["field"], e["text"]) for e in r["errors"]], [("end", "out", "4-")])
        # lists typed without spaces stay lists; the thousands comma is only where it reads as one
        ok = self.parse([["1-150,201-260", ""], ["5,10,15", ""], ["1-150,300", ""], ["10, 500", ""]])
        self.assertEqual([x["ok"] for x in ok], [True] * 4)
        self.assertEqual(ok[2]["ranges"], [[1, 150], [300, 300]])

    def test_a_comma_after_a_range_reads_the_same_whatever_the_spaces(self):
        # (the robustness review, round 40: "1 - 150,201 - 260" and "1 to 150,201 to 260" were a thousands mistake while
        # "1-150,201-260" was a list — and "1-1,500" was read as 1 and 500 while "1 to 1,500" was a mistake)
        forms = ["{a}-{b}", "{a} - {b}", "{a} – {b}", "{a}—{b}", "{a}- {b}", "{a} -{b}", "{a} to {b}", "{a} TO {b}",
                 "{a} a {b}", "{a} al {b}", "{a} hasta {b}", "{a} thru {b}"]
        lists, wrong = [], []
        for f in forms:
            for g in forms:
                for sep in (",", ", ", ";", "\n"):
                    lists.append(f.format(a=1, b=150) + sep + g.format(a=201, b=260))
            # a range that would read backwards or as one number before a tight comma: a thousands comma, never a list
            for a, b, q in ((1, 1, "500"), (100, 2, "500"), (5, 5, "250"), (300, 150, "201"), (1, 1, "000"), (7, 2, "050")):
                wrong.append((f.format(a=a, b=b) + "," + q, f"{b},{q}"))
        res = self.parse([[t, ""] for t in lists] + [[t, ""] for t, _ in wrong])
        for text, r in zip(lists, res):
            with self.subTest(text=text):
                self.assertTrue(r["ok"], r["errors"])
                self.assertEqual(r["ranges"], [[1, 150], [201, 260]])
        for (text, piece), r in zip(wrong, res[len(lists):]):
            with self.subTest(text=text):
                self.assertFalse(r["ok"])
                self.assertEqual([(e["code"], e["text"]) for e in r["errors"]], [("thousands", piece)])
                self.assertEqual(r["ranges"], [], "neither the range nor the 3 digits are read")
        # what stays as it was: a number that starts its piece, 3 digits after a 0, a range word glued to a number
        # (letters)
        more = self.parse([["5 1,000", ""], ["1-1,000", ""], ["1to 150,201", ""], ["del 1 al 150", ""]])
        self.assertEqual([(e["code"], e["text"]) for e in more[0]["errors"]], [("thousands", "1,000")])
        self.assertEqual([(e["code"], e["text"]) for e in more[1]["errors"]], [("thousands", "1,000")])
        self.assertEqual([(e["code"], e["text"]) for e in more[2]["errors"]], [("letters", "1to")])
        self.assertEqual([(e["code"], e["text"]) for e in more[3]["errors"]], [("letters", "del")])
        # (the correctness and robustness reviews, round 40: "1-2,500" — 2,500 badges in US English — was read in
        # silence as 1, 2 and 500, a drawing of 3 numbers.) After a range read forwards, 3 digits that END their piece
        # are a thousands comma when the one range they would make is a drawing too (at most 100,000 numbers): asked,
        # in every form of the range and in Leave out; where that range would be no drawing, the list is the only
        # reading ("1-150,300": 1–150300 is 150,300 numbers); a dash or a range word after the 3 digits makes them a
        # range's first number, a list (the spec's "1-150,201-260")
        asked = ["1-2,500", "1 to 2,500", "1 - 9,100", "1-9,999", "1 a 2,500", "1—2,500\n7", "1-2,500;7", "1-2,500, 7",
                 "0-2,500", "1-99,999", "1-15,300", "1-2,500 7"]
        lists = [("1-150,300", [[1, 150], [300, 300]]), ("1-150,201-260,300", [[1, 150], [201, 260], [300, 300]]),
                 ("100-150,300", [[100, 150], [300, 300]]), ("1-2,500-600", [[1, 2], [500, 600]]),
                 ("1-2,500 to 600", [[1, 2], [500, 600]]), ("1-99,999-100000", [[1, 99], [999, 100000]]),
                 ("1-2, 500", [[1, 2], [500, 500]])]
        res = self.parse([[t, ""] for t in asked] + [[t, ""] for t, _ in lists] + [["1-5000", "1-2,500"]])
        for text, r in zip(asked, res):
            with self.subTest(text=text):
                self.assertFalse(r["ok"])
                self.assertEqual([e["code"] for e in r["errors"]], ["thousands"], r["errors"])
                e = r["errors"][0]
                self.assertEqual(js_slice(text, e["start"], e["end"]), e["text"])
                self.assertRegex(e["text"], r"^\d{1,3},\d{3}$")
        for (text, ranges), r in zip(lists, res[len(asked):]):
            with self.subTest(text=text):
                self.assertTrue(r["ok"], r["errors"])
                self.assertEqual(r["ranges"], ranges)
        self.assertEqual([(e["field"], e["code"], e["text"]) for e in res[-1]["errors"]], [("out", "thousands", "2,500")])

    def test_a_space_inside_a_number(self):
        # (the verification of round 40: thousands grouped with a space — "10 000", the way Spanish pages and ISO write
        # them — were read in silence as two numbers, 0 among them: "1-10 000" a drawing of 0–10, "1 000" of 0 and 1.)
        # 3 digits that start with 0, one space after 1–3 digits that do not: 000 always (no badge is 000; a range
        # from it neither), other ones when they end their piece after a number under 100 — in every range form, with
        # a no-break or a narrow no-break space, in Leave out too
        asked = [("1-10 000", ["10 000"]), ("10 000", ["10 000"]), ("1 000", ["1 000"]), ("1 to 10 000", ["10 000"]),
                 ("1 - 10 000", ["10 000"]), ("1 a 2 000;7", ["2 000"]), ("1-100 000", ["100 000"]),
                 ("1 000-2 000", ["1 000", "2 000"]), ("1 000-2000", ["1 000"]), ("1 050", ["1 050"]),
                 ("1-25 075", ["25 075"]), ("10\u00a0000", ["10\u00a0000"]), ("10\u202f000", ["10\u202f000"]),
                 ("300, 1 000\n77", ["1 000"])]
        lists = [("001 050", [[1, 1], [50, 50]]), ("100 050", [[50, 50], [100, 100]]), ("1-150 300", [[1, 150], [300, 300]]),
                 ("1-2 500", [[1, 2], [500, 500]]), ("10 500", [[10, 10], [500, 500]]), ("1 050-060", [[1, 1], [50, 60]]),
                 ("000-099", [[0, 99]]), ("10\n050", [[10, 10], [50, 50]]), ("1-150 201-260 300", [[1, 150], [201, 260], [300, 300]])]
        res = self.parse([[t, ""] for t, _ in asked] + [[t, ""] for t, _ in lists] + [["1-20000", "13, 10 000"]])
        for (text, pieces), r in zip(asked, res):
            with self.subTest(text=text):
                self.assertFalse(r["ok"])
                self.assertEqual([(e["code"], e["text"]) for e in r["errors"]], [("spaced", x) for x in pieces])
                for e in r["errors"]:
                    self.assertEqual(js_slice(text, e["start"], e["end"]), e["text"])
                self.assertNotIn([0, 0], r["ranges"], "the badge 0 is never read out of it")
                self.assertTrue(all(a > 0 for a, _ in r["ranges"]), r["ranges"])
        self.assertEqual(res[len(asked) - 1]["ranges"], [[77, 77], [300, 300]], "the good pieces around it are read")
        for (text, ranges), r in zip(lists, res[len(asked):]):
            with self.subTest(text=text):
                self.assertTrue(r["ok"], r["errors"])
                self.assertEqual(r["ranges"], ranges)
        self.assertEqual([(e["field"], e["code"], e["text"]) for e in res[-1]["errors"]], [("out", "spaced", "10 000")])

    def test_the_limits(self):
        many = " ".join(str(n % 1000) for n in range(5001))      # (5,001 pieces in under 20,000 characters)
        self.assertLess(len(many), 20000)
        r = self.parse([["1-100000", ""], ["0-99999", ""], ["1-100001", ""], ["9999999", ""], ["9999990-9999999", ""],
                        ["1-9999999", "100001-9999999"], ["x" * 20001, ""], [many, ""], ["1-100", "x"]])
        self.assertEqual((r[0]["ok"], r[0]["count"]), (True, 100000))
        self.assertEqual((r[1]["ok"], r[1]["count"]), (True, 100000))
        self.assertFalse(r[2]["ok"])
        self.assertEqual([(e["code"], e["count"], e["start"]) for e in r[2]["errors"]], [("many", 100001, -1)])
        self.assertTrue(r[3]["ok"])
        self.assertEqual((r[4]["count"], r[4]["max"]), (10, 9999999))
        self.assertEqual((r[5]["ok"], r[5]["count"], r[5]["total"]), (True, 100000, 9999999), "the limit is the drawing's")
        self.assertIn("long", [e["code"] for e in r[6]["errors"]])
        # (the correctness review, round 40: the setup cut the boxes to 20,000 characters BEFORE the check, so "long"
        # never showed and a cut number — 4222 → 42 — was read in silence.) Through drawing(), the page's path: said
        long = "".join(f"{n}\n" for n in range(1, 6001))           # 28,893 characters
        d = core(self, "const d = R.drawing({ ranges: input, out: input }); out({ len: [d.setup.ranges.length, d.setup.out.length], ok: d.check.ok, "
                       "errors: d.check.errors.map((e) => [e.field, e.code, e.start, e.end]), count: d.check.count });", data=long)
        self.assertEqual(d["len"], [20001, 20001], "one character past the limit kept: enough to say it")
        self.assertFalse(d["ok"])
        self.assertEqual(d["errors"], [["ranges", "long", 20000, 20001], ["out", "long", 20000, 20001]])
        at = core(self, "out(R.drawing({ ranges: input }).check);", data="1-50 " + " " * 19995)
        self.assertEqual((at["ok"], at["errors"]), (True, []), "exactly 20,000 characters: read whole")
        self.assertEqual([e["code"] for e in r[7]["errors"]], ["pieces"])
        self.assertEqual(r[7]["ranges"], [[0, 999]], "the pieces before the limit are read")
        # mistakes are listed up to MAX_ERRORS; the rest is counted
        bad = ", ".join(f"{n}-" for n in range(1, 80))
        r = self.parse([[bad, ""]])[0]
        self.assertEqual((len(r["errors"]), r["errorsMore"]), (50, 29))


class Hostile(unittest.TestCase):
    def test_junk_never_throws_and_never_reaches_the_prototype(self):
        r = core(self, r"""
          const rand = G.rng("raffle-hostile");
          const bits = ["1", "2", "9", "0", "-", "–", " ", ",", ";", "\n", "\r", "to", "a", ".", "#", "😀", "\ud800", "\udc00",
                        "__proto__", "constructor", "<b>", "\u0000", "‮", "ñ", "Ç", "9999999", "99999999", "~", "\t", " "];
          const texts = [];
          for (let i = 0; i < 400; i++) { let s = ""; const n = 1 + Math.floor(rand() * 40); for (let k = 0; k < n; k++) s += bits[Math.floor(rand() * bits.length)]; texts.push(s); }
          const values = [null, undefined, 5, NaN, Infinity, {}, [], ["1-5"], { toString() { return "1-5"; } }, true, "1-5".repeat(400000)];
          const bad = [];
          let n = 0;
          const check = (a, b) => {
            const p = R.parse(a, b); n++;
            const t = (v) => typeof v === "string" ? v : (typeof v === "number" && isFinite(v) ? String(v) : "");
            for (const e of p.errors.concat(p.notes)) {
              const box = e.field === "out" ? t(b) : t(a);
              if (e.start >= 0 && (e.start > e.end || e.end > box.length)) bad.push(["place", a, e]);
            }
            if (!Array.isArray(p.ranges) || !Array.isArray(p.pool) || typeof p.ok !== "boolean" || !(p.count >= 0)) bad.push(["shape", a]);
            for (let i = 1; i < p.ranges.length; i++) if (p.ranges[i][0] <= p.ranges[i - 1][1] + 1) bad.push(["merge", a]);
          };
          for (const t of texts) { check(t, ""); check("1-50", t); }
          for (const v of values) { check(v, v); }
          // and the rest of the module on junk
          for (const v of values.concat(texts.slice(0, 50))) {
            R.normalizeSetup(v); R.deserialize(v); R.display(5, v); R.prizeAt(v, 0); R.prizeTotal(v); R.csvCell(v);
            R.drawing(v); R.drawing({ ranges: v, out: v, prizes: v, show: v, order: v });
          }
          out({ n, bad: bad.slice(0, 5), polluted: polluted() });""")
        self.assertGreater(r["n"], 800)
        self.assertEqual(r["bad"], [])
        self.assertEqual(r["polluted"], 0)


# ------------------------------------------------------------------------------------------------ the pool
class Pool(unittest.TestCase):
    def test_the_index_mapping_against_a_brute_force_set(self):
        r = core(self, r"""
          const rand = G.rng("raffle-pool");
          const bad = []; let cases = 0;
          for (let c = 0; c < 150; c++) {
            const pieces = [], outs = [];
            const n = 1 + Math.floor(rand() * 8);
            for (let k = 0; k < n; k++) { const a = Math.floor(rand() * 2000), b = a + Math.floor(rand() * 300); pieces.push(rand() < 0.2 ? `${b}-${a}` : (a === b || rand() < 0.15 ? String(a) : `${a} - ${b}`)); }
            const m = Math.floor(rand() * 4);
            for (let k = 0; k < m; k++) { const a = Math.floor(rand() * 2300), b = a + Math.floor(rand() * 60); outs.push(`${a}-${b}`); }
            const text = pieces.join(rand() < 0.5 ? ", " : "\n"), outText = outs.join("; ");
            // the brute-force answer
            const want = new Set();
            for (const p of pieces) { const [x, y] = p.split("-").map((s) => parseInt(s, 10)); const lo = Math.min(x, isNaN(y) ? x : y), hi = Math.max(x, isNaN(y) ? x : y); for (let v = lo; v <= hi; v++) want.add(v); }
            for (const p of outs) { const [x, y] = p.split("-").map((s) => parseInt(s, 10)); for (let v = x; v <= y; v++) want.delete(v); }
            const sorted = [...want].sort((a, b) => a - b);
            const d = R.drawing({ ranges: text, out: outText });
            cases++;
            if (!sorted.length) { if (d.check.ok) bad.push(["ok without numbers", text, outText]); continue; }
            if (!d.check.ok || d.check.count !== sorted.length) { bad.push(["count", text, outText, d.check.count, sorted.length]); continue; }
            for (let i = 0; i < sorted.length; i++) {
              if (R.numberAt(d, i) !== sorted[i]) { bad.push(["numberAt", text, i]); break; }
              if (R.indexOf(d, sorted[i]) !== i) { bad.push(["indexOf", text, sorted[i]]); break; }
            }
            for (let v = -2; v <= 2400; v++) if (!want.has(v) && R.indexOf(d, v) !== -1) { bad.push(["indexOf outside", text, v]); break; }
            if (R.numberAt(d, -1) !== -1 || R.numberAt(d, sorted.length) !== -1 || R.numberAt(d, 1.5) !== -1) bad.push(["numberAt outside", text]);
          }
          out({ cases, bad: bad.slice(0, 5) });""")
        self.assertEqual(r["cases"], 150)
        self.assertEqual(r["bad"], [])

    def test_every_draw_is_the_brute_force_lists_number(self):
        # the same random value → the same index of the numbers NOT drawn yet: the core's mapping (availAt past the
        # sorted drawn indexes) against a list that removes each drawn number
        r = core(self, r"""
          const bad = []; let draws = 0;
          for (const [text, outText, seed] of [["1-40, 100-130, 500", "5, 20-25", "a"], ["0-9", "", "b"], ["7", "", "c"],
                                               ["1-300", "2-299", "d"], ["10-20, 30-40, 50-60, 70-80", "15, 35, 55, 75", "e"]]) {
            const d = R.drawing({ ranges: text, out: outText });
            const left = expand(d.check.pool);
            const s1 = stream(seed), s2 = stream(seed);
            while (left.length) {
              const res = R.draw(d, s1, 1000);
              const i = G.unbiasedIndex(left.length, s2);
              draws++;
              if (!res.ok || res.entry.n !== left[i]) { bad.push([text, left.length, res.entry && res.entry.n, left[i]]); break; }
              left.splice(i, 1);
            }
          }
          out({ draws, bad });""")
        self.assertEqual(r["draws"], 65 + 10 + 1 + 2 + 40, "every number of the five pools")
        self.assertEqual(r["bad"], [])


class Fair(unittest.TestCase):
    def test_no_number_twice_until_the_pool_is_empty(self):
        r = core(self, r"""
          const res = [];
          for (const [text, outText] of [["1-150, 201-260, 300", "13, 40-45"], ["1-3000", "1000-1999"], ["5", ""], ["9999990-9999999", "9999995"]]) {
            const d = R.drawing({ ranges: text, out: outText, prizes: [{ name: "Candy", qty: 3 }] });
            const want = new Set(expand(d.check.pool));
            const seen = new Set(); let twice = 0, foreign = 0, steps = 0;
            const src = stream(text);
            for (;;) {
              const r = R.draw(d, src, steps);
              if (!r.ok) { res.push({ text, code: r.code, size: want.size, seen: seen.size, twice, foreign, left: R.status(d).left }); break; }
              steps++;
              if (seen.has(r.entry.n)) twice++;
              if (!want.has(r.entry.n)) foreign++;
              seen.add(r.entry.n);
            }
          }
          out(res);""")
        for x in r:
            with self.subTest(text=x["text"]):
                self.assertEqual(x["code"], "empty")
                self.assertEqual((x["twice"], x["foreign"], x["left"]), (0, 0, 0))
                self.assertEqual(x["seen"], x["size"], "every number, once")

    def test_uniform_on_a_stub_source(self):
        r = core(self, r"""
          // a whole cycle of a stub source: values 0 … 7·1000 − 1 (all under the biased tail) → each of the 7 numbers
          // exactly 1,000 times as the first draw
          const setup = { ranges: "1-3, 10-11, 20-21" };
          const first = {}; let k = 0;
          const cyc = () => k++;
          for (let i = 0; i < 7000; i++) { const d = R.drawing(setup); const n = R.draw(d, cyc, 0).entry.n; first[n] = (first[n] || 0) + 1; }
          // after three numbers are drawn: each of the 4 left exactly 1,000 times
          const base = R.drawing(setup); const s = stream("three"); for (let i = 0; i < 3; i++) R.draw(base, s, 0);
          const kept = JSON.stringify(R.serialize(base)), after = {}; k = 0;
          for (let i = 0; i < 4000; i++) { const d = R.deserialize(JSON.parse(kept)); const n = R.draw(d, cyc, 0).entry.n; after[n] = (after[n] || 0) + 1; }
          const drawnFirst = base.draws.map((e) => e.n);
          // a seeded stream over 50 numbers, 50,000 first draws: the chi-square statistic (49 degrees of freedom)
          const big = { ranges: "1-20, 101-115, 1001-1015" }, counts = {}; const ss = stream("chi");
          for (let i = 0; i < 50000; i++) { const d = R.drawing(big); const n = R.draw(d, ss, 0).entry.n; counts[n] = (counts[n] || 0) + 1; }
          const exp = 1000; let chi = 0; for (const n of expand(R.drawing(big).check.pool)) chi += ((counts[n] || 0) - exp) ** 2 / exp;
          // the biased tail (for 7 numbers: 4294967292 … 4294967295) and junk are thrown away
          const tail = [4294967295, 4294967292, null, NaN, 1.5, -1, 4294967296, 5];
          const d2 = R.drawing(setup); const t = R.draw(d2, () => tail.shift(), 0);
          // a source that gives nothing usable: an Error, and the drawing as it was
          const d3 = R.drawing(setup); R.draw(d3, stream("x"), 0); const before = JSON.stringify(R.serialize(d3)); let threw = "";
          try { R.draw(d3, () => null, 0); } catch (e) { threw = e.message; }
          out({ first, after, drawnFirst, chi, counted: Object.keys(counts).length, tail: t.entry.n, tailLeft: tail.length,
                threw, same: JSON.stringify(R.serialize(d3)) === before, takenSame: d3.taken.length === 1 });""")
        self.assertEqual(r["first"], {str(n): 1000 for n in (1, 2, 3, 10, 11, 20, 21)})
        self.assertEqual(sorted(int(n) for n in r["after"]), sorted({1, 2, 3, 10, 11, 20, 21} - set(r["drawnFirst"])))
        self.assertEqual(set(r["after"].values()), {1000})
        self.assertEqual(r["counted"], 50)
        self.assertLess(r["chi"], 100, "49 degrees of freedom: about 49 ± 10")
        self.assertEqual((r["tail"], r["tailLeft"]), (20, 0), "the value 5 after the tail and the junk: index 5 → 20")
        self.assertIn("no usable number", r["threw"])
        self.assertTrue(r["same"] and r["takenSame"], "a failed draw changes nothing")

    def test_uniform_with_the_real_crypto_source(self):
        # the browser's own source (crypto.getRandomValues through GVGames.uint32From, as games-ui.js wires it):
        # 40,000 draws of the next number from the 40 left after 8 were drawn (left-outs among the ranges), and each
        # place of a whole 5-number drawing. Random, so the bound is far out (p ≈ 1e-9: a fair source never fails it in
        # practice) — but a number never drawn, or drawn half as often, adds 1,000 or more on its own and fails it
        r = core(self, r"""
          const { webcrypto } = await import("node:crypto");
          const src = G.uint32From(webcrypto);
          const base = R.drawing({ ranges: "1-20, 101-115, 1001-1018", out: "5, 102-104, 1009" });
          const pre = stream("pre"); for (let i = 0; i < 8; i++) R.draw(base, pre, 0);
          const kept = JSON.stringify(R.serialize(base));
          const left = []; for (let i = 0; i < base.pool.size; i++) { const n = R.numberAt(base, i); if (!base.draws.some((e) => e.n === n)) left.push(n); }
          const counts = {};
          for (let i = 0; i < 40000; i++) { const d = R.deserialize(JSON.parse(kept)); const n = R.draw(d, src, 0).entry.n; counts[n] = (counts[n] || 0) + 1; }
          let chi = 0; for (const n of left) chi += ((counts[n] || 0) - 40000 / left.length) ** 2 / (40000 / left.length);
          const places = Array.from({ length: 5 }, () => ({}));
          for (let i = 0; i < 20000; i++) { const d = R.drawing({ ranges: "3-5, 8, 13" }); for (let p = 0; p < 5; p++) { const n = R.draw(d, src, 0).entry.n; places[p][n] = (places[p][n] || 0) + 1; } }
          const chiPlaces = places.map((c) => [3, 4, 5, 8, 13].reduce((x, n) => x + ((c[n] || 0) - 4000) ** 2 / 4000, 0));
          out({ left: left.length, foreign: Object.keys(counts).filter((n) => !left.includes(+n)), chi, chiPlaces });""")
        self.assertEqual(r["left"], 40)
        self.assertEqual(r["foreign"], [], "only the numbers left")
        self.assertLess(r["chi"], 120, "39 degrees of freedom: about 39 ± 9; p ≈ 1e-9 at 120")
        for x in r["chiPlaces"]:
            self.assertLess(x, 46, "4 degrees of freedom: p ≈ 1e-9 at 46")


# ------------------------------------------------------------------------------------------------ the steps
class Steps(unittest.TestCase):
    def test_draw_claimed_not_here_undo(self):
        r = core(self, r"""
          const log = [];
          const d = R.drawing({ ranges: "1-40", prizes: [{ name: "Big Book", qty: 1 }, { name: "Candy", qty: 2 }], order: "bottom" });
          const snap = (what) => { const st = R.status(d); log.push({ what, rows: plain(R.rows(d)).map((x) => [x.n, x.s, x.slot, x.prize ? x.prize.name + " " + x.prize.nth + "/" + x.prize.of : (x.extra ? "extra" : "")]),
                                   drawn: st.drawn, left: st.left, given: st.given, absent: st.absent, allGiven: st.allGiven, pending: st.pending,
                                   next: st.next ? st.next.name : null, extra: st.extra, x: d.draws.map((e) => e.x).join("|") }); };
          const s = stream("steps");
          snap("start");
          log.push({ claimNothing: R.claim(d), undoNothing: R.undo(d).ok, notHereNothing: R.notHere(d, s, 0).code });
          R.draw(d, s, 1); snap("draw");
          R.notHere(d, s, 2); snap("not here");
          R.claim(d); snap("claimed");
          R.draw(d, s, 3); snap("draw");
          R.draw(d, s, 4); snap("draw closes the waiting one");
          R.claim(d); snap("claimed: all given");
          R.draw(d, s, 5); snap("extra");
          R.notHere(d, s, 6); snap("extra not here");
          for (let i = 0; i < 9; i++) { R.undo(d); snap("undo " + (i + 1)); }
          out(log);""")
        start, nothing, draw1, absent, claimed, draw2, draw3, all_given, extra, extra_absent = r[:10]
        undos = r[10:]
        self.assertEqual((start["drawn"], start["left"], start["next"], start["pending"]), (0, 40, "Candy", -1),
                         "bottom to top: the grand prize (first in the list) last")
        self.assertEqual(nothing, {"claimNothing": False, "undoNothing": False, "notHereNothing": "none"})
        self.assertEqual(draw1["rows"][0][1:], ["p", 0, "Candy 1/2"])
        self.assertEqual((draw1["pending"], draw1["left"]), (0, 39))
        # not here: the number out for good, a new number for the SAME prize
        self.assertEqual([x[1:] for x in absent["rows"]], [["a", 0, "Candy 1/2"], ["p", 0, "Candy 1/2"]])
        self.assertEqual((absent["absent"], absent["left"], absent["x"]), (1, 38, "|a"))
        self.assertEqual(claimed["rows"][1][1], "c")
        self.assertEqual((claimed["given"], claimed["next"]), (1, "Candy"))
        self.assertEqual(draw2["rows"][2][1:], ["p", 1, "Candy 2/2"])
        # Draw while one waits: that one is claimed, and the draw remembers it closed it (x = "c")
        self.assertEqual([x[1] for x in draw3["rows"]], ["a", "c", "c", "p"])
        self.assertEqual(draw3["rows"][3][3], "Big Book 1/1")
        self.assertEqual(draw3["x"], "|a||c")
        self.assertFalse(draw3["allGiven"])
        self.assertTrue(all_given["allGiven"])
        self.assertEqual((all_given["given"], all_given["next"], all_given["extra"]), (3, None, True))
        self.assertEqual(extra["rows"][4][3], "extra")
        self.assertEqual([x[1] for x in extra_absent["rows"]], ["a", "c", "c", "c", "a", "p"])
        self.assertTrue(all(x[3] == "extra" for x in extra_absent["rows"][4:]))
        # Undo, step by step, each back to the step before, to the very start: the extra "not here" draw goes and the
        # extra waits again; the extra goes; Claimed undone; the draw that closed one goes and that one waits again …
        seq = undos
        self.assertEqual(seq[0]["rows"], extra["rows"])
        self.assertEqual(seq[1]["rows"], all_given["rows"])
        self.assertEqual(seq[2]["rows"], draw3["rows"], "Claimed undone: waiting again")
        self.assertEqual(seq[3]["rows"], draw2["rows"], "the draw that closed one undone: that one waits again")
        self.assertEqual(seq[4]["rows"], claimed["rows"])
        self.assertEqual(seq[5]["rows"], absent["rows"])
        self.assertEqual(seq[6]["rows"], draw1["rows"])
        self.assertEqual(seq[7]["rows"], start["rows"])
        self.assertEqual((seq[7]["left"], seq[8]["left"]), (40, 40), "a ninth Undo: nothing left to undo")

    def test_undo_restores_the_exact_state_before_each_step(self):
        # seeded random sessions: before each step that changed something, the whole drawing (its kept form and its
        # drawn indexes) is put on a stack; each Undo must give back the top of the stack exactly — down to the start
        r = core(self, r"""
          const snap = (d) => JSON.stringify({ s: R.serialize(d), taken: d.taken });
          const bad = []; let undos = 0, steps = 0;
          for (let c = 0; c < 40; c++) {
            const act = G.rng("undo" + c), s = stream("undo-src" + c);
            const d = R.drawing({ ranges: c % 2 ? "1-12" : "1-40, 100-110", out: c % 3 ? "" : "5, 20-22",
                                  prizes: [{ name: "Candy", qty: 2 }, { name: "Big Book", qty: 1 }], order: c % 2 ? "bottom" : "top" });
            const stack = [];
            for (let i = 0; i < 70; i++) {
              const before = snap(d), x = act();
              steps++;
              if (x < 0.75) {
                let changed;
                if (x < 0.35) changed = R.draw(d, s, 1000 + i).ok;
                else if (x < 0.5) changed = R.claim(d);
                else { const res = R.notHere(d, s, 1000 + i); changed = res.ok || !!res.closed; }
                if (changed) stack.push(before);
                else if (snap(d) !== before) bad.push([c, i, "a refused step changed the drawing"]);
              } else {
                const res = R.undo(d);
                if (res.ok !== stack.length > 0) bad.push([c, i, "undo ok", res.ok, stack.length]);
                if (res.ok) { undos++; if (snap(d) !== stack.pop()) bad.push([c, i, "not the state before"]); }
              }
            }
            while (R.undo(d).ok) { undos++; if (snap(d) !== stack.pop()) { bad.push([c, "unwind"]); break; } }
            if (stack.length || d.draws.length || d.taken.length) bad.push([c, "not back at the start", stack.length]);
          }
          out({ steps, undos, bad: bad.slice(0, 5) });""")
        self.assertEqual(r["steps"], 40 * 70)
        self.assertGreater(r["undos"], 500)
        self.assertEqual(r["bad"], [])

    def test_order_top_extras_no_prizes_and_a_setup_with_mistakes(self):
        r = core(self, r"""
          const s = stream("order");
          const top = R.drawing({ ranges: "1-50", prizes: [{ name: "Big Book", qty: 1 }, { name: "Candy", qty: 2 }, { name: "", qty: 1 }], order: "top" });
          const names = []; for (let i = 0; i < 6; i++) { R.draw(top, s, i); R.claim(top); }
          const stTop = R.status(top);
          const rows = plain(R.rows(top)).map((x) => x.prize ? R.prizeLabel(x, { prizeN: "Prize {n}", prizeOf: "{name} ({n} of {total})", extra: "Extra" }) : R.prizeLabel(x, { extra: "Extra" }));
          const none = R.drawing({ ranges: "1-5" }); R.draw(none, s, 0);
          const st = R.status(none);
          const bad = R.drawing({ ranges: "1-5, 7-", prizes: [{ name: "x", qty: 1 }] });
          const empty = R.drawing({ ranges: "1-2" }); R.draw(empty, s, 0); R.draw(empty, s, 0); const e = R.draw(empty, s, 0);
          const nh = R.notHere(empty, s, 0); const stE = R.status(empty); const u = R.undo(empty);
          out({ rows, given: [stTop.given, stTop.prizes, stTop.allGiven, stTop.drawn], none: [st.prizes, st.allGiven, st.extra, st.next, plain(R.rows(none))[0].extra], bad: R.draw(bad, s, 0),
                total: R.prizeTotal(top.setup), at: [plain(R.prizeAt(top.setup, 0)), plain(R.prizeAt(top.setup, 3)), R.prizeAt(top.setup, 4), R.prizeAt(top.setup, -1), R.prizeAt(top.setup, 1.5)],
                empty: [e.code, nh.code, nh.closed, stE.absent, stE.left, u.undid, R.status(empty).pending] });""")
        self.assertEqual(r["rows"], ["Big Book", "Candy (1 of 2)", "Candy (2 of 2)", "Prize 3", "Extra", "Extra"])
        # two extras claimed: still 4 of 4 prizes given (the page's "4 of 4 prizes given" — never "6 of 4")
        self.assertEqual(r["given"], [4, 4, True, 6])
        self.assertEqual(r["none"], [0, False, False, None, False], "without prizes: numbers only, never an extra")
        self.assertEqual(r["bad"], {"ok": False, "code": "setup"})
        self.assertEqual(r["total"], 4)
        self.assertEqual(r["at"][0], {"index": 0, "name": "Big Book", "nth": 1, "of": 1})
        self.assertEqual(r["at"][1], {"index": 2, "name": "", "nth": 1, "of": 1})
        self.assertEqual(r["at"][2:], [None, None, None])
        # every number drawn: Draw says "empty"; Not here closes the waiting one all the same, and Undo opens it again
        self.assertEqual(r["empty"], ["empty", "empty", True, 1, 0, "status", 1])

    def test_the_setup_is_made_safe(self):
        r = core(self, r"""
          const s = R.normalizeSetup({ ranges: "1-5\u0000\u0007x", out: 7, show: { mode: "pad", digits: 99, prefix: "ABCDEFGHIJK" },
            prizes: [{ name: "a".repeat(80), qty: 5000 }, { name: "\u0001b", qty: -3 }, "junk", null, { qty: "2" }].concat(Array(60).fill({ name: "x", qty: 1 })),
            order: "sideways", extra: "dropped" });
          out({ s: plain(s), d: plain(R.normalizeSetup(null)), p: plain(R.normalizeSetup({ show: { mode: "prefix", prefix: "" } }).show) });""")
        s = r["s"]
        self.assertEqual(s["ranges"], "1-5  x", "control characters: a space each (the box's places kept)")
        self.assertEqual(s["out"], "7")
        self.assertEqual(s["show"], {"mode": "pad", "digits": 7, "prefix": "ABCDEFGH"})
        self.assertEqual(len(s["prizes"]), 50)
        self.assertEqual(s["prizes"][0], {"name": "a" * 60, "qty": 999})
        self.assertEqual(s["prizes"][1], {"name": " b", "qty": 1})
        self.assertEqual(s["prizes"][2], {"name": "", "qty": 2})
        self.assertEqual(s["order"], "top")
        self.assertNotIn("extra", s)
        self.assertEqual(r["d"], {"ranges": "", "out": "", "show": {"mode": "plain", "digits": 3, "prefix": "A-"}, "prizes": [], "order": "top"})
        self.assertEqual(r["p"]["prefix"], "", "an emptied prefix stays empty")


# ------------------------------------------------------------------------------------------------ keeping it
class Keep(unittest.TestCase):
    def test_a_round_trip_at_every_step(self):
        r = core(self, r"""
          const bad = []; let steps = 0;
          for (const seed of ["k1", "k2", "k3", "k4"]) {
            const act = G.rng(seed), s = stream(seed + "draws");
            const d = R.drawing({ ranges: "1-60, 100-120", out: "7, 50-55", show: { mode: "prefix", prefix: "B-" },
                                  prizes: [{ name: "Libro de La Viña", qty: 2 }, { name: "Ñandú «dulces»", qty: 3 }], order: seed === "k2" ? "bottom" : "top" });
            for (let i = 0; i < 120; i++) {
              const x = act();
              if (x < 0.45) R.draw(d, s, 1700000000000 + i * 1000);
              else if (x < 0.65) R.claim(d);
              else if (x < 0.85) R.notHere(d, s, 1700000000000 + i * 1000);
              else R.undo(d);
              steps++;
              const again = R.deserialize(JSON.parse(JSON.stringify(R.serialize(d))));
              if (!again) { bad.push([seed, i, "refused"]); break; }
              if (JSON.stringify(plain(R.rows(again))) !== JSON.stringify(plain(R.rows(d)))) bad.push([seed, i, "rows"]);
              if (JSON.stringify(plain(R.status(again))) !== JSON.stringify(plain(R.status(d)))) bad.push([seed, i, "status"]);
              if (JSON.stringify(again.taken) !== JSON.stringify(d.taken)) bad.push([seed, i, "taken"]);
            }
            // the same next draws from the same random values
            const a = R.deserialize(JSON.parse(JSON.stringify(R.serialize(d)))), b = R.deserialize(JSON.parse(JSON.stringify(R.serialize(d))));
            const sa = stream("next"), sb = stream("next");
            for (let i = 0; i < 5; i++) { const ra = R.draw(a, sa, 0), rb = R.draw(b, sb, 0); if (ra.ok !== rb.ok || (ra.ok && ra.entry.n !== rb.entry.n)) bad.push([seed, "next", i]); }
          }
          out({ steps, bad: bad.slice(0, 5) });""")
        self.assertEqual(r["steps"], 480)
        self.assertEqual(r["bad"], [])

    def test_a_corrupt_state_is_refused(self):
        r = core(self, r"""
          const setup = { ranges: "1-10", prizes: [{ name: "Candy", qty: 2 }] };
          const good = () => ({ v: 1, setup: plain(setup), draws: [[3, "a", 10, ""], [5, "c", 20, "a"], [7, "p", 30, "c"]] });
          const cases = {
            nothing: null, number: 5, text: "x", list: [], noVersion: { setup }, oldVersion: Object.assign(good(), { v: 0 }),
            newVersion: Object.assign(good(), { v: 2 }), drawsText: Object.assign(good(), { draws: "x" }),
            notInPool: Object.assign(good(), { draws: [[11, "c", 0, ""]] }), leftOut: { v: 1, setup: { ranges: "1-10", out: "3" }, draws: [[3, "c", 0, ""]] },
            twice: Object.assign(good(), { draws: [[3, "c", 0, ""], [3, "c", 0, ""]] }), badStatus: Object.assign(good(), { draws: [[3, "z", 0, ""]] }),
            waitingNotLast: Object.assign(good(), { draws: [[3, "p", 0, ""], [4, "c", 0, ""]] }), negativeTime: Object.assign(good(), { draws: [[3, "c", -1, ""]] }),
            fractionTime: Object.assign(good(), { draws: [[3, "c", 1.5, ""]] }), textTime: Object.assign(good(), { draws: [[3, "c", "5", ""]] }),
            badX: Object.assign(good(), { draws: [[3, "c", 0, "q"]] }), firstX: Object.assign(good(), { draws: [[3, "c", 0, "c"]] }),
            xMismatch: Object.assign(good(), { draws: [[3, "a", 0, ""], [4, "p", 0, "c"]] }), short: Object.assign(good(), { draws: [[3, "c", 0]] }),
            notList: Object.assign(good(), { draws: [{ n: 3 }] }), textNumber: Object.assign(good(), { draws: [["3", "c", 0, ""]] }),
            fractionNumber: Object.assign(good(), { draws: [[3.5, "c", 0, ""]] }),
            // (the robustness review, round 40: a time no Date can hold — the history and the CSV would show nonsense)
            pastDates: Object.assign(good(), { draws: [[3, "c", 8640000000000001, ""]] }), hugeTime: Object.assign(good(), { draws: [[3, "c", 1e300, ""]] }),
            unsafeTime: Object.assign(good(), { draws: [[3, "c", 2 ** 53, ""]] }),
            tooMany: { v: 1, setup: { ranges: "1-2" }, draws: [[1, "c", 0, ""], [2, "c", 0, ""], [1, "c", 0, ""]] },
            setupMistake: { v: 1, setup: { ranges: "1-10, 5-" }, draws: [[3, "c", 0, ""]] },
            proto: JSON.parse('{"v": 1, "setup": {"ranges": "1-10"}, "draws": [[3, "c", 0, ""]], "__proto__": {"polluted": 1}}'),
          };
          const res = {};
          for (const [k, v] of Object.entries(cases)) { let r; try { r = R.deserialize(v); } catch (e) { r = "threw " + e.message; } res[k] = r === null ? null : (typeof r === "string" ? r : "accepted"); }
          const ok = R.deserialize(good());
          const kept = R.deserialize({ v: 1, setup: { ranges: "1-10, 5-", prizes: [{ name: "x", qty: 1 }] } });
          // the last moment a Date can hold is kept; a draw given a moment past it (or none) keeps 0
          const last = R.deserialize(Object.assign(good(), { draws: [[3, "c", 8640000000000000, ""]] }));
          const late = R.drawing(setup), s = stream("late");
          const times = [1e300, 8640000000000001, -5, NaN, 1.5, "7", 1700000000000].map((t) => R.draw(late, s, t).entry.t);
          out({ res, ok: ok && plain(R.rows(ok)).map((x) => [x.n, x.s]), okPending: ok && R.status(ok).pending,
                kept: kept && [kept.setup.ranges, kept.check.ok, kept.draws.length], proto: res.proto, polluted: polluted(),
                last: last && last.draws[0].t, times });""")
        accepted = {"proto"}
        for k, v in r["res"].items():
            with self.subTest(case=k):
                self.assertEqual(v, "accepted" if k in accepted else None)
        self.assertEqual(r["ok"], [[3, "a"], [5, "c"], [7, "p"]])
        self.assertEqual(r["okPending"], 2)
        self.assertEqual(r["kept"], ["1-10, 5-", False, 0], "a setup with a mistake and no draws: kept, to fix")
        self.assertEqual(r["polluted"], 0)
        self.assertEqual(r["last"], 8640000000000000)
        self.assertEqual(r["times"], [0, 0, 0, 0, 0, 0, 1700000000000])

    def test_a_mangled_state_never_throws_and_an_accepted_one_is_sound(self):
        # seeded random mangling of real kept drawings (a value swapped for junk, a draw dropped, doubled or moved, the
        # setup's boxes changed): deserialize never throws, and what it accepts is a sound drawing — its numbers
        # distinct and in the pool, only the last one waiting, each "x" the status of the draw before, every moment one
        # a Date can hold — that draws the rest of its pool once each and undoes back to the start
        r = core(self, r"""
          const JUNK = [null, 0, -1, 1.5, NaN, 1e300, 2 ** 53, "", "x", "c", "p", "a", [], {}, [1], true, "3"];
          const bad = []; let tried = 0, accepted = 0;
          for (let c = 0; c < 400; c++) {
            const rand = G.rng("mangle" + c), pick = (n) => Math.floor(rand() * n);
            const d = R.drawing({ ranges: "1-30, 40-45", out: "7", prizes: [{ name: "Candy", qty: 2 }, { name: "Book", qty: 1 }] });
            const s = stream("mangle-src" + c);
            for (let i = pick(20); i > 0; i--) { const x = rand(); if (x < 0.5) R.draw(d, s, i); else if (x < 0.7) R.claim(d); else if (x < 0.9) R.notHere(d, s, i); else R.undo(d); }
            const v = plain(R.serialize(d));
            for (let k = 1 + pick(2); k > 0; k--) {
              const t = pick(9), n = v.draws.length;
              if (t === 0) v.v = JUNK[pick(JUNK.length)];
              else if (t === 1 && n) v.draws[pick(n)][pick(4)] = JUNK[pick(JUNK.length)];
              else if (t === 2 && n) v.draws.splice(pick(n), 1);
              else if (t === 3 && n) v.draws.push(v.draws[pick(n)].slice());
              else if (t === 4 && n > 1) { const i = pick(n), j = pick(n); [v.draws[i], v.draws[j]] = [v.draws[j], v.draws[i]]; }
              else if (t === 5) v.setup.ranges = ["1-5", "1-1000", "5-", "", "2-30"][pick(5)];
              else if (t === 6) v.setup.out = ["3", "1-1000", "", "x"][pick(4)];
              else if (t === 7 && n) v.draws[pick(n)][1] = ["p", "c", "a", "z"][pick(4)];
              else if (n) v.draws[pick(n)][3] = ["", "c", "a"][pick(3)];
            }
            tried++;
            let got;
            try { got = R.deserialize(v); } catch (e) { bad.push([c, "threw", String(e)]); continue; }
            if (!got) continue;
            accepted++;
            const pool = new Set(); if (got.check.ok) for (const [a, b] of got.check.pool) for (let x = a; x <= b; x++) pool.add(x);
            const ns = got.draws.map((e) => e.n);
            if (new Set(ns).size !== ns.length || !ns.every((n) => pool.has(n))) bad.push([c, "numbers", ns]);
            if (!got.draws.every((e, k) => (e.s !== "p" || k === got.draws.length - 1) && ["p", "c", "a"].includes(e.s) &&
                                           Number.isInteger(e.t) && e.t >= 0 && e.t <= 8640000000000000 &&
                                           (e.x === "" || (k > 0 && got.draws[k - 1].s === e.x)))) bad.push([c, "draws", v.draws]);
            try {
              const s2 = stream("rest" + c);
              while (R.draw(got, s2, 0).ok) { /* the rest of the pool */ }
              const all = got.draws.map((e) => e.n);
              if (new Set(all).size !== all.length || all.length !== got.pool.size) bad.push([c, "the rest"]);
              while (R.undo(got).ok) { /* back to the start */ }
              if (got.draws.length || got.taken.length) bad.push([c, "undo all"]);
            } catch (e) { bad.push([c, "threw later", String(e)]); }
          }
          out({ tried, accepted, bad: bad.slice(0, 5) });""")
        self.assertEqual(r["tried"], 400)
        self.assertGreater(r["accepted"], 50, "some mangling keeps a sound drawing (a draw dropped, say)")
        self.assertLess(r["accepted"], 350)
        self.assertEqual(r["bad"], [])


# ------------------------------------------------------------------------------------------------ the results
class Results(unittest.TestCase):
    WORDS = {"head": "Raffle number picker · November 30, 2026", "n": "#", "number": "Number", "prize": "Prize",
             "status": "Status", "time": "Time", "claimed": "Claimed", "absent": "Not here", "pending": "Waiting",
             "extra": "Extra draw", "none": "", "prizeN": "Prize {n}", "prizeOf": "{name} ({n} of {total})"}

    def test_the_text_and_the_csv(self):
        r = core(self, r"""
          const names = ["=SUM(A1:A9)", "+1 book", "-x", "@cmd", "\tTab", "Libro de La Viña — Ñandú, «ok»", 'Say "hi", ok'];
          const d = R.drawing({ ranges: "1-30", show: { mode: "prefix", prefix: "=" }, prizes: names.map((name) => ({ name, qty: 1 })) });
          const s = stream("csv");
          R.draw(d, s, 100); R.notHere(d, s, 200);
          for (let i = 0; i < 7; i++) R.draw(d, s, 300 + i);
          R.claim(d);
          const opts = { words: input, time: (t) => "T" + t };
          out({ text: R.text(d, opts), csv: R.csv(d, opts), rows: plain(R.rows(d)).map((x) => [x.n, x.s]),
                cells: ["=1", "+1", "-1", "@1", "\t1", "\r1", "a,b", 'a"b', "a\nb", " lead", "Ñandú", "plain", "", 5, null].map(R.csvCell),
                bare: R.csv(R.drawing({ ranges: "1-3" }), {}), throwing: R.text(d, { words: input, time: () => { throw new Error("x"); } }).split("\n")[1] });""",
                 data=self.WORDS)
        lines = r["text"].split("\n")
        self.assertEqual(lines[0], self.WORDS["head"])
        self.assertEqual(len(lines), 1 + 9)
        rows = r["rows"]
        self.assertEqual(lines[1], f"1. ={rows[0][0]} · =SUM(A1:A9) · Not here · T100")
        self.assertEqual(lines[2], f"2. ={rows[1][0]} · =SUM(A1:A9) · Claimed · T200")
        self.assertEqual(lines[9], f"9. ={rows[8][0]} · Extra draw · Claimed · T306")
        self.assertEqual(r["throwing"], f"1. ={rows[0][0]} · =SUM(A1:A9) · Not here", "a time that fails is left out")
        raw = r["csv"]
        self.assertTrue(raw.startswith("﻿"))
        self.assertEqual(raw.encode("utf-8")[:3], b"\xef\xbb\xbf", "UTF-8 with a BOM: Excel shows Ñ and accents")
        self.assertTrue(raw.endswith("\r\n"))
        self.assertNotIn("\n", raw.replace("\r\n", ""), "every line ends in CRLF")
        table = list(csv.reader(io.StringIO(raw[1:], newline="")))
        self.assertEqual(table[0], ["#", "Number", "Prize", "Status", "Time"])
        self.assertEqual(len(table), 10)
        prizes = [row[2] for row in table[1:]]
        self.assertEqual(prizes, ["'=SUM(A1:A9)", "'=SUM(A1:A9)", "'+1 book", "'-x", "'@cmd", "Tab", "Libro de La Viña — Ñandú, «ok»",
                                  'Say "hi", ok', "Extra draw"])
        for row in table[1:]:
            with self.subTest(row=row):
                self.assertRegex(row[1], r"^'=\d+$", "a number shown with an = prefix is no formula either")
                self.assertNotRegex(row[2], r"^[=+\-@\t\r]")
        self.assertEqual([row[3] for row in table[1:3]], ["Not here", "Claimed"])
        self.assertEqual(table[1][4], "T100")
        self.assertEqual(r["cells"], ["'=1", "'+1", "'-1", "'@1", "'\t1", "\"'\r1\"", '"a,b"', '"a""b"', '"a\nb"', '" lead"', "Ñandú",
                                      "plain", "", "5", ""])
        self.assertEqual(r["bare"], "﻿#,Number,Prize,Status,Time\r\n")


class Display(unittest.TestCase):
    def test_how_a_number_looks(self):
        r = core(self, r"""
          const cases = [[7, { mode: "plain" }], [7, { mode: "pad", digits: 3 }], [1234, { mode: "pad", digits: 3 }], [42, { mode: "pad", digits: 7 }],
                         [42, { mode: "pad", digits: 1 }], [42, { mode: "pad", digits: 12 }], [42, { mode: "prefix", prefix: "A-" }],
                         [42, { mode: "prefix", prefix: "ABCDEFGHIJ" }], [42, { mode: "nope" }], [0, { mode: "pad", digits: 4 }], [5, null]];
          out(cases.map(([n, s]) => R.display(n, s)));""")
        self.assertEqual(r, ["7", "007", "1234", "0000042", "42", "0000042", "A-42", "ABCDEFGH42", "42", "0000", "5"])


class Speed(unittest.TestCase):
    def test_a_100000_number_pool(self):
        r = core(self, r"""
          const t0 = performance.now();
          const d = R.drawing({ ranges: "1-40000, 50001-90000, 100001-120500", out: "100-599", prizes: [{ name: "Candy", qty: 500 }] });
          const t1 = performance.now();
          const s = stream("speed"), seen = new Set();
          for (let i = 0; i < 1000; i++) { const r = R.draw(d, s, i); seen.add(r.entry.n); if (i % 3 === 0) R.notHere(d, s, i); }
          const t2 = performance.now();
          const kept = JSON.stringify(R.serialize(d));
          const again = R.deserialize(JSON.parse(kept));
          const t3 = performance.now();
          R.status(d); R.rows(d, d.draws.length - 200, d.draws.length); R.csv(d, {}); R.text(d, {});
          const t4 = performance.now();
          const pieces = Array.from({ length: 1400 }, (_, i) => `${i * 20 + 1}-${i * 20 + 10}`).join(", ");
          const p = R.parse(pieces, "5, 15, 25"); const t5 = performance.now();
          out({ count: d.check.count, size: d.pool.size, drawn: d.draws.length, distinct: new Set(d.draws.map((e) => e.n)).size,
                left: R.status(d).left, again: again && again.draws.length, bytes: kept.length, pieces: p.count, chars: pieces.length,
                ms: { setup: t1 - t0, draws: t2 - t1, keep: t3 - t2, results: t4 - t3, parse: t5 - t4 } });""")
        self.assertEqual((r["count"], r["size"]), (100000, 100000))
        self.assertEqual(r["drawn"], 1334)
        self.assertEqual(r["distinct"], 1334)
        self.assertEqual(r["left"], 100000 - 1334)
        self.assertEqual(r["again"], 1334)
        self.assertLess(r["chars"], 20000)
        self.assertEqual(r["pieces"], 13998, "1,400 pieces of 10, two of the three left-out numbers on them")
        ms = r["ms"]
        # (budgets far over what a PC takes — a few ms — so a busy machine never fails them; a drawing that built
        # arrays per draw would take seconds)
        self.assertLess(ms["setup"], 500, ms)
        self.assertLess(ms["draws"], 1500, ms)
        self.assertLess(ms["keep"], 800, ms)
        self.assertLess(ms["results"], 1000, ms)
        self.assertLess(ms["parse"], 1500, ms)
        self.assertLess(r["bytes"], 60000, "a thousand draws keep small")


# ------------------------------------------------------------------------------------------------ the build
BUILD_JS = r"""
process.env.ONLY = input.only;
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r40-raffle-"));
try {
  const elev = new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js" });
  const pages = await elev.toJSON();
  const site = (await imp("src/_data/site.js")).default();
  const want = new Set(input.urls);
  out({ pages: Object.fromEntries(pages.filter((p) => want.has(p.url)).map((p) => [p.url, p.content])),
        site: { url: site.url, title: site.title, title_es: site.title_es || "" } });
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""
URLS = [*RAFFLE.values(), *HUB.values(), *INDEX.values(), "/sitemap.xml"]
_BUILT: dict = {}


def built(case: unittest.TestCase) -> dict:
    """The raffle pages, the hub, the search indexes and the sitemap (once for the module); Bingo's squares from the
    fixture pool (never the committee's file)."""
    if not _BUILT:
        r = run_js(case, BUILD_JS, data={"urls": URLS, "only": "games,search-index,sitemap"}, timeout=600,
                   env={"MONTHLY_NOW": DAY, "BINGO_CSV": str(BINGO_POOL), "BINGO_WEEKLY": "", "STRICT_BUILD": "", "ONLY": ""})
        from bs4 import BeautifulSoup
        missing = [u for u in URLS if u not in r["pages"]]
        case.assertEqual(missing, [], "pages the build did not write")
        r["soup"] = {u: BeautifulSoup(r["pages"][u], "lxml") for u in URLS if u.endswith("/")}
        _BUILT.update(r)
    return _BUILT


class Built(unittest.TestCase):
    def setUp(self):
        self.b = built(self)
        self.s = i18n()

    def test_the_head_the_breadcrumb_and_the_menu(self):
        site = self.b["site"]
        base = site["url"].rstrip("/")
        for L, url in RAFFLE.items():
            soup = self.b["soup"][url]
            with self.subTest(lang=L):
                self.assertEqual(soup.html.get("lang"), L)
                site_title = (site["title_es"] or site["title"]) if L == "es" else site["title"]
                self.assertEqual(soup.title.string, f"{self.s['headtitle.raffle.title'][L]} · {site_title} — NETA 65")
                self.assertEqual(soup.select_one('meta[name="description"]')["content"], self.s["raffle.meta_desc"][L])
                self.assertEqual(soup.select_one('link[rel="canonical"]')["href"], base + url)
                alt = {a["hreflang"]: a["href"] for a in soup.select('link[rel="alternate"][hreflang]')}
                self.assertEqual(alt, {"en": base + RAFFLE["en"], "es": base + RAFFLE["es"], "x-default": base + RAFFLE["en"]})
                graph = json.loads(soup.select("script[type='application/ld+json']")[-1].string)["@graph"]
                crumbs = next(n for n in graph if n["@type"] == "BreadcrumbList")
                self.assertEqual([(i["position"], i["name"], i.get("item")) for i in crumbs["itemListElement"]],
                                 [(1, self.s["nav.home"][L], base + ("/es/" if L == "es" else "/")),
                                  (2, self.s["nav.games"][L], base + HUB[L]), (3, self.s["raffle.title"][L], None)])
                # (the menu's; the page's own tab, in the games' bar, is tests/test_r43_games.py Bars)
                self.assertEqual({a["href"] for a in soup.select('a[aria-current="true"]:not(.cm-subnav-link)')}, {HUB[L]})
                self.assertEqual(soup.select_one(".gv-hero-eyebrow").get_text(" ", strip=True).replace("\u00a0", " "), self.s["raffle.eyebrow"][L])
                self.assertEqual(soup.select_one("h1").get_text(" ", strip=True), self.s["raffle.title"][L])

    def test_the_scripts_the_stylesheet_and_the_words(self):
        for L, url in RAFFLE.items():
            soup = self.b["soup"][url]
            with self.subTest(lang=L):
                names = [re.sub(r"\?.*$", "", s["src"]).rsplit("/", 1)[-1] for s in soup.select("script[src]")]
                order = [names.index(n) for n in ("app.js", "games-core.js", "games-ui.js", "raffle-core.js", "raffle.js", "alpine.min.js")]
                self.assertEqual(order, sorted(order))
                sheets = [re.sub(r"\?.*$", "", l["href"]) for l in soup.select('link[rel="stylesheet"]')]
                self.assertEqual([s for s in sheets if "/assets/css/" in s], ["/assets/css/main.css", "/assets/css/raffle.css"])
                app = soup.select_one(".rfl-app")
                self.assertEqual(app.get("x-data"), f"raffleApp('{L}')")
                self.assertTrue(app.has_attr("data-js-only"))
                # the games' shared words (gamesWords: true) and the script's own
                ui = json.loads(soup.select_one("script#gm-ui").string)
                self.assertEqual(ui["present"], self.s["games.ui.present"][L])
                data = json.loads(soup.select_one("script#raffle-data").string)
                self.assertEqual(data["ui"], group(self.s, "raffle.ui.", L))
                self.assertEqual(data["cols"], {k: self.s[f"raffle.col_{k}"][L] for k in ("n", "number", "prize", "time", "status")})
                # the boxes, labelled; the setup's groups; the drawing's buttons
                for box in ("rfl-ranges", "rfl-out", "rfl-prefix", "rfl-digits"):
                    self.assertIsNotNone(soup.select_one(f'label[for="{box}"]'), box)
                self.assertEqual(len(soup.select(".rfl-setup fieldset.gm-group")), 3)
                self.assertEqual(len(soup.select(".rfl-setup fieldset[\\:disabled]")), 3, "locked while a drawing is under way")
                presets = [b["data-name"] for b in soup.select(".rfl-setup .gm-chips .chip[data-name]")]
                self.assertEqual(len(presets), 7)
                self.assertTrue(presets[0].startswith("Libro de La Viña" if L == "es" else "Grapevine"))

    def test_without_javascript_and_no_print_button(self):
        for L, url in RAFFLE.items():
            soup = self.b["soup"][url]
            html = self.b["pages"][url]
            with self.subTest(lang=L):
                note = soup.select_one("[data-nojs-only]")
                self.assertIn(self.s["games.ui.nojs_title"][L], note.get_text(" ", strip=True))
                self.assertIn(self.s["raffle.nojs_text"][L], note.get_text(" ", strip=True))
                self.assertIsNone(soup.select_one(".gm-print"), "the raffle prints nothing of its own")
                self.assertNotIn(self.s["games.ui.print"][L], soup.select_one("main").get_text(" ", strip=True))
                self.assertNotIn("data-print", html)
                self.assertNotIn("data-lastmod", html, "nothing on the page moves with the build's day")
                text = soup.select_one("main").get_text(" ", strip=True)
                self.assertNotRegex(text, r"\{[a-z_]+\}", "no unfilled placeholder")
                self.assertIsNotNone(soup.select_one('.rfl-present[role="dialog"][aria-modal="true"]'))

    def test_the_hub_lists_it(self):
        for L, url in HUB.items():
            soup = self.b["soup"][url]
            with self.subTest(lang=L):
                card = soup.select_one('li.gm-game[data-game="raffle"]')
                self.assertIsNotNone(card)
                self.assertEqual(card.select_one("a")["href"], RAFFLE[L])
                self.assertEqual(card.select_one("h3").get_text(strip=True), self.s["games.list.raffle.name"][L])
                self.assertIsNotNone(soup.select_one('[data-tip="4"]'), "the free drawing tip shows with the raffle")

    def test_found_by_the_search_and_in_the_sitemap(self):
        base = self.b["site"]["url"].rstrip("/")
        for L, url in INDEX.items():
            idx = json.loads(self.b["pages"][url])
            entry = next((d for d in idx["items"] if d.get("id") == "page:games-raffle"), None)
            with self.subTest(lang=L):
                self.assertIsNotNone(entry)
                self.assertEqual((entry["u"], entry["ic"], entry["t"]), (RAFFLE[L], "ticket", self.s["raffle.title"][L]))
                for word in ("raffle", "sorteo", "door", "gafetes"):
                    self.assertIn(word, entry["x"].lower())
        sm = self.b["pages"]["/sitemap.xml"]
        for L in LANGS:
            self.assertIn(f"<loc>{base}{RAFFLE[L]}</loc>", sm)
        block = re.search(r"<url>\s*<loc>" + re.escape(base + RAFFLE["en"]) + r"</loc>.*?</url>", sm, re.S).group(0)
        self.assertIn(f'hreflang="es" href="{base}{RAFFLE["es"]}"', block)


# ------------------------------------------------------------------------------------------------ the words
def _close(src: str, at: int) -> int:
    """The place of the bracket that closes the one at `at` (strings and nested brackets skipped)."""
    depth, i, quote = 0, at, ""
    while i < len(src):
        c = src[i]
        if quote:
            if c == "\\":
                i += 2
                continue
            if c == quote:
                quote = ""
        elif c in "'\"`":
            quote = c
        elif c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return len(src)


def _args(inner: str) -> list[str]:
    """The arguments of a call (its text between the brackets), split at its own commas."""
    out, depth, quote, cur, i = [], 0, "", "", 0
    while i < len(inner):
        c = inner[i]
        cur += c
        if quote:
            if c == "\\" and i + 1 < len(inner):
                cur += inner[i + 1]
                i += 2
                continue
            if c == quote:
                quote = ""
        elif c in "'\"`":
            quote = c
        elif c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c == "," and depth == 0:
            out.append(cur[:-1].strip())
            cur = ""
        i += 1
    if cur.strip():
        out.append(cur.strip())
    return out


def ui_calls(src: str) -> list[tuple[str, set[str] | None]]:
    """Each raffle ui(…) call of the script and the page whose key is written out: (the key, the placeholders it
    fills in — the object's own keys —, or None when it fills in none). GVGamesUI.ui(…) (the games' shared words) and
    a key built from a beginning ("err_" + e.code: the families) are not these."""
    out = []
    for m in re.finditer(r"(?<!GVGamesUI\.)\bui\(", src):
        start = m.end() - 1
        args = _args(src[start + 1:_close(src, start)])
        key = re.fullmatch(r"""["']([a-z0-9_]+)["']""", args[0]) if args else None
        if not key:
            continue
        filled = None
        if len(args) > 1 and args[1].startswith("{"):
            depth, names = 0, set()
            for k in re.finditer(r"[{}]|(\w+)\s*:", args[1]):
                if k.group(0) == "{":
                    depth += 1
                elif k.group(0) == "}":
                    depth -= 1
                elif depth == 1:
                    names.add(k.group(1))
            filled = names
        out.append((key.group(1), filled))
    return out


class Strings(unittest.TestCase):
    def setUp(self):
        self.s = i18n()
        self.js = read(APP)
        self.page = read(PAGE)

    def has(self, key: str, where: str) -> None:
        with self.subTest(key=key, used=where):
            self.assertIn(key, self.s)
            for L in LANGS:
                self.assertTrue(self.s[key][L].strip(), f"{key}: no {L} words")

    def test_every_key_the_page_names(self):
        keys = re.findall(r"""["']((?:raffle|games\.ui|search\.kw)\.[a-z0-9_.]+)["']\s*\|\s*t\b""", self.page)
        self.assertGreater(len(keys), 40)
        for k in keys:
            self.has(k, "games-raffle.njk")
        for m in ("plain", "pad", "prefix"):
            self.has("raffle.look_" + m, "how the numbers look")
        for p in ("gv_book", "lv_book", "gv_mag", "lv_mag", "bookmark", "candy", "sticker"):
            self.has("raffle.preset." + p, "quick add")
        for n in range(1, 5):
            self.has(f"raffle.tip{n}", "the tips")
            self.has(f"raffle.tip{n}_t", "the tips")
        self.has("search.kw.raffle", "library.js")
        self.assertIn('both("search.kw.raffle")', read(ROOT / "eleventy" / "filters" / "library.js"))
        # every raffle.* page word is used (the script's raffle.ui.* below)
        page_keys = {k for k in self.s if k.startswith("raffle.") and not k.startswith("raffle.ui.")}
        self.assertIn("descKey: raffle.meta_desc", read(PAGE))
        named = set(keys) | {"raffle.meta_desc"} | {f"raffle.look_{m}" for m in ("plain", "pad", "prefix")} | \
            {f"raffle.preset.{p}" for p in ("gv_book", "lv_book", "gv_mag", "lv_mag", "bookmark", "candy", "sticker")} | \
            {f"raffle.tip{n}{t}" for n in range(1, 5) for t in ("", "_t")}
        self.assertEqual(page_keys - named, set(), "a raffle.* word nothing shows")

    def test_every_word_the_script_asks_for(self):
        calls = ui_calls(self.js + "\n" + self.page)
        asked = {k for k, _ in calls}
        families = {f"err_{c}" for c in ERROR_CODES} | {f"note_{c}" for c in NOTE_CODES} | {"s_claimed", "s_absent", "s_pending"}
        self.assertIn('ui("err_" + e.code', self.js)
        self.assertIn('ui("note_" + n.code', self.js)
        self.assertGreater(len(asked), 30)
        for k in sorted(asked | families):
            self.has("raffle.ui." + k, "raffle.js ui()")
        # (the prizes' two patterns go to the core as they are — GVRaffle.prizeLabel fills them in: resultWords)
        handed = {"prize_n": {"n"}, "prize_of": {"name", "n", "total"}}
        self.assertIn('prizeN: this.ui("prize_n"), prizeOf: this.ui("prize_of")', self.js)
        for k, filled in calls:
            for L in LANGS:
                with self.subTest(key=k, lang=L):
                    self.assertLessEqual(set(re.findall(r"\{(\w+)\}", self.s["raffle.ui." + k][L])),
                                         filled if filled is not None else handed.get(k, set()))
        for k in families:
            given = {"text", "line", "max", "count", "plain"} if k.startswith("err_") else {"text", "text2", "a", "b"} if k.startswith("note_") else set()
            for L in LANGS:
                with self.subTest(key=k, lang=L):
                    self.assertLessEqual(set(re.findall(r"\{(\w+)\}", self.s["raffle.ui." + k][L])), given)
        self.assertEqual(set(group(self.s, "raffle.ui.", "en")), asked | families, "no word for nothing")
        # the games' shared words the page reads through gw() (GVGamesUI.ui)
        shared = re.findall(r"""(?<![\w.])gw\(['"]([a-z_]+)['"]\)""", self.page)
        self.assertEqual(sorted(set(shared)), ["less", "more"])
        for k in shared:
            self.has("games.ui." + k, "gw() → GVGamesUI.ui")

    def test_aa_wording(self):
        words = {k: v for k, v in self.s.items() if k.startswith(("raffle.", "search.kw.raffle"))}
        self.assertGreater(len(words), 120)
        for k, v in words.items():
            for L in LANGS:
                with self.subTest(key=k, lang=L):
                    self.assertNotRegex(v[L], r"(?i)\bjobs?\b|donat|donaci|contribution|contribuci|selfie|full name|last name|surname|"
                                              r"apellido|nombre completo|buy now|hurry|limited time|\$\d|US\$|price|precio|"
                                              r"\bwin big\b|\bwinners?\b|lottery|loter[ií]a|\bbet\b|apuesta|tickets? for sale|boletos? a la venta|"
                                              r"\bjackpot\b|\bgamble|\bpurchase\b")
            es = v["es"]
            if "Grapevine" in es and "La Viña" in es:
                with self.subTest(key=k, rule="La Viña first"):
                    self.assertLess(es.index("La Viña"), es.index("Grapevine"))
        self.assertRegex(self.s["raffle.tip2"]["en"], r"(?i)nobody pays.*Seventh Tradition.*never sell")
        self.assertRegex(self.s["raffle.tip2"]["es"], r"(?i)nadie paga.*Séptima Tradición.*nunca vendemos")
        self.assertRegex(self.s["raffle.hero_sub"]["en"], r"(?i)free .*nothing to buy")
        self.assertRegex(self.s["raffle.hero_sub"]["es"], r"(?i)gratis.*nada que comprar")
        self.assertRegex(self.s["raffle.meta_desc"]["en"], r"(?i)free")
        for L in LANGS:
            self.assertLessEqual(len(self.s["raffle.meta_desc"][L]), 160)


class Docs(unittest.TestCase):
    def test_the_guides(self):
        guide = read(ROOT / "how-to" / "raffle.md")
        for words in ("/games/raffle/", "1-150, 201-260, 300", "Leave out", "Not here", "Undo last", "Presentation mode",
                      "CSV", "Seventh Tradition", "offline", "badge", "100,000", "9,999,999", "localStorage", "raffle-core.js",
                      "tests/test_r40_raffle.py", "tests/browser/test_r40_raffle.py"):
            self.assertIn(words, guide, words)
        readme = read(ROOT / "content" / "games" / "README.md")
        self.assertIn("## Raffle number picker", readme)
        self.assertIn("how-to/raffle.md", readme)
        self.assertIn("raffle.md", read(ROOT / "how-to" / "games.md"))


if __name__ == "__main__":
    unittest.main()
