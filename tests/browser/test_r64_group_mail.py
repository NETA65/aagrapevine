"""Round 64 · the committee's own e-mails on /bulletin/ (#committee-emails), right above the Area's, in a real browser
(tests/browser/__init__.py says how to run these; the filter, the built pages, What's New, the feeds and the search
offline: tests/test_r64_group_mail_pages.py; the Area's section: test_r46_mail.py). Checked on /bulletin/ and
/es/bulletin/ — and /stay-updated/, where the section's button goes — built from e-mails of the test's own (13 of the
committee's in a made-up group, the second one "New", and 3 of the Area's: fixture_pages) with config/site.yml's links,
the made-up group's address in place of the committee's and a made-up WhatsApp group in place of La Viña's.

  * Order      — on the screen the committee's e-mails end where the Area's begin, nothing between them, after every post;
                 the same card: the two as wide as each other, their dates and subjects in the same columns; their
                 headings told apart by the words and the colour over them, in both themes, readable (4.5:1)
  * Keyboard   — from the button (this tab: the e-mail-group card), Tab goes through the ten e-mails in order, each with its
                 ring, to "Show all 13": Enter opens it, the next Tab is the first of the rest; after the last one the
                 link to the group, then the Area's button — opening one list leaves the other as it was
  * WholeRow   — a click anywhere on a row (its day too) opens that e-mail in a new tab
  * Button     — "Get the committee's e-mails" opens /stay-updated/ at the e-mail group's card, in this tab: that card's
                 heading right under the site's bar on phones, at 150 % text and on a desktop — on /es/ too, where La Viña's
                 WhatsApp card comes first (never its button in the window on a phone); its "Past e-mails" comes back
                 to the list
  * Jump       — the hero's button brings the section's heading to the top of the window (never the Area's), on a phone and
                 a desktop
  * Phone      — 320 and 390 px at normal and 150 % text, English and Spanish: nothing runs past the window, the rows stay
                 in the card, the hero's three buttons whole and none over another; no line of the words over the
                 heading ends inside "E-mail"
  * Spanish    — the subjects lang="en", the line that says they are in English, Along the Vines marked English, the days in
                 Spanish
  * Colours    — the day, the subject and the link to the group readable on the card (4.5:1), light and dark
  * Paper      — the rows without the button and "Show all"; instead of the link to the group, the section's own address to
                 type in — each of the two sections its own

    GV_BROWSER_SITE=_site python -m unittest browser.test_r64_group_mail -v     (from the tests folder)
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

import yaml

from browser.fixture_pages import build_pages, serving
from browser.test_site_in_browser import S, contrast, new_context, open_page, setUpModule, tearDownModule  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
WORDS: dict = {}
for _f in sorted((ROOT / "src" / "_i18n").glob("*.json")):
    WORDS.update(json.loads(_f.read_text(encoding="utf-8")))
GROUP = "https://groups.google.com/g/made_up_group"
WHATSAPP = "https://chat.whatsapp.com/MadeUp"
OURS = [{"id": f"gmail-group:made_up_group/conv{i:02d}", "date": f"2026-{12 - i // 4:02d}-{27 - i:02d}",
         "sent": f"2026-{12 - i // 4:02d}-{27 - i:02d}T19:59:20Z",
         "title": f"Along the Vines: made-up e-mail {i}" + (" with a long subject, about the workshops, the digest and the "
                                                             "deadlines of the season" if i == 3 else ""),
         "url": f"{GROUP}/c/conv{i:02d}", "first_seen": "2026-12-27T22:00:00Z", "is_new": i == 1} for i in range(13)]
AREA = [{"id": f"mail:eepurl.com/e{i}", "date": f"2026-12-{17 - i:02d}", "title": f"Notes and Notables 75-{44 - i}",
         "url": f"https://eepurl.com/e{i}", "first_seen": "2026-12-17T14:00:00Z", "is_new": False} for i in range(3)]
URLS = [m["url"] for m in OURS]
SHOW = 10
_PAGES: dict | None = None

# the colour of a CSS colour value (oklch(), color-mix() …) as the screen paints it: [r, g, b]
PAINT = """(css) => { const c = document.createElement('canvas').getContext('2d'); c.fillStyle = '#000'; c.fillStyle = css;
  c.fillRect(0, 0, 1, 1); return [...c.getImageData(0, 0, 1, 1).data].slice(0, 3); }"""
ACTIVE = "() => { const a = document.activeElement; return a ? (a.getAttribute('href') || a.tagName) : null; }"
# the first colour that is not see-through behind an element (the page's own under a section without one)
BEHIND = """(e) => { for (let x = e; x; x = x.parentElement) { const b = getComputedStyle(x).backgroundColor;
  if (!/^rgba\\(.*, 0\\)$|^transparent$/.test(b)) return b; } return 'rgb(255, 255, 255)'; }"""


def t(key: str, lang: str = "en", **kw) -> str:
    s = WORDS[key][lang]
    for k, v in kw.items():
        s = s.replace("{" + k + "}", str(v))
    return s


def pages(case: unittest.TestCase) -> dict:
    global _PAGES
    if _PAGES is None:
        cfg = yaml.safe_load((ROOT / "config" / "site.yml").read_text(encoding="utf-8"))
        src = cfg.get("sources") or {}
        db = {n: {"updated": "2026-12-27T22:00:00Z", "fixture": False, "items": rows}
              for n, rows in (("group_emails", OURS), ("area_emails", AREA))}
        _PAGES = build_pages(case, "bulletin.njk,stay-updated.njk",
                             ["/bulletin/", "/es/bulletin/", "/stay-updated/", "/es/stay-updated/"], db=db,
                             site={"links": {**(cfg.get("links") or {}), "google_group": GROUP, "lv_whatsapp": WHATSAPP},
                                   "sources": {**src, "group_emails": {"read": True, "show": SHOW},
                                               "area_emails": {**(src.get("area_emails") or {}), "show": SHOW}}})
    return _PAGES


class Section(unittest.TestCase):
    def setUp(self):
        self.pages = pages(self)

    def open(self, ctx, lang: str = "en", path: str = "bulletin/"):
        return open_page(ctx, ("es/" if lang == "es" else "") + path)

    def test_just_above_the_areas_and_one_family(self):
        with serving(self.pages):
            for width in (1280, 390):
                for theme in ("light", "dark"):
                    with self.subTest(width=width, theme=theme):
                        ctx = new_context(width, 900, theme=theme)
                        try:
                            page = self.open(ctx)
                            got = page.evaluate("""([paint, behind]) => { const P = eval(paint), B = eval(behind);
                              const of = (id) => { const s = document.getElementById(id), q = (c) => s.querySelector(c);
                                const x = (e) => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right)]; };
                                const r = s.getBoundingClientRect(), brow = q('.eyebrow, [class*=eyebrow]') || q('.section-head p');
                                return { top: r.top + scrollY, bottom: r.bottom + scrollY, card: x(q('.cm-mail-card')), row: q('.cm-mail-row').getBoundingClientRect().height,
                                  day: x(q('.cm-mail-date'))[0], subject: x(q('.cm-mail-title'))[0], h: q('h2').innerText.trim(), size: getComputedStyle(q('h2')).fontSize,
                                  brow: brow.textContent.replace(/\\s+/g, ' ').trim(), color: P(getComputedStyle(brow).color), bg: P(B(brow)) }; };
                              const posts = [...document.querySelectorAll('.cm-ann')].map((e) => e.getBoundingClientRect().bottom + scrollY);
                              return { ours: of('committee-emails'), area: of('area-emails'), posts: Math.max(0, ...posts),
                                next: document.getElementById('committee-emails').nextElementSibling.id }; }""", [PAINT, BEHIND])
                            ours, area = got["ours"], got["area"]
                            self.assertEqual(got["next"], "area-emails", "the owner: \"just above area emails\"")
                            self.assertLess(got["posts"], ours["top"], "after every post")
                            self.assertLessEqual(ours["bottom"], area["top"] + 1)
                            self.assertLess(area["top"] - ours["bottom"], 60, "nothing between the two")
                            for part in ("card", "day", "subject", "size"):
                                self.assertEqual(ours[part], area[part], f"the same {part}")
                            self.assertEqual((ours["h"], area["h"]), (t("committee.group_mail.title"), t("committee.mail.title")))
                            self.assertEqual((ours["brow"].lower(), area["brow"].lower()),
                                             (t("committee.group_mail.eyebrow").lower(), t("committee.mail.eyebrow").lower()))
                            self.assertNotEqual(ours["color"], area["color"], "each its own colour")
                            for s in (ours, area):
                                self.assertGreaterEqual(contrast(s["color"], s["bg"]), 4.5, f'{s["brow"]} ({theme})')
                        finally:
                            ctx.close()

    def test_keyboard(self):
        with serving(self.pages):
            ctx = new_context(1280, 900)
            try:
                page = self.open(ctx)
                page.focus("#committee-emails .cm-mail-sub")
                self.assertTrue(page.evaluate(ACTIVE).endswith("/stay-updated/#group-email"))
                seen = []
                for _ in range(SHOW):
                    page.keyboard.press("Tab")
                    seen.append(page.evaluate(ACTIVE))
                    self.assertTrue(page.evaluate("""() => { const s = getComputedStyle(document.activeElement);
                      return s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2 || s.boxShadow !== 'none'; }"""),
                                    f"a focus ring on {seen[-1]}")
                self.assertEqual(seen, URLS[:SHOW], "the e-mails in order")
                self.assertEqual(page.evaluate("document.activeElement.textContent.replace(/\\s+/g, ' ').trim()"),
                                 f"{OURS[SHOW - 1]['title']} ({t('common.external')})")
                page.keyboard.press("Tab")
                self.assertIn(t("committee.mail.show_all", n=13), page.evaluate("document.activeElement.innerText"))
                page.keyboard.press("Enter")
                self.assertTrue(page.evaluate("document.querySelector('#committee-emails details').open"))
                self.assertIn(t("committee.mail.show_fewer"), page.evaluate("document.activeElement.innerText"))
                rest = []
                for _ in range(13 - SHOW):
                    page.keyboard.press("Tab")
                    rest.append(page.evaluate(ACTIVE))
                self.assertEqual(rest, URLS[SHOW:], "the rest")
                page.keyboard.press("Tab")
                self.assertEqual(page.evaluate(ACTIVE), GROUP, "the link to the group closes the card")
                page.keyboard.press("Tab")
                self.assertEqual(page.evaluate("document.activeElement.closest('section').id"), "area-emails", "then the Area's")
                self.assertEqual(page.locator("#area-emails .cm-mail-row").count(), 3)
            finally:
                ctx.close()

    def test_the_whole_row_opens_the_email(self):
        with serving(self.pages):
            ctx = new_context(1280, 900)
            try:
                ctx.route("https://groups.google.com/**", lambda r: r.fulfill(status=200, content_type="text/html",
                                                                               body="<title>An e-mail</title>"))
                page = self.open(ctx)
                for i, part in ((0, ".cm-mail-title"), (2, ".cm-mail-date"), (3, ".cm-mail-ext")):
                    # (a mouse click where the part is drawn: the subject's link lies over the whole row on purpose)
                    el = page.locator(f"#committee-emails .cm-mail-row >> nth={i}").locator(part)
                    el.scroll_into_view_if_needed()
                    box = el.bounding_box()
                    with ctx.expect_page() as pop:
                        page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                    self.assertEqual(pop.value.url, URLS[i], f"row {i}, clicked on its {part}")
                    pop.value.close()
                links = page.evaluate("() => [...document.querySelectorAll('#committee-emails .cm-mail-link')].map((a) => [a.target, a.rel])")
                self.assertEqual({tuple(x) for x in links}, {("_blank", "noopener")})
            finally:
                ctx.close()

    def test_the_button_opens_the_e_mail_groups_card(self):
        with serving(self.pages):
            for lang, width, height, size in (("en", 390, 844, ""), ("es", 390, 844, ""), ("es", 320, 640, ""), ("es", 390, 844, "150"),
                                              ("en", 1280, 900, ""), ("es", 1280, 900, "")):
                with self.subTest(lang=lang, width=width, text=size or "100"):
                    ctx = new_context(width, height, lang=lang, prefs={"text": size} if size else None)
                    try:
                        page = self.open(ctx, lang)
                        self.assertEqual(page.locator("#committee-emails .cm-mail-sub").inner_text().strip(),
                                         t("committee.group_mail.get", lang))
                        page.click("#committee-emails .cm-mail-sub")
                        page.wait_for_url("**/stay-updated/#group-email")
                        self.assertEqual(len(ctx.pages), 1, "this tab")
                        # the e-mail group's own heading right under the site's bar, whichever card is the page's first
                        page.wait_for_function("""() => { const bar = document.querySelector('header').getBoundingClientRect().bottom;
                          const y = document.querySelector('#group-email h3').getBoundingClientRect().top; return y >= bar && y < bar + 120; }""")
                        self.assertEqual(page.locator("#group-email h3").inner_text().strip(), t("stay.gg_title", lang))
                        self.assertTrue(page.locator(f"#group-email a[href='{GROUP}']").is_visible(), "the way in to the group")
                        if lang == "es" and width < 768:     # (from 768px the two cards stand side by side)
                            self.assertTrue(page.evaluate("""(url) => document.querySelector(`#groups a[href="${url}"]`).getBoundingClientRect().bottom
                              <= document.querySelector('header').getBoundingClientRect().bottom""", WHATSAPP), "the other group's button is above the window")
                        past = page.locator("#group-email a[href$='/bulletin/#committee-emails']")
                        self.assertIn(t("stay.area_past", lang), past.inner_text())
                        past.click()
                        page.wait_for_url(("**/es" if lang == "es" else "**") + "/bulletin/#committee-emails")
                        page.wait_for_function("() => { const y = document.getElementById('committee-emails-title').getBoundingClientRect().top; return y >= 0 && y < 400; }")
                    finally:
                        ctx.close()

    def test_the_hero_jumps_there(self):
        with serving(self.pages):
            for width in (390, 1280):
                with self.subTest(width=width):
                    ctx = new_context(width, 800)
                    try:
                        page = self.open(ctx)
                        hrefs = page.evaluate("() => [...document.querySelectorAll('.hero-actions a')].map((a) => a.getAttribute('href'))")
                        self.assertEqual(hrefs[-2:], ["#committee-emails", "#area-emails"])
                        page.focus(".hero-actions a[href='#committee-emails']")
                        page.keyboard.press("Enter")
                        page.wait_for_function("() => { const y = document.getElementById('committee-emails-title').getBoundingClientRect().top; return y >= 0 && y < 400; }")
                        self.assertEqual(page.evaluate("location.hash"), "#committee-emails")
                        # below the site's bar, whose foot would otherwise cover it
                        bar = page.evaluate("() => { const h = document.querySelector('header'); return h ? h.getBoundingClientRect().bottom : 0; }")
                        self.assertGreaterEqual(page.evaluate("document.getElementById('committee-emails-title').getBoundingClientRect().top"), bar)
                    finally:
                        ctx.close()

    def test_phone_and_larger_text(self):
        with serving(self.pages):
            for width in (320, 390):
                for lang in ("en", "es"):
                    for size in ("", "150"):
                        with self.subTest(width=width, lang=lang, text=size or "100"):
                            ctx = new_context(width, 800, lang=lang, prefs={"text": size} if size else None)
                            try:
                                page = self.open(ctx, lang)
                                page.evaluate("document.querySelector('#committee-emails details').open = true")
                                got = page.evaluate("""() => { const box = (e) => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
                                  const s = document.getElementById('committee-emails'), lines = [];
                                  // the lines of the words over the heading: where one ends inside "E-mail"
                                  const brow = s.querySelector('.cm-mail-glue'), r = document.createRange(); r.selectNodeContents(brow);
                                  return { sw: document.documentElement.scrollWidth, card: box(s.querySelector('.cm-mail-card')),
                                    rows: [...s.querySelectorAll('.cm-mail-row')].map(box), sub: box(s.querySelector('.cm-mail-sub')),
                                    foot: box(s.querySelector('.cm-mail-foot a')), glue: brow.textContent, glued: r.getClientRects().length,
                                    hero: [...document.querySelectorAll('.hero-actions a')].map((a) => [...box(a), a.scrollWidth - a.clientWidth]) }; }""")
                                self.assertLessEqual(got["sw"], width, "nothing runs past the window")
                                self.assertEqual(len(got["rows"]), 13)
                                for x0, _, x1, _ in got["rows"] + [got["foot"]]:
                                    self.assertGreaterEqual(x0, got["card"][0] - 0.5)
                                    self.assertLessEqual(x1, got["card"][2] + 0.5)
                                for x0, _, x1, _ in [got["sub"]] + [h[:4] for h in got["hero"]]:
                                    self.assertGreaterEqual(x0, 0)
                                    self.assertLessEqual(x1, width)
                                self.assertEqual(len(got["hero"]), 3)
                                for a, b in ((0, 1), (0, 2), (1, 2)):
                                    p, q = got["hero"][a], got["hero"][b]
                                    self.assertFalse(p[0] < q[2] and q[0] < p[2] and p[1] < q[3] and q[1] < p[3], f"buttons {a} and {b} apart")
                                self.assertTrue(all(h[4] <= 0 for h in got["hero"]), "each button's words inside it")
                                if lang == "en":
                                    self.assertEqual((got["glue"], got["glued"]), ("E-mail", 1), "never \"E-\" at a line's end")
                            finally:
                                ctx.close()

    def test_spanish(self):
        with serving(self.pages):
            ctx = new_context(1280, 900, lang="es")
            try:
                page = self.open(ctx, "es")
                got = page.evaluate("""() => { const s = document.getElementById('committee-emails'); return {
                  langs: [...s.querySelectorAll('.cm-mail-link > span:first-child')].map((e) => e.lang),
                  head: s.querySelector('.section-head').innerText.replace(/\\s+/g, ' '),
                  marked: [...s.querySelectorAll('.section-head [lang=en]')].map((e) => e.textContent),
                  day: s.querySelector('.cm-mail-date').innerText, foot: s.querySelector('.cm-mail-foot a').innerText.replace(/\\s+/g, ' ').trim(),
                  sr: s.querySelector('.cm-mail-link .sr-only').textContent.trim() }; }""")
                self.assertEqual(got["langs"], ["en"] * 13)
                self.assertIn(t("committee.group_mail.title", "es"), got["head"])
                self.assertIn(t("committee.group_mail.sub", "es", name="Along the Vines"), got["head"])
                self.assertIn(t("committee.group_mail.in_english", "es"), got["head"])
                self.assertEqual(got["marked"], ["Along the Vines"])
                self.assertEqual(got["day"], "27 dic 2026")
                self.assertTrue(got["foot"].startswith(t("committee.group_mail.archive", "es")), got["foot"])
                self.assertEqual(got["sr"], f"({t('common.external', 'es')})")
            finally:
                ctx.close()

    def test_colours(self):
        with serving(self.pages):
            for theme in ("light", "dark"):
                for width in (1280, 320):            # (a narrow card's subject takes the link colour)
                    with self.subTest(theme=theme, width=width):
                        ctx = new_context(width, 900, theme=theme)
                        try:
                            page = self.open(ctx)
                            cols = page.evaluate("""(paint) => { const P = eval(paint), s = document.getElementById('committee-emails');
                              const fg = (sel) => P(getComputedStyle(s.querySelector(sel)).color);
                              return { bg: P(getComputedStyle(s.querySelector('.cm-mail-card')).backgroundColor), day: fg('.cm-mail-date'),
                                       subject: fg('.cm-mail-link'), foot: fg('.cm-mail-foot a'), toggle: fg('.cm-mail-toggle') }; }""", PAINT)
                            for part in ("day", "subject", "foot", "toggle"):
                                self.assertGreaterEqual(contrast(cols[part], cols["bg"]), 4.5, f"{part} on the card")
                        finally:
                            ctx.close()

    def test_on_paper(self):
        with serving(self.pages):
            for lang in ("en", "es"):
                with self.subTest(lang=lang):
                    ctx = new_context(1280, 900, lang=lang)
                    try:
                        page = self.open(ctx, lang)
                        seen = """() => Object.fromEntries(['committee-emails', 'area-emails'].map((id) => {
                          const s = document.getElementById(id), shown = (c) => [...s.querySelectorAll(c)].filter((e) => e.getClientRects().length > 0).length;
                          return [id, { rows: shown('.cm-mail-row'), sub: shown('.cm-mail-sub'), toggle: shown('.cm-mail-toggle'),
                            link: shown('.cm-mail-foot:not(.cm-mail-paper)'), paper: shown('.cm-mail-paper'), title: shown('h2'),
                            addr: s.querySelector('.cm-mail-paper [translate=no]').textContent,
                            words: s.querySelector('.cm-mail-paper').textContent.replace(/\\s+/g, ' ').trim() }]; }))"""
                        page.emulate_media(media="print")
                        got = page.evaluate(seen)
                        ours = got["committee-emails"]
                        self.assertEqual((ours["title"], ours["rows"], ours["paper"]), (1, SHOW, 1))
                        self.assertEqual((ours["sub"], ours["toggle"], ours["link"]), (0, 0, 0), "nothing to press on paper")
                        self.assertTrue(ours["words"].startswith(t("committee.mail.paper_sub", lang) + " "), ours["words"])
                        for sid in ("committee-emails", "area-emails"):
                            self.assertRegex(got[sid]["addr"], rf"^[^:]+/{'es/' if lang == 'es' else ''}bulletin/#{sid}$", "each its own")
                        page.emulate_media(media="screen")
                        ours = page.evaluate(seen)["committee-emails"]
                        self.assertEqual((ours["paper"], ours["link"], ours["sub"], ours["toggle"]), (0, 1, 1, 1))
                    finally:
                        ctx.close()


if __name__ == "__main__":
    unittest.main()
