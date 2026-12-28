"""Round 50, the "content" unit of the audit (aagrapevine-ops/r50/round1.json) — offline, the code and the build:

  * content-12  the Documents page's old price sheets carry `extra.old_prices` (scripts/sync/pdf_curate.py rule e,
                on documents of the test's own);
  * content-15  the digest's "new in <month>" and its intro leave out the covers of older issues (the cover archive's
                import of November 2026), on covers of the test's own — the page's (community.js) and, since the
                round-50 review, the e-mail's (send_digest.py cover_is_archive, count_list, build_rows);
  * ai-2        an event's RSS item says when and where, and no two items differ only by their link (the build — a
                feed holds What's New's 100 newest entries, and on a day when none of them is an event the build
                check says so and is skipped —; on events of the test's own, on any day: feed.11ty.js, FeedPlace,
                where a place that says how to join leaves the day too);
  * content-14  /llms.txt and /es/llms.txt give the weekly open meetings' day, time (Central) and language (the build);
  * ai-3        /llms.txt's events are their pages' descriptions uncut: never "…", never "4–5…" (the build); a summary
                made again as plainLine makes it, never ending in a link's words (llms-txt.11ty.js summaryText,
                fullText, linkWords);
  * content-5, -8, -9, -10  the pages built from the committee's settings: the history rows on About, "Tell the office"
                writing to the settings' addresses, GVR 101 without "the Area committee" for ours, every office of our
                Area on /es/meetings/.

The second pass of round 50 (aagrapevine-ops/r50/pass2_units.json "content"):

  * perf-1      What's New asks Google for its Drive pictures at the list's width, 256 px, never 600 (the build;
                community.js listThumb itself: tests/test_r33_thumbs.py ListThumb);
  * uiux-12     /read-archive.json gives an older issue whose page at the magazine had no cover the committee's Drive
                copy of it, at 120 px, by the rule /read/ uses for the issues it lists itself — one filter for both,
                committee.js driveCovers / cmDriveCovers (on data of the test's own built with the real templates; the
                build; the browser keeps the address as it is: tests/browser/test_r50_content.py);
  * content-4   an Instagram post's language is that of the words the site shows of it — its caption's start —, never
                of a caption in three languages as a whole (scripts/sync/instagram.py shown_lang), and a whole run puts
                right the posts it did not fetch too (rejudge_langs; ig:DgnkHohDdux, stored "es");
  * content-7   a date the host moved to another weekday or time takes no regular flyer of its series (a day-only
                listing on the series' weekday keeps it: scripts/sync/build_data.py pick_flyer, _keeps_rule_time);
  * content-12  AA Grapevine's 2027 price release has a title that says so, in both languages (crawl_rules.py
                TITLE_OVERRIDES; overrides.yml).

The build checks (Pages, Feeds, LlmsTxt, Pass2Built) also run in CI, on the Code check's own build
(.github/workflows/check.yml, "Offline checks of this build"). The committee's own files are judged where the content
tests are
(scripts/ops/gate_tests.py CONTENT_TESTS):
test_history.HistoryFileTest (content-5), test_r12_u5_gvr.OfficeAddresses (content-8),
test_orientation.OrientationFileTest (content-9), test_r12_u6_newcomers.RealSettings (content-10) and
test_translate.RealGlossary (content-4). The build checks read GV_BUILT_SITE (tests/built_site.py).

    GV_BUILT_SITE=<build> python -m unittest tests.test_r50_content -v
"""
from __future__ import annotations

import html
import json
import re
import sys
import unittest
from pathlib import Path

from unittest import mock

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from built_site import SITE, needs_build  # noqa: E402
from nodejs import run_js  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.sync import pdf_curate as P  # noqa: E402
from scripts.sync import price_changes as PC  # noqa: E402


def read(*parts: str) -> str:
    return (ROOT.joinpath(*parts)).read_text(encoding="utf-8")


def built(rel: str) -> str:
    return (SITE / rel).read_text(encoding="utf-8")


def text_of(page: str) -> str:
    """A page's words, without its tags and with single spaces (its scripts and templates kept out)."""
    page = re.sub(r"(?is)<(script|style|template)\b.*?</\1>", " ", page)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page)).split())


SOURCES = [ROOT / p for p in ("config/history.yml", "config/site.yml", "config/orientation.yml",
                              "src/pages/llms-txt.11ty.js", "src/pages/feed.11ty.js", "eleventy/filters/community.js",
                              "src/pages/read-archive.11ty.js")]
PAGES = [SITE / p for p in ("about/index.html", "es/about/index.html", "gvr/index.html", "es/gvr/index.html",
                            "orientation/index.html", "es/orientation/index.html", "es/meetings/index.html",
                            "llms.txt", "es/llms.txt", "feed.xml", "es/feed.xml", "digest/index.html",
                            "es/digest/index.html", "whats-new/index.html", "es/whats-new/index.html",
                            "read-archive.json", "es/read-archive.json")]


def fresh_build() -> bool:
    """The pages these checks read, built after the sources this unit changed."""
    if not all(p.exists() for p in PAGES):
        return False
    return min(p.stat().st_mtime for p in PAGES) >= max(s.stat().st_mtime for s in SOURCES)


# ======================================================================== content-5, -8, -9, -10: the pages built
# (the committee's settings themselves are judged by the content tests: test_history.HistoryFileTest,
# test_r12_u5_gvr.OfficeAddresses, test_orientation.OrientationFileTest, test_r12_u6_newcomers.RealSettings,
# test_translate.RealGlossary — scripts/ops/gate_tests.py CONTENT_TESTS)
@needs_build(fresh_build(), "no fresh build (npx @11ty/eleventy) to check")
class Pages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = yaml.safe_load(read("config", "site.yml"))

    def test_tell_the_office_writes_to_the_settings_addresses(self):
        links = self.cfg["links"]
        want = sorted(["mailto:" + links["gvr_office_email"], "mailto:" + links["rlv_office_email"]])
        for rel in ("gvr/index.html", "es/gvr/index.html"):
            with self.subTest(page=rel):
                got = sorted(re.findall(r'href="(mailto:[^"?]+)\?subject=[^"]*&amp;body=', built(rel)))
                self.assertEqual(got, want)

    def test_the_history_rows_on_about(self):
        ms = yaml.safe_load(read("config", "history.yml"))["milestones"]
        for rel, lang in (("about/index.html", "en"), ("es/about/index.html", "es")):
            t = text_of(built(rel))
            with self.subTest(page=rel):
                for m in ms:
                    self.assertIn(" ".join(m["title"][lang].split()), t)
                self.assertNotIn("spiritual streaks", t)
                self.assertNotIn("rachas espirituales", t)

    def test_gvr_101_never_says_area_committee_for_ours(self):
        for rel in ("orientation/index.html", "es/orientation/index.html"):
            page = html.unescape(built(rel))
            with self.subTest(page=rel):
                self.assertNotRegex(page, r"(?i)\b(?:our|the) area committee\b(?! meetings?\b)")
                self.assertNotRegex(page, r"(?i)\bel comité de nuestra área\b")

    def test_the_digest_page(self):
        for rel in ("digest/index.html", "es/digest/index.html"):
            with self.subTest(page=rel):
                # (a count of a thousand or more written the language's way: "1,051", never "1051")
                self.assertNotRegex(built(rel), r"\b\d{4} (?:magazine covers|portadas de las revistas)")

    def test_every_office_of_our_area_on_the_spanish_card(self):
        page = built("es/meetings/index.html")
        for f in self.cfg["meetings"]["feeds"]:
            if f.get("in_area") is True and str(f.get("site", "")).startswith("https://"):
                with self.subTest(office=f["id"]):
                    self.assertIn(f'href="{f["site"]}"', page)


