"""Round 44 (December 2026): the Area's three GSR/DCM orientations of January 2027, as the owner confirmed them on
December 4, 2026 with the Area's agenda ("Panel 77 GSR's DCM's Orientations", a Word document on the Area secretary's
Drive) and the owner's picture in the Drive's flyers folder ("GSR DCM Orientations.png"):
content/events/2027-01-17-neta65-gsr-dcm-orientation-central.md, …-01-24-…-west.md, …-01-31-…-east.md.

    TheFiles      what the three files say: 1:00 to 5:30 PM Central (the site said 1 to 6 PM until then), hybrid — the
                  place and the same Zoom meeting for the three (its link, its meeting ID) —, held in both languages,
                  confirmed, the owner's picture as their flyer; their text and its Spanish (summary_es) say how to
                  come, give the meeting ID and the passcode in a paragraph of their own, and link the agenda as
                  "Agenda" / "Agenda (programa)", saying it is a Word document ("(a Word document)." / ", en un
                  documento de Word."). The calendars keep the first 400 characters of the text
                  (scripts/sync/announcements.py truncate): the English is whole there, and in both languages the
                  meeting ID and the passcode come before the cut.
    ThroughTheSite  the files as the sync reads them (announcements.parse_event), the way the build reads the events'
                  data (build_data's i18n, as data/site/events.json holds it), through the site's own code at a fixed
                  clock: how to join (the Zoom link, the meeting ID, the passcode) is on the page — the ID and passcode
                  kept out of what search engines quote (data-nosnippet) — and in the calendar text, never in the
                  machine copies (the Event's structured data, the page's description); the agenda is a link on the
                  page and a line of its own in the calendar text ("Agenda: https://…", final review); once the day
                  is over, no way to join (nor the agenda) is left in the calendar text. The /events/ card's
                  three lines never show half the meeting ID or passcode (cmCardExcerpt, round 44 review).

These judge the committee's files (content/events), so the gate leaves them out (scripts/ops/gate_tests.py
CONTENT_TESTS). They are checks of the three TOGETHER: once any of the three files is gone — the Status page offers a
file for deletion once its event ended more than 90 days ago, Central's first — or one is cancelled (round 55), they
are skipped.

No passcode is typed here (until round 54's fourth review it was, in eight places, and a passcode changed as
content/events/README.md says turned 18 checks red). Each is read from the files: what the page and the calendars
carry is made of the text, so it is the passcode the TEXT says (JOIN); what no machine copy may carry is that one and
the one the file's own `passcode:` line gives (extra.passcode, round 54). That the line and the text say the same is
asked in one place — tests/test_r54_passcode.py TheFiles, which names the file —, not again here.
That the THREE files say one passcode — they are one Zoom meeting — is asked here (TheFiles, the hybrid check: round
54's fifth review — with no passcode typed, a file that said another one in its line and in both texts passed
everything): by a count, which prints no passcode, over the files that agree with themselves — a file whose line and
text disagree fails that one place and not this one too, so every slip turns ONE check red.
The welcome deck's slide about the three: tests/test_presentations_welcome_visit_prep_recording.py TheFacts.
"""
from __future__ import annotations

import re
import sys
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from nodejs import run_js  # noqa: E402
from scripts.sync.announcements import parse_event, read_front_matter  # noqa: E402
from scripts.sync.events_external import platform_of  # noqa: E402
from scripts.sync.weekly_open import PASS_CHARS  # noqa: E402
from test_content_events import still_on  # noqa: E402

CHI = ZoneInfo("America/Chicago")
FILES = [f for f in sorted((ROOT / "content" / "events").glob("2027-01-*-neta65-gsr-dcm-orientation-*.md")) if still_on(f)]
AGENDA = re.compile(r"\[(Agenda(?: \(programa\))?)\]\((https://docs\.google\.com/document/d/[\w-]+/edit)\)")
# how to join: the values the pages must keep out of every machine copy — and each event's passcodes (_passcodes)
JOIN_VALUES = ("85886119524", "858 8611 9524", "zoom.us", "pwd=")
# the passcode in the text (after its word, in either language)
PASSCODE = re.compile(r"(?:passcode|c[oó]digo de acceso)\s+(\w+)", re.I)
# the paragraph that says how to join, whole: the meeting ID, then the passcode — any run of Zoom's alphabet
# (scripts/sync/weekly_open.py PASS_CHARS), whatever the passcode is on the day
JOIN = {"en": re.compile(rf"Meeting ID 858 8611 9524, passcode ([{PASS_CHARS}]+?)\."),
        "es": re.compile(rf"ID de reunión 858 8611 9524, código de acceso ([{PASS_CHARS}]+?)\.")}


