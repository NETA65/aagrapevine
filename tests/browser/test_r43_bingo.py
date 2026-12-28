"""Round 43 · Bingo's cards in a real browser (tests/browser/__init__.py says how to run these; the site server, the
browser and the helpers are test_site_in_browser.py's, the card's are test_r34_bingo.py's): what the owner's requests of
December 3, 2026 change on them. The built pages and the cards' core on their own: tests/test_r43_bingo.py.

  * Year     — "Card 1 of … · Game … · © 2026 <the site>" on every card, in the preview and on paper, both languages, 1, 2
               and 4 on a sheet: never broken inside, the year by Central time (New Year's Eve at 11 PM in Texas is still
               the old year, whatever the visitor's clock), worked out again when the same tab draws or prints after
               midnight; the sample without JavaScript has the build's. On one line or two on every card of a run alike
               ("Card 9 of 10" fits beside the line before it, "Card 10 of 10" does not: both take two).
  * OwnWords — "How to play" in one's own words: whatever is typed, two lines at most — across the card, its heading at
               their start, or in the place of ours when all of them fit on two lines there and the squares come out
               bigger so (a short line costs the squares nothing) —: as they are while they fit, smaller (7 pt at least),
               then cut after a whole word with "…"; the line under the box says what is left out, as under the other
               games' boxes; the box keeps every word; one typed line break kept; the same on paper; measured again with
               the paper, the orientation, the language and the cards on a sheet; emptied, ours comes back; a link and
               the saved settings of before this round open.
  * Printed  — with typed words, every kind of card (4×4 and 3×3 four on a sheet, 5×5 two and one, 10×10; Letter and A4,
               portrait and landscape, both languages, black and white too): exactly the sheets it says, each one page of
               the paper's size, nothing sticking out of a card, a square or the strip, no square under 6 pt — where two
               lines across would push one under it, two lines in the place of ours —, typed words 7 pt or more, every
               card of the run alike.
  * Strip    — the strip's "Write to us" line: an address is never broken while a line of its own would hold it, and no
               line of the strip starts with "·" (its meeting lines' neither: a Wednesday's card too).
  * Paper    — a card on a phone at 150 % text has the styles of a wide screen and of paper (no automatic hyphens but a
               square's own last resort), and a notice at the bottom of the screen prints no blank page.
  * Phone    — a 320 px phone at 150 % text, the box and its two lines: nothing scrolls sideways.

    GV_BROWSER_SITE=_site python -m unittest browser.test_r43_bingo -v     (from the tests folder)
"""
from __future__ import annotations

import json
import math
import unittest
from pathlib import Path
from urllib.parse import quote

from browser.test_r34_bingo import PRINTED, bingo_path, data, open_bingo, orient, pdf_pages, per_sheet, settle
from browser.test_site_in_browser import (S, SIDEWAYS, answered, new_context, setUpModule, tearDownModule,  # noqa: F401
                                          url)

ROOT = Path(__file__).resolve().parents[2]
UI = json.loads((ROOT / "src" / "_i18n" / "games.json").read_text(encoding="utf-8"))
BINGO = json.loads((ROOT / "src" / "_i18n" / "bingo.json").read_text(encoding="utf-8"))
NB = "\u00a0"
PAPER_PT = {"letter": (612.0, 792.0), "a4": (595.28, 841.89)}
WORDS = ("Fill a row, a column or a diagonal and bring your card to the Grapevine table by 3 PM. Every finished card goes in the basket "
         "for the drawing: one subscription and three books.")
LONG = WORDS + (" Then say hello to the person at the table, ask how a story gets into the magazine, and take a free copy home with you, "
                "one for yourself and one for your group.")

