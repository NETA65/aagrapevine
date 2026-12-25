"""The /events/ list since its redesign (November 2026), on the built site in a real browser (tests/browser/__init__.py
says how to run these; they share test_site_in_browser.py's site server and browser). The markup on its own:
tests/test_events_series_cards.py; the filters on a page stand-in: tests/test_r30_events_list.py.

  * Phone   — at 390 × 844 (touch), English and Spanish: the first one-off event's card starts within the page's first
              2,400px (it was ~2,900px below "Our monthly meetings" and the weekly meetings, on a page ~33,000px
              tall, a card for every date of every monthly series). Since round 46 the page's length is checked apart
              from its one-off events' list, which grows with each event the committee adds (the four Area Chairs
              Service Meetings of 2027 took the page past the 16,000px it was held under: ~400px a card, 16px between
              two cards, ~94px for a new month's heading — the list is measured from its first month's heading to its
              last card, so all of that is left out): the rest of the page — hero, filters, the series' cards, the
              weekly meetings, past events — under REST_MAX, 9,000px (7,500–7,750 in December 2026), each one-off card
              under 600px on average, and fewer than 60 of them (a card for each series' date would add over 80);
              "Next up" shows three events, each a link to a card on the page; "Save the
              date" shows under the hero; the "Next 5 weeks" calendar is folded under its heading near the top, its
              button opens it (aria-expanded) and closes it again; no script error.
  * Desktop — at 1280 × 800: the calendar is the sidebar (to the right of the list, its button hidden), "Next up" is
              not shown (the sidebar says it). A cancelled card's date tile (never faded): its month, day and weekday
              at 4.5:1 or more on the tile, light and dark, English and Spanish.
  * Filters — the "Workshops" chip shows only workshops, its kind in the address (?kind=workshop) so the view can be
              shared; picking it again shows every card; a language picked with it narrows them; an address with
              ?kind=…&lang=… opens with them picked; nothing picked: "Clear filters" is hidden, with one picked it shows.
              The old ?filter=neta (its "NETA 65 events" chip) shows ours and the committee meetings, its chip
              pressed; pressing it shows every card and drops it from the address (round 38: the chip is always
              there, so it can be picked again). The old ?filter=calendar shows what its chip showed: every card of
              the GV & LV calendars' group (La Viña's monthly workshop and the weekly open meetings too). (Round 38b)
              The chips are one choice, English and Spanish: "NETA 65 events" then "GV & LV calendars" shows the
              calendars' cards (it showed "No events match", both chips pressed), and back; every kind's chip picked
              after the NETA 65 chip shows as many cards as its count said; the address says the chip picked
              (?filter=neta or ?kind=…, never both), an old one with both keeps the kind; away and back: as it was.
  * Fallback — (round 38b) committee.js blocked while Alpine loads, English and Spanish, 1280 and 390px: every card,
              every month, "Every month" and "Every week" show (the list was blank), the filters are hidden, no page
              scrolls sideways and no expression of the list fails (Alpine's errors of other components — a card's
              cmMeeting — aside); with committee.js, no expression error at all; without JavaScript every card shows.
  * Large   — (round 38) at 115 / 130 / 150 % text (and relaxed spacing) on 320–414px phones, English and Spanish:
              "Next 5 weeks" never sits under "Show the calendar" (the button goes under it) and keeps most of the
              card's width; the hero's "Save the date" title keeps at least 8rem or the whole width (its date tile
              above it); no page scrolls sideways (round 55: with the longest titles in "Next up", on any day:
              long_titles.py). (Round 55) The list's cards at 115 / 130 / 150 % text and with relaxed spacing,
              320–1280px, with the day's titles, with the longest ones, and with each of these beside a flyer
              (whichever events have one that day): no word that fits its card is broken in two (an e-mail or web
              address may be), no page scrolls sideways; a window made narrower takes its cards with it.
  * Links   — (round 38) an old link to a committee meeting's later date (/events/#ev-committee-…) opens that date
              on the committee meeting's dates page; the date its card shows stays on /events/; an old #month-… of a
              month with only monthly dates lands on "Every month"; a link to a past event's row brings it in view.
              The dates page: every date — a card, or since round 54 a compact row for a date with nothing of its
              own — with its own Add to calendar (its full links once opened), no page
              scrolling sideways. A link to a later date there (its Share button's; an old /events/ link sent on, the
              last date too) lands on that date's card with smooth scrolling on, phone and desktop — the page comes
              with every card drawn (cm-cv-all), so without JavaScript too; once the landing has settled it lets the
              cards far off the screen go undrawn again and the date stays where it landed. The calendar
              subscription: /events/#subscribe (/meetings/, /stay-updated/ and Home's calendar card — when Home
              lists fewer than three events — link there) lands on it, and so does a series page's "Subscribe to
              every date" (its hero's button since round 54 — a line of its "Add to calendar" menu until then —: its
              own card, #subscribe), on a monthly series' page and on the committee meeting's dates page.
  * Pages   — an event's own page at 390px: Add to calendar and Directions in the hero, above the fold. A series'
              card's "See all dates" lands on its page's dates (#evp-all-dates), every date there a link to a page of
              the site.
"""
from __future__ import annotations

import re
import unittest

from .long_titles import DATED_CARDS, LIST_CARDS, LIST_HOLDS, NEXT_UP, WIDEST, broken, give_flyers, put_titles
from .test_r38_large_text import SPLIT_FITTING
from .test_site_in_browser import S, SIDEWAYS, contrast, new_context, open_page, setUpModule, tearDownModule, url  # noqa: F401


