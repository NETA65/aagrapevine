"""Round 50 · the pages unit of the round-50 audit in a real browser (tests/browser/__init__.py says how to run these;
the site server, Playwright and the browser are test_site_in_browser's). Its offline twin: tests/test_r50_pages.py.

  * TrackerShift — uiux-3: /tracker/ and /es/tracker/ on a first visit, on a slow phone and a 1440px screen (CPU 4×,
                   the app starting after the first paint): no layout shift worth the name (CLS under 0.05; it was 0.18
                   at 1440px and 0.35 on a phone — "Privacy" drawn, then pushed out of the first screen).
  * PwHow        — scroll-1: /published/'s "How we find writers" (#pw-how) lands on its section, with the page's smooth
                   scrolling on — the button at 1280px and the address opened fresh on a phone (it ended on the footer,
                   or 1,000px short, as the archive rows above were drawn on the way); the keyboard goes on from there.
  * BookRows     — uiux-15: the Shop's books fold in whole rows at 768, 1280 and 1440px (3, 5, 6 columns: 6, 5, 6
                   titles), and the live line says how many show — counted again when the columns change (1440 → 1280).
  * Speakers     — screens-6: no guest speaker's line on /es/meetings/ is cut ("Orador(a) invitado(a): Ri…") at 320
                   and 1024px.
  * ListenArt    — perf-10: on a phone /listen/ asks only for the podcast covers' 256px copies; no script error.
  * BulletinList — uiux-7: "On this page" is there whenever the day's Bulletin has two places or more (posts + the
                   Area's e-mails), in a phone's first screens, before the first post, every title at the same place;
                   its last link lands on the Area's e-mails; it goes once fewer than two of its items are shown.
Second pass (round 50):
  * ClosePlayer       — a11y-4: /listen/'s mini-player "Close player" (Enter) hands the keyboard to the episode's own
                        play button in the list (it fell to <body>); hiding itself, to the latest-episode card's.
  * ListenAddress     — finders-5 / finders-2: /listen/?q=season 2 lists Season 2 only; the search and the order stay
                        in the address and survive a reload.
  * WhatsNewStatus    — finders-7: the screen readers' status says "Showing N of M updates", N what shows.
  * WithoutJavaScript — finders-10: /listen/ without JavaScript shows no control that does nothing (no play sign on a
                        row's cover either), and says why; /read/'s chips are hidden.
  * HomeCountdown     — a11y-10: with motion reduced (the device's setting or the Aa panel's "Reduce") Home's
                        countdown has no seconds tile and changes once a minute; three tiles in a row, two to a row
                        and the minutes a whole row at 130/150 % text on a phone; without it the seconds still tick.
  * MeetingsEmpty     — finders-4: a search with no Grapevine group points to the Area's AA offices (and, in Spanish,
                        La Viña's weekly open meeting).
  * ChairOnPaper      — print-5: the chair's e-mail address prints beside "Email the chair".
"""
from __future__ import annotations

import json
import re
import unittest

from browser.test_site_in_browser import S, new_context, open_page, setUpModule, tearDownModule, url  # noqa: F401

CLS = r"""
window.__cls = 0;
new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; })
  .observe({ type: 'layout-shift', buffered: true });
"""
# the place is right: its top at the header's scroll-padding, ±2px
AT = """(id) => Math.abs(document.getElementById(id).getBoundingClientRect().top
                    - parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop)) <= 2"""
SETTLE = """() => new Promise((done) => { let y = scrollY, still = 0;
  const t = setInterval(() => { if (scrollY === y) { still += 50; if (still >= 500) { clearInterval(t); done(); } }
                                 else { y = scrollY; still = 0; } }, 50);
  setTimeout(() => { clearInterval(t); done(); }, 9000); })"""


def moving_context(width: int, height: int, lang: str = "en", phone: bool = False):
    """A profile that ALLOWS motion (new_context asks for reduced motion): the page's smooth scrolling is on."""
    kw = {"is_mobile": True, "has_touch": True, "device_scale_factor": 3} if phone else {}
    return S["browser"].new_context(viewport={"width": width, "height": height}, reduced_motion="no-preference",
                                    service_workers="block", timezone_id="America/Chicago",
                                    locale="es-US" if lang == "es" else "en-US", **kw)


