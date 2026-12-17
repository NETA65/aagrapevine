"""Round 44 · the Meetings & contact strip REQUIRED, in a real browser (tests/browser/__init__.py says how to run these; the
site server, the browser and the helpers are test_site_in_browser.py's; the setting, the cores and the built pages on their
own: tests/test_r44_games.py). The owner, December 4, 2026: "USERS MUST print with meetings and contact info" — and the
answer keys carry it too.

The checks run on the seven games' pages built with games.contactOptional false (fixture_pages.optional_games: whatever
config/site.yml says today) — and, for the way back, with true.

  * Switch     — each game's Meetings & contact switch stays where it was, greyed out: checked, disabled (a click changes
                 nothing, the keyboard passes it by), said with its name, its state and its line "…Always printed: every
                 page carries it."; Windows High Contrast draws it, and its words, in the system's colour for what is
                 unavailable; at 320 px and 150 % text its row stays in the window.
  * Ignored    — every way to turn it off: a link (info=0, Bingo's strip=0), this browser's memory (an old info: false,
                 the raffle's own), the setter (set / setInfo): the strip is printed all the same, and a link copied
                 afterwards has no info=0.
  * EveryPage  — on paper (the browser's own Print, in print media) every page of every game has one strip, inside the
                 page's margins and sticking out of nothing: Word Search's answer-key pages (and the PDF has exactly the
                 pages), Crossword's keys in their puzzle's place, Missing Titles' full pages of memory cards and its
                 three kinds of key, the Prize Wheel's two pages, Bingo's cards, Three on the Vine's table set (its board
                 & pieces page and its pages of question cards, round 52), the raffle's list — nothing printed
                 after it, so a list that ends at a page's very foot leaves no last sheet without the strip (in Chrome:
                 Safari prints a table's foot once, at its end — how-to/raffle.md); a Crossword of very many long
                 clues of one's own keeps it, and no note offers turning it off. (Final review) In landscape the keys
                 get a little smaller instead of taking pages: Word Search's Hard keys 4 a page under the strip's
                 compact form, Missing Titles' memory cards' key with smaller covers — as many pages as without it.
  * Optional   — with the setting true the switch works again (Bingo's: off, no strip on the cards; Word Search: no
                 strip on a key) — the round-43 checks that turn it off run on these pages too.

    GV_BROWSER_SITE=_site python -m unittest browser.test_r44_games -v     (from the tests folder)
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from browser.fixture_pages import optional_games, serving
from browser.test_site_in_browser import S, answered, new_context, setUpModule, tearDownModule, url  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
WORDS = {k: v for f in ("games.json", "crossword.json", "word-search.json", "raffle.json") for k, v in
         json.loads((ROOT / "src" / "_i18n" / f).read_text(encoding="utf-8")).items()}
SWITCH = "input.gm-info-switch, input.bgo-info-switch"
APPS = {"word-search": "[x-data^='wordSearchBuilder']", "crossword": ".xw-app", "missing-titles": ".mtl-app",
        "prize-wheel": ".whl-app", "bingo": ".bgo-app", "raffle": ".rfl-app", "tic-tac-toe": ".ttt-app"}
READY = {"word-search": ".wds-stage .wds-sheet", "crossword": ".gm-stage .xw-sheet", "missing-titles": ".mtl-app .gm-stage .gm-sheet",
         "prize-wheel": ".whl-stage .gm-sheet", "bingo": ".bgo-stage .bgo-card", "raffle": ".rfl-app", "tic-tac-toe": ".ttt-app .ttt-sq"}
PRINT = {"word-search": "#wds-print", "crossword": "#xw-print", "missing-titles": "#mtl-print", "prize-wheel": "#whl-print",
         "tic-tac-toe": "#ttt-print"}
STORE = {"word-search": "gv-games:word-search", "crossword": "gv-games:crossword", "missing-titles": "gv-games:missing-titles",
         "prize-wheel": "gv-games:prize-wheel", "bingo": "gv-bingo:v1", "tic-tac-toe": "gv-games:tic-tac-toe"}
NO_PRINT = "window.print = () => { window.__printed = (window.__printed || 0) + 1; };"


def pre(lang: str) -> str:
    return "es/" if lang == "es" else ""


def frames(page) -> None:
    page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(r))))")


def open_game(ctx, slug: str, lang: str = "en", hash_: str = "", errors: list | None = None):
    page = ctx.new_page()
    if errors is not None:
        page.on("pageerror", lambda e: errors.append(f"{slug}: {str(e).splitlines()[0][:200]}"))
    path = pre(lang) + f"games/{slug}/"
    answered(page.goto(url(path + hash_), wait_until="load", timeout=60_000), path)
    page.evaluate("async () => { if (document.fonts && document.fonts.ready) await document.fonts.ready; }")
    page.wait_for_selector(READY[slug], timeout=20_000)
    page.wait_for_function("(sel) => window.Alpine && Alpine.$data(document.querySelector(sel))", arg=APPS[slug], timeout=20_000)
    frames(page)
    if slug == "missing-titles":
        page.evaluate("""async () => { await Promise.all([...document.querySelectorAll('.gm-stage img')].map((i) => i.decode().catch(() => {}))); }""")
    return page


# every page the browser's own Print makes, in print media: its strips (the ones shown), what sticks out of the page, its
# margins or its strip
PAGES = r"""(root) => [...document.querySelectorAll(root + ' > .gm-sheet')].map((a) => {
  const R = (e) => e.getBoundingClientRect(), sb = R(a), m = parseFloat(getComputedStyle(a).paddingTop);
  const strips = [...a.querySelectorAll('.gm-sheet-info')].filter((s) => s.getClientRects().length && getComputedStyle(s).display !== 'none');
  const out = [];
  for (const s of strips) {
    const r = R(s);
    if (r.left < sb.left + m - 1 || r.right > sb.right - m + 1 || r.top < sb.top + m - 1 || r.bottom > sb.bottom - m + 1) out.push('the strip in the margin');
    for (const e of s.querySelectorAll('*')) { const q = R(e); if (q.width && (q.right > r.right + 1 || q.bottom > r.bottom + 1 || q.top < r.top - 1)) { out.push('sticks out of the strip'); break; } }
    const foot = a.querySelector('.gm-sheet-foot');
    if (foot && r.bottom > R(foot).top + 1) out.push('over the small print');
  }
  const body = a.querySelector('.gm-sheet-body');
  const over = Math.max(a.scrollHeight - a.clientHeight, a.scrollWidth - a.clientWidth, body ? body.scrollHeight - body.clientHeight : 0);
  return { kind: a.dataset.kind || a.className.replace(/\bgm-sheet\b/, '').trim(), strips: strips.length, out, over,
           form: strips.map((s) => s.dataset.form) };
})"""


def printed(page, root: str) -> list[dict]:
    page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
    page.emulate_media(media="print")
    try:
        return page.evaluate(PAGES, root)
    finally:
        page.emulate_media(media="screen")
        page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")


def pdf_pages(page) -> int:
    """Chrome's own PDF of the page (its print fires beforeprint and afterprint itself), in print media: after
    emulate_media(media="screen") a PDF is made in screen media."""
    page.emulate_media(media="print")
    try:
        return len(re.findall(rb"/Type\s*/Page(?![A-Za-z])", page.pdf(prefer_css_page_size=True)))
    finally:
        page.emulate_media(media="screen")


class Required(unittest.TestCase):
    """On the pages built with the strip required."""

    @classmethod
    def setUpClass(cls):
        cls.files = optional_games(unittest.TestCase(), False)

    def setUp(self):
        self.serving = serving(self.files)
        self.serving.__enter__()

    def tearDown(self):
        self.serving.__exit__(None, None, None)

    def no_problems(self, pages: list[dict], where: str, problems: list) -> None:
        for i, p in enumerate(pages):
            if p["strips"] != 1 or p["out"] or p["over"] > 1:
                problems.append(f"{where} page {i + 1} ({p['kind']}): {p['strips']} strips, {p['out']}, over {p['over']}")

    # ------------------------------------------------------------------------------------------------ the switch
    def test_the_switch_is_greyed_out(self):
        from playwright.sync_api import expect
        ctx = new_context(1280, 900)
        ctx.add_init_script(NO_PRINT)
        errors: list[str] = []
        try:
            for slug in APPS:
                for lang in ("en", "es"):
                    with self.subTest(game=slug, lang=lang):
                        page = open_game(ctx, slug, lang, "", errors)
                        sw = page.locator(SWITCH)
                        expect(sw).to_have_count(1)
                        expect(sw).to_be_checked()
                        expect(sw).to_be_disabled()
                        expect(sw).to_have_accessible_name(WORDS["games.ui.info"][lang])
                        line = WORDS["raffle.info_help" if slug == "raffle" else "games.ui.info_help"][lang] + " " + WORDS["raffle.info_always" if slug == "raffle" else "games.ui.info_always"][lang]
                        expect(sw).to_have_accessible_description(line)
                        sw.click(force=True)
                        frames(page)
                        expect(sw).to_be_checked()
                        # the keyboard passes it by (a disabled control): never the focus
                        self.assertFalse(page.evaluate("(s) => { const e = document.querySelector(s); e.focus(); return document.activeElement === e; }", SWITCH))
                        look = page.evaluate("""(s) => { const e = document.querySelector(s), row = e.closest('label');
                          return { opacity: getComputedStyle(e).opacity, cursor: getComputedStyle(row).cursor, row: getComputedStyle(row).color }; }""", SWITCH)
                        self.assertEqual((look["opacity"], look["cursor"]), ("0.5", "not-allowed"), "greyed out")
                        page.close()
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_high_contrast_dark_and_a_small_phone(self):
        ctx = new_context(1280, 900, theme="dark")
        try:
            for slug in ("word-search", "bingo", "raffle"):
                with self.subTest(game=slug):
                    page = open_game(ctx, slug)
                    dark = page.evaluate("""(s) => { const e = document.querySelector(s), row = e.closest('label');
                      return [getComputedStyle(e).backgroundColor, getComputedStyle(row).color, getComputedStyle(document.body).backgroundColor]; }""", SWITCH)
                    self.assertNotEqual(dark[0], dark[2], "the switch's track shows on a dark page")
                    page.emulate_media(forced_colors="active")
                    page.wait_for_timeout(400)                  # (the track's colours change over 0.15 s)
                    fc = page.evaluate("""(s) => { const e = document.querySelector(s), row = e.closest('label'), cs = getComputedStyle(e);
                      return { bg: cs.backgroundColor, border: cs.borderTopColor, opacity: cs.opacity, row: getComputedStyle(row).color,
                               knob: getComputedStyle(e, '::after').backgroundColor }; }""", SWITCH)
                    self.assertEqual((fc["bg"], fc["border"], fc["opacity"]), (fc["row"], fc["row"], "1"), "GrayText, its words too")
                    self.assertNotEqual(fc["knob"], fc["bg"], "the knob shows on its track")
                    page.close()
        finally:
            ctx.close()
        ctx = new_context(320, 700, prefs={"text": 150})
        try:
            for slug in APPS:
                with self.subTest(game=slug, phone=True):
                    page = open_game(ctx, slug)
                    r = page.evaluate("""(s) => { const e = document.querySelector(s), row = e.closest('.gm-field-row, .bgo-field-row, .rfl-print-opt');
                      row.scrollIntoView(); const b = row.getBoundingClientRect(), h = document.getElementById(e.getAttribute('aria-describedby')).getBoundingClientRect();
                      return { right: Math.max(b.right, h.right), w: document.documentElement.clientWidth, sideways: document.documentElement.scrollWidth > document.documentElement.clientWidth }; }""", SWITCH)
                    self.assertLessEqual(r["right"], r["w"] + 0.5)
                    self.assertFalse(r["sideways"])
                    page.close()
        finally:
            ctx.close()

    # ------------------------------------------------------------------------------------------------ every way to turn it off
    def test_a_link_this_browser_and_the_setter_change_nothing(self):
        cases = {
            "word-search": ("#ws=1&code=K7Q2&sheets=2&key=end&info=0", {"code": "K7Q2", "sheets": 2, "info": False}),
            "crossword": ("#lang=en&level=easy&code=GV65&sheets=2&info=0", {"lang": "en", "level": "easy", "code": "GV65", "sheets": 2, "info": False}),
            "missing-titles": ("#pubs=both&lang=en&level=easy&format=memory&count=16&code=K7Q2&info=0",
                               {"pubs": "both", "lang": "en", "format": "memory", "count": 16, "code": "K7Q2", "info": False}),
            "prize-wheel": ("#lang=en&n=8&fmt=pointer&info=0", {"v": 1, "lang": "en", "n": 8, "fmt": "pointer", "info": False}),
            "tic-tac-toe": ("#ttt=1&players=2&questions=0&pcount=9&pcode=K7Q2&info=0", {"players": 2, "pcount": 9, "pcode": "K7Q2", "info": False}),
        }
        ctx = new_context(1280, 900)
        ctx.add_init_script(NO_PRINT)
        errors: list[str] = []
        problems: list[str] = []
        try:
            for slug, (hash_, kept) in cases.items():
                with self.subTest(game=slug):
                    # a link
                    page = open_game(ctx, slug, "en", hash_, errors)
                    self.assertTrue(page.evaluate("(a) => Alpine.$data(document.querySelector(a)).s.info", APPS[slug]))
                    self.no_problems(printed(page, PRINT[slug]), f"{slug} link", problems)
                    # the setter
                    page.evaluate("(a) => { const c = Alpine.$data(document.querySelector(a)); c.set('info', false); if (c.flushTyped) c.flushTyped(); }", APPS[slug])
                    frames(page)
                    self.assertTrue(page.evaluate("(a) => Alpine.$data(document.querySelector(a)).s.info", APPS[slug]))
                    # (what "Copy a link" copies: no info=0 in it — the wheel keeps the address it was opened with until
                    # its settings change; the others write theirs at once)
                    wheel = "() => GVWheel.encode(Alpine.$data(document.querySelector('.whl-app')).s)"
                    # (Three on the Vine writes its address a moment after a change: what "Copy a link" copies)
                    ttt = "() => GVTicTacToe.encode(Alpine.$data(document.querySelector('.ttt-app')).s)"
                    link = page.evaluate(wheel if slug == "prize-wheel" else ttt if slug == "tic-tac-toe" else "location.hash")
                    self.assertNotIn("info=0", link)
                    self.no_problems(printed(page, PRINT[slug]), f"{slug} set('info', false)", problems)
                    page.close()
                    # this browser's memory: settings kept with the strip off (round 43)
                    page = ctx.new_page()
                    answered(page.goto(url(f"games/{slug}/"), wait_until="load", timeout=60_000), slug)
                    page.evaluate("([k, s]) => localStorage.setItem(k, JSON.stringify({ v: 1, page: 'en', s }))", [STORE[slug], kept])
                    page.close()
                    page = open_game(ctx, slug, "en", "", errors)
                    self.assertTrue(page.evaluate("(a) => Alpine.$data(document.querySelector(a)).s.info", APPS[slug]))
                    self.no_problems(printed(page, PRINT[slug]), f"{slug} kept", problems)
                    page.evaluate("(k) => localStorage.removeItem(k)", STORE[slug])
                    page.close()
            self.assertEqual(errors, [])
        finally:
            ctx.close()
        self.assertEqual(problems[:20], [])

    def test_bingo_and_the_raffle(self):
        from browser.test_r43_wheel import raffle_state, seed
        ctx = new_context(1280, 900)
        errors: list[str] = []
        try:
            # Bingo: strip=0 in a link, an old showInfo: false, the setter — every card has its strip
            page = open_game(ctx, "bingo", "en", "#grid=5x5&code=K7Q2&cards=3&strip=0", errors)
            cards = "() => [...document.querySelectorAll('#bgo-print .bgo-card')].map((c) => c.querySelectorAll('.bgo-info').length)"
            page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
            self.assertEqual(page.evaluate(cards), [1, 1, 1])
            page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
            # (the switch's change is saved 250 ms later, bingo.js changed(): the key is taken away here and must come
            # back from that save before the test seeds its own — on a slow runner that save landed after the seed and
            # the page reopened with 3 cards, round 52's final review)
            page.evaluate("() => { const c = Alpine.$data(document.querySelector('.bgo-app')); c.set('showInfo', false); localStorage.removeItem('gv-bingo:v1'); }")
            frames(page)
            self.assertTrue(page.evaluate("() => Alpine.$data(document.querySelector('.bgo-app')).s.showInfo"))
            self.assertNotIn("strip=0", page.evaluate("location.hash"))
            page.wait_for_function("() => ((JSON.parse(localStorage.getItem('gv-bingo:v1') || 'null') || {}).s || {}).count === 3", timeout=5000)
            page.evaluate("() => localStorage.setItem('gv-bingo:v1', JSON.stringify({ v: 1, page: 'en', s: { code: 'ABCD', count: 2, showInfo: false } }))")
            page.evaluate("() => history.replaceState(null, '', location.pathname)")
            page.reload(wait_until="load")
            page.wait_for_selector(".bgo-stage .bgo-card")
            self.assertTrue(page.evaluate("() => Alpine.$data(document.querySelector('.bgo-app')).s.showInfo"))
            page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
            self.assertEqual(page.evaluate(cards), [1, 1])
            page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
            page.close()
            # the raffle: its own kept choice ("gv-games:raffle:print"), the setter
            seed(ctx, raffle_state(3))
            ctx.add_init_script("try { localStorage.setItem('gv-games:raffle:print', JSON.stringify({ v: 1, info: false })); } catch (e) {}")
            page = open_game(ctx, "raffle", "en", "", errors)
            page.wait_for_function("() => document.querySelectorAll('.rfl-table tbody tr').length === 3", timeout=20_000)
            self.assertEqual(page.locator(".rfl-paper-info .gm-sheet-info").count(), 1)
            page.evaluate("() => Alpine.$data(document.querySelector('.rfl-app')).setInfo(false)")
            frames(page)
            self.assertEqual(page.locator(".rfl-paper-info .gm-sheet-info").count(), 1)
            page.emulate_media(media="print")
            foot = page.evaluate("() => { const f = document.querySelector('tfoot.rfl-print-foot'); return [getComputedStyle(f).display, f.querySelectorAll('.gm-sheet-info').length]; }")
            page.emulate_media(media="screen")
            self.assertEqual(foot, ["table-footer-group", 1])
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_the_raffles_list_has_nothing_after_it(self):
        # (only a page the list takes has its foot, the strip: a list that ended at a page's very foot put the site footer's
        # notice — or, without it, the section's 4rem under the list — on a last sheet of its own, without the strip: 398
        # numbers on Letter)
        from browser.test_r43_wheel import seed, text_of
        t = 1_700_000_000_000
        state = {"v": 1, "setup": {"ranges": "1-2000", "out": "", "show": {"mode": "plain", "digits": 4, "prefix": "A-"},
                                   "prizes": [{"name": "Libro de La Viña", "qty": 2}, {"name": "Candy", "qty": 3}], "order": "top"},
                 "draws": [[i * 3 + 1, "a" if i % 5 == 0 else "c", t + i * 1000, ""] for i in range(398)]}
        ctx = new_context(1280, 900)
        errors: list[str] = []
        try:
            seed(ctx, state)
            page = open_game(ctx, "raffle", "en", "", errors)
            page.wait_for_function("() => document.querySelectorAll('.rfl-table tbody tr').length === 200", timeout=20_000)
            page.emulate_media(media="print")
            page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
            frames(page)
            after = page.evaluate("""() => { const t = document.querySelector('.rfl-table').getBoundingClientRect();
              return { rows: document.querySelectorAll('.rfl-table tbody tr').length, after: document.body.getBoundingClientRect().bottom - t.bottom,
                       footer: getComputedStyle(document.querySelector('.site-footer')).display }; }""")
            self.assertEqual((after["rows"], after["footer"]), (398, "none"))
            self.assertLessEqual(after["after"], 1, "nothing on paper after the list")
            page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
            page.emulate_media(media="null")
            text = text_of(page.pdf(prefer_css_page_size=True, format="Letter"))
            self.assertGreater(len(text), 10)
            for i, words in enumerate(text):
                self.assertIn(WORDS["games.ui.info"]["en"].upper(), words.upper(), f"the strip on page {i + 1} of {len(text)}")
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    # ------------------------------------------------------------------------------------------------ every page on paper
    def test_every_page_has_it_keys_too(self):
        cases = [
            ("word-search", "en", "#ws=1&code=K7Q2&sheets=5&key=end&info=0", 7),
            ("word-search", "es", "#ws=1&code=K7Q2&lang=es&level=expert&sheets=3&key=page&orient=landscape&paper=a4&large=1", 6),
            ("word-search", "en", "#ws=1&code=GV65&level=hard&sheets=9&key=end&same=0&paper=a4", 12),
            ("crossword", "en", "#lang=en&level=easy&code=GV65&sheets=2&key=end&info=0", 4),
            ("crossword", "es", "#lang=es&level=hard&code=K7Q2&sheets=2&key=end&orient=landscape&paper=a4&large=1", 4),
            ("crossword", "en", "#lang=en&level=medium&code=T3T3&sheets=3&same=1&key=end", 4),
            ("missing-titles", "en", "#pubs=both&lang=en&level=easy&format=memory&count=16&code=K7Q2&info=0", None),
            ("missing-titles", "es", "#pubs=both&lang=es&level=medium&format=memory&count=24&code=K7Q2&orient=landscape", None),
            ("missing-titles", "en", "#pubs=both&lang=en&level=hard&format=memory&count=12&code=K7Q2&paper=a4", None),
            ("missing-titles", "en", "#pubs=both&lang=en&level=medium&format=sheet&count=16&code=K7Q2&sheets=2", None),
            ("missing-titles", "es", "#pubs=both&lang=es&level=hard&format=sheet&count=12&code=K7Q2&orient=landscape", None),
            ("missing-titles", "en", "#pubs=both&lang=en&level=easy&format=show&count=6&per=2&code=K7Q2", None),
            ("prize-wheel", "en", "#lang=en&n=8&fmt=pointer&info=0", 2),
            ("prize-wheel", "es", "#lang=es&n=4&fmt=sign&orient=landscape&paper=a4", 1),
            # (round 52) Three on the Vine's table set: the board & pieces page and the question cards, 8 a page
            ("tic-tac-toe", "en", "#ttt=1&players=2&pcount=18&pcode=K7Q2&info=0", 4),
            ("tic-tac-toe", "es", "#ttt=1&players=2&size=5&pieces=table&plang=both&pcount=27&paper=a4&pcode=K7Q2", 5),
            ("tic-tac-toe", "en", "#ttt=1&players=2&pwhat=cards&qlevel=hard&pcount=9&pcode=T3T3", 2),
        ]
        ctx = new_context(1280, 900)
        ctx.add_init_script(NO_PRINT)
        errors: list[str] = []
        problems: list[str] = []
        kinds = set()
        try:
            for slug, lang, hash_, total in cases:
                with self.subTest(game=slug, hash=hash_):
                    page = open_game(ctx, slug, lang, hash_, errors)
                    got = printed(page, PRINT[slug])
                    self.no_problems(got, f"{slug} {hash_}", problems)
                    kinds.update(f"{slug} {p['kind']}" for p in got)
                    if total is not None:
                        self.assertEqual(len(got), total)
                    if slug == "missing-titles":
                        self.assertEqual(len(got), page.evaluate("() => Alpine.$data(document.querySelector('.mtl-app')).total()"))
                        self.assertFalse(page.locator("#gm-info-note").count(), "no 'pages full of cards print without it'")
                    if slug in ("word-search", "crossword") and "sheets=2" in hash_:
                        self.assertEqual(pdf_pages(page), len(got), "one page a sheet, none blank")
                    page.close()
            self.assertEqual(errors, [])
        finally:
            ctx.close()
        self.assertEqual(problems[:20], [])
        for k in ("word-search wds-sheet wds-keys", "crossword key", "missing-titles key-sheet", "missing-titles key-cards",
                  "missing-titles key-show", "missing-titles memory-covers", "missing-titles memory-titles", "prize-wheel pointer",
                  "tic-tac-toe board", "tic-tac-toe cards"):
            self.assertIn(k, kinds, "every kind of page was among them")

    def test_keys_a_little_smaller_not_more_pages(self):
        # (final review) in landscape the strip cost the keys pages: Word Search's Hard keys went 2 a page instead of 4,
        # Missing Titles' memory cards' key 2 rows of covers instead of 3 (16 cards: 6 pages instead of 5). Now the keys
        # get a little smaller: the same pages as with the strip optional (the core's own count with infoAlways off),
        # every page with its strip, nothing sticking out, the keys' letters still 7 pt or more
        cases = [
            ("word-search", "en", "#ws=1&code=K7Q2&level=hard&sheets=3&key=end&orient=landscape"),
            ("word-search", "es", "#ws=1&code=K7Q2&lang=es&level=expert&sheets=4&key=end&orient=landscape&paper=a4&large=1"),
            ("missing-titles", "en", "#pubs=both&lang=en&level=easy&format=memory&count=16&code=K7Q2&orient=landscape"),
            ("missing-titles", "es", "#pubs=both&lang=es&level=medium&format=memory&count=20&code=K7Q2&orient=landscape&paper=a4"),
        ]
        without = {
            "word-search": """() => { const s = Alpine.$data(document.querySelector("[x-data^='wordSearchBuilder']")).s;
              return GVWordSearch.pagesOf(Object.assign({}, s, { infoAlways: false })).total; }""",
            "missing-titles": """() => { const a = Alpine.$data(document.querySelector('.mtl-app'));
              const books = GVTitles.books(JSON.parse(document.getElementById('mtl-data').textContent).books);
              return GVTitles.maker(books, Object.assign({}, a.s, { infoAlways: false }), a.words(), a.opts()).info.total; }""",
        }
        ctx = new_context(1280, 900)
        ctx.add_init_script(NO_PRINT)
        errors: list[str] = []
        problems: list[str] = []
        try:
            for slug, lang, hash_ in cases:
                with self.subTest(game=slug, hash=hash_):
                    page = open_game(ctx, slug, lang, hash_, errors)
                    want = page.evaluate(without[slug])
                    got = printed(page, PRINT[slug])
                    self.no_problems(got, f"{slug} {hash_}", problems)
                    self.assertEqual(len(got), want, "no page more for the strip")
                    self.assertEqual(pdf_pages(page), want)
                    if slug == "word-search":
                        page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
                        page.emulate_media(media="print")
                        try:
                            pt = page.evaluate("""() => Math.min(...[...document.querySelectorAll('#wds-print .wds-keys svg.wds-grid')].map((g) => {
                              const vb = g.getAttribute('viewBox').split(' ').map(Number), r = g.getBoundingClientRect();
                              return Math.min(r.width / vb[2], r.height / vb[3]) * +g.querySelector('.wds-letters').getAttribute('font-size') * 0.75; }))""")
                        finally:
                            page.emulate_media(media="screen")
                            page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
                        self.assertGreaterEqual(pt, 7 - 0.01, "a key's letters 7 pt or more")
                    page.close()
            self.assertEqual(errors, [])
        finally:
            ctx.close()
        self.assertEqual(problems[:20], [])

    def test_a_crossword_of_very_many_long_clues_keeps_it(self):
        mine = "\n".join(f"{a} | {c}" for a, c in (
            ("SERENITY", "A calm the prayer asks for, word for word, at the start of most meetings"),
            ("GRATITUDE", "What a list of the good things of one's day is about, in many a home group"),
            ("SPONSOR", "A member who has been around a while and helps another through the Steps"),
            ("SERVICE", "Making coffee, chairing, setting up chairs: the third legacy of the program"),
            ("MEETING", "Two or more alcoholics talking together about their recovery, any day"),
            ("HONESTY", "The first thing many members say they had to learn to practice every day"),
            ("ANONYMITY", "The spiritual foundation of all our Traditions, says the twelfth of them"),
            ("PREAMBLE", "Read at the start of many meetings: what AA is, and what it is not, in short"),
        ))
        ctx = new_context(1280, 900)
        errors: list[str] = []
        problems: list[str] = []
        try:
            page = open_game(ctx, "crossword", "en", "#lang=en&level=custom&count=30&levels=1,2,3&bank=1&large=1&code=GV65", errors)
            for orient in ("portrait", "landscape"):
                page.evaluate("([m, o]) => { const c = Alpine.$data(document.querySelector('.xw-app')); c.set('orient', o); c.set('mine', m); c.flushTyped(); }", [mine, orient])
                frames(page)
                notes = " ".join(page.evaluate("[...document.querySelectorAll('.xw-notes p')].map((p) => p.textContent)"))
                self.assertNotIn(WORDS["crossword.ui.room_info"]["en"], notes, "never offers turning it off")
                self.assertNotIn(WORDS["crossword.ui.note_info"]["en"].split("{")[0], notes)
                self.assertEqual(page.locator(".gm-stage .gm-sheet-info").count(), 1)
                self.no_problems([p for p in printed(page, "#xw-print") if p["kind"] == "puzzle"], f"crossword custom {orient}", problems)
            self.assertEqual(errors, [])
        finally:
            ctx.close()
        self.assertEqual(problems, [])

    def test_word_search_never_offers_turning_it_off(self):
        # (40 long clues of one's own on a small grid: words left out for room — "Or turn off Meetings & contact" only where a
        # visitor may)
        mine = "\n".join(f"WORD{chr(65 + i // 26)}{chr(65 + i % 26)} | " + "a clue of our own that runs on and on for its room" for i in range(40))
        ctx = new_context(1280, 900)
        try:
            page = open_game(ctx, "word-search", "en", "#ws=1&code=K7Q2&level=custom&rows=10&cols=10&words=40&list=clues")
            page.evaluate("(m) => { const c = Alpine.$data(document.querySelector(\"[x-data^='wordSearchBuilder']\")); c.set('mine', m); c.set('only', true); c.flushTyped(); }", mine)
            frames(page)
            page.wait_for_selector(".wds-stage .wds-sheet")
            notes = " ".join(page.evaluate("[...document.querySelectorAll('.wds-notes-in p')].map((p) => p.textContent)"))
            room = WORDS["wordsearch.ui.room_many"]["en"].split("{")[0]
            self.assertIn(room, notes, "words left out for room: the case where round 43 offered it")
            self.assertNotIn(WORDS["wordsearch.ui.room_info"]["en"], notes)
        finally:
            ctx.close()


class Optional(unittest.TestCase):
    """On the pages built with games.contactOptional true: round 43's switch (the other games' round-43 checks run there too)."""

    def setUp(self):
        self.serving = serving(optional_games(self, True))
        self.serving.__enter__()

    def tearDown(self):
        self.serving.__exit__(None, None, None)

    def test_the_switch_works_again(self):
        ctx = new_context(1280, 900)
        try:
            page = open_game(ctx, "bingo")
            sw = page.locator(SWITCH)
            self.assertTrue(sw.is_enabled() and sw.is_checked())
            sw.uncheck()
            frames(page)
            page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
            self.assertEqual(set(page.evaluate("() => [...document.querySelectorAll('#bgo-print .bgo-card')].map((c) => c.querySelectorAll('.bgo-info').length)")), {0})
            page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
            page.close()
            page = open_game(ctx, "word-search", "en", "#ws=1&code=K7Q2&sheets=2&key=end")
            got = printed(page, "#wds-print")
            self.assertEqual([p["strips"] for p in got], [1, 1, 0], "round 43: no key has it")
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
