"""Round 39 · the committee's own videos on About (#videos) and the GVR / RLV corner (/gvr/ #ideas), in GOOGLE DRIVE'S
OWN PLAYER (since 2026-11-29: Drive refuses to stream a file into a <video> on another site), in a real browser
(tests/browser/__init__.py says how to run these; the site server, the browser and the helpers are
test_site_in_browser.py's). Nothing reaches the internet: the browser resolves no other host (site_browser.NO_OUTSIDE),
and here Drive's player (drive.google.com/file/d/<id>/preview) is a small local page the test answers with — its id,
the address's query, and a Play button of its own; every other request to another site is noted and refused.

  * NothingUntilPlay — /about/, /es/about/, /gvr/, /es/gvr/: each video is a facade — the site's poster, the title, a
                       real Play button named "Play 5:16 — the video “…”" in the page language, the page language's
                       magazine first, a 16:9 box —; loading the page asks nothing of Drive (nor of YouTube): no
                       iframe, no <video>, only the posters, from the site.
  * Play             — a click (and Enter, and Space) puts Drive's player in the same box: an <iframe> with the
                       file's /preview?autoplay=1 address, allow="autoplay; fullscreen", allowfullscreen,
                       loading="eager", tabindex="-1" and a title; the focus moves to the site's own "Stop the video"
                       under the box — never into Drive's frame, which keeps the keyboard (round 50, a11y-1): Tab never
                       goes in, Stop and Escape take the player out and Play has the focus again; the poster stays under
                       it; the line "If
                       the player doesn't load, open it in Google Drive." stays under the box. Play on the other video
                       takes the first player out again (one at a time: the page cannot pause Drive's), its Play back.
                       Drive's video player never lays itself out smaller than 320 × 300 px (measured against the
                       real Drive): a playing corner tile takes the whole list, a playing box is 16:9 or 300 px tall,
                       and Drive's frame is laid out at least 320 × 300 (drawn smaller in a narrower box — read.css).
                       No script error, and never a request to drive.usercontent.google.com.
  * Print            — after Play: on paper the poster and the line with the Drive page's address, never the player
                       nor the button.
  * DataSaver        — with Data saver on, a line under each player says how much data the file can use; off, it is
                       not there; either way nothing is asked of Drive before Play.
  * Phones           — /about/ and /gvr/ (English and Spanish) at 390px, 320px with 150 % text, and 375px with 130 %
                       and relaxed spacing, light and dark: no sideways scroll, each player as wide as its card, its
                       Play pill inside its box; once played (390px and 320px), Drive's frame drawn exactly over the
                       box yet laid out at least 320 × 300 px (a narrower box draws it smaller), and a tap inside it
                       reaches Drive's own buttons through that scaling. TouchScreen: on a touch screen (a phone's
                       touch and its 2 device pixels a px, 390 and 320 px) the card is marked .is-touch and Drive's
                       frame is laid out at least 430 × 430 px (Drive's touch layout: its ⏸ pill under its row of
                       buttons) — Drive's page itself gets all of it —, the box square, the frame drawn smaller in
                       it, and a tap reaches Drive's buttons through that scaling. (Its browser's own screen is at 2
                       device pixels a px, as a phone's is: since Chrome 159, DevTools' emulation of a 2× screen on
                       a 1× one halves a cross-site frame's page and its taps go nowhere — no real screen does that.)
  * NoScript         — without JavaScript the links are simply there: the full cards' "Watch on YouTube" and "Open in
                       Google Drive", the corner's small pair (there with JavaScript too: NothingUntilPlay), the line
                       under each poster; no Play button (it needs JavaScript).
  * KeyboardRing     — Tab onto a Play button (About, the corner): a ring shows around what holds it — About's card,
                       the corner's player tile — on the page (the card clips one drawn on the button: read.css), at
                       3 : 1 at least, in light, dark and high contrast (4px there), measured on the pixels as
                       tests/browser/test_r33_pages.py measures the site's other rings.
  * Motion           — the Play pill changes colour only, never moves; with reduced motion not even a transition.
  * BoothPlayer      — the booth display (?booth=start, a show of the test's own: one of the committee's videos and a
                       note): the video's slide shows its picture and Play, nothing asked of Drive, and without Play
                       it keeps its own time (about 15 s) and the show moves on; Play puts Drive's player there
                       (…/preview?autoplay=1, allow="autoplay; fullscreen") and the slide is held past its own time
                       for the file's length, again after a tap inside the player (the booth hears its window lose the
                       focus to the frame); the slide's caption stays below Drive's player, so a tap on Drive's own
                       bottom-left ⏸ reaches it (the fake page has a button there); Skip ends it and takes the player
                       out; on a small touch screen (1024 × 560) the frame is laid out 430 px tall and drawn to fit
                       its box. Playwright's clock moves the minutes.
"""
from __future__ import annotations

import io
import json
import re
import unittest

from browser.test_site_in_browser import (S, SIDEWAYS, new_context, open_page, ring_contrast,  # noqa: F401
                                          setUpModule, tearDownModule)
from scripts.ops.site_browser import launch

PREVIEW = re.compile(r"^https://drive\.google\.com/file/d/([\w-]+)/preview(\?[^#]*)?$")
STREAM = re.compile(r"^https://drive\.usercontent\.google\.com/")
OUTSIDE = re.compile(r"^https?://(?!127\.0\.0\.1[:/])")
GV_ID, LV_ID = "1Q-44DGXePyyKnfrmivYMWDA87VgvBY-g", "12fuPZ66YHsrRelLpDYyf_paYDMp8HJIe"

