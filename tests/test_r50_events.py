"""Round 50 · the events' own pages after the round-50 audit (unit "events") — what each fix promises, on made-up events
(the JavaScript itself, at a fixed moment) and on a whole build (GV_BUILT_SITE):

  * "Next <kind>" (seo-1, ai-4, events-4): relatedEvents' `after` — the next of a kind on a later event's page starts
    AFTER that event (the Fall Assembly's page named March's Spring Assembly as the "Next Area assembly"). Built: the
    card tagged "Next of this kind" (round 54: the first card of "More events", #evp-next-h — until then a section of
    its own) never names an earlier day than the page's own.
  * Every event page's day for machines (ai-1, events-6): a <time datetime> in the hero line and in its Details'
    "When" (its start, the site's wall time with its offset, or its day), and around every date a series' page lists.
  * The Event's facts (seo-4, events-9): inLanguage from the page's own Language fact (["en", "es"] for the bilingual
    orientations), offers (price 0, USD) exactly where the page says "Cost: Free"; a hybrid event stays "Mixed" at its
    Place only (no VirtualLocation: the audit's verifier, Google's Event rules — test_seo_events pins it too).
  * Descriptions (seo-6, ai-3): cut at a whole sentence when one ends late enough, else at a word but never after a
    little word ("…para La…", "…and the…") nor inside a bracket; a hybrid event says "also on Zoom"; a place to be
    announced says so. Titles (seo-5, events-8): the tail from the name the tab shows — "AA events — NETA 65" only while
    the whole tab title stays within 65 characters, never without "AA".
  * Time words on an event's own page (events-2, uiux-2, content-7, ai-5): never "see event details" there; a moved
    series date without a time says "Time not announced yet" and the series' usual time AS the usual time; a moved
    date never carries the series' regular flyer (its weekday and time are the rule's) — and (round 54) no page of a
    series shows another flyer of that series as a "similar event's" —; a series' next date says it was moved and has
    no time; /events/' series card gives the rule's time.
  * The magazines of a month (content-2): an issue whose stories are on the site is never "Coming soon".
  * Spanish names (events-12, content-11): a group's own Spanish name as the organizer on Spanish pages, with its
    article in the lede; the Spanish calendars say AA Grapevine's Weekly Open is in English.
  * The page's body starts where the hero's title does (uiux-1, screens-5): no centred column.
  * The sync (events-7, content-13): La Viña's "Maude Cobb . Convenció center LONGVIEW TX 75604" is displayed
    "Maude Cobb Convention Center, Longview, TX 75604" (scripts/sync/events_external.py parse_location).
  * (round 54) An event file's `passcode:` line, on the build (Built: on the day's data before the sync that brings
    the line into data/site and after it): printed in the "Join online" row of that event's own page's Details —
    English and Spanish, in data-nosnippet, only while the event is to come —, and in no copy made for machines; a
    build of data without the field prints no passcode line at all. The code itself: tests/test_r54_passcode.py.

    python -m unittest tests.test_r50_events -v          (Built: GV_BUILT_SITE=<a build folder>)
"""
from __future__ import annotations

import html
import json
import re
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from built_site import SITE as SITE_DIR, needs_build  # noqa: E402
from nodejs import run_js  # noqa: E402
from test_r37_spine import BUILT, LVW, SITE, at, item, nth_weekday, place, series_date  # noqa: E402

THU, SAT = 3, 5
TYLER = place("Grupo Uno", "100 Main St", "Tyler", "75702")
RULE_FLYER = "https://drive.google.com/file/d/lvruleflyer1234/view"
DATED_FLYER = "https://drive.google.com/file/d/lvdatedflyer987/view"
OTHER_FLYER = "https://drive.google.com/file/d/lvotherflyer555/view"
# (review) the Drive's flyers of the series (its flyer_match, "taller mensual de prueba": test_r37_spine SITE): its
# regular one — the weekday and time of the rule — and another
DRIVE = {"items": [
    {"id": "d:rule", "source": "drive", "status": "ok", "category": "flyers", "title": "Taller Mensual de Prueba - jueves, 3 p. m.",
     "url": RULE_FLYER, "extra": {"view_url": RULE_FLYER}, "first_seen": "2098-12-01T00:00:00Z", "modified": "2098-12-01T00:00:00Z"},
    {"id": "d:other", "source": "drive", "status": "ok", "category": "flyers", "title": "Taller mensual de prueba 2pm-3pm",
     "url": OTHER_FLYER, "extra": {"view_url": OTHER_FLYER}, "first_seen": "2098-11-01T00:00:00Z", "modified": "2098-11-01T00:00:00Z"}]}
lv1, lv2 = nth_weekday(2099, 1, THU, 4), nth_weekday(2099, 3, THU, 4)
moved_day = date(2099, 2, 18)                     # February's 4th Thursday (2099-02-26) is in skip_dates: moved here

ITEMS = [
    # two dates of the La Viña workshop series with the series' own flyer …
    *[series_date("lv-monthly-workshop", d, "14:00", "15:00", "La Viña Monthly Virtual Workshop (in Spanish)", rule=LVW,
                  host="lv", online_url="https://us06web.zoom.us/j/12345678901", online=True, platform="Zoom",
                  flyer_url=RULE_FLYER) for d in (lv1, lv2)],
    # … February's, moved, from La Viña's calendar: a day only, the series' regular flyer attached by the sync
    item("x", "La Viña Monthly Virtual Workshop (in Spanish)", moved_day.isoformat(), moved_day.isoformat(),
         category="lv-calendar", source="calendar", ident="ev:lvcal:moved000001",
         url="https://www.aalavina.org/get-involved/events/2099-02-18/taller", series_of="lv-monthly-workshop", host="lv",
         online_url="https://us06web.zoom.us/j/12345678901", online=True, platform="Zoom", flyer_url=RULE_FLYER),
    # a moved date with a dated flyer of its own: kept
    item("x", "La Viña Monthly Virtual Workshop (in Spanish)", "2099-11-17", "2099-11-17", category="flyer",
         source="drive", ident="ev:flyer:lvdatedflyer987", url=DATED_FLYER, series_of="lv-monthly-workshop", host="lv",
         flyer_url=DATED_FLYER, online=True, platform="Zoom"),
    # an outside calendar's day only (no series)
    item("x", "Test Roundup", "2099-03-01", "2099-03-01", category="gv-calendar", source="calendar",
         url="https://www.aagrapevine.org/events/roundup", ident="ev:gvcal:roundup00001", location="El Paso, Texas"),
    # our own booth (Free) and a hybrid Area orientation, both languages
    item("2099-02-13-test-booth", "Test Literature Booth", at(date(2099, 2, 13), "10:00"), at(date(2099, 2, 13), "12:00"),
         tags=["booth"], **TYLER),
    item("2099-02-20-test-gsr", "GSR/DCM Orientation — Test", at(date(2099, 2, 20), "13:00"), at(date(2099, 2, 20), "17:30"),
         tags=["gsr-dcm-orientation"], online_url="https://us02web.zoom.us/j/85886119524", meeting_id="858 8611 9524",
         platform="Zoom", language="both", **TYLER),
    # the Area's assemblies: three, so the one in between has a next AND an earlier one of its kind
    *[item(f"2099-{m:02d}-{d:02d}-test-assembly", f"Test {name} Assembly", f"2099-{m:02d}-{d:02d}",
           f"2099-{m:02d}-{d + 2:02d}", tags=["assembly"], **TYLER)
      for m, d, name in ((3, 19, "Spring"), (6, 25, "Summer"), (9, 17, "Fall"))],
    # a group with an own Spanish name
    item("2099-04-03-test-d90", "Test Writing Workshop — Fort Worth", at(date(2099, 4, 3), "19:00"),
         at(date(2099, 4, 3), "21:00"), tags=["workshop", "la-vina"], organizer="District 90 La Viña Committee", **TYLER),
]

JS = r"""
const C = await imp("eleventy/filters/committee.js");
const P = await imp("eleventy/event-pages.js");
const M = await imp("eleventy/filters/monthly.js");
const EM = await imp("eleventy/event-page-model.js");
const { site, items, built } = input;
const now = new Date(built);
const o = {};
// --- descriptions and titles
const facts = "Wednesday, January 13, 2027 · 3:00 – 4:00 PM CST · Online on Zoom — ";
o.clipSentence = C.clipDescription(facts + "One of AA Grapevine's four 2027 service meetings for Area Grapevine chairs, on Zoom. 4–5 PM Eastern · 3–4 PM Central · 2–3 PM Mountain.");
o.clipStop = C.clipDescription("Saturday, September 26, 2026 · 10:00 AM – 12:00 PM CDT · Grupo Uno, Tyler — Taller en español para aprender a escribir tu historia para La Viña y mucho más todavía");
o.clipAnd = C.clipDescription("Sunday, April 11, 2027 · 12:00 – 5:00 PM CDT — NETA 65's spring Area Committee Meeting (ACM), three weeks after the Spring Assembly is over and done; the host group and the venue will be announced later on");
o.clipParen = C.clipDescription("Every fourth Thursday of the month · 2:00 – 3:00 PM Central time · Online on Zoom — Next: Wednesday, December 16, 2026 (instead of Thursday, December 24; time not announced). In Spanish.");
o.clipShort = C.clipDescription("A short one.");
// (review) an abbreviation's dot is no sentence's end; a bracket opened early is closed after the "…"
o.clipAbbr = C.clipDescription(facts + "A workshop at the church hall on the corner, two blocks north of the square in Mt. Pleasant, with coffee. Bring a friend and your Big Book with you.");
o.clipFirst = C.clipDescription(facts + "Come to the hall by the light on January 1st. Doors open at 9 AM and the workshop starts right after that, with coffee and more of it.");
o.clipEarlyParen = C.clipDescription("Next: Wednesday, December 16, 2026 (instead of Thursday, December 24; time not announced yet, the host will say it on its own page later on, when it is known to them all, and more");
o.tail = {
  short: C.eventsTitleTail("Spring ACM 2027, April 11", "en"),
  long: C.eventsTitleTail("GV/LV booth at CityWide Dallas, January 9, 2027", "en"),
  neta: C.eventsTitleTail("NETA 65 Spring Assembly 2027, March 19 – 21", "en"),
  es: C.eventsTitleTail("Reunión de servicio de coordinadores de Grapevine de Área (en inglés), 13 ene 2027", "es"),
  aa: C.eventsTitleTail("XLII Reunión de A.A. Zona Norte de Texas, January 29 – 31, 2027", "en"),
  gsr: C.eventsTitleTail("GSR/DCM Orientation 2027 — Central, January 17", "en"),
  gsrEs: C.eventsTitleTail("Orientación para RSG y MCD 2027 — Central, 17 de enero", "es"),
  may: C.eventsTitleTail("GV/LV booth at CityWide Dallas, May 8, 2027", "en"),
  mayLongest: C.eventsTitleTail("GV/LV booth at CityWide Dallas, May 8, 2027", "en", "GV/LV booth at CityWide Dallas, September 30, 2027"),
};
// --- the events, as /events/ and the pages shape them
const ev = {};
for (const lang of ["en", "es"]) {
  const list = C.normalizeEvents(items, site, lang, { now, monthsBack: 0 });
  const by = (id) => list.find((e) => e.id === id);
  const moved = by("ev:lvcal:moved000001"), dated = by("ev:flyer:lvdatedflyer987"), outside = by("ev:gvcal:roundup00001");
  ev[lang] = {
    moved: { flyer: moved.flyer ? moved.flyer.view : null, timeLabel: moved.timeLabel, cal: moved.calDescription,
      rule: moved.ruleFlyers.map((f) => f.view), datedRule: dated ? dated.ruleFlyers.map((f) => f.view) : null,
      own: C.ownTimeLabel(moved, site, lang), when: C.ownWhen(moved, site, lang) },
    dated: { flyer: dated && dated.flyer ? dated.flyer.view : null },
    seriesFlyer: by(`ev:recurring:lv-monthly-workshop:${input.lv1}`).flyer?.view || null,
    outside: { list: outside.timeLabel, own: C.ownTimeLabel(outside, site, lang), meta: C.eventPageMeta(outside, site, lang).description,
      // (round 54's review) …and in the words of the event PAGES: what the page really offers (pageTimeLabel's `see`)
      page: Object.fromEntries(["site", "gv", "lv", "page", "none", ""].map((see) => [see || "plain", C.pageTimeLabel(outside, site, lang, see)])),
      movedPage: C.pageTimeLabel(moved, site, lang, "gv"),
      timedPage: ((e) => [C.pageTimeLabel(e, site, lang, "site"), e.timeLabel])(list.find((x) => x.anchor === "2099-02-13-test-booth")) },
    movedMeta: C.eventPageMeta(moved, site, lang).description,
    next: C.seriesNextWords(moved, lang, { weekday: 4, n: 4 }),
    nextPlain: C.seriesNextWords(by(`ev:recurring:lv-monthly-workshop:${input.lv2}`), lang, { weekday: 4, n: 4 }),
    ld: Object.fromEntries(["2099-02-13-test-booth", "2099-02-20-test-gsr", "2099-06-25-test-assembly"].map((a) => {
      const e = list.find((x) => x.anchor === a);
      return [a, { plain: C.eventLd([e], site, lang)[0], held: C.eventLd([e], site, lang, "", 1, { held: a.includes("gsr") ? "both" : "" })[0] }];
    })),
    gsrMeta: C.eventPageMeta(list.find((x) => x.anchor === "2099-02-20-test-gsr"), site, lang).description,
    org: C.eventOrganizer(list.find((x) => x.anchor === "2099-04-03-test-d90"), site, lang),
  };
  ev[lang].article = C.organizerArticle(ev[lang].org && ev[lang].org.name, lang);
}
o.ev = ev;
// (round 50's acceptance) an h1's day range glued; an Event's description at a whole sentence; an Offer's validFrom
{
  const list = C.normalizeEvents(items, site, "en", { now, monthsBack: 0 });
  const booth = list.find((x) => x.anchor === "2099-02-13-test-booth");
  const long = "Bilingual, with Spanish interpretation. " + "All NETA 65 members are welcome to come and learn. ".repeat(5)
    + "Bring a friend and your questions about service; the day is long and full of good talks about service for all of us.";
  o.acc = {
    glue: [C.glueRange("64th SETA Convention, January 8\u2009–\u200910, 2027"), C.glueRange("Asamblea, 19–21 de marzo"),
      C.glueRange("Taller 2026-12-16"), C.glueRange("Tom & Jerry <b>, 3–")],
    // (round 54's review) a title's long dash with the word before it, its "(in Spanish)" whole; an event page's day and
    // time in pieces that break well (glueWhen)
    title: ["La Viña Intergroup Meeting (in Spanish) — Fort Worth, December 22, 2026",
      "XLII North Texas Zone A.A. Gathering (in Spanish) — Longview, January 29\u2009–\u200931, 2027",
      "GSR/DCM Orientation 2027 — East, January 31", "Reunión de Grapevine (en inglés), 6 de enero de 2027",
      "— A dash first", "Taller de Escritura"].map((x) => C.glueRange(x)),
    // (round 56) …and an event page's own title, whose last two words are one box more
    last: ["ACM de Otoño, 18 de octubre de 2026", "Assembly, March 19\u2009–\u200921, 2027", "Spring, May 8 – 10, 2027", "Taller — Fort Worth, May 2, 2099",
      "LV Workshop — Longview", "XLII North Texas Zone A.A. Gathering (in Spanish) — Longview", "Two words", "Tom & Jerry <b> x", null].map((x) => C.glueRange(x, true)),
    when: ["Tuesday, December 22, 2026 · 6:00 – 9:00 PM CST", "Sunday · 1:00 – 5:30 PM CST",
      "Friday – Sunday, June 25\u2009–\u200927, 2027", "Viernes a domingo, 25–27 de junio de 2027",
      "Friday – Sunday, January 8 – 10, 2027 · Time not listed — see the event website",
      "Tom & <b> · 1 < 2", "", null,
      "Saturday, October 31, 2026 · 11:00 AM – 1:00 PM CDT", "Cada tercer miércoles del mes · 7:00–8:00 p. m., hora del Centro",
      "Wednesday, December 16, 2026 · Time not announced yet (usual time: 2:00 – 3:00 PM Central time)", "Sunday · 11:00 AM CST"].map((x) => C.glueWhen(x)),
    ldCut: C.eventLd([{ ...booth, summary: long }], site, "en")[0].description,
    longLen: long.length,
    validFrom: (C.eventLd([{ ...booth, dtstampSrc: null }], { ...site, built: "2099-01-05T18:00:00Z" }, "en")[0].offers || {}).validFrom || null,
    validFromListed: (C.eventLd([{ ...booth, dtstampSrc: "2099-01-02T16:30:00Z" }], site, "en")[0].offers || {}).validFrom || null,
  };
}
// --- "Next <kind>" on the plan's pages
const plan = P.eventPagePlan(items, { ...site, built }, ["en", "es"], { cancelled: [] });
const pageOf = (a) => plan.pages.find((p) => p.lang === "en" && p.anchor === a);
const summer = pageOf("2099-06-25-test-assembly");
// (review) a series' description when its next date is a moved one without a time: the rule's day, not its time
o.seriesMeta = Object.fromEntries(["en", "es"].map((lang) => {
  const h = plan.hubs.find((x) => x.lang === lang && x.key === "lv-monthly-workshop");
  const moved = C.normalizeEvents(items, site, lang, { now, monthsBack: 0 }).find((e) => e.id === "ev:lvcal:moved000001");
  return [lang, h ? C.seriesPageMeta({ series: { ...h.series, next: moved } }, site, lang).description : null];
}));
// (round 50's acceptance) …and its /llms.txt line: made from its parts, never only its next date
const LT = await imp("src/pages/llms-txt.11ty.js");
o.seriesLlms = Object.fromEntries(["en", "es"].map((lang) => {
  const h = plan.hubs.find((x) => x.lang === lang && x.key === "lv-monthly-workshop");
  if (!h) return [lang, null];
  const moved = C.normalizeEvents(items, site, lang, { now, monthsBack: 0 }).find((e) => e.id === "ev:lvcal:moved000001");
  const series = { ...h.series, next: moved };
  const hub = { ...h, series, head: C.seriesPageMeta({ series }, site, lang) };
  const lines = LT.upcomingLines({ hubs: [hub], pages: [] }, lang, new Set([h.path]), (p) => "https://x.test" + p, null, (k) => k);
  return [lang, { line: lines[0] || "", summary: String(h.series.summary || ""), rule: String(h.series.recurrence || ""),
                  next: hub.head.nextText, lead: hub.head.lead }];
}));
// (review) the pages a day after January's date: the moved February date is the series' next; its page and November's
// (a dated flyer of its own) never show the series' regular flyer, the series' page shows it as the series' flyer
const pd = EM.eventPageData({ db: { events: { items, cancelled: [] }, drive: input.drive, pdfs: { items: [] },
    announcements: { items: [] }, audio_project: {}, articles: { items: [], issues: [] } },
  site: { ...site, built: "2099-01-23T18:00:00Z" }, languages: ["en", "es"], presentations: { decks: [], problems: [] },
  orientation: { lessons: [] }, carry: {}, monthlyKeys: [] });
// (round 54: `similar` — "Similar events", a workshop kind's only — is null on a series' pages; `all`: the whole model)
const views = (m) => ({ own: m.flyer ? m.flyer.view : null, similar: m.similar ? m.similar.flyers.map((f) => f.view) : null,
  all: JSON.stringify(m) });
o.pageFlyers = Object.fromEntries(["en", "es"].map((lang) => {
  const pg = (id) => pd.pages.find((p) => p.lang === lang && p.ev && p.ev.id === id);
  const hub = pd.hubs.find((h) => h.lang === lang && h.key === "lv-monthly-workshop");
  const [moved, dated, regular] = [pg("ev:lvcal:moved000001"), pg("ev:flyer:lvdatedflyer987"), pg(`ev:recurring:lv-monthly-workshop:${input.lv2}`)];
  return [lang, { moved: moved && views(moved.m), dated: dated && views(dated.m), regular: regular && views(regular.m),
    hub: hub && { next: hub.ev && hub.ev.id, ...views(hub.m) } }];
}));
o.next = {
  after: P.relatedEvents(plan, summer, { sameKind: true, n: 1, site, after: summer.ev.startMs }).map((p) => p.anchor),
  fromToday: P.relatedEvents(plan, summer, { sameKind: true, n: 1, site }).map((p) => p.anchor),
  last: P.relatedEvents(plan, pageOf("2099-09-17-test-assembly"), { sameKind: true, n: 1, site, after: pageOf("2099-09-17-test-assembly").ev.startMs }).map((p) => p.anchor),
};
// --- the weekly open meetings' Spanish calendar title
const w = { next: { iso: "2099-01-07T17:00:00Z", tz: "America/New_York", at: "12:00" }, title: "Grapevine Weekly Open AA Meeting", lang: "en", isLv: false, id: "gv-weekly" };
o.weekly = { es: C.weeklyCalendar(w, site, "es").title, en: C.weeklyCalendar(w, site, "en").title,
  lvEn: C.weeklyCalendar({ ...w, title: "La Viña Open Meeting (in Spanish)", lang: "es", isLv: true, id: "lv-weekly" }, site, "en").title };
// --- the magazines of a month: an issue with its stories is out, before its page is known
const db = { articles: { issues: [{ id: "gv:2099-01", publication: "gv", key: "2099-01", label: "January 2099", url: null, cover: "/c.webp" }],
  items: [{ id: "a1", kind: "article", status: "ok", title: "A story", category: "gv", extra: { publication: "gv", issue_key: "2099-01", issue_url: "" } }] },
  editorial: { items: [{ id: "e1", status: "ok", title: "Spiritual Awakenings", extra: { publication: "gv", issue_key: "2099-01", deadline: "2098-09-01" } },
                       { id: "e2", status: "ok", title: "Gratitude", extra: { publication: "gv", issue_key: "2099-02", deadline: "2098-10-01" } }] } };
const m1 = M.monthModel("2099-01", db, {}, site, "en", now), m2 = M.monthModel("2099-02", db, {}, site, "en", now);
o.month = { jan: m1.gv && { out: m1.gv.out, url: m1.gv.url }, feb: m2.gv && { out: m2.gv.out, url: m2.gv.url } };
out(o);
"""


