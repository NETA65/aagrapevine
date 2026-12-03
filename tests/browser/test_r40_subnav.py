"""Round 40 · the committee sub-nav's Games tab in a real browser (tests/browser/__init__.py says how to run these; the
site server, the browser and the helpers are test_site_in_browser.py's). The shortcode, the templates and the built hub
on their own: tests/test_r40_subnav.py.

The pill bar under the hero (eleventy/filters/committee.js committeeNav: Meetings · Events · Documents · Photos ·
Bulletin · Games · Tracker) is on the six committee pages and, since round 40, the Games hub /games/ — which loads no
committee.js: the bar's script (the current tab brought to the bar's middle, the fades on the side with more tabs:
.is-overflow / .at-start / .at-end) is app.js's now, on every page.

  * Present      — the built pages (the site this module serves): the seven pages in both languages each have the
                   bar's seven tabs in that order, the Games tab among them (to the hub of the page's language), and
                   exactly one current tab, the page's own (Games on /games/ and /es/games/); Bingo's page has none.
  * Fits         — /games/ and /es/games/ at 320, 390, 768, 1024 and 1280px, at 100 % and 150 % text: the page never
                   scrolls sideways, the bar stays inside the window, the Games tab is in view at load — clear of the
                   faded edges —, the fade classes say what the bar shows (it overflows, it is at its start / end),
                   and a bar that overflows was scrolled to bring Games (the sixth tab) into view — app.js on a page
                   without committee.js. At 1280px the seven tabs fit without scrolling. The same on the committee
                   pages that load committee.js too (/tracker/ — the last tab —, /es/photos/, /events/). And every
                   width from 320 to 1440px at 100 % text: one row from 768px in both languages (the tabs sit closer
                   there), below that a miss wider than the fade — never a tab almost all there under it —; one row
                   from 1280px at 150 % text.
  * HighContrast — Windows High Contrast (forced colours) on /games/ and /es/games/: the Games tab is marked (a frame
                   and an underline), no other tab is.
  * OnPaper      — printed, the hub leaves the bar out (it is on the screen before).

    GV_BROWSER_SITE=_site python -m unittest browser.test_r40_subnav -v     (from the tests folder)
"""
from __future__ import annotations

import re
import unittest

from browser.test_site_in_browser import S, SIDEWAYS, new_context, open_page, setUpModule, tearDownModule, url  # noqa: F401

# the bar's tabs, in order ("documents": the Library and the Portfolio in one page since round 41)
PAGES = ("meetings", "events", "documents", "photos", "bulletin", "games", "tracker")


def pre(lang: str) -> str:
    return "es/" if lang == "es" else ""


# The bar at load: its box, the current tab's, the clear middle between the fades (2.5rem each, none at an end:
# committee.css .cm-subnav-scroll.is-overflow), and the classes app.js set.
BAR = r"""async () => {
  await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  const row = document.querySelector('.cm-subnav-scroll'), cur = row && row.querySelector('.is-current');
  if (!row) return null;
  const rem = parseFloat(getComputedStyle(document.documentElement).fontSize), fade = 2.5 * rem;
  const rr = row.getBoundingClientRect(), c = cur.getBoundingClientRect(), frame = row.closest('.cm-subnav').getBoundingClientRect();
  const over = row.scrollWidth > row.clientWidth + 1, max = row.scrollWidth - row.clientWidth;
  let l = rr.left + row.clientLeft, r = l + row.clientWidth;
  if (over && row.scrollLeft > 1) l += fade;
  if (over && row.scrollLeft < max - 1) r -= fade;
  return { over, left: row.scrollLeft, max, cls: { overflow: row.classList.contains('is-overflow'),
           start: row.classList.contains('at-start'), end: row.classList.contains('at-end') },
           frameL: frame.left, frameR: frame.right, W: document.documentElement.clientWidth,
           cur: cur.getAttribute('href'), curL: c.left, curR: c.right, curW: c.width, bandL: l, bandR: r,
           tabs: row.querySelectorAll('.cm-subnav-link').length,
           committeeJs: [...document.scripts].some((s) => /\/committee\.js/.test(s.src)) };
}"""


