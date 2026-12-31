"""Round 47 · "Print / save" on each bulletin post, and the Bulletin on paper, in a real browser (tests/browser/__init__.py
says how to run these; the site server, the browser and the helpers are test_site_in_browser.py's). The owner: "also add
a print save function to the md bulletins i have" — a button on every post that prints that post alone.

/bulletin/ and /es/bulletin/ are built from posts of the test's own (fixture_pages; tests/fixtures/bulletin_print: a
committee post — pinned, with an end day 40 days from today and its own Spanish —, a Drive .md post machine-translated on
/es/, a Drive PDF with "Open the document"), the rest of the page as the day's build has it (the Area's e-mails …).
Printed by Chrome itself: page.pdf is its "Save as PDF" — it fires beforeprint and afterprint as the print window does —,
and window.print() is a stand-in that does nothing (the print window being page.pdf right after it); every page is read
back with pypdfium2.

  * OnePost     — the button, then the print: only that post on paper — its title, none of the other posts', the hero,
                  the Area's e-mails, the members' help or a button's words —, its head (the committee's name, the site's
                  address, "Bulletin" and the post's own address) and its QR code (the code qrSvg draws for its address);
                  1–2 Letter or A4 pages for the workshop post, its text across the sheet (to ~0.3in of the right
                  margin: not the screen's 72ch), the footer's notice once, on the last; no heading at the foot of a
                  page. After it (afterprint): the page whole again, its title back, the focus on the button. English
                  and Spanish, light and dark. A title with "$$" or "$&" (a price): the PDF's name as written.
  * PostEnd     — the footer's notice at the end of the post's text (annNotice's box, the site footer off the sheet):
                  never alone on the last sheet — the workshop post, English and Spanish, Letter and A4, 100–150 % text —
                  and at the paper's margin, as the text; a space above the text grown until the notice goes to the
                  next sheet: the post's last lines go with it (the PDF post: "Open the document"'s address), and with
                  the box's "avoid" off it goes alone (the check can tell)
  * NotStuck    — Ctrl+P after the button's print prints the whole page; with no afterprint (a browser that never says
                  it) the next key puts everything back and the focus on the button, and a second print (a second
                  "beforeprint") is the whole page; another post's button meanwhile prints that post, and the focus
                  stays on it; where a focus() inside "afterprint" does not take (Firefox 162), the button still gets
                  it a moment later, and a focus the reader moved meanwhile stays theirs
  * WholePage   — Ctrl+P alone: every post one after the other, each with its own address, no QR code, no button's
                  words, the notice once; no heading (a post's title, a section's, the Area's e-mails') at a page's foot
  * MailAddress — the Area's e-mails' address to type in never alone at the top of a sheet: the card alone on paper, a
                  space above its rows grown until the address goes to the next sheet — it takes the last row with it
                  ("Show all" closed and opened); with the rules undone it would not
  * Paper       — the links' short addresses after their words (no tracking; in square brackets for a link inside
                  parentheses, never "(…))"), "Open the document"'s address, the
                  "Auto-translated" note beside the date on /es/, white paper with dark ink in dark mode
  * Buttons     — 320 and 390 px at 150 % text, English and Spanish: the three buttons inside the bar, nothing sideways;
                  a desktop's panel: Print / save bordered like Copy link; its name holds its words; no JavaScript: no
                  button
  * Screen      — the paper's parts never on a screen (phone and desktop, light and dark)

Offline twin: tests/test_r47_bulletin.py (the address rules, the QR code, the template, the rules, the script).

    GV_BROWSER_SITE=_site python -m unittest browser.test_r47_bulletin -v     (from the tests folder)
"""
from __future__ import annotations

import io
import json
import re
import unicodedata
import unittest
from datetime import date, timedelta
from pathlib import Path

from PIL import ImageStat

from browser.fixture_pages import build_pages, serving
from browser.test_site_in_browser import S, new_context, open_page, setUpModule, tearDownModule  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
I18N: dict = {}
for _f in sorted((ROOT / "src" / "_i18n").glob("*.json")):
    I18N.update(json.loads(_f.read_text(encoding="utf-8")))
FIX = json.loads((ROOT / "tests" / "fixtures" / "bulletin_print" / "announcements.json").read_text(encoding="utf-8"))
ANCHORS = ["2026-12-01-test-spring-writing-workshop", "ann-drive-1test-md-carry-0000000000000",
           "ann-drive-1test-pdf-flyer-000000000000"]
_PAGES: dict | None = None
_QR: dict = {}


def t(key: str, lang: str) -> str:
    return I18N[key][lang]


def posts() -> dict:
    """The fixture, its committee post ending 40 days from today (a build drops a post whose end day is over)."""
    doc = json.loads(json.dumps(FIX))
    doc["items"][0]["extra"]["expires"] = (date.today() + timedelta(days=40)).isoformat()
    return doc


def pages(case: unittest.TestCase) -> dict:
    global _PAGES
    if _PAGES is None:
        _PAGES = build_pages(case, "bulletin.njk", ["/bulletin/", "/es/bulletin/"], db={"announcements": posts()})
    return _PAGES


