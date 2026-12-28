"""Round 46 (December 2026): the four Grapevine Area Chairs Service Meetings of 2027 on the events calendar, and what
they needed — an online event whose link is NOT published: people write and ask for it. The owner, December 10, 2026:
"add 4 Grapevine Area Chairs 2027 Service Meetings to calendar with a note to contact me for zoom link for who all maybe
interested … 3PM Central on Jan 13 and Nov 10 (4–5 PM EST) … May 12 and Aug 11 (4–5 PM EDT)"; the address to write
to, the owner's decision: grapevine@neta65.org. The files: content/events/2027-*-gv-area-chairs-service-meeting.md.

The code (the gate runs these: made-up files and events only):

    OnlineAndContact  a content/events file's `online:` (zoom, google meet, teams … or yes — held online, no link to
                      publish) and `contact:` (an e-mail address) — scripts/sync/announcements.py event_online,
                      event_contact, parse_event (extra.online, extra.platform, extra.contact) —; a value the site cannot
                      use is left out and listed (collect → /status/), the event still shows; with an online_url the
                      link decides, as before.
    AskForTheLink     eleventy/filters/committee.js shapeEvent on made-up events: an online event with a contact and no
                      link gets askLink — "Ask by e-mail for the Zoom link" (a phone's card: "Ask by e-mail", words of
                      that name that keep its verb — WCAG 2.5.3 Label in Name; never "Zoom link", which promised the
                      link itself), a mailto: whose subject asks for the link and names the event and its day ("Zoom
                      link request: <title> — <day>"), in both languages — and its calendar text "Online on Zoom" /
                      "Ask by e-mail for the Zoom link: <address>",
                      its calendar place "Online on Zoom"; once it is over or cancelled no button (a plain "Contact"
                      line); an event with a link, one with a contact at a place, one online with no contact: as before.
    ThePages          a build of /events/, the events' own pages, /events.ics and /status/ from made-up data (SITE_DATA):
                      the card's and the page's "Ask by e-mail for the Zoom link" button where Join online would be — on
                      the page in the hero and (round 54) in its Details' "Join online" row —, "Online on
                      Zoom", the mail line, no place "to be announced", no map, no Event markup; the calendar feed's
                      entry; /status/'s "No link" leaves out a file with a contact: (event-list.js dataChecks); on
                      every page built, a button's short words for phones are a part of its full name.
    TimesNeverSplit   (the final review's UX-3) committee.js glueTimes, the cmGlueTimes filter of every event description
                      people read: "4–5 PM", "3:00 – 4:00 PM", "1–2 p. m." each in one piece (no-break spaces, word
                      joiners around the dash) — never a date, a count, a tag or an attribute.

The committee's files (scripts/ops/gate_tests.py CONTENT_TESTS: the gate leaves these out, the Code check runs them):

    TheFiles          the four files: Wednesdays, 3 to 4 PM Central with Central time's offset (-06:00 in January and
                      November, -05:00 in May and August), held by AA Grapevine (host: gv), online on Zoom with no link
                      and no meeting ID, grapevine@neta65.org to write to, their text and its Spanish: what it is, the
                      four time zones in one line, how to get the Zoom link; "(en inglés)" in the Spanish title; for
                      Area Grapevine chairs (the owner's words — no La Viña claim); `type: service-meeting`.
    TheirPages        the four through a build (their data as build_data makes it): the page of the first one that is
                      left, in English and Spanish (its title, its day, its time, "Online on Zoom", the mail links,
                      the four-zone line, "Service meeting" and no Bingo card — nor, since round 54, any "Useful
                      links": a service meeting has no row of its own), their /events/ cards and filters (Grapevine &
                      La Viña calendars, online, English), /events.ics (21:00Z in January and November, 20:00Z in May
                      and August), /status/ not listing them.

The files go one by one (the Status page offers a file for deletion once its event ended more than 90 days ago: the
January 13 one from about April 14, 2027, the last one in February 2028). Each file that is left is still checked,
and is held to its own day; the page that is read whole is then the first one's that is left (May 12, August 11 or
November 10 — its day and Central time's name on it: SAID). Once all four are gone these checks are skipped. A
cancelled one (round 55) counts as gone: its card and its page are a notice, tests/test_r37_cancelled.py's.

    python -m unittest tests.test_r46_events -v
"""
from __future__ import annotations

import html
import json
import re
import shutil
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from nodejs import run_js  # noqa: E402
from scripts.sync import announcements as A  # noqa: E402
from scripts.sync.events_external import platform_of  # noqa: E402
from test_content_events import still_on  # noqa: E402

CHI = ZoneInfo("America/Chicago")
NOW = "2026-12-15T18:00:00Z"          # Tuesday, December 15, 2026, noon CST
BASE = "https://grapevine.neta65.org"
FILES = [f for f in sorted((ROOT / "content" / "events").glob("2027-*-gv-area-chairs-service-meeting.md")) if still_on(f)]
T = {k: v for f in ("committee.json", "evlist.json") for k, v in
     json.loads((ROOT / "src" / "_i18n" / f).read_text(encoding="utf-8")).items()}


def parse(head: str, body: str = "An event.", name: str = "event.md") -> dict:
    """A made-up content/events file as the sync reads it (announcements.parse_event)."""
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / name
        p.write_text(f"---\n{head}---\n{body}\n", encoding="utf-8")
        return A.parse_event(p, CHI)


def site_item(raw: dict) -> dict:
    """An event of data/site/events.json as build_data makes it of the sync's item: each text in both languages
    (`i18n`: the file's own, and the author's own Spanish — title_es / summary_es — when written), and the platform of
    its online link (build_data build_events: platform_of — an `online:` line's platform is the sync's already)."""
    own = raw["extra"].get("own_i18n") or {}
    lang = raw["lang"]
    other = "es" if lang == "en" else "en"
    texts = {"title": raw["title"], "summary": raw["summary"], "body_md": raw["extra"]["body_md"]}
    i18n = {k: {lang: v, other: (own.get(k) or {}).get(other, v)} for k, v in texts.items()}
    extra = {**raw["extra"], "past": False}
    if not extra.get("platform") and platform_of(extra.get("online_url")):
        extra["platform"] = platform_of(extra.get("online_url"))
    return {**raw, "extra": extra, "i18n": i18n, "machine": [], "is_new": False, "first_seen": "2026-12-10T12:00:00Z"}


