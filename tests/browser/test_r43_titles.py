"""Round 43 · Missing Titles' pages on paper, in a real browser (tests/browser/__init__.py says how to run these; the site
server, the browser and the helpers are test_site_in_browser.py's). The core and the built page on their own:
tests/test_r43_titles.py; what every game shares: test_r43_games.py; the game itself: test_r40_missing_titles.py. The day's
build has the stores' real books: these checks never name a title.

  * Paper        — every format, difficulty and orientation, Letter and A4, both languages, colour and black & white, with
                   the game's own instructions and far too long ones: in print media nothing sticks out of its page or its
                   0.4 in margins, the strip touches no cover, card, cut line, list or line of small print, its QR code is
                   0.6 in, no word is under 7 pt; a strip on every page of a game (memory cards: on those with the room,
                   at least one a set), none on an answer key — while the owner requires it (round 44) on every page, keys
                   and full pages of cards too —; a show card's strip level with the foot of its cover; the very strip, instructions and sizes of the preview;
                   the small print on its two lines, our site once; Chrome's own PDF has exactly the plan's pages.
  * Switch       — "Meetings & contact" off and on, in the link and in this browser's memory; a link from before round 43
                   opens with it on; the line saying full pages of cards print without it is in the switch's description
                   while it shows — on the pages built with games.contactOptional true (fixture_pages.optional_games: a
                   visitor may turn it off, the round-43 way; the site's own, greyed out: tests/browser/test_r44_games.py).
  * Instructions — as many characters as the visitor likes, two lines on every page that prints them, the line under the
                   box saying what is left out — also while the preview shows a page without them (the answers, a show
                   card) —, never a word of the box changed; typing them shows a page that prints them.
  * Year         — "© 2026 …" by Central time, worked out when the pages are drawn and when they are printed.
  * NoScript     — the sample's strip inside its box, under the list or at its right, over the small print, on one page.

    GV_BROWSER_SITE=_site python -m unittest browser.test_r43_titles -v     (from the tests folder)
"""
from __future__ import annotations

import itertools
import json
import unittest
from pathlib import Path
from urllib.parse import quote

from browser.fixture_pages import optional_games, serving
from browser.test_r34_bingo import pdf_pages
from browser.test_r40_missing_titles import READY, builder
from browser.test_site_in_browser import (S, answered, new_context, setUpModule, tearDownModule, url)  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
UI = json.loads((ROOT / "src" / "_i18n" / "games.json").read_text(encoding="utf-8"))
TITLES = json.loads((ROOT / "src" / "_i18n" / "missing-titles.json").read_text(encoding="utf-8"))
NB = "\u00a0"
LONG = ("Look at each cover with a friend from your home group, talk about the story it makes you remember, and write the number of "
        "its title in the box. Then share one thing that helped you this week with the person next to you, and ask the committee at "
        "the table about a subscription for your group. " * 2).strip()

