"""scripts/sync/articles.py over saved pages — the magazines' current issue, archive and story pages →
data/raw/articles.json. (The archive walk's own rules are in tests/test_spotlight.py.)

Saved pages in tests/fixtures/articles/ (offline — nothing here goes to the network), shaped like the live pages from
the selectors the module reads; titles, bylines and teasers are made up, and no story text is in them:
  gv_magazine.html / lv_revista.html     the current issue: header (label, theme, blurb, cover, the issue's address
                                         behind the log-in link), teaser cards, the "In Every Issue" box, links that
                                         are not this issue's stories
  gv_archive.html / lv_archivo.html      one archive page each (the last: no "Next")
  gv_article_paywall.html, gv_article_exclusive.html, lv_article.html
                                         story pages: a paywalled one, a free "Online Exclusive", La Viña's
Saved from the live sites on October 16, 2026 and trimmed (their markup and pictures as published, the letters'
opening paragraphs and the stories' titles and teasers replaced):
  lv_revista_nov_dic.html                La Viña's hub the day November / December 2026 went up (a hero banner, no cover)
  lv_carta_bienvenida.html, gv_letter_editor.html
                                         the two editors' letters — the only pages with the portrait front cover
Saved from the live site on December 13, 2026 and trimmed (round 49; the stories' titles, addresses, bylines and
subtitles made up):
  lv_archivo_enero_febrero_2027.html     La Viña's archive page 0 listing January / February 2027 before it was out:
                                         glued addresses (/revista/enerofebrero-2027/…), NO issue label on the issue line
                                         (" |  Nuevos"), the accented card class "node--type-artículo"
Run:  python -m unittest tests.test_articles_pages -v   (CI: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
import time
import unittest
from argparse import Namespace
from io import BytesIO
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.sync import articles as AR  # noqa: E402
from scripts.sync import common  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "articles"
GV, LV = "https://www.aagrapevine.org", "https://www.aalavina.org"
QUIET = f"{GV}/magazine/2026/oct/quiet-morning"
FRIEND = f"{GV}/magazine/2026/sep/old-friend"
CAFE = f"{LV}/revista/septiembre-octubre-2026/el-cafe-de-las-siete"


def page(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


class Hubs(unittest.TestCase):
    def test_grapevine_current_issue(self):
        issue, cards = AR.parse_hub(page("gv_magazine.html"), f"{GV}/magazine", "gv")
        self.assertEqual(issue, {
            "label": "October 2026", "theme": "Loneliness", "key": "2026-10",
            "description": "October’s special section is about “Loneliness.” Members share how they got through it.",
            "url": f"{GV}/magazine-issue/october-2026",
            "image": f"{GV}/sites/default/files/styles/issue_feature_image/public/2026-09/Hero%20GV%20Oct%202026.jpg?itok=TEST"})
        by = {c["url"].rsplit("/", 1)[-1]: c for c in cards}
        # the old issue's sample, La Viña's story and the store are not this issue's stories
        self.assertEqual(set(by), {"quiet-morning", "table-for-one", "letter-editor-october-2026",
                                   "dear-grapevine-october-2026"})
        q = by["quiet-morning"]
        self.assertEqual((q["title"], q["author"], q["author_location"]), ("A Quiet Morning", "Sam T.", "Tyler, Texas"))
        self.assertEqual(q["teaser"], "The coffee was still hot when the phone rang. It was my sponsor, and she had a "
                                      "question for me.")
        self.assertTrue(q["image"].startswith(f"{GV}/sites/default/files/styles/card_image/"))
        self.assertFalse(q["department"])
        t = by["table-for-one"]
        self.assertEqual((t["author"], t["author_location"]), ("Anonymous", None))
        self.assertTrue(t["teaser"].endswith("met at…"), t["teaser"])       # Drupal cut it mid-word: a whole word + …
        self.assertTrue(by["letter-editor-october-2026"]["department"])
        self.assertEqual(by["dear-grapevine-october-2026"]["title"], "Dear Grapevine")

    def test_la_vina_current_issue(self):
        issue, cards = AR.parse_hub(page("lv_revista.html"), f"{LV}/la-revista", "lv")
        self.assertEqual((issue["label"], issue["key"], issue["theme"]), ("Septiembre / Octubre 2026", "2026-09",
                                                                         "Servicio en AA"))
        self.assertEqual(issue["url"], f"{LV}/edicion-de-revista/septiembre-octubre-2026")
        by = {c["url"]: c for c in cards}
        self.assertEqual((by[CAFE]["author"], by[CAFE]["author_location"]), ("Rosa M.", "Dallas, Texas"))
        self.assertTrue(by[f"{LV}/revista/septiembre-octubre-2026/cartas-del-lector"]["department"])
        # the other magazine's hub never yields this one's stories
        self.assertEqual(AR.parse_hub(page("lv_revista.html"), f"{LV}/la-revista", "gv")[1], [])


class StoryPages(unittest.TestCase):
    def test_a_paywalled_story(self):
        d = AR.parse_article(page("gv_article_paywall.html"), QUIET)
        self.assertEqual(d, {
            "title": "A Quiet Morning", "issue_label": "October 2026", "topic": "Loneliness",
            "section": "Featured Section", "author": "Sam T.", "author_location": "Tyler, Texas",
            "subtitle": "A phone call at the right time",
            "teaser": "The coffee was still hot when the phone rang. It was my sponsor, and she had a question for me.",
            "image": f"{GV}/sites/default/files/styles/article_image/public/2026-09/quiet-morning-large.jpg?itok=TEST",
            "free": False})

    def test_a_free_online_exclusive(self):
        d = AR.parse_article(page("gv_article_exclusive.html"), FRIEND)
        self.assertTrue(d["online_exclusive"])
        self.assertTrue(d["free"])
        self.assertEqual((d["issue_label"], d["topic"]), ("September 2026", "Sponsorship"))
        self.assertNotIn("section", d)                    # an exclusive prints none (complete without it)
        self.assertEqual(d["image"], f"{GV}/sites/default/files/2026-09/old-friend-og.jpg")    # og:image
        self.assertTrue(AR._is_complete({**d, "title": d["title"]}))

    def test_la_vina_story(self):
        d = AR.parse_article(page("lv_article.html"), CAFE)
        self.assertEqual((d["issue_label"], d["topic"], d["section"]),
                         ("Septiembre / Octubre 2026", "Servicio en AA", "Nuestras historias"))
        self.assertFalse(d["free"])                       # "¿Desea continuar leyendo?"
        self.assertNotIn("online_exclusive", d)


def answer(status: int, body: bytes, **kw) -> mock.Mock:
    """A response as the shared session gives it, also when asked with stream=True (iter_content: the body)."""
    return mock.Mock(status_code=status, content=body, iter_content=lambda chunk_size=1: iter([body]), **kw)


class FakeHttp:
    """The shared session, answering from the saved pages (anything else: 404)."""

    def __init__(self, pages: dict[str, str]):
        self.pages, self.asked, self.requests_made = pages, [], 0

    def get_text(self, url: str) -> str | None:
        self.asked.append(url)
        self.requests_made += 1
        return self.pages.get(url)

    def get(self, url: str, **kw):
        text = self.get_text(url)
        return answer(200 if text else 404, (text or "").encode(), text=text or "", encoding="utf-8", headers={})


class Run(unittest.TestCase):
    """main() over the saved pages: hubs → archive → story pages → data/raw/articles.json (data/raw and the
    thumbnail folder redirected to a temporary folder)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gv-test-"))
        for target, name, value in ((common, "RAW_DIR", self.tmp), (AR, "THUMB_DIR", self.tmp / "thumbs")):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.http = FakeHttp({
            f"{GV}/magazine": page("gv_magazine.html"), f"{LV}/la-revista": page("lv_revista.html"),
            f"{GV}/archive": page("gv_archive.html"), f"{LV}/archivo": page("lv_archivo.html"),
            QUIET: page("gv_article_paywall.html"), FRIEND: page("gv_article_exclusive.html"), CAFE: page("lv_article.html"),
        })
        p = mock.patch.object(AR, "shared_session", return_value=self.http)
        p.start()
        self.addCleanup(p.stop)

    def run_main(self) -> dict:
        # a very long backfill window: the saved stories stay inside it whatever the date of the test run
        AR.main(["--backfill-days", "36500", "--max-seconds", "600"])
        return json.loads((self.tmp / "articles.json").read_text(encoding="utf-8"))

    def test_the_whole_run(self):
        env = self.run_main()
        self.assertTrue(env["ok"], env.get("error"))
        items = {i["id"]: i for i in env["items"]}
        self.assertEqual(set(items), {
            "gv:2026-10:quiet-morning", "gv:2026-10:table-for-one", "gv:2026-10:letter-editor-october-2026",
            "gv:2026-10:dear-grapevine-october-2026", "gv:2026-09:old-friend", "gv:2026-09:letter-editor-september-2026",
            "lv:2026-09:el-cafe-de-las-siete", "lv:2026-09:cartas-del-lector", "lv:2026-07:un-nuevo-dia"})
        q = items["gv:2026-10:quiet-morning"]
        self.assertEqual((q["title"], q["summary"], q["date"], q["lang"], q["category"]),
                         ("A Quiet Morning", "A phone call at the right time", "2026-10-01", "en", "gv"))
        self.assertEqual({k: q["extra"][k] for k in ("issue_label", "issue_theme", "issue_url", "topic", "section",
                                                     "author", "author_location", "free", "online_exclusive")},
                         {"issue_label": "October 2026", "issue_theme": "Loneliness",
                          "issue_url": f"{GV}/magazine-issue/october-2026", "topic": "Loneliness",
                          "section": "Featured Section", "author": "Sam T.", "author_location": "Tyler, Texas",
                          "free": False, "online_exclusive": False})
        self.assertTrue(q["image"].startswith(f"{GV}/sites/default/files/styles/card_image/"))   # the hub card's
        f = items["gv:2026-09:old-friend"]                                     # from the archive + its page
        self.assertEqual((f["extra"]["online_exclusive"], f["extra"]["free"], f["date"]), (True, True, "2026-09-01"))
        self.assertTrue(items["gv:2026-09:letter-editor-september-2026"]["extra"]["department"])
        cafe = items["lv:2026-09:el-cafe-de-las-siete"]
        self.assertEqual((cafe["lang"], cafe["extra"]["issue_label"], cafe["extra"]["section"]),
                         ("es", "Septiembre / Octubre 2026", "Nuestras historias"))
        self.assertEqual(env["issues"]["gv:2026-10"]["theme"], "Loneliness")
        self.assertEqual(env["issues"]["lv:2026-09"]["url"], f"{LV}/edicion-de-revista/septiembre-octubre-2026")
        # La Viña's story listed without a byline: its page was asked for (404 here) and is retried later — never
        # counted as removed while the archive lists it
        self.assertIn(f"{LV}/revista/julio-agosto-2026/un-nuevo-dia", self.http.asked)
        st = env["detail_state"]["lv:2026-07:un-nuevo-dia"]
        self.assertEqual((st["ok"], st["error"], st.get("missing_since")), (False, "HTTP 404", None))
        self.assertEqual(items["lv:2026-07:un-nuevo-dia"]["status"], "ok")
        self.assertEqual(env["archive_state"]["gv"]["backfill_days"], 36500)
        # never the body text: the opening paragraphs are counted, not kept
        self.assertNotIn("would be here", json.dumps(env, ensure_ascii=False))

    def test_a_story_page_that_names_no_charset_is_read_as_utf8(self):
        """(round 39, N5-7) `requests` reads a "text/html" answer that names no charset as ISO-8859-1: the story's
        details ("El cafÃ© de las siete") were kept that way for good. Read as UTF-8, as the hubs always were."""
        import requests
        plain = self.http.get

        def get(url: str, **kw):                    # (asked as the real session is: with its keyword arguments)
            r0 = plain(url, **kw)
            if url != CAFE:
                return r0
            r = requests.Response()
            r.status_code, r._content = 200, r0.text.encode("utf-8")
            r.headers["Content-Type"] = "text/html"
            r.encoding = requests.utils.get_encoding_from_headers(r.headers)      # ISO-8859-1, as requests says
            return r

        self.http.get = get
        cafe = {i["id"]: i for i in self.run_main()["items"]}["lv:2026-09:el-cafe-de-las-siete"]
        self.assertEqual((cafe["extra"]["section"], cafe["extra"]["issue_label"]),
                         ("Nuestras historias", "Septiembre / Octubre 2026"))
        self.assertNotIn("Ã", json.dumps(cafe, ensure_ascii=False))

    def test_a_second_run_asks_only_what_it_must(self):
        self.run_main()
        before = len(self.http.asked)
        env = self.run_main()
        self.assertTrue(env["ok"])
        again = self.http.asked[before:]
        self.assertNotIn(QUIET, again)                     # complete: its page is not read twice
        self.assertNotIn(CAFE, again)
        self.assertEqual(env["stats"]["new"], 0)


