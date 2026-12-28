"""Round 37 · the event pages on the built site, in a real browser at a phone's width (390 px): an indexable event's
own page (with its Event), a monthly series' date, the series' own page (/events/series/<key>/) and — when
the build has one — a cancelled event's notice (tests/browser/__init__.py says how to run these; they share
test_site_in_browser.py's site server and browser). The build and its markup on their own: tests/test_r37_event_pages.py.

  * Phones   — no page scrolls sideways, no script error, every button and button-like link at least 44 px tall (a
               finger's target); since round 54 the Details (when, where, how to join: .evp-facts-card) come FIRST,
               right under the lede — before the "About this event" card, the flyer and everything else (until then
               the card came before the quick facts).
  * Bingo    — "Make the Bingo cards" opens the Bingo builder (/games/bingo/) already filled in with the event's name.
  * (round 37's fixer) on a phone an event's own page shows its flyer — since round 54 LARGE, in a section of its own
    under the "About this event" card (the column's width: until then a 120 px thumbnail in the card) — and the
    similar events' small flyers (since round 44 each flyer whole, never cropped: object-fit contain); the breadcrumb's
    links are 44 px wide too; the way back ("Back to the events list" at the page's foot, a.evp-back — until round 54
    the hero's "See all events") on the page of an event far down
    the list lands on its card at a desktop's width, though the cards are drawn only near the screen (committee.css
    content-visibility: committee.js reveal draws them all for the jump).

Skipped when the build has no such page.
"""
from __future__ import annotations

import re
import unittest
from urllib.parse import unquote

from .test_site_in_browser import S, new_context, open_page, setUpModule, tearDownModule  # noqa: F401


# What a page's own words say it has, whatever its markup shows of it (round 54): its hero's button to a meeting's room,
# and the line it prints its flyer's address from (hidden on a screen: .evp-paper-links). A check of the Details' link
# or of the large flyer picks its page by these, so a page that lost the link or the flyer FAILS the check — four
# checks had skipped themselves ("no event page with a flyer in this build") once the markup they picked their page by
# was renamed.
HERO_JOIN = re.compile(r'<div class="hero-actions evp-hero-actions">\s*<a class="btn-light" href="https?://[^"]+" target="_blank"')
# …and its hero's "Directions" (a real street address: its Details then have a "Map" link)
HERO_MAP = re.compile(r'<a class="btn-on-dark" href="https://www\.google\.com/maps/search/[^"]*" target="_blank"')
PAPER_FLYER = re.compile(r'class="evp-paper-links[^"]*"[^>]*>\s*<span class="block">[^<]*<span class="break-all" translate="no">drive\.google\.com/file/d/')


