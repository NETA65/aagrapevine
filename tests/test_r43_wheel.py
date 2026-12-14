"""Round 43 · the Prize Wheel and the Raffle number picker (Committee › Games): the Meetings & contact strip and "© <the
current year> grapevine.neta65.org" on what they print, the switch for the strip, the 0.4-inch margins, the small © line of
their presentation views — the offline checks (the wheel's core in Node.js, and what a real build writes). What a
browser draws, measures and prints is tests/browser/test_r43_wheel.py; the shared strip itself tests/test_r43_games.py.

  * Setting     — the wheel's `info`: on at first, in a link only when it is off, an older link or kept settings (without
                  it) mean on, junk never gets in.
  * Plan        — every paper, orientation, format, 2 / 4 / 8 prizes, the strip on and off: the strip's box is GVGames.infoBox's
                  for its place; upright the wheel is as wide as the paper with the strip as without it; on its side the
                  strip is in a column beside the wheel, in Large print's size, the wheel as big as without it and bigger
                  than the strip across the page would leave it; everything inside the margins; the labels' floor 9 pt;
                  the prize sign's strip across the page or beside the list (Large print's too), whichever leaves the
                  words bigger; the pointer, its stand, the steps and the strip on one page.
  * Built       — the wheel's page: the strip on the no-JS sample (the settings' own words), its line of instructions
                  under the wheel, the small print (the game, "© <the build's year> …"), the switch in the Print group,
                  no line of instructions in the small print; the game's name in both languages for the script; the ©
                  line of presentation mode. The raffle's: the list's foot (on paper only, hidden from screen readers),
                  the switch under the list, still no Print button, the © line of presentation mode.
  * Files       — the raffle's margin is a page of its own name; no 94 % on the wheel's sample; every segmented
                  control's button is at most as wide as its bar; the scripts use the shared pieces.

    python -m unittest tests.test_r43_wheel -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import ROOT, run_js  # noqa: E402

LANGS = ("en", "es")
WHEEL = {"en": "/games/prize-wheel/", "es": "/es/games/prize-wheel/"}
RAFFLE = {"en": "/games/raffle/", "es": "/es/games/raffle/"}
FIXTURE = ROOT / "tests" / "fixtures" / "prize_wheel_csv" / "good.csv"
DAY = "2026-11-18"
NB = " "
CUT = 493 / 500          # the dashed cut circle's share of the drawing (prize-wheel-core.js: R + RIM + 16 of C)
GAP = 0.1                # GVGames.INFO.gap

LOAD = r"""
import vm from "node:vm";
const vmctx = vm.createContext({ console });
vm.runInContext(fs.readFileSync("src/assets/js/games-core.js", "utf8"), vmctx, { filename: "games-core.js" });
vm.runInContext(fs.readFileSync("src/assets/js/prize-wheel-core.js", "utf8"), vmctx, { filename: "prize-wheel-core.js" });
const G = vmctx.GVGames, W = vmctx.GVWheel;
const plain = (v) => (v === undefined ? null : JSON.parse(JSON.stringify(v)));
const presets = [{ id: "candy", en: "Candy", es: "Dulces", default: true }, { id: "pen", en: "Pen", es: "Pluma", default: true }];
"""


def core(case: unittest.TestCase, js: str, data=None):
    return run_js(case, LOAD + js, data=data, needs_modules=False)


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def i18n() -> dict:
    out: dict = {}
    for f in sorted((ROOT / "src" / "_i18n").glob("*.json")):
        out.update(json.loads(f.read_text(encoding="utf-8")))
    return out


class Setting(unittest.TestCase):
    def test_on_at_first_and_in_a_link_only_when_off(self):
        r = core(self, r"""
          const o = { presets, lang: "en" };
          const s = W.normalize({}, o), off = W.normalize({ info: false, fmt: "sign" }, o);
          const junk = [null, 5, "maybe", {}, [], "yes", -1].map((info) => W.normalize({ info }, o).info);
          const old = "#lang=en&n=4&p=candy,pen,,&t=,,Hat,Cap&title=Hi&ink=bw&fmt=pointer&paper=a4&orient=landscape";
          out({ def: s.info, on: W.encode(s), off: W.encode(off), back: W.decode(W.encode(off), o), junk,
                older: W.decode(old, o), same: W.encode(W.decode(old, o)), alone: W.decode("#info=0", o),
                bad: W.decode("#info=0,1&n=4", o).info, kept: W.normalize({ v: 1, lang: "es", n: 2, slots: [] }, o).info,
                ways: ["0", "false", "1", "true"].map((v) => W.decode("#info=" + v, o).info) });""")
        self.assertTrue(r["def"])
        self.assertNotIn("info", r["on"])
        self.assertIn("&info=0", r["off"])
        self.assertEqual((r["back"]["info"], r["back"]["fmt"]), (False, "sign"))
        self.assertEqual(r["junk"], [True] * 7, "junk is the default")
        self.assertTrue(r["older"]["info"], "a link from before the round: on")
        self.assertEqual((r["older"]["n"], r["older"]["title"], r["older"]["paper"]), (4, "Hi", "a4"))
        self.assertEqual(r["same"], "#lang=en&n=4&p=candy,pen,,&t=,,Hat,Cap&title=Hi&ink=bw&fmt=pointer&paper=a4&orient=landscape")
        self.assertFalse(r["alone"]["info"], "a link of its own")
        self.assertTrue(r["bad"])
        self.assertTrue(r["kept"], "settings kept before the round: on")
        self.assertEqual(r["ways"], [False, False, True, True])


class Plan(unittest.TestCase):
    def plans(self) -> list[dict]:
        return core(self, r"""
          const res = [], words = ["Blind date with a Grapevine", "Candy", "Grapevine magazine", "Pen",
                                   "Tell us your favorite story", "Sticker", "Spin again", "Bookmark"];
          for (const paper of ["letter", "a4"]) for (const orient of ["portrait", "landscape"]) for (const fmt of ["wheel", "pointer", "sign"])
            for (const n of [2, 4, 8]) for (const info of [true, false]) for (const w of [words, words.map(() => "Pen"), words.map(() => "W".repeat(28))]) {
              const s = W.normalize({ paper, orient, fmt, n, info }, {});
              const p = plain(W.plan(s, w.slice(0, n)));
              res.push({ paper, orient, fmt, n, info, words: w[0], plan: p, widest: Math.max(...w.slice(0, n).map((x) => W.textWidth(x))),
                         full: plain(G.infoBox(p.box.area.w)), boxes: p.pages.map((pg) => plain(pg.strip ? G.infoBox(pg.strip.w, { large: pg.layout === "side" }) : null)) });
            }
          out(res);""")

    def test_every_page_has_its_strip_and_fits_its_paper(self):
        was = {"letter": {"portrait": 7.7, "landscape": 5.9}, "a4": {"portrait": 7.47, "landscape": 5.67}}   # (before the strip)
        sizes: dict = {}
        for x in self.plans():
            p = x["plan"]
            area = p["box"]["area"]
            with self.subTest(paper=x["paper"], orient=x["orient"], fmt=x["fmt"], n=x["n"], info=x["info"], words=x["words"][:5]):
                self.assertEqual(p["box"]["margin"], 0.4)
                self.assertEqual([pg["kind"] for pg in p["pages"]], {"wheel": ["wheel"], "pointer": ["wheel", "pointer"], "sign": ["sign"]}[x["fmt"]])
                for pg, box in zip(p["pages"], x["boxes"]):
                    self.assertEqual(pg["strip"] is not None, x["info"], "every page, or none")
                    self.assertEqual(pg["strip"], box, "the shared box for its place — in a column, whose paper above it is empty, Large print's")
                    strip = pg["strip"]
                    if strip:
                        self.assertGreaterEqual(strip["w"], 2.2, "wide enough to say where we meet")
                        self.assertGreaterEqual(strip["qr"], 0.6)
                        self.assertEqual(strip["w"], pg["col"] if pg.get("layout") == "side" else area["w"])
                    if pg["kind"] == "wheel":
                        cut = pg["d"] * CUT
                        self.assertAlmostEqual(pg["trim"], pg["d"] * (1 - CUT) / 2, delta=0.001)
                        self.assertAlmostEqual(pg["minFont"] * pg["d"] * 72 / 1000, 9, delta=0.01)
                        self.assertLessEqual(cut, area["w"] + 0.002)
                        head, foot, how, gap = 0.86, 0.3, 0.22, 0.12
                        if x["orient"] == "portrait":
                            self.assertEqual((pg["layout"], pg["col"]), ("under", 0))
                            self.assertAlmostEqual(cut, area["w"], delta=0.002, msg="the paper's width decides the wheel: the strip takes nothing from it")
                            self.assertLessEqual(head + gap + cut + how + (strip["h"] + GAP if strip else 0) + foot, area["h"] + 0.002)
                        else:
                            self.assertEqual(pg["layout"], "side")
                            self.assertLessEqual(head + gap + cut + foot, area["h"] + 0.002)
                            across = area["h"] - head - gap - foot - how - (x["full"]["h"] + GAP)
                            self.assertGreater(cut, across, "the column leaves the wheel bigger than a strip across the page")
                            if strip:
                                self.assertLessEqual(cut + 0.25 + pg["col"], area["w"] + 0.002)
                                self.assertLessEqual(strip["h"] + GAP + 0.8, cut, "the column has the room for it and for the line of instructions")
                            else:
                                self.assertLessEqual(cut + 2 * (pg["col"] + 0.125), area["w"] + 0.002, "the wheel in the middle")
                                self.assertGreaterEqual(pg["col"], 1.6)
                        self.assertGreaterEqual(cut, was[x["paper"]][x["orient"]] - 0.01, "never smaller than before the strip")
                        sizes.setdefault((x["paper"], x["orient"]), set()).add(round(cut, 2))
                    elif pg["kind"] == "pointer":
                        a, st = pg["arrow"], pg["stand"]
                        self.assertLessEqual(0.86 + 0.12 + pg["h"] + 0.85 + (strip["h"] + GAP if strip else 0) + 0.3, area["h"] + 0.002)
                        self.assertLessEqual(a["y"] + a["h"], pg["h"])
                        length = 3 * st["panel"] + st["tab"]
                        self.assertGreaterEqual(st["panel"], 1.9)
                        self.assertGreaterEqual(a["h"], 2)
                        if st["dir"] == "v":
                            self.assertLessEqual(st["y"] + length, pg["h"] + 0.01)
                        else:
                            self.assertLessEqual(st["y"] + st["w"], pg["h"] + 0.01)
                            self.assertGreaterEqual(st["y"], a["y"] + a["h"])
                    else:
                        self.assertTrue(9 <= pg["pt"] <= 60)
                        listW = area["w"] - (0.25 + pg["col"] if pg["layout"] == "side" else 0)
                        listH = area["h"] - 1.06 - 0.12 - 0.3 - (strip["h"] + GAP if strip and pg["layout"] == "under" else 0)
                        self.assertLessEqual(x["widest"] * pg["pt"] / 72, listW - 0.9 + 0.03, "every prize on one line")
                        self.assertLessEqual(x["n"] * pg["pt"] * 1.75 / 72, listH + 0.02)
                        if pg["layout"] == "side":
                            self.assertLessEqual(strip["h"], listH, "the column has the room for it")
                            self.assertEqual(x["orient"], "landscape")
                            self.assertTrue(x["info"])
                            other = min(60, (area["h"] - 1.06 - 0.12 - 0.3 - x["full"]["h"] - GAP) / x["n"] * 72 / 1.75, (area["w"] - 0.9) * 72 / x["widest"])
                            self.assertGreater(pg["pt"], int(other * 2) / 2, "beside the list only where the words are bigger")
        for key, got in sizes.items():
            self.assertEqual(len(got), 1, f"the wheel's size is the same with the strip and without: {key} {got}")


BUILD_JS = r"""
process.env.ONLY = "games";
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r43-wheel-"));
try {
  const elev = new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js" });
  const pages = await elev.toJSON();
  const bingo = (await imp("src/_data/bingo.js")).default();
  const games = (await imp("src/_data/games.js")).default();
  const want = new Set(input.urls);
  out({ pages: Object.fromEntries(pages.filter((p) => want.has(p.url)).map((p) => [p.url, p.content])), info: bingo.info, games });
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""
_BUILT: dict = {}


def built(case: unittest.TestCase) -> dict:
    """The two games' pages (once for the module): {pages, info, games, soup: {url: BeautifulSoup}}."""
    if not _BUILT:
        urls = [*WHEEL.values(), *RAFFLE.values()]
        r = run_js(case, BUILD_JS, data={"urls": urls}, timeout=600,
                   env={"MONTHLY_NOW": DAY, "WHEEL_CSV": str(FIXTURE), "BINGO_WEEKLY": "", "STRICT_BUILD": "", "ONLY": ""})
        from bs4 import BeautifulSoup
        case.assertEqual([u for u in urls if u not in r["pages"]], [], "pages the build did not write")
        r["soup"] = {u: BeautifulSoup(r["pages"][u], "lxml") for u in urls}
        _BUILT.update(r)
    return _BUILT


class Built(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.b = built(self)
        self.s = i18n()

    def test_the_wheels_sample(self):
        info = self.b["info"]
        for L, url in WHEEL.items():
            soup = self.b["soup"][url]
            with self.subTest(lang=L):
                sheet = soup.select_one(".gm-sample .whl-sheet")
                self.assertEqual((sheet["data-layout"], "--m:0.4in" in sheet["style"]), ("under", True))
                svg = sheet.select_one("svg.whl-sheet-svg")
                d = float(re.search(r"width:([\d.]+)in", svg["style"]).group(1))
                trim = float(re.search(r"margin:-([\d.]+)in", svg["style"]).group(1))
                self.assertAlmostEqual(d - 2 * trim, 7.7, delta=0.003, msg="the cut circle touches the margins")
                # the line of instructions under the wheel, not in the small print
                body = sheet.select_one(".whl-sheet-body")
                self.assertEqual(body.select_one(".whl-sheet-how").get_text(), self.s["wheel.sheet.cut"][L])
                foot = sheet.select_one(".gm-sheet-foot")
                self.assertEqual([(p["class"], p.get_text()) for p in foot.select("p")],
                                 [(["gm-sheet-meta"], self.s["wheel.title"][L]), (["gm-sheet-copy"], f"©{NB}2026 {self.b['games']['site']}")])
                self.assertEqual(foot.select_one(".gm-sheet-copy")["data-lastmod"], "skip")
                # the strip, between them: the settings' own words, the longest form
                strip = sheet.select_one(":scope > .gm-sheet-info")
                has = bool(info.get("email") or info.get("site") or info.get("gvMeeting") or info.get("committeeMeeting"))
                self.assertEqual(strip is not None, has)
                if not has:
                    continue
                self.assertEqual([c.get("class")[0] for c in sheet.find_all(recursive=False)],
                                 ["gm-sheet-head", "whl-sheet-body", "gm-sheet-info", "gm-sheet-foot"])
                self.assertIn("--iw:7.7in;--ih:0.86in;--iq:0.6in", strip["style"])
                want = []
                for key, label in (("gvMeeting", "gv_meeting"), ("committeeMeeting", "committee_meeting")):
                    if info.get(key):
                        want.append(self.s["bingo.card." + label][L] + ": " + info[key][L])
                want.append(self.s["bingo.card.write_us"][L] + ": " + " · ".join(x for x in (info.get("email"), info.get("site")) if x))
                self.assertEqual([p.get_text().replace(NB, " ") for p in strip.select(".gm-sheet-info-li")], [w.replace(NB, " ") for w in want])
                if (info.get("home") or {}).get(L):
                    self.assertEqual(strip.select_one("figure use")["href"], f"#gm-qr-{L}")

    def test_the_wheels_switch_and_data(self):
        for L, url in WHEEL.items():
            soup = self.b["soup"][url]
            with self.subTest(lang=L):
                switch = soup.select("input.gm-info-switch")
                self.assertEqual(len(switch), 1)
                self.assertEqual(switch[0].parent.get_text(strip=True), self.s["games.ui.info"][L])
                group = switch[0].find_parent("fieldset")
                self.assertIn(self.s["wheel.g_print"][L], group.select_one(".gm-legend").get_text(" ", strip=True))
                self.assertIsNotNone(soup.find(id=switch[0]["aria-describedby"]))
                data = json.loads(soup.select_one("script#wheel-data").string)
                self.assertEqual(data["name"], {k: self.s["wheel.title"][k] for k in LANGS})
                # the line under the wheel, in presentation mode too: its words the script's (the year of the moment)
                copy = soup.select(".whl-play > .whl-copy")
                self.assertEqual([(c["x-text"], c.get_text()) for c in copy], [("copyright()", "")])
                # nothing typed that prints has a limit of characters but the title and a prize (what a segment holds).
                # Read in the page's text: a prize's box is in an x-for <template>, whose content lxml 6.2 (GitHub's
                # runner) keeps out of the tree it gives
                self.assertEqual(sorted(re.findall(r'maxlength="(\d+)"', self.b["pages"][url])), ["28", "60"])

    def test_the_raffles_printed_foot(self):
        for L, url in RAFFLE.items():
            soup = self.b["soup"][url]
            with self.subTest(lang=L):
                foot = soup.select(".rfl-table > tfoot.rfl-print-foot")
                self.assertEqual(len(foot), 1)
                self.assertEqual(foot[0]["aria-hidden"], "true")
                self.assertEqual(foot[0].select_one("td")["colspan"], str(len(soup.select(".rfl-table thead th"))))
                self.assertIsNotNone(foot[0].select_one(".gm-sheet.rfl-paper > .rfl-paper-info[x-ref=printInfo]"))
                self.assertEqual([p["x-text"] for p in foot[0].select(".gm-sheet-foot p")], ["printHead", "printCopy"])
                switch = soup.select("input.gm-info-switch")
                self.assertEqual(len(switch), 1)
                self.assertEqual(switch[0].parent.get_text(strip=True), self.s["games.ui.info"][L])
                self.assertIsNone(switch[0].find_parent("fieldset"), "never locked with the setup: it is for the print")
                self.assertIsNotNone(switch[0].find_parent(class_="rfl-history"), "under the list it is about")
                help_ = self.s["raffle.info_help"][L]
                if switch[0].has_attr("disabled"):     # (round 44: greyed out, on, while the owner requires the strip)
                    help_ += " " + self.s["raffle.info_always"][L]     # (the list's own words: Safari prints its foot once)
                self.assertEqual(soup.find(id=switch[0]["aria-describedby"]).get_text(), help_)
                self.assertEqual([c["x-text"] for c in soup.select(".rfl-present .rfl-present-copy")], ["copyright()"])
                self.assertEqual([c["x-text"] for c in soup.select(".rfl-draw > .rfl-site")], ["copyright()"], "on the page itself too")
                # still no Print button, and no container of sheets
                self.assertEqual(soup.select(".gm-print, .gm-print-btn"), [])

    def test_the_words_say_what_prints(self):
        self.assertIn("browser", self.s["raffle.info_help"]["en"])
        self.assertIn("navegador", self.s["raffle.info_help"]["es"])
        for k in ("wheel.sheet.cut", "wheel.sheet.pointer_steps"):
            for L in LANGS:
                self.assertTrue(self.s[k][L])


class Files(unittest.TestCase):
    def test_the_styles(self):
        raffle, wheel, games = (read("src", "assets", "css", "areas", f + ".css") for f in ("raffle", "prize-wheel", "games"))
        self.assertIn("@page rfl-list { margin: 0.4in; }", raffle, "0.4 in, on a page of its own name")
        self.assertIn(".rfl-page { page: rfl-list; --gutter: 0px; padding: 0 !important; }", raffle, "no room under it for a notice of the screen: no blank page")
        self.assertNotRegex(raffle, r"@page\s*\{")
        self.assertNotIn("zoom", wheel, "the sample prints at its real size")
        self.assertRegex(games, r"\.gm-seg > button \{[^}]*max-width: 100%", "a long choice wraps inside its button (320 px, Spanish)")

    def test_the_scripts(self):
        wheel, raffle = read("src", "assets", "js", "prize-wheel.js"), read("src", "assets", "js", "raffle.js")
        for name, js in (("prize-wheel.js", wheel), ("raffle.js", raffle)):
            with self.subTest(file=name):
                self.assertIn("U.contactStrip(", js)
                self.assertIn("U.fitInfo(", js)
                self.assertIn("U.copyright()", js)
                self.assertIn("U.onFonts(", js)
                self.assertNotIn(".innerHTML", js)
        # the © line of the page and of presentation mode is worked out again whenever that view opens or closes (what it
        # reads: an x-text runs again when it changes) — never once for the whole life of the page
        self.assertRegex(wheel, r"copyright: function \(\) \{ return this\.presenting !== undefined && U \? U\.copyright\(\) : \"\"; \}")
        self.assertRegex(raffle, r"copyright: function \(\) \{ return this\.present !== undefined && U \? U\.copyright\(\) : \"\"; \}")


if __name__ == "__main__":
    unittest.main()
