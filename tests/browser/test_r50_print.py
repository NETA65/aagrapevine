"""Round 50 · printouts in a real browser (tests/browser/__init__.py says how to run these; the site server, the browser
and the helpers are test_site_in_browser.py's; the rules themselves: tests/test_r50_print.py). Print media, at a Letter
sheet's width inside Chrome's margins (740px), on the day's build:

  * Ink           — (print-2) no printed word paler than 4.5:1 on its paper — white, or the small pill a label over a
                    picture keeps (print-color-adjust: exact: a video's length, a story's "Area 65"): the dark cards (the
                    next committee meeting on /events/, Meetings' countdowns, the magazines' cover panels) print ink on
                    white in a thin frame, so do the white words on a solid fill elsewhere (a step's number, "New", a solid
                    button's label, a next date's tile, a deadline's day count, a document's type); with background
                    graphics on, no dark block either.
  * EventPage     — (print-3, print-10, print-6) an event's page prints the event, not the site around it: its title,
                    card and quick facts, but no breadcrumb, card buttons, flyer thumbnail, "Get ready", "Coming up",
                    calendar subscription, "Add to calendar" or links beside a section's heading; the committee meeting's
                    dates print every date's card, no thumbnail, menu or subscription — a card is never cut
                    (break-inside: avoid) and a year heading keeps with what follows (break-after: avoid).
  * Lists         — (print-7, print-6) /events/ and /meetings/ print no filters, colour key, "Next 5 weeks" calendar,
                    calendar subscription, closed "Past events" / "Add an event" fold, countdown tiles and hint, or card
                    and group buttons — the cards, the groups and the office under each group stay; a month heading keeps
                    with what follows and the cards, countdowns, How to join and group cards are never cut. Elsewhere
                    the folds print as before (Read's previous issues, Offline's device guides, …) and so do the links
                    beside a section's heading (Home, About).
  * Folds         — (print-8) Contribute's closed questions print their answers, its "Show all …" toggles do not.
  * Notice        — (print-9) the footer's copyright notice prints once, under the site's name above the page — never
                    alone on a last sheet — and the page's last section keeps no bottom padding (an event page, whose
                    last element is the flyer viewer's wrapper; a GVR 101 lesson, whose last is its Previous / Next).
  * PrintOnly     — (print-1, print-5) a template's print-only line (hidden print:block: how to join, an event's flyer
                    and organizer's page, Meetings' addresses) is never inside what the print rules hide; the hero's
                    buttons (Join on Google Meet among them) stay off paper — the line prints the address once.

    GV_BROWSER_SITE=_site python -m unittest browser.test_r50_print -v     (from the tests folder)
"""
from __future__ import annotations

import re
import unittest

from browser.test_site_in_browser import S, contrast, new_context, open_page, setUpModule, tearDownModule  # noqa: F401

SHOWN = "(sel) => [...document.querySelectorAll(sel)].filter((e) => e.getClientRects().length && e.getBoundingClientRect().height > 0).length"

# every word the page prints whose colour is paler than 4.5:1 on white paper (its opacity and an rgba colour laid over
# white; backgrounds stay off paper by default) — [text, colour, contrast, the element's classes]
PALE = r"""() => {
  const lin = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
  const lum = (c) => { const m = c.match(/[\d.]+/g).map(Number), a = m.length > 3 ? m[3] : 1, mix = (v) => v * a + 255 * (1 - a);
    return 0.2126 * lin(mix(m[0])) + 0.7152 * lin(mix(m[1])) + 0.0722 * lin(mix(m[2])); };
  const out = [], seen = new Set(), w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = w.nextNode(); n; n = w.nextNode()) {
    const el = n.parentElement;
    if (!n.textContent.trim() || !el || seen.has(el)) continue;
    seen.add(el);
    const r = el.getBoundingClientRect();
    if (!el.getClientRects().length || r.width < 2 || r.height < 2) continue;
    let op = 1, off = false;
    for (let e = el; e; e = e.parentElement) {
      const s = getComputedStyle(e);
      op *= parseFloat(s.opacity);
      if (s.visibility === 'hidden' || s.clipPath === 'inset(50%)' || s.clip === 'rect(0px, 0px, 0px, 0px)') off = true;
    }
    if (off || op < 0.05) continue;
    // (a background prints only where print-color-adjust: exact keeps it — then it is the words' paper)
    let paper = 1;
    for (let e = el; e && e !== document.body; e = e.parentElement) {
      const s = getComputedStyle(e), adj = s.getPropertyValue('print-color-adjust') || s.getPropertyValue('-webkit-print-color-adjust');
      const a = (s.backgroundColor.match(/[\d.]+/g) || []).map(Number);
      if (adj === 'exact' && a.length >= 3 && (a.length < 4 || a[3] >= 0.5)) { paper = lum(s.backgroundColor); break; }
    }
    const fg = lum(getComputedStyle(el).color), c = (Math.max(fg, paper) + 0.05) / (Math.min(fg, paper) + 0.05), eff = 1 + (c - 1) * op;
    if (eff < 4.5) out.push([n.textContent.trim().slice(0, 40), getComputedStyle(el).color, +eff.toFixed(2), String(el.className).slice(0, 50)]);
  }
  return out;
}"""