# ===================================================================================== content-12: old price sheets
def doc(id_: str, title: str, date: str, **kw) -> dict:
    return {"id": id_, "title": title, "date": date, "lang": kw.get("lang", "en"), "url": f"https://www.aagrapevine.org/x/{id_}.pdf",
            "category": kw.get("category", "news"), "tags": [], "i18n": {"title": kw.get("i18n", {})},
            "extra": {"file_url": f"https://www.aagrapevine.org/x/{id_}.pdf", "doc_lang": kw.get("lang", "en"),
                      **({"versions": kw["versions"]} if "versions" in kw else {})}}


CHANGES = [{"key": "2027-01", "announced": "2026-10-01", "effective": "2027-01-01"},
           {"key": "2028-01", "announced": "2027-10-01", "effective": "2028-01-01"}]


class OldPrices(unittest.TestCase):
    def test_the_newest_change_announced(self):
        self.assertEqual(P.newest_price_change(CHANGES, "2026-12-14"), {"announced": "2026-10-01", "effective": "2027-01-01"})
        self.assertEqual(P.newest_price_change(CHANGES, "2027-10-01")["effective"], "2028-01-01")
        self.assertIsNone(P.newest_price_change(CHANGES, "2026-09-30"))
        self.assertIsNone(P.newest_price_change(None, "2026-12-14"))
        self.assertIsNone(P.newest_price_change([{"announced": "soon"}], "2026-12-14"))

    def test_price_documents_before_the_announcement(self):
        items = [doc("a", "2023 AAGV Price Increase Release", "2022-09-12"),
                 doc("b", "AAGV 2024 Pricing", "2024-02-16"),
                 doc("c", "LV Aumento-Precios enero2025", "2024-10-10", lang="es"),
                 doc("d", "Precios de la Suscripción a LV", "2024-05-02", lang="es", category="rlv"),
                 doc("e", "Announces A Price Increase", "2026-12-04"),           # the new one: after the announcement
                 doc("f", "2027 Price List", "2026-09-20"),                      # names the new prices' year
                 doc("g", "Grapevine Order Form", "2024-01-01"),                 # not about prices
                 doc("h", "Comunicado", "2022-08-29", lang="es", i18n={"en": "Price Increase Release"}),
                 doc("i", "Release", "2022-08-29", versions=[{"title": "Comunicado de aumento de precios"}])]
        items[6]["extra"]["old_prices"] = "2020-01-01"                          # a mark from an older run: cleared
        n = P.mark_old_prices(items, CHANGES, "2026-12-14")
        marked = {it["id"]: it["extra"].get("old_prices") for it in items if it["extra"].get("old_prices")}
        self.assertEqual(marked, {k: "2027-01-01" for k in "abcdhi"})
        self.assertEqual(n, 6)
        # before any announcement: nothing
        self.assertEqual(P.mark_old_prices(items, CHANGES, "2026-09-01"), 0)
        self.assertFalse(any(it["extra"].get("old_prices") for it in items))

    def test_curate_marks_its_entries(self):
        out, _ = P.curate([doc("a", "2023 AAGV Price Increase Release", "2022-09-12"), doc("g", "Grapevine Order Form", "2024-01-01")],
                          thumb_digest=lambda _p: None, price_changes=CHANGES, today="2026-12-14")
        self.assertEqual({it["id"]: it["extra"].get("old_prices") for it in out}, {"a": "2027-01-01", "g": None})
        out, _ = P.curate([doc("a", "2023 AAGV Price Increase Release", "2022-09-12")], thumb_digest=lambda _p: None,
                          price_changes=[], today="2026-12-14")
        self.assertNotIn("old_prices", out[0]["extra"])
        # (round-50 review) no price_changes: rule e is left out — curate reads no settings file and no clock
        with mock.patch.object(P, "mark_old_prices", side_effect=AssertionError("rule e ran")):
            out, _ = P.curate([doc("a", "2023 AAGV Price Increase Release", "2022-09-12")], thumb_digest=lambda _p: None)
        self.assertNotIn("old_prices", out[0]["extra"])

    def test_the_settings_as_build_data_passes_them(self):
        # build_data.py: PDF.curate(…, price_changes=PC.specs(ctx.cfg)[0], today=…) — the checked changes, whose days
        # are dates there (settings of the test's own: the committee's own price_changes are its to edit)
        cfg = {"price_changes": [{"key": "2027-01", "effective": "2027-01-01", "announced": "2026-10-01",
                                  "yearly": {"gv": {"print": 39.0}}}]}
        changes, problems = PC.specs(cfg)
        self.assertEqual(problems, [])
        self.assertEqual(P.newest_price_change(changes, "2026-12-14"), {"announced": "2026-10-01", "effective": "2027-01-01"})
        items = [doc("a", "2023 AAGV Price Increase Release", "2022-09-12")]
        self.assertEqual(P.mark_old_prices(items, changes, "2026-12-14"), 1)
        self.assertEqual(items[0]["extra"]["old_prices"], "2027-01-01")
        self.assertIn("PDF.curate(cols[\"pdfs\"], price_changes=PC.specs(ctx.cfg)[0],", read("scripts", "sync", "build_data.py"))


# ========================================================================= content-15: the digest's count of covers
DIGEST_JS = r"""
const C = await imp("eleventy/filters/community.js");
const t = filters.t;
const md = C.buildMonthlyDigest(input.db, { now: new Date("2026-12-05T15:00:00Z"), site: {} });
out({ counts: md.counts, archive: md.archive, total: md.total,
      en: C.digestIntro(md, "en", t), es: C.digestIntro(md, "es", t),
      rows: md.news.drive.filter((i) => i._covers).map((i) => [i.id, i._count, i._archive, C.albumTitle(i, "en", t)]) });
"""


def cover(i: int, pub: str, key: str) -> dict:
    y, m = key.split("-")
    return {"id": f"cover:{pub}:{i}", "source": "drive", "kind": "photo", "category": "photos", "title": f"{pub} {key}",
            "date": f"{key}-01", "first_seen": "2026-11-13T09:41:58Z", "status": "ok", "lang": "en", "i18n": {}, "machine": [],
            "extra": {"cover": {"pub": pub, "year": int(y), "month": int(m), "key": key}}}


