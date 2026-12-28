"""Round 39 · the presentations' video and audio slides and the newest issues' covers, in a real browser on the built
site (tests/browser/__init__.py says how to run these; they share test_site_in_browser.py's site server and browser).
The offline side: tests/test_presentations.py (the rules), tests/test_presentations_build.py (the deck files),
tests/test_presentations_core.py (the player's logic), tests/test_presentations_media.py (nothing copied, the notes).

Since 2026-11-29 a video or a recording plays in GOOGLE DRIVE'S OWN PLAYER (an <iframe> of
https://drive.google.com/file/d/<id>/preview — the owner's choice: Drive refuses its files to a <video> / <audio> on
another site). The deck is the sample workshop (tests/fixtures/presentations/sample-workshop.yml: a part of a video,
0:04 to 0:20, a story from La Viña's audio edition, the newest issues' covers, this month's issues), its file made
here with the build's own code (eleventy/filters/presentations.js) and the tests' own media registry
(tests/fixtures/presentations-media.yml: made-up Drive ids), and served in place of one of the site's decks. NOTHING
reaches Google: Drive's player is answered here with a small page of the test's own (FAKE_PLAYER), every other Google
address is refused and counted.

  * VideoSlide    — the room screen before Play: the poster (a file of the site, loaded), the title, the part's times
                    and a real Play button in the deck's language — no iframe, nothing asked of Google Drive; Play
                    puts Drive's player in the media box (src …/preview?autoplay=1#t=4: Drive starts the part there;
                    allow="autoplay; fullscreen", allowfullscreen, its title) and, once Drive's page is there, the
                    keyboard: Drive's page has the focus and hears Space and PageDown (the presenter's clicker), which
                    leave the slide where it is; a key the browser sends to the slides all the same (while Drive's page
                    loads, or later on a busy computer) turns no page either and gives the keyboard to Drive's page; a
                    click on the poster around the button is Play too, never a page turn; the next slide takes the
                    iframe away.
  * Keyboard      — one window: K shows Drive's player (once: K again adds none, and gives Drive's page the keyboard
                    again), Tab reaches the Play button and Enter presses it, the black screen (B) takes the player away
                    and brings the poster back.
  * Cut           — a slide's `cut` (the sample's recording: 0:00 to 1:00, cut 1:02): the presenter view says "Gone by
                    itself at about 1:02"; 62 seconds after Drive's page has loaded (the browser's clock, run forward)
                    the room screen takes Drive's player away by itself — not a second before —, its poster says "This
                    part is over." and the presenter view says so; Play plays it again. When Drive's page never
                    loads, the count starts 15 seconds after Play all the same.
  * PresenterView — the presenter view (P: a second window) never has Drive's player: its stage is the poster card,
                    its row says "Play and stop it on the room screen" and "Starts at 0:04 · Stop at 0:20" in large
                    type; its button (and K) shows the player on the room screen, and the row then says so (the
                    button off); the next slide moves the room on and takes the player away. On /es/, alone (one
                    window), the row is in Spanish and its button shows the player on the slide itself.
  * Fallback      — no connection at all: the slide says the video plays from the committee's Google Drive and needs
                    internet, with a QR code and links to its Drive page and its YouTube copy, at once (nothing asked
                    of Google); the presenter view says it can't play; with the connection back, the poster and Play.
  * AudioSlide    — the poster strip beside its issue's cover (loaded): Play puts Drive's audio player in the strip
                    (…/preview?autoplay=1, no #t: Drive's audio player ignores it).
  * Look          — every media slide of the real decks — those shown by default and those that start switched
                    off, switched on here (a stored version of the presenter's own) —, on the room screen at 1280×720
                    in the light and the dark site theme: the poster and Play button inside the slide, nothing scrolls;
                    at 390×844 (a phone held upright) the button is 44 px or taller and its words no smaller than the
                    slide's footer, and the page never scrolls sideways. (GV_BROWSER_SHOTS=<folder> keeps a picture
                    of each.)
  * Covers        — the newest issues' covers beside a slide: each loads, with its words ("Cover of the … issue of
                    …") and the credit; this month's issues slide shows each issue's own cover. On a phone held
                    upright (390 px) their words and a video's lines are no smaller than the slide's footer, and the
                    covers follow the list with no gap.
  * PaperAndThumbs — printing (the browser's own Print) and the overview show the video's and the recording's poster
                    card — on paper with a QR code of its Drive page, without a play mark —, never Drive's player;
                    the covers and posters are in the browser's memory before the browser's own Print.
No script error on any page.
"""
from __future__ import annotations

import json
import os
import re
import sys
import unittest
from pathlib import Path

import yaml

from .test_site_in_browser import S, new_context, open_page, setUpModule, tearDownModule  # noqa: F401 (its site server)

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))
from nodejs import run_js  # noqa: E402

DECK = "sample-workshop"
# the tests' own videos and recordings (the sample deck's: never config/site.yml site.media's, which the committee may
# change) — their made-up Drive ids are what the player asks Google Drive's player for
TEST_MEDIA = yaml.safe_load((ROOT / "tests" / "fixtures" / "presentations-media.yml").read_text(encoding="utf-8"))
VIDEO_ID = TEST_MEDIA["sample-video"]["drive"]
AUDIO_ID = TEST_MEDIA["sample-audio"]["drive"]
DECK_JS = """
const P = await imp("eleventy/filters/presentations.js");
const site = (await imp("src/_data/site.js")).default();
const read = (f) => { try { return JSON.parse(fs.readFileSync("data/site/" + f, "utf8")); } catch (e) { return {}; } };
const deck = P.loadDecks("tests/fixtures/presentations", { media: input.media }).decks.find((d) => d.id === input.id);
out(JSON.parse(filters.presDeckJson(deck, { site, media: input.media, db: { articles: read("articles.json"), shop: read("shop.json") } })));
"""
# Google Drive's player, as the test answers it: a page that says where it was opened (its address, the #t= with it)
# — and the keys it hears (window.keys: the presenter's keys reach Drive's page, never the slides, while it has them;
# a Z is the test's own question, `keys_reach_drive`, and not one of them)
FAKE_PLAYER = ("<!doctype html><meta charset=utf-8><title>Fake Drive player</title>"
               "<body style='margin:0;background:#202124;color:#fff;font:16px sans-serif'><button id=play>Play</button>"
               "<p id=where></p><script>document.getElementById('where').textContent = location.href; window.keys = [];"
               "addEventListener('keydown', function (e) { if (e.key !== 'z') window.keys.push(e.key); });</script>")
# …and the same page still loading: a picture of its own never comes, so the iframe's "load" doesn't either
NEVER = "https://drive.google.com/still-loading.png"
LOADING_PLAYER = FAKE_PLAYER.replace("<p id=where>", f"<img alt='' src='{NEVER}'><p id=where>")
STATE_KEY = "gv-presentations-v1"
PREVIEW = re.compile(r"^https://drive\.google\.com/file/d/[\w-]{20,}/preview(?:\?|$)")
GOOGLE = re.compile(r"^https?://([\w-]+\.)*(google|googleapis|gstatic|googlevideo|youtube)\.com/")
STAGE = "[data-gvp-stage]"
FRAME = f"{STAGE} iframe"
SHOTS = os.environ.get("GV_BROWSER_SHOTS", "").strip()