def phone(lang: str = "en"):
    return S["browser"].new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                    device_scale_factor=2, reduced_motion="reduce", service_workers="block",
                                    timezone_id="America/Chicago", locale="es-US" if lang == "es" else "en-US")


# the cards shown: their id (a series' card or a weekly meeting's has its kind), top (page px), kind
CARDS = """() => [...document.querySelectorAll('li[data-group]')].filter((li) => li.getClientRects().length)
  .map((li) => ({ id: li.id || li.dataset.kind, kind: li.dataset.kind, lang: li.dataset.lang, group: li.dataset.group, cancelled: li.hasAttribute('data-ev-cancelled'),
                  oneOff: !li.closest('#ev-pinned, #ev-weekly'), top: Math.round(li.getBoundingClientRect().top + scrollY) }))"""


# (round 46) the one-off events (those CARDS calls oneOff: outside "Every month" and "Every week"): `span`, their list
# shown — from its first month's heading to its last month's last card, so the cards, the gaps between them and the
# month headings, everything that grows with each event the committee adds (a card ~400px, 16px between two cards of a
# month, ~94px more for a new month's heading) —, and `cards`, the cards' own heights together
ONE_OFF = """() => {
  const cards = [...document.querySelectorAll('li[data-group]')]
    .filter((li) => li.getClientRects().length && !li.closest('#ev-pinned, #ev-weekly'));
  const months = [...document.querySelectorAll('section.cm-month')].filter((m) => m.getClientRects().length);
  return { cards: Math.round(cards.reduce((sum, li) => sum + li.getBoundingClientRect().height, 0)),
           span: months.length ? Math.round(months[months.length - 1].getBoundingClientRect().bottom - months[0].getBoundingClientRect().top) : 0 };
}"""


# (round 46) the phone page's length without its one-off events' list (7,524px English, 7,740px Spanish in December 2026)
REST_MAX = 9000


class Phone(unittest.TestCase):
    def test_what_is_new_comes_first(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = phone(lang)
                errors: list[str] = []
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "events/", errors)
                    page.wait_for_timeout(300)
                    cards = page.evaluate(CARDS)
                    one_offs = [c for c in cards if c["oneOff"]]
                    self.assertTrue(one_offs)
                    self.assertLess(one_offs[0]["top"], 2400, one_offs[0])
                    # the series and the weekly meetings after every one-off event
                    series_top = page.evaluate("Math.round(document.getElementById('ev-pinned').getBoundingClientRect().top + scrollY)")
                    self.assertGreater(series_top, max(c["top"] for c in one_offs))
                    # (round 46) the page's length without its one-off events' list (the committee's to add), each card's
                    # and their number — see the top of this file
                    height = page.evaluate("document.documentElement.scrollHeight")
                    one_off = page.evaluate(ONE_OFF)
                    self.assertGreaterEqual(one_off["span"], one_off["cards"], one_off)
                    self.assertLess(height - one_off["span"], REST_MAX, (height, one_off, len(one_offs)))
                    self.assertLess(one_off["cards"] / len(one_offs), 600, (one_off, len(one_offs)))
                    self.assertLess(len(one_offs), 60, "a monthly series' dates are entries of its card, never cards")
                    # Next up: three shown, each to a card of the page
                    nu = page.evaluate("""() => [...document.querySelectorAll('#ev-nextup li')].filter((li) => li.getClientRects().length)
                      .map((li) => { const a = li.querySelector('a'); const id = decodeURIComponent(a.getAttribute('href').slice(1));
                                     return { id, there: !!document.getElementById(id) }; })""")
                    self.assertEqual(len(nu), 3, nu)
                    self.assertTrue(all(x["there"] for x in nu), nu)
                    self.assertTrue(page.locator("#ev-nextup").is_visible())
                    # "Save the date" under the hero
                    self.assertTrue(page.locator("#ev-aside-title").is_visible())
                    # the calendar: folded near the top, its button opens and closes it
                    toggle = page.locator("[data-ev-cal-toggle]")
                    self.assertTrue(toggle.is_visible())
                    self.assertEqual(toggle.get_attribute("aria-expanded"), "false")
                    self.assertFalse(page.locator("#ev-cal-body").is_visible())
                    self.assertLess(page.evaluate("document.getElementById('ev-cal').getBoundingClientRect().top + scrollY"), one_offs[0]["top"])
                    toggle.tap()
                    self.assertEqual(toggle.get_attribute("aria-expanded"), "true")
                    self.assertTrue(page.locator("#ev-cal-body").is_visible())
                    toggle.tap()
                    self.assertFalse(page.locator("#ev-cal-body").is_visible())
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()


