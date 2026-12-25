"""Round 50 · printouts — the print rules after the round-50 audit (its gap lens "print key pages": print-1 … print-10),
in main.css's source and in a BUILT site's styles (the browser checks, print media in Chrome: tests/browser/test_r50_print.py):

  * Rules       — main.css's round-50 print block: the dark cards in ink on white and the solid fills under white words
                  (print-2); an event's page without the site around it, and no flyer thumbnails (print-3, print-10) —
                  since round 54's markup: its lede, its Details and its "About" card print, with their print-only
                  lines; its buttons, its flyer, "Useful links", "More events", "Similar events", the magazines and the
                  foot's two lines do not; no selector of the rework's old markup is left behind;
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
        # (round 54: the rules for the reworked page — the card's and the Details' buttons (the Join link's address
        # prints from its own line instead), the breadcrumb, a date's "All dates", every calendar menu, the flyer large
        # or as a tile, "Useful links", "Similar events", the magazines, "More events" and the foot's two lines; and the
        # one "View flyer" link the committee meeting's later dates share, a.evp-cm-flyer — a link, not a button of a
        # card: it printed its two words, with no address, until the browser check of the dates page found it,
        # tests/browser/test_r50_print.py EventPage)
        rule = (":is(.cm-ev-btns, .evp-btns) > :is(a, details), .ev-org-btn, .evp-crumbs, a.evp-join[target], .evp-chip-all,\n"
                "  main details.cm-menu, a.cm-flyer-thumb, a.evp-cm-flyer,\n"
                "  :is(.cm-event, .cm-pinned) :is(a, summary):is(.btn, .btn-primary, .btn-secondary, .btn-ghost, .btn-lv, .btn-light, .btn-on-dark),\n"
                '  section:is([aria-labelledby="evp-prep-h"], [aria-labelledby="evp-flyer-h"], [aria-labelledby="evp-similar-h"], '
                '[aria-labelledby="evp-month-h"]),\n'
                "  .evp-more, div#subscribe, p:has(> a.evp-back) { display: none !important; }")
        self.assertIn(rule, b)
        # (round 54's review) …and the buttons' own row with them: empty, it kept a line of white at the card's foot,
        # which on a full sheet spilled the card's frame onto a sheet of its own
        self.assertIn(".evp-btns { display: none !important; }", b)
        # (round 54's review) the way back is left off by its OWN class — an event's page, a series' page and a
        # cancelled event's notice alike (by its place after div#subscribe the notice's printed as a link without an
        # address, the sheet's last line) —, and so are a past event's way on ("The next one: …": its span is
        # print:hidden) and a series' "Pick a date to open its page."
        self.assertNotIn("div#subscribe + p", b)
        macros = read("src", "_includes", "macros", "event-page.njk")
        self.assertIn('<span class="evp-banner-on print:hidden" data-lastmod="skip">', macros)
        self.assertIn('<p class="mt-4 text-sm text-muted print:hidden">{{ "evpage.sec.all_dates_sub" | t(lang) }}</p>',
                      read("src", "_includes", "partials", "event-page.njk"))
        # (the Bingo cards' line of the foot is inside div#subscribe — off paper with it; under a series' full card it
        # is a line of its own, off paper by its own class)
        self.assertIn('<p class="evp-foot-more mt-5 print:hidden">{{ bingoLine | safe }}</p>', read("src", "_includes", "partials", "event-page.njk"))
        for page in (("_includes", "partials", "event-page.njk"), ("pages", "events-committee.njk"), ("pages", "event-share-cancelled.njk")):
            with self.subTest(way_back=page[-1]):
                self.assertRegex(read("src", *page), r'<p class="mt-\d"><a class="link tap-link evp-back ')
        # "Ask by e-mail for the Zoom link" is words on paper, not a button — the address it writes to prints under it
        self.assertIn("a.evp-join[data-ev-ask] { display: block !important; min-height: 0 !important; padding: 0 !important; border: 0 !important; "
                      "background: none !important; box-shadow: none !important; color: var(--c-ink) !important; font-weight: 600; }", b)
        self.assertIn('<span class="evp-fact-mail" translate="no">', macros)
        # (round 54's second review) the Details' two links with an icon — "Map" under an address, "All dates" under a
        # series' rule: on paper each was an underlined word with no address ("All dates" pushed the "Part of" row
        # onto a second sheet) — are left off by a rule of their OWN: the list above is pinned word for word, and no
        # rule that hides may name the Details' own block (`kept`, below — the comment above a rule is read with it)
        self.assertIn("a.evp-map { display: none !important; }", b)
        self.assertEqual(macros.count('<a class="evp-map" href='), 2, "the two of them: a place's map, a date's \"All dates\"")
        self.assertIn('<a class="evp-map" href="{{ f.all }}">', macros)
        self.assertIn('<a class="evp-map" href="{{ f.map }}" target="_blank" rel="noopener">', macros)
        # an event's sheet starts with the event: no band of white under the title's line (the hero's foot, the page's
        # top padding, the lede's margin — 100px of it, which pushed the Details to the second sheet)
        self.assertIn(".gv-hero.evp-hero { padding-bottom: 0.5rem !important; }", b)
        self.assertIn(".evp-page { padding-top: 0.25rem !important; }", b)
        self.assertIn(".evp-lede { margin-top: 0.5rem; }", b)
        # the hero's buttons go with every page's (the print block before this one)
        self.assertIn(":is(.gv-hero, .page-hero) .hero-actions { display: none !important; }", read("src", "assets", "css", "main.css"))
        # every part the rule names is in the pages' markup today — and nothing of the markup the rework took out is
        # still named (a rule for what no page has: until round 54's second pass .evp-flyers, evp-past-h, evp-flyers-h,
        # the blocks around #evp-next-h / #evp-coming-h, a series' subscription by its place after #evp-all-dates)
        markup = "".join(read("src", *p) for p in (("_includes", "partials", "event-page.njk"), ("_includes", "macros", "event-page.njk"),
                                                    ("_includes", "macros", "ui.njk"), ("_includes", "macros", "events.njk"),
                                                    ("pages", "events-committee.njk"), ("pages", "event-share-cancelled.njk"),
                                                    ("pages", "events.njk")))
        for name in ("cm-ev-btns", "evp-btns", "ev-org-btn", "evp-crumbs", "evp-join", "evp-chip-all", "cm-menu", "cm-flyer-thumb",
                     "evp-cm-flyer", 'aria-labelledby="evp-prep-h"', 'aria-labelledby="evp-flyer-h"', 'aria-labelledby="evp-similar-h"',
                     'aria-labelledby="evp-month-h"', 'class="evp-more"', '<div id="subscribe"'):
            with self.subTest(in_the_markup=name):
                self.assertIn(name, markup)
        for gone in (".evp-flyers", "evp-past-h", "evp-flyers-h", "#evp-next-h", "#evp-coming-h", "[data-evp-bingo]", ".cm-subscribe",
                     "evp-all-h", ".evp-deck", ".evp-hero-all", 'section[aria-labelledby^="evp-"]'):
            with self.subTest(gone=gone):
                self.assertNotIn(gone, b)
        # what an event's sheet is made of is never hidden here: its lede, its Details, its card and the print-only
        # lines (the flyer's and the outside pages' addresses, the Join link's, the committee meeting's room)
        hidden = " ".join(re.findall(r"([^{}]+)\{[^{}]*display: none", b))
        for kept in (".evp-lede", ".evp-card", ".evp-facts", ".evp-paper-links", ".evp-fact-paper", ".evp-paper-join", ".evp-banner",
                     ".evp-chips", "#evp-all-dates", ".evp-fact-code"):
            with self.subTest(kept=kept):
                self.assertNotRegex(hidden, re.escape(kept) + r"(?![\w-])")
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
        self.assertIn(":is(.cm-event, .cm-mini-card, .cm-count, .cm-join, .cm-gvg, .cm-speaker, .cm-step) { break-inside: avoid; }", b)
        # (round 54's review) an event page's Details may run on over a sheet's end — between two rows, never inside
        # one: kept whole, the card missed the first sheet by 7 to 156px and left it half empty (the title and one
        # sentence), the event's facts starting on sheet 2
        self.assertNotRegex(b, r"\.evp-facts-card[^{}]*\{ break-inside: avoid")
        self.assertIn(".evp-facts > div { break-inside: avoid; }", b)
        # …its rows as plain blocks there (Chrome moves a grid to the next sheet in one piece: the card's heading was
        # left alone at the foot of sheet 1 over an empty frame), a little apart as the grid's gap kept them
        self.assertIn(".evp-facts { display: block !important; }", b)
        self.assertIn(".evp-facts > div + div { margin-top: 0.75rem; }", b)
        self.assertIn(":is(.panel-muted, details.read-faq, .read-cta, #help) { break-inside: avoid; }", b)
        # (… and a series' "Dates" heading stays with its first dates: it was left alone at a sheet's foot)
        self.assertIn(":is(.evp-facts-card .card-h, .evp-dates > .card-h, .evp-all-year, .cm-month-title) { break-after: avoid; }", b)
        # (round 54's second review) an event page's "About this event" card is whole on ONE sheet, and its heading
        # never stands alone at a sheet's foot: as .cm-event (the first rule above) it was never cut until round 54; as
        # article.evp-card it was on two sheets in 41 of 84 printouts, its heading alone in an open frame in 17. Two
        # rules of their own — the card's, and its heading's (a direct child, in both templates) —, never the
        # Details' card (the check above)
        self.assertIn("article.evp-card { break-inside: avoid; }", b)
        self.assertIn(".evp-card > .card-h { break-after: avoid; }", b)
        for page in (("_includes", "partials", "event-page.njk"), ("pages", "events-committee.njk")):
            with self.subTest(about_card=page[-1]):
                self.assertRegex(read("src", *page), r'<article class="card card-pad evp-card[^>]*aria-labelledby="evp-about-h">\s*'
                                 r'(?:\{#-[^#]*-#\}\s*)?<h2 id="evp-about-h" class="card-h">')
        self.assertIn(".evp-all-year::after { content: \"\"; display: block; height: 4rem; margin-bottom: -4rem; }", b)
        # a GVR 101 lesson's review questions closer together (its 4th sheet held question 3 alone)
        self.assertIn("body.o101-page .o101-opt { min-height: 0; padding: 0.2rem 0.5rem; }", b)

    def test_the_details_are_a_plain_block_on_paper(self):
        """(round 54's second review) On paper the Details column is a plain block on EVERY sheet — never stuck, capped
        at the sheet's height, a scroll box with a fade. The column carries the site's sticky-aside, a UTILITY (a later
        layer than areas/committee.css's components): the print rule's plain declarations lost to it wherever the
        utility's own condition held — paper at least 64rem wide and 40rem tall inside its margins (A4 or Legal
        landscape) —, and "Questions", "Part of", "Who can come" were missing from the sheet. Each declaration is
        !important (an important one of an earlier layer beats a later layer's plain one). And on that wide paper the
        page is ONE column, the Details first with their labels beside their values, as on every narrower sheet: in
        two columns the "About" card — kept whole — took its whole row to the next sheet where it did not fit."""
        cm = read("src", "assets", "css", "areas", "committee.css")
        layer = cm[cm.index("/* ---------- Round 37 · an event's own page"):]
        layer = layer[layer.index("@layer components {"):layer.index("\n}\n")]
        rule = re.search(r"@media print \{\n((?:    [^\n]+\n)+)  \}", layer)
        self.assertIsNotNone(rule, "the event pages' own print rule, inside the components layer")
        lines = [ln.strip() for ln in rule.group(1).splitlines()]
        self.assertEqual(lines, [
            ".evp-page .evp-top-facts { position: static !important; max-height: none !important; overflow: visible !important; "
            "-webkit-mask-image: none !important; mask-image: none !important; }",
            ".evp-page .evp-top { grid-template-columns: minmax(0, 1fr) !important; }",
            ".evp-page .evp-top > * { grid-column: 1 !important; grid-row: auto !important; }",
            ".evp-page .evp-facts dt { flex-basis: 7.5rem !important; }"])
        # what it answers: the utility's own declarations (main.css), every one of them plain
        main = read("src", "assets", "css", "main.css")
        util = main[main.index("@utility sticky-aside {"):main.index("@utility sticky-aside-xl {")]
        for decl in ("position: sticky;", "max-height: calc(100dvh - var(--sticky-top) - 1rem - var(--sticky-bottom, 0px));", "overflow-y: auto;", "mask-image: linear-gradient("):
            with self.subTest(utility=decl):
                self.assertIn(decl, util)
        self.assertNotIn("!important", util)
        # …and both templates put the utility on the Details column itself
        self.assertIn('<div class="evp-top-facts{{ \' sticky-aside\' if (hasMain and hasBeside) }}">', read("src", "_includes", "partials", "event-page.njk"))
        self.assertIn('<div class="evp-top-facts sticky-aside">', read("src", "pages", "events-committee.njk"))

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
        Were it anything else, the page's last section would keep its 4rem padding on paper again. A cancelled event's
        notice (data-ev-cancelled, round 55) has no flyer and so no viewer: its last section is main's last element, which
        the rule reaches as on any other page."""
        pages = sorted((SITE / "events").glob("*/index.html"))[:40]
        checked = 0
        for f in pages:
            html = f.read_text(encoding="utf-8")
            if "evp-crumbs" not in html:
                continue
            main = html[html.index('<main id="main"'):html.rindex("</main>")]
            tail = re.sub(r"<script\b.*?</script>", "", main[-6000:], flags=re.S)
            if "data-ev-cancelled" in main:
                with self.subTest(notice=f.parent.name):
                    self.assertIn('<div class="container-page section ', main)
                    self.assertRegex(tail, r'<a class="link tap-link evp-back [^>]*>[\s\S]*?</a></p>\s*</div>\s*</div>\s*$')
                continue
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
