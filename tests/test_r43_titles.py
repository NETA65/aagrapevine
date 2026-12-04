"""Round 43 · Missing Titles (/games/missing-titles/): the Meetings & contact strip, "© <year> grapevine.neta65.org" and
the typed instructions on every kind of its pages — the offline checks (the core in Node.js, on tests/
test_r40_missing_titles.py's own books, and the built page). What a browser draws and prints is
tests/browser/test_r43_titles.py; what every game shares is tests/test_r43_games.py; the game's rules are
tests/test_r40_missing_titles.py.

  * Settings     — info (on at first) and intro (as typed; 1000 characters at most, only so that a link stays a link) in
                   the settings and the link; a link or saved settings from before have neither: the defaults.
  * Strip        — every format, difficulty, paper, orientation and count of covers: a strip on every sheet (across the
                   page, at the list's right or in a column), show card and list of titles, at least one in every set of memory cards and on each of its pages that has the
                   room, none on an answer key, none when it is off; its box is GVGames.infoBox's own, inside the page;
                   memory cards and covers stay within the stated sizes of those without it; the key has its sheet's
                   rows, columns and list, its covers never smaller.
  * Instructions — the game's own line for each format and level (plan().intro: the box's placeholder), the typed one in
                   its place on every page that prints it (plan().pages[].how), two lines of room at most whatever is
                   typed; Hard show cards, which have no page of titles, print it over the card.
  * Foot         — our site once, with its © and year; the books' line; the covers' credit as it was.
  * Maker        — the pages one at a time (the print's) are pages()'.
  * Built        — the form has the Instructions box (no limit of characters) and the switch; the no-JavaScript sample
                   has the strip of the page's language, the © line the dates of the sitemap leave out, the 0.4 in margin.
"""
from __future__ import annotations

import itertools
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_r40_missing_titles import CREDIT_GV, LANGS, URLS, built, core, i18n  # noqa: E402

NB = "\u00a0"
COPY = f"©{NB}2026 grapevine.neta65.org"
LONG = ("Look at each cover with a friend from your home group and write the number of its title in the box; then share one "
        "thing that helped you this week. ") * 12
# every page of every format, with and without the strip
SWEEP = r"""
const res = [];
for (const c of input.cases) {
  const s = T.normalize(Object.assign({ code: "K7Q2" }, c), { lang: c.lang });
  const w = WORDS[s.lang];
  const run = (over) => { const x = T.normalize(Object.assign({}, s, over), { lang: s.lang });
    return { info: plain(T.plan(B, x, w, { copy: input.copy, site: "grapevine.neta65.org" })), pages: plain(T.pages(B, x, w, { copy: input.copy, site: "grapevine.neta65.org" })) }; };
  const on = run({ info: true }), off = run({ info: false });
  const boxes = on.pages.filter((p) => p.strip).map((p) => { const b = p.strip.box; return JSON.stringify(b) === JSON.stringify(plain(G.infoBox(b.w, b))); });
  res.push({ s: plain(s), on, off, boxes });
}
out(res);
"""


def cases() -> list[dict]:
    out = []
    for lang, paper, orient, level in itertools.product(LANGS, ("letter", "a4"), ("portrait", "landscape"), ("easy", "medium", "hard")):
        at = {"lang": lang, "paper": paper, "orient": orient, "level": level, "pubs": "both", "key": True}
        out += [{**at, "format": "sheet", "count": n} for n in (6, 12, 16, 60)]
        out += [{**at, "format": "memory", "count": n, "sheets": 2} for n in (6, 9, 12, 16)]
        out += [{**at, "format": "show", "count": 6, "per": n} for n in (1, 2)]
    return out


