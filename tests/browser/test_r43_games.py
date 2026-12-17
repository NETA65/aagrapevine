"""Round 43 · what every game's page and sheet shares, in a real browser (tests/browser/__init__.py says how to run these;
the site server, the browser and the helpers are test_site_in_browser.py's; the shared code and the built pages on their
own: tests/test_r43_games.py).

  * Bars         — the two rows of tabs of a game's own page (eleventy/filters/committee.js gamesNav): at 320, 390, 768,
                   1024 and 1280 px, 100 % and 150 % text, both languages — the page never scrolls sideways, the frame
                   stays inside the window, each row's own tab (Games in the first, the game in the second) is in view
                   at load, clear of the faded edges, and the fade classes say what each row shows; every width from 320
                   to 1440 px at 100 %: both rows on one line from 768 px, below that a miss wider than the fade (never a
                   tab almost all there under it), one line from 1280 px at 150 %; on phones at larger text and with
                   relaxed spacing the words of the current tab and of a tab with keyboard focus lie between the fades,
                   the longest names too; a fade never wider than what it hides; the first section starts under them;
                   Windows High Contrast marks the page's tab and the section's; not on paper; the wheel's and the
                   raffle's presentation views cover them.
  * Start        — what is under a game's builder is below the first screen before the scripts run: nothing jumps as it
                   starts; the place kept for it goes when its script does not run.
  * Strip        — GVGamesUI.contactStrip + fitInfo at every width from 1.6 to 11 inches, both languages, normal, compact
                   and Large print: the box GVGames.infoBox said, nothing sticking out, the owner's whole lines at every
                   width (compact: the meeting place always said from 2.2 inches), no words under 7 pt (Large print 9), a time
                   range on one line, an address broken at its own places only, the QR code at its size and drawn; the
                   same answer without measuring again; its lines' own heights (1.15 and 1.24, what the build's estimate
                   counts) wherever a game puts it, so relaxed spacing prints the same words at the same size.
  * WordSearch   — the strip on the sheets (the game to copy): in the preview and on paper alike, both languages, Letter
                   and A4, portrait and landscape, every difficulty, Large print, black and white: one strip a puzzle,
                   none on a key (one there too while the owner requires it: round 44), nothing sticking out, no word lost
                   for it; in landscape the grid gets the room the strip leaves (Large print's strip under its list, a list
                   a size or two smaller for a roomier layout, smaller still under the core's floor); a long run's sheets
                   fitted as the preview fits each; the switch, the link and the saved settings; the no-JavaScript
                   sample's strip fits too. The checks that turn the strip off run on the pages built with
                   games.contactOptional true (fixture_pages.optional_games: a visitor may, the round-43 way).
  * Paper        — every game's sheet: the same styles on a phone at 150 % text as on a wide screen (no automatic hyphens,
                   which paper does not have); printed, a hair shorter than its page (Letter, A4, either way), the rest
                   where the preview has it, and no room under them for a notice of the screen: no blank page.
  * Instructions — two lines on the sheet, whatever is typed: the words as they are while they fit, smaller (8 pt at
                   least), then cut after a whole word with "…"; the line under the box says which words are left out;
                   the box keeps every word; a typed line break kept; the same on paper; measured again with the paper,
                   the language and Large print; the line under the box waits for the measure, and is said when the typing
                   rests; nothing of a sheet there is not; the box is as tall as the game's own words in it, on a phone too.
  * Year         — "© 2026 …" by Central time, worked out when a sheet is drawn and when it is printed: New Year's Eve at
                   11 PM in Texas is still the old year, the same tab prints the new one after midnight.

    GV_BROWSER_SITE=_site python -m unittest browser.test_r43_games -v     (from the tests folder)
"""
from __future__ import annotations

import itertools
import json
import re
import unittest
from pathlib import Path
from urllib.parse import quote

from browser.fixture_pages import optional_games, serving
from browser.test_r40_word_search import pdf_pages
from browser.test_site_in_browser import (S, SIDEWAYS, answered, new_context, open_page, setUpModule,  # noqa: F401
                                          tearDownModule, url)

ROOT = Path(__file__).resolve().parents[2]
SLUGS = ("bingo", "word-search", "crossword", "missing-titles", "prize-wheel", "raffle", "tic-tac-toe")
STRIP_WORDS = {k: v for k, v in json.loads((ROOT / "src" / "_i18n" / "bingo.json").read_text(encoding="utf-8")).items()
               if k.startswith("bingo.card.")}
UI_WORDS = json.loads((ROOT / "src" / "_i18n" / "games.json").read_text(encoding="utf-8"))
NB = " "


def pre(lang: str) -> str:
    return "es/" if lang == "es" else ""


def errors_of(page, into: list) -> None:
    page.on("pageerror", lambda e: into.append(str(e).splitlines()[0][:200]))


def frames(page) -> None:
    page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")


def open_ws(ctx, lang: str = "en", hash_: str = "", errors: list | None = None):
    page = ctx.new_page()
    if errors is not None:
        errors_of(page, errors)
    answered(page.goto(url(pre(lang) + "games/word-search/" + hash_), wait_until="load", timeout=60_000), "games/word-search/")
    page.evaluate("async () => { if (document.fonts && document.fonts.ready) await document.fonts.ready; }")
    page.wait_for_selector(".wds-stage .wds-sheet", timeout=15_000)
    frames(page)
    return page


# ---------------------------------------------------------------------------------------------------- the rows of tabs
# each row: its current tab against the clear middle between its fades, and the classes app.js set (as
# tests/browser/test_r40_subnav.py measures the committee bar alone)
ROWS = r"""async () => {
  await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
  const frame = document.querySelector('.cm-subnav').getBoundingClientRect();
  return { W: document.documentElement.clientWidth, frameL: frame.left, frameR: frame.right, frameB: frame.bottom,
    head: document.querySelector('main h2').getBoundingClientRect().top,
    rows: [...document.querySelectorAll('.cm-subnav-scroll')].map((row) => {
      const cur = row.querySelector('.is-current, .is-section');
      const rr = row.getBoundingClientRect(), c = cur.getBoundingClientRect();
      const over = row.scrollWidth > row.clientWidth + 1, max = row.scrollWidth - row.clientWidth;
      const fade = Math.min(2.5 * rem, row.clientWidth / 10);
      let l = rr.left + row.clientLeft, r = l + row.clientWidth;
      if (over) { l += Math.min(fade, row.scrollLeft); r -= Math.min(fade, max - row.scrollLeft); }
      return { over, left: row.scrollLeft, max, cls: { overflow: row.classList.contains('is-overflow'),
               start: row.classList.contains('at-start'), end: row.classList.contains('at-end') },
               cur: cur.getAttribute('href'), aria: cur.getAttribute('aria-current'), curL: c.left, curR: c.right, curW: c.width,
               curH: c.height, bandL: l, bandR: r, tabs: row.querySelectorAll('.cm-subnav-link').length };
    }) };
}"""


