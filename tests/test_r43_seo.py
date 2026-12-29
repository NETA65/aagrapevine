"""Round 43 · every page may be found (the owner: "remove all noindex" — Google Search Console listed more than 200 pages
as "Excluded by 'noindex' tag"): the events' pages, the forwarding pages at old addresses, /status/ and the 404 page.
The event pages' heads and sections: tests/test_r37_event_pages.py; the [seo] check: tests/test_seo_sitemap.py and
tests/test_r35_head.py; the heads of every page: tests/test_seo_head.py; the Events: tests/test_seo_events.py.

  * DatesAround  — a date's page of a monthly series lists the dates around its own (eleventy/event-page-model.js
                   dateChips — since round 54 chips: the date before it, its own, marked and no link, the three after
                   it; until then six cards): always its own among them; a date that is over: its own and the series'
                   next ones. Its "More events" names the events nearest to its own day within a month of it
                   (comingNear), one of each other series — since round 54 every event's page does, an event of no
                   series too —, and its own month's committee meeting (meetingOfMonth). The series' page: its next
                   date as a card, every date to come (each link saying its year and its series to who hears only its
                   words) and the past ones that still have a page.
  * Pictures     — the share picture of an online meeting (the Grapevine Meeting, La Viña's workshop, a committee
                   meeting) is never its flyer, which prints how to join; a workshop at a place, a hybrid one too, keeps
                   its flyer.
  * Words        — descriptions: an online event says "Online on <platform>", never a place that only says how to join;
                   an event with no summary says its name and whose calendar it is from; no two pages of a language
                   share one. A place's own words never carry a meeting ID into the lede or the Details. A city alone
                   is a place — its Details' "Where", with a map — but no address to give Directions to (round 54:
                   the lede no longer names the place: "in El Paso", "at <venue>").
  * OwnHeads     — three events with one very long name on one day, cancelled events of one name and day, two cancelled
                   dates of one series: each page its own title and description (uniqueHeads).
  * TitlesWithoutJoin — an event's title never gives how to join (committee.js tidyBrackets, the reminders' rule): not in
                   its page's heads, a cancelled notice, a list, the search; one that was nothing else says "Online on
                   Zoom"; a place that only says how to join is in none of them either. The readable address neither.
  * Resources    — "Current offers" leads to the Shop itself, whose #offers section comes and goes with the stores' offers.
  * Language     — a listing on Grapevine's calendar whose own words are Spanish is never called "English" beside its "ES".
  * PastRows     — /events/' "Past events" has a series' past dates only when the series has no page to list them.
  * HeadTitles   — an ordinary page's name in its tab, in search results and on its share card: the string
                   "headtitle.<its titleKey>" (src/_i18n/headtitle.json), which a page really has, longer and plainer than
                   the menu's word, short enough for a search result and its own in each language; the site's name once.
  * EventTitles  — an event's: the month in short when its title is long (the day within the first 70 characters), the
                   tail saying AA; the pictures' words (a flyer tile, an Instagram post; a picture beside its title).
  * EventList    — /events/' ItemList (eleventy/filters/event-links.js eventListLd): each event's and series' page once.
  * Search       — the [search] check: a date of a monthly series is found by its series' page (or by another of its
                   dates), one that is over is not looked for, any other page the sitemap lists must be found.
  * Stubs        — the forwarding pages' templates: one shared head (partials/redirect-head.njk), the words of the page
                   they lead to (its titleKey and descKey), never a robots meta, never in the sitemap or the collections.
  * OldSite      — the page for the committee's first site (docs/redirect-old-site, uploaded by hand: documentation,
                   scripts/ops/gate_tests.py CONTENT_TESTS): straight to the live address, with its canonical,
                   description and share tags; one h1.
  * Built        — a whole build (tests/built_site.py: after one on a computer, and in the Code check's build job): no
                   page carries a noindex; the sitemap lists every page but the stubs, the 404s and Google's file; every
                   page it lists is reached by plain links from its language's home page in at most 4 steps; nothing
                   links a stub, a 404 page or a page that is not there, and an event's page no section that is not
                   there; a content picture has words (or stands in what screen readers skip); each stub has its
                   target's head; every h1,
                   title and description its own in a language; the structured data is sound (an Event only at a street
                   address, at its page's own address; the breadcrumb the visible one's).

    python -m unittest tests.test_r43_seo -v          (Built: GV_BUILT_SITE=<a build folder>)
"""
from __future__ import annotations

import html
import json
import re
import sys
import unittest
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from built_site import SITE as SITE_DIR, needs_build  # noqa: E402
from nodejs import run_js  # noqa: E402
from test_r37_spine import BUILT, CW, CW_PLACE, GVM, SAT, SITE, WED, at, item, nth_weekday, place, series_date  # noqa: E402

BASE = "https://x.test"
TYLER = place("Grupo Uno", "100 Main St", "Tyler", "75702")


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


CW_DAYS = [nth_weekday(2099, m, SAT, 2) for m in range(1, 13)]          # twelve Saturdays to come (the first: BUILT's day)
CW_PAST = [nth_weekday(2098, m, SAT, 2) for m in (11, 12)]
ROOM = "https://meet.google.com/abc-defg-hij"
DRIVE = "https://drive.google.com/file/d/1AbCdEfGhIjKlMnOpQrSt/view"

MODEL_JS = r"""
const M = await imp("eleventy/event-page-model.js");
const site = input.site;
const full = { db: { events: { items: input.items, cancelled: [] }, drive: { items: [] }, pdfs: { items: [] },
                     announcements: { items: [] }, articles: { items: [], issues: [] } },
               site, languages: ["en", "es"], presentations: { decks: [], problems: [] }, orientation: { lessons: [] }, carry: {}, monthlyKeys: [] };
const d = M.eventPageData(full);
// (round 54: the model's keys — `chips`, a date among its neighbours; `nextDate`, a series' next date; `more`, the ONE
// list of other events — until then dates / datesNear, coming / comingNear)
const of = (p) => ({ path: p.path, tier: p.tier || "hub", ld: !!p.ld, title: p.head.title, description: p.head.description,
  picture: p.head.ogImage ? p.head.ogImage.src : "", hero: p.m.hero,
  chips: (p.m.chips || []).map((x) => ({ href: x.href, current: x.current, label: x.label, tail: x.tail, iso: x.iso, moved: !!x.moved })),
  banner: p.m.banners.past, seriesHref: p.m.seriesHref || "",
  nextDate: p.m.nextDate ? { href: p.m.nextDate.href, tag: p.m.nextDate.tag, title: p.m.nextDate.title, location: p.m.nextDate.location } : null,
  past: p.m.pastDates,
  every: p.m.every ? p.m.every.years.flatMap((y) => y.dates.map((x) => ({ href: x.href, words: x.label + x.tail }))) : [],
  more: p.m.more.map((x) => ({ href: x.href, tag: x.tag })), meeting: p.m.meeting, lede: p.m.lede, facts: p.m.facts,
  crumbs: p.m.crumbs, directions: p.m.directions || "" });
out({ pages: Object.fromEntries([...d.pages, ...d.hubs].map((p) => [p.path, of(p)])) });
"""


def items() -> list:
    cw = [series_date("citywide-dallas", d, "17:30", "19:30", "GV/LV booth at CityWide Test", rule=CW, location=CW_PLACE, host="neta",
                      title_es="Mesa de GV/LV en CityWide Test", past=d.year == 2098) for d in CW_PAST + CW_DAYS]
    gvm = [series_date("grapevine-meeting", nth_weekday(2099, m, WED, 1), "19:00", "20:00", "Grapevine Meeting", rule=GVM, host="neta",
                       summary="We listen to a story from Grapevine.", online_url=ROOM, platform="Google Meet", meeting_id="abc-defg-hij",
                       online=True, flyer_url=DRIVE) for m in (2, 3, 4)]
    return cw + gvm + [
        item("2099-02-07-ws", "Test Writing Workshop", at(date(2099, 2, 7), "10:00"), at(date(2099, 2, 7), "12:00"), tags=["workshop"],
             flyer_url=DRIVE, online_url="https://us02web.zoom.us/j/1234567890", platform="Zoom", **TYLER),
        # two online events of one day, one summary: one description each
        *[item(f"2099-02-20-talk-{n.lower()}", f"Sharing Session {n}", at(date(2099, 2, 20), "10:00"), at(date(2099, 2, 20), "12:00"),
               summary="Share your story.", online_url="https://us02web.zoom.us/j/1234567890", platform="Zoom") for n in ("One", "Two")],
        # from the magazines' calendars, no summary; La Viña's online one gives its room as its place
        {**item("2099-03-01-roundup", "Test Roundup", "2099-03-01", "2099-03-01", category="gv-calendar", source="calendar",
                ident="ev:gvcal:roundup", url="https://www.aagrapevine.org/events/roundup", location="El Paso, Texas"), "summary": ""},
        {**item("2099-03-02-virtual", "Reunión Virtual", at(date(2099, 3, 2), "19:00"), at(date(2099, 3, 2), "20:00"), category="lv-calendar",
                source="calendar", ident="ev:lvcal:virtual", url="https://www.aalavina.org/events/virtual", scope="online",
                location="Zoom ID: 815 9593 1777 Código: 1234", platform="Zoom"), "summary": ""},
        # a dated flyer's event of ours, no summary
        {**item("2099-03-05-visit", "Committee Visit", at(date(2099, 3, 5), "10:00"), at(date(2099, 3, 5), "11:00"), **TYLER), "summary": ""},
    ]


class Model(unittest.TestCase):
    r: dict | None = None

    def pages(self) -> dict:
        if Model.r is None:
            Model.r = run_js(self, MODEL_JS, data={"items": items(), "site": SITE}, now=BUILT)["pages"]
        return Model.r


