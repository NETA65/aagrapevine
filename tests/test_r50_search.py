"""Round 50 · the site search returns the proper results (src/assets/js/search.js, eleventy/filters/library.js
searchIndex, eleventy/search-sections.js, src/pages/search.njk, src/_i18n/library.json) — and the Documents page's
pictures and deck cards (src/pages/documents.njk, src/assets/js/library.js, src/assets/css/areas/library.css):

  * TheKit — the page's own index (kit.siteIndex) on made-up entries, with the vendored MiniSearch, at a fixed moment:
      - search-1  a day's number counts only beside a month's name: "12 steps", "12 and 12", "step 4 inventory" never
                  put an event first ("february 12" still does); a number and its word are one ("12 traditions" finds
                  the "Twelve Traditions" and the "Doce Tradiciones"; the highlight marks "Twelve" for "12")
      - search-2  a plural finds its singular ("meetings" → "meeting", "reuniones" → "reunión"), never a guess that is
                  another word ("notes" is no "not", "news" no "new")
      - search-3  the words typed alone rank what they find ("El Paso": the Jamboree before the "step" stories whose
                  Spanish title says "paso"); a mixed-language query keeps its matches ("sponsor historia")
      - search-4  "events" lists the events still to come soonest first; one that is over ranks below one to come of
                  the same words; a query that names an event to come ranks it first ("Grapevine Meeting" before a
                  year of recordings with the same words)
      - search-5  "grapevine" ranks Read before the games whose titles carry both names; "bingo" still finds Bingo first
      - search-6  question words are left out of a query ("how to subscribe", "dónde es la reunión"); "price" is no
                  "prize" (fuzzy from six letters); a word the index has as typed outranks a near spelling ("treasurer")
      - search-8  "Did you mean …?" offers the site's own words ("zom" → "zoom"), never a byline's first name, and as
                  many words as were typed
      - search-9  "A.A." finds what "AA" finds
      - perf-4    siteIndexAsync builds the same index as siteIndex, a chunk at a time
      - the presentations first for "presentation" (their kind's word)
      - the review of round 50: a number's word is itself first ("eleven", "step four": never a recording's
        "[Season 11, Episode 11]" or an "11:00 AM"; its digit's highlight whole), a plural in one of AA's phrases finds
        its singular ("big books", "libros grandes"), a query found only with a singular in few entries brings the
        partial ones too ("as bill sees it"), "jones" is no "jon" and "francés" no plural; and on a second made-up site
        modelled on the real index: the Spanish "reunión" lists La Viña's open meeting before its recordings, "meeting"
        the weekly open meetings before the monthly "Grapevine Meeting", "neta 65" the Area's assembly first
  * TheIndex — library.js searchIndex on the made-up site of tests/test_r37_search.py (its events, at its build moment)
    with a bulletin post and a hybrid event of this test's own:
      - search-7  a post's sections are entries of their own, at the ids the Bulletin gives their headings (the same as
                  its `mdToc` filter — a translated post's are the original's), found by their words
                  ("seventh tradition", "treasurer"); the post itself by its headings
      - search-6  an event in person and online is found by "hybrid" / "híbrido" and its platform; one "online" only
                  (a "location" that is just "Zoom") is not hybrid
      - search-11 a one-day event's line says its day of the week and time ("Sat, Feb 7 · 10:00 AM – …"), its whole
                  date still searched
      - search-10 the new sections (Contact, the calendar, the e-mails, the app, the glossary)
  * TheTemplates — the source: the search page's <noscript> note (search-12), its description (search-14), the
    Documents cards' srcset (perf-1) and their secondary "Present on the web" (uiux-9), the list view's "New" badge
    (screens-9; 12 px since the second pass), and — the second pass — the search results' focus a real outline
    (a11y-2), the collections' numbers 12 px (uiux-11).
  * The second pass of round 50:
      - PriceWords   (finders-1) an English -e word and its -ing form find each other, exactly ("price" → "pricing",
                     "pricing" → "price" / "prices", "prices" → "pricing"; never inside AA's phrases: "home group"),
                     so the Documents page's "price" finds the "Pricing Update - Effective January 1, 2027"
      - LanguageBadges (a11y-7) /search/'s results (search.js in the pretend page): the other language's code to the eye,
                     its words to a screen reader — "Document in Spanish" for a document, "Originally in Spanish" else
      - OldPricesList (content-12, finders-9) eleventy/filters/library.js on made-up files: a price sheet with
                     extra.old_prices (pdf_curate.py rule e, at the next sync) is `op` on its card and in
                     /library-index.json, after the current documents and the unlinked files in the list's order, "z"
                     in the site search's index; the list without JavaScript (libNoscriptGroups) holds the other
                     documents past the first cards by type, never a committee file or an old price sheet
      - OldPricesPage (content-12, finders-1, finders-8, a11y-7, a11y-1) the Documents page built on those files and
                     its script (tests/fakedom.py): the "Earlier prices" / "Precios anteriores" badge on the page's cards
                     and the script's (the same card), the old price sheets last in every order but A–Z and in a
                     search, the newer of two documents of the same words first, each collection's number what it
                     would show under the search and filters ("price"), 0 dimmed (data-zero), the build's numbers
                     back with no search; the language badge's words for screen readers; the preview's frame out of
                     the Tab order
  * Built — (a build: tests/built_site.py) the same on the built pages, and every bulletin section's link found on the
    Bulletin; since the second pass every language badge with its words for screen readers (a11y-7), the preview's
    frame out of the Tab order (a11y-1), and every document without JavaScript (finders-9: the first cards, every
    committee file, the other documents by type — no old price sheet).

Runs the JavaScript with Node.js (tests/nodejs.py); skipped without Node.js / the npm packages.

    python -m unittest tests.test_r50_search -v
"""
from __future__ import annotations

import copy
import html
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from built_site import SITE, needs_build  # noqa: E402
from fakedom import PAGE_JS  # noqa: E402
from nodejs import run_js  # noqa: E402


def r37():
    """tests/test_r37_search.py: the made-up site (its events, flyers … at its build moment) — imported when TheIndex
    needs it, not with this module: the build job of the Code check imports this module for its Built class with only
    the packages those checks read with (tests/test_automation.py BuiltChecks), and that one's events bring in zoneinfo
    (the tzdata package on Windows)."""
    import test_r37_search
    return test_r37_search

MINISEARCH = ROOT / "node_modules" / "minisearch" / "dist" / "umd" / "index.js"
NOW = "2026-12-14T15:00:00Z"


def need_minisearch(case: unittest.TestCase) -> None:
    if not MINISEARCH.is_file():
        case.skipTest("node_modules is not installed (npm ci): the vendored MiniSearch comes from there")


def read(*parts: str) -> str:
    return (ROOT.joinpath(*parts)).read_text(encoding="utf-8")


# The page's kit on made-up entries (kit.siteIndex), at NOW: each query's hits (their ids, scores, alt) and more
KIT_JS = PAGE_JS + r"""
const p = page({ url: "https://example.test/aagrapevine/search/", globals: { SITE: { lang: "en", base: "/aagrapevine/" } },
                 scripts: ["node_modules/minisearch/dist/umd/index.js", "src/assets/js/app.js"] });
vm.runInContext(fs.readFileSync("src/assets/js/search.js", "utf8"), p.win, { filename: "search.js" });
const K = p.win.GV.searchKit;
const items = input.items;
const ms = K.siteIndex(items);
const ids = (q) => K.search(ms, q).hits.map((h) => ({ id: items[h.id].id, score: h.score, alt: !!h.alt }));
const R = { q: {}, did: {}, ex: {} };
for (const q of input.queries) R.q[q] = ids(q);
for (const q of input.suggest) R.did[q] = { n: K.search(ms, q).hits.length, did: K.suggest(ms, q) };
for (const q of ["meetings", "reuniones", "notes", "news", "class", "status", "lines", "12 steps", "jones", "francés", "cortés",
                 "big books", "libros grandes", "eleven"]) R.ex[q] = K.expand(q);
R.hl = [K.highlight("Our Twelve Traditions", ["12"]), K.highlight("Nuestras Doce Tradiciones", ["12"]), K.highlight("A.A. World", ["aa"]),
        K.highlight("Tennessee Ten", ["10"])];
R.partial = Object.fromEntries(["as bill sees it", "big books", "12 steps"].map((q) => [q, K.search(ms, q).partial]));
// (the review of round 50) a second made-up site, as the real index has its meetings, recordings and assemblies
const ms2 = K.siteIndex(input.items2);
R.q2 = Object.fromEntries(input.queries2.map((q) => [q, K.search(ms2, q).hits.map((h) => input.items2[h.id].id)]));
// the same index, a chunk at a time (the page's load(): it yields to the page between chunks — the page's clock)
let am = null;
K.siteIndexAsync(items).then((m) => { am = m; });
await p.tick(50);
R.async = Object.fromEntries(["12 steps", "grapevine", "meetings", "events"].map((q) => [q, K.search(am, q).hits.map((h) => items[h.id].id)]));
R.sync = Object.fromEntries(["12 steps", "grapevine", "meetings", "events"].map((q) => [q, K.search(ms, q).hits.map((h) => items[h.id].id)]));
out(R);
"""

