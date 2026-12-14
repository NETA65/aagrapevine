"""Round 46 · the Area's e-mails on /bulletin/ (#area-emails) in a real browser (tests/browser/__init__.py says how to run
these; the offline checks of the sync, the data and the built page: tests/test_r46_mail.py). The section is checked on
/bulletin/ and /es/bulletin/ built from e-mails of the test's own (fixture_pages: 13 e-mails, the second one "New" — the
day's build may have none yet), with config/site.yml's own sources.area_emails (its Subscribe button and archive link
when they are set; `show` before "Show all") — what the page made of them is read from the page itself, never from the
settings (the filter's own rules are tested offline: test_r46_mail Filter).

  * Keyboard   — from the Subscribe button, Tab goes through the e-mails in order (each link names its e-mail and says it
                 opens a new tab), then to "Show all N": Enter opens it and the next Tab is the first of the rest; Space
                 closes it again (the rest hidden), and every focused link shows its ring
  * WholeRow   — a click anywhere on a row (its day too) opens that e-mail in a new tab
  * Jump       — the hero's "The Area's e-mails" button brings the section (after every post) into view
  * Phone      — at 320 and 390 px with 150 % text nothing runs past the window, each row stays in the card, the
                 Subscribe button fits; on these narrow cards the arrows step aside for the words and each subject
                 then shows by itself that it is a link (the link colour, underlined — on a wide card it is plain ink
                 with its arrow); the archive link's arrow never sits alone on a line
  * Spanish    — the subjects lang="en", the line that says they are in English, the days in Spanish
  * Colours    — the day, the subject (on a wide card, and in the link colour on a narrow one) and the archive link
                 readable on the card (4.5:1) in the light and the dark theme
  * Paper      — in print the rows, without the Subscribe button and the "Show all" toggle; instead of the archive link
                 (no address on paper: the final review's UX-6) the section's own address to type in, and the words
                 to read them all and sign up there — on the screen none of it

    GV_BROWSER_SITE=_site python -m unittest browser.test_r46_mail -v     (from the tests folder)
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from browser.fixture_pages import build_pages, serving
from browser.test_site_in_browser import contrast, new_context, open_page, setUpModule, tearDownModule  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
WORDS = {k: v for f in ("committee.json", "common.json")
         for k, v in json.loads((ROOT / "src" / "_i18n" / f).read_text(encoding="utf-8")).items()}
EMAILS = {"updated": "2026-12-10T14:00:00Z", "fixture": False, "items": [
    {"id": f"mail:eepurl.com/e{i}", "date": f"2026-{12 - i // 4:02d}-{27 - i:02d}", "title": f"Notes and Notables 75-{44 - i}",
     "url": f"https://eepurl.com/e{i}", "first_seen": "2026-12-10T14:00:00Z", "is_new": i == 1} for i in range(13)]}
URLS = [it["url"] for it in EMAILS["items"]]
_PAGES: dict | None = None


# how many e-mails the section lists before "Show all" (config/site.yml's `show`, as the page took it)
FIRST = "() => document.querySelectorAll('#area-emails .cm-mail-card > .cm-mail-list > .cm-mail-row').length"
HAS = "(sel) => !!document.querySelector(sel)"
# the site's link colour as the card paints it (var(--c-gv) in the page's theme)
LINK_COLOUR = """() => { const e = document.createElement('i'); e.style.color = 'var(--c-gv)';
  document.querySelector('#area-emails .cm-mail-card').append(e); const v = getComputedStyle(e).color; e.remove(); return v; }"""


def pages(case: unittest.TestCase) -> dict:
    global _PAGES
    if _PAGES is None:
        _PAGES = build_pages(case, "bulletin.njk", ["/bulletin/", "/es/bulletin/"], db={"area_emails": EMAILS})
    return _PAGES


# the colour of a CSS colour value (oklch(), color-mix() …) as the screen paints it: [r, g, b]
PAINT = """(css) => { const c = document.createElement('canvas').getContext('2d'); c.fillStyle = '#000'; c.fillStyle = css;
  c.fillRect(0, 0, 1, 1); return [...c.getImageData(0, 0, 1, 1).data].slice(0, 3); }"""
ACTIVE = "() => { const a = document.activeElement; return a ? (a.getAttribute('href') || a.tagName) : null; }"


class Section(unittest.TestCase):
    def setUp(self):
        self.pages = pages(self)

    def open(self, ctx, lang: str = "en"):
        return open_page(ctx, ("es/" if lang == "es" else "") + "bulletin/")

    def test_keyboard(self):
        with serving(self.pages):
            ctx = new_context(1280, 900)
            try:
                page = self.open(ctx)
                n = page.evaluate(FIRST)
                self.assertGreaterEqual(n, 1)
                start = "#area-emails .cm-mail-sub" if page.evaluate(HAS, "#area-emails .cm-mail-sub") else "#area-emails-title"
                if start == "#area-emails-title":
                    page.evaluate("document.getElementById('area-emails-title').setAttribute('tabindex', '-1')")
                page.focus(start)
                seen = []
                for _ in range(n):
                    page.keyboard.press("Tab")
                    seen.append(page.evaluate(ACTIVE))
                    ring = page.evaluate("""() => { const s = getComputedStyle(document.activeElement);
                      return s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2 || s.boxShadow !== 'none'; }""")
                    self.assertTrue(ring, f"a focus ring on {seen[-1]}")
                self.assertEqual(seen, URLS[:n], "the e-mails in order")
                name = page.evaluate("document.activeElement.textContent.replace(/\\s+/g, ' ').trim()")
                self.assertEqual(name, f"Notes and Notables 75-{44 - n + 1} ({WORDS['common.external']['en']})")
                if n >= 13:
                    return
                page.keyboard.press("Tab")
                self.assertEqual(page.evaluate("document.activeElement.tagName"), "SUMMARY")
                self.assertIn(WORDS["committee.mail.show_all"]["en"].replace("{n}", "13"),
                              page.evaluate("document.activeElement.innerText"))
                page.keyboard.press("Enter")
                self.assertTrue(page.evaluate("document.querySelector('#area-emails details').open"))
                self.assertIn(WORDS["committee.mail.show_fewer"]["en"], page.evaluate("document.activeElement.innerText"))
                page.keyboard.press("Tab")
                self.assertEqual(page.evaluate(ACTIVE), URLS[n], "the first of the rest")
                page.keyboard.press("Shift+Tab")
                page.keyboard.press("Space")
                self.assertFalse(page.evaluate("document.querySelector('#area-emails details').open"))
                self.assertFalse(page.locator(f"#area-emails a[href='{URLS[n]}']").is_visible(), "the rest hidden again")
            finally:
                ctx.close()

    def test_the_whole_row_opens_the_email(self):
        with serving(self.pages):
            ctx = new_context(1280, 900)
            try:
                ctx.route("https://eepurl.com/**", lambda r: r.fulfill(status=200, content_type="text/html",
                                                                        body="<title>An e-mail</title>"))
                page = self.open(ctx)
                for i, part in ((2, ".cm-mail-date"), (3, ".cm-mail-ext")):
                    # (a mouse click where the part is drawn: the subject's link lies over the whole row on purpose)
                    el = page.locator(f"#area-emails .cm-mail-row >> nth={i}").locator(part)
                    el.scroll_into_view_if_needed()
                    box = el.bounding_box()
                    with ctx.expect_page() as pop:
                        page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                    self.assertEqual(pop.value.url, URLS[i], f"row {i}, clicked on its {part}")
                    pop.value.close()
                links = page.evaluate("""() => [...document.querySelectorAll('#area-emails .cm-mail-link')].map((a) =>
                  [a.target, a.rel])""")
                self.assertEqual({tuple(x) for x in links}, {("_blank", "noopener")})
            finally:
                ctx.close()

    def test_the_hero_jumps_there(self):
        with serving(self.pages):
            for width in (390, 1280):
                with self.subTest(width=width):
                    ctx = new_context(width, 800)
                    try:
                        page = self.open(ctx)
                        page.focus(".hero-actions a[href='#area-emails']")
                        page.keyboard.press("Enter")
                        page.wait_for_function("location.hash === '#area-emails'")
                        page.wait_for_timeout(800)              # (a smooth scroll, where the reader allows motion)
                        top = page.evaluate("document.getElementById('area-emails-title').getBoundingClientRect().top")
                        self.assertGreaterEqual(top, 0)
                        self.assertLess(top, 400, "the section's heading near the top of the window")
                    finally:
                        ctx.close()

    def test_phone_large_text(self):
        with serving(self.pages):
            for width in (320, 390):
                for lang in ("en", "es"):
                    with self.subTest(width=width, lang=lang):
                        ctx = new_context(width, 800, lang=lang, prefs={"text": "150"})
                        try:
                            page = self.open(ctx, lang)
                            page.evaluate("document.querySelector('#area-emails details') && (document.querySelector('#area-emails details').open = true)")
                            got = page.evaluate("""() => {
                              const card = document.querySelector('#area-emails .cm-mail-card').getBoundingClientRect();
                              const rows = [...document.querySelectorAll('#area-emails .cm-mail-row')].map((r) => r.getBoundingClientRect());
                              const sub = document.querySelector('#area-emails .cm-mail-sub');
                              const arrows = [...document.querySelectorAll('#area-emails .cm-mail-ext')].filter((a) => a.getBoundingClientRect().width > 0).length;
                              const link = getComputedStyle(document.querySelector('#area-emails .cm-mail-link'));
                              // the archive link's arrow on the line of its last word (never alone on a line)
                              const foot = document.querySelector('#area-emails .cm-mail-foot a > span:not(.sr-only)');
                              let alone = null;
                              if (foot) {
                                const walk = document.createTreeWalker(foot, NodeFilter.SHOW_TEXT); let words = null;
                                while (walk.nextNode()) if (walk.currentNode.textContent.trim()) words = walk.currentNode;
                                const end = words.textContent.trimEnd().length, r = document.createRange();
                                r.setStart(words, end - 1); r.setEnd(words, end);
                                const last = r.getBoundingClientRect(), arrow = foot.querySelector('svg').getBoundingClientRect();
                                const mid = arrow.top + arrow.height / 2;
                                alone = !(mid > last.top && mid < last.bottom);
                              }
                              return { sw: document.documentElement.scrollWidth, card: [card.left, card.right],
                                       out: rows.filter((r) => r.left < card.left - 0.5 || r.right > card.right + 0.5).length,
                                       sub: sub ? [sub.getBoundingClientRect().left, sub.getBoundingClientRect().right] : null, arrows, rows: rows.length,
                                       underline: link.textDecorationLine, color: link.color, alone }; }""")
                            self.assertLessEqual(got["sw"], width, "nothing runs past the window")
                            self.assertEqual(got["out"], 0)
                            self.assertEqual(got["rows"], 13)
                            if got["sub"]:
                                self.assertGreaterEqual(got["sub"][0], 0)
                                self.assertLessEqual(got["sub"][1], width)
                            if got["alone"] is not None:
                                self.assertFalse(got["alone"], "the archive link's arrow beside its last word")
                            # (at 150 % text each of these cards is narrower than 20rem: the arrows step aside, and
                            # the subjects show by themselves that they are links)
                            self.assertEqual(got["arrows"], 0, "the words take the row")
                            self.assertIn("underline", got["underline"], "a narrow card's subject is underlined")
                            self.assertEqual(got["color"], page.evaluate(LINK_COLOUR), "… in the link colour")
                        finally:
                            ctx.close()

    def test_a_wide_card_keeps_its_arrows(self):
        with serving(self.pages):
            ctx = new_context(1280, 900)
            try:
                page = self.open(ctx)
                got = page.evaluate("""() => ({
                  arrows: [...document.querySelectorAll('#area-emails .cm-mail-card > .cm-mail-list .cm-mail-ext')].filter((a) => a.getBoundingClientRect().width > 0).length,
                  underline: getComputedStyle(document.querySelector('#area-emails .cm-mail-link')).textDecorationLine })""")
                self.assertEqual(got["arrows"], page.evaluate(FIRST), "an arrow at the end of each row")
                self.assertEqual(got["underline"], "none", "the arrow is the cue: the subject in plain ink")
            finally:
                ctx.close()

    def test_spanish(self):
        with serving(self.pages):
            ctx = new_context(1280, 900, lang="es")
            try:
                page = self.open(ctx, "es")
                got = page.evaluate("""() => ({
                  langs: [...document.querySelectorAll('#area-emails .cm-mail-link > span:first-child')].map((s) => s.lang),
                  head: document.querySelector('#area-emails .section-head').innerText,
                  day: document.querySelector('#area-emails .cm-mail-date').innerText,
                  sr: document.querySelector('#area-emails .cm-mail-link .sr-only').textContent })""")
                self.assertEqual(set(got["langs"]), {"en"})
                self.assertEqual(len(got["langs"]), 13)
                self.assertIn(WORDS["committee.mail.in_english"]["es"], got["head"])
                self.assertEqual(got["day"], "27 dic 2026")
                self.assertEqual(got["sr"].strip(), f"({WORDS['common.external']['es']})")
            finally:
                ctx.close()

    def test_colours(self):
        with serving(self.pages):
            for theme in ("light", "dark"):
                with self.subTest(theme=theme):
                    ctx = new_context(1280, 900, theme=theme)
                    try:
                        page = self.open(ctx)
                        cols = page.evaluate("""(paint) => { const P = eval(paint), card = document.querySelector('#area-emails .cm-mail-card');
                          const bg = P(getComputedStyle(card).backgroundColor);
                          const fg = (sel) => { const e = document.querySelector(sel); return e ? P(getComputedStyle(e).color) : null; };
                          return { bg, date: fg('#area-emails .cm-mail-date'), title: fg('#area-emails .cm-mail-link'),
                                   foot: fg('#area-emails .cm-mail-foot a'), new: fg('#area-emails .badge-new') }; }""", PAINT)
                        for part in ("date", "title", "foot"):
                            if cols[part]:
                                self.assertGreaterEqual(contrast(cols[part], cols["bg"]), 4.5, f"{part} on the card ({theme})")
                    finally:
                        ctx.close()
                    # a narrow card (320 px): the subject in the link colour
                    ctx = new_context(320, 800, theme=theme)
                    try:
                        page = self.open(ctx)
                        cols = page.evaluate("""(paint) => { const P = eval(paint), card = document.querySelector('#area-emails .cm-mail-card');
                          const a = getComputedStyle(document.querySelector('#area-emails .cm-mail-link'));
                          return { bg: P(getComputedStyle(card).backgroundColor), title: P(a.color), line: a.textDecorationLine }; }""", PAINT)
                        self.assertIn("underline", cols["line"])
                        self.assertGreaterEqual(contrast(cols["title"], cols["bg"]), 4.5, f"a narrow card's subject ({theme})")
                    finally:
                        ctx.close()

    def test_on_paper(self):
        with serving(self.pages):
            ctx = new_context(1280, 900)
            try:
                page = self.open(ctx)
                page.emulate_media(media="print")
                SHOWN = """() => {
                  const shown = (sel) => { const e = document.querySelector(sel); return !!e && getComputedStyle(e).display !== 'none' && e.getClientRects().length > 0; };
                  const paper = document.querySelector('#area-emails .cm-mail-paper');
                  return { sub: shown('#area-emails .cm-mail-sub'), toggle: shown('#area-emails .cm-mail-toggle'),
                           row: shown('#area-emails .cm-mail-row'), title: shown('#area-emails-title'),
                           archive: shown('#area-emails .cm-mail-foot:not(.cm-mail-paper)'), paper: shown('#area-emails .cm-mail-paper'),
                           paperText: paper ? paper.textContent.replace(/\\s+/g, ' ').trim() : '' }; }"""
                got = page.evaluate(SHOWN)
                self.assertEqual((got["sub"], got["toggle"]), (False, False), "no screen controls on paper")
                self.assertTrue(got["row"] and got["title"])
                # no link that cannot be followed: the section's own address, to type in, and what is there
                self.assertFalse(got["archive"], "the archive link: no address on paper")
                self.assertTrue(got["paper"])
                has_sub = page.evaluate(HAS, "#area-emails .cm-mail-sub")
                words = WORDS["committee.mail.paper_sub" if has_sub else "committee.mail.paper"]["en"]
                where = page.evaluate("() => location.host + location.pathname")
                self.assertTrue(got["paperText"].startswith(words + " "), got["paperText"])
                addr = got["paperText"][len(words) + 1:]
                self.assertTrue(addr.endswith("bulletin/#area-emails") and "://" not in addr, addr)
                self.assertTrue(where.endswith(addr.split("/", 1)[1].removesuffix("#area-emails")), (where, addr))
                # on the screen: the archive link, never the paper's line
                page.emulate_media(media="screen")
                got = page.evaluate(SHOWN)
                self.assertFalse(got["paper"])
                if page.evaluate(HAS, "#area-emails .cm-mail-foot:not(.cm-mail-paper)"):
                    self.assertTrue(got["archive"])
            finally:
                ctx.close()


if __name__ == "__main__":
    unittest.main()