class Bars(unittest.TestCase):
    maxDiff = None

    def test_every_game_at_every_width(self):
        problems = []
        widths = {"bingo": (320, 1024), "word-search": (320, 390, 768, 1024, 1280), "crossword": (390, 1280), "missing-titles": (320, 768),
                  "prize-wheel": (320, 1024), "raffle": (390, 1280), "tic-tac-toe": (320, 1280)}
        for lang in ("en", "es"):
            for slug in SLUGS:
                for text in (100, 150):
                    ctx = new_context(widths[slug][0], 800, lang=lang, prefs={"text": text} if text != 100 else None)
                    try:
                        page = None
                        for width in widths[slug]:
                            where = f"/{pre(lang)}games/{slug}/ {width}px {text} %"
                            # (a fresh load at each width: the rows bring their tabs into view when the page opens)
                            if page is not None:
                                page.close()
                            page = ctx.new_page()
                            page.set_viewport_size({"width": width, "height": 800})
                            answered(page.goto(url(pre(lang) + f"games/{slug}/"), wait_until="load", timeout=60_000), slug)
                            page.evaluate("async () => { if (document.fonts && document.fonts.ready) await document.fonts.ready; }")
                            b, s = page.evaluate(ROWS), page.evaluate(SIDEWAYS)
                            if s["moved"] > 0 or s["scrollWidth"] > s["width"]:
                                problems.append(f"{where}: the page scrolls {s['moved']}px sideways: {s['wide']}")
                            if b["frameL"] < -1 or b["frameR"] > b["W"] + 1:
                                problems.append(f"{where}: the bars reach past the window")
                            if b["head"] < b["frameB"] + 24:
                                problems.append(f"{where}: the first heading is {b['head'] - b['frameB']:.0f}px under the bars")
                            want = [(f"/{pre(lang)}games/", "true"), (f"/{pre(lang)}games/{slug}/", "page")]
                            if [(r["cur"].endswith(w), r["aria"]) for r, (w, _) in zip(b["rows"], want)] != [(True, "true"), (True, "page")]:
                                problems.append(f"{where}: {[(r['cur'], r['aria']) for r in b['rows']]}")
                            for i, r in enumerate(b["rows"]):
                                # (the committee's seven tabs; All games and the seven games — round 52)
                                if r["tabs"] != (7, 8)[i]:
                                    problems.append(f"{where}: row {i}: {r['tabs']} tabs")
                                if r["curH"] < 44:
                                    problems.append(f"{where}: row {i}: a tab {r['curH']:.0f}px tall")
                                band = r["bandR"] - r["bandL"]
                                if r["curW"] <= band and (r["curL"] < r["bandL"] - 1 or r["curR"] > r["bandR"] + 1):
                                    problems.append(f"{where}: row {i}: the current tab ({r['curL']:.0f}–{r['curR']:.0f}) is not clear "
                                                    f"of the fades ({r['bandL']:.0f}–{r['bandR']:.0f})")
                                cls = {"overflow": r["over"], "start": r["left"] <= 1, "end": r["left"] >= r["max"] - 1}
                                if r["cls"] != cls:
                                    problems.append(f"{where}: row {i}: the fade classes {r['cls']}, the row {cls}")
                    finally:
                        ctx.close()
        self.assertEqual(problems, [])

    def test_never_a_near_miss(self):
        widths = sorted(set(range(320, 1441, 20)) | {767, 768, 789, 810, 820, 834, 844, 852, 873, 896, 915, 932, 959, 960, 1023, 1024, 1180, 1366})
        row = r"""async (want) => {
          const frame = () => new Promise((r) => requestAnimationFrame(r));
          for (let i = 0; i < 20 && window.innerWidth !== want; i++) await frame();
          await frame(); await frame();
          const fade = 2.5 * parseFloat(getComputedStyle(document.documentElement).fontSize);
          return [...document.querySelectorAll('.cm-subnav-scroll')].map((r) => ({ miss: r.scrollWidth - r.clientWidth,
                   cls: r.classList.contains('is-overflow'), fade }));
        }"""
        problems = []
        for lang in ("en", "es"):
            for text, sizes in ((100, widths), (150, (1280, 1366, 1440, 1536, 1920))):
                ctx = new_context(sizes[0], 800, lang=lang, prefs={"text": text} if text != 100 else None)
                try:
                    page = open_page(ctx, pre(lang) + "games/raffle/")
                    for width in sizes:
                        page.set_viewport_size({"width": width, "height": 800})
                        for i, r in enumerate(page.evaluate(row, width)):
                            where = f"/{pre(lang)}games/raffle/ {width}px {text} % row {i}"
                            if r["cls"] != (r["miss"] > 1):
                                problems.append(f"{where}: misses by {r['miss']}px, is-overflow {r['cls']}")
                            if width >= 768 and r["miss"] > 1:
                                problems.append(f"{where}: misses one line by {r['miss']}px")
                            elif 1 < r["miss"] <= r["fade"]:
                                problems.append(f"{where}: misses by {r['miss']}px, less than its fade")
                finally:
                    ctx.close()
        self.assertEqual(problems, [])

    def test_the_longest_names_at_larger_text(self):
        # (2.5rem is 60px at 150 % text: "Títulos escondidos", white on blue, lay under both fades of a 270px row, and with
        # the keyboard's focus its end and its ring were cut off)
        words = r"""async (focused) => {
          await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
          const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
          const tabs = focused ? [document.activeElement].filter((a) => a.matches('.cm-subnav-link')) : [...document.querySelectorAll('.cm-subnav-link[aria-current]')];
          return tabs.map((a) => { const row = a.closest('.cm-subnav-scroll'), b = row.getBoundingClientRect(), t = a.getBoundingClientRect();
            const s = a.querySelector('span').getBoundingClientRect(), fade = Math.min(2.5 * rem, row.clientWidth / 10);
            const l = Math.min(fade, row.scrollLeft), r = Math.min(fade, row.scrollWidth - row.clientWidth - row.scrollLeft);
            return { name: a.textContent.trim(), words: [Math.round(s.left - b.left - l), Math.round(b.right - r - s.right)],
                     tab: [Math.round(t.left - b.left), Math.round(b.right - t.right)], inTab: s.left >= t.left - 0.5 && s.right <= t.right + 0.5,
                     h: t.height, mask: getComputedStyle(row).maskImage, over: row.classList.contains('is-overflow') }; });
        }"""
        problems, seen = [], 0
        for lang, width, prefs in (("es", 320, {"text": 150}), ("es", 360, {"text": 150}), ("es", 390, {"text": 150}), ("es", 320, {"text": 130}),
                                   ("es", 320, {"text": 115, "spacing": "relaxed"}), ("es", 320, {"text": 150, "spacing": "relaxed"}),
                                   ("es", 390, {"text": 150, "spacing": "relaxed"}), ("en", 320, {"text": 150})):
            ctx = new_context(width, 800, lang=lang, prefs=prefs)
            try:
                page = None
                for slug in ("missing-titles", "prize-wheel", "word-search"):
                    if page is not None:
                        page.close()
                    page = open_page(ctx, pre(lang) + f"games/{slug}/")
                    page.evaluate("async () => { if (document.fonts && document.fonts.ready) await document.fonts.ready; }")
                    got = page.evaluate(words, False)
                    page.locator(".cm-subnav-link").first.focus()
                    if slug == "word-search":            # (the keyboard's way through both rows)
                        for _ in range(13):
                            page.keyboard.press("Tab")
                            got += page.evaluate(words, True)
                        self.assertEqual(len(got), 15)
                    for t in got:
                        seen += 1
                        if min(t["words"]) < -2 or min(t["tab"]) < -1 or not t["inTab"] or t["h"] < 44:
                            problems.append(f"{lang} {width}px {prefs} {slug}: {t}")
                        if t["over"]:
                            self.assertIn("10%", t["mask"], "a fade at most a tenth of the row")
            finally:
                ctx.close()
        self.assertGreater(seen, 100)
        self.assertEqual(problems, [])

    def test_a_fade_never_wider_than_what_it_hides(self):
        # (Spanish at 130 % on 1024px misses one line by 16px: "Sorteo" was half faded, all of it on the screen)
        ctx = new_context(1024, 800, lang="es", prefs={"text": 130})
        try:
            page = open_page(ctx, "es/games/word-search/")
            row = "(i) => { const r = document.querySelectorAll('.cm-subnav-scroll')[i]; return [r.style.getPropertyValue('--off-l'), r.style.getPropertyValue('--off-r'), r.scrollLeft, r.scrollWidth - r.clientWidth]; }"
            page.evaluate("async () => { if (document.fonts && document.fonts.ready) await document.fonts.ready; }")
            frames(page)
            off_l, off_r, left, miss = page.evaluate(row, 1)
            self.assertTrue(1 < miss < 40 and left <= 1, (left, miss))
            self.assertEqual((off_l, off_r), ("0px", f"{miss}px"))
            self.assertIn("var(--off-r", self.rule(page))
            # the last tab with the keyboard: in full, the other side faded over what it hides
            page.locator(".cm-subnav-row.is-games .cm-subnav-link").first.focus()
            for _ in range(6):
                page.keyboard.press("Tab")
            frames(page)
            off_l, off_r, left, miss = page.evaluate(row, 1)
            self.assertEqual((off_l, off_r), (f"{left:g}px", f"{miss - left:g}px"))
            self.assertTrue(page.evaluate("() => { const a = document.activeElement.getBoundingClientRect(), b = document.activeElement.parentElement.getBoundingClientRect(); return a.right <= b.right + 1; }"))
        finally:
            ctx.close()

    def rule(self, page) -> str:
        """The fades' own rule, as the page's stylesheet has it."""
        return page.evaluate("""() => { const out = []; const walk = (rules) => { for (const r of rules) { if (r.selectorText === '.cm-subnav-scroll.is-overflow') out.push(r.cssText); else if (r.cssRules) walk(r.cssRules); } };
          for (const s of document.styleSheets) { try { walk(s.cssRules); } catch (e) { /* another site's */ } } return out.join(' '); }""")

    def test_high_contrast_paper_and_the_keyboard(self):
        tabs = r"""() => [...document.querySelectorAll('.cm-subnav-link')].map((a) => { const cs = getComputedStyle(a);
          return { aria: a.getAttribute('aria-current') || '', outline: cs.outlineStyle, underline: getComputedStyle(a.querySelector('span')).textDecorationLine }; })"""
        shown = "() => [...document.querySelectorAll('.cm-subnav-bar, .cm-subnav-link')].some((e) => e.getClientRects().length)"
        ctx = new_context(1280, 800)
        try:
            page = open_page(ctx, "games/crossword/")
            page.emulate_media(forced_colors="active")
            page.wait_for_timeout(100)
            got = {t["aria"]: (t["outline"], t["underline"]) for t in page.evaluate(tabs)}
            self.assertEqual(got, {"": ("none", "none"), "true": ("none", "underline"), "page": ("solid", "underline")})
            page.emulate_media(forced_colors="none", media="print")
            page.wait_for_timeout(100)
            self.assertFalse(page.evaluate(shown), "the bars are not printed")
            page.emulate_media(media="screen")
            # from the keyboard: the two rows' tabs one after the other, each in view with its ring
            page.set_viewport_size({"width": 390, "height": 800})
            page.locator(".cm-subnav-link").first.focus()
            for n in range(1, 14):
                page.keyboard.press("Tab")
                frames(page)
                at = page.evaluate("""() => { const a = document.activeElement, r = a.getBoundingClientRect(), row = a.closest('.cm-subnav-scroll');
                  if (!row) return null; const b = row.getBoundingClientRect();
                  return { i: [...document.querySelectorAll('.cm-subnav-link')].indexOf(a), in: r.left >= b.left - 1 && r.right <= b.right + 1 }; }""")
                self.assertEqual(at, {"i": n, "in": True}, f"Tab {n}")
        finally:
            ctx.close()

    def test_the_presentation_views_cover_them(self):
        # (as on a phone: no full screen for an element — the page's own view)
        no_full = "() => {}; Element.prototype.requestFullscreen = undefined; Element.prototype.webkitRequestFullscreen = undefined;"
        for slug, open_btn, view in (("prize-wheel", ".whl-present-btn", ".whl-play.is-own"), ("raffle", '[x-ref="presentBtn"]', ".rfl-present")):
            with self.subTest(game=slug):
                ctx = new_context(390, 844)
                ctx.add_init_script(no_full)
                try:
                    page = open_page(ctx, f"games/{slug}/")
                    page.wait_for_timeout(300)
                    if slug == "raffle":
                        page.fill("#rfl-ranges", "1-50")
                    page.locator(open_btn).first.click()
                    page.wait_for_selector(view, timeout=8000)
                    page.evaluate("() => window.scrollTo(0, 0)")
                    frames(page)
                    hit = page.evaluate("""(view) => { const out = [];
                      for (const a of document.querySelectorAll('.cm-subnav-link')) { const r = a.getBoundingClientRect();
                        if (!r.width || r.bottom < 0 || r.top > innerHeight || r.right < 0 || r.left > innerWidth) continue;
                        const e = document.elementFromPoint(Math.min(innerWidth - 2, Math.max(1, r.left + r.width / 2)), Math.min(innerHeight - 2, Math.max(1, r.top + r.height / 2)));
                        if (!e || !e.closest(view)) out.push(a.textContent); } return out; }""", view)
                    self.assertEqual(hit, [], "no tab shows through the view")
                finally:
                    ctx.close()


