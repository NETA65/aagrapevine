"""Round 40 · the Raffle number picker (/games/raffle/ and /es/games/raffle/ — Committee › Games) in a real browser
(tests/browser/__init__.py says how to run these; the site server, the browser and the helpers are
test_site_in_browser.py's; tests/test_r40_raffle.py has the core's checks in Node and the built pages'). The page:
src/pages/games-raffle.njk; the screen: src/assets/js/raffle.js (Alpine raffleApp); the logic:
src/assets/js/raffle-core.js (window.GVRaffle).

  * Drawing      — the English page at 1440px: the boxes checked as they are typed (each mistake said with its line, its
                   "Show" button selecting the very piece in its box; a left-out number not on the badges said; Draw
                   waiting), then fixed: the live count; prizes added (Add a prize, Quick add, How many +), bottom to top
                   (the order line); Draw (the number from the pool, never a left-out one, its prize, "Waiting", said by
                   the live region, the setup locked), Not here — draw again (that number out, a new one for the same
                   prize), Draw while one waits (it is claimed), Claimed, Undo last step by step; a reload keeps it all
                   (the history, the stage, the boxes, the prizes — "Your drawing is back"); Start over asks (Escape
                   keeps it), clears the numbers drawn and keeps the setup, or clears everything. No script or console
                   error.
  * Roll         — without reduced motion: the number is kept the moment Draw is pressed, its digits roll (several
                   different faces, hidden from screen readers meanwhile) and settle in 1.5–3 s on the kept number;
                   the focused Draw button keeps the focus through the roll (aria-disabled, not disabled) and a press
                   meanwhile does nothing; a reload in the middle of a roll keeps that number; a second tab's draw
                   made during this tab's roll is taken up when the roll ends (never written over by this tab's next
                   step); Enter on Claimed hands the focus on to Draw.
  * Twice        — with reduced motion (no roll): a double click, a double tap and Space pressed twice in presentation
                   mode each draw ONE number (the first is never closed as claimed unseen); a box edited just before
                   Draw is read first (the drawing is the setup on the screen).
  * Presentation — presentation mode: the view over everything with the focus on its Draw button, the screen kept on
                   (wake lock asked, released on leaving); Space draws exactly one number (also while the focus is on
                   Undo: Space is the Draw key), said by the view's own live region (the site's is outside the full
                   screen); Enter presses the focused button (Enter on Claimed: the focus on to Draw, inside the view);
                   Esc leaves and the focus comes back — every time, with Esc, Enter or a click on Leave, out of the
                   real full screen; with relaxed spacing at 320px (130 and 150 % text) and on a 1920 × 1080 TV, no
                   part of the view over another and the number in sight.
  * Results      — the Spanish page in the dark theme: "Download the results (CSV)" saves sorteo-resultados-….csv —
                   UTF-8 with a BOM, the Spanish header, a row a draw, "Libro de La Viña" and Ñ intact, a formula-like
                   prize neutralized with a ' —; "Copy the results" puts the same draws on the clipboard as text; the
                   number and its prize at 4.5:1 or more on the stage; the browser's own Print shows the list alone,
                   under the title and the drawing's day ("No numbers drawn yet" before the first; the no-JavaScript
                   note without JavaScript — never a blank sheet).
  * Memory       — a kept drawing of another version of the page: said, the page fresh, and the kept one not written
                   over until something changes; a second tab's draw taken up, a value of another version it wrote left
                   alone (this tab's drawing stays, nothing written over it); a pasted paragraph with no space said in
                   40 characters ("Show" still selects all of it); "1 - 150,201 - 260" read as the list it is, "1-2,500"
                   asked; storage FULL: the out-of-date drawing never comes back on a reload (the next visit says it
                   was lost), and the page never says both "a reload loses nothing" and "not keeping it"; one number
                   drawn and one prize said in the singular (EN and ES).
  * Offline      — opened once with a connection (the service worker allowed), then no network: the page opens from the
                   worker's copy with every script, and a drawing works.
  * Phone        — a phone (390 × 844) and a tablet (768 × 1024), by touch and by keys, with and without the browser's
                   scroll anchoring (Safari has none), with and without reduced motion: the first number drawn moves
                   the drawing's card above the setup, and the number is in sight; the Undo of it moves the card back,
                   and the Draw button is in sight (with the focus); so is the focused Start over button after Start
                   over. (Claimed, gone once pressed, hands the focus on to Draw: Roll, Presentation.)
  * SmallPhone   — a 320px phone at 150 % text (and with relaxed spacing), both languages: the setup with mistakes and
                   three prizes, a drawing of 30 numbers with every prize given, and presentation mode never scroll
                   sideways, and no button's, label's or heading's word breaks in two; the history's rows each laid out
                   on their own (number, status, prize, time) with nothing hidden off to the side of its box.

The module takes about a minute on a Windows PC (one browser, one site server: test_site_in_browser.py's).
"""
from __future__ import annotations

import csv
import io
import json
import re
import time
import unittest
from pathlib import Path
from urllib.parse import urlsplit

from browser.test_r38_large_text import SPLIT_WORDS
from browser.test_site_in_browser import (IN_CACHE, S, SCRIPT_FAILS, SIDEWAYS, WORKER_READY, answered,  # noqa: F401
                                          contrast, new_context, setUpModule, tearDownModule, url, worker_rewritten)

ROOT = Path(__file__).resolve().parents[2]
WORDS = {k: v for f in ("raffle.json", "games.json") for k, v in
         json.loads((ROOT / "src" / "_i18n" / f).read_text(encoding="utf-8")).items()}
LOCAL = re.compile(r"^https?://127\.0\.0\.1[:/]")
KEY = "gv-games:raffle"
APP = "Alpine.$data(document.querySelector('.rfl-app'))"
READY = f"() => !!(window.Alpine && document.querySelector('.rfl-app') && {APP} && {APP}.st && 'ready' in {APP}.st)"
# (busy: a draw being shown — its roll, or a short hold with reduced motion, when Draw / Not here / Undo do nothing)
IDLE = f"() => {APP}.busy === false"
STORED = f"() => {{ try {{ return JSON.parse(localStorage.getItem('{KEY}')); }} catch (e) {{ return null; }} }}"
ROWS = """() => [...document.querySelectorAll('.rfl-table tbody tr')].map((tr) => [...tr.cells].map((c) => c.textContent.trim()))"""
# where the focus is once the button [scope, its words] has gone (Claimed hides itself when pressed): [the focused
# element's words — "BODY" for the page itself —, whether it is inside presentation mode's view]
FOCUS_AFTER = """async ([scope, word]) => { const find = () => [...document.querySelectorAll(scope + ' button')].find((b) => b.textContent.trim() === word);
  for (let i = 0; i < 120; i++) { const b = find(); if (!b || b.offsetParent === null) break; await new Promise((r) => requestAnimationFrame(r)); }
  await new Promise((r) => setTimeout(r, 50));
  const a = document.activeElement; return [a === document.body ? 'BODY' : a.textContent.trim(), !!a.closest('.rfl-present')]; }"""


def w(key: str, lang: str) -> str:
    return WORDS[key][lang]


def pre(lang: str) -> str:
    return "es/" if lang == "es" else ""


def watch(page, errors: list, where: str) -> None:
    """Script errors and console errors of this page go into `errors` (a request to another site, which never resolves
    here, is not counted)."""
    page.on("pageerror", lambda e: errors.append(f"{where}: {str(e).splitlines()[0][:200]}"))

    def console(msg):
        if msg.type != "error":
            return
        loc = (msg.location or {}).get("url") or ""
        if msg.text.startswith("Failed to load resource") and loc and not LOCAL.match(loc):
            return
        errors.append(f"{where}: console: {msg.text.splitlines()[0][:200]}")
    page.on("console", console)