FUT, SOON, PAST, RECENT = "2027-02-12", "2026-12-20", "2026-10-31", "2026-12-03"
KIT_ITEMS = [
    # search-1: events with numbers in their date and time; the right results
    {"id": "jamboree", "k": "event", "t": "65th El Paso Jamboree", "s": "Fri, Feb 12 – Sun, Feb 14, 2027 · El Paso, Texas",
     "x": "February 12, 2027 12 de febrero de 2027 event events", "d": FUT},
    {"id": "chairs", "k": "event", "t": "Area Chairs Service Meeting", "s": "Wed, Jan 13 · 3:00 – 4:00 PM CST · Online on Zoom",
     "x": "4–5 PM Eastern January 13, 2027 event events", "d": "2027-01-13"},
    {"id": "steps", "k": "pdf", "t": "Our 12 Steps", "s": "Postcards"},
    {"id": "inventory", "k": "article", "t": "Step 4: taking inventory", "d": "2025-06-01"},
    {"id": "twelve", "k": "section", "t": "Our Twelve Traditions", "s": "Grapevine · Books"},
    {"id": "doce", "k": "section", "t": "Nuestras Doce Tradiciones", "s": "La Viña · Libros"},
    # a time: an event and a post alike ("7 pm" is a time, "7" alone is no day of either)
    {"id": "ev7", "k": "event", "t": "Evening gathering", "s": "7:00 PM", "d": "2027-01-06"},
    {"id": "post7", "k": "post", "t": "Evening gathering", "s": "7:00 PM", "d": "2027-01-06"},
    # search-2
    {"id": "next", "k": "meeting", "t": "Next committee meeting: Wednesday, December 16, 2026", "d": "2026-12-16"},
    {"id": "reunion", "k": "meeting", "t": "Próxima reunión del comité", "d": "2026-12-16"},
    {"id": "notpitch", "k": "article", "t": "Not a pitch", "d": "2025-01-01"},
    # search-3: "paso" in a Spanish original title; a mixed-language pair
    {"id": "stepten", "k": "article", "t": "Step Ten to the Rescue", "o": "Paso Diez al rescate", "s": "A step a day", "d": RECENT},
    {"id": "mysponsor", "k": "article", "t": "My sponsor's story", "d": "2025-01-01"},
    {"id": "padrino", "k": "article", "t": "La historia de mi padrino", "d": "2025-01-01"},
    # search-4
    {"id": "ev-jan", "k": "event", "t": "Test Assembly", "x": "event events", "d": "2027-01-29"},
    {"id": "ev-dec", "k": "event", "t": "Test Workshop", "x": "event events", "d": SOON},
    {"id": "ev-over", "k": "event", "t": "Test Workshop", "x": "event events", "d": PAST, "z": 1},
    {"id": "gvm", "k": "event", "t": "Grapevine Meeting", "s": "Every first Wednesday · 7:00 – 8:00 PM Central · Online on Google Meet",
     "x": "online meeting our meeting google meet meeting code first wednesday listen story discussion topic share statement of purpose "
          "every month monthly next date event events evento eventos upcoming", "d": "2027-01-06"},
    {"id": "video1", "k": "video", "t": "Grapevine Weekly Open AA Meeting, December 2, 2026", "s": "A recording", "d": RECENT},
    {"id": "video2", "k": "video", "t": "Grapevine Weekly Open AA Meeting, December 9, 2026", "s": "A recording", "d": "2026-12-10"},
    # search-5
    {"id": "bingo", "k": "page", "t": "Grapevine & La Viña Bingo", "u": "/games/bingo/", "x": "bingo game cards print"},
    {"id": "crossword", "k": "page", "t": "Crucigrama de La Viña y Grapevine", "u": "/es/games/crossword/", "x": "crucigrama juego"},
    {"id": "read", "k": "page", "t": "Read", "u": "/read/", "x": "read magazine issue articles stories grapevine monthly la viña"},
    # search-6
    {"id": "groupsub", "k": "section", "t": "Subscribe your home group", "u": "/shop/#group-title"},
    {"id": "whatgvr", "k": "section", "t": "What is a GVR?", "u": "/gvr/#position-title"},
    {"id": "prize", "k": "page", "t": "Prize Wheel", "u": "/games/prize-wheel/", "x": "prize wheel spin"},
    {"id": "prices", "k": "section", "t": "New prices from January 1, 2027", "x": "price change new prices"},
    # a near spelling of "treasurer" and a word that starts with it, each in a title of three words, as old
    {"id": "treasure", "k": "article", "t": "A Buried Treasure", "d": "2023-11-01"},
    {"id": "treasurers", "k": "article", "t": "For group treasurers", "d": "2023-11-01"},
    # search-8: a page's keywords; a story whose byline is a first name; a word in one story only
    {"id": "meetings-page", "k": "page", "t": "Meetings", "u": "/meetings/", "x": "meeting zoom google meet"},
    {"id": "kitchen", "k": "article", "t": "Mom's kitchen", "a": "Nate R. · Tyler, Texas", "d": "2020-01-01"},
    # search-9
    {"id": "zone", "k": "event", "t": "XLII North Texas Zone A.A. Gathering", "d": "2027-01-29", "x": "event events"},
    {"id": "aaworks", "k": "video", "t": "AA Works", "d": "2026-05-05"},
    # the presentations' kind
    {"id": "deck", "k": "presentation", "t": "Grapevine and La Viña Information Workshop",
     "x": "GVRs and RLVs, districts and groups A ready-made workshop on what the magazines are and how they help presentation "
          "slides slideshow deck present projector workshop presentación diapositivas presentar proyector taller"},
    {"id": "doors", "k": "video", "t": "Doors", "s": "A presentation about doors", "d": "2018-04-23"},
    # (the review of round 50) a number's WORD: the word itself first, its digit in a title only and after — never a
    # recording's "[Season 11, Episode 11]" or an "11:00 AM" first
    {"id": "pray", "k": "article", "t": "Learning to Pray", "s": "Working the Eleventh Step, eleven years sober", "d": "2026-10-16"},
    {"id": "ep11", "k": "episode", "t": "Endless Bottles [Season 11, Episode 11]", "s": "A story of recovery", "d": RECENT},
    {"id": "open11", "k": "meeting", "t": "Wednesday Open Session", "s": "Wednesdays at 11:00 AM Central · Online on Zoom", "pr": 1},
    {"id": "fourth", "k": "article", "t": "The Fourth Step Is Private", "d": "2012-03-01"},
    {"id": "ep4", "k": "episode", "t": "I Fell in Love with AA [Season 4, Episode 22]", "s": "Taking the steps", "d": "2023-05-28"},
    # …a plural inside one of AA's phrases ("big books", "libros grandes") finds its singular
    {"id": "bigtent", "k": "section", "t": "One Big Tent", "s": "Grapevine · Books"},
    {"id": "bigbook", "k": "topic", "t": "My Favorite Part of the Big Book"},
    {"id": "librogrande", "k": "topic", "t": "Mi parte favorita del Libro Grande"},
    # …and a query that all its words find only with a plural's singular, in one entry: the partial ones too
    {"id": "lessons", "k": "article", "t": "Lessons Learned", "s": "As Bill would see it", "d": "2026-06-01"},
    {"id": "bestofbill", "k": "section", "t": "The Best of Bill", "s": "Grapevine · Books"},
]
KIT_QUERIES = ["12 steps", "12 and 12", "step 4 inventory", "12-step", "12 traditions", "twelve traditions", "february 12",
               "meetings", "reuniones", "notes", "El Paso", "sponsor historia", "events", "eventos", "workshop",
               "Grapevine Meeting", "grapevine", "la viña", "vina", "bingo", "crucigrama", "how to subscribe",
               "dónde es la reunión", "what is", "price", "treasurer", "a.a.", "AA", "A.A.", "presentation", "7 pm", "7",
               "la vinya", "eleven", "four", "step four", "big books", "libros grandes", "as bill sees it"]
KIT_SUGGEST = ["zom", "donate", "momm", "canceled", "xyzzy", "kitchn tyler"]

# (the review of round 50) A second made-up site, its entries as the real index has them (eleventy/filters/library.js): a
# weekly open meeting's section (`pr`) and its newer recordings, the committee's next meeting, a monthly meeting's series,
# an assembly and a post that repeats its name. Kept apart from KIT_ITEMS: their meetings would change its rankings.
KIT_ITEMS2 = [
    {"id": "lvopen", "k": "meeting", "t": "Reunión Abierta de La Viña", "s": "Los jueves a las 11:00 a. m. (hora del Centro) · En línea por Zoom",
     "x": "zoom la viña weekly open meeting online spanish thursday la viña reunión abierta semanal en línea español jueves "
          "Thursdays at 11:00 AM Central", "l": "es", "pr": 1},
    {"id": "gvopen", "k": "meeting", "t": "Grapevine Weekly Open AA Meeting", "s": "Los miércoles a las 11:00 a. m. (hora del Centro) · En línea por Zoom",
     "x": "zoom weekly open meeting online wednesday reunión abierta semanal en línea miércoles Wednesdays at 11:00 AM Central", "l": "en", "pr": 1},
    *[{"id": f"lvrec{n}", "k": "episode", "t": f"Reunión Abierta de La Viña, {day} de noviembre de 2026",
       "o": f"Reunión abierta semanal de Alcohólicos Anónimos de La Viña [Temporada 1, Episodio {n}]",
       "s": f"En este podcast de La Viña, escucharás la grabación de nuestra reunión abierta de AA en español del {day} de noviembre "
            "de 2026. Nos reunimos todos los jueves a las 12:00 del mediodía, hora del Este, y…",
       "x": "Reunión abierta semanal de Alcohólicos Anónimos de La Viña", "d": d, "l": "es"}
      for n, day, d in ((1, 5, "2026-11-08"), (2, 12, "2026-11-15"), (3, 19, "2026-11-22"), (4, 26, "2026-11-29"))],
    {"id": "gm", "k": "event", "t": "Grapevine Meeting", "s": "Every first Wednesday of the month · 7:00 – 8:00 PM Central time · Online on Google Meet",
     "x": "Online AA meeting in English: we listen to a story and its discussion topic from AA Grapevine, our meeting in print, then share on that topic. January 6, "
          "2027 every month monthly next date online meeting our meeting google meet meeting code first wednesday listen story discussion topic share "
          "reunión en línea nuestra reunión google meet código de la reunión primer miércoles event events evento eventos upcoming",
     "d": "2027-01-06", "l": "en"},
    {"id": "spring", "k": "event", "t": "NETA 65 Spring Assembly 2027", "s": "Fri, Mar 19 – Sun, Mar 21, 2027 · Dallas, TX",
     "x": "Area 65 assembly (Panel 77), co-hosted by Districts 53 and 55 Friday viernes Sunday domingo Dallas Northeast Texas Area 65 "
          "Área 65 del Noreste de Texas Area assembly Asamblea de Área March 19, 2027 March 21, 2027 19 de marzo de 2027 21 de marzo "
          "de 2027 event events evento eventos upcoming", "d": "2027-03-19", "l": "en"},
    {"id": "igpost", "k": "post", "t": 'From a reader - "NETA 65 Summer Assembly" Kaufman, Texas.',
     "s": 'From a reader - "NETA 65 Summer Assembly" Kaufman, Texas. GRAPEVINE INSTAGRAM PHOTO CONTEST! Send us your photos…',
     "x": "instagram", "d": "2026-11-09", "l": "en"},
]
KIT_QUERIES2 = ["reunión", "reuniones", "where is the meeting", "meeting", "neta 65", "area 65"]


# (round 50's acceptance) A third made-up site, in each language: the What's new page and a page whose keywords say
# "WhatsApp" and "new"; a past event with the town in its title and one to come held there; Instagram's posts that
# repeat a workshop's name and the workshop to come; dated entries for a date typed in figures.
ACCEPT_JS = PAGE_JS + r"""
const R = {};
for (const lang of ["en", "es"]) {
  const p = page({ url: "https://example.test/aagrapevine/" + (lang === "es" ? "es/" : "") + "search/",
                   globals: { SITE: { lang, base: "/aagrapevine/" } },
                   scripts: ["node_modules/minisearch/dist/umd/index.js", "src/assets/js/app.js"] });
  vm.runInContext(fs.readFileSync("src/assets/js/search.js", "utf8"), p.win, { filename: "search.js" });
  const K = p.win.GV.searchKit;
  const items = input.items;
  const ms = K.siteIndex(items);
  R[lang] = Object.fromEntries(input.queries.map((q) => [q, K.search(ms, q).hits.map((h) => items[h.id].id)]));
}
out(R);
"""
ACCEPT_ITEMS = [
    {"id": "whatsnew", "k": "page", "t": "What's new", "u": "/whats-new/", "x": "latest updates novedades"},
    {"id": "digest", "k": "page", "t": "Monthly digest", "u": "/digest/", "x": "e-mail whatsapp group new issue"},
    {"id": "ig-whatsapp", "k": "post", "t": "Join our WhatsApp group", "s": "New: the committee's group", "d": "2026-12-01"},
    {"id": "tyler-past", "k": "event", "t": "La Viña Writing Workshop (in Spanish) — Tyler", "s": "Grupo Libro Grande, Tyler",
     "x": "event events", "d": "2026-10-26", "z": 1},
    {"id": "tyler-flyer", "k": "flyer", "t": "La Viña Writing Workshop - Grupo Libro Grande, Tyler", "d": "2026-10-26", "z": 1},
    {"id": "tyler-next", "k": "event", "t": "GSR/DCM Orientation 2027 — East", "s": "Sun, Jan 31 · Grupo Unidad, 100 Main St, Tyler, TX",
     "x": "event events January 31, 2027", "d": "2027-01-31"},
    {"id": "virtual-article", "k": "article", "t": "Virtual Meeting", "d": "2026-09-01"},
    *[{"id": f"ig-{n}", "k": "post", "t": "La Viña Monthly and Virtual Workshop!", "s": "Every month on Zoom: workshop, virtual",
       "x": "instagram", "d": d} for n, d in ((1, "2026-11-17"), (2, "2026-10-21"), (3, "2026-09-22"))],
    {"id": "lv-dec16", "k": "event", "t": "La Viña Monthly Virtual Workshop (in Spanish)", "s": "Wed, Dec 16 · Online on Zoom",
     "x": "event events December 16, 2026 16 de diciembre de 2026", "d": "2026-12-16"},
    {"id": "ep-sep16", "k": "episode", "t": "Grapevine Weekly Open AA Meeting, September 16, 2026 [Season 2, Episode 12]", "d": "2026-09-17"},
    {"id": "gsr-jan17", "k": "event", "t": "GSR/DCM Orientation 2027 — Central", "x": "event events January 17, 2027 17 de enero de 2027",
     "d": "2027-01-17"},
]
ACCEPT_QUERIES = ["whats new", "what's new", "Tyler", "virtual", "workshop", "12/16", "16/12", "1/17", "2026-12-16", "24/7"]