# what is on each page printed (and, for the preview's page, the same): the strip, the instructions, the sizes, what sticks
# out of the page, its margins or its boxes, what the strip touches, the smallest words
PAGES = r"""(root) => [...document.querySelectorAll(root + ' > .gm-sheet')].map((sh) => {
  const R = sh.getBoundingClientRect(), k = R.width / sh.offsetWidth, m = 0.4 * 96 * k, over = [];
  const b = sh.querySelector('.gm-sheet-body');
  if (b.scrollHeight > b.clientHeight + 1 || b.scrollWidth > b.clientWidth + 1) over.push('body');
  if (sh.scrollHeight > sh.clientHeight + 1 || sh.scrollWidth > sh.clientWidth + 1) over.push('page');
  let min = 99;
  for (const e of sh.querySelectorAll('*')) {
    const r = e.getBoundingClientRect();
    if (!r.width || !r.height || (e.closest('svg') && e.tagName !== 'svg')) continue;
    if (r.left < R.left + m - 2 || r.right > R.right - m + 2 || r.top < R.top + m - 2 || r.bottom > R.bottom - m + 2) over.push('margin ' + (e.className.baseVal || e.className));
    if (![...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) continue;
    min = Math.min(min, parseFloat(getComputedStyle(e).fontSize) * 0.75);
    if (getComputedStyle(e).overflow === 'hidden' && (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1)) over.push('words ' + e.className);
  }
  const strips = [...sh.querySelectorAll('.gm-sheet-info')], st = strips[0], s = st && st.getBoundingClientRect();
  if (st) {
    if (st.scrollHeight > st.clientHeight + 1) over.push('strip');
    for (const e of sh.querySelectorAll('.mtl-art, .mtl-write, .mtl-list, .mtl-entry, .mtl-card, .mtl-shead, .gm-cut, .gm-sheet-foot, .gm-sheet-head, .mtl-mhead, .mtl-how')) {
      const r = e.getBoundingClientRect();
      if (r.width && r.left < s.right - 0.5 && r.right > s.left + 0.5 && r.top < s.bottom - 0.5 && r.bottom > s.top + 0.5) over.push('touches ' + e.className);
    }
  }
  const q = st && st.querySelector('svg'), qr = q && q.getBoundingClientRect(), how = sh.querySelector('.mtl-how'), foot = sh.querySelector('.gm-sheet-foot');
  const css = (n) => sh.style.getPropertyValue(n);
  return { kind: sh.dataset.kind, layout: sh.dataset.layout, over: [...new Set(over)].slice(0, 5), min, strips: strips.length, lang: st ? st.lang : '',
    strip: st ? [st.dataset.form, st.style.cssText, st.querySelector('.gm-sheet-info-txt').textContent] : null, size: st ? [st.offsetWidth / 96, st.offsetHeight / 96] : null,
    box: st ? [st.style.getPropertyValue('--iw'), st.style.getPropertyValue('--ih')] : null,
    qr: qr ? Math.min(qr.width, qr.height) / 96 / k : 0, head: st ? getComputedStyle(st.querySelector('.gm-sheet-info-h')).color : '',
    how: how ? [how.textContent, how.style.fontSize, Math.round(how.clientHeight / parseFloat(getComputedStyle(how).lineHeight))] : null,
    sizes: [css('--cell'), css('--card'), css('--cover')], copy: foot.querySelector('.gm-sheet-copy').textContent, foot: foot.textContent,
    footH: foot.offsetHeight / 96 };
})"""


def go(page, settings: dict) -> int:
    """These settings (a link in the address), drawn: how many pages they print."""
    h = "#code=K7Q2&" + "&".join(f"{k}={quote(str(v), safe='')}" for k, v in settings.items())
    page.evaluate("(h) => { location.hash = h; }", h)
    page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")
    page.evaluate("() => new Promise((r) => setTimeout(r, 30))")
    return page.evaluate("() => Alpine.$data(document.querySelector('.mtl-app')).total()")


def printed(page, pdf: bool = False) -> tuple[list[dict], list]:
    """The pages the browser's own Print makes (beforeprint), in print media — and Chrome's own PDF of them."""
    page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
    page.emulate_media(media="print")
    try:
        got = page.evaluate(PAGES, "#mtl-print")
        sizes = pdf_pages(page.pdf(prefer_css_page_size=True)) if pdf else []
    finally:
        page.emulate_media(media="screen")
        page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
    return got, sizes