def seed(ctx, state: dict) -> None:
    """The browser's memory of the raffle before the page starts — only where it has none yet (a reload keeps what the
    page wrote since)."""
    ctx.add_init_script("(s => { try { if (localStorage.getItem(%s) === null) localStorage.setItem(%s, s); } catch (e) {} })(%s);"
                        % (json.dumps(KEY), json.dumps(KEY), json.dumps(json.dumps(state))))


def setup(ranges="1-150, 201-260, 300", out="", prizes=None, order="top", show=None) -> dict:
    return {"ranges": ranges, "out": out, "show": show or {"mode": "plain", "digits": 3, "prefix": "A-"},
            "prizes": prizes or [], "order": order}


def opened(ctx, path: str, errors: list | None = None):
    page = ctx.new_page()
    if errors is not None:
        watch(page, errors, "/" + path)
    answered(page.goto(url(path), wait_until="load", timeout=60_000), path)
    page.wait_for_function(READY, timeout=20_000)
    return page


def stage(page) -> str:
    return page.locator(".rfl-num").inner_text().strip()


def drawn(page) -> int:
    return page.evaluate(f"() => {APP}.st.drawn")


# ------------------------------------------------------------------------------------------------ the drawing
class Drawing(unittest.TestCase):
    def test_setup_draw_not_here_claimed_undo_reload_start_over(self):
        L = "en"
        ctx = new_context(1440, 900, lang=L)
        errors: list[str] = []
        try:
            page = opened(ctx, "games/raffle/", errors)
            self.assertFalse(page.locator(".rfl-alert-load").is_visible())
            self.assertFalse(page.locator(".rfl-app .gm-alert").is_visible())
            self.assertTrue(page.locator(".rfl-draw .btn-primary").is_disabled(), "nothing to draw from yet")
            # mistakes, each said with its line, and "Show" selects the piece in its box
            page.fill("#rfl-ranges", "1-150, 201-260, 300, 1.000\n7-")
            page.fill("#rfl-out", "13, 40-45, 999")
            page.wait_for_function("() => document.querySelectorAll('.rfl-msg').length === 3", timeout=5_000)
            msgs = page.locator(".rfl-msg .rfl-msg-t").all_inner_texts()
            self.assertEqual(msgs, ["“1.000” (line 1): numbers only — no dots, # or other signs.",
                                    "“7-” (line 2): a range needs a last number.",
                                    "Leave out — “999” is not on the badges."])
            self.assertEqual(page.locator("#rfl-count").inner_text(), w("raffle.ui.count_bad", L))
            self.assertEqual(page.get_attribute("#rfl-ranges", "aria-invalid"), "true")
            self.assertTrue(page.locator(".rfl-draw .btn-primary").is_disabled(), "a mistake: the drawing waits")
            page.locator(".rfl-msg", has_text="1.000").get_by_role("button").click()
            sel = page.evaluate("() => { const b = document.getElementById('rfl-ranges'); return [document.activeElement.id, b.value.slice(b.selectionStart, b.selectionEnd)]; }")
            self.assertEqual(sel, ["rfl-ranges", "1.000"])
            # fixed: the live count (211 on the badges, 13 and 40–45 left out)
            page.fill("#rfl-ranges", "1-150, 201-260, 300")
            page.wait_for_function("() => document.getElementById('rfl-count').textContent.trim() === '204 numbers in the drawing'", timeout=5_000)
            self.assertEqual(page.locator(".rfl-count-detail").inner_text(), "211 on the badges · 7 left out")
            self.assertIsNone(page.get_attribute("#rfl-ranges", "aria-invalid"))
            # the prizes: one typed, one from Quick add with three of it, the grand prize last
            page.get_by_role("button", name=w("raffle.add_prize", L)).click()
            # (the first prize shows the list in the next frame, and its name box gets the focus then: typed into once
            # it has it, as a person would. Typed at once, the keys went to "Add a prize", and its Space added a second
            # prize — the Code check of round 40, on the Linux runner)
            page.wait_for_function("() => !!document.activeElement && document.activeElement.matches('.rfl-prize-name input')", timeout=5_000)
            page.keyboard.type("Big Book")
            page.locator(".rfl-setup .gm-chips .chip", has_text="Candy").click()
            plus = page.get_by_role("button", name=f"{w('games.ui.more', L)}: Candy")
            plus.click()
            plus.click()
            page.get_by_role("button", name=w("raffle.order_bottom", L)).click()
            page.wait_for_function("() => (document.querySelector('.rfl-order-line') || {}).textContent === 'Drawn in this order: Candy ×3 → Big Book'", timeout=5_000)
            self.assertEqual(page.evaluate(f"() => {APP}.s.prizes.map((p) => [p.name, p.qty])"), [["Big Book", 1], ["Candy", 3]])
            pool = set(range(1, 151)) | set(range(201, 261)) | {300}
            left_out = {13, *range(40, 46)}
            # Draw: a number of the pool (never a left-out one), its prize, Waiting; said aloud; the setup locked
            page.locator(".rfl-draw .rfl-draw-btn").click()
            page.wait_for_function(IDLE)
            first = int(stage(page))
            self.assertIn(first, pool - left_out)
            self.assertEqual(page.locator(".rfl-for").inner_text(), "For: Candy (1 of 3)")
            self.assertEqual(page.locator(".rfl-state").inner_text().strip(), "Waiting")
            page.wait_for_function("(n) => (document.querySelector('[data-gv-live]') || {}).textContent === 'Number ' + n + '. For: Candy (1 of 3)'",
                                   arg=str(first), timeout=5_000)
            self.assertTrue(page.locator("#rfl-ranges").is_disabled(), "the setup is locked while a drawing is under way")
            self.assertTrue(page.locator(".rfl-locked").is_visible())
            # Not here — draw again: that number out for good, a new number for the same prize
            page.get_by_role("button", name=w("raffle.not_here", L)).first.click()
            page.wait_for_function(IDLE)
            second = int(stage(page))
            self.assertNotEqual(second, first)
            rows = page.evaluate(ROWS)
            self.assertEqual([(r[0], r[1], r[2], r[4]) for r in rows],
                             [("2", str(second), "Candy (1 of 3)", "Waiting"), ("1", str(first), "Candy (1 of 3)", "Not here")])
            self.assertRegex(rows[0][3], r"^\d{1,2}:\d{2}\s?[AP]M$")
            # Draw while one waits: that one is claimed; the new one is for the next prize
            page.locator(".rfl-draw .rfl-draw-btn").click()
            page.wait_for_function(IDLE)
            third = int(stage(page))
            self.assertEqual([r[4] for r in page.evaluate(ROWS)], ["Waiting", "Claimed", "Not here"])
            self.assertEqual(page.locator(".rfl-for").inner_text(), "For: Candy (2 of 3)")
            page.get_by_role("button", name=w("raffle.claimed", L)).first.click()
            self.assertEqual([r[4] for r in page.evaluate(ROWS)], ["Claimed", "Claimed", "Not here"])
            self.assertEqual(" ".join(page.locator(".rfl-tally").inner_text().split()), "3 drawn · 201 left 2 of 4 prizes given")
            # Undo last, step by step: the claim; then the draw (the one it closed waits again)
            undo = page.get_by_role("button", name=w("raffle.undo", L)).first
            undo.click()
            self.assertEqual([r[4] for r in page.evaluate(ROWS)], ["Waiting", "Claimed", "Not here"])
            undo.click()
            self.assertEqual([r[4] for r in page.evaluate(ROWS)], ["Waiting", "Not here"])
            self.assertEqual(stage(page), str(second))
            self.assertNotIn(third, [int(r[1]) for r in page.evaluate(ROWS)])
            # a reload keeps it all
            before = page.evaluate(ROWS)
            page.reload(wait_until="load")
            page.wait_for_function(READY, timeout=20_000)
            self.assertEqual(page.evaluate(ROWS), before)
            self.assertEqual(stage(page), str(second))
            self.assertEqual(page.locator(".rfl-notice").inner_text(), "Your drawing is back: 2 numbers drawn.")
            self.assertEqual(page.input_value("#rfl-ranges"), "1-150, 201-260, 300")
            self.assertEqual(page.input_value("#rfl-out"), "13, 40-45, 999")
            self.assertEqual(page.evaluate(f"() => {APP}.s.prizes.map((p) => [p.name, p.qty])"), [["Big Book", 1], ["Candy", 3]])
            self.assertTrue(page.locator("#rfl-ranges").is_disabled())
            # Start over: asked first (Escape keeps it), then the numbers drawn only — the setup stays
            over = page.locator(".rfl-over")
            over.click()
            # (the question shows in the next frame, and the focus goes to "Keep it" then: GVGamesUI.focusShown)
            page.locator(".rfl-confirm").wait_for(state="visible", timeout=5_000)
            page.wait_for_function("(t) => document.activeElement.textContent.trim() === t", arg=w("raffle.over_no", L), timeout=5_000)
            page.keyboard.press("Escape")
            page.locator(".rfl-confirm").wait_for(state="hidden", timeout=5_000)
            page.wait_for_function("() => document.activeElement.classList.contains('rfl-over')", timeout=5_000)
            self.assertEqual(drawn(page), 2)
            over.click()
            page.locator(".rfl-over-draws").click()
            self.assertEqual((drawn(page), page.evaluate(ROWS)), (0, []))
            self.assertEqual(page.input_value("#rfl-ranges"), "1-150, 201-260, 300")
            self.assertFalse(page.locator("#rfl-ranges").is_disabled())
            self.assertEqual(stage(page), "")
            self.assertEqual(page.evaluate(STORED)["draws"], [])
            # …and everything
            page.locator(".rfl-draw .rfl-draw-btn").click()
            page.wait_for_function(IDLE)
            over.click()
            page.locator(".rfl-over-all").click()
            self.assertEqual(page.input_value("#rfl-ranges"), "")
            self.assertEqual(page.evaluate(f"() => {APP}.s.prizes.length"), 0)
            self.assertEqual(page.locator("#rfl-count").inner_text(), w("raffle.ui.count_none", L))
            kept = page.evaluate(STORED)
            self.assertEqual((kept["setup"]["ranges"], kept["setup"]["prizes"], kept["draws"]), ("", [], []))
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Roll(unittest.TestCase):
    def test_the_digits_roll_and_the_number_is_kept_first(self):
        ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, reduced_motion="no-preference",
                                       service_workers="block", timezone_id="America/Chicago", locale="en-US")
        seed(ctx, {"v": 1, "setup": setup(ranges="100-999"), "draws": []})
        errors: list[str] = []
        try:
            page = opened(ctx, "games/raffle/", errors)
            got = page.evaluate(f"""async () => {{
              const app = {APP}, num = document.querySelector('.rfl-num'), faces = new Set();
              const t0 = performance.now();
              document.querySelector('.rfl-draw .rfl-draw-btn').click();
              const kept = JSON.parse(localStorage.getItem('{KEY}')).draws.map((d) => d[0]);
              let hidden = false;
              while (app.rolling && performance.now() - t0 < 5000) {{
                faces.add(num.textContent);
                if (num.getAttribute('aria-hidden') === 'true') hidden = true;
                await new Promise((r) => requestAnimationFrame(r));
              }}
              return {{ ms: performance.now() - t0, kept, faces: faces.size, last: num.textContent, hidden,
                        said: (document.querySelector('[data-gv-live]') || {{}}).textContent || '' }};
            }}""")
            self.assertEqual(len(got["kept"]), 1, "kept the moment Draw is pressed, before the roll")
            self.assertGreaterEqual(got["ms"], 1500)
            self.assertLessEqual(got["ms"], 3200)
            self.assertGreater(got["faces"], 5, "the digits roll")
            self.assertTrue(got["hidden"], "the rolling digits are hidden from screen readers")
            self.assertEqual(got["last"], str(got["kept"][0]))
            # a reload in the middle of a roll keeps the number
            page.locator(".rfl-draw .rfl-draw-btn").click()
            page.wait_for_timeout(400)
            mid = page.evaluate(STORED)["draws"]
            self.assertEqual(len(mid), 2)
            page.reload(wait_until="load")
            page.wait_for_function(READY, timeout=20_000)
            self.assertEqual(stage(page), str(mid[1][0]))
            self.assertEqual(len(page.evaluate(ROWS)), 2)
            # the focused Draw button keeps the focus through the roll (aria-disabled: a disabled one dropped it to the
            # page — the accessibility review, round 40), and a press meanwhile does nothing
            page.locator(".rfl-draw .rfl-draw-btn").focus()
            page.keyboard.press("Enter")
            page.wait_for_timeout(300)
            self.assertEqual(page.evaluate("() => { const a = document.activeElement; return [a.classList.contains('rfl-draw-btn'), a.getAttribute('aria-disabled'), a.disabled]; }"),
                             [True, "true", False])
            page.keyboard.press("Enter")
            page.wait_for_function(IDLE, timeout=5_000)
            self.assertEqual(drawn(page), 3, "a press during the roll draws nothing")
            self.assertTrue(page.evaluate("document.activeElement.classList.contains('rfl-draw-btn')"))
            self.assertIsNone(page.locator(".rfl-draw .rfl-draw-btn").get_attribute("aria-disabled"))
            # a second tab draws during this tab's roll: taken up when the roll ends (the robustness review: it was
            # ignored, and this tab's next step wrote over it — the other tab's number gone from both tabs)
            tab = opened(ctx, "games/raffle/", errors)
            self.assertEqual(drawn(tab), 3)
            page.locator(".rfl-draw .rfl-draw-btn").click()
            tab.wait_for_function(f"() => {APP}.st.drawn === 4 && !{APP}.busy", timeout=5_000)
            tab.locator(".rfl-draw .rfl-draw-btn").click()
            self.assertTrue(page.evaluate(f"() => {APP}.rolling"), "the other tab drew during this tab's roll")
            page.wait_for_function(f"() => {APP}.busy === false && {APP}.st.drawn === 5", timeout=5_000)
            self.assertEqual(page.evaluate(ROWS), tab.evaluate(ROWS))
            page.locator(".rfl-draw .rfl-claim").focus()
            page.keyboard.press("Enter")
            kept = page.evaluate(STORED)["draws"]
            self.assertEqual((len(kept), kept[-1][1]), (5, "c"), "the other tab's draw kept, now claimed")
            # Claimed goes once pressed: the focus goes on to Draw (the verification of round 40: it fell to the page —
            # at every prize)
            self.assertEqual(page.evaluate(FOCUS_AFTER, [".rfl-draw", w("raffle.claimed", "en")]), [w("raffle.draw", "en"), False])
            tab.wait_for_function(f"() => {APP}.st.drawn === 5 && {APP}.rowsView[0].s === 'c'", timeout=8_000)
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Twice(unittest.TestCase):
    def test_a_double_press_draws_one_number(self):
        # (the UX and robustness reviews, round 40: with reduced motion there is no roll, so one double click or Space
        # pressed twice drew two numbers — and closed the first, never shown, as claimed for its prize)
        L = "en"
        ctx = new_context(1280, 900, lang=L)              # reduced motion: no roll
        seed(ctx, {"v": 1, "setup": setup(ranges="1-300", prizes=[{"name": "Big Book", "qty": 1}, {"name": "Candy", "qty": 5}]), "draws": []})
        errors: list[str] = []
        try:
            page = opened(ctx, "games/raffle/", errors)
            btn = page.locator(".rfl-draw .rfl-draw-btn")
            btn.dblclick()
            page.wait_for_function(IDLE, timeout=5_000)
            self.assertEqual([r[4] for r in page.evaluate(ROWS)], ["Waiting"], "a double click: one number")
            page.locator(".rfl-absent").dblclick()
            page.wait_for_function(IDLE, timeout=5_000)
            self.assertEqual([r[4] for r in page.evaluate(ROWS)], ["Waiting", "Not here"], "Not here twice: one new number")
            # presentation mode: Space twice
            page.locator(".rfl-draw-head button").click()
            page.locator(".rfl-present").wait_for(state="visible", timeout=5_000)
            page.keyboard.press("Space")
            page.keyboard.press("Space")
            page.wait_for_function(IDLE, timeout=5_000)
            self.assertEqual([r[4] for r in page.evaluate(ROWS)], ["Waiting", "Claimed", "Not here"])
            page.keyboard.press("Escape")
            page.locator(".rfl-present").wait_for(state="hidden", timeout=5_000)
            # once the number is shown, the next press draws
            btn.click()
            page.wait_for_function(IDLE, timeout=5_000)
            self.assertEqual(drawn(page), 4)
            # a box edited just before Draw is read first (the correctness review: Draw within 160 ms of the last key
            # drew from the old numbers while the locked box showed the new ones)
            page.locator(".rfl-over").click()
            page.locator(".rfl-over-draws").click()
            page.evaluate("""() => { const t = document.getElementById('rfl-ranges'); t.value = '1000-1005';
              t.dispatchEvent(new Event('input', { bubbles: true }));
              setTimeout(() => document.querySelector('.rfl-draw .rfl-draw-btn').click(), 30); }""")
            page.wait_for_function(f"() => {APP}.st.drawn === 1 && !{APP}.busy", timeout=5_000)
            kept = page.evaluate(STORED)
            self.assertEqual(kept["setup"]["ranges"], "1000-1005")
            self.assertIn(kept["draws"][0][0], range(1000, 1006))
            self.assertEqual(errors, [])
        finally:
            ctx.close()