LETTER_NOV = f"{LV}/revista/noviembre-diciembre-2026/carta-de-bienvenida"
LV_COVER = f"{LV}/sites/default/files/2026-10/LV%20cover_Nov-Dec26.jpg"
GV_COVER = f"{GV}/sites/default/files/2026-10/GV%20NOV%2026.jpg"
LV_HERO = f"{LV}/sites/default/files/styles/issue_feature_image/public/2026-10/Hero-LV-NovDic-2026.jpg?itok=q9bzErPy"


def jpeg(w: int, h: int) -> bytes:
    """A plain picture of that size (the covers are 2000 × ~2860; the hero banner 600 × 400)."""
    from PIL import Image
    buf = BytesIO()
    Image.new("RGB", (w, h), (176, 65, 11)).save(buf, "JPEG")
    return buf.getvalue()


class ImageHttp(FakeHttp):
    """FakeHttp that also serves pictures (`images`: url → JPEG bytes)."""

    def __init__(self, pages: dict[str, str], images: dict[str, bytes] | None = None):
        super().__init__(pages)
        self.images = images or {}

    def get(self, url: str, **kw):
        if url in self.images:
            self.asked.append(url)
            self.requests_made += 1
            return answer(200, self.images[url], text="", encoding=None, headers={"Content-Type": "image/jpeg"})
        return super().get(url, **kw)


