"""Round 41 · Committee › Documents in a real browser — the Library and the Portfolio in ONE page, /documents/
(tests/browser/__init__.py says how to run these; the site server, the browser and the helpers are
test_site_in_browser.py's; tests/test_r41_documents.py has the offline checks: the list, the vocabulary, the built
page and library.js on a pretend page). The page: src/pages/documents.njk + src/assets/js/library.js; the old
addresses: src/pages/library-redirect.njk, portfolio-redirect.njk.

The page is built for the check (tests/browser/fixture_pages.py: the real templates, the day's data) with two files of
the test's own on the committee's Drive — a Google Form (the day's Drive has none: its "Sign up" button) and a NEW
report of the next panel (two panels: the Panel filter; "Only new" has a document even after a fortnight with nothing
new) —, so every check has its case on any day; the expected numbers, and the panel's name, come from the page's own
list (/library-index.json, built with it: a real Panel 78 file shares the chip). Every wait is for what a person sees
(a count, a pressed chip, the address, an open dialog) — never a fixed pause.

  * Filters      — 1280px, English and Spanish: a Format chip (Image) filters the list — the count says it, the cards
                   are the pictures, the Type chips count what is left (the ones with nothing hide), the address says
                   ?fmt=image —; "Only new" (every day: the test's report is new) and the Panel filter (78: the
                   test's report and any real Panel 78 file, each card saying the panel's name) too; sort A–Z; a
                   reload keeps all of it (the address round trip); "Clear all", shown, returns to every document and
                   a clean address.
  * OldAddresses — /portfolio/#docs-flyers lands on /documents/?cat=flyer with the committee's pinned flyers first (in
                   the settings' order, each "Pinned"); /library/?col=gvr-kit on the GVR kit; /es/library/?q=… keeps
                   its search; /es/portfolio/#how-docs opens the committee members' how-to, in view.
  * Preview      — a card's Preview opens the page's one dialog (Drive's viewer, the file's title, the close button
                   focused); Esc closes it and the focus is back on the button; the hero card's picture opens the same
                   dialog; its "All in Flyers" applies the filter in place (no reload).
  * Preview      — (41b) the dialog's "close" event comes with the next frame (Chrome): "All in Flyers" pressed in the
                   frame the preview closes in keeps the keyboard's place on the list's heading, another preview
                   opened in it keeps its file; with no place of the keyboard's, the focus goes to the preview's button.
  * Buttons      — the Google Form's card: ONE "Sign up" button (Google Forms' page, a new tab), no preview, no
                   download, nothing over it; a deck's "Present on the web" opens its web presentation on /orientation/.
  * Phones       — 390px: the filters fold behind their button, which opens them; a chip filters; the list view; the
                   panel's last button, "Show N documents", folds it and focuses the list's heading in view (none on a
                   desktop). 320px at 150 % text (light and dark, English and Spanish, the filters open and the how-to
                   open too): never sideways.
  (round 41 review)
  * Filters      — no filter heading over no chip (Source Grapevine: "New" hides with its heading).
  * Preview      — a Ctrl-click on the hero card's picture opens the file in a new tab, no dialog; "All in Flyers" by
                   keyboard leaves the keyboard's place on the list's heading.
  * InPage       — "Browse documents", a filter, Back: the page before (no history entry for the in-page jump);
                   ?cat=notes#how-docs on a phone with smooth scrolling ends with the how-to in view.
  * NoScript     — JavaScript off: no control that would do nothing, the list across the width, every committee file
                   listed by type (#lib-all).
  * CommitteeFiles — 390px, English and Spanish: the hero's "Committee files", in view on arrival, shows the
                   committee's own files in one tap (in place, no reload; the list's heading in view, the keyboard's
                   place on it; ?src=neta); the same address opened anew (?src=neta#lib-all) lands on the list.
  * DeckInTheList — a deck of the test's own (the decks' pictures answered by the test: the browser reaches no other
                   site) and the day's, in the list view at 320, 360, 390, 430, 480 and 768px (English and Spanish):
                   the column takes what the card can spare (the card less 18.5rem, from 4.75rem to 8rem), the slide
                   whole across its width, the main button's word where every row has it — inside its border, at its
                   full padding once the column has grown —, the buttons inside the card, never sideways.
  (round 41b, a live check after the publish)
  * SameTab      — /documents/ open, and the address changed in the same tab to an old anchor (#docs-flyers, #doc-list,
                   #lib-all): as a fresh load — the filter, the list in view, the address in the query form —, and Back
                   is the state before (English and Spanish).
  * KeptOldStub  — /documents/ forwarded to /portfolio/ until round 41: a device that still holds that forwarding page in
                   the offline worker's copies (English and Spanish), no signal: the old addresses end on the offline
                   page, never back and forth between the two — with an older worker in charge (this site's without its
                   keptCopy) and the stub's own script, and with this site's worker and round 41's own stubs; online
                   with Documents slower than the worker waits, the old /portfolio/ link ends on Documents.
  * FreshList    — a device that holds the OLD Library's list (from before lists said their version) and a list slower
                   than the worker waits: /documents/?cat=flyer counts its own flyers, never the old list's one — with
                   this site's worker (English and Spanish; one copy of the list kept, and offline it answers) and with
                   an older worker in charge; offline with an older list of this kind only: drawn, with its line, and
                   "Try again" online brings the page's own. The page's own list on the device under another address, on
                   a signal that hangs: shown after 6 s, not 20; the good answer that comes after an older list was drawn:
                   the page is drawn again with it, the card being read where it was and the keyboard's place on it; a place past a
                   list with nothing in it too; never under a finger that pans and stays, nor a held mouse button.
  * QuickForward — the old addresses forward with nothing of their own page painted (the worker in charge, Documents
                   answering after 350 ms, the visitor's dark or light: the paper's color, no words); Documents slow or
                   out of reach: their words and link after 1.5 s; without JavaScript: at once.

The whole module takes about four minutes on a Windows PC.
"""
from __future__ import annotations

import json
import re
import struct
import unittest
import zlib
from pathlib import Path

from browser.fixture_pages import build_pages, serving
from browser.test_site_in_browser import (IN_CACHE, S, SIDEWAYS, WORKER_READY, new_context, open_page, setUpModule,  # noqa: F401
                                          tearDownModule, url, worker_rewritten)

ROOT = Path(__file__).resolve().parents[2]
WORDS = {k: v for f in ("library.json", "committee.json", "common.json") for k, v in
         json.loads((ROOT / "src" / "_i18n" / f).read_text(encoding="utf-8")).items()}
FORM_URL = "https://docs.google.com/forms/d/e/1FAIpQLround41check/viewform"


def w(key: str, lang: str) -> str:
    return WORDS[key][lang]


def pre(lang: str) -> str:
    return "es/" if lang == "es" else ""


def test_file(fid: str, title: str, kind: str, mime: str, category: str, panel: int, label: str, is_new: bool = False,
              **extra) -> dict:
    view = extra.pop("view_url", f"https://drive.google.com/file/d/{fid}/view")
    return {"id": "drive:" + fid, "source": "drive", "kind": kind, "category": category, "status": "ok", "title": title,
            "lang": "en", "date": "2026-11-30", "first_seen": "2026-11-30T08:00:00Z", "url": view, "is_new": is_new,
            "extra": {"mime": mime, "panel": panel, "panel_label": label, "path": [category], "view_url": view,
                      "preview_url": f"https://drive.google.com/file/d/{fid}/preview",
                      "download_url": f"https://drive.google.com/uc?export=download&id={fid}", **extra},
            "i18n": {"title": {"en": title, "es": title}}}


DRIVE = [
    test_file("r41form", "Round 41 check - volunteers sign-up", "form", "application/vnd.google-apps.form", "forms", 77,
              "Panel 77 (2027–2028)", view_url=FORM_URL, download_url=""),
    # new (the index's `n`): "Only new" has a document on any day — a fortnight with nothing new on the Drive or the
    # magazines' sites (scripts/sync/build_data.py NEW_DAYS) left the filter untested and "Clear all" hidden (round 41
    # review)
    test_file("r41p78", "Round 41 check - next panel hand-over", "document", "application/pdf", "reports", 78,
              "Panel 78 (2029–2030)", is_new=True),
    # a deck with its picture (round 41 review): the list view's deck column has its case on any day
    test_file("r41deck", "Round 41 check - assembly report deck", "slides",
              "application/vnd.openxmlformats-officedocument.presentationml.presentation", "slides", 77,
              "Panel 77 (2027–2028)", thumb_url="https://lh3.googleusercontent.com/d/r41deck=w600"),
]


def png(width: int, height: int) -> bytes:
    """A plain PNG picture of width × height — Drive's picture of a deck's first slide, as the test answers it (the
    browser reaches no other site: scripts/ops/site_browser.py)."""
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    rows = b"".join(b"\x00" + b"\x1e\x3a\x8a" * width for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


SLIDE = png(160, 90)
_PAGES: dict = {}


class Fixture(unittest.TestCase):
    """Every class serves the page built with the test's two files (built once for the module)."""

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
    def index_json(lang: str) -> dict:
        """The page's own list (the JSON built with it), as library.js reads it: {items, panels: {pn: name}, …}."""
        f = _PAGES[S["server"].prefix.rstrip("/") + ("/es" if lang == "es" else "") + "/library-index.json"]
        return json.loads(Path(f).read_text(encoding="utf-8"))

    @classmethod
    def index(cls, lang: str) -> list[dict]:
        return cls.index_json(lang)["items"]

    @staticmethod
    def count_text(lang: str, n: int, match: bool = True) -> str:
        """The list's count as the page says it (library.count_*; es-US groups thousands with a comma too)."""
        key = ("library.count_match" if match else "library.count_all") if n != 1 else ("library.count_match_one" if match else "library.count_one")
        return w(key, lang).replace("{n}", f"{n:,}")

    @staticmethod
    def open(ctx, path: str, errors: list):
        """A page of the site; an old address (/library/, /portfolio/) is followed to the page it forwards to."""
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(f"{path}: {str(e).splitlines()[0][:200]}"))
        if re.match(r"(es/)?(library|portfolio)/", path):
            page.goto(url(path), wait_until="commit", timeout=60_000)
            page.wait_for_url(re.compile(r"/(es/)?documents/"), wait_until="load", timeout=30_000)
        else:
            page.goto(url(path), wait_until="load", timeout=60_000)
        return page

    def status(self, page, text: str) -> None:
        """Wait until the list's count says `text` (what a person reads once the filters have done their work)."""
        page.wait_for_function("(t) => (document.getElementById('lib-status') || {}).textContent === t", arg=text, timeout=20_000)


