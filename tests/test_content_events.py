"""Every real event file in content/events/ — the content checker the Code check runs (.github/workflows/check.yml
runs on every change to content/**):

  * `start:` / `end:` are whole dates with their year (one without it would land in THIS year — maybe already past —
    and is left out of the site: scripts/sync/announcements.py as_when)
  * a time written with its UTC offset uses Central time's offset on that day (-05:00 from the second Sunday of
    March to the first Sunday of November, -06:00 the rest of the year)
  * the end comes after the start (on or after the start's day for a date-only event) — since round 39 the daily
    update refuses the same ends itself (announcements.event_end), and reads a time range in `start:`
  * since round 35: an `organizer:` / `organizer_url:` the site can use (a committee's or group's name, no address in
    it; an https:// page) — else the line would be left out and listed on /status/ (announcements.event_organizer)

A file that fails shows its name and what to change. The daily update would leave such a file out (or show it at
another time) and list it on /status/; this check says so the moment the file is saved.
Run:  python -m unittest tests.test_content_events -v   (CI: python -m unittest discover -s tests)
"""
from __future__ import annotations

import re
import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.sync import announcements as A  # noqa: E402

CHI = ZoneInfo("America/Chicago")
FOLDER = ROOT / "content" / "events"
YEAR = re.compile(r"(?<!\d)20\d\d(?!\d)")


def central_day(v: str) -> str:
    """'2027-03-19' → itself; '2027-03-20T00:00:00Z' → its day in Central time ('2027-03-19')."""
    return v if len(v) == 10 else datetime.fromisoformat(v.replace("Z", "+00:00")).astimezone(CHI).date().isoformat()


def still_on(path: Path) -> bool:
    """Is the event of this file still to be held (round 55: no `cancelled: true`)? tests/test_r44_events.py and
    tests/test_r46_events.py hold their files to the owner's words for an event people can go to; a cancelled one is a
    notice. (A file whose header cannot be read counts as on: `problems` names the mistake.)"""
    try:
        return not A.event_cancelled(A.read_front_matter(path)[0])
    except ValueError:
        return True


def problems(path: Path) -> list[str]:
    """What is wrong with the dates of one event file (empty: nothing) — read exactly as the daily update reads it
    (announcements.parse_event), plus the checks it only reports."""
    try:
        meta, _body = A.read_front_matter(path)
        item = A.parse_event(path, CHI)          # no year, a time alone, an end before the start: ValueError
    except ValueError as e:
        return [str(e)]
    ex = item["extra"]
    out = list(ex.get("date_notes") or [])       # a UTC offset that is not Central time's; "05/10/2027"
    if ex.get("organizer_problem"):              # an organizer: / organizer_url: that would be left out (round 35)
        out.append(ex["organizer_problem"])
    written = {k: meta.get(k) for k in ("start", "date", "end") if meta.get(k) not in (None, "")}
    for key, v in written.items():               # (as_when refuses these too; said here in so many words)
        clock_end = key == "end" and not isinstance(v, (date, datetime)) and A.parse_hhmm(v, (-1, -1)) != (-1, -1)
        if not isinstance(v, (date, datetime)) and not clock_end and not YEAR.search(str(v)):
            out.append(f"{key}: {v} — write the whole date with its year (2027-03-14 or 2027-03-14T19:00:00-05:00)")
        if isinstance(v, datetime) and v.tzinfo and v.utcoffset() != v.astimezone(CHI).utcoffset() \
                and not any(n.startswith(f"{key}: ") for n in out):
            out.append(f"{key}: {v.isoformat()} — use Central time's UTC offset on that day")
    start, end = ex.get("start"), ex.get("end")
    if start and end:
        shown = [v.isoformat() if isinstance(v, (date, datetime)) else str(v)
                 for v in (written.get("start", written.get("date", start)), written.get("end", end))]
        if len(start) > 10 and len(end) > 10 and not end > start:
            out.append(f"end: {shown[1]} is not after start: {shown[0]}")
        elif central_day(end) < central_day(start):
            out.append(f"end: {shown[1]} is before start: {shown[0]}")
    return out


