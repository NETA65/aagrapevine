"""Round 40 · the Word Search (/games/word-search/ and /es/games/word-search/ — Committee › Games) in a real browser
(tests/browser/__init__.py says how to run these; the site server, the browser and the helpers are
test_site_in_browser.py's; tests/test_r40_word_search.py has the built pages' static checks and the core's own, in
Node). The page: src/pages/games-word-search.njk; the builder: src/assets/js/word-search.js (Alpine wordSearchBuilder);
the puzzles' logic: src/assets/js/word-search-core.js (window.GVWordSearch); the words: content/games/word-search.csv.

  * Builder      — both pages: the builder starts and draws puzzle 1 of 10 (a 13 × 13 grid, its list, a game code),
                   the theme chips have their counts, the next puzzle is another grid; a setting changes the preview
                   (Easy: a 10 × 10 grid and the line under the difficulty; a theme off: fewer words to choose from;
                   Large print; Custom opens its panel); "Show the answers" outlines every listed word; your own words
                   go on the sheet, and one too long for the grid is named; the settings come back after a reload — and
                   no script error or console error comes up.
  * CodeAndLink  — a game code typed reproduces the sheets (another code gives others, the first code the first
                   sheets again); "Copy a link to these settings" puts the settings in the address, and that link opens
                   the very same sheets in a fresh browser profile — on the other language's page too.
  * Printing     — "Print or save as PDF" (the print window stubbed): the sheets and the answer-key pages in
                   #wds-print, the browser's own PDF with exactly that many pages at the paper's size (Letter portrait,
                   3 puzzles + 1 page of keys; A4 landscape Expert, 2 puzzles + 2 keys one a page), nothing sticking
                   out of a sheet, no text under 7 pt (the words, the list, the small print — and the grid's letters,
                   measured as drawn); the browser's own Print (beforeprint) makes the same sheets, afterprint takes
                   them away. A page too full — 40 of your words with 60-character clues on a 25 × 25 landscape grid,
                   and in Large print —: its last words left out (said under the preview), the rest at 7 pt or more.
  * Phone        — a 320-pixel phone at 150 % text (and relaxed spacing, and at 100 % text), both languages, the Custom
                   panel open: nothing scrolls sideways, no control reaches past its card or the panel.
  * Notes        — the notes above the sheet are a live region (role="status") before it; the run's other sheets with
                   fewer words are named (as the core makes them); a stepper's − at its limit keeps the focus
                   (aria-disabled); "one direction: →"; your words counted after the inside check; no words at all
                   (Only my words with none, every theme off): a role="status" panel, no sheet, nothing to print.
  * NoScript     — JavaScript off: the build's sample sheet shows (13 × 13, its list), and the page prints as that one
                   sheet on one page.

The whole module takes well under a minute and a half on a Windows PC (one browser, one site server:
test_site_in_browser.py's).
"""
from __future__ import annotations

import json
import re
import time
import unittest
from pathlib import Path

from browser.test_site_in_browser import (S, SIDEWAYS, answered, new_context, setUpModule,  # noqa: F401
                                          tearDownModule, url)

ROOT = Path(__file__).resolve().parents[2]
WORDS = {k: v for f in ("games.json", "word-search.json") for k, v in
         json.loads((ROOT / "src" / "_i18n" / f).read_text(encoding="utf-8")).items()}
LOCAL = re.compile(r"^https?://127\.0\.0\.1[:/]")
STAGE = ".wds-stage .wds-sheet"
MIN_PX = 7 * 96 / 72          # 7 pt in CSS pixels


def w(key: str, lang: str) -> str:
    return WORDS[key][lang]


def path_of(lang: str) -> str:
    return ("es/" if lang == "es" else "") + "games/word-search/"


def watch(page, errors: list, where: str) -> None:
    """Script errors and console errors of this page go into `errors` (not a request to another site)."""
    page.on("pageerror", lambda e: errors.append(f"{where}: {str(e).splitlines()[0][:200]}"))

    def console(msg):
        if msg.type != "error":
            return
        loc = (msg.location or {}).get("url") or ""
        if msg.text.startswith("Failed to load resource") and loc and not LOCAL.match(loc):
            return
        errors.append(f"{where}: console: {msg.text.splitlines()[0][:200]}")
    page.on("console", console)