def squash(s: str) -> str:
    """Words without their spaces, lower case, ligatures as letters; a hyphen the PDF's text keeps as U+FFFE at a line's
    end ("free-shipping-" / "and") a hyphen again."""
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", (s or "").replace("￾", "-").replace("­", ""))).lower()


def read_pdf(data: bytes) -> list[dict]:
    """Each page: its size, its text, its last line of text (by place: a PDF's text comes in the order it was painted),
    where its text ends on the right (points) and, for page 1, a small grey picture of it."""
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(io.BytesIO(data))
    out = []
    for i in range(len(pdf)):
        pg = pdf[i]
        tp = pg.get_textpage()
        chars = []
        for c in range(tp.count_chars()):
            ch = tp.get_text_range(c, 1)
            if ch.strip():
                left, bottom, right, top = tp.get_charbox(c)
                chars.append((ch, left, bottom, right, top))
        low = min(chars, key=lambda c: c[2], default=None)
        line = sorted((c for c in chars if low and c[2] < low[4] - 0.5 and c[4] > low[2]), key=lambda c: c[1])
        out.append({"size": pg.get_size(), "text": tp.get_text_range(), "last_line": "".join(c[0] for c in line),
                    "right": max((c[3] for c in chars), default=0.0),
                    "bitmap": pg.render(scale=0.25).to_pil().convert("L") if i == 0 else None})
    return out


# Chrome's "Default" margins (about 0.4in) where a page sets none
MARGIN = 0.4


def pdf_bytes(page, paper: str = "Letter") -> bytes:
    return page.pdf(format=paper, prefer_css_page_size=True, margin={k: f"{MARGIN}in" for k in ("top", "right", "bottom", "left")})


def print_pdf(page, paper: str = "Letter") -> list[dict]:
    return read_pdf(pdf_bytes(page, paper))


# the notice at the end of a post printed alone (committee.js annNotice's copy) in a colour of its own — colour only:
# the sheets are the same —, so each character of the PDF says whether it is the notice's
NOTICE_MARK = "@media print { .cm-ann-notice, .cm-ann-notice * { color: rgb(7, 8, 9) !important; } }"


def notice_sheets(data: bytes) -> list[dict]:
    """Each page: the notice's characters and the others' (ch, left, bottom, right, top), by the notice's colour."""
    import ctypes
    import pypdfium2 as pdfium
    import pypdfium2.raw as raw
    pdf = pdfium.PdfDocument(io.BytesIO(data))
    r, g, b, a = (ctypes.c_uint() for _ in range(4))
    out = []
    for i in range(len(pdf)):
        tp = pdf[i].get_textpage()
        page = {"notice": [], "rest": []}
        for c in range(tp.count_chars()):
            ch = tp.get_text_range(c, 1)
            if not ch.strip():
                continue
            raw.FPDFText_GetFillColor(tp.raw, c, ctypes.byref(r), ctypes.byref(g), ctypes.byref(b), ctypes.byref(a))
            page["notice" if (r.value, g.value, b.value) == (7, 8, 9) else "rest"].append((ch, *tp.get_charbox(c)))
        out.append(page)
    return out


# window.print() as a stand-in: the print window is page.pdf right after it (its own beforeprint and afterprint)
QUIET_PRINT = "() => { window.__printed = 0; window.print = function () { window.__printed++; }; }"
# …and one that says "beforeprint" at once, as a browser's own window.print() does, but never "afterprint"
SAYS_BEFORE = "() => { window.__printed = 0; window.print = function () { window.__printed++; window.dispatchEvent(new Event('beforeprint')); }; }"
STATE = """() => ({ print: document.documentElement.getAttribute('data-print'), title: document.title,
  printing: [...document.querySelectorAll('.cm-ann-printing')].map((li) => li.querySelector('article').id),
  focus: document.activeElement && document.activeElement.getAttribute('data-ann-print') })"""
HEADS = r"""() => [...document.querySelectorAll('.cm-ann-main > h2, .cm-md :is(h3, h4, h5, h6), #committee-emails-title, #area-emails-title')]
  .map((e) => e.textContent.replace(/#\s*$/, '').replace(/\s+/g, ' ').trim())"""


def heading_at_foot(last_line: str, heads: list[str]) -> list[str]:
    """The headings a page's last line is (the whole of one, or 8 letters or more of one: a title on two lines)."""
    last = squash(last_line)
    return [h for h in heads if last and (last == squash(h) or (len(last) >= 8 and last in squash(h)))]