class Settings(unittest.TestCase):
    def test_the_two_settings_and_the_link(self):
        r = core(self, r"""
          const N = (raw) => plain(T.normalize(raw, { lang: "en" }));
          const back = (raw) => plain(T.fromHash(T.encode(T.normalize(raw, { lang: "en" })), { lang: "en" }));
          const typed = "Line one, with a comma & 50 %\nLínea dos — “¿sí?”";
          out({ def: [N({}).info, N({}).intro], off: back({ info: false }).info, zero: plain(T.fromHash("#code=K7Q2&info=0", { lang: "en" })).info,
                intro: back({ intro: typed }).intro === typed, long: back({ intro: "x".repeat(5000) }).intro.length,
                crlf: N({ intro: "a\r\nb\u0007c" }).intro, junk: [N({ intro: ["a"] }).intro, N({ intro: 5, info: "x" }), N({ intro: null }).intro],
                // a link and saved settings from before round 43: neither key — and the old link still opens the same game
                old: plain(T.fromHash("#pubs=gv&lang=en&level=medium&format=sheet&count=9&per=1&sheets=1&same=0&code=K7Q2&key=1&paper=letter&orient=portrait&title=&name=1&ink=color", { lang: "en" })),
                saved: N({ pubs: "lv", lang: "es", level: "hard", code: "GV65", title: "Uno" }), comma: plain(T.fromHash("#code=K7Q2&intro=a,b", { lang: "en" })).intro });""")
        self.assertEqual(r["def"], [True, ""])
        self.assertEqual((r["off"], r["zero"]), (False, False))
        self.assertTrue(r["intro"], "line breaks, commas and accents survive the link")
        self.assertEqual(r["long"], 1000)
        self.assertEqual(r["crlf"], "a\nb c")
        self.assertEqual((r["junk"][0], r["junk"][1]["intro"], r["junk"][1]["info"], r["junk"][2]), ("a", "5", True, ""))
        self.assertEqual((r["old"]["info"], r["old"]["intro"], r["old"]["count"], r["old"]["level"]), (True, "", 9, "medium"))
        self.assertEqual((r["saved"]["info"], r["saved"]["intro"], r["saved"]["title"]), (True, "", "Uno"))
        self.assertEqual(r["comma"], "a,b", "a link whose commas an app decoded, as the other games read it")


_SWEPT: list = []


def swept(case: unittest.TestCase) -> list:
    """SWEEP's answer, once for the module."""
    if not _SWEPT:
        _SWEPT.extend(core(case, SWEEP, data={"cases": cases(), "copy": COPY}))
    return _SWEPT


