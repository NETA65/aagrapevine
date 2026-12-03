"""Round 40 · the Prize Wheel in a real browser (/games/prize-wheel/, /es/games/prize-wheel/ — src/pages/games-prize-wheel.njk,
src/assets/js/prize-wheel.js on prize-wheel-core.js; tests/browser/__init__.py says how to run these; the site server,
the browser and the helpers are test_site_in_browser.py's; tests/test_r40_prize_wheel.py has the offline checks).

  * Spin        — with reduced motion (the profile's): Spin, then Space and Enter on the wheel itself — each result the
                  segment under the pointer (what the browser draws there: elementsFromPoint just under the pointer's
                  tip), said in the result line ("Candy!"); the drawn wheel where its transform says at once (no
                  transition: main.css's 0.01 ms one held it frames behind); the spins so far counted (newest first),
                  kept over a reload with the wheel's settings; "Start the count over" asks first (Esc keeps it), then
                  clears it and puts the focus on the card's heading; a kept count of 240 shows 240 (not the last
                  20's), and junk kept never shows as a blank spin.
  * Motion      — the Spanish page without reduced motion, the clock in the test's hands (Playwright's clock: frames and
                  timers): Enter on the Spin button, "Girando…" and the button aria-disabled (never disabled: the
                  keyboard's focus stays on it) while it turns — a second Enter does nothing —, the wheel turned a
                  long way after one second and still turning, then stopped within the spin's 6 s on the segment the
                  result names, the focus still on Spin.
  * Present     — presentation mode: full screen (the play area), Space spins from anywhere, "Leave presentation
                  mode" leaves; where the browser has no full screen for an element (an iPhone: made so here), the page's
                  own full view, which Esc leaves. Its layout after a long result: a laptop (1366×768), a TV
                  (1920×1080), phones on their side at 150 % text (844×390, 740×360) and a small phone upright at
                  150 % text (360×640) — the result inside its banner, nothing over the Spin button, the wheel and
                  Spin wholly on the screen (on a phone on its side "Leave presentation mode" too), the wheel big (60 %
                  of the screen's shorter side or more).
  * Offline     — opened once with the site's worker, then no connection at all: a reload opens the page, the wheel is
                  drawn and spins.
  * Print       — "Print or save as PDF" for each format (Wheel; Wheel + pointer in A4 landscape with the ink saver;
                  Prize sign): html[data-print], the @page rule of the paper, the pages in #whl-print — and in Chrome's
                  PDF of them the expected number of pages, every word 7 pt or more (the wheel's 9 pt), nothing
                  sticking out of its sheet; the browser's own Print (beforeprint) makes the same pages, afterprint
                  takes them away. Words in other alphabets (Cyrillic, Chinese, Ⅷ, Ǆ, Ѿ): measured on the page as it
                  prints and made smaller — never past the wheel's rim, never into its hub, at 9 pt or more; words too
                  long even at 9 pt (here 28 × Ⅷ, 28 × Ǆ) cut short with "…", the others whole. Without JavaScript: the
                  hero's link goes to the sample wheel, which prints as one page. The preview beside the settings ends
                  above the sticky column's faded bottom, in the column's middle.
  * Phone       — a 320px phone at 150 % text, both languages: never sideways; every prize on the wheel 9 px or more.
  * NoScript    — the page's script never arrived (offline, a first visit cut short): the notice "The game couldn't
                  start", the component left alone (x-ignore) — no burst of Alpine errors.
No script error and no console error on any page here. About 20 seconds on a Windows PC.
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from browser.test_r40_games_hub import watch
from browser.test_site_in_browser import (S, SIDEWAYS, WORKER_READY, new_context, open_page,  # noqa: F401
                                          setUpModule, tearDownModule, url, worker_rewritten)

ROOT = Path(__file__).resolve().parents[2]
WORDS = {k: v for f in ("prize-wheel.json", "games.json") for k, v in
         json.loads((ROOT / "src" / "_i18n" / f).read_text(encoding="utf-8")).items()}
PAGE = {"en": "games/prize-wheel/", "es": "es/games/prize-wheel/"}

# the segment the browser draws just under the pointer's tip (the drawing's units: the tip at y 81, so y 130 is inside
# the wheel under it — labels let the point through, pointer-events: none) and the result line
UNDER_POINTER = """async (frames) => {
  // (after the frames drawn since the last turn: hit testing goes by what was drawn — none while Playwright's clock
  // runs. With frames, up to 20 more until the segment drawn under the pointer is the one the rotor's transform puts
  // there: a frame late is not what this checks — Spin's "at once" check is)
  const svg = document.querySelector('.whl-play .whl-svg');
  const read = () => {
    const r = svg.getBoundingClientRect();
    const vb = svg.viewBox.baseVal, x = r.left + (500 - vb.x) * r.width / vb.width, y = r.top + (130 - vb.y) * r.height / vb.height;
    const seg = document.elementsFromPoint(x, y).find((e) => e.classList && e.classList.contains('whl-seg'));
    const i = seg ? +seg.getAttribute('data-i') : -1;
    const m = /rotate\\(([-\\d.e]+)/.exec(svg.querySelector('.whl-rotor').getAttribute('transform'));
    const rot = m ? +m[1] : NaN, n = svg.querySelectorAll('.whl-seg').length;
    return { i, rot, want: Math.floor((((-rot % 360) + 360) % 360) / (360 / n)) % n };
  };
  svg.scrollIntoView({ block: 'center', behavior: 'instant' });
  let u = read();
  for (let k = 0; k < (frames === undefined ? 2 : frames) || (frames && u.i !== u.want && k < frames + 20); k++) {
    await new Promise((r) => requestAnimationFrame(r));
    u = read();
  }
  const label = u.i < 0 ? '' : [...svg.querySelectorAll('text.whl-label[data-i="' + u.i + '"] tspan')].map((t) => t.textContent);
  return { i: u.i, want: u.want, label, rot: u.rot, result: document.querySelector('.whl-result').textContent.trim(),
           has: document.querySelector('.whl-banner').classList.contains('has-result') };
}"""
# the turning part as drawn (its computed transform) against its attribute, two frames after a turn — with reduced
# motion the wheel is set at once (a transition, even main.css's 0.01 ms one, held the drawing frames behind: WHL R1)
DRAWN = """async () => {
  for (let k = 0; k < 2; k++) await new Promise((r) => requestAnimationFrame(r));
  const g = document.querySelector('.whl-play .whl-rotor'), cs = getComputedStyle(g);
  const a = +/rotate\\(([-\\d.e]+)/.exec(g.getAttribute('transform'))[1];
  const m = /matrix\\(([^)]+)\\)/.exec(cs.transform), v = m ? m[1].split(',').map(Number) : [1, 0];
  const deg = Math.atan2(v[1], v[0]) * 180 / Math.PI;
  return { attr: a, drawn: deg, off: Math.abs((((a - deg) % 360) + 540) % 360 - 180), transition: cs.transitionProperty };
}"""
HISTORY = """() => ({ last: [...document.querySelectorAll('.whl-last li')].map((li) => li.textContent.trim()),
  counts: [...document.querySelectorAll('.whl-count')].map((li) => li.textContent.replace(/\\s+/g, ' ').trim()),
  none: !!document.querySelector('.whl-hist-none') && getComputedStyle(document.querySelector('.whl-hist-none')).display !== 'none' })"""


def result_text(label: str, lang: str) -> str:
    """prize-wheel-core.js resultText."""
    if re.search(r"[!?¡¿]", label):
        return label
    return f"¡{label}!" if lang == "es" else f"{label}!"


def words_of(lines: list[str], wanted: str) -> bool:
    """A label's lines are these words (two lines at a space, or one long word split in two)."""
    return " ".join(lines) == wanted or "".join(lines) == wanted


def check_result(case: unittest.TestCase, page, lang: str, wait: bool = True) -> dict:
    """The result line names the segment under the pointer: {i, label, rot, result, word}. wait: False while
    Playwright's clock runs the page (its frames and timers are the test's then)."""
    if wait:
        page.wait_for_function("document.querySelector('.whl-banner').classList.contains('has-result')", timeout=10_000)
    u = page.evaluate(UNDER_POINTER, 2 if wait else 0)
    case.assertTrue(u["has"], "a result")
    case.assertGreaterEqual(u["i"], 0, "a segment under the pointer")
    case.assertEqual(u["i"], u["want"], f"the wheel drawn as its rotor's transform says (rotation {u['rot']})")
    found = [w for w in (" ".join(u["label"]), "".join(u["label"])) if result_text(w, lang) == u["result"]]
    case.assertTrue(found, f"the result line {u['result']!r} names the segment under the pointer {u['label']} (rotation {u['rot']})")
    return {**u, "word": found[0]}


class Spin(unittest.TestCase):
    def test_spin_space_enter_and_the_count(self):
        errors: list[str] = []
        ctx = new_context(1280, 900, lang="en")
        try:
            page = ctx.new_page()
            watch(page, errors, "/games/prize-wheel/")
            page.goto(url(PAGE["en"]), wait_until="load", timeout=60_000)
            page.wait_for_selector(".whl-play .whl-svg .whl-seg", timeout=20_000)
            self.assertEqual(page.locator(".whl-play .whl-seg").count(), 8, "the ready-made wheel: 8 prizes")
            self.assertEqual(page.locator(".whl-result").inner_text().strip(), WORDS["wheel.ui.ready"]["en"])
            # Start over on a fresh page asks nothing (nothing to clear: review of round 40, as every game's)
            page.click("[x-ref=overBtn]")
            page.wait_for_timeout(100)
            self.assertFalse(page.locator(".whl-app .gm-confirm:has(#whl-over-q)").is_visible(), "a fresh page: no question")
            self.assertEqual(page.locator(".whl-play .whl-seg").count(), 8)
            words = []
            page.click(".whl-spin-btn")
            drawn = page.evaluate(DRAWN)
            self.assertEqual(drawn["transition"], "none", "the turning part never has a transition")
            self.assertLess(drawn["off"], 0.5, f"the wheel drawn where its transform says, at once: {drawn}")
            words.append(check_result(self, page, "en")["word"])
            # Space and Enter on the wheel itself (a button)
            for key in ("Space", "Enter"):
                page.focus(".whl-wheel")
                before = page.evaluate(HISTORY)["last"]
                page.keyboard.press(key)
                page.wait_for_function(f"document.querySelectorAll('.whl-last li').length === {len(before) + 1}", timeout=10_000)
                words.append(check_result(self, page, "en")["word"])
            h = page.evaluate(HISTORY)
            self.assertEqual(h["last"], words[::-1], "newest first")
            counted = {}
            for c in h["counts"]:
                m = re.match(r"(\d+)× (.+)$", c)
                counted[m.group(2)] = int(m.group(1))
            self.assertEqual(counted, {w: words.count(w) for w in set(words)})
            self.assertIn(("1 spin" if len(words) == 1 else f"{len(words)} spins"), page.locator(".whl-hist-n").inner_text())
            # a change of the settings, then a reload: the wheel and the count are kept (this browser only)
            page.click(".gm-seg button:has-text('4')")
            page.wait_for_function("document.querySelectorAll('.whl-play .whl-seg').length === 4")
            page.wait_for_timeout(300)
            page.reload(wait_until="load")
            page.wait_for_selector(".whl-play .whl-svg .whl-seg", timeout=20_000)
            self.assertEqual(page.locator(".whl-play .whl-seg").count(), 4)
            self.assertEqual(page.evaluate(HISTORY)["last"], words[::-1])
            # after a change, Start over asks first (Esc keeps the settings)
            page.click("[x-ref=overBtn]")
            page.wait_for_selector(".whl-app .gm-confirm:has(#whl-over-q)", state="visible", timeout=5_000)
            # (the focus goes to "Keep my settings" once the question is on the screen — GVGamesUI.focusShown, up to a
            # frame after it shows —, and the question's Escape is heard there: pressed before, it went to Start over)
            page.wait_for_function("document.activeElement && document.activeElement.getAttribute('x-ref') === 'overNo'", timeout=5_000)
            page.keyboard.press("Escape")
            page.wait_for_selector(".whl-app .gm-confirm:has(#whl-over-q)", state="hidden", timeout=5_000)
            page.wait_for_function("document.activeElement && document.activeElement.getAttribute('x-ref') === 'overBtn'", timeout=5_000)
            self.assertEqual(page.locator(".whl-play .whl-seg").count(), 4, "kept")
            # (back at the top at once, as after the reload: Start over's focus had scrolled the page down)
            page.evaluate("() => window.scrollTo({ top: 0, behavior: 'instant' })")
            page.wait_for_function("() => window.scrollY === 0", timeout=5_000)
            # "Start the count over" asks first: Esc keeps the count (the focus back on the button), Yes clears it (the
            # focus on the card's heading)
            page.click(".whl-clear")
            page.wait_for_selector(".whl-clear-ask", state="visible", timeout=5_000)
            page.wait_for_function("document.activeElement && document.activeElement.classList.contains('whl-clear-no')", timeout=5_000)
            page.keyboard.press("Escape")
            page.wait_for_function("document.activeElement && document.activeElement.classList.contains('whl-clear')", timeout=5_000)
            self.assertFalse(page.locator(".whl-clear-ask").is_visible())
            self.assertEqual(page.evaluate(HISTORY)["last"], words[::-1], "kept")
            page.click(".whl-clear")
            page.click(".whl-clear-yes")
            page.wait_for_function("document.activeElement && document.activeElement.id === 'whl-hist-h'", timeout=5_000)
            # ("No spins yet" shows in the next frame — x-show —, the heading's focus at Alpine's tick, often before it)
            page.locator(".whl-hist-none").wait_for(state="visible", timeout=5_000)
            self.assertTrue(page.evaluate(HISTORY)["none"])
            page.reload(wait_until="load")
            page.wait_for_selector(".whl-play .whl-svg .whl-seg", timeout=20_000)
            self.assertTrue(page.evaluate(HISTORY)["none"], "cleared for good")
            # a kept count of 240 spins says 240 (the list keeps the last 20); junk kept is never a blank spin
            page.evaluate("""() => localStorage.setItem('gv-games:prize-wheel:spins', JSON.stringify({
              last: [{ label: 'Candy', i: 1 }, 1, null, { label: '' }, { label: 5 }, { label: 'Pen', i: 99 }],
              total: 240, by: [{ label: 'Candy', n: 200 }, { label: 'Pen', n: 40 }, { label: '', n: 3 }, 'x'] }))""")
            page.reload(wait_until="load")
            page.wait_for_selector(".whl-play .whl-svg .whl-seg", timeout=20_000)
            h = page.evaluate(HISTORY)
            self.assertEqual((h["last"], h["counts"]), (["Candy", "Pen"], ["200× Candy", "40× Pen"]))
            self.assertIn("240 spins", page.locator(".whl-hist-n").inner_text())
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Motion(unittest.TestCase):
    def test_the_wheel_turns_then_stops_on_the_result(self):
        errors: list[str] = []
        ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, reduced_motion="no-preference",
                                       service_workers="block", timezone_id="America/Chicago", locale="es-US")
        try:
            page = ctx.new_page()
            watch(page, errors, "/es/games/prize-wheel/")
            page.clock.install()
            page.goto(url(PAGE["es"]), wait_until="load", timeout=60_000)
            page.wait_for_selector(".whl-play .whl-svg .whl-seg", timeout=20_000)
            start = page.evaluate(UNDER_POINTER, 0)["rot"]
            page.focus(".whl-spin-btn")
            page.keyboard.press("Enter")
            page.wait_for_timeout(100)          # (real time: the page's own timers are the clock's now)
            self.assertEqual(page.evaluate("document.querySelector('.whl-result').textContent.trim()"), WORDS["wheel.ui.spinning"]["es"])
            # aria-disabled, never disabled: the keyboard's focus stays on the button (a disabled one drops it to the
            # page) — and a second Enter while it turns does nothing
            self.assertEqual(page.evaluate("""() => { const b = document.querySelector('.whl-spin-btn');
              return [b.getAttribute('aria-disabled'), b.disabled, document.activeElement === b]; }"""), ["true", False, True])
            page.keyboard.press("Enter")
            page.clock.run_for(1000)
            page.wait_for_timeout(50)
            one = page.evaluate(UNDER_POINTER, 0)
            self.assertGreater(one["rot"] - start, 360, "a fast start: more than a turn in the first second")
            self.assertFalse(one["has"], "still turning")
            page.clock.run_for(5400)
            page.wait_for_timeout(100)
            done = check_result(self, page, "es", wait=False)
            self.assertTrue(0 <= done["rot"] < 360, done["rot"])
            self.assertEqual(page.evaluate("""() => { const b = document.querySelector('.whl-spin-btn');
              return [b.getAttribute('aria-disabled'), document.activeElement === b, document.querySelectorAll('.whl-last li').length]; }"""),
                             [None, True, 1], "the focus still on Spin; one spin, not two")
            self.assertTrue(page.locator(".whl-again").is_visible(), "Spin again")
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Present(unittest.TestCase):
    def test_full_screen_and_the_pages_own_view(self):
        errors: list[str] = []
        for own in (False, True):
            with self.subTest(own_view=own):
                ctx = new_context(1280, 800, lang="en")
                if own:
                    ctx.add_init_script("Element.prototype.requestFullscreen = undefined; Element.prototype.webkitRequestFullscreen = undefined;")
                try:
                    page = ctx.new_page()
                    watch(page, errors, "/games/prize-wheel/")
                    page.goto(url(PAGE["en"]), wait_until="load", timeout=60_000)
                    page.wait_for_selector(".whl-play .whl-svg .whl-seg", timeout=20_000)
                    small = page.locator(".whl-play .whl-svg").bounding_box()["width"]
                    page.click(".whl-present-btn")
                    page.wait_for_selector(".whl-play.is-presenting", timeout=5_000)
                    page.wait_for_function("document.activeElement && document.activeElement.classList.contains('whl-wheel')", timeout=5_000)
                    state = page.evaluate("""() => ({ full: document.fullscreenElement === document.querySelector('.whl-play'),
                      own: document.querySelector('.whl-play').classList.contains('is-own'),
                      html: document.documentElement.classList.contains('whl-own-view'), focus: document.activeElement.className,
                      inert: document.querySelector('header').inert && document.querySelector('#setup').inert,
                      live: !document.querySelector('.whl-play').closest('[inert]') })""")
                    self.assertEqual((state["full"], state["own"], state["html"]), (not own, own, own))
                    self.assertTrue(state["inert"] and state["live"], "the rest of the page inert, the wheel not")
                    self.assertIn("whl-wheel", state["focus"], "the focus on the wheel")
                    page.wait_for_timeout(200)
                    self.assertGreater(page.locator(".whl-play .whl-svg").bounding_box()["width"], small * 0.99, "the wheel big")
                    self.assertTrue(page.locator(".whl-leave").is_visible())
                    # Space spins from anywhere while presenting
                    page.evaluate("document.activeElement && document.activeElement.blur()")
                    page.keyboard.press("Space")
                    page.wait_for_function("document.querySelectorAll('.whl-last li').length === 1", timeout=10_000)
                    if own:
                        page.keyboard.press("Escape")
                    else:
                        page.click(".whl-leave")
                    page.wait_for_function("!document.querySelector('.whl-play').classList.contains('is-presenting')", timeout=5_000)
                    # (its Leave button hides in the next frame — x-show —, the class at once)
                    page.locator(".whl-leave").wait_for(state="hidden", timeout=5_000)
                    left = page.evaluate("""() => ({ full: !!document.fullscreenElement,
                      html: document.documentElement.classList.contains('whl-own-view'),
                      leave: getComputedStyle(document.querySelector('.whl-leave')).display,
                      inert: document.querySelectorAll('[inert]').length })""")
                    self.assertEqual(left, {"full": False, "html": False, "leave": "none", "inert": 0})
                finally:
                    ctx.close()
        self.assertEqual(errors, [])

    # after a long result: the result inside its banner, nothing over the Spin button, the wheel and Spin on the
    # screen, the wheel big — a laptop, a TV, phones on their side and a small phone upright at 150 % text (WHL review
    # R2, W-UX-1: the banner shrank under its words and ran over Spin; the phone's wheel was 30 px. V-WHL-1: a result
    # sized in rem took 3 lines on the smaller phones at 150 % text — upright, Spin went under the screen; on the side,
    # the wheel was centred in the taller grid, its bottom and "Leave" under the screen)
    LAYOUT = """() => { const play = document.querySelector('.whl-play');
      const box = (s) => { const e = play.querySelector(s); if (!e || getComputedStyle(e).display === 'none') return null;
        const b = e.getBoundingClientRect(); return { top: b.top, bottom: b.bottom, left: b.left, right: b.right }; };
      const ov = (a, b) => !!(a && b && !(a.bottom <= b.top + 0.5 || b.bottom <= a.top + 0.5 || a.right <= b.left + 0.5 || b.right <= a.left + 0.5));
      const wheel = box('.whl-svg'), banner = box('.whl-banner'), result = box('.whl-result'), controls = box('.whl-controls'),
            spin = box('.whl-spin-btn'), title = box('.whl-title'), leave = box('.whl-leave');
      const on = (b) => !!(b && b.top >= 0 && b.bottom <= innerHeight && b.left >= 0 && b.right <= innerWidth);
      return { wheelBig: (wheel.right - wheel.left) / Math.min(innerWidth, innerHeight), again: !!box('.whl-again'),
               resultInBanner: result.top >= banner.top - 0.5 && result.bottom <= banner.bottom + 0.5,
               overlaps: [['wheel', 'banner', ov(wheel, banner)], ['wheel', 'title', ov(wheel, title)], ['wheel', 'controls', ov(wheel, controls)],
                          ['banner', 'controls', ov(banner, controls)], ['title', 'banner', ov(title, banner)]].filter((x) => x[2]).map((x) => x[0] + '/' + x[1]),
               wheelOnScreen: on(wheel), spinOnScreen: on(spin), leaveOnScreen: on(leave) }; }"""

    def test_the_layout_after_a_long_result(self):
        errors: list[str] = []
        long_ = "#lang=es&n=8&p=" + ",".join(["blind-date"] * 8)
        for w, h, text, own in ((1366, 768, None, False), (1920, 1080, None, True), (844, 390, 150, True), (740, 360, 150, False),
                                (360, 640, 150, True)):
            with self.subTest(size=f"{w}x{h}", text=text):
                ctx = new_context(w, h, lang="en", prefs={"text": text} if text else None)
                if own:
                    ctx.add_init_script("Element.prototype.requestFullscreen = undefined; Element.prototype.webkitRequestFullscreen = undefined;")
                try:
                    page = ctx.new_page()
                    watch(page, errors, f"/games/prize-wheel/ {w}x{h}")
                    page.goto(url(PAGE["en"]) + long_, wait_until="load", timeout=60_000)
                    page.wait_for_selector(".whl-play .whl-svg .whl-seg", timeout=20_000)
                    page.click(".whl-present-btn")
                    page.wait_for_selector(".whl-play.is-presenting", timeout=5_000)
                    page.wait_for_function("document.activeElement && document.activeElement.classList.contains('whl-wheel')", timeout=5_000)
                    page.keyboard.press("Space")
                    page.wait_for_function("document.querySelector('.whl-banner').classList.contains('has-result')", timeout=10_000)
                    page.wait_for_timeout(150)
                    lay = page.evaluate(self.LAYOUT)
                    self.assertEqual((lay["resultInBanner"], lay["overlaps"], lay["wheelOnScreen"], lay["spinOnScreen"], lay["again"]),
                                     (True, [], True, True, False), f"{lay} (presentation mode has one big Spin button: no Spin again)")
                    if w > h:
                        self.assertTrue(lay["leaveOnScreen"], f"Leave presentation mode on the screen: {lay}")
                    self.assertGreaterEqual(lay["wheelBig"], 0.6, f"the wheel big: {lay}")
                finally:
                    ctx.close()
        self.assertEqual(errors, [])


