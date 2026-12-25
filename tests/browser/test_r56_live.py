"""Round 56 · the live vine in a real browser, on the built site (tests/browser/__init__.py says how to run these; the
script on its own — how it moves, rests and gives up —: tests/test_r56_live.py; the still picture that every page starts
with: test_r56_hero.py). hero-vine.js puts the vine of the still picture together from parts and moves it, drawn by the
graphics card in a worker. These checks have a browser of their own that draws without a graphics card, the same on every
computer, and <html data-vine="always">, which tells the script to be content with that.

  * Place    — the live vine takes the still picture's place where that was, on every kind of page and screen: the hero does
               not change, and seen from far off neither does the picture.
  * Answers  — the light goes to the pointer, also over a card or the menu, and to whatever has the keyboard's focus; a click
               or a tap sends a gust; buttons and links in the hero stay what they were.
  * Stops    — for a reader who asks for less motion, high contrast, Data saver or forced colours, there and then, and starts
               again when they change their mind; nothing of it is loaded for someone who had asked before; paper gets none;
               out of sight, in a hidden tab, under whatever covers the page and some time after the last touch it rests.
               Offline it goes on.
  * Without  — no graphics card, no file, no worker, no script: the still picture, and no error.
  * Fits     — another window size or text size: the vine that belongs there, in its place, one canvas.
  * Readable — the words over it, while a gust and the pointer's light go through it: 4.5:1 (3:1 for large type).
"""
from __future__ import annotations

import io
import json
import time
import unittest

from scripts.ops.site_browser import launch

from . import test_site_in_browser as site
from .test_r56_hero import LINES, SETTLED, longest_events, too_faint
from .test_site_in_browser import S, answered, url

SOFTWARE = ["--disable-gpu", "--enable-unsafe-swiftshader"]
ALWAYS = """new MutationObserver((seen, me) => {
  if (document.documentElement) { document.documentElement.setAttribute("data-vine", "always"); me.disconnect(); }
}).observe(document, { childList: true });"""


# the vine stops, as in a tab in the background, the moment it is live: what is seen then is its first picture, however slow the computer
AT_ONCE_STILL = """new MutationObserver((seen, me) => {
  if (!document.querySelector(".gv-hero.is-live")) return;
  me.disconnect(); Object.defineProperty(document, "hidden", { configurable: true, get: () => true }); document.dispatchEvent(new Event("visibilitychange"));
}).observe(document, { childList: true, subtree: true, attributes: true, attributeFilter: ["class"] });"""


def setUpModule():
    site.setUpModule()
    try:
        S["live"], _ = launch(S["pw"], channel=S["channel"], args=SOFTWARE)
    except BaseException:
        site.tearDownModule()
        raise


def tearDownModule():
    try:
        S["live"].close()
    except Exception:  # (not started)
        pass
    site.tearDownModule()


