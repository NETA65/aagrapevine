"""Round 46 — the General Service Conference's documents on /documents/ (owner, December 10, 2026: "I also added a new
folder called 77gsc and placed some documents in there. can you make sure a new filter is created on documents page
properly to view 77th gsc docs"). Until then such a folder was the Documents type "folder-77gsc", named "77gsc"; now the
General Service Conference is one of the committee's own document types, one per Conference: scripts/sync/drive.py
(CATEGORY_SYNONYMS["gsc"], category_for, gsc_number → extra.gsc), eleventy/conference.js (the type "gsc-77" and its
words), eleventy/filters/library.js (driveType, catLabel, catShort, catRank, the quick collection "gsc"),
committee.js (documentTabs), src/pages/documents.njk + src/assets/js/library.js (the page), search.js (BILINGUAL),
scripts/notify/send_digest.py (the e-mail's row label). tests/browser/test_r46_gsc.py does the page in Chrome.

  * FolderNames   — category_for: every way of naming a Conference folder ("77gsc" — no word boundary between the
                    number and the letters —, "77 GSC", "77th GSC", "GSC 77", "gsc77", "General Service Conference",
                    "77th General Service Conference", "Conferencia de Servicios Generales", "77.ª Conferencia …",
                    "CSG", "77csg") is "gsc"; a word that only contains the letters ("msgsc", "bgsc", "gscs", "a77gsc")
                    is not; the older names mean what they meant ("Notes", "Booth photos", "Fotos del taller" …); the
                    first word still wins ("GSC reports" a Conference's, "Reports from the GSC" reports).
  * ConferenceNumber — gsc_number: the number beside the name, else its one year ("GSC 2027" → 77), else none.
  * Items         — build_item: a file of "77gsc" is the category gsc with extra.gsc 77; a picture there stays a
                    Documents-page file (never an album); a folder without a number has no extra.gsc; a Spanish
                    Conference folder hints Spanish titles (lang_prior: "77csg", "csg77" too — the words as
                    category_for reads them).
  * Words         — eleventy/conference.js ordinal (English 1st 2nd 3rd 4th 11th 12th 13th 21st 22nd 23rd 77th 78th
                    101st 111th 112th, Spanish "77.ª"); the type's words in both languages (libCatLabel / libCatShort:
                    "77th General Service Conference" / "77th GSC", "77.ª Conferencia de Servicios Generales" /
                    "77.ª CSG"; without a number "General Service Conference" / "GSC"); its icon, "landmark", a Lucide
                    icon the build has; the Type filter's order (the committee's types, the Conferences the newest first,
                    the folders of their own, "other" last); the quick collection on the newest Conference only; the
                    plain "gsc" type for a folder without a number.
  * Digest        — send_digest.py: the e-mail's row label "77th GSC" / "77.ª CSG" (no number: "GSC" / "CSG").
  * Tabs          — committee.js documentTabs: a Conference's tab ("gsc-77", its words, the landmark), after the
                    built-in tabs, the newest Conference first, before the folders of their own; docTeaser's "Latest
                    upload" on it.
  * ThePage       — /documents/ + /es/documents/ built on made-up files (the clock stopped on December 10, 2026): the
                    Type chips ("77th General Service Conference 2", "76th …"), the quick collection "77th GSC" (data-n:
                    four over three on a desktop, library.css; its line spells the Conference out), the cards' badge
                    (the short name, the whole name for screen readers), the list without JavaScript (#lib-all by
                    type), the JSON (cats, `co` "s", the search
                    words), lib-config (catShort, catIcons, known), the icons for library.js, the members' box ("77gsc");
                    "77gsc" never a type; the hero's "Latest upload" card on a Conference's file links ?cat=gsc-77
                    and names it; the site search's entries (the Conference's whole and short names in both
                    languages); What's New's label "77th GSC" (the whole name for screen readers).
  * SiteSearchRank — /search/'s own index (search.js kit.siteIndex) of the build's entries, among 21 others with
                    "Conference" / "Conferencia" in their titles: "conference", "conferencia", "General Service
                    Conference", "gsc", "csg" list the Conference's files among the 20 rows the page draws first.
  * Script        — library.js on that very page (tests/fakedom.py): its cards are the page's (renderCard ↔ docCard);
                    ?cat=gsc-77 lists the Conference; ?cat=folder-77gsc and ?cat=77gsc land on ?cat=gsc-77; ?cat=gsc on
                    every Conference; the Portfolio's #docs-gsc-77; ?col=gsc the newest Conference; "conferencia",
                    "csg" and "GSC" find the files on the English page, "conference" on the Spanish one.
  * Docs          — (documentation: scripts/ops/gate_tests.py CONTENT_TESTS) config/site.yml's Drive comment, the
                    guides and docs/DATA_SCHEMA.md name the Conference's folder; data/translations/overrides.yml
                    gives the 77th Conference's two files their Spanish titles by hand.

    python -m unittest tests.test_r46_gsc -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fakedom import PAGE_JS  # noqa: E402
from nodejs import run_js  # noqa: E402
from scripts.notify import send_digest as SD  # noqa: E402
from scripts.sync import drive as D  # noqa: E402
from scripts.sync.drive_listing import Entry  # noqa: E402
from test_r41_documents import cards, crawled, drive, s, words  # noqa: E402  (functions only: no test class)

NOW = "2026-12-10T18:00:00Z"
PREFIX = "/aagrapevine/"
PDF, IMG = "application/pdf", "image/png"


def nth(n: int, lang: str) -> str:
    return f"{n}.ª" if lang == "es" else f"{n}th"


def label(n: int, lang: str) -> str:
    return s("library.cat.gsc_n", lang).replace("{nth}", nth(n, lang))


def short(n: int, lang: str) -> str:
    return s("library.cat.gsc_short_n", lang).replace("{nth}", nth(n, lang))


# =========================================================================== the Drive sync: drive.py
class FolderNames(unittest.TestCase):
    def test_every_name_of_a_conference_folder(self):
        for name in ("77gsc", "77GSC", "77 GSC", "77th GSC", "77thgsc", "GSC 77", "gsc77", "GSC", "gsc", "General Service Conference",
                     "77th General Service Conference", "Conferencia de Servicios Generales", "CONFERENCIA DE SERVICIOS GENERALES",
                     "77.ª Conferencia de Servicios Generales", "77ª Conferencia de Servicios Generales", "CSG", "77csg", "CSG 77",
                     "GSC 2027", "2027 GSC", "GSC-77", "77_gsc", "GSC reports", "CSG fotos"):
            with self.subTest(name=name):
                self.assertEqual(D.category_for(name), "gsc")

    def test_a_word_that_only_contains_the_letters(self):
        # "77gsc" has no word boundary between the number and the letters: only a number may be glued on
        for name in ("msgsc", "bgsc", "gscs", "a77gsc", "Panel77gsc", "csgx", "Conference", "Conferencia", "Conference calls",
                     "Service", "General", "Newsletter", "Misc"):
            with self.subTest(name=name):
                self.assertIsNone(D.category_for(name))

    def test_the_older_names_mean_what_they_meant(self):
        for name, cat in (("Notes", "notes"), ("Meeting Notes", "notes"), ("Fotos 2027", "photos"), ("Informes-Reports", "reports"),
                          ("Treasurer reports", "reports"), ("Booth photos", "booth"), ("Fotos del taller", "photos"),
                          ("Taller de fotos", "workshops"), ("Reports and Notes", "reports"), ("Notes & Reports", "notes"),
                          ("Stand-up", "booth"), ("Report Cards", "reports"), ("BOLETIN 2027", "announcements"),
                          ("Sign-up sheets", "forms"), ("flyers", "flyers"), ("slides", "slides"), ("Responses", None),
                          ("Agendas", None), ("Archive", None),
                          # the first word still wins, both ways
                          ("Reports from the GSC", "reports"), ("Notas de la CSG", "notes"), ("Fotos de la Conferencia de Servicios Generales", "photos")):
            with self.subTest(name=name):
                self.assertEqual(D.category_for(name), cat)


class ConferenceNumber(unittest.TestCase):
    def test_the_number_beside_the_name(self):
        for name, n in (("77gsc", 77), ("77 GSC", 77), ("77th GSC", 77), ("77thgsc", 77), ("GSC 77", 77), ("gsc77", 77), ("GSC-77", 77),
                        ("77th General Service Conference", 77), ("77.ª Conferencia de Servicios Generales", 77),
                        ("77ª Conferencia de Servicios Generales", 77), ("77csg", 77), ("CSG 77", 77), ("78gsc", 78), ("1st GSC", 1),
                        ("GSC No. 77", 77), ("101st GSC", 101)):
            with self.subTest(name=name):
                self.assertEqual(D.gsc_number(name), n)

    def test_a_year_is_that_years_conference(self):
        # the 1st Conference met in 1951: 2027 → the 77th
        for name, n in (("GSC 2027", 77), ("2027 GSC", 77), ("General Service Conference 2026", 76), ("CSG 1951", 1)):
            with self.subTest(name=name):
                self.assertEqual(D.gsc_number(name), n)

    def test_no_number(self):
        for name in ("GSC", "General Service Conference", "Conferencia de Servicios Generales", "CSG", "GSC 2027-2028", "GSC 1950"):
            with self.subTest(name=name):
                self.assertIsNone(D.gsc_number(name))

    def test_a_number_and_a_year_the_number_wins(self):
        self.assertEqual(D.gsc_number("77th GSC 2027"), 77)


PANEL = D.Panel(77, "Panel 77 (2027–2028)", "P77", "2027-2028_Panel77_GVLV")


def built(path: list[str], name: str, mime: str = PDF) -> dict:
    e = Entry("f-" + re.sub(r"\W+", "-", name), name, mime, modified_text="Dec 10", modified="2026-12-10")
    return D.build_item(D.Found(e, PANEL, list(path), ["ROOT", "P77"] + [f"F{i}" for i in range(len(path))], seq=1), {})


class Items(unittest.TestCase):
    def test_a_file_of_the_77gsc_folder(self):
        it = built(["77gsc"], "77th GSC Preliminary Agenda.pdf")
        self.assertEqual((it["category"], it["kind"], it["title"]), ("gsc", "document", "77th GSC Preliminary Agenda"))
        self.assertEqual(it["extra"]["gsc"], 77)
        self.assertEqual(it["extra"]["path"], ["77gsc"])
        # deeper folders never change it
        self.assertEqual(built(["77gsc", "Background"], "Agenda.pdf")["extra"]["gsc"], 77)

    def test_a_folder_without_a_number(self):
        it = built(["General Service Conference"], "Overview.pdf")
        self.assertEqual(it["category"], "gsc")
        self.assertNotIn("gsc", it["extra"])

    def test_no_other_folder_gets_a_number(self):
        for path in (["notes"], ["reports"], ["Archive"], []):
            with self.subTest(path=path):
                self.assertNotIn("gsc", built(path, "77th GSC Preliminary Agenda.pdf")["extra"])

    def test_a_picture_there_is_a_documents_file_not_an_album(self):
        it = built(["77gsc"], "Conference floor.png", IMG)
        self.assertEqual((it["category"], it["kind"], it["extra"].get("album")), ("gsc", "photo", None))
        self.assertEqual(run_js(self, "const C = await imp('eleventy/filters/committee.js'); out([C.isDocItem(input), C.isPhotoItem(input)])",
                                data=it), [True, False])

    def test_a_spanish_conference_folder_hints_spanish(self):
        # the Spanish words as category_for reads them: a number glued to "csg" too (review RV-3: "77csg" was "en")
        for path in (["77.ª Conferencia de Servicios Generales"], ["CSG 77"], ["77 CSG"], ["77csg"], ["csg77"], ["77thcsg"], ["CSG"]):
            with self.subTest(path=path):
                self.assertEqual(D.lang_prior(path, "Agenda.pdf"), "es")
        self.assertEqual(D.lang_prior([], "77csg Agenda.pdf"), "es", "a file's own name, as before")
        # the English names, and a word that only contains the letters
        for path in (["77gsc"], ["77th GSC"], ["General Service Conference"], ["a77csg"], ["csgs"], ["msgsc"]):
            with self.subTest(path=path):
                self.assertEqual(D.lang_prior(path, "Agenda.pdf"), "en")
        # every other Spanish folder word still counts as a whole word only (the booth's words, a phrase)
        self.assertEqual([D.lang_prior([f], "x.jpg") for f in ("Mesa", "Pantallas", "La Viña", "notas", "Booth", "Mesas2027", "Informed")],
                         ["es", "es", "es", "es", "en", "en", "en"])


# =========================================================================== the type's words: conference.js, library.js
WORDS_JS = r"""
const C = await imp("eleventy/conference.js");
const R = { ord: {}, words: {}, icon: {}, plain: {} };
for (const lang of ["en", "es"]) {
  R.ord[lang] = input.ns.map((n) => C.ordinal(n, lang));
  R.words[lang] = ["gsc-77", "gsc-78", "gsc"].map((k) => [filters.libCatLabel(k, lang), filters.libCatShort(k, lang)]);
  R.plain[lang] = [filters.libCatLabel("reports", lang), filters.libCatShort("reports", lang), filters.libCatShort("folder-77gsc", lang)];
}
R.icon = ["gsc-77", "gsc", "gsc-1", "folder-77gsc"].map((k) => filters.libCatIcon(k));
R.bad = [C.ordinal(0, "en"), C.ordinal(-3, "en"), C.ordinal(1.5, "en"), C.ordinal("x", "es")];
R.types = [C.gscType({ category: "gsc", extra: { gsc: 77 } }), C.gscType({ category: "GSC", extra: {} }), C.gscType({ category: "notes", extra: { gsc: 77 } }),
           C.gscType({ category: "gsc", extra: { gsc: "77" } }), C.gscType({ category: "gsc", extra: { gsc: 0 } })];