def pick() -> dict:
    """The pages to check, from the built site's sitemap: {kind: path} — "hub" a series' page, "date" its next date's
    page, "notice" a cancelled event's, "leaf" an indexable event's page with its Event and its Bingo cards' link (a
    row of "Useful links", or the foot's line), "flyer" the first event's page with its flyer large ("paper": the
    first one still to come that prints a flyer's address — a page with a flyer, whatever it shows of it; "small": the
    first one that is over with its flyer small), "flyers" the first one whose "Similar events" show other events'
    flyers (a workshop's), "far" the last event's page still to come (the event furthest down /events/).
    (round 54's fourth review) "flyer", on a day when no event of its own shows a large flyer: the first date of a
    series that does (a date's page shows its series' flyer in the same section, by the same macro). Without it the
    two flyer checks skipped — "no event page with a flyer in this build" — from the day the last event with a flyer
    of its own was over (February 2027 with December's data), while forty pages of the build showed a large one."""
    site = S["site"]
    locs = re.findall(r"<loc>([^<]*)</loc>", (site / "sitemap.xml").read_text(encoding="utf-8"))
    out: dict[str, str] = {}
    date_flyer = ""                           # (the first date of a series with a large flyer, still to come)
    for loc in locs:
        m = re.search(r"/(events/(?:series/)?[a-z0-9][a-z0-9-]*/)$", loc)
        if not m:
            continue
        path = m.group(1)
        page = (site / path / "index.html").read_text(encoding="utf-8")
        body = page[page.index("<body"):]
        if path.startswith("events/series/"):
            out.setdefault("hub", path)
            # (its next date's card, the first thing of its ONE dates section: .evp-next-date — its <li> with whatever
            # attributes it carries: since round 54's review it is a size container, <li class="evp-mini-cell">, and
            # the pattern — which asked for a bare <li> — found no date at all: the check went on without one, in
            # silence. Phones.test_at_390 now fails when a series' page has a next date and none was found.)
            dates = re.search(r'<ul class="[^"]*\bevp-next-date\b[^"]*"[^>]*>\s*<li\b[^>]*>\s*<a href="([^"]+)" class="card card-link', body)
            if dates and "date" not in out:
                out["date"] = re.sub(r"^/(?:[^/]+/)*?(events/)", r"\1", dates.group(1).split("#")[0]).lstrip("/")
        elif "data-ev-cancelled" in body:
            out.setdefault("notice", path)
        elif "/ev-recurring-" in "/" + path:
            if not date_flyer and 'class="evp-flyer-big"' in body and "evp-banner is-past" not in body:
                date_flyer = path
            continue                          # (since round 43 every date of a series is in the sitemap: "date", above)
        else:
            if "application/ld+json" in body and "data-evp-bingo" in body:
                out.setdefault("leaf", path)
            # (round 54) its own flyer, large — and a page whose "Similar events" show other events' flyers as tiles
            # (round 54's review: large only while the event is to come — once it is over its flyer is small, "small":
            # so only a page still to come that prints a flyer's address owes the large one, "paper")
            if 'class="evp-flyer-big"' in body:
                out.setdefault("flyer", path)
            if 'class="evp-flyer-small"' in body:
                out.setdefault("small", path)
            if PAPER_FLYER.search(body) and "evp-banner is-past" not in body:
                out.setdefault("paper", path)
            if 'class="evp-flyers"' in body and 'class="evp-mini-thumb"' in body:
                out.setdefault("flyers", path)
        if not path.startswith("events/series/") and "data-ev-cancelled" not in body and "evp-crumbs" in body \
                and "evp-banner is-past" not in body:
            out["far"] = path
    if "flyer" not in out and date_flyer:
        out["flyer"] = date_flyer
    return out


BUTTONS = """() => [...document.querySelectorAll('main :is(a, button, summary):is([class*="btn-"])')]
  .filter((el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width && r.height && s.visibility !== 'hidden' && !el.closest('[hidden], dialog, .cm-menu-panel'); })
  .map((el) => ({ h: el.getBoundingClientRect().height, t: (el.textContent || '').trim().slice(0, 40) }))
  .filter((b) => b.h < 43.5)"""


# (round 54) where the Details are: right under the lede and above everything else of the body — the "About this
# event" card, the flyer, the dates, "Useful links" (.evp-top-main, absent on a page with nothing but its Details),
# "More events" …
ORDER = """() => { const box = (s) => { const e = document.querySelector(s); return e ? e.getBoundingClientRect() : null; };
  const facts = box('.evp-facts-card'), lede = box('.evp-lede'), main = box('.evp-top-main');
  const later = [...document.querySelectorAll('.evp-page :is(article.evp-card, .evp-flyer-sec, .evp-dates, .evp-chips, .evp-useful, .evp-more, .evp-similar, .evp-month, #subscribe)')]
    .filter((e) => e.getClientRects().length).map((e) => Math.round(e.getBoundingClientRect().top));
  return { facts: facts && { top: facts.top, bottom: facts.bottom, rows: document.querySelectorAll('.evp-facts > div').length },
           lede: lede && lede.bottom, main: main && main.top, later }; }"""


