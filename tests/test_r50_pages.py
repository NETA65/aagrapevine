"""Round 50 · the pages unit of the round-50 audit — what the built pages say (the browser's side is
tests/browser/test_r50_pages.py). Each check names the finding it keeps fixed.

  * Meetings   — screens-6: a guest speaker's line on /meetings/ wraps (no "truncate": its name was cut to "Ri…" in the
                 three-column dates at 1024px and gone on a 320px phone); Home's "More episodes" show label too.
  * Shop       — perf-2: the first store banner the Shop shows loads at once and first (loading="eager"
                 fetchpriority="high"), every other one stays lazy; perf-3: the sections from the Book of the Month
                 down (never the offers) are drawn as they are reached (.shop-cv, content-visibility) and drawn whole
                 for a jump (html.shop-cv-all: the page's script before them for an address with #…, shop.js for a
                 link); uiux-15: the books' fold in whole rows (a store with more than 8 titles: data-fold, and
                 shop.css folds it at 6, 5, 6 and 7 titles for 3, 5, 6 and 7 columns); uiux-8: no hero button
                 that goes where the page nav's chips go (the hero: the two magazines' subscription pages).
  * Stay       — uiux-8: the hero's buttons go to /digest/ and /events/#subscribe, not to the page nav's #email and
                 #calendar.
  * Contribute — perf-3: the same as the Shop (.ct-cv, html.ct-cv-all, read.js ctCv); content-3: no printable "Share
                 your story" flyer whose name names — as a whole piece of it — a theme whose deadline has passed, any
                 of the calendars' dated themes, not only the last 3 closed (and no open dated theme of the same name);
                 screens-4: the story recorder's tails at a readable line (measure).
  * Tracker    — uiux-3: the hero's card draws its facts from the first paint (— until the app has read this device),
                 the app's card keeps its height while the app starts (.is-wait, taken off by Alpine; expenses.css).
  * Bulletin   — uiux-7: "On this page" before the posts: each post, then the Area's e-mails (#area-emails), each
                 title after the same 16px column; the list goes once fewer than two of its items are shown.
  * Read       — uiux-12: every earlier issue the page lists has a cover when the committee's Drive covers album has
                 one for it (Grapevine July–September 2026 had only a coloured bar).
  * Published  — scroll-1: published.js jumps at once to a place below the archive rows (#pw-how).
  * Instagram  — crawl-3: every post card is drawn as it is reached (.ig-card); content-4: a caption shown as its account
                 wrote it on the other language's page carries that account's language (lang="en" on /es/).
  * Photos     — perf-9: every cover tile decodes off the main thread (decoding="async").
  * Listen     — perf-10: the podcast covers shown at 100px or less are their 256px copies (.sm.webp), the 304px
                 picture keeps the 480px file; media.js artSm for the rows the script draws.
  * Sizes      — screens-9: Home's countdown units at 0.75rem, the Shop sticker's word at 0.6875rem; screens-4: the
                 accessibility captions card and the odd last presentation card at a readable line.

    GV_BUILT_SITE=<a build folder> python -m unittest tests.test_r50_pages -v
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from built_site import SITE, needs_build  # noqa: E402

SOURCES = [ROOT / p for p in (
    "src/pages/meetings.njk", "src/pages/index.njk", "src/pages/shop.njk", "src/pages/stay-updated.njk",
    "src/pages/contribute.njk", "src/pages/tracker.njk", "src/pages/bulletin.njk", "src/pages/read.njk",
    "src/pages/instagram.njk", "src/pages/listen.njk", "src/pages/accessibility.njk", "src/pages/orientation.njk",
    "src/_includes/partials/story-recorder.njk", "src/assets/css/areas/shop.css", "src/assets/css/areas/read.css",
    "src/assets/css/areas/media.css", "src/assets/css/areas/home.css", "src/assets/css/areas/expenses.css",
    "src/assets/css/areas/orientation.css", "src/_i18n/stay.json")]
PAGES = {"meetings": "meetings/index.html", "home_es": "es/index.html", "shop": "shop/index.html",
         "shop_es": "es/shop/index.html", "stay": "stay-updated/index.html", "stay_es": "es/stay-updated/index.html",
         "contribute": "contribute/index.html", "contribute_es": "es/contribute/index.html",
         "tracker": "tracker/index.html", "bulletin": "bulletin/index.html", "bulletin_es": "es/bulletin/index.html",
         "read": "read/index.html", "read_es": "es/read/index.html", "published": "published/index.html",
         "ig": "instagram/index.html", "ig_es": "es/instagram/index.html", "photos": "photos/index.html",
         "listen": "listen/index.html", "access": "accessibility/index.html"}


def read(*parts: str) -> str:
    return (ROOT.joinpath(*parts)).read_text(encoding="utf-8")


def fresh() -> bool:
    files = [SITE / p for p in PAGES.values()]
    if not all(f.exists() for f in files):
        return False
    built = min(f.stat().st_mtime for f in files)
    return all(built >= s.stat().st_mtime for s in SOURCES)


def data(name: str) -> dict:
    return json.loads(read("data", "site", name))


def soup(html: str):
    from bs4 import BeautifulSoup                      # (requirements.txt; only these checks need it)
    return BeautifulSoup(html, "lxml")


@needs_build(fresh(), "no fresh build (npx @11ty/eleventy) to check")
class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = {k: (SITE / p).read_text(encoding="utf-8") for k, p in PAGES.items()}
        cls.soup = {k: soup(v) for k, v in cls.html.items()}
        # the build's path prefix ("/aagrapevine" of a GitHub Pages project build — CI's, else ""), from a canonical
        canon = cls.soup["stay"].select_one('link[rel="canonical"]')["href"]
        cls.prefix = re.sub(r"^https?://[^/]+", "", canon)[: -len("/stay-updated/")]

    # ---------------------------------------------------------------- screens-6
    def test_the_speakers_and_show_labels_wrap(self):
        rows = self.soup["meetings"].select("li.cm-date-row")
        self.assertTrue(rows, "the committee meeting's next dates")
        lines = [s for r in rows for s in r.select("span.min-w-0") if "flex-1" not in (s.get("class") or [])]
        for s in lines:
            self.assertNotIn("truncate", s.get("class") or [], s.get_text(strip=True))
        for p in self.soup["home_es"].select(".home-more-eps p.uppercase"):
            self.assertNotIn("truncate", p.get("class") or [], p.get_text(strip=True))

    # ---------------------------------------------------------------- perf-2
    def test_the_first_shop_banner_loads_first(self):
        for k in ("shop", "shop_es"):
            imgs = self.soup[k].select(".shop-offer-art img")
            if not imgs:
                continue                                   # (no store offer with a banner in the day's build)
            visible = [i for i in imgs if not i.find_parent(attrs={"hidden": True})]
            eager = [i for i in imgs if i.get("loading") == "eager"]
            self.assertEqual(len(eager), 1 if visible else 0, k)
            if visible:
                self.assertIs(eager[0], visible[0], "the first banner the page shows")
                self.assertEqual(eager[0].get("fetchpriority"), "high")
            for i in imgs:
                if i is not (eager[0] if eager else None):
                    self.assertEqual(i.get("loading"), "lazy")
                    self.assertIsNone(i.get("fetchpriority"))

    # ---------------------------------------------------------------- perf-3 (Shop and Share your story)
    def _cv(self, key: str, cls: str, all_cls: str, first_id: str, ids: list[str], never: list[str]):
        html = self.html[key]
        s = self.soup[key]
        tagged = [el.get("id") or "" for el in s.select("main ." + cls)]
        for i in ids:
            self.assertIn(i, tagged, f"{key}: #{i} is drawn as it is reached")
        for i in never:
            el = s.find(id=i)
            if el is not None:
                self.assertNotIn(cls, el.get("class") or [], f"{key}: #{i} is never skipped")
        # the page's own script, before the first such section: an address with #… draws them all for the landing
        script = f'document.documentElement.classList.add("{all_cls}")'
        self.assertIn(script, html)
        self.assertLess(html.index(script), html.index(f'id="{first_id}"'))

    def test_the_long_pages_draw_their_sections_as_they_are_reached(self):
        for k in ("shop", "shop_es"):
            self._cv(k, "shop-cv", "shop-cv-all", "botm",
                     ["botm", "books", "magazines", "subscriptions", "specialty", "carry", "group"], ["offers"])
        for k in ("contribute", "contribute_es"):
            self._cv(k, "ct-cv", "ct-cv-all", "what",
                     ["what", "submit", "record", "deadlines", "tips", "workshop", "faq"], ["next-deadlines", "why"])
        shop = read("src", "assets", "css", "areas", "shop.css")
        self.assertIn(".shop-cv { content-visibility: auto; }", shop)
        self.assertIn(".shop-cv-all .shop-cv { content-visibility: visible; }", shop)
        self.assertIn("@media print { .shop-cv { content-visibility: visible; } }", shop)
        for name in ("botm", "books", "mags", "subs", "special", "carry", "group", "band"):
            self.assertRegex(shop, r"\.shop-cv-%s \{ contain-intrinsic-block-size: auto [\d.]+rem; \}" % name)
        rd = read("src", "assets", "css", "areas", "read.css")
        self.assertIn(".ct-cv { content-visibility: auto; }", rd)
        self.assertIn(".ct-cv-all .ct-cv { content-visibility: visible; }", rd)
        self.assertIn(".ct-cv:has(.cm-menu[open]) { content-visibility: visible; }", rd)
        self.assertIn("@media print { .ct-cv { content-visibility: visible; } }", rd)
        js = read("src", "assets", "js", "shop.js")
        self.assertIn('var CV_ALL = "shop-cv-all";', js)
        self.assertIn("cvJump(target);", js, "a banner that leaves draws the sections before it scrolls")
        self.assertIn('var ALL = "ct-cv-all"', read("src", "assets", "js", "read.js"))

    # ---------------------------------------------------------------- uiux-15
    def test_the_books_fold_in_whole_rows(self):
        books = [b for b in data("shop.json").get("books") or [] if b.get("url")]
        for k in ("shop", "shop_es"):
            for g in self.soup[k].select("#books .shop-books-pub"):
                n = len(g.select("li.shop-bk"))
                self.assertEqual(g.has_attr("data-fold"), n > 8, f"{k} {g.get('data-pub')}: {n} titles")
                self.assertEqual(bool(g.select(".shop-books-more")), n > 8)
        if not books:
            self.skipTest("no books in the build's shop.json")
        css = read("src", "assets", "css", "areas", "shop.css")
        rule = '.shop-books[data-folding][data-kind="all"] .shop-books-pub[data-fold]:not([data-open]) .shop-bk:nth-child(n + %d) { display: none; }'
        for q, n in (("39.5rem <= width < 53rem", 7), ("66.5rem <= width < 80rem", 6), ("80rem <= width < 93.5rem", 7),
                     ("93.5rem <= width < 107rem", 8)):
            self.assertIn("@container shop-books (%s) { %s }" % (q, rule % n), css)

    # ---------------------------------------------------------------- uiux-8
    def test_no_hero_button_repeats_the_page_nav(self):
        for k in ("stay", "stay_es", "shop", "shop_es"):
            s = self.soup[k]
            hero = [a["href"] for a in s.select(".hero-actions a")]
            nav = [a["href"] for a in s.select(".page-nav a")]
            self.assertTrue(hero and nav, k)
            self.assertFalse(set(hero) & set(nav), f"{k}: {hero} / {nav}")
        pre = {"stay": self.prefix, "stay_es": self.prefix + "/es"}
        for k, p in pre.items():
            self.assertEqual([a["href"] for a in self.soup[k].select(".hero-actions a")],
                             [p + "/digest/", p + "/events/#subscribe"])
        self.assertEqual([a["href"].split("/")[2] for a in self.soup["shop"].select(".hero-actions a")],
                         ["www.aagrapevine.org", "www.aalavina.org"], "the page language's magazine first")
        self.assertEqual([a["href"].split("/")[2] for a in self.soup["shop_es"].select(".hero-actions a")],
                         ["www.aalavina.org", "www.aagrapevine.org"])

    # ---------------------------------------------------------------- uiux-3
    def test_the_tracker_keeps_its_room_while_it_starts(self):
        s = self.soup["tracker"]
        card = s.select_one("section#app .xp-app")
        self.assertIn("is-wait", card.get("class"))
        self.assertEqual(card.get(":class"), "{ 'is-wait': !ready && !broken }")
        facts = s.select_one("dl.xp-aside-facts")
        box = facts.parent
        self.assertTrue(box.has_attr("data-js-only"))
        self.assertIsNone(box.get("x-cloak"))
        self.assertEqual(box.get("x-show"), "!broken")
        self.assertEqual([dd.get_text(strip=True) for dd in facts.select("dd")], ["—", "—", "—"])
        css = read("src", "assets", "css", "areas", "expenses.css")
        for rule in (":root.js .xp-app.is-wait { min-height: 39rem; }",
                     "@media (width >= 40rem) { :root.js .xp-app.is-wait { min-height: 34rem; } }",
                     "@media (width >= 64rem) { :root.js .xp-app.is-wait { min-height: 30rem; } }"):
            self.assertIn(rule, css)

    # ---------------------------------------------------------------- uiux-7
    def test_the_bulletin_lists_its_posts_and_the_area_emails_first(self):
        for k in ("bulletin", "bulletin_es"):
            s = self.soup[k]
            posts = [a.get("id") for a in s.select("ol.cm-ann-list article.cm-ann")]
            mail = s.find(id="area-emails") is not None
            nav = s.select_one("nav.cm-ann-contents")
            if len(posts) + (1 if mail else 0) < 2:
                self.assertIsNone(nav)
                continue
            self.assertIsNotNone(nav, k)
            self.assertIn("print:hidden", nav.get("class"))
            # it goes once fewer than two of its items are shown (posts that end: GV.expire hides their item)
            self.assertIn("[&:not(:has(li:not([hidden])~li:not([hidden])))]:hidden", nav.get("class"))
            # every title after a 16px column: the pin, a blank of its width, the envelope
            for a in nav.select("a"):
                lead = a.find("span", recursive=False)
                self.assertTrue(lead is not None and ("size-4" in (lead.get("class") or []) or lead.find("svg") is not None),
                                a.get_text(strip=True))
            hrefs = [a["href"] for a in nav.select("a")]
            self.assertEqual(hrefs, ["#" + p for p in posts] + (["#area-emails"] if mail else []))
            html = self.html[k]
            self.assertLess(html.index('class="cm-ann-contents'), html.index('class="cm-ann-list'))

    # ---------------------------------------------------------------- uiux-12
    def test_the_earlier_issues_show_the_drive_cover(self):
        covers = {}
        for it in data("drive.json").get("items") or []:
            c = (it.get("extra") or {}).get("cover") or {}
            src = (it.get("extra") or {}).get("thumb_url") or it.get("image") or ""
            if c.get("pub") and c.get("key") and it.get("status") != "gone" and src.startswith("https://"):
                covers[f'{c["pub"]}:{c["key"]}'] = src
        if not covers:
            self.skipTest("no covers album in the build's drive.json")
        for k in ("read", "read_es"):
            # (the rows the page holds itself: not the "Load older issues" copy in its <template> — CI's lxml drops
            # template content anyway)
            rows = [r for r in self.soup[k].select("details.read-past") if r.find_parent("template") is None]
            self.assertTrue(rows)
            for r in rows:
                img = r.select_one("summary img.read-mini-cover")
                if img is not None:
                    if "googleusercontent" in img["src"]:
                        self.assertTrue(img["src"].endswith("=w120"), img["src"])
                        self.assertEqual(img.get("referrerpolicy"), "no-referrer")
                    continue
                self.assertIsNotNone(r.select_one("summary .read-past-bar"))
        # the three Grapevine issues of the finding, while they are among the rows and the album has their covers
        for label, key in (("Grapevine September 2026", "gv:2026-09"), ("Grapevine August 2026", "gv:2026-08"),
                           ("Grapevine July 2026", "gv:2026-07")):
            for r in self.soup["read"].select("details.read-past"):
                if r.find_parent("template") is None and key in covers and r.select_one("summary").get_text(" ", strip=True).startswith(label):
                    self.assertIsNotNone(r.select_one("summary img.read-mini-cover"), label)

    # ---------------------------------------------------------------- scroll-1
    def test_a_jump_below_the_archive_is_at_once(self):
        js = read("src", "assets", "js", "published.js")
        self.assertIn('root.style.scrollBehavior = "auto";', js)
        self.assertIn("history.pushState(history.state, \"\", hash)", js)
        self.assertIn("if (target && below(target) && !moved) jump(target);", js)
        s = self.soup["published"]
        self.assertTrue(s.select("main a[href='#pw-how']") and s.find(id="pw-how"))
        self.assertTrue(s.select(".pw-arc-row"), "the archive rows above it")

    # ---------------------------------------------------------------- crawl-3 / content-4
    def test_instagram_cards_and_caption_languages(self):
        css = read("src", "assets", "css", "areas", "media.css")
        self.assertIn(".ig-card { content-visibility: auto; contain-intrinsic-block-size: auto 24rem; }", css)
        self.assertIn("@media print { .ig-card { content-visibility: visible; } }", css)

        def caps(k: str, acc: str) -> list:
            out = []
            for art in self.soup[k].select(f"#ig-{acc} article"):
                self.assertIn("ig-card", art.get("class"))
                p = art.select_one("div.flex-1 > p.line-clamp-3") or art.select_one(".ig-tile span.line-clamp-4")
                out.append((p.get_text(strip=True).strip("“”"), p.get("lang")) if p is not None else None)
            return out
        en_gv, es_gv = caps("ig", "gv"), caps("ig_es", "gv")
        en_lv, es_lv = caps("ig", "lv"), caps("ig_es", "lv")
        self.assertEqual(len(en_gv), len(es_gv))
        same = 0
        for (a, b) in zip(en_gv, es_gv):
            if a and b:
                self.assertIsNone(a[1], "an English caption on the English page")
                self.assertEqual(b[1], "en" if b[0] == a[0] else None, b[0][:60])
                same += b[0] == a[0]
        for (a, b) in zip(en_lv, es_lv):
            if a and b:
                self.assertIsNone(b[1], "a Spanish caption on the Spanish page")
                self.assertEqual(a[1], "es" if a[0] == b[0] else None, a[0][:60])
        # (the finding's caption: AA Grapevine's English price-increase post, untranslated on /es/)
        price = [b for b in es_gv if b and b[0].startswith("Important Update: 2027 Price Increase")]
        for b in price:
            self.assertEqual(b[1], "en")

    # ---------------------------------------------------------------- perf-9
    def test_the_cover_tiles_decode_off_the_main_thread(self):
        imgs = self.soup["photos"].select("main img")
        self.assertTrue(imgs)
        self.assertEqual([i.get("src") for i in imgs if i.get("decoding") != "async"], [])

    # ---------------------------------------------------------------- perf-10
    def test_listen_shows_the_small_covers(self):
        html = self.html["listen"]
        pairs = json.loads(re.search(r'<script type="application/json" id="media-art-sm">(.*?)</script>', html, re.S).group(1))
        small = {b: s for b, s in pairs}
        for b, s in pairs:
            self.assertEqual(s, b[:-5] + ".sm.webp")
            self.assertTrue((ROOT / "src" / s.lstrip("/")).exists(), s)
        s = self.soup["listen"]
        for img in s.select("li.ep-row .ep-art img[src], .show-card-art[src]"):
            self.assertNotIn(img["src"], small, "a cover shown at 100px or less: its 256px copy")
        big = s.select_one(".media-feature-art img")
        if big is not None and big.get("src") in small.values():
            self.fail("the 304px picture keeps the 480px file")
        js = read("src", "assets", "js", "media.js")
        self.assertIn("artSm: artSm,", js)
        listen = read("src", "pages", "listen.njk")
        self.assertNotRegex(listen, r'[:(]\s*art\((ep|alt|resumeEp)\)', "every small cover through artSm")

    # ---------------------------------------------------------------- content-3
    @staticmethod
    def theme_key(s: str) -> str:
        """contribute.njk themeKey: a name as its pieces ("|grapevine editorial|share your story|fun in sobriety|
        emotional sobriety|"), so a theme matches a flyer's name only as one whole piece."""
        s = re.sub(r"\s+(?:and|y|e|&|\+)\s+", "|", s.lower())
        s = re.sub(r"[^a-z0-9\u00c0-\u024f ]+", "|", s)
        s = re.sub(r" ?\|[ |]*", "|", re.sub(r"\s+", " ", s))
        return "|" + re.sub(r"^\|+|\|+$", "", s).strip() + "|"

    def test_no_flyer_for_a_closed_theme(self):
        # every dated theme whose deadline is over (the whole calendar — not the calendars' "recently closed" list, which
        # keeps only the last 3 per magazine: on Feb 2, 2027 Fun in Sobriety and Emotional Sobriety drop off that list)
        today = datetime.now(ZoneInfo("America/Chicago")).strftime("%Y-%m-%d")
        closed, open_ = set(), set()
        for it in data("editorial.json").get("items") or []:
            e = it.get("extra") or {}
            dl = str(e.get("deadline") or "")[:10]
            t = str(it.get("title") or "")
            if re.match(r"\d{4}-\d{2}-\d{2}$", dl) and t and e.get("evergreen") is not True:
                (open_ if dl >= today else closed).add(self.theme_key(t))
        stale = closed - open_
        label = json.loads(read("src", "_i18n", "read.json"))
        for k, lang in (("contribute", "en"), ("contribute_es", "es")):
            s = self.soup[k]
            words = {label["read.contrib.print_flyer"][lang], label["read.contrib.print_flyers"][lang]}
            for p in s.select("p"):
                head = p.select_one("span.font-semibold")
                if head is None or head.get_text(strip=True) not in words:
                    continue
                for a in p.select("a"):
                    name = self.theme_key(a.get_text(" ", strip=True))
                    for th in stale:
                        self.assertNotIn(th, name, f"{k}: a flyer for a closed theme: {name}")
        # the drive's flyer of the finding names two closed themes: it is not offered
        self.assertNotIn("Fun in Sobriety and Emotional Sobriety", self.html["contribute"])
        src = read("src", "pages", "contribute.njk")
        self.assertIn("{%- for it in db.editorial.items %}", src, "the closed themes come from the whole calendar")
        self.assertNotRegex(src, r"closedThemes[^\n]*\.past\b", "not from the 3 most recently closed")
        # whole pieces only: a short closed theme ("Nuevos") never hides a flyer that only shares a word with it
        k = self.theme_key
        self.assertIn(k("Fun in Sobriety"), k("Grapevine Editorial - Share your story - Fun in Sobriety and Emotional Sobriety"))
        self.assertIn(k("Emotional Sobriety"), k("Grapevine Editorial - Share your story - Fun in Sobriety and Emotional Sobriety"))
        self.assertIn(k("Sober Holidays!"), k("Share your story: Sober Holidays"))
        self.assertIn(k("What’s on Your Mind?"), k("Share your story - What's on your mind"))
        self.assertNotIn(k("Nuevos"), k("Comparte tu historia - Nuevos en la comunidad"))
        self.assertNotIn(k("Prisiones"), k("Comparte tu historia - Más allá de las prisiones"))

    # ---------------------------------------------------------------- screens-4 / screens-9
    def test_readable_lines_and_label_sizes(self):
        html = self.html["contribute"]
        tails = re.findall(r'<div class="cm-rec-tail"[^>]*>\s*<div class="min-w-0">\s*<p [^>]*>.*?</p>\s*<p class="([^"]*)"', html, re.S)
        self.assertEqual(len(tails), 2, "the two tails' words")
        for c in tails:
            self.assertIn("measure", c.split())
        for p in self.soup["access"].select(".ax-cc-text p"):
            self.assertIn("measure", p.get("class"))
        self.assertIn(".o101-pres-grid > :last-child:nth-child(odd) > :is(p, .o101-pres-facts) { max-width: 72ch; }",
                      read("src", "assets", "css", "areas", "orientation.css"))
        home = read("src", "assets", "css", "areas", "home.css")
        self.assertRegex(home, r"\.home-count-l \{[^}]*font-size: 0\.75rem;")
        shop = read("src", "assets", "css", "areas", "shop.css")
        self.assertRegex(shop, r"\.shop-sticker-w \{[^}]*font-size: 0\.6875rem;")



# ======================================================================================== round 50, second pass
# (Pass2Built reads the build; Pass2Scripts runs the pages' scripts and the media filters in Node.js — no build.)
PASS2_SOURCES = [ROOT / p for p in (
    "src/pages/gvr.njk", "src/pages/whats-new.njk", "src/pages/share.njk", "src/pages/watch.njk", "src/pages/digest.njk",
    "src/pages/monthly-month.njk", "src/_includes/macros/orientation.njk", "src/_i18n/read.json", "src/_i18n/community.json",
    "src/assets/css/areas/community.css", "src/assets/js/media.js", "src/assets/js/community.js", "src/assets/js/home.js",
    "eleventy/filters/media.js")]
PASS2_PAGES = {"gvr": "gvr/index.html", "gvr_es": "es/gvr/index.html", "wn": "whats-new/index.html",
               "share": "share/index.html", "listen_es": "es/listen/index.html", "watch": "watch/index.html",
               "home": "index.html", "orientation": "orientation/index.html", "orientation_es": "es/orientation/index.html",
               "meetings_es": "es/meetings/index.html", "digest": "digest/index.html"}


def pass2_fresh() -> bool:
    files = [SITE / p for p in list(PAGES.values()) + list(PASS2_PAGES.values())]
    if not all(f.exists() for f in files):
        return False
    built = min(f.stat().st_mtime for f in files)
    return all(built >= s.stat().st_mtime for s in SOURCES + PASS2_SOURCES)


def strings(name: str) -> dict:
    return json.loads(read("src", "_i18n", name))


def spoken(el) -> str:
    """An element's words as a screen reader takes them: its text without what aria-hidden leaves out."""
    from bs4 import NavigableString
    out = []
    for d in el.descendants:
        if isinstance(d, NavigableString) and not any(a.get("aria-hidden") == "true" for a in d.parents if hasattr(a, "get")):
            out.append(str(d))
    return re.sub(r"\s+", " ", "".join(out)).strip()


@needs_build(pass2_fresh(), "no fresh build (npx @11ty/eleventy) to check")
class Pass2Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = {k: (SITE / p).read_text(encoding="utf-8") for k, p in {**PAGES, **PASS2_PAGES}.items()}
        cls.soup = {k: soup(v) for k, v in cls.html.items()}

    # ---------------------------------------------------------------- content-8 (owner, 2026-12-14)
    def test_the_rlv_office_mail_names_la_vinas_registration(self):
        import yaml
        from urllib.parse import parse_qs, urlsplit
        to = yaml.safe_load(read("config", "site.yml"))["links"]["rlv_office_email"]
        want = {"gvr": "RLV registration / change (Registro / cambio de RLV)", "gvr_es": "Registro / cambio de RLV"}
        for k, subject in want.items():
            with self.subTest(page=k):
                rlv = [a["href"] for a in self.soup[k].select('a[href^="mailto:"]') if "RLV" in a["href"]]
                self.assertEqual(len(rlv), 1, rlv)
                u = urlsplit(rlv[0])
                self.assertEqual(u.path, to)
                self.assertEqual(parse_qs(u.query)["subject"], [subject], "the Manual del RLV's words, in both pages")

    # ---------------------------------------------------------------- a11y-12
    def test_the_trackers_email_field_says_what_it_is(self):
        html = self.html["tracker"]          # (inside an Alpine <template>: read as text, never soup.select)
        self.assertRegex(html, r'<input id="xp-p-email"[^>]*type="email"[^>]*autocomplete="email"')
        self.assertRegex(html, r'<input id="xp-p-name"[^>]*autocomplete="off"', "the name stays off: anonymity")

    # ---------------------------------------------------------------- a11y-7
    def test_language_badges_say_their_words(self):
        lang_words = {v[l] for d in (strings("common.json"), strings("library.json")) for k, v in d.items()
                      if re.fullmatch(r"(?:lang|library\.lang_title)\.(?:en|es|fr)", k) for l in ("en", "es")}
        found = 0
        # (this unit's badges: Home's upcoming events, the Shop's documents, Share your story's writer kit, /read/'s
        # issues — ui.langPill, the shared one, is the chrome unit's)
        where = {"home_es": ".ev-badge ~ .badge-muted[title]", "shop": ".badge-muted.shrink-0[title]", "shop_es": ".badge-muted.shrink-0[title]",
                 "contribute": "a[href] span.rounded-md[title]", "contribute_es": "a[href] span.rounded-md[title]",
                 "read": ".read-cover span.rounded-full[title]", "read_es": ".read-cover span.rounded-full[title]"}
        for k, sel in where.items():
            for el in self.soup[k].select(sel):
                if el.get("title") not in lang_words:
                    continue
                found += 1
                with self.subTest(page=k, badge=str(el)[:160]):
                    self.assertEqual(spoken(el), el["title"], "a screen reader hears the words, not the code")
        self.assertGreater(found, 3)
        # /read/'s magazine badge: "In Spanish" / "In English" — not the articles' "Originally in …" (the magazine is
        # no translation)
        subs = strings("read.json")
        for k, lang in (("read", "en"), ("read_es", "es")):
            badges = {el.get("data-pub") or "": (b["title"], spoken(b)) for el in self.soup[k].select("article.read-issue")
                      for b in el.select(".read-cover > p span.rounded-full[title]")}
            with self.subTest(page=k):
                self.assertEqual(badges, {"gv": (subs["read.subs.f_english"][lang],) * 2, "lv": (subs["read.subs.f_spanish"][lang],) * 2})
        # the badges Alpine draws (Listen's rows, Watch's cards): the code aria-hidden, the words for screen readers
        self.assertIn('<span class="uppercase" aria-hidden="true" x-text="ep.l"></span><span class="sr-only" x-text="langTitle(ep.l)"></span>',
                      self.html["listen"])
        self.assertIn('<span class="uppercase" aria-hidden="true" x-text="v.l"></span><span class="sr-only" x-text="langTitle(v.l)"></span>',
                      self.html["watch"])
        t = json.loads(re.search(r'<script type="application/json" id="media-i18n">(.*?)</script>', self.html["watch"], re.S).group(1))
        common = strings("common.json")
        self.assertEqual((t.get("en"), t.get("es")), (common["lang.en"]["en"], common["lang.es"]["en"]))

    # ---------------------------------------------------------------- a11y-14
    def test_controls_in_a_list_say_which_item_they_are_for(self):
        events = [spoken(a) for a in self.soup["wn"].select("a.cm-entry-link") if "/events/" in a.get("href", "")]
        dup = sorted({n for n in events if events.count(n) > 1})
        self.assertEqual(dup, [], "two event links of one name on What's New")
        copies = [spoken(b) for b in self.soup["share"].select("button[data-copy-from]")]
        self.assertEqual(len(copies), len(set(copies)), copies)
        self.assertTrue(copies and all(c.startswith("Copy: ") for c in copies), copies)
        for k in ("stay", "stay_es"):
            cal = [spoken(a) for a in self.soup[k].select('main a[href*="calendar.google.com"]')]
            self.assertEqual(len(cal), len(set(cal)), cal)
            self.assertTrue(cal and all(c.startswith("Google Calendar: ") for c in cal), cal)
        for k in ("ig", "ig_es"):
            show = strings("media.json")["media.ig_load_embed_aria"]["es" if k == "ig_es" else "en"]
            names = [b["aria-label"] for b in self.soup[k].select("button[aria-label]") if b["aria-label"].startswith(show)]
            self.assertTrue(names, k)
            self.assertGreaterEqual(len(set(names)), len(names) - 2, "each post's own (two of one minute may share one)")
            self.assertTrue(all(re.search(r"\d{1,2}:\d{2}", n) for n in names), names[:2])
        # Listen's "Show more" names its episode: the latest's (built) and each row's (Alpine)
        self.assertIn("""<span class="sr-only" x-text="': ' + (ep.t || '')"></span>""", self.html["listen_es"])
        for b in self.soup["listen_es"].select(".listen-feature button[aria-expanded]"):
            self.assertRegex(spoken(b), r"^Mostrar más: \S")

    # ---------------------------------------------------------------- finders-4
    def test_the_meetings_empty_state_points_to_any_aa_meeting(self):
        say = strings("committee.json")["committee.gvm.none_any"]
        for k, lang in (("meetings", "en"), ("meetings_es", "es")):
            with self.subTest(lang=lang):
                box = self.soup[k].select_one("section[x-data='cmGvMeetings()'] .empty-state.mt-8")
                ps = box.find_all("p")
                self.assertEqual(ps[0].get("x-text"), "shown === 0 ? $el.dataset.gvSay : ''", "the first line as before")
                self.assertEqual((ps[1].get("data-gv-say"), ps[1].get_text(strip=True)), (say[lang], ""), "its words only while true")
                links = {a["href"]: a.get("x-show") for a in box.select("a[href^='#']")}
                self.assertEqual(set(links), {"#new-to-aa", "#weekly-open"})
                self.assertIsNone(links["#new-to-aa"])
                if lang == "es":
                    self.assertIsNone(links["#weekly-open"], "/es/: La Viña's meeting always")
                else:
                    self.assertIn("espa", links["#weekly-open"], "a search in Spanish words")
                self.assertTrue(self.soup[k].select_one("#new-to-aa") and self.soup[k].select_one("#weekly-open"))

    # ---------------------------------------------------------------- finders-10
    def test_listen_and_read_without_javascript(self):
        for k in ("listen", "listen_es"):
            s = self.soup[k]
            with self.subTest(page=k):
                box = s.select_one('#episodes input[type="search"]').find_parent(class_="card")
                self.assertTrue(box.has_attr("data-js-only"), "the search, sort and chips need JavaScript")
                note = s.select("#episodes noscript")
                self.assertTrue(note and "JavaScript" in note[0].get_text(), "a line says so")
                # (its link opens a new tab and says so to a screen reader, as the page's other outside links do)
                ext = strings("common.json")["common.external"]["es" if k == "listen_es" else "en"]
                self.assertRegex(self.html[k], r'<noscript><p class="mb-4[^"]*">[^<]*JavaScript[^<]*<a [^>]*target="_blank"[^>]*>[^<]+'
                                 + re.escape(f'<span class="sr-only"> ({ext})</span></a>'))
                rows = s.select("ol.ep-list > li .ep-art")
                self.assertTrue(rows)
                for b in rows:
                    self.assertTrue(b.has_attr("disabled") and b.get(":disabled") == "false", "a row's play button: off until Alpine")
                ctrl = s.select_one(".listen-feature .media-play").find_parent("div")
                self.assertTrue(ctrl.has_attr("data-js-only"), "the player's own buttons")
                self.assertTrue(s.select_one(".listen-feature noscript"), "…and the <audio> player without JavaScript")
                more = s.select_one('#episodes button[x-show="hasMore"]')
                self.assertTrue(more is None or more.has_attr("data-js-only"))
        # (a row's cover, its button disabled without JavaScript, shows no play sign then)
        self.assertIn(":root:not(.js) .ep-art-overlay { display: none; }", read("src", "assets", "css", "areas", "media.css"))
        for k in ("read", "read_es"):
            chips = self.soup[k].select("main button.chip")
            if chips:
                self.assertTrue(chips[0].find_parent(attrs={"role": "group"}).has_attr("data-js-only"), k)

    # ---------------------------------------------------------------- print-5
    def test_the_chairs_address_prints(self):
        chair = self.soup["meetings"].select_one(".cm-chair")
        paper = [s for s in chair.select("span") if "print:inline" in (s.get("class") or [])]
        self.assertEqual(len(paper), 1)
        self.assertIn("hidden", paper[0]["class"], "on paper only")
        self.assertRegex(paper[0].get_text(strip=True), r"^[^@\s]+@[^@\s]+\.\w+$")
        self.assertIn(paper[0].get_text(strip=True), chair.select_one('a[href^="mailto:"]')["href"])

    # ---------------------------------------------------------------- a11y-6
    def test_the_gvr_link_rows_keep_their_targets_apart(self):
        for k in ("gvr", "gvr_es"):
            rows = [p for p in self.soup[k].select(".read-check-body p.flex") if p.select("a.tap-link")]
            self.assertTrue(rows, k)
            for p in rows:
                self.assertIn("gap-y-2", p["class"], p.get_text(" ", strip=True)[:60])

    # ---------------------------------------------------------------- ai-6 (call sites)
    def test_words_still_to_come_are_kept_out_of_snippets(self):
        from bs4 import NavigableString
        pages = ["shop", "shop_es", "orientation", "orientation_es"] + \
            [p.relative_to(SITE).as_posix() for p in sorted((SITE / "monthly").glob("20*/index.html"))]
        n = 0
        for k in pages:
            s = self.soup[k] if k in self.soup else soup((SITE / k).read_text(encoding="utf-8"))
            for part in s.select("[data-gv-from][hidden]"):
                for t in part.descendants:
                    if not isinstance(t, NavigableString) or not re.search(r"\d", t):
                        continue
                    n += 1
                    holders = [part] + [a for a in t.parents if a is not part and part in a.parents]
                    with self.subTest(page=k, text=str(t).strip()[:60]):
                        self.assertTrue(any(h.name in ("span", "div", "section") and h.has_attr("data-nosnippet") for h in holders),
                                        "a span, div or section with data-nosnippet holds it (Google honours it there only)")
        if not n:
            self.skipTest("nothing still to come in the day's build (the 2027 prices are in effect)")

    # ---------------------------------------------------------------- uiux-11
    def test_small_labels_are_12px(self):
        css = {n: read("src", "assets", "css", "areas", n + ".css") for n in ("home", "orientation", "shop", "community", "media")}
        for sheet, rule in (("home", ".home-meet-eyebrow"), ("home", ".home-gvm-pill"), ("home", ".home-datetile-month"),
                            ("home", ".home-datetile-wd"), ("orientation", ".o101-pres-facts dt"), ("orientation", ".o101-pres-print-label"),
                            ("shop", ".shop-seg-legend"), ("shop", ".ctm-btn-tag"), ("shop", ".shop-table thead th"),
                            ("community", ".cm-wn-count")):
            with self.subTest(rule=rule):
                body = re.search(r"(?m)^" + re.escape(rule) + r" \{([^}]*)\}", css[sheet]).group(1)
                self.assertRegex(body, r"font-size: 0\.75rem")
        self.assertRegex(css["media"], r"\.vid-dur \{\s*@apply [^;]*\btext-xs\b")
        for k in ("home", "home_es"):
            for p in self.soup[k].select("main p, main span"):
                small = [c for c in p.get("class") or [] if re.fullmatch(r"text-\[0\.(?:[0-6]\d*|7[0-4]?\d*)rem\]", c)]
                self.assertEqual(small, [], f"{k}: {p.get('class')}")

    def test_the_last_small_labels_are_12px(self):
        # (the integration pass: the labels under 12px the units' plans left — /read/'s stats, section names, issue
        # badge, table-of-contents heads and subscriber badges; /contribute/'s countdown units, deadline months and
        # writer-kit badges; the digest's month box; /documents/' and /events/' Drive path; /events/' naming guide
        # head and calendar tag; the bulletin's "On this page"; the digest's copy-ready texts; the expense tracker's
        # counts, format pills and report labels)
        small = re.compile(r"text-\[0\.(?:[0-6]\d*|7[0-4]?\d*)rem\]")
        css = {n: read("src", "assets", "css", "areas", n + ".css") for n in ("read", "committee", "community", "expenses")}
        for sheet, rule in (("read", ".read-toc-head"), ("read", ".read-sub-badge"), ("committee", ".cm-path"),
                            ("committee", ".cm-naming-head"), ("committee", ".cm-ann-toc-h"), ("committee", ".cm-cal-tag"),
                            ("community", ".cm-pre"), ("expenses", ".xp-tab-n"), ("expenses", ".xp-chip-n"), ("expenses", ".xp-fmt"),
                            ("expenses", ".xp-doc-site"), ("expenses", ".xp-doc-meta dt")):
            with self.subTest(rule=rule):
                body = re.search(r"(?m)^\s*" + re.escape(rule) + r" \{([^}]*)\}", css[sheet]).group(1)
                self.assertRegex(body, r"font-size: 0\.75rem")
        for k in ("read", "read_es"):
            with self.subTest(page=k):
                labels = self.soup[k].select(".read-issue dt") + self.soup[k].select(".read-cover p > span.rounded-full")
                self.assertTrue(labels)
                sections = [s for s in self.soup[k].select(".read-article a > span.uppercase")]
                for el in labels + sections:
                    self.assertIn("text-xs", el["class"], el)
                    self.assertEqual([c for c in el["class"] if small.fullmatch(c)], [], el)
        for k in ("contribute", "contribute_es"):
            with self.subTest(page=k):
                units = self.soup[k].select("[data-days-unit]")
                months = [s for s in self.soup[k].select(".read-deadline-row > .read-num > span:first-child") if s.get_text(strip=True)]
                self.assertTrue(units and months)
                for el in units + months:
                    self.assertIn("text-xs", el["class"], el)
        boxes = self.soup["digest"].select(".cm-datebox > span:first-child")
        for el in boxes:
            one = "–" not in el.get_text()
            self.assertIn("text-xs" if one else "text-[0.55rem]", el["class"], el)

    # ---------------------------------------------------------------- a11y-10
    def test_home_countdown_drops_its_seconds_with_reduced_motion(self):
        css = read("src", "assets", "css", "areas", "home.css")
        self.assertIn(':root[data-motion="reduce"] .home-meet-count > .home-count:nth-child(4) { display: none; }', css)
        # (the three columns only as strong as .home-meet-count: home.css comes after main.css, and access.css's
        # two-to-a-row at 130/150 % on a phone must win — a hole beside the hours otherwise)
        self.assertIn(':where(:root[data-motion="reduce"]) .home-meet-count { grid-template-columns: repeat(3, minmax(0, 1fr)); }', css)
        self.assertNotRegex(css, r'(?m)^:root\[data-motion="reduce"\] \.home-meet-count \{')
        self.assertRegex(css, r"@media \(prefers-reduced-motion: reduce\) \{\s*\.home-meet-count \{ grid-template-columns: repeat\(3")
        for k in ("home", "home_es"):
            tiles = self.soup[k].select(".home-meet-count")
            self.assertTrue(tiles)
            for g in tiles:
                self.assertEqual([c.select_one(".home-count-n").get("x-text") for c in g.select(".home-count")],
                                 ["pad(d)", "pad(h)", "pad(m)", "pad(s)"], "the seconds are the fourth tile")

    # ---------------------------------------------------------------- content-15
    def test_the_digest_counts_its_archive_covers_apart(self):
        tpl = read("src", "pages", "digest.njk")
        self.assertIn("{% if not md.total and not (md.archive and md.archive.cover) and not W.total %}", tpl)
        self.assertIn('("community.digest.archive_covers_one" if arc == 1 else "community.digest.archive_covers")', tpl)
        page = self.html["digest"]
        quiet = strings("community.json")["community.digest.quiet_title"]["en"]
        line = strings("community.json")["community.digest.archive_covers"]["en"].split("{n}")[0]
        self.assertFalse(quiet in page and line in page, "a month with archive covers is not a quiet one")
        # on paper the line may go to the next sheet: the intro's sentence keeps the first one with the masthead (an
        # unbreakable intro four lines taller left sheet 1 with the masthead alone — test_r46_digest OtherBrowsers)
        css = read("src", "assets", "css", "areas", "community.css")
        self.assertIn(".cm-page-digest .cm-dg-intro:has(> .cm-dg-arc) { break-inside: auto; }", css)
        self.assertIn(".cm-page-digest .cm-dg-intro:has(> .cm-dg-arc) > p { break-inside: avoid; }", css)
        arc = [q for q in self.soup["digest"].select(".cm-dg-intro > p") if line in q.get_text()]
        self.assertTrue(all("cm-dg-arc" in q["class"] for q in arc), arc)


PASS2_JS = r"""
function mediaPage(url, initial, rootAttrs, globals) {
  const json = (id, o) => '<script type="application/json" id="' + id + '">' + JSON.stringify(o) + '</script>';
  const attrs = Object.entries(rootAttrs || {}).map(([k, v]) => " " + k + '="' + v + '"').join("");
  const p = page({ url, globals: globals || {}, html: json("media-initial", initial) + json("media-i18n", { showing: "Showing {n} of {total}" }) +
                   '<div id="root"' + attrs + '></div>', scripts: ["src/assets/js/media.js"] });
  const made = {}, stores = {}, watchers = {};
  p.win.Alpine = { data: (n, f) => { made[n] = f; }, store: (n, v) => (v ? (stores[n] = v) : stores[n]) };
  p.doc.dispatchEvent(new p.win.Event("alpine:init"));
  if (stores.audio) stores.audio.init();
  const make = (name) => {
    const c = made[name]();
    Object.assign(c, { $el: p.$("#root"), $refs: {}, $store: { audio: stores.audio },
                       $watch: (k, fn) => { (watchers[k] = watchers[k] || []).push(fn); }, $nextTick: (fn) => fn() });
    c.init();
    return c;
  };
  const fire = (k) => (watchers[k] || []).forEach((fn) => fn());
  return { p, make, fire, where: () => p.win.location.search };
}
"""

PASS2_RUN = r"""
const res = {};
// ---- finders-2: Listen's search (queryTerms: season / episode words; a plural's singular; the original title)
const shows = { gv: { name: "AA Grapevine's Podcast", short: "Podcast", i: null } };
const L = "https://example.test/aagrapevine/listen/";
const listen = mediaPage(L, { shows, latest: {}, items: input.eps }, { "data-index": "", "data-total": String(input.eps.length), "data-mixed": "true", "data-share-base": L });
const lc = listen.make("podcastPage");
res.search = {};
for (const q of ["season 2", "temporada 2", "T2", "s1", "s2e5", "episode 1", "holidays", "stories", "reuniones", "serenity in calamity", "news", "season", "holiday cheer"]) {
  lc.q = q; res.search[q] = lc.filtered.map((e) => e.id);
}
// ---- finders-5: the search, the language and the order in the address
const opened = mediaPage(L + "?q=holidays&lang=es&sort=old#episodes", { shows, latest: {}, items: input.eps },
                         { "data-index": "", "data-total": "7", "data-mixed": "true", "data-share-base": L });
const oc = opened.make("podcastPage");
res.read = [oc.q, oc.elang, oc.sort, opened.where(), opened.p.win.location.hash];
oc.q = "hope"; opened.fire("q");
res.typing = opened.where();
await opened.p.tick(500);
res.typed = opened.where();
oc.elang = ""; opened.fire("elang"); oc.sort = "new"; opened.fire("sort");
res.cleared = opened.where();
oc.linkEp = "pod:gv:e03"; oc.q = "zz"; oc.syncUrl();
res.waiting = opened.where();
const mono = mediaPage(L + "?lang=es", { shows, latest: {}, items: input.eps }, { "data-index": "", "data-total": "7", "data-mixed": "false", "data-share-base": L });
res.mono = mono.make("podcastPage").elang;
// ---- finders-6: Watch finds a playlist by its name in either language (the index's pa)
const W = "https://example.test/aagrapevine/watch/";
const vids = { playlists: ["American Sign Language", "Sober Women"], pa: ["Lengua de señas americana (ASL)", ""], plIds: ["PLaaaaaaaaaaaaaa", "PLbbbbbbbbbbbbbb"],
               items: [{ id: "v1aaaaaaaaa", t: "Step one", p: [0], c: "gv", k: "video" }, { id: "v2aaaaaaaaa", t: "Step two", p: [1], c: "gv", k: "video" }] };
const wc = mediaPage(W, vids, { "data-index": "", "data-total": "2" }).make("videoPage");
res.watch = {};
for (const q of ["ASL", "lengua de señas", "american sign", "sober"]) { wc.q = q; res.watch[q] = wc.filtered.map((v) => v.id); }
// ---- finders-7: What's New says what it shows
const wnHtml = '<div id="wn" data-showing="Showing {n} updates" data-showing-one="Showing 1 update" data-showing-of="Showing {shown} of {n} updates">' +
  input.days.map((d) => '<ol><li class="cm-day" data-day="' + d.ymd + '" data-counts=\'' + JSON.stringify(d.counts) + '\' data-total="' + d.entries.length +
    '" data-icounts=\'' + JSON.stringify(d.icounts) + '\' data-itotal="' + d.itotal + '"><ul>' +
    d.entries.map((e, i) => '<li class="cm-entry" data-kind="' + e.k + '" data-rank="' + e.rk + '" data-rank-all="' + i + '"' + (e.n ? ' data-items="' + e.n + '"' : '') + '></li>').join("") +
    '</ul></li></ol>').join("") + '</div>';
const wp = page({ html: wnHtml, scripts: ["src/assets/js/community.js"] });
const wmade = {};
wp.win.Alpine = { data: (n, f) => { wmade[n] = f; } };
wp.doc.dispatchEvent(new wp.win.Event("alpine:init"));
const w = wmade.whatsNew({ cap: 6, days: 2 });
Object.assign(w, { $el: wp.$("#wn"), $root: wp.$("#wn"), $nextTick: () => {}, $watch: () => {} });
w.init();
res.wn = [w.status];
w.showOlder(); res.wn.push(w.status);
w.openDay("2026-12-13"); res.wn.push(w.status);
w.setFilter("drive"); res.wn.push(w.status);
w.setFilter(""); res.wn.push(w.status);
// ---- a11y-10: Home's countdown with motion reduced
const hp = (calm) => {
  const q = page({ html: '<div id="m"></div>', scripts: ["src/assets/js/home.js"], globals: { GV: { reducedMotion: () => calm } } });
  q.$("#m").setAttribute("data-start", new q.win.Date(q.win.Date.now() + 90500).toISOString());   // (the page's own clock)
  const made = {};
  q.win.Alpine = { data: (n, f) => { made[n] = f; } };
  q.doc.dispatchEvent(new q.win.Event("alpine:init"));
  const c = made.homeMeeting();
  Object.assign(c, { $el: q.$("#m"), $root: q.$("#m"), $refs: {} });
  c.init();
  return { q, c };
};
for (const calm of [false, true]) {
  const { q, c } = hp(calm);
  const first = [c.m, c.s];
  await q.tick(3000);
  res["home_" + calm] = [first, [c.m, c.s]];
}
out(res);
"""


def listen_ep(i: int, t: str, se: int | None = None, ep: int | None = None, **kw) -> dict:
    return {"id": f"pod:gv:e{i:02d}", "t": t, "s": "", "d": f"2026-09-{i:02d}", "du": 1800, "se": se, "ep": ep,
            "a": f"https://episodes.example.test/e{i:02d}.mp3", "sh": "gv", "l": "en", **kw}


LISTEN_EPS = [listen_ep(1, "Holiday cheer", 2, 1), listen_ep(2, "Sober holidays", 11, 3), listen_ep(3, "Stories of hope", 1, 12),
              listen_ep(4, "Serenidad en la calamidad", 2, 5, o="Serenity in Calamity"), listen_ep(5, "Reunión de fin de año", 3, 1),
              listen_ep(6, "News from the office", 4, 1), listen_ep(7, "A new beginning", 4, 2)]
WN_DAYS = [
    {"ymd": "2026-12-13", "counts": {"article": 1, "post": 7}, "icounts": {"article": 5, "post": 7}, "itotal": 12,
     "entries": [{"k": "article", "rk": 0, "n": 5}] + [{"k": "post", "rk": i} for i in range(7)]},
    {"ymd": "2026-12-12", "counts": {"post": 2}, "icounts": {"post": 2}, "itotal": 2, "entries": [{"k": "post", "rk": i} for i in range(2)]},
    {"ymd": "2026-12-10", "counts": {"drive": 1}, "icounts": {"drive": 1}, "itotal": 1, "entries": [{"k": "drive", "rk": 0}]}]


class Pass2Scripts(unittest.TestCase):
    """The pages' scripts in Node.js (tests/fakedom.js: no layout) and the media filters."""
    r: dict | None = None

    def setUp(self):
        if Pass2Scripts.r is None:
            from fakedom import PAGE_JS
            from nodejs import run_js
            Pass2Scripts.r = run_js(self, PAGE_JS + PASS2_JS + PASS2_RUN, data={"eps": LISTEN_EPS, "days": WN_DAYS}, needs_modules=False)

    # ---------------------------------------------------------------- finders-2
    def test_listen_reads_seasons_episodes_and_plurals(self):
        s = self.r["search"]
        two = ["pod:gv:e01", "pod:gv:e04"]
        self.assertEqual((s["season 2"], s["temporada 2"], s["T2"]), (two, two, two), "season 2 is Season 2 (it found one Season 5 episode)")
        self.assertEqual(s["s1"], ["pod:gv:e03"], "s1 is never season 11")
        self.assertEqual(s["s2e5"], ["pod:gv:e04"])
        self.assertEqual(s["episode 1"], ["pod:gv:e01", "pod:gv:e05", "pod:gv:e06"])
        self.assertEqual(s["holidays"], ["pod:gv:e01", "pod:gv:e02"], "holidays finds holiday")
        self.assertEqual(s["stories"], ["pod:gv:e03"])
        self.assertEqual(s["reuniones"], ["pod:gv:e05"], "reuniones finds reunión")
        self.assertEqual(s["news"], ["pod:gv:e06"], "never news → new")
        self.assertEqual(s["serenity in calamity"], ["pod:gv:e04"], "the title its show published (finders-6)")
        self.assertEqual(s["holiday cheer"], ["pod:gv:e01"])
        self.assertEqual(s["season"], [], "a word alone is found in the words, as before")

    # ---------------------------------------------------------------- finders-5
    def test_listen_keeps_its_search_in_the_address(self):
        self.assertEqual(self.r["read"], ["holidays", "es", "old", "?q=holidays&lang=es&sort=old", "#episodes"])
        self.assertEqual(self.r["typing"], "?q=holidays&lang=es&sort=old", "a moment after the last key")
        self.assertEqual(self.r["typed"], "?q=hope&lang=es&sort=old")
        self.assertEqual(self.r["cleared"], "?q=hope")
        self.assertEqual(self.r["waiting"], "?q=hope&ep=pod:gv:e03", "while a shared episode waits, the search stays out")
        self.assertEqual(self.r["mono"], "", "no language filter where the list has one language")

    # ---------------------------------------------------------------- finders-6 (the page's side)
    def test_watch_finds_a_playlist_by_either_name(self):
        w = self.r["watch"]
        self.assertEqual((w["ASL"], w["lengua de señas"], w["american sign"]), (["v1aaaaaaaaa"],) * 3)
        self.assertEqual(w["sober"], ["v2aaaaaaaaa"])

    # ---------------------------------------------------------------- finders-7
    def test_whats_new_says_how_many_it_shows(self):
        # (back to every kind: the older days fold away again; the day opened stays open — 12 + 2)
        self.assertEqual(self.r["wn"], ["Showing 12 of 15 updates", "Showing 13 of 15 updates", "Showing 15 updates",
                                        "Showing 1 update", "Showing 14 of 15 updates"])

    # ---------------------------------------------------------------- a11y-10
    def test_homes_countdown_moves_once_a_minute_with_reduced_motion(self):
        moving, calm = self.r["home_false"], self.r["home_true"]
        self.assertEqual(moving[0], [1, 30])
        self.assertEqual(moving[1], [1, 27], "every second")
        self.assertEqual(calm, [[1, 0], [1, 0]], "the seconds stay put (their tile is hidden)")

    # ---------------------------------------------------------------- finders-6 (the filters' side)
    def test_the_indexes_carry_both_names_and_the_original_title(self):
        from nodejs import run_js
        from test_r12_u1_listen import VIDEOS
        item = {"id": "pod:gv:x1", "kind": "episode", "title": "Serenity in Calamity", "lang": "en", "status": "ok", "machine": ["es"],
                "date": "2026-10-01T12:00:00Z", "category": "gv",
                "i18n": {"title": {"en": "Serenity in Calamity", "es": "Serenidad en la calamidad"}},
                "extra": {"show": "gv", "show_name": "AA Grapevine's Podcast", "audio_url": "https://x.test/a.mp3"}}
        r = run_js(self, r"""
          const vids = filters.mediaItems(input.videos, "videos");
          const idx = (lang) => JSON.parse(filters.mediaIndexJson({ videos: input.videos }, "videos", lang));
          const eps = filters.mediaItems({ items: [input.ep] }, "episodes");
          const one = (lang) => JSON.parse(filters.mediaInitialJson(eps, "episodes", lang, filters.mediaShowList({ items: [input.ep] }, [], eps, lang))).items[0];
          const init = JSON.parse(filters.mediaInitialJson(vids, "videos", "en", filters.mediaPlaylists(input.videos, vids, "en")));
          out({ en: idx("en"), es: idx("es"), epEs: one("es"), epEn: one("en"), init: { playlists: init.playlists, pa: init.pa } });""",
                   data={"videos": VIDEOS, "ep": item})
        for lang, other in (("en", "Amor y servicio"), ("es", "Love and Service")):
            with self.subTest(lang=lang):
                d = r[lang]
                self.assertEqual(len(d["pa"]), len(d["playlists"]))
                i = next(i for i, t in enumerate(d["playlists"]) if t.lower() in ("love and service", "amor y servicio"))
                self.assertEqual(d["pa"][i], other, "the other language's title")
                self.assertTrue(all(a == "" for j, a in enumerate(d["pa"]) if j != i), "the same in both: none")
        self.assertEqual(r["init"]["pa"][r["init"]["playlists"].index("Love and Service")], "Amor y servicio")
        self.assertEqual((r["epEs"]["t"], r["epEs"]["o"]), ("Serenidad en la calamidad", "Serenity in Calamity"))
        self.assertNotIn("o", r["epEn"], "nothing extra where the row shows the title as published")


if __name__ == "__main__":
    unittest.main()