class Base(unittest.TestCase):
    def setUp(self):
        self.pages = pages(self)

    def open(self, ctx, lang: str = "en"):
        return open_page(ctx, ("es/" if lang == "es" else "") + "bulletin/")

    def press(self, page, anchor: str):
        """The post's button, and wait for its window.print() (the stand-in's count)."""
        page.evaluate("() => { window.__printed = 0; }")
        page.locator(f'[data-ann-print="{anchor}"]').click()
        page.wait_for_function("() => window.__printed > 0")

    def title_of(self, page, anchor: str) -> str:
        return page.evaluate("(a) => document.getElementById(a + '-h').textContent.replace(/#\\s*$/, '').replace(/\\s+/g, ' ').trim()", anchor)

    def qr_for(self, address: str) -> str:
        """The path qrSvg draws for an address (the build's own QR code)."""
        if address not in _QR:
            from nodejs import run_js
            svg = run_js(self, "out(filters.qrSvg(input));", data=address)
            _QR[address] = re.search(r'<path fill="#000000" d="([^"]+)"', svg).group(1)
        return _QR[address]


class OnePost(Base):
    CASES = [("en", "light", "Letter"), ("es", "dark", "A4"), ("en", "dark", "A4"), ("es", "light", "Letter")]

    def test_that_post_alone(self):
        with serving(self.pages):
            for lang, theme, paper in self.CASES:
                with self.subTest(lang=lang, theme=theme, paper=paper):
                    ctx = new_context(1280, 900, lang=lang, theme=theme)
                    try:
                        page = self.open(ctx, lang)
                        titles = [self.title_of(page, a) for a in ANCHORS]
                        heads = page.evaluate(HEADS)
                        before = page.evaluate(STATE)
                        page.evaluate(QUIET_PRINT)
                        self.press(page, ANCHORS[0])
                        state = page.evaluate(STATE)
                        self.assertEqual(state["print"], "ann")
                        self.assertEqual(state["printing"], [ANCHORS[0]])
                        self.assertEqual(state["title"], t("committee.ann.print_doc", lang).replace("{title}", titles[0]),
                                         "the name Save as PDF offers")
                        info = page.evaluate("""(a) => { const art = document.getElementById(a);
                          const svg = art.querySelector('.cm-ann-qr > svg'), at = location.href.split('#')[0] + '#' + a;
                          return { at, path: svg && svg.querySelector('path').getAttribute('d'), n: art.querySelectorAll('.cm-ann-qr > svg').length,
                                   site: art.querySelector('.cm-ann-brand-site').textContent, where: art.querySelector('.cm-ann-where-addr').textContent }; }""",
                                             ANCHORS[0])
                        self.assertEqual(info["n"], 1, "its QR code drawn")
                        # (the address the page knows itself by on this server, as the build wrote it: its site's address)
                        built = page.evaluate("() => document.querySelector('[data-copy]').getAttribute('data-copy').split('#')[0]")
                        self.assertEqual(info["path"], self.qr_for(built + "#" + ANCHORS[0]), "the code of the post's own address")
                        page.evaluate("() => document.activeElement.blur()")      # (Safari never focuses a clicked button)
                        sheets = print_pdf(page, paper)
                        after = page.evaluate(STATE)
                    finally:
                        ctx.close()
                    every = squash(" ".join(p["text"] for p in sheets))
                    self.assertIn(squash(titles[0]), every)
                    for other in titles[1:]:
                        self.assertNotIn(squash(other), every, "only that post")
                    # (the buttons: their words that no post says — "Share" may well be in a post's text)
                    for key in ("committee.ann.hero_sub", "committee.mail.title", "committee.ann.how_title", "common.copy_link",
                                "committee.ann.print", "committee.ann.pinned"):
                        self.assertNotIn(squash(t(key, lang)), every, key)
                    first = squash(sheets[0]["text"])
                    for words in (t("site.tagline", lang), info["site"], t("nav.bulletin", lang), info["where"]):
                        self.assertIn(squash(words), first, words)
                    self.assertIn(1, (len(sheets), len(sheets) - 1), f"{len(sheets)} pages")
                    # the text across the sheet: its longest lines end near the right margin (0.4in), not ~0.6in short
                    # of it as the screen's 72ch measure left them (points: 72 an inch)
                    w = sheets[0]["size"][0]
                    self.assertLess((w - 0.4 * 72 - sheets[0]["right"]) / 72, 0.3, "the text's right edge, inches from the margin")
                    notice = squash(t("footer.reprints", lang))[:60]
                    self.assertIn(notice, squash(sheets[-1]["text"]))
                    self.assertEqual(every.count(notice), 1, "the notice once")
                    for i, p in enumerate(sheets[:-1]):
                        self.assertEqual(heading_at_foot(p["last_line"], heads), [], (i + 1, p["last_line"]))
                    if theme == "dark":
                        img = sheets[0]["bitmap"]
                        self.assertGreater(img.getpixel((2, 2)), 245)
                        self.assertGreater(ImageStat.Stat(img).mean[0], 215, "white paper, dark ink")
                    # afterwards: as it was, and the focus back on the button
                    self.assertEqual(after["print"], None)
                    self.assertEqual(after["printing"], [])
                    self.assertEqual(after["title"], before["title"])
                    self.assertEqual(after["focus"], ANCHORS[0])

    def test_its_pictures_are_in_first(self):
        """A picture in the post (lazy, never scrolled to: Safari and Firefox print such a one blank) is asked for and in
        when window.print() is called — the button waits for it."""
        with serving(self.pages):
            ctx = new_context(390, 700)
            try:
                page = self.open(ctx)
                before = page.evaluate("() => { const i = document.querySelector('#%s .cm-md img'); return [i.getAttribute('loading'), i.complete]; }" % ANCHORS[1])
                page.evaluate("""() => { window.__printed = 0; window.print = function () {
                  const i = document.querySelector('#%s .cm-md img');
                  window.__pic = [i.getAttribute('loading'), i.complete && i.naturalWidth > 0]; window.__printed++; }; }""" % ANCHORS[1])
                self.press(page, ANCHORS[1])
                at_print = page.evaluate("() => window.__pic")
                sheets = page.pdf(format="Letter")
            finally:
                ctx.close()
            self.assertEqual(before[0], "lazy")
            self.assertEqual(at_print, ["eager", True])
            import pypdfium2 as pdfium
            import pypdfium2.raw as raw
            pdf = pdfium.PdfDocument(io.BytesIO(sheets))
            pics = sum(len(list(pdf[i].get_objects(filter=(raw.FPDF_PAGEOBJ_IMAGE,), max_depth=4))) for i in range(len(pdf)))
            self.assertGreaterEqual(pics, 2, "the committee's logo in the head, and the post's picture")

    def test_a_price_in_the_title(self):
        """The name "Save as PDF" offers keeps a title's "$$" and "$&" as written (replace() would read them as patterns:
        "$ off, and {title} more")."""
        name = "Gift subscriptions: $$ off, and $& more"
        with serving(self.pages):
            ctx = new_context(1280, 900)
            try:
                page = self.open(ctx)
                page.evaluate("([a, n]) => { document.querySelector('#' + a + '-h a').firstChild.nodeValue = n; }", [ANCHORS[2], name])
                page.evaluate(QUIET_PRINT)
                self.press(page, ANCHORS[2])
                title = page.evaluate(STATE)["title"]
            finally:
                ctx.close()
            self.assertEqual(title, t("committee.ann.print_doc", "en").replace("{title}", name))

    def test_each_post_prints_alone(self):
        with serving(self.pages):
            ctx = new_context(390, 800)
            try:
                page = self.open(ctx)
                titles = [self.title_of(page, a) for a in ANCHORS]
                page.evaluate(QUIET_PRINT)
                for i, a in enumerate(ANCHORS):
                    with self.subTest(post=a):
                        self.press(page, a)
                        every = squash(" ".join(p["text"] for p in print_pdf(page)))
                        for j, other in enumerate(titles):
                            (self.assertIn if i == j else self.assertNotIn)(squash(other), every)
            finally:
                ctx.close()