# ----------------------------------------------------------------------------------------------- filters
# the headings of filter groups shown with no chip shown under them
BARE_GROUPS = """() => [...document.querySelectorAll('#lib-facets .lib-facet')].filter((g) => g.offsetParent !== null
  && ![...g.querySelectorAll('.lib-chip')].some((c) => c.offsetParent !== null)).map((g) => g.querySelector('h3').textContent.trim())"""
# the window has not scrolled for 30 frames in a row (a smooth scroll has ended where it ends)
SCROLL_STILL = """() => { const y = Math.round(scrollY);
  if (window.__y === y) window.__still = (window.__still || 0) + 1; else { window.__y = y; window.__still = 0; }
  return window.__still >= 30; }"""


class Filters(Fixture):
    def test_format_new_panel_sort_reload_and_clear(self):
        errors: list[str] = []
        for lang in ("en", "es"):
            items = self.index(lang)
            with self.subTest(lang=lang):
                ctx = new_context(1280, 900, lang=lang)
                try:
                    page = self.open(ctx, pre(lang) + "documents/", errors)
                    self.status(page, self.count_text(lang, len(items), match=False))
                    # Format: Image
                    images = [d for d in items if d.get("ft") == "image"]
                    self.assertTrue(images, "the committee's picture flyers")
                    page.click('.lib-chip[data-f="fmt"][data-v="image"]')
                    self.status(page, self.count_text(lang, len(images)))
                    self.assertEqual(page.evaluate("location.search"), "?fmt=image")
                    shown = page.eval_on_selector_all("#lib-results .lib-card", "(cs) => cs.map((c) => c.id)")
                    self.assertEqual(shown, ["doc-" + d["id"].replace(":", "-") for d in images][:30])
                    flyers = len([d for d in images if d["c"] == "flyer"])
                    self.assertEqual(page.text_content('.lib-chip[data-f="cat"][data-v="flyer"] [data-n]'), str(flyers))
                    hidden = page.eval_on_selector_all('.lib-chip[data-f="cat"]', "(cs) => cs.filter((c) => c.offsetParent === null).map((c) => c.dataset.v)")
                    self.assertEqual(sorted(hidden), sorted({d["c"] for d in items} - {d["c"] for d in images}), "a type with nothing left hides")
                    page.click('.lib-chip[data-f="fmt"][data-v="image"]')
                    self.status(page, self.count_text(lang, len(items), match=False))
                    # the Panel filter (two panels: the test's next-panel report — and a real Panel 78 file once the
                    # Drive has one: the count and the panel's name are the list's)
                    p78 = [d for d in items if d.get("pn") == 78]
                    name = self.index_json(lang)["panels"]["78"]
                    self.assertIn("drive:r41p78", [d["id"] for d in p78])
                    page.click('.lib-chip[data-f="panel"][data-v="78"]')
                    self.status(page, self.count_text(lang, len(p78)))
                    shown = page.eval_on_selector_all("#lib-results .lib-card", "(cs) => cs.map((c) => [c.id, c.innerText])")
                    self.assertEqual([i for i, _ in shown], ["doc-" + d["id"].replace(":", "-") for d in p78][:30])
                    self.assertEqual([i for i, text in shown if name not in text], [], f"each card says {name}")
                    page.click('.lib-chip[data-f="panel"][data-v="78"]')
                    # Only new (the test's report is new: never an empty filter)
                    new = [d for d in items if d.get("n") and not d.get("or")]
                    self.assertIn("drive:r41p78", [d["id"] for d in new])
                    page.click("#lib-only-new")
                    self.status(page, self.count_text(lang, len(new)))
                    self.assertEqual(page.evaluate("location.search"), "?new=1")
                    # A–Z, then a reload: the address keeps every choice
                    page.select_option("#lib-sort", "az")
                    page.wait_for_function("location.search.includes('sort=az')", timeout=5000)
                    self.assertTrue(page.evaluate("""(L) => { const t = [...document.querySelectorAll('#lib-results .lib-title a')].map((a) => a.textContent.trim());
                      return t.length > 0 && t.every((x, i) => !i || t[i - 1].localeCompare(x, L, { sensitivity: 'base', numeric: true }) <= 0); }""", lang),
                                    "A–Z")
                    before = page.evaluate("location.search")
                    self.assertEqual(before, "?new=1&sort=az")
                    page.reload(wait_until="load")
                    self.status(page, self.count_text(lang, len(new)))
                    self.assertEqual(page.evaluate("location.search"), before)
                    self.assertEqual(page.input_value("#lib-sort"), "az")
                    self.assertEqual(page.get_attribute("#lib-only-new", "aria-pressed"), "true")
                    # Clear all (shown while a filter is on): every document, a clean address
                    self.assertTrue(page.is_visible("#lib-clear-all"), "Clear all is shown while a filter is on")
                    page.click("#lib-clear-all")
                    self.status(page, self.count_text(lang, len(items), match=False))
                    self.assertEqual(page.evaluate("location.search"), "")
                    self.assertEqual(page.evaluate(BARE_GROUPS), [], "every filter group shows a chip")
                    # (round 41 review) Source Grapevine: a group with nothing left under it (most often "New") hides
                    # with its heading — no bare heading at the end of the filters
                    gv = [d for d in items if d["s"] == "gv"]
                    if gv:
                        page.click('.lib-chip[data-f="src"][data-v="gv"]')
                        self.status(page, self.count_text(lang, len(gv)))
                        self.assertEqual(page.evaluate(BARE_GROUPS), [], "a filter heading over no chip")
                        page.click("#lib-clear-all")
                        self.status(page, self.count_text(lang, len(items), match=False))
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(errors, [])


# ----------------------------------------------------------------------------------------------- old addresses
class OldAddresses(Fixture):
    def test_the_old_links_land_filtered(self):
        errors: list[str] = []
        ctx = new_context(1280, 900)
        try:
            items = self.index("en")
            # the Portfolio's Flyers tab → the Flyers type, the pinned ones first in their order
            page = self.open(ctx, "portfolio/#docs-flyers", errors)
            page.wait_for_function("location.pathname.endsWith('/documents/') && location.search === '?cat=flyer'", timeout=20_000)
            flyers = [d for d in items if d["c"] == "flyer"]
            self.status(page, self.count_text("en", len(flyers)))
            self.assertEqual(page.get_attribute('.lib-chip[data-f="cat"][data-v="flyer"]', "aria-pressed"), "true")
            self.assertEqual(page.evaluate("location.hash"), "")
            pinned = [d["id"] for d in sorted((d for d in flyers if d.get("pin")), key=lambda d: d["pin"])]
            ids = page.eval_on_selector_all("#lib-results .lib-card", "(cs) => cs.map((c) => c.id)")
            self.assertEqual(ids[:len(pinned)], ["doc-" + i.replace(":", "-") for i in pinned])
            for i in pinned:
                self.assertIn(w("committee.docs.pinned", "en"), page.locator("#doc-" + i.replace(":", "-") + " .lib-badges").inner_text())
            # …and the list brought into view (the Portfolio's anchor pointed at its Flyers section)
            page.wait_for_function("""() => { const r = document.getElementById('lib-results-h').getBoundingClientRect();
              return r.top >= -1 && r.top < innerHeight * 0.7; }""", timeout=10_000)
            page.close()
            # the Portfolio's list anchor: no filter, the list in view
            page = self.open(ctx, "portfolio/#doc-list", errors)
            page.wait_for_function("location.pathname.endsWith('/documents/') && location.search === '' && location.hash === ''", timeout=20_000)
            self.status(page, self.count_text("en", len(items), match=False))
            page.wait_for_function("""() => { const r = document.getElementById('lib-results-h').getBoundingClientRect();
              return r.top >= -1 && r.top < innerHeight * 0.7; }""", timeout=10_000)
            page.close()
            # the Library's GVR kit
            page = self.open(ctx, "library/?col=gvr-kit", errors)
            page.wait_for_function("location.pathname.endsWith('/documents/') && location.search === '?col=gvr-kit'", timeout=20_000)
            self.status(page, self.count_text("en", len([d for d in items if "g" in d.get("co", "")])))
            self.assertEqual(page.get_attribute('.lib-col[data-col="gvr-kit"]', "aria-pressed"), "true")
            page.close()
        finally:
            ctx.close()
        ctx = new_context(1280, 900, lang="es")
        try:
            # a Library search, in Spanish
            page = self.open(ctx, "es/library/?q=grapevine", errors)
            page.wait_for_function("location.pathname.endsWith('/es/documents/') && location.search === '?q=grapevine'", timeout=20_000)
            page.wait_for_function("document.getElementById('lib-q').value === 'grapevine' && /\\d/.test(document.getElementById('lib-status').textContent)"
                                   " && document.querySelector('#lib-active [data-rm=\"q\"]')", timeout=20_000)
            page.close()
            # the Portfolio's members' how-to: open, in view
            page = self.open(ctx, "es/portfolio/#how-docs", errors)
            page.wait_for_function("location.pathname.endsWith('/es/documents/') && location.hash === '#how-docs'", timeout=20_000)
            page.wait_for_function("""() => { const d = document.getElementById('how-docs'); if (!d || !d.open) return false;
              const r = d.getBoundingClientRect(); return r.top < innerHeight && r.bottom > 0; }""", timeout=10_000)
            page.close()
        finally:
            ctx.close()
        self.assertEqual(errors, [])