class Start(unittest.TestCase):
    def test_what_is_under_a_builder_never_jumps_as_it_starts(self):
        # (the Prize Wheel and Missing Titles took no room till their script ran: on a phone the tips under them jumped a
        # screen down, a layout shift of 0.44 and 0.16) — as the page is before its scripts have run
        for slug in SLUGS:
            for width, height in ((390, 844), (1440, 900)):
                with self.subTest(game=slug, width=width):
                    ctx = new_context(width, height)
                    try:
                        page = ctx.new_page()
                        page.route("**/assets/vendor/alpine*", lambda r: r.abort())
                        answered(page.goto(url(f"games/{slug}/"), wait_until="load", timeout=60_000), slug)
                        under = page.evaluate("document.querySelector('#tips').getBoundingClientRect().top + scrollY")
                        self.assertGreater(under, height, "the next section starts under the first screen")
                    finally:
                        ctx.close()

    def test_the_place_kept_goes_when_the_game_cannot_start(self):
        for slug in ("prize-wheel", "missing-titles"):
            with self.subTest(game=slug):
                ctx = new_context(390, 844)
                try:
                    page = ctx.new_page()
                    page.route(f"**/{slug}.js*", lambda r: r.abort())
                    answered(page.goto(url(f"games/{slug}/"), wait_until="load", timeout=60_000), slug)
                    page.wait_for_function("() => [...document.querySelectorAll('.gm-alert')].some((e) => e.getClientRects().length)", timeout=15_000)
                    gap = page.evaluate("""() => { const a = [...document.querySelectorAll('.gm-alert')].find((e) => e.getClientRects().length);
                      return document.querySelector('#tips').getBoundingClientRect().top - a.getBoundingClientRect().bottom; }""")
                    self.assertLess(gap, 200, "the notice, then the rest of the page")
                finally:
                    ctx.close()


# ---------------------------------------------------------------------------------------------------- the strip
SWEEP = r"""([lang, opts]) => {
  const U = window.GVGamesUI, G = window.GVGames, out = [];
  const host = document.createElement('div');
  host.style.cssText = 'position:absolute;left:0;top:0;width:13in;background:#fff;z-index:999';
  document.body.appendChild(host);
  for (let w = 1.6; w <= 11; w = Math.round((w + 0.1) * 10) / 10) {
    const a = document.createElement('article');
    a.className = 'gm-sheet'; a.lang = lang;
    a.style.cssText = '--pw:' + (w + 0.8) + 'in;--ph:6in;position:static';
    const s = U.contactStrip(lang, Object.assign({ w }, opts)), box = G.infoBox(w, opts);
    // (in a place with a line height of its own, as the crossword's clues: the strip's lines keep theirs)
    const at = document.createElement('div');
    at.style.lineHeight = '1.9';
    at.appendChild(s); a.appendChild(at); host.appendChild(a);
    const r = U.fitInfo(a), again = U.contactStrip(lang, Object.assign({ w }, opts));
    const sb = s.getBoundingClientRect(), over = [], broken = [];
    for (const e of s.querySelectorAll('*')) {
      const q = e.getBoundingClientRect();
      if (q.width && (q.right > sb.right + 0.6 || q.bottom > sb.bottom + 0.6 || q.top < sb.top - 0.6 || q.left < sb.left - 0.6)) over.push(e.className || e.tagName);
    }
    for (const e of s.querySelectorAll('.gm-sheet-info-nb')) if (e.getClientRects().length > 1) broken.push(e.textContent);
    // an address on two lines: each line starts at one of its places (the text after a <wbr>)
    for (const e of s.querySelectorAll('.gm-sheet-info-ad')) {
      const lines = new Set(); let prev = null;
      for (const n of e.childNodes) { if (n.nodeType !== 3) continue;
        const rg = document.createRange(); rg.selectNodeContents(n);
        if (rg.getClientRects().length > 1) broken.push(n.textContent); }
    }
    const pts = [...s.querySelectorAll('p, b, span, figcaption')].map((e) => parseFloat(getComputedStyle(e).fontSize) * 0.75);
    const svg = s.querySelector('svg'), q = svg && svg.getBoundingClientRect(), bb = svg && svg.querySelector('use').getBBox();
    const lh = (sel) => [...new Set([...s.querySelectorAll(sel)].map((e) => { const cs = getComputedStyle(e); return Math.round(100 * parseFloat(cs.lineHeight) / parseFloat(cs.fontSize)) / 100; }))];
    const txt = s.querySelector('.gm-sheet-info-txt').lastElementChild.getBoundingClientRect(), hole = box.dir === 'col' ? (q.top - txt.bottom) / 96 : 0;
    out.push({ w, hole, lh: [lh('.gm-sheet-info-h'), lh('.gm-sheet-info-li')], form: r.form, pt: r.pt, box, h: sb.height / 96, over, broken, min: Math.min(...pts), qr: q ? [q.width / 96, q.height / 96] : null,
      drawn: !!(bb && bb.width > 0), cap: s.querySelector('figcaption') && s.querySelector('figcaption').textContent,
      head: s.querySelector('.gm-sheet-info-h').textContent, dots: [...s.querySelectorAll('.gm-sheet-info-li')].map((p) => p.textContent),
      again: again.dataset.form === s.dataset.form && again.style.getPropertyValue('--ipt') === s.style.getPropertyValue('--ipt') });
    host.removeChild(a);
  }
  host.remove();
  return out;
}"""


