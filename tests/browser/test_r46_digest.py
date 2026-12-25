"""Round 46 · the monthly digest on paper, in a real browser (tests/browser/__init__.py says how to run these; the site
server, the browser and the helpers are test_site_in_browser.py's). The owner: "the monthly digest when i print through
the print/save a copy, its formatting is not as good". /digest/ and /es/digest/ printed by Chrome itself (page.pdf: the
browser's "Save as PDF", which fires beforeprint and afterprint as the print dialog does; Ctrl+P and the page's "Print /
save a copy" — window.print() — print the same), each page read back with pypdfium2:

  * OnPaper      — Letter and A4, English and Spanish, light and dark screen theme, one language and "Both languages"
                   (the case of the day's edition — a quiet month too): a sane number of pages, each but the last
                   filled to two thirds at least (no near-empty page; since round 47 the page before a last page that
                   holds only the closing parts may end with the two columns balanced higher); the masthead — the edition's title and the
                   site's address — on page 1; the copyright / permission notice once, on the last page; none of the
                   screen's controls (the buttons' and the folds' words, "See all …", the "since" line); every
                   character inside the sheet; no page ends with a section's title (whatever its length: "Videos 3"
                   too), its line or a sub-heading (their first row on the next page) or an issue's head without a
                   highlight, and none starts with the "+ N more" under a list; white paper in dark mode too; after
                   printing (afterprint) community.js digestPaper's copies are gone.
  * OtherBrowsers — Safari and Firefox ignore break-before / break-after: avoid on paper: printed with every "avoid"
                   turned off, at 100, 130 and 150 % text and with relaxed spacing, still no title, line or sub-heading
                   at the foot of a page and no "+ N more" at the top of one (digestPaper's copies: one unbreakable
                   box per run, as tall as the run — the round-46 review found boxes of a set height in rem too short).
  * Pictures     — the covers held back by the site server (1.5 s, a slow phone) and printed right after the page has
                   loaded, or while community.js digestImages is still fetching them: in the PDF all the same (Chrome's
                   print waits for lazy pictures, and nothing switches them to eager when printing starts — the
                   round-46 review: such a switch printed them blank); a second after the load each is asked for
                   once and then shown from memory (eager); with Data saver on none is asked for, printing or not.
  * PaperWidth   — print rules at a desktop window's width (1280 / 1920px, as window.print() lays the page out before
                   the paper's width takes over) and at the paper's own width: two columns (since round 47 — the
                   newspaper itself is tests/browser/test_r47_digest.py's), no tool card, previews or hero;
                   digestColumns' boxes take no room; digestPaper's copies put every title, line and row exactly where
                   its parts were (to the pixel, compared in one column: in two the columns balance afresh around the
                   copies' unbreakable boxes) and afterprint takes them away; nothing sideways at Letter's and A4's
                   widths, at 100 and 150 % text.

Offline twin: tests/test_r46_digest.py (the rules, the template, the scripts, the build).
"""
from __future__ import annotations

import io
import json
import re
import unicodedata
import unittest
from pathlib import Path

from PIL import ImageStat

from browser.test_site_in_browser import S, SIDEWAYS, new_context, open_page, setUpModule, tearDownModule  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
I18N: dict = {}
for _f in sorted((ROOT / "src" / "_i18n").glob("*.json")):
    I18N.update(json.loads(_f.read_text(encoding="utf-8")))


def t(key: str, lang: str) -> str:
    return I18N[key][lang]


def squash(s: str) -> str:
    """Words without their spaces, in lower case, ligatures as letters ("ﬁ" → "fi": a PDF's text may keep them)."""
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", s or "")).lower()


# what a printed page must never say: the screen's controls (their words) and the links to follow
def never_printed(lang: str) -> list[str]:
    keys = ("community.digest.copy_wa", "community.digest.copy_email", "community.digest.print", "community.digest.lang_label",
            "community.digest.lang_bi", "community.digest.lang_bi_help", "community.digest.how_title", "community.digest.preview",
            "community.digest.preview_email", "community.sub.email_btn", "community.digest.report_link",
            "community.digest.hero_sub", "community.digest.aside_title", "community.digest.ig_link")
    words = [t(k, lang) for k in keys]
    for k in ("community.digest.see_all", "community.digest.issue_more", "community.writers.see_all", "community.digest.since"):
        before, _, after = t(k, lang).partition("{n}")
        words.append(before.strip() or after.split("{")[0].strip())        # "See all", "Ver los", "more updates since"
    return [w for w in words if len(w) > 4]