class Acceptance(unittest.TestCase):
    """(round 50's acceptance) search-1: "whats new" (no apostrophe) finds the What's new page — "What's" is indexed as
    "whats" too; search-2: what is over never above what is still to come among the events and flyers ("Tyler");
    search-3: an event to come above the posts that only repeat its name ("virtual", "workshop"); search-7: a date in
    figures as its month and day ("12/16", "16/12" on a Spanish page, "2026-12-16")."""

    @classmethod
    def setUpClass(cls):
        cls.r = None

    def setUp(self):
        need_minisearch(self)
        if Acceptance.r is None:
            Acceptance.r = run_js(self, ACCEPT_JS, data={"items": ACCEPT_ITEMS, "queries": ACCEPT_QUERIES}, needs_modules=False, now=NOW)

    def hits(self, lang: str, q: str) -> list[str]:
        return self.r[lang][q]

    def test_whats_new_without_its_apostrophe(self):
        for lang in ("en", "es"):
            for q in ("whats new", "what's new"):
                with self.subTest(lang=lang, q=q):
                    self.assertEqual(self.hits(lang, q)[0], "whatsnew", self.hits(lang, q))

    def test_the_event_to_come_before_the_ones_over(self):
        for lang in ("en", "es"):
            h = [i for i in self.hits(lang, "Tyler") if i.startswith("tyler-")]
            with self.subTest(lang=lang):
                self.assertEqual(h, ["tyler-next", "tyler-past", "tyler-flyer"])

    def test_the_workshop_to_come_before_its_posts(self):
        for lang in ("en", "es"):
            for q in ("virtual", "workshop"):
                h = self.hits(lang, q)
                with self.subTest(lang=lang, q=q):
                    self.assertIn("lv-dec16", h[:3], h)
                    self.assertLess(h.index("lv-dec16"), h.index("ig-1"), h)

    def test_a_date_in_figures(self):
        for lang, q in (("en", "12/16"), ("en", "2026-12-16"), ("es", "16/12"), ("es", "2026-12-16")):
            with self.subTest(lang=lang, q=q):
                self.assertEqual(self.hits(lang, q)[:1], ["lv-dec16"], self.hits(lang, q))
        self.assertEqual(self.hits("en", "1/17")[:1], ["gsr-jan17"])
        # (no date: as typed)
        self.assertNotIn("lv-dec16", self.hits("en", "24/7"))


class TheKit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = None

    def setUp(self):
        need_minisearch(self)
        if TheKit.r is None:
            TheKit.r = run_js(self, KIT_JS, data={"items": KIT_ITEMS, "queries": KIT_QUERIES, "suggest": KIT_SUGGEST,
                                                  "items2": KIT_ITEMS2, "queries2": KIT_QUERIES2},
                              needs_modules=False, now=NOW)
        self.q = TheKit.r["q"]

    def rows(self, q: str) -> list[str]:
        """The All list (the site's pages are the "Jump to" links)."""
        pages = {e["id"] for e in KIT_ITEMS if e["k"] == "page"}
        return [h["id"] for h in self.q[q] if h["id"] not in pages]

    def jump(self, q: str) -> list[str]:
        pages = {e["id"] for e in KIT_ITEMS if e["k"] == "page"}
        return [h["id"] for h in self.q[q] if h["id"] in pages]

    # ---- search-1
    def test_a_number_alone_never_puts_an_event_first(self):
        events = {e["id"] for e in KIT_ITEMS if e["k"] == "event"}
        for q in ("12 steps", "12 and 12", "step 4 inventory", "12-step"):
            with self.subTest(q=q):
                self.assertTrue(self.rows(q), q)
                self.assertNotIn(self.rows(q)[0], events, self.rows(q))
        self.assertEqual(self.rows("12 steps")[0], "steps")
        self.assertEqual(self.rows("step 4 inventory")[0], "inventory")
        # …a month's name beside it still does
        self.assertEqual(self.rows("february 12")[0], "jamboree")

    def test_a_number_beside_am_or_pm_is_a_time(self):
        score = lambda q, i: next(h["score"] for h in self.q[q] if h["id"] == i)  # noqa: E731
        self.assertAlmostEqual(score("7 pm", "ev7") / score("7 pm", "post7"), 1, places=6, msg="a time: as any word")
        self.assertAlmostEqual(score("7", "ev7") / score("7", "post7"), 0.2, places=6, msg="alone: no day of it (DAY_ALONE)")

    def test_a_number_and_its_word_are_one(self):
        for q in ("12 traditions", "twelve traditions"):
            self.assertLessEqual({"twelve", "doce"}, set(self.rows(q)), q)
        self.assertIn("steps", self.rows("12 steps"))
        hl = TheKit.r["hl"]
        self.assertEqual(hl[0], "Our <mark>Twelve</mark> Traditions")
        self.assertEqual(hl[1], "Nuestras <mark>Doce</mark> Tradiciones")

    # ---- search-2
    def test_a_plural_finds_its_singular(self):
        self.assertIn("next", self.rows("meetings")[:3])
        self.assertIn("reunion", self.rows("reuniones")[:3])
        self.assertNotIn("notpitch", self.rows("notes"), '"notes" is no "not"')
        ex = TheKit.r["ex"]
        self.assertEqual(ex["meetings"]["groups"][0].get("sing"), ["meeting"])
        self.assertIn("reunion", ex["reuniones"]["groups"][0].get("sing"))
        self.assertEqual(ex["notes"]["groups"][0].get("sing"), ["note"])
        # (since the review of round 50) the Spanish -es only with four letters or more left: "lines" is no "lin", "jones"
        # no "jon"; a word stressed on its last syllable ("francés", "cortés") is no plural at all
        self.assertEqual(ex["lines"]["groups"][0].get("sing"), ["line"])
        self.assertEqual(ex["jones"]["groups"][0].get("sing"), ["jone"])
        self.assertIn("reunion", ex["reuniones"]["groups"][0]["sing"], "reuniones: still reunión")
        for q in ("news", "class", "status", "francés", "cortés"):
            self.assertIsNone(ex[q], f"{q}: looks plural, is not")

    # ---- search-3
    def test_the_words_typed_rank_first(self):
        rows = self.rows("El Paso")
        self.assertEqual(rows[0], "jamboree", rows)
        self.assertLess(rows.index("jamboree"), rows.index("stepten"))
        # a query in two languages keeps what it found with both ("sponsor" ↔ "padrino", "historia" ↔ "story")
        self.assertEqual(set(self.rows("sponsor historia")), {"mysponsor", "padrino"})

    # ---- search-4
    def test_events_soonest_first_and_none_over_before_one_to_come(self):
        for q in ("events", "eventos"):
            ev = [i for i in self.rows(q) if i in {"ev-jan", "ev-dec", "ev-over", "gvm", "jamboree", "chairs", "zone"}]
            self.assertEqual(ev[:4], ["ev-dec", "gvm", "chairs", "ev-jan"], q)
        rows = self.rows("workshop")
        self.assertLess(rows.index("ev-dec"), rows.index("ev-over"))

    def test_a_query_that_names_an_event_to_come(self):
        rows = self.rows("Grapevine Meeting")
        self.assertEqual(rows[0], "gvm", rows)
        self.assertLess(rows.index("gvm"), rows.index("video1"))

    # ---- search-5
    def test_the_magazines_names_rank_pages_before_the_games(self):
        for q in ("grapevine", "la viña", "vina"):
            jump = self.jump(q)
            self.assertEqual(jump[0], "read", f"{q}: {jump}")
        self.assertEqual(self.jump("bingo")[0], "bingo")
        self.assertEqual(self.jump("crucigrama")[0], "crossword")

    # ---- search-6
    def test_question_words_are_left_out_of_a_query(self):
        self.assertEqual(self.rows("how to subscribe")[0], "groupsub")
        self.assertEqual(self.rows("dónde es la reunión")[0], "reunion")
        self.assertIn("whatgvr", self.rows("what is"), "nothing but question words: those")

    def test_a_five_letter_typo_when_nothing_else_is_found(self):
        # fuzzy from six letters, and from five only when a query finds nothing otherwise: "la vinya" finds La Viña
        self.assertIn("read", self.jump("la vinya"))

    def test_price_is_no_prize_and_a_word_as_typed_outranks_a_near_spelling(self):
        self.assertNotIn("prize", self.jump("price"))
        self.assertIn("prices", self.rows("price"))
        rows = self.rows("treasurer")
        self.assertLess(rows.index("treasurers"), rows.index("treasure"), rows)

    # ---- search-8
    def test_did_you_mean_offers_the_sites_own_words(self):
        did = TheKit.r["did"]
        self.assertEqual(did["zom"], {"n": 0, "did": "zoom"})
        self.assertNotEqual(did["donate"]["did"].lower(), "nate")
        for q, d in did.items():
            with self.subTest(q=q):
                if d["did"]:
                    self.assertEqual(len(d["did"].split()), len(q.split()), "as many words as were typed")
                    self.assertNotIn("nate", d["did"].split(), "never a byline's name")
        self.assertEqual(did["xyzzy"]["did"], "")
        self.assertEqual(did["canceled"]["did"], "", "a word the site uses: nothing to offer")

    # ---- search-9
    def test_aa_written_with_dots(self):
        for q in ("a.a.", "A.A."):
            self.assertEqual([h["id"] for h in self.q[q]], [h["id"] for h in self.q["AA"]], q)
        self.assertIn("zone", self.rows("AA"), "a title that says A.A. is found by AA")
        self.assertEqual(TheKit.r["hl"][2], "A.A. World")   # (initials are made words for searching; the text stays)

    # ---- the presentations by their kind's word
    def test_presentation_lists_the_presentations_first(self):
        rows = self.rows("presentation")
        self.assertLess(rows.index("deck"), rows.index("doors"))

    # ---- perf-4
    def test_the_index_built_a_chunk_at_a_time_is_the_same(self):
        self.assertEqual(TheKit.r["async"], TheKit.r["sync"])

    # ---- the review of round 50
    def rows2(self, q: str) -> list[str]:
        return TheKit.r["q2"][q]

    def test_a_number_word_is_itself_first(self):
        # "eleven": the word (and "eleventh") first; its digit only in a title and after — no "11:00 AM" at all
        rows = self.rows("eleven")
        self.assertEqual(rows[0], "pray", rows)
        self.assertLess(rows.index("pray"), rows.index("ep11"), "a title's 11 after the word itself")
        self.assertNotIn("open11", rows, "an 11 in a line (a time, a date) is no eleven")
        self.assertEqual(TheKit.r["ex"]["eleven"]["groups"][0].get("num"), "11")
        # "four" is the start of "fourth" again; "step four": "The Fourth Step Is Private" before "[Season 4, …]"
        self.assertIn("fourth", self.rows("four"))
        rows = self.rows("step four")
        self.assertEqual(rows[0], "fourth", rows)
        self.assertNotIn("ep4", rows[:1])
        # a digit's words are marked whole: "Ten", never the "Ten" of "Tennessee"
        self.assertEqual(TheKit.r["hl"][3], "Tennessee <mark>Ten</mark>")
        # …while a number typed still finds its words ("12 traditions": test_a_number_and_its_word_are_one)
        self.assertFalse(TheKit.r["partial"]["12 steps"])

    def test_a_plural_in_a_phrase_finds_its_singular(self):
        ex = TheKit.r["ex"]
        self.assertEqual(ex["big books"]["groups"][0]["words"], ["big", "books"])
        self.assertEqual([e["sing"] for e in ex["big books"]["groups"][0]["each"]], [[], ["book"]])
        self.assertEqual(self.rows("big books")[0], "bigbook", self.rows("big books"))
        self.assertLess(self.rows("big books").index("bigbook"), self.rows("big books").index("bigtent"))
        self.assertEqual(self.rows("libros grandes")[0], "librogrande", self.rows("libros grandes"))
        self.assertFalse(TheKit.r["partial"]["big books"])

    def test_found_only_with_a_singular_brings_the_partial_ones_too(self):
        rows = self.rows("as bill sees it")
        self.assertEqual(rows[0], "lessons", "all the words (\"see\" for \"sees\"): first")
        self.assertIn("bestofbill", rows, "…and what some of them find")
        self.assertTrue(TheKit.r["partial"]["as bill sees it"])

    def test_a_meeting_ranks_above_its_recordings_in_both_languages(self):
        # the Spanish "reunión": La Viña's open meeting before its (newer) recordings, which say "reunión" as often
        for q in ("reunión", "reuniones"):
            rows = self.rows2(q)
            with self.subTest(q=q):
                self.assertEqual(set(rows[:2]), {"lvopen", "gvopen"}, "the two weekly open meetings first")
                self.assertTrue(all(rows.index("lvopen") < rows.index(f"lvrec{n}") for n in (1, 2, 3, 4)), rows)
        # one word of a longer event title names no event: the weekly open meetings before the monthly "Grapevine Meeting"
        for q in ("meeting", "where is the meeting"):
            rows = self.rows2(q)
            with self.subTest(q=q):
                self.assertLess(rows.index("gvopen"), rows.index("gm"), rows)

    def test_a_number_that_is_no_day_is_a_word(self):
        # 65 is no day of a month: the Area's assembly to come before a post that repeats its name
        for q in ("neta 65", "area 65"):
            rows = self.rows2(q)
            with self.subTest(q=q):
                self.assertEqual(rows[0], "spring", rows)