class Strip(unittest.TestCase):
    maxDiff = None

    def test_every_width_both_languages(self):
        problems = []
        ctx = new_context(1300, 900)
        try:
            page = open_ws(ctx)
            info = page.evaluate("JSON.parse(document.getElementById('gm-info').textContent).info")
            for lang in ("en", "es"):
                # (own, ownLarge: the box a game asks for in its sheet's language — English needs a lower one in a narrow column)
                kinds = {"normal": {}, "own": {"lang": lang}, "compact": {"compact": True, "lang": lang}, "large": {"large": True},
                         "ownLarge": {"large": True, "lang": lang}, "largeCompact": {"large": True, "compact": True}}
                for kind, opts in kinds.items():
                    floor = 9 if opts.get("large") else 7
                    for r in page.evaluate(SWEEP, [lang, opts]):
                        where = f"{lang} {kind} {r['w']} in ({r['form']} {r['pt']} pt)"
                        if r["over"] or r["broken"]:
                            problems.append(f"{where}: sticks out {r['over']}, broken {r['broken']}")
                        if abs(r["h"] - r["box"]["h"]) > 0.02:
                            problems.append(f"{where}: {r['h']:.3f} in tall, the box is {r['box']['h']}")
                        if r["min"] < floor - 0.01:
                            problems.append(f"{where}: words at {r['min']} pt")
                        if r["lh"] != [[1.15], [1.24]]:
                            problems.append(f"{where}: line heights {r['lh']}")
                        if not r["qr"] or min(r["qr"]) < 0.595 or not r["drawn"]:
                            problems.append(f"{where}: the QR code {r['qr']}, drawn {r['drawn']}")
                        if r["hole"] > 0.16:
                            problems.append(f"{where}: {r['hole']:.2f} in of nothing between the words and the QR code")
                        if r["w"] >= 2.2 and r["form"] not in ("long", "mid"):
                            problems.append(f"{where}: the meeting place is not said")
                        if not opts.get("compact") and r["form"] != "long":
                            problems.append(f"{where}: not the owner's whole lines")
                        if not r["again"]:
                            problems.append(f"{where}: measured again")
                        if (r["head"], r["cap"]) != (STRIP_WORDS["bingo.card.info_h"][lang], STRIP_WORDS["bingo.card.qr"][lang]):
                            problems.append(f"{where}: {r['head']}, {r['cap']}")
                        if r["form"] == "long" and info["gvMeeting"]:
                            want = STRIP_WORDS["bingo.card.gv_meeting"][lang] + ": " + info["gvMeeting"][lang]
                            if r["dots"][0].replace(NB, " ") != want.replace(NB, " "):
                                problems.append(f"{where}: {r['dots'][0]}")
        finally:
            ctx.close()
        self.assertEqual(problems[:20], [])

    def test_relaxed_spacing_prints_the_same(self):
        seen = {}
        for prefs in (None, {"text": 150, "spacing": "relaxed"}):
            ctx = new_context(1300, 900, prefs=prefs)
            try:
                page = open_ws(ctx)
                seen[bool(prefs)] = [(r["w"], r["form"], r["pt"]) for lang in ("en", "es") for opts in ({}, {"compact": True}, {"large": True})
                                     for r in page.evaluate(SWEEP, [lang, opts])]
            finally:
                ctx.close()
        self.assertEqual(seen[True], seen[False])


# the printed sheets: the strip of each (the one shown), nothing sticking out, the smallest words
SHEETS = r"""() => [...document.querySelectorAll('#wds-print > .gm-sheet')].map((a) => {
  const strips = [...a.querySelectorAll('.gm-sheet-info')].filter((s) => s.getClientRects().length);
  const body = a.querySelector('.gm-sheet-body');
  const foot = a.querySelector('.gm-sheet-foot').getBoundingClientRect(), sb = a.getBoundingClientRect();
  return { key: a.classList.contains('wds-keys'), layout: a.dataset.layout, strips: strips.length,
    form: strips.map((s) => s.dataset.form), words: strips.map((s) => s.querySelector('.gm-sheet-info-txt').textContent),
    column: strips.length ? strips[0].getBoundingClientRect().width / 96 : 0,
    inside: strips.every((s) => { const r = s.getBoundingClientRect(); return r.left >= sb.left && r.right <= sb.right + 1 && r.bottom <= foot.top + 1; }),
    stick: strips.some((s) => { const r = s.getBoundingClientRect(); return [...s.querySelectorAll('*')].some((e) => { const q = e.getBoundingClientRect();
      return q.width && (q.right > r.right + 1 || q.bottom > r.bottom + 1 || q.top < r.top - 1); }); }),
    over: Math.max(a.scrollHeight - a.clientHeight, a.scrollWidth - a.clientWidth, body.scrollHeight - body.clientHeight),
    small: [...a.querySelectorAll('.gm-sheet-info *')].some((e) => parseFloat(getComputedStyle(e).fontSize) < 9.32),
    copy: a.querySelector('.gm-sheet-copy').textContent, meta: a.querySelector('.gm-sheet-meta').textContent,
    inks: strips.map((s) => getComputedStyle(s.querySelector('.gm-sheet-info-h')).color),
    letter: (() => { const g = a.querySelector('svg.wds-grid'), vb = g.getAttribute('viewBox').split(' ').map(Number), r = g.getBoundingClientRect();
      return Math.min(r.width / vb[2], r.height / vb[3]) * +g.querySelector('.wds-letters').getAttribute('font-size') * 0.75; })(),
    how: a.querySelector('.wds-how').textContent, howPt: Math.round(parseFloat(getComputedStyle(a.querySelector('.wds-how')).fontSize) * 75) / 100 };
})"""


# how many pages the core says these settings print (the puzzles and their keys)
PAGES_OF = "() => GVWordSearch.pagesOf(Alpine.$data(document.querySelector(\"[x-data^='wordSearchBuilder']\")).s).total"


def printed(page) -> list[dict]:
    """The sheets made by the browser's own Print (beforeprint), as they print; the container emptied again."""
    page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
    page.emulate_media(media="print")
    got = page.evaluate(SHEETS)
    page.emulate_media(media="screen")
    page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
    return got


