"""Round 40 · the Grapevine & La Viña Crossword in a real browser (/games/crossword/ and /es/games/crossword/:
src/pages/games-crossword.njk, its builder src/assets/js/crossword.js on crossword-core.js, games-core.js and
games-ui.js). tests/browser/__init__.py says how to run these; the site server, the browser and the helpers are
test_site_in_browser.py's; tests/test_r40_crossword.py has the core's and the built page's checks in Node.

  * Starts      — both pages (English light, Spanish dark): the builder starts with no script or console error, its
                  "couldn't start" notices and the no-JS sample hidden; the preview is a sheet in the page's language,
                  Easy (a word bank, the lengths), white paper in both themes, every letter square drawn and nothing
                  else (no black blocks), nothing sticking out of it, scaled down to its column; then the controls:
                  Medium (no bank) and Hard (no lengths), Custom's own settings (6 words → 6 clues; the first letters
                  printed), the sheet's language apart from the page's, "Show the answers" (every letter in its square),
                  your own clues (a line with a mistake named by its number; a typed answer never dropped without a
                  word: in the grid, crossing a word that shares its letter, or named in the notes as one that could
                  not cross; "Only my clues" with too few: the page says so and Print waits).
  * Typed       — more clues of your own than the level's words: the note names the ones not on the sheet shown (and
                  says Custom takes more), never "could not cross".
  * Keyboard    — a stepper's − at its limit and the pager's › at the last sheet keep the keyboard's focus
                  (aria-disabled, never disabled) and do nothing; Start over on a fresh page asks nothing, after a
                  change it asks first.
  * Link        — "Copy a link to these settings" puts them in the address; the address opened in another tab makes
                  the very same sheets (sheet 2's squares, numbers and clues).
  * Fit         — the preview and the printed sheets are drawn at the sizes the core planned (landscape sheets too:
                  round 40's review found their clues shrunk to 7 pt for nothing); a sheet whose body is made shorter
                  gets THAT part smaller — the squares when the grid sticks out, the clues kept at their size —;
                  Custom 30 with a word bank on A4 landscape: nothing sticks out, and the note's hints are only those
                  that apply.
  * Preview     — the sheet's scale: at 150 % text (one column) it fills its stage's width; at 100 % beside the
                  settings its foot ends above the sticky column's faded edge; centred either way.
  * Printing    — "Print or save as PDF" (the print window stubbed): the puzzles, then their answer keys, in #xw-print;
                  html[data-print] while printing; every word on paper at 7 pt or more (11 pt for the clues in Large
                  print), nothing sticking out of a sheet; the browser's own PDF has one page a sheet at the paper's
                  size (3 different + 3 keys on Letter; all the same: 3 + 1; no key: 3; Large print, Hard, A4
                  landscape: 1 + 1) — and the browser's own Print (beforeprint) makes the same sheets; afterprint takes
                  them away.
  * NoScript    — without JavaScript: the sample sheet, which prints on one page; on a 320px phone it is drawn
                  smaller with nothing sticking out of it.
  * Phone       — a 320px phone at 150 % text (and relaxed spacing): nothing scrolls sideways, in both languages; storage
                  that throws (a private window): the builder still starts.

The whole module: about a minute on a Windows PC (one browser, one site server: test_site_in_browser.py's).
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from browser.test_site_in_browser import (S, SIDEWAYS, answered, new_context,  # noqa: F401
                                          setUpModule, tearDownModule, url)

ROOT = Path(__file__).resolve().parents[2]
WORDS = {k: v for f in ("crossword.json", "games.json") for k, v in
         json.loads((ROOT / "src" / "_i18n" / f).read_text(encoding="utf-8")).items()}
LOCAL = re.compile(r"^https?://127\.0\.0\.1[:/]")
CODE = re.compile(r"^[ABCDEFGHJKMNPQRSTUVWXYZ2-9]{4,6}$")
PAPER_PT = {"letter": (612.0, 792.0), "a4": (595.28, 841.89)}


def w(key: str, lang: str) -> str:
    return WORDS[key][lang]


def fmt(tpl: str, **values) -> str:
    return re.sub(r"\{(\w+)\}", lambda m: str(values[m.group(1)]) if m.group(1) in values else m.group(0), tpl)


def path_of(lang: str) -> str:
    return ("es/" if lang == "es" else "") + "games/crossword/"


def watch(page, errors: list, where: str) -> None:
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


def open_xw(ctx, lang: str = "en", hash: str = "", errors: list | None = None):
    path = path_of(lang)
    page = ctx.new_page()
    if errors is not None:
        watch(page, errors, "/" + path + hash)
    answered(page.goto(url(path + hash), wait_until="load", timeout=60_000), path)
    page.evaluate("async () => { if (document.fonts && document.fonts.ready) await document.fonts.ready; }")
    page.wait_for_selector(".gm-stage .xw-sheet", timeout=15_000)
    settle(page)
    return page


APP = "window.Alpine.$data(document.querySelector('.xw-app'))"
# the sheet shown as made: its words in the grid (letters) and the typed ones that could not cross (missing)
TYPED_AT = """() => { const a = %s, sh = a.sheetAt(a.idx);
  return { grid: [...sh.across, ...sh.down].map((e) => e.letters), missing: sh.missing.map((m) => String(m).toUpperCase()) }; }""" % APP

# the sheet in the preview (or the first of `root`): what it says and how it is drawn
SHEET = """(root) => {
  const a = document.querySelector(root || '.gm-stage .xw-sheet');
  const body = a.querySelector('.xw-body'), cs = getComputedStyle(a), cells = [...a.querySelectorAll('.xw-c')];
  const ol = cells.map((c) => getComputedStyle(c)).filter((s) => s.outlineStyle !== 'solid' || parseFloat(s.outlineWidth) < 0.9);
  return { lang: a.getAttribute('lang'), kind: a.dataset.kind, mode: a.dataset.mode, bg: cs.backgroundColor,
    cells: cells.length, rows: +a.style.getPropertyValue('--rows'), cols: +a.style.getPropertyValue('--cols'),
    numbers: [...a.querySelectorAll('.xw-n')].map((n) => n.textContent), letters: a.querySelectorAll('.xw-l').length,
    shown: a.querySelectorAll('.xw-c.is-shown').length, noLine: ol.length,
    clues: [...a.querySelectorAll('li.xw-clue')].map((li) => li.textContent.replace(/\\s+/g, ' ').trim()),
    heads: [...a.querySelectorAll('.xw-list > .xw-h')].map((h) => h.textContent), bank: a.querySelectorAll('.xw-bw').length,
    enums: a.querySelectorAll('.xw-enum').length, areas: cells.map((c) => c.style.gridArea),
    over: body.scrollHeight > body.clientHeight + 1 || body.scrollWidth > body.clientWidth + 1,
    scale: (a.style.transform.match(/scale\\(([\\d.]+)\\)/) || [0, 1])[1] * 1, title: a.querySelector('.xw-title').textContent };
}"""

# every sheet printed (the page in print media): its kind and sizes, the smallest words on it, what sticks out
PRINTED = """() => {
  const sheets = [...document.querySelectorAll('#xw-print > .xw-sheet')];
  const pt = (el) => parseFloat(getComputedStyle(el).fontSize) * 0.75;
  return { printing: document.documentElement.getAttribute('data-print'), page: (document.getElementById('gm-page') || {}).textContent || '',
    shown: getComputedStyle(document.getElementById('xw-print')).display,
    sheets: sheets.map((a) => {
      const body = a.querySelector('.xw-body');
      let least = 99, leastClue = 99;
      for (const el of a.querySelectorAll('*')) {
        if (![...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) continue;
        least = Math.min(least, pt(el));
        if (el.closest('.xw-clue')) leastClue = Math.min(leastClue, pt(el));
      }
      return { kind: a.dataset.kind, lang: a.getAttribute('lang'), least: Math.round(least * 100) / 100,
        leastClue: Math.round(leastClue * 100) / 100, clues: a.querySelectorAll('li.xw-clue').length,
        over: body.scrollHeight > body.clientHeight + 1 || body.scrollWidth > body.clientWidth + 1,
        meta: a.querySelector('.gm-sheet-meta').textContent, sub: a.querySelector('.xw-sub').textContent };
    }) };
}"""


def pdf_pages(pdf: bytes) -> list[tuple[float, float]]:
    """The PDF's pages, each its size in points: its /Type /Page objects and their /MediaBox (as
    tests/browser/test_r34_bingo.py reads them: no PDF library)."""
    n = len(re.findall(rb"/Type\s*/Page(?![A-Za-z])", pdf))
    boxes = []
    for m in re.finditer(rb"/MediaBox\s*\[\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\]", pdf):
        x0, y0, x1, y1 = (float(v) for v in m.groups())
        boxes.append((x1 - x0, y1 - y0))
    if len(boxes) != n:
        boxes = [boxes[0] if boxes else (0.0, 0.0)] * n
    return boxes


def print_sheets(page, pdf: bool = True) -> dict:
    """"Print or save as PDF", the print window stubbed: the sheets in #xw-print, as printed, and — pdf — the
    browser's own PDF of them at the page's @page size; then the print is over (afterprint)."""
    page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed++; }; }")
    page.click(".gm-print-btn")
    page.wait_for_function("() => window.__printed > 0", timeout=30_000)
    page.emulate_media(media="print")
    try:
        got = page.evaluate(PRINTED)
        if pdf:
            got["pdf"] = pdf_pages(page.pdf(prefer_css_page_size=True))
    finally:
        page.emulate_media(media="screen")
        page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
    return got


def seg(page, word: str) -> None:
    page.locator(".gm-seg > button", has_text=word).click()
    settle(page)


# ----------------------------------------------------------------------------------------------- starts
class Starts(unittest.TestCase):
    def test_the_builder_its_preview_and_its_controls(self):
        for lang, theme in (("en", "light"), ("es", "dark")):
            with self.subTest(lang=lang, theme=theme):
                ctx = new_context(1280, 900, lang=lang, theme=theme)
                errors: list[str] = []
                try:
                    page = open_xw(ctx, lang, errors=errors)
                    self.assertFalse(page.locator(".xw-app .gm-alert").is_visible(), "the builder started")
                    self.assertFalse(page.locator(".xw-alert-load").is_visible(), "crossword.js ran")
                    self.assertTrue(page.locator(".gm-nojs").is_hidden(), "the no-JS sample is hidden")
                    self.assertTrue(page.locator(".gm-print-btn").is_enabled())
                    self.assertRegex(page.input_value("#xw-code"), CODE)
                    self.assertEqual(page.inner_text(".gm-pager-n").strip(), fmt(w("games.ui.sheet_n", lang), n=1, total=1))
                    sh = page.evaluate(SHEET)
                    self.assertEqual((sh["lang"], sh["kind"]), (lang, "puzzle"), "a sheet in the page's language")
                    self.assertEqual(sh["bg"], "rgb(255, 255, 255)", "white paper in both themes")
                    self.assertEqual(sh["noLine"], 0, "every letter square drawn")
                    self.assertLess(sh["cells"], sh["rows"] * sh["cols"], "the empty squares are blank paper (not drawn)")
                    self.assertFalse(sh["over"], "nothing sticks out of the sheet")
                    self.assertLess(sh["scale"], 1, "scaled down to its column")
                    self.assertGreater(sh["bank"], 0, "Easy: a word bank")
                    self.assertEqual(sh["enums"], len(sh["clues"]), "Easy: the lengths")
                    self.assertEqual(sh["heads"], [w("crossword.sheet.across", lang), w("crossword.sheet.down", lang)])
                    self.assertEqual(sh["letters"], 0)
                    self.assertEqual(sh["numbers"], [str(n) for n in range(1, len(sh["numbers"]) + 1)])
                    # the bank: a dot after each word but the last, kept with its word (no line starts with a dot)
                    dots = page.evaluate("() => [...document.querySelectorAll('.gm-stage .xw-bw')].map((e) => getComputedStyle(e, '::after').content)")
                    self.assertEqual(dots, ['"·"'] * (len(dots) - 1) + ["none"])
                    easy_n = len(sh["clues"])
                    if lang == "es":
                        self.assertEqual(errors, [])
                        continue
                    # Medium: more words, no bank; Hard: no lengths
                    seg(page, w("games.ui.level_medium", lang))
                    m = page.evaluate(SHEET)
                    self.assertGreater(len(m["clues"]), easy_n)
                    self.assertEqual(m["bank"], 0)
                    self.assertEqual(m["enums"], len(m["clues"]))
                    seg(page, w("games.ui.level_hard", lang))
                    h = page.evaluate(SHEET)
                    self.assertEqual(h["enums"], 0)
                    self.assertFalse(h["over"])
                    # Custom: its own settings
                    seg(page, w("games.ui.level_custom", lang))
                    self.assertTrue(page.locator("#xw-custom").is_visible())
                    page.fill("#xw-count", "6")
                    page.press("#xw-count", "Enter")
                    settle(page)
                    page.wait_for_function("() => document.querySelectorAll('.gm-stage li.xw-clue').length === 6", timeout=5_000)
                    page.locator("#xw-custom label.gm-switch-row", has_text=w("crossword.f_first", lang)).click()
                    settle(page)
                    c = page.evaluate(SHEET)
                    self.assertGreaterEqual(c["shown"], 4, "the first letters printed")
                    self.assertEqual(c["letters"], c["shown"])
                    # the sheet's language, apart from the page's
                    page.locator("button.chip[lang='es']").first.click()
                    settle(page)
                    es = page.evaluate(SHEET)
                    self.assertEqual(es["lang"], "es")
                    self.assertEqual(page.get_attribute(".gm-stage .xw-grid", "lang"), "en", "its label in the page's language")
                    self.assertEqual(es["heads"][0], w("crossword.sheet.across", "es"))
                    self.assertEqual(es["title"], w("crossword.sheet.title", "es"))
                    # the answers
                    page.click(".xw-key-btn")
                    settle(page)
                    k = page.evaluate(SHEET)
                    self.assertEqual((k["kind"], k["letters"]), ("key", k["cells"]), "every letter in its square")
                    self.assertEqual(page.get_attribute(".xw-key-btn", "aria-pressed"), "true")
                    page.click(".xw-key-btn")
                    # your own clues: a mistake by its line; one that cannot cross named; Only my clues with too few
                    page.locator("button.chip[lang='en']").first.click()
                    self.assertTrue(page.locator("#xw-only-help").is_visible(), "why Only my clues waits")
                    page.fill("#xw-mine", "QQQ | Shares no letter\nMEETING | A typed clue\nno pipe here")
                    page.wait_for_timeout(450)
                    settle(page)
                    check = page.inner_text("#xw-mine-check")
                    self.assertIn(fmt(w("crossword.ui.mine_pipe", lang), n=3), check)
                    self.assertIn(fmt(w("crossword.ui.mine_count", lang), n=2), check)
                    # a typed answer is never dropped without a word: in the grid, crossing a word that shares its letter,
                    # or named in the notes. (The committee's file has QUOTE: about 1 random game code in 12 puts it on
                    # the sheet, and QQQ then crosses it — the check failed then. Every letter A–Z is in some English
                    # answer, so no typed word is sure to stay out.) The sheet made with the typed clues first: they come
                    # in TYPE_WAIT after the last key, later than the 450 ms above on a busy PC.
                    page.wait_for_function(f"() => {APP}.sheetAt({APP}.idx).mine === 2", timeout=5_000)
                    got = page.evaluate(TYPED_AT)
                    if "QQQ" in got["grid"]:
                        self.assertTrue([x for x in got["grid"] if x != "QQQ" and "Q" in x],
                                        f"QQQ in the grid crosses a word with a Q: {got['grid']}")
                        self.assertNotIn("QQQ", got["missing"])
                    else:
                        self.assertIn("QQQ", got["missing"], f"not in the grid: one that could not cross {got}")
                        # (the notes come with the redraw: a frame after the sheet is made)
                        try:
                            page.wait_for_function("() => ((document.querySelector('.xw-notes') || {}).textContent || '').includes('QQQ')",
                                                   timeout=5_000)
                        except Exception:       # (playwright's TimeoutError: judged below, with the words)
                            pass
                        notes = page.inner_text(".xw-notes")
                        self.assertIn("QQQ", notes, "the typed answer that cannot cross any word is named")
                    page.locator("label.gm-switch-row", has_text=w("crossword.f_only", lang)).click()
                    settle(page)
                    self.assertTrue(page.locator(".gm-short").is_visible(), "too few: the page says so")
                    self.assertFalse(page.locator("#xw-only-help").is_visible())
                    self.assertEqual(page.inner_text(".gm-short p.text-sm").strip(), fmt(w("crossword.ui.short_only", lang), need=3),
                                     "what to do: more clues, or Only my clues off")
                    self.assertTrue(page.locator(".gm-print-btn").is_disabled(), "and Print waits")
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()


# ----------------------------------------------------------------------------------------------- typed clues
class Typed(unittest.TestCase):
    TWELVE = ["SPONSOR", "SERVICE", "NEWCOMER", "COFFEE", "MEETING", "RECOVERY", "SERENITY", "GRATITUDE", "HONESTY",
              "TREASURER", "SECRETARY", "LITERATURE"]

    def test_more_typed_clues_than_the_level_has_words(self):
        ctx = new_context(1280, 900)
        errors: list[str] = []
        try:
            page = open_xw(ctx, "en", "#lang=en&level=easy&code=K7Q2", errors=errors)
            page.fill("#xw-mine", "\n".join(f"{x} | A typed clue, line {i + 1}" for i, x in enumerate(self.TWELVE)))
            page.wait_for_timeout(450)
            settle(page)
            self.assertIn(fmt(w("crossword.ui.mine_count", "en"), n=12), page.inner_text("#xw-mine-check"))
            notes = page.inner_text(".xw-notes")
            self.assertIn(w("crossword.ui.note_over", "en").split(",")[0].replace("{sheet}", "1").replace("{want}", "10"), notes)
            self.assertIn(w("crossword.ui.over_custom", "en"), notes)
            self.assertNotIn(w("crossword.ui.note_missing", "en").split(" (")[0].replace("{sheet}", "1"), notes, "no room is not 'could not cross'")
            self.assertEqual(errors, [])
        finally:
            ctx.close()


# ----------------------------------------------------------------------------------------------- the link
class Link(unittest.TestCase):
    def test_the_same_link_makes_the_same_sheets(self):
        ctx = new_context(1280, 900)
        errors: list[str] = []
        try:
            page = open_xw(ctx, "en", "#lang=es&level=medium&code=K7Q2&sheets=3", errors=errors)
            page.click(".gm-pager button >> nth=1")
            settle(page)
            first = page.evaluate(SHEET)
            self.assertEqual(first["lang"], "es")
            page.locator(".gm-actions button", has_text=w("games.ui.copy_link", "en")).click()
            page.wait_for_function("() => location.hash.includes('code=K7Q2')", timeout=5_000)
            link = page.url
            self.assertIn("sheets=3", link)
            other = open_xw(ctx, "en", "#" + link.split("#", 1)[1], errors=errors)
            other.click(".gm-pager button >> nth=1")
            settle(other)
            again = other.evaluate(SHEET)
            self.assertEqual((again["areas"], again["numbers"], again["clues"]), (first["areas"], first["numbers"], first["clues"]))
            self.assertEqual(other.input_value("#xw-code"), "K7Q2")
            self.assertEqual(errors, [])
        finally:
            ctx.close()


# ----------------------------------------------------------------------------------------------- the keyboard
FOCUSED = "(cls) => !!(document.activeElement && document.activeElement.classList.contains(cls))"


class Keyboard(unittest.TestCase):
    def test_limits_keep_the_focus_and_a_fresh_start_over_asks_nothing(self):
        """Review of round 40: a − / + or ‹ / › at its limit was disabled, so the keyboard's focus fell to the page (Word
        Search's were aria-disabled); Start over asked even when there was nothing to clear."""
        ctx = new_context(1280, 900)
        errors: list[str] = []
        try:
            page = open_xw(ctx, "en", "", errors=errors)
            # a fresh page: Start over asks nothing
            page.locator(".gm-actions button", has_text=w("games.ui.start_over", "en")).click()
            settle(page)
            self.assertFalse(page.locator(".gm-confirm").is_visible(), "nothing to clear: no question")
            # the sheets' − at 1, and the pager's › at the last sheet: aria-disabled, the focus stays, nothing happens
            page.fill("#xw-sheets", "2")
            page.locator("#xw-sheets").dispatch_event("change")
            settle(page)
            less = page.locator("#xw-sheets").locator("xpath=preceding-sibling::button")
            less.focus()
            page.keyboard.press("Enter")
            settle(page)
            self.assertEqual(page.input_value("#xw-sheets"), "1")
            self.assertEqual(less.get_attribute("aria-disabled"), "true")
            self.assertFalse(less.evaluate("(b) => b.disabled"), "never disabled (Playwright's is_disabled counts aria-disabled)")
            self.assertTrue(page.evaluate(FOCUSED, "gm-step"), "the focus stays on the button")
            page.keyboard.press("Enter")
            settle(page)
            self.assertEqual(page.input_value("#xw-sheets"), "1", "at its limit it does nothing")
            page.locator("#xw-sheets").locator("xpath=following-sibling::button").click()
            settle(page)
            nxt = page.locator(".gm-pager .gm-pg >> nth=1")
            nxt.focus()
            page.keyboard.press("Enter")
            settle(page)
            self.assertEqual(nxt.get_attribute("aria-disabled"), "true")
            self.assertTrue(page.evaluate(FOCUSED, "gm-pg"), "the focus stays on the pager")
            page.keyboard.press("Enter")
            settle(page)
            self.assertEqual(page.inner_text(".gm-pager-n"), fmt(w("games.ui.sheet_n", "en"), n=2, total=2))
            # a change: Start over asks first
            page.locator(".gm-actions button", has_text=w("games.ui.start_over", "en")).click()
            settle(page)
            self.assertTrue(page.locator(".gm-confirm").is_visible())
            self.assertEqual(errors, [])
        finally:
            ctx.close()


