"""Round 43 · Home's "More on this site" — eight tiles since Presentations and Games joined —, in a real browser
(tests/browser/__init__.py says how to run these; the site server, the browser and the helpers are
test_site_in_browser's):

  * Tiles   — the grid is always full: one, two or four columns (two on a phone, four from 1024px at 100 %; areas/home.css
              8 decides by the room the tiles have), all of one height, at every text size, relaxed spacing too,
              in English and Spanish, 315-2560px. No word of a tile is broken in two ("Presentaciones" is the longest name:
              it broke on every phone below 448px beside the icons, at 1024-1055px with relaxed spacing …), nothing is
              drawn past its tile and the page never scrolls sideways (from 320px) — with events of several days among the
              next ones, as their date tiles are widest, whatever the day's events. The icons show from 400px phones on at
              100 %, the page's line from 640px.
  * Paper   — no card is cut in two by the end of a sheet, wherever the sheet ends.
  * Landing — Presentations, chosen with a click, opens GVR / RLV 101 at its #presentations section — the section's head
              just below the sticky header, in sight —, Games the Games hub; in the page language, on a phone and a laptop.

    GV_BROWSER_SITE=_site python -m unittest browser.test_r43_home -v     (from the tests folder)
"""
from __future__ import annotations

import re
import unittest

from browser.test_r38_large_text import SPLIT_WORDS
from browser.test_site_in_browser import SIDEWAYS, new_context, open_page, setUpModule, tearDownModule  # noqa: F401

SETTLE = "() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))"

# The grid as drawn: its columns, how many tiles stand in each row, the difference between the tallest tile and the
# lowest, the tiles whose words or icon pass their card's edges, the icons and the lines shown.
GRID = r"""() => {
  const g = document.querySelector('.home-more'), tiles = [...g.querySelectorAll('.home-more-link')];
  const rows = new Map();
  for (const a of tiles) { const r = a.getBoundingClientRect(), k = Math.round(r.top); rows.set(k, [...(rows.get(k) || []), r]); }
  const heights = tiles.map((a) => a.getBoundingClientRect().height);
  const shown = (sel) => [...g.querySelectorAll(sel)].filter((e) => e.getClientRects().length).length;
  const past = tiles.filter((a) => { const r = a.getBoundingClientRect(); return [...a.querySelectorAll('span')].some((e) => {
    if (!e.getClientRects().length) return false; const x = e.getBoundingClientRect();
    return x.left < r.left || x.right > r.right + 0.5 || x.top < r.top || x.bottom > r.bottom + 0.5; }); }).map((a) => a.textContent.trim().slice(0, 20));
  return { tiles: tiles.length, cols: getComputedStyle(g).gridTemplateColumns.split(' ').length, rows: [...rows.values()].map((r) => r.length),
           uneven: Math.max(...heights) - Math.min(...heights), past, icons: shown('.home-more-icon'), lines: shown('.home-more-name + span'),
           smallest: Math.min(...heights) };
}"""

RANGES = """(t) => { for (const e of document.querySelectorAll('.home-datetile')) { e.classList.add('is-range');
  t.split(' ').forEach((w, i) => { e.children[i].textContent = w; }); } }"""

PREFS = (None, {"spacing": "relaxed"}, {"text": 115}, {"text": 115, "spacing": "relaxed"}, {"text": 130},
         {"text": 130, "spacing": "relaxed"}, {"text": 150}, {"text": 150, "spacing": "relaxed"})

# phones, tablets, laptops, wide screens — and the widths beside each limit of areas/home.css 8
WIDTHS = (315, 320, 336, 344, 345, 357, 360, 364, 375, 384, 390, 400, 406, 412, 414, 418, 428, 432, 440, 452, 464, 473, 480, 500,
          520, 545, 576, 600, 639, 640, 672, 712, 768, 820, 896, 960, 1023, 1024, 1065, 1080, 1091, 1152, 1200, 1226, 1234, 1280,
          1366, 1385, 1423, 1440, 1536, 1600, 1920, 2560)


def prefix(lang: str) -> str:
    return "es/" if lang == "es" else ""