def heading_at_foot(last_line: str, heads: list[str]) -> list[str]:
    """The headings a page's last line is: the whole of one, whatever its length ("Videos" and its count squash to 7
    letters), or 8 letters or more of one (a title on two lines ends a page with its second line)."""
    last = squash(last_line)
    if not last:
        return []
    return [h for h in heads if last == squash(h) or (len(last) >= 8 and last in squash(h))]


def more_on_top(first_line: str) -> bool:
    """A page that starts with the "+ N more" under a list (its last row on the page before)."""
    return re.match(r"^\+\d", squash(first_line)) is not None


# what Safari and Firefox do on paper: no break-before / break-after: avoid (break-inside: avoid they keep)
NO_AVOID = "@media print { .cm-page-digest * { break-after: auto !important; break-before: auto !important; } }"
COPIES = "() => document.querySelectorAll('.cm-dg-pk, .cm-dg-orig, .cm-dg-cont, .cm-dg-flow').length"

# The page's headings as printed text, and the edition's pictures (loaded), read from the page
HEADS = r"""() => [...document.querySelectorAll('.cm-digest-group > :is(h3, h4), .cm-digest-group > :is(h3, h4) + p, .cm-dg-issues li > div.flex')]
  .filter((e) => e.getClientRects().length).map((e) => e.innerText.replace(/\s+/g, ' ').trim())"""
PICTURES = r"""() => [...document.querySelectorAll('.cm-digest img')].map((i) => [i.getAttribute('src'), i.complete && i.naturalWidth > 0,
  i.getAttribute('loading')])"""


def read_pdf(data: bytes) -> list[dict]:
    """Each page: its size, its text, its lowest and its highest line of text (by place: a PDF's text comes in the order
    it was painted), its characters' extent and its pictures."""
    import pypdfium2 as pdfium
    import pypdfium2.raw as raw
    pdf = pdfium.PdfDocument(io.BytesIO(data))
    pages = []
    for i in range(len(pdf)):
        pg = pdf[i]
        w, h = pg.get_size()
        tp = pg.get_textpage()
        chars = []
        for c in range(tp.count_chars()):
            ch = tp.get_text_range(c, 1)
            if not ch.strip():
                continue
            left, bottom, right, top = tp.get_charbox(c)
            chars.append((ch, left, bottom, right, top))
        # the lowest line: the characters level with the lowest one (each glyph's own box: a "g" goes lower than an "a")
        lowest = min(chars, key=lambda c: c[2], default=None)
        low = lowest[2] if lowest else h
        line = sorted((c for c in chars if lowest and c[2] < lowest[4] - 0.5 and c[4] > lowest[2]), key=lambda c: c[1])
        highest = max(chars, key=lambda c: c[4], default=None)
        first = sorted((c for c in chars if highest and c[4] > highest[2] + 0.5 and c[2] < highest[4]), key=lambda c: c[1])
        pages.append({
            "size": (w, h), "text": tp.get_text_range(), "low": low,
            "last_line": "".join(c[0] for c in line), "first_line": "".join(c[0] for c in first),
            "extent": (min((c[1] for c in chars), default=0), max((c[3] for c in chars), default=0),
                       min((c[2] for c in chars), default=0), max((c[4] for c in chars), default=0)),
            "images": len(list(pg.get_objects(filter=(raw.FPDF_PAGEOBJ_IMAGE,), max_depth=4))),
            "bitmap": pg.render(scale=0.25).to_pil().convert("L") if i == 0 else None,
        })
    return pages


def open_digest(lang: str, width: int = 1440, theme: str | None = None, bi: bool = False, text: int | None = None,
                spacing: str | None = None, saver: bool = False, requests: list | None = None):
    prefs = {k: v for k, v in (("text", str(text) if text else None), ("spacing", spacing), ("saver", "on" if saver else None)) if v}
    ctx = new_context(width, 900, lang=lang, theme=theme, prefs=prefs or None)
    if requests is not None:
        ctx.on("request", lambda r: requests.append(r.url))
    ctx.add_init_script("try { localStorage.setItem('gv-digest-bi', '%s'); } catch (e) {}" % ("1" if bi else "0"))
    page = open_page(ctx, ("es/" if lang == "es" else "") + "digest/")
    return ctx, page


def print_pdf(page, paper: str) -> bytes:
    # Chrome's "Default" margins (about 0.4in) where a page sets none; the digest's own @page cm-digest margins win
    return page.pdf(format=paper, prefer_css_page_size=True, margin={k: "0.4in" for k in ("top", "right", "bottom", "left")})


