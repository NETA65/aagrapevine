"""Round 50 · the events' own pages and /events/ in a real browser (tests/browser/__init__.py says how to run these; the
site server, the browser and the helpers are test_site_in_browser.py's; the data and the built pages on their own:
tests/test_r50_events.py). On the day's build:

  * Aligned    — (uiux-1, screens-5) an event's page and the committee meeting's dates page: the body (the breadcrumb)
                 starts where the hero's title does, at 1280, 1440 and 1920 px (it was a centred column: 83 to 380 px to
                 the right of the title).
  * Share      — (events-5) on an event's page whose "About this event" card has Share alone (no flyer without a
                 picture, no outside page: no button holds its room), Share starts where the card's words do and stays
                 inside the card, at 800 and 1440 px (until round 54 the card had a date tile, and Share was pulled
                 under it).
  * HeroMenu   — (events-10) on a phone the hero's "Add to calendar" button fills its row, as its menu does (Spanish:
                 "Agregar al calendario" sat alone at 211 of 358 px).
  * BackToCard — (scroll-3) Back to /events/ without the back/forward cache puts the card the visitor opened back where
                 it was (it landed up to 1,000 px below it on a desktop: committee.js backAnchor, committee.css's
                 placeholders).

  Round 50's second pass:
  * FlyerKeys  — (a11y-1) the flyer viewer: Enter on "View flyer" opens it; 15 Tabs stay on its own buttons (Open,
                 Close — never into the frame: Google Drive's kept the keyboard for good; a page of the site stands in
                 for it here); Escape closes it.
  * Lightbox   — (a11y-8, scroll-6) the photo slideshow's picture has its tile's alt text and is not "labelled" by
                 the slide's title — in every album (a later one and a covers block too, and on the next slide); it
                 watches for Back (a CloseWatcher while it is open, gone when it closes, no step added to the history)
                 and closes when that watcher is asked to.
  * LastRow    — (uiux-15) no album leaves one photo alone on its last row, at 2, 3, 4 and 6 columns, folded and
                 after "Show all".
  * Finder     — (finders-2, -3, -5) /meetings/' box matches word starts ("ok" never in "book"), shows the groups with
                 any of two words when none has both (and says so), and keeps the filters in the address (a reload
                 keeps them; on a phone a link that sets them opens "Filters").
  * Countdown  — (a11y-10) motion reduced: no seconds tile, the three left on one row from 320px; motion welcome: four.
  * NextUp     — (screens-6) the "Next up" titles on a tablet are never cut. (Round 55) Nor anywhere the strip shows
                 (320–1023 px, at larger text sizes, relaxed spacing, English and Spanish): the day's titles and then the
                 longest ones (long_titles.py) are whole, no word of a line broken in two that fits its card, each
                 day's figures on one line inside their tile ("29–31" was not), and the page never scrolls sideways.

    GV_BROWSER_SITE=_site python -m unittest browser.test_r50_events -v     (from the tests folder)
"""
from __future__ import annotations

import re
import unittest
from itertools import chain

from browser.long_titles import NEXT_UP, put_titles
from browser.test_r38_large_text import SPLIT_FITTING
from browser.test_site_in_browser import S, SIDEWAYS, new_context, open_page, setUpModule, tearDownModule  # noqa: F401


def first_page(test) -> str:
    """The first event page of the build (English) whose "About this event" card has Share as its only button — no
    flyer without a picture and no outside page (round 54: .evp-card-btns; until then .cm-ev-btns held the others and
    Share stood beside it) —, "" for none. A build may have none (every card with an outside page); but event pages
    with a Share button and not one with the buttons' row means the row's mark was renamed: a failure, never a skip
    (the check skipped itself that way through round 54's rework)."""
    rows = shares = 0
    for f in sorted((S["site"] / "events").glob("*/index.html")):
        page = f.read_text(encoding="utf-8")
        if 'http-equiv="refresh"' in page or "evp-crumbs" not in page:
            continue
        m = re.search(r'<div class="evp-btns evp-card-btns">(.*?)</div>', page, re.S)
        if m and "<a " not in m.group(1) and "data-share=" in m.group(1):
            return f"events/{f.parent.name}/"
        rows += bool(m)
        shares += "data-share=" in page[page.index("<main"):]
    test.assertFalse(shares and not rows, f"{shares} event pages have a Share button and none has the card's buttons row (.evp-card-btns)")
    return ""