# ----------------------------------------------------------------------------------------------- preview + hero card
HEADING_IN_VIEW = """() => { const r = document.getElementById('lib-results-h').getBoundingClientRect();
  return r.top >= 0 && r.top < innerHeight; }"""


class SameTab(Fixture):
    """(round 41b, L3) The address changed while the page is open: the browser only moves to the anchor."""

    def test_an_old_anchor_in_the_tab_that_shows_the_page(self):
        errors: list[str] = []
        for lang in ("en", "es"):
            items = self.index(lang)
            flyers = len([d for d in items if d["c"] == "flyer"])
            everything = self.count_text(lang, len(items), match=False)
            for anchor, count, search in (("#docs-flyers", self.count_text(lang, flyers), "?cat=flyer"),
                                          ("#doc-list", everything, ""), ("#lib-all", everything, "")):
                for how in ("typed", "set"):
                    with self.subTest(lang=lang, anchor=anchor, how=how):
                        ctx = new_context(1280, 700, lang=lang)
                        try:
                            page = self.open(ctx, pre(lang) + "documents/", errors)
                            self.status(page, everything)
                            page.evaluate("window.__here = true; scrollTo(0, 0)")
                            entries = page.evaluate("history.length")
                            if how == "typed":
                                page.goto(url(pre(lang) + "documents/" + anchor))
                            else:
                                page.evaluate("(h) => { location.hash = h; }", anchor)
                            self.status(page, count)
                            page.wait_for_function("(s) => location.search === s && location.hash === ''", arg=search, timeout=5000)
                            page.wait_for_function(HEADING_IN_VIEW, timeout=5000)
                            self.assertTrue(page.evaluate("window.__here"), "the same page, not loaded again")
                            self.assertEqual(page.evaluate("history.length"), entries + 1)
                            pressed = page.eval_on_selector_all('.lib-chip[aria-pressed="true"]', "(cs) => cs.map((c) => c.dataset.v)")
                            self.assertEqual(pressed, ["flyer"] if search else [])
                            # Back: the state before
                            page.evaluate("history.back()")
                            self.status(page, everything)
                            page.wait_for_function("() => location.search === '' && location.hash === ''", timeout=5000)
                            self.assertTrue(page.evaluate("window.__here"))
                            self.assertEqual(page.eval_on_selector_all('.lib-chip[aria-pressed="true"]', "(cs) => cs.length"), 0)
                        finally:
                            ctx.close()
        self.assertEqual(errors, [])


class Arrival(Fixture):
    """(round 50's acceptance) A link from another page to an old anchor of the list (#docs-flyers, #lib-all) lands at
    once, as every other arrival on the site — it glided there for 0.4–0.8 s (35 frames) with motion allowed."""

    def test_an_old_anchor_lands_at_once(self):
        errors: list[str] = []
        for anchor in ("#docs-flyers", "#lib-all"):
            with self.subTest(anchor=anchor):
                # (motion allowed: new_context asks for reduced motion, under which it never glided)
                ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, reduced_motion="no-preference",
                                               service_workers="block", timezone_id="America/Chicago", locale="en-US")
                ctx.add_init_script("""(() => { window.__ys = []; const tick = () => { window.__ys.push(Math.round(scrollY));
                  if (window.__ys.length < 600) requestAnimationFrame(tick); }; requestAnimationFrame(tick); })();""")
                try:
                    page = self.open(ctx, "documents/" + anchor, errors)
                    page.wait_for_function(HEADING_IN_VIEW, timeout=10_000)
                    page.wait_for_timeout(1500)
                    ys = page.evaluate("window.__ys")
                    moved = [y for y in ys if y > 0]
                    self.assertTrue(moved, "the list brought into view")
                    # at once: the first place it moved to is where it ends (a layout change after it may move it once)
                    self.assertLessEqual(len(set(moved)), 2, sorted(set(moved))[:12])
                finally:
                    ctx.close()
        self.assertEqual(errors, [])


class Preview(Fixture):
    def test_the_one_dialog_and_the_hero_card(self):
        errors: list[str] = []
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = new_context(1280, 900, lang=lang)
                try:
                    page = self.open(ctx, pre(lang) + "documents/", errors)
                    btn = page.locator("#lib-results [data-lib-preview]:visible").first
                    btn.scroll_into_view_if_needed()
                    want = {"src": btn.get_attribute("data-lib-preview"), "title": btn.get_attribute("data-title")}
                    btn.click()
                    page.wait_for_function("document.getElementById('lib-preview').open", timeout=5000)
                    page.wait_for_function("document.activeElement && document.activeElement.matches('#lib-preview [data-lib-close]')", timeout=5000)
                    self.assertEqual(page.get_attribute("#lib-preview-frame", "src"), want["src"])
                    self.assertEqual(page.text_content("#lib-preview-title"), want["title"])
                    page.keyboard.press("Escape")
                    page.wait_for_function("!document.getElementById('lib-preview').open", timeout=5000)
                    page.wait_for_function("document.activeElement && document.activeElement.matches('#lib-results [data-lib-preview]')", timeout=5000)
                    # the viewer let go (with the "close" event: a frame later)
                    page.wait_for_function("document.getElementById('lib-preview-frame').getAttribute('src') === 'about:blank'", timeout=5000)
                    self.assertEqual((page.locator("dialog#lib-preview").count(), page.locator("#cm-preview").count()), (1, 0),
                                     "one preview dialog on the page")
                    # the hero card (1280px: beside the hero): a Ctrl-click on a picture is the link's own (the file in a
                    # new tab, no dialog — round 41 review); a plain click opens the same dialog
                    aside = page.locator(".hero-aside")
                    with ctx.expect_page(timeout=10_000) as tab:
                        aside.locator("[data-lib-preview]").first.click(modifiers=["Control"])
                    tab.value.close()
                    self.assertFalse(page.evaluate("document.getElementById('lib-preview').open"), "a Ctrl-click opens no dialog")
                    aside.locator("[data-lib-preview]").first.click()
                    page.wait_for_function("document.getElementById('lib-preview').open", timeout=5000)
                    page.click("#lib-preview [data-lib-close]")
                    page.wait_for_function("!document.getElementById('lib-preview').open", timeout=5000)
                    # its "All in Flyers" by keyboard: filters in place, the keyboard's place on the list's heading (Tab
                    # goes on into the list, not back to the top)
                    page.evaluate("window.__r41 = 1")
                    aside.locator("a.hero-aside-more").press("Enter")
                    page.wait_for_function("location.search === '?cat=flyer'", timeout=5000)
                    self.status(page, self.count_text(lang, len([d for d in self.index(lang) if d["c"] == "flyer"])))
                    self.assertEqual(page.evaluate("window.__r41"), 1, "applied in place: the page was not loaded again")
                    page.wait_for_function("document.activeElement && document.activeElement.id === 'lib-results-h'", timeout=5000)
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(errors, [])

    def test_what_is_done_in_the_frame_the_preview_closes_in(self):
        errors: list[str] = []
        close = """async ([then, from]) => { const d = document.getElementById('lib-preview'), hero = [...document.querySelectorAll('.hero-aside [data-lib-preview]')];
          const at = () => { const a = document.activeElement; return a.id || (hero.includes(a) ? 'hero ' + hero.indexOf(a) : a === document.body ? 'body' : a.className); };
          // (a click that moves no focus; Safari's own puts it on <main tabindex="-1">, by the press, before the click)
          if (from) document.getElementById(from).focus({ preventScroll: true });
          const y = scrollY;
          hero[0].click();
          const closed = new Promise((r) => d.addEventListener('close', r, { once: true }));
          d.close();
          if (then === 'all') { const a = document.querySelector('a.hero-aside-more'); a.focus(); a.click(); }
          if (then === 'next') hero[1].click();
          await closed;
          await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
          return { at: at(), open: d.open, moved: scrollY - y, file: document.getElementById('lib-preview-frame').getAttribute('src'), next: hero[1].dataset.libPreview }; }"""
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = new_context(1280, 900, lang=lang)
                try:
                    page = self.open(ctx, pre(lang) + "documents/", errors)
                    page.wait_for_function("document.getElementById('lib-status').textContent.trim() !== ''", timeout=20_000)
                    for start in ("", "main", "lib-q"):
                        r = page.evaluate(close, ["", start])
                        self.assertEqual((r["at"], r["open"], r["file"], r["moved"]), ("hero 0", False, "about:blank", 0),
                                         f"closed: the focus on its button (opened from {start or 'the top of the page'})")
                    r = page.evaluate(close, ["all", ""])
                    self.assertEqual((r["at"], r["open"], r["file"]), ("lib-results-h", False, "about:blank"), "the place moved on stays")
                    r = page.evaluate(close, ["next", ""])
                    self.assertEqual((r["open"], r["file"]), (True, r["next"]), "the next preview keeps its file")
                    page.keyboard.press("Escape")
                    page.wait_for_function("document.getElementById('lib-preview-frame').getAttribute('src') === 'about:blank'", timeout=5000)
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(errors, [])

    def test_back_leaves_the_page_after_previews(self):
        errors: list[str] = []
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = new_context(1280, 900, lang=lang)
                ctx.route("https://drive.google.com/**", lambda r: r.fulfill(content_type="text/html", body="<!doctype html><title>file</title><p>file</p>"))
                try:
                    page = ctx.new_page()
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.goto(url(pre(lang) + "events/"), wait_until="load", timeout=60_000)
                    page.goto(url(pre(lang) + "documents/"), wait_until="load", timeout=60_000)
                    page.wait_for_function("document.querySelectorAll('#lib-results [data-lib-preview]').length > 1", timeout=20_000)
                    entries = page.evaluate("history.length")
                    for n in (0, 1, 0):
                        btn = page.locator("#lib-results [data-lib-preview]:visible").nth(n)
                        with page.expect_request("https://drive.google.com/**"):
                            btn.click()
                        # (the file is there: the frame has gone to it)
                        page.frame_locator("#lib-preview-frame").get_by_text("file", exact=True).wait_for(timeout=10_000)
                        page.click("#lib-preview [data-lib-close]")
                        page.wait_for_function("document.getElementById('lib-preview-frame').getAttribute('src') === 'about:blank'", timeout=5000)
                        # (the frame stays the one in its place; no other comes)
                        self.assertEqual(page.locator("#lib-preview iframe").count(), 1)
                    self.assertEqual(page.evaluate("history.length"), entries, "no entry of a preview's own")
                    page.go_back(wait_until="load", timeout=30_000)
                    self.assertEqual(page.url, url(pre(lang) + "events/"), "one Back leaves the page")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(errors, [])