# Drive's player, as the browser gets it here: its own page with the file's id and the address's query (what the
# test reads back from inside the frame), and a Play of its own
FAKE_DRIVE = """<!doctype html><meta charset="utf-8"><title>Fake Drive player</title>
<body style="margin:0;background:#111;color:#fff;font:16px sans-serif">
<p id="fake">Fake Drive player <span id="id">{id}</span> <span id="q">{q}</span></p><button type="button" id="play">Play</button>
<button type="button" id="corner" style="position:fixed;left:8px;bottom:8px;width:40px;height:40px" aria-label="Pause">II</button>
<p id="taps"></p><script>for (const b of document.querySelectorAll('button')) b.addEventListener('click', () => {{
  document.getElementById('taps').textContent = (document.getElementById('taps').textContent + ' ' + b.id).trim(); }});</script>"""

PLAYERS = """(root) => [...document.querySelectorAll((root || 'main') + ' [data-gv-media]')].map((w) => {
  const card = w.closest('article'), box = w.querySelector('[data-gv-media-box]'), b = w.querySelector('[data-gv-media-play]');
  const f = w.querySelector('iframe'), r = box.getBoundingClientRect(), c = card.getBoundingClientRect();
  const pill = b && b.querySelector('.drive-pill'), p = pill && pill.getBoundingClientRect(), img = w.querySelector('img.drive-poster');
  const help = w.querySelector('.drive-help');
  return { embed: b && b.getAttribute('data-gv-embed'), label: b && b.getAttribute('aria-label'), buttonShown: !!b && b.getBoundingClientRect().height > 0,
           buttonVisible: !!b && getComputedStyle(b).visibility === 'visible',
           title: (w.querySelector('.drive-title') || {}).textContent, poster: img && img.getAttribute('src'),
           posterLoaded: !!img && img.complete && img.naturalWidth > 0,
           frame: f ? { src: f.getAttribute('src'), allow: f.getAttribute('allow'), fs: f.hasAttribute('allowfullscreen'),
                        loading: f.getAttribute('loading'), title: f.getAttribute('title'), focused: document.activeElement === f,
                        tabindex: f.getAttribute('tabindex'),
                        width: f.getBoundingClientRect().width, height: f.getBoundingClientRect().height,
                        left: f.getBoundingClientRect().left - r.left, top: f.getBoundingClientRect().top - r.top,
                        layoutWidth: f.offsetWidth, layoutHeight: f.offsetHeight } : null,
           on: w.classList.contains('is-on'), width: r.width, height: r.height, cardWidth: c.width,
           stopFocused: !!document.activeElement && w.contains(document.activeElement) && document.activeElement.hasAttribute('data-gv-media-stop'),
           stopShown: !!w.querySelector('[data-gv-media-stop]') && w.querySelector('[data-gv-media-stop]').getBoundingClientRect().height > 0,
           pill: p ? { left: p.left - r.left, right: r.right - p.right, top: p.top - r.top, bottom: r.bottom - p.bottom } : null,
           help: help ? { text: help.textContent.replace(/\\s+/g, ' ').trim(), href: help.querySelector('a').href,
                          shown: help.getBoundingClientRect().height > 0 } : null };
})"""


def about(lang: str) -> str:
    return ("es/" if lang == "es" else "") + "about/"


def gvr(lang: str) -> str:
    return ("es/" if lang == "es" else "") + "gvr/"


def embed(fid: str) -> str:
    return f"https://drive.google.com/file/d/{fid}/preview?autoplay=1"


def watch(ctx) -> list[str]:
    """Every request to another site, noted: Drive's player answered with the fake page, everything else refused."""
    asked: list[str] = []

    def other(route):
        u = route.request.url
        asked.append(u)
        m = PREVIEW.match(u)
        if m:
            route.fulfill(status=200, headers={"content-type": "text/html; charset=utf-8"},
                          body=FAKE_DRIVE.format(id=m.group(1), q=(m.group(2) or "").lstrip("?")))
        else:
            route.abort()
    ctx.route(OUTSIDE, other)
    return asked


def drive_frame_text(page, i: int = 0) -> str:
    return page.frame_locator("main [data-gv-media] iframe").nth(i).locator("#fake").inner_text(timeout=10_000)


class NothingUntilPlay(unittest.TestCase):
    def test_the_facades_and_nothing_asked_of_drive(self):
        for path, first in (("about/", GV_ID), ("es/about/", LV_ID), ("gvr/", GV_ID), ("es/gvr/", LV_ID)):
            es = path.startswith("es/")
            with self.subTest(page=path):
                ctx = new_context(1280, 900, lang="es" if es else "en")
                asked = watch(ctx)
                errors: list[str] = []
                try:
                    page = open_page(ctx, path, errors)
                    page.evaluate("() => document.querySelectorAll('main img.drive-poster').forEach((i) => i.scrollIntoView())")
                    page.wait_for_timeout(500)
                    ps = page.evaluate(PLAYERS)
                    self.assertEqual(len(ps), 2)
                    self.assertEqual(ps[0]["embed"], embed(first), "the page language's magazine first")
                    for p in ps:
                        self.assertIsNone(p["frame"], "no player until Play")
                        self.assertFalse(p["on"])
                        self.assertTrue(p["buttonShown"] and p["buttonVisible"])
                        # (its name starts with the words on it: voice control, WCAG 2.5.3 — round 50)
                        self.assertRegex(p["label"], r"^Reproducir \d+:\d\d — el video «.+»$" if es else r"^Play \d+:\d\d — the video “.+”$")
                        # the site's own picture, under its base path (/aagrapevine/ on GitHub Pages), loaded
                        self.assertRegex(p["poster"], r"^(?:/[\w-]+)?/assets/img/media/[a-z0-9-]+\.webp$")
                        self.assertTrue(p["posterLoaded"])
                        self.assertAlmostEqual(p["width"] / p["height"], 16 / 9, delta=0.02)
                    self.assertEqual(page.locator("main video, main iframe").count(), 0)
                    self.assertEqual([u for u in asked if "google" in u or "youtube" in u or "ytimg" in u], [], "nothing asked of Drive before Play")
                    self.assertEqual(page.locator("lite-youtube").count(), 0)
                    if "gvr" in path:
                        # the corner's two small links, with JavaScript too: the Drive page and the YouTube copy
                        links = page.evaluate("""() => [...document.querySelectorAll('#ideas article a')]
                          .filter((a) => a.getBoundingClientRect().height > 0).map((a) => a.innerText.replace(/\\s+/g, ' ').trim())""")
                        self.assertEqual(sum(1 for t in links if t.startswith("Ver en YouTube" if es else "Watch on YouTube")), 2, links)
                        self.assertEqual(sum(1 for t in links if t.startswith("Abrir en Google Drive" if es else "Open in Google Drive")), 2, links)
                finally:
                    ctx.close()
                self.assertEqual(errors, [])


