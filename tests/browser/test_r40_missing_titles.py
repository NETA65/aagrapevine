"""Round 40 · Missing Titles (/games/missing-titles/, src/pages/games-missing-titles.njk) in a real browser
(tests/browser/__init__.py says how to run these; the site server, the browser and the helpers are
test_site_in_browser.py's). The built page's static checks and the game's logic in Node are
tests/test_r40_missing_titles.py. The day's build has the stores' real books: these checks never name a title.

  * Builder     — both languages, light and dark: the builder starts with no script or console error, the preview is
                  a real page with every cover loaded and each alt text "Cover n" / "Portada n" (never its title),
                  the pager walks every page that prints (its count the core's plan), the format and the difficulty
                  change what prints (Hard: no list, lines to write on), a count the books cannot give is said and
                  capped, Medium with every book of a store shown says it has no extra titles (and its sheet reads as
                  Easy's), the stores' chips say how many covers each has, and a Hard key has each title in its
                  cover's room with no rule under it.
  * Printing    — "Print or save as PDF" (the browser's print window stubbed): html[data-print], the print container
                  filled with exactly the plan's pages, every cover DECODED before window.print() is called; in print
                  media no page sticks out of its paper or its body and no word is under 7 pt; Chrome's own PDF of them
                  has that many pages at the paper's size (a sheet with its key on Letter; memory cards on A4
                  landscape; show cards two a page); afterprint empties it. The browser's own Print (beforeprint)
                  makes the same pages at once; memory cards under a 60-character title (its head on two lines) keep
                  every card and cut line on the paper, on Letter and A4.
  * Keyboard    — stuck beside the settings (1280×900, 1920×1080), the preview's whole page, its footer too, is in the
                  window; the sheets' − at 1 and the pager's › at the last page keep the keyboard's focus
                  (aria-disabled, never disabled) and do nothing.
  * Link        — "Copy a link" puts the settings in the address; that address in another tab makes the very same
                  preview (the same covers in the same order); a browser whose storage throws still works.
  * Phone       — 320px wide at 150 % text (and relaxed spacing): never sideways, the preview inside its column, no
                  word broken in two in the builder's buttons, legends, labels and chips.
  * NoScript    — without JavaScript: the sample sheet (9 covers of the page language's store) shows, the builder does
                  not, and it prints on one page.

The whole module runs in well under 90 seconds on a Windows PC (one browser, one site server).
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from browser.test_r34_bingo import pdf_pages
from browser.test_r38_large_text import SPLIT_WORDS
from browser.test_r40_games_hub import watch
from browser.test_site_in_browser import (S, SIDEWAYS, answered, new_context, open_page,  # noqa: F401
                                          setUpModule, tearDownModule, url)

PATH = {"en": "games/missing-titles/", "es": "es/games/missing-titles/"}
WORDS = json.loads((Path(__file__).resolve().parents[2] / "src" / "_i18n" / "missing-titles.json").read_text(encoding="utf-8"))
COVER = {"en": "Cover", "es": "Portada"}
LETTER, A4_LAND = (612.0, 792.0), (841.9, 595.3)
LONG_TITLE = "Grapevine and La Viña Book Covers Game for District 12 Fall"

READY = """async () => {
  const st = document.querySelector('.gm-stage');
  for (let i = 0; i < 200 && !(st && st.querySelector('.gm-sheet')); i++) await new Promise((r) => setTimeout(r, 50));
  const imgs = [...document.querySelectorAll('.gm-stage img')];
  await Promise.all(imgs.map((i) => i.decode().catch(() => {})));
  return imgs.length;
}"""
SET = """async (s) => {
  const c = Alpine.$data(document.querySelector('.mtl-app'));
  for (const k of Object.keys(s)) c.set(k, s[k]);
  c.flushTyped();
  await new Promise((r) => setTimeout(r, 80));
  return { total: c.total(), info: JSON.parse(JSON.stringify(c.info())) };
}"""
PREVIEW = """() => {
  const sh = document.querySelector('.gm-stage .gm-sheet');
  const imgs = [...sh.querySelectorAll('img')];
  const body = sh.querySelector('.gm-sheet-body');
  return { kind: sh.dataset.kind, lang: sh.lang, alts: imgs.map((i) => i.alt), srcs: imgs.map((i) => i.getAttribute('src')),
           loaded: imgs.filter((i) => i.complete && i.naturalWidth > 0).length, n: imgs.length,
           list: sh.querySelectorAll('.mtl-list .mtl-entry').length, boxes: sh.querySelectorAll('.mtl-box').length,
           lines: sh.querySelectorAll('.mtl-write .mtl-line').length, over: body ? body.scrollHeight - body.clientHeight : 0,
           pager: document.querySelector('.gm-pager-n').textContent, line: document.querySelector('.gm-sheet-line').textContent,
           count: document.querySelector('#mtl-count-help').textContent };
}"""
# a Hard sheet's answer key in the preview: its titles, the lines to write on (none: the titles are there), the titles
# that stick out of their room
HARD_KEY = """() => {
  const sh = document.querySelector('.gm-stage .gm-sheet');
  const ans = [...sh.querySelectorAll('.mtl-ans')];
  return { kind: sh.dataset.kind, titles: ans.length, lines: sh.querySelectorAll('.mtl-line').length,
           over: ans.filter((a) => a.scrollHeight > a.clientHeight + 1).map((a) => a.textContent) };
}"""
# what went on paper, measured in print media: the pages, their kinds, what sticks out, the smallest words
PRINTED = """() => {
  const sheets = [...document.querySelectorAll('#mtl-print > .gm-sheet')];
  const over = [], small = [];
  let minPt = 99;
  for (const [i, sh] of sheets.entries()) {
    const b = sh.querySelector('.gm-sheet-body');
    if (b && b.scrollHeight > b.clientHeight + 1) over.push(i + ' body ' + sh.dataset.kind);
    if (sh.scrollHeight > sh.clientHeight + 1) over.push(i + ' page ' + sh.dataset.kind);
    for (const el of sh.querySelectorAll('*')) {
      const own = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
      if (!own || !el.getClientRects().length) continue;
      const pt = parseFloat(getComputedStyle(el).fontSize) * 72 / 96;
      if (pt < minPt) minPt = pt;
      if (pt < 6.95) small.push(el.className + ' ' + pt.toFixed(2));
      if (el.scrollWidth > el.clientWidth + 1 && getComputedStyle(el).overflow === 'hidden') over.push(i + ' text ' + el.className);
    }
  }
  return { n: sheets.length, kinds: sheets.map((s) => s.dataset.kind), over, small: small.slice(0, 8), minPt };
}"""


# the memory pages' cut lines that end outside their page's body (cut off at the foot)
CUTS = """() => {
  const out = [];
  for (const [i, sh] of [...document.querySelectorAll('#mtl-print > .gm-sheet.mtl-memory')].entries()) {
    const b = sh.querySelector('.gm-sheet-body').getBoundingClientRect();
    for (const c of sh.querySelectorAll('.gm-cut')) {
      const r = c.getBoundingClientRect();
      if (r.bottom > b.bottom + 1 || r.right > b.right + 1) out.push(i + ' ' + c.className + ' ' + Math.round(r.bottom - b.bottom));
    }
  }
  return out.slice(0, 6);
}"""


# memory cards whose head says far more than the core counted (its model patched): the builder's fitPage makes the
# cards smaller until the page's body fits — what sticks out after, the cards' size before and after
SQUEEZED = """async () => {
  const c = Alpine.$data(document.querySelector('.mtl-app')), T = window.GVTitles, page0 = T.page;
  c.set('format', 'memory'); c.set('title', ''); c.set('lang', 'en'); c.flushTyped();
  await new Promise((r) => setTimeout(r, 80));
  c.go(-999);
  const sheet = () => document.querySelector('.gm-stage .gm-sheet');
  const before = parseFloat(sheet().style.getPropertyValue('--card'));
  T.page = function () {
    const m = page0.apply(this, arguments);
    if (m && m.kind === 'memory') m.head.title += ' — ' + 'Fellowship of the Spirit '.repeat(12);
    return m;
  };
  try {
    c.drawNow();
    const sh = sheet(), b = sh.querySelector('.gm-sheet-body'), bottom = b.getBoundingClientRect().bottom;
    return { before, after: parseFloat(sh.style.getPropertyValue('--card')), over: b.scrollHeight - b.clientHeight,
             cutsOut: [...sh.querySelectorAll('.gm-cut')].filter((x) => x.getBoundingClientRect().bottom > bottom + 1).length,
             titlesOver: [...sh.querySelectorAll('.mtl-ctitle')].filter((x) => x.scrollHeight > x.clientHeight + 1).length };
  } finally {
    T.page = page0;
    c.drawNow();
  }
}"""


def pre(lang: str) -> str:
    return "es/" if lang == "es" else ""


def builder(ctx, lang: str, errors: list, path_suffix: str = ""):
    page = ctx.new_page()
    watch(page, errors, "/" + PATH[lang])
    answered(page.goto(url(PATH[lang] + path_suffix), wait_until="load", timeout=60_000), PATH[lang])
    page.wait_for_function("() => window.Alpine && document.querySelector('.mtl-app') && Alpine.$data(document.querySelector('.mtl-app')).ready",
                           timeout=20_000)
    page.evaluate(READY)
    return page


def print_now(page) -> dict:
    """"Print or save as PDF" with the print window stubbed: the state at window.print() (data-print, the pages, every
    picture decoded), then what print media shows and Chrome's PDF of it; then afterprint."""
    page.evaluate("""() => { window.__printed = []; window.print = () => {
      const imgs = [...document.querySelectorAll('#mtl-print img')];
      window.__printed.push({ attr: document.documentElement.getAttribute('data-print'),
        sheets: document.querySelectorAll('#mtl-print > .gm-sheet').length, imgs: imgs.length,
        decoded: imgs.filter((i) => i.complete && i.naturalWidth > 0).length,
        page: (document.getElementById('gm-page') || {}).textContent || '' }); }; }""")
    page.click(".gm-print-btn")
    page.wait_for_function("() => window.__printed.length > 0", timeout=30_000)
    at = page.evaluate("() => window.__printed[0]")
    page.emulate_media(media="print")
    try:
        got = page.evaluate(PRINTED)
        got["pdf"] = pdf_pages(page.pdf(prefer_css_page_size=True))
    finally:
        page.emulate_media(media="screen")
        page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
    got["at"] = at
    got["after"] = page.evaluate("""() => ({ attr: document.documentElement.getAttribute('data-print'),
      sheets: document.querySelectorAll('#mtl-print > .gm-sheet').length, busy: Alpine.$data(document.querySelector('.mtl-app')).busy })""")
    return got