# ----------------------------------------------------------------------------------------------- the cards' buttons
ON_TOP = """(el) => { const r = el.getBoundingClientRect(); const x = r.left + r.width / 2, y = r.top + r.height / 2;
  const hit = document.elementFromPoint(x, y); return !!hit && (hit === el || el.contains(hit)); }"""


class Buttons(Fixture):
    def test_sign_up_and_present_on_the_web(self):
        errors: list[str] = []
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = new_context(1280, 900, lang=lang)
                try:
                    page = self.open(ctx, pre(lang) + "documents/?cat=forms", errors)
                    forms = [d for d in self.index(lang) if d["c"] == "forms"]
                    self.status(page, self.count_text(lang, len(forms)))
                    card = page.locator("#doc-drive-r41form")
                    go = card.locator(".lib-btn-main")
                    self.assertEqual(go.count(), 1)
                    self.assertEqual((go.get_attribute("href"), go.get_attribute("target")), (FORM_URL, "_blank"))
                    self.assertIn(w("committee.docs.sign_up", lang), go.inner_text())
                    self.assertEqual(card.locator("[data-lib-preview], a[download]").count(), 0, "no preview, no download")
                    go.scroll_into_view_if_needed()
                    self.assertTrue(go.evaluate(ON_TOP), "nothing over the button")
                    page.close()
                    decks = [d for d in self.index(lang) if d.get("wd")]
                    if not decks:
                        continue                                 # (no deck of the day's Drive is a web presentation)
                    page = self.open(ctx, pre(lang) + "documents/?fmt=slides", errors)
                    self.status(page, self.count_text(lang, len([d for d in self.index(lang) if d.get("ft") == "slides"])))
                    d = decks[0]
                    btn = page.locator(f"#doc-{d['id'].replace(':', '-')} .lib-web-btn")
                    btn.scroll_into_view_if_needed()
                    self.assertIn(w("committee.docs.present_web", lang), btn.inner_text())
                    self.assertTrue(btn.evaluate(ON_TOP), "nothing over the button")
                    with page.expect_navigation(wait_until="commit", timeout=20_000) as nav:
                        btn.click()
                    self.assertTrue(nav.value.url.endswith(f"/{pre(lang)}orientation/?present={d['wd']}"), nav.value.url)
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(errors, [])


# ----------------------------------------------------------------------------------------------- phones
class Phones(Fixture):
    def test_the_filters_fold_on_a_phone(self):
        errors: list[str] = []
        ctx = new_context(390, 844)
        try:
            items = self.index("en")
            page = self.open(ctx, "documents/", errors)
            toggle = page.locator("#lib-facets-toggle")
            self.assertTrue(toggle.is_visible())
            self.assertFalse(page.locator("#lib-facets").is_visible(), "folded")
            self.assertEqual(page.get_attribute("#lib-results", "data-view"), "list", "a phone's list view")
            toggle.click()
            page.wait_for_function("document.getElementById('lib-facets-toggle').getAttribute('aria-expanded') === 'true'", timeout=5000)
            chip = page.locator('.lib-chip[data-f="cat"][data-v="flyer"]')
            chip.wait_for(state="visible", timeout=5000)
            chip.click()
            flyers = len([d for d in items if d["c"] == "flyer"])
            self.status(page, self.count_text("en", flyers))
            self.assertEqual(page.text_content("#lib-facets-n"), "1", "the button says one filter is on")
            # (round 41 review) the panel's last button says the list's count; it folds the filters and brings the list
            # into view, the keyboard's place on its heading
            done = page.locator("#lib-facets-done")
            self.assertEqual(done.inner_text().strip(), w("library.show_n", "en").replace("{n}", f"{flyers:,}") if flyers != 1
                             else w("library.show_one", "en"))
            done.scroll_into_view_if_needed()
            done.click()
            page.wait_for_function("""() => document.getElementById('lib-facets-toggle').getAttribute('aria-expanded') === 'false'
              && document.getElementById('lib-facets').offsetParent === null && document.activeElement
              && document.activeElement.id === 'lib-results-h'""", timeout=5000)
            page.wait_for_function("""() => { const r = document.getElementById('lib-results-h').getBoundingClientRect();
              return r.top >= 0 && r.top < innerHeight * 0.5; }""", timeout=5000)
            self.assertFalse(page.locator("#lib-facets-done").is_visible())
            page.close()
            # the same button is not on a desktop (the filters are a sidebar there)
            page = ctx.new_page()
            page.set_viewport_size({"width": 1280, "height": 900})
            page.goto(url("documents/"), wait_until="load", timeout=60_000)
            self.assertFalse(page.locator("#lib-facets-done").is_visible())
            page.close()
        finally:
            ctx.close()
        self.assertEqual(errors, [])

    def test_never_sideways_at_320px_and_150_percent(self):
        problems: list[str] = []
        errors: list[str] = []
        for lang, theme in (("en", "light"), ("es", "dark")):
            ctx = new_context(320, 700, lang=lang, theme=theme, prefs={"text": 150})
            try:
                page = self.open(ctx, pre(lang) + "documents/?cat=flyer", errors)
                self.assertEqual(page.get_attribute("html", "data-text"), "150")
                self.status(page, self.count_text(lang, len([d for d in self.index(lang) if d["c"] == "flyer"])))
                steps = [("the list", None), ("the filters open", "#lib-facets-toggle"),
                         ("the how-to open", "#how-docs > summary")]
                for what, click in steps:
                    if click:
                        page.locator(click).scroll_into_view_if_needed()
                        page.click(click)
                        page.wait_for_function("(s) => s.startsWith('#lib') ? document.getElementById('lib-facets').offsetParent !== null"
                                               " : document.getElementById('how-docs').open", arg=click, timeout=5000)
                    r = page.evaluate(SIDEWAYS)
                    if r["moved"] > 0 or r["scrollWidth"] > r["width"]:
                        problems.append(f"{lang} {theme}, {what}: {r['moved']} px sideways ({r['scrollWidth']} in {r['width']}): {r['wide']}")
                page.close()
            finally:
                ctx.close()
        self.assertEqual(problems, [])
        self.assertEqual(errors, [])


# ----------------------------------------------------------------------------------------------- round 41 review
class InPage(Fixture):
    def test_back_leaves_the_page_after_browse_documents(self):
        """"Browse documents" (#lib-main) adds no history entry: filters chosen after it, Back leaves the page (it
        used to clear the filters in place, a second Back leaving)."""
        errors: list[str] = []
        ctx = new_context(1280, 900)
        try:
            items = self.index("en")
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e).splitlines()[0][:200]))
            page.goto(url("events/"), wait_until="load", timeout=60_000)
            page.goto(url("documents/"), wait_until="load", timeout=60_000)
            self.status(page, self.count_text("en", len(items), match=False))
            page.click('.hero-actions a[href="#lib-main"]')
            page.wait_for_function("document.activeElement && document.activeElement.id === 'lib-main'", timeout=5000)
            self.assertEqual(page.evaluate("location.hash"), "", "no #lib-main in the address")
            page.click('.lib-chip[data-f="cat"][data-v="flyer"]')
            self.status(page, self.count_text("en", len([d for d in items if d["c"] == "flyer"])))
            page.go_back(wait_until="load", timeout=30_000)
            page.wait_for_url(re.compile(r"/events/$"), timeout=10_000)
            page.close()
        finally:
            ctx.close()
        self.assertEqual(errors, [])

    def test_a_filtered_address_with_the_how_to_ends_on_it(self):
        """/documents/?cat=notes#how-docs on a phone, motion allowed (a smooth jump): the how-to opens in view and is
        still there once the list has come in shorter (it used to end far above the screen)."""
        errors: list[str] = []
        ctx = S["browser"].new_context(viewport={"width": 390, "height": 844}, reduced_motion="no-preference",
                                       service_workers="block", timezone_id="America/Chicago", locale="en-US")
        try:
            notes = len([d for d in self.index("en") if d["c"] == "notes"])
            page = self.open(ctx, "documents/?cat=notes#how-docs", errors)
            self.status(page, self.count_text("en", notes))
            page.wait_for_function(SCROLL_STILL, polling="raf", timeout=15_000)
            r = page.evaluate("""() => { const d = document.getElementById('how-docs'); const b = d.getBoundingClientRect();
              return { open: d.open, top: Math.round(b.top), h: innerHeight }; }""")
            self.assertTrue(r["open"])
            self.assertTrue(0 <= r["top"] < r["h"] / 2, r)
            page.close()
        finally:
            ctx.close()
        self.assertEqual(errors, [])