# ----------------------------------------------------------------------------------------------- printing
class Printing(unittest.TestCase):
    def check(self, got: dict, kinds: list[str], paper: str, landscape: bool, least_clue: float, where: str):
        self.assertEqual(got["printing"], "crossword", where)
        self.assertEqual(got["shown"], "block", where)
        self.assertIn("margin: 0", got["page"], where)
        self.assertEqual([s["kind"] for s in got["sheets"]], kinds, where)
        for i, s in enumerate(got["sheets"]):
            self.assertGreaterEqual(s["least"], 7, f"{where} sheet {i + 1}: no word under 7 pt")
            if s["kind"] == "puzzle":
                self.assertGreaterEqual(s["leastClue"], least_clue, f"{where} sheet {i + 1}: the clues")
            self.assertFalse(s["over"], f"{where} sheet {i + 1}: nothing sticks out")
        w_pt, h_pt = PAPER_PT[paper]
        if landscape:
            w_pt, h_pt = h_pt, w_pt
        self.assertEqual(len(got["pdf"]), len(kinds), f"{where}: one page a sheet")
        for box in got["pdf"]:
            self.assertAlmostEqual(box[0], w_pt, delta=1.5, msg=where)
            self.assertAlmostEqual(box[1], h_pt, delta=1.5, msg=where)

    def test_the_sheets_their_keys_and_the_pdf(self):
        ctx = new_context(1280, 900)
        errors: list[str] = []
        try:
            page = open_xw(ctx, "en", "#lang=en&level=medium&code=GV65&sheets=3", errors=errors)
            got = print_sheets(page)
            self.check(got, ["puzzle"] * 3 + ["key"] * 3, "letter", False, 7, "3 different + keys")
            # (the puzzle and its code, then " · " and the site's address: as every game's sheet)
            want = [fmt(w("games.sheet.puzzle_of", "en"), n=n, total=3, code="GV65") for n in (1, 2, 3)]
            self.assertEqual([s["meta"][:len(x)] for s, x in zip(got["sheets"][:3], want)], want)
            self.assertEqual(got["sheets"][4]["sub"], fmt(w("games.sheet.answers_for", "en"), n=2, code="GV65"))
            self.assertIsNone(page.get_attribute("html", "data-print"), "afterprint: back as it was")
            self.assertEqual(page.locator("#xw-print > *").count(), 0)
            # all the same: one key; no key
            page.locator(".gm-chips button", has_text=w("games.ui.same", "en")).click()
            settle(page)
            self.check(print_sheets(page), ["puzzle"] * 3 + ["key"], "letter", False, 7, "all the same")
            page.locator(".gm-seg button", has_text=w("games.ui.key_none", "en")).click()
            settle(page)
            got = print_sheets(page, pdf=False)
            self.assertEqual([s["kind"] for s in got["sheets"]], ["puzzle"] * 3)
            # the browser's own Print (Ctrl+P): the same sheets, made at once
            page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
            self.assertEqual(page.get_attribute("html", "data-print"), "crossword")
            self.assertEqual(page.locator("#xw-print > .xw-sheet").count(), 3)
            page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
            self.assertEqual(page.locator("#xw-print > *").count(), 0)
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_large_print_hard_on_a4_landscape(self):
        ctx = new_context(1280, 900, lang="es")
        errors: list[str] = []
        try:
            page = open_xw(ctx, "es", "#lang=es&level=hard&code=K7Q2&paper=a4&orient=landscape&large=1", errors=errors)
            got = print_sheets(page)
            self.check(got, ["puzzle", "key"], "a4", True, 11, "Large print, A4 landscape")
            self.assertEqual(got["sheets"][0]["lang"], "es")
            self.assertEqual(errors, [])
        finally:
            ctx.close()