class TrackerShift(unittest.TestCase):
    def test_no_layout_shift_as_the_app_starts(self):
        for w, h in ((1440, 900), (390, 844)):
            for lang in ("en", "es"):
                with self.subTest(width=w, lang=lang):
                    ctx = new_context(w, h, lang=lang)
                    ctx.add_init_script(CLS)
                    try:
                        page = ctx.new_page()
                        try:
                            ctx.new_cdp_session(page).send("Emulation.setCPUThrottlingRate", {"rate": 4})
                        except Exception:                      # (not Chromium: the shift is measured all the same)
                            pass
                        page.goto(url(("es/" if lang == "es" else "") + "tracker/"), wait_until="load", timeout=60_000)
                        page.wait_for_function("document.querySelector('section#app .xp-app:not(.is-wait)')", timeout=20_000)
                        page.wait_for_timeout(800)
                        self.assertLess(page.evaluate("window.__cls"), 0.05)
                        # the facts are filled in once the app has read this device
                        self.assertNotIn("—", page.locator("dl.xp-aside-facts dd").first.text_content()
                                         if w >= 1024 else "")
                    finally:
                        ctx.close()


class PwHow(unittest.TestCase):
    def test_the_button_and_the_address_land_on_the_section(self):
        for lang in ("en", "es"):
            pre = "es/" if lang == "es" else ""
            with self.subTest(lang=lang, how="button"):
                ctx = moving_context(1280, 720, lang)
                try:
                    errors: list[str] = []
                    page = ctx.new_page()
                    page.on("pageerror", lambda e: errors.append(str(e)[:200]))
                    page.goto(url(pre + "published/"), wait_until="load", timeout=60_000)
                    page.wait_for_timeout(800)
                    page.locator("main a[href='#pw-how']").first.click()
                    page.wait_for_function("location.hash === '#pw-how'")
                    page.evaluate(SETTLE)
                    self.assertTrue(page.evaluate(AT, "pw-how"), page.evaluate("document.getElementById('pw-how').getBoundingClientRect().top"))
                    self.assertEqual(page.evaluate("document.activeElement.id"), "pw-how-title")
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()
            with self.subTest(lang=lang, how="address"):
                ctx = moving_context(390, 844, lang, phone=True)
                try:
                    page = ctx.new_page()
                    page.goto(url(pre + "published/") + "#pw-how", wait_until="load", timeout=60_000)
                    page.wait_for_timeout(600)
                    page.evaluate(SETTLE)
                    self.assertTrue(page.evaluate(AT, "pw-how"), page.evaluate("document.getElementById('pw-how').getBoundingClientRect().top"))
                finally:
                    ctx.close()


class BookRows(unittest.TestCase):
    ROWS = """() => { const o = {}; for (const g of document.querySelectorAll('#books .shop-books-pub')) {
        const shown = [...g.querySelectorAll('li.shop-bk')].filter((li) => li.getClientRects().length);
        const cols = getComputedStyle(g.querySelector('.shop-books-grid')).gridTemplateColumns.split(' ').length;
        o[g.dataset.pub] = { cols, shown: shown.length, total: g.querySelectorAll('li.shop-bk').length }; } return o; }"""

    def test_the_fold_fills_whole_rows(self):
        for w, cols, n in ((768, 3, 6), (1280, 5, 5), (1440, 6, 6)):
            with self.subTest(width=w):
                ctx = new_context(w, 900)
                try:
                    page = open_page(ctx, "shop/")
                    page.wait_for_selector("#books .shop-books[data-folding]", state="attached", timeout=10_000)
                    page.locator("#books").scroll_into_view_if_needed()
                    got = page.evaluate(self.ROWS)
                    for pub, g in got.items():
                        if g["total"] <= 8:
                            self.assertEqual(g["shown"], g["total"], pub)
                            continue
                        self.assertEqual(g["cols"], cols, pub)
                        self.assertEqual(g["shown"], n, pub)
                        self.assertEqual(g["shown"] % g["cols"], 0, "whole rows")
                    chip = page.locator("#books .shop-books-bar button", has_text="La Viña")
                    if chip.count():
                        chip.first.click()
                        page.wait_for_timeout(150)
                        lv = page.evaluate(self.ROWS)["lv"]
                        self.assertIn(str(lv["shown"]), page.locator("#books [aria-live=polite]").text_content())
                finally:
                    ctx.close()

    def test_the_count_follows_the_columns(self):
        # the live line, once it has said something, is counted again when the grid gets another number of columns
        # (a window made narrower, a phone turned): 6 La Viña titles at 1440px, 5 at 1280px
        ctx = new_context(1440, 900)
        try:
            page = open_page(ctx, "shop/")
            page.wait_for_selector("#books .shop-books[data-folding]", state="attached", timeout=10_000)
            chip = page.locator("#books .shop-books-bar button", has_text="La Viña")
            if not chip.count() or store_total(page, "lv") <= 8:
                self.skipTest("no La Viña store with more than 8 titles in the day's build")
            page.locator("#books").scroll_into_view_if_needed()
            chip.first.click()
            page.wait_for_function(SAYS_SHOWN, arg="lv", timeout=5_000)
            before = page.evaluate(self.ROWS)["lv"]["shown"]
            page.set_viewport_size({"width": 1280, "height": 900})
            page.wait_for_function("(n) => document.querySelectorAll('#books .shop-books-pub[data-pub=lv] li.shop-bk').length && "
                                   "[...document.querySelectorAll('#books .shop-books-pub[data-pub=lv] li.shop-bk')]"
                                   ".filter((li) => li.getClientRects().length).length !== n", arg=before, timeout=5_000)
            page.wait_for_function(SAYS_SHOWN, arg="lv", timeout=5_000)
        finally:
            ctx.close()