# ------------------------------------------------------------------------------------------------ presentation mode
WAKE = """(() => { window.__wake = { asked: 0, released: 0 };
  try { Object.defineProperty(navigator, 'wakeLock', { configurable: true, value: { request: () => { window.__wake.asked++;
    return Promise.resolve({ released: false, release() { this.released = true; window.__wake.released++; return Promise.resolve(); } }); } } }); } catch (e) {} })();"""


class Presentation(unittest.TestCase):
    def test_space_draws_enter_presses_esc_leaves(self):
        L = "en"
        ctx = new_context(1280, 800, lang=L)
        ctx.add_init_script(WAKE)
        seed(ctx, {"v": 1, "setup": setup(ranges="1-500", prizes=[{"name": "Candy", "qty": 5}]), "draws": []})
        errors: list[str] = []
        try:
            page = opened(ctx, "games/raffle/", errors)
            btn = page.get_by_role("button", name=w("games.ui.present", L))
            btn.click()
            view = page.locator(".rfl-present")
            view.wait_for(state="visible", timeout=5_000)
            # (the focus goes to the view's Draw once the view is on the screen: GVGamesUI.afterShown, up to a frame
            # after it shows — the focus is on the page meanwhile, the full screen having taken it from the button)
            page.wait_for_function("(t) => document.activeElement.textContent.trim() === t", arg=w("raffle.draw", L), timeout=5_000)
            self.assertTrue(page.evaluate("document.documentElement.classList.contains('rfl-presenting')"))
            page.wait_for_function("() => window.__wake.asked >= 1", timeout=5_000)
            box = view.bounding_box()
            self.assertEqual((box["width"], box["height"]), (1280, 800), "over the whole window")
            page.keyboard.press("Space")
            page.wait_for_function(IDLE)
            self.assertEqual(drawn(page), 1, "Space draws one number")
            self.assertEqual(page.locator(".rfl-present-num").inner_text(), stage(page))
            self.assertEqual(page.locator(".rfl-present-for").inner_text(), "For: Candy (1 of 5)")
            # said by the view's own live region — inside the full-screen view (the accessibility review, round 40: the
            # site's region is outside it, and screen readers did not hear it there)
            said = f"Number {stage(page)}. For: Candy (1 of 5)"
            page.wait_for_function("(t) => { const r = document.querySelector('.rfl-present [aria-live]'); return !!r && r.textContent === t; }",
                                   arg=said, timeout=5_000)
            self.assertTrue(page.evaluate("() => !document.fullscreenElement || !!document.querySelector('.rfl-present [aria-live]').closest(':fullscreen')"))
            # Space draws even with the focus on Undo; Enter presses the focused button
            view.locator(".rfl-pbtn", has_text=w("raffle.undo", L)).focus()
            page.keyboard.press("Space")
            page.wait_for_function(IDLE)
            self.assertEqual(drawn(page), 2)
            self.assertEqual([r[4] for r in page.evaluate(ROWS)], ["Waiting", "Claimed"])
            page.keyboard.press("Enter")
            self.assertEqual(drawn(page), 1, "Enter on Undo: the last draw undone")
            self.assertEqual([r[4] for r in page.evaluate(ROWS)], ["Waiting"])
            # Enter on Claimed: the number claimed, and the focus on to Draw — inside the view, never the page (the
            # verification of round 40: Claimed hid itself with the focus on it, which fell outside the full screen)
            view.locator(".rfl-pbtn", has_text=w("raffle.claimed", L)).focus()
            page.keyboard.press("Enter")
            self.assertEqual([r[4] for r in page.evaluate(ROWS)], ["Claimed"])
            self.assertEqual(page.evaluate(FOCUS_AFTER, [".rfl-present", w("raffle.claimed", L)]), [w("raffle.draw", L), True])
            # Tab stays inside
            for _ in range(8):
                page.keyboard.press("Tab")
                self.assertTrue(page.evaluate("!!document.activeElement.closest('.rfl-present')"), "the focus stays in the view")
            page.keyboard.press("Escape")
            view.wait_for(state="hidden", timeout=5_000)
            self.assertFalse(page.evaluate("document.documentElement.classList.contains('rfl-presenting')"))
            page.wait_for_function("() => window.__wake.released >= 1", timeout=5_000)
            page.wait_for_function("(t) => document.activeElement.textContent.trim() === t", arg=w("games.ui.present", L), timeout=5_000)
            # …every time, out of the real full screen, with Esc, Enter on Leave or a click on it (the accessibility
            # review: the focus went to the page in most exits — a focus() while the full screen is still on is lost)
            for how in ("esc", "esc", "enter", "click", "esc", "click"):
                btn.focus()
                page.keyboard.press("Enter")
                view.wait_for(state="visible", timeout=5_000)
                page.wait_for_function("() => !!document.fullscreenElement", timeout=5_000)
                # (the view's own first focus, its Draw button, once it is on the screen: waited for, so that it never
                # comes after the focus below — Enter then drew a number instead of leaving)
                page.wait_for_function("(t) => !!document.activeElement.closest('.rfl-present') && document.activeElement.textContent.trim() === t",
                                       arg=w("raffle.draw", L), timeout=5_000)
                if how == "esc":
                    page.keyboard.press("Escape")
                elif how == "enter":
                    view.locator(".rfl-pbtn-close").focus()
                    page.keyboard.press("Enter")
                else:
                    view.locator(".rfl-pbtn-close").click()
                view.wait_for(state="hidden", timeout=5_000)
                page.wait_for_function("() => !document.fullscreenElement", timeout=5_000)
                page.wait_for_timeout(200)
                self.assertEqual(page.evaluate("document.activeElement.textContent.trim()"), w("games.ui.present", L), how)
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_relaxed_spacing_keeps_every_part_apart(self):
        # (the UX review, round 40: the "Aa" panel's 2em under every paragraph put 950px under a 475px number — off a TV
        # screen — and on a phone the number over "Leave presentation mode", the "all given" note under Draw)
        state = {"v": 1, "setup": setup(ranges="1-9999999", out="100001-9999999", show={"mode": "prefix", "digits": 3, "prefix": "GV-"},
                                        prizes=[{"name": "Libro de La Viña: Lo mejor de La Viña", "qty": 1}]),
                 "draws": [[99999, "c", int(time.time() * 1000), ""]]}
        parts = [".rfl-present-top", ".rfl-present-num", ".rfl-present-for", ".rfl-present-state", ".rfl-present-all",
                 ".rfl-present-btns", ".rfl-present-keys"]
        problems: list[str] = []
        # (fits: the whole view on one screen — a TV, a phone at the default text size; at 130 and 150 % text a phone's
        # view may scroll, and it opens at its top: the number)
        for wd, ht, lang, prefs, fits in ((320, 844, "en", {"text": 150, "spacing": "relaxed"}, False),
                                          (320, 844, "es", {"text": 130, "spacing": "relaxed"}, False),
                                          (320, 844, "es", {"spacing": "relaxed"}, True), (1280, 720, "es", {"spacing": "relaxed"}, True),
                                          (1920, 1080, "en", {"spacing": "relaxed"}, True)):
            ctx = new_context(wd, ht, lang=lang, prefs=prefs)
            seed(ctx, state)
            errors: list[str] = []
            try:
                page = opened(ctx, pre(lang) + "games/raffle/", errors)
                page.locator(".rfl-draw-head button").click()
                page.locator(".rfl-present").wait_for(state="visible", timeout=5_000)
                page.wait_for_timeout(150)
                got = page.evaluate("""(parts) => {
                  const boxes = parts.map((s) => { const e = document.querySelector(s); if (!e || !e.getClientRects().length) return null;
                    const r = e.getBoundingClientRect(); return [s, r.top, r.bottom, r.left, r.right]; }).filter(Boolean);
                  const over = [];
                  for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
                    const a = boxes[i], b = boxes[j], y = Math.min(a[2], b[2]) - Math.max(a[1], b[1]), x = Math.min(a[4], b[4]) - Math.max(a[3], b[3]);
                    if (y > 1 && x > 1) over.push(a[0] + ' × ' + b[0] + ' ' + Math.round(y) + 'px'); }
                  const n = document.querySelector('.rfl-present-num').getBoundingClientRect();
                  const v = document.querySelector('.rfl-present');
                  return { over, shown: boxes.length, inSight: n.top >= 0 && n.bottom <= innerHeight, num: [Math.round(n.top), Math.round(n.bottom)],
                           tall: [v.scrollHeight, v.clientHeight],
                           all: document.querySelector('.rfl-present-all').textContent }; }""", parts)
                where = f"{wd}×{ht} {lang} {prefs}"
                if got["over"]:
                    problems.append(f"{where}: parts over each other: {got['over']}")
                if not got["inSight"]:
                    problems.append(f"{where}: the number out of sight: {got['num']}")
                if fits and got["tall"][0] > got["tall"][1] + 1:
                    problems.append(f"{where}: the view is taller than the screen: {got['tall']}")
                self.assertEqual(got["shown"], 7, where)
                self.assertEqual(got["all"], w("raffle.ui.all_given_one", lang), "one prize: the singular")
                problems += errors
            finally:
                ctx.close()
        self.assertEqual(problems, [])