class DatesAround(Model):
    def date_page(self, i: int, pre: str = "") -> dict:
        return self.pages()[f"{pre}/events/ev-recurring-citywide-dallas-{CW_DAYS[i].isoformat()}/"]

    def test_the_dates_around_its_own(self):
        n = len(CW_DAYS)
        hrefs = [f"/events/ev-recurring-citywide-dallas-{d.isoformat()}/" for d in CW_DAYS]
        hub = self.pages()["/events/series/citywide-dallas/"]
        all_ = [x["href"] for x in hub["every"]]
        self.assertEqual(all_, hrefs)
        # (round 54) as chips: the date before it — for the first date to come the newest one that is over, while it has
        # a page —, its own (marked, never a link to the page one is on), the three after it; until then six cards
        before = f"/events/ev-recurring-citywide-dallas-{CW_PAST[1].isoformat()}/"
        for i in range(n):
            with self.subTest(i=i):
                p = self.date_page(i)
                self.assertEqual(all_[i], p["path"])
                own = [x for x in p["chips"] if x["current"]]
                self.assertEqual([(x["href"], x["iso"][:10]) for x in own], [("", CW_DAYS[i].isoformat())], "its own among them, marked")
                self.assertEqual([x["href"] for x in p["chips"]], [all_[i - 1] if i else before, "", *all_[i + 1:i + 4]])
                self.assertIsNone(p["banner"], "still to come: no banner")
                self.assertEqual(p["seriesHref"], "/events/series/citywide-dallas/", "\"All dates\": its series' page")
        # two pages of the series never list the same dates
        self.assertNotEqual([x["href"] for x in self.date_page(4)["chips"]], [x["href"] for x in self.date_page(5)["chips"]])
        # a chip's words: its day without the day of the week (every date of a series shares it), with its year only when
        # it is not the page's own date's; who hears only the link hears the year and the series
        first, d0, d1 = self.date_page(0)["chips"], CW_PAST[1], CW_DAYS[0]
        self.assertEqual([(x["label"], x["tail"]) for x in first[:2]],
                         [(f"{d0:%b} {d0.day}, 2098", " — GV/LV booth at CityWide Test"),
                          (f"{d1:%b} {d1.day}", ", 2099 — GV/LV booth at CityWide Test")])
        # in Spanish the Spanish pages
        es = self.date_page(5, "/es")["chips"]
        self.assertEqual(len(es), 5)
        self.assertTrue(all(x["href"].startswith("/es/events/") for x in es if not x["current"]))
        self.assertTrue(all(x["tail"].startswith(" de 2099 — Mesa de GV/LV en CityWide Test") for x in es), es)
        # (round 54's review) in Spanish ONE written short date — "13 dic", with its year "13 dic de 2098" — on a date's
        # page and on its series' page alike (there were three: "sáb, 9 ene", "sáb, 12 de dic de 2026", "12 dic de
        # 2026"), and ONE spoken pattern for who hears the link alone: "… de 2099 — <the series>", never ", 2099"
        es0 = self.date_page(0, "/es")["chips"]
        self.assertEqual([(x["label"], x["tail"]) for x in es0[:2]],
                         [(f"{d0.day} dic de 2098", " — Mesa de GV/LV en CityWide Test"), (f"{d1.day} ene", " de 2099 — Mesa de GV/LV en CityWide Test")])
        hub_es = self.pages()["/es/events/series/citywide-dallas/"]
        self.assertEqual(hub_es["every"][0]["words"], f"sáb, {d1.day} ene de 2099 — Mesa de GV/LV en CityWide Test")
        self.assertEqual([x["words"] for x in hub_es["every"] if ", 2099" in x["words"]], [], "no English \", 2099\" in a Spanish link's words")
        self.assertEqual(hub_es["past"][0]["label"], f"sáb, {d0.day} dic de 2098", "a past date: the same short date, its day of the week and its year")
        # an event of no series, and a series' own page: no chips
        self.assertEqual((self.pages()["/events/2099-02-07-ws/"]["chips"], self.pages()["/events/2099-02-07-ws/"]["seriesHref"], hub["chips"]),
                         ([], "", []))

    def test_what_is_around_a_date(self):
        # March's Saturday: the Grapevine Meeting's March date (Mar 4; never two of its dates), the events of those days
        more = lambda page: [x["href"] for x in page["more"]]  # noqa: E731
        p = self.date_page(2)                                                    # (Saturday, March 14, 2099)
        self.assertEqual(more(p), ["/events/ev-lvcal-virtual/", "/events/ev-recurring-grapevine-meeting-2099-03-04/", "/events/2099-03-05-visit/"])
        far = self.date_page(11)
        self.assertEqual(more(far), [], "nothing within a month of it: none, never the nearest of the year before")
        self.assertEqual(more(self.date_page(3)), ["/events/ev-recurring-grapevine-meeting-2099-04-01/"], "(April 11)")
        # (round 54) an event of no series: the events nearest to ITS day too — the other events of no series among them
        # (until then the site's next three; the first rework listed the monthly series' dates alone) —, one date of
        # each series, in date order, never itself
        ws = self.pages()["/events/2099-02-07-ws/"]
        self.assertEqual(more(ws), ["/events/ev-recurring-grapevine-meeting-2099-02-04/", "/events/ev-recurring-citywide-dallas-2099-02-14/",
                                    "/events/2099-02-20-talk-one/"])
        self.assertEqual(more(self.pages()["/events/2099-03-05-visit/"]),
                         ["/events/ev-gvcal-roundup/", "/events/ev-lvcal-virtual/", "/events/ev-recurring-grapevine-meeting-2099-03-04/"])
        for u, page in self.pages().items():
            with self.subTest(more=u):
                self.assertLessEqual(len(page["more"]), 4)
                self.assertNotIn(page["path"], more(page))
                self.assertEqual(len(more(page)), len(set(more(page))))
                self.assertTrue(all(h.startswith("/es/events/") == u.startswith("/es/") for h in more(page)))
        # a date that is over (no other event of its kind, to come or over): what is coming up — the lists' next three
        over = self.pages()[f"/events/ev-recurring-citywide-dallas-{CW_PAST[1].isoformat()}/"]
        self.assertEqual(more(over), ["/events/ev-recurring-grapevine-meeting-2099-02-04/", "/events/2099-02-07-ws/", "/events/2099-02-20-talk-one/"])
        self.assertEqual(more(over), more(self.pages()["/events/series/citywide-dallas/"]), "as its series' page")

    def test_the_committee_meeting_of_its_month(self):
        # (never the NEXT meeting in the line under "More events": January 2099's, with no year, on the page of a day of December)
        sp = lambda s: re.sub(r"[\u2009\u202f]", " ", s)  # noqa: E731
        m = self.date_page(11)["meeting"]
        day = nth_weekday(2099, 12, WED, 3)
        self.assertEqual((sp(m["when"]), m["href"]), (f"Wednesday, December {day.day}, 2099, 7:00 – 8:00 PM CST",
                                                      f"/events/series/committee-meeting/#ev-committee-{day.isoformat()}"))
        es = self.date_page(11, "/es")["meeting"]
        self.assertTrue(es["when"].startswith(f"miércoles, {day.day} de diciembre de 2099, "), es["when"])
        self.assertTrue(es["href"].startswith("/es/events/series/committee-meeting/#"))
        # (round 54) an event of no series still to come: the meeting of ITS month too (until then the next meeting)
        feb = nth_weekday(2099, 2, WED, 3)
        ws = self.pages()["/events/2099-02-07-ws/"]["meeting"]
        self.assertEqual((sp(ws["when"]), ws["href"]), (f"Wednesday, February {feb.day}, 2099, 7:00 – 8:00 PM CST",
                                                        f"/events/series/committee-meeting/#ev-committee-{feb.isoformat()}"))
        # a date that is over, and a series' page: the next meeting (the line the browser rolls on), as before
        for u in (f"/events/ev-recurring-citywide-dallas-{CW_PAST[1].isoformat()}/", "/events/series/citywide-dallas/"):
            self.assertEqual(set(self.pages()[u]["meeting"]), {"when", "start"})
        page = read("src", "_includes", "partials", "event-page.njk")
        self.assertIn('href="{{ nm.href }}">{{ "evpage.sec.month_meeting" | t(lang, { when: nm.when }) }}</a>', page)

    def test_a_date_that_is_over(self):
        p = self.pages()[f"/events/ev-recurring-citywide-dallas-{CW_PAST[1].isoformat()}/"]
        hub = self.pages()["/events/series/citywide-dallas/"]
        self.assertEqual((p["tier"], p["ld"]), ("past", False))
        # (round 54) its own, marked (no link), then the series' next three dates
        self.assertEqual([(x["href"], x["current"]) for x in p["chips"]], [("", True), *((x["href"], False) for x in hub["every"][:3])])
        # (round 54's review) a list that starts with a date that is over is headed "Dates around this one" as on any
        # date's page — never "Next dates": ONE heading, and the string is gone
        page = read("src", "_includes", "partials", "event-page.njk")
        self.assertIn('<h2 id="evp-dates-h" class="card-h"><span class="text-gv">{% icon "calendar-range", "size-5" %}</span>{{ "evpage.sec.dates_near" | t(lang) }}</h2>', page)
        words = json.loads(read("src", "_i18n", "evpage.json"))
        self.assertNotIn("evpage.sec.dates", words)
        self.assertEqual(words["evpage.sec.dates_near"], {"en": "Dates around this one", "es": "Fechas cercanas a esta"})
        # …and its banner sends on to the series' NEXT date, named by its day (every date shares the series' title) —
        # until then to the whole events list, with its own next date two cards below
        nxt = CW_DAYS[0]
        self.assertEqual(p["banner"]["next"], {"href": hub["every"][0]["href"], "title": f"Saturday, {nxt:%B} {nxt.day}, 2099"})
        self.assertEqual(self.pages()["/es" + p["path"]]["banner"]["next"]["title"], f"sábado, {nxt.day} de enero de 2099")
        # what the series IS stays in the present tense on a date that is over (its banner says the date took place)
        self.assertEqual((p["lede"]["key"], p["lede"]["orgKey"]), ("evpage.lede.is", "evpage.lede.org_ours"))
        self.assertEqual(p["chips"][0]["iso"][:10], CW_PAST[1].isoformat())
        self.assertEqual(p["chips"][1]["label"], f"{CW_DAYS[0]:%b} {CW_DAYS[0].day}, 2099", "another year than its own: said")

    def test_the_series_page(self):
        hub = self.pages()["/es/events/series/citywide-dallas/"]
        self.assertEqual([x["href"] for x in hub["past"]],
                         [f"/es/events/ev-recurring-citywide-dallas-{d.isoformat()}/" for d in reversed(CW_PAST)], "newest first")
        # (round 54: in Spanish its first letter small, as the dates above it; round 54's review: written as they are)
        self.assertEqual(hub["past"][0]["label"], "sáb, 13 dic de 2098")
        self.assertEqual(hub["past"][0]["tail"], " — Mesa de GV/LV en CityWide Test")
        # (round 54) its next date, highlighted: a card to that date's page, without what every date shares (the title,
        # the place) — its day and time are its name
        self.assertEqual(hub["nextDate"], {"href": f"/es/events/ev-recurring-citywide-dallas-{CW_DAYS[0].isoformat()}/", "tag": "date",
                                           "title": "", "location": ""})
        en = self.pages()["/events/series/citywide-dallas/"]
        words = next(x["words"] for x in en["every"] if x["href"].endswith(f"-{CW_DAYS[3].isoformat()}/"))
        self.assertEqual(words, f"Sat, {CW_DAYS[3]:%b} {CW_DAYS[3].day}, 2099 — GV/LV booth at CityWide Test")
        # every page of a date is linked from its series' page
        pages = {u for u in self.pages() if "/events/ev-recurring-citywide-dallas-" in u and not u.startswith("/es/")}
        self.assertEqual(pages - {x["href"] for x in en["every"]} - {x["href"] for x in en["past"]}, set())

    def test_a_dates_own_words(self):
        p = self.date_page(0)
        d = CW_DAYS[0]
        self.assertEqual(p["title"], f"GV/LV booth at CityWide Test, {d:%B} {d.day}, 2099")
        self.assertTrue(p["hero"].replace("\u202f", " ").startswith("Saturday · 5:30"), p["hero"])
        self.assertTrue(p["ld"], "each Saturday's page its Event")
        self.assertEqual([c.get("key") or c["label"] for c in p["crumbs"]], ["nav.home", "nav.events", "GV/LV booth at CityWide Test"])