def any_event_page(menu: bool = False) -> str:
    """The first event page of the build (English) — with `menu`, one still to come: its hero has "Add to calendar"."""
    for f in sorted((S["site"] / "events").glob("*/index.html")):
        page = f.read_text(encoding="utf-8")
        if "evp-crumbs" in page and 'http-equiv="refresh"' not in page \
                and (not menu or re.search(r'evp-hero-actions">\s*(?:<a [^>]*>.*?</a>\s*)?<details class="cm-menu">', page, re.S)):
            return f"events/{f.parent.name}/"
    return ""


class Aligned(unittest.TestCase):
    def test_the_body_starts_with_the_hero_title(self):
        paths = [p for p in (any_event_page(), "events/series/committee-meeting/") if p
                 and (S["site"] / p / "index.html").exists()]
        if not paths:
            self.skipTest("no event page in this build")
        for width in (1280, 1440, 1920):
            ctx = new_context(width, 900)
            try:
                for path in paths:
                    page = open_page(ctx, path)
                    x = page.evaluate("""() => ({ h1: document.querySelector('.gv-hero-title').getBoundingClientRect().left,
                        crumbs: document.querySelector('.evp-crumbs').getBoundingClientRect().left })""")
                    with self.subTest(path=path, width=width):
                        self.assertLessEqual(abs(x["h1"] - x["crumbs"]), 1, x)
                    page.close()
            finally:
                ctx.close()


# the "About this event" card: where its words start (its text, else its heading), where Share is, the card's own box
SHARE_AT = """() => { const card = document.querySelector('article.evp-card'), box = (e) => e.getBoundingClientRect();
  const words = card.querySelector('.evp-text') || card.querySelector('h2'), share = card.querySelector('[data-share]');
  return { col: box(words).left, share: box(share).left, right: box(share).right, card: box(card).right,
           under: box(share).top - box(words).bottom }; }"""


class Share(unittest.TestCase):
    def test_share_stays_in_the_text_column(self):
        path = first_page(self)
        if not path:
            self.skipTest("no event page whose card has Share alone (no flyer button, no outside page) in this build")
        for width in (800, 1440):
            for pre in ("", "es/"):
                ctx = new_context(width, 900, lang="es" if pre else "en")
                try:
                    page = open_page(ctx, pre + path)
                    x = page.evaluate(SHARE_AT)
                    with self.subTest(path=pre + path, width=width):
                        # it starts where the card's words start (never pulled aside), under them, inside the card
                        self.assertGreaterEqual(x["share"], x["col"] - 1, x)
                        self.assertLessEqual(x["share"], x["col"] + 1, x)
                        self.assertGreaterEqual(x["under"], 0, x)
                        self.assertLessEqual(x["right"], x["card"], x)
                finally:
                    ctx.close()


class HeroMenu(unittest.TestCase):
    def test_the_calendar_button_fills_its_menu_on_a_phone(self):
        path = any_event_page(menu=True)
        if not path:
            self.skipTest("no event page still to come in this build")
        for pre in ("", "es/"):
            ctx = new_context(390, 844, lang="es" if pre else "en")
            try:
                page = open_page(ctx, pre + path)
                w = page.evaluate("""() => { const d = document.querySelector('.evp-hero-actions > .cm-menu');
                    return d ? { menu: d.getBoundingClientRect().width, button: d.querySelector('summary').getBoundingClientRect().width } : null; }""")
                with self.subTest(path=pre + path):
                    self.assertIsNotNone(w, "no Add to calendar menu in the hero")
                    self.assertLessEqual(abs(w["menu"] - w["button"]), 1, w)
            finally:
                ctx.close()