# ----------------------------------------------------------------------------------------------- the fit
# the sheet drawn in the preview against its plan (the core's sizes for it)
DRAWN = """() => {
  const comp = window.Alpine.$data(document.querySelector('.xw-app'));
  const a = document.querySelector('.gm-stage .xw-sheet'), sh = comp.sheetAt(comp.idx), body = a.querySelector('.xw-body');
  return { mode: sh.plan.mode, planPt: sh.plan.cluePt, planCell: sh.plan.cell, pt: parseFloat(a.style.getPropertyValue('--clue')),
           cell: parseFloat(a.style.getPropertyValue('--cell')), over: body.scrollHeight > body.clientHeight + 1 || body.scrollWidth > body.clientWidth + 1 };
}"""
# every printed puzzle against its plan, while printing (the builder's own print preparation)
PRINTED_PLAN = """() => {
  const comp = window.Alpine.$data(document.querySelector('.xw-app'));
  return [...document.querySelectorAll('#xw-print > .xw-sheet[data-kind="puzzle"]')].map((a, i) => {
    const sh = comp.sheetAt(i), body = a.querySelector('.xw-body');
    return { planPt: sh.plan.cluePt, planCell: sh.plan.cell, pt: parseFloat(a.style.getPropertyValue('--clue')),
             cell: parseFloat(a.style.getPropertyValue('--cell')), mode: sh.plan.mode,
             over: body.scrollHeight > body.clientHeight + 1 || body.scrollWidth > body.clientWidth + 1 };
  });
}"""
# a sheet drawn with its body made `less` inches shorter than planned (its top margin): what settle() makes smaller
SQUEEZED = """(less) => {
  const comp = window.Alpine.$data(document.querySelector('.xw-app'));
  const stage = document.querySelector('.gm-stage'), sh = comp.sheetAt(comp.idx);
  let first = null;
  const art = comp.fitted(comp.idx, (got) => {
    const a = comp.build(got, 'puzzle');
    while (stage.firstChild) stage.removeChild(stage.firstChild);
    stage.appendChild(a);
    a.querySelector('.xw-body').style.marginTop = (0.12 + less) + 'in';
    if (!first) { const l = a.querySelector('.xw-left'), c = a.querySelector('.xw-clues');
      first = { left: l.offsetHeight / 96, clues: c.offsetHeight / 96, body: a.querySelector('.xw-body').clientHeight / 96 }; }
    return a;
  });
  const body = art.querySelector('.xw-body');
  return { mode: sh.plan.mode, first, planPt: sh.plan.cluePt, planCell: sh.plan.cell, pt: parseFloat(art.style.getPropertyValue('--clue')),
           cell: parseFloat(art.style.getPropertyValue('--cell')), over: body.scrollHeight > body.clientHeight + 1 || body.scrollWidth > body.clientWidth + 1 };
}"""