class WordSearch(unittest.TestCase):
    maxDiff = None

    def test_the_strip_on_every_kind_of_sheet(self):
        cases = []
        for lang in ("en", "es"):
            for paper, orient in (("letter", "portrait"), ("a4", "landscape"), ("letter", "landscape")):
                for level in ("easy", "medium", "hard", "expert"):
                    for large in (0, 1):
                        cases.append((lang, f"level={level}&paper={paper}&orient={orient}&large={large}"))
            cases.append((lang, "level=custom&list=hidden&orient=landscape"))
            cases.append((lang, "level=medium&ink=bw&paper=a4"))
        layouts, problems = set(), []
        ctx = new_context(1280, 900)
        errors: list[str] = []
        try:
            page = open_ws(ctx, errors=errors)
            # (a key page: none in round 43; one while the owner requires the strip on every printed page — round 44)
            on_keys = 1 if page.evaluate("GVGamesUI.infoAlways()") else 0
            for lang, q in cases:
                page.evaluate("(h) => { location.hash = h; }", f"#ws=1&code=K7Q2&lang={lang}&sheets=2&key=end&{q}")
                frames(page)
                page.wait_for_function("(c) => document.querySelector('.wds-stage .wds-sheet') && document.querySelector('.wds-stage .wds-sheet').lang === c", arg=lang)
                frames(page)
                notes = page.evaluate("[...document.querySelectorAll('.wds-notes-in p')].map((p) => p.textContent)")
                prev = page.evaluate("""() => { const a = document.querySelector('.wds-stage .wds-sheet'), s = [...a.querySelectorAll('.gm-sheet-info')].filter((x) => x.getClientRects().length);
                  return { layout: a.dataset.layout, form: s.map((x) => x.dataset.form), words: s.map((x) => x.querySelector('.gm-sheet-info-txt').textContent) }; }""")
                for i, s in enumerate(printed(page)):
                    where = f"{lang} {q} sheet {i + 1}"
                    if s["strips"] != (on_keys if s["key"] else 1):
                        problems.append(f"{where}: {s['strips']} strips")
                    if s["over"] > 1 or s["stick"] or not s["inside"] or s["small"]:
                        problems.append(f"{where}: over {s['over']}, sticks out {s['stick']}, inside {s['inside']}, small {s['small']}")
                    if s["letter"] < 7:
                        problems.append(f"{where}: letters at {s['letter']:.1f} pt")
                    if not s["copy"].startswith("©"):
                        problems.append(f"{where}: {s['copy']}")
                    if s["key"]:
                        continue
                    layouts.add(s["layout"])
                    # (the owner's whole lines on every ready-made sheet in both languages; in landscape, with the list
                    # beside the grid, in a column as wide as the grid leaves it)
                    if s["form"] != ["long"]:
                        problems.append(f"{where}: {s['form']}")
                    if s["layout"] == "side" and "expert" not in q and s["column"] < 3.39:
                        problems.append(f"{where}: the strip's column is {s['column']:.2f} in")
                    if i == 0 and (s["layout"], s["form"], s["words"]) != (prev["layout"], prev["form"], prev["words"]):
                        problems.append(f"{where}: on paper {s['layout']} {s['form']}, in the preview {prev['layout']} {prev['form']}")
                    if "ink=bw" in q and s["inks"] != ["rgb(29, 26, 38)"]:
                        problems.append(f"{where}: {s['inks']}")
                # (a ready-made difficulty never loses a word for the strip, nor says the page is crowded)
                if "large=0" in q and notes:
                    problems.append(f"{lang} {q}: {notes}")
            self.assertEqual(errors, [])
        finally:
            ctx.close()
        self.assertEqual(problems[:20], [])
        self.assertTrue({"below", "side"} <= layouts, layouts)

    def test_the_grid_gets_the_room_the_strip_leaves(self):
        # (landscape: Large print's list and its own strip under it in a column as wide as the grid leaves it — they never
        # fitted the 3.4 in one, and the strip went under the grid, letters 14–17 pt; a list a size or two smaller when
        # that lets a roomier layout give the grid a fifth more — the strip off, a long clue list under a small grid;
        # under the core's floor, the list smaller still — a Spanish clue list the estimate kept a line too long printed
        # 6 pt letters. Each case the sheet before this round's last repair printed, against what it prints now)
        TITLE = "Asamblea de otoño del Área 65: la mesa de La Viña y Grapevin"
        INTRO = ("Find every word and bring your sheet to the Grapevine table when you are done.\n"
                 "Ask us about a subscription while you are there, or write your story tonight.")
        cases = [  # (lang, the link's settings, layout, the grid's letters at least, pt)
            ("en", {"code": "K7Q2", "level": "medium", "large": 1}, "side", 20),           # 17.2 pt under the grid
            ("es", {"code": "K7Q2", "level": "medium", "large": 1}, "side", 20),
            ("en", {"code": "K7Q2", "level": "medium", "large": 1, "paper": "a4"}, "side", 20),
            ("en", {"code": "4ERF", "level": "expert", "large": 1}, "side", 16),            # 14.1
            ("es", {"code": "K7Q2", "level": "expert", "large": 1}, "side", 16),            # 13.9
            ("en", {"code": "K7Q2", "level": "hard", "large": 1, "paper": "a4"}, "side", 16),  # 14.2
            ("en", {"code": "K7Q2", "level": "expert"}, "side", 12),                         # 11 beside a 10 pt list
            ("en", {"code": "K7Q2", "level": "custom", "rows": 15, "cols": 15, "words": 20, "list": "clues", "info": 0}, "beside", 15),  # 11 below
            ("es", {"code": "K7Q2", "level": "custom", "rows": 10, "cols": 10, "words": 12, "list": "clues", "large": 1, "info": 0}, "beside", 20),  # 16.1
            ("es", {"code": "4ERF", "level": "custom", "rows": 15, "cols": 15, "words": 30, "list": "clues", "large": 1}, "side", 9),  # 7.9
            ("es", {"code": "4ERF", "level": "custom", "rows": 15, "cols": 15, "words": 30, "list": "clues", "large": 1, "paper": "a4",
                    "title": TITLE, "intro": INTRO}, "side", 9),                                                              # 6.4
        ]
        problems = []
        ctx = new_context(1280, 900)
        errors: list[str] = []
        # (two cases have the strip off: the pages where a visitor may turn it off)
        with serving(optional_games(self)):
            self.room_cases(ctx, errors, cases, problems)
        self.assertEqual(problems, [])

    def room_cases(self, ctx, errors, cases, problems):
        try:
            page = open_ws(ctx, errors=errors)
            for lang, q, layout, least in cases:
                h = "#ws=1&" + "&".join(f"{k}={quote(str(v), safe='')}" for k, v in dict({"lang": lang, "orient": "landscape", "sheets": 1, "key": "none"}, **q).items())
                page.evaluate("(h) => { location.hash = h; }", h)
                frames(page)
                page.wait_for_function("(c) => document.querySelector('.wds-stage .wds-sheet').lang === c", arg=lang)
                frames(page)
                prev = page.evaluate("document.querySelector('.wds-stage .wds-sheet').dataset.layout")
                s = printed(page)[0]
                where = f"{lang} {q}"
                if (s["layout"], prev) != (layout, layout) or s["letter"] < least:
                    problems.append(f"{where}: {s['layout']} (preview {prev}), letters {s['letter']:.1f} pt")
                if s["over"] > 1 or s["stick"] or s["small"] or s["letter"] < 7:
                    problems.append(f"{where}: over {s['over']}, sticks out {s['stick']}, small {s['small']}")
                if q.get("level") != "custom" and s["form"] != ["long"]:
                    problems.append(f"{where}: {s['form']}")
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_a_long_run_is_the_preview(self):
        # (a run's search for the list's size starts at the sheet before's: in Large print on a landscape page, where the
        # grid is as tall as it gets with a 14, 13 or 12 pt list, it never went up again — all twenty printed at 12 pt)
        fit = r"""(a) => { const s = [...a.querySelectorAll('.gm-sheet-info')].find((x) => x.offsetWidth);
          return [a.dataset.layout, a.style.getPropertyValue('--list-pt'), a.querySelector('svg.wds-grid').style.width, s ? s.className + ' ' + s.dataset.form : ''].join(' '); }"""
        ctx = new_context(1440, 1000)
        # (one setup has the strip off: the pages where a visitor may turn it off)
        with serving(optional_games(self)):
            self.long_runs(ctx, fit)

    def long_runs(self, ctx, fit):
        try:
            page = open_ws(ctx)
            for s in ({"lang": "es", "level": "expert", "paper": "a4", "orient": "landscape", "large": True},
                      {"lang": "en", "level": "expert", "paper": "letter", "orient": "landscape", "large": True},
                      {"lang": "es", "level": "custom", "rows": 18, "cols": 18, "words": 32, "list": "clues", "orient": "landscape", "large": True},
                      {"lang": "en", "level": "hard", "paper": "letter", "orient": "portrait"},
                      # (a list a size smaller for a roomier layout; the strip off, beside instead of under; the LAST sizes)
                      {"lang": "en", "level": "expert", "paper": "letter", "orient": "landscape"},
                      {"lang": "en", "level": "custom", "rows": 15, "cols": 15, "words": 20, "list": "clues", "orient": "landscape", "info": False},
                      {"lang": "es", "level": "custom", "rows": 15, "cols": 15, "words": 30, "list": "clues", "orient": "landscape", "large": True,
                       "paper": "a4", "title": "Asamblea de otoño del Área 65: la mesa de La Viña y Grapevin",
                       "intro": "Find every word and bring your sheet to the table.\nAsk us about a subscription while you are there."}):
                with self.subTest(s=s):
                    r = page.evaluate("""async ([s, src]) => { const fit = eval(src), C = Alpine.$data(document.querySelector('[x-data^="wordSearchBuilder"]'));
                      C.apply(Object.assign({ code: 'GV65', sheets: 20, key: 'none', info: true }, s)); C.idx = 0;
                      const box = document.querySelector('#wds-print');
                      C.prepareAll(); box.classList.add('is-measuring');
                      const run = [...box.querySelectorAll('.gm-sheet')].map(fit); C.cleanup();
                      const prev = [];
                      for (let i = 0; i < 20; i++) { C.idx = i; C.draw(); prev.push(fit(document.querySelector('.wds-stage .wds-sheet'))); }
                      return { run, prev }; }""", [s, fit])
                    self.assertEqual(len(r["run"]), 20)
                    self.assertEqual(r["run"], r["prev"])
        finally:
            ctx.close()

    def test_the_switch_the_link_and_the_memory(self):
        # (where a visitor may turn it off: the pages built with games.contactOptional true — tests/browser/test_r44_games.py
        # has the switch greyed out, and every way to turn it off ignored, on the site's own pages)
        with serving(optional_games(self)):
            self.switch_link_memory()

    def switch_link_memory(self):
        ctx = new_context(1280, 900)
        try:
            page = open_ws(ctx)
            strips = "document.querySelectorAll('.wds-stage .gm-sheet-info').length"
            self.assertEqual(page.evaluate(strips), 1)
            before = page.evaluate("document.querySelector('.wds-stage svg.wds-grid').getBoundingClientRect().height")
            page.locator(".gm-info-switch").uncheck()
            frames(page)
            self.assertEqual(page.evaluate(strips), 0)
            self.assertGreaterEqual(page.evaluate("document.querySelector('.wds-stage svg.wds-grid').getBoundingClientRect().height"), before)
            self.assertEqual([s["strips"] for s in printed(page)][:2], [0, 0])
            page.locator(".wds-copy-btn").click()
            page.wait_for_function("() => location.hash.includes('info=0')")
            page.wait_for_timeout(400)
            page.reload(wait_until="load")
            page.wait_for_selector(".wds-stage .wds-sheet")
            self.assertFalse(page.locator(".gm-info-switch").is_checked())
            page.evaluate("() => { history.replaceState(null, '', location.pathname); }")
            page.reload(wait_until="load")
            page.wait_for_selector(".wds-stage .wds-sheet")
            self.assertFalse(page.locator(".gm-info-switch").is_checked(), "kept in this browser")
            # an old link's "Find more at …" switch means nothing now
            page.evaluate("() => { location.hash = '#ws=1&code=K7Q2&link=0'; }")
            frames(page)
            self.assertTrue(page.locator(".gm-info-switch").is_checked())
            self.assertNotIn("aalavina.org", page.locator(".wds-stage .wds-sheet").inner_text())
        finally:
            ctx.close()

    def test_the_samples_strip_fits(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, java_script_enabled=False, service_workers="block")
                try:
                    page = ctx.new_page()
                    answered(page.goto(url(pre(lang) + "games/word-search/"), wait_until="load", timeout=60_000), "word-search")
                    page.emulate_media(media="print")
                    strip = page.locator(".gm-sample .gm-sheet-info")
                    box = strip.bounding_box()
                    self.assertAlmostEqual(box["width"] / 96, 7.7, delta=0.02)
                    self.assertAlmostEqual(box["height"] / 96, 0.86, delta=0.02)
                    for p in page.locator(".gm-sample .gm-sheet-info p, .gm-sample .gm-sheet-info figure, .gm-sample .gm-sheet-info figcaption").all():
                        b = p.bounding_box()
                        self.assertLessEqual(b["y"] + b["height"], box["y"] + box["height"] + 0.6)
                        self.assertGreaterEqual(b["y"], box["y"] - 0.6)
                    foot = page.locator(".gm-sample .gm-sheet-foot").bounding_box()
                    self.assertLessEqual(box["y"] + box["height"], foot["y"])
                    grid, lst = page.locator(".gm-sample svg.wds-grid").bounding_box(), page.locator(".gm-sample .wds-list").bounding_box()
                    self.assertLessEqual(lst["y"] + lst["height"], box["y"] + 1)
                    self.assertGreater(grid["height"], 4 * 96)
                finally:
                    ctx.close()