def _need_files(case: unittest.TestCase) -> None:
    if len(FILES) < 3:
        case.skipTest(f"{3 - len(FILES)} of the three GSR/DCM orientation files of January 2027 gone (the Status page "
                      "offers a file for deletion once its event ended more than 90 days ago) or cancelled: these "
                      "checks are of the three together")


def _passcodes(text: str, lang: str, extra: dict) -> tuple[str | None, tuple[str, ...]]:
    """(the passcode an orientation's text says in a language — None when its join paragraph is not there —, every
    passcode of the event: that one and the one its file's `passcode:` line gives). Read from the file, never typed."""
    m = JOIN[lang].search(text or "")
    said = m.group(1) if m else None
    return said, tuple(dict.fromkeys(c for c in (said, extra.get("passcode")) if c))


def _items() -> list[dict]:
    """The three events as the sync reads them (data/raw/manual_events.json's items)."""
    return [parse_event(f, CHI) for f in FILES]


def _site_item(raw: dict) -> dict:
    """An event of data/site/events.json as build_data makes it of the sync's item: each text in both languages
    (`i18n`) — the file's own in its language, the author's own Spanish (summary_es) in the other —, and the platform
    of its online link (build_data: platform_of, "Zoom")."""
    own = raw["extra"].get("own_i18n") or {}
    lang = raw["lang"]
    other = "es" if lang == "en" else "en"
    texts = {"title": raw["title"], "summary": raw["summary"], "body_md": raw["extra"]["body_md"]}
    i18n = {k: {lang: v, **({other: own[k][other]} if other in own.get(k, {}) else {})} for k, v in texts.items()}
    extra = {**raw["extra"], "past": False, "platform": platform_of(raw["extra"].get("online_url"))}
    return {**raw, "extra": extra, "i18n": i18n, "machine": [], "is_new": False}