# a card's typed words as drawn (in `root`): their text, size and lines, whether they keep inside their place, where they are
OWN = r"""(root) => {
  const a = document.querySelector(root + " .bgo-card"), o = a.querySelector(".bgo-own-txt"), w = a.querySelector(".bgo-rules-txt");
  const e = o || a.querySelector(".bgo-own-box > .bgo-rules-txt"), p = e || w, note = document.getElementById("bgo-rules-note");
  return { across: !!o, place: o ? "across" : e ? "box" : "", text: w ? w.textContent : "",
           pt: p ? Math.round(parseFloat(getComputedStyle(p).fontSize) * 75) / 100 : 0,
           lines: e ? Math.round(e.clientHeight / parseFloat(getComputedStyle(e).lineHeight)) : 0,
           fits: !e || (e.scrollWidth <= e.clientWidth + 1 && e.scrollHeight <= e.clientHeight + 1),
           cell: Math.round(parseFloat(getComputedStyle(a.querySelector(".bgo-cell")).width) * 10) / 10,
           head: (a.querySelector(".bgo-rules .bgo-h") || {}).textContent, boxes: a.querySelectorAll(".bgo-rules").length,
           note: note ? note.textContent : "", err: !!note && note.classList.contains("is-err"), box: document.getElementById("bgo-rules").value };
}"""
# the printed cards: their small print (and whether it is on one line), what sticks out of a card, the typed words
CARDS = r"""() => [...document.querySelectorAll("#bgo-print .bgo-card")].map((a) => {
  const c = a.querySelector(".bgo-meta .bgo-nb"), o = a.querySelector(".bgo-own-txt"), w = a.querySelector(".bgo-rules-txt");
  const e = o || a.querySelector(".bgo-own-box > .bgo-rules-txt");
  const own = a.querySelector(".bgo-own"), foot = a.querySelector(".bgo-foot").getBoundingClientRect();
  return { meta: a.querySelector(".bgo-meta").textContent, copy: c ? c.textContent : "", copyLines: c ? c.getClientRects().length : 0,
           copyIn: !!c && c.getBoundingClientRect().right <= a.getBoundingClientRect().right,
           over: a.scrollHeight > a.clientHeight + 1 || a.scrollWidth > a.clientWidth + 1, text: w ? w.textContent : "",
           place: o ? "across" : e ? "box" : "", foot: Math.round(a.querySelector(".bgo-foot").getBoundingClientRect().height * 10) / 10,
           cell: Math.round(parseFloat(getComputedStyle(a.querySelector(".bgo-cell")).width) * 10) / 10,
           lines: e ? Math.round(e.clientHeight / parseFloat(getComputedStyle(e).lineHeight)) : 0,
           pt: e ? Math.round(parseFloat(getComputedStyle(e).fontSize) * 75) / 100 : 0,
           low: !!own && own.getBoundingClientRect().bottom > foot.top + 1, qr: !!a.querySelector(".bgo-qr-svg") };
})"""


def site_of(page) -> str:
    return data(page)["info"]["site"]


def printed(page, what: str = CARDS):
    """What the browser's own Print puts on paper (beforeprint), measured as printed."""
    page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
    page.emulate_media(media="print")
    try:
        return page.evaluate(what)
    finally:
        page.emulate_media(media="screen")
        page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")


def typed(page, text: str) -> dict:
    page.fill("#bgo-rules", text)
    page.wait_for_timeout(450)               # (drawn a moment after the last key: bingo.js TYPE_WAIT)
    settle(page)
    return page.evaluate(OWN, ".bgo-stage")