class ContentEvents(unittest.TestCase):
    def test_every_event_file(self):
        files = A.content_files(FOLDER)
        self.assertTrue(files, "content/events/ holds no event files")
        found = {f"content/events/{p.name}": problems(p) for p in files}
        bad = {name: msgs for name, msgs in found.items() if msgs}
        self.assertEqual(bad, {}, "fix these content/events files (content/events/README.md shows how):\n" + "\n".join(
            f"  {name}: {msg}" for name, msgs in bad.items() for msg in msgs))


class TheCheckItself(unittest.TestCase):
    """The checker catches what it is for (files written to a temporary folder)."""

    def check(self, head: str) -> list[str]:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "event.md"
            p.write_text(f"---\ntitle: X\n{head}---\nAn event.\n", encoding="utf-8")
            return problems(p)

    def test_good_files(self):
        self.assertEqual(self.check("start: 2027-03-19\nend: 2027-03-21\n"), [])
        self.assertEqual(self.check("start: 2027-01-10T19:00:00-06:00\nend: 2027-01-10T21:00:00-06:00\n"), [])
        self.assertEqual(self.check('start: 2026-11-07T19:00:00-06:00\nend: "21:00"\n'), [])
        self.assertEqual(self.check("start: 2027-06-10T19:00:00-05:00\n"), [])

    def test_a_year_left_out(self):
        self.assertEqual(len(self.check("start: January 10\n")), 1)
        self.assertIn("has no year", self.check("start: January 10\n")[0])
        self.assertIn("has no year", self.check("start: 2027-01-10\nend: 12 de enero\n")[0])
        self.assertIn("is a time of day without its date", self.check("start: 19:00\n")[0])

    def test_a_day_left_out(self):
        # English and Spanish alike (review of round 7: "marzo de 2027" became March 1); a Spanish 1st is a day
        for head in ("start: March 2027\n", "start: marzo de 2027\nlang: es\n", "start: Enero de 2027\n",
                     "start: marzo del 2027 a las 7 pm\nlang: es\n"):
            with self.subTest(head=head):
                msgs = self.check(head)
                self.assertEqual(len(msgs), 1, msgs)
                self.assertIn("has no day", msgs[0])
        self.assertEqual(self.check("start: 1° de marzo de 2027\nlang: es\n"), [])
        self.assertEqual(self.check("start: primero de marzo de 2027\nlang: es\n"), [])

    def test_an_offset_that_is_not_centrals(self):
        msgs = self.check("start: 2027-01-10T19:00:00-05:00\nend: 2027-01-10T21:00:00-06:00\n")
        self.assertEqual(len(msgs), 1)
        self.assertTrue(msgs[0].startswith("start: 2027-01-10T19:00:00-05:00 — -05:00 is not Central time's UTC "
                                           "offset on 2027-01-10 (-06:00)"), msgs)

    def test_an_organizer_the_site_cannot_use(self):
        self.assertEqual(self.check('start: 2027-03-19\norganizer: "District 87 La Viña Committee"\n'
                                    'organizer_url: "https://example.org/d87/"\n'), [])
        msgs = self.check('start: 2027-03-19\norganizer: "District 87 La Viña Committee"\norganizer_url: "http://example.org/"\n')
        self.assertEqual(len(msgs), 1)
        self.assertIn("must be a web address that starts with https://", msgs[0])
        self.assertIn("holds a web or e-mail address", self.check("start: 2027-03-19\norganizer: https://example.org\n")[0])

    def test_an_end_not_after_the_start(self):
        """Since round 39 (N5-9) the daily update itself refuses these too (announcements.event_end), so the file is
        listed on /status/ with its last good version kept — the Code check says what the update says."""
        how = ("write end: like start: (e.g. 'end: 2027-03-14T21:00:00-05:00', or 'end: 2027-03-16' for the last "
               "day)")
        self.assertIn("is before the start", self.check("start: 2027-03-19\nend: 2027-03-12\n")[0])
        self.assertEqual(self.check("start: 2027-03-19T19:00:00-05:00\nend: 2027-03-19T19:00:00-05:00\n"),
                         [f"the end '2027-03-19T19:00:00-05:00' is not after the start — {how}"])
        self.assertEqual(self.check("start: 2027-03-19T19:00:00-05:00\nend: 2027-03-18\n"),
                         [f"the end '2027-03-18' is before the start — {how}"])

    def test_the_update_refuses_an_end_before_the_start_in_another_form(self):
        """(round 39, N5-9 / F-15) An end: with a time against a start: without one (or the other way round), or a timed
        end at the very moment of a timed start, passed the daily update: the event was published with an end before
        its start. The days are compared in Central time — a 7 PM start is the 15th in UTC, still the 14th here."""
        import tempfile
        for head in ("start: 2027-03-14T19:00:00-05:00\nend: 2027-03-13\n",
                     "start: 2027-03-14\nend: 2027-03-13T19:00:00-05:00\n",
                     "start: 2027-03-14T19:00:00-05:00\nend: 2027-03-14T19:00:00-05:00\n",
                     "start: 2027-03-14T19:00:00-05:00\nend: 2027-03-14T18:00:00-05:00\n",
                     "start: March 14, 2027 7 PM\nend: March 13, 2027\n",
                     "start: 14 de marzo de 2027, 7:00 p. m.\nend: 13 de marzo de 2027\nlang: es\n"):
            with self.subTest(head=head), tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp) / "event.md"
                p.write_text(f"---\ntitle: X\n{head}---\nAn event.\n", encoding="utf-8")
                with self.assertRaises(ValueError) as cm:
                    A.parse_event(p, CHI)
                self.assertRegex(str(cm.exception), r"^the end '.+' is (?:not after|before) the start — write end:")
        # an evening start and a date-only end on its day (in UTC already the next day), or the day after: fine
        for head, end in (("start: 2027-03-14T19:00:00-05:00\nend: 2027-03-14\n", "2027-03-14"),
                          ("start: 2027-03-14T19:00:00-05:00\nend: 2027-03-15\n", "2027-03-15"),
                          ("start: 2027-03-14\nend: 2027-03-14T21:00:00-05:00\n", "2027-03-15T02:00:00Z"),
                          ("start: 2027-03-14\nend: 2027-03-14\n", "2027-03-14")):
            with self.subTest(head=head):
                self.assertEqual(self.check(head), [])
                with tempfile.TemporaryDirectory() as tmp:
                    p = Path(tmp) / "event.md"
                    p.write_text(f"---\ntitle: X\n{head}---\nAn event.\n", encoding="utf-8")
                    self.assertEqual(A.parse_event(p, CHI)["extra"]["end"], end)

    def test_a_time_range_in_start(self):
        """(round 39, N5-10 / F-15) "start: March 14, 2027, 7-9 PM" became an all-day event with nothing said; written
        with colons, dateutil read "-9:00" / "-21:00" as a UTC offset (11 PM, or the next day's 11 AM). It starts at the
        range's first time (Central time), and ends at its last when end: is not written."""
        seven, nine = "2027-03-15T00:00:00Z", "2027-03-15T02:00:00Z"        # 7 and 9 PM CDT on March 14
        for text, lang in (("March 14, 2027, 7-9 PM", None), ("14 de marzo de 2027 de 7 a 9 p. m.", "es"),
                           ("Saturday, March 14, 2027 from 7 to 9 PM", None), ("March 14, 2027 7 PM - 9 PM", None),
                           ("2027-03-14 7-9 PM", None), ("March 14, 2027 7:00-9:00 PM", None),
                           ("March 14, 2027, 7:00-9:00 p.m.", None), ("March 14, 2027 19:00-21:00", None),
                           ("2027-03-14 19:00-21:00", None), ("14 de marzo de 2027, 19:00-21:00", "es"),
                           ("sábado 14 de marzo de 2027, de 7:00 a 9:00 p. m.", "es")):
            with self.subTest(text=text):
                notes: list[str] = []
                self.assertEqual(A.as_when(text, CHI, notes, lang), (seven, False))
                self.assertEqual(notes, [])
                self.assertEqual(self.check(f'start: "{text}"\n' + (f"lang: {lang}\n" if lang else "")), [])
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "event.md"
            p.write_text("---\ntitle: X\nstart: March 14, 2027, 7-9 PM\n---\nAn event.\n", encoding="utf-8")
            ex = A.parse_event(p, CHI)["extra"]
            self.assertEqual((ex["start"], ex["end"], ex["all_day"]), (seven, nine, False))
            p.write_text("---\ntitle: X\nstart: March 14, 2027, 7-9 PM\nend: March 14, 2027 10 PM\n---\nX.\n", encoding="utf-8")
            self.assertEqual(A.parse_event(p, CHI)["extra"]["end"], "2027-03-15T03:00:00Z", "end: wins")
            p.write_text("---\ntitle: X\nstart: March 14, 2027, 10 PM - 1 AM\n---\nX.\n", encoding="utf-8")
            self.assertEqual(A.parse_event(p, CHI)["extra"]["end"], "2027-03-15T06:00:00Z", "past midnight: the next day")
        # without AM or PM: all day, as before — and said
        notes = []
        self.assertEqual(A.as_when("March 14, 2027, 7-9", CHI, notes), ("2027-03-14", True))
        self.assertEqual(len(notes), 1)
        self.assertIn("has a time range without AM or PM — the event shows as all day", notes[0])
        self.assertIn("start: 2027-03-14T19:00:00-05:00", notes[0])
        # a UTC offset after a full ISO time (or Central time's own) is an offset, never a range
        for text, want in (("2027-03-14T19:00-05:00", seven), ("2027-03-14 19:00:00-05:00", seven),
                           ("2027-03-14 19:00-05:00", seven), ("2027-03-14T19:00:00Z", "2027-03-14T19:00:00Z")):
            with self.subTest(text=text):
                self.assertEqual(A.as_when(text, CHI, []), (want, False))

    def test_a_time_zone_written_after_the_range(self):
        """(round 39 review) "7-9 PM ET" is 7 to 9 PM Eastern time — 6 to 8 PM Central —, as a Drive flyer's name reads
        it; the zone was dropped and the event shown an hour late."""
        six, eight = "2027-03-14T23:00:00Z", "2027-03-15T01:00:00Z"          # 7 and 9 PM EDT = 6 and 8 PM CDT
        for text, lang, want in (("March 14, 2027 7-9 PM ET", None, (six, eight)),
                                 ("March 14, 2027, 7-9 PM Eastern Time", None, (six, eight)),
                                 ("14 de marzo de 2027 de 7 a 9 p. m. (hora del Este)", "es", (six, eight)),
                                 ("March 14, 2027 7-9 PM PT", None, ("2027-03-15T02:00:00Z", "2027-03-15T04:00:00Z")),
                                 ("14 de marzo de 2027 de 7 a 9 p. m. (hora del Pacífico)", "es",
                                  ("2027-03-15T02:00:00Z", "2027-03-15T04:00:00Z")),
                                 ("March 14, 2027 7-9 PM CT", None, ("2027-03-15T00:00:00Z", "2027-03-15T02:00:00Z"))):
            with self.subTest(text=text):
                notes: list[str] = []
                self.assertEqual(A.as_when(text, CHI, notes, lang), (want[0], False))
                self.assertEqual(notes, [])
                with tempfile.TemporaryDirectory() as tmp:
                    p = Path(tmp) / "event.md"
                    p.write_text(f'---\ntitle: X\nstart: "{text}"\n' + (f"lang: {lang}\n" if lang else "") + "---\nX.\n",
                                 encoding="utf-8")
                    ex = A.parse_event(p, CHI)["extra"]
                self.assertEqual((ex["start"], ex["end"], ex["all_day"]), (want[0], want[1], False))

    def test_a_utc_offset_is_no_range_that_ends_before_it_starts(self):
        """(round 39 review) "2027-03-14 19:00-07:00" is 7 PM at UTC-07:00 (9 PM Central, with the offset's note), as it
        was before round 39 — not 7 PM to 7 AM the next day: a time after the dash that would end the range before it
        starts, and is an offset of the Americas (-03:00 to -10:00), is that offset. A late range ("22:00-01:00") and
        one that ends after it starts ("19:00-21:00", "07:00-09:00") stay ranges."""
        for text, want, said in (("2027-03-14 19:00-07:00", "2027-03-15T02:00:00Z", "shows at 9:00 PM Central time"),
                                 ("2027-03-14 07:00-04:00", "2027-03-14T11:00:00Z", "shows at 6:00 AM Central time"),
                                 ("2027-03-14 21:30-03:30", "2027-03-15T01:00:00Z", "shows at 8:00 PM Central time")):
            with self.subTest(text=text):
                notes: list[str] = []
                self.assertEqual(A.as_when(text, CHI, notes), (want, False))
                self.assertEqual(len(notes), 1, notes)
                self.assertIn(said, notes[0])
                with tempfile.TemporaryDirectory() as tmp:
                    p = Path(tmp) / "event.md"
                    p.write_text(f'---\ntitle: X\nstart: "{text}"\n---\nX.\n', encoding="utf-8")
                    ex = A.parse_event(p, CHI)["extra"]
                self.assertEqual((ex["start"], ex["end"]), (want, None))
        for text, start, end in (("2027-03-14 22:00-01:00", "2027-03-15T03:00:00Z", "2027-03-15T06:00:00Z"),
                                 ("2027-03-14 19:00-21:00", "2027-03-15T00:00:00Z", "2027-03-15T02:00:00Z"),
                                 ("2027-03-14 07:00-09:00", "2027-03-14T12:00:00Z", "2027-03-14T14:00:00Z"),
                                 ("2027-03-14 23:00-02:00", "2027-03-15T04:00:00Z", "2027-03-15T07:00:00Z")):
            with self.subTest(text=text):
                notes = []
                self.assertEqual(A.as_when(text, CHI, notes), (start, False))
                self.assertEqual(notes, [])
                with tempfile.TemporaryDirectory() as tmp:
                    p = Path(tmp) / "event.md"
                    p.write_text(f'---\ntitle: X\nstart: "{text}"\n---\nX.\n', encoding="utf-8")
                    ex = A.parse_event(p, CHI)["extra"]
                self.assertEqual((ex["start"], ex["end"]), (start, end))