def plain(s: str) -> str:
    """Intl's thin and no-break spaces as plain ones (what a reader sees)."""
    return re.sub(r"[\u2009\u202f\xa0]", " ", s)


class Fixes(unittest.TestCase):
    r: dict = {}

    def res(self) -> dict:
        if not Fixes.r:
            Fixes.r = run_js(self, JS, data={"items": ITEMS, "site": SITE, "built": BUILT, "lv1": lv1.isoformat(),
                                             "lv2": lv2.isoformat(), "drive": DRIVE}, now=BUILT)
        return Fixes.r

    def test_next_of_its_kind_is_after_the_page(self):
        n = self.res()["next"]
        self.assertEqual(n["after"], ["2099-09-17-test-assembly"])
        self.assertEqual(n["fromToday"], ["2099-03-19-test-assembly"], "without `after`: counted from today, as before")
        self.assertEqual(n["last"], [], "the last of its kind: no box")

    def test_descriptions_end_whole(self):
        r = self.res()
        self.assertTrue(r["clipSentence"].endswith("for Area Grapevine chairs, on Zoom."), r["clipSentence"])
        self.assertNotIn("4–5", r["clipSentence"])
        for k in ("clipStop", "clipAnd", "clipParen"):
            d = r[k]
            self.assertLessEqual(len(d), 160, k)
            last = re.sub(r"[…]$", "", d).split()[-1].lower()
            self.assertNotIn(last, {"la", "para", "the", "and", "de", "y", "&", "of"}, (k, d))
            self.assertEqual(d.count("("), d.count(")"), (k, d))
        self.assertTrue(r["clipParen"].endswith("Next: Wednesday, December 16, 2026…"), r["clipParen"])
        self.assertEqual(r["clipShort"], "A short one.")
        # (review) "Mt." is no sentence's end, nor the cut's last word (the name it starts cut off); "1st." ends one
        self.assertTrue(r["clipAbbr"].endswith(" north of the square…"), r["clipAbbr"])
        self.assertTrue(r["clipFirst"].endswith("on January 1st."), r["clipFirst"])
        # (review) a bracket opened before 100 characters: closed after the "…", within the 160
        self.assertTrue(r["clipEarlyParen"].endswith("when it is known…)"), r["clipEarlyParen"])
        self.assertLessEqual(len(r["clipEarlyParen"]), 160)

    def test_acceptance_glue_ld_cut_and_offer(self):
        a = self.res()["acc"]
        # (screens-2) never a line break after the range's dash in the h1: the range on one line, its characters kept
        self.assertEqual(a["glue"][0], '64th SETA Convention, January <span class="whitespace-nowrap">8\u2009–\u200910,</span> 2027')
        self.assertEqual(a["glue"][1], 'Asamblea, <span class="whitespace-nowrap">19–21</span> de marzo')
        self.assertEqual(a["glue"][2], "Taller 2026-12-16", "a hyphen is no range")
        self.assertEqual(a["glue"][3], "Tom &amp; Jerry &lt;b&gt;, 3–", "escaped; no range without its end")
        # (theme-seo-ai-4) over 300 characters: its last whole sentence, never "…All…"
        self.assertGreater(a["longLen"], 300)
        self.assertLessEqual(len(a["ldCut"]), 300)
        self.assertTrue(a["ldCut"].endswith("learn."), a["ldCut"])
        # (theme-seo-ai-5, skipped) a free event's Offer has its validFrom from the day the site first listed it, and
        # none without one — never the build's moment, which would date the page again at every build (lastmod.js)
        self.assertEqual(a["validFromListed"], "2099-01-02T10:30:00-06:00")
        self.assertIsNone(a["validFrom"])

    def test_titles_and_times_break_in_whole_pieces(self):
        """(round 54's review, upcoming-11) An event page's title never starts a line with its long dash and never cuts
        its "(in Spanish)" ("…Intergroup Meeting" | "— Fort Worth, December 22, 2026"; "… Gathering (in" | "Spanish) —
        Longview"): the dash with the word before it, and the note, are boxes that move whole (committee.js glueRange —
        its day range stays on one line, as since round 50). Its day and time (glueWhen: the Details' "When", the line
        under the title, a small card's line): the time with its zone is one piece — it was "6:00 –" | "9:00 PM CST" and
        "1:00 – 5:30 PM" | "CST" —, the " · " ends the day's line, a range of days keeps its dash inside; and in a
        piece that is a sentence a time after other words is a piece too. The words are unchanged (no invisible
        joiners) and escaped."""
        a = self.res()["acc"]
        box, one = '<span class="inline-block">', '<span class="whitespace-nowrap">'
        self.assertEqual(a["title"], [
            f"La Viña Intergroup Meeting {box}(in Spanish) —</span> Fort Worth, December 22, 2026",
            f"XLII North Texas Zone A.A. Gathering {box}(in Spanish) —</span> Longview, January {one}29\u2009–\u200931,</span> 2027",
            f"GSR/DCM Orientation {box}2027 —</span> East, January 31",
            f"Reunión de Grapevine {box}(en inglés),</span> 6 de enero de 2027",
            "— A dash first",
            "Taller de Escritura",
        ])
        self.assertEqual(a["when"], [
            f"Tuesday, December 22, 2026&nbsp;· {box}6:00 – 9:00 PM CST</span>",
            f"Sunday&nbsp;· {box}1:00 – 5:30 PM CST</span>",
            f"{box}Friday – Sunday,</span> June {box}25\u2009–\u200927,</span> 2027",
            f"Viernes a domingo, {box}25–27</span> de junio de 2027",
            f"{box}Friday – Sunday,</span> January {box}8 – 10,</span> 2027&nbsp;· {box}Time not {box}listed —</span> see the event website</span>",
            f"Tom &amp; &lt;b&gt;&nbsp;· {box}1 &lt; 2</span>",
            "", "",
            # a piece that begins with its time is ONE box (a 320px phone's Details are too narrow for some: it wraps
            # there as plain words do); a time after other words of a sentence is a box inside it — never cut
            f"Saturday, October 31, 2026&nbsp;· {box}11:00 AM – 1:00 PM CDT</span>",
            f"Cada tercer miércoles del mes&nbsp;· {box}7:00–8:00 p. m., hora del Centro</span>",
            f"Wednesday, December 16, 2026&nbsp;· {box}Time not announced yet (usual time: {box}2:00 – 3:00 PM</span> Central time)</span>",
            f"Sunday&nbsp;· {box}11:00 AM CST</span>",
        ])
        # (round 56) beside the hero's grapes no browser balances the lines of a title: its last two words stay together, with
        # the range or the dash that is one of them ("de octubre de" | "2026" on a phone)
        self.assertEqual(a["last"], [
            f"ACM de Otoño, 18 de octubre {box}de 2026</span>",
            f"Assembly, March {box}{one}19\u2009–\u200921,</span> 2027</span>",
            f"Spring, May {box}{one}8 – 10,</span> 2027</span>",
            f"Taller — Fort Worth, May {box}2, 2099</span>".replace("Taller —", f"{box}Taller —</span>"),
            f"LV {box}{box}Workshop —</span> Longview</span>",
            f"XLII North Texas Zone A.A. Gathering {box}{box}(in Spanish) —</span> Longview</span>",
            "Two words",
            f"Tom &amp; Jerry {box}&lt;b&gt; x</span>",
            "",
        ])
        # the words themselves are the line's own: without the tags, what went in
        for got, src in ((a["when"][0], "Tuesday, December 22, 2026 · 6:00 – 9:00 PM CST"), (a["title"][0], "La Viña Intergroup Meeting (in Spanish) — Fort Worth, December 22, 2026")):
            self.assertEqual(re.sub(r"<[^>]+>", "", got).replace("&nbsp;", " "), src)
        # …and the templates use it where an event page writes a day and time (its hero's line, its Details' "When", a
        # small card's line), the title's glue in the hero
        partial, macros = ((ROOT / "src/_includes" / f).read_text(encoding="utf-8") for f in ("partials/event-page.njk", "macros/event-page.njk"))
        self.assertIn("{%- set heroLine = m.hero | cmGlueWhen -%}", partial)
        self.assertIn("h1 | cmGlueRange(true) | safe", partial)
        self.assertIn('<time datetime="{{ f.iso }}">{{ f.v | cmGlueWhen | safe }}</time>', macros)
        self.assertIn("{{ r.when | cmGlueWhen | safe }}", macros)
        # (a small card's title breaks as the page's own: "La Viña Writing Workshop (in Spanish)" | "— Tyler" no more)
        self.assertIn("{{ r.title | cmGlueRange | safe }}", macros)

    def test_title_tails(self):
        t = self.res()["tail"]
        self.assertEqual(t["short"], "AA events — NETA 65")
        self.assertEqual(t["long"], "AA events", "over 65 characters with the whole tail, a title that names GV/LV: the short one")
        self.assertEqual(t["neta"], "AA events")
        self.assertEqual(t["es"], "Eventos de AA", "never without AA")
        # (round 50's acceptance) a title with no word of ours keeps "— NETA 65", however long: whose orientation it is
        self.assertEqual(t["aa"], "Events — NETA 65")
        self.assertEqual(t["gsr"], "AA events — NETA 65")
        self.assertEqual(t["gsrEs"], "Eventos de AA — NETA 65")
        # …and a series' date takes its series' longest name's: CityWide's May 8 as its other dates
        self.assertEqual((t["may"], t["mayLongest"]), ("AA events — NETA 65", "AA events"))

    def test_a_moved_date_without_a_time(self):
        for lang, own, usual, nxt in (
                ("en", "Time not announced yet (usual time: 2:00 – 3:00 PM Central time)", "Time not listed — see event details",
                 "Wednesday, February 18, 2099 (instead of Thursday, February 26; time not announced)"),
                ("es", "Hora aún no anunciada (su hora habitual: 2:00–3:00 p. m., hora del Centro)", "Hora no indicada — ver detalles del evento",
                 "miércoles, 18 de febrero de 2099 (en lugar del jueves, 26 de febrero; sin hora anunciada)")):
            e = self.res()["ev"][lang]
            with self.subTest(lang=lang):
                # its own page: never "see event details"; the usual time as the usual one
                self.assertEqual(plain(e["moved"]["own"]), own)
                self.assertIn(own, plain(e["moved"]["when"]))
                self.assertNotIn("detalles del evento", e["movedMeta"])
                self.assertNotIn("see event details", e["movedMeta"])
                # (round 50's acceptance) the lists say the same — "see event details" led to a page that said
                # nothing more about the time (`usual`: their words before)
                self.assertEqual(plain(e["moved"]["timeLabel"]), own)
                self.assertNotEqual(e["moved"]["timeLabel"], usual)
                # never the series' regular flyer — a dated one of its own is kept
                self.assertIsNone(e["moved"]["flyer"])
                self.assertNotIn("lvruleflyer1234", e["moved"]["cal"])
                self.assertEqual(e["dated"]["flyer"], DATED_FLYER)
                self.assertEqual(e["seriesFlyer"], RULE_FLYER, "the series' own dates keep it")
                # (review) every moved date knows the series' regular flyer, to leave it out everywhere
                self.assertEqual((e["moved"]["rule"], e["moved"]["datedRule"]), ([RULE_FLYER], [RULE_FLYER]))
                # a series' next date that the host moved says so
                self.assertEqual(e["next"], nxt)
                self.assertNotIn("(", e["nextPlain"])

    def test_a_moved_dates_page_never_shows_the_series_flyer(self):
        """(content-7, review) The series' regular flyer names the rule's weekday and time: a moved date's page shows it
        nowhere — not as its own flyer, nor anywhere else on the page —, a moved date with a dated flyer of its own
        neither (its own, dated one is its flyer); the series' page, whose next date is the moved one, shows it as the
        series' flyer; a regular date's page as its own. (round 54) And no page of the series has "Similar events":
        the series' other flyers are its own dates' — until then "Flyers of similar events" showed them, La Viña's
        workshop of one month as a similar event on every other month's page."""
        for lang in ("en", "es"):
            f = self.res()["pageFlyers"][lang]
            with self.subTest(lang=lang):
                self.assertTrue(f["moved"] and f["dated"] and f["regular"] and f["hub"], f)
                self.assertEqual((f["moved"]["own"], f["dated"]["own"]), (None, DATED_FLYER))
                for page in ("moved", "dated"):
                    self.assertNotIn("lvruleflyer1234", f[page]["all"], f"{page}: the series' regular flyer nowhere on its page")
                self.assertEqual(f["hub"]["next"], "ev:lvcal:moved000001")
                self.assertEqual(f["hub"]["own"], RULE_FLYER)
                self.assertEqual(f["regular"]["own"], RULE_FLYER)
                for page in ("moved", "dated", "regular", "hub"):
                    self.assertIsNone(f[page]["similar"], f"{page}: no \"Similar events\" on a series' page")
                    self.assertNotIn("lvotherflyer555", f[page]["all"], f"{page}: another flyer of its own series is no similar event's")
                # (round 54's second review) the series' page's intro: its next date — the moved one, given without a
                # time — ends the sentence with NO time ("… (instead of Thursday, February 26; time not announced)"):
                # the model names none (lede.nextTime ""), and the page puts no box round the sentence's end
                lede = json.loads(f["hub"]["all"])["lede"]
                self.assertTrue(lede["next"].endswith(")"), lede["next"])
                self.assertEqual(lede["nextTime"], "")

    def test_a_series_description_with_a_moved_next_date(self):
        """(review) The moved date first, then the rule's DAY and where — never its usual time, cut from its zone."""
        m = self.res()["seriesMeta"]
        self.assertTrue(m["en"].startswith("Next: Wednesday, February 18, 2099 (instead of Thursday, February 26; time not "
                                           "announced). Every fourth Thursday of the month · Online on Zoom"), m["en"])
        self.assertTrue(m["es"].startswith("Próxima fecha: miércoles, 18 de febrero de 2099 (en lugar del jueves, 26 de "
                                           "febrero; sin hora anunciada). Cada cuarto jueves del mes · En línea por Zoom"), m["es"])
        for d in m.values():
            self.assertNotRegex(d, r"\d:\d\d")

    def test_the_llms_line_of_a_series_with_a_moved_next_date(self):
        """(round 50's acceptance) /llms.txt's line of La Viña's workshop when its next date was moved: that date first,
        then the rule WITH its usual time, Zoom, and its summary — it was the next date alone ("Next: Wednesday,
        December 16, 2026 (instead of Thursday, December 24; time not announced).")."""
        for lang in ("en", "es"):
            r = self.res()["seriesLlms"][lang]
            with self.subTest(lang=lang):
                self.assertIsNotNone(r)
                one = lambda x: re.sub(r"[\s\u2009\u202f\xa0]+", " ", x).strip()  # noqa: E731 (llms-txt.11ty.js oneLine)
                text = one(r["line"].split("): ", 1)[1])
                self.assertTrue(text.startswith(one(r["next"]) + " " + one(r["lead"]) + " — "), text)
                self.assertIn(one(r["rule"]), text, "the rule with its usual time")
                self.assertRegex(text, r"\d:\d\d")
                self.assertIn("Zoom", text)
                first = re.split(r"(?<=[.!?])\s", one(r["summary"]), maxsplit=1)[0]
                self.assertTrue(first and first in text, (first, text))
                self.assertFalse(text.endswith("…"))

    def test_an_outside_day_only(self):
        for lang, words in (("en", "Time not listed — see the organizer's page"), ("es", "Hora no indicada — consulta la página del organizador")):
            e = self.res()["ev"][lang]["outside"]
            self.assertEqual(e["own"], words)
            self.assertEqual(e["list"], words, "(round 50's acceptance) its lists in the same words")
            self.assertIn(words, e["meta"])
            self.assertNotIn("event details", e["meta"])
        # (round 54's review, upcoming-08 / nothing-lost-07) On the event PAGES — the hero, the Details' "When", the
        # small cards — the sentence names what the page really offers: no button is called "Organizer's page" any
        # more. The lists, the page's description (above) and the calendars keep their words.
        want = {
            "en": {"site": "Time not listed — see the event website", "gv": "Time not listed — see Grapevine's calendar listing",
                   "lv": "Time not listed — see La Viña's calendar listing", "page": "Time not listed — see the event page",
                   "none": "Time not announced yet", "plain": "Time not listed — see the organizer's page"},
            "es": {"site": "Hora no indicada — consulta el sitio del evento", "gv": "Hora no indicada — consulta el anuncio en el calendario de Grapevine",
                   "lv": "Hora no indicada — consulta el anuncio en el calendario de La Viña", "page": "Hora no indicada — consulta la página del evento",
                   "none": "Hora aún no anunciada", "plain": "Hora no indicada — consulta la página del organizador"},
        }
        for lang in ("en", "es"):
            e = self.res()["ev"][lang]
            with self.subTest(lang=lang):
                self.assertEqual(e["outside"]["page"], want[lang])
                # a date its host moved keeps "Time not announced yet (usual time: …)"; an event with its time, its time
                self.assertEqual(e["outside"]["movedPage"], e["moved"]["own"])
                page_, listed = e["outside"]["timedPage"]
                self.assertTrue(listed and page_ == listed and re.search(r"\d:\d\d", listed), (page_, listed))

    def test_the_events_structured_facts(self):
        for lang in ("en", "es"):
            ld = self.res()["ev"][lang]["ld"]
            page = SITE["url"] + ("/es" if lang == "es" else "") + "/events/"
            with self.subTest(lang=lang):
                booth = ld["2099-02-13-test-booth"]["plain"]
                self.assertEqual(booth["isAccessibleForFree"], True)
                self.assertEqual({k: booth["offers"][k] for k in ("@type", "price", "priceCurrency", "availability", "url")},
                                 {"@type": "Offer", "price": 0, "priceCurrency": "USD", "availability": "https://schema.org/InStock",
                                  "url": page + "2099-02-13-test-booth/"})
                gsr = ld["2099-02-20-test-gsr"]["held"]
                self.assertNotIn("offers", gsr, "the Area's: the page says no cost, so no offer")
                self.assertEqual(gsr["inLanguage"], ["en", "es"])
                self.assertEqual(gsr["eventAttendanceMode"], "https://schema.org/MixedEventAttendanceMode")
                self.assertEqual(gsr["location"]["@type"], "Place", "hybrid: its Place only")
                self.assertNotIn("VirtualLocation", json.dumps(gsr))
                self.assertNotIn("zoom.us", json.dumps(gsr))
                self.assertNotIn("inLanguage", ld["2099-06-25-test-assembly"]["held"], "not said: none")
                self.assertNotIn("inLanguage", ld["2099-02-20-test-gsr"]["plain"], "no page's word: the old rule (es only)")
                self.assertEqual(ld["2099-06-25-test-assembly"]["plain"]["location"]["@type"], "Place", "in person: one place")
        self.assertIn(" · also on Zoom — ", self.res()["ev"]["en"]["gsrMeta"])
        self.assertIn(" · también por Zoom — ", self.res()["ev"]["es"]["gsrMeta"])

    def test_spanish_names(self):
        r = self.res()
        self.assertEqual(r["ev"]["en"]["org"]["name"], "District 90 La Viña Committee")
        self.assertEqual(r["ev"]["es"]["org"]["name"], "Comité Permanente de La Viña del Distrito 90")
        self.assertEqual((r["ev"]["es"]["article"], r["ev"]["en"]["article"]), ("el", ""))
        self.assertEqual(r["weekly"], {"es": "Grapevine Weekly Open AA Meeting (en inglés)",
                                       "en": "Grapevine Weekly Open AA Meeting", "lvEn": "La Viña Open Meeting (in Spanish)"})

    def test_an_issue_that_is_out(self):
        m = self.res()["month"]
        self.assertEqual(m["jan"], {"out": True, "url": ""}, "its stories are on the site: out, before its page is known")
        self.assertEqual(m["feb"]["out"], False, "only its call for stories: not out")