# ---------------------------------------------------------------------------------------------------- © and the year
class Year(unittest.TestCase):
    def test_the_current_year_by_central_time(self):
        ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, service_workers="block", timezone_id="Asia/Tokyo")
        try:
            page = ctx.new_page()
            page.clock.set_fixed_time("2027-01-01T05:30:00Z")    # 11:30 PM on December 31, 2026 in Texas (2027 already in Tokyo)
            path = bingo_path("en") + "#grid=5x5&code=K7Q2&lang=en&cards=2"
            answered(page.goto(url(path), wait_until="load", timeout=60_000), path)
            page.wait_for_selector(".bgo-stage .bgo-card")
            settle(page)
            site = site_of(page)
            meta = lambda y, n: f"Card {n} of 2 · Game K7Q2 · ©{NB}{y} {site}"  # noqa: E731
            self.assertEqual(page.text_content(".bgo-stage .bgo-meta"), meta(2026, 1))
            page.clock.set_fixed_time("2027-01-01T06:30:00Z")    # half past midnight in Texas: the same tab
            self.assertEqual([c["meta"] for c in printed(page)], [meta(2027, 1), meta(2027, 2)], "printed after midnight")
            page.locator(".bgo-pg").last.click()
            settle(page)
            self.assertEqual(page.text_content(".bgo-stage .bgo-meta"), meta(2027, 2), "drawn again after midnight")
        finally:
            ctx.close()

    def test_every_card_on_every_sheet(self):
        for lang in ("en", "es"):
            ctx = new_context(1280, 900, lang=lang)
            try:
                page = open_bingo(ctx, lang)
                site, year = site_of(page), page.evaluate("() => GVTime.ymdOf(Date.now(), 'America/Chicago').slice(0, 4)")
                foot = BINGO["bingo.card.foot"][lang]
                for per, g, o in ((1, "5x5", "portrait"), (1, "10x3", "landscape"), (2, "5x5", "portrait"), (4, "3x4", "portrait"), (4, "4x4", "landscape")):
                    for paper in ("letter", "a4"):
                        with self.subTest(lang=lang, per=per, grid=g, orient=o, paper=paper):
                            page.evaluate("(h) => { location.hash = h; }", f"#grid={g}&code=K7Q2WX&lang={lang}&per={per}&orient={o}&paper={paper}&cards=60")
                            page.wait_for_function("(c) => document.querySelector('.bgo-stage .bgo-card') && Alpine.$data(document.querySelector('.bgo-app')).s.perSheet === c", arg=per)
                            settle(page)
                            cards = printed(page)
                            self.assertEqual(len(cards), 60)
                            want = [foot.replace("{n}", str(i + 1)).replace("{total}", "60").replace("{code}", "K7Q2WX") + f" · ©{NB}{year} {site}"
                                    for i in range(60)]
                            self.assertEqual([c["meta"] for c in cards], want)
                            self.assertEqual({(c["copy"], c["copyLines"], c["copyIn"], c["over"]) for c in cards},
                                             {(f"©{NB}{year} {site}", 1, True, False)}, "on one line, inside the card")
            finally:
                ctx.close()

    def test_one_line_or_two_on_every_card_alike(self):
        ctx = new_context(1280, 900, lang="es")
        try:
            page = open_bingo(ctx, "es")
            # (a Spanish card of half an A4 sheet: with these codes the line of card 1 just fits beside "Solo nombres de
            # pila…" and the last card's, a digit longer, does not)
            for per, g in ((2, "5x5"), (4, "4x4")):
                for code in ("WMWM", "WWWM", "WWWW", "QWMWK", "GGGGG", "K7Q2WX", "JJJJJJ"):
                    for cards in (10, 60):
                        page.evaluate("(h) => { location.hash = h; }", f"#grid={g}&code={code}&lang=es&per={per}&orient=landscape&paper=a4&cards={cards}")
                        page.wait_for_function("([c, n]) => { const s = Alpine.$data(document.querySelector('.bgo-app')).s; return s.code === c && s.count === n; }", arg=[code, cards])
                        settle(page)
                        got = printed(page)
                        with self.subTest(per=per, code=code, cards=cards):
                            self.assertEqual(len({(c["foot"], c["cell"], c["over"]) for c in got}), 1, sorted({(c["foot"], c["cell"]) for c in got}))
                            self.assertEqual(len(got), cards)
        finally:
            ctx.close()

    def test_the_sample_without_javascript(self):
        for lang in ("en", "es"):
            ctx = S["browser"].new_context(viewport={"width": 1100, "height": 900}, java_script_enabled=False, service_workers="block")
            try:
                page = ctx.new_page()
                answered(page.goto(url(bingo_path(lang)), wait_until="load", timeout=60_000), bingo_path(lang))
                self.assertRegex(page.text_content(".bgo-sample .bgo-meta"), rf"· ©{NB}20\d\d \S+$")
                self.assertEqual(len(pdf_pages(page.pdf(prefer_css_page_size=True))), 1)
            finally:
                ctx.close()


