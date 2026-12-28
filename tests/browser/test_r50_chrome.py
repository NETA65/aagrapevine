"""Round 50 · the site's chrome in a real browser, on the built site (tests/browser/__init__.py says how to run these;
they share test_site_in_browser.py's site server and browser):

  * FirstVisitLight — a fresh profile on a DARK device: the old addresses' forwarding pages (the Library's, the
                      Portfolio's, a meta-refresh one) paint light from their first frame, and the site's pages compute
                      "light only"; a saved dark choice still paints dark (light-1, light-2).
  * Header          — with larger text on a wide screen the header's buttons stay at its right edge; from 1024px the Menu
                      button shows its word, below it only the icon (screens-1, screens-8).
  * ShortScreen     — a phone held sideways (844 × 390): /search/'s box is on the first screen (screens-2).
  * SafeArea        — an iPhone's 47px side insets: the logo, the Menu button and the drawer's Close button clear them
                      (screens-3).
  * Touch           — footer links stay 44px on a touch tablet (compact with a mouse); a 14px dropdown is 16px on a
                      touch screen (screens-7, screens-10).
  * Scrolling       — a modal dialog locks the page; with a classic scrollbar nothing jumps sideways as an overlay locks
                      the page (the bar's room is kept); a #part opened from another page is
                      reached at once, smooth scrolling starts at the first tap; Back's close request closes the drawer;
                      a chip row that hides chips shows a thin scrollbar to a mouse (the vertical wheel stays the page's);
                      "Back to top" goes to the top and focuses the page
                      (scroll-2, scroll-4, scroll-5, scroll-6, scroll-7, scroll-8).
  * NotFound        — a missing Spanish address: the root 404 page in Spanish first, its search goes to /es/search/
                      (crawl-4, uiux-6, search-12).
  * Buttons         — a wrapped button label is centred (uiux-10).

  Round 50's second pass:
  * AaPanelFocus    — with every animation frame held behind a 30 ms timer (WebKit's order of x-show's frame and
                      $nextTick's timer, forced in Chrome) a click on "Aa" still puts the focus inside the panel, and
                      Tab stays in it (engines-1).
  * DrivePlayers    — About's and the corner's Drive players: Play gives the focus to the site's "Stop the video", the
                      frame is out of the Tab order (Tab ×15 / Shift+Tab ×15 never inside it), Stop and Escape take the
                      player out and Play has the focus again (a11y-1).
  * Contrast        — a device asking for more contrast gets High contrast on its first visit (still the light theme),
                      the Aa panel's "Follow my device" checked; the device's change is followed while the page is open;
                      a saved Normal wins, but not a "normal" saved before round 50 (no v: 2); the Accessibility page's
                      "High contrast" button shows the contrast in effect and a press gives the other one (a11y-11).
  * ForcedColours   — Windows High Contrast: the current page in the phone drawer and in a desktop dropdown is outlined;
                      the Watch dialog has an edge (a11y-3).
  * Paper           — on paper the header carries the page's own address (never on the screen), the logo and name
                      whole beside the build's longest addresses at A4's and Letter's width (print-4); a browser
                      without ::details-content opens /contribute/'s answers for the printout and closes them after it
                      (print-8, the script's part).
  * CommitteeLine   — the header's committee line is 12px from 640px, whole, the logo row unchanged (screens-9).
"""
from __future__ import annotations

import json
import re
import unittest

from .test_site_in_browser import S, answered, new_context, open_page, url, setUpModule, tearDownModule  # noqa: F401

LIGHT_PAPER, DARK_PAPER = "rgb(251, 248, 242)", "rgb(18, 16, 25)"

# the first paper a forwarding page paints (its first frame, or its document read when it goes on before any frame),
# kept in localStorage under its path: the page itself is gone by the time the test reads it
STUB_SEEN = """(() => { if (!/\\/(portfolio|library)\\/$/.test(location.pathname)) return;
  let done = false;
  const keep = () => { if (done || !document.body) return; done = true;
    const all = JSON.parse(localStorage.getItem('__stubs') || '{}');
    all[location.pathname] = { paper: getComputedStyle(document.body).backgroundColor, scheme: getComputedStyle(document.documentElement).colorScheme };
    localStorage.setItem('__stubs', JSON.stringify(all)); };
  addEventListener('DOMContentLoaded', keep);
  requestAnimationFrame(keep);
})();"""


def dark_device(saved: str | None = None, width: int = 1280, height: int = 800):
    return new_context(width, height, theme=saved, color_scheme="dark")