def settle(page) -> None:
    """Two frames: the builder draws its preview on the next animation frame after a change."""
    page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")


def open_ws(ctx, lang: str = "en", hash_: str = "", errors: list | None = None):
    page = ctx.new_page()
    if errors is not None:
        watch(page, errors, "/" + path_of(lang) + hash_)
    answered(page.goto(url(path_of(lang) + hash_), wait_until="load", timeout=60_000), path_of(lang))
    page.evaluate("async () => { if (document.fonts && document.fonts.ready) await document.fonts.ready; }")
    page.wait_for_selector(STAGE, timeout=15_000)
    settle(page)
    return page


def sheet(page, root: str = ".wds-stage") -> dict:
    """The sheet drawn in root: its grid (rows of letters), its list, its layout and size."""
    return page.evaluate("""(root) => { const a = document.querySelector(root + ' .wds-sheet');
      const svg = a.querySelector('svg.wds-grid'), vb = svg.getAttribute('viewBox').split(' ').map(Number);
      const t = [...svg.querySelectorAll('.wds-letters text')].map((x) => x.textContent), rows = [];
      for (let r = 0; r < vb[3]; r++) rows.push(t.slice(r * vb[2], (r + 1) * vb[2]).join(''));
      return { grid: rows, cols: vb[2], rows: vb[3], list: [...a.querySelectorAll('.wds-words li')].map((l) => l.textContent),
               caps: a.querySelectorAll('.wds-cap').length, lang: a.lang, large: a.dataset.large, title: a.querySelector('.gm-sheet-title').textContent,
               meta: a.querySelector('.gm-sheet-meta').textContent }; }""", root)


def chip(page, group: str, text: str) -> None:
    page.locator(f'[aria-labelledby="{group}"] button').filter(has_text=text).first.click()
    settle(page)


# the sheets as printed: each one's size against its content, every text's size (px) outside the grid, and the grid's
# letters as drawn (pt)
PRINTED = """() => [...document.querySelectorAll('#wds-print > .gm-sheet')].map((a) => {
  const small = [];
  for (const el of a.querySelectorAll('*')) {
    if (el.closest('svg')) continue;
    const own = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    if (own && parseFloat(getComputedStyle(el).fontSize) < %MIN%) small.push(el.className + ' ' + getComputedStyle(el).fontSize);
  }
  const grids = [...a.querySelectorAll('svg.wds-grid')].map((g) => {
    const vb = g.getAttribute('viewBox').split(' ').map(Number), r = g.getBoundingClientRect();
    const k = Math.min(r.width / vb[2], r.height / vb[3]);
    return k * +g.querySelector('.wds-letters').getAttribute('font-size') * 0.75;
  });
  const body = a.querySelector('.gm-sheet-body');
  return { keys: a.classList.contains('wds-keys'), over: Math.max(a.scrollHeight - a.clientHeight, a.scrollWidth - a.clientWidth,
           body ? body.scrollHeight - body.clientHeight : 0), small, letterPt: Math.min(...grids), grids: grids.length,
           meta: a.querySelector('.gm-sheet-meta').textContent };
})""".replace("%MIN%", str(MIN_PX - 0.01))


def pdf_pages(pdf: bytes) -> list[tuple[float, float]]:
    """The PDF's pages, each its size in points (as tests/browser/test_r34_bingo.py reads them)."""
    n = len(re.findall(rb"/Type\s*/Page(?![A-Za-z])", pdf))
    boxes = []
    for m in re.finditer(rb"/MediaBox\s*\[\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\]", pdf):
        x0, y0, x1, y1 = (float(v) for v in m.groups())
        boxes.append((x1 - x0, y1 - y0))
    if len(boxes) != n:
        boxes = [boxes[0] if boxes else (0.0, 0.0)] * n
    return boxes


def print_sheets(page) -> dict:
    """"Print or save as PDF" with the print window stubbed: the sheets as printed (PRINTED), the seconds it took, the
    browser's own PDF of them; then the print is over (afterprint)."""
    page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed++; }; }")
    start = time.monotonic()
    page.click(".wds-print-btn")
    page.wait_for_function("() => window.__printed > 0", timeout=30_000)
    took = time.monotonic() - start
    page.emulate_media(media="print")
    try:
        got = {"sheets": page.evaluate(PRINTED), "took": took, "data": page.evaluate("document.documentElement.dataset.print")}
        got["pdf"] = pdf_pages(page.pdf(prefer_css_page_size=True))
    finally:
        page.emulate_media(media="screen")
        page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
    return got