class Present(unittest.TestCase):
    def test_the_seven_pages_and_their_current_tab(self):
        site = S["site"]
        for lang in ("en", "es"):
            for key in PAGES:
                with self.subTest(lang=lang, page=key):
                    html = (site / pre(lang) / key / "index.html").read_text(encoding="utf-8")
                    bars = re.findall(r'<nav class="cm-subnav-bar[^"]*".*?</nav>', html, re.S)
                    self.assertEqual(len(bars), 1, "one bar")
                    tabs = re.findall(r'<a href="([^"]+)" class="cm-subnav-link( is-current)?"( aria-current="page")?>', bars[0])
                    self.assertEqual(len(tabs), len(PAGES), tabs)
                    for (h, _, _), k in zip(tabs, PAGES):
                        self.assertTrue(h.endswith(f"/{pre(lang)}{k}/"), f"{h}: the {k} tab in the page's language")
                        self.assertEqual("/es/" in h, lang == "es", h)
                    current = [h for h, on, aria in tabs if on or aria]
                    self.assertEqual(current, [h for h, on, aria in tabs if on and aria], "is-current and aria-current together")
                    self.assertEqual(len(current), 1)
                    self.assertTrue(current[0].endswith(f"/{pre(lang)}{key}/"), current)
            with self.subTest(lang=lang, page="games/bingo"):
                bingo = (site / pre(lang) / "games" / "bingo" / "index.html").read_text(encoding="utf-8")
                self.assertNotIn("cm-subnav", bingo, "a game's own page has no bar")


class Fits(unittest.TestCase):
    maxDiff = None

    def check(self, problems: list, where: str, b: dict, s: dict, key: str) -> None:
        if s["moved"] > 0 or s["scrollWidth"] > s["width"]:
            problems.append(f"{where}: the page scrolls {s['moved']}px sideways: {s['wide']}")
        if b["tabs"] != 7:
            problems.append(f"{where}: {b['tabs']} tabs")
        if b["frameL"] < -1 or b["frameR"] > b["W"] + 1:
            problems.append(f"{where}: the bar reaches past the window ({b['frameL']:.0f}–{b['frameR']:.0f} of {b['W']})")
        if not b["cur"].endswith(f"/{key}/"):
            problems.append(f"{where}: the current tab is {b['cur']}")
        band = b["bandR"] - b["bandL"]
        if b["curW"] <= band and (b["curL"] < b["bandL"] - 1 or b["curR"] > b["bandR"] + 1):
            problems.append(f"{where}: the current tab ({b['curL']:.0f}–{b['curR']:.0f}) is not clear of the fades "
                            f"({b['bandL']:.0f}–{b['bandR']:.0f})")
        want = {"overflow": b["over"], "start": b["left"] <= 1, "end": b["left"] >= b["max"] - 1}
        if b["cls"] != want:
            problems.append(f"{where}: the fade classes {b['cls']}, the bar {want}")

    def test_the_hub_at_every_width(self):
        problems, over = [], set()
        for lang in ("en", "es"):
            for width in (320, 390, 768, 1024, 1280):
                for text in (100, 150):
                    where = f"/{pre(lang)}games/ {width}px {text} %"
                    ctx = new_context(width, 800, lang=lang, prefs={"text": text} if text != 100 else None)
                    try:
                        page = open_page(ctx, pre(lang) + "games/")
                        b = page.evaluate(BAR)
                        self.assertIsNotNone(b, f"{where}: the bar")
                        self.assertFalse(b["committeeJs"], "the hub loads no committee.js: app.js drives the bar")
                        self.check(problems, where, b, page.evaluate(SIDEWAYS), pre(lang) + "games")
                        if b["over"]:
                            over.add(width)
                            # Games is the sixth of seven tabs: a bar that overflows was scrolled to bring it in
                            if b["left"] <= 1:
                                problems.append(f"{where}: the bar overflows and was not scrolled to the Games tab")
                        if width == 1280 and text == 100 and b["over"]:
                            problems.append(f"{where}: the seven tabs do not fit")
                    finally:
                        ctx.close()
        self.assertEqual(problems, [])
        self.assertIn(320, over, "the bar scrolls on a small phone (else the fades were not checked)")

    def test_never_a_near_miss(self):
        # The seventh tab made the bar miss fitting by 1–65px at 800–868px (iPad portrait 810–834, phone landscape
        # 844–852): the 2.5rem fade then lay on a tab that was almost all there — "Registr" on /es/meetings/, "Meetings"
        # faded on /games/ —, a clipped tab, not a row that scrolls. From 768px (48rem) the tabs sit closer
        # (committee.css), so at 100 % text, in both languages, the bar fits from 768px — or misses by more than a
        # fade's width, so the cut tab is plainly one the row scrolls to. At 150 % text: one row from 1280px (Spanish
        # missed by 26px). The bar is the same on all seven pages: the hub stands for them; the window is resized
        # (app.js's resize handler marks the fades again).
        widths = sorted(set(range(320, 1441, 16)) | {767, 810, 820, 834, 844, 852, 873, 915, 932, 1023, 1180, 1366})
        # (two frames after the window has its new width: Chrome applies the media queries of a resize a frame late)
        row = r"""async (want) => {
          const frame = () => new Promise((r) => requestAnimationFrame(r));
          for (let i = 0; i < 20 && window.innerWidth !== want; i++) await frame();
          await frame(); await frame();
          const row = document.querySelector('.cm-subnav-scroll');
          return { miss: row.scrollWidth - row.clientWidth, cls: row.classList.contains('is-overflow'),
                   fade: 2.5 * parseFloat(getComputedStyle(document.documentElement).fontSize),
                   W: document.documentElement.clientWidth };
        }"""
        problems = []
        for lang in ("en", "es"):
            for text, sizes in ((100, widths), (150, (1280, 1366, 1440))):
                ctx = new_context(sizes[0], 800, lang=lang, prefs={"text": text} if text != 100 else None)
                try:
                    page = open_page(ctx, pre(lang) + "games/")
                    for width in sizes:
                        page.set_viewport_size({"width": width, "height": 800})
                        b = page.evaluate(row, width)
                        where = f"/{pre(lang)}games/ {b['W']}px {text} %"
                        if b["cls"] != (b["miss"] > 1):
                            problems.append(f"{where}: the bar misses by {b['miss']}px, is-overflow {b['cls']}")
                        if width >= 768 and b["miss"] > 1:
                            problems.append(f"{where}: the seven tabs miss one row by {b['miss']}px")
                        elif 1 < b["miss"] <= b["fade"]:
                            problems.append(f"{where}: the bar misses by {b['miss']}px, less than its fade "
                                            f"({b['fade']:.0f}px): a tab almost all there is faded")
                finally:
                    ctx.close()
        self.assertEqual(problems, [])

    def test_the_committee_pages_too(self):
        # (committee.js is on these pages, without the bar's part since round 40)
        problems = []
        for width, lang, key, prefs in ((390, "en", "tracker", None), (320, "es", "photos", {"text": 150}),
                                        (390, "en", "events", None)):
            where = f"/{pre(lang)}{key}/ {width}px {prefs or ''}"
            ctx = new_context(width, 800, lang=lang, prefs=prefs)
            try:
                page = open_page(ctx, pre(lang) + key + "/")
                b = page.evaluate(BAR)
                self.assertTrue(b and b["committeeJs"], where)
                self.check(problems, where, b, page.evaluate(SIDEWAYS), pre(lang) + key)
                self.assertTrue(b["over"], f"{where}: the bar scrolls here")
                if key == "tracker" and not b["cls"]["end"]:
                    problems.append(f"{where}: the last tab is current and the bar is not at its end")
            finally:
                ctx.close()
        self.assertEqual(problems, [])