class FirstVisitLight(unittest.TestCase):
    STUBS = ("library/", "es/library/", "portfolio/", "es/portfolio/")

    def stubs_seen(self, ctx) -> dict:
        ctx.add_init_script(STUB_SEEN)
        for path in self.STUBS:
            page = ctx.new_page()
            page.goto(url(path), wait_until="commit", timeout=60_000)
            page.wait_for_url(lambda u: not re.search(r"/(portfolio|library)/$", u.split("?")[0].split("#")[0]),
                              wait_until="load", timeout=30_000)
            seen = json.loads(page.evaluate("localStorage.getItem('__stubs')") or "{}")
            page.close()
        return {k[len(S["server"].prefix):]: v for k, v in seen.items()}

    def test_a_dark_device_gets_light_stubs_and_pages(self):
        ctx = dark_device()
        try:
            seen = self.stubs_seen(ctx)
            self.assertEqual(sorted(seen), sorted(self.STUBS), seen)
            for path, s in seen.items():
                self.assertEqual(s, {"paper": LIGHT_PAPER, "scheme": "light only"}, path)
            for path in ("", "events/", "es/meetings/"):
                page = open_page(ctx, path)
                st = page.evaluate("""() => ({ theme: document.documentElement.getAttribute('data-theme'),
                  scheme: getComputedStyle(document.documentElement).colorScheme,
                  paper: getComputedStyle(document.body).backgroundColor })""")
                self.assertEqual(st, {"theme": "light", "scheme": "light only", "paper": LIGHT_PAPER}, path)
                page.close()
        finally:
            ctx.close()

    def test_a_saved_dark_choice_still_wins(self):
        ctx = dark_device(saved="dark")
        try:
            seen = self.stubs_seen(ctx)
            for path in ("library/", "es/portfolio/"):
                self.assertEqual(seen[path], {"paper": DARK_PAPER, "scheme": "dark"}, path)
            page = open_page(ctx, "events/")
            self.assertEqual(page.evaluate("getComputedStyle(document.documentElement).colorScheme"), "dark")
        finally:
            ctx.close()


ACTIONS = """() => { const a = document.querySelector('.site-actions').getBoundingClientRect();
  const c = document.querySelector('.site-header .container-page'), cs = getComputedStyle(c), r = c.getBoundingClientRect();
  const logo = document.querySelector('.site-logo').getBoundingClientRect();
  const m = document.querySelector('.site-menu-btn'), w = m.querySelector('span:not(.sr-only)');
  return { gap: Math.round(r.right - parseFloat(cs.paddingRight) - a.right), logoEnd: Math.round(logo.right), actionsStart: Math.round(a.left),
           menu: m.offsetParent !== null, word: !!(w && w.offsetWidth), text: w ? w.textContent.trim() : '' }; }"""


class Header(unittest.TestCase):
    def test_larger_text_keeps_the_buttons_at_the_right(self):
        for prefs, width in (({"text": 115}, 1280), ({"text": 150}, 1440), ({"text": 100, "spacing": "relaxed"}, 1366)):
            with self.subTest(prefs=prefs, width=width):
                ctx = new_context(width, 900, prefs=prefs)
                try:
                    h = open_page(ctx, "meetings/").evaluate(ACTIONS)
                    self.assertTrue(h["menu"], "the nav waits: the Menu button is shown")
                    self.assertLessEqual(abs(h["gap"]), 1, h)
                finally:
                    ctx.close()
        ctx = new_context(1600, 900)
        try:
            self.assertLessEqual(abs(open_page(ctx, "meetings/").evaluate(ACTIONS)["gap"]), 1, "the default: as before")
        finally:
            ctx.close()

    def test_the_menu_button_says_menu_from_1024px(self):
        for lang, word in (("en", "Menu"), ("es", "Menú")):
            for width, prefs, shown in ((1024, None, True), (1180, None, True), (1024, {"text": 150}, True), (768, None, False)):
                with self.subTest(lang=lang, width=width, prefs=prefs):
                    ctx = new_context(width, 800, lang=lang, prefs=prefs)
                    try:
                        h = open_page(ctx, ("es/" if lang == "es" else "") + "events/").evaluate(ACTIONS)
                        self.assertEqual((h["menu"], h["word"]), (True, shown), h)
                        if shown:
                            self.assertEqual(h["text"], word)
                        self.assertLess(h["logoEnd"], h["actionsStart"], "nothing overlaps the logo")
                    finally:
                        ctx.close()


class ShortScreen(unittest.TestCase):
    def test_a_phone_held_sideways_sees_the_search_box(self):
        for width, height in ((844, 390), (667, 375), (640, 400)):
            with self.subTest(size=f"{width}x{height}"):
                ctx = new_context(width, height)
                try:
                    page = open_page(ctx, "search/")
                    box = page.locator("#ss-q").bounding_box()
                    self.assertLessEqual(box["y"] + box["height"], height, box)
                finally:
                    ctx.close()
        ctx = new_context(1280, 800)
        try:
            hero = open_page(ctx, "search/").evaluate("document.querySelector('.gv-hero').getBoundingClientRect().height")
            self.assertGreaterEqual(hero, 480, "a normal screen keeps the 30rem hero")
        finally:
            ctx.close()


class SafeArea(unittest.TestCase):
    def test_an_iphone_held_sideways(self):
        ctx = S["browser"].new_context(viewport={"width": 844, "height": 390}, is_mobile=True, has_touch=True,
                                       device_scale_factor=2, reduced_motion="reduce", service_workers="block")
        try:
            page = ctx.new_page()
            cdp = ctx.new_cdp_session(page)
            try:
                cdp.send("Emulation.setSafeAreaInsetsOverride", {"insets": {"left": 47, "right": 47, "bottom": 21}})
            except Exception as e:  # (an older Chrome without it)
                self.skipTest(f"no safe-area emulation: {e}")
            answered(page.goto(url("meetings/"), wait_until="load", timeout=60_000), "meetings/")
            r = page.evaluate("""() => { const b = (s) => document.querySelector(s).getBoundingClientRect();
              return { logo: b('.site-logo').left, h1: b('h1').left, menu: b('.site-menu-btn').right, w: innerWidth }; }""")
            self.assertGreaterEqual(r["logo"], 47, r)
            self.assertGreaterEqual(r["h1"], 47, r)
            self.assertLessEqual(r["menu"], r["w"] - 47, r)
            page.click(".site-header .site-menu-btn")
            close = page.locator("#mobile-drawer [x-ref='drawerClose']")
            close.wait_for(state="visible", timeout=5000)
            page.wait_for_timeout(400)                                     # (the drawer slides in)
            self.assertLessEqual(close.bounding_box()["x"] + close.bounding_box()["width"], r["w"] - 47)
        finally:
            ctx.close()