class OnPaper(unittest.TestCase):
    CASES = [("en", "light", False, "Letter"), ("en", "dark", True, "Letter"), ("es", "light", False, "A4"),
             ("es", "dark", True, "A4"), ("en", "light", True, "A4"), ("es", "light", False, "Letter")]

    def test_a_newsletter_on_paper(self):
        for lang, theme, bi, paper in self.CASES:
            with self.subTest(lang=lang, theme=theme, bi=bi, paper=paper):
                ctx, page = open_digest(lang, theme=theme, bi=bi)
                try:
                    page.wait_for_timeout(1500)          # (the edition's pictures, a second after the load: Pictures)
                    title = page.evaluate("() => document.getElementById('digest-title').firstChild.textContent.trim()")
                    site = page.evaluate("() => document.querySelector('.cm-dg-site').textContent.trim()")
                    heads = page.evaluate(HEADS)
                    pages = read_pdf(print_pdf(page, paper))
                    left = page.evaluate(COPIES)
                finally:
                    ctx.close()
                self.assertEqual(left, 0, "afterprint takes digestPaper's copies away")
                # (each heading's own words count as a heading at a page's foot, the short ones too)
                for hd in heads:
                    self.assertIn(hd, heading_at_foot(hd, heads))
                n = len(pages)
                self.assertGreaterEqual(n, 1)
                self.assertLessEqual(n, 10 if bi else 8, "pages")
                # the masthead on page 1, the notice once, on the last page
                first = squash(pages[0]["text"])
                self.assertIn(squash(title), first)
                self.assertIn(squash(site), first)
                notice = squash(t("footer.reprints", lang))[:60]
                self.assertIn(notice, squash(pages[-1]["text"]))
                self.assertEqual(sum(squash(p["text"]).count(notice) for p in pages), 1, "the notice once")
                everything = squash(" ".join(p["text"] for p in pages))
                # (round 55) the price changes' own link does print, with its address under it — and in the month they
                # start its Spanish words are "Ver los nuevos precios": the "Ver los" of "Ver los 62" was found in them
                # all through January 2027
                for kind in ("before", "after"):
                    for ln in ("en", "es"):
                        everything = everything.replace(squash(t("community.digest.price_link_" + kind, ln)), "")
                for words in never_printed(lang):
                    self.assertNotIn(squash(words), everything, words)
                for i, p in enumerate(pages):
                    w, h = p["size"]
                    left, right, bottom, top = p["extent"]
                    self.assertTrue(0 <= left and right <= w and 0 <= bottom and top <= h, (i + 1, p["extent"], p["size"]))
                    # no page starts with "+ N more" (the last row of its list on the page before)
                    self.assertFalse(i and more_on_top(p["first_line"]), (i + 1, p["first_line"]))
                    if i == n - 1:
                        continue
                    # each page but the last filled to two thirds at least (its lowest text in the bottom third) — but the
                    # last page of the two columns, balanced, when only the closing parts follow (no heading on the last
                    # page): the pointer rows, the QR code and the notice did not fit under them
                    closing_only = not any(squash(hd)[:12] in squash(pages[-1]["text"]) for hd in heads)
                    if not (i == n - 2 and closing_only):
                        self.assertLess(p["low"], h / 3, (i + 1, round(p["low"]), p["last_line"]))
                    # no page ends with a heading, its line, a sub-heading or an issue's head
                    self.assertEqual(heading_at_foot(p["last_line"], heads), [], (i + 1, p["last_line"]))
                # white paper with dark ink, whatever the screen theme
                img = pages[0]["bitmap"]
                self.assertGreater(img.getpixel((2, 2)), 245)
                self.assertGreater(ImageStat.Stat(img).mean[0], 215, "mostly white")


class OtherBrowsers(unittest.TestCase):
    # (language, both languages, paper, text size, spacing)
    CASES = [("en", True, "Letter", None, None), ("es", True, "A4", 150, None), ("en", False, "A4", 130, None),
             ("es", False, "Letter", None, "relaxed"), ("en", True, "Letter", 150, "relaxed")]

    def test_no_title_alone_where_avoid_is_ignored(self):
        for lang, bi, paper, text, spacing in self.CASES:
            with self.subTest(lang=lang, bi=bi, paper=paper, text=text, spacing=spacing):
                ctx, page = open_digest(lang, bi=bi, text=text, spacing=spacing)
                try:
                    page.wait_for_timeout(300)
                    page.add_style_tag(content=NO_AVOID)
                    heads = page.evaluate(HEADS)
                    pages = read_pdf(print_pdf(page, paper))
                finally:
                    ctx.close()
                if len(pages) == 1:
                    # a quiet month on one sheet (April 2026 in "Both languages" since the round-47 integration):
                    # no page break to look at — its columns' breaks are test_r47_digest OtherBrowsers'
                    self.skipTest("one sheet: no page break")
                for i, p in enumerate(pages):
                    self.assertFalse(i and more_on_top(p["first_line"]), (i + 1, p["first_line"]))
                    if i < len(pages) - 1:
                        self.assertEqual(heading_at_foot(p["last_line"], heads), [], (i + 1, p["last_line"]))