class DigestCovers(unittest.TestCase):
    def test_archive_covers_are_not_the_months_news(self):
        # the November 2026 edition: 1,048 covers of older issues (the archive's import) and 3 of recent ones
        months = [f"{y}-{m:02d}" for y in range(1944, 2027) for m in range(1, 13) if f"{y}-{m:02d}" <= "2026-08"]
        old = [cover(i, "gv", months[i % len(months)]) for i in range(1048)]
        new = [cover(2000, "gv", "2026-09"), cover(2001, "gv", "2026-11"), cover(2002, "lv", "2027-01")]
        r = run_js(self, DIGEST_JS, data={"db": {"drive": {"items": old + new}}}, now="2026-12-05T15:00:00Z")
        self.assertEqual(r["counts"]["cover"], 1051)            # (send_digest.py's twin counts the same)
        self.assertEqual(r["archive"], {"cover": 1048})
        self.assertEqual(r["total"], 3)
        self.assertIn("3 magazine covers", r["en"])
        self.assertNotIn("1051", r["en"] + r["es"])
        rows = {row[0]: row for row in r["rows"]}
        self.assertEqual(rows["covers:gv"][1:3], [1050, 1048])
        self.assertIn("1,050", rows["covers:gv"][3])             # the language's own way to write it

    def test_the_email_counts_the_same(self):
        # (round-50 review) send_digest.py's twin: the same rule (COVER_NEWS_MONTHS), the same counts, the same "1,050"
        # (imported here, not with the module: its Central time zone would bring the tzdata package into the Code
        # check's build step, which reads Pages, Feeds and LlmsTxt with five packages only — test_automation BuiltChecks)
        from scripts.notify import send_digest as D
        ed = D.edition_of(D.datetime(2026, 12, 5, 15, tzinfo=D.timezone.utc))
        self.assertEqual(ed["key"], "2026-11")
        for key, archive in (("2026-08", True), ("1944-12", True), ("2026-09", False), ("2026-11", False),
                             ("2027-01", False)):
            with self.subTest(key=key):
                self.assertIs(D.cover_is_archive(cover(1, "gv", key), ed), archive)
        # an issue named by its year and months only (no key), and one with no issue at all (news)
        self.assertTrue(D.cover_is_archive({"extra": {"cover": {"pub": "lv", "year": 2025, "months": [7, 8]}}}, ed))
        self.assertFalse(D.cover_is_archive({"extra": {"cover": {"pub": "lv", "year": 2026, "months": [9, 10]}}}, ed))
        self.assertFalse(D.cover_is_archive({"extra": {"cover": {"pub": "gv"}}}, ed))
        rows = [{"id": "covers:gv", "_album": True, "_covers": "gv", "_count": 1050, "_archive": 1048, "url": "/photos/?mag=gv#covers"},
                {"id": "covers:lv", "_album": True, "_covers": "lv", "_count": 1, "_archive": 0, "url": "/photos/?mag=lv#covers"}]
        data = {"groups": {"drive": rows}, "writers": {}}
        self.assertEqual((D.counts(data)["cover"], D.archive_counts(data), D.news_count(data)), (1051, {"cover": 1048}, 3))
        self.assertEqual(D.count_list(data, "en"), "3 magazine covers")
        self.assertEqual(D.count_list(data, "es"), "3 portadas de las revistas")
        self.assertEqual(D.total_count(data), 1051)             # (only archive covers would still be sent: their rows)
        got, _more = D.build_rows("drive", rows, "en", D.Links("https://example.org"), "/", 5)
        self.assertEqual(got[0]["title"], "Grapevine covers: 1,050 added")
        got, _more = D.build_rows("drive", rows, "es", D.Links("https://example.org"), "/", 5)
        self.assertEqual(got[0]["title"], "Portadas de Grapevine: 1,050 agregadas")


def event_items(xml: str) -> list[str]:
    """A feed's items that link to an event's page (/events/…), as written."""
    items = re.findall(r"<item>.*?</item>", xml, re.S)
    return [it for it in items if "/events/" in re.search(r"<link>(.*?)</link>", it).group(1)]


def says_when_and_where(case: unittest.TestCase, events: list[str], word: str) -> None:
    """Each event's item says when and where, and no two are alike but for their link — what the build check asks of
    the day's feed (Feeds) and the code check of a feed made from events of the test's own (FeedPlace)."""
    seen = set()
    for it in events:
        title = html.unescape(re.search(r"<title>(.*?)</title>", it).group(1))
        desc = html.unescape(re.search(r"<description>(.*?)</description>", it, re.S).group(1))
        case.assertTrue(desc.startswith("<p>" + word), desc[:80])
        # its day after its name: the title's last " — " part starts with the day the description's
        # "Event: <day> · <time> · <place>" gives (a name with a dash of its own — "La Viña Intergroup
        # Meeting — Fort Worth" — and no day would end in its city)
        when = desc[len("<p>" + word):desc.index("</p>")]
        day = re.split(r" · | – ", when)[0]
        case.assertRegex(day, r"\d", when)
        tail = title.rsplit(" — ", 1)[-1] if " — " in title else ""
        case.assertEqual(re.split(r" · | – ", tail)[0], day, title)
        case.assertNotRegex(desc, r"(?i)meeting id|passcode|zoom\.us|meet\.google\.com")
        case.assertNotIn((title, desc), seen, "two items alike but for their link")
        seen.add((title, desc))


@needs_build(fresh_build(), "no fresh build (npx @11ty/eleventy) to check")
class Feeds(unittest.TestCase):
    def test_an_event_says_when_and_where(self):
        """The day's feeds. A feed holds the 100 newest entries of What's New (feed.11ty.js MAX_ITEMS), and an event is
        one of them only for the days after it was first listed: with about eight new entries a day, some ten to
        twelve days. On a day when no event is among the 100 there is nothing here to judge, and the build is not
        wrong: that is said as a skip, never as a failure (until December 2026 it failed: "[] is not true"). What
        the feed's code makes of an event is checked on any day, on events of the test's own:
        FeedPlace.test_an_event_of_the_tests_own_says_when_and_where."""
        without = []
        for rel, word in (("feed.xml", "Event: "), ("es/feed.xml", "Evento: ")):
            xml = built(rel)
            events = event_items(xml)
            if not events:
                without.append(f"/{rel} ({len(re.findall(r'<item>', xml))} entries)")
                continue
            with self.subTest(feed=rel):
                says_when_and_where(self, events, word)
        if without:
            self.skipTest(f"no event among the entries of {' and '.join(without)}: a feed holds What's New's 100 newest "
                          "entries, and no event was listed lately — the feed's code is checked on events of the "
                          "test's own (FeedPlace)")


FEED_JS = r"""
const feed = await imp("src/pages/feed.11ty.js");
const site = { url: "https://example.org", built: "2026-12-14T12:00:00Z" };
const res = {};
for (const lang of ["en", "es"]) {
  res[lang] = feed.render.call({ t: (k, l, v) => filters.t(k, l, v), fmtDate: () => "" },
                               { site, db: { whatsnew: { items: input.items } }, lang, languages: ["en", "es"] });
}
out(res);
"""


def event(slug: str, location: str | None, online: bool = False) -> dict:
    return {"id": f"ev:manual:{slug}", "source": "committee", "kind": "event", "url": f"/events/#{slug}", "category": "manual",
            "title": "Area Chairs Meeting", "summary": "Anyone is welcome.", "lang": "en", "status": "ok",
            "date": "2027-01-13T21:00:00Z", "first_seen": "2026-12-10T21:57:54Z", "tags": [], "machine": [],
            "i18n": {"title": {"en": "Area Chairs Meeting", "es": "Reunión de coordinadores"},
                     "summary": {"en": "Anyone is welcome.", "es": "Todos son bienvenidos."}},
            "extra": {"start": "2027-01-13T21:00:00Z", "end": "2027-01-13T22:00:00Z", "all_day": False, "location": location,
                      "online": online, "slug": slug}}