class NotStuck(Base):
    def test_ctrl_p_after_the_button_prints_the_whole_page(self):
        with serving(self.pages):
            ctx = new_context(1280, 900)
            try:
                page = self.open(ctx)
                titles = [self.title_of(page, a) for a in ANCHORS]
                page.evaluate(QUIET_PRINT)
                self.press(page, ANCHORS[1])
                one = squash(" ".join(p["text"] for p in print_pdf(page)))
                whole = squash(" ".join(p["text"] for p in print_pdf(page)))     # (Ctrl+P: page.pdf alone)
            finally:
                ctx.close()
            self.assertNotIn(squash(titles[0]), one)
            for title in titles:
                self.assertIn(squash(title), whole)

    def test_no_afterprint(self):
        """A browser that never says "afterprint": the next key puts the page back (and Ctrl+P's own key does, before
        the whole page prints); a browser's second "beforeprint" is a new print — the whole page."""
        with serving(self.pages):
            ctx = new_context(1280, 900)
            try:
                page = self.open(ctx)
                titles = [self.title_of(page, a) for a in ANCHORS]
                page.evaluate(SAYS_BEFORE)
                self.press(page, ANCHORS[2])
                page.wait_for_timeout(150)                                     # (window.print() has returned)
                self.assertEqual(page.evaluate(STATE)["print"], "ann", "kept while the print window may be open")
                page.evaluate("() => document.activeElement.blur()")
                page.keyboard.press("Shift")
                state = page.evaluate(STATE)
                self.assertEqual((state["print"], state["printing"]), (None, []))
                self.assertEqual(state["focus"], ANCHORS[2], "the focus back on the button")
                # again, and this time a second print without a key between: the browser's own beforeprint
                self.press(page, ANCHORS[2])
                page.wait_for_timeout(150)
                whole = squash(" ".join(p["text"] for p in print_pdf(page)))
                self.assertEqual(page.evaluate(STATE)["print"], None)
            finally:
                ctx.close()
            for title in titles:
                self.assertIn(squash(title), whole)

    def test_focus_where_afterprint_cannot_give_it(self):
        """Firefox (162, printing a post clicked without its focus — a script's click, a Mac's) ignores a focus() made
        inside "afterprint" itself: here such an afterprint (focus() does nothing while it runs). The page is back at
        once, the button gets the focus a moment later — and where the reader moved the focus meanwhile, it stays theirs."""
        with serving(self.pages):
            ctx = new_context(1280, 900)
            try:
                page = self.open(ctx)
                page.evaluate(QUIET_PRINT)
                got = []
                for moved in (False, True):
                    self.press(page, ANCHORS[1])
                    page.evaluate("() => document.activeElement.blur()")
                    # (the state read at once, in the same task: the second try is due a moment later)
                    now = page.evaluate("""(moved) => { const real = HTMLElement.prototype.focus;
                      HTMLElement.prototype.focus = function () {};
                      try { window.dispatchEvent(new Event('afterprint')); } finally { HTMLElement.prototype.focus = real; }
                      const now = (%s)();
                      if (moved) document.querySelector('#%s .cm-ann-copy').focus();
                      return now; }""" % (STATE, ANCHORS[1]), moved)
                    page.wait_for_timeout(120)
                    later = page.evaluate("() => [document.activeElement.getAttribute('data-ann-print'), document.activeElement.classList.contains('cm-ann-copy')]")
                    got.append((now, later))
            finally:
                ctx.close()
            (now, later), (now2, later2) = got
            self.assertEqual((now["print"], now["printing"]), (None, []), "the page back at once")
            self.assertIsNone(now["focus"], "(the focus() inside afterprint did not take — as in Firefox)")
            self.assertEqual(later, [ANCHORS[1], False], "then the focus on the button")
            self.assertEqual(later2, [None, True], "a focus moved meanwhile stays where the reader put it")

    def test_another_post_meanwhile(self):
        with serving(self.pages):
            ctx = new_context(1280, 900)
            try:
                page = self.open(ctx)
                titles = [self.title_of(page, a) for a in ANCHORS]
                page.evaluate(SAYS_BEFORE)
                self.press(page, ANCHORS[0])
                page.wait_for_timeout(150)
                # (a pointer's press on the second button ends the first job — the fallback — before its click starts
                # its own; the focus is the new button's)
                page.evaluate(QUIET_PRINT)
                self.press(page, ANCHORS[1])
                state = page.evaluate(STATE)
                self.assertEqual(state["printing"], [ANCHORS[1]])
                self.assertEqual(state["focus"], ANCHORS[1])
                every = squash(" ".join(p["text"] for p in print_pdf(page)))
            finally:
                ctx.close()
            self.assertIn(squash(titles[1]), every)
            self.assertNotIn(squash(titles[0]), every)


