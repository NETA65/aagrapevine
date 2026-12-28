"""/shop/#books in a real browser (tests/browser/__init__.py says how to run these; the site server, Playwright and the
browser are test_site_in_browser's) — round 40, the stores' books listings on the Shop page.

  * BooksSection — English and Spanish: the section draws its two groups (the page language's store first), each
                   folded to its first FOLD titles (since round 50 in whole rows: 5 to 8 by the grid's columns) with
                   a "Show all" button (aria-expanded) that shows the rest (review of round 40: 59 cards before the
                   subscription prices), the covers in view load, and the filter works
                   with the mouse and the keyboard: a publication chip shows that store's group alone, a kind chip only
                   that kind's cards — every one of them (a store without one hides its group) —, each chip says it is
                   on (aria-pressed) and the live line says how many show; a choice with nothing in it (La Viña's book
                   sets) says so on the page, and its button brings every kind back; no script error.
  * BooksAnchor  — an address that names a card past the fold (/shop/#book-gv-…, the site search's links) shows it:
                   nothing is folded, the card is on the screen.
  * BooksPhone   — on a 320-pixel phone at 150 % text (both languages) the books are rows that never reach past the
                   screen: the page does not scroll sideways.

What the section says on a given day (the Book of the Month's price, the notes around an announced book price change)
is tests/test_r40_books.py's (the filter in Node, the page built from the template with books of the test's own).
"""
from __future__ import annotations

import json
import unittest

from browser.test_site_in_browser import (S, SIDEWAYS, new_context, open_page, setUpModule, tearDownModule)  # noqa: F401

SHOWN = """() => [...document.querySelectorAll('#books li.shop-bk')].filter((li) => li.offsetParent !== null)
  .map((li) => li.closest('.shop-books-pub').dataset.pub + ':' + li.dataset.kind)"""
FOLD = 8                    # eleventy/filters/shop.js BOOKS_FOLD
# (round 50) …in whole rows (shop.css): of a store with more than FOLD titles, the most whole rows of the grid's columns
# that are not more than FOLD — 6, 5, 6, 7 titles at 3, 5, 6, 7 columns; FOLD itself at 1, 2, 4 and 8
COLS = """() => getComputedStyle(document.querySelector('#books .shop-books-grid')).gridTemplateColumns.split(' ').length"""