# (tests/browser/test_r39_a11y.py SUBNAV: the tabs' frame and underline)
SUBNAV = r"""() => [...document.querySelectorAll('.cm-subnav-link')].map((a) => { const cs = getComputedStyle(a), s = a.querySelector('span');
  return { href: a.getAttribute('href'), current: a.getAttribute('aria-current') === 'page', outline: cs.outlineStyle,
           width: parseFloat(cs.outlineWidth) || 0, underline: getComputedStyle(s).textDecorationLine }; })"""


class HighContrast(unittest.TestCase):
    def test_the_games_tab_is_marked(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = new_context(1280, 800, lang=lang)
                try:
                    page = open_page(ctx, pre(lang) + "games/")
                    page.emulate_media(forced_colors="active")
                    page.wait_for_timeout(100)
                    tabs = page.evaluate(SUBNAV)
                    cur = [t for t in tabs if t["current"]]
                    self.assertEqual(len(cur), 1, tabs)
                    self.assertTrue(cur[0]["href"].endswith(f"/{pre(lang)}games/"), cur)
                    self.assertEqual((cur[0]["outline"], cur[0]["underline"]), ("solid", "underline"), cur[0])
                    self.assertGreaterEqual(cur[0]["width"], 2)
                    self.assertEqual({(t["outline"], t["underline"]) for t in tabs if not t["current"]}, {("none", "none")})
                finally:
                    ctx.close()


class OnPaper(unittest.TestCase):
    def test_the_hub_prints_without_the_bar(self):
        shown = "() => [...document.querySelectorAll('.cm-subnav-bar, .cm-subnav-link')].some((e) => e.getClientRects().length)"
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = new_context(740, 1000, lang=lang)
                try:
                    page = open_page(ctx, pre(lang) + "games/")
                    self.assertTrue(page.evaluate(shown), "the bar is on the screen")
                    page.emulate_media(media="print")
                    page.wait_for_timeout(100)
                    self.assertFalse(page.evaluate(shown), "the bar is not printed")
                finally:
                    ctx.close()


if __name__ == "__main__":
    unittest.main()