# The made-up site of tests/test_r37_search.py, its index (library.js searchIndex, both languages) with a bulletin post
# (sections, a Spanish translation) and two online events of this test's own; postSections against the page's mdToc
INDEX_JS = r"""
const nav = (await imp("src/_data/nav.js")).default;
const L = await imp("eleventy/filters/library.js");
const index = {};
for (const lang of ["en", "es"]) index[lang] = JSON.parse(filters.searchIndexJson(input.db, nav, lang, input.site, input.presentations)).items;
// the Bulletin's own reading of a post (its `md` heading ids, its "In this post" list) beside postSections
const toc = (body, ids, idsFrom) => filters.mdToc(body, { h: 3, ids, idsFrom });
const cases = input.toc.map(([body, ids, idsFrom]) => ({ mine: L.postSections(body, ids, idsFrom).sections.map((s) => [s.id, s.title]),
                                                         page: toc(body, ids, idsFrom).map((s) => [s.id, s.text]) }));
out({ index, cases, srcset: [L.thumbSrcset("https://lh3.googleusercontent.com/d/abcDEF_123-x=w600"), L.thumbSrcset("/assets/cache/x.webp"),
                             L.thumbSrcset('https://lh3.googleusercontent.com/d/a"b=w600')] });
"""

POST_EN = ("A short list of ways to support the magazines.\n\n# Why it matters\n\nA meeting in print, every day. The 183 "
           "Challenge.\n\n# What groups can do\n\n- **Subscribe as a group.** A group subscription is Seventh Tradition "
           "support, and many treasurers don't know it is an option.\n\n# Online\n\nAsk for a follow.\n")
POST_ES = ("Una lista breve.\n\n# Por qué importa\n\nUna reunión impresa, todos los días.\n\n# Lo que pueden hacer los grupos\n\n"
           "- **Suscribirse como grupo.** Una suscripción del grupo es apoyo de la Séptima Tradición; muchos tesoreros no lo "
           "saben.\n\n# En línea\n\nPide que te sigan.\n")
TOC_CASES = [
    [POST_EN, "ann-x", POST_EN],
    [POST_ES, "ann-x", POST_EN],                                     # a translation: the original's ids
    ["# Details\n\n## Parking\n\nLot B.\n\n## Food\n\nTacos.\n", "ann-y", ""],   # one top heading: the ones under it
    ["# Same\n\nA.\n\n# Same\n\nB.\n", "ann-z", ""],                  # the same words twice: "-2"
    ["# Only one\n\nText.\n", "ann-w", ""],                          # fewer than two: none
]


def index_fixture() -> dict:
    R37 = r37()
    f = R37.fixture()
    db = copy.deepcopy(f["db"])
    db["announcements"] = {"items": [{
        "id": "ann:2099-01-02-ways-to-support", "source": "committee", "kind": "announcement", "status": "ok", "lang": "en",
        "url": "/bulletin/#2099-01-02-ways-to-support", "title": "Ways to Support Grapevine & La Viña", "date": "2099-01-02",
        "summary": "A short list of ways to support the magazines.", "machine": ["es"],
        "extra": {"slug": "2099-01-02-ways-to-support", "body_md": POST_EN},
        "i18n": {"title": {"en": "Ways to Support Grapevine & La Viña", "es": "Formas de apoyar a La Viña y Grapevine"},
                 "summary": {"es": "Una lista breve."}, "body_md": {"es": POST_ES}}}]}
    # in person and online (a hybrid orientation), and "online" only (a location that is just the platform's name)
    db["events"]["items"].append(R37.SP.item("2099-02-27-test-hybrid", "Test Hybrid Orientation", R37.SP.at(R37.date(2099, 2, 27), "13:00"),
                                             R37.SP.at(R37.date(2099, 2, 27), "17:30"), online_url="https://zoom.us/j/1234567890",
                                             platform="Zoom", **R37.SP.place("Test Group", "1 Main St", "Lewisville", "75067")))
    db["events"]["items"].append(R37.SP.item("2099-03-03-test-zoom-only", "Test Zoom Workshop", R37.SP.at(R37.date(2099, 3, 3), "13:00"),
                                             R37.SP.at(R37.date(2099, 3, 3), "14:00"), online_url="https://zoom.us/j/1234567891",
                                             platform="Zoom", location="Zoom"))
    return {**f, "db": db}


