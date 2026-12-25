"""Round 43 · Watch's grid is always full, in a real browser (tests/browser/__init__.py says how to run these; the site
server, the browser and the helpers are test_site_in_browser.py's; tests/test_r43_watch.py has the offline checks, and
tests/test_r41_watch.py the small model of the filters — Model — that the videos expected here come from, whatever the
day's videos are). The owner: "when a monitor is wide it leaves a empty box … whatever grid the page displays is always
full". What a person sees is measured on the cards themselves: the grid's computed columns, how many cards stand in
its last row, the status line, "Load more".

  * EveryWidth    — 320 to 3840px wide (the owner's wide monitors among them: 1800, 1920, 2560, 3840), English and Spanish,
                    100 %, 130 % and 150 % text, light and dark: the most full rows 24 cards fill (24 in one to four
                    columns, 20 in five), the newest videos in order, no empty place in the last row, the status the number
                    on the screen, nothing scrolling sideways.
  * BeforeTheScript — the same without JavaScript (the status line's number drawn by the stylesheet: 20 on a wide screen)
                    and in the moment before Alpine and media.js: the same cards at the same places when they take over
                    (layout shift about 0).
  * LoadMore      — 1920 and 1440px, with the keyboard: a page more each time (20, 24), full rows, the status, the keyboard on the
                    first new card, on the screen, the view not jumping back; on to the end of the list (a filter's):
                    only its last row may be short, "Load more" gone; the list not answering: the grid as it was, the
                    button there (with the keyboard) to try again, and the message under it.
  * Resized       — a window 1920 → 1440 → 1920px, before and after "Load more", 1440 → 1920 and back, 1024 and a phone's
                    width: full rows each time, the first page never over 24 and nothing downloaded for it (nor a
                    message when the list does not answer), never fewer than "Load more" asked for; the keyboard on one of
                    the last four of the 24 and the window made wider: it stays on its card (25), the list held back or not
                    answering: the 24 stay; the text size changed on the page (150 % is four columns at 1920px): the
                    same; no error of the page's (nor the browser's own about a ResizeObserver).
  * Player        — a video opened, the window made wider (and back) while it plays: closing it gives the keyboard back
                    to the card it was opened from — also one of the last four of the 24, in the browser's grid by then,
                    one that only filled up the row, and one opened while the full list was on its way.
  * Filters       — 1920px: every chip, language, length and year: full rows or the list's end, the status the model's; the
                    reset (20 again); a link whose full list is held back: the room of the cards that then come.

The module takes about 80 s on a Windows PC (one browser, one site server: test_site_in_browser.py's).
"""
from __future__ import annotations

import json
import unittest

from browser.test_r41_watch import CLS_JS, FRAMES, LOAD_MORE, Site, opened, pre, pw_timeout, reset_in_row
from browser.test_site_in_browser import S, SIDEWAYS, answered, new_context, setUpModule, tearDownModule, url  # noqa: F401
from test_r41_watch import KINDS, State, word

PAGE = 24
# the grid on the screen: its columns as computed, the cards it shows (their videos, in order), how many stand in its last
# row; the ruler's columns; the status line as drawn (its number is a pseudo-element's on a wide page without the
# script), "Load more" on the screen
GRID = r"""() => {
  const g = [...document.querySelectorAll('.watch-cards')].find((x) => !x.hasAttribute('data-watch-ruler') && x.offsetParent !== null);
  const cards = g ? [...g.children].filter((c) => c.tagName === 'ARTICLE' && c.offsetParent !== null) : [];
  const last = cards.length ? cards[cards.length - 1].getBoundingClientRect().top : 0;
  const cols = (el) => (el ? getComputedStyle(el).gridTemplateColumns.split(' ').length : 0);
  const n = document.querySelector('#videos .watch-n'), status = document.querySelector('#videos [x-ref=status] > span');
  const drawn = n && getComputedStyle(n, '::after').content.replace(/"/g, '');
  const words = !status ? '' : n && drawn && drawn !== 'none' && drawn !== 'normal'
    ? [...status.childNodes].map((c) => (c === n ? drawn : c.textContent)).join('') : status.textContent;
  return { cols: cols(g), ruler: cols(document.querySelector('[data-watch-ruler]')), n: cards.length,
           last: cards.filter((c) => Math.abs(c.getBoundingClientRect().top - last) < 2).length, status: words.trim(), ssr: !!g && g.hasAttribute('data-watch-ssr'),
           ids: cards.map((a) => { const m = /(?:v=|shorts\/)([\w-]{11})/.exec((a.querySelector('h3 a') || {}).href || ''); return m ? m[1] : '?'; }),
           at: cards.map((c) => { const r = c.getBoundingClientRect(); return [r.left, r.top + scrollY, r.width, r.height].map(Math.round).join(' '); }),
           more: [...document.querySelectorAll('#videos [x-ref=more] button')].some((b) => b.offsetParent !== null) };
}"""
FULL = "([n, total, word]) => { const g = (" + GRID + ")(); return g.n === n && g.status === word && (n === total || g.last === g.cols) && g.more === (n < total); }"
ERRORS = "(() => { window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message))); })();"
# the keyboard: which card's link (or Share button) has it (1-based; 0: none), and whether it is on the screen
KEYS_AT = r"""() => { const a = document.activeElement, card = a && a.closest ? a.closest('article.vid-card') : null;
  const vis = [...document.querySelectorAll('#videos article.vid-card')].filter((c) => c.offsetParent !== null), r = a ? a.getBoundingClientRect() : null;
  return { card: card ? vis.indexOf(card) + 1 : 0, what: a ? a.tagName : '', seen: !!r && r.top >= 0 && r.bottom <= innerHeight }; }"""