class Tiles(unittest.TestCase):
    def sweep(self, lang):
        problems = []
        for prefs in PREFS:
            ctx = new_context(1280, 900, lang=lang, prefs=prefs)
            try:
                page = open_page(ctx, prefix(lang))
                # (the next events' date tiles as an event of several days has them, whatever the day: the widest they get)
                page.evaluate(RANGES, "mar. 19–21 vie–dom" if lang == "es" else "Mar 19–21 Fri–Sun")
                for width in WIDTHS:
                    page.set_viewport_size({"width": width, "height": 900})
                    page.evaluate(SETTLE)
                    where = f"/{prefix(lang)} {width}px {prefs or '100 %'}"
                    g = page.evaluate(GRID)
                    if g["tiles"] != 8 or g["cols"] not in (1, 2, 4) or any(n != g["cols"] for n in g["rows"]):
                        problems.append(f"{where}: not full rows: {g['tiles']} tiles, {g['cols']} columns, {g['rows']}")
                    if prefs is None and g["cols"] != (4 if width >= 1024 else 2):
                        problems.append(f"{where}: {g['cols']} columns")
                    if g["uneven"] > 1:
                        problems.append(f"{where}: the tiles differ by {round(g['uneven'])}px in height")
                    if g["past"]:
                        problems.append(f"{where}: drawn past its tile: {g['past']}")
                    if g["smallest"] < 44:
                        problems.append(f"{where}: a tile only {round(g['smallest'])}px tall")
                    if split := page.evaluate(SPLIT_WORDS, ".home-more"):
                        problems.append(f"{where}: words broken in two: {sorted(set(split))}")
                    if width >= 320:
                        r = page.evaluate(SIDEWAYS)
                        if r["moved"] > 0:
                            problems.append(f"{where}: scrolls sideways ({r['scrollWidth']} in {r['width']}): {r['wide']}")
                page.close()
            finally:
                ctx.close()
        self.assertEqual(problems, [])

    def test_full_rows_and_whole_words_in_english(self):
        self.sweep("en")

    def test_full_rows_and_whole_words_in_spanish(self):
        self.sweep("es")

    def test_the_icons_and_the_lines(self):
        """at 100 %: names only below 640px, the page's line from there; the icons step aside on phones narrower than
        400px, and stay from there on (and on every tile or on none)"""
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = new_context(1280, 900, lang=lang)
                try:
                    page = open_page(ctx, prefix(lang))
                    for width, icons, lines in ((320, 0, 0), (390, 0, 0), (402, 8, 0), (412, 8, 0), (440, 8, 0), (639, 8, 0), (640, 8, 8), (1024, 8, 8), (1920, 8, 8)):
                        page.set_viewport_size({"width": width, "height": 900})
                        page.evaluate(SETTLE)
                        g = page.evaluate(GRID)
                        self.assertEqual((g["icons"], g["lines"]), (icons, lines), f"{width}px")
                    page.close()
                finally:
                    ctx.close()


class Paper(unittest.TestCase):
    def test_no_card_is_cut_by_the_end_of_a_sheet(self):
        """The list alone, on sheets almost two rows tall: a row to a sheet, four sheets — and fewer with the rule
        undone, where the rows run on over the sheets' ends (so the check would see a cut)."""
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = new_context(816, 900, lang=lang)          # 8.5 inches, a Letter sheet's width
                try:
                    page = open_page(ctx, prefix(lang))
                    page.emulate_media(media="print")
                    page.evaluate("""() => { const box = document.querySelector('.home-more-box'); box.querySelector('h2').remove();
                        document.body.replaceChildren(box); document.documentElement.style.cssText = document.body.style.cssText =
                        'display: block; min-height: 0; height: auto; margin: 0; padding: 0'; }""")
                    page.evaluate(SETTLE)
                    g = page.evaluate(GRID)
                    self.assertEqual((g["cols"], g["rows"], g["uneven"] < 1), (2, [2, 2, 2, 2], True))

                    def sheets():
                        pdf = page.pdf(width="816px", height=f"{round(g['smallest'] * 1.9)}px", margin=dict.fromkeys(("top", "bottom", "left", "right"), "0"))
                        return len(re.findall(rb"/Type\s*/Page(?![A-Za-z])", pdf))

                    self.assertEqual(sheets(), 4)
                    page.add_style_tag(content=".home-more > li { break-inside: auto !important; }")
                    self.assertLess(sheets(), 4)
                finally:
                    ctx.close()


class Landing(unittest.TestCase):
    def each(self):
        for lang in ("en", "es"):
            for width, height in ((390, 844), (1280, 800)):
                with self.subTest(lang=lang, width=width):
                    ctx = new_context(width, height, lang=lang)
                    try:
                        yield lang, open_page(ctx, prefix(lang))
                    finally:
                        ctx.close()

    def test_presentations_lands_on_its_section(self):
        for lang, page in self.each():
            page.locator(".home-more-link[href$='orientation/#presentations']").click()
            page.wait_for_url("**/" + prefix(lang) + "orientation/#presentations", wait_until="load")
            # (the fonts and the page's scripts may move the sections for a moment: the place it comes to rest)
            page.wait_for_function("""() => { const s = document.getElementById('presentations'), h = document.querySelector('.site-header');
                if (!s || !h) return false; const top = s.getBoundingClientRect().top, edge = h.getBoundingClientRect().bottom;
                return top >= edge - 1 && top <= edge + 48; }""", timeout=15_000)
            self.assertEqual(page.locator("#presentations-title").inner_text().strip(), "Presentations" if lang == "en" else "Presentaciones")
            self.assertTrue(page.evaluate("() => { const r = document.getElementById('presentations-title').getBoundingClientRect();"
                                          " return r.top >= 0 && r.bottom <= innerHeight; }"), "its title in sight")
            self.assertGreaterEqual(page.locator("#presentations .o101-pres-grid > li").count(), 2)

    def test_games_opens_the_hub(self):
        for lang, page in self.each():
            page.locator(".home-more-link[href$='games/']").click()
            page.wait_for_url("**/" + prefix(lang) + "games/", wait_until="load")
            self.assertEqual(page.locator("h1").inner_text().strip(), "Games" if lang == "en" else "Juegos")


if __name__ == "__main__":
    unittest.main()