def on_paper(page) -> None:
    """Print media, every style worked out again (as tests/browser/test_r39_a11y.py on_paper)."""
    page.emulate_media(media="print")
    page.evaluate("() => { const b = document.body; b.style.display = 'none'; void b.offsetHeight; b.style.display = ''; void b.offsetHeight; }")
    page.wait_for_timeout(100)


def on_screen(page) -> None:
    page.emulate_media(media="screen")
    page.wait_for_timeout(50)


def built(path: str) -> str:
    f = S["site"] / path / "index.html"
    return f.read_text(encoding="utf-8") if f.is_file() else ""


def event_page() -> str:
    """The first English event page still to come whose card has buttons and a flyer thumbnail and which has "Get ready"
    and "Coming up" — the parts a printout leaves out; "" for none in this build."""
    for f in sorted((S["site"] / "events").glob("*/index.html")):
        page = f.read_text(encoding="utf-8")
        if ("evp-prep-h" in page and "evp-coming-h" in page and 'class="cm-flyer-thumb' in page
                and re.search(r'<div class="cm-ev-btns">\s*<a ', page) and 'class="evp-banner is-past"' not in page):
            return f"events/{f.parent.name}/"
    return ""


class Ink(unittest.TestCase):
    PAGES = ("events/", "es/events/", "meetings/", "es/meetings/", "contribute/", "shop/", "gvr/", "about/",
             "orientation/role/", "events/series/committee-meeting/", "documents/", "watch/", "published/")

    def test_no_pale_words_on_paper(self):
        problems = {}
        ctx = new_context(740, 1000)
        try:
            for path in self.PAGES:
                if not built(path):
                    continue
                page = open_page(ctx, path)
                on_paper(page)
                bad = page.evaluate(PALE)
                if bad:
                    problems[path] = bad[:6]
                page.close()
        finally:
            ctx.close()
        self.assertEqual(problems, {}, "words printed paler than 4.5:1 on white paper")

    def test_the_dark_cards_print_ink_on_white(self):
        ctx = new_context(740, 1000)
        try:
            for path, sel in (("events/", ".cm-pinned"), ("meetings/", ".cm-count"), ("contribute/", ".read-cover--gv, .read-cover--lv")):
                page = open_page(ctx, path)
                if not page.evaluate(SHOWN, sel):
                    page.close()
                    continue
                look = """(sel) => { const c = document.querySelector(sel), s = getComputedStyle(c);
                  return { color: s.color, image: s.backgroundImage, bg: s.backgroundColor, border: s.borderTopWidth }; }"""
                screen = page.evaluate(look, sel)
                with self.subTest(page=path, where="screen"):
                    self.assertNotEqual(screen["image"], "none", "a dark gradient on the screen")
                on_paper(page)
                paper = page.evaluate(look, sel)
                with self.subTest(page=path, where="paper"):
                    self.assertEqual(paper["image"], "none")
                    self.assertIn(paper["bg"], ("rgba(0, 0, 0, 0)", "transparent"))
                    self.assertEqual(paper["border"], "1px", "a thin frame instead of the dark block")
                    rgb = [int(v) for v in re.findall(r"\d+", paper["color"])[:3]]
                    self.assertGreaterEqual(contrast(rgb, (255, 255, 255)), 12, paper)
                    self.assertEqual(page.evaluate(SHOWN, ".cm-tiles, .cm-count-art, .cm-live-dot, .read-cover-art"), 0)
                page.close()
        finally:
            ctx.close()