def rows_of(cols: int, total: int) -> int:
    """How many cards a page starts with: the most full rows 24 fill; a list of 24 or fewer whole."""
    return total if total <= PAGE else PAGE - PAGE % cols


def total_of(lang: str = "en", st: State | None = None) -> int:
    return len(Site.of(lang)["model"].view(st or State())[0])


class Case(unittest.TestCase):
    def full(self, page, n: int, total: int, what: str, lang: str = "en", timeout: int = 10_000) -> dict:
        """Until the page shows n of total: the status, every row full while there are more, "Load more" while there are."""
        status = word("media.showing", lang, n=n, total=total)
        try:
            page.wait_for_function(FULL, arg=[n, total, status], timeout=timeout)
        except pw_timeout():
            g = page.evaluate(GRID)
            g.pop("ids"), g.pop("at")
            self.fail(f"{what}: not {n} of {total} in full rows: {g}")
        g = page.evaluate(GRID)
        self.assertEqual(g["ruler"], g["cols"], f"{what}: the ruler's columns are the grid's")
        return g


class EveryWidth(Case):
    CASES = [(w, h, "en", 100, None) for w, h in ((320, 640), (390, 844), (768, 1024), (1024, 768), (1280, 800), (1440, 900), (1799, 900), (1800, 900),
                                                    (1920, 1080), (2560, 1440), (3840, 2160))] + [
        (1920, 1080, "es", 100, "dark"), (2560, 1440, "es", 130, "dark"), (1800, 900, "en", 130, None), (1920, 1080, "en", 150, "dark"),
        (2100, 1200, "es", 150, None), (3840, 2160, "en", 150, None), (320, 640, "es", 150, "dark"), (1024, 768, "en", 150, None)]

    def test_no_empty_place_in_the_last_row(self):
        errors: list[str] = []
        seen = set()
        for w, h, lang, text, theme in self.CASES:
            ctx = new_context(w, h, lang=lang, theme=theme, prefs={"text": text} if text != 100 else None)
            try:
                with self.subTest(width=w, lang=lang, text=text, theme=theme):
                    page = opened(ctx, pre(lang) + "watch/", errors)
                    total = total_of(lang)
                    cols = page.evaluate(GRID)["cols"]
                    g = self.full(page, rows_of(cols, total), total, f"{w}px", lang)
                    self.assertTrue(g["n"] == total or 15 <= g["n"] <= PAGE, g["n"])
                    self.assertEqual(g["ids"], [v["id"] for v in Site.of(lang)["model"].view(State())[0]][:g["n"]], "the newest, in order")
                    self.assertTrue(g["ssr"], "the server's cards: nothing downloaded for it")
                    side = page.evaluate(SIDEWAYS)
                    self.assertLessEqual((side["moved"], side["scrollWidth"] - side["width"]), (0, 0), side["wide"])
                    seen.add(cols)
            finally:
                ctx.close()
        self.assertEqual(seen, {1, 2, 3, 4, 5}, "the widths here are every number of columns the grid can have")
        self.assertEqual(errors, [])