class Paper(unittest.TestCase):
    maxDiff = None

    def test_every_kind_of_page(self):
        cases = []
        for lang, paper, orient in itertools.product(("en", "es"), ("letter", "a4"), ("portrait", "landscape")):
            at = {"lang": lang, "paper": paper, "orient": orient, "pubs": "both", "key": 1}
            ink = "bw" if paper == "a4" else "color"
            for level in ("easy", "medium", "hard"):
                # (the game's own instructions, then far too long ones under a long title)
                n = {"easy": 9, "medium": 16, "hard": 12}[level]
                cases.append({**at, "format": "sheet", "level": level, "count": n, "ink": ink, "sheets": 2})
                cases.append({**at, "format": "sheet", "level": level, "count": 60, "intro": LONG, "name": 0})
            cases.append({**at, "format": "sheet", "level": "easy", "count": 16, "ink": ink})
            cases.append({**at, "format": "memory", "level": "easy", "count": 12, "ink": ink})
            cases.append({**at, "format": "memory", "level": "medium", "count": 9, "sheets": 2, "intro": LONG,
                          "title": "Grapevine and La Viña Book Covers Game for District 12 Fall"})
            cases.append({**at, "format": "memory", "level": "hard", "count": 12})
            cases.append({**at, "format": "show", "level": "medium", "count": 6, "per": 1})
            cases.append({**at, "format": "show", "level": "hard", "count": 6, "per": 2, "intro": LONG, "ink": ink})
        problems, forms, sides, layouts = [], {}, set(), set()
        ctx = new_context(1300, 900)
        errors: list[str] = []
        try:
            page = builder(ctx, "en", errors)
            # (round 43: no answer key has the strip, a page full of memory cards may not; round 44, while the owner requires
            # it: every page has it)
            always = page.evaluate("GVGamesUI.infoAlways()")
            for n, c in enumerate(cases):
                total = go(page, c)
                where = f"{c['format']} {c['level']} {c['count']} {c['lang']} {c['paper']} {c['orient']}{' long' if c.get('intro') else ''}"
                prev = page.evaluate(PAGES, ".mtl-app .gm-stage")
                got, sizes = printed(page, pdf=n % 4 == 0 or c["format"] == "memory")
                if len(got) != total or (sizes and len(sizes) != total):
                    problems.append(f"{where}: {total} pages, {len(got)} drawn, {len(sizes)} in the PDF")
                for i, p in enumerate(got):
                    at = f"{where} page {i + 1} {p['kind']}"
                    if p["over"]:
                        problems.append(f"{at}: {p['over']}")
                    if p["min"] < 6.98:
                        problems.append(f"{at}: words at {p['min']:.2f} pt")
                    if p["footH"] > 0.36:
                        problems.append(f"{at}: the small print on three lines")
                    # (our site with its ©, and in the Shop's address before it)
                    if p["foot"].count(p["copy"].split(" ")[-1]) != 2 or not p["copy"].startswith("©" + NB):
                        problems.append(f"{at}: {p['foot']}")
                    key = p["kind"].startswith("key")
                    if p["kind"] == "sheet":
                        layouts.add(p["layout"])
                    if p["strips"] > 1 or (key and bool(p["strips"]) != always) or (not key and (c["format"] != "memory" or always) and not p["strips"]):
                        problems.append(f"{at}: {p['strips']} strips")
                    if p["strips"]:
                        if p["lang"] != c["lang"] or p["qr"] < 0.595:
                            problems.append(f"{at}: the strip in {p['lang']}, its QR code {p['qr']:.2f} in")
                        # (the owner's whole lines; shorter ones only in the compact box of a page held upright, or with many covers)
                        full = c["format"] == "sheet" and c["orient"] == "landscape" and c["count"] <= 16 or c["format"] == "show" or p["box"][1] == "0.86in"
                        if p["strip"][0] != "long" and (full or p["strip"][0] != "mid"):
                            problems.append(f"{at}: the strip's words are {p['strip'][0]} in {p['box']}")
                        if f"{p['size'][0]:.2f}in" != f"{float(p['box'][0][:-2]):.2f}in" or abs(p["size"][1] - float(p["box"][1][:-2])) > 0.01:
                            problems.append(f"{at}: the strip is {p['size']}, its box {p['box']}")
                        if c.get("ink") == "bw" and p["head"] != "rgb(29, 26, 38)":
                            problems.append(f"{at}: black and white: {p['head']}")
                        forms[p["kind"]] = forms.get(p["kind"], 0) + 1
                        if p["size"][0] < 5.5:
                            sides.add(p["kind"])
                    if p["how"]:
                        if p["how"][2] > 2:
                            problems.append(f"{at}: the instructions on {p['how'][2]} lines")
                        if c.get("intro") and not LONG.startswith(p["how"][0].rstrip("…")):
                            problems.append(f"{at}: the instructions say {p['how'][0][:60]}")
                if c["format"] == "memory" and not any(p["strips"] for p in got):
                    problems.append(f"{where}: no strip in the set")
                # the preview shows what prints
                for f in ("kind", "strip", "how", "sizes", "foot"):
                    if prev and prev[0][f] != got[0][f]:
                        problems.append(f"{where}: {f} on paper {got[0][f]}, in the preview {prev[0][f]}")
            self.assertEqual(errors, [])
        finally:
            ctx.close()
        self.assertEqual(problems[:20], [])
        keys = {"key-sheet", "key-cards", "key-show"} if always else set()
        self.assertEqual(set(forms), {"sheet", "memory-covers", "memory-titles", "show", "list-show"} | keys, "every kind of page has its strip")
        self.assertTrue({"sheet", "memory-covers", "memory-titles", "show"} <= sides, f"a column where the page is wide: {sides}")
        self.assertEqual(layouts, {"under", "row", "side"}, "the list under the covers, with the strip at its right, beside them")

    def test_a_list_too_tall_for_its_column_never_makes_the_covers_smaller(self):
        """The list beside the covers gets smaller words (7 pt at the least) when it is too tall for its column; smaller covers
        would give it no room, so they keep their size."""
        ctx = new_context(1300, 900)
        errors: list[str] = []
        try:
            page = builder(ctx, "en", errors)
            page.evaluate("""() => { const was = GVTitles.page;
              GVTitles.page = function () { const m = was.apply(GVTitles, arguments); window.wasCell = m.grid.cell;
                m.list.cols = m.list.cols.map((c) => c.concat(c, c, c)); return m; }; }""")
            go(page, {"format": "sheet", "level": "easy", "count": 12, "orient": "landscape", "pubs": "gv"})
            got = page.evaluate("""() => { const s = document.querySelector('.mtl-app .gm-stage .gm-sheet');
              return [s.dataset.layout, s.style.getPropertyValue('--cell'), window.wasCell + 'in', s.querySelector('.mtl-list').style.getPropertyValue('--pt')]; }""")
            self.assertEqual((got[0], got[1], got[3]), ("side", got[2], "7pt"))
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_a_show_cards_column_is_level_with_its_cover(self):
        """One big cover on landscape paper: the number and the question start at its top, the strip ends at its foot and is as
        wide as the column; typed instructions start where the cover does."""
        ctx = new_context(1300, 900)
        errors: list[str] = []
        try:
            page = builder(ctx, "en", errors)
            for paper, lang in itertools.product(("letter", "a4"), ("en", "es")):
                with self.subTest(paper=paper, lang=lang):
                    go(page, {"format": "show", "level": "hard", "count": 6, "per": 1, "orient": "landscape", "paper": paper, "lang": lang,
                              "intro": "Look at each cover."})
                    r = page.evaluate("""() => { const q = (s) => { const x = document.querySelector('.mtl-app .gm-stage ' + s).getBoundingClientRect();
                      return [x.left, x.top, x.right, x.bottom]; };
                      const range = document.createRange(); range.selectNodeContents(document.querySelector('.mtl-app .gm-stage .mtl-how'));
                      return { art: q('.mtl-art'), head: q('.mtl-shead'), strip: q('.gm-sheet-info'), foot: q('.gm-sheet-foot'), how: range.getBoundingClientRect().left }; }""")
                    self.assertAlmostEqual(r["head"][1], r["art"][1], delta=1.5)
                    self.assertAlmostEqual(r["strip"][3], r["art"][3], delta=1.5)
                    self.assertAlmostEqual(r["strip"][0], r["head"][0], delta=1.5)
                    self.assertAlmostEqual(r["strip"][2], r["foot"][2], delta=1.5)
                    self.assertAlmostEqual(r["how"], r["art"][0], delta=1.5)
            self.assertEqual(errors, [])
        finally:
            ctx.close()


