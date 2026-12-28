"""Round 40 · Committee › Games in a real browser (tests/browser/__init__.py says how to run these; the site server, the
browser and the helpers are test_site_in_browser.py's; tests/test_r40_games_hub.py has the built pages' static checks
and tests/test_r40_games_core.py the shared core's, in Node). The hub: src/pages/games.njk; the old Bingo address:
src/pages/gvr-bingo-redirect.njk; the browser helpers every new game uses: src/assets/js/games-ui.js (window.GVGamesUI).

  * Hub          — /games/ and /es/games/ at 1440px, light and dark: a card for each game the build has, each button
                   going to its game (Bingo's opens the builder with its card), the menu's Committee entry marking
                   Games, no script error or console error; on a 320px phone at 150 % text (and relaxed spacing): never
                   sideways, no word of a card's name, a chip or a button broken in two.
  * OldAddress   — an old bingo link, /gvr/bingo/#grid=4x4&code=K7Q2&lang=es… (and /es/gvr/bingo/, with a ?query),
                   lands on /games/bingo/ with the very same address after it (the ?query and the #hash), and the
                   builder makes the cards that link describes (4×4, code K7Q2, in Spanish).
  * MoreGames    — /gvr/'s Bingo section: "More games" goes to the hub of the same language.
  * GamesUI      — GVGamesUI loaded on the hub (games-core.js, games-ui.js, as a game page loads them): storage
                   under "gv-games:<game>" (set, get, remove; a browser whose storage throws gives null / false, never an
                   error); print() puts html[data-print] and ONE @page rule (the paper's size, margin 0) in place
                   before window.print() — only once the page's pictures are decoded —, and afterprint takes both
                   away; the browser's own Print (beforeprint) does the same through watchPrint; copyLink writes the
                   settings into the address and copies it, and with no way to copy shows the address in its box,
                   selected; randomIndex draws from crypto, every value in range and each about as often; fitPaper
                   scales a sheet to its column; ui() and sheetWord() read the page's words.

The whole module takes well under a minute on a Windows PC (one browser, one site server: test_site_in_browser.py's).
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path
from urllib.parse import urlsplit

from browser.test_r38_large_text import SPLIT_WORDS
from browser.test_site_in_browser import (S, SIDEWAYS, new_context, open_page,  # noqa: F401
                                          setUpModule, tearDownModule, url)

ROOT = Path(__file__).resolve().parents[2]
WORDS = {k: v for f in ("games.json", "common.json", "bingo.json") for k, v in
         json.loads((ROOT / "src" / "_i18n" / f).read_text(encoding="utf-8")).items()}
LOCAL = re.compile(r"^https?://127\.0\.0\.1[:/]")


def w(key: str, lang: str) -> str:
    return WORDS[key][lang]


def pre(lang: str) -> str:
    return "es/" if lang == "es" else ""


def watch(page, errors: list, where: str) -> None:
    """Script errors and console errors of this page go into `errors` (not a request to another site: the browser
    never reaches one here)."""
    page.on("pageerror", lambda e: errors.append(f"{where}: {str(e).splitlines()[0][:200]}"))

    def console(msg):
        if msg.type != "error":
            return
        loc = (msg.location or {}).get("url") or ""
        if msg.text.startswith("Failed to load resource") and loc and not LOCAL.match(loc):
            return
        errors.append(f"{where}: console: {msg.text.splitlines()[0][:200]}")
    page.on("console", console)


def shown_games() -> list[str]:
    """The games whose page the build has (src/_data/games.js shows a game only when its page exists)."""
    return [slug for slug in ("bingo", "word-search", "crossword", "missing-titles", "prize-wheel", "raffle", "tic-tac-toe")
            if (S["site"] / "games" / slug / "index.html").is_file()]


class Hub(unittest.TestCase):
    def test_the_cards_the_menu_and_no_error(self):
        games = shown_games()
        self.assertIn("bingo", games)
        for lang in ("en", "es"):
            for theme in ("light", "dark"):
                with self.subTest(lang=lang, theme=theme):
                    ctx = new_context(1440, 900, lang=lang, theme=theme)
                    errors: list[str] = []
                    try:
                        page = ctx.new_page()
                        watch(page, errors, f"/{pre(lang)}games/")
                        page.goto(url(pre(lang) + "games/"), wait_until="load", timeout=60_000)
                        cards = page.evaluate("""() => [...document.querySelectorAll('li.gm-game')].map((c) => ({
                          slug: c.dataset.game, href: c.querySelector('a').getAttribute('href'),
                          name: c.querySelector('h3').textContent.trim(), h: c.getBoundingClientRect().height }))""")
                        self.assertEqual([c["slug"] for c in cards], games)
                        for c in cards:
                            self.assertTrue(c["href"].endswith(f"/{pre(lang)}games/{c['slug']}/"), c)
                            self.assertGreater(c["h"], 80)
                        # the header's Committee menu says it holds the page you are on; open it: Games is marked
                        btn = page.locator("header button[aria-controls^='nav-menu-']").filter(has_text=w("nav.committee", lang)).first
                        self.assertTrue(btn.is_visible(), "the header's menus at 1440px")
                        self.assertIn(w("nav.current_section", lang), btn.text_content())
                        btn.click()
                        cur = page.locator(f'header a[aria-current="page"][href$="/{pre(lang)}games/"]').first
                        cur.wait_for(state="visible", timeout=5_000)
                        self.assertIn(w("nav.games", lang), cur.inner_text())
                        page.keyboard.press("Escape")
                        if theme == "dark":
                            dark = page.evaluate("document.documentElement.getAttribute('data-theme')")
                            self.assertEqual(dark, "dark")
                        if lang == "en" and theme == "light":
                            page.locator('li.gm-game[data-game="bingo"] a').click()
                            page.wait_for_url(re.compile(r"/games/bingo/$"), timeout=30_000)
                            page.wait_for_selector(".bgo-stage .bgo-card", timeout=20_000)
                        self.assertEqual(errors, [])
                    finally:
                        ctx.close()

    def test_a_small_phone_at_large_text(self):
        problems = []
        for lang in ("en", "es"):
            for prefs in ({"text": 150}, {"text": 150, "spacing": "relaxed"}):
                ctx = new_context(320, 800, lang=lang, prefs=prefs)
                try:
                    page = open_page(ctx, pre(lang) + "games/")
                    page.wait_for_timeout(200)
                    where = f"/{pre(lang)}games/ 320px {prefs}"
                    s = page.evaluate(SIDEWAYS)
                    if s["moved"] > 0 or s["scrollWidth"] > s["width"]:
                        problems.append(f"{where}: scrolls {s['moved']}px sideways: {s['wide']}")
                    split = page.evaluate(SPLIT_WORDS, ".gm-game-name, .gm-kind, .gm-game-foot a, .gm-tip-h, #ask h2, .hero-actions a")
                    if split:
                        problems.append(f"{where}: words broken in two: {sorted(set(split))}")
                finally:
                    ctx.close()
        self.assertEqual(problems, [])


class OldAddress(unittest.TestCase):
    def test_an_old_bingo_link_makes_the_same_cards_at_the_new_address(self):
        cases = (("en", "", "#grid=4x4&code=K7Q2&lang=es&event=Taller%20de%20La%20Vi%C3%B1a"),
                 ("es", "?utm=qr", "#grid=3x3&code=GV65&lang=en"))
        for lang, query, hash_ in cases:
            with self.subTest(lang=lang):
                ctx = new_context(1280, 900, lang=lang)
                errors: list[str] = []
                try:
                    page = ctx.new_page()
                    watch(page, errors, f"/{pre(lang)}gvr/bingo/")
                    page.goto(url(pre(lang) + "gvr/bingo/" + query + hash_), wait_until="load", timeout=60_000)
                    # (the builder keeps the address in step with its settings once it has read them: the hash it
                    # was given shows in the cards below, the query stays as it came)
                    page.wait_for_url(re.compile(re.escape(url(pre(lang) + "games/bingo/") + query) + "#"), timeout=30_000)
                    self.assertEqual(page.evaluate("location.search"), query)
                    page.wait_for_selector(".bgo-stage .bgo-card", timeout=20_000)
                    page.wait_for_function("() => document.getElementById('bgo-code') && document.getElementById('bgo-code').value", timeout=20_000)
                    card = page.evaluate("""() => { const c = document.querySelector('.bgo-stage .bgo-card');
                      return { lang: c.lang, cells: c.querySelectorAll('.bgo-cell').length, code: document.getElementById('bgo-code').value }; }""")
                    m = re.search(r"grid=(\d+)x(\d+)&code=(\w+)&lang=(\w+)", hash_)
                    self.assertEqual(card, {"lang": m.group(4), "cells": int(m.group(1)) * int(m.group(2)), "code": m.group(3)})
                    if "event=" in hash_:
                        self.assertEqual(page.locator("#bgo-event").input_value(), "Taller de La Viña")
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()


class MoreGames(unittest.TestCase):
    def test_the_corners_more_games_link(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = new_context(1280, 900, lang=lang)
                try:
                    page = open_page(ctx, pre(lang) + "gvr/")
                    link = page.locator("#bingo a", has_text=w("games.more", lang))
                    self.assertEqual(link.count(), 1)
                    link.click()
                    page.wait_for_url(re.compile(re.escape(url(pre(lang) + "games/")) + r"$"), timeout=30_000)
                    self.assertGreater(page.locator("li.gm-game").count(), 0)
                finally:
                    ctx.close()


# GVGamesUI on the hub, loaded as a game page loads it (games-core.js, then games-ui.js)
LOAD_UI = """async ([core, ui]) => {
  const add = (src) => new Promise((ok, no) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = no; document.head.appendChild(s); });
  await add(core); await add(ui);
  return !!(window.GVGames && window.GVGamesUI && window.GVGamesUIReady);
}"""


class GamesUI(unittest.TestCase):
    def open_ui(self, ctx, errors=None):
        page = ctx.new_page()
        if errors is not None:
            watch(page, errors, "/games/ + games-ui.js")
        page.goto(url("games/"), wait_until="load", timeout=60_000)
        ok = page.evaluate(LOAD_UI, [url("assets/js/games-core.js"), url("assets/js/games-ui.js")])
        self.assertTrue(ok, "games-core.js and games-ui.js load and define their modules")
        return page

    def test_storage_and_a_storage_that_throws(self):
        ctx = new_context(1280, 900)
        errors: list[str] = []
        try:
            page = self.open_ui(ctx, errors)
            r = page.evaluate("""() => { const U = window.GVGamesUI;
              const set = U.storage.set('wheel', { a: 1, list: ['x', 'ñ'] });
              const raw = localStorage.getItem('gv-games:wheel');
              const got = U.storage.get('wheel');
              const part = U.storage.set('raffle', { n: 7 }, 'draw') && localStorage.getItem('gv-games:raffle:draw');
              const removed = U.storage.remove('wheel') && localStorage.getItem('gv-games:wheel') === null;
              localStorage.setItem('gv-games:bad', '{not json');
              const bad = U.storage.get('bad');
              // a browser whose storage throws (a private window, storage blocked)
              const P = Storage.prototype, keep = [P.getItem, P.setItem, P.removeItem];
              P.getItem = P.setItem = P.removeItem = () => { throw new Error('blocked'); };
              let threw = false, blocked;
              try { blocked = [U.storage.get('raffle', 'draw'), U.storage.set('x', 1), U.storage.remove('x')]; } catch (e) { threw = true; }
              [P.getItem, P.setItem, P.removeItem] = keep;
              return { set, raw, got, part, removed, bad, threw, blocked }; }""")
            self.assertTrue(r["set"])
            self.assertEqual(json.loads(r["raw"]), {"a": 1, "list": ["x", "ñ"]})
            self.assertEqual(r["got"], {"a": 1, "list": ["x", "ñ"]})
            self.assertEqual(json.loads(r["part"]), {"n": 7})
            self.assertTrue(r["removed"])
            self.assertIsNone(r["bad"])
            self.assertFalse(r["threw"])
            self.assertEqual(r["blocked"], [None, False, False])
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_print_and_the_browsers_own_print(self):
        ctx = new_context(1280, 900)
        try:
            page = self.open_ui(ctx)
            r = page.evaluate("""async () => { const U = window.GVGamesUI, html = document.documentElement;
              const seen = [];
              const at = () => ({ attr: html.getAttribute('data-print'), styles: document.querySelectorAll('#gm-page').length,
                                  rule: (document.getElementById('gm-page') || {}).textContent || '',
                                  decoded: [...document.querySelectorAll('.gm-print img')].every((i) => i.complete && i.naturalWidth > 0) });
              window.print = () => { seen.push(at()); };
              // the print container, with a picture to wait for
              const box = document.createElement('div'); box.className = 'gm-print';
              const sheet = document.createElement('section'); sheet.className = 'gm-sheet';
              const img = document.createElement('img'); img.alt = ''; img.src = document.querySelector('link[rel="icon"][type="image/png"]').href;
              sheet.appendChild(img); box.appendChild(sheet); document.querySelector('main').appendChild(box);
              let prepared = 0, cleaned = 0;
              const ok = await U.print('test', { paper: 'a4', orient: 'landscape', prepare: () => { prepared++; }, cleanup: () => { cleaned++; } });
              const during = { printing: U.printing() };
              window.dispatchEvent(new Event('afterprint'));
              const after = at();
              // a prepare that says "no sheets": nothing printed
              const none = await U.print('test', { prepare: () => false });
              // the browser's own Print: beforeprint makes the sheets at once (watchPrint), afterprint cleans up
              U.watchPrint('test', { prepare: () => { prepared++; return { paper: 'letter', orient: 'portrait' }; }, cleanup: () => { cleaned++; } });
              window.dispatchEvent(new Event('beforeprint'));
              const own = at();
              window.dispatchEvent(new Event('afterprint'));
              const ownAfter = at();
              return { ok, seen, during, after, none, own, ownAfter, prepared, cleaned, calls: seen.length }; }""")
            self.assertTrue(r["ok"])
            self.assertEqual(r["calls"], 1)
            self.assertEqual(r["seen"][0], {"attr": "test", "styles": 1, "rule": "@page { size: A4 landscape; margin: 0; }", "decoded": True})
            self.assertEqual(r["during"], {"printing": "test"})
            self.assertEqual((r["after"]["attr"], r["after"]["styles"]), (None, 0), "afterprint puts the page back")
            self.assertFalse(r["none"])
            self.assertEqual((r["own"]["attr"], r["own"]["rule"]), ("test", "@page { size: letter portrait; margin: 0; }"))
            self.assertEqual((r["ownAfter"]["attr"], r["ownAfter"]["styles"]), (None, 0))
            self.assertEqual((r["prepared"], r["cleaned"]), (2, 2))
            # only the print container on paper while html[data-print] is set (areas/games.css on a game page; the hub
            # links games.css too): the browser's print media
            page.evaluate("""() => { document.documentElement.setAttribute('data-print', 'test');
              const s = document.createElement('section'); s.className = 'gm-sheet'; s.textContent = 'sheet';
              let box = document.querySelector('.gm-print'); box.textContent = ''; box.appendChild(s); }""")
            page.emulate_media(media="print")
            vis = page.evaluate("""() => ({ header: getComputedStyle(document.querySelector('header')).display,
              hero: getComputedStyle(document.querySelector('.gv-hero')).display,
              box: getComputedStyle(document.querySelector('.gm-print')).display,
              sheet: getComputedStyle(document.querySelector('.gm-print .gm-sheet')).breakAfter })""")
            self.assertEqual((vis["header"], vis["hero"], vis["box"]), ("none", "none", "block"))
            page.emulate_media(media="screen")
            self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.gm-print')).display"), "none")
        finally:
            ctx.close()

    def test_copy_a_link_and_the_box_when_nothing_copies(self):
        ctx = new_context(1280, 900)
        try:
            here = urlsplit(url(""))
            ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=f"{here.scheme}://{here.netloc}")
            page = self.open_ui(ctx)
            r = page.evaluate("""async () => { const U = window.GVGamesUI;
              const one = await U.copyLink({ level: 'hard', themes: ['books', 'steps'], same: true });
              let clip = null; try { clip = await navigator.clipboard.readText(); } catch (e) { clip = 'unreadable'; }
              const hash = location.hash;
              // no way to copy: the address goes in its box, shown and selected
              const field = document.createElement('input'); field.hidden = true; field.readOnly = true; document.querySelector('main').appendChild(field);
              Object.defineProperty(navigator, 'clipboard', { value: undefined, configurable: true });
              document.execCommand = () => false;
              const two = await U.copyLink('#code=K7Q2', { field });
              return { one, clip, hash, two, shown: !field.hidden, value: field.value, focused: document.activeElement === field,
                       selected: field.selectionStart === 0 && field.selectionEnd === field.value.length,
                       hashSettings: U.hashSettings(), cleared: (U.clearHash(), location.hash) }; }""")
            self.assertTrue(r["one"]["ok"])
            self.assertTrue(r["one"]["url"].endswith("/games/#level=hard&themes=books,steps&same=1"), r["one"]["url"])
            self.assertEqual(r["hash"], "#level=hard&themes=books,steps&same=1")
            if r["clip"] != "unreadable":
                self.assertEqual(r["clip"], r["one"]["url"])
            self.assertFalse(r["two"]["ok"])
            self.assertTrue(r["two"]["url"].endswith("/games/#code=K7Q2"))
            self.assertTrue(r["shown"] and r["focused"] and r["selected"])
            self.assertEqual(r["value"], r["two"]["url"])
            self.assertEqual(r["hashSettings"], {"code": "K7Q2"})
            self.assertEqual(r["cleared"], "")
        finally:
            ctx.close()

    def test_a_fair_draw_the_paper_and_the_words(self):
        ctx = new_context(1280, 900)
        try:
            page = self.open_ui(ctx)
            r = page.evaluate("""() => { const U = window.GVGamesUI;
              const counts = new Array(6).fill(0);
              for (let i = 0; i < 6000; i++) counts[U.randomIndex(6)]++;
              const u = U.randomUint32();
              // the paper: a Letter sheet (8.5in) in a 400px column
              const stage = document.createElement('div'); stage.className = 'gm-stage'; stage.style.width = '400px';
              const sheet = document.createElement('section'); sheet.className = 'gm-sheet';
              stage.appendChild(sheet); document.querySelector('main').appendChild(stage);
              const k = U.fitPaper(stage, sheet);
              const kMax = U.fitPaper(stage, sheet, { maxH: 300 });
              const box = { h: stage.getBoundingClientRect().height, w: sheet.getBoundingClientRect().width };
              // the words a game page hands over (base.njk gamesWords): here, made up
              const add = (id, v) => { const s = document.createElement('script'); s.type = 'application/json'; s.id = id; s.textContent = JSON.stringify(v); document.body.appendChild(s); };
              add('gm-ui', { sheet_n: 'Sheet {n} of {total}', link_copied: 'Link copied' });
              add('gm-sheet', { en: { puzzle_of: 'Puzzle {n} of {total} · Code {code}' }, es: { puzzle_of: 'Juego {n} de {total} · Código {code}' } });
              return { counts, u, k, kMax, box, ui: U.ui('sheet_n', { n: 2, total: 5 }), missing: U.ui('nope'),
                       es: U.sheetWord('es', 'puzzle_of', { n: 1, total: 3, code: 'GV65' }), fr: U.sheetWord('fr', 'puzzle_of', { n: 1, total: 1, code: 'X' }),
                       motion: U.reducedMotion(), full: U.isFullscreen() }; }""")
            for n in r["counts"]:
                self.assertTrue(800 < n < 1200, r["counts"])
            self.assertTrue(isinstance(r["u"], int) and 0 <= r["u"] < 2 ** 32)
            self.assertAlmostEqual(r["k"], 400 / (8.5 * 96), places=3)
            self.assertAlmostEqual(r["kMax"], 300 / (11 * 96), places=3)
            self.assertAlmostEqual(r["box"]["h"], 300, delta=1)
            self.assertEqual(r["ui"], "Sheet 2 of 5")
            self.assertEqual(r["missing"], "")
            self.assertEqual(r["es"], "Juego 1 de 3 · Código GV65")
            self.assertEqual(r["fr"], "Puzzle 1 of 1 · Code X", "an unknown language: the English words")
            self.assertTrue(r["motion"], "new_context asks for reduced motion")
            self.assertFalse(r["full"])
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
