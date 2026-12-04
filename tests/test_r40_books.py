"""Round 40 — the stores' books on /shop/#books, and their covers' artwork for the Missing Titles game.

  * Listing    — scripts/sync/shop.py parse_books on the two books listings of November 30, 2026 (tests/fixtures/shop/
                 gv_books.html, lv_libros.html: the real pages without their add-to-cart forms): 42 + 17 cards, prices
                 written "$14.99" and "US$14.99", SKUs, the store's order, the pictures' full addresses; the kinds
                 (book · set · other), editions and titles (book_title_parts: clean and short), the owner's settings
                 (book_settings).
  * Sync       — collect_books / collect: one item per card; a listing that is down, empty, without a price or without
                 a SKU, or with more pages than BOOK_LISTING_PAGES, keeps the store's previous books (an error); one card
                 without its SKU keeps the one it had; a book the listing drops keeps its item with missing_since, then
                 is forgotten; book_titles; a pager is followed; the order stays steady (store_order: neighbours that
                 trade places, a new order read once); --books-only keeps the rest of the envelope.
  * Covers     — cover_image (the canvas around the cover cut away — and only a canvas: a bare cover's own white art
                 stays), band_top / art_box on real covers (tests/fixtures/shop/books/: a light line between art and
                 band, subtitles in the band, a tilted title banner, a picture wider than a book, a title at the top),
                 book_art rows (and the cover they were measured on), BookCovers (files, signatures, crops never
                 enlarged, the download budget, prune) and art_signature (the La Viña edition of a Grapevine book is
                 the same art).
  * Site file  — build_data build_books / finish_shop: the contract of shop.json `books`, the order, the grace of a
                 dropped book, the Book of the Month mark, groups, title_tr (the other language's edition, else the
                 translator), price_stale (books and sets only, until the change's notice ends), pictures that are not
                 in src/ never linked; price_changes.remember keeps every listed book's price before a book price
                 change (not a journal's).
  * The page   — eleventy/filters/shop.js shopBooks (in Node: the page language's store first, the Book of the
                 Month's sale price, the notes around the January 1, 2027 book price change, no price when there is
                 none; the Book of the Month's prices go at the change even without the card's own price; a journal's
                 stays) and /shop/#books itself, built from the real template with these books (Eleventy, shop.njk
                 alone): groups in each language's order, the chip to #botm in its publication's colour, the store
                 links and their screen-reader words, the filter, its empty line, the fold.

Every check runs on fixtures and at fixed moments: none reads the day's data (data/site) or depends on the day.

    python -m unittest tests.test_r40_books -v
"""
from __future__ import annotations

import copy
import shutil
import sys
import tempfile
import unittest
from datetime import date, timedelta
from io import BytesIO
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from nodejs import run_js  # noqa: E402
from scripts.sync import build_data as B  # noqa: E402
from scripts.sync import price_changes as PC  # noqa: E402
from scripts.sync import shop as S  # noqa: E402

try:
    from PIL import Image
except Exception:  # noqa: BLE001
    Image = None

FIX = ROOT / "tests" / "fixtures" / "shop"
COVERS = FIX / "books"
GV, LV = "https://www.aagrapevine.org", "https://www.aalavina.org"
GV_BOOKS, LV_BOOKS = f"{GV}/store/books", f"{LV}/tienda/libros"
TODAY = date(2026, 11, 30)