PICK = """() => [...document.querySelectorAll('.cm-event a[href]')].find(a => { const r = a.getBoundingClientRect(); const u = new URL(a.href);
  return r.top > 80 && r.bottom < innerHeight - 10 && r.width > 0 && u.origin === location.origin && u.pathname !== location.pathname
    && !a.target && !a.hasAttribute('data-cm-preview') && !/\\.(ics|pdf)$/.test(u.pathname); }) || null"""


# (round 50 review: conditions, not fixed waits — a slow runner only takes longer) two frames drawn; the page's
# scroll position the same over three frames in a row (a smooth or late scroll over) — page.evaluate awaits these
# promises (wait_for_function never polls an async function)
FRAMES = "() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))"
STILL = """async () => { let last = -1, same = 0;
  for (let i = 0; i < 600 && same < 3; i++) { await new Promise((r) => requestAnimationFrame(r));
    if (scrollY === last) same++; else { same = 0; last = scrollY; } }
  return scrollY; }"""
# backAnchor is done: its list no longer draws every card (.cm-cv-all goes 1.5 s after it put the card back)
DONE = "() => document.readyState === 'complete' && !document.querySelector('section.ev-main.cm-cv-all')"


class BackToCard(unittest.TestCase):
    def test_back_puts_the_card_back(self):
        for pre in ("", "es/"):
            ctx = new_context(1366, 800, lang="es" if pre else "en")
            try:
                page = open_page(ctx, pre + "events/")
                page.wait_for_function("() => document.readyState === 'complete'")
                page.evaluate(STILL)
                end = page.evaluate("document.documentElement.scrollHeight - innerHeight")
                y = 0
                while y < int(end * 0.75):
                    y = min(int(end * 0.75), y + 600)
                    page.evaluate(f"scrollTo({{ top: {y}, behavior: 'instant' }})")
                    page.evaluate(FRAMES)
                page.evaluate(STILL)
                link = page.evaluate_handle(PICK).as_element()
                if not link:
                    self.skipTest("no card link on the screen at 75% of /events/")
                href = link.get_attribute("href")
                top = link.evaluate("a => Math.round(a.getBoundingClientRect().top)")
                with page.expect_navigation(wait_until="load"):
                    link.evaluate("a => a.click()")
                page.go_back(wait_until="load")
                page.wait_for_function(DONE, timeout=15000)
                page.evaluate(STILL)
                after = page.evaluate("""(h) => { const a = document.querySelector('.cm-event a[href="' + h + '"]');
                    return { top: a ? Math.round(a.getBoundingClientRect().top) : null,
                             nav: (performance.getEntriesByType('navigation')[0] || {}).type }; }""", href)
                with self.subTest(lang=pre or "en"):
                    if after["nav"] != "back_forward":
                        self.skipTest(f"the browser kept the page (navigation {after['nav']}): nothing to put back")
                    self.assertIsNotNone(after["top"])
                    self.assertLessEqual(abs(after["top"] - top), 3, {"before": top, **after})
            finally:
                ctx.close()


# =============================================================================================== round 50, second pass
def flyer_page() -> str:
    """/events/ when a card there has "View flyer", else the first event page (English) with one; "" for none."""
    for rel in ("events/index.html", *sorted(p.relative_to(S["site"]).as_posix() for p in (S["site"] / "events").glob("*/index.html"))):
        f = S["site"] / rel
        if f.exists():
            page = f.read_text(encoding="utf-8")
            if 'id="cm-preview"' in page and re.search(r'<a class="btn-secondary btn-sm" href="[^"]+" target="_blank" rel="noopener" data-cm-preview=', page):
                return rel.removesuffix("index.html")
    return ""


