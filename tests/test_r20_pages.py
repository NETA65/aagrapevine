"""Round 20 — the pages of our meetings on Google Meet: /meetings/, the home page, /events/ and /share/ (English and
Spanish), with the committee meeting's guest speakers and our new Grapevine Meeting:

  * how the evening runs (eleventy/filters/committee.js meetingEvening — cmEvening): the opening, about 2 minutes
    later the guest speaker's talk, about 20 minutes later the questions, from `speaker_until` the events, offers,
    magazine topics and sharing (never "committee business": it is not a business meeting), the close at the end,
    then the parking lot — the times from the settings; without a speaker a topic to share on (its second step,
    "Guest speaker": most months a speaker, done by speaker_until; without one the chair's topic), then the same
    second half;
  * the speakers to come (meetingSpeakerDates — cmSpeakers): each with that meeting's calendar text, word for word
    the one /events/ and /events.ics give it, and the text of a meeting without one; a meeting that is over drops off;
  * one of our monthly series from the settings (seriesNext — cmSeriesNext): the Grapevine Meeting's own section
    works while data/site/events.json does not list it yet, with the dates, calendar text and calendar UID the sync's
    record gets (build_data.recurring_events) — events.json's own record when it has the date (its flyer); the
    platform its link names (platformOf, the sync's events_external.platform_of); its first date, while that is still
    ahead, after its rule in the /meetings/ share text and on the /share/ poster (seriesFrom — cmSeriesFrom: "from
    January 6, 2027"; verified finding N1-3);
  * the countdowns in the browser (src/assets/js/committee.js cmMeeting, home.js homeMeeting): once a meeting is
    over they roll on to the next date WITH that date's guest speaker — or none — and calendar text; a series' card
    gives the feed's UID; "Starting soon" only the last 5 minutes (the room opens a few minutes before we start);
  * the built pages, at a fixed clock, on settings of the test's own (two speakers, a Grapevine Meeting in the
    committee meeting's room): Nov 26, 2026 (the next committee meeting, Dec 16, has no speaker; the Grapevine
    Meeting's first date is Dec 2) and Dec 17, 2026 (the next, Jan 20, has one); and on Nov 26 with no speakers listed
    at all (step 2 is the chair's topic again, never "Most months a guest speaker");
  * the Grapevine Meeting is ours (event-tone.js): its card says NETA 65, never Grapevine's name for its badge;
  * since round 30 /events/ pins it under the committee meeting ("Our monthly meetings", #ev-pinned): a card of its
    own (#ev-next-gvm) with the /meetings/ countdown's settings, "First meeting:" before its first date, then
    "Next meeting:", Join on Google Meet, Meeting details and Add to calendar;
  * since round 55 the poster of /share/ says both our meetings in its three variants (English, Spanish, bilingual),
    each under its own name with its rule and time, the room once — and only the committee meeting when there is no
    Grapevine Meeting or it meets in another room; "Download PNG" names its words and the file it loads (what it
    draws: tests/browser/test_r55_poster.py).

    python -m unittest tests.test_r20_pages -v      (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import html
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))     # nodejs.py

import yaml  # noqa: E402

from nodejs import run_js  # noqa: E402
from test_central_time import DOM, plain  # noqa: E402  (the browser stand-in: page(), el())
from test_r20_meeting import NOW, ROOM, SPEAKERS, YAML, Untranslated, ctx_with  # noqa: E402  (the settings of round 20's tests)
from scripts.sync import build_data as B  # noqa: E402
from scripts.sync import events_external as X  # noqa: E402

NOV26 = "2026-11-26T18:00:00Z"       # the merge day: the next committee meeting (Dec 16) has no guest speaker
DEC17 = "2026-12-17T18:00:00Z"       # the next one (Jan 20) has: Ann B.
# the same settings with no guest speakers listed at all (a year without them, such as 2028 may be)
NO_SPEAKERS = YAML.replace(SPEAKERS, "\n  speakers: []\n")

WORDS = json.loads((ROOT / "src" / "_i18n" / "community.json").read_text(encoding="utf-8"))

# the settings as the pages read them (src/_data/site.js: the committee meeting's platform and link filled in)
SITE_JS = r"""
const yaml = await import("js-yaml");
const C = await imp("eleventy/filters/committee.js");
const cfg = yaml.load(input.yaml);
const site = { ...cfg.site, meeting: { ...cfg.meeting, online_url: cfg.meeting.online_url || "" }, recurring_events: cfg.recurring_events };
"""


# =========================================================================== how the evening runs
class Evening(unittest.TestCase):
    def test_the_times_come_from_the_settings(self):
        got = run_js(self, SITE_JS + r"""
            const ev = (m, lang) => C.meetingEvening(m, lang);
            out({ en: ev(site.meeting, "en"), es: ev(site.meeting, "es"),
                  late: ev({ ...site.meeting, start: "18:30", end: "20:00", speaker_until: "19:15" }, "en"),
                  short: ev({ ...site.meeting, speaker_until: "19:20" }, "en"),
                  none: ev({ ...site.meeting, speaker_until: "" }, "en"), filter: filters.cmEvening(site.meeting, "en") });
        """, data={"yaml": YAML})
        rows = lambda e: [(r["key"], plain(r["at"]), r["about"]) for r in e["speaker"]]     # noqa: E731
        self.assertEqual(rows(got["en"]), [("opening", "7:00 PM", False), ("talk", "7:02 PM", True),
                                           ("questions", "7:22 PM", True), ("sharing", "7:30 PM", False),
                                           ("close", "8:00 PM", False)])
        self.assertEqual((plain(got["en"]["until"]), plain(got["en"]["end"]), got["en"]["talkMin"]), ("7:30 PM", "8:00 PM", 20))
        self.assertEqual([plain(r["at"]) for r in got["es"]["speaker"]], ["7:00 p. m.", "7:02 p. m.", "7:22 p. m.", "7:30 p. m.", "8:00 p. m."])
        # another start and speaker_until: the times follow
        self.assertEqual(rows(got["late"]), [("opening", "6:30 PM", False), ("talk", "6:32 PM", True),
                                             ("questions", "6:52 PM", True), ("sharing", "7:15 PM", False),
                                             ("close", "8:00 PM", False)])
        # questions that would start at or after speaker_until are left out
        self.assertEqual([r[0] for r in rows(got["short"])], ["opening", "talk", "sharing", "close"])
        # no speaker_until: no speaker's evening; the hour of a night without a speaker stays
        self.assertEqual(got["none"]["speaker"], [])
        self.assertEqual([(r["key"], plain(r["at"])) for r in got["en"]["plain"]], [("topic_hour", "7:00 – 8:00 PM")])
        self.assertEqual(got["filter"], got["en"])


# =========================================================================== the speakers to come
class SpeakerDates(unittest.TestCase):
    def test_each_with_its_meetings_calendar_text(self):
        got = run_js(self, SITE_JS + r"""
            const at = new Date(input.now);
            const evs = C.normalizeEvents([], site, "es", { now: at, monthsBack: 0, monthsAhead: 4 }).filter((e) => e.committee);
            out({ es: C.meetingSpeakerDates(site, "es", at), en: C.meetingSpeakerDates(site, "en", at),
                  later: C.meetingSpeakerDates(site, "en", new Date("2027-01-21T02:30:00Z")).list.map((s) => s.ymd),
                  feed: Object.fromEntries(evs.map((e) => [e.startYmd, e.calDescription])),
                  filter: filters.cmSpeakers(site, "en") });
        """, data={"yaml": YAML, "now": NOV26}, now=NOV26)
        es = got["es"]["list"]
        self.assertEqual([s["ymd"] for s in es], ["2027-01-20", "2027-02-17"])
        self.assertEqual({k: es[0][k] for k in ("name", "position", "topic", "start", "end")},
                         {"name": "Ann B.", "position": "Ex delegada del Área 99", "topic": "Cómo trabaja la Conferencia",
                          "start": "2027-01-21T01:00:00.000Z", "end": "2027-01-21T02:00:00.000Z"})
        self.assertNotIn("confirmed", es[0])
        # that date's calendar text is the feed's own; a meeting without a speaker has the plain one
        self.assertEqual(es[0]["description"], got["feed"]["2027-01-20"])
        self.assertEqual(got["es"]["plain"], got["feed"]["2026-12-16"])
        self.assertNotIn("Ann", got["es"]["plain"])
        self.assertEqual(got["en"]["list"][1]["topic"], "Grapevine as a tool")
        # Jan 20's meeting is over: it drops off
        self.assertEqual(got["later"], ["2027-02-17"])
        self.assertEqual(got["filter"]["list"][0]["ymd"], "2027-01-20")


# =========================================================================== a series of ours, from the settings
SERIES_JS = SITE_JS + r"""
const at = new Date(input.now);
const synced = input.items;
const fromSync = (lang) => C.normalizeEvents(synced, site, lang, { now: at, monthsBack: 0, monthsAhead: 0 }).filter((e) => e.recurring);
const pick = (e) => ({ id: e.id, uid: e.uid, title: e.title, summary: e.summary, start: e.startIso, end: e.endIso, desc: e.calDescription,
                       loc: e.calLocation, gcal: e.gcal, outlook: e.outlook, ics: e.icsData, details: e.detailsUrl, platform: e.platform,
                       code: e.meetingId, codeKey: e.meetingIdKey, contact: e.contact, flyer: e.flyer });