class Pictures(Model):
    def test_never_an_online_meetings_flyer(self):
        for pre in ("", "/es"):
            gvm = nth_weekday(2099, 2, WED, 1).isoformat()
            self.assertEqual(self.pages()[f"{pre}/events/ev-recurring-grapevine-meeting-{gvm}/"]["picture"], "")
            self.assertEqual(self.pages()[f"{pre}/events/series/grapevine-meeting/"]["picture"], "")
            # a workshop at a place keeps its flyer, a hybrid one too
            self.assertIn("lh3.googleusercontent.com", self.pages()[f"{pre}/events/2099-02-07-ws/"]["picture"])

    def test_the_rule(self):
        r = run_js(self, r"""
            const { eventSharePicture: P } = await imp("eleventy/filters/committee.js");
            const flyer = { view: "https://drive.google.com/file/d/1AbCdEfGhIjKlMnOpQrSt/view", thumb: "t" };
            const ev = (o) => P({ flyer, title: "T", location: "", item: { extra: {} }, ...o });
            out({ place: ev({ location: "Hall Uno, 1 Elm St, Plano, TX 75074" }), none: P({ title: "T" }),
                  hybrid: ev({ location: "Hall Uno, 1 Elm St, Plano, TX 75074", isOnline: true, online: "https://zoom.us/j/1" }),
                  link: ev({ isOnline: true, online: "https://zoom.us/j/1" }), code: ev({ isOnline: true, meetingId: "abc-defg-hij" }),
                  room: ev({ isOnline: true, online: "https://zoom.us/j/1", location: "Sala virtual" }),
                  committee: ev({ committee: true }), plain: ev({ isOnline: true }) });""")
        for k in ("link", "code", "room", "committee", "none"):
            self.assertEqual(r[k], "", k)
        for k in ("place", "hybrid", "plain"):             # (plain: online, nothing to join by in the data)
            self.assertEqual(r[k], "https://lh3.googleusercontent.com/d/1AbCdEfGhIjKlMnOpQrSt=w1200-rj", k)


class Words(Model):
    def test_the_descriptions(self):
        p = self.pages()
        gvm = p[f"/events/ev-recurring-grapevine-meeting-{nth_weekday(2099, 2, WED, 1).isoformat()}/"]["description"]
        self.assertRegex(gvm.replace("\u2009", " ").replace("\u202f", " "), r"^Wednesday, February 4, 2099 · 7:00 – 8:00 PM CST · Online on Google Meet — We listen")
        es = p[f"/es/events/ev-recurring-grapevine-meeting-{nth_weekday(2099, 2, WED, 1).isoformat()}/"]["description"]
        self.assertIn(" · En línea por Google Meet — ", es)
        # no summary: whose calendar it is from
        # (round 50: on its own page never "see event details" — the page is its details; its organizer's page is
        # where a time may be — committee.js ownTimeLabel)
        self.assertEqual(p["/events/ev-gvcal-roundup/"]["description"], "Sunday, March 1, 2099 · Time not listed — see the organizer's page · El Paso — "
                         "Test Roundup, from AA Grapevine's calendar of AA events.")
        self.assertIn("Reunión Virtual, del calendario de eventos de AA de La Viña.", p["/es/events/ev-lvcal-virtual/"]["description"])
        self.assertIn("Committee Visit, on the events calendar of the Test Committee", p["/events/2099-03-05-visit/"]["description"])
        for lang in ("", "/es"):
            own = [x["description"] for u, x in p.items() if u.startswith("/es/") == bool(lang)]
            self.assertEqual([d for d, n in Counter(own).items() if n > 1], [], "each its own")
            self.assertTrue(all(0 < len(d) <= 160 for d in own))
        one, two = p["/events/2099-02-20-talk-one/"], p["/events/2099-02-20-talk-two/"]
        self.assertEqual(two["description"], f"{two['title']}. {one['description']}")

    def test_a_place_that_is_how_to_join(self):
        for pre in ("", "/es"):
            p = self.pages()[f"{pre}/events/ev-lvcal-virtual/"]
            self.assertFalse(p["ld"])
            text = json.dumps([p["description"], p["title"], p["lede"], p["facts"]], ensure_ascii=False)
            for word in ("815", "9593", "1234", "Zoom ID"):
                self.assertNotIn(word, text)
            self.assertIn({"": "Online on Zoom", "/es": "En línea por Zoom"}[pre], p["description"])

    def test_a_city_alone_is_a_place_but_no_address(self):
        """(round 43) A city alone ("El Paso, Texas") is in, a venue or a street at. (round 54) The lede no longer names
        the place — one sentence on what the event is; its Details do: a city alone is its "Where", with a map of it,
        but the hero gives no Directions to a city (a real street address has both)."""
        p = self.pages()
        where = lambda u: next(f for f in p[u]["facts"] if f["k"] == "where")  # noqa: E731
        for u in ("/events/ev-gvcal-roundup/", "/es/events/ev-gvcal-roundup/"):
            with self.subTest(city=u):
                self.assertEqual(p[u]["lede"]["key"], "evpage.lede.is")
                self.assertNotIn("place", p[u]["lede"])
                self.assertEqual((where(u)["v"], where(u)["map"]),
                                 ("El Paso, Texas", "https://www.google.com/maps/search/?api=1&query=El%20Paso%2C%20Texas"))
                self.assertEqual(p[u]["directions"], "", "no Directions to a city alone")
        visit = "/events/2099-03-05-visit/"
        self.assertEqual(p[visit]["lede"]["key"], "evpage.lede.is")
        self.assertEqual(p[visit]["directions"], where(visit)["map"], "a venue at a street: Directions, its map")
        self.assertIn("query=Grupo%20Uno%2C%20100%20Main%20St", p[visit]["directions"])
        # the lede's own words take no place and no day (the sentences that did are gone with their strings)
        words = json.loads((ROOT / "src" / "_i18n" / "evpage.json").read_text(encoding="utf-8"))
        for k in ("evpage.lede.is", "evpage.lede.was"):
            for lang in ("en", "es"):
                self.assertEqual(set(re.findall(r"\{(\w+)\}", words[k][lang])), {"title", "phrase"}, (k, lang))
        self.assertEqual([k for k in words if re.fullmatch(r"evpage\.lede\.(?:city|place|online|tba|date)(?:_range)?", k)], [])

    def test_which_place_is_a_city_alone(self):
        cases = {"El Paso, Texas": True, "League City, TX": True, "Dallas, TX, USA": True, "Fort Worth, Texas, United States": True, "Texas": True,
                 "Tyler TX 75702": True, "Hilton Tyler": False, "Hilton Tyler, Tyler, TX": False, "Tyler Hilton Hotel, Tyler, Texas": False,
                 "1802 West Division Street, Arlington, TX 76012": False, "1802 West Division Street": False,
                 "Grupo Libro Grande, 623 West Bow, Tyler, TX 75702": False, "Maude Cobb . Convenció center LONGVIEW TX 75604": False,
                 "Google Meet": False, "": False}
        got = run_js(self, """const { cityAlone } = await imp("eleventy/filters/committee.js");
          out([input.map((x) => cityAlone(x)), cityAlone("El Paso, Texas", { city: "El Paso", state: "TX" }), cityAlone("El Paso", { city: "El Paso" }), cityAlone("El Paso")]);""", data=list(cases))
        self.assertEqual(dict(zip(cases, got[0])), cases)
        self.assertEqual(got[1:], [True, True, False], "the data's own city says what the text alone does not")

    def test_whose_calendar_it_is_from(self):
        p = self.pages()
        self.assertEqual((p["/events/ev-gvcal-roundup/"]["lede"]["cal"], p["/es/events/ev-lvcal-virtual/"]["lede"]["cal"],
                          p["/events/2099-03-05-visit/"]["lede"]["cal"]), ("evpage.lede.cal_gv", "evpage.lede.cal_lv", ""))

    def test_only_a_street_address_is_a_leaf(self):
        p = self.pages()
        self.assertEqual({u for u, x in p.items() if x["ld"] and not u.startswith("/es/")},
                         {"/events/2099-02-07-ws/", "/events/2099-03-05-visit/",
                          *(f"/events/ev-recurring-citywide-dallas-{d.isoformat()}/" for d in CW_DAYS)})