# ---------------------------------------------------------------------------------------------------- the paper
class Paper(unittest.TestCase):
    maxDiff = None

    def test_the_same_styles_on_a_phone(self):
        # (main.css hyphenates on a phone's screen at larger text — a page of paper is wider: the sheets were measured with
        # hyphens and printed without. The test browser has no hyphenation words of its own: the style is what is held)
        styles = r"""() => { const out = new Set(); for (const e of document.querySelectorAll('.gm-sheet, .gm-sheet *')) {
          const cs = getComputedStyle(e); for (const p of ['hyphens', 'wordBreak', 'lineBreak']) out.add(p + ' ' + cs[p]); } return [...out].sort(); }"""
        for slug in ("word-search", "crossword", "missing-titles", "prize-wheel"):
            for prefs in ({"text": 150}, {"text": 130, "spacing": "relaxed"}):
                with self.subTest(game=slug, prefs=prefs):
                    ctx = new_context(390, 844, lang="es", prefs=prefs)
                    try:
                        page = open_page(ctx, f"es/games/{slug}/")
                        page.wait_for_selector(".gm-stage .gm-sheet, .gm-sheet", state="attached", timeout=15_000)
                        page.wait_for_timeout(500)
                        page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
                        phone = page.evaluate(styles)
                        self.assertEqual([k for k in phone if k.startswith("hyphens")], ["hyphens manual"])
                        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('main .gm-help')).hyphens"), "auto", "the page's own words")
                        page.set_viewport_size({"width": 1280, "height": 900})
                        frames(page)
                        self.assertEqual(page.evaluate(styles), phone, "on a wide screen, and on paper, the same")
                    finally:
                        ctx.close()

    def test_a_page_a_sheet_and_no_blank_one(self):
        # (A4 is 210 mm on its short side, the sheets 8.27 in = 210.06 mm: Firefox printed a blank page after each landscape
        # one; and with a notice at the bottom of the screen — the body keeps room under it — every browser printed one
        # more at the end)
        short = {"letter": 8.5, "a4": 210 / 25.4}
        where = r"""(root) => [...document.querySelectorAll(root + ' > .gm-sheet')].map((a) => { const b = a.getBoundingClientRect();
          return { h: b.height, at: ['.gm-sheet-body', '.gm-sheet-foot', '.gm-sheet-info', 'svg.wds-grid'].map((q) => [...a.querySelectorAll(q)].filter((e) => e.getClientRects().length)
            .map((e) => { const r = e.getBoundingClientRect(); return [r.left - b.left, r.top - b.top, r.width, r.height].map((n) => Math.round(n)); })) }; })"""
        ctx = new_context(1280, 900)
        try:
            page = open_ws(ctx)
            page.evaluate("() => document.documentElement.classList.add('pwa-toast-on')")
            frames(page)
            self.assertGreater(page.evaluate("parseFloat(getComputedStyle(document.body).paddingBottom)"), 40, "the room under a notice, on the screen")
            for paper in ("letter", "a4"):
                for orient in ("portrait", "landscape"):
                    with self.subTest(paper=paper, orient=orient):
                        page.evaluate("(h) => { location.hash = h; }", f"#ws=1&code=K7Q2&lang=es&level=hard&sheets=3&key=end&paper={paper}&orient={orient}")
                        frames(page)
                        page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
                        page.evaluate("() => document.querySelector('#wds-print').classList.add('is-measuring')")
                        screen = page.evaluate(where, "#wds-print")
                        page.evaluate("() => document.querySelector('#wds-print').classList.remove('is-measuring')")
                        page.emulate_media(media="print")
                        frames(page)
                        paper_ = page.evaluate(where, "#wds-print")
                        self.assertEqual(page.evaluate("getComputedStyle(document.body).paddingBottom"), "0px")
                        page.emulate_media(media="null")
                        page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
                        # (3 puzzles and a page of their keys — while the owner requires the strip on every page (round
                        # 44) a Letter landscape page keeps its 4 keys under the strip's compact form; on A4 landscape
                        # paper, two pages of keys, 2 a page, to keep their letters at 7 pt)
                        pages = page.evaluate(PAGES_OF)
                        self.assertEqual(pages, 5 if (orient, paper) == ("landscape", "a4") and page.evaluate("GVGamesUI.infoAlways()") else 4)
                        self.assertEqual(len(paper_), pages)
                        long = 11 if paper == "letter" else 297 / 25.4
                        want = 96 * (short[paper] if orient == "landscape" else long)
                        for s in paper_:
                            self.assertTrue(want - 1.6 < s["h"] < want - 0.3, f"{s['h']} of {want:.2f}")
                        self.assertEqual([s["at"] for s in paper_], [s["at"] for s in screen], "all inside where it was measured")
                        self.assertEqual(len(pdf_pages(page.pdf(prefer_css_page_size=True))), pages)
        finally:
            ctx.close()