STRIPS = "() => document.querySelectorAll('.mtl-app .gm-stage .gm-sheet-info').length"


class Switch(unittest.TestCase):
    """Where a visitor may turn the strip off (the pages built with games.contactOptional true)."""

    def setUp(self):
        self.serving = serving(optional_games(self))
        self.serving.__enter__()

    def tearDown(self):
        self.serving.__exit__(None, None, None)

    def test_the_switch_the_link_and_the_memory(self):
        ctx = new_context(1280, 900, lang="es")
        errors: list[str] = []
        try:
            page = builder(ctx, "es", errors)
            self.assertEqual(page.evaluate(STRIPS), 1, "on at first")
            page.locator(".gm-info-switch").uncheck()
            page.evaluate(READY)
            page.wait_for_function("() => !document.querySelector('.mtl-app .gm-stage .gm-sheet-info')", timeout=5_000)
            got, _ = printed(page)
            self.assertEqual({p["strips"] for p in got}, {0})
            page.click("button:has-text('Copiar un enlace')")
            page.wait_for_function("() => location.hash.includes('info=0')", timeout=5_000)
            page.wait_for_timeout(400)                                    # (kept a moment after: 250 ms)
            page.evaluate("() => history.replaceState(null, '', location.pathname)")
            page.reload(wait_until="load")
            page.wait_for_selector(".mtl-app .gm-stage .gm-sheet")
            self.assertFalse(page.locator(".gm-info-switch").is_checked(), "kept in this browser")
            # a link from before round 43 has no such setting
            go(page, {"pubs": "lv", "lang": "es", "level": "easy", "format": "sheet", "count": 9, "title": "", "name": 1, "ink": "color"})
            self.assertTrue(page.locator(".gm-info-switch").is_checked())
            self.assertEqual(page.evaluate(STRIPS), 1)
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_the_line_for_pages_without_it_is_said_with_the_switch(self):
        # (memory cards, 16 covers: the set's full pages print without the strip — the line under the switch says so,
        # and while it shows it is in the switch's description: a screen reader tabbing to the switch hears it)
        from playwright.sync_api import expect
        note = TITLES["titles.info_some"]["en"]
        ctx = new_context(1280, 900)
        errors: list[str] = []
        try:
            page = builder(ctx, "en", errors)
            switch = page.locator(".gm-info-switch")
            row = "() => { const n = document.getElementById('gm-info-note'); return !!n && n.parentElement === document.querySelector('.gm-info-switch').closest('.gm-field-row'); }"
            self.assertTrue(page.evaluate(row), "in the switch's own row")
            self.assertFalse(page.locator("#gm-info-note").is_visible())
            expect(switch).to_have_accessible_description(UI["games.ui.info_help"]["en"])
            go(page, {"pubs": "both", "lang": "en", "format": "memory", "count": 16})
            expect(page.locator("#gm-info-note")).to_be_visible()
            expect(switch).to_have_accessible_description(UI["games.ui.info_help"]["en"] + " " + note)
            # (off: the set has no strip at all, and nothing more to say)
            switch.uncheck()
            expect(page.locator("#gm-info-note")).to_be_hidden()
            expect(switch).to_have_accessible_description(UI["games.ui.info_help"]["en"])
            self.assertEqual(errors, [])
        finally:
            ctx.close()