class TheFiles(unittest.TestCase):
    """The three files: their facts, and their text in both languages."""

    def setUp(self):
        _need_files(self)
        self.items = _items()

    def test_three_sundays_one_to_five_thirty(self):
        self.assertEqual([f.name.split("-orientation-")[1] for f in FILES], ["central.md", "west.md", "east.md"])
        for f, it in zip(FILES, self.items):
            x = it["extra"]
            start = datetime.fromisoformat(x["start"].replace("Z", "+00:00")).astimezone(CHI)
            end = datetime.fromisoformat(x["end"].replace("Z", "+00:00")).astimezone(CHI)
            with self.subTest(file=f.name):
                self.assertEqual((start.year, start.month, start.strftime("%A")), (2027, 1, "Sunday"))
                self.assertEqual((start.strftime("%H:%M"), end.strftime("%H:%M")), ("13:00", "17:30"))
                self.assertEqual(start.date(), end.date())
                self.assertFalse(x["all_day"])
                self.assertTrue(x.get("confirmed"), "the Area's agenda and the owner's picture confirm it")
                self.assertNotIn("tentative", x)
                # held in both languages (bilingual, with Spanish interpretation): the /events/ filter and quick facts
                self.assertEqual(x.get("language"), "both")
                self.assertEqual(it["tags"], ["neta65", "gsr-dcm-orientation", "panel-77"])
                # a place with a street (search engines get the Event) …
                self.assertRegex(x["location"], r"^[^,]+ Group, \d+ [^,]+, .*TX \d{5}$")
                self.assertIn(x["city"], ("Lewisville", "Eastland", "Tyler"))

    def test_hybrid_one_zoom_meeting_and_one_picture(self):
        # … and the same Zoom meeting for the three: its link (with its passcode) and its meeting ID
        links = {it["extra"]["online_url"] for it in self.items}
        ids = {it["extra"].get("meeting_id") for it in self.items}
        flyers = {it["extra"]["flyer_url"] for it in self.items}
        self.assertEqual(len(links), 1)
        self.assertRegex(links.pop(), r"^https://us02web\.zoom\.us/j/85886119524\?pwd=\S+$")
        self.assertEqual(ids, {"858 8611 9524"})
        # … and ONE passcode, as it is one meeting. Each file's own: what its line, its English text and its Spanish
        # text say — one passcode when the file agrees with itself (when it does not, tests/test_r54_passcode.py
        # TheFiles names it: it is left out here, so that slip fails one check, not two). The files that agree with
        # themselves say the same one. No passcode is typed, and the failure prints a count.
        own = [{it["extra"].get("passcode"), _passcodes(it["extra"]["body_md"], "en", {})[0],
                _passcodes(it["extra"]["own_i18n"]["body_md"]["es"], "es", {})[0]} for it in self.items]
        agreed = {next(iter(codes)) for codes in own if len(codes) == 1}
        self.assertLessEqual(len(agreed), 1,
                             "the three orientations are ONE Zoom meeting, and their files say this many passcodes: when "
                             "the passcode changes, change it in all three files — in each one's `passcode:` line and in "
                             'its sentence in English and in Spanish (content/events/README.md, "Online events")')
        # the owner's picture of the three (Drive flyers/, a name without a date: content/events/README.md "The flyer")
        self.assertEqual(len(flyers), 1)
        self.assertRegex(flyers.pop(), r"^https://drive\.google\.com/file/d/[\w-]{20,}/view$")

    def test_the_text_in_both_languages(self):
        for f, it in zip(FILES, self.items):
            meta, _body = read_front_matter(f)
            texts = {"en": it["extra"]["body_md"], "es": it["extra"]["own_i18n"]["body_md"]["es"]}
            # summary_es is the whole Spanish text, its paragraphs kept (written as a block: `summary_es: |`)
            self.assertIn("\n\n", meta["summary_es"])
            for lang, text in texts.items():
                paras = [p.strip() for p in text.split("\n\n") if p.strip()]
                with self.subTest(file=f.name, lang=lang):
                    # what it is, and how to come: in person or on Zoom, Zoom open from 12:45 PM for fellowship
                    self.assertRegex(paras[0], r"Representatives \(GSRs\) and District Committee Members \(DCMs\)"
                                     if lang == "en" else r"Representantes de Servicios Generales \(RSG\) y Miembros "
                                     r"del Comité de Distrito \(MCD\)")
                    self.assertRegex(paras[0], r"Come in person .+ or join on Zoom, which opens at 12:45 PM for "
                                     r"fellowship\." if lang == "en" else r"Ven en persona .+ o únete por Zoom, que abre "
                                     r"a las 12:45 p\. m\. para el compañerismo\.")
                    self.assertIn(it["extra"]["city"], paras[0])
                    # the meeting ID and the passcode: a paragraph of their own (README "Online events": search
                    # engines never get that sentence — so it must say nothing else)
                    code = [p for p in paras if PASSCODE.search(p)]
                    self.assertEqual(len(code), 1, code)
                    self.assertIsNotNone(JOIN[lang].fullmatch(code[0]),
                                         'the paragraph is "Meeting ID 858 8611 9524, passcode ….", in Spanish "ID de reunión '
                                         f'858 8611 9524, código de acceso ….", and nothing else: {code[0]}')
                    self.assertTrue(all("858 8611 9524" not in p for p in paras if p not in code))
                    # bilingual, and every NETA 65 AA member welcome
                    self.assertIn("Bilingual, with Spanish interpretation." if lang == "en"
                                  else "Bilingüe, con interpretación al español.", text)
                    self.assertIn("All NETA 65 AA members are welcome." if lang == "en"
                                  else "Todos los miembros de AA de NETA 65 son bienvenidos.", text)
                    # the agenda: a link of its own, the last paragraph, that says it is a Word document
                    m = AGENDA.match(paras[-1])
                    self.assertIsNotNone(m, paras[-1])
                    self.assertEqual(m.group(1), "Agenda" if lang == "en" else "Agenda (programa)")
                    self.assertEqual(paras[-1][m.end():], " (a Word document)." if lang == "en"
                                     else ", en un documento de Word.")
                    self.assertEqual(len(AGENDA.findall(text)), 1)
            # the same agenda in both languages (and the same passcode: tests/test_r54_passcode.py TheFiles holds both
            # texts to the file's `passcode:` line)
            self.assertEqual(len({AGENDA.search(t).group(2) for t in texts.values()}), 1)

    def test_the_calendars_text(self):
        # the calendars keep the text's first 400 characters (the sync's teaser): the English whole; in both languages
        # the meeting ID and the passcode before the cut, never cut in two
        for f, it in zip(FILES, self.items):
            teasers = {"en": it["summary"], "es": it["extra"]["own_i18n"]["summary"]["es"]}
            texts = {"en": it["extra"]["body_md"], "es": it["extra"]["own_i18n"]["body_md"]["es"]}
            for lang, teaser in teasers.items():
                with self.subTest(file=f.name, lang=lang):
                    self.assertLessEqual(len(teaser), 401)
                    join = JOIN[lang].search(texts[lang])
                    self.assertIsNotNone(join, "the text's paragraph with the meeting ID and the passcode")
                    self.assertIn(join.group(0), teaser)
                    # (a link's words only: the page links it, and the calendars give it a line of its own —
                    # ThroughTheSite)
                    self.assertNotIn("docs.google.com", teaser)
            self.assertTrue(teasers["en"].endswith("Agenda (a Word document)."), teasers["en"][-80:])