class FlyerKeys(unittest.TestCase):
    def test_tab_stays_on_the_viewers_buttons_and_escape_closes_it(self):
        path = flyer_page()
        if not path:
            self.skipTest("no View flyer button in this build")
        for pre in ("", "es/"):
            ctx = new_context(1366, 900, lang="es" if pre else "en")
            try:
                page = open_page(ctx, pre + path)
                btn = page.locator("main a.btn-secondary[data-cm-preview]:visible").first
                # (the test's browser never reaches Google Drive: one of the site's own pages, full of links, stands in
                # for Drive's controls in the frame — with the frame in the Tab order, Tab went into it and stayed)
                depth = (pre + path).strip("/").count("/") + 1
                btn.evaluate("(b, u) => b.setAttribute('data-cm-preview', new URL(u, location.href).href)", "../" * depth + "offline/")
                btn.focus()
                page.keyboard.press("Enter")
                page.wait_for_function("() => document.getElementById('cm-preview').open")
                page.wait_for_function("() => document.getElementById('cm-preview').classList.contains('is-loaded')", timeout=15000)
                seen = []
                for _ in range(15):
                    page.keyboard.press("Tab")
                    seen.append(page.evaluate("""() => { const a = document.activeElement, d = document.getElementById('cm-preview');
                        return { tag: a.tagName, inside: d.contains(a), what: a.hasAttribute('data-cm-close') ? 'close'
                          : a.hasAttribute('data-cm-open') ? 'open' : a.hasAttribute('data-cm-download') ? 'download' : a.tagName }; }"""))
                with self.subTest(lang=pre or "en"):
                    self.assertNotIn("IFRAME", [x["tag"] for x in seen], seen)
                    # (past the last button Chrome's Tab visits its own toolbar — the page's focus is then <body> — and
                    # comes back to the first: never the page behind the dialog)
                    self.assertTrue(all(x["inside"] or x["tag"] == "BODY" for x in seen), seen)
                    self.assertIn("close", [x["what"] for x in seen])
                    page.keyboard.press("Escape")
                    page.wait_for_function("() => !document.getElementById('cm-preview').open", timeout=5000)
            finally:
                ctx.close()


# a CloseWatcher that the test can see: every one made, and whether it was destroyed (Chrome has the real one)
WATCHERS = """(() => { const W = window.CloseWatcher; if (typeof W !== 'function') return; window.__cw = [];
  window.CloseWatcher = class extends W { constructor(...a) { super(...a); this.gone = false; window.__cw.push(this);
    this.addEventListener('close', () => { this.gone = true; }); }
    destroy() { this.gone = true; return super.destroy(); } }; })();"""


GALLERIES = """() => { const seen = []; document.querySelectorAll('main a.glightbox-cm[data-gallery]').forEach((a) => {
  const g = a.getAttribute('data-gallery'); if (a.offsetParent && !seen.includes(g)) seen.push(g); }); return seen; }"""
SLIDE_ALT = """(alt) => { const i = document.querySelector('.gslide.current .gslide-image img');
  return !!i && !i.hasAttribute('aria-labelledby') && i.getAttribute('alt') === alt; }"""