class EventPage(unittest.TestCase):
    GONE = (".evp-crumbs", ".cm-ev-btns > a", "a.cm-flyer-thumb", 'section[aria-labelledby="evp-prep-h"]', "#evp-coming-h",
            "div#subscribe", "details.cm-menu", ".section-head-actions > a")

    def test_an_event_prints_the_event(self):
        path = event_page()
        if not path:
            self.skipTest("no event page ahead with buttons, a flyer, Get ready and Coming up in this build")
        ctx = new_context(740, 1000)
        try:
            page = open_page(ctx, path)
            for sel in (".cm-ev-btns > a", 'section[aria-labelledby="evp-prep-h"]', "#evp-coming-h", "div#subscribe"):
                self.assertGreater(page.evaluate(SHOWN, sel), 0, f"{sel} on the screen")
            on_paper(page)
            for sel in self.GONE:
                with self.subTest(sel=sel):
                    self.assertEqual(page.evaluate(SHOWN, sel), 0, f"{sel} is left off paper ({path})")
            for sel in ("h1", ".evp-card", ".evp-facts-card", ".evp-lede"):
                with self.subTest(sel=sel):
                    self.assertGreater(page.evaluate(SHOWN, sel), 0, f"{sel} prints ({path})")
        finally:
            ctx.close()

    def test_the_committee_meetings_dates(self):
        path = "events/series/committee-meeting/"
        if not built(path):
            self.skipTest("no committee meeting ahead in this build")
        ctx = new_context(740, 1000)
        try:
            page = open_page(ctx, path)
            cards = page.evaluate("document.querySelectorAll('#evp-all-dates .cm-event').length")
            on_paper(page)
            self.assertEqual(page.evaluate(SHOWN, "#evp-all-dates .cm-event"), cards, "every date prints")
            for sel in ("a.cm-flyer-thumb", "details.cm-menu", ".cm-subscribe", ".evp-crumbs", "#evp-all-dates .cm-ev-btns > a"):
                with self.subTest(sel=sel):
                    self.assertEqual(page.evaluate(SHOWN, sel), 0, f"{sel} is left off paper")
            self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('#evp-all-dates .cm-event')).breakInside"), "avoid")
            self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.evp-all-year')).breakAfter"), "avoid")
        finally:
            ctx.close()