class Play(unittest.TestCase):
    def test_play_puts_drives_player_in_the_box(self):
        for lang, frame_title, line in (("en", "AA’s Twelfth Step Tools: Grapevine and La Viña — Google Drive’s player",
                                         "If the player doesn't load, open it in Google Drive (opens a new tab)."),
                                        ("es", "La Viña: su historia y el impacto en la comunidad hispana de AA — reproductor de Google Drive",
                                         "Si el reproductor no carga, ábrelo en Google Drive (abre una pestaña nueva).")):
            for path in (about(lang), gvr(lang)):
                with self.subTest(page=path):
                    ctx = new_context(1280, 900, lang=lang)
                    asked = watch(ctx)
                    errors: list[str] = []
                    try:
                        page = open_page(ctx, path, errors)
                        first = GV_ID if lang == "en" else LV_ID
                        page.locator("main [data-gv-media-play]").first.click()
                        page.wait_for_function("() => !!document.querySelector('main [data-gv-media] iframe')", timeout=10_000)
                        self.assertEqual(drive_frame_text(page), f"Fake Drive player {first} autoplay=1")
                        # (the facade goes two frames after Play: a transition of 0.01 ms, with reduced motion)
                        page.wait_for_function("() => getComputedStyle(document.querySelector('main [data-gv-media-play]')).visibility"
                                               " === 'hidden'", timeout=10_000)
                        p = page.evaluate(PLAYERS)[0]
                        self.assertEqual(p["frame"]["src"], embed(first))
                        self.assertEqual((p["frame"]["allow"], p["frame"]["fs"], p["frame"]["loading"], p["frame"]["title"]),
                                         ("autoplay; fullscreen", True, "eager", frame_title))
                        # the focus goes to the site's own Stop, never into Drive's frame (it keeps the keyboard: round 50)
                        self.assertFalse(p["frame"]["focused"])
                        self.assertEqual(p["frame"]["tabindex"], "-1", "out of the Tab order")
                        self.assertTrue(p["stopShown"] and p["stopFocused"], "the focus on Stop")
                        self.assertTrue(p["on"])
                        self.assertFalse(p["buttonVisible"], "the facade gives way to the player")
                        self.assertAlmostEqual(p["frame"]["width"], p["width"], delta=0.5)
                        self.assertAlmostEqual(p["frame"]["height"], p["height"], delta=0.5)
                        # Drive's video player never lays itself out smaller than 320 × 300 px (read.css): the corner's
                        # tile takes the whole list once it plays, and the box is 16:9 or 300 px tall
                        self.assertGreaterEqual(p["width"], 320, "the corner's tile: the whole list")
                        self.assertGreaterEqual(p["height"] + 0.5, max(p["width"] * 9 / 16, 300))
                        self.assertEqual((p["frame"]["layoutWidth"], p["frame"]["layoutHeight"]), (round(p["width"]), round(p["height"])))
                        self.assertEqual((p["help"]["text"], p["help"]["href"], p["help"]["shown"]),
                                         (line, f"https://drive.google.com/file/d/{first}/view", True))
                        self.assertEqual(len(ctx.pages), 1, "played in place, not in a new tab")
                        # the other video: the first player goes (one at a time), its Play comes back
                        page.locator("main [data-gv-media-play]").nth(1).click()
                        # (and shown again: a transition of 0.01 ms — reduced motion — still holds the button's old
                        # visibility in the pass the player leaves in; the focus comes to the new player a moment later)
                        page.wait_for_function("() => { const w = document.querySelectorAll('main [data-gv-media]'), f = w[1].querySelector('iframe'); "
                                               "return !w[0].querySelector('iframe') && !!f && w[1].contains(document.activeElement) && "
                                               "document.activeElement.hasAttribute('data-gv-media-stop') && "
                                               "getComputedStyle(w[0].querySelector('[data-gv-media-play]')).visibility === 'visible'; }", timeout=10_000)
                        ps = page.evaluate(PLAYERS)
                        self.assertEqual((ps[0]["on"], ps[0]["buttonVisible"], ps[0]["stopShown"], ps[1]["on"], ps[1]["stopFocused"]),
                                         (False, True, False, True, True))
                        self.assertTrue(any(PREVIEW.match(u) for u in asked))
                        self.assertFalse([u for u in asked if STREAM.match(u)], "never Drive's download address")
                        # (a filter such as AdGuard on the test's computer asks its own local address: not the page's)
                        self.assertFalse([u for u in asked if not PREVIEW.match(u) and "local.adguard.org" not in u], asked)
                    finally:
                        ctx.close()
                    self.assertEqual(errors, [])

    def test_the_keyboard(self):
        """Enter and Space play; the focus goes to the site's own Stop, and Tab ×15 / Shift+Tab ×15 never go into Drive's
        frame — Drive's page keeps the keyboard once it has it (WCAG 2.1.2: until round 50 this test checked that Tab
        went in, the trap itself); Escape takes the player out and Play has the focus again."""
        for key in ("Enter", " "):
            with self.subTest(key=key):
                ctx = new_context(1280, 900)
                watch(ctx)
                try:
                    page = open_page(ctx, "about/")
                    page.locator("main [data-gv-media-play]").first.focus()
                    page.keyboard.press(key)
                    page.wait_for_function("() => !!document.querySelector('main [data-gv-media] iframe')", timeout=10_000)
                    p = page.evaluate(PLAYERS)[0]
                    self.assertFalse(p["frame"]["focused"])
                    self.assertTrue(p["stopFocused"])
                    self.assertEqual(drive_frame_text(page), f"Fake Drive player {GV_ID} autoplay=1")
                    seen = []
                    for k in ["Tab"] * 15 + ["Shift+Tab"] * 15:
                        page.keyboard.press(k)
                        seen.append(page.evaluate("() => { const a = document.activeElement; return a ? a.tagName + (a.hasAttribute('data-gv-media-stop') ? ':stop' : '') : ''; }"))
                    self.assertNotIn("IFRAME", seen, "Tab never goes into Drive's frame")
                    self.assertIn("BUTTON:stop", seen, "Shift+Tab comes back to Stop")
                    page.locator("main [data-gv-media-stop]").first.focus()
                    page.keyboard.press("Escape")
                    page.wait_for_function("() => !document.querySelector('main [data-gv-media] iframe') && "
                                           "!!document.activeElement && document.activeElement.hasAttribute('data-gv-media-play')", timeout=5_000)
                    self.assertFalse(page.evaluate(PLAYERS)[0]["stopShown"])
                finally:
                    ctx.close()


    def test_stop_in_view_after_a_keyboard_play(self):
        """(round 50's acceptance) Firefox's own Tab scrolling left the tall Play box with only its top on screen; Play
        then focused the Stop line under it without scrolling (preventScroll), below the screen's foot. Play brings Stop
        into view now: here the box is put that way by hand (Chrome scrolls a Tab target whole into view)."""
        for path, size in (("about/", (1366, 800)), ("about/", (390, 844)), ("gvr/", (390, 844))):
            with self.subTest(page=path, size=size):
                ctx = new_context(*size)
                watch(ctx)
                try:
                    page = open_page(ctx, path)
                    page.evaluate("""() => {
                      const b = document.querySelector('main [data-gv-media-play]');
                      const top = b.getBoundingClientRect().top + window.scrollY;
                      document.documentElement.style.scrollBehavior = 'auto';
                      window.scrollTo(0, Math.max(0, top - window.innerHeight + 40));
                      b.focus({ preventScroll: true });
                    }""")
                    page.keyboard.press("Enter")
                    page.wait_for_function("() => !!document.querySelector('main [data-gv-media] iframe')", timeout=10_000)
                    page.wait_for_timeout(1200)
                    r = page.evaluate("""() => { const a = document.activeElement, r = a.getBoundingClientRect();
                      return { stop: a.hasAttribute('data-gv-media-stop'), top: r.top, bottom: r.bottom, h: innerHeight }; }""")
                    self.assertTrue(r["stop"], "the focus on Stop")
                    self.assertGreaterEqual(r["top"], 0, r)
                    self.assertLess(r["bottom"], r["h"] + 1, r)      # (the browser scrolls by whole pixels, the box may stand between two)
                finally:
                    ctx.close()