# ---------------------------------------------------------------------------------------------------- one's own words
class OwnWords(unittest.TestCase):
    maxDiff = None

    def test_two_lines_whatever_is_typed(self):
        fits = UI["games.ui.intro_fits"]["en"]
        cut = UI["games.ui.intro_cut"]["en"]
        ctx = new_context(1280, 900)
        errors: list[str] = []
        try:
            page = open_bingo(ctx, "en", "#grid=5x5&code=K7Q2&lang=en&cards=3", errors=errors)
            first = page.evaluate(OWN, ".bgo-stage")
            ours = BINGO["bingo.card.rules_square"]["en"].replace("{n}", "5")
            self.assertEqual((first["across"], first["text"], first["note"]), (False, ours, ""), "ours: nothing to say")
            # a short line: in the place of ours (beside the strip), the squares as big as with ours
            h = typed(page, "Circle what you did.")
            self.assertEqual((h["place"], h["text"], h["lines"], h["note"], h["err"], h["boxes"]), ("box", "Circle what you did.", 1, fits, False, 1))
            self.assertEqual((h["head"], h["cell"]), (BINGO["bingo.card.rules_h"]["en"], first["cell"]))
            self.assertGreaterEqual(h["pt"], 8)
            # a typed line break is kept (one; another is a space)
            h = typed(page, "Circle what you did.\nShow it\nat the table.")
            self.assertEqual((h["text"], h["lines"], h["note"]), ("Circle what you did.\nShow it at the table.", 2, fits))
            self.assertEqual(h["box"], "Circle what you did.\nShow it\nat the table.", "the box as typed")
            # more than two lines there: two lines across the card
            h = typed(page, WORDS)
            self.assertEqual((h["place"], h["text"], h["lines"], h["note"], h["boxes"]), ("across", WORDS, 2, fits, 1))
            self.assertEqual(h["head"], BINGO["bingo.card.rules_h"]["en"])
            base = h["pt"]
            self.assertGreater(base, 8.5)
            # a little more: smaller, still whole
            mid = LONG[:LONG.index(" story gets")] + " story."
            h = typed(page, mid)
            self.assertEqual((h["text"], h["lines"], h["note"]), (mid, 2, fits))
            self.assertTrue(8 <= h["pt"] < base, h["pt"])
            # too much (more than the old 320 characters): cut after a whole word; the note says what is left out
            self.assertGreater(len(LONG), 320)
            h = typed(page, LONG)
            self.assertEqual((h["lines"], h["fits"], h["err"]), (2, True, True))
            self.assertTrue(h["text"].endswith("…"))
            kept = h["text"][:-1]
            self.assertTrue(LONG.startswith(kept) and LONG[len(kept)] in " ,.:", "cut after a whole word")
            before, after = cut.split("{words}")
            self.assertTrue(h["note"].startswith(before) and h["note"].endswith(after), h["note"])
            left = h["note"][len(before):-len(after)].removesuffix("…")
            self.assertIn(left, LONG[len(kept):], "the words left out")
            self.assertEqual(h["box"], LONG, "never a word of the box changed")
            # on paper the very same, on every card
            got = printed(page)
            self.assertEqual({(c["text"], c["lines"], c["pt"], c["over"], c["low"]) for c in got}, {(h["text"], 2, h["pt"], False, False)})
            self.assertEqual(len(got), 3)
            # one endless word, emoji, hundreds of lines: two lines all the same
            for wild in ("x" * 500, "🍇" * 300, "a\n" * 300, "https://example.org/" + "long-path/" * 40, "<b>&amp;</b> $& " * 60):
                h = typed(page, wild)
                self.assertTrue(1 <= h["lines"] <= 2 and h["fits"], (wild[:20], h))
                self.assertEqual(h["box"], wild)
            # 3,000 characters: the box keeps them all, the settings 1,000 (a link stays a link), another setting changed
            many = (LONG + " ") * 8
            typed(page, many)
            # (the name lines: the Meetings & contact switch is greyed out, on, while the owner requires the strip — round 44)
            page.locator(".bgo-switch-row", has_text=BINGO["bingo.f_names"]["en"]).locator("input").uncheck()
            settle(page)
            h = page.evaluate(OWN, ".bgo-stage")
            self.assertEqual((h["box"], h["lines"]), (many, 2), "never changed under the visitor")
            self.assertTrue(printed(page)[0]["qr"], "the strip stays")
            page.evaluate("() => { navigator.clipboard && (navigator.clipboard.writeText = () => Promise.resolve()); }")
            page.locator(".bgo-actions .btn-secondary").first.click()
            page.wait_for_function("() => location.hash.includes('rules=')")
            self.assertLess(page.evaluate("location.hash.length"), 4000)
            # only spaces, then nothing: ours again, nothing to say
            for empty in ("  \n  \n", ""):
                h = typed(page, empty)
                self.assertEqual((h["across"], h["text"], h["note"], h["err"]), (False, ours, "", False))
            # How to play switched off: none of them
            typed(page, WORDS)
            page.locator(".bgo-switch-row", has_text=BINGO["bingo.f_rules"]["en"]).first.locator("input").uncheck()
            settle(page)
            self.assertEqual(page.evaluate(OWN, ".bgo-stage")["boxes"], 0)
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_a_short_line_costs_the_squares_nothing(self):
        ctx = new_context(1280, 900)
        try:
            page = open_bingo(ctx, "en")
            for per, g, o, paper in ((1, "5x5", "portrait", "letter"), (1, "5x5", "landscape", "letter"), (2, "5x5", "portrait", "letter"),
                                     (2, "5x5", "portrait", "a4"), (4, "3x3", "portrait", "letter"), (4, "4x4", "landscape", "a4")):
                got = {}
                for words in ("", "Circle what you did."):
                    page.evaluate("(h) => { location.hash = h; }", f"#grid={g}&code=K7Q2&lang=en&per={per}&orient={o}&paper={paper}&cards=4&rules=" + quote(words))
                    page.wait_for_function("([r, p, o, a]) => { const s = Alpine.$data(document.querySelector('.bgo-app')).s; return s.rules === r && s.perSheet === p && s.orient === o && s.paper === a; }",
                                           arg=[words, per, o, paper])
                    settle(page)
                    got[words] = page.evaluate(OWN, ".bgo-stage")
                with self.subTest(per=per, grid=g, orient=o, paper=paper):
                    h = got["Circle what you did."]
                    self.assertGreaterEqual(h["cell"], got[""]["cell"])
                    self.assertTrue(h["lines"] == 1 and h["pt"] >= 7 and h["text"] == "Circle what you did.", h)
                    self.assertEqual({(c["text"], c["place"], c["pt"], c["cell"]) for c in printed(page)}, {(h["text"], h["place"], h["pt"], h["cell"])}, "the same on paper")
        finally:
            ctx.close()

    def test_measured_again_with_the_sheet(self):
        ctx = new_context(1280, 900)
        try:
            page = open_bingo(ctx, "en", "#grid=3x3&code=K7Q2&lang=en&cards=4")
            text = LONG[:LONG.index(", one for yourself")] + "."
            one = typed(page, text)
            self.assertTrue(one["err"])
            orient(page, "landscape")
            wide = page.evaluate(OWN, ".bgo-stage")
            self.assertEqual((wide["text"], wide["lines"], wide["err"]), (text, 2, False), "a landscape card's line is longer: all of it")
            self.assertEqual(wide["note"], UI["games.ui.intro_fits"]["en"])
            orient(page, "portrait")
            per_sheet(page, 4)
            small = page.evaluate(OWN, ".bgo-stage")
            self.assertTrue(small["across"] and small["err"] and small["lines"] == 2, small)
            self.assertLess(len(small["text"]), len(one["text"]), "a quarter of a sheet: fewer words")
            self.assertGreaterEqual(small["pt"], 7)
            page.click(".chip[lang=es]")
            settle(page)
            es = page.evaluate(OWN, ".bgo-stage")
            self.assertEqual((es["head"], es["lines"]), (BINGO["bingo.card.rules_h"]["es"], 2))
            per_sheet(page, 1)
            page.click(".chip[lang=en]")
            settle(page)
            self.assertEqual(page.evaluate(OWN, ".bgo-stage")["text"], one["text"], "back where it was: the same words")
        finally:
            ctx.close()

    def test_links_and_settings_of_before(self):
        ctx = new_context(1280, 900)
        try:
            # a link of before this round: a 320-character text of four lines
            old = "\n".join(["Find someone who has read a story this month and write their first name here in your best hand."] * 3)[:320]
            page = open_bingo(ctx, "en", "#grid=4x4&code=K7Q2&lang=en&per=4&cards=4&rules=" + quote(old))
            h = page.evaluate(OWN, ".bgo-stage")
            self.assertEqual(h["box"], old)
            self.assertTrue(old.replace("\n", " ", 5).startswith(h["text"].rstrip("…").replace("\n", " ")), h["text"])
            self.assertEqual(h["head"], BINGO["bingo.card.rules_h"]["en"], "typed words on a small card too (the short ones of ours before)")
            # the saved settings
            page.evaluate("""(s) => localStorage.setItem("gv-bingo:v1", JSON.stringify({ v: 1, page: "en", s }))""",
                          {"rows": 5, "cols": 5, "code": "K7Q2", "lang": "en", "rules": old, "count": 2})
            page.close()
            page = open_bingo(ctx, "en")
            h = page.evaluate(OWN, ".bgo-stage")
            self.assertEqual((h["box"], h["across"], h["lines"] <= 2), (old, True, True))
            # not words at all: dropped
            page.evaluate("""() => localStorage.setItem("gv-bingo:v1", JSON.stringify({ v: 1, page: "en", s: { rows: 4, cols: 4, code: "K7Q2", rules: { a: 1 } } }))""")
            page.close()
            page = open_bingo(ctx, "en")
            h = page.evaluate(OWN, ".bgo-stage")
            self.assertEqual((h["box"], h["across"]), ("", False))
        finally:
            ctx.close()


