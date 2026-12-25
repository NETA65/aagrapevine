"""Round 46 · our listing in OIAA's meeting directory on /meetings/ and /es/meetings/, in a real browser
(tests/browser/__init__.py says how to run these; the site server, the browser and the helpers are
test_site_in_browser.py's; the setting, the words and the built page on settings of its own: tests/test_r46_oiaa.py).
The Online Intergroup of Alcoholics Anonymous (aa-intergroup.org) lists our two monthly online meetings in ONE listing;
config/site.yml meeting.oiaa_listing is its address, linked at the foot of both meetings' "How to join" card
(src/pages/meetings.njk oiaaLine).

  * Keyboard — in each card the link is in the Tab order: Shift+Tab from it goes back to whatever control comes
               before it (worked out by the browser, never named here: which one that is depends on the settings — a
               Zoom ID adds "Join by phone", a Grapevine Meeting in another room drops "Our committee meeting ↑"), and
               Tab from there lands on it again, with the site's focus ring; that ring stays clear of the sentence
               above the link — with a mouse (the link inline), at high contrast (a wider ring) and on a phone-sized
               window (the link 44 px tall); a screen reader hears where it goes and that it opens a new tab ("See our
               listing on OIAA (opens a new tab)" / "Ver nuestra página en OIAA (en inglés) (abre una pestaña
               nueva)").
  * Phone    — 320 px at 150 % text (light and dark) and 390 px at 100 %, in both languages: nothing past the window
               sideways, the line inside its card, the link at least 44 px tall, and its ↗ right after its last word, on
               that word's line (never alone on the next line, never at the card's far edge).
  * Paper    — the listing's address, hidden on screen, shows on its own line under the link in print media (to type
               in: a printed link cannot be followed), inside the card; at about a Letter or A4 page's width the whole
               address on one line, and where it must wrap, only after a "/" — never at one of its own hyphens
               ("…la-via-" / "committee/" reads as a word split on paper).

Nothing here depends on the address itself or on the meetings' other settings (a room, a Zoom ID, the Grapevine Meeting
turned off: then only the committee meeting's card has the line): a build whose settings have no listing
(meeting.oiaa_listing empty) skips.

    GV_BROWSER_SITE=_site python -m unittest browser.test_r46_oiaa -v     (from the tests folder)
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from browser.test_site_in_browser import S, new_context, open_page, setUpModule, tearDownModule  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
I18N = {**json.loads((ROOT / "src" / "_i18n" / "committee.json").read_text(encoding="utf-8")),
        **json.loads((ROOT / "src" / "_i18n" / "common.json").read_text(encoding="utf-8"))}
# the two "How to join" cards: the committee meeting's (always on the page) and the Grapevine Meeting's (only while
# that meeting has its section: its recurring_events entry on, with a date to come)
CARDS = (".cm-join", ".cm-series-join")


def path(lang: str) -> str:
    return ("es/" if lang == "es" else "") + "meetings/"


def label(lang: str) -> str:
    return I18N["committee.meeting.oiaa_link"][lang]


# Keyboard: after Shift+Tab from a card's OIAA link — focus moved, to a control before the link in the page
BACK = r"""([sel, label]) => {
  const a = [...document.querySelector(sel).querySelectorAll('a')].find((x) => x.textContent.includes(label));
  const f = document.activeElement;
  return { moved: !!f && f !== a && f !== document.body, what: f ? f.outerHTML.slice(0, 120) : '',
           before: !!f && !!(a.compareDocumentPosition(f) & Node.DOCUMENT_POSITION_PRECEDING) };
}"""
# the line's sentence: the block in the link's line that names OIAA and is not the link's own
SENTENCE = r"""(a) => [...a.closest('p').querySelectorAll('span')].find((x) => !x.contains(a) && !a.contains(x)
  && getComputedStyle(x).display === 'block' && x.textContent.includes('OIAA'))"""
# Keyboard: the focused element — this card's OIAA link? — its ring, and where the ring's top edge is against the
# bottom of the sentence above the link
FOCUSED = r"""([sel, label]) => {
  const a = document.activeElement, s = getComputedStyle(a), card = document.querySelector(sel);
  const ours = card.contains(a) && a.tagName === 'A' && a.textContent.includes(label);
  const sentence = ours ? (""" + SENTENCE + r""")(a) : null;
  const icon = a.querySelector('svg');
  const top = Math.min(a.getBoundingClientRect().top, icon ? icon.getBoundingClientRect().top : Infinity);
  const ring = parseFloat(s.outlineWidth) + parseFloat(s.outlineOffset);
  return { ours, text: a.textContent.replace(/\s+/g, ' ').trim(), target: a.target, visible: a.matches(':focus-visible'),
           outline: s.outlineStyle, width: parseFloat(s.outlineWidth), ringTop: top - ring,
           sentence: sentence ? sentence.textContent : '', sentenceBottom: sentence ? sentence.getBoundingClientRect().bottom : 0 };
}"""

# each card's OIAA link (by its words: the address is the settings'), what the layout checks need, in one go
MEASURE = r"""([cards, label]) => cards.filter((sel) => document.querySelector(sel)).map((sel) => {
  const card = document.querySelector(sel);
  const a = [...card.querySelectorAll('a')].find((x) => x.textContent.includes(label));
  if (!a) return { sel, missing: true };
  const R = (e) => e.getBoundingClientRect();
  const words = a.querySelector('span'), icon = words.querySelector('svg');
  const range = document.createRange();
  range.selectNodeContents(words.firstChild);
  const lines = [...range.getClientRects()].filter((r) => r.width > 0);
  const last = lines[lines.length - 1];
  const line = a.closest('p'), c = R(card), p = R(line), i = R(icon), l = R(a);
  return { sel, href: a.href, linkH: l.height, cardR: c.right, cardL: c.left, lineR: p.right, lineL: p.left,
           iconL: i.left, iconR: i.right, iconT: i.top, iconB: i.bottom, lastR: last.right, lastT: last.top, lastB: last.bottom,
           lines: lines.length };
})"""


# Paper: each card's printed address (in the link's line, outside the link, the first element with the listing's host
# name) — shown?, where, its "/"-ended pieces
PRINTED = r"""(label) => [...document.querySelectorAll('.cm-join, .cm-series-join')].map((card) => {
  const a = [...card.querySelectorAll('a')].find((x) => x.textContent.includes(label));
  const s = [...a.closest('p').querySelectorAll('span')].find((x) => !x.contains(a) && !a.contains(x) && x.textContent.includes(a.hostname));
  const cs = getComputedStyle(s);
  const R = (e) => e.getBoundingClientRect();
  const lh = parseFloat(cs.lineHeight) || 1.4 * parseFloat(cs.fontSize);
  return { card: card.className.split(' ')[0], display: cs.display, text: s.textContent, href: a.href, lh,
           top: R(s).top, right: R(s).right, width: R(s).width, linkBottom: R(a).bottom, cardR: R(card).right,
           pieces: [...s.children].map((x) => ({ text: x.textContent, top: R(x).top, h: R(x).height, w: R(x).width })) };
})"""


class OiaaLink(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        built = (S["site"] / "meetings" / "index.html").read_text(encoding="utf-8")
        if label("en") not in built:
            raise unittest.SkipTest("this build lists no OIAA listing (config/site.yml meeting.oiaa_listing is empty)")

    def test_keyboard_and_screen_reader(self):
        # with a mouse (1280 px: the link inline in its sentence's box), at high contrast (a 4 px ring, 3 px out) and
        # on a phone-sized window (390 px: tap-link, 44 px tall)
        for lang in ("en", "es"):
            for width, prefs in ((1280, None), (1280, {"contrast": "high"}), (390, None)):
                ctx = new_context(width, 900, lang=lang, prefs=prefs)
                errors: list[str] = []
                try:
                    page = open_page(ctx, path(lang), errors)
                    name = f'{label(lang)} ({I18N["common.external"][lang]})'
                    cards = [c for c in CARDS if page.locator(c).count()]
                    self.assertIn(".cm-join", cards)
                    self.assertEqual(page.get_by_role("link", name=name, exact=True).count(), len(cards), name)
                    for card in cards:
                        with self.subTest(lang=lang, width=width, prefs=prefs, card=card):
                            page.locator(card).get_by_role("link", name=name, exact=True).focus()
                            page.keyboard.press("Shift+Tab")
                            back = page.evaluate(BACK, [card, label(lang)])
                            self.assertTrue(back["moved"], back)
                            self.assertTrue(back["before"], back)
                            page.keyboard.press("Tab")
                            got = page.evaluate(FOCUSED, [card, label(lang)])
                            self.assertTrue(got["ours"], got)
                            self.assertIn(label(lang), got["text"])
                            self.assertEqual(got["target"], "_blank")
                            self.assertTrue(got["visible"], "the keyboard's focus ring")
                            self.assertNotEqual(got["outline"], "none")
                            self.assertGreaterEqual(got["width"], 2)
                            # the ring clear of the sentence above (its last line's letters)
                            self.assertIn("OIAA", got["sentence"])
                            self.assertGreaterEqual(got["ringTop"], got["sentenceBottom"] - 0.5, got)
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()

    def test_on_a_phone(self):
        for lang in ("en", "es"):
            for width, text, theme in ((320, "150", "light"), (320, "150", "dark"), (390, "100", "light")):
                ctx = new_context(width, 800, lang=lang, theme=theme, prefs={"text": text})
                try:
                    page = open_page(ctx, path(lang))
                    with self.subTest(lang=lang, width=width, text=text, theme=theme):
                        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),
                                             page.evaluate("document.documentElement.clientWidth"), "nothing sideways")
                        for m in page.evaluate(MEASURE, [list(CARDS), label(lang)]):
                            self.assertNotIn("missing", m, m["sel"])
                            self.assertLessEqual(m["lineR"], m["cardR"] + 0.5, m)
                            self.assertGreaterEqual(m["lineL"], m["cardL"] - 0.5, m)
                            self.assertGreaterEqual(m["linkH"], 43.5, "a 44 px tap target")
                            # the ↗ right after the last word, on its line
                            self.assertGreaterEqual(m["iconL"], m["lastR"] - 1, m)
                            self.assertLess(m["iconL"] - m["lastR"], 12, m)
                            self.assertLess(m["iconT"], m["lastB"], m)
                            self.assertGreater(m["iconB"], m["lastT"], m)
                            self.assertLessEqual(m["iconR"], m["cardR"], m)
                finally:
                    ctx.close()

    def test_on_paper_the_address(self):
        # 740 / 700 px: about a Letter / an A4 page's width less Chrome's default margins; 420 px: narrow enough that our
        # listing's whole address cannot fit one line, wide enough for each of its "/"-ended pieces
        for width in (740, 700, 420):
            ctx = new_context(width, 900)
            try:
                page = open_page(ctx, path("en"))
                for m in page.evaluate(PRINTED, label("en")):
                    self.assertEqual(m["display"], "none", "on screen: the link is enough")
                page.emulate_media(media="print")
                for m in page.evaluate(PRINTED, label("en")):
                    with self.subTest(width=width, card=m["card"]):
                        self.assertEqual(m["display"], "block")
                        self.assertEqual(m["text"], m["href"].removeprefix("https://"))
                        self.assertGreaterEqual(m["top"], m["linkBottom"] - 0.5, "on its own line, under the link")
                        self.assertLessEqual(m["right"], m["cardR"] + 0.5, m)
                        texts = [x["text"] for x in m["pieces"]]
                        self.assertEqual("".join(texts), m["text"])
                        self.assertTrue(all(t.endswith("/") for t in texts[:-1]), texts)
                        # a piece that fits the line is never broken: a line breaks only after a "/"
                        for x in m["pieces"]:
                            if x["w"] <= m["width"]:
                                self.assertLess(x["h"], 1.5 * m["lh"], (x, m["lh"]))
                        # the whole address on one line when it fits one
                        if sum(x["w"] for x in m["pieces"]) <= m["width"]:
                            self.assertLess(max(x["top"] for x in m["pieces"]) - min(x["top"] for x in m["pieces"]), 1, m)
                        elif width == 420:
                            self.assertGreater(len({round(x["top"]) for x in m["pieces"]}), 1, "it wraps here")
            finally:
                ctx.close()
