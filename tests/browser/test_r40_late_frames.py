"""Round 40 · the games' focus moves and previews when the animation frames come late (tests/browser/__init__.py says
how to run these; the site server, the browser and the helpers are test_site_in_browser.py's). Alpine's x-show shows or
hides an element in the next animation frame, while $nextTick runs as a timer: on a phone's 60 Hz screen the timer
often comes first, and headless Chrome hides that most of the time (the full suites of round 40: the Raffle's Roll
check lost the focus once in about 19 runs). Here every frame comes LATE_MS late (an init script in the page's own
world — the browser driver's waits run in a world of their own, untouched), so the timer always comes first:

  * Raffle   — Enter on Claimed hands the focus on to Draw (it fell to the page: raffle.js refocus saw Claimed still
               there); Start over by keys puts the focus on "Keep it" (it stayed on Start over, and a second Enter
               asked again) and Escape gives it back; presentation mode opens with the focus on its Draw button (a
               focus() before the view showed was lost), and Enter on its Claimed hands the focus on to Draw inside
               the view. "Add a prize" by keys on an empty list: the new name box gets the focus once the list shows,
               and the words typed go there — one prize, named as typed (the Code check of round 40, on the Linux
               runner: the keys went to "Add a prize", and its Space added a second prize).
  * Builders — Bingo, Word Search, Crossword, Missing Titles and the Prize Wheel: after a change, Start over by keys
               puts the focus on "Keep my settings" and Escape gives it back to Start over; the Prize Wheel's "Start
               the count over" likewise (its No, then the button, shown again). GVGamesUI.focusShown (bingo.js: its
               own focusShown) waits for Alpine's tick and the frame. Two buttons that hide themselves when used by
               keys hand the focus on, never to the page: the Prize Wheel's "Spin again" (to Spin, while the wheel
               turns and after; a second Enter spins) and Bingo's Reset under "Choose squares yourself" (to the search
               box beside it).
  * Previews — the Prize Wheel's sheet fits the sticky column in the very frame a 2-page format shows the pager above
               it (it ran 58 px under the column's faded bottom in that frame); the Crossword's sheet, back from too
               few clues (every topic off, then one on), is fitted as a draw with the stage on the screen fits it
               (drawn into the hidden stage, nothing was measured: clue lists that measure wider ran off the sheet);
               Missing Titles' "Getting the sheets ready…" is on the screen before its first pages are made.

The module takes about 20 s on a Windows PC (one browser, one site server: test_site_in_browser.py's).
"""
from __future__ import annotations

import json
import unittest

from browser.test_site_in_browser import S, answered, new_context, setUpModule, tearDownModule, url  # noqa: F401

LATE_MS = 40
# every animation frame of the page's own scripts (Alpine's x-show, the games') LATE_MS late: the frame comes LATE_MS
# after the first callback asks for it, and every callback asked for meanwhile runs in it, in order — as in a frame on
# time, where what two scripts ask for in one task is one frame (a timer of each of its own had split them, now and
# then, over two frames: the Prize Wheel's check of its preview, 1 run in about 20); cancelAnimationFrame still works
LATE = """((late) => {
  const raf = window.requestAnimationFrame.bind(window), caf = window.cancelAnimationFrame.bind(window);
  const where = new Map(); let open = null, n = 0;
  window.requestAnimationFrame = (cb) => {
    const id = 1e6 + ++n;
    if (!open) {
      const b = open = new Map();
      setTimeout(() => { if (open === b) open = null;
        raf((ts) => { b.forEach((f, k) => { where.delete(k); try { f(ts); } catch (e) { setTimeout(() => { throw e; }); } }); }); }, late);
    }
    open.set(id, cb); where.set(id, open); return id; };
  window.cancelAnimationFrame = (id) => { const b = where.get(id); if (!b) { caf(id); return; } b.delete(id); where.delete(id); };
  window.__late = late;
})(%d);""" % LATE_MS
APP = "Alpine.$data(document.querySelector(%s))"
FOCUS_ON = "(sel) => { const e = document.querySelector(sel); return !!e && document.activeElement === e; }"
WHERE = """() => { const a = document.activeElement; return a === document.body ? 'BODY' :
  (a.getAttribute('x-ref') || a.className || a.tagName) + (a.closest('.rfl-present') ? ' (in the view)' : ''); }"""