HOW = r"""() => { const e = document.querySelector('.mtl-app .gm-stage .mtl-how'), n = document.querySelector('#mtl-intro-note');
  return { text: e ? e.textContent : null, pt: e ? Math.round(parseFloat(getComputedStyle(e).fontSize) * 75) / 100 : 0,
           lines: e ? Math.round(e.clientHeight / parseFloat(getComputedStyle(e).lineHeight)) : 0, fits: !e || e.scrollWidth <= e.clientWidth + 1,
           note: n.textContent, err: n.classList.contains('is-err'), box: document.querySelector('#mtl-intro').value,
           idx: Alpine.$data(document.querySelector('.mtl-app')).idx, kind: document.querySelector('.mtl-app .gm-stage .gm-sheet').dataset.kind,
           holder: document.querySelector('#mtl-intro').placeholder }; }"""


class Instructions(unittest.TestCase):
    maxDiff = None

    def typed(self, page, text: str) -> dict:
        page.fill("#mtl-intro", text)
        page.wait_for_timeout(450)                       # (drawn a moment after the last key: TYPE_WAIT)
        page.evaluate(READY)
        return page.evaluate(HOW)

    def test_two_lines_whatever_is_typed(self):
        fits = UI["games.ui.intro_fits"]["en"]
        start = UI["games.ui.intro_cut"]["en"].split("{")[0]
        ctx = new_context(1280, 900)
        errors: list[str] = []
        try:
            page = builder(ctx, "en", errors)
            own = page.evaluate(HOW)
            self.assertEqual((own["note"], own["pt"], own["holder"]), ("", 10.5, own["text"]), "the game's own words, the box's placeholder")
            h = self.typed(page, "Match them.\nThen trade a story.")
            self.assertEqual((h["text"], h["lines"], h["note"], h["err"], h["pt"]), ("Match them.\nThen trade a story.", 2, fits, False, 10.5))
            h = self.typed(page, LONG)
            self.assertEqual((h["lines"], h["pt"], h["fits"], h["err"]), (2, 8, True, True))
            self.assertTrue(h["text"].endswith("…") and LONG.startswith(h["text"][:-1]))
            self.assertTrue(h["note"].startswith(start), h["note"])
            self.assertEqual(h["box"], LONG, "never a word of the box changed")
            # on paper the very same, on the sheet and its key
            got, _ = printed(page)
            self.assertEqual({(p["how"][0], p["how"][1]) for p in got}, {(h["text"], "8pt")})
            for wild in ("x" * 800, "🍇" * 300, "a\n" * 200):
                w = self.typed(page, wild)
                self.assertTrue(w["lines"] <= 2 and w["fits"], (wild[:10], w))
                self.assertEqual(w["box"], wild)
            # the other formats: memory cards (their small head) and the show cards' titles to choose from
            self.typed(page, LONG)
            for fmt, pt in (("memory", 8), ("show", 8)):
                page.evaluate("(f) => Alpine.$data(document.querySelector('.mtl-app')).set('format', f)", fmt)
                page.wait_for_timeout(120)
                page.evaluate(READY)
                h = page.evaluate(HOW)
                self.assertEqual((h["lines"], h["pt"], h["err"]), (2, pt, True), fmt)
                self.assertTrue(LONG.startswith(h["text"].rstrip("…")))
            # a page without them (a show card, the answers): the line under the box still says what is left out there
            page.evaluate("() => Alpine.$data(document.querySelector('.mtl-app')).go(3)")
            page.evaluate(READY)
            at = page.evaluate(HOW)
            self.assertEqual((at["text"], at["kind"], at["note"], at["err"]), (None, "show", h["note"], True))
            page.evaluate("() => Alpine.$data(document.querySelector('.mtl-app')).set('orient', 'landscape')")
            page.wait_for_timeout(120)
            wide = page.evaluate(HOW)
            self.assertEqual((wide["text"], wide["err"]), (None, True))
            self.assertNotEqual(wide["note"], at["note"], "measured again for the wider paper")
            self.assertEqual(page.evaluate("() => document.querySelector('#mtl-print').children.length"), 0)
            # typing shows a page that prints them
            h = self.typed(page, "Short and sweet.")
            self.assertEqual((h["text"], h["idx"], h["kind"], h["note"], h["err"]), ("Short and sweet.", 0, "list-show", fits, False))
            # Hard show cards have no page of titles: over each card; nothing typed, nothing there
            page.evaluate("() => Alpine.$data(document.querySelector('.mtl-app')).set('level', 'hard')")
            page.wait_for_timeout(120)
            h = page.evaluate(HOW)
            self.assertEqual((h["text"], h["kind"], h["note"]), ("Short and sweet.", "show", fits))
            h = self.typed(page, "")
            self.assertEqual((h["text"], h["note"], h["holder"]), (None, "", ""))
            # the link keeps the line break and every sign
            page.evaluate("() => Alpine.$data(document.querySelector('.mtl-app')).set('level', 'easy')")
            self.typed(page, "One, two & 50 %\n“¿Tres?”")
            page.click("button:has-text('Copy a link')")
            page.wait_for_function("() => location.hash.includes('intro=One')", timeout=5_000)
            link = page.evaluate("() => location.hash")
            other = builder(ctx, "en", errors, link)
            self.assertEqual(other.evaluate(HOW)["text"], "One, two & 50 %\n“¿Tres?”")
            self.assertEqual(other.input_value("#mtl-intro"), "One, two & 50 %\n“¿Tres?”")
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Year(unittest.TestCase):
    def test_the_current_year_by_central_time(self):
        ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, service_workers="block", timezone_id="Asia/Tokyo")
        try:
            page = ctx.new_page()
            page.clock.set_fixed_time("2027-01-01T05:30:00Z")        # 11:30 PM on December 31, 2026 in Texas
            answered(page.goto(url("games/missing-titles/#code=K7Q2&format=memory&count=6"), wait_until="load", timeout=60_000), "missing-titles")
            page.wait_for_selector(".mtl-app .gm-stage .gm-sheet")
            site = page.evaluate("JSON.parse(document.getElementById('gm-info').textContent).site")
            self.assertEqual(page.locator(".mtl-app .gm-stage .gm-sheet-copy").text_content(), f"©{NB}2026 {site}")
            page.clock.set_fixed_time("2027-01-01T06:30:00Z")        # half past midnight: the same tab, printed
            got, _ = printed(page)
            self.assertEqual({p["copy"] for p in got}, {f"©{NB}2027 {site}"}, "the cards and their key")
        finally:
            ctx.close()