class OwnHeads(unittest.TestCase):
    """Whatever the data says, no two pages of a language share a title or a description (event-pages.js uniqueHeads)."""

    def test_three_long_names_of_one_day_and_the_cancelled_notices(self):
        long = ("Twenty-Fifth Annual Round-Up and Campout of the Young People in A.A. with Al-Anon Participation, Fellowship, "
                "Food, Music and a Sobriety Countdown for Everyone Who Wishes to Stay Over")
        self.assertGreater(len(long), 160)
        day = date(2099, 2, 6)
        ev = lambda slug, title, city: item(slug, title, at(day, "10:00"), at(day, "12:00"), **place("Grupo Uno", "100 Main St", city, "75702"))  # noqa: E731
        its = [{**item(f"2099-03-21-ly{n}", long, "2099-03-21", "2099-03-21", category="gv-calendar", source="calendar",
                       ident=f"ev:gvcal:ly{n}", location="Dallas, Texas"), "summary": ""} for n in (1, 2, 3, 4)]
        off = [ev("2099-02-06-a", "Test Workshop", "Dallas"), ev("2099-02-06-b", "Test Workshop", "Tyler"), ev("2099-02-06-c", "Test Workshop", "Tyler")]
        off += [series_date("grapevine-meeting", nth_weekday(2099, m, WED, 1), "19:00", "20:00", "Grapevine Meeting", rule=GVM, host="neta",
                            online_url=ROOM, platform="Google Meet", online=True) for m in (3, 7)]
        off += [{**item(f"2099-02-07-l{n}", long, at(date(2099, 2, 7), "10:00"), at(date(2099, 2, 7), "12:00"), **TYLER)} for n in (1, 2, 3)]
        for e in off:
            e["extra"]["cancelled"] = True
        r = run_js(self, r"""
            const { eventPagePlan } = await imp("eleventy/event-pages.js");
            const { cancelledPages } = await imp("eleventy/cancelled-pages.js");
            const plan = eventPagePlan(input.items, input.site, ["en", "es"], { cancelled: input.off });
            const of = (p, h) => ({ lang: p.lang, path: p.path, title: h.title, head: h.headTitle, tail: h.titleTail, desc: h.description, was: h.was || "" });
            out({ pages: plan.pages.map((p) => of(p, p.head)),
                  notices: cancelledPages(input.off, input.items, input.site, ["en", "es"]).map((c) => of(c, c.meta)) });""",
                   data={"items": its, "off": off, "site": SITE}, now=BUILT)
        self.assertEqual((len(r["pages"]), len(r["notices"])), (2 * 4, 2 * len(off)))
        for lang in ("en", "es"):
            for what in ("title", "head", "desc"):
                got = [x[what] for x in [*r["pages"], *r["notices"]] if x["lang"] == lang]
                self.assertEqual([k for k, n in Counter(got).items() if n > 1 or not k], [], f"{lang} {what}")
            self.assertTrue(all(len(x["desc"]) <= 160 for x in [*r["pages"], *r["notices"]]))
        notices = {x["path"]: x for x in r["notices"]}
        self.assertEqual([notices[f"/events/2099-02-06-{k}/"]["title"] for k in "abc"],
                         ["Cancelled: Test Workshop, February 6, 2099", "Cancelled: Test Workshop, February 6, 2099 — Tyler",
                          "Cancelled: Test Workshop, February 6, 2099 — 2"])
        # two cancelled dates of one series: the day is in the title, which the page's h1 is
        d1, d2 = (nth_weekday(2099, m, WED, 1) for m in (3, 7))
        self.assertEqual(notices[f"/es/events/ev-recurring-grapevine-meeting-{d2.isoformat()}/"]["title"],
                         f"Cancelado: Grapevine Meeting, {d2.day} de julio de 2099")
        self.assertIn(str(d1.day), notices[f"/events/ev-recurring-grapevine-meeting-{d1.isoformat()}/"]["was"])
        self.assertIn("{% call ui.pageHero(lang, m.title | cmGlueRange(true) | safe, ", read("src", "pages", "event-share-cancelled.njk"))


class TitlesWithoutJoin(unittest.TestCase):
    """(round 43, the last review) A title typed on an outside calendar may hold a Zoom ID, a passcode or a link."""

    # a title → [in English, in Spanish]
    TITLES = {
        "Zoom ID 823 4567 8901 Passcode: 12345 open meeting": ["Zoom open meeting"] * 2,
        "Open meeting https://us02web.zoom.us/j/82345678901?pwd=abc": ["Open meeting"] * 2,
        "Open meeting (Zoom ID: 823 4567 8901, passcode 12345)": ["Open meeting (Zoom)"] * 2,
        "Reunión por Zoom: ID de reunión 823 4567 8901 y código de acceso 051617": ["Reunión por Zoom"] * 2,
        "815 9593 1777 taller de escritura": ["Taller de escritura"] * 2,
        "Roundup 2099 | Zoom Meeting ID: 823 4567 8901 | Password: serenity": ["Roundup 2099 | Zoom"] * 2,
        "Open Meeting meet.google.com/abc-defg-hij": ["Open Meeting"] * 2,
        # nothing else in it: what is known
        "https://us02web.zoom.us/j/82345678901?pwd=abc&x=1": ["Online on Zoom", "En línea por Zoom"],
        "Zoom ID: 823 4567 8901 Código: 1234": ["Online on Zoom", "En línea por Zoom"],
        "Google Meet: abc-defg-hij": ["Online on Google Meet", "En línea por Google Meet"],
        "Meeting ID 823-4567-8901, passcode 12345": ["Online", "En línea"],
        "ID 823 4567 8901": ["Online", "En línea"],
        # nothing of it: letter for letter (its brackets' spaces aside)
        "Dress code: 70s Dance": ["Dress code: 70s Dance"] * 2,
        "Panel 77 (2027-2028) — Área 65, 12/05/2099": ["Panel 77 (2027-2028) — Área 65, 12/05/2099"] * 2,
        "¿Qué es La Viña? Conceptos clave del servicio:": ["¿Qué es La Viña? Conceptos clave del servicio:"] * 2,
        "Our one-year-old group on Zoom": ["Our one-year-old group on Zoom"] * 2,
        "Reunión ( A.A. Un camino )": ["Reunión (A.A. Un camino)"] * 2,
        "": [""] * 2,
    }
    VALUES = ("823 4567", "823-4567", "82345678901", "8901", "12345", "051617", "815 9593", "zoom.us", "pwd=", "abc-defg", "serenity", "1234")

    def test_the_rule(self):
        r = run_js(self, """const { tidyBrackets } = await imp("eleventy/filters/committee.js");
            out(input.map((s) => [tidyBrackets(s, "en"), tidyBrackets(s, "es")]));""", data=list(self.TITLES))
        self.assertEqual(dict(zip(self.TITLES, r)), self.TITLES)

    def test_no_copy_of_it_anywhere(self):
        day = date(2099, 2, 6)
        ev = lambda n, title, **x: {**item(f"2099-02-06-{n}", title, at(day, "19:00"), at(day, "20:00"), **x), "summary": ""}  # noqa: E731
        bad = [t for t, v in self.TITLES.items() if any(x in t for x in self.VALUES)]
        on = [ev(f"t{i}", t, **({"category": "lv-calendar", "source": "calendar", "url": "https://www.aalavina.org/events/x", "scope": "online",
                                 "location": "Zoom ID: 815 9593 1777 Código: 1234", "platform": "Zoom"} if i % 2 else TYLER)) for i, t in enumerate(bad)]
        on[0]["i18n"] = {"title": {"en": bad[0], "es": "Reunión abierta ID de Zoom: 823 4567 8901 contraseña 12345"}}
        # a date the host moved: the calendar's own listing, whose place is how to join
        moved = series_date("grapevine-meeting", date(2099, 2, 10), "19:00", "20:00", "Grapevine Meeting", rule=GVM, host="neta",
                            location="Zoom ID: 815 9593 1777 Código: 1234", platform="Zoom", online=True)
        off = [ev(f"c{i}", t, cancelled=True, location="Zoom ID: 815 9593 1777 Código: 1234", platform="Zoom") for i, t in enumerate(bad[:3])]
        r = run_js(self, r"""
            const { eventPagePlan, bingoHref, eventKind } = await imp("eleventy/event-pages.js");
            const { cancelledPages } = await imp("eleventy/cancelled-pages.js");
            const { eventRedirects } = await imp("eleventy/event-redirects.js");
            const nav = (await imp("src/_data/nav.js")).default;
            const { items, off, site } = input;
            const plan = eventPagePlan(items, site, ["en", "es"], { cancelled: off });
            const head = (p) => [p.path, p.head.title, p.head.headTitle, p.head.description, p.head.ogImage, p.ev && p.ev.title, p.ev && p.ev.shareWhen, bingoHref(p.ev, p.kind, p.lang)];
            const db = { events: { items, cancelled: off } };
            out({ heads: [...plan.pages, ...plan.hubs].map(head),
              titles: Object.fromEntries(plan.pages.map((p) => [p.path, p.ev.title])),
              notices: cancelledPages(off, items, site, ["en", "es"]).map((c) => [c.path, c.ev.title, c.meta]),
              stubs: eventRedirects(items, off, site).map((s) => s.title),
              search: ["en", "es"].map((l) => JSON.parse(filters.searchIndexJson(db, nav, l, site, { decks: [], problems: [] })).items.filter((e) => e.k === "event")) });""",
                   data={"items": [*on, moved], "off": off, "site": SITE}, now=BUILT)
        self.assertEqual((len(r["titles"]), len(r["notices"])), (2 * (len(on) + 1), 2 * len(off)))
        self.assertEqual([len([e for e in s if e["id"].startswith("ev:")]) for s in r["search"]], [len(on) + 1] * 2)
        for what in ("heads", "titles", "notices", "stubs", "search"):
            text = json.dumps(r[what], ensure_ascii=False)
            for v in self.VALUES:
                with self.subTest(copy=what, value=v):
                    self.assertNotIn(v, text)
        self.assertEqual({r["titles"]["/events/2099-02-06-t0/"], r["titles"]["/es/events/2099-02-06-t0/"]}, {"Zoom open meeting", "Reunión abierta"})

    def test_the_readable_address(self):
        sys.path.insert(0, str(ROOT))
        from scripts.sync.build_data import readable_slug
        for title, words_ in {"Open meeting Zoom ID 823 4567 8901 Passcode: 12345": "open-meeting-zoom-id",
                              "Open meeting https://us02web.zoom.us/j/82345678901?pwd=abc": "open-meeting",
                              "Open Meeting meet.google.com/abc-defg-hij": "open-meeting", "Meet: abc-defg-hij": "event",
                              "Reunión Zoom ID: 815 9593 1777 Código: 1234": "reunion-zoom-id", "Taller, contraseña: serenidad": "taller",
                              "Panel 77 (2027-2028) and/or A.A./Al-Anon, dress code: 70s": "panel-77-2027-2028-and-or-a-a-al-anon-dress-code-70s"}.items():
            with self.subTest(title=title):
                self.assertEqual(readable_slug("2099-02-06", title), f"2099-02-06-{words_}")