class FeedPlace(unittest.TestCase):
    def test_an_event_of_the_tests_own_says_when_and_where(self):
        """What Feeds asks of the day's feed, asked of a feed made from events of the test's own — on any day, also
        when the day's 100 entries hold no event: an event at a place, one online, two dates of one meeting (their
        items differ by their day, not only by their link) and one whose summary says how to join (left out of a
        feed, as since round 37)."""
        later = event("d-feb10", None, online=True)
        later.update(date="2027-02-10T21:00:00Z")
        later["extra"].update(start="2027-02-10T21:00:00Z", end="2027-02-10T22:00:00Z")
        join = event("e-join", "Tyler, Texas")
        join["summary"] = "Anyone is welcome. Meeting ID 858 8611 9524, passcode 012345."
        join["i18n"]["summary"] = {"en": join["summary"], "es": "Todos son bienvenidos. ID de reunión 858 8611 9524, código de acceso 012345."}
        join.update(date="2027-03-10T21:00:00Z")
        join["extra"].update(start="2027-03-10T21:00:00Z", end="2027-03-10T22:00:00Z")
        post = {**event("f-post", None), "kind": "announcement", "url": "/bulletin/#f-post", "id": "ann:f-post"}
        items = [event("a-place", "El Paso, Texas"), event("c-online", None, online=True), later, join, post]
        r = run_js(self, FEED_JS, data={"items": items}, now="2026-12-14T12:00:00Z")
        for lang, word in (("en", "Event: "), ("es", "Evento: ")):
            with self.subTest(lang=lang):
                self.assertEqual(len(re.findall(r"<item>", r[lang])), 5, "every entry of the test's own is in the feed")
                events = event_items(r[lang])
                self.assertEqual(len(events), 4, "the four events, never the post")
                says_when_and_where(self, events, word)
                # … and each as What's New's line gives it: its day and time, then its place where it has one
                lines = [html.unescape(re.search(r"<description>(.*?)</description>", it, re.S).group(1)).split("</p>")[0]
                         for it in events]
                self.assertEqual(sum(ln.endswith(" · El Paso, Texas") for ln in lines), 1, lines)
                self.assertEqual(sum(ln.endswith(" · Tyler, Texas") for ln in lines), 1, lines)
                self.assertTrue(all(ln.count(" · ") >= 1 for ln in lines), lines)
                self.assertNotIn("858", r[lang])
                self.assertNotIn("012345", r[lang])
                self.assertIn("Anyone is welcome." if lang == "en" else "Todos son bienvenidos.", r[lang])

    def test_a_place_that_says_how_to_join_leaves_the_day(self):
        # (round-50 review) only the place goes through withoutJoinDetails: a location typed as a meeting ID or a
        # Zoom link is left out, the day stays (the whole line went before, its day with it: an empty <p></p>)
        items = [event("a-id", "Zoom ID 858 8611 9524"), event("b-link", "https://us02web.zoom.us/j/85886119524"),
                 event("c-place", "El Paso, Texas")]
        r = run_js(self, FEED_JS, data={"items": items}, now="2026-12-14T12:00:00Z")
        for lang, word in (("en", "Event: "), ("es", "Evento: ")):
            xml = r[lang]
            descs = [html.unescape(m) for m in re.findall(r"<item>.*?<description>(.*?)</description>.*?</item>", xml, re.S)]
            with self.subTest(lang=lang):
                self.assertNotIn("858", xml)
                self.assertNotIn("zoom.us", xml)
                self.assertNotIn("<p></p>", xml)
                lines = [d.split("</p>")[0][len("<p>"):] for d in descs]
                self.assertEqual(len(lines), 3)
                # each its day and time ("Wed, Jan 13, 2027 · 3:00 PM CST"), and only El Paso a place after them
                self.assertTrue(all(ln.startswith(word) and re.search(r"\d", ln) for ln in lines), lines)
                self.assertEqual(sorted(ln.count(" · ") for ln in lines), [1, 1, 2], lines)
                self.assertEqual(sum(ln.endswith(" · El Paso, Texas") for ln in lines), 1, lines)


LLMS_JS = r"""
const L = await imp("src/pages/llms-txt.11ty.js");
out({
  said: input.said.map(([s, own]) => L.summaryText(s, own)),
  words: L.linkWords(input.md),
  full: input.full.map(([desc, after, labels]) => L.fullText(desc, after, labels)),
});
"""


class LlmsLines(unittest.TestCase):
    def test_a_summary_as_plainline_says_it_and_never_a_links_words_at_its_end(self):
        lead = "Sunday, January 17, 2027 · 1:00 – 5:30 PM CST · Lewisville Group"
        summary = ("NETA 65's Central Orientation for GSRs and DCMs, one of the Area's three in 2027. Come in person or "
                   "join on Zoom. All NETA 65 AA members are welcome. Agenda (a Word document).")
        head = lead + " — " + summary
        cut = head[:159].rsplit(" ", 1)[0].rstrip(",;:·—– ") + "…"         # (committee.js clipDescription)
        summary_es = ("La Orientación Central de NETA 65 para RSG y MCD. Ven en persona o únete por Zoom, que abre a las "
                      "12:45 p. m. Todos son bienvenidos. Agenda (programa), en un documento de Word.")
        cut_es = (lead + " — " + summary_es)[:159].rsplit(" ", 1)[0].rstrip(",;:·—– ") + "…"
        r = run_js(self, LLMS_JS, data={
            "said": [
                # a sentence broken across two lines: ONE sentence, as plainLine reads it — it goes whole
                ["Join us on Zoom. Meeting ID\n858 8611 9524 is the one. Bring a friend.", []],
                ["Come early.\n\nPasscode 748714.\n\nAll &amp; welcome.", []],
                ["Join with 858 8611 9524. Welcome.", ["85886119524"]],
            ],
            "md": "Hi. [Agenda](https://docs.google.com/document/d/x/edit) (a Word document). "
                  "[**Flyer**](https://example.org/f.pdf). ![a picture](https://example.org/p.png) [Meetings](/meetings/)",
            "full": [[cut, summary, ["Agenda"]], [cut, summary, []], [head, "", ["Agenda"]], [cut_es, summary_es, ["Agenda (programa)"]],
                     [cut, "Something else entirely.", ["Agenda"]]],
        })
        self.assertEqual(r["said"], ["Join us on Zoom. Bring a friend.", "Come early. All & welcome.", "Welcome."])
        self.assertEqual(r["words"], ["Agenda", "Flyer"])
        made, kept, uncut, made_es, other = r["full"]
        self.assertTrue(made.startswith(cut[:-1]))
        self.assertTrue(made.endswith("All NETA 65 AA members are welcome."), made)
        self.assertTrue(kept.endswith("Agenda (a Word document)."), kept)             # (no link words given)
        self.assertEqual(uncut, head)                                                  # (a description never cut)
        self.assertTrue(made_es.startswith(cut_es[:-1]))
        self.assertTrue(made_es.endswith("Todos son bienvenidos."), made_es)
        # a head it cannot make again (another summary): what the head kept, back to its last whole sentence
        self.assertTrue(cut.startswith(other) and other.endswith("."), other)

    def test_a_description_cut_after_a_whole_sentence_is_made_again(self):
        """(round 50's acceptance) clipDescription ends a long description at a whole sentence, with no "…": the
        line is still the whole text — the Spring ACM's lost "The host group and the venue will be announced." — and a
        series' line (`given`: its rule with its usual time and where) is made from its parts."""
        lead = "Sunday, April 11, 2027 · 12:00 – 5:00 PM CDT · Venue to be announced"
        summary = ("NETA 65's spring Area Committee Meeting (ACM), three weeks after the Spring Assembly. The host group and "
                   "the venue will be announced.")
        kept = lead + " — " + summary.split(". ")[0] + "."
        rule = "Every fourth Thursday of the month · 2:00 – 3:00 PM Central time · Online on Zoom"
        r = run_js(self, LLMS_JS.replace("L.fullText(desc, after, labels)", "L.fullText(desc, after, labels, input.given[i] || '')")
                   .replace("input.full.map(([desc, after, labels]) =>", "input.full.map(([desc, after, labels], i) =>"),
                   data={"said": [], "md": "", "given": ["", "", rule],
                         "full": [[kept, summary, []], [lead + " — " + summary, summary, []],
                                  ["Next: Wednesday, December 16, 2026 (instead of Thursday, December 24; time not announced).",
                                   "In Spanish, open to all.", []]]})
        made, same, series = r["full"]
        self.assertEqual(made, lead + " — " + summary)
        self.assertEqual(same, lead + " — " + summary, "a description never cut stays as it is")
        self.assertEqual(series, rule + " — In Spanish, open to all.")