class Desktop(unittest.TestCase):
    def test_the_calendar_is_the_sidebar(self):
        ctx = new_context(1280, 800)
        errors: list[str] = []
        try:
            page = open_page(ctx, "events/", errors)
            r = page.evaluate("""() => { const b = (s) => document.querySelector(s).getBoundingClientRect();
              return { cal: b('#ev-cal').left, main: b('.ev-main').right, toggle: document.querySelector('[data-ev-cal-toggle]').getClientRects().length,
                       body: document.getElementById('ev-cal-body').getClientRects().length, nextup: document.getElementById('ev-nextup').getClientRects().length }; }""")
            self.assertGreater(r["cal"], r["main"] - 1, "beside the list, on its right")
            self.assertEqual((r["toggle"], r["nextup"]), (0, 0))
            self.assertGreater(r["body"], 0)
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_a_cancelled_cards_date_keeps_its_contrast(self):
        for theme in ("light", "dark"):
            for pre in ("", "es/"):
                with self.subTest(theme=theme, lang=pre or "en"):
                    ctx = new_context(1280, 900, lang="es" if pre else "en", theme=theme)
                    try:
                        page = open_page(ctx, pre + "events/")
                        found = page.evaluate("""() => [...document.querySelectorAll('.ev-cancelled .cm-date-tile')]
                          .filter((t) => t.getClientRects().length).flatMap((t) => [...t.children].map((s) => {
                            const rgb = (c) => (c.match(/[\\d.]+/g) || []).slice(0, 4).map(Number);
                            const cs = getComputedStyle(s), ts = getComputedStyle(t);
                            return { text: s.textContent.trim(), fg: rgb(cs.color), bg: rgb(ts.backgroundColor), opacity: ts.opacity };
                          }))""")
                        if not found:
                            self.skipTest("no cancelled event in the day's data")
                        for f in found:
                            self.assertEqual(f["opacity"], "1", f)
                            self.assertFalse(len(f["bg"]) == 4 and f["bg"][3] < 1, f"an opaque tile: {f}")
                            self.assertGreaterEqual(contrast(f["fg"], f["bg"]), 4.5, f)
                    finally:
                        ctx.close()


def unfold(page) -> None:
    """A year folded behind "Show 2028 dates (n)" (none in some builds): opened, so every card a chip counts shows."""
    more = page.locator(".cm-ev-more button")
    if more.count() and more.is_visible():
        more.click()
        page.wait_for_timeout(200)