def opened(ctx, path: str, app: str, errors: list):
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(f"/{path.split('#')[0]}: {str(e).splitlines()[0][:200]}"))
    answered(page.goto(url(path), wait_until="load", timeout=60_000), path)
    page.wait_for_function(f"() => !!(window.Alpine && document.querySelector({json.dumps(app)}))", timeout=20_000)
    return page


class Raffle(unittest.TestCase):
    def test_claimed_start_over_and_presentation_keep_the_focus(self):
        ctx = new_context(1280, 900)
        ctx.add_init_script(LATE)
        ctx.add_init_script("(s => { try { if (localStorage.getItem('gv-games:raffle') === null) localStorage.setItem('gv-games:raffle', s); } catch (e) {} })(%s);"
                            % json.dumps(json.dumps({"v": 1, "draws": [], "setup": {
                                "ranges": "1-300", "out": "", "show": {"mode": "plain", "digits": 3, "prefix": "A-"},
                                "prizes": [{"name": "Candy", "qty": 5}], "order": "top"}})))
        errors: list[str] = []
        app = APP % json.dumps(".rfl-app")
        try:
            page = opened(ctx, "games/raffle/", ".rfl-app", errors)
            self.assertEqual(page.evaluate("window.__late"), LATE_MS)
            page.wait_for_function(f"() => !!{app}.st && {app}.st.ready === true", timeout=20_000)
            # a number drawn (by keys), then Enter on Claimed: the focus goes on to Draw — and stays there once the
            # late frame has hidden Claimed
            page.focus(".rfl-draw .rfl-draw-btn")
            page.keyboard.press("Enter")
            page.wait_for_function(f"() => {app}.st.drawn === 1 && {app}.busy === false", timeout=8_000)
            page.locator(".rfl-draw .rfl-claim").wait_for(state="visible", timeout=5_000)
            page.focus(".rfl-draw .rfl-claim")
            page.keyboard.press("Enter")
            page.locator(".rfl-draw .rfl-claim").wait_for(state="hidden", timeout=5_000)
            page.wait_for_timeout(3 * LATE_MS)
            self.assertEqual(page.evaluate(WHERE), "drawBtn", "Enter on Claimed: the focus on Draw, never the page")
            self.assertEqual(page.evaluate(f"() => {app}.rowsView[0].s"), "c")
            # Start over by keys: the focus on "Keep it" once the question shows; Escape gives it back
            page.focus(".rfl-over")
            page.keyboard.press("Enter")
            page.wait_for_function(FOCUS_ON, arg=".rfl-over-no", timeout=3_000)
            page.keyboard.press("Escape")
            page.locator(".rfl-confirm").wait_for(state="hidden", timeout=5_000)
            page.wait_for_function(FOCUS_ON, arg=".rfl-over", timeout=3_000)
            self.assertEqual(page.evaluate(f"() => {app}.st.drawn"), 1, "Escape keeps the drawing")
            # presentation mode: the focus on its Draw button once the view shows; Space draws, Enter on its Claimed
            # hands the focus on to its Draw, inside the view
            page.click("[x-ref=presentBtn]")
            page.locator(".rfl-present").wait_for(state="visible", timeout=5_000)
            page.wait_for_function(FOCUS_ON, arg=".rfl-present [x-ref=pDraw]", timeout=3_000)
            page.keyboard.press("Space")
            page.wait_for_function(f"() => {app}.st.drawn === 2 && {app}.busy === false", timeout=8_000)
            page.locator(".rfl-present [x-ref=pClaim]").wait_for(state="visible", timeout=5_000)
            page.focus(".rfl-present [x-ref=pClaim]")
            page.keyboard.press("Enter")
            page.locator(".rfl-present [x-ref=pClaim]").wait_for(state="hidden", timeout=5_000)
            page.wait_for_timeout(3 * LATE_MS)
            self.assertEqual(page.evaluate(WHERE), "pDraw (in the view)", "Enter on Claimed: the focus on the view's Draw")
            page.keyboard.press("Escape")
            page.locator(".rfl-present").wait_for(state="hidden", timeout=5_000)
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_the_first_prize_by_keys_takes_the_words_typed(self):
        # (the Code check of round 40, on the Linux runner: the first prize shows the list, a frame after Alpine's tick
        # — the focus() at the tick found its name box hidden, the keys went to "Add a prize", and its Space added a
        # second prize)
        ctx = new_context(1280, 900)
        ctx.add_init_script(LATE)
        errors: list[str] = []
        app = APP % json.dumps(".rfl-app")
        try:
            page = opened(ctx, "games/raffle/", ".rfl-app", errors)
            page.wait_for_function(f"() => !!{app}.st && 'ready' in {app}.st && {app}.broken === false", timeout=20_000)
            self.assertEqual(page.evaluate(f"() => {app}.s.prizes.length"), 0, "a fresh page: no prize yet")
            page.focus("#rfl-add")
            page.keyboard.press("Enter")
            page.wait_for_function(FOCUS_ON, arg=".rfl-prize-name input", timeout=3_000)
            page.keyboard.type("Big Book")
            page.wait_for_timeout(3 * LATE_MS)
            self.assertEqual(page.evaluate(f"() => {app}.s.prizes.map((p) => p.name)"), ["Big Book"], "one prize, named as typed")
            self.assertEqual(errors, [])
        finally:
            ctx.close()