class NoScript(Fixture):
    def test_without_javascript(self):
        """No JavaScript: no control that would do nothing (search, collections, filters, sort, view, Load more, the
        cards' Preview / Copy / Share), the list across the whole width, and every committee file listed by type."""
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, java_script_enabled=False,
                                               service_workers="block", locale="es-US" if lang == "es" else "en-US")
                try:
                    page = ctx.new_page()
                    page.goto(url(pre(lang) + "documents/"), wait_until="load", timeout=60_000)
                    shown = page.evaluate("""() => ['#lib-form', '.lib-cols', '#lib-facets-toggle', '#lib-facets', '#lib-sort', '.lib-view',
                      '#lib-more', '#lib-results [data-lib-preview]', '#lib-results [data-lib-copy]', '#lib-results [data-lib-share]']
                      .filter((s) => [...document.querySelectorAll(s)].some((e) => e.offsetParent !== null))""")
                    self.assertEqual(shown, [], "controls that need JavaScript")
                    self.assertGreater(page.locator("#lib-results .lib-card").count(), 0)
                    wide = page.evaluate("""() => { const g = document.querySelector('#lib-main .layout-sidebar');
                      return document.getElementById('lib-results').getBoundingClientRect().width / g.getBoundingClientRect().width; }""")
                    self.assertGreater(wide, 0.95, "the list across the whole width")
                    committee = [d for d in self.index(lang) if d["s"] == "neta"]
                    self.assertTrue(page.locator("#lib-all").is_visible())
                    self.assertEqual(sorted(page.eval_on_selector_all("#lib-all li > a", "(as) => as.map((a) => a.getAttribute('href'))")),
                                     sorted(d["u"] for d in committee), "every committee file, once")
                    page.close()
                finally:
                    ctx.close()



# ----------------------------------------------------------------------------------------------- round 41 review (2)
class CommitteeFiles(Fixture):
    def test_one_tap_on_a_phone(self):
        """The Portfolio's view — the committee's own files — in one tap on a phone, where the Source filter is folded
        behind "Filters": the hero's "Committee files" is in view on arrival and filters the list in place (no reload),
        the list's heading in view with the keyboard's place on it, the address ?src=neta; the same link opened anew
        (?src=neta#lib-all: a new tab) lands on the list too."""
        errors: list[str] = []
        in_view = """() => { const t = document.getElementById('lib-results-h').getBoundingClientRect().top;
          return t >= 0 && t < innerHeight / 2; }"""
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = new_context(390, 844, lang=lang)
                try:
                    items = self.index(lang)
                    neta = len([d for d in items if d["s"] == "neta"])
                    self.assertTrue(0 < neta < len(items))
                    page = self.open(ctx, pre(lang) + "documents/", errors)
                    self.status(page, self.count_text(lang, len(items), match=False))
                    go = page.locator(".hero-actions a.btn-on-dark")
                    self.assertEqual(go.inner_text().strip(), w("committee.docs.browse_committee", lang))
                    box = go.bounding_box()
                    self.assertTrue(box and box["y"] >= 0 and box["y"] + box["height"] <= 844, f"in view on arrival: {box}")
                    page.evaluate("window.__r41stay = 1")
                    go.click()
                    self.status(page, self.count_text(lang, neta))
                    page.wait_for_function("""() => document.activeElement && document.activeElement.id === 'lib-results-h'
                      && location.search === '?src=neta' && location.hash === ''""", timeout=5000)
                    page.wait_for_function(in_view, timeout=5000)
                    r = page.evaluate("""() => ({ stay: window.__r41stay,
                      pressed: document.querySelector('.lib-chip[data-f="src"][data-v="neta"]').getAttribute('aria-pressed'),
                      sources: [...new Set([...document.querySelectorAll('#lib-results .lib-card .lib-badges > :first-child')].map((b) => b.className))] })""")
                    self.assertEqual(r, {"stay": 1, "pressed": "true", "sources": ["badge-vine"]}, "in place: the committee's files")
                    page.close()
                    page = self.open(ctx, pre(lang) + "documents/?src=neta#lib-all", errors)
                    self.status(page, self.count_text(lang, neta))
                    page.wait_for_function("() => location.search === '?src=neta' && location.hash === ''", timeout=5000)
                    page.wait_for_function(in_view, timeout=5000)
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(errors, [])


# each deck row of the list: the card (its inner width — the size container's, 100cqi: no border), its column, the
# slide drawn in it (contain, from the picture's own shape), the main button's word (shown — not the narrow rows'
# visually hidden one — and the room between its icon and word and the button's border edges), the rightmost button
DECK_ROWS = """() => [...document.querySelectorAll('#lib-results .lib-card.is-deck')].map((c) => {
  const card = c.getBoundingClientRect(), m = c.querySelector('.lib-media').getBoundingClientRect();
  const img = c.querySelector('.lib-media > .lib-th-fit');
  let drawn = null, fit = null;
  if (img && img.complete && img.naturalWidth) {
    const s = getComputedStyle(img), r = img.getBoundingClientRect();
    const bw = r.width - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight);
    const bh = r.height - parseFloat(s.paddingTop) - parseFloat(s.paddingBottom), ar = img.naturalWidth / img.naturalHeight;
    fit = s.objectFit;
    drawn = bw / bh > ar ? [bh * ar, bh] : [bw, bw / ar];
  }
  const main = c.querySelector('.lib-btn-main'), word = main && main.querySelector('span:not(.sr-only)');
  const shown = !!word && getComputedStyle(word).position !== 'absolute';
  let pad = null;
  if (shown) {
    const b = main.getBoundingClientRect(), ic = main.querySelector('svg').getBoundingClientRect(), wr = word.getBoundingClientRect();
    pad = Math.min(ic.left - b.left, b.right - wr.right);
  }
  const right = Math.max(...[...c.querySelectorAll('.lib-actions > *, .lib-web-btn')].map((e) => e.getBoundingClientRect().right));
  return { id: c.id, card: c.clientWidth, media: m.width, fit, drawn, word: shown, pad, inside: right <= card.right + 0.5 };
})"""


class DeckInTheList(Fixture):
    def test_the_slide_takes_what_the_card_can_spare(self):
        """A deck's first slide (16:9, shown whole) in the list view — a phone's — was about 66 × 37 px in the row's
        narrow column: the slide now fills the column's width, and the column takes what the card can spare beside the
        text (the card less 18.5rem, from 4.75rem up to the Portfolio's 8rem phone thumbnail); the text keeps its room —
        the main button's word where every row has it (from a 21.5rem card), inside its border, and at its full
        padding (0.75rem) whenever the column has grown — and nothing is pushed out of the card or sideways."""
        problems: list[str] = []
        errors: list[str] = []
        for width, lang in ((320, "en"), (360, "es"), (390, "en"), (390, "es"), (430, "en"), (430, "es"), (480, "es"), (768, "en")):
            ctx = new_context(width, 844, lang=lang)
            ctx.route("https://lh3.googleusercontent.com/**", lambda route: route.fulfill(status=200, content_type="image/png", body=SLIDE))
            try:
                decks = [d for d in self.index(lang) if d.get("ft") == "slides"]
                page = self.open(ctx, pre(lang) + "documents/?fmt=slides" + ("&view=list" if width >= 640 else ""), errors)
                self.status(page, self.count_text(lang, len(decks)))
                self.assertEqual(page.get_attribute("#lib-results", "data-view"), "list")
                n = page.evaluate("() => document.querySelectorAll('#lib-results .lib-card.is-deck').length")
                self.assertGreaterEqual(n, 1, "the test's deck")
                self.assertEqual(n, len([d for d in decks if d.get("th") and d.get("tf")]))
                # (the pictures load now, not as the list scrolls by)
                page.evaluate("() => document.querySelectorAll('#lib-results .lib-card.is-deck img').forEach((i) => { i.loading = 'eager'; })")
                page.wait_for_function("""() => [...document.querySelectorAll('#lib-results .lib-card.is-deck .lib-th-fit')]
                  .every((i) => i.complete && i.naturalWidth > 0)""", timeout=20_000)
                rem = page.evaluate("() => parseFloat(getComputedStyle(document.documentElement).fontSize)")
                for r in page.evaluate(DECK_ROWS):
                    where = f"{width}px {lang} {r['id']}"
                    want = min(max(4.75 * rem, r["card"] - 18.5 * rem), 8 * rem)
                    if abs(r["media"] - want) > 1:
                        problems.append(f"{where}: column {r['media']:.1f}, not {want:.1f} (card {r['card']:.1f})")
                    if r["fit"] != "contain" or not r["drawn"] or abs(r["drawn"][0] - r["media"]) > 1:
                        problems.append(f"{where}: the slide {r['fit']} {r['drawn']} across a {r['media']:.1f} column")
                    if r["word"] != (r["card"] >= 21.5 * rem):
                        problems.append(f"{where}: the main button's word {'shown' if r['word'] else 'hidden'} on a {r['card']:.1f} card")
                    # (the button's 1px border, then its 0.75rem padding)
                    if r["word"] and (r["pad"] < 1 or (r["media"] > 4.75 * rem + 1 and r["pad"] < 0.75 * rem)):
                        problems.append(f"{where}: the main button's word {r['pad']:.1f} px from its edge (column {r['media']:.1f})")
                    if not r["inside"]:
                        problems.append(f"{where}: a button past the card's edge")
                drawn = {round(x["drawn"][0]) for x in page.evaluate(DECK_ROWS) if x["drawn"]}
                want = {390: {76}, 430: {100}, 480: {128}}.get(width)
                if want:
                    self.assertEqual(drawn, want, f"{width}px: the slide's width (66 px before on every phone; the Portfolio's 128)")
                s = page.evaluate(SIDEWAYS)
                if s["moved"] > 0 or s["scrollWidth"] > s["width"]:
                    problems.append(f"{width}px {lang}: {s['moved']} px sideways: {s['wide']}")
                page.close()
            finally:
                ctx.close()
        self.maxDiff = None
        self.assertEqual(problems, [])
        self.assertEqual(errors, [])


