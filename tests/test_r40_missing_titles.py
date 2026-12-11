"""Round 40 · Missing Titles (Títulos escondidos) — the book-covers game of Committee › Games (/games/missing-titles/ and
/es/games/missing-titles/, src/pages/games-missing-titles.njk) — the offline checks: the game's logic run in Node.js,
what a build writes, the words. What a browser draws, fits and prints is tests/browser/test_r40_missing_titles.py; the
shared core under it (GVGames) has tests/test_r40_games_core.py.

  * Module      — src/assets/js/missing-titles-core.js (window.GVTitles) in a vm context after games-core.js, as the
                  build runs it (eleventy/game-cores.js gameCore, eleventy/filters/missing-titles.js titlesCore): its
                  names, its plain-script syntax (an older phone runs it: no ?. or ??, no arrow functions, no let /
                  const) and its purity (no page, storage, network or clock).
  * Books       — books() keeps only a book with an id, a store and a title (a bad art address becomes ""; its other
                  names, aka, are kept); families() makes ONE book of the same group (the same artwork: an edition,
                  the other store's copy), the same title (two groups whose titles read the same) and a book whose
                  title is another's other name (the same book with other art in the other store; a box named by a
                  book's subtitle); pool() takes one book a family, the sheet language's store first, covers only with
                  art, every family's first book a possible decoy title — checked against an independent Python copy
                  of the rules on FIXTURE (books of the tests' own: never the day's data). The build's akaOf: a
                  book's subtitle and its real translation, never a title_tr that is the title.
  * Settings    — normalize: the page language's defaults (an English page: Grapevine's books, a Spanish one: La
                  Viña's), every value clamped or replaced, a few hundred seeded junk objects never throw and always
                  give a complete, valid settings object.
  * Draw        — the same code and settings, the same sheet; another code or sheet, another one ("All the same": sheet
                  1's every time); never a family twice; min(count, covers) covers; Easy's list exactly the shown
                  titles, Medium's with ceil(n / 2) decoys (or as many as the pool has: decoys(), the same on every
                  sheet) that are never of a shown cover's family and never twice, Hard's the same as Easy's (for its
                  key); each answer the list number of its cover — a few hundred seeded settings. Medium with no
                  decoy left reads as Easy (never "some titles have no cover" over a list without one).
  * Pages       — every format × difficulty × count of sheets, the same or not, with or without the answer key: the
                  page count (worked out here on its own) and the pages' order; each page's sizes inside its paper,
                  nothing under 7 pt; a cover's alt text "Cover n" / "Portada n", never its title; the footer (our
                  site with its © and year, where the books are on it, the round-14 credit line); no covers → error "none", too few → "short".
                  Each page is its set's draw (the covers in order, the list, the title cards), and each answer key
                  answers it: the boxes' numbers, a Hard sheet's titles on their lines, the show cards' numbers and
                  titles, the memory cards' covers with their titles and the extra titles; its footer names what its
                  pages name ("Answers · Puzzle n" for sheets, "Answers · Set n" for cards). A 60-character title: the
                  memory cards' head counts its two lines and the cards get smaller.
  * Boxes       — the build leaves a box of several books out of the game (its store title names its volumes: "…
                  Emotional Sobriety I & II"): never an extra title next to Emotional Sobriety II.
  * Link        — encode / fromHash give the very settings back; a hash with none of the game's keys is no link; a
                  hostile one never throws, never reaches Object.prototype.
  * Built       — both pages built with books of the tests' own (db.shop replaced: FIXTURE as the stores' listings
                  would give it, pictures from src/assets/img) and once with none: the language, title, description,
                  breadcrumb Home › Games › Missing Titles, the menu marking Committee › Games, the scripts and the
                  ONE stylesheet; #mtl-data holds only what the game needs (no price, no link, no set or journal; a
                  missing art file → no art); the no-JS sample is the very sheet the core draws (Easy, 9 covers of the
                  page language's store, code GV65), with "Cover n" alt texts, the credit and where the books are;
                  the site search and the sitemap have the page. Without books: the page says the covers are not
                  here yet, and there is no builder, no sample and no data.
  * Strings     — every titles.* key the page and the builder use, in English AND Spanish; the script's placeholders;
                  the credit line in the site's round-14 wording; La Viña first in Spanish.
  * RealPool    — the day's books (data/site/shop.json and the art files): enough covers of each store for the presets;
                  every preset of every store, difficulty and format laid out on them (nothing under 7 pt, covers big
                  enough to see, every title inside its card or its room), one book a family on a sheet, never a
                  decoy of a shown cover's family (DATA_TESTS, scripts/ops/gate_tests.py — the day's data, not the
                  code).

Skipped without Node.js or the site's npm packages (tests/nodejs.py). The builds: Eleventy with the site's own config,
ONLY the game's page, the search indexes and the sitemap, db.shop replaced — a few seconds each.

    python -m unittest tests.test_r40_missing_titles -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import math
import random
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import ROOT, run_js  # noqa: E402

CORE = "src/assets/js/missing-titles-core.js"
APP = ROOT / "src" / "assets" / "js" / "missing-titles.js"
PAGE = ROOT / "src" / "pages" / "games-missing-titles.njk"
LANGS = ("en", "es")
URLS = {"en": "/games/missing-titles/", "es": "/es/games/missing-titles/"}
HUB = {"en": "/games/", "es": "/es/games/"}
INDEX = {"en": "/search-index.json", "es": "/es/search-index.json"}
SAMPLE_CODE = "GV65"
MIN_PT = 7
# the covers' credit line: the site's round-14 credit (common.json), its "Reprinted" agreeing with "Portadas" (feminine,
# plural) in Spanish
CREDIT_GV = {"en": "Book covers: Copyright © The AA Grapevine, Inc. Reprinted with permission. All rights reserved.",
             "es": "Portadas de los libros: Copyright © The AA Grapevine, Inc. Reimpresas con permiso. Todos los derechos reservados."}
LONG_TITLE = "Grapevine and La Viña Book Covers Game for District 12 Fall"
PAGE_KEYS = ["id", "pub", "lang", "short", "art", "group", "w", "h", "aka"]
CODE = re.compile(r"^[A-HJKMNP-Z2-9]{4,6}$")


def i18n() -> dict:
    out: dict = {}
    for f in sorted((ROOT / "src" / "_i18n").glob("*.json")):
        out.update(json.loads(f.read_text(encoding="utf-8")))
    return out


def sheet_words(strings: dict, lang: str) -> dict:
    """The words a sheet prints in `lang`: games.sheet.* then titles.sheet.*, without their prefixes (as the page hands
    them over and the builder merges them)."""
    out = {}
    for prefix in ("games.sheet.", "titles.sheet."):
        out.update({k[len(prefix):]: v[lang] for k, v in strings.items() if k.startswith(prefix)})
    return out


# ------------------------------------------------------------------------------------------------ the books
def book(i: int, pub: str, short: str, group: str, art: bool = True, aka: tuple = ()) -> dict:
    return {"id": f"book:{pub}:{'GV' if pub == 'gv' else 'SGV'}{i:02d}", "pub": pub, "lang": "en" if pub == "gv" else "es",
            "short": short, "art": f"/assets/img/fixture-{pub}-{i}.webp" if art else "", "group": group,
            "w": 360 if art else 0, "h": 360 if art else 0, "aka": list(aka)}


# Grapevine: 17 books with art in 16 groups (Language of the Heart and The Best of Bill in two editions each), one more
# group whose title reads like another's ("Step by Step" twice: counted once), two without art (decoy titles only);
# La Viña: 10 with art (4 of their groups shared with Grapevine: the same artwork), one without. One FAMILY of three
# groups: Emotional Sobriety (its subtitle "The Next Frontier", in Spanish "Sobriedad Emocional"), the box "The Next
# Frontier" (no art) and La Viña's "Sobriedad Emocional" (other art, its English title "Emotional Sobriety"); other
# names that match no book's title join nothing (The Home Group's subtitle, Despertares espirituales' English title)
FIXTURE = [
    book(1, "gv", "Gratitude", "gratitude"), book(2, "gv", "Our Twelve Steps", "our-twelve-steps"),
    book(3, "gv", "The Home Group", "home-group", aka=("Heartbeat of AA",)), book(4, "gv", "Fun in Sobriety", "fun"),
    book(5, "gv", "AA in the Military", "military"), book(6, "gv", "Beginners' Book", "beginners"),
    book(7, "gv", "Emotional Sobriety", "es1", aka=("The Next Frontier", "Sobriedad Emocional")),
    book(8, "gv", "Language of the Heart", "loth"),
    book(9, "gv", "The Language of the Heart", "loth"), book(10, "gv", "Into Action", "into-action"),
    book(11, "gv", "Making Amends", "amends"), book(12, "gv", "One Big Tent", "one-big-tent"),
    book(13, "gv", "The Best of Bill", "bill"), book(14, "gv", "The Best of Bill", "bill"),
    book(15, "gv", "Step by Step", "steps-x"),
    book(16, "gv", "The Next Frontier", "next-frontier", art=False, aka=("Emotional Sobriety I & II", "Más allá del horizonte")),
    book(17, "gv", "A Rabbit Walks into a Bar", "rabbit", art=False), book(18, "gv", "Prayer and Meditation", "prayer"),
    book(19, "gv", "Sober & Out", "sober-out"), book(20, "gv", "Young & Sober", "young"),
    book(21, "gv", "Step by Step", "steps-y"),
    book(31, "lv", "Bajo el Mismo Techo", "one-big-tent"), book(32, "lv", "El Lenguaje del Corazón", "loth"),
    book(33, "lv", "Oración y Meditación", "prayer"),
    book(34, "lv", "Despertares espirituales", "despertares", aka=("Spiritual Awakenings",)),
    book(35, "lv", "Lo Mejor de La Viña", "mejor-lv"), book(36, "lv", "Lo Mejor de La Viña II", "mejor-lv-ii"),
    book(37, "lv", "Mujeres en AA", "mujeres"), book(38, "lv", "Frente a Frente", "frente"),
    book(39, "lv", "Un Día a la Vez", "dia", art=False), book(40, "lv", "Lo Mejor de Bill", "bill"),
    book(41, "lv", "Sobriedad Emocional", "sobriedad", aka=("Emotional Sobriety",)),
]
# the family of three (above), by group
ES_FAMILY = {"es1", "next-frontier", "sobriedad"}
JUNK = [None, 5, "x", [], {}, {"id": "", "pub": "gv", "short": "No id"}, {"id": "book:x:1", "pub": "xx", "short": "Bad store"},
        {"id": "book:gv:Z1", "pub": "gv", "short": "  "}, {"id": "book:gv:GV01", "pub": "gv", "short": "Gratitude again"},
        {"id": "book:gv:Z2", "pub": "gv", "short": "Bad art", "art": "javascript:alert(1)", "group": "z2"},
        {"id": "book:gv:Z3", "pub": "gv", "short": "Up a folder", "art": "/assets/../x.webp", "group": "z3"},
        {"id": "book:gv:Z4", "pub": "gv", "short": "Elsewhere", "art": "//evil.example/x.webp", "group": "z4",
         "aka": ["  Other\nname ", "", None, 5, {"x": 1}, "x" * 300, "a", "b", "c", "d"]}]


def title_key(t: str) -> str:
    """missing-titles-core.js titleKey, written again: accents off, lower case, a leading article off, letters and
    digits only (ñ kept)."""
    import unicodedata
    s = "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower()
    s = re.sub(r"^\s*(the|el|la|los|las|lo)\s+", "", s)
    return re.sub(r"[^a-z0-9ñ]+", "", s)


def expected_families(books: list) -> dict:
    """THE FAMILIES (missing-titles-core.js header), on their own: { group: the smallest group of its family } — the
    same group, the same title, a book one of whose other names (aka) is another book's title."""
    groups = {b["group"] for b in books}
    links = {g: {g} for g in groups}

    def link(a: str, b: str) -> None:
        links[a].add(b)
        links[b].add(a)
    by_key: dict = {}
    for b in books:
        by_key.setdefault(title_key(b["short"]), []).append(b["group"])
    for gs in by_key.values():
        for g in gs[1:]:
            link(gs[0], g)
    for b in books:
        for a in b.get("aka", []):
            for g in by_key.get(title_key(a), []):
                link(g, b["group"])
    out = {}
    for g in groups:                      # each group's whole component (a walk), named by its smallest group
        seen, todo = {g}, [g]
        while todo:
            for n in links[todo.pop()]:
                if n not in seen:
                    seen.add(n)
                    todo.append(n)
        out[g] = min(seen)
    return out