def print_plans(page) -> list:
    """"Print or save as PDF" (the print window stubbed): each printed puzzle's sizes against its plan; then afterprint."""
    page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed++; }; }")
    page.click(".gm-print-btn")
    page.wait_for_function("() => window.__printed > 0", timeout=60_000)
    page.emulate_media(media="print")
    try:
        return page.evaluate(PRINTED_PLAN)
    finally:
        page.emulate_media(media="screen")
        page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")


class Fit(unittest.TestCase):
    def test_landscape_sheets_keep_their_planned_sizes(self):
        ctx = new_context(1400, 1000)
        errors: list[str] = []
        try:
            page = open_xw(ctx, "en", "#lang=en&level=medium&code=GV65&paper=a4&orient=landscape", errors=errors)
            d = page.evaluate(DRAWN)
            self.assertEqual(d["mode"], "beside")
            self.assertFalse(d["over"])
            self.assertAlmostEqual(d["pt"], d["planPt"], delta=0.01, msg="the clues at the planned size (not shrunk to 7 pt)")
            self.assertAlmostEqual(d["cell"], d["planCell"], delta=0.005)
            for hash in ("#lang=en&level=medium&code=GV65&paper=letter&orient=landscape&sheets=8",
                         "#lang=es&level=hard&code=K7Q2&paper=a4&orient=landscape&large=1&sheets=4"):
                page.evaluate("h => { location.hash = h; }", hash)
                settle(page)
                got = print_plans(page)
                self.assertEqual(len(got), int(hash.rsplit("=", 1)[1]))
                for i, x in enumerate(got):
                    with self.subTest(hash=hash, sheet=i + 1):
                        self.assertFalse(x["over"])
                        self.assertLessEqual(x["planPt"] - x["pt"], 1, "printed within 1 pt of the plan")
                        self.assertLessEqual(x["planCell"] - x["cell"], 0.02)
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_the_part_that_sticks_out_gets_smaller(self):
        ctx = new_context(1400, 1000)
        errors: list[str] = []
        try:
            page = open_xw(ctx, "en", "#lang=en&level=medium&code=GV65&paper=a4&orient=landscape", errors=errors)
            first = page.evaluate(SQUEEZED, 0)
            self.assertFalse(first["over"])
            parts = first["first"]
            taller, shorter = max(parts["left"], parts["clues"]), min(parts["left"], parts["clues"])
            self.assertGreater(taller - shorter, 0.3, "the grid and the clues of this sheet differ in height")
            # the body made 0.15 in shorter than the taller part (still taller than the shorter one)
            less = parts["body"] - taller + 0.15
            got = page.evaluate(SQUEEZED, less)
            self.assertFalse(got["over"], "it fits again")
            grid_out = got["first"]["left"] > got["first"]["clues"]
            if grid_out:
                self.assertLess(got["cell"], got["planCell"], "the squares smaller")
                self.assertAlmostEqual(got["pt"], got["planPt"], delta=0.01, msg="the clues kept at their size")
            else:
                self.assertLess(got["pt"], got["planPt"], "the clues smaller")
                self.assertAlmostEqual(got["cell"], got["planCell"], delta=0.005, msg="the squares kept at their size")
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_custom_30_words_with_a_bank_on_a4_landscape(self):
        ctx = new_context(1400, 1000, lang="es")
        errors: list[str] = []
        try:
            page = open_xw(ctx, "es", "#lang=es&level=custom&count=30&levels=1,2,3&bank=1&paper=a4&orient=landscape&code=K7Q2&sheets=4",
                           errors=errors)
            notes = page.inner_text(".xw-notes")
            if w("crossword.ui.note_cut", "es").split(" {")[0] in notes:
                self.assertIn(w("crossword.ui.room_fewer", "es"), notes)
                self.assertNotIn(w("crossword.ui.room_landscape", "es"), notes, "already landscape")
                self.assertNotIn(w("crossword.ui.room_large", "es"), notes, "Large print is off")
            got = print_plans(page)
            self.assertEqual(len(got), 4)
            for i, x in enumerate(got):
                with self.subTest(sheet=i + 1):
                    self.assertFalse(x["over"], "the bank and the clues inside the sheet's body")
            self.assertEqual(errors, [])
        finally:
            ctx.close()


