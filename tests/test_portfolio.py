"""The committee's files on the Documents page (/documents/: the Portfolio's files since round 41, when the Library
and the Portfolio became one page — src/pages/documents.njk, its cards drawn by the docCard macro and, past the first
ones, by src/assets/js/library.js renderCard) and Home's one tile for it — static checks of how a file's picture is
shown, that need no browser (the measured checks — the cards at 390 and 1440px with the pictures loaded — are in
tests/browser/test_r41_documents.py and QA scripts).

  * Decks     — a deck's thumbnail is its first slide, 16:9 (Drive draws it 600×338): it is shown whole (`tf`:
                object-fit: contain, centred, on a blurred copy of itself — the Library's tall-page look), never
                cropped to the card's box — "cover" cut the first and last letters of its title, and kept only its
                middle third in a phone's tall box (the Portfolio's is-slides, round 30). Documents keep the top of
                their first page (cover, top). Home has no tiles of its own: its "More on this site" row links the
                one page.
  * New badge — the "New" badge sits over the thumbnail: the picture painted over it once loaded showed it only while
                the picture was loading or had failed (the Portfolio's lesson): drawn after the pictures, above them.
  * Phones    — below 640px a card is a row (the list view, the phone's default: its thumbnail on the left): the list
                view's rules come after the rules they override, so its smaller type label applies ("PRESENTACIÓN"
                broke mid-word in the Portfolio's 8rem thumbnail at 390px), and the title has no line limit (three
                lines cut the date off a Spanish title).
  * Web       — the committee's PowerPoint decks are fixed copies: each one's card links to its web presentation on
                /orientation/, which stays current ("Present on the web"), matched by the Drive file's OWN title (the
                built pages are checked in tests/test_orientation.py, HubBuild.test_documents_links_the_web_presentations).

    python -m unittest tests.test_portfolio -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))     # nodejs.py

from nodejs import run_js  # noqa: E402


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def rule(css: str, selector: str) -> str:
    """The declarations of every rule written for exactly `selector` (any media query), joined — not the rules
    where it is only the end of a longer selector (".lib-card:hover .lib-title a")."""
    found = re.findall(r"(?:^|(?<=[{};]))[ \t]*" + re.escape(selector) + r"\s*\{([^}]*)\}", css, re.M)
    assert found, f"no rule for {selector}"
    return " ".join(found)


def z(decls: str) -> int:
    return max((int(v) for v in re.findall(r"z-index:\s*(\d+)", decls)), default=0)


def drive(n: int, title: str, kind: str, mime: str, category: str, es: str | None = None, thumb: bool = True) -> dict:
    """A committee Drive file as data/site/drive.json lists it (the fields the Documents page reads)."""
    view = f"https://drive.google.com/file/d/deck{n:02d}/view"
    return {"id": f"drive:deck{n:02d}", "source": "drive", "kind": kind, "category": category, "status": "ok", "title": title,
            "lang": "en", "date": "2026-11-10", "first_seen": "2026-11-10T08:00:00Z", "url": view, "is_new": True,
            "extra": {"mime": mime, "panel": 77, "panel_label": "Panel 77", "path": [category], "view_url": view,
                      **({"thumb_url": f"https://lh3.googleusercontent.com/d/deck{n:02d}=w600"} if thumb else {})},
            "i18n": {"title": {"en": title, "es": es or title}}}


FILES = [
    drive(1, "GVR 101 - deck", "slides", "application/vnd.openxmlformats-officedocument.presentationml.presentation", "slides",
          es="RLV 101 - presentación"),
    drive(2, "Annual report 2027", "document", "application/pdf", "reports", es="Informe anual 2027"),
    drive(3, "A deck no web presentation has", "slides", "application/vnd.google-apps.presentation", "slides"),
]
DECKS = [{"id": "gvr-101", "drive_title": "GVR  101 - deck"}, {"id": "other", "drive_title": "Not on the Drive"}]

DOCS_JS = r"""
const res = {};
for (const lang of ["en", "es"]) {
  const docs = filters.libDocs({ pdfs: { items: [] }, drive: { items: input.files } }, lang, { drive: { pinned_flyers: [] } },
                               { decks: input.decks });
  res[lang] = Object.fromEntries(docs.map((d) => [d.id, { t: d.t, ft: d.ft, tf: d.tf, th: !!d.th, wd: d.wd, n: d.n }]));
  res[lang + ":json"] = Object.fromEntries(JSON.parse(filters.libIndexJson({ pdfs: { items: [] }, drive: { items: input.files } }, lang,
    { drive: { pinned_flyers: [] } }, { decks: input.decks })).items.map((d) => [d.id, { tf: d.tf, wd: d.wd }]));
}
out(res);
"""


class Decks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = None

    def result(self) -> dict:
        if Decks.r is None:
            Decks.r = run_js(self, DOCS_JS, data={"files": FILES, "decks": DECKS})
        return Decks.r

    def test_a_deck_is_shown_whole(self):
        r = self.result()
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                self.assertEqual((r[lang]["drive:deck01"]["ft"], r[lang]["drive:deck01"]["tf"]), ("slides", True))
                self.assertEqual((r[lang]["drive:deck03"]["ft"], r[lang]["drive:deck03"]["tf"]), ("slides", True))
                # a document's first page keeps its top (a Drive picture says nothing of its shape: not tall)
                self.assertEqual((r[lang]["drive:deck02"]["ft"], r[lang]["drive:deck02"]["tf"]), ("pdf", False))
                self.assertTrue(r[lang + ":json"]["drive:deck01"]["tf"], "the page's script draws it whole too")
                self.assertNotIn("tf", r[lang + ":json"]["drive:deck02"])
        # the page and its script draw `tf` the same way: the picture whole on a blurred copy of itself
        page, js = read("src", "pages", "documents.njk"), read("src", "assets", "js", "library.js")
        self.assertIn('{%- if d.th %}{% if d.tf %}<img class="lib-th-blur" src="{{ d.th }}"', page)
        self.assertIn('<img{% if d.tf %} class="lib-th-fit"{% endif %} src="{{ d.th }}"', page)
        self.assertIn("""(th && d.tf ? '<img class="lib-th-blur" src="' + th""", js)
        self.assertIn("""(th ? "<img" + (d.tf ? ' class="lib-th-fit"' : "") + ' src="' + th""", js)
        self.assertIn('tf: !!(thumb && (ft === "slides" || (shape && shape.w > 0 && shape.h / shape.w > TALL_PAGE))),',
                      read("eleventy", "filters", "library.js"))
        css = read("src", "assets", "css", "areas", "library.css")
        whole = rule(css, ".lib-media > .lib-th-fit")
        self.assertIn("object-fit: contain;", whole)
        self.assertIn("object-position: center;", whole)
        # …after the documents' rule, which keeps the top of the first page
        base = rule(css, ".lib-media > img")
        self.assertIn("object-fit: cover;", base)
        self.assertIn("object-position: top;", base)
        self.assertLess(css.index(".lib-media > img {"), css.index(".lib-media > .lib-th-fit {"))

    def test_home_has_no_tiles_of_its_own(self):
        # Home's "Shared by the committee" tiles (a deck shown whole there too) went in the UX review of November 2026:
        # the committee's files have one home — the Documents page since round 41 —, which Home's "More on this site"
        # row links, once (the Library's tile and the Portfolio's became one)
        home = read("src", "pages", "index.njk")
        self.assertNotIn("home-drive-grid", home)
        self.assertIn('{ url: "/documents/", icon: "folder-open", key: "nav.documents", desc: "nav.documents_desc" }', home)
        self.assertNotRegex(home, r'url: "/(library|portfolio)/"')


class NewBadge(unittest.TestCase):
    def test_the_badge_is_over_the_picture(self):
        page, css = read("src", "pages", "documents.njk"), read("src", "assets", "css", "areas", "library.css")
        media = page[page.index('<div class="lib-media">'):]
        media = media[:media.index('<div class="lib-body">')]
        badge = media.index('<span class="badge-new lib-new">')
        self.assertGreater(badge, media.rindex("<img"), "drawn after the pictures")
        js = read("src", "assets", "js", "library.js")
        self.assertGreater(js.index("""'<span class="badge-new lib-new">'"""), js.index("""'<img class="lib-th-blur" src="""))
        self.assertGreater(z(rule(css, ".lib-new")), z(rule(css, ".lib-media > img")), "above the picture")
        self.assertIn("position: absolute;", rule(css, ".lib-new"))


class Phones(unittest.TestCase):
    """Below 640px a document card is a row (the list view, the phone's default: library.js deviceView, and the page's
    own one-line script before the cards paint): the thumbnail on the left, the title, date and buttons beside it."""

    def setUp(self):
        self.page, self.css = read("src", "pages", "documents.njk"), read("src", "assets", "css", "areas", "library.css")

    def test_the_phone_rules_come_after_the_rules_they_override(self):
        # Same layer, same weight: the later rule wins. Written before the base rules, the list view's type label
        # would never apply — the label kept its card size in the narrow thumbnail and "PRESENTACIÓN" broke mid-word.
        css = self.css
        for sel, base in ((".lib-card", ".lib-card"), (".lib-media", ".lib-media"), (".lib-sheet-ft", ".lib-sheet-ft"),
                          (".lib-new", ".lib-new"), (".lib-title", ".lib-title")):
            with self.subTest(sel=sel):
                self.assertLess(re.search(r"^" + re.escape(base) + r" \{", css, re.M).start(),
                                css.index('.lib-results[data-view="list"] ' + sel + " {"))
        self.assertIn("flex-direction: row;", rule(css, '.lib-results[data-view="list"] .lib-card'))
        # the list's label: smaller than the card's, and kept inside the thumbnail

        def value(decls: str, prop: str) -> float:
            return float(re.search(prop + r":\s*([\d.]+)r?em", decls).group(1))

        self.assertLess(value(rule(css, '.lib-results[data-view="list"] .lib-sheet-ft'), "font-size"),
                        value(rule(css, ".lib-sheet-ft"), "font-size"))
        self.assertIn("aspect-ratio: auto;", rule(css, '.lib-results[data-view="list"] .lib-media'))
        # a phone opens on the list (before the cards paint, and in the script)
        self.assertIn('v=v||(innerWidth<640?"list":"grid")', self.page)
        self.assertIn('function deviceView() { return window.innerWidth < 640 ? "list" : "grid"; }',
                      read("src", "assets", "js", "library.js"))

    def test_the_whole_title_on_a_phone(self):
        # In the row's narrow column three lines cut most titles before the words that tell them apart (the date of the
        # AA Grapevine letter's Spanish title at 390px, "Workshop" / "Meeting" of the decks at 320px): no line limit
        # anywhere — the card grows.
        self.assertIn('<h3 class="lib-title"', self.page)
        for sel in (".lib-title", '.lib-results[data-view="list"] .lib-title'):
            with self.subTest(sel=sel):
                self.assertNotIn("line-clamp", rule(self.css, sel))
        self.assertNotRegex(self.page[self.page.index("{% macro docCard"):self.page.index("{%- endmacro %}")], r"line-clamp")


class WebPresentations(unittest.TestCase):
    def test_matched_by_the_drive_files_own_title(self):
        # as /orientation/ finds a deck's PowerPoint copy: the Drive file's own title (spaces evened) is the deck's
        # drive_title — never the card's title, which on /es/ is a translation and would match no deck
        r = Decks.r if Decks.r is not None else run_js(self, DOCS_JS, data={"files": FILES, "decks": DECKS})
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                self.assertEqual(r[lang]["drive:deck01"]["wd"], "gvr-101")
                self.assertEqual(r[lang + ":json"]["drive:deck01"]["wd"], "gvr-101")
                self.assertEqual((r[lang]["drive:deck03"]["wd"], r[lang]["drive:deck02"]["wd"]), ("", ""))
        self.assertEqual(r["es"]["drive:deck01"]["t"], "RLV 101 - presentación", "the card says the Spanish title")
        lib = read("eleventy", "filters", "library.js")
        self.assertIn('wd: (isDrive && more && more.decks.get(squish(item.title || ""))) || "",', lib)
        # the page's card and the script's: "Present on the web" to /orientation/?present=<id>, in the page's language
        self.assertIn('href="{{ o.present }}?present={{ d.wd }}"', read("src", "pages", "documents.njk"))
        self.assertIn('{%- set cardOpts = { multiPanel: multiPanel, present: "/orientation/" | lurl(lang) } -%}',
                      read("src", "pages", "documents.njk"))
        # (round 50) a secondary button — thirteen filled primary ones pulled the eye off the documents —, the "fixed copy"
        # note its title
        self.assertIn("""'<a class="btn-secondary btn-sm lib-web-btn" href="' + esc(kit.href(CFG.present)) + "?present=" + encodeURIComponent(d.wd)""",
                      read("src", "assets", "js", "library.js"))


if __name__ == "__main__":
    unittest.main()