def expected_pool(books: list, pubs: str, lang: str) -> dict:
    """THE POOL's rules (missing-titles-core.js header), on their own: the books of the stores, the sheet language's
    store first (then the list's order), one a family — covers only with art; each list by id."""
    fam = expected_families(books)
    stores = ["gv", "lv"] if pubs == "both" else [pubs]
    pref = "lv" if lang == "es" else "gv"
    mine = sorted([(0 if b["pub"] == pref else 1, i, b) for i, b in enumerate(books) if b["pub"] in stores], key=lambda x: x[:2])

    def pick(with_art: bool) -> list:
        seen, out = set(), []
        for _, _, b in mine:
            if with_art and not b["art"]:
                continue
            if fam[b["group"]] in seen:
                continue
            seen.add(fam[b["group"]])
            out.append(b["id"])
        return sorted(out)
    return {"covers": pick(True), "titles": pick(False)}


LOAD = r"""
import vm from "node:vm";
const win = {};
const vmctx = vm.createContext({ console, window: win });
vm.runInContext(fs.readFileSync("src/assets/js/games-core.js", "utf8"), vmctx, { filename: "games-core.js" });
vm.runInContext(fs.readFileSync("src/assets/js/missing-titles-core.js", "utf8"), vmctx, { filename: "missing-titles-core.js" });
const G = win.GVGames, T = win.GVTitles;
const B = (input && input.books) || [];
const WORDS = (input && input.words) || { en: {}, es: {} };
const plain = (v) => JSON.parse(JSON.stringify(v));
const polluted = () => Object.keys(Object.prototype).length + Object.keys(Array.prototype).length +
  vm.runInContext("Object.keys(Object.prototype).length + Object.keys(Array.prototype).length + (({}).polluted ? 1 : 0)", vmctx);
"""


def core(case: unittest.TestCase, js: str, data: dict | None = None, books: list | None = None):
    """Run `js` (it calls out(value)) with GVGames as G and GVTitles as T, B the books (FIXTURE by default), WORDS the
    sheet words of both languages; returns the value."""
    strings = i18n()
    return run_js(case, LOAD + js, data={"books": FIXTURE if books is None else books,
                                         "words": {L: sheet_words(strings, L) for L in LANGS}, **(data or {})},
                  needs_modules=False)


DEFAULTS = {"pubs": "gv", "lang": "en", "level": "easy", "format": "sheet", "count": 12, "per": 1, "sheets": 1, "same": False,
            "code": "", "key": True, "paper": "letter", "orient": "portrait", "title": "", "intro": "", "info": True,
            "infoAlways": False, "name": True, "ink": "color"}     # (infoAlways, round 44: the page's own — never in a link)
ALLOWED = {"pubs": ["gv", "lv", "both"], "lang": ["en", "es"], "level": ["easy", "medium", "hard"],
           "format": ["sheet", "memory", "show"], "paper": ["letter", "a4"], "orient": ["portrait", "landscape"],
           "ink": ["color", "bw"]}
JUNK_VALUES = [None, True, False, 0, -1, 1, 2, 7, 13, 61, 99, 101, 1e9, -1e9, float("nan"), "", " ", "1", "0", "true",
               "false", "12", "abc", "<b>x</b>", "gv", "lv", "both", "es", "en", "hard", "memory", "show", "a4",
               "landscape", "bw", [], ["a", "b"], {}, {"x": 1}, "x" * 300, "K7Q2", "k7-q2", "IO01"]


def random_settings(r: random.Random) -> dict:
    s = {}
    for k in (k for k in DEFAULTS if k != "infoAlways"):     # (what a link or a browser holds: never infoAlways)
        roll = r.random()
        if roll < 0.35:
            continue
        if roll < 0.75 and k in ALLOWED:
            s[k] = r.choice(ALLOWED[k])
        elif roll < 0.75 and k in ("count", "sheets", "per"):
            s[k] = r.randint(-3, 70)
        elif roll < 0.75 and k in ("same", "key", "info", "name"):
            s[k] = r.choice([True, False])
        elif roll < 0.75 and k == "code":
            s[k] = r.choice(["K7Q2", "GV65", "ABCD", "ZZ99XY", "bad code", ""])
        else:
            v = r.choice(JUNK_VALUES)
            if not (isinstance(v, float) and math.isnan(v)):
                s[k] = v
    if r.random() < 0.2:
        s["__proto__"] = {"polluted": 1}
    return s


def settings_problems(n: dict) -> list[str]:
    bad = []
    if sorted(n) != sorted(DEFAULTS):
        bad.append(f"keys {sorted(n)}")
    for k, allowed in ALLOWED.items():
        if n.get(k) not in allowed:
            bad.append(f"{k}={n.get(k)!r}")
    for k, lo, hi in (("count", 6, 60), ("per", 1, 2), ("sheets", 1, 100)):
        if not (isinstance(n.get(k), int) and lo <= n[k] <= hi):
            bad.append(f"{k}={n.get(k)!r}")
    for k in ("same", "key", "info", "name"):
        if not isinstance(n.get(k), bool):
            bad.append(f"{k}={n.get(k)!r}")
    if n.get("code") and not CODE.fullmatch(n["code"]):
        bad.append(f"code={n['code']!r}")
    if not isinstance(n.get("title"), str) or len(n["title"]) > 60 or re.search(r"[\x00-\x1f\x7f]", n["title"]):
        bad.append(f"title={n.get('title')!r}")
    if not isinstance(n.get("intro"), str) or len(n["intro"]) > 1000 or re.search(r"[\x00-\x09\x0b-\x1f\x7f]", n["intro"]):
        bad.append(f"intro={n.get('intro')!r}")
    return bad


# ================================================================================================ the module
class Module(unittest.TestCase):
    API = ["VERSION", "LEVELS", "FORMATS", "PUBS", "PRESETS", "MIN_COVERS", "COUNT_MAX", "SHEETS_MAX", "TITLE_MAX", "MIN_PT",
           "DEFAULTS", "KEYS", "books", "families", "pool", "available", "titleKey", "normalize", "encode", "fromHash",
           "draw", "decoyCount", "decoys", "maker", "plan", "page", "pages", "estIn", "wrap"]

    def test_the_module_and_its_plain_script(self):
        r = core(self, r"""out({ keys: Object.keys(T), defaults: T.DEFAULTS, levels: T.LEVELS, formats: T.FORMATS, pubs: T.PUBS,
                               presets: T.PRESETS, nums: [T.MIN_COVERS, T.COUNT_MAX, T.SHEETS_MAX, T.TITLE_MAX, T.MIN_PT],
                               version: T.VERSION });""")
        self.assertEqual(r["keys"], self.API)
        self.assertEqual(r["defaults"], DEFAULTS)
        self.assertEqual((r["levels"], r["formats"], r["pubs"]), (["easy", "medium", "hard"], ["sheet", "memory", "show"],
                                                                  ["gv", "lv", "both"]))
        self.assertEqual(r["presets"], [6, 9, 12, 16, 20, 24])
        self.assertEqual(r["nums"], [6, 60, 100, 60, MIN_PT])
        self.assertRegex(r["version"], r"^\d+\.\d+\.\d+$")
        src = (ROOT / CORE).read_text(encoding="utf-8")
        code = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
        code = "\n".join(line.split("//")[0] for line in code.splitlines())
        self.assertNotRegex(code, r"\?\.[A-Za-z_(\[]|\?\?|^\s*(import|export)\s")
        for bad in ("=>", "let ", "const ", "class ", "async ", "document", "window.", "localStorage", "sessionStorage",
                    "fetch(", "navigator", "XMLHttpRequest", "indexedDB", "location", "Date.now", "new Date", "innerHTML",
                    "eval(", "Math.random", "crypto"):
            self.assertNotIn(bad, code, bad)
        self.assertIn('typeof window !== "undefined" ? window : globalThis', code)

    def test_the_build_runs_this_very_file(self):
        filt = (ROOT / "eleventy" / "filters" / "missing-titles.js").read_text(encoding="utf-8")
        self.assertIn(f'const CORE = "{CORE}";', filt)
        self.assertIn('gameCore(CORE, "GVTitles")', filt)
        r = run_js(self, r"""
          const { titlesCore, titlesSample, SAMPLE_COVERS } = await imp("eleventy/filters/missing-titles.js");
          const T = titlesCore();
          out({ keys: Object.keys(T), same: titlesCore() === T, n: SAMPLE_COVERS, none: titlesSample([], "es", [], "x") });""")
        self.assertEqual(r["keys"], self.API)
        self.assertTrue(r["same"], "run once a build")
        self.assertEqual(r["n"], 9)
        self.assertEqual((r["none"]["ok"], r["none"]["error"], r["none"]["settings"]["pubs"]), (False, "none", "lv"))

    def test_the_builder_draws_with_text_never_markup(self):
        js = APP.read_text(encoding="utf-8")
        code = "\n".join(line.split("//")[0] for line in re.sub(r"/\*.*?\*/", "", js, flags=re.S).splitlines())
        for bad in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "Math.random", "fetch(",
                    "XMLHttpRequest", "=>", "localStorage"):
            self.assertNotIn(bad, code, bad)
        self.assertIn("window.GVTitlesBuilder = true", js)
        self.assertIn('Alpine.data("titlesBuilder"', js)