# ---------------------------------------------------------------------------------------------------- on paper
class Printed(unittest.TestCase):
    maxDiff = None

    def test_every_kind_of_card_with_typed_words(self):
        kinds = [(4, "4x4"), (4, "3x3"), (2, "5x5"), (1, "5x5"), (1, "10x10")]
        problems, places = [], set()
        for lang, paper in (("en", "letter"), ("es", "letter"), ("es", "a4")):
            ctx = new_context(1280, 900, lang=lang)
            errors: list[str] = []
            try:
                page = open_bingo(ctx, lang, errors=errors)
                for per, g in kinds:
                    for o in ("portrait", "landscape"):
                        where = f"{lang} {paper} {g} {per} a sheet {o}"
                        bw = "&bw=1" if per == 2 else ""
                        page.goto("about:blank")
                        answered(page.goto(url(bingo_path(lang) + f"#grid={g}&code=K7Q2&lang={lang}&cards=5&per={per}&paper={paper}&orient={o}{bw}&rules=" + quote(LONG)),
                                           wait_until="load", timeout=60_000), where)
                        page.evaluate("async () => { if (document.fonts && document.fonts.ready) await document.fonts.ready; }")
                        page.wait_for_selector(".bgo-stage .bgo-card", timeout=15_000)
                        settle(page)
                        pre = page.evaluate(OWN, ".bgo-stage")
                        page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
                        page.emulate_media(media="print")
                        p, cards = page.evaluate(PRINTED), page.evaluate(CARDS)
                        pdf = page.pdf(prefer_css_page_size=True)          # (its own afterprint takes the sheets away)
                        page.emulate_media(media="screen")
                        page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
                        size = PAPER_PT[paper] if o == "portrait" else PAPER_PT[paper][::-1]
                        got = pdf_pages(pdf)
                        if len(got) != math.ceil(5 / per) or any(abs(a - b) > 1 for pg in got for a, b in zip(pg, size)):
                            problems.append(f"{where}: pages {got}")
                        for k in ("over", "smallWords", "small", "stripBroken", "rangeBroken", "labelBroken"):
                            if p[k]:
                                problems.append(f"{where}: {k} {p[k][:3]}")
                        for k in ("sideOver", "stripLow", "tight"):
                            if p[k]:
                                problems.append(f"{where}: {k} {p[k]}")
                        if {(c["text"], c["place"]) for c in cards} != {(pre["text"], pre["place"])} or any(c["over"] or c["low"] for c in cards):
                            problems.append(f"{where}: not as the preview {pre['text'][-30:]!r} {cards[0]}")
                        if not all(c["lines"] == 2 and c["pt"] >= 7 for c in cards):
                            problems.append(f"{where}: {cards[0]['lines']} lines of {cards[0]['pt']} pt")
                        if len({(c["foot"], c["cell"]) for c in cards}) != 1:
                            problems.append(f"{where}: cards not alike")
                        places.add(pre["place"])
                self.assertEqual(errors, [])
            finally:
                ctx.close()
        self.assertEqual(problems, [])
        self.assertEqual(places, {"across", "box"}, "two lines across the card — and where ours go on the smallest squares")


