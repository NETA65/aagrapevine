"""Round 44 · Committee › Games: the Meetings & contact strip REQUIRED (the owner, December 4, 2026: "USERS MUST print with
meetings and contact info"; and the answer keys carry it too) — the offline checks: the setting, the shared rule, every
game's core, the pages as built each way. What a browser draws and prints is tests/browser/test_r44_games.py.

  * Setting   — config/site.yml games.contact_optional → src/_data/games.js games.contactOptional (eleventy/filters/games.js
                contactOptional): true → a visitor may turn the strip off; false, or left out → required; anything else
                (yes, "true", 1 …) → required, with a build warning "[config] …" — src/_data/games.js run on settings files of
                the test's own.
  * Rule      — GVGames.infoAlways(raw, base): the base's when it has one (a link or a browser's memory never changes
                it), else the settings' own (a game's settings normalized again keep it), else false.
  * Locked    — with the page's base saying infoAlways, each game keeps its strip on whatever a link (info=0, Bingo's
                strip=0), a browser's memory (an old info: false) or the switch (set) says: Word Search, Crossword and
                Missing Titles (info, and infoAlways in their settings — never in a link, the page's base winning over
                what was kept), the Prize Wheel (opts), Bingo (showInfo), Three on the Vine (info, infoAlways: round 52);
                without it, round 43's switch.
  * Keys      — every page with a strip while it is required: Word Search's key pages (keyPlan: the strip's box, its room
                taken off the keys, still 7 pt or more; as many keys a page as without it — the compact strip where the
                normal one would cost a place —, but for Hard on A4 landscape paper in normal print), Missing Titles'
                memory cards' key on as many pages as without the strip (its covers a little smaller where it would cost
                a page — final review), Crossword's fit even where nothing fits (the compact strip
                across the page) and on a Custom puzzle of very many long clues of one's own, Missing Titles' every page —
                every format, level, orientation and paper, the full pages of memory cards and its three kinds of key.
                Without infoAlways: round 43's pages (no key with one; a full page of memory cards without one).
  * Built     — the fourteen game pages (round 52: Three on the Vine's table set too) built with the setting each way: required, the switch greyed out (checked, disabled,
                no Alpine binding, "…to our site. Always printed: every page carries it.", no Missing Titles note);
                optional, round 43's working switch — and #gm-info's `optional`, #bingo-data's `infoOptional`.
  * Looks     — a disabled switch in Windows High Contrast: GrayText, and its words; nothing prints after the raffle's list
                (the site footer's notice, the section's padding), so no sheet of it goes without the strip.

The builds: Eleventy with the site's own config and data, ONLY the games pages, on a fixed day, the setting set by the test
(never the committee's own value: tests/committee_edits.py may change that). Skipped without Node.js or the site's npm
packages (npm ci).

    python -m unittest tests.test_r44_games -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import ROOT, run_js  # noqa: E402
import test_r40_crossword as XW  # noqa: E402
import test_r40_missing_titles as MT  # noqa: E402
import test_r40_prize_wheel as PW  # noqa: E402
import test_r40_word_search as WS  # noqa: E402
import test_r52_tic_tac_toe_core as TTT  # noqa: E402
import test_r34_bingo as BG  # noqa: E402

LANGS = ("en", "es")
SLUGS = ["bingo", "word-search", "crossword", "missing-titles", "prize-wheel", "raffle", "tic-tac-toe"]
PAGES = {(L, s): ("/es" if L == "es" else "") + f"/games/{s}/" for L in LANGS for s in SLUGS}
DAY = "2026-11-18"
BINGO_POOL = ROOT / "tests" / "fixtures" / "bingo_csv" / "pool.csv"


def i18n() -> dict:
    out: dict = {}
    for f in sorted((ROOT / "src" / "_i18n").glob("*.json")):
        out.update(json.loads(f.read_text(encoding="utf-8")))
    return out


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


# ---------------------------------------------------------------------------------------------- the setting
SETTING_JS = r"""
import os from "node:os";
const games = (await imp("src/_data/games.js")).default;
const W = await imp("eleventy/build-warnings.js");
const F = await imp("eleventy/filters/games.js");
const root = process.cwd(), res = {};
for (const [name, text] of Object.entries(input.files)) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r44-games-"));
  fs.mkdirSync(path.join(dir, "config"));
  fs.writeFileSync(path.join(dir, "config", "site.yml"), "site:\n  url: https://grapes.example.org\n" + text);
  W.clearBuildWarnings();
  process.chdir(dir);
  try { const g = games(); res[name] = { optional: g.contactOptional, warnings: W.buildWarnings() }; }
  finally { process.chdir(root); fs.rmSync(dir, { recursive: true, force: true }); }
}
W.clearBuildWarnings();
out({ res, direct: input.values.map((v) => F.contactOptional(v)), undef: F.contactOptional(undefined) });
"""


class Setting(unittest.TestCase):
    def test_true_false_left_out_and_anything_else(self):
        files = {"false": "games:\n  contact_optional: false\n", "true": "games:\n  contact_optional: true\n",
                 "left_out": "", "empty": "games:\n  contact_optional:\n", "no_key": "games:\n  other: 1\n",
                 "yes": "games:\n  contact_optional: yes\n", "quoted": 'games:\n  contact_optional: "true"\n',
                 "one": "games:\n  contact_optional: 1\n", "list": "games:\n  contact_optional: [true]\n",
                 "section": "games: true\n"}
        r = run_js(self, SETTING_JS, data={"files": files, "values": [True, False, None, "true", 0, {}]})
        res = r["res"]
        self.assertEqual({k: v["optional"] for k, v in res.items()},
                         {"false": False, "true": True, "left_out": False, "empty": False, "no_key": False, "yes": False,
                          "quoted": False, "one": False, "list": False, "section": False}, "only true lets a visitor leave it off")
        for k in ("false", "true", "left_out", "empty", "no_key", "section"):
            self.assertEqual(res[k]["warnings"], [], k)
        self.assertEqual(res["yes"]["warnings"], ['[config] config/site.yml games.contact_optional is "yes" — write true or false '
                                                  "(every printed page carries Meetings & contact until then)"])
        self.assertEqual(res["quoted"]["warnings"], ['[config] config/site.yml games.contact_optional is "true" — write true or false '
                                                     "(every printed page carries Meetings & contact until then)"])
        self.assertIn("is 1 —", res["one"]["warnings"][0])
        self.assertIn("is [true] —", res["list"]["warnings"][0])
        self.assertEqual([d["optional"] for d in r["direct"]], [True, False, False, False, False, False])
        self.assertEqual([bool(d["problem"]) for d in r["direct"]], [False, False, False, True, True, True])
        self.assertEqual(r["undef"], {"optional": False, "problem": ""})

    def test_the_settings_file_and_the_guide_say_it(self):
        site = read("config", "site.yml")
        block = re.search(r"(?ms)^games:\n((?:[ #].*\n|\n)+?)(?=^\S)", site)
        self.assertIsNotNone(block, "config/site.yml has its games: section")
        self.assertRegex(block.group(1), r"(?m)^  contact_optional: (?:true|false)$")
        self.assertIn("contact_optional", read("how-to", "settings.md"))
        self.assertIn("### 3.14b `games:` — the printable games", read("how-to", "settings.md"))


# ---------------------------------------------------------------------------------------------- the shared rule
class Rule(unittest.TestCase):
    def test_the_base_then_the_settings_then_false(self):
        r = run_js(self, r"""
          import vm from "node:vm";
          const ctx = vm.createContext({ console });
          vm.runInContext(fs.readFileSync("src/assets/js/games-core.js", "utf8"), ctx);
          const G = ctx.GVGames;
          out([G.infoAlways({}, { infoAlways: true }), G.infoAlways({ infoAlways: true }, { infoAlways: false }),
               G.infoAlways({ infoAlways: true }, { lang: "en" }), G.infoAlways({ infoAlways: true }), G.infoAlways({}, {}),
               G.infoAlways(null, null), G.infoAlways({ infoAlways: "maybe" }), G.infoAlways({}, { infoAlways: "1" }),
               G.infoAlways({}, { infoAlways: "yes" }), G.infoAlways([], [])]);""", needs_modules=False)
        self.assertEqual(r, [True, False, True, True, False, False, False, True, False, False])


# ---------------------------------------------------------------------------------------------- each game's core, locked
class Locked(unittest.TestCase):
    def test_word_search(self):
        r = WS.core(self, r"""
          const on = { lang: "en", infoAlways: true }, off = { lang: "en", infoAlways: false };
          const kept = { v: 1, info: false, infoAlways: false, code: "K7Q2", level: "hard" };
          const s = W.normalize(kept, on);
          const set = Object.assign({}, s, { info: false });
          out({ link: plain(W.fromHash("#ws=1&code=K7Q2&info=0", on)), linkOff: plain(W.fromHash("#ws=1&code=K7Q2&info=0", off)),
                kept: [s.info, s.infoAlways, s.level], set: [W.normalize(set, on).info, W.normalize(set).info, W.normalize(set).infoAlways],
                keptOn: W.normalize({ infoAlways: true, info: false }, off), own: W.normalize(s).infoAlways,
                encode: W.encode(W.normalize({ code: "K7Q2", info: false }, on)), forged: plain(W.decode("#ws=1&infoAlways=1&info=0")),
                defaults: plain(W.DEFAULTS) });""")
        self.assertEqual((r["link"]["info"], r["link"]["infoAlways"]), (True, True), "a link's info=0: printed all the same")
        self.assertEqual((r["linkOff"]["info"], r["linkOff"]["infoAlways"]), (False, False), "round 43's switch")
        self.assertEqual(r["kept"], [True, True, "hard"], "this browser's memory: the rest kept, the strip on")
        self.assertEqual(r["set"], [True, True, True], "the switch (set) changes nothing; the settings alone keep the rule")
        self.assertEqual((r["keptOn"]["info"], r["keptOn"]["infoAlways"]), (False, False), "the page's base wins over what was kept")
        self.assertTrue(r["own"])
        self.assertNotIn("info", r["encode"])
        self.assertNotIn("infoAlways", r["encode"])
        self.assertNotIn("infoAlways", r["forged"], "never from a link")
        self.assertIs(r["defaults"]["infoAlways"], False)

    def test_crossword(self):
        r = XW.core(self, r"""
          const on = { lang: "en", infoAlways: true }, off = { lang: "en" };
          const s = X.normalize({ code: "GV65", level: "medium", info: false, infoAlways: false }, on);
          out({ link: plain(X.fromHash("#lang=en&level=easy&code=GV65&info=0", on)), linkOff: X.fromHash("#lang=en&level=easy&code=GV65&info=0", off).info,
                kept: [s.info, s.infoAlways, s.level], again: [X.normalize(s).infoAlways, X.normalize(Object.assign({}, s, { info: false })).info],
                baseWins: X.normalize({ infoAlways: true }, { lang: "es", infoAlways: false }).infoAlways,
                encode: X.encode(X.normalize({ code: "GV65", info: false }, on)), forged: plain(X.decode("#lang=en&infoAlways=1")),
                keys: Object.keys(X.DEFAULTS) });""")
        self.assertEqual((r["link"]["info"], r["link"]["infoAlways"]), (True, True))
        self.assertFalse(r["linkOff"])
        self.assertEqual(r["kept"], [True, True, "medium"])
        self.assertEqual(r["again"], [True, True], "the core's own normalize(s) keeps the rule (fit, rules, sheets)")
        self.assertFalse(r["baseWins"])
        self.assertEqual(r["encode"], "#lang=en&level=easy&code=GV65")
        self.assertEqual(r["forged"], {"lang": "en"})
        self.assertIn("infoAlways", r["keys"])

    def test_missing_titles(self):
        r = MT.core(self, r"""
          const on = { lang: "es", infoAlways: true };
          const s = T.normalize({ format: "memory", info: false, infoAlways: false }, on);
          out({ link: plain(T.fromHash("#code=K7Q2&info=0", on)), linkOff: T.fromHash("#code=K7Q2&info=0", { lang: "en" }).info,
                kept: [s.info, s.infoAlways, s.format, s.lang], again: T.normalize(s).infoAlways,
                encode: T.encode(s), forged: plain(T.fromHash("#code=K7Q2&infoAlways=1&info=0", { lang: "en" })) });""")
        self.assertEqual((r["link"]["info"], r["link"]["infoAlways"]), (True, True))
        self.assertFalse(r["linkOff"])
        self.assertEqual(r["kept"], [True, True, "memory", "es"])
        self.assertTrue(r["again"])
        self.assertNotIn("infoAlways", r["encode"])
        self.assertEqual((r["forged"]["info"], r["forged"]["infoAlways"]), (False, False), "never from a link")

    def test_the_prize_wheel(self):
        r = PW.core(self, r"""
          const on = { presets: input.presets, lang: "en", infoAlways: true }, off = { presets: input.presets, lang: "en" };
          out({ normalize: [W.normalize({ info: false }, on).info, W.normalize({ info: false }, off).info, W.normalize({ info: "0" }, on).info],
                link: [W.decode("#n=8&info=0", on).info, W.decode("#n=8&info=0", off).info],
                encode: W.encode(W.normalize({ info: false }, on)), keys: Object.keys(W.normalize({}, on)) });""",
                    data={"presets": PW.PRESETS})
        self.assertEqual(r["normalize"], [True, False, True])
        self.assertEqual(r["link"], [True, False])
        self.assertNotIn("info", r["encode"])
        self.assertNotIn("infoAlways", r["keys"], "the wheel keeps no rule of its own: its pages are the same either way")

    def test_three_on_the_vine(self):
        r = TTT.core(self, r"""
          const on = { qlang: "en", infoAlways: true }, off = { qlang: "en", infoAlways: false };
          const kept = { v: 1, info: false, infoAlways: false, pcode: "K7Q2", qlevel: "hard" };
          const s = T.normalize(kept, on), set = Object.assign({}, s, { info: false });
          out({ link: plain(T.fromHash("#ttt=1&pcode=K7Q2&info=0", on)), linkOff: plain(T.fromHash("#ttt=1&pcode=K7Q2&info=0", off)),
                kept: [s.info, s.infoAlways, s.qlevel], set: [T.normalize(set, on).info, T.normalize(set).info, T.normalize(set).infoAlways],
                encode: T.encode(T.normalize({ pcode: "K7Q2", info: false }, on)), forged: plain(T.decode("#ttt=1&infoAlways=1&info=0")),
                plan: [T.printPlan([], T.normalize({ info: false }, on)).strip !== null, T.printPlan([], T.normalize({ info: false }, off)).strip] });""")
        self.assertEqual((r["link"]["info"], r["link"]["infoAlways"]), (True, True), "a link's info=0: printed all the same")
        self.assertEqual((r["linkOff"]["info"], r["linkOff"]["infoAlways"]), (False, False), "round 43's switch")
        self.assertEqual(r["kept"], [True, True, "hard"], "this browser's memory: the rest kept, the strip on")
        self.assertEqual(r["set"], [True, True, True], "the switch (set) changes nothing; the settings alone keep the rule")
        self.assertNotIn("info", r["encode"])
        self.assertNotIn("infoAlways", r["forged"], "never from a link")
        self.assertEqual(r["plan"], [True, None], "every page of the set carries the strip's room — none when it is off")

    def test_bingo(self):
        r = BG.core(self, r"""
          const on = { lang: "en", infoAlways: true }, off = { lang: "en", infoAlways: false };
          out({ normalize: [G.normalize({ showInfo: false }, on).showInfo, G.normalize({ showInfo: false }, off).showInfo,
                            G.normalize({ showInfo: false }, { lang: "en" }).showInfo, G.normalize({ showInfo: "0" }, { lang: "es", infoAlways: "1" }).showInfo],
                link: [G.fromHash("#grid=5x5&code=K7Q2&strip=0", on).showInfo, G.fromHash("#grid=5x5&code=K7Q2&strip=0", off).showInfo],
                encode: G.encode(G.normalize({ code: "K7Q2", showInfo: false }, on)), keys: Object.keys(G.normalize({}, on)) });""")
        self.assertEqual(r["normalize"], [True, False, False, True])
        self.assertEqual(r["link"], [True, False])
        self.assertNotIn("strip=", r["encode"])
        self.assertNotIn("infoAlways", r["keys"])

    def test_every_page_script_hands_its_core_the_rule(self):
        for f, line in (("word-search.js", "base = { lang: L, infoAlways: U.infoAlways() };"),
                        ("crossword.js", "base = { lang: L, infoAlways: U.infoAlways() };"),
                        ("missing-titles.js", "base.infoAlways = U.infoAlways();"),
                        ("prize-wheel.js", "opts = { presets: D.presets, lang: L, infoAlways: U.infoAlways() };"),
                        ("tic-tac-toe.js", "base = { qlang: L, infoAlways: U.infoAlways() };"),
                        ("bingo.js", "base = { lang: L, infoAlways: D.infoOptional !== true };"),
                        ("raffle.js", "this.info = U.infoAlways() || !(print && typeof print === \"object\" && print.info === false);")):
            with self.subTest(file=f):
                self.assertIn(line, read("src", "assets", "js", f))
        ui = read("src", "assets", "js", "games-ui.js")
        self.assertIn("function infoAlways() { return infoData().optional !== true; }", ui, "the safe side: no data, required")
        raffle = read("src", "assets", "js", "raffle.js")
        self.assertIn("if (U.infoAlways()) on = true;", raffle, "its setter too")
        # the notes that offer turning it off: never while it is required
        self.assertIn('(this.s.info && !this.s.infoAlways ? " " + this.ui("room_info") : "")', read("src", "assets", "js", "word-search.js"))
        self.assertIn('if (s.info && !s.infoAlways && sh.plan.strip) ways.push(this.ui("room_info"));', read("src", "assets", "js", "crossword.js"))


# ---------------------------------------------------------------------------------------------- every page has it
# Word Search's key pages that carry the strip's compact form (level, paper, orientation, Large print): there four keys a
# page under the normal strip would print under 7 pt, under the compact one at 7 or more (word-search-core.js keyPlan)
COMPACT_KEYS = {("hard", "letter", "landscape", False), ("hard", "a4", "landscape", True), ("expert", "a4", "landscape", True)}


class Keys(unittest.TestCase):
    def test_word_search_key_pages(self):
        r = WS.core(self, r"""
          const out_ = [];
          for (const level of ["easy", "medium", "hard", "expert"]) for (const paper of ["letter", "a4"]) for (const orient of ["portrait", "landscape"])
            for (const large of [false, true]) for (const key of ["end", "page"]) for (const lang of ["en", "es"]) {
              const raw = { level, paper, orient, large, key, lang, code: "K7Q2" };
              const on = W.keyPlan(W.normalize(raw, { infoAlways: true })), off = W.keyPlan(W.normalize(raw));
              out_.push({ raw, on: plain(on), off: plain(off), area: G.sheetBox(paper, orient).area,
                          pages: [W.pagesOf(W.normalize(raw, { infoAlways: true })).keys, Math.ceil(10 / on.per)] });
            }
          out(out_);""")
        for c in r:
            with self.subTest(**c["raw"]):
                on, off = c["on"], c["off"]
                self.assertIsNone(off["strip"], "round 43: a key page without it")
                box = on["strip"]
                self.assertIsNotNone(box, "every key page has it while it is required")
                self.assertEqual(box["w"], c["area"]["w"], "across the page")
                self.assertEqual((box["large"], box["lang"]), (c["raw"]["large"], c["raw"]["lang"]))
                self.assertGreaterEqual(on["pt"], 7, "a key's letters 7 pt or more")
                if on["per"] == off["per"]:
                    self.assertLessEqual(on["cell"], off["cell"], "the keys a little smaller for it, never bigger")
                self.assertLessEqual(on["per"], off["per"])
                self.assertEqual(c["pages"][0], c["pages"][1], "pagesOf counts the key pages keyPlan makes")
                # (final review) a little smaller, not more pages: as many keys a page as without the strip — its
                # compact form where the normal one would cost them a place (four keys of Hard in landscape would print
                # under 7 pt with it: 4, not 2) —, but for Hard on A4 landscape paper in normal print, where four keys
                # under even the compact strip would print at 6.8 pt (how-to/word-search.md says so)
                at = (c["raw"]["level"], c["raw"]["paper"], c["raw"]["orient"], c["raw"]["large"])
                hard_a4 = at == ("hard", "a4", "landscape", False)
                self.assertEqual(on["per"], off["per"] // 2 if hard_a4 and c["raw"]["key"] == "end" else off["per"])
                self.assertEqual(box["compact"], c["raw"]["key"] == "end" and at in COMPACT_KEYS,
                                 "the compact strip only where the normal one costs the keys a place")

    def test_crossword_never_a_sheet_without_it(self):
        mine = "\n".join(f"{w} | {c}" for w, c in [
            ("SERENITY", "A calm the prayer asks for, word for word, at the start of most meetings"),
            ("GRATITUDE", "What a list of the good things of one's day is about, in many a home group"),
            ("SPONSOR", "A member who has been around a while and helps another through the Steps"),
            ("SERVICE", "Making coffee, chairing, setting up chairs: the third legacy of the program"),
            ("MEETING", "Two or more alcoholics talking together about their recovery, any day"),
            ("STEPS", "Twelve of them, a program of recovery written down in 1938 by early members"),
            ("TRADITIONS", "Twelve of them too, for the groups: how they keep together and stay free"),
            ("CONCEPTS", "Twelve of these as well, for the service structure of the whole Fellowship"),
            ("HONESTY", "The first thing many members say they had to learn to practice every day"),
            ("ANONYMITY", "The spiritual foundation of all our Traditions, says the twelfth of them"),
            ("BIGBOOK", "What members call the book Alcoholics Anonymous, first printed in 1939"),
            ("PREAMBLE", "Read at the start of many meetings: what AA is, and what it is not, in short"),
        ])
        r = XW.core(self, r"""
          const res = [];
          for (const c of input.cases) for (const always of [true, false]) {
            const s = X.normalize(c, { lang: c.lang, infoAlways: always });
            const sh = X.sheet(items, s, 0, null);
            res.push({ c, always, strip: sh.plan.strip, ok: sh.plan.ok, placed: sh.placed, cut: sh.cut });
          }
          // a page nothing fits: the smallest sizes — with the compact strip across it while it is required
          const fb = {};
          for (const always of [true, false]) {
            const s = X.normalize({ code: "GV65", level: "hard", large: true }, { lang: "en", infoAlways: always });
            const sh = X.sheet(items, s, 0, null);
            const long = (e) => Object.assign({}, e, { clue: "word ".repeat(120) });
            fb[always] = plain(X.fit(Object.assign({}, sh, { across: sh.across.map(long), down: sh.down.map(long) }), s, null, 0));
          }
          out({ res, fb });""", data={"cases": [
            {"code": c, "level": lv, "orient": o, "large": lg, "lang": L, **extra}
            for c in ("GV65", "K7Q2") for lv in ("easy", "hard") for o in ("portrait", "landscape") for lg in (False, True)
            for L in ("en",) for extra in ({},)] + [
            {"code": "GV65", "level": "custom", "count": 30, "levels": [1, 2, 3], "lang": "en", "large": lg, "orient": o,
             "mine": mine, "bank": True}
            for lg in (False, True) for o in ("portrait", "landscape")]})
        for x in r["res"]:
            with self.subTest(case=x["c"], always=x["always"]):
                if x["always"]:
                    self.assertIsNotNone(x["strip"], "never a sheet without it while it is required")
                else:
                    self.assertTrue(x["strip"] is not None or not x["ok"])
        on, off = r["fb"]["true"], r["fb"]["false"]
        self.assertEqual((on["ok"], off["ok"]), (False, False), "a page nothing fits")
        self.assertIsNone(off["strip"], "round 43: shown without it (the builder says so: note_info)")
        self.assertEqual((on["strip"]["place"], on["strip"]["box"]["compact"], on["strip"]["box"]["w"]), ("full", True, on["box"]["area"]["w"]))
        self.assertEqual(on["heights"]["strip"], on["strip"]["box"]["room"], "its room taken off the page")
        self.assertAlmostEqual(on["body"], off["body"] - on["strip"]["box"]["room"], places=2)

    def test_missing_titles_every_page(self):
        r = MT.core(self, r"""
          const res = [];
          for (const always of [true, false]) for (const format of ["sheet", "memory", "show"]) for (const level of ["easy", "medium", "hard"])
            for (const orient of ["portrait", "landscape"]) for (const paper of ["letter", "a4"]) for (const count of [6, 9, 12, 16, 24])
              for (const per of format === "show" ? [1, 2] : [1]) {
                const s = T.normalize({ format, level, orient, paper, count, per, code: "K7Q2", key: true }, { lang: "en", infoAlways: always });
                const p = T.maker(B, s, WORDS.en, { copy: "© 2026 x", site: "x" });
                const pages = [];
                for (let i = 0; i < p.info.total; i++) {
                  const m = p.page(i);
                  pages.push({ kind: m.kind, sub: m.sub, strip: m.strip ? m.strip.at : null, card: m.grid && m.grid.card || 0, cell: m.grid && m.grid.cell || 0,
                               rows: m.grid && m.grid.rows || 0, used: m.grid && m.grid.used || 0 });
                }
                res.push({ always, c: { format, level, orient, paper, count, per }, bare: p.info.bare, pages });
              }
          out(res);""")
        by = {}
        for x in r:
            by[(x["always"], json.dumps(x["c"], sort_keys=True))] = x
        full_seen = 0
        for x in r:
            with self.subTest(always=x["always"], **x["c"]):
                if x["always"]:
                    self.assertEqual([p for p in x["pages"] if not p["strip"]], [], "every page, keys and full pages of cards too")
                    self.assertFalse(x["bare"])
                    other = by[(False, json.dumps(x["c"], sort_keys=True))]
                    sheet_at = {p["kind"]: p["strip"] for p in x["pages"] if p["kind"] == "sheet"}.get("sheet")
                    for a, b in zip(x["pages"], other["pages"]):
                        if a["kind"] == "memory":
                            self.assertLessEqual(a["card"], b["card"], "the cards give way, never grow")
                            self.assertGreater(a["card"], 1.9, "still about two inches")
                            full_seen += a["used"] == a["rows"]
                        if a["kind"] == "key" and a["sub"] == "sheet":
                            self.assertEqual(a["rows"], b["rows"], "the key keeps its sheet's rows")
                            self.assertEqual(a["strip"], sheet_at, "and its strip where the sheet has it")
                else:
                    keys = [p for p in x["pages"] if p["kind"] == "key"]
                    self.assertEqual([p["strip"] for p in keys], [None] * len(keys), "round 43: no key has it")
        self.assertGreater(full_seen, 20, "full pages of memory cards were among them")
        # round 43, upright memory cards of 12 per page with a set of 13–23: the full first page went without it
        mem = by[(False, json.dumps({"format": "memory", "level": "easy", "orient": "portrait", "paper": "letter", "count": 16, "per": 1}, sort_keys=True))]
        self.assertTrue(mem["bare"])
        self.assertIn(None, [p["strip"] for p in mem["pages"] if p["kind"] == "memory"])

    def test_missing_titles_memory_key_no_page_more(self):
        # (final review) the memory cards' key on landscape paper: 3 rows of 7 small covers a page, 2 under the strip —
        # a page more (16 cards: 6 pages instead of 5; one key page had 2 covers). Its covers are a little smaller
        # instead, just where the strip would cost a page (never under an inch), their titles' columns as wide as before
        books = [MT.book(i, "gv", f"Grapevine Book Number {i}", f"g{i}") for i in range(1, 80)]
        r = MT.core(self, r"""
          const res = [];
          for (const orient of ["portrait", "landscape"]) for (const paper of ["letter", "a4"]) for (const level of ["easy", "medium", "hard"])
            for (const count of [6, 12, 14, 15, 16, 20, 21, 22, 30, 42, 43, 60]) {
              const x = {};
              for (const always of [false, true]) {
                const s = T.normalize({ format: "memory", level, orient, paper, count, code: "K7Q2", key: true }, { lang: "en", infoAlways: always });
                const p = T.maker(B, s, WORDS.en, { copy: "© 2026 x", site: "x" });
                const keys = [];
                for (let i = 0; i < p.info.total; i++) { const m = p.page(i); if (m.kind === "key") keys.push({ grid: m.grid, n: m.thumbs.length, strip: !!m.strip }); }
                x[always] = { total: p.info.total, keys };
              }
              res.push({ c: { orient, paper, level, count }, on: x[true], off: x[false] });
            }
          out(res);""", books=books)
        smaller = 0
        for x in r:
            with self.subTest(**x["c"]):
                on, off = x["on"], x["off"]
                self.assertEqual(on["total"], off["total"], "no page more for the strip")
                self.assertEqual(len(on["keys"]), len(off["keys"]))
                self.assertTrue(all(k["strip"] for k in on["keys"]))
                g, g0 = on["keys"][0]["grid"], off["keys"][0]["grid"]
                self.assertEqual(g["col"], g0["thumb"], "the titles' columns as wide as before")
                self.assertLessEqual(g["thumb"], g0["thumb"])
                self.assertGreaterEqual(g["thumb"], 1, "never under an inch")
                if g["thumb"] < g0["thumb"]:
                    smaller += 1
                    self.assertEqual(x["c"]["orient"], "landscape", "upright paper has room for the strip")
                    # only where the strip would otherwise cost a page: more covers than 2 rows of 7 on a key page
                    self.assertGreater(max(k["n"] for k in on["keys"]), 14)
        self.assertGreater(smaller, 10)


# ---------------------------------------------------------------------------------------------- the pages as built, each way
BUILD_JS = r"""
process.env.ONLY = "games";
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const res = {};
for (const optional of [false, true]) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r44-games-"));
  try {
    const elev = new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js",
      config(cfg) { cfg.addGlobalData("eleventyComputed", { games: (data) => ({ ...data.games, contactOptional: optional }) }); } });
    const pages = await elev.toJSON();
    const want = new Set(input.urls);
    res[optional] = Object.fromEntries(pages.filter((p) => want.has(p.url)).map((p) => [p.url, p.content]));
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
}
out(res);
"""
_BUILT: dict = {}


def built(case: unittest.TestCase) -> dict:
    """{"required" | "optional": {(lang, slug): (html, BeautifulSoup)}} — built once for the module."""
    if not _BUILT:
        r = run_js(case, BUILD_JS, data={"urls": list(PAGES.values())}, timeout=600,
                   env={"MONTHLY_NOW": DAY, "BINGO_CSV": str(BINGO_POOL), "WORDSEARCH_CSV": str(WS.POOL), "BINGO_WEEKLY": "",
                        "STRICT_BUILD": "", "ONLY": ""})
        from bs4 import BeautifulSoup
        for key, name in (("false", "required"), ("true", "optional")):
            got = r[key]
            case.assertEqual([u for u in PAGES.values() if u not in got], [], f"pages the build did not write ({name})")
            _BUILT[name] = {k: (got[u], BeautifulSoup(got[u], "lxml")) for k, u in PAGES.items()}
    return _BUILT


class Built(unittest.TestCase):
    def setUp(self):
        self.b = built(self)
        self.s = i18n()

    def help_of(self, slug: str, L: str) -> str:
        return self.s["raffle.info_help" if slug == "raffle" else "games.ui.info_help"][L]

    def test_required_the_switch_is_greyed_out(self):
        for (L, slug), (html, soup) in self.b["required"].items():
            with self.subTest(lang=L, game=slug):
                sw = soup.select("main input.gm-info-switch, main input.bgo-info-switch")
                self.assertEqual(len(sw), 1, "kept where it is")
                x = sw[0]
                self.assertEqual((x["type"], x.has_attr("checked"), x.has_attr("disabled")), ("checkbox", True, True))
                self.assertEqual([a for a in x.attrs if a.startswith((":", "@", "x-"))], [], "nothing can change it")
                tag = re.search(r'<input type="checkbox" class="cm-switch (?:gm|bgo)-info-switch"[^>]*>', html).group(0)
                self.assertNotIn("@", tag, "(as written: the HTML parser keeps no attribute that starts with \"@\")")
                self.assertEqual(x.parent.name, "label")
                self.assertEqual(x.parent.get_text(strip=True), self.s["games.ui.info"][L], "its name, read with its state")
                line = soup.find(id=x["aria-describedby"])
                self.assertEqual(line.get_text(strip=True), self.help_of(slug, L) + " " + self.s["raffle.info_always" if slug == "raffle" else "games.ui.info_always"][L])
                self.assertIsNone(soup.select_one("#gm-info-note"), "no 'pages full of cards print without it'")
                self.assertNotIn("set('info'", html)
                self.assertNotIn("set('showInfo'", html)
                self.assertNotIn("setInfo($event", html)

    def test_optional_round_43s_switch(self):
        for (L, slug), (html, soup) in self.b["optional"].items():
            with self.subTest(lang=L, game=slug):
                x = soup.select_one("main input.gm-info-switch, main input.bgo-info-switch")
                self.assertFalse(x.has_attr("disabled") or x.has_attr("checked"))
                bound = {"bingo": ("s.showInfo", "set('showInfo', $event.target.checked)"),
                         "raffle": ("info", "setInfo($event.target.checked)")}.get(slug, ("s.info", "set('info', $event.target.checked)"))
                # (the switch's tag as written: the HTML parser keeps no attribute that starts with "@")
                tag = re.search(r'<input type="checkbox" class="cm-switch (?:gm|bgo)-info-switch"[^>]*>', html).group(0)
                self.assertEqual(x[":checked"], bound[0])
                self.assertIn(f'@change="{bound[1]}"', tag)
                self.assertEqual(soup.find(id=x["aria-describedby"]).get_text(strip=True), self.help_of(slug, L))
                note = soup.select_one("#gm-info-note")
                if slug == "missing-titles":
                    self.assertEqual(note.get_text(strip=True), self.s["titles.info_some"][L])
                else:
                    self.assertIsNone(note)

    def test_the_scripts_are_told(self):
        for mode, want in (("required", False), ("optional", True)):
            for (L, slug), (html, soup) in self.b[mode].items():
                with self.subTest(mode=mode, lang=L, game=slug):
                    if slug == "bingo":
                        self.assertIs(json.loads(soup.select_one("script#bingo-data").string)["infoOptional"], want)
                        self.assertIsNone(soup.select_one("script#gm-info"), "Bingo loads neither games-core nor games-ui")
                    else:
                        self.assertIs(json.loads(soup.select_one("script#gm-info").string)["optional"], want)

    def test_the_words(self):
        for L in LANGS:
            self.assertTrue(self.s["games.ui.info_always"][L].strip())
        self.assertEqual(self.s["games.ui.info_always"]["en"], "Always printed: every page carries it.")
        self.assertEqual(self.s["games.ui.info_always"]["es"], "Siempre se imprime: va en cada página.")


class Looks(unittest.TestCase):
    def test_a_switch_that_cannot_change_in_high_contrast(self):
        css = read("src", "assets", "css", "main.css")
        fc = css[css.index("/* Windows High Contrast drops fills"):]
        fc = fc[:fc.index("\n}\n") + 3]
        for rule in (".cm-switch:disabled { opacity: 1; border-color: GrayText; }", ".cm-switch:disabled::after { background: GrayText; }",
                     ".cm-switch:disabled:checked { border-color: GrayText; background: GrayText; }",
                     ".cm-switch:disabled:checked::after { background: Canvas; }"):
            self.assertIn(rule, fc)
        self.assertIn("@media (forced-colors: active) { .gm-switch-row:has(input:disabled) { color: GrayText; } }",
                      read("src", "assets", "css", "areas", "games.css"))
        self.assertIn("@media (forced-colors: active) { .bgo-switch-row:has(input:disabled) { color: GrayText; } }",
                      read("src", "assets", "css", "areas", "bingo.css"))

    def test_nothing_prints_after_the_raffles_list(self):
        # (only a page the list takes has its foot, the strip: the site footer's notice or the section's padding after a
        # list that ended at a page's very foot printed a sheet of their own without it — tests/browser/test_r44_games.py
        # prints one)
        css = read("src", "assets", "css", "areas", "raffle.css")
        block = css[css.index("@media print {", css.index("PRINTING: the results list")):]
        block = block[:block.index("\n}\n")]
        self.assertIn(".rfl-page .site-footer { display: none !important; }", block)
        self.assertIn(".rfl-page #raffle { padding-bottom: 0 !important; }", block)


if __name__ == "__main__":
    unittest.main()
