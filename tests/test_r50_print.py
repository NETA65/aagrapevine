"""Round 50 · printouts — the print rules after the round-50 audit (its gap lens "print key pages": print-1 … print-10),
in main.css's source and in a BUILT site's styles (the browser checks, print media in Chrome: tests/browser/test_r50_print.py):

  * Rules       — main.css's round-50 print block: the dark cards in ink on white and the solid fills under white words
                  (print-2); an event's page without the site around it, and no flyer thumbnails (print-3, print-10);
                  /events/ and /meetings/ without their screen-only controls, the AA offices' chips kept, and only
                  their closed folds and the members' help left off — never every closed card (Read's previous issues
                  print) (print-7); cards, quick facts and Meetings' boxes never cut, a heading kept with what follows
                  (print-6); closed answers shown (print-8); no rule of its own for data-paper (print-1 / print-5 print
                  from the templates' print-only lines; an event's text from the md filter's data-paper: committee.css).
  * Notice      — the footer's copyright notice prints once, at the top under the site's name (body's flex order), the
                  last section ends without bottom padding or border, the language banner's room goes (print-9); the
                  Accessibility page and the footer's own comment say so.
  * Built       — the built main.css carries those rules (minified), and the pages they count on are as built: an event
                  page ends with the flyer viewer's wrapper (div data-nosnippet) — the "last section" rule skips it —,
                  the committee meeting's dates page has its year headings and cards.

    GV_BUILT_SITE=<build> python -m unittest tests.test_r50_print -v
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from built_site import SITE, needs_build  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def print_blocks(css: str) -> list[str]:
    """Every top-level @media print { … } of a stylesheet (up to its closing brace at the start of a line)."""
    return [css[m.start():css.find("\n}", m.start())] for m in re.finditer(r"(?m)^@media print \{", css)]


def round50_block() -> str:
    css = read("src", "assets", "css", "main.css")
    head = css.index("/* Print, since round 50: on paper a page is its content")
    return css[css.index("@media print {", head):css.index("\n}", css.index("@media print {", head))]


def footer_block() -> str:
    found = [b for b in print_blocks(read("src", "assets", "css", "main.css")) if ".site-footer {" in b]
    assert len(found) == 1, len(found)
    return found[0]


class Rules(unittest.TestCase):
    def test_dark_cards_print_in_ink(self):
        b = round50_block()
        self.assertIn(":is(.cm-pinned, .cm-count, .read-cover--gv, .read-cover--lv) {\n    background: none !important; box-shadow: none !important; "
                      "border: 1px solid var(--c-line) !important; color: var(--c-ink) !important; }", b)
        self.assertIn(":is(.cm-pinned, .cm-count, .read-cover--gv, .read-cover--lv) * { color: var(--c-ink) !important; text-shadow: none !important; }", b)
        self.assertIn(".cm-tiles, .cm-count-art, .cm-live-dot, .read-cover-art, .read-cover-blur, .read-cover.has-cover::after, .drive-title "
                      "{ display: none !important; }", b)
        # the solid fills under white words: ink in a ring of ink (a box-shadow ring would not print without backgrounds)
        self.assertIn(":is(.step-num, .badge-new, .cm-gvg-today, .is-next .cm-mini-tile, .read-num.text-white, .shop-seg-opt input:checked + span, "
                      ".lib-sheet-ft) {\n    background: none !important; color: var(--c-ink) !important; border: 1.5px solid currentColor !important; }", b)
        # a label laid over a picture keeps its own pill (over a photo neither white nor ink words read without it)
        self.assertIn(":is(.vid-dur, .vid-thumb > .badge, .pw-scope) { -webkit-print-color-adjust: exact; print-color-adjust: exact; }", b)
        self.assertIn("main :is(.btn-primary, .btn-lv) { background: none !important; color: var(--c-ink) !important; border: 1px solid currentColor; }", b)

    def test_an_event_page_prints_the_event(self):
        b = round50_block()
        for part in (":is(.cm-ev-btns, .evp-btns) > :is(a, details), .ev-org-btn, [data-evp-bingo], .evp-crumbs,",
                     'section[aria-labelledby^="evp-"] .section-head-actions > a, main details.cm-menu', "a.cm-flyer-thumb", ".evp-flyers",
                     ':is(.cm-event, .cm-pinned) :is(a, summary):is(.btn, .btn-primary, .btn-secondary, .btn-ghost, .btn-lv, .btn-light, .btn-on-dark),',
                     '[aria-labelledby="evp-prep-h"]', '[aria-labelledby="evp-past-h"]', '[aria-labelledby="evp-flyers-h"]',
                     '[aria-labelledby="evp-month-h"]', 'div[data-lastmod="skip"]:has(#evp-next-h, #evp-coming-h)',
                     "div#subscribe, div#subscribe + p", "#evp-all-dates ~ div:has(> .cm-subscribe)"):
            with self.subTest(part=part):
                self.assertIn(part, b)
        # never a sitewide "main a.btn" rule: /meetings/' office chips and /shop/'s store buttons still print
        self.assertNotRegex(b, r"(?m)^\s*main a(:is\([^)]*\))?\s*[,{]")
        self.assertNotIn("a.chip", b)
        # the links beside a section's heading are left off an event's page only (Home's "Read both magazines", About's
        # "Our page on neta65.org", … print as before)
        self.assertNotRegex(b, r"(?m)(^|,)\s*\.section-head-actions")

    def test_the_lists_screen_only_controls(self):
        b = round50_block()
        self.assertIn("#ev-filters, .ev-legend, .ev-side-cal, .ev-side-sub, .cm-gvm-filters, .cm-gvg-btns, .cm-count-actions, .cm-count-actions + p,\n"
                      "  details:is([data-cm-past], #how-events, #how-to-post, #how-docs, #share-photos):not([open]), details.cm-howto:not([open]) "
                      "{ display: none !important; }", b)
        # never every closed card: Read's previous issues (details.read-past.card), Offline's device guides, Status's
        # "Other calendars" … print as before
        self.assertNotIn("details.card:not(", b)
        # the folds named are the pages' own (and /events/' "Past events" the only data-cm-past)
        self.assertIn('<details class="card mt-12 group/past" data-cm-past>', read("src", "pages", "events.njk"))
        for page, fold in (("events", "how-events"), ("bulletin", "how-to-post"), ("documents", "how-docs"), ("photos", "share-photos")):
            with self.subTest(fold=fold):
                self.assertRegex(read("src", "pages", f"{page}.njk"), r'\{% call ui\.memberHelp\(lang, [^%]*\{ id: "' + fold + r'" \}\) %\}')
        self.assertIn('<details class="card group', read("src", "_includes", "macros", "ui.njk"))
        # the countdown's hint follows its buttons (meetings.njk): "this button turns green" with no button on paper
        self.assertRegex(read("src", "pages", "meetings.njk"), r'<div class="cm-count-actions">[\s\S]{0,2000}?</details>\s*<button[^>]*>.*?</button>\s*</div>\s*'
                         r'\{% if o\.hint %\}<p ')
        # (the office under a group's buttons stays: its line is .cm-gvg-host, next to .cm-gvg-btns)
        self.assertNotIn(".cm-gvg-actions", b)

    def test_breaks(self):
        b = round50_block()
        self.assertIn(":is(.cm-event, .cm-mini-card, .evp-facts-card, .cm-count, .cm-join, .cm-gvg, .cm-speaker, .cm-step) { break-inside: avoid; }", b)
        self.assertIn(":is(.panel-muted, details.read-faq, .read-cta, #help) { break-inside: avoid; }", b)
        self.assertIn(":is(.evp-facts-card .card-h, .evp-all-year, .cm-month-title) { break-after: avoid; }", b)
        self.assertIn(".evp-all-year::after { content: \"\"; display: block; height: 4rem; margin-bottom: -4rem; }", b)
        # a GVR 101 lesson's review questions closer together (its 4th sheet held question 3 alone)
        self.assertIn("body.o101-page .o101-opt { min-height: 0; padding: 0.2rem 0.5rem; }", b)

    def test_folded_answers(self):
        b = round50_block()
        self.assertIn("details:is(.read-faq, .read-more, .gvb-how, .shop-vol)::details-content { content-visibility: visible !important; "
                      "display: block !important; }", b)
        self.assertIn("details:is(.read-faq, .read-more, .gvb-how, .shop-vol) > summary:is(.btn, .btn-primary, .btn-secondary, .btn-ghost) "
                      "{ display: none !important; }", b)
        # the classes are the pages' own
        self.assertIn('<details class="read-faq card', read("src", "pages", "contribute.njk"))
        self.assertIn('<details class="read-more ', read("src", "pages", "contribute.njk"))
        self.assertIn('<details class="shop-vol ', read("src", "pages", "shop.njk"))
        self.assertIn('<details class="gvb-how ', read("src", "_includes", "macros", "booth.njk"))

    def test_paper_addresses(self):
        """How to join, a flyer's and an organizer's page's address print from the templates' own print-only lines (hidden
        print:block), never from a hidden button: no rule here brings a button or the hero's actions back on paper — a
        Join link marked data-paper in the hero would print the address twice next to the line. The one rule for a
        link's address after its words is the bulletin's, for the md filter's links (.cm-md: a post's or an event's
        text) — one copy, in areas/committee.css."""
        b = round50_block()
        self.assertNotIn("data-paper", b)
        self.assertNotIn(".hero-actions", b)
        main = read("src", "assets", "css", "main.css")
        self.assertNotRegex(main, r"(?m)^\s*a\[data-paper\]")
        cm = read("src", "assets", "css", "areas", "committee.css")
        self.assertEqual(cm.count("a[data-paper]::after {"), 1)
        self.assertIn('.cm-md a[data-paper]::after {\n    content: "(" attr(data-paper) ")";', cm)
        self.assertIn('.cm-md a[data-paper][data-paper-in]::after { content: "[" attr(data-paper) "]"; }', cm)
        # the hero's buttons stay off paper (the site's own print rule since round 12)
        self.assertIn(":is(.gv-hero, .page-hero) .hero-actions { display: none !important; }", main)
        # (the filter a template writes an address with)
        self.assertIn('eleventyConfig.addFilter("paperUrl", (u, site) => paperUrl(siteUrl(u, site)));', read("eleventy.config.js"))

    def test_no_nested_has(self):
        """:has() inside :has() is no selector at all — the browser drops the whole rule (a first try of the last-section
        rule did that)."""
        css = read("src", "assets", "css", "main.css")
        for block in print_blocks(css):
            for sel in re.findall(r"([^{}]+)\{", block):
                for m in re.finditer(r":has\(", sel):
                    depth, i = 1, m.end()
                    while depth and i < len(sel):
                        depth += {"(": 1, ")": -1}.get(sel[i], 0)
                        i += 1
                    with self.subTest(selector=sel.strip()[:80]):
                        self.assertNotIn(":has(", sel[m.end():i])


class Notice(unittest.TestCase):
    def test_the_notice_prints_at_the_top(self):
        b = footer_block()
        self.assertIn("body > .site-header { order: -2; }", b)
        self.assertIn("body > .site-footer { order: -1; margin-bottom: 1.25rem !important; }", b)
        # the footer's own rules as before: only the notice of it, once
        self.assertIn(".site-footer-main, .site-footer :has(> .site-footer-notice) > :not(.site-footer-notice) { display: none !important; }", b)
        # body is the flex column that order works in
        self.assertIn('<body class="min-h-screen flex flex-col', read("src", "_includes", "layouts", "base.njk"))

    def test_nothing_blank_after_the_last_lines(self):
        b = footer_block()
        self.assertIn("body { padding-bottom: 0 !important; }", b)
        self.assertIn("main > :is(.section, .section-tight, .page-start, .section-band):not(:has(~ :not(script, template, dialog, style, "
                      "div[data-nosnippet], nav.section))),", b)
        self.assertIn("{ padding-bottom: 0 !important; border-bottom-width: 0 !important; }", b)
        self.assertNotIn("padding-bottom: 1rem !important", b)

    def test_the_pages_say_so(self):
        pr = json.loads(read("src", "_i18n", "access.json"))["access.pr_page2"]
        self.assertIn("the footer's copyright notice prints once, in small type at the top of the first page", pr["en"])
        self.assertIn("el aviso de derechos de autor del pie de página sale una sola vez, en letra pequeña, al principio de la primera página",
                      pr["es"])
        self.assertNotIn("all but its copyright notice", pr["en"])
        tpl = read("src", "_includes", "partials", "footer.njk")
        self.assertIn("Print: only the copyright / reprint-permission notice, once, at the top of the first\n      sheet under the site's name", tpl)


HAVE_BUILD = (SITE / "assets" / "css" / "main.css").is_file() and (SITE / "events" / "index.html").is_file()


def built(rel: str) -> str:
    return (SITE / rel).read_text(encoding="utf-8")


@needs_build(HAVE_BUILD, "no build to check")
class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = re.sub(r"\s+", "", built("assets/css/main.css"))

    def test_the_rules_are_in_the_build(self):
        for bit in (".cm-count-actions+p", "#share-photos):not([open])", ".lib-sheet-ft){", "print-color-adjust:exact",
                    ".cm-mda[data-paper]:after{", "::details-content{content-visibility:visible!important",
                    "body>.site-header{order:-2}", "body>.site-footer{order:-1;", ".evp-all-year:after{", ".cm-flyer-thumb", ".cm-gvg-btns"):
            with self.subTest(bit=bit):
                self.assertIn(bit, self.css)
        for gone in ("details.card:not(", ".hero-actions:has(>a[data-paper])"):
            with self.subTest(gone=gone):
                self.assertNotIn(gone, self.css)

    def test_an_event_page_ends_with_the_viewer(self):
        """The last-section rule skips main's last element on an event page: the flyer viewer's wrapper (div data-nosnippet
        holding the dialog — data-nosnippet="" in a /aagrapevine/ build, whose pages are written out again for the prefix).
        Were it anything else, the page's last section would keep its 4rem padding on paper again."""
        pages = sorted((SITE / "events").glob("*/index.html"))[:40]
        checked = 0
        for f in pages:
            html = f.read_text(encoding="utf-8")
            if "evp-crumbs" not in html:
                continue
            main = html[html.index('<main id="main"'):html.rindex("</main>")]
            tail = re.sub(r"<script\b.*?</script>", "", main[-6000:], flags=re.S)
            with self.subTest(page=f.parent.name):
                self.assertRegex(tail, r'<div data-nosnippet(?:="")?>\s*<dialog id="cm-preview"[\s\S]*</dialog>\s*</div>\s*$')
            checked += 1
        self.assertGreater(checked, 0)

    def test_the_committee_dates_page(self):
        f = SITE / "events" / "series" / "committee-meeting" / "index.html"
        if not f.is_file():
            self.skipTest("no committee meeting ahead in this build")
        html = f.read_text(encoding="utf-8")
        self.assertIn('<h3 class="evp-all-year">', html)
        self.assertIn('class="card cm-event ', html)
        self.assertIn('<div class="hero-actions evp-hero-actions">', html)


if __name__ == "__main__":
    unittest.main()