# the footer's text links (not its buttons, not "Back to top"): [height, min-height] each
FOOTER_LINKS = """() => [...document.querySelectorAll('.site-footer a')].filter((a) => a.offsetParent !== null && !a.closest('.site-footer-top')
  && !/\\bbtn/.test(a.className)).map((a) => [Math.round(a.getBoundingClientRect().height), getComputedStyle(a).minHeight])"""


class Touch(unittest.TestCase):
    def touch(self, width, height):
        return S["browser"].new_context(viewport={"width": width, "height": height}, is_mobile=True, has_touch=True,
                                        reduced_motion="reduce", service_workers="block")

    def test_footer_links_stay_44px_on_a_touch_screen(self):
        for width, height in ((820, 1180), (844, 390)):
            with self.subTest(size=f"{width}x{height}"):
                ctx = self.touch(width, height)
                try:
                    page = ctx.new_page()
                    answered(page.goto(url("events/"), wait_until="load", timeout=60_000), "events/")
                    self.assertTrue(page.evaluate("matchMedia('(pointer: coarse)').matches"))
                    links = page.evaluate(FOOTER_LINKS)
                    self.assertGreaterEqual(len(links), 25)
                    self.assertEqual([h for h, _ in links if h < 44], [], links)
                finally:
                    ctx.close()
        ctx = new_context(1280, 800)
        try:
            links = open_page(ctx, "events/").evaluate(FOOTER_LINKS)
            self.assertEqual({m for _, m in links}, {"0px"}, "a mouse keeps the compact footer")
        finally:
            ctx.close()

    def test_dropdowns_are_16px_on_a_touch_screen(self):
        ctx = self.touch(390, 844)
        try:
            for path, sel in (("documents/", "#lib-sort"), ("es/documents/", "#lib-sort"), ("listen/", "main select")):
                page = ctx.new_page()
                answered(page.goto(url(path), wait_until="load", timeout=60_000), path)
                size = page.evaluate(f"parseFloat(getComputedStyle(document.querySelector({json.dumps(sel)})).fontSize)")
                self.assertGreaterEqual(size, 16, path)
                page.close()
        finally:
            ctx.close()
        ctx = new_context(1280, 800)
        try:
            size = open_page(ctx, "documents/").evaluate("parseFloat(getComputedStyle(document.querySelector('#lib-sort')).fontSize)")
            self.assertEqual(size, 14, "with a mouse it keeps its size")
        finally:
            ctx.close()