# ---------------------------------------------------------------------------------------------------- the strip
ADDRESSES = r"""() => {
  const a = document.querySelector(".bgo-stage .bgo-card"), out = [];
  for (const ad of a.querySelectorAll(".bgo-info .bgo-ad")) {
    const rg = document.createRange(), walk = document.createTreeWalker(ad, NodeFilter.SHOW_TEXT), tops = new Set();
    let width = 0;
    for (let t = walk.nextNode(); t; t = walk.nextNode()) for (let i = 0; i < t.textContent.length; i++) {
      if (/[\s\u200b]/.test(t.textContent[i])) continue;
      rg.setStart(t, i); rg.setEnd(t, i + 1);
      const r = rg.getClientRects()[0];
      if (r) { tops.add(Math.round(r.top)); width += r.width; }
    }
    out.push({ text: ad.textContent.replace(/\u200b/g, ""), lines: tops.size, width, line: ad.parentNode.getBoundingClientRect().width });
  }
  // the characters that start a line of the strip's own
  const starts = [];
  for (const li of a.querySelectorAll(".bgo-info .bgo-li")) {
    const rg = document.createRange(), walk = document.createTreeWalker(li, NodeFilter.SHOW_TEXT);
    let last = null;
    for (let t = walk.nextNode(); t; t = walk.nextNode()) for (let i = 0; i < t.textContent.length; i++) {
      if (/[\s\u200b]/.test(t.textContent[i])) continue;
      rg.setStart(t, i); rg.setEnd(t, i + 1);
      const r = rg.getClientRects()[0];
      if (!r) continue;
      if (last !== null && r.top - last > r.height * 0.5) starts.push(t.textContent[i]);
      last = r.top;
    }
  }
  return { ads: out, starts, text: [...a.querySelectorAll(".bgo-info .bgo-li")].pop().textContent.replace(/\u200b/g, "") };
}"""


