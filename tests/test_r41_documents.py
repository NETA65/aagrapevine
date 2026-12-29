"""Round 41 — Documents (/documents/ + /es/documents/, Committee › Documents): the Library (/library/) and the committee's
Portfolio (/portfolio/) in ONE page (owner, December 1, 2026: "merge the library and portfolio into one Documents page
… under committee … make sure it allows filtering extensively"). The page src/pages/documents.njk, its list
eleventy/filters/library.js (libraryDocs: the crawled PDFs + EXACTLY the Drive files the Portfolio listed —
committee.js isDocItem), its JSON /library-index.json (library-index.11ty.js), its script src/assets/js/library.js,
the two forwarding pages library-redirect.njk and portfolio-redirect.njk — offline checks.
tests/browser/test_r41_documents.py does the same in a real browser.

  * Union       — the day's data (data/site, config/site.yml's pinned flyers, config/presentations) and the made-up
                  files below: every document the Library listed (every live crawled PDF; the committee's documents,
                  decks and forms) and every file the Portfolio listed (committee.js documentTabs: the flyers' pictures
                  too) — each exactly once, in both languages, and nothing else (never a closed sign-up form); /gvr/'s
                  kit counts (libDocs without the page's extras) the same as the page's. (The union on the day's data is
                  in DATA_TESTS — a new kind of Drive file could set the two old rules apart —; on the made-up files
                  and the kits: gated.)
  * Vocabulary  — made-up Drive files: one word per type (the Library's keys win: flyers / volantes → flyer, minutes →
                  notes, any Google Form → forms wherever it sits, a folder the site has no word for → folder-<slug>
                  named by the folder itself, a loose file and the "Otros" folder → other, an album's picture and a
                  closed form never); the Format facet (a .docx is a doc — never a form, the latent bug —, image,
                  video, slides, form, pdf, file); the Panel facet (two panels); "Added <date>" for a file with no date
                  of its own; the Portfolio's preview and download rules (none for a form; no export=download of a
                  Google-native file); the JSON's fields (pin, wd, pn, ad, ft) and its cats and panels in both languages.
  * Search      — the site search keeps ONE entry per file: a picture flyer its flyer entry, a PDF flyer its document
                  entry, never both; a flyer of nothing listed opens /documents/?cat=flyer.
  * FormatWords (round 41 review) — a document entry that is no PDF carries its format in both languages among its
                  search words (library.ft.<ft>: "Slides Diapositivas"), so "slides" and "diapositivas" find a deck on
                  /search/ and /es/search/ (the page's own index, kit.siteIndex) though its type reads
                  "Presentations"; the card's title and type as before, never "PDF" on a PDF.
  * CommitteeTitles (round 41 review; content: overrides.yml) — the committee files' Spanish titles the machine had
                  damaged ("Bienvenidos al grupo 77 - Nuevo GVRs y RLVs", "921 w pionero Pkwy" …) written by hand, as
                  the sync's Overrides finds them, a deck's in the words of its own card.
  * SyncKeepsTheFixes (round 41 review) — the bot's data commit never names overrides.yml; a push of it starts the sync.
  * Menus       — Documents under Committee in the Portfolio's place (nav.js, the sub-nav: current on the page, called
                  once right after the hero); no top-level Library; the old Portfolio tab's words gone. Round 41 review:
                  the Spanish words keep the committee's files apart from the magazines' documents (", y los archivos
                  del comité" — never "La Viña y Grapevine y los archivos"), on the page too.
  * Stubs       — /library/ and /portfolio/ (+ /es/): forward to /documents/ keeping the ?query and the #anchor (JS and
                  the link), meta refresh, canonical to /documents/ and its link previews (round 43; until then noindex),
                  never in the sitemap; the old
                  documents-redirect.njk is gone (/documents/ is the page).
  * ThePage     — the page built on made-up files (ONLY documents., library-index, the stubs, the sitemap — the clock
                  stopped on November 20, 2026), both languages: the hero (Browse documents and — round 41 review,
                  only beside other documents — "Committee files", ?src=neta#lib-all; three numbers; the pinned
                  flyers' card linking ?cat=flyer, its pictures opening the ONE preview dialog), the facets (Format;
                  Panel once two panels; Only new; no Type chip reading as a Format chip: the decks' Presentations /
                  Slides), the cards (Sign up — no preview, no download — for a form; Present
                  on the web; Pinned; Added; the panel), the member how-to #how-docs, every id once.
  * Script      — library.js on that very page (tests/fakedom.py): the cards it draws are the page's own (renderCard ↔
                  the docCard macro); filters with faceted counts, Only new; the pinned flyers first whenever the list
                  shows flyers only (default order, no search); the address written, read back and followed on Back
                  (popstate); the old words and anchors (?cat=flyers, ?cat=volantes, ?cat=gvr, #docs-<type>,
                  #docs-h-<type>, #docs-folder-otros, #doc-list, #how-docs; an anchor the page has left alone); the
                  reports collection's empty state pointing at the member how-to. Round 41 review: an undated file's
                  "Added <date>" the same after a redraw; a value with no word dropped (address too), a known one with
                  no document named ("Nothing in … yet", the how-to for a committee type, its summary focused); a
                  filter group with nothing to show hidden; a Ctrl/Shift-click on the hero's flyer left to the link;
                  "Browse documents" in place (no #lib-main kept); the phones' "Show N documents"; #lib-all (the
                  committee's list without JavaScript: "Committee files", the agendas link) brings the list into view.
  * DeckInTheList (round 41 review) — a deck's column in the list view takes what the card can spare beside the text
                  (up to 8rem), the slide across its width.
  * ThePage (round 41 review) — without JavaScript: the controls that need it data-js-only, every committee file in
                  the <noscript> by type (#lib-all); /meetings/' agendas link → ?col=reports#lib-all (?src=neta with no
                  committee file).
  * NoOldLinks  — no code (src/, eleventy/, scripts/) links /library/, /portfolio/ or a #docs- anchor (a template
                  literal's `${…}/library/` too; gated); and the whole built site — the day's data and the committee's
                  files too, so left to the Code check (scripts/ops/gate_tests.py DATA_TESTS) — has no link to them
                  but the two forwarding pages' own: in no page (an attribute, JSON-LD, a script's string) and in no
                  other text file it writes (round 41 review: the feeds, llms.txt, the sitemap, the search indexes,
                  sw.js, the manifest, the calendars — each read), and the sitemap, llms.txt and the search index
                  list /documents/.
  * Guides (round 41 review; documentation: scripts/ops/gate_tests.py CONTENT_TESTS) — no guide (README, how-to/,
                  docs/) puts the committee's Drive files on Home (no "home tiles", no "Shared by the committee" but in
                  the story of its going); the README's *More on this site* and every list of the committee tabs name
                  what index.njk's moreLinks and committeeNav make.

    python -m unittest tests.test_r41_documents -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import html
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fakedom import PAGE_JS  # noqa: E402
from nodejs import ROOT, run_js  # noqa: E402

NOW = "2026-11-20T18:00:00Z"          # the made-up page's clock: "new this month" = November 2026
PREFIX = "/aagrapevine/"


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def words(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<svg.*?</svg>", " ", fragment, flags=re.S)))).strip()


STRINGS: dict = {}
for _f in ("library.json", "committee.json", "common.json", "orientation.json"):
    STRINGS.update(json.loads(read("src", "_i18n", _f)))


def s(key: str, lang: str) -> str:
    return STRINGS[key][lang]


# ----------------------------------------------------------------------------------------------- made-up files
def drive(fid: str, title: str, kind: str, mime: str, category: str, *, date: str | None = "2026-11-10", path=None,
          es: str | None = None, panel: int = 77, label: str = "Panel 77 (2027–2028)", new: bool = False, **extra) -> dict:
    """A committee Drive file as data/site/drive.json lists it (the fields the Documents page reads)."""
    view = f"https://drive.google.com/file/d/{fid}/view"
    ex = {"mime": mime, "panel": panel, "panel_label": label, "path": [category] if path is None else path, "view_url": view,
          "preview_url": f"https://drive.google.com/file/d/{fid}/preview",
          "download_url": f"https://drive.google.com/uc?export=download&id={fid}",
          "thumb_url": f"https://lh3.googleusercontent.com/d/{fid}=w600", "name": title}
    ex.update(extra)
    return {"id": "drive:" + fid, "source": "drive", "kind": kind, "category": category, "status": "ok", "title": title,
            "lang": "en", "date": date, "first_seen": "2026-11-02T08:00:00Z", "url": ex["view_url"], "is_new": new,
            "extra": ex, "i18n": {"title": {"en": title, "es": es or title}}}


def crawled(n: int, title: str, es: str, host: str, category: str, tags: list, date: str, lang: str, *, kits=None,
            new: bool = False) -> dict:
    """A document found on aagrapevine.org / aalavina.org, as data/site/pdfs.json lists it."""
    url = f"https://{host}/sites/default/files/{date[:7]}/test-doc-{n}.pdf"
    ex = {"host": host, "file_url": url, "filename": f"test-doc-{n}.pdf", "size_bytes": 120_000, "pages": 2,
          "referrers": [{"url": f"https://{host}/test-resources", "title": "Test resources"}], "upload_month": date[:7],
          "link_texts": [], "event_date": None, "doc_lang": lang, "external": False, "orphan": False}
    if kits:
        ex["kits"] = kits
    return {"id": f"pdf:{n:012x}", "source": "crawl", "kind": "pdf", "url": url, "title": title, "summary": "", "lang": lang,
            "date": date, "first_seen": date + "T10:00:00Z", "tags": tags, "category": category, "status": "ok",
            "is_new": new, "extra": ex, "i18n": {"title": {"en": es if lang == "es" else title, "es": es}}}


IMG, PDF, PPTX = "image/png", "application/pdf", "application/vnd.openxmlformats-officedocument.presentationml.presentation"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
GFORM, GDOC, GSLIDES = "application/vnd.google-apps.form", "application/vnd.google-apps.document", "application/vnd.google-apps.presentation"
FORM_URL = "https://docs.google.com/forms/d/e/1FAIpQLtestform/viewform"

PINS = ["guest speaker series *[-–—] *flyer", "our online meetings *[-–—] *flyer", "^grapevine meeting *[-–—] *flyer",
        "^committee meeting *[-–—] *flyer"]
DRIVE = [
    # the flyers: four pinned (NOT the newest), two others; one in the Spanish folder word
    drive("flyer1", "2027 Guest Speaker Series - flyer", "photo", IMG, "flyers", date="2026-11-03", es="Ciclo de oradores 2027 - volante"),
    drive("flyer2", "Our online meetings - flyer", "photo", IMG, "flyers", date="2026-11-04"),
    drive("flyer3", "Grapevine Meeting - flyer", "photo", IMG, "flyers", date="2026-11-05"),
    drive("flyer4", "Committee Meeting - flyer", "photo", IMG, "flyers", date="2026-11-06"),
    drive("flyer5", "Writing Workshop Tyler - flyer", "photo", IMG, "flyers", date="2026-11-18", new=True),
    drive("flyer6", "Taller de escritura - volante", "photo", IMG, "volantes", date="2026-11-17", path=["volantes"]),
    # reports, notes, a deck with its web presentation, a Google Form (in reports: it is a form), a closed one
    drive("report1", "Annual report 2027", "document", PDF, "reports", date="2026-11-15", es="Informe anual 2027", new=True),
    drive("docx1", "Treasurer report (Word)", "document", DOCX, "reports", date="2026-11-14"),
    drive("notes1", "Committee minutes October", "document", GDOC, "minutes", date="2026-11-12", path=["minutes"],
          download_url="https://drive.google.com/uc?export=download&id=notes1"),
    drive("deck1", "GVR 101 - deck", "slides", PPTX, "slides", date="2026-11-11", es="RLV 101 - presentación"),
    drive("form1", "Booth volunteers sign-up", "form", GFORM, "reports", date="2026-11-16", view_url=FORM_URL,
          preview_url=FORM_URL + "?embedded=true", download_url=""),
    drive("form2", "Old sign-up (closed)", "form", GFORM, "forms", date="2026-11-16", form_closed=True,
          view_url="https://docs.google.com/forms/d/e/closed/viewform"),
    # a folder the site has no word for, the "Otros" folder, a loose file with no date of its own, a video
    drive("budget1", "Budget 2027", "document", PDF, "other", date="2026-11-08", path=["Budget Reports"]),
    drive("otros1", "Lista de contactos", "document", PDF, "other", date="2026-11-07", path=["Otros"]),
    drive("loose1", "Loose file", "document", PDF, "other", date=None, path=[]),
    drive("video1", "Assembly report video", "video_file", "video/mp4", "reports", date="2026-11-09"),
    # the next panel's report (two panels: the Panel facet), an album's picture (never a document)
    drive("p78doc", "Panel 78 hand-over", "document", PDF, "reports", date="2026-11-13", panel=78, label="Panel 78 (2029–2030)"),
    drive("album1", "Spring Assembly photo", "photo", "image/jpeg", "photos", date="2026-11-19"),
]
PDFS = [
    crawled(1, "GV News Test", "Noticias GV de prueba", "www.aagrapevine.org", "gvr", ["news"], "2026-11-13", "en", new=True),
    crawled(2, "Tarjeta de prueba", "Tarjeta de prueba", "www.aalavina.org", "rlv", ["postcard"], "2025-06-01", "es"),
    crawled(3, "Test Catalog", "Catálogo de prueba", "www.aagrapevine.org", "catalog", [], "2024-03-01", "en"),
]
DECKS = [{"id": "gvr-101", "drive_title": "GVR 101 - deck"}]
LISTED = sorted({d["id"] for d in DRIVE} - {"drive:form2", "drive:album1"}) + [p["id"] for p in PDFS]


# =========================================================================== Union — the day's data (and made-up files)
# input null: the day's data (data/site, config/site.yml, config/presentations); else the made-up files
UNION_JS = r"""
let D, site, presentations;
if (input) {
  D = { pdfs: { items: input.pdfs }, drive: { items: input.drive } };
  site = { drive: { pinned_flyers: input.pins } };
  presentations = { decks: input.decks };
} else {
  const db = (await imp("src/_data/db.js")).default;
  D = typeof db === "function" ? await db() : db;
  site = (await imp("src/_data/site.js")).default();
  presentations = (await imp("src/_data/presentations.js")).default();
}
const C = await imp("eleventy/filters/committee.js");
const pins = site?.drive?.pinned_flyers || [];
const res = {};
for (const lang of ["en", "es"]) {
  const docs = filters.libDocs(D, lang, site, presentations);
  // the Library before round 41: every live crawled PDF; the committee's documents, decks and forms, never a picture,
  // a video, an album's or a bulletin's file, or a closed form
  const SKIPK = new Set(["photo", "video_file", "event", "announcement"]), SKIPC = new Set(["photos", "fotos", "announcements", "anuncios"]);
  const lib = [];
  for (const it of D.pdfs?.items || []) if (it && it.status !== "gone") lib.push(it.id);
  for (const it of D.drive?.items || []) {
    if (!it || it.status === "gone" || SKIPK.has(it.kind) || SKIPC.has(String(it.category || "").toLowerCase())) continue;
    if (it.extra && (it.extra.is_image || it.extra.is_video || it.extra.form_closed === true)) continue;
    lib.push(it.id);
  }
  // the Portfolio before round 41: every tab's files
  const port = C.documentTabs(D.drive?.items || [], lang, pins).tabs.flatMap((tb) => tb.items.map((d) => d.id));
  const closed = (D.drive?.items || []).filter((it) => it?.extra?.form_closed === true).map((it) => it.id);
  const kits = (list) => filters.libCollections(list, lang).filter((c) => /-kit$/.test(c.key)).map((c) => [c.key, c.count]);
  res[lang] = { ids: docs.map((d) => d.id), lib, port, closed, kitsPage: kits(docs), kitsGvr: kits(filters.libDocs(D, lang)),
                pins: docs.filter((d) => d.pin).map((d) => [d.id, d.pin]) };
}
out(res);
"""


class Union(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = None

    def result(self) -> dict:
        if Union.r is None:
            Union.r = run_js(self, UNION_JS, timeout=300)
        return Union.r

    def test_every_card_of_both_pages_once_and_nothing_else(self):
        # (the day's data — a kind of Drive file the sync never had before could set the two old rules apart: so
        # scripts/ops/gate_tests.py DATA_TESTS; the same check on the made-up files is the next test, in the gate)
        self.check_union("the day's data", self.result())

    def test_the_same_on_made_up_files(self):
        made_up = run_js(self, UNION_JS, data={"pdfs": PDFS, "drive": DRIVE, "pins": PINS, "decks": DECKS})
        self.check_union("made-up files", made_up)
        # (the made-up files: the Portfolio had the closed form, the Library none of the pictures — each is judged)
        self.assertIn("drive:form2", made_up["en"]["port"])
        self.assertNotIn("drive:flyer1", made_up["en"]["lib"])
        self.assertEqual(sorted(made_up["en"]["ids"]), sorted(LISTED))

    def check_union(self, name: str, r: dict) -> None:
        for lang in ("en", "es"):
            with self.subTest(data=name, lang=lang):
                got = r[lang]["ids"]
                self.assertEqual(len(got), len(set(got)), "each document once")
                want = (set(r[lang]["lib"]) | set(r[lang]["port"])) - set(r[lang]["closed"])
                self.assertEqual(sorted(set(got) - want), [], "nothing the two pages did not list")
                self.assertEqual(sorted(want - set(got)), [], "every card of the Library and of the Portfolio")
        self.assertEqual(sorted(r["en"]["ids"]), sorted(r["es"]["ids"]), "the same documents in both languages")

    def test_the_kits_count_the_same_and_pins_are_places(self):
        r = self.result()
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                self.assertEqual(r[lang]["kitsPage"], r[lang]["kitsGvr"], "/gvr/'s kit counts (no Drive file is in a kit)")
                # (how many: as many as config/site.yml's patterns find — the committee's to say, so not judged here)
                places = sorted(p for _, p in r[lang]["pins"])
                self.assertEqual(places, list(range(1, len(places) + 1)), "the pinned flyers' places: 1, 2, 3 …")


# =========================================================================== Vocabulary — made-up files, the filters
VOCAB_JS = r"""
const res = {};
const db = { pdfs: { items: input.pdfs }, drive: { items: input.drive } };
const site = { drive: { pinned_flyers: input.pins } }, pres = { decks: input.decks };
for (const lang of ["en", "es"]) {
  const docs = filters.libDocs(db, lang, site, pres);
  res[lang] = Object.fromEntries(docs.map((d) => [d.id, { c: d.c, cn: d.cn, ft: d.ft, pv: d.pv, dl: d.dl, ad: d.ad, pn: d.pn,
    panel: d.panel, pin: d.pin, wd: d.wd, d: d.d, t: d.t }]));
  res[lang + ":order"] = docs.map((d) => d.id);
  const f = filters.libFacets(docs, lang);
  res[lang + ":facets"] = Object.fromEntries(["src", "cat", "fmt", "lang", "year", "panel"].map((k) => [k, f[k].map((x) => [x.key, x.label, x.count, x.icon || ""])]));
  res[lang + ":nw"] = f.nw;
  const ix = JSON.parse(filters.libIndexJson(db, lang, site, pres));
  res[lang + ":json"] = { cats: ix.cats, panels: ix.panels, count: ix.count, items: Object.fromEntries(ix.items.map((d) => [d.id, d])) };
}
// the format of a file (fileFormat) and /gvr/'s list (no extras: no pin, no wd)
const L = await imp("eleventy/filters/library.js");
res.formats = input.formats.map(([k, m, u]) => L.fileFormat(k, m, u));
res.plain = filters.libDocs(db, "en").filter((d) => d.pin || d.wd).map((d) => d.id);
out(res);
"""
FORMATS = [["document", DOCX, ""], ["form", GFORM, ""], ["document", "application/vnd.google-apps.form", ""],
           ["document", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", ""], ["document", GDOC, ""],
           ["photo", IMG, ""], ["video_file", "video/mp4", ""], ["slides", PPTX, ""], ["document", "", "https://x.test/a.pdf"],
           ["pdf", "", ""], ["document", "application/rtf", ""], ["document", "application/zip", ""]]


class Vocabulary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = None

    def setUp(self):
        if Vocabulary.r is None:
            Vocabulary.r = run_js(self, VOCAB_JS, data={"pdfs": PDFS, "drive": DRIVE, "pins": PINS, "decks": DECKS,
                                                        "formats": FORMATS})
        self.r = Vocabulary.r

    def test_the_documents_listed(self):
        for lang in ("en", "es"):
            self.assertEqual(sorted(self.r[lang]), sorted(LISTED), "never an album's picture or a closed form")

    def test_one_word_per_type(self):
        for lang in ("en", "es"):
            d = self.r[lang]
            with self.subTest(lang=lang):
                self.assertEqual({k: d["drive:" + k]["c"] for k in ("flyer1", "flyer6", "report1", "docx1", "notes1", "deck1", "form1",
                                                                   "budget1", "otros1", "loose1", "video1", "p78doc")},
                                 {"flyer1": "flyer", "flyer6": "flyer", "report1": "reports", "docx1": "reports", "notes1": "notes",
                                  "deck1": "slides", "form1": "forms", "budget1": "folder-budget-reports", "otros1": "other",
                                  "loose1": "other", "video1": "reports", "p78doc": "reports"})
                self.assertEqual(d["drive:budget1"]["cn"], "Budget Reports", "named by the folder itself")
                cats = {k: (label, n, icon) for k, label, n, icon in self.r[lang + ":facets"]["cat"]}
                self.assertEqual(cats["folder-budget-reports"], ("Budget Reports", 1, "folder"))
                self.assertEqual(cats["forms"][0], s("library.cat.forms", lang))
                self.assertEqual(cats["flyer"][:2], (s("library.cat.flyer", lang), 6))
                self.assertEqual(list(cats)[-1], "other", "Other last")
                self.assertEqual(self.r[lang + ":json"]["cats"]["folder-budget-reports"], "Budget Reports")
                self.assertEqual(self.r[lang + ":json"]["cats"]["forms"], s("library.cat.forms", lang))

    def test_formats_and_the_docx_is_no_form(self):
        self.assertEqual(self.r["formats"], ["doc", "form", "form", "file", "doc", "image", "video", "slides", "pdf", "pdf",
                                             "doc", "file"])
        for lang in ("en", "es"):
            d, fmt = self.r[lang], self.r[lang + ":facets"]["fmt"]
            with self.subTest(lang=lang):
                self.assertEqual(d["drive:docx1"]["ft"], "doc", "a .docx (openxmlformats) is no Google Form")
                self.assertEqual([k for k, *_ in fmt], ["pdf", "doc", "slides", "form", "image", "video"], "in FORMATS' order")
                self.assertEqual(dict((k, n) for k, _, n, _ in fmt),
                                 {"pdf": 8, "doc": 2, "slides": 1, "form": 1, "image": 6, "video": 1})
                self.assertEqual(dict((k, label) for k, label, _, _ in fmt)["image"], s("library.ft.image", lang))

    def test_panels_added_dates_previews_and_downloads(self):
        for lang in ("en", "es"):
            d, js = self.r[lang], self.r[lang + ":json"]
            with self.subTest(lang=lang):
                self.assertEqual([k for k, *_ in self.r[lang + ":facets"]["panel"]], ["78", "77"], "newest panel first")
                self.assertEqual(js["panels"], {"77": "Panel 77 (2027–2028)", "78": "Panel 78 (2029–2030)"})
                self.assertEqual((js["items"]["drive:p78doc"]["pn"], js["items"]["drive:report1"]["pn"]), (78, 77))
                self.assertNotIn("pn", js["items"][PDFS[0]["id"]], "a crawled document has no panel")
                # a file with no date of its own: the day it was added ("Added …"), the others their own date
                self.assertEqual((d["drive:loose1"]["ad"], d["drive:loose1"]["d"]), (True, "2026-11-02"))
                self.assertEqual(js["items"]["drive:loose1"].get("ad"), 1)
                self.assertNotIn("ad", js["items"]["drive:report1"])
                # a Google Form: no preview, no download (one button, "Sign up": the page)
                self.assertEqual((d["drive:form1"]["ft"], d["drive:form1"]["pv"], d["drive:form1"]["dl"]), ("form", "", ""))
                # Drive's own viewer for the rest — pictures and videos too
                for k in ("flyer1", "report1", "video1", "deck1"):
                    self.assertEqual(d["drive:" + k]["pv"], f"https://drive.google.com/file/d/{k}/preview", k)
                # no uc?export=download of a native Google file (it does not work for those)
                self.assertEqual(d["drive:notes1"]["dl"], "")
                self.assertEqual(d["drive:report1"]["dl"], "https://drive.google.com/uc?export=download&id=report1")
                # "Only new": the files marked new
                self.assertEqual(self.r[lang + ":nw"], 3)

    def test_pins_and_web_presentations_in_the_json(self):
        for lang in ("en", "es"):
            js = self.r[lang + ":json"]["items"]
            with self.subTest(lang=lang):
                self.assertEqual({k: v["pin"] for k, v in js.items() if "pin" in v},
                                 {"drive:flyer1": 1, "drive:flyer2": 2, "drive:flyer3": 3, "drive:flyer4": 4})
                self.assertEqual({k: v["wd"] for k, v in js.items() if "wd" in v}, {"drive:deck1": "gvr-101"})
                self.assertEqual((js["drive:flyer1"]["ft"], js["drive:form1"]["ft"], js["drive:video1"]["ft"]), ("image", "form", "video"))
        self.assertEqual(self.r["es"]["drive:deck1"]["t"], "RLV 101 - presentación", "the card's title in Spanish; matched by its own")
        self.assertEqual(self.r["plain"], [], "/gvr/'s list (no extras) knows no pins and no decks")

    def test_newest_first(self):
        order = self.r["en:order"]
        self.assertEqual(order[0], "drive:flyer5", "the newest (November 18)")
        self.assertEqual(order[-1], PDFS[2]["id"], "the oldest dated last")


# =========================================================================== Search — one entry per file
class Search(unittest.TestCase):
    def test_one_entry_per_file(self):
        import test_r37_search as R37
        r = R37.built(self)
        fx = R37.fixture()
        drive_ids = [it["id"] for it in fx["db"]["drive"]["items"]]
        for lang in ("en", "es"):
            idx = r["index"][lang]
            with self.subTest(lang=lang):
                for i in drive_ids:
                    both = [e["id"] for e in idx if e["id"] in (i, "flyer:" + i)]
                    self.assertLessEqual(len(both), 1, f"{i}: {both}")
                pics = [it["id"] for it in fx["db"]["drive"]["items"] if it.get("kind") == "photo" and it.get("category") == "flyers"]
                self.assertTrue(pics)
                for i in pics:
                    self.assertEqual([e["id"] for e in idx if e["id"] in (i, "flyer:" + i)], ["flyer:" + i], "a picture: its flyer entry")
                self.assertTrue([e for e in idx if e["id"] == "drive:flyerpdf000001"], "a PDF flyer: its document entry")
                loose = [e for e in idx if e["id"] == "flyer:drive:flyerloose00001"][0]
                self.assertEqual(loose["u"], ("/es" if lang == "es" else "") + "/documents/?cat=flyer")

    def test_the_page_is_found_by_the_old_names_too(self):
        # one page entry, Documents, whose words keep the two old pages' names (search.kw.documents)
        import test_r37_search as R37
        r = R37.built(self)
        for lang, pre in (("en", ""), ("es", "/es")):
            idx = r["index"][lang]
            with self.subTest(lang=lang):
                self.assertEqual([e["id"] for e in idx if e["id"] in ("page:library", "page:portfolio")], [])
                page = [e for e in idx if e["id"] == "page:documents"]
                self.assertEqual(len(page), 1)
                self.assertEqual((page[0]["u"], page[0]["t"]), (pre + "/documents/", s("nav.documents", lang)))
                found = set(page[0]["x"].split())
                self.assertLessEqual({"library", "biblioteca", "portfolio", "portafolio", "documents", "documentos"}, found)


# The made-up files' site search (the build's filter in both languages) and the /search/ page's own index of it
# (search.js kit.siteIndex): { index: {lang: entries}, hits: {"<lang>:<words>": [document ids found]} }
FORMAT_SEARCH_JS = PAGE_JS + r"""
const nav = (await imp("src/_data/nav.js")).default;
const db = { pdfs: { items: input.pdfs }, drive: { items: input.drive } };
const site = { drive: { pinned_flyers: input.pins } };
const index = {}, hits = {};
for (const lang of ["en", "es"]) index[lang] = JSON.parse(filters.searchIndexJson(db, nav, lang, site, { decks: input.decks })).items;
const p = page({ url: "https://example.test/aagrapevine/search/", globals: { SITE: { lang: "en", base: "/aagrapevine/" } },
                 scripts: ["node_modules/minisearch/dist/umd/index.js", "src/assets/js/app.js"] });