# ================================================================================================ the books
class Books(unittest.TestCase):
    def test_only_whole_books_and_safe_art(self):
        r = core(self, "out(plain(T.books(B)));", books=FIXTURE + JUNK)
        ids = [b["id"] for b in r]
        self.assertEqual(ids, [b["id"] for b in FIXTURE] + ["book:gv:Z2", "book:gv:Z3", "book:gv:Z4"])
        self.assertEqual(r[:len(FIXTURE)], [{**b} for b in FIXTURE])
        for b in r[len(FIXTURE):]:
            self.assertEqual((b["art"], b["w"], b["h"]), ("", 0, 0), f"{b['id']}: no art from {b['short']!r}")
        # other names: text only, whitespace tidied, at most 4, never longer than a title
        self.assertEqual(r[-1]["aka"], ["Other name", "x" * 120, "a", "b"])
        self.assertEqual(r[-2]["aka"], [])
        self.assertEqual(sorted(r[0]), sorted(PAGE_KEYS))
        self.assertEqual(core(self, "out(plain(T.books(null)));"), [])

    def test_one_book_a_group_and_a_title(self):
        r = core(self, r"""
          const res = {};
          for (const pubs of ["gv", "lv", "both"]) for (const lang of ["en", "es"]) {
            const P = T.pool(B, { pubs, lang });
            res[pubs + ":" + lang] = { covers: P.covers.map((b) => b.id), titles: P.titles.map((b) => b.id),
                                       groups: P.covers.map((b) => b.group), have: T.available(B, { pubs, lang }) };
          }
          out(res);""")
        for key, got in r.items():
            pubs, lang = key.split(":")
            want = expected_pool(FIXTURE, pubs, lang)
            with self.subTest(pubs=pubs, lang=lang):
                self.assertEqual(got["covers"], want["covers"])
                self.assertEqual(got["titles"], want["titles"])
                self.assertEqual(len(set(got["groups"])), len(got["groups"]), "one book a group")
                self.assertEqual(got["have"], len(want["covers"]))
        self.assertEqual((r["gv:en"]["have"], r["lv:es"]["have"], r["both:en"]["have"]), (16, 10, 21))
        # a group of both stores: the sheet language's store's book (One Big Tent / Bajo el Mismo Techo)
        self.assertIn("book:gv:GV12", r["both:en"]["covers"])
        self.assertIn("book:lv:SGV31", r["both:es"]["covers"])
        self.assertNotIn("book:lv:SGV31", r["both:en"]["covers"])
        # two editions: the first in the store's order; "Step by Step" in two groups: once
        self.assertIn("book:gv:GV08", r["gv:en"]["covers"])
        self.assertNotIn("book:gv:GV09", r["gv:en"]["covers"])
        self.assertEqual(sum(1 for i in r["gv:en"]["covers"] if i in ("book:gv:GV15", "book:gv:GV21")), 1)
        # a book without art: a decoy title only
        self.assertIn("book:gv:GV17", r["gv:en"]["titles"])
        self.assertNotIn("book:gv:GV17", r["gv:en"]["covers"])
        # one book of the family: Grapevine's on an English sheet, La Viña's on a Spanish one; the box ("The Next
        # Frontier", after Emotional Sobriety in the store's order) never
        for key, want in (("both:en", "book:gv:GV07"), ("both:es", "book:lv:SGV41"), ("gv:en", "book:gv:GV07"),
                          ("lv:es", "book:lv:SGV41")):
            fam = [i for i in r[key]["titles"] if i in ("book:gv:GV07", "book:gv:GV16", "book:lv:SGV41")]
            self.assertEqual(fam, [want], key)
            self.assertIn(want, r[key]["covers"])

    def test_families(self):
        r = core(self, "out(plain(T.families(T.books(B))));")
        self.assertEqual(r, expected_families(FIXTURE))
        self.assertEqual({g for g, f in r.items() if f == r["es1"]}, ES_FAMILY, "the same book, other art; the box")
        self.assertEqual(r["loth"], "loth")
        self.assertEqual(r["steps-x"], r["steps-y"], "the same title: one book")
        for alone in ("home-group", "despertares", "gratitude", "mejor-lv", "mejor-lv-ii"):
            self.assertEqual([g for g, f in r.items() if f == r[alone]], [alone], f"{alone}: an other name that is no title")
        # junk never joins anything, never throws, never reaches Object.prototype
        junk = core(self, r"""
          const bs = T.books(B.concat([{ id: "x1", pub: "gv", short: "constructor", group: "__proto__", aka: ["toString", "hasOwnProperty"] },
                                       { id: "x2", pub: "lv", short: "toString", group: "constructor", aka: ["__proto__"] }]));
          const f = T.families(bs);
          out({ proto: f["__proto__"], ctor: f["constructor"], polluted: polluted(), n: Object.keys(f).length });""")
        self.assertEqual((junk["proto"], junk["ctor"], junk["polluted"]), ("__proto__", "__proto__", 0))


# ================================================================================================ the settings
class Settings(unittest.TestCase):
    def test_the_page_languages_defaults(self):
        r = core(self, r"""out({ en: plain(T.normalize({}, { lang: "en" })), es: plain(T.normalize({}, { lang: "es" })),
                                none: plain(T.normalize(null)) });""")
        self.assertEqual(r["en"], DEFAULTS)
        self.assertEqual(r["es"], {**DEFAULTS, "lang": "es", "pubs": "lv"})
        self.assertEqual(r["none"], DEFAULTS)

    def test_anything_becomes_a_valid_settings_object(self):
        r = random.Random(4065)
        cases = [random_settings(r) for _ in range(400)]
        res = core(self, r"""
          const outs = input.cases.map((c, i) => plain(T.normalize(c, { lang: i % 2 ? "es" : "en" })));
          out({ outs, polluted: polluted(),
                exact: plain(T.normalize({ count: "16", sheets: 3.6, per: "2", same: "1", key: 0, code: " k7-q2 ",
                                           title: "A\u0007B\nC" + "x".repeat(80), name: "false", ink: "bw" })) });""",
                   data={"cases": cases})
        for c, n in zip(cases, res["outs"]):
            self.assertEqual(settings_problems(n), [], c)
        self.assertEqual(res["polluted"], 0)
        e = res["exact"]
        self.assertEqual((e["count"], e["sheets"], e["per"], e["same"], e["key"], e["code"], e["name"], e["ink"]),
                         (16, 4, 2, True, False, "K7Q2", False, "bw"))
        self.assertEqual(e["title"], ("A B C" + "x" * 80)[:60])


# ================================================================================================ the draw
DRAW_JS = r"""
const res = [];
for (const c of input.cases) {
  const s = T.normalize(c.s, { lang: c.s.lang });
  const P = T.pool(B, s);
  const one = T.draw(B, s, c.n), again = T.draw(B, s, c.n);
  res.push({ s: plain(s), n: c.n,
    covers: one.covers.map((b) => b.id), groups: one.covers.map((b) => b.group), keys: one.covers.map((b) => T.titleKey(b.short)),
    list: one.list.map((e) => ({ num: e.num, id: e.book.id, group: e.book.group, key: T.titleKey(e.book.short), decoy: e.decoy })),
    answer: one.answer, same: JSON.stringify(plain(one)) === JSON.stringify(plain(again)),
    first: T.draw(B, s, 1).covers.map((b) => b.id), have: P.covers.length, titles: P.titles.length, count: T.decoys(B, s),
    families: one.covers.map((b) => b.family), decoyFamilies: one.list.filter((e) => e.decoy).map((e) => e.book.family),
    other: T.draw(B, Object.assign({}, s, { code: s.code === "K7Q2" ? "GV65" : "K7Q2" }), c.n).covers.map((b) => b.id) });
}
out(res);
"""


