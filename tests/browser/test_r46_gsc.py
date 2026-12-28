"""Round 46 · the General Service Conference's documents on /documents/ in a real browser (tests/browser/__init__.py says
how to run these; the site server, the browser and the helpers are test_site_in_browser.py's; tests/test_r46_gsc.py has
the offline checks). The owner, December 10, 2026: "I also added a new folder called 77gsc … can you make sure a new
filter is created on documents page properly to view 77th gsc docs".

The page is built for the check (tests/browser/fixture_pages.py: the real templates, the day's data) with three files of
the test's own on the committee's Drive — two of a "77gsc" folder (extra.gsc 77, one of them new) and one of "76 GSC" —,
so every check has its case on any day; the expected numbers come from the page's own list (/library-index.json, built
with it: the day's real 77gsc files share the type). Every wait is for what a person sees (a count, a pressed chip, the
address) — never a fixed pause.

  * Collection — 1440px, English and Spanish: the quick collection "77th GSC" (its whole name added for a screen reader,
                 its shown words in its name: found by them) is one
                 tap — the newest Conference's files (the 76th's not), ?col=gsc, pressed —, again by keyboard (Enter);
                 the Type chip "77th General Service Conference" filters the same files (?cat=gsc-77, its pill); a
                 card's badge reads "77th GSC" to the eye and the whole name to a screen reader (its accessible text).
  * Layout     — the quick collections at 1024, 1280, 1440, 1800 and 1920px: seven of them (the Conference's makes the
                 seventh) four over three from 1280px until 1792px, one row from there (as library.css says), no tile of
                 the seven narrower than 220px from 1280px; six or fewer (a day one of the others is empty) one row from
                 1280px, as before round 46; never sideways.
  * OldWords   — ?cat=folder-77gsc (the folder's own type before round 46) and ?cat=77gsc land on ?cat=gsc-77; ?cat=gsc on
                 every Conference.
  * Phones     — 320px at 150 % text (English light, Spanish dark): ?cat=gsc-77 and ?col=gsc, the filters open: never
                 sideways, the active filter's pill inside the window.
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path
from urllib.parse import unquote

from browser.fixture_pages import build_pages, serving
from browser.test_site_in_browser import S, SIDEWAYS, new_context, setUpModule, tearDownModule, url  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
WORDS = {k: v for f in ("library.json", "committee.json", "common.json") for k, v in
         json.loads((ROOT / "src" / "_i18n" / f).read_text(encoding="utf-8")).items()}


def w(key: str, lang: str) -> str:
    return WORDS[key][lang]


def pre(lang: str) -> str:
    return "es/" if lang == "es" else ""


def nth(n: int, lang: str) -> str:
    return f"{n}.ª" if lang == "es" else f"{n}th"


def label(n: int, lang: str) -> str:
    return w("library.cat.gsc_n", lang).replace("{nth}", nth(n, lang))


def short(n: int, lang: str) -> str:
    return w("library.cat.gsc_short_n", lang).replace("{nth}", nth(n, lang))


def test_file(fid: str, title: str, folder: str, gsc: int, date: str, is_new: bool = False) -> dict:
    view = f"https://drive.google.com/file/d/{fid}/view"
    return {"id": "drive:" + fid, "source": "drive", "kind": "document", "category": "gsc", "status": "ok", "title": title,
            "lang": "en", "date": date, "first_seen": date + "T08:00:00Z", "url": view, "is_new": is_new,
            "extra": {"mime": "application/pdf", "panel": 77, "panel_label": "Panel 77 (2027–2028)", "path": [folder],
                      "view_url": view, "preview_url": f"https://drive.google.com/file/d/{fid}/preview",
                      "download_url": f"https://drive.google.com/uc?export=download&id={fid}", "is_pdf": True, "gsc": gsc},
            "i18n": {"title": {"en": title, "es": title}}}


DRIVE = [
    test_file("r46gsc77a", "Round 46 check - 77th GSC agenda", "77gsc", 77, "2026-12-04", is_new=True),
    test_file("r46gsc77b", "Round 46 check - status grid", "77gsc", 77, "2026-11-01"),
    test_file("r46gsc76", "Round 46 check - final report", "76 GSC", 76, "2026-05-01"),
]
_PAGES: dict = {}


class Fixture(unittest.TestCase):
    """Every class serves the page built with the test's three files (built once for the module)."""

    @classmethod
    def setUpClass(cls):
        if not _PAGES:
            _PAGES.update(build_pages(unittest.TestCase(), "documents.,library-index",
                                      ["/documents/", "/es/documents/", "/library-index.json", "/es/library-index.json"],
                                      drive=DRIVE))
        cls._serving = serving(_PAGES)
        cls._serving.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls._serving.__exit__(None, None, None)

    @staticmethod
    def index(lang: str) -> list[dict]:
        f = _PAGES[S["server"].prefix.rstrip("/") + ("/es" if lang == "es" else "") + "/library-index.json"]
        return json.loads(Path(f).read_text(encoding="utf-8"))["items"]

    @staticmethod
    def count_text(lang: str, n: int, match: bool = True) -> str:
        key = ("library.count_match" if match else "library.count_all") if n != 1 else ("library.count_match_one" if match else "library.count_one")
        return w(key, lang).replace("{n}", f"{n:,}")

    @staticmethod
    def open(ctx, path: str, errors: list):
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(f"{path}: {str(e).splitlines()[0][:200]}"))
        page.goto(url(path), wait_until="load", timeout=60_000)
        return page

    def status(self, page, text: str) -> None:
        page.wait_for_function("(t) => (document.getElementById('lib-status') || {}).textContent === t", arg=text, timeout=20_000)

    @staticmethod
    def shown(page) -> list[str]:
        return page.eval_on_selector_all("#lib-results .lib-card", "(cs) => cs.map((c) => c.id.slice(4).replace('-', ':'))")

    @classmethod
    def conference(cls, lang: str, n: int) -> list[str]:
        return [d["id"] for d in cls.index(lang) if d["c"] == f"gsc-{n}"]