class Filters(unittest.TestCase):
    def test_kind_language_and_the_address(self):
        ctx = new_context(1280, 900)
        errors: list[str] = []
        try:
            page = open_page(ctx, "events/", errors)
            page.wait_for_timeout(300)
            everything = page.evaluate(CARDS)
            self.assertFalse(page.locator(".ev-clear").is_visible())
            page.locator('[data-ev-kind="workshop"]').click()
            page.wait_for_timeout(200)
            shown = page.evaluate(CARDS)
            self.assertTrue(shown)
            # (a card of two kinds — La Viña's monthly workshop is one of the GV & LV calendars' too: "workshop calendar")
            self.assertTrue(all("workshop" in c["kind"].split() for c in shown), shown)
            self.assertIn("kind=workshop", page.url)
            self.assertEqual(page.locator('[data-ev-kind="workshop"]').get_attribute("aria-pressed"), "true")
            self.assertTrue(page.locator(".ev-clear").is_visible())
            # with a language: only those held in it
            langs = sorted({c["lang"] for c in shown})
            page.select_option('select[data-ev-facet="lang"]', langs[-1])
            page.wait_for_timeout(200)
            narrowed = page.evaluate(CARDS)
            self.assertTrue(narrowed)
            self.assertEqual({("workshop" in c["kind"].split(), c["lang"]) for c in narrowed}, {(True, langs[-1])})
            self.assertIn(f"lang={langs[-1]}", page.url)
            # the same chip again: every kind (the language stays)
            page.locator('[data-ev-kind="workshop"]').click()
            page.wait_for_timeout(200)
            self.assertNotIn("kind=", page.url)
            page.locator(".ev-clear").click()
            page.wait_for_timeout(200)
            self.assertEqual(len(page.evaluate(CARDS)), len(everything))
            self.assertNotIn("?", page.url.split("#")[0])
            # an address with filters: they are picked on arrival
            again = open_page(ctx, "events/?kind=workshop&lang=" + langs[-1], errors)
            again.wait_for_timeout(300)
            self.assertEqual({("workshop" in c["kind"].split(), c["lang"]) for c in again.evaluate(CARDS)}, {(True, langs[-1])})
            self.assertEqual(again.locator('select[data-ev-facet="lang"]').input_value(), langs[-1])
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_the_old_neta_address(self):
        ctx = new_context(1280, 900)
        errors: list[str] = []
        try:
            page = open_page(ctx, "events/", errors)
            page.wait_for_timeout(300)
            everything = page.evaluate(CARDS)
            page = open_page(ctx, "events/?filter=neta", errors)
            page.wait_for_timeout(300)
            shown = page.evaluate(CARDS)
            self.assertTrue(shown)
            self.assertTrue(all("neta" in c["group"].split() for c in shown), shown)
            self.assertEqual(len(shown), len([c for c in everything if "neta" in c["group"].split()]))
            chip = page.locator('button.chip[data-ev-group="neta"]')
            self.assertTrue(chip.is_visible())
            self.assertEqual(chip.get_attribute("aria-pressed"), "true")
            self.assertTrue(page.locator(".ev-clear").is_visible())
            self.assertIn("filter=neta", page.url)
            chip.click()
            page.wait_for_timeout(200)
            self.assertEqual(len(page.evaluate(CARDS)), len(everything))
            self.assertTrue(chip.is_visible(), "round 38: the chip stays, to be picked again")
            self.assertEqual(chip.get_attribute("aria-pressed"), "false")
            self.assertNotIn("filter=", page.url)
            chip.click()
            page.wait_for_timeout(200)
            self.assertEqual(len(page.evaluate(CARDS)), len(shown), "picked from the page")
            self.assertIn("filter=neta", page.url)
            # the old ?filter=calendar: every card of the GV & LV calendars' group, as its old chip
            page = open_page(ctx, "events/?filter=calendar", errors)
            page.wait_for_timeout(300)
            cal = page.evaluate(CARDS)
            self.assertEqual(sorted(c["id"] for c in cal), sorted(c["id"] for c in everything if "calendar" in c["group"].split()))
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_the_chips_are_one_choice(self):
        """(round 38b) "NETA 65 events" and then "GV & LV calendars" pressed both chips and showed "No events match"
        (?filter=neta&kind=calendar: no card of the calendars is ours) — the page's old chips replaced each other,
        and so do these: each chip picked lets the other go, its count is what it then shows, the address says the
        one picked; an address with both (shared before) keeps the kind and says so; back to the page: as it was."""
        for pre in ("", "es/"):
            with self.subTest(lang=pre or "en"):
                ctx = new_context(1280, 900, lang="es" if pre else "en")
                errors: list[str] = []
                try:
                    page = open_page(ctx, pre + "events/", errors)
                    page.wait_for_timeout(300)
                    neta, cal = page.locator('button.chip[data-ev-group="neta"]'), page.locator('button.chip[data-ev-kind="calendar"]')
                    if not (neta.count() and cal.count()):
                        self.skipTest("no NETA 65 chip or no GV & LV calendars chip in this build")
                    pressed = lambda: page.evaluate("() => [...document.querySelectorAll('#ev-filters .chip[aria-pressed=\"true\"]')]"
                                                    ".map((b) => b.dataset.evGroup ? 'neta' : b.dataset.evKind)")
                    count = lambda chip: int(chip.locator(".cm-chip-count").inner_text())
                    shown = lambda: [c for c in page.evaluate(CARDS) if not c["cancelled"]]
                    empty = lambda: page.locator(".ev-main .empty-state").evaluate_all("(es) => es.filter((e) => e.getClientRects().length).length")
                    unfold(page)
                    n_neta, n_cal = count(neta), count(cal)
                    neta.click()
                    page.wait_for_timeout(200)
                    self.assertEqual(pressed(), ["neta"])
                    self.assertEqual(count(cal), n_cal, "the calendars' chip counts what it shows once picked")
                    # the other chip: it alone, its cards, its count; the address says it
                    cal.click()
                    page.wait_for_timeout(200)
                    self.assertEqual(pressed(), ["calendar"])
                    got = shown()
                    self.assertTrue(got)
                    self.assertTrue(all("calendar" in c["kind"].split() for c in got), got)
                    self.assertEqual(len(got), n_cal)
                    self.assertEqual(empty(), 0, '"No events match" never shows for a chip with a count')
                    self.assertIn("kind=calendar", page.url)
                    self.assertNotIn("filter=", page.url)
                    self.assertEqual(count(neta), n_neta)
                    # and back: the NETA 65 chip lets the kind go
                    neta.click()
                    page.wait_for_timeout(200)
                    self.assertEqual(pressed(), ["neta"])
                    self.assertEqual(len(shown()), n_neta)
                    self.assertIn("filter=neta", page.url)
                    self.assertNotIn("kind=", page.url)
                    # every kind's chip, picked after the NETA 65 chip: what its count said
                    for k in page.evaluate("() => [...document.querySelectorAll('#ev-filters .chip[data-ev-kind]')].map((b) => b.dataset.evKind).filter(Boolean)"):
                        neta.click() if pressed() != ["neta"] else None
                        page.wait_for_timeout(100)
                        chip = page.locator(f'button.chip[data-ev-kind="{k}"]')
                        n = count(chip)
                        chip.click()
                        page.wait_for_timeout(150)
                        self.assertEqual((k, pressed(), len(shown())), (k, [k], n))
                    # "All": neither
                    page.locator('button.chip[data-ev-kind=""]').click()
                    page.wait_for_timeout(200)
                    self.assertEqual(pressed(), [""])
                    self.assertNotIn("?", page.url.split("#")[0])
                    # an address with both (shared before round 38b): the kind, and the address says so
                    page = open_page(ctx, pre + "events/?filter=neta&kind=calendar", errors)
                    page.wait_for_timeout(300)
                    unfold(page)
                    self.assertEqual(pressed(), ["calendar"])
                    self.assertEqual(len(shown()), n_cal)
                    self.assertNotIn("filter=", page.url)
                    self.assertIn("kind=calendar", page.url)
                    # away and back: the chip picked, its cards
                    page.locator('button.chip[data-ev-group="neta"]').click()
                    page.wait_for_timeout(200)
                    page.goto(url(pre + "about/"), wait_until="load")
                    page.go_back(wait_until="load")
                    page.wait_for_timeout(500)
                    unfold(page)
                    self.assertEqual(pressed(), ["neta"])
                    self.assertEqual(len(shown()), n_neta)
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()


# (round 38b) Alpine's expression errors, each with whether it is the list's own (its x-data element or an element
# whose nearest x-data is the list — never one of another component inside it, a card's cmMeeting): recorded from the
# page's first script on
ALPINE_WARNINGS = """(() => { window.__gvAlpine = []; const warn = console.warn;
  console.warn = function (msg, el) {
    try { if (String(msg).startsWith('Alpine Expression Error')) {
      const list = document.querySelector('section.ev-main'), own = el && el.closest ? el.closest('[x-data]') : null;
      window.__gvAlpine.push({ text: String(msg).split('\\n')[0], list: !!list && own === list }); } } catch (e) {}
    return warn.apply(this, arguments); }; })();"""
# every card, month and section of the list: how many there are, how many show; the filters shown or not
SHOWING = """() => { const vis = (e) => !!e && e.getClientRects().length > 0;
  const all = (s) => [...document.querySelectorAll(s)];
  return { cards: all('li[data-group]').length, shown: all('li[data-group]').filter(vis).length,
           months: all('section.cm-month').length, monthsShown: all('section.cm-month').filter(vis).length,
           series: vis(document.getElementById('ev-pinned')), weekly: vis(document.getElementById('ev-weekly')),
           filters: vis(document.getElementById('ev-filters')), sw: document.documentElement.scrollWidth, vw: innerWidth,
           warnings: window.__gvAlpine || [] }; }"""