class Strip(unittest.TestCase):
    def test_addresses_whole(self):
        # (the card's date too — today's, then a Wednesday's: the head's longer day leaves the strip of a small English
        # landscape card, four on a sheet, the narrow "mid" lines, "1st Wed · 7 PM · Google Meet", which printed
        # "1st Wed" / "· 7 PM …" until round 51 — seen only by a run on such a day, December 16, 2026: now by every run)
        for lang in ("en", "es"):
            ctx = new_context(1280, 900, lang=lang)
            try:
                page = open_bingo(ctx, lang)
                info = data(page)["info"]
                for day, per, g, o in [(day, *x) for day in ("", "2026-12-16") for x in (
                        (1, "5x5", "portrait"), (1, "5x5", "landscape"), (2, "5x5", "portrait"), (2, "3x5", "portrait"),
                        (4, "4x4", "portrait"), (4, "4x4", "landscape"), (1, "10x3", "portrait"), (1, "3x10", "landscape"))]:
                    page.evaluate("(h) => { location.hash = h; }",
                                  f"#grid={g}&code=K7Q2&lang={lang}&per={per}&orient={o}" + (f"&date={day}" if day else ""))
                    page.wait_for_function("([r, c]) => { const a = document.querySelector('.bgo-stage .bgo-card'); return a.style.getPropertyValue('--rows') === r && a.style.getPropertyValue('--cols') === c; }",
                                           arg=g.split("x"))
                    settle(page)
                    got = page.evaluate(ADDRESSES)
                    with self.subTest(lang=lang, date=day or "today", per=per, grid=g, orient=o):
                        self.assertTrue(got["ads"])
                        for x in got["ads"]:
                            if x["width"] < x["line"] - 4:
                                self.assertEqual(x["lines"], 1, x)
                        self.assertNotIn("·", got["starts"])
                        # the same words as ever (a small card leaves the site's address out)
                        us = BINGO["bingo.card.write_us"][lang] + ": " + info["email"]
                        self.assertIn(got["text"], (us, us + " · " + info["site"]))
            finally:
                ctx.close()