class Collection(Fixture):
    def test_one_tap_the_type_chip_and_the_badge(self):
        errors: list[str] = []
        for lang in ("en", "es"):
            g77, g76 = self.conference(lang, 77), self.conference(lang, 76)
            items = self.index(lang)
            with self.subTest(lang=lang):
                self.assertTrue({"drive:r46gsc77a", "drive:r46gsc77b"} <= set(g77))
                self.assertEqual(g76, ["drive:r46gsc76"])
                self.assertEqual(sorted(d["id"] for d in items if "s" in d.get("co", "")), sorted(g77), "the collection: the newest Conference")
                ctx = new_context(1440, 900, lang=lang)
                try:
                    page = self.open(ctx, pre(lang) + "documents/", errors)
                    self.status(page, self.count_text(lang, len(items), match=False))
                    col = page.locator('.lib-col[data-col="gsc"]')
                    self.assertTrue(col.is_visible())
                    # its label: the short name to everyone, the whole name added for a screen reader — and the words
                    # it shows are in the button's name (WCAG 2.5.3 Label in Name, final review UX-1: a voice-control
                    # user who says "77th GSC" / "77.ª CSG" finds it)
                    self.assertEqual(col.locator(".lib-col-label").evaluate(
                        "(l) => [...l.childNodes].filter((n) => !(n.classList && n.classList.contains('sr-only'))).map((n) => n.textContent).join('').trim()"),
                        short(77, lang))
                    self.assertEqual(col.locator(".lib-col-label .sr-only").text_content().strip(), f"({label(77, lang)})")
                    self.assertEqual(col.locator('.lib-col-text [aria-hidden="true"]').count(), 0)
                    if hasattr(col, "aria_snapshot"):
                        self.assertIn(f"{short(77, lang)} ({label(77, lang)})", col.aria_snapshot())
                    # (among the collections: a card's "Preview" button may name a file whose title says "77th GSC")
                    found = page.locator(".lib-cols").get_by_role("button", name=short(77, lang))
                    self.assertEqual(found.count(), 1, "the button found by the words it shows")
                    self.assertEqual(found.get_attribute("data-col"), "gsc")
                    self.assertEqual(col.locator(".lib-col-n").inner_text().strip(), str(len(g77)))
                    # one tap: the newest Conference's files, the collection pressed, the address
                    col.click()
                    self.status(page, self.count_text(lang, len(g77)))
                    self.assertEqual(sorted(self.shown(page)), sorted(g77))
                    self.assertEqual(col.get_attribute("aria-pressed"), "true")
                    self.assertEqual(page.evaluate("location.search"), "?col=gsc")
                    col.click()
                    self.status(page, self.count_text(lang, len(items), match=False))
                    # the keyboard: the collection is a button (Enter)
                    col.focus()
                    page.keyboard.press("Enter")
                    self.status(page, self.count_text(lang, len(g77)))
                    col.focus()
                    page.keyboard.press("Enter")
                    self.status(page, self.count_text(lang, len(items), match=False))
                    # the Type chip says the whole name, and filters the same files
                    chip = page.locator('.lib-chip[data-f="cat"][data-v="gsc-77"]')
                    self.assertEqual(chip.locator("span").first.inner_text().strip(), label(77, lang))
                    if not chip.is_visible():
                        page.click("#lib-facets-toggle")
                    chip.click()
                    self.status(page, self.count_text(lang, len(g77)))
                    self.assertEqual(page.evaluate("location.search"), "?cat=gsc-77")
                    self.assertEqual(sorted(self.shown(page)), sorted(g77))
                    self.assertIn(label(77, lang), page.inner_text("#lib-active"))
                    # a card's badge: the short name to the eye, the whole name to a screen reader
                    badge = page.locator("#doc-drive-r46gsc77a .lib-badges .badge-muted").first
                    seen = badge.evaluate("""(b) => { const eye = b.querySelector('[aria-hidden="true"]'), sr = b.querySelector('.sr-only');
                      const r = sr.getBoundingClientRect(), s = getComputedStyle(sr);
                      return { eye: eye.textContent, sr: sr.textContent, clipped: s.position === 'absolute' && r.width <= 1 && r.height <= 1,
                               fits: Math.abs(b.getBoundingClientRect().width - eye.getBoundingClientRect().width) < 24 }; }""")
                    self.assertEqual(seen, {"eye": short(77, lang), "sr": label(77, lang), "clipped": True, "fits": True})
                    if hasattr(badge, "aria_snapshot"):     # the accessibility tree: the whole name only
                        tree = badge.aria_snapshot()
                        self.assertIn(label(77, lang), tree)
                        self.assertNotIn(short(77, lang) + " ", tree.replace(label(77, lang), ""))
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(errors, [])