class Offline(unittest.TestCase):
    def test_it_spins_offline_after_one_visit(self):
        why = worker_rewritten()
        if why:
            self.skipTest(why)
        ctx = new_context(1280, 800, lang="en", service_workers="allow")
        errors: list[str] = []
        try:
            page = open_page(ctx, PAGE["en"], errors)
            page.wait_for_function(WORKER_READY, timeout=30_000)
            page.wait_for_timeout(1500)                # (the first visit's own keeping of the open tab: keepOpenTabs)
            # (the first visit's page and the files it asked for are kept once the worker is in)
            page.wait_for_function("""async () => { const own = [location.href, ...[...document.scripts].map((s) => s.src).filter(Boolean),
                ...[...document.querySelectorAll('link[rel="stylesheet"]')].map((l) => l.href)];
              for (const u of own) while (!(await caches.match(u))) await new Promise((r) => setTimeout(r, 50));
              return true; }""", timeout=30_000)
            ctx.set_offline(True)
            page.reload(wait_until="load", timeout=30_000)
            page.wait_for_selector(".whl-play .whl-svg .whl-seg", timeout=20_000)
            page.click(".whl-spin-btn")
            check_result(self, page, "en")
            self.assertEqual(errors, [])
        finally:
            ctx.set_offline(False)
            ctx.close()