class Strip(unittest.TestCase):
    def test_where_it_is_and_where_it_is_not(self):
        for c in swept(self):
            s = c["s"]
            where = {k: s[k] for k in ("format", "level", "count", "per", "paper", "orient", "lang")}
            with self.subTest(**where):
                self.assertTrue(all(c["boxes"]), "each box GVGames.infoBox's own")
                self.assertEqual([p["strip"] for p in c["off"]["pages"]], [None] * len(c["off"]["pages"]), "off: no strip")
                self.assertEqual([(p["kind"], p["sub"], p["set"], p["page"]) for p in c["on"]["pages"]],
                                 [(p["kind"], p["sub"], p["set"], p["page"]) for p in c["off"]["pages"]], "never another page for it")
                keys = [p for p in c["on"]["pages"] if p["kind"] == "key"]
                self.assertTrue(keys)
                self.assertTrue(all(p["strip"] is None for p in keys), "no strip on an answer key")
                game = [p for p in c["on"]["pages"] if p["kind"] != "key"]
                self.assertEqual((c["on"]["info"]["bare"], c["off"]["info"]["bare"]), (any(not p["strip"] for p in game), False),
                                 "pages of cards too full for it: the line under the switch says so")
                if s["format"] != "memory":
                    self.assertTrue(all(p["strip"] for p in game), "on every page of the game")
                else:
                    for n in {p["set"] for p in game}:
                        self.assertTrue(any(p["strip"] for p in game if p["set"] == n), "once a set at the least")
                for p in game:
                    st = p["strip"]
                    if not st:
                        continue
                    b, W = st["box"], p["paper"]["area"]["w"]
                    self.assertGreaterEqual(b["qr"], 0.6)
                    self.assertGreaterEqual(b["min"], 7)
                    self.assertFalse(b["large"])
                    if st["at"] == "foot":
                        self.assertEqual(b["w"], W, "across the page")
                    else:
                        self.assertEqual(st["at"], "side")
                        self.assertGreaterEqual(b["w"], 1.7 if p["kind"] == "memory" else 2.2, "wide enough to say the place")
                        self.assertLess(b["w"], W / 2)

    def test_under_the_covers_and_the_list_where_it_costs_nothing(self):
        """In landscape, with the list beside the covers, the strip is in a column under the list — or across the page under
        both, where the covers are as wide as they can be and leave that room (15 books in two languages' own words: Spanish
        printed shorter ones in the column, beside an empty foot)."""
        seen = 0
        for c in swept(self):
            s, p = c["s"], c["on"]["pages"][0]
            if p["kind"] != "sheet" or p["layout"] != "side" or p["strip"]["at"] != "foot":
                continue
            seen += 1
            with self.subTest(level=s["level"], count=s["count"], paper=s["paper"], lang=s["lang"]):
                W, H, g = p["paper"]["area"]["w"], p["paper"]["area"]["h"], p["grid"]
                self.assertAlmostEqual(g["cell"], (W - p["side"] - 0.25 - (g["cols"] - 1) * g["gap"]) / g["cols"], delta=0.03, msg="the width decides the covers' size")
                tall = max(g["rows"] * g["cell"] + (g["rows"] - 1) * g["gap"], 0.22 + p["list"]["h"])
                self.assertLess(tall + p["strip"]["box"]["room"], H - 1.2, "room for all of it")
        self.assertGreater(seen, 1)

    def test_the_covers_and_the_cards_stay_big(self):
        """A strip never makes a memory card more than a tenth smaller (a little over 2 inches still), a show card's
        cover not at all, a sheet's covers not more than about a third — and never under 0.7 in with every cover of both
        stores on one sheet."""
        for c in swept(self):
            s = c["s"]
            for a, b in zip(c["on"]["pages"], c["off"]["pages"]):
                with self.subTest(format=s["format"], kind=a["kind"], level=s["level"], count=s["count"], paper=s["paper"], orient=s["orient"]):
                    if a["kind"] == "memory":
                        self.assertGreaterEqual(a["grid"]["card"], 0.9 * b["grid"]["card"])
                        self.assertGreaterEqual(a["grid"]["card"], 2.0)
                        # a full page shares its room with the strip only when no page of the set has an empty row for it
                        free = any(p["grid"]["used"] < p["grid"]["rows"] for p in c["off"]["pages"] if p["kind"] == "memory")
                        if free:
                            self.assertEqual(a["grid"]["card"], b["grid"]["card"], "an empty row holds it: the cards as they were")
                            if not (a["strip"] and a["strip"]["at"] == "side"):
                                self.assertEqual(bool(a["strip"]), a["grid"]["used"] < a["grid"]["rows"])
                    elif a["kind"] == "show":
                        self.assertGreaterEqual(a["cover"], 0.94 * b["cover"])
                        self.assertGreaterEqual(a["cover"], 4.1)
                    elif a["kind"] == "sheet":
                        self.assertGreaterEqual(a["grid"]["cell"], 0.66 * b["grid"]["cell"])
                        self.assertGreaterEqual(a["grid"]["cell"], 0.7 if s["count"] > 24 else 0.9)
                        if a["list"]:
                            self.assertGreaterEqual(a["list"]["pt"], 7)

    def test_the_strip_at_the_lists_right(self):
        """Where a strip across the page would make the covers much smaller, it stands at the right of the list under them
        (layout "row"): 9 and 16 covers on paper held upright are then within a tenth of their size without it."""
        r = core(self, SWEEP, data={"cases": [
            {"lang": lang, "paper": paper, "orient": "portrait", "level": "easy", "pubs": "both", "format": "sheet", "count": n, "key": True}
            for lang in LANGS for paper in ("letter", "a4") for n in (9, 16)], "copy": COPY})
        rows = 0
        for c in r:
            s, sheet, key = c["s"], c["on"]["pages"][0], c["on"]["pages"][1]
            with self.subTest(lang=s["lang"], paper=s["paper"], count=s["count"]):
                self.assertGreaterEqual(sheet["grid"]["cell"], 0.9 * c["off"]["pages"][0]["grid"]["cell"])
                self.assertNotEqual(sheet["layout"], "side")
                if sheet["layout"] != "row":
                    continue
                rows += 1
                W, g, lst = sheet["paper"]["area"]["w"], sheet["grid"], sheet["list"]
                self.assertEqual((sheet["strip"]["at"], sheet["strip"]["box"]["w"]), ("side", sheet["side"]))
                self.assertGreaterEqual(sheet["strip"]["box"]["w"], 2.2)
                wide = W - sheet["side"] - 0.25                        # the list's own width
                self.assertGreaterEqual((wide - (lst["colsN"] - 1) * 0.22) / lst["colsN"], 1.7 - 1e-6)
                self.assertEqual((key["layout"], key["side"], key["list"]), ("row", sheet["side"], lst), "its key: the list where the sheet has it")
                self.assertIsNone(key["strip"])
                for p in (sheet, key):
                    grid_h = g["rows"] * p["grid"]["cell"] + (g["rows"] - 1) * g["gap"]
                    self.assertLess(grid_h + 0.16 + max(0.22 + lst["h"], p["strip"]["box"]["h"] if p["strip"] else 0), p["paper"]["area"]["h"] - 1.2)
        self.assertGreaterEqual(rows, 4, "a strip at the list's right on paper held upright")

    def test_the_key_is_its_sheet(self):
        """An answer key shows the covers and the list where its sheet has them — checking goes cover by cover —, without
        the strip and the name line, so never smaller."""
        seen = 0
        for c in swept(self):
            if c["s"]["format"] != "sheet":
                continue
            sheets = {p["set"]: p for p in c["on"]["pages"] if p["kind"] == "sheet"}
            for k in (p for p in c["on"]["pages"] if p["kind"] == "key"):
                sh = sheets[k["set"]]
                with self.subTest(level=c["s"]["level"], count=c["s"]["count"], orient=c["s"]["orient"]):
                    self.assertEqual((k["grid"]["cols"], k["grid"]["rows"], k["grid"]["lines"], k["layout"], k["side"]),
                                     (sh["grid"]["cols"], sh["grid"]["rows"], sh["grid"]["lines"], sh["layout"], sh["side"]))
                    self.assertEqual(k["list"], sh["list"])
                    self.assertGreaterEqual(k["grid"]["cell"], sh["grid"]["cell"])
                    self.assertFalse(k["name"])
                    seen += 1
        self.assertGreater(seen, 50)