class WholePage(Base):
    def test_ctrl_p(self):
        with serving(self.pages):
            for lang, paper in (("en", "Letter"), ("es", "A4")):
                with self.subTest(lang=lang, paper=paper):
                    ctx = new_context(1280, 900, lang=lang)
                    try:
                        page = self.open(ctx, lang)
                        titles = [self.title_of(page, a) for a in ANCHORS]
                        heads = page.evaluate(HEADS)
                        wheres = page.evaluate("() => [...document.querySelectorAll('.cm-ann-where-addr')].map((e) => e.textContent)")
                        mails = page.evaluate("() => ['committee', 'area'].filter((k) => document.getElementById(k + '-emails-title'))")
                        sheets = print_pdf(page, paper)
                        qr = page.evaluate("() => document.querySelectorAll('.cm-ann-qr > svg').length")
                    finally:
                        ctx.close()
                    every = squash(" ".join(p["text"] for p in sheets))
                    at = [every.index(squash(x)) for x in titles]
                    self.assertEqual(at, sorted(at), "every post, one after the other")
                    for w in wheres:
                        self.assertIn(squash(w), every, "each with its own address")
                    # then the e-mails: the committee's own (round 64), then the Area's (each by its title's place)
                    for k in mails:
                        words = t({"committee": "committee.group_mail.title", "area": "committee.mail.title"}[k], lang)
                        at.append(every.find(squash(words), at[-1]))
                        self.assertGreater(at[-1], 0, f"then {words}")
                    for key in ("common.copy_link", "committee.ann.print", "committee.ann.how_title"):
                        self.assertNotIn(squash(t(key, lang)), every, key)
                    self.assertNotIn(squash(t("site.tagline", lang)), every, "the one-post head stays off a whole page")
                    self.assertEqual(qr, 0, "no QR code drawn without the button")
                    notice = squash(t("footer.reprints", lang))[:60]
                    self.assertEqual(every.count(notice), 1)
                    for i, p in enumerate(sheets[:-1]):
                        self.assertEqual(heading_at_foot(p["last_line"], heads), [], (i + 1, p["last_line"]))


# the page each part is on: the e-mails' address to type in, and the last e-mail row over it
# (its day and its whole subject: many subjects begin alike — "Notes and Notables 75-3…"; a row inside a closed "Show
# all" is not on paper, nor on the screen, though Chrome gives it boxes)
MAIL_ROW = """() => { const r = [...document.querySelectorAll('#area-emails .cm-mail-row')].filter((r) => !r.closest('details:not([open])')).pop();
  return r.querySelector('.cm-mail-date').textContent + r.querySelector('.cm-mail-link > span').textContent; }"""