# every word printed in #whl-print, at its size in points on paper (an SVG's words scaled with the drawing) — and
# anything that sticks out of its sheet
PRINTED = """() => {
  const out = { small: [], over: [], sheets: 0, kinds: [] };
  for (const sheet of document.querySelectorAll('#whl-print > .gm-sheet')) {
    out.sheets++; out.kinds.push(sheet.dataset.kind);
    const box = sheet.getBoundingClientRect();
    if (sheet.scrollHeight > sheet.clientHeight + 1 || sheet.scrollWidth > sheet.clientWidth + 1) out.over.push(sheet.dataset.kind + ' scrolls');
    for (const el of sheet.querySelectorAll('*')) {
      const r = el.getBoundingClientRect();
      if (r.width && (r.left < box.left - 1 || r.right > box.right + 1 || r.top < box.top - 1 || r.bottom > box.bottom + 1))
        out.over.push(sheet.dataset.kind + ' ' + el.tagName + '.' + (el.getAttribute('class') || ''));
      const own = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
      if (!own) continue;
      let px = parseFloat(getComputedStyle(el).fontSize);
      const svg = el.closest('svg');
      if (svg) {
        const vb = svg.viewBox.baseVal;
        px = parseFloat(el.closest('[font-size]').getAttribute('font-size')) * svg.getBoundingClientRect().width / vb.width;
      }
      const pt = px * 0.75;
      if (pt < 7 - 0.01) out.small.push(el.textContent.trim().slice(0, 30) + ' ' + pt.toFixed(2) + 'pt');
      if (svg && svg.classList.contains('whl-sheet-svg') && pt < 9 - 0.05) out.small.push('label ' + el.textContent.trim() + ' ' + pt.toFixed(2) + 'pt');
    }
  }
  return out;
}"""