class NoScript(unittest.TestCase):
    def test_the_samples_strip_fits(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, java_script_enabled=False, service_workers="block")
                try:
                    page = ctx.new_page()
                    path = ("es/" if lang == "es" else "") + "games/missing-titles/"
                    answered(page.goto(url(path), wait_until="load", timeout=60_000), path)
                    page.emulate_media(media="print")
                    strip = page.locator(".gm-sample .gm-sheet-info")
                    self.assertEqual(strip.count(), 1)
                    box, row = strip.bounding_box(), page.locator(".gm-sample .mtl-row").count()
                    size = strip.evaluate("(e) => ['--iw', '--ih'].map((k) => parseFloat(e.style.getPropertyValue(k)))")
                    self.assertAlmostEqual(box["width"] / 96, size[0], delta=0.02)
                    self.assertAlmostEqual(box["height"] / 96, size[1], delta=0.02)
                    for e in page.locator(".gm-sample .gm-sheet-info p, .gm-sample .gm-sheet-info figure, .gm-sample .gm-sheet-info figcaption").all():
                        b = e.bounding_box()
                        self.assertLessEqual(b["y"] + b["height"], box["y"] + box["height"] + 0.6)
                        self.assertGreaterEqual(b["y"], box["y"] - 0.6)
                    lst, foot = page.locator(".gm-sample .mtl-list").bounding_box(), page.locator(".gm-sample .gm-sheet-foot").bounding_box()
                    # (across the page under the list, or at its right)
                    self.assertLessEqual(*((lst["x"] + lst["width"], box["x"]) if row else (lst["y"] + lst["height"], box["y"] + 1)))
                    self.assertLessEqual(max(box["y"] + box["height"], lst["y"] + lst["height"]), foot["y"])
                    self.assertLessEqual(foot["height"] / 96, 0.36, "the small print on two lines")
                    self.assertEqual(len(pdf_pages(page.pdf(prefer_css_page_size=True))), 1)
                finally:
                    ctx.close()


if __name__ == "__main__":
    unittest.main()