class Print(unittest.TestCase):
    def test_paper_shows_the_poster_and_the_drive_address(self):
        ctx = new_context(1280, 900)
        watch(ctx)
        try:
            page = open_page(ctx, "about/")
            page.locator("main [data-gv-media-play]").first.click()
            page.wait_for_function("() => !!document.querySelector('main [data-gv-media] iframe')", timeout=10_000)
            page.emulate_media(media="print")
            # (reduced motion: the site's 0.01 ms transitions, visibility among them — a fresh browser can hold them at
            # their start for half a second)
            page.wait_for_function("() => !document.getAnimations().some((a) => a.transitionProperty)", timeout=10_000)
            r = page.evaluate("""() => { const w = document.querySelector('main [data-gv-media]');
              const vis = (e) => !!e && getComputedStyle(e).display !== 'none' && getComputedStyle(e).visibility !== 'hidden' && e.getBoundingClientRect().height > 0;
              const img = w.querySelector('img.drive-poster');
              return { frame: vis(w.querySelector('iframe')), poster: vis(img), button: vis(w.querySelector('button')),
                       why: [getComputedStyle(img).display, getComputedStyle(img).visibility, img.getBoundingClientRect().height],
                       after: getComputedStyle(w.querySelector('.drive-help a'), '::after').content }; }""")
            self.assertEqual((r["frame"], r["poster"], r["button"]), (False, True, False), r)
            self.assertEqual(r["after"], f'" (https://drive.google.com/file/d/{GV_ID}/view)"')
        finally:
            ctx.close()


class DataSaver(unittest.TestCase):
    def test_the_files_size_with_data_saver_on(self):
        for lang, prefs, words in (("en", {"saver": "on"}, ["It plays in Google Drive’s player: up to about 109 MB of data at its best quality.",
                                                            "It plays in Google Drive’s player: up to about 32 MB of data at its best quality."]),
                                   ("es", {"saver": "on"}, ["Se reproduce en el reproductor de Google Drive: hasta unos 32 MB de datos en su mejor calidad.",
                                                            "Se reproduce en el reproductor de Google Drive: hasta unos 109 MB de datos en su mejor calidad."]),
                                   ("en", None, [])):
            with self.subTest(lang=lang, saver=bool(prefs)):
                ctx = new_context(1280, 900, lang=lang, prefs=prefs)
                asked = watch(ctx)
                try:
                    page = open_page(ctx, about(lang))
                    shown = page.evaluate("""() => [...document.querySelectorAll('main [data-gv-media] .media-size')]
                      .filter((p) => p.getBoundingClientRect().height > 0).map((p) => p.textContent.trim())""")
                    self.assertEqual(shown, words)
                    self.assertEqual([u for u in asked if "google" in u], [], "still nothing asked of Drive before Play")
                finally:
                    ctx.close()