class Case(unittest.TestCase):
    def open(self, path: str = "", width: int = 1440, height: int = 900, live: bool | None = True, prefs: dict | None = None,
             init: str = "", motion: str = "no-preference", block: tuple = (), touch: bool = False, **media):
        """A page of the site, waited for until its vine lives (live=True) or it is certain that it will not (False). It closes
        the page opened before it: without a graphics card two of them are a lot of work."""
        self.close()
        ctx = self.ctx = S["live"].new_context(viewport={"width": width, "height": height}, reduced_motion=motion, service_workers="block",
                                    timezone_id="America/Chicago", locale="en-US", has_touch=touch, is_mobile=touch, **media)
        self.addCleanup(self.close)
        ctx.add_init_script(ALWAYS + init)
        if prefs:
            ctx.add_init_script("localStorage.setItem('gvlv-prefs', " + json.dumps(json.dumps({**prefs, "v": 2})) + ");")
        page = ctx.new_page()
        page.asked, page.wrong = [], []
        page.on("request", lambda r: page.asked.append(r.url.rsplit("/", 1)[1].split("?")[0]) if "/img/hero/" in r.url else None)
        page.on("pageerror", lambda e: page.wrong.append(str(e)))
        page.on("console", lambda m: page.wrong.append(m.text) if m.type == "error" and "hero" in m.text + str(m.location) else None)
        for name in block:
            page.route(f"**/img/hero/{name}*", lambda route: route.abort())
        answered(page.goto(url(path), wait_until="load", timeout=60_000), path)
        page.evaluate("document.fonts.ready.then(() => 1)")
        if live:
            page.wait_for_selector(".is-live > .hero-live", timeout=30_000, state="attached")
        elif live is False:
            page.wait_for_function("!!window.GVHero", timeout=30_000)
            page.wait_for_timeout(700)
        return page

    def close(self) -> None:
        if getattr(self, "ctx", None):
            self.ctx.close()
        self.ctx = None

    def state(self, page) -> dict:
        return page.evaluate("GVHero.state()")

    def until(self, page, what, seconds: float = 10) -> dict:
        """The vine's state, as soon as what(state) is true. (Playwright's wait_for_function takes a promise for an answer:
        it waits for nothing that the page only promises, as GVHero.state() does.)"""
        end = time.monotonic() + seconds
        while not what(state := self.state(page)):
            self.assertLess(time.monotonic(), end, f"not within {seconds} s: {state}")
            page.wait_for_timeout(100)
        return state

    def rests(self, page, yes: bool = True) -> None:
        self.until(page, lambda s: s["running"] is not yes)

    def is_still(self, page, picture: bool = True) -> None:
        self.assertEqual(page.evaluate("document.querySelectorAll('.gv-hero > canvas').length"), 0)
        self.assertFalse(page.evaluate("document.querySelector('.gv-hero').classList.contains('is-live')"))
        self.assertEqual("img/hero/vine-" in page.evaluate("getComputedStyle(document.querySelector('.gv-hero')).backgroundImage"), picture)
        self.assertEqual(page.wrong, [])