class BeforeTheScript(Case):
    def test_without_javascript(self):
        for w in (1440, 1800, 1920, 2560):
            ctx = S["browser"].new_context(viewport={"width": w, "height": 900}, java_script_enabled=False, reduced_motion="reduce", service_workers="block")
            try:
                with self.subTest(width=w):
                    page = ctx.new_page()
                    answered(page.goto(url("es/watch/"), wait_until="load", timeout=60_000), "es/watch/")
                    g, total = page.evaluate(GRID), total_of("es")
                    n = rows_of(g["cols"], total)
                    self.assertEqual((g["n"], g["status"], g["last"] == g["cols"] or n == total),
                                     (n, word("media.showing", "es", n=n, total=total), True), g)
                    self.assertEqual(g["cols"], 5 if w >= 1800 else 4)
                    self.assertFalse(g["more"], "Load more needs JavaScript")
            finally:
                ctx.close()

    def test_nothing_moves_when_the_script_takes_over(self):
        errors: list[str] = []
        for w, h in ((1920, 1080), (2560, 1440), (1440, 900)):
            ctx = new_context(w, h)
            ctx.add_init_script(CLS_JS)
            held: list = []
            # (Alpine, the last of the page's scripts, held back: media.js waits for it, the page is drawn)
            ctx.route("**/alpine*.js*", lambda route: held.append(route))
            try:
                with self.subTest(width=w):
                    page = ctx.new_page()
                    page.on("pageerror", lambda e: errors.append(str(e).splitlines()[0][:200]))
                    page.goto(url("watch/"), wait_until="commit", timeout=60_000)
                    page.wait_for_function("() => document.querySelector('#videos [x-ref=more]') && document.fonts.status === 'loaded' && document.querySelectorAll('.vid-card').length >= 1", timeout=20_000)
                    page.wait_for_function(FRAMES)
                    page.evaluate("() => document.getElementById('videos').scrollIntoView({ block: 'start', behavior: 'instant' })")
                    page.wait_for_function(FRAMES)
                    before = page.evaluate(GRID)
                    for _ in range(100):
                        if held:
                            break
                        page.wait_for_function(FRAMES)
                    self.assertTrue(held, "Alpine was asked for")
                    self.assertTrue(page.evaluate("() => !!document.querySelector('[data-watch-fill]')"), "the script has not started")
                    page.evaluate("() => { window.__cls = 0; }")
                    for r in held:
                        r.continue_()
                    page.wait_for_function("() => !document.querySelector('[data-watch-fill]')", timeout=20_000)
                    page.wait_for_function(FRAMES)
                    after = page.evaluate(GRID)
                    self.assertEqual([before[k] for k in ("cols", "n", "ids", "status")], [after[k] for k in ("cols", "n", "ids", "status")])
                    y = [int(a["at"][0].split()[1]) for a in (before, after)]       # (the filter card shows with the script: not the cards' doing)
                    self.assertEqual([" ".join(str(int(v) - (y[0] if i == 1 else 0)) for i, v in enumerate(p.split())) for p in before["at"]],
                                     [" ".join(str(int(v) - (y[1] if i == 1 else 0)) for i, v in enumerate(p.split())) for p in after["at"]], "every card where it was")
                    self.assertLess(page.evaluate("() => window.__cls"), 0.02, f"{w}px: the page moved as the script took over")
            finally:
                ctx.close()
        self.assertEqual(errors, [])