# ================================================================================================== Builder
class Builder(unittest.TestCase):
    def test_the_builder_draws_and_follows_its_settings(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = new_context(1440, 900, lang=lang)
                errors: list[str] = []
                try:
                    page = open_ws(ctx, lang, errors=errors)
                    self.assertFalse(page.locator(".gm-alert").first.is_visible(), "the builder started")
                    s1 = sheet(page)
                    self.assertEqual((s1["rows"], s1["cols"], len(s1["list"]), s1["lang"]), (13, 13, 12, lang))
                    self.assertEqual(s1["title"], w("wordsearch.sheet.title", lang))
                    self.assertEqual(page.locator(".gm-pager-n").inner_text(), w("games.ui.sheet_n", lang).replace("{n}", "1").replace("{total}", "10"))
                    code = page.input_value("#wds-code")
                    self.assertRegex(code, r"^[A-HJKMNP-Z2-9]{4}$")
                    self.assertIn(code, s1["meta"])
                    counts = page.eval_on_selector_all(".wds-chip-theme .gm-chip-n", "(n) => n.map((x) => +x.textContent)")
                    self.assertEqual(len(counts), 11)
                    self.assertTrue(all(c > 0 for c in counts), counts)
                    # the next puzzle: another grid
                    page.locator(".gm-pager .gm-pg").nth(1).click()
                    settle(page)
                    self.assertNotEqual(sheet(page)["grid"], s1["grid"])
                    # Easy: 10 × 10, the line under the difficulty says so
                    page.locator('[aria-labelledby="wds-level-l"] button').nth(0).click()
                    settle(page)
                    easy = sheet(page)
                    self.assertEqual((easy["rows"], easy["cols"], len(easy["list"])), (10, 10, 8))
                    self.assertTrue(page.locator("#wds-level-line").inner_text().startswith("10 × 10 · 8 "))
                    # "Show the answers": every listed word outlined
                    page.click(".wds-key-btn")
                    settle(page)
                    self.assertEqual(sheet(page)["caps"], 8)
                    self.assertEqual(page.get_attribute(".wds-key-btn", "aria-pressed"), "true")
                    page.click(".wds-key-btn")
                    # a theme off: fewer words to choose from
                    before = page.locator(".gm-count").inner_text()
                    page.locator(".wds-chip-theme").first.click()
                    settle(page)
                    self.assertEqual(page.locator(".wds-chip-theme").first.get_attribute("aria-pressed"), "false")
                    self.assertNotEqual(page.locator(".gm-count").inner_text(), before)
                    page.locator(".wds-chip-theme").first.click()
                    # Custom opens its panel, starting from Easy's grid; Large print on the sheet
                    page.locator('[aria-labelledby="wds-level-l"] button').nth(4).click()
                    settle(page)
                    self.assertTrue(page.locator("#wds-custom").is_visible())
                    self.assertEqual(page.input_value("#wds-rows"), "10")
                    page.locator('label:has(input[aria-describedby="wds-large-help"])').click()
                    settle(page)
                    self.assertEqual(sheet(page)["large"], "1")
                    # your own words: on the sheet; one too long for the grid named under the box
                    page.fill("#wds-mine", "Sponsor | Helps with the Steps\nSupercalifragilistic")
                    page.wait_for_timeout(400)
                    settle(page)
                    notes = page.locator("#wds-mine-notes").inner_text()
                    self.assertIn("Supercalifragilistic", notes)
                    self.assertIn("Sponsor", sheet(page)["list"])
                    # the settings come back after a reload
                    page.wait_for_timeout(400)
                    page.reload(wait_until="load")
                    page.wait_for_selector(STAGE, timeout=15_000)
                    settle(page)
                    self.assertEqual(page.get_attribute('[aria-labelledby="wds-level-l"] button:nth-child(5)', "aria-pressed"), "true")
                    self.assertEqual(page.input_value("#wds-code"), code)
                    self.assertIn("Supercalifragilistic", page.input_value("#wds-mine"))
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()


    def test_dark_theme_and_storage_blocked(self):
        """In the dark theme the sheet is still white paper with dark ink; with localStorage throwing (a private window,
        storage blocked) the builder works all the same."""
        errors: list[str] = []
        ctx = new_context(1280, 900, lang="es", theme="dark")
        try:
            page = open_ws(ctx, "es", errors=errors)
            colors = page.evaluate("""() => { const a = document.querySelector('.wds-stage .wds-sheet');
              return [getComputedStyle(a).backgroundColor, getComputedStyle(a.querySelector('.wds-letters')).fill,
                      document.documentElement.dataset.theme]; }""")
            self.assertEqual(colors[0], "rgb(255, 255, 255)")
            self.assertEqual(colors[2], "dark")
            self.assertTrue(all(int(c) < 80 for c in re.findall(r"\d+", colors[1])[:3]), colors[1])
        finally:
            ctx.close()
        ctx = new_context(1280, 900, lang="en")
        ctx.add_init_script("(() => { const no = () => { throw new Error('blocked'); };"
                            " try { Object.defineProperty(window, 'localStorage', { get: no }); } catch (e) {} })();")
        try:
            page = open_ws(ctx, "en", errors=errors)
            page.locator('[aria-labelledby="wds-level-l"] button').nth(3).click()
            settle(page)
            self.assertEqual(sheet(page)["rows"], 20)
            self.assertEqual(errors, [])
        finally:
            ctx.close()


# ================================================================================================== CodeAndLink
class CodeAndLink(unittest.TestCase):
    def test_a_code_and_a_link_reproduce_the_sheets(self):
        ctx = new_context(1280, 900, lang="en")
        errors: list[str] = []
        try:
            page = open_ws(ctx, "en", errors=errors)
            page.fill("#wds-code", "k7q2")
            page.press("#wds-code", "Enter")
            settle(page)
            a1 = sheet(page)
            self.assertIn("K7Q2", a1["meta"])
            page.click("button:has-text('" + w("games.ui.new_code", "en") + "')")
            settle(page)
            self.assertNotEqual(sheet(page)["grid"], a1["grid"], "another code: another puzzle")
            page.fill("#wds-code", "K7Q2")
            page.press("#wds-code", "Enter")
            settle(page)
            self.assertEqual(sheet(page)["grid"], a1["grid"], "the first code again: the first puzzle again")
            # a few settings, then the link
            chip(page, "wds-lang-l", "Español")
            page.locator('[aria-labelledby="wds-level-l"] button').nth(2).click()
            settle(page)
            page.locator(".gm-pager .gm-pg").nth(1).click()
            settle(page)
            want2 = sheet(page)
            page.locator(".gm-pager .gm-pg").nth(0).click()
            settle(page)
            want1 = sheet(page)
            page.click(".wds-copy-btn")
            page.wait_for_function("() => location.hash.indexOf('ws=1') >= 0", timeout=5_000)
            link = page.evaluate("location.hash")
            self.assertIn("code=K7Q2", link)
            self.assertIn("lang=es", link)
            self.assertIn("level=hard", link)
            self.assertEqual(errors, [])
        finally:
            ctx.close()
        for lang in ("en", "es"):
            with self.subTest(fresh_profile=lang):
                ctx = new_context(1280, 900, lang=lang)
                try:
                    page = open_ws(ctx, lang, link, errors=errors)
                    got1 = sheet(page)
                    self.assertEqual((got1["grid"], got1["list"], got1["lang"]), (want1["grid"], want1["list"], "es"))
                    page.locator(".gm-pager .gm-pg").nth(1).click()
                    settle(page)
                    self.assertEqual(sheet(page)["grid"], want2["grid"])
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()


# ================================================================================================== Printing
class Printing(unittest.TestCase):
    def check(self, got: dict, puzzles: int, keys: int, page_pt: tuple[float, float], where: str, lang: str) -> None:
        sheets = got["sheets"]
        self.assertEqual(got["data"], "word-search", where)
        self.assertEqual(([s["keys"] for s in sheets].count(False), [s["keys"] for s in sheets].count(True)), (puzzles, keys), where)
        self.assertEqual(len(got["pdf"]), puzzles + keys, f"{where}: the PDF's pages")
        for wpt, hpt in got["pdf"]:
            self.assertAlmostEqual(wpt, page_pt[0], delta=2, msg=where)
            self.assertAlmostEqual(hpt, page_pt[1], delta=2, msg=where)
        for i, s in enumerate(sheets):
            with self.subTest(where=where, sheet=i):
                self.assertLessEqual(s["over"], 1, "nothing sticks out of the sheet")
                self.assertEqual(s["small"], [], "no text under 7 pt")
                self.assertGreaterEqual(s["letterPt"], 7, "the grid's letters at 7 pt or more")
        self.assertEqual([s["meta"].split(" · ")[0] for s in sheets if not s["keys"]][:2],
                         [w("games.sheet.puzzle_of", lang).split(" · ")[0].replace("{n}", str(n)).replace("{total}", str(puzzles))
                          for n in range(1, min(puzzles, 2) + 1)])

    def test_the_sheets_and_the_keys_on_paper(self):
        cases = (("en", "#ws=1&code=K7Q2&lang=en&level=medium&sheets=3", 3, 1, (612, 792)),
                 ("es", "#ws=1&code=K7Q2&lang=es&level=expert&sheets=2&key=page&paper=a4&orient=landscape", 2, 2, (842, 595)))
        for lang, hash_, puzzles, keys, size in cases:
            with self.subTest(lang=lang):
                ctx = new_context(1280, 900, lang=lang)
                errors: list[str] = []
                try:
                    page = open_ws(ctx, lang, hash_, errors=errors)
                    got = print_sheets(page)
                    self.check(got, puzzles, keys, size, hash_, "es" if "lang=es" in hash_ else "en")
                    self.assertLess(got["took"], 15)
                    self.assertEqual(page.evaluate("document.querySelectorAll('#wds-print > *').length"), 0, "afterprint empties it")
                    self.assertIsNone(page.evaluate("document.documentElement.getAttribute('data-print')"))
                    if lang == "en":
                        # the browser's own Print: the same sheets, at once
                        page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
                        self.assertEqual(page.evaluate("document.documentElement.dataset.print"), "word-search")
                        self.assertEqual(page.evaluate("document.querySelectorAll('#wds-print > .gm-sheet').length"), puzzles + keys)
                        self.assertIn("size: letter portrait", page.evaluate("document.getElementById('gm-page').textContent"))
                        page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
                        self.assertEqual(page.evaluate("document.querySelectorAll('#wds-print > *').length"), 0)
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()


    def test_a_full_page_leaves_words_out_and_keeps_its_floor(self):
        """40 of your own words with 60-character clues on a 25 × 25 grid, Landscape (and in Large print): the sheet
        leaves its last words out (the core's ROOM) and says so under the preview, and on paper every sheet keeps its
        grid's letters at 7 pt or more, with nothing sticking out."""
        clue = "A clue that is just about as long as a clue can be here ok."
        mine = "%0A".join(f"word{chr(97 + i % 26)}{chr(97 + i // 26)}x%20%7C%20" + clue.replace(" ", "%20") for i in range(40))
        base = "#ws=1&code=K7Q2&lang=en&level=custom&rows=25&cols=25&words=40&list=clues&only=1&orient=landscape&mine=" + mine
        for hash_, puzzles in ((base + "&sheets=2", 2), (base + "&sheets=1&large=1", 1)):
            with self.subTest(large="large=1" in hash_):
                ctx = new_context(1280, 900, lang="en")
                errors: list[str] = []
                try:
                    page = open_ws(ctx, "en", hash_, errors=errors)
                    notes = page.locator(".wds-notes").inner_text()
                    self.assertIn("left out on this sheet", notes)
                    self.assertLess(len(sheet(page)["list"]), 40)
                    got = print_sheets(page)
                    self.check(got, puzzles, 1, (792, 612), "a full page", "en")
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()


# ================================================================================================== Phone
# every control of the settings that reaches past its card or the Custom panel (a button half outside its border)
OUT_OF_BOX = """() => {
  const out = [];
  for (const box of document.querySelectorAll('.gm-settings .card, .wds-custom')) {
    const b = box.getBoundingClientRect();
    if (!b.width) continue;
    for (const el of box.querySelectorAll('button, input, select, textarea, .chip')) {
      const r = el.getBoundingClientRect();
      if (r.width && (r.right > b.right + 0.5 || r.left < b.left - 0.5))
        out.push((el.textContent || el.id || el.tagName).trim().slice(0, 30) + ' → ' + Math.round(r.right) + ' / ' + Math.round(b.right));
    }
  }
  // (a stepper's − box + on one row, inside its column)
  for (const st of document.querySelectorAll('.wds-app .gm-stepper')) {
    const b = st.getBoundingClientRect(), kids = [...st.children].map((k) => k.getBoundingClientRect());
    if (b.width && kids.some((k) => k.right > b.right + 0.5 || Math.abs(k.top - kids[0].top) > 2))
      out.push('stepper ' + kids.map((k) => Math.round(k.right)).join(',') + ' / ' + Math.round(b.right));
  }
  return out;
}"""


class Phone(unittest.TestCase):
    def test_a_320_pixel_phone_at_150_percent_text(self):
        """320 px wide at 150 % text (and relaxed spacing) — and at 100 % text, where a long label does not wrap by
        itself ("Las letras de las palabras (más difícil)") —, the Custom panel open: nothing scrolls sideways, and no
        control reaches past its card or the panel (the "How many words" stepper, the segmented buttons)."""
        problems = []
        for lang in ("en", "es"):
            for prefs in ({"text": 150}, {"text": 150, "spacing": "relaxed"}, None):
                ctx = new_context(320, 800, lang=lang, prefs=prefs)
                try:
                    page = open_ws(ctx, lang, "#ws=1&code=K7Q2&level=custom")
                    page.wait_for_timeout(200)
                    s = page.evaluate(SIDEWAYS)
                    if s["moved"] > 0 or s["scrollWidth"] > s["width"]:
                        problems.append(f"/{path_of(lang)} 320px {prefs}: scrolls {s['moved']}px sideways: {s['wide']}")
                    out = page.evaluate(OUT_OF_BOX)
                    if out:
                        problems.append(f"/{path_of(lang)} 320px {prefs}: past its card: {out[:4]}")
                finally:
                    ctx.close()
        self.assertEqual(problems, [])


# ================================================================================================== Notes
def component(page, js: str):
    """A value from the page's builder (Alpine's data of .wds-app as `b`, GVWordSearch as `W`, the words as `items`)."""
    return page.evaluate("() => { const b = Alpine.$data(document.querySelector('.wds-app')), W = window.GVWordSearch;"
                         " const items = JSON.parse(document.getElementById('wds-data').textContent).items; return (" + js + "); }")


class Notes(unittest.TestCase):
    def test_notes_the_run_steppers_and_no_words(self):
        """The notes above the sheet are a live region (role="status") placed before the sheet; after a change the
        builder makes the run's other sheets and names the ones with fewer words (as the core makes them); a stepper's
        − at its limit keeps the focus (aria-disabled, not disabled); one direction is "one direction: →"; your words
        are counted after the inside check. With no words at all (Only my words, none typed; every theme off): no sheet,
        a role="status" panel, Print disabled, and the browser's own Print makes no sheets."""
        mine = "%0A".join(["Sponsors", "Literature", "Meetings", "Service", "Grapevine", "Workshops", "Assembly", "Fellowship",
                           "Gratitude", "Serenity"])
        errors: list[str] = []
        ctx = new_context(1280, 900, lang="en")
        try:
            page = open_ws(ctx, "en", "#ws=1&code=K7Q2&lang=en&level=custom&rows=6&cols=9&words=4&dirs=E&only=1&sheets=6&mine=" + mine,
                           errors=errors)
            order = page.evaluate("""() => { const n = document.querySelector('.wds-notes'), st = document.querySelector('.wds-stage');
              return [n.getAttribute('role'), !!(n.compareDocumentPosition(st) & Node.DOCUMENT_POSITION_FOLLOWING)]; }""")
            self.assertEqual(order, ["status", True], "a live region, before the sheet")
            self.assertTrue(page.locator("#wds-level-line").inner_text().endswith(w("wordsearch.ui.dirs_one", "en").replace("{arrows}", "→")))
            # the run's check: the sheets with words left out, as the core makes them
            page.wait_for_function("() => Alpine.$data(document.querySelector('.wds-app')).runShort !== null", timeout=15_000)
            want = component(page, "W.sheets(items, b.s).filter((sh) => (sh.short > 0 && b.poolOk())"
                                   " || sh.dropped.some((d) => d.why === 'fit' || d.why === 'room')).map((sh) => sh.index + 1)")
            self.assertGreater(len(want), 1, "eight long words of yours on a 6 × 9 grid, across only: words left out")
            self.assertEqual(component(page, "b.runShort"), want)
            settle(page)
            notes = page.locator(".wds-notes").inner_text()
            self.assertIn(w("wordsearch.ui.run_many", "en").replace("{list}", ", ".join(map(str, want))).replace("{total}", "6"), notes)
            self.assertIn("did not fit on this sheet", notes)
            # a stepper at its limit keeps the focus
            page.fill("#wds-sheets", "2")
            settle(page)
            less = page.locator("#wds-sheets").locator("xpath=preceding-sibling::button")
            less.focus()
            page.keyboard.press("Enter")
            settle(page)
            self.assertEqual(page.input_value("#wds-sheets"), "1")
            self.assertEqual(less.get_attribute("aria-disabled"), "true")
            self.assertTrue(page.evaluate("() => document.activeElement && document.activeElement.classList.contains('gm-step')"),
                            "the focus stays on the button")
            page.keyboard.press("Enter")
            settle(page)
            self.assertEqual(page.input_value("#wds-sheets"), "1", "at its limit it does nothing")
            # your words, counted after the inside check (ART inside HEART)
            page.fill("#wds-mine", "Art\nHeart\nSponsor")
            page.wait_for_timeout(400)
            settle(page)
            self.assertIn(w("wordsearch.ui.mine_n", "en").replace("{n}", "2"), page.locator("#wds-mine-notes").inner_text())
            self.assertEqual(errors, [])
        finally:
            ctx.close()
        for lang, hash_, text in (("en", "#ws=1&code=K7Q2&lang=en&only=1", "wordsearch.ui.only_none"),
                                  ("es", "#ws=1&code=K7Q2&lang=es&off=" + ",".join(["grapevine", "lavina", "books", "steps", "traditions",
                                                                                     "concepts", "slogans", "service", "committee", "events", "fun"]),
                                   "wordsearch.ui.empty_themes")):
            with self.subTest(empty=lang):
                ctx = new_context(1280, 900, lang=lang)
                try:
                    page = ctx.new_page()
                    watch(page, errors, "/" + path_of(lang) + hash_)
                    answered(page.goto(url(path_of(lang) + hash_), wait_until="load", timeout=60_000), path_of(lang))
                    page.wait_for_selector(".wds-empty", state="visible", timeout=15_000)
                    settle(page)
                    self.assertEqual(page.get_attribute(".wds-empty", "role"), "status")
                    self.assertIn(w(text, lang), page.locator(".wds-empty").inner_text())
                    self.assertEqual(page.locator(".wds-stage .wds-sheet").count(), 0)
                    self.assertFalse(page.locator(".wds-stage").is_visible())
                    self.assertFalse(page.locator(".gm-pager").is_visible())
                    self.assertTrue(page.locator(".wds-print-btn").is_disabled())
                    if lang == "en":
                        self.assertEqual(page.locator(".gm-count").inner_text(), w("wordsearch.ui.only_none", "en"))
                    page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
                    self.assertEqual(page.evaluate("document.querySelectorAll('#wds-print > *').length"), 0, "nothing to print")
                    self.assertIsNone(page.evaluate("document.documentElement.getAttribute('data-print')"))
                    page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()


# ================================================================================================== NoScript
class NoScript(unittest.TestCase):
    def test_the_sample_sheet_without_javascript(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, java_script_enabled=False,
                                               reduced_motion="reduce", service_workers="block",
                                               timezone_id="America/Chicago", locale="es-US" if lang == "es" else "en-US")
                try:
                    page = ctx.new_page()
                    answered(page.goto(url(path_of(lang)), wait_until="load", timeout=60_000), path_of(lang))
                    self.assertTrue(page.locator(".gm-sample .wds-sheet").is_visible())
                    self.assertFalse(page.locator(".wds-app").is_visible())
                    self.assertEqual(page.locator(".gm-sample .wds-letters text").count(), 169)
                    self.assertEqual(page.locator(".gm-sample .wds-words li").count(), 12)
                    self.assertIn("GV65", page.locator(".gm-sample .gm-sheet-meta").inner_text())
                    self.assertIn(w("games.ui.nojs_title", lang), page.locator(".gm-nojs-note").inner_text())
                    page.emulate_media(media="print")
                    self.assertEqual(len(pdf_pages(page.pdf(prefer_css_page_size=True))), 1)
                finally:
                    ctx.close()


if __name__ == "__main__":
    unittest.main()