class Phones(unittest.TestCase):
    def test_no_sideways_scroll(self):
        for width, prefs, theme in ((390, None, "dark"), (320, {"text": 150}, "light"), (375, {"text": 130, "spacing": "relaxed"}, "dark")):
            for lang in ("en", "es"):
                for path in (about(lang), gvr(lang)):
                    with self.subTest(page=path, width=width, prefs=prefs, theme=theme):
                        ctx = new_context(width, 740, lang=lang, prefs=prefs, theme=theme)
                        watch(ctx)
                        try:
                            page = open_page(ctx, path)
                            page.wait_for_timeout(300)
                            s = page.evaluate(SIDEWAYS)
                            self.assertFalse(s["moved"] > 0 or s["scrollWidth"] > s["width"], s["wide"])
                            for p in page.evaluate(PLAYERS):
                                self.assertGreater(p["width"], 0)
                                self.assertLessEqual(p["width"], p["cardWidth"] + 0.5)
                                self.assertTrue(min(p["pill"].values()) >= 0, f"the Play pill inside its box: {p['pill']}")
                            if width in (390, 320):
                                page.locator("main [data-gv-media-play]").first.click()
                                # (with its size: these pages ask for less motion, and main.css then gives every change a
                                # transition of 0.01 ms — for one frame the box of the player that just came in is 0 high)
                                page.wait_for_function("() => { const f = document.querySelector('main [data-gv-media] iframe'); return !!f && f.offsetHeight > 0; }", timeout=10_000)
                                p = page.evaluate(PLAYERS)[0]
                                f = p["frame"]
                                # drawn exactly over the box …
                                self.assertAlmostEqual(f["width"], p["width"], delta=0.75)
                                self.assertAlmostEqual(f["height"], p["height"], delta=0.75)
                                self.assertLess(max(abs(f["left"]), abs(f["top"])), 0.75)
                                # … yet laid out at Drive's 320 × 300 px at least (a narrower box: drawn smaller), so
                                # Drive's own row of controls is never cut; the box as tall as that, or 16:9
                                self.assertGreaterEqual(f["layoutWidth"], 320, f)
                                self.assertGreaterEqual(f["layoutHeight"], 300, f)
                                self.assertAlmostEqual(f["layoutWidth"] / f["layoutHeight"], p["width"] / p["height"], delta=0.01)
                                self.assertGreaterEqual(p["height"] + 0.5, max(p["width"] * 9 / 16, min(300, p["width"] * 0.9375)))
                                if p["width"] < 320:
                                    self.assertLess(f["width"], f["layoutWidth"], "drawn smaller")
                                # a tap inside reaches Drive's own buttons through the scaling (its bottom-left one too)
                                self.assertEqual(tap_inside(page, "main [data-gv-media] iframe", ("play", "corner")), "play corner")
                                s = page.evaluate(SIDEWAYS)
                                self.assertFalse(s["moved"] > 0 or s["scrollWidth"] > s["width"], s["wide"])
                        finally:
                            ctx.close()


def tap_inside(page, sel: str, ids: tuple[str, ...]) -> str:
    """Taps the fake Drive page's buttons with the browser's own pointer at the spot drawn on the screen (Playwright's
    element clicks inside a frame leave out a frame's scaling) → the buttons the fake page heard, in order. The pointer
    goes there first, until the button hears it: in the first milliseconds of a new frame Chrome gives it no tap (a tap
    sent at once was lost about 1 time in 10, the next at the same spot always heard); then one tap, never a second."""
    el = page.locator(sel).first
    el.scroll_into_view_if_needed()
    fr = el.element_handle().content_frame()
    box = el.bounding_box()
    scale = box["width"] / el.evaluate("(f) => f.offsetWidth")
    for bid in ids:
        r = fr.evaluate("(id) => { const r = document.getElementById(id).getBoundingClientRect(); "
                        "return [r.left + r.width / 2, r.top + r.height / 2]; }", bid)
        x, y = box["x"] + r[0] * scale, box["y"] + r[1] * scale
        for n in range(50):
            page.mouse.move(x + n % 2, y)
            if fr.evaluate("(id) => document.getElementById(id).matches(':hover')", bid):
                break
            page.wait_for_timeout(100)
        page.mouse.click(x, y)
    return fr.locator("#taps").inner_text()