# the books' live line says how many of a store's cards show now
SAYS_SHOWN = """(pub) => { const n = [...document.querySelectorAll(`#books .shop-books-pub[data-pub=${pub}] li.shop-bk`)]
                  .filter((li) => li.getClientRects().length).length;
                const said = document.querySelector('#books [aria-live=polite]').textContent.match(/[0-9]+/g) || [];
                return n > 0 && said.includes(String(n)); }"""


def store_total(page, pub: str) -> int:
    return page.evaluate("(pub) => document.querySelectorAll(`#books .shop-books-pub[data-pub=${pub}] li.shop-bk`).length", pub)


class Speakers(unittest.TestCase):
    CUT = """() => [...document.querySelectorAll('.cm-date-row .min-w-0.flex-1 > span:last-child > span')]
               .filter((s) => s.offsetParent).map((s) => [s.textContent.trim(), s.scrollWidth > s.clientWidth + 1])"""

    def test_no_speaker_is_cut(self):
        for w in (320, 1024):
            with self.subTest(width=w):
                ctx = new_context(w, 900, lang="es")
                try:
                    page = open_page(ctx, "es/meetings/")
                    lines = page.evaluate(self.CUT)
                    self.assertEqual([t for t, cut in lines if cut], [])
                finally:
                    ctx.close()


