"""The home page since the UX review of November 2026 (src/pages/index.njk, areas/home.css → /assets/css/home.css):
short — it was 14,240px tall on a phone, with 14 sections and 207 links — and a way in to each page that holds the
whole of something. One build of Home (English and Spanish) on the day's data:

  * Blocks    — the hero, then (under it) the meeting cards below 1024px, "Where would you like to start?", the
                pinned bulletin posts while there are any, and the daily quote, then four sections: the magazines,
                listen & watch, the events and "More on this site" — never the sections that moved to their own pages
                (the bulletin's latest posts, published writers, the library, Instagram, the committee's uploads, the
                service band, the site counters).
  * Pinned    — a build of Home on data of the test's own (SITE_DATA): "Pinned on the Bulletin" lists the pinned
                posts still on (two at most, newest first; never a post that is not pinned, is over or is gone), each
                with its title, one line of it and "Read" (named by the post) to the post on /bulletin/, in the page
                language, and ends with the last day of the one that has one (data-gv-expire); no pinned post: no
                card.
  * Start     — four big buttons, each a link to the page that does it best: I'm new to AA → the "New to AA?" card
                on /meetings/, a group rep → /gvr/, writing → /contribute/, subscribing → /shop/#subscriptions —
                in that order, in the page language; each button's arrow is inside its label (it floats at the end
                of the label's first line, so where a larger-text rule hides it its room goes too), and four in a row
                the third column, "I want to write my story", is the wider one (home.css 1d; what the browser draws:
                tests/browser/test_r38_home_layout.py).
  * Hero      — "Find an AA meeting near you": AA's own finder (links.aa_find / aa_find_es), a new tab, said so.
  * Outline   — one <h1> first; each <h2> once (the meeting cards' titles are a heading only in their copy below
                the hero); no empty heading; no <h3> before the first <h2>.
  * Magazines — at most three stories of each magazine; at most three events.
  * Listen    — Listen & watch (the owner's choice after the review): the featured episode beside "More episodes" —
                three rows at most (the third not on phones), each a play button for the episode card's player, which
                the two cards share (homePlayer on their wrapper) —, the weekly open meetings' line once, then the
                newest video as one compact strip under them (home.css .home-video: a small lite-youtube beside its
                words, "Subscribe on YouTube" from 640px); the strip's video is never the YouTube copy of an episode
                shown above (homeVideos, given the rows too), and (round 41) it is of a kind Watch lists by default
                (a story or an ASL share — a weekly open meeting's recording or a podcast episode only when there is
                no other), so "All videos" (/watch/) opens a list that has it.
  * More      — eight link tiles, in the page language: the Bulletin, Documents (the Library and the Portfolio in one
                since round 41), since round 43 Presentations (GVR / RLV 101's section of that id, by the name that
                page's own button has for it — that page itself on a build without any deck) and Games, Published
                writers, Photos, Instagram and Stay updated; each with its icon, its name and its page's line (Stay
                updated's names the groups to join only while config/site.yml sets one: round 51), none of the lines
                with a full stop (what the browser draws, and where the links land:
                tests/browser/test_r43_home.py).
  * Words     — (round 38) at 115 % text with relaxed spacing the start buttons take fewer columns where a word would
                break in two (one under the other below 672px, two in a row below 1440px); the Book of the Month
                card's arrow steps aside where a word broke in two; "More on this site" asks its own tiles what fits
                (round 43: container queries in em, areas/home.css 8) instead of a list of widths per text size (what
                the browser draws: tests/browser/test_r38_home_layout.py WholeWords, test_r43_home.py); the
                meeting cards under the hero are one column at 150 % on tablets, and the Grapevine Meeting's time,
                wrapped, keeps its first letters. (round 38b) Two in a row the start buttons are a flex row whose line
                with the write button gives it the wider share; "Also on"'s buttons keep one line; the "More episodes"
                heading's icon, the countdown tiles' padding and the video strip's side-by-side layout give way on
                small phones at larger text; "Write for the magazines" keeps a 9em text column.
  * Weight    — the page links its own stylesheet (/assets/css/home.css) and no area's rules sit in main.css.

    python -m unittest tests.test_home_start -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import html
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import run_js  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
I18N = {}
for f in sorted((ROOT / "src" / "_i18n").glob("*.json")):
    I18N.update(json.loads(f.read_text(encoding="utf-8")))

PAGES_JS = r"""
process.env.ONLY = "index.njk";
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-home-start-"));
try {
  const elev = new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js" });
  const pages = await elev.toJSON();
  out(Object.fromEntries(pages.filter((p) => p.url === "/" || p.url === "/es/").map((p) => [p.url, p.content])));
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""


def t(key: str, lang: str) -> str:
    return I18N[key][lang]


def text(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def main_of(page: str) -> str:
    return page[page.index('<main id="main"'):page.index("</main>")]


class Home(unittest.TestCase):
    built: dict | None = None

    def setUp(self):
        if Home.built is None:
            Home.built = run_js(self, PAGES_JS, timeout=900)
        self.pages = Home.built

    def each(self):
        for url, lang in (("/", "en"), ("/es/", "es")):
            with self.subTest(url=url):
                yield self.pages[url], lang, ("/es" if lang == "es" else "")

    def test_the_blocks(self):
        for page, lang, pre in self.each():
            main = main_of(page)
            ids = re.findall(r'<section[^>]*aria-labelledby="([^"]+)"', main)
            self.assertEqual(ids[0], "home-title", "the hero first")
            want = ["choose-title", "pins-title", "quote-title", "mag-title", "lw-title", "events-title", "more-title"]
            self.assertEqual([i for i in ids if i in want], [i for i in want if i in ids], "in this order")
            for must in ("choose-title", "mag-title", "more-title"):
                self.assertIn(must, ids)
            self.assertLessEqual(len([i for i in ids if i not in ("quote-title",) and not i.startswith(("quote-", "mag-", "ep-", "video-"))]), 7)
            for gone in ("ann-title", "spot-title", "lib-title", "ig-title", "drive-title", "svc-title", "published-writers",
                         "home-under-stats", "data-home-spot", "home-ig-grid", "home-drive-grid", "home-band"):
                self.assertNotIn(gone, main)

    def test_where_would_you_like_to_start(self):
        for page, lang, pre in self.each():
            sec = page[page.index('<section class="card home-choose"'):]
            sec = sec[:sec.index("</section>")]
            links = re.findall(r'<a class="home-choose-btn[^"]*" href="([^"]+)">(.*?)</a>', sec, re.S)
            self.assertEqual([h for h, _ in links], [pre + "/meetings/#new-to-aa", pre + "/gvr/", pre + "/contribute/", pre + "/shop/#subscriptions"])
            for (href, inner), key in zip(links, ("new", "rep", "write", "sub")):
                self.assertIn(t(f"home.choose_{key}", lang), html.unescape(text(inner)))
                self.assertIn('<span class="home-choose-label"><span class="home-choose-go" aria-hidden="true">', inner,
                              "the arrow inside the label, at the end of its first line")
                self.assertEqual(inner.count('class="home-choose-go"'), 1)
            self.assertIn(t("newcomer.line", lang), html.unescape(text(links[0][1])))
            self.assertIn(f'<h2 id="choose-title" class="home-choose-title">{html.escape(t("home.choose_title", lang), quote=False)}</h2>', sec)
            # it comes right after the meeting cards, before the quote and the magazines
            self.assertLess(page.index('class="card home-under-card') if 'home-under-card' in page else 0, page.index('class="card home-choose"'))
            self.assertLess(page.index('class="card home-choose"'), page.index('aria-labelledby="mag-title"'))

    def test_find_an_aa_meeting(self):
        site = (ROOT / "config" / "site.yml").read_text(encoding="utf-8")
        for page, lang, pre in self.each():
            want = re.search(r'^\s*aa_find%s:\s*"([^"]+)"' % ("_es" if lang == "es" else ""), site, re.M).group(1)
            hero = page[page.index('id="homeHero"'):]
            hero = hero[:hero.index("</section>")]
            a = re.search(r'<a class="btn-light home-find-aa" href="([^"]+)" target="_blank" rel="noopener">(.*?)</a>', hero, re.S)
            self.assertIsNotNone(a)
            self.assertEqual(a.group(1), want)
            self.assertIn(t("home.cta_find_aa", lang), text(a.group(2)))
            self.assertIn(t("home.opens_new_tab", lang), text(a.group(2)))

    def test_the_outline(self):
        for page, lang, pre in self.each():
            heads = re.findall(r"<(h[1-6])\b[^>]*>(.*?)</\1>", page, re.S)
            self.assertEqual(heads[0][0], "h1", "the page's own title first (the Aa panel's name is no heading)")
            self.assertEqual(sum(1 for h, _ in heads if h == "h1"), 1)
            h2 = [text(s) for h, s in heads if h == "h2"]
            self.assertEqual(len(h2), len(set(h2)), f"an h2 twice: {h2}")
            self.assertFalse([s for _, s in heads if not text(s)], "no empty heading")
            first_h2 = next(i for i, (h, _) in enumerate(heads) if h == "h2")
            self.assertFalse([h for h, _ in heads[:first_h2] if h == "h3"])

    def test_three_of_each(self):
        for page, lang, pre in self.each():
            for pub in ("gv", "lv"):
                card = page[page.index(f'aria-labelledby="mag-{pub}-title"'):]
                card = card[:card.index("</article>")]
                self.assertLessEqual(card.count("<li class=\"group relative px-5"), 3)
            lw = page[page.index('aria-labelledby="lw-title"'):] if 'aria-labelledby="lw-title"' in page else ""
            self.assertLessEqual(lw.count("<lite-youtube"), 1)
            self.assertLessEqual(lw.count('class="home-play'), 3, "three more episodes at most")
            if 'aria-labelledby="events-title"' in page:
                ev = page[page.index('aria-labelledby="events-title"'):]
                ev = ev[:ev.index("</section>")]
                self.assertLessEqual(len(re.findall(r'<li data-gv-expire-item', ev)), 3)

    def test_listen_and_watch(self):
        for page, lang, pre in self.each():
            if 'aria-labelledby="lw-title"' not in page:
                self.skipTest("no episode and no video in the day's data")
            lw = page[page.index('aria-labelledby="lw-title"'):]
            lw = lw[:lw.index("</section>")]
            if 'class="home-lw' in lw:
                wrap = re.search(r'<div class="home-lw [^"]*" x-data="homePlayer"\s+data-left="[^"]+" data-resume="[^"]+">', lw)
                self.assertIsNotNone(wrap, "the two cards share one player (homePlayer on their wrapper)")
                self.assertNotIn("x-data", lw[lw.index('class="home-episode'):lw.index('id="ep-title"')], "not the card's own")
                rows = re.findall(r'<li class="flex grow items-center gap-3 py-3( max-sm:hidden)?">', lw)
                if rows:
                    self.assertIn('<div class="home-more-eps card card-pad flex flex-col">', lw)
                    self.assertIn(t("home.more_episodes", lang), text(lw))
                    self.assertLessEqual(len(rows), 3)
                    self.assertEqual([bool(r) for r in rows], [i >= 2 for i in range(len(rows))], "the third not on phones")
                    end = lw.index('class="home-video') if 'class="home-video' in lw else len(lw)
                    plays = re.findall(r'<a href="[^"]+" class="home-play [^"]*"[^>]*aria-label="([^"]+)"', lw[:end])
                    self.assertEqual(len(plays), len(re.findall(r'class="home-play ', lw)), "every play button in the shared player's wrapper")
                    for label in plays:
                        self.assertTrue(html.unescape(label).startswith(t("home.play_episode", lang).split("{")[0]), label)
                self.assertLessEqual(lw.count("/meetings/#weekly-open"), 1, "the weekly open meetings' line once")
            if "<lite-youtube" in lw:
                strip = lw[lw.index('<article class="home-video card'):]
                self.assertIn('class="home-yt" playlabel="', strip)
                self.assertIn('<h3 id="video-title"', strip)
                self.assertIn('class="line-clamp-2', strip, "its title: two lines at most")
                self.assertIn('<p class="home-video-act">', strip)
                if 'class="home-lw' in lw:
                    self.assertGreater(lw.index('<article class="home-video card mt-6"'), lw.index('class="home-lw'), "under the two cards")
        src = (ROOT / "src" / "pages" / "index.njk").read_text(encoding="utf-8")
        self.assertIn("D.videos.items | homeVideos(1, ep, moreEps)", src, "never a video of an episode shown above")

    def test_more_on_this_site(self):
        # (round 51) Stay updated's line names the groups to join only while config/site.yml sets one of them — the
        # settings followed, never judged (both emptied: tests/test_r51_connect.py EmptySettings)
        links = (yaml.safe_load((ROOT / "config" / "site.yml").read_text(encoding="utf-8")) or {}).get("links") or {}
        stay = "stay.short_desc" if (links.get("google_group") or links.get("lv_whatsapp")) else "stay.short_desc_nogroup"
        for page, lang, pre in self.each():
            sec = page[page.index('aria-labelledby="more-title"'):]
            sec = sec[:sec.index("</section>")]
            hrefs = re.findall(r'<a href="([^"]+)" class="home-more-link', sec)
            # (round 41) one Documents tile — the Library and the Portfolio in one page — in the Library's place;
            # (round 43, the owner) Presentations and Games: eight tiles, Stay updated still the last one
            tiles = (("/bulletin/", "nav.bulletin", "nav.bulletin_desc"), ("/documents/", "nav.documents", "nav.documents_desc"),
                     ("/orientation/#presentations", "orientation.nav_pres", "home.pres_sub"), ("/games/", "nav.games", "nav.games_desc"),
                     ("/published/", "nav.published", "nav.published_desc"), ("/photos/", "nav.photos", "nav.photos_desc"),
                     ("/instagram/", "nav.instagram", "home.ig_sub"), ("/stay-updated/", "nav.stay_updated", stay))
            self.assertEqual(hrefs, [pre + u for u, _, _ in tiles])
            # each tile: its icon (decorative), its name, its page's line (from 640px) — one link named by the two
            links = re.findall(r'<a href="[^"]+" class="home-more-link .*?</a>', sec, re.S)
            self.assertEqual([text(a) for a in links], [f"{t(name, lang)} {t(line, lang)}" for _, name, line in tiles])
            self.assertEqual([line for _, _, line in tiles if t(line, lang).endswith(".")], [], "the lines are not sentences: no full stop")
            for a in links:
                self.assertRegex(a, r'<span class="home-more-icon [^"]*" aria-hidden="true"><svg')
            self.assertEqual(len(set(re.findall(r'<span class="home-more-icon [^>]*>(<svg.*?</svg>)', sec, re.S))), 8, "an icon of its own each")
        self.assertEqual((t("orientation.nav_pres", "en"), t("orientation.nav_pres", "es")), ("Presentations", "Presentaciones"))
        self.assertIn('<section id="presentations" ', (ROOT / "src" / "pages" / "orientation.njk").read_text(encoding="utf-8"),
                      "the section the Presentations tile lands on")

    def test_the_tiles_fill_their_rows(self):
        """(round 43) one, two or four columns — never three —, so eight tiles leave no hole at any width"""
        page = (ROOT / "src" / "pages" / "index.njk").read_text(encoding="utf-8")
        self.assertIn('<div class="container-page home-more-box">', page)
        self.assertIn('<ul class="home-more mt-5" role="list">', page, "its columns are areas/home.css', not grid-cols-* classes")
        css = (ROOT / "src" / "assets" / "css" / "areas" / "home.css").read_text(encoding="utf-8")
        cols = re.findall(r"\.home-more \{ (?:display: grid; )?grid-template-columns: (?:repeat\((\d), )?minmax\(0, 1fr\)", css)
        self.assertEqual([int(c or 1) for c in cols], [2, 1, 1, 4, 2])
        self.assertIn("grid-template-columns: repeat(2, minmax(0, 1fr)); grid-auto-rows: 1fr; gap: 0.75rem; }", css, "rows of one height")
        self.assertIn("@media print { .home-more > li { break-inside: avoid; } }", css, "on paper no card is cut in two")
        n = len(re.findall(r'\{ url: "', re.search(r"set moreLinks = \[(.*?)\]", page, re.S).group(1)))
        for c in cols:
            self.assertEqual(n % int(c or 1), 0, f"{n} tiles in {c or 1} columns")

    def test_its_own_stylesheet(self):
        for page, lang, pre in self.each():
            sheets = re.findall(r'<link rel="stylesheet" href="([^"?]+)', page)
            self.assertEqual(sheets[:2], ["/assets/css/main.css", "/assets/css/home.css"])
        self.assertNotIn('@import "./areas/home.css";', (ROOT / "src" / "assets" / "css" / "main.css").read_text(encoding="utf-8"))
        self.assertIn('@import "./areas/home.css";', (ROOT / "src" / "assets" / "css" / "home.css").read_text(encoding="utf-8"))



VIDEOS_JS = r"""
const ep = (id, title, date) => ({ id, title, date, status: "ok", extra: { audio_url: "https://ep.example.test/" + id + ".mp3" } });
const vid = (id, title, date) => ({ id, title, date, status: "ok", extra: { video_id: id } });
const featured = ep("e1", "God Shot [Season 11, Episode 21]", "2026-11-22T05:15:00Z");
const rows = [ep("e2", "Reunión abierta semanal de Alcohólicos Anónimos de La Viña [Temporada 1, Episodio 3]", "2026-11-23T05:15:00Z")];
const vids = [vid("v1", "Reunión abierta semanal de Alcohólicos Anónimos de La Viña [Temporada 1, Episodio 3]", "2026-11-23T05:27:00Z"),
              vid("v2", "Patience and Tolerance", "2026-11-16T17:00:00Z"), vid("v3", "God Shot [Season 11, Episode 21]", "2026-11-24T05:00:00Z")];
// (round 41) newer than the story: a weekly open meeting's recording and a podcast episode that are no copies of an
// episode shown above — Watch hides both kinds by default
const later = [vid("v4", "Grapevine Weekly Open AA Meeting, November 25, 2026", "2026-11-26T05:00:00Z"),
               vid("v5", "Staying Sober [Season 11, Episode 22]", "2026-11-27T05:00:00Z")];
const kinds = (list) => list.map((v) => filters.mediaVideoKind(v));
out({ shown: filters.homeVideos(vids, 1, featured, rows).map((v) => v.id), featured: filters.homeVideos(vids, 1, featured).map((v) => v.id),
      noStory: filters.homeVideos([vids[0], vids[2]], 1, featured).map((v) => v.id),
      later: filters.homeVideos([...vids, ...later], 1, featured, rows).map((v) => v.id),
      laterOnly: filters.homeVideos(later, 1, featured, rows).map((v) => v.id),
      kinds: kinds([...vids, ...later]) });
"""


class StripVideo(unittest.TestCase):
    def test_never_a_copy_of_an_episode_shown_above(self):
        # the newest video is the YouTube copy of a "More episodes" row (La Viña's meeting): the strip skips it, and the
        # featured episode's copy, for the newest other one
        r = run_js(self, VIDEOS_JS)
        self.assertEqual(r["kinds"], ["weekly", "video", "podcast", "weekly", "podcast"], "the kinds the test means")
        self.assertEqual(r["shown"], ["v2"])
        self.assertEqual(r["featured"], ["v2"], "a story before a weekly recording, copy or not")
        # with no story, a weekly recording — still never the featured episode's copy (given the featured episode
        # alone, the row's copy shows)
        self.assertEqual(r["noStory"], ["v1"])

    def test_a_kind_watch_shows_by_default(self):
        # (round 41) Watch hides the weekly open meetings' recordings and the podcast episodes until their chip is on:
        # the strip picks a story or an ASL share, newer recordings or not, so "All videos" (/watch/) opens a list
        # that has it; one of those two kinds only when there is nothing else
        r = run_js(self, VIDEOS_JS)
        self.assertEqual(r["later"], ["v2"], "not the newer weekly recording or podcast episode")
        self.assertEqual(r["laterOnly"], ["v5"], "nothing else: the newest of them")

    def test_its_look(self):
        css = (ROOT / "src" / "assets" / "css" / "areas" / "home.css").read_text(encoding="utf-8")
        for rule in (".home-video {", 'grid-template-areas: "yt info";', ".home-video-act { grid-area: act; display: none; }",
                     'grid-template-areas: "yt info act";', ".home-play:hover, .home-play.is-playing {",
                     '@media (64rem <= width < 80rem) { :root:where(.gv-prefs)[data-text="150"] .home-lw { grid-template-columns: minmax(0, 1fr); } }'):
            self.assertIn(rule, css)
        # 130–150 % text from 640 to 1279px: the usual video size, at most 40 % of the strip — never bigger than at 1280px
        self.assertIn("grid-template-columns: min(40%, 13rem) minmax(0, 1fr);", css)
        self.assertIn("grid-template-columns: min(40%, 15rem) minmax(0, 1fr);", css)
        # (round 38) …where its words are taller than it, the video keeps its 16:9 in the strip's top corner — at every
        # text size from 640px, never stretched to the words' height (208 × 143px at 100 %, nearly square at 115 % with
        # relaxed spacing: what tests/browser/test_r38_home_layout.py VideoStrip measures)
        self.assertIn("lite-youtube.home-yt { align-self: start; border-radius: 0; }", css)
        self.assertNotRegex(css, r"lite-youtube\.home-yt \{[^}]*align-self: stretch", "the video stretched to the words' height")

    def test_the_start_buttons_look(self):
        css = (ROOT / "src" / "assets" / "css" / "areas" / "home.css").read_text(encoding="utf-8")
        start = css[css.index("/* ---------- 1d."):css.index("/* ---------- 1e.")]
        self.assertIn("@media (width >= 80rem) { .home-choose-grid { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) "
                      "minmax(0, 1.45fr) minmax(0, 1fr); } }", start, "four in a row: the write button's column the wider one")
        self.assertIn(".home-choose-go { float: right;", start)
        self.assertNotIn("padding-right", start, "the label keeps no room for an arrow that a rule may hide")
        self.assertNotIn("display: contents", start, "the same layout at every width: the icon beside the words")
        # (round 38) at 115 % with relaxed spacing fewer columns where a word would break in two ("representante"):
        # one under the other below 672px, two in a row below 1440px — the 100 % row as it was
        relaxed115 = ':root:where(.gv-prefs)[data-text="115"][data-spacing="relaxed"] .home-choose-grid'
        self.assertIn("@media (40rem <= width < 42rem) { " + relaxed115 + " { display: grid; grid-template-columns: minmax(0, 1fr); } }", start)
        self.assertIn("@media (80rem <= width < 90rem) { " + relaxed115 + " { grid-template-columns: repeat(2, minmax(0, 1fr)); } }", start)
        # (round 38b) two in a row (640–1279px) is a flex row that wraps two to a line: the line with the write button
        # and its deadline gives that button the wider share ("I want to subscribe" beside it had 84–107px of nothing
        # under its words); the one-column rules make it a grid again (what the browser draws:
        # tests/browser/test_r38_home_layout.py StartButtons)
        self.assertIn("@media (40rem <= width < 80rem) {\n  .home-choose-grid { display: flex; flex-wrap: wrap; }\n"
                      "  .home-choose-grid > li { flex: 1 1 34%; }\n"
                      "  .home-choose-grid > li:has(.home-choose-due:not([hidden])) { flex-grow: 10; }\n}", start)
        # (round 38b review) …and from 896px, at 100 % text with normal spacing only, "I want to subscribe" (the button
        # after the write button) keeps 29 % and does not grow (it had 26-45px of nothing under its words at 896-1279px)
        plain = (':root:not([data-text="115"], [data-text="130"], [data-text="150"], [data-spacing="relaxed"]) '
                 '.home-choose-grid > li:has(.home-choose-due:not([hidden]))')
        self.assertIn("@media (56rem <= width < 80rem) {\n  " + plain + " { flex: 1 1 60%; }\n  " + plain + " + li { flex: 0 1 29%; }\n}",
                      start)
        self.assertIn(':root:where(.gv-prefs):is([data-text="130"], [data-text="150"]) .home-choose-grid { display: grid; '
                      'grid-template-columns: minmax(0, 1fr); }', start)
        self.assertNotIn("@media (width >= 40rem) { .home-choose-grid { grid-template-columns: repeat(2", start)

    def test_whole_words_at_larger_text(self):
        """(round 38) the Book of the Month card's arrow steps aside where a word broke in two; "More on this site" (round
        43) is measured by the room its tiles have (what the browser draws: tests/browser/test_r38_home_layout.py
        WholeWords, tests/browser/test_r38_large_text.py HomeSmall, tests/browser/test_r43_home.py)"""
        css = (ROOT / "src" / "assets" / "css" / "areas" / "home.css").read_text(encoding="utf-8")
        self.assertIn('@media (width < 25rem) { :root:where(.gv-prefs)[data-text="115"] .home-botm-go { display: none; } }', css)
        # (round 43) "Presentaciones", the longest name, is 7.5em wide (9.2em with relaxed spacing): the icon's tile gets
        # smaller, then steps aside, then the card's sides and the name shrink a little; two columns only where two such
        # tiles fit, four (from 1024px) only where four with their icons do — in em of the visitor's text size, so no
        # rule names a text size (the one for relaxed spacing is wider)
        relaxed = ':root:where(.gv-prefs)[data-spacing="relaxed"] '
        self.assertIn(".home-more-box { container: home-more / inline-size; }", css)
        self.assertIn(".home-more > li { container: home-more-tile / inline-size; }", css)
        for at, pre in (("13.2em", ""), ("14.9em", relaxed)):
            self.assertIn(f"@container home-more-tile (width < {at}) {{\n  {pre}.home-more-link {{ gap: 0.5rem; padding: 0.5rem; }}\n"
                          f"  {pre}.home-more-icon {{ width: 1.75rem; height: 1.75rem; }}\n}}", css)
        for at, pre in (("11.1em", ""), ("12.85em", relaxed)):
            self.assertIn(f"@container home-more-tile (width < {at}) {{\n  {pre}.home-more-link {{ padding: 0.75rem; }}\n"
                          f"  {pre}.home-more-icon {{ display: none; }}\n}}", css)
        for at, pre in (("9.4em", ""), ("11.1em", relaxed)):
            self.assertIn(f"@container home-more-tile (width < {at}) {{\n  {pre}.home-more-link {{ padding-inline: 0.5rem; }}\n"
                          f"  {pre}.home-more-name {{ font-size: 0.9375rem; }}\n}}", css)
        for at, pre in (("17.55em", ""), ("20.75em", relaxed)):
            self.assertIn(f"@container home-more (width < {at}) {{ {pre}.home-more {{ grid-template-columns: minmax(0, 1fr); }} }}", css)
        self.assertIn("@media (width >= 64rem) {\n  @container home-more (width >= 55.1em) { .home-more { grid-template-columns: "
                      f"repeat(4, minmax(0, 1fr)); }} }}\n  @container home-more (width < 61.9em) {{ {relaxed}.home-more {{ "
                      "grid-template-columns: repeat(2, minmax(0, 1fr)); } }\n}", css)
        self.assertNotRegex(css, r'data-text="\d+"\][^{]*\.home-more(?:-link|-icon|-name)?[ ,{]', "no list of widths per text size")
        page = (ROOT / "src" / "pages" / "index.njk").read_text(encoding="utf-8")
        self.assertIn('<span class="home-botm-go shrink-0', page)
        # (round 38b) "Also on": each button keeps one line in the row that scrolls sideways below 1024px ("Pod|casts");
        # "More episodes"' heading icon steps aside at 150 % with relaxed spacing below 360px ("episodios"); at 115 %
        # below 360px — below 400px with relaxed spacing — the video strip is the video over its words (the badge
        # wrapped beside a 95–124px video); "Write for the magazines" keeps a 9em text column ("magazi|nes" at
        # 462–479px with relaxed spacing) (what the browser draws: tests/browser/test_r38_large_text.py HomeSmall,
        # test_r38_home_layout.py WholeWords, VideoStrip)
        for rule in ("@media (width < 64rem) { .home-episode .chip-row > * { white-space: nowrap; max-width: none; } }",
                     '@media (width < 22.5rem) { :root:where(.gv-prefs)[data-text="150"][data-spacing="relaxed"] .home-more-eps .card-h > span:first-child { display: none; } }',
                     ':root:where(.gv-prefs)[data-text="115"] .home-video { grid-template-columns: minmax(0, 1fr); grid-template-areas: "yt" "info"; row-gap: 0.75rem; }',
                     '@media (width < 25rem) {\n  :root:where(.gv-prefs)[data-text="115"][data-spacing="relaxed"] .home-video { grid-template-columns: '
                     'minmax(0, 1fr); grid-template-areas: "yt" "info"; row-gap: 0.75rem; }'):
            self.assertIn(rule, css)
        self.assertIn('<p class="home-write-line ', page)
        self.assertIn('flex-1 basis-60 items-center gap-2 font-semibold text-ink [--text-col-min:9em]"', page)
        # (round 38b) the committee meeting's countdown at 115 % below 360px: the four tiles' labels get the whole tile
        # ("HOUR|S" on a 320px phone)
        access = (ROOT / "src" / "assets" / "css" / "areas" / "access.css").read_text(encoding="utf-8")
        self.assertIn('@media (width < 22.5rem) { :root:where(.gv-prefs)[data-text="115"] .home-count { padding-inline: 0; } }', access)

    def test_the_meeting_cards_at_larger_text(self):
        """(round 38) the two meeting cards under the hero: one column at 150 % on 768–1023px (beside the countdown or
        the buttons the date broke in two and ran past the card's edge), and a time that wraps inside itself starts its
        next line at the visible edge, as the date does ("ST" for "CST") — its dot keeps its place (what the browser
        draws: tests/browser/test_r38_home_layout.py WholeWords)"""
        css = (ROOT / "src" / "assets" / "css" / "areas" / "home.css").read_text(encoding="utf-8")
        self.assertIn('@media (48rem <= width < 64rem) {\n  :root:where(.gv-prefs)[data-text="150"] :is(.home-meet--page, '
                      '.home-gvm--page) { grid-template-columns: minmax(0, 1fr); }\n}', css)
        self.assertIn(".home-gvm-date { padding-inline-start: 0.75rem; text-indent: -0.75rem; }", css)
        self.assertIn(".home-gvm-time { padding-inline-start: 0.75rem; text-indent: -0.75rem; }", css)
        dot = re.search(r"\.home-gvm-row > \*::before \{[^}]*\}", css)
        self.assertIsNotNone(dot)
        self.assertIn("text-indent: 0;", dot.group(0), "the dot is not moved by the inherited indent")


def post(slug: str, title: str, date: str, pinned: bool = False, expires: str | None = None, status: str = "ok") -> dict:
    extra = {"slug": slug, "pinned": pinned, "body_md": "Words."}
    if expires:
        extra["expires"] = expires
    return {"id": "ann:" + slug, "source": "committee", "kind": "announcement", "url": "/bulletin/#" + slug, "title": title,
            "summary": title + " — " + "a long line of what the post says, " * 8, "lang": "en", "date": date,
            "first_seen": date + "T12:00:00Z", "category": "manual", "status": status, "extra": extra}


PINNED_DATA = {"announcements": {"updated": "2026-11-26T06:00:00Z", "items": [
    post("2026-11-20-newest-not-pinned", "Newest, not pinned", "2026-11-20"),
    post("2026-11-11-holiday-offers", "Holiday offers", "2026-11-11", pinned=True, expires="2026-12-31"),
    post("2026-10-01-over", "Pinned but over", "2026-10-01", pinned=True, expires="2026-11-01"),
    post("2026-09-15-gone", "Pinned but gone", "2026-09-15", pinned=True, status="gone"),
    post("2026-09-01-standing", "A standing notice", "2026-09-01", pinned=True),
    post("2026-08-01-third", "A third pinned post", "2026-08-01", pinned=True),
]}}
NONE_PINNED = {"announcements": {"updated": "2026-11-26T06:00:00Z", "items": [
    post("2026-11-20-newest-not-pinned", "Newest, not pinned", "2026-11-20"),
    post("2026-10-01-over", "Pinned but over", "2026-10-01", pinned=True, expires="2026-11-01"),
]}}


def build_with(case, data: dict, **env: str) -> dict:
    with tempfile.TemporaryDirectory(prefix="gv-home-pins-") as folder:
        for name, body in data.items():
            Path(folder, name + ".json").write_text(json.dumps(body), encoding="utf-8")
        return run_js(case, PAGES_JS, now="2026-11-26T15:00:00Z", timeout=600, env={"SITE_DATA": folder, "WRITERS_ARCHIVE": "", **env})


class PinnedBulletin(unittest.TestCase):
    built: dict | None = None

    def setUp(self):
        if PinnedBulletin.built is None:
            # (the second build has no deck either: src/_data/presentations.js reads a folder that is not there)
            PinnedBulletin.built = {"pinned": build_with(self, PINNED_DATA),
                                    "none": build_with(self, NONE_PINNED, PRESENTATIONS_DIR="tests/fixtures/no-such-decks")}

    def test_the_pinned_posts_near_the_top(self):
        for url, lang in (("/", "en"), ("/es/", "es")):
            with self.subTest(url=url):
                page = main_of(PinnedBulletin.built["pinned"][url])
                pre = "/es" if lang == "es" else ""
                at = page.index('<section class="card home-pins"')
                self.assertLess(page.index('<section class="card home-choose"'), at, "after the four buttons")
                self.assertLess(at, page.index('aria-labelledby="mag-title"'), "before the magazines")
                sec = page[at:page.index("</section>", at)]
                self.assertIn("data-gv-expire-list", sec)
                self.assertEqual(text(re.search(r'<h2 id="pins-title"[^>]*>(.*?)</h2>', sec, re.S).group(1)), t("home.pins_title", lang))
                rows = re.findall(r'<li class="home-pin"([^>]*)>(.*?)</li>', sec, re.S)
                self.assertEqual([text(re.search(r"<h3[^>]*>(.*?)</h3>", r).group(1)) for _, r in rows], ["Holiday offers", "A standing notice"],
                                 "the pinned posts still on, two at most, newest first")
                self.assertIn('data-gv-expire="2027-01-01T06:00:00.000Z"', rows[0][0], "gone after December 31, Central time")
                self.assertNotIn("data-gv-expire=", rows[1][0])
                for slug, (_, r) in zip(("2026-11-11-holiday-offers", "2026-09-01-standing"), rows):
                    one = text(re.search(r'<p class="home-pin-text">(.*?)</p>', r, re.S).group(1))
                    self.assertLessEqual(len(one), 161, one)
                    link = re.search(r'<a class="home-pin-read[^"]*" href="([^"]+)">(.*?)</a>', r, re.S)
                    self.assertEqual(link.group(1), f"{pre}/bulletin/#{slug}")
                    title = text(re.search(r"<h3[^>]*>(.*?)</h3>", r).group(1))
                    name = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", link.group(2)))).strip()
                    self.assertEqual(name, f'{t("home.pins_read", lang)}: {title}', "named by its post")
                for gone in ("Newest, not pinned", "Pinned but over", "Pinned but gone", "A third pinned post"):
                    self.assertNotIn(gone, sec)

    def test_no_pinned_post_no_card(self):
        for url in ("/", "/es/"):
            with self.subTest(url=url):
                page = PinnedBulletin.built["none"][url]
                self.assertNotIn("home-pins", page)
                self.assertNotIn("pins-title", page)

    def test_without_decks_the_presentations_tile_is_gvr_101s(self):
        """(round 43) no deck file, no #presentations on GVR / RLV 101 (tests/test_orientation.py): the tile opens that page
        under its own name — eight tiles still —, and with decks the section"""
        for build, tile in (("none", ("/orientation/", "nav.orientation", "nav.orientation_desc")),
                            ("pinned", ("/orientation/#presentations", "orientation.nav_pres", "home.pres_sub"))):
            for url, lang in (("/", "en"), ("/es/", "es")):
                with self.subTest(build=build, url=url):
                    links = re.findall(r'<a href="([^"]+)" class="home-more-link (.*?)</a>', PinnedBulletin.built[build][url], re.S)
                    self.assertEqual(len(links), 8)
                    href, name, line = tile
                    self.assertEqual(links[2][0], ("/es" if lang == "es" else "") + href)
                    self.assertEqual(text("<a " + links[2][1]), f"{t(name, lang)} {t(line, lang)}")
                    icons = [re.search(r"<svg.*?</svg>", a, re.S).group(0) for _, a in links]
                    self.assertEqual(len(set(icons)), 8, "an icon of its own each")
                    self.assertFalse(t(line, lang).endswith("."))

    def test_its_look(self):
        css = (ROOT / "src" / "assets" / "css" / "areas" / "home.css").read_text(encoding="utf-8")
        for rule in (".home-pins {", ".home-pin + .home-pin {", ".home-pin-text {", "line-clamp: 1;"):
            self.assertIn(rule, css)


if __name__ == "__main__":
    unittest.main()