class LoadMore(Case):
    def test_a_page_at_a_time_with_the_keyboard(self):
        total = total_of()
        if total <= 60:
            self.skipTest("the default view has 60 videos or fewer")
        errors: list[str] = []
        for w, h, step in ((1920, 1080, 20), (1440, 900, 24)):
            ctx = new_context(w, h)
            try:
                with self.subTest(width=w):
                    page = opened(ctx, "watch/", errors)
                    self.full(page, step, total, f"{w}px")
                    btn = page.locator("#videos button", has_text=word("media.load_more", "en"))
                    for k in (2, 3):
                        btn.scroll_into_view_if_needed()
                        btn.focus()
                        y = page.evaluate("() => scrollY")
                        page.keyboard.press("Enter")
                        g = self.full(page, step * k, total, f"{w}px: Load more", timeout=20_000)
                        self.assertEqual(g["ids"], [v["id"] for v in Site.of("en")["model"].view(State())[0]][:step * k])
                        try:
                            page.wait_for_function("(n) => { const k = (" + KEYS_AT + ")(); return k.card === n && k.seen; }", arg=step * (k - 1) + 1, timeout=10_000)
                        except pw_timeout():
                            self.fail(f"{w}px: the keyboard is not on the first new card, on the screen: {page.evaluate(KEYS_AT)}")
                        page.wait_for_function(FRAMES)
                        self.assertGreaterEqual(page.evaluate("() => scrollY"), y - 2, "the view went up")
            finally:
                ctx.close()
        self.assertEqual(errors, [])

    def test_a_list_that_does_not_answer(self):
        total = total_of()
        if total <= 48:
            self.skipTest("the default view has 48 videos or fewer")
        errors: list[str] = []
        for w, step, lang in ((1920, 20, "en"), (1440, 24, "es")):
            ctx = new_context(w, 1000, lang=lang)
            ctx.add_init_script(ERRORS)
            answer, asked = {"ok": False}, []

            def index(route):
                asked.append(1)
                route.continue_() if answer["ok"] else route.fulfill(status=503, body="")
            ctx.route("**/videos-index.json", index)
            try:
                with self.subTest(width=w):
                    page = opened(ctx, pre(lang) + "watch/", errors)
                    before = self.full(page, step, total_of(lang), f"{w}px", lang)
                    btn = page.locator("#videos button", has_text=word("media.load_more", lang))
                    under = page.locator("#videos [x-ref=more] p")
                    self.assertFalse(under.is_visible())
                    btn.scroll_into_view_if_needed()
                    btn.focus()
                    for press in (1, 2):
                        before_it = len(asked)
                        page.keyboard.press("Enter")
                        page.wait_for_function("() => document.querySelector('#videos [x-ref=more] button').getAttribute('aria-busy') === 'false'")
                        under.wait_for(state="visible", timeout=20_000)
                        self.assertEqual(under.inner_text().strip(), word("media.index_error", lang))
                        g = self.full(page, step, total_of(lang), f"{w}px: Load more, no list", lang)
                        self.assertEqual((g["ids"], g["ssr"]), (before["ids"], True), "the grid as it was")
                        self.assertEqual(page.evaluate("() => document.activeElement.textContent.trim()"), word("media.load_more", lang), "the keyboard")
                        if press == 2:                               # (the first may wait for the page's own try, near the list's end)
                            self.assertEqual(len(asked), before_it + 1, "one more try")
                    answer["ok"] = True
                    page.keyboard.press("Enter")
                    self.full(page, 2 * step, total_of(lang), f"{w}px: Load more, the list loads", lang, timeout=20_000)
                    self.assertFalse(under.is_visible())
                    page.wait_for_function("(n) => (" + KEYS_AT + ")().card === n", arg=step + 1, timeout=10_000)
                    self.assertEqual(page.evaluate("() => window.__errors"), [])
            finally:
                ctx.close()
        self.assertEqual(errors, [])

    def test_the_end_of_a_list(self):
        # a year of 25 to 110 videos: full rows to its end, where the last row may be short and Load more is gone
        m = Site.of("en")["model"]
        years = {y: n for y in Site.of("en")["init"].get("years", []) if PAGE < (n := len(m.view(State(year=y))[0])) <= 110}
        if not years:
            self.skipTest("no year of 25 to 110 videos")
        year, total = max(years.items(), key=lambda x: x[1] % 5)
        errors: list[str] = []
        ctx = new_context(1920, 1080)
        try:
            page = opened(ctx, f"watch/?year={year}#videos", errors)
            for n in [*range(20, total, 20), total]:
                g = self.full(page, n, total, f"{year}, {n} cards", timeout=20_000)
                if n < total:
                    page.locator("#videos button", has_text=word("media.load_more", "en")).click()
            self.assertEqual(g["last"], total % 5 or 5, "the list's end")
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Resized(Case):
    def size(self, page, w: int) -> None:
        page.set_viewport_size({"width": w, "height": 1000})
        page.wait_for_function("(w) => innerWidth === w", arg=w, timeout=5_000)

    def test_wider_and_narrower(self):
        total = total_of()
        if total <= 60:
            self.skipTest("the default view has 60 videos or fewer")
        errors: list[str] = []
        ctx = new_context(1920, 1000)
        ctx.add_init_script(ERRORS)
        try:
            page = opened(ctx, "watch/", errors)
            self.full(page, 20, total, "1920px")
            for w, n in ((1440, 24), (1920, 20), (1024, 24), (768, 24), (390, 24), (1920, 20), (1800, 20), (1799, 24), (2560, 20)):
                self.size(page, w)
                g = self.full(page, n, total, f"→ {w}px")
                self.assertTrue(g["ssr"], "the server's cards are enough")
            self.size(page, 1920)
            page.locator("#videos button", has_text=word("media.load_more", "en")).click()
            self.full(page, 40, total, "Load more", timeout=20_000)
            for w, n in ((1440, 40), (1024, 42), (1440, 40), (1920, 40)):
                self.size(page, w)
                self.full(page, n, total, f"40 cards → {w}px")
            page.wait_for_function(FRAMES)
            self.assertEqual(page.evaluate("() => window.__errors"), [], "no error, the browser's own about a ResizeObserver neither")
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_a_window_made_wider_downloads_nothing(self):
        # four columns → five, the list not answering: the 20 of a page that opened there, no request, no message
        total = total_of()
        if total <= PAGE:
            self.skipTest("the default view has 24 videos or fewer")
        errors: list[str] = []
        ctx = new_context(1440, 800)
        asked: list = []
        ctx.route("**/videos-index.json", lambda route: (asked.append(1), route.fulfill(status=503, body="")))
        try:
            page = opened(ctx, "watch/", errors)
            self.full(page, PAGE, total, "1440px")
            page.locator(".vid-card:visible h3 a").nth(2).focus()
            for w, n in ((1920, 20), (1440, 24), (2560, 20)):
                page.set_viewport_size({"width": w, "height": 800})
                self.full(page, n, total, f"→ {w}px")
                self.assertEqual(page.evaluate(KEYS_AT)["card"], 3, "the keyboard where it was")
            page.wait_for_function(FRAMES)
            self.assertFalse(page.get_by_role("button", name=word("media.retry", "en")).is_visible())
            self.assertEqual((asked, errors), ([], []))
        finally:
            ctx.close()

    def test_a_window_made_wider_keeps_the_card_with_the_keyboard(self):
        # four columns → five, one of the last four of the 24 cards has the keyboard: it does not go away — a 25th from
        # the full list fills the row (the browser's grid in the server's place, the keyboard on the same card)
        total = total_of()
        if total <= 28:
            self.skipTest("the default view has 28 videos or fewer")
        errors: list[str] = []
        for what, sel in (("link", "h3 a"), ("Share", "button")):
            ctx = new_context(1440, 1000)
            ctx.add_init_script(ERRORS)
            held: list = []
            ctx.route("**/videos-index.json", lambda route: held.append(route))
            try:
                with self.subTest(keyboard=what):
                    page = opened(ctx, "watch/", errors)
                    before = self.full(page, PAGE, total, "1440px")
                    page.locator(".vid-card:visible").nth(21).locator(sel).focus()
                    self.assertEqual(page.evaluate(KEYS_AT)["card"], 22)
                    self.size(page, 1920)
                    for _ in range(100):
                        if held:
                            break
                        page.wait_for_function(FRAMES)
                    self.assertTrue(held, "the full list was asked for")
                    g = page.evaluate(GRID)
                    self.assertEqual((g["cols"], g["n"], g["ids"]), (5, PAGE, before["ids"]), "until it is in: the 24, none gone")
                    for r in held:
                        r.continue_()
                    g = self.full(page, 25, total, "1440 → 1920px", timeout=20_000)
                    self.assertEqual(g["ids"][:PAGE], before["ids"])
                    self.assertEqual([page.evaluate(KEYS_AT)[k] for k in ("card", "what")], [22, "A" if what == "link" else "BUTTON"], "the keyboard where it was")
                    for w, n in ((1440, 24), (1024, 24), (1920, 25)):
                        self.size(page, w)
                        self.full(page, n, total, f"→ {w}px")
                    self.assertEqual(page.evaluate(KEYS_AT)["card"], 22, "…and after")
                    # …the 25th card, that only filled the row, with the keyboard: it stays in four columns
                    page.locator(".vid-card:visible").nth(24).locator(sel).focus()
                    self.size(page, 1440)
                    self.full(page, 28, total, "the 25th card with the keyboard → 1440px")
                    self.assertEqual(page.evaluate(KEYS_AT)["card"], 25)
                    self.assertEqual(page.evaluate("() => window.__errors"), [])
            finally:
                ctx.close()
        self.assertEqual(errors, [])

    def test_a_list_that_does_not_answer(self):
        total = total_of()
        if total <= PAGE + 1:
            self.skipTest("the default view has 25 videos or fewer")
        errors: list[str] = []
        ctx = new_context(1440, 1000)
        answer = {"ok": False}
        ctx.route("**/videos-index.json", lambda route: route.continue_() if answer["ok"] else route.fulfill(status=503, body=""))
        try:
            page = opened(ctx, "watch/", errors)
            self.full(page, PAGE, total, "1440px")
            page.locator(".vid-card:visible h3 a").nth(21).focus()
            self.size(page, 1920)
            again = page.get_by_role("button", name=word("media.retry", "en"))
            again.wait_for(state="visible", timeout=20_000)
            g = page.evaluate(GRID)
            self.assertEqual((g["n"], g["status"], g["more"]), (PAGE, word("media.showing", "en", n=PAGE, total=total), True), "the 24 stay")
            answer["ok"] = True
            again.click()
            self.full(page, 25, total, "Try again", timeout=20_000)
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_the_text_size_changed_on_the_page(self):
        total = total_of()
        errors: list[str] = []
        ctx = new_context(1920, 1080)
        ctx.add_init_script(ERRORS)
        try:
            page = opened(ctx, "watch/", errors)
            self.full(page, rows_of(5, total), total, "100 %")
            for text, n in ((150, 24), (100, 20), (130, 20), (150, 24), (100, 20)):
                page.evaluate("(t) => GV.prefs.set({ text: t })", text)
                page.wait_for_function("(px) => Math.abs(parseFloat(getComputedStyle(document.documentElement).fontSize) - px) < 0.01", arg=0.16 * text, timeout=20_000)
                g = self.full(page, min(n, total), total, f"{text} % text")
                self.assertEqual(g["cols"], 4 if text == 150 else 5)
            self.assertEqual(page.evaluate("() => window.__errors"), [])
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Player(Case):
    def play(self, page, card: int) -> str:
        link = page.locator(".vid-card:visible h3 a").nth(card - 1)
        name = link.inner_text()
        link.focus()
        page.keyboard.press("Enter")
        page.wait_for_function("() => document.querySelector('.media-dialog').open && !!document.querySelector('.media-dialog iframe')", timeout=5_000)
        return name

    def closed(self, page, card: int, name: str, what: str) -> None:
        """Closed (by its button, which has the keyboard): the keyboard on the card it was opened from."""
        page.evaluate("() => document.querySelector('.media-dialog [x-ref=closeBtn]').focus()")
        page.keyboard.press("Enter")
        page.wait_for_function("() => !document.querySelector('.media-dialog').open && !document.querySelector('.media-dialog iframe')", timeout=5_000)
        try:
            page.wait_for_function("(n) => { const k = (" + KEYS_AT + ")(); return k.card === n && k.what === 'A'; }", arg=card, timeout=5_000)
        except pw_timeout():
            self.fail(f"{what}: the keyboard is not on card {card}: {page.evaluate(KEYS_AT)}")
        self.assertEqual(page.evaluate("() => document.activeElement.innerText"), name, f"{what}: the same video's")

    def test_the_window_resized_while_a_video_plays(self):
        total = total_of()
        if total <= 28:
            self.skipTest("the default view has 28 videos or fewer")
        errors: list[str] = []
        for card, widths, counts in ((3, (1920,), (20,)), (3, (1920, 1440), (20, 24)), (22, (1920,), (25,)), (22, (1920, 1440), (25, 24))):
            ctx = new_context(1440, 1000)
            ctx.add_init_script(ERRORS)
            try:
                with self.subTest(card=card, widths=widths):
                    page = opened(ctx, "watch/", errors)
                    self.full(page, PAGE, total, "1440px")
                    name = self.play(page, card)
                    for w, n in zip(widths, counts):
                        page.set_viewport_size({"width": w, "height": 1000})
                        self.full(page, n, total, f"→ {w}px", timeout=20_000)
                    self.closed(page, card, name, f"card {card}, {widths}")
                    if card == 22 and widths == (1920,):            # (…and the 25th, which only filled up the row)
                        name = self.play(page, 25)
                        page.set_viewport_size({"width": 1440, "height": 1000})
                        self.full(page, 28, total, "card 25 → 1440px")
                        self.closed(page, 25, name, "card 25")
                    self.assertEqual(page.evaluate("() => window.__errors"), [])
            finally:
                ctx.close()
        self.assertEqual(errors, [])

    def test_a_video_opened_while_the_full_list_is_on_its_way(self):
        total = total_of()
        if total <= 40:
            self.skipTest("the default view has 40 videos or fewer")
        errors: list[str] = []
        ctx = new_context(1920, 1000)
        held: list = []
        ctx.route("**/videos-index.json", lambda route: held.append(route))
        try:
            page = opened(ctx, "watch/", errors)
            self.full(page, 20, total, "1920px")
            page.locator("#videos button", has_text=word("media.load_more", "en")).click()
            for _ in range(100):
                if held:
                    break
                page.wait_for_function(FRAMES)
            self.assertTrue(held, "the full list was asked for")
            name = self.play(page, 18)
            for r in held:
                r.continue_()
            self.full(page, 40, total, "Load more, a video open", timeout=20_000)
            self.closed(page, 18, name, "the browser's grid in the server's place")
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Filters(Case):
    def test_every_filter_at_1920(self):
        errors: list[str] = []
        d = Site.of("en")
        cases = [("type=" + k, State(types=frozenset({k}))) for k in d["chips"]]
        cases += [("type=" + ",".join(KINDS), State(types=frozenset(KINDS))), ("lang=es", State(vlang="lv")), ("lang=en", State(vlang="gv"))]
        cases += [(f"len={b}", State(len=b)) for b in ("short", "medium", "long") if d["init"].get("dur") is not False]
        cases += [(f"year={y}", State(year=y)) for y in d["init"].get("years", [])] + [("q=story", State(q="story")), ("q=zzqqxx", State(q="zzqqxx"))]
        ctx = new_context(1920, 1080)
        try:
            for q, st in cases:
                with self.subTest(filter=q):
                    page = opened(ctx, f"watch/?{q}#videos", errors)
                    total = total_of("en", st)
                    if total:
                        self.full(page, rows_of(5, total), total, q, timeout=20_000)
                    else:
                        page.wait_for_function("(w) => document.querySelector('#videos [x-ref=status]').innerText.trim() === w", arg=word("media.showing", "en", n=0, total=0), timeout=20_000)
                    reset_in_row(page).click()
                    self.full(page, rows_of(5, total_of()), total_of(), f"{q}, reset")
                    page.close()
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_the_room_held_while_the_list_loads(self):
        d = Site.of("en")
        links = [(q, st) for q, st in (("type=podcast", State(types=frozenset({"podcast"}))), ("sort=old", State(sort="old")),
                                       ("lang=es", State(vlang="lv"))) if q != "type=podcast" or "podcast" in d["chips"]]
        errors: list[str] = []
        for w, h in ((1920, 1080), (2560, 1440)):
            for q, st in links:
                total = total_of("en", st)
                ctx = new_context(w, h)
                ctx.add_init_script(CLS_JS)
                held: list = []
                ctx.route("**/videos-index.json", lambda route: held.append(route))
                try:
                    with self.subTest(width=w, link=q):
                        page = opened(ctx, f"watch/?{q}#videos", errors)
                        page.wait_for_function("() => document.querySelector('[data-watch-ssr]').style.minHeight !== '' && document.fonts.status === 'loaded'", timeout=10_000)
                        page.wait_for_function(FRAMES)
                        room = page.evaluate("""(n) => { const g = document.querySelector('[data-watch-ssr]'), cards = [...g.children], was = cards.map((c) => [c.style.display, c.hidden]);
                          cards.forEach((c) => { c.style.display = ''; c.hidden = false; });
                          const want = Math.ceil(cards[n - 1].getBoundingClientRect().bottom - g.getBoundingClientRect().top);
                          cards.forEach((c, i) => { c.style.display = was[i][0]; c.hidden = was[i][1]; });
                          return [parseFloat(g.style.minHeight), want]; }""", min(rows_of(5, total), PAGE))
                        self.assertEqual(room[0], room[1], "held: the rows of the cards that come")
                        self.assertIn(page.evaluate(LOAD_MORE), ("none", "hidden"))
                        for r in held:
                            r.continue_()
                        self.full(page, rows_of(5, total), total, q, timeout=20_000)
                        page.wait_for_function(FRAMES)
                        self.assertLess(page.evaluate("() => window.__cls"), 0.05, f"{w}px ?{q}: the page jumped as the list came in")
                finally:
                    ctx.close()
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