class ListenArt(unittest.TestCase):
    def test_a_phone_gets_the_small_covers(self):
        ctx = new_context(390, 844)
        try:
            errors: list[str] = []
            asked: list[str] = []
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)[:200]))
            page.on("request", lambda r: asked.append(r.url) if "/assets/cache/pod/" in r.url else None)
            page.goto(url("listen/"), wait_until="load", timeout=60_000)
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(1200)
            self.assertTrue(asked, "the covers in view")
            self.assertEqual([u for u in asked if not u.endswith(".sm.webp")], [], "only the 256px copies")
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class BulletinList(unittest.TestCase):
    def test_on_this_page_before_the_posts(self):
        ctx = moving_context(390, 844, phone=True)
        try:
            page = ctx.new_page()
            page.goto(url("bulletin/"), wait_until="load", timeout=60_000)
            # the places on the day's Bulletin: its posts still shown, the committee's e-mails (round 64) and the Area's
            places = page.evaluate("""() => [...document.querySelectorAll('ol.cm-ann-list article')]
                                         .filter((a) => a.getClientRects().length).length
                                       + document.querySelectorAll('#committee-emails, #area-emails').length""")
            if places < 2:
                self.skipTest("fewer than two places on the day's Bulletin")
            nav = page.locator("nav.cm-ann-contents")
            self.assertEqual(nav.count(), 1, "On this page, with %d places" % places)
            self.assertTrue(nav.is_visible())
            # every title starts at the same place (the pin, a blank of its width, the envelope) — of the entries shown:
            # a post that ended since the build (January 1, 2027 at midnight, with the holiday offers) hides its entry
            # and itself, and what is hidden measures 0 (round 55)
            lefts = page.evaluate("""() => [...document.querySelectorAll('nav.cm-ann-contents li:not([hidden])')]
                                        .map((li) => Math.round(li.querySelector('a > span.min-w-0').getBoundingClientRect().left))""")
            self.assertEqual(len(set(lefts)), 1, lefts)
            first = page.evaluate("""() => { const a = [...document.querySelectorAll('ol.cm-ann-list article, #committee-emails, #area-emails')]
                                        .find((e) => e.getClientRects().length); return a.getBoundingClientRect().top; }""")
            box = nav.bounding_box()
            self.assertLess(box["y"], first)
            self.assertLess(box["y"], 2 * 844, "in a phone's first screens")
            last = nav.locator("a").last
            if last.get_attribute("href") == "#area-emails":
                last.click()
                page.wait_for_function("location.hash === '#area-emails'")
                # (a browser just started begins the smooth scroll more than half a second later: SETTLE took that for its end)
                page.wait_for_function("document.getElementById('area-emails-title').getBoundingClientRect().top < 400", timeout=15_000)
                page.evaluate(SETTLE)
                top = page.evaluate("document.getElementById('area-emails-title').getBoundingClientRect().top")
                self.assertGreaterEqual(top, 0)
                self.assertLess(top, 400)
            # posts that end leave the list (GV.expire hides their item): with one place left it goes too
            page.evaluate("""() => { window.__shown = [...document.querySelectorAll('nav.cm-ann-contents li:not([hidden])')];
                                     __shown.slice(1).forEach((li) => { li.hidden = true; }); }""")
            self.assertFalse(nav.is_visible(), "one place left")
            page.evaluate("() => { __shown[1].hidden = false; }")
            self.assertTrue(nav.is_visible(), "two places")
        finally:
            ctx.close()


# ======================================================================================== round 50, second pass
FOCUS = """() => { const a = document.activeElement, r = a && a.closest('[data-ep]');
  return [a ? a.tagName : '', a ? a.className.split(' ')[0] : '', r ? r.getAttribute('data-ep') : null, !!(a && a.closest('.listen-feature'))]; }"""