class Resources(Model):
    def test_the_offers_are_at_the_shop_itself(self):
        js = MODEL_JS.replace("crumbs: p.m.crumbs, directions:", "crumbs: p.m.crumbs, res: p.m.useful, directions:")
        self.assertNotEqual(js, MODEL_JS)
        r = run_js(self, js, data={"items": items(), "site": SITE}, now=BUILT)["pages"]
        got = {u: [x["href"] for x in p["res"] if x["id"] == "offers"] for u, p in r.items()}
        offers = {u: h for u, h in got.items() if h}
        self.assertTrue(offers)
        for u, h in offers.items():
            self.assertEqual(h, ["/es/shop/" if u.startswith("/es/") else "/shop/"], u)


class Language(Model):
    def test_a_listing_in_spanish_on_grapevines_calendar(self):
        r = run_js(self, MODEL_JS, data={"items": [
            {**item(f"2099-03-01-{n}", title, "2099-03-01", "2099-03-01", category="gv-calendar", source="calendar", ident=f"ev:gvcal:{n}",
                    url=f"https://www.aagrapevine.org/events/{n}", location="El Paso, Texas"), "summary": "", "lang": lang}
            for n, title, lang in (("es", "Convención Hispana", "es"), ("en", "Test Roundup", "en"))], "site": SITE}, now=BUILT)["pages"]
        said = {u: [f["vKey"] for f in p["facts"] if f["k"] == "language"] for u, p in r.items() if "ev-gvcal" in u}
        # (round 54) nor is a bare listing whose words are English called "English": Grapevine lists the event, it does
        # not hold it — no language is guessed for it (until then "English", as for a Grapevine event of ours)
        self.assertEqual(said, {f"{pre}/events/ev-gvcal-{n}/": [] for pre in ("", "/es") for n in ("es", "en")})


class PastRows(unittest.TestCase):
    """/events/' "Past events": a series' dates that are over only when no series' page lists them."""

    def test_a_series_without_a_page(self):
        data = {"items": items(), "site": SITE,
                "gone": {**SITE, "recurring_events": [e for e in SITE["recurring_events"] if e["key"] != "citywide-dallas"]}}
        r = run_js(self, r"""
            const L = await imp("eleventy/filters/event-links.js");
            const C = await imp("eleventy/filters/committee.js");
            const of = (site) => {
              const db = { events: { items: input.items, cancelled: [] } };
              const plan = L.eventLinkPlan(db, site, ["en", "es"]);
              const past = C.normalizeEvents(input.items, site, "en", { now: new Date(site.built) }).filter((e) => e.past && !e.committee);
              return { hub: plan.hubKeys.includes("citywide-dallas"), rows: L.pastRows(past, plan).map((e) => e.anchor), all: past.map((e) => e.anchor),
                       links: L.pastRows(past, plan).map((e) => L.eventLink(e, "en", plan, { page: true })) };
            };
            out({ on: of(input.site), gone: of({ ...input.gone, url: input.site.url + "/b" }), none: L.pastRows(null, null) });""",
                   data=data, now=BUILT)
        days = [f"ev-recurring-citywide-dallas-{d.isoformat()}" for d in CW_PAST]
        self.assertEqual((r["on"]["hub"], r["gone"]["hub"], r["none"]), (True, False, []))
        self.assertEqual(sorted(r["on"]["all"]), sorted(r["gone"]["all"]))
        self.assertFalse(set(days) & set(r["on"]["rows"]), "its page lists them (Past dates)")
        self.assertTrue(set(days) <= set(r["gone"]["rows"]), "nothing else would link their pages")
        self.assertTrue({f"/events/{d}/" for d in days} <= set(r["gone"]["links"]))


I18N = {k: v for f in sorted((ROOT / "src" / "_i18n").glob("*.json")) for k, v in json.loads(f.read_text(encoding="utf-8")).items()}
HEAD = {k[len("headtitle."):]: v for k, v in I18N.items() if k.startswith("headtitle.")}
TITLE_KEY = re.compile(r"(?m)^titleKey: (\S+)$")


class HeadTitles(unittest.TestCase):
    def test_each_is_a_pages(self):
        keys = {m.group(1) for p in (ROOT / "src" / "pages").glob("*.njk") for m in TITLE_KEY.finditer(p.read_text(encoding="utf-8"))}
        self.assertEqual(sorted(set(HEAD) - keys), [], "a name in full for a titleKey no page has")
        self.assertGreater(len(HEAD), 20)

    def test_the_names(self):
        for lang in ("en", "es"):
            names = [v[lang] for v in HEAD.values()]
            self.assertEqual(len(names), len(set(names)), lang)
            for key, v in HEAD.items():
                with self.subTest(lang=lang, key=key):
                    name = v[lang]
                    self.assertGreater(len(name), len(I18N[key][lang]) - 4, "never vaguer than the menu's word")
                    self.assertTrue(12 <= len(name) <= 56, (len(name), name))
                    self.assertNotIn("·", name, "the layout's separator (offline.njk, pwa.js read the first one)")
        # the two languages never share one (Instagram's did: the page's name alone is the same word)
        self.assertEqual([k for k, v in HEAD.items() if v["en"] == v["es"]], [])

    def test_the_whole_title(self):
        r = run_js(self, r"""
            const site = { title: "Grapevine / La Viña", title_es: "La Viña / Grapevine" };
            const T = (...a) => filters.tabTitle(...a);
            out({ plain: T("Bulletin", site, "en"), es: T("Boletín", site, "es"), both: T("Read AA Grapevine & La Viña", site, "en"),
                  plainN: T("La Vina and Grapevine", site, "en"), one: T("Grapevine weekly", site, "en"), tail: T("Grapevine & La Viña", site, "en", "AA events"),
                  named: filters.headTitleOf("nav.watch", "en"), namedEs: filters.headTitleOf("nav.watch", "es"),
                  short: filters.headTitleOf("nav.accessibility", "es") });
        """)
        self.assertEqual((r["plain"], r["es"]), ("Bulletin · Grapevine / La Viña — NETA 65", "Boletín · La Viña / Grapevine — NETA 65"))
        self.assertEqual((r["both"], r["plainN"]), ("Read AA Grapevine & La Viña · NETA 65", "La Vina and Grapevine · NETA 65"))
        self.assertEqual((r["one"], r["tail"]), ("Grapevine weekly · Grapevine / La Viña — NETA 65", "Grapevine & La Viña · AA events"))
        self.assertEqual((r["named"], r["namedEs"], r["short"]), (HEAD["nav.watch"]["en"], HEAD["nav.watch"]["es"], I18N["nav.accessibility"]["es"]))

    def test_the_layout_and_the_forwarding_pages_write_it_one_way(self):
        base, stub = read("src", "_includes", "layouts", "base.njk"), read("src", "_includes", "partials", "redirect-head.njk")
        self.assertIn("(headName | tabTitle(site, L, titleTail))", base)
        self.assertIn("<title>{{ headTitle | tabTitle(site, lang, headTail) }}</title>", stub)
        self.assertIn("{%- set shareTitle = headTitle -%}", stub)
        # the search page's script puts the same title back when the box is emptied
        self.assertIn('title: ("nav.search" | headTitleOf(lang)) | tabTitle(site, lang),', read("src", "pages", "search.njk"))