class Builder(unittest.TestCase):
    def test_the_builder_in_both_languages_and_themes(self):
        for lang, theme in (("en", "light"), ("es", "dark")):
            with self.subTest(lang=lang, theme=theme):
                ctx = new_context(1440, 1000, lang=lang, theme=theme)
                errors: list[str] = []
                try:
                    page = builder(ctx, lang, errors)
                    p = page.evaluate(PREVIEW)
                    first = page.evaluate(SET, {})
                    self.assertTrue(first["info"]["ok"], first)
                    self.assertEqual(p["kind"], "sheet")
                    self.assertEqual(p["lang"], lang, "the sheet language starts as the page's")
                    k = first["info"]["k"]
                    self.assertEqual((p["n"], p["loaded"], p["boxes"], p["list"]), (k, k, k, k), "Easy: k covers, k titles")
                    self.assertEqual(p["alts"], [f"{COVER[lang]} {n}" for n in range(1, k + 1)], "never the title")
                    self.assertTrue(all("/assets/cache/shop/books/" in s for s in p["srcs"]))
                    self.assertLessEqual(p["over"], 1, "the sheet's body fits")
                    # the stores' chips: how many covers each has
                    chips = page.evaluate("() => [...document.querySelectorAll('#mtl-pubs-l + .gm-chips .gm-chip-n')].map((n) => +n.textContent)")
                    self.assertEqual(len(chips), 3)
                    self.assertTrue(all(n >= 6 for n in chips), chips)
                    self.assertEqual(max(chips), chips[2], "Both has the most")
                    # Medium: the list has more titles than covers (when the pool has them); Hard: no list, lines
                    med = page.evaluate(SET, {"level": "medium", "count": 9})
                    page.evaluate(READY)
                    p = page.evaluate(PREVIEW)
                    self.assertEqual(p["n"], 9)
                    self.assertEqual(p["list"], 9 + med["info"]["decoys"])
                    self.assertGreater(med["info"]["decoys"], 0)
                    page.evaluate(SET, {"level": "hard"})
                    page.evaluate(READY)
                    p = page.evaluate(PREVIEW)
                    self.assertEqual((p["list"], p["boxes"]), (0, 0))
                    self.assertGreaterEqual(p["lines"], 9)
                    # Hard's answer key: each title in its cover's room — no rule to write on under it (a title of three
                    # lines would be struck through), every title inside its room
                    page.evaluate(SET, {"key": True})
                    page.evaluate("() => Alpine.$data(document.querySelector('.mtl-app')).go(999)")
                    page.evaluate(READY)
                    key = page.evaluate(HARD_KEY)
                    self.assertEqual((key["kind"], key["titles"], key["lines"], key["over"]), ("key-sheet", 9, 0, []))
                    # the pager walks every page: the last is the answer key
                    plan = page.evaluate(SET, {"level": "easy", "format": "memory", "count": 16, "sheets": 2})
                    total = plan["total"]
                    self.assertEqual(total, plan["info"]["total"])
                    self.assertIn(str(total), page.inner_text(".gm-sheet-line"))
                    for _ in range(total - 1):
                        page.click(".gm-pg >> nth=1")
                    page.evaluate(READY)
                    p = page.evaluate(PREVIEW)
                    self.assertEqual(p["kind"], "key-cards")
                    self.assertTrue(p["pager"].startswith(re.sub(r"\{n\}.*", "", "Page {n}" if lang == "en" else "Página {n}")))
                    self.assertEqual(p["loaded"], p["n"])
                    # (at the last page: aria-disabled, never disabled — the keyboard's focus stays: Keyboard)
                    self.assertEqual(page.get_attribute(".gm-pg >> nth=1", "aria-disabled"), "true")
                    # a format change starts the pager again; a count past the books is said and capped
                    info = page.evaluate(SET, {"format": "show", "count": 60})
                    self.assertEqual(page.evaluate("() => Alpine.$data(document.querySelector('.mtl-app')).idx"), 0)
                    self.assertEqual(info["info"]["k"], info["info"]["have"])
                    self.assertIn(str(info["info"]["have"]), page.inner_text("#mtl-count-help"))
                    self.assertEqual(page.input_value("#mtl-count"), str(info["info"]["have"]))
                    # Medium with every La Viña book shown: no title is left to be an extra one (as many as the day's
                    # books leave) — the line says so, and the sheet's instructions are Easy's
                    info = page.evaluate(SET, {"format": "sheet", "pubs": "lv", "level": "medium", "count": 60})
                    page.evaluate(READY)
                    none = WORDS["titles.ui.decoys_none"][lang]
                    intro = page.inner_text(".gm-stage .gm-sheet-intro")
                    if info["info"]["decoys"] == 0:
                        self.assertIn(none, page.inner_text("#mtl-count-help"))
                        self.assertEqual(intro, WORDS["titles.sheet.intro_easy"][lang])
                    else:
                        self.assertNotIn(none, page.inner_text("#mtl-count-help"))
                        self.assertEqual(intro, WORDS["titles.sheet.intro_medium"][lang])
                    page.evaluate(SET, {"count": 6})
                    self.assertNotIn(none, page.inner_text("#mtl-count-help"), "6 covers: extra titles again")
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()