class Place(Case):
    def test_where_the_still_picture_was(self):
        from PIL import Image, ImageChops
        for path, width, height in (("", 1440, 900), ("events/", 1920, 1080), ("games/crossword/", 1100, 800), ("", 390, 844),
                                    ("events/", 820, 1180), (longest_events("en", 1)[0], 1440, 900)):
            with self.subTest(page=path, width=width):
                hero = "(() => { const b = document.querySelector('.gv-hero').getBoundingClientRect(), t = document.querySelector('.gv-hero h1').getBoundingClientRect(); return [b.top, b.height, t.top, t.height]; })()"

                def seen(page):
                    clip = {"x": 0, "y": 0, "width": width, "height": min(int(page.evaluate(hero)[1]), height)}
                    return Image.open(io.BytesIO(page.screenshot(clip=clip))).convert("RGB").resize((width // 16, clip["height"] // 16), Image.BOX)
                page = self.open(path, width, height, live=False, motion="reduce")
                still, was = seen(page), page.evaluate(hero)
                live = self.open(path, width, height, init=AT_ONCE_STILL)
                self.assertEqual(live.evaluate(hero), was)
                box = live.evaluate("""(() => { const c = document.querySelectorAll(".gv-hero > canvas"), b = c[0].getBoundingClientRect(), h = document.querySelector(".gv-hero").getBoundingClientRect(), s = getComputedStyle(c[0]);
                  return [c.length, c[0].getAttribute("aria-hidden"), s.pointerEvents, b.left - h.left, b.top - h.top, b.width - h.width, b.height - h.height]; })()""")
                self.assertEqual(box, [1, "true", "none", 0, 0, 0, 0])
                live.wait_for_timeout(750)                                # (it fades in over the still picture)
                raw = ImageChops.difference(still, seen(live)).tobytes()
                off = [max(raw[i:i + 3]) for i in range(0, len(raw), 3)]
                # in 16 px squares: 1.3 to 1.9 on average, at most one in 200 much. Another
                # place, size or colour changes many: 12 px beside it 5, 24 px 7 and one square in 30
                self.assertLess(sum(off) / len(off), 2.2)
                self.assertLess(sum(v > 48 for v in off) / len(off), .008)
                self.assertEqual(live.wrong, [])

    def test_the_files_of_its_own_vine_only(self):
        for width, want in ((390, "phone"), (1440, "wide")):
            with self.subTest(width=width):
                page = self.open("", width)
                self.assertEqual(sorted(page.asked), [f"live-{want}.avif", f"live-{want}.json", f"vine-{want}.avif"])


class Answers(Case):
    def test_the_pointer_carries_the_light(self):
        page = self.open("")
        self.assertFalse(self.state(page)["here"])
        left = page.evaluate(LINES)["bunch"] - 480                        # where the picture's left edge is (.2553 × 1880)
        card = page.evaluate("(() => { const b = document.querySelector('.gv-hero-aside').getBoundingClientRect(); return [b.left + 60, b.top + 40]; })()")
        for place, (x, y) in {"on the grapes": (left + 560, 260), "on the card": card, "on the menu": (900, 30)}.items():
            with self.subTest(place=place):
                page.mouse.move(x - 40, y)
                page.mouse.move(x, y, steps=8)
                page.wait_for_timeout(700)
                s = self.state(page)
                self.assertTrue(s["here"])
                self.assertLess(abs(s["lamp"][0] - (x - left)), 25)
                self.assertLess(abs(s["lamp"][1] - y), 25)
        page.mouse.move(700, 890, steps=4)                                # under the hero
        page.wait_for_timeout(200)
        self.assertFalse(self.state(page)["here"])
        self.assertEqual(page.wrong, [])

    def test_a_click_and_a_tap_send_a_gust(self):
        def calm(s):                                                         # the wind that wakes it, after .35 s, is a gust of its own
            return s["time"] > 1 and not s["waves"]
        page = self.open("")
        self.until(page, calm, 20)
        page.mouse.click(1000, 440)
        s = self.state(page)
        self.assertEqual((s["waves"], s["sparks"]), (1, 0))
        self.assertGreater(s["falling"], 0, "a click takes a leaf along")
        phone = self.open("", 390, 844, touch=True)
        self.until(phone, calm, 20)
        phone.touchscreen.tap(330, 40 + 60)
        s = self.state(phone)
        self.assertEqual((s["waves"], s["here"]), (1, False), "a finger that has gone holds no light")
        self.assertEqual(s["sparks"], 7, "under a finger fireflies fly up")
        self.assertGreater(s["falling"], 0, "…and a leaf comes loose")
        phone.keyboard.press("Shift")
        phone.touchscreen.tap(330, 40 + 60)
        phone.evaluate("document.querySelector('.gv-hero-body a').focus({ preventScroll: true })")      # a tap on a button does so
        phone.wait_for_timeout(200)
        self.assertFalse(self.state(phone)["here"])

    def test_on_a_phone_leaves_fall_by_themselves(self):
        # (the owner: "the leaves do not fall on phone screen")
        page = self.open("events/", 390, 844, touch=True)
        self.until(page, lambda s: s["falling"] > 0, 20)
        page.keyboard.press("Shift")                                        # (left alone for a minute the vine goes to rest)
        self.until(page, lambda s: s["falling"] == 0, 50)                  # …and it is gone at the hero's foot
        page.keyboard.press("Shift")
        self.until(page, lambda s: s["falling"] > 0, 50)
        self.assertEqual(page.wrong, [])

    def test_the_keyboard_carries_the_light(self):
        page = self.open("")
        left = page.evaluate(LINES)["bunch"] - 480
        middle = "(() => { const e = document.activeElement, b = e.getBoundingClientRect(); return e.closest('.gv-hero-body') && [b.left + b.width / 2, b.top + b.height / 2]; })()"
        for _ in range(30):
            page.keyboard.press("Tab")
            if at := page.evaluate(middle):
                break
        self.assertTrue(at, "no button of the hero within 30 steps")
        page.wait_for_timeout(700)
        s = self.state(page)
        self.assertTrue(s["here"])
        self.assertLess(abs(s["lamp"][0] - (at[0] - left)) + abs(s["lamp"][1] - at[1]), 40)
        page.evaluate("document.querySelector('footer a').focus({ preventScroll: true })")      # further on, outside the hero
        page.wait_for_timeout(200)
        self.assertFalse(self.state(page)["here"])
        # a click gives a button the focus too: then the light stays with the pointer
        page.mouse.move(700, 300, steps=3)
        page.evaluate("document.querySelector('.gv-hero-body a').focus({ preventScroll: true })")
        page.wait_for_timeout(700)
        s = self.state(page)
        self.assertTrue(s["here"])
        self.assertLess(abs(s["lamp"][0] - (700 - left)) + abs(s["lamp"][1] - 300), 40)
        self.assertEqual(page.wrong, [])

    def test_the_vine_knows_the_cards_and_the_page_before(self):
        # the leaf falls beside the cards; on a visit's next pages the lights need not come on one by one again
        there = "[...document.querySelectorAll('.gv-hero-aside, .hero-aside')].filter((e) => e.offsetWidth).length"
        page = self.open("events/")                                       # (its card goes when no assembly lies ahead)
        s = self.state(page)
        self.assertEqual((s["cards"], s["again"]), (page.evaluate(there), False), "a first page")
        page = self.open("")
        s = self.state(page)
        self.assertEqual((s["cards"], s["again"]), (page.evaluate(there), False))
        self.assertGreater(s["cards"], 0)
        with page.expect_navigation(wait_until="load"):
            page.evaluate("document.querySelector('footer a[href*=\"/meetings/\"], a[href*=\"/meetings/\"]').click()")
        page.wait_for_selector(".is-live > .hero-live", timeout=30_000, state="attached")
        self.assertTrue(self.state(page)["again"])

    def test_it_stands_in_nobodys_way(self):
        for path, width in (("", 1440), ("events/", 390)):
            page = self.open(path, width)
            links = page.evaluate("""[...document.querySelectorAll(".gv-hero-copy a, .gv-hero-copy button, .hero-side a, .hero-side button, header a, header button")].filter((e) => e.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }))
              .map((e) => [e, e.getClientRects()[0]]).filter(([e, b]) => b && b.width > 4 && b.top >= 0 && b.bottom < innerHeight && b.left >= 0 && b.right <= innerWidth)
              .map(([e, b]) => { const at = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2); return e === at || e.contains(at); })""")
            self.assertGreater(len(links), 4)
            self.assertTrue(all(links))


class Stops(Case):
    def test_there_and_then_and_back(self):
        page = self.open("")
        for name, choice, picture in (("less motion", {"motion": "reduce"}, True), ("high contrast", {"contrast": "high"}, True), ("Data saver", {"saver": "on"}, False)):
            with self.subTest(setting=name):
                page.evaluate("(choice) => { GV.prefs.set(choice); }", choice)
                page.wait_for_function("!document.querySelector('.gv-hero > canvas')", timeout=5_000)
                self.is_still(page, picture)
                page.evaluate("GV.prefs.reset()")
                page.wait_for_selector(".is-live > .hero-live", timeout=30_000, state="attached")
        for name, on, off, picture in (("the device's less motion", {"reduced_motion": "reduce"}, {"reduced_motion": "no-preference"}, True),
                                       ("forced colours", {"forced_colors": "active"}, {"forced_colors": "none"}, False)):
            with self.subTest(setting=name):
                page.emulate_media(**on)
                page.wait_for_function("!document.querySelector('.gv-hero > canvas')", timeout=5_000)
                self.is_still(page, picture)
                page.emulate_media(**off)
                page.wait_for_selector(".is-live > .hero-live", timeout=30_000, state="attached")

    def test_nothing_is_loaded_for_whoever_asked_before(self):
        for name, prefs, media, picture in (("less motion", {"motion": "reduce"}, {}, True), ("high contrast", {"contrast": "high"}, {}, True),
                                            ("Data saver", {"saver": "on"}, {}, False), ("the device's less motion", None, {"motion": "reduce"}, True),
                                            ("forced colours", None, {"forced_colors": "active"}, False)):
            for width in (390, 1440):
                with self.subTest(setting=name, width=width):
                    page = self.open("", width, live=False, prefs=prefs, **media)
                    self.assertEqual([f for f in page.asked if f.startswith("live-")], [])
                    self.is_still(page, picture)

    def test_paper_gets_none(self):
        page = self.open("")
        page.emulate_media(media="print")
        # (for paper main.css names no scene: the script takes the canvas away a moment later)
        self.assertTrue(page.evaluate("[...document.querySelectorAll('.hero-live')].every((e) => getComputedStyle(e).display === 'none')"))

    def test_out_of_sight_it_rests(self):
        page = self.open("")
        self.assertTrue(self.state(page)["running"])
        page.evaluate("scrollTo({ top: document.body.scrollHeight, behavior: 'instant' })")
        page.wait_for_timeout(500)
        first = self.state(page)
        page.wait_for_timeout(500)
        self.assertEqual((first["running"], self.state(page)["time"]), (False, first["time"]))
        page.evaluate("scrollTo({ top: 0, behavior: 'instant' })")
        page.wait_for_timeout(500)
        self.assertTrue(self.state(page)["running"])
        # a tab in the background
        page.evaluate("Object.defineProperty(document, 'hidden', { configurable: true, get: () => true }); document.dispatchEvent(new Event('visibilitychange'))")
        page.wait_for_timeout(200)
        self.assertFalse(self.state(page)["running"])
        page.evaluate("delete document.hidden; document.dispatchEvent(new Event('visibilitychange'))")
        page.wait_for_timeout(200)
        self.assertTrue(self.state(page)["running"])

    def test_under_a_presentation_or_the_booths_display_it_rests(self):
        for path, opened, back in (("orientation/?present=history-grapevine-la-vina", "gvp-open", True), ("about/?booth=start", "gvb-open", False)):
            with self.subTest(page=path):
                page = self.open(path)
                page.wait_for_function("(c) => document.documentElement.classList.contains(c)", arg=opened, timeout=30_000)
                self.rests(page)
                if back:
                    page.wait_for_selector(".gvp-btn[data-gvp-act='close']", state="attached", timeout=10_000)
                    page.evaluate("document.querySelector(\".gvp-btn[data-gvp-act='close']\").click()")
                    page.wait_for_function("(c) => !document.documentElement.classList.contains(c)", arg=opened, timeout=10_000)
                    self.rests(page, False)
                self.assertEqual(page.wrong, [])


    def test_under_the_raffles_big_screen_or_a_full_screen_video_it_rests(self):
        page = self.open("")
        page.evaluate("document.documentElement.classList.add('rfl-presenting')")        # raffle.js
        self.rests(page)
        page.evaluate("document.documentElement.classList.remove('rfl-presenting')")
        self.rests(page, False)
        for name, element, want in (("something else", "main section:last-of-type", False), ("the page", "html", True)):
            with self.subTest(full_screen=name):
                page.evaluate("(css) => { Object.defineProperty(document, 'fullscreenElement', { configurable: true, get: () => css && document.querySelector(css) }); document.dispatchEvent(new Event('fullscreenchange')); }", element)
                self.rests(page, not want)
        page.evaluate("delete document.fullscreenElement; document.dispatchEvent(new Event('fullscreenchange'))")
        self.rests(page, False)
        self.assertEqual(page.wrong, [])

    def test_it_rests_when_nobody_is_there_and_wakes(self):
        # the clock of the page: 180 000 ms without a touch are over at once. A page that was ready within its first second
        # never set it, and the vine went on for ever
        page = self.open("", init="""{ const wait = window.setTimeout; window.setTimeout = (f, ms, ...a) => wait(f, ms === 180000 ? 1500 : ms, ...a);
          const now = performance.now.bind(performance), from = now(); performance.now = () => Math.min(900, now() - from); }""")
        self.until(page, lambda s: s["time"] > 2 and not s["running"], 30)
        self.assertGreater(self.state(page)["lit"], 3, "the string of lights stays on")
        page.set_viewport_size({"width": 1400, "height": 900})
        page.wait_for_timeout(600)
        self.assertFalse(self.state(page)["running"], "a new window size is nobody's hand")
        page.mouse.move(700, 300, steps=3)
        self.rests(page, False)

    def test_offline_it_goes_on(self):
        for name, prefs, want in (("everyone", None, True), ("who chose Data saver", {"saver": "on"}, False)):
            with self.subTest(reader=name):
                page = self.open("", live=want, prefs=prefs)
                self.ctx.set_offline(True)
                page.wait_for_function("document.documentElement.getAttribute('data-saver') === 'on'", timeout=10_000)
                page.wait_for_timeout(500)
                if want:
                    self.assertTrue(self.state(page)["running"])
                    self.assertIn("img/hero/vine-wide", page.evaluate("getComputedStyle(document.querySelector('.gv-hero')).backgroundImage"))
                else:
                    self.is_still(page, picture=False)
                self.ctx.set_offline(False)
                page.wait_for_function("(v) => document.documentElement.getAttribute('data-saver') === v", arg="on" if prefs else "off", timeout=10_000)
                self.assertFalse(page.evaluate("document.documentElement.classList.contains('hero-kept')"))


    def test_started_offline_without_its_files_it_starts_again_online(self):
        # (it gave up for good: the reader had to load the page again)
        page = self.open("", live=None, block=("live-",), init="Object.defineProperty(navigator, 'onLine', { configurable: true, get: () => !!window.back });")
        page.wait_for_function("!!window.GVHero && !document.querySelector('.gv-hero > canvas')", timeout=20_000)
        self.is_still(page)
        self.assertTrue(page.evaluate("document.documentElement.classList.contains('hero-kept')"))
        page.unroute("**/img/hero/live-*")
        page.evaluate("window.back = true; window.dispatchEvent(new Event('online'))")
        page.wait_for_selector(".is-live > .hero-live", timeout=30_000, state="attached")


class Without(Case):
    NO_WORKER = "delete window.OffscreenCanvas;"

    def test_no_worker_the_page_draws_it(self):
        page = self.open("", init=self.NO_WORKER + """window.freed = 0; { const get = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (...a) {
          const gl = get.apply(this, a); if (gl && a[0] === "webgl2") { const ask = gl.getExtension.bind(gl); gl.getExtension = (n) => { const x = ask(n); return n === "WEBGL_lose_context" && x ? { loseContext() { window.freed++; x.loseContext(); } } : x; }; } return gl; }; }""")
        s = self.state(page)
        self.assertEqual((s["live"], s["worker"], s["running"], page.wrong), (True, False, True, []))
        page.evaluate("GV.prefs.set({ motion: 'reduce' })")
        page.wait_for_function("!document.querySelector('.gv-hero > canvas')", timeout=5_000)
        self.assertEqual(page.evaluate("window.freed"), 1, "the graphics card's memory is free at once")

    def test_no_graphics_card_the_still_picture(self):
        page = self.open("", live=False, init=self.NO_WORKER + "HTMLCanvasElement.prototype.getContext = () => null;")
        self.is_still(page)
        self.assertEqual(self.state(page), {"scene": "", "live": False})

    def test_a_processor_that_calls_itself_a_graphics_card(self):
        # (this browser has none: without "always" the still picture stays, also when the browser does not own up to it itself)
        page = self.open("", live=False, init=self.NO_WORKER + """{ const get = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (kind, o) {
          return get.call(this, kind, o && { ...o, failIfMajorPerformanceCaveat: false }); }; }""" + "new MutationObserver(() => { const d = document.documentElement; if (d && d.hasAttribute('data-vine')) d.removeAttribute('data-vine'); }).observe(document, { childList: true, subtree: true, attributes: true });")
        page.wait_for_function("!document.querySelector('.gv-hero > canvas')", timeout=10_000)
        self.is_still(page)

    def test_a_missing_file_the_still_picture(self):
        for name, block in (("the pictures", ("live-wide.avif", "live-wide.webp")), ("the places", ("live-wide.json",))):
            with self.subTest(missing=name):
                page = self.open("", live=False, block=block)
                page.wait_for_function("!document.querySelector('.gv-hero > canvas')", timeout=10_000)
                self.is_still(page)
        page = self.open("", block=("live-wide.avif",))                   # only the AVIF: then the WebP
        self.assertIn("live-wide.webp", page.asked)
        self.assertEqual(page.wrong, [])

    def test_no_script_the_still_picture(self):
        ctx = S["live"].new_context(viewport={"width": 1440, "height": 900}, java_script_enabled=False)
        self.addCleanup(ctx.close)
        page, asked = ctx.new_page(), []
        page.on("request", lambda r: asked.append(r.url.rsplit("/", 1)[1].split("?")[0]) if "/img/hero/" in r.url else None)
        # (without the head's script it is asked for when the page is first drawn, on a slow runner a moment after `load`)
        with page.expect_request("**/img/hero/*", timeout=30_000):
            page.goto(url(""), wait_until="load", timeout=60_000)
        page.wait_for_timeout(300)
        self.assertEqual(asked, ["vine-wide.avif"])


class Fits(Case):
    def test_another_window_or_text_size(self):
        page = self.open("")
        for width, height, want in ((1000, 800, "phone"), (1920, 1000, "wide"), (390, 844, "phone"), (1280, 720, "wide")):
            with self.subTest(width=width):
                page.set_viewport_size({"width": width, "height": height})
                page.evaluate(SETTLED)
                page.wait_for_function("(w) => { const c = document.querySelector('.is-live > .hero-live'); return c && getComputedStyle(c).getPropertyValue('--scene').trim() === w; }", arg=want, timeout=30_000)
                page.wait_for_timeout(300)
                self.assertEqual(self.state(page)["scene"], want)
                self.assertEqual(page.evaluate("""(() => { const c = document.querySelectorAll(".gv-hero > canvas"), h = document.querySelector(".gv-hero"); return [c.length, c[0].clientWidth - h.clientWidth, c[0].clientHeight - h.clientHeight]; })()"""), [1, 0, 0])
        page.evaluate("GV.prefs.set({ text: 150 })")
        page.wait_for_function("(() => { const c = document.querySelector('.is-live > .hero-live'); return c && getComputedStyle(c).getPropertyValue('--scene').trim() === 'phone'; })()", timeout=30_000)
        self.assertEqual(self.state(page)["scene"], "phone")
        self.assertEqual(page.wrong, [])


class Room(Case):
    def test_the_panel_over_the_lower_edge(self):
        # where the hero's open sky ends. An event's own page has no panel there: 2.5rem were taken off all the same, and a
        # bare wire ran through the foot of the date line
        for path, width, want in (("events/", 1440, 40), ("events/", 390, 24), (longest_events("en", 1)[0], 1440, 0), (longest_events("en", 1)[0], 390, 0)):
            with self.subTest(page=path, width=width):
                page = self.open(path, width, init=self.TOLD)
                self.assertEqual(page.evaluate("window.told.size[1] - window.told.floor"), want)

    def test_the_menu_as_high_as_it_is(self):
        # (offline: the notice under the menu is part of it, and the bunch hangs below that)
        page = self.open("events/", 390, 844, init=self.TOLD)
        told = "[window.told.menu, window.told.place[1]]"
        menu, top = page.evaluate(told)
        self.assertEqual(menu, page.evaluate("document.querySelector('.site-header').getBoundingClientRect().bottom"))
        self.assertLess(abs(page.evaluate("window.told.words[0][3]") - (menu - 4)), 1, "the box that lights and fireflies keep out of")
        self.ctx.set_offline(True)
        page.wait_for_function("(m) => window.told.menu > m + 30", arg=menu, timeout=10_000)
        page.wait_for_timeout(700)
        now, below = page.evaluate(told)
        self.assertLess(abs(now - page.evaluate("document.querySelector('.pwa-bar').getBoundingClientRect().bottom")), 1.5)
        self.assertLess(abs((below - top) - (now - menu)), 1)
        self.assertEqual(page.wrong, [])

    TOLD = """{ const post = Worker.prototype.postMessage; Worker.prototype.postMessage = function (m, ...a) { if (m.view) window.told = m.view; return post.call(this, m, ...a); }; }"""

    def test_the_lights_keep_clear_of_what_is_there_only(self):
        # the boxes of the words that the script tells the vine: every line of text, button and icon, and nothing else (a
        # row of buttons counted as wide as the page: the fireflies went out over the empty rest of it)
        for path in ("events/", "photos/", longest_events("en", 1)[0]):
            with self.subTest(page=path):
                page = self.open(path, init=self.TOLD)
                extra, missing = page.evaluate("""() => {
                  const hero = document.querySelector(".gv-hero"), h = hero.getBoundingClientRect(), there = [], walk = document.createTreeWalker(hero.querySelector(".gv-hero-copy"), NodeFilter.SHOW_TEXT);
                  for (let n; (n = walk.nextNode());) if (n.data.trim() && n.parentElement.checkVisibility({ checkVisibilityCSS: true })) { const r = document.createRange(); r.selectNodeContents(n); there.push(...r.getClientRects()); }
                  hero.querySelectorAll(".gv-hero-copy :is(a, button, svg, img, summary)").forEach((e) => { if (e.checkVisibility({ checkVisibilityCSS: true })) there.push(e.getBoundingClientRect()); });
                  const at = there.filter((b) => b.width > 2 && b.height > 2).map((b) => [b.left - h.left, b.top - h.top, b.right - h.left, b.bottom - h.top]), told = window.told.words.slice(1);
                  const inside = (a, b, by) => a[0] >= b[0] - by && a[1] >= b[1] - by && a[2] <= b[2] + by && a[3] <= b[3] + by;
                  return [told.filter((t) => t[2] - t[0] > 60 && !at.some((a) => inside(t, a, 14))), at.filter((a) => !told.some((t) => inside(a, t, 2)))];
                }""")
                self.assertEqual((extra, missing), ([], []))


class Readable(Case):
    def test_nothing_is_blurred_behind_its_buttons(self):
        page = self.open("")                                              # (the browser would work it out anew for every picture of the vine)
        self.assertEqual(page.evaluate("[...new Set([...document.querySelectorAll('.gv-hero .btn-on-dark')].map((e) => getComputedStyle(e).backdropFilter))]"), ["none"])

    def test_while_a_gust_and_the_light_go_through_it(self):
        for path, width, height, light in (("", 1440, 900, (760, 250)), ("", 1100, 800, (640, 200)), ("", 1024, 768, (600, 220)), ("", 390, 844, (330, 60)), ("photos/", 1440, 900, (720, 300)),
                                           ("events/", 1920, 1080, (1000, 200)), ("events/", 820, 1180, (700, 70)), (longest_events("en", 1)[0], 1440, 900, (1250, 90))):
            for wait in (250, 900):
                with self.subTest(page=path, width=width, wait=wait):
                    page = self.open(path, width, height)
                    page.wait_for_timeout(2500)

                    def play():
                        page.mouse.move(light[0] - 60, light[1])
                        page.mouse.move(*light, steps=10)
                        page.mouse.down()
                        page.mouse.up()
                        page.wait_for_timeout(wait)
                    # the click is meant for the vine, not for a link that may lie there
                    page.evaluate("document.addEventListener('click', (e) => e.preventDefault(), true)")
                    low, looked_at = too_faint(page, play)
                    self.assertGreater(looked_at, 8)
                    self.assertEqual(low, [])


if __name__ == "__main__":
    unittest.main()
