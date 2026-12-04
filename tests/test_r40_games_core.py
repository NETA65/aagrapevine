"""Round 40 · the Games section's shared core (src/assets/js/games-core.js → window.GVGames), run in Node.js in a vm
context, as the build runs it (eleventy/game-cores.js gamesCore() / gameCore()) — the logic every new game builds on
(Word Search, Crossword, Missing Titles, the Prize Wheel, the Raffle number picker; Bingo keeps bingo-core.js):

  * Module      — the module's names, in a context with a `window` and without one; its plain-script syntax (an older
                  phone runs it: no ?. or ??, no arrow functions, no let / const) and its purity (no page, storage,
                  network or clock); the build's loader runs this very file, and a game core after it.
  * Chance      — seedOf (FNV-1a) and rng (mulberry32): known values, the same numbers as bingo-core.js's for the same
                  seed (a game code means the same in every game), the same seed the same numbers, another seed others;
                  subSeed is the seed of "<code>:<part>…"; shuffle (a permutation, the input left alone, the same with
                  the same seed), sample (n different items, n clamped), randInt (both ends included, every value
                  reached) — and a broken rand (NaN, 5.5, −0.25) never takes them out of range.
  * Codes       — newCode only ever uses ALPHABET (A–Z and 2–9 without I, L, O, 0 and 1), 4–6 long; cleanCode reads a
                  typed code (lowercase, spaces, dashes) and refuses anything else.
  * Letters     — letters(): A–Z uppercase, accents off, every non-letter out; Ñ its own letter in Spanish (also typed
                  as n + a combining tilde), N in English; the ligatures; one character per square — and the same
                  grids on a browser without String.prototype.normalize (the core's own map of accented capitals).
  * Hash        — encodeHash / decodeHash: a round trip gives every value back (lists, booleans as 1 / 0, numbers as
                  their digits, any Unicode, "&", "=", "#", ",", "%", "+", emoji) over a few hundred seeded random
                  objects; hostile input (a stray "%", a lone surrogate, junk keys, "__proto__", "constructor",
                  hundreds of keys, a link longer than HASH_MAX, random garbage) never throws and never reaches
                  Object.prototype.
  * FairDraw    — unbiasedIndex: uniform on a stub source (exactly, over a whole cycle of a multiple of n; within a
                  few percent over a seeded stream of uint32s), every value of the biased tail rejected (and the next
                  good value used), junk values skipped, a broken source ends in an Error after TRIES draws, a bad n
                  in a RangeError, n = 1 without a draw; uint32From reads crypto.getRandomValues.
  * Paper, Values — sheetBox (Letter / A4, turned for landscape, the margin clamped, unknown words → Letter portrait),
                  fmt, text, clamp, int, bool, oneOf, num, str, list.

Skipped without Node.js (tests/nodejs.py); no npm packages needed (the core is a plain script).

    python -m unittest tests.test_r40_games_core -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import random
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import ROOT, run_js  # noqa: E402

CORE = "src/assets/js/games-core.js"
ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
UINT32 = 2 ** 32

LOAD = r"""
import vm from "node:vm";
const vmctx = vm.createContext({ console });
vm.runInContext(fs.readFileSync("src/assets/js/games-core.js", "utf8"), vmctx, { filename: "games-core.js" });
const G = vmctx.GVGames;
const plain = (v) => JSON.parse(JSON.stringify(v));
const polluted = () => Object.keys(Object.prototype).length + Object.keys(Array.prototype).length +
  vm.runInContext("Object.keys(Object.prototype).length + Object.keys(Array.prototype).length + " +
                  "(({}).polluted ? 1 : 0) + (typeof ({}).constructor === 'function' ? 0 : 1)", vmctx);