class ClosePlayer(unittest.TestCase):
    """a11y-4: the mini-player's × ("Close player") hid the player with the keyboard in it: the keyboard fell to the
    page's <body> (WCAG 2.4.3). Now it goes to the episode's own play button in the list (with a search hiding that row,
    to the list's heading, so the keyboard stays with the list); when the player hides itself (the latest-episode card
    it stands in for comes on screen), to that card's play button."""

    def test_closing_hands_the_keyboard_to_its_row(self):
        for w, lang, close in ((1366, "en", "Close player"), (390, "es", "Cerrar reproductor")):
            with self.subTest(width=w, lang=lang):
                ctx = new_context(w, 844, lang=lang)
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "listen/")
                    page.wait_for_function("() => window.Alpine && Alpine.store('audio')")
                    row = page.locator("ol.ep-list [data-ep] .ep-art").nth(3)
                    ep = row.evaluate("(b) => b.closest('[data-ep]').getAttribute('data-ep')")
                    row.focus()
                    page.keyboard.press("Enter")
                    page.wait_for_function("() => Alpine.store('audio').mini", timeout=8_000)
                    x = page.locator(f'.media-mini-card button[aria-label="{close}"]')
                    # (Alpine draws the bar a frame after the store says so: under load a focus() before it finds a
                    # hidden button and does nothing)
                    x.wait_for(state="visible", timeout=8_000)
                    x.focus()
                    self.assertTrue(page.evaluate("() => !!document.activeElement.closest('.media-mini')"))
                    page.keyboard.press("Enter")
                    page.wait_for_function("() => !Alpine.store('audio').mini")
                    page.wait_for_timeout(300)
                    self.assertEqual(page.evaluate(FOCUS)[:3], ["BUTTON", "ep-art", ep], "its row's play button, never <body>")
                    top = page.evaluate("document.activeElement.getBoundingClientRect().top")
                    self.assertTrue(0 <= top < 844, "scrolled into view for the keyboard")
                finally:
                    ctx.close()

    def test_with_its_row_filtered_out_the_keyboard_stays_with_the_list(self):
        """(a search hides the episode's row: the list's heading, not the "Tell your group" block below the list)"""
        ctx = new_context(1366, 844)
        try:
            page = open_page(ctx, "listen/")
            page.wait_for_function("() => window.Alpine && Alpine.store('audio')")
            row = page.locator("ol.ep-list [data-ep] .ep-art").nth(3)
            row.focus()
            page.keyboard.press("Enter")
            page.wait_for_function("() => Alpine.store('audio').mini", timeout=8_000)
            page.fill("#episodes input[type=search]", "zzzzqqq")
            page.wait_for_function("() => !document.querySelector('ol.ep-list [data-ep] .ep-art')?.getClientRects().length")
            x = page.locator('.media-mini-card button[aria-label="Close player"]')
            x.wait_for(state="visible", timeout=8_000)
            x.focus()
            page.keyboard.press("Enter")
            page.wait_for_function("() => !Alpine.store('audio').mini")
            page.wait_for_timeout(300)
            self.assertEqual(page.evaluate("document.activeElement.id"), "episodes-title", page.evaluate(FOCUS))
            top = page.evaluate("document.activeElement.getBoundingClientRect().top")
            self.assertTrue(0 <= top < 844, "scrolled into view for the keyboard")
            page.keyboard.press("Tab")
            self.assertEqual(page.evaluate("document.activeElement.matches('#episodes input[type=search]')"), True,
                             "the next Tab: the search box")
        finally:
            ctx.close()

    def test_hiding_itself_hands_the_keyboard_to_the_card(self):
        ctx = new_context(1366, 800)
        try:
            page = open_page(ctx, "listen/")
            page.wait_for_function("() => window.Alpine && Alpine.store('audio')")
            page.evaluate("() => document.querySelector('.listen-feature .media-play').click()")     # the latest episode
            page.wait_for_function("() => !!Alpine.store('audio').cur")
            page.evaluate("() => document.getElementById('episodes').scrollIntoView()")
            page.wait_for_function("() => Alpine.store('audio').mini", timeout=8_000)
            page.locator(".media-mini-card .media-play").wait_for(state="visible", timeout=8_000)
            page.evaluate("() => document.querySelector('.media-mini-card .media-play').focus()")
            self.assertTrue(page.evaluate("() => !!document.activeElement.closest('.media-mini')"))
            page.evaluate("() => document.querySelector('.listen-feature .media-player').scrollIntoView({ block: 'center' })")
            page.wait_for_function("() => !Alpine.store('audio').mini", timeout=8_000)
            page.wait_for_timeout(300)
            self.assertEqual(page.evaluate(FOCUS)[3], True, page.evaluate(FOCUS))
            self.assertEqual(page.evaluate("document.activeElement.classList.contains('media-play')"), True)
        finally:
            ctx.close()


class ListenAddress(unittest.TestCase):
    """finders-5 and finders-2: /listen/ keeps its search and its order in the address (a reload, the EN/ES switch, a
    shared link open the same list), and "season 2" is Season 2."""

    def test_the_search_survives_a_reload(self):
        ctx = new_context(1280, 900)
        try:
            page = open_page(ctx, "listen/?q=season%202")
            page.wait_for_function("""() => { const d = window.Alpine && Alpine.$data(document.querySelector('[x-data="podcastPage"]'));
                                       return !!d && d.ready && d.client; }""", timeout=20_000)
            got = page.evaluate("""() => { const d = Alpine.$data(document.querySelector('[x-data="podcastPage"]'));
                                     return [d.q, d.filtered.length, d.filtered.every((e) => String(e.se) === '2')]; }""")
            self.assertEqual(got[0], "season 2")
            self.assertGreater(got[1], 1, "the season's episodes")
            self.assertTrue(got[2], "only Season 2 (it found one Season 5 episode)")
            page.select_option('#episodes select', "old")
            page.wait_for_function("location.search.includes('sort=old')")
            page.reload(wait_until="load")
            page.wait_for_function("""() => { const d = window.Alpine && Alpine.$data(document.querySelector('[x-data="podcastPage"]'));
                                       return !!d && d.ready; }""", timeout=20_000)
            self.assertEqual(page.evaluate("""() => { const d = Alpine.$data(document.querySelector('[x-data="podcastPage"]'));
                                                  return [d.q, d.sort, document.querySelector('#episodes input[type=search]').value]; }"""),
                             ["season 2", "old", "season 2"])
        finally:
            ctx.close()


