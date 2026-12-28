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
                    lede, Details and "About this event" card (with their print-only lines: the Join link's address, the
                    flyer's, the outside pages'), but — since round 54's markup — no breadcrumb, card buttons, Join
                    button, flyer (large while the event is to come, small once it is over), "Useful links", "More
                    events", "Similar events", magazines of the month, a date's "All dates", calendar subscription,
                    way back, "Add to calendar", way on from a past event's banner ("The next one: …") or links
                    beside a section's heading ("Get ready" and "Coming up" until then); looked at on the pages of
                    the day's build that together show every one of those parts. (round 54's review) Its sheet
                    STARTS with the event: the Details begin right under the lede, on the first sheet — the card may
                    run on over a sheet's end between two rows, never inside one (kept whole, it missed the first
                    sheet and left it half empty). The committee meeting's
                    dates print every date — its full cards and its compact rows —, no menu, button or subscription —
                    a card is never cut (break-inside: avoid) and a year heading keeps with what follows (break-after:
                    avoid). (round 54's second review) The "About this event" card is whole on one sheet and its
                    heading stays with its words (as article.evp-card it was cut on two sheets in half the
                    printouts); the Details' "Map" and "All dates" — words without an address — are off paper; and
                    on WIDE paper (A4 landscape: 1046 × 717 inside its margins, where the site's rule for a side
                    column holds) the Details are a plain block too — never stuck, capped at the sheet's height or
                    faded: their last rows were missing from the sheet — in ONE column, first under the lede.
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

from browser.test_r37_event_page import HERO_JOIN, HERO_MAP, PAPER_FLYER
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


# What an event's page leaves off paper (main.css's round-50 print block, as round 54's markup has it) — each part: how
# the built page's HTML shows it has one, and what to look for in the browser. The first five are on every event's page
# still to come; the others on the pages whose data has them (an outside page, a flyer with a picture, a link to join,
# a kind with useful links, a workshop's similar events, a month with an issue out, a series' date).
OFF = {
    "crumbs": ("evp-crumbs", ".evp-crumbs"),
    "more": ('id="evp-coming-h"', "#evp-coming-h"),
    "subscribe": ('<div id="subscribe"', "div#subscribe"),
    "back": ("evp-back", "a.evp-back"),
    "menu": ('<details class="cm-menu">', "details.cm-menu"),
    "button": (re.compile(r'<div class="evp-btns evp-card-btns">\s*<a '), ".evp-btns > a"),
    "flyer": ('class="evp-flyer-big"', "a.evp-flyer-big"),
    # (round 54's review: once the event is over its flyer is small again, with "View flyer" beside it)
    "flyer small": ('class="evp-flyer-small"', "a.evp-flyer-small"),
    # (…and its banner's way on — "The next one: …", "See what is coming up": a link without its address)
    "way on": ('class="evp-banner-on print:hidden"', ".evp-banner-on"),
    "join": ('class="btn-primary btn-sm evp-join"', "a.evp-join[target]"),
    "useful": ('aria-labelledby="evp-prep-h"', 'section[aria-labelledby="evp-prep-h"]'),
    "similar": ('aria-labelledby="evp-similar-h"', 'section[aria-labelledby="evp-similar-h"]'),
    "month": ('aria-labelledby="evp-month-h"', 'section[aria-labelledby="evp-month-h"]'),
    "all dates": ("evp-chip-all", ".evp-chip-all"),
    # (round 54's second review: the Details' two links with an icon — "Map" under an address, "All dates" under a
    # series' rule in the "Part of" row —: words without their address)
    "map": ('<a class="evp-map" href=', "a.evp-map"),
}
ALWAYS = ("crumbs", "more", "subscribe", "back", "menu")


def parts_of(html: str) -> set[str]:
    """The parts of OFF an event page's HTML has."""
    return {k for k, (mark, _) in OFF.items() if (mark.search(html) if isinstance(mark, re.Pattern) else mark in html)}


def event_pages() -> tuple[list[str], set[str]]:
    """The English event pages to print — the fewest, in the build's own order, that together show every part of OFF
    the day's build has: the events still to come first (each has its hero's menu), then those that are over (a
    workshop's "Similar events" may be on such a page only) — and the parts the build has at all. ([], set()) for a
    build without an event page still to come."""
    found = []
    for f in sorted((S["site"] / "events").glob("*/index.html")):
        html = f.read_text(encoding="utf-8")
        if "evp-crumbs" in html and 'http-equiv="refresh"' not in html and "data-ev-cancelled" not in html:
            found.append((f"events/{f.parent.name}/", parts_of(html), 'class="evp-banner is-past"' in html))
    ahead = [x for x in found if not x[2]]
    if not ahead:
        return [], set()
    has = set().union(*(p for _, p, _ in found))
    # (what the pages SAY they have, whatever marks their markup carries — test_r37_event_page.py: a hero's button to
    # a meeting's room means a link to join in the Details, a printed flyer's address a flyer; a breadcrumb through a
    # series' page a date of that series, with its "All dates". Were such a part's markup renamed, it would be missing
    # from `has` and pass unprinted: it is asked for by name here, and the check then fails on "never printed")
    for f in sorted((S["site"] / "events").glob("*/index.html")):
        html = f.read_text(encoding="utf-8")
        if "evp-crumbs" not in html or 'http-equiv="refresh"' in html or "data-ev-cancelled" in html:
            continue
        crumbs = html[html.index('<nav class="evp-crumbs"'):]
        # (a page that prints its flyer's address has a flyer: large while it is to come, small once it is over)
        over = 'class="evp-banner is-past"' in html
        # (…and a hero that offers Directions means a "Map" link in the Details, a date of a series its "Part of" row
        # with "All dates": both are a.evp-map)
        dated = "/events/series/" in crumbs[:crumbs.index("</nav>")]
        has |= ({"join"} if HERO_JOIN.search(html) else set()) \
            | ({"flyer small" if over else "flyer"} if PAPER_FLYER.search(html) else set()) | ({"way on"} if over else set()) \
            | ({"all dates"} if dated else set()) | ({"map"} if dated or HERO_MAP.search(html) else set())
    chosen, covered = [], set()
    for path, parts, _ in [*ahead, *(x for x in found if x[2])]:
        if parts - covered:
            chosen.append(path)
            covered |= parts
    return chosen, has


def event_page() -> str:
    """The first English event page still to come that the checks print (event_pages); "" for none in this build."""
    pages, _ = event_pages()
    return pages[0] if pages else ""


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
    def test_an_event_prints_the_event(self):
        pages, has = event_pages()
        if not pages:
            self.skipTest("no event page still to come in this build")
        seen: set[str] = set()
        cards = 0
        ctx = new_context(740, 1000)
        try:
            for path in pages:
                page = open_page(ctx, path)
                screen = {k for k, (_, sel) in OFF.items() if page.evaluate(SHOWN, sel)}
                links = page.evaluate(SHOWN, ".section-head-actions > a")
                card = page.evaluate(SHOWN, ".evp-card")
                seen |= screen
                on_paper(page)
                for k in sorted(screen):
                    with self.subTest(part=k, path=path):
                        self.assertEqual(page.evaluate(SHOWN, OFF[k][1]), 0, f"{OFF[k][1]} is left off paper ({path})")
                with self.subTest(part="the links beside a section's heading", path=path):
                    self.assertGreater(links, 0, "(\"See all events\" beside \"More events\" on the screen)")
                    self.assertEqual(page.evaluate(SHOWN, ".section-head-actions > a"), 0)
                # the event itself prints: its title, its lede, its Details — and its "About" card when it has one
                for sel in ("h1", ".evp-facts-card", ".evp-lede", *((".evp-card",) if card else ())):
                    with self.subTest(sel=sel, path=path):
                        self.assertGreater(page.evaluate(SHOWN, sel), 0, f"{sel} prints ({path})")
                # …with the addresses the buttons had: the Join link's (Details), the flyer's and the outside pages'
                for k, line in (("join", ".evp-fact-paper"), ("flyer", ".evp-paper-links"), ("flyer small", ".evp-paper-links"),
                                ("button", ".evp-paper-links")):
                    if k in screen:
                        with self.subTest(line=line, path=path):
                            self.assertGreater(page.evaluate(SHOWN, line), 0, f"{line} prints ({path})")
                # (round 54's review) the sheet starts with the event: its Details right under the lede (never 100px
                # of white under the title's line), free to run on over a sheet's end between two rows — rows that
                # are plain blocks on paper and never cut —, and no empty row of buttons left at a card's foot
                with self.subTest(part="the Details start the sheet", path=path):
                    top = page.evaluate("""() => { const q = (s) => document.querySelector(s), r = (e) => e.getBoundingClientRect();
                      const lede = q('.evp-lede'), banners = q('.evp-banners'), card = q('.evp-facts-card'), dl = q('.evp-facts'), hero = q('.gv-hero.evp-hero');
                      const above = [lede, banners].filter(Boolean).map((e) => r(e).bottom);
                      return { gap: Math.round(r(card).top - Math.max(...above)), under: Math.round(Math.min(r(lede).top, banners ? r(banners).top : 1e9) - r(hero).bottom),
                               card: getComputedStyle(card).breakInside, dl: getComputedStyle(dl).display,
                               rows: [...dl.children].map((d) => getComputedStyle(d).breakInside),
                               btnRows: [...document.querySelectorAll('.evp-btns')].filter((e) => e.getClientRects().length).length }; }""")
                    self.assertLessEqual(top["gap"], 40, f"the Details right under the lede ({path}: {top})")
                    self.assertLessEqual(top["under"], 24, f"no band of white under the hero ({path}: {top})")
                    self.assertNotEqual(top["card"], "avoid", f"the card may run on over a sheet's end ({path})")
                    self.assertEqual(top["dl"], "block", f"its rows are plain blocks on paper ({path})")
                    self.assertTrue(top["rows"] and set(top["rows"]) == {"avoid"}, f"a row is never cut ({path}: {top})")
                    self.assertEqual(top["btnRows"], 0, f"no empty row of buttons ({path})")
                # (round 54's second review) the "About this event" card is whole on ONE sheet and its heading stays
                # with its words — on two sheets in half the printouts until then, the heading alone at a sheet's foot
                if card:
                    with self.subTest(part="the About card is never cut", path=path):
                        about = page.evaluate("""() => { const c = document.querySelector('article.evp-card'), h = c.querySelector(':scope > .card-h');
                          return { card: getComputedStyle(c).breakInside, heading: h ? getComputedStyle(h).breakAfter : null }; }""")
                        self.assertEqual(about, {"card": "avoid", "heading": "avoid"}, f"the card whole, its heading with it ({path})")
                        cards += 1
                page.close()
        finally:
            ctx.close()
        # every part the day's build has was on the screen of one of the pages — none passed unseen
        self.assertTrue(set(ALWAYS) <= seen, f"on every event's page still to come: {sorted(set(ALWAYS) - seen)} not seen")
        self.assertEqual(sorted(has - seen), [], f"parts of the build's event pages never printed (pages: {pages})")
        if any('aria-labelledby="evp-about-h"' in built(p) for p in pages):
            self.assertGreater(cards, 0, "no \"About this event\" card looked at on paper")

    def test_the_details_print_whole_on_wide_paper(self):
        """(round 54's second review) Paper at least 64rem wide and 40rem tall inside its margins — A4 landscape,
        1046 × 717; Legal landscape; Letter landscape without margins — met the condition of the site's rule for a
        side column (sticky-aside), and the print rule meant to undo it lost to that utility: the Details column was
        stuck, capped at the sheet's height, a scroll box with a fade — 853px of rows in 613px, "Questions" and "Part
        of" not on the sheet (148 of 224 pages). In print media at that size the column is a plain block: static, no
        cap, nothing cut, no fade — on every page whose Details carry the utility, the tallest first, English and
        Spanish, and on the committee meeting's dates page. And the page is ONE column there, the Details right
        under the lede with their labels beside their values, as on a Letter sheet."""
        site = S["site"]
        sticky = []
        for f in sorted((site / "events").glob("**/index.html")):
            html = f.read_text(encoding="utf-8")
            if 'class="evp-top-facts sticky-aside"' in html and 'http-equiv="refresh"' not in html:
                sticky.append((html.count("<dt>"), f.parent.relative_to(site).as_posix() + "/"))
        if not sticky:
            # (a page whose Details have a main column beside them carries the utility: a series' page, a date of one)
            self.assertEqual([p.parent.name for p in (site / "events" / "series").glob("*/index.html")], [],
                             "these series' pages have a Details column, and none carries sticky-aside")
            self.skipTest("no event page whose Details stay in view in this build")
        paths = [p for _, p in sorted(sticky, key=lambda x: -x[0])[:4]]
        cm = "events/series/committee-meeting/"
        if built(cm) and cm not in paths:
            paths.append(cm)
        look = """() => { const f = document.querySelector('.evp-top-facts'), cs = getComputedStyle(f), fb = f.getBoundingClientRect();
          const rows = [...f.querySelectorAll('.evp-facts > div')], last = rows[rows.length - 1].getBoundingClientRect();
          const main = document.querySelector('.evp-top-main'), mb = main ? main.getBoundingClientRect() : null;
          // (what stands above the columns: the lede, a banner, the committee meeting's printed line of how to join)
          const above = Math.max(...[...document.querySelectorAll('.evp-lede, .evp-banners, .evp-paper-join')].filter((e) => e.getClientRects().length).map((e) => e.getBoundingClientRect().bottom));
          const first = rows[0], dt = first.querySelector('dt').getBoundingClientRect(), dd = first.querySelector('dd').getBoundingClientRect();
          return { wide: matchMedia('(width >= 64rem) and (height >= 40rem)').matches, utility: f.classList.contains('sticky-aside'),
                   position: cs.position, maxHeight: cs.maxHeight, overflowY: cs.overflowY, mask: cs.maskImage || cs.webkitMaskImage || 'none',
                   cut: f.scrollHeight - f.clientHeight, rows: rows.length, lastInside: last.bottom <= fb.bottom + 0.5,
                   underLede: fb.top - above, aboveMain: mb ? mb.top >= fb.bottom - 1 : true,
                   sameColumn: mb ? Math.abs(mb.left - f.querySelector('.evp-facts-card').getBoundingClientRect().left) < 2 : true,
                   labelBeside: Math.abs(dt.top - dd.top) < 6 && dd.left >= dt.right - 1 }; }"""
        looked = 0
        for lang in ("en", "es"):
            ctx = new_context(1046, 717, lang=lang)
            try:
                for path in paths:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + path)
                    screen = page.evaluate(look)
                    on_paper(page)
                    m = page.evaluate(look)
                    page.close()
                    with self.subTest(page=("es/" if lang == "es" else "") + path):
                        self.assertTrue(m["wide"] and m["utility"], f"(the sheet meets the utility's own condition: {m})")
                        self.assertEqual(screen["position"], "sticky", f"(on the screen, at this size, the column stays in view: {screen})")
                        self.assertEqual(m["position"], "static", f"not stuck on paper: {m}")
                        self.assertEqual((m["maxHeight"], m["overflowY"]), ("none", "visible"), f"never capped at the sheet's height: {m}")
                        self.assertEqual(m["mask"], "none", f"no fade over its last rows: {m}")
                        self.assertLessEqual(m["cut"], 1, f"nothing of it cut: {m}")
                        self.assertTrue(m["rows"] >= 2 and m["lastInside"], f"its last row on the sheet: {m}")
                        self.assertTrue(m["aboveMain"] and m["sameColumn"], f"ONE column on paper, the Details first: {m}")
                        self.assertLessEqual(m["underLede"], 40, f"…right under the lede: {m}")
                        self.assertTrue(m["labelBeside"], f"a label beside its value, as on a Letter sheet: {m}")
                    looked += 1
            finally:
                ctx.close()
        self.assertGreater(looked, 0)

    def test_the_committee_meetings_dates(self):
        path = "events/series/committee-meeting/"
        if not built(path):
            self.skipTest("no committee meeting ahead in this build")
        ctx = new_context(740, 1000)
        try:
            page = open_page(ctx, path)
            # (round 54) a date is a full card (a guest speaker, a flyer of its own) or a compact row: each an <li>
            # with its anchor — every one of them prints (every one the screen shows: a date over since the build
            # hides itself, data-cm-expire — a meeting night, after the meeting)
            self.assertEqual(page.evaluate("document.querySelectorAll('#evp-all-dates :is(.cm-event, li.evp-cm-row)').length"),
                             page.evaluate("document.querySelectorAll('#evp-all-dates li[id^=\"ev-committee-\"]').length"),
                             "a card or a row for every date")
            dates = page.evaluate(SHOWN, '#evp-all-dates li[id^="ev-committee-"]')
            self.assertGreater(dates, 0)
            for sel in ("details.cm-menu", "#evp-all-dates details.cm-menu > summary", "div#subscribe"):
                self.assertGreater(page.evaluate(SHOWN, sel), 0, f"{sel} on the screen")
            on_paper(page)
            self.assertEqual(page.evaluate(SHOWN, '#evp-all-dates li[id^="ev-committee-"]'), dates, "every date prints")
            self.assertEqual(page.evaluate(SHOWN, '#evp-all-dates li[id^="ev-committee-"] time'), dates, "…with its day")
            for sel in ("a.cm-flyer-thumb", "a.evp-flyer-big", "details.cm-menu", ".cm-subscribe", "div#subscribe", ".evp-crumbs",
                        "#evp-all-dates .cm-ev-btns > a", "#evp-all-dates a[data-cm-preview]", "#evp-all-dates button",
                        ".evp-btns > a", "a.evp-join[target]", "a.evp-back", ".evp-more"):
                with self.subTest(sel=sel):
                    self.assertEqual(page.evaluate(SHOWN, sel), 0, f"{sel} is left off paper")
            for sel in ("h1", ".evp-lede", ".evp-facts-card", ".evp-card", ".evp-paper-join"):
                with self.subTest(sel=sel):
                    self.assertGreater(page.evaluate(SHOWN, sel), 0, f"{sel} prints")
            cards = page.evaluate("document.querySelectorAll('#evp-all-dates .cm-event').length")
            if cards:
                self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('#evp-all-dates .cm-event')).breakInside"), "avoid")
            self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.evp-all-year')).breakAfter"), "avoid")
            # (round 54's second review) …its "About" card whole and its heading with it; no "Map" word without an address
            self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('article.evp-card')).breakInside"), "avoid")
            self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('article.evp-card > .card-h')).breakAfter"), "avoid")
            self.assertEqual(page.evaluate(SHOWN, "a.evp-map"), 0, "a.evp-map is left off paper")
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
        # (round 54: every event page the printout check opens — between them the Details' Join link's line, the
        # flyer's and the outside pages' — and their Spanish twins)
        events = [pre + p for p in event_pages()[0] for pre in ("", "es/")]
        paths = [p for p in ("meetings/", "es/meetings/", "events/", "events/series/committee-meeting/", "es/events/series/committee-meeting/",
                             *events, "bulletin/") if p and built(p)]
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
        # (an event still to come: the first page of the printout check's — each of them has its hero's menu)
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
