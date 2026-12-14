"""Round 43 · Bingo (/games/bingo/): what the owner's requests of December 3, 2026 change on its cards — the offline
checks (the cards' core in Node.js, the two pages as built). What a browser draws, measures and prints is
tests/browser/test_r43_bingo.py; the rest of Bingo: tests/test_r34_bingo.py; what the games share: tests/test_r43_games.py.

  * Copyright — the sample card's small print ends with "© <the build's year> <the site>" (games.copyright), never broken
                inside, marked data-lastmod="skip" (the year moves with the clock, not with the page); bingo.js works
                the year out whenever it draws a card; no page says "Find more at …".
  * OwnWords  — "How to play" in one's own words: the box has no limit of characters, its help and the line
                under it (aria-describedby; said when the typing rests) are there, the line's words are the other games' very own
                (games.ui.intro_fits / intro_cut), and the page still loads neither games-core.js nor games-ui.js
                (bingo.js has the few lines it needs of them: its header says which).
  * Core      — GVBingo.rulesLines: the same answer as GVGames.introLines (and normalize().rules as introText), whatever
                is given; a link of before this round and one of 1,000 characters open, a longer one is ignored; cardPlan
                counts two lines across the card for typed words, and nothing else changes without them.
  * Strip     — the sample's "Write to us" line: the same words, each address kept whole while its line has room.
  * Paper     — areas/bingo.css: no automatic hyphens on a card but a square's own last resort, no room under the sheets
                for a notice of the screen.

The build: the twelve games' pages, as tests/test_r43_games.py builds them (a few seconds). Skipped without Node.js or
the site's npm packages (npm ci).

    python -m unittest tests.test_r43_bingo -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import run_js  # noqa: E402
from test_r43_games import DAY, LANGS, NB, built, i18n, read  # noqa: E402

CODE = "GV65"                        # the sample's game code (eleventy/filters/bingo-sample.js)
LOAD = r"""
import vm from "node:vm";
const load = (file) => { const c = vm.createContext({ console }); vm.runInContext(fs.readFileSync(file, "utf8"), c, { filename: file }); return c; };
const B = load("src/assets/js/bingo-core.js").GVBingo, G = load("src/assets/js/games-core.js").GVGames;
const plain = (v) => (v === undefined ? null : JSON.parse(JSON.stringify(v)));
"""


def core(case: unittest.TestCase, js: str, data=None):
    return run_js(case, LOAD + js, data=data, needs_modules=False)


class Copyright(unittest.TestCase):
    def test_the_samples_small_print(self):
        b, s = built(self), i18n()
        site = b["games"]["site"]
        for L in LANGS:
            with self.subTest(lang=L):
                metas = b["soup"][L, "bingo"].select(".bgo-sample .bgo-foot .bgo-meta")
                self.assertEqual(len(metas), 1)
                foot = s["bingo.card.foot"][L].replace("{n}", "1").replace("{total}", "1").replace("{code}", CODE)
                self.assertEqual(metas[0].get_text(), f"{foot} · ©{NB}{DAY[:4]} {site}")
                copy = metas[0].select_one("span")
                self.assertEqual((copy["class"], copy["data-lastmod"]), (["bgo-nb"], "skip"))
                self.assertEqual(copy.get_text(), b["games"]["copyright"], "the build's own line (src/_data/games.js)")

    def test_the_builder_works_the_year_out_when_it_draws(self):
        js = read("src", "assets", "js", "bingo.js")
        fn = re.search(r"\n  function copyright\(site\) \{(.*?)\}\n", js, re.S).group(1)
        self.assertIn("todayCentral().slice(0, 4)", fn, "today, by Central time")
        card = js[js.index("\n  function buildCard("):js.index("\n  /** The dashed cut lines")]
        self.assertIn("copyright(info.site)", card, "asked for each card")
        self.assertIn(".bgo-nb { white-space: nowrap; }", read("src", "assets", "css", "areas", "bingo.css"))

    def test_nothing_says_find_more_at(self):
        for L in LANGS:
            self.assertNotRegex(built(self)["pages"][("/es" if L == "es" else "") + "/games/bingo/"], r"Find more at|Encuentra más en")
        for f in ("bingo.js", "bingo-core.js"):
            self.assertNotRegex(read("src", "assets", "js", f), r"Find more at|Encuentra más en")


class OwnWords(unittest.TestCase):
    def test_the_box_and_its_lines(self):
        b, s = built(self), i18n()
        for L in LANGS:
            soup = b["soup"][L, "bingo"]
            with self.subTest(lang=L):
                box = soup.select_one("textarea#bgo-rules")
                self.assertFalse(box.has_attr("maxlength"), "the card decides, not a number of characters")
                self.assertEqual(box["aria-describedby"].split(), ["bgo-rules-help", "bgo-rules-note"])
                self.assertEqual(soup.select_one("#bgo-rules-help").get_text(), s["bingo.f_rules_help"][L])
                note = soup.select_one("#bgo-rules-note")
                self.assertEqual(note["x-effect"], "showNote($el, ownNote())", "as under the other games' boxes: said when the typing rests")
                self.assertFalse(note.has_attr("aria-live"), "never at every key")
                self.assertFalse(note.has_attr("x-show"), "always there: the box's aria-describedby names it")
                self.assertNotRegex(read("src", "assets", "css", "areas", "bingo.css"), r"\.bgo-own-note:empty[^}]*display")
                label = soup.select_one('label[for="bgo-rules"]')
                self.assertEqual(label.get_text(), s["bingo.f_rules_text"][L])
                data = json.loads(soup.select_one("script#bingo-data").string)
                self.assertEqual(data["intro"], {"fits": s["games.ui.intro_fits"][L], "cut": s["games.ui.intro_cut"][L]})
                self.assertIn("{words}", data["intro"]["cut"])

    def test_the_old_limits_are_gone(self):
        js, njk = read("src", "assets", "js", "bingo.js"), read("src", "pages", "games-bingo.njk")
        self.assertNotRegex(js, r"RULES_COMPACT_MAX|rulesCut")
        self.assertNotIn('maxlength="320"', njk)
        self.assertNotIn("bingo.f_rules_long", i18n())

    def test_the_page_loads_no_shared_game_code(self):
        for L in LANGS:
            srcs = [x.get("src", "") for x in built(self)["soup"][L, "bingo"].select("script[src]")]
            self.assertTrue(any("bingo-core" in x for x in srcs), srcs)
            self.assertEqual([x for x in srcs if re.search(r"games-(core|ui)", x)], [])


class Core(unittest.TestCase):
    def test_the_same_rule_as_the_other_games(self):
        r = core(self, r"""
          const values = ["Find  the words.", "  Circle it.\n\n  Cross it off.\nShow it.  ", "a\r\nb", "x\u0007y\tz", "\n\n", "", null, 12, {}, ["a"],
                          "w ".repeat(900), "🍇".repeat(600), "end\ud83c", "a\n".repeat(300), "<b>&amp;</b> $&", "\u2028x"];
          out({ same: values.map((v) => B.rulesLines(v) === G.introLines(v)),
                kept: values.filter((v) => typeof v === "string").map((v) => B.normalize({ rules: v }).rules === G.introText(v)),
                max: [B.TEXT_MAX.rules, G.INTRO_MAX], lines: values.slice(0, 5).map((v) => B.rulesLines(v)),
                stable: values.every((v) => B.rulesLines(B.rulesLines(v)) === B.rulesLines(v)) });""")
        self.assertEqual(r["max"], [1000, 1000])
        self.assertEqual(r["lines"], ["Find the words.", "Circle it.\nCross it off. Show it.", "a\nb", "x y z", ""])
        self.assertEqual((set(r["same"]), set(r["kept"]), r["stable"]), ({True}, {True}, True), r)

    def test_the_link(self):
        r = core(self, r"""
          const N = (rules, more) => B.normalize(Object.assign({ code: "K7Q2", rules }, more || {}));
          const texts = ["Short.", "Line one\nLine two\nLine three & four = 7 #1", "w".repeat(321), "ñ ".repeat(500)];
          const back = texts.map((t) => B.fromHash(B.encode(N(t))).rules);
          out({ texts, back, old: B.fromHash("#grid=5x5&code=K7Q2&lang=en&rules=Old%20words%0Aon%20two%20lines&howto=1").rules,
                over: plain(B.fromHash("#grid=4x4&code=K7Q2&rules=" + "x".repeat(1001))), len: B.encode(N("🍇".repeat(600))).length });""")
        self.assertEqual(r["back"], r["texts"])
        self.assertEqual(r["old"], "Old words\non two lines", "a link of before this round")
        self.assertEqual((r["over"]["rules"], r["over"]["rows"]), ("", 4), "a value that is too long is ignored, the rest is read")
        self.assertLess(r["len"], 8000, "a link stays a link")

    def test_the_plan_counts_two_lines_across_the_card(self):
        r = core(self, r"""
          const seen = [];
          for (const orient of ["portrait", "landscape"]) for (const perSheet of [1, 2, 4]) for (const showInfo of [true, false]) {
            const base = { rows: 4, cols: 4, orient, perSheet, showInfo };
            const P = (more) => plain(B.cardPlan(Object.assign({}, base, more || {})));
            seen.push({ none: P(), blank: P({ rules: " \n " }), own: P({ rules: "My own words." }), off: P({ rules: "My own words.", showRules: false }),
                        offNone: P({ showRules: false }) });
          }
          out(seen);""")
        self.assertEqual(len(r), 12)
        for x in r:
            self.assertEqual((x["none"]["own"], x["blank"]), (0, x["none"]), "nothing typed: ours, as ever")
            self.assertGreater(x["none"]["rules"], 0)
            self.assertEqual(x["own"]["rules"], 0, "typed words take the place of ours")
            self.assertGreater(x["own"]["own"], 0)
            self.assertEqual(x["off"], x["offNone"], "How to play switched off: typed words change nothing")
            self.assertLessEqual(x["own"]["cell"], x["off"]["cell"], "their two lines take some of the grid's room")


class Strip(unittest.TestCase):
    def test_the_samples_addresses_are_kept_whole(self):
        b, s = built(self), i18n()
        info = b["info"]
        for L in LANGS:
            line = b["soup"][L, "bingo"].select(".bgo-sample .bgo-info .bgo-li")[-1]
            with self.subTest(lang=L):
                addresses = [x for x in (info.get("email"), info.get("site")) if x]
                self.assertEqual(line.get_text(), s["bingo.card.write_us"][L] + ": " + " · ".join(addresses))
                spans = [x.get_text().removesuffix(" ·") for x in line.select(".bgo-ad")]
                self.assertEqual(spans, addresses)
        self.assertIn(".bgo-ad { display: inline-block; max-width: 100%; }", read("src", "assets", "css", "areas", "bingo.css"))


class Paper(unittest.TestCase):
    def test_a_card_is_printed_paper(self):
        # (as areas/games.css: main.css's automatic hyphens are a phone's, a page of paper is wider; the room the body keeps
        # under a notice of the screen printed a blank page at the end. A square's last resort keeps its own hyphens)
        css = read("src", "assets", "css", "areas", "bingo.css")
        rule = css.index(".bgo-card, .bgo-card * { hyphens: manual; }")
        for last in (".bgo-w.is-hy { overflow-wrap: anywhere; hyphens: auto; }", ".bgo-lab.is-hy { overflow-wrap: anywhere; hyphens: auto; }"):
            self.assertGreater(css.index(last), rule)
        body = re.search(r':root\[data-print="bingo"\] body \{([^}]*)\}', css[css.index("@media print {"):]).group(1)
        self.assertIn("padding: 0 !important;", body)


if __name__ == "__main__":
    unittest.main()