class Instructions(unittest.TestCase):
    def test_the_games_own_line_the_typed_one_and_their_room(self):
        strings = i18n()
        own = {("sheet", lv): f"intro_{lv}" for lv in ("easy", "medium", "hard")}
        own |= {("memory", "easy"): "memory_intro", ("memory", "medium"): "memory_medium", ("memory", "hard"): "memory_hard",
                ("show", "easy"): "show_list_intro", ("show", "medium"): "show_list_medium", ("show", "hard"): ""}
        r = core(self, r"""
          const res = {};
          for (const L of ["en", "es"]) for (const format of ["sheet", "memory", "show"]) for (const level of ["easy", "medium", "hard"]) {
            const run = (intro, over) => { const s = T.normalize(Object.assign({ lang: L, pubs: "both", format, level, count: 9, code: "K7Q2", key: true, intro }, over), { lang: L });
              return { info: plain(T.plan(B, s, WORDS[L], {})), pages: plain(T.pages(B, s, WORDS[L], {})) }; };
            res[[L, format, level].join(":")] = { own: run(""), typed: run("Name each book."), lines: run("One\nTwo\nThree"), long: run(input.long),
                                                  wild: run("x".repeat(1000)) };
          }
          out(res);""", data={"long": LONG})
        for key, c in r.items():
            L, fmt, level = key.split(":")
            with self.subTest(lang=L, format=fmt, level=level):
                k = own[fmt, level]
                want = strings["titles.sheet." + k][L] if k else ""
                self.assertEqual({c[x]["info"]["intro"] for x in c}, {want}, "the box's placeholder, whatever is typed")
                for name, text in (("own", want), ("typed", "Name each book."), ("lines", "One\nTwo Three"), ("long", LONG.strip()[:1000].strip())):
                    heads = [(i["how"], (p.get("head") or {}).get("intro", "")) for i, p in zip(c[name]["info"]["pages"], c[name]["pages"])]
                    for how, intro in heads:
                        self.assertEqual(intro, text if how else "", name)
                    self.assertEqual(any(how for how, _ in heads), bool(text), name)
                # whatever is typed, two lines of room at the most: the same page for 12 sentences, 1000 letters and two lines
                for x in ("long", "wild"):
                    for p, q in zip(c[x]["pages"], c["lines"]["pages"]):
                        for f in ("grid", "cover", "layout"):
                            a, b = p.get(f), q.get(f)
                            if isinstance(a, dict):
                                a, b = ({k2: v for k2, v in d.items() if k2 != "head"} for d in (a, b))
                            self.assertEqual(a, b, f"{x} {p['kind']} {f}")


class Foot(unittest.TestCase):
    def test_our_site_with_its_copyright_and_the_shops_address(self):
        strings = i18n()
        for c in swept(self):
            L = c["s"]["lang"]
            for p in c["on"]["pages"]:
                f = p["foot"]
                self.assertEqual((f["copy"], f["credit"]), (COPY, CREDIT_GV[L]))
                self.assertEqual(f["books"], strings["titles.sheet.books"][L].replace("{site}", "grapevine.neta65.org"))
                self.assertTrue(f["books"].endswith(": grapevine.neta65.org" + ("/es/shop/" if L == "es" else "/shop/")), "an address one can type from paper")