# the builders: [page, its app, how a setting is changed (a title typed, or the wheel's 4 prizes)]
BUILDERS = (("games/bingo/", ".bgo-app", "#bgo-title"),
            ("games/word-search/", ".wds-app", "#wds-title"),
            ("games/crossword/", ".xw-app", "#xw-title"),
            ("games/missing-titles/", ".mtl-app", "#mtl-title"),
            ("games/prize-wheel/", ".whl-app", ".gm-seg button:has-text('4')"))


class Builders(unittest.TestCase):
    def test_start_over_by_keys_focuses_the_question(self):
        for path, app_sel, change in BUILDERS:
            with self.subTest(page=path):
                ctx = new_context(1280, 900)
                ctx.add_init_script(LATE)
                errors: list[str] = []
                app = APP % json.dumps(app_sel)
                try:
                    page = opened(ctx, path, app_sel, errors)
                    page.wait_for_function(f"() => typeof {app}.isFresh === 'function'", timeout=20_000)
                    page.wait_for_timeout(300)          # (the builder's first sheets drawn)
                    if change.startswith("#"):
                        page.fill(change, "Spring Workshop")
                    else:
                        page.click(change)
                    page.wait_for_function(f"() => !{app}.isFresh()", timeout=5_000)
                    over, no = f"{app_sel} [x-ref=overBtn]", f"{app_sel} [x-ref=overNo]"
                    page.focus(over)
                    page.keyboard.press("Enter")
                    page.wait_for_function(FOCUS_ON, arg=no, timeout=3_000)
                    page.keyboard.press("Escape")
                    page.locator(no).wait_for(state="hidden", timeout=5_000)
                    page.wait_for_function(FOCUS_ON, arg=over, timeout=3_000)
                    self.assertFalse(page.evaluate(f"() => {app}.isFresh()"), "Escape keeps the settings")
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()

    def test_the_wheel_count_question_by_keys(self):
        ctx = new_context(1280, 900)
        ctx.add_init_script(LATE)
        errors: list[str] = []
        try:
            page = opened(ctx, "games/prize-wheel/", ".whl-app", errors)
            page.wait_for_selector(".whl-play .whl-svg .whl-seg", timeout=20_000)
            page.click(".whl-spin-btn")
            page.wait_for_function("document.querySelectorAll('.whl-last li').length === 1", timeout=10_000)
            page.locator(".whl-clear").wait_for(state="visible", timeout=5_000)
            page.focus(".whl-clear")
            page.keyboard.press("Enter")
            page.wait_for_function(FOCUS_ON, arg=".whl-clear-no", timeout=3_000)
            page.keyboard.press("Escape")
            page.wait_for_function(FOCUS_ON, arg=".whl-clear", timeout=3_000)
            self.assertFalse(page.locator(".whl-clear-ask").is_visible())
            self.assertEqual(page.evaluate("document.querySelectorAll('.whl-last li').length"), 1, "kept")
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_spin_again_by_keys_hands_the_focus_to_spin(self):
        # ("Spin again" hides while the wheel turns: the focus on it fell to the page, and a second Enter did nothing)
        ctx = new_context(1280, 900)
        ctx.add_init_script(LATE)
        errors: list[str] = []
        app = APP % json.dumps(".whl-app")
        try:
            page = opened(ctx, "games/prize-wheel/", ".whl-app", errors)
            page.wait_for_selector(".whl-play .whl-svg .whl-seg", timeout=20_000)
            page.click(".whl-spin-btn")                  # (reduced motion: the result at once)
            page.locator(".whl-again").wait_for(state="visible", timeout=5_000)
            page.emulate_media(reduced_motion="no-preference")       # the wheel turns from now on
            page.focus(".whl-again")
            page.keyboard.press("Enter")
            page.wait_for_function(f"() => {app}.spinning === true", timeout=3_000)
            page.locator(".whl-again").wait_for(state="hidden", timeout=5_000)
            page.wait_for_timeout(3 * LATE_MS)
            self.assertEqual(page.evaluate(WHERE), "spinBtn", "while it turns: the focus on Spin, never the page")
            page.wait_for_function(f"() => {app}.spinning === false", timeout=10_000)
            page.locator(".whl-again").wait_for(state="visible", timeout=5_000)
            self.assertEqual(page.evaluate(WHERE), "spinBtn", "the spin done: still on Spin")
            page.keyboard.press("Enter")
            self.assertTrue(page.evaluate(f"() => {app}.spinning"), "a second Enter spins again")
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_bingo_reset_by_keys_hands_the_focus_to_the_search(self):
        # ("Choose squares yourself": Reset hides itself once nothing is picked, and the focus on it fell to the page,
        # in the middle of the long list)
        ctx = new_context(1280, 900)
        ctx.add_init_script(LATE)
        errors: list[str] = []
        app = APP % json.dumps(".bgo-app")
        try:
            page = opened(ctx, "games/bingo/", ".bgo-app", errors)
            page.wait_for_selector(".bgo-stage .bgo-card", timeout=20_000)
            page.click("summary.bgo-pick-sum")
            page.locator("details.bgo-pick-group > summary").first.click()
            box = page.locator(".bgo-pick-row .bgo-pick-use input").first
            box.wait_for(state="visible", timeout=5_000)
            box.focus()
            page.keyboard.press("Space")
            page.wait_for_function(f"() => {app}.handCount() === 1", timeout=3_000)
            reset = page.locator(".bgo-pick-tools button")
            reset.wait_for(state="visible", timeout=5_000)
            reset.focus()
            page.keyboard.press("Enter")
            page.wait_for_function(f"() => {app}.handCount() === 0", timeout=3_000)
            reset.wait_for(state="hidden", timeout=5_000)
            page.wait_for_function(FOCUS_ON, arg="#bgo-pick-q", timeout=3_000)
            self.assertEqual(errors, [])
        finally:
            ctx.close()