const S = (lang, items) => C.seriesNext(site, "grapevine-meeting", lang, items, { now: at });
const en = S("en", []), es = S("es", []), withData = S("en", input.withFlyer);
out({
  en: { ...en, next: pick(en.next), dates: en.dates.map(pick) }, es: { ...es, next: pick(es.next), dates: es.dates.map(pick) },
  syncEn: fromSync("en").map(pick), syncEs: fromSync("es").map(pick),
  flyer: withData.next.flyer, none: S("en", []) && C.seriesNext(site, "no-such-series", "en", [], { now: at }),
  later: S("en", []) && C.seriesNext(site, "grapevine-meeting", "en", [], { now: new Date("2026-12-03T03:00:00Z") }).next.startIso,
  filter: filters.cmSeriesNext(site, "grapevine-meeting", "en", []).key,
  platforms: input.urls.map((u) => C.platformOf(u)),
});
"""


class SeriesFromTheSettings(Untranslated):
    def run_series(self):
        items = B.recurring_events(ctx_with())
        flyer = json.loads(json.dumps(items))
        flyer[0]["extra"]["flyer_url"] = "https://drive.google.com/file/d/1AbCdEfGhIjKlMnOpQrStUvWxYz012345/view"
        urls = ["https://meet.google.com/abc-defg-hij", "https://us06web.zoom.us/j/81595931777", "https://teams.live.com/meet/1",
                "https://example.org/room", "", "not a link"]
        got = run_js(self, SERIES_JS, data={"yaml": YAML, "now": NOV26, "items": items, "withFlyer": flyer, "urls": urls}, now=NOV26)
        return got, urls

    def test_the_dates_and_calendar_text_are_the_syncs(self):
        got, _ = self.run_series()
        for lang in ("en", "es"):
            mine, sync = got[lang], got["sync" + lang.capitalize()]
            with self.subTest(lang=lang):
                # the next 4 dates, from the first date on (Dec 2, 2026), exactly as the sync's records make them
                self.assertEqual([d["id"][-10:] for d in mine["dates"]], ["2026-12-02", "2027-01-06", "2027-02-03", "2027-03-03"])
                self.assertEqual(mine["dates"], sync[:4])
                self.assertEqual(mine["next"]["uid"], "ev-recurring-grapevine-meeting-2026-12-02")
                self.assertEqual(mine["uidPrefix"], "ev-recurring-grapevine-meeting-")
                self.assertEqual(mine["next"]["ics"]["uid"], "ev-recurring-grapevine-meeting-2026-12-02" + ("-es" if lang == "es" else "")
                                 + "@neta65-gvlv")
        en = got["en"]
        self.assertEqual((en["title"], en["starts"], en["rule"]), ("Grapevine Meeting", "2026-12-02",
                         {"weekday": 3, "n": 1, "start": "19:00", "end": "20:00", "skip": [], "starts": "2026-12-02"}))
        self.assertEqual((en["recurrenceDay"], plain(en["time"]), plain(en["end"])), ("Every first Wednesday of the month", "7:00 – 8:00 PM", "8:00 PM"))
        self.assertEqual((en["join"]["platform"], en["join"]["url"], en["join"]["idLabel"], en["join"]["copyId"], en["join"]["dialIn"]),
                         ("Google Meet", ROOM, "Meeting code", "abc-defg-hij", False))
        self.assertEqual((en["contact"], en["next"]["details"]), ("grapevine@example.org", "https://example.org/gv/meetings/#grapevine-meeting"))
        self.assertEqual(got["es"]["title"], "Reunión de Grapevine (en inglés)")
        # the Spanish title names its language: the pages add no "En inglés" of their own
        self.assertEqual((en["saysLang"], got["es"]["saysLang"]), (False, True))
        self.assertIn("Meeting code: abc-defg-hij", en["next"]["desc"])
        self.assertIn("Every first Wednesday of the month · 7:00 – 8:00 PM Central time", plain(en["next"]["desc"]))

    def test_its_first_date_while_it_is_ahead(self):
        """seriesFrom (cmSeriesFrom): a series' first date as the words after its rule while that day is after today in
        Central time — "from January 6, 2027" / "desde el 6 de enero de 2027" —, "" on the day itself, after it, and
        for a series without one (verified finding N1-3: the /meetings/ share text and the /share/ poster)."""
        r = run_js(self, """
            const C = await imp("eleventy/filters/committee.js");
            const at = (s) => new Date(s);
            out([
              ["en", "es"].map((l) => C.seriesFrom("2027-01-06", l, at("2026-11-28T18:00:00Z"))),
              ["en", "es"].map((l) => C.seriesFrom("2027-01-06", l, at("2027-01-06T05:30:00Z"))),   // 11:30 PM, Jan 5
              ["en", "es"].map((l) => C.seriesFrom("2027-01-06", l, at("2027-01-06T06:30:00Z"))),   // 12:30 AM, Jan 6
              [C.seriesFrom("2027-01-06", "en", at("2027-03-01T18:00:00Z")), C.seriesFrom("", "en"), C.seriesFrom(undefined, "es"),
               C.seriesFrom("2027-02-30", "en", at("2026-11-28T18:00:00Z"))],
            ]);
        """)
        self.assertEqual(r[0], ["from January 6, 2027", "desde el 6 de enero de 2027"])
        self.assertEqual(r[1], r[0], "still ahead late on January 5, Central time")
        self.assertEqual(r[2], ["", ""])
        self.assertEqual(r[3], ["", "", "", ""])

    def test_events_json_record_wins_and_the_rest(self):
        got, urls = self.run_series()
        self.assertEqual(got["flyer"]["view"], "https://drive.google.com/file/d/1AbCdEfGhIjKlMnOpQrStUvWxYz012345/view")
        self.assertIsNone(got["en"]["next"]["flyer"])             # from the settings alone: no flyer to show
        self.assertIsNone(got["none"])
        self.assertEqual(got["later"], "2027-01-07T01:00:00.000Z")  # Dec 2 is over: Jan 6
        self.assertEqual(got["filter"], "grapevine-meeting")
        # the platform a link names: the sync's own table, word for word
        self.assertEqual(got["platforms"], [X.platform_of(u) if u else None for u in urls[:4]] + [None, None])

    def test_the_platform_table_is_the_syncs(self):
        src = (ROOT / "eleventy" / "filters" / "committee.js").read_text(encoding="utf-8")
        table = src[src.index("const PLATFORM_HOSTS = {"):]
        table = table[table.index("{"):table.index("};") + 1]
        self.assertEqual(json.loads(re.sub(r'([{,]\s*)"?([\w.-]+)"?\s*:', r'\1"\2":', table)), X.PLATFORM_HOSTS)


# =========================================================================== the countdowns in the browser
class Countdowns(unittest.TestCase):
    SPEAKERS = [
        {"ymd": "2027-01-20", "name": "Ann B.", "position": "Past delegate, Area 99", "topic": "How the Conference works",
         "description": "JAN TEXT"},
        {"ymd": "2027-02-17", "name": "Carlos D.", "position": "Delegate, Area 98", "topic": "Grapevine as a tool",
         "description": "FEB TEXT"},
    ]

    def test_the_committee_countdown_rolls_on_with_each_dates_speaker(self):
        r = run_js(self, DOM + r"""
          const cfg = { rule: { weekday: 3, n: 3, start: "19:00", end: "20:00", skip: [] }, start: "2026-12-17T01:00:00.000Z",
                        end: "2026-12-17T02:00:00.000Z", title: "Meeting", description: "DEC TEXT", plain: "PLAIN TEXT",
                        speakers: input.speakers, i18n: { join: "Join", soon: "Soon", live: "Live", speaker: "Guest speaker: {name}" } };
          const p = page([], { files: ["time", "src/assets/js/app.js", "src/assets/js/committee.js"], alpine: true, at: "2026-12-16T20:00:00Z", lang: "es" });
          p.ready();
          const c = p.comps.cmMeeting(cfg);
          c.compute(); c.tick();
          const snap = () => ({ ymd: c._ymd, speaker: c.speaker, line: c.speakerLine, desc: c._desc, phase: c.phase,
                                gcalDesc: decodeURIComponent((/details=([^&]*)/.exec(c.gcal) || [])[1] || "") });
          const dec = snap();
          p.clock.now = Date.parse("2027-01-21T00:54:00Z");      // 6:54 PM, Jan 20 (the build's Dec 16 is over)
          c.tick();
          const at654 = c.phase;
          p.clock.now = Date.parse("2027-01-21T00:56:00Z"); c.tick();
          const at656 = c.phase;
          const jan = snap();
          p.clock.now = Date.parse("2027-01-21T02:01:00Z"); c.tick();
          const feb = snap();
          c.downloadIcs();
          out({ dec, jan, feb, at654, at656, file: p.downloads.length ? p.downloads[p.downloads.length - 1].text : "" });""",
          data={"speakers": self.SPEAKERS})
        self.assertEqual((r["dec"]["ymd"], r["dec"]["speaker"], r["dec"]["line"], r["dec"]["desc"]), ("2026-12-16", None, "", "PLAIN TEXT"))
        self.assertEqual(r["jan"]["ymd"], "2027-01-20")
        self.assertEqual(r["jan"]["speaker"], {"name": "Ann B.", "position": "Past delegate, Area 99", "topic": "How the Conference works"})
        self.assertEqual((r["jan"]["line"], r["jan"]["desc"], r["jan"]["gcalDesc"]), ("Guest speaker: Ann B.", "JAN TEXT", "JAN TEXT"))
        self.assertEqual((r["feb"]["speaker"]["name"], r["feb"]["desc"]), ("Carlos D.", "FEB TEXT"))
        # "Starting soon" only in the last 5 minutes
        self.assertEqual((r["at654"], r["at656"]), ("upcoming", "soon"))
        # the calendar file: the committee meeting's UID for that date (Spanish page), that date's text
        self.assertIn("UID:ev-committee-2027-02-17-es@neta65-gvlv", r["file"])
        self.assertIn("DESCRIPTION:FEB TEXT", r["file"])

    def test_a_series_countdown_gives_the_feeds_uid_and_says_first_meeting(self):
        r = run_js(self, DOM + r"""
          const cfg = { rule: { weekday: 3, n: 1, start: "19:00", end: "20:00", skip: [], starts: "2026-12-02" }, start: "2026-12-03T01:00:00.000Z",
                        end: "2026-12-03T02:00:00.000Z", title: "Grapevine Meeting", description: "GVM TEXT",
                        uid: "ev-recurring-grapevine-meeting-", file: "grapevine-meeting-", first: "2026-12-02", i18n: { join: "Join" } };
          const p = page([], { files: ["time", "src/assets/js/app.js", "src/assets/js/committee.js"], alpine: true, at: "2026-11-26T18:00:00Z" });
          p.ready();
          const c = p.comps.cmMeeting(cfg);
          c.compute(); c.tick();
          const first = [c._ymd, c.isFirst, c.speaker, c._desc];
          p.clock.now = Date.parse("2026-12-03T02:01:00Z"); c.tick();
          c.downloadIcs();
          out({ first, next: [c._ymd, c.isFirst], file: p.downloads[0].text });""")
        self.assertEqual(r["first"], ["2026-12-02", True, None, "GVM TEXT"])
        self.assertEqual(r["next"], ["2027-01-06", False])
        self.assertIn("UID:ev-recurring-grapevine-meeting-2027-01-06@neta65-gvlv", r["file"])
        self.assertIn("DESCRIPTION:GVM TEXT", r["file"])

    def test_the_home_card_rolls_on_with_each_dates_speaker(self):
        r = run_js(self, DOM + r"""
          const p = page([], { files: ["time", "src/assets/js/app.js", "src/assets/js/home.js"], alpine: true, at: "2026-12-16T20:00:00Z" });
          p.ready();
          const c = p.comps.homeMeeting();
          const ds = { rule: JSON.stringify({ weekday: 3, n: 3, start: "19:00", end: "20:00", skip: [] }), start: "2026-12-17T01:00:00.000Z",
                       end: "2026-12-17T02:00:00.000Z", speakers: JSON.stringify(input.speakers), speakerTpl: "Guest speaker: {name}",
                       calTitle: "Committee meeting", calDesc: "Monthly committee meeting on Google Meet.", calLoc: "https://meet.google.com/abc-defg-hij",
                       calUrl: "https://example.org/gv/meetings/#committee-meeting" };
          c.$el = { dataset: ds }; c.$root = c.$el;
          c.$refs = { date: el("span", {}, [], "built date"), time: el("span", {}, [], "built time") };
          c.init();
          const dec = [c.speaker, c.speakerLine];
          p.clock.now = Date.parse("2026-12-17T02:30:00Z"); c.tick();
          const jan = [c.speaker, c.speakerLine, c.dateLabel];
          c.addToCalendar();
          out({ dec, jan, file: p.downloads[0].text });""", data={"speakers": [{k: s[k] for k in ("ymd", "name", "topic")} for s in self.SPEAKERS]})
        self.assertEqual(r["dec"], [None, ""])
        self.assertEqual(r["jan"][:2], [{"name": "Ann B.", "topic": "How the Conference works"}, "Guest speaker: Ann B."])
        self.assertEqual(plain(r["jan"][2]), "Wednesday, January 20")
        flat = re.sub(r"\r\n ", "", r["file"])
        self.assertIn("DESCRIPTION:Monthly committee meeting on Google Meet. Guest speaker: Ann B. — “How the Conference works”. "
                      "https://meet.google.com/abc-defg-hij", flat)
        self.assertIn("URL:https://example.org/gv/meetings/#committee-meeting\r\n", flat)   # the section: data-cal-url
        self.assertIn("UID:ev-committee-2027-01-20@neta65-gvlv", flat)

    def test_the_home_card_with_a_speaker_without_a_topic(self):
        # one period after the name ("Guest speaker: Pat E."), never two
        r = run_js(self, DOM + r"""
          const p = page([], { files: ["time", "src/assets/js/app.js", "src/assets/js/home.js"], alpine: true, at: "2027-01-10T20:00:00Z" });
          p.ready();
          const c = p.comps.homeMeeting();
          const ds = { rule: JSON.stringify({ weekday: 3, n: 3, start: "19:00", end: "20:00", skip: [] }), start: "2027-01-21T01:00:00.000Z",
                       end: "2027-01-21T02:00:00.000Z", speakers: JSON.stringify([{ ymd: "2027-01-20", name: "Pat E.", topic: "" }]),
                       speakerTpl: "Guest speaker: {name}", calTitle: "Committee meeting", calDesc: "Monthly committee meeting on Google Meet.",
                       calLoc: "https://meet.google.com/abc-defg-hij", calUrl: "https://example.org/gv/meetings/" };
          c.$el = { dataset: ds }; c.$root = c.$el;
          c.$refs = { date: el("span", {}, [], "built date"), time: el("span", {}, [], "built time") };
          c.init();
          c.addToCalendar();
          out({ line: c.speakerLine, file: p.downloads[0].text });""")
        self.assertEqual(r["line"], "Guest speaker: Pat E.")
        self.assertIn("DESCRIPTION:Monthly committee meeting on Google Meet. Guest speaker: Pat E. https://meet.google.com/abc-defg-hij",
                      re.sub(r"\r\n ", "", r["file"]))


# =========================================================================== the built pages
# /meetings/, the home page, /events/ and /share/ as the build renders them (Eleventy with the site's own config, ONLY
# those pages), at a fixed clock, on these tests' settings: the committee meeting (Google Meet, two guest speakers) and
# the Grapevine Meeting in its room — `site`, the `meeting` global (src/_data/meeting.js on the same settings) and
# events.json's Grapevine Meeting dates (the sync's: build_data.recurring_events)
PAGES_JS = r"""
process.env.ONLY = input.only;
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const yaml = await import("js-yaml");
const { Eleventy } = await import("@11ty/eleventy");
const meetingData = (await imp("src/_data/meeting.js")).default;
const cfg = yaml.load(input.yaml);
// the `meeting` global on these settings
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r20-pages-"));
fs.mkdirSync(path.join(tmp, "config"));
fs.writeFileSync(path.join(tmp, "config", "site.yml"), input.yaml);
const here = process.cwd();
process.chdir(tmp);
let meeting;
try { meeting = meetingData(); } finally { process.chdir(here); fs.rmSync(tmp, { recursive: true, force: true }); }
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r20-site-"));
try {
  const elev = new Eleventy("src", dir, {
    quietMode: true, configPath: "eleventy.config.js",
    config(c) {
      // (Eleventy merges computed data into the data it has: every key of config/site.yml's own meeting that these
      // settings leave out is set to nothing — a passcode the committee adds there is not this test's)
      const none = (o) => Object.fromEntries(Object.keys(o || {}).map((k) => [k, null]));
      c.addGlobalData("eleventyComputed", {
        db: (data) => ({ ...data.db, events: { updated: null, items: input.items, cancelled: [] } }),
        site: (data) => ({ ...data.site, meeting: { ...none(data.site.meeting), ...cfg.meeting }, recurring_events: cfg.recurring_events }),
        meeting: (data) => ({ ...meeting, next: meeting.next && { ...none(data.meeting && data.meeting.next), ...meeting.next } }),
      });
    },
  });
  const pages = await elev.toJSON();
  out(Object.fromEntries(pages.filter((p) => p.url && p.url.endsWith("/")).map((p) => [p.url, p.content])));
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""


def part(page: str, start: str, end: str | None = None) -> str:
    i = page.index(start)
    return page[i:page.index(end, i + 1)] if end else page[i:]


def text(fragment: str) -> str:
    """The words of an HTML fragment (no tags, single spaces; quotation marks against their words)."""
    t = re.sub(r"<script.*?</script>|<svg.*?</svg>", " ", fragment, flags=re.S)
    t = plain(re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))).strip()
    return t.replace("“ ", "“").replace(" ”", "”")