class Print(unittest.TestCase):
    CASES = (("fmt=wheel&paper=letter&orient=portrait&ink=color", ["wheel"], "letter portrait"),
             ("fmt=pointer&paper=a4&orient=landscape&ink=bw", ["wheel", "pointer"], "A4 landscape"),
             ("fmt=sign&paper=letter&orient=landscape&ink=color", ["sign"], "letter landscape"))

    def test_each_format_prints_its_pages(self):
        errors: list[str] = []
        ctx = new_context(1280, 900, lang="en")
        ctx.add_init_script("window.print = () => { window.__printed = (window.__printed || 0) + 1; };")
        try:
            for hash_, kinds, size in self.CASES:
                with self.subTest(case=hash_):
                    page = ctx.new_page()
                    watch(page, errors, "/games/prize-wheel/#" + hash_)
                    page.goto(url(PAGE["en"]) + "#lang=en&n=8&" + hash_, wait_until="load", timeout=60_000)
                    page.wait_for_selector(".whl-stage .gm-sheet", timeout=20_000)
                    self.assertIn(("1 page" if len(kinds) == 1 else f"{len(kinds)} pages"), page.locator(".gm-sheet-line").inner_text())
                    page.click(".gm-print-btn")
                    page.wait_for_function("window.__printed > 0", timeout=15_000)
                    self.assertEqual(page.evaluate("document.documentElement.getAttribute('data-print')"), "prize-wheel")
                    self.assertEqual(page.evaluate("document.getElementById('gm-page').textContent"), f"@page {{ size: {size}; margin: 0; }}")
                    page.emulate_media(media="print")
                    p = page.evaluate(PRINTED)
                    self.assertEqual(p["kinds"], kinds)
                    self.assertEqual(p["small"], [], "no words under 7 pt (the wheel's 9 pt)")
                    self.assertEqual(p["over"], [], "nothing sticks out of its sheet")
                    pdf = page.pdf(prefer_css_page_size=True, print_background=True)
                    self.assertEqual(len(re.findall(rb"/Type\s*/Page(?!s)", pdf)), len(kinds), "the PDF's pages")
                    page.emulate_media(media="screen")
                    page.evaluate("window.dispatchEvent(new Event('afterprint'))")
                    self.assertEqual(page.evaluate("[!!document.documentElement.getAttribute('data-print'), document.querySelectorAll('#whl-print > *').length, !!document.getElementById('gm-page')]"),
                                     [False, 0, False], "afterprint: the page as it was")
                    # the browser's own Print (Ctrl+P): the same pages at once
                    page.evaluate("window.dispatchEvent(new Event('beforeprint'))")
                    self.assertEqual(page.evaluate("[...document.querySelectorAll('#whl-print > .gm-sheet')].map((s) => s.dataset.kind)"), kinds)
                    page.evaluate("window.dispatchEvent(new Event('afterprint'))")
                    page.close()
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    # every wheel label as printed: its size in points, how far its box reaches from the wheel's centre and how near it
    # comes to it (getBBox: the words' own box in the drawing's units, centred on the wheel's centre and turned with
    # the label — a turn changes no distance from the centre). The rim and the hub: the core's GEOMETRY
    LABELS_ON_PAPER = """() => { const out = { small: [], outside: [], inHub: [], n: 0, lines: {} };
      const geo = window.GVWheel.GEOMETRY;
      const nearest = (lo, hi) => lo > 0 ? lo : hi < 0 ? -hi : 0;
      for (const svg of document.querySelectorAll('#whl-print .whl-sheet-svg')) {
        const k = svg.getBoundingClientRect().width / svg.viewBox.baseVal.width;
        for (const t of svg.querySelectorAll('text.whl-label')) {
          out.n++;
          const pt = parseFloat(t.getAttribute('font-size')) * k * 0.75;
          if (pt < 9 - 0.05) out.small.push(t.textContent.slice(0, 8) + ' ' + pt.toFixed(2) + 'pt');
          const b = t.getBBox();
          const far = Math.max(...[[b.x, b.y], [b.x + b.width, b.y], [b.x, b.y + b.height], [b.x + b.width, b.y + b.height]].map(([x, y]) => Math.hypot(x, y)));
          const near = Math.hypot(nearest(b.x, b.x + b.width), nearest(b.y, b.y + b.height));
          if (far > geo.r + 0.5) out.outside.push(t.textContent.slice(0, 8) + ' r=' + far.toFixed(0));
          if (near < geo.hub) out.inHub.push({ i: +t.getAttribute('data-i'), near: +near.toFixed(1) });
          out.lines[t.getAttribute('data-i')] = [...t.querySelectorAll('tspan')].map((sp) => sp.textContent);
        }
      }
      return out; }"""

    def test_other_alphabets_are_measured_on_paper(self):
        # (WHL review R6: the core's width estimate is tuned for our alphabets — these stuck out of the printed wheel)
        from urllib.parse import quote
        words = ["ЖЖЖЖЖЖЖЖЖЖЖЖЖЖЖЖЖЖЖЖЖЖЖЖЖЖЖЖ", "ŴŴŴŴŴŴŴŴŴŴŴŴŴŴŴŴŴŴŴŴŴŴŴŴŴŴŴŴ", "抽奖" * 14, "Ⅷ" * 28,
                 "Ǆ" * 28, "ѾѾѾѾ ѾѾѾѾ ѾѾѾѾ ѾѾѾѾ ѾѾѾѾ ѾѾ", "ШЩЮШЩЮШЩЮШЩЮШЩЮШЩЮШЩЮШЩЮШЩЮШ", "Candy"]
        errors: list[str] = []
        ctx = new_context(1280, 900, lang="en")
        ctx.add_init_script("window.print = () => { window.__printed = (window.__printed || 0) + 1; };")
        try:
            page = ctx.new_page()
            watch(page, errors, "/games/prize-wheel/ other alphabets")
            page.goto(url(PAGE["en"]) + "#lang=en&n=8&p=" + "," * 7 + "&t=" + ",".join(quote(w) for w in words)
                      + "&fmt=wheel&paper=a4&orient=landscape", wait_until="load", timeout=60_000)
            page.wait_for_selector(".whl-stage .gm-sheet", timeout=20_000)
            page.click(".gm-print-btn")
            page.wait_for_function("window.__printed > 0", timeout=15_000)
            page.emulate_media(media="print")
            r = page.evaluate(self.LABELS_ON_PAPER)
            self.assertEqual((r["n"], r["small"], r["outside"], r["inHub"]), (8, [], [], []),
                             "every word never past the rim, never into the hub, at 9 pt or more")
            # (V-WHL-3: words too long even at 9 pt — 28 × Ⅷ and 28 × Ǆ as Chrome draws them on Windows — ran across
            # the hub into the segment opposite, with no red line on this screen for Ǆ: on paper a label still too
            # wide for its room at 9 pt is cut short with "…" — which ones depends on the computer's fonts —, every
            # other one printed whole)
            cut = {int(i): lines for i, lines in r["lines"].items() if any("…" in ln for ln in lines)}
            self.assertNotIn(words.index("Candy"), cut)
            for i, lines in sorted(r["lines"].items()):
                with self.subTest(label=words[int(i)][:8]):
                    if int(i) not in cut:
                        self.assertTrue(words_of(lines, words[int(i)]), f"printed whole: {lines}")
                        continue
                    kept = "".join(lines).replace("…", "").replace(" ", "")
                    self.assertTrue(lines[0].endswith("…") or lines[-1].endswith("…"), f"cut at the end of a line: {lines}")
                    self.assertTrue(0 < len(kept) < len(words[int(i)].replace(" ", "")) and set(kept) <= set(words[int(i)]),
                                    f"the start of its words: {lines}")
            page.emulate_media(media="screen")
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_the_preview_ends_above_the_columns_fade(self):
        # (W-UX-3: the sticky column's preview ran 88 px under its faded bottom on a laptop; V-WHL-2: made narrower
        # than its column by that, the sheet sat at the column's left — in its middle, as Bingo's card)
        ctx = new_context(1280, 720, lang="en")
        try:
            page = ctx.new_page()
            for fmt in ("wheel", "pointer"):
                with self.subTest(fmt=fmt):
                    page.goto(url(PAGE["en"]) + f"#lang=en&n=8&fmt={fmt}", wait_until="load", timeout=60_000)
                    page.wait_for_selector(".whl-stage .gm-sheet", timeout=20_000)
                    page.evaluate("window.scrollTo(0, document.getElementById('setup').getBoundingClientRect().top + scrollY + 300)")
                    page.wait_for_timeout(300)
                    r = page.evaluate("""() => { const a = document.querySelector('.gm-aside'), cs = getComputedStyle(a);
                      const s = document.querySelector('.whl-stage .gm-sheet').getBoundingClientRect(), ar = a.getBoundingClientRect();
                      const st = document.querySelector('.whl-stage').getBoundingClientRect();
                      return { sticky: cs.position, top: ar.top, scrolled: a.scrollTop, sheet: s.bottom,
                               room: ar.top + a.clientHeight - parseFloat(cs.paddingBottom),
                               narrower: st.width - s.width, offCentre: Math.abs((s.left + s.right) / 2 - (st.left + st.right) / 2) }; }""")
                    self.assertEqual((r["sticky"], r["scrolled"]), ("sticky", 0))
                    self.assertLessEqual(r["sheet"], r["room"] + 1, f"the sheet ends above the column's faded bottom: {r}")
                    self.assertGreater(r["narrower"], 40, f"(this window makes the sheet narrower than its column: {r})")
                    self.assertLessEqual(r["offCentre"], 1, f"the sheet in the column's middle: {r}")
        finally:
            ctx.close()

    def test_without_javascript_the_sample_wheel_prints(self):
        ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, java_script_enabled=False, service_workers="block")
        try:
            page = ctx.new_page()
            page.goto(url(PAGE["es"]), wait_until="load", timeout=60_000)
            # the hero's links: the two to the script's parts hidden, the one to the sample shown (W-NOJS-1)
            hero = page.evaluate("""() => [...document.querySelectorAll('.hero-actions a')].map((a) => [a.getAttribute('href'),
              getComputedStyle(a).display !== 'none'])""")
            self.assertEqual(hero, [["#play", False], ["#setup", False], ["#sample", True]])
            self.assertTrue(page.locator("#sample .whl-sheet").is_visible())
            self.assertTrue(page.locator(".gm-nojs .gm-sample .whl-sheet").is_visible())
            self.assertIn(WORDS["games.ui.nojs_title"]["es"], page.locator(".gm-nojs-note").inner_text())
            self.assertEqual(page.locator(".gm-nojs .whl-sheet .whl-seg").count(), 8)
            self.assertFalse(page.locator(".whl-app").is_visible())
            page.emulate_media(media="print")
            shown = page.evaluate("""() => [...document.querySelectorAll('body *')].filter((e) => { const r = e.getBoundingClientRect();
              return r.width > 0 && r.height > 0 && !e.closest('.gm-sample'); }).map((e) => e.tagName).filter((t) => !['MAIN', 'DIV'].includes(t))""")
            self.assertEqual(shown, [], "on paper: the sample wheel alone")
            pdf = page.pdf(prefer_css_page_size=True, print_background=True)
            self.assertEqual(len(re.findall(rb"/Type\s*/Page(?!s)", pdf)), 1)
        finally:
            ctx.close()