class Scrolling(unittest.TestCase):
    def test_a_modal_dialog_locks_the_page(self):
        ctx = new_context(1366, 800)
        try:
            page = open_page(ctx, "documents/")
            page.evaluate("scrollTo(0, 1500)")
            page.evaluate("""() => { const d = document.createElement('dialog'); d.id = 'r50-d'; d.textContent = 'x';
              document.body.appendChild(d); d.showModal(); }""")
            self.assertEqual(page.evaluate("getComputedStyle(document.documentElement).overflowY"), "hidden")
            y = page.evaluate("scrollY")
            page.mouse.move(40, 400)
            page.mouse.wheel(0, 600)
            page.wait_for_timeout(300)
            self.assertEqual(page.evaluate("scrollY"), y, "the page behind stays put")
            page.evaluate("document.getElementById('r50-d').close()")
            self.assertEqual(page.evaluate("getComputedStyle(document.documentElement).overflowY"), "visible")
        finally:
            ctx.close()

    def test_nothing_jumps_sideways_with_a_classic_scrollbar(self):
        """scroll-5: a browser that draws its 15px scrollbar (Windows; here Chrome without --hide-scrollbars): the header's
        last button stays where it is while a modal dialog, a flyer's preview or the menu drawer locks the page."""
        from scripts.ops.site_browser import NO_OUTSIDE
        opts = {"headless": True, "args": [NO_OUTSIDE], "ignore_default_args": ["--hide-scrollbars"]}
        if S["channel"] != "chromium":
            opts["channel"] = S["channel"]
        br = S["pw"].chromium.launch(**opts)
        last = "() => { const b = [...document.querySelectorAll('.site-actions > *')].filter((e) => e.offsetParent !== null).pop(); return Math.round(b.getBoundingClientRect().right * 10) / 10; }"
        try:
            for width, how in ((1366, "dialog"), (1366, "flyer"), (1024, "drawer")):
                with self.subTest(width=width, how=how):
                    ctx = br.new_context(viewport={"width": width, "height": 800}, reduced_motion="reduce", service_workers="block")
                    try:
                        page = ctx.new_page()
                        answered(page.goto(url("events/"), wait_until="load", timeout=60_000), "events/")
                        bar = page.evaluate("innerWidth - document.documentElement.clientWidth")
                        if bar <= 0:
                            self.skipTest("this browser draws no classic scrollbar")
                        x = page.evaluate(last)
                        if how == "dialog":
                            page.mouse.move(10, 10)
                            page.mouse.down(); page.mouse.up()             # (a tap measures the bar, as before a real opener)
                            page.evaluate("() => { const d = document.createElement('dialog'); d.textContent = 'x'; document.body.appendChild(d); d.showModal(); }")
                        elif how == "flyer":
                            opener = page.locator("[data-cm-preview]").first
                            if not opener.count():
                                self.skipTest("no flyer preview on /events/ today")
                            opener.scroll_into_view_if_needed()
                            opener.click()
                        else:
                            page.click(".site-header .site-menu-btn")
                        page.wait_for_function("getComputedStyle(document.documentElement).overflowY === 'hidden'", timeout=5000)
                        page.wait_for_timeout(100)
                        self.assertEqual(page.evaluate(last), x, "the header's buttons stay put")
                        self.assertTrue(page.evaluate("document.documentElement.classList.contains('gv-sbw')"))
                        page.keyboard.press("Escape")
                        page.wait_for_function("getComputedStyle(document.documentElement).overflowY !== 'hidden'", timeout=5000)
                        self.assertEqual(page.evaluate(last), x)
                        self.assertFalse(page.evaluate("document.documentElement.classList.contains('gv-sbw')"))
                    finally:
                        ctx.close()
        finally:
            br.close()

    def test_a_part_opened_from_another_page_is_reached_at_once(self):
        ctx = S["browser"].new_context(viewport={"width": 390, "height": 844}, reduced_motion="no-preference",
                                       service_workers="block")
        try:
            page = ctx.new_page()
            answered(page.goto(url("meetings/#grapevine-meeting"), wait_until="load", timeout=60_000), "meetings/")
            page.wait_for_timeout(150)
            early = page.evaluate("scrollY")
            page.wait_for_timeout(2200)
            final = page.evaluate("scrollY")
            self.assertGreater(final, 1000)
            self.assertGreaterEqual(early, final * 0.95, (early, final))
            self.assertFalse(page.evaluate("document.documentElement.classList.contains('scroll-smooth')"))
            page.mouse.click(5, 300)
            self.assertTrue(page.evaluate("document.documentElement.classList.contains('scroll-smooth')"), "smooth after a tap")
        finally:
            ctx.close()

    def test_back_closes_the_drawer(self):
        ctx = new_context(390, 844)
        ctx.add_init_script("""(() => { const C = window.CloseWatcher; if (!C) return; window.__cw = [];
          window.CloseWatcher = class extends C { constructor(...a) { super(...a); window.__cw.push(this); } }; })();""")
        try:
            page = open_page(ctx, "meetings/")
            if not page.evaluate("!!window.__cw"):
                self.skipTest("no CloseWatcher in this browser")
            entries = page.evaluate("history.length")
            page.click(".site-header .site-menu-btn")
            page.locator("#mobile-drawer").wait_for(state="visible", timeout=5000)
            self.assertEqual(page.evaluate("window.__cw.length"), 1)
            page.evaluate("window.__cw[0].requestClose()")                # what Android's Back asks for
            page.locator("#mobile-drawer").wait_for(state="hidden", timeout=5000)
            self.assertTrue(page.evaluate("document.activeElement.classList.contains('site-menu-btn')"), "focus back on Menu")
            self.assertEqual(page.evaluate("document.documentElement.style.overflow"), "")
            self.assertEqual(page.evaluate("history.length"), entries, "no history entry")
        finally:
            ctx.close()

    def test_a_chip_row_that_hides_chips_shows_its_scrollbar_to_a_mouse(self):
        """scroll-7: with a mouse a row that hides chips (640–1023px) has a thin scrollbar (a sideways wheel or swipe
        moves it); the vertical wheel over it still scrolls the PAGE (the review: turning it sideways held the page
        still), and no row is made taller for the bar (a row that fits keeps its 0.25rem, at any width)."""
        ctx = new_context(820, 1180)
        try:
            page = open_page(ctx, "events/")
            sel = page.evaluate("""() => { const rows = [...document.querySelectorAll('.chip-row, .chip-row-nowrap')]
              .filter((r) => r.offsetParent && r.scrollWidth > r.clientWidth + 1);
              if (!rows.length) return null; rows[0].id = rows[0].id || 'r50-row'; return '#' + rows[0].id; }""")
            if not sel:
                self.skipTest("no chip row hides chips on /events/ today")
            row = page.locator(sel)
            row.scroll_into_view_if_needed()
            self.assertEqual(page.evaluate(f"getComputedStyle(document.querySelector('{sel}')).scrollbarWidth"), "thin")
            box = row.bounding_box()
            page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            y = page.evaluate("scrollY")
            page.mouse.wheel(0, 120)
            page.wait_for_function("(y) => scrollY > y", arg=y, timeout=5000)
            self.assertEqual(page.evaluate(f"document.querySelector('{sel}').scrollLeft"), 0, "the vertical wheel is the page's")
            box = row.bounding_box()
            page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            page.mouse.wheel(120, 0)
            page.wait_for_function(f"document.querySelector('{sel}').scrollLeft > 0", timeout=5000)
            pads = page.evaluate("""() => [...new Set([...document.querySelectorAll('.chip-row, .chip-row-nowrap')]
              .filter((r) => r.offsetParent).map((r) => getComputedStyle(r).paddingBottom))]""")
            self.assertEqual(pads, ["4px"])
        finally:
            ctx.close()
        ctx = new_context(1280, 900)
        try:
            for path in ("events/", "whats-new/"):
                page = open_page(ctx, path)
                pads = page.evaluate("""() => [...new Set([...document.querySelectorAll('.chip-row, .chip-row-nowrap')]
                  .filter((r) => r.offsetParent).map((r) => getComputedStyle(r).paddingBottom))]""")
                self.assertIn(pads, ([], ["4px"]), path)
                page.close()
        finally:
            ctx.close()

    def test_back_to_top(self):
        for lang, word in (("en", "Back to top"), ("es", "Volver arriba")):
            ctx = new_context(390, 844, lang=lang)
            try:
                page = open_page(ctx, ("es/" if lang == "es" else "") + "shop/")
                link = page.locator(".site-footer-top a")
                self.assertEqual(link.inner_text().strip(), word)
                link.scroll_into_view_if_needed()
                self.assertGreater(page.evaluate("scrollY"), 5000)
                link.click()
                page.wait_for_function("scrollY < 100", timeout=5000)
                self.assertEqual(page.evaluate("document.activeElement.id"), "main")
            finally:
                ctx.close()