class WhatsNewStatus(unittest.TestCase):
    """finders-7: What's New's status for screen readers says how many updates show of how many — "Showing 47 of
    140 updates" (it said 140 with 47 on the screen) —, again after "Show older"."""

    def test_the_status_counts_what_shows(self):
        ctx = new_context(1366, 900)
        try:
            page = open_page(ctx, "whats-new/")
            page.wait_for_timeout(500)
            visible = """() => [...document.querySelectorAll('.cm-entry')].filter((e) => e.getClientRects().length)
                                .reduce((n, e) => n + (Number(e.getAttribute('data-items')) || 1), 0)"""
            status = "() => document.querySelector('.cm-wn-feed p[aria-live]').textContent"
            total = int(re.sub(r"\D", "", page.locator(".cm-chips .chip").first.locator(".cm-wn-count").text_content()))
            n = page.evaluate(visible)
            want = f"Showing {n} updates" if n == total else f"Showing {n} of {total} updates"
            self.assertEqual(page.evaluate(status).replace(",", ""), want)
            older = page.get_by_role("button", name=re.compile("older", re.I))
            if older.count() and older.first.is_visible():
                older.first.click()
                page.wait_for_timeout(400)
                m = page.evaluate(visible)
                self.assertGreater(m, n)
                want = f"Showing {m} updates" if m == total else f"Showing {m} of {total} updates"
                self.assertEqual(page.evaluate(status).replace(",", ""), want)
        finally:
            ctx.close()


class WithoutJavaScript(unittest.TestCase):
    """finders-10: with JavaScript off, /listen/ showed a search box, the sort, 7 chips and about 60 buttons that did
    nothing; now they are hidden (data-js-only, a row's play button disabled) and a line says why; /read/'s chips too."""

    def test_listen_and_read(self):
        ctx = S["browser"].new_context(viewport={"width": 1366, "height": 900}, java_script_enabled=False,
                                       service_workers="block", reduced_motion="reduce")
        try:
            page = ctx.new_page()
            page.goto(url("listen/"), wait_until="load", timeout=60_000)
            got = page.evaluate("""() => ({
                search: [...document.querySelectorAll('input[type=search], #episodes select')].filter((x) => x.getClientRects().length).length,
                chips: [...document.querySelectorAll('#episodes .chip')].filter((x) => x.getClientRects().length).length,
                buttons: [...document.querySelectorAll('main button')].filter((x) => x.getClientRects().length && !x.disabled)
                           .map((x) => (x.getAttribute('aria-label') || x.textContent).trim().slice(0, 30)),
                note: [...document.querySelectorAll('#episodes p')].filter((x) => x.getClientRects().length && /JavaScript/.test(x.textContent)).length,
                covers: document.querySelectorAll('ol.ep-list .ep-art').length,
                overlays: [...document.querySelectorAll('ol.ep-list .ep-art-overlay')].filter((x) => x.getClientRects().length).length })""")
            self.assertEqual((got["search"], got["chips"], got["buttons"]), (0, 0, []), got)
            self.assertEqual(got["note"], 1, "a line says why")
            self.assertGreater(got["covers"], 0, "the rows keep their covers")
            self.assertEqual(got["overlays"], 0, "…without a play sign on them")
            page.goto(url("read/"), wait_until="load", timeout=60_000)
            self.assertEqual(page.evaluate("() => [...document.querySelectorAll('main .chip')].filter((x) => x.getClientRects().length).length"), 0)
        finally:
            ctx.close()


