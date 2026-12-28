"""Round 40 · the Prize Wheel (/games/prize-wheel/ and /es/games/prize-wheel/ — Committee › Games;
src/pages/games-prize-wheel.njk) — the offline checks: the wheel's logic run in Node.js and what a real build writes.
The ready-made prizes' file (content/games/prize-wheel.csv, its checker eleventy/filters/prize-wheel.js) has
tests/test_prize_wheel_csv.py; what a browser draws, spins, keeps offline and prints is
tests/browser/test_r40_prize_wheel.py.

src/assets/js/prize-wheel-core.js (window.GVWheel) in Node, in a vm context where games-core.js ran first — as the build
runs it (eleventy/game-cores.js gameCore):

  * Module      — the module's names; its plain-script syntax (an older phone runs it: no ?. or ??, no arrow
                  functions, no let / const) and its purity (no page, storage, network, clock or Math.random); the
                  build's sample runs this very file.
  * Spin        — the result is chosen FIRST with GVGames.unbiasedIndex, then the wheel lands INSIDE that segment and
                  at least EDGE of its width away from both its borders — for 2, 4 and 8 segments, from any rotation,
                  over many random sources (seeded streams of uint32s, and sources made of the extremes); the segment
                  under the pointer at the end (indexAt) is the chosen one; 5–7 whole turns, 4–6 s; the ease-out
                  curve and rotationAt start at the start and end at the end; pegsPassed counts the borders.
  * Fair        — every segment equally often: exactly, with a stub whose first value of each spin runs evenly over the
                  whole uint32 range; within a few percent over 24,000 spins of a seeded stream; the biased tail of
                  each draw that has one (the landing point, the turns, the time) thrown away and the next value
                  used; a source with nothing usable ends in an Error, never an endless loop.
  * Colors      — every colour of the palette carries its words at 4.5:1 or more (checked by the core — textOn,
                  colors — and here again with WCAG's formula in Python); neighbours always differ (the last and the
                  first too) for 2, 4 and 8; the ink saver is white with ink.
  * Labels      — fitLabel: 28 characters of every shape (one long word, many short ones, all wide letters, narrow
                  ones) fit every segment at the screen's floor (9 px on a 280 px wheel) and the paper's (9 pt), on
                  one line or two, never under the floor; the biggest size when there is room; and in the drawing
                  every label's box — the core's own width estimate — inside its segment: inside the circle, outside
                  the hub, between the segment's two borders; the estimate (textWidth) never narrower than the
                  site's bold font as Chrome draws it (INTER_700: measured) nor than other alphabets as Chrome draws
                  them (OTHER_700: Cyrillic, Greek, Chinese, Ŵ, Ǆ, Ⅷ …); the sizes tried a fixed grid — a floor under
                  the size that fits changes nothing (the build's sample is the browser's sheet).
  * Geometry    — the segments cover the circle with no gap (0 … 360), each path starts at the centre and its arc
                  ends on the circle at its borders; the drawing's nodes: the rotor (the segments, their words, a peg
                  at every border), the rim, the hub or the fastener's mark, the pointer and the cut circle when asked.
  * Settings    — normalize never throws on junk (and never reaches Object.prototype), always gives 2, 4 or 8 segments,
                  8 slots, known prizes or the visitor's words (28 characters at most), a title of 60 at most; the
                  ready-made wheel (defaults first, then the others, in the wheel's language); fill, shuffle (a
                  permutation of the n on the wheel, the rest kept); labels (the other language when a prize has none,
                  "Prize 5" for an empty one); a link gives the very same settings back (sound stays on the device) and
                  a hostile one never throws.
  * History     — every spin counted, not only the last 20 (240 spins say 240: history / record, kept as JSON and read
                  back; an older keeping — the list alone — counted from its list; more prizes than TALLY_MAX still in
                  the total); junk kept or added never becomes a spin (no blank line, no blank count) and a count
                  that does not hold is counted again from the list; addSpin keeps the last 20, newest first; counts
                  (most first, then the first drawn); resultText ("Candy!", "¡Dulces!", a label with its own "!" as it
                  is).
  * Plan        — every paper, orientation and format: 1 page (wheel, sign) or 2 (wheel + pointer); the wheel no wider
                  or taller than its room, its labels' floor 9 pt; the sign's words 9–60 pt and every prize on one line
                  within the page; the pointer and its stand inside their room.
  * Built       — both pages as the build writes them (from the fixture prizes, tests/fixtures/prize_wheel_csv/good.csv,
                  WHEEL_CSV — never the committee's file): the head, the breadcrumb Home › Games › Prize Wheel, the
                  menu marking Committee › Games, the four scripts in order and the one stylesheet, the games' words
                  (#gm-ui, #gm-sheet); #wheel-data holds exactly the build's prizes and the words; the markup-like prize
                  is words everywhere; the no-JS sample wheel is node for node the core's ready-made wheel in the page's
                  language as the browser prints it for a first visit (its own floor or the build's 34: the same
                  wheel), a Letter "Wheel" page that prints; the page in both search indexes, the sitemap and the hub.
  * Strings     — every word the page, the script and the sheets use is there in English AND Spanish; each script
                  word's {placeholders} are the ones it fills, and every script word is one it asks for; the AA wording
                  (nothing sold; La Viña first in Spanish); the brass fastener is "broche de dos patas" in Spanish,
                  never "broche de presión" (a snap).

The build: Eleventy with the site's own config and data, ONLY the hub, the wheel page, the search indexes and the
sitemap (a few seconds). Skipped without Node.js or the site's npm packages (npm ci); CI's tests job has both.

    python -m unittest tests.test_r40_prize_wheel -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import math
import random
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import ROOT, run_js  # noqa: E402

CORE = "src/assets/js/prize-wheel-core.js"
APP = ROOT / "src" / "assets" / "js" / "prize-wheel.js"
PAGE = ROOT / "src" / "pages" / "games-prize-wheel.njk"
FIXTURE = ROOT / "tests" / "fixtures" / "prize_wheel_csv" / "good.csv"
LANGS = ("en", "es")
WHEEL = {"en": "/games/prize-wheel/", "es": "/es/games/prize-wheel/"}
GAMES = {"en": "/games/", "es": "/es/games/"}
INDEX = {"en": "/search-index.json", "es": "/es/search-index.json"}
UINT32 = 2 ** 32
INK, WHITE = "#1d1a26", "#ffffff"
# the drawing (prize-wheel-core.js: C, R, HUB, LH)
C, R, HUB, LH = 500, 455, 62, 1.14

LOAD = r"""
import vm from "node:vm";
const vmctx = vm.createContext({ console });
vm.runInContext(fs.readFileSync("src/assets/js/games-core.js", "utf8"), vmctx, { filename: "games-core.js" });
vm.runInContext(fs.readFileSync("src/assets/js/prize-wheel-core.js", "utf8"), vmctx, { filename: "prize-wheel-core.js" });
const G = vmctx.GVGames, W = vmctx.GVWheel;
const plain = (v) => JSON.parse(JSON.stringify(v));
// a seeded stream of uint32s (mulberry32 from GVGames.rng)
const stream = (seed) => { const r = G.rng(seed); return () => Math.floor(r() * 4294967296); };
const polluted = () => Object.keys(Object.prototype).length + Object.keys(Array.prototype).length +
  vm.runInContext("Object.keys(Object.prototype).length + Object.keys(Array.prototype).length + (({}).polluted ? 1 : 0)", vmctx);
"""
# the ready-made prizes most checks use (the shape eleventy/filters/prize-wheel.js gives)
PRESETS = [
    {"id": "blind-date", "en": "Blind date with a Grapevine", "es": "Cita a ciegas con La Viña", "default": True},
    {"id": "candy", "en": "Candy", "es": "Dulces", "default": True},
    {"id": "only-en", "en": "Pen", "es": "", "default": True},
    {"id": "sticker", "en": "Sticker", "es": "Calcomanía", "default": False},
    {"id": "only-es", "en": "", "es": "¡Choca esos cinco!", "default": False},
    {"id": "bookmark", "en": "Bookmark", "es": "Separador", "default": True},
]


def core(case: unittest.TestCase, js: str, data=None):
    """Run `js` (it calls out(value)) with GVGames as G and GVWheel as W; returns the value."""
    return run_js(case, LOAD + js, data=data, needs_modules=False)


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def i18n() -> dict:
    out: dict = {}
    for f in sorted((ROOT / "src" / "_i18n").glob("*.json")):
        out.update(json.loads(read(f)))
    return out


def lum(hex_: str) -> float:
    def ch(c: int) -> float:
        x = c / 255
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    v = int(hex_.lstrip("#"), 16)
    return 0.2126 * ch((v >> 16) & 255) + 0.7152 * ch((v >> 8) & 255) + 0.0722 * ch(v & 255)


def contrast(a: str, b: str) -> float:
    x, y = lum(a), lum(b)
    return (max(x, y) + 0.05) / (min(x, y) + 0.05)


def angle_of(x: float, y: float) -> float:
    """A point's angle on the wheel: degrees clockwise from the top (the pointer), 0 … 360."""
    return math.degrees(math.atan2(x - C, -(y - C))) % 360