NF = """() => ({ lang: document.querySelector('.gv-hero-title').getAttribute('lang'), h1: document.querySelector('.gv-hero-title').textContent.trim(),
  title: document.title, action: document.querySelector('form[role=search]').getAttribute('action'),
  home: document.querySelector('[data-nf-home]').getAttribute('href'), other: document.querySelector('[data-nf-other]').getAttribute('lang'),
  html: document.documentElement.lang })"""


class NotFound(unittest.TestCase):
    def test_a_missing_spanish_address_is_spanish_first(self):
        pre = S["server"].prefix
        ctx = new_context(390, 844, lang="es")
        try:
            page = ctx.new_page()
            r = page.goto(url("es/eventos/asamblea/"), wait_until="load", timeout=60_000)
            self.assertEqual(r.status, 404)
            st = page.evaluate(NF)
            self.assertEqual((st["lang"], st["h1"], st["action"], st["home"], st["other"], st["html"]),
                             ("es", "No encontramos esa página", pre + "es/search/", pre + "es/", "en", "en"), st)
            self.assertTrue(st["title"].startswith("Página no encontrada"), st["title"])
            page.click("form[role=search] button[type=submit]")
            page.wait_for_url(re.compile(r"/es/search/\?q="), timeout=30_000)
            page.goto(url("no-such-page-r50/"), wait_until="load", timeout=60_000)
            st = page.evaluate(NF)
            self.assertEqual((st["lang"], st["action"], st["home"], st["other"]), (None, pre + "search/", pre, "es"), st)
        finally:
            ctx.close()


class Buttons(unittest.TestCase):
    def test_a_wrapped_label_is_centred(self):
        ctx = new_context(320, 700, lang="es")
        try:
            page = open_page(ctx, "es/")
            r = page.evaluate("""() => { const b = document.querySelector('.gv-hero .btn-light, .gv-hero .btn-primary');
              return { align: getComputedStyle(b).textAlign, lines: Math.round(b.getBoundingClientRect().height / parseFloat(getComputedStyle(b).lineHeight)) }; }""")
            self.assertEqual(r["align"], "center", r)
        finally:
            ctx.close()


# ==================================================================================================== round 50, pass 2
LATE_FRAMES = ("(() => { const raf = window.requestAnimationFrame.bind(window); "
               "window.requestAnimationFrame = (cb) => { setTimeout(() => raf(cb), 30); return 0; }; })();")


class AaPanelFocus(unittest.TestCase):
    def test_the_focus_goes_in_whatever_comes_first(self):
        """engines-1: Safari and Firefox ran $nextTick's timer before x-show's frame — focus() hit a hidden radio, focus
        stayed on the page and Tab went to the header behind the open panel. Here every frame waits 30 ms (that order)."""
        for path in ("", "about/", "es/events/"):
            with self.subTest(page=path or "/"):
                ctx = new_context(1280, 800, lang="es" if path.startswith("es/") else "en")
                ctx.add_init_script(LATE_FRAMES)
                try:
                    page = open_page(ctx, path)
                    page.click("header .gvlv-trigger")
                    page.wait_for_function("() => document.getElementById('gvlv-panel').contains(document.activeElement)", timeout=5_000)
                    self.assertEqual(page.evaluate("document.activeElement.getAttribute('name')"), "gvlv-text")
                    page.keyboard.press("Tab")
                    self.assertTrue(page.evaluate("document.getElementById('gvlv-panel').contains(document.activeElement)"),
                                    "Tab stays in the open panel")
                finally:
                    ctx.close()


DRIVE_PREVIEW = re.compile(r"^https://drive\.google\.com/file/d/([\w-]+)/preview")
# Drive's page as a keyboard finds it: its own buttons between two focus sentinels that send the focus back in
DRIVE_TRAP = """<!doctype html><meta charset="utf-8"><body style="background:#111;color:#fff">
<span tabindex="0" id="s1"></span><button id="play">Play</button><button id="vol">Volume</button><span tabindex="0" id="s2"></span>
<script>document.getElementById('s1').addEventListener('focus', () => document.getElementById('vol').focus());
document.getElementById('s2').addEventListener('focus', () => document.getElementById('play').focus());</script>"""
ACTIVE = """() => { const a = document.activeElement; if (!a) return '';
  return a.tagName + (a.hasAttribute('data-gv-media-stop') ? ':stop' : a.hasAttribute('data-gv-media-play') ? ':play' : ''); }"""