class Lightbox(unittest.TestCase):
    def open(self, page):
        page.locator("main a.glightbox-cm:visible").first.click()
        page.wait_for_selector(".glightbox-container .gslide.current", timeout=15000)

    def test_the_slide_says_what_its_tile_says(self):
        ctx = new_context(1366, 900)
        try:
            page = open_page(ctx, "photos/")
            if not page.locator("main a.glightbox-cm").count():
                self.skipTest("no photos in this build")
            tile_alt = page.locator("main a.glightbox-cm:visible").first.locator("img").get_attribute("alt") or ""
            self.open(page)
            page.wait_for_function("""(alt) => { const i = document.querySelector('.gslide.current .gslide-image img');
                return i && !i.hasAttribute('aria-labelledby') && i.getAttribute('alt') === alt; }""", arg=tile_alt, timeout=15000)
        finally:
            ctx.close()

    def test_every_album_not_only_the_first(self):
        """GLightbox numbers its slides over every photo of the page; the opened album's own list starts at 0: a later
        album (the Historical Archive's) and a covers block once found no tile, and their pictures lost every name."""
        ctx = new_context(1366, 900)
        try:
            page = open_page(ctx, "photos/")
            galleries = page.evaluate(GALLERIES)
            later = [g for g in galleries[1:] if not g.startswith("covers-")][:1] \
                + [g for g in galleries[1:] if g.startswith("covers-") and page.locator(
                    f'main a.glightbox-cm[data-gallery="{g}"]').count() > 1][:1]
            if not later:
                self.skipTest("one album only in this build")
            for g in later:
                with self.subTest(gallery=g):
                    tiles = page.locator(f'main a.glightbox-cm[data-gallery="{g}"]')
                    alts = page.evaluate("""(g) => [...document.querySelectorAll(`main a.glightbox-cm[data-gallery="${g}"]`)]
                        .map((a) => (a.querySelector('img') || {}).alt || '')""", g)
                    self.assertTrue(all(alts), alts)
                    tiles.first.scroll_into_view_if_needed()
                    tiles.first.click()
                    try:
                        page.wait_for_function(SLIDE_ALT, arg=alts[0], timeout=15000)
                        if len(alts) > 1:
                            page.keyboard.press("ArrowRight")
                            page.wait_for_function(SLIDE_ALT, arg=alts[1], timeout=15000)
                    finally:                                # (closed whatever happened: the next album's tile is under it)
                        page.keyboard.press("Escape")
                        page.wait_for_function("() => !document.querySelector('.glightbox-container')", timeout=10000)
        finally:
            ctx.close()

    def test_back_closes_the_slideshow(self):
        ctx = new_context(390, 844)
        ctx.add_init_script(WATCHERS)
        try:
            page = open_page(ctx, "photos/")
            if not page.evaluate("typeof window.CloseWatcher === 'function'"):
                self.skipTest("this browser has no CloseWatcher")
            if not page.locator("main a.glightbox-cm").count():
                self.skipTest("no photos in this build")
            before = page.evaluate("history.length")
            self.open(page)
            self.assertEqual(page.evaluate("window.__cw.filter((w) => !w.gone).length"), 1, "one watcher while it is open")
            self.assertEqual(page.evaluate("history.length"), before, "no history step")
            page.evaluate("window.__cw[window.__cw.length - 1].requestClose()")
            page.wait_for_function("() => !document.querySelector('.glightbox-container')", timeout=10000)
            self.assertTrue(page.url.endswith("/photos/"), page.url)
            # opened again and closed by its own button: its watcher goes with it
            self.open(page)
            page.locator(".glightbox-container .gclose").click()
            page.wait_for_function("() => !document.querySelector('.glightbox-container')", timeout=10000)
            self.assertEqual(page.evaluate("window.__cw.filter((w) => !w.gone).length"), 0)
        finally:
            ctx.close()


LAST_ROWS = """() => [...document.querySelectorAll('ul.cm-photo-grid.has-feature')].map((ul) => {
  const shown = [...ul.children].filter((li) => getComputedStyle(li).display !== 'none');
  const tops = shown.map((li) => Math.round(li.getBoundingClientRect().top));
  const cols = getComputedStyle(ul).gridTemplateColumns.split(' ').length;
  const last = Math.max(...tops);
  const onLast = shown.filter((li, i) => tops[i] === last);
  // alone: one photo on the last row that does not take the row's width (a wide tile that does is no gap)
  const lone = onLast.length === 1 && onLast[0].getBoundingClientRect().width < 0.75 * ul.getBoundingClientRect().width;
  return { cols, n: tops.length, last: onLast.length, lone, rows: new Set(tops).size,
           id: ul.closest('section') ? ul.closest('section').id : '' };
})"""


