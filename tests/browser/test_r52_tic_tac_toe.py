"""Round 52 · Three on the Vine / Tres en racimo in a real browser (/games/tic-tac-toe/, /es/games/tic-tac-toe/ —
src/pages/games-tic-tac-toe.njk, src/assets/js/tic-tac-toe.js on tic-tac-toe-core.js; tests/browser/__init__.py says how to
run these; the site server, the browser and the helpers are test_site_in_browser.py's; the core's own checks, in Node:
tests/test_r52_tic_tac_toe_core.py; the question cards' file: tests/test_tic_tac_toe_csv.py).

  * Keyboard    — two players, Questions off, by keys alone: one Tab stop on the board (a roving tabindex), the arrows
                  and Enter grow the grapes' three in a row; the result said in words (the turn line, the live region),
                  the winning squares say so, the vine drawn over them, the scoreboard counts it, the focus goes on to
                  Next game; a taken square does nothing.
  * Questions   — two players, Questions on: a square opens its card in the modal dialog (named by its question, the
                  focus on the first choice); Esc goes back to the board (the focus on that square, nothing changed);
                  H asks for help (one wrong choice disabled "(taken away)", Help then aria-disabled — once a game for
                  each player); a wrong answer by its number key: "Not quite — the answer is …", Continue has the
                  focus, the square gets a fresh card and the turn passes; a right one grows the piece; the other player
                  still has their help.
  * Computer    — one player against the computer: Questions off, Hard, a game to its end (the board aria-disabled while
                  it thinks; never a human loss on 3 × 3 against Hard is the core's test — here: the game ends, the series
                  of one is over, its button has the focus); Questions on with the computer starting: it waits until the
                  board is in sight (no card over the page's top), then its card in the dialog, "The computer is
                  choosing…", then what it chose and whether it was right, Continue.
  * Spanish     — /es/: the words, the cards in Spanish (lang="es"), "Tú" and "Computadora", the games bar's "Racimo".
  * Motion      — without reduced motion the pieces grow, the vine grows and a series' end has its celebration; with
                  reduced motion (the profile's) none of it: the vine is there at once, no celebration.
  * Settings    — names (a space typed at a name's end kept while typing; never in the link), the link (#ttt=1…), a change
                  before the first move at once, after it for the next series ("Start a new series now", on the board and
                  in #setup); too few cards (every theme off): no game, the board's place says why in so many words, and
                  no "Game 1 of 3"; each theme chip's icon is the core's THEME_ICONS.
  * Layout      — the boxes of #setup (December 30, 2026: a third of the section stood empty): two columns on a laptop,
                  three on a wide screen, one on a phone or a tablet held upright, and fewer with larger text; each box
                  right under the one before it, the columns end on one line, no box with much room to spare; the order on
                  the screen is the page's own (the Tab key's); Print a table set across the page under them; the board's
                  sizes three abreast (relaxed spacing too); the print box's choices on one row each and no row of
                  them half empty, from 540 to 1920px, whatever is to print; one icon beside a name, of the set in play;
                  what is clicked — the Questions switch, Start over, What to print — stays under the pointer. Both
                  languages, 1 and 2 players.
  * Who starts  — (review L2) the default game (1 player, Take turns): settings changed before the first move never
                  hand the first move to the computer, and no card comes up over #setup; the computer chosen to start
                  waits until the board is in sight; a change after a move waits, said beside the settings too.
  * Series deck — (review L3) Best of 1, New series twice: the deck goes on — no card dealt twice before it runs out.
  * Presenting  — (review RB2) presentation mode makes the page around it inert, never the site's live region; the
                  scoreboard's sides read as one line each ("Grapes: 1 game won"); the card grows with the screen, its
                  keys' line hidden; a Both card at Hard fits a 1280 x 720 projector; a square's theme in a label for
                  the eyes, never a title (the name says it once), its whole word on 5 × 5 too, inside the board.
  * Phone       — a 320px phone at 150 % text, both languages, 5 × 5: never sideways, every square 44px or more; after an
                  answer Continue stays pinned in sight and the verdict scrolls into sight above its bar — over a "Did
                  you know?" note taller than the room too (the note under it).
  * Offline     — opened once with the site's worker, then no connection: a reload opens the page and a card opens.
  * Print       — (SPEC §G.4 "Print a table set") on paper (the browser's own Print, in print media): Letter and A4, English,
                  Spanish and both, 3 × 3 to 5 × 5, grapes & leaves and coffee & books — the board & pieces page (the board,
                  the rules beside it, the pieces: a full board of each side and spares, each with its own shape) and the
                  pages of question cards (8 a page, the last fewer; each card's answer upside down — rotated 180° —, its
                  words fitted, never past its edge; in "both" every question in English and Spanish); EVERY page has the
                  title, one Meetings & contact strip inside its margins and "© <year> <site>" (the page's own
                  GVGamesUI.copyright: no year written here), and nothing sticks out; the PDF has exactly the pages; in
                  "both" the board's size, the pieces' line and the page's line in both languages, each on one line. The
                  form: the switch greyed out and on, "All (n)", the line of what prints, "no card" with cards only and every
                  theme off (Print disabled; the browser's own Print: that notice alone), the code (typed, a bad one said,
                  a new one), Print from the keyboard → GVGamesUI.print (the paper's @page, html[data-print]) and back on
                  afterprint with the focus still on Print; a print setting — Question cards' level with Questions off
                  too — never restarts the game on the screen. Without JavaScript the build's sample sheet prints alone,
                  on one page.
No script error and no console error on any page here. About 90 seconds on a Windows PC.
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from browser.test_r40_games_hub import watch
from browser.test_site_in_browser import (IN_CACHE, S, SIDEWAYS, WORKER_READY, answered, new_context,  # noqa: F401
                                          setUpModule, tearDownModule, url, worker_rewritten)

ROOT = Path(__file__).resolve().parents[2]
WORDS = {k: v for f in ("tic-tac-toe.json", "games.json") for k, v in
         json.loads((ROOT / "src" / "_i18n" / f).read_text(encoding="utf-8")).items()}
PAGE = {"en": "games/tic-tac-toe/", "es": "es/games/tic-tac-toe/"}
APP = "Alpine.$data(document.querySelector('.ttt-app'))"
READY = "() => !!document.querySelector('.ttt-app:not([x-ignore]) .ttt-sq') || !!document.querySelector('.ttt-blocked:not([style*=none])')"
# (Code check, December 17, 2026) the page in sight: .ttt-app[x-ignore] is visibility: hidden until the script starts,
# and with reduced motion the site's 0.01 ms transitions on every property let each part inside it TRANSITION back to
# visible — on a cold start Chrome held those at their start for a while: a square that cannot take the focus (Enter
# then reached the page itself, and no card opened), words that innerText reads as "" (a turn line, a side's name, the
# blocked board's first line). So: no visibility transition left anywhere (document.getAnimations()), and the play
# area, its turn line and its squares visible.
SHOWN = ("() => !document.getAnimations().some((a) => a.transitionProperty === 'visibility')"
         " && [...document.querySelectorAll('.ttt-app:not([x-ignore]) :is(.ttt-play, .ttt-turn-t, .ttt-sq)')]"
         ".every((el) => getComputedStyle(el).visibility === 'visible')")
LIVE = "() => (document.querySelector('[data-gv-live]') || {}).textContent || ''"
DLG_OPEN = "() => document.querySelector('.ttt-dlg').open"
DLG_SHUT = "() => !document.querySelector('.ttt-dlg').open"


def w(key: str, lang: str = "en", **v) -> str:
    """A word of the page (ttt.*, ttt.ui.*, games.*), its {placeholders} filled."""
    text = WORDS[key][lang]
    for k, x in v.items():
        text = text.replace("{" + k + "}", str(x))
    return text


def opened(ctx, path: str, errors: list, hash_: str = ""):
    page = ctx.new_page()
    watch(page, errors, "/" + path)
    answered(page.goto(url(path) + hash_, wait_until="load", timeout=60_000), path)
    ready(page)
    return page


def ready(page) -> None:
    """The game started (READY) and in sight (SHOWN) — after every page open and reload."""
    page.wait_for_function(READY, timeout=20_000)
    page.wait_for_function(SHOWN, timeout=20_000)


def shown(page, sel: str, on: bool = True) -> None:
    """(round 52's final review) Alpine's x-show shows or hides an element in the next animation frame: wait for it
    (3 s at most) rather than read is_visible() right after a click, which raced that frame under a fake clock."""
    page.locator(sel).first.wait_for(state="visible" if on else "hidden", timeout=3000)


def sq(i: int) -> str:
    return f'.ttt-app .ttt-sq[data-i="{i}"]'


def active_cell(page) -> int:
    return page.evaluate("() => { const a = document.activeElement; return a && a.classList.contains('ttt-sq') ? +a.dataset.i : -1; }")


def state(page) -> dict:
    return page.evaluate(f"() => {{ const a = {APP}; return JSON.parse(JSON.stringify({{ st: a.st, sr: a.sr, q: a.q, pending: a.pending, blocked: a.blocked }})); }}")


def go_to(page, frm: int, to: int, n: int = 3) -> None:
    """Arrow keys from square frm to square to (the board's focus)."""
    r0, c0, r1, c1 = frm // n, frm % n, to // n, to % n
    for _ in range(abs(r1 - r0)):
        page.keyboard.press("ArrowDown" if r1 > r0 else "ArrowUp")
    for _ in range(abs(c1 - c0)):
        page.keyboard.press("ArrowRight" if c1 > c0 else "ArrowLeft")


def focus_square(page, i: int) -> None:
    """The keyboard's focus on square i, and seen there (page.focus never says when an element took none)."""
    page.focus(sq(i))
    page.wait_for_function(f"() => document.activeElement && document.activeElement.dataset.i === '{i}'", timeout=3000)


def enter_on(page, i: int) -> None:
    """Enter on square i opens its card. Pressed again only when the focus had left the square before the key came
    (SHOWN says why it could); a square that keeps the focus and opens no card fails here."""
    from playwright.sync_api import TimeoutError as Timeout
    for _ in range(3):
        focus_square(page, i)
        page.keyboard.press("Enter")
        try:
            page.wait_for_function(DLG_OPEN, timeout=3000)
            return
        except Timeout:
            if page.evaluate(f"() => !!(document.activeElement && document.activeElement.dataset.i === '{i}')"):
                raise AssertionError(f"Enter on square {i} (with the focus) opened no card") from None
    raise AssertionError(f"the focus left square {i} before Enter, three times")


class Keyboard(unittest.TestCase):
    def test_two_players_win_by_keys_alone(self):
        errors: list[str] = []
        ctx = new_context(1280, 900)
        try:
            page = opened(ctx, PAGE["en"], errors, "#ttt=1&players=2&questions=0&start=p1")
            stops = page.evaluate("() => [...document.querySelectorAll('.ttt-app .ttt-sq')].filter((b) => b.tabIndex === 0).map((b) => +b.dataset.i)")
            self.assertEqual(stops, [4], "one Tab stop on the board: the middle square")
            self.assertEqual(page.get_attribute(".ttt-app .ttt-board", "role"), "grid")
            self.assertEqual(page.get_attribute(".ttt-app .ttt-board", "aria-label"), w("ttt.ui.board", n=3, k=3))
            self.assertEqual(page.inner_text(".ttt-turn-t"), w("ttt.ui.turn_name", name=w("ttt.ui.team_grapes")))
            focus_square(page, 4)
            at = 4
            # grapes 0, leaves 3, grapes 1, leaves 4, grapes 2: three on the vine across the top
            for cell in (0, 3, 1, 4, 2):
                go_to(page, at, cell)
                page.wait_for_function("(c) => document.activeElement && +document.activeElement.dataset.i === c", arg=cell, timeout=3000)
                page.keyboard.press("Enter")
                at = cell
            page.wait_for_function("() => document.querySelector('.ttt-app .ttt-vine').classList.contains('is-on')", timeout=5000)
            result = w("ttt.ui.win3") + " " + w("ttt.ui.wins_grapes")
            self.assertEqual(page.inner_text(".ttt-turn-t"), result)
            page.wait_for_function(f"(r) => ({LIVE})().includes(r)", arg=result, timeout=3000)
            wins = page.evaluate("() => [...document.querySelectorAll('.ttt-app .ttt-sq.is-win')].map((b) => +b.dataset.i)")
            self.assertEqual(wins, [0, 1, 2])
            self.assertTrue(page.get_attribute(sq(1), "aria-label").endswith(w("ttt.ui.cell_win")))
            self.assertEqual(page.get_attribute(sq(1), "aria-disabled"), "true", "a game over: nothing to choose")
            self.assertEqual(page.evaluate("document.querySelectorAll('.ttt-app .ttt-vine path').length") >= 3, True, "the vine and its leaves")
            self.assertEqual(page.inner_text(".ttt-side.is-p0 .ttt-side-n"), "1")
            # (a screen reader hears each side as one line: its name and games won — not "Grapes Turn 0")
            self.assertEqual(page.text_content(".ttt-side.is-p0 .sr-only"), w("ttt.ui.score_sr_one", name=w("ttt.ui.team_grapes")))
            self.assertEqual(page.text_content(".ttt-side.is-p1 .sr-only"), w("ttt.ui.score_sr", name=w("ttt.ui.team_leaves"), n=0))
            self.assertEqual(page.get_attribute(".ttt-side.is-p0 .ttt-side-n", "aria-hidden"), "true")
            page.wait_for_function("() => document.activeElement && document.activeElement.classList.contains('ttt-next')", timeout=3000)
            self.assertEqual(page.inner_text(".ttt-game-line"), w("ttt.ui.game_of", n=1, best=3))
            # Next game: the leaves start ("Take turns" is not on: p1 — the grapes again), the board empty
            page.keyboard.press("Enter")
            page.wait_for_function("() => !document.querySelector('.ttt-app .ttt-vine').classList.contains('is-on')")
            self.assertEqual(state(page)["st"]["board"], [-1] * 9)
            self.assertEqual(page.inner_text(".ttt-game-line"), w("ttt.ui.game_of", n=2, best=3))
            # a taken square does nothing (aria-disabled: Playwright's click would wait for it to be enabled)
            page.click(sq(4))
            page.click(sq(4), force=True)
            self.assertEqual(state(page)["st"]["board"].count(-1), 8)
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Questions(unittest.TestCase):
    def test_esc_help_wrong_right(self):
        errors: list[str] = []
        ctx = new_context(1280, 900)
        try:
            page = opened(ctx, PAGE["en"], errors, "#ttt=1&players=2&questions=1&start=p1&qlang=en&qlevel=easy")
            self.assertTrue(page.evaluate("() => document.querySelectorAll('.ttt-app .ttt-sq[data-theme]:not([data-theme=\"\"])').length === 9"),
                            "every empty square shows its card's theme")
            label = page.get_attribute(sq(4), "aria-label")
            self.assertRegex(label, r"^Row 2, column 2: empty, a question on .+")
            enter_on(page, 4)
            page.wait_for_function("() => document.activeElement && document.activeElement.classList.contains('ttt-choice')", timeout=3000)
            s = state(page)
            q = s["q"]["data"]
            self.assertEqual(page.inner_text("#ttt-q-h").strip(), q["q"]["en"], "the dialog is named by its question")
            self.assertEqual(page.get_attribute(".ttt-dlg", "aria-labelledby"), "ttt-q-h")
            self.assertEqual(len(q["choices"]), 3, "Easy: 3 answers")
            self.assertIn(w("ttt.ui.q_for_name", name=w("ttt.ui.team_grapes")), page.inner_text("#ttt-q-meta"))
            # Esc: back to the board, the focus on the square, nothing changed (the same card there)
            page.keyboard.press("Escape")
            page.wait_for_function(DLG_SHUT)
            page.wait_for_function("() => document.activeElement && document.activeElement.dataset.i === '4'", timeout=3000)
            after = state(page)
            self.assertEqual((after["st"]["turn"], after["st"]["cards"][4], after["st"]["board"][4]), (0, s["st"]["cards"][4], -1))
            # again, and H: help takes one wrong answer away
            page.keyboard.press("Enter")
            page.wait_for_function(DLG_OPEN)
            page.wait_for_function("() => document.activeElement && document.activeElement.classList.contains('ttt-choice')", timeout=3000)
            page.keyboard.press("h")
            page.wait_for_function(f"() => {APP}.q && {APP}.q.data.out.length === 1")
            q = state(page)["q"]["data"]
            out = q["out"][0]
            self.assertNotEqual(out, q["right"])
            self.assertTrue(page.is_disabled(f'.ttt-choice[data-k="{out}"]'))
            # (each mark is an x-show: Alpine draws it in the next frame — wait for it, then read it)
            shown(page, f'.ttt-choice[data-k="{out}"] .ttt-choice-mark.is-out')
            self.assertIn("(" + w("ttt.ui.taken") + ")", page.inner_text(f'.ttt-choice[data-k="{out}"]'))
            self.assertEqual(page.get_attribute(".ttt-help", "aria-disabled"), "true")
            self.assertEqual(page.inner_text(".ttt-q-status").strip(), w("ttt.ui.helped"))
            # a wrong answer, by its number key
            wrong = next(i for i in range(3) if i not in (out, q["right"]))
            page.keyboard.press(str(wrong + 1))
            page.wait_for_function(f"() => {APP}.q && {APP}.q.phase === 'done'")
            ans = q["choices"][q["right"]]["en"]
            self.assertEqual(page.inner_text(".ttt-q-status").strip(), w("ttt.ui.wrong", a=ans) + " " + w("ttt.ui.wrong_more"))
            shown(page, f'.ttt-choice[data-k="{q["right"]}"] .ttt-choice-mark.is-right')
            shown(page, f'.ttt-choice[data-k="{wrong}"] .ttt-choice-mark.is-picked')
            self.assertIn(w("ttt.ui.mark_right"), page.inner_text(f'.ttt-choice[data-k="{q["right"]}"]'))
            self.assertIn(w("ttt.ui.mark_picked"), page.inner_text(f'.ttt-choice[data-k="{wrong}"]'))
            page.wait_for_function("() => document.activeElement && document.activeElement.classList.contains('ttt-cont')", timeout=3000)
            page.keyboard.press("Enter")
            page.wait_for_function(DLG_SHUT)
            s2 = state(page)
            self.assertEqual(s2["st"]["board"][4], -1, "not quite: nothing grows")
            self.assertEqual(s2["st"]["turn"], 1, "the turn passes")
            self.assertNotEqual(s2["st"]["cards"][4], q["id"], "a fresh card on that square")
            self.assertEqual(s2["st"]["help"], [True, False])
            # the leaves: a right answer grows a leaf; their help is still there
            page.click(sq(0))
            page.wait_for_function(DLG_OPEN)
            self.assertIsNone(page.get_attribute(".ttt-help", "aria-disabled"), "the other player's help is their own")
            right = state(page)["q"]["data"]["right"]
            page.click(f'.ttt-choice[data-k="{right}"]')
            page.wait_for_function(f"() => {APP}.q && {APP}.q.phase === 'done'")
            self.assertEqual(page.inner_text(".ttt-q-status").strip(),
                             w("ttt.ui.right_name", name=w("ttt.ui.team_leaves"), apiece=w("ttt.ui.a_leaves")))
            page.click(".ttt-cont")
            page.wait_for_function(DLG_SHUT)
            self.assertEqual(state(page)["st"]["board"][0], 1)
            self.assertEqual(page.get_attribute(sq(0), "aria-label"), w("ttt.ui.cell_piece", r=1, c=1, piece=w("ttt.ui.piece_leaves")) + ", " + w("ttt.ui.cell_last"))
            # the grapes' turn: their help is used up this game
            page.click(sq(8))
            page.wait_for_function(DLG_OPEN)
            self.assertEqual(page.get_attribute(".ttt-help", "aria-disabled"), "true")
            self.assertEqual(page.inner_text(".ttt-help-hint").strip(), w("ttt.ui.help_used"))
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Computer(unittest.TestCase):
    def test_a_game_to_its_end_and_the_computers_card(self):
        errors: list[str] = []
        ctx = new_context(1280, 900)
        try:
            page = opened(ctx, PAGE["en"], errors, "#ttt=1&players=1&ai=hard&start=p1&questions=0&best=1")
            for _ in range(6):
                s = state(page)
                if s["st"]["over"]:
                    break
                page.click(sq(s["st"]["board"].index(-1)))
                page.wait_for_function(f"() => {APP}.st.over || ({APP}.st.turn === 0 && !{APP}.thinking)", timeout=8000)
            s = state(page)
            self.assertTrue(s["st"]["over"])
            self.assertNotEqual(s["st"]["winner"], 0, "Hard never loses on 3 × 3")
            self.assertTrue(s["sr"]["over"], "a series of one game")
            want = w("ttt.ui.draw_full") if s["st"]["draw"] else w("ttt.ui.win3") + " " + w("ttt.ui.wins_computer")
            self.assertEqual(page.inner_text(".ttt-turn-t"), want)
            page.wait_for_function("() => document.activeElement && document.activeElement.classList.contains('ttt-new')", timeout=3000)
            self.assertIn("btn-primary", page.get_attribute(".ttt-new", "class"))
            self.assertEqual(page.inner_text(".ttt-side.is-p1 .ttt-side-name"), w("ttt.ui.computer_short"))
            # the computer starts, with Questions: its card, "choosing", then what it chose
            # (a fresh tab: the page opens at its top — the computer's opening move waits until the board is in sight)
            page.close()
            page = opened(ctx, PAGE["en"], errors, "#ttt=1&players=1&ai=easy&start=p2&questions=1&qlang=en")
            self.assertEqual(page.evaluate("scrollY"), 0)
            page.wait_for_timeout(900)
            self.assertFalse(page.evaluate(DLG_OPEN), "no card over the page's top")
            self.assertEqual(page.inner_text(".ttt-turn-t"), w("ttt.ui.thinking"))
            page.evaluate("() => document.querySelector('.ttt-app .ttt-board').scrollIntoView({ block: 'center' })")
            page.wait_for_function(DLG_OPEN, timeout=8000)
            self.assertEqual(page.inner_text(".ttt-q-who"), w("ttt.ui.q_for_computer"))
            self.assertTrue(page.evaluate("() => [...document.querySelectorAll('.ttt-app .ttt-sq')].every((b) => b.getAttribute('aria-disabled') === 'true')"),
                            "the board waits while the computer plays")
            page.wait_for_function(f"() => {APP}.q && {APP}.q.phase === 'done'", timeout=8000)
            q = state(page)["q"]
            c, a = q["data"]["choices"][q["picked"]]["en"], q["data"]["choices"][q["data"]["right"]]["en"]
            self.assertEqual(page.inner_text(".ttt-q-status").strip(), w("ttt.ui.computer_right", c=c) if q["right"] else w("ttt.ui.computer_wrong", c=c, a=a))
            page.wait_for_function("() => document.activeElement && document.activeElement.classList.contains('ttt-cont')", timeout=3000)
            page.keyboard.press("Enter")
            page.wait_for_function(DLG_SHUT)
            s = state(page)
            self.assertEqual((s["st"]["turn"], s["st"]["board"].count(1)), (0, 1 if q["right"] else 0))
            self.assertEqual(page.inner_text(".ttt-turn-t"), w("ttt.ui.turn_you"))
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Spanish(unittest.TestCase):
    def test_the_spanish_page(self):
        errors: list[str] = []
        ctx = new_context(390, 844, lang="es")
        try:
            page = opened(ctx, PAGE["es"], errors)
            self.assertEqual(page.inner_text("h1").strip(), "Tres en racimo")
            self.assertEqual(page.inner_text(".ttt-turn-t"), w("ttt.ui.turn_you", "es"))
            self.assertEqual(page.inner_text(".ttt-side.is-p0 .ttt-side-name"), "Tú")
            self.assertEqual(page.inner_text(".ttt-side.is-p1 .ttt-side-name"), "Computadora")
            self.assertEqual(page.inner_text('.cm-subnav-row.is-games [aria-current="page"]').strip(), "Racimo")
            s = state(page)
            if s["st"]["turn"] == 1:            # (the computer starts this game: its card first)
                page.wait_for_function(f"() => {APP}.q && {APP}.q.phase === 'done'", timeout=8000)
                page.click(".ttt-cont")
                page.wait_for_function(DLG_SHUT)
            cell = state(page)["st"]["board"].index(-1)
            page.click(sq(cell))
            page.wait_for_function(DLG_OPEN)
            q = state(page)["q"]["data"]
            self.assertEqual(page.get_attribute(".ttt-q-main", "lang"), "es")
            self.assertEqual(page.inner_text(".ttt-q-main").strip(), q["q"]["es"])
            self.assertEqual(page.inner_text(".ttt-help").strip(), "Pide ayuda")
            self.assertEqual(page.inner_text(".ttt-q-who"), w("ttt.ui.q_for_you", "es"))
            self.assertEqual(page.evaluate(SIDEWAYS)["moved"], 0)
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Motion(unittest.TestCase):
    WIN = "#ttt=1&players=2&questions=0&start=p1&best=1"

    def play_win(self, page):
        for cell in (0, 3, 1, 4, 2):
            page.click(sq(cell))

    def test_with_and_without_reduced_motion(self):
        errors: list[str] = []
        # without reduced motion: the piece grows, the vine grows, the series' end has its celebration
        ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, reduced_motion="no-preference", timezone_id="America/Chicago")
        try:
            page = opened(ctx, PAGE["en"], errors, self.WIN)
            page.click(sq(0))
            self.assertEqual(page.evaluate(f"() => getComputedStyle(document.querySelector('{sq(0)} .ttt-pc')).animationName"), "ttt-grow")
            for cell in (3, 1, 4, 2):
                page.click(sq(cell))
            page.wait_for_function("() => document.querySelector('.ttt-app .ttt-vine').classList.contains('is-on')")
            self.assertEqual(page.get_attribute(".ttt-app .ttt-vine", "data-grow"), "1")
            self.assertEqual(page.evaluate("() => getComputedStyle(document.querySelector('.ttt-app .ttt-vine-path')).animationName"), "ttt-vine")
            self.assertGreater(page.evaluate("() => document.querySelectorAll('.ttt-party .ttt-confetti').length"), 10)
        finally:
            ctx.close()
        # with reduced motion (the profile's): the vine at once, no celebration
        ctx = new_context(1280, 900)
        try:
            page = opened(ctx, PAGE["en"], errors, self.WIN)
            self.play_win(page)
            page.wait_for_function("() => document.querySelector('.ttt-app .ttt-vine').classList.contains('is-on')")
            self.assertEqual(page.get_attribute(".ttt-app .ttt-vine", "data-grow"), "0")
            self.assertEqual(page.evaluate("() => document.querySelectorAll('.ttt-party .ttt-confetti').length"), 0)
            dur = page.evaluate(f"() => parseFloat(getComputedStyle(document.querySelector('{sq(0)} .ttt-pc')).animationDuration)")
            self.assertLess(dur, 0.01)
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Settings(unittest.TestCase):
    def test_names_the_link_and_when_a_change_starts(self):
        errors: list[str] = []
        ctx = new_context(1280, 900)
        try:
            page = opened(ctx, PAGE["en"], errors, "#ttt=1&players=2&questions=0&start=p1")
            page.fill("#ttt-name-0", "Ana")
            page.click("#ttt-name-1")
            page.keyboard.type("Team B")
            self.assertEqual(page.input_value("#ttt-name-1"), "Team B", "a space typed between the words stays")
            self.assertEqual(page.inner_text(".ttt-side.is-p0 .ttt-side-name"), "Ana")
            self.assertEqual(page.inner_text(".ttt-side.is-p1 .ttt-side-name"), "Team B")
            self.assertEqual(page.inner_text(".ttt-turn-t"), w("ttt.ui.turn_name", name="Ana"))
            page.click("text=" + w("games.ui.copy_link"))
            page.wait_for_function("() => location.hash.startsWith('#ttt=1')")
            link = page.evaluate("location.hash")
            self.assertIn("players=2", link)
            self.assertNotRegex(link, r"Ana|Team|names", "never the names in a link")
            # (the settings are saved a moment later: wait for them, never a fixed pause)
            page.wait_for_function("() => { const k = JSON.parse(localStorage.getItem('gv-games:tic-tac-toe') || 'null'); return !!k && !!k.s && !!k.s.names && k.s.names[1] === 'Team B'; }", timeout=5000)
            kept = page.evaluate("JSON.parse(localStorage.getItem('gv-games:tic-tac-toe'))")
            self.assertEqual(kept["s"]["names"], ["Ana", "Team B"])
            # before the first move: a change starts at once
            page.click("text=" + w("ttt.size_4"))
            self.assertEqual(page.evaluate("document.querySelectorAll('.ttt-app .ttt-sq').length"), 16)
            shown(page, ".ttt-play .ttt-pending", False)
            shown(page, "#setup .ttt-pending", False)
            # after a move: the next series — said on the board and in #setup
            page.click(sq(5))
            page.click("text=" + w("ttt.size_5"))
            shown(page, ".ttt-play .ttt-pending")
            shown(page, "#setup .ttt-pending")
            self.assertEqual(page.evaluate("document.querySelectorAll('.ttt-app .ttt-sq').length"), 16)
            page.click("#setup .ttt-pending button")
            shown(page, "#setup .ttt-pending", False)
            self.assertEqual(page.evaluate("document.querySelectorAll('.ttt-app .ttt-sq').length"), 25)
            self.assertEqual(page.get_attribute(".ttt-app .ttt-board", "aria-label"), w("ttt.ui.board", n=5, k=4))
            # the names come back on a reload with the link (from this browser)
            page.reload(wait_until="load")
            ready(page)
            self.assertEqual(page.input_value("#ttt-name-0"), "Ana")
            self.assertEqual(page.inner_text(".ttt-side.is-p1 .ttt-side-name"), "Team B")
            # each theme chip's icon is the core's
            pairs = page.evaluate("""() => [...document.querySelectorAll('.ttt-themes .chip')].map((c) =>
              [c.dataset.theme, c.querySelector('use').getAttribute('href').replace('#i-', ''), window.GVTicTacToe.THEME_ICONS[c.dataset.theme]])""")
            self.assertEqual(len(pairs), 9)
            for theme, drawn, core in pairs:
                self.assertEqual(drawn, core, theme)
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_too_few_cards_no_game(self):
        """(review L5) Every theme off: no card with any bank — no game, and the board's place says why in so many words
        (none, one, a few); one theme back on with enough cards: the game starts at once (nothing was played)."""
        errors: list[str] = []
        ctx = new_context(1280, 900)
        try:
            off = "grapevine,lavina,history,books,steps,traditions,concepts,service,fun"
            page = opened(ctx, PAGE["en"], errors, f"#ttt=1&players=2&questions=1&qlevel=hard&qlang=en&off={off}")
            self.assertTrue(state(page)["blocked"])
            # (x-show shows it in the next frame)
            page.wait_for_selector(".ttt-blocked", state="visible", timeout=3000)
            shown(page, ".ttt-app .ttt-turn", False)  # no turn line without a game
            shown(page, ".ttt-app .ttt-board", False)
            self.assertEqual(page.inner_text(".ttt-app .ttt-game-line"), "", "no 'Game 1 of 3' without a game")
            self.assertIn(w("ttt.blocked"), page.inner_text(".ttt-blocked"))
            self.assertEqual(page.inner_text(".ttt-blocked .gm-help").strip(), w("ttt.ui.cards_none"))
            self.assertIn("is-short", page.get_attribute("#ttt-ready", "class"))
            # each theme's count at every level (the chips' numbers): a theme with 1 or 2 cards somewhere says so in words
            counts = page.evaluate(f"""() => {{ const a = {APP}, T = window.GVTicTacToe, items = JSON.parse(document.getElementById('ttt-data').textContent).items;
              const out = {{}}; for (const lv of T.DIFFS) out[lv] = T.themeCounts(items, Object.assign({{}}, a.s, {{ qlevel: lv }})); return out; }}""")
            few = next(((lv, t, n) for lv, c in counts.items() for t, n in c.items() if 0 < n < 3), None)
            if few:
                lv, theme, n = few
                page.click(f'[aria-labelledby="ttt-qlevel-l"] button:nth-child({["easy", "medium", "hard"].index(lv) + 1})')
                page.click(f'.ttt-themes .chip[data-theme="{theme}"]')
                page.wait_for_function(f"() => {APP}.blocked && {APP}.readyNow().count === {n}")
                self.assertEqual(page.inner_text(".ttt-blocked .gm-help").strip(), w("ttt.ui.cards_short_one") if n == 1 else w("ttt.ui.cards_short", n=n))
                page.click(f'.ttt-themes .chip[data-theme="{theme}"]')
            # one theme back on, at Easy: enough cards — the game starts at once
            page.click('[aria-labelledby="ttt-qlevel-l"] button:first-child')
            page.click('.ttt-themes .chip[data-theme="steps"]')
            page.wait_for_function(f"() => !{APP}.blocked")
            page.wait_for_selector(".ttt-app .ttt-board", state="visible", timeout=3000)
            self.assertEqual(page.inner_text(".ttt-app .ttt-game-line"), w("ttt.ui.game_of", n=1, best=3))
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Layout(unittest.TestCase):
    # the boxes of #setup in the page's order: where they stand, and the room each has left under its last line
    BOXES = """() => { const o = document.querySelector('.ttt-setup').getBoundingClientRect();
      return { w: o.width, boxes: [...document.querySelectorAll('.ttt-setup .gm-group')].map((g) => { const r = g.getBoundingClientRect();
        const end = Math.max(...[...g.querySelectorAll('.gm-fields *')].filter((k) => k.getClientRects().length).map((k) => k.getBoundingClientRect().bottom));
        return { name: g.querySelector('.gm-legend').textContent.trim().replace(/\\s+/g, ' '), x: r.left - o.left, y: r.top - o.top, w: r.width, h: r.height,
          spare: r.bottom - parseFloat(getComputedStyle(g).paddingBottom) - end, wide: g.scrollWidth - g.clientWidth }; }) }; }"""

    def setup_at(self, width: int, lang: str, players: int = 1, text: int = 100, spacing: str = ""):
        """#setup in this window: its columns (lists of boxes, left to right) and the print box under them."""
        errors: list[str] = []
        ctx = new_context(width, 900, lang=lang, prefs={"text": text, **({"spacing": spacing} if spacing else {})})
        try:
            page = opened(ctx, PAGE[lang], errors, f"#ttt=1&players={players}")
            page.evaluate("() => document.getElementById('setup').scrollIntoView()")
            page.wait_for_function("() => document.fonts.status === 'loaded'")
            shown(page, "#ttt-name-1", players == 2)
            d = page.evaluate(self.BOXES)
            self.assertEqual(page.evaluate(SIDEWAYS)["moved"], 0, "never sideways")
            sizes = page.evaluate("() => [...document.querySelectorAll('.ttt-seg-size > button')].map((b) => Math.round(b.getBoundingClientRect().top))")
            self.assertEqual(len(set(sizes)), 1, "the board's three sizes on one row, never two and one")
            icons = page.evaluate("() => [...document.querySelectorAll('.ttt-name')].filter((n) => n.getClientRects().length).map((n) => [...n.querySelectorAll('.ttt-mini > svg')].filter((s) => getComputedStyle(s).display !== 'none').length)")
            self.assertEqual(icons, [1] * players, "one icon beside each name")
            self.assertEqual(errors, [])
        finally:
            ctx.close()
        *boxes, last = d["boxes"]
        self.assertTrue(last["name"].endswith(w("ttt.g_print", lang)), last["name"])
        cols: dict[int, list] = {}
        for b in boxes:
            cols.setdefault(round(b["x"]), []).append(b)
        for b in d["boxes"]:
            self.assertLessEqual(b["wide"], 0, f"nothing sticks out of {b['name']}")
        self.assertEqual([b["name"] for x in sorted(cols) for b in sorted(cols[x], key=lambda b: b["y"])], [b["name"] for b in boxes],
                         "the order on the screen, column by column, is the page's own")
        ends = [max(b["y"] + b["h"] for b in c) for c in cols.values()]
        self.assertAlmostEqual(last["w"], d["w"], delta=1, msg="Print a table set goes across the page")
        self.assertGreater(last["y"], max(ends), "…under every column")
        if len(cols) > 1:
            self.assertLessEqual(max(ends) - min(ends), 1.5, f"the columns end on one line: {ends}")
            for c in cols.values():
                self.assertAlmostEqual(c[0]["y"], 0, delta=1)
                for a, b in zip(c, c[1:]):
                    self.assertAlmostEqual(b["y"] - a["y"] - a["h"], 20 * text / 100, delta=1.5, msg=f"{b['name']} right under {a['name']}")
        return [cols[x] for x in sorted(cols)]

    def test_columns_without_empty_space(self):
        for lang in ("en", "es"):
            for width, want in ((390, [5]), (768, [5]), (1024, [2, 3]), (1255, [2, 3]), (1440, [2, 3]),
                                (1680, [1, 2, 2]), (1920, [1, 2, 2])):
                for players in (1, 2):
                    with self.subTest(lang=lang, width=width, players=players):
                        cols = self.setup_at(width, lang, players)
                        self.assertEqual([len(c) for c in cols], want, "boxes in each column")
                        # (measured: 60px at most for 1 player, 82px for 2 — it was 400px and more, beside the boxes)
                        for b in [b for c in cols for b in c]:
                            self.assertLessEqual(b["spare"], 100 if players == 1 else 120, f"{b['name']}: room to spare")

    def test_larger_text_gets_fewer_columns(self):
        for width, text, want in ((1440, 150, 1), (1920, 150, 2), (1920, 130, 2)):
            with self.subTest(width=width, text=text):
                self.assertEqual(len(self.setup_at(width, "es", 1, text)), want)

    def test_relaxed_spacing(self):
        for width, want in ((1280, 2), (1920, 3)):
            with self.subTest(width=width):
                self.assertEqual(len(self.setup_at(width, "en", 1, 100, "relaxed")), want)

    def test_the_print_boxs_choices_stand_on_one_row(self):
        """(third and fourth review, December 31, 2026) What to print, the sizes, the numbers of cards: each on one row from a
        phone on its side to a wide screen, and no row of them half empty but the last - whatever is chosen to print (a
        field hides, the others change places). A few widths looked at one by one had left 690-746, 800, 1280 and 1680 with
        a choice alone on a second row. One page, its window made wider step by step: every 20px, and every 3px around each
        limit in areas/tic-tac-toe.css."""
        # (what is wrong counts only if it is still so 20 frames later: a frame or two after a window's change the page
        # still stands as before)
        look = """() => new Promise((done) => {
          const seen = (e) => e.getClientRects().length > 0;
          const read = () => {
            const box = document.querySelector('.ttt-print-fields'), right = box.getBoundingClientRect().right, rows = [], wrong = [];
            const segs = [...document.querySelectorAll('.ttt-print-group .gm-seg')].filter(seen);
            for (const s of segs) if (new Set([...s.querySelectorAll('button')].filter(seen).map((b) => Math.round(b.getBoundingClientRect().top))).size !== 1) wrong.push(s.getAttribute('aria-labelledby'));
            // (the switch's row starts 11px higher than the field beside it: its words are level with the label)
            for (const f of [...box.children].filter(seen)) { const r = f.getBoundingClientRect(), row = rows[rows.length - 1];
              if (row && Math.abs(row.top - r.top) < 16) row.right = Math.max(row.right, r.right); else rows.push({ top: r.top, right: r.right }); }
            if (rows.slice(0, -1).some((r) => r.right < right - 1)) wrong.push('a row half empty');
            return { groups: segs.length, wrong }; };
          let n = 0; const frame = () => { const got = read(); got.wrong.length && ++n < 20 ? requestAnimationFrame(frame) : done(got); };
          requestAnimationFrame(frame); })"""
        limits = (690, 757, 809, 1136, 1256, 1351, 1618, 1773)
        widths = sorted({*range(540, 1921, 20), *(w for at in limits for w in range(at - 9, at + 10, 3))})
        for lang in ("en", "es"):
            errors: list[str] = []
            ctx = new_context(540, 900, lang=lang)
            try:
                page = opened(ctx, PAGE[lang], errors, "#ttt=1&players=1")
                page.wait_for_function("() => document.fonts.status === 'loaded'")
                for n, what, groups in ((3, "both", 3), (1, "board", 2), (2, "cards", 2)):
                    with self.subTest(lang=lang, what=what):
                        page.click(f'[aria-labelledby="ttt-pwhat-l"] button:nth-child({n})')
                        shown(page, '[aria-labelledby="ttt-psize-l"]', what != "cards")
                        shown(page, '[aria-labelledby="ttt-pcount-l"]', what != "board")
                        broken: dict[str, list[int]] = {}
                        for width in widths:
                            page.set_viewport_size({"width": width, "height": 900})
                            got = page.evaluate(look)
                            self.assertEqual(got["groups"], groups, width)
                            for name in got["wrong"]:
                                broken.setdefault(name, []).append(width)
                        self.assertEqual(broken, {}, "in which windows")
                self.assertEqual(errors, [])
            finally:
                ctx.close()

    def test_the_names_icons_are_the_set_in_play(self):
        errors: list[str] = []
        ctx = new_context(1280, 900)
        try:
            page = opened(ctx, PAGE["en"], errors, "#ttt=1&players=2&pieces=table")
            icons = page.evaluate("() => [...document.querySelectorAll('.ttt-names .ttt-mini > svg')].filter((s) => getComputedStyle(s).display !== 'none').map((s) => s.getAttribute('class'))")
            self.assertEqual(len(icons), 2, icons)
            for cls in icons:
                self.assertIn("is-table", cls)
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_what_is_clicked_stays_under_the_pointer(self):
        """(review, December 30, 2026) A click that opens a note or a question in one box must not move the clicked
        control away: the first three-column layout moved the Questions switch 20-49px, so a second click missed it."""
        top = "(el) => el.getBoundingClientRect().top"
        for width in (1024, 1440, 1680, 1920):
            for lang in ("en", "es"):
                with self.subTest(width=width, lang=lang):
                    errors: list[str] = []
                    ctx = new_context(width, 900, lang=lang)
                    try:
                        page = opened(ctx, PAGE[lang], errors, "#ttt=1&players=1&best=5")
                        page.wait_for_function("() => document.fonts.status === 'loaded'")

                        def click_there(sel: str, then: str):
                            """A real click in the middle of `sel`, 350px under the window's top; `then` comes true; how far it moved."""
                            el = page.locator(sel)
                            el.evaluate("(el) => window.scrollBy(0, el.getBoundingClientRect().top - 350)")
                            box = el.bounding_box()
                            x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
                            page.mouse.click(x, y)
                            page.wait_for_function(then, timeout=3000)
                            page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")
                            return x, y, abs(el.evaluate(top) - box["y"])

                        q = "#setup .ttt-g-twists .gm-field-row:first-child input"
                        x, y, moved = click_there(q, "() => !!document.querySelector('.ttt-cards-print').getClientRects().length")
                        self.assertLessEqual(moved, 4, "the Questions switch, turned off")
                        page.mouse.click(x, y)
                        self.assertTrue(page.is_checked(q), "a second click in the same place turns Questions on again")
                        page.mouse.click(x, y)
                        self.assertFalse(page.is_checked(q))
                        shown(page, ".ttt-cards-print")
                        what = '[aria-labelledby="ttt-pwhat-l"] button:nth-child(%d)'
                        for n, on in ((1, False), (2, True)):  # Board & pieces, then Question cards
                            moved = click_there(what % n, f"() => (getComputedStyle(document.querySelector('.ttt-cards-print')).visibility === 'visible') === {str(on).lower()}")[2]
                            self.assertLessEqual(moved, 4, f"What to print, choice {n}")
                        moved = click_there(".ttt-keep .gm-actions button:last-child", "() => !!document.querySelector('.ttt-keep .gm-confirm').getClientRects().length")[2]
                        self.assertLessEqual(moved, 4, "Start over, its question open")
                        self.assertEqual(errors, [])
                    finally:
                        ctx.close()

    def test_the_game_above_never_moves_the_settings(self):
        """(second review) The settings reached with the wheel, part of the game still in sight above: Questions adds the
        key to the themes under the board, a change in the middle of a game a notice — the switch stays where it is."""
        q = "#setup .ttt-g-twists .gm-field-row:first-child input"
        for hash_, played in (("#ttt=1&players=2&questions=1", False), ("#ttt=1&players=2&questions=0", True)):
            with self.subTest(played=played):
                errors: list[str] = []
                ctx = new_context(1366, 768)
                try:
                    page = opened(ctx, PAGE["en"], errors, hash_)
                    page.wait_for_function("() => document.fonts.status === 'loaded'")
                    if played:
                        page.click(sq(0))
                    page.evaluate("() => window.scrollBy(0, document.getElementById('setup').getBoundingClientRect().top - 130)")
                    box = page.locator(q).bounding_box()
                    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
                    was = page.is_checked(q)
                    for n in (1, 2):
                        page.mouse.click(x, y)
                        self.assertEqual(page.is_checked(q), was if n == 2 else not was, f"click {n} in the same place")
                        page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")
                        self.assertAlmostEqual(page.locator(q).bounding_box()["y"], box["y"], delta=4, msg=f"after click {n}")
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()


class WhoStarts(unittest.TestCase):
    def test_settings_before_the_first_move_never_hand_the_computer_the_board(self):
        """(review L2) The default game: 1 player, Take turns, Questions on. Settings changed in #setup before the first
        move start the series again — you still start, and nothing comes up over the settings; "The computer first"
        chosen there waits until the board is in sight; after a move, a change waits and #setup says so."""
        errors: list[str] = []
        ctx = new_context(1280, 900)
        try:
            page = opened(ctx, PAGE["en"], errors)
            self.assertEqual((state(page)["st"]["turn"], page.evaluate(f"{APP}.played")), (0, 0))
            page.evaluate("() => document.getElementById('setup').scrollIntoView()")
            # the computer's level, the cards' level, the computer's level again
            for where in ('[aria-labelledby="ttt-ai-l"] button:nth-child(3)', '[aria-labelledby="ttt-qlevel-l"] button:nth-child(2)',
                          '[aria-labelledby="ttt-ai-l"] button:nth-child(1)'):
                page.click(where)
                s = state(page)
                self.assertEqual((s["st"]["turn"], s["st"]["starter"], s["sr"]["games"], s["pending"]), (0, 0, 0, False), where)
            page.wait_for_timeout(900)
            self.assertFalse(page.evaluate(DLG_OPEN), "no card over the settings")
            self.assertEqual(page.evaluate(f"{APP}.played"), 0, "a game restarted before its first move is no game played")
            # the computer chosen to start: it waits while the board is out of sight
            page.click(f"#setup button:text-is('{w('ttt.ui.first_computer')}')")
            page.wait_for_timeout(1200)
            s = state(page)
            self.assertEqual((s["st"]["turn"], s["st"]["turns"], s["q"]), (1, 0, None))
            self.assertFalse(page.evaluate(DLG_OPEN))
            # still untouched: another change starts again at once (4 × 4)
            page.click(f"#setup button:has-text('{w('ttt.size_4')}')")
            self.assertEqual(page.evaluate("document.querySelectorAll('.ttt-app .ttt-sq').length"), 16)
            self.assertFalse(state(page)["pending"])
            # the board in sight: the computer opens the game (its card, then Continue)
            page.evaluate("() => document.querySelector('.ttt-app .ttt-board').scrollIntoView({ block: 'center' })")
            page.wait_for_function(f"() => {APP}.q && {APP}.q.phase === 'done'", timeout=8000)
            page.click(".ttt-cont")
            page.wait_for_function(DLG_SHUT)
            # a move was made: a change now waits, and #setup says so (in sight under the header)
            page.evaluate("() => document.getElementById('setup').scrollIntoView()")
            page.click(f"#setup button:has-text('{w('ttt.size_5')}')")
            self.assertTrue(state(page)["pending"])
            page.wait_for_selector("#setup .ttt-pending", state="visible", timeout=3000)
            box = page.evaluate("() => { const r = document.querySelector('#setup .ttt-pending').getBoundingClientRect(); return [r.top, r.bottom, innerHeight]; }")
            self.assertTrue(64 <= box[0] and box[1] <= box[2], f"the notice in sight, under the header: {box}")
            self.assertEqual(page.evaluate("document.querySelectorAll('.ttt-app .ttt-sq').length"), 16)
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_take_turns_counts_games_played(self):
        """Two players, Take turns: a game played (a move made) hands the next one to the other side; settings changed
        before a game's first move do not."""
        errors: list[str] = []
        ctx = new_context(1280, 900)
        try:
            page = opened(ctx, PAGE["en"], errors, "#ttt=1&players=2&questions=0&start=alternate&best=3")
            page.click(f"#setup button:has-text('{w('ttt.size_4')}')")
            page.click(f"#setup button:has-text('{w('ttt.size_3')}')")
            self.assertEqual(state(page)["st"]["starter"], 0, "the grapes start the first game, however many changes")
            for cell in (0, 3, 1, 4, 2):
                page.click(sq(cell))
            page.wait_for_selector(".ttt-next", state="visible", timeout=5000)
            page.click(".ttt-next")
            self.assertEqual(state(page)["st"]["starter"], 1, "the next game: the leaves start")
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class SeriesDeck(unittest.TestCase):
    def test_new_series_goes_on_through_the_same_deck(self):
        """(review L3) Best of 1: New series is the way on — the deck goes on with it, so no card comes back before
        every card in reach was dealt."""
        errors: list[str] = []
        ctx = new_context(1280, 900)
        try:
            page = opened(ctx, PAGE["en"], errors, "#ttt=1&players=2&questions=1&qlevel=easy&qlang=en&best=1&start=p1")
            seen, total = [], page.evaluate(f"{APP}.st.deck.all.length")
            self.assertGreaterEqual(total, 27)
            for _ in range(3):
                s = state(page)
                self.assertEqual(s["st"]["deck"]["round"], 1)
                seen += s["st"]["cards"]
                page.click(sq(4))                  # a move: the series is under way
                page.wait_for_function(DLG_OPEN)
                q = state(page)["q"]["data"]
                page.click(f'.ttt-choice[data-k="{q["right"]}"]')
                page.click(".ttt-cont")
                page.wait_for_function(DLG_SHUT)
                page.click(".ttt-new")
            self.assertEqual(len(seen), 27)
            self.assertEqual(len(set(seen)), 27, "no card dealt twice while the deck lasts")
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Presenting(unittest.TestCase):
    def test_the_live_region_stays_out_of_the_inert_page(self):
        """(review RB2) Presentation mode makes everything around the play area inert — never the site's live region,
        where every move is said."""
        errors: list[str] = []
        ctx = new_context(1280, 800)
        try:
            page = opened(ctx, PAGE["en"], errors, "#ttt=1&players=2&questions=0&start=p1")
            page.evaluate("() => GVGamesUI.announce('ready')")
            page.wait_for_function("() => !!document.querySelector('[data-gv-live]')")
            page.click(".ttt-present-btn")
            page.wait_for_function(f"() => {APP}.presenting")
            page.wait_for_function("() => !!document.querySelector('main[inert], header[inert], footer[inert], body > [inert]')")
            self.assertIsNone(page.evaluate("() => document.querySelector('[data-gv-live]').closest('[inert]') && 'inert'"),
                              "the live region is never made inert")
            page.click(sq(4))
            page.wait_for_function(f"(t) => ({LIVE})().includes(t)", arg=w("ttt.ui.turn_name", name=w("ttt.ui.team_leaves")), timeout=3000)
            page.click(".ttt-leave")
            page.wait_for_function(f"() => !{APP}.presenting", timeout=3000)
            self.assertEqual(page.evaluate("() => document.querySelectorAll('[inert]').length"), 0, "everything given back")
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_the_question_card_reads_from_the_back_of_the_room(self):
        """(round 52's final review G2 + G5) In presentation mode the question card grows with the screen — wide, the
        answers 24 px or more at 1920 x 1080 —, and the key under the board says what the squares' small icons mean."""
        errors: list[str] = []
        ctx = new_context(1920, 1080)
        try:
            page = opened(ctx, PAGE["en"], errors, "#ttt=1&players=2&questions=1&qlang=en&start=p1")
            themes = page.evaluate(f"() => {APP}.boardThemes()")
            self.assertTrue(themes)
            shown(page, ".ttt-app .ttt-key")
            self.assertEqual(page.evaluate("() => [...document.querySelectorAll('.ttt-app .ttt-key-i')].map((li) => li.dataset.theme)"), themes)
            self.assertEqual(page.evaluate("() => [...document.querySelectorAll('.ttt-app .ttt-key-i')].filter((li) => getComputedStyle(li.querySelector('.ttt-th.is-' + li.dataset.theme)).display !== 'none').length"),
                             len(themes), "each theme's own icon in the key")
            th = page.get_attribute(sq(4), "data-theme")
            # (round 52's fix check, F5) the theme's word in a label for the eyes (a mouse, the keyboard's focus) — never a
            # title, which a screen reader said after the square's name, the theme twice
            self.assertIsNone(page.get_attribute(sq(4), "title"), "no title: the square's name already says its theme")
            self.assertEqual(page.get_attribute(sq(4), "data-tip"), w("ttt.ui.theme_" + th))
            self.assertEqual((page.get_attribute(sq(4), "aria-label") or "").count(w("ttt.ui.theme_" + th)), 1, "the name says the theme once")
            page.hover(sq(4))
            self.assertEqual(page.evaluate(f"() => {{ const s = getComputedStyle(document.querySelector('{sq(4)}'), '::after'); return [s.display, s.content]; }}"),
                             ["block", '"' + w("ttt.ui.theme_" + th) + '"'], "hovered: the theme's word at the square's foot")
            page.click(".ttt-present-btn")
            page.wait_for_function(f"() => {APP}.presenting")
            shown(page, ".ttt-play .ttt-key")
            page.click(sq(4))
            page.wait_for_function(DLG_OPEN)
            page.wait_for_function("() => document.querySelectorAll('.ttt-dlg .ttt-choice').length >= 3")
            m = page.evaluate("""() => {
              const d = document.querySelector('.ttt-dlg').getBoundingClientRect();
              const px = (sel) => parseFloat(getComputedStyle(document.querySelector(sel)).fontSize);
              return { w: d.width, choice: px('.ttt-dlg .ttt-choice-t'), q: px('.ttt-dlg .ttt-q-text'), meta: px('.ttt-dlg .ttt-q-meta') };
            }""")
            self.assertGreaterEqual(m["w"], 1000, m)
            self.assertGreaterEqual(m["choice"], 24, m)
            self.assertGreaterEqual(m["meta"], 24, m)
            self.assertGreaterEqual(m["q"], 36, m)
            self.assertEqual(errors, [])
        finally:
            ctx.close()


    def test_the_theme_label_shows_the_whole_word(self):
        """(round 52's re-check) On a 5 x 5 board at an ordinary laptop size the label at a hovered square's foot shows its
        theme's whole word — wider than the square if need be, never cut — and stays inside the board, first and last
        column too; English and Spanish (the longest words: "The Traditions", «Las Tradiciones»)."""
        errors: list[str] = []
        for lang in ("en", "es"):
            ctx = new_context(1280, 800, lang=lang)
            try:
                page = opened(ctx, PAGE[lang], errors, "#ttt=1&players=2&questions=1&qlang=" + lang + "&start=p1&size=5")
                for i in range(25):
                    th = page.get_attribute(sq(i), "data-theme")
                    if not th:
                        continue
                    page.hover(sq(i))
                    m = page.evaluate("""(sel) => {
                      const b = document.querySelector(sel), s = getComputedStyle(b, '::after');
                      const c = document.createElement('canvas').getContext('2d');
                      c.font = s.fontWeight + ' ' + s.fontSize + ' ' + s.fontFamily;
                      const text = s.content.replace(/^"|"$/g, ''), w = parseFloat(s.width);
                      const need = c.measureText(text).width;
                      const r = b.getBoundingClientRect(), board = b.closest('.ttt-board').getBoundingClientRect();
                      const left = s.right !== 'auto' && s.left === 'auto' ? r.right - parseFloat(s.right) - w - 2 * parseFloat(s.paddingLeft) - 3
                        : r.left + parseFloat(s.left) - (s.transform !== 'none' ? (w + 2 * parseFloat(s.paddingLeft) + 3) / 2 : 0);
                      const outer = w + 2 * parseFloat(s.paddingLeft) + 3;
                      return { display: s.display, text, w, need, square: r.width, left, right: left + outer, bl: board.left, br: board.right,
                               overflow: s.overflow, ellipsis: s.textOverflow };
                    }""", sq(i))
                    with self.subTest(lang=lang, square=i, theme=th):
                        self.assertEqual(m["display"], "block", m)
                        self.assertEqual(m["text"], w("ttt.ui.theme_" + th, lang))
                        self.assertGreaterEqual(m["w"] + 0.5, m["need"], f"the whole word fits its label {m}")
                        self.assertNotEqual(m["ellipsis"], "ellipsis", m)
                        self.assertGreaterEqual(m["left"], m["bl"] - 1, f"inside the board {m}")
                        self.assertLessEqual(m["right"], m["br"] + 1, f"inside the board {m}")
            finally:
                ctx.close()
        self.assertEqual(errors, [])

    def test_a_card_in_both_languages_fits_a_1280x720_projector(self):
        """(round 52's fix check, F4) A 1280 x 720 projector in presentation mode, cards in both languages at Hard — the
        ones that did not fit (the help's and the keys' lines cut; after an answer the question scrolled away): each card
        fits with no scroll before and after an answer, the answers two by two and 20 px or more, the keys' line hidden
        (the keys still work: 2 answers it), the help's line smaller than the answers."""
        errors: list[str] = []
        for lang, ids in (("en", ("gv-discussion-topic", "hist-fbi-1946", "trad-seven-self-supporting")),
                          ("es", ("hist-toronto-1965", "gv-meeting-in-print", "trad-first-printed-1946"))):
            ctx = new_context(1280, 720, lang=lang)
            try:
                page = opened(ctx, PAGE[lang], errors, "#ttt=1&players=2&questions=1&qlang=both&qlevel=hard&start=p1&size=5")
                page.click(".ttt-present-btn")
                page.wait_for_function(f"() => {APP}.presenting")
                for cid in ids:
                    page.evaluate(f"""(id) => {{ const a = {APP}, st = JSON.parse(JSON.stringify(a.st));
                      st.cards[12] = id; if (Array.isArray(st.opts)) st.opts[12] = null; a.st = st; }}""", cid)
                    page.click(sq(12))
                    page.wait_for_function(DLG_OPEN)
                    page.wait_for_function("() => document.activeElement && document.activeElement.classList.contains('ttt-choice')", timeout=3000)
                    self.assertEqual(page.evaluate(f"() => {APP}.q.data.id"), cid)
                    fit = """() => { const d = document.querySelector('.ttt-dlg'), px = (s) => parseFloat(getComputedStyle(d.querySelector(s)).fontSize);
                      const c = [...d.querySelectorAll('.ttt-choice')].map((b) => b.getBoundingClientRect());
                      return { over: d.scrollHeight - d.clientHeight, choice: px('.ttt-choice-t'), hint: px('.ttt-help-hint'),
                        keys: d.querySelector('.ttt-q-keys').getClientRects().length, pairs: c.length > 1 && Math.abs(c[0].top - c[1].top) < 1 }; }"""
                    a = page.evaluate(fit)
                    self.assertLessEqual(a["over"], 1, f"{lang} {cid}: the card scrolls before an answer {a}")
                    self.assertGreaterEqual(a["choice"], 20, a)
                    self.assertLess(a["hint"], a["choice"], a)
                    self.assertEqual(a["keys"], 0, f"{lang} {cid}: the keys' line hidden {a}")
                    self.assertTrue(a["pairs"], f"{lang} {cid}: the answers two by two {a}")
                    right = page.evaluate(f"() => {APP}.q.data.right")
                    page.keyboard.press(str((right + 1) % 4 + 1))
                    page.wait_for_function("() => document.activeElement && document.activeElement.classList.contains('ttt-cont')", timeout=3000)
                    page.wait_for_timeout(100)
                    d = page.evaluate(fit)
                    self.assertLessEqual(d["over"], 1, f"{lang} {cid}: the card scrolls after an answer {d}")
                    page.keyboard.press("Enter")
                    page.wait_for_function(DLG_SHUT, timeout=3000)
            finally:
                ctx.close()
        self.assertEqual(errors, [])


class Phone(unittest.TestCase):
    def test_continue_and_the_verdict_in_sight_on_a_small_phone(self):
        """(round 52's final review G1) After an answer on a 360 x 640 phone, a Both card at Hard: Continue stays
        pinned inside the card's visible area, and the verdict scrolls into sight above it — above the pinned bar
        itself, not just its button (the fix check's F2: the verdict's last line ended a few px under the bar)."""
        errors: list[str] = []
        ctx = new_context(360, 640)
        try:
            page = opened(ctx, PAGE["en"], errors, "#ttt=1&players=2&questions=1&qlang=both&qlevel=hard&start=p1")
            page.click(sq(4))
            page.wait_for_function(DLG_OPEN)
            page.wait_for_function("() => document.activeElement && document.activeElement.classList.contains('ttt-choice')", timeout=3000)
            page.evaluate(f"() => {APP}.answer({APP}.firstChoice())")
            page.wait_for_function("() => document.activeElement && document.activeElement.classList.contains('ttt-cont')", timeout=3000)
            inside = """() => {
              const d = document.querySelector('.ttt-dlg').getBoundingClientRect();
              const r = (sel) => document.querySelector(sel).getBoundingClientRect();
              const c = r('.ttt-dlg .ttt-cont'), bar = r('.ttt-dlg .ttt-q-go'), s = r('.ttt-dlg .ttt-q-status');
              return c.top >= d.top - 1 && c.bottom <= d.bottom + 1 && s.top >= d.top - 1 && s.bottom <= bar.top + 1;
            }"""
            page.wait_for_function(inside, timeout=3000)
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_the_verdict_stays_in_sight_over_a_long_note(self):
        """(round 52's fix check, F2 + F3) A 320 x 568 phone at 150 % text, a Both card at Hard whose verdict and "Did
        you know?" note together are taller than the room above Continue: after a wrong answer the verdict ("Not quite
        — the answer is …") is in sight, whole, above the pinned bar — the note starts under it (it scrolls) — and it
        stays there a moment later (no margin arriving a frame late)."""
        errors: list[str] = []
        ctx = new_context(320, 568, prefs={"text": 150})
        try:
            page = opened(ctx, PAGE["en"], errors, "#ttt=1&players=2&questions=1&qlang=both&qlevel=hard&start=p1")
            page.evaluate(f"""() => {{ const a = {APP}, st = JSON.parse(JSON.stringify(a.st));
              st.cards[4] = 'hist-full-color-2009'; if (Array.isArray(st.opts)) st.opts[4] = null; a.st = st; }}""")
            page.click(sq(4))
            page.wait_for_function(DLG_OPEN)
            page.wait_for_function("() => document.activeElement && document.activeElement.classList.contains('ttt-choice')", timeout=3000)
            self.assertEqual(page.evaluate(f"() => {APP}.q.data.id"), "hist-full-color-2009")
            page.evaluate(f"() => {{ const a = {APP}; a.answer((a.q.data.right + 1) % a.q.data.choices.length); }}")
            page.wait_for_function("() => document.activeElement && document.activeElement.classList.contains('ttt-cont')", timeout=3000)
            seen = """() => {
              const d = document.querySelector('.ttt-dlg').getBoundingClientRect();
              const r = (sel) => document.querySelector(sel).getBoundingClientRect();
              const bar = r('.ttt-dlg .ttt-q-go'), s = r('.ttt-dlg .ttt-q-status'), n = r('.ttt-dlg .ttt-q-note');
              return { ok: s.top >= d.top - 1 && s.bottom <= bar.top + 1, tall: n.bottom - s.top > bar.top - d.top, below: n.top >= s.bottom - 1,
                text: document.querySelector('.ttt-dlg .ttt-q-status').textContent.trim() };
            }"""
            page.wait_for_function(f"() => ({seen})().ok", timeout=3000)
            page.wait_for_timeout(300)
            m = page.evaluate(seen)
            self.assertTrue(m["ok"], m)
            self.assertTrue(m["tall"], f"the verdict and the note do not fit together above Continue (the case to test) {m}")
            self.assertTrue(m["below"], m)
            self.assertTrue(m["text"].startswith(w("ttt.ui.wrong", a="")[:8]), m)
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_320px_at_150_percent_text(self):
        errors: list[str] = []
        for lang in ("en", "es"):
            ctx = new_context(320, 700, lang=lang, prefs={"text": 150})
            try:
                page = opened(ctx, PAGE[lang], errors, "#ttt=1&players=2&size=5&questions=1")
                s = page.evaluate(SIDEWAYS)
                self.assertEqual((s["moved"], s["wide"]), (0, []), lang)
                small = page.evaluate("() => [...document.querySelectorAll('.ttt-app .ttt-sq')].map((b) => b.getBoundingClientRect()).filter((r) => r.width < 44 || r.height < 44).length")
                self.assertEqual(small, 0, f"{lang}: every square 44px or more")
                page.click(sq(12))
                page.wait_for_function(DLG_OPEN)
                box = page.evaluate("() => { const r = document.querySelector('.ttt-dlg').getBoundingClientRect(); return [r.left, r.right, innerWidth]; }")
                self.assertTrue(box[0] >= 0 and box[1] <= box[2], f"{lang}: the dialog on the screen {box}")
            finally:
                ctx.close()
        self.assertEqual(errors, [])


class Offline(unittest.TestCase):
    def test_it_plays_offline_after_one_visit(self):
        why = worker_rewritten()
        if why:
            self.skipTest(why)
        errors: list[str] = []
        ctx = new_context(1280, 800, service_workers="allow")
        try:
            page = opened(ctx, PAGE["en"], errors)
            page.wait_for_function(WORKER_READY, timeout=30_000)
            files = page.evaluate("""() => [...document.querySelectorAll('script[src], link[rel="stylesheet"]')]
              .map((e) => e.src || e.href).filter((u) => u.startsWith(location.origin))""")
            self.assertTrue(any("/tic-tac-toe.js" in f for f in files) and any("/tic-tac-toe.css" in f for f in files))
            for u in [url(PAGE["en"]), *files]:
                page.wait_for_function(IN_CACHE, arg=u, timeout=20_000)
            page.close()
            ctx.set_offline(True)
            again = ctx.new_page()
            watch(again, errors, "offline")
            answered(again.goto(url(PAGE["en"]), wait_until="load", timeout=60_000), PAGE["en"])
            ready(again)
            s = state(again)
            if s["st"]["turn"] == 1:
                again.wait_for_function(f"() => {APP}.q && {APP}.q.phase === 'done'", timeout=8000)
                again.click(".ttt-cont")
                again.wait_for_function(DLG_SHUT)
            again.click(sq(state(again)["st"]["board"].index(-1)))
            again.wait_for_function(DLG_OPEN)
            self.assertTrue(again.inner_text("#ttt-q-h").strip())
            self.assertEqual([e for e in errors if "Failed to load resource" not in e], [])
        finally:
            ctx.set_offline(False)
            ctx.close()


# ---------------------------------------------------------------------------------------------------- print a table set
SHEETS = r"""() => [...document.querySelectorAll('#ttt-print > .gm-sheet')].map((a) => {
  const R = (e) => e.getBoundingClientRect(), sb = R(a), m = parseFloat(getComputedStyle(a).paddingTop);
  const strips = [...a.querySelectorAll('.gm-sheet-info')].filter((s) => s.getClientRects().length && getComputedStyle(s).display !== 'none');
  const inside = strips.every((s) => { const r = R(s); return r.left >= sb.left + m - 1 && r.right <= sb.right - m + 1 && r.bottom <= sb.bottom - m + 1
    && [...s.querySelectorAll('*')].every((e) => { const q = R(e); return !q.width || (q.right <= r.right + 1 && q.bottom <= r.bottom + 1); }); });
  const body = a.querySelector('.gm-sheet-body'), foot = a.querySelector('.gm-sheet-foot');
  const cards = [...a.querySelectorAll('.ttt-card')];
  const past = cards.filter((c) => { const r = R(c); return [...c.querySelectorAll('p, li, b, span')].some((e) => { const q = R(e);
    return q.width && (q.bottom > r.bottom + 0.5 || q.top < r.top - 0.5 || q.right > r.right + 0.5); }); }).map((c) => c.querySelector('.ttt-card-n').textContent);
  const how = a.querySelector('.ttt-phow'), meta = a.querySelector('.gm-sheet-meta'), ph = a.querySelector('.ttt-pieces-h');
  return { kind: a.dataset.kind, sub: a.querySelector('.gm-sheet-sub').textContent,
    metaLangs: [...meta.querySelectorAll('span')].map((e) => e.lang).join('+'), footOne: Math.abs(R(a.querySelector('.gm-sheet-copy')).top - R(meta).top) < 2,
    phLangs: ph ? [...ph.querySelectorAll('span')].map((e) => e.lang).join('+') : '', phOne: !ph || (ph.scrollHeight <= ph.clientHeight + 1 && ph.scrollWidth <= ph.clientWidth + 1
      && [...ph.querySelectorAll('span')].every((e) => e.getClientRects().length === 1)), lang: a.lang, title: a.querySelector('.gm-sheet-title').textContent, strips: strips.length, inside,
    over: Math.max(a.scrollHeight - a.clientHeight, a.scrollWidth - a.clientWidth, body.scrollHeight - body.clientHeight),
    stripOverFoot: strips.some((s) => R(s).bottom > R(foot).top + 1), copy: a.querySelector('.gm-sheet-copy').textContent,
    cards: cards.length, fit: cards.map((c) => c.dataset.fit).join(''), past,
    turned: [...new Set(cards.map((c) => getComputedStyle(c.querySelector('.ttt-card-ans')).transform))],
    choices: [...new Set(cards.map((c) => c.querySelectorAll('.ttt-card-opts > li').length))],
    langs: [...new Set(cards.map((c) => [...c.querySelectorAll('.ttt-card-q')].map((q) => q.lang).join('+')))],
    how: how ? how.dataset.fit : '', tiles: a.querySelectorAll('.ttt-tile').length, shapes: [...new Set([...a.querySelectorAll('.ttt-tile')].map((t) =>
      t.classList.contains('is-p0') + ':' + getComputedStyle(t.querySelector('.ttt-tile-sh')).borderRadius + ':' + getComputedStyle(t.querySelector('.ttt-tile-sh')).transform))],
    board: a.querySelectorAll('.ttt-pboard line').length, h: R(a).height };
})"""


def printed(page) -> list[dict]:
    """The pages the browser's own Print makes (beforeprint), measured in print media; the container emptied again."""
    page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
    page.emulate_media(media="print")
    try:
        return page.evaluate(SHEETS)
    finally:
        page.emulate_media(media="screen")
        page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")


class Print(unittest.TestCase):
    maxDiff = None

    def test_the_table_set_on_paper(self):
        # (lang of the page, the address's settings, pages, cards, piece set, the set's languages)
        cases = [
            ("en", "size=3&pieces=vine&qlevel=easy&pcode=K7Q2", 4, 18, ["en"]),
            ("es", "size=5&pieces=table&qlevel=medium&plang=es&paper=a4&pcode=K7Q2", 4, 18, ["es"]),
            ("en", "size=4&qlevel=hard&plang=both&pcount=36&pcode=K7Q2", 6, 36, ["en", "es"]),
            ("es", "size=3&pieces=table&qlevel=hard&plang=both&pcount=0&paper=a4&pcode=GV65", None, None, ["es", "en"]),
            ("en", "size=5&qlevel=hard&qlang=en&pwhat=cards&pcount=0&pcode=T3T3", None, None, ["en"]),
            ("en", "size=4&pwhat=board&plang=both&paper=a4", 1, 0, ["en", "es"]),
        ]
        errors: list[str] = []
        problems: list[str] = []
        ctx = new_context(1280, 900)
        try:
            for lang, h, pages, ncards, langs in cases:
                with self.subTest(lang=lang, hash=h):
                    page = opened(ctx, PAGE[lang], errors, "#ttt=1&players=2&" + h)
                    plan = page.evaluate(f"() => {{ const p = {APP}.plan(); return {{ total: p.total, cards: p.cards.length, choices: GVTicTacToe.CHOICES[{APP}.s.qlevel],"
                                         f" pieces: p.pieces, paper: p.paper, per: p.board ? p.board.per : 0 }}; }}")
                    copy = page.evaluate("() => GVGamesUI.copyright()")
                    got = printed(page)
                    if pages is not None:
                        self.assertEqual(len(got), pages)
                        self.assertEqual(plan["cards"], ncards)
                    self.assertEqual(len(got), plan["total"])
                    titles = {"en": "Three on the Vine", "es": "Tres en racimo"}
                    want_h = {"letter": 11, "a4": 297 / 25.4}[plan["paper"]] * 96
                    card_pages = [x for x in got if x["kind"] == "cards"]
                    for i, x in enumerate(got):
                        where = f"{h} page {i + 1} ({x['kind']})"
                        if x["strips"] != 1 or not x["inside"] or x["stripOverFoot"] or x["over"] > 1 or x["past"]:
                            problems.append(f"{where}: {x['strips']} strips, inside {x['inside']}, over {x['over']}, past {x['past']}")
                        self.assertEqual(x["title"], " · ".join(titles[L] for L in langs), where)
                        self.assertEqual((x["copy"], x["lang"]), (copy, langs[0]), where)
                        # (print review P2: a "both" set says which page it is in both languages, on one line beside the ©)
                        self.assertEqual((x["metaLangs"], x["footOne"]), ("+".join(langs), True), where)
                        self.assertTrue(want_h - 1.6 < x["h"] < want_h - 0.3, f"{where}: {x['h']} of {want_h:.1f}")
                        if x["kind"] == "board":
                            self.assertEqual(i, 0, "the board first")
                            self.assertEqual((x["tiles"], x["how"]), (2 * plan["per"], "1"), where)
                            self.assertGreater(x["board"], 3)
                            # (P2: the size and the pieces' line in every language of the set; the pieces' line one line)
                            n = x["board"] // 2 + 1
                            for L in langs:
                                self.assertIn(w(f"ttt.sheet.size_{n}", L).split(", ")[-1], x["sub"], where)
                            self.assertEqual((x["phLangs"], x["phOne"]), ("+".join(langs), True), where)
                            # a circle for the first side, a diamond (a turned square) for the second: never colour alone
                            self.assertEqual(len(x["shapes"]), 2, x["shapes"])
                            self.assertTrue(any(sh.startswith("true:50%") for sh in x["shapes"]), x["shapes"])
                            self.assertTrue(any(sh.startswith("false:") and "matrix(0.7" in sh for sh in x["shapes"]), x["shapes"])
                        else:
                            self.assertEqual(x["fit"], "1" * x["cards"], f"{where}: every card's words fit")
                            self.assertEqual(x["turned"], ["matrix(-1, 0, 0, -1, 0, 0)"], f"{where}: the answer upside down")
                            self.assertEqual(x["choices"], [plan["choices"]])
                            self.assertEqual(x["langs"], ["+".join(langs)], where)
                    self.assertEqual([x["cards"] for x in card_pages[:-1]], [8] * (len(card_pages) - 1) if card_pages else [])
                    if card_pages:
                        self.assertTrue(1 <= card_pages[-1]["cards"] <= 8)
                        self.assertEqual(sum(x["cards"] for x in card_pages), plan["cards"])
                    if h.startswith("size=4&qlevel=hard"):
                        # Chrome's own document: exactly these pages, none blank (it fires beforeprint itself)
                        page.emulate_media(media="print")
                        pdf = page.pdf(prefer_css_page_size=True)
                        page.emulate_media(media="screen")
                        self.assertEqual(len(re.findall(rb"/Type\s*/Page(?![A-Za-z])", pdf)), len(got))
                    page.close()
            self.assertEqual(problems[:20], [])
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_the_form_the_switch_and_print(self):
        errors: list[str] = []
        ctx = new_context(1280, 900)
        ctx.add_init_script("window.print = () => { window.__printed = (window.__printed || 0) + 1; };")
        try:
            page = opened(ctx, PAGE["en"], errors, "#ttt=1&players=2&questions=0&start=p1&pcode=K7Q2")
            sw = page.locator("#ttt-printset input.gm-info-switch")
            self.assertTrue(sw.is_checked() and sw.is_disabled(), "the strip on every page: greyed out and on (round 44)")
            pool = page.evaluate(f"() => {APP}.plan().pool")
            # (the words as they are: #setup is under the fold, where the browser may skip drawing it — innerText reads "")
            self.assertEqual(page.text_content("#ttt-printset [aria-labelledby='ttt-pcount-l'] button:last-child"), w("ttt.ui.pcount_all", n=pool))
            line = page.text_content("#ttt-printset .gm-sheet-line")
            self.assertEqual(line, w("ttt.ui.print_line", pages=w("games.ui.pages_many", n=4, paper=w("games.ui.paper_letter")),
                                     what=w("ttt.ui.print_what_both", n=18)))
            # a move, then print settings: the game on the screen goes on (never "the next series")
            page.click(sq(4))
            # (print review PR-1: with Questions off, Question cards stay open for the printed cards — and a change there
            # never asks for a new series)
            self.assertFalse(page.is_disabled("#ttt-cards"))
            shown(page, "#ttt-cards .ttt-cards-print")
            page.click("#ttt-cards [aria-labelledby='ttt-qlevel-l'] button:nth-child(2)")
            self.assertEqual((page.evaluate(f"() => {APP}.s.qlevel"), page.evaluate(f"() => {APP}.pending")), ("medium", False))
            page.click("#ttt-cards [aria-labelledby='ttt-qlevel-l'] button:nth-child(1)")
            page.click(f"#ttt-printset button:has-text('{w('ttt.pwhat_cards')}')")
            shown(page, f"#ttt-printset button:has-text('{w('ttt.psize_5')}')", False)  # no board, no board size
            page.click(f"#ttt-printset button:has-text('{w('games.ui.paper_a4')}')")
            shown(page, ".ttt-play .ttt-pending", False)
            self.assertEqual(state(page)["st"]["board"][4], 0, "the grape stays on the board")
            self.assertEqual(page.text_content("#ttt-printset .gm-sheet-line"),
                             w("ttt.ui.print_line", pages=w("games.ui.pages_many", n=3, paper=w("games.ui.paper_a4")), what=w("ttt.ui.print_what_cards", n=18)))
            # the code: a bad one is said and changes nothing; a good one deals another set
            first = page.evaluate(f"() => {APP}.plan().cards.map((c) => c.id).join()")
            page.fill("#ttt-pcode", "O0I1")
            page.press("#ttt-pcode", "Enter")
            self.assertEqual(page.get_attribute("#ttt-pcode", "aria-invalid"), "true")
            shown(page, "text=" + w("games.ui.code_bad"))
            self.assertEqual(page.evaluate(f"() => {APP}.s.pcode"), "K7Q2")
            page.fill("#ttt-pcode", "t3t3")
            page.press("#ttt-pcode", "Enter")
            self.assertEqual((page.evaluate(f"() => {APP}.s.pcode"), page.input_value("#ttt-pcode")), ("T3T3", "T3T3"))
            self.assertNotEqual(page.evaluate(f"() => {APP}.plan().cards.map((c) => c.id).join()"), first)
            page.click(f"#ttt-printset button:has-text('{w('games.ui.new_code')}')")
            self.assertRegex(page.evaluate(f"() => {APP}.s.pcode"), r"^[A-HJKMNP-Z2-9]{4}$")
            # Print: GVGamesUI.print — the paper's @page, only the set on paper; back as it was on afterprint
            # (from the keyboard: the button keeps the focus — aria-disabled while busy, print review P3)
            page.focus(".ttt-print-btn")
            page.keyboard.press("Enter")
            page.wait_for_function("() => window.__printed === 1", timeout=10_000)
            self.assertEqual(page.get_attribute(".ttt-print-btn", "aria-disabled"), "true")
            at = page.evaluate("""() => ({ attr: document.documentElement.getAttribute('data-print'), page: (document.getElementById('gm-page') || {}).textContent || '',
                                   sheets: document.querySelectorAll('#ttt-print > .gm-sheet').length })""")
            self.assertEqual((at["attr"], at["sheets"]), ("tic-tac-toe", 3))
            self.assertIn("A4 portrait", at["page"])
            page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
            page.wait_for_function("() => !document.documentElement.hasAttribute('data-print') && !document.querySelector('#ttt-print > *')")
            self.assertFalse(page.evaluate(f"() => {APP}.busy"))
            self.assertTrue(page.evaluate("() => document.activeElement === document.querySelector('.ttt-print-btn')"), "the focus stays on Print")
            # cards only, every theme off: nothing to print, said in so many words
            off = "grapevine,lavina,history,books,steps,traditions,concepts,service,fun"
            page.evaluate("(h) => { location.hash = h; }", f"#ttt=1&players=2&questions=0&pwhat=cards&off={off}&pcode=K7Q2")
            page.wait_for_function(f"() => {APP}.s.off.length === 9")
            self.assertTrue(page.is_disabled(".ttt-print-btn"))
            self.assertEqual(page.text_content(".ttt-print-note"), w("ttt.ui.print_none"))
            shown(page, "#ttt-printset .gm-sheet-line", False)
            # the browser's own Print then: one short page that says so, never the game's screen (print review P4)
            page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
            page.emulate_media(media="print")
            try:
                got = page.evaluate("""() => { const n = document.querySelector('.ttt-print-empty');
                  return { text: n.innerText, others: [...document.querySelectorAll('main *')].filter((e) => e.getClientRects().length && !n.contains(e) && !e.contains(n)).length }; }""")
            finally:
                page.emulate_media(media="screen")
                page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
            self.assertEqual(got["others"], 0)
            self.assertIn(w("ttt.ui.print_none"), got["text"])
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_without_javascript_the_sample_prints_alone(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, java_script_enabled=False, service_workers="block")
                try:
                    page = ctx.new_page()
                    answered(page.goto(url(PAGE[lang]), wait_until="load", timeout=60_000), PAGE[lang])
                    page.emulate_media(media="print")
                    r = page.evaluate("""() => { const a = document.querySelector('.gm-sample .gm-sheet'), b = a.getBoundingClientRect();
                      const shown = [...document.querySelectorAll('main *')].filter((e) => e.getClientRects().length && !a.contains(e) && !e.contains(a));
                      return { top: b.top, h: b.height, tiles: a.querySelectorAll('.ttt-tile').length, strip: a.querySelectorAll('.gm-sheet-info').length,
                               copy: a.querySelector('.gm-sheet-copy').textContent, board: a.querySelector('.ttt-pboard').getAttribute('aria-label'),
                               others: shown.length, over: a.scrollHeight - a.clientHeight }; }""")
                    self.assertEqual((r["tiles"], r["strip"], r["over"], r["others"]), (12, 1, 0, 0))
                    self.assertLess(abs(r["top"]), 1, "at the paper's very top")
                    self.assertTrue(r["copy"].startswith("©"))
                    self.assertEqual(r["board"], w("ttt.sheet.board", lang, n=3))
                    self.assertEqual(len(re.findall(rb"/Type\s*/Page(?![A-Za-z])", page.pdf(prefer_css_page_size=True))), 1, "one page")
                finally:
                    ctx.close()


if __name__ == "__main__":
    unittest.main()