class Printing(unittest.TestCase):
    def test_print_a_sheet_memory_cards_and_show_cards(self):
        ctx = new_context(1280, 900, lang="en")
        errors: list[str] = []
        try:
            page = builder(ctx, "en", errors)
            cases = (
                ({"format": "sheet", "level": "medium", "count": 16, "sheets": 2, "key": True, "paper": "letter"}, LETTER,
                 ["sheet", "sheet", "key-sheet", "key-sheet"]),
                ({"format": "memory", "level": "easy", "count": 12, "sheets": 1, "key": True, "paper": "a4",
                  "orient": "landscape", "pubs": "both"}, A4_LAND, None),
                ({"format": "show", "level": "medium", "per": 2, "count": 6, "sheets": 1, "key": True, "paper": "letter",
                  "orient": "portrait", "ink": "bw", "lang": "es"}, LETTER, ["list-show", "show", "show", "show", "key-show"]),
            )
            for settings, size, kinds in cases:
                with self.subTest(format=settings["format"]):
                    plan = page.evaluate(SET, settings)
                    got = print_now(page)
                    total = plan["total"]
                    self.assertEqual(got["at"]["attr"], "missing-titles")
                    self.assertEqual(got["at"]["sheets"], total, "every page of the plan")
                    self.assertGreater(got["at"]["imgs"], 0)
                    self.assertEqual(got["at"]["decoded"], got["at"]["imgs"], "every cover decoded before print()")
                    self.assertIn("margin: 0", got["at"]["page"])
                    self.assertEqual(got["n"], total)
                    if kinds:
                        self.assertEqual(got["kinds"], kinds)
                    self.assertEqual(got["over"], [], "nothing sticks out of its page")
                    self.assertEqual(got["small"], [], "no word under 7 pt")
                    self.assertGreaterEqual(got["minPt"], 6.95)
                    self.assertEqual(len(got["pdf"]), total, "one page of paper a page")
                    for w, h in got["pdf"]:
                        self.assertAlmostEqual(w, size[0], delta=1.5)
                        self.assertAlmostEqual(h, size[1], delta=1.5)
                    self.assertEqual((got["after"]["attr"], got["after"]["sheets"], got["after"]["busy"]), (None, 0, False))
            # the browser's own Print: the same pages at once, and afterprint takes them away
            plan = page.evaluate(SET, {"format": "sheet", "level": "easy", "sheets": 3, "key": False, "lang": "en"})
            r = page.evaluate("""() => { window.dispatchEvent(new Event('beforeprint'));
              const n = document.querySelectorAll('#mtl-print > .gm-sheet').length, attr = document.documentElement.getAttribute('data-print');
              window.dispatchEvent(new Event('afterprint'));
              return { n, attr, after: document.querySelectorAll('#mtl-print > .gm-sheet').length }; }""")
            self.assertEqual(r, {"n": plan["total"], "attr": "missing-titles", "after": 0})
            self.assertEqual(plan["total"], 3)
            # memory cards under a title as long as the field allows, on a Spanish sheet (its head on two lines): on
            # Letter and A4, no page's body sticks out — the bottom row of cards and its cut line are on the paper
            for paper in ("letter", "a4"):
                with self.subTest(paper=paper, title="long"):
                    plan = page.evaluate(SET, {"format": "memory", "level": "medium", "pubs": "both", "count": 12, "key": False,
                                               "lang": "es", "paper": paper, "orient": "portrait", "title": LONG_TITLE})
                    page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
                    page.emulate_media(media="print")
                    try:
                        got = page.evaluate(PRINTED)
                        cuts = page.evaluate(CUTS)
                    finally:
                        page.emulate_media(media="screen")
                        page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
                    self.assertEqual(got["n"], plan["total"])
                    self.assertEqual(got["over"], [], "nothing sticks out of its page")
                    self.assertEqual(got["small"], [])
                    self.assertEqual(cuts, [], "every cut line inside its page's body")
            # the builder's own fit: a head that takes more lines than the core counted — the cards get smaller, the
            # bottom row and its cut line stay on the page
            r = page.evaluate(SQUEEZED)
            self.assertLess(r["after"], r["before"], "the cards made smaller")
            self.assertEqual((r["over"] <= 1, r["cutsOut"], r["titlesOver"]), (True, 0, 0), r)
            self.assertEqual(errors, [])
        finally:
            ctx.close()