class LastRow(unittest.TestCase):
    def test_no_photo_alone_on_the_last_row(self):
        """At 2 (a phone), 3, 4 and 6 columns — the albums as they open and once every "Show all" is pressed."""
        for width in (390, 800, 1366, 1920):
            ctx = new_context(width, 900)
            try:
                page = open_page(ctx, "photos/")
                for state in ("folded", "all"):
                    if state == "all":
                        # every album's "Show all" on screen, pressed (no pointer: a sticky bar may lie over one)
                        page.evaluate("() => document.querySelectorAll('main .cm-more button').forEach((b) => { if (b.offsetParent) b.click(); })")
                        page.wait_for_function("() => ![...document.querySelectorAll('main .cm-more')].some((d) => d.offsetParent)",
                                               timeout=5000)
                    grids = page.evaluate(LAST_ROWS)
                    if not grids:
                        self.skipTest("no album of five photos or more in this build")
                    for g in grids:
                        with self.subTest(width=width, state=state, album=g["id"]):
                            if g["rows"] > 1 and g["cols"] >= 2:
                                self.assertFalse(g["lone"], g)
            finally:
                ctx.close()


VISIBLE = "() => [...document.querySelectorAll('li[data-gvg]')].filter((li) => !li.hidden).map((li) => li.id)"
WORDS = """(t) => [...document.querySelectorAll('li[data-gvg]')].filter((li) => (' ' + li.getAttribute('data-q')
  .normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ')).includes(' ' + t)).map((li) => li.id)"""


class Finder(unittest.TestCase):
    def type(self, page, text):
        box = page.locator("input[x-model\\.debounce\\.150ms='q']")
        box.fill(text)
        page.wait_for_function("(t) => new URLSearchParams(location.search).get('q') === t.trim() || !t.trim()", arg=text, timeout=5000)

    def test_word_starts_any_word_and_the_address(self):
        for pre in ("", "es/"):
            ctx = new_context(1366, 900, lang="es" if pre else "en")
            try:
                page = open_page(ctx, pre + "meetings/")
                if not page.locator("li[data-gvg]").count():
                    self.skipTest("no Grapevine meetings in this build")
                with self.subTest(lang=pre or "en", case="word starts"):
                    self.type(page, "ok")
                    self.assertEqual(sorted(page.evaluate(VISIBLE)), sorted(page.evaluate(WORDS, "ok")))
                # two words no group has both of: the groups with either, and the line says so
                pair = page.evaluate("""() => { const cards = [...document.querySelectorAll('li[data-gvg]')];
                    const city = (li) => (li.querySelector('.cm-gvg-where') || {}).textContent || '';
                    const w = (li) => city(li).trim().split(/[ ,·]+/)[0].toLowerCase();
                    for (const a of cards) for (const b of cards) { const x = w(a), y = w(b);
                      if (x && y && x.length > 3 && y.length > 3 && x !== y && !cards.some((c) => { const q = ' ' + c.getAttribute('data-q');
                        return q.includes(' ' + x) && q.includes(' ' + y); })) return [x, y]; }
                    return null; }""")
                if pair:
                    with self.subTest(lang=pre or "en", case="any word", pair=pair):
                        self.type(page, f"{pair[0]}, {pair[1]}")
                        shown = page.evaluate(VISIBLE)
                        want = set(page.evaluate(WORDS, pair[0])) | set(page.evaluate(WORDS, pair[1]))
                        self.assertEqual(set(shown), want)
                        note = page.evaluate("document.querySelector('[x-data=\"cmGvMeetings()\"]').getAttribute('data-partial')")
                        self.assertIn(note, page.locator("p[x-text='statusText']").inner_text())
                with self.subTest(lang=pre or "en", case="the address"):
                    self.type(page, "ok")
                    day = page.evaluate("[...document.querySelectorAll('select[x-model=\"day\"] option')].find((o) => o.value && !o.disabled).value")
                    page.select_option("select[x-model='day']", day)
                    page.wait_for_function("(d) => new URLSearchParams(location.search).get('day') === d", arg=day, timeout=5000)
                    shown = page.evaluate(VISIBLE)
                    page.reload(wait_until="load")
                    page.wait_for_function("() => window.Alpine && document.querySelector('li[data-gvg]')")
                    self.assertEqual(page.locator("input[x-model\\.debounce\\.150ms='q']").input_value(), "ok")
                    self.assertEqual(page.locator("select[x-model='day']").input_value(), day)
                    self.assertEqual(page.evaluate(VISIBLE), shown)
            finally:
                ctx.close()

    def test_a_link_with_filters_opens_them_on_a_phone(self):
        """Review: a shared link that sets how and nearby opens the phone's folded "Filters" (never "Showing 0 of 23"
        with its cause hidden); a plain visit keeps them folded."""
        ctx = new_context(390, 844)
        try:
            page = open_page(ctx, "meetings/")
            if not page.locator("li[data-gvg]").count():
                self.skipTest("no Grapevine meetings in this build")
            more = page.locator(".cm-gvm-more-toggle button")
            self.assertEqual(more.get_attribute("aria-expanded"), "false")
            page.goto(page.url.split("?")[0].split("#")[0] + "?how=online&nearby=0", wait_until="load")
            page.wait_for_function("() => window.Alpine && document.querySelector('li[data-gvg]')")
            page.wait_for_function("() => document.querySelector('.cm-gvm-more-toggle button').getAttribute('aria-expanded') === 'true'",
                                   timeout=5000)
            self.assertTrue(page.locator("select[x-model='day']").is_visible(), "the filters it set are on screen")
        finally:
            ctx.close()