R.isType = ["gsc", "gsc-77", "gsc-0", "gsc-1000", "folder-gsc", "gsc-77x"].map(C.isGscType);
// the list on made-up files: the Type filter's order, the quick collection, the list without JavaScript
const D = { pdfs: { items: input.pdfs }, drive: { items: input.drive } };
for (const lang of ["en", "es"]) {
  const docs = filters.libDocs(D, lang);
  const f = filters.libFacets(docs, lang);
  R[lang] = {
    cat: f.cat.map((c) => [c.key, c.label, c.count, c.icon, c.short || ""]),
    col: filters.libCollections(docs, lang).filter((c) => c.key === "gsc").map((c) => [c.label, c.count, c.desc, c.full])[0],
    co: Object.fromEntries(docs.filter((d) => d.co.includes("s")).map((d) => [d.id, d.c])),
    groups: filters.libCommitteeGroups(docs, lang).map((g) => [g.key, g.label]),
    known: filters.libKnown(f, lang),
    short: filters.libCatShortMap(f.cat),
  };
}
out(R);
"""


def words_drive() -> list[dict]:
    return [
        drive("rep1", "Annual report 2027", "document", PDF, "reports", date="2026-11-15"),
        drive("g77a", "77th GSC Preliminary Agenda", "document", PDF, "gsc", date="2026-12-04", path=["77gsc"], gsc=77),
        drive("g77b", "77th GSC PAI Status Grid", "document", PDF, "gsc", date="2026-11-01", path=["77gsc"], gsc=77),
        drive("g78", "78th GSC theme ideas", "document", PDF, "gsc", date="2026-10-01", path=["78 GSC"], gsc=78),
        drive("gx", "Conference overview", "document", PDF, "gsc", date="2026-09-01", path=["General Service Conference"]),
        drive("bud", "Budget 2027", "document", PDF, "other", date="2026-11-08", path=["Budget Reports"]),
        drive("loose", "Loose file", "document", PDF, "other", date="2026-11-07", path=[]),
    ]


class Words(unittest.TestCase):
    R: dict = {}

    def result(self) -> dict:
        if not Words.R:
            Words.R = run_js(self, WORDS_JS, data={"ns": [1, 2, 3, 4, 11, 12, 13, 21, 22, 23, 77, 78, 101, 111, 112, 113, 121],
                                                   "drive": words_drive(), "pdfs": []}, now=NOW)
        return Words.R

    def test_ordinals(self):
        r = self.result()
        self.assertEqual(r["ord"]["en"], ["1st", "2nd", "3rd", "4th", "11th", "12th", "13th", "21st", "22nd", "23rd", "77th", "78th",
                                          "101st", "111th", "112th", "113th", "121st"])
        self.assertEqual(r["ord"]["es"][:3] + r["ord"]["es"][10:11], ["1.ª", "2.ª", "3.ª", "77.ª"])
        self.assertEqual(r["bad"], ["", "", "", ""])

    def test_the_types_words_in_both_languages(self):
        r = self.result()
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                self.assertEqual(r["words"][lang], [[label(77, lang), short(77, lang)], [label(78, lang), short(78, lang)],
                                                    [s("library.cat.gsc", lang), s("library.cat.gsc_short", lang)]])
                # every other type has its one name only
                self.assertEqual(r["plain"][lang], [s("library.cat.reports", lang), "", ""])
        self.assertEqual(r["words"]["en"][0], ["77th General Service Conference", "77th GSC"])
        self.assertEqual(r["words"]["es"][0], ["77.ª Conferencia de Servicios Generales", "77.ª CSG"])

    def test_the_icon_is_a_landmark_the_build_has(self):
        self.assertEqual(self.result()["icon"], ["landmark", "landmark", "landmark", "folder"])
        self.assertTrue((ROOT / "node_modules" / "lucide-static" / "icons" / "landmark.svg").is_file() or
                        not (ROOT / "node_modules").is_dir(), "lucide-static has the landmark")

    def test_a_files_type(self):
        r = self.result()
        self.assertEqual(r["types"], ["gsc-77", "gsc", "", "gsc-77", "gsc"])
        self.assertEqual(r["isType"], [True, True, False, False, False, False])

    def test_the_type_filters_order(self):
        # the committee's types, then the Conferences — the newest first, a folder without a number last —, then the
        # folders of their own, "other" last
        for lang in ("en", "es"):
            cat = self.result()[lang]["cat"]
            with self.subTest(lang=lang):
                self.assertEqual([c[0] for c in cat], ["reports", "gsc-78", "gsc-77", "gsc", "folder-budget-reports", "other"])
                self.assertEqual(cat[1:4], [["gsc-78", label(78, lang), 1, "landmark", short(78, lang)],
                                            ["gsc-77", label(77, lang), 2, "landmark", short(77, lang)],
                                            ["gsc", s("library.cat.gsc", lang), 1, "landmark", s("library.cat.gsc_short", lang)]])
                self.assertEqual(cat[0][4], "", "no short name for another type")

    def test_the_collection_is_the_newest_conference(self):
        for lang in ("en", "es"):
            r = self.result()[lang]
            with self.subTest(lang=lang):
                self.assertEqual(r["col"], [short(78, lang), 1, s("library.col.gsc_desc", lang), label(78, lang)])
                self.assertEqual(r["co"], {"drive:g78": "gsc-78"})

    def test_the_list_without_javascript_by_type(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                self.assertEqual(self.result()[lang]["groups"], [
                    ["reports", s("library.cat.reports", lang)], ["gsc-78", label(78, lang)], ["gsc-77", label(77, lang)],
                    ["gsc", s("library.cat.gsc", lang)], ["folder-budget-reports", "Budget Reports"], ["other", s("library.cat.other", lang)]])

    def test_the_pages_words_for_its_types(self):
        for lang in ("en", "es"):
            r = self.result()[lang]
            with self.subTest(lang=lang):
                self.assertEqual(r["known"]["cat"]["gsc-77"], label(77, lang))
                self.assertEqual(r["known"]["cat"]["gsc"], s("library.cat.gsc", lang), "?cat=gsc: a word, never a raw key")
                self.assertIn("gsc", r["known"]["drive"], "a committee type: an empty one points at the members' how-to")
                self.assertEqual(r["short"], {"gsc-78": short(78, lang), "gsc-77": short(77, lang), "gsc": s("library.cat.gsc_short", lang)})

    def test_no_conference_no_collection(self):
        out = run_js(self, "const docs = filters.libDocs({ pdfs: { items: [] }, drive: { items: input } }, 'en');"
                           "out(filters.libCollections(docs, 'en').filter((c) => c.key === 'gsc').map((c) => [c.label, c.count]))",
                     data=[drive("rep1", "Annual report 2027", "document", PDF, "reports")], now=NOW)
        self.assertEqual(out, [[s("library.cat.gsc_short", "en"), 0]], "an empty collection (the page leaves it out)")


# =========================================================================== the digest e-mail
class Digest(unittest.TestCase):
    def test_the_rows_label(self):
        item = {"source": "drive", "kind": "document", "category": "gsc", "extra": {"gsc": 77}}
        self.assertEqual(SD.item_label(item, "en")[0], "77th GSC")
        self.assertEqual(SD.item_label(item, "es")[0], "77.ª CSG")
        plain = {"source": "drive", "kind": "document", "category": "gsc", "extra": {}}
        self.assertEqual((SD.item_label(plain, "en")[0], SD.item_label(plain, "es")[0]), ("GSC", "CSG"))
        # the other folders as before
        self.assertEqual(SD.item_label({"source": "drive", "kind": "document", "category": "notes", "extra": {}}, "en")[0], "Notes")
        self.assertEqual(SD.item_label({"source": "drive", "kind": "document", "category": "other", "extra": {}}, "es")[0], "Archivos")

    def test_ordinals_as_the_site(self):
        self.assertEqual([SD.ordinal(n, "en") for n in (1, 2, 3, 4, 11, 12, 13, 21, 22, 23, 77, 101, 111, 112)],
                         ["1st", "2nd", "3rd", "4th", "11th", "12th", "13th", "21st", "22nd", "23rd", "77th", "101st", "111th", "112th"])
        self.assertEqual(SD.ordinal(77, "es"), "77.ª")


# =========================================================================== committee.js documentTabs / docTeaser
TABS_JS = r"""
const C = await imp("eleventy/filters/committee.js");
const R = {};
for (const lang of ["en", "es"]) {
  const dt = C.documentTabs(input, lang, []);
  const t = C.docTeaser(dt, [], { every: true });
  R[lang] = { tabs: dt.tabs.map((tb) => [tb.key, tb.label, tb.icon, tb.count]), teaser: t && [t.kind, t.tab.key, t.docs.map((d) => d.id)] };
}
out(R);
"""


class Tabs(unittest.TestCase):
    def test_a_conferences_tab_and_the_latest_upload(self):
        items = words_drive()
        for it in items:
            it["first_seen"] = "2026-11-02T08:00:00Z"
        items[1]["first_seen"] = "2026-12-09T08:00:00Z"   # the agenda: the newest upload
        r = run_js(self, TABS_JS, data=items, now=NOW)
        for lang in ("en", "es"):
            tabs = r[lang]["tabs"]
            with self.subTest(lang=lang):
                keys = [k for k, _, _, n in tabs if n]
                self.assertEqual(keys, ["reports", "gsc-78", "gsc-77", "gsc", "folder-budget-reports", "folder-" + s("committee.docs.cat.other", lang).lower()])
                self.assertIn(["gsc-77", label(77, lang), "landmark", 2], tabs)
                self.assertIn(["gsc", s("library.cat.gsc", lang), "landmark", 1], tabs)
                self.assertNotIn("folder-77gsc", [k for k, *_ in tabs])
                self.assertEqual(r[lang]["teaser"], ["latest", "gsc-77", ["drive:g77a"]])


# =========================================================================== the built page
BUILD_JS = r"""
process.env.ONLY = "documents.,library-index,search-index,whats-new.";
process.env.PATH_PREFIX = input.prefix;
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const res = {};
for (const [name, pdfs, drive, wn] of input.cases) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r46-gsc-"));
  try {
    const elev = new Eleventy("src", dir, {
      quietMode: true, configPath: "eleventy.config.js",
      config(c) {
        c.addGlobalData("eleventyComputed", {
          db: (data) => ({ ...data.db, pdfs: { updated: "2026-12-10T10:00:00Z", items: pdfs },
                           drive: { updated: "2026-12-10T10:00:00Z", items: drive },
                           whatsnew: { updated: "2026-12-10T10:00:00Z", items: wn } }),
          site: (data) => ({ ...data.site, drive: { ...(data.site.drive || {}), pinned_flyers: [] } }),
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

DRIVE = [
    drive("flyer1", "Grapevine Meeting - flyer", "photo", IMG, "flyers", date="2026-11-05"),
    drive("report1", "Annual report 2027", "document", PDF, "reports", date="2026-11-15", es="Informe anual 2027"),
    drive("gsc77a", "77th GSC Preliminary Agenda", "document", PDF, "gsc", date="2026-12-04", path=["77gsc"], gsc=77, new=True,
          es="Agenda preliminar de la 77.ª CSG"),
    drive("gsc77b", "77th GSC PAI Status Grid - November 2026", "document", PDF, "gsc", date="2026-11-01", path=["77gsc"], gsc=77),
    # a title without "GSC": found by the Conference's short names (the search words)
    drive("gsc76", "Final Report", "document", PDF, "gsc", date="2026-05-01", path=["76 GSC"], gsc=76),
    drive("budget1", "Budget 2027", "document", PDF, "other", date="2026-11-08", path=["Budget Reports"]),
]
PDFS = [crawled(3, "Test Catalog", "Catálogo de prueba", "www.aagrapevine.org", "catalog", [], "2024-03-01", "en")]
for _it in DRIVE:
    _it["first_seen"] = "2026-11-02T08:00:00Z"
DRIVE[2]["first_seen"] = "2026-12-09T08:00:00Z"
WN = [{**DRIVE[2], "wn_date": "2026-12-09T08:00:00Z", "summary": "", "tags": ["panel-77", "pdf"]}]
GSC_IDS = ["drive-gsc77a", "drive-gsc77b", "drive-gsc76"]
_BUILT: dict = {}


def site(case: unittest.TestCase, name: str = "full") -> dict:
    """The made-up site (prefix /aagrapevine/): "full" (the files above) and "noflyers" (no flyer: the hero's card is
    the latest upload, the Conference's agenda)."""
    if not _BUILT:
        _BUILT.update(run_js(case, BUILD_JS, data={"prefix": PREFIX, "cases": [["full", PDFS, DRIVE, WN], ["noflyers", PDFS, DRIVE[1:], WN]]},
                             now=NOW, timeout=600, env={"STRICT_BUILD": "", "ONLY": ""}))
    return _BUILT[name]


def config(page: str) -> dict:
    return json.loads(re.search(r'<script type="application/json" id="lib-config"[^>]*>(.*?)</script>', page, re.S).group(1))


class ThePage(unittest.TestCase):
    def setUp(self):
        self.b = site(self)

    def page(self, lang: str) -> str:
        return self.b["/es/documents/" if lang == "es" else "/documents/"]

    def test_the_type_filter(self):
        for lang in ("en", "es"):
            facets = self.page(lang)
            facets = facets[facets.index('<section id="lib-facets"'):]
            facets = facets[:facets.index("</section>")]
            chips = re.findall(r'data-f="cat" data-v="([^"]+)" aria-pressed="false">(.*?)<span class="lib-chip-n" data-n[^>]*>([^<]*)<', facets, re.S)
            with self.subTest(lang=lang):
                self.assertEqual([v for v, _, _ in chips], ["catalog", "flyer", "reports", "gsc-77", "gsc-76", "folder-budget-reports"])
                got = {v: (words(t), n) for v, t, n in chips}
                self.assertEqual(got["gsc-77"], (label(77, lang), "2"))
                self.assertEqual(got["gsc-76"], (label(76, lang), "1"))

    def test_the_quick_collection(self):
        for lang in ("en", "es"):
            page = self.page(lang)
            m = re.search(r'<div class="lib-cols" data-n="(\d+)" style="--lib-cols-n: (\d+)">(.*?)</section>', page, re.S)
            cols = re.findall(r'<button type="button" class="lib-col" data-col="([\w-]+)" data-tone="(\w+)"', m.group(3))
            gsc = re.search(r'<button type="button" class="lib-col" data-col="gsc".*?</button>', m.group(3), re.S).group(0)
            with self.subTest(lang=lang):
                self.assertEqual(m.group(1), m.group(2))
                self.assertEqual(int(m.group(1)), len(cols))
                self.assertEqual(cols[-1], ("gsc", "grape"))
                self.assertEqual(words(gsc), f"{short(77, lang)} ({label(77, lang)}) {s('library.col.gsc_desc', lang)} 2")
                self.assertIn('href="#i-landmark"', gsc)
                # the tile spells "GSC" out (review UX-2): its line, shown from 640px, names the Conference, and its
                # label is the short name to everyone with the whole name added for a screen reader — on a phone too,
                # where the line is not shown. The short words are never hidden from the button's name (final review
                # UX-1, WCAG 2.5.3 Label in Name: "77th GSC" was aria-hidden, so a voice-control user who said it got
                # no match; tests/test_a11y_layout.py LabelInName.test_a_control_never_hides_the_words_it_shows)
                self.assertIn(s("library.cat.gsc", lang), s("library.col.gsc_desc", lang))
                self.assertIn(f'<span class="lib-col-label">{short(77, lang)}'
                              f'<span class="sr-only"> ({label(77, lang)})</span></span>', gsc)
                self.assertNotIn("aria-hidden", gsc.split('class="lib-col-text"', 1)[1])
                # every other tile: its one name
                self.assertIn(f'<span class="lib-col-label">{s("library.col.reports", lang)}</span>', m.group(3))

    def test_the_cards_badge(self):
        for lang in ("en", "es"):
            c = cards(self.page(lang))
            with self.subTest(lang=lang):
                for cid, n in (("drive-gsc77a", 77), ("drive-gsc77b", 77), ("drive-gsc76", 76)):
                    self.assertIn(f'<span class="badge-muted"><span aria-hidden="true">{short(n, lang)}</span>'
                                  f'<span class="sr-only">{label(n, lang)}</span></span>', c[cid], cid)
                    self.assertIn('href="#i-landmark"', c[cid], "the type's icon on its paper tile")
                # every other card: its one name
                self.assertIn(f'<span class="badge-muted">{s("library.cat.reports", lang)}</span>', c["drive-report1"])
                self.assertIn('<span class="badge-muted">Budget Reports</span>', c["drive-budget1"])

    def test_77gsc_is_no_type(self):
        for lang in ("en", "es"):
            page = self.page(lang)
            idx = self.b[("/es" if lang == "es" else "") + "/library-index.json"]
            with self.subTest(lang=lang):
                self.assertNotIn("folder-77gsc", page + idx)
                # the folder's name only in the members' box, as the example of a Conference folder
                box = page[page.index('id="how-docs"'):]
                self.assertEqual(page.count(">77gsc<"), box.count(">77gsc<"))
                self.assertEqual(box.count(">77gsc<"), 1)
                row = re.search(r'<li[^>]*>(?:(?!</li>).)*>77gsc<.*?</li>', box, re.S).group(0)
                self.assertIn(label(77, lang), words(row))
                self.assertIn('href="#i-landmark"', row)
                self.assertNotIn(">Other<" if lang == "en" else ">Otros<", "".join(cards(page)[k] for k in GSC_IDS))

    def test_without_javascript(self):
        for lang in ("en", "es"):
            page = self.page(lang)
            ns = re.search(r"<noscript>.*?</noscript>", page[page.index('id="lib-more-wrap"'):], re.S).group(0)
            heads = [words(h) for h in re.findall(r'<h4 class="eyebrow[^"]*">(.*?)</h4>', ns, re.S)]
            with self.subTest(lang=lang):
                self.assertEqual(heads, [f"{s('library.cat.reports', lang)} · 1", f"{s('library.cat.flyer', lang)} · 1",
                                         f"{label(77, lang)} · 2", f"{label(76, lang)} · 1", "Budget Reports · 1"])

    def test_the_json(self):
        for lang, pre in (("en", ""), ("es", "/es")):
            idx = json.loads(self.b[pre + "/library-index.json"])
            items = {d["id"]: d for d in idx["items"]}
            with self.subTest(lang=lang):
                self.assertEqual(idx["cats"]["gsc-77"], label(77, lang))
                self.assertEqual(idx["cats"]["gsc-76"], label(76, lang))
                self.assertEqual([i for i, d in items.items() if "s" in d.get("co", "")], ["drive:gsc77a", "drive:gsc77b"], "the newest Conference's")
                self.assertEqual(items["drive:gsc76"]["c"], "gsc-76")
                # the Conference's short names in both languages are search words (the type has the long one)
                self.assertIn("76th GSC 76.ª CSG", items["drive:gsc76"]["x"])
                self.assertNotIn("GSC", items["drive:report1"].get("x", ""))

    def test_the_pages_settings_for_its_script(self):
        for lang in ("en", "es"):
            page = self.page(lang)
            cfg = config(page)
            with self.subTest(lang=lang):
                self.assertEqual(cfg["catShort"], {"gsc-77": short(77, lang), "gsc-76": short(76, lang)})
                self.assertEqual((cfg["catIcons"]["gsc-77"], cfg["catIcons"]["gsc"]), ("landmark", "landmark"))
                self.assertEqual(cfg["known"]["cat"]["gsc"], s("library.cat.gsc", lang))
                self.assertIn("gsc", cfg["known"]["drive"])
                self.assertEqual([c for c in cfg["cols"] if c["key"] == "gsc"],
                                 [{"key": "gsc", "code": "s", "label": short(77, lang), "icon": "landmark", "tone": "grape"}])
                # library.js draws its cards' icons from the page's list (a <template>: read as text, never parsed)
                self.assertIn('<i data-icon="landmark">', page[page.index('<template id="lib-icons">'):])

    def test_the_hero_card_on_a_conferences_upload(self):
        b = site(self, "noflyers")
        for lang, pre in (("en", ""), ("es", "es/")):
            page = b[f"/{pre}documents/"]
            hero = page[page.index('<section class="gv-hero'):]
            aside = hero[hero.rindex("<section", 0, hero.index('id="docs-aside-title"')):]
            aside = aside[:aside.index("</section>")]
            with self.subTest(lang=lang):
                self.assertIn(s("committee.docs.aside_title", lang), words(aside))
                self.assertIn(f'href="{PREFIX}{pre}documents/?cat=gsc-77"', aside)
                self.assertIn(s("committee.docs.aside_more", lang).replace("{cat}", label(77, lang)), words(aside))
                self.assertIn("gsc77a", aside)

    def test_the_site_search(self):
        for lang, pre in (("en", ""), ("es", "/es")):
            idx = {e["id"]: e for e in json.loads(self.b[pre + "/search-index.json"])["items"]}
            with self.subTest(lang=lang):
                for i, n in (("drive:gsc77a", 77), ("drive:gsc77b", 77), ("drive:gsc76", 76)):
                    self.assertEqual(idx[i]["s"], label(n, lang))
                    # the Conference's whole and short names in both languages (review RV-2: SiteSearchRank)
                    self.assertIn(f"{label(n, 'en')} {label(n, 'es')} {short(n, 'en')} {short(n, 'es')}", idx[i]["x"])
                self.assertNotIn("Conference", idx["drive:report1"].get("x", ""))

    def test_whats_new_says_its_conference(self):
        for lang, pre in (("en", ""), ("es", "/es")):
            page = self.b[pre + "/whats-new/"]
            entry = [m.group(0) for m in re.finditer(r'<li class="cm-entry.*?</li>', page, re.S) if "gsc77a" in m.group(0)]
            with self.subTest(lang=lang):
                self.assertEqual(len(entry), 1)
                self.assertIn(short(77, lang), words(entry[0]))
                self.assertNotIn(s("kind.document", lang), words(entry[0]), "its Conference, not the plain kind")
                # the short name to the eye, the whole name to a screen reader, as the Documents page's badge (review UX-2)
                self.assertIn(f'<span aria-hidden="true">{short(77, lang)}</span><span class="sr-only">{label(77, lang)}</span>', entry[0])
                # every other entry's kind as before: its one name
                self.assertEqual(page.count('<span class="sr-only">' + label(77, lang)), 1)


# =========================================================================== the site search's ranking
RANK_JS = PAGE_JS + r"""
const p = page({ url: "https://example.test/aagrapevine/search/", globals: { SITE: { lang: "en", base: "/aagrapevine/" } },
                 scripts: ["node_modules/minisearch/dist/umd/index.js", "src/assets/js/app.js"] });
vm.runInContext(fs.readFileSync("src/assets/js/search.js", "utf8"), p.win, { filename: "search.js" });
p.win.__clock.now = Date.parse(input.now);   // (the ranking's "recent": the test's day)
const K = p.win.GV.searchKit;
const R = {};
for (const lang of ["en", "es"]) {
  const items = input.items[lang];
  const ms = K.siteIndex(items);
  R[lang] = {};
  // the list the page draws (search.js run(): the site's pages are jump links above it, not rows)
  for (const q of input.queries) R[lang][q] = K.search(ms, q).hits.filter((h) => items[h.id].k !== "page").map((h) => items[h.id].id);
}
out(R);
"""
# Entries that say "Conference" / "Conferencia" in their titles, as the real index had them on December 10, 2026 (AA
# Grapevine's podcast episodes and their videos, Instagram posts, a presentation and its slides, the delegate's event, the
# 1996 articles about the Conference's delegates) — more of them than the rows the page draws first: [kind, English
# title, Spanish title, English line under it, Spanish line].
RIVALS = [
    ("presentation", "Getting Ready for the Conference: Grapevine and La Viña", "Preparándonos para la Conferencia: La Viña y Grapevine",
     "For February and March: what the General Service Conference is and how our magazines take part in it",
     "Para febrero y marzo: qué es la Conferencia de Servicios Generales y cómo participan nuestras revistas"),
    ("slides", "Getting Ready for the Conference - Grapevine and La Viña", "Preparándonos para la Conferencia - Grapevine y La Viña",
     "Presentations", "Presentaciones"),
    ("event", "Delegate — Conference Connect Town Hall", "Reunión Informativa de la Delegada — Conference Connect",
     "November 10, 2026 · Online on Zoom", "10 de noviembre de 2026 · En línea por Zoom"),
] + [(k, en, es, d_en, d_es) for en, es, d_en, d_es in (
    ("We're at the Area 24, District 11 Mini Conference", "Estamos en la Área 24, Distrito 11 Mini Conferencia",
     "Stop by our table this weekend and say hello to the Grapevine and La Viña volunteers",
     "Pasa por nuestra mesa este fin de semana y saluda a los voluntarios de Grapevine y La Viña"),
    ("We're at the 9th Annual National AA Corrections Conference this weekend", "Estamos en la 9.ª Conferencia nacional de correccionales de AA este fin de semana",
     "Carrying the message inside: our display, the magazines and the stories of members behind the walls",
     "Llevando el mensaje adentro: nuestra mesa, las revistas y las historias de miembros tras los muros"),
) for k in ("post",)] + [(k, en + tail, es + tail_es, d_en, d_es) for en, es, d_en, d_es in (
    ("The International Women's Conference [Season 4, Episode 11]", "La Conferencia internacional de mujeres [Temporada 4, Episodio 11]",
     "Don and Sam get help from Cindy as she visits the women's conference and talks with members about their recovery",
     "Don y Sam reciben ayuda de Cindy mientras visita la conferencia de mujeres y habla con miembros sobre su recuperación"),
    ("Message of Hope: National Corrections Conference [Season 7, Episode 23]", "Mensaje de la esperanza: Conferencia nacional de corrección [Temporada 7, Episodio 23]",
     "This week our roving reporter, Bob, travels to the corrections conference and hears how the message gets inside",
     "Esta semana nuestro reportero, Bob, viaja a la conferencia de correccionales y escucha cómo el mensaje llega adentro"),
    ("ICYPAA: International Conference of Young People in AA [Season 3, Episode 2]", "ICYPAA: Conferencia internacional de jóvenes en AA [Temporada 3, Episodio 2]",
     "Grapevine visited ICYPAA in New Orleans and talked with young people about getting sober early in life",
     "Grapevine visitó ICYPAA en Nueva Orleans y habló con jóvenes sobre lograr la sobriedad temprano en la vida"),
) for k, tail, tail_es in (("episode", "", ""), ("video", " - AA Grapevine Podcast", " - AA Grapevine Podcast"))] + [
    ("article", f"The View from Here: Each Month a Group of Past Delegates to the General Service Conference ({m} 1996)",
     f"La vista desde aquí: cada mes un grupo de delegados pasados a la Conferencia de Servicios Generales ({m} de 1996)",
     f"{m} 1996 · AA Grapevine", f"{m} de 1996 · AA Grapevine")
    for m in ("January", "March", "April", "May", "June", "August", "September", "October", "November", "December")]
ABOUT_IT = re.compile(r"(?i)conferen|\bgsc\b|\bcsg\b")


def rank_items(idx: list[dict], lang: str) -> list[dict]:
    """The page's index of the build (its day's entries: the words' rarity and the fields' lengths as on the site) without
    any entry that names a Conference but the test's three files, with the RIVALS instead — on the files' day, so the
    files win on their words alone."""
    gsc = {i.replace("drive-", "drive:") for i in GSC_IDS}
    out = [dict(e) for e in idx if e["id"] in gsc or not ABOUT_IT.search(" ".join(str(e.get(f) or "") for f in ("t", "o", "x", "s", "a")))]
    for i, (k, en, es, d_en, d_es) in enumerate(RIVALS):
        out.append({"id": f"rival{i}", "k": k, "t": es if lang == "es" else en, "o": en if lang == "es" else "",
                    "s": d_es if lang == "es" else d_en, "d": "2026-12-04"})
    return out


class SiteSearchRank(unittest.TestCase):
    """(review RV-2) "conference" and "conferencia" list the Conference's files among the rows the /search/ page draws
    first (search.js PAGE), on both language pages, among more entries with the word in their titles than that — the page's
    own index (search.js kit.siteIndex: fields, weights, ranking) of the entries the build wrote (searchIndex: the
    Conference's names in `x`). Before the fix they came 24th and 25th of the real index (December 10, 2026), behind its
    "Show more" button: the words were only in the light `s`."""

    def test_conference_finds_them_on_the_first_rows(self):
        if not (ROOT / "node_modules" / "minisearch").is_dir():
            self.skipTest("minisearch is not installed (npm ci)")
        first = int(re.search(r"var PAGE = (\d+);", (ROOT / "src" / "assets" / "js" / "search.js").read_text(encoding="utf-8")).group(1))
        self.assertGreater(len(RIVALS), first, "more rivals than rows drawn first: the check means something")
        b = site(self)
        items = {lang: rank_items(json.loads(b[pre + "/search-index.json"])["items"], lang) for lang, pre in (("en", ""), ("es", "/es"))}
        queries = ["conference", "conferencia", "General Service Conference", "conferencia de servicios generales", "gsc", "csg"]
        r = run_js(self, RANK_JS, data={"items": items, "queries": queries, "now": NOW}, needs_modules=False, timeout=300)
        for lang in ("en", "es"):
            for q in queries:
                ids = r[lang][q]
                with self.subTest(lang=lang, q=q):
                    if q in ("conference", "conferencia"):
                        self.assertEqual(len([i for i in ids if i.startswith("rival")]), len(RIVALS), "the rivals are found too")
                    for i in ("drive:gsc77a", "drive:gsc77b", "drive:gsc76"):
                        self.assertIn(i, ids[:first], f"{i}: place {ids.index(i) + 1 if i in ids else None} of {len(ids)}")


# =========================================================================== library.js on the page
SCRIPT_JS = PAGE_JS + r"""
const R = {};
function sig(card) {
  const el = (e) => {
    const a = {};
    for (const n of ["href", "data-lib-preview", "data-open", "data-dl", "aria-label", "aria-hidden", "lang", "target", "title"]) if (e.hasAttribute(n)) a[n] = e.getAttribute(n);
    const cls = (e.getAttribute("class") || "").split(/\s+/).filter((c) => c && c !== "is-fresh").join(" ");
    const text = e.localName === "time" || e.localName === "svg" ? "" : [...e.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join("").replace(/\s+/g, " ").trim();
    return [e.localName, cls, a, text, [...e.children].map(el)];
  };
  return JSON.stringify(el(card));
}
async function open(at) {
  const fetch = () => Promise.resolve({ ok: true, json: () => Promise.resolve(JSON.parse(JSON.stringify(input.idx))) });
  const p = page({ html: input.html, url: "https://example.test/aagrapevine/" + input.pre + "documents/" + at,
                   globals: { SITE: { lang: input.lang, base: "/aagrapevine/" }, fetch },
                   scripts: ["node_modules/minisearch/dist/umd/index.js", "src/assets/js/app.js", "src/assets/js/search.js", "src/assets/js/library.js"] });
  await p.ready();
  await p.tick(50);
  return p;
}
const st = (p) => ({ at: p.win.location.search + p.win.location.hash,
  pressed: p.$$('.lib-chip[aria-pressed="true"]').map((c) => c.getAttribute("data-f") + "=" + c.getAttribute("data-v")),
  col: p.$$('.lib-col[aria-pressed="true"]').map((b) => b.getAttribute("data-col")),
  ids: p.$$("#lib-results .lib-card").map((c) => c.id.slice(4)),
  pills: p.$$("#lib-active .lib-pill").map((b) => b.textContent.replace(/\s+/g, " ").trim()), errors: p.errors.map(String) });
const chip = (p, f, v) => p.$(`.lib-chip[data-f="${f}"][data-v="${v}"]`);
// 1. the page's own cards, then the script's (a filter on and off: everything drawn again)
let p = await open("");
R.ssr = Object.fromEntries(p.$$("#lib-results .lib-card").map((c) => [c.id, sig(c)]));
p.click(chip(p, "src", "neta")); await p.tick(10);
p.click(chip(p, "src", "neta")); await p.tick(10);
R.js = Object.fromEntries(p.$$("#lib-results .lib-card").map((c) => [c.id, sig(c)]));
R.first = st(p);
// 2. the Type chip, then addresses
p.click(chip(p, "cat", "gsc-77")); await p.tick(10);
R.chip = st(p);
R.at = {};
for (const at of input.addresses) { const x = await open(at); R.at[at] = st(x); }
// 3. the search
R.q = {};
for (const q of input.queries) {
  const x = await open("");
  const box = x.$("#lib-q"); box.value = q; x.fire(box, "input"); await x.tick(400);
  R.q[q] = st(x);
}
out(R);
"""
ADDRESSES = ["?cat=gsc-77", "?cat=folder-77gsc", "?cat=77gsc", "?cat=gsc", "#docs-gsc-77", "#docs-folder-77gsc", "?col=gsc",
             "?cat=gsc-99"]


class Script(unittest.TestCase):
    R: dict = {}

    def result(self, lang: str) -> dict:
        if lang not in Script.R:
            if not (ROOT / "node_modules" / "minisearch").is_dir():
                self.skipTest("minisearch is not installed (npm ci)")
            b = site(self)
            pre = "es/" if lang == "es" else ""
            page = re.sub(r"<noscript>.*?</noscript>", "", b[f"/{pre}documents/"], flags=re.S)
            queries = ["conferencia", "csg", "GSC"] if lang == "en" else ["conference", "gsc", "CSG"]
            Script.R[lang] = run_js(self, SCRIPT_JS, data={"html": page, "idx": json.loads(b[f"/{pre}library-index.json"]), "pre": pre,
                                                          "lang": lang, "addresses": ADDRESSES, "queries": queries},
                                    needs_modules=False, timeout=300)
        return Script.R[lang]

    def test_the_scripts_cards_are_the_pages(self):
        for lang in ("en", "es"):
            r = self.result(lang)
            with self.subTest(lang=lang):
                self.assertEqual(r["first"]["errors"], [])
                self.assertEqual(list(r["ssr"]), list(r["js"]))
                for cid in ("doc-" + i for i in GSC_IDS):
                    self.assertEqual(json.loads(r["js"][cid]), json.loads(r["ssr"][cid]), cid)
                    self.assertIn(short(77 if "77" in cid else 76, lang), r["js"][cid])

    def test_the_type_chip_and_its_addresses(self):
        for lang in ("en", "es"):
            r = self.result(lang)
            with self.subTest(lang=lang):
                self.assertEqual((r["chip"]["ids"], r["chip"]["at"], r["chip"]["pills"]), (GSC_IDS[:2], "?cat=gsc-77", [label(77, lang)]))
                at = r["at"]
                for a in ("?cat=gsc-77", "?cat=folder-77gsc", "?cat=77gsc", "#docs-gsc-77", "#docs-folder-77gsc"):
                    self.assertEqual((at[a]["ids"], at[a]["at"], at[a]["pressed"]), (GSC_IDS[:2], "?cat=gsc-77", ["cat=gsc-77"]), a)
                # every Conference, the newest first (the address as URLSearchParams writes a list: "," is %2C)
                self.assertEqual((sorted(at["?cat=gsc"]["ids"]), unquote(at["?cat=gsc"]["at"])), (sorted(GSC_IDS), "?cat=gsc-77,gsc-76"))
                # the quick collection: the newest Conference
                self.assertEqual((at["?col=gsc"]["ids"], at["?col=gsc"]["col"], at["?col=gsc"]["at"]), (GSC_IDS[:2], ["gsc"], "?col=gsc"))
                self.assertEqual(at["?col=gsc"]["pills"], [s("library.collection", lang) + ": " + short(77, lang)])
                # a Conference the page has no word for is dropped (the whole list, a clean address)
                self.assertEqual((at["?cat=gsc-99"]["at"], at["?cat=gsc-99"]["pressed"]), ("", []))
                for a, x in at.items():
                    self.assertEqual(x["errors"], [], a)

    def test_the_search_finds_them_in_either_language(self):
        for lang in ("en", "es"):
            r = self.result(lang)
            with self.subTest(lang=lang):
                for q, x in r["q"].items():
                    self.assertTrue(set(GSC_IDS) <= set(x["ids"]), (q, x["ids"]))
                    self.assertNotIn("drive-budget1", x["ids"], q)
                    self.assertEqual(x["errors"], [], q)


# =========================================================================== the documentation
class Docs(unittest.TestCase):
    """(documentation and settings comments: scripts/ops/gate_tests.py CONTENT_TESTS)"""

    def read(self, *parts: str) -> str:
        return ROOT.joinpath(*parts).read_text(encoding="utf-8")

    def test_the_settings_comment_names_the_folder(self):
        cfg = self.read("config", "site.yml")
        block = cfg[cfg.index("#  Google Drive — the committee's upload area"):cfg.index("\ndrive:")]
        self.assertIn('"77gsc"', block)
        self.assertIn("/documents/?cat=gsc-77", block)

    def test_the_guides_and_the_schema(self):
        dpf = self.read("how-to", "drive-panel-folder.md")
        self.assertIn("| **gsc** (round 46)", dpf)
        self.assertIn("77gsc/", dpf)
        psr = self.read("how-to", "photos-slides-reports.md")
        self.assertIn("### 4.11 `77gsc/` — one General Service Conference's documents", psr)
        self.assertIn("(#411-77gsc--one-general-service-conferences-documents)", psr)
        self.assertIn("`gsc`", self.read("docs", "DATA_SCHEMA.md"))
        self.assertIn("`77gsc`", self.read("how-to", "file-types.md"))

    def test_the_two_files_spanish_titles_by_hand(self):
        """(the integration, round 46) data/translations/overrides.yml: the 77th Conference's two files in AA's own
        Spanish words (the machine wrote "77.º GSC programa preliminar" and left the status grid in English), what the
        sync's own Overrides give for each title as the Drive data has it. An entry the committee removes (the file
        renamed or gone) skips its check."""
        import yaml
        from scripts.sync import translate as T
        data = yaml.safe_load(self.read("data", "translations", "overrides.yml")) or {}
        ov = T.Overrides(data)
        fixes = {
            "77th GSC Preliminary Agenda": "Agenda preliminar de la 77.ª Conferencia de Servicios Generales",
            "EN-77th GSC PAI Status Grid - November 2026":
                "Cuadro de estado de los puntos de agenda propuestos de la 77.ª Conferencia de Servicios Generales "
                "– noviembre de 2026",
        }
        for en, es in fixes.items():
            with self.subTest(title=en):
                if en not in data:
                    self.skipTest("no longer in overrides.yml")
                self.assertEqual(ov.get(en, "es"), es)
                # the Conference by its Spanish name, its number as /es/documents/' type says it ("77.ª"); never the
                # machine's "77.º", "programa", the English "GSC" or the grid's "EN-"
                self.assertNotRegex(es, r"\bGSC\b|77\.º|programa|\bEN-|Grid|November")