# the quick collections' rows: [[label, left, top, width] …] grouped by their top
ROWS = """() => { const rows = new Map();
  for (const c of document.querySelectorAll('.lib-cols .lib-col')) { const r = c.getBoundingClientRect(); const t = Math.round(r.top);
    if (!rows.has(t)) rows.set(t, []); rows.get(t).push(Math.round(r.width)); }
  return [...rows.values()]; }"""


class Layout(Fixture):
    def test_the_quick_collections_rows(self):
        problems: list[str] = []
        errors: list[str] = []
        for width in (1024, 1280, 1440, 1800, 1920):
            ctx = new_context(width, 900, lang="en")
            try:
                page = self.open(ctx, "documents/", errors)
                self.status(page, self.count_text("en", len(self.index("en")), match=False))
                rows = page.evaluate(ROWS)
                n = sum(len(r) for r in rows)
                sizes = [len(r) for r in rows]
                if width >= 1280:
                    want = ([7] if width >= 1792 else [4, 3]) if n == 7 else [n]
                    if sizes != want:
                        problems.append(f"{width}px, {n} collections: rows {sizes}, not {want}")
                    # the tiles' width: seven's layout only (this round's; six in a row are ~188px at 1280px, as before
                    # round 46 — the test's files make one of the seven, the day's data the others, and on a day one
                    # of those is empty the page has six: review RV-4)
                    narrow = [x for r in rows for x in r if x < 220] if n == 7 else []
                    if narrow:
                        problems.append(f"{width}px: tiles {narrow} px wide")
                else:
                    # three columns; a lone last tile spans the row
                    if any(len(r) > 3 for r in rows):
                        problems.append(f"{width}px: rows {sizes}")
                r = page.evaluate(SIDEWAYS)
                if r["moved"] > 0 or r["scrollWidth"] > r["width"]:
                    problems.append(f"{width}px: sideways {r['wide']}")
                page.close()
            finally:
                ctx.close()
        self.assertEqual(problems, [])
        self.assertEqual(errors, [])