# ---------------------------------------------------------------------------------------------------- the instructions
LONG = ("Find every word in the list: look across, down and corner to corner. Circle each word and cross it off. When you have found "
        "them all, show your sheet to the GVR or RLV who gave it to you and ask what they like to read. Then pass the pencil to the "
        "person next to you, and tell them one thing that Grapevine or La Viña has done for you this year, if you like.")
HOW = r"""() => { const e = document.querySelector('.wds-stage .wds-how'), cs = getComputedStyle(e);
  return { text: e.textContent, pt: Math.round(parseFloat(cs.fontSize) * 75) / 100, lines: Math.round(e.clientHeight / parseFloat(cs.lineHeight)),
           fits: e.scrollWidth <= e.clientWidth + 1, note: document.querySelector('#wds-intro-note').textContent,
           err: document.querySelector('#wds-intro-note').classList.contains('is-err'), box: document.querySelector('#wds-intro').value }; }"""


class Instructions(unittest.TestCase):
    maxDiff = None

    def typed(self, page, text: str) -> dict:
        page.fill("#wds-intro", text)
        page.wait_for_timeout(450)          # (drawn a moment after the last key: word-search.js TYPE_WAIT)
        frames(page)
        return page.evaluate(HOW)

    def test_two_lines_whatever_is_typed(self):
        fits = UI_WORDS["games.ui.intro_fits"]["en"]
        cut = lambda words: UI_WORDS["games.ui.intro_cut"]["en"].replace("{words}", words)  # noqa: E731
        ctx = new_context(1280, 900)
        errors: list[str] = []
        try:
            page = open_ws(ctx, errors=errors)
            first = page.evaluate(HOW)
            self.assertEqual((first["note"], first["pt"], first["lines"]), ("", 10, 1), "the game's own words: nothing to say")
            h = self.typed(page, "Circle each word.")
            self.assertEqual((h["text"], h["pt"], h["lines"], h["note"], h["err"]), ("Circle each word.", 10, 1, fits, False))
            # a typed line break is kept (one; another is a space)
            h = self.typed(page, "Circle each word.\nCross it off\nthe list.")
            self.assertEqual((h["text"], h["lines"], h["note"]), ("Circle each word.\nCross it off the list.", 2, fits))
            self.assertEqual(h["box"], "Circle each word.\nCross it off\nthe list.", "the box as typed")
            # more than the old 160 characters, whole, on two lines
            h = self.typed(page, LONG[:LONG.index(" and ask")] + ".")
            self.assertEqual((h["text"], h["lines"], h["note"], h["pt"]), (LONG[:LONG.index(" and ask")] + ".", 2, fits, 10))
            # a little more: smaller, still whole
            mid = LONG[:LONG.index(" Then")]
            h = self.typed(page, mid)
            self.assertEqual((h["text"], h["lines"], h["note"]), (mid, 2, fits))
            self.assertTrue(8 <= h["pt"] < 10, h["pt"])
            # too much: 8 pt, cut after a whole word, and the note says what is left out
            h = self.typed(page, LONG)
            self.assertEqual((h["pt"], h["lines"], h["fits"], h["err"]), (8, 2, True, True))
            self.assertTrue(h["text"].endswith("…"))
            kept = h["text"][:-1]
            self.assertTrue(LONG.startswith(kept) and LONG[len(kept)] in " ,.", "cut after a whole word")
            self.assertTrue(h["note"].startswith(cut("{X").split("{X")[0]), h["note"])
            left = re.search("“(.*?)…?”", h["note"]).group(1)
            self.assertIn(left, LONG[len(kept):], "the words left out")
            self.assertEqual(h["box"], LONG, "never a word of the box changed")
            # on paper the very same
            for s in [x for x in printed(page) if not x["key"]]:
                self.assertEqual((s["how"], s["howPt"]), (h["text"], h["pt"]))
            # one endless word, emoji, hundreds of lines: two lines all the same
            for wild in ("x" * 500, "🍇" * 300, "a\n" * 300, "https://example.org/" + "long-path/" * 40, "  \n  \n"):
                h = self.typed(page, wild)
                self.assertTrue(h["lines"] <= 2 and h["fits"], (wild[:20], h))
                self.assertEqual(h["box"], wild)
            # 3,000 characters: the box keeps them all, the settings 1,000 (a link stays a link), another setting changed
            many = (LONG + " ") * 8
            self.typed(page, many)
            page.locator(r'input.cm-switch[\:checked="s.name"]').uncheck()
            frames(page)
            self.assertEqual(page.evaluate(HOW)["box"], many, "never changed under the visitor")
            page.locator(".wds-copy-btn").click()
            page.wait_for_function("() => location.hash.includes('intro=')")
            self.assertLess(page.evaluate("location.hash.length"), 4000)
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_the_box_shows_all_of_its_own_words(self):
        # (the game's own words are the box's placeholder, which does not scroll: on a phone its last lines were cut)
        problems = []
        for path, box in (("word-search", "#wds-intro"), ("crossword", "#xw-intro"), ("missing-titles", "#mtl-intro"), ("bingo", "#bgo-rules")):
            for lang, width, prefs in itertools.product(("en", "es"), (320, 390, 1024), (None, {"text": 150})):
                ctx = new_context(width, 900, lang=lang, prefs=prefs)
                try:
                    page = ctx.new_page()
                    answered(page.goto(url(pre(lang) + f"games/{path}/"), wait_until="load", timeout=60_000), path)
                    page.wait_for_function("(s) => { const e = document.querySelector(s); return e && e.offsetParent !== null && e.placeholder; }", arg=box, timeout=20_000)
                    page.evaluate("async () => { await document.fonts.ready; }")
                    frames(page)
                    have, need, wide = page.evaluate("""(s) => { const e = document.querySelector(s), h = e.clientHeight; e.value = e.placeholder;
                      const n = e.scrollHeight; e.value = ''; return [h, n, document.documentElement.scrollWidth - innerWidth]; }""", box)
                    if have < need - 1 or wide > 0:
                        problems.append(f"{path} {lang} {width} {prefs}: {have} px of {need}, sideways {wide}")
                finally:
                    ctx.close()
        self.assertEqual(problems, [])

    def test_the_line_under_the_box_is_said_when_the_typing_rests(self):
        # (with words left out, the line is another at nearly every key: a live line read the whole of it each time)
        for path, box, note in (("word-search", "#wds-intro", "#wds-intro-note"), ("bingo", "#bgo-rules", "#bgo-rules-note")):
            with self.subTest(game=path):
                ctx = new_context(1280, 900)
                try:
                    page = ctx.new_page()
                    answered(page.goto(url(f"games/{path}/"), wait_until="load", timeout=60_000), path)
                    page.wait_for_function("(s) => { const e = document.querySelector(s); return e && e.offsetParent !== null; }", arg=box, timeout=20_000)
                    page.evaluate("""(s) => { window.__said = []; window.__shown = 0;
                      const live = document.querySelector('[data-gv-live]');
                      new MutationObserver(() => { if (live.textContent) window.__said.push(live.textContent); }).observe(live, { childList: true, characterData: true, subtree: true });
                      new MutationObserver(() => window.__shown++).observe(document.querySelector(s), { childList: true, characterData: true, subtree: true }); }""", note)
                    page.fill(box, "Find each word in the list and cross it off when you have found it. " * 4)
                    page.wait_for_function("(s) => document.querySelector(s).textContent", arg=note, timeout=10_000)
                    page.wait_for_function("() => window.__said.length === 1", timeout=10_000)
                    page.evaluate("() => { window.__said = []; window.__shown = 0; }")
                    page.locator(box).focus()
                    page.keyboard.press("Control+End")
                    for ch in "and then show it to a friend, too ":
                        page.keyboard.type(ch)
                        page.wait_for_timeout(230)
                    self.assertEqual(page.evaluate("window.__said"), [], "nothing said while the typing goes on")
                    page.wait_for_timeout(2500)
                    said, shown = page.evaluate("[window.__said, window.__shown]")
                    self.assertGreater(shown, 0, "the line on the screen follows the keys")
                    self.assertLessEqual(len(said), 1, "said once")
                    if said:
                        self.assertEqual(said, [page.evaluate("(s) => document.querySelector(s).textContent", note)])
                finally:
                    ctx.close()

    def test_the_line_under_the_box_waits_for_the_measure(self):
        # (a long text pasted: the line said "it all fits" till the sheet was drawn, then what is left out; and with no
        # sheet at all it said so too)
        fits = UI_WORDS["games.ui.intro_fits"]["en"]
        ctx = new_context(1280, 900)
        try:
            page = open_ws(ctx)
            # (empty, it takes no room)
            self.assertEqual(page.evaluate("() => { const n = document.getElementById('wds-intro-note'), r = n.getBoundingClientRect(), h = document.getElementById('wds-intro-help').getBoundingClientRect(); "
                                           "return [n.textContent, getComputedStyle(n).display, r.height, r.top - h.bottom]; }"), ["", "block", 0, 0])
            page.evaluate("() => { const n = document.getElementById('wds-intro-note'); window.__said = []; "
                          "new MutationObserver(() => window.__said.push(n.textContent)).observe(n, { childList: true, characterData: true, subtree: true }); }")
            self.assertTrue(self.typed(page, "word " * 150)["err"])
            said = page.evaluate("window.__said.splice(0)")
            self.assertEqual([x.split(":")[0] for x in said], [UI_WORDS["games.ui.intro_cut"]["en"].split(":")[0]], "said once, measured")
            # shorter again, then a word more: said once too, and the words of a sentence one by one change nothing
            self.assertEqual(self.typed(page, "Circle each word.")["note"], fits)
            self.assertEqual(page.evaluate("window.__said.splice(0)"), [fits])
            page.locator("#wds-intro").press_sequentially(" Pass it on", delay=30)
            page.wait_for_timeout(450)
            frames(page)
            self.assertEqual(page.evaluate("window.__said.splice(0)"), [])
            self.assertEqual(page.evaluate(HOW)["text"], "Circle each word. Pass it on")
            self.assertEqual(self.typed(page, "")["note"], "")
            # no sheet (every theme off): nothing is said of it
            page.evaluate("() => { const C = Alpine.$data(document.querySelector('[x-data^=\"wordSearchBuilder\"]')); C.set('off', GVWordSearch.THEMES.slice()); }")
            page.fill("#wds-intro", "word " * 150)
            page.wait_for_timeout(450)
            self.assertEqual(page.evaluate("[document.querySelectorAll('.wds-stage .wds-sheet').length, document.getElementById('wds-intro-note').textContent]"), [0, ""])
        finally:
            ctx.close()

    def test_measured_again_with_the_paper_the_language_and_large_print(self):
        ctx = new_context(1280, 900, lang="es")
        try:
            page = open_ws(ctx, "es")
            mid = LONG[:LONG.index(" Then")]
            small = self.typed(page, mid)
            self.assertLess(small["pt"], 10)
            set_ = lambda h: (page.evaluate("(h) => { location.hash = h; }", h), frames(page), page.evaluate(HOW))[2]  # noqa: E731
            enc = page.evaluate("(t) => encodeURIComponent(t)", mid)
            wide = set_(f"#ws=1&code=K7Q2&lang=es&orient=landscape&intro={enc}")
            self.assertEqual((wide["text"], wide["pt"], wide["lines"]), (mid, 10, 2), "a landscape line is longer")
            large = set_(f"#ws=1&code=K7Q2&lang=es&large=1&intro={enc}")
            self.assertEqual((large["lines"], large["pt"]), (2, 11), "Large print never under 11 pt")
            self.assertTrue(large["text"].endswith("…") and large["err"])
            self.assertTrue(large["note"].startswith(UI_WORDS["games.ui.intro_cut"]["es"].split("{")[0]))
            # the game's own words in Large print: two lines too, whole
            own = set_("#ws=1&code=K7Q2&lang=es&large=1&level=expert")
            self.assertEqual((own["lines"], own["note"]), (2, ""))
            self.assertFalse(own["text"].endswith("…"), own["text"])
            en = set_("#ws=1&code=K7Q2&lang=en&large=1&level=hard")
            self.assertTrue(en["lines"] <= 2 and not en["text"].endswith("…"))
        finally:
            ctx.close()