class Fallback(unittest.TestCase):
    """(round 38b) committee.js not loaded while Alpine is (a download that failed or was blocked): the list was blank —
    every card's x-show asked a cmEvents that was not there; the page's stand-in (events.njk evStandIn) shows every
    card and month, as the page without JavaScript does, and hides the filters it cannot work."""

    def test_without_committee_js_every_card_shows(self):
        for pre in ("", "es/"):
            for w, h in ((1280, 900), (390, 844)):
                with self.subTest(lang=pre or "en", width=w):
                    ctx = new_context(w, h, lang="es" if pre else "en")
                    ctx.add_init_script(ALPINE_WARNINGS)
                    ctx.route(lambda u: "/assets/js/committee.js" in u, lambda route: route.abort())
                    try:
                        page = open_page(ctx, pre + "events/")
                        page.wait_for_timeout(500)
                        self.assertFalse(page.evaluate("() => document.documentElement.classList.contains('cm-js')"),
                                         "committee.js did not run")
                        self.assertTrue(page.evaluate("() => !!window.Alpine"), "Alpine did")
                        r = page.evaluate(SHOWING)
                        self.assertGreater(r["cards"], 0)
                        self.assertEqual((r["shown"], r["monthsShown"]), (r["cards"], r["months"]), "every card and month")
                        self.assertEqual((r["series"], r["weekly"], r["filters"]), (True, True, False))
                        self.assertLessEqual(r["sw"], r["vw"])
                        self.assertEqual([x["text"] for x in r["warnings"] if x["list"]], [], "no expression of the list fails")
                    finally:
                        ctx.close()

    def test_with_committee_js_the_list_is_its_own(self):
        """…and with committee.js the list is cmEvents as before: its filters, no expression error anywhere"""
        for pre in ("", "es/"):
            with self.subTest(lang=pre or "en"):
                ctx = new_context(1280, 900, lang="es" if pre else "en")
                ctx.add_init_script(ALPINE_WARNINGS)
                errors: list[str] = []
                try:
                    page = open_page(ctx, pre + "events/", errors)
                    page.wait_for_timeout(500)
                    r = page.evaluate(SHOWING)
                    self.assertTrue(r["filters"])
                    self.assertEqual(r["warnings"], [])
                    self.assertTrue(page.evaluate("() => document.documentElement.classList.contains('cm-ev-ready')"))
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()

    def test_without_javascript_every_card_shows(self):
        for pre in ("", "es/"):
            with self.subTest(lang=pre or "en"):
                ctx = S["browser"].new_context(viewport={"width": 390, "height": 844}, java_script_enabled=False,
                                               service_workers="block")
                try:
                    page = open_page(ctx, pre + "events/")
                    r = page.evaluate(SHOWING)
                    self.assertGreater(r["cards"], 0)
                    self.assertEqual((r["shown"], r["monthsShown"]), (r["cards"], r["months"]))
                    self.assertEqual((r["series"], r["weekly"], r["filters"]), (True, True, False))
                    self.assertLessEqual(r["sw"], r["vw"])
                finally:
                    ctx.close()


# (round 38) the "Next 5 weeks" heading beside its button, and the hero's "Save the date" title beside its tile
LARGE = """() => {
  const h = document.querySelector('#ev-cal-title'), b = document.querySelector('.ev-cal-toggle'), card = document.querySelector('#ev-cal');
  const hr = h.getBoundingClientRect(), br = b.getBoundingClientRect(), cr = card.getBoundingClientRect();
  const rg = document.createRange(); rg.selectNodeContents(h);
  let under = 0;
  if (br.width) for (const x of rg.getClientRects()) { const w = Math.min(x.right, br.right) - Math.max(x.left, br.left), t = Math.min(x.bottom, br.bottom) - Math.max(x.top, br.top); if (w > 0 && t > 0) under += w * t; }
  const sd = document.querySelector('.cm-ha-ev');
  const body = sd ? sd.querySelector('.cm-ha-ev-body') : null;
  const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
  return { under: Math.round(under), share: hr.width / cr.width, sd: !!(sd && sd.getClientRects().length),
           bodyW: body ? body.getBoundingClientRect().width : 0, sdW: sd ? sd.getBoundingClientRect().width : 0, rem,
           sw: document.documentElement.scrollWidth, vw: innerWidth };
}"""