# --------------------------------------------------------------------------------- an address that turned around
# A forwarding page as the worker keeps one (sw-core.js stamp): [its address, its HTML, when it was kept]
KEEP_STUB = """async (stubs) => { const c = await caches.open('gvlv-pages-v1');
  for (const [at, html, saved] of stubs) await c.put(at, new Response(html, { headers: { 'content-type': 'text/html; charset=utf-8',
    'x-gvlv-saved': saved, 'x-gvlv-moved': '1' } }));
  return (await c.keys()).map((r) => new URL(r.url).pathname); }"""
OFFLINE_SHOWN = "() => !!document.querySelector('[data-pwa-offline-copy]') && document.body.innerText.length > 300"
BEFORE, SINCE = "2026-11-20T10:00:00.000Z", "2026-12-02T15:00:00.000Z"       # kept before round 41, and since


class KeptOldStub(unittest.TestCase):
    """(round 41b, L1) The two kept forwarding pages — /documents/ → /portfolio/ from before round 41, /portfolio/ →
    /documents/ since — sent the visitor back and forth for good: 250 to 370 times in 6 seconds."""

    def setUp(self):
        why = worker_rewritten()
        if why:
            self.skipTest(why)

    def tearDown(self):
        S["overrides"].unlink(missing_ok=True)

    @staticmethod
    def stub(to: str) -> str:
        """A forwarding page as every version until round 41b had it."""
        to = S["server"].prefix + to
        return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><script>location.replace("{to}" + location.search + '
                f'location.hash);</script><meta http-equiv="refresh" content="0; url={to}"><title>Moved</title></head>'
                '<body><h1>This page has moved</h1></body></html>')

    @staticmethod
    def built_stub(path: str) -> str:
        return (S["site"] / path / "index.html").read_text(encoding="utf-8")

    @staticmethod
    def older_worker() -> None:
        """The site server answers sw.js with this site's worker as it was before it looked for circles (keptCopy)."""
        sw = (S["site"] / "sw.js").read_text(encoding="utf-8")
        head = "async function keptCopy(key) {"
        if sw.count(head) != 1:
            raise AssertionError("sw.js: keptCopy")
        f = S["tmp"] / "sw-older.js"
        f.write_text(sw.replace(head, head + " return savedCopy(key);"), encoding="utf-8")
        S["overrides"].write_text(json.dumps({"files": {S["server"].prefix + "sw.js": str(f)}}), encoding="utf-8")

    def device(self, stubs: list):
        """A browser whose worker is in charge and that holds these forwarding pages."""
        ctx = new_context(1280, 800, service_workers="allow")
        home = open_page(ctx, "")
        home.wait_for_function(WORKER_READY, timeout=30_000)
        home.wait_for_timeout(1500)                # (the first visit's own keeping of the open tab)
        kept = home.evaluate(KEEP_STUB, [[S["server"].prefix + at, html, saved] for at, html, saved in stubs])
        for at, _, _ in stubs:
            self.assertIn(S["server"].prefix + at, kept)
        return ctx, home

    def opens(self, ctx, path: str, shown: str, timeout: int = 10_000) -> list[str]:
        """Open an address and wait until `shown` says the page is there to read; → the addresses the tab went through
        (one second later too: it stays)."""
        page = ctx.new_page()
        went: list[str] = []
        page.on("framenavigated", lambda f: went.append(f.url.split("#")[0].replace(url(""), "")) if f == page.main_frame else None)
        page.goto(url(path), wait_until="commit", timeout=60_000)
        try:
            page.wait_for_function(shown, timeout=timeout)
        except Exception as e:                     # (a circle: the page never stays long enough to be asked)
            raise AssertionError(f"/{path}: no readable page after {len(went)} addresses: {went[:6]} …") from e
        page.wait_for_timeout(1000)
        self.assertLessEqual(len(went), 4, f"/{path}: {went[:8]}")
        self.assertTrue(page.evaluate(shown), f"/{path} stays")
        page.close()
        return went

    def test_offline_with_an_older_worker_in_charge(self):
        for lang in ("en", "es"):
            p = pre(lang)
            with self.subTest(lang=lang):
                self.older_worker()
                ctx, _ = self.device([(p + "documents/", self.stub(p + "portfolio/"), BEFORE),
                                      (p + "portfolio/", self.built_stub(p + "portfolio/"), SINCE)])
                try:
                    ctx.set_offline(True)
                    went = self.opens(ctx, p + "portfolio/#docs-flyers", OFFLINE_SHOWN)
                    self.assertEqual(went[0], p + "portfolio/")
                    self.assertEqual(went[-1], p + "documents/", "the offline page, at the page's own address")
                finally:
                    ctx.close()
                # …and /library/, whose stub leads into the circle
                ctx, _ = self.device([(p + "documents/", self.stub(p + "portfolio/"), BEFORE),
                                      (p + "portfolio/", self.built_stub(p + "portfolio/"), SINCE),
                                      (p + "library/", self.built_stub(p + "library/"), SINCE)])
                try:
                    ctx.set_offline(True)
                    self.assertEqual(self.opens(ctx, p + "library/?col=gvr-kit", OFFLINE_SHOWN)[-1].split("?")[0], p + "documents/")
                finally:
                    ctx.close()

    def test_offline_with_this_worker_and_round_41s_stubs(self):
        for lang in ("en", "es"):
            p = pre(lang)
            for first in ("portfolio/", "documents/"):
                with self.subTest(lang=lang, first=first):
                    ctx, _ = self.device([(p + "documents/", self.stub(p + "portfolio/"), BEFORE),
                                          (p + "portfolio/", self.stub(p + "documents/"), SINCE)])
                    try:
                        ctx.set_offline(True)
                        self.assertEqual(self.opens(ctx, p + first, OFFLINE_SHOWN)[-1], p + "documents/")
                        # an old link still works offline: its kept stub answers, and leads to the page (or its stand-in)
                        went = self.opens(ctx, p + "portfolio/", OFFLINE_SHOWN)
                        self.assertEqual((went[0], went[-1]), (p + "portfolio/", p + "documents/"))
                    finally:
                        ctx.close()

    def test_online_with_documents_slower_than_the_worker_waits(self):
        self.older_worker()
        ctx, _ = self.device([("documents/", self.stub("portfolio/"), BEFORE)])
        try:
            over = json.loads(S["overrides"].read_text(encoding="utf-8"))
            S["overrides"].write_text(json.dumps({**over, "delay_ms": {S["server"].prefix + "documents/": 6000}}), encoding="utf-8")
            went = self.opens(ctx, "portfolio/", "() => !!document.getElementById('lib-results')", timeout=30_000)
            self.assertEqual([a.split("?")[0] for a in went].count("portfolio/"), 1, went)
        finally:
            ctx.close()


# --------------------------------------------------------------------------------- a forward shows nothing of itself
# what the old address's page has painted and shown until it is left, and its paper: the FIRST one it has — from its
# first frame, or when its document is read (DOMContentLoaded) if it goes on before any frame (a busy machine). Never
# the last: GitHub's Linux Chrome drops the device's emulated colours as a page is left (its last frames and pagehide
# read light on a dark device — round 48's run on the runner), and a last frame read there made this check fail now
# and then.
FORWARD_SEEN = """(() => { if (!/\\/(portfolio|library)\\/$/.test(location.pathname)) return;
  const r = { at: location.pathname, words: 0, paper: '' };
  const paper = () => { if (!r.paper && document.body) r.paper = getComputedStyle(document.body).backgroundColor; };
  const look = () => { const m = document.querySelector('main');
    if (m && m.getClientRects().length && getComputedStyle(m).visibility === 'visible') r.words = r.words || Math.round(performance.now());
    paper();
    requestAnimationFrame(look); };
  requestAnimationFrame(look);
  addEventListener('DOMContentLoaded', paper);
  addEventListener('pagehide', () => { r.painted = performance.getEntriesByName('first-contentful-paint').length;
    const all = JSON.parse(localStorage.getItem('__forwards') || '[]'); all.push(r); localStorage.setItem('__forwards', JSON.stringify(all)); });
})();"""
LIGHT_PAPER, DARK_PAPER = "rgb(251, 248, 242)", "rgb(18, 16, 25)"