def covers() -> list[str]:
    """The edition's covers as the site serves them (its own copies, under /assets/cache/), from the built page."""
    html = (S["site"] / "digest" / "index.html").read_text(encoding="utf-8")
    return sorted(set(re.findall(r'<img src="(/[^"]*?assets/cache/[^"]+)"[^>]*? loading="lazy"', html)))


class Pictures(unittest.TestCase):
    """A phone at 390px in "Both languages": the covers far below the window, never scrolled to."""

    def setUp(self):
        self.covers = covers()
        if not self.covers:
            self.skipTest("no cover in this build's edition (the day's data)")

    def tearDown(self):
        S["overrides"].unlink(missing_ok=True)

    def printed(self, after_ms: int) -> tuple[list, list[dict]]:
        # the site server holds each cover back 1.5 s (serve_site.mjs delay_ms)
        S["overrides"].write_text(json.dumps({"delay_ms": {c: 1500 for c in self.covers}}), encoding="utf-8")
        ctx, page = open_digest("en", width=390, bi=True)
        try:
            if after_ms:
                page.wait_for_timeout(after_ms)
            before = [x for x in page.evaluate(PICTURES) if x[0] in self.covers]
            data = print_pdf(page, "Letter")
        finally:
            ctx.close()
        return before, read_pdf(data)

    def test_printed_at_once_the_covers_are_there(self):
        before, pages = self.printed(0)
        # not there yet when printing starts, and still lazy (nothing switched them: Chrome waits for lazy pictures)
        self.assertTrue(before and all(not ok and how == "lazy" for _, ok, how in before), before)
        # the logo and every cover in the PDF
        self.assertGreaterEqual(sum(p["images"] for p in pages), 1 + len(self.covers), before)

    def test_printed_while_they_are_fetched_the_covers_are_there(self):
        # 1.2 s after the load: digestImages asked for them at 1 s, they come at 2.5 s
        before, pages = self.printed(1200)
        self.assertTrue(before and all(not ok and how == "lazy" for _, ok, how in before), before)
        self.assertGreaterEqual(sum(p["images"] for p in pages), 1 + len(self.covers), before)

    def test_a_second_after_the_load_they_are_in_memory(self):
        asked: list[str] = []
        ctx, page = open_digest("es", width=390, bi=True, requests=asked)
        try:
            page.wait_for_function("""(want) => want.every((w) => [...document.querySelectorAll('.cm-digest img')].some((i) =>
                i.getAttribute('src') === w && i.complete && i.naturalWidth > 0 && i.getAttribute('loading') === 'eager'))""",
                                   arg=self.covers, timeout=10_000)
        finally:
            ctx.close()
        for c in self.covers:
            self.assertEqual(sum(1 for u in asked if u.endswith(c)), 1, (c, [u for u in asked if "/assets/cache/" in u]))

    def test_not_with_data_saver(self):
        asked: list[str] = []
        ctx, page = open_digest("en", width=390, saver=True, requests=asked)
        try:
            page.wait_for_timeout(2500)
            page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
            page.wait_for_timeout(1000)
            state = [x for x in page.evaluate(PICTURES) if x[0] in self.covers]
            page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
        finally:
            ctx.close()
        self.assertEqual([u for u in asked if any(u.endswith(c) for c in self.covers)], [])
        self.assertTrue(state and all(how == "lazy" for _, _, how in state), state)


