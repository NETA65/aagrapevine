"""Round 43 · the Crossword's sheets: the Meetings & contact strip, the typed instructions, their room on the page —
crossword-core.js in Node.js (as tests/test_r40_crossword.py runs it: its helpers and its fixture clues, never the
committee's file) and the pages a build makes. What a browser draws and prints: tests/browser/test_r43_xword.py; the
strip itself, its words and its box: tests/test_r43_games.py and tests/browser/test_r43_games.py.

  * Settings — the strip is on at first; a link or saved settings from before this round open with it (and the default
               instructions); info=0 turns it off; the instructions kept as typed (line breaks, commas, 1,000
               characters at most); the link of a fresh page is as short as before.
  * Intro    — introOf: the typed words, else the sheet's own (with a word bank, the longer one); the page plans two
               lines for it at most, whatever is typed.
  * Columns  — columnsHeight is the least height: every way to cut random blocks into columns, tried.
  * Strip    — every difficulty, both languages, Letter and A4, portrait and landscape, Large print: one strip on each
               puzzle, in a box GVGames.infoBox gives for its width, where it claims to be (its room in the body, or a
               corner with no square under it or close to it) — and none with the switch off.
  * Words    — the strip never costs a ready-made difficulty a word, in normal and Large print, with clues as long as the
               committee's; it costs the squares and the clues little (Easy, whose sizes are over the good ones: nearly
               nothing); never the compact one where the normal one has room, and the owner's whole lines on (nearly) every
               sheet in both languages; under the clues before a corner of the puzzle; the same puzzle with it and without it
               (normal print), and the one a code drew before this round; a page that is full keeps it and says which words
               it lost; a page nothing fits has none (said by the builder); a sheet made again with less room never has it
               in a corner.
  * Page     — the sample sheet as built: the strip where the core puts it, its words and QR code; the form: the
               Instructions box without a maxlength, the switch; the builder's words.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import random
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_r40_crossword import ITEMS, LANGS, LONG, PAGE, built, core, fixture_items, i18n  # noqa: E402

PLACES = ("full", "corner", "left", "right", "flow")
GAP = 0.25          # between two columns, and between the grid and the clues beside it (crossword-core.js COL_GAP)


def grid_cases(codes=("GV65", "K7Q2"), levels=("easy", "medium", "hard"), large=(False, True)) -> list[dict]:
    return [{"level": lv, "lang": lang, "paper": paper, "orient": orient, "large": big, "code": code}
            for lv in levels for lang in LANGS for paper in ("letter", "a4") for orient in ("portrait", "landscape")
            for big in large for code in codes]


# ---------------------------------------------------------------------------------------------- settings, the link
class Settings(unittest.TestCase):
    def test_on_at_first_and_the_words_as_typed(self):
        r = core(self, r"""
          const back = (s) => X.fromHash(X.encode(s));
          out({ d: [X.DEFAULTS.info, X.DEFAULTS.intro], fresh: X.encode({ code: "GV65" }),
                old: X.fromHash("#lang=es&level=hard&code=K7Q2&title=Mi%20crucigrama&more=1&site=x"),
                saved: X.normalize({ lang: "en", level: "medium", code: "GV65", name: false, large: true }, { lang: "en" }),
                off: X.fromHash("#lang=en&level=easy&code=GV65&info=0").info, offLink: X.encode({ code: "GV65", info: false }),
                odd: [X.normalize({ info: "maybe" }).info, X.normalize({ info: [] }).info, X.normalize({ info: "0" }).info, X.normalize({ intro: 7 }).intro,
                      X.normalize({ intro: null }).intro, X.normalize({ intro: { a: 1 } }).intro],
                two: back({ code: "GV65", intro: "Line one, with a comma\nand line two" }).intro,
                comma: X.fromHash("#lang=en&code=GV65&intro=Read%20it,%20then%20pass%20it%20on,%20please").intro,
                long: [X.normalize({ intro: "word ".repeat(700) }).intro.length, X.encode({ code: "GV65", intro: "ñ 😀 ".repeat(400) }).length < G.HASH_MAX],
                clean: X.normalize({ intro: "a\u0007b\r\nc\td" }).intro, base: X.normalize({}, { intro: "Kept", info: false }) });""")
        self.assertEqual(r["d"], [True, ""])
        self.assertEqual(r["fresh"], "#lang=en&level=easy&code=GV65", "a fresh page's link is as short as before")
        o = r["old"]
        self.assertEqual((o["info"], o["intro"], o["title"], o["lang"], o["level"]), (True, "", "Mi crucigrama", "es", "hard"), "a link of before")
        self.assertNotIn("more", o)
        s = r["saved"]
        self.assertEqual((s["info"], s["intro"], s["name"], s["large"]), (True, "", False, True), "settings saved before")
        self.assertFalse(r["off"])
        self.assertEqual(r["offLink"], "#lang=en&level=easy&code=GV65&info=0")
        self.assertEqual(r["odd"], [True, True, False, "7", "", ""])
        self.assertEqual(r["two"], "Line one, with a comma\nand line two", "through the link and back")
        self.assertEqual(r["comma"], "Read it, then pass it on, please", "a link whose commas an app decoded")
        self.assertEqual(r["long"], [1000, True])
        self.assertEqual(r["clean"], "a b\nc d")
        self.assertEqual((r["base"]["intro"], r["base"]["info"]), ("Kept", False))


# ---------------------------------------------------------------------------------------------- the instructions
class Intro(unittest.TestCase):
    def test_the_typed_words_or_the_sheets_own(self):
        r = core(self, r"""
          const W = { intro: "Page intro", intro_bank: "Page intro with a bank" };
          out({ own: [X.introOf({ lang: "en" }, W, 0), X.introOf({ lang: "en" }, W, 6), X.introOf({ lang: "es" }, null, true), X.introOf(null, null, false)],
                typed: [X.introOf({ lang: "en", intro: "  Fill   it in. " }, W, 6), X.introOf({ intro: "One\n\n two \nthree" }, W, 0), X.introOf({ intro: " \n " }, W, 0)] });""")
        self.assertEqual(r["own"][:2], ["Page intro", "Page intro with a bank"])
        self.assertTrue(r["own"][2].startswith("Escribe la respuesta") and "banco de palabras" in r["own"][2])
        self.assertTrue(r["own"][3].startswith("Write the answer"))
        self.assertEqual(r["typed"], ["Fill it in.", "One\ntwo three", "Page intro"])

    def test_two_lines_planned_at_most(self):
        cases = [{"level": "hard", "code": "K7Q2", "lang": lang, "orient": orient, "large": large}
                 for lang in LANGS for orient in ("portrait", "landscape") for large in (False, True)]
        r = core(self, r"""
          out(input.cases.map((c) => { const head = (intro) => X.sheet(items, { ...c, intro }, 0, null).plan.heights.head;
            return { c, one: head("Short."), two: head("One line\nand another"), many: head("word ".repeat(199)), wide: head("W".repeat(900)), lines: head("a\n".repeat(400)),
                     sub: c.large ? 12 : 10, ok: X.sheet(items, { ...c, intro: "word ".repeat(199) }, 0, null).plan.ok }; }));""", data={"cases": cases})
        for x in r:
            with self.subTest(**x["c"]):
                # (a second line takes the room its size and line height say: 1.3 of 10 pt, Large print 12)
                self.assertAlmostEqual(x["two"] - x["one"], x["sub"] * 1.3 / 72, delta=0.08)
                self.assertEqual({x["many"], x["wide"], x["lines"]}, {x["two"]}, "never a third line")
                self.assertTrue(x["ok"])


# ---------------------------------------------------------------------------------------------- the clues' columns
class Columns(unittest.TestCase):
    def test_the_least_height_that_holds_the_blocks(self):
        rnd = random.Random(43)
        cases = [[round(rnd.uniform(0.1, 1.6 if i % 4 == 0 else 0.5), 3) for _ in range(rnd.randint(1, 9))] for i in range(120)]

        def least(blocks: list[float], cols: int) -> float:
            n, best = len(blocks), sum(blocks)
            for k in range(1, min(cols, n)):
                for cuts in itertools.combinations(range(1, n), k):
                    parts = [blocks[a:b] for a, b in zip((0, *cuts), (*cuts, n))]
                    best = min(best, max(sum(p) for p in parts))
            return best

        r = core(self, "out(input.cases.map((b) => [1, 2, 3].map((n) => X.columnsHeight(b, n))));", data={"cases": cases})
        for blocks, got in zip(cases, r):
            for cols in (1, 2, 3):
                self.assertAlmostEqual(got[cols - 1], least(blocks, cols), places=6, msg=f"{cols} columns of {blocks}")


# ---------------------------------------------------------------------------------------------- the strip
STRIP_JS = r"""
const res = [];
for (const c of input.cases) {
  const s = X.normalize(c), sh = X.sheet(items, s, 0, null), p = sh.plan, st = p.strip;
  const off = input.off === false ? null : X.sheet(items, { ...s, info: false }, 0, null);
  res.push({ c, ok: p.ok, mode: p.mode, cols: p.cols, cell: p.cell, pt: p.cluePt, minPt: p.minPt, minCell: p.minCell, cut: sh.cut, placed: sh.placed, want: sh.want,
    rows: sh.rows, gcols: sh.cols, cells: sh.cells.map((x) => [x.r, x.c]), area: p.box.area, body: p.body, room: p.room, h: p.heights, strip: st,
    box: st ? G.infoBox(st.box.w, { large: s.large, compact: st.box.compact, lang: s.lang }) : null,
    normal: st ? G.infoBox(st.box.w, { large: s.large, lang: s.lang }) : null,
    right: G.infoBox(Math.floor((p.box.area.w - sh.cols * p.cell - 0.25) * 1000 + 1e-6) / 1000, { large: s.large, lang: s.lang }), problems: X.verify(sh),
    off: off ? { strip: off.plan.strip, cell: off.plan.cell, pt: off.plan.cluePt, cut: off.cut, placed: off.placed, h: off.plan.heights.strip, same: JSON.stringify(off.cells) === JSON.stringify(sh.cells) } : null });
}
out(res);
"""


_MADE: list[dict] = []


def made(case: unittest.TestCase) -> list[dict]:
    """Two games of every ready-made kind of sheet, with the strip and without it, from clues as long as the committee's
    (made once for the module)."""
    if not _MADE:
        _MADE.extend(core(case, STRIP_JS, data={"cases": grid_cases()}, items=fixture_items(LONG)))
    return _MADE


def corner_gap(x: dict) -> float:
    """The least room (inches) between a corner's strip and the squares, drawn as areas/crossword.css draws them: the
    grid at the other side of its place — the page's width, or (beside the clues) just its own."""
    st, cell, b = x["strip"], x["cell"], x["strip"]["box"]
    gw, gh = x["gcols"] * cell, x["rows"] * cell
    place = x["area"]["w"] if x["mode"] == "below" else gw
    left = 0 if st["h"] == "left" else place - b["w"]
    top = 0 if st["v"] == "top" else gh - b["h"]
    gx = place - gw if st["h"] == "left" else 0
    gap = 99.0
    for r, c in x["cells"]:
        x0, y0 = gx + c * cell, r * cell
        dx = max(left - (x0 + cell), x0 - (left + b["w"]))
        dy = max(top - (y0 + cell), y0 - (top + b["h"]))
        gap = min(gap, max(dx, dy))
    return gap