STUCK_FOOT = """async () => {
  const aside = document.querySelector('.mtl-app .gm-aside');
  const top = parseFloat(getComputedStyle(aside).top) || 0;
  window.scrollTo(0, aside.getBoundingClientRect().top + window.scrollY - top + 40);
  await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  const f = document.querySelector('.gm-stage .gm-sheet-foot').getBoundingClientRect();
  return { bottom: f.bottom, vh: innerHeight, sticky: getComputedStyle(aside).position, at: aside.getBoundingClientRect().top, top };
}"""
FOCUSED = "(cls) => !!(document.activeElement && document.activeElement.classList.contains(cls))"


class Keyboard(unittest.TestCase):
    def test_the_stuck_preview_fits_the_window_and_limits_keep_the_focus(self):
        """Review of round 40: the preview, stuck beside the settings, ran past the window's bottom (its footer off
        screen: the column's own top was left out); a − / + or ‹ / › at its limit was disabled, so the keyboard's focus
        fell to the page."""
        for size in ((1280, 900), (1920, 1080)):
            ctx = new_context(*size)
            errors: list[str] = []
            try:
                page = builder(ctx, "en", errors)
                with self.subTest(size=size):
                    foot = page.evaluate(STUCK_FOOT)
                    self.assertEqual(foot["sticky"], "sticky")
                    self.assertAlmostEqual(foot["at"], foot["top"], delta=1, msg="the column is stuck")
                    self.assertLessEqual(foot["bottom"], foot["vh"] + 1, "the whole page, its footer too, in the window")
                if size == (1280, 900):
                    page.evaluate("() => window.scrollTo(0, 0)")
                    page.evaluate(SET, {"sheets": 2})
                    page.evaluate(READY)
                    less = page.locator("#mtl-sheets").locator("xpath=preceding-sibling::button")
                    less.focus()
                    page.keyboard.press("Enter")
                    page.evaluate(READY)
                    self.assertEqual(page.input_value("#mtl-sheets"), "1")
                    self.assertEqual(less.get_attribute("aria-disabled"), "true")
                    self.assertTrue(page.evaluate(FOCUSED, "gm-step"), "the focus stays on the button")
                    page.keyboard.press("Enter")
                    self.assertEqual(page.input_value("#mtl-sheets"), "1", "at its limit it does nothing")
                    total = page.evaluate("() => Alpine.$data(document.querySelector('.mtl-app')).total()")
                    nxt = page.locator(".gm-pager .gm-pg >> nth=1")
                    nxt.focus()
                    for _ in range(total):
                        page.keyboard.press("Enter")
                    page.evaluate(READY)
                    self.assertEqual(nxt.get_attribute("aria-disabled"), "true")
                    self.assertTrue(page.evaluate(FOCUSED, "gm-pg"), "the focus stays on the pager")
                    self.assertEqual(page.evaluate("() => Alpine.$data(document.querySelector('.mtl-app')).idx"), total - 1)
                self.assertEqual(errors, [])
            finally:
                ctx.close()