# each countdown of the page (the committee meeting's, the Grapevine Meeting's): its tiles, those shown, on how many rows
TILES = """() => [...document.querySelectorAll('.cm-tiles')].filter((g) => g.offsetParent).map((g) => {
  const t = [...g.children].filter((x) => x.classList.contains('cm-tile'));
  const shown = t.filter((x) => getComputedStyle(x).display !== 'none');
  return { all: t.length, shown: shown.length, tops: new Set(shown.map((x) => Math.round(x.getBoundingClientRect().top))).size,
           labels: shown.map((x) => { const l = x.querySelector('.cm-tile-label'); return l ? Math.round(l.getBoundingClientRect().height) : 0; }),
           line: shown.length ? parseFloat(getComputedStyle(shown[0].querySelector('.cm-tile-label')).lineHeight) || 16 : 0 }; })"""


class Countdown(unittest.TestCase):
    def test_motion_reduced_no_seconds(self):
        for width in (320, 390, 1366):
            ctx = new_context(width, 900)
            try:
                page = open_page(ctx, "meetings/")
                page.wait_for_function("() => window.Alpine && document.querySelector('.cm-tiles')")
                groups = page.evaluate(TILES)
                if not groups:
                    self.skipTest("no countdown on /meetings/ in this build")
                for t in groups:
                    with self.subTest(width=width):
                        self.assertEqual((t["all"], t["shown"], t["tops"]), (4, 3, 1), t)
                        for h in t["labels"]:
                            self.assertLess(h, t["line"] * 1.6, f"a label broke in two: {t}")
            finally:
                ctx.close()
        ctx = S["browser"].new_context(viewport={"width": 1366, "height": 900}, reduced_motion="no-preference",
                                       timezone_id="America/Chicago", service_workers="block")
        try:
            page = open_page(ctx, "meetings/")
            page.wait_for_function("() => window.Alpine && document.querySelector('.cm-tiles')")
            for t in page.evaluate(TILES):
                self.assertEqual((t["all"], t["shown"], t["tops"]), (4, 4, 1), t)
        finally:
            ctx.close()


# "Next up" as it is drawn: `shown` lines; `cut`, the titles that lose words (a box shorter than its lines, or words
# past their card); `days`, the days whose figures take two lines or leave their tile (a range, "29–31")
STRIP = r"""() => {
  const items = [...document.querySelectorAll('#ev-nextup .ev-nextup-item')].filter((a) => a.getClientRects().length);
  const lines = (el) => { const rg = document.createRange(); rg.selectNodeContents(el); return [...rg.getClientRects()].filter((r) => r.width > 0.5); };
  const past = (el, box) => { const b = box.getBoundingClientRect();
    return lines(el).some((r) => r.right > b.right + 0.5 || r.left < b.left - 0.5 || r.bottom > b.bottom + 0.5 || r.top < b.top - 0.5); };
  return { shown: items.length,
    cut: items.filter((a) => { const t = a.querySelector('.ev-nextup-t');
      return t.scrollHeight > t.clientHeight + 1 || t.scrollWidth > t.clientWidth + 1 || past(t, a); }).map((a) => a.querySelector('.ev-nextup-t').textContent),
    days: items.map((a) => a.querySelector('.ev-nextup-n')).filter((n) => new Set(lines(n).map((r) => Math.round(r.top))).size !== 1
      || past(n, n.closest('.ev-nextup-day'))).map((n) => n.textContent) }; }"""