class EventTitles(unittest.TestCase):
    def test_the_month_in_short_and_the_tail(self):
        r = run_js(self, r"""
            const K = await imp("eleventy/filters/committee.js");
            const day = (title, a, b, extra) => ({ title, allDay: true, startYmd: a, endYmd: b || a, multiDay: !!b && b !== a, shareWhen: "", rangeLabel: "", location: "",
              item: { extra: {} }, ...extra });
            const of = (ev) => Object.fromEntries(["en", "es"].map((l) => { const m = K.eventPageMeta(ev, { committee: "C" }, l); return [l, [m.title, m.headTitle, m.titleTail]]; }));
            out({ short: of(day("Grapevine Meeting", "2099-02-04")), long: of(day("La Viña Writing Workshop (in Spanish) — Fort Worth", "2099-12-12")),
                  range: of(day("XLII North Texas Zone A.A. Gathering (A.A. A Way of Life)", "2099-01-29", "2099-01-31")),
                  named: of(day("NETA 65 Fall Assembly & Service Workshop 2099 in the hotel", "2099-09-17", "2099-09-19")),
                  sept: K.eventPageMeta(day("La Viña Writing Workshop (in Spanish) — Fort Worth", "2099-09-26"), {}, "es").headTitle });
        """)
        r = json.loads(re.sub(r"[\u2009\u202f]", " ", json.dumps(r, ensure_ascii=False)))
        self.assertEqual(r["short"]["en"], ["Grapevine Meeting, February 4, 2099"] * 2 + ["AA events — NETA 65"])
        self.assertEqual(r["short"]["es"], ["Grapevine Meeting, 4 de febrero de 2099"] * 2 + ["Eventos de AA — NETA 65"])
        long = "La Viña Writing Workshop (in Spanish) — Fort Worth"
        self.assertEqual(r["long"]["en"], [f"{long}, December 12, 2099", f"{long}, Dec 12, 2099", "AA events"])
        self.assertEqual(r["long"]["es"], [f"{long}, 12 de diciembre de 2099", f"{long}, 12 dic 2099", "Eventos de AA"])
        zone = "XLII North Texas Zone A.A. Gathering (A.A. A Way of Life)"
        # (its title says A.A.: "Events"; since round 50's acceptance it names none of ours, so "— NETA 65" stays)
        self.assertEqual(r["range"]["en"], [f"{zone}, January 29 – 31, 2099", f"{zone}, Jan 29 – 31, 2099", "Events — NETA 65"], "its title says A.A.")
        self.assertEqual(r["range"]["es"], [f"{zone}, 29–31 de enero de 2099", f"{zone}, 29–31 ene 2099", "Eventos — NETA 65"])
        self.assertEqual(r["named"]["en"][1:], ["NETA 65 Fall Assembly & Service Workshop 2099 in the hotel, Sep 17 – 19", "AA events"])
        self.assertEqual(r["sept"], f"{long}, 26 sept 2099")

    def test_the_lede_says_aa(self):
        for key, v in I18N.items():
            if re.fullmatch(r"evkind\.[\w-]+\.phrase", key) and key != "evkind.committee-meeting.phrase":
                self.assertRegex(v["en"], r"\bAA\b", key)
                self.assertRegex(v["es"], r"\bAA\b", key)

    def test_the_pictures_words(self):
        ui = read("src", "_includes", "macros", "ui.njk")
        tile = ui[ui.index("{% macro flyerThumb("):]
        tile = tile[:tile.index("{% endmacro %}")]
        self.assertIn("""alt="{{ 'committee.events.flyer_alt' | t(lang, { title: title }) }}\"""", tile)
        self.assertIn("aria-label=", tile, "the link's own name: the picture's words are never read beside it")
        ig = read("src", "pages", "instagram.njk")
        self.assertIn('alt="{{ fromDated }}" width="480"', ig)

    def test_a_picture_beside_its_title(self):
        """Its words are for image searches: aria-hidden (or in an element that is), so the title is heard once — and Data
        saver's text for hidden pictures (pwa.js) never says them either. (Round 50: /read/'s earlier issues have a second
        such cover — the committee's Drive copy where the magazine's page gave none.)"""
        for page, n in (("pages/shop.njk", 3), ("pages/published.njk", 1), ("pages/watch.njk", 2), ("pages/whats-new.njk", 3),
                        ("pages/documents.njk", 2), ("pages/read.njk", 2), ("pages/digest.njk", 2), ("pages/listen.njk", 1),
                        ("_includes/macros/event-page.njk", 3), ("_includes/macros/media.njk", 1)):
            with self.subTest(page=page):
                t = read("src", *page.split("/"))
                self.assertEqual(len(re.findall(r'<img[^>\n]* :?alt="(?:\{\{.+?\}\}|v\.t)" aria-hidden="true"', t)), n)
        shop = read("src", "pages", "shop.njk")
        for block in ("shop-bk-img", "shop-special-img"):
            self.assertRegex(shop, rf'<span class="{block}" aria-hidden="true">\s*\{{%- if \w+\.image %\}}<img src="[^"]+" alt="\{{\{{')
        # the hero's right-hand card: the title (never heard twice) — since round 50 words of its own too (a11y-8: they
        # were read before the link's title)
        self.assertIn('alt="{{ it.alt or it.title }}" aria-hidden="true" loading="lazy"', read("src", "_includes", "macros", "ui.njk"))
        # little pictures in a box screen readers skip
        for page, box, alt in (("index", "shop-teaser-covers", "'shop.cover_alt' | t(L, { title: b.title })"),
                               # (round 50, a11y-8: the album's name as a person reads it — "International Equivalent")
                               ("photos", "cm-mosaic cm-mosaic-{{ a.cover | length }}", "a.title | cmHumanFolder"),
                               ("photos", "cm-mosaic cm-mosaic-covers is-{{ m.pub }} cm-mosaic-covers-{{ m.cover | length }}", "c.alt")):
            t = read("src", "pages", f"{page}.njk")
            part = t[t.index(f'class="{box}" aria-hidden="true">'):]
            self.assertIn('alt="{{ ' + alt + ' }}"', part[:part.index("onerror=")], box)
        self.assertIn("""alt && !img.closest('[aria-hidden="true"]') &&""", read("src", "assets", "js", "pwa.js"))
        self.assertIn("""alt="' + esc(t) + '" aria-hidden="true\"""", read("src", "assets", "js", "library.js"))


class EventList(unittest.TestCase):
    def test_each_page_once(self):
        r = run_js(self, r"""
            const { eventListLd } = await imp("eleventy/filters/event-links.js");
            const { eventPagePlan } = await imp("eleventy/event-pages.js");
            const C = await imp("eleventy/filters/committee.js");
            const site = input.site, now = new Date(site.built);
            const plan = eventPagePlan(input.items, site, ["en", "es"], {});
            const res = {};
            for (const lang of ["en", "es"]) {
              const evs = C.normalizeEvents(input.items, site, lang, { now });
              const list = eventListLd(evs, plan, site, lang, site.url + "/events/", C.committeeDatesPage(input.items, site, lang));
              res[lang] = { list, dates: evs.filter((e) => e.committee && !e.past).length };
            }
            res.none = [eventListLd([], plan, site, "en", "x"), eventListLd(null, null, site, "en", "x"),
              eventListLd([{ title: "T", anchor: "Not Fit", past: false }], plan, site, "en", "x")];
            out(res);""", data={"items": items(), "site": SITE}, now=BUILT)
        self.assertEqual(r["none"], [None, None, None], "an event with no page of its own is left out")
        for lang, pre in (("en", ""), ("es", "/es")):
            ld = r[lang]["list"]
            urls = [i["url"] for i in ld["itemListElement"]]
            self.assertEqual(len(urls), len(set(urls)))
            self.assertEqual(ld["numberOfItems"], len(urls))
            self.assertEqual([i["position"] for i in ld["itemListElement"]], list(range(1, len(urls) + 1)))
            self.assertGreater(r[lang]["dates"], 1)
            for path in ("/events/series/citywide-dallas/", "/events/series/grapevine-meeting/", "/events/series/committee-meeting/",
                         "/events/2099-02-07-ws/", "/events/ev-lvcal-virtual/"):
                self.assertIn(f"{BASE}{pre}{path}", urls)
            self.assertFalse([u for u in urls if "#" in u or "ev-recurring" in u or "ev-committee" in u])
            names = {i["url"]: i["name"] for i in ld["itemListElement"]}
            self.assertEqual(names[f"{BASE}{pre}/events/series/citywide-dallas/"],
                             {"en": "GV/LV booth at CityWide Test", "es": "Mesa de GV/LV en CityWide Test"}[lang])


class Search(unittest.TestCase):
    def test_a_series_date_is_found_by_its_series_page(self):
        r = run_js(self, r"""
            const C = await imp("eleventy/seo-check.js");
            const base = "https://x.test";
            const page = (url) => ({ url, outputPath: "_site" + url + "index.html", content: "<html><head></head></html>" });
            const of = (paths, links) => C.searchProblems([
              { url: "/sitemap.xml", outputPath: "_site/sitemap.xml", content: paths.map((p) => `<loc>${base}${p}</loc>`).join("") },
              { url: "/search-index.json", outputPath: "x", content: JSON.stringify({ items: links.map((u, i) => ({ id: "i" + i, t: "T", u })) }) },
              ...[...new Set([...paths, ...links])].map(page)], base).map((p) => p.split(":")[0]);
            const D = "/events/ev-recurring-a-series-";
            out({ hub: of([D + "2099-01-01/", D + "2099-02-01/", "/events/series/a-series/"], ["/events/series/a-series/"]),
                  other: of([D + "2099-01-01/", D + "2099-02-01/"], [D + "2099-01-01/"]),
                  over: of([D + "2020-01-01/"], ["/x/"]),
                  none: of([D + "2099-01-01/", "/events/ev-recurring-b-2099-01-01/"], ["/events/series/a-series/"]),
                  oneOff: of(["/events/2099-01-01-a-workshop/", "/events/series/a-series/"], ["/events/series/a-series/"]) });""",
                   now="2098-12-01T12:00:00Z")
        self.assertEqual(r, {"hub": [], "other": [], "over": [], "none": ["/events/ev-recurring-b-2099-01-01/"],
                             "oneOff": ["/events/2099-01-01-a-workshop/"]})


# the forwarding pages → the page each leads to (its template; None: a page made per item)
STUBS = {"announcements-redirect": "bulletin", "app-redirect": "offline", "districts-redirect": "monthly", "expenses-redirect": "tracker",
         "gvr-bingo-redirect": "games-bingo", "library-redirect": "documents", "portfolio-redirect": "documents",
         "subscribe-redirect": "shop", "meeting": "meetings", "monthly-past": "monthly", "event-share-redirect": None}