# ------------------------------------------------------------------------------------------------ the core
class Module(unittest.TestCase):
    API = ["VERSION", "LANGS", "SEGMENTS", "SLOTS", "LABEL_MAX", "TITLE_MAX", "MIN_PX", "MIN_PT", "HISTORY_MAX", "SPIN_MS",
           "TURNS", "EDGE", "UNITS", "FORMATS", "INKS", "INK", "WHITE", "AA_TEXT", "PALETTE", "GEOMETRY", "normalize",
           "defaultSlots", "fillFromPresets", "shuffleSlots", "labels", "titleText", "encode", "decode", "luminance",
           "contrast", "textOn", "colors", "textWidth", "fitLabel", "layout", "svg", "spin", "ease", "rotationAt",
           "indexAt", "pegsPassed", "addSpin", "history", "record", "counts", "resultText", "TALLY_MAX", "plan"]

    def test_the_module_and_its_plain_script(self):
        r = core(self, r"""
          const w = { GVGames: G };
          vm.runInContext(fs.readFileSync("src/assets/js/prize-wheel-core.js", "utf8"), vm.createContext({ window: w }));
          out({ keys: Object.keys(W), browser: Object.keys(w.GVWheel), segs: W.SEGMENTS, slots: W.SLOTS, max: W.LABEL_MAX,
                px: W.MIN_PX, pt: W.MIN_PT, hist: W.HISTORY_MAX, ms: W.SPIN_MS, turns: W.TURNS, units: W.UNITS,
                formats: W.FORMATS, inks: W.INKS, aa: W.AA_TEXT, edge: W.EDGE, version: W.VERSION, geo: plain(W.GEOMETRY) });""")
        self.assertEqual(r["keys"], self.API)
        self.assertEqual(r["browser"], self.API, "window.GVWheel in a browser")
        self.assertEqual((r["segs"], r["slots"], r["max"], r["px"], r["pt"], r["hist"]), ([2, 4, 8], 8, 28, 9, 9, 20))
        self.assertEqual((r["ms"], r["turns"], r["units"], r["aa"]), ([4000, 6000], [5, 7], 1000, 4.5))
        self.assertEqual((r["formats"], r["inks"]), (["wheel", "pointer", "sign"], ["color", "bw"]))
        self.assertGreater(r["edge"], 0.05)
        self.assertLess(r["edge"], 0.5)
        self.assertEqual((r["geo"]["c"], r["geo"]["r"], r["geo"]["hub"], r["geo"]["lh"]), (C, R, HUB, LH))
        self.assertRegex(r["version"], r"^\d+\.\d+\.\d+$")
        src = read(ROOT / CORE)
        code = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
        code = "\n".join(line.split("//")[0] for line in code.splitlines())
        self.assertNotRegex(code, r"\?\.[A-Za-z_(\[]|\?\?|^\s*(import|export)\s")
        for bad in ("=>", "let ", "const ", "class ", "async ", "document", "localStorage", "sessionStorage", "fetch(",
                    "navigator", "XMLHttpRequest", "indexedDB", "location", "Date.now", "new Date", "innerHTML", "eval(",
                    "Math.random", "crypto.", "performance"):
            self.assertNotIn(bad, code, bad)
        self.assertEqual(code.count("window"), 2, "only the last line's: window.GVWheel (globalThis in Node)")
        self.assertIn('typeof window !== "undefined" ? window : globalThis', code)

    def test_the_build_runs_this_very_file(self):
        f = read(ROOT / "eleventy" / "filters" / "prize-wheel.js")
        self.assertIn(f'gameCore("{CORE}", "GVWheel")', f)
        # and the page script runs on it: never a fair draw of its own
        app = read(APP)
        self.assertNotIn("Math.random", app)
        self.assertIn("U.randomUint32()", app)
        self.assertIn("W.spin(this.s.n, from, source)", app)


class Spin(unittest.TestCase):
    def test_the_wheel_lands_inside_the_chosen_segment(self):
        r = core(self, r"""
          const bad = [], seen = {};
          let checked = 0;
          // sources: seeded streams, and streams made of the extremes (0, the top of the range, the biased tails)
          const extremes = (vals) => { let i = 0; return () => vals[i++ % vals.length]; };
          const sources = [];
          for (let k = 0; k < 40; k++) sources.push(stream("wheel-" + k));
          sources.push(extremes([0]), extremes([4294967295, 0]), extremes([4294967295, 4294967295, 7, 3]),
                       extremes([2147483648, 1, 4294967295]), extremes([123456789, 4294967290, 99]));
          for (const n of [2, 4, 8]) {
            const span = 360 / n, edge = span * W.EDGE;
            for (const src of sources) {
              let from = 0;
              for (let k = 0; k < 60; k++) {
                const start = k % 7 === 0 ? from + 0.37 : from;
                const p = W.spin(n, start, src);
                const stop = ((p.to % 360) + 360) % 360;
                const a = ((360 - stop) % 360 + 360) % 360;            // the wheel's angle under the pointer
                const lo = p.index * span, hi = lo + span;
                checked++;
                seen[n + ":" + p.index] = 1;
                if (!(p.index >= 0 && p.index < n)) bad.push(["index", n, p.index]);
                if (W.indexAt(p.to, n) !== p.index) bad.push(["indexAt", n, p.index, p.to]);
                if (!(a >= lo + edge - 1e-6 && a <= hi - edge + 1e-6)) bad.push(["border", n, p.index, a]);
                if (Math.abs(a - p.angle) > 1e-6 && Math.abs(a - p.angle) < 360 - 1e-6) bad.push(["angle", a, p.angle]);
                if (!(p.to > start)) bad.push(["forward", start, p.to]);
                const turns = (p.to - start) / 360;
                if (!(turns >= p.turns && turns < p.turns + 1)) bad.push(["turns", turns, p.turns]);
                if (!(p.turns >= 5 && p.turns <= 7 && p.ms >= 4000 && p.ms <= 6000)) bad.push(["time", p.turns, p.ms]);
                if (Math.abs(W.rotationAt(p, start, 0) - start) > 1e-9 || Math.abs(W.rotationAt(p, start, p.ms) - p.to) > 1e-9 ||
                    Math.abs(W.rotationAt(p, start, p.ms * 3) - p.to) > 1e-9) bad.push(["rotationAt", start, p.to]);
                from = stop;
              }
            }
          }
          out({ bad: bad.slice(0, 10), checked, seen: Object.keys(seen).length });""")
        self.assertEqual(r["bad"], [])
        self.assertEqual(r["checked"], 3 * 45 * 60)
        self.assertEqual(r["seen"], 14, "every segment of every wheel came up")

    def test_the_ease_and_the_pegs(self):
        r = core(self, r"""
          const xs = []; for (let i = 0; i <= 100; i++) xs.push(W.ease(i / 100));
          out({ xs, below: W.ease(-1), above: W.ease(2), pegs: [W.pegsPassed(0, 44.9, 8), W.pegsPassed(0, 45, 8), W.pegsPassed(10, 370, 8),
                W.pegsPassed(170, 190, 2), W.pegsPassed(-10, 10, 4), W.pegsPassed(0, 3600, 4)],
                at: [W.indexAt(0, 8), W.indexAt(-1, 8), W.indexAt(1, 8), W.indexAt(-46, 8), W.indexAt(180, 2), W.indexAt(-179, 2),
                     W.indexAt(720.5, 4), W.indexAt(-90.5, 4)] });""")
        self.assertEqual((r["xs"][0], r["xs"][-1], r["below"], r["above"]), (0, 1, 0, 1))
        self.assertTrue(all(b >= a for a, b in zip(r["xs"], r["xs"][1:])), "never goes back")
        self.assertGreater(r["xs"][25], 0.6, "fast at first (an ease-out)")
        self.assertEqual(r["pegs"], [0, 1, 8, 1, 1, 40])
        # rotation 0: the top of the wheel (angle 0) under the pointer; turned 1° clockwise: the last segment's end
        self.assertEqual(r["at"], [0, 0, 7, 1, 1, 0, 3, 1])