# ------------------------------------------------------------------------------------------------ the results
class Results(unittest.TestCase):
    def test_the_csv_download_the_copied_text_dark_theme_and_print(self):
        L = "es"
        ctx = new_context(1280, 900, lang=L, theme="dark")
        prizes = [{"name": "Libro de La Viña", "qty": 1}, {"name": "=1+1 dulces", "qty": 1}, {"name": "Ñandú", "qty": 1}]
        seed(ctx, {"v": 1, "setup": setup(ranges="1-60", prizes=prizes), "draws": []})
        errors: list[str] = []
        try:
            site = urlsplit(url(""))
            ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=f"{site.scheme}://{site.netloc}")
            page = opened(ctx, "es/games/raffle/", errors)
            # Print before the first number: the title, the day, "No numbers drawn yet" — never a blank sheet (the UX
            # review, round 40)
            page.emulate_media(media="print")
            self.assertEqual(page.locator(".rfl-hist-none").inner_text(), w("raffle.ui.history_none", L))
            self.assertRegex(page.locator(".rfl-print-head").inner_text(), r"^Sorteo de números · \d{1,2} de \w+ de \d{4}$")
            page.emulate_media(media="screen")
            self.assertFalse(page.locator(".rfl-print-head").is_visible(), "on paper only")
            draw = page.locator(".rfl-draw .rfl-draw-btn")
            draw.click()
            page.wait_for_function(IDLE)
            page.get_by_role("button", name=w("raffle.not_here", L)).first.click()
            page.wait_for_function(IDLE)
            draw.click()
            page.wait_for_function(IDLE)
            draw.click()
            page.wait_for_function(IDLE)
            page.get_by_role("button", name=w("raffle.claimed", L)).first.click()
            numbers = [int(r[1]) for r in reversed(page.evaluate(ROWS))]
            with page.expect_download(timeout=10_000) as dl:
                page.locator(".rfl-csv").click()
            d = dl.value
            self.assertRegex(d.suggested_filename, r"^sorteo-resultados-\d{4}-\d{2}-\d{2}-\d{4}\.csv$")
            raw = Path(d.path()).read_bytes()
            self.assertEqual(raw[:3], b"\xef\xbb\xbf", "UTF-8 with a BOM")
            table = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline="")))
            self.assertEqual(table[0], [w("raffle.col_n", L), w("raffle.col_number", L), w("raffle.col_prize", L),
                                        w("raffle.col_status", L), w("raffle.col_time", L)])
            self.assertEqual([r[:4] for r in table[1:]],
                             [["1", str(numbers[0]), "Libro de La Viña", "No estaba"], ["2", str(numbers[1]), "Libro de La Viña", "Lo recogió"],
                              ["3", str(numbers[2]), "'=1+1 dulces", "Lo recogió"], ["4", str(numbers[3]), "Ñandú", "Lo recogió"]])
            for r in table[1:]:
                self.assertRegex(r[4], r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")
            # the same draws, copied as text
            page.locator(".rfl-copy").click()
            page.wait_for_function("() => document.querySelector('.rfl-copy').textContent.includes('Resultados copiados')", timeout=5_000)
            text = page.evaluate("() => navigator.clipboard.readText()")
            lines = text.split("\n")
            self.assertTrue(lines[0].startswith("Sorteo de números · "))
            self.assertEqual(len(lines), 5)
            self.assertTrue(lines[1].startswith(f"1. {numbers[0]} · Libro de La Viña · No estaba · "))
            self.assertTrue(lines[3].startswith(f"3. {numbers[2]} · =1+1 dulces · Lo recogió"))
            # the dark theme: the number and its prize readable on the stage (WCAG AA, 4.5:1)
            cols = page.evaluate("""() => { const c = (s, p) => getComputedStyle(document.querySelector(s))[p];
              return [c('.rfl-num', 'color'), c('.rfl-for', 'color'), c('.rfl-stage', 'backgroundColor'),
                      document.documentElement.getAttribute('data-theme')]; }""")
            rgb = [[float(x) for x in re.findall(r"[\d.]+", s)[:3]] for s in cols[:3]]
            self.assertEqual(cols[3], "dark")
            self.assertGreaterEqual(contrast(rgb[0], rgb[2]), 4.5, cols)
            self.assertGreaterEqual(contrast(rgb[1], rgb[2]), 4.5, cols)
            # the browser's own Print: the list of numbers drawn alone (no print button: the raffle is for the screen)
            page.emulate_media(media="print")
            shown = page.evaluate("""() => ['.rfl-table', '.rfl-setup', '.rfl-draw', '.gv-hero', '#tips', '#next', '.rfl-history .gm-actions']
              .map((s) => { const e = document.querySelector(s); return !!e && e.getClientRects().length > 0; })""")
            self.assertEqual(shown, [True, False, False, False, False, False, False])
            self.assertEqual(page.evaluate("document.querySelectorAll('.rfl-table tbody tr').length"), 4)
            # …under the title and the drawing's day (the copied results' first line)
            self.assertEqual(page.locator(".rfl-print-head").inner_text(), lines[0].strip())
            page.emulate_media(media="screen")
            self.assertEqual(errors, [])
        finally:
            ctx.close()
        # without JavaScript: the note saying what the page does is what prints
        ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, java_script_enabled=False, service_workers="block")
        try:
            page = ctx.new_page()
            answered(page.goto(url("games/raffle/"), wait_until="load", timeout=60_000), "games/raffle/")
            page.emulate_media(media="print")
            self.assertTrue(page.locator(".gm-nojs").is_visible())
            self.assertIn(w("raffle.nojs_text", "en")[:40], page.locator(".gm-nojs").inner_text())
        finally:
            ctx.close()