"""


def core(case: unittest.TestCase, js: str, data=None):
    """Run `js` (it calls out(value)) with GVGames loaded as G; returns the value."""
    return run_js(case, LOAD + js, data=data, needs_modules=False)


class Module(unittest.TestCase):
    API = ["VERSION", "LANGS", "ALPHABET", "PAPERS", "ORIENTS", "MARGIN", "MIN_PT", "INTRO_MAX", "INFO", "HASH_MAX", "HASH_KEYS", "LIST_MAX",
           "TRIES", "seedOf", "rng", "subSeed", "shuffle", "sample", "randInt", "newCode", "cleanCode", "unbiasedIndex",
           "uint32From", "letters", "fmt", "text", "copyright", "introText", "introLines", "sheetBox", "infoBox", "infoForms",
           "infoPieces", "infoGuess", "infoAlways", "encodeHash", "decodeHash", "list", "clamp", "str", "num",
           "int", "bool", "oneOf", "isMap"]

    def test_the_module_and_its_plain_script(self):
        r = core(self, r"""
          const w = {};
          vm.runInContext(fs.readFileSync("src/assets/js/games-core.js", "utf8"), vm.createContext({ window: w }));
          out({ keys: Object.keys(G), browser: Object.keys(w.GVGames), langs: G.LANGS, alphabet: G.ALPHABET,
                papers: G.PAPERS, orients: G.ORIENTS, margin: G.MARGIN, minPt: G.MIN_PT, version: G.VERSION });""")
        self.assertEqual(r["keys"], self.API)
        self.assertEqual(r["browser"], self.API, "window.GVGames in a browser")
        self.assertEqual(r["langs"], ["en", "es"])
        self.assertEqual(r["alphabet"], ALPHABET)
        self.assertEqual(r["papers"], {"letter": {"w": 8.5, "h": 11}, "a4": {"w": 8.27, "h": 11.69}})
        self.assertEqual(r["orients"], ["portrait", "landscape"])
        self.assertEqual((r["margin"], r["minPt"]), (0.4, 7), "the margin is Bingo's cards' (round 43)")
        self.assertRegex(r["version"], r"^\d+\.\d+\.\d+$")
        src = (ROOT / CORE).read_text(encoding="utf-8")
        code = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
        code = "\n".join(line.split("//")[0] for line in code.splitlines())
        self.assertNotRegex(code, r"\?\.[A-Za-z_(\[]|\?\?|^\s*(import|export)\s")
        for bad in ("=>", "let ", "const ", "class ", "async ", "document", "window.", "localStorage", "sessionStorage", "fetch(",
                    "navigator", "XMLHttpRequest", "indexedDB", "location", "Date.now", "new Date", "innerHTML", "eval(",
                    "crypto."):
            self.assertNotIn(bad, code, bad)
        self.assertIn('typeof window !== "undefined" ? window : globalThis', code)

    def test_the_build_runs_this_very_file_and_a_game_core_after_it(self):
        loader = (ROOT / "eleventy" / "game-cores.js").read_text(encoding="utf-8")
        self.assertIn(f'const CORE = "{CORE}";', loader)
        self.assertIn('export const SAMPLE_CODE = "GV65";', loader)
        r = run_js(self, r"""
          const os = await import("node:os");
          const { gamesCore, gameCore, SAMPLE_CODE } = await imp("eleventy/game-cores.js");
          const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r40-core-"));
          const file = path.join(dir, "toy-core.js");
          // a game core: a plain script on window, built on window.GVGames
          fs.writeFileSync(file, '(function (root) { var G = root.GVGames; root.GVToy = { code: G.cleanCode("gv-65"), ' +
                                 'seed: G.seedOf("GV65") }; })(typeof window !== "undefined" ? window : globalThis);');
          const broken = path.join(dir, "broken-core.js");
          fs.writeFileSync(broken, "this is not javascript (");
          const warn = console.warn; const warned = []; console.warn = (...a) => warned.push(a.join(" "));
          try {
            const G = gamesCore();
            out({ same: gamesCore() === G, seed: G.seedOf("GV65"), code: SAMPLE_CODE, valid: G.cleanCode(SAMPLE_CODE),
                  toy: JSON.parse(JSON.stringify(gameCore(file, "GVToy"))), again: gameCore(file, "GVToy") === gameCore(file, "GVToy"),
                  missing: gameCore(path.join(dir, "nope.js"), "GVNope"), broken: gameCore(broken, "GVBroken"),
                  named: gameCore(file, "GVOther"), warned: warned.length });
          } finally { console.warn = warn; fs.rmSync(dir, { recursive: true, force: true }); }""", needs_modules=False)
        self.assertTrue(r["same"])
        self.assertEqual(r["seed"], 3622301029)
        self.assertEqual((r["code"], r["valid"]), ("GV65", "GV65"))
        self.assertEqual(r["toy"], {"code": "GV65", "seed": 3622301029})
        self.assertTrue(r["again"])
        self.assertIsNone(r["missing"])
        self.assertIsNone(r["broken"])
        self.assertIsNone(r["named"])
        self.assertGreaterEqual(r["warned"], 2, "a core that cannot run is said in the build's log")


class Chance(unittest.TestCase):
    def test_known_values_and_bingos_numbers(self):
        r = core(self, r"""
          vm.runInContext(fs.readFileSync("src/assets/js/bingo-core.js", "utf8"), vmctx, { filename: "bingo-core.js" });
          const B = vmctx.GVBingo;
          const seeds = [0, 1, 7, 65, 4294967295, "GV65", "K7Q2:3", "", "Ñandú", "grapevine:1:2"];
          const same = seeds.every((s) => { const a = G.rng(s), b = B.rng(s); for (let i = 0; i < 50; i++) if (a() !== b()) return false;
                                              return G.seedOf(s) === B.seedOf(s); });
          const r = G.rng("GV65");
          const one = G.rng(1);
          const streams = [G.rng("A"), G.rng("A"), G.rng("B")].map((f) => Array.from({ length: 5 }, f));
          const many = Array.from({ length: 2000 }, G.rng(42));
          out({ same, gv65: [r(), r(), r()], one: one(), seeds: [G.seedOf("GV65"), G.seedOf(""), G.seedOf(null), G.seedOf(-7.9), G.seedOf(12.7)],
                streams, inRange: many.every((x) => x >= 0 && x < 1), distinct: new Set(many).size,
                sub: [G.subSeed("GV65", 1), G.seedOf("GV65:1"), G.subSeed("K7Q2", 3, "key"), G.seedOf("K7Q2:3:key"), G.subSeed("X")] });""")
        self.assertTrue(r["same"], "the same numbers as bingo-core.js for the same seed")
        self.assertEqual(r["gv65"], [0.4698592887725681, 0.0025674232747405767, 0.39085594029165804])
        self.assertAlmostEqual(r["one"], 0.6270739405881613)      # mulberry32(1)'s first number
        self.assertEqual(r["seeds"], [3622301029, 0, 0, 7, 12])
        a, b, c = r["streams"]
        self.assertEqual(a, b, "the same seed, the same numbers")
        self.assertNotEqual(a, c)
        self.assertTrue(r["inRange"])
        self.assertGreater(r["distinct"], 1990)
        self.assertEqual(r["sub"][0], r["sub"][1])
        self.assertEqual(r["sub"][2], r["sub"][3])
        self.assertEqual(r["sub"][0], 956165108)

    def test_shuffle_sample_and_randint(self):
        r = core(self, r"""
          const arr = Array.from({ length: 20 }, (_, i) => i);
          const before = arr.slice();
          const s1 = G.shuffle(arr, G.rng("s")), s2 = G.shuffle(arr, G.rng("s")), s3 = G.shuffle(arr, G.rng("t"));
          const broken = [() => NaN, () => 5.5, () => -0.25, () => 1, () => "x", null];
          const brokenOk = broken.every((f) => {
            const sh = G.shuffle(arr, f), sm = G.sample(arr, 5, f), ri = G.randInt(f, 3, 9);
            return sh.slice().sort((a, b) => a - b).join() === arr.join() && new Set(sm).size === 5 && ri >= 3 && ri <= 9;
          });
          const ints = {};
          const rand = G.rng("ints");
          for (let i = 0; i < 7000; i++) { const v = G.randInt(rand, 3, 9); ints[v] = (ints[v] || 0) + 1; }
          out({ untouched: arr.join() === before.join(), perm: s1.slice().sort((a, b) => a - b).join() === arr.join(),
                same: s1.join() === s2.join(), other: s1.join() !== s3.join(), moved: s1.join() !== arr.join(),
                sample: G.sample(arr, 5, G.rng("p")), sampleAgain: G.sample(arr, 5, G.rng("p")),
                sizes: [G.sample(arr, 99, G.rng(1)).length, G.sample(arr, -3, G.rng(1)).length, G.sample(arr, NaN, G.rng(1)).length,
                        G.sample(arr, "4", G.rng(1)).length, G.sample(null, 3, G.rng(1)).length, G.shuffle("abc", G.rng(1)).length],
                all: G.sample(arr, 20, G.rng(2)).slice().sort((a, b) => a - b).join() === arr.join(),
                ints, swapped: [G.randInt(G.rng(3), 9, 3), G.randInt(() => 0, 9, 3), G.randInt(() => 0.999999, 9, 3)],
                one: G.randInt(G.rng(1), 5, 5), brokenOk });""")
        self.assertTrue(r["untouched"])
        self.assertTrue(r["perm"])
        self.assertTrue(r["same"])
        self.assertTrue(r["other"])
        self.assertTrue(r["moved"])
        self.assertEqual(r["sample"], r["sampleAgain"])
        self.assertEqual(len(set(r["sample"])), 5)
        self.assertEqual(r["sizes"], [20, 0, 0, 4, 0, 0])
        self.assertTrue(r["all"])
        self.assertEqual(sorted(int(k) for k in r["ints"]), [3, 4, 5, 6, 7, 8, 9], "both ends included, every value reached")
        for n in r["ints"].values():
            self.assertLess(abs(n - 1000), 120)
        self.assertTrue(3 <= r["swapped"][0] <= 9)
        self.assertEqual(r["swapped"][1:], [3, 9])
        self.assertEqual(r["one"], 5)
        self.assertTrue(r["brokenOk"])


class Codes(unittest.TestCase):
    def test_new_codes_and_typed_codes(self):
        r = core(self, r"""
          const rand = G.rng("codes");
          const codes = Array.from({ length: 3000 }, () => G.newCode(rand));
          out({ codes, long: [G.newCode(G.rng(1), 6), G.newCode(G.rng(1), 9), G.newCode(G.rng(1), 2), G.newCode(G.rng(1), "x")],
                fixed: [G.newCode(G.rng("x")), G.newCode(G.rng("x"))], native: G.newCode(),
                clean: [" gv-65 ", "gv65", "K7Q2X9", "K7Q2X9Z", "GV6", "GVL5", "GV0O", "GVI5", "GV15", "", null, 65, "ÑAND", "G V 6 5"].map(G.cleanCode),
                valid: codes.every((c) => G.cleanCode(c) === c) });""")
        for c in r["codes"]:
            self.assertRegex(c, r"^[ABCDEFGHJKMNPQRSTUVWXYZ2-9]{4}$")
        self.assertEqual(set("".join(r["codes"])), set(ALPHABET), "every character of ALPHABET comes up")
        for bad in "ILO01":
            self.assertNotIn(bad, ALPHABET)
        self.assertEqual([len(c) for c in r["long"]], [6, 6, 4, 4])
        self.assertEqual(r["fixed"][0], r["fixed"][1])
        self.assertEqual(r["fixed"][0], "RD4G")
        self.assertRegex(r["native"], r"^[ABCDEFGHJKMNPQRSTUVWXYZ2-9]{4}$")
        self.assertEqual(r["clean"], ["GV65", "GV65", "K7Q2X9", "", "", "", "", "", "", "", "", "", "", "GV65"])
        self.assertTrue(r["valid"])


class Letters(unittest.TestCase):
    CASES = [
        (("La Viña", "es"), "LAVIÑA"), (("La Viña", "en"), "LAVINA"), (("la viña", "es"), "LAVIÑA"),
        (("Año Nuevo", "es"), "AÑONUEVO"), (("Año Nuevo", "en"), "ANONUEVO"),
        (("n\u0303", "es"), "Ñ"), (("N\u0303", "en"), "N"), (("an\u0303o", "es"), "AÑO"),
        (("¿Dónde está? ¡Aquí!", "es"), "DONDEESTAAQUI"), (("pingüino", "es"), "PINGUINO"), (("ÁÉÍÓÚÜ", "es"), "AEIOUU"),
        (("Bill W.'s writing", "en"), "BILLWSWRITING"), (("Twelve-Step", "en"), "TWELVESTEP"), (("12 & 12", "en"), ""),
        (("Grapevine", "en"), "GRAPEVINE"), (("e-pub", "en"), "EPUB"), (("Straße", "en"), "STRASSE"),
        (("Æsop cœur Øre", "en"), "AESOPCOEURORE"), (("Çà et là", "en"), "CAETLA"), (("", "es"), ""), ((None, "en"), ""),
        ((42, "en"), ""), (("İstanbul", "en"), "ISTANBUL"), (("El Lenguaje del Corazón", "es"), "ELLENGUAJEDELCORAZON"),
        (("Emotional Sobriety I & II", "en"), "EMOTIONALSOBRIETYIII"), (("🙂 smile", "en"), "SMILE"), (("x\u00a0y\tz\n", "en"), "XYZ"),
        (("ñ", "fr"), "N"), (("Ñ", None), "N"),
    ]

    def test_letters(self):
        r = core(self, "out(input.cases.map((c) => G.letters(c[0], c[1])));", data={"cases": [list(a) for a, _ in self.CASES]})
        for (args, want), got in zip(self.CASES, r):
            with self.subTest(args=args):
                self.assertEqual(got, want)
                self.assertRegex(got, r"^[A-ZÑ]*$")

    def test_one_character_per_square(self):
        r = core(self, 'out(["Viña", "señor", "niño"].map((w) => [G.letters(w, "es").length, [...G.letters(w, "es")].length]));')
        self.assertEqual(r, [[4, 4], [5, 5], [4, 4]])

    def test_without_normalize(self):
        # an older browser has no String.prototype.normalize: the core falls back on its own map of accented capitals
        # (PLAIN) and every word typed with precomposed letters gives the same grid letters — Ñ an N in English, Ñ in
        # Spanish. (A letter typed with a combining mark cannot be put together without normalize(): left out here.)
        cases = [(a, want) for a, want in self.CASES if not (isinstance(a[0], str) and "̃" in a[0])]
        r = core(self, r"""
          const old = vm.createContext({ console });
          vm.runInContext("delete String.prototype.normalize", old);
          vm.runInContext(fs.readFileSync("src/assets/js/games-core.js", "utf8"), old, { filename: "games-core.js" });
          const O = old.GVGames;
          out({ gone: vm.runInContext("typeof ''.normalize", old),
                got: input.cases.map((c) => O.letters(c[0], c[1])),
                extra: [O.letters("ÑANDÚ", "en"), O.letters("ñandú", "es"), O.letters("Ńowy Śląsk", "en"), O.letters("Mañana", "fr")] });""",
                 data={"cases": [list(a) for a, _ in cases]})
        self.assertEqual(r["gone"], "undefined", "the context has no normalize()")
        self.assertGreater(len(cases), 20)
        for (args, want), got in zip(cases, r["got"]):
            with self.subTest(args=args):
                self.assertEqual(got, want)
        self.assertEqual(r["extra"], ["NANDU", "ÑANDU", "NOWYSLASK", "MANANA"])


# ---------------------------------------------------------------------------------------------- the link
def random_value(rnd: random.Random):
    """A value a game might put in a link: words with any characters, a number, a switch, a list."""
    pool = "abcXYZ019 ñÑáü¿¡&=#,%+?/:;'\"<>\\|~`^{}[]()\t—–…€🙂🍇中文"

    def word():
        return "".join(rnd.choice(pool) for _ in range(rnd.randint(0, 12)))
    kind = rnd.randint(0, 4)
    if kind == 0:
        return word()
    if kind == 1:
        return rnd.randint(-1000, 100000)
    if kind == 2:
        return rnd.random() < 0.5
    if kind == 3:
        return [word() or "x" for _ in range(rnd.randint(2, 6))]
    return rnd.choice(["en", "es", "hard", "letter", "a4"])


class Hash(unittest.TestCase):
    def test_a_round_trip_gives_every_value_back(self):
        rnd = random.Random(40)
        objs = []
        for _ in range(300):
            keys = rnd.sample(["lang", "level", "themes", "count", "same", "title", "code", "words", "paper", "orient",
                               "x1", "a-b", "c_d", "Key9"], rnd.randint(1, 8))
            objs.append({k: random_value(rnd) for k in keys})
        r = core(self, "out(input.objs.map((o) => { const h = G.encodeHash(o); return [h, G.decodeHash(h)]; }));", data={"objs": objs})
        for obj, (h, back) in zip(objs, r):
            with self.subTest(obj=obj):
                self.assertTrue(h.startswith("#"))
                self.assertEqual(list(back), list(obj), "every key, in its order")
                for k, v in obj.items():
                    want = ("1" if v else "0") if isinstance(v, bool) else (v if isinstance(v, list) else str(v))
                    self.assertEqual(back[k], want)

    def test_what_a_link_leaves_out(self):
        r = core(self, r"""
          out({ skip: G.encodeHash({ a: null, b: undefined, m: { x: 1 }, "1bad": 2, "__proto__x": 1, constructor: "c", ok: "" }),
                none: [G.encodeHash({}), G.encodeHash(null), G.encodeHash([1, 2]), G.encodeHash("x")],
                one: G.decodeHash(G.encodeHash({ list: ["only"] })), empty: G.decodeHash("#list="),
                lists: [G.list(["a", 3, "b"]), G.list("a"), G.list(""), G.list(null), G.list(5)],
                url: G.decodeHash("https://grapevine.neta65.org/games/word-search/#level=hard&n=3"),
                plus: G.decodeHash("#t=a+b%2Bc"), dup: G.decodeHash("#a=1&a=2"),
                surrogate: G.encodeHash({ t: "x\ud800y", u: ["\udc00"] }) });""")
        self.assertEqual(r["skip"], "#ok=")
        self.assertEqual(r["none"], ["", "", "", ""])
        self.assertEqual(r["one"], {"list": "only"})
        self.assertEqual(r["empty"], {"list": ""})
        self.assertEqual(r["lists"], [["a", "b"], ["a"], [], [], []])
        self.assertEqual(r["url"], {"level": "hard", "n": "3"})
        self.assertEqual(r["plus"], {"t": "a b+c"})
        self.assertEqual(r["dup"], {"a": "2"})
        self.assertEqual(r["surrogate"], "#t=xy&u=")

    def test_hostile_input_never_throws_nor_pollutes(self):
        rnd = random.Random(65)
        junk = "%&=#,+_$.-[]{}\"'\\<>\x00\ud800\udfffAz09ñ🙂"
        garbage = ["".join(rnd.choice(junk) for _ in range(rnd.randint(0, 60))) for _ in range(500)]
        many = "#" + "&".join(f"k{i}=v" for i in range(400))
        hostile = ["#__proto__=1&constructor=2&prototype=3&toString=4&hasOwnProperty=5&valueOf=6&__defineGetter__=7&polluted=yes",
                   "#a=%E0%A4%A&b=%&c=%zz&d=ok", "#=x&==&&&a", "#a", "#a=1=2", "#ü=1&a b=2&" + "k" * 40 + "=3",
                   "#x=" + "y" * 40000, "#list=" + ",".join("i" for _ in range(3000)), "#a=%F0%9F%8D%87", None, 12, {"a": 1}, [],
                   many]
        r = core(self, r"""
          const results = [];
          let threw = 0;
          for (const h of input.garbage.concat(input.hostile)) {
            try { results.push(G.decodeHash(h)); } catch (e) { threw++; }
          }
          out({ threw, polluted: polluted(), proto: Object.getPrototypeOf(G.decodeHash(input.hostile[0])) === vm.runInContext("Object.prototype", vmctx),
                first: results[input.garbage.length], second: results[input.garbage.length + 1],
                bad: results.slice(input.garbage.length + 2, input.garbage.length + 6), long: results[input.garbage.length + 6],
                list: results[input.garbage.length + 7].list.length, emoji: results[input.garbage.length + 8],
                others: results.slice(input.garbage.length + 9, input.garbage.length + 13),
                many: Object.keys(results[results.length - 1]).length,
                types: results.every((o) => Object.values(o).every((v) => typeof v === "string" || (Array.isArray(v) && v.every((x) => typeof x === "string")))) });""",
                 data={"garbage": garbage, "hostile": hostile})
        self.assertEqual(r["threw"], 0)
        self.assertEqual(r["polluted"], 0, "nothing reached Object.prototype")
        self.assertTrue(r["proto"])
        self.assertEqual(r["first"], {"polluted": "yes"}, "no name of Object.prototype is ever a key")
        self.assertEqual(r["second"], {"d": "ok"}, "a value that does not decode is skipped, the rest kept")
        self.assertEqual(r["bad"], [{}, {}, {"a": "1=2"}, {}])
        self.assertEqual(r["long"], {}, "nothing at all past HASH_MAX")
        self.assertEqual(r["list"], 1000, "LIST_MAX items a list")
        self.assertEqual(r["emoji"], {"a": "🍇"})
        self.assertEqual(r["others"], [{}, {}, {}, {}])
        self.assertEqual(r["many"], 200, "HASH_KEYS keys at most")
        self.assertTrue(r["types"])


# ---------------------------------------------------------------------------------------------- a fair draw
class FairDraw(unittest.TestCase):
    def test_uniform_over_a_whole_cycle(self):
        """A stub source that gives every value of 0 … 6n − 1 once: each index exactly 6 times — and the source is
        read once a draw (no value of that range is in a tail)."""
        r = core(self, r"""
          const res = {};
          for (const n of [2, 3, 4, 7, 8, 100]) {
            let i = 0;
            const src = () => i++;
            const counts = new Array(n).fill(0);
            for (let k = 0; k < 6 * n; k++) counts[G.unbiasedIndex(n, src)]++;
            res[n] = { counts, read: i };
          }
          out(res);""")
        for n, v in r.items():
            with self.subTest(n=n):
                self.assertEqual(v["counts"], [6] * int(n))
                self.assertEqual(v["read"], 6 * int(n))

    def test_uniform_on_a_seeded_stream(self):
        r = core(self, r"""
          const rand = G.rng("fair");
          const src = () => Math.floor(rand() * 4294967296);
          const res = {};
          for (const n of [2, 4, 6, 8, 13, 150]) {
            const counts = new Array(n).fill(0);
            const draws = 600 * n;
            for (let k = 0; k < draws; k++) counts[G.unbiasedIndex(n, src)]++;
            res[n] = counts;
          }
          out(res);""")
        for n, counts in r.items():
            with self.subTest(n=n):
                expect = 600
                self.assertEqual(sum(counts), 600 * int(n))
                self.assertEqual(min(counts) > 0, True)
                # a chi-square statistic well under the 99.9 % point for n − 1 degrees of freedom (≈ n + 4·sqrt(2n) + 10)
                chi = sum((c - expect) ** 2 / expect for c in counts)
                self.assertLess(chi, int(n) + 4 * (2 * int(n)) ** 0.5 + 10, counts)

    def test_the_biased_tail_is_rejected(self):
        cases = []
        for n in (3, 6, 7, 10, 100, 1000, 150000, 2 ** 31 + 1, 3_000_000_000):
            limit = UINT32 - (UINT32 % n)
            tail = sorted({limit, min(limit + 1, UINT32 - 1), (limit + UINT32 - 1) // 2, UINT32 - 1}) if limit < UINT32 else []
            good = limit - 1
            cases.append({"n": n, "tail": tail, "good": good, "want": good % n, "limit": limit})
        r = core(self, r"""
          out(input.cases.map((c) => {
            let i = 0;
            const seq = c.tail.concat([c.good]);
            const src = () => seq[i++];
            const got = G.unbiasedIndex(c.n, src);
            return { got, read: i };
          }));""", data={"cases": cases})
        for c, got in zip(cases, r):
            with self.subTest(n=c["n"]):
                self.assertTrue(c["tail"], "a range that is no multiple of n has a tail")
                self.assertEqual(got["got"], c["want"])
                self.assertEqual(got["read"], len(c["tail"]) + 1, "every value of the tail thrown away, the next good one used")

    def test_junk_a_broken_source_and_a_bad_n(self):
        r = core(self, r"""
          const seq = [NaN, -1, 1.5, 4294967296, Infinity, "7", null, undefined, 5];
          let i = 0;
          const res = { skipped: G.unbiasedIndex(4, () => seq[i++]), read: 0 };
          res.read = i;
          let calls = 0;
          try { G.unbiasedIndex(5, () => { calls++; return 4294967295; }); res.broken = "no error"; }
          catch (e) { res.broken = e.constructor.name; res.calls = calls; }
          res.bad = [0, -1, 1.5, NaN, 4294967297, "3", null].map((n) => { try { G.unbiasedIndex(n, () => 1); return "no error"; } catch (e) { return e.constructor.name; } });
          try { G.unbiasedIndex(3); res.noSource = "no error"; } catch (e) { res.noSource = e.constructor.name; }
          let read = 0;
          res.one = G.unbiasedIndex(1, () => { read++; return 9; }); res.oneRead = read;
          res.full = G.unbiasedIndex(4294967296, () => 4294967295);
          const stub = { getRandomValues(a) { a[0] = 123456789; return a; } };
          res.crypto = [G.uint32From(stub)(), G.unbiasedIndex(10, G.uint32From(stub))];
          res.tries = G.TRIES;
          out(res);""")
        self.assertEqual((r["skipped"], r["read"]), (1, 9), "values that are no uint32 skipped")
        self.assertEqual(r["broken"], "Error")
        self.assertEqual(r["calls"], r["tries"], "TRIES draws, then an Error — never an endless loop")
        self.assertEqual(r["bad"], ["RangeError"] * 7)
        self.assertEqual(r["noSource"], "TypeError")
        self.assertEqual((r["one"], r["oneRead"]), (0, 0))
        self.assertEqual(r["full"], 4294967295)
        self.assertEqual(r["crypto"], [123456789, 9])


class PaperAndValues(unittest.TestCase):
    def test_sheet_box(self):
        r = core(self, r"""out([G.sheetBox("letter", "portrait"), G.sheetBox("a4", "landscape"), G.sheetBox("x", "y"),
                               G.sheetBox("a4", "portrait", 0.25), G.sheetBox("letter", "landscape", 9), G.sheetBox("letter", "portrait", -1),
                               G.sheetBox("letter", "portrait", "0.75"), G.sheetBox("__proto__", "landscape")]);""")
        self.assertEqual(r[0], {"paper": "letter", "orient": "portrait", "size": "letter portrait", "page": {"w": 8.5, "h": 11},
                                "margin": 0.4, "area": {"w": 7.7, "h": 10.2}})
        self.assertEqual(r[1], {"paper": "a4", "orient": "landscape", "size": "A4 landscape", "page": {"w": 11.69, "h": 8.27},
                                "margin": 0.4, "area": {"w": 10.89, "h": 7.47}})
        self.assertEqual((r[2]["paper"], r[2]["orient"], r[2]["size"]), ("letter", "portrait", "letter portrait"))
        self.assertEqual((r[3]["margin"], r[3]["area"]), (0.25, {"w": 7.77, "h": 11.19}))
        self.assertEqual(r[4]["margin"], 1.5)
        self.assertEqual(r[5]["margin"], 0)
        self.assertEqual(r[6]["margin"], 0.75)
        self.assertEqual(r[7]["size"], "letter landscape")

    def test_value_helpers(self):
        r = core(self, r"""out({
          fmt: [G.fmt("Puzzle {n} of {total} · Code {code}", { n: 2, total: 10, code: "K7Q2" }), G.fmt("{a} {b}", { a: 0 }), G.fmt(null),
                G.fmt("{toString}", {})],
          text: [G.text("a\u0000b\nc\r\nd", 100), G.text("a\nb\r\nc\u0007", 100, true), G.text("abcdef", 3), G.text("ab🙂", 3), G.text(12),
                 G.text({}), G.text("x\ud800")],
          clamp: [G.clamp(5, 1, 3), G.clamp(-5, 1, 3), G.clamp(NaN, 1, 3), G.clamp(2, 1, 3)],
          int: [G.int("7", 1, 10, 4), G.int(7.6, 1, 10, 4), G.int("x", 1, 10, 4), G.int(99, 1, 10, 4), G.int(null, 1, 10, 4), G.int(" 3 ", 1, 10, 4)],
          bool: [G.bool("1", false), G.bool("0", true), G.bool(true, false), G.bool("yes", null), G.bool(0, true), G.bool("true", false)],
          oneOf: [G.oneOf("a4", ["letter", "a4"], "letter"), G.oneOf("A4", ["letter", "a4"], "letter"), G.oneOf("x", null, "d")],
          num: [G.num("1.5"), G.num(" -2 "), G.num(3), G.num("1e3"), G.num("")].map((n) => Number.isNaN(n) ? "NaN" : n),
          str: [G.str("a"), G.str(5), G.str(null), G.str({}), G.str(NaN)],
          isMap: [G.isMap({}), G.isMap([]), G.isMap(null)] });""")
        self.assertEqual(r["fmt"], ["Puzzle 2 of 10 · Code K7Q2", "0 {b}", "", "{toString}"])
        self.assertEqual(r["text"], ["a b c d", "a\nb\nc ", "abc", "ab", "12", "", "x"])
        self.assertEqual(r["clamp"], [3, 1, 1, 2])
        self.assertEqual(r["int"], [7, 8, 4, 10, 4, 3])
        self.assertEqual(r["bool"], [True, False, True, None, False, True])
        self.assertEqual(r["oneOf"], ["a4", "letter", "d"])
        self.assertEqual(r["num"], [1.5, -2, 3, "NaN", "NaN"])
        self.assertEqual(r["str"], ["a", "5", "", "", ""])
        self.assertEqual(r["isMap"], [True, False, False])


if __name__ == "__main__":
    unittest.main()