class QuickForward(unittest.TestCase):
    """(round 41b, third look) The look in the caches gave the browser the time to paint "This page has moved", cream in
    every case: 15 of 15 forwards online (round 41's stub: none)."""

    def setUp(self):
        why = worker_rewritten()
        if why:
            self.skipTest(why)

    def tearDown(self):
        S["overrides"].unlink(missing_ok=True)

    def test_a_normal_forward_paints_nothing_of_the_page(self):
        delay = {S["server"].prefix + pre(lang) + "documents/": 350 for lang in ("en", "es")}
        # (since round 50 a first visit is light on a dark device too: the owner's rule — until then its paper was dark)
        for device, theme, paper in (("dark", None, LIGHT_PAPER), ("light", "dark", DARK_PAPER), ("dark", "light", LIGHT_PAPER)):
            with self.subTest(device=device, theme=theme):
                # the device's colours for the whole profile (round 48)
                ctx = new_context(1280, 800, theme=theme, service_workers="allow", color_scheme=device)
                try:
                    ctx.add_init_script(FORWARD_SEEN)
                    home = open_page(ctx, "")
                    home.wait_for_function(WORKER_READY, timeout=30_000)
                    S["overrides"].write_text(json.dumps({"delay_ms": delay}), encoding="utf-8")
                    opened = ["portfolio/#docs-flyers", "library/?col=gvr-kit", "es/portfolio/", "es/library/?q=grapevine"]
                    for path in opened:
                        page = ctx.new_page()
                        page.goto(url(path), wait_until="commit", timeout=60_000)
                        page.wait_for_url(re.compile(r"/documents/"), wait_until="load", timeout=30_000)
                        page.close()
                    seen = json.loads(home.evaluate("localStorage.getItem('__forwards')") or "[]")
                    self.assertEqual([(r["at"], r["painted"], r["words"], r["paper"]) for r in seen],
                                     [(S["server"].prefix + re.split(r"[?#]", p)[0], 0, 0, paper) for p in opened])
                finally:
                    ctx.close()
                    S["overrides"].unlink(missing_ok=True)

    def test_its_words_when_documents_is_slow_or_out_of_reach_and_without_javascript(self):
        for lang in ("en", "es"):
            p = pre(lang)
            with self.subTest(lang=lang, what="slow"):
                S["overrides"].write_text(json.dumps({"delay_ms": {S["server"].prefix + p + "documents/": 4000}}), encoding="utf-8")
                ctx = new_context(800, 600)
                try:
                    ctx.add_init_script(FORWARD_SEEN)
                    page = ctx.new_page()
                    page.goto(url(p + "portfolio/?src=neta"), wait_until="commit", timeout=60_000)
                    page.wait_for_url(re.compile(r"/documents/\?src=neta"), wait_until="load", timeout=30_000)
                    seen = json.loads(page.evaluate("localStorage.getItem('__forwards')") or "[]")
                    self.assertEqual([r["painted"] for r in seen], [1])
                    self.assertGreaterEqual(seen[0]["words"], 1400)
                    self.assertLess(seen[0]["words"], 3500)
                finally:
                    ctx.close()
                    S["overrides"].unlink()
            for js in (True, False):
                with self.subTest(lang=lang, what="out of reach", js=js):
                    ctx = S["browser"].new_context(viewport={"width": 800, "height": 600}, java_script_enabled=js, service_workers="block")
                    try:
                        ctx.route(re.compile(r"/documents/"), lambda route: route.abort("aborted"))
                        page = ctx.new_page()
                        page.goto(url(p + "portfolio/?src=neta"), wait_until="load", timeout=60_000)
                        page.wait_for_selector("main a#go", state="visible", timeout=4000)
                        self.assertIn("/portfolio/", page.url)
                        self.assertEqual(page.eval_on_selector("#go", "(a) => a.href"), url(p + "documents/" + ("?src=neta" if js else "")))
                    finally:
                        ctx.close()


# ------------------------------------------------------------------------------------------- which list it shows
# every text the list's count has had, from the page's first (a list drawn for a moment only is seen too)
COUNTS_SEEN = """(() => { window.__counts = []; document.addEventListener('DOMContentLoaded', () => {
  const e = document.getElementById('lib-status'); if (!e) return;
  const note = () => { const t = e.textContent; if (window.__counts[window.__counts.length - 1] !== t) window.__counts.push(t); };
  note(); new MutationObserver(note).observe(e, { childList: true, characterData: true, subtree: true }); }); })();"""
KEEP_LIST = """async ([at, list]) => { const c = await caches.open('gvlv-data-v1');
  for (const k of await c.keys()) if (new URL(k.url).pathname === at) await c.delete(k);
  await c.put(at, new Response(JSON.stringify(list), { headers: { 'content-type': 'application/json' } })); }"""
KEPT_LISTS = """async (at) => (await (await caches.open('gvlv-data-v1')).keys()).map((r) => new URL(r.url))
  .filter((u) => u.pathname === at).map((u) => u.search)"""
# (asked until it is so: wait_for_function asks an async function once)
KEPT_ONE = "async ([at, v]) => { for (;;) { const k = await (" + KEPT_LISTS + ")(at); if (k.length === 1 && k[0] === v) return true; await new Promise((r) => setTimeout(r, 50)); } }"
LIST_ANSWERED = "() => performance.getEntriesByType('resource').some((r) => r.name.includes('library-index.json') && r.responseEnd > 0)"
# the visitor reads: a card of the list, a place past the list, or its beginning — the keyboard's place there too
READING = """(where) => { const list = document.getElementById('lib-results'), cards = [...list.children];
  const el = where === 'in the list' ? cards[Math.floor(cards.length / 2)] : /^past/.test(where) ? document.getElementById('lib-how-h') : document.getElementById('lib-results-h');
  if (where === 'at the top') scrollTo({ top: scrollY + el.getBoundingClientRect().top - 300, behavior: 'instant' });
  else el.scrollIntoView({ block: where === 'past it, empty' ? 'start' : 'center', behavior: 'instant' });
  const key = where === 'at the top' ? document.getElementById('lib-sort') : where === 'in the list' ? el.querySelector('.lib-title a') : null;
  if (key) key.focus({ preventScroll: true });
  const id = el.id;
  window.__reading = () => { const a = document.activeElement, c = a.closest('.lib-card');
    return { top: document.getElementById(id).getBoundingClientRect().top, y: scrollY, focus: (c ? c.id + ' ' : '') + (a.id || a.className || a.localName) }; };
  return window.__reading(); }"""
# the worker's rule for the JSON indexes as every version until round 41b had it
OLDER_RULE = """async function networkFirst(event) {
  const req = event.request;
  const cache = await caches.open(CACHE.data);
  const hit = await cache.match(req, { ignoreSearch: true });
  const u = new URL(req.url);
  return fromNetwork(event, hit, (copy) => cache.put(u.origin + u.pathname, copy).then(() => trim("data")));
}
"""