def fx(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


def listing_fetch(url: str) -> str | None:
    return {GV_BOOKS: fx("gv_books.html"), LV_BOOKS: fx("lv_libros.html")}.get(url)


def books_settings(**over) -> dict:
    st = S.settings({})
    for pub, d in over.items():
        st[pub].update(d)
    return st


def by_sku(cards: list[dict]) -> dict[str, dict]:
    return {c["sku"]: c for c in cards}


# =========================================================================== the listings
class Listing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gv, cls.gv_next = S.parse_books(fx("gv_books.html"), GV_BOOKS)
        cls.lv, cls.lv_next = S.parse_books(fx("lv_libros.html"), LV_BOOKS)

    def test_every_card_in_the_stores_order(self):
        self.assertEqual((len(self.gv), len(self.lv)), (42, 17))
        self.assertEqual((self.gv_next, self.lv_next), (None, None), "one page each today")
        self.assertEqual([c["sku"] for c in self.gv[:3]], ["GV50", "GV48", "GV47"])
        self.assertEqual([c["sku"] for c in self.lv[:3]], ["SGV14", "SGV05", "SGV47"])
        self.assertEqual(len({c["sku"] for c in self.gv + self.lv}), 59, "every SKU once")

    def test_prices_with_dollar_and_us_dollar(self):
        g, l = by_sku(self.gv), by_sku(self.lv)
        self.assertEqual((g["GV50"]["price"], g["GV50"]["currency"]), (14.99, "USD"))      # "$14.99"
        self.assertEqual((l["SGV08"]["price"], l["SGV08"]["currency"]), (16.99, "USD"))    # "US$16.99"
        self.assertEqual((g["BB06"]["price"], g["GV41"]["price"], l["AGLV01"]["price"]), (7.99, 28.99, 19.99))
        self.assertTrue(all(c["price"] for c in self.gv + self.lv))

    def test_links_and_pictures(self):
        c = by_sku(self.gv)["GV50"]
        self.assertEqual(c["url"], f"{GV}/store/gratitude")
        self.assertTrue(c["image_src"].startswith(f"{GV}/sites/default/files/styles/product_card/public/product-images/"))
        self.assertIn("?itok=", c["image_src"], "the picture's full address (an image style may need its token)")
        self.assertEqual(by_sku(self.lv)["SGV14"]["url"], f"{LV}/tienda/despertares-espirituales")

    def test_only_links_to_the_stores_own_pages(self):
        """Review of round 40 (SEC-1): a card's link is the Buy button on /shop/#books, so a javascript: link or a
        link to another site in the scraped listing leaves that card out; the store's own pages (www. or not, a
        relative link) stay."""
        page = fx("gv_books.html")
        for old, new in (("https://www.aagrapevine.org/store/gratitude", "javascript:alert(document.domain)//"),
                         ("https://www.aagrapevine.org/store/the-next-frontier", "https://evil.test/phish"),
                         ("https://www.aagrapevine.org/store/our-twelve-steps", "http://www.aagrapevine.org/store/our-twelve-steps"),
                         ):
            self.assertGreaterEqual(page.count(f'href="{old}"'), 1, old)
            page = page.replace(f'href="{old}"', f'href="{new}"')
        cards, _ = S.parse_books(page, GV_BOOKS)
        skus = [c["sku"] for c in cards]
        self.assertEqual(len(cards), 39)
        for sku in ("GV50", "GV48", "GV47"):
            self.assertNotIn(sku, skus)
        self.assertTrue(all(c["url"].startswith(f"{GV}/store/") for c in cards))
        self.assertTrue(S._same_store("https://aagrapevine.org/store/x", GV_BOOKS), "with or without www.")
        self.assertTrue(S._same_store(S._abs(GV_BOOKS, "/store/x"), GV_BOOKS), "a relative link")
        self.assertFalse(S._same_store("https://www.aagrapevine.org.evil.test/store/x", GV_BOOKS))
        self.assertFalse(S._same_store(None, GV_BOOKS))

    def test_kinds(self):
        kinds = {c["sku"]: S.book_type(c["title"], c["product_type"]) for c in self.gv + self.lv}
        self.assertEqual(sorted(k for k, v in kinds.items() if v == "set"), ["BNFB0B", "BNHB9B", "BNLS76"])
        self.assertEqual(sorted(k for k, v in kinds.items() if v == "other"), ["AGLV01", "GV49", "GV49-LV"])
        self.assertEqual(sum(1 for v in kinds.values() if v == "book"), 53)
        self.assertEqual(S.book_type("Agenda de grupo La Viña", "book"), "other")
        self.assertEqual(S.book_type("Libro de Cita Diaria con el Grapevine", "book"), "book", "diaria is not diario")

    def test_editions_and_titles(self):
        parts = {c["sku"]: S.book_title_parts(c["title"], "en") for c in self.gv}
        parts.update({c["sku"]: S.book_title_parts(c["title"], "es") for c in self.lv})
        cases = {   # sku: (clean, short, edition)
            "GV48": ("The Next Frontier: Emotional Sobriety I & II", "The Next Frontier", ""),
            "ENGLOH_IC25": ("The Language of the Heart", "The Language of the Heart", "convention"),
            "GV18": ("Language of the Heart", "Language of the Heart", "large-print"),
            "GV06": ("The Language of the Heart", "The Language of the Heart", "hardcover"),
            "GV17": ("Emotional Sobriety: The Next Frontier", "Emotional Sobriety", "softcover"),
            "GV49": ("AA Grapevine International Convention Journal", "AA Grapevine International Convention Journal", "trilingual"),
            "GV42": ("The Grapevine Daily Quote Book", "The Grapevine Daily Quote Book", ""),     # "(New Cover)" left out
            "GV43": ("Free on the Inside", "Free on the Inside", ""),                             # "Free On The Inside"
            "GV31": ("No Matter What: Dealing with Adversity in Sobriety", "No Matter What", ""),
            "GV41": ("The Best of the Grapevine: Volumes 1, 2, 3", "The Best of the Grapevine", ""),
            "GV22": ("A Rabbit Walks into a Bar", "A Rabbit Walks into a Bar", "softcover"),
            "SGV03": ("Un Día a la Vez", "Un Día a la Vez", ""),                                 # "Un Día A La Vez"
            "SGV05": ("Lo Mejor de La Viña II", "Lo Mejor de La Viña II", ""),                    # La Viña keeps its capital
            "SGV44": ("Oración y Meditación", "Oración y Meditación", ""),
            "GV49-LV": ("Diario Conmemorativo de la Convención Internacional de AA",
                        "Diario Conmemorativo de la Convención Internacional de AA", ""),        # no edition: its name
        }
        for sku, want in cases.items():
            with self.subTest(sku=sku):
                self.assertEqual(parts[sku], want)

    def test_little_words_and_colons(self):
        self.assertEqual(S.tidy_caps("Step By Step: A Guide To The Steps", "en"), "Step by Step: A Guide to the Steps")
        self.assertEqual(S.tidy_caps("Libro de Cita Diaria con el Grapevine", "es"), "Libro de Cita Diaria con el Grapevine")
        self.assertEqual(S.tidy_caps("AA In The Military", "en"), "AA in the Military")
        self.assertEqual(S.book_title_parts("El Grupo Base (Tapa dura)", "es"), ("El Grupo Base", "El Grupo Base", "hardcover"))
        self.assertEqual(S.book_title_parts("Fun in Sobriety (Letra Grande)", "en")[2], "large-print")

    def test_the_owners_settings(self):
        st = S.settings({"sources": {"grapevine": {
            "book_titles": {"gv48": "Emotional Sobriety I & II", "GV49": 5},
            "book_art": {"GV27": {"top": 0, "bottom": 350}, "gv41": "skip", "GV13": {"top": 300, "bottom": 200},
                         "GV1": {"bottom": "x"}, "GV42": {"top": 262, "bottom": 587, "cover": "46E99A193A57C2E1.webp"},
                         "GV44": {"top": 1, "bottom": 300, "cover": "the-new-one"}}}, "lavina": {"books": False}}})
        gv, lv = st["gv"], st["lv"]
        self.assertEqual(gv["books"], GV_BOOKS)
        self.assertIsNone(lv["books"], "books: false — no books for that store")
        self.assertEqual(gv["book_titles"], {"GV48": "Emotional Sobriety I & II"}, "a title that is not text is left out")
        self.assertEqual(gv["book_art"], {"GV27": (0, 350, ""), "GV41": "skip", "GV42": (262, 587, "46e99a193a57c2e1")},
                         "rows the wrong way round, or for a cover that is no saved picture's name, are left out")
        self.assertEqual((lv["book_titles"], lv["book_art"]), ({}, {}))


# =========================================================================== the sync
class Sync(unittest.TestCase):
    def collect(self, fetch=listing_fetch, prev_items=(), today=TODAY, st=None):
        st = st or books_settings()
        return S.collect_all_books(st, fetch, S.NoBookCovers(), list(prev_items), today)

    def test_one_item_per_card(self):
        items, errors, stats = self.collect()
        self.assertEqual(errors, [])
        self.assertEqual(stats["books"], 59)
        it = items[0]
        self.assertEqual((it["id"], it["kind"], it["lang"], it["source"]), ("book:gv:GV50", "book", "en", "grapevine"))
        ex = it["extra"]
        self.assertEqual((ex["pub"], ex["type"], ex["short"], ex["price"], ex["sku"], ex["position"], ex["read"]),
                         ("gv", "book", "Gratitude", 14.99, "GV50", 0, "2026-11-30"))
        self.assertEqual(ex["art_note"], "no cover picture yet")
        lv = [i for i in items if i["id"].startswith("book:lv:")]
        self.assertEqual([i["extra"]["position"] for i in lv], list(range(17)))
        self.assertEqual(lv[0]["lang"], "es")
        self.assertIn("book:lv:GV49-LV", {i["id"] for i in lv})
        self.assertEqual(len(stats["books_without_art"]), 53, "no covers here: every book listed")

    def test_a_store_that_fails_keeps_its_books(self):
        prev, _, _ = self.collect()
        for why, fetch in (("down", lambda u: None if u == LV_BOOKS else listing_fetch(u)),
                           ("empty", lambda u: "<html><body><main><div id='block-neatosub-content'>Nada</div></main></body></html>"
                            if u == LV_BOOKS else listing_fetch(u)),
                           ("no prices", lambda u: listing_fetch(u).replace("field--name-price", "field--name-x")
                            if u == LV_BOOKS else listing_fetch(u))):
            with self.subTest(why=why):
                items, errors, _ = self.collect(fetch, prev, TODAY + timedelta(days=1))
                self.assertEqual(len(errors), 1)
                self.assertTrue(errors[0].startswith("lv books: "), errors)
                lv = [i for i in items if i["id"].startswith("book:lv:")]
                self.assertEqual(lv, [i for i in prev if i["id"].startswith("book:lv:")], "kept as they were, never marked")
                self.assertTrue(all(i["extra"]["read"] == "2026-12-01" for i in items if i["id"].startswith("book:gv:")))

    def test_a_dropped_book_is_kept_a_while_then_forgotten(self):
        prev, _, _ = self.collect()
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(listing_fetch(GV_BOOKS), "lxml")
        next(r for r in soup.select(".views-row") if "GV50" in r.get_text()).decompose()     # Gratitude is gone
        without = str(soup)

        def fetch(u):
            return without if u == GV_BOOKS else listing_fetch(u)
        items, errors, stats = self.collect(fetch, prev, TODAY + timedelta(days=3))
        self.assertEqual(errors, [])
        kept = next(i for i in items if i["id"] == "book:gv:GV50")
        self.assertEqual(kept["extra"]["missing_since"], "2026-12-03")
        self.assertEqual(kept["extra"]["read"], "2026-11-30", "as last read")
        self.assertEqual(stats["books_missing"], ["book:gv:GV50"])
        self.assertEqual(stats["books"], 58)
        later, _, _ = self.collect(fetch, items, TODAY + timedelta(days=40))
        self.assertEqual(next(i for i in later if i["id"] == "book:gv:GV50")["extra"]["missing_since"], "2026-12-03")
        forgotten, _, _ = self.collect(fetch, later, date(2026, 12, 3) + timedelta(days=S.BOOK_FORGET_DAYS + 1))
        self.assertNotIn("book:gv:GV50", {i["id"] for i in forgotten})
        back, _, _ = self.collect(listing_fetch, later, TODAY + timedelta(days=50))
        self.assertNotIn("missing_since", next(i for i in back if i["id"] == "book:gv:GV50")["extra"], "found again")

    def test_book_titles_and_a_store_without_books(self):
        st = books_settings(gv={"book_titles": {"GV48": "Emotional Sobriety I & II"}}, lv={"books": None})
        items, errors, _ = self.collect(st=st)
        self.assertEqual(errors, [])
        self.assertEqual(next(i for i in items if i["id"] == "book:gv:GV48")["extra"]["short"], "Emotional Sobriety I & II")
        self.assertFalse([i for i in items if i["id"].startswith("book:lv:")])

    def test_a_pager_is_followed(self):
        page1 = listing_fetch(LV_BOOKS).replace('<div class="view-content">', '<nav class="pager"><ul><li class="pager__item '
                                                'pager__item--next"><a href="?page=1" rel="next">Next</a></li></ul></nav>'
                                                '<div class="view-content">', 1)
        page2 = listing_fetch(LV_BOOKS).replace("SGV", "XGV")
        pages = {LV_BOOKS: page1, f"{LV_BOOKS}?page=1": page2, GV_BOOKS: listing_fetch(GV_BOOKS)}
        items, errors, _ = self.collect(pages.get)
        self.assertEqual(errors, [])
        lv = [i for i in items if i["id"].startswith("book:lv:")]
        # page 2's 14 new SKUs after page 1's 17; the three it shows again (AGLV01, GV49-LV, SBB06) count once
        self.assertEqual(len(lv), 31)
        self.assertEqual(lv[17]["extra"]["sku"], "XGV14", "page 2 after page 1")
        self.assertEqual(lv[-1]["extra"]["position"], 30)

    def test_a_listing_without_skus_is_an_error(self):
        """Review of round 40 (B1): cards that lost their SKU field made 42 new title ids next to the 42 kept ones —
        every book twice on /shop/ for two weeks, no Book of the Month chip, no price memory — with no error."""
        prev, _, _ = self.collect()
        nosku = fx("gv_books.html").replace("field--name-sku", "field--name-x")
        items, errors, stats = self.collect(lambda u: nosku if u == GV_BOOKS else listing_fetch(u), prev, TODAY + timedelta(days=1))
        self.assertEqual(len(errors), 1)
        self.assertIn("no book with a SKU", errors[0])
        gv = [i for i in items if i["id"].startswith("book:gv:")]
        self.assertEqual(gv, [i for i in prev if i["id"].startswith("book:gv:")], "kept as they were")
        self.assertNotIn("books_missing", stats)
        # one card without its SKU: the previous item with its product address gives it — one book, never two
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(fx("gv_books.html"), "lxml")
        row = next(r for r in soup.select(".views-row") if "GV50" in r.get_text())
        row.select_one(".field--name-sku").decompose()
        one = str(soup)
        items, errors, stats = self.collect(lambda u: one if u == GV_BOOKS else listing_fetch(u), prev, TODAY + timedelta(days=1))
        self.assertEqual(errors, [])
        gv = [i for i in items if i["id"].startswith("book:gv:")]
        self.assertEqual(len(gv), 42)
        self.assertEqual((gv[0]["id"], gv[0]["extra"]["sku"]), ("book:gv:GV50", "GV50"))
        self.assertNotIn("books_missing", stats)

    def test_a_pager_past_the_limit_is_an_error(self):
        """Review of round 40 (B2): the pager stopped after 3 pages without a word — a longer listing's last books
        looked dropped (missing, then gone). Now up to BOOK_LISTING_PAGES pages are read, and more is an error."""
        from bs4 import BeautifulSoup
        prev, _, _ = self.collect()

        def split(per: int, pages: int | None = None) -> dict:
            """The 42 cards, `per` a page, each page's pager linking the next (`pages`: that many, the cards again)."""
            out = {LV_BOOKS: listing_fetch(LV_BOOKS)}
            real = -(-len(BeautifulSoup(fx("gv_books.html"), "lxml").select(".views-row")) // per)
            n = pages or real
            for k in range(n):
                soup = BeautifulSoup(fx("gv_books.html"), "lxml")
                for j, r in enumerate(soup.select(".views-row")):
                    if j // per != k % real:
                        r.decompose()
                if k < n - 1:
                    soup.select_one(".view-content").insert_after(BeautifulSoup(
                        f'<nav class="pager"><ul><li class="pager__item pager__item--next"><a href="?page={k + 1}">Next</a>'
                        f'</li></ul></nav>', "lxml").nav)
                out[GV_BOOKS + ("" if k == 0 else f"?page={k}")] = str(soup)
            return out
        five = split(9)                                         # 42 books, 9 a page: 5 pages
        self.assertEqual(len(five), 6)
        items, errors, stats = self.collect(five.get, prev)
        self.assertEqual(errors, [])
        self.assertEqual(sum(1 for i in items if i["id"].startswith("book:gv:")), 42)
        self.assertNotIn("books_missing", stats)
        endless = split(9, S.BOOK_LISTING_PAGES + 1)
        items, errors, stats = self.collect(endless.get, prev)
        self.assertEqual(len(errors), 1)
        self.assertIn(f"more than {S.BOOK_LISTING_PAGES} pages", errors[0])
        self.assertEqual([i for i in items if i["id"].startswith("book:gv:")], [i for i in prev if i["id"].startswith("book:gv:")])

    def test_the_order_stays_steady(self):
        """Review of round 40 (B3): the store's order is not stable (GV45 and GV49 traded places between reads of
        one day) — each flip was a new /shop/ page (lastmod, IndexNow). Neighbours trading places never move the
        site's order; another order is taken once two reads in a row agree; a new book goes after the one before it."""
        prev, _, _ = self.collect()
        pos = lambda items: [i["id"].split(":")[-1] for i in items if i["id"].startswith("book:gv:")]      # noqa: E731
        before = pos(prev)
        self.assertEqual(before[4:8], ["GV46", "GV45", "GV49", "GV38"])
        self.assertEqual([i["extra"]["store_position"] for i in prev if i["id"].startswith("book:gv:")], list(range(42)))
        html = fx("gv_books.html")

        def reorder(order: list[str]) -> str:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, "lxml")
            rows = {next(s for s in order if f">{s}<" in str(r)): r for r in soup.select(".views-row")}
            box = soup.select_one(".view-content")
            for r in rows.values():
                r.extract()
            for sku in order:
                box.append(rows[sku])
            return str(soup)

        def read(order, prev_items, day=1):
            page = reorder(order)
            items, errors, _ = self.collect(lambda u: page if u == GV_BOOKS else listing_fetch(u), prev_items,
                                            TODAY + timedelta(days=day))
            self.assertEqual(errors, [])
            return items
        flip = before[:5] + ["GV49", "GV45"] + before[7:]
        one = read(flip, prev)
        self.assertEqual(pos(one), before, "a tie the store breaks either way: the site keeps its order")
        self.assertEqual([i["extra"]["position"] for i in one if i["id"].startswith("book:gv:")], list(range(42)))
        self.assertEqual(next(i for i in one if i["id"] == "book:gv:GV49")["extra"]["store_position"], 5)
        two = read(flip, one, 2)
        self.assertEqual(pos(two), before, "…even when two reads agree")
        moved = before[1:] + before[:1]                           # Gratitude to the end
        three = read(moved, prev)
        self.assertEqual(pos(three), before, "a new order read once: not yet")
        four = read(moved, three, 2)
        self.assertEqual(pos(four), moved, "two reads in a row: the store's order")
        # a new book: after the one before it in the store, at once
        page = reorder(before).replace(">GV50<", ">GV51<", 1)
        items, errors, _ = self.collect(lambda u: page if u == GV_BOOKS else listing_fetch(u), prev, TODAY + timedelta(days=1))
        listed = [i for i in items if i["id"].startswith("book:gv:") and not i["extra"].get("missing_since")]
        self.assertEqual([i["id"].split(":")[-1] for i in listed][:2], ["GV51", "GV48"])
        self.assertEqual(S.store_order(["a", "b", "c"], []), ["a", "b", "c"], "the first read: the store's order")

    def test_collect_reads_the_books_daily_and_books_only_keeps_the_rest(self):
        other = {"id": "botm:gv", "kind": "botm", "title": "T", "url": f"{GV}/x", "extra": {"pub": "gv", "price": 14.99}}
        prev = {"items": [other], "types_checked": "2026-11-30T00:00:00Z", "specialty_checked": "2026-11-30T00:00:00Z",
                "bulk_discounts": {"tiers": [{"min": 5, "max": 9, "off": 0.5}]}, "ok": True,
                "stats": {"botm": 1, "plans": 52, "books": 3}}
        res = S.collect(listing_fetch, lambda u: None, prev, TODAY, cfg={})
        self.assertEqual(sum(1 for i in res["items"] if i["kind"] == "book"), 59)
        self.assertEqual(res["stats"]["books"], 59)
        only = S.books_only(prev, listing_fetch, S.NoBookCovers(), TODAY, cfg={})
        self.assertEqual(only["errors"], [])
        self.assertEqual(only["items"][0], other, "every other item as it was")
        self.assertEqual(len(only["items"]), 60)
        self.assertEqual(only["bulk_discounts"], prev["bulk_discounts"])
        self.assertEqual((only["stats"]["botm"], only["stats"]["plans"], only["stats"]["books"]), (1, 52, 59))

    def test_the_price_memory_keeps_every_book(self):
        changes, problems = PC.specs({"price_changes": [{"key": "2027-01", "effective": "2027-01-01",
                                                         "announced": "2026-10-01", "books_more": 2.0}]})
        self.assertEqual(problems, [])
        items, _, _ = self.collect()
        mem = PC.remember(items, {}, changes, TODAY)
        self.assertEqual(mem["2027-01-01"]["book:gv:GV50:GV50"], [14.99])
        self.assertEqual(mem["2027-01-01"]["book:lv:SGV08:SGV08"], [16.99])
        self.assertEqual(mem["2027-01-01"]["book:gv:BNHB9B:BNHB9B"], [19.25], "a book set is books")
        self.assertNotIn("book:gv:GV49:GV49", mem["2027-01-01"], "a journal is no book (books_more does not name it)")
        self.assertEqual(len(mem["2027-01-01"]), 56, "59 products less the 3 journals and agendas")


# =========================================================================== covers and their art
@unittest.skipIf(Image is None, "Pillow is not installed")
class Covers(unittest.TestCase):
    def cover(self, name: str):
        return Image.open(COVERS / f"{name}.webp").convert("RGB")

    def test_the_canvas_around_the_cover_is_cut_away(self):
        icon = Image.new("RGBA", (600, 600), (0, 0, 0, 0))
        icon.paste(Image.new("RGBA", (392, 600), (180, 60, 60, 255)), (104, 0))
        out = S.cover_image(icon)
        self.assertEqual((out.mode, out.size), ("RGB", (392, 600)))
        white = Image.new("RGB", (600, 600), (255, 255, 255))
        white.paste(Image.new("RGB", (300, 460), (20, 90, 140)), (150, 70))
        self.assertEqual(S.cover_image(white).size, (300, 460), "the stores' white 600 × 600 canvas")
        # Review of round 40: a bare cover's own white is no canvas — In Our Own Words (376 × 576, a pale sky at the
        # top) lost 88 rows, A Rabbit Walks into a Bar (504 × 399) its white border
        sky = Image.new("RGB", (376, 576), (160, 40, 50))
        sky.paste(Image.new("RGB", (376, 90), (252, 252, 253)), (0, 0))
        self.assertEqual(S.cover_image(sky).size, (376, 576), "a bare cover (not square) keeps its pale top")
        rabbit = Image.new("RGB", (504, 399), (255, 255, 255))
        rabbit.paste(Image.new("RGB", (300, 200), (0, 0, 0)), (100, 120))
        self.assertEqual(S.cover_image(rabbit).size, (400, 317), "its white border stays (then 400 wide)")
        # a cover on a transparent canvas with white art at its edges: the alpha box, not less
        sponsor = Image.new("RGBA", (600, 600), (0, 0, 0, 0))
        art = Image.new("RGBA", (600, 442), (255, 255, 255, 255))
        art.paste(Image.new("RGBA", (400, 300), (30, 140, 60, 255)), (100, 70))
        sponsor.paste(art, (0, 79))
        self.assertEqual(S.cover_image(sponsor).size, (400, 295), "Take Me to Your Sponsor: 600 × 442, then 400 wide")
        big = Image.new("RGB", (800, 1200), (40, 40, 40))
        self.assertEqual(S.cover_image(big).size, (400, 600), "at most COVER_WIDTH wide")
        plain = Image.new("RGB", (400, 600), (255, 255, 255))
        self.assertEqual(S.cover_image(plain).size, (400, 600), "a white picture stays as it is")

    def test_art_above_the_band(self):
        for name, line in (("gratitude", 397), ("fun-in-sobriety", 397), ("one-big-tent", 401), ("bajo-el-mismo-techo", 386)):
            with self.subTest(name=name):
                im = self.cover(name)
                top, why = S.band_top(im)
                self.assertEqual(why, "")
                self.assertLessEqual(abs(top - line), 3)
                box, note = S.art_box(im)
                self.assertEqual(note, "")
                x0, y0, x1, y1 = box
                self.assertEqual(x1 - x0, y1 - y0, "a square")
                self.assertLessEqual(y1, top - 3, "never a row of the band")
                self.assertGreater(x1 - x0, 360)

    def test_no_art_when_the_band_is_not_clear(self):
        cases = {"young-and-sober": "top edge is not straight",            # its title on a tilted banner over the art
                 "a-rabbit-walks-into-a-bar": "not a cover's shape",       # a drawing wider than a book
                 "thank-you-for-sharing": "too short"}                     # its title at the top, in a box
        for name, why in cases.items():
            with self.subTest(name=name):
                box, note = S.art_box(self.cover(name))
                self.assertIsNone(box)
                self.assertIn(why, note)

    def test_the_owners_rows(self):
        box, note = S.art_box(self.cover("young-and-sober"), (0, 350))
        self.assertEqual((box, note), ((22, 0, 372, 350), "book_art"))
        box, note = S.art_box(self.cover("thank-you-for-sharing"), (215, 470))
        self.assertEqual(box, (72, 215, 327, 470))
        self.assertEqual(S.art_box(self.cover("gratitude"), (100, 130)), (None, "the rows book_art gives hold too little of the cover"))

    def test_book_covers_files_signatures_and_prune(self):
        tmp = Path(tempfile.mkdtemp(prefix="gv-books-"))
        try:
            for n in ("one-big-tent", "bajo-el-mismo-techo", "gratitude", "young-and-sober"):
                shutil.copy(COVERS / f"{n}.webp", tmp / f"{n}.webp")
            bc = S.BookCovers(None, enabled=False, folder=tmp)
            site = S.SITE_BOOKS + "/"
            a = bc.art(site + "one-big-tent.webp")
            self.assertEqual(a["art"], f"{site}one-big-tent.art{S.ART_VERSION}.webp")
            with Image.open(tmp / a["art"].rsplit("/", 1)[1]) as crop:
                self.assertEqual(crop.size, (S.ART_SIZE, S.ART_SIZE))
            self.assertEqual(len(a["art_sig"]), 2 * 3 * S.ART_SIG ** 2)
            again = bc.art(site + "one-big-tent.webp")
            self.assertEqual(again, a, "made once, read again")
            twin = bc.art(site + "bajo-el-mismo-techo.webp")
            other = bc.art(site + "gratitude.webp")

            def diff(x, y):
                bx, by = bytes.fromhex(x["art_sig"]), bytes.fromhex(y["art_sig"])
                return sum(abs(p - q) for p, q in zip(bx, by)) / len(bx)
            self.assertLessEqual(diff(a, twin), B.SHOP_ART_SAME_DIFF, "La Viña's edition: the same art")
            self.assertGreater(diff(a, other), 2 * B.SHOP_ART_SAME_DIFF)
            self.assertEqual(bc.art(site + "young-and-sober.webp")["art"], None)
            rows = bc.art(site + "young-and-sober.webp", (0, 350))
            self.assertEqual((rows["art"], rows["art_note"]), (f"{site}young-and-sober.art{S.ART_VERSION}-0-350.webp", "book_art"))
            with Image.open(tmp / rows["art"].rsplit("/", 1)[1]) as crop:
                self.assertEqual(crop.size, (350, 350), "never enlarged to ART_SIZE (review of round 40)")
            self.assertEqual(bc.art(site + "young-and-sober.webp", (0, 350, "young-and-sober"))["art"], rows["art"],
                             "rows measured on this very cover")
            with self.assertLogs("shop", "WARNING") as logs:
                other_cover = bc.art(site + "young-and-sober.webp", (0, 350, "0123456789abcdef"))
            self.assertEqual((other_cover["art"], other_cover["art_sig"]), (None, None))
            self.assertIn("another cover picture", other_cover["art_note"])
            self.assertIn("measure the rows on the new picture", logs.output[0])
            self.assertEqual(bc.art(site + "gratitude.webp", "skip"), {"art": None, "art_sig": None, "art_note": "skip (book_art)"})
            self.assertEqual(bc.art(None)["art_note"], "no cover picture yet")
            self.assertEqual(bc.cover("https://x/y.png"), None, "disabled: nothing downloaded")
            items = [{"id": "book:gv:A", "image": site + "one-big-tent.webp", "extra": {"art": a["art"]}},
                     {"id": "special:gv:X", "image": site + "gratitude.webp", "extra": {}}]
            self.assertEqual(bc.prune(items), 6, "3 covers and 3 crops no book points at (one crop of the rows, made once)")
            self.assertEqual(sorted(f.name for f in tmp.iterdir()), sorted(["one-big-tent.webp", a["art"].rsplit("/", 1)[1]]))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_downloads_within_the_budget(self):
        buf = BytesIO()
        icon = Image.new("RGBA", (600, 600), (0, 0, 0, 0))
        icon.paste(Image.open(COVERS / "gratitude.webp").convert("RGBA"), (104, 0))
        icon.save(buf, "PNG")

        class Resp:
            status_code = 200
            headers = {"Content-Type": "image/png"}

            def iter_content(self, n):
                yield buf.getvalue()

            def close(self):
                pass

        class Http:
            calls = 0

            def get(self, url, stream=False):
                Http.calls += 1
                return Resp()
        tmp = Path(tempfile.mkdtemp(prefix="gv-books-"))
        try:
            bc = S.BookCovers(Http(), budget=1, folder=tmp)
            with mock.patch.object(S, "body_capped", lambda r, cap: b"".join(r.iter_content(65536))):
                first = bc.cover("https://www.aagrapevine.org/sites/a.png?itok=1")
                self.assertTrue(first.startswith(S.SITE_BOOKS + "/") and first.endswith(".webp"))
                with Image.open(tmp / first.rsplit("/", 1)[1]) as saved:
                    self.assertEqual(saved.size, (392, 600), "the canvas cut away")
                self.assertEqual(bc.cover("https://www.aagrapevine.org/sites/a.png?itok=2"), first, "a new token: the same file")
                self.assertIsNone(bc.cover("https://www.aagrapevine.org/sites/b.png"), "the budget is spent")
            self.assertEqual((Http.calls, bc.downloaded, bc.wanted), (1, 1, 1))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


# =========================================================================== shop.json books
def book_item(pub: str, sku: str, title: str, pos: int, **extra) -> dict:
    lang = "es" if pub == "lv" else "en"
    clean, short, edition = S.book_title_parts(title, lang)
    ex = {"pub": pub, "type": S.book_type(title), "edition": edition, "short": short, "title_clean": clean,
          "price": 14.99, "currency": "USD", "sku": sku, "position": pos, "read": "2026-11-30",
          "image_src": f"https://x/{sku}.png", **extra}
    return {"id": f"book:{pub}:{sku}", "kind": "book", "lang": lang, "title": title,
            "url": f"{GV if pub == 'gv' else LV}/store/{sku.lower()}",
            "image": f"/assets/cache/shop/books/{sku.lower()}.webp", "extra": ex}


SIG_A = bytes([100] * 192).hex()
SIG_A2 = bytes([104] * 192).hex()          # 4 of 255 apart: the same art
SIG_B = bytes([20] * 192).hex()


class SiteBooks(unittest.TestCase):
    def build(self, items, botm=(), today=TODAY, changes=(), memory=None):
        ctx = B.Ctx(offline=True)
        ctx.today_local = today
        ctx.raw = {"shop": {"items": items, "updated": "2026-11-30T12:00:00Z"}}
        wanted: list = []
        with mock.patch.object(B, "shop_asset", lambda p: p if isinstance(p, str) and p.startswith("/assets/") else None):
            rows = B.build_books(ctx, items, list(botm), list(changes), memory or {}, wanted)
        return rows, wanted

    def test_contract_order_and_groups(self):
        items = [
            book_item("lv", "SGV39", "Bajo El Mismo Techo", 1, art="/assets/cache/shop/books/sgv39.art1.webp", art_sig=SIG_A2),
            book_item("gv", "GV39", "One Big Tent", 1, art="/assets/cache/shop/books/gv39.art1.webp", art_sig=SIG_A),
            book_item("gv", "BB07", "The Best of Bill (Large Print)", 0, art="/assets/cache/shop/books/bb.art1.webp", art_sig=SIG_B),
            book_item("gv", "BB06", "The Best of Bill", 2),
            book_item("lv", "SGV14", "Despertares espirituales", 0),
            book_item("gv", "BNHB9B", "The Heartbeat of AA Book Set", 3),
        ]
        items[3]["image"] = items[2]["image"]          # the same picture file
        rows, wanted = self.build(items)
        self.assertEqual([r["id"] for r in rows], ["book:gv:BB07", "book:gv:GV39", "book:gv:BB06", "book:gv:BNHB9B",
                                                    "book:lv:SGV14", "book:lv:SGV39"], "Grapevine first, each in its order")
        self.assertEqual([r["position"] for r in rows], list(range(6)))
        for key in ("id", "pub", "lang", "title", "short", "title_tr", "url", "image", "art", "price", "currency", "sku",
                    "kind", "edition", "group", "position", "botm", "read", "price_stale", "machine"):
            self.assertIn(key, rows[0])
        r = {x["sku"]: x for x in rows}
        self.assertEqual((r["BB07"]["title"], r["BB07"]["short"], r["BB07"]["edition"], r["BB07"]["kind"]),
                         ("The Best of Bill (Large Print)", "The Best of Bill", "large-print", "book"))
        self.assertEqual(r["BNHB9B"]["kind"], "set")
        self.assertEqual(r["BB07"]["group"], r["BB06"]["group"], "the same picture")
        self.assertEqual(r["BB07"]["group"], "best-of-bill")
        self.assertEqual(r["GV39"]["group"], r["SGV39"]["group"], "the same art: La Viña's edition")
        self.assertEqual(r["GV39"]["group"], "one-big-tent")
        self.assertNotEqual(r["SGV14"]["group"], r["GV39"]["group"])
        self.assertEqual(len({x["group"] for x in rows}), 4)
        # titles: the other language's edition of the same art is the translation (not asked of the translator)
        asked = {w[0]["id"]: (w[1], w[2], w[3]) for w in wanted}
        self.assertEqual(asked["book:gv:GV39"], ("book_twin", "One Big Tent", "en"))

        class Spell(B.I18n):
            def respell(self, text, src):
                return "Bajo el mismo techo" if text == "Bajo el Mismo Techo" else text   # (overrides.yml's capitals)
        B.finish_shop({"botm": []}, wanted, Spell(None))
        self.assertEqual((r["GV39"]["title_tr"], r["GV39"]["machine"]), ({"en": "One Big Tent", "es": "Bajo el mismo techo"}, []))
        self.assertEqual(r["SGV39"]["title_tr"], {"en": "One Big Tent", "es": "Bajo el mismo techo"})
        self.assertEqual(asked["book:lv:SGV14"], ("book_title", "Despertares espirituales", "es"))
        self.assertEqual(asked["book:gv:BB07"], ("book_title", "The Best of Bill", "en"), "its title without the edition")
        self.assertIsNone(r["BB06"]["art"])

    def test_translations_book_of_the_month_and_grace(self):
        items = [book_item("gv", "GV28", "Into Action: Stories from AA Grapevine (Softcover)", 0),
                 book_item("lv", "SGV14", "Despertares espirituales", 0),
                 book_item("gv", "GV50", "Gratitude", 1, missing_since=(TODAY - timedelta(days=B.SHOP_SEASONAL_GRACE_DAYS)).isoformat()),
                 book_item("gv", "GV45", "Fun in Sobriety", 2, missing_since=(TODAY - timedelta(days=B.SHOP_SEASONAL_GRACE_DAYS + 1)).isoformat())]
        items[0]["image"] = "/somewhere/else.webp"
        botm = [{"pub": "gv", "sku": "GV28"}, {"pub": "lv", "sku": "SGV08"}]
        rows, wanted = self.build(items, botm)
        self.assertEqual([x["sku"] for x in rows], ["GV28", "GV50", "SGV14"], "dropped past the grace: left out")
        self.assertEqual([x["botm"] for x in rows], [True, False, False])
        self.assertIsNone(rows[0]["image"], "a picture that is not the site's own is never linked")

        class Fake:
            def pair(self, text, src):
                return ({"en": "Spiritual Awakenings", "es": text}, True) if src == "es" else ({"en": text, "es": text}, False)
        B.finish_shop({"botm": []}, wanted, Fake())
        lv = rows[2]
        self.assertEqual((lv["title_tr"], lv["machine"]), ({"en": "Spiritual Awakenings", "es": "Despertares espirituales"}, ["en"]))
        self.assertEqual((rows[0]["title_tr"]["en"], rows[0]["machine"]), ("Into Action: Stories from AA Grapevine", []))

    def test_prices_read_before_a_book_price_change(self):
        changes, _ = PC.specs({"price_changes": [{"effective": "2027-01-01", "announced": "2026-10-01", "books_more": 2.0}]})
        it = book_item("gv", "GV50", "Gratitude", 0)
        memory = {"2027-01-01": {"book:gv:GV50:GV50": [14.99]}}
        rows, _ = self.build([it], today=date(2026, 12, 15), changes=changes, memory=memory)
        self.assertEqual((rows[0]["read"], rows[0]["price_stale"]), ("2026-11-30", False), "before the day: the page decides")
        late = copy.deepcopy(it)
        late["extra"]["read"] = "2027-01-02"
        rows, _ = self.build([late], today=date(2027, 1, 2), changes=changes, memory=memory)
        self.assertTrue(rows[0]["price_stale"], "read after the day, still the old price: not shown")
        late["extra"]["price"] = 16.99
        rows, _ = self.build([late], today=date(2027, 1, 2), changes=changes, memory=memory)
        self.assertFalse(rows[0]["price_stale"], "the store's new price")
        # Review of round 40 (B4): a price the store never changes was hidden for good. After the notice (January 31
        # by default: 30 days) the store's price is the price.
        late["extra"].update(price=14.99, read="2027-01-31")
        rows, _ = self.build([late], today=date(2027, 1, 31), changes=changes, memory=memory)
        self.assertTrue(rows[0]["price_stale"], "the notice's last day: still the old price")
        late["extra"]["read"] = "2027-02-01"
        rows, _ = self.build([late], today=date(2027, 2, 1), changes=changes, memory=memory)
        self.assertFalse(rows[0]["price_stale"], "the notice is over: the store's price")
        journal = book_item("gv", "GV49", "AA Grapevine International Convention Journal (Trilingual)", 0, read="2027-01-02")
        self.assertEqual(journal["extra"]["type"], "other")
        rows, _ = self.build([journal], today=date(2027, 1, 2), changes=changes,
                             memory={"2027-01-01": {"book:gv:GV49:GV49": [14.99]}})
        self.assertFalse(rows[0]["price_stale"], "a journal is no book: its price stands")

    def test_the_shop_file_has_its_books(self):
        ctx = B.Ctx(offline=True)
        ctx.raw = {"shop": {"items": [book_item("gv", "GV50", "Gratitude", 0)], "updated": "2026-11-30T12:00:00Z"}}
        doc, wanted = B.build_shop(ctx, B.I18n(None))
        B.finish_shop(doc, wanted, B.I18n(None))
        self.assertEqual([b["id"] for b in doc["books"]], ["book:gv:GV50"])
        self.assertEqual(doc["books"][0]["title_tr"], {"en": "Gratitude", "es": "Gratitude"}, "no model: the title twice")
        self.assertEqual(B.shop_count(doc), 1)
        self.assertEqual(B.empty_shop()["books"], [])
        self.assertIsNone(B.shop_asset("/assets/cache/shop/books/none-such.webp"))
        self.assertIsNone(B.shop_asset("https://www.aagrapevine.org/x.png"))


# =========================================================================== the page
SALE_AT = "2026-11-30T18:00:00Z"            # noon Central, November 30, 2026: the books' prices still stand
JAN2 = "2027-01-02T18:00:00Z"               # after the January 1, 2027 book price change
CHANGE = {"key": "2027-01", "announced": "2026-10-01", "effective": "2027-01-01", "notice_until": "2027-01-31",
          "at": {"announced": "2026-10-01T05:00:00Z", "effective": "2027-01-01T06:00:00Z", "notice_end": "2027-02-01T06:00:00Z"},
          "books_more": 2.0, "yearly": []}


def page_shop(change: bool = True) -> dict:
    def row(pub, sku, title, title_tr, pos, **kw):
        return {"id": f"book:{pub}:{sku}", "pub": pub, "lang": "es" if pub == "lv" else "en", "title": title,
                "short": title, "title_tr": title_tr, "machine": kw.pop("machine", []),
                "url": f"{GV if pub == 'gv' else LV}/store/{sku.lower()}", "image": f"/assets/cache/shop/books/{sku}.webp",
                "art": None, "price": kw.pop("price", 14.99), "currency": "USD", "sku": sku, "kind": kw.pop("kind", "book"),
                "edition": kw.pop("edition", ""), "group": sku.lower(), "position": pos, "botm": kw.pop("botm", False),
                "read": "2026-11-30", "price_stale": False}
    return {
        "updated": "2026-11-30T12:00:00Z",
        "botm": [{"id": "botm:gv", "pub": "gv", "lang": "en", "title": "Into Action", "url": f"{GV}/store/into-action",
                  "page_url": f"{GV}/BOTM", "price": 14.99, "sale_price": 11.99, "discount_pct": 20, "currency": "USD",
                  "sku": "GV28", "starts": "2026-11-15", "ends": "2026-12-14", "read": "2026-11-30", "price_stale": False,
                  "i18n": {}, "machine": []}],
        "bulk_discounts": {"source_url": None, "tiers": [{"min": 5, "max": 9, "off": 0.5}]},
        "subscriptions": [], "types": {}, "specialty": [],
        "books": [row("gv", "GV28", "Into Action: Stories from AA Grapevine", {"en": "Into Action: Stories from AA Grapevine", "es": "En acción"}, 0, botm=True, machine=["es"]),
                  row("gv", "GV18", "Language of the Heart (Large Print)", {"en": "Language of the Heart", "es": "El Lenguaje del Corazón"}, 1, price=17.99, edition="large-print"),
                  row("gv", "BNHB9B", "The Heartbeat of AA Book Set", {"en": "The Heartbeat of AA Book Set", "es": "The Heartbeat of AA Book Set"}, 2, kind="set"),
                  row("lv", "SGV14", "Despertares espirituales", {"en": "Spiritual Awakenings", "es": "Despertares espirituales"}, 3, machine=["en"]),
                  row("lv", "SGV05", "Lo Mejor de La Viña II", {"en": "Lo Mejor de La Viña II", "es": "Lo Mejor de La Viña II"}, 4, price=None)],
        "price_changes": [copy.deepcopy(CHANGE)] if change else [],
    }


def books_view(case, lang: str, now: str, doc: dict | None = None) -> dict:
    return run_js(case, "out(filters.shopBooks(input.shop, input.lang));", data={"shop": doc or page_shop(), "lang": lang}, now=now)


class BooksView(unittest.TestCase):
    def test_english_page(self):
        v = books_view(self, "en", SALE_AT)
        self.assertEqual([p["pub"] for p in v["pubs"]], ["gv", "lv"])
        self.assertEqual((v["count"], v["kinds"], v["counts"]), (5, ["book", "set"], {"gv": {"book": 2, "set": 1}, "lv": {"book": 2, "set": 0}}))
        gv28, gv18, sets = v["pubs"][0]["books"]
        self.assertEqual((gv28["title"], gv28["subtitle"], gv28["hasPrice"], gv28["price"]), ("Into Action: Stories from AA Grapevine", "", True, "$14.99"))
        self.assertEqual(gv28["botm"], {"ends": "2026-12-14", "sale": "$11.99", "regular": "$14.99", "pct": 20})
        self.assertEqual((gv18["title"], gv18["edition"], gv18["price"], gv18["botm"]), ("Language of the Heart", "Large print", "$17.99", None))
        self.assertEqual((sets["kind"], sets["anchor"]), ("set", "book-gv-bnhb9b"))
        sgv14, sgv05 = v["pubs"][1]["books"]
        self.assertEqual((sgv14["title"], sgv14["titleLang"], sgv14["subtitle"], sgv14["subtitleMachine"]),
                         ("Despertares espirituales", "es", "Spiritual Awakenings", True))
        self.assertEqual((sgv05["subtitle"], sgv05["hasPrice"], sgv05["price"]), ("", False, ""), "no price read: none shown")
        # the January 1, 2027 book price change: its line, and each price going at its moment
        self.assertEqual(v["pcBefore"]["text"], "From January 1, 2027, Grapevine and La Viña books cost $2.00 more.")
        self.assertEqual(gv18["swapAt"], "2027-01-01T06:00:00Z")
        self.assertEqual(v["pcAfter"]["win"], {"from": "2027-01-01T06:00:00Z", "until": "", "hidden": True})
        self.assertEqual((v["read"], v["readLabel"]), ("2026-11-30", "Nov 30, 2026"))

    def test_spanish_page(self):
        v = books_view(self, "es", SALE_AT)
        self.assertEqual([p["pub"] for p in v["pubs"]], ["lv", "gv"], "La Viña first")
        gv28 = v["pubs"][1]["books"][0]
        self.assertEqual((gv28["subtitle"], gv28["subtitleMachine"]), ("En acción", True))
        self.assertEqual(v["pubs"][1]["books"][1]["edition"], "Letra grande")
        self.assertEqual(v["readLabel"], "30 de noviembre de 2026")

    def test_after_the_price_change(self):
        v = books_view(self, "en", JAN2)
        books = [b for p in v["pubs"] for b in p["books"]]
        self.assertFalse(any(b["hasPrice"] for b in books), "prices read before January 1 are not shown after it")
        self.assertEqual([b["stale"] for b in books], [True, True, True, True, False], "(the last has no price)")
        self.assertIsNone(v["pcBefore"])
        self.assertEqual(v["pcAfter"], {"text": "Book prices changed on January 1, 2027: the store shows each book's current price.", "win": None})
        self.assertIsNone(books[0]["botm"], "the offer ended December 14")

    def test_the_book_of_the_month_goes_at_the_change_without_its_own_price(self):
        """Review of round 40 (B5): an offer from December 15 to January 14 runs past the change; with no listing
        price of its own the card kept $11.99 / $14.99 after midnight (no swapAt)."""
        doc = page_shop()
        doc["botm"][0].update(starts="2026-12-15", ends="2027-01-14", read="2026-12-31")
        doc["books"][0]["price"] = None
        v = books_view(self, "en", "2026-12-31T20:00:00Z", doc)
        gv28 = v["pubs"][0]["books"][0]
        self.assertEqual((gv28["hasPrice"], gv28["botm"]["sale"], gv28["swapAt"]), (False, "$11.99", "2027-01-01T06:00:00Z"))

    def test_a_journal_keeps_its_price_after_the_change(self):
        doc = page_shop()
        journal = {**copy.deepcopy(doc["books"][2]), "id": "book:gv:GV49", "sku": "GV49", "kind": "other",
                   "title": "AA Grapevine International Convention Journal", "price": 14.99}
        doc["books"].append(journal)
        for when in (SALE_AT, JAN2):
            with self.subTest(when=when):
                v = books_view(self, "en", when, doc)
                j = next(b for p in v["pubs"] for b in p["books"] if b["id"] == "book:gv:GV49")
                self.assertEqual((j["hasPrice"], j["price"], j["stale"], j["swapAt"]), (True, "$14.99", False, ""))

    def test_the_fold_and_names(self):
        v = books_view(self, "es", SALE_AT)
        self.assertEqual((v["fold"], v["mags"]), (8, {"gv": "Grapevine", "lv": "La Viña"}))

    def test_a_book_without_a_web_address_is_left_out(self):
        """Review of round 40 (SEC-1): only an http(s) address becomes the Buy link (webUrl, as the offers' links)."""
        doc = page_shop()
        doc["books"][1]["url"] = "javascript:alert(document.domain)//"
        doc["books"][3]["url"] = "  JaVaScRiPt:alert(1)"
        doc["books"][4]["url"] = "data:text/html,<b>x</b>"
        v = books_view(self, "en", SALE_AT, doc)
        ids = [b["id"] for p in v["pubs"] for b in p["books"]]
        self.assertEqual(ids, ["book:gv:GV28", "book:gv:BNHB9B"])
        self.assertTrue(all(b["url"].startswith("https://") for p in v["pubs"] for b in p["books"]))

    def test_without_a_price_change_or_books(self):
        v = books_view(self, "en", SALE_AT, page_shop(change=False))
        self.assertEqual((v["pcBefore"], v["pcAfter"]), (None, None))
        self.assertEqual(v["pubs"][0]["books"][1]["swapAt"], "")
        empty = books_view(self, "en", SALE_AT, {"books": []})
        self.assertEqual((empty["count"], empty["pubs"], empty["kinds"]), (0, [], []))


# /shop/ alone (ONLY), built from the real template with these books
SHOP_JS = r"""
process.env.ONLY = "shop";
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-shop-books-"));
try {
  const elev = new Eleventy("src", dir, {
    quietMode: true, configPath: "eleventy.config.js",
    config(c) { c.addGlobalData("eleventyComputed", { db: (data) => ({ ...data.db, shop: input.shop }) }); },
  });
  const pages = await elev.toJSON();
  out(Object.fromEntries(pages.filter((p) => p.url === "/shop/" || p.url === "/es/shop/").map((p) => [p.url, p.content])));
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""


class BooksSection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from bs4 import BeautifulSoup
        cls.r = run_js(cls("test_groups_in_each_languages_order"), SHOP_JS, data={"shop": page_shop()}, now=SALE_AT,
                       timeout=600, env={"STRICT_BUILD": "", "ONLY": ""})
        cls.soup = {u: BeautifulSoup(h, "lxml") for u, h in (cls.r or {}).items()}

    def section(self, url):
        sec = self.soup[url].select_one("section#books")
        self.assertIsNotNone(sec, url)
        return sec

    def test_groups_in_each_languages_order(self):
        for url, mags in (("/shop/", ["Grapevine", "La Viña"]), ("/es/shop/", ["La Viña", "Grapevine"])):
            with self.subTest(url=url):
                sec = self.section(url)
                self.assertEqual([g.select_one("h3").get_text(" ", strip=True).split(" · ")[0] for g in sec.select(".shop-books-pub")], mags)
                self.assertEqual(len(sec.select("li.shop-bk")), 5)
        nav = [a.get("href") for a in self.soup["/shop/"].select(".page-nav a")]
        self.assertLess(nav.index("#botm"), nav.index("#books"))
        self.assertLess(nav.index("#books"), nav.index("#magazines"))

    def test_cards_links_and_prices(self):
        sec = self.section("/shop/")
        card = sec.select_one("#book-gv-gv28")
        chip = card.select_one("a.shop-bk-botm")
        self.assertEqual(chip.get("href"), "#botm")
        self.assertIn("badge-gv", chip.get("class"), "a Grapevine book: Grapevine's colour (review of round 40)")
        self.assertEqual(chip.get_text(" ", strip=True), "Book of the Month : on sale this month — see the offer")
        offer = card.select_one("[data-shop-offer]")
        self.assertEqual(offer.get("data-ends"), "2026-12-14")
        self.assertIn("$11.99", offer.select_one("[data-shop-live]").get_text())
        self.assertIn("$14.99", offer.select_one("s").get_text())
        self.assertEqual(offer.select_one("[data-shop-ended]").get_text(strip=True), "$14.99")
        buy = card.select_one("a.shop-bk-btn")
        self.assertEqual((buy.get("href"), buy.get("target"), buy.get("rel")), (f"{GV}/store/gv28", "_blank", ["noopener"]))
        self.assertEqual(" ".join(buy.select_one(".sr-only").get_text().split()),
                         ": Into Action: Stories from AA Grapevine, Grapevine store (opens a new tab)")
        # the title alone carries its language: the store's words are the page's (WCAG 3.1.2)
        es_buy = self.section("/es/shop/").select_one("#book-gv-gv28 a.shop-bk-btn .sr-only")
        self.assertEqual(es_buy.select_one("[lang]").get("lang"), "en")
        self.assertEqual(es_buy.select_one("[lang]").get_text(strip=True), "Into Action: Stories from AA Grapevine")
        self.assertIn("tienda de Grapevine (abre una pestaña nueva)", es_buy.get_text(" ", strip=True))
        lv_buy = self.section("/es/shop/").select_one("#book-lv-sgv14 a.shop-bk-btn .sr-only")
        self.assertIsNone(lv_buy.select_one("[lang]"), "a Spanish title on the Spanish page: no lang")
        img = card.select_one("img")
        # (round 43: the cover's words are for image searches — its tile is aria-hidden: the title is heard once)
        self.assertEqual((img.get("alt"), img.get("loading"), img.get("width"), img.get("height")),
                         ("Cover of Into Action: Stories from AA Grapevine", "lazy", "400", "600"))
        self.assertEqual(img.parent.get("aria-hidden"), "true")
        none = sec.select_one("#book-lv-sgv05")
        self.assertEqual(none.select_one(".shop-bk-price").get_text(strip=True), "Price at the store")
        self.assertNotRegex(none.get_text(" "), r"\$\d", "no price when the store gave none")
        self.assertEqual(sec.select_one("#book-gv-gv18 .badge-muted").get_text(strip=True), "Large print")
        price = sec.select_one("#book-gv-gv18 .shop-bk-price")
        self.assertEqual((price.get_text(strip=True), price.get("data-gv-expire")), ("$17.99", "2027-01-01T06:00:00Z"))
        self.assertEqual(sec.select_one("#book-lv-sgv14 [lang=es]").get_text(strip=True), "Despertares espirituales")
        self.assertEqual(sec.select_one("#book-lv-sgv14 .shop-bk-sub [lang=en]").get_text(strip=True), "Spiritual Awakenings")

    def test_filter_notes_and_bulk_link(self):
        sec = self.section("/es/shop/")
        bar = sec.select_one(".shop-books-bar")
        self.assertTrue(bar.has_attr("data-js-only"))
        self.assertEqual([b.get_text(" ", strip=True) for b in bar.select("button")],
                         ["Las dos 5", "La Viña 2", "Grapevine 3", "Todo", "Libros", "Juegos de libros"])
        self.assertEqual([b.get("aria-pressed") for b in bar.select("button")], ["true", "false", "false", "true", "false", "false"])
        lines = [p.get_text(" ", strip=True) for p in sec.select(".shop-pc-line, .shop-pc-note")]
        self.assertEqual(lines[0], "Desde el 1 de enero de 2027, los libros de La Viña y Grapevine cuestan $2.00 más. Detalles")
        self.assertTrue(sec.select_one(".shop-pc-note").has_attr("hidden"), "the after-note waits for its moment")
        note = sec.find_all("p", recursive=False)[-1]
        self.assertIn("30 de noviembre de 2026", note.get_text())
        self.assertEqual(note.select_one("a").get("href"), "#bulk")
        self.assertEqual([g.get("aria-label") for g in bar.select("[role=group]")], ["Mostrar los libros de", "Tipo de artículo"])
        # a choice with nothing in it: its line (hidden until the script says so) and the way back
        empty = sec.select_one(".shop-books-none")
        self.assertTrue(empty.has_attr("x-cloak") and empty.has_attr("data-js-only"))
        self.assertEqual(empty.select_one("button").get_text(strip=True), "Mostrar todos los tipos")
        self.assertIsNone(sec.select_one(".shop-books-more"), "no store past the fold here: no button")


class BooksFold(unittest.TestCase):
    """/shop/ with ten Grapevine books: the fold's button (review of round 40, B7) — its words, its list, its state."""

    @classmethod
    def setUpClass(cls):
        from bs4 import BeautifulSoup
        doc = page_shop()
        more = []
        for k in range(7):
            b = copy.deepcopy(doc["books"][1])
            b.update(id=f"book:gv:GVX{k}", sku=f"GVX{k}", title=f"Book {k}", title_tr={"en": f"Book {k}", "es": f"Libro {k}"},
                     position=10 + k, edition="")
            more.append(b)
        doc["books"] = doc["books"][:3] + more + doc["books"][3:]
        r = run_js(cls("test_the_button"), SHOP_JS, data={"shop": doc}, now=SALE_AT, timeout=600,
                   env={"STRICT_BUILD": "", "ONLY": ""})
        cls.soup = {u: BeautifulSoup(h, "lxml") for u, h in (r or {}).items()}

    def test_the_button(self):
        for url, label in (("/shop/", "Show all 10 Grapevine titles"), ("/es/shop/", "Ver los 10 títulos de Grapevine")):
            with self.subTest(url=url):
                sec = self.soup[url].select_one("section#books")
                gv = sec.select_one(".shop-books-pub[data-pub=gv]")
                self.assertEqual(len(gv.select("li.shop-bk")), 10, "every card is in the page (no JavaScript: all show)")
                wrap = gv.select_one(".shop-books-more")
                self.assertTrue(wrap.has_attr("data-js-only") and wrap.has_attr("x-cloak"))
                btn = wrap.select_one("button")
                self.assertEqual((btn.get("aria-controls"), btn.get("aria-expanded")), ("books-gv-list", "false"))
                self.assertIsNotNone(gv.select_one("ul#books-gv-list"))
                self.assertEqual(btn.get_text(" ", strip=True), label)
                self.assertEqual(btn.get("data-more"), label)
                self.assertIsNone(sec.select_one(".shop-books-pub[data-pub=lv] .shop-books-more"), "La Viña: 2 books")
                self.assertTrue(sec.select_one(".shop-books").has_attr(":data-folding"))
        css = (ROOT / "src" / "assets" / "css" / "areas" / "shop.css").read_text(encoding="utf-8")
        self.assertIn(f".shop-bk:nth-child(n + {8 + 1})", css, "shop.css folds after BOOKS_FOLD (8) titles")


if __name__ == "__main__":
    unittest.main()