def plain(fragment: str) -> str:
    t = re.sub(r"<(script|style|template)\b.*?</\1>|<svg\b.*?</svg>", " ", fragment, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


def card(page: str, anchor: str) -> str:
    """A card of /events/: its <li id="…"> start tag through its </article>."""
    c = page[page.index(f'<li id="{anchor}"'):]
    return c[:c.index("</article>")]


def hero(page: str) -> str:
    """An event page's hero: from the page's start through its actions (the breadcrumb comes right under it; until
    round 54 the hero ended with "See all events")."""
    return page[:page.index('<nav class="evp-crumbs"')]


def main_of(page: str) -> str:
    return page[page.index('<main id="main"'):page.index("</main>")]


def vevents(ics: str) -> dict[str, dict[str, str]]:
    """A calendar file's events by UID: each property's value (lines unfolded, the TEXT escapes undone)."""
    out = {}
    for block in ics.replace("\r\n ", "").split("BEGIN:VEVENT")[1:]:
        props = {}
        for line in block.split("END:VEVENT")[0].strip().split("\r\n"):
            k, _, v = line.partition(":")
            props[k] = v.replace("\\n", "\n").replace("\\,", ",").replace("\\;", ";")
        out[props["UID"]] = props
    return out


def subject(href: str) -> str:
    from urllib.parse import unquote
    return unquote(href.split("?subject=", 1)[1])


# ------------------------------------------------------------------------------------------------- the code
class OnlineAndContact(unittest.TestCase):
    """`online:` and `contact:` in a content/events file (announcements.event_online, event_contact, parse_event)."""

    def test_online_names_its_platform(self):
        for value, want in (("zoom", "Zoom"), ("Zoom", "Zoom"), ("google meet", "Google Meet"), ("Google Meet", "Google Meet"),
                            ("meet", "Google Meet"), ("Teams", "Microsoft Teams"), ("MS Teams", "Microsoft Teams"),
                            ("Microsoft Teams", "Microsoft Teams"), ("webex", "Webex"), ("Jitsi Meet", "Jitsi")):
            with self.subTest(value=value):
                self.assertEqual(A.event_online({"online": value}, None), (True, want, None))
        # held online, the platform does not matter: "Online" alone
        for value in (True, "yes", "sí", "true", "online", "Virtual", "en línea", "En Linea"):
            with self.subTest(value=value):
                self.assertEqual(A.event_online({"online": value}, None), (True, None, None))
        # not online: no line, an empty one, or no
        for meta in ({}, {"online": ""}, {"online": None}, {"online": False}, {"online": "no"}, {"online": "false"}):
            with self.subTest(meta=meta):
                self.assertEqual(A.event_online(meta, None), (False, None, None))
        # with an online_url the link names the platform (build_data): online, no platform from the line
        self.assertEqual(A.event_online({"online": "zoom"}, "https://meet.google.com/abc-defg-hij"), (True, None, None))

    def test_a_slip_in_online_is_listed_and_the_event_still_shows_online(self):
        online, platform, problem = A.event_online({"online": "carrier pigeon"}, None)
        self.assertEqual((online, platform), (True, None))
        self.assertIn("online: “carrier pigeon” is not a platform the site knows — shown as “Online”", problem)
        # a link there is never shown: a link people may join with goes in online_url
        online, platform, problem = A.event_online({"online": "https://us02web.zoom.us/j/123456789"}, None)
        self.assertEqual((online, platform), (True, None))
        self.assertIn("online: holds a link — it is not shown there", problem)
        self.assertNotIn("zoom.us", problem)

    def test_contact_is_one_e_mail_address(self):
        for meta, want in (({"contact": "grapevine@neta65.org"}, "grapevine@neta65.org"),
                           ({"contact": "mailto:grapevine@neta65.org"}, "grapevine@neta65.org"),
                           ({"contact": " MAILTO:lveditorial@aagrapevine.org "}, "lveditorial@aagrapevine.org"),
                           ({"contacto": "chair@example.org"}, "chair@example.org")):
            with self.subTest(meta=meta):
                self.assertEqual(A.event_contact(meta), (want, None))
        self.assertEqual(A.event_contact({}), (None, None))
        for value in ("Mary", "grapevine at neta65.org", "a@b", "grapevine@neta65.org, delegate@neta65.org", 42):
            with self.subTest(value=value):
                got, problem = A.event_contact({"contact": value})
                self.assertIsNone(got)
                self.assertIn("is not an e-mail address like name@example.org — left out", problem)

    def test_the_file_as_the_sync_reads_it(self):
        x = parse("title: X\nstart: 2027-01-13T15:00:00-06:00\nend: 2027-01-13T16:00:00-06:00\nhost: gv\nonline: zoom\n"
                  "contact: grapevine@neta65.org\n")["extra"]
        self.assertEqual((x["online"], x["platform"], x["contact"], x["online_url"], x["host"]),
                         (True, "Zoom", "grapevine@neta65.org", None, "gv"))
        self.assertNotIn("line_problems", x)
        self.assertNotIn("meeting_id", x)
        # without the lines: none of the three (an event file as before round 46)
        x = parse("title: X\nstart: 2027-01-13\n")["extra"]
        for key in ("online", "platform", "contact"):
            self.assertNotIn(key, x)
        # with a link: online, the platform left to the link (build_data); the contact kept
        x = parse('title: X\nstart: 2027-01-13\nonline: zoom\nonline_url: "https://meet.google.com/abc-defg-hij"\n'
                  "contact: chair@example.org\n")["extra"]
        self.assertEqual((x["online"], x.get("platform"), x["contact"]), (True, None, "chair@example.org"))

    def test_the_slips_are_listed_and_the_event_shows(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "events"
            folder.mkdir()
            (folder / "2027-01-13-zz.md").write_text("---\ntitle: ZZ\nstart: 2027-01-13\nonline: carrier pigeon\n"
                                                     "contact: Mary\n---\nAn event.\n", encoding="utf-8")
            items, errors, failed = A.collect(folder, lambda p: A.parse_event(p, CHI), "events")
        self.assertEqual(len(items), 1)
        self.assertEqual(failed, set())
        x = items[0]["extra"]
        self.assertEqual((x.get("online"), x.get("platform"), x.get("contact")), (True, None, None))
        self.assertNotIn("line_problems", x, "collect takes the lines out of the item")
        self.assertEqual(len(errors), 2)
        self.assertTrue(errors[0].startswith("events/2027-01-13-zz.md: online: “carrier pigeon”"), errors)
        self.assertTrue(errors[1].startswith("events/2027-01-13-zz.md: contact: “Mary”"), errors)


# The site's code on made-up events (eleventy/filters/committee.js normalizeEvents → shapeEvent), at NOW
SHAPE_JS = r"""
const site = (await imp("src/_data/site.js")).default();
const res = {};
for (const lang of ["en", "es"]) {
  res[lang] = Object.fromEntries(filters.cmEvents(input.items, site, lang).filter((e) => input.ids.includes(e.id))
    .map((e) => [e.id, { askLink: e.askLink, cal: e.calDescription, loc: e.calLocation, isOnline: e.isOnline,
      online: e.online, platform: e.platform, contact: e.contact, location: e.location, past: e.past,
      ics: e.icsData.description, gcal: e.gcal }]));
}
out(res);
"""


def made_up_items() -> list[dict]:
    """The made-up events of AskForTheLink and ThePages, as data/site/events.json holds them."""
    def ev(slug: str, head: str) -> dict:
        return site_item(parse(f'title: "ZZ {slug}"\ntitle_es: "ZZ {slug} ES"\nlang: en\n{head}', name=f"{slug}.md"))
    return [
        # on Zoom, its link on request (the Area Chairs meetings' form)
        ev("zz-ask", "start: 2027-01-13T15:00:00-06:00\nend: 2027-01-13T16:00:00-06:00\nhost: gv\nonline: zoom\n"
                     "contact: zz@example.org\n"),
        # online, the platform not said
        ev("zz-ask-plain", "start: 2027-02-10T15:00:00-06:00\nend: 2027-02-10T16:00:00-06:00\nonline: yes\n"
                           "contact: zz@example.org\n"),
        # one that is over (the calendar files keep it 90 days)
        ev("zz-ask-past", "start: 2026-12-01T15:00:00-06:00\nend: 2026-12-01T16:00:00-06:00\nonline: zoom\n"
                          "contact: zz@example.org\n"),
        # its link published (as the La Viña workshop's): Join online, as before
        ev("zz-link", 'start: 2027-01-20T14:00:00-06:00\nend: 2027-01-20T15:00:00-06:00\n'
                      'online_url: "https://us06web.zoom.us/j/81595931777"\ncontact: zz@example.org\n'),
        # at a place, with an address to write to
        ev("zz-contact-place", 'start: 2027-01-23T10:00:00-06:00\nend: 2027-01-23T12:00:00-06:00\n'
                               'location: "Test Hall, 1 Main St, Dallas, TX 75201"\ncontact: zz@example.org\n'),
        # online, no address: nothing to ask, no button
        ev("zz-online-alone", "start: 2027-01-27T19:00:00-06:00\nend: 2027-01-27T20:00:00-06:00\nonline: zoom\n"),
        # at a place, no url: and no contact: — /status/'s "No link"
        ev("zz-nolink", 'start: 2027-01-30T10:00:00-06:00\nend: 2027-01-30T12:00:00-06:00\n'
                        'location: "Test Hall, 1 Main St, Dallas, TX 75201"\n'),
    ]


class AskForTheLink(unittest.TestCase):
    """shapeEvent's askLink and calendar text (committee.js), on made-up events."""

    res: dict = {}

    def setUp(self):
        if not AskForTheLink.res:
            items = made_up_items()
            cancelled = dict(items[0], id="ev:manual:zz-ask-off", extra={**items[0]["extra"], "cancelled": True,
                                                                          "slug": "zz-ask-off"})
            items.append(cancelled)
            AskForTheLink.res = run_js(self, SHAPE_JS, data={"items": items, "ids": [i["id"] for i in items]}, now=NOW)

    def ev(self, lang: str, slug: str) -> dict:
        return AskForTheLink.res[lang][f"ev:manual:{slug}"]

    def test_the_button_writes_to_the_contact_about_this_event(self):
        for lang, label, short, subj in (
                ("en", "Ask by e-mail for the Zoom link", "Ask by e-mail", "Zoom link request: ZZ zz-ask — Wednesday, January 13, 2027"),
                ("es", "Pedir por correo el enlace de Zoom", "Pedir por correo",
                 "Solicitud del enlace de Zoom: ZZ zz-ask ES — miércoles, 13 de enero de 2027")):
            e = self.ev(lang, "zz-ask")
            with self.subTest(lang=lang):
                self.assertEqual((e["askLink"]["label"], e["askLink"]["short"]), (label, short))
                self.assertEqual(e["askLink"]["label"], T["committee.events.ask_link"][lang].replace("{platform}", "Zoom"))
                href = e["askLink"]["href"]
                self.assertTrue(href.startswith("mailto:zz@example.org?subject="), href)
                self.assertEqual(subject(href), subj)
                self.assertEqual(href.split("?subject=")[1], quote(subj, safe="()'!*~-_."), "encodeURIComponent's")
                self.assertTrue(e["isOnline"])
                self.assertEqual((e["online"], e["platform"], e["location"]), (None, "Zoom", ""))
        # the platform not said: "Ask by e-mail for the link" (a phone: "Ask by e-mail" all the same), the subject
        # "Link request: …"
        for lang, label, short, subj in (("en", "Ask by e-mail for the link", "Ask by e-mail",
                                          "Link request: ZZ zz-ask-plain — Wednesday, February 10, 2027"),
                                         ("es", "Pedir por correo el enlace", "Pedir por correo",
                                          "Solicitud del enlace: ZZ zz-ask-plain ES — miércoles, 10 de febrero de 2027")):
            e = self.ev(lang, "zz-ask-plain")
            with self.subTest(lang=lang, platform=None):
                self.assertEqual((e["askLink"]["label"], e["askLink"]["short"]), (label, short))
                self.assertEqual(subject(e["askLink"]["href"]), subj)

    def test_the_short_words_are_a_part_of_the_name(self):
        """WCAG 2.5.3 Label in Name: the words a phone's button shows (askLink.short, aria-hidden) are a part of its
        name (askLink.label, the screen reader's), whatever the platform — a voice-control user says what they see.
        ("Ask for link" in "Ask for the Zoom link" was not: round 46's review.) And they say what the button does — it
        writes an e-mail asking for the link —: round 46's final review found the phone's "Zoom link" / "Enlace de
        Zoom", words that promise the link itself (UX-2). The name starts with them."""
        for lang in ("en", "es"):
            for slug in ("zz-ask", "zz-ask-plain"):
                a = self.ev(lang, slug)["askLink"]
                with self.subTest(lang=lang, slug=slug):
                    self.assertTrue(a["label"].casefold().startswith(a["short"].casefold()), a)
            short = T["committee.events.ask_link_short"][lang]
            self.assertNotIn("{platform}", short)
            # the verb that says what it does: ask, by e-mail
            self.assertRegex(short, r"^(Ask by e-mail|Pedir por correo)$")
            for platform in ("Zoom", "Google Meet", "Microsoft Teams", "Webex", "Jitsi"):
                with self.subTest(lang=lang, platform=platform):
                    label = T["committee.events.ask_link"][lang].replace("{platform}", platform)
                    self.assertTrue(label.casefold().startswith(short.casefold()), label)
            self.assertTrue(T["committee.events.ask_link_plain"][lang].casefold().startswith(short.casefold()))

    def test_the_calendars_say_online_and_where_to_ask(self):
        for lang, online, ask, details in (("en", "Online on Zoom", "Ask by e-mail for the Zoom link", "Details"),
                                           ("es", "En línea por Zoom", "Pedir por correo el enlace de Zoom", "Detalles")):
            e = self.ev(lang, "zz-ask")
            with self.subTest(lang=lang):
                self.assertRegex(e["cal"], re.escape(f"\n\n{online}\n{ask}: zz@example.org\n\n{details}: ")
                                 + r"https://\S+/events/zz-ask/$")
                self.assertEqual(e["loc"], online)
                self.assertEqual(e["ics"], e["cal"])
                self.assertIn("&location=" + quote(online, safe="") + "&", e["gcal"])
        e = self.ev("en", "zz-ask-plain")
        self.assertIn("\n\nOnline\nAsk by e-mail for the link: zz@example.org\n", e["cal"])
        self.assertEqual(e["loc"], "Online")

    def test_once_it_is_over_or_cancelled_no_button(self):
        for slug in ("zz-ask-past", "zz-ask-off"):
            for lang in ("en", "es"):
                e = self.ev(lang, slug)
                with self.subTest(slug=slug, lang=lang):
                    self.assertIsNone(e["askLink"])
        past = self.ev("en", "zz-ask-past")
        self.assertTrue(past["past"])
        # where it was, and a plain line to write to
        self.assertIn("\n\nOnline on Zoom\nContact: zz@example.org\n", past["cal"])
        self.assertNotIn("Ask by", past["cal"])
        self.assertEqual(past["loc"], "Online on Zoom")

    def test_the_other_events_as_before(self):
        # its link published: Join online — the link in the calendars, a plain "Contact" line, no button
        e = self.ev("en", "zz-link")
        self.assertIsNone(e["askLink"])
        self.assertIn("\nOnline on Zoom: https://us06web.zoom.us/j/81595931777\nContact: zz@example.org\n", e["cal"])
        self.assertEqual(e["loc"], "https://us06web.zoom.us/j/81595931777")
        # at a place: the place, a "Contact" line
        e = self.ev("en", "zz-contact-place")
        self.assertIsNone(e["askLink"])
        self.assertIn("Contact: zz@example.org", e["cal"])
        self.assertEqual(e["loc"], "Test Hall, 1 Main St, Dallas, TX 75201")
        self.assertFalse(e["isOnline"])
        # online, no address to write to: "Online on Zoom" on its card (isOnline), nothing to ask
        e = self.ev("en", "zz-online-alone")
        self.assertIsNone(e["askLink"])
        self.assertTrue(e["isOnline"])
        self.assertEqual(e["contact"], "")


BUILD_JS = r"""
process.env.ONLY = input.only;
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r46-ev-"));
try {
  const elev = new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js" });
  const pages = await elev.toJSON();
  out(Object.fromEntries(pages.filter((p) => p.url && input.keep.some((k) => p.url.includes(k))).map((p) => [p.url, p.content])));
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""
ONLY = "events.njk,event-share,events-ics,status,whats-new."


def build(case: unittest.TestCase, items: list[dict], keep: list[str]) -> dict:
    """/events/, the events' own pages, /events.ics, /status/ and /whats-new/ in both languages, built from these events
    alone (SITE_DATA: never the day's data; What's New lists them as new the day they were first seen) at NOW → {url:
    content} (only the addresses with one of `keep` in them)."""
    tmp = Path(tempfile.mkdtemp(prefix="gv-r46-ev-data-"))
    try:
        folder = tmp / "events"
        folder.mkdir()
        (tmp / "events.json").write_text(json.dumps({"updated": NOW, "items": items, "cancelled": []}), encoding="utf-8")
        (tmp / "whatsnew.json").write_text(json.dumps({"updated": NOW, "fixture": False, "items": [
            {**i, "wn_date": i.get("first_seen") or NOW} for i in items]}), encoding="utf-8")
        return run_js(case, BUILD_JS, data={"only": ONLY, "keep": keep}, timeout=900, now=NOW,
                      env={"SITE_DATA": str(tmp), "CONTENT_EVENTS": str(folder), "SITE_URL": BASE, "STRICT_BUILD": "",
                           "LASTMOD": "", "I18N_STRICT": "1"})
    finally:
        shutil.rmtree(tmp, True)


KEEP = ["/events/", "/events.ics", "/status/", "/whats-new/"]


class ThePages(unittest.TestCase):
    """The made-up events built: /events/' cards, their own pages, the calendar feed and /status/."""

    pages: dict = {}

    def setUp(self):
        if not ThePages.pages:
            ThePages.pages = build(self, made_up_items(), KEEP)

    def test_the_card(self):
        for pre, lang in (("", "en"), ("/es", "es")):
            page = ThePages.pages[f"{pre}/events/"]
            with self.subTest(lang=lang):
                c = card(page, "zz-ask")
                self.assertRegex(c, r'data-mode="online"')
                self.assertIn("ev-tone-gv", c)
                # where Join online would be: the e-mail to write — the short words on a phone, the whole for the rest
                btn = re.search(r'<a class="btn-primary btn-sm" href="(mailto:[^"]+)" data-ev-ask>(.*?)</a>', c, re.S)
                self.assertIsNotNone(btn, c)
                self.assertTrue(html.unescape(btn.group(1)).startswith("mailto:zz@example.org?subject="))
                self.assertIn(f'<span class="sm:hidden" aria-hidden="true">{T["committee.events.ask_link_short"][lang]}</span>',
                              btn.group(2))
                self.assertIn(f'<span class="max-sm:sr-only">{T["committee.events.ask_link"][lang].replace("{platform}", "Zoom")}</span>',
                              btn.group(2))
                self.assertNotIn(T["committee.events.join_online"][lang], plain(c))
                self.assertIn(T["committee.events.online_on"][lang].replace("{platform}", "Zoom"), plain(c))
                self.assertIn('href="mailto:zz@example.org"', c, "the address's own line")
                self.assertNotIn("map-pin", c)
                # the others: no such button
                for other in ("zz-link", "zz-contact-place", "zz-online-alone", "zz-nolink"):
                    self.assertNotIn("data-ev-ask", card(page, other), other)
                self.assertIn(T["committee.events.join_online"][lang], plain(card(page, "zz-link")))

    def test_the_events_own_page(self):
        for pre, lang in (("", "en"), ("/es", "es")):
            page = ThePages.pages[f"{pre}/events/zz-ask/"]
            with self.subTest(lang=lang):
                top = hero(page)
                ask = re.search(r'<a class="btn-light" href="(mailto:[^"]+)" data-ev-ask>(.*?)</a>', top, re.S)
                self.assertIsNotNone(ask, "in the hero, first")
                self.assertEqual(plain(ask.group(2)), T["committee.events.ask_link"][lang].replace("{platform}", "Zoom"))
                self.assertLess(top.index("data-ev-ask"), top.index('<details class="cm-menu">'))
                self.assertIn('<summary class="btn-on-dark">', top, "Add to calendar: the second button's look")
                self.assertNotIn("evp-hero-all", page)
                # (round 54) and in its Details, the ONE complete block: "Join online" → the same request by e-mail (no
                # link to publish: none on the page), then who to write to
                facts = main_of(page)
                facts = facts[facts.index('aria-labelledby="evp-facts-h"'):]
                facts = facts[:facts.index("</section>")]
                row = re.search(r'<div class="evp-fact-join">.*?</dd>', facts, re.S).group(0)
                again = re.search(r'<a class="btn-secondary btn-sm evp-join" href="(mailto:[^"]+)" data-ev-ask>(.*?)</a>', row, re.S)
                self.assertIsNotNone(again)
                self.assertEqual((again.group(1), plain(again.group(2))), (ask.group(1), plain(ask.group(2))))
                self.assertEqual(page.count("data-ev-ask"), 2, "the hero's button and the Details' row")
                self.assertNotIn("data-nosnippet", row, "an address to write to is no way to join: nothing to keep out of snippets")
                self.assertNotRegex(main_of(page), r'href="https://[^"]*zoom\.us')
                text = plain(main_of(page))
                self.assertIn(T["committee.events.online_on"][lang].replace("{platform}", "Zoom"), text)
                for never in ("to be announced", "por anunciarse", "Directions", "Cómo llegar"):
                    self.assertNotIn(never, text)
                self.assertNotIn('"@type":"Event"', page.replace(" ", ""), "online only: no Event for search engines")
                # (round 54's review) the address the request goes to: as words right under that row's button — who
                # cannot open a mailto: link, and the printed sheet, still have it —, ONCE: no "Questions" row with
                # the same address under it (the page offered one e-mail four times)
                self.assertIn('<span class="evp-fact-mail" translate="no">zz@<wbr>example.org</span>', row)
                self.assertEqual(main_of(page).count("zz@<wbr>example.org"), 1)
                self.assertNotRegex(facts, r"<dt>(?:Questions|Preguntas)</dt>")
                self.assertNotIn('href="mailto:zz@example.org"', main_of(page), "no second link to the same address")
        # once it is over: no button
        self.assertNotIn("data-ev-ask", ThePages.pages.get("/events/zz-ask-past/", ""))
        # an event with its link: Join online in the hero, no ask button
        self.assertNotIn("data-ev-ask", ThePages.pages["/events/zz-link/"])

    def test_every_short_label_is_a_part_of_its_name(self):
        """WCAG 2.5.3 Label in Name, on every page of this build (/events/: the ask button, Calendar, Join online, All
        dates, Details, Organizer …; the events' own pages): a button's short words for phones (<span class="sm:hidden"
        aria-hidden="true">) are a part of its full name (<span class="max-sm:sr-only">), in both languages.
        tests/test_a11y_layout.py LabelInName reads the templates' pairs of words; this reads what the pages say."""
        pair = re.compile(r'<span class="sm:hidden" aria-hidden="true">(.*?)</span><span class="max-sm:sr-only">(.*?)</span>', re.S)
        seen = 0
        for url, page in ThePages.pages.items():
            for m in pair.finditer(page):
                short, full = plain(m.group(1)), plain(m.group(2))
                seen += 1
                with self.subTest(url=url, short=short):
                    self.assertIn(short.casefold(), full.casefold(), full)
        self.assertGreater(seen, 20)
        # the plain ask button (no platform): "Ask by e-mail" on a phone, "Ask by e-mail for the link" for the rest
        for pre, lang in (("", "en"), ("/es", "es")):
            c = card(ThePages.pages[f"{pre}/events/"], "zz-ask-plain")
            m = pair.search(c[c.index("data-ev-ask"):])
            self.assertEqual(plain(m.group(1)), T["committee.events.ask_link_short"][lang])
            self.assertEqual(plain(m.group(2)), T["committee.events.ask_link_plain"][lang])

    def test_the_calendar_feed(self):
        for pre, lang, ask in (("", "en", "Ask by e-mail for the Zoom link"), ("/es", "es", "Pedir por correo el enlace de Zoom")):
            evs = vevents(ThePages.pages[f"{pre}/events.ics"])
            e = evs[f"ev-manual-zz-ask{'-es' if lang == 'es' else ''}@neta65-gvlv"]
            with self.subTest(lang=lang):
                self.assertEqual((e["DTSTART"], e["DTEND"]), ("20270113T210000Z", "20270113T220000Z"))
                self.assertEqual(e["LOCATION"], T["committee.events.online_on"][lang].replace("{platform}", "Zoom"))
                self.assertIn(f"\n{ask}: zz@example.org\n", e["DESCRIPTION"])
                self.assertEqual(e["URL"], f"{BASE}{pre}/events/zz-ask/")

    def test_the_status_page_asks_for_no_link_when_there_is_an_address(self):
        for pre, lang in (("", "en"), ("/es", "es")):
            page = ThePages.pages[f"{pre}/status/"]
            m = re.search(r'<article class="card card-pad" aria-labelledby="evcheck-nolink">(.*?)</article>', page, re.S)
            with self.subTest(lang=lang):
                self.assertIsNotNone(m)
                listed = plain(m.group(1))
                self.assertIn(T["evlist.check.nolink_text"][lang], listed)
                self.assertIn("ZZ zz-nolink", listed)
                for slug in ("zz-ask", "zz-ask-plain", "zz-link", "zz-contact-place"):
                    self.assertNotRegex(listed, rf"ZZ {slug}(?![\w-])", slug)
                # (an online event with no contact and no url: is still listed)
                self.assertIn("ZZ zz-online-alone", listed)


KIND_JS = r"""
const P = await imp("eleventy/event-pages.js");
const site = (await imp("src/_data/site.js")).default();
const r = { kinds: JSON.parse(JSON.stringify(P.EVENT_KINDS)), keys: P.EVENT_KIND_KEYS, by: {} };
const evs = filters.cmEvents(input.items, site, "en");
for (const it of input.items) {
  const ev = evs.find((e) => e.id === it.id);
  const k = P.eventKind(ev, site);
  r.by[it.extra.slug] = { kind: k.kind, source: k.source, bingo: k.bingo, label: k.label, phrase: k.phrase,
    deck: k.deck, resources: k.resources, bingoHref: P.bingoHref(ev, k, "en"), bingoHrefEs: P.bingoHref(ev, null, "es") };
}
out(r);
"""


class ServiceMeetingKind(unittest.TestCase):
    """(the integration, round 46) A service meeting is a kind of its own: `type: service-meeting` (announcements.py
    EVENT_TYPES = event-pages.js EVENT_KINDS) — "Service meeting" / "Reunión de servicio", no presentation, and NO Bingo
    card (bingoHref ""): nothing to print and bring to a Zoom call. (round 54) It is one of the kinds without a card —
    the ones held online, someone else's, or that the rules cannot place; until then the only one —, and it has no row
    of "Useful links" of its own (until then four general links of the site, none about the meeting). The site never
    guesses this kind from words (a "service meeting" title without the line stays what it was)."""

    res: dict = {}

    def setUp(self):
        if not ServiceMeetingKind.res:
            head = ('title: "{title}"\nstart: 2027-01-13T15:00:00-06:00\nend: 2027-01-13T16:00:00-06:00\nhost: gv\n'
                    'online: zoom\ncontact: zz@example.org\n{more}lang: en\n')
            items = [site_item(parse(head.format(title=t, more=m), name=f"{s}.md")) for s, t, m in (
                ("zz-service", "ZZ zz-service", "type: service-meeting\n"),
                ("zz-service-spaced", "ZZ zz-service-spaced", "type: Service Meeting\n"),
                ("zz-service-words", "ZZ Area Chairs Service Meeting", ""))]
            ServiceMeetingKind.res = run_js(self, KIND_JS, data={"items": items, "now": NOW}, now=NOW)

    def test_the_kind_and_its_words(self):
        r = ServiceMeetingKind.res
        self.assertIn("service-meeting", A.EVENT_TYPES)
        self.assertEqual(sorted(A.EVENT_TYPES), sorted(r["keys"]), "the sync's kinds = the pages' kinds")
        d = r["kinds"]["service-meeting"]
        self.assertEqual((d["label"], d["phrase"], d["deck"], d["bingo"]),
                         ("evkind.service-meeting.label", "evkind.service-meeting.phrase", "", False))
        # (round 54) a Bingo card by kind — the workshops, the booth, the in-person Area events —: the kinds without one
        # (tests/test_r37_spine.py TheKinds has the whole table)
        self.assertEqual([k for k, v in r["kinds"].items() if v["bingo"] is not True],
                         ["town-hall", "intergroup", "online-meeting", "magazine-workshop", "service-meeting", "calendar",
                          "committee-meeting", "other"])
        self.assertEqual({v["bingo"] for v in r["kinds"].values()}, {True, False}, "a plain yes or no for every kind")
        words = json.loads((ROOT / "src" / "_i18n" / "evkind.json").read_text(encoding="utf-8"))
        self.assertEqual(words["evkind.service-meeting.label"], {"en": "Service meeting", "es": "Reunión de servicio"})
        self.assertEqual(words["evkind.service-meeting.phrase"],
                         {"en": "an AA service meeting", "es": "una reunión de servicio de AA"})

    def test_a_file_with_the_type_has_no_bingo_card(self):
        for slug in ("zz-service", "zz-service-spaced"):
            k = ServiceMeetingKind.res["by"][slug]
            with self.subTest(slug=slug):
                self.assertEqual((k["kind"], k["source"], k["bingo"]), ("service-meeting", "type", False))
                self.assertEqual((k["bingoHref"], k["bingoHrefEs"]), ("", ""))
                self.assertEqual(k["deck"], "", "no presentation")
                self.assertEqual(k["resources"], [], "no row of its own (round 54)")

    def test_never_guessed_from_words(self):
        k = ServiceMeetingKind.res["by"]["zz-service-words"]
        self.assertEqual((k["kind"], k["source"]), ("other", "default"))
        self.assertEqual((k["label"], k["phrase"]), ("evkind.other.label", "evkind.other.phrase"), "never \"Service meeting\"")
        # (round 54: an event the rules cannot place has no Bingo card either — until then it had one, a service meeting none)
        self.assertEqual((k["bingo"], k["bingoHref"], k["bingoHrefEs"]), (False, "", ""))


# ------------------------------------------------------------------------------------------------- times in one piece
GLUE_JS = r"""
const C = await imp("eleventy/filters/committee.js");
out(input.map((s) => C.glueTimes(s)));
"""
WJ, NB = "\u2060", "\u00a0"


class TimesNeverSplit(unittest.TestCase):
    """A time range cut at its dash reads as two times ("… 2–" | "3 PM Mountain"): round 46's final review, UX-3."""

    def test_a_time_or_a_range_is_one_piece(self):
        cases = [
            ("4–5 PM Eastern · 1–2 PM Pacific.", f"4{WJ}–{WJ}5{NB}PM Eastern · 1{WJ}–{WJ}2{NB}PM Pacific."),
            ("4–5 p. m. hora del Este", f"4{WJ}–{WJ}5{NB}p.{NB}m. hora del Este"),
            ("from 3:00 – 4:00 PM CST", f"from 3:00{NB}{WJ}–{WJ}{NB}4:00{NB}PM CST"),
            ("7-9 pm, or 10 AM", f"7{WJ}-{WJ}9{NB}pm, or 10{NB}AM"),
            ("a las 12 p.m.", "a las 12" + NB + "p.m."),
            # not times: a date, a count, a year, words that start with "am" / "pm"
            ("2027-01-13 · 3–4 groups · 1951 · 5 amigos · 7 PMs", "2027-01-13 · 3–4 groups · 1951 · 5 amigos · 7 PMs"),
            # text only, never a tag or its attributes; escaped text's entities as they were
            ('<p data-x="4–5 PM">4–5 PM &amp; <a href="/x?t=1-2 pm">1-2 pm</a></p>',
             f'<p data-x="4–5 PM">4{WJ}–{WJ}5{NB}PM &amp; <a href="/x?t=1-2 pm">1{WJ}-{WJ}2{NB}pm</a></p>'),
            ("", ""),
        ]
        got = run_js(self, GLUE_JS, data=[c[0] for c in cases])
        for (src, want), have in zip(cases, got):
            with self.subTest(src=src):
                self.assertEqual(have, want)
                # people read the same words
                self.assertEqual(have.replace(WJ, "").replace(NB, " "), src)

    def test_every_event_description_goes_through_it(self):
        """The descriptions people read — the /events/ cards' lines, an event page's text and summary, a series' summary,
        a cancelled event's note — each `| cmNoSnippet | cmGlueTimes | safe`."""
        uses = 0
        for rel in ("src/pages/events.njk", "src/_includes/partials/event-page.njk", "src/pages/event-share-cancelled.njk"):
            src = (ROOT / rel).read_text(encoding="utf-8")
            for m in re.finditer(r"\| cmNoSnippet \| safe \}\}", src):
                line = src[src.rfind("\n", 0, m.start()) + 1:src.find("\n", m.end())]
                with self.subTest(file=rel):
                    self.assertRegex(line, r"ev\.location", "only a place goes without it: " + line.strip()[:120])
            uses += src.count("| cmNoSnippet | cmGlueTimes | safe }}")
        self.assertEqual(uses, 7)


# ------------------------------------------------------------------------------------------------- the committee's files
def _need_files(case: unittest.TestCase) -> None:
    if not FILES:
        case.skipTest("the four Area Chairs meetings' files of 2027 are gone (the Status page offers a file for "
                      "deletion once its event ended more than 90 days ago) or cancelled")


# (for Area Grapevine chairs — the owner's "Grapevine Area Chairs" service meetings: never a La Viña claim)
EN_TEXT = ("One of AA Grapevine's four 2027 service meetings for Area Grapevine chairs, on Zoom.",
           "4–5 PM Eastern · 3–4 PM Central · 2–3 PM Mountain · 1–2 PM Pacific.",
           "Anyone interested is welcome to join: write to grapevine@neta65.org for the Zoom link.")
ES_TEXT = ("Una de las cuatro reuniones de servicio de 2027 de AA Grapevine para los coordinadores de Grapevine de las "
           "Áreas, por Zoom.",
           "4–5 p. m. hora del Este · 3–4 p. m. hora del Centro · 2–3 p. m. hora de la Montaña · 1–2 p. m. hora del Pacífico.",
           "Si te interesa, puedes unirte: escribe a grapevine@neta65.org para pedir el enlace de Zoom.")
# the four-zone line as the pages write it: each range glued (committee.js glueTimes)
GLUED = {"en": " · ".join(f"{a}{WJ}–{WJ}{b}{NB}PM {z}" for a, b, z in
                          (("4", "5", "Eastern"), ("3", "4", "Central"), ("2", "3", "Mountain"), ("1", "2", "Pacific"))) + ".",
         "es": " · ".join(f"{a}{WJ}–{WJ}{b}{NB}p.{NB}m. hora {z}" for a, b, z in
                          (("4", "5", "del Este"), ("3", "4", "del Centro"), ("2", "3", "de la Montaña"), ("1", "2", "del Pacífico"))) + "."}
DAYS = {"2027-01-13": "-06:00", "2027-05-12": "-05:00", "2027-08-11": "-05:00", "2027-11-10": "-06:00"}
UTC_START = {"2027-01-13": "20270113T210000Z", "2027-05-12": "20270512T200000Z", "2027-08-11": "20270811T200000Z",
             "2027-11-10": "20271110T210000Z"}
# each meeting's day as its page writes it, in English and in Spanish, and Central time's name on that day (the page
# that is read whole is the first one's that is left: test_the_first_ones_page)
SAID = {"2027-01-13": ("January 13, 2027", "13 de enero de 2027", "CST"),
        "2027-05-12": ("May 12, 2027", "12 de mayo de 2027", "CDT"),
        "2027-08-11": ("August 11, 2027", "11 de agosto de 2027", "CDT"),
        "2027-11-10": ("November 10, 2027", "10 de noviembre de 2027", "CST")}


class TheFiles(unittest.TestCase):
    """The four files, as the sync reads them."""

    def setUp(self):
        _need_files(self)
        self.items = [A.parse_event(f, CHI) for f in FILES]

    def test_four_wednesdays_three_to_four_central(self):
        # (the files go one by one, the oldest first: each one that is left is one of the four days, in their order —
        # and is held to its own day below)
        left = [f.name[:10] for f in FILES]
        self.assertEqual(left, [day for day in DAYS if day in left], "each file left is one of the four meetings'")
        from test_content_events import problems
        for f, it in zip(FILES, self.items):
            x = it["extra"]
            start = datetime.fromisoformat(x["start"].replace("Z", "+00:00")).astimezone(CHI)
            end = datetime.fromisoformat(x["end"].replace("Z", "+00:00")).astimezone(CHI)
            meta, _body = A.read_front_matter(f)
            with self.subTest(file=f.name):
                self.assertEqual(problems(f), [], "the Code check's content checker accepts it")
                self.assertEqual(start.strftime("%A %H:%M"), "Wednesday 15:00")
                self.assertEqual(end.strftime("%A %H:%M"), "Wednesday 16:00")
                self.assertEqual(start.date().isoformat(), f.name[:10])
                self.assertFalse(x["all_day"])
                # written with Central time's offset on that day (standard time in January and November)
                self.assertEqual(meta["start"].isoformat()[-6:], DAYS[f.name[:10]])
                self.assertEqual(meta["end"].isoformat()[-6:], DAYS[f.name[:10]])
                self.assertEqual(datetime.fromisoformat(x["start"].replace("Z", "+00:00")).strftime("%Y%m%dT%H%M%SZ"),
                                 UTC_START[f.name[:10]])

    def test_held_by_aa_grapevine_online_with_the_link_on_request(self):
        for f, it in zip(FILES, self.items):
            x = it["extra"]
            raw = f.read_text(encoding="utf-8")
            with self.subTest(file=f.name):
                self.assertEqual(x["host"], "gv")
                self.assertEqual((x["online"], x["platform"], x["contact"]), (True, "Zoom", "grapevine@neta65.org"))
                # no link, no meeting ID, no place: the owner sends the link by e-mail
                self.assertIsNone(x["online_url"])
                self.assertIsNone(x["location"])
                self.assertNotIn("meeting_id", x)
                self.assertNotRegex(raw, r"zoom\.us|meet\.google|\b\d{3} \d{3,4} \d{3,4}\b|passcode|pwd=")
                self.assertNotIn("line_problems", x)
                self.assertFalse(x.get("tentative") or x.get("cancelled"))
                self.assertEqual(it["title"], "Grapevine Area Chairs Service Meeting")
                # held in English, said in the Spanish title as the site's other Grapevine events do
                self.assertEqual(x["own_i18n"]["title"]["es"],
                                 "Reunión de servicio de coordinadores de Grapevine de Área (en inglés)")
                self.assertEqual(it["lang"], "en")
                self.assertEqual(it["tags"], ["grapevine", "area-chairs"])
                # a service meeting (its page: "Service meeting", no Bingo cards to print for a Zoom call)
                self.assertEqual(x["type"], "service-meeting")
                self.assertNotRegex(raw, r"(?i)la vi[nñ]a chairs|coordinadores de (?:grapevine y )?la vi[nñ]a")

    def test_the_text_in_both_languages(self):
        for f, it in zip(FILES, self.items):
            texts = {"en": it["extra"]["body_md"], "es": it["extra"]["own_i18n"]["body_md"]["es"]}
            with self.subTest(file=f.name):
                for lang, want in (("en", EN_TEXT), ("es", ES_TEXT)):
                    paras = tuple(p.strip() for p in texts[lang].split("\n\n") if p.strip())
                    self.assertEqual(paras, want, lang)
                # the calendars keep the first 400 characters of the text: all of it, the address in it
                for teaser in (it["summary"], it["extra"]["own_i18n"]["summary"]["es"]):
                    self.assertLessEqual(len(teaser), 400)
                    self.assertIn("grapevine@neta65.org", teaser)
                    self.assertTrue(teaser.endswith("Zoom link.") or teaser.endswith("enlace de Zoom."), teaser)


class TheirPages(unittest.TestCase):
    """The four files through a build (their data as build_data makes it), at NOW."""

    pages: dict = {}

    def setUp(self):
        _need_files(self)
        if not TheirPages.pages:
            items = [site_item(A.parse_event(f, CHI)) for f in FILES]
            TheirPages.pages = build(self, items, KEEP)

    def test_the_first_ones_page(self):
        """The page of the first meeting whose file is left (the January 13 one until its file goes — the Status page
        offers it from about April 14, 2027 —, then May 12's, August 11's, November 10's): read whole, with its own
        day and Central time's name on that day (SAID)."""
        slug = FILES[0].stem
        en_day, es_day, zone = SAID[FILES[0].name[:10]]
        for pre, lang in (("", "en"), ("/es", "es")):
            page = TheirPages.pages[f"{pre}/events/{slug}/"]
            with self.subTest(lang=lang):
                h1 = plain(re.search(r"<h1\b.*?</h1>", page, re.S).group(0))
                self.assertEqual(h1, f"Grapevine Area Chairs Service Meeting, {en_day}" if lang == "en"
                                 else f"Reunión de servicio de coordinadores de Grapevine de Área (en inglés), {es_day}")
                top = plain(hero(page)).replace(" ", " ").replace(" ", " ")
                self.assertIn(f"Wednesday · 3:00 – 4:00 PM {zone}" if lang == "en" else f"Miércoles · 3:00–4:00 p. m. {zone}", top)
                self.assertIn("Ask by e-mail for the Zoom link" if lang == "en" else "Pedir por correo el enlace de Zoom", top)
                ask = re.search(r'href="(mailto:[^"]+)" data-ev-ask', page).group(1)
                self.assertTrue(ask.startswith("mailto:grapevine@neta65.org?subject="), ask)
                self.assertEqual(subject(html.unescape(ask)),
                                 f"Zoom link request: Grapevine Area Chairs Service Meeting — Wednesday, {en_day}"
                                 if lang == "en" else "Solicitud del enlace de Zoom: Reunión de servicio de coordinadores de "
                                 f"Grapevine de Área (en inglés) — miércoles, {es_day}")
                main = main_of(page)
                text = plain(main)
                self.assertIn("Online on Zoom" if lang == "en" else "En línea por Zoom", text)
                self.assertIn((EN_TEXT if lang == "en" else ES_TEXT)[1], text.replace(WJ, ""), "the four time zones")
                # each range in one piece (TimesNeverSplit): "4–5 PM Eastern", "1–2 p. m. hora del Pacífico", glued (GLUED)
                self.assertIn(GLUED[lang], main)
                # the address: a link in the text, and (round 54's review) as words under the Details' "Ask by e-mail"
                # button — once there, with no "Questions" row repeating it (four e-mail links to one address until then)
                self.assertEqual(main.count('href="mailto:grapevine@neta65.org"'), 1, "the text's own link")
                self.assertEqual(main.count('<span class="evp-fact-mail" translate="no">grapevine@<wbr>neta65.org</span>'), 1)
                self.assertEqual(len(re.findall(r'href="mailto:grapevine@neta65\.org[?"]', main)), 3, "the hero's request, the Details' and the text's")
                self.assertIn("AA Grapevine", text, "organized by AA Grapevine")
                # its kind: a service meeting — in the hero (its eyebrow), the lede and its Details' "What"; (round 54)
                # the lede is ONE sentence on what it is and who organizes it — where it is held is its Details'
                self.assertIn("Service meeting" if lang == "en" else "Reunión de servicio", top)
                lede = plain(re.search(r'<p class="evp-lede">(.*?)</p>', main, re.S).group(1))
                # (round 54's review: its Spanish title names its language — "(en inglés)" —, which the sentence leaves
                # out of the title and says itself: "Es en inglés."; the English title names none, and none is guessed)
                self.assertEqual(lede, "Grapevine Area Chairs Service Meeting is an AA service meeting. It is organized by AA Grapevine."
                                 if lang == "en" else "Reunión de servicio de coordinadores de Grapevine de Área es una reunión de "
                                 "servicio de AA. Es en inglés. Organiza: AA Grapevine.")
                facts = main[main.index('aria-labelledby="evp-facts-h"'):]
                facts = facts[:facts.index("</section>")]
                self.assertEqual([plain(d) for d in re.findall(r"<dt>(.*?)</dt>", facts)],
                                 ["What", "When", "Where", "Join online", "Language", "Organized by"] if lang == "en"
                                 else ["Qué", "Cuándo", "Dónde", "Cómo entrar", "Idioma", "Organiza"])
                self.assertEqual(plain(re.search(r"<dt>(?:What|Qué)</dt>\s*<dd>(.*?)</dd>", facts, re.S).group(1)),
                                 "Service meeting" if lang == "en" else "Reunión de servicio")
                self.assertEqual(plain(re.search(r"<dt>(?:Where|Dónde)</dt>\s*<dd>(.*?)</dd>", facts, re.S).group(1)),
                                 "Online on Zoom" if lang == "en" else "En línea por Zoom")
                self.assertEqual(page.count("data-ev-ask"), 2, "the request for the link: the hero's button and the Details' row")
                # no Bingo cards to print and bring — and no "Useful links" at all: a service meeting has no row of its own
                self.assertNotIn('aria-labelledby="evp-prep-h"', main)
                self.assertNotIn("data-evp-bingo", page)
                self.assertNotIn("/games/bingo/", main)
                for never in ("Bingo", "llévalas", "bring them"):
                    self.assertNotIn(never, text)
                for never in ("to be announced", "por anunciarse", "Directions", "Cómo llegar"):
                    self.assertNotIn(never, text)
                self.assertNotIn('"@type":"Event"', page.replace(" ", ""))

    def test_the_cards_and_their_filters(self):
        for pre, lang in (("", "en"), ("/es", "es")):
            page = TheirPages.pages[f"{pre}/events/"]
            for f in FILES:
                c = card(page, f.stem)
                with self.subTest(lang=lang, file=f.name):
                    start = c[:c.index(">")]
                    self.assertIn('data-group="calendar"', start)
                    # (round 50, the owner: and "Online" — every event one can join online)
                    self.assertIn('data-kind="other calendar online"', start, "the Grapevine & La Viña calendars' chip")
                    self.assertIn('data-mode="online"', start)
                    self.assertIn('data-lang="en"', start)
                    self.assertIn("ev-tone-gv", c)
                    self.assertIn("data-ev-ask", c)
                    self.assertIn("Online on Zoom" if lang == "en" else "En línea por Zoom", plain(c))
                    self.assertIn(GLUED[lang], c, "the card's lines: the four zones, each range in one piece")

    def test_the_calendar_feed(self):
        for pre, lang in (("", "en"), ("/es", "es")):
            evs = vevents(TheirPages.pages[f"{pre}/events.ics"])
            for f in FILES:
                e = evs[f"ev-manual-{f.stem}{'-es' if lang == 'es' else ''}@neta65-gvlv"]
                with self.subTest(lang=lang, file=f.name):
                    day = f.name[:10]
                    self.assertEqual(e["DTSTART"], UTC_START[day])
                    self.assertEqual(int(e["DTEND"][9:11]), int(UTC_START[day][9:11]) + 1)
                    self.assertEqual(e["SUMMARY"], "Grapevine Area Chairs Service Meeting" if lang == "en"
                                     else "Reunión de servicio de coordinadores de Grapevine de Área (en inglés)")
                    self.assertEqual(e["LOCATION"], "Online on Zoom" if lang == "en" else "En línea por Zoom")
                    self.assertIn("Ask by e-mail for the Zoom link: grapevine@neta65.org" if lang == "en"
                                  else "Pedir por correo el enlace de Zoom: grapevine@neta65.org", e["DESCRIPTION"])
                    self.assertEqual(e["STATUS"], "CONFIRMED")
                    self.assertNotIn("zoom.us", e["DESCRIPTION"])

    def test_whats_new_says_whose_they_are(self):
        """What's New lists each as AA Grapevine's, as its card and its page do ("Grapevine", "Organized by AA
        Grapevine") — not "NETA 65", the badge of the committee's own files (round 46's final review, RV-REAL-1)."""
        for pre, lang in (("", "en"), ("/es", "es")):
            page = TheirPages.pages[f"{pre}/whats-new/"]
            entries = [m.group(0) for m in re.finditer(r'<li class="cm-entry.*?</li>', page, re.S)
                       if any(f"/events/{f.stem}/" in m.group(0) for f in FILES)]
            with self.subTest(lang=lang):
                self.assertEqual(len(entries), len(FILES))
                for e in entries:
                    badge = re.search(r'<span class="(badge-[a-z]+)">(.*?)</span>', e, re.S)
                    self.assertEqual((badge.group(1), plain(badge.group(2))), ("badge-gv", "Grapevine"))
                    self.assertNotIn("NETA 65", plain(e))

    def test_the_status_page_lists_none_of_them(self):
        for pre in ("", "/es"):
            page = TheirPages.pages[f"{pre}/status/"]
            for f in FILES:
                self.assertNotIn(f.stem, page)


if __name__ == "__main__":
    unittest.main()
