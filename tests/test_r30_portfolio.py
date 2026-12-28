"""Round 30 — the committee's pinned flyers, on the Portfolio (/portfolio/) until round 41 and on the Documents page
(/documents/: the Library and the Portfolio in one page) since: config/site.yml drive.pinned_flyers, a list of patterns
in the committee's order (eleventy/filters/committee.js docTeaser — the cmDocTeaser filter — and documentTabs; the page
src/pages/documents.njk, its list /library-index.json — eleventy/filters/library.js `pin` — and library.js):

  * "Flyers to share", the hero's right-hand card (docTeaser): the pinned flyers first, in the settings' order — each
    the newest flyer its pattern finds (title as uploaded, English or Spanish title, file name; capitals ignored) that
    an earlier pattern did not take —, then the newest others, max(2, min(4, patterns)) files in all: a pattern that
    finds nothing leaves its place to the newest other flyer; one file two patterns find shows once; a pattern the
    site cannot read is skipped (it counts for nothing) and nothing warns; one pattern written without "- " counts;
    no patterns → the 2 newest flyers; Flyers as the list's first category → "Latest upload", pins playing no part;
    /es/ finds the same files and shows their Spanish titles;
  * the Flyers list (documentTabs with the same patterns): the same pinned flyers first, `pinned: true`, the others
    newest first; the other categories never change order (and without patterns nothing is pinned);
  * the built /documents/ (ONLY documents.njk and library-index: the test's own Drive files and settings, no crawled
    PDF), English and Spanish: four patterns → four compact rows in the hero (hero-aside-rows, square pictures, the
    title only), in the settings' order, "All in Flyers" opening the list filtered to flyers (?cat=flyer); the same
    four flyers' cards say "Pinned" / "Fijado" (the others, and the report, not), and the page's list gives each its
    place (`pin`: 1–4 in the settings' order — library.js shows them first whenever the list shows flyers only:
    tests/test_r41_documents.py); no patterns → two tiles, the two newest, and no badge, no place;
  * the same page, the committee's files all of ONE panel (Panel 77, as the Drive is today — round 41 review): no Panel
    filter (no heading, no chip) and no panel line on a card, neither on the page's cards nor on those library.js
    draws (a redraw), lib-config's multiPanel false, the page's list naming the one panel;
  * RealSettings (the publish gate's CONTENT_TESTS): config/site.yml's four patterns find, in order, "2027 Guest
    Speaker Series - flyer", "Our online meetings - flyer", "Grapevine Meeting - flyer" and "Committee Meeting -
    flyer" among the committee's Drive names — each exactly its own file, never "August 2027 Committee Meeting -
    guest speaker".

    python -m unittest tests.test_r30_portfolio -v      (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import html
import json
import re
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))     # nodejs.py

from fakedom import PAGE_JS  # noqa: E402
from nodejs import run_js  # noqa: E402

PINS = ["guest speaker series *[-–—] *flyer", "our online meetings *[-–—] *flyer", "^grapevine meeting *[-–—] *flyer",
        "^committee meeting *[-–—] *flyer"]


def drive_item(n: int, title: str, date: str, es: str | None = None, category: str = "flyers", kind: str = "photo",
               mime: str = "image/png", name: str | None = None) -> dict:
    """A Drive file as data/site/drive.json lists it (the fields the Portfolio reads)."""
    view = f"https://drive.google.com/file/d/file{n:02d}/view"
    return {
        "id": f"drive:file{n:02d}", "source": "drive", "kind": kind, "category": category, "status": "ok",
        "title": title, "lang": "en", "date": date, "first_seen": date + "T08:00:00Z", "url": view, "is_new": False,
        "extra": {"name": name or title + (".png" if kind == "photo" else ".pdf"), "mime": mime, "panel": 77,
                  "panel_label": "Panel 77", "path": [category], "view_url": view,
                  "thumb_url": f"https://lh3.googleusercontent.com/d/file{n:02d}=w600"},
        "i18n": {"title": {"en": title, "es": es or title}},
    }


# The committee's flyers (the Drive's names, some of them; dated as uploaded — the four pinned ones are NOT the
# newest) and a report, so that Flyers is not the list's first category
FILES = [
    drive_item(1, "Annual report 2027", "2026-11-20", "Informe anual 2027", category="reports", kind="document", mime="application/pdf"),
    drive_item(2, "Taller de Escritura de La Viña - Grupo Libro Grande, Tyler", "2026-11-14"),
    drive_item(3, "August 2027 Committee Meeting - guest speaker", "2026-11-13", "Reunión del comité de agosto de 2027 - oradora invitada"),
    drive_item(4, "Committee Meeting - flyer", "2026-11-12", "Reunión del comité - volante"),
    drive_item(5, "Grapevine Meeting - flyer", "2026-11-12", "Reunión de Grapevine (en inglés) - volante"),
    drive_item(6, "Our online meetings - flyer", "2026-11-12", "Nuestras reuniones en línea - volante"),
    drive_item(7, "2027 Guest Speaker Series - flyer", "2026-11-10", "Ciclo de oradores invitados 2027 - volante"),
    drive_item(8, "Free shipping on all Grapevine products - banner", "2026-11-02", "Envío gratis en todos los productos de Grapevine - banner"),
]
TITLES = {it["id"]: it["title"] for it in FILES}

TEASER_JS = r"""
const C = await imp("eleventy/filters/committee.js");
const ids = (t) => t && { kind: t.kind, tab: t.tab.key, ids: t.docs.map((d) => d.id), titles: t.docs.map((d) => d.title), pinned: t.pinned };
const res = {};
for (const [name, pins, lang, files] of input.cases) {
  const dt = C.documentTabs(files || input.files, lang || "en", pins);
  res[name] = ids(C.docTeaser(dt, pins));
  // the same through the page's filter
  res[name + ":filter"] = ids(filters.cmDocTeaser(dt, pins));
}
// the Flyers list (documentTabs with the patterns); the other categories as they were
const tabs = (pins, lang) => Object.fromEntries(C.documentTabs(input.files, lang || "en", pins).tabs.filter((t) => t.count)
  .map((t) => [t.key, t.items.map((d) => [d.id, !!d.pinned])]));