# ----------------------------------------------------------------------------------------------- the preview's scale
PREVIEW = """() => {
  const stage = document.querySelector('.gm-stage'), a = stage.querySelector('.xw-sheet'), aside = stage.closest('.gm-aside');
  const cs = getComputedStyle(aside), r = a.getBoundingClientRect(), s = stage.getBoundingClientRect(), ar = aside.getBoundingClientRect();
  return { sticky: cs.position === 'sticky', stageW: stage.clientWidth, w: r.width, left: r.left - s.left, natural: a.offsetWidth,
           foot: a.querySelector('.gm-sheet-foot').getBoundingClientRect().bottom - ar.top + aside.scrollTop,
           visible: parseFloat(cs.maxHeight) - (parseFloat(cs.paddingBottom) || 0) };
}"""


class Preview(unittest.TestCase):
    def test_the_sheet_fills_its_stage_and_its_foot_stays_in_view(self):
        """(A shorter window — 1280×720 — leaves the sheet under 0.3 of its size beside the settings: it stays at 0.3 and
        the column scrolls, as Bingo's does.)"""
        for prefs, size in ((None, (1280, 900)), (None, (1920, 1080)), (None, (1280, 720)), ({"text": 150}, (1280, 900))):
            with self.subTest(prefs=prefs, size=size):
                ctx = new_context(*size, prefs=prefs)
                try:
                    page = open_xw(ctx, "en")
                    page.evaluate("() => document.getElementById('builder').scrollIntoView()")
                    settle(page)
                    p = page.evaluate(PREVIEW)
                    self.assertAlmostEqual(p["left"], (p["stageW"] - p["w"]) / 2, delta=1.5, msg="centred in its stage")
                    if prefs:
                        self.assertFalse(p["sticky"], "150 % text: one column, the preview not stuck")
                        self.assertGreaterEqual(p["w"], 0.6 * p["stageW"], "as wide as its stage allows (not capped by the window)")
                    elif size[1] < 800:
                        self.assertTrue(p["sticky"])
                        self.assertGreaterEqual(p["w"] / p["natural"], 0.3 - 1e-3, "never under 0.3 of its size")
                    else:
                        self.assertTrue(p["sticky"])
                        self.assertLessEqual(p["foot"], p["visible"] + 1, "the sheet's foot above the column's faded edge")
                finally:
                    ctx.close()