class Lists(unittest.TestCase):
    def test_events_on_paper(self):
        ctx = new_context(740, 1000)
        try:
            page = open_page(ctx, "events/")
            cards = page.evaluate(SHOWN, ".ev-main .cm-event")
            on_paper(page)
            for sel in ("#ev-filters", ".ev-legend", ".ev-side-cal", ".ev-side-sub", "details.cm-menu", "details[data-cm-past]:not([open])",
                        "#how-events:not([open])", ".cm-event a.btn-secondary", ".cm-event a.btn-primary", ".cm-pinned a[class*='btn-']"):
                with self.subTest(sel=sel):
                    self.assertEqual(page.evaluate(SHOWN, sel), 0, f"{sel} is left off paper")
            self.assertEqual(page.evaluate(SHOWN, ".ev-main .cm-event"), cards, "every card still prints")
            self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.cm-month-title')).breakAfter"), "avoid")
        finally:
            ctx.close()

    def test_meetings_on_paper(self):
        ctx = new_context(740, 1000)
        try:
            page = open_page(ctx, "meetings/")
            groups = page.evaluate(SHOWN, ".cm-gvg")
            on_paper(page)
            for sel in (".cm-gvm-filters", ".cm-gvg-btns", ".cm-tiles", ".cm-count-actions", "details.cm-menu", ".cm-count-actions + p"):
                with self.subTest(sel=sel):
                    self.assertEqual(page.evaluate(SHOWN, sel), 0, f"{sel} is left off paper")
            self.assertEqual(page.evaluate(SHOWN, ".cm-gvg"), groups, "every group still prints")
            self.assertGreater(page.evaluate(SHOWN, ".cm-gvg-host"), 0, "the office under each group's buttons stays")
            for sel in (".cm-gvg", ".cm-count", ".cm-join"):
                with self.subTest(sel=sel):
                    self.assertEqual(page.evaluate(f"getComputedStyle(document.querySelector('{sel}')).breakInside"), "avoid")
        finally:
            ctx.close()

    # the closed folds left off paper: /events/' own and the members' help — every other closed card prints its summary
    LEFT_OFF = "[data-cm-past], #how-events, #how-to-post, #how-docs, #share-photos"

    def test_other_folds_still_print(self):
        paths = [p for p in ("read/", "es/read/", "offline/", "orientation/", "status/", "monthly/") if built(p)]
        # (each fold's own display: a page's own print rules may leave a whole part off — Monthly's report tips, the
        # orientation's presenting band —, as before round 50)
        own = f"""() => [...document.querySelectorAll('main details.card:not([open]):not({self.LEFT_OFF})')]
          .map((e) => [e.querySelector('summary').textContent.replace(/\\s+/g, ' ').trim().slice(0, 40), getComputedStyle(e).display])"""
        ctx = new_context(740, 1000)
        try:
            for path in paths:
                page = open_page(ctx, path)
                screen = page.evaluate(own)
                on_paper(page)
                paper = page.evaluate(own)
                with self.subTest(page=path):
                    self.assertGreater(len(screen), 0, "(closed folds on this page)")
                    self.assertEqual([t for (t, d), (_, d0) in zip(paper, screen) if d == "none" and d0 != "none"], [],
                                     "no closed fold of the screen is left off paper")
                page.close()
            page = open_page(ctx, "read/")
            past = page.evaluate(SHOWN, "details.read-past > summary")
            self.assertGreaterEqual(past, 3, "(Read lists its previous issues)")
            on_paper(page)
            self.assertEqual(page.evaluate(SHOWN, "details.read-past > summary"), past, "Read prints its previous issues' summaries")
            self.assertRegex(page.evaluate("document.querySelector('details.read-past > summary').innerText"), r"\d", "month and stories")
        finally:
            ctx.close()

    def test_section_links_elsewhere_still_print(self):
        """The links beside a section's heading are left off an event's page only: Home's "Read both magazines",
        About's "See the full update status" … print as before."""
        # (the links with words: About's booth heading has an icon-only "link to this part", off paper since before)
        words = "() => [...document.querySelectorAll('main .section-head-actions > a')].filter((e) => e.textContent.trim() && e.getClientRects().length).length"
        ctx = new_context(740, 1000)
        try:
            for path in ("", "about/"):
                page = open_page(ctx, path)
                screen = page.evaluate(words)
                on_paper(page)
                with self.subTest(page=path or "/"):
                    self.assertGreater(screen, 0)
                    self.assertEqual(page.evaluate(words), screen)
                page.close()
        finally:
            ctx.close()


class Folds(unittest.TestCase):
    def test_contribute_prints_its_answers(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = new_context(740, 1000, lang=lang)
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "contribute/")
                    answer = "details.read-faq:not([open]) > p"
                    toggles = "details.read-more > summary.btn-ghost"
                    # (a closed details' content keeps its boxes, skipped from drawing — content-visibility: hidden —, so
                    # checkVisibility(), not getClientRects, says whether it shows)
                    seen = f"() => [...document.querySelectorAll('{answer}')].filter((e) => e.checkVisibility()).length"
                    self.assertGreaterEqual(page.evaluate(f"document.querySelectorAll('{answer}').length"), 6)
                    self.assertEqual(page.evaluate(seen), 0, "closed on the screen")
                    on_paper(page)
                    self.assertGreaterEqual(page.evaluate(seen), 6, "every question prints its answer")
                    self.assertEqual(page.evaluate(SHOWN, toggles), 0, "no 'Show all' toggle on paper")
                finally:
                    ctx.close()