class Link(unittest.TestCase):
    def test_a_link_makes_the_same_pages_and_storage_may_throw(self):
        ctx = new_context(1280, 900, lang="es")
        errors: list[str] = []
        try:
            page = builder(ctx, "es", errors)
            page.evaluate(SET, {"pubs": "both", "count": 12, "level": "medium", "code": "K7Q2", "orient": "landscape"})
            page.evaluate(READY)
            want = page.evaluate(PREVIEW)
            page.click("button:has-text('Copiar un enlace')")
            page.wait_for_function("() => location.hash.length > 10", timeout=5_000)
            link = page.evaluate("() => location.hash")
            self.assertIn("code=K7Q2", link)
            self.assertIn("pubs=both", link)
            # another tab, its storage throwing on every use: the link alone makes the same pages
            ctx2 = new_context(1280, 900, lang="es")
            ctx2.add_init_script("""(() => { const boom = () => { throw new Error('storage blocked'); };
              try { Object.defineProperty(window, 'localStorage', { get: boom, configurable: true }); } catch (e) {} })();""")
            try:
                errors2: list[str] = []
                other = builder(ctx2, "es", errors2, link)
                got = other.evaluate(PREVIEW)
                self.assertEqual((got["srcs"], got["alts"], got["list"]), (want["srcs"], want["alts"], want["list"]))
                s = other.evaluate("() => JSON.parse(JSON.stringify(Alpine.$data(document.querySelector('.mtl-app')).s))")
                self.assertEqual((s["code"], s["pubs"], s["level"], s["orient"], s["count"]), ("K7Q2", "both", "medium", "landscape", 12))
                self.assertEqual(errors2, [])
            finally:
                ctx2.close()
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Phone(unittest.TestCase):
    def test_a_320px_phone_at_150_percent_text(self):
        problems = []
        for lang, prefs in (("en", {"text": 150}), ("es", {"text": 150, "spacing": "relaxed"})):
            ctx = new_context(320, 760, lang=lang, prefs=prefs)
            errors: list[str] = []
            try:
                page = builder(ctx, lang, errors)
                page.evaluate(SET, {"format": "memory"})
                page.wait_for_timeout(200)
                r = page.evaluate(SIDEWAYS)
                if r["moved"] > 0 or r["scrollWidth"] > r["width"]:
                    problems.append(f"{lang} {prefs}: scrolls {r['moved']}px sideways: {r['wide']}")
                box = page.evaluate("""() => { const st = document.querySelector('.gm-stage'), sh = st.querySelector('.gm-sheet');
                  const a = st.getBoundingClientRect(), b = sh.getBoundingClientRect();
                  return { inside: b.left >= a.left - 1 && b.right <= a.right + 1, h: Math.round(a.height), sh: Math.round(b.height) }; }""")
                if not box["inside"] or abs(box["h"] - box["sh"]) > 2:
                    problems.append(f"{lang}: the preview page is not inside its column: {box}")
                # no word broken in two: the builder's buttons (Copy a link: "configuración"), legends, labels, chips
                split = page.evaluate(SPLIT_WORDS, ".gm-actions, .gm-legend, .gm-label, .chip")
                if split:
                    problems.append(f"{lang} {prefs}: words broken in two: {sorted(set(split))}")
                problems += errors
            finally:
                ctx.close()
        self.assertEqual(problems, [])