# The site's own code on the three events (eleventy/filters/committee.js), at a fixed clock: before them, and after
SITE_JS = r"""
const C = await imp("eleventy/filters/committee.js");
const site = (await imp("src/_data/site.js")).default();
const esc = (x) => String(x).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;")
  .replace(/'/g, "&#39;");                  // (Nunjucks' `escape`)
const res = {};
for (const lang of ["en", "es"]) {
  const evs = filters.cmEvents(input.items, site, lang).filter((e) => input.anchors.includes(e.anchor));
  res[lang] = evs.map((e) => {
    const at = site.url + C.eventPagePath(e, lang);
    return {
      anchor: e.anchor, past: !!e.past, online: e.online || "", meetingId: e.meetingId, location: e.location,
      timeLabel: e.timeLabel, cal: e.calDescription, summary: e.summary,
      body: filters.cmNoSnippet(filters.md(e.body, { h: 2, lang, name: e.title })),
      // the /events/ card's three lines (events.njk: `ev.summary | cmCardExcerpt(280) | escape | cmNoSnippet`)
      card: filters.cmNoSnippet(esc(filters.cmCardExcerpt(e.summary, 280))),
      leaf: C.eventLeaf(e, site),
      ld: e.past ? null : filters.cmEventPageLd(e, site, lang, at),
      meta: C.eventPageMeta(e, site, lang),
    };
  });
}
out(res);
"""