# ----------------------------------------------------------------------------------------------- no JavaScript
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
                    self.assertTrue(page.locator(".gm-sample .xw-sheet").is_visible(), "the sample sheet shows")
                    self.assertTrue(page.locator(".xw-app").is_hidden(), "the builder is hidden")
                    self.assertIn(w("games.ui.nojs_title", lang), page.inner_text(".gm-nojs-note"))
                    sh = page.evaluate(SHEET, ".gm-sample .xw-sheet")
                    self.assertEqual(sh["lang"], lang)
                    self.assertFalse(sh["over"], "nothing sticks out of the sample")
                    self.assertGreater(sh["bank"], 0)
                    self.assertEqual(len(pdf_pages(page.pdf(prefer_css_page_size=True))), 1, "it prints on one page")
                    # a 320px phone: the sample drawn smaller with a transform (not zoom: Chrome wrapped the tiny clues
                    # otherwise than on paper, and the last one ran into the small print)
                    page = ctx.new_page()
                    page.set_viewport_size({"width": 320, "height": 800})
                    answered(page.goto(url(path_of(lang)), wait_until="load", timeout=60_000), path_of(lang))
                    small = page.evaluate(SHEET, ".gm-sample .xw-sheet")
                    self.assertFalse(small["over"], "nothing sticks out of the sample on a phone")
                    fits = page.evaluate("""() => { const a = document.querySelector('.gm-sample .xw-sheet'), st = a.parentElement;
                      return { w: a.getBoundingClientRect().width, room: st.clientWidth, scroll: st.scrollWidth, paper: a.offsetWidth,
                               pw: parseFloat(a.style.getPropertyValue('--pw')) * 96 }; }""")
                    self.assertAlmostEqual(fits["paper"], fits["pw"], delta=1, msg="the sheet keeps its paper's width")
                    self.assertLessEqual(fits["w"], fits["room"] + 1, "scaled to the phone")
                    self.assertLessEqual(fits["scroll"], fits["room"] + 1, "its stage does not scroll sideways")
                finally:
                    ctx.close()