def fold_at(page) -> int:
    cols = page.evaluate(COLS)
    return FOLD if cols <= 1 else cols * (FOLD // cols)


def built_books() -> list[dict]:
    """The build's books (its data/site/shop.json, as the pages were built from it)."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    doc = json.loads((root / "data" / "site" / "shop.json").read_text(encoding="utf-8"))
    return [b for b in doc.get("books") or [] if b.get("url")]


class BooksSection(unittest.TestCase):
    def test_the_section_and_its_filter(self):
        books = built_books()
        if not books:
            self.skipTest("the build's shop.json has no books")
        n = {p: sum(1 for b in books if b["pub"] == p) for p in ("gv", "lv")}
        sets = sum(1 for b in books if b["kind"] == "set")
        errors: list[str] = []
        for lang in ("en", "es"):
            ctx = new_context(1280, 900, lang=lang)
            try:
                page = open_page(ctx, ("es/" if lang == "es" else "") + "shop/#books", errors)
                page.wait_for_selector("#books .shop-books-bar", state="visible", timeout=10_000)
                order = page.eval_on_selector_all("#books .shop-books-pub", "(els) => els.map((e) => e.dataset.pub)")
                self.assertEqual(order, ["lv", "gv"] if lang == "es" else ["gv", "lv"])
                # the fold: each store's first titles (FOLD, in whole rows: fold_at), and a button for the rest
                shown = page.evaluate(SHOWN)
                fold = fold_at(page)
                for p in ("gv", "lv"):
                    self.assertEqual(sum(1 for x in shown if x.startswith(p + ":")), fold if n[p] > FOLD else n[p], p)
                more = page.locator("#books .shop-books-pub[data-pub=gv] .shop-books-more button")
                if n["gv"] > FOLD:
                    self.assertEqual(more.get_attribute("aria-expanded"), "false")
                    self.assertIn(str(n["gv"]), more.text_content())
                    more.click()
                    self.assertEqual(more.get_attribute("aria-expanded"), "true")
                    self.assertEqual(sum(1 for x in page.evaluate(SHOWN) if x.startswith("gv:")), n["gv"], "all of them")
                    more.click()
                    self.assertEqual(sum(1 for x in page.evaluate(SHOWN) if x.startswith("gv:")), fold, "folded again")
                # the covers in view load (the repository's own copies: no other site is reached)
                page.locator("#books li.shop-bk").first.scroll_into_view_if_needed()
                page.wait_for_function("""() => { const imgs = [...document.querySelectorAll('#books li.shop-bk img')].slice(0, 4);
                  return imgs.length > 0 && imgs.every((i) => i.complete && i.naturalWidth > 0); }""", timeout=10_000)
                bar = page.locator("#books .shop-books-bar")
                lv_chip = bar.locator("button", has_text="La Viña")
                lv_chip.click()
                self.assertEqual(lv_chip.get_attribute("aria-pressed"), "true")
                shown = page.evaluate(SHOWN)
                self.assertTrue(all(s.startswith("lv:") for s in shown), shown[:5])
                self.assertEqual(len(shown), fold if n["lv"] > FOLD else n["lv"])
                self.assertFalse(page.locator("#books .shop-books-pub[data-pub=gv]").is_visible())
                said = page.locator("#books [aria-live=polite]").text_content()
                self.assertIn(str(fold if n["lv"] > FOLD else n["lv"]), said)
                lv_sets = any(b["kind"] == "set" and b["pub"] == "lv" for b in books)
                if sets and not lv_sets:
                    # La Viña's book sets: none — the page says so, and its button brings every kind back
                    bar.locator("button", has_text="Book sets" if lang == "en" else "Juegos de libros").click()
                    empty = page.locator("#books .shop-books-none")
                    # (x-show shows the line in the next frame — a person sees it then)
                    empty.wait_for(state="visible", timeout=5_000)
                    self.assertIn("La Viña", empty.text_content())
                    self.assertEqual(page.evaluate(SHOWN), [])
                    self.assertEqual(page.locator("#books [aria-live=polite]").text_content().strip(),
                                     empty.locator("span").text_content().strip())
                    empty.locator("button").click()
                    empty.wait_for(state="hidden", timeout=5_000)          # (hidden in the next frame, as it showed)
                    self.assertEqual(bar.locator("button").nth(3).get_attribute("aria-pressed"), "true", "every kind again")
                # the keyboard: back to both stores, then the book sets
                both = bar.locator("button").first
                both.focus()
                page.keyboard.press("Enter")
                self.assertEqual(both.get_attribute("aria-pressed"), "true")
                self.assertEqual(lv_chip.get_attribute("aria-pressed"), "false")
                kind = bar.locator("button", has_text="Book sets" if lang == "en" else "Juegos de libros")
                if sets:
                    kind.focus()
                    page.keyboard.press("Space")
                    shown = page.evaluate(SHOWN)
                    self.assertEqual(len(shown), sets, "a kind shows whole: no fold")
                    self.assertTrue(all(s.endswith(":set") for s in shown))
                    if not any(b["kind"] == "set" and b["pub"] == "lv" for b in books):
                        self.assertFalse(page.locator("#books .shop-books-pub[data-pub=lv]").is_visible(),
                                         "a store without book sets hides its group")
                    self.assertIn(str(sets), page.locator("#books [aria-live=polite]").text_content())
                page.close()
            finally:
                ctx.close()
        self.assertEqual(errors, [])


class BooksAnchor(unittest.TestCase):
    def test_an_address_that_names_a_card_past_the_fold_shows_it(self):
        gv = [b for b in built_books() if b["pub"] == "gv"]
        if len(gv) <= FOLD:
            self.skipTest("no Grapevine book past the fold in the build's shop.json")
        anchor = "book-" + gv[-1]["id"].removeprefix("book:").replace(":", "-").lower()
        errors: list[str] = []
        ctx = new_context(1280, 900)
        try:
            page = open_page(ctx, f"es/shop/#{anchor}", errors)       # (La Viña's group above it: nothing may fold)
            page.wait_for_timeout(400)
            card = page.locator(f"#{anchor}")
            self.assertTrue(card.is_visible())
            self.assertIsNone(page.locator("#books .shop-books").get_attribute("data-folding"))
            box, h = card.bounding_box(), page.evaluate("innerHeight")
            self.assertTrue(box and box["y"] < h and box["y"] + box["height"] > 0, f"on the screen: {box}")
            page.close()
        finally:
            ctx.close()
        self.assertEqual(errors, [])


class BooksPhone(unittest.TestCase):
    def test_no_sideways_scroll_at_150_percent_on_a_320px_phone(self):
        if not built_books():
            self.skipTest("the build's shop.json has no books")
        problems: list[str] = []
        for lang in ("en", "es"):
            ctx = new_context(320, 780, lang=lang, prefs={"text": 150})
            try:
                path = ("es/" if lang == "es" else "") + "shop/"
                page = open_page(ctx, path)
                page.locator("#books").scroll_into_view_if_needed()
                page.wait_for_timeout(300)
                r = page.evaluate(SIDEWAYS)
                if r["moved"] > 0 or r["scrollWidth"] > r["width"]:
                    problems.append(f"/{path}: scrolls {r['moved']} px sideways (page {r['scrollWidth']} px wide in "
                                    f"{r['width']}): {r['wide']}")
                # each book is a row: its cover beside its words, inside the screen
                wide = page.evaluate("""() => { const w = document.documentElement.clientWidth;
                  return [...document.querySelectorAll('#books li.shop-bk, #books li.shop-bk *')]
                    .filter((e) => { const r = e.getBoundingClientRect();
                      return r.width > 0 && r.right > w + 1 && !e.closest('.sr-only'); })   // (screen readers' words: 1 px)
                    .slice(0, 3).map((e) => e.tagName + '.' + e.className); }""")
                if wide:
                    problems.append(f"/{path}: book cards past the screen: {wide}")
                cols = page.evaluate("() => getComputedStyle(document.querySelector('#books li.shop-bk')).gridTemplateColumns.split(' ').length")
                self.assertEqual(cols, 2, "a small cover beside the words")
                page.close()
            finally:
                ctx.close()
        self.assertEqual(problems, [])