class Fair(unittest.TestCase):
    def test_every_segment_equally_often(self):
        r = core(self, r"""
          const res = {};
          for (const n of [2, 4, 8]) {
            // exactly: the first value of each spin runs evenly over the uint32 range (the rest 0)
            const exact = new Array(n).fill(0);
            for (let k = 0; k < 1024; k++) {
              const vals = [k * 4194304 + k, 0, 0, 0]; let i = 0;
              exact[W.spin(n, 0, () => vals[i++]).index]++;
            }
            // a seeded stream: 24,000 spins
            const counts = new Array(n).fill(0), src = stream("fair-" + n);
            for (let k = 0; k < 24000; k++) counts[W.spin(n, k, src).index]++;
            res[n] = { exact, counts };
          }
          out(res);""")
        for n in (2, 4, 8):
            with self.subTest(n=n):
                self.assertEqual(r[str(n)]["exact"], [1024 // n] * n)
                counts = r[str(n)]["counts"]
                expect = 24000 / n
                chi = sum((c - expect) ** 2 / expect for c in counts)
                self.assertLess(chi, {2: 15.1, 4: 21.1, 8: 26.1}[n], f"chi-square {chi:.1f} for {counts} (p < 0.0001)")

    def test_the_biased_tails_are_thrown_away(self):
        r = core(self, r"""
          const T = 4294967296;
          const run = (vals, n) => { let i = 0; const used = []; const p = W.spin(n, 0, () => { used.push(i); return vals[i++]; }); return { p: plain(p), draws: used.length }; };
          // the landing point's draw (10,001 places): its tail starts at 2^32 − (2^32 mod 10001)
          const tailAngle = T - (T % 10001);
          const a = run([5, tailAngle, 0, 0, 0], 8), b = run([5, 0, 0, 0], 8);
          // the turns (3 choices: the tail is 2^32 − 1) and the time (2,001 choices)
          const c = run([5, 0, T - 1, 2, 0], 8), d = run([5, 0, 2, 0], 8);
          const tailMs = T - (T % 2001);
          const e = run([5, 0, 0, tailMs, T - 2, 7], 8);
          // junk is skipped too; a source with nothing usable ends in an Error
          const f = run([NaN, -1, 1.5, T, "7", 6, 0, 0, 0], 8);
          let threw = "";
          try { W.spin(8, 0, () => NaN); } catch (err) { threw = String(err.message); }
          // 2, 4 and 8 divide 2^32: no value of the result's own draw is thrown away (the top one is the last segment)
          const top = [2, 4, 8].map((n) => run([T - 1, 0, 0, 0], n).p.index);
          out({ a, b, c, d, e, f, threw, top, tailAngle });""")
        self.assertEqual(r["a"]["draws"], 5, "the tail value drawn again")
        self.assertEqual(r["a"]["p"], r["b"]["p"], "and the next value used")
        self.assertEqual(r["c"]["draws"], 5)
        self.assertEqual(r["c"]["p"]["turns"], 7)
        self.assertEqual(r["c"]["p"], r["d"]["p"])
        self.assertEqual(r["e"]["draws"], 6)
        self.assertEqual(r["e"]["p"]["ms"], 4007, "both values of the tail thrown away (2^32 − 2 is in it too), 7 used")
        self.assertEqual((r["f"]["p"]["index"], r["f"]["draws"]), (6 % 8, 9))
        self.assertIn("no usable number", r["threw"])
        self.assertEqual(r["top"], [1, 3, 7])


class Colors(unittest.TestCase):
    def test_every_colour_reads_at_aa(self):
        r = core(self, r"""
          out({ palette: plain(W.PALETTE), sets: [2, 4, 8].map((n) => plain(W.colors(n, "color"))), bw: plain(W.colors(8, "bw")),
                on: plain(W.PALETTE.map((c) => W.textOn(c.fill))), c: [W.contrast("#000000", "#ffffff"), W.contrast("#777777", "#777777")],
                grey: plain(W.textOn("#767676")), mid: plain(W.textOn("#7f7f7f")) });""")
        self.assertEqual([c["name"] for c in r["palette"]], ["grape", "gold", "blue", "peach", "vine", "mint", "amber", "lilac"])
        self.assertAlmostEqual(r["c"][0], 21, places=6)
        self.assertAlmostEqual(r["c"][1], 1, places=6)
        for c, on in zip(r["palette"], r["on"]):
            with self.subTest(colour=c["name"]):
                best = max((WHITE, INK), key=lambda t: contrast(c["fill"], t))
                self.assertEqual(on["color"], best)
                self.assertAlmostEqual(on["ratio"], round(contrast(c["fill"], best), 2), places=2)
                self.assertGreaterEqual(contrast(c["fill"], on["color"]), 4.5)
                self.assertTrue(on["ok"])
        for n, cols in zip((2, 4, 8), r["sets"]):
            with self.subTest(n=n):
                self.assertEqual(len(cols), n)
                for i, col in enumerate(cols):
                    self.assertGreaterEqual(contrast(col["fill"], col["text"]), 4.5)
                    self.assertNotEqual(col["fill"], cols[(i + 1) % n]["fill"], "neighbours differ (the last and the first too)")
                self.assertEqual([c["fill"] for c in cols], [c["fill"] for c in r["palette"][:n]])
        self.assertEqual({(c["fill"], c["text"]) for c in r["bw"]}, {(WHITE, INK)})
        # a grey that reads at 4.5 with neither: the core says so (it is never in the palette)
        self.assertFalse(r["mid"]["ok"])


# 28 characters (and fewer) as people write prizes: words, one long word, capitals, accents and Ñ, digits
LABELS_28 = ["Abcdefghijklmnopqrstuvwxyzab", "iiiiiiiiiiiiiiiiiiiiiiiiiiii", "A b c d e f g h i j k l m no",
             "Blind date with a Grapevine", "Cuenta tu historia favorita", "Tarjeta de la Cita Diaria", "¡Choca esos cinco!",
             "ÑÁÉÍÓÚÜ ñáéíóúü 1234567890 x", "Candy", "X", "Revista La Viña", "Nombra un libro de La Viña",
             "GRAPEVINE BOOK AND MAGAZINE", "Calcomanía y separador ya", "One free spin for a newcomer"[:28]]
# … and the widest letters only: they fit on paper, but not on a 280 px phone (two lines at the floor are too long)
WIDE_28 = ["WWWWWWWWWWWWWWWWWWWWWWWWWWWW", "MMMMMMMMMMMMMM MMMMMMMMMMMMM", "WWWWWWW WWWWWWW WWWWWWW WWWW"]
FLOORS_JS = """const floors = { phone: W.MIN_PX * W.UNITS / 280,
  paper: W.plan(W.normalize({ paper: "a4", orient: "landscape" }, {}), ["x"]).pages[0].minFont };"""


# The site's bold sans (Inter Variable at 700) as Chrome draws it, in ems — measured on the built page in round 40 (a
# character between two x's, less "xx"; a word whole; the widest of getBBox and getComputedTextLength): the widest
# character of each of charWidth's classes and their neighbours, digits, quotes, symbols, an emoji, and words whose
# letters are the round ones (b d g h n p q u). The printed wheel and the sign are fitted on GVWheel.textWidth alone,
# so it must never be narrower than these (a new font or weight: measure again).
INTER_700 = {
    "W": 1.038, "Æ": 1.022, "Œ": 1.018, "@": 1.016, "%": 1.016, "…": 1.002, "—": 1.0, "œ": 0.948, "M": 0.932, "m": 0.913,
    "æ": 0.908, "w": 0.85, "Q": 0.777, "O": 0.77, "Ó": 0.77, "N": 0.762, "Ñ": 0.762, "G": 0.75, "A": 0.747, "H": 0.747,
    "V": 0.747, "Á": 0.747, "C": 0.74, "X": 0.738, "U": 0.732, "Ú": 0.732, "Ü": 0.732, "Y": 0.731, "D": 0.722, "K": 0.719,
    "Z": 0.664, "B": 0.662, "R": 0.657, "S": 0.655, "P": 0.648, "E": 0.607, "É": 0.607, "T": 0.604, "F": 0.587,
    "L": 0.565, "J": 0.584, "I": 0.281, "Í": 0.281,
    "n": 0.623, "u": 0.623, "h": 0.623, "ñ": 0.623, "ú": 0.623, "ü": 0.623, "g": 0.612, "b": 0.61, "d": 0.61, "p": 0.61,
    "q": 0.61, "y": 0.602, "v": 0.6, "k": 0.58, "x": 0.58, "a": 0.578, "á": 0.578, "o": 0.573, "ó": 0.573, "z": 0.573,
    "s": 0.56, "e": 0.556, "é": 0.556, "c": 0.548, "r": 0.423, "f": 0.412, "t": 0.38, "i": 0.271, "í": 0.271, "l": 0.271,
    "0": 0.674, "4": 0.676, "8": 0.651, "6": 0.649, "9": 0.649, "3": 0.645, "2": 0.63, "5": 0.622, "1": 0.431,
    "\"": 0.552, "“": 0.54, "”": 0.532, "-": 0.423, "/": 0.388, "(": 0.377, "`": 0.365, ";": 0.343, "'": 0.339,
    "!": 0.338, "¡": 0.338, ".": 0.334, ",": 0.334, ":": 0.334, "’": 0.311, " ": 0.237, "&": 0.672, "ß": 0.657,
    "#": 0.649, "?": 0.56, "¿": 0.56, "–": 0.5, "★": 0.833, "✓": 0.749, "❤": 0.972, "🍬": 1.373, "📖": 1.373,
}
INTER_700_WORDS = {
    "Candy": 3.19, "doughnut": 4.732, "Good book": 5.281, "Cuaderno pequeño": 9.366, "bdghnopqu bdghnopqu bdghnop": 16.123,
    "Name a Grapevine book": 11.607, "¡Choca esos cinco!": 9.316, "Grapevine magazine": 10.026, "Agradece a un servidor": 11.376,
    "Abcdefghijklmnopqrstuvwxyzab": 15.996,
}


# Other alphabets and symbols as Chrome on Windows draws them in the labels' font (round 40, in ems: a character between
# two x's, less "xx" — the site's font has none of them: the system's fallback fonts). The core counts every one at
# least this wide (charWidth: past Latin a capital 1.2, else 1.0; Chinese, Japanese, Korean 1.1; the roman numerals
# 1.9; DŽ-like letters 1.45). A rarer one wider still (Ѿ 1.294) is made smaller by the page's own measuring, on the
# screen and on paper (tests/browser/test_r40_prize_wheel.py Print: other alphabets).
OTHER_700 = {
    "Ж": 0.914, "Д": 0.72, "Ш": 1.016, "Щ": 1.03, "Ю": 1.042, "ж": 0.717, "щ": 0.853, "Ŵ": 0.954, "ŵ": 0.786, "Ǆ": 1.347,
    "ǅ": 1.235, "ǆ": 1.123, "Ǳ": 1.347, "Ǉ": 1.18, "Ǌ": 1.292, "Ĳ": 0.793, "Ǣ": 1.022, "Ǽ": 1.011, "抽": 1.0, "奖": 1.0,
    "가": 1.0, "あ": 1.0, "Ⅷ": 1.859, "Ⅻ": 1.488, "Ω": 0.811, "Σ": 0.607, "ω": 0.854, "ש": 0.723, "ع": 0.547, "ก": 0.68,
    "€": 0.684, "™": 0.64, "Ｗ": 1.0, "ꙮ": 0.943, "Ꮚ": 1.127, "Ɱ": 0.842, "ɯ": 0.899, "ʬ": 0.539, "ϴ": 0.786, "Ꙍ": 1.152,
}


class Labels(unittest.TestCase):
    def test_other_alphabets_never_narrower_than_chrome_draws_them(self):
        # (WHL review R6: Cyrillic, CJK, Ŵ, Ǆ, Ⅷ were counted as 0.72-0.79 em and stuck out of the printed wheel)
        r = core(self, "out(Object.fromEntries(input.map((t) => [t, W.textWidth(t)])));", data=list(OTHER_700))
        for ch, real in OTHER_700.items():
            with self.subTest(ch=ch):
                self.assertGreaterEqual(r[ch], real)


    def test_the_estimate_is_never_narrower_than_the_font(self):
        r = core(self, "out(Object.fromEntries(input.map((t) => [t, W.textWidth(t)])));",
                 data=[*INTER_700, *INTER_700_WORDS])
        for text, real in {**INTER_700, **INTER_700_WORDS}.items():
            with self.subTest(text=text):
                self.assertGreaterEqual(r[text], real, "the core's estimate is at least the real width")
                # … and a word not far over it (12 % at most: the words as big as they can be)
                if len(text) > 1:
                    self.assertLessEqual(r[text], real * 1.12)
        # an emoji (two UTF-16 halves) is one character of its width, not two
        self.assertAlmostEqual(r["🍬"], 1.4)

    def test_28_characters_fit_every_segment_at_the_floor(self):
        r = core(self, FLOORS_JS + r"""
          const res = [];
          for (const n of [2, 4, 8]) for (const t of input.labels.concat(input.wide)) for (const [k, f] of Object.entries(floors)) {
            res.push({ n, t, k, f, fit: plain(W.fitLabel(t, { n, minFont: f })) });
          }
          // room to spare: the biggest size
          const big = plain(W.fitLabel("Candy", { n: 2, minFont: 20 }));
          out({ res, big, maxFont: W.GEOMETRY.maxFont, short: plain(W.fitLabel("", { n: 8, minFont: 30 })) });""",
                 data={"labels": LABELS_28, "wide": WIDE_28})
        for x in r["res"]:
            with self.subTest(n=x["n"], words=x["t"], floor=x["k"]):
                fit = x["fit"]
                self.assertGreaterEqual(fit["font"], round(x["f"], 2) - 0.01, "never under the floor")
                self.assertIn(len(fit["lines"]), (1, 2))
                self.assertEqual((" " if " " in x["t"] else "").join(fit["lines"]), x["t"], "the words kept, in order")
                # fits says the truth (the page asks for shorter words under a prize that does not fit)
                self.assertEqual(fit["fits"], fit["w"] <= fit["to"] - fit["from"] + 0.01)
                if x["t"] in WIDE_28 and x["k"] == "phone":
                    self.assertFalse(fit["fits"], "the widest letters on a phone: two lines at the floor, said not to fit")
                    self.assertEqual((len(fit["lines"]), fit["font"]), (2, round(x["f"], 2)))
                    continue
                self.assertTrue(fit["fits"])
        self.assertEqual(r["big"]["font"], r["maxFont"]["2"])
        self.assertEqual(r["big"]["lines"], ["Candy"])
        self.assertEqual(r["short"]["lines"], ["?"])

    def test_a_floor_under_the_size_that_fits_changes_nothing(self):
        # the sizes tried are a fixed grid (FIT_STEP), never a step worked out from the floor: the build's sample (floor
        # 34) and the browser's sheet (the page's floor, 16.43 on Letter) draw the very same label (WHL review R4)
        r = core(self, FLOORS_JS + r"""
          const res = [];
          for (const n of [2, 4, 8]) for (const t of input) {
            const low = plain(W.fitLabel(t, { n, minFont: 9 }));
            for (const f of [floors.phone, floors.paper, 16.43, 34, low.font - 0.01]) if (f <= low.font)
              res.push({ n, t, f, low, other: plain(W.fitLabel(t, { n, minFont: f })) });
          }
          out(res);""", data=LABELS_28 + ["Blind date with a Grapevine", "Cita a ciegas con La Viña", "Candy"])
        self.assertGreater(len(r), 50)
        for x in r:
            with self.subTest(n=x["n"], words=x["t"], floor=x["f"]):
                self.assertEqual(x["other"], x["low"])

    def test_every_label_box_inside_its_segment(self):
        r = core(self, r"""
          const res = [];
          for (const n of [2, 4, 8]) for (const f of [W.MIN_PX * W.UNITS / 280, 16.43, 12]) {
            const s = W.normalize({ n, slots: input.labels.slice(0, 8).map((t) => ({ p: "", t })) }, {});
            const lay = plain(W.layout(s, W.labels(s, [], {}), { minFont: f }));
            res.push({ n, f, segs: lay.segments });
          }
          out(res);""", data={"labels": LABELS_28})
        for case in r:
            n, segs = case["n"], case["segs"]
            for sg in segs:
                lb = sg["label"]
                with self.subTest(n=n, floor=case["f"], words=lb["lines"]):
                    self.assertTrue(lb["fits"])
                    half_h = lb["font"] * LH / 2
                    ys = [lb["ys"][0] - half_h, lb["ys"][-1] + half_h]
                    th = math.radians(lb["rotate"])
                    for x0 in (lb["x"] - lb["w"] / 2, lb["x"] + lb["w"] / 2):
                        for y0 in ys:
                            px = C + x0 * math.cos(th) - y0 * math.sin(th)
                            py = C + x0 * math.sin(th) + y0 * math.cos(th)
                            d = math.hypot(px - C, py - C)
                            self.assertLessEqual(d, R + 0.01, "inside the circle")
                            self.assertGreaterEqual(d, HUB, "outside the hub")
                            a = angle_of(px, py)
                            if sg["a1"] >= 360 and a < sg["a0"]:
                                a += 360
                            self.assertGreaterEqual(a, sg["a0"] - 0.01, "after the segment's first border")
                            self.assertLessEqual(a, sg["a1"] + 0.01, "before its second border")


class Geometry(unittest.TestCase):
    def test_the_segments_and_the_drawing(self):
        r = core(self, r"""
          const res = {};
          for (const n of [2, 4, 8]) {
            const s = W.normalize({ n }, { presets: input.presets });
            const lay = plain(W.layout(s, W.labels(s, input.presets, {}), { minFont: 20 }));
            res[n] = { lay, screen: plain(W.svg(lay, { pointer: true, hub: "hub" })), paper: plain(W.svg(lay, { hub: "mark", cut: true })) };
          }
          out(res);""", data={"presets": PRESETS})
        for n in (2, 4, 8):
            with self.subTest(n=n):
                segs = r[str(n)]["lay"]["segments"]
                self.assertEqual([(s["a0"], s["a1"]) for s in segs], [(round(i * 360 / n, 2), round((i + 1) * 360 / n, 2)) for i in range(n)])
                for s in segs:
                    m = re.fullmatch(r"M500 500L([\d.]+) ([\d.]+)A455 455 0 0 1 ([\d.]+) ([\d.]+)Z", s["path"])
                    self.assertIsNotNone(m, s["path"])
                    x0, y0, x1, y1 = map(float, m.groups())
                    for (x, y), a in (((x0, y0), s["a0"]), ((x1, y1), s["a1"])):
                        self.assertAlmostEqual(math.hypot(x - C, y - C), R, delta=0.02)
                        self.assertAlmostEqual(angle_of(x, y), a % 360, delta=0.01)
                    self.assertAlmostEqual(s["mid"], (s["a0"] + s["a1"]) / 2, delta=0.01)
                screen, paper = r[str(n)]["screen"], r[str(n)]["paper"]
                tags = [nd["a"].get("class") for nd in screen["nodes"]]
                self.assertEqual(tags, ["whl-rim", "whl-rotor", "whl-hub", "whl-hub-dot", "whl-pointer"])
                rotor = screen["nodes"][1]
                self.assertEqual(rotor["a"]["transform"], "rotate(0 500 500)")
                kinds = [k["a"]["class"] for k in rotor["kids"]]
                self.assertEqual(kinds, ["whl-seg"] * n + ["whl-label"] * n + ["whl-peg"] * n)
                self.assertEqual(screen["viewBox"], "0 -10 1000 1010")
                self.assertEqual([nd["a"].get("class") for nd in paper["nodes"]], ["whl-cut", "whl-rim", "whl-rotor", "whl-mark", "whl-mark"])
                self.assertEqual(paper["viewBox"], "0 0 1000 1000")
                pointer = screen["nodes"][-1]["a"]["d"]
                tip = re.search(r"L500 ([\d.]+)Z$", pointer)
                self.assertGreater(float(tip.group(1)), C - R, "the pointer's tip reaches into the wheel")
                words = [" ".join(t["text"] for t in k["kids"]) for k in rotor["kids"] if k["a"]["class"] == "whl-label"]
                self.assertEqual(words[:2], ["Blind date with a Grapevine", "Candy"])


HOSTILE = [None, 0, "x", [], True, {"n": "8"}, {"n": 3}, {"n": 1e9}, {"n": "4"}, {"slots": "x"},
           {"slots": [None, 1, "a", {"p": "nope"}, {"p": "candy", "t": "ignored"}, {"p": "", "t": "x" * 100},
                      {"p": {}, "t": []}, {"t": "ctrl" + chr(0) + chr(10) + "x"}, {"p": "candy"}, {"p": "sticker"}]},
           {"lang": "fr"}, {"lang": "es", "title": "t" * 200}, {"ink": "neon", "fmt": 5, "paper": "a3", "orient": "up"},
           {"sound": "yes"}, {"sound": "1"}, {"__proto__": {"polluted": 1}, "n": 2}, {"constructor": {"prototype": {"x": 1}}},
           {"slots": [{"p": "__proto__"}, {"p": "toString"}, {"p": "constructor", "t": "x"}]}]


class Settings(unittest.TestCase):
    def test_normalize_never_throws_and_is_always_safe(self):
        r = core(self, r"""
          const res = [];
          for (const raw of input.hostile) {
            for (const lang of ["en", "es", "fr", undefined]) {
              const s = plain(W.normalize(raw === null ? null : JSON.parse(JSON.stringify(raw)), { presets: input.presets, lang }));
              res.push(s);
            }
          }
          out({ res, polluted: polluted(), keys: Object.keys(W.normalize({}, {})) });""", data={"hostile": HOSTILE, "presets": PRESETS})
        ids = {p["id"] for p in PRESETS}
        self.assertEqual(r["polluted"], 0)
        self.assertEqual(r["keys"], ["v", "lang", "n", "slots", "title", "ink", "sound", "fmt", "info", "paper", "orient"])
        for s in r["res"]:
            with self.subTest(settings=str(s)[:120]):
                self.assertIn(s["n"], (2, 4, 8))
                self.assertIn(s["lang"], LANGS)
                self.assertEqual(len(s["slots"]), 8)
                for sl in s["slots"]:
                    self.assertEqual(list(sl), ["p", "t"])
                    self.assertTrue(sl["p"] in ids or sl["p"] == "")
                    self.assertLessEqual(len(sl["t"]), 28)
                    self.assertEqual(sl["t"] if sl["p"] else "", "", "a ready-made prize keeps no words of its own")
                    self.assertNotRegex(sl["t"], r"[\x00-\x1f\x7f]")
                self.assertLessEqual(len(s["title"]), 60)
                self.assertIn(s["ink"], ("color", "bw"))
                self.assertIn(s["fmt"], ("wheel", "pointer", "sign"))
                self.assertIn(s["paper"], ("letter", "a4"))
                self.assertIn(s["orient"], ("portrait", "landscape"))
                self.assertIsInstance(s["sound"], bool)

    def test_the_ready_made_wheel_fill_shuffle_and_labels(self):
        r = core(self, r"""
          const P = input.presets;
          const en = W.normalize({}, { presets: P, lang: "en" }), es = W.normalize({}, { presets: P, lang: "es" });
          const mine = W.normalize({ n: 4, slots: [{ p: "", t: "  My  prize  " }, { p: "", t: "" }, { p: "only-en" }, { p: "sticker" }] }, { presets: P, lang: "es" });
          const shuffled = [];
          for (let k = 0; k < 30; k++) shuffled.push(plain(W.shuffleSlots(en, stream("sh-" + k)).slots));
          out({ en: plain(en), es: plain(es), mine: plain(mine), filled: plain(W.fillFromPresets(mine, P)),
                labels: W.labels(mine, P, { prize: "Premio {n}" }), title: [W.titleText(mine, { title: "¡Gira!" }), W.titleText({ title: "  Hi  there " }, { title: "x" })],
                shuffled, n2: plain(W.shuffleSlots(W.normalize({ n: 2 }, { presets: P }), stream("x")).slots) });""", data={"presets": PRESETS})
        self.assertEqual([s["p"] for s in r["en"]["slots"]], ["blind-date", "candy", "only-en", "bookmark", "sticker", "", "", ""],
                         "the default prizes first, then the others — only those in English")
        self.assertEqual([s["p"] for s in r["es"]["slots"]], ["blind-date", "candy", "bookmark", "sticker", "only-es", "", "", ""])
        self.assertEqual((r["en"]["n"], r["en"]["lang"], r["es"]["lang"]), (8, "en", "es"))
        self.assertEqual(r["mine"]["slots"][0], {"p": "", "t": "  My  prize  "}, "typed words kept as typed (a box being typed in)")
        self.assertEqual(r["labels"], ["My prize", "Premio 2", "Pen", "Calcomanía"], "one line; Prize n; the other language")
        self.assertEqual(r["filled"]["slots"], r["es"]["slots"])
        self.assertEqual(r["title"], ["¡Gira!", "Hi there"])
        first4 = sorted(s["p"] for s in r["en"]["slots"])
        orders = set()
        for sl in r["shuffled"]:
            self.assertEqual(sorted(s["p"] for s in sl), first4, "a permutation of the prizes on the wheel")
            orders.add(tuple(s["p"] for s in sl))
        self.assertGreater(len(orders), 20)
        self.assertEqual([s["p"] for s in r["n2"][2:]], [s["p"] for s in r["en"]["slots"][2:]], "the slots off the wheel kept")

    def test_a_link_gives_the_same_settings_back(self):
        r = core(self, r"""
          const P = input.presets, ids = ["", ...P.map((p) => p.id)];
          const rand = G.rng("links"), bad = [];
          const pick = (a) => a[Math.floor(rand() * a.length)];
          const words = ["Café, té & más", "100% free?", "a=b&c", "#1 prize", "emoji 🍬🙂", "Ñandú", "  spaced  ", "x".repeat(28)];
          for (let k = 0; k < 300; k++) {
            const raw = { lang: pick(["en", "es"]), n: pick([2, 4, 8]), title: pick(["", "Spin it, friend!", "¿Qué tal? 50/50 & more"]),
                          ink: pick(["color", "bw"]), fmt: pick(["wheel", "pointer", "sign"]), paper: pick(["letter", "a4"]),
                          orient: pick(["portrait", "landscape"]), sound: pick([true, false]), info: pick([true, false]), slots: [] };
            for (let i = 0; i < 8; i++) { const p = pick(ids); raw.slots.push(p ? { p, t: "" } : { p: "", t: pick(words) }); }
            const s = W.normalize(raw, { presets: P, lang: "en" });
            const back = W.decode(W.encode(s), { presets: P, lang: pick(["en", "es"]) });
            const want = plain(s); want.sound = false;
            // (only the n slots on the wheel travel; the others come back as the ready-made wheel's)
            const got = plain(back);
            got.slots = got.slots.slice(0, s.n); want.slots = want.slots.slice(0, s.n);
            if (JSON.stringify(got) !== JSON.stringify(want)) bad.push({ hash: W.encode(s), want, got });
          }
          const hostile = ["", "#", "#main", "#%", "#n=%E0%A4%A", "#p=" + ",".repeat(5000), "#__proto__=1&n=2", "#n=2&p=candy",
                           "#t=a,b", "#lang=xx", "#" + "a=1&".repeat(500), "#p=%2C%2C,candy", "#n=4&p=nope,candy&t=x,y"];
          const h = hostile.map((x) => { try { const d = W.decode(x, { presets: P, lang: "es" }); return d ? plain(d) : null; } catch (e) { return "threw " + e.message; } });
          out({ bad: bad.slice(0, 3), h, polluted: polluted(), sample: W.encode(W.normalize({ n: 2, slots: [{ p: "candy" }, { p: "", t: "Café, té" }] }, { presets: P })) });""",
                 data={"presets": PRESETS})
        self.assertEqual(r["bad"], [])
        self.assertEqual(r["polluted"], 0)
        self.assertEqual(r["sample"], "#lang=en&n=2&p=candy,&t=,Caf%C3%A9%2C%20t%C3%A9&ink=color&fmt=wheel&paper=letter&orient=portrait")
        for x in r["h"]:
            self.assertFalse(isinstance(x, str), x)
        self.assertIsNone(r["h"][0])
        self.assertIsNone(r["h"][2], "a skip link's #main is no link")
        self.assertEqual(r["h"][7]["n"], 2)
        self.assertEqual([s["p"] for s in r["h"][7]["slots"][:2]], ["candy", "candy"], "one prize in the link: the rest ready-made")
        self.assertEqual(r["h"][12]["slots"][0]["p"], "blind-date", "an id the file no longer has: the ready-made slot")
        self.assertEqual(r["h"][12]["slots"][1]["p"], "candy")


class History(unittest.TestCase):
    def test_every_spin_counted_not_only_the_last_20(self):
        # 240 spins (WHL review W-UX-2: "20 spins" after 240): the total and each prize's count are every spin's, the
        # list the last 20; kept as JSON and read back, the same
        r = core(self, r"""
          const seq = ["Candy", "Pen", "Candy", "Sticker", "Bookmark", "Candy", "Pen", "La Viña magazine"];
          let h = W.history(null);
          const empty = plain(h);
          const want = {};
          for (let k = 0; k < 240; k++) { const label = seq[(k * 7 + (k >> 3)) % seq.length]; want[label] = (want[label] || 0) + 1;
                                          h = W.history(JSON.parse(JSON.stringify(W.record(h, { label, i: k % 8 })))); }
          out({ empty, h: plain(h), counts: plain(W.counts(h)), want,
                // an older keeping (the list alone) is counted from its list
                old: plain(W.history([{ label: "Pen", i: 1 }, { label: "Candy", i: 0 }, { label: "Pen", i: 1 }])),
                // more prizes than TALLY_MAX: the total still counts them
                many: (() => { let x = W.history(null); for (let k = 0; k < W.TALLY_MAX + 5; k++) x = W.record(x, { label: "P" + k, i: 0 });
                               return { total: x.total, by: x.by.length, last: x.last.length, again: W.history(plain(x)).total }; })(),
                max: W.TALLY_MAX });""")
        self.assertEqual(r["empty"], {"last": [], "total": 0, "by": []})
        h = r["h"]
        self.assertEqual(h["total"], 240)
        self.assertEqual(len(h["last"]), 20)
        self.assertEqual({c["label"]: c["n"] for c in h["by"]}, r["want"])
        self.assertEqual(sum(c["n"] for c in r["counts"]), 240)
        ns = [c["n"] for c in r["counts"]]
        self.assertEqual(ns, sorted(ns, reverse=True), "most first")
        self.assertEqual(r["old"], {"last": [{"label": "Pen", "i": 1}, {"label": "Candy", "i": 0}, {"label": "Pen", "i": 1}], "total": 3,
                                    "by": [{"label": "Pen", "n": 2}, {"label": "Candy", "n": 1}]})
        self.assertEqual(r["many"], {"total": r["max"] + 5, "by": r["max"], "last": 20, "again": r["max"] + 5})

    def test_junk_never_becomes_a_spin(self):
        # (WHL review R5: kept junk was a blank-labelled spin in the list and the counts)
        r = core(self, r"""
          const junk = [null, 1, "x", [], true, {}, { label: 5 }, { label: "" }, { label: "   " }, { label: "\u0000\u0007" },
                        { label: ["Candy"] }, { i: 3 }];
          const list = [{ label: "Candy", i: 99 }, { label: "Pen", i: -1 }, { label: "Sticker", i: 2.5 }, { label: "Bookmark", i: "3" }];
          out({ added: junk.map((e) => plain(W.addSpin(list, e))),
                kept: plain(W.history(junk.concat(list))),
                hostile: [null, 0, "x", [], { last: "x", total: "9", by: "x" }, { last: junk, total: 1e12, by: junk },
                          { last: list, total: 2, by: [{ label: "Candy", n: 5 }] }, { last: [], total: 3, by: [{ label: "", n: 3 }] },
                          { last: [], total: 4, by: [{ label: "Candy", n: 2 }, { label: "Candy", n: 2 }] },
                          { last: [], total: 5, by: [{ label: "Candy", n: 2.5 }, { label: "Pen", n: -1 }] }].map((x) => plain(W.history(x))),
                recorded: junk.map((e) => plain(W.record({ last: list, total: 9, by: [{ label: "Candy", n: 9 }] }, e))),
                counts: plain(W.counts([null, { label: "" }, { label: 5 }, { label: "Candy" }])),
                polluted: polluted() });""")
        clean = [{"label": "Candy", "i": 0}, {"label": "Pen", "i": 0}, {"label": "Sticker", "i": 0}, {"label": "Bookmark", "i": 3}]
        for k, a in enumerate(r["added"]):
            with self.subTest(junk=k):
                self.assertEqual(a, clean, "the list unchanged (its own entries made safe)")
        self.assertEqual(r["kept"]["last"], clean)
        self.assertEqual(r["kept"]["total"], 4)
        for k, x in enumerate(r["hostile"]):
            with self.subTest(hostile=k):
                self.assertEqual(set(x), {"last", "total", "by"})
                self.assertTrue(all(e["label"].strip() for e in x["last"]), "never a blank spin")
                self.assertTrue(all(c["label"].strip() and isinstance(c["n"], int) and c["n"] >= 1 for c in x["by"]))
                self.assertGreaterEqual(x["total"], sum(c["n"] for c in x["by"]))
                self.assertGreaterEqual(x["total"], len(x["last"]))
                self.assertLess(x["total"], 1e9)
        self.assertEqual(r["hostile"][6], {"last": clean, "total": 4, "by": [{"label": "Bookmark", "n": 1}, {"label": "Sticker", "n": 1},
                                                                            {"label": "Pen", "n": 1}, {"label": "Candy", "n": 1}]},
                         "a count under its list's is counted again from the list")
        self.assertEqual(r["hostile"][8]["by"], [{"label": "Candy", "n": 2}], "a prize counted once")
        for k, x in enumerate(r["recorded"]):
            with self.subTest(recorded=k):
                self.assertEqual(x, {"last": clean, "total": 9, "by": [{"label": "Candy", "n": 9}]}, "junk changes nothing")
        self.assertEqual(r["counts"], [{"label": "Candy", "n": 1}])
        self.assertEqual(r["polluted"], 0)

    def test_the_last_20_and_the_counts(self):
        r = core(self, r"""
          let list = [];
          const seq = ["Candy", "Pen", "Candy", "Sticker", "Pen", "Candy"];
          for (let k = 0; k < 25; k++) list = W.addSpin(list, { label: seq[k % seq.length], i: k % 8 });
          const small = ["Pen", "Candy", "Pen"].reduce((l, x) => W.addSpin(l, { label: x, i: 0 }), []);
          out({ list: plain(list), counts: plain(W.counts(list)), small: plain(W.counts(small)),
                junk: plain(W.addSpin([null, 1, { label: 5 }, { label: "ok", i: 2 }], { label: "x".repeat(40), i: "3" })),
                res: [W.resultText("Candy", "en"), W.resultText("Dulces", "es"), W.resultText("¡Choca esos cinco!", "es"),
                      W.resultText("Spin again!", "en"), W.resultText("  Pen  ", "en")] });""")
        self.assertEqual(len(r["list"]), 20)
        self.assertEqual(r["list"][0], {"label": "Candy", "i": 24 % 8}, "newest first")
        self.assertEqual(sum(c["n"] for c in r["counts"]), 20)
        self.assertEqual([c["label"] for c in r["counts"]], ["Candy", "Pen", "Sticker"])
        self.assertEqual(r["small"], [{"label": "Pen", "n": 2}, {"label": "Candy", "n": 1}])
        self.assertEqual(r["junk"], [{"label": "x" * 28, "i": 3}, {"label": "ok", "i": 2}])
        self.assertEqual(r["res"], ["Candy!", "¡Dulces!", "¡Choca esos cinco!", "Spin again!", "Pen!"])


class Plan(unittest.TestCase):
    def test_every_paper_orientation_and_format(self):
        r = core(self, r"""
          const res = [], words = ["Blind date with a Grapevine", "Candy", "WWWWWWWWWWWWWWWWWWWWWWWWWWWW", "Pen",
                                   "Tell us your favorite story", "Sticker", "Spin again", "Bookmark"];
          for (const paper of ["letter", "a4"]) for (const orient of ["portrait", "landscape"]) for (const fmt of ["wheel", "pointer", "sign"])
            for (const n of [2, 8]) {
              const s = W.normalize({ paper, orient, fmt, n }, {});
              res.push({ paper, orient, fmt, n, plan: plain(W.plan(s, words.slice(0, n))), widest: Math.max(...words.slice(0, n).map((w) => W.textWidth(w))) });
            }
          out(res);""")
        for x in r:
            p = x["plan"]
            with self.subTest(paper=x["paper"], orient=x["orient"], fmt=x["fmt"], n=x["n"]):
                area = p["box"]["area"]
                kinds = [pg["kind"] for pg in p["pages"]]
                self.assertEqual(kinds, {"wheel": ["wheel"], "pointer": ["wheel", "pointer"], "sign": ["sign"]}[x["fmt"]])
                for pg in p["pages"]:
                    if pg["kind"] == "wheel":
                        cut = pg["d"] * (R + 22 + 16) / C
                        # (prize-wheel-core.js HEAD_IN, GAP_IN, FOOT_IN; upright the line of instructions and the Meetings
                        # & contact strip are under the wheel, on its side beside it: tests/test_r43_wheel.py)
                        self.assertLessEqual(cut, min(area["w"], area["h"] - 0.86 - 0.12 - 0.3) + 0.01)
                        self.assertGreater(cut, 5.0)
                        self.assertAlmostEqual(pg["minFont"] * pg["d"] * 72 / 1000, 9, delta=0.01, msg="9 pt on paper")
                    elif pg["kind"] == "pointer":
                        self.assertLessEqual(pg["w"], area["w"])
                        a, st = pg["arrow"], pg["stand"]
                        self.assertLessEqual(a["x"] + a["w"], pg["w"])
                        self.assertLessEqual(a["y"] + a["h"], pg["h"])
                        length = 3 * st["panel"] + st["tab"]
                        if st["dir"] == "v":
                            self.assertLessEqual(st["y"] + length, pg["h"] + 0.01)
                            self.assertLessEqual(st["x"] + st["w"], pg["w"])
                            self.assertGreaterEqual(st["x"], a["x"] + a["w"], "beside the arrow")
                        else:
                            self.assertLessEqual(st["x"] + length, pg["w"] + 0.01)
                            self.assertLessEqual(st["y"] + st["w"], pg["h"] + 0.01)
                            self.assertGreaterEqual(st["y"], a["y"] + a["h"], "under the arrow")
                        self.assertGreaterEqual(st["panel"], 1.2)
                    else:
                        self.assertGreaterEqual(pg["pt"], 9)
                        self.assertLessEqual(pg["pt"], 60)
                        self.assertLessEqual(x["widest"] * pg["pt"] / 72, area["w"] - 0.9 + 0.01, "every prize on one line")
                        self.assertLessEqual(x["n"] * pg["pt"] * 1.75 / 72, area["h"] - 1.06 - 0.12 - 0.3 + 0.01)


# ------------------------------------------------------------------------------------------------ the build
BUILD_JS = r"""
process.env.ONLY = input.only;
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r40-wheel-"));
try {
  const elev = new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js" });
  const pages = await elev.toJSON();
  const site = (await imp("src/_data/site.js")).default();
  const wheel = (await imp("src/_data/prizeWheel.js")).default();
  const want = new Set(input.urls);
  out({ pages: Object.fromEntries(pages.filter((p) => want.has(p.url)).map((p) => [p.url, p.content])),
        site: { url: site.url, title: site.title, title_es: site.title_es || "" }, wheel: { items: wheel.items } });
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""
URLS = [*WHEEL.values(), *GAMES.values(), *INDEX.values(), "/sitemap.xml"]
_BUILT: dict = {}


def built(case: unittest.TestCase) -> dict:
    """The build (once for the module): the hub, the wheel page, the search indexes and the sitemap, from the fixture
    prizes (WHEEL_CSV) — never the committee's file. {pages, site, wheel, soup: {url: BeautifulSoup}, data: {lang}}."""
    if not _BUILT:
        r = run_js(case, BUILD_JS, data={"urls": URLS, "only": "games-prize-wheel,games.njk,search-index,sitemap"}, timeout=600,
                   env={"WHEEL_CSV": str(FIXTURE), "STRICT_BUILD": "", "ONLY": ""})
        from bs4 import BeautifulSoup
        missing = [u for u in URLS if u not in r["pages"]]
        case.assertEqual(missing, [], "pages the build did not write")
        r["soup"] = {u: BeautifulSoup(r["pages"][u], "lxml") for u in (*WHEEL.values(), *GAMES.values())}
        r["data"] = {L: json.loads(r["soup"][WHEEL[L]].select_one("script#wheel-data").string) for L in LANGS}
        _BUILT.update(r)
    return _BUILT


def flat(nodes: list) -> list:
    """The core's nodes in document order: (tag, attributes as strings, text)."""
    out = []
    for nd in nodes:
        out.append((nd["tag"], {k: str(v) for k, v in nd["a"].items()}, nd.get("text", "")))
        out += flat(nd.get("kids", []))
    return out


class Built(unittest.TestCase):
    def setUp(self):
        self.b = built(self)
        self.s = i18n()

    def test_the_head_the_breadcrumb_and_the_menu(self):
        site = self.b["site"]
        base = site["url"].rstrip("/")
        for L, url in WHEEL.items():
            soup = self.b["soup"][url]
            with self.subTest(lang=L):
                self.assertEqual(soup.html.get("lang"), L)
                site_title = (site["title_es"] or site["title"]) if L == "es" else site["title"]
                self.assertEqual(soup.title.string, f"{self.s['headtitle.wheel.title'][L]} · {site_title} — NETA 65")
                self.assertEqual(soup.select_one('meta[name="description"]')["content"], self.s["wheel.meta_desc"][L])
                self.assertEqual(soup.select_one('link[rel="canonical"]')["href"], base + url)
                alt = {a["hreflang"]: a["href"] for a in soup.select('link[rel="alternate"][hreflang]')}
                self.assertEqual(alt, {"en": base + WHEEL["en"], "es": base + WHEEL["es"], "x-default": base + WHEEL["en"]})
                graph = json.loads(soup.select("script[type='application/ld+json']")[-1].string)["@graph"]
                crumbs = next(n for n in graph if n["@type"] == "BreadcrumbList")
                self.assertEqual([(i["position"], i["name"], i.get("item")) for i in crumbs["itemListElement"]],
                                 [(1, self.s["nav.home"][L], base + ("/es/" if L == "es" else "/")),
                                  (2, self.s["nav.games"][L], base + GAMES[L]), (3, self.s["wheel.title"][L], None)])
                # (the menu's; the page's own tab, in the games' bar, is tests/test_r43_games.py Bars)
                self.assertEqual({a["href"] for a in soup.select('a[aria-current="true"]:not(.cm-subnav-link)')}, {GAMES[L]})
                self.assertEqual(soup.select_one(".gv-hero-eyebrow").get_text(" ", strip=True).replace("\u00a0", " "), self.s["wheel.eyebrow"][L])

    def test_the_scripts_the_stylesheet_and_the_words(self):
        for L, url in WHEEL.items():
            soup = self.b["soup"][url]
            with self.subTest(lang=L):
                names = [re.sub(r"\?.*$", "", s["src"]).rsplit("/", 1)[-1] for s in soup.select("script[src]")]
                order = ["app.js", "games-core.js", "games-ui.js", "prize-wheel-core.js", "prize-wheel.js"]
                self.assertEqual([n for n in names if n in order], order)
                sheets = [re.sub(r"\?.*$", "", l["href"]).rsplit("/", 1)[-1] for l in soup.select('link[rel="stylesheet"]')]
                self.assertEqual([s for s in sheets if s not in ("main.css",) and not s.startswith("fonts")], ["prize-wheel.css"])
                ui = json.loads(soup.select_one("script#gm-ui").string)
                self.assertEqual(ui["print"], self.s["games.ui.print"][L])
                sheet = json.loads(soup.select_one("script#gm-sheet").string)
                self.assertEqual(set(sheet), {"en", "es"})
                app = soup.select_one(".whl-app")
                self.assertEqual(app.get("x-data"), f"prizeWheel('{L}')")
                self.assertTrue(app.has_attr("data-js-only"))
                self.assertTrue(soup.select_one("#whl-print.gm-print"))
                self.assertEqual(soup.select_one("main #whl-print").parent.name, "main", "the print container is a child of <main>")

    def test_the_data_block_and_the_markup_prize(self):
        for L, url in WHEEL.items():
            d = self.b["data"][L]
            html = self.b["pages"][url]
            with self.subTest(lang=L):
                self.assertEqual(d["presets"], self.b["wheel"]["items"])
                self.assertEqual([p["id"] for p in d["presets"]], ["blind-date", "candy", "bookmark", "sticker", "markup",
                                                                    "only-en", "only-es", "spin-again", "try-again"])
                self.assertEqual(d["ui"]["spinning"], self.s["wheel.ui.spinning"][L])
                self.assertEqual(d["sheet"]["es"]["title"], "¡Gira la rueda!")
                self.assertEqual(d["sheet"]["en"]["title"], "Spin the wheel!")
                # (the site's address for the small print's "© 2026 …": the layout's #gm-info)
                self.assertNotIn("site", d)
                # the markup prize: words everywhere — in the JSON as escapes, in the options as text
                block = re.search(r'<script type="application/json" id="wheel-data">(.*?)</script>', html, re.S).group(1)
                self.assertNotIn("<", block)
                self.assertNotIn("<b>Pen</b>", html)
                self.assertNotIn("</script><i>", html)
                # (the options are inside the prize rows' <template>: read from the markup itself)
                opts = re.findall(r'<option value="markup"[^>]*>(.*?)</option>', html, re.S)
                self.assertEqual(len(opts), 1)
                self.assertEqual(opts[0], "&lt;b&gt;Pen&lt;/b&gt; &amp; &#39;q&#39;" if L == "en" else "&lt;/script&gt;&lt;i&gt;x&lt;/i&gt;")

    def test_the_sample_wheel_is_the_cores(self):
        for L, url in WHEEL.items():
            soup = self.b["soup"][url]
            with self.subTest(lang=L):
                nojs = soup.select_one(".gm-builder > .gm-nojs")
                self.assertTrue(nojs.has_attr("data-nojs-only"))
                sheet = nojs.select_one(".gm-sample > .gm-sample-stage > article.gm-sheet.whl-sheet")
                self.assertIsNotNone(sheet)
                self.assertEqual((sheet["data-kind"], sheet["data-ink"], sheet["lang"]), ("wheel", "color", L))
                self.assertEqual(sheet["style"], "--pw:8.5in;--ph:11in;--m:0.4in")
                self.assertEqual(sheet.select_one(".gm-sheet-title").get_text(), self.s["wheel.sheet.title"][L])
                svg = sheet.select_one("svg.whl-sheet-svg")
                core_svg = core(self, r"""
                  const s = W.normalize({ lang: input.L, n: 8 }, { presets: input.presets, lang: input.L });
                  const labels = W.labels(s, input.presets, input.words);
                  const page = W.plan(s, labels).pages[0];
                  // the browser's own recipe for this sheet (prize-wheel.js sheet: a first visit is normalize({})'s
                  // settings — the same — and the wheel page's floor), and the build's (its floor 34: SAMPLE_MIN_UNITS)
                  const lay = W.layout(s, labels, { minFont: page.minFont });
                  const build = W.layout(s, labels, { minFont: Math.max(page.minFont, 34) });
                  const first = W.normalize({}, { presets: input.presets, lang: input.L });
                  out({ svg: plain(W.svg(lay, { hub: "mark", cut: true })), build: plain(W.svg(build, { hub: "mark", cut: true })),
                        same: JSON.stringify(plain(first)) === JSON.stringify(plain(s)), labels, d: page.d, trim: page.trim, floor: page.minFont });""",
                                data={"L": L, "presets": self.b["data"][L]["presets"],
                                      "words": {"prize": self.s["wheel.sheet.prize"][L], "title": self.s["wheel.sheet.title"][L]}})
                self.assertTrue(core_svg["same"], "the sample's settings are a first visit's")
                self.assertLess(core_svg["floor"], 34)
                self.assertEqual(flat(core_svg["build"]["nodes"]), flat(core_svg["svg"]["nodes"]),
                                 "the build's floor (34) and the page's give the same wheel (WHL review R4)")
                self.assertEqual(svg.get("viewbox") or svg.get("viewBox"), core_svg["svg"]["viewBox"])
                # (its blank edge outside the cut circle taken off around it: the plan's trim)
                self.assertEqual(svg["style"], f"width:{core_svg['d']}in;height:{core_svg['d']}in;margin:-{core_svg['trim']}in")
                self.assertEqual(svg["aria-label"], self.s["wheel.sheet.wheel_alt"][L].replace("{list}", ", ".join(core_svg["labels"])))
                got = [(el.name, dict(el.attrs), el.get_text() if el.name == "tspan" else "")
                       for el in svg.find_all(True) if el.name in ("circle", "g", "path", "text", "tspan")]
                want = [(t, a, txt) for t, a, txt in flat(core_svg["svg"]["nodes"])]
                # (bs4 lowercases nothing in attributes' values; it splits "class" into a list)
                got = [(t, {k: (" ".join(v) if isinstance(v, list) else v) for k, v in a.items()}, txt) for t, a, txt in got]
                self.assertEqual(got, want)
                labels = [[t.get_text() for t in text.select("tspan")] for text in svg.select("text.whl-label")]
                # (two lines at a space, or — one long word — split in two)
                self.assertEqual([" ".join(ls) if " ".join(ls) == w else "".join(ls) for ls, w in zip(labels, core_svg["labels"])],
                                 core_svg["labels"])
                labels = core_svg["labels"]
                self.assertEqual(len(labels), 8)
                self.assertIn("<b>Pen</b> & 'q'" if L == "en" else "</script><i>x</i>", labels, "the markup prize as words")

    def test_found_in_search_the_sitemap_and_the_hub(self):
        base = self.b["site"]["url"].rstrip("/")
        for L, url in INDEX.items():
            entries = [e for e in json.loads(self.b["pages"][url])["items"] if e.get("id") == "page:games-prize-wheel"]
            other = "es" if L == "en" else "en"
            with self.subTest(index=L):
                self.assertEqual(len(entries), 1)
                e = entries[0]
                self.assertEqual((e["k"], e["u"], e["src"], e["ic"]), ("page", WHEEL[L], "site", "loader-pinwheel"))
                self.assertEqual((e["t"], e["o"], e["ol"]), (self.s["wheel.title"][L], self.s["wheel.title"][other], other))
                for word in ("prize", "rueda", "spin", "girar"):
                    self.assertIn(word, e["x"])
        xml = self.b["pages"]["/sitemap.xml"]
        for L, url in WHEEL.items():
            with self.subTest(sitemap=L):
                block = re.search(r"<url>\s*<loc>" + re.escape(base + url) + r"</loc>(.*?)</url>", xml, re.S)
                self.assertIsNotNone(block)
                alt = dict(re.findall(r'<xhtml:link rel="alternate" hreflang="([\w-]+)" href="([^"]+)"/>', block.group(1)))
                self.assertEqual(alt, {"en": base + WHEEL["en"], "es": base + WHEEL["es"], "x-default": base + WHEEL["en"]})
        for L, url in GAMES.items():
            with self.subTest(hub=L):
                card = self.b["soup"][url].select_one('li.gm-game[data-game="prize-wheel"]')
                self.assertIsNotNone(card)
                self.assertEqual(card.select_one("a")["href"], WHEEL[L])


# ------------------------------------------------------------------------------------------------ the words
class Strings(unittest.TestCase):
    def test_every_word_is_there_in_both_languages(self):
        s = i18n()
        page, app = read(PAGE), read(APP)
        keys = set(re.findall(r'["\']((?:wheel|games|nav|common)\.[a-z0-9_.]+)["\']\s*\|\s*t\(', page))
        keys |= {f"wheel.tip{n}{t}" for n in range(1, 5) for t in ("", "_t")}
        keys |= {f"wheel.fmt_{f}{h}" for f in ("wheel", "pointer", "sign") for h in ("", "_help")}
        keys |= {f"games.ui.lang_{l}" for l in LANGS} | {f"games.ui.paper_{p}" for p in ("letter", "a4")}
        keys |= {f"games.ui.orient_{o}" for o in ("portrait", "landscape")}
        keys |= {f"wheel.ui.{k}" for k in re.findall(r'this\.ui\("(\w+)"', app)}
        keys |= {f"games.ui.{k}" for k in re.findall(r'U\.ui\("(\w+)"', app) if not k.endswith("_")}
        keys |= {f"wheel.sheet.{k}" for k in re.findall(r'(?:this\.)?sheetWord\("(\w+)"', app)}
        keys |= {f"games.sheet.{k}" for k in re.findall(r'U\.sheetWord\(L2, "(\w+)"', app)}
        self.assertGreater(len(keys), 80)
        for k in sorted(keys):
            with self.subTest(key=k):
                self.assertIn(k, s)
                self.assertTrue(s[k]["en"].strip() and s[k]["es"].strip())
        # every wheel.* key is one of these (no word nobody reads) — the script's groups, handed over whole, aside
        own = {k for k in s if k.startswith("wheel.") and not k.startswith(("wheel.ui.", "wheel.sheet."))}
        self.assertEqual(own - keys - {"wheel.title", "wheel.meta_desc"}, set())

    def test_the_placeholders_the_script_fills(self):
        s = i18n()
        fills = {"prizes_sr": {"n", "list"}, "spins_many": {"n"}, "count": {"n"}, "slot": {"n"}, "own": {"n"},
                 "page_n": {"n", "total"}, "preview_label": {"n", "total"}}
        # every script word is one the script asks for (a group handed over whole: test_unused_code cannot see it)
        app = read(APP)
        asked = set(re.findall(r'(?:this|self)\.ui\("(\w+)"', app))
        self.assertEqual({k[len("wheel.ui."):] for k in s if k.startswith("wheel.ui.")} - asked, set(), "a word nobody reads")
        for k, v in s.items():
            if not k.startswith("wheel.ui."):
                continue
            name = k[len("wheel.ui."):]
            for L in LANGS:
                with self.subTest(key=k, lang=L):
                    self.assertEqual(set(re.findall(r"\{(\w+)\}", v[L])), fills.get(name, set()))
        for L in LANGS:
            self.assertEqual(set(re.findall(r"\{(\w+)\}", s["wheel.sheet.wheel_alt"][L])), {"list"})
            self.assertEqual(set(re.findall(r"\{(\w+)\}", s["wheel.sheet.prize"][L])), {"n"})

    def test_the_aa_way(self):
        s = i18n()
        wheel = {k: v for k, v in s.items() if k.startswith("wheel.") or k == "search.kw.prize_wheel"}
        for k, v in wheel.items():
            with self.subTest(key=k):
                self.assertNotRegex(v["es"], r"(?i)grapevine y la vi[ñn]a", "La Viña first in Spanish")
                self.assertNotRegex(v["en"] + " " + v["es"], r"(?i)\$|\b(?:donat\w*|buy now|raffle tickets?)\b")
        self.assertIn("Nothing is sold", s["wheel.meta_desc"]["en"])
        self.assertIn("No se vende nada", s["wheel.meta_desc"]["es"])
        self.assertIn("nothing sold", s["wheel.tip1_t"]["en"])
        self.assertIn("First names only", s["wheel.tip_anon"]["en"])
        self.assertEqual((s["wheel.title"]["en"], s["wheel.title"]["es"]), ("Prize Wheel", "Rueda de premios"))
        self.assertEqual((s["wheel.sheet.title"]["en"], s["wheel.sheet.title"]["es"]), ("Spin the wheel!", "¡Gira la rueda!"))
        # the wheel's pivot is a brass paper fastener — "broche de dos patas" (encuadernador), never "broche de presión"
        # (a snap: it cannot go through card) — on the printed sheet above all (WHL review R3)
        for k, v in s.items():
            if k.startswith("wheel."):
                self.assertNotRegex(v["es"], r"(?i)broche de presi[oó]n", k)
        for k in ("wheel.sheet.cut", "wheel.nojs_text", "wheel.fmt_wheel_help", "wheel.tip4"):
            self.assertIn("broche de dos patas", s[k]["es"], k)
            self.assertIn("brass fastener", s[k]["en"], k)


if __name__ == "__main__":
    unittest.main()