# ------------------------------------------------------------------------------------------------ memory
class Memory(unittest.TestCase):
    def test_what_the_page_cannot_read_is_never_written_over(self):
        # (the robustness review's findings, round 40: a kept drawing of another version was written over the moment
        # the page opened, and a tab wiped another tab's drawing it could not read; a pasted paragraph filled the
        # mistakes list; "1 - 150,201 - 260" was a thousands mistake while "1-150,201-260" was a list)
        L = "en"
        ctx = new_context(1280, 900, lang=L)
        other = {"v": 99, "setup": setup(ranges="1-60"), "draws": [[7, "c", 0, ""]]}
        seed(ctx, other)
        errors: list[str] = []
        try:
            page = opened(ctx, "games/raffle/", errors)
            self.assertEqual(page.locator(".rfl-notice").inner_text().strip(), w("raffle.ui.restore_bad", L))
            self.assertEqual(page.input_value("#rfl-ranges"), "", "it starts fresh")
            self.assertEqual(page.evaluate(STORED), other, "and keeps the other version's drawing until something changes")
            # a pasted paragraph with no space in it is one piece: said short, "Show" still selects all of it
            blob = "badges" + "x" * 300
            page.fill("#rfl-ranges", blob + ", 5")
            page.wait_for_function("() => document.querySelectorAll('.rfl-msg').length === 1", timeout=5_000)
            said = page.locator(".rfl-msg .rfl-msg-t").inner_text()
            self.assertLess(len(said), 160, said)
            self.assertIn("“badges" + "x" * 33 + "…” (line 1)", said)
            label = page.locator(".rfl-msg .rfl-show").get_attribute("aria-label")
            self.assertLess(len(label), 80, label)
            page.locator(".rfl-msg .rfl-show").click()
            self.assertEqual(page.evaluate("() => { const b = document.getElementById('rfl-ranges'); return b.value.slice(b.selectionStart, b.selectionEnd); }"), blob)
            # "1-2,500" — 2,500 badges in US English — is asked, never read as 1, 2 and 500 in silence (the correctness
            # and robustness reviews, round 40); the message says how to write it
            page.fill("#rfl-ranges", "1-2,500")
            page.wait_for_function("() => [...document.querySelectorAll('.rfl-msg-t')].map((m) => m.textContent).join().includes('2,500')", timeout=5_000)
            self.assertEqual(page.locator(".rfl-msg .rfl-msg-t").inner_text(),
                             "“2,500” (line 1): a comma separates numbers — for one number write 2500, without it; for two, put a space after the comma.")
            self.assertTrue(page.locator(".rfl-draw .rfl-draw-btn").is_disabled())
            # spaces around the dashes, no space after the comma: the same list as "1-150,201-260"
            page.fill("#rfl-ranges", "1 - 150,201 - 260")
            page.wait_for_function("() => document.getElementById('rfl-count').textContent.trim() === '210 numbers in the drawing'", timeout=5_000)
            page.wait_for_function(f"() => {{ const s = ({STORED})(); return !!s && s.v === 1 && s.setup.ranges === '1 - 150,201 - 260'; }}", timeout=5_000)
            page.locator(".rfl-draw .rfl-draw-btn").click()
            page.wait_for_function(IDLE)
            # a second tab: its draw is taken up here …
            tab = opened(ctx, "games/raffle/", errors)
            self.assertEqual(tab.evaluate(f"() => {APP}.st.drawn"), 1)
            tab.locator(".rfl-draw .rfl-draw-btn").click()
            tab.wait_for_function(IDLE)
            page.wait_for_function(f"() => {APP}.st.drawn === 2", timeout=5_000)
            # … but a value this tab cannot read (a tab of another version of the page wrote it) is left alone: this
            # tab's drawing stays, and nothing is written over the other's
            page.evaluate(f"() => {{ window.__seen = 0; addEventListener('storage', (e) => {{ if (e.key === '{KEY}') window.__seen++; }}); }}")
            tab.evaluate(f"(v) => localStorage.setItem('{KEY}', JSON.stringify(v))", other)
            page.wait_for_function("() => window.__seen === 1", timeout=5_000)
            self.assertEqual(drawn(page), 2)
            self.assertEqual(len(page.evaluate(ROWS)), 2)
            self.assertEqual(page.evaluate(STORED), other)
            self.assertEqual(errors, [])
        finally:
            ctx.close()


    def test_a_full_storage_never_brings_back_an_old_drawing(self):
        # (the robustness review, round 40: when a save failed, the drawing kept before it stayed — a reload brought it
        # back as "Your drawing is back", with numbers already called back in the drawing)
        # Two ways it runs out, from the second number on: "room" — a whole drawing no longer fits, a few bytes still
        # do (the next visit says the drawing was lost); "none" — nothing fits any more (the key is only removed: the
        # next visit starts fresh). Either way the 1-number drawing kept before never comes back as if it were whole.
        L = "en"
        for mode in ("room", "none"):
            ctx = new_context(1280, 900, lang=L)
            seed(ctx, {"v": 1, "setup": setup(ranges="1-10"), "draws": []})
            ctx.add_init_script("""((key, mode) => { const real = Storage.prototype.setItem;
              Storage.prototype.setItem = function (k, v) {
                let n = 0; try { const o = JSON.parse(v); n = o && Array.isArray(o.draws) ? o.draws.length : 0; } catch (e) {}
                if (k === key && (n >= 2 || (mode === 'none' && window.__full))) { window.__full = true; throw new DOMException('full', 'QuotaExceededError'); }
                return real.call(this, k, v); }; })(%s, %s);""" % (json.dumps(KEY), json.dumps(mode)))
            errors: list[str] = []
            try:
                page = opened(ctx, "games/raffle/", errors)
                draw = page.locator(".rfl-draw .rfl-draw-btn")
                draw.click()
                page.wait_for_function(IDLE)
                self.assertTrue(page.evaluate(f"() => {APP}.kept"))
                self.assertEqual([x.strip() for x in page.locator(".rfl-history .gm-notes p:visible").all_inner_texts()][0],
                                 w("raffle.saved_note", L))
                for _ in range(2):
                    draw.click()
                    page.wait_for_function(IDLE)
                self.assertFalse(page.evaluate(f"() => {APP}.kept"))
                self.assertEqual(page.evaluate(STORED), {"v": 1, "lost": 3} if mode == "room" else None,
                                 f"{mode}: the 1-number drawing is gone")
                # (only what is true: not "a reload loses nothing" AND "not keeping it" — the robustness review)
                notes = [x.strip() for x in page.locator(".rfl-history .gm-notes p:visible").all_inner_texts()]
                self.assertNotIn(w("raffle.saved_note", L), notes)
                self.assertIn(w("raffle.ui.not_kept", L), notes)
                page.reload(wait_until="load")
                page.wait_for_function(READY, timeout=20_000)
                notice = page.locator(".rfl-notice")
                if mode == "room":
                    self.assertEqual(notice.inner_text().strip(), w("raffle.ui.restore_lost", L).replace("{n}", "3"))
                else:
                    self.assertFalse(notice.is_visible(), "nothing kept: a fresh page")
                self.assertEqual((drawn(page), page.evaluate(ROWS)), (0, []), f"{mode}: never the old drawing as if it were whole")
                self.assertEqual(errors, [])
            finally:
                ctx.close()

    def test_one_number_and_one_prize_in_the_singular(self):
        # (the correctness, UX and robustness reviews, round 40: "1 numbers drawn", "All 1 prizes are given", "1 salieron")
        for L, counts in (("en", "1 drawn · 9 left"), ("es", "Salieron: 1 · Quedan: 9")):
            ctx = new_context(1280, 900, lang=L)
            seed(ctx, {"v": 1, "setup": setup(ranges="1-10", prizes=[{"name": "Candy", "qty": 1}]), "draws": [[7, "c", int(time.time() * 1000), ""]]})
            errors: list[str] = []
            try:
                page = opened(ctx, pre(L) + "games/raffle/", errors)
                self.assertEqual(page.locator(".rfl-notice").inner_text().strip(), w("raffle.ui.restored_one", L))
                self.assertEqual(page.locator(".rfl-all").inner_text().strip(), w("raffle.ui.all_given_one", L))
                self.assertEqual(page.locator(".rfl-given").inner_text().strip(), w("raffle.ui.given_one", L).replace("{given}", "1"))
                self.assertEqual(page.locator(".rfl-counts").inner_text().strip(), counts)
                self.assertEqual(errors, [])
            finally:
                ctx.close()