class VenueTidy(unittest.TestCase):
    def test_la_vinas_longview_venue(self):
        sys.path.insert(0, str(ROOT))
        from scripts.sync import events_external as E
        loc = E.parse_location("Maude Cobb . Convenció center LONGVIEW TX 75604")
        self.assertEqual((loc["display"], loc["city"], loc["state"]),
                         ("Maude Cobb Convention Center, Longview, TX 75604", "Longview", "TX"))
        # (review) any other lone dot is La Viña's separator: a comma
        self.assertEqual(E.parse_location("Iglesia San Juan . Salon 2 HOUSTON TX 77001")["display"],
                         "Iglesia San Juan, Salon 2, Houston, TX 77001")
        # a venue's words are never taken for the city; a place written with commas stays as written
        self.assertEqual(E.parse_location("Sheraton DALLAS HOTEL TX")["display"], "Sheraton DALLAS HOTEL TX")
        self.assertEqual(E.parse_location("Hotel Adolphus, 1321 Commerce St, Dallas, TX 75202")["display"],
                         "Hotel Adolphus, 1321 Commerce St, Dallas, TX 75202")


# ------------------------------------------------------------------------------------------------- the build
SOURCES = [ROOT / p for p in ("eleventy/event-pages.js", "eleventy/event-page-model.js", "eleventy/filters/committee.js",
                              "src/_includes/partials/event-page.njk", "src/_includes/macros/event-page.njk")]


def fresh() -> bool:
    f = SITE_DIR / "sitemap.xml"
    return f.exists() and all(f.stat().st_mtime >= s.stat().st_mtime for s in SOURCES)