class Maker(unittest.TestCase):
    def test_one_page_at_a_time_is_the_same(self):
        r = core(self, r"""
          const res = [];
          for (const [format, level, orient] of [["sheet", "medium", "landscape"], ["sheet", "hard", "portrait"], ["memory", "easy", "portrait"], ["show", "hard", "landscape"]]) {
            const s = T.normalize({ format, level, orient, pubs: "both", count: 9, sheets: 3, code: "K7Q2", key: true, intro: "Typed" }, { lang: "en" });
            const m = T.maker(B, s, WORDS.en, { copy: input.copy, site: "grapevine.neta65.org" }), all = plain(T.pages(B, s, WORDS.en, { copy: input.copy, site: "grapevine.neta65.org" }));
            // (a page asked for again, and out of order, is the same page)
            const got = all.map((p, i) => plain(m.page(all.length - 1 - i))).reverse();
            res.push([JSON.stringify(got) === JSON.stringify(all), JSON.stringify(plain(m.info)) === JSON.stringify(plain(T.plan(B, s, WORDS.en, { copy: input.copy, site: "grapevine.neta65.org" }))),
                      m.page(all.length) === null, all.length]);
          }
          out(res);""", data={"copy": COPY})
        for same, info, none, n in r:
            self.assertEqual((same, info, none), (True, True, True))
            self.assertGreaterEqual(n, 6)


class Built(unittest.TestCase):
    def test_the_form_and_the_sample(self):
        b, s = built(self), i18n()
        for L, url in URLS.items():
            soup = b["soup"][url]
            with self.subTest(lang=L):
                box = soup.select_one("textarea#mtl-intro")
                self.assertIsNotNone(box)
                self.assertFalse(box.has_attr("maxlength"), "two lines on the sheet, never so many characters")
                self.assertEqual(soup.select_one("label[for=mtl-intro]").get_text(), s["games.ui.intro"][L])
                self.assertEqual(soup.select_one("#mtl-intro-note")["x-effect"], "window.GVGamesUI && GVGamesUI.showNote($el, introNote())")
                switch = soup.select_one("input.gm-info-switch")
                self.assertEqual(switch.parent.get_text(strip=True), s["games.ui.info"][L])
                some = soup.select_one("#gm-info-note")
                if switch.has_attr("disabled"):
                    # (round 44: the owner requires the strip — every page has it, so no such line: test_r44_games)
                    self.assertIsNone(some, "no page is ever too full for it")
                    self.assertEqual((switch["aria-describedby"], switch.get(":aria-describedby")), ("gm-info-help", None))
                else:
                    self.assertEqual((some.get_text(), some["x-show"]), (s["titles.info_some"][L], "ready && info().bare"),
                                     "pages too full for the strip: said under its switch")
                    self.assertIs(some.parent, switch.find_parent(class_="gm-field-row"), "in the switch's own row, under its line")
                    self.assertEqual((switch["aria-describedby"], switch[":aria-describedby"]),
                                     ("gm-info-help", "(ready && info().bare) ? 'gm-info-help gm-info-note' : 'gm-info-help'"),
                                     "in the switch's description while it shows: a screen reader hears it with the switch")
                sheet = soup.select_one(".gm-sample .gm-sheet.mtl-sheet")
                self.assertIn("--m:0.4in", sheet["style"])
                self.assertIn(sheet["data-layout"], ("under", "row"))
                foot = sheet.select_one(".gm-sheet-foot")
                self.assertEqual([p["class"] for p in foot.find_all(recursive=False)], [["gm-sheet-meta"], ["mtl-books"], ["gm-sheet-copy"], ["mtl-credit"]],
                                 "which sheet at the left, our site with its © at the right (as every game's), the covers' credit under them")
                copy = foot.select_one(".gm-sheet-copy")
                self.assertEqual((copy.get_text(), copy["data-lastmod"]), (b["copy"], "skip"), "the build's year never makes the page look changed")
                facts = json.loads(soup.select_one("script#gm-info").string)
                strip = sheet.select_one(".gm-sheet-info")
                has = any(facts["info"].get(k) for k in ("email", "site", "gvMeeting", "committeeMeeting"))
                self.assertEqual(strip is not None, has)
                if strip is not None:
                    self.assertEqual((strip["lang"], strip["data-large"]), (L, "0"))
                    self.assertRegex(strip["style"], r"--iq:0\.6in;--ipt:")
                    self.assertEqual(strip.select_one(".gm-sheet-info-h").get_text(), s["bingo.card.info_h"][L])
                    if sheet["data-layout"] == "row":
                        self.assertEqual(strip.find_previous_sibling().get("class"), ["mtl-list"], "at the list's right")
                        self.assertEqual(strip.parent["class"], ["mtl-row"])
                        self.assertIn("--i" + strip.parent["style"].replace("--side", "w") + ";", strip["style"], "as wide as its place")
                    else:
                        self.assertIn("--iw:7.7in;--ih:0.86in;", strip["style"])
                        self.assertEqual(strip.find_next_sibling().get("class"), ["gm-sheet-foot"], "over the small print")


if __name__ == "__main__":
    unittest.main()