class Paper(unittest.TestCase):
    def test_the_same_styles_on_a_phone(self):
        # (main.css hyphenates on a phone's screen at larger text — a page of paper is wider: 20 of 200 cards drawn there
        # broke their words elsewhere on paper, with Chrome's own hyphenation words; the test browser has none of its own:
        # the style is what is held, as tests/browser/test_r43_games.py does for the other games)
        styles = r"""() => [...new Set([...document.querySelectorAll('#bgo-print .bgo-card, #bgo-print .bgo-card *')].filter((e) => !e.closest('.is-hy'))
          .flatMap((e) => { const cs = getComputedStyle(e); return ['hyphens', 'wordBreak', 'lineBreak'].map((p) => p + ' ' + cs[p]); }))].sort()"""
        for prefs in ({"text": 150}, {"text": 130, "spacing": "relaxed"}):
            with self.subTest(prefs=prefs):
                ctx = new_context(390, 844, lang="es", prefs=prefs)
                try:
                    page = open_bingo(ctx, "es")
                    page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
                    phone = page.evaluate(styles)
                    self.assertEqual([k for k in phone if k.startswith("hyphens")], ["hyphens manual"])
                    self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('main .bgo-help')).hyphens"), "auto", "the page's own words")
                    page.set_viewport_size({"width": 1280, "height": 900})
                    settle(page)
                    self.assertEqual(page.evaluate(styles), phone, "on a wide screen, and on paper, the same")
                finally:
                    ctx.close()

    def test_a_notice_prints_no_blank_page(self):
        ctx = new_context(1280, 900)
        try:
            page = open_bingo(ctx)
            page.evaluate("() => document.documentElement.classList.add('pwa-toast-on')")
            settle(page)
            self.assertGreater(page.evaluate("parseFloat(getComputedStyle(document.body).paddingBottom)"), 40, "the room under a notice, on the screen")
            page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
            sheets = page.evaluate("document.querySelectorAll('#bgo-print > .bgo-sheet').length")
            page.emulate_media(media="print")
            self.assertEqual(page.evaluate("getComputedStyle(document.body).paddingBottom"), "0px")
            page.emulate_media(media="null")
            page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
            self.assertEqual(len(pdf_pages(page.pdf(prefer_css_page_size=True))), sheets)
        finally:
            ctx.close()


class Phone(unittest.TestCase):
    def test_the_box_and_its_lines_at_150_percent(self):
        for lang in ("en", "es"):
            for text in (100, 150):
                ctx = new_context(320, 800, lang=lang, prefs={"text": text} if text != 100 else None)
                try:
                    page = open_bingo(ctx, lang)
                    h = typed(page, LONG)
                    with self.subTest(lang=lang, text=text):
                        self.assertTrue(h["err"] and h["note"])
                        s = page.evaluate(SIDEWAYS)
                        self.assertTrue(s["moved"] <= 0 and s["scrollWidth"] <= s["width"], s)
                        box = page.evaluate("""() => { const n = document.getElementById("bgo-rules-note").getBoundingClientRect(),
                          f = document.getElementById("bgo-rules").closest("fieldset").getBoundingClientRect();
                          return [n.left >= f.left, n.right <= f.right, document.getElementById("bgo-rules-note").scrollWidth <= document.getElementById("bgo-rules-note").clientWidth + 1]; }""")
                        self.assertEqual(box, [True, True, True])
                finally:
                    ctx.close()


if __name__ == "__main__":
    unittest.main()