class Strip(unittest.TestCase):
    maxDiff = None

    def check(self, x: dict, places: dict) -> None:
        st, h, aw, gw = x["strip"], x["h"], x["area"]["w"], x["gcols"] * x["cell"]
        self.assertTrue(x["ok"])
        self.assertIsNotNone(st, "one strip on each puzzle")
        self.assertIn(st["place"], PLACES)
        places[st["place"]] = places.get(st["place"], 0) + 1
        b = st["box"]
        self.assertEqual(b, x["box"], "the box GVGames.infoBox gives for its width")
        self.assertGreaterEqual(b["w"], 1.85 if x["c"]["large"] else 1.7, "wide enough to say the meeting place")
        self.assertEqual(b["large"], x["c"]["large"])
        self.assertGreaterEqual(b["qr"], 0.6, "the QR code: 0.6 in or more")
        self.assertGreaterEqual(b["min"], 7)
        bank = h["bank"] + 0.108 if h["bank"] else 0
        if st["place"] == "full":
            self.assertAlmostEqual(b["w"], aw, delta=0.002)
            self.assertAlmostEqual(h["strip"], b["room"])
        else:
            self.assertEqual(h["strip"], 0)
        if st["place"] in ("left", "right"):
            self.assertEqual(x["mode"], "beside")
        if st["place"] == "left":
            self.assertAlmostEqual(b["w"], gw, delta=0.03, msg="as wide as the grid")
            self.assertLessEqual(h["grid"] + bank + 0.108 + b["h"], x["room"] + 0.002)
        if st["place"] == "right":
            self.assertAlmostEqual(b["w"], aw - gw - GAP, delta=0.03, msg="as wide as the clues")
            self.assertLessEqual(h["clues"] + b["room"], x["room"] + 0.002)
        if st["place"] == "flow":
            col = ((aw if x["mode"] == "below" else aw - gw - GAP) - (x["cols"] - 1) * GAP) / x["cols"]
            self.assertAlmostEqual(b["w"], col, delta=0.03, msg="as wide as a column of clues")
            self.assertGreaterEqual(h["clues"], b["room"])
        if st["place"] == "corner":
            self.assertIn((st["v"], st["h"]), list(itertools.product(("top", "bottom"), ("left", "right"))))
            self.assertLessEqual(b["h"], h["grid"] + 0.002, "never taller than the grid")
            self.assertGreaterEqual(corner_gap(x), 0.07, "no square under it or close to it")
        # and the rest of the page as ever (tests/test_r40_crossword.py Fit.check_plan)
        self.assertGreaterEqual(x["pt"], x["minPt"])
        self.assertGreaterEqual(x["cell"], x["minCell"] - 1e-9)
        if x["mode"] == "below":
            self.assertLessEqual(h["grid"] + bank + 0.18 + h["clues"], x["room"] + 0.01)
        else:
            self.assertLessEqual(max(h["clues"], h["grid"] + bank), x["room"] + 0.01)
        self.assertEqual(x["problems"], [])
        self.assertIsNone(x["off"]["strip"], "the switch off: none")
        self.assertEqual(x["off"]["h"], 0)

    def test_one_strip_on_each_puzzle_where_it_says(self):
        places: dict[str, int] = {}
        for x in made(self):
            with self.subTest(**x["c"]):
                self.check(x, places)
        self.assertEqual(set(places), set(PLACES), f"each place is the best one for some sheet: {places}")

    def test_custom_with_a_bank_and_many_words(self):
        places: dict[str, int] = {}
        cases = [{"level": "custom", "count": n, "levels": [1, 2, 3], "bank": bank, "lengths": True, "lang": lang, "orient": orient, "large": large, "code": "MNP3"}
                 for n in (5, 14, 24) for bank in (False, True) for lang in LANGS for orient in ("portrait", "landscape") for large in (False, True)]
        for x in core(self, STRIP_JS, data={"cases": cases}, items=fixture_items(LONG)):
            with self.subTest(**x["c"]):
                self.check(x, places)