# round 47's rules for it undone (a closed "Show all" back on paper, the address free to start a sheet)
MAIL_RULES_OFF = """@media print { .cm-mail-more:not([open]) { display: block !important; }
  .cm-mail-card > .cm-mail-paper { break-before: auto !important; break-inside: auto !important; } }"""


class MailAddress(Base):
    def test_never_alone_on_a_sheet(self):
        """The Area's e-mails' address to type in ("Read them all …: …/bulletin/#area-emails") never starts a sheet alone —
        round 47's review found it alone on page 6 of the English Bulletin on Letter. Only the e-mails' card on paper, at
        the top of the sheet, and a space inside it above its rows, grown until the address goes to the next sheet (to
        2px): there it takes the last row with it — "Show all" closed and opened. With the rules undone it goes alone
        there (so the check can tell)."""
        with serving(self.pages):
            ctx = new_context(1280, 900)
            try:
                page = self.open(ctx)
                if not page.evaluate("() => !!document.querySelector('#area-emails .cm-mail-row')"):
                    self.skipTest("no Area e-mails in the day's data")
                page.add_style_tag(content="""@media print {
                  body > :not(main), main > :not(#area-emails), #area-emails > :not(.cm-mail-card) { display: none !important; }
                  #area-emails { margin: 0 !important; padding: 0 !important; }
                  .cm-mail-card::before { content: ""; display: block; height: var(--gv-gap, 0px); } }""")
                foot = squash(page.evaluate("() => document.querySelector('#area-emails .cm-mail-paper').textContent"))[:30]

                def where(gap: int, last: str) -> tuple[int, int]:
                    page.evaluate("(g) => document.documentElement.style.setProperty('--gv-gap', g + 'px')", gap)
                    texts = [squash(p["text"]) for p in print_pdf(page)]
                    return (next(i for i, x in enumerate(texts) if foot in x), next(i for i, x in enumerate(texts) if last in x))

                def first_move(last: str) -> tuple[int, int, int]:
                    """The smallest space (to 2px) that takes the address to the next sheet, and where both are then."""
                    start = where(0, last)[0]
                    lo, hi = 0, 1200                       # (more than a Letter sheet's height: it has moved by then)
                    while hi - lo > 2:
                        mid = (lo + hi) // 2
                        if where(mid, last)[0] > start:
                            hi = mid
                        else:
                            lo = mid
                    return (hi, *where(hi, last))

                got = {}
                for opened in (False, True):
                    page.evaluate("(o) => { const d = document.querySelector('#area-emails .cm-mail-more'); if (d) d.open = o; }", opened)
                    got[opened] = first_move(squash(page.evaluate(MAIL_ROW)))
                page.evaluate("() => { const d = document.querySelector('#area-emails .cm-mail-more'); if (d) d.open = false; }")
                page.add_style_tag(content=MAIL_RULES_OFF)
                got["off"] = first_move(squash(page.evaluate(MAIL_ROW)))
            finally:
                ctx.close()
            for opened in (False, True):
                with self.subTest(show_all=opened):
                    gap, f, r = got[opened]
                    self.assertEqual(f, r, f"moved {gap}px down: the address took the last row with it")
            gap, f, r = got["off"]
            self.assertEqual(f, r + 1, f"(without the rules the address goes alone, {gap}px down: the check can tell)")