class FreshList(unittest.TestCase):
    """(round 41b, L2) On a weak signal the round-41 page was filled from the old Library's list, kept on the device under
    the same address: "1 matching document" for the flyers, and it stayed."""

    def setUp(self):
        why = worker_rewritten()
        if why:
            self.skipTest(why)

    def tearDown(self):
        S["overrides"].unlink(missing_ok=True)

    @staticmethod
    def list_of(lang: str) -> dict:
        return json.loads((S["site"] / pre(lang) / "library-index.json").read_text(encoding="utf-8"))

    def part(self, lang: str, **extra) -> dict:
        """A list with one flyer only; without a version (`h`) unless `extra` gives one: a list from before."""
        full = self.list_of(lang)
        one = [d for d in full["items"] if d["c"] == "flyer"][:1]
        return {**{k: v for k, v in full.items() if k != "h"}, "count": 1, "items": one, "updated": "2026-11-01T10:00:00Z", **extra}

    def flyers(self, lang: str) -> int:
        n = len([d for d in self.list_of(lang)["items"] if d["c"] == "flyer"])
        self.assertGreater(n, 1)
        return n

    @staticmethod
    def index_path(lang: str) -> str:
        return S["server"].prefix + pre(lang) + "library-index.json"

    def device(self, lang: str, kept: dict | None):
        ctx = new_context(1280, 900, lang=lang, service_workers="allow")
        ctx.add_init_script(COUNTS_SEEN)
        home = open_page(ctx, pre(lang))
        home.wait_for_function(WORKER_READY, timeout=30_000)
        home.wait_for_timeout(1500)                # (the first visit's own keeping of the open tab)
        if kept:
            home.evaluate(KEEP_LIST, [self.index_path(lang), kept])
        return ctx, home

    def counts(self, page, text: str, timeout: int = 30_000) -> list[str]:
        page.wait_for_function("(t) => (document.getElementById('lib-status') || {}).textContent === t", arg=text, timeout=timeout)
        return page.evaluate("window.__counts")

    def slow(self, lang: str, ms: int, **more) -> None:
        S["overrides"].write_text(json.dumps({**more, "delay_ms": {self.index_path(lang): ms}}), encoding="utf-8")

    def test_a_weak_signal_with_this_worker(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx, _ = self.device(lang, self.part(lang))
                try:
                    self.slow(lang, 6800)
                    page = ctx.new_page()
                    page.goto(url(pre(lang) + "documents/?cat=flyer"), wait_until="commit", timeout=60_000)
                    own = Fixture.count_text(lang, self.flyers(lang))
                    seen = self.counts(page, own)
                    self.assertNotIn(Fixture.count_text(lang, 1), seen, "the old list, never")
                    self.assertFalse(page.is_visible("#lib-older"))
                    S["overrides"].unlink()
                    # one copy, the page's own (the worker keeps it behind the answer the page draws)
                    page.wait_for_function(KEPT_ONE, arg=[self.index_path(lang), "?v=" + self.list_of(lang)["h"]], timeout=10_000)
                    ctx.set_offline(True)
                    page.reload(wait_until="commit", timeout=60_000)
                    self.counts(page, own)
                    self.assertFalse(page.is_visible("#lib-older"))
                finally:
                    ctx.close()

    def test_a_weak_signal_with_an_older_worker(self):
        sw = (S["site"] / "sw.js").read_text(encoding="utf-8")
        rule = re.search(r"async function networkFirst\(event\) \{\n.*?\n\}\n", sw, re.S)
        self.assertIsNotNone(rule, "sw.js: networkFirst")
        f = S["tmp"] / "sw-older-list.js"
        f.write_text(sw.replace(rule.group(0), OLDER_RULE), encoding="utf-8")
        older = {"files": {S["server"].prefix + "sw.js": str(f)}}
        S["overrides"].write_text(json.dumps(older), encoding="utf-8")
        ctx, _ = self.device("en", self.part("en"))
        try:
            self.slow("en", 60_000, **older)
            page = ctx.new_page()
            page.goto(url("documents/?cat=flyer"), wait_until="commit", timeout=60_000)
            page.wait_for_function(LIST_ANSWERED, timeout=20_000)      # (the kept old list, after 6 s)
            S["overrides"].write_text(json.dumps(older), encoding="utf-8")                # the signal is back
            seen = self.counts(page, Fixture.count_text("en", self.flyers("en")))
            self.assertNotIn(Fixture.count_text("en", 1), seen, "the old list, never")
        finally:
            ctx.close()

    def test_its_own_list_under_another_address_on_a_signal_that_hangs(self):
        """(third look) An older worker kept it under the plain address; this one waits for the version asked for."""
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx, _ = self.device(lang, self.list_of(lang))
                try:
                    self.slow(lang, 60_000)
                    page = ctx.new_page()
                    page.goto(url(pre(lang) + "documents/?cat=flyer"), wait_until="commit", timeout=60_000)
                    self.counts(page, Fixture.count_text(lang, self.flyers(lang)), timeout=12_000)      # (it was 20 s)
                    self.assertFalse(page.is_visible("#lib-older"))
                finally:
                    ctx.close()
                    S["overrides"].unlink(missing_ok=True)

    def test_a_good_answer_after_an_older_list_was_drawn(self):
        """(third look) It was kept in the cache and the open page stayed with the older list. An older worker whose 6 s are
        0.6 here; its kept list lacks the newest documents, so the cards above the one being read come back."""
        sw = (S["site"] / "sw.js").read_text(encoding="utf-8")
        rule = re.search(r"async function networkFirst\(event\) \{\n.*?\n\}\n", sw, re.S)
        # (sw.js carries sw-core.js reprinted without its comments since round 50: 6000 is written 6e3)
        self.assertEqual((bool(rule), sw.count("const DATA_TIMEOUT = 6e3;")), (True, 1), "sw.js")
        f = S["tmp"] / "sw-older-quick.js"
        f.write_text(sw.replace(rule.group(0), OLDER_RULE).replace("const DATA_TIMEOUT = 6e3;", "const DATA_TIMEOUT = 600;"), encoding="utf-8")
        older = {"files": {S["server"].prefix + "sw.js": str(f)}}
        full = self.list_of("en")
        self.assertGreater(len(full["items"]), 40)
        for width, where in ((1280, "in the list"), (390, "in the list"), (1280, "past it"), (1280, "at the top")):
            with self.subTest(width=width, where=where):
                S["overrides"].write_text(json.dumps(older), encoding="utf-8")
                ctx, _ = self.device("en", {**full, "h": "olderolder", "updated": "2026-11-01T10:00:00Z", "items": full["items"][4:]})
                try:
                    self.slow("en", 9000, **older)
                    page = ctx.new_page()
                    page.set_viewport_size({"width": width, "height": 900})
                    page.goto(url("documents/?sort=new"), wait_until="load", timeout=60_000)
                    page.wait_for_selector("#lib-older", state="visible", timeout=20_000)
                    self.counts(page, Fixture.count_text("en", len(full["items"]) - 4, match=False))
                    before = page.evaluate(READING, where)
                    entries = page.evaluate("history.length")
                    page.wait_for_selector("#lib-older", state="hidden", timeout=25_000)
                    self.counts(page, Fixture.count_text("en", len(full["items"]), match=False))
                    page.wait_for_function(SCROLL_STILL, timeout=10_000)
                    after = page.evaluate("() => window.__reading()")
                    self.assertEqual(after["focus"], before["focus"])
                    self.assertLessEqual(abs(after["top"] - before["top"]), 3, f"{before} → {after}")     # (whole pixels, of a row's height)
                    if where == "at the top":
                        self.assertEqual(after["y"], before["y"])
                        self.assertEqual(page.eval_on_selector("#lib-results .lib-card", "(c) => c.id"), "doc-" + full["items"][0]["id"].replace(":", "-"))
                    self.assertEqual((page.evaluate("location.search"), page.evaluate("history.length")), ("?sort=new", entries))
                    self.assertFalse(page.is_visible("#lib-error"))
                finally:
                    ctx.close()

    def kept_older(self, ctx, without: str):
        """Documents filtered to a source (?src=`without`), its own list out of reach and an older one without those
        documents kept on the device (drawn: nothing) → the page, and what puts the good answer in the caches."""
        full = self.list_of("en")
        home = open_page(ctx, "")
        home.evaluate(KEEP_LIST, [self.index_path("en"), {**full, "h": "olderolder", "updated": "2026-11-01T10:00:00Z",
                                                          "items": [d for d in full["items"] if d["s"] != without]}])
        ctx.route(re.compile(r"/library-index\.json"), lambda route: route.abort())
        page = ctx.new_page()
        page.goto(url("documents/?src=" + without), wait_until="load", timeout=60_000)
        page.wait_for_selector("#lib-older", state="visible", timeout=20_000)
        page.wait_for_selector("#lib-empty", state="visible", timeout=10_000)
        return page, lambda: home.evaluate(KEEP_LIST, [self.index_path("en"), full])

    def test_a_list_drawn_late_under_a_visitor_past_an_empty_one(self):
        """(fourth look) The empty list is hidden (its place 0): they were thrown thousands of pixels away — where the browser
        does not keep what is read in place itself (no scroll anchoring, as in Safari)."""
        mine = [d for d in self.list_of("en")["items"] if d["s"] == "neta"]
        self.assertGreater(len(mine), 12)
        for width, anchoring in ((1280, "none"), (390, "none"), (390, "auto")):
            with self.subTest(width=width, anchoring=anchoring):
                ctx = new_context(width, 900)
                try:
                    page, good = self.kept_older(ctx, "neta")
                    page.evaluate("(v) => { document.documentElement.style.overflowAnchor = document.body.style.overflowAnchor = v; }", anchoring)
                    before = page.evaluate(READING, "past it, empty")
                    good()
                    page.wait_for_selector("#lib-older", state="hidden", timeout=20_000)
                    self.counts(page, Fixture.count_text("en", len(mine)))
                    page.wait_for_function(SCROLL_STILL, timeout=10_000)
                    after = page.evaluate("() => window.__reading()")
                    self.assertGreater(after["y"] - before["y"], 1000, "the list is there now")
                    self.assertLessEqual(abs(after["top"] - before["top"]), 3, f"{before} → {after}")
                finally:
                    ctx.close()

    def test_never_drawn_late_under_a_held_finger_or_button(self):
        """(fourth look) A pan cancels the finger's pointer while it is down, a scroll came after the button's press."""
        for what in ("finger", "button"):
            with self.subTest(what=what):
                ctx = S["browser"].new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                               reduced_motion="reduce", service_workers="block") if what == "finger" else new_context(1280, 900)
                try:
                    ctx.add_init_script("window.__events = []; for (const t of ['pointerdown', 'pointercancel', 'touchend', 'pointerup', 'scroll'])"
                                        " addEventListener(t, () => window.__events.push(t), true);")
                    page, good = self.kept_older(ctx, "neta")
                    page.evaluate("window.__events.length = 0")
                    if what == "finger":
                        cdp = ctx.new_cdp_session(page)
                        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": 195, "y": 600}]})
                        for y in range(580, 280, -20):
                            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": 195, "y": y}]})
                    else:
                        page.mouse.move(8, 450)               # (the page's margin)
                        page.mouse.down()
                        page.mouse.wheel(0, 300)
                    page.wait_for_function("window.__events.includes('scroll')", timeout=10_000)
                    down = page.evaluate("window.__events")
                    self.assertEqual(("pointercancel" in down, "touchend" in down, "pointerup" in down), (what == "finger", False, False), down)
                    good()
                    page.wait_for_timeout(7000)               # (two of its looks)
                    self.assertTrue(page.is_visible("#lib-older"), "drawn under the hand")
                    if what == "finger":
                        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
                    else:
                        page.mouse.up()
                    page.wait_for_selector("#lib-older", state="hidden", timeout=20_000)
                finally:
                    ctx.close()

    def test_offline_with_an_older_list_of_this_kind(self):
        ctx, home = self.device("en", None)
        try:
            page = ctx.new_page()
            page.goto(url("documents/"), wait_until="load", timeout=60_000)
            self.counts(page, Fixture.count_text("en", len(self.list_of("en")["items"]), match=False))
            # (the page's HTML says that count too: its own list is in once the worker has kept it — behind the older one)
            page.wait_for_function(KEPT_ONE, arg=[self.index_path("en"), "?v=" + self.list_of("en")["h"]], timeout=10_000)
            home.evaluate(KEEP_LIST, [self.index_path("en"), self.part("en", h="olderolder")])
            page.wait_for_function(IN_CACHE, arg=url("documents/"), timeout=10_000)
            ctx.set_offline(True)
            page.goto(url("documents/?cat=flyer"), wait_until="commit", timeout=60_000)
            self.counts(page, Fixture.count_text("en", 1))
            self.assertTrue(page.is_visible("#lib-older"), "the page says that the list is an older one")
            self.assertFalse(page.is_visible("#lib-error"))
            ctx.set_offline(False)
            page.click("#lib-older-retry")
            self.counts(page, Fixture.count_text("en", self.flyers("en")))
            self.assertFalse(page.is_visible("#lib-older"))
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