class CityAndState(unittest.TestCase):
    """(round 39, N5-11) The city and state an event's place gives (extra.city / extra.state → the events' structured
    data, addressLocality / addressRegion): a street's own two capitals right after a comma were read as the state, and
    the venue's name as the city. One reader for the content/events files and build_data (geo.city_state)."""

    def test_the_last_city_and_state_of_the_place(self):
        from scripts.sync import build_data as B
        for loc, want in (("Centro Comunitario, NE Loop 820, Fort Worth, TX 76118", ("Fort Worth", "TX")),
                          ("Hall, OK Hwy 9, Norman, OK 73071", ("Norman", "OK")),
                          ("Iglesia, 123 Main St, Dallas, TX", ("Dallas", "TX")),
                          ("Salon, 100 NW Hwy, Garland, TX 75041", ("Garland", "TX")),
                          ("Hotel, 1321 Commerce St, Dallas, TX 75201 (side door)", ("Dallas", "TX")),
                          ("Centro, Tyler, Texas 75701", ("Tyler", "TX")),
                          ("Toronto, ON", ("Toronto", "ON")), ("Zoom", (None, None)), ("", (None, None))):
            with self.subTest(loc=loc):
                self.assertEqual(A.city_state(loc), want)
                self.assertEqual(B.city_state(loc), want)
        self.assertEqual(B.city_state(None), (None, None))

    def test_an_event_file(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "event.md"
            p.write_text("---\ntitle: X\nstart: 2027-03-14\nlocation: \"Centro Comunitario, NE Loop 820, Fort Worth, TX "
                         "76118\"\n---\nAn event.\n", encoding="utf-8")
            ex = A.parse_event(p, CHI)["extra"]
        self.assertEqual((ex["city"], ex["state"]), ("Fort Worth", "TX"))


if __name__ == "__main__":
    unittest.main()