class Phones(unittest.TestCase):
    def test_at_390(self):
        pages = pick()
        if not pages:
            self.skipTest("no event page in this build")
        # (round 54's second review) a picker that finds nothing is a failure, never a quiet "continue": a series' page
        # of the build with its next date's card (.evp-next-date) means there is a date's page to open
        if any("evp-next-date" in f.read_text(encoding="utf-8") for f in (S["site"] / "events" / "series").glob("*/index.html")):
            self.assertIn("date", pages, "a series' page shows its next date's card, and the check found no date's page to open")
        for kind in ("leaf", "date", "hub", "notice"):
            path = pages.get(kind)
            if not path:
                continue
            with self.subTest(kind=kind, path=path):
                ctx = new_context(390, 800)
                try:
                    errors: list[str] = []
                    page = open_page(ctx, path, errors)
                    r = page.evaluate("() => ({ scroll: document.scrollingElement.scrollWidth, width: document.documentElement.clientWidth })")
                    self.assertLessEqual(r["scroll"], r["width"], r)
                    self.assertEqual(page.evaluate(BUTTONS), [], "every button at least 44 px tall")
                    self.assertEqual(page.locator("h1").count(), 1)
                    if kind != "notice":
                        # (round 54) the Details first: right under the lede, before the card (Share, the outside
                        # pages) and every other part of the page — until then the card came before the quick facts
                        o = page.evaluate(ORDER)
                        self.assertTrue(o["facts"] and o["facts"]["rows"] >= 2, f"its Details: {o}")
                        self.assertIsNotNone(o["lede"], "its lede")
                        self.assertLessEqual(o["lede"], o["facts"]["top"] + 1, f"the Details come after the lede: {o}")
                        self.assertLess(o["facts"]["top"] - o["lede"], 60, f"…and right under it: {o}")
                        self.assertTrue(o["later"], f"the rest of the page: {o}")
                        self.assertGreaterEqual(min(o["later"]), o["facts"]["bottom"] - 1, f"nothing before the Details: {o}")
                        if o["main"] is not None:
                            self.assertGreaterEqual(o["main"], o["facts"]["bottom"] - 1, f"the card after the Details: {o}")
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()


CRUMBS = """() => [...document.querySelectorAll('.evp-crumbs a')].map((a) => { const r = a.getBoundingClientRect();
  return { w: r.width, h: r.height, t: a.textContent.trim() }; })"""


# the page's flyer pictures and how each is fitted in its box: its own, large (.evp-flyer-big-pic), the small ones of
# other events' cards (img.evp-mini-thumb) and the tiles of "Similar events" (.evp-flyer-pic)
# (… and a past event's own flyer, small — a.evp-flyer-small: its picture is an .evp-flyer-pic too)
FITS = """() => [...document.querySelectorAll('main .evp-flyer-big-pic img, main img.evp-mini-thumb, main .evp-flyer-pic img')]
  .map((i) => getComputedStyle(i).objectFit)"""