class TouchScreen(unittest.TestCase):
    # A phone's screen: 2 device pixels a px in the browser itself, not only in DevTools' device emulation. Since
    # Chrome 159 (Dec 2026) that emulation passes its 2× on to a cross-site frame's page, which then lays itself out
    # at half the frame (a 430 × 430 frame: a 215 × 215 page), and in the site's players it then gets none of the
    # mouse's or a finger's events — a 2× page on a 1× screen, as the module's browser is (and GitHub's runner). A
    # screen really at 2× (a phone, a 200 % screen, a 200 % browser zoom) has none of it (measured on Chrome 159,
    # 2026-12-16: Drive's page 430 × 430 in its 430 × 430 frame, both taps heard), so this class's browser has its
    # screen at 2× too, the same as the contexts' device_scale_factor.
    @classmethod
    def setUpClass(cls):
        cls.phone, _ch = launch(S["pw"], channel=S["channel"], args=["--force-device-scale-factor=2"])

    @classmethod
    def tearDownClass(cls):
        cls.phone.close()

    def test_drives_touch_layout_gets_its_room(self):
        # (the screen itself at 2×: a page with no emulation at all says so)
        ctx = self.phone.new_context(no_viewport=True)
        try:
            self.assertEqual(ctx.new_page().evaluate("devicePixelRatio"), 2, "this browser's own screen is at 2×")
        finally:
            ctx.close()
        for width in (390, 320):
            for path in ("about/", "gvr/", "es/gvr/"):
                with self.subTest(page=path, width=width):
                    ctx = self.phone.new_context(viewport={"width": width, "height": 800}, is_mobile=True, has_touch=True,
                                                 device_scale_factor=2, reduced_motion="reduce",
                                                 locale="es-US" if path.startswith("es/") else "en-US")
                    watch(ctx)
                    errors: list[str] = []
                    try:
                        page = open_page(ctx, path, errors)
                        page.locator("main [data-gv-media-play]").first.tap()
                        page.wait_for_function("() => !!document.querySelector('main [data-gv-media] iframe')", timeout=10_000)
                        # (reduced motion: the site's 0.01 ms transitions — the box's padding, its height once on, among
                        # them — over: read at once, a fresh browser's first page showed the box still 0 px tall)
                        page.wait_for_function("() => document.querySelector('main [data-gv-media].is-on')"
                                               ".getAnimations({ subtree: true }).length === 0", timeout=10_000)
                        p = page.evaluate(PLAYERS)[0]
                        f = p["frame"]
                        self.assertTrue(page.evaluate("() => document.querySelector('main [data-gv-media].is-on').classList.contains('is-touch')"))
                        # Drive's touch layout: laid out 430 × 430 px at least, the box square under 430 px, drawn to fit
                        self.assertGreaterEqual(f["layoutWidth"], 430, f)
                        self.assertGreaterEqual(f["layoutHeight"], 430, f)
                        self.assertLess(p["width"], 430)
                        self.assertAlmostEqual(p["height"], p["width"], delta=0.75)
                        self.assertAlmostEqual(f["width"], p["width"], delta=0.75)
                        self.assertAlmostEqual(f["height"], p["height"], delta=0.75)
                        # … and Drive's page itself gets the whole of it: its own window is the frame's layout size
                        # (Drive picks its layout by what it gets, so that is the room it lays itself out in)
                        view = page.frame_locator("main [data-gv-media] iframe").locator("#fake").evaluate(
                            "() => [innerWidth, innerHeight]")
                        self.assertEqual(view, [f["layoutWidth"], f["layoutHeight"]], f)
                        self.assertEqual(tap_inside(page, "main [data-gv-media] iframe", ("play", "corner")), "play corner")
                        s = page.evaluate(SIDEWAYS)
                        self.assertFalse(s["moved"] > 0 or s["scrollWidth"] > s["width"], s["wide"])
                        # taken out again (the other video's Play): no longer marked
                        page.locator("main [data-gv-media-play]").nth(1).tap()
                        page.wait_for_function("() => !document.querySelectorAll('main [data-gv-media]')[0].classList.contains('is-touch')", timeout=10_000)
                    finally:
                        ctx.close()
                    self.assertEqual(errors, [])


class NoScript(unittest.TestCase):
    def test_the_links_are_there(self):
        for lang, open_drive, on_yt, line in (("en", "Open in Google Drive", "Watch on YouTube", "open it in Google Drive"),
                                              ("es", "Abrir en Google Drive", "Ver en YouTube", "ábrelo en Google Drive")):
            ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, java_script_enabled=False,
                                           locale="es-US" if lang == "es" else "en-US")
            try:
                for path in (about(lang), gvr(lang)):
                    with self.subTest(page=path):
                        page = open_page(ctx, path)
                        root = "#videos" if "about" in path else "#ideas"
                        links = page.evaluate("""(root) => [...document.querySelectorAll(root + ' article a')]
                          .filter((a) => a.getBoundingClientRect().height > 0).map((a) => [a.innerText.replace(/\\s+/g, ' ').trim(), a.href])""", root)
                        texts = [t for t, _h in links]
                        self.assertEqual(sum(1 for t in texts if t.startswith(open_drive)), 2, links)
                        self.assertEqual(sum(1 for t in texts if t.startswith(on_yt)), 2, links)
                        self.assertEqual(sum(1 for t in texts if t.startswith(line)), 2, links)
                        self.assertEqual(page.locator(root + " img.drive-poster").count(), 2)
                        self.assertEqual(page.evaluate("(root) => [...document.querySelectorAll(root + ' [data-gv-media-play]')]"
                                                       ".filter((b) => b.getBoundingClientRect().height > 0).length", root), 0,
                                         "no Play without JavaScript")
                        page.close()
            finally:
                ctx.close()