class PostEnd(Base):
    """The notice at the end of a post printed alone is the post's own last lines (committee.js annNotice: a box at the
    end of the post's text — with "Open the document"'s address when the post has one —, "break-before: avoid" on it):
    never alone on a last sheet, and lined up with the text. The round-47 review: as the site footer under the post it
    went alone onto the last sheet in 6 of 32 prints of the owner's two posts (Letter/A4, 100–150 % text) and 11 of 32
    of this fixture's — the workshop post at plain 100 % on Letter —, and started 0.25in to the right of the text."""

    def press_and_print(self, page, anchor: str, paper: str) -> list[dict]:
        self.press(page, anchor)
        return notice_sheets(pdf_bytes(page, paper))

    def test_never_alone_on_the_last_sheet(self):
        with serving(self.pages):
            for lang in ("en", "es"):
                for text in (None, "115", "130", "150"):
                    ctx = new_context(1280, 900, lang=lang, prefs={"text": text} if text else None)
                    try:
                        page = self.open(ctx, lang)
                        page.evaluate(QUIET_PRINT)
                        page.add_style_tag(content=NOTICE_MARK)
                        for paper in ("Letter", "A4"):
                            with self.subTest(lang=lang, text=text or "100", paper=paper):
                                sheets = self.press_and_print(page, ANCHORS[0], paper)
                                self.assertEqual([i for i, p in enumerate(sheets) if p["notice"]], [len(sheets) - 1],
                                                 "the notice on the last sheet only")
                                last = sheets[-1]
                                self.assertGreater(len(last["rest"]), 40, f"the post's last lines with it ({len(sheets)} sheets)")
                                # lined up with the text, at the paper's margin (it was 0.25in to the right)
                                self.assertLess(abs(min(c[1] for c in last["notice"]) - MARGIN * 72), 3)
                    finally:
                        ctx.close()

    def test_it_takes_the_last_lines_with_it(self):
        """A space at the top of the post's text, grown until the notice goes on to the next sheet (to 2px): there that
        sheet holds the post's own last lines too — the workshop post (its text), the PDF post (its one line of text
        stays with its title: "Open the document"'s address goes with the notice). With the box's "avoid" off the
        workshop post's notice goes alone (so the check can tell)."""
        gap_rule = "@media print { .cm-ann-printing .cm-ann-main > .cm-md::before { content: ''; display: block; height: var(--gv-gap, 0px); } }"
        with serving(self.pages):
            ctx = new_context(1280, 900)
            try:
                page = self.open(ctx)
                page.evaluate(QUIET_PRINT)
                page.add_style_tag(content=NOTICE_MARK + gap_rule)

                def where(anchor: str, paper: str, gap: int) -> tuple[int, int]:
                    """(the notice's sheet, how many characters of the post that sheet holds)"""
                    page.evaluate("(g) => document.documentElement.style.setProperty('--gv-gap', g + 'px')", gap)
                    sheets = self.press_and_print(page, anchor, paper)
                    at = next(i for i, p in enumerate(sheets) if p["notice"])
                    return at, len(sheets[at]["rest"])

                def first_move(anchor: str, paper: str) -> tuple[int, int, int]:
                    start = where(anchor, paper, 0)[0]
                    lo, hi = 0, 1200                      # (more than a Letter sheet's height: it has moved by then)
                    while hi - lo > 2:
                        mid = (lo + hi) // 2
                        if where(anchor, paper, mid)[0] > start:
                            hi = mid
                        else:
                            lo = mid
                    return (hi, *where(anchor, paper, hi))

                got = {name: first_move(anchor, paper) for name, anchor, paper in
                       (("workshop", ANCHORS[0], "Letter"), ("pdf", ANCHORS[2], "A4"))}
                doc = squash(page.evaluate("(a) => document.querySelector('#' + a + ' .cm-ann-more-paper').textContent", ANCHORS[2]))
                page.evaluate("(g) => document.documentElement.style.setProperty('--gv-gap', g + 'px')", got["pdf"][0])
                self.press(page, ANCHORS[2])
                pdf_sheet = squash(print_pdf(page, "A4")[got["pdf"][1]]["text"])
                page.add_style_tag(content="@media print { .cm-ann-printing .cm-ann-end { break-before: auto !important; } }")
                got["off"] = first_move(ANCHORS[0], "Letter")
            finally:
                ctx.close()
            for name in ("workshop", "pdf"):
                with self.subTest(post=name):
                    gap, at, rest = got[name]
                    self.assertGreater(rest, 40, f"moved {gap}px down: the notice took the post's last lines with it")
            self.assertIn(doc[:40], pdf_sheet, "the PDF post: the document's address with the notice")
            gap, at, rest = got["off"]
            self.assertEqual(rest, 0, f"(with the box's avoid off the notice goes alone, {gap}px down: the check can tell)")


class Paper(Base):
    def test_the_addresses_on_paper(self):
        with serving(self.pages):
            for lang in ("en", "es"):
                with self.subTest(lang=lang):
                    ctx = new_context(1280, 900, lang=lang)
                    try:
                        page = self.open(ctx, lang)
                        page.evaluate(QUIET_PRINT)
                        self.press(page, ANCHORS[0])
                        one = squash(" ".join(p["text"] for p in print_pdf(page)))
                        self.press(page, ANCHORS[2])
                        doc = squash(" ".join(p["text"] for p in print_pdf(page)))
                        self.press(page, ANCHORS[1])
                        md = print_pdf(page)
                        shop = page.evaluate("() => document.querySelector('a[href*=\"/shop/\"][data-paper]').getAttribute('data-paper')")
                        quote = page.evaluate("(a) => document.querySelector('#' + a + ' .cm-md a[href*=\"#quote-title\"]').getAttribute('data-paper')", ANCHORS[1])
                        # where the note is on paper (a PDF's text comes in the order it was painted, not by place)
                        page.emulate_media(media="print")
                        place = page.evaluate("""(a) => { const art = document.getElementById(a), n = art.querySelector('.cm-ann-mt-paper');
                          const top = (e) => e && e.getClientRects().length ? e.getBoundingClientRect().top : null;
                          return { note: top(n), date: top(art.querySelector('.meta-row time')), head: top(art.querySelector('.cm-md h3')) }; }""",
                                              ANCHORS[1])
                    finally:
                        ctx.close()
                    for addr in ("(aalavina.org/escribe)", "(youtube.com/watch?v=dQw4w9WgXcQ)",
                                 "(drive.google.com/file/d/1AbCdEfGhIjKlMnOpQrStUvWxYz012345)", "(grapevine@neta65.org)", f"({shop})"):
                        self.assertIn(squash(addr), one, addr)
                    # (no tracking, and no address printed with its "https://" — the post's own bare address, its words, as
                    # written: "Carry the Message: https://www.aagrapevine.org/carry-the-message")
                    for noise in ("utm_", "si=abcdef", "usp=", "(https://", "(http://"):
                        self.assertNotIn(noise, one, noise)
                    self.assertEqual(one.count("https://"), 1)
                    self.assertIn(squash(t("committee.ann.open_doc", lang) + ": drive.google.com/file/d/1test-pdf-flyer-000000000000"), doc)
                    # the "Auto-translated" note beside the date, before the text (the Spanish page's machine translation)
                    text = squash(" ".join(p["text"] for p in md))
                    # a link inside parentheses ("… chat ([today's quote](/#quote-title)).": its address in square brackets
                    self.assertIn(squash(f"[{quote}])."), text)
                    self.assertNotIn("))", text, "never a second pair of parentheses")
                    note = squash(t("common.auto_translated", "es"))
                    if lang == "es":
                        self.assertEqual(text.count(note), 1)
                        self.assertAlmostEqual(place["note"], place["date"], delta=12, msg="on the date's line")
                        self.assertLess(place["note"], place["head"], "before the text")
                    else:
                        self.assertNotIn(note, text)
                        self.assertIsNone(place["note"])