class Stubs(unittest.TestCase):
    def test_every_forwarding_page_takes_the_shared_head(self):
        found = {p.stem for p in (ROOT / "src" / "pages").glob("*.njk") if "location.replace" in p.read_text(encoding="utf-8")
                 or "partials/forward-fresh.njk" in p.read_text(encoding="utf-8")}
        self.assertEqual(found, set(STUBS))
        for name in STUBS:
            with self.subTest(page=name):
                t = read("src", "pages", f"{name}.njk")
                head = t[t.index("<head>"):t.index("</head>")]
                self.assertEqual(head.count('{% include "partials/redirect-head.njk" %}'), 1)
                for bit in ('name="robots"', "<title>", 'rel="canonical"', 'property="og:', "http-equiv"):
                    self.assertNotIn(bit, head, "the shared head writes it")
                self.assertRegex(t, r"(?m)^(?:const )?layout(?:: | = )false;?$")
                self.assertRegex(t, r"(?m)^(?:const )?sitemap(?:: | = )false;?$")
                self.assertRegex(t, r"(?m)^(?:const )?eleventyExcludeFromCollections(?:: | = )true;?$")
                # its own refresh only where the shared one would not do (forward-fresh.njk: beside its script)
                self.assertEqual("{%- set noRefresh = true -%}" in t, "partials/forward-fresh.njk" in head)

    def test_the_words_are_the_targets(self):
        for name, target in STUBS.items():
            if not target:
                continue
            with self.subTest(page=name):
                fm = read("src", "pages", f"{target}.njk").split("---")[1]
                title = re.search(r"(?m)^titleKey: (\S+)$", fm).group(1)
                desc = re.search(r"(?m)^descKey: (\S+)$", fm).group(1)
                t = read("src", "pages", f"{name}.njk")
                self.assertIn(f'{{%- set headTitle = "{title}" | headTitleOf(lang) -%}}', t)
                self.assertRegex(t, r'\{%- set headDesc = "' + re.escape(desc) + r'" \| t\(lang[^)]*\) -%\}')
                self.assertIn(re.search(r"permalink: .*?\}\}(\S+)/index\.html", fm).group(1), re.search(r"set target = (.*?) -%", t).group(1))

    def test_the_shared_head(self):
        t = read("src", "_includes", "partials", "redirect-head.njk")
        code = re.sub(r"\{#.*?#\}", "", t, flags=re.S)
        self.assertNotIn("robots", code)
        self.assertIn('<meta http-equiv="refresh" content="0; url={{ refresh or target }}">', code)
        self.assertIn('{% include "partials/share-tags.njk" %}', code)
        # one place writes the share tags: the layout and the stubs both take it
        base = read("src", "_includes", "layouts", "base.njk")
        self.assertEqual(base.count('{% include "partials/share-tags.njk" %}'), 1)
        self.assertNotIn('property="og:', base)
        self.assertNotIn('name="twitter:', base)


class OldSite(unittest.TestCase):
    """docs/redirect-old-site/index.html: nothing builds it — the owner uploads it to the old repository (README, section 13)."""
    HOME = "https://grapevine.neta65.org/"

    def test_straight_to_the_live_address(self):
        t = read("docs", "redirect-old-site", "index.html")
        self.assertIn(f'var NEW_SITE = "{self.HOME}";', t)
        for bit in (f'<meta http-equiv="refresh" content="0; url={self.HOME}">', f'<link rel="canonical" href="{self.HOME}">',
                    f'<meta property="og:url" content="{self.HOME}">', f'id="go" href="{self.HOME}"'):
            self.assertEqual(t.count(bit), 1, bit)
        # (one that only forwards there would make the canonical a redirect; the old site's own address is where it stands)
        self.assertEqual(set(re.findall(r"https?://[^/\s\"']+/(?:aagrapevine|Grapevine)?/?", t)), {self.HOME, "https://neta65.github.io/Grapevine/"})
        self.assertNotIn("noindex", t)

    def test_its_head(self):
        t = read("docs", "redirect-old-site", "index.html")
        meta = {k: v for k, v in re.findall(r'<meta (?:name|property)="([^"]+)" content="([^"]*)">', t)}
        for k in ("description", "og:title", "og:description", "og:type", "og:url", "og:image", "og:image:alt", "og:site_name", "og:locale",
                  "twitter:card", "twitter:title", "twitter:description", "twitter:image"):
            self.assertTrue(meta.get(k), k)
        self.assertEqual(meta["og:title"], re.search(r"<title>(.*?)</title>", t).group(1))
        self.assertEqual(len({meta["description"], meta["og:description"], meta["twitter:description"]}), 1)
        self.assertLessEqual(len(html.unescape(meta["description"])), 165)
        self.assertEqual(meta["og:image"], f"{self.HOME}assets/img/og-default.png?v=3")
        self.assertEqual(meta["twitter:image"], meta["og:image"])
        self.assertIn(meta["og:image"].replace(self.HOME, "/").split("?")[1], read("eleventy.config.js"), "the card's version (shareCard)")
        self.assertEqual((len(re.findall(r"<h1\b", t)), len(re.findall(r"<h2\b", t))), (1, 1))


# ---------------------------------------------------------------------------------------------------- a whole build
SOURCES = [ROOT / "src" / "_includes" / "layouts" / "base.njk", ROOT / "src" / "_includes" / "partials" / "redirect-head.njk",
           ROOT / "src" / "_includes" / "partials" / "event-page.njk", ROOT / "eleventy" / "event-pages.js"]


def fresh() -> bool:
    f = SITE_DIR / "sitemap.xml"
    return f.exists() and all(f.stat().st_mtime >= s.stat().st_mtime for s in SOURCES)