class HomeCountdown(unittest.TestCase):
    """a11y-10: with motion reduced — the device's setting (every other check here asks for it) or the Aa panel's
    "Reduce" — Home's countdown shows days, hours and minutes, the seconds tile hidden and nothing changing every
    second; three tiles in a row, and at 150 % text on a 320px phone two to a row with the minutes a whole second row
    (no hole beside the hours: home.css's rule for the panel's setting once beat access.css's two-to-a-row). Without
    any reduction the four tiles and the seconds tick as before."""

    TILES = """() => { const g = [...document.querySelectorAll('.home-meet-count')].find((x) => x.getClientRects().length);
        return g ? [...g.children].map((t) => { const r = t.getBoundingClientRect();
          return [t.getClientRects().length > 0, t.querySelector('.home-count-n').textContent, Math.round(r.width),
                  Math.round(r.top), Math.round(r.left), Math.round(r.right)]; }) : null; }"""

    @staticmethod
    def context(w: int, device_reduce: bool, prefs: dict | None):
        if device_reduce:
            return new_context(w, 900, prefs=prefs)
        ctx = S["browser"].new_context(viewport={"width": w, "height": 900}, reduced_motion="no-preference",
                                       service_workers="block", timezone_id="America/Chicago", locale="en-US")
        if prefs:
            ctx.add_init_script("(p => { try { localStorage.setItem('gvlv-prefs', p); } catch (e) {} })(" + json.dumps(json.dumps(prefs)) + ");")
        return ctx

    def tiles(self, page):
        a = page.evaluate(self.TILES)
        if a is None:
            self.skipTest("no countdown on Home today (the meeting is on now)")
        return a

    def test_no_seconds_with_reduced_motion(self):
        for w, device, prefs in ((390, True, None), (1366, True, None), (320, True, {"text": "150"}),
                                 (1366, False, {"motion": "reduce"}), (320, False, {"motion": "reduce", "text": "150"}),
                                 (390, False, {"motion": "reduce", "text": "130"})):
            with self.subTest(width=w, device_reduce=device, prefs=prefs):
                ctx = self.context(w, device, prefs)
                try:
                    page = open_page(ctx, "")
                    a = self.tiles(page)
                    self.assertEqual([t[0] for t in a], [True, True, True, False], "days, hours, minutes; no seconds")
                    page.wait_for_timeout(2200)
                    b = page.evaluate(self.TILES)
                    self.assertEqual([t[1] for t in b][3], [t[1] for t in a][3], "the seconds' number stays put")
                    if prefs and prefs.get("text"):
                        self.assertEqual(a[0][3], a[1][3], "two to a row")
                        self.assertGreater(a[2][3], a[0][3])
                        self.assertGreater(a[2][2], a[0][2] * 1.8, "the minutes take the second row whole")
                        self.assertLessEqual(abs(a[1][5] - a[2][5]), 1, f"the hours end where the minutes' row ends: {a}")
                        self.assertLessEqual(abs(a[0][4] - a[2][4]), 1, a)
                    else:
                        self.assertEqual(len({t[3] for t in a[:3]}), 1, "one row of three")
                        self.assertLessEqual(abs(a[0][2] - a[2][2]), 1, f"three equal tiles: {a}")
                finally:
                    ctx.close()

    def test_the_seconds_tick_without_reduced_motion(self):
        ctx = self.context(390, False, None)
        try:
            page = open_page(ctx, "")
            a = self.tiles(page)
            self.assertEqual([t[0] for t in a], [True] * 4, "four tiles")
            self.assertEqual(len({t[3] for t in a}), 1, "one row")
            page.wait_for_timeout(2200)
            self.assertNotEqual(page.evaluate(self.TILES)[3][1], a[3][1], "the seconds move")
        finally:
            ctx.close()