class NoScript(unittest.TestCase):
    def test_the_notice_when_the_script_never_arrived(self):
        # (W-OFF-1: a cached page without its prize-wheel.js gave "prizeWheel is not defined" and a burst of Alpine
        # errors: the component now waits for its script — x-ignore — and the page's notice shows)
        ctx = new_context(1280, 900, lang="en")
        errors: list[str] = []
        try:
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e).splitlines()[0][:200]))
            page.on("console", lambda m: errors.append(m.text[:200]) if m.type == "error" and "Failed to load resource" not in m.text else None)
            page.route(re.compile(r".*/assets/js/prize-wheel\.js(\?.*)?$"), lambda r: r.abort())
            page.goto(url(PAGE["en"]), wait_until="load", timeout=60_000)
            page.wait_for_function("window.Alpine && document.querySelector('.whl-alert-load') && getComputedStyle(document.querySelector('.whl-alert-load')).display !== 'none'",
                                   timeout=10_000)
            self.assertFalse(page.locator(".whl-app").is_visible())
            self.assertIn(WORDS["games.ui.broken_title"]["en"], page.locator(".whl-alert-load").inner_text())
            page.wait_for_timeout(200)
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Phone(unittest.TestCase):
    def test_a_small_phone_at_large_text(self):
        problems = []
        for lang in ("en", "es"):
            ctx = new_context(320, 800, lang=lang, prefs={"text": 150})
            errors: list[str] = []
            try:
                page = ctx.new_page()
                watch(page, errors, f"/{PAGE[lang]} 320px")
                page.goto(url(PAGE[lang]), wait_until="load", timeout=60_000)
                page.wait_for_selector(".whl-play .whl-svg .whl-seg", timeout=20_000)
                page.wait_for_timeout(300)
                s = page.evaluate(SIDEWAYS)
                if s["moved"] > 0 or s["scrollWidth"] > s["width"]:
                    problems.append(f"{lang}: scrolls {s['moved']}px sideways: {s['wide']}")
                small = page.evaluate("""() => { const svg = document.querySelector('.whl-play .whl-svg'), k = svg.getBoundingClientRect().width / 1000;
                  return [...svg.querySelectorAll('text.whl-label')].map((t) => ({ t: t.textContent, px: parseFloat(t.getAttribute('font-size')) * k }))
                    .filter((x) => x.px < 9 - 0.05); }""")
                if small:
                    problems.append(f"{lang}: prizes under 9 px: {small}")
                if errors:
                    problems.append(f"{lang}: {errors}")
            finally:
                ctx.close()
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