class ThroughTheSite(unittest.TestCase):
    """The three files through the site's code: the page, the calendars and the machine copies."""

    res: dict = {}
    after: dict = {}
    passcodes: dict = {}                # (language, anchor) → _passcodes of that event's text in that language

    def setUp(self):
        _need_files(self)
        if not ThroughTheSite.res:
            items = [_site_item(it) for it in _items()]
            ThroughTheSite.passcodes = {(lang, it["extra"]["slug"]): _passcodes(it["i18n"]["body_md"][lang], lang, it["extra"])
                                        for it in items for lang in ("en", "es")}
            data = {"items": items, "anchors": [it["extra"]["slug"] for it in items]}
            ThroughTheSite.res = run_js(self, SITE_JS, data=data, now="2026-12-05T15:00:00Z")
            ThroughTheSite.after = run_js(self, SITE_JS, data=data, now="2027-02-01T15:00:00Z")

    def test_before_the_day(self):
        for lang, evs in ThroughTheSite.res.items():
            self.assertEqual(len(evs), 3, lang)
            for e in evs:
                said, every = ThroughTheSite.passcodes[(lang, e["anchor"])]
                with self.subTest(lang=lang, event=e["anchor"]):
                    self.assertFalse(e["past"])
                    self.assertTrue(said, "its text says the passcode (TheFiles.test_the_text_in_both_languages)")
                    self.assertEqual(re.sub(r"\s", " ", e["timeLabel"]), "1:00 – 5:30 PM CST" if lang == "en"
                                     else "1:00–5:30 p. m. CST")
                    # the page: the place and how to join; the meeting ID and the passcode never quoted by search
                    # engines (data-nosnippet), the agenda a link
                    self.assertRegex(e["online"], r"^https://us02web\.zoom\.us/j/85886119524\?pwd=")
                    self.assertEqual(e["meetingId"], "858 8611 9524")
                    self.assertIn("<span data-nosnippet>858 8611 9524</span>", e["body"])
                    self.assertIn(f"<span data-nosnippet>{said}</span>", e["body"])
                    self.assertRegex(e["body"], r'<a href="https://docs\.google\.com/document/d/[\w-]+/edit">'
                                     + (r"Agenda</a> \(a Word document\)" if lang == "en"
                                        else r"Agenda \(programa\)</a>, en un documento de Word\."))
                    # the calendars: the text with the passcode, the Zoom link and the meeting ID, the page's address
                    self.assertIn(said, e["cal"])
                    self.assertRegex(e["cal"], r"\n(?:Online on Zoom|En línea por Zoom): https://us02web\.zoom\.us/j/")
                    self.assertRegex(e["cal"], r"\n(?:Meeting ID|ID de reunión): 858 8611 9524\n")
                    self.assertRegex(e["cal"], r"/events/" + re.escape(e["anchor"]) + r"/$")
                    # … and the agenda's link, a line of its own (the text's plain words keep only "Agenda": final
                    # review) — the Zoom link once
                    self.assertRegex(e["cal"], r"\n" + (r"Agenda" if lang == "en" else r"Agenda \(programa\)")
                                     + r": https://docs\.google\.com/document/d/[\w-]+/edit\n")
                    self.assertEqual(e["cal"].count("zoom.us"), 1)
                    # the /events/ card: the start of the text, never half a meeting ID or passcode (its English
                    # cut fell inside the ID: "Meeting ID 858 8611…" — round 44 review); a value it shows is whole,
                    # inside data-nosnippet
                    first = re.split(r"(?<=\.) ", e["summary"])[0]
                    self.assertTrue(e["card"].replace("&#39;", "'").startswith(first), e["card"])
                    bare = re.sub(r"<span data-nosnippet>[^<]*</span>", "", e["card"])
                    for part in ("858", "8611", "9524", said):
                        self.assertNotIn(part, bare, e["card"])
                    # the machine copies: an Event at the place (in person or online), never how to join
                    self.assertTrue(e["leaf"])
                    ld = e["ld"]
                    self.assertEqual(ld["eventAttendanceMode"], "https://schema.org/MixedEventAttendanceMode")
                    self.assertEqual((ld["startDate"][11:], ld["endDate"][11:]), ("13:00:00-06:00", "17:30:00-06:00"))
                    self.assertEqual(ld["location"]["address"]["addressLocality"], e["location"].split(", ")[-2])
                    copies = {"ld": ld, "meta": e["meta"]}
                    for name, copy in copies.items():
                        text = str(copy)
                        for value in JOIN_VALUES + every + ("docs.google.com",):
                            self.assertNotIn(value, text, name)
                    # … but what it is and how to come (in person or on Zoom) are there
                    self.assertIn("Come in person" if lang == "en" else "Ven en persona", ld["description"])
                    self.assertIn("12:45", ld["description"])

    def test_after_the_day(self):
        for lang, evs in ThroughTheSite.after.items():
            self.assertEqual(len(evs), 3, lang)
            for e in evs:
                _said, every = ThroughTheSite.passcodes[(lang, e["anchor"])]
                with self.subTest(lang=lang, event=e["anchor"]):
                    self.assertTrue(e["past"])
                    self.assertFalse(e["leaf"])
                    # the calendars keep it 90 days, with its place, but no way to join any more
                    self.assertTrue(every, "a passcode to look for: the text's or the line's")
                    for value in JOIN_VALUES + every + ("docs.google.com",):
                        self.assertNotIn(value, e["cal"])
                    self.assertIn("Lewisville" if "central" in e["anchor"] else "Eastland" if "west" in e["anchor"]
                                  else "Tyler", e["cal"])


if __name__ == "__main__":
    unittest.main()