# the Prize Wheel's sheet, against the sticky preview column's room, measured in the frame in which the pager shows
# (a ResizeObserver: after that frame's animation-frame callbacks and its layout, before it is painted)
PAGER_FRAME = """() => { window.__over = null; const pager = document.querySelector('.whl-app .gm-pager'), a = pager.closest('.gm-aside');
  const ro = new ResizeObserver(() => { if (!pager.getClientRects().length) return; ro.disconnect();
    const cs = getComputedStyle(a), s = document.querySelector('.whl-stage .gm-sheet').getBoundingClientRect(), r = a.getBoundingClientRect();
    window.__over = Math.round(s.bottom - (r.top + a.clientHeight - parseFloat(cs.paddingBottom))); });
  ro.observe(pager); }"""
# the Crossword's clue lists measuring wider than the core's estimate (a device's other fonts, a minimum font size):
# what settle() in crossword.js is there for
WIDE = ".gm-stage .xw-clue { font-size: calc(var(--clue) * 1.5) !important; letter-spacing: .08em; }"
XW_SHEET = """() => { const a = document.querySelector('.xw-app .gm-stage .xw-sheet'), b = a && a.querySelector('.xw-body');
  return a ? [a.style.getPropertyValue('--clue'), a.style.getPropertyValue('--cell'), a.getAttribute('data-plan-pt'),
              b.scrollHeight - b.clientHeight] : null; }"""
# Missing Titles' "Print or save as PDF": whether "Getting the sheets ready…" is on the screen when the first pages are
# made (window.print stubbed: nothing opens)
MTL_WATCH = """() => { const c = Alpine.$data(document.querySelector('.mtl-app')), busy = document.querySelector('.mtl-app .gm-busy');
  window.__seen = []; window.print = () => { window.__seen.push(['print', busy.offsetHeight > 0]); };
  const start = c.fillStart; c.fillStart = function () { window.__seen.push(['fillStart', busy.offsetHeight > 0]); return start.apply(this, arguments); }; }"""