class PhoneFlyer(unittest.TestCase):
    def flyer_page(self, pages: dict) -> str:
        """The page with its flyer large — a page that prints a flyer's address and shows none is a failure, not a
        build without flyers."""
        path = pages.get("flyer")
        if not path:
            self.assertIsNone(pages.get("paper"), "this page has a flyer and does not show it large (a.evp-flyer-big)")
            self.skipTest("no event page with a flyer in this build")
        return path

    def test_the_flyer_and_the_breadcrumb_on_a_phone(self):
        pages = pick()
        path = self.flyer_page(pages)
        ctx = new_context(390, 800)
        try:
            page = open_page(ctx, path)
            # (round 54) ONE flyer, large enough to read: the column's width (up to 28rem), in a section of its own —
            # no thumbnail in the card, and no "View flyer" button for the same file beside it
            self.assertEqual(page.locator("main a.cm-flyer-thumb").count(), 0, "no thumbnail of it")
            big = page.locator('main section[aria-labelledby="evp-flyer-h"] a.evp-flyer-big')
            self.assertEqual(big.count(), 1, "its flyer once")
            self.assertEqual(page.locator("main .evp-card-btns a[data-cm-preview]").count(), 0,
                             "no button for the file the picture opens")
            pic = big.locator(".evp-flyer-big-pic")
            pic.scroll_into_view_if_needed()
            box = pic.bounding_box()
            self.assertTrue(box and 0.75 * 390 <= box["width"] <= 28 * 16 + 1 and box["height"] >= box["width"], box)
            # under the card's words and buttons (the "About this event" card, when the page has one), never beside them
            about = page.locator("main article.evp-card")
            if about.count():
                card = about.first.bounding_box()
                self.assertGreaterEqual(box["y"], card["y"] + card["height"] - 1)
                self.assertLessEqual(card["x"] + card["width"], 390 + 0.5, card)
            self.assertLessEqual(page.evaluate("document.scrollingElement.scrollWidth"), 390)
            for c in page.evaluate(CRUMBS):
                self.assertGreaterEqual(min(c["w"], c["h"]), 43.5, c)
        finally:
            ctx.close()

    def test_every_flyer_is_shown_whole(self):
        """(round 44) the whole flyer, never cropped — the event's own, large, and the small ones: the past events'
        cards and (since round 54) the tiles of "Similar events"."""
        pages = pick()
        paths = list(dict.fromkeys(p for p in (self.flyer_page(pages), pages.get("flyers"), pages.get("small")) if p))
        for path in paths:
            with self.subTest(path=path):
                ctx = new_context(390, 800)
                try:
                    page = open_page(ctx, path)
                    fits = page.evaluate(FITS)
                    self.assertTrue(fits)
                    self.assertEqual(set(fits), {"contain"})
                    self.assertLessEqual(page.evaluate("document.scrollingElement.scrollWidth"), 390)
                    # the other events' small flyers show too: beside a card's words, and as tiles two to a row
                    for el in page.locator("main img.evp-mini-thumb").all():
                        el.scroll_into_view_if_needed()
                        b = el.bounding_box()
                        self.assertTrue(b and b["width"] >= 40, b)
                    for el in page.locator("main .evp-flyers .evp-flyer-pic").all():
                        el.scroll_into_view_if_needed()
                        b = el.bounding_box()
                        self.assertTrue(b and b["width"] >= 120 and b["height"] >= 160, b)
                finally:
                    ctx.close()


class FarAnchor(unittest.TestCase):
    def test_the_way_back_lands_on_its_card(self):
        path = pick().get("far")
        if not path:
            self.skipTest("no event page in this build")
        ctx = new_context(1280, 900)
        try:
            page = open_page(ctx, path)
            # ("Back to the events list", at the page's foot — the hero's "See all events" until round 54)
            link = page.locator("main a.evp-back")
            self.assertEqual(link.count(), 1, "one way back")
            href = link.get_attribute("href")
            anchor = href.split("#", 1)[1] if "#" in href else ""
            if not anchor:
                self.skipTest(f"{path}: its way back goes to /events/ itself")
            link.click()
            page.wait_for_url(re.compile(r"/events/#"), timeout=30_000)
            page.wait_for_timeout(2500)        # (the layout settles; the jump's class goes after 1.5 s)
            top = page.evaluate("(id) => document.getElementById(id).getBoundingClientRect().top", anchor)
            self.assertTrue(-5 <= top < 900 * 0.6, f"{anchor}: its card's top at {top} px")
            page.mouse.wheel(0, 400)
            page.wait_for_timeout(300)
            again = page.evaluate("(id) => document.getElementById(id).getBoundingClientRect().top", anchor)
            self.assertLess(abs((top - again) - 400), 60, "a scroll later moves it by the scroll alone")
        finally:
            ctx.close()


class Bingo(unittest.TestCase):
    def test_the_card_comes_filled_in(self):
        path = pick().get("leaf")
        if not path:
            self.skipTest("no event page with a bingo card in this build")
        ctx = new_context(390, 800)
        try:
            page = open_page(ctx, path)
            link = page.locator("main a[data-evp-bingo]")
            href = link.get_attribute("href")
            event = unquote(re.search(r"[#&]event=([^&]+)", href).group(1))
            link.click()
            page.wait_for_url(re.compile(r"/games/bingo/#"), timeout=30_000)
            page.wait_for_function("() => { const i = document.getElementById('bgo-event'); return i && i.value; }", timeout=30_000)
            self.assertEqual(page.locator("#bgo-event").input_value(), event)
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