class Draw(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = random.Random(1944)
        cases = []
        for i in range(240):
            s = {"pubs": r.choice(["gv", "lv", "both"]), "lang": r.choice(LANGS), "level": r.choice(["easy", "medium", "hard"]),
                 "count": r.choice([6, 7, 9, 12, 16, 20, 22, 24, 40]), "same": r.random() < 0.25,
                 "code": r.choice(["K7Q2", "GV65", "ABCD", "Z9Y8X7", "HJKM"])}
            cases.append({"s": s, "n": r.randint(1, 12)})
        cls.cases = cases

    def test_sheets_follow_the_rules(self):
        res = core(self, DRAW_JS, data={"cases": self.cases})
        fam = expected_families(FIXTURE)
        group_of = {b["id"]: b["group"] for b in FIXTURE}
        differs = 0
        for c in res:
            s = c["s"]
            with self.subTest(s=s, n=c["n"]):
                k = min(s["count"], c["have"])
                self.assertEqual(len(c["covers"]), k)
                self.assertEqual(len(set(c["groups"])), k, "never a group twice")
                self.assertEqual(len(set(c["keys"])), k, "never a title twice")
                self.assertEqual(len({fam[group_of[i]] for i in c["covers"]}), k, "never a family twice")
                self.assertTrue(c["same"], "the same code and settings, the same sheet")
                pool = expected_pool(FIXTURE, s["pubs"], s["lang"])
                self.assertTrue(set(c["covers"]) <= set(pool["covers"]))
                shown = [e for e in c["list"] if not e["decoy"]]
                decoys = [e for e in c["list"] if e["decoy"]]
                self.assertEqual(sorted(e["id"] for e in shown), sorted(c["covers"]), "every cover's title, once")
                self.assertEqual([e["num"] for e in c["list"]], list(range(1, len(c["list"]) + 1)))
                for i, cid in enumerate(c["covers"]):
                    self.assertEqual(c["list"][c["answer"][i] - 1]["id"], cid, "the answer is the cover's number in the list")
                shown = {fam[group_of[i]] for i in c["covers"]}
                if s["level"] == "medium":
                    eligible = [t for t in pool["titles"] if fam[group_of[t]] not in shown]
                    self.assertEqual(len(eligible), len(pool["titles"]) - k, "one title a shown family")
                    self.assertEqual(len(decoys), min(math.ceil(k / 2), len(eligible)), "about half as many again")
                    self.assertEqual(len(decoys), c["count"], "decoys(): the same count on every sheet")
                    self.assertEqual(len({e["id"] for e in decoys}), len(decoys), "never a decoy twice")
                    for e in decoys:
                        self.assertNotIn(fam[e["group"]], shown, "a decoy is never a shown cover's book, in any edition")
                        self.assertNotIn(e["key"], c["keys"], "nor its title")
                    self.assertEqual(len({e["key"] for e in c["list"]}), len(c["list"]), "no title twice in the list")
                    self.assertEqual(len({fam[e["group"]] for e in c["list"]}), len(c["list"]), "no book twice in the list")
                else:
                    self.assertEqual(decoys, [])
                    self.assertEqual(c["count"], 0)
                self.assertEqual(c["families"], [fam[group_of[i]] for i in c["covers"]], "each cover's family")
                if s["same"]:
                    self.assertEqual(c["covers"], c["first"], "all the same: sheet 1's")
                elif c["n"] > 1 and c["covers"] != c["first"]:
                    differs += 1
        self.assertGreater(differs, 100, "another sheet, other covers or another order")
        others = sum(1 for c in res if c["other"] != c["covers"])
        self.assertGreater(others, 200, "another code, another sheet")

    def test_known_sheets(self):
        r = core(self, r"""
          const s = T.normalize({ pubs: "gv", lang: "en", count: 9, code: "GV65" }, { lang: "en" });
          const P = T.pool(B, s);
          const rand = G.rng(G.subSeed("GV65", 1));
          // the core's own recipe, written out: sample the covers, then shuffle the list
          const covers = G.sample(P.covers, 9, rand);
          const list = G.shuffle(covers.map((b, i) => ({ id: b.id, cover: i })), rand);
          out({ got: plain(T.draw(B, s, 1)).covers.map((b) => b.id), want: covers.map((b) => b.id),
                list: plain(T.draw(B, s, 1)).list.map((e) => e.book.id), wantList: list.map((e) => e.id) });""")
        self.assertEqual(r["got"], r["want"])
        self.assertEqual(r["list"], r["wantList"])


# ================================================================================================ the pages
def expected_total(s: dict, k: int, decoys: int, key_per: int, have: int) -> int:
    """The pages a game prints, worked out from the formats' rules (missing-titles-core.js THE PAGES)."""
    if have < 6:
        return 0
    sets, distinct = s["sheets"], (1 if s["same"] else s["sheets"])
    if s["format"] == "sheet":
        return sets + (distinct if s["key"] else 0)
    if s["format"] == "memory":
        per = 12
        cards = math.ceil(k / per) + (0 if s["level"] == "hard" else math.ceil((k + decoys) / per))
        return sets * cards + (distinct * math.ceil((k + decoys) / key_per) if s["key"] else 0)
    per = s["per"]
    return sets * (math.ceil(k / per) + (0 if s["level"] == "hard" else 1)) + (distinct if s["key"] else 0)


COPY = "\u00a9\u00a02026 grapevine.neta65.org"
PAGES_JS = r"""
const COPY = "\u00a9\u00a02026 grapevine.neta65.org";
const res = [];
for (const c of input.cases) {
  const s = T.normalize(c, { lang: c.lang });
  s.code = s.code || "K7Q2";
  const w = WORDS[s.lang];
  const info = plain(T.plan(B, s, w, { copy: COPY, site: "grapevine.neta65.org" }));
  const pages = plain(T.pages(B, s, w, { copy: COPY, site: "grapevine.neta65.org" }));
  const draws = [];
  for (let n = 1; n <= s.sheets; n++) {
    const d = T.draw(B, s, n);
    draws.push({ covers: d.covers.map((b) => ({ short: b.short, lang: b.lang, art: b.art })), answer: d.answer,
                 list: d.list.map((e) => ({ num: e.num, short: e.book.short, decoy: e.decoy })) });
  }
  res.push({ s: plain(s), info, pages, draws, one: plain(T.page(B, s, w, info.total - 1, { copy: COPY, site: "grapevine.neta65.org" })) });
}
out(res);
"""


def page_pts(p: dict) -> list[float]:
    """Every size in points a page model prints its words at (its own ones; the shared parts are areas/games.css's)."""
    pts = []
    if p.get("list"):
        pts.append(p["list"]["pt"])
    for c in p.get("covers", []) + p.get("cards", []):
        if "pt" in c:
            pts.append(c["pt"])
    if p.get("grid", {}).get("pt"):
        pts.append(p["grid"]["pt"])
    return pts


class Pages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = []
        r = random.Random(65)
        for fmt in ("sheet", "memory", "show"):
            for level in ("easy", "medium", "hard"):
                for pubs, count in (("gv", 6), ("both", 22), ("lv", 9), ("gv", 60)):
                    cases.append({"format": fmt, "level": level, "pubs": pubs, "count": count, "lang": r.choice(LANGS),
                                  "sheets": r.choice([1, 2, 3]), "same": r.random() < 0.3, "key": r.random() < 0.7,
                                  "per": r.choice([1, 2]), "paper": r.choice(["letter", "a4"]),
                                  "orient": r.choice(["portrait", "landscape"]), "title": r.choice(["", "Spring Assembly 2027 — Tyler, Texas, Hospitality Room"])})
        base = {"sheets": 2, "same": False, "key": True, "per": 1, "paper": "letter", "orient": "portrait", "title": ""}
        cases += [
            # Medium memory cards of 12 Grapevine covers: 12 titles + 5 extra ones = 17 title cards, two pages
            {**base, "format": "memory", "level": "medium", "pubs": "gv", "count": 12, "lang": "en"},
            # a Hard sheet's key (each title on its cover's lines), on two different sheets
            {**base, "format": "sheet", "level": "hard", "pubs": "both", "count": 16, "lang": "es", "orient": "landscape"},
            # show cards' key, all the same (one key for three sets), two a page
            {**base, "format": "show", "level": "medium", "pubs": "gv", "count": 9, "lang": "en", "sheets": 3, "same": True, "per": 2},
            # memory cards under a title as long as the field allows: the head on two lines, the cards smaller
            {**base, "format": "memory", "level": "easy", "pubs": "both", "count": 12, "lang": "es", "sheets": 1, "paper": "a4",
             "title": LONG_TITLE},
        ]
        cls.cases = cases
        cls.res = None

    def results(self):
        if Pages.res is None:
            Pages.res = core(self, PAGES_JS, data={"cases": self.cases})
        return Pages.res

    def test_page_counts_and_order(self):
        for c in self.results():
            s, info, pages = c["s"], c["info"], c["pages"]
            with self.subTest(s={k: s[k] for k in ("format", "level", "pubs", "count", "sheets", "same", "key", "per", "orient")}):
                have = len(expected_pool(FIXTURE, s["pubs"], s["lang"])["covers"])
                k = min(s["count"], have)
                self.assertEqual((info["ok"], info["have"], info["k"]), (True, have, k))
                key_pages = [p for p in pages if p["kind"] == "key"]
                key_per = 10 ** 6
                if s["format"] == "memory" and key_pages:
                    # the memory cards' key: every cover and decoy once, each page full but the last (its capacity:
                    # the first page's, when there are two or more)
                    per_set = [p for p in key_pages if p["set"] == key_pages[0]["set"]]
                    self.assertEqual(sum(len(p["thumbs"]) for p in per_set), k + info["decoys"], "the key: every cover and decoy")
                    if len(per_set) > 1:
                        key_per = len(per_set[0]["thumbs"])
                        self.assertTrue(all(len(p["thumbs"]) == key_per for p in per_set[:-1]))
                self.assertEqual(info["total"], expected_total(s, k, info["decoys"], key_per, have))
                self.assertEqual(len(pages), info["total"])
                self.assertEqual([(p["kind"], p["sub"], p["set"], p["page"], p["of"]) for p in pages],
                                 [(p["kind"], p["sub"], p["set"], p["page"], p["of"]) for p in info["pages"]])
                # the keys come last, the sets in order
                kinds = [p["kind"] for p in pages]
                if "key" in kinds:
                    self.assertTrue(all(x == "key" for x in kinds[kinds.index("key"):]), "the answer key at the end")
                sets = [p["set"] for p in pages if p["kind"] != "key"]
                self.assertEqual(sets, sorted(sets))
                self.assertEqual(c["one"], pages[-1], "page(i) is pages()[i]")
                if s["format"] == "memory":
                    covers = [x for p in pages if p["kind"] == "memory" and p["sub"] == "covers" and p["set"] == 1 for x in p["cards"]]
                    titles = [x for p in pages if p["kind"] == "memory" and p["sub"] == "titles" and p["set"] == 1 for x in p["cards"]]
                    self.assertEqual(len(covers), k)
                    self.assertEqual(len(titles), 0 if s["level"] == "hard" else k + info["decoys"])
                if s["format"] == "show":
                    shown = [x["n"] for p in pages if p["kind"] == "show" and p["set"] == 1 for x in p["cards"]]
                    self.assertEqual(shown, list(range(1, k + 1)), "the show cards numbered in order")

    def test_every_page_fits_its_paper_and_words_are_7pt_or_more(self):
        for c in self.results():
            s = c["s"]
            for p in c["pages"]:
                where = f"{s['format']}/{s['level']}/{p['kind']}-{p['sub']} {s['paper']} {s['orient']}"
                with self.subTest(where=where):
                    paper = p["paper"]
                    W, H = paper["area"]["w"], paper["area"]["h"]
                    portrait = s["orient"] == "portrait"
                    self.assertEqual((paper["w"] < paper["h"]), portrait)
                    for pt in page_pts(p):
                        self.assertGreaterEqual(pt, MIN_PT, "nothing printed under 7 pt")
                    g = p.get("grid") or {}
                    if p["kind"] in ("sheet",) or (p["kind"] == "key" and p["sub"] == "sheet"):
                        self.assertGreater(g["cell"], 0.5, "covers big enough to see")
                        beside = p["layout"] == "side"
                        self.assertIn(p["layout"], ("under", "row") if portrait else ("under", "row", "side"), "a column beside the covers: landscape only")
                        self.assertLessEqual(g["cols"] * g["cell"] + (g["cols"] - 1) * g["gap"], W - (p["side"] + 0.25 if beside else 0) + 1e-6)
                        rows = math.ceil(len(p["covers"]) / g["cols"])
                        grid_h = rows * (g["cell"] + g["below"]) + (rows - 1) * g["gap"]
                        list_h = (p["list"]["h"] + (0.22 if beside else 0.38)) if p["list"] else 0
                        strip = p["strip"]
                        strip_h = strip["box"]["room"] if strip else 0
                        if p["layout"] == "row":
                            low = max(list_h, strip["box"]["h"] + 0.16 if strip else 0)
                            self.assertLess(grid_h + low, H - 1.2, "the covers, then the list and the strip side by side")
                            self.assertGreaterEqual(W - p["side"] - 0.25, 1.7 * p["list"]["colsN"] + 0.22 * (p["list"]["colsN"] - 1) - 1e-6)
                        elif beside:
                            self.assertLess(grid_h, H - 1.2, "the covers under the head and above the footer")
                            self.assertLess(list_h + strip_h, H - 1.2, "the list and the strip in their column")
                        else:
                            self.assertLess(grid_h + list_h + strip_h, H - 1.2, "the covers, the list and the strip")
                        self.assertEqual(rows, g["rows"])
                    elif p["kind"] == "memory":
                        self.assertLessEqual(g["cols"] * g["card"], W + 1e-6)
                        under = p["strip"]["box"]["room"] if p["strip"] and p["strip"]["at"] == "foot" else 0
                        side = p["strip"]["box"]["w"] + 0.14 if p["strip"] and p["strip"]["at"] == "side" else 0
                        self.assertLessEqual(g["cols"] * g["card"] + side, W + 1e-6, "the strip outside the cut lines")
                        self.assertLessEqual(g["used"] * g["card"] + g["head"] + under, H - 0.4, "the cards (and the strip) above the footer")
                        self.assertLessEqual(g["rows"] * g["card"] + g["head"], H - 0.4)
                        self.assertLessEqual(len(p["cards"]), g["cols"] * g["rows"])
                    elif p["kind"] == "show":
                        self.assertLessEqual(p["cover"], min(W, H))
                        n = len(p["cards"])
                        self.assertLessEqual(n, s["per"])
                        under = p["strip"]["box"]["room"] if p["strip"] and p["strip"]["at"] == "foot" else 0
                        if s["per"] == 2 and not p["two"]:
                            self.assertLessEqual(2 * (p["cover"] + p["headH"]) + 0.3 + under, H)
                        else:
                            self.assertLessEqual(p["cover"] + p["headH"] + under, H)
                        if p["layout"] == "side":
                            self.assertLessEqual(p["cover"] + 0.25 + p["side"], W + 1e-6, "the column at the cover's right")
                    if p.get("covers") or p.get("cards") or p.get("thumbs"):
                        for x in p.get("covers", []) + [y for y in p.get("cards", []) if y.get("type") != "title"] + \
                                [y for y in p.get("thumbs", []) if not y.get("decoy")]:
                            self.assertRegex(x["alt"], r"^(Cover|Portada) \d+$", "the alt text never gives the title away")
                            self.assertTrue(x["art"].startswith("/assets/img/fixture-"))
                    foot = p["foot"]
                    self.assertEqual(foot["copy"], COPY, "our site, with its © and year")
                    self.assertEqual(foot["books"], "Todos estos libros: grapevine.neta65.org/es/shop/" if s["lang"] == "es"
                                     else "All these books: grapevine.neta65.org/shop/")
                    self.assertIn(CREDIT_GV[s["lang"]], foot["credit"])
                    self.assertRegex(foot["meta"], r"(Code|Código) K7Q2")

    def test_the_sheets_words(self):
        strings = i18n()
        for c in self.results():
            s = c["s"]
            p = c["pages"][0]
            if p["kind"] != "sheet":
                continue
            with self.subTest(level=s["level"], lang=s["lang"]):
                self.assertEqual(p["head"]["title"], s["title"].strip() or strings["titles.sheet.title"][s["lang"]])
                self.assertEqual(p["head"]["sub"], strings[f"titles.sheet.sub_{s['pubs']}"][s["lang"]])
                self.assertEqual(p["head"]["intro"], strings[f"titles.sheet.intro_{s['level']}"][s["lang"]])
                self.assertEqual(p["foot"]["meta"], strings["games.sheet.puzzle_of"][s["lang"]].format(n=1, total=s["sheets"], code="K7Q2"))
                self.assertEqual(bool(p["list"]), s["level"] != "hard", "Hard: no list")
                self.assertEqual(bool(p["grid"]["lines"]), s["level"] == "hard", "Hard: lines to write on")
                if p["list"]:
                    self.assertEqual([e["num"] for col in p["list"]["cols"] for e in col],
                                     list(range(1, sum(len(col) for col in p["list"]["cols"]) + 1)))

    def test_every_page_shows_its_own_draw_and_every_key_answers_it(self):
        """Each page is its set's draw (T.draw: the covers in order, the list's titles), and each answer key gives that
        set's answers: the sheet's box numbers (Hard: each cover's title on its lines), the show cards' numbers and
        titles, the memory cards' covers with their titles and then the extra titles."""
        seen = set()
        for c in self.results():
            s, pages, draws = c["s"], c["pages"], c["draws"]
            for p in pages:
                d = draws[p["set"] - 1]
                arts = [x["art"] for x in d["covers"]]
                shorts = [x["short"] for x in d["covers"]]
                where = f"{s['format']}/{s['level']} {p['kind']}-{p['sub']} set {p['set']} page {p['page']}"
                with self.subTest(where=where):
                    if p["kind"] == "sheet" or (p["kind"] == "key" and p["sub"] == "sheet"):
                        self.assertEqual([x["art"] for x in p["covers"]], arts, "the set's covers, in order")
                        if p["list"]:
                            self.assertEqual([(e["num"], e["title"]) for col in p["list"]["cols"] for e in col],
                                             [(e["num"], e["short"]) for e in d["list"]], "the set's list")
                        if p["kind"] == "key" and s["level"] == "hard":
                            self.assertEqual([x.get("title") for x in p["covers"]], shorts, "each cover's title on its lines")
                            self.assertTrue(all("answer" not in x for x in p["covers"]))
                            seen.add("key-sheet-hard")
                        elif p["kind"] == "key":
                            self.assertEqual([x.get("answer") for x in p["covers"]], d["answer"], "each box: its title's number")
                            self.assertTrue(all("title" not in x for x in p["covers"]), "never a title on an Easy or Medium key")
                            seen.add("key-sheet")
                        else:
                            self.assertTrue(all("answer" not in x and "title" not in x for x in p["covers"]), "a sheet: no answer")
                    elif p["kind"] == "key" and p["sub"] == "show":
                        self.assertEqual([(e["num"], e["title"]) for col in p["list"]["cols"] for e in col],
                                         [(i + 1, t) for i, t in enumerate(shorts)], "card n: cover n's title")
                        seen.add("key-show")
                    elif p["kind"] == "show":
                        per = 2 if s["per"] == 2 else 1
                        start = (p["page"] - 1 - (0 if s["level"] == "hard" else 1)) * per
                        self.assertEqual([(x["n"], x["art"]) for x in p["cards"]],
                                         [(start + i + 1, a) for i, a in enumerate(arts[start:start + per])])
                    elif p["kind"] == "memory" and p["sub"] == "covers":
                        start = (p["page"] - 1) * 12
                        self.assertEqual([(x["n"], x["art"]) for x in p["cards"]],
                                         [(start + i + 1, a) for i, a in enumerate(arts[start:start + 12])])
                    elif p["kind"] == "memory" and p["sub"] == "titles":
                        before = sum(1 for q in pages if q["kind"] == "memory" and q["set"] == p["set"] and q["sub"] == "covers")
                        start = (p["page"] - 1 - before) * 12
                        self.assertEqual([x["title"] for x in p["cards"]], [e["short"] for e in d["list"]][start:start + 12])
                if p["kind"] == "key" and p["sub"] == "cards" and p["page"] == p["of"]:
                    # the whole key of the set (its pages together): the covers with their titles, then the extra titles
                    thumbs = [t for q in pages if q["kind"] == "key" and q["sub"] == "cards" and q["set"] == p["set"] for t in q["thumbs"]]
                    with self.subTest(where=where):
                        self.assertEqual([(t["n"], t["title"], t["art"]) for t in thumbs],
                                         [(i + 1, t, a) for i, (t, a) in enumerate(zip(shorts, arts))] +
                                         [(0, e["short"], "") for e in d["list"] if e["decoy"]])
                        seen.add("key-cards")
        self.assertEqual(seen, {"key-sheet", "key-sheet-hard", "key-show", "key-cards"}, "every kind of key checked")

    def test_each_answer_key_names_what_its_pages_name(self):
        """A sheet's key: "Answers · Puzzle n" ("every sheet" when all the same); a set of cards' key: "Answers · Set n"
        ("every set"), as its pages say "Set n of N" — in both languages."""
        strings = i18n()
        for c in self.results():
            s = c["s"]
            L = s["lang"]
            for p in c["pages"]:
                if p["kind"] != "key":
                    continue
                with self.subTest(format=s["format"], same=s["same"], lang=L):
                    sets = s["format"] != "sheet"
                    if s["same"]:
                        want = strings["titles.sheet." + ("answers_all_sets" if sets else "answers_all")][L].format(code="K7Q2")
                    else:
                        want = strings["titles.sheet.answers_set" if sets else "games.sheet.answers_for"][L].format(n=p["set"], code="K7Q2")
                    if p["of"] > 1:
                        want += " · " + strings["games.sheet.page_of"][L].format(n=p["page"], total=p["of"])
                    self.assertEqual(p["foot"]["meta"], want)
                    if sets:
                        self.assertNotIn("Puzzle", p["foot"]["meta"])
        self.assertEqual(strings["titles.sheet.answers_set"]["en"].split(" · ")[1], "Set {n}",
                         "the word of the cards' pages (titles.sheet.set_of)")
        self.assertTrue(strings["titles.sheet.set_of"]["en"].startswith("Set {n}"))

    def test_a_long_title_takes_its_lines_on_memory_cards(self):
        """A typed title that takes two lines in the memory cards' head (the field's 60 characters): the head counts both
        lines and the cards get smaller — the bottom row and its cut line never cut off at the foot."""
        r = core(self, r"""
          const res = {};
          for (const L of ["en", "es"]) for (const paper of ["letter", "a4"]) for (const orient of ["portrait", "landscape"]) {
            const at = { pubs: "both", lang: L, format: "memory", level: "medium", count: 12, code: "K7Q2", paper, orient };
            const long = T.normalize(Object.assign({ title: input.title }, at), { lang: L });
            const short = T.normalize(at, { lang: L });
            const pg = (s) => plain(T.page(B, s, WORDS[L], 0));
            const a = pg(long), b = pg(short);
            const lines = (t) => Math.max(...["memory_covers", "memory_titles"].map((k) => T.wrap(t + " · " + WORDS[L][k], 12, a.paper.area.w, true)));
            res[[L, paper, orient].join("/")] = { long: a.grid, short: b.grid, area: a.paper.area,
              lines: lines(input.title), one: lines(WORDS[L].title) };
          }
          out(res);""", data={"title": LONG_TITLE})
        two = 0
        for where, g in r.items():
            with self.subTest(where=where):
                line = 12 * 1.2 / 72
                self.assertEqual(g["one"], 1, "the sheet's own title: one line")
                self.assertAlmostEqual(g["long"]["head"] - g["short"]["head"], (g["lines"] - 1) * line, delta=0.002)
                if g["lines"] > 1:
                    two += 1
                    self.assertLessEqual(g["long"]["card"], g["short"]["card"])
                self.assertLessEqual(g["long"]["rows"] * g["long"]["card"] + g["long"]["head"], g["area"]["h"] - 0.4)
        self.assertGreaterEqual(two, 4, "the long title on two lines on portrait paper, in both languages")

    def test_medium_without_a_decoy_left_reads_as_easy(self):
        strings = i18n()
        r = core(self, r"""
          const only = B.filter((b) => b.pub === "lv" && b.art);
          const res = {};
          for (const L of ["en", "es"]) for (const format of ["sheet", "memory", "show"]) {
            const s = T.normalize({ pubs: "lv", lang: L, level: "medium", format, count: 60, code: "K7Q2" }, { lang: L });
            const many = T.normalize(Object.assign({}, s, { count: 6 }), { lang: L });
            res[L + ":" + format] = { info: plain(T.plan(only, s, WORDS[L])), intro: plain(T.pages(only, s, WORDS[L])).map((p) => p.head && p.head.intro),
                                      some: plain(T.pages(B, many, WORDS[L])).map((p) => p.head && p.head.intro),
                                      decoys: T.decoys(only, s), list: T.draw(only, s, 1).list.length };
          }
          out(res);""")
        for key, c in r.items():
            L, fmt = key.split(":")
            with self.subTest(lang=L, format=fmt):
                self.assertEqual((c["info"]["decoys"], c["decoys"], c["list"]), (0, 0, c["info"]["k"]), "every book shown: no decoy")
                easy = {"sheet": "intro_easy", "memory": "memory_intro", "show": "show_list_intro"}[fmt]
                medium = {"sheet": "intro_medium", "memory": "memory_medium", "show": "show_list_medium"}[fmt]
                said = {x for x in c["intro"] if x}
                self.assertIn(strings[f"titles.sheet.{easy}"][L], said, "the words of Easy")
                self.assertNotIn(strings[f"titles.sheet.{medium}"][L], said, "never 'some titles have no cover'")
                self.assertIn(strings[f"titles.sheet.{medium}"][L], {x for x in c["some"] if x}, "with decoys: Medium's words")

    def test_too_few_covers_or_none(self):
        r = core(self, r"""
          const s = T.normalize({ pubs: "lv", lang: "es", code: "K7Q2" }, { lang: "es" });
          const few = B.filter((b) => b.pub === "lv").slice(0, 5);
          out({ none: plain(T.plan([], s, WORDS.es)), few: plain(T.plan(few, s, WORDS.es)), pages: plain(T.pages([], s, WORDS.es)),
                page: T.page([], s, WORDS.es, 0), junk: plain(T.plan([null, 4, "x"], s, WORDS.es)) });""")
        self.assertEqual((r["none"]["ok"], r["none"]["error"], r["none"]["have"], r["none"]["total"]), (False, "none", 0, 0))
        self.assertEqual((r["few"]["ok"], r["few"]["error"], r["few"]["have"], r["few"]["need"]), (False, "short", 5, 6))
        self.assertEqual((r["pages"], r["page"], r["junk"]["error"]), ([], None, "none"))


# ================================================================================================ the link
class Link(unittest.TestCase):
    def test_a_link_gives_the_settings_back_and_junk_none(self):
        r = random.Random(30)
        cases = [random_settings(r) for _ in range(200)]
        hostile = ["", "#", "#main", "#x=1", "#%", "#count=%E0%A4%A", "#__proto__=1&polluted=1", "#constructor=x",
                   "#" + "&".join(f"k{i}=1" for i in range(400)), "#title=" + "a" * 40000, "#lang=es&lang=en",
                   "#pubs=both&count=-5&sheets=1e9&title=%3Cscript%3E", "#format=memory,show&level=,"]
        res = core(self, r"""
          const back = input.cases.map((c) => { const s = T.normalize(c, { lang: "en" }); s.code = s.code || "K7Q2";
            const h = T.encode(s); return { s: plain(s), again: plain(T.fromHash(h, { lang: "es" })), h }; });
          const bad = input.hostile.map((h) => { try { return plain(T.fromHash(h, { lang: "en" })); } catch (e) { return "threw " + e; } });
          out({ back, bad, polluted: polluted() });""", data={"cases": cases, "hostile": hostile})
        for b in res["back"]:
            self.assertEqual(b["again"], b["s"], b["h"])
            self.assertTrue(b["h"].startswith("#pubs="), b["h"])
        bad = dict(zip(hostile, res["bad"]))
        for h in ("", "#", "#main", "#x=1", "#%", "#__proto__=1&polluted=1", "#constructor=x"):
            self.assertIsNone(bad[h], h)
        for h, v in bad.items():
            self.assertNotIsInstance(v, str, f"{h[:40]}: {v}")
            if v is not None:
                self.assertEqual(settings_problems(v), [], h[:60])
        self.assertEqual(bad["#lang=es&lang=en"]["lang"], "en")
        self.assertEqual((bad["#pubs=both&count=-5&sheets=1e9&title=%3Cscript%3E"]["count"],
                          bad["#pubs=both&count=-5&sheets=1e9&title=%3Cscript%3E"]["title"]), (6, "<script>"))
        self.assertEqual(res["polluted"], 0)


# ================================================================================================ the build
# the books as the stores' listings give them (data/site/shop.json books), pictures that are always in the build
ART_FILES = ["/assets/img/app-icon-192.png", "/assets/img/app-icon-512.png", "/assets/img/logo-180x180.png",
             "/assets/img/favicon-96.png", "/assets/img/apple-touch-icon-180.png", "/assets/img/app-icon-maskable-192.png",
             "/assets/img/app-icon-maskable-512.png", "/assets/img/favicon-48.png", "/assets/img/favicon-32.png"]
MISSING_ART = "/assets/cache/shop/books/not-there-yet.art2.webp"
BOX = "book:gv:GV16"


# the store's title and its translation (data/site/shop.json title, title_tr) of the books with other names: the build
# finds those names in them (titlesBooks → akaOf: the subtitle, a real translation before its ":"); every other book's
# translation is its own title (no translation yet: no other name)
STORE_TITLES = {
    "book:gv:GV03": ("The Home Group: Heartbeat of AA", {"en": "The Home Group: Heartbeat of AA", "es": "The Home Group: Heartbeat of AA"}),
    "book:gv:GV07": ("Emotional Sobriety: The Next Frontier (Softcover)",
                     {"en": "Emotional Sobriety: The Next Frontier", "es": "Sobriedad Emocional: Más allá del horizonte"}),
    "book:gv:GV16": ("The Next Frontier: Emotional Sobriety I & II",
                     {"en": "The Next Frontier: Emotional Sobriety I & II", "es": "Más allá del horizonte: Sobriedad Emocional I y II"}),
    "book:lv:SGV34": ("Despertares espirituales", {"en": "Spiritual Awakenings", "es": "Despertares espirituales"}),
    "book:lv:SGV41": ("Sobriedad Emocional", {"en": "Emotional Sobriety", "es": "Sobriedad Emocional"}),
}


def shop_books() -> list[dict]:
    out = []
    for i, b in enumerate(FIXTURE):
        art = ART_FILES[i % len(ART_FILES)] if b["art"] else None
        if b["id"] == "book:gv:GV19":
            art = MISSING_ART
        title, tr = STORE_TITLES.get(b["id"], (b["short"], {"en": b["short"], "es": b["short"]}))
        out.append({"id": b["id"], "pub": b["pub"], "lang": b["lang"], "title": title,
                    "short": b["short"], "title_tr": tr, "url": "https://www.example.org/store/x",
                    "image": ART_FILES[0], "art": art, "price": 14.99, "currency": "USD", "sku": b["id"].split(":")[-1],
                    "kind": "book", "edition": "", "group": b["group"], "position": i, "botm": False})
    out.append({**out[0], "id": "book:gv:SET1", "short": "Heartbeat Book Set", "kind": "set", "group": "set1"})
    out.append({**out[0], "id": "book:lv:AG1", "pub": "lv", "lang": "es", "short": "Agenda de grupo", "kind": "other", "group": "ag"})
    return out


BUILD_JS = r"""
process.env.ONLY = "games-missing-titles,search-index,sitemap";
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r40-titles-"));
try {
  const elev = new Eleventy("src", dir, {
    quietMode: true, configPath: "eleventy.config.js",
    config(c) { c.addGlobalData("eleventyComputed", { db: (data) => ({ ...data.db, shop: input.shop }) }); },
  });
  const pages = await elev.toJSON();
  const site = (await imp("src/_data/site.js")).default();
  const games = (await imp("src/_data/games.js")).default();
  const want = new Set(input.urls);
  out({ pages: Object.fromEntries(pages.filter((p) => want.has(p.url)).map((p) => [p.url, p.content])),
        site: { url: site.url, title: site.title, title_es: site.title_es || "" }, host: games.site, copy: games.copyright });
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""
_BUILT: dict = {}


def built(case: unittest.TestCase, name: str = "books") -> dict:
    """The page built with FIXTURE's books ("books") or with none ("none") — once each for the module."""
    if name not in _BUILT:
        shop = {"books": shop_books()} if name == "books" else {"books": []}
        urls = [*URLS.values(), *INDEX.values(), "/sitemap.xml"]
        r = run_js(case, BUILD_JS, data={"shop": shop, "urls": urls}, timeout=600, env={"STRICT_BUILD": "", "ONLY": ""})
        missing = [u for u in urls if u not in r["pages"]]
        case.assertEqual(missing, [], "pages the build did not write")
        from bs4 import BeautifulSoup
        r["soup"] = {u: BeautifulSoup(r["pages"][u], "lxml") for u in URLS.values()}
        _BUILT[name] = r
    return _BUILT[name]


def graph(soup) -> list:
    return json.loads(soup.select("script[type='application/ld+json']")[-1].string)["@graph"]


class Built(unittest.TestCase):
    def setUp(self):
        self.b = built(self)
        self.s = i18n()

    def test_the_head_the_breadcrumb_the_menu_the_files(self):
        base = self.b["site"]["url"].rstrip("/")
        for L, url in URLS.items():
            soup = self.b["soup"][url]
            with self.subTest(lang=L):
                self.assertEqual(soup.html.get("lang"), L)
                # (round 43: its name in full, src/_i18n/headtitle.json — it says both magazines, so only "NETA 65" follows)
                self.assertEqual(soup.title.string, f"{self.s['headtitle.titles.title'][L]} · NETA 65")
                self.assertEqual(soup.select_one('meta[name="description"]')["content"], self.s["titles.meta_desc"][L])
                self.assertEqual(soup.select_one('link[rel="canonical"]')["href"], base + url)
                alt = {a["hreflang"]: a["href"] for a in soup.select('link[rel="alternate"][hreflang]')}
                self.assertEqual(alt, {"en": base + URLS["en"], "es": base + URLS["es"], "x-default": base + URLS["en"]})
                crumbs = next(n for n in graph(soup) if n["@type"] == "BreadcrumbList")
                self.assertEqual([(i["name"], i.get("item")) for i in crumbs["itemListElement"]],
                                 [(self.s["nav.home"][L], base + ("/es/" if L == "es" else "/")),
                                  (self.s["nav.games"][L], base + HUB[L]), (self.s["titles.title"][L], None)])
                # (the menu's; the page's own tab, in the games' bar, is tests/test_r43_games.py Bars)
                self.assertEqual({a["href"] for a in soup.select('a[aria-current="true"]:not(.cm-subnav-link)')}, {HUB[L]})
                sheets = [re.sub(r"\?.*$", "", h["href"]) for h in soup.select('link[rel="stylesheet"]')]
                self.assertEqual(sheets, ["/assets/css/main.css", "/assets/css/missing-titles.css"], "ONE page-area stylesheet")
                scripts = [re.sub(r"\?.*$", "", s["src"]) for s in soup.select("script[src]")]
                order = ["/assets/js/games-core.js", "/assets/js/games-ui.js", "/assets/js/missing-titles-core.js",
                         "/assets/js/missing-titles.js"]
                self.assertEqual([x for x in scripts if x in order], order)
                self.assertLess(scripts.index("/assets/js/missing-titles.js"), scripts.index("/assets/vendor/alpine.min.js"))
                for jid in ("gm-ui", "gm-sheet", "mtl-data"):
                    self.assertIsNotNone(soup.select_one(f"script#{jid}"), jid)
                self.assertIsNotNone(soup.select_one("main > #mtl-print.gm-print"), "the print container is a child of <main>")
                self.assertIsNotNone(soup.select_one('.mtl-app[x-data="titlesBuilder(\'%s\')"]' % L))
                self.assertIsNone(soup.select_one(".mtl-none"))
                main = re.sub(r"<(script|template)\b.*?</\1>", " ", str(soup.select_one("main")), flags=re.S)
                main = re.sub(r"<[^>]+>", " ", main)
                self.assertNotRegex(main, r"\{[a-z_]+\}", "no unfilled {placeholder} a reader sees")

    def test_the_data_holds_only_what_the_game_needs(self):
        want = []
        for b in FIXTURE:
            if b["id"] == BOX:
                continue                  # a box of two books (its store title: "… Emotional Sobriety I & II"): not in the game
            art = "" if (not b["art"] or b["id"] == "book:gv:GV19") else ART_FILES[FIXTURE.index(b) % len(ART_FILES)]
            want.append({"id": b["id"], "pub": b["pub"], "lang": b["lang"], "short": b["short"], "art": art, "group": b["group"],
                         "aka": b["aka"]})
        sizes = {"/assets/img/app-icon-192.png": 192, "/assets/img/app-icon-512.png": 512, "/assets/img/logo-180x180.png": 180,
                 "/assets/img/favicon-96.png": 96, "/assets/img/apple-touch-icon-180.png": 180,
                 "/assets/img/app-icon-maskable-192.png": 192, "/assets/img/app-icon-maskable-512.png": 512,
                 "/assets/img/favicon-48.png": 48, "/assets/img/favicon-32.png": 32}
        for L, url in URLS.items():
            d = json.loads(self.b["soup"][url].select_one("script#mtl-data").string)
            with self.subTest(lang=L):
                self.assertEqual(sorted(d), ["books", "sheet", "ui"])
                self.assertEqual([{k: v for k, v in b.items() if k not in ("w", "h")} for b in d["books"]], want,
                                 "books only (no set, no agenda, no box of several books), in the stores' order; a missing "
                                 "art file: no art; the other names from the store's title and its translation")
                for b in d["books"]:
                    self.assertEqual(list(b), PAGE_KEYS, "only what the game needs: no price, no link, no store title")
                    self.assertEqual((b["w"], b["h"]), (sizes[b["art"]], sizes[b["art"]]) if b["art"] else (0, 0))
                self.assertEqual(set(d["sheet"]), {"en", "es"})
                self.assertEqual(d["sheet"]["es"]["title"], "Títulos escondidos")
                self.assertEqual(d["ui"]["page_n"], self.s["titles.ui.page_n"][L])

    def test_the_sample_is_the_cores_sheet(self):
        d = {L: json.loads(self.b["soup"][url].select_one("script#mtl-data").string) for L, url in URLS.items()}
        want = core(self, r"""
          const res = {};
          for (const L of ["en", "es"]) {
            const s = T.normalize({ lang: L, pubs: L === "es" ? "lv" : "gv", level: "easy", format: "sheet", count: 9, sheets: 1,
                                    code: "GV65", key: false, name: true }, { lang: L });
            res[L] = plain(T.page(input.data[L].books, s, WORDS[L], 0, { copy: input.copy }));
            res[L].pubs = T.draw(input.data[L].books, s, 1).covers.map((b) => b.pub);
          }
          out(res);""", data={"data": d, "copy": self.b["copy"]})
        for L, url in URLS.items():
            soup = self.b["soup"][url]
            m = want[L]
            with self.subTest(lang=L):
                nojs = soup.select_one(".gm-builder > .gm-nojs[data-nojs-only]")
                self.assertIsNotNone(nojs)
                sheet = nojs.select_one(".gm-sample > .gm-sample-stage > article.gm-sheet.mtl-sheet")
                self.assertIsNotNone(sheet)
                self.assertEqual((sheet.get("lang"), sheet.get("data-kind"), sheet.get("data-ink")), (L, "sheet", "color"))
                style = sheet.get("style")
                for var, v in (("--cols", m["grid"]["cols"]), ("--cell", f"{m['grid']['cell']}in"), ("--box", f"{m['grid']['box']}in"),
                               ("--pw", f"{m['paper']['w']}in")):
                    self.assertIn(f"{var}:{v};", style + ";", var)
                imgs = sheet.select(".mtl-grid > li.mtl-cover img.mtl-art")
                self.assertEqual(len(imgs), 9)
                self.assertEqual([i["src"] for i in imgs], [c["art"] for c in m["covers"]])
                self.assertEqual([i["alt"] for i in imgs], [("Portada" if L == "es" else "Cover") + f" {n}" for n in range(1, 10)])
                self.assertEqual([(i["width"], i["height"]) for i in imgs], [(str(c["w"]), str(c["h"])) for c in m["covers"]])
                self.assertEqual(set(m["pubs"]), {"lv" if L == "es" else "gv"}, "the page language's store")
                shorts = {b["short"] for b in d[L]["books"]}
                for i in imgs:
                    self.assertNotIn(i["alt"], shorts)
                self.assertEqual(len(sheet.select(".mtl-box[aria-hidden=true]")), 9, "a blank number box on each cover")
                entries = [(e.select_one(".mtl-num").get_text(), e.select_one(".mtl-t").get_text(), e.select_one(".mtl-t")["lang"])
                           for e in sheet.select(".mtl-list .mtl-entry")]
                self.assertEqual(entries, [(f"{e['num']}.", e["title"], e["lang"]) for col in m["list"]["cols"] for e in col])
                self.assertEqual(sheet.select_one(".gm-sheet-title").get_text(), self.s["titles.sheet.title"][L])
                self.assertEqual(sheet.select_one(".gm-sheet-sub").get_text(), self.s[f"titles.sheet.sub_{'lv' if L == 'es' else 'gv'}"][L])
                self.assertEqual(sheet.select_one(".gm-sheet-intro").get_text(), self.s["titles.sheet.intro_easy"][L])
                self.assertEqual(sheet.select_one(".gm-sheet-field").get_text(), self.s["games.sheet.name"][L])
                self.assertEqual(sheet.select_one(".gm-sheet-meta").get_text(), m["foot"]["meta"])
                self.assertIn("GV65", m["foot"]["meta"])
                self.assertRegex(self.b["copy"], rf"^©\u00a0\d{{4}} {re.escape(self.b['host'])}$")
                self.assertEqual(sheet.select_one(".mtl-books").get_text(), self.s["titles.sheet.books"][L].replace("{site}", self.b["host"]))
                self.assertEqual(sheet.select_one(".gm-sheet-copy").get_text(), self.b["copy"])
                self.assertEqual(sheet.select_one(".gm-sheet-foot").get_text().count(self.b["host"]), 2, "our site with its ©, and the Shop's whole address")
                self.assertIn(CREDIT_GV[L], sheet.select_one(".mtl-credit").get_text())

    def test_found_by_the_site_search_and_in_the_sitemap(self):
        for L in LANGS:
            idx = json.loads(self.b["pages"][INDEX[L]])
            items = idx["items"] if isinstance(idx, dict) else idx
            e = next((x for x in items if x.get("id") == "page:games-missing-titles"), None)
            with self.subTest(lang=L):
                self.assertIsNotNone(e)
                self.assertEqual((e["t"], e["u"], e["ic"], e["k"]), (self.s["titles.title"][L], URLS[L], "book-image", "page"))
                for word in ("portadas", "covers"):
                    self.assertIn(word, e["x"])
        sm = self.b["pages"]["/sitemap.xml"]
        self.assertIn("/games/missing-titles/</loc>", sm)
        self.assertIn('hreflang="es" href="' + self.b["site"]["url"].rstrip("/") + "/es/games/missing-titles/", sm)


class OtherNames(unittest.TestCase):
    def test_a_books_subtitle_and_its_real_translation(self):
        cases = [
            # (book, short) → its other names
            ({"lang": "en", "title": "Emotional Sobriety: The Next Frontier (Softcover)",
              "title_tr": {"en": "Emotional Sobriety: The Next Frontier", "es": "Sobriedad Emocional: Más allá del horizonte"}},
             "Emotional Sobriety", ["The Next Frontier", "Sobriedad Emocional"]),
            # a translation that is the title itself (none yet) or the short title: no other name
            ({"lang": "en", "title": "Sober & Out", "title_tr": {"en": "Sober & Out", "es": "Sober & Out"}}, "Sober & Out", []),
            ({"lang": "es", "title": "Lo Mejor De Bill", "title_tr": {"en": "lo mejor de bill", "es": "Lo Mejor de Bill"}},
             "Lo Mejor de Bill", []),
            # no translation at all: the store's title gives the subtitle
            ({"lang": "en", "title": "Young & Sober: Stories from AA Grapevine"}, "Young & Sober", ["Stories from AA Grapevine"]),
            # the subtitle and the translation the same words: once
            ({"lang": "es", "title": "X: Uno", "title_tr": {"en": "One", "es": "X: Uno"}}, "X", ["Uno", "One"]),
            ({"lang": "es", "title": "A: B", "title_tr": {"en": "b", "es": "A: B"}}, "A", ["B"]),
            ({"lang": "en", "title": "", "title_tr": None}, "Untitled", []),
        ]
        r = run_js(self, r"""
          const { akaOf } = await imp("eleventy/filters/missing-titles.js");
          out(input.cases.map((c) => akaOf(c[0], c[1])));""", data={"cases": cases})
        for (b, short, want), got in zip(cases, r):
            self.assertEqual(got, want, (b, short))


class Boxes(unittest.TestCase):
    """A box of several books (its store title names its volumes: "The Next Frontier: Emotional Sobriety I & II", "The
    Best of the Grapevine: Volumes 1, 2, 3", "… I y II") is not in the game — not a cover, not an extra title: its books
    may be covers of their own (Emotional Sobriety II's cover would match the box's title too, a right answer the key
    marks wrong). One volume ("Vol. 2") and a book's own "II" are books."""

    CASES = [("The Next Frontier: Emotional Sobriety I & II", True), ("The Best of the Grapevine: Volumes 1, 2, 3", True),
             ("Sobriedad Emocional I y II", True), ("Lo mejor del Grapevine: volúmenes 1, 2 y 3", True),
             ("Stories I, II and III", True), ("Emotional Sobriety II (Softcover)", False), ("Lo Mejor De La Viña II", False),
             ("Spiritual Awakenings II: More Journeys of the Spirit", False), ("Grapevine Stories Vol. 2", False),
             ("Happy, Joyous & Free: The Lighter Side of Sobriety", False), ("In Our Own Words", False), ("", False)]

    def test_a_box_of_several_books_is_not_in_the_game(self):
        def item(i, pub, title, short, art=True, tr=None):
            return {"id": f"book:{pub}:X{i:02d}", "pub": pub, "lang": "en" if pub == "gv" else "es", "title": title, "short": short,
                    "title_tr": tr or {"en": title, "es": title}, "art": ART_FILES[i % len(ART_FILES)] if art else None,
                    "kind": "book", "group": f"g{i}"}
        shop = {"books": [
            item(1, "gv", "Emotional Sobriety: The Next Frontier (Softcover)", "Emotional Sobriety",
                 tr={"en": "Emotional Sobriety: The Next Frontier", "es": "Sobriedad Emocional: Más allá del horizonte"}),
            item(2, "gv", "Emotional Sobriety II (Softcover)", "Emotional Sobriety II"),
            item(3, "gv", "The Next Frontier: Emotional Sobriety I & II", "The Next Frontier", art=False),
            item(4, "gv", "The Best of the Grapevine: Volumes 1, 2, 3", "The Best of the Grapevine", art=False),
            item(5, "lv", "Sobriedad Emocional I y II", "Sobriedad Emocional I y II"),
            item(6, "gv", "Spiritual Awakenings II: More Journeys of the Spirit (Softcover)", "Spiritual Awakenings II"),
            item(7, "gv", "Happy, Joyous & Free: The Lighter Side of Sobriety", "Happy, Joyous & Free"),
            item(8, "gv", "Grapevine Stories Vol. 2", "Grapevine Stories Vol. 2"),
            *[item(10 + i, "gv", t, t) for i, t in enumerate(["Gratitude", "Making Amends", "Into Action", "Step by Step"])],
            item(20, "gv", "A Rabbit Walks Into A Bar (Softcover)", "A Rabbit Walks into a Bar", art=False)]}
        r = run_js(self, r"""
          const { titlesBooks, titlesCore, isBox } = await imp("eleventy/filters/missing-titles.js");
          const T = titlesCore(), books = titlesBooks(input.shop);
          const shown = [], A = "ABCDEFGHJKMNPQRSTUVWXYZ23456789";
          let both = 0;
          for (let i = 0; i < 300; i++) {
            const code = [1, 7, 13, 17].map((m) => A.charAt((i * m + m) % A.length)).join("");
            const s = T.normalize({ pubs: "gv", lang: "en", level: "medium", count: 6 + (i % 4), code }, { lang: "en" });
            const d = T.draw(books, s, 1 + (i % 5));
            const titles = d.list.map((e) => e.book.short);
            if (titles.indexOf("Emotional Sobriety II") >= 0 && d.covers.some((b) => b.short === "Emotional Sobriety II")) both++;
            shown.push(...titles);
          }
          out({ ids: books.map((b) => b.id), boxes: input.cases.map((c) => isBox(c[0])), shown: [...new Set(shown)].sort(), both });""",
                   data={"shop": shop, "cases": self.CASES})
        self.assertEqual(r["boxes"], [want for _, want in self.CASES])
        self.assertEqual(r["ids"], [b["id"] for b in shop["books"] if b["id"] not in ("book:gv:X03", "book:gv:X04", "book:lv:X05")])
        self.assertNotIn("The Next Frontier", r["shown"], "never a title of a box, Emotional Sobriety II shown or not")
        self.assertNotIn("The Best of the Grapevine", r["shown"])
        self.assertIn("A Rabbit Walks into a Bar", r["shown"], "a book without art: still an extra title")
        self.assertGreater(r["both"], 20, "Emotional Sobriety II was on many of these sheets")


class BuiltWithoutBooks(unittest.TestCase):
    def test_the_page_says_so_and_has_no_builder(self):
        b = built(self, "none")
        s = i18n()
        for L, url in URLS.items():
            soup = b["soup"][url]
            with self.subTest(lang=L):
                note = soup.select_one(".gm-builder .mtl-none")
                self.assertIsNotNone(note)
                self.assertIn(s["titles.none_title"][L], note.get_text(" "))
                self.assertEqual(note.select_one("a")["href"], ("/es" if L == "es" else "") + "/shop/#books")
                for gone in (".mtl-app", "script#mtl-data", "#mtl-print", ".gm-sample", ".gm-nojs"):
                    self.assertIsNone(soup.select_one(gone), gone)
                self.assertIsNotNone(soup.select_one("section#tips"), "the rest of the page is there")


# ================================================================================================ the words
class Strings(unittest.TestCase):
    def test_every_key_used_is_there_in_both_languages(self):
        s = i18n()
        page = PAGE.read_text(encoding="utf-8")
        used = set(re.findall(r'"((?:titles|games)\.[a-z0-9_.]+)"\s*\|\s*t\b', page))
        used |= {f"titles.fmt_{f}" for f in ("sheet", "memory", "show")} | {f"titles.fmt_{f}_help" for f in ("sheet", "memory", "show")}
        used |= {f"titles.level_{v}_help" for v in ("easy", "medium", "hard")} | {f"titles.pub_{p}" for p in ("gv", "lv", "both")}
        used |= {f"titles.tip{n}{x}" for n in range(1, 5) for x in ("", "_t")}
        self.assertGreater(len(used), 40)
        for k in sorted(used):
            with self.subTest(key=k):
                self.assertIn(k, s)
                self.assertTrue(s[k]["en"].strip() and s[k]["es"].strip())
        mine = {k: v for k, v in s.items() if k.startswith("titles.") or k == "search.kw.missing_titles"}
        for k, v in mine.items():
            self.assertEqual(set(v), {"en", "es"}, k)

    def test_the_scripts_words_and_their_placeholders(self):
        s = i18n()
        js = APP.read_text(encoding="utf-8")
        ui = {k[len("titles.ui."):]: v for k, v in s.items() if k.startswith("titles.ui.")}
        for k in re.findall(r'this\.ui\("([a-z_]+)"[,)]', js) + ["what_" + w for w in ("key", "covers", "titles", "sheet", "show", "list")]:
            with self.subTest(key=k):
                self.assertTrue(k in ui or f"games.ui.{k}" in s, k)
        self.assertEqual(set(re.findall(r"\{(\w+)\}", ui["covers_capped"]["en"])), {"have"})
        self.assertEqual(set(re.findall(r"\{(\w+)\}", ui["preview_label"]["es"])), {"n", "total", "what"})
        core_src = (ROOT / CORE).read_text(encoding="utf-8")
        sheet = {k[len("titles.sheet."):] for k in s if k.startswith("titles.sheet.")}
        for k in re.findall(r'word\(words, "([a-z_]+)"\)', core_src):
            self.assertTrue(k in sheet or f"games.sheet.{k}" in s, k)
        for k in ("sub_", "intro_", "memory_"):
            self.assertTrue(any(x.startswith(k) for x in sheet), k)

    def test_the_credit_and_the_aa_wording(self):
        s = i18n()
        for L in LANGS:
            self.assertEqual(s["titles.sheet.credit"][L], CREDIT_GV[L], "the site's round-14 wording")
            # the same words as the site's own credit (the footer's), but for the participle's agreement in Spanish
            self.assertIn(CREDIT_GV[L].split(": ", 1)[1].replace("Reimpresas", "Reimpreso"), s["footer.reprints"][L])
            self.assertIn("La Viña y Grapevine", s["titles.sheet.sub_both"]["es"])
        self.assertIn("Grapevine & La Viña", s["titles.sheet.sub_both"]["en"])
        for k, v in s.items():
            if k.startswith("titles."):
                for L in LANGS:
                    self.assertNotRegex(v[L].lower(), r"\b(buy now|donat|pay to play|raffle ticket)", k)


# ================================================================================================ the day's books
class RealPool(unittest.TestCase):
    """The day's books (data/site/shop.json, synced every day, and their art files): enough covers with art of each
    store for the presets — the sheet's 24 of Grapevine's, 12 of La Viña's (DATA_TESTS: the day's data, not the
    code)."""

    def test_enough_covers_for_the_presets(self):
        doc = json.loads((ROOT / "data" / "site" / "shop.json").read_text(encoding="utf-8"))
        r = run_js(self, r"""
          const { titlesBooks, titlesCore } = await imp("eleventy/filters/missing-titles.js");
          const T = titlesCore(), books = titlesBooks(input.shop);
          const n = {};
          for (const pubs of ["gv", "lv", "both"]) n[pubs] = T.available(books, { pubs, lang: pubs === "lv" ? "es" : "en" });
          out({ n, books: books.length, art: books.filter((b) => b.art).length });""", data={"shop": doc})
        self.assertGreaterEqual(r["n"]["gv"], 24, "Grapevine's covers with art: all the presets")
        self.assertGreaterEqual(r["n"]["lv"], 12, "La Viña's covers with art")
        self.assertGreaterEqual(r["n"]["both"], r["n"]["gv"])
        self.assertGreater(r["art"], 0.7 * r["books"], "most books have their art")

    def test_every_preset_on_the_days_books(self):
        """Every preset (6–24 and all), store, sheet language, difficulty and format on the day's books, three codes:
        one book a family on a sheet and never a decoy of a shown family; Medium's decoys the same count on every
        sheet; nothing under 7 pt; a sheet's covers 0.9 in or more at the presets (0.6 with all the covers on one
        page); a title card's, a Hard key's and a big list's words inside their room at their size."""
        doc = json.loads((ROOT / "data" / "site" / "shop.json").read_text(encoding="utf-8"))
        r = run_js(self, r"""
          const { titlesBooks, titlesCore } = await imp("eleventy/filters/missing-titles.js");
          const T = titlesCore(), books = titlesBooks(input.shop), W = input.words, COPY = "\u00a9\u00a02026 grapevine.neta65.org";
          const lineIn = (pt) => pt * 1.25 / 72;
          const bad = [], seen = new Set();
          const say = (what) => { if (!seen.has(what) && bad.length < 40) { seen.add(what); bad.push(what); } };
          let pages = 0;
          for (const pubs of ["gv", "lv", "both"]) for (const lang of ["en", "es"]) for (const level of ["easy", "medium", "hard"])
          for (const count of [6, 9, 12, 16, 20, 24, 60]) for (const format of ["sheet", "memory", "show"])
          for (const [paper, orient] of [["letter", "portrait"], ["a4", "landscape"]]) for (const code of ["GV65", "K7Q2", "HJKM"]) {
            const s = T.normalize({ pubs, lang, level, count, format, paper, orient, code, sheets: 2, key: true, per: count % 2 ? 1 : 2 }, { lang });
            const at = [pubs, lang, level, count, format, paper, orient, code].join("/");
            const info = T.plan(books, s, W[lang], { copy: COPY, site: "grapevine.neta65.org" });
            if (!info.ok) { say(at + ": " + info.error); continue; }
            const P = T.pool(books, s);
            for (let n = 1; n <= 2; n++) {
              const d = T.draw(books, s, n);
              const fams = d.covers.map((b) => b.family);
              if (new Set(fams).size !== fams.length) say(at + ": one family twice");
              for (const e of d.list) if (e.decoy && fams.indexOf(e.book.family) >= 0) say(at + ": a decoy of a shown family: " + e.book.short);
              if (d.list.length - d.covers.length !== info.decoys) say(at + ": decoys " + (d.list.length - d.covers.length) + " != " + info.decoys);
            }
            for (const p of T.pages(books, s, W[lang], { copy: COPY, site: "grapevine.neta65.org" })) {
              pages++;
              const where = at + " " + p.kind + "-" + p.sub;
              if (p.list && p.list.pt < 7) say(where + ": list under 7 pt");
              if (p.kind === "sheet") {
                if (p.grid.cell < (count <= 24 ? 0.9 : 0.6)) say(where + ": covers " + p.grid.cell + " in");
              }
              for (const c of p.covers || []) if (c.title && T.wrap(c.title, c.pt, p.grid.cell, true) * lineIn(c.pt) > p.grid.below - 0.04 + 1e-6) say(where + ": key title " + c.title);
              if (p.kind === "memory") for (const c of p.cards) if (c.type === "title") {
                const inner = p.grid.card - 2 * p.grid.pad;
                if (c.pt < 7 || T.wrap(c.title, c.pt, inner - 0.08, true) * lineIn(c.pt) > inner - 0.36 + 1e-6) say(where + ": title card " + c.title);
              }
              if (p.kind === "key" && p.sub === "cards") for (const t of p.thumbs) if (T.wrap(t.title, p.grid.pt, p.grid.thumb, false) > 3) say(where + ": caption " + t.title);
            }
          }
          out({ bad, pages });""", data={"shop": doc, "words": {L: sheet_words(i18n(), L) for L in LANGS}}, timeout=600)
        self.assertEqual(r["bad"], [])
        self.assertGreater(r["pages"], 1000)


if __name__ == "__main__":
    unittest.main()