# ---------------------------------------------------------------------------------------------- what it costs
class Words(unittest.TestCase):
    maxDiff = None

    def test_never_a_word_of_a_ready_made_difficulty(self):
        ratios: dict[bool, list[float]] = {False: [], True: []}
        for x in made(self):
            with self.subTest(**x["c"]):
                self.assertEqual((x["cut"], x["placed"]), (0, x["want"]), "every word, on one page")
                self.assertEqual(x["off"]["placed"], x["placed"])
                if not x["c"]["large"]:
                    self.assertTrue(x["off"]["same"], "the same puzzle with it and without it")
                # (the squares × the clues: what the strip takes of them, at the worst and on the whole)
                took = x["off"]["cell"] * x["off"]["pt"] / (x["cell"] * x["pt"])
                self.assertLess(took, 1.6)
                ratios[x["c"]["large"]].append(took)
        for large, got in ratios.items():
            self.assertLess(sum(got) / len(got), 1.12, f"Large print {large}: the squares and the clues keep their sizes but for a little")

    def test_easy_is_about_as_big_as_without_it(self):
        # the sizes of Easy are over the good ones: a strip across the page took up to a fifth of them, with room for it
        # beside the grid or under the clues (what is over the good sizes counts too: crossword-core.js OVER)
        codes = ("T3T3", "K7Q2", "PQ89", "ABCD", "WXYZ", "4F6G", "GV65", "MNP3")
        for x in core(self, STRIP_JS, data={"cases": grid_cases(codes, ("easy",), (False,))}, items=fixture_items(LONG)):
            with self.subTest(**x["c"]):
                self.assertLess(x["off"]["cell"] * x["off"]["pt"] / (x["cell"] * x["pt"]), 1.1, x["strip"])

    def test_the_compact_strip_only_where_the_normal_one_has_no_room(self):
        # (4F6G and PQ89 at Easy, SUN2 at Hard, Large print, landscape: the normal box of a width was once taken for the
        # compact one of the width next to it)
        seen = 0
        for x in core(self, STRIP_JS, data={"cases": grid_cases(("4F6G", "PQ89", "SUN2", "GV65", "K7Q2", "MNP3"), large=(True,)), "off": False}, items=fixture_items(LONG)):
            st, h, n = x["strip"], x["h"], x["normal"]
            if not st["box"]["compact"] or st["place"] not in ("left", "right", "full"):
                continue
            seen += 1
            bank = h["bank"] + 0.108 if h["bank"] else 0
            with self.subTest(**x["c"]):
                if st["place"] == "left":
                    self.assertGreater(h["grid"] + bank + 0.108 + n["h"], x["room"] - 0.01)
                elif st["place"] == "right":
                    self.assertGreater(h["clues"] + n["room"], x["room"] - 0.01)
                else:
                    parts = h["grid"] + bank + 0.18 + h["clues"] if x["mode"] == "below" else max(h["clues"], h["grid"] + bank)
                    self.assertGreater(parts, x["room"] + st["box"]["room"] - n["room"] - 0.01)
        self.assertGreater(seen, 5)

    def test_the_owners_whole_lines_in_both_languages(self):
        # the normal box says them (GVGames.infoBox); the compact one mostly has shorter words: only where the normal
        # one would make the squares and the clues much smaller (a Hard sheet now and then, normal print)
        short = []
        cases = grid_cases(("T3T3", "K7Q2", "PQ89", "ABCD", "WXYZ", "4F6G", "GV65", "MNP3", "R6U6", "83RR"), large=(False,))
        for x in core(self, STRIP_JS, data={"cases": cases, "off": False}, items=fixture_items(LONG)):
            if x["strip"]["box"]["compact"]:
                short.append(tuple(x["c"].values()))
        self.assertLessEqual(len(short), len(cases) // 50, short)
        self.assertEqual([c for c in short if c[0] == "easy"], [], "never on the sheet a visitor sees first")

    def test_beside_the_clues_before_a_corner_of_the_puzzle(self):
        # (at the same squares the place under the clues wins; it once lost by the rounding of the search)
        seen = 0
        codes = ("T3T3", "K7Q2", "PQ89", "ABCD", "WXYZ", "4F6G", "GV65", "MNP3")
        for x in core(self, STRIP_JS, data={"cases": grid_cases(codes, ("easy", "medium"), (False,)), "off": False}, items=fixture_items(LONG)):
            st, h = x["strip"], x["h"]
            rw = x["area"]["w"] - x["gcols"] * x["cell"] - GAP
            if x["mode"] != "beside" or st["place"] != "corner" or rw < 2.2:
                continue
            seen += 1
            with self.subTest(**x["c"]):
                self.assertGreater(h["clues"] + x["right"]["room"], x["room"] - 0.02, "no room for it under the clues")
        self.assertGreater(seen, 3)

    def test_a_code_of_before_draws_the_same_puzzle(self):
        """a game code (or a link) of the sheets before this round's margins and strip, with the fixture's clues: the very
        puzzle — somebody who printed it may ask for its answer key later. (Made with the site's files of 45256fd: the
        grid's columns and rows, and a digest of its squares' letters. Large print, and an odd Hard sheet of normal
        print, may take another layout that leaves the strip room: how-to/crossword.md.)"""
        old = {"easy en portrait": ("14x13 c0b7d6", "14x11 52d83d"), "easy en landscape": ("12x16 da9101", "14x11 52d83d"),
               "easy es portrait": ("16x14 1e98f3", "13x13 452ec5"), "easy es landscape": ("14x12 d419fa", "18x11 c31024"),
               "medium en portrait": ("17x16 b5cedd", "18x12 fe9dd4"), "medium en landscape": ("17x16 b5cedd", "17x13 af5d23"),
               "medium es portrait": ("17x20 d2877f", "17x18 962853"), "medium es landscape": ("16x18 4d6a0f", "19x18 b1bd59"),
               "hard en portrait": ("23x18 d9d01f", "24x18 d5bd8a"), "hard en landscape": ("22x18 46ea40", "22x17 0ae916"),
               "hard es portrait": ("16x22 598261", "20x24 0c14ec"), "hard es landscape": ("24x18 1a7741", "25x18 6837da")}
        cases = [{"level": k.split()[0], "lang": k.split()[1], "orient": k.split()[2], "code": c} for k in old for c in ("K7Q2", "GV65")]
        for info in (True, False):
            got = core(self, r"""out(input.cases.map((c) => { const s = X.sheet(items, c, 0, null);
              return s.cols + "x" + s.rows + " " + s.cells.map((x) => x.r + "," + x.c + x.ch).join(" "); }));""",
                       data={"cases": [{**c, "info": info} for c in cases]})
            got = [t.split(" ")[0] + " " + hashlib.sha1(t.encode("utf-8")).hexdigest()[:6] for t in got]
            self.assertEqual(got, [d for pair in old.values() for d in pair], f"Meetings & contact {info}")

    def test_a_full_page_keeps_it_and_says_what_it_lost(self):
        words = ["SERENITY", "GRATITUDE", "MEETING", "SPONSOR", "SERVICE", "RECOVERY", "LETTER", "STORY", "READER", "ARCHIVE", "CARTOON", "PODCAST",
                 "PREAMBLE", "NEWCOMER", "LITERATURE", "DISTRICT", "ASSEMBLY", "DELEGATE", "HONESTY", "HUMILITY", "COURAGE", "WISDOM", "FAITH", "TRUST",
                 "UNITY", "HEART", "EDITOR", "COVER", "ISSUE", "MAGAZINE"]
        mine = "\n".join(f"{w} | " + ("A long clue that goes on and on " * 5)[:150] for w in words)
        cases = [{"level": "custom", "count": 30, "levels": [1, 2, 3], "only": True, "mine": mine, "large": large, "orient": orient, "code": "GV65"}
                 for large in (False, True) for orient in ("portrait", "landscape")]
        for x in core(self, STRIP_JS, data={"cases": cases, "off": False}):
            with self.subTest(large=x["c"]["large"], orient=x["c"]["orient"]):
                self.assertGreater(x["cut"], 0, "words taken off (said by the builder)")
                self.assertTrue(x["ok"])
                self.assertIsNotNone(x["strip"], "never left out without a word")
                self.assertGreaterEqual(x["placed"], 3)

    def test_a_page_nothing_fits_and_a_sheet_made_again(self):
        r = core(self, r"""
          const big = { rows: 60, cols: 60, cells: [], across: [], down: [], bank: [] };
          const squeezed = input.cases.map((c) => X.sheet(items, c, 0, null, { squeeze: 1 }).plan.strip.place);
          const first = input.cases.map((c) => X.sheet(items, c, 0, null).plan.strip.place);
          out({ none: [X.fit(big, { info: true }, null).ok, X.fit(big, { info: true }, null).strip], squeezed, first });""",
                 data={"cases": grid_cases(large=(False,))}, items=fixture_items(LONG))
        self.assertEqual(r["none"], [False, None], "no room at all: none (crossword.js notes says so)")
        self.assertIn("corner", r["first"])
        self.assertNotIn("corner", r["squeezed"], "less room, smaller squares: no strip in their corner")


# ---------------------------------------------------------------------------------------------- the pages
def flat(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("\xa0", " ")).strip()


class Page(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.b = built(self)
        self.s = i18n()

    def test_the_samples_strip(self):
        want = core(self, r"""const r = {}; for (const L of ["en", "es"]) r[L] = plain(X.sheet(items, { lang: L, level: "easy", code: "GV65", sheets: 1, key: "none" }, 0, input.words[L]).plan.strip); out(r);""",
                    data={"words": {L: {"copy": self.b["games"]["copyright"]} for L in LANGS}}, items=ITEMS)
        for L, url in PAGE.items():
            soup = self.b["soup"][url]
            art, st = soup.select_one(".gm-sample article.xw-sheet"), want[L]
            info = json.loads(soup.select_one("script#gm-info").string)
            with self.subTest(lang=L):
                strips = art.select(".gm-sheet-info")
                if not info["info"]:
                    self.assertEqual(strips, [])
                    continue
                self.assertEqual(len(strips), 1)
                strip, b = strips[0], st["box"]
                parent = {"full": "xw-sheet", "left": "xw-left", "corner": "xw-left", "right": "xw-body", "flow": "xw-clues"}[st["place"]]
                self.assertIn(parent, strip.parent["class"], f"where the core puts it: {st['place']}")
                if st["place"] == "full":
                    self.assertIn("gm-sheet-foot", strip.find_next_sibling()["class"], "over the small print")
                style = dict(x.split(":", 1) for x in strip["style"].split(";") if x)
                self.assertEqual({k: style[k] for k in ("--iw", "--ih", "--iq")}, {"--iw": f"{b['w']:g}in", "--ih": f"{b['h']:g}in", "--iq": f"{b['qr']:g}in"})
                self.assertGreaterEqual(float(style["--ipt"][:-2]), b["min"])
                self.assertEqual((strip["lang"], strip["data-dir"], strip["data-large"]), (L, b["dir"], "0"))
                self.assertEqual(strip.select_one(".gm-sheet-info-h").string, self.s["bingo.card.info_h"][L])
                self.assertEqual(strip.select_one(".gm-sheet-info-qr use")["href"], f"#gm-qr-{L}")
                self.assertIsNotNone(soup.select_one(f"symbol#gm-qr-{L}"), "the code itself, once a page")
                said = flat(strip.select_one(".gm-sheet-info-txt").get_text(" ")).replace(" ", "")
                for fact in (info["info"].get("email"), info["site"]):
                    if fact:
                        self.assertIn(fact, said)

    def test_the_form_and_the_builders_words(self):
        for L, url in PAGE.items():
            soup = self.b["soup"][url]
            with self.subTest(lang=L):
                box = soup.select_one("textarea#xw-intro")
                self.assertFalse(box.has_attr("maxlength"), "two lines on the sheet, not so many characters")
                self.assertEqual(box[":placeholder"], "defaultIntro()")
                self.assertEqual(soup.select_one('label[for="xw-intro"]').string, self.s["games.ui.intro"][L])
                self.assertEqual(soup.select_one("#xw-intro-note")["x-effect"], "window.GVGamesUI && GVGamesUI.showNote($el, introNote())")
                switch = soup.select_one("input.gm-info-switch")
                # (a visitor may turn it off: round 43's switch; greyed out, on, while the owner requires the strip —
                # round 44: both ways in tests/test_r44_games.py)
                if switch.has_attr("disabled"):
                    self.assertTrue(switch.has_attr("checked") and not switch.has_attr(":checked"))
                else:
                    self.assertEqual(switch[":checked"], "s.info")
                    self.assertIn("""@change="set('info', $event.target.checked)\"""", self.b["pages"][url])
                group = box.find_parent("fieldset")
                self.assertIn(self.s["crossword.g_puzzle"][L], group.legend.get_text())
                self.assertIs(switch.find_parent("fieldset"), group)
                ui = json.loads(soup.select_one("script#xw-data").string)["ui"]
                self.assertEqual(ui["room_info"], self.s["crossword.ui.room_info"][L])
                self.assertIn("{sheet}", ui["note_info"])

    def test_a_key_has_neither(self):
        """A key has no instructions, and no strip — unless the owner requires it on every printed page (round 44:
        settings.infoAlways; then where its puzzle has it: tests/test_r44_games.py, tests/browser/test_r44_games.py)."""
        js = (Path(__file__).resolve().parents[1] / "src" / "assets" / "js" / "crossword.js").read_text(encoding="utf-8")
        self.assertIn('strip: (kind === "puzzle" || this.s.infoAlways) && sh.plan.strip ? U.contactStrip(sh.lang, sh.plan.strip.box) : null', js)
        self.assertIn("strip = o.strip && p.strip ? o.strip : null", js)
        self.assertIn("if (!key) art._xwIntro = o.intro;", js)
        self.assertIn('if (s.info && !sh.plan.strip) out.push(this.ui("note_info", { sheet: n }));', js, "never left out without a word")


if __name__ == "__main__":
    unittest.main()