def fake_drive(ctx) -> None:
    """Drive's player answered with DRIVE_TRAP, every other outside request refused."""
    def other(route):
        if DRIVE_PREVIEW.match(route.request.url):
            route.fulfill(status=200, headers={"content-type": "text/html; charset=utf-8"}, body=DRIVE_TRAP)
        else:
            route.abort()
    ctx.route(re.compile(r"^https?://(?!127\.0\.0\.1[:/])"), other)


class DrivePlayers(unittest.TestCase):
    def test_the_keyboard_never_goes_into_drives_frame(self):
        """a11y-1: Drive's /preview page keeps the focus once it has it (Tab and Shift+Tab go round its own controls,
        Escape goes to Drive). Until round 50 Play gave its frame the focus."""
        for path, stop in (("about/", "Stop the video"), ("es/gvr/", "Detener el video")):
            with self.subTest(page=path):
                ctx = new_context(1280, 900, lang="es" if path.startswith("es/") else "en")
                fake_drive(ctx)
                errors: list[str] = []
                try:
                    page = open_page(ctx, path, errors)
                    page.locator("main [data-gv-media-play]").first.focus()
                    page.keyboard.press("Enter")
                    page.wait_for_function("() => !!document.querySelector('main [data-gv-media] iframe')", timeout=10_000)
                    page.wait_for_timeout(800)      # (Drive's page in: it would take the focus now if it could)
                    self.assertEqual(page.get_attribute("main [data-gv-media] iframe", "tabindex"), "-1")
                    self.assertEqual(page.evaluate(ACTIVE), "BUTTON:stop")
                    self.assertEqual(page.locator("main [data-gv-media].is-on [data-gv-media-stop]").inner_text().strip(), stop)
                    seen = []
                    for k in ["Tab"] * 15 + ["Shift+Tab"] * 15:
                        page.keyboard.press(k)
                        seen.append(page.evaluate(ACTIVE))
                    self.assertNotIn("IFRAME", seen)
                    self.assertIn("BUTTON:stop", seen[15:], "Shift+Tab comes back to Stop")
                    # Escape from Stop: the player out, the poster and Play back, Play focused
                    page.locator("main [data-gv-media].is-on [data-gv-media-stop]").focus()
                    page.keyboard.press("Escape")
                    page.wait_for_function("() => !document.querySelector('main [data-gv-media] iframe')", timeout=5_000)
                    page.wait_for_function("() => !!document.activeElement && document.activeElement.hasAttribute('data-gv-media-play')", timeout=5_000)
                    # a click on Stop does the same
                    page.locator("main [data-gv-media-play]").first.click()
                    page.wait_for_function("() => !!document.querySelector('main [data-gv-media] iframe')", timeout=10_000)
                    page.locator("main [data-gv-media].is-on [data-gv-media-stop]").click()
                    page.wait_for_function("() => !document.querySelector('main [data-gv-media] iframe') && "
                                           "!!document.activeElement && document.activeElement.hasAttribute('data-gv-media-play')", timeout=5_000)
                    self.assertEqual(page.locator("main [data-gv-media-stop]:visible").count(), 0)
                finally:
                    ctx.close()
                self.assertEqual(errors, [])


CONTRAST = """() => ({ contrast: document.documentElement.getAttribute('data-contrast'), theme: document.documentElement.getAttribute('data-theme'),
  link: getComputedStyle(document.querySelector('main a:not([class*=btn]):not(.chip)')).textDecorationLine })"""