class NoScript(unittest.TestCase):
    def test_the_sample_sheet_without_javascript(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, java_script_enabled=False,
                                               reduced_motion="reduce", service_workers="block",
                                               locale="es-US" if lang == "es" else "en-US")
                try:
                    page = ctx.new_page()
                    answered(page.goto(url(PATH[lang]), wait_until="load", timeout=60_000), PATH[lang])
                    self.assertTrue(page.locator(".gm-sample .gm-sheet").is_visible())
                    self.assertTrue(page.locator(".mtl-app").is_hidden())
                    data = json.loads(page.text_content("#mtl-data"))
                    store = "lv" if lang == "es" else "gv"
                    arts = {b["art"] for b in data["books"] if b["pub"] == store and b["art"]}
                    srcs = page.eval_on_selector_all(".gm-sample img", "(l) => l.map((i) => i.getAttribute('src'))")
                    self.assertEqual(len(srcs), 9)
                    self.assertTrue(all(re.sub(r"^/aagrapevine", "", s) in arts for s in srcs), "the page language's store")
                    page.wait_for_function("() => [...document.querySelectorAll('.gm-sample img')].every((i) => i.complete && i.naturalWidth > 0)",
                                           timeout=15_000)
                    self.assertEqual(len(pdf_pages(page.pdf(prefer_css_page_size=True))), 1, "it prints as it is, on one page")
                finally:
                    ctx.close()


if __name__ == "__main__":
    unittest.main()