# The layout under print rules: the body's columns, what shows, the keep boxes' heights, the copies, and every title,
# line, row and issue head that shows — its words and its place (to compare the parts with their copies)
PRINTED = r"""() => {
  const body = document.querySelector('.cm-dg-body'), cs = getComputedStyle(body), art = getComputedStyle(document.querySelector('.cm-digest'));
  const shown = (e) => e.getClientRects().length > 0 && getComputedStyle(e).display !== 'none';
  const any = (sel) => [...document.querySelectorAll(sel)].some(shown);
  return {
    display: cs.display, columns: art.columnCount,
    tools: any('.cm-dg-tools'), previews: any('#dg-previews'), hero: any('.page-hero'), header: any('body > header'),
    keeps: [...document.querySelectorAll('.cm-dg-keep')].map((k) => [k.getBoundingClientRect().height, k.style.getPropertyValue('--keep')]),
    copies: [...document.querySelectorAll('.cm-dg-pk')].map((b) => [getComputedStyle(b).display, getComputedStyle(b).breakInside,
      b.querySelectorAll('[id]').length]),
    places: [...document.querySelectorAll('.cm-dg-body :is(h3, h4, li:not(.cm-dg-keep):not(:has(li)), :is(li, .cm-dg-pk) > div.flex, :is(.cm-digest-group, .cm-dg-pk) > p)')]
      .filter(shown).map((e) => { const r = e.getBoundingClientRect();
        return [e.innerText.replace(/\s+/g, ' ').trim().slice(0, 60), Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)]; }),
  };
}"""
FINISH = "() => document.getAnimations().forEach((a) => a.finish())"
ONE_COLUMN = "@media print { body.cm-page-digest .cm-digest { columns: auto !important; } }"


class PaperWidth(unittest.TestCase):
    def test_print_rules_at_a_desktop_windows_width(self):
        for width, lang, bi in ((1280, "en", False), (1920, "es", True)):
            with self.subTest(width=width, lang=lang, bi=bi):
                ctx, page = open_digest(lang, width=width, bi=bi)
                try:
                    page.wait_for_timeout(300)             # (digestColumns measures the screen's columns a frame later)
                    measured = [k for k in page.evaluate(PRINTED)["keeps"] if k[1]]
                    page.emulate_media(media="print")
                    # (the switch to print media is a style change on the live page: with reduced motion — new_context —
                    # main.css gives everything a 0.01ms transition, which ends with the page's next frame: ended here. A
                    # real print runs no transition: the PDFs with and without reduced motion are the same)
                    page.evaluate(FINISH)
                    columns = page.evaluate(PRINTED)["columns"]
                    # (the copies' places compared in one column: see the module's comment)
                    page.add_style_tag(content=ONE_COLUMN)
                    page.evaluate(FINISH)
                    parts = page.evaluate(PRINTED)
                    page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
                    page.evaluate(FINISH)
                    r = page.evaluate(PRINTED)
                    page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
                    left = page.evaluate(COPIES)
                    page.emulate_media(media="screen")
                    screen = page.evaluate("() => [...document.querySelectorAll('.cm-dg-pk')].length")
                finally:
                    ctx.close()
                # (the edition is the newspaper: its body gives its box up — since the round-47 integration the closing
                # parts after the body are the columns' last pieces)
                self.assertEqual(r["display"], "contents")
                self.assertEqual(columns, "2")
                self.assertFalse(r["tools"] or r["previews"] or r["hero"] or r["header"], r)
                self.assertTrue(measured, "the screen's columns measured their boxes (--keep)")
                # digestColumns' boxes take no room on paper, the measured heights notwithstanding
                self.assertEqual({h for h, _ in r["keeps"]}, {0}, r["keeps"])
                # a copy per run: a whole box, no id in it
                self.assertTrue(r["copies"])
                self.assertEqual({tuple(c) for c in r["copies"]}, {("block", "avoid", 0)}, r["copies"])
                # every title, line, row and issue head where its parts were, to the pixel, in the same order
                self.assertTrue(parts["places"])
                self.assertEqual(r["places"], parts["places"])
                # afterprint: gone, and the parts as they were
                self.assertEqual((left, screen), (0, 0))

    def test_nothing_sideways_at_the_papers_width(self):
        # Letter (8.5in) and A4 (8.27in) less the cm-digest page's margins (0.55in a side), in CSS pixels
        for width, text in ((710, None), (688, None), (688, 150), (710, 150)):
            with self.subTest(width=width, text=text):
                ctx, page = open_digest("es", width=width, bi=True, text=text)
                try:
                    page.emulate_media(media="print")
                    page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
                    page.evaluate(FINISH)
                    s = page.evaluate(SIDEWAYS)
                    self.assertFalse(s["moved"] > 0 or s["scrollWidth"] > s["width"], s)
                    self.assertEqual(page.evaluate("() => getComputedStyle(document.querySelector('.cm-dg-body')).display"), "contents")
                finally:
                    ctx.close()


if __name__ == "__main__":
    unittest.main()