class TheIndex(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = None

    def setUp(self):
        need_minisearch(self)
        if TheIndex.r is None:
            TheIndex.r = run_js(self, INDEX_JS, data={**index_fixture(), "toc": TOC_CASES}, now=r37().BUILT, timeout=300)
        self.en, self.es = TheIndex.r["index"]["en"], TheIndex.r["index"]["es"]

    def entry(self, index: list[dict], ident: str) -> dict:
        found = [e for e in index if e["id"] == ident]
        self.assertTrue(found, ident)
        return found[0]

    # ---- search-7
    def test_post_sections_are_the_bulletins_own(self):
        for (body, ids, _), case in zip(TOC_CASES, TheIndex.r["cases"]):
            with self.subTest(ids=ids, body=body[:20]):
                self.assertEqual(case["mine"], case["page"])
        self.assertEqual([s[0] for s in TheIndex.r["cases"][1]["mine"]],
                         ["ann-x--why-it-matters", "ann-x--what-groups-can-do", "ann-x--online"], "a translation: the original's ids")
        self.assertEqual([s[1] for s in TheIndex.r["cases"][1]["mine"]], ["Por qué importa", "Lo que pueden hacer los grupos", "En línea"])

    def test_a_posts_sections_are_entries_of_their_own(self):
        post = "ann:2099-01-02-ways-to-support"
        for lang, index, pre in (("en", self.en, ""), ("es", self.es, "/es")):
            with self.subTest(lang=lang):
                p = self.entry(index, post)
                self.assertEqual(p["u"], pre + "/bulletin/#2099-01-02-ways-to-support")
                secs = [e for e in index if e["id"].startswith(post + "#")]
                self.assertEqual([e["u"] for e in secs], [pre + "/bulletin/#2099-01-02-ways-to-support--" + s
                                                          for s in ("why-it-matters", "what-groups-can-do", "online")])
                groups = self.entry(index, post + "#what-groups-can-do")
                self.assertEqual(groups["k"], "announcement")
                self.assertIn("Seventh Tradition" if lang == "en" else "Séptima Tradición", groups["x"])
                self.assertTrue(groups["s"].startswith(p["t"] + " · "), "the post's title first in its line")
        self.assertEqual(self.entry(self.es, post + "#what-groups-can-do")["t"], "Lo que pueden hacer los grupos")
        # the post: its headings among its words (and its other language's title)
        x = self.entry(self.en, post)["x"]
        for w in ("Why it matters", "What groups can do", "Online", "Formas de apoyar"):
            self.assertIn(w, x)

    # ---- search-6
    def test_in_person_and_online_is_hybrid(self):
        hy = self.entry(self.en, "ev:manual:2099-02-27-test-hybrid")
        for w in ("hybrid", "in person", "online", "híbrido", "en persona", "en línea", "Zoom"):
            self.assertIn(w, hy["x"], w)
        self.assertIn("Lewisville", hy["s"], "its line: the place")
        only = self.entry(self.en, "ev:manual:2099-03-03-test-zoom-only")
        self.assertNotIn("hybrid", only["x"], "a location that only names the platform is no place")

    # ---- search-11
    def test_a_one_day_events_line_says_its_day_and_time(self):
        w = self.entry(self.en, "ev:manual:2099-02-07-test-writing")
        self.assertRegex(w["s"], r"^Sat, Feb 7 · 10:00\s?AM")
        self.assertIn("February 7, 2099", w["x"], "its whole date, still searched")
        we = self.entry(self.es, "ev:manual:2099-02-07-test-writing")
        self.assertRegex(we["s"], r"^Sáb, 7 de feb · 10:00")
        self.assertIn("7 de febrero de 2099", we["x"])
        # an event over several days keeps its range
        self.assertRegex(self.entry(self.en, "ev:manual:2099-03-19-test-assembly")["s"], r"^Thu, Mar 19\s–\sSat, Mar 21, 2099 · ")

    # ---- search-10
    def test_the_new_sections(self):
        for ident, u in (("section:about-contact", "/about/#contact-title"), ("section:stay-calendar", "/stay-updated/#calendar-title"),
                         ("section:stay-email", "/stay-updated/#email-title"), ("section:offline-install", "/offline/#app-steps-h"),
                         ("section:gvr-glossary", "/gvr/#glossary-title")):
            with self.subTest(section=ident):
                self.assertEqual(self.entry(self.en, ident)["u"], u)
                self.assertEqual(self.entry(self.es, ident)["u"], "/es" + u)
        self.assertIn("contact", self.entry(self.en, "section:about-contact")["x"])
        self.assertIn("contacto", self.entry(self.es, "section:about-contact")["x"])

    # ---- perf-1
    def test_a_drive_thumbnails_smaller_files(self):
        s = TheIndex.r["srcset"]
        self.assertEqual(s[0], "https://lh3.googleusercontent.com/d/abcDEF_123-x=w240 240w, https://lh3.googleusercontent.com/d/abcDEF_123-x=w400 400w, "
                               "https://lh3.googleusercontent.com/d/abcDEF_123-x=w600 600w")
        self.assertEqual(s[1:], ["", ""], "another picture, or an address with a quote: none")


class TheTemplates(unittest.TestCase):
    def test_the_search_page_without_javascript(self):
        page = read("src", "pages", "search.njk")
        self.assertRegex(page, r'<noscript><p class="lib-find-note">.*"search\.noscript" \| t\(lang, \{ host: site\.url', "search-12")
        strings = json.loads(read("src", "_i18n", "library.json"))
        for lang in ("en", "es"):
            self.assertIn("site:{host}", strings["search.noscript"][lang])

    def test_the_description_names_events_and_meetings(self):
        strings = json.loads(read("src", "_i18n", "library.json"))
        for key in ("search.meta_desc", "search.subtitle"):
            self.assertRegex(strings[key]["en"], r"^(Search )?[Ee]vents, meetings, orientations", key)
            self.assertRegex(strings[key]["es"], r"^(Busca )?[Ee]ventos, reuniones, orientaciones", key)
            self.assertLessEqual(len(strings[key]["en"]), 160, key)
            self.assertLessEqual(len(strings[key]["es"]), 160, key)
        self.assertIn('x(t("search.meta_desc"))', read("src", "pages", "opensearch.11ty.js"), "OpenSearch says the same")

    def test_the_documents_cards(self):
        page, js = read("src", "pages", "documents.njk"), read("src", "assets", "js", "library.js")
        # perf-1: a Drive picture's smaller files, sizes="auto" — on both <img> of a card, the page's and the script's
        self.assertEqual(page.count('{% if thSet %} srcset="{{ thSet }}" sizes="auto, (min-width: 40rem) 300px, 100vw"{% endif %}'), 2)
        self.assertIn("{%- set thSet = d.th | libThumbSet %}", page)
        self.assertEqual(js.count("src=\"' + th + '\"' + ths + '"), 2)
        # uiux-9: a secondary button, the note its title — no line in every card
        for src in (page, js):
            self.assertIn("btn-secondary btn-sm lib-web-btn", src)
            self.assertNotIn("btn-primary btn-sm lib-web-btn", src)
            self.assertNotIn("lib-web-note", src)
        self.assertIn('title="{{ \'committee.docs.present_web_note\' | t(lang) }}" aria-describedby="lib-present-note"', page)
        self.assertIn("'\" title=\"' + esc(S.presentNote) + '\" aria-describedby=\"lib-present-note\">'", js)
        # (the review of round 50) the note once for the page, every such button's description
        self.assertIn('<p id="lib-present-note" class="sr-only">{{ \'committee.docs.present_web_note\' | t(lang) }}</p>', page)
        # (the review of round 50) the hero's teaser takes the cards' 300-pixel width on a wide screen, never "auto": the
        # same picture in both is then one file, one download
        self.assertIn('{% if ldSet %} srcset="{{ ldSet }}" sizes="(min-width: 40rem) 300px, 160px"{% endif %}', page)
        self.assertNotIn(".lib-web-note", read("src", "assets", "css", "areas", "library.css"))

    def test_the_list_views_new_badge_is_readable(self):
        css = read("src", "assets", "css", "areas", "library.css")
        m = re.search(r'\.lib-results\[data-view="list"\] \.lib-new \{[^}]*font-size: ([\d.]+)rem', css)
        self.assertTrue(m)
        # (12 px since the second pass of round 50: the site's least — 11 px before, 9.6 px until round 50)
        self.assertGreaterEqual(float(m.group(1)) * 16, 12, "screens-9: 9.6 px was too small")

    # ---- the second pass of round 50
    def test_the_collections_numbers_are_readable(self):
        css = read("src", "assets", "css", "areas", "library.css")
        m = re.search(r"\.lib-col-n \{[^}]*font-size: ([\d.]+)rem", css)
        self.assertTrue(m)
        self.assertGreaterEqual(float(m.group(1)) * 16, 12, "uiux-11: 11.52 px")
        # a collection with nothing under the search and filters: dimmed by its frame and picture, its words kept
        self.assertRegex(css, r'\.lib-col\[data-zero\]:not\(\[aria-pressed="true"\]\) \{[^}]*border-style: dashed')
        self.assertNotRegex(css, r"\.lib-col\[data-zero\][^{]*\{[^}]*opacity", "never its words' contrast")

    def test_no_small_print_under_12px(self):
        """(uiux-11, the review of round 50's second pass) the filters' counts, the collections' descriptions, a result's
        line of kind · source · date and its host, a jump link's line, the unlinked file's note: 11.5–11.8 px before."""
        css = read("src", "assets", "css", "areas", "library.css")
        for sel in (r"\.lib-chip-n", r"\.lib-col-desc", r"\.ss-meta", r"\.ss-host", r"\.ss-jump \.ss-jump-d", r"\.lib-orphan",
                    r"\.lib-col-n", r'\.lib-results\[data-view="list"\] \.lib-new'):
            with self.subTest(sel=sel):
                sizes = re.findall(r"(?:^|[}\s])" + sel + r" \{[^}]*?font-size: ([\d.]+)rem", css)
                self.assertTrue(sizes, sel)
                for size in sizes:
                    self.assertGreaterEqual(float(size) * 16, 12, sel)
        # the paper tile's format label (9.6 px) is a picture's: the whole tile is hidden from screen readers
        page = read("src", "pages", "documents.njk")
        self.assertRegex(page, r'<div class="lib-tile" data-tone="\{\{ d\.s \}\}" aria-hidden="true">\s*<span class="lib-sheet">.*lib-sheet-ft')

    def test_a_focused_search_result_has_a_real_outline(self):
        css = read("src", "assets", "css", "areas", "library.css")
        rules = re.findall(r"([^{}]*\.ss-result > a\[data-nav\]:focus-visible[^{}]*)\{([^}]*)\}", css)
        self.assertTrue(rules)
        for sel, body in rules:
            self.assertNotIn("outline: none", body, f"a11y-2: {sel.strip()} — forced colours drop a box-shadow ring")
        self.assertTrue(any(re.search(r"outline: 3px solid var\(--c-gv\)", body) for _, body in rules))

    def test_the_language_badge_says_its_words(self):
        page, js, ss = read("src", "pages", "documents.njk"), read("src", "assets", "js", "library.js"), read("src", "assets", "js", "search.js")
        for name, src in (("documents.njk", page), ("library.js", js), ("search.js", ss)):
            with self.subTest(src=name):
                self.assertFalse('class="badge-muted uppercase"' in src, "a11y-7: the code read aloud as a word")
                self.assertIn('<span class="uppercase" aria-hidden="true">', src)
        self.assertIn('<span class="sr-only">{{ langHelp }}</span>', page)
        self.assertIn("'</span><span class=\"sr-only\">' + esc(langHelp) + \"</span></span>\"", js)
        self.assertIn("'</span><span class=\"sr-only\">' + esc(lt) + \"</span></span>\"", ss)

    def test_the_preview_frame_is_out_of_the_tab_order(self):
        self.assertTrue('<iframe id="lib-preview-frame" tabindex="-1"' in read("src", "pages", "documents.njk"), "a11y-1")


# =========================================================================== the second pass of round 50
def r41():
    """tests/test_r41_documents.py: its made-up files (crawled, drive …) and its build of the Documents page — imported
    when a test needs them (as r37)."""
    import test_r41_documents
    return test_r41_documents


PRICE_JS = PAGE_JS + r"""
const p = page({ url: "https://example.test/aagrapevine/documents/", globals: { SITE: { lang: "en", base: "/aagrapevine/" } },
                 scripts: ["node_modules/minisearch/dist/umd/index.js", "src/assets/js/app.js"] });
vm.runInContext(fs.readFileSync("src/assets/js/search.js", "utf8"), p.win, { filename: "search.js" });
const K = p.win.GV.searchKit;
const R = { ex: {}, q: {} };
for (const q of ["price", "pricing", "prices", "writing", "free", "meeting", "home group", "news"].concat(input.phrases)) R.ex[q] = K.expand(q);
// the Documents page's own index (library.js ensureIndex: its fields and weights)
const ms = K.create(["t", "o", "x", "r", "c"], { t: 3, o: 2, x: 1, r: 0.6, c: 0.8 });
ms.addAll(input.docs.map((d, i) => ({ id: i, t: d[1], o: "", x: "", r: "", c: d[2] })));
for (const q of ["price", "prices", "pricing", "price 2027", "prize"]) R.q[q] = K.search(ms, q).hits.map((h) => input.docs[h.id][0]);
// the site search's index (kit.siteIndex) on made-up entries: a word as typed and its -ing form
const site = K.siteIndex(input.site);
R.site = Object.fromEntries(input.siteQueries.map((q) => [q, K.search(site, q).hits.map((h) => input.site[h.id].id)]));
out(R);
"""
PRICE_DOCS = [["update", "Grapevine & La Viña Pricing Update - Effective January 1, 2027", "Meeting notes NETA 65"],
              ["release", "Announces A Price Increase", "News Grapevine"],
              ["sheet", "AAGV 2024 Pricing", "News Grapevine"],
              ["wheel", "Prize Wheel", "Games"],
              ["audio", "Audiobook The Language of the Heart", "Postcards Grapevine"]]
# AA's dictionary phrases (search.js BILINGUAL): none of their words has an -ing form (Array.map's index once said so)
PHRASES = {"general service": "servicing", "central office": "officing", "libro grande": "granding", "grupo base": "basing",
           "young people": "peopling", "general service representative": "representativing"}
# (the review of round 50's second pass) the real index's shape: "give" and "change" common words, their -ing forms rare
# ones — BM25 ranks a rare word higher, and the -ing form counted as the word typed put "Giving Back" first on "give"
_e = lambda i, k, t, s="", d="2025-06-01": {"id": i, "k": k, "t": t, "s": s, "x": "", "d": d, "l": "en"}  # noqa: E731
ING_SITE = [
    _e("gift", "pdf", "Give a Gift Subscription", "Give the meeting in print to a friend or a group."),
    _e("giveback", "article", "A Great Way to Give Back", "I give what was given to me."),
    _e("giveway", "post", "Give it away to keep it", "We give it away."),
    _e("givetime", "article", "Give Time", "Give your time to the group."),
    _e("giving", "article", "Giving Back", "Service keeps me sober."),
    _e("givingaway", "article", "Giving It Away", "A sponsor's story."),
    _e("change", "section", "Prices change on January 1, 2027", "The new prices of AA Grapevine and La Viña."),
    _e("courage", "episode", "Courage to Change", "The courage to change the things we can."),
    _e("changed", "post", "Change is scary", "Change is scary, even if it promises a better life."),
    _e("changing", "article", "Truly Life-Changing", "A newcomer's story."),
    _e("release", "pdf", "Announces A Price Increase", "AA Grapevine announces a price increase.", "2026-12-04"),
    _e("update", "document", "Grapevine & La Viña Pricing Update - Effective January 1, 2027", "", "2026-10-01"),
    _e("high", "article", "A High Price", "What my drinking cost me."),
]
ING_QUERIES = ["give", "giving", "change", "changing", "price", "pricing"]


class PriceWords(unittest.TestCase):
    r: dict = {}

    def setUp(self):
        need_minisearch(self)
        if not PriceWords.r:
            PriceWords.r.update(run_js(self, PRICE_JS, data={"docs": PRICE_DOCS, "phrases": list(PHRASES), "site": ING_SITE,
                                                             "siteQueries": ING_QUERIES}, needs_modules=False, now=NOW))

    def ing(self, q: str, i: int = 0) -> list:
        ex = PriceWords.r["ex"][q]
        return (ex or {"groups": [{}]})["groups"][i].get("ing") or []

    def test_a_word_in_e_and_its_ing_form_find_each_other(self):
        self.assertEqual(self.ing("price"), ["pricing"], "finders-1")
        self.assertEqual(self.ing("pricing"), ["price", "prices"])
        self.assertIn("pricing", self.ing("prices"), "a plural's singular's -ing form too")
        self.assertEqual(PriceWords.r["ex"]["prices"]["groups"][0]["sing"], ["price"])
        self.assertEqual(self.ing("writing")[:1], ["write"])
        self.assertEqual(self.ing("free"), [], "after a vowel the e stays: freeing")
        self.assertIsNone(PriceWords.r["ex"]["news"])
        # (the review of round 50's second pass) a list of its own, never a word's other number (`vars`: as high as the
        # word typed)
        for q in ("price", "pricing", "prices", "writing"):
            g = PriceWords.r["ex"][q]["groups"][0]
            self.assertTrue(g["ing"], q)
            self.assertFalse(set(g["ing"]) & set(g.get("vars") or []), q)
        # never inside one of AA's phrases ("home group" is no "homing group")
        self.assertEqual(PriceWords.r["ex"]["home group"]["groups"], [{"words": ["home", "group"], "alts": [["grupo", "base"]]}])

    def test_no_ing_form_inside_a_phrase(self):
        """(the review of round 50's second pass) expand()'s phrase words went through Array.map, whose index (1, 2 …)
        read as "a word on its own": "general service" looked for "servicing", "libro grande" for "granding"."""
        for q, wrong in PHRASES.items():
            ex = PriceWords.r["ex"][q]
            with self.subTest(q=q):
                self.assertGreater(len(ex["groups"][0]["words"]), 1, "one of AA's phrases")
                forms = json.dumps(ex)
                self.assertNotIn(wrong, forms)
                self.assertNotIn('"ing"', forms)
                for e in ex["groups"][0].get("each") or []:
                    self.assertEqual(set(e), {"vars", "sing"})

    def test_the_word_as_typed_outranks_its_ing_form(self):
        """(the review of round 50's second pass) the -ing form adds what only it finds, after the word typed: "give"
        listed "Giving Back" and "Giving It Away" first, "change" "Truly Life-Changing"."""
        q = PriceWords.r["site"]
        for word, typed, ing in (("give", {"gift", "giveback", "giveway", "givetime"}, {"giving", "givingaway"}),
                                 ("change", {"change", "courage", "changed"}, {"changing"}),
                                 ("price", {"release", "high"}, {"update"})):
            with self.subTest(q=word):
                self.assertLessEqual(ing, set(q[word]), "still found")
                self.assertEqual(set(q[word][:len(typed)]), typed, q[word])
        # …and the other way round: the -ing word typed first, its -e word's after it
        self.assertEqual(set(q["giving"][:2]), {"giving", "givingaway"})
        self.assertIn("gift", q["giving"])
        self.assertEqual(q["changing"][0], "changing")
        self.assertEqual(q["pricing"][0], "update")
        self.assertIn("release", q["pricing"])

    def test_price_finds_the_pricing_update(self):
        q = PriceWords.r["q"]
        for word in ("price", "prices", "price 2027"):
            with self.subTest(q=word):
                self.assertIn("update", q[word], "the committee's notice of the 2027 prices")
        self.assertIn("release", q["pricing"])
        self.assertNotIn("wheel", q["price"], '"price" is still no "prize"')
        self.assertEqual(q["price 2027"][0], "update")


SEARCH_BADGE_JS = PAGE_JS + r"""
const ids = ["ss-q", "ss-clear", "ss-status", "ss-results", "ss-more", "ss-jump-wrap", "ss-jump", "ss-kinds-wrap", "ss-start",
             "ss-none", "ss-partial", "ss-error", "ss-loading", "ss-did", "ss-none-kind", "ss-layout", "ss-none-title", "ss-none-kind-btn", "ss-retry"];
const cfg = { lang: "en", locale: "en-US", index: "/search-index.json", title: "Search", kinds: { article: "Story", pdf: "Document", video: "Video" }, groups: {},
              src: { gv: "Grapevine", lv: "La Viña" }, langTitle: { es: "Document in Spanish" }, langOrig: { es: "Originally in Spanish" },
              langIn: { es: "In Spanish" },
              s: { count: "{n} results", countOne: "1 result", countIn: "", noneTitle: "", noneKind: "", isNew: "New", auto: "", autoHelp: "", external: "",
                   subscriber: "", subscriberTitle: "", byline: "", tbc: "", tbcHelp: "", episodePage: "", present: "" } };
const html = '<form id="ss-form"><input id="ss-q"></form><section id="site-search">' + ids.slice(1).map((i) => (i === "ss-results" ? '<ol id="' + i + '"></ol>' : '<div id="' + i + '"></div>')).join("") +
             '</section><template id="ss-icons"></template><script type="application/json" id="ss-config">' + JSON.stringify(cfg) + '</script>';
const fetch = async () => ({ ok: true, json: async () => ({ items: input }) });
const p = page({ url: "https://example.test/aagrapevine/search/?q=sobriedad", html, globals: { SITE: { lang: "en", base: "/aagrapevine/" }, fetch },
                 scripts: ["node_modules/minisearch/dist/umd/index.js", "src/assets/js/app.js", "src/assets/js/search.js"] });
await p.ready();
await p.tick(500);
out(p.$$("#ss-results li").map((li) => { const b = li.querySelector(".ss-meta .badge-muted");
  return [li.querySelector("a[data-nav]").getAttribute("href"), b && b.outerHTML]; }));
"""


class LanguageBadges(unittest.TestCase):
    """(a11y-7) /search/'s results: a result in the other language says so with its code to the eye and in words to a
    screen reader — "Document in Spanish" for a document, "Originally in Spanish" for what its page shows translated (a
    story, a video, a bulletin post), "In Spanish" for an event, a meeting, a flyer (the review of round 50's second
    pass: La Viña's Spanish meeting was "Originally in Spanish")."""
    def test_the_search_results_badge(self):
        need_minisearch(self)
        items = [{"id": "a", "k": "article", "t": "Sobriedad", "u": "/a/", "src": "lv", "l": "es"},
                 {"id": "d", "k": "pdf", "t": "Sobriedad (folleto)", "u": "/d.pdf", "src": "lv", "l": "es"},
                 {"id": "v", "k": "video", "t": "Sobriedad en video", "u": "/v/", "src": "lv", "l": "es"},
                 {"id": "n", "k": "announcement", "t": "Sobriedad: aviso", "u": "/n/", "src": "neta", "l": "es"},
                 {"id": "e", "k": "event", "t": "Sobriedad en Fort Worth", "u": "/e/", "src": "lv", "l": "es"},
                 {"id": "m", "k": "meeting", "t": "Reunión de sobriedad", "u": "/m/", "src": "lv", "l": "es"},
                 {"id": "f", "k": "flyer", "t": "Sobriedad (volante)", "u": "/f/", "src": "lv", "l": "es"},
                 {"id": "i", "k": "issue", "t": "Sobriedad (revista)", "u": "/i/", "src": "lv", "l": "es"}]
        r = dict(run_js(self, SEARCH_BADGE_JS, data=items, needs_modules=False))
        def badge(words):
            return f'<span class="badge-muted" title="{words}"><span class="uppercase" aria-hidden="true">es</span><span class="sr-only">{words}</span></span>'
        self.assertEqual(r["/aagrapevine/d.pdf"], badge("Document in Spanish"))
        for u in ("a", "v", "n"):
            self.assertEqual(r[f"/aagrapevine/{u}/"], badge("Originally in Spanish"), u)
        for u in ("e", "m", "f", "i"):
            self.assertEqual(r[f"/aagrapevine/{u}/"], badge("In Spanish"), u)


# ---- old price sheets (extra.old_prices: scripts/sync/pdf_curate.py rule e — in the data from the next sync)
def price_files() -> tuple[list, list]:
    """The made-up crawled documents of tests/test_r41_documents.py, and price sheets: two current notices, two old
    price sheets (extra.old_prices), two price lists of the same words (2023, and November 2026), an unlinked one, one
    whose old_prices is no day (no mark). The newest notice and one old price sheet were first found this month
    (is_new: NEW)."""
    m = r41()
    out = []
    add = lambda n, en, es, cat, tags, date, lang="en", host="www.aagrapevine.org", new=False, **ex: out.append(  # noqa: E731
        (lambda d: (d["extra"].update(ex), d)[1])(m.crawled(n, en, es, host, cat, tags, date, lang, new=new)))
    add(40, "Announces A Price Increase", "Anuncia un aumento de precio", "news", [], "2026-12-04", new=True)
    add(41, "Grapevine & La Viña Pricing Update - Effective January 1, 2027", "Actualización de precios de Grapevine y La Viña", "news", [], "2026-10-01")
    add(42, "AAGV 2024 Pricing", "Precios de AAGV 2024", "news", [], "2024-02-16", old_prices="2027-01-01")
    add(43, "GV Annual Prices", "Precios anuales de GV", "gvr", ["postcard"], "2024-05-02", old_prices="2027-01-01", new=True)
    add(44, "Group price list", "Lista de precios para grupos", "order-form", [], "2023-03-01")
    add(45, "Group price list 2027", "Lista de precios para grupos 2027", "order-form", [], "2026-11-20")
    add(46, "LV price list, unlinked", "Lista de precios de LV", "news", [], "2026-11-01", "es", "www.aalavina.org", orphan=True)
    add(47, "Price notice with no day", "Aviso de precios", "news", [], "2025-01-15", old_prices="soon")
    return m.PDFS + out, m.DRIVE


OLD = ["pdf:00000000002b", "pdf:00000000002a"]          # 43 (May 2024), 42 (February 2024): newest first
NEW = ["pdf:000000000028", "pdf:00000000002b"]          # 40 (a current notice), 43 (an old price sheet): is_new
UNLINKED = "pdf:00000000002e"                            # 46

LIST_JS = r"""
const D = { pdfs: { items: input.pdfs }, drive: { items: input.drive } };
const site = { drive: { pinned_flyers: input.pins } }, presentations = { decks: input.decks };
const R = {};
for (const lang of ["en", "es"]) {
  const docs = filters.libDocs(D, lang, site, presentations);
  const idx = JSON.parse(filters.libIndexJson(D, lang, site, presentations));
  R[lang] = {
    ids: docs.map((d) => d.id), op: Object.fromEntries(docs.filter((d) => d.op).map((d) => [d.id, d.op])),
    idxOp: Object.fromEntries(idx.items.filter((d) => d.op).map((d) => [d.id, d.op])), idxIds: idx.items.map((d) => d.id),
    n: docs.filter((d) => d.n).map((d) => d.id), idxN: idx.items.filter((d) => d.n).map((d) => d.id), nw: filters.libFacets(docs, lang).nw,
    // the list without JavaScript, past the first 5 cards
    others: filters.libNoscriptGroups(docs, lang, 5).map((g) => [g.key, g.label, g.docs.map((d) => d.id)]),
    shown: docs.slice(0, 5).map((d) => d.id), cats: filters.libFacets(docs, lang).cat.map((c) => c.key),
  };
}
// the site search's entries of these documents: an old price sheet is something over ("z": search.js PAST_RANK)
const realSite = (await imp("src/_data/site.js")).default();
const items = JSON.parse(filters.searchIndexJson(D, { primary: [], footer: [] }, "en", realSite, presentations)).items;
R.z = Object.fromEntries(items.filter((e) => e.id && e.id.startsWith("pdf:")).map((e) => [e.id, !!e.z]));
R.siteN = items.filter((e) => e.id && e.id.startsWith("pdf:") && e.n).map((e) => e.id);
out(R);
"""


class OldPricesList(unittest.TestCase):
    r: dict = {}

    def setUp(self):
        if not OldPricesList.r:
            pdfs, drive = price_files()
            OldPricesList.r.update(run_js(self, LIST_JS, data={"pdfs": pdfs, "drive": drive, "pins": r41().PINS, "decks": r41().DECKS},
                                          now="2026-12-14T15:00:00Z", timeout=300))

    def test_an_old_price_sheet_is_marked_on_its_card_and_in_the_list(self):
        for lang in ("en", "es"):
            r = OldPricesList.r[lang]
            with self.subTest(lang=lang):
                self.assertEqual(r["op"], {i: "2027-01-01" for i in OLD}, "content-12: a day, and only a day ('soon' is none)")
                self.assertEqual(r["idxOp"], r["op"], "/library-index.json says it (library.js)")

    def test_an_old_price_sheet_is_never_new(self):
        """(the review of round 50's second pass) a sheet first found this month said "New" and "Earlier prices" together,
        counted under "Only new" and was "New" in the site search."""
        current, old = NEW
        for lang in ("en", "es"):
            r = OldPricesList.r[lang]
            with self.subTest(lang=lang):
                self.assertIn(current, r["n"], "a current notice first found this month is new")
                self.assertNotIn(old, r["n"])
                self.assertNotIn(old, r["idxN"], "/library-index.json")
                self.assertIn(current, r["idxN"])
                self.assertEqual(r["nw"], len(r["n"]), '"Only new" counts what shows "New"')
        self.assertIn(current, OldPricesList.r["siteN"])
        self.assertNotIn(old, OldPricesList.r["siteN"], "the site search's badge")

    def test_after_the_current_documents_and_the_unlinked_ones(self):
        for lang in ("en", "es"):
            ids = OldPricesList.r[lang]["ids"]
            with self.subTest(lang=lang):
                self.assertEqual(ids[-2:], OLD, "the old price sheets last, newest first")
                self.assertEqual(ids[-3], UNLINKED, "a file no page links any more before them")
                self.assertEqual(OldPricesList.r[lang]["idxIds"], ids, "the list's order is the page's")
        self.assertTrue(all(OldPricesList.r["z"][i] for i in OLD), "the site search ranks them as something over")
        self.assertFalse(OldPricesList.r["z"]["pdf:000000000028"], "a current notice is not")

    def test_the_list_without_javascript(self):
        for lang in ("en", "es"):
            r = OldPricesList.r[lang]
            with self.subTest(lang=lang):
                listed = [i for _, _, ids in r["others"] for i in ids]
                want = [i for i in r["ids"][5:] if i.startswith("pdf:") and i not in OLD]
                self.assertEqual(sorted(listed), sorted(want), "finders-9: every other document past the first cards")
                self.assertFalse(set(listed) & set(r["shown"]), "never one of the first cards again")
                self.assertFalse([i for i in listed if i.startswith("drive:")], "the committee's files have their own list")
                keys = [k for k, _, _ in r["others"]]
                self.assertEqual(keys, [k for k in r["cats"] if k in keys], "by type, in the Type filter's order")
                for _, _, ids in r["others"]:
                    self.assertEqual(ids, [i for i in r["ids"] if i in ids], "newest first in each")


PAGE_SCRIPT_JS = PAGE_JS + r"""
const DROP = new Set(["is-fresh"]);
function sig(card) {
  const el = (e) => {
    const a = {};
    for (const n of ["href", "aria-hidden", "aria-label", "lang", "title", "datetime"]) if (e.hasAttribute(n)) a[n] = e.getAttribute(n);
    const cls = (e.getAttribute("class") || "").split(/\s+/).filter((c) => c && !DROP.has(c)).join(" ");
    const text = e.localName === "time" || e.localName === "svg" ? "" : [...e.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join("").replace(/\s+/g, " ").trim();
    return [e.localName, cls, a, text, [...e.children].map(el)];
  };
  return JSON.stringify(el(card.querySelector(".lib-badges")));
}
async function open(at) {
  const fetch = () => Promise.resolve({ ok: true, json: () => Promise.resolve(JSON.parse(JSON.stringify(input.idx))) });
  const p = page({ html: input.html, url: "https://example.test/aagrapevine/" + input.pre + "documents/" + at,
                   globals: { SITE: { lang: input.lang, base: "/aagrapevine/" }, fetch },
                   scripts: ["node_modules/minisearch/dist/umd/index.js", "src/assets/js/app.js", "src/assets/js/search.js", "src/assets/js/library.js"] });
  p.win.__clock.now = Date.parse("2026-12-14T15:00:00Z");        // (the page's clock: this test's day, for "the newer first")
  await p.ready();
  await p.tick(50);
  return p;
}
const ids = (p) => p.$$("#lib-results .lib-card").map((c) => c.id.slice(4).replace("-", ":"));
const cols = (p) => Object.fromEntries(p.$$(".lib-col").map((b) => [b.getAttribute("data-col"), [b.querySelector(".lib-col-n").textContent, b.hasAttribute("data-zero")]]));
const R = {};
let p = await open("");
R.ssrBadges = Object.fromEntries(p.$$("#lib-results .lib-card").map((c) => [c.id, sig(c)]));
const newOn = (p) => p.$$("#lib-results .lib-card").filter((c) => c.querySelector(".lib-new")).map((c) => c.id);
R.ssrNew = newOn(p);
R.ssrCols = cols(p);
R.first = { ids: ids(p), errors: p.errors.map(String) };
// a filter on and off: every card drawn by the script
const chip = p.$('.lib-chip[data-f="src"][data-v="gv"]');
p.click(chip); await p.tick(10); p.click(chip); await p.tick(10);
R.jsBadges = Object.fromEntries(p.$$("#lib-results .lib-card").map((c) => [c.id, sig(c)]));
R.jsNew = newOn(p);
R.jsCols = cols(p);
R.jsIds = ids(p);
// a search: its order, the collections' numbers — and what each collection then shows
const q = p.$("#lib-q");
q.value = input.q; p.fire(q, "input"); await p.tick(300);
R.search = { ids: ids(p), cols: cols(p), shows: {} };
for (const b of p.$$(".lib-col")) {
  p.click(b); await p.tick(10);
  R.search.shows[b.getAttribute("data-col")] = p.$$("#lib-results .lib-card").length;
  p.click(b); await p.tick(10);
}
// the same with a filter on
p.click(p.$('.lib-chip[data-f="src"][data-v="gv"]')); await p.tick(10);
R.filtered = { cols: cols(p), shows: {} };
for (const b of p.$$(".lib-col")) {
  p.click(b); await p.tick(10);
  R.filtered.shows[b.getAttribute("data-col")] = p.$$("#lib-results .lib-card").length;
  p.click(b); await p.tick(10);
}
p.click(p.$('.lib-chip[data-f="src"][data-v="gv"]')); await p.tick(10);
q.value = ""; p.fire(q, "input"); await p.tick(300);
R.cleared = cols(p);
const sort = p.$("#lib-sort");
for (const s of ["old", "az"]) { sort.value = s; p.fire(sort, "change"); await p.tick(10); R[s] = ids(p); }
sort.value = "rel"; p.fire(sort, "change"); await p.tick(10);
q.value = "price list"; p.fire(q, "input"); await p.tick(300);
R.priceList = ids(p);
R.errors = p.errors.map(String);
R.frame = p.$("#lib-preview-frame").getAttribute("tabindex");
out(R);
"""


class OldPricesPage(unittest.TestCase):
    """The Documents page built on the made-up files (and test_r41_documents' committee files), both languages, and its
    script on it."""
    R: dict = {}
    B: dict = {}
    N: dict = {}

    def result(self, lang: str) -> dict:
        need_minisearch(self)
        m = r41()
        if not OldPricesPage.B:
            pdfs, drive = price_files()
            OldPricesPage.B.update(run_js(self, m.BUILD_JS, data={"prefix": m.PREFIX, "pins": m.PINS, "decks": m.DECKS, "cases": [["op", pdfs, drive]]},
                                          now="2026-12-14T15:00:00Z", timeout=600, env={"STRICT_BUILD": "", "ONLY": ""})["op"])
        if lang not in OldPricesPage.R:
            pre = "es/" if lang == "es" else ""
            html = OldPricesPage.B[f"/{pre}documents/"]
            idx = json.loads(OldPricesPage.B[f"/{pre}library-index.json"])
            # (a list that says an old price sheet is new — the build never does: the page's script agrees with it anyway)
            OldPricesPage.N[lang] = [d["id"] for d in idx["items"] if d.get("n")]
            for d in idx["items"]:
                if d["id"] in OLD:
                    d["n"] = 1
            OldPricesPage.R[lang] = run_js(self, PAGE_SCRIPT_JS, data={
                "html": re.sub(r"<noscript>.*?</noscript>", "", html, flags=re.S), "idx": idx,
                "pre": pre, "lang": lang, "q": "price"}, needs_modules=False, now="2026-12-14T15:00:00Z", timeout=300)
            OldPricesPage.R[lang]["html"] = html
        return OldPricesPage.R[lang]

    def test_the_old_prices_badge(self):
        for lang, word, help_ in (("en", "Earlier prices", "AA Grapevine's newest prices apply from January 1, 2027"),
                                  ("es", "Precios anteriores", "Los precios más recientes de AA Grapevine rigen a partir del 1 de enero de 2027")):
            r = self.result(lang)
            with self.subTest(lang=lang):
                self.assertEqual(r["errors"], [])
                for i in OLD:
                    card = "doc-" + i.replace(":", "-")
                    badges = json.loads(r["ssrBadges"][card])
                    old = [b for b in badges[4] if "lib-old" in b[1]]
                    self.assertEqual(len(old), 1, f"{card}: one badge")
                    self.assertEqual(old[0][3], word)
                    self.assertEqual(old[0][2].get("title"), help_)
                    self.assertEqual([k[3] for k in old[0][4] if "sr-only" in k[1]], [": " + help_])
                    self.assertEqual(r["jsBadges"][card], r["ssrBadges"][card], "the script's card says the same (renderCard ↔ docCard)")
                others = [c for c in r["ssrBadges"] if c not in {"doc-" + i.replace(":", "-") for i in OLD}]
                self.assertFalse([c for c in others if "lib-old" in r["ssrBadges"][c]], "no other card")
                for c in others:
                    self.assertEqual(r["jsBadges"][c], r["ssrBadges"][c], c)

    def test_an_old_price_sheet_never_says_new(self):
        """(the review of round 50's second pass) "New" and "Earlier prices" on one card: the page's own cards (the build)
        and the script's (library.js isNew), even with a list that marks it new."""
        current, old = (("doc-" + i.replace(":", "-")) for i in NEW)
        for lang in ("en", "es"):
            r = self.result(lang)
            with self.subTest(lang=lang):
                self.assertIn(NEW[0], OldPricesPage.N[lang], "the build's list: the current notice is new")
                self.assertNotIn(NEW[1], OldPricesPage.N[lang], "…the old price sheet is not")
                self.assertIn(NEW[1], r["first"]["ids"], "its card is on the page")
                self.assertIn(NEW[1], r["jsIds"], "…and drawn by the script")
                self.assertIn(current, r["ssrNew"])
                self.assertNotIn(old, r["ssrNew"], "the page's own card")
                self.assertIn(current, r["jsNew"])
                self.assertNotIn(old, r["jsNew"], "the script's card")
                self.assertFalse([c for c in r["jsNew"] if c in {"doc-" + i.replace(":", "-") for i in OLD}])

    def test_the_language_badge_and_the_frame(self):
        for lang, other, words in (("en", "es", "Document in Spanish"), ("es", "en", "Documento en inglés")):
            r = self.result(lang)
            with self.subTest(lang=lang):
                found = re.findall(r'<span class="badge-muted" title="([^"]*)"><span class="uppercase" aria-hidden="true">(\w+)</span><span class="sr-only">([^<]*)</span></span>', r["html"])
                self.assertTrue(found, "a11y-7")
                self.assertIn((words, other, words), found)
                self.assertFalse('class="badge-muted uppercase"' in r["html"], "a11y-7")
                self.assertEqual(r["frame"], "-1", "a11y-1: Drive's frame out of the Tab order")

    def test_old_price_sheets_last_in_every_order_but_a_to_z(self):
        r = self.result("en")
        self.assertEqual(r["first"]["ids"][-2:], OLD, "the page's own cards")
        self.assertEqual(r["jsIds"][-2:], OLD, "the script's")
        self.assertEqual(r["old"][-2:], OLD[::-1], "oldest first: still after the current ones")
        self.assertNotEqual(r["az"][-2:], OLD[::-1], "A–Z: the titles alone")
        s = r["search"]["ids"]
        self.assertEqual(sorted(s[-2:]), sorted(OLD), 'finders-1: "price" lists the prices of today first')
        self.assertIn("pdf:000000000029", s, "the Pricing Update, found by its -ing form")
        self.assertEqual(s[0], "pdf:000000000028", "the newest notice of the new prices first")
        # (since the review of round 50's second pass the -ing form counts for far less than the word typed: the current
        # "Group price list 2027" says "price" itself and comes before the "Pricing Update" — every old sheet after both)
        self.assertLess(s.index("pdf:00000000002d"), s.index("pdf:000000000029"), "the word as typed before its -ing form")
        self.assertLess(s.index("pdf:000000000029"), min(s.index(i) for i in OLD), "the Pricing Update before every old sheet")

    def test_the_newer_of_two_documents_of_the_same_words_first(self):
        s = self.result("en")["priceList"]
        self.assertLess(s.index("pdf:00000000002d"), s.index("pdf:00000000002c"), "November 2026's price list before 2023's")

    def test_the_collections_count_what_they_would_show(self):
        for lang in ("en", "es"):
            r = self.result(lang)
            with self.subTest(lang=lang):
                self.assertEqual(r["jsCols"], r["ssrCols"], "no search, no filter: the build's numbers")
                self.assertFalse([k for k, (_, zero) in r["ssrCols"].items() if zero])
                for case in ("search", "filtered"):
                    x = r[case]
                    with self.subTest(case=case):
                        self.assertEqual({k: int(n) for k, (n, _) in x["cols"].items()}, x["shows"], "finders-8")
                        self.assertEqual({k for k, (n, zero) in x["cols"].items() if zero}, {k for k, n in x["shows"].items() if not n})
                        self.assertNotEqual(x["cols"], r["ssrCols"])
                self.assertEqual(r["cleared"], r["ssrCols"], "the search cleared: the build's numbers again")


def fresh_build() -> bool:
    """A build of the search page, its index and the Documents page newer than their sources."""
    built = [SITE / "search" / "index.html", SITE / "search-index.json", SITE / "documents" / "index.html", SITE / "bulletin" / "index.html"]
    if not all(p.exists() for p in built):
        return False
    srcs = [ROOT / "src" / "pages" / "search.njk", ROOT / "src" / "assets" / "js" / "search.js", ROOT / "eleventy" / "filters" / "library.js",
            ROOT / "src" / "pages" / "documents.njk", ROOT / "src" / "_i18n" / "library.json"]
    return min(p.stat().st_mtime for p in built) >= max(p.stat().st_mtime for p in srcs)


@needs_build(fresh_build(), "no fresh build (npx @11ty/eleventy) to check")
class Built(unittest.TestCase):
    def html(self, *parts: str) -> str:
        return SITE.joinpath(*parts).read_text(encoding="utf-8")

    def test_the_search_pages(self):
        for lang, pre, start in (("en", (), "Search events, meetings"), ("es", ("es",), "Busca eventos, reuniones")):
            with self.subTest(lang=lang):
                page = self.html(*pre, "search", "index.html")
                self.assertRegex(page, r'<meta name="description" content="' + start)
                note = re.search(r"<noscript>(.*?)</noscript>", page, re.S)
                self.assertTrue(note, "search-12: a note without JavaScript")
                self.assertRegex(note.group(1), r"site:[a-z0-9.-]+\.[a-z]{2,}(/[\w-]+)?\b")
                self.assertIn(start.split(",")[0].split()[-1].lower(), self.html(*pre, "opensearch.xml").lower())
                # (a11y-7) the result badges' words: "Document in", "Originally in", "In" (the review of round 50's
                # second pass: French said "In French" among the "Originally in" ones)
                cfg = json.loads(re.search(r'<script type="application/json" id="ss-config">(.*?)</script>', page, re.S).group(1))
                want = {"en": ({"es": "Document in Spanish", "fr": "Document in French"}, {"es": "Originally in Spanish", "fr": "Originally in French"},
                               {"es": "In Spanish", "fr": "In French"}),
                        "es": ({"en": "Documento en inglés", "fr": "Documento en francés"}, {"en": "Original en inglés", "fr": "Original en francés"},
                               {"en": "En inglés", "fr": "En francés"})}[lang]
                for key, words in zip(("langTitle", "langOrig", "langIn"), want):
                    for code, w in words.items():
                        self.assertEqual(cfg[key][code], w, (key, code))

    def test_the_documents_cards(self):
        page = self.html("documents", "index.html")
        # (the hero's teaser above #lib-main: the cards' 300-pixel width, never "auto" — the review of round 50; the cards)
        hero, cards = page.split('id="lib-main"', 1)
        for part, sizes in ((hero, r'sizes="\(min-width: 40rem\) 300px, 160px"'), (cards, r'sizes="auto, [^"]+"')):
            imgs = re.findall(r'<img[^>]+src="(https://lh3\.googleusercontent\.com/[^"]+)"[^>]*>', part)
            tags = re.findall(r'<img[^>]+src="https://lh3\.googleusercontent\.com/[^"]+"[^>]*>', part)
            if part is cards:
                self.assertTrue(imgs, "the day's Documents page has Drive pictures")
            for src, tag in zip(imgs, tags):
                with self.subTest(src=src, hero=part is hero):
                    base = re.sub(r"=w\d+$", "", src)
                    self.assertIn(f'srcset="{base}=w240 240w, {base}=w400 400w, {base}=w600 600w"', tag)
                    self.assertRegex(tag, sizes)
                    self.assertIn('loading="lazy"', tag, "a lazy picture (sizes=auto needs one)")
        # "Present on the web": its note once, each such button described by it
        self.assertEqual(page.count('id="lib-present-note"'), 1)
        for a in re.findall(r'<a class="btn-secondary btn-sm lib-web-btn"[^>]*>', page):
            self.assertIn('aria-describedby="lib-present-note"', a)
        self.assertNotIn("lib-web-note", page)
        self.assertNotIn("btn-primary btn-sm lib-web-btn", page)

    def test_every_bulletin_section_is_on_the_bulletin(self):
        for lang, pre in (("en", ()), ("es", ("es",))):
            items = json.loads(self.html(*pre, "search-index.json"))["items"]
            page = self.html(*pre, "bulletin", "index.html")
            secs = [e for e in items if e["k"] == "announcement" and "--" in e["u"]]
            for e in secs:
                with self.subTest(lang=lang, u=e["u"]):
                    self.assertIn(f'id="{e["u"].split("#", 1)[1]}"', page)

    # ---- the second pass of round 50
    def test_every_document_without_javascript(self):
        for lang, pre in (("en", ()), ("es", ("es",))):
            page = self.html(*pre, "documents", "index.html")
            items = json.loads(self.html(*pre, "library-index.json"))["items"]
            with self.subTest(lang=lang):
                cards = re.findall(r'<article class="lib-card[^"]*" id="doc-([^"]+)">', page)
                self.assertEqual(len(cards), min(30, len(items)))
                ns = re.search(r"<noscript>(.*?)</noscript>", page.split('id="lib-more-wrap"', 1)[1], re.S).group(1)
                others = re.search(r'<section id="lib-others".*?</section>', ns, re.S)
                committee = re.search(r'<section id="lib-all".*?</section>', ns, re.S)
                links = lambda part: [html.unescape(u) for u in re.findall(r'<li><a class="link" href="([^"]+)"', part.group(0))] if part else []  # noqa: E731
                listed = set(links(others)) | set(links(committee))
                shown = {d["u"] for d in items if d["id"].replace(":", "-") in cards}
                old = {d["u"] for d in items if d.get("op")}
                missing = [d["t"] for d in items if d["u"] not in listed | shown and not d.get("op")]
                self.assertEqual(missing, [], "finders-9: every document but an old price sheet, linked without JavaScript")
                self.assertFalse(old & set(links(others)), "never an old price sheet")
                self.assertFalse(set(links(others)) & shown, "never one of the first cards again")
                # (the old price sheets — extra.old_prices, from the next sync — after the current documents)
                flags = [bool(d.get("op")) for d in items]
                self.assertEqual(flags, sorted(flags), "content-12: the old price sheets last")

    def test_every_language_badge_says_its_words(self):
        for lang, pre in (("en", ()), ("es", ("es",))):
            page = self.html(*pre, "documents", "index.html")
            items = {d["id"].replace(":", "-"): d for d in json.loads(self.html(*pre, "library-index.json"))["items"]}
            with self.subTest(page="/".join(pre + ("documents",))):
                self.assertFalse('class="badge-muted uppercase"' in page, "a11y-7")
                # every card of a document in another language: its code to the eye, its words to a screen reader
                for cid, card in re.findall(r'<article class="lib-card[^"]*" id="doc-([^"]+)">(.*?)</article>', page, re.S):
                    d = items[cid]
                    badge = re.findall(r'<span class="badge-muted" title="([^"]+)"><span class="uppercase" aria-hidden="true">(\w\w)</span><span class="sr-only">([^<]+)</span></span>', card)
                    if d["l"] == lang:
                        self.assertEqual(badge, [], cid)
                        continue
                    self.assertEqual(len(badge), 1, cid)
                    title, code, words = badge[0]
                    self.assertEqual((code, title), (d["l"], words), cid)
                    self.assertRegex(words, r"(?i)(English|Spanish|French|inglés|español|francés)")

    def test_the_preview_frame_is_out_of_the_tab_order(self):
        for pre in ((), ("es",)):
            page = self.html(*pre, "documents", "index.html")
            self.assertTrue(re.search(r'<iframe id="lib-preview-frame" tabindex="-1"', page), "a11y-1")

    def test_one_day_events_say_their_day(self):
        items = json.loads(self.html("search-index.json"))["items"]
        for e in items:
            if e["k"] == "event" and not e.get("z") and e["id"].startswith("ev:manual:") and not re.search(r" – ", e.get("s", "")):
                with self.subTest(event=e["t"]):
                    self.assertRegex(e["s"], r"^(Mon|Tue|Wed|Thu|Fri|Sat|Sun), [A-Z][a-z]{2} \d{1,2}\b")


if __name__ == "__main__":
    unittest.main()