class MediaSlides(unittest.TestCase):
    deck: dict | None = None

    def setUp(self):
        if MediaSlides.deck is None:
            MediaSlides.deck = run_js(self, DECK_JS, data={"id": DECK, "media": TEST_MEDIA})
        if not (S["site"] / "assets" / "img" / "media" / "gv-twelfth-step-tools.webp").is_file():
            self.skipTest("the built site has no posters of the committee's videos (a build before round 39)")
        self.n = {s["id"]: s["n_default"] for s in self.deck["slides"] if s["n_default"]}
        self.slide = {s["id"]: s for s in self.deck["slides"]}
        self.errors: list[str] = []
        self.players: list[str] = []      # Drive's player, asked for (answered with FAKE_PLAYER)
        self.google: list[str] = []       # any other Google address (refused)
        self.hold = False                 # Drive's player never answered (its page never loads): the routes held
        self.held: list = []
        self.loading = False              # Drive's page there, but never loaded to its end (LOADING_PLAYER)

    def context(self, lang: str = "en", width: int = 1280, height: int = 900, theme: str | None = None, deck: bool = True):
        ctx = new_context(width, height, lang=lang, theme=theme)
        if deck:
            body = json.dumps(self.deck)
            ctx.route(f"**/orientation/presentations/{DECK}.json",
                      lambda r: r.fulfill(status=200, body=body, headers={"Content-Type": "application/json"}))

        def google(route):
            u = route.request.url
            if PREVIEW.match(u):
                self.players.append(u)
                if self.hold:
                    self.held.append(route)
                    return
                route.fulfill(status=200, body=LOADING_PLAYER if self.loading else FAKE_PLAYER, headers={"Content-Type": "text/html; charset=utf-8"})
            elif u == NEVER:
                self.held.append(route)
            else:
                self.google.append(u)
                route.abort("blockedbyclient")
        ctx.route(lambda u: bool(GOOGLE.match(u)), google)
        return ctx

    def open(self, ctx, slide: str, lang: str = "en", mode: str = "", deck: str = DECK, n: int | None = None):
        page = open_page(ctx, ("es/" if lang == "es" else "") + f"orientation/?present={deck}" + (f"&mode={mode}" if mode else "")
                         + f"#slide-{n or self.n[slide]}", self.errors)
        page.locator(f'{STAGE} section.gvp-slide[data-slide="{slide}"]').wait_for(timeout=30_000)
        # (the notice about the presenter's blanks: away, as a presenter's first key puts it away)
        page.evaluate("() => { const b = [...document.querySelectorAll('[data-gvp-notice] button')].pop(); if (b) b.click(); }")
        return page

    def on(self, page, slide: str):
        page.locator(f'{STAGE} section.gvp-slide[data-slide="{slide}"]').wait_for(timeout=10_000)

    def embed(self, key: str) -> str:
        return f"https://drive.google.com/file/d/{TEST_MEDIA[key]['drive']}/preview"

    def drive_page(self, page, key: str = "sample-video"):
        """Google Drive's player's page (the test's FAKE_PLAYER) in the iframe Play put in `page`. The iframe is there
        at once, its page a moment later — once the test's route has answered it (on GitHub's runner, after the iframe
        and window.frames were there): until then it isn't among page.frames with Drive's address. Waited for, up to
        10 seconds. (page.frames is what the browser has said so far; waiting for an event hears the rest.)"""
        want = self.embed(key)
        for x in page.frames:
            if x.url.startswith(want):
                return x
        return page.wait_for_event("framenavigated", predicate=lambda x: x.url.startswith(want), timeout=10_000)

    def keys_reach_drive(self, page, fake, when: str):
        """The browser's keys go to Drive's page from now on. On a busy computer Chrome may still send them to the
        slides although the player has the focus and Drive's page says hasFocus() (presentations.js focusPlayer; so
        this module failed now and then on GitHub's runner, rounds 53 and 55): they come to the slides on the iframe,
        the slides hand the keyboard to the player again (onKey), and that one key is lost. Here it is a Z, which
        neither the slides nor FAKE_PLAYER have a use for, pressed until Drive's page hears one."""
        fake.evaluate("() => { window.asked = 0; addEventListener('keydown', (e) => { if (e.key === 'z') window.asked++; }); }")
        for _ in range(100):
            page.keyboard.press("z")
            if fake.evaluate("() => window.asked") > 0:
                return
            page.wait_for_timeout(100)
        self.fail(f"the keyboard never reached Drive's page {when}")

    def release(self):
        for r in self.held:
            try:
                r.abort()
            except Exception:
                pass
        self.held = []

    def click_beside_the_slide(self, page):
        """A click outside the player that is no page turn — beside the slide, on nothing of the bar —, as a presenter
        gets the keyboard back from Drive's player. (A real click, not a script's focus(): with that, Chrome on a busy
        computer moved the slides' active element and left the keys with Drive's page, 17 tries of 144.)"""
        spot = page.evaluate("""() => { for (let y = 4; y < innerHeight; y += 8) for (let x = 4; x < innerWidth; x += 8) {
            const e = document.elementFromPoint(x, y);
            if (e && e.closest('[data-gvp]') && !e.closest('.gvp-stage, a, button, input, summary, iframe, [data-gvp-notice], [data-gvp-toast]')) return [x, y]; }
          return null; }""")
        self.assertTrue(spot, "nowhere to click beside the slide")
        page.mouse.click(*spot)
        page.wait_for_function("() => document.activeElement === document.querySelector('[data-gvp]')", timeout=10_000)

    # ------------------------------------------------------------------------------------------------ the room screen
    def test_a_video_slide_before_and_after_play(self):
        ctx = self.context()
        try:
            page = self.open(ctx, "watch-together")
            f = page.evaluate(f"""() => {{ const f = document.querySelector('{STAGE} [data-gvp-mfacade]');
              const b = f.querySelector('button'), img = f.querySelector('img');
              return {{ tag: b.tagName, type: b.type, text: b.innerText.trim(), label: b.getAttribute('aria-label'),
                       img: img && img.getAttribute('src'), loaded: !!(img && img.complete && img.naturalWidth),
                       words: f.innerText.replace(/\\s+/g, ' '), frames: document.querySelectorAll('{FRAME}').length,
                       credit: document.querySelector('{STAGE} .gvp-s-mcredit').innerText }}; }}""")
            data = self.slide["watch-together"]["data"]
            self.assertEqual((f["tag"], f["type"], f["text"]), ("BUTTON", "button", "Play"), "a real button, in the deck's language")
            self.assertEqual(f["label"], f"Play: {data['title']}")
            self.assertTrue(f["img"].endswith("/assets/img/media/gv-twelfth-step-tools.webp"), f["img"])
            page.wait_for_function(f"() => {{ const i = document.querySelector('{STAGE} [data-gvp-mfacade] img'); return i && i.complete && i.naturalWidth > 0; }}",
                                   timeout=10_000)
            self.assertIn(data["title"], f["words"])
            self.assertIn("From 0:04 to 0:20", f["words"], "the part's times, as the notes give them")
            self.assertEqual(f["frames"], 0)
            self.assertIn("Video © AA Grapevine, Inc.", f["credit"])
            page.wait_for_timeout(400)
            self.assertEqual((self.players, self.google), ([], []), "nothing is asked of Google Drive before Play")
            # Play: Drive's own player in the media box, starting at the part's start
            page.locator(f"{STAGE} [data-gvp-mfacade] button").click()
            page.locator(FRAME).wait_for(timeout=10_000)
            fr = page.evaluate(f"""() => {{ const f = document.querySelector('{FRAME}'), box = f.parentNode.getBoundingClientRect(),
                                             r = f.getBoundingClientRect();
              return {{ src: f.getAttribute('src'), allow: f.getAttribute('allow'), full: f.hasAttribute('allowfullscreen'),
                       title: f.title, facade: !!document.querySelector('{STAGE} [data-gvp-mfacade]'),
                       fills: Math.abs(box.width - r.width) < 2 && Math.abs(box.height - r.height) < 2 && r.width > 300 }}; }}""")
            self.assertEqual(fr["src"], self.embed("sample-video") + "?autoplay=1#t=4")
            self.assertEqual((fr["allow"], fr["full"]), ("autoplay; fullscreen", True))
            self.assertEqual(fr["title"], f"Google Drive's player: {data['title']}")
            self.assertTrue(fr["fills"], "it fills the media box")
            self.assertFalse(fr["facade"])
            fake = self.drive_page(page)
            self.assertEqual(self.players, [self.embed("sample-video") + "?autoplay=1"], "Drive's player, asked once")
            fake.locator("#where").wait_for(timeout=10_000)
            self.assertTrue(fake.locator("#where").inner_text().endswith("#t=4"), "Drive starts the part at 0:04")
            # the keyboard in Drive's page once it is there: Space (its pause) and PageDown (the clicker's next) are
            # its own — the slide stays, and so does Drive's player
            fake.wait_for_function("() => document.hasFocus()", timeout=10_000)
            self.assertTrue(page.evaluate(f"() => document.activeElement === document.querySelector('{FRAME}')"), "the focus goes into Drive's player")
            self.keys_reach_drive(page, fake, "after Play")
            page.keyboard.press("Space")
            page.keyboard.press("PageDown")
            page.keyboard.press("ArrowRight")
            fake.wait_for_function("() => window.keys.length >= 3", timeout=10_000)
            self.assertEqual(fake.evaluate("() => window.keys"), [" ", "PageDown", "ArrowRight"], "the keys reach Drive's page")
            self.assertEqual(page.evaluate(f"() => [document.querySelector('{STAGE} section.gvp-slide').dataset.slide, document.querySelectorAll('{FRAME}').length]"),
                             ["watch-together", 1], "no page turn while Drive's player has the keyboard")
            # the next slide (the toolbar's Next: the keys are Drive's player's while it has the focus) takes it away
            page.evaluate(f"() => {{ window.__gvpFrame = document.querySelector('{FRAME}'); }}")
            page.locator('[data-gvp-act="next"]').click()
            self.on(page, "this-month")
            self.assertEqual(page.evaluate("() => [document.querySelectorAll('iframe').length, window.__gvpFrame.isConnected]"), [0, False],
                             "Drive's player gone with its slide (its sound too)")
            self.assertEqual(self.google, [])
            self.assertEqual(self.errors, [])
        finally:
            ctx.close()

    def test_the_keys_while_drives_page_is_still_loading(self):
        """Real keys, Drive's page there but not loaded to its end (its pictures and scripts take seconds): Chrome sends
        them to the slides, on the iframe (Safari's and Firefox's engines to Drive's page). The clicker's PageDown never
        turns the slide nor takes the player away — in Chrome it did until round 55 —, and the next one is Drive's;
        Shift+Tab leaves the player for the slides' bar (Firefox's engine keeps it in Drive's page, always did)."""
        where = f"() => [document.querySelector('{STAGE} section.gvp-slide').dataset.slide, document.querySelectorAll('{FRAME}').length]"
        for key in ("PageDown", "Shift+Tab"):
            with self.subTest(key=key):
                self.loading, self.held = True, []
                ctx = self.context()
                try:
                    page = self.open(ctx, "watch-together")
                    page.locator(f"{STAGE} [data-gvp-mfacade] button").click()
                    page.locator(FRAME).wait_for(timeout=10_000)
                    fake = self.drive_page(page)
                    fake.locator("#where").wait_for(timeout=10_000)
                    self.assertEqual(fake.evaluate("() => document.readyState"), "interactive", "still loading")
                    page.keyboard.press(key)
                    if key == "PageDown":
                        fake.wait_for_function("() => document.hasFocus()", timeout=10_000)
                        self.keys_reach_drive(page, fake, "while it loads")
                        page.keyboard.press("PageDown")
                        fake.wait_for_function("() => window.keys.length >= 1", timeout=10_000)
                        self.assertEqual(fake.evaluate("() => window.keys.pop()"), "PageDown", "the first was nobody's (or Drive's too), the second is Drive's")
                    else:
                        for _ in range(2):      # (one is enough in Chrome; Safari's engine first goes to the top of Drive's page)
                            page.wait_for_timeout(400)
                            if not page.evaluate("() => document.activeElement.matches('[data-gvp] [data-gvp-act]')"):
                                page.keyboard.press(key)
                        page.wait_for_timeout(400)
                        self.assertTrue(page.evaluate("() => document.activeElement.matches('[data-gvp] [data-gvp-act]')"), "the focus stays on the bar")
                    self.assertEqual(page.evaluate(where), ["watch-together", 1], "the slide and its player stay")
                    self.assertEqual((self.google, self.errors), ([], []))
                finally:
                    self.release()
                    ctx.close()

    def test_a_key_that_comes_to_the_slides_while_the_player_has_the_focus(self):
        """What Chrome can do on a busy computer even with Drive's page loaded (keys_reach_drive), done here on purpose:
        a key on the player's iframe itself, and one on the page while the keyboard is on its way back to the player.
        Neither is the slides' — no page turn, no black screen, the player stays —, and the keyboard goes to the player
        again, after the moment Chrome needs (HANDOVER); not when the focus has gone elsewhere in that moment. Tab, Shift
        and the browser's F keys are left alone, Escape closes. The same before Drive's page is there at all."""
        press = "const press = (el, key) => { const e = new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }); el.dispatchEvent(e); return e.defaultPrevented; };"
        stray = f"""([sel, key]) => {{ {press} const f = document.querySelector(sel);
          return {{ onPlayer: press(f, key), letGo: document.activeElement === document.body, onItsWay: press(document.body, key) }}; }}"""
        moment = f"""(sel) => {{ {press} const f = document.querySelector(sel); window.__moment = -1;
          press(f, 'PageDown'); const t = performance.now();
          const look = () => {{ if (document.activeElement === f) window.__moment = performance.now() - t; else setTimeout(look, 5); }}; look(); }}"""
        focused = f"() => document.activeElement === document.querySelector('{FRAME}')"
        where = f"""() => [document.querySelector('{STAGE} section.gvp-slide').dataset.slide, document.querySelectorAll('{FRAME}').length,
          !!window.__gvpFrame && window.__gvpFrame.isConnected]"""
        for hold in (False, True):
            with self.subTest(loaded=not hold):
                self.hold, self.held = hold, []
                ctx = self.context()
                try:
                    page = self.open(ctx, "watch-together")
                    page.locator(f"{STAGE} [data-gvp-mfacade] button").click()
                    page.locator(FRAME).wait_for(timeout=10_000)
                    fake = None if hold else self.drive_page(page)
                    if fake:
                        fake.wait_for_function("() => document.hasFocus()", timeout=10_000)
                    page.evaluate(f"() => {{ window.__gvpFrame = document.querySelector('{FRAME}'); }}")
                    for key in ("PageDown", "ArrowRight", " ", "PageUp", "ArrowLeft", "Home", "End", "b", "o", "c", "k", "7", "Enter"):
                        page.wait_for_function(focused, timeout=10_000)
                        self.assertEqual(page.evaluate(stray, [FRAME, key]), {"onPlayer": True, "letGo": True, "onItsWay": True}, key)
                        self.assertEqual(page.evaluate(where), ["watch-together", 1, True], key)
                    page.wait_for_function(focused, timeout=10_000)
                    for key in ("Shift", "F5", "F11"):
                        self.assertEqual(page.evaluate(stray, [FRAME, key]), {"onPlayer": False, "letGo": False, "onItsWay": False}, key)
                    self.assertEqual(page.evaluate("() => [...document.querySelectorAll('[data-gvp-overview], [data-gvp-drawer]')].filter((e) => e.offsetParent).length"), 0)
                    page.evaluate(moment, FRAME)
                    page.wait_for_function("() => window.__moment >= 0", timeout=10_000)
                    self.assertGreaterEqual(page.evaluate("() => window.__moment"), 100, "let go and focused again in one go: Chrome may keep the keys with the slides")
                    if fake:
                        self.keys_reach_drive(page, fake, "after a stray key")
                        page.keyboard.press("PageDown")
                        fake.wait_for_function("() => window.keys.length >= 1", timeout=10_000)
                        self.assertEqual(fake.evaluate("() => window.keys"), ["PageDown"], "the next key is Drive's")
                        self.assertEqual(page.evaluate(where), ["watch-together", 1, True])
                    # the focus moved to the bar in that moment: it stays there
                    page.wait_for_function(focused, timeout=10_000)
                    page.evaluate(f"() => {{ ({stray})(['{FRAME}', 'PageDown']); document.querySelector('[data-gvp-act=\"next\"]').focus(); }}")
                    page.wait_for_timeout(400)
                    self.assertEqual(page.evaluate("() => document.activeElement.getAttribute('data-gvp-act')"), "next")
                    # K from there: the player's again — also where the browser refuses the focus in the middle of a key
                    # (Firefox: made here on purpose)
                    page.evaluate("""() => { const real = HTMLElement.prototype.focus;
                      HTMLIFrameElement.prototype.focus = function (o) { if (!(window.event && window.event.type === 'keydown')) real.call(this, o); }; }""")
                    self.assertTrue(page.evaluate(f"() => {{ {press} return press(document.activeElement, 'k'); }}"))
                    page.wait_for_function(focused, timeout=10_000)
                    self.assertEqual(page.evaluate(where), ["watch-together", 1, True])
                    # the next slide taken in that moment: the player gone, the keyboard the slides', for good
                    self.assertTrue(page.evaluate(f"() => {{ ({stray})(['{FRAME}', 'PageDown']); document.querySelector('[data-gvp-act=\"next\"]').click(); "
                                                  "return document.activeElement === document.querySelector('[data-gvp]'); }"))
                    self.on(page, "this-month")
                    page.wait_for_timeout(400)
                    self.assertEqual(page.evaluate("() => [document.querySelectorAll('iframe').length, document.activeElement === document.querySelector('[data-gvp]')]"), [0, True])
                    # a key on the page itself, the player not on its way to the keyboard, is the slides'; Escape closes
                    page.keyboard.press("ArrowLeft")
                    self.on(page, "watch-together")
                    for key, slide in (("PageDown", "this-month"), ("Escape", "")):
                        page.locator(f"{STAGE} [data-gvp-mfacade] button").click()
                        page.locator(FRAME).wait_for(timeout=10_000)
                        if not slide:
                            page.evaluate(stray, [FRAME, key])
                            page.wait_for_function("() => !document.querySelector('[data-gvp]')", timeout=10_000)
                            break
                        page.locator('[data-gvp-act="next"]').focus()
                        page.wait_for_timeout(400)
                        page.evaluate(f"(key) => {{ {press} document.activeElement.blur(); press(document.body, key); }}", key)
                        self.on(page, slide)
                        page.keyboard.press("ArrowLeft")
                        self.on(page, "watch-together")
                    self.assertEqual(self.errors, [])
                finally:
                    self.release()
                    ctx.close()

    def test_a_click_on_the_poster_is_play(self):
        ctx = self.context()
        try:
            page = self.open(ctx, "watch-together")
            box = page.locator(f"{STAGE} [data-gvp-mfacade]").bounding_box()
            # near the poster's corner, away from the button: Play, never a page turn
            page.mouse.click(box["x"] + 20, box["y"] + 20)
            page.locator(FRAME).wait_for(timeout=10_000)
            self.assertEqual(page.evaluate(f"() => document.querySelector('{STAGE} section.gvp-slide').dataset.slide"), "watch-together")
            self.assertEqual(self.errors, [])
        finally:
            ctx.close()

    def test_the_keyboard_in_the_rooms_window(self):
        """One window, no presenter view: K shows Drive's player (K again adds no second one); Tab reaches the Play
        button and Enter presses it; the black screen takes the player away and brings the poster back."""
        ctx = self.context()
        try:
            page = self.open(ctx, "watch-together")
            page.evaluate("() => document.querySelector('[data-gvp]').focus()")
            page.keyboard.press("k")
            page.locator(FRAME).wait_for(timeout=10_000)
            fake = self.drive_page(page)
            fake.wait_for_function("() => document.hasFocus()", timeout=10_000)
            # the focus back on the slides (a click outside the player), then K again: no second player, and the
            # keyboard goes back into Drive's page
            # (asked of the slides' page: Drive's page is another process, and on GitHub's runner its hasFocus() may
            # never hear that it lost the focus — so the room's window says where the keyboard is)
            self.click_beside_the_slide(page)
            self.assertEqual(page.evaluate(f"() => [document.querySelector('{STAGE} section.gvp-slide').dataset.slide, document.querySelectorAll('{FRAME}').length]"),
                             ["watch-together", 1], "no page turn, and the player stays")
            page.keyboard.press("k")
            page.wait_for_function(f"() => document.activeElement === document.querySelector('{FRAME}')", timeout=10_000)
            fake.wait_for_function("() => document.hasFocus()", timeout=10_000)
            self.assertEqual(page.evaluate("() => document.querySelectorAll('iframe').length"), 1)
            self.assertTrue(fake.evaluate("() => document.hasFocus()"), "K again: the keyboard in Drive's page again")
            # the black screen: the room sees nothing — and hears nothing: Drive's player goes, the poster is back (the
            # keys are the dialog's again once the focus is out of Drive's player)
            self.assertTrue(page.evaluate(f"() => document.activeElement === document.querySelector('{FRAME}')"), "K: the focus in Drive's player")
            self.click_beside_the_slide(page)
            page.keyboard.press("b")
            page.locator(f"{STAGE} [data-gvp-mfacade]").wait_for(timeout=10_000)
            self.assertEqual(page.evaluate("() => document.querySelectorAll('iframe').length"), 0)
            page.keyboard.press("b")
            # Tab to the Play button, Enter
            page.locator('[data-gvp-act="next"]').focus()
            seen = []
            for _ in range(40):
                page.keyboard.press("Tab")
                seen.append(page.evaluate("() => { const a = document.activeElement; return a.matches('[data-gvp-mfacade] button') ? 'PLAY' : a.tagName; }"))
                if seen[-1] == "PLAY":
                    break
            self.assertEqual(seen[-1], "PLAY", f"Tab never reached the Play button: {seen}")
            page.keyboard.press("Enter")
            page.locator(FRAME).wait_for(timeout=10_000)
            fake = self.drive_page(page)
            fake.wait_for_function("() => document.hasFocus()", timeout=10_000)
            self.assertTrue(page.evaluate(f"() => document.activeElement === document.querySelector('{FRAME}')"))
            # Tab from there moves inside Drive's page, never back to the toolbar
            self.keys_reach_drive(page, fake, "after Enter on Play")
            page.keyboard.press("Tab")
            self.assertEqual(page.evaluate(f"() => document.activeElement === document.querySelector('{FRAME}')"), True)
            self.assertEqual(self.google, [])
            self.assertEqual(self.errors, [])
        finally:
            ctx.close()

    # ------------------------------------------------------------------------------------------------ presenter view
    def test_the_presenter_view_shows_the_player_on_the_room_screen(self):
        ctx = self.context()
        try:
            room = self.open(ctx, "watch-together")
            with room.expect_popup() as pop:
                room.keyboard.press("p")
            pv = pop.value
            pv.on("pageerror", lambda e: self.errors.append("presenter: " + str(e).splitlines()[0]))
            pv.locator("[data-gvp-pv-media]").wait_for(state="visible", timeout=30_000)
            # never Drive's player in the presenter view: its stage is the poster card and what to do
            pv.wait_for_function("() => document.querySelector('[data-gvp-stage] [data-gvp-mstatus]')", timeout=15_000)
            row = "() => ({ time: document.querySelector('[data-gvp-pv-mtime]').innerText, note: document.querySelector('[data-gvp-pv-mnote]').innerText, " \
                  "btn: document.querySelector('.gvp-pv-mload').innerText.trim(), off: document.querySelector('.gvp-pv-mload').disabled, " \
                  "size: parseFloat(getComputedStyle(document.querySelector('[data-gvp-pv-mtime]')).fontSize) })"
            pv.wait_for_function(f"() => ({row})().note === 'Play and stop it on the room screen'", timeout=10_000)
            r = pv.evaluate(row)
            self.assertEqual((r["time"], r["btn"], r["off"]), ("Starts at 0:04 · Stop at 0:20", "Show the player on the room screen", False))
            self.assertGreaterEqual(r["size"], 24, "the part's times in large type")
            self.assertEqual(pv.evaluate("() => document.querySelectorAll('iframe').length"), 0)
            self.assertIn("Play and stop it on the room screen", pv.locator("[data-gvp-stage] [data-gvp-mstatus]").inner_text())
            self.assertEqual(self.players, [], "nothing asked of Google Drive before Play")
            # K in the presenter view: Drive's player on the room screen — nothing more
            pv.keyboard.press("k")
            room.locator(FRAME).wait_for(timeout=10_000)
            self.assertEqual(room.locator(FRAME).get_attribute("src"), self.embed("sample-video") + "?autoplay=1#t=4")
            pv.wait_for_function(f"() => ({row})().note.startsWith(\"Google Drive's player is on the room screen\")", timeout=10_000)
            self.assertTrue(pv.evaluate(row)["off"], "shown already: the button is off")
            self.assertEqual(pv.evaluate("() => document.querySelectorAll('iframe').length"), 0)
            # the next slide, from the presenter view: the room moves on and Drive's player goes
            pv.keyboard.press("ArrowRight")
            self.on(room, "this-month")
            self.assertEqual(room.evaluate("() => document.querySelectorAll('iframe').length"), 0)
            pv.wait_for_function("() => document.querySelector('[data-gvp-pv-media]').hidden", timeout=10_000)
            # and back: the poster and its Play button again, the row says so
            pv.keyboard.press("ArrowLeft")
            self.on(room, "watch-together")
            room.locator(f"{STAGE} [data-gvp-mfacade]").wait_for(timeout=10_000)
            pv.wait_for_function(f"() => ({row})().note === 'Play and stop it on the room screen' && !({row})().off", timeout=10_000)
            # its button does what K does
            pv.locator(".gvp-pv-mload").click()
            room.locator(FRAME).wait_for(timeout=10_000)
            self.assertEqual(self.google, [])
            self.assertEqual(self.errors, [])
        finally:
            ctx.close()

    def test_one_window_alone_in_spanish(self):
        ctx = self.context(lang="es")
        try:
            page = self.open(ctx, "watch-together", lang="es", mode="presenter")
            page.locator("[data-gvp-pv-media]").wait_for(state="visible", timeout=30_000)
            row = page.evaluate("() => [document.querySelector('[data-gvp-pv-mtime]').innerText, document.querySelector('[data-gvp-pv-mnote]').innerText, "
                                "document.querySelector('.gvp-pv-mload').innerText.trim(), document.querySelector('.gvp-pv-mload').title]")
            self.assertEqual(row, ["Empieza en 0:04 · Detenlo en 0:20", "Reprodúcelo y detenlo en la diapositiva",
                                   "Mostrar el reproductor en la diapositiva", "Mostrar el reproductor en la diapositiva (K)"])
            # alone, the slide is the room screen: its poster and Play button (the deck's language: English)
            self.assertEqual(page.locator(f"{STAGE} [data-gvp-mfacade] button").inner_text().strip(), "Play")
            page.locator(".gvp-pv-mload").click()
            page.locator(FRAME).wait_for(timeout=10_000)
            page.wait_for_function("() => document.querySelector('[data-gvp-pv-mnote]').innerText.startsWith('El reproductor de Google Drive está en la diapositiva')",
                                   timeout=10_000)
            self.assertEqual(self.errors, [])
        finally:
            ctx.close()

    # ------------------------------------------------------------------------------------------------ the cut
    def test_the_cut_takes_the_player_away(self):
        """The sample's recording (0:00 to 1:00) has a cut at 1:02: the room screen takes Drive's player away by
        itself 62 seconds after Drive's page has loaded (the test's own page: at once; the browser's clock, run forward
        here), whatever the presenter did — its poster then says the part is over, the presenter view says so too, and
        Play plays it again."""
        ctx = self.context()
        ctx.clock.install()
        try:
            room = self.open(ctx, "listen-together")
            with room.expect_popup() as pop:
                room.keyboard.press("p")
            pv = pop.value
            pv.on("pageerror", lambda e: self.errors.append("presenter: " + str(e).splitlines()[0]))
            pv.locator("[data-gvp-pv-media]").wait_for(state="visible", timeout=30_000)
            note = "() => document.querySelector('[data-gvp-pv-mnote]').innerText"
            pv.wait_for_function(f"() => ({note})() === 'Play and stop it on the room screen'", timeout=10_000)
            self.assertEqual(pv.locator("[data-gvp-pv-mtime]").inner_text(), "From the start · Stop at 1:00 · Gone by itself at about 1:02")
            room.locator(f"{STAGE} [data-gvp-mfacade] button").click()
            room.locator(FRAME).wait_for(timeout=10_000)
            self.drive_page(room, "sample-audio").locator("#where").wait_for(timeout=10_000)
            pv.wait_for_function(f"() => ({note})().startsWith(\"Google Drive's player is on the room screen\")", timeout=10_000)
            ctx.clock.run_for(60_500)
            self.assertEqual(room.evaluate("() => document.querySelectorAll('iframe').length"), 1, "not before its cut")
            ctx.clock.run_for(2_000)
            room.locator(f"{STAGE} [data-gvp-mfacade]").wait_for(timeout=10_000)
            self.assertEqual(room.evaluate("() => document.querySelectorAll('iframe').length"), 0, "taken away at its cut")
            self.assertEqual(room.locator(f"{STAGE} .gvp-s-mfacade-times").inner_text(), "This part is over.")
            self.assertEqual(room.evaluate("() => document.querySelector('[data-gvp-stage] section.gvp-slide').dataset.slide"), "listen-together")
            self.assertTrue(room.evaluate("() => document.activeElement === document.querySelector('[data-gvp]')"), "the keys are the slides' again")
            pv.wait_for_function(f"() => ({note})().startsWith('The room screen took Google Drive\\'s player away')", timeout=10_000)
            self.assertFalse(pv.locator(".gvp-pv-mload").is_disabled(), "it can be shown again")
            # Play again: the part from its start, the poster's words as before
            room.locator(f"{STAGE} [data-gvp-mfacade] button").click()
            room.locator(FRAME).wait_for(timeout=10_000)
            pv.wait_for_function(f"() => ({note})().startsWith(\"Google Drive's player is on the room screen\")", timeout=10_000)
            self.assertEqual(self.google, [])
            self.assertEqual(self.errors, [])
        finally:
            ctx.close()

    def test_the_cut_when_drives_page_never_loads(self):
        """Drive's page never says it has loaded (its answer never comes): the count of the cut starts 15 seconds after
        Play all the same — the player is gone 15 + 62 seconds after Play, not before."""
        ctx = self.context()
        ctx.clock.install()
        self.hold = True
        try:
            page = self.open(ctx, "listen-together")
            page.locator(f"{STAGE} [data-gvp-mfacade] button").click()
            page.locator(FRAME).wait_for(timeout=10_000)
            page.wait_for_timeout(500)
            self.assertEqual(len(self.held), 1, "Drive's player asked for, never answered")
            ctx.clock.run_for(15_000 + 61_000)
            self.assertEqual(page.evaluate("() => document.querySelectorAll('iframe').length"), 1, "not before its cut")
            ctx.clock.run_for(2_000)
            page.locator(f"{STAGE} [data-gvp-mfacade]").wait_for(timeout=10_000)
            self.assertEqual(page.evaluate("() => document.querySelectorAll('iframe').length"), 0)
            self.assertEqual(page.locator(f"{STAGE} .gvp-s-mfacade-times").inner_text(), "This part is over.")
            self.assertEqual(self.errors, [])
        finally:
            self.release()
            ctx.close()

    # ------------------------------------------------------------------------------------------------ no connection
    def test_the_fallback_without_a_connection(self):
        """The room's window with no connection moves on to the video slide: its fallback at once, nothing asked of
        Google, and the presenter view says it can't play; with the connection back, the poster and Play again."""
        ctx = self.context()
        try:
            before = next(i for i, n in self.n.items() if n == self.n["watch-together"] - 1)
            room = self.open(ctx, before)
            with room.expect_popup() as pop:
                room.keyboard.press("p")
            pv = pop.value
            pv.on("pageerror", lambda e: self.errors.append("presenter: " + str(e).splitlines()[0]))
            pv.locator(f'{STAGE} section.gvp-slide[data-slide="{before}"]').wait_for(timeout=30_000)
            ctx.set_offline(True)
            room.keyboard.press("ArrowRight")
            box = room.locator(f'{STAGE} section.gvp-slide[data-slide="watch-together"] .gvp-s-mfail')
            box.wait_for(timeout=10_000)
            self.assertIn("This video plays from the committee's Google Drive and needs internet.", box.inner_text())
            data = self.slide["watch-together"]["data"]
            links = box.evaluate("(b) => [...b.querySelectorAll('a')].map((a) => [a.textContent, a.href])")
            self.assertEqual(links, [["Open it in Google Drive", data["view"]], ["Watch it on YouTube", data["youtubeUrl"]]])
            self.assertTrue(box.locator(".gvp-s-qr img").get_attribute("alt").startswith("QR code"))
            note = "() => (document.querySelector('[data-gvp-pv-mnote]') || {}).textContent || ''"
            pv.wait_for_function(f"() => ({note})().startsWith(\"It can't play here\")", timeout=10_000)
            self.assertIn("It can't play here", pv.locator("[data-gvp-stage] [data-gvp-mstatus]").inner_text())
            self.assertEqual((self.players, self.google), ([], []))
            ctx.set_offline(False)
            room.locator(f"{STAGE} [data-gvp-mfacade]").wait_for(timeout=10_000)
            pv.wait_for_function(f"() => ({note})() === 'Play and stop it on the room screen'", timeout=10_000)
            self.assertEqual(self.errors, [])
        finally:
            ctx.close()

    # ------------------------------------------------------------------------------------------------ a recording
    def test_an_audio_slide(self):
        ctx = self.context()
        try:
            page = self.open(ctx, "listen-together")
            a = page.evaluate(f"""() => {{ const c = document.querySelector('{STAGE} .gvp-s-mcover'), f = document.querySelector('{STAGE} .gvp-s-maslot [data-gvp-mfacade]');
              return {{ cover: c && c.complete && c.naturalWidth, play: f && f.querySelector('button').innerText.trim(),
                       text: document.querySelector('{STAGE} .gvp-s-media').innerText }}; }}""")
            self.assertGreater(a["cover"] or 0, 0, "its issue's cover, loaded")
            self.assertEqual(a["play"], "Play")
            self.assertIn("La Viña, January–February 2020", a["text"])
            self.assertIn("From 0:00 to 1:00", a["text"])
            self.assertIn("Audio © AA Grapevine, Inc.", a["text"])
            self.assertEqual(self.players, [])
            page.locator(f"{STAGE} [data-gvp-mfacade] button").click()
            page.locator(f"{STAGE} .gvp-s-maslot iframe").wait_for(timeout=10_000)
            r = page.evaluate(f"""() => {{ const f = document.querySelector('{STAGE} .gvp-s-maslot iframe'), s = f.parentNode.getBoundingClientRect(),
                                            b = f.getBoundingClientRect();
              return [f.getAttribute('src'), Math.abs(s.width - b.width) < 2 && Math.abs(s.height - b.height) < 2 && b.height > 100]; }}""")
            self.assertEqual(r, [self.embed("sample-audio") + "?autoplay=1", True], "Drive's audio player fills its strip; no #t")
            self.assertTrue(any(AUDIO_ID in u for u in self.players))
            self.assertEqual(self.errors, [])
        finally:
            ctx.close()

    # ------------------------------------------------------------------------------------------------ the look
    def media_slides_of_the_decks(self) -> tuple[list[tuple[str, str, int]], dict]:
        """(deck, slide, its number) of every video or audio slide of the built decks — those they show by default
        and those that start switched off, switched on — and the presenter's stored version that switches them on
        ({ v, shared, decks: { <deck>: { shown: [...] } } }: the numbers are the slides' with them on)."""
        out, decks = [], {}
        for f in sorted((S["site"] / "orientation" / "presentations").glob("*.json")):
            d = json.loads(f.read_text(encoding="utf-8"))
            slides = d.get("slides") or []
            on = [s["id"] for s in slides if s.get("layout") in ("video", "audio") and s.get("data") and not s.get("n_default")
                  and s.get("starts_off") and not s.get("facilitator") and not s.get("show_from") and not s.get("show_until")]
            if on:
                decks[d["id"]] = {"shown": on}
            n = 0
            for s in slides:
                if not (s.get("n_default") or s["id"] in on):
                    continue
                n += 1
                if s.get("layout") in ("video", "audio") and s.get("data"):
                    out.append((d["id"], s["id"], n))
        return out, {"v": 1, "shared": {"fill": {}}, "decks": decks}

    def shot(self, page, name: str) -> None:
        if SHOTS:
            Path(SHOTS).mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(Path(SHOTS) / f"{name}.png"))

    def test_the_poster_and_play_fit_the_slide(self):
        slides, state = self.media_slides_of_the_decks()
        if not slides:
            self.skipTest("no video or audio slide in this build's decks")
        # (the slides that start switched off, switched on: the presenter's stored version, before each page)
        seed = "(s => { try { localStorage.setItem(%s, s); } catch (e) {} })(%s);" % (json.dumps(STATE_KEY), json.dumps(json.dumps(state)))
        off = sum(len(d["shown"]) for d in state["decks"].values())
        self.assertGreaterEqual(off, 5, "the media slides that start switched off (booth-visit ×2, the workshop's and the "
                                        "history decks' La Viña videos, historia's recording)")
        for theme in ("light", "dark"):
            ctx = self.context(theme=theme, width=1280, height=720, deck=False)
            ctx.add_init_script(seed)
            try:
                for deck, sid, n in slides:
                    with self.subTest(theme=theme, deck=deck, slide=sid):
                        page = self.open(ctx, sid, deck=deck, n=n)
                        page.wait_for_timeout(250)
                        r = page.evaluate(f"""() => {{ const sl = document.querySelector('{STAGE} section.gvp-slide'), fit = sl.querySelector('.gvp-s-fit') || sl,
                                                        b = sl.querySelector('[data-gvp-mfacade] button').getBoundingClientRect(), s = sl.getBoundingClientRect();
                          return {{ scroll: sl.classList.contains('is-scroll'), over: fit.scrollHeight - fit.clientHeight,
                                   inside: b.top >= s.top && b.bottom <= s.bottom && b.left >= s.left && b.right <= s.right && b.height >= 40,
                                   wide: document.documentElement.scrollWidth - document.documentElement.clientWidth }}; }}""")
                        self.assertFalse(r["scroll"], "the slide fits at 1280×720")
                        self.assertLessEqual(r["over"], 2)
                        self.assertTrue(r["inside"], "the Play button on the slide, a good size")
                        self.assertLessEqual(r["wide"], 0)
                        self.shot(page, f"1280x720-{theme}-{deck}-{sid}")
                        page.close()
            finally:
                ctx.close()
        # a phone held upright: the slides reflow; the Play button stays a good size, its words readable
        for theme in ("light", "dark"):
            ctx = self.context(theme=theme, width=390, height=844, deck=False)
            ctx.add_init_script(seed)
            try:
                for deck, sid, n in slides[:3] + [s for s in slides if s[1] == "listen-carrito-chocon"]:
                    with self.subTest(phone=theme, deck=deck, slide=sid):
                        page = self.open(ctx, sid, deck=deck, n=n)
                        page.wait_for_timeout(250)
                        r = page.evaluate(f"""() => {{ const px = (n) => parseFloat(getComputedStyle(n).fontSize), sl = document.querySelector('{STAGE} section.gvp-slide');
                          const b = sl.querySelector('[data-gvp-mfacade] button'), t = sl.querySelector('.gvp-s-mfacade-times'), foot = sl.querySelector('.gvp-s-foot');
                          return {{ h: b.getBoundingClientRect().height, w: b.getBoundingClientRect().width, btn: px(b), times: px(t), foot: foot ? px(foot) : 0,
                                   wide: document.documentElement.scrollWidth - document.documentElement.clientWidth }}; }}""")
                        self.assertGreaterEqual(r["h"], 44, r)
                        self.assertGreaterEqual(r["btn"], r["foot"], r)
                        self.assertGreaterEqual(r["times"], min(13, r["foot"]), r)
                        self.assertLessEqual(r["wide"], 0, "no sideways scroll")
                        self.shot(page, f"390x844-{theme}-{deck}-{sid}")
                        page.close()
            finally:
                ctx.close()
        self.assertEqual((self.players, self.google), ([], []), "nothing asked of Google Drive without Play")
        self.assertEqual(self.errors, [])

    # ------------------------------------------------------------------------------------------------ covers
    def test_the_newest_covers_and_this_months_issues(self):
        ctx = self.context()
        try:
            page = self.open(ctx, "newest-issues")
            want = self.slide["newest-issues"]["covers"]
            if not want:
                self.skipTest("no cover in the day's data")
            page.wait_for_function("(n) => [...document.querySelectorAll('[data-gvp-stage] .gvp-s-cover img')].filter((i) => i.complete && i.naturalWidth > 0).length === n",
                                   arg=len(want), timeout=15_000)
            got = page.evaluate("() => [...document.querySelectorAll('[data-gvp-stage] .gvp-s-cover')].map((f) => [f.querySelector('img').alt, f.querySelector('figcaption').innerText])")
            self.assertEqual([g[0] for g in got], [c["alt"] for c in want])
            for (alt, caption), c in zip(got, want):
                self.assertRegex(alt, r"^Cover of the .+ issue of (Grapevine|La Viña)$")
                self.assertIn(c["label"], caption)
                self.assertIn("Cover © AA Grapevine, Inc.", caption)
            page.keyboard.press("ArrowLeft")
            self.on(page, "this-month")
            issues = self.slide["this-month"]["data"]
            own = [x["cover"]["alt"] for x in (issues["gv"], issues["lv"]) if x and x.get("cover")]
            page.wait_for_timeout(500)
            alts = page.evaluate("() => [...document.querySelectorAll('[data-gvp-stage] .gvp-live-cover img')].map((i) => i.alt)")
            self.assertEqual(alts, own, "each issue's own cover beside it")
            self.assertEqual(self.errors, [])
        finally:
            ctx.close()

    def test_a_phone_held_upright(self):
        """390 px wide (the slides reflow): the covers' words and a video's lines are no smaller than the slide's
        footer, and the covers come right after the list (no empty gap between them)."""
        ctx = self.context(width=390, height=844)
        try:
            page = self.open(ctx, "newest-issues")
            if not self.slide["newest-issues"]["covers"]:
                self.skipTest("no cover in the day's data")
            page.wait_for_function("() => document.querySelector('[data-gvp-stage].is-reflow .gvp-s-cover img')", timeout=15_000)
            r = page.evaluate("""() => {
              const px = (sel) => [...document.querySelectorAll('[data-gvp-stage] ' + sel)].map((n) => parseFloat(getComputedStyle(n).fontSize));
              const body = document.querySelector('[data-gvp-stage] .gvp-s-coverrow > .gvp-s-body');
              const covers = document.querySelector('[data-gvp-stage] .gvp-s-covers');
              const last = body.lastElementChild || body;
              return { credit: px('.gvp-cover-credit'), label: px('.gvp-cover-label'), foot: px('.gvp-s-foot'),
                       gap: covers.getBoundingClientRect().top - last.getBoundingClientRect().bottom }; }""")
            self.assertTrue(r["credit"] and min(r["credit"]) >= 12.5, r)
            self.assertTrue(r["label"] and min(r["label"]) >= 14, r)
            self.assertLess(r["gap"], 60, "the covers right after the list")
            page.close()
            page = self.open(ctx, "watch-together")
            credit = page.evaluate("() => parseFloat(getComputedStyle(document.querySelector('[data-gvp-stage] .gvp-s-mcredit')).fontSize)")
            self.assertGreaterEqual(credit, 13)
            self.assertEqual(self.errors, [])
        finally:
            ctx.close()

    # ------------------------------------------------------------------------------------------------ paper, thumbnails
    def test_the_browsers_own_print_has_its_pictures(self):
        """The covers and posters a printed copy shows are fetched as the deck opens (on its first slide, none of them
        on the stage): the browser's own Print (Ctrl+P: beforeprint) builds its pages at once, and every picture on
        them is already there."""
        ctx = self.context()
        try:
            first = min(self.n, key=self.n.get)
            page = self.open(ctx, first)
            want = set()
            for s in self.deck["slides"]:
                for c in s.get("covers") or []:
                    want.add(c["src"])
                d = s.get("data") or {}
                if s["layout"] in ("video", "audio") and d.get("poster"):
                    want.add(d["poster"])
            self.assertGreaterEqual(len(want), 2, "the video's and the recording's posters at least")
            page.wait_for_function("""(want) => want.every((w) => performance.getEntriesByType('resource').some((e) => e.name.endsWith(w)))""",
                                   arg=sorted(want), timeout=15_000)
            late = page.evaluate("""() => { window.dispatchEvent(new Event('beforeprint'));
              const r = document.getElementById('gvp-print');
              return r ? [...r.querySelectorAll('img')].filter((i) => !i.src.startsWith('data:') && !i.complete).map((i) => i.src) : null; }""")
            self.assertEqual(late, [], "every picture of the print already there")
            plays = page.evaluate("() => document.querySelectorAll('#gvp-print .gvp-s-mplay, #gvp-print [data-gvp-mfacade]').length")
            self.assertEqual(plays, 0, "no play mark, no Play button on paper")
            page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
            self.assertEqual((self.players, self.google), ([], []))
            self.assertEqual(self.errors, [])
        finally:
            ctx.close()

    def test_paper_and_thumbnails_show_the_poster(self):
        ctx = self.context()
        try:
            page = self.open(ctx, "watch-together")
            page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
            page.locator("#gvp-print").wait_for(state="attached", timeout=10_000)
            p = page.evaluate("""() => { const r = document.getElementById('gvp-print');
              const cards = [...r.querySelectorAll('.gvp-s-mcard')];
              return { players: r.querySelectorAll('iframe, video, audio, [data-gvp-mfacade]').length, cards: cards.length,
                       posters: cards.map((c) => (c.querySelector('.gvp-s-mposter img') || {}).getAttribute ? c.querySelector('.gvp-s-mposter img').getAttribute('src') : ''),
                       qrs: cards.map((c) => !!c.querySelector('.gvp-s-qr img')),
                       links: cards.map((c) => [...c.querySelectorAll('a')].map((a) => a.href)) }; }""")
            self.assertEqual((p["players"], p["cards"]), (0, 2), "a poster card for the video and the recording, never a player")
            self.assertTrue(p["posters"][0].endswith("/assets/img/media/gv-twelfth-step-tools.webp"))
            self.assertTrue(p["posters"][1].endswith("/assets/img/media/lv-2020-01-cover.webp"))
            self.assertEqual(p["qrs"], [True, True], "on paper: a QR code of its Drive page")
            self.assertEqual(p["links"][0][0], self.slide["watch-together"]["data"]["view"])
            page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
            page.keyboard.press("o")
            page.locator("[data-gvp-ov-grid] .gvp-thumb").first.wait_for(timeout=10_000)
            o = page.evaluate("() => [document.querySelectorAll('[data-gvp-ov-grid] iframe, [data-gvp-ov-grid] [data-gvp-mfacade]').length, document.querySelectorAll('[data-gvp-ov-grid] .gvp-s-mcard').length]")
            self.assertEqual(o, [0, 2])
            page.wait_for_timeout(300)
            self.assertEqual((self.players, self.google), ([], []), "nothing asked of Google Drive for paper or thumbnails")
            self.assertEqual(self.errors, [])
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