class Large(unittest.TestCase):
    def test_the_calendar_heading_and_save_the_date(self):
        for w in (320, 390, 414):
            for prefs in ({"text": 115}, {"text": 130}, {"text": 150}, {"text": 150, "spacing": "relaxed"}):
                for lang in ("en", "es"):
                    with self.subTest(width=w, prefs=prefs, lang=lang):
                        ctx = new_context(w, 844, lang=lang, prefs=prefs)
                        try:
                            page = open_page(ctx, ("es/" if lang == "es" else "") + "events/")
                            next(put_titles(page, NEXT_UP, lang), None)
                            r = page.evaluate(LARGE)
                            self.assertEqual(r["under"], 0, "the heading is never under the button")
                            self.assertGreater(r["share"], 0.6, "the heading keeps most of the card's width")
                            if r["sd"]:
                                self.assertTrue(r["bodyW"] >= 8 * r["rem"] - 1 or r["bodyW"] >= r["sdW"] - 1, r)
                            self.assertLessEqual(r["sw"], r["vw"])
                        finally:
                            ctx.close()


    def test_the_cards_keep_whole_words(self):
        """(round 55) The list's cards, their words between the date tile and a flyer, at larger text and with relaxed
        spacing: "Orientación" broke at 130 % with relaxed spacing on an 1100px screen, a longer word of a title at
        130 % on 1070–1120px screens and at 150 % on 650–720px ones ("coordinadores"), and "Calendario", a button with
        an icon on both sides, at 150 % on a 320px phone. The words are that narrow only beside a flyer, and which events
        have one changes with the day: every long title is measured beside one (give_flyers)."""
        problems = []
        for lang in ("en", "es"):
            for prefs in ({"spacing": "relaxed"}, {"text": 115}, {"text": 115, "spacing": "relaxed"}, {"text": 130}, {"text": 130, "spacing": "relaxed"},
                          {"text": 150}, {"text": 150, "spacing": "relaxed"}):
                ctx = new_context(320, 844, lang=lang, prefs=prefs)
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "events/")
                    # (every card drawn: the ones far off the screen are skipped until they come near)
                    page.evaluate("() => document.body.classList.add('cm-cv-all')")

                    def fills():
                        every = (320, 640, 768, 1024, 1100, 1280)
                        yield "the day's own", every
                        for titles in put_titles(page, LIST_CARDS, lang):
                            yield titles, every
                        give_flyers(page)
                        # (from 640px: a phone shows no flyer on a card. The widths: where the words are narrowest beside
                        # one — from 640px, and from 1024px beside the sidebar)
                        for titles in put_titles(page, DATED_CARDS, lang, WIDEST[lang]):
                            yield ["beside a flyer", *titles], (640, 660, 680, 700, 740, 768, 1024, 1040, 1080, 1120, 1150, 1180)

                    seen = 0
                    for titles, widths in fills():
                        seen += 1
                        for width in widths:
                            page.set_viewport_size({"width": width, "height": 844})
                            page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")
                            where = f"/{'es/' if lang == 'es' else ''}events/ {width}px {prefs} {titles}"
                            if split := [w for w in broken(page.evaluate(SPLIT_FITTING, "li[data-group] .cm-event"), LIST_HOLDS) if not re.search(r"@|\.\w", w)]:
                                problems.append(f"{where}: words broken in two: {split}")
                            side = page.evaluate(SIDEWAYS)
                            if side["moved"] > 0 or side["scrollWidth"] > side["width"]:
                                problems.append(f"{where}: scrolls sideways ({side['scrollWidth']} in {side['width']}): {side['wide']}")
                    self.assertGreater(seen, 1, "the longest titles were never in the cards")
                    # (the flyers given are drawn as the page's own: beside or under the words, 7.5rem wide)
                    flyers = page.evaluate("""(sel) => { const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
                        return [...document.querySelectorAll(sel)].filter((e) => e.getClientRects().length)
                          .map((e) => Math.round(e.closest('.cm-event').querySelector(':scope > .cm-flyer-thumb').getBoundingClientRect().width / rem * 10) / 10); }""", DATED_CARDS)
                    self.assertTrue(flyers or not page.locator(".cm-month li[data-group]:not([data-ev-cancelled]):visible").count(),
                                    "the longest titles were never beside a flyer")
                    self.assertEqual([w for w in flyers if abs(w - 7.5) > 0.2], [], "a card's flyer without its size")
                finally:
                    ctx.close()
        self.assertEqual(problems, [])

    def test_the_cards_follow_a_narrower_window(self):
        """(round 55) A window made narrower (two apps side by side, a folding phone): the cards take its width. They kept
        the 358px of a 390px window at 320px, and the page scrolled 54px sideways."""
        for lang in ("en", "es"):
            ctx = new_context(390, 900, lang=lang)
            try:
                page = open_page(ctx, ("es/" if lang == "es" else "") + "events/")
                next(put_titles(page, NEXT_UP, lang), None)
                for width in (360, 320):
                    with self.subTest(lang=lang, width=width):
                        page.set_viewport_size({"width": width, "height": 900})
                        page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")
                        wide = page.evaluate("""() => [...document.querySelectorAll('li[data-group]')].filter((li) => li.getClientRects().length
                            && li.getBoundingClientRect().width > li.parentElement.getBoundingClientRect().width + 0.5).map((li) => li.id)""")
                        self.assertEqual(wide, [], "cards wider than their list")
                        side = page.evaluate(SIDEWAYS)
                        self.assertEqual((side["moved"], side["scrollWidth"]), (0, side["width"]), side["wide"])
            finally:
                ctx.close()