def text(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def section(page: str, labelled: str) -> str:
    m = re.search(rf'<section[^>]*aria-labelledby="{labelled}".*?</section>', page, re.S)
    return m.group(0) if m else ""


@needs_build(fresh(), "no fresh build (npx @11ty/eleventy) to check")
class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {}
        for f in sorted([*SITE_DIR.glob("events/*/index.html"), *SITE_DIR.glob("es/events/*/index.html"),
                         *SITE_DIR.glob("events/series/*/index.html"), *SITE_DIR.glob("es/events/series/*/index.html")]):
            page = f.read_text(encoding="utf-8")
            if 'http-equiv="refresh"' in page or "<main" not in page:
                continue
            cls.pages[f.parent.relative_to(SITE_DIR).as_posix()] = page

    @staticmethod
    def main(page: str) -> str:
        return page[page.index("<main"):page.index("</main>")]

    @staticmethod
    def own_day(page: str) -> str:
        m = re.search(r'<p class="gv-hero-sub"><time datetime="(\d{4}-\d{2}-\d{2})', page)
        return m.group(1) if m else ""

    def test_pages_found(self):
        self.assertGreater(len(self.pages), 50)

    def test_next_of_its_kind_is_later(self):
        """(round 54) "Next of this kind" is a tag on the first card of "More events" (span#evp-next-h; until then a
        section of its own): that card's day is after the page's own, it is the section's first card, and a page has
        one at most."""
        n = 0
        for path, page in self.pages.items():
            own = self.own_day(page)
            self.assertLessEqual(page.count('id="evp-next-h"'), 1, path)
            if 'id="evp-next-h"' not in page or not own:
                continue
            n += 1
            more = section(page, "evp-coming-h")
            cards = re.findall(r'<a href="[^"]+" class="card card-link cm-mini-card.*?</a>', more, re.S)
            self.assertTrue(cards and 'id="evp-next-h"' in cards[0], f"{path}: the next of its kind is the first card")
            days = re.findall(r'<time datetime="(\d{4}-\d{2}-\d{2})', cards[0])
            self.assertEqual(len(days), 1, path)
            self.assertGreater(days[0], own, f"{path}: 'Next' names an event of {days[0]}")
        self.assertGreater(n, 0)

    def test_every_event_page_has_its_day_for_machines(self):
        for path, page in self.pages.items():
            # (round 55) a cancelled event's notice (data-ev-cancelled: event-share-cancelled.njk) is no event's page: the
            # day it had, in words, and no Details — with an event still to come cancelled this failed for each notice
            if "/series/" in path or "data-ev-cancelled" in page:
                continue
            with self.subTest(path):
                m = self.main(page)
                hero = re.search(r'<p class="gv-hero-sub">(.*?)</p>', page, re.S).group(1)
                self.assertRegex(hero, r'^<time datetime="\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}[-+]\d{2}:\d{2})?">')
                facts = section(m, "evp-facts-h")
                self.assertRegex(facts, r'<dd><time datetime="\d{4}-\d{2}-\d{2}')

    def test_series_pages_date_their_dates(self):
        for path, page in self.pages.items():
            if "/series/" not in path:
                continue
            with self.subTest(path):
                # (a monthly series' "All dates" pills; the committee meeting's dates page: each card's heading)
                pat = r'<h4 class="h-card[^"]*">(?:<time datetime="[^"]+">)?' if path.endswith("committee-meeting") \
                    else r'class="ev-series-date"[^>]*>(?:<time datetime="[^"]+">)?'
                dates = re.findall(pat, self.main(page))
                self.assertTrue(dates and all("<time datetime=" in d for d in dates), path)

    def test_no_event_page_points_to_itself(self):
        for path, page in self.pages.items():
            with self.subTest(path):
                desc = re.search(r'<meta name="description" content="([^"]*)"', page).group(1)
                hero = text(re.search(r'<p class="gv-hero-sub">(.*?)</p>', page, re.S).group(1))
                facts = text(section(self.main(page), "evp-facts-h"))
                for words in ("see event details", "ver detalles del evento"):
                    for where, t in (("description", desc), ("hero", hero), ("facts", facts)):
                        self.assertNotIn(words, html.unescape(t), f"{path}: {where}")

    def test_descriptions_end_whole(self):
        stop = {"a", "an", "and", "at", "by", "for", "from", "in", "of", "on", "or", "the", "to", "with", "&", "al", "con",
                "de", "del", "el", "en", "la", "las", "los", "para", "por", "y"}
        for path, page in self.pages.items():
            d = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', page).group(1))
            with self.subTest(path):
                self.assertLessEqual(len(d), 160)
                if d.endswith("…"):
                    self.assertNotIn(d[:-1].split()[-1].lower(), stop, d)
                self.assertEqual(d.count("("), d.count(")"), d)

    def test_long_titles_drop_neta_65(self):
        for path, page in self.pages.items():
            t = html.unescape(re.search(r"<title>(.*?)</title>", page, re.S).group(1)).strip()
            with self.subTest(path):
                # (round 50's acceptance) a long one keeps "— NETA 65" only when nothing before it names us — the
                # GSR/DCM orientations every Area holds, SETA, El Paso: a result with no site name said nobody's
                head = t.rsplit(" · ", 1)[0]
                if t.endswith("— NETA 65") and len(t) > 65:
                    self.assertNotRegex(head, r"NETA\s*65|Grapevine|La Vi[ñn]a|GV/LV", t)
                if not re.search(r"NETA\s*65|Grapevine|La Vi[ñn]a|GV/LV", head):
                    self.assertTrue(t.endswith("— NETA 65"), t)
                self.assertRegex(t, r"(AA events|Eventos de AA|Events|Eventos)( — NETA 65)?$")

    def test_the_events_structured_facts(self):
        for path, page in self.pages.items():
            body = page[page.index("<body"):]
            for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', body, re.S):
                e = json.loads(block)
                if e.get("@type") != "Event":
                    continue
                m = self.main(page)
                facts = text(section(m, "evp-facts-h"))
                with self.subTest(path):
                    # offers exactly where the page says it is free
                    free = bool(re.search(r"\b(Cost Free|Costo Gratis)\b", facts))
                    self.assertEqual("offers" in e, free and e["eventStatus"].endswith("EventScheduled"), path)
                    if "offers" in e:
                        self.assertEqual((e["offers"]["price"], e["offers"]["priceCurrency"]), (0, "USD"))
                    # the language its Quick facts say
                    if re.search(r"\b(Language English and Spanish|Idioma Español e inglés)\b", facts):
                        self.assertEqual(e.get("inLanguage"), ["en", "es"], path)
                    # one Place, a hybrid event's too (Mixed: no VirtualLocation) — never a meeting's link
                    self.assertEqual(e["location"]["@type"], "Place", path)
                    self.assertNotIn("VirtualLocation", json.dumps(e))
                    self.assertNotRegex(json.dumps(e), r"zoom\.us|meet\.google\.com")

    def test_a_moved_date_never_shows_its_series_flyer(self):
        """(content-7, review) The flyer a series' regular dates show (their card's) names the rule's weekday and time:
        a date of that series the host moved (one its page lists that is not a regular date: La Viña's December 16,
        November 18 with a dated flyer of its own) has it nowhere on its page — not its card's, its calendars', nor
        among "Flyers of similar events"; the series' page always shows a flyer of its own, its next date's.
        (round 54's fifth review) A page's own flyer is read by the markup the event pages write since round 54 — its
        large flyer while the event is to come, the small one once it is over (macros/event-page.njk: a.evp-flyer-big,
        a.evp-flyer-small) — as well as the card's a.cm-flyer-thumb, which the pages wrote until then: with that one
        alone this check found no series with a flyer and was skipped on every build of round 54, La Viña's moved
        November 18 unchecked. So that a later change of that markup cannot blind it again, the macro is read too."""
        drive = r'<a class="(?:cm-flyer-thumb|evp-flyer-big|evp-flyer-small)" href="https://drive\.google\.com/file/d/([\w-]{10,})/'
        macro = (ROOT / "src/_includes/macros/event-page.njk").read_text(encoding="utf-8")
        for cls in ("evp-flyer-big", "evp-flyer-small"):
            self.assertIn(f'<a class="{cls}" href="{{{{ f.view }}}}"', macro,
                          f"the event pages no longer write their flyer as <a class=\"{cls}\" href=…>: bring this check's "
                          "pattern (drive) in line with the macro, or it finds no flyer and is skipped")
        checked = 0
        for path, page in self.pages.items():
            m = re.fullmatch(r"(es/)?events/series/([^/]+)", path)
            if not m or m.group(2) == "committee-meeting":
                continue
            pre, key = m.group(1) or "", m.group(2)
            dates = [d for d in re.findall(r'class="ev-series-date"[^>]*href="[^"]*?/((?:es/)?events/[^"/]+)/"', page)
                     if d in self.pages]
            regular = [d for d in dates if d.startswith(f"{pre}events/ev-recurring-{key}-")]
            rule = {i for d in regular for i in re.findall(drive, self.pages[d])}
            if not rule:
                continue
            # (round 55) The page shows its next date's flyer (event-page-model.js). On the push that moves a series to
            # another week (config/site.yml week_of_month) the sync has not run yet: the next date is the new rule's, which
            # the day's data does not have — it has no page of its own in this build, and no flyer to show before the
            # sync. The Code check of that very push went red over it (La Viña's workshop). Any other series has its flyer
            tag, day = re.search(r'<(a|span) class="ev-series-date"[^>]*><time datetime="(\d{4}-\d{2}-\d{2})', page).groups()
            if tag == "a" or f"{pre}events/ev-recurring-{key}-{day}" in self.pages:
                self.assertRegex(section(self.main(page), "evp-flyer-h"), r"drive\.google\.com/file/d/", f"{path}: its flyer")
            for d in dates:
                if d in regular:
                    continue
                checked += 1
                for i in rule:
                    self.assertNotIn(i, self.pages[d], f"{d}: the series' regular flyer ({path})")
        if not checked:
            self.skipTest("no moved date of a series with a flyer in this build")

    def test_the_body_starts_with_the_hero(self):
        for path, page in self.pages.items():
            with self.subTest(path):
                self.assertNotRegex(self.main(page), r'<div class="mx-auto max-w-(?:5xl|3xl)">', path)

    def test_an_issue_with_its_stories_is_never_coming_soon(self):
        data = json.loads((ROOT / "data/site/articles.json").read_text(encoding="utf-8"))
        out = {(a["extra"]["publication"], a["extra"]["issue_key"]) for a in data.get("items", [])
               if (a.get("extra") or {}).get("issue_key") and (a.get("extra") or {}).get("publication") in ("gv", "lv")}
        months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
                  "November", "December"]

        def label(pub, key):
            y, m = int(key[:4]), int(key[5:7])
            if pub == "gv":
                return f"{months[m - 1]} {y}"
            return f"{months[m - 1]}–{months[m % 12]} {y + (1 if m == 12 else 0)}" if m < 12 else f"December {y}–January {y + 1}"
        said = {(pub, label(pub, key)) for pub, key in out}
        checked = 0
        for path, page in self.pages.items():
            if path.startswith("es/"):
                continue
            for tile in re.findall(r'<article class="card evp-issue[^"]*">.*?</article>', page, re.S):
                mag = "lv" if re.search(r'<p class="eyebrow">[^<]*La Viña', tile) else "gv"
                h = text(re.search(r"<h3[^>]*>(.*?)</h3>", tile, re.S).group(1))
                if (mag, h) in said:
                    checked += 1
                    self.assertNotIn("Coming soon", text(tile), f"{path}: {mag} {h}")
        if not checked:
            self.skipTest("no event page of this build shows an issue whose stories are out")

    def test_spanish_calendars_say_the_weekly_open_is_in_english(self):
        f = SITE_DIR / "es" / "meetings" / "weekly-open-gv.ics"
        if not f.exists():
            self.skipTest("no Grapevine Weekly Open calendar in this build")
        self.assertIn("SUMMARY:Grapevine Weekly Open AA Meeting (en inglés)", f.read_text(encoding="utf-8"))
        es_feed = (SITE_DIR / "es" / "events.ics").read_text(encoding="utf-8")
        self.assertNotRegex(es_feed, r"SUMMARY:Grapevine Weekly Open AA Meeting\r?\n")

    def test_a_passcode_is_in_details_and_nowhere_else(self):
        """(round 54) An event file's `passcode: "…"` line — data/site/events.json `extra.passcode`, there only once the
        sync has read the file: this check holds on a build of the data before that sync and on one after it — is
        printed in ONE place: the "Join online" row of that event's own page's Details, in English and in Spanish, in
        data-nosnippet + translate="no", while the event is to come; "About this event" beside it says the passcode no
        more. Whatever the day's data says:
          * every passcode line a page of this build prints is its own event's (a build of data without the field
            prints none: its pages are what they were before round 54);
          * an event to come whose record has the field with a link or a meeting ID has the line on both its pages;
          * the page of an event that is over, a cancelled event's notice and a series' page have none;
          * no copy made for machines says a passcode of the data after its word — the search indexes, llms.txt, the
            feeds, the sitemap, a page's head, its structured data, its share text —, and the event's calendar entry
            gets no "Passcode:" line of its own (it keeps the text's own sentence).
        The whole build compared with and without the field, output by output: tests/test_r54_passcode.py ThePages."""
        data = json.loads((ROOT / "data/site/events.json").read_text(encoding="utf-8"))
        line = re.compile(r'<span class="evp-fact-code">(Passcode|Código de acceso) <span class="([^"]*)"([^>]*)>([^<]*)</span></span>')
        after_its_word = r"(?i)(?:pass\s*code|password|contrase[ñn]a|c[oó]digo de acceso)[^a-z0-9<>]{0,12}%s(?![\w@*.-])"
        room = lambda x: bool(x.get("online_url") or x.get("meeting_id"))  # noqa: E731
        code_of = lambda ev: (ev.get("extra") or {}).get("passcode")  # noqa: E731
        # (the committee meeting's own records carry the settings' passcode — its own, older wiring: /meetings/)
        events = [ev for ev in data.get("items", []) if ev.get("category") != "committee"]
        own = {str(ev["extra"].get("slug") or ""): ev for ev in events if isinstance(code_of(ev), str) and code_of(ev) and room(ev["extra"])}
        own.pop("", None)
        printed = {}
        for path, page in self.pages.items():
            found = line.findall(self.main(page))
            if found:
                printed[path] = found
        shown = 0
        for path, found in printed.items():
            with self.subTest(prints_one=path):
                slug = path.split("/")[-1]
                self.assertNotIn("/series/", path, "a series' page prints no passcode")
                self.assertIn(slug, own, "a passcode line on the page of an event whose record has none")
                self.assertEqual(len(found), 1)
                label, classes, attrs, code = found[0]
                self.assertEqual(label, "Código de acceso" if path.startswith("es/") else "Passcode")
                self.assertEqual(html.unescape(code), own[slug]["extra"]["passcode"])
                # (data-nosnippet="" in a /aagrapevine/ build, whose pages are written out again for the prefix)
                self.assertRegex(attrs, r'^ translate="no" data-nosnippet(?:="")?$', "never translated, never quoted by a search engine")
                self.assertNotIn("hidden", classes.split())
                page = self.pages[path]
                self.assertNotIn("evp-banner is-past", page, "only while the event is to come")
                self.assertIn(found[0][0] + " <span", section(self.main(page), "evp-facts-h"), "in Details")
                self.assertIn('<div class="evp-fact-join">', page)
                # "About this event" says the passcode no more (its sentence about joining is left out)
                about = re.search(r'<article class="card card-pad evp-card.*?</article>', page, re.S)
                if about:
                    self.assertNotRegex(about.group(0), r'<span data-nosnippet(?:="")?>' + re.escape(code) + "</span>",
                                        "Details gives the passcode: the text's sentence about joining is left out")
                shown += 1
        for slug, ev in own.items():
            code = html.escape(ev["extra"]["passcode"])
            for pre in ("", "es/"):
                path = f"{pre}events/{slug}"
                with self.subTest(event=path):
                    page = self.pages.get(path)
                    if page is None:
                        # (no page: only an event the data itself counts as over may have lost it)
                        self.assertTrue(ev["extra"].get("past"), f"{path}: an event to come has its page")
                        continue
                    # (round 55: or a notice — an event whose file says cancelled before the sync has told the data)
                    if "evp-banner is-past" in page or "data-ev-cancelled" in page:
                        self.assertNotIn(path, printed, "over, or cancelled: no way to join on its page")
                        self.assertNotIn(f">{code}</span>", self.main(page))
                    else:
                        self.assertIn(path, printed, "to come, with a link or a meeting ID: the passcode is in its Details")
                    # its head, its structured data and its share text never say it
                    copies = [page.split("</head>", 1)[0], *re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S),
                              *re.findall(r'data-share-(?:text|title)="([^"]*)"', page)]
                    for c in copies:
                        self.assertNotRegex(html.unescape(c), after_its_word % re.escape(ev["extra"]["passcode"]))
        # a cancelled event's notice: no Details, no passcode line
        for ev in data.get("cancelled", []):
            slug = str((ev.get("extra") or {}).get("slug") or "")
            for pre in ("", "es/"):
                self.assertNotIn(f"{pre}events/{slug}", printed)
        # the copies made for machines, and the calendar entries
        codes = sorted({ev["extra"]["passcode"] for ev in events if isinstance(code_of(ev), str) and code_of(ev)})
        for rel in ("search-index.json", "es/search-index.json", "llms.txt", "es/llms.txt", "feed.xml", "es/feed.xml", "sitemap.xml"):
            f = SITE_DIR / rel
            self.assertTrue(f.exists(), rel)
            body = html.unescape(f.read_text(encoding="utf-8"))
            for code in codes:
                with self.subTest(copy=rel):
                    self.assertNotRegex(body, after_its_word % re.escape(code))
        for rel, lang in (("events.ics", "en"), ("es/events.ics", "es")):
            ics = (SITE_DIR / rel).read_text(encoding="utf-8").replace("\r\n ", "")
            for slug, ev in own.items():
                for block in ics.split("BEGIN:VEVENT")[1:]:
                    if f"UID:ev-manual-{slug}" in block:
                        with self.subTest(calendar=rel, event=slug):
                            self.assertNotRegex(block, r"\\n(?:Passcode|Código de acceso): ")
        # (said, so a run's log tells which state of the data it read: before the sync no record has the field)
        self.assertEqual(shown, 2 * len([s for s in own if f"events/{s}" in printed]))



# =============================================================================================== round 50, second pass
# What the second fix pass promises (findings.json; the owner's answers of 2026-12-14), on made-up events and data (the
# JavaScript itself) and on the build (Pass2Built, which CI runs on its own build: tests that never depend on the day's
# data):
#   * /events/' "Online" chip (finders-11, the owner): EVERY card that can be joined online — the committee meeting, the
#     Area Chairs' Zoom meetings, La Viña's workshop on Zoom, a hybrid event — beside its own kind (data-kind "area
#     online"); its count is those cards'; the chip says "Online" / "En línea".
#   * The Longview XLII Reunión (the owner: a full page): a content/events file with `type: calendar` that writes up a
#     La Viña calendar listing — shown as the listing was (GV & LV calendars, "La Viña calendar", La Viña's colour),
#     its `organizer:` said; the sync takes the listing and the file for one event (the same page, the same day) and
#     keeps the listing's id (calendar_ids), so its old /events/ev-lvcal-…/ address sends people on to the file's page.
#   * The Bingo card on an online-only date says "print them, or share them on screen" (events-13).
#   * Photos (a11y-8): another country's magazine cover said from its file name in the page's language; a folder name
#     in one hyphenated word read with spaces; the slideshow's picture takes its tile's alt text (browser test).
#   * The Fort Worth Spanish intergroup's Spanish name (the owner): "Oficina Intergrupal Hispana de Fort Worth".
#   * /meetings/' finder (finders-3): a group is found by its state's whole name, its region's name (our Area's office
#     regions too) and how it is attended, in both languages.
P2_ITEMS = [
    *ITEMS,
    # an event of La Viña's calendar written up by hand (the XLII Reunión's shape)
    item("2099-01-29-test-reunion", "Test Zone Gathering (in Spanish) — Longview", "2099-01-29", "2099-01-31",
         url="https://www.aalavina.org/get-involved/events/2099-01-29/test-reunion", tags=["la-vina", "convention"],
         type="calendar", organizer="A.A. Zona de Prueba", language="es", also_on_calendar="lv-calendar",
         calendar_match="url", calendar_ids=["ev:lvcal:test00000001"],
         **place("Maude Cobb Convention & Activity Center", "100 Grand Blvd", "Longview", "75604")),
    # an online meeting whose link is shared on request (the Area Chairs' shape) and the Fort Worth intergroup's
    item("2099-05-12-test-chairs", "Test Area Chairs Service Meeting", at(date(2099, 5, 12), "15:00"),
         at(date(2099, 5, 12), "16:00"), host="gv", type="service-meeting", online=True, platform="Zoom",
         contact="chairs@example.org", tags=["grapevine"]),
    item("2099-06-01-test-fw", "Test Intergroup Meeting (in Spanish) — Fort Worth", at(date(2099, 6, 1), "18:00"),
         at(date(2099, 6, 1), "21:00"), organizer="Fort Worth Spanish Intergroup", tags=["intergroup", "la-vina"],
         **place("Spanish Intergroup", "3224 W Seminary Dr", "Fort Worth", "76133")),
]