class OldWords(Fixture):
    def test_the_folders_old_type_and_other_words(self):
        errors: list[str] = []
        for lang in ("en", "es"):
            g77 = self.conference(lang, 77)
            both = g77 + self.conference(lang, 76)
            ctx = new_context(1280, 900, lang=lang)
            try:
                for at, want, ids in (("?cat=folder-77gsc", "?cat=gsc-77", g77), ("?cat=77gsc", "?cat=gsc-77", g77),
                                      ("?cat=gsc", "?cat=gsc-77,gsc-76", both)):
                    with self.subTest(lang=lang, at=at):
                        page = self.open(ctx, pre(lang) + "documents/" + at, errors)
                        self.status(page, self.count_text(lang, len(ids)))
                        self.assertEqual(unquote(page.evaluate("location.search")), want)
                        self.assertEqual(sorted(self.shown(page)), sorted(ids))
                        page.close()
            finally:
                ctx.close()
        self.assertEqual(errors, [])


class Phones(Fixture):
    def test_never_sideways_at_320px_and_150_percent(self):
        problems: list[str] = []
        errors: list[str] = []
        for lang, theme in (("en", "light"), ("es", "dark")):
            g77 = self.conference(lang, 77)
            ctx = new_context(320, 700, lang=lang, theme=theme, prefs={"text": 150})
            try:
                for at in ("?cat=gsc-77", "?col=gsc"):
                    page = self.open(ctx, pre(lang) + "documents/" + at, errors)
                    self.assertEqual(page.get_attribute("html", "data-text"), "150")
                    self.status(page, self.count_text(lang, len(g77)))
                    for what, click in (("the list", None), ("the filters open", "#lib-facets-toggle")):
                        if click:
                            page.locator(click).scroll_into_view_if_needed()
                            page.click(click)
                            page.wait_for_function("() => document.getElementById('lib-facets').offsetParent !== null", timeout=5000)
                        r = page.evaluate(SIDEWAYS)
                        if r["moved"] > 0 or r["scrollWidth"] > r["width"]:
                            problems.append(f"{lang} {theme} {at}, {what}: {r['moved']} px sideways ({r['scrollWidth']} in {r['width']}): {r['wide']}")
                    pill = page.evaluate("() => { const p = document.querySelector('#lib-active .lib-pill'); if (!p) return null;"
                                         " const r = p.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), innerWidth]; }")
                    if pill and (pill[0] < 0 or pill[1] > pill[2]):
                        problems.append(f"{lang} {at}: the pill {pill} leaves the window")
                    page.close()
            finally:
                ctx.close()
        self.assertEqual(problems, [])
        self.assertEqual(errors, [])
