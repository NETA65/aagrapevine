"""Round 40 · Committee › Games: the hub (/games/ and /es/games/, src/pages/games.njk), its list of games
(src/_data/games.js), the Bingo move (/gvr/bingo/ → /games/bingo/: src/pages/games-bingo.njk, the stub
src/pages/gvr-bingo-redirect.njk) and the words (src/_i18n/games.json) — the offline checks: what a real build
writes, and the list in Node.js. The shared core has tests/test_r40_games_core.py; what a browser shows (the hub, the
old address forwarding with its #hash, GVGamesUI) is tests/browser/test_r40_games_hub.py.

  * GamesData   — the seven games in the hub's order (Bingo, Word Search, Crossword, Missing Titles, the Prize Wheel, the
                  Raffle number picker, Three on the Vine — round 52) with their slugs, icons, kinds and groups; a game is shown ONLY when its page
                  file src/pages/games-<slug>.njk exists (Node's fs answered as it would with or without one); every
                  game's words (name, text, button) in both languages, its icon a Lucide icon the site search can draw;
                  the site's address for a sheet's small print as Bingo's cards write it.
  * Hub         — both pages as built: language, title, description, canonical and hreflang pair, the breadcrumb
                  search engines read (Home › Games), the menu marking Committee › Games (and nothing else), the one
                  stylesheet (games.css); a card for each shown game in its group — its name, what it is, the "Print" /
                  "On screen" chips (words and an icon), the one button to the game in the page's language — and no
                  link to a game whose page is not built; the hero's buttons to the groups that are there; the tips;
                  "Questions?" with the committee's e-mail; no unfilled {placeholder}.
  * OnlyBuilt   — the hub says only what is built: its hero line names playing on a screen only with an "At the event"
                  game, a tip that names a game (4: the raffle; 6: the Prize Wheel and the raffle) shows only with that
                  game's page, and every game's "More games" card (ui.gamesMore) names the OTHER built games (never
                  that game itself) — as the real build has them, and in a second build where every game's page answers as there (Node's fs,
                  as GamesData does): all seven cards, the six tips, the six other games' names.
  * BingoMoved  — /games/bingo/ and /es/games/bingo/: the menu marks Committee › Games, the breadcrumb is Home › Games
                  › Grapevine & La Viña Bingo, the next steps start with the Games hub (its card naming the other games,
                  OnlyBuilt); /gvr/'s Bingo section keeps its
                  button (now to /games/bingo/) and adds "More games" (/games/).
  * OldAddress  — /gvr/bingo/ and /es/gvr/bingo/ are forwarding stubs: canonical /games/bingo/, a meta refresh
                  to it, its link previews that page's (round 43; until then noindex), and the script — run here with a made-up address — sends a link's ?query and #hash
                  along (a bingo link's whole setup is in its hash); its "go" link too; never in the sitemap or the
                  site search.
  * Found       — the hub (page:games, from the menu) and Bingo (page:games-bingo) in both search indexes, with their
                  words in both languages and their icons; nothing points at /gvr/bingo/ any more; the sitemap lists
                  /games/ and /games/bingo/ with their hreflang pairs.
  * Strings     — every games.* key the hub, the stub and the teaser name, in English AND Spanish; the shared builder
                  words (games.ui.*) and sheet words (games.sheet.*) a game's page hands its script; the AA wording
                  (no money asks — nothing sold, no tickets bought —, first names only, La Viña first in Spanish).

The build: Eleventy with the site's own config and data, ONLY the hub, the bingo page, the corner and the old address's
stub (games*, gvr*), the search indexes and the sitemap, the bingo squares from the fixture pool
(tests/fixtures/bingo_csv/pool.csv: never the committee's file). A few seconds. Skipped without Node.js or the site's
npm packages (npm ci).

    python -m unittest tests.test_r40_games_hub -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import ROOT, run_js  # noqa: E402

LANGS = ("en", "es")
HUB = {"en": "/games/", "es": "/es/games/"}
BINGO = {"en": "/games/bingo/", "es": "/es/games/bingo/"}
OLD = {"en": "/gvr/bingo/", "es": "/es/gvr/bingo/"}
CORNER = {"en": "/gvr/", "es": "/es/gvr/"}
INDEX = {"en": "/search-index.json", "es": "/es/search-index.json"}
POOL = ROOT / "tests" / "fixtures" / "bingo_csv" / "pool.csv"
DAY = "2026-11-18"
SLUGS = ["bingo", "word-search", "crossword", "missing-titles", "prize-wheel", "raffle", "tic-tac-toe"]
ICONS = {"bingo": "grid-3x3", "word-search": "text-search", "crossword": "square-pen", "missing-titles": "book-image",
         "prize-wheel": "loader-pinwheel", "raffle": "ticket", "tic-tac-toe": "grape"}


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def i18n() -> dict:
    out: dict = {}
    for f in sorted((ROOT / "src" / "_i18n").glob("*.json")):
        out.update(json.loads(f.read_text(encoding="utf-8")))
    return out


BUILD_JS = r"""
process.env.ONLY = input.only;
process.env.PATH_PREFIX = "/";
if (input.every) {
  // every game's page answers as there (src/_data/games.js asks fs.existsSync — the default object, as GamesData stubs it)
  const real = fs.existsSync;
  fs.existsSync = (p) => /games-[a-z-]+\.njk$/.test(String(p instanceof URL ? p.pathname : p)) ? true : real(p);
}
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r40-hub-"));
try {
  const elev = new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js" });
  const pages = await elev.toJSON();
  const site = (await imp("src/_data/site.js")).default();
  const games = (await imp("src/_data/games.js")).default();
  const want = new Set(input.urls);
  out({ pages: Object.fromEntries(pages.filter((p) => want.has(p.url)).map((p) => [p.url, p.content])),
        site: { url: site.url, title: site.title, title_es: site.title_es || "", email: site.contact_email || "" }, games });
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""
# every game's page (its "More games" card: OnlyBuilt) — built anyway by ONLY=games
GAME_PAGES = {slug: {"en": f"/games/{slug}/", "es": f"/es/games/{slug}/"} for slug in SLUGS}
_GAME_URLS = [u for slug in SLUGS[1:] for u in GAME_PAGES[slug].values()]
URLS = [*HUB.values(), *BINGO.values(), *OLD.values(), *CORNER.values(), *INDEX.values(), "/sitemap.xml", *_GAME_URLS]
EVERY_URLS = [*HUB.values(), *BINGO.values(), *_GAME_URLS]
_BUILT: dict = {}
_EVERY: dict = {}
# a tip that names a game shows only when the game's page is built (games.njk: show)
TIP_NEEDS = {4: {"raffle"}, 6: {"prize-wheel", "raffle", "tic-tac-toe"}}


def built(case: unittest.TestCase) -> dict:
    """The build (once for the module): {pages: {url: content}, site, games, soup: {url: BeautifulSoup}}."""
    if not _BUILT:
        r = run_js(case, BUILD_JS, data={"urls": URLS, "only": "games,gvr,search-index,sitemap"}, timeout=600,
                   env={"MONTHLY_NOW": DAY, "BINGO_CSV": str(POOL), "BINGO_WEEKLY": "", "STRICT_BUILD": "", "ONLY": ""})
        from bs4 import BeautifulSoup
        # (a game page that is not built is simply not there: OnlyBuilt checks only the games.shown pages)
        missing = [u for u in URLS if u not in r["pages"] and u not in _GAME_URLS]
        case.assertEqual(missing, [], "pages the build did not write")
        r["soup"] = {u: BeautifulSoup(r["pages"][u], "lxml") for u in URLS if u.endswith("/") and u in r["pages"]}
        _BUILT.update(r)
    return _BUILT


def built_every(case: unittest.TestCase) -> dict:
    """The hub and the bingo pages built as if every game's page were there (once for the module)."""
    if not _EVERY:
        r = run_js(case, BUILD_JS, data={"urls": EVERY_URLS, "only": "games", "every": True}, timeout=600,
                   env={"MONTHLY_NOW": DAY, "BINGO_CSV": str(POOL), "BINGO_WEEKLY": "", "STRICT_BUILD": "", "ONLY": ""})
        from bs4 import BeautifulSoup
        missing = [u for u in EVERY_URLS if u not in r["pages"]]
        case.assertEqual(missing, [], "pages the build did not write")
        r["soup"] = {u: BeautifulSoup(r["pages"][u], "lxml") for u in EVERY_URLS}
        _EVERY.update(r)
    return _EVERY


def tips_for(slugs) -> list:
    return [n for n in range(1, 7) if TIP_NEEDS.get(n, set()) <= set(slugs)]


def graph(soup) -> list:
    return json.loads(soup.select("script[type='application/ld+json']")[-1].string)["@graph"]


# ---------------------------------------------------------------------------------------------- the list
class GamesData(unittest.TestCase):
    def test_the_six_games_and_what_shows(self):
        r = run_js(self, r"""
          const real = fs.existsSync;
          const mod = await imp("src/_data/games.js");
          const now = mod.default();
          // with every game's page there, and with none (Node's fs answers as it would)
          fs.existsSync = (p) => /games-[a-z-]+\.njk$/.test(String(p instanceof URL ? p.pathname : p)) ? true : real(p);
          const every = mod.default();
          fs.existsSync = (p) => /games-[a-z-]+\.njk$/.test(String(p instanceof URL ? p.pathname : p)) ? false : real(p);
          const none = mod.default();
          fs.existsSync = real;
          out({ now, every, none });""")
        now, every, none = r["now"], r["every"], r["none"]
        self.assertEqual([g["slug"] for g in now["all"]], SLUGS)
        self.assertEqual({g["slug"]: g["icon"] for g in now["all"]}, ICONS)
        groups = {g["slug"]: (g["group"], g["kinds"]) for g in now["all"]}
        self.assertEqual(groups, {"bingo": ("print", ["print"]), "word-search": ("print", ["print"]), "crossword": ("print", ["print"]),
                                  "missing-titles": ("print", ["print"]), "prize-wheel": ("event", ["screen", "print"]),
                                  "raffle": ("event", ["screen"]), "tic-tac-toe": ("event", ["screen", "print"])})
        for g in now["all"]:
            with self.subTest(game=g["slug"]):
                self.assertEqual(g["url"], f"/games/{g['slug']}/")
                self.assertEqual(g["page"], f"src/pages/games-{g['slug']}.njk")
                self.assertEqual(g["shown"], (ROOT / g["page"]).is_file(), "shown exactly when its page file is there")
                self.assertEqual(g["order"], SLUGS.index(g["slug"]) + 1)
        self.assertIn("bingo", [g["slug"] for g in now["shown"]], "Bingo's page moved to games-bingo.njk")
        self.assertEqual([g["slug"] for g in every["shown"]], SLUGS)
        self.assertEqual([g["slug"] for g in every["print"]], SLUGS[:4])
        self.assertEqual([g["slug"] for g in every["event"]], SLUGS[4:])
        self.assertEqual((none["shown"], none["print"], none["event"]), ([], [], []))
        for d in (now, every, none):
            self.assertEqual(d["slugs"], [g["slug"] for g in d["shown"]], "games.slugs: the shown games' slugs")
        # the site's address as the bingo cards print it (no https://, no www., no / at the end)
        self.assertTrue(now["site"])
        self.assertNotRegex(now["site"], r"^(?:https?://|www\.)|/$")

    def test_every_games_words_and_icon(self):
        s = i18n()
        ss = re.search(r'<template id="ss-icons">\s*\{%-? for name in \[(.*?)\] %\}', read("src", "pages", "search.njk"), re.S).group(1)
        search_icons = set(re.findall(r'"([a-z0-9-]+)"', ss))
        keys = {"bingo": "bingo", "word-search": "word_search", "crossword": "crossword", "missing-titles": "missing_titles",
                "prize-wheel": "prize_wheel", "raffle": "raffle", "tic-tac-toe": "tic_tac_toe"}
        src = read("src", "_data", "games.js")
        for slug, key in keys.items():
            with self.subTest(game=slug):
                self.assertIn(f'slug: "{slug}", key: "{key}", icon: "{ICONS[slug]}"', src)
                for part in ("name", "text", "cta"):
                    k = f"games.list.{key}.{part}"
                    self.assertIn(k, s)
                    for L in LANGS:
                        self.assertTrue(s[k][L].strip(), f"{k}: no {L} words")
                self.assertTrue((ROOT / "node_modules" / "lucide-static" / "icons" / f"{ICONS[slug]}.svg").is_file()
                                or not (ROOT / "node_modules").is_dir())
                self.assertIn(ICONS[slug], search_icons, "the site search can draw its icon")
        self.assertIn("dices", search_icons, "the hub's")
        self.assertEqual(s["games.list.prize_wheel.name"], {"en": "Prize Wheel", "es": "Rueda de premios"})
        self.assertEqual(s["games.list.raffle.name"], {"en": "Raffle number picker", "es": "Sorteo de números"})
        self.assertEqual(s["games.list.tic_tac_toe.name"], {"en": "Three on the Vine", "es": "Tres en racimo"})


# ---------------------------------------------------------------------------------------------- the hub
class Hub(unittest.TestCase):
    def setUp(self):
        self.b = built(self)
        self.s = i18n()

    def test_the_head_the_breadcrumb_and_the_menu(self):
        site = self.b["site"]
        base = site["url"].rstrip("/")
        for L, url in HUB.items():
            soup = self.b["soup"][url]
            with self.subTest(lang=L):
                self.assertEqual(soup.html.get("lang"), L)
                # (round 43: its name in full, src/_i18n/headtitle.json — it says both magazines, so only "NETA 65" follows)
                self.assertEqual(soup.title.string, f"{self.s['headtitle.nav.games'][L]} · NETA 65")
                self.assertEqual(soup.select_one('meta[name="description"]')["content"], self.s["games.meta_desc"][L])
                self.assertEqual(soup.select_one('link[rel="canonical"]')["href"], base + url)
                alt = {a["hreflang"]: a["href"] for a in soup.select('link[rel="alternate"][hreflang]')}
                self.assertEqual(alt, {"en": base + HUB["en"], "es": base + HUB["es"], "x-default": base + HUB["en"]})
                g = graph(soup)
                crumbs = next(n for n in g if n["@type"] == "BreadcrumbList")
                self.assertEqual([(i["position"], i["name"], i.get("item")) for i in crumbs["itemListElement"]],
                                 [(1, self.s["nav.home"][L], base + ("/es/" if L == "es" else "/")), (2, self.s["nav.games"][L], None)])
                self.assertEqual(next(n for n in g if n["@id"].endswith("#webpage"))["@type"], "CollectionPage")
                self.assertEqual({a["href"] for a in soup.select('a[aria-current="page"]')}, {url})
                current = soup.select('a[aria-current="page"]')
                self.assertGreaterEqual(len(current), 2, "the header's Committee menu and the phone drawer")
                sheets = [re.sub(r"\?.*$", "", h["href"]) for h in soup.select('link[rel="stylesheet"]')]
                self.assertEqual(sheets[:2], ["/assets/css/main.css", "/assets/css/games.css"])
                self.assertNotIn("/assets/css/bingo.css", sheets)
                self.assertEqual(soup.select("main script[src]"), [], "the hub needs no script of its own")
                self.assertIsNone(soup.select_one("#gm-ui"), "the shared builder words only on a game page (gamesWords)")

    def test_a_card_for_each_game_that_is_built(self):
        games = self.b["games"]
        for L, url in HUB.items():
            soup = self.b["soup"][url]
            pre = "/es" if L == "es" else ""
            with self.subTest(lang=L):
                for group, sec_id in (("print", "print"), ("event", "event")):
                    sec = soup.select_one(f"section#{sec_id}")
                    want = games[group]
                    if not want:
                        self.assertIsNone(sec, f"no {sec_id} section without its games")
                        continue
                    cards = sec.select("li.gm-game")
                    self.assertEqual([c["data-game"] for c in cards], [g["slug"] for g in want])
                    for c, g in zip(cards, want):
                        k = "games.list." + g["key"]
                        self.assertEqual(c.select_one("h3.gm-game-name").get_text(" ", strip=True), self.s[k + ".name"][L])
                        self.assertEqual(c.select_one(".gm-game-text").get_text(" ", strip=True), self.s[k + ".text"][L])
                        kinds = [li.get_text(" ", strip=True) for li in c.select("ul.gm-kinds > li")]
                        self.assertEqual(kinds, [self.s["games.kind_" + kd][L] for kd in g["kinds"]])
                        for li, kd in zip(c.select("ul.gm-kinds > li"), g["kinds"]):
                            self.assertIsNotNone(li.select_one(f'use[href="#i-{"printer" if kd == "print" else "monitor"}"]'))
                        links = c.select("a[href]")
                        self.assertEqual([a["href"] for a in links], [pre + g["url"]], "one way in: the game in the page's language")
                        self.assertIn("btn-primary", links[0]["class"])
                        self.assertIn(self.s[k + ".cta"][L], links[0].get_text(" ", strip=True))
                        self.assertEqual(links[0]["aria-describedby"], c.select_one("h3")["id"])
                # never a link to a game whose page is not built
                hrefs = {a["href"] for a in soup.select("main a[href]")}
                for g in games["all"]:
                    if not g["shown"]:
                        self.assertNotIn(pre + g["url"], hrefs)
                # the hero's buttons go to the groups that are there
                hero = [a["href"] for a in soup.select(".gv-hero .hero-actions a")]
                self.assertEqual(hero, [h for h, grp in (("#print", "print"), ("#event", "event")) if games[grp]])

    def test_tips_and_questions(self):
        email = self.b["site"]["email"]
        for L, url in HUB.items():
            soup = self.b["soup"][url]
            with self.subTest(lang=L):
                tips = soup.select("section#tips li.gm-tip")
                want = tips_for(self.b["games"]["slugs"])
                self.assertEqual([int(t["data-tip"]) for t in tips], want, "the tips of the games that are built")
                self.assertGreaterEqual(len(want), 4, "the four that name no game always show")
                for tip in tips:
                    n = tip["data-tip"]
                    self.assertEqual(tip.select_one("h3").get_text(" ", strip=True), self.s[f"games.tip{n}_t"][L])
                    self.assertEqual(tip.select_one("p").get_text(" ", strip=True), self.s[f"games.tip{n}"][L])
                ask = soup.select_one("section#ask")
                self.assertEqual(ask.select_one("h2").get_text(" ", strip=True), self.s["games.ask_title"][L])
                if email:
                    mails = [a["href"] for a in ask.select('a[href^="mailto:"]')]
                    self.assertTrue(mails and all(m.startswith("mailto:" + email) for m in mails))
                text = soup.select_one("main").get_text(" ", strip=True)
                self.assertIsNone(re.search(r"\{[a-z_]+\}", text), "no unfilled {placeholder}")
                # headings in order: the hero's h1, then h2 sections with h3 cards
                levels = [int(h.name[1]) for h in soup.select("main h1, main h2, main h3")]
                self.assertEqual(levels[0], 1)
                for a, b in zip(levels, levels[1:]):
                    self.assertLessEqual(b - a, 1, "no heading level skipped")


# ---------------------------------------------------------------------------------------------- the bingo move
class BingoMoved(unittest.TestCase):
    def setUp(self):
        self.b = built(self)
        self.s = i18n()

    def test_the_menu_the_breadcrumb_and_the_next_steps(self):
        base = self.b["site"]["url"].rstrip("/")
        for L, url in BINGO.items():
            soup = self.b["soup"][url]
            with self.subTest(lang=L):
                self.assertEqual(soup.select_one('link[rel="canonical"]')["href"], base + url)
                crumbs = next(n for n in graph(soup) if n["@type"] == "BreadcrumbList")
                self.assertEqual([(i["name"], i.get("item")) for i in crumbs["itemListElement"]],
                                 [(self.s["nav.home"][L], base + ("/es/" if L == "es" else "/")),
                                  (self.s["nav.games"][L], base + HUB[L]), (self.s["bingo.title"][L], None)])
                # the menu marks Committee › Games; the page's own tab is in the games' bar (round 43: the bars on a
                # game's page, tests/test_r43_games.py)
                own = soup.select('.cm-subnav-row.is-games a[aria-current="page"]')
                self.assertEqual([a["href"] for a in own], [url])
                self.assertEqual([a["href"] for a in soup.select('a[aria-current="page"]') if a not in own], [], "one page is the one you are on")
                self.assertEqual({a["href"] for a in soup.select('a[aria-current="true"]')}, {HUB[L]}, "its section, in the menus and the bar")
                nxt = [a["href"] for a in soup.select("section#next a[href]")]
                self.assertEqual(nxt[:2], [HUB[L], CORNER[L]], "the Games hub first, then the GVR / RLV corner")
                self.assertNotIn("/gvr/bingo/", soup.decode())

    def test_the_corners_bingo_section(self):
        for L, url in CORNER.items():
            sec = self.b["soup"][url].select_one("section#bingo")
            with self.subTest(lang=L):
                links = sec.select("a[href]")
                self.assertEqual([a["href"] for a in links], [BINGO[L], HUB[L]])
                self.assertEqual(links[1].get_text(" ", strip=True), self.s["games.more"][L])
                self.assertIsNotNone(links[1].select_one('use[href="#i-dices"]'))


class OnlyBuilt(unittest.TestCase):
    """The hub and Bingo's "More games" card say only what is built — with the real pages, and with every game's."""

    def setUp(self):
        self.s = i18n()

    def more_text(self, games: dict, L: str, slug: str = "bingo") -> str:
        names = [self.s[f"games.list.{g['key']}.name"][L] for g in games["shown"] if g["slug"] != slug]
        if len(names) > 1:
            return ", ".join(names[:-1]) + f" {self.s['games.and'][L]} " + names[-1]
        return names[0] if names else ""

    def check(self, b: dict) -> None:
        games = b["games"]
        for L in LANGS:
            hub, bingo = b["soup"][HUB[L]], b["soup"][BINGO[L]]
            with self.subTest(lang=L):
                sub = hub.select_one(".gv-hero .gv-hero-sub").get_text(" ", strip=True)
                self.assertEqual(sub, self.s["games.hero_sub" if games["event"] else "games.hero_sub_print"][L],
                                 "playing on a screen named only with an At-the-event game")
                self.assertEqual([int(t["data-tip"]) for t in hub.select("section#tips li.gm-tip")], tips_for(games["slugs"]))
                card = bingo.select("section#next li")[0]
                self.assertEqual(card.select_one("a[href]")["href"], HUB[L])
                p = card.select_one("p")
                want = self.more_text(games, L)
                self.assertEqual(p.get_text(" ", strip=True) if p else "", want)
                self.assertNotIn(self.s["games.list.bingo.name"][L], want, "Bingo's page never offers Bingo as a 'more game'")
            # every other game's page: the same card, naming the OTHER built games and never itself (round 40: the
            # Prize Wheel's once showed the raffle's description, Crossword's and Missing Titles' a hub line)
            for g in games["shown"]:
                if g["slug"] == "bingo":
                    continue
                with self.subTest(lang=L, game=g["slug"]):
                    page = b["soup"][GAME_PAGES[g["slug"]][L]]
                    card = page.select("section#next li")[0]
                    self.assertEqual(card.select_one("a[href]")["href"], HUB[L])
                    want = self.more_text(games, L, g["slug"])
                    self.assertEqual(card.select_one("p").get_text(" ", strip=True), want)
                    self.assertNotIn(self.s[f"games.list.{g['key']}.name"][L], want, "a game never offers itself")

    def test_as_built(self):
        self.check(built(self))

    def test_with_every_game(self):
        b = built_every(self)
        self.assertEqual(b["games"]["slugs"], SLUGS)
        self.check(b)
        for L in LANGS:
            hub = b["soup"][HUB[L]]
            with self.subTest(lang=L):
                self.assertEqual([c["data-game"] for c in hub.select("section#print li.gm-game")], SLUGS[:4])
                self.assertEqual([c["data-game"] for c in hub.select("section#event li.gm-game")], SLUGS[4:])
                self.assertEqual([a["href"] for a in hub.select(".gv-hero .hero-actions a")], ["#print", "#event"])
                self.assertEqual([int(t["data-tip"]) for t in hub.select("section#tips li.gm-tip")], [1, 2, 3, 4, 5, 6])
                self.assertEqual(hub.select_one(".gv-hero .gv-hero-sub").get_text(" ", strip=True), self.s["games.hero_sub"][L])
        more = {L: b["soup"][BINGO[L]].select("section#next li")[0].select_one("p").get_text(" ", strip=True) for L in LANGS}
        self.assertEqual(more, {"en": "Word Search, Crossword, Missing Titles, Prize Wheel, Raffle number picker and Three on the Vine",
                                "es": "Sopa de letras, Crucigrama, Títulos escondidos, Rueda de premios, Sorteo de números y Tres en racimo"})


STUB_JS = r"""
// the stub's own scripts, run with a made-up address: what location.replace gets, and the "go" link's address
const res = [];
for (const c of input.cases) {
  const scripts = [...c.html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
  const replaced = [];
  const go = { href: c.goHref };
  const location = { search: c.search, hash: c.hash, replace: (u) => replaced.push(u) };
  const document = { getElementById: (id) => (id === "go" ? go : null) };
  for (const s of scripts) new Function("location", "document", s)(location, document);
  res.push({ replaced, go: go.href });
}
out(res);
"""


class OldAddress(unittest.TestCase):
    def setUp(self):
        self.b = built(self)
        self.s = i18n()

    def test_a_stub_that_keeps_the_query_and_the_hash(self):
        base = self.b["site"]["url"].rstrip("/")
        cases = []
        for L, url in OLD.items():
            soup = self.b["soup"][url]
            target = BINGO[L]
            with self.subTest(lang=L):
                self.assertIsNone(soup.select_one("header"), "a stand-alone page, no layout")
                self.assertIsNone(soup.select_one('meta[name="robots"]'))
                page = self.b["soup"][target]
                for sel in ('meta[name="description"]', 'meta[property="og:title"]', 'meta[property="og:image"]', 'meta[property="og:url"]'):
                    self.assertEqual(soup.select_one(sel)["content"], page.select_one(sel)["content"], sel)
                self.assertEqual(soup.select_one('link[rel="canonical"]')["href"], base + target)
                self.assertEqual(soup.select_one('meta[http-equiv="refresh"]')["content"], f"0; url={target}")
                self.assertEqual(soup.html.get("lang"), L)
                go = soup.select_one("a#go")
                self.assertEqual(go["href"], target)
                self.assertIn(self.s["games.moved_text"][L], soup.get_text(" ", strip=True))
                self.assertIn(f'location.replace("{target}" + location.search + location.hash);', self.b["pages"][url])
                for search, hash_ in (("", "#grid=4x4&code=K7Q2&lang=es&event=Taller%20de%20La%20Vi%C3%B1a"), ("?x=1", "#bgo-preview"), ("", "")):
                    cases.append({"lang": L, "html": self.b["pages"][url], "goHref": go["href"], "search": search, "hash": hash_,
                                  "want": target + search + hash_})
        r = run_js(self, STUB_JS, data={"cases": cases}, needs_modules=False)
        for c, got in zip(cases, r):
            with self.subTest(lang=c["lang"], hash=c["hash"]):
                self.assertEqual(got["replaced"], [c["want"]], "a bingo link's ?query and #hash go along")
                self.assertEqual(got["go"], c["want"])

    def test_never_in_the_sitemap_or_the_search(self):
        xml = self.b["pages"]["/sitemap.xml"]
        for L, url in OLD.items():
            with self.subTest(lang=L):
                self.assertNotIn(url + "<", xml)
                self.assertNotIn('"' + url + '"', self.b["pages"][INDEX[L]])
        front = read("src", "pages", "gvr-bingo-redirect.njk")
        for line in ("layout: false", "sitemap: false", "eleventyExcludeFromCollections: true",
                     "permalink: \"{{ '/' if lang == 'en' else '/es/' }}gvr/bingo/index.html\""):
            self.assertIn(line, front)
        self.assertFalse((ROOT / "src" / "pages" / "gvr-bingo.njk").exists(), "the page itself moved (git mv)")


class Found(unittest.TestCase):
    def setUp(self):
        self.b = built(self)
        self.s = i18n()

    def test_the_hub_and_bingo_in_both_indexes(self):
        for L, url in INDEX.items():
            items = json.loads(self.b["pages"][url])["items"]
            other = "es" if L == "en" else "en"
            pre = "/es" if L == "es" else ""
            with self.subTest(lang=L):
                hub = [e for e in items if e.get("id") == "page:games"]
                self.assertEqual(len(hub), 1)
                e = hub[0]
                self.assertEqual((e["k"], e["u"], e["src"], e["ic"]), ("page", pre + "/games/", "site", "dices"))
                self.assertEqual((e["t"], e["o"], e["ol"]), (self.s["nav.games"][L], self.s["nav.games"][other], other))
                self.assertEqual(e["s"], self.s["nav.games_desc"][L])
                for word in ("bingo", "crossword", "crucigrama", "sopa", "raffle", "sorteo"):
                    self.assertIn(word, e["x"])
                bingo = [e for e in items if e.get("id") == "page:games-bingo"]
                self.assertEqual(len(bingo), 1)
                self.assertEqual(bingo[0]["u"], pre + "/games/bingo/")
                self.assertEqual([e["id"] for e in items if "gvr/bingo" in e.get("u", "")], [])
                self.assertEqual([e["id"] for e in items if e.get("id") == "page:gvr-bingo"], [])

    def test_the_sitemap(self):
        base = self.b["site"]["url"].rstrip("/")
        xml = self.b["pages"]["/sitemap.xml"]
        for pages in (HUB, BINGO):
            for L, url in pages.items():
                with self.subTest(url=url):
                    block = re.search(r"<url>\s*<loc>" + re.escape(base + url) + r"</loc>(.*?)</url>", xml, re.S)
                    self.assertIsNotNone(block)
                    alt = dict(re.findall(r'<xhtml:link rel="alternate" hreflang="([\w-]+)" href="([^"]+)"/>', block.group(1)))
                    self.assertEqual(alt, {"en": base + pages["en"], "es": base + pages["es"], "x-default": base + pages["en"]})


# ---------------------------------------------------------------------------------------------- the words
class Strings(unittest.TestCase):
    def setUp(self):
        self.s = i18n()

    def has(self, key: str, where: str) -> None:
        with self.subTest(key=key, used=where):
            self.assertIn(key, self.s)
            for L in LANGS:
                self.assertTrue(self.s[key][L].strip(), f"{key}: no {L} words")

    def test_every_key_the_templates_name(self):
        for name in ("games.njk", "gvr-bingo-redirect.njk", "games-bingo.njk", "gvr.njk"):
            src = read("src", "pages", name)
            keys = re.findall(r"""["']((?:games|nav)\.[a-z0-9_.]+)["']\s*\|\s*t\b""", src)
            if name == "games.njk":
                self.assertGreater(len(keys), 15)
            for k in keys:
                self.has(k, name)
        for n in range(1, 7):
            self.has(f"games.tip{n}", "games.njk tips")
            self.has(f"games.tip{n}_t", "games.njk tips")
        for kind in ("print", "screen"):
            self.has("games.kind_" + kind, "games.njk chips")
        self.has("search.kw.games", "library.js (the menu's page)")
        for k in ("games.hero_sub", "games.hero_sub_print"):
            self.has(k, "games.njk's hero (with / without an At-the-event game)")
            # the hero's line: at most 110 characters in English, 135 in Spanish (how-to/pages-and-code.md pageHero)
            self.assertLessEqual(len(self.s[k]["en"]), 110, k)
            self.assertLessEqual(len(self.s[k]["es"]), 135, k)
        self.has("games.and", "games-bingo.njk (the More games card)")
        self.has("nav.games_desc", "the menu")

    def test_the_shared_builder_and_sheet_words(self):
        ui = {k for k in self.s if k.startswith("games.ui.")}
        for k in ("print", "print_help", "copy_link", "link_copied", "link_select", "new_code", "code", "code_help",
                  "code_bad", "sheets", "same", "diff", "key", "key_none", "key_end", "paper", "paper_letter", "paper_a4",
                  "orient", "orient_portrait", "orient_landscape", "ink_color", "ink_bw", "sheet_lang", "lang_en", "lang_es",
                  "title", "intro", "intro_help", "intro_fits", "intro_cut", "info", "info_help", "name_line", "large", "level_easy", "level_medium", "level_hard", "level_expert", "level_custom",
                  "start_over", "over_q", "over_yes", "over_no", "preview", "jump", "prev", "next", "sheet_n",
                  "pages_one", "pages_many", "busy", "saved_note", "nojs_title", "nojs_sample", "nojs_screen",
                  "broken_title", "broken_text", "reload", "fullscreen", "fullscreen_exit", "present", "present_exit", "offline"):
            self.assertIn("games.ui." + k, ui)
        for k in ("name", "group", "date", "puzzle_of", "sheet_of", "page_of", "answer_key", "answers_for", "anon"):
            self.has("games.sheet." + k, "a sheet")
        # (round 43: no sheet says "Find more at aagrapevine.org and aalavina.org" any more)
        self.assertNotIn("games.sheet.more", self.s)
        for L in LANGS:
            self.assertEqual(set(re.findall(r"\{(\w+)\}", self.s["games.sheet.puzzle_of"][L])), {"n", "total", "code"})
        # a game page (gamesWords: true) gets them from the layout, for games-ui.js: the builder's in the page's
        # language, the sheet's in both
        base = read("src", "_includes", "layouts", "base.njk")
        self.assertIn('{%- if gamesWords %}', base)
        self.assertIn('<script type="application/json" id="gm-ui">{{ "games.ui." | tGroup(L) | jsonScript | safe }}</script>', base)
        self.assertIn('<script type="application/json" id="gm-sheet">{{ { en: "games.sheet." | tGroup("en"), '
                      'es: "games.sheet." | tGroup("es") } | jsonScript | safe }}</script>', base)
        ui_js = read("src", "assets", "js", "games-ui.js")
        self.assertIn('group("gm-ui")', ui_js)
        self.assertIn('group("gm-sheet")', ui_js)
        # the game code's rule says what the shared core allows (games-core.js ALPHABET: no I, L, O, 0 or 1)
        self.assertIn("I, L, O, 0", self.s["games.ui.code_bad"]["en"])
        self.assertIn("I, L, O, 0", self.s["games.ui.code_bad"]["es"])

    def test_aa_wording(self):
        words = {k: v for k, v in self.s.items() if k.startswith(("games.", "search.kw.games", "nav.games"))}
        self.assertGreater(len(words), 120)
        for k, v in words.items():
            for L in LANGS:
                with self.subTest(key=k, lang=L):
                    self.assertNotRegex(v[L], r"(?i)\bjobs?\b|donat|donaci|contribution|selfie|full name|last name|surname|"
                                              r"apellido|nombre completo|buy now|hurry|limited time|\$\d|US\$|price|precio|"
                                              r"\bwin big\b|lottery|loter[ií]a|\bbet\b|apuesta|tickets? for sale|boletos? a la venta")
            es = v["es"]
            if "Grapevine" in es and "La Viña" in es:
                with self.subTest(key=k, rule="La Viña first"):
                    self.assertLess(es.index("La Viña"), es.index("Grapevine"))
        # nothing is sold: the raffle is a free drawing from the badges' numbers
        self.assertRegex(self.s["games.tip4"]["en"], r"(?i)free .*never a ticket sale")
        self.assertRegex(self.s["games.tip2"]["en"], r"(?i)nothing is sold")
        self.assertRegex(self.s["games.sheet.anon"]["en"], r"(?i)first names")
        self.assertRegex(self.s["games.sheet.anon"]["es"], r"(?i)nombres de pila")


if __name__ == "__main__":
    unittest.main()