def words(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()


@needs_build(fresh(), "no fresh build (npx @11ty/eleventy) to check")
class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        xml = (SITE_DIR / "sitemap.xml").read_text(encoding="utf-8")
        locs = [html.unescape(u) for u in re.findall(r"<loc>([^<]*)</loc>", xml)]
        cls.base = min(locs, key=len).rstrip("/")                      # (the English home page's address)
        home = (SITE_DIR / "index.html").read_text(encoding="utf-8")   # the folder the build is for ("/aagrapevine", the
        cls.prefix = re.search(r'<link rel="stylesheet" href="([^"]*)/assets/css/main\.', home).group(1)      # Code check's; else "")
        cls.locs = [u[len(cls.base):] for u in locs]
        cls.pages = {}
        for f in SITE_DIR.rglob("*.html"):
            rel = "/" + f.relative_to(SITE_DIR).as_posix()
            cls.pages[rel[:-len("index.html")] if rel.endswith("/index.html") else rel] = f.read_text(encoding="utf-8")
        cls.heads = {u: p.split("</head>", 1)[0] for u, p in cls.pages.items()}
        cls.stubs = {u for u, h in cls.heads.items() if 'http-equiv="refresh"' in h}
        cls.links = {u: cls.links_of(p) for u, p in cls.pages.items()}

    @classmethod
    def links_of(cls, page: str) -> set[str]:
        """The site's own pages a page's plain links lead to (what a <template> holds is no link; nor is one in a text
        somebody wrote — a post, an event's description: .cm-md —, whose old address, or a page gone since, is no fault of
        the code's)."""
        out = set()
        page = re.sub(r"<template\b.*?</template>", "", page, flags=re.S)
        for a in re.findall(r'<a\b[^>]*?\shref="([^"]+)"', re.sub(r'<div class="[^"]*\bcm-md\b.*?</div>', "", page, flags=re.S)):
            a = html.unescape(a).split("#")[0].split("?")[0]
            if a.startswith(cls.base + "/"):
                a = a[len(cls.base):]
            elif a.startswith(cls.prefix + "/") and not a.startswith("//"):
                a = a[len(cls.prefix):]
            else:
                continue
            out.add(a)
        return out

    def tag(self, u: str, rx: str) -> str:
        m = re.search(rx, self.heads[u])
        return html.unescape(m.group(1)) if m else ""

    def test_no_page_is_kept_out(self):
        self.assertEqual([u for u, h in self.heads.items() if re.search(r"\bnoindex\b", h)], [])
        google = {u for u in self.pages if re.fullmatch(r"/google[0-9a-f]+\.html", u)}
        self.assertEqual(set(self.pages) - set(self.locs) - self.stubs - google, {"/404.html", "/es/404.html"})
        self.assertEqual(set(self.locs) - set(self.pages), set())
        self.assertEqual(len(self.locs), len(set(self.locs)))
        robots = SITE_DIR / "robots.txt"
        if robots.exists() and not self.prefix:
            text = robots.read_text(encoding="utf-8")
            self.assertIn(f"Sitemap: {self.base}/sitemap.xml", text)
            self.assertRegex(text, r"(?m)^User-agent: \*\nAllow: /$")

    def test_every_page_is_reached_by_plain_links(self):
        for lang, root in (("en", "/"), ("es", "/es/")):
            same = lambda u: u.startswith("/es/") == (lang == "es")  # noqa: E731
            depth, queue = {root: 0}, [root]
            while queue:
                u = queue.pop(0)
                for v in self.links[u]:
                    if v in self.pages and v not in depth and same(v):
                        depth[v] = depth[u] + 1
                        queue.append(v)
            want = {u for u in self.locs if same(u)}
            with self.subTest(lang=lang):
                self.assertEqual(sorted(want - set(depth)), [], "reached from the home page")
                self.assertEqual([u for u in want if depth[u] > 4], [])

    def test_no_link_to_a_stub_or_to_nothing(self):
        bad = Counter()
        for u, links in self.links.items():
            for v in links:
                if v.endswith("404.html") or (u not in self.stubs and v in self.stubs) or (v.endswith("/") and v not in self.pages):
                    bad[(u, v)] += 1
        self.assertEqual(sorted(bad), [])

    def test_an_events_page_leads_to_sections_that_are_there(self):
        """(round 43: "Current offers" led to /shop/#offers, which is only there while the stores have an offer) Every #section
        an event's or a series' own page links on the site exists — but a Bingo card's settings (#lang=…), which its page reads."""
        ids, bad = {}, Counter()
        for u in self.locs:
            if not re.fullmatch(r"(?:/es)?/events/(?:series/)?[^/]+/", u):
                continue
            page = re.sub(r"<template\b.*?</template>", "", self.pages[u], flags=re.S)
            for a in re.findall(r'<a\b[^>]*?\shref="([^"]+)"', re.sub(r'<div class="[^"]*\bcm-md\b.*?</div>', "", page, flags=re.S)):
                path, _hash, anchor = html.unescape(a).partition("#")
                path = path.split("?")[0]
                path = path[len(self.base):] if path.startswith(self.base + "/") else path[len(self.prefix):] if path.startswith(self.prefix + "/") else path
                target = path or u
                if not anchor or "=" in anchor or target not in self.pages:
                    continue
                if target not in ids:
                    ids[target] = set(re.findall(r'\sid="([^"]+)"', self.pages[target]))
                if anchor not in ids[target]:
                    bad[(target, anchor)] += 1
        self.assertTrue(ids)
        self.assertEqual(dict(bad), {})

    def test_a_content_picture_has_words(self):
        """(round 43, the owner's "descriptive alt text") What keeps an empty alt is decoration: the app's icon and the wide
        logo, a blurred backdrop, an avatar beside its name, a show's picture on each of its episodes (their squares).
        (The footer's grape icon is the 96 px file since round 50: favicon-96.png, the same picture.)"""
        decoration = re.compile(r'app-icon-|favicon-96\.png|logo-wide|-blur\b|ig-photo-bg|/assets/cache/pod/|\s:src=|\swidth="(72|80|88|160|304)" height="\1"'
                                r'|class="absolute inset-0 size-full object-cover"')
        bad = []
        for u in self.locs:
            for img in re.findall(r"<img\b[^>]*>", re.sub(r"<template\b.*?</template>", "", self.pages[u], flags=re.S)):
                if not re.search(r'\salt="[^"]', img) and not decoration.search(img):
                    bad.append((u, img))
        self.assertEqual(bad, [])

    def test_each_stub_has_its_targets_head(self):
        self.assertGreater(len(self.stubs), 30)
        for u in self.stubs:
            with self.subTest(stub=u):
                canonical = self.tag(u, r'<link rel="canonical" href="([^"]*)"')
                self.assertTrue(canonical.startswith(self.base + "/"), canonical)
                target = canonical[len(self.base):]
                self.assertIn(target, self.locs)
                self.assertEqual(self.tag(u, r'http-equiv="refresh" content="0; url=([^"#]*)'), self.prefix + target)
                for rx in (r"<title>(.*?)</title>", r'<meta name="description" content="([^"]*)"',
                           *(rf'<meta property="{k}" content="([^"]*)"' for k in
                             ("og:title", "og:description", "og:type", "og:url", "og:image", "og:image:alt", "og:site_name", "og:locale")),
                           *(rf'<meta name="{k}" content="([^"]*)"' for k in ("twitter:card", "twitter:title", "twitter:description", "twitter:image"))):
                    self.assertTrue(self.tag(u, rx), rx)
                    self.assertEqual(self.tag(u, rx), self.tag(target, rx), rx)

    def test_no_page_and_no_poster_gives_the_github_address(self):
        """(round 62) The site's address is grapevine.neta65.org: a page's own address and the one a poster prints never
        say github.io (a post may name any address in its words)."""
        posters = 0
        for u, page in self.pages.items():
            on_posters = re.findall(r'<span class="mp-url">(.*?)<span class="mp-scan">', page, re.S)
            posters += len(on_posters)
            for own in re.findall(r'<link rel="canonical" href="([^"]*)"', page) + on_posters:
                self.assertNotIn("github.io", own, u)
        self.assertGreater(posters, 20)

    def test_the_names_of_the_pages(self):
        """(round 43) og:title is the page's name in its tab, the site's name aside (the tail, after the last " · "); the tail
        never says again what the name says. An event's name is its organizers': "NETA 65" or "La Viña" twice in it, or a
        " · ", is theirs to choose — this reads a day's data, and must never fail on it."""
        for u in self.locs:
            title, og = self.tag(u, r"<title>(.*?)</title>"), self.tag(u, r'<meta property="og:title" content="([^"]*)"')
            with self.subTest(page=u):
                self.assertEqual(self.tag(u, r'<meta name="twitter:title" content="([^"]*)"'), og)
                if u in ("/", "/es/"):
                    self.assertEqual(og, title)
                    continue
                name, tail = title.rsplit(" · ", 1)
                self.assertEqual(og, name)
                if re.fullmatch(r"(?:/es)?/events/[^/]+/", u):
                    self.assertRegex(tail, r"^(?:AA events|Events|Eventos de AA|Eventos)(?: — NETA 65)?$")
                    self.assertFalse("NETA 65" in name and "NETA 65" in tail, title)
                else:                                                      # (the site's own words)
                    self.assertLessEqual(title.count("NETA 65"), 1, title)
                    self.assertLessEqual(title.count("La Viña"), 1, title)

    def test_the_flyers(self):
        """Every flyer tile has its words — (round 54) an event page's own flyer, shown large, and the flyers of similar
        events too; a share picture of a flyer is a JPEG (WhatsApp: under 600 KB) and says so."""
        tiles = 0
        for u in self.locs:
            for img in re.findall(r'<a class="cm-flyer-thumb[^>]*>\s*(<img[^>]*>)', self.pages[u]):
                tiles += 1
                self.assertRegex(img, r' alt="(?:Flyer|Volante): [^"]+"', u)
            for img in re.findall(r'<span class="evp-flyer(?:-big)?-pic">\s*(<img[^>]*>)', self.pages[u]):
                tiles += 1
                self.assertRegex(img, r' alt="(?:Flyer|Volante): [^"]+"', u)
            # (an event page's large flyer is the page's own picture: read to everyone, never aria-hidden)
            for big in re.findall(r'<a class="evp-flyer-big"[^>]*>\s*<span class="evp-flyer-big-pic">\s*(<img[^>]*>)', self.pages[u]):
                self.assertNotIn("aria-hidden", big, u)
            og = self.tag(u, r'<meta property="og:image" content="([^"]*)"')
            if "googleusercontent.com/d/" in og:
                self.assertTrue(og.endswith("=w1200-rj"), (u, og))
                self.assertEqual(self.tag(u, r'<meta property="og:image:type" content="([^"]*)"'), "image/jpeg")

    def test_each_page_its_own_words(self):
        for lang in ("en", "es"):
            own = [u for u in self.locs if u.startswith("/es/") == (lang == "es")]
            for what, rx in (("title", r"<title>(.*?)</title>"), ("description", r'<meta name="description" content="([^"]*)"')):
                n = Counter(self.tag(u, rx) for u in own)
                self.assertEqual([k for k, c in n.items() if c > 1 or not k], [], f"{lang} {what}")
            h1 = {}
            for u in own:
                found = re.findall(r"<h1\b[^>]*>(.*?)</h1>", self.pages[u], re.S)
                self.assertEqual(len(found), 1, u)
                h1.setdefault(words(found[0]), []).append(u)
            self.assertEqual({k: v for k, v in h1.items() if len(v) > 1 or not k}, {}, lang)

    def test_the_structured_data(self):
        events = 0
        for u, page in self.pages.items():
            blocks = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)]
            nodes = [n for b in blocks for n in b.get("@graph", [b])]
            with self.subTest(page=u):
                if u in self.stubs or u.endswith("404.html"):
                    self.assertEqual(nodes, [])
                    continue
                for n in nodes:
                    if n["@type"] == "Event":
                        events += 1
                        self.assertEqual((n["url"], n["@id"]), (self.base + u, self.base + u + "#event"))
                        address = n["location"]["address"]
                        self.assertTrue(address["streetAddress"])
                        self.assertTrue(address.get("addressLocality") or address.get("postalCode"))
                        self.assertRegex(n["startDate"], r"^\d{4}-\d\d-\d\d(?:T\d\d:\d\d:\d\d-0[56]:00)?$")
                        self.assertNotIn("evp-banner is-past", page)
                        # what it says is what the page shows
                        main = words(page[page.index('<main id="main"'):page.index("</main>")])
                        self.assertIn(re.sub(r"\s+", " ", n["name"]), main)
                        self.assertIn(address["streetAddress"], main)
                        self.assertEqual(next(x for x in nodes if x["@id"] == self.base + u + "#webpage")["mainEntity"], {"@id": n["@id"]})
                    if n["@type"] == "BreadcrumbList":
                        for i in n["itemListElement"][:-1]:
                            self.assertIn(i["item"][len(self.base):], self.locs)
                        if 'class="evp-crumbs"' in page:
                            nav = page[page.index('<nav class="evp-crumbs"'):]
                            nav = nav[:nav.index("</nav>")]
                            names = [re.sub(r"\s+", " ", i["name"]) for i in n["itemListElement"]]
                            steps = [words(li) for li in re.findall(r"<li\b[^>]*>(.*?)</li>", nav, re.S)]
                            # (round 54) ONE line: the page itself is the last step, marked for the styles that cut it
                            self.assertEqual(len(re.findall(r'<li class="evp-crumb-here"><span aria-current="page">', nav)), 1)
                            if re.fullmatch(r"(?:/es)?/events/series/[^/]+/", u):
                                # a series' page (the committee meeting's dates page too): the visible last step is
                                # the series' title alone — its h1 —, the graph keeps the page's whole title, with its
                                # rule when it fits (committee.js seriesHeadTitle)
                                self.assertEqual(names[:-1], steps[:-1])
                                self.assertTrue(names[-1] == steps[-1] or names[-1].startswith(steps[-1] + " — "), (names[-1], steps[-1]))
                                h1 = words(re.search(r"<h1\b[^>]*>(.*?)</h1>", page, re.S).group(1))
                                self.assertEqual(steps[-1], h1)
                            else:
                                self.assertEqual(names, steps)
        self.assertGreater(events, 0)


if __name__ == "__main__":
    unittest.main()