res.tabs = tabs(input.pins);
res.tabsEs = tabs(input.pins, "es");
res.tabsNone = tabs(undefined);
res.filterTabs = Object.fromEntries(filters.cmDocTabs(input.files, "en", input.pins).tabs.filter((t) => t.count).map((t) => [t.key, t.items.map((d) => d.id)]));
out(res);
"""


class Teaser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        only_flyers = [f for f in FILES if f["category"] == "flyers"] + [
            drive_item(9, "Sign-up sheet", "2026-11-25", category="forms", kind="form", mime="application/vnd.google-apps.form")]
        cases = [
            ["four", PINS], ["none", None], ["empty", []], ["blank", ["", "  "]], ["object", [{"a": 1}]],
            ["reversed", list(reversed(PINS))],
            ["missing", [PINS[0], "no such flyer", PINS[2], PINS[3]]],
            ["two", [PINS[2], PINS[3]]], ["one", PINS[2]], ["string", "^grapevine meeting"],
            ["bad", ["(", PINS[2]]], ["allBad", ["(", "[", "*"]],
            ["twice", ["meeting *[-–—] *flyer", PINS[2], PINS[3]]],
            ["six", PINS + ["banner", "taller"]],
            ["es", PINS, "es"], ["firstTab", PINS, "en", only_flyers],
        ]
        cls.r = run_js(cls, TEASER_JS, data={"cases": cases, "files": FILES, "pins": PINS})

    def ids(self, name: str) -> list[str]:
        return self.r[name]["ids"]

    def test_the_settings_order_beats_the_newest(self):
        self.assertEqual(self.ids("four"), ["drive:file07", "drive:file06", "drive:file05", "drive:file04"])
        self.assertEqual([TITLES[i] for i in self.ids("four")], ["2027 Guest Speaker Series - flyer", "Our online meetings - flyer",
                                                                 "Grapevine Meeting - flyer", "Committee Meeting - flyer"])
        self.assertEqual((self.r["four"]["kind"], self.r["four"]["tab"], self.r["four"]["pinned"]), ("flyers", "flyers", 4))
        self.assertEqual(self.ids("reversed"), list(reversed(self.ids("four"))))
        for name in [k for k in self.r if k.endswith(":filter")]:
            self.assertEqual(self.r[name], self.r[name.split(":")[0]], name)

    def test_no_patterns_the_two_newest(self):
        for name in ("none", "empty", "blank", "object", "allBad"):
            with self.subTest(name):
                self.assertEqual(self.ids(name), ["drive:file02", "drive:file03"])
                self.assertEqual(self.r[name]["pinned"], 0)

    def test_a_pattern_that_finds_nothing_leaves_its_place_to_the_newest(self):
        self.assertEqual(self.ids("missing"), ["drive:file07", "drive:file05", "drive:file04", "drive:file02"])
        self.assertEqual(self.r["missing"]["pinned"], 3)

    def test_as_many_as_the_patterns_two_to_four(self):
        self.assertEqual(self.ids("two"), ["drive:file05", "drive:file04"])
        # one pattern: the pinned one and the newest other (one written without "- " counts too)
        self.assertEqual(self.ids("one"), ["drive:file05", "drive:file02"])
        self.assertEqual(self.ids("string"), ["drive:file05", "drive:file02"])
        self.assertEqual(self.r["string"]["pinned"], 1)
        # six patterns: four at most
        self.assertEqual(self.ids("six"), self.ids("four"))

    def test_a_pattern_the_site_cannot_read_is_skipped(self):
        self.assertEqual(self.ids("bad"), ["drive:file05", "drive:file02"])

    def test_one_file_two_patterns_find_shows_once(self):
        # "meeting - flyer" takes the newest it finds (Committee Meeting - flyer: the same day, A→Z first), "^grapevine
        # meeting" the Grapevine Meeting's, "^committee meeting" nothing left: its place goes to the newest other one
        got = self.ids("twice")
        self.assertEqual(len(got), len(set(got)))
        self.assertEqual(got, ["drive:file04", "drive:file05", "drive:file02"])

    def test_spanish_page_same_files_spanish_titles(self):
        self.assertEqual(self.ids("es"), self.ids("four"))
        self.assertEqual(self.r["es"]["titles"], ["Ciclo de oradores invitados 2027 - volante", "Nuestras reuniones en línea - volante",
                                                  "Reunión de Grapevine (en inglés) - volante", "Reunión del comité - volante"])

    def test_flyers_as_the_first_category_latest_upload(self):
        self.assertEqual((self.r["firstTab"]["kind"], self.r["firstTab"]["ids"], self.r["firstTab"]["pinned"]),
                         ("latest", ["drive:file09"], 0))

    def test_the_flyers_list_starts_with_them(self):
        flyers = self.r["tabs"]["flyers"]
        self.assertEqual(flyers[:5], [["drive:file07", True], ["drive:file06", True], ["drive:file05", True],
                                      ["drive:file04", True], ["drive:file02", False]])
        self.assertEqual([i for i, _ in flyers[4:]], ["drive:file02", "drive:file03", "drive:file08"], "the others newest first")
        self.assertEqual(self.r["tabsEs"]["flyers"], flyers)
        self.assertEqual(self.r["tabs"]["reports"], [["drive:file01", False]])
        self.assertEqual([i for i, _ in self.r["tabsNone"]["flyers"]], ["drive:file02", "drive:file03", "drive:file04", "drive:file05",
                                                                        "drive:file06", "drive:file07", "drive:file08"])
        self.assertFalse([p for _, p in self.r["tabsNone"]["flyers"] if p])
        self.assertEqual(self.r["filterTabs"]["flyers"], [i for i, _ in flyers])


# =========================================================================== the built page
PAGES_JS = r"""
process.env.ONLY = "documents.njk,library-index";
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const res = {};
for (const [name, pins] of input.cases) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r30-documents-"));
  try {
    const elev = new Eleventy("src", dir, {
      quietMode: true, configPath: "eleventy.config.js",
      config(c) {
        c.addGlobalData("eleventyComputed", {
          // (the committee's files alone: the day's crawled PDFs would push them past the page's first cards)
          db: (data) => ({ ...data.db, pdfs: { updated: null, items: [] }, drive: { updated: null, items: input.files } }),
          site: (data) => ({ ...data.site, drive: { ...data.site.drive, pinned_flyers: pins } }),
        });
      },
    });
    const pages = await elev.toJSON();
    res[name] = Object.fromEntries(pages.filter((p) => ["/documents/", "/es/documents/", "/library-index.json", "/es/library-index.json"]
      .includes(p.url)).map((p) => [p.url, p.content]));
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
}
out(res);
"""


def words(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<svg.*?</svg>", " ", fragment, flags=re.S)))).strip()


# library.js on the one-panel page: the page's cards marked, a sort redraws the list (every card drawn by the script:
# renderCard, not the page's docCard macro), then what the script's cards and filters say of the panel
ONE_PANEL_JS = PAGE_JS + r"""
const fetch = () => Promise.resolve({ ok: true, json: () => Promise.resolve(JSON.parse(JSON.stringify(input.idx))) });
const p = page({ html: input.html, url: "https://example.test/" + input.pre + "documents/",
                 globals: { SITE: { lang: input.lang, base: "/" }, fetch },
                 scripts: ["node_modules/minisearch/dist/umd/index.js", "src/assets/js/app.js", "src/assets/js/search.js", "src/assets/js/library.js"] });