P2_JS = r"""
const C = await imp("eleventy/filters/committee.js");
const L = await imp("eleventy/filters/event-list.js");
const R = await imp("eleventy/event-redirects.js");
const PA = await imp("eleventy/filters/photo-alt.js");
const EM = await imp("eleventy/event-page-model.js");
const { site, items, built } = input;
const now = new Date(built);
const o = { facets: {}, cal: {}, org: {} };
for (const lang of ["en", "es"]) {
  const list = C.normalizeEvents(items, site, lang, { now, monthsBack: 0 });
  const by = (a) => list.find((e) => e.anchor === a || e.id === a);
  for (const e of list) if (!e.past) o.facets[lang + ":" + (e.anchor || e.id)] = L.facetsOf(e, site);
  const reunion = by("2099-01-29-test-reunion"), roundup = by("ev:gvcal:roundup00001");
  o.cal[lang] = {
    group: reunion.group, category: reunion.category, itemCategory: reunion.item.category,
    org: C.eventOrganizer(reunion, site, lang), roundupOrg: C.eventOrganizer(roundup, site, lang),
    ld: C.eventLd([reunion], site, lang)[0] || null,
  };
  o.org[lang] = C.eventOrganizer(by("2099-06-01-test-fw"), site, lang);
}
const rec = (a) => items.find((i) => i.extra && i.extra.slug === a) || items.find((i) => i.id === a);
o.calendarOf = { reunion: C.calendarOf(rec("2099-01-29-test-reunion")), listing: C.calendarOf(rec("ev:gvcal:roundup00001")),
  booth: C.calendarOf(rec("2099-02-13-test-booth")) };
o.old = { reunion: R.oldAnchors(rec("2099-01-29-test-reunion")), booth: R.oldAnchors(rec("2099-02-13-test-booth")) };
const ET = await imp("eleventy/filters/event-tone.js");
o.tone = { record: ET.eventTone(rec("2099-01-29-test-reunion")), shown: ET.eventTone(C.normalizeEvents(items, site, "en", { now, monthsBack: 0 })
  .find((e) => e.anchor === "2099-01-29-test-reunion")) };
o.redirects = R.eventRedirects([rec("2099-01-29-test-reunion"), rec("2099-02-13-test-booth")], [], { ...site, built })
  .map((r) => [r.lang, r.path, r.target]);
// /search/'s badge: the written-up listing is still its calendar's (La Viña), never "NETA 65" (eleventy/filters/library.js)
o.src = {};
for (const lang of ["en", "es"]) {
  const idx = JSON.parse(filters.searchIndexJson({ events: { items, cancelled: [] } }, { primary: [], footer: [] }, lang,
    { ...site, built }, { decks: [], problems: [] }));
  const srcOf = (it) => ((it && idx.items.find((e) => e.id === it.id)) || {}).src || null;
  o.src[lang] = { reunion: srcOf(rec("2099-01-29-test-reunion")), listing: srcOf(rec("ev:gvcal:roundup00001")),
    booth: srcOf(rec("2099-02-13-test-booth")) };
}
// the photos' words
const world = (name, title) => ({ title, item: { extra: { name, album: "International-Equivalent", path: ["photos", "International-Equivalent"] } } });
const covers = [world("Canada_La-Vigne-AA_1993-04-05.jpg", "Canada La-Vigne-AA 1993-04-05"),
  world("Russia_Az-Buki_1998_No2.jpg", "Russia Az-Buki 1998 No2"), world("Australia_Antenna_1991-Spring.jpg", "Australia Antenna 1991-Spring"),
  world("India_The-Twelfth-Step.jpg", "India The-Twelfth-Step"),
  { title: "Panel 75 Displays", item: { extra: { name: "Panel 75 Displays (20).jpeg", album: "2026 Displays" } } },
  world("Mexico_Plenitud-AA_20th-Anniversary.jpg", "Mexico Plenitud-AA 20th-Anniversary")];
o.alts = Object.fromEntries(["en", "es"].map((l) => [l, {
  world: PA.photoAlts(covers, "International-Equivalent", l, undefined, undefined, ["International-Equivalent"]),
  plain: PA.photoAlts(covers, "International-Equivalent", l),
}]));
o.human = ["International-Equivalent", "2026-11-14", "Covers-2026", "2026 Displays", "Historical Archive"].map(C.humanFolder);
// (round 54) "Useful links"' Bingo row: by kind, and only for an event held at a place
const pd = EM.eventPageData({ db: { events: { items, cancelled: [] }, drive: input.drive, pdfs: { items: [] },
    announcements: { items: [] }, audio_project: {}, articles: { items: [], issues: [] } },
  site: { ...site, built }, languages: ["en", "es"], presentations: { decks: [], problems: [] },
  orientation: { lessons: [] }, carry: {}, monthlyKeys: [] });
const prep = (p) => (p && p.m && Array.isArray(p.m.useful)
  ? { bingo: p.m.useful.filter((r) => r.bingo).map((r) => [r.id, r.textKey, (r.href.match(/[#&]where=([a-z]+)/) || [])[1] || ""]),
      rows: p.m.useful.map((r) => r.id) } : null);
o.bingo = {
  lvDate: prep(pd.pages.find((p) => p.lang === "en" && p.ev && p.ev.id === `ev:recurring:lv-monthly-workshop:${input.lv1}`)),
  booth: prep(pd.pages.find((p) => p.lang === "en" && p.ev && p.ev.anchor === "2099-02-13-test-booth")),
  gsr: prep(pd.pages.find((p) => p.lang === "en" && p.ev && p.ev.anchor === "2099-02-20-test-gsr")),
  hub: prep(pd.hubs.find((h) => h.lang === "en" && h.key === "lv-monthly-workshop")),
};
// /meetings/' finder: what a group is found by
const meetings = { type_labels: { GR: { en: "Grapevine", es: "Grapevine" }, O: { en: "Open", es: "Abierta" }, C: { en: "Closed", es: "Cerrada" } },
  sources: [{ id: "tyler", name: "Tyler office", url: "https://tyler.example.org", in_area: true, area_label: { en: "East Texas (Tyler)", es: "Este de Texas (Tyler)" }, ok: true }],
  groups: [{ id: "neta65", in_area: true, label: { en: "Our Area", es: "Nuestra Área" } }, { id: "fs", in_area: false, label: { en: "Arkansas & the Fort Smith area", es: "Arkansas y la zona de Fort Smith" } }],
  items: [
    { id: "mtg:a", name: "Poteau Group", day: 2, time: "19:00", city: "Poteau", state: "OK", attendance: "in_person", types: ["GR", "C"], in_area: false, sources: ["fs"], nearby: { id: "fs", label: { en: "Arkansas & the Fort Smith area", es: "Arkansas y la zona de Fort Smith" } } },
    { id: "mtg:b", name: "Big Book Group", day: 3, time: "12:00", city: "Rockwall", county: "Rockwall", attendance: "online", types: ["GR", "O"], in_area: true, sources: ["tyler"] },
    { id: "mtg:c", name: "Hybrid Group", day: 4, time: "18:00", city: "Tyler", attendance: "hybrid", types: ["GR"], in_area: true, sources: ["tyler"] }] };
const g = C.gvMeetings(meetings, "en", site);
const placesOf = (grp) => grp.places || [];
o.search = Object.fromEntries([...placesOf(g.areaGroup), ...g.nearbyGroups.flatMap(placesOf)].map((p) => [p.name, p.search]));
out(o);
"""


class Pass2(unittest.TestCase):
    r: dict = {}

    def res(self) -> dict:
        if not Pass2.r:
            Pass2.r = run_js(self, P2_JS, data={"items": P2_ITEMS, "site": SITE, "built": BUILT, "lv1": lv1.isoformat(),
                                                "drive": DRIVE}, now=BUILT)
        return Pass2.r

    def test_the_online_chip_takes_every_card_that_can_be_joined_online(self):
        f = self.res()["facets"]
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                for key, facets in f.items():
                    if not key.startswith(lang + ":"):
                        continue
                    self.assertEqual("online" in facets["kinds"], "online" in facets["modes"], key)
                    self.assertEqual(facets["kinds"][0], facets["kind"], f"{key}: its own kind first")
                self.assertEqual(f[f"{lang}:2099-02-20-test-gsr"]["kinds"], ["area", "online"], "hybrid: its kind, and online")
                self.assertIn("online", f[f"{lang}:2099-05-12-test-chairs"]["kinds"], "a Zoom link on request: online")
                self.assertNotIn("online", f[f"{lang}:2099-02-13-test-booth"]["kinds"], "in person only")
                self.assertEqual(f[f"{lang}:2099-01-29-test-reunion"]["kinds"], ["calendar"])
        lv = [v for k, v in f.items() if k.startswith("en:ev-recurring-lv-monthly-workshop")]
        self.assertTrue(lv)
        for v in lv:
            self.assertIn("online", v["kinds"], "La Viña's workshop on Zoom")
        words = json.loads((ROOT / "src/_i18n/evlist.json").read_text(encoding="utf-8"))["evlist.kind.online"]
        self.assertEqual(words, {"en": "Online", "es": "En línea"})

    def test_a_written_up_calendar_listing(self):
        r = self.res()
        self.assertEqual(r["calendarOf"], {"reunion": "lv-calendar", "listing": "gv-calendar", "booth": ""})
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                c = r["cal"][lang]
                self.assertEqual((c["group"], c["category"], c["itemCategory"]), ("calendar", "lv-calendar", "manual"))
                self.assertEqual(c["org"], {"@type": "Organization", "name": "A.A. Zona de Prueba"}, "its organizer: said")
                self.assertIsNone(c["roundupOrg"], "a bare listing: not ours to say")
                self.assertEqual(c["ld"]["organizer"]["name"], "A.A. Zona de Prueba")
                self.assertTrue(c["ld"]["description"], "its own words, not an outside listing's (left out)")
                self.assertEqual(c["ld"]["location"]["address"]["streetAddress"], "100 Grand Blvd")
        self.assertEqual(r["tone"], {"record": "lv", "shown": "lv"}, "La Viña's colour, as its listing had")
        for lang in ("en", "es"):
            self.assertEqual(r["src"][lang], {"reunion": "lv", "listing": "gv", "booth": "neta"}, f"/search/'s badge ({lang})")
        self.assertEqual(r["old"], {"reunion": ["ev-lvcal-test00000001"], "booth": []})
        self.assertEqual(sorted(r["redirects"]), [
            ["en", "/events/ev-lvcal-test00000001/", "/events/2099-01-29-test-reunion/"],
            ["es", "/es/events/ev-lvcal-test00000001/", "/es/events/2099-01-29-test-reunion/"]])

    def test_the_fort_worth_spanish_intergroups_name(self):
        org = self.res()["org"]
        self.assertEqual(org["en"]["name"], "Fort Worth Spanish Intergroup")
        self.assertEqual(org["es"]["name"], "Oficina Intergrupal Hispana de Fort Worth")
        # (the committee's own files say it too: Pass2Files — a content test, scripts/ops/gate_tests.py CONTENT_TESTS)


    def test_world_covers_and_folder_names_in_words(self):
        a = self.res()["alts"]
        self.assertEqual(a["en"]["world"][:4], ["La Vigne AA, Canada, April–May 1993", "Az Buki, Russia, 1998, No. 2",
                                                "Antenna, Australia, Spring 1991", "The Twelfth Step, India"])
        self.assertEqual(a["es"]["world"][:4], ["La Vigne AA, Canadá, abril–mayo de 1993", "Az Buki, Rusia, 1998, n.º 2",
                                                "Antenna, Australia, primavera de 1991", "The Twelfth Step, India"])
        self.assertEqual(a["en"]["world"][4], "Panel 75 Displays", "another album: its own words")
        # (review) an anniversary issue: in the page's language, never "20th Anniversary" on the Spanish page
        self.assertEqual([a["en"]["world"][5], a["es"]["world"][5]], ["Plenitud AA, Mexico, 20th Anniversary",
                                                                      "Plenitud AA, México, 20.º aniversario"])
        self.assertEqual(a["en"]["plain"][0], "Canada La-Vigne-AA 1993-04-05", "no album names given: as before")
        self.assertEqual(self.res()["human"], ["International Equivalent", "2026-11-14", "Covers-2026", "2026 Displays",
                                               "Historical Archive"])

    def test_no_bingo_on_an_online_only_date(self):
        """(events-13, round 50) On an event held online only the Bingo card said "print them, or share them on screen".
        (round 54) There is none there: the Bingo row is for the kinds the committee brings a table to, at a place —
        never La Viña's workshop on Zoom, its series' page nor any event held online only; our booth and a hybrid Area
        orientation keep theirs, "print the cards and bring them"."""
        b = self.res()["bingo"]
        self.assertEqual(b["lvDate"]["bingo"], [], "La Viña's workshop on Zoom: no Bingo cards")
        self.assertEqual(b["hub"]["bingo"], [])
        self.assertNotIn("bingo", b["lvDate"]["rows"] + b["hub"]["rows"])
        self.assertEqual(b["booth"]["bingo"], [["bingo", "evpage.sec.bingo_text", "booth"]])
        self.assertEqual(b["gsr"]["bingo"], [["bingo", "evpage.sec.bingo_text", "assembly"]], "hybrid: a place to bring them to")
        words = json.loads((ROOT / "src/_i18n/evpage.json").read_text(encoding="utf-8"))
        self.assertNotIn("evpage.sec.bingo_text_online", words, "no row to say it on: the words went with it")
        self.assertIn("print the cards and bring them", words["evpage.sec.bingo_text"]["en"])
        self.assertIn("imprime las tarjetas y llévalas", words["evpage.sec.bingo_text"]["es"])

    def test_the_meetings_finder_words(self):
        s = self.res()["search"]
        poteau, rockwall, tyler = s["Poteau Group"], s["Big Book Group"], s["Hybrid Group"]
        for w in ("oklahoma", "arkansas & the fort smith area", "arkansas y la zona de fort smith", "closed", "cerrada",
                  "in person", "en persona"):
            self.assertIn(w, poteau)
        for w in ("texas", "east texas (tyler)", "este de texas (tyler)", "online", "en linea", "open", "abierta"):
            self.assertIn(w, rockwall)
        self.assertNotIn("in person", rockwall)
        for w in ("in person", "online", "hybrid"):
            self.assertIn(w, tyler)


class Pass2Files(unittest.TestCase):
    """(round 50's acceptance: apart from Pass2, the code's tests) What the committee's files say — a content test
    (scripts/ops/gate_tests.py CONTENT_TESTS): a past event's file may go, a setting may be reworded."""

    def test_the_fort_worth_spanish_intergroups_name_in_the_files(self):
        for f in ("content/events/2026-12-22-lv-intergroup-meeting-fort-worth.md", "config/site.yml"):
            path = ROOT / f
            if not path.is_file():
                continue                       # (a past event's file the committee took out)
            with self.subTest(file=f):
                self.assertNotRegex(path.read_text(encoding="utf-8"), r"Oficina Intergrupal(?! Hispana)", f)


# (round 50's acceptance) The XLII Reunión's file as the owner gave it (2026-12-14), the sync's code tested on this copy —
# never on the committee's own file, which they may edit or take out once the event is over (Pass2SyncFile reads that).
XLII_FILE = """---
title: "XLII North Texas Zone A.A. Gathering (in Spanish) — Longview"
title_es: "XLII Reunión de A.A. Zona Norte de Texas — A.A. un camino a la vida"
start: 2027-01-29
end: 2027-01-31
location: "Maude Cobb Convention & Activity Center, 100 Grand Blvd, Longview, TX 75604"
url: "https://www.aalavina.org/get-involved/events/2027-01-29/xlii-reunion-de-aa-zona-norte-de-texas-aa-un-camino-la-vida"
type: calendar
organizer: "A.A. Zona Norte de Texas"
language: es
tags: [la-vina, convention]
lang: en
summary_es: "La XLII Reunión de A.A. Zona Norte de Texas, «A.A. un camino a la vida», en español: del viernes 29 al domingo 31 de enero de 2027 en el Maude Cobb Convention & Activity Center (100 Grand Blvd, Longview, TX 75604). Los horarios aún no se han anunciado; la reunión está en el calendario de eventos de La Viña."
---
The XLII North Texas Zone A.A. Gathering (XLII Reunión de A.A. Zona Norte de Texas), “A.A. un camino a la vida”, held in Spanish: Friday, January 29 to Sunday, January 31, 2027, at the Maude Cobb Convention & Activity Center (100 Grand Blvd, Longview, TX 75604). The times have not been announced yet; the gathering is on La Viña's events calendar.
"""


def check_xlii_file(case: unittest.TestCase, manual: dict) -> None:
    x = manual["extra"]
    case.assertEqual((x["start"], x["end"], x["all_day"]), ("2027-01-29", "2027-01-31", True), "the days only")
    case.assertEqual(x["location"], "Maude Cobb Convention & Activity Center, 100 Grand Blvd, Longview, TX 75604")
    case.assertEqual((x.get("type"), x.get("language"), x.get("organizer")), ("calendar", "es", "A.A. Zona Norte de Texas"))
    case.assertIn("la-vina", manual["tags"])
    case.assertEqual(manual["i18n"]["title"]["es"] if manual.get("i18n") else x["own_i18n"]["title"]["es"],
                     "XLII Reunión de A.A. Zona Norte de Texas — A.A. un camino a la vida")
    case.assertNotRegex(json.dumps(manual, ensure_ascii=False), r"\b\d{1,2}:\d{2}\b|[ap]\. ?m\.|\b\d{1,2} ?[AP]M\b",
                        "no hour is made up")


class Pass2SyncFile(unittest.TestCase):
    """The committee's own XLII Reunión file, while they keep it — a content test (gate_tests.py CONTENT_TESTS)."""

    def test_the_file(self):
        path = Pass2Sync.FILE
        if not path.is_file():
            self.skipTest("the committee took the XLII Reunión's file out (a past event's file may go)")
        sys.path.insert(0, str(ROOT))
        from zoneinfo import ZoneInfo
        from scripts.sync import announcements as A
        check_xlii_file(self, A.parse_event(path, ZoneInfo("America/Chicago")))