# ------------------------------------------------------------------------------------------------ offline
class Offline(unittest.TestCase):
    def test_it_opens_and_draws_offline_after_one_visit(self):
        why = worker_rewritten()
        if why:
            self.skipTest(why)
        ctx = new_context(1280, 800, service_workers="allow")
        ctx.add_init_script(SCRIPT_FAILS)
        try:
            page = opened(ctx, "games/raffle/")
            page.wait_for_function(WORKER_READY, timeout=30_000)
            files = page.evaluate("""() => [...document.querySelectorAll('script[src], link[rel="stylesheet"]')]
              .map((e) => e.src || e.href).filter((u) => u.startsWith(location.origin))""")
            self.assertTrue(any("/raffle.js" in f for f in files) and any("/raffle.css" in f for f in files))
            # (the worker keeps the open tab and its files once it is in charge: keepOpenTabs)
            for u in [url("games/raffle/"), *files]:
                page.wait_for_function(IN_CACHE, arg=u, timeout=20_000)
            page.close()
            ctx.set_offline(True)
            again = ctx.new_page()
            answered(again.goto(url("games/raffle/"), wait_until="load", timeout=60_000), "games/raffle/")
            again.wait_for_function(READY, timeout=20_000)
            self.assertEqual(again.evaluate("window.__gvScriptFails"), [])
            self.assertTrue(again.evaluate("!!(window.GVRaffle && window.GVGames && window.GVGamesUI && window.GVRaffleApp)"))
            again.fill("#rfl-ranges", "1-20")
            again.wait_for_function(f"() => {APP}.st.ready", timeout=5_000)
            again.locator(".rfl-draw .rfl-draw-btn").click()
            again.wait_for_function(IDLE)
            self.assertIn(int(stage(again)), range(1, 21))
            self.assertEqual(drawn(again), 1)
        finally:
            ctx.close()