# ---------------------------------------------------------------------------------------------------- the year
class Year(unittest.TestCase):
    def test_the_current_year_by_central_time(self):
        ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, service_workers="block", timezone_id="Asia/Tokyo")
        try:
            page = ctx.new_page()
            page.clock.set_fixed_time("2027-01-01T05:30:00Z")        # 11:30 PM on December 31, 2026 in Texas (2027 already in Tokyo)
            answered(page.goto(url("games/word-search/#ws=1&code=K7Q2&sheets=1&key=none"), wait_until="load", timeout=60_000), "word-search")
            page.wait_for_selector(".wds-stage .wds-sheet")
            frames(page)
            site = page.evaluate("JSON.parse(document.getElementById('gm-info').textContent).site")
            self.assertEqual(page.locator(".wds-stage .gm-sheet-copy").text_content(), f"©{NB}2026 {site}")
            page.clock.set_fixed_time("2027-01-01T06:30:00Z")        # half past midnight in Texas: the same tab, printed
            self.assertEqual([s["copy"] for s in printed(page)], [f"©{NB}2027 {site}"])
            self.assertEqual(page.evaluate("GVGamesUI.copyright()"), f"©{NB}2027 {site}")
            # the other printed games' small print too (their own tests hold the rest)
            for slug, root in (("crossword", "#xw-print"), ("prize-wheel", "#whl-print")):
                answered(page.goto(url(f"games/{slug}/"), wait_until="load", timeout=60_000), slug)
                page.wait_for_timeout(600)
                page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
                self.assertEqual(set(page.locator(root + " .gm-sheet-copy").all_text_contents()), {f"©{NB}2027 {site}"}, slug)
                page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