class Pass2Sync(unittest.TestCase):
    """The XLII Reunión's file (XLII_FILE, a copy) and La Viña's listing of it: one event, the file's (the sync)."""

    LISTING_ID = "ev:lvcal:38bd9dd925aa"
    FILE = ROOT / "content" / "events" / "2027-01-29-xlii-reunion-de-a-a-zona-norte-de-texas-a-a-un-camino.md"

    def setUp(self):
        import tempfile
        sys.path.insert(0, str(ROOT))
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.copy = Path(self.tmp.name) / self.FILE.name
        self.copy.write_text(XLII_FILE, encoding="utf-8")

    def parts(self):
        from datetime import datetime, timezone
        from scripts.sync import announcements as A
        from scripts.sync import build_data as B
        from test_r20_meeting import ctx_with
        ctx = ctx_with(now=datetime(2026, 12, 14, 18, 0, tzinfo=timezone.utc))
        manual = A.parse_event(self.copy, ctx.tz)
        manual["category"] = "manual"
        manual.setdefault("extra", {})["slug"] = self.FILE.stem
        listing = {"id": self.LISTING_ID, "source": "calendar", "kind": "event", "category": "lv-calendar",
                   "url": "https://www.aalavina.org/get-involved/events/2027-01-29/xlii-reunion-de-aa-zona-norte-de-texas-aa-un-camino-la-vida",
                   "title": "XLII REUNIÓN DE A.A. ZONA NORTE DE TEXAS ( A.A. Un Camino a la vida )", "date": "2027-01-29",
                   "extra": {"start": "2027-01-29", "end": "2027-01-31", "all_day": True, "city": "Longview", "state": "TX",
                             "location": "Maude Cobb Convention Center, Longview, TX 75604", "site": "lavina"}}
        return A, B, ctx, manual, listing

    def test_the_file(self):
        _A, _B, _ctx, manual, _listing = self.parts()
        check_xlii_file(self, manual)

    def test_one_event_and_its_old_addresses(self):
        _A, B, ctx, manual, listing = self.parts()
        kept = B.merge_calendar_duplicates(ctx, [manual], [listing])
        self.assertEqual(kept, [], "La Viña's listing is shown once: the file")
        x = manual["extra"]
        self.assertEqual((x["also_on_calendar"], x["calendar_match"], x["calendar_ids"]), ("lv-calendar", "url", [self.LISTING_ID]))
        # the last events.json had the listing under its readable address — the file's name, so no alias…
        prev = {"items": [{**listing, "extra": {**listing["extra"], "slug": self.FILE.stem}}], "cancelled": []}
        B.pin_event_slugs(ctx, [manual], prev)
        self.assertEqual(manual["extra"]["slug"], self.FILE.stem)
        self.assertNotIn("slug_aliases", manual["extra"])
        # …and under another one: that one sends people on too
        m2 = {**manual, "extra": {k: v for k, v in manual["extra"].items() if k != "slug_aliases"}}
        prev2 = {"items": [{**listing, "extra": {**listing["extra"], "slug": "2027-01-29-xlii-old", "slug_aliases": ["2027-01-29-older"]}}]}
        B.pin_event_slugs(ctx, [m2], prev2)
        self.assertEqual(m2["extra"]["slug_aliases"], ["2027-01-29-older", "2027-01-29-xlii-old"])
        r = run_js(self, """const R = await imp("eleventy/event-redirects.js");
          out(R.eventRedirects([input], [], { built: "2026-12-14T18:00:00Z" }).map((x) => [x.lang, x.path, x.target]));""",
                   data=m2, now="2026-12-14T18:00:00Z")
        stem = self.FILE.stem
        self.assertEqual(sorted(r), sorted([[l, f"{p}/events/{a}/", f"{p}/events/{stem}/"]
                                            for l, p in (("en", ""), ("es", "/es"))
                                            for a in ("ev-lvcal-38bd9dd925aa", "2027-01-29-older", "2027-01-29-xlii-old")]))

    def test_the_old_addresses_last_every_sync(self):
        """Review: the listing is merged away at the first sync, so it is in no later events.json — and La Viña may drop
        it: the file's own last record keeps its old addresses (its aliases, its listings' ids) from then on."""
        import copy
        _A, B, ctx, _m, listing = self.parts()
        prev = {"items": [{**listing, "extra": {**listing["extra"], "slug": "2027-01-29-xlii-old", "slug_aliases": ["2027-01-29-older"]}}]}
        want = ["2027-01-29-older", "2027-01-29-xlii-old"]
        for n, listed in ((1, True), (2, True), (3, False), (4, False)):
            with self.subTest(sync=n):
                _A, _B, _ctx, manual, fresh = self.parts()          # the file read again, its extra fresh
                kept = B.merge_calendar_duplicates(ctx, [manual], [fresh] if listed else [])
                self.assertEqual(kept, [])
                B.pin_event_slugs(ctx, [manual], prev)
                x = manual["extra"]
                self.assertEqual((x["slug"], x.get("slug_aliases"), x.get("calendar_ids")), (self.FILE.stem, want, [self.LISTING_ID]))
                prev = {"items": [copy.deepcopy(manual)], "cancelled": []}
        # a new listing of that day and title (another calendar's) never takes an address the file sends on from
        other = {**listing, "id": "ev:gvcal:000000000001", "category": "gv-calendar", "title": "XLII old",
                 "extra": {**listing["extra"], "site": "grapevine"}}
        _A, _B, _ctx, manual, _l = self.parts()
        B.pin_event_slugs(ctx, [manual, other], prev)
        self.assertEqual(other["extra"]["slug"], "2027-01-29-xlii-old-2")



def flat_css(css: str) -> str:
    """CSS without its comments, on one line."""
    return re.sub(r"\s+", " ", re.sub(r"/\*.*?\*/", " ", css, flags=re.S))


class Pass2Css(unittest.TestCase):
    css = flat_css((ROOT / "src/assets/css/areas/committee.css").read_text(encoding="utf-8"))

    def test_an_event_pages_card_is_always_drawn(self):
        """engines-3: Safari aimed a link below the card by its 21.5rem placeholder (up to ~450px off). (round 54) An
        event page's own card — "About this event", article.evp-card — is no .cm-event any more (the class whose cards
        are left undrawn until they come near: content-visibility: auto), so nothing of it can be skipped, and the rule
        that exempted it went with its reason (round 54's review: dead code). The guard that stays: the card never
        becomes a .cm-event again, no part of an event's page is one, and no rule gives an .evp-* part
        content-visibility."""
        start = self.css.index("@supports selector(:has(*)) {")
        block = self.css[start:start + 1500]
        self.assertIn(".cm-event { content-visibility: auto;", block)
        self.assertNotIn(".evp-card", block)
        self.assertEqual(re.findall(r"\.evp-[\w-]+[^{}]*\{[^{}]*content-visibility[^{}]*\}", self.css), [])
        partial = (ROOT / "src/_includes/partials/event-page.njk").read_text(encoding="utf-8")
        cards = re.findall(r'<article class="([^"]*\bevp-card\b[^"]*)"', partial)
        self.assertEqual(len(cards), 1, "the page's own card")
        self.assertNotIn("cm-event", cards[0].split())
        for name in ("partials/event-page.njk", "macros/event-page.njk"):
            code = re.sub(r"\{#.*?#\}", "", (ROOT / "src/_includes" / name).read_text(encoding="utf-8"), flags=re.S)
            self.assertNotRegex(code, r'class="[^"]*\bcm-event\b', name)

    def test_reduced_motion_has_no_seconds_tile(self):
        """a11y-10: with motion reduced the countdown changes once a minute — no seconds tile, three tiles a row."""
        self.assertIn(':root[data-motion="reduce"] .cm-tiles > .cm-tile:nth-child(4) { display: none; }', self.css)
        self.assertIn("@media (prefers-reduced-motion: reduce) { .cm-tiles { grid-template-columns: repeat(3, minmax(0, 1fr)); }"
                      " .cm-tiles > .cm-tile:nth-child(4) { display: none; } }", self.css)
        js = (ROOT / "src/assets/js/committee.js").read_text(encoding="utf-8")
        self.assertIn("if (!calm) this.s = Math.floor((diff % 6e4) / 1e3);", js)

    def test_next_up_titles_have_no_limit_of_lines(self):
        """(round 55) Two lines on a phone and three on a tablet (screens-6) still cut the longest names: no limit cuts
        none. Three to a row only from 768px at the default settings; the day's words shrink for a range ("29–31")."""
        rules = re.findall(r"\.ev-nextup-t \{([^}]*)\}", self.css)
        self.assertEqual(len(rules), 1, "one rule for a title")
        self.assertNotRegex(rules[0], r"line-clamp|overflow: hidden|white-space")
        self.assertIn("hyphens: manual;", rules[0], "its longest word, not its longest syllable (a phone's browser has the dictionary)")
        self.assertIn(".ev-nextup-b { flex: 1 1 0%; min-width: auto; max-width: 100%; overflow-wrap: break-word; }", self.css)
        self.assertIn("@media (width >= 48rem) { .ev-nextup-list { grid-template-columns: repeat(3, minmax(0, 1fr)); } } "
                      ':root:where(.gv-prefs):is([data-text="115"], [data-text="130"], [data-text="150"], [data-spacing="relaxed"]) '
                      ".ev-nextup-list { grid-template-columns: minmax(0, 1fr); }", " ".join(self.css.split()))
        page = (ROOT / "src/pages/events.njk").read_text(encoding="utf-8")
        self.assertIn("""<span class="ev-nextup-day{{ ' is-range' if ev.tile.range }}" aria-hidden="true">""", page)
        self.assertRegex(self.css, r"\.ev-nextup-day\.is-range \.ev-nextup-n \{ font-size:")

    def test_small_labels_are_11px_or_more(self):
        """uiux-11 / screens-9: the labels the audit measured under 11px (and the 11.2–11.5px ones it named)."""
        for sel in (".cm-mini-tile span", ".cm-tile-mon", ".cm-tile-wd", ".cm-chip-count", ".cm-gvg-where", ".cm-gvg-extra",
                    ".cm-gvg-today", ".ev-legend-label", ".ev-series-moved", ".ev-nextup-day", ".cm-cal-mon"):
            m = re.search(re.escape(sel) + r" \{[^}]*?font-size: ([\d.]+)rem", self.css)
            self.assertIsNotNone(m, sel)
            self.assertGreaterEqual(float(m.group(1)), 0.6875, sel)
        m = re.search(r"\.cm-tile-range \.cm-tile-mon, \.cm-tile-range \.cm-tile-wd \{[^}]*font-size: ([\d.]+)rem", self.css)
        self.assertGreaterEqual(float(m.group(1)), 0.6875)

    def test_resource_links_are_24px_with_a_mouse(self):
        """a11y-6: the event pages' guide links were 17px tall on a 21px pitch."""
        self.assertIn(".evp-res-links > li > a { display: inline-flex; align-items: center; min-height: 1.5rem; }", self.css)

    def test_the_styles_of_round_54s_second_review(self):
        """The event pages' style rules of round 54's second review, as written (what each one does in a browser:
        tests/browser/test_r54_event_pages.py, test_r38_large_text.py, test_r50_print.py — these are the rules a
        browser of today cannot show: one for browsers without :has(), declarations that never applied):
          · a browser that does not know :has() drops the rule that lets the hero's open calendar menu hang over the
            page — for those alone the compact hero shows its content while the focus is inside it;
          · four declarations that a later layer (the buttons' and the links' utilities) always answered are gone,
            and the description's width is said of the paragraph it reaches (never of the Markdown box);
          · the fold's rows begin 0.875rem under its bar; a row's linked title is underlined; a row's links stand
            apart on a phone; the past banner's link keeps its line's height; a past flyer's buttons stay beside it;
            Data saver's empty flyer box; the breadcrumb's own step gives way first; a small card's thumbnail goes
            under the date tile below 24.5rem, at 115 % and with relaxed spacing too; the magazines' tiles wrap; the
            committee cards' two buttons at the default settings; the Details' value at relaxed spacing.
        (round 54's third review) As that review ruled them: the fold's 0.875rem (0.75 left Chrome a sliver of the bar
        that opened the first folded link); a past flyer's ONE button from 7rem, two from 8rem — (fourth review) ONE
        from its label's own one-line width (max-content; 7rem where the keyword is not known); the magazines' tiles
        by their own longest word (min-content; 7.5em, with relaxed spacing 9em, without the keyword); the thumbnail's two rules with relaxed spacing at every text size, each
        behind the settings' gate; the committee cards' buttons 8.4rem by a plain rule, the 9.5rem back behind the
        gate (the settings' class is named in no other way: tests/test_r33_prefs.py); the "About" heading's icon
        steps aside at 130 % with relaxed spacing too; a phone's meeting ID and passcode each under their label.
        (round 54's fourth and fifth reviews) A flyer tile's title has no limit of lines, and stays inside its tile (it
        may be narrower than its longest glued piece; a piece is never wider than the title); a magazine tile's link
        counts its words as words under 30rem at larger text; and — older than the round — /meetings/' agenda step's
        time may wrap at larger text (areas/access.css)."""
        css = self.css
        # a browser without :has(): the fallback right after the rule it stands in for, wrapped so no other reads it
        self.assertIn(".gv-hero:has(.evp-hero-actions .cm-menu[open]) { overflow: visible; z-index: 30; } "
                      "@supports not selector(:has(*)) { .gv-hero.evp-hero:focus-within { overflow: visible; z-index: 30; } }", css)
        # (the class the fallback reads: every event page's and series page's hero, and the committee meeting's)
        for page in ("_includes/partials/event-page.njk", "pages/events-committee.njk"):
            self.assertIn('{ class: "evp-hero" }) %}', (ROOT / "src" / page).read_text(encoding="utf-8"), page)
        # the declarations that never applied (display and text-align of a button, a link's weight) are gone …
        self.assertIn(".evp-join { width: fit-content; max-width: 100%; margin-block: 0.35rem 0.2rem; white-space: normal; }", css)
        self.assertIn(".evp-row-act { grid-column: 2; justify-self: start; max-width: 100%; margin-top: 0.6rem; white-space: normal; }", css)
        self.assertIn(".evp-chip-all { display: inline-flex; align-items: center; gap: 0.3rem; margin-inline-start: 0.35rem; font-size: 0.875rem; }", css)
        # … and the description's 68ch is the plain paragraph's (the Markdown box keeps max-w-none: partials/event-page.njk)
        self.assertIn(".evp-card p.evp-text { max-width: 68ch; }", css)
        self.assertNotIn(".evp-card .evp-text {", css)
        self.assertIn('<div class="evp-text prose-site cm-md mt-3 max-w-none text-[0.95rem]"', (ROOT / "src/_includes/partials/event-page.njk").read_text(encoding="utf-8"))
        for rule in (
                # the fold: its rows begin clear of the bar (a row's title reaches 0.7rem above its words)
                ".evp-rows-more > .evp-rows { margin-top: 0; padding: 0.875rem 0.9rem 0.9rem; }",
                ".evp-res-link::after { content: \"\"; position: absolute; inset: -0.7rem 0; }",
                # a linked title shows it, quietly
                ".evp-res-link { position: relative; text-decoration: underline; text-decoration-color: color-mix(in srgb, currentColor 30%, transparent); "
                "text-decoration-thickness: 1px; text-underline-offset: 3px; }",
                # a row's own links stand apart on a phone and a touch screen
                "@media (width < 40rem), (pointer: coarse) { .evp-res-links { row-gap: 0.5rem; } }",
                # the past banner's link: its 44px as room of its own, as the Details' links
                ".evp-facts dd > a.tap-link, .evp-banner a.tap-link { position: relative; display: inline-block; min-height: 0; }",
                ".evp-facts dd > a.tap-link::after, .evp-banner a.tap-link::after { content: \"\"; position: absolute; inset: -0.6625rem 0; }",
                # a past flyer's buttons beside its tile: one from its label's own one-line width (max-content: the last
                # of the four rules — 7rem where a browser does not know the keyword as a flex basis), two from 8rem
                # (without :has(): 8rem for both)
                ".evp-flyer-small-row > .evp-btns { margin-top: 0; flex: 1 1 7rem; } "
                ".evp-flyer-small-row > .evp-btns:has(> :nth-child(2)) { flex-basis: 8rem; } "
                "@supports not selector(:has(*)) { .evp-flyer-small-row > .evp-btns { flex-basis: 8rem; } } "
                ".evp-flyer-small-row > .evp-btns:not(:has(> :nth-child(2))) { flex-basis: max-content; }",
                # (fourth review) a flyer tile's title: whole, with no limit of lines — (fifth review) and inside its
                # tile: it may be narrower than its longest glued piece, and a piece is never wider than the title
                ".evp-flyer-title { font-size: 0.875rem; font-weight: 600; line-height: 1.35; overflow-wrap: anywhere; } "
                ".evp-flyer-title { min-width: 0; } .evp-flyer-title > .inline-block { max-width: 100%; }",
                # Data saver: the large flyer's empty box
                ':root[data-saver="on"]:not(.pwa-imgs) .evp-flyer-big-pic { aspect-ratio: auto; min-height: 8rem; }',
                # the breadcrumb: the page's own step gives way first, by 100,000 to 1
                ".evp-crumbs .evp-crumb-here { flex: 0 100000 auto; min-width: 2.75rem; }",
                # the About card's link button on a small phone at larger text
                '@media (width < 30rem) { :root:where(.gv-prefs):is([data-text="130"], [data-text="150"], [data-spacing="relaxed"]) .evp-card-btns > a { padding-inline: 0.5rem; } }',
                # the Details' value with relaxed spacing
                ':root:where(.gv-prefs)[data-spacing="relaxed"] .evp-facts dd { flex-basis: 9rem; }',
                # the magazines' tiles at larger text and relaxed spacing
                # (their words under the cover only where the tile's own longest word would not fit beside it —
                # min-content, the widths before it for a browser that does not know the keyword —, never hyphenated)
                ':root:where(.gv-prefs):is([data-text="130"], [data-text="150"], [data-spacing="relaxed"]) .evp-issue { flex-wrap: wrap; } '
                ':root:where(.gv-prefs):is([data-text="130"], [data-text="150"]) .evp-issue > .min-w-0 { flex: 1 1 7.5em; flex-basis: min-content; } '
                ':root:where(.gv-prefs)[data-spacing="relaxed"] .evp-issue > .min-w-0 { flex: 1 1 9em; flex-basis: min-content; } '
                ':root:where(.gv-prefs):is([data-text="130"], [data-text="150"], [data-spacing="relaxed"]) .evp-issue > .min-w-0 :is(p, h3, a) { hyphens: manual; }',
                # the committee cards' two buttons: 8.4rem by the plain rule, the 9.5rem back with any reading setting
                # (the rule right after it, behind the gate)
                ".evp-cm-card .cm-ev-btns { grid-template-columns: repeat(auto-fit, minmax(min(100%, 8.4rem), 1fr)); } "
                ':root:where(.gv-prefs):is([data-text="115"], [data-text="130"], [data-text="150"], [data-spacing="relaxed"]) .evp-cm-card .cm-ev-btns '
                "{ grid-template-columns: repeat(auto-fit, minmax(min(100%, 9.5rem), 1fr)); }",
                # a small card's thumbnail under the date tile: below 24.5rem, at every setting but 130 % and 150 % —
                # and with relaxed spacing at those two as well
                '@container (width < 24.5rem) { :root:not([data-text="130"], [data-text="150"]) .evp-mini:has(> .evp-mini-thumb), '
                ':root:where(.gv-prefs)[data-spacing="relaxed"] .evp-mini:has(> .evp-mini-thumb) { '
                "display: grid; grid-template-columns: auto minmax(0, 1fr); row-gap: 0.5rem; align-content: start; }",
                ':root:not([data-text="130"], [data-text="150"]) .evp-mini:has(> .evp-mini-thumb) > .evp-mini-thumb, '
                ':root:where(.gv-prefs)[data-spacing="relaxed"] .evp-mini:has(> .evp-mini-thumb) > .evp-mini-thumb { grid-column: 1; grid-row: 2; justify-self: center; }',
                ':root:not([data-text="130"], [data-text="150"]) .evp-mini:has(> .evp-mini-thumb) > .min-w-0, '
                ':root:where(.gv-prefs)[data-spacing="relaxed"] .evp-mini:has(> .evp-mini-thumb) > .min-w-0 { grid-column: 2; grid-row: 1 / span 2; } }',
                # … and with relaxed spacing, too narrow for 12em of words beside the tile: the words under it (the
                # same weight as the rules above: written after them, these answer them)
                '@container (width < 19.1rem) { :root:where(.gv-prefs)[data-spacing="relaxed"] .evp-mini:has(> .evp-mini-thumb) > .evp-mini-thumb '
                "{ grid-column: 2; grid-row: 1; justify-self: start; } "
                ':root:where(.gv-prefs)[data-spacing="relaxed"] .evp-mini:has(> .evp-mini-thumb) > .min-w-0 { grid-column: 1 / -1; grid-row: 2; } }',
                # (round 55) … and at 115 %, in a cell under 17rem: a longer word of a title has the card's width
                '@container (width < 17rem) { :root:where(.gv-prefs)[data-text="115"] .evp-mini:has(> .evp-mini-thumb) > .evp-mini-thumb '
                "{ grid-column: 2; grid-row: 1; justify-self: start; } "
                ':root:where(.gv-prefs)[data-text="115"] .evp-mini:has(> .evp-mini-thumb) > .min-w-0 { grid-column: 1 / -1; grid-row: 2; } }',
                # a phone: the meeting ID and the passcode each under their label
                "@media (width < 30rem) { .evp-facts .evp-fact-code > span { display: block; width: fit-content; } }"):
            with self.subTest(rule=rule[:70]):
                self.assertIn(rule, css)
        self.assertNotIn("21.5rem", css.split(".evp-mini-cell { container-type: inline-size; }")[1].split("@container (width < 14rem)")[0])
        # (fourth review: no rule gives a tile's title a limit of lines any more — any limit cuts some later title)
        self.assertNotRegex(css, r"\.evp-flyer-title \{[^}]*(?:line-clamp|overflow: hidden|display:)")
        # (the narrower cell's rules come AFTER the wider one's: of one weight, the later answers)
        self.assertLess(css.index("@container (width < 24.5rem)"), css.index("@container (width < 19.1rem)"))
        self.assertLess(css.index("@container (width < 24.5rem)"), css.index("@container (width < 17rem)"))
        # (the settings' class is in these rules as the gate alone — the round-33 rule, checked for every stylesheet in
        # tests/test_r33_prefs.py: said here for the two rules that broke it for a day)
        self.assertNotIn(":not(.gv-prefs)", css)
        self.assertNotIn(':root[data-spacing="relaxed"]', css)
        # the small cards' words with relaxed spacing (areas/access.css): 12em, the rows inside keep the default
        access = flat_css((ROOT / "src/assets/css/areas/access.css").read_text(encoding="utf-8"))
        self.assertIn(':root:where(.gv-prefs)[data-spacing="relaxed"] main a.cm-mini-card > .min-w-0 { --text-col-min: 12em; } '
                      ':root:where(.gv-prefs)[data-spacing="relaxed"] main a.cm-mini-card > .min-w-0 * { --text-col-min: initial; }', access)
        # (round 55) the list's large cards: room for a word of 15 letters beside a flyer, else the flyer goes under the
        # words (the relaxed rule after the other: of one weight, the later answers)
        self.assertIn(':root:where(.gv-prefs):is([data-text="130"], [data-text="150"]) main .cm-event > .min-w-0 { --text-col-min: 11.5em; } '
                      ':root:where(.gv-prefs)[data-spacing="relaxed"] main .cm-event > .min-w-0 { --text-col-min: 14em; } '
                      ':root:where(.gv-prefs):is([data-text="130"], [data-text="150"], [data-spacing="relaxed"]) '
                      'main .cm-event > .min-w-0 > * { --text-col-min: initial; }', access)
        # (fourth review) a magazine tile's link under 30rem at 130 %, 150 % or relaxed spacing: its words count as
        # words again ("See this issue" and its arrow never broken in two where the words stand under the cover)
        self.assertIn('@media (width < 30rem) { '
                      ':root:where(.gv-prefs):is([data-text="130"], [data-text="150"], [data-spacing="relaxed"]) '
                      'main .evp-issue > .min-w-0 > a.inline-flex, '
                      ':root:where(.gv-prefs):is([data-text="130"], [data-text="150"], [data-spacing="relaxed"]) '
                      'main .evp-issue > .min-w-0 > a.inline-flex > :not(svg) { overflow-wrap: break-word; } }', access)
        # (fifth review, older than the round) /meetings/: a timed agenda step's time may wrap at its spaces at larger
        # text ("hacia las 7:02 p. m." pushed the Spanish page 37px sideways on a 320px phone at 150 %, relaxed)
        self.assertIn(':root:where(.gv-prefs):is([data-text="130"], [data-text="150"], [data-spacing="relaxed"]) .cm-step-at '
                      "{ white-space: normal; }", access)
        self.assertIn(".cm-step-at { font-size: 0.8rem; font-weight: 700; font-variant-numeric: tabular-nums; color: var(--c-gv); "
                      "white-space: nowrap; }", css)
        # the hero's white focus ring leaves the menu's white panel alone (main.css)
        main_css = flat_css((ROOT / "src/assets/css/main.css").read_text(encoding="utf-8"))
        self.assertIn(".gv-hero :focus-visible:not(.cm-menu-panel *), .page-hero :focus-visible:not(.cm-menu-panel *) { outline-color: #fff; }", main_css)
        # the "About" card's heading: its icon may step aside (the site's .lt-fold)
        self.assertIn('<h2 id="evp-about-h" class="card-h"><span class="text-gv lt-fold">', (ROOT / "src/_includes/partials/event-page.njk").read_text(encoding="utf-8"))
        self.assertIn('@media (width < 24rem) { :root:where(.gv-prefs)[data-text="150"] main .lt-fold { display: none; } } '
                      '@media (width < 24rem) { :root:where(.gv-prefs)[data-text="130"][data-spacing="relaxed"] main .lt-fold { display: none; } }', access)

    def test_a_lone_last_photo(self):
        """uiux-15: the big photo takes two more cells where the album would leave one photo alone on its last row."""
        for c, span in (("3", "grid-row: span 3"), ("4", "grid-column: span 3"), ("5", "grid-column: span 3"),
                        ("6", "grid-column: span 3")):
            self.assertIn(f":is(.cm-lone-{c}, .cm-lone-{c}-all.is-all, html:not(.cm-js) .cm-lone-{c}-all) > .cm-photo-feature "
                          f"{{ {span}; }}", self.css)
        # (review) a phone's 2 columns: the big photo covers whole rows there — the last photo takes the row
        self.assertIn("@media (width < 40rem) { :is(.cm-lone-2, .cm-lone-2-all.is-all, html:not(.cm-js) .cm-lone-2-all) > "
                      "li:last-child { grid-column: span 2; }", self.css)