await p.ready(); await p.tick(50);
for (const c of p.$$("#lib-results .lib-card")) c.setAttribute("data-r41-ssr", "");
const sort = p.$("#lib-sort"); sort.value = "az"; p.fire(sort, "change"); await p.tick(10);
const cards = p.$$("#lib-results .lib-card");
out({ ids: cards.map((c) => c.id), ssrLeft: cards.filter((c) => c.hasAttribute("data-r41-ssr")).length,
      layers: cards.filter((c) => c.innerHTML.includes("i-layers")).map((c) => c.id),
      panelWords: cards.filter((c) => c.textContent.includes("Panel 77")).map((c) => c.id),
      panelChips: p.$$('.lib-chip[data-f="panel"]').length, panelGroup: !!p.$("#lib-f-panel"),
      at: p.win.location.search, errors: p.errors.map(String) });
"""


class BuiltDocuments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = run_js(cls, PAGES_JS, data={"cases": [["pins", PINS], ["none", None]], "files": FILES}, timeout=900)

    def aside(self, page: str) -> str:
        i = page.index('id="docs-aside-title"')
        return page[page.rindex("<section", 0, i):page.index("</section>", i)]

    def test_four_rows_in_the_hero_in_the_settings_order(self):
        for url, titles in (("/documents/", ["2027 Guest Speaker Series - flyer", "Our online meetings - flyer", "Grapevine Meeting - flyer",
                                             "Committee Meeting - flyer"]),
                            ("/es/documents/", ["Ciclo de oradores invitados 2027 - volante", "Nuestras reuniones en línea - volante",
                                                "Reunión de Grapevine (en inglés) - volante", "Reunión del comité - volante"])):
            aside = self.aside(self.p["pins"][url])
            with self.subTest(url=url):
                self.assertIn('<ul class="hero-aside-rows" role="list">', aside)
                got = [html.unescape(t) for t in re.findall(r'<span class="hero-aside-item-title">(.*?)</span>', aside)]
                self.assertEqual(got, titles)
                self.assertEqual(aside.count('class="hero-aside-thumb is-square cm-ha-doc"'), 4)
                self.assertNotIn("hero-aside-item-text", aside, "the title only in a row")
                # "All in Flyers": the list below, filtered to flyers (the Portfolio's #docs-flyers until round 41)
                self.assertIn(f'href="{url}?cat=flyer"', aside)
                # its pictures open the page's one preview (library.js), as the cards' Preview does
                self.assertEqual(aside.count("data-lib-preview="), 4)

    def test_the_flyers_list_opens_with_them_pinned(self):
        for url, badge, index in (("/documents/", "Pinned", "/library-index.json"), ("/es/documents/", "Fijado", "/es/library-index.json")):
            page = self.p["pins"][url]
            cards = {re.search(r'id="doc-drive-(file\d\d)"', c).group(1): c
                     for c in re.findall(r'<article class="lib-card[^"]*" id="doc-.*?</article>', page, re.S)}
            items = json.loads(self.p["pins"][index])["items"]
            with self.subTest(url=url):
                self.assertEqual(sorted(cards), [f"file{n:02d}" for n in range(1, 9)], "every file has its card")
                # the four pinned flyers' cards say so (with the pin), the other flyers' and the report's do not
                self.assertEqual(sorted(k for k, c in cards.items() if badge in words(c)), ["file04", "file05", "file06", "file07"])
                for k in ("file04", "file05", "file06", "file07"):
                    self.assertIn("#i-pin", cards[k])
                self.assertNotIn("#i-pin", cards["file01"])
                # the page's list: each its place, in the settings' order (library.js puts them first with flyers only)
                self.assertEqual({it["id"]: it["pin"] for it in items if it.get("pin")},
                                 {"drive:file07": 1, "drive:file06": 2, "drive:file05": 3, "drive:file04": 4})
                flyers = [it["id"] for it in items if it["c"] == "flyer"]
                self.assertEqual(len(flyers), 7)
                self.assertEqual(sorted(flyers, key=lambda i: next(it.get("pin", 99) for it in items if it["id"] == i))[:5],
                                 ["drive:file07", "drive:file06", "drive:file05", "drive:file04", "drive:file02"])
                self.assertEqual([it["c"] for it in items if it["id"] == "drive:file01"], ["reports"])

    def test_without_patterns_two_tiles_and_no_badge(self):
        for url in ("/documents/", "/es/documents/"):
            page = self.p["none"][url]
            aside = self.aside(page)
            with self.subTest(url=url):
                self.assertIn('<ul class="hero-aside-tiles" role="list">', aside)
                self.assertEqual(len(re.findall(r'<span class="hero-aside-item-title">', aside)), 2)
                self.assertIn("Taller de Escritura de La Viña - Grupo Libro Grande, Tyler", html.unescape(aside))
                self.assertNotRegex(page, r'<span class="badge-lv">\s*<svg[^>]*>\s*<use href="#i-pin"')
                index = json.loads(self.p["none"][url.replace("documents/", "library-index.json")])
                self.assertEqual([it["id"] for it in index["items"] if it.get("pin")], [], "no place without patterns")

    def test_one_panel_no_panel_filter_and_no_panel_line(self):
        """(round 41 review) Every committee file of ONE panel (the Drive today: Panel 77): the Panel filter needs two
        panels or more (SPEC §1.3), and so does a card's panel line — on the page and in library.js's own cards."""
        for url, index in (("/documents/", "/library-index.json"), ("/es/documents/", "/es/library-index.json")):
            page = self.p["pins"][url]
            idx = json.loads(self.p["pins"][index])
            cards = re.findall(r'<article class="lib-card[^"]*" id="doc-.*?</article>', page, re.S)
            config = json.loads(re.search(r'<script type="application/json" id="lib-config"[^>]*>(.*?)</script>', page, re.S).group(1))
            with self.subTest(url=url):
                self.assertNotIn('id="lib-f-panel"', page, "no Panel filter heading")
                self.assertNotIn('data-f="panel"', page, "no Panel chip")
                self.assertEqual(len(cards), 8)
                self.assertEqual([c[:80] for c in cards if "#i-layers" in c or "Panel 77" in words(c)], [], "no panel line on a card")
                self.assertIs(config["multiPanel"], False)
                # the page's list still names the one panel (library.js looks a panel's name up there) and every file's
                self.assertEqual(idx["panels"], {"77": "Panel 77"})
                self.assertEqual({it.get("pn") for it in idx["items"]}, {77})
                if not (ROOT / "node_modules" / "minisearch").is_dir():
                    self.skipTest("minisearch is not installed (npm ci)")
                lang = "es" if url.startswith("/es/") else "en"
                r = run_js(self, ONE_PANEL_JS, data={"html": page, "idx": idx, "pre": "es/" if lang == "es" else "", "lang": lang},
                           needs_modules=False, timeout=300)
                self.assertEqual(r["errors"], [])
                self.assertEqual((len(r["ids"]), r["ssrLeft"], r["at"]), (8, 0, "?sort=az"), "every card drawn again by library.js")
                self.assertEqual((r["layers"], r["panelWords"]), ([], []), "no panel line on the script's cards")
                self.assertEqual((r["panelChips"], r["panelGroup"]), (0, False))

    def test_every_id_once(self):
        for name in ("pins", "none"):
            for url, page in self.p[name].items():
                if url.endswith(".json"):
                    continue
                ids = re.findall(r'\sid="([^"]+)"', page)
                with self.subTest(case=name, url=url):
                    self.assertEqual(sorted({i for i in ids if ids.count(i) > 1}), [])


# =========================================================================== config/site.yml as the committee keeps it
# The committee's flyers on the Drive (their file names; data/site/drive.json has the same, November 2026)
REAL_NAMES = [
    "2027 Guest Speaker Series - flyer.png", "Our online meetings - flyer.png", "Grapevine Meeting - flyer.png",
    "Committee Meeting - flyer.png", "Grapevine Weekly Open AA Meeting - every Wednesday, 11 AM Central (noon Eastern), on Zoom.png",
    *[f"{m} 2027 Committee Meeting - guest speaker.png" for m in (
        "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")],
    "Free shipping on all Grapevine products - banner.png", "Grapevine Writing Workshop - Primary Purpose Group, Arlington.png",
]

REAL_JS = r"""
const C = await imp("eleventy/filters/committee.js");
const items = input.names.map((name, i) => ({ id: "drive:f" + i, source: "drive", kind: "photo", category: "flyers", status: "ok",
  title: name.replace(/\.png$/, ""), date: "2026-11-12", extra: { name, mime: "image/png", path: ["flyers"] } }));