class KeyboardRing(unittest.TestCase):
    def test_the_ring_around_the_play_button(self):
        from PIL import Image
        failures = []
        modes = {"light": ("light", None, (2, 3)), "dark": ("dark", None, (2, 3)),
                 "high contrast": ("light", {"contrast": "high"}, (3, 4)), "high contrast dark": ("dark", {"contrast": "high"}, (3, 4))}
        for mode, (theme, prefs, (offset, width)) in modes.items():
            for path, holder in (("about/", ".read-vid"), ("gvr/", ".read-vid-c-player")):
                ctx = new_context(1280, 900, theme=theme, prefs=prefs)
                watch(ctx)
                try:
                    page = open_page(ctx, path)
                    for i in (0, 1):
                        # the keyboard's way there: from the last link or button before it, Tab
                        box = page.evaluate("""([i, holder]) => { const b = document.querySelectorAll('main [data-gv-media-play]')[i];
                          b.scrollIntoView({ block: 'center' });
                          const before = [...document.querySelectorAll('a[href], button')].filter((a) => a.offsetParent
                            && (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING));
                          before[before.length - 1].focus({ preventScroll: true });
                          const h = b.closest(holder), r = h.getBoundingClientRect();
                          return { x: r.x, y: r.y, width: r.width, height: r.height, radius: parseFloat(getComputedStyle(h).borderTopLeftRadius) || 0 }; }""",
                                            [i, holder])
                        page.wait_for_timeout(100)
                        before = Image.open(io.BytesIO(page.screenshot(animations="disabled"))).convert("RGB")
                        page.keyboard.press("Tab")
                        page.wait_for_timeout(100)
                        after = Image.open(io.BytesIO(page.screenshot(animations="disabled"))).convert("RGB")
                        if not page.evaluate("(i) => document.activeElement === document.querySelectorAll('main [data-gv-media-play]')[i]", i):
                            failures.append(f"/{path} video {i + 1}, {mode}: Tab did not reach its Play")
                            continue
                        ratio, px = ring_contrast(after, before, box, offset, width, box["radius"])
                        if px < 20 or ratio < 3:
                            failures.append(f"/{path} video {i + 1}, {mode}: {ratio:.2f} : 1 over {px} pixels")
                finally:
                    ctx.close()
        self.assertEqual(failures, [])


def booth_show() -> dict:
    """/about/booth.json as the test gives it: one of the committee's videos in Google Drive's own player (the show's
    first slide) and a note of the booth folder to move on to."""
    def item(iid, typ, channel, en, media, online, first):
        return {"id": iid, "source": "drive", "type": typ, "channel": channel, "pub": "gv", "langs": ["en"], "en": en, "es": None,
                "correct": None, "seconds": None, "reveal": None, "weight": 1, "from": None, "until": None, "tags": [],
                "collection": "media", "first": first, "order": None, "media": media, "online": online, "qr": None, "qr_es": None,
                "url": None, "until_ts": None}
    words = {"title": "AA’s Twelfth Step Tools: Grapevine and La Viña", "text": None, "choices": [], "answer": None, "explain": None,
             "credit": "Video © AA Grapevine, Inc.", "rows": []}
    media = {"kind": "video", "src": None, "id": None, "short": False, "local": False, "poster": "/assets/img/media/gv-twelfth-step-tools.webp",
             "start": 0, "end": None, "muted": False, "fit": "contain", "w": 1920, "h": 1080, "bytes": None, "captions": [],
             "embed": f"https://drive.google.com/file/d/{GV_ID}/preview", "seconds": 316}
    note = {"title": "Welcome", "text": "Ask us about the magazines.", "choices": [], "answer": None, "explain": None, "credit": None, "rows": []}
    return {"app": "gv-booth", "schema": 1, "version": "drivetest01", "built": "2026-11-29T12:00:00Z", "as_of": "2026-11-29",
            "site": {"url": "", "url_es": "", "base": "/", "host": "", "committee_en": "", "committee_es": ""},
            "defaults": {"lang": "en"}, "collections": [], "channels": {}, "events_pick": [], "qr": {}, "problems": [],
            "items": [item(f"drive:{GV_ID}", "video", "videos", words, media, True, True),
                      item("drive:noteWelcome001", "message", "notes", note, None, False, False)]}


