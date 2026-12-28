"""Round 40 · the committee sub-nav's Games tab (owner, November 30, 2026: "yes add Games tab"). The pill bar under the
hero — eleventy/filters/committee.js committeeNav, words committee.subnav.* (src/_i18n/committee.json), look
areas/committee.css .cm-subnav* (main.css imports it: every page has it), script app.js (centerSubnav, subnavEdges and
the focus rule: on every page, so the Games hub, which loads no committee.js, gets it too) — offline checks.
tests/browser/test_r40_subnav.py measures the bar in a real browser (320–1280px, 150 % text, High Contrast, print).

  * Shortcode  — {% committeeNav lang, key %} in both languages for each of its seven keys: the seven tabs in the
                 menu's order (Meetings, then the Committee entries of src/_data/nav.js: Events, Documents — the
                 Portfolio's tab until round 41 merged it with the Library —, Photos, Bulletin, Games, Tracker), each to its page in the page's language with its icon (Games: dices, the
                 menu's) and its words (Games / Juegos, the menu's nav.games); exactly one current tab (is-current with
                 aria-current="page"), the key's — none for a key that is not a tab.
  * Templates  — each of the seven pages calls it once with its own key, right after its hero; nothing else does (a
                 game's own page — Bingo and every games-<slug>.njk — has it with the games' bar under it since round 43:
                 {% gamesNav %}, tests/test_r43_games.py Bars); the hub's first section after the bar is no second "page start"; the bar's
                 script is app.js's (committee.js has none of it any more, and committee.css's notes say so).
  * Docs       — no how-to, README (content/'s too) or docs page gives a tab a count ("Photos N"): none since
                 November 2026.
  * BuiltHub   — /games/ and /es/games/ as built (tests/test_r40_games_hub.py's build, shared): the bar right after
                 the hero, Games its current tab in the page's language, the only page-overlap block, and no games' bar
                 (its cards are the games: that one is on the games' own pages).

    python -m unittest tests.test_r40_subnav -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import ROOT, run_js  # noqa: E402
from test_r40_games_hub import HUB, built  # noqa: E402  (the hub's build, made once for both modules)

# (round 41) "documents": the Library and the Portfolio in one page (src/pages/documents.njk), in the Portfolio's place
KEYS = ["meetings", "events", "documents", "photos", "bulletin", "games", "tracker"]
ICONS = {"meetings": "calendar-clock", "events": "calendar-days", "documents": "folder-open", "photos": "images",
         "bulletin": "megaphone", "games": "dices", "tracker": "receipt"}
PAGE_FILE = {k: f"{k}.njk" for k in KEYS}


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def words() -> dict:
    out: dict = {}
    for f in ("committee.json", "common.json"):
        out.update(json.loads(read("src", "_i18n", f)))
    return out


TABS = re.compile(r'<a href="([^"]+)" class="cm-subnav-link( is-current)?"( aria-current="page")?>'
                  r'<svg[^>]*><use href="#i-([a-z0-9-]+)"/></svg><span>([^<]*)</span></a>')


class Shortcode(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = None

    def result(self) -> dict:
        if Shortcode.r is None:
            Shortcode.r = run_js(self, r"""
              const C = await imp("eleventy/filters/committee.js");
              const sc = {};
              C.default(new Proxy({}, { get: (_t, name) => (name === "addShortcode" ? (n, fn) => { sc[n] = fn; } : () => {}) }));
              const bars = {};
              for (const L of ["en", "es"]) for (const k of [...input.keys, "games-bingo", ""]) bars[L + " " + k] = sc.committeeNav(L, k, {});
              const nav = (await imp("src/_data/nav.js")).default;
              const committee = nav.primary.find((i) => i.key === "nav.committee").children;
              out({ bars, menu: committee.map((c) => ({ url: c.url, icon: c.icon, key: c.key })),
                    top: nav.primary.filter((i) => i.url).map((i) => i.url) });""", data={"keys": KEYS})
        return Shortcode.r

    def test_seven_tabs_in_the_menus_order(self):
        r = self.result()
        # Meetings (a top link of the menu, the bar's first tab), then the menu's Committee entries in its order
        self.assertIn("/meetings/", r["top"])
        self.assertEqual(["/meetings/", *[c["url"] for c in r["menu"]]], [f"/{k}/" for k in KEYS])
        games = next(c for c in r["menu"] if c["url"] == "/games/")
        self.assertEqual(games["icon"], ICONS["games"], "the menu's icon")
        s = words()
        self.assertEqual(s["committee.subnav.games"], {"en": "Games", "es": "Juegos"})
        self.assertEqual(s["committee.subnav.games"], s["nav.games"], "the menu's words")
        # (round 41) Documents: the menu's icon and words too; the Portfolio's tab and its words are gone
        documents = next(c for c in r["menu"] if c["url"] == "/documents/")
        self.assertEqual(documents["icon"], ICONS["documents"])
        self.assertEqual(s["committee.subnav.documents"], {"en": "Documents", "es": "Documentos"})
        self.assertEqual(s["committee.subnav.documents"], s["nav.documents"], "the menu's words")
        self.assertNotIn("committee.subnav.portfolio", s)
        for L in ("en", "es"):
            pre = "/es" if L == "es" else ""
            for key in [*KEYS, "games-bingo", ""]:
                with self.subTest(lang=L, current=key):
                    bar = r["bars"][f"{L} {key}"]
                    self.assertTrue(bar.startswith('<nav class="cm-subnav-bar container-page page-overlap" aria-label="'
                                                   + s["committee.subnav.aria"][L] + '">'), bar[:120])
                    tabs = TABS.findall(bar)
                    self.assertEqual(len(tabs), 7, bar)
                    self.assertEqual(bar.count('class="cm-subnav-link'), 7)
                    self.assertEqual([t[0] for t in tabs], [f"{pre}/{k}/" for k in KEYS])
                    self.assertEqual([t[3] for t in tabs], [ICONS[k] for k in KEYS])
                    self.assertEqual([t[4] for t in tabs], [s[f"committee.subnav.{k}"][L] for k in KEYS])
                    current = [t[0] for t in tabs if t[1] or t[2]]
                    self.assertEqual(current, [t[0] for t in tabs if t[1] and t[2]], "is-current with aria-current, never apart")
                    self.assertEqual(current, [f"{pre}/{key}/"] if key in KEYS else [], "the page's own tab, none for another key")


class Templates(unittest.TestCase):
    def test_the_seven_pages_and_no_other(self):
        pages = ROOT / "src" / "pages"
        for key, name in PAGE_FILE.items():
            src = read("src", "pages", name)
            with self.subTest(page=name):
                self.assertEqual(len(re.findall(r"\{%-?\s*committeeNav\b", src)), 1)
                # right after the hero (ui.pageHero's {% endcall %})
                self.assertRegex(src, r"\{% endcall %\}\s*\{% committeeNav lang, \"" + key + r"\", db %\}")
        others = [f.relative_to(ROOT).as_posix() for f in (ROOT / "src").rglob("*.njk")
                  if f.parent != pages or f.name not in PAGE_FILE.values()]
        self.assertEqual([f for f in others if "committeeNav" in (ROOT / f).read_text(encoding="utf-8")], [])
        games = sorted(f.name for f in pages.glob("games-*.njk"))
        self.assertIn("games-bingo.njk", games)
        for f in games:
            self.assertNotIn("committeeNav", read("src", "pages", f), f"{f}: a game's own page has gamesNav's two rows")

    def test_the_hub_starts_under_the_bar(self):
        hub = read("src", "pages", "games.njk")
        # the bar is the page's one page-overlap block; the sections under it start as the committee pages' do
        self.assertNotIn("page-start", hub)
        self.assertRegex(hub, r'<section id="print" class="section container-page pt-10 sm:pt-12"')

    def test_the_bars_script_is_app_js(self):
        app, com = read("src", "assets", "js", "app.js"), read("src", "assets", "js", "committee.js")
        self.assertIn("function centerSubnavs()", app)
        self.assertIn("function centerSubnav(nav)", app)
        self.assertIn("function subnavEdges(nav)", app)
        enhance = app[app.index("function enhance()"):]
        self.assertIn("centerSubnavs();", enhance[:enhance.index("\n  }\n")])
        self.assertNotIn("centerSubnav", com)
        self.assertNotIn("subnavEdges", com)
        self.assertNotIn("is-overflow", com)
        # committee.css's notes on the bar name its script where it is (two still said committee.js after the move)
        css = read("src", "assets", "css", "areas", "committee.css")
        block = css[css.index("committee sub-navigation (pill bar under the hero)"):css.index("/meetings/ board")]
        self.assertNotIn("committee.js", block)
        self.assertIn("app.js subnavEdges sets .is-overflow, .at-start, .at-end", block)
        self.assertIn("app.js centerSubnav centres the current tab", block)
        # the bar's rules come with main.css (areas/committee.css is imported there), so the hub needs no other sheet
        self.assertIn('@import "./areas/committee.css";', read("src", "assets", "css", "main.css"))
        self.assertNotIn("committee.css", read("src", "assets", "css", "games.css"))


class Docs(unittest.TestCase):
    # The tabs have had no counts since the UX review of November 2026 (committeeNav's comment); the how-tos still
    # said "Portfolio N", "Photos N", "Bulletin N" and "the Events count of the committee sub-nav" in five places.
    # (Documents since round 41; the Portfolio's old name stays in the list: a guide that still said it would be
    # caught too)
    TAB = ("Meetings|Events|Documents|Portfolio|Photos|Bulletin|Games|Tracker|"
           "Reuniones|Eventos|Documentos|Portafolio|Fotos|Boletín|Juegos|Registro")

    def test_the_docs_give_the_tabs_no_counts(self):
        files = [ROOT / "README.md", *(ROOT / "how-to").glob("*.md"), *(ROOT / "docs").rglob("*.md"),
                 *(ROOT / "content").rglob("README.md")]
        self.assertGreater(len(files), 20)
        count = re.compile(r'"(?:' + self.TAB + r') (?:N|\d+)"|counts? of the committee sub-nav')
        found = []
        for f in files:
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                if count.search(line):
                    found.append(f"{f.relative_to(ROOT).as_posix()}:{n}: {line.strip()[:120]}")
        self.assertEqual(found, [])


class BuiltHub(unittest.TestCase):
    def setUp(self):
        self.b = built(self)
        self.s = words()

    def test_the_bar_on_the_hub(self):
        for L, url in HUB.items():
            soup = self.b["soup"][url]
            with self.subTest(lang=L):
                kids = [k for k in soup.select_one("main").find_all(recursive=False) if k.name not in ("script", "template", "dialog")]
                self.assertIn("gv-hero", kids[0].get("class", []), "the hero first")
                bar = kids[1]
                self.assertEqual((bar.name, bar.get("class")), ("nav", ["cm-subnav-bar", "container-page", "page-overlap"]))
                self.assertEqual(bar["aria-label"], self.s["committee.subnav.aria"][L])
                tabs = bar.select("a.cm-subnav-link")
                pre = "/es" if L == "es" else ""
                self.assertEqual([a["href"] for a in tabs], [f"{pre}/{k}/" for k in KEYS])
                self.assertEqual([a.get_text(" ", strip=True) for a in tabs], [self.s[f"committee.subnav.{k}"][L] for k in KEYS])
                cur = bar.select('a[aria-current="page"]')
                self.assertEqual([a["href"] for a in cur], [url])
                self.assertIn("is-current", cur[0]["class"])
                self.assertEqual(cur[0].get_text(" ", strip=True), self.s["nav.games"][L])
                self.assertIsNotNone(cur[0].select_one('use[href="#i-dices"]'))
                self.assertEqual(len(soup.select("main .page-overlap")), 1, "the bar is the one block tucked into the hero")
                self.assertEqual(soup.select("main .page-start"), [])
                self.assertEqual(kids[2].name, "section")
                self.assertNotIn("committee.js", " ".join(s.get("src", "") for s in soup.select("script[src]")))
                self.assertIsNone(soup.select_one(".cm-subnav-row"), "the hub keeps the committee bar alone")


if __name__ == "__main__":
    unittest.main()