class Notice(unittest.TestCase):
    WHERE = r"""() => {
      const shown = [...document.querySelectorAll('.site-footer-notice')].filter((e) => e.getClientRects().length);
      const n = shown[0], h = document.querySelector('.site-header').getBoundingClientRect(), m = document.querySelector('main').getBoundingClientRect();
      const footer = [...document.querySelectorAll('.site-footer *')].filter((e) => e.getClientRects().length && !n.contains(e) && !e.contains(n)
        && e.getBoundingClientRect().height > 0);
      return { n: shown.length, top: n.getBoundingClientRect().top, bottom: n.getBoundingClientRect().bottom, header: h.bottom,
               main: m.top, other: footer.length };
    }"""
    LAST = r"""() => {
      const skip = (k) => ['SCRIPT', 'TEMPLATE', 'DIALOG', 'STYLE'].includes(k.tagName) || (k.tagName === 'DIV' && k.hasAttribute('data-nosnippet'))
        || k.matches('nav.section');
      const kids = [...document.querySelector('main').children].filter((k) => !skip(k));
      return getComputedStyle(kids[kids.length - 1]).paddingBottom;
    }"""

    def test_once_above_the_page(self):
        paths = ["", "events/", "meetings/", "shop/", "es/contribute/", "orientation/role/", event_page() or "about/"]
        ctx = new_context(740, 1000)
        try:
            for path in paths:
                page = open_page(ctx, path)
                on_paper(page)
                w = page.evaluate(self.WHERE)
                with self.subTest(page=path):
                    self.assertEqual(w["n"], 1, "the notice prints once")
                    self.assertGreaterEqual(w["top"], w["header"] - 1, "under the site's name")
                    self.assertLessEqual(w["bottom"], w["main"] + 1, f"above the page, never alone after it: {w}")
                    self.assertEqual(w["other"], 0, "nothing else of the footer")
                page.close()
        finally:
            ctx.close()

    def test_no_blank_room_after_the_last_lines(self):
        paths = [p for p in (event_page(), "orientation/role/", "es/orientation/stories/", "meetings/") if p and built(p)]
        ctx = new_context(740, 1000)
        try:
            for path in paths:
                page = open_page(ctx, path)
                on_paper(page)
                with self.subTest(page=path):
                    self.assertEqual(page.evaluate(self.LAST), "0px", "the last section keeps no bottom padding on paper")
                page.close()
        finally:
            ctx.close()


class PrintOnly(unittest.TestCase):
    # a template's print-only lines (hidden print:block / print:inline …): hidden on the screen, every one on paper — none
    # inside what the print rules hide (the hero's actions, the card buttons, the menus, the sections left off …)
    LINES = r"""() => [...document.querySelectorAll('main [class*="print:block"], main [class*="print:inline"], main [class*="print:flex"]')]
      .filter((e) => !e.closest('template, details:not([open]), [hidden]'))
      .map((e) => ({ text: e.textContent.replace(/\s+/g, ' ').trim().slice(0, 60), shown: e.checkVisibility() }))"""

    def test_print_only_lines_print(self):
        paths = [p for p in ("meetings/", "es/meetings/", "events/", "events/series/committee-meeting/", "es/events/series/committee-meeting/",
                             event_page(), "bulletin/") if p and built(p)]
        ctx = new_context(740, 1000)
        seen = 0
        try:
            for path in paths:
                page = open_page(ctx, path)
                on_screen(page)
                screen = page.evaluate(self.LINES)
                on_paper(page)
                paper = page.evaluate(self.LINES)
                with self.subTest(page=path):
                    self.assertEqual([x["shown"] for x in screen], [False] * len(screen), f"hidden on the screen: {screen}")
                    self.assertEqual([x for x in paper if not x["shown"]], [], "every print-only line prints")
                seen += len(paper)
                page.close()
        finally:
            ctx.close()
        self.assertGreater(seen, 0, "(Meetings prints its addresses from print-only lines)")

    def test_the_heros_buttons_stay_off_paper(self):
        """Join on Google Meet, Add to calendar, … in the hero: never on paper (the committee meeting's join address prints
        from its own line — a Join link brought back would print it twice)."""
        paths = [p for p in ("events/series/committee-meeting/", event_page(), "meetings/") if p and built(p)]
        ctx = new_context(740, 1000)
        try:
            for path in paths:
                page = open_page(ctx, path)
                on_screen(page)
                screen = page.evaluate(SHOWN, ":is(.gv-hero, .page-hero) .hero-actions > *")
                on_paper(page)
                with self.subTest(page=path):
                    self.assertGreater(screen, 0, "(the hero has buttons on the screen)")
                    self.assertEqual(page.evaluate(SHOWN, ":is(.gv-hero, .page-hero) .hero-actions > *"), 0)
                    if path.startswith("events/series/committee-meeting"):
                        rooms = page.evaluate(r"() => document.body.innerText.match(/meet\.google\.com\/[a-z-]+/g) || []")
                        self.assertLessEqual(len(rooms), 1, f"the room's address prints once at most: {rooms}")
                page.close()
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