class Links(unittest.TestCase):
    def test_old_links_land_where_they_should(self):
        ctx = new_context(390, 844)
        errors: list[str] = []
        try:
            page = open_page(ctx, "events/", errors)
            # (the committee meeting's card: its dates' anchors, the first the date it shows)
            anchors = page.evaluate("() => { const li = document.querySelector('li[data-ev-dates]'); return li ? "
                                    "[...li.querySelectorAll('[data-ev-date-anchors] > span')].map((s) => s.id) : []; }")
            if len(anchors) < 2:
                self.skipTest("no committee meeting with two dates to come in this build")
            # a later date: its card on the committee meeting's dates page
            page = open_page(ctx, "events/#" + anchors[1], errors)
            page.wait_for_url(lambda u: "/events/series/committee-meeting/" in u, timeout=30_000)
            page.wait_for_timeout(800)
            self.assertTrue(page.url.endswith("#" + anchors[1]))
            box = page.locator("#" + anchors[1]).bounding_box()
            self.assertIsNotNone(box)
            self.assertLess(abs(box["y"]), 400, box)
            # (round 38) the last date, smooth scrolling on (the browser's default), phone and desktop: its card
            for w, h in ((390, 844), (1280, 900)):
                smooth = S["browser"].new_context(viewport={"width": w, "height": h}, service_workers="block")
                try:
                    p2 = open_page(smooth, "events/#" + anchors[-1], errors)
                    p2.wait_for_url(lambda u: "/events/series/committee-meeting/" in u, timeout=30_000)
                    p2.wait_for_load_state("load")
                    p2.wait_for_timeout(2500)
                    top = p2.evaluate("(id) => document.getElementById(id).getBoundingClientRect().top", anchors[-1])
                    self.assertTrue(-5 <= top < h * 0.5, f"{w}px {anchors[-1]}: its card's top at {top} px")
                finally:
                    smooth.close()
            # the date its card shows: stays
            page = open_page(ctx, "events/#" + anchors[0], errors)
            page.wait_for_timeout(800)
            self.assertIn("/events/#" + anchors[0], page.url)
            # an old month that has only monthly dates now: "Every month"
            months = page.evaluate("() => [...document.querySelectorAll('[data-ev-anchors] > span')].map((s) => s.id)")
            if months:
                page = open_page(ctx, "events/#" + months[-1], errors)
                page.wait_for_timeout(1500)
                top = page.evaluate("() => document.getElementById('ev-pinned-title').getBoundingClientRect().top")
                self.assertTrue(-5 <= top < 300, top)
            # a past event's row: in view, under the header
            past = page.evaluate("() => { const r = document.querySelector('details[data-cm-past] li[id]'); return r ? r.id : ''; }")
            if past:
                smooth = S["browser"].new_context(viewport={"width": 390, "height": 844}, service_workers="block")
                try:
                    p2 = open_page(smooth, "events/#" + past, errors)
                    p2.wait_for_timeout(3500)
                    top = p2.evaluate("(id) => document.getElementById(id).getBoundingClientRect().top", past)
                    self.assertTrue(0 <= top < 844 * 0.6, f"{past}: its row's top at {top} px")
                finally:
                    smooth.close()
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_a_link_to_a_later_date_lands_on_its_card(self):
        """(round 38) the dates page's own links (each date's Share): with smooth scrolling on, a date halfway down and
        the last one land on their card — before, the cards skipped until near (content-visibility) were placed by a
        guessed height and the page stopped up to 2,600px past the date, on another month"""
        errors: list[str] = []
        for w, h in ((390, 844), (1280, 900)):
            ctx = S["browser"].new_context(viewport={"width": w, "height": h}, service_workers="block")
            try:
                page = open_page(ctx, "events/series/committee-meeting/", errors)
                ids = page.evaluate("() => [...document.querySelectorAll('#evp-all-dates li[id^=\"ev-committee-\"]')].map((li) => li.id)")
                if len(ids) < 4:
                    self.skipTest("fewer than four committee meeting dates to come in this build")
                page.close()
                for i in (ids[len(ids) // 2], ids[-1]):
                    page = open_page(ctx, "events/series/committee-meeting/#" + i, errors)
                    page.wait_for_timeout(2500)
                    top = page.evaluate("(id) => document.getElementById(id).getBoundingClientRect().top", i)
                    self.assertTrue(-5 <= top < h * 0.5, f"{w}px #{i}: its card's top at {top} px")
                    # (round 38) once the landing has settled the page lets the cards far off the screen go undrawn
                    # again (committee.js datesSettle: a Dark / Light switch cost ~290 ms with all 25 drawn) — and
                    # nothing moves: each card keeps the height it was drawn at
                    page.wait_for_function("() => !document.getElementById('evp-all-dates').classList.contains('cm-cv-all')",
                                           timeout=8000)
                    page.wait_for_timeout(300)
                    after = page.evaluate("(id) => document.getElementById(id).getBoundingClientRect().top", i)
                    self.assertLessEqual(abs(after - top), 2, f"{w}px #{i}: moved from {top} to {after} px")
                    page.close()
            finally:
                ctx.close()
        self.assertEqual(errors, [])

    def test_without_javascript_a_later_date_lands_too(self):
        """(round 38) the dates page comes with every card drawn (cm-cv-all in its HTML): without JavaScript the class
        stays, and the last date lands on its card"""
        for w, h in ((390, 844), (1280, 900)):
            ctx = S["browser"].new_context(viewport={"width": w, "height": h}, service_workers="block", java_script_enabled=False)
            try:
                page = ctx.new_page()
                page.goto(url("events/series/committee-meeting/"), wait_until="load")
                ids = page.evaluate("() => [...document.querySelectorAll('#evp-all-dates li[id^=\"ev-committee-\"]')].map((li) => li.id)")
                if len(ids) < 4:
                    self.skipTest("fewer than four committee meeting dates to come in this build")
                page.goto(url("events/series/committee-meeting/#" + ids[-1]), wait_until="load")
                page.wait_for_timeout(2500)
                self.assertTrue(page.evaluate("() => document.getElementById('evp-all-dates').classList.contains('cm-cv-all')"))
                top = page.evaluate("(id) => document.getElementById(id).getBoundingClientRect().top", ids[-1])
                self.assertTrue(-5 <= top < h * 0.5, f"{w}px #{ids[-1]} without JavaScript: its card's top at {top} px")
                page.close()
            finally:
                ctx.close()

    def test_the_calendar_subscription_links_land_on_it(self):
        errors: list[str] = []
        for w, h in ((390, 844), (1280, 900)):
            ctx = S["browser"].new_context(viewport={"width": w, "height": h}, service_workers="block")
            try:
                # /events/#subscribe, a fresh load (/meetings/' and /stay-updated/'s links, and Home's calendar card's
                # when Home lists fewer than three events)
                page = open_page(ctx, "events/#subscribe", errors)
                page.wait_for_timeout(2500)
                top = page.evaluate("() => document.getElementById('subscribe').getBoundingClientRect().top")
                self.assertTrue(-5 <= top < h * 0.5, f"{w}px /events/#subscribe: its top at {top} px")
                page.close()
                # a series page: the hero's "Subscribe to every date" → its own card, the full calendar subscription at
                # the page's foot (round 54: a button of the hero — until then a line of its "Add to calendar" menu,
                # which now adds the next date and nothing else). The first monthly series' page, and the committee
                # meeting's dates page (its hero has the button and its foot the card since round 54).
                series = sorted(d.name for d in (S["site"] / "events" / "series").iterdir()
                                if 'href="#subscribe"' in ((d / "index.html").read_text(encoding="utf-8") if (d / "index.html").is_file() else ""))
                if not series:
                    self.fail("no series page with the subscription button")
                for key in dict.fromkeys((series[0], *(k for k in series if k == "committee-meeting"))):
                    page = open_page(ctx, f"events/series/{key}/", errors)
                    self.assertEqual(page.locator("details.cm-menu a[href='#subscribe']").count(), 0,
                                     f"{key}: no subscription line in a calendar menu")
                    line = page.locator(".evp-hero-actions > a[href='#subscribe']")
                    self.assertEqual(line.count(), 1, f"{key}: the hero's \"Subscribe to every date\"")
                    self.assertEqual(page.locator("#subscribe .cm-subscribe").count(), 1, f"{key}: the full subscription card")
                    line.click()
                    page.wait_for_timeout(2500)
                    self.assertTrue(page.url.endswith(f"/events/series/{key}/#subscribe"), page.url)
                    top = page.evaluate("() => document.getElementById('subscribe').getBoundingClientRect().top")
                    self.assertTrue(-5 <= top < h * 0.5, f"{w}px {key}: its page's #subscribe: its top at {top} px")
                    page.close()
            finally:
                ctx.close()
        self.assertEqual(errors, [])

    def test_the_committee_meetings_dates_page(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = phone(lang)
                errors: list[str] = []
                try:
                    pre = "es/" if lang == "es" else ""
                    page = open_page(ctx, pre + "events/series/committee-meeting/", errors)
                    ids = page.evaluate("() => [...document.querySelectorAll('#evp-all-dates li[id^=\"ev-committee-\"]')].map((li) => li.id)")
                    self.assertGreater(len(ids), 1)
                    menu = page.locator(f"#{ids[-1]} details.cm-menu > summary")
                    menu.scroll_into_view_if_needed()
                    menu.tap()
                    page.wait_for_timeout(200)
                    g = page.locator(f'#{ids[-1]} details.cm-menu a[href^="https://calendar.google.com/"]').get_attribute("href")
                    self.assertIn("details=", g, "the full link once the menu opens")
                    self.assertLessEqual(page.evaluate("document.scrollingElement.scrollWidth"), 390)
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()


class Pages(unittest.TestCase):
    def test_the_hero_actions_above_the_fold(self):
        site = S["site"]
        # an event still to come at a real address: its hero has the map link, "Directions" (the hero ends where the
        # page's body starts, .evp-page — the Details' own "Map" link is further down; until round 54 the hero's last
        # action was "See all events", a.evp-hero-all)
        def hero(html: str) -> str:
            at = html.find("evp-hero-actions")
            return html[at:html.find('evp-page"', at)] if at >= 0 else ""
        leaves = sorted(p.parent.name for p in (site / "events").glob("*/index.html")
                        if "google.com/maps/search" in hero(p.read_text(encoding="utf-8")))
        if not leaves:
            self.skipTest("no event at a real address in the day's data")
        ctx = phone()
        errors: list[str] = []
        try:
            page = open_page(ctx, f"events/{leaves[0]}/", errors)
            for sel in (".evp-hero-actions .cm-menu > summary", '.evp-hero-actions a[href*="google.com/maps/search"]'):
                box = page.locator(sel).first.bounding_box()
                self.assertIsNotNone(box, sel)
                self.assertLess(box["y"] + box["height"], 844, sel)
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_see_all_dates_lands_on_every_date(self):
        site = S["site"]
        ctx = phone()
        errors: list[str] = []
        try:
            page = open_page(ctx, "events/", errors)
            link = page.locator('li[id^="ev-series-"] a[href$="#evp-all-dates"]').first
            if not link.count():
                self.skipTest("no monthly series with a page in the day's data")
            link.tap()
            # (the page the link opens, not the load of the one before it; then its section, where the scroll ends)
            page.wait_for_url("**/events/series/**", wait_until="load")
            sec = page.locator("#evp-all-dates")
            sec.wait_for(state="visible")
            try:
                page.wait_for_function("() => Math.abs(document.getElementById('evp-all-dates').getBoundingClientRect().top) < 200",
                                       timeout=10000)
            except Exception:  # noqa: BLE001 — where it stands is said below
                pass
            box = sec.bounding_box()
            self.assertLess(abs(box["y"]), 200, "scrolled to it")
            hrefs = page.evaluate("[...document.querySelectorAll('#evp-all-dates a.ev-series-date')].map((a) => a.pathname)")
            self.assertGreater(len(hrefs), 3, "more dates than the card's three")
            prefix = "/" + page.url.split("/", 3)[3].split("events/series/")[0]
            missing = [h for h in hrefs if not (site / h[len(prefix):] / "index.html").is_file()]
            self.assertEqual(missing, [])
            self.assertEqual(errors, [])
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