# ------------------------------------------------------------------------------------------------ a small phone
def drawing30() -> dict:
    """30 numbers drawn, every prize given; the last (on the stage) the widest a drawing can show: GV-9999999."""
    t = int(time.time() * 1000)
    draws = [[100 + n * 7, "a" if n % 5 == 0 else "c", t + n * 1000, ""] for n in range(1, 30)] + [[9999999, "c", t + 30000, ""]]
    return {"v": 1, "setup": setup(ranges="1-500, 9999000-9999999", out="13, 40-45", show={"mode": "prefix", "digits": 3, "prefix": "GV-"},
                                   prizes=[{"name": "Grapevine book", "qty": 2}, {"name": "Candy", "qty": 3}]),
            "draws": draws}


class SmallPhone(unittest.TestCase):
    def test_320px_at_150_percent_text(self):
        problems: list[str] = []
        states = {"setup": {"v": 1, "setup": setup(ranges="1-150, 1.000, 7-, 100-200", out="999", prizes=[
                      {"name": "Libro de La Viña", "qty": 1}, {"name": "Revista Grapevine", "qty": 12}, {"name": "Separador", "qty": 999}]),
                            "draws": []},
                  "drawing": drawing30()}
        for lang in ("en", "es"):
            for prefs in ({"text": 150}, {"text": 150, "spacing": "relaxed"}):
                for name, state in states.items():
                    ctx = new_context(320, 800, lang=lang, prefs=prefs)
                    seed(ctx, state)
                    errors: list[str] = []
                    try:
                        page = opened(ctx, pre(lang) + "games/raffle/", errors)
                        page.wait_for_timeout(150)
                        where = f"/{pre(lang)}games/raffle/ 320px {prefs} {name}"
                        if name == "drawing":
                            self.assertTrue(page.locator(".rfl-all").is_visible(), "every prize given: said")
                            # one column: the drawing comes first once a number is drawn
                            order = page.evaluate("() => [document.querySelector('.rfl-side'), document.querySelector('.rfl-setup')].map((e) => e.getBoundingClientRect().top)")
                            self.assertLess(order[0], order[1], where)
                        s = page.evaluate(SIDEWAYS)
                        if s["moved"] > 0 or s["scrollWidth"] > s["width"]:
                            problems.append(f"{where}: scrolls {s['moved']}px sideways: {s['wide']}")
                        split = page.evaluate(SPLIT_WORDS, ".rfl-app :is(button, .gm-label, .gm-legend, h3, th, .rfl-count, .rfl-tally)")
                        # the big number whole inside its stage (never clipped)
                        num = page.evaluate("() => { const n = document.querySelector('.rfl-num'); return n.offsetParent ? [n.scrollWidth, n.clientWidth] : [0, 0]; }")
                        if num[0] > num[1] + 1:
                            problems.append(f"{where}: the number is wider than its stage: {num}")
                        if split:
                            problems.append(f"{where}: words broken in two: {sorted(set(split))}")
                        if name == "drawing":
                            # the history: each row laid out on its own, nothing hidden off to the side of its box (the
                            # UX review, round 40: Status and Time were out of sight, with nothing saying the box scrolls)
                            hist = page.evaluate("""() => { const box = document.querySelector('.rfl-table-wrap'), b = box.getBoundingClientRect();
                              const rows = [...box.querySelectorAll('tbody tr')].slice(0, 6);
                              return { wide: [box.scrollWidth, box.clientWidth], flex: getComputedStyle(rows[0]).display,
                                       out: rows.flatMap((tr) => [...tr.cells].filter((c) => { const r = c.getBoundingClientRect();
                                         return !r.width || r.left < b.left - 1 || r.right > b.right + 1; }).map((c) => c.className)) }; }""")
                            if hist["wide"][0] > hist["wide"][1] + 1 or hist["out"] or hist["flex"] != "flex":
                                problems.append(f"{where}: the history's rows: {hist}")
                            page.locator(".rfl-draw-head button").click()
                            page.locator(".rfl-present").wait_for(state="visible", timeout=5_000)
                            wide = page.evaluate("() => { const v = document.querySelector('.rfl-present'), n = document.querySelector('.rfl-present-num'); return [v.scrollWidth, v.clientWidth, n.getBoundingClientRect().right, n.scrollWidth, n.clientWidth]; }")
                            if wide[0] > wide[1] + 1 or wide[2] > 321 or wide[3] > wide[4] + 1:
                                problems.append(f"{where}: presentation mode is wider than the phone: {wide}")
                            split = page.evaluate(SPLIT_WORDS, ".rfl-present :is(button, p)")
                            if split:
                                problems.append(f"{where}: presentation words broken in two: {sorted(set(split))}")
                        problems += errors
                    finally:
                        ctx.close()
        self.assertEqual(problems, [])