# ----------------------------------------------------------------------------------------------- a phone
class Phone(unittest.TestCase):
    def test_a_320_pixel_phone_at_150_percent_text(self):
        problems = []
        for lang in ("en", "es"):
            for prefs in ({"text": 150}, {"text": 150, "spacing": "relaxed"}):
                ctx = new_context(320, 800, lang=lang, prefs=prefs)
                try:
                    page = open_xw(ctx, lang)
                    seg(page, w("games.ui.level_custom", lang))
                    page.wait_for_timeout(150)
                    s = page.evaluate(SIDEWAYS)
                    if s["moved"] > 0 or s["scrollWidth"] > s["width"]:
                        problems.append(f"/{path_of(lang)} 320px {prefs}: scrolls {s['moved']}px sideways: {s['wide']}")
                finally:
                    ctx.close()
        self.assertEqual(problems, [])

    def test_storage_that_throws(self):
        ctx = new_context(1280, 900)
        ctx.add_init_script("""Object.defineProperty(window, 'localStorage', { get() { throw new Error('blocked'); } });""")
        errors: list[str] = []
        try:
            page = open_xw(ctx, "en", errors=errors)
            self.assertFalse(page.locator(".xw-app .gm-alert").is_visible())
            seg(page, w("games.ui.level_medium", "en"))
            self.assertGreater(len(page.evaluate(SHEET)["clues"]), 10)
            self.assertEqual([e for e in errors if "blocked" not in e], [])
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