# ======================================================================================= content-14 and ai-3: llms.txt
@needs_build(fresh_build(), "no fresh build (npx @11ty/eleventy) to check")
class LlmsTxt(unittest.TestCase):
    def test_the_weekly_open_meetings(self):
        # (the day's meetings: data/site/weekly_open.json — tests/test_r35_head.py checks the lines' form on its build)
        items = [it for it in json.loads(read("data", "site", "weekly_open.json"))["items"]
                 if it.get("kind") == "meeting" and it.get("status") != "gone"]
        for rel, lang in (("llms.txt", "en"), ("es/llms.txt", "es")):
            text = built(rel)
            with self.subTest(file=rel):
                for it in items:
                    title = it["i18n"]["title"][lang]
                    name = re.sub(r"\s*\((?:in (?:English|Spanish)|en (?:inglés|español))\)$", "", title)
                    line = next((ln for ln in text.split("\n") if ln.startswith(f"- {name}: ")), None)
                    self.assertIsNotNone(line, name)
                    when = it["i18n"]["when"][lang]
                    self.assertIn(when[0].lower() + when[1:] if lang == "es" else when, line)
                    language = {"en": {"en": "in English", "es": "in Spanish"}, "es": {"en": "en inglés", "es": "en español"}}
                    self.assertIn(language[lang][it["lang"]], line)
                    for v in (it["extra"].get("zoom_id"), it["extra"].get("passcode")):
                        if v:
                            self.assertNotIn(str(v), text)

    def test_the_events_are_whole_sentences(self):
        for rel, head in (("llms.txt", "## Upcoming events"), ("es/llms.txt", "## Próximos eventos")):
            text = built(rel)
            if head not in text:
                continue
            lines = [ln for ln in text.split(head, 1)[1].split("\n## ", 1)[0].split("\n") if ln.startswith("- [")]
            with self.subTest(file=rel):
                for ln in lines:
                    self.assertNotRegex(ln, r"…$")
                    self.assertNotRegex(ln, r"\d–\d…")
                    self.assertRegex(ln, r"[.!?)»”]$", ln[-80:])


# ================================================================= second pass: perf-1 and uiux-12 on the day's build
DRIVE_PICTURE = re.compile(r"https://lh3\.googleusercontent\.com/[^\s\"'<>]+")


def drive_cover_index() -> dict:
    """data/site/drive.json's covers as committee.js driveCovers (the filter cmDriveCovers) reads them: "<pub>:<key>" → the first such
    picture's address (not gone, an https address), unchanged."""
    out: dict = {}
    for it in json.loads(read("data", "site", "drive.json")).get("items") or []:
        x = it.get("extra") or {}
        c, src = x.get("cover") or {}, str(x.get("thumb_url") or it.get("image") or "")
        if c.get("pub") and c.get("key") and it.get("status") != "gone" and src.startswith("https://"):
            out.setdefault(f"{c['pub']}:{c['key']}", src)
    return out


@needs_build(fresh_build(), "no fresh build (npx @11ty/eleventy) to check")
class Pass2Built(unittest.TestCase):
    def test_whats_new_asks_for_list_size_drive_pictures(self):
        # (perf-1) a 600 px flyer of 137 KB was shown 48×64: every Drive picture of the list's tiles (.cm-thumb, outside
        # any <template>) is asked for at 256 px (community.js listThumb) or less — the page's head may name a larger one
        from bs4 import BeautifulSoup
        for rel in ("whats-new/index.html", "es/whats-new/index.html"):
            tiles = [str(i.get("src") or "") for i in BeautifulSoup(built(rel), "lxml").select(".cm-thumb img")]
            with self.subTest(page=rel):
                self.assertTrue(tiles, "the list's tiles")
                for u in (t for t in tiles if DRIVE_PICTURE.fullmatch(t)):
                    m = re.search(r"=w(\d+)$", u)
                    self.assertTrue(m and int(m.group(1)) <= 256, u)

    def test_older_issues_take_the_committees_drive_cover(self):
        # (uiux-12) an older issue whose page at the magazine gave no cover: its Drive copy at 120 px
        covers = drive_cover_index()
        for rel in ("read-archive.json", "es/read-archive.json"):
            issues = json.loads(built(rel))["issues"]
            with self.subTest(file=rel):
                for it in issues:
                    drive = covers.get(f"{it['pub']}:{it['key']}")
                    if not drive:
                        continue
                    self.assertTrue(it.get("c"), f"{it['id']}: no cover, while the Drive has one")
                    if it["c"].startswith("https://"):
                        self.assertEqual(it["c"], re.sub(r"=w\d+$", "=w120", drive))
                    else:
                        self.assertRegex(it["c"], r"^/assets/")                 # the magazine's own, kept


# ================================================== uiux-12: read-archive.11ty.js on data of the test's own (templates)
def issue_story(pub: str, key: str) -> dict:
    lv = pub == "lv"
    return {"id": f"{pub}:{key}:s1", "source": "lavina" if lv else "grapevine", "kind": "article",
            "url": f"https://www.{'aalavina' if lv else 'aagrapevine'}.org/{'revista' if lv else 'magazine'}/{key}/s1",
            "title": f"A story of {key}", "lang": "es" if lv else "en", "date": f"{key}-01", "category": pub, "status": "ok",
            "extra": {"publication": pub, "issue_key": key, "issue_date": f"{key}-01", "pub_date": f"{key}-01"}}


def drive_cover(fid: str, pub: str, key: str, status: str = "ok", thumb: str | None = None) -> dict:
    return {"id": f"drive:{fid}", "source": "drive", "kind": "photo", "category": "photos", "status": status,
            "title": f"{pub} {key}", "date": f"{key}-01", "url": f"https://drive.google.com/file/d/{fid}/view",
            "image": f"https://lh3.googleusercontent.com/d/{fid}=w600",
            "extra": {"cover": {"pub": pub, "year": int(key[:4]), "month": int(key[5:]), "key": key},
                      "thumb_url": thumb if thumb is not None else f"https://lh3.googleusercontent.com/d/{fid}=w600"}}


# Grapevine's monthly issues of 2025 and 2026: the newest is the current one, the next 8 (SSR_ARCHIVE) are on the page,
# the 15 before them in /read-archive.json
GV_KEYS = [f"{y}-{m:02d}" for y in (2025, 2026) for m in range(1, 13)]
OWN_COVER = sorted(p.name for p in (ROOT / "src" / "assets" / "cache" / "articles").glob("*.webp")
                   if not p.name.endswith(".sm.webp"))[:1]