class Contrast(unittest.TestCase):
    def ctx(self, contrast: str, prefs: dict | None = None):
        ctx = S["browser"].new_context(viewport={"width": 1280, "height": 800}, reduced_motion="reduce", service_workers="block",
                                       timezone_id="America/Chicago", locale="en-US", contrast=contrast)
        if prefs:
            ctx.add_init_script("(s => { try { localStorage.setItem('gvlv-prefs', s); } catch (e) {} })(" + json.dumps(json.dumps(prefs)) + ");")
        return ctx

    def test_a_device_asking_for_more_contrast(self):
        """a11y-11: iOS / macOS "Increase contrast", Windows' contrast settings (prefers-contrast: more)."""
        ctx = self.ctx("more")
        try:
            page = open_page(ctx, "contribute/")
            st = page.evaluate(CONTRAST)
            self.assertEqual((st["contrast"], st["theme"]), ("high", "light"), "High contrast, still the light theme")
            page.click("header .gvlv-trigger")
            page.wait_for_function("() => document.getElementById('gvlv-panel').contains(document.activeElement)", timeout=5_000)
            self.assertTrue(page.is_checked('input[name="gvlv-contrast"][value="auto"]'))
            # the device's setting changes while the page is open: followed at once
            page.emulate_media(contrast="no-preference")
            page.wait_for_function("document.documentElement.getAttribute('data-contrast') === 'normal'", timeout=5_000)
            page.emulate_media(contrast="more")
            page.wait_for_function("document.documentElement.getAttribute('data-contrast') === 'high'", timeout=5_000)
        finally:
            ctx.close()
        # a device with no such setting: normal; a saved Normal wins over the device — but not a "normal" saved before
        # round 50 (no v: 2): every save carried the old default then
        for contrast, prefs, want in (("no-preference", None, "normal"), ("more", {"contrast": "normal", "v": 2}, "normal"),
                                      ("more", {"text": 115, "contrast": "normal"}, "high"),
                                      ("no-preference", {"contrast": "high", "v": 2}, "high")):
            with self.subTest(device=contrast, saved=prefs):
                ctx = self.ctx(contrast, prefs)
                try:
                    page = open_page(ctx, "")
                    self.assertEqual(page.evaluate(CONTRAST)["contrast"], want)
                    page.wait_for_function("() => window.GV && GV.prefs", timeout=5_000)
                    self.assertEqual(page.evaluate("GV.prefs.contrastNow()"), want, "app.js reads it as the head script did")
                finally:
                    ctx.close()

    def test_the_accessibility_pages_button(self):
        """review of a11y-11: the Quick settings' "High contrast" button shows the contrast in effect — pressed on a
        device asking for more contrast with nothing saved — and a press gives the other one."""
        state = """() => ({ contrast: document.documentElement.getAttribute('data-contrast'), saved: GV.prefs.get().contrast,
          pressed: document.querySelector('.ax-quick .ax-quick-cta').getAttribute('aria-pressed') })"""
        for device, first, second in (("more", "high", "normal"), ("no-preference", "normal", "high")):
            with self.subTest(device=device):
                ctx = self.ctx(device)
                try:
                    page = open_page(ctx, "accessibility/")
                    page.wait_for_function("() => window.Alpine && document.querySelector('.ax-quick .ax-quick-cta')"
                                           ".getAttribute('aria-pressed') !== null", timeout=5_000)
                    button = page.locator(".ax-quick .ax-quick-cta").first
                    page.wait_for_function(f"() => document.querySelector('.ax-quick .ax-quick-cta').getAttribute('aria-pressed') === '{str(first == 'high').lower()}'", timeout=5_000)
                    self.assertEqual(page.evaluate(state), {"contrast": first, "saved": "auto", "pressed": str(first == "high").lower()})
                    button.click()
                    page.wait_for_function(f"() => document.documentElement.getAttribute('data-contrast') === '{second}'", timeout=5_000)
                    self.assertEqual(page.evaluate(state), {"contrast": second, "saved": second, "pressed": str(second == "high").lower()})
                    button.click()
                    page.wait_for_function(f"() => document.documentElement.getAttribute('data-contrast') === '{first}'", timeout=5_000)
                    self.assertEqual(page.evaluate(state), {"contrast": first, "saved": "auto", "pressed": str(first == "high").lower()},
                                     "back to Follow my device")
                    self.assertIsNone(page.evaluate("localStorage.getItem('gvlv-prefs')"), "nothing left saved")
                    # the device's setting changes while the page is open: the button follows it
                    other = "no-preference" if device == "more" else "more"
                    page.emulate_media(contrast=other)
                    page.wait_for_function(f"() => document.querySelector('.ax-quick .ax-quick-cta').getAttribute('aria-pressed') === '{str(first != 'high').lower()}'", timeout=5_000)
                finally:
                    ctx.close()


OUTLINE = """(sel) => { const a = document.querySelector(sel), cs = getComputedStyle(a);
  return [cs.outlineStyle, cs.outlineWidth]; }"""


class ForcedColours(unittest.TestCase):
    def fc(self, width: int, height: int = 844):
        return S["browser"].new_context(viewport={"width": width, "height": height}, reduced_motion="reduce", service_workers="block",
                                        timezone_id="America/Chicago", locale="en-US", forced_colors="active")

    def test_the_current_page_is_marked(self):
        """a11y-3: forced colours drop the pale fill (and the blue) that mark it."""
        ctx = self.fc(390)
        try:
            page = open_page(ctx, "events/")
            page.click(".site-menu-btn")
            page.wait_for_selector("#mobile-drawer a[aria-current]", state="visible", timeout=5_000)
            self.assertEqual(page.evaluate(OUTLINE, "#mobile-drawer a[aria-current]"), ["solid", "2px"])
            self.assertEqual(page.evaluate(OUTLINE, "#mobile-drawer nav a:not([aria-current])")[0], "none", "its neighbours: none")
        finally:
            ctx.close()
        ctx = self.fc(1366, 900)
        try:
            page = open_page(ctx, "documents/")
            cur = page.locator("[id^='nav-menu-'] a[aria-current]")
            self.assertEqual(cur.count(), 1)
            page.locator("[aria-controls='" + cur.evaluate("(a) => a.closest(\"[id^='nav-menu-']\").id") + "']").click()
            cur.wait_for(state="visible", timeout=5_000)
            self.assertEqual(page.evaluate(OUTLINE, "[id^='nav-menu-'] a[aria-current]"), ["solid", "2px"])
            page = open_page(ctx, "watch/")
            self.assertEqual(page.evaluate("() => { const d = document.querySelector('.media-dialog'); const cs = getComputedStyle(d); "
                                           "return [cs.borderTopStyle, cs.borderTopWidth]; }"), ["solid", "1px"])
        finally:
            ctx.close()


def paper_of(href: str) -> str:
    m = re.match(r"https?://(?:www\.)?([^/]+)(/.*)?$", href)
    return m.group(1).lower() + ("" if (m.group(2) or "/") == "/" else m.group(2))