# ------------------------------------------------------------------------------------------------ phones and tablets
# (Safari, so every iPhone, has no scroll anchoring: a style like this one makes Chrome lay the page out as it does)
NO_ANCHOR = """document.addEventListener('DOMContentLoaded', () => { const s = document.createElement('style');
  s.textContent = '* { overflow-anchor: none !important; }'; document.head.appendChild(s); });"""
# the page's scroll has stopped (a smooth scroll, the browser's anchoring): the same scrollY for 6 frames in a row
SETTLED = """async () => { let last = -1, same = 0;
  for (let i = 0; i < 180 && same < 6; i++) { await new Promise((r) => requestAnimationFrame(r)); if (scrollY === last) same++; else { same = 0; last = scrollY; } } }"""
# where an element is: [its top, its bottom, the header's bottom, the window's height, whether it has the focus]
WHERE = """(s) => { const e = document.querySelector(s), r = e.getBoundingClientRect(), h = document.querySelector('header').getBoundingClientRect();
  return [Math.round(r.top), Math.round(r.bottom), Math.round(h.bottom), innerHeight, document.activeElement === e]; }"""


class Phone(unittest.TestCase):
    def test_the_first_draw_and_its_undo_stay_in_sight(self):
        # (the verification of round 40: on one column the drawing's card moves above the setup with the first number —
        # 2,000 px and more on a phone —, and nothing brought it into sight: after a tap on Draw the screen showed "How
        # it works", the number 2,600 px above it; the Undo of that number sent the Draw button as far below. Chrome's
        # anchoring landed on it by chance at 320px only.) A tap or a key, with and without the browser's scroll
        # anchoring, with reduced motion (an instant scroll) and without (a smooth one, the digits rolling)
        state = {"v": 1, "setup": setup(ranges="1-300", prizes=[{"name": "Big Book", "qty": 1}, {"name": "Candy", "qty": 5}]), "draws": []}
        problems: list[str] = []
        for wd, ht, anchor, motion, how in ((390, 844, True, "reduce", "tap"), (390, 844, False, "no-preference", "tap"),
                                            (768, 1024, True, "no-preference", "key"), (768, 1024, False, "reduce", "key")):
            ctx = S["browser"].new_context(viewport={"width": wd, "height": ht}, has_touch=True, reduced_motion=motion,
                                           service_workers="block", timezone_id="America/Chicago", locale="en-US")
            seed(ctx, state)
            if not anchor:
                ctx.add_init_script(NO_ANCHOR)
            errors: list[str] = []
            where = f"{wd}×{ht} {'anchoring' if anchor else 'no anchoring'} {motion} {how}"

            def press(sel: str) -> None:
                if how == "tap":
                    page.locator(sel).tap()
                else:
                    page.locator(sel).focus()
                    page.keyboard.press("Enter")

            def seen(sel: str, what: str) -> None:
                page.evaluate(SETTLED)
                top, bottom, header, height, _ = page.evaluate(WHERE, sel)
                if top < header or bottom > height:
                    problems.append(f"{where}: {what} out of sight: {top}–{bottom} (header {header}, window {height})")
            try:
                page = opened(ctx, "games/raffle/", errors)
                self.assertGreater(page.evaluate("() => document.querySelector('.rfl-setup').getBoundingClientRect().bottom"), ht,
                                   "one column: the setup is taller than the screen")
                press(".rfl-draw .rfl-draw-btn")
                page.wait_for_function(f"() => {APP}.st.drawn === 1 && {APP}.busy === false", timeout=8_000)
                self.assertLess(page.evaluate("() => document.querySelector('.rfl-side').getBoundingClientRect().top - document.querySelector('.rfl-setup').getBoundingClientRect().top"), 0,
                                f"{where}: the drawing's card above the setup")
                seen(".rfl-stage", "the number drawn")
                press(".rfl-draw .rfl-undo")
                page.wait_for_function(f"() => {APP}.st.drawn === 0", timeout=5_000)
                seen(".rfl-draw .rfl-draw-btn", "the Draw button after the Undo of the only number")
                if how == "key":
                    # (Undo is disabled with no number drawn: the focus went on to Draw — never to the page)
                    self.assertTrue(page.evaluate(WHERE, ".rfl-draw .rfl-draw-btn")[4], f"{where}: the focus on Draw")
                if motion == "reduce":
                    # Start over after a draw: the card goes back under the setup, the focused Start over button in sight
                    press(".rfl-draw .rfl-draw-btn")
                    page.wait_for_function(f"() => {APP}.st.drawn === 1 && {APP}.busy === false", timeout=8_000)
                    press(".rfl-over")
                    # (the question shows on the next frame — Alpine's x-show: by keys, a focus() sent before that
                    # missed the hidden button, Enter went to Start over again and the question stayed — 3 runs in 5)
                    page.wait_for_function("() => { const b = document.querySelector('.rfl-over-draws'); return !!b && b.offsetParent !== null; }",
                                           timeout=5_000)
                    press(".rfl-over-draws")
                    page.wait_for_function(f"() => {APP}.st.drawn === 0", timeout=5_000)
                    seen(".rfl-over", "Start over (the focus)")
                    self.assertTrue(page.evaluate(WHERE, ".rfl-over")[4], f"{where}: the focus on Start over")
                problems += errors
            finally:
                ctx.close()
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