ARCHIVE_DATA = {
    "articles": {"updated": "2026-12-10T06:00:00Z",
                 "issues": [{"id": "gv:2025-05", "publication": "gv", "key": "2025-05",
                             "cover": f"/assets/cache/articles/{OWN_COVER[0]}" if OWN_COVER else ""}],
                 "items": [issue_story("gv", k) for k in GV_KEYS] + [issue_story("lv", "2026-11")]},
    "drive": {"updated": "2026-12-10T06:00:00Z", "items": [
        drive_cover("CoverJune2025aaaaaaaaaaaaaaaaaaaa", "gv", "2025-06"),          # no cover of its own: this one
        drive_cover("CoverMay2025bbbbbbbbbbbbbbbbbbbbb", "gv", "2025-05"),          # its own cover wins
        drive_cover("CoverApril2025ccccccccccccccccccc", "gv", "2025-04", status="gone"),
        drive_cover("CoverMarch2025ddddddddddddddddddd", "gv", "2025-03"),          # the first of two
        drive_cover("CoverMarch2025eeeeeeeeeeeeeeeeeee", "gv", "2025-03"),
        drive_cover("CoverFeb2025fffffffffffffffffffff", "gv", "2025-02", thumb="/not/an/address"),
        drive_cover("CoverNov2026ggggggggggggggggggggg", "gv", "2026-11"),          # on the page: not in the file
        drive_cover("CoverOct2026hhhhhhhhhhhhhhhhhhhhh", "gv", "2026-10"),          # on the page, the first of two
        drive_cover("CoverOct2026iiiiiiiiiiiiiiiiiiiii", "gv", "2026-10"),
        drive_cover("CoverSep2026jjjjjjjjjjjjjjjjjjjjj", "gv", "2026-09", status="gone"),
    ]},
}
ARCHIVE_JS = r"""
const os = await import("node:os");
process.env.ONLY = "read";        // read.njk and read-archive.11ty.js
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-read-archive-covers-"));
try {
  const pages = await new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js" }).toJSON();
  out(Object.fromEntries(["/read-archive.json", "/es/read-archive.json", "/read/", "/es/read/"].map((u) => [u, (pages.find((p) => p.url === u) || {}).content || ""])));
} finally { fs.rmSync(dir, { recursive: true, force: true }); }
"""


class OlderIssueCovers(unittest.TestCase):
    built: dict | None = None

    def files(self) -> dict:
        if OlderIssueCovers.built is None:
            import tempfile
            with tempfile.TemporaryDirectory(prefix="gv-read-archive-data-") as folder:
                for name, body in ARCHIVE_DATA.items():
                    Path(folder, name + ".json").write_text(json.dumps(body), encoding="utf-8")
                OlderIssueCovers.built = run_js(self, ARCHIVE_JS, now="2026-12-10T15:00:00Z", timeout=300,
                                                env={"SITE_DATA": folder, "WRITERS_ARCHIVE": ""})
        return OlderIssueCovers.built

    def test_the_drive_cover_where_the_magazine_gave_none(self):
        self.assertTrue(OWN_COVER, "a cached cover file to stand for a magazine's own")
        for url in ("/read-archive.json", "/es/read-archive.json"):
            data = json.loads(self.files()[url])
            got = {it["key"]: it.get("c") for it in data["issues"]}
            with self.subTest(file=url):
                self.assertEqual(sorted(got), sorted(GV_KEYS[:-9]))        # the 15 older ones (8 on the page, 1 current)
                self.assertEqual(got["2025-06"], "https://lh3.googleusercontent.com/d/CoverJune2025aaaaaaaaaaaaaaaaaaaa=w120")
                self.assertEqual(got["2025-05"], f"/assets/cache/articles/{OWN_COVER[0]}")
                self.assertIsNone(got["2025-04"])                          # its Drive picture is gone
                self.assertEqual(got["2025-03"], "https://lh3.googleusercontent.com/d/CoverMarch2025ddddddddddddddddddd=w120")
                self.assertIsNone(got["2025-02"])                          # no address of Google's
                self.assertIsNone(got["2025-01"])                          # none anywhere: the coloured bar

    def test_the_page_and_the_file_follow_one_rule(self):
        # (round-50 review) /read/'s own rows take their Drive covers through the same filter (cmDriveCovers) as the
        # file: the first of two, never a gone one, at 120 px, no referrer; a broken one hides itself in both places
        from bs4 import BeautifulSoup
        for url in ("/read/", "/es/read/"):
            soup = BeautifulSoup(self.files()[url], "lxml")
            rows = [r for r in soup.select("details.read-past") if r.find_parent("template") is None]
            imgs = [r.select_one("summary img.read-mini-cover") for r in rows]
            drive = [i for i in imgs if i is not None and "googleusercontent" in i["src"]]
            with self.subTest(page=url):
                self.assertEqual(len(rows), 8)
                self.assertEqual(sorted(i["src"] for i in drive),
                                 ["https://lh3.googleusercontent.com/d/CoverNov2026ggggggggggggggggggggg=w120",
                                  "https://lh3.googleusercontent.com/d/CoverOct2026hhhhhhhhhhhhhhhhhhhhh=w120"])
                for i in drive:
                    self.assertEqual(i.get("referrerpolicy"), "no-referrer")
                    self.assertIn("visibility='hidden'", i.get("onerror", ""))
                self.assertEqual(sum(i is None for i in imgs), 6)          # the others: the coloured bar
        page = self.files()["/read/"]
        older = re.search(r'<img :src="assetUrl\(is\.c\)"[^>]*>', page)
        self.assertTrue(older, "the older rows' cover")
        self.assertIn("if (/^https:/.test(is.c)) $el.style.visibility = 'hidden'", html.unescape(older.group(0)))


# ========================================================== content-4 (sync): an Instagram post's language, as shown
CAPTION = ("Important Update: 2027 Price Increase\n\nEffective January 4, 2027, AA Grapevine, Inc. will implement a price "
           "increase on Grapevine and La Viña books, as well as print and digital magazine subscriptions.\n\nThis adjustment "
           "will help us remain self-supporting while addressing the rising costs of paper, printing, and shipping.\n\nWe "
           "sincerely appreciate your continued support.\n\nRead more at the link in bio.\n\n///\n\nAviso importante: "
           "incremento de precios en 2027\n\nA partir del 4 de enero de 2027, AA Grapevine, Inc. incrementará los precios "
           "de los libros de Grapevine y La Viña, así como de las suscripciones a las revistas en sus formatos impreso y "
           "digital.\n\nEste ajuste nos permitirá continuar automanteniéndonos y hacer frente al aumento de los costos del "
           "papel, la impresión y el envío.\n\nAgradecemos sinceramente su continuo apoyo.\n\nLee más en el enlace de la "
           "biografía.\n\n///\n\nAvis important : augmentation des tarifs en 2027\n\nÀ compter du 4 janvier 2027, AA "
           "Grapevine, Inc. augmentera les prix des livres Grapevine et La Viña, ainsi que les tarifs des abonnements aux "
           "magazines en versions imprimée et numérique. Cet ajustement nous permettra de continuer à assurer notre "
           "autonomie financière tout en faisant face à la hausse des coûts du papier, de l’impression et de "
           "l’expédition. Nous vous remercions sincèrement de votre soutien continu. Lire la suite dans le lien en bio.")
ACCOUNTS = {"gv": {"name": "AA Grapevine", "username": "alcoholicsanonymous_gv"},
            "lv": {"name": "La Viña", "username": "alcoholicosanonimos_lv"}}