vm.runInContext(fs.readFileSync("src/assets/js/search.js", "utf8"), p.win, { filename: "search.js" });
const K = p.win.GV.searchKit;
for (const lang of ["en", "es"]) {
  const ms = K.siteIndex(index[lang]);
  for (const q of input.queries) hits[lang + ":" + q] = K.search(ms, q).hits.map((h) => index[lang][h.id].id).filter((id) => /^(drive|pdf):/.test(id));
}
out({ index, hits });
"""


class FormatWords(unittest.TestCase):
    """Round 41 review: the decks' type reads "Presentations" / "Presentaciones" since round 41 (library.cat.slides),
    so a document's search words (`x` of its /search-index.json entry) carry its format in both languages — the
    Documents page's Format chip, library.ft.<ft>: "Slides Diapositivas", "Form Formulario", "Doc", "File Archivo" —
    and "slides" and "diapositivas" find the committee's decks on both language pages (13 decks on the day's data:
    none before this fix). Never a PDF's "PDF" (every document would be found), and the card shows the same as before
    (its `t` and `s`: the type, not the format)."""

    @classmethod
    def setUpClass(cls):
        cls.r = None

    def setUp(self):
        import test_r37_search as R37
        R37.need_minisearch(self)
        if FormatWords.r is None:
            FormatWords.r = run_js(self, FORMAT_SEARCH_JS, data={"pdfs": PDFS, "drive": DRIVE, "pins": PINS, "decks": DECKS,
                                                                 "queries": ["slides", "diapositivas", "formulario", "form"]})
        self.r = FormatWords.r

    def entry(self, lang: str, ident: str) -> dict:
        found = [e for e in self.r["index"][lang] if e["id"] == ident]
        self.assertEqual(len(found), 1, ident)
        return found[0]

    def test_slides_and_diapositivas_find_the_deck_on_both_pages(self):
        for lang in ("en", "es"):
            for q in ("slides", "diapositivas"):
                with self.subTest(lang=lang, q=q):
                    self.assertEqual(self.r["hits"][f"{lang}:{q}"], ["drive:deck1"], "the deck, and no other document")
            with self.subTest(lang=lang, q="form"):
                self.assertIn("drive:form1", self.r["hits"][f"{lang}:formulario"])
                self.assertIn("drive:form1", self.r["hits"][f"{lang}:form"])

    def test_the_words_are_the_format_chips_in_both_languages(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                deck, form, docx = (self.entry(lang, "drive:" + k) for k in ("deck1", "form1", "docx1"))
                for e, ft in ((deck, "slides"), (form, "form"), (docx, "doc")):
                    words = e["x"].split()
                    for w in {s(f"library.ft.{ft}", "en"), s(f"library.ft.{ft}", "es")}:
                        self.assertEqual(words.count(w), 1, f"{e['id']}: {w!r} once in {e['x']!r}")
                self.assertEqual(deck["x"], f'{s("library.ft.slides", "en")} {s("library.ft.slides", "es")}')
                self.assertEqual(docx["x"].split().count("Doc"), 1, "the same word in both languages: once")
                # the card as before: its title and its type (Presentations), never the format
                self.assertEqual(deck["s"], s("library.cat.slides", lang))
                self.assertEqual(deck["t"], "RLV 101 - presentación" if lang == "es" else "GVR 101 - deck")
                # a PDF (a committee report, a crawled document): no "PDF" among its words
                for ident in ("drive:report1", PDFS[0]["id"], PDFS[2]["id"]):
                    self.assertNotIn(s("library.ft.pdf", "en"), self.entry(lang, ident).get("x", "").split(), ident)
                # the pictures and videos the page lists are not document entries (a flyer has its own: Search above)
                ids = {e["id"] for e in self.r["index"][lang]}
                self.assertFalse({"drive:video1", "drive:flyer1"} & ids)


# =========================================================================== The committee files' titles by hand
class CommitteeTitles(unittest.TestCase):
    """Round 41 review — content (data/translations/overrides.yml: scripts/ops/gate_tests.py CONTENT_TESTS): the
    committee files' titles the machine had damaged on /es/documents/ (its first card read "Bienvenidos al grupo 77 -
    Nuevo GVRs y RLVs", a flyer "… @ Grand Prairie grupo, 921 w pionero Pkwy …") and, the other way, the Spanish decks'
    on /documents/ ("Writing Workshop La Viña", "Orientation for New RLV", "The Story of AA Grapevine and La Viña"
    beside the English deck "The History of …"), What's New, the feeds and the search, written by hand — each one what
    the sync's own Overrides (scripts/sync/translate.py) gives the title as the Drive data has it, the decks' in the
    words of their own cards in the other language, a group's name kept as the group writes it. An entry the committee
    removes once its file is gone from the Drive skips its check."""

    FIXES = {
        "Welcome to Panel 77 - New GVRs and RLVs": "Bienvenida al Panel 77 - Nuevos RLV y GVR",
        "Grapevine and La Viña Recording Workshop": "Taller de grabación de Grapevine y La Viña",
        "Getting Ready for the Conference - Grapevine and La Viña": "Preparándonos para la Conferencia - Grapevine y La Viña",
        "Grapevine and La Viña - Scan, Read, Give, Write": "Grapevine y La Viña - Escanea, lee, regala, escribe",
        "The History of AA Grapevine and La Viña": "La historia de AA Grapevine y La Viña (en inglés)",
        "La Viña Task Force Meeting Notes": "Notas de la reunión del grupo de trabajo de La Viña",
        "Grapevine Committee Crash 11am-1pm @ Grand Prairie Group, 921 W Pioneer Pkwy, Grand Prairie, TX 75052":
            "Visita del Comité de Grapevine 11 a. m.-1 p. m. @ Grand Prairie Group, 921 W Pioneer Pkwy, Grand Prairie, TX 75052",
    }
    # the committee's decks in Spanish (Drive slides/): Spanish file name → its English title
    EN_FIXES = {
        "Taller de escritura de La Viña": "La Viña Writing Workshop",
        "Orientación para nuevos RLV": "Orientation for New RLVs",
        "La historia de AA Grapevine y La Viña": "The History of AA Grapevine and La Viña (in Spanish)",
    }

    @classmethod
    def setUpClass(cls):
        import yaml
        sys.path.insert(0, str(ROOT))
        from scripts.sync import translate as T
        cls.data = yaml.safe_load(read("data", "translations", "overrides.yml")) or {}
        cls.ov = T.Overrides(cls.data)

    def test_each_title_written_by_hand(self):
        for en, es in self.FIXES.items():
            with self.subTest(title=en):
                if en not in self.data:
                    self.skipTest("no longer in overrides.yml")
                self.assertEqual(self.ov.get(en, "es"), es)
                # never the machine's damage: a panel read as a group, a street's name translated, the GVR / RLV
                # with an English plural, the English word order
                self.assertNotRegex(es, r"(?i)\bgrupo \d|pionero|GVRs|RLVs|^Grapevine y La Viña Taller")

    def test_each_spanish_deck_in_english_by_hand(self):
        for es, en in self.EN_FIXES.items():
            with self.subTest(title=es):
                if es not in self.data:
                    self.skipTest("no longer in overrides.yml")
                self.assertEqual(self.ov.get(es, "en"), en)
                # never the machine's: Spanish word order, an RLV with no plural, "Story" for the history deck
                self.assertNotRegex(en, r"^Writing Workshop|\bRLV$|\bStory\b")
        # the two history decks never read alike on either page: each one says the language it is in
        hist = ("The History of AA Grapevine and La Viña", "La historia de AA Grapevine y La Viña")
        if all(h in self.data for h in hist):
            self.assertNotEqual(self.ov.get(hist[0], "es"), hist[1])
            self.assertNotEqual(self.ov.get(hist[1], "en"), hist[0])

    def test_a_group_keeps_its_own_name(self):
        # "Grand Prairie Group" is the group's name (data/site/meetings.json; /es/meetings/ and the visit's place on
        # /es/events/ show it so): never "Grupo Grand Prairie" nor "Grand Prairie grupo", as "Primary Purpose Group"
        for en in self.FIXES:
            for g in re.findall(r"(?:[A-Z][\w'’]*\s)+Group\b", en):
                with self.subTest(group=g):
                    if en not in self.data:
                        self.skipTest("no longer in overrides.yml")
                    self.assertIn(g, self.ov.get(en, "es"))
                    self.assertNotIn("Grupo " + g[: -len(" Group")], self.ov.get(en, "es"))

    def test_a_deck_in_the_words_of_its_card(self):
        # (config/presentations/<id>.yml: drive_title → card.title in the other language, "Bienvenida al Panel 77:
        # nuevos RLV y GVR", "La Viña Writing Workshop")
        import yaml
        decks = {}
        for f in sorted((ROOT / "config" / "presentations").glob("*.yml")):
            y = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
            if y.get("drive_title"):
                decks[y["drive_title"]] = (y.get("card") or {}).get("title") or {}
        fold = lambda t: re.sub(r"\W+", " ", t.casefold()).strip()  # noqa: E731
        for title, lang in (("Welcome to Panel 77 - New GVRs and RLVs", "es"),
                            ("Grapevine and La Viña Recording Workshop", "es"),
                            ("The History of AA Grapevine and La Viña", "es"),
                            ("Taller de escritura de La Viña", "en"), ("Orientación para nuevos RLV", "en"),
                            ("La historia de AA Grapevine y La Viña", "en"),
                            ("How to Chair a Grapevine or La Viña Meeting", "es"),  # round 52
                            ("Cómo coordinar una reunión de La Viña", "en")):
            with self.subTest(title=title):
                if title not in decks:
                    self.skipTest("the deck is gone")
                # while a deck's config names its Drive copy, the copy's title needs its line in overrides.yml
                self.assertTrue(title in self.data, f"no line for {title!r}: the machine's title is back on Documents")
                self.assertEqual(fold(self.ov.get(title, lang)), fold(decks[title].get(lang, "")))


class SyncKeepsTheFixes(unittest.TestCase):
    """Round 41 review: the daily content sync never writes data/translations/overrides.yml (the committee's file — the
    bot's commit names only data/raw, data/site, data/state, the translation cache and the thumbnails), and a change to
    it starts the content sync at once, which writes its titles into data/site."""

    def test_the_bot_never_commits_the_overrides(self):
        wf = read(".github", "workflows", "update.yml")
        lists = re.findall(r"^\s*for p in ([^;]+); do$", wf, re.M)
        self.assertEqual(len(lists), 1, "the one data commit")
        paths = lists[0].split()
        self.assertIn("data/translations/cache.json", paths)
        self.assertFalse([p for p in paths if p in ("data/translations", "data/translations/overrides.yml", "data")], paths)
        self.assertEqual(len(re.findall(r"\bgit add\b", wf)), 1)
        push = re.search(r"^  push:\n(.*?)^\S", wf, re.M | re.S).group(1)
        self.assertIn('- "data/translations/overrides.yml"', push, "a translation fix starts the content sync")


# =========================================================================== Menus
class Menus(unittest.TestCase):
    def test_documents_under_committee_and_on_its_bar(self):
        r = run_js(self, r"""
          const nav = (await imp("src/_data/nav.js")).default;
          const C = await imp("eleventy/filters/committee.js");
          const sc = {};
          C.default(new Proxy({}, { get: (_t, name) => (name === "addShortcode" ? (n, fn) => { sc[n] = fn; } : () => {}) }));
          out({ nav, bars: { en: sc.committeeNav("en", "documents", {}), es: sc.committeeNav("es", "documents", {}) } });""")
        primary = r["nav"]["primary"]
        self.assertNotIn("/library/", [i.get("url") for i in primary], "no top-level Library")
        committee = next(i for i in primary if i["key"] == "nav.committee")["children"]
        self.assertEqual([c["url"] for c in committee][:2], ["/events/", "/documents/"], "in the Portfolio's place")
        for lang, pre in (("en", ""), ("es", "/es")):
            bar = r["bars"][lang]
            cur = re.findall(r'<a href="([^"]+)" class="cm-subnav-link is-current" aria-current="page"><svg[^>]*><use href="#i-([a-z-]+)"/></svg>'
                             r"<span>([^<]*)</span>", bar)
            self.assertEqual(cur, [(pre + "/documents/", "folder-open", s("committee.subnav.documents", lang))])
            self.assertNotIn("/portfolio/", bar)
        page = read("src", "pages", "documents.njk")
        self.assertEqual(len(re.findall(r"\{%-?\s*committeeNav\b", page)), 1)
        self.assertRegex(page, r'\{% endcall %\}\s*\{% committeeNav lang, "documents", db %\}')
        self.assertRegex(page, r"(?m)^pageKey: documents$")
        self.assertRegex(page, r"(?m)^titleKey: nav\.documents$")
        for k in ("committee.subnav.portfolio", "nav.portfolio", "nav.library", "nav.portfolio_desc"):
            self.assertNotIn(k, STRINGS, "the old pages' words are gone")
        self.assertEqual(s("nav.documents", "es"), "Documentos")

    def test_the_spanish_keeps_the_committee_files_apart(self):
        # round 41 review: "Documentos de La Viña y Grapevine y los archivos del comité" read as ONE list hanging on
        # "de" (the committee's files as the magazines' own); a comma before the second "y" — as access.pr_large and
        # read.gvr.ns_library write it — keeps them apart. One "y" per clause.
        for key in ("nav.documents_desc", "library.subtitle", "library.empty_text"):
            es = s(key, "es")
            with self.subTest(key=key):
                self.assertRegex(es, r"(Grapevine|AA), y (con )?los archivos del comité")
                for clause in re.split(r"[,:;()—.]", es):
                    self.assertLessEqual(len(re.findall(r"\by\b", clause)), 1, f"two «y» in «{clause.strip()}»")


# =========================================================================== the page and the stubs, built
BUILD_JS = r"""
process.env.ONLY = "documents.,library-index,library-redirect,portfolio-redirect,sitemap,meetings.";
process.env.PATH_PREFIX = input.prefix;
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const res = {};
for (const [name, pdfs, drive] of input.cases) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r41-documents-"));
  try {
    const elev = new Eleventy("src", dir, {
      quietMode: true, configPath: "eleventy.config.js",
      config(c) {
        c.addGlobalData("eleventyComputed", {
          db: (data) => ({ ...data.db, pdfs: { updated: "2026-11-19T10:00:00Z", items: pdfs },
                           drive: { updated: "2026-11-19T10:00:00Z", items: drive } }),
          site: (data) => ({ ...data.site, drive: { ...(data.site.drive || {}), pinned_flyers: input.pins } }),
          presentations: (data) => ({ ...(data.presentations || {}), decks: input.decks }),
        });
      },
    });
    const pages = await elev.toJSON();
    res[name] = Object.fromEntries(pages.filter((p) => p.url).map((p) => [p.url, p.content]));
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
}
out(res);
"""
_BUILT: dict = {}


def built(case: unittest.TestCase, name: str = "full") -> dict:
    """The made-up site (the path prefix /aagrapevine/, as GitHub Pages builds it): {address: content} — "full" (the
    made-up files), "empty" (nothing synced yet) or "drive" (the committee's files and no crawled document)."""
    if not _BUILT:
        _BUILT.update(run_js(case, BUILD_JS, data={"prefix": PREFIX, "pins": PINS, "decks": DECKS,
                                                   "cases": [["full", PDFS, DRIVE], ["empty", [], []], ["drive", [], DRIVE]]},
                             now=NOW, timeout=600, env={"STRICT_BUILD": "", "ONLY": ""}))
    return _BUILT[name]


def cards(page: str) -> dict[str, str]:
    return {m.group(1): m.group(0) for m in re.finditer(r'<article class="lib-card[^"]*" id="doc-([^"]+)">.*?</article>', page, re.S)}


# (round 41b, L1) a forwarding page's own script, run against a pretend Cache Storage
FORWARD_JS = r"""
import vm from "node:vm";
const code = /<script>([\s\S]*?)<\/script>/.exec(input.page)[1];
const MOVED = { "x-gvlv-moved": "1" };
function run({ stores = null, how = "", referrer = "", theme = null } = {}) {
  const went = [], timers = [], order = [], all = new Map(Object.entries(stores || {})), attrs = new Map(), on = {};
  const never = () => new Promise(() => {});
  const u = new URL(input.at);
  const cache = (m) => ({
    match: async (k) => (k in m ? { headers: new Headers(m[k]) } : undefined),
    delete: async (k) => { order.push("drop"); if (how === "keeps") return false; const had = k in m; delete m[k]; return had; },
  });
  const caches = how === "fails" ? { has: () => Promise.reject(new Error("no storage")) }
    : how === "hangs" ? { has: never }
    : { has: async (n) => all.has(n), open: async (n) => { if (!all.has(n)) all.set(n, {}); return cache(all.get(n)); } };
  const root = { setAttribute: (n, v) => attrs.set(n, v), removeAttribute: (n) => attrs.delete(n) };
  // (its words, hidden: data-forwarding on <html> — the page's own style hides <main> then)
  const hidden = () => attrs.has("data-forwarding");
  const ctx = { location: { search: u.search, hash: u.hash, origin: u.origin,
                            replace: (to) => { order.push("go"); went.push(to); if (how === "noWay") throw new Error("refused"); } },
                document: { referrer, documentElement: root }, Promise, setTimeout: (fn, ms) => { timers.push([fn, ms]); },
                addEventListener: (t, fn) => { on[t] = fn; } };
  if (how !== "noTimer") ctx.localStorage = { getItem: (k) => (k === "gvlv-theme" ? theme : null) };
  else ctx.setTimeout = () => { throw new Error("no timer"); };
  if (how !== "noCaches") ctx.caches = caches;
  vm.runInNewContext(code, ctx);
  return { went, timers, order, hidden, on, theme: () => attrs.get("data-theme") || "", kept: () => Object.fromEntries([...all].map(([n, m]) => [n, Object.keys(m)])) };
}
const tick = () => new Promise((r) => setTimeout(r, 20));
const both = (headers) => ({ "gvlv-pages-v1": { [input.target]: headers }, "gvlv-saved-v1": { [input.target]: headers } });
const R = {};
let x = run({ stores: { "gvlv-pages-v1": { [input.target]: MOVED, "/aagrapevine/meeting/": MOVED }, "gvlv-saved-v1": { [input.target]: MOVED } } });
await tick();
R.stub = { went: x.went, kept: x.kept(), gone_first: x.order.join() === "drop,drop,go" };
x = run({ stores: both({}) }); await tick();
R.real = { went: x.went, kept: x.kept() };
x = run({}); await tick();
R.none = { went: x.went, kept: x.kept() };
x = run({ how: "noCaches" });
R.noCaches = { went_at_once: x.went.slice() };
x = run({ how: "fails" }); await tick();
R.fails = { went: x.went };
x = run({ how: "hangs" }); await tick();
R.hangs = { before: x.went.slice(), timer: x.timers[0][1] };
x.timers[0][0]();
R.hangs.after = x.went;
x = run({ stores: both(MOVED) }); await tick(); x.timers[0][0]();
R.late = { went: x.went };
// sent here by the target itself (an old copy of it, or a link on it)
const from = new URL(input.target, input.at).href;
R.bounced = {};
x = run({ how: "hangs", referrer: from + "?a=1" }); await tick(); x.timers[0][0](); R.bounced.hangs = x.went;
x = run({ how: "fails", referrer: from }); await tick(); R.bounced.fails = x.went;
x = run({ stores: both(MOVED), referrer: from }); await tick(); R.bounced.dropped = x.went;
x = run({ how: "noCaches", referrer: from }); await tick(); x.timers[0][0](); R.bounced.noCaches = x.went;
// the copy is found but cannot be taken out: as when the caches fail (sent here by the target: it stays; else: on)
x = run({ stores: both(MOVED), how: "keeps", referrer: from }); await tick(); x.timers[0][0](); R.bounced.keeps = x.went;
x = run({ stores: both(MOVED), how: "keeps" }); await tick(); R.keeps = { went: x.went };
// its words on the screen: never on the way — the 1.5 s over, a stay, the back-forward cache: shown
const unhandled = []; process.on("unhandledRejection", (e) => unhandled.push(e));
const S = (R.shown = {});
x = run({ stores: both(MOVED) }); S.start = !x.hidden(); await tick(); S.gone = !x.hidden(); x.on.pageshow({ persisted: false }); S.loaded = !x.hidden();
x.on.pageshow({ persisted: true }); S.back = !x.hidden();
x = run({ stores: both({}) }); await tick(); S.slow = [!x.hidden()]; x.timers[0][0](); S.slow.push(!x.hidden());
x = run({ how: "hangs" }); await tick(); S.hangs = [!x.hidden()]; x.timers[0][0](); S.hangs.push(!x.hidden());
x = run({ how: "noWay" }); await tick(); try { x.timers[0][0](); } catch (e) {} S.noWay = !x.hidden();
x = run({ how: "noTimer" }); S.noTimer = [!x.hidden(), x.went.length];
x = run({ how: "fails", referrer: from }); await tick(); S.stays = !x.hidden();
x = run({ how: "noCaches", referrer: from }); S.staysAtOnce = !x.hidden();
x = run({ stores: both(MOVED), how: "keeps", referrer: from }); await tick(); S.keeps = !x.hidden();
x = run({ how: "noCaches" }); S.onAtOnce = !x.hidden();
// the visitor's own choice on the site, when there is one
R.theme = ["dark", "light", null, "blue"].map((theme) => run({ theme }).theme());
out(R);
"""


class Stubs(unittest.TestCase):
    def setUp(self):
        self.b = built(self)

    def test_the_old_addresses_forward_with_query_and_anchor(self):
        self.assertFalse((ROOT / "src" / "pages" / "documents-redirect.njk").exists(), "/documents/ is the page itself")
        self.assertFalse((ROOT / "src" / "pages" / "portfolio.njk").exists())
        self.assertFalse((ROOT / "src" / "pages" / "library.njk").exists())
        for old in ("library", "portfolio"):
            for lang, pre in (("en", ""), ("es", "es/")):
                url = f"/{pre}{old}/"
                page = self.b[url]
                target = f"{PREFIX}{pre}documents/"
                with self.subTest(url=url):
                    # (round 41b: the script drops a kept old copy of its target first — FORWARD_JS below runs it —, so the
                    # meta refresh is for a visitor without JavaScript only: beside the script it would go on first)
                    self.assertIn(f'var to = "{target}", sent = false;', page)
                    self.assertIn("location.replace(to + location.search + location.hash)", page)
                    self.assertIn(f'<noscript><meta http-equiv="refresh" content="0; url={target}"></noscript>', page)
                    self.assertEqual(len(re.findall(r"http-equiv=", page)), 1)
                    self.assertNotIn("noindex", page)
                    real = self.b[f"/{pre}documents/"].split("</head>")[0]
                    for tag in (r"<title>.*?</title>", r'<meta property="og:(?:title|description|image|url)" content="[^"]*">'):
                        self.assertEqual(re.findall(tag, page), re.findall(tag, real), tag)
                    self.assertRegex(page, r'<link rel="canonical" href="https?://[^"]+/' + re.escape(f"{pre}documents/") + '">')
                    self.assertIn(f'<a id="go" href="{target}">', page)
                    self.assertIn('document.getElementById("go").href += location.search + location.hash;', page)
                    self.assertIn(html.escape(s("committee.docs.moved_text", lang), quote=False), page)
                    self.assertIn(f"<html lang=\"{lang}\">", page)
                    self.assertNotIn("/portfolio/", page.replace(f"{pre}{old}/", "") if old == "portfolio" else page)

    def test_a_kept_old_documents_stub_is_dropped_first(self):
        """(round 41b, L1) /documents/ forwarded to /portfolio/ until round 41: a device may still hold that forwarding
        page in the offline worker's caches, and its worker (an older one than this site's) answers with it when the
        page cannot come — the two then sent the visitor round for good. The stub takes it out before it goes on."""
        for old in ("library", "portfolio"):
            for lang, pre in (("en", ""), ("es", "es/")):
                url, target = f"{PREFIX}{pre}{old}/", f"{PREFIX}{pre}documents/"
                page = self.b[f"/{pre}{old}/"]
                at = f"https://example.test{url}?col=gvr-kit#docs-flyers"
                r = run_js(self, FORWARD_JS, data={"page": page, "at": at, "target": target}, needs_modules=False)
                went = f"{target}?col=gvr-kit#docs-flyers"
                with self.subTest(url=url):
                    # the old forwarding copy is gone — from the kept and the saved pages — before the visitor goes on
                    self.assertEqual(r["stub"], {"went": [went], "kept": {"gvlv-pages-v1": ["/aagrapevine/meeting/"], "gvlv-saved-v1": []},
                                                 "gone_first": True})
                    # the page itself, kept: it stays (offline it is what the visitor gets)
                    self.assertEqual(r["real"], {"went": [went], "kept": {"gvlv-pages-v1": [target], "gvlv-saved-v1": [target]}})
                    # no cache of the site is made where there was none; no Cache Storage (or one that fails): straight on
                    self.assertEqual(r["none"], {"went": [went], "kept": {}})
                    self.assertEqual(r["noCaches"], {"went_at_once": [went]})
                    self.assertEqual(r["fails"], {"went": [went]})
                    # caches that never answer: on after 1.5 s at most, once
                    self.assertEqual(r["hangs"], {"before": [], "timer": 1500, "after": [went]})
                    self.assertEqual(r["late"], {"went": [went]}, "never twice")
                    # …but a visitor whom the target itself sent here stays on this page's words and link (no circle)
                    self.assertEqual(r["bounced"], {"hangs": [], "fails": [], "dropped": [went], "noCaches": [], "keeps": []})
                    # (round 41b, third look: a copy found but not taken out — as a failure, never straight on)
                    self.assertEqual(r["keeps"], {"went": [went]})

    def test_a_normal_forward_shows_nothing_of_the_page(self):
        """(round 41b, third look) The look in the caches gave the browser the time to paint "This page has moved" on every
        forward — a light page, a flash for a visitor in dark mode: 15 of 15 (round 41's stub: none). Hidden by the script
        from the start, never without it; shown when it stays, after 1.5 s, and from the back-forward cache."""
        for old in ("library", "portfolio"):
            for lang, pre in (("en", ""), ("es", "es/")):
                page = self.b[f"/{pre}{old}/"]
                r = run_js(self, FORWARD_JS, data={"page": page, "at": f"https://example.test{PREFIX}{pre}{old}/", "target": f"{PREFIX}{pre}documents/"},
                           needs_modules=False)
                with self.subTest(page=f"/{pre}{old}/"):
                    self.assertEqual(r["shown"], {"start": False, "gone": False, "loaded": False, "back": True, "slow": [False, True], "hangs": [False, True],
                                                  "noWay": True, "noTimer": [True, 1], "stays": True, "staysAtOnce": True, "keeps": True, "onAtOnce": False})
                    self.assertIn("<style>[data-forwarding] main { visibility: hidden; }</style>", page)
                    self.assertNotIn("data-forwarding", re.sub(r"<(style|script)>.*?</\1>", "", page, flags=re.S), "never without the script")
                    self.assertEqual(r["theme"], ["dark", "light", "", ""], "the site's own choice, as base.njk reads it")

    def test_the_old_addresses_colors(self):
        """…and its paper follows the visitor's choice on the site, else light — a first visit is always light, whatever the
        device's setting (since round 50: the owner's rule; a dark device painted these two dark until /documents/ came);
        its words readable in both."""
        def light(hex6: str) -> float:
            c = [int(hex6[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            r, g, b = (x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)
            return 0.2126 * r + 0.7152 * g + 0.0722 * b

        def colors(rule: str) -> dict:
            return dict(re.findall(r"--([a-z]+): (#[0-9a-f]{6});", rule))
        for old in ("library", "portfolio"):
            css = re.search(r"<style>\s*:root .*?</style>", self.b[f"/{old}/"], re.S).group(0)
            first = re.search(r":root \{ (color-scheme: only light;.*?) \}", css).group(1)
            chosen = re.search(r':root\[data-theme="dark"\] \{ (color-scheme: dark;.*?) \}', css).group(1)
            with self.subTest(page=old):
                self.assertNotIn("prefers-color-scheme", css, "never the device's setting")
                self.assertNotIn("light dark", css)
                for name, rule in (("light", first), ("dark", chosen)):
                    c = colors(rule)
                    self.assertEqual(sorted(c), ["ink", "link", "muted", "paper"])
                    for text in ("ink", "muted", "link"):
                        a, b = sorted((light(c[text]), light(c["paper"])))
                        self.assertGreaterEqual((b + 0.05) / (a + 0.05), 4.5, (name, text))
                self.assertGreater(light(colors(first)["paper"]), 0.9)
                self.assertLess(light(colors(chosen)["paper"]), 0.02)

    def test_never_in_the_sitemap(self):
        sm = self.b["/sitemap.xml"]
        self.assertIn("<loc>https://grapevine.neta65.org/documents/</loc>", sm)
        self.assertIn("<loc>https://grapevine.neta65.org/es/documents/</loc>", sm)
        self.assertNotRegex(sm, r"/(library|portfolio)/</loc>")


class ThePage(unittest.TestCase):
    def setUp(self):
        self.b = built(self)

    def page(self, lang: str) -> str:
        return self.b["/es/documents/" if lang == "es" else "/documents/"]

    def test_every_id_once_and_one_preview(self):
        for lang in ("en", "es"):
            page = self.page(lang)
            ids = re.findall(r'\sid="([^"]+)"', page)
            with self.subTest(lang=lang):
                self.assertEqual(sorted({i for i in ids if ids.count(i) > 1}), [])
                self.assertEqual(page.count('<dialog id="lib-preview"'), 1, "one preview dialog")
                self.assertNotIn('id="cm-preview"', page)
                self.assertNotIn("/assets/js/committee.js", page, "the page loads no committee.js")
                for need in ('id="lib-main"', 'id="how-docs"', 'id="lib-facets"', 'id="lib-config"', 'id="docs-aside-title"'):
                    self.assertIn(need, page)

    def test_the_spanish_words_shown(self):
        # the hero's subtitle and the Comité menu's line for Documents, with their comma (Menus checks the words)
        page = self.page("es")
        for key in ("library.subtitle", "nav.documents_desc"):
            with self.subTest(key=key):
                self.assertIn(html.escape(s(key, "es"), quote=False), page)
        self.assertNotIn("La Viña y Grapevine y los archivos", page)

    def test_the_hero(self):
        for lang in ("en", "es"):
            page = self.page(lang)
            hero = page[page.index('<section class="gv-hero'):]
            hero = hero[:hero.index('<nav class="cm-subnav-bar')]
            with self.subTest(lang=lang):
                self.assertIn('href="#lib-main"', hero, "the list")
                # (round 41 review) and the committee's own files in one tap — the Portfolio's view (a phone keeps the
                # Source filter folded behind "Filters"): ?src=neta, #lib-all the committee's list without JavaScript
                acts = hero[hero.index('<div class="hero-actions">'):]
                acts = re.findall(r'<a class="([\w-]+)" href="([^"]+)">(.*?)</a>', acts[:acts.index("</div>")], re.S)
                self.assertEqual([(c, h) for c, h, _ in acts], [("btn-light", "#lib-main"),
                                 ("btn-on-dark", f"{PREFIX}{'es/' if lang == 'es' else ''}documents/?src=neta#lib-all")])
                self.assertEqual(words(acts[1][2]), s("committee.docs.browse_committee", lang))
                # three numbers: every document, new this month (the made-up clock: November 20, 2026 — the files dated
                # this month, the loose one's added date and the GV News of November 13 too), the committee's files
                stats = dict(re.findall(r'<div class="hero-stat"><dt>([^<]*)</dt><dd>([^<]*)</dd></div>', hero))
                committee = len([i for i in LISTED if i.startswith("drive:")])
                self.assertEqual(stats, {s("library.stat_total", lang): str(len(LISTED)), s("library.stat_new", lang): str(committee + 1),
                                         s("committee.docs.stat_files", lang): str(committee)})
                aside = hero[hero.rindex("<section", 0, hero.index('id="docs-aside-title"')):]
                self.assertIn(html.escape(s("committee.docs.aside_flyers", lang), quote=False), aside)
                self.assertIn(f'href="{PREFIX}{"es/" if lang == "es" else ""}documents/?cat=flyer"', aside)
                self.assertEqual(re.findall(r'data-lib-preview="https://drive.google.com/file/d/(flyer\d)/preview"', aside),
                                 ["flyer1", "flyer2", "flyer3", "flyer4"], "the pinned flyers, in the settings' order")

    def test_committee_files_only_beside_other_documents(self):
        """(round 41 review) The hero's "Committee files" only while the list holds the magazines' documents too: with
        the committee's files alone it would be "Browse documents" again; with nothing synced, the update status alone."""
        for name in ("drive", "empty"):
            b = built(self, name)
            for lang, pre in (("en", ""), ("es", "es/")):
                page = b[f"/{pre}documents/"]
                acts = page[page.index('<div class="hero-actions">'):]
                acts = acts[:acts.index("</div>")]
                with self.subTest(case=name, lang=lang):
                    self.assertNotIn("?src=neta", acts)
                    self.assertNotIn("btn-on-dark", acts)
                    self.assertIn('href="#lib-main"' if name == "drive" else f'href="{PREFIX}{pre}status/"', acts)

    def test_the_filters(self):
        for lang in ("en", "es"):
            page = self.page(lang)
            facets = page[page.index('<section id="lib-facets"'):]
            facets = facets[:facets.index("</section>")]
            chips = re.findall(r'<button type="button" class="chip lib-chip" data-f="(\w+)" data-v="([^"]+)" aria-pressed="false">', facets)
            groups = {}
            for f, v in chips:
                groups.setdefault(f, []).append(v)
            with self.subTest(lang=lang):
                self.assertEqual(list(groups), ["src", "cat", "fmt", "lang", "year", "panel"], "Source, Type, Format, Language, Year, Panel")
                self.assertEqual(groups["fmt"], ["pdf", "doc", "slides", "form", "image", "video"])
                self.assertEqual(groups["panel"], ["78", "77"], "two panels: the Panel filter")
                self.assertIn("folder-budget-reports", groups["cat"])
                self.assertIn('id="lib-only-new" class="chip lib-chip" aria-pressed="false"', facets)
                for f in ("fmt", "panel", "new"):
                    self.assertIn(f'<h3 id="lib-f-{f}"', facets)
                self.assertIn(s("library.facet_fmt", lang), words(facets))
                self.assertIn(s("library.only_new", lang), words(facets))
                # (round 41 review) a deck is a Type — what it is: Presentations / Presentaciones — and a Format — what
                # kind of file: Slides / Diapositivas —: no Type chip reads the same as a Format chip (two "Slides 1"
                # one under the other, two "Slides" filters in the address's pills)
                label = {(f, v): words(x) for f, v, x in re.findall(
                    r'<button type="button" class="chip lib-chip" data-f="(\w+)" data-v="([^"]+)" aria-pressed="false">(.*?)<span class="lib-chip-n"', facets, re.S)}
                self.assertEqual((label[("cat", "slides")], label[("fmt", "slides")]),
                                 (s("library.cat.slides", lang), s("library.ft.slides", lang)))
                self.assertEqual({w for (f, _), w in label.items() if f == "cat"} & {w for (f, _), w in label.items() if f == "fmt"}, set())

    def test_the_cards(self):
        for lang in ("en", "es"):
            page, pre = self.page(lang), ("es/" if lang == "es" else "")
            c = cards(page)
            with self.subTest(lang=lang):
                self.assertEqual(sorted(k.replace("drive-", "drive:").replace("pdf-", "pdf:") for k in c), sorted(LISTED))
                form = c["drive-form1"]
                self.assertRegex(form, r'<a class="lib-btn lib-btn-main is-go" href="' + re.escape(FORM_URL) + '" target="_blank" rel="noopener">')
                self.assertIn(s("committee.docs.sign_up", lang), words(form))
                self.assertNotIn("data-lib-preview", form, "a form: no preview")
                self.assertNotIn(" download", form, "a form: no download")
                deck = c["drive-deck1"]
                self.assertIn(f'href="{PREFIX}{pre}orientation/?present=gvr-101"', deck)
                self.assertIn(s("committee.docs.present_web", lang), words(deck))
                # (round 50) the "fixed copy" note is the button's title — no longer a line in every card (uiux-9)
                self.assertNotIn(s("committee.docs.present_web_note", lang), words(deck))
                self.assertIn(f'title="{s("committee.docs.present_web_note", lang)}"', deck)
                self.assertIn('<img class="lib-th-blur"', deck, "a deck shown whole")
                # (round 41 review) is-deck: in the list view its column takes what the card can spare (library.css)
                self.assertEqual([k for k, v in c.items() if "is-deck" in v[:v.index(">")]], ["drive-deck1"])
                self.assertTrue(deck.startswith('<article class="lib-card is-deck" id="doc-drive-deck1">'))
                for k in ("flyer1", "flyer2", "flyer3", "flyer4"):
                    self.assertIn(s("committee.docs.pinned", lang), words(c["drive-" + k]), k)
                self.assertNotIn(s("committee.docs.pinned", lang), words(c["drive-flyer5"]))
                self.assertIn("Panel 78 (2029–2030)", words(c["drive-p78doc"]), "two panels: each card says its own")
                self.assertIn(s("committee.docs.added", lang).split("{date}")[0].strip(), words(c["drive-loose1"]))
                self.assertIn("datetime=\"2026-11-02\"", c["drive-loose1"])
                self.assertIn('data-lib-preview="https://drive.google.com/file/d/video1/preview"', c["drive-video1"])
                self.assertIn(">Budget Reports<", c["drive-budget1"])
                self.assertIn(s("library.ft.doc", lang), words(c["drive-docx1"]))
                self.assertNotIn(s("library.ft.form", lang), words(c["drive-docx1"]))

    def test_nothing_synced_yet(self):
        # no document at all: the shared page-level empty card, the member how-to (with the Drive checked line), the
        # hero's action the update status — no filters, no list, no pinned card; the script starts without an error
        empty = built(self, "empty")
        for lang in ("en", "es"):
            page = empty["/es/documents/" if lang == "es" else "/documents/"]
            with self.subTest(lang=lang):
                self.assertIn('id="lib-empty-title"', page)
                self.assertIn(html.escape(s("library.empty_title", lang), quote=False), page)
                self.assertIn('id="how-docs"', page)
                self.assertIn(f'href="{PREFIX}{"es/" if lang == "es" else ""}status/"', page[:page.index('<nav class="cm-subnav-bar')])
                for gone in ('id="lib-facets"', 'id="lib-results"', 'id="docs-aside-title"', 'class="hero-stats"'):
                    self.assertNotIn(gone, page)
                self.assertEqual(json.loads(empty["/es/library-index.json" if lang == "es" else "/library-index.json"])["items"], [])
                r = run_js(self, PAGE_JS + r"""
                  const fetch = () => Promise.reject(new Error("no request expected"));
                  const p = page({ html: input.html, url: "https://example.test/aagrapevine/documents/#how-docs",
                                   globals: { SITE: { lang: input.lang, base: "/aagrapevine/" }, fetch },
                                   scripts: ["node_modules/minisearch/dist/umd/index.js", "src/assets/js/app.js", "src/assets/js/search.js",
                                             "src/assets/js/library.js"] });
                  await p.ready(); await p.tick(50);
                  const q = p.$("#lib-q"); q.value = "sponsor"; p.fire(p.$("#lib-form"), "submit"); await p.tick(10);
                  out({ how: !!p.$("#how-docs").open, went: p.win.__navigated || "", errors: p.errors.map(String) });""",
                           data={"html": page, "lang": lang}, needs_modules=False)
                self.assertEqual(r["errors"], [])
                self.assertTrue(r["how"], "#how-docs opens the how-to")
                self.assertEqual(r["went"], f"/aagrapevine/{'es/' if lang == 'es' else ''}search/?q=sponsor",
                                 "the box searches the whole site")

    def test_the_member_how_to(self):
        for lang in ("en", "es"):
            page = self.page(lang)
            with self.subTest(lang=lang):
                self.assertRegex(page, r'<details class="card group"[^>]*\sid="how-docs"')
                self.assertIn(html.escape(s("committee.docs.how_btn", lang), quote=False), page)
                i = page.index('id="how-docs"')
                self.assertGreater(i, page.index('id="lib-main"'), "below the list")

    def test_without_javascript(self):
        """(round 41 review) The controls that need library.js are data-js-only (hidden without it, main.css — as
        Watch's filters); the <noscript> lists EVERY committee file by type (#lib-all), reports first — the Portfolio
        listed them all, and among the page's documents the older ones fall past the first cards."""
        for lang in ("en", "es"):
            page = self.page(lang)
            with self.subTest(lang=lang):
                js = r'\sdata-js-only(?:="")?'   # (the build writes the bare attribute either way)
                for pat in (r'<form id="lib-form"[^>]*' + js + '>', r'<section class="mt-4" aria-labelledby="lib-cols-h"' + js + '>',
                            r'<div' + js + r'>\s*<button type="button" id="lib-facets-toggle"', r'id="lib-more-wrap"[^>]*' + js + '>',
                            r'<div class="flex items-center gap-2"' + js + r'>\s*<label class="sr-only" for="lib-sort">'):
                    self.assertRegex(page, pat)
                c = cards(page)
                buttons = [b for card in c.values() for b in re.findall(r'<button type="button" class="lib-btn[^"]*"[^>]*>', card)]
                self.assertTrue(buttons)
                self.assertEqual([b for b in buttons if not re.search(js + r"\s", b)], [], "Preview, Copy link, Share: JavaScript only")
                ns = page[page.index('<section id="lib-all"'):]
                ns = ns[:ns.index("</noscript>")]
                links = re.findall(r'<li><a class="link" href="([^"]+)"', ns)
                opens = {k: re.search(r'<h3 class="lib-title"[^>]*><a href="([^"]+)"', v).group(1) for k, v in c.items() if k.startswith("drive-")}
                self.assertEqual(sorted(links), sorted(opens.values()), "every committee file, once")
                heads = [html.unescape(h) for h in re.findall(r'<h4 class="eyebrow[^"]*">([^<]+) · \d+</h4>', ns)]
                self.assertEqual(heads, [s(f"library.cat.{k}", lang) for k in ("reports", "notes", "slides", "flyer", "forms")]
                                 + ["Budget Reports", s("library.cat.other", lang)])
                self.assertIn(html.escape(s("library.noscript_committee", lang), quote=False), ns)

    def test_the_meetings_agendas_link(self):
        """(round 41 review) "Agendas and past reports on the Documents page": the committee's reports AND notes (the
        Committee reports collection) — #lib-all, the list of committee files without JavaScript —; with no committee
        file at all, the committee's files (?src=neta)."""
        for name, want in (("full", "?col=reports#lib-all"), ("empty", "?src=neta")):
            b = built(self, name)
            for lang, pre in (("en", ""), ("es", "es/")):
                page = b[f"/{pre}meetings/"]
                with self.subTest(case=name, lang=lang):
                    m = re.search(r'<a class="link tap-link[^"]*" href="([^"]+)">(?:(?!</a>).)*' + re.escape(html.escape(s("committee.meeting.agenda_link", lang), quote=False)), page, re.S)
                    self.assertIsNotNone(m, "the chair card's agendas link")
                    self.assertEqual(m.group(1), f"{PREFIX}{pre}documents/{want}")


# =========================================================================== library.js on the built page
SCRIPT_JS = PAGE_JS + r"""
const R = {};
const DROP = new Set(["is-fresh"]);
// what a card says and does (its picture, words, links and buttons) — dates by their datetime only: the page writes
// the medium style, the script the long one (as the Library always did)
function sig(card) {
  const el = (e) => {
    const a = {};
    for (const n of ["href", "data-lib-preview", "data-open", "data-dl", "data-lib-copy", "data-lib-share", "data-title", "aria-label",
                     "lang", "hreflang", "target", "download", "datetime", "src", "data-tone", "title"]) if (e.hasAttribute(n)) a[n] = e.getAttribute(n);
    const cls = (e.getAttribute("class") || "").split(/\s+/).filter((c) => c && !DROP.has(c)).join(" ");
    const kids = [...e.children].map(el);
    const text = e.localName === "time" || e.localName === "svg" ? "" : [...e.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join("").replace(/\s+/g, " ").trim();
    return [e.localName, cls, a, text, kids];
  };
  return JSON.stringify(el(card));
}
const html = input.html;
async function open(at, idx) {
  const fetch = () => Promise.resolve({ ok: true, json: () => Promise.resolve(JSON.parse(JSON.stringify(idx || input.idx))) });
  const p = page({ html, url: "https://example.test/aagrapevine/" + input.pre + "documents/" + at,
                   globals: { SITE: { lang: input.lang, base: "/aagrapevine/" }, fetch },
                   scripts: ["node_modules/minisearch/dist/umd/index.js", "src/assets/js/app.js", "src/assets/js/search.js", "src/assets/js/library.js"] });
  await p.ready();
  await p.tick(50);
  return p;
}
const st = (p) => ({ status: p.$("#lib-status").textContent, at: p.win.location.search + p.win.location.hash,
  pressed: p.$$('.lib-chip[aria-pressed="true"]').map((c) => (c.getAttribute("data-f") || "new") + "=" + (c.getAttribute("data-v") || "1")),
  col: p.$$('.lib-col[aria-pressed="true"]').map((b) => b.getAttribute("data-col")),
  ids: p.$$("#lib-results .lib-card").map((c) => c.id.slice(4)), how: !!p.$("#how-docs").open, errors: p.errors.map(String) });
const n = (p, f, v) => { const c = p.$(`.lib-chip[data-f="${f}"][data-v="${v}"] [data-n]`); return c ? c.textContent : null; };
const chip = (p, f, v) => p.$(`.lib-chip[data-f="${f}"][data-v="${v}"]`);

// 1. the page's own cards, then the script's (a filter on and off: everything drawn again)
let p = await open("");
R.ssr = Object.fromEntries(p.$$("#lib-results .lib-card").map((c) => [c.id, sig(c)]));
R.first = st(p);
p.click(chip(p, "src", "neta")); await p.tick(10);
p.click(chip(p, "src", "neta")); await p.tick(10);
R.js = Object.fromEntries(p.$$("#lib-results .lib-card").map((c) => [c.id, sig(c)]));

// 2. filters and their counts (each facet counted over what the OTHER filters let through)
p.click(chip(p, "fmt", "image")); await p.tick(10);
R.image = { ...st(p), cat: { flyer: n(p, "cat", "flyer"), reports: n(p, "cat", "reports") }, src: { neta: n(p, "src", "neta"), gv: n(p, "src", "gv") },
            fmt: { image: n(p, "fmt", "image"), pdf: n(p, "fmt", "pdf") }, zero: p.$$('.lib-chip[data-f="cat"][data-zero]').map((c) => c.getAttribute("data-v")) };
p.click(p.$("#lib-only-new")); await p.tick(10);
R.imageNew = st(p);
p.click(p.$("#lib-only-new")); p.click(chip(p, "fmt", "image")); await p.tick(10);
p.click(chip(p, "panel", "78")); await p.tick(10);
R.panel = st(p);
p.click(chip(p, "panel", "78")); await p.tick(10);
// 3. flyers only: the pinned ones first, in their order — not with a search, another type, or another order
p.click(chip(p, "cat", "flyer")); await p.tick(10);
R.flyers = st(p);
p.click(chip(p, "cat", "reports")); await p.tick(10);
R.flyersReports = st(p);
p.click(chip(p, "cat", "reports")); await p.tick(10);
const q = p.$("#lib-q"); q.value = "flyer"; p.fire(q, "input"); await p.tick(300);
R.flyersQuery = { ...st(p), sort: p.$("#lib-sort").value };
q.value = ""; p.fire(q, "input"); await p.tick(300);
const sort = p.$("#lib-sort"); sort.value = "az"; p.fire(sort, "change"); await p.tick(10);
R.flyersAz = st(p);
// (an address without sort= is the default order again: Back to the Flyers collection's)
p.win.history.replaceState(null, "", "/aagrapevine/" + input.pre + "documents/?col=flyers");
p.win.dispatchEvent(new p.win.Event("popstate")); await p.tick(10);
R.colFlyers = st(p);
// 4. Back: the address before, read again
p.win.history.replaceState(null, "", "/aagrapevine/" + input.pre + "documents/?fmt=form");
p.win.dispatchEvent(new p.win.Event("popstate")); await p.tick(10);
R.back = st(p);
R.signUp = p.$$("#lib-results .lib-btn-main.is-go").map((a) => [a.getAttribute("href"), a.textContent.replace(/\s+/g, " ").trim()]);
// 5. an address with every filter, read
p = await open("?src=neta&cat=reports&fmt=pdf&panel=77&new=1&sort=old&view=list");
R.full = { ...st(p), sort: p.$("#lib-sort").value, view: p.$("#lib-results").getAttribute("data-view") };
// 6. the old words and anchors
R.legacy = {};
for (const at of input.legacy) { const x = await open(at); R.legacy[at] = st(x); }
// 6b. (round 41b) an old anchor typed or followed while the page is open: the browser adds it to the address, then says so
R.sameTab = {};
for (const [at, hash, events] of input.sameTab) {
  const x = await open(at);
  // (a page with no layout: the list's heading far down, and how often it is brought into view)
  const head = x.$("#lib-results-h");
  let shown = 0;
  head.getBoundingClientRect = () => ({ top: 5000, bottom: 5040 });
  head.scrollIntoView = () => { shown += 1; };
  x.win.location.hash = hash;
  for (const e of events) x.win.dispatchEvent(new x.win.Event(e));
  await x.tick(10);
  const now = st(x);
  // Back: the address before (what the page had written), told by popstate
  x.win.history.replaceState(null, "", "/aagrapevine/" + input.pre + "documents/" + at);
  x.win.dispatchEvent(new x.win.Event("popstate")); await x.tick(10);
  R.sameTab[at + " " + hash + " " + events.join("+")] = { now, back: st(x), shown };
}
// 7. the reports collection with no committee report yet: its empty state points at the member how-to
const noReports = JSON.parse(JSON.stringify(input.idx));
noReports.items = noReports.items.filter((d) => !(d.co || "").includes("m"));
p = await open("?col=reports", noReports);
const how = p.$("#lib-empty [data-lib-docs]");
R.reports = { empty: !p.$("#lib-empty").hidden, href: how && how.getAttribute("href"), hidden: how ? how.hidden : null,
              search: p.$("#lib-site-search").hidden, text: p.$("#lib-empty [data-empty-text]").textContent };
p.click(how); await p.tick(10);
R.reports.open = !!p.$("#how-docs").open;
// --- round 41 review ---
const focusId = (x) => { const a = x.doc.activeElement; return a ? a.id || a.localName + (a.parentNode && a.parentNode.id ? "@" + a.parentNode.id : "") : ""; };
const pills = (x) => x.$$("#lib-active .lib-pill").map((b) => b.textContent.replace(/\s+/g, " ").trim());
const empty = (x) => { const d = x.$("#lib-empty [data-lib-docs]");
  return { shown: !x.$("#lib-empty").hidden, title: x.$("#lib-empty [data-empty-title]").textContent, text: x.$("#lib-empty [data-empty-text]").textContent,
           docs: d && !d.hidden ? d.getAttribute("href") : null, search: !x.$("#lib-site-search").hidden }; };
const groupsShown = (x) => x.$$("#lib-facets .lib-facet").filter((g) => !g.hidden).map((g) => g.querySelector("h3").id.slice(6));
// 8. an undated file's "Added <date>": the page's words and the script's, the same (a filter on and off redraws it)
p = await open("");
R.added = { ssr: p.$("#doc-drive-loose1 .lib-meta time").textContent };
p.click(chip(p, "src", "neta")); await p.tick(10);
p.click(chip(p, "src", "neta")); await p.tick(10);
R.added.js = p.$("#doc-drive-loose1 .lib-meta time").textContent;
// 9. values the page has no word for are dropped (the address too); one it knows with no document today stays, named
p = await open("?cat=folder-x,flyer&src=nope&year=1999&lang=de&fmt=pdfx&panel=99");
R.unknown = { ...st(p), pills: pills(p) };
p = await open("?fmt=file&lang=fr");
R.knownEmpty = { ...st(p), pills: pills(p), empty: empty(p) };
p = await open("?cat=workshops");
R.noWorkshop = { ...st(p), pills: pills(p), empty: empty(p) };
p.click(p.$("#lib-empty [data-lib-docs]")); await p.tick(10);
R.noWorkshop.how = { open: !!p.$("#how-docs").open, focus: focusId(p), at: p.win.location.search + p.win.location.hash };
p = await open("?cat=literature");
R.noLiterature = { ...st(p), empty: empty(p) };
// 10. a filter group with nothing left to show hides with its heading — never one with a chosen value
R.groups = { all: groupsShown(await open("")), notes: groupsShown(await open("?cat=notes")),
             notesNew: groupsShown(await open("?cat=notes&new=1")), none: groupsShown(await open("?q=zzzqqqxx")) };
// 11. the hero card's flyer: a plain click opens the preview, a Ctrl/Shift-click is the link's (a new tab)
p = await open("");
const item = p.$(".hero-aside-item[data-lib-preview]");
R.heroItem = { ctrl: p.click(item, { ctrlKey: true }), shift: p.click(item, { shiftKey: true }), openMod: !!p.$("#lib-preview").open };
R.heroItem.plain = p.click(item);
R.heroItem.open = !!p.$("#lib-preview").open;
p.$("#lib-preview").close();
// 12. "Browse documents" (#lib-main) is taken in place — no history entry, no #lib-main in the address (nor kept from
// one that came with it), the keyboard's place in the list (the browser checks: "All in Flyers" too, and Back)
const browse = p.$('a[href="#lib-main"]');
R.browse = { taken: !p.click(browse), at: p.win.location.search + p.win.location.hash, entries: p.win.history.length, focus: focusId(p) };
R.browseAddress = st(await open("#lib-main")).at;
// 13. phones: "Show N documents" at the end of the filters says the list's count, folds them, focuses the list
p = await open("");
p.click(p.$("#lib-facets-toggle")); await p.tick(10);
R.done = { label0: p.$("#lib-facets-done").textContent.trim() };
p.click(chip(p, "fmt", "image")); await p.tick(10);
R.done.label = p.$("#lib-facets-done").textContent.trim();
p.click(chip(p, "fmt", "image")); p.click(chip(p, "cat", "reports")); p.click(chip(p, "fmt", "image")); await p.tick(10);
R.done.labelNone = p.$("#lib-facets-done").textContent.trim();
p.click(p.$("#lib-facets-done")); await p.tick(10);
R.done.after = { folded: p.$("#lib-facets").classList.contains("hidden"), expanded: p.$("#lib-facets-toggle").getAttribute("aria-expanded"),
                 focus: focusId(p), errors: p.errors.map(String) };
out(R);
"""
LEGACY = ["?cat=flyers", "?cat=volantes", "?cat=gvr", "?cat=folder-budget-reports", "#docs-flyers", "#docs-h-reports",
          "#docs-folder-otros", "#docs-forms", "#docs-notes", "#doc-list", "#docs-nothing-like-it", "#how-docs",
          "#docs-aside-title", "#doc-drive-report1", "?src=neta#lib-all", "?col=reports#lib-all", "#lib-all"]


SAME_TAB = [["", "#docs-flyers", ["popstate", "hashchange"]], ["", "#docs-flyers", ["hashchange"]],
            ["?src=neta", "#docs-h-reports", ["popstate", "hashchange"]], ["?fmt=image", "#doc-list", ["popstate", "hashchange"]],
            ["?fmt=image", "#lib-all", ["hashchange"]], ["?cat=notes", "#how-docs", ["popstate", "hashchange"]]]


class Script(unittest.TestCase):
    R: dict = {}

    def result(self, lang: str) -> dict:
        if lang not in Script.R:
            b = built(self)
            pre = "es/" if lang == "es" else ""
            if not (ROOT / "node_modules" / "minisearch").is_dir():
                self.skipTest("minisearch is not installed (npm ci)")
            # (the page as a browser running its scripts has it: a <noscript>'s content is text there, not elements —
            # fakedom would make #lib-all, the list without JavaScript, an element the live page has not got)
            page = re.sub(r"<noscript>.*?</noscript>", "", b[f"/{pre}documents/"], flags=re.S)
            Script.R[lang] = run_js(self, SCRIPT_JS, data={"html": page, "idx": json.loads(b[f"/{pre}library-index.json"]),
                                                          "pre": pre, "lang": lang, "legacy": LEGACY, "sameTab": SAME_TAB}, needs_modules=False, timeout=300)
        return Script.R[lang]

    def count(self, lang: str, n: int, match: bool = True) -> str:
        key = ("library.count_match" if match else "library.count_all") if n != 1 else ("library.count_match_one" if match else "library.count_one")
        return s(key, lang).replace("{n}", str(n))

    def test_the_scripts_cards_are_the_pages(self):
        for lang in ("en", "es"):
            r = self.result(lang)
            with self.subTest(lang=lang):
                self.assertEqual(r["first"]["errors"], [])
                self.assertEqual(list(r["ssr"]), list(r["js"]), "the same cards in the same order")
                self.assertEqual(len(r["ssr"]), len(LISTED))
                for cid in r["ssr"]:
                    with self.subTest(card=cid):
                        self.assertEqual(json.loads(r["js"][cid]), json.loads(r["ssr"][cid]))

    def test_filters_and_their_counts(self):
        for lang in ("en", "es"):
            r = self.result(lang)
            with self.subTest(lang=lang):
                self.assertEqual(r["first"]["status"], self.count(lang, len(LISTED), match=False))
                img = r["image"]
                self.assertEqual(img["status"], self.count(lang, 6))
                self.assertEqual(sorted(img["ids"]), sorted(f"drive-flyer{i}" for i in range(1, 7)))
                self.assertEqual(img["at"], "?fmt=image")
                # Type counted over the pictures; Format over everything the other filters let through
                self.assertEqual(img["cat"], {"flyer": "6", "reports": "0"})
                self.assertIn("reports", img["zero"])
                self.assertEqual(img["src"], {"neta": "6", "gv": "0"})
                self.assertEqual(img["fmt"]["pdf"], "8")
                self.assertEqual((r["imageNew"]["ids"], r["imageNew"]["at"]), (["drive-flyer5"], "?fmt=image&new=1"))
                self.assertEqual((r["panel"]["ids"], r["panel"]["at"]), (["drive-p78doc"], "?panel=78"))
                self.assertEqual(r["back"]["ids"], ["drive-form1"], "Back: the address before, read again")
                self.assertEqual(r["back"]["pressed"], ["fmt=form"])
                self.assertEqual(r["signUp"], [[FORM_URL, s("committee.docs.sign_up", lang) + ": Booth volunteers sign-up"]])
                for k in ("image", "imageNew", "panel", "flyers", "back", "colFlyers"):
                    self.assertEqual(r[k]["errors"], [], k)

    def test_pinned_flyers_first_with_flyers_only(self):
        pinned = ["drive-flyer1", "drive-flyer2", "drive-flyer3", "drive-flyer4"]
        for lang in ("en", "es"):
            r = self.result(lang)
            with self.subTest(lang=lang):
                self.assertEqual(r["flyers"]["at"], "?cat=flyer")
                self.assertEqual(r["flyers"]["ids"], pinned + ["drive-flyer5", "drive-flyer6"])
                # flyers and reports: newest first, as every other list
                self.assertNotEqual(r["flyersReports"]["ids"][:4], pinned)
                self.assertEqual(r["flyersReports"]["ids"][0], "drive-flyer5")
                self.assertEqual(r["flyersAz"]["at"], "?cat=flyer&sort=az")
                self.assertNotEqual(r["flyersAz"]["ids"][:4], pinned)
                self.assertNotEqual(r["flyersQuery"]["ids"][:4], pinned, "a search: best match first")
                self.assertEqual((r["flyersQuery"]["sort"], r["flyersQuery"]["at"]), ("rel", "?q=flyer&cat=flyer"))
                # the Flyers collection (flyers and the crawl's postcards): the pinned ones first too
                self.assertEqual((r["colFlyers"]["at"], r["colFlyers"]["col"]), ("?col=flyers", ["flyers"]))
                self.assertEqual(r["colFlyers"]["ids"][:4], pinned)

    def test_an_address_with_every_filter(self):
        for lang in ("en", "es"):
            full = self.result(lang)["full"]
            with self.subTest(lang=lang):
                self.assertEqual(sorted(full["pressed"]), ["cat=reports", "fmt=pdf", "new=1", "panel=77", "src=neta"])
                self.assertEqual(full["ids"], ["drive-report1"])
                self.assertEqual((full["sort"], full["view"]), ("old", "list"))
                self.assertEqual(full["at"], "?src=neta&cat=reports&fmt=pdf&panel=77&new=1&sort=old&view=list")

    def test_the_old_words_and_anchors(self):
        want = {
            "?cat=flyers": ("?cat=flyer", ["cat=flyer"], []), "?cat=volantes": ("?cat=flyer", ["cat=flyer"], []),
            "?cat=gvr": ("?col=gvr-kit", [], ["gvr-kit"]),
            "?cat=folder-budget-reports": ("?cat=folder-budget-reports", ["cat=folder-budget-reports"], []),
            "#docs-flyers": ("?cat=flyer", ["cat=flyer"], []), "#docs-h-reports": ("?cat=reports", ["cat=reports"], []),
            "#docs-folder-otros": ("?cat=other", ["cat=other"], []), "#docs-forms": ("?cat=forms", ["cat=forms"], []),
            "#docs-notes": ("?cat=notes", ["cat=notes"], []), "#doc-list": ("", [], []), "#docs-nothing-like-it": ("", [], []),
            "#how-docs": ("#how-docs", [], []), "#docs-aside-title": ("#docs-aside-title", [], []),
            "#doc-drive-report1": ("#doc-drive-report1", [], []),
            # (round 41 review) #lib-all — the committee's list the page has only without JavaScript: the hero's
            # "Committee files" and the Meetings page's agendas link opened in a new tab or from another page —: the
            # list in view, the anchor left out of the address
            "?src=neta#lib-all": ("?src=neta", ["src=neta"], []), "?col=reports#lib-all": ("?col=reports", [], ["reports"]),
            "#lib-all": ("", [], []),
        }
        for lang in ("en", "es"):
            legacy = self.result(lang)["legacy"]
            for at, (addr, pressed, col) in want.items():
                got = legacy[at]
                with self.subTest(lang=lang, at=at):
                    self.assertEqual((got["at"], got["pressed"], got["col"]), (addr, pressed, col))
                    self.assertEqual(got["how"], at == "#how-docs", "#how-docs opens the member how-to")
                    self.assertEqual(got["errors"], [])
            self.assertEqual(legacy["#docs-flyers"]["ids"][:4], ["drive-flyer1", "drive-flyer2", "drive-flyer3", "drive-flyer4"])
            self.assertEqual(legacy["?cat=gvr"]["ids"], ["pdf-000000000001"], "the GVR kit")

    def test_an_old_anchor_while_the_page_is_open(self):
        """(round 41b, L3) /documents/#docs-flyers in the tab that shows /documents/ applied no filter and wiped the
        anchor: the same as a fresh load now, and Back is the state before."""
        want = {" #docs-flyers popstate+hashchange": ("?cat=flyer", ["cat=flyer"], "", []),
                " #docs-flyers hashchange": ("?cat=flyer", ["cat=flyer"], "", []),
                "?src=neta #docs-h-reports popstate+hashchange": ("?src=neta&cat=reports", ["src=neta", "cat=reports"], "?src=neta", ["src=neta"]),
                "?fmt=image #doc-list popstate+hashchange": ("?fmt=image", ["fmt=image"], "?fmt=image", ["fmt=image"]),
                "?fmt=image #lib-all hashchange": ("?fmt=image", ["fmt=image"], "?fmt=image", ["fmt=image"]),
                # (a place on the page: its anchor stays, as on arrival)
                "?cat=notes #how-docs popstate+hashchange": ("?cat=notes#how-docs", ["cat=notes"], "?cat=notes", ["cat=notes"])}
        for lang in ("en", "es"):
            got = self.result(lang)["sameTab"]
            self.assertEqual(sorted(got), sorted(want))
            for k, (at, pressed, back, back_pressed) in want.items():
                with self.subTest(lang=lang, move=k):
                    self.assertEqual((got[k]["now"]["at"], got[k]["now"]["pressed"], got[k]["now"]["errors"]), (at, pressed, []))
                    self.assertEqual((got[k]["back"]["at"], got[k]["back"]["pressed"]), (back, back_pressed))
                    self.assertEqual(got[k]["now"]["how"], "#how-docs" in k)
                    self.assertEqual(got[k]["shown"], 0 if "#how-docs" in k else 1, "the list brought into view, as on arrival (Back: not)")
            self.assertEqual(got[" #docs-flyers popstate+hashchange"]["now"]["ids"], self.result(lang)["legacy"]["#docs-flyers"]["ids"],
                             "the list of a fresh load")

    def test_no_report_yet_points_at_the_how_to(self):
        for lang in ("en", "es"):
            rep = self.result(lang)["reports"]
            with self.subTest(lang=lang):
                self.assertTrue(rep["empty"])
                self.assertEqual((rep["href"], rep["hidden"], rep["search"]), ("#how-docs", False, True))
                self.assertEqual(rep["text"], s("library.col_empty_reports", lang))
                self.assertTrue(rep["open"], "the link opens the how-to")

    # ----------------------------------------------------------------------------------------- round 41 review
    def test_an_added_date_says_the_same_after_a_redraw(self):
        for lang in ("en", "es"):
            a = self.result(lang)["added"]
            month = {"en": "November", "es": "noviembre"}[lang]
            with self.subTest(lang=lang):
                self.assertIn(month, a["ssr"], "the page: the month's whole name")
                self.assertEqual(a["js"], a["ssr"], "the script's card says the page's words")

    def test_a_value_without_a_word_is_dropped_a_known_one_named(self):
        for lang in ("en", "es"):
            r = self.result(lang)
            with self.subTest(lang=lang):
                # ?cat=folder-x,flyer&src=nope&year=1999&lang=de&fmt=pdfx&panel=99: only the flyers are left, the address
                # says so, the one pill is the type's name
                u = r["unknown"]
                self.assertEqual((u["at"], u["pressed"], u["errors"]), ("?cat=flyer", ["cat=flyer"], []))
                self.assertEqual(u["pills"], [s("library.cat.flyer", lang)])
                # a format and a language the page knows, with no document today: kept, named, "no match"
                k = r["knownEmpty"]
                self.assertEqual((k["at"], k["ids"], k["errors"]), ("?fmt=file&lang=fr", [], []))
                self.assertEqual(k["pills"], [s("library.ft.file", lang), s("library.lang.fr", lang)])
                self.assertEqual(k["status"], self.count(lang, 0))
                self.assertEqual((k["empty"]["shown"], k["empty"]["title"], k["empty"]["docs"], k["empty"]["search"]),
                                 (True, s("library.none_title", lang), None, True))
                # a committee type with nothing in it (the guides' ?cat=forms while no form is open): "nothing yet" under
                # its own name, the members' how-to (its link opens it, the keyboard's place on its summary)
                w = r["noWorkshop"]
                name = s("library.cat.workshops", lang)
                self.assertEqual((w["at"], w["pressed"], w["pills"], w["errors"]), ("?cat=workshops", [], [name], []))
                self.assertEqual(w["empty"], {"shown": True, "title": s("library.col_empty_title", lang).replace("{name}", name),
                                              "text": s("library.type_empty_drive", lang), "docs": "#how-docs", "search": False})
                self.assertEqual(w["how"], {"open": True, "focus": "summary@how-docs", "at": "?cat=workshops#how-docs"})
                # a type of the official documents with nothing in it: "nothing yet", the site search offered
                lit = r["noLiterature"]
                self.assertEqual(lit["at"], "?cat=literature")
                self.assertEqual((lit["empty"]["title"], lit["empty"]["text"], lit["empty"]["docs"], lit["empty"]["search"]),
                                 (s("library.col_empty_title", lang).replace("{name}", s("library.cat.literature", lang)),
                                  s("library.col_empty_text", lang), None, True))

    def test_a_group_with_nothing_to_show_hides(self):
        for lang in ("en", "es"):
            g = self.result(lang)["groups"]
            with self.subTest(lang=lang):
                self.assertEqual(g["all"], ["src", "cat", "fmt", "lang", "year", "panel", "new"])
                self.assertEqual(g["notes"], ["src", "cat", "fmt", "lang", "year", "panel"], "no new note: no bare 'New' heading")
                self.assertEqual(g["notesNew"], ["cat", "new"], "a chosen value keeps its group")
                self.assertEqual(g["none"], [], "nothing found: no bare headings")

    def test_hero_flyer_clicks_and_in_page_links(self):
        for lang in ("en", "es"):
            r = self.result(lang)
            with self.subTest(lang=lang):
                self.assertEqual(r["heroItem"], {"ctrl": True, "shift": True, "openMod": False, "plain": False, "open": True},
                                 "Ctrl/Shift-click: the link's own (a new tab); a plain click: the preview")
                self.assertEqual(r["browse"], {"taken": True, "at": "", "entries": 1, "focus": "lib-main"})
                self.assertEqual(r["browseAddress"], "", "#lib-main never stays in the address")

    def test_phones_show_the_results_button(self):
        for lang in ("en", "es"):
            d = self.result(lang)["done"]
            with self.subTest(lang=lang):
                self.assertEqual(d["label0"], s("library.show_n", lang).replace("{n}", str(len(LISTED))))
                self.assertEqual(d["label"], s("library.show_n", lang).replace("{n}", "6"))
                self.assertEqual(d["labelNone"], s("library.show_none", lang))
                self.assertEqual(d["after"], {"folded": True, "expanded": "false", "focus": "lib-results-h", "errors": []})


# =========================================================================== which list the page shows (round 41b, L2)
LIST_JS = PAGE_JS + r"""
const R = {};
const H = JSON.parse(/<script type="application\/json" id="lib-config"[^>]*>([\s\S]*?)<\/script>/.exec(input.html)[1]).list;
const copy = (o) => JSON.parse(JSON.stringify(o));
const own = copy(input.idx);
const part = (extra) => ({ ...copy(own), items: copy(own.items).filter((d) => d.c === "flyer").slice(0, 1), ...extra });
const OLD = part({}); delete OLD.h;                                                   // a list from before lists said their version
const OLDER = part({ h: "olderolder", updated: "2026-11-18T10:00:00Z" });             // an older one of this kind
const NEWER = part({ h: "newernewer", updated: "2026-11-20T10:00:00Z" });
const TWIN = part({ h: "twintwintw" });                                               // another list of the same data's time
// as many documents as the page's own, with other titles: a newer list, or another one of the same data's time
const retitled = (extra) => ({ ...copy(own), items: copy(own.items).map((d) => ({ ...d, t: "Retitled " + d.t })), ...extra });
// answers: what each request gets, in order (the last one again) — a list, "fail", "hang" or "stall" (an answer whose
// download never ends); kept: the list in the caches (gate: a promise, once set, that a look there waits for)
async function open(answers, { at = "?cat=flyer", kept, caches = true, size = 0 } = {}) {
  const asked = [];
  const p0 = { asked, looks: 0, keep: (list) => { kept = list; } };
  const fetch = (u, o = {}) => {
    const a = answers[Math.min(asked.length, answers.length - 1)];
    asked.push([String(u).replace("https://example.test", ""), o.cache || "default"]);
    if (a === "fail") return Promise.reject(new TypeError("Failed to fetch"));
    if (a === "hang") return new Promise((res, rej) => { if (o.signal) o.signal.addEventListener("abort", () => rej(new Error("aborted"))); });
    return Promise.resolve({ ok: true, json: () => a === "stall" ? new Promise(() => {}) : Promise.resolve(copy(a)) });
  };
  const store = { match: async (u, o) => { p0.looks += 1; if (p0.gate) await p0.gate;
    return kept && o && o.ignoreSearch && u === "/aagrapevine/" + input.pre + "library-index.json" ? { json: () => Promise.resolve(copy(kept)) } : undefined; } };
  const p = page({ html: size ? input.html.replace(/"pageSize":\d+/, '"pageSize":' + size) : input.html, url: "https://example.test/aagrapevine/" + input.pre + "documents/" + at,
                   globals: { SITE: { lang: input.lang, base: "/aagrapevine/" }, fetch, ...(caches ? { caches: store } : {}) },
                   scripts: ["node_modules/minisearch/dist/umd/index.js", "src/assets/js/app.js", "src/assets/js/search.js", "src/assets/js/library.js"] });
  await p.ready();
  await p.tick(10);
  return Object.assign(p0, p);
}
const st = (p) => ({ status: p.$("#lib-status").textContent, n: p.$$("#lib-results .lib-card").length, asks: p.asked.length,
  error: !p.$("#lib-error").hidden, older: !p.$("#lib-older").hidden, errors: p.errors.map(String) });

// 1. its own list: at once, asked for by its version
let p = await open([own]);
R.own = { ...st(p), asked: p.asked, want: [["/aagrapevine/" + input.pre + "library-index.json?v=" + H.h, "default"]] };
// 2. the kept copy of a list from before, then (the late answer, the next request) its own
p = await open([OLD, own]);
R.late = { first: st(p) };
await p.tick(1500);
R.late.then = st(p);
R.late.again = p.asked[1][1];
// …or the late answer, found in the caches (an older worker keeps it there) while the next request still waits
p = await open([OLD, "hang"], { kept: OLD });
await p.tick(3000);
R.lateKept = { first: st(p) };
p.keep(own);
await p.tick(1500);
R.lateKept.then = st(p);
await p.tick(60000);                              // (that request given up: nothing changes)
R.lateKept.end = st(p);
// 3. never a list from before, whatever comes: the error box; "Try again" gets its own
p = await open([OLD], { kept: OLD });
await p.tick(10000);
R.never = { ...st(p), cards: p.$("#lib-results .lib-card.is-fresh") ? "drawn" : "the server's" };
p = await open([OLD, OLD, OLD, OLD, own], { kept: OLD });
await p.tick(10000);
R.retry = { before: st(p) };
p.$("#lib-retry").focus();
p.click(p.$("#lib-retry")); await p.tick(50);
R.retry.after = st(p);
R.retry.focus = p.doc.activeElement && p.doc.activeElement.id;
// 4. an older list of this kind: drawn only once its own could not be had — and the page says so
p = await open([OLDER, OLDER, OLDER, OLDER, own]);
R.older = { first: st(p) };
await p.tick(10000);
R.older.then = st(p);
p.click(p.$("#lib-older-retry")); await p.tick(50);
R.older.after = st(p);
// 5. a newer list than the page (the page itself is a kept copy): at once, no line
p = await open([NEWER]);
R.newer = st(p);
p = await open([NEWER], { at: "" });             // (no filter: the server's cards are not that list's)
R.newerAll = st(p);
// …with as many documents as the page's own list: that list's cards, not the server's
const cardTitles = (p) => p.$$("#lib-results .lib-card h3").map((e) => e.textContent.trim());
p = await open([own], { at: "" });
R.ownAll = { titles: cardTitles(p) };
for (const [k, list] of [["newerSame", retitled({ h: "newersamen", updated: "2026-11-20T10:00:00Z" })], ["twinSame", retitled({ h: "twinsametw" })]]) {
  p = await open([list], { at: "" });
  await p.tick(10000);
  R[k] = { ...st(p), titles: cardTitles(p) };
}
// 6. no answer (offline, no copy from the worker) / a server that never answers: the copy kept in the caches
p = await open(["fail"], { kept: OLDER });
R.failKept = st(p);
p = await open(["fail"], { kept: own });
R.failOwn = st(p);
p = await open(["fail"], { caches: false });
R.failNone = st(p);
p = await open(["hang"], { kept: OLDER });
await p.tick(19000);
R.hang = { before: st(p) };
await p.tick(2000);
R.hang.after = st(p);
// 7. another list of the same time (the code changed between): asked again, then drawn — with the line
p = await open([TWIN]);
await p.tick(10000);
R.twin = st(p);
// 8. the right list is on the device under another address (the plain one, another ?v=), and the signal hangs: after 6 s
R.onDevice = {};
for (const [k, kept] of [["own", own], ["newer", NEWER], ["older", OLDER], ["old", OLD]]) {
  p = await open(["hang"], { kept });
  await p.tick(5500);
  const before = st(p);
  await p.tick(1000);
  const after = st(p);
  await p.tick(12000);                            // (19 s)
  R.onDevice[k] = { before, after, then: st(p) };
}
// …and drawn once: the look that found it is over (the card marked here stands)
const mark = (p) => { p.$("#lib-results .lib-card").setAttribute("data-mark", ""); return p.looks; };
const since = (p, looks) => ({ same: !!p.$("#lib-results .lib-card[data-mark]"), looks: p.looks - looks });
R.once = {};
for (const [k, answers, first, then] of [["kept", ["hang"], own, own], ["late", ["fail"], OLDER, own]]) {
  p = await open(answers, { kept: first });
  p.keep(then);
  await p.tick(7000);
  const looks = mark(p);
  await p.tick(60000);
  R.once[k] = { ...since(p, looks), state: st(p) };
}
// …and the same on a download that stalls after its headers (no 20 s for it): every second, then every 5, then no more
R.stall = {};
for (const [k, kept] of [["own", own], ["newer", NEWER], ["older", OLDER]]) {
  p = await open(["stall"], { kept });
  await p.tick(5500);
  const before = st(p);
  await p.tick(1500);
  R.stall[k] = [before, st(p)];
}
p = await open(["stall"], { kept: OLD });
await p.tick(27000);
R.stall.looks = [p.looks];
await p.tick(130000);
R.stall.looks.push(p.looks);
await p.tick(600000);
R.stall.looks.push(p.looks);
p = await open([OLDER, "stall"], { kept: OLD });  // (the same look after an older answer, asked again for)
await p.tick(27000);
R.stall.again = [p.looks];
await p.tick(130000);
R.stall.again.push(p.looks);
await p.tick(600000);
R.stall.again.push(p.looks);
p = await open(["stall"], {});
await p.tick(100000);
p.keep(own);
await p.tick(5100);
R.stall.slow = st(p);
p = await open(["stall"], { kept: own });        // (a tab in the background)
p.doc.hidden = true;
await p.tick(600000);
R.stall.hidden = [st(p), p.looks];
p.doc.hidden = false;
await p.tick(1100);
R.stall.hidden.push(st(p));
// 9. the good answer comes after the page gave up (an older list drawn, or the error box): the page is drawn again with it
const focusOf = (p) => { const a = p.doc.activeElement; if (!a) return ""; const c = a.closest(".lib-card");
  return c ? c.id + " " + [...c.querySelectorAll("a, button")].indexOf(a) : a.getAttribute("data-rm") || a.id || a.localName; };
const look5 = (p) => p.tick(5100);                // (the next look, 5 s later)
R.after = {};
for (const [k, kept] of [["older", OLDER], ["twin", TWIN], ["error", undefined], ["errorOld", OLD]]) {
  p = await open(["fail"], { kept });
  const first = st(p);
  p.keep(own);
  await look5(p);
  R.after[k] = { first, then: st(p) };
}
// …with the visitor's search (and its index: the new list's), filters, order and view
const most = part({ h: "olderolder", updated: "2026-11-18T10:00:00Z", items: copy(own.items).filter((d) => d.c !== "reports") });
const mine = async (p) => {
  const q = p.$("#lib-q"); q.value = input.word; p.fire(q, "input"); await p.tick(300);
  p.click(p.$('.lib-chip[data-f="src"][data-v="neta"]')); p.click(p.$('.lib-view [data-view="list"]'));
  const sort = p.$("#lib-sort"); sort.value = "az"; p.fire(sort, "change"); await p.tick(10);
};
const all = (p) => ({ ...st(p), titles: cardTitles(p), at: p.win.location.search, q: p.$("#lib-q").value, sort: p.$("#lib-sort").value,
  view: p.$("#lib-results").getAttribute("data-view"), pressed: p.$$('.lib-chip[aria-pressed="true"]').map((c) => c.getAttribute("data-v")) });
p = await open([own], { at: "" });
await mine(p);
R.keeps = { want: all(p) };
p = await open(["fail"], { at: "", kept: most });
await mine(p);
R.keeps.before = all(p);
p.keep(own);
await look5(p);
R.keeps.after = all(p);
R.keeps.entries = p.win.history.length;
// …and "Load more", the keyboard's place (a card's button, a pill, the search box, "Try again" — which hides)
p = await open(["fail"], { at: "", kept: most, size: 3 });
p.click(p.$("#lib-more")); await p.tick(10);
R.more = [p.$$("#lib-results .lib-card").length];
const second = p.$$("#lib-results .lib-card")[1].querySelectorAll("a, button")[1];
second.focus();
const was = focusOf(p);
p.keep(own);
await look5(p);
R.more.push(p.$$("#lib-results .lib-card").length);
R.focus = { card: [was, focusOf(p), p.$(".lib-card.is-fresh") ? "fades in" : "still"] };
for (const [k, sel, at] of [["pill", "#lib-active [data-rm]", "?cat=flyer"], ["search", "#lib-q", ""], ["again", "#lib-older-retry", ""], ["gone", "#lib-results .lib-card .lib-title a", ""]]) {
  const extra = { ...copy(most), items: [{ ...copy(most.items[0]), id: "drive:only-in-the-older" }, ...copy(most.items)] };
  p = await open(["fail"], { at, kept: k === "gone" ? extra : most });
  p.$(sel).focus();
  const was = focusOf(p);
  p.keep(own);
  await look5(p);
  R.focus[k] = [was, focusOf(p)];
}
p = await open(["fail"], {});
p.$("#lib-retry").focus();
p.keep(own);
await look5(p);
R.focus.error = [focusOf(p)];
// …past the box that says nothing matches (the list itself is hidden then), and before its end (a pretend layout)
const noFlyers = part({ h: "olderolder", updated: "2026-11-18T10:00:00Z", items: copy(own.items).filter((d) => d.c !== "flyer") });
R.empty = {};
for (const [k, top] of [["past", -400], ["at", 100]]) {
  p = await open(["fail"], { kept: noFlyers });
  const list = p.$("#lib-results"), box = p.$("#lib-empty"), by = [];
  R.empty[k] = { hidden: [list.hidden, box.hidden] };
  box.getBoundingClientRect = () => box.hidden ? { top: 0, bottom: 0 } : { top, bottom: top + 250 };
  list.getBoundingClientRect = () => list.hidden ? { top: 0, bottom: 0 } : { top, bottom: top + 5250 };
  list.parentNode.getBoundingClientRect = () => ({ top: -900, bottom: top + (list.hidden ? 250 : 5250) });
  p.win.scrollBy = (o) => by.push(o.top);
  p.keep(own);
  await look5(p);
  Object.assign(R.empty[k], { by, n: st(p).n });
}
// …never under a finger or a button that is down, a key, a scroll, an open preview, nor in a hidden tab: the next quiet look
// does it (a pan cancels the finger's pointer, a drag the mouse's: both are down still; an end that never comes: let go)
R.quiet = {};
const at = (p, type, init) => p.fire(p.doc.body, type, init);
const finger = { pointerType: "touch", buttons: 1 }, mouse = { pointerType: "mouse", buttons: 1 };
const pan = (p) => { at(p, "pointerdown", finger); at(p, "touchstart", { touches: [1] }); at(p, "scroll"); at(p, "pointercancel", finger); };
const pressed = (p) => { at(p, "pointerdown", mouse); at(p, "wheel"); at(p, "scroll"); };
for (const [k, on, off] of [["finger", (p) => p.fire(p.doc.body, "pointerdown"), (p) => p.fire(p.doc.body, "pointerup")],
                            ["pan", (p) => { pan(p); p.fire(p.$("#lib-q"), "blur", { bubbles: false }); }, (p) => at(p, "touchend", { touches: [] })],
                            ["two fingers", (p) => { pan(p); at(p, "touchstart", { touches: [1, 2] }); at(p, "touchend", { touches: [2] }); }, (p) => at(p, "touchcancel", { touches: [] })],
                            ["button", pressed, (p) => at(p, "pointerup", { pointerType: "mouse", buttons: 0 })],
                            ["drag", (p) => { at(p, "pointerdown", mouse); at(p, "pointermove", mouse); at(p, "pointercancel", mouse); }, (p) => at(p, "dragend")],
                            ["finger lost, then another", pan, (p) => { at(p, "touchstart", { touches: [1] }); at(p, "touchend", { touches: [] }); }],
                            ["finger lost, the window left", pan, (p) => p.win.dispatchEvent(new p.win.Event("blur"))],
                            ["finger lost, the tab left", pan, (p) => p.doc.dispatchEvent(new p.win.Event("visibilitychange"))],
                            ["button lost, the window left", pressed, (p) => p.win.dispatchEvent(new p.win.Event("blur"))],
                            ["button lost, then moved", pressed, (p) => at(p, "pointermove", { pointerType: "mouse", buttons: 0 })],
                            ["preview", (p) => p.$("#lib-preview").showModal(), (p) => p.$("#lib-preview").close()],
                            ["hidden", (p) => { p.doc.hidden = true; }, (p) => { p.doc.hidden = false; }]]) {
  p = await open(["fail"], { kept: OLDER });
  on(p);
  p.keep(own);
  await p.tick(21000);
  const during = st(p);
  off(p);
  await p.tick(6100);
  R.quiet[k] = [during, st(p)];
}
for (const [k, type] of [["key", "keydown"], ["wheel", "wheel"], ["scroll", "scroll"]]) {
  p = await open(["fail"], { kept: OLDER });
  p.keep(own);
  await p.tick(4600); at(p, type, { key: "ArrowDown" }); await p.tick(500);
  R.quiet[k] = [st(p)];
  await look5(p);
  R.quiet[k].push(st(p));
}
// …for 2 minutes at most, and no more once the page is left or "Try again" has got it
p = await open(["fail"], { kept: OLDER });
await p.tick(121000);
R.end = { looks: p.looks };
await p.tick(60000);
R.end.more = p.looks - R.end.looks;
p.keep(own); await p.tick(20000);
R.end.after = st(p);
p = await open(["fail"], { kept: OLDER });
p.win.dispatchEvent(new p.win.Event("pagehide"));
const then = p.looks;
p.keep(own); await p.tick(20000);
R.end.left = { ...st(p), looks: p.looks - then };
p = await open(["fail", own], { kept: OLDER });
p.click(p.$("#lib-older-retry")); await p.tick(50);
const got = p.looks;
await p.tick(60000);
R.end.again = { ...st(p), looks: p.looks - got };
// (a look under way when "Try again" gets it: not drawn a second time)
let opened;
p = await open(["fail", own], { kept: OLDER });
p.gate = new Promise((r) => { opened = r; });
p.keep(own);
await look5(p);
p.click(p.$("#lib-older-retry")); await p.tick(1500);
const marks = mark(p);
opened(); await p.tick(50);
R.end.inFlight = { ...st(p), ...since(p, marks) };
// (a hidden tab's time is not counted)
p = await open(["fail"], { kept: OLDER });
p.doc.hidden = true;
await p.tick(600000);
p.keep(own);
p.doc.hidden = false;
await look5(p);
R.end.hidden = st(p);
// ("Try again" under way: one look, its own — after its 6 s)
p = await open(["fail", "hang"], { kept: OLDER });
p.click(p.$("#lib-older-retry"));
p.keep(own); await p.tick(5500);
R.end.trying = [p.$$("#lib-results .lib-card").length];
await p.tick(1000);
R.end.trying.push(st(p));
out(R);
"""


class WhichList(unittest.TestCase):
    """(round 41b, L2) On a weak signal the round-41 page was filled from the OLD Library's list, kept on the device under
    the same address ("1 matching document" for 34 flyers), and nothing said so. The page names the list it was built
    with (lib-config `list`), asks for it by its version and never draws one older than itself while its own can be had
    — and never one from before lists said their version."""

    R: dict = {}

    def result(self, lang: str) -> dict:
        if lang not in WhichList.R:
            b = built(self)
            pre = "es/" if lang == "es" else ""
            if not (ROOT / "node_modules" / "minisearch").is_dir():
                self.skipTest("minisearch is not installed (npm ci)")
            page = re.sub(r"<noscript>.*?</noscript>", "", b[f"/{pre}documents/"], flags=re.S)
            WhichList.R[lang] = run_js(self, LIST_JS, data={"html": page, "idx": json.loads(b[f"/{pre}library-index.json"]),
                                                             "pre": pre, "lang": lang, "word": "Panel"}, needs_modules=False, timeout=300)
        return WhichList.R[lang]

    @staticmethod
    def words(lang: str, n: int, match: bool = True) -> str:
        key = ("library.count_match" if match else "library.count_all") if n != 1 else ("library.count_match_one" if match else "library.count_one")
        return s(key, lang).replace("{n}", str(n))

    def state(self, lang: str, flyers: int | None, asks: int, error: bool = False, older: bool = False) -> dict:
        """The page after `asks` requests: `flyers` drawn (None: the server's own cards and count stand)"""
        return {"status": self.words(lang, flyers) if flyers is not None else self.words(lang, len(LISTED), match=False),
                "n": flyers if flyers is not None else len(LISTED), "asks": asks, "error": error, "older": older, "errors": []}

    def test_the_page_names_its_own_list(self):
        for lang, pre in (("en", ""), ("es", "es/")):
            b = built(self)
            cfg = json.loads(re.search(r'<script type="application/json" id="lib-config"[^>]*>(.*?)</script>', b[f"/{pre}documents/"], re.S).group(1))
            idx = json.loads(b[f"/{pre}library-index.json"])
            with self.subTest(lang=lang):
                self.assertRegex(idx["h"], r"^[0-9a-f]{10}$")
                self.assertEqual(cfg["list"], {"h": idx["h"], "at": idx["updated"]})
                self.assertEqual(cfg["index"], f"/{pre}library-index.json")
                self.assertNotEqual(idx["h"], json.loads(built(self, "drive")[f"/{pre}library-index.json"])["h"], "another list")

    def test_the_version_is_the_lists_content(self):
        r = run_js(self, r"""
          const db = (updated, title) => ({ pdfs: { updated, items: [] }, drive: { updated, items: [{ ...input.file, title, i18n: { title: { en: title, es: title } } }] } });
          const stamp = (d, lang = "en") => filters.libIndexStamp(d, lang, {}, {});
          out({ a: stamp(db("2026-11-19T10:00:00Z", "One")), b: stamp(db("2026-11-20T10:00:00Z", "One")),
                c: stamp(db("2026-11-20T10:00:00Z", "Two")), json: JSON.parse(filters.libIndexJson(db("2026-11-19T10:00:00Z", "One"), "en", {}, {})).h });
        """, data={"file": DRIVE[0]}, now=NOW)
        self.assertEqual(r["a"]["h"], r["b"]["h"], "a sync that changes nothing in the list: the same version")
        self.assertEqual((r["a"]["at"], r["b"]["at"]), ("2026-11-19T10:00:00Z", "2026-11-20T10:00:00Z"))
        self.assertNotEqual(r["b"]["h"], r["c"]["h"])
        self.assertEqual(r["json"], r["a"]["h"])

    def test_its_own_list_is_asked_for_by_its_version(self):
        for lang in ("en", "es"):
            own = dict(self.result(lang)["own"])
            with self.subTest(lang=lang):
                self.assertEqual(own.pop("asked"), own.pop("want"))
                self.assertEqual(own, self.state(lang, 6, 1))

    def test_a_list_from_before_is_never_drawn(self):
        for lang in ("en", "es"):
            r = self.result(lang)
            with self.subTest(lang=lang):
                self.assertEqual(r["late"]["first"], self.state(lang, None, 1), "the server's own cards stay meanwhile")
                self.assertEqual(r["late"]["then"], self.state(lang, 6, 2))
                self.assertEqual(r["late"]["again"], "no-cache", "past the HTTP cache")
                self.assertEqual(r["lateKept"]["first"], self.state(lang, None, 2))
                self.assertEqual(r["lateKept"]["then"], self.state(lang, 6, 2), "the late answer an older worker kept")
                self.assertEqual(r["lateKept"]["end"], self.state(lang, 6, 2))
                self.assertEqual(r["never"], {**self.state(lang, None, 4, error=True), "cards": "the server's"})
                self.assertEqual(r["retry"]["before"], self.state(lang, None, 4, error=True))
                self.assertEqual(r["retry"]["after"], self.state(lang, 6, 5))
                self.assertEqual(r["retry"]["focus"], "lib-results-h", "the pressed button hides: the keyboard's place stays there")

    def test_an_older_list_only_when_its_own_cannot_be_had(self):
        for lang in ("en", "es"):
            r = self.result(lang)
            with self.subTest(lang=lang):
                self.assertEqual(r["older"]["first"], self.state(lang, None, 1))
                self.assertEqual(r["older"]["then"], self.state(lang, 1, 4, older=True), "and the page says so")
                self.assertEqual(r["older"]["after"], self.state(lang, 6, 5))
                self.assertEqual(r["failKept"], self.state(lang, 1, 1, older=True))
                self.assertEqual(r["failOwn"], self.state(lang, 6, 1), "offline: its own, kept")
                self.assertEqual(r["failNone"], self.state(lang, None, 1, error=True))
                self.assertEqual(r["hang"]["before"], self.state(lang, None, 1))
                self.assertEqual(r["hang"]["after"], self.state(lang, 1, 1, older=True), "no answer in 20 s")
                page = built(self)[f"/{'es/' if lang == 'es' else ''}documents/"]
                box = re.search(r'<div id="lib-older"[^>]* role="status" hidden(?:="")?>.*?</div>', page, re.S)
                self.assertTrue(box, "the line, hidden until it is true")
                self.assertIn(s("library.older_list", lang), box.group(0))
                self.assertIn(s("library.retry", lang), box.group(0))

    def test_a_newer_list_than_the_page_at_once(self):
        for lang in ("en", "es"):
            r = self.result(lang)
            with self.subTest(lang=lang):
                self.assertEqual(r["newer"], self.state(lang, 1, 1))
                self.assertEqual(r["newerAll"], {**self.state(lang, 1, 1), "status": self.words(lang, 1, match=False)},
                                 "no filter: the list's own cards, not the server's")
                # …also when it has exactly as many documents (nothing but the version tells the two lists apart)
                server = r["ownAll"]["titles"]
                self.assertEqual(len(server), len(LISTED))
                for k, asks, line in (("newerSame", 1, False), ("twinSame", 4, True)):
                    got = dict(r[k])
                    self.assertEqual(sorted(got.pop("titles")), sorted("Retitled " + x for x in server), k)
                    self.assertEqual(got, self.state(lang, None, asks, older=line), k)
                # (third look: neither the page's own nor newer — it may not be the newest, and the page says so)
                self.assertEqual(r["twin"], self.state(lang, 1, 4, older=True))
                # (fourth look: it came from the network — the line says nothing of a copy on the device)
                self.assertNotRegex(s("library.older_list", lang), "device|dispositivo|cop(y|ia)")

    def test_the_right_list_on_the_device_after_six_seconds(self):
        """(third look) …under another address than the one asked for: it showed only once the request was given up, 20 s."""
        for lang in ("en", "es"):
            r = self.result(lang)["onDevice"]
            nothing = self.state(lang, None, 1)
            with self.subTest(lang=lang):
                self.assertEqual(r["own"], {"before": nothing, "after": self.state(lang, 6, 1), "then": self.state(lang, 6, 1)})
                self.assertEqual(r["newer"], {"before": nothing, "after": self.state(lang, 1, 1), "then": self.state(lang, 1, 1)})
                for k in ("older", "old"):
                    self.assertEqual(r[k], {"before": nothing, "after": nothing, "then": nothing}, "never an older one before the request is given up")
                for k in ("kept", "late"):
                    self.assertEqual(self.result(lang)["once"][k], {"same": True, "looks": 0, "state": self.state(lang, 6, 1)},
                                     "drawn once, and looked for no more")

    def test_a_download_that_stalls_after_its_headers(self):
        """(fourth look) It was looked for every second for as long as the page was open, also in a hidden tab."""
        for lang in ("en", "es"):
            r = self.result(lang)["stall"]
            nothing = self.state(lang, None, 1)
            with self.subTest(lang=lang):
                self.assertEqual(r["own"], [nothing, self.state(lang, 6, 1)])
                self.assertEqual(r["newer"], [nothing, self.state(lang, 1, 1)])
                self.assertEqual(r["older"], [nothing, nothing])
                for first, slow, end in (r["looks"], r["again"]):
                    self.assertIn(first, range(18, 24), "every second for 20 s")
                    self.assertIn(slow - first, range(20, 28), "then every 5 s")
                    self.assertEqual(end, slow, "2 minutes")
                self.assertEqual(r["slow"], self.state(lang, 6, 1), "the good answer at the slow pace")
                self.assertEqual(r["hidden"], [nothing, 0, self.state(lang, 6, 1)], "a hidden tab: nothing until it is shown")

    def test_a_good_answer_after_the_page_gave_up(self):
        """(third look) It was kept in the cache, and the open page stayed with the older list, or the error box."""
        for lang in ("en", "es"):
            r = self.result(lang)
            own = self.state(lang, 6, 1)
            with self.subTest(lang=lang):
                for k in ("older", "twin"):
                    self.assertEqual(r["after"][k], {"first": self.state(lang, 1, 1, older=True), "then": own}, k)
                for k in ("error", "errorOld"):
                    self.assertEqual(r["after"][k], {"first": self.state(lang, None, 1, error=True), "then": own}, k)
                # the visitor's search — answered from the new list's own index —, filters, order and view; no history entry
                k = r["keeps"]
                self.assertEqual({**k["after"], "asks": 1}, {**k["want"], "asks": 1})
                self.assertEqual((k["after"]["q"], k["after"]["sort"], k["after"]["view"], k["after"]["pressed"], k["entries"]), ("Panel", "az", "list", ["neta"], 1))
                self.assertGreater(k["after"]["n"], k["before"]["n"], "reports, which only the new list has")
                self.assertTrue(k["before"]["older"])
                self.assertEqual(r["more"], [6, 6], "Load more: as many cards as before")

    def test_the_keyboards_place_stays_when_the_list_is_drawn_again(self):
        for lang in ("en", "es"):
            f = self.result(lang)["focus"]
            with self.subTest(lang=lang):
                before, after, look = f["card"]
                self.assertRegex(before, r"^doc-\S+ 1$")
                self.assertEqual((after, look), (before, "still"), "the same button of the same card; no fade-in")
                self.assertEqual(f["pill"], ["cat:flyer", "cat:flyer"])
                self.assertEqual(f["search"], ["lib-q", "lib-q"])
                self.assertEqual(f["again"], ["lib-older-retry", "lib-results-h"])
                self.assertEqual(f["gone"], ["doc-drive-only-in-the-older 0", "lib-results-h"])
                self.assertEqual(f["error"], ["lib-results-h"])

    def test_past_the_box_that_says_nothing_matches(self):
        """(fourth look) The list is hidden then, its place 0: the list drawn late threw what is read past it away."""
        for lang in ("en", "es"):
            r = self.result(lang)["empty"]
            with self.subTest(lang=lang):
                self.assertEqual(r["past"], {"hidden": [True, False], "by": [5000], "n": 6})
                self.assertEqual(r["at"], {"hidden": [True, False], "by": [], "n": 6})

    def test_never_drawn_again_under_the_visitors_hand(self):
        for lang in ("en", "es"):
            r = self.result(lang)["quiet"]
            self.assertGreaterEqual(set(r), {"finger", "pan", "button", "drag", "preview", "hidden", "key", "wheel", "scroll"})
            for k in r:
                with self.subTest(lang=lang, what=k):
                    self.assertEqual(r[k], [self.state(lang, 1, 1, older=True), self.state(lang, 6, 1)])

    def test_the_look_ends(self):
        for lang in ("en", "es"):
            r = self.result(lang)["end"]
            older = self.state(lang, 1, 1, older=True)
            with self.subTest(lang=lang):
                self.assertLessEqual(r["looks"], 26, "one every 5 s")
                self.assertGreater(r["looks"], 20)
                self.assertEqual((r["more"], r["after"]), (0, older), "2 minutes")
                self.assertEqual(r["left"], {**older, "looks": 0}, "the page is left")
                self.assertEqual(r["again"], {**self.state(lang, 6, 2), "looks": 0}, "Try again has got it")
                self.assertEqual(r["inFlight"], {**self.state(lang, 6, 2), "same": True, "looks": 0}, "a look under way then")
                self.assertEqual(r["hidden"], self.state(lang, 6, 1), "10 minutes in a hidden tab")
                self.assertEqual(r["trying"], [1, self.state(lang, 6, 2)])


# =========================================================================== a deck in the list view
class DeckInTheList(unittest.TestCase):
    """(round 41 review) A deck's first slide (16:9, shown whole) in the list view — a phone's — came out about 66 × 37
    px in the row's narrow upright column. The slide now fills the column's width, and the column (is-deck: the page's
    card and library.js's, ThePage.test_the_cards and Script) takes what the card can spare beside the text — the
    card's width less what the row's buttons need with the main one's word ("Preview" / "Vista previa") at its full
    padding: more than at the card width below which the list drops that word —, from the usual column up to the
    Portfolio's 8rem phone thumbnail (tests/browser/test_r41_documents.py measures the word's room and the slide)."""

    def test_the_column_takes_what_the_card_can_spare(self):
        css = read("src", "assets", "css", "areas", "library.css")

        def rule(sel: str) -> str:
            m = re.search(r"^" + re.escape(sel) + r" \{([^}]*)\}", css, re.M)
            self.assertIsNotNone(m, sel)
            return m.group(1)

        base = float(re.search(r"width:\s*([\d.]+)rem", rule('.lib-results[data-view="list"] .lib-media')).group(1))
        narrow = float(re.search(r'@container \(width < ([\d.]+)rem\) \{\s*\.lib-results\[data-view="list"\] \.lib-btn-main', css).group(1))
        m = re.search(r"width:\s*clamp\(([\d.]+)rem,\s*100cqi - ([\d.]+)rem,\s*([\d.]+)rem\)",
                      rule('.lib-results[data-view="list"] .lib-card.is-deck .lib-media'))
        self.assertIsNotNone(m, "the deck's column: clamp(the usual, the card less the text's room, 8rem)")
        lo, text, hi = map(float, m.groups())
        self.assertEqual(lo, base, "never narrower than the other rows' column")
        self.assertGreater(text, narrow - base, "the text keeps more room than where the main button's word goes")
        self.assertEqual(hi, 8.0, "at most the Portfolio's phone thumbnail (w-32)")
        self.assertIn(".lib-card { container-type: inline-size; }", css, "100cqi: the card's width")
        # the slide across the column's whole width: the list view's padding, after it, left out at the sides
        fit = '.lib-results[data-view="list"] .lib-card.is-deck .lib-media > .lib-th-fit'
        self.assertIn("padding-inline: 0;", rule(fit))
        self.assertLess(css.index('.lib-results[data-view="list"] .lib-media > .lib-th-fit {'), css.index(fit + " {"))


# =========================================================================== no link to the old pages
OLD = re.compile(r"""["'`}]/(?:es/)?(?:library|portfolio)/|["'`]#docs-""")
STUBS = {"library/index.html", "es/library/index.html", "portfolio/index.html", "es/portfolio/index.html"}
# the text files a build writes (pages, feeds, sitemap, llms.txt, robots.txt, JSON indexes, scripts, styles, the
# manifest, calendars, captions, icons) — not pictures, fonts or the WebAssembly
TEXT = {".html", ".xml", ".txt", ".json", ".js", ".mjs", ".css", ".webmanifest", ".ics", ".vtt", ".svg"}
SITE_HOSTS = ("neta65.github.io", "grapevine.neta65.org")   # the first address, which forwards; the site's own (site.url)


def old_links(site: Path, prefix: str = PREFIX) -> tuple[list[str], list[str]]:
    """Every link to /library/ or /portfolio/ (+ /es/) or to a #docs- anchor in the built site's text files but the
    forwarding pages themselves → (["file: the link", …], [every file read]). A link is the site's own path where a
    link starts — after a quote, a bracket, a space, "=", ">" or a line's start (an attribute, JSON, JSON-LD, a
    script's string, Markdown, an iCalendar URL:) — or after the site's own address; never a file's name
    (library.js, /library-index.json) nor another site's /library/. In a page, any attribute that links one too (the
    check's first rule, another site's included)."""
    p = re.escape(prefix.rstrip("/"))
    hosts = "|".join(re.escape(h) for h in SITE_HOSTS)
    path = re.compile(r"""(?:^|(?<=[\s"'`(\[=>,])|https?://(?:""" + hosts + r"))(?:" + p + r")?/(?:es/)?(?:library|portfolio)/"
                      r"""|(?<=[/"'`(=])#docs-""", re.M)
    attr = re.compile(r'(?:href|src|action|content)="[^"]*?/(?:library|portfolio)/[^"]*"|href="[^"]*#docs-')
    found, read = [], []
    for f in sorted(site.rglob("*")):
        rel = f.relative_to(site).as_posix()
        if not f.is_file() or f.suffix.lower() not in TEXT or rel in STUBS:
            continue
        read.append(rel)
        text = f.read_text(encoding="utf-8", errors="replace")
        for m in [*path.finditer(text), *(attr.finditer(text) if f.suffix == ".html" else [])]:
            found.append(f"{rel}: {text[max(0, m.start() - 40):m.end() + 40].strip()[:140]}")
    return found, read


class NoOldLinks(unittest.TestCase):
    def test_no_code_links_the_old_pages(self):
        # (comments may tell the story — "(/library/)" —, a string never makes a link to them)
        found = []
        files = [ROOT / "eleventy.config.js", *(ROOT / "src").rglob("*.*"), *(ROOT / "eleventy").rglob("*.js"),
                 *(ROOT / "scripts").rglob("*.py"), *(ROOT / "scripts").rglob("*.mjs")]
        for f in files:
            if f.suffix not in (".js", ".mjs", ".njk", ".py", ".json", ".html", ".md") or "cache" in f.parts or "vendor" in f.parts:
                continue
            if f.name in ("library-redirect.njk", "portfolio-redirect.njk"):
                continue
            for n, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if OLD.search(line):
                    found.append(f"{f.relative_to(ROOT).as_posix()}:{n}: {line.strip()[:120]}")
        self.assertGreater(len(files), 100)
        self.assertEqual(found, [])

    def test_the_built_site_links_neither_old_page(self):
        """The whole site as GitHub Pages builds it (the day's data and the committee's files: DATA_TESTS) — no link to
        /library/ or /portfolio/, no #docs- anchor, but the two forwarding pages themselves (which link /documents/):
        in every text file it writes, not only the pages (round 41 review)."""
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from site_build import cached_build
        b = cached_build({"PATH_PREFIX": PREFIX, "I18N_STRICT": "1", "ONLY": None})
        if b.returncode != 0:
            self.fail(f"the build failed:\n{b.stderr[-3000:]}")
        site = Path(b.site)
        found, read = old_links(site)
        self.assertGreater(len([r for r in read if r.endswith(".html")]), 300)
        for rel in ("feed.xml", "es/feed.xml", "sitemap.xml", "llms.txt", "robots.txt", "search-index.json", "es/search-index.json",
                    "library-index.json", "videos-index.json", "sw.js", "manifest.webmanifest", "es/manifest.webmanifest",
                    "events.ics", "assets/js/library.js"):
            self.assertIn(rel, read, "a text file the scan must read")
        self.assertEqual(found[:20], [])
        for rel in ("documents/index.html", "es/documents/index.html", "library/index.html", "portfolio/index.html"):
            self.assertTrue((site / rel).is_file(), rel)
        # …and the files that list the site's pages list the new one
        for rel in ("sitemap.xml", "llms.txt", "search-index.json", "es/search-index.json"):
            self.assertIn("/documents/", (site / rel).read_text(encoding="utf-8"), rel)

    def test_the_scan_finds_a_link_in_any_text_file(self):
        """(round 41 review) old_links, the built-site check's scan, on a made-up site: a link in a feed, llms.txt, the
        sitemap, a search index, sw.js, the manifest, a calendar, a page's JSON-LD or script — each found; a file's
        name, another site's /library/ and the forwarding pages are not links to the old pages."""
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            files = {
                "feed.xml": "<item><link>https://grapevine.neta65.org/library/</link></item>",
                "llms.txt": "- [Library](https://neta65.github.io/aagrapevine/es/library/): old",
                "sitemap.xml": "<loc>https://neta65.github.io/aagrapevine/portfolio/</loc>",
                "search-index.json": '[{"u":"/aagrapevine/library/?col=gvr-kit","t":"Library"}]',
                "sw.js": "const OLD = '/aagrapevine/portfolio/';",
                "manifest.webmanifest": '{"shortcuts":[{"url":"/aagrapevine/es/portfolio/"}]}',
                "events.ics": "URL:https://grapevine.neta65.org/aagrapevine/documents/#docs-flyers",
                "about/index.html": '<script type="application/ld+json">{"url":"https://grapevine.neta65.org/library/"}</script>'
                                    "<button x-on:click=\"location.href='/aagrapevine/portfolio/'\">x</button>",
                "es/about/index.html": '<a href="/aagrapevine/es/documents/#docs-notes">x</a>',
                # not links to the old pages: the forwarding pages, files' names, another site's path in text
                "library/index.html": '<a id="go" href="/aagrapevine/documents/">/aagrapevine/library/</a>',
                "documents/index.html": '<script src="/aagrapevine/assets/js/library.js"></script> /aagrapevine/library-index.json'
                                        " https://www.aa.org/library/ (as text)",
                "assets/a.png": "/aagrapevine/library/",
            }
            for rel, text in files.items():
                (site / rel).parent.mkdir(parents=True, exist_ok=True)
                (site / rel).write_text(text, encoding="utf-8")
            found, read = old_links(site)
        self.assertNotIn("library/index.html", read)
        self.assertNotIn("assets/a.png", read)
        hit = sorted({f.split(":")[0] for f in found})
        self.assertEqual(hit, sorted(["feed.xml", "llms.txt", "sitemap.xml", "search-index.json", "sw.js", "manifest.webmanifest",
                                      "events.ics", "about/index.html", "es/about/index.html"]))
        self.assertEqual(len([f for f in found if f.startswith("about/index.html")]), 2, "JSON-LD and the script's string")


# =========================================================================== the guides describe Home as it is
GUIDES = [ROOT / "README.md", *sorted((ROOT / "how-to").glob("*.md")), *sorted((ROOT / "docs").glob("*.md"))]


class Guides(unittest.TestCase):
    """Round 41 review: Home has had no tiles of the committee's files since November 2026 (its *More on this site* row
    links Documents and Photos), and since round 41 one Documents tile and tab where the Library's and the Portfolio's
    were — so no guide sends the committee to look for a Drive file on Home, and the README names Home's tiles and the
    committee tabs as the templates make them. It judges the documentation: listed in scripts/ops/gate_tests.py
    CONTENT_TESTS, so the publish gate does not run it."""

    # "the home tiles", "the home page tiles", "Home's newest uploads", "Home's What's New", "the newest pictures are
    # on the home page …" — every way the guides of origin/main (58cc42a) put a committee file on Home
    ON_HOME = re.compile(r"(?i)\bhome(?: page)?(?:['’]s)?[- ]tiles?\b"
                         r"|\bhome(?: page)?['’]s (?:newest|latest|recent|what['’]s new)\b"
                         r"|\bhome(?: page)?['’]s [^.;]{0,40}\buploads\b"
                         r"|\b(?:newest|latest) (?:pictures|photos|files|uploads)\b[^.;]{0,30}\bon (?:the )?home\b")

    def test_no_guide_puts_the_committee_files_on_home(self):
        # (photos-slides-reports.md §7.6 tells the story: "Before, "Shared by the committee" showed the 6 newest")
        for line in ("the newest pictures are on the home page tiles", "among Home's newest uploads", "Home's What's New",
                     "only on the home tiles, in What's New", "| Home tiles | Monthly"):
            self.assertRegex(line, self.ON_HOME)
        for line in ("on the home page (\"Upcoming events\")", "Home's *More on this site* row links it",
                     "on the home page under \"Pinned on the Bulletin\""):
            self.assertNotRegex(line, self.ON_HOME)
        found = []
        for f in GUIDES:
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                if self.ON_HOME.search(line) or ("Shared by the committee" in line and "Before" not in line):
                    found.append(f"{f.relative_to(ROOT).as_posix()}:{n}: {line.strip()[:120]}")
        self.assertGreater(len(GUIDES), 20)
        self.assertEqual(found, [])

    def test_the_readme_names_homes_tiles_and_the_committee_tabs_as_built(self):
        njk = read("src", "pages", "index.njk")
        # (round 43) Presentations — by the name GVR / RLV 101's own button has for its section — and Games: eight tiles
        tiles = [s(k, "en") for k in re.findall(r'key: "([\w.]+)"', re.search(r"set moreLinks = \[(.*?)\]", njk, re.S).group(1))]
        self.assertEqual(tiles, ["Bulletin", "Documents", "Presentations", "Games", "Published writers", "Photos", "Instagram", "Stay updated"])
        js = read("eleventy", "filters", "committee.js")
        bar = re.search(r"const pages = \[(.*?)\];", js, re.S).group(1)     # (the file's only list of that name: the tabs)
        tabs = [s("committee.subnav." + k, "en") for k in re.findall(r'key: "(\w+)"', bar)]
        self.assertEqual(tabs, ["Meetings", "Events", "Documents", "Photos", "Bulletin", "Games", "Tracker"])
        readme = re.sub(r"\s+", " ", read("README.md"))
        more = re.findall(r"\*\*More on this site\*\* \(([^)—]+?) ?[)—]", readme)
        self.assertTrue(more, "the README lists Home's More on this site")
        for m in more:
            self.assertEqual(m.split(", "), tiles)
        bars = 0
        for f in GUIDES:
            text = re.sub(r"\s+", " ", f.read_text(encoding="utf-8"))
            for m in re.finditer(r"Meetings · Events · [^)|;—(*]+", text):
                items = [w.strip() for w in m.group(0).split(" · ")]
                if "Photos" in items:          # (README's "Meetings · Events · Home" names pages, not the tabs)
                    bars += 1
                    self.assertEqual(items, tabs, f"{f.relative_to(ROOT).as_posix()}: {m.group(0)}")
        self.assertGreaterEqual(bars, 4)


if __name__ == "__main__":
    unittest.main()