def _name(tag) -> str:
    """A control's name as a screen reader reads it: its aria-label, else its text (sr-only words too)."""
    return re.sub(r"\s+", " ", tag.get("aria-label") or tag.get_text("", strip=False)).strip()


@needs_build(SITE_DIR.joinpath("events", "index.html").exists(), "no build (npx @11ty/eleventy) to check")
class Pass2Built(unittest.TestCase):
    """Round 50's second pass on the whole build — what holds whatever the day's events and photos are."""

    @classmethod
    def setUpClass(cls):
        from bs4 import BeautifulSoup
        cls.bs = BeautifulSoup
        cls.cache = {}

    def soup(self, rel: str):
        if rel not in self.cache:
            f = SITE_DIR / rel
            if not f.exists():
                self.cache[rel] = None
            else:
                s = self.bs(f.read_text(encoding="utf-8"), "lxml")
                for t in s.find_all("template"):        # (never look inside a <template>: CI's lxml 6.2 drops it)
                    t.decompose()
                self.cache[rel] = s
        return self.cache[rel]

    def event_pages(self):
        out = []
        for f in sorted([*SITE_DIR.glob("events/*/index.html"), *SITE_DIR.glob("es/events/*/index.html"),
                         *SITE_DIR.glob("events/series/*/index.html"), *SITE_DIR.glob("es/events/series/*/index.html")]):
            page = f.read_text(encoding="utf-8")
            if 'http-equiv="refresh"' in page or "<main" not in page:
                continue
            out.append(f.relative_to(SITE_DIR).as_posix())
        return out

    def test_the_flyer_viewer_never_holds_the_keyboard(self):
        """a11y-1: Google Drive's preview keeps Tab inside its frame: the frame is out of the Tab order."""
        n = 0
        for rel in ["events/index.html", "es/events/index.html", "meetings/index.html", *self.event_pages()[:40]]:
            s = self.soup(rel)
            if s is None:
                continue
            for f in s.select("#cm-preview iframe"):
                n += 1
                self.assertEqual(f.get("tabindex"), "-1", rel)
        self.assertGreater(n, 0)

    def test_calendar_links_say_they_open_a_new_tab(self):
        """a11y-9: "Google Calendar" / "Outlook.com" in every Add to calendar menu."""
        words = {"en": "opens a new tab", "es": "abre una pestaña nueva"}
        n = 0
        for rel in ["events/index.html", "es/events/index.html", "meetings/index.html", "es/meetings/index.html",
                    *self.event_pages()]:
            s = self.soup(rel)
            if s is None:
                continue
            lang = "es" if rel.startswith("es/") else "en"
            for a in s.select('main .cm-menu-panel a[target="_blank"]'):
                if a.get_text(" ", strip=True).startswith(("Google Calendar", "Outlook.com")):
                    n += 1
                    self.assertIn(words[lang], a.get_text(" ", strip=True), rel)
        self.assertGreater(n, 10)

    def test_every_share_button_on_the_events_page_has_a_name_of_its_own(self):
        """a11y-14: 18 bare "Share" and four of one Area Chairs title."""
        for rel in ("events/index.html", "es/events/index.html"):
            s = self.soup(rel)
            # (a card has two: an icon on a phone, the button from 640px — one shows at a time, with one name)
            names = [n for li in s.select("main li[data-kind]")
                     for n in sorted({_name(b) for b in li.select("button[data-share]")})]
            self.assertTrue(names, rel)
            dup = {n for n in names if names.count(n) > 1}
            self.assertEqual(dup, set(), rel)
            for n in names:
                self.assertRegex(n, r"^(Share|Compartir)\s?: \S", rel)

    def test_the_online_chip_counts_every_card_one_can_join_online(self):
        """finders-11 (the owner): "Online" = every card whose mode is online, beside its own kind — but a cancelled
        event's struck-through card, which no chip counts (event-list.js facets, committee.js kindCount: nobody can
        join it; round 55)."""
        for rel, word in (("events/index.html", "Online"), ("es/events/index.html", "En línea")):
            s = self.soup(rel)
            cards = s.select("main li[data-kind]")
            online = [li for li in cards if "online" in li["data-mode"].split() and not li.has_attr("data-ev-cancelled")]
            for li in cards:
                self.assertEqual("online" in li["data-kind"].split(), "online" in li["data-mode"].split(), li.get("id"))
            chip = s.select_one('main [data-ev-kind="online"]')
            if not online:
                self.assertIsNone(chip)
                continue
            self.assertIsNotNone(chip, rel)
            self.assertEqual(chip.get_text(" ", strip=True), f"{word} {len(online)}", rel)

    def test_photos_say_each_cover_in_words(self):
        """a11y-8: no folder-style name ("Canada La-Vigne-AA 1993-04-05", "International-Equivalent") as words for people."""
        for rel in ("photos/index.html", "es/photos/index.html"):
            s = self.soup(rel)
            if s is None:
                self.skipTest("no /photos/")
            for h in s.select("main h3"):
                self.assertNotRegex(h.get_text(" ", strip=True), r"^[A-Za-z]+(?:-[A-Za-z]+)+$", rel)
            for sec in s.select("main section.cm-album"):
                for img in sec.select("img[alt]"):
                    alt = img["alt"]
                    if re.search(r"\b\d{4}-\d{2}-\d{2}\b", alt) and re.search(r"[A-Za-z]-[A-Za-z]", alt):
                        self.fail(f"{rel}: {alt}")

    def test_no_photo_alone_on_its_last_row(self):
        """uiux-15: every column count (2–6) at which an album's photos would leave one alone is marked (the big photo
        bigger from 3 columns, the last photo the row's width at 2)."""
        s = self.soup("photos/index.html")
        if s is None:
            self.skipTest("no /photos/")
        folds = {2: 11, 3: 12, 4: 13, 5: 12, 6: 15}
        n = 0
        for ul in s.select("ul.cm-photo-grid.has-feature"):
            count = len(ul.find_all("li", recursive=False))
            cls = ul.get("class", [])
            for c, fold in folds.items():
                want = f"cm-lone-{c}" + ("" if count <= fold else "-all")
                self.assertEqual(want in cls, (count + 3) % c == 1, f"{count} photos at {c} columns: {cls}")
                n += 1
        self.assertGreater(n, 0)

    def test_the_committee_dates_page_prints_how_to_join(self):
        """print-1: the room's address and code on paper (the hero's button is left off the sheet)."""
        for rel in ("events/series/committee-meeting/index.html", "es/events/series/committee-meeting/index.html"):
            s = self.soup(rel)
            if s is None:
                self.skipTest("no committee meeting to come in this build")
            p = s.select_one("main p.evp-paper-join")
            self.assertIsNotNone(p, rel)
            self.assertIn("hidden", p["class"])
            self.assertIn("print:block", p["class"])
            self.assertTrue(p.has_attr("data-nosnippet"))
            self.assertRegex(p.get_text(" ", strip=True), r"meet\.google\.com/[a-z]{3}-[a-z]{4}-[a-z]{3}|zoom\.us/", rel)
            # (review) the label is translated with the page; only the address and the code are kept as they are
            self.assertFalse(p.has_attr("translate"), rel)
            self.assertTrue(p.select('span[translate="no"]'), rel)
            for sp in p.select('span[translate="no"]'):
                self.assertNotRegex(sp.get_text(), r"Join|Entrar|Google Meet:", rel)
                # (round 54's second review) the room's address and the code are each in an element Google honours
                # data-nosnippet on — a span, a div or a section: the <p> alone left both open to a snippet
                self.assertTrue(sp.has_attr("data-nosnippet"), f"{rel}: {sp}")
            self.assertRegex(" ".join(sp.get_text() for sp in p.select("span[data-nosnippet]")), r"meet\.google\.com/|zoom\.us/", rel)

    def test_event_pages_print_their_links_addresses(self):
        """print-5: a link of an event's text carries its address for paper (data-paper); the flyer's and the outside
        pages' addresses print in place of their buttons — (round 54) of the flyer shown large too (its section is left
        off paper), in the card or, on a page without one, in a line of its own; each outside page under the name its
        button has."""
        links = buttons = alone = 0
        words = json.loads((ROOT / "src/_i18n/evpage.json").read_text(encoding="utf-8"))
        for rel in self.event_pages():
            # (the committee meeting's dates page, a template of its own: on paper its line is how to join — p.evp-paper-join,
            # the test above —, which is what its flyer says)
            if rel.endswith("events/series/committee-meeting/index.html"):
                continue
            s = self.soup(rel)
            card = s.select_one("main article.evp-card")
            for a in (card.select(".cm-md a[href^='http']") if card is not None else []):
                if a.get_text(" ", strip=True).replace("https://", "").rstrip("/") in a["href"]:
                    continue
                links += 1
                self.assertTrue(a.has_attr("data-paper"), f"{rel}: {a['href']}")
            # (its flyer: large while it is to come, small with "View flyer" once it is over — round 54's review —, or a
            # "View flyer" button alone for one without a picture)
            flyer = s.select_one("main a.evp-flyer-big, main a.evp-flyer-small, main article.evp-card .evp-btns a[data-cm-preview]")
            outside = card.select(".evp-btns a[target='_blank']:not([data-cm-preview])") if card is not None else []
            if flyer is None and not outside:
                self.assertIsNone(s.select_one("main p.evp-paper-links"), f"{rel}: nothing to print an address of")
                continue
            buttons += 1
            alone += card is None
            papers = s.select("main p.evp-paper-links")
            self.assertEqual(len(papers), 1, rel)
            paper = papers[0]
            self.assertIn("print:block", paper["class"])
            self.assertIn("hidden", paper["class"])
            lines = [x.get_text(" ", strip=True) for x in paper.select("span.block")]
            self.assertEqual(len(lines), (flyer is not None) + len(outside), f"{rel}: {lines}")
            if flyer is not None:
                self.assertRegex(lines[0], r"^(?:Flyer|Volante): \S+$", rel)
                self.assertIn(re.sub(r"^https?://(?:www\.)?", "", flyer["href"]).split("?")[0].removesuffix("/view"), lines[0], rel)
            for a, line in zip(outside, lines[(flyer is not None):]):
                name = a.get_text(" ", strip=True).split(" ↗")[0]
                # (round 54's second review) The two names that are "<words>: <the page's host>" — "Event website:
                # aaelpaso.org", "Website: citywidedallasaa.org" — are followed by the rest of the address, never by
                # the host again: "Event website: aaelpaso.org/home" (it printed "Event website: aaelpaso.org:
                # aaelpaso.org/home"). Any other name keeps ": <address>" ("Event page on neta65.org: neta65.org/event/…").
                # Either way the line begins with the button's words.
                host = re.match(r"https?://(?:www\.)?([^/]+)", a.get("href", "")).group(1)
                lang = "es" if rel.startswith("es/") else "en"
                if name in {words[k][lang].replace("{host}", host) for k in ("evpage.link.event_site", "evpage.link.website")}:
                    self.assertTrue(line == name or line.startswith(name + "/"), f"{rel}: {line!r} for {name!r}")
                    self.assertEqual(line.count(host), 1, f"{rel}: its host twice — {line!r}")
                else:
                    self.assertTrue(line == name or line.startswith(name + ": "), f"{rel}: {line!r} for {name!r}")
            # (the print-only line is never inside what the print sheet leaves out)
            self.assertIsNone(paper.find_parent(class_="evp-btns"), rel)
            self.assertIsNone(paper.find_parent("section", attrs={"aria-labelledby": "evp-flyer-h"}), rel)
        self.assertGreater(buttons, 0)

    def test_a_written_up_listings_outside_page_is_its_calendars(self):
        """Review: an event that names its own organizer and whose outside page is a magazine's calendar listing (the XLII
        Reunión, `type: calendar`) never called that listing "Organizer's page". (round 54) No event page says
        "Organizer's page" at all: every outside page is named for what it is — "La Viña's calendar listing ↗" (a
        listing on aalavina.org; Grapevine's on aagrapevine.org), "Event page on <host> ↗", "Website: <host> ↗",
        "Event website: <host> ↗", "Event information on Google Drive ↗" — on its button and, the same words, on
        paper. (The /events/ list's card keeps "Organizer's page ↗": evlist.organizer.)"""
        i18n = {**json.loads((ROOT / "src/_i18n/evpage.json").read_text(encoding="utf-8")),
                **json.loads((ROOT / "src/_i18n/evlist.json").read_text(encoding="utf-8")),
                **json.loads((ROOT / "src/_i18n/committee.json").read_text(encoding="utf-8"))}
        seen = named = 0
        for rel in self.event_pages():
            lang = "es" if rel.startswith("es/") else "en"
            s = self.soup(rel)
            main = s.select_one("main")
            self.assertNotIn(i18n["evlist.organizer"][lang], main.get_text(" ", strip=True), rel)
            facts = s.select_one("main dl.evp-facts")
            org = [dt.find_next_sibling("dd") for dt in (facts.select("dt") if facts is not None else [])
                   if dt.get_text(strip=True) == i18n["evpage.facts.organizer"][lang]]
            org = org[0].get_text(" ", strip=True) if org and org[0] is not None else ""
            btns = s.select("main article.evp-card .evp-btns a[target='_blank']:not([data-cm-preview])")
            self.assertLessEqual(len(s.select("main a.ev-org-btn")), 1, f"{rel}: one main outside page")
            for btn in btns:
                named += 1
                host = re.match(r"https?://(?:www\.)?([^/]+)", btn.get("href", "")).group(1)
                listing = {"aalavina.org": "evpage.link.listing_lv", "aagrapevine.org": "evpage.link.listing_gv"}.get(host, "")
                forms = {i18n[k][lang].replace("{host}", host) for k in ("evpage.link.on_host", "evpage.link.website", "evpage.link.event_site")}
                forms |= {i18n[listing][lang]} if listing else set()
                forms |= {i18n["evpage.link.gfile"][lang]} if host in ("drive.google.com", "docs.google.com") else set()
                name = btn.get_text(" ", strip=True).split(" ↗")[0]
                with self.subTest(page=rel, link=btn.get("href", "")):
                    self.assertIn(name, forms)
                    paper = s.select_one("main p.evp-paper-links")
                    self.assertIn(name, paper.get_text(" ", strip=True))
                    # the written-up listing: its organizer is named in Details, its outside page is the magazine's
                    # calendar — said as that, in the magazine's name
                    mag = {"aalavina.org": "La Viña", "aagrapevine.org": "Grapevine"}.get(host, "")
                    if org and mag and mag not in org and "/events/" in btn.get("href", ""):
                        seen += 1
                        self.assertEqual(name, i18n[listing][lang])
                        self.assertIn(mag, name)
        self.assertGreater(named, 0)
        if not seen:
            self.skipTest("no written-up calendar listing in this build's data (the XLII Reunión comes with the next sync)")

    def test_what_who_listens_hears_on_the_event_pages(self):
        """(round 54's second review) Links that looked alike to who hears a link's words alone, on every event page
        of the build:
          · a presentation's row of "Useful links" says what it is — "<its title> — presentation" (hidden words): its
            title is the meeting's own name on the Grapevine Meeting's pages, where the breadcrumb and "Part of" link
            the series' page under that name; no other row has the tail, and its button keeps the bare title;
          · the "See this issue" links of a page's magazine tiles each say which issue (two tiles, two links of one
            name to two magazines);
          · the committee meeting's dates page: every "View flyer" says its date (a card's) or its year (a year's
            rows share one flyer) — twelve links named "View flyer" opened twelve different flyers."""
        tail = {"en": " — presentation", "es": " — presentación"}
        decks = issues = flyers = 0
        for rel in self.event_pages():
            lang = "es" if rel.startswith("es/") else "en"
            s = self.soup(rel)
            for row in s.select("main li.evp-row"):
                link, act = row.select_one("h3.evp-res-h a.evp-res-link"), row.select_one("a.evp-row-act")
                is_deck = act is not None and "?present=" in act.get("href", "")
                if link is None:
                    continue
                self.assertEqual(_name(link).endswith(tail[lang]), is_deck, f"{rel}: {_name(link)!r}")
                if is_deck:
                    decks += 1
                    self.assertEqual(link.attrs.keys(), {"class", "href"}, f"{rel}: hidden words, no attribute on the link")
                    self.assertTrue(_name(act).endswith("— " + _name(link)[:-len(tail[lang])]), f"{rel}: {_name(act)!r}")
            read = [a for a in s.select("main article.evp-issue a.tap-link")]
            names = [re.sub(r"\s*\((?:opens a new tab|abre una pestaña nueva)\)$", "", _name(a)) for a in read]
            issues += len(names)
            self.assertEqual(len(names), len(set(names)), f"{rel}: {names}")
            for a, name in zip(read, names):
                self.assertRegex(name, r"^(?:See this issue|Ver esta edición): (?:Grapevine|La Viña), \S", rel)
                # (the hidden words come after the visible ones, before "(opens a new tab)")
                self.assertRegex(a.get_text("|", strip=True), r"^(?:See this issue|Ver esta edición)\|: ", rel)
            if rel.endswith("events/series/committee-meeting/index.html"):
                names = [_name(a) for a in s.select("main #evp-all-dates a[data-cm-preview]")]
                flyers += len(names)
                self.assertEqual(len(names), len(set(names)), f"{rel}: {names}")
                for name in names:
                    self.assertRegex(name, r"^(?:View flyer|Ver volante): (?:\d{4}|\w+, .*\d{4})$", rel)
        self.assertGreater(decks, 0, "no presentation's row on any event page of this build")
        if not issues:
            self.skipTest("no magazine issue on any event page of this build")

    def test_the_small_things_of_round_54s_second_review(self):
        """On every event page of the build:
          · over ONE flyer tile of "Similar events" the tiles' heading is for one ("Flyer of another similar event"),
            over several the plural;
          · a past event's SMALL flyer draws Google's 320px picture, whatever width its record's own has (four past
            pages drew a 600px one in the 120px tile: readable by a pinch);
          · the Details column stays in view (the site's sticky-aside) exactly where the main column has more than the
            "About" card to stay beside — the flyer's section, a series' date's chips, useful links, a series' page;
          · a series' page whose intro ends with its next date's time keeps the time, its zone and the full stop in
            one box (a phone broke "7:00 – 8:00" | "PM CST.");
          · the committee meeting's rows hold their two buttons in a <div> (the calendar menu is a <details>, which a
            <span> may not hold)."""
        i18n = json.loads((ROOT / "src/_i18n/evpage.json").read_text(encoding="utf-8"))
        seen = {"one": 0, "many": 0, "small": 0, "alone": 0, "beside": 0, "intro": 0}
        for rel in self.event_pages():
            lang = "es" if rel.startswith("es/") else "en"
            s = self.soup(rel)
            raw = (SITE_DIR / rel).read_text(encoding="utf-8")
            for sec in s.select("main section.evp-similar"):
                tiles, sub = sec.select("ul.evp-flyers > li"), sec.select_one("h3.evp-similar-sub")
                if tiles:
                    seen["one" if len(tiles) == 1 else "many"] += 1
                    self.assertEqual(sub.get_text(" ", strip=True), i18n["evpage.sec.flyer_one" if len(tiles) == 1 else "evpage.sec.flyers"][lang], rel)
            for img in s.select("main a.evp-flyer-small img"):
                seen["small"] += 1
                if "googleusercontent.com" in img.get("src", ""):
                    self.assertRegex(img["src"], r"=w320$", rel)
            top = s.select_one("main .evp-top")
            if top is not None and not rel.endswith("events/series/committee-meeting/index.html"):
                facts, main_ = top.select_one(":scope > .evp-top-facts"), top.select_one(":scope > .evp-top-main")
                beside = main_ is not None and ("events/series/" in rel or main_.select_one(".evp-flyer-sec, .evp-chips, .evp-useful") is not None)
                seen["beside" if beside else "alone"] += 1
                self.assertEqual("sticky-aside" in facts.get("class", []), beside, rel)
                self.assertEqual("is-solo" in top.get("class", []), main_ is None, rel)
            if "events/series/" in rel:
                lede = s.select_one("main p.evp-lede")
                box = lede.select_one(":scope > span.inline-block")
                words = re.sub(r"\s+", " ", lede.get_text("", strip=False)).strip()
                ends_in_time = re.search(r"\d{1,2}:\d{2}\D{0,12}\b(?:[AP]M|[ap]\. ?m\.) C[SD]T\.$", words)
                self.assertEqual(box is not None, bool(ends_in_time), f"{rel}: {words[-60:]!r}")
                if box is not None:
                    seen["intro"] += 1
                    self.assertTrue(words.endswith(box.get_text()), rel)
                    self.assertRegex(box.get_text(), r"^\d{1,2}:\d{2}.*C[SD]T\.$", rel)
                    self.assertIn(f'<span class="inline-block">{html.escape(box.get_text(), quote=False)}</span></p>', raw, f"{rel}: the sentence's last words")
            # (a <details> — the calendar menu — is never held by a <span>: the raw page, not the parser's repair)
            self.assertNotIn('<span class="evp-cm-acts">', raw, rel)
            if rel.endswith("events/series/committee-meeting/index.html"):
                self.assertEqual(len(s.select("main li.evp-cm-row > div.evp-cm-acts > details.cm-menu")), len(s.select("main li.evp-cm-row")), rel)
        self.assertGreater(seen["beside"], 0)
        self.assertGreater(seen["intro"] + seen["alone"] + seen["small"] + seen["one"] + seen["many"], 0)

    def test_the_bingo_card_on_an_online_only_date(self):
        """events-13 (round 50): on an event held online only the card said "print them, or share them on screen". (round
        54) No Bingo cards on an event held online only — its Details' "Where" is "Online on …" alone —: they are for a
        place to bring them to, and their row says so ("print the cards and bring them"). A page has ONE link to them
        at most: a row of "Useful links" among its other rows — or (round 54's review) one quiet line in the page's
        foot, beside the calendar's, when they are ALL the page's kind would list (an Area assembly, an ACM: no
        "Useful links" card for one row)."""
        where = {"en": "Where", "es": "Dónde"}
        seen = {"online": 0, "place": 0, "foot": 0}
        for rel in self.event_pages():
            lang = "es" if rel.startswith("es/") else "en"
            s = self.soup(rel)
            rows = s.select("main .evp-bingo")
            links = s.select("main a[data-evp-bingo]")
            self.assertLessEqual(len(links), 1, rel)
            foot = [a for a in links if a.find_parent(class_="evp-bingo") is None]
            self.assertEqual(len(rows) + len(foot), len(links), rel)
            dd = [dt.find_next_sibling("dd") for dt in s.select("main dl.evp-facts dt") if dt.get_text(strip=True) == where[lang]]
            online_only = bool(dd) and dd[0].select_one("span.evp-fact-line.is-first") is not None
            if online_only:
                seen["online"] += 1
                self.assertEqual(links, [], f"{rel}: held online only — no Bingo cards")
                self.assertNotIn("/games/bingo/", str(s.select_one("main")), rel)
            for row in rows:
                seen["place"] += 1
                sec = row.find_parent("section", attrs={"aria-labelledby": "evp-prep-h"})
                self.assertIsNotNone(sec, rel)
                self.assertGreater(len(sec.select("li.evp-row")), 1, f"{rel}: a row among other rows — alone it is the foot's line")
                self.assertRegex(row.select_one("p.text-muted").get_text(" ", strip=True), r"bring them|llévalas", rel)
                self.assertNotRegex(row.get_text(" ", strip=True), r"share them on screen|en pantalla", rel)
            for a in foot:
                seen["foot"] += 1
                self.assertIsNotNone(a.find_parent("div", id="subscribe", class_="evp-foot"), f"{rel}: in the foot, beside the calendar's line")
                self.assertIsNone(s.select_one('main section[aria-labelledby="evp-prep-h"]'), f"{rel}: no \"Useful links\" card for it")
                self.assertRegex(a.get("href", ""), r"^/(?:[\w-]+/)?(?:es/)?games/bingo/#lang=", rel)
                self.assertIsNone(s.select_one("main p.evp-banner.is-past"), f"{rel}: only while the event is to come")
        self.assertGreater(seen["place"] + seen["foot"], 0)

    def test_the_meetings_finder_reads_states_regions_and_how(self):
        """finders-2/-3/-5: whole state names, attendance words in both languages, and the partial note's words."""
        for rel, partial in (("meetings/index.html", "any of them"), ("es/meetings/index.html", "alguna")):
            s = self.soup(rel)
            root = s.select_one('[x-data="cmGvMeetings()"]')
            if root is None:
                self.skipTest("no Grapevine meetings list in this build")
            self.assertIn(partial, root.get("data-partial", ""))
            for li in root.select("li[data-gvg]"):
                q = li["data-q"]
                self.assertRegex(q, r"in person|online", li.get("id"))
                self.assertRegex(q, r"en persona|en linea", li.get("id"))
                place = li.select_one(".cm-gvg-where")
                where = place.get_text(" ", strip=True) if place else ""
                for ab, name in (("OK", "oklahoma"), ("AR", "arkansas"), ("LA", "louisiana")):
                    if re.search(rf",\s*{ab}\b", where, re.I):
                        self.assertIn(name, q, li.get("id"))



if __name__ == "__main__":
    unittest.main()