class NextUp(unittest.TestCase):
    def whole(self, page, where: str) -> list[str]:
        """What is wrong with the strip as it stands: nothing, when every line is whole."""
        r, bad = page.evaluate(STRIP), []
        if not r["shown"]:
            bad.append(f"{where}: no line shown")
        if r["cut"]:
            bad.append(f"{where}: cut: {r['cut']}")
        if r["days"]:
            bad.append(f"{where}: a day's figures on two lines or past their tile: {r['days']}")
        if split := page.evaluate(SPLIT_FITTING, ".ev-nextup-item"):
            bad.append(f"{where}: words broken in two: {sorted(set(split))}")
        side = page.evaluate(SIDEWAYS)
        if side["moved"] > 0 or side["scrollWidth"] > side["width"]:
            bad.append(f"{where}: scrolls sideways ({side['scrollWidth']} in {side['width']}): {side['wide']}")
        return bad

    def test_titles_are_never_cut_on_a_tablet(self):
        for pre in ("", "es/"):
            ctx = new_context(768, 1024, lang="es" if pre else "en")
            try:
                page = open_page(ctx, pre + "events/")
                if not page.locator("#ev-nextup").count():
                    self.skipTest("no event to come in this build")
                with self.subTest(lang=pre or "en"):
                    self.assertEqual(self.whole(page, "768px"), [])
            finally:
                ctx.close()

    def test_the_longest_titles_are_whole_at_every_size(self):
        """(round 55) The strip held its titles to two or three lines: four-line ones lost their end on a tablet from
        January 9 to 13 and 20 to 31, 2027 (and "La tecnología y Grapevine en IP/CCP (en inglés)" at 640px in December
        2026), larger text left each of three titles in a row 64–125px, and "coordinadores" pushed the Spanish page
        sideways at 150 % with relaxed spacing on a 320px phone. The day's own titles would show it in those weeks
        only: the longest ones are put there, a range of days beside them."""
        problems = []
        for lang in ("en", "es"):
            # (the widths: phones, then the narrowest and the widest screen of each layout — with a reading setting on,
            # the strip is one line under the other at every width)
            for prefs, widths in ((None, (320, 390, 640, 768, 1023)), ({"spacing": "relaxed"}, (320, 768)), ({"text": 115}, (320, 768)),
                                  ({"text": 130}, (320, 768)), ({"text": 150}, (320, 390, 768)), ({"text": 150, "spacing": "relaxed"}, (320, 390, 768))):
                ctx = new_context(320, 900, lang=lang, prefs=prefs)
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "events/")
                    if not page.locator("#ev-nextup").count():
                        self.skipTest("no event to come in this build")
                    seen = 0
                    for titles in chain([["the day's own"]], put_titles(page, NEXT_UP, lang)):
                        for width in widths:
                            page.set_viewport_size({"width": width, "height": 900})
                            page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")
                            problems += self.whole(page, f"/{'es/' if lang == 'es' else ''}events/ {width}px {prefs or '100 %'} {titles}")
                        page.set_viewport_size({"width": 320, "height": 900})
                        page.evaluate("() => { for (const n of document.querySelectorAll('#ev-nextup .ev-nextup-n')) n.textContent = '29–31'; }")
                        seen += 1
                    self.assertGreater(seen, 1, "the longest titles were never in the strip")
                finally:
                    ctx.close()
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