class InstagramLanguage(unittest.TestCase):
    def test_a_caption_in_three_languages_is_the_one_it_starts_in(self):
        from scripts.sync import instagram as I
        from scripts.sync.common import detect_lang
        self.assertEqual(detect_lang(I.clean_caption(CAPTION), "en"), "es")       # (the whole caption: how it went wrong)
        rec = I.new_post("DgnkHohDdux", "gv", "profile_embed", username="alcoholicsanonymous_gv", caption=CAPTION,
                         media_type="carousel", date="2026-12-06T19:05:30Z")
        item = I.build_item(rec, ACCOUNTS, None)
        self.assertEqual(item["title"], "Important Update: 2027 Price Increase")
        self.assertTrue(item["summary"].startswith("Important Update: 2027 Price Increase Effective January 4, 2027"))
        self.assertEqual(item["lang"], "en")
        # La Viña's post in Spanish first, then English: Spanish
        both = ("Aviso importante: incremento de precios en 2027. A partir del 4 de enero, los precios de los libros y de "
                "las suscripciones aumentan.\n\n///\n\nImportant Update: 2027 Price Increase. The prices of the books and "
                "the subscriptions go up.")
        rec = I.new_post("LVpost00001", "lv", "profile_embed", username="alcoholicosanonimos_lv", caption=both,
                         media_type="image", date="2026-12-06T19:05:30Z")
        self.assertEqual(I.build_item(rec, ACCOUNTS, None)["lang"], "es")
        # words that tell nothing: the account's language
        self.assertEqual(I.shown_lang("2027", "2027 💙", "es"), "es")
        self.assertEqual(I.shown_lang("", "", "en"), "en")

    def test_a_kept_item_is_judged_again_on_its_words(self):
        # the next run without the caption (caption_known: an earlier run read it) keeps the item's words — and judges
        # their language again: the item stored as Spanish on 2026-12-06 becomes English
        from scripts.sync import instagram as I
        prev = {"id": "ig:DgnkHohDdux", "title": "Important Update: 2027 Price Increase", "lang": "es", "tags": [],
                "summary": I.summary_from_caption(I.clean_caption(CAPTION)), "date": "2026-12-06T19:05:30Z",
                "extra": {"account": "gv", "caption_known": True, "media_type": "carousel", "strategy": "profile_embed"}}
        rec = I.new_post("DgnkHohDdux", "gv", "profile_embed", media_type="carousel")
        item = I.build_item(rec, ACCOUNTS, prev)
        self.assertEqual((item["title"], item["summary"], item["lang"]), (prev["title"], prev["summary"], "en"))
        # words that tell nothing keep the language they had
        prev2 = dict(prev, title="2027", summary="2027 💙", lang="es")
        self.assertEqual(I.build_item(rec, ACCOUNTS, prev2)["lang"], "es")

    def test_a_whole_run_judges_the_posts_it_did_not_fetch(self):
        # build_item sees only today's listing (the profile embed's 6 newest per account) and the posts that still miss
        # something; ig:DgnkHohDdux (Dec 6) is neither — merge_items carries it over as stored. A whole run of main()
        # (tests/test_instagram.py's offline Instagram) on a stored post that is NOT in today's listing, caption known,
        # picture and type there (nothing to enrich): its language is judged again all the same.
        import test_instagram as TI
        from scripts.sync import common
        from scripts.sync import instagram as I
        TI.Removal.setUp(self)                         # a temporary raw folder: today's 6 listed posts + 3 older ones
        raw = self.tmp / "raw" / "instagram.json"
        env = json.loads(raw.read_text(encoding="utf-8"))
        old, quiet = TI.OLDER
        summary = I.summary_from_caption(I.clean_caption(CAPTION))
        for it in env["items"]:
            if it["extra"]["shortcode"] == old:        # as the run of 2026-12-06 stored it
                it.update(title="Important Update: 2027 Price Increase", summary=summary, lang="es")
            elif it["extra"]["shortcode"] == quiet:    # words that tell nothing: the language it had stays
                it.update(title="2027", summary="2027 💙", lang="es")
        raw.write_text(json.dumps(env), encoding="utf-8")
        prev = {i["extra"]["shortcode"]: i for i in env["items"]}
        self.assertFalse(I.needs_enrichment(I.new_post(old, "gv", "known", media_type="image", stub=True), prev[old]))
        web = TI.FakeInstagram()
        with mock.patch.object(I, "PoliteSession", lambda **kw: web):
            I.main(["--account", "gv", "--manual-file", str(self.tmp / "none.yml"), "--no-enrich"])
        self.assertEqual(web.embeds, [], "no post fetched on its own")
        by = {i["extra"]["shortcode"]: i for i in common.load_raw("instagram")["items"]}
        self.assertNotIn(old, TI.LISTED)
        self.assertEqual((by[old]["title"], by[old]["summary"], by[old]["lang"]),
                         ("Important Update: 2027 Price Increase", summary, "en"))
        self.assertEqual(by[quiet]["lang"], "es")
        self.assertEqual({by[sc]["lang"] for sc in TI.LISTED}, {"en"})
        # the helper alone: an empty caption's post (its account's words) and an unknown caption are left as they are
        items = [{"id": "ig:a", "title": "La Viña en Instagram", "summary": "", "lang": "es", "category": "lv",
                  "extra": {"caption_known": True}},
                 {"id": "ig:b", "title": "AA Grapevine on Instagram", "summary": "Aviso importante: los precios suben",
                  "lang": "en", "category": "gv", "extra": {"caption_known": False}},
                 {"id": "ig:c", "title": "Aviso importante", "summary": "Aviso importante: los precios de los libros suben",
                  "lang": "en", "category": "gv", "extra": {"caption_known": True}}]
        self.assertEqual(I.rejudge_langs(items), ["ig:c"])
        self.assertEqual([i["lang"] for i in items], ["es", "en", "es"])


# ========================================================== content-7 (sync): a moved date takes no regular flyer
def lv_listing(start: str, all_day: bool) -> dict:
    """La Viña's calendar listing of its monthly workshop (data/raw/events_external.json), in the series' Zoom room."""
    return {"id": f"ev:lvcal:{re.sub(r'[^0-9]', '', start)[:12]}", "source": "calendar", "kind": "event",
            "url": f"https://www.aalavina.org/get-involved/events/{start[:10]}/taller-mensual-lv", "title": "Taller Mensual LV",
            "summary": "", "lang": "es", "date": start, "first_seen": "2026-11-10T16:33:51Z", "image": None, "tags": ["online"],
            "category": "lv-calendar", "status": "ok",
            "extra": {"start": start, "end": None, "all_day": all_day, "location": "Zoom", "city": None, "state": None,
                      "online_url": None, "platform": "Zoom", "flyer_url": None, "flyer_thumb": None, "scope": "online",
                      "online": True, "site": "lavina"}}