class Covers(unittest.TestCase):
    """The issue's portrait front cover (module docstring §3, COVERS): only the editor's letter shows it (saved pages
    lv_carta_bienvenida.html, gv_letter_editor.html); it is read first, the day the issue goes up (lv_revista_nov_dic.html:
    La Viña's November / December 2026, whose cover the run of October 16, 2026 missed), and a banner is never taken for a
    cover."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gv-test-"))
        for target, name, value in ((common, "RAW_DIR", self.tmp), (AR, "THUMB_DIR", self.tmp / "thumbs")):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def serve(self, letter: str | None, images: dict[str, bytes] | None = None) -> ImageHttp:
        pages = {f"{LV}/la-revista": page("lv_revista_nov_dic.html")}
        if letter is not None:
            pages[LETTER_NOV] = letter
        self.http = ImageHttp(pages, {LV_COVER: jpeg(2000, 2863), LV_HERO: jpeg(600, 400), **(images or {})})
        p = mock.patch.object(AR, "shared_session", return_value=self.http)
        p.start()
        self.addCleanup(p.stop)
        return self.http

    def run_lv(self, *extra: str) -> dict:
        # no story page but the letter: the caps are 0 — the letter is read outside them
        AR.main(["--only", "lv", "--no-archive", "--max-details", "0", "--max-byline-details", "0",
                 "--backfill-days", "36500", *extra])
        return json.loads((self.tmp / "articles.json").read_text(encoding="utf-8"))

    # ---- the pages
    def test_the_editor_letters_show_the_portrait_cover(self):
        lv = AR.parse_article(page("lv_carta_bienvenida.html"), LETTER_NOV)
        self.assertEqual((lv["image"], lv["image_size"]), (LV_COVER, [2000, 2863]))
        self.assertEqual((lv["issue_label"], lv["section"]), ("Noviembre / Diciembre 2026", "En cada edición"))
        gv = AR.parse_article(page("gv_letter_editor.html"), f"{GV}/magazine/2026/nov/letter-editor-november-2026")
        self.assertEqual((gv["image"], gv["image_size"]), (GV_COVER, [2000, 2857]))
        self.assertEqual(gv["section"], "In Every Issue")
        # the hub's issue picture is the hero banner, not a cover
        issue, cards = AR.parse_hub(page("lv_revista_nov_dic.html"), f"{LV}/la-revista", "lv")
        self.assertEqual((issue["key"], issue["image"]), ("2026-11", LV_HERO))
        letter = next(c for c in cards if c["url"] == LETTER_NOV)
        self.assertEqual((letter["title"], letter["department"], letter.get("image")), ("Bienvenida", True, None))

    def test_which_page_is_the_editors_letter(self):
        for slug in ("letter-editor-november-2026", "letter-editor", "letter-from-the-editor", "carta-de-bienvenida",
                     "carta-de-bienvenida-julioagosto-2026"):
            self.assertTrue(AR._is_editor_letter({"slug": slug}), slug)
        for title in ("Letter from the Editor", "Carta de Bienvenida", "Bienvenida"):
            self.assertTrue(AR._is_editor_letter({"slug": "x", "title": title}), title)
        for slug in ("cartas-del-lector", "dear-grapevine-october-2026", "wits-end", "humor-noviembrediciembre-2026",
                     "tema-de-discusion", "bienvenido-a-casa"):
            self.assertFalse(AR._is_editor_letter({"slug": slug, "title": title_case(slug)}), slug)

    # ---- the run
    def test_the_new_issues_cover_the_day_it_goes_up(self):
        http = self.serve(page("lv_carta_bienvenida.html"))
        env = self.run_lv()
        iss = env["issues"]["lv:2026-11"]
        thumb = "/assets/cache/articles/" + common.short_hash("lv:2026-11:carta-de-bienvenida", 16) + ".webp"
        self.assertEqual(iss["cover"], thumb)
        self.assertEqual(iss["image"], LV_HERO)                         # the banner stays the issue's `image` only
        self.assertNotIn("cover_tries", iss)
        self.assertEqual(AR.thumb_size(thumb), (480, 687))              # a ≤ 480 px portrait copy …
        self.assertTrue((self.tmp / "thumbs" / (thumb.rsplit("/", 1)[-1][:-5] + ".jpg")).is_file())   # … + the e-mail's JPEG
        # read first and alone (the caps are 0): the hub, the letter, its picture — never the banner, no other story
        self.assertEqual(http.asked, [f"{LV}/la-revista", LETTER_NOV, LV_COVER])
        letter = next(i for i in env["items"] if i["id"] == "lv:2026-11:carta-de-bienvenida")
        self.assertEqual((letter["extra"]["section"], letter["extra"]["department"], letter["image"]),
                         ("En cada edición", True, thumb))
        self.assertEqual(env["stats"]["covers"], 1)
        # the next run asks nothing more for it
        before = len(http.asked)
        self.run_lv()
        self.assertEqual(http.asked[before:], [f"{LV}/la-revista"])

    def test_only_a_hero_banner_is_no_cover(self):
        # the letter is up but shows no picture yet: no cover — not the hub's banner either
        bare = re.sub(r'<img [^>]*LV%20cover[^>]*>', "", page("lv_carta_bienvenida.html"))
        http = self.serve(bare)
        env = self.run_lv()
        iss = env["issues"]["lv:2026-11"]
        self.assertNotIn("cover", iss)
        self.assertEqual(iss["cover_tries"], 1)
        self.assertNotIn(LV_HERO, http.asked)
        # asked again only the next day …
        before = len(http.asked)
        self.run_lv()
        self.assertNotIn(LETTER_NOV, http.asked[before:])
        raw = json.loads((self.tmp / "articles.json").read_text(encoding="utf-8"))
        raw["issues"]["lv:2026-11"]["cover_checked"] = "2026-01-01T00:00:00Z"
        (self.tmp / "articles.json").write_text(json.dumps(raw), encoding="utf-8")
        http.pages[LETTER_NOV] = page("lv_carta_bienvenida.html")       # … when the cover is there
        env = self.run_lv()
        self.assertTrue(env["issues"]["lv:2026-11"]["cover"].endswith(".webp"))
        self.assertNotIn("cover_tries", env["issues"]["lv:2026-11"])

    def test_a_letter_without_a_cover_is_asked_a_few_times_only(self):
        bare = re.sub(r'<img [^>]*LV%20cover[^>]*>', "", page("lv_carta_bienvenida.html"))
        http = self.serve(bare)
        for _ in range(AR.COVER_TRIES + 2):
            self.run_lv()
            raw = json.loads((self.tmp / "articles.json").read_text(encoding="utf-8"))
            raw["issues"]["lv:2026-11"]["cover_checked"] = "2026-01-01T00:00:00Z"     # a day later, every time
            (self.tmp / "articles.json").write_text(json.dumps(raw), encoding="utf-8")
        self.assertEqual(http.asked.count(LETTER_NOV), AR.COVER_TRIES)

    def test_a_banner_on_the_letter_page_is_no_cover(self):
        # the page declares its picture landscape (the hero banner): never the cover. (The letter, which the hub
        # shows without a picture, still gets it as its own small card picture, like any story — not as the cover.)
        banner = page("lv_carta_bienvenida.html").replace(
            'src="/sites/default/files/2026-10/LV%20cover_Nov-Dec26.jpg" width="2000" height="2863"',
            'src="/sites/default/files/styles/issue_feature_image/public/2026-10/Hero-LV-NovDic-2026.jpg?itok=q9bzErPy" '
            'width="600" height="400"')
        self.serve(banner)
        env = self.run_lv()
        self.assertNotIn("cover", env["issues"]["lv:2026-11"])
        # the same with no size declared: the downloaded picture decides
        undeclared = banner.replace('width="600" height="400"', "")
        shutil.rmtree(self.tmp / "thumbs", True)
        (self.tmp / "articles.json").unlink()
        self.serve(undeclared)
        self.assertNotIn("cover", self.run_lv()["issues"]["lv:2026-11"])

    def a_day_later(self):
        raw = json.loads((self.tmp / "articles.json").read_text(encoding="utf-8"))
        raw["issues"]["lv:2026-11"]["cover_checked"] = "2026-01-01T00:00:00Z"
        (self.tmp / "articles.json").write_text(json.dumps(raw), encoding="utf-8")

    def banner_letter(self, declared: bool = True) -> str:
        banner = page("lv_carta_bienvenida.html").replace(
            'src="/sites/default/files/2026-10/LV%20cover_Nov-Dec26.jpg" width="2000" height="2863"',
            'src="/sites/default/files/styles/issue_feature_image/public/2026-10/Hero-LV-NovDic-2026.jpg?itok=q9bzErPy" '
            'width="600" height="400"')
        return banner if declared else banner.replace('width="600" height="400"', "")

    def test_a_banner_first_then_the_cover_the_next_day(self):
        # the letter first shows the hero banner: it becomes the letter's card picture, stored under the cover's file
        # name. A day later the page shows the real cover: the retry downloads it afresh (never the banner back from
        # the cache), and the cover takes the banner's place.
        thumb = "/assets/cache/articles/" + common.short_hash("lv:2026-11:carta-de-bienvenida", 16) + ".webp"
        for declared in (True, False):
            with self.subTest(declared=declared):
                shutil.rmtree(self.tmp / "thumbs", True)
                (self.tmp / "articles.json").unlink(missing_ok=True)
                http = self.serve(self.banner_letter(declared))
                env = self.run_lv()
                self.assertNotIn("cover", env["issues"]["lv:2026-11"])
                letter = next(i for i in env["items"] if i["id"] == "lv:2026-11:carta-de-bienvenida")
                self.assertEqual(letter["image"], thumb)
                self.assertEqual(AR.thumb_size(thumb), (480, 320))
                self.assertEqual(http.asked.count(LV_HERO), 1)                # downloaded once, not again for the cover
                self.a_day_later()
                http.pages[LETTER_NOV] = page("lv_carta_bienvenida.html")
                before = len(http.asked)
                env = self.run_lv()
                self.assertEqual(http.asked[before:], [f"{LV}/la-revista", LETTER_NOV, LV_COVER])
                iss = env["issues"]["lv:2026-11"]
                self.assertEqual(iss["cover"], thumb)
                self.assertEqual(AR.thumb_size(thumb), (480, 687))
                self.assertNotIn("cover_tries", iss)
                self.assertNotIn("cover_checked", iss)
                letter = next(i for i in env["items"] if i["id"] == "lv:2026-11:carta-de-bienvenida")
                self.assertEqual(letter["image"], thumb)                  # the letter's card shows the cover too
                names = sorted(p.name for p in (self.tmp / "thumbs").iterdir())
                stem = thumb.rsplit("/", 1)[-1][:-5]                      # + the cover's own small list copy (r33)
                self.assertEqual(names, [stem + ".jpg", stem + ".sm.webp", stem + ".webp"])

    def test_a_failed_retry_keeps_the_letters_picture(self):
        http = ImageHttp({}, {LV_COVER: jpeg(2000, 2863), LV_HERO: jpeg(600, 400)})
        rec = {"id": "lv:2026-11:carta-de-bienvenida"}
        key = common.short_hash(rec["id"], 16)
        rec["image"] = AR.local_thumb(http, LV_HERO, key)[0]               # its earlier (banner) card picture
        (self.tmp / "thumbs" / f"{key}-new.webp").write_bytes(b"left over")  # an interrupted run's leftover
        before = len(http.asked)
        # the picture is not there (404), or it is the banner again: no cover, and the card picture stays
        self.assertIsNone(AR.cover_from_letter(http, rec, {"image": f"{LV}/sites/default/files/missing.jpg"}))
        self.assertIsNone(AR.cover_from_letter(http, rec, {"image": LV_HERO}))
        self.assertEqual(len(http.asked) - before, 2)                      # each asked afresh, not from the cache
        self.assertEqual(AR.thumb_size(rec["image"]), (480, 320))
        # (each with its small list copy, r33 — the leftover's copy went with it)
        self.assertEqual(sorted(p.name for p in (self.tmp / "thumbs").iterdir()), [f"{key}.sm.webp", f"{key}.webp"])
        # the real cover: it takes the banner's place, under the same name
        self.assertEqual(AR.cover_from_letter(http, rec, {"image": LV_COVER, "image_size": [2000, 2863]}),
                         rec["image"])
        self.assertEqual(AR.thumb_size(rec["image"]), (480, 687))
        self.assertEqual(sorted(p.name for p in (self.tmp / "thumbs").iterdir()), [f"{key}.sm.webp", f"{key}.webp"])
        # a stale landscape file under the cover's name that is not the letter's picture: replaced the same way
        rec2 = {"id": "gv:2026-11:letter-editor-november-2026", "image": f"{GV}/card.jpg"}
        key2 = common.short_hash(rec2["id"], 16)
        AR.local_thumb(http, LV_HERO, key2)
        self.assertIsNone(AR.cover_from_letter(http, rec2, {"image": LV_HERO}))
        self.assertFalse((self.tmp / "thumbs" / f"{key2}.webp").exists())  # nobody shows it: deleted

    def test_cover_from_letter(self):
        http = ImageHttp({}, {GV_COVER: jpeg(2000, 2857), LV_HERO: jpeg(600, 400)})
        gv = AR.parse_article(page("gv_letter_editor.html"), f"{GV}/magazine/2026/nov/letter-editor-november-2026")
        card = f"{GV}/sites/default/files/styles/card_image/public/2026-10/letter.jpg"
        # the hub gave the letter a card picture (hot-linked): the cover is still made from the page's picture
        rec = {"id": "gv:2026-11:letter-editor-november-2026", "image": card}
        self.assertEqual(AR.cover_from_letter(http, rec, gv),
                         "/assets/cache/articles/" + common.short_hash(rec["id"], 16) + ".webp")
        self.assertEqual(rec["image"], card)                          # the letter keeps its own picture
        # a landscape picture with no declared size: downloaded, found landscape, and not kept
        rec2 = {"id": "lv:2026-11:carta-de-bienvenida", "image": card}
        self.assertIsNone(AR.cover_from_letter(http, rec2, {"image": LV_HERO}))
        self.assertEqual(sorted(p.name for p in (self.tmp / "thumbs").iterdir()),         # (+ its small list copy, r33)
                         [common.short_hash(rec["id"], 16) + ".sm.webp", common.short_hash(rec["id"], 16) + ".webp"])
        self.assertIsNone(AR.cover_from_letter(http, rec2, {}))       # no picture at all

    def test_a_cartoon_is_not_the_cover(self):
        # Grapevine's November 2026 "At Wit's End" picture is portrait too (480 × 594): only the letter's is the cover
        http = ImageHttp({}, {"https://x.test/cartoon.jpg": jpeg(480, 594), GV_COVER: jpeg(2000, 2857)})
        cartoon = AR.local_thumb(http, "https://x.test/cartoon.jpg", "cartoon")[0]
        cover = AR.local_thumb(http, GV_COVER, "letter")[0]
        issues = {"gv:2026-11": {"key": "2026-11"}}
        recs = {"a": {"id": "a", "publication": "gv", "issue_key": "2026-11", "slug": "wits-end", "department": True,
                      "image": cartoon}}
        self.assertEqual(AR.adopt_covers(recs, issues), 0)
        recs["b"] = {"id": "b", "publication": "gv", "issue_key": "2026-11", "slug": "letter-editor-november-2026",
                     "department": True, "image": cover}
        self.assertEqual((AR.adopt_covers(recs, issues), issues["gv:2026-11"]["cover"]), (1, cover))

    def test_a_cover_found_without_a_retry_drops_the_bookkeeping(self):
        # the letter's own thumbnail became portrait (an ordinary story-page read, after the cover tries ran out):
        # adopt_covers takes it, and cover_tries / cover_checked go, as when the retry finds it (DATA_SCHEMA)
        http = ImageHttp({}, {GV_COVER: jpeg(2000, 2857)})
        cover = AR.local_thumb(http, GV_COVER, "letter")[0]
        issues = {"gv:2026-11": {"key": "2026-11", "cover_tries": AR.COVER_TRIES, "cover_checked": "2026-10-16T05:00:00Z"}}
        recs = {"b": {"id": "b", "publication": "gv", "issue_key": "2026-11", "slug": "letter-editor-november-2026",
                      "department": True, "image": cover}}
        self.assertEqual(AR.adopt_covers(recs, issues), 1)
        self.assertEqual(issues["gv:2026-11"], {"key": "2026-11", "cover": cover})


def title_case(slug: str) -> str:
    return slug.replace("-", " ").title()


class FirstSeenDay(unittest.TestCase):
    """P3-9: a story of a future issue is dated the day it was first seen — that day in Central time, not UTC."""

    def rec(self, key: str = "2026-11") -> dict:
        return {"id": f"gv:{key}:x", "url": f"{GV}/magazine/2026/nov/x", "publication": "gv", "issue_key": key,
                "title": "X"}

    def test_seen_at_8_pm_central_is_that_day(self):
        it = AR.build_item(self.rec(), "2026-10-06T01:00:00Z", {})          # 8:00 PM CDT on October 5
        self.assertEqual(it["date"], "2026-10-05")
        self.assertEqual(it["extra"]["issue_date"], "2026-11-01")
        self.assertEqual(AR.build_item(self.rec(), "2026-10-05T15:00:00Z", {})["date"], "2026-10-05")
        # winter (CST): 11:30 PM on January 9 is still the 9th
        self.assertEqual(AR.build_item(self.rec("2027-02"), "2027-01-10T05:30:00Z", {})["date"], "2027-01-09")

    def test_a_past_issue_keeps_its_cover_date(self):
        self.assertEqual(AR.build_item(self.rec("2026-09"), "2026-10-06T01:00:00Z", {})["date"], "2026-09-01")

    def test_not_seen_yet_is_today_in_central_time(self):
        self.assertEqual(AR.build_item(self.rec("2099-01"), None, {})["date"], common.site_day())


# =========================================================================== round 49: La Viña's glued issue addresses
LETTER_JAN = f"{LV}/revista/enerofebrero-2027/carta-de-bienvenida"
LV_COVER_JAN = f"{LV}/sites/default/files/2026-12/LV%20cover_Jan-Feb27.jpg"
STORY_PICTURE = f"{LV}/sites/default/files/styles/article_image/public/2026-08/cafe-grande.jpg"


def glued_hub(eyebrow: str = "Enero / Febrero 2027") -> str:
    """La Viña's hub the day January / February 2027 goes up, as the November / December one was shaped, with its
    addresses written glued (/revista/enerofebrero-2027/…, as the site writes them since December 2026)."""
    return (page("lv_revista_nov_dic.html").replace("noviembre-diciembre-2026", "enerofebrero-2027")
            .replace("noviembrediciembre-2026", "enerofebrero-2027")
            .replace(">Noviembre / Diciembre 2026<", f">{eyebrow}<").replace("La alegría de vivir", "Nuevos"))


def jan_letter(cover: bool = True) -> str:
    """La Viña's January / February 2027 editor's letter as it was on December 13, 2026, before the issue was out
    (lv_carta_bienvenida.html reshaped): the glued address, NO issue label on its line (" |  Nuevos | En cada
    edición" — the live page), the cover 2000 × 2864. `cover`=False: no picture yet."""
    html = page("lv_carta_bienvenida.html").replace("noviembre-diciembre-2026", "enerofebrero-2027")
    html = re.sub(r'(<div class="article-publication-date">)[^<]*(</div>)', r"\1 |  Nuevos | En cada edición\2", html)
    html = html.replace('src="/sites/default/files/2026-10/LV%20cover_Nov-Dec26.jpg" width="2000" height="2863"',
                        'src="/sites/default/files/2026-12/LV%20cover_Jan-Feb27.jpg" width="2000" height="2864"')
    return html if cover else re.sub(r'<img [^>]*LV%20cover[^>]*>', "", html)


def jan_story(byline: str) -> str:
    """A January / February 2027 story page (lv_article.html reshaped: no issue label, a picture, no card on a hub)."""
    return (page("lv_article.html")
            .replace("Septiembre / Octubre 2026 | Servicio en AA | Nuestras historias", " |  Nuevos | Nuestras historias")
            .replace("Por: Rosa M. | Dallas, Texas", f"Por: {byline}"))


class GluedIssues(unittest.TestCase):
    """(round 49) La Viña writes the issue of its addresses glued since January / February 2027
    ("/revista/enerofebrero-2027/<slug>"), and an issue not out yet prints no issue label — the address is the only
    place its key can come from. Read from two FULL month names in a row only."""

    def test_issue_keys_from_glued_labels(self):
        must = {
            "enerofebrero 2027": "2027-01", "Enerofebrero 2027": "2027-01", "ENEROFEBRERO 2027": "2027-01",
            "enerofebrero2027": "2027-01", "marzoabril 2027": "2027-03", "mayojunio 2027": "2027-05",
            "julioagosto 2026": "2026-07", "septiembreoctubre 2026": "2026-09", "setiembreoctubre 2026": "2026-09",
            "noviembrediciembre 2026": "2026-11", "januaryfebruary 2027": "2027-01",
            # every form read before keeps its key
            "Enero / Febrero 2027": "2027-01", "enero febrero 2027": "2027-01", "Septiembre / Octubre 2026": "2026-09",
            "septiembre octubre 2026": "2026-09", "Noviembre/Diciembre 2026": "2026-11", "septiembre-octubre 2026": "2026-09",
            "October 2026": "2026-10", "june 2026": "2026-06", "Sept. 2026": "2026-09",
        }
        for label, key in must.items():
            self.assertEqual(AR.issue_key_from_label(label), key, label)
        for label in ("enerofebrero", "Nuevos", "En cada edición", "Spiritual Awakenings",       # no year
                      "decjan 2027", "sepoct 2026", "eneabr 2027", "mardic 2026",                  # abbreviations
                      "Mayor 2026", "Mayday 2026", "Augustine 2026", "Juniors 2026", "Marchand 2026", "Augusto 2026",
                      "julios 2026", "Octubres 2026", "Primavera 2027", "Abrilmayor 2027",          # ordinary words
                      "eneromarzo 2027", "febreroenero 2027", "diciembreenero 2027", "mayoctober 2026"):  # not in a row
            self.assertIsNone(AR.issue_key_from_label(label), label)

    def test_issue_from_a_glued_address(self):
        self.assertEqual(AR.issue_from_url(LETTER_JAN), ("lv", "2027-01", "carta-de-bienvenida"))
        self.assertEqual(AR.issue_from_url(f"{LV}/revista/julioagosto-2026/carta-de-bienvenida-julioagosto-2026"),
                         ("lv", "2026-07", "carta-de-bienvenida-julioagosto-2026"))
        self.assertEqual(AR.issue_from_url(f"{LV}/revista/septiembre-octubre-2026/x"), ("lv", "2026-09", "x"))
        self.assertEqual(AR.issue_from_url(f"{LV}/revista/noviembre-diciembre-2026/carta-de-bienvenida"),
                         ("lv", "2026-11", "carta-de-bienvenida"))
        self.assertEqual(AR.issue_from_url(f"{LV}/revista/xyz-2027/x"), ("lv", None, "x"))
        self.assertEqual(AR.issue_from_url(f"{GV}/magazine/2027/jan/letter-editor"), ("gv", "2027-01", "letter-editor"))

    def test_a_glued_label_reads_as_the_magazine_prints_it(self):
        self.assertEqual(AR.tidy_label("enerofebrero 2027"), "Enero / Febrero 2027")
        self.assertEqual(AR.tidy_label("Enerofebrero 2027"), "Enero / Febrero 2027")
        self.assertEqual(AR.tidy_label("noviembrediciembre 2026"), "Noviembre / Diciembre 2026")
        for same in ("Enero / Febrero 2027", "June 2026", "PO Box", "Mayor 2026", "Augustine"):
            self.assertEqual(AR.tidy_label(same), same)
        self.assertEqual(AR.tidy_label("june 2026"), "June 2026")

    def test_the_archive_page_of_an_issue_not_out_yet(self):
        rows, has_next = AR.parse_archive(page("lv_archivo_enero_febrero_2027.html"), f"{LV}/archivo", "lv")
        self.assertTrue(has_next)
        self.assertEqual(len(rows), 10)
        self.assertEqual({(r["issue_key"], r["issue_label"], r["topic"]) for r in rows}, {("2027-01", None, "Nuevos")})
        self.assertEqual([r["slug"] for r in rows if r["department"]],
                         ["carta-de-bienvenida", "cartas-del-lector", "noticias", "tema-de-discusion"])
        by = {r["slug"]: r for r in rows}
        letter = by["carta-de-bienvenida"]
        self.assertEqual((letter["url"], letter["title"]), (LETTER_JAN, "Carta de Bienvenida"))
        self.assertEqual((by["la-llave-del-salon"]["author"], by["la-llave-del-salon"]["author_location"]),
                         ("Rosa M.", "Dallas, Texas"))
        self.assertEqual((by["de-vuelta-a-casa"]["author"], by["de-vuelta-a-casa"]["author_location"]), ("Lucía", "Austin, Texas"))
        self.assertEqual(by["el-primer-cafe"]["subtitle"], "Una taza en la mesa del grupo le abrió la puerta")
        # the saved item names the issue the way the magazine does (no label printed: written from the key)
        it = AR.build_item({**letter, "id": "lv:2027-01:carta-de-bienvenida", "publication": "lv"}, None, {})
        self.assertEqual((it["extra"]["issue_label"], it["extra"]["issue_date"]), ("Enero / Febrero 2027", "2027-01-01"))

    def test_stories_listed_with_an_address_that_names_no_issue_are_reported_as_such(self):
        # (the archive's error from December 9, 2026: "lists no stories (layout changed?)" — the stories WERE listed)
        html = page("lv_archivo_enero_febrero_2027.html").replace("enerofebrero-2027", "xyz-2027")
        skipped: list = []
        rows, has_next = AR.parse_archive(html, f"{LV}/archivo", "lv", skipped=skipped)
        self.assertEqual((rows, has_next, len(skipped)), ([], True, 10))
        self.assertEqual(skipped[0], f"{LV}/revista/xyz-2027/carta-de-bienvenida")
        self.assertEqual(AR.parse_archive(html, f"{LV}/archivo", "lv"), ([], True))      # (the old call still works)
        errors: list = []
        st = AR.walk_archive(FakeHttp({f"{LV}/archivo": html}), "lv", {}, {}, set(), set(), {},
                             Namespace(backfill_days=36500, archive_pages=20, max_seconds=480), time.monotonic(), errors)
        self.assertEqual(errors, ["lv: the archive page lists 10 stories but no issue can be read from their address "
                                  "(e.g. /revista/xyz-2027/carta-de-bienvenida) — the address format changed?"])
        self.assertEqual(st["error"], "page 0: 10 stories but no issue readable from their address "
                                      "(e.g. /revista/xyz-2027/carta-de-bienvenida)")
        self.assertNotIn("backfilled", st)

    def test_a_glued_hub_keeps_the_editors_letter(self):
        for eyebrow in ("Enero / Febrero 2027", "Enerofebrero 2027"):
            with self.subTest(eyebrow=eyebrow):
                issue, cards = AR.parse_hub(glued_hub(eyebrow), f"{LV}/la-revista", "lv")
                self.assertEqual((issue["label"], issue["key"], issue["theme"]), ("Enero / Febrero 2027", "2027-01", "Nuevos"))
                self.assertEqual(issue["url"], f"{LV}/edicion-de-revista/enerofebrero-2027")
                self.assertEqual(len(cards), 7)                    # 3 story cards + the "En cada edición" box's 4
                self.assertEqual({AR.issue_from_url(c["url"])[1] for c in cards}, {"2027-01"})
                letter = next(c for c in cards if c["url"] == LETTER_JAN)
                self.assertEqual((letter["title"], letter["department"]), ("Bienvenida", True))

    def test_the_letter_of_an_issue_not_out_yet(self):
        d = AR.parse_article(jan_letter(), LETTER_JAN)
        self.assertEqual((d["image"], d["image_size"]), (LV_COVER_JAN, [2000, 2864]))
        self.assertEqual((d["topic"], d["section"]), ("Nuevos", "En cada edición"))
        self.assertNotIn("issue_label", d)                     # the page prints none


class SetCover(unittest.TestCase):
    def test_the_publishers_picture_goes_with_the_cover(self):
        iss = {"key": "2027-01", "cover_tries": 2, "cover_checked": "2026-12-12T05:00:00Z"}
        AR.set_cover(iss, "/assets/cache/articles/x.webp", src=LV_COVER_JAN, size=[2000, 2864])
        self.assertEqual(iss, {"key": "2027-01", "cover": "/assets/cache/articles/x.webp", "cover_src": LV_COVER_JAN,
                               "cover_size": [2000, 2864]})
        iss = {}
        AR.set_cover(iss, "/c.webp", src=LV_COVER_JAN.replace("https:", "http:"))        # (always https) …
        self.assertEqual(iss, {"cover": "/c.webp", "cover_src": LV_COVER_JAN})          # … no size declared: none kept
        for src, size in ((None, None), ("/relative.jpg", [0, 10]), ("", "2000x2864")):
            iss = {}
            AR.set_cover(iss, "/c.webp", src=src, size=size)
            self.assertEqual(iss, {"cover": "/c.webp"}, (src, size))


def live(pub: str, key: str, slug: str, **kw) -> dict:
    return {"id": f"{pub}:{key}:{slug}", "publication": pub, "issue_key": key, "slug": slug, "status": "ok", **kw}


class ArchiveOnlyIssueRules(unittest.TestCase):
    """archive_issues: an `issues` entry for each issue newer than its magazine's newest hub issue (round 49)."""

    def setUp(self):
        self.recs = {r["id"]: r for r in (
            live("gv", "2026-12", "a"), live("gv", "2027-01", "b"), live("gv", "2027-02", "c"), live("gv", "2027-03", "d"),
            live("lv", "2026-11", "a"), live("lv", "2027-01", "b"), live("lv", "2027-03", "c"), live("lv", "2027-05", "d"))}
        self.issues = {
            "gv:2026-12": {"key": "2026-12", "publication": "gv", "label": "December 2026", "hub": f"{GV}/magazine",
                           "seen": "2026-12-12T23:16:00Z", "cover": "/gv-dec.webp"},
            "lv:2026-11": {"key": "2026-11", "publication": "lv", "label": "Noviembre / Diciembre 2026",
                           "hub": f"{LV}/la-revista", "seen": "2026-12-12T23:16:00Z"}}

    def test_at_most_two_issues_past_the_hub_and_three_months_past_today(self):
        hubs = json.loads(json.dumps(self.issues))
        made, removed = AR.archive_issues(self.recs, self.issues, ["gv", "lv"], month="2026-12")
        self.assertEqual((sorted(made), removed), (["gv:2027-01", "gv:2027-02", "lv:2027-01", "lv:2027-03"], []))
        self.assertEqual(self.issues["gv:2027-01"], {"key": "2027-01", "publication": "gv", "label": "January 2027",
                                                     "source": "archive"})
        self.assertEqual(self.issues["lv:2027-03"]["label"], "Marzo / Abril 2027")
        self.assertEqual({k: self.issues[k] for k in hubs}, hubs)          # hub entries untouched
        # never further than three months past the current month
        issues = json.loads(json.dumps(hubs))
        made, _ = AR.archive_issues(self.recs, issues, ["gv", "lv"], month="2026-10")
        self.assertEqual(sorted(made), ["gv:2027-01", "lv:2027-01"])
        # --only: the other magazine is left as it is
        issues = json.loads(json.dumps(hubs))
        made, _ = AR.archive_issues(self.recs, issues, ["lv"], month="2026-12")
        self.assertEqual(sorted(made), ["lv:2027-01", "lv:2027-03"])

    def test_no_hub_issue_no_entry(self):
        issues = {"lv:2026-11": self.issues["lv:2026-11"]}
        made, _ = AR.archive_issues(self.recs, issues, ["gv", "lv"], month="2026-12")
        self.assertFalse([k for k in made if k.startswith("gv:")])
        self.assertNotIn("gv:2027-01", issues)
        self.assertEqual(AR.archive_issues(self.recs, {}, ["gv", "lv"], month="2026-12"), ([], []))

    def test_the_label_is_the_printed_one_and_the_cover_fields_stay(self):
        for i, lab in enumerate(("enerofebrero 2027", "Enero / Febrero 2027", "Enerofebrero 2027", "Marzo / Abril 2027")):
            self.recs[f"lv:2027-01:x{i}"] = live("lv", "2027-01", f"x{i}", issue_label=lab)   # (the last: another issue's)
        self.issues["lv:2027-01"] = {"key": "2027-01", "publication": "lv", "label": "old", "source": "archive",
                                     "cover": "/c.webp", "cover_src": LV_COVER_JAN, "cover_size": [2000, 2864],
                                     "cover_tries": 2, "cover_checked": "2026-12-12T05:00:00Z"}
        AR.archive_issues(self.recs, self.issues, ["lv"], month="2026-12")
        self.assertEqual(self.issues["lv:2027-01"], {"key": "2027-01", "publication": "lv", "label": "Enero / Febrero 2027",
                                                     "source": "archive", "cover": "/c.webp", "cover_src": LV_COVER_JAN,
                                                     "cover_size": [2000, 2864], "cover_tries": 2,
                                                     "cover_checked": "2026-12-12T05:00:00Z"})

    def test_an_entry_whose_stories_are_gone_is_removed(self):
        AR.archive_issues(self.recs, self.issues, ["gv", "lv"], month="2026-12")
        self.recs["gv:2027-02:c"]["status"] = "gone"
        del self.recs["lv:2027-03:c"]
        made, removed = AR.archive_issues(self.recs, self.issues, ["gv", "lv"], month="2026-12")
        self.assertEqual((sorted(made), sorted(removed)), (["gv:2027-01", "lv:2027-01"], ["gv:2027-02", "lv:2027-03"]))
        self.assertNotIn("gv:2027-02", self.issues)
        self.assertIn("gv:2026-12", self.issues)                          # a hub entry never is
        # an entry the hub left behind (it skipped the issue) stays while its stories do
        self.issues["gv:2027-01"] = {"key": "2027-01", "publication": "gv", "label": "January 2027", "source": "archive"}
        self.issues["gv:2027-02"] = {"key": "2027-02", "publication": "gv", "label": "February 2027",
                                     "hub": f"{GV}/magazine", "seen": "2027-01-12T00:00:00Z"}
        self.recs["gv:2027-02:c"]["status"] = "ok"
        self.assertEqual(AR.archive_issues(self.recs, self.issues, ["gv"], month="2027-01"), (["gv:2027-03"], []))
        self.assertEqual(self.issues["gv:2027-01"], {"key": "2027-01", "publication": "gv", "label": "January 2027",
                                                     "source": "archive"})

    def test_its_stories_get_no_thumbnail_of_their_own(self):
        issues = {"lv:2027-01": {"key": "2027-01", "publication": "lv", "label": "Enero / Febrero 2027", "source": "archive"}}
        self.assertFalse(AR._wants_thumb(live("lv", "2027-01", "a", author_location="Ventura, California"), issues))
        self.assertTrue(AR._wants_thumb(live("lv", "2027-01", "a", author_location="Dallas, Texas"), issues))
        self.assertTrue(AR._wants_thumb(live("lv", "2027-01", "a"), {"lv:2027-01": {}}))      # a hub issue: as before


class ArchiveOnlyIssues(unittest.TestCase):
    """(round 49) The next issue's stories go online in the archive days before the hub lists them (Grapevine's January
    2027 from December 8, 2026; La Viña's January / February 2027 by December 13): its cover is read from its editor's
    letter then, not the day the hub flips. The hub shows November / December 2026 (lv_revista_nov_dic.html), the
    archive January / February 2027 (lv_archivo_enero_febrero_2027.html, then lv_archivo.html as its page 1)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gv-test-"))
        for target, name, value in ((common, "RAW_DIR", self.tmp), (AR, "THUMB_DIR", self.tmp / "thumbs")):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def serve(self, hub: str | None, letter: str | None, pages: dict | None = None) -> ImageHttp:
        served = {f"{LV}/archivo": page("lv_archivo_enero_febrero_2027.html"), f"{LV}/archivo?page=1": page("lv_archivo.html"),
                  LETTER_NOV: page("lv_carta_bienvenida.html"), **(pages or {})}
        if hub is not None:
            served[f"{LV}/la-revista"] = hub
        if letter is not None:
            served[LETTER_JAN] = letter
        self.http = ImageHttp(served, {LV_COVER: jpeg(2000, 2863), LV_COVER_JAN: jpeg(2000, 2864),
                                       LV_HERO: jpeg(600, 400), STORY_PICTURE: jpeg(600, 400)})
        p = mock.patch.object(AR, "shared_session", return_value=self.http)
        p.start()
        self.addCleanup(p.stop)
        return self.http

    def run_lv(self, *extra: str, caps: bool = False) -> dict:
        AR.main(["--only", "lv", "--backfill-days", "36500", "--max-seconds", "600",
                 *(() if caps else ("--max-details", "0", "--max-byline-details", "0")), *extra])
        return json.loads((self.tmp / "articles.json").read_text(encoding="utf-8"))

    def raw(self, change) -> None:
        path = self.tmp / "articles.json"
        env = json.loads(path.read_text(encoding="utf-8"))
        change(env)
        path.write_text(json.dumps(env), encoding="utf-8")

    def stem(self, iid: str) -> str:
        return common.short_hash(iid, 16)

    def test_the_next_issues_cover_before_the_hub_lists_it(self):
        http = self.serve(page("lv_revista_nov_dic.html"), jan_letter())
        env = self.run_lv()
        self.assertTrue(env["ok"], env.get("error"))
        jan = "/assets/cache/articles/" + self.stem("lv:2027-01:carta-de-bienvenida") + ".webp"
        self.assertEqual(env["issues"]["lv:2027-01"], {
            "key": "2027-01", "publication": "lv", "label": "Enero / Febrero 2027", "source": "archive",
            "cover": jan, "cover_src": LV_COVER_JAN, "cover_size": [2000, 2864]})
        self.assertEqual(AR.thumb_size(jan), (480, 687))
        nov = env["issues"]["lv:2026-11"]                         # the hub's issue: its cover keeps its picture too
        self.assertEqual((nov["cover_src"], nov["cover_size"]), (LV_COVER, [2000, 2863]))
        self.assertNotIn("source", nov)
        # both letters read outside the caps (0 here), each with its picture — no other story page
        self.assertEqual([u for u in http.asked if "/archivo" not in u and not u.endswith("/la-revista")],
                         [LETTER_NOV, LV_COVER, LETTER_JAN, LV_COVER_JAN])
        items = {i["id"]: i for i in env["items"]}
        self.assertEqual(len([i for i in items if i.startswith("lv:2027-01:")]), 10)
        letter = items["lv:2027-01:carta-de-bienvenida"]
        self.assertEqual((letter["extra"]["issue_label"], letter["extra"]["section"], letter["image"]),
                         ("Enero / Febrero 2027", "En cada edición", None))     # no card picture of its own
        self.assertEqual(env["stats"]["covers"], 2)
        # the covers' files (+ their small list copies and the e-mail's JPEG) — nothing else
        names = sorted(p.name for p in (self.tmp / "thumbs").iterdir())
        self.assertEqual(names, sorted(f"{self.stem(i)}{ext}" for i in ("lv:2027-01:carta-de-bienvenida",
                                                                          "lv:2026-11:carta-de-bienvenida")
                                       for ext in (".jpg", ".sm.webp", ".webp")))
        # the next day asks nothing more for it
        before = len(http.asked)
        self.run_lv()
        self.assertFalse([u for u in http.asked[before:] if "carta-de-bienvenida" in u or "cover" in u])

    def test_its_stories_get_no_thumbnails_but_texas_writers(self):
        self.serve(page("lv_revista_nov_dic.html"), jan_letter(), pages={
            f"{LV}/revista/enerofebrero-2027/el-primer-cafe": jan_story("Tomás R. | Ventura, California"),
            f"{LV}/revista/enerofebrero-2027/la-llave-del-salon": jan_story("Rosa M. | Dallas, Texas")})
        items = {i["id"]: i for i in self.run_lv(caps=True)["items"]}
        far = items["lv:2027-01:el-primer-cafe"]
        self.assertEqual((far["extra"]["section"], far["image"]), ("Nuestras historias", None))   # read, no thumbnail
        texas = items["lv:2027-01:la-llave-del-salon"]
        self.assertEqual(texas["image"], "/assets/cache/articles/" + self.stem("lv:2027-01:la-llave-del-salon") + ".webp")

    def test_the_day_the_hub_lists_it_the_entry_becomes_a_hub_entry(self):
        self.serve(page("lv_revista_nov_dic.html"), jan_letter())
        cover = self.run_lv()["issues"]["lv:2027-01"]["cover"]
        http = self.serve(glued_hub(), jan_letter())
        env = self.run_lv()
        self.assertTrue(env["ok"], env.get("error"))
        iss = env["issues"]["lv:2027-01"]
        self.assertNotIn("source", iss)
        self.assertEqual((iss["cover"], iss["cover_src"], iss["cover_size"]), (cover, LV_COVER_JAN, [2000, 2864]))
        self.assertEqual((iss["label"], iss["theme"], iss["url"], iss["hub"]),
                         ("Enero / Febrero 2027", "Nuevos", f"{LV}/edicion-de-revista/enerofebrero-2027", f"{LV}/la-revista"))
        self.assertIn("seen", iss)
        self.assertNotIn(LETTER_JAN, http.asked)                 # its cover is known: not read again
        self.assertIn("lv:2027-01:una-mesa-en-la-fiesta", {i["id"] for i in env["items"]})

    def test_tries_start_afresh_the_day_the_hub_lists_it(self):
        self.serve(page("lv_revista_nov_dic.html"), jan_letter(cover=False))
        iss = self.run_lv()["issues"]["lv:2027-01"]
        self.assertEqual((iss.get("cover"), iss["cover_tries"], iss["source"]), (None, 1, "archive"))

        def used_up(env):
            env["issues"]["lv:2027-01"].update(cover_tries=AR.COVER_TRIES, cover_checked="2026-01-01T00:00:00Z")
        self.raw(used_up)
        http = self.serve(page("lv_revista_nov_dic.html"), jan_letter())       # (no more tries while archive-only)
        self.run_lv()
        self.assertNotIn(LETTER_JAN, http.asked)
        self.raw(used_up)
        http = self.serve(glued_hub(), jan_letter())
        iss = self.run_lv()["issues"]["lv:2027-01"]
        self.assertIn(LETTER_JAN, http.asked)
        self.assertEqual(iss["cover"], "/assets/cache/articles/" + self.stem("lv:2027-01:carta-de-bienvenida") + ".webp")
        for k in ("cover_tries", "cover_checked", "source"):
            self.assertNotIn(k, iss)

    def test_no_entry_without_a_hub_issue_then_from_known_stories(self):
        http = self.serve(None, jan_letter())                     # the hub is down: no hub issue to be newer than
        env = self.run_lv()
        self.assertEqual(env["issues"], {})
        self.assertTrue(any(i["id"].startswith("lv:2027-01:") for i in env["items"]))
        self.assertNotIn(LETTER_JAN, http.asked)
        # the next run reads no archive (--no-archive): the entry comes from the stories already known
        http = self.serve(page("lv_revista_nov_dic.html"), jan_letter())
        env = self.run_lv("--no-archive")
        self.assertFalse([u for u in http.asked if "/archivo" in u])
        self.assertEqual(env["issues"]["lv:2027-01"]["source"], "archive")
        self.assertTrue(env["issues"]["lv:2027-01"]["cover"].endswith(".webp"))


if __name__ == "__main__":
    unittest.main()