class MeetingsEmpty(unittest.TestCase):
    """finders-4: a search with no Grapevine group ("Longview", "español") no longer ends at a bare "No meetings match":
    a line says what the list is and points to the Area's AA offices and, for Spanish, La Viña's weekly open meeting.

    The searches use a made-up word ("zzqxv") so they match no group whatever the day's lists hold (every word of a
    search must match, so "español zzqxv" is still empty while its "español" shows the La Viña link); the component's
    own count is read before the empty state is checked. A real place name is tried too, only when it matches nothing."""

    NONE = "zzqxv"
    SECTION = "section[x-data='cmGvMeetings()']"

    def search(self, page, lang, words):
        page.fill(f"#gvm-q-{lang}", words)
        page.wait_for_function(f"""() => {{ const d = window.Alpine && Alpine.$data(document.querySelector("{self.SECTION}"));
                                       return !!d && d.q === {words!r} }}""")
        page.wait_for_timeout(300)
        return page.evaluate(f"""() => Alpine.$data(document.querySelector("{self.SECTION}")).shown""")

    def test_where_to_look_instead(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = new_context(1280, 900, lang=lang)
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "meetings/")
                    box = page.locator(f"{self.SECTION} .empty-state.mt-8")
                    links = f"""() => [...document.querySelectorAll("{self.SECTION} .empty-state.mt-8 a")]
                                 .filter((a) => a.getClientRects().length).map((a) => a.getAttribute('href'))"""
                    spanish = ["#weekly-open", "#new-to-aa"]
                    plain = spanish if lang == "es" else ["#new-to-aa"]
                    self.assertEqual(self.search(page, lang, self.NONE), 0)
                    self.assertTrue(box.is_visible())
                    self.assertGreater(len(box.locator("p").nth(1).inner_text()), 20, "the second line")
                    self.assertEqual(page.evaluate(links), plain)
                    self.assertEqual(self.search(page, lang, "español " + self.NONE), 0)
                    self.assertEqual(page.evaluate(links), spanish, "a search in Spanish words points to La Viña's meeting")
                    # the audit's own searches, while the lists have no such group (a later list may have one)
                    for words, want in (("Longview", plain), ("español", spanish)):
                        if self.search(page, lang, words) == 0:
                            self.assertTrue(box.is_visible(), words)
                            self.assertEqual(page.evaluate(links), want, words)
                    self.assertEqual(self.search(page, lang, self.NONE), 0)
                    box.locator('a[href="#new-to-aa"]').click()
                    page.wait_for_function("location.hash === '#new-to-aa'")
                finally:
                    ctx.close()


class ChairOnPaper(unittest.TestCase):
    """print-5: /meetings/' chair card printed "Email the chair" with no address; on paper the address is beside it."""

    def test_the_address_prints(self):
        ctx = new_context(1280, 900)
        try:
            page = open_page(ctx, "meetings/")
            mail = page.locator(".cm-chair a[href^='mailto:']").get_attribute("href")[7:].split("?")[0]
            paper = page.locator(".cm-chair span.print\\:inline")
            self.assertFalse(paper.is_visible(), "on the screen: the Copy button says it")
            page.emulate_media(media="print")
            self.assertTrue(paper.is_visible())
            self.assertEqual(paper.inner_text().strip(), mail)
        finally:
            ctx.close()


class BooksLiveLine(unittest.TestCase):
    """(round 50's integration) /shop/'s books: the polite live line ("N shown") says the new number right after a
    choice, also when the browser's timers run late (a busy runner: GitHub's Code check of 7ba9978 read "10 shown"
    right after "Book sets", 3). A kind shows whole, so its number is known at once; a folded store's is counted in a
    microtask right after Alpine has put the choice on the page — never after a timer ($nextTick)."""

    SLOW_TIMERS = """(() => { const st = window.setTimeout;
      window.setTimeout = function (f, d) { var a = [].slice.call(arguments, 2);
        return st.apply(window, [f, Math.max(Number(d) || 0, 600)].concat(a)); }; })();"""
    SAID = """() => ({ said: (document.querySelector('#books [aria-live=polite]').textContent || '').trim(),
                       shown: [...document.querySelectorAll('#books .shop-bk')].filter((c) => c.getClientRects().length).length })"""

    def test_the_number_is_said_at_once(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = new_context(1280, 900, lang=lang)
                ctx.add_init_script(self.SLOW_TIMERS)
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "shop/#books")
                    page.wait_for_selector("#books .shop-books-bar", state="visible", timeout=10_000)
                    page.wait_for_timeout(1500)
                    bar = page.locator("#books .shop-books-bar")
                    # a store chosen (every kind: folded in whole rows) — counted on the drawn page
                    bar.locator("button", has_text="La Viña").first.click()
                    r = page.evaluate(self.SAID)
                    self.assertGreater(r["shown"], 0)
                    self.assertIn(str(r["shown"]), r["said"], r)
                    # both stores again, then a kind (shown whole) by the keyboard
                    bar.locator("button").first.click()
                    kind = bar.locator("button", has_text="Book sets" if lang == "en" else "Juegos de libros")
                    if not kind.count():
                        continue
                    kind.first.focus()
                    page.keyboard.press("Space")
                    r = page.evaluate(self.SAID)
                    if r["shown"]:
                        self.assertIn(str(r["shown"]), r["said"], r)
                finally:
                    ctx.close()


if __name__ == "__main__":
    unittest.main()