def opening_tag(page: str, needle: str) -> str:
    """The whole start tag that holds `needle`."""
    i = page.index(needle)
    return page[page.rindex("<", 0, i):page.index(">", i) + 1]


def x_data(page: str, needle: str) -> dict:
    """The JSON a component gets: x-data="cmMeeting({...})" of the tag that holds `needle`."""
    tag = opening_tag(page, needle)
    m = re.search(r'x-data="cmMeeting\((.*?)\)"', tag, re.S)
    return json.loads(html.unescape(m.group(1)))


class BuiltPages(Untranslated):
    built: dict = {}

    def pages(self, at: str, settings: str = YAML, only: str = "meetings.njk,index.njk,events.njk,share.njk",
              items: list | None = None) -> dict:
        key = (at, settings, only)
        if key not in BuiltPages.built:
            items = B.recurring_events(ctx_with()) if items is None else items
            BuiltPages.built[key] = run_js(self, PAGES_JS, data={"yaml": settings, "items": items, "only": only},
                                           timeout=900, now=at)
        return BuiltPages.built[key]

    # ------------------------------------------------------------------ /meetings/
    def test_meetings_before_the_first_speaker(self):
        p = self.pages(NOV26)
        for url in ("/meetings/", "/es/meetings/"):
            with self.subTest(url=url):
                page = p[url]
                board = part(page, 'class="cm-board"', 'id="grapevine-meeting"')
                cfg = x_data(page, 'class="cm-board"')
                # the countdown: Dec 16, no speaker — its speaker panel is there for the browser, hidden (x-cloak)
                self.assertEqual(cfg["start"], "2026-12-17T01:00:00.000Z")
                self.assertEqual([s["ymd"] for s in cfg["speakers"]], ["2027-01-20", "2027-02-17"])
                self.assertNotIn("Ann", cfg["plain"])
                self.assertIn("x-cloak", opening_tag(board, 'class="cm-count-speaker"'))
                # what happens: the topic-sharing hour shown, the speaker's evening ready for the browser (x-cloak)
                self.assertIn('x-show="speaker" x-cloak', board)
                self.assertNotIn('x-show="!speaker" x-cloak', board)
                # no number to call; the meeting code, copied as written; no passcode
                self.assertNotIn("#phone", board)
                self.assertIn('data-copy="abc-defg-hij"', board)
                self.assertNotRegex(board, r"(?i)passcode|código de acceso")
        en = text(part(p["/meetings/"], 'class="cm-board"', 'id="grapevine-meeting"'))
        # Dec 16: no guest speaker — a topic to share on until 7:30, then the same second half, in six steps; the
        # second, "Guest speaker", says most months have one (done by the settings' speaker_until) and this one doesn't
        self.assertIn("7:00 – 8:00 PM Central time: we share on a topic until 7:30 PM.", en)
        # "no guest speaker" said once — in step 2, as the owner approved it (round 27: the hour line no longer
        # repeats it)
        self.assertEqual(en.count("no guest speaker"), 1)
        self.assertNotIn("no guest speaker at this meeting", en)
        self.assertIn("1 Welcome & opening We open with a moment of silence and the Serenity Prayer. People who are here for the "
                      "first time or new to service are especially welcome. 2 Guest speaker Most months a guest speaker shares on "
                      "a topic and answers our questions, done by 7:30 PM. When there's no guest speaker, as at this meeting, the "
                      "chair introduces a topic and members share their experience on it. 3 Coming up & workshop requests", en)
        self.assertNotIn("A topic to share on", en)
        for s in ("4 Special offers & magazine topics", "5 GVR and RLV sharing", "experience, not reports",
                  "6 Close at 8:00 PM, then the parking lot We close with the Responsibility Statement. Then the parking lot: "
                  "stay on for whatever is on your mind."):
            self.assertIn(s, en)
        # the evening with a guest speaker, for the browser: not a business meeting
        for s in ("How the evening runs", "Each meeting opens with a guest speaker: the talk and questions, done by 7:30 PM. Then "
                  "events, offers, magazine topics and sharing until 8:00 PM.", "7:00 PM Opening A moment of silence and the "
                  "Serenity Prayer, then we welcome our guest speaker and introduce the topic.", "about 7:02 PM Our guest speaker",
                  "About 20 minutes.", "about 7:22 PM Questions for the speaker", "who is done by 7:30 PM.",
                  "7:30 PM Events, offers, topics and sharing Coming events and workshop requests, special offers from the stores, "
                  "the magazines' topics and deadlines, then GVRs and RLVs share what's working.",
                  "8:00 PM Close, then the parking lot We close at 8:00 PM with the Responsibility Statement. Then the parking lot: "
                  "stay on for whatever is on your mind.",
                  "No phone number to call in: this meeting is online only.",
                  "On a computer, open the link in your browser; on a phone or tablet, use the Google Meet app.",
                  "Open the Google Meet link a few minutes before we start"):
            self.assertIn(s, en)
        self.assertNotIn("15 minutes", en)
        self.assertNotRegex(en, r"(?i)committee business|business hour|reports from|the minutes|old business|new business")
        es = text(part(p["/es/meetings/"], 'class="cm-board"', 'id="grapevine-meeting"'))
        self.assertEqual(es.count("no hay orador(a) invitado(a)"), 1)
        self.assertNotIn("en esta reunión no hay orador(a) invitado(a)", es)
        for s in ("7:00–8:00 p. m., hora del Centro: hasta las 7:30 p. m. compartimos sobre un tema.",
                  "2 Orador(a) invitado(a) La mayoría de los meses, un(a) orador(a) invitado(a) habla sobre un tema y responde "
                  "nuestras preguntas, y termina a más tardar a las 7:30 p. m.; cuando no hay orador(a) invitado(a), "
                  "como en esta reunión, quien coordina presenta un tema y los miembros comparten su experiencia sobre él. "
                  "3 Eventos próximos", "5 Lo que comparten los RLV y GVR",
                  "6 Cierre a las 8:00 p. m. y la reunión después de la reunión",
                  "Cómo transcurre la reunión", "hacia las 7:02 p. m. Nuestro(a) orador(a) invitado(a)",
                  "7:30 p. m. Eventos, ofertas, temas y tiempo para compartir", "después, hasta las 8:00 p. m., eventos, ofertas, temas de las "
                  "revistas y lo que comparten los RLV y GVR.", "A las 8:00 p. m. cerramos con la Declaración de Responsabilidad.",
                  "Sin número de teléfono para llamar"):
            self.assertIn(s, es)
        self.assertNotIn("p. m..", es)
        self.assertNotRegex(es, r"(?i)asuntos del comité|informes de distritos")

    def test_meetings_without_any_guest_speakers(self):
        # no guest speakers listed (a year without them): step 2 is the chair's topic again, never "Most months a guest
        # speaker…" (the "Guest speaker" step needs the list and speaker_until), and no list of speakers to come
        self.assertNotIn("Ann B.", NO_SPEAKERS)
        p = self.pages(NOV26, NO_SPEAKERS)
        en = text(part(p["/meetings/"], 'class="cm-board"', 'id="grapevine-meeting"'))
        self.assertIn("2 A topic to share on The chair introduces a topic, and members share their experience on it. "
                      "3 Coming up", en)
        self.assertNotIn("Most months a guest speaker", en)
        self.assertNotIn("2 Guest speaker", en)
        es = text(part(p["/es/meetings/"], 'class="cm-board"', 'id="grapevine-meeting"'))
        self.assertIn("2 Un tema para compartir Quien coordina presenta un tema y los miembros comparten su experiencia "
                      "sobre él. 3 Eventos próximos", es)
        self.assertNotIn("La mayoría de los meses", es)
        for url in ("/meetings/", "/es/meetings/"):
            with self.subTest(url=url):
                self.assertNotIn('id="guest-speakers"', p[url])

    def test_the_guest_speakers_list(self):
        p = self.pages(NOV26)
        for url, name, pos, topic, date in (
                ("/meetings/", "Ann B.", "Past delegate, Area 99", "“How the Conference works”", "Wednesday, January 20, 2027"),
                ("/es/meetings/", "Ann B.", "Ex delegada del Área 99", "“Cómo trabaja la Conferencia”", "Miércoles, 20 de enero de 2027")):
            with self.subTest(url=url):
                box = part(p[url], 'id="guest-speakers"', "</ol>")
                rows = re.findall(r'<li class="cm-speaker[^"]*" data-cm-expire="([^"]+)">(.*?)</li>', box, re.S)
                self.assertEqual([r[0] for r in rows], ["2027-01-21T02:00:00.000Z", "2027-02-18T02:00:00.000Z"])
                first = text(rows[0][1])
                for s in (name, pos, topic, date):
                    self.assertIn(s, first)
                self.assertIn("2027", text(part(box, "<h3", "</h3>")))
        # the upcoming dates name each date's speaker
        dates = text(part(p["/meetings/"], 'class="cm-dates-card', "</ol>"))
        self.assertIn("Wednesday, January 20, 2027 7:00 – 8:00 PM CST Guest speaker: Ann B.", dates)
        self.assertIn("Wednesday, December 16, 2026 7:00 – 8:00 PM CST Next", dates)

    def test_meetings_with_a_speaker_next(self):
        p = self.pages(DEC17)
        page = p["/meetings/"]
        board = part(page, 'class="cm-board"', 'id="grapevine-meeting"')
        panel = opening_tag(board, 'class="cm-count-speaker"')
        self.assertNotIn("x-cloak", panel)
        self.assertIn("Guest speaker: Ann B.", text(part(board, 'class="cm-count-speaker"', "</div>")))
        self.assertIn('x-show="!speaker" x-cloak', board)          # the topic-sharing hour now waits for the browser
        self.assertNotIn('x-show="speaker" x-cloak', board)
        evening = text(part(board, 'class="cm-agenda', 'class="flex flex-1 flex-col" x-show="!speaker"'))
        self.assertIn("about 7:02 PM Our guest speaker Ann B. · Past delegate, Area 99 “How the Conference works” About 20 minutes.", evening)
        self.assertIn("Orador(a) invitado(a): Ann B.", text(part(p["/es/meetings/"], 'class="cm-count-speaker"', "</div>")))

    def test_the_grapevine_meeting_section(self):
        for at, first, date in ((NOV26, True, "Wednesday, December 2, 2026"), (DEC17, False, "Wednesday, January 6, 2027")):
            page = self.pages(at)["/meetings/"]
            sec = part(page, '<section class="container-page section pt-0" aria-labelledby="grapevine-meeting-h"', "</section>")
            with self.subTest(at=at):
                self.assertIn('id="grapevine-meeting"', sec)
                cfg = x_data(sec, 'class="cm-series-board"')
                self.assertEqual((cfg["uid"], cfg["file"], cfg["first"]), ("ev-recurring-grapevine-meeting-", "grapevine-meeting-", "2026-12-02"))
                self.assertEqual(cfg["rule"], {"weekday": 3, "n": 1, "start": "19:00", "end": "20:00", "skip": [], "starts": "2026-12-02"})
                self.assertIn("Meeting code: abc-defg-hij", cfg["description"])
                words = text(sec)
                self.assertIn(date, words)
                for s in ("Grapevine Meeting", "Our monthly online meeting · In English", "The AA Grapevine Statement of Purpose",
                          "in place of the AA Preamble", "We listen to a story and its discussion topic",
                          "A story from AA Grapevine", "the discussion topic that Grapevine gives with it.",
                          "We share on that topic", "3 to 5 minutes each.",
                          "No basket (the meeting has no expenses): instead, how we support AA Grapevine and Carry the "
                          "Message; announcements; and we close at 8:00 PM with the Responsibility Statement.",
                          "Meeting code abc-defg-hij", "Join on Google Meet",
                          "The same Google Meet room as our committee meeting."):
                    self.assertIn(s, words)
                # "First meeting" on its first date, "Next meeting" after — since round 35 the other one's words wait in
                # data-gv-say (cmMeeting's x-text writes them in), never in the HTML
                cloaked = lambda label: "x-cloak" in opening_tag(sec, f'data-gv-say="{label}"')          # noqa: E731
                self.assertEqual((cloaked("First meeting"), cloaked("Next meeting")), (not first, first))
                shown, waits = ("First meeting", "Next meeting") if first else ("Next meeting", "First meeting")
                self.assertRegex(sec, rf'data-gv-say="{shown}" x-text="[^"]*">{shown}</span>')
                self.assertRegex(sec, rf'data-gv-say="{waits}" x-text="[^"]*"></span>')
                for label in ("Starting soon", "Live now"):
                    self.assertRegex(sec, rf'data-gv-say="{label}" x-text="[^"]*"></span>')
                    self.assertNotIn(label, words)
                self.assertIn(f'data-copy="{ROOM}"', sec)
                self.assertNotIn("Grapevine meetings", words)
                self.assertNotIn("home group", words)          # no "your Seventh Tradition goes to your home group"
                # "we listen", never "we read" (the owner, December 27, 2026); the Statement of Purpose is still read aloud
                self.assertNotRegex(words, r"(?i)\bwe read\b|reads a story")
        es = text(part(self.pages(NOV26)["/es/meetings/"], 'aria-labelledby="grapevine-meeting-h"', "</section>"))
        for s in ("Nuestra reunión mensual en línea Reunión de Grapevine (en inglés)", "La Declaración de Propósito de AA Grapevine",
                  "No pasamos canasta (la reunión no tiene gastos): en su lugar, cómo apoyamos a AA Grapevine y Lleva el "
                  "Mensaje; los anuncios; y a las 8:00 p. m. cerramos con la Declaración de Responsabilidad.",
                  "Código de la reunión abc-defg-hij", "Primera reunión",
                  "Escuchamos una historia y su tema de discusión", "Compartimos sobre ese tema"):
            self.assertIn(s, es)
        self.assertNotRegex(es, r"(?i)\bleemos\b|lee en voz alta una historia")
        # the Seventh Tradition is not sent to the home group any more: the close says how we support AA Grapevine
        self.assertNotIn("grupo base", es)
        self.assertNotIn("En inglés", es, "the title says it: the eyebrow does not again")

    # ------------------------------------------------------------------ the home page
    def test_the_home_card(self):
        for at, shown in ((NOV26, False), (DEC17, True)):
            for url, line in (("/", "Guest speaker: Ann B."), ("/es/", "Orador(a) invitado(a): Ann B.")):
                page = self.pages(at)[url]
                card = part(page, '<div class="home-meet home-meet--hero"', 'class="home-meet-count"')
                with self.subTest(at=at, url=url):
                    tag = opening_tag(card, 'x-data="homeMeeting"')
                    m = re.search(r"""data-speakers=(?:'([^']*)'|"([^"]*)")""", tag)
                    speakers = json.loads(html.unescape(m.group(1) or m.group(2)))
                    self.assertEqual([s["ymd"] for s in speakers], ["2027-01-20", "2027-02-17"])
                    self.assertEqual(sorted(speakers[0]), ["name", "topic", "ymd"])
                    self.assertIn('data-cal-loc="https://meet.google.com/abc-defg-hij"', tag)
                    self.assertNotIn("meet.google.com", re.search(r'data-cal-desc="([^"]*)"', tag).group(1))
                    self.assertEqual(line in card, shown)
                    self.assertEqual("x-cloak" in opening_tag(card, 'x-show="speaker"'), not shown)

    def test_the_grapevine_meeting_is_ours_on_the_home_page_and_events(self):
        p = self.pages(NOV26)
        # the home page: its own card in the hero (and below it), under the committee meeting's — round 30; the
        # Upcoming events row leaves it to them (here, with no other event, the row is not there at all)
        for url, title, pre in (("/", "Next Grapevine Meeting", ""), ("/es/", "Próxima Reunión de Grapevine", "/es")):
            home = p[url]
            with self.subTest(url=url):
                for v in ("hero", "page"):
                    card = part(home, f'<div class="home-gvm home-gvm--{v}"', 'class="home-gvm-actions"')
                    self.assertIn(title, text(card))
                    self.assertIn('x-data="homeMeeting"', card)
                self.assertLess(home.index('<div class="home-meet home-meet--hero"'), home.index('<div class="home-gvm home-gvm--hero"'))
                self.assertEqual(set(re.findall(r'home-gvm-more" href="([^"]+)"', home)), {pre + "/meetings/#grapevine-meeting"})
                self.assertNotIn('aria-labelledby="events-title"', home)
        for url in ("/events/", "/es/events/"):
            ev = p[url]
            i = ev.index('id="ev-recurring-grapevine-meeting-2026-12-02"')
            gvm = ev[i:ev.index("</li>", ev.index("</article>", i))]
            with self.subTest(url=url):
                self.assertIn("ev-tone-other", gvm)
                self.assertEqual(text(part(gvm, '<span class="badge ev-badge"', "</span>")), "NETA 65")
                self.assertIn("abc-defg-hij", text(gvm))
                self.assertNotIn("ev-tone-gv", gvm)

    # ------------------------------------------------------------------ /events/
    def test_events_committee_cards_and_the_pinned_card(self):
        for at in (NOV26, DEC17):
            for url, line in (("/events/", "Guest speaker: Ann B. — “How the Conference works”"),
                              ("/es/events/", "Orador(a) invitado(a): Ann B. — “Cómo trabaja la Conferencia”")):
                page = self.pages(at)[url]
                with self.subTest(at=at, url=url):
                    # (since the list's redesign) ONE card for the committee meeting, every date's anchor on it; it shows
                    # the speaker of the date it shows — none on December 16, Ann B. on January 20 (its countdown rolls
                    # on to that date's speaker in the browser: its settings list both)
                    i = page.index('id="ev-committee-2027-01-20"')
                    card = page[i:page.index("</article>", i)]
                    self.assertIn('<article class="cm-pinned', card)
                    self.assertEqual(line in text(card), at == DEC17)
                    if at == NOV26:
                        self.assertIn('id="ev-committee-2026-12-16"', page[:i + len(card)])
                        self.assertNotIn("Ann", text(card).split("—")[0])
                    pinned = part(page, '<article class="cm-pinned', 'class="cm-pinned-actions"')
                    cfg = x_data(page, '<article class="cm-pinned')
                    self.assertEqual(len(cfg["speakers"]), 2)
                    self.assertEqual("x-cloak" in opening_tag(pinned, 'x-show="speaker"'), at == NOV26)
                    self.assertIn('href="https://meet.google.com/abc-defg-hij"', part(page, 'class="cm-pinned-actions"', "</a>"))
                    # never a speaker in what search engines read
                    for ld in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
                        self.assertNotIn("Ann B", ld)
                    self.assertNotIn("confirmed", page)

    def test_events_pins_the_next_grapevine_meeting(self):
        # Round 30: "Our monthly meetings" (#ev-pinned) — the committee meeting's dark card first, then the next
        # Grapevine Meeting (#ev-next-gvm), a card like a weekly open meeting's, in our grey with the badge NETA 65;
        # its countdown settings are /meetings/#grapevine-meeting's (the feed's UID, `first`), "First meeting:" until
        # the series' first date, then "Next meeting:"
        for at, date, first in ((NOV26, ("Wednesday, December 2, 2026", "Miércoles, 2 de diciembre de 2026"), True),
                                (DEC17, ("Wednesday, January 6, 2027", "Miércoles, 6 de enero de 2027"), False)):
            for url, lang in (("/events/", "en"), ("/es/events/", "es")):
                page = self.pages(at)[url]
                pre = "/es" if lang == "es" else ""
                with self.subTest(at=at, url=url):
                    pinned = part(page, '<section id="ev-pinned"', '<section id="ev-weekly"')
                    # (since the list's redesign: "Every month", each series a card of the list — the Grapevine
                    # Meeting's an online meeting, in English, that the filters show or hide)
                    li = re.search(r'<li data-group="neta" data-cm-expire="[^"]+" data-kind="online" data-lang="en" '
                                   r'data-mode="online" x-show="show\(\$el\)">', pinned)
                    self.assertTrue(li)
                    self.assertNotIn("</li>", pinned[li.end():pinned.index('<article id="ev-next-gvm"')])
                    self.assertLess(pinned.index('<article class="cm-pinned'), pinned.index('id="ev-next-gvm"'))
                    card = part(pinned, '<article id="ev-next-gvm"', "</article>")
                    self.assertIn('class="card ev-accent ev-tone-other cm-event"', card)
                    self.assertEqual(text(part(card, '<span class="badge ev-badge"', "</span>")), "NETA 65")
                    self.assertIn("#i-video", part(card, '<span class="badge ev-badge"', "</span>"))
                    words = text(card)
                    self.assertIn("Grapevine Meeting" if lang == "en" else "Reunión de Grapevine (en inglés)", words)
                    # "In English" unless the title says it already
                    self.assertEqual("In English" in words, lang == "en")
                    self.assertNotIn("En inglés", words)
                    self.assertIn(date[lang == "es"], words)
                    self.assertIn("Every first Wednesday of the month" if lang == "en" else "Cada primer miércoles del mes", words)
                    self.assertIn("Online on Google Meet" if lang == "en" else "En línea por Google Meet", words)
                    # (since round 35 the label that is not true at the build is no text in the page: its words wait in
                    # data-label and Alpine writes them — events.njk)
                    for label, shown in ((("First meeting:", "Primera reunión:"), first), (("Next meeting:", "Próxima reunión:"), not first)):
                        tag = opening_tag(card, 'data-label="' + label[lang == "es"] + '"')
                        self.assertEqual("x-cloak" in tag, not shown, label)
                        self.assertEqual(">" + label[lang == "es"] + "<" in card, shown, label)
                    cfg = x_data(card, 'id="ev-next-gvm"')
                    self.assertEqual((cfg["uid"], cfg["file"], cfg["first"]), ("ev-recurring-grapevine-meeting-", "grapevine-meeting-", "2026-12-02"))
                    self.assertTrue(cfg["url"].endswith(pre + "/meetings/#grapevine-meeting"), cfg["url"])
                    board = x_data(self.pages(at)[pre + "/meetings/"], 'class="cm-series-board"')
                    for k in ("url", "uid", "file", "first", "rule", "start", "end", "description", "location"):
                        self.assertEqual(cfg[k], board[k], k)
                    self.assertEqual(cfg["rule"]["n"], 1)
                    # Join on Google Meet (the meeting's link; a screen reader hears which meeting), Meeting details,
                    # Add to calendar
                    self.assertRegex(card, r'<a class="btn-primary btn-sm col-span-full" href="https://meet\.google\.com/abc-defg-hij"')
                    self.assertIn('<span class="sr-only"> — ' + ("Grapevine Meeting" if lang == "en" else "Reunión de Grapevine (en inglés)"), card)
                    self.assertIn(f'href="{pre}/meetings/#grapevine-meeting"', card)
                    self.assertIn('@click="downloadIcs()"', card)
                    self.assertIn('class="cm-menu-note"', card)
                    self.assertNotIn("confirmed", card)
    # ------------------------------------------------------------------ /share/
    # The poster's meetings as its three variants say them (round 55): our two monthly meetings as two equal items, each
    # under its own name with its own rule and time, then once what both share. The bilingual poster says every line
    # in both languages ("/": the English, then its Spanish).
    COMMITTEE = {
        "en": ["Our committee meeting", "Every third Wednesday of the month", "7:00 – 8:00 PM Central time"],
        "es": ["Nuestra reunión del comité", "Cada tercer miércoles del mes", "7:00–8:00 p. m., hora del Centro"]}
    GRAPEVINE = {
        "en": ["Grapevine Meeting · In English", "Every first Wednesday of the month{from}", "7:00 – 8:00 PM Central time"],
        # (the title says "en inglés" itself: never twice)
        "es": ["Reunión de Grapevine (en inglés)", "Cada primer miércoles del mes{from}", "7:00–8:00 p. m., hora del Centro"]}
    FROM = {"en": ", from December 2, 2026", "es": ", desde el 2 de diciembre de 2026"}
    BOTH_ON_MEET = {"en": "Both online on Google Meet", "es": "Las dos en línea por Google Meet"}
    WELCOME = {"en": "Everyone in AA is welcome", "es": "Todos en AA son bienvenidos"}

    def posters(self, page: str) -> dict:
        """{variant: {"meetings": [[name, rule, time], …], "join": [the lines both share], "foot": [...]}} of a built
        /share/, its three posters in their order; "EN / ES" where the bilingual one has both."""
        sheets = re.findall(r'<div class="cm-sheet cm-poster(?: is-bi)?" data-poster="(\w+)" lang="(\w+)" '
                            r'x-show="posterLang === \'(\w+)\'"[^>]*>(.*?)(?=<div class="cm-sheet |</figure>)',
                            page, re.S)
        self.assertEqual([(s[0], s[2]) for s in sheets], [("en", "en"), ("es", "es"), ("bi", "bi")])

        def lines(fragment: str, tags: str) -> list[str]:
            got = []
            for m in re.finditer(rf"<({tags})\b[^>]*>(.*?)</\1>", fragment, re.S):
                t = re.sub(r'</span>\s*<span class="cm-p-es"', '</span> / <span class="cm-p-es"', m.group(2))
                t = re.sub(r"<br>", " / ", t)
                got.append(text(re.sub(r"</?span[^>]*>", "", t)))       # (a <span> adds no space of its own)
            return got

        out = {}
        for v, _, _, sheet in sheets:
            meets = part(sheet, '<div class="cm-p-meets">', '<div class="cm-p-foot">')
            items = meets[:meets.index('<div class="cm-p-join">')].split('<div class="cm-p-mt">')[1:]
            foot = sheet[sheet.index('<div class="cm-p-foot">'):]
            out[v] = {"meetings": [lines(i, "p|li") for i in items],
                      "join": lines(part(meets, '<div class="cm-p-join">'), "p|dt|dd"),
                      "foot": text(re.sub(r"</?span[^>]*>", "", re.sub(r"<br>", " / ", foot))), "all": text(sheet)}
        return out

    @staticmethod
    def said(v: str, lines: dict, **fill) -> list[str] | str:
        """The lines (or the one line) of { en, es } as the variant says them; fill: { name: { en, es } }."""
        def one(lang, t):
            return t.format(**{k: x[lang] for k, x in fill.items()}) if fill else t
        if isinstance(lines["en"], str):
            en, es = one("en", lines["en"]), one("es", lines["es"])
            return f"{en} / {es}" if v == "bi" else {"en": en, "es": es}[v]
        return [BuiltPages.said(v, {"en": a, "es": b}, **fill) for a, b in zip(lines["en"], lines["es"])]

    def check_the_code(self, v: str, poster: dict) -> None:
        """A Google Meet code: "Meeting code", said once, and no word of an ID or a passcode."""
        self.assertIn({"en": "Meeting code", "es": "Código de la reunión", "bi": "Meeting code · Código de la reunión"}[v], poster["join"])
        self.assertEqual(poster["all"].count("abc-defg-hij"), 1)
        self.assertNotRegex(poster["all"], r"(?i)passcode|código de acceso|meeting id\b|ID de la? reunión")

    def test_the_poster(self):
        """The poster says our two monthly meetings in each of its languages — the Grapevine Meeting on the bilingual
        one too (round 55: it was left out there, and stood under "Our committee meeting" on the others)."""
        # its first date only while it is still ahead (these settings' starts: December 2, 2026 — verified finding
        # N1-3: the rule alone sent people to a first Wednesday before the first meeting); from that day the rule alone
        for at, first in ((NOV26, self.FROM), (DEC17, {"en": "", "es": ""})):
            for url in ("/share/", "/es/share/"):
                page = self.pages(at)[url]
                for v, poster in self.posters(page).items():
                    with self.subTest(at=at, url=url, poster=v):
                        self.assertEqual(poster["meetings"], [self.said(v, self.COMMITTEE),
                                                              self.said(v, self.GRAPEVINE, **{"from": first})])
                        self.assertEqual(poster["join"][0], self.said(v, self.BOTH_ON_MEET))
                        self.assertEqual(poster["join"][-1], self.said(v, self.WELCOME))
                        self.check_the_code(v, poster)
                        # who runs the site, in the poster's language — on the bilingual one in both
                        for lang, name in (("en", "NETA 65 Grapevine & La Viña Committee"), ("es", "Comité de Grapevine y La Viña de NETA 65")):
                            (self.assertIn if v in (lang, "bi") else self.assertNotIn)(name, poster["foot"])
        for url in ("/share/", "/es/share/"):
            with self.subTest(url=url):
                page = self.pages(NOV26)[url]
                # (round 41 review) the poster's language choice: each language's own name in its own language
                # ("Español" on /share/ is lang="es", "English" on /es/share/ lang="en"), "Bilingual" in the page's
                lang = "es" if url.startswith("/es/") else "en"
                opts = re.findall(r'name="poster-lang"[^>]*@change="posterLang = \'(\w+)\'"[^>]*><span(?: lang="(\w+)")?>([^<]+)</span>', page)
                self.assertEqual([(o[0], o[2]) for o in opts],
                                 [("en", "English"), ("es", "Español"), ("bi", "Bilingual" if lang == "en" else "Bilingüe")])
                self.assertEqual([o[1] for o in opts], ["" if lang == "en" else "en", "es" if lang == "en" else "", ""])
                # "Download PNG" (round 55) stands beside "Print poster", only with JavaScript, names the picture maker
                # it loads (so a page saved for offline use keeps it: sw-core.js laterUrls) and has its words in the
                # page's language; the figure's caption says so too
                png = opening_tag(page, "data-poster-png")
                self.assertIn("data-js-only", png)
                self.assertIn('data-sw-keep="/assets/vendor/html-to-image.js"', png)
                # (the QR code's button above has the same words: its name says of what)
                self.assertIn(f'aria-label="{WORDS["community.share.dl_png"][lang]} — {WORDS["community.share.poster_title"][lang]}"', png)
                for attr, key in (("data-working", "png_working"), ("data-done", "png_saved"), ("data-failed", "png_failed"),
                                  ("data-failed-offline", "png_failed_offline")):
                    self.assertEqual(html.unescape(re.search(rf'\s{attr}="([^"]*)"', png).group(1)), WORDS[f"community.share.{key}"][lang])
                self.assertIn(WORDS["community.share.poster_sub"][lang], text(page))
        for lang, words in (("en", ("our monthly meetings", "picture (PNG)")), ("es", ("nuestras reuniones mensuales", "imagen (PNG)"))):
            for w in words:
                self.assertIn(w, WORDS["community.share.poster_sub"][lang])

    def test_the_poster_with_other_settings(self):
        """What the poster says follows the settings: without a Grapevine Meeting (or with one in another room, whose
        code is not the one on the poster) the committee meeting stands alone, and "both" is never said; two times that
        differ stay each with its own meeting; a Zoom room has its ID and passcode."""
        cfg = yaml.safe_load(YAML)

        def with_(**changes) -> str:
            c = json.loads(json.dumps(cfg, default=str))
            for k, v in changes.items():
                if v is None:
                    c.pop(k)
                else:
                    c[k] = {**c[k], **v} if k == "meeting" else [{**e, **v} for e in c[k]]
            return yaml.safe_dump(c, allow_unicode=True, sort_keys=False)

        other_room = {"online_url": "https://meet.google.com/zzz-zzzz-zzz", "meeting_id": "zzz-zzzz-zzz"}
        zoom = {"online_url": "https://zoom.us/j/8159593177", "meeting_id": "815 959 3177", "passcode": "123456"}
        alone = {"en": "Online on Google Meet", "es": "En línea por Google Meet"}
        cases = {
            "no Grapevine Meeting": (with_(recurring_events=None), 1, alone),
            "in another room": (with_(recurring_events=other_room), 1, alone),
            "on Zoom, at two times": (with_(meeting={**zoom, "platform": "Zoom"}, recurring_events={**zoom, "start": "18:30", "end": "19:30"}),
                                      2, {"en": "Both online on Zoom", "es": "Las dos en línea por Zoom"}),
        }
        for name, (settings, meetings, online) in cases.items():
            built = self.pages(NOV26, settings, only="share.njk", items=[])
            for url in ("/share/", "/es/share/"):
                for v, poster in self.posters(built[url]).items():
                    with self.subTest(name, url=url, poster=v):
                        self.assertEqual(len(poster["meetings"]), meetings, poster["meetings"])
                        self.assertEqual(poster["meetings"][0], self.said(v, self.COMMITTEE))
                        self.assertEqual(poster["join"][0], self.said(v, online))
                        self.assertEqual(poster["join"][-1], self.said(v, self.WELCOME))
                        self.assertNotIn("zzz-zzzz-zzz", poster["all"])
                        if meetings == 1:
                            self.assertNotRegex(poster["all"], r"Grapevine Meeting|Reunión de Grapevine|Both|Las dos")
                            self.check_the_code(v, poster)
                        else:
                            self.assertEqual(poster["meetings"][1][2], self.said(v, {
                                "en": "6:30 – 7:30 PM Central time", "es": "6:30–7:30 p. m., hora del Centro"}))
                            self.assertEqual(poster["join"][1:-1], [
                                {"en": "Meeting ID", "es": "ID de reunión", "bi": "Meeting ID · ID de reunión"}[v], "815 959 3177",
                                {"en": "Passcode", "es": "Código de acceso", "bi": "Passcode · Código de acceso"}[v], "123456"])

    def test_the_photos_page_offers_no_convention(self):
        """(round 55) /photos/'s "Next chance for photos" names the next events held at a place — never a convention of
        others (`tags: [convention]`): it is not the Area's, and its guests are not ours to photograph — nor (round 58) our
        visit to a group's own meeting (`tags: [group-visit]`): an AA meeting is never a chance for photos."""
        def event(slug, title, day, tags):
            return {"id": f"ev:manual:{slug}", "source": "committee", "kind": "event", "url": f"/events/#{slug}", "title": title,
                    "summary": "", "lang": "en", "date": day, "image": None, "tags": tags, "category": "manual", "status": "ok",
                    "extra": {"start": day, "end": day, "all_day": True, "location": "Test Hall, 100 Main St, Dallas, TX 75201", "slug": slug}}
        built = self.pages(NOV26, only="photos.njk", items=[event("2026-12-03-group-visit", "Test Group Visit", "2026-12-03", ["grapevine", "group-visit"]),
                                                            event("2026-12-04-round-up", "Test Round-Up", "2026-12-04", ["convention"]),
                                                            event("2026-12-05-workshop", "Test Workshop", "2026-12-05", ["workshop"])])
        for url in ("/photos/", "/es/photos/"):
            with self.subTest(url=url):
                hero = part(built[url], 'class="hero-aside-links"', "</ul>")
                self.assertIn("Test Workshop", hero)
                self.assertNotIn("Test Round-Up", built[url])
                self.assertNotIn("Test Group Visit", built[url])

    def test_the_grapevine_meetings_share_text(self):
        """The Share button of /meetings/#grapevine-meeting (its countdown card): the rule and the time — and, while the
        first date is still ahead, that date after the rule (verified finding N1-3: "Every first Wednesday" alone sent
        people to a first Wednesday before the first meeting); from that day on, the rule alone."""
        for at, en, es in ((NOV26, "Every first Wednesday of the month, from December 2, 2026 · 7:00 – 8:00 PM",
                            "Cada primer miércoles del mes, desde el 2 de diciembre de 2026 · 7:00–8:00 p. m."),
                           (DEC17, "Every first Wednesday of the month · 7:00 – 8:00 PM",
                            "Cada primer miércoles del mes · 7:00–8:00 p. m.")):
            for url, want in (("/meetings/", en), ("/es/meetings/", es)):
                sec = part(self.pages(at)[url], 'aria-labelledby="grapevine-meeting-h"', "</section>")
                with self.subTest(at=at, url=url):
                    tag = opening_tag(sec, 'class="btn-on-dark cm-count-share"')
                    self.assertEqual(plain(html.unescape(re.search(r'data-share-text="([^"]*)"', tag).group(1))), want)


if __name__ == "__main__":
    unittest.main()