class Paper(unittest.TestCase):
    def test_a_printout_says_its_own_address(self):
        """print-4: Safari prints no address of its own; the header prints the page's (paperUrl's form)."""
        event = sorted(p.parent.name for p in (S["site"] / "events").glob("20*/index.html"))[-1]
        ctx = new_context(1280, 900)
        try:
            for path in ("", "events/", f"events/{event}/", "es/meetings/"):
                with self.subTest(page=path or "/"):
                    page = open_page(ctx, path)
                    want = paper_of(page.evaluate("document.querySelector('link[rel=canonical]').href"))
                    line = page.locator(".site-header .site-paper-url")
                    self.assertFalse(line.is_visible(), "never on the screen")
                    page.emulate_media(media="print")
                    self.assertTrue(line.is_visible())
                    self.assertEqual(line.inner_text().strip(), want)
                    box, head = line.bounding_box(), page.locator(".site-header").bounding_box()
                    self.assertTrue(head["y"] <= box["y"] and box["y"] + box["height"] <= head["y"] + head["height"] + 1, (box, head))
                    page.close()
        finally:
            ctx.close()

    def test_the_name_stays_whole_beside_a_long_address(self):
        """review of print-4: beside an address of 65 characters or more (most events) the printed name was cut to
        "Grapevine / La …". On paper the logo and name keep their width (nothing in them cut), and the address takes
        the rest of the row, wrapping there — at A4's (717px) and Letter's (739px) width with 0.4in margins."""
        site = S["site"]
        pages = [p.parent.relative_to(site).as_posix() + "/" for p in site.glob("**/index.html")
                 if p.parent != site and "site-paper-url" in p.read_text(encoding="utf-8", errors="replace")]
        longest = [max((p for p in pages if p.startswith("es/") == es), key=len) for es in (False, True)]
        self.assertGreaterEqual(min(len(p) for p in longest), 50, longest)
        look = """() => { const a = document.querySelector('.site-logo'), spans = a.querySelectorAll(':scope > span:last-child > span');
          const cut = (el) => el.scrollWidth > el.clientWidth + 0.5, u = document.querySelector('.site-header .site-paper-url');
          const r = a.getBoundingClientRect(), b = u.getBoundingClientRect(), h = document.querySelector('.site-header').getBoundingClientRect();
          return { name: spans[0].textContent.replace(/\\s+/g, ' ').trim(), nameCut: cut(spans[0]), lineCut: cut(spans[1]),
                   lineShown: getComputedStyle(spans[1]).display !== 'none', logoRight: r.right, urlLeft: b.left, urlRight: b.right,
                   urlTop: b.top, urlBottom: b.bottom, headTop: h.top, headBottom: h.bottom, width: innerWidth,
                   url: u.textContent.trim() }; }"""
        for width in (717, 739):
            ctx = new_context(width, 1000)
            try:
                for path in longest:
                    with self.subTest(width=width, page=path):
                        page = open_page(ctx, path)
                        want = paper_of(page.evaluate("document.querySelector('link[rel=canonical]').href"))
                        page.emulate_media(media="print")
                        st = page.evaluate(look)
                        self.assertEqual(st["name"], "Grapevine / La Viña")
                        self.assertFalse(st["nameCut"], st)
                        self.assertTrue(st["lineShown"], st)
                        self.assertFalse(st["lineCut"], st)
                        self.assertEqual(st["url"], want)
                        self.assertLessEqual(st["logoRight"], st["urlLeft"] + 0.5, st)
                        self.assertLessEqual(st["urlRight"], st["width"] + 0.5, st)
                        self.assertTrue(st["headTop"] <= st["urlTop"] and st["urlBottom"] <= st["headBottom"] + 1, st)
                        page.close()
            finally:
                ctx.close()

    def test_folded_answers_open_for_the_printout(self):
        """print-8 (the script's part): a browser without ::details-content (Firefox, older Safari) — stood in for here —
        prints /contribute/'s questions with their answers, and the page is left as it was."""
        ctx = new_context(1280, 900)
        ctx.add_init_script("""(() => { const s = CSS.supports.bind(CSS);
          CSS.supports = (...a) => (a.length === 1 && /details-content/.test(a[0])) ? false : s(...a); })();""")
        try:
            page = open_page(ctx, "contribute/")
            count = "() => [...document.querySelectorAll('details.read-faq')].map((d) => d.open)"
            before = page.evaluate(count)
            self.assertGreaterEqual(len(before), 5)
            self.assertFalse(any(before))
            page.evaluate("dispatchEvent(new Event('beforeprint'))")
            self.assertTrue(all(page.evaluate(count)))
            page.evaluate("dispatchEvent(new Event('afterprint'))")
            self.assertEqual(page.evaluate(count), before)
        finally:
            ctx.close()


LINE = """() => { const a = document.querySelector('.site-logo'), line = a.querySelectorAll(':scope > span:last-child > span')[1];
  const cs = getComputedStyle(line), r = a.getBoundingClientRect(), q = document.querySelector('.site-actions').getBoundingClientRect();
  const nav = document.querySelector('.site-nav'), v = nav.getBoundingClientRect();
  return { size: parseFloat(cs.fontSize), shown: cs.display !== 'none', cut: line.scrollWidth > line.clientWidth + 0.5,
           right: r.right, next: v.width ? v.left : q.left }; }"""


class CommitteeLine(unittest.TestCase):
    def test_12px_and_whole(self):
        """screens-9 (the header's part): 10.56px until round 50."""
        for lang in ("en", "es"):
            for width in (640, 1024, 1280, 1440):
                with self.subTest(lang=lang, width=width):
                    ctx = new_context(width, 800, lang=lang)
                    try:
                        page = open_page(ctx, "es/" if lang == "es" else "")
                        st = page.evaluate(LINE)
                        self.assertTrue(st["shown"])
                        self.assertGreaterEqual(st["size"], 12)
                        self.assertFalse(st["cut"], st)
                        self.assertLessEqual(st["right"], st["next"], st)
                    finally:
                        ctx.close()


if __name__ == "__main__":
    unittest.main()