class Previews(unittest.TestCase):
    def test_the_wheel_sheet_fits_in_the_frame_the_pager_shows(self):
        # (a 2-page format shows the pager above the sheet: the sheet was measured again at Alpine's tick, before the
        # pager was there, and the frame that showed it ran the sheet 58 px under the column's faded bottom)
        ctx = new_context(1280, 720)
        ctx.add_init_script(LATE)
        errors: list[str] = []
        try:
            page = opened(ctx, "games/prize-wheel/#lang=en&n=8&fmt=wheel", ".whl-app", errors)
            page.wait_for_selector(".whl-stage .gm-sheet", timeout=20_000)
            self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.whl-app .gm-aside')).position"), "sticky")
            page.evaluate("window.scrollTo(0, document.getElementById('setup').getBoundingClientRect().top + scrollY + 300)")
            page.wait_for_timeout(400)
            fmt = page.locator("[aria-labelledby=whl-fmt-l] button")
            for _ in range(3):
                page.evaluate(PAGER_FRAME)
                fmt.nth(1).click()                       # Wheel + pointer: two pages
                page.wait_for_function("() => window.__over !== null", timeout=5_000)
                self.assertLessEqual(page.evaluate("window.__over"), 1, "the frame that shows the pager: the sheet above the fade")
                fmt.nth(0).click()                       # back to one page
                page.locator(".whl-app .gm-pager").wait_for(state="hidden", timeout=5_000)
                page.wait_for_timeout(5 * LATE_MS)
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_the_crossword_back_from_too_few_clues_is_fitted(self):
        # (the stage shows a frame after the draw that was asked for with the change: drawn into the hidden stage, the
        # sheet was never fitted — its clues ran off it where they measure wider)
        ctx = new_context(1280, 900)
        ctx.add_init_script(LATE)
        ctx.add_init_script("document.addEventListener('DOMContentLoaded', () => { const s = document.createElement('style'); "
                            "s.textContent = %s; document.head.appendChild(s); });" % json.dumps(WIDE))
        errors: list[str] = []
        app = APP % json.dumps(".xw-app")
        try:
            page = opened(ctx, "games/crossword/#lang=en&level=medium&code=K7Q2", ".xw-app", errors)
            page.wait_for_selector(".xw-app .gm-stage .xw-sheet", timeout=20_000)
            themes = page.evaluate("JSON.parse(document.getElementById('xw-data').textContent).themes")
            page.evaluate("(h) => { location.hash = h; }", "#lang=en&level=medium&code=K7Q2&off=" + ",".join(themes))
            page.locator(".xw-app .gm-short").wait_for(state="visible", timeout=5_000)       # every topic off: too few
            page.locator("[aria-labelledby=xw-themes-l] button").first.click()               # one back on: enough
            page.locator(".xw-app .gm-stage").wait_for(state="visible", timeout=5_000)
            page.wait_for_timeout(10 * LATE_MS)
            shown = page.evaluate(XW_SHEET)
            page.evaluate(f"() => {app}.draw()")                    # the same sheet, drawn with the stage on the screen
            self.assertEqual(shown, page.evaluate(XW_SHEET), "the preview's sheet fitted: --clue, --cell, the planned size, what sticks out")
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_missing_titles_says_getting_ready_before_the_pages(self):
        # (the frame asked for "for the line to show" came before x-show's: a slice of pages was made before it showed)
        ctx = new_context(1280, 900)
        ctx.add_init_script(LATE)
        errors: list[str] = []
        try:
            page = opened(ctx, "games/missing-titles/#code=K7Q2&level=medium&count=24&sheets=6", ".mtl-app", errors)
            page.wait_for_selector(".mtl-app .gm-stage .gm-sheet", timeout=20_000)
            page.wait_for_timeout(300)
            page.evaluate(MTL_WATCH)
            page.click(".mtl-app .gm-print-btn")
            page.wait_for_function("() => window.__seen.some((x) => x[0] === 'print')", timeout=30_000)
            seen = page.evaluate("window.__seen")
            self.assertEqual(seen[0], ["fillStart", True], "the line on the screen when the first pages are made")
            self.assertEqual(errors, [])
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