class BoothPlayer(unittest.TestCase):
    """The booth display's slide for one of the committee's videos (booth.js drivePlayer), in the show's own dialog:
    its picture and Play, nothing asked of Drive until a visitor's Play; Play puts Drive's player there and holds the
    slide for the file's length — again after a tap inside the player —; Skip ends it. The page's clock is Playwright's,
    so minutes pass in a moment."""

    def open_booth(self, width=1280, height=800, touch=False):
        ctx = (S["browser"].new_context(viewport={"width": width, "height": height}, has_touch=True, reduced_motion="reduce")
               if touch else new_context(width, height))
        asked = watch(ctx)
        show = json.dumps(booth_show())
        ctx.route(re.compile(r"^http://127\.0\.0\.1:\d+/(?:[\w-]+/)?about/booth\.json"),
                  lambda route: route.fulfill(status=200, body=show, headers={"content-type": "application/json"}))
        page = ctx.new_page()
        page.clock.install()
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e).splitlines()[0][:200]))
        page.goto(S["server"].address("about/?booth=start"), wait_until="load")
        page.wait_for_selector(".gvb-stage [data-gvb-drive-play]", timeout=20_000)
        return ctx, page, asked, errors

    def on_stage(self, page):
        return page.evaluate("() => { const s = document.querySelector('.gvb-stage [data-item]'); return s && s.getAttribute('data-item'); }")

    def test_nothing_until_play_then_the_slide_moves_on(self):
        ctx, page, asked, errors = self.open_booth()
        try:
            self.assertEqual(self.on_stage(page), f"drive:{GV_ID}")
            self.assertEqual(page.locator(".gvb-stage iframe, .gvb-stage video").count(), 0)
            self.assertEqual(page.get_attribute(".gvb-stage [data-gvb-drive-play]", "aria-label"),
                             "Play 5:16 — the video “AA’s Twelfth Step Tools: Grapevine and La Viña”")
            seq = []
            for _ in range(20):
                page.clock.run_for(1000)
                seq.append(self.on_stage(page))
            left = next((i for i, x in enumerate(seq) if x != f"drive:{GV_ID}"), None)
            self.assertIsNotNone(left, seq)
            self.assertTrue(13 <= left + 1 <= 18, seq)
            self.assertEqual([u for u in asked if "google" in u], [], "nothing asked of Drive without a visitor's Play")
        finally:
            ctx.close()
        self.assertEqual(errors, [])

    def test_play_holds_the_slide_and_skip_ends_it(self):
        ctx, page, asked, errors = self.open_booth()
        try:
            page.click(".gvb-stage [data-gvb-drive-play]")
            page.wait_for_selector(".gvb-stage iframe.gvb-drive-frame", timeout=10_000)
            f = page.locator(".gvb-stage iframe.gvb-drive-frame")
            self.assertEqual((f.get_attribute("src"), f.get_attribute("allow")), (embed(GV_ID), "autoplay; fullscreen"))
            self.assertEqual(f.get_attribute("tabindex"), "-1", "Tab never goes into Drive's page (it keeps the keyboard)")
            self.assertEqual(page.frame_locator(".gvb-stage iframe.gvb-drive-frame").locator("#fake").inner_text(timeout=10_000),
                             f"Fake Drive player {GV_ID} autoplay=1")
            # the slide's caption (title and credit) sits below Drive's player, never over its own bottom row (⏸, ±10 s,
            # the time): what is at the player's bottom-left is the player, and a tap there reaches it
            g = page.evaluate("""() => { const f = document.querySelector('.gvb-stage iframe.gvb-drive-frame').getBoundingClientRect();
              const c = document.querySelector('.gvb-stage .gvb-caption').getBoundingClientRect();
              const at = (x, y) => { const e = document.elementFromPoint(x, y); return e && e.tagName; };
              return { frameBottom: f.bottom, capTop: c.top, capHeight: c.height,
                       corner: at(f.left + 28, f.bottom - 28), row: at(f.left + 250, f.bottom - 28) }; }""")
            self.assertGreater(g["capHeight"], 0)
            self.assertLessEqual(g["frameBottom"], g["capTop"] + 0.5, g)
            self.assertEqual((g["corner"], g["row"]), ("IFRAME", "IFRAME"), g)
            # (with the browser's own pointer at the spot drawn on the screen: the booth's stage is scaled, and
            # Playwright's element clicks inside a frame leave that out — on GitHub's runner they missed the button)
            self.assertEqual(tap_inside(page, ".gvb-stage iframe.gvb-drive-frame", ("corner",)), "corner")
            # a minute on — past the slide's own 15 s and the watchdog's 20: still playing (held for 5:16 + 20 s)
            page.clock.run_for(60_000)
            self.assertEqual((self.on_stage(page), f.count()), (f"drive:{GV_ID}", 1))
            # near the end of the hold, a tap inside Drive's player (its window takes the focus): held again from then
            page.clock.run_for(250_000)
            self.assertEqual(self.on_stage(page), f"drive:{GV_ID}")
            self.assertEqual(tap_inside(page, ".gvb-stage iframe.gvb-drive-frame", ("play",)), "corner play")
            page.clock.run_for(1000)
            page.clock.run_for(100_000)     # 6:51 after Play: without the tap it had gone at 5:36
            self.assertEqual((self.on_stage(page), f.count()), (f"drive:{GV_ID}", 1))
            # Skip (the visitor's bar on the slide): the next slide, the player taken out
            page.locator(".gvb-stage .gvb-mediabtn").last.click()
            page.clock.run_for(2000)
            self.assertNotEqual(self.on_stage(page), f"drive:{GV_ID}")
            self.assertEqual(page.locator("iframe.gvb-drive-frame").count(), 0)
            self.assertFalse([u for u in asked if "drive.usercontent" in u], "never Drive's download address")
        finally:
            ctx.close()
        self.assertEqual(errors, [])


    def test_a_small_touch_screen(self):
        ctx, page, asked, errors = self.open_booth(1024, 560, touch=True)
        try:
            page.click(".gvb-stage [data-gvb-drive-play]")
            page.wait_for_selector(".gvb-stage iframe.gvb-drive-frame", timeout=10_000)
            g = page.evaluate("""() => { const d = document.querySelector('.gvb-stage .gvb-drive'), f = d.querySelector('iframe');
              const r = d.getBoundingClientRect(), q = f.getBoundingClientRect(), c = document.querySelector('.gvb-stage .gvb-caption').getBoundingClientRect();
              return { touch: d.classList.contains('is-touch'), box: [r.left, r.top, r.width, r.height], drawn: [q.left, q.top, q.width, q.height],
                       layout: [f.offsetWidth, f.offsetHeight], capTop: c.top }; }""")
            self.assertTrue(g["touch"])
            self.assertLess(g["box"][3], 430, g)
            self.assertGreaterEqual(g["layout"][1], 430, g)
            for a, b in zip(g["box"], g["drawn"]):
                self.assertAlmostEqual(a, b, delta=0.75)
            self.assertLessEqual(g["drawn"][1] + g["drawn"][3], g["capTop"] + 0.5, g)
            self.assertEqual(tap_inside(page, ".gvb-stage iframe.gvb-drive-frame", ("corner",)), "corner")
        finally:
            ctx.close()
        self.assertEqual(errors, [])


class Motion(unittest.TestCase):
    def test_the_pill_never_moves(self):
        for motion in ("reduce", "no-preference"):
            with self.subTest(motion=motion):
                ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, reduced_motion=motion)
                watch(ctx)
                try:
                    page = open_page(ctx, "about/")
                    b = page.locator("main [data-gv-media-play]").first
                    b.hover()
                    page.wait_for_timeout(300)
                    r = page.evaluate("""() => { const p = document.querySelector('main .drive-pill'), cs = getComputedStyle(p);
                      return { transform: cs.transform, transition: cs.transitionProperty + ' ' + cs.transitionDuration, bg: cs.backgroundColor }; }""")
                    self.assertEqual(r["transform"], "none")
                    self.assertEqual(r["bg"], "rgb(10, 95, 168)", "hover: the GV blue")
                    if motion == "reduce":
                        # (none here, or the site's own reduced-motion rule: 0.01 ms)
                        self.assertRegex(r["transition"], r"^(?:none \S+|\S+ (?:0s|1e-05s))$")
                finally:
                    ctx.close()


if __name__ == "__main__":
    unittest.main()