const report = { id: "drive:r", source: "drive", kind: "document", category: "reports", status: "ok", title: "Report", date: "2026-11-01",
  extra: { name: "Report.pdf", mime: "application/pdf", path: ["reports"] } };
const t = C.docTeaser(C.documentTabs([report, ...items], "en", input.pins), input.pins);
out({ teaser: t.docs.map((d) => d.item.extra.name), pinned: t.pinned,
      each: input.pins.map((p) => C.driveMatch(items, p, "flyers", 99).map((it) => it.extra.name)),
      august: input.pins.filter((p) => C.driveMatch(items.filter((it) => it.extra.name.startsWith("August")), p, "flyers"))});
"""


class RealSettings(unittest.TestCase):
    """config/site.yml drive.pinned_flyers as the committee keeps it (scripts/ops/gate_tests.py CONTENT_TESTS)."""

    def test_each_pattern_finds_its_flyer(self):
        pins = yaml.safe_load((ROOT / "config" / "site.yml").read_text(encoding="utf-8"))["drive"]["pinned_flyers"]
        self.assertEqual(len(pins), 4)
        r = run_js(self, REAL_JS, data={"names": REAL_NAMES, "pins": pins})
        want = ["2027 Guest Speaker Series - flyer.png", "Our online meetings - flyer.png", "Grapevine Meeting - flyer.png",
                "Committee Meeting - flyer.png"]
        self.assertEqual((r["teaser"], r["pinned"]), (want, 4))
        self.assertEqual(r["each"], [[w] for w in want], "each pattern: exactly its own file")
        self.assertEqual(r["august"], [], "never a month's guest-speaker flyer")


if __name__ == "__main__":
    unittest.main()