class MovedDateFlyer(unittest.TestCase):
    """The real config/site.yml's La Viña monthly workshop (on the 4th Thursday, 2–3 PM Central, Dec 24, 2026 skipped,
    whatever day the settings give it today: test_r33c_seriesflyer's RULE) and its
    regular flyer ("… - jueves, 3 p. m. (hora del Este), por Zoom": tests/test_r33c_seriesflyer.py)."""

    def moved(self, listing: dict, *flyers: dict) -> dict:
        import test_r33c_seriesflyer as S
        listing["extra"]["online_url"] = S.LV.get("online_url")
        _ctx, evs = S.build(drive=list(flyers) or [S.SERIES_FLYER], events_external=[listing])
        ev = next(e for e in evs if e["id"] == listing["id"])
        self.assertEqual(ev["extra"].get("series_of"), S.KEY)            # (taken in as December's date of the series)
        return ev

    def test_another_weekday_or_time_takes_no_regular_flyer(self):
        # Wednesday, Dec 16, 2026, the day only (as La Viña lists it) or at the usual time, or a Thursday at another
        # time: not the Thursday 2 PM Central flyer
        for listing in (lv_listing("2026-12-16", True), lv_listing("2026-12-16T20:00:00Z", False),
                        lv_listing("2026-12-17T21:00:00Z", False)):
            with self.subTest(start=listing["extra"]["start"]):
                self.assertIsNone(self.moved(listing)["extra"].get("flyer_url"))

    def test_the_series_weekday_and_time_keeps_it(self):
        # Thursday Dec 17 at 2:00 PM Central, or that Thursday with no time (nothing says its time changed: as
        # test_recurring_events and test_r33c_seriesflyer pin for Thursday, Nov 19)
        import test_r33c_seriesflyer as S
        for listing in (lv_listing("2026-12-17T20:00:00Z", False), lv_listing("2026-12-17", True)):
            with self.subTest(start=listing["extra"]["start"]):
                ev = self.moved(listing)
                self.assertEqual(ev["extra"]["flyer_url"], f"https://drive.google.com/file/d/{S.SERIES_FLYER_ID}/view")

    def test_a_flyer_of_its_month_still_goes(self):
        import test_r33c_seriesflyer as S
        month = S.drive_file("Taller Mensual y Virtual de La Viña - diciembre 2026.png", "MonthFlyerDec2026xxxxxxxxxxxxxxx",
                             "Taller Mensual y Virtual de La Viña - diciembre 2026", event_month="2026-12")
        ev = self.moved(lv_listing("2026-12-16", True), S.SERIES_FLYER, month)
        self.assertEqual(ev["extra"]["flyer_url"], "https://drive.google.com/file/d/MonthFlyerDec2026xxxxxxxxxxxxxxx/view")

    def test_pick_flyer(self):
        from scripts.sync import build_data as B
        flyers = [{"id": "d", "reach": ("day", "2026-12-16")}, {"id": "m", "reach": ("month", "2026-11")},
                  {"id": "a", "reach": ("all", "")}]
        self.assertEqual([(B.pick_flyer(flyers, d) or {}).get("id") for d in ("2026-12-16", "2026-11-19", "2027-01-28")],
                         ["d", "m", "a"])
        self.assertEqual([(B.pick_flyer(flyers, d, regular=False) or {}).get("id") for d in ("2026-12-16", "2026-11-19", "2027-01-28")],
                         ["d", "m", None])


# ================================================ content-12 (sync): the 2027 price release says what it is, in both
class PriceReleaseTitle(unittest.TestCase):
    def test_the_release_and_its_spanish_edition(self):
        from scripts.sync import crawl_rules as R
        en = "https://www.aagrapevine.org/sites/default/files/2026-12/2027-Price-Increase-Release_anncmt.pdf"
        es = "https://www.aagrapevine.org/sites/default/files/2026-12/ESPANOL__2027-Price-Increase-Release_anncmt.pdf"
        t_en, t_es = R.TITLE_OVERRIDES.get(R.filename_of(en)), R.TITLE_OVERRIDES.get(R.filename_of(es))
        self.assertEqual(t_en, "AA Grapevine 2027 price increase (news release)")
        self.assertEqual(t_es, "Aumento de precios de AA Grapevine en 2027 (comunicado de prensa)")
        self.assertEqual((R.title_language(t_en, "en"), R.title_language(t_es, "es")), ("en", "es"))
        # (each the other's translation in data/translations/overrides.yml: PriceReleaseOverrides, a content test)
        # and never an "old price sheet" (pdf_curate rule e: a title naming the new prices' year)
        items = [doc("x", t_en, "2026-12-04"), doc("y", t_es, "2026-12-04", lang="es")]
        self.assertEqual(P.mark_old_prices(items, CHANGES, "2026-12-14"), 0)


class PriceReleaseOverrides(unittest.TestCase):
    """(round 50's acceptance: apart from PriceReleaseTitle, the code's test) The release's two titles each the other's
    translation, never machine-made — data/translations/overrides.yml, the committee's file: a content test
    (scripts/ops/gate_tests.py CONTENT_TESTS)."""

    def test_each_the_others_translation(self):
        t_en = "AA Grapevine 2027 price increase (news release)"          # (crawl_rules.TITLE_OVERRIDES: PriceReleaseTitle)
        t_es = "Aumento de precios de AA Grapevine en 2027 (comunicado de prensa)"
        ov = yaml.safe_load(read("data", "translations", "overrides.yml"))
        self.assertEqual((ov[t_en], ov[t_es]), ({"es": t_es}, {"en": t_en}))


# ======================================= Fort Worth's Spanish intergroup office: one name in Spanish (the owner, 2026-12-14)
FW_JS = r"""
const C = await imp("eleventy/filters/committee.js");
// (a hand-written event as normalizeEvents passes it: its record — category and extra — under item)
const ev = { category: "manual", item: { category: "manual", extra: { organizer: "Fort Worth Spanish Intergroup",
                                                                      organizer_url: "https://aaftworthhispano.org/" } } };
const org = C.eventOrganizer(ev, {}, "es");
out({ es: org.name, en: C.eventOrganizer(ev, {}, "en").name, the: C.organizerArticle(org.name, "es") });
"""
FW_OLD = "Oficina Intergrupal de Fort Worth"


FW_NAME = "Oficina Intergrupal Hispana de Fort Worth"


class FortWorthOrganizer(unittest.TestCase):
    """(round 50's acceptance: apart from FortWorthOffice, the committee's files) The code's name for the office."""

    def test_the_events_organizer_in_spanish(self):
        # the events' organizer on a Spanish page (committee.js ORGANIZER_NAMES): the owner's words, "la" before them
        r = run_js(self, FW_JS)
        self.assertEqual((r["es"], r["en"], r["the"]), (FW_NAME, "Fort Worth Spanish Intergroup", "la"))


class FortWorthOffice(unittest.TestCase):
    """The committee's files say the same name — a content test (scripts/ops/gate_tests.py CONTENT_TESTS)."""

    def test_the_offices_card_and_the_events_say_the_same_name(self):
        cfg = yaml.safe_load(read("config", "site.yml"))
        name = next(f["name"] for f in cfg["meetings"]["feeds"] if f.get("id") == "aaftworthhispano")
        self.assertEqual(name, FW_NAME)
        # the Dec 22 meeting's own Spanish words (build_data → data/site/events.json at the next update) — while the
        # committee keeps its file (a past event's file may go one day; the scan below still covers every other)
        dec22 = ROOT / "content" / "events" / "2026-12-22-lv-intergroup-meeting-fort-worth.md"
        if dec22.is_file():
            front = yaml.safe_load(dec22.read_text(encoding="utf-8").split("---")[1])
            self.assertIn(f"en la {name} (3224 W Seminary Dr)", front["summary_es"])
            self.assertTrue(front["location_es"].startswith(f"{name}, 3224 W Seminary Dr"))
        # and the other name nowhere the site is made from (the robot's data/site follows at its next run)
        for folder in ("config", "content/events", "eleventy", "src", "data/translations"):
            for p in (ROOT / folder).rglob("*"):
                # (never the robot's machine translations, data/translations/cache.json: its own to rewrite)
                if p.name == "cache.json" and p.parent.name == "translations":
                    continue
                if p.is_file() and p.suffix in (".yml", ".md", ".js", ".njk", ".json", ".html"):
                    with self.subTest(file=str(p.relative_to(ROOT))):
                        self.assertNotIn(FW_OLD, p.read_text(encoding="utf-8", errors="replace"))


if __name__ == "__main__":
    unittest.main()