# the bar's buttons and the card, as the screen draws them
BAR = """() => [...document.querySelectorAll('.cm-ann')].map((art) => { const card = art.getBoundingClientRect();
  const btns = [...art.querySelectorAll('.cm-ann-actions > button')].map((b) => b.getBoundingClientRect());
  const p = art.querySelector('.cm-ann-print'), s = getComputedStyle(p);
  return { out: btns.filter((b) => b.left < card.left - 0.5 || b.right > card.right + 0.5 || b.width < 40).length, n: btns.length,
           shown: s.display !== 'none' && p.getClientRects().length > 0, border: s.borderTopWidth, side: !!p.closest('.cm-ann-side') }; })"""


class Buttons(Base):
    def test_phones_at_large_text(self):
        with serving(self.pages):
            for width in (320, 390):
                for lang in ("en", "es"):
                    with self.subTest(width=width, lang=lang):
                        ctx = new_context(width, 800, lang=lang, prefs={"text": "150"})
                        try:
                            page = self.open(ctx, lang)
                            sw = page.evaluate("() => document.documentElement.scrollWidth")
                            bars = page.evaluate(BAR)
                        finally:
                            ctx.close()
                        self.assertLessEqual(sw, width, "nothing sideways")
                        self.assertEqual(len(bars), len(ANCHORS))
                        for b in bars:
                            self.assertTrue(b["shown"])
                            self.assertEqual(b["n"], 3)
                            self.assertEqual(b["out"], 0, "the three buttons inside the card")

    def test_a_desktops_panel_and_the_name(self):
        with serving(self.pages):
            for lang in ("en", "es"):
                with self.subTest(lang=lang):
                    ctx = new_context(1280, 900, lang=lang)
                    try:
                        page = self.open(ctx, lang)
                        bars = page.evaluate(BAR)
                        copy = page.evaluate("() => getComputedStyle(document.querySelector('.cm-ann-copy')).borderTopWidth")
                        names = [page.get_by_role("button", name=f"{t('committee.ann.print', lang)} {t('committee.ann.print_this', lang)}: "
                                                 f"{self.title_of(page, a)}", exact=True).count() for a in ANCHORS]
                    finally:
                        ctx.close()
                    for b in bars:
                        self.assertTrue(b["shown"] and b["side"], "in the panel beside the text")
                        self.assertEqual(b["border"], copy, "bordered like Copy link on the panel")
                    self.assertEqual(names, [1] * len(ANCHORS), "its words first in its name, then which post")

    def test_none_without_javascript(self):
        with serving(self.pages):
            ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, java_script_enabled=False)
            try:
                page = open_page(ctx, "bulletin/")
                got = page.locator(".cm-ann-print").evaluate_all("(bs) => bs.map((b) => getComputedStyle(b).display)")
            finally:
                ctx.close()
            self.assertEqual(got, ["none"] * len(ANCHORS))


class Screen(Base):
    def test_the_paper_parts_never_show(self):
        with serving(self.pages):
            for width, theme in ((390, "light"), (1280, "dark"), (1920, "light")):
                with self.subTest(width=width, theme=theme):
                    ctx = new_context(width, 900, lang="es", theme=theme)
                    try:
                        page = self.open(ctx, "es")
                        shown = page.evaluate("""() => [...document.querySelectorAll('.cm-ann-paper, .cm-ann-more-paper, .cm-ann-mt-paper')]
                          .filter((e) => getComputedStyle(e).display !== 'none' || e.getClientRects().length).length""")
                        n = page.evaluate("() => document.querySelectorAll('.cm-ann-paper').length")
                    finally:
                        ctx.close()
                    self.assertEqual(n, len(ANCHORS))
                    self.assertEqual(shown, 0)


if __name__ == "__main__":
    unittest.main()
