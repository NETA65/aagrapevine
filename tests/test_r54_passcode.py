"""Round 54 (December 2026) · the join block is complete: a content/events file's `passcode:` line.

Four events to come were held on Zoom from an event file (Technology & Grapevine in PI/CPC, January 9, 2027; the Area's
three GSR/DCM orientations, January 17, 24 and 31). Their pages' Details showed the link and the meeting ID; the
passcode was only a sentence of "About this event", where the page said the meeting ID a second time. Since round 54 a
file gives it in a line of its own, `passcode: "748714"`, and Details — the ONE complete block — shows it under the
link and the meeting ID. It is shown NOWHERE else: the calendars, the cards and the search keep the text's own
sentence, as before (so the sentence stays in the file).

The code (the gate runs these: made-up files and events only):

    TheLine    the sync (scripts/sync/announcements.py event_passcode, parse_event, collect): a value in quotes is kept
               as written (`extra.passcode`); one that YAML did not read as text — written without quotes: 051617 is
               the number 21391 to it — is refused, and so is one that is no Zoom passcode (the alphabet and the length
               scripts/sync/weekly_open.py reads the weekly open meetings' with: reused, not copied) and one in a file
               with no `online_url:` and no `meeting_id:`. A refused line is left out and listed with the file's other
               slips (collect → /status/), in words that never repeat the value written — /status/ is public. Nothing
               else changes in the record: its summary (the calendars' first 400 characters), its text, its Spanish.
               Through the data build (build_data.build_events) the field reaches the event as events.json holds it.
    TheText    eleventy/filters/committee.js withoutJoinDetailsMd: an event's Markdown without the sentences that say
               how to join — the join paragraph goes, a paragraph left empty goes, "…or join on Zoom, which opens at
               12:45 PM for fellowship." stays; lists keep their marks (a join item goes whole, an item whose FIRST
               sentence goes keeps its "-"), links are never cut, line breaks stay line breaks; a line whose sentence
               cannot be taken out safely (an emphasis or a bracket would be left open, an abbreviation's dot may hide
               two sentences) stays as written; a text with nothing to take out comes back to the character. In
               English and in Spanish. withoutJoinDetails (the calendars' plain words) is what it was.
    TheModel   eleventy/event-page-model.js (eventPageData) on made-up events, as the sync reads their files: the
               Details' "Join online" row shows the passcode with a link, with a meeting ID, with both — also for a
               file that gives a meeting ID and its passcode and no more —, never alone, never once the event is over;
               `about` (the text without how to join) only beside such a row; an event without the line: no passcode,
               `about` null — its page prints its text as written.
    ThePages   the whole site built twice from made-up data (SITE_DATA) — once with the events' `passcode`, once
               without, everything else the same — and compared, output by output (every page, calendar file, feed,
               index and text file the build writes): ONLY the events' own pages differ, in English and in Spanish,
               and in them only the Details' passcode line (new, in data-nosnippet + translate="no") and the "About"
               text (the join sentences gone). So the passcode is in no place where it was not before: not in a
               calendar (they keep the text's sentence — no line of its own), a card, a share text, the head, the
               structured data, the search index, llms.txt, the feeds or the sitemap; not on the page of an event
               that is over, not on a cancelled event's notice. On paper it prints as the meeting ID does.

The committee's files and the guides (scripts/ops/gate_tests.py CONTENT_TESTS: the gate leaves these out, the Code
check runs them):

    TheFiles   the four files of January 2027 (found by their names: FOUR) have the line, in quotes, right under
               `meeting_id:`, and the sentence that says the passcode is still in their text, once in each language,
               within the calendars' first 400 characters; EVERY file of the folder that has the line — the next
               Zoom event's too — says the line's passcode in each text it writes (the description and its first 400
               characters, in English and in Spanish), and no other wherever its text says one; the town hall of
               November 10, 2026 (over) has none; no file of the folder has a `passcode:` the site cannot use. No
               passcode is written here: each file is held to its OWN line, so
               the files may go one by one (the Status page offers a file once its event ended more than 90 days ago)
               and a passcode may change in the line and in its sentences together; once all four are gone their
               check is skipped. A line that disagrees with its text fails ONE check, which names the file and says
               what to do, with no passcode in its words (the Code check's log is public).
    TheGuides  content/events/README.md, how-to/flyers-and-events.md and docs/DATA_SCHEMA.md say the line, its quotes
               and where it shows; no guide still says an event file has no line for the passcode.

The built pages of the day's data, in both states of it (before and after the sync that brings the line into
data/site): tests/test_r50_events.py Built (test_a_passcode_is_in_details_and_nowhere_else). A phone at 320px:
tests/browser/test_r54_event_pages.py.

    python -m unittest tests.test_r54_passcode -v
"""
from __future__ import annotations

import copy
import html
import json
import re
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from nodejs import run_js  # noqa: E402
from scripts.sync import announcements as A  # noqa: E402
from scripts.sync import build_data as B  # noqa: E402
from scripts.sync import weekly_open as W  # noqa: E402
from scripts.sync.events_external import platform_of  # noqa: E402
from test_r37_spine import SITE as SPINE_SITE  # noqa: E402

CHI = ZoneInfo("America/Chicago")
NOW = "2099-01-10T18:00:00Z"            # Saturday, January 10, 2099, noon CST
BASE = "https://x.test"
FOLDER = ROOT / "content" / "events"
IN_QUOTES = 'passcode: write it in quotes — passcode: "012345"'
ROOM = 'online_url: "https://us02web.zoom.us/j/9876543210?pwd=zzz"\nmeeting_id: "987 654 3210"\n'


def parse(head: str, body: str = "An event.", name: str = "2099-02-06-zz.md") -> dict:
    """A made-up content/events file as the sync reads it (announcements.parse_event)."""
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / name
        p.write_text(f"---\ntitle: ZZ\nstart: 2099-02-06\n{head}---\n{body}\n", encoding="utf-8")
        return A.parse_event(p, CHI)


def passcode_of(head: str) -> tuple[str | None, list[str]]:
    """(extra.passcode, the lines for /status/) of a made-up file with these header lines."""
    x = parse(head)["extra"]
    return x.get("passcode"), list(x.get("line_problems") or [])


# ------------------------------------------------------------------------------------------------- the sync
class TheLine(unittest.TestCase):
    """`passcode:` in a content/events file (announcements.event_passcode, parse_event, collect)."""

    def test_in_quotes_it_is_kept_as_written(self):
        for line, want in (('passcode: "051617"', "051617"), ("passcode: '748714'", "748714"), ('passcode: "411"', "411"),
                           ('passcode: "Gv@2026"', "Gv@2026"), ('passcode: "*_-.@aZ9"', "*_-.@aZ9"),
                           ('passcode: "1234567890"', "1234567890"),        # ten characters: Zoom's longest
                           ('passcode: "7"', "7"), ('passcode: " 411 "', "411"),
                           ('passcode: "748714"   # the Area\'s Zoom room', "748714")):
            with self.subTest(line=line):
                self.assertEqual(passcode_of(ROOM + line + "\n"), (want, []))
        # with the link alone, with the meeting ID alone (`zoom:` is online_url's other name)
        for head in ('online_url: "https://us02web.zoom.us/j/9876543210"\n', 'meeting_id: "987 654 3210"\n',
                     'zoom: "https://us02web.zoom.us/j/9876543210"\n'):
            with self.subTest(head=head):
                self.assertEqual(passcode_of(head + 'passcode: "411"\n'), ("411", []))
        # no line, or an empty one: nothing, and nothing to say
        for head in ("", "passcode:\n", 'passcode: ""\n', 'passcode: "   "\n', "passcode: ~\n"):
            with self.subTest(head=head):
                self.assertEqual(passcode_of(ROOM + head), (None, []))
        self.assertNotIn("passcode", parse(ROOM)["extra"])

    def test_without_quotes_it_is_refused(self):
        # why: YAML reads these as numbers — the leading zero of 051617 says "octal", and the value is another one
        self.assertEqual(yaml.safe_load("passcode: 051617")["passcode"], 21391)
        self.assertEqual(yaml.safe_load("passcode: 012345")["passcode"], 5349)
        self.assertEqual(yaml.safe_load("passcode: 748714")["passcode"], 748714)
        for value in ("051617", "748714", "411", "0", "12.5", "1_000", "0x1F", "12:30", "2027-01-09", "yes", "no", "on",
                      "true", "[1, 2]", "{a: 1}"):
            with self.subTest(value=value):
                code, said = passcode_of(f"{ROOM}passcode: {value}\n")
                self.assertIsNone(code)
                self.assertEqual(len(said), 1)
                self.assertTrue(said[0].startswith(IN_QUOTES), said)
                self.assertIn("the line is left out", said[0])
        # (a header read line by line — another value holds ": " — reads it the same way)
        self.assertEqual(passcode_of(f'{ROOM}summary_es: Nota: algo\npasscode: "051617"\n'), ("051617", []))
        code, said = passcode_of(f"{ROOM}summary_es: Nota: algo\npasscode: 051617\n")
        self.assertEqual((code, len(said)), (None, 1))
        self.assertTrue(said[0].startswith(IN_QUOTES))
        # (text YAML itself reads as text arrives as written — the same characters, nothing lost — and is kept)
        self.assertEqual(passcode_of(f"{ROOM}passcode: Gv@2026\n"), ("Gv@2026", []))
        self.assertEqual(passcode_of(f"{ROOM}passcode: 0891\n"), ("0891", []))

    def test_only_a_zoom_passcode(self):
        for value in ("12 34", "a,b", "ñ12345", "abc/def", "p:1", "pass word", "x;y", "<b>", "12345#"):
            with self.subTest(value=value):
                code, said = passcode_of(f'{ROOM}passcode: "{value}"\n')
                self.assertIsNone(code)
                self.assertEqual(len(said), 1)
                self.assertTrue(said[0].startswith("passcode: holds a character no Zoom passcode has — letters, digits "
                                                   "and @ * _ - . only, no spaces"), said)
        code, said = passcode_of(f'{ROOM}passcode: "12345678901"\n')
        self.assertIsNone(code)
        self.assertEqual(said, ["passcode: is 11 characters long — a Zoom passcode has at most 10; the line is left out. "
                                'Write the passcode as Zoom gives it, in quotes (passcode: "012345")'])

    def test_the_alphabet_and_the_length_are_the_weekly_open_meetings_own(self):
        """Reused, not copied: one alphabet and one length for a Zoom passcode in the whole sync."""
        self.assertEqual(A._PASSCODE.pattern, "[" + W.PASS_CHARS + "]{1," + str(W.PASS_MAX) + "}")
        self.assertEqual(W.PASS_MAX, 10)
        # (the weekly open meetings' own pattern is, character for character, what it was before the alphabet had a name)
        self.assertEqual(W.PASS_RE.pattern, W.PASS_KEY + r"(?P<sep>\s*(?:is|es)?\s*[:#=-]?\s*)(?P<code>[A-Za-z0-9@*_.\-]{3,30})")
        for ch in map(chr, range(32, 127)):
            with self.subTest(ch=ch):
                read = bool(re.fullmatch("[" + W.PASS_CHARS + "]", ch))
                self.assertEqual(passcode_of(f"{ROOM}passcode: {json.dumps('1' + ch + '2')}\n")[0], f"1{ch}2" if read else None)
        self.assertEqual("".join(ch for ch in map(chr, range(32, 127)) if re.fullmatch("[" + W.PASS_CHARS + "]", ch)),
                         "*-.0123456789@ABCDEFGHIJKLMNOPQRSTUVWXYZ_abcdefghijklmnopqrstuvwxyz")

    def test_alone_it_is_left_out(self):
        alone = ["passcode: goes with an online_url: or a meeting_id: line in the same file (the meeting it opens) — left out"]
        self.assertEqual(passcode_of('passcode: "411"\n'), (None, alone))
        # (held online, the link on request: no link and no meeting ID in the file)
        self.assertEqual(passcode_of('online: zoom\ncontact: zz@example.org\npasscode: "411"\n'), (None, alone))
        x = parse('online: zoom\ncontact: zz@example.org\npasscode: "411"\n')["extra"]
        self.assertEqual((x["online"], x["platform"], x["contact"]), (True, "Zoom", "zz@example.org"), "the rest of the file as before")

    def test_the_slips_are_listed_with_the_files_other_slips_and_the_event_shows(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "events"
            folder.mkdir()
            (folder / "2099-02-06-zz.md").write_text(f"---\ntitle: ZZ\nstart: 2099-02-06\n{ROOM}contact: Mary\npasscode: 748714\n"
                                                     "---\nAn event.\n", encoding="utf-8")
            (folder / "2099-02-13-yy.md").write_text('---\ntitle: YY\nstart: 2099-02-13\npasscode: "zz65"\n---\nAn event.\n',
                                                     encoding="utf-8")
            (folder / "2099-02-20-ok.md").write_text(f'---\ntitle: OK\nstart: 2099-02-20\n{ROOM}passcode: "zz65"\n---\nAn event.\n',
                                                     encoding="utf-8")
            items, errors, failed = A.collect(folder, lambda p: A.parse_event(p, CHI), "events")
        self.assertEqual((len(items), failed), (3, set()), "the events still show")
        by = {i["extra"]["slug"]: i["extra"] for i in items}
        self.assertEqual([by[s].get("passcode") for s in ("2099-02-06-zz", "2099-02-13-yy", "2099-02-20-ok")], [None, None, "zz65"])
        for x in by.values():
            self.assertNotIn("line_problems", x, "collect takes the lines out of the item")
        self.assertEqual(len(errors), 3)
        # the same list as the file's other lines (contact: here), each with its file's name: → stats.errors / warnings
        # → status.json → /status/ "Event files to fix" and the Actions run summary
        self.assertTrue(errors[0].startswith("events/2099-02-06-zz.md: contact: “Mary”"), errors)
        self.assertTrue(errors[1].startswith(f"events/2099-02-06-zz.md: {IN_QUOTES}"), errors)
        self.assertTrue(errors[2].startswith("events/2099-02-13-yy.md: passcode: goes with an online_url: or a meeting_id:"), errors)

    def test_no_line_for_the_status_page_repeats_the_value(self):
        """/status/ is a public page (and so are the Actions run summary and data/site/status.json): a refused passcode
        — which may be the real one, written without its quotes — is never printed there. The lines say what to write,
        with a made-up code."""
        for head, written in ((f"{ROOM}passcode: 748714\n", ("748714",)),
                              (f"{ROOM}passcode: 051617\n", ("051617", "51617", "21391")),
                              (f'{ROOM}passcode: "zq 65"\n', ("zq 65", "zq")),
                              (f'{ROOM}passcode: "zq65zq65zq65"\n', ("zq65",)),
                              ('passcode: "zq65x"\n', ("zq65x",)),
                              (f"{ROOM}passcode: [zq65, zq66]\n", ("zq65", "zq66"))):
            code, said = passcode_of(head)
            with self.subTest(head=head):
                self.assertIsNone(code)
                self.assertEqual(len(said), 1)
                for value in written:
                    self.assertNotIn(value, said[0])
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "events"
            folder.mkdir()
            (folder / "2099-02-06-zz.md").write_text(f"---\ntitle: ZZ\nstart: 2099-02-06\n{ROOM}passcode: 748714\n---\nAn event.\n",
                                                     encoding="utf-8")
            _items, errors, _failed = A.collect(folder, lambda p: A.parse_event(p, CHI), "events")
        self.assertEqual(len(errors), 1)
        self.assertNotIn("748714", errors[0])

    def test_nor_does_the_line_about_a_header_that_cannot_be_read(self):
        """A passcode that begins with * — a character Zoom's passcodes have — and is written without its quotes is no
        valid YAML (an "alias"; one that begins with ! is a "tag"). In a header that holds a value over several lines
        — every Zoom event's does: `summary_es: |` — the file cannot be read at all, and the line that says so quoted
        YAML's own words, which repeat the value: "found undefined alias '748714'" on /status/ (round 54's third
        review). It says what to do instead, with a made-up code."""
        self.assertIn("748714", str(getattr(self.yaml_error("passcode: *748714"), "problem", "")), "why: YAML's words quote it")
        self.assertIn("748714", str(getattr(self.yaml_error("passcode: !748714"), "problem", "")))
        for first in "*!":
            for code in ("748714", "Zq65x9"):
                with self.subTest(first=first, code=code), tempfile.TemporaryDirectory() as tmp:
                    folder = Path(tmp) / "events"
                    folder.mkdir()
                    (folder / "2099-02-06-zz.md").write_text(
                        f"---\ntitle: ZZ\nstart: 2099-02-06\n{ROOM}summary_es: |\n  Una línea.\n  Otra línea.\n"
                        f"passcode: {first}{code}\n---\nAn event.\n", encoding="utf-8")
                    items, errors, failed = A.collect(folder, lambda p: A.parse_event(p, CHI), "events")
                    self.assertEqual((items, failed), ([], {"content/events/2099-02-06-zz.md"}),
                                     "the file is not read: its last good version stays on the site")
                    self.assertEqual(len(errors), 1)
                    said = errors[0].split(": ", 1)[1]               # (after the file's name)
                    self.assertTrue(said.startswith("the header between the --- lines is not valid (line 9): a value starts "
                                                    f"with {first} — put that value in quotes ("), said)
                    self.assertNotIn(code, said)
                    self.assertNotIn("alias", said)
                    self.assertNotIn("the tag", said)
        # (a header of plain lines is read line by line: the value arrives as written — and is a passcode, or is not)
        self.assertEqual(passcode_of(f"{ROOM}passcode: *Zq65x9\n"), ("*Zq65x9", []))
        code, said = passcode_of(f"{ROOM}passcode: !Zq65x9\n")
        self.assertEqual((code, len(said)), (None, 1))
        self.assertNotIn("Zq65x9", said[0])
        # (round 54's fourth review) YAML's two other messages that quote a piece of the header: a tag's handle nobody
        # defined — `passcode: !748!714` gave "found undefined tag handle '!748!'" — and a %TAG line written twice
        self.assertIn("748", str(getattr(self.yaml_error("summary_es: |\n  Una.\npasscode: !748!714"), "problem", "")), "why")
        self.assertEqual(A.header_problem(self.yaml_error("summary_es: |\n  Una.\npasscode: !748!714")),
                         'a value starts with ! — put that value in quotes (title: "!Hola")')
        twice = A.header_problem(self.yaml_error("%TAG !748! tag:x\n%TAG !748! tag:y\n---\na: 1"))
        self.assertTrue(twice.startswith("two lines that start with %TAG"), twice)
        self.assertNotIn("748", twice)
        said = self.said_of(f"{ROOM}summary_es: |\n  Una línea.\n  Otra línea.\npasscode: !748!714\n")
        self.assertTrue(said.startswith("the header between the --- lines is not valid (line 9): a value starts with ! — "), said)
        self.assertNotIn("748", said)
        # (round 54's fifth review) …and one more: a % escape that is no UTF-8, in a value that starts with ! or in a
        # %TAG line — YAML passes Python's words on, which name the byte: "'utf-8' codec can't decode byte 0xe9 …"
        for text, ours in (("summary_es: |\n  Una.\npasscode: !%e9%f1x", 'a value starts with ! — put that value in quotes (title: "!Hola")'),
                           ("summary_es: |\n  Una.\npasscode: !<%ff14>", 'a value starts with ! — put that value in quotes (title: "!Hola")'),
                           ("%TAG !e! tag:%e9%f1\n---\na: 1", "a line that starts with %TAG cannot be read — a header has only "
                                                               "'name: value' lines: delete it")):
            with self.subTest(header=text):
                self.assertIn("0x", str(getattr(self.yaml_error(text), "problem", "")), "why: Python's words name the byte")
                self.assertEqual(A.header_problem(self.yaml_error(text)), ours)
        said = self.said_of(f"{ROOM}summary_es: |\n  Una línea.\n  Otra línea.\npasscode: !%e9%f1x\n")
        self.assertTrue(said.startswith("the header between the --- lines is not valid (line 9): a value starts with ! — "), said)
        for two in ("e9", "f1", "0x"):
            self.assertNotIn(two, said, "two characters of the value in a row")
        # YAML's other words stay as they were: they name a kind of token or ONE character of the header — one
        # character of a value can come back, never two in a row (an anchor's name written twice is in YAML's context,
        # which is not printed)
        self.assertEqual(A.header_problem(self.yaml_error("a: [1, 2")), "expected ',' or ']', but got '<stream end>'")
        self.assertEqual(A.header_problem(self.yaml_error("passcode: @Zq65x9")), "found character '@' that cannot start any token")
        self.assertEqual(A.header_problem(self.yaml_error("passcode: |5113")),
                         "expected chomping or indentation indicators, but found '1'")
        self.assertEqual(A.header_problem(self.yaml_error("meeting_id: &748714 a\npasscode: &748714 b")), "second occurrence")

    def test_nor_what_a_values_own_reader_says(self):
        """(round 54's fourth review) A header can be valid YAML and still not be read: YAML takes a value for a date,
        a number or a `!!` kind, and that kind's own reader refuses it — with Python's words, not YAML's, which went to
        /status/ as they were: "invalid literal for int() with base 10: 'Gv@2026xq'" for `passcode: !!int Gv@2026xq`,
        and for `passcode: !!bool 748714` nothing but "'748714'". One sentence of our own now, which names no value —
        in a header of plain lines, in one with a value over several lines, and in one read line by line (a title with
        ": " in it). A date or a time that does not exist keeps Python's fixed words, as how-to/bulletin.md lists them."""
        several = "summary_es: |\n  Una línea.\n  Otra línea.\n"
        by_line = "title: Reminder: Assembly\n"                       # (not valid YAML: the header is read line by line)
        ours = A.value_problem(KeyError("748714"))
        self.assertTrue(ours.startswith("a value cannot be read as it is written — "), ours)
        self.assertNotIn("748714", ours)
        for kind, code in (("!!int", "Gv@2026xq"), ("!!float", "Zq65x9"), ("!!bool", "748714"), ("!!timestamp", "748714"),
                           ("", "0x_")):
            for name, head in (("plain lines", ROOM), ("a value over several lines", ROOM + several), ("line by line", by_line + ROOM)):
                with self.subTest(kind=kind, header=name):
                    said = self.said_of(f"{head}passcode: {kind} {code}\n")
                    self.assertEqual(said, ours)
                    for n in range(len(code) - 1):
                        self.assertNotIn(code[n:n + 2].lower(), said.lower(), "two characters of the value in a row")
        # a date or a time that does not exist: the words Python has for it where they are its fixed ones (Python 3.12
        # and 3.13: the same for every value, with no character of it) — and our sentence where a Python words it
        # otherwise ("month must be in 1..12, not 13" would repeat the value)
        self.assertIn("day is out of range for month", A._NO_SUCH_DATE, "the words how-to/bulletin.md lists")
        for line, no_such in (("end: 2099-02-30", (2099, 2, 30)), ("end: 2099-13-06", (2099, 13, 6)),
                              ("end: 2099-02-06 25:00:00", (2099, 2, 6, 25))):
            with self.assertRaises(ValueError) as pythons:
                datetime(*no_such)
            words = str(pythons.exception)
            for name, head in (("plain lines", ROOM), ("line by line", by_line + ROOM)):
                with self.subTest(line=line, header=name):
                    self.assertEqual(self.said_of(f"{head}{line}\n"), words if words in A._NO_SUCH_DATE else ours)
        self.assertEqual(A.value_problem(ValueError("day is out of range for month")), "day is out of range for month")
        self.assertEqual(A.value_problem(ValueError("month must be in 1..12, not 13")), ours)
        self.assertEqual(A.value_problem(KeyError("day is out of range for month")), ours, "only a date's own error")

    def said_of(self, head: str) -> str:
        """The one line for /status/ of a made-up file that is not read (collect: its last good version stays), after
        the file's name."""
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "events"
            folder.mkdir()
            (folder / "2099-02-06-zz.md").write_text(f"---\ntitle: ZZ\nstart: 2099-02-06\n{head}---\nAn event.\n", encoding="utf-8")
            items, errors, failed = A.collect(folder, lambda p: A.parse_event(p, CHI), "events")
        self.assertEqual((items, failed, len(errors)), ([], {"content/events/2099-02-06-zz.md"}, 1), errors)
        return errors[0].split(": ", 1)[1]

    @staticmethod
    def yaml_error(text: str) -> Exception:
        try:
            yaml.safe_load(text)
        except yaml.YAMLError as e:
            return e
        raise AssertionError(f"YAML read {text!r}")

    def test_nothing_else_changes_in_the_record(self):
        """The line adds `extra.passcode` and nothing more: the summary (the calendars' first 400 characters, with the
        text's own sentence about joining), the text, the Spanish, the link and the meeting ID are what they were."""
        body = HYBRID_EN
        head = f'title_es: "ZZ ES"\nlang: en\n{ROOM}summary_es: |\n' + "".join(f"  {ln}\n" for ln in HYBRID_ES.split("\n"))
        with_line, without = parse(head + f'passcode: "{PC["hybrid"]}"\n', body), parse(head, body)
        self.assertEqual(with_line["extra"].pop("passcode"), PC["hybrid"])
        self.assertEqual(with_line, without)
        self.assertIn(f"Meeting ID 987 654 3210, passcode {PC['hybrid']}.", without["summary"])
        self.assertLessEqual(len(without["summary"]), 401)
        self.assertIn(f"código de acceso {PC['hybrid']}.", without["extra"]["own_i18n"]["summary"]["es"])

    def test_through_the_data_build(self):
        """build_data.build_events keeps every `extra` key of a content/events file: the passcode reaches the event as
        data/site/events.json holds it — and an event without the line has none."""
        raw = [parse(f'{ROOM}passcode: "{PC["hybrid"]}"\n', HYBRID_EN, "2099-02-06-zz-with.md"),
               parse(ROOM, HYBRID_EN, "2099-02-13-zz-without.md")]
        ctx = B.Ctx(offline=True)
        ctx.cfg = {"site": {"timezone": "America/Chicago"}}
        ctx.now = datetime(2099, 1, 10, 18, 0, tzinfo=timezone.utc)
        ctx.now_ts = ctx.now.timestamp()
        ctx.today_local = ctx.now.astimezone(ctx.tz).date()
        ctx.raw["manual_events"] = {"items": raw}
        with mock.patch.object(B, "ics_events", lambda c: []):
            evs = {e["extra"].get("slug"): e for e in B.build_events(ctx)}
        self.assertEqual(evs["2099-02-06-zz-with"]["extra"].get("passcode"), PC["hybrid"])
        self.assertNotIn("passcode", evs["2099-02-13-zz-without"]["extra"])
        self.assertEqual(evs["2099-02-06-zz-with"]["extra"]["meeting_id"], "987 654 3210")
        self.assertEqual(evs["2099-02-06-zz-with"]["extra"]["platform"], "Zoom")


# ------------------------------------------------------------------------------------------------- made-up events
# Passcodes no other text of a build could hold by chance (each within Zoom's alphabet and length)
PC = {"hybrid": "Zq7x9k2w", "online": "4H@*t_8.-n", "link": "Lk3v5p7r", "id": "Dq2w4e6r", "bare": "Br9t7y5u",
      "only": "On5y7u9i", "past": "Ps1a3s5d", "off": "Cx7z5c3v", "ask": "Ak6j4h2g", "plain": "Sm8n6b4v", "none": "Np0f1e2d"}
AGENDA = "https://docs.google.com/document/d/1PcAgendaAbCdEfGhIjKlMnOp/edit"
# (the shape of the Area's GSR/DCM orientations: how to come, the meeting ID and the passcode in a paragraph of their
# own, the language, the agenda's link)
HYBRID_EN = ("ZZ's Central Orientation for new servants, one of three. Come in person to the Test Group in Tyler or join "
             "on Zoom, which opens at 12:45 PM for fellowship.\n\n"
             f"Meeting ID 987 654 3210, passcode {PC['hybrid']}.\n\n"
             "Bilingual, with Spanish interpretation. All members are welcome.\n\n"
             f"[Agenda]({AGENDA}) (a Word document).")
HYBRID_ES = ("La Orientación Central de ZZ para servidores nuevos. Ven en persona al Test Group de Tyler o únete por Zoom, "
             "que abre a las 12:45 p. m. para el compañerismo.\n\n"
             f"ID de reunión 987 654 3210, código de acceso {PC['hybrid']}.\n\n"
             "Bilingüe, con interpretación al español. Todos los miembros son bienvenidos.\n\n"
             f"[Agenda (programa)]({AGENDA}), en un documento de Word.")
HYBRID_EN_ABOUT = HYBRID_EN.replace(f"Meeting ID 987 654 3210, passcode {PC['hybrid']}.\n\n", "")
HYBRID_ES_ABOUT = HYBRID_ES.replace(f"ID de reunión 987 654 3210, código de acceso {PC['hybrid']}.\n\n", "")
# (a list with a join item whose first sentence goes, and two lines kept apart by a line break)
ONLINE_EN = ("An online meeting on technology and the magazines.\n\n"
             "What to have at hand:\n\n"
             "- A pen.\n"
             f"- Zoom: meeting ID 555 444 3333, passcode {PC['online']}. It opens ten minutes early.\n"
             "- This month's issue.\n\n"
             "12 PM Eastern · 11 AM Central\n"
             "10 AM Mountain · 9 AM Pacific")
ONLINE_EN_ABOUT = ONLINE_EN.replace(f"- Zoom: meeting ID 555 444 3333, passcode {PC['online']}. It opens ten minutes early.",
                                    "- It opens ten minutes early.")
PLACE = 'location: "Test Group, 100 Main St, Tyler, TX 75702"\n'
TIMES = "start: {day}T13:00:00-06:00\nend: {day}T17:30:00-06:00\n"


def site_item(raw: dict) -> dict:
    """An event of data/site/events.json as build_data makes it of the sync's item: each text in both languages
    (`i18n`: the file's own, and the author's own Spanish — title_es / summary_es — when written), and the platform of
    its online link (build_data build_events: platform_of)."""
    own = raw["extra"].get("own_i18n") or {}
    lang = raw["lang"]
    other = "es" if lang == "en" else "en"
    texts = {"title": raw["title"], "summary": raw["summary"], "body_md": raw["extra"]["body_md"]}
    i18n = {k: {lang: v, other: (own.get(k) or {}).get(other, v)} for k, v in texts.items()}
    extra = {**raw["extra"], "past": False}
    if not extra.get("platform") and platform_of(extra.get("online_url")):
        extra["platform"] = platform_of(extra.get("online_url"))
    return {**raw, "extra": extra, "i18n": i18n, "machine": [], "is_new": False, "first_seen": "2098-12-20T12:00:00Z"}


def made_up(slug: str, head: str, body: str, day: str = "2099-02-06") -> dict:
    """A made-up event file through the sync (parse_event), as events.json holds it."""
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / f"{slug}.md"
        p.write_text(f'---\ntitle: "ZZ {slug}"\ntitle_es: "ZZ {slug} ES"\nlang: en\n{TIMES.format(day=day)}{head}---\n{body}\n',
                     encoding="utf-8")
        raw = A.parse_event(p, CHI)
    assert not raw["extra"].get("line_problems"), raw["extra"].get("line_problems")
    return site_item(raw)


def made_up_events() -> tuple[list[dict], list[dict]]:
    """(the events, the cancelled ones) — as data/site/events.json's `items` and `cancelled`."""
    def room(n: int) -> str:
        return f'online_url: "https://us02web.zoom.us/j/{n}?pwd=zzz"\n'
    es = "summary_es: |\n" + "".join(f"  {ln}\n" for ln in HYBRID_ES.split("\n"))
    items = [
        # at a place AND on Zoom — the link, the meeting ID, the passcode; its Spanish written by hand
        made_up("pc-hybrid", f'{PLACE}{room(9876543210)}meeting_id: "987 654 3210"\npasscode: "{PC["hybrid"]}"\n'
                             f"tags: [neta65, gsr-dcm-orientation]\n{es}", HYBRID_EN),
        # online only, a passcode with every character Zoom allows
        made_up("pc-online", f'{room(5554443333)}meeting_id: "555 444 3333"\npasscode: "{PC["online"]}"\ntype: service-meeting\n',
                ONLINE_EN, "2099-02-07"),
        # the link and the passcode, no meeting ID
        made_up("pc-link", f'{room(2223334444)}passcode: "{PC["link"]}"\n',
                f"A talk on Zoom. The passcode is {PC['link']}. Bring a friend.", "2099-02-08"),
        # held on Zoom, no link published: the meeting ID and the passcode
        made_up("pc-id", f'online: zoom\nmeeting_id: "333 444 5555"\npasscode: "{PC["id"]}"\n',
                f"A talk on Zoom.\n\nMeeting ID 333 444 5555, passcode {PC['id']}.", "2099-02-09"),
        # a meeting ID and its passcode and no more — at a place, no link, no `online:` line
        made_up("pc-bare", f'{PLACE}meeting_id: "444 555 6666"\npasscode: "{PC["bare"]}"\n',
                f"A talk at the hall, and on Zoom too.\n\nZoom meeting ID 444 555 6666, passcode {PC['bare']}.", "2099-02-10"),
        # its whole text says how to join: no text is left
        made_up("pc-only", f'{room(6667778888)}meeting_id: "666 777 8888"\npasscode: "{PC["only"]}"\n',
                f"Meeting ID 666 777 8888, passcode {PC['only']}.", "2099-02-11"),
        # no `passcode:` line: its text says one all the same — the page as before round 54
        made_up("pc-none", f'{PLACE}{room(7778889999)}meeting_id: "777 888 9999"\n',
                f"A talk at the hall, and on Zoom.\n\nMeeting ID 777 888 9999, passcode {PC['none']}.", "2099-02-12"),
        # over: the calendar files keep it 90 days
        made_up("pc-past", f'{room(1112223333)}meeting_id: "111 222 3333"\npasscode: "{PC["past"]}"\n',
                f"A talk on Zoom.\n\nZoom meeting ID 111 222 3333, passcode {PC['past']}.", "2098-12-05"),
    ]
    # two shapes no file gives (the sync refuses a passcode alone; an event file always has its text as `body_md`):
    # the link shared on request, and a record with a summary and no text of its own
    ask = made_up("pc-ask", "online: zoom\ncontact: zz@example.org\n", "A talk on Zoom. Write to us for the link.", "2099-02-13")
    ask["extra"]["passcode"] = PC["ask"]
    plain = made_up("pc-plain", f'{room(8889990000)}meeting_id: "888 999 0000"\npasscode: "{PC["plain"]}"\n', "x", "2099-02-14")
    plain["summary"] = f"A talk on Zoom. Meeting ID 888 999 0000, passcode {PC['plain']}. Bring a friend."
    plain["i18n"]["summary"] = {"en": plain["summary"], "es": f"Una charla por Zoom. ID de reunión 888 999 0000, código de acceso {PC['plain']}. Trae a alguien."}
    plain["extra"]["body_md"] = ""
    plain["i18n"].pop("body_md")
    cancelled = made_up("pc-off", f'{room(9990001111)}meeting_id: "999 000 1111"\npasscode: "{PC["off"]}"\ncancelled: true\n',
                        f"A talk on Zoom.\n\nMeeting ID 999 000 1111, passcode {PC['off']}.", "2099-02-15")
    return [*items, ask, plain], [cancelled]


def without_the_field(events: list[dict]) -> list[dict]:
    """The same events as before the line existed: no `extra.passcode` — nothing else touched."""
    out = copy.deepcopy(events)
    for ev in out:
        ev["extra"].pop("passcode", None)
    return out


# ------------------------------------------------------------------------------------------------- the text
TEXT_JS = r"""
const C = await imp("eleventy/filters/committee.js");
out(input.map((md) => { const got = C.withoutJoinDetailsMd(md); return { got, html: filters.md(got, { h: 3, lang: "en", name: "X" }), plain: C.withoutJoinDetails(md) }; }));
"""
ID = "Meeting ID 858 8611 9524"
JOIN = f"{ID}, passcode 748714."
JOIN_ES = "ID de reunión 858 8611 9524, código de acceso 748714."


class TheText(unittest.TestCase):
    """committee.js withoutJoinDetailsMd: an event's Markdown without the sentences that say how to join."""

    def got(self, *texts: str) -> list[dict]:
        return run_js(self, TEXT_JS, data=list(texts))

    def check(self, cases: dict[str, tuple[str, str]]) -> list[dict]:
        res = self.got(*(md for md, _want in cases.values()))
        for (name, (_md, want)), r in zip(cases.items(), res):
            with self.subTest(case=name):
                self.assertEqual(r["got"], want)
        return res

    def test_the_join_paragraph_goes_and_the_rest_stays(self):
        """The texts the four events have: what the event is and how to come, the meeting ID and the passcode in a
        paragraph of their own, the rest — in English and in Spanish."""
        res = self.check({
            "en": (HYBRID_EN, HYBRID_EN_ABOUT), "es": (HYBRID_ES, HYBRID_ES_ABOUT),
            "list and line break": (ONLINE_EN, ONLINE_EN_ABOUT),
            "the working group's": (f"An online meeting of the P.I. & C.P.C. Working Group on technology.\n\n12 PM Eastern · 11 AM "
                                    f"Central.\n\nMeeting ID 833 2428 3764, passcode 411.\n\n\"Together\": ideas from around the globe.",
                                    "An online meeting of the P.I. & C.P.C. Working Group on technology.\n\n12 PM Eastern · 11 AM "
                                    "Central.\n\n\"Together\": ideas from around the globe."),
            "nothing but how to join": (JOIN, ""), "nothing but how to join, es": (JOIN_ES, ""),
        })
        # "…or join on Zoom, which opens at 12:45 PM for fellowship." has no ID, code or link in it: it stays
        self.assertIn("or join on Zoom, which opens at 12:45 PM for fellowship.", res[0]["got"])
        self.assertIn("o únete por Zoom, que abre a las 12:45 p. m. para el compañerismo.", res[1]["got"])
        # the page: four paragraphs become three, the agenda still a link
        self.assertEqual(res[0]["html"].count("<p>"), 3)
        self.assertIn(f'<a href="{AGENDA}">Agenda</a> (a Word document).', res[0]["html"])
        self.assertIn(f'<a href="{AGENDA}">Agenda (programa)</a>, en un documento de Word.', res[1]["html"])
        # a list keeps its three items, a line break stays a line break
        self.assertEqual(re.findall(r"<li>(.*?)</li>", res[2]["html"]), ["A pen.", "It opens ten minutes early.", "This month's issue."])
        self.assertIn("12 PM Eastern · 11 AM Central<br>\n10 AM Mountain · 9 AM Pacific", res[2]["html"])
        self.assertEqual((res[4]["html"], res[5]["html"]), ("", ""))

    def test_lists_keep_their_marks(self):
        res = self.check({
            "an item that is how to join goes whole": (f"What to bring:\n\n- A pen.\n- {JOIN}\n- Paper.", "What to bring:\n\n- A pen.\n- Paper."),
            "an item whose first sentence goes keeps its mark": (f"- Zoom: {JOIN} It opens at 12:45.\n- A pen.", "- It opens at 12:45.\n- A pen."),
            "an item whose last sentence goes": (f"- A pen.\n- Join us online. {ID}.", "- A pen.\n- Join us online."),
            "a numbered item goes, never an empty one left": (f"1. Come early.\n2. {JOIN}\n3. Bring a pen.", "1. Come early.\n3. Bring a pen."),
            "a numbered item's first sentence": (f"1. {ID}. Bring a pen.\n2. Paper.", "1. Bring a pen.\n2. Paper."),
            "items under an item": (f"- Online:\n  - {ID}.\n  - Passcode 748714.\n- In person: the hall.", "- Online:\n- In person: the hall."),
            "a task": (f"- [ ] {ID}. Print the flyer.\n- [x] Paper.", "- [ ] Print the flyer.\n- [x] Paper."),
            "an item's next line moves up to its mark": (f"- {ID}.\n  Bring a pen.\n- Paper.", "- Bring a pen.\n- Paper."),
            "a quote": (f"> Come in person. {ID}.\n> Passcode 748714.", "> Come in person."),
            "es": (f"- Un bolígrafo.\n- Por Zoom: {JOIN_ES} Abre a las 12:45.\n- Papel.", "- Un bolígrafo.\n- Abre a las 12:45.\n- Papel."),
        })
        self.assertEqual(res[0]["html"], "<p>What to bring:</p>\n<ul>\n<li>A pen.</li>\n<li>Paper.</li>\n</ul>\n")
        self.assertEqual(res[1]["html"], "<ul>\n<li>It opens at 12:45.</li>\n<li>A pen.</li>\n</ul>\n")
        self.assertEqual(res[3]["html"], "<ol>\n<li>Come early.</li>\n<li>Bring a pen.</li>\n</ol>\n")
        for r in res:
            self.assertNotIn("<li></li>", r["html"])
        # (what the calendars' plain reader would have made of the second one: the mark lost, a paragraph before the list)
        self.assertEqual(res[1]["plain"], "It opens at 12:45.\n- A pen.")

    def test_a_numbered_list_whose_first_item_goes_keeps_its_first_number(self):
        """(round 54's third review) "1. Enter meeting ID …", "2. Enter passcode …", "3. Say hello to the host." left
        "3. Say hello to the host." — and the page printed <ol start="3">. The first item left takes the list's own
        first number; an item that goes from the middle needs nothing (Markdown counts on from the first)."""
        res = self.check({
            "the finding's text": (f"How to join on Zoom:\n\n1. Enter meeting ID 858 8611 9524.\n2. Enter passcode 748714.\n"
                                   "3. Say hello to the host.\n\nBilingual.",
                                   "How to join on Zoom:\n\n1. Say hello to the host.\n\nBilingual."),
            "its first item": ("1. Passcode 748714.\n2. A notebook.\n3. A pen.", "1. A notebook.\n3. A pen."),
            "its first two": (f"1. {ID}.\n2. Passcode 748714.\n3. Bring a pen.\n4. Paper.", "1. Bring a pen.\n4. Paper."),
            "a list that starts at 3, written 3) 4)": ("Steps:\n\n3) Passcode 748714.\n4) A notebook.", "Steps:\n\n3) A notebook."),
            "a list under an item": (f"- Online:\n  1. {ID}.\n  2. Say hello.\n- In person.", "- Online:\n  1. Say hello.\n- In person."),
            "in a quote": ("> 1. Passcode 748714.\n> 2. A pen.", "> 1. A pen."),
            "the second of two lists": (f"1. A.\n2. B.\n\nText.\n\n1. {ID}.\n2. C.", "1. A.\n2. B.\n\nText.\n\n1. C."),
            "an item of its own lines": ("1. Passcode 748714.\n\n2. A pen,\n   and paper.\n3. Ink.", "1. A pen,\n   and paper.\n3. Ink."),
            "es": (f"1. {JOIN_ES}\n2. Un bolígrafo.", "1. Un bolígrafo."),
            # nothing to do: an item from the middle or the end, an item that keeps its mark, another list's item
            "from the middle": (f"1. Come early.\n2. {JOIN}\n3. Bring a pen.", "1. Come early.\n3. Bring a pen."),
            "the last one": (f"1. Come early.\n2. {JOIN}", "1. Come early."),
            "its first sentence only": (f"1. {ID}. Bring a pen.\n2. Paper.", "1. Bring a pen.\n2. Paper."),
            "1. and 2) are two lists": ("1. Passcode 748714.\n2) A pen.", "2) A pen."),
            "bullets have no number": (f"- {ID}.\n- A pen.\n\n2. Paper.", "- A pen.\n\n2. Paper."),
        })
        self.assertEqual(res[0]["html"], "<p>How to join on Zoom:</p>\n<ol>\n<li>Say hello to the host.</li>\n</ol>\n<p>Bilingual.</p>\n")
        self.assertEqual(res[1]["html"], "<ol>\n<li>A notebook.</li>\n<li>A pen.</li>\n</ol>\n")
        self.assertEqual(res[3]["html"], '<p>Steps:</p>\n<ol start="3">\n<li>A notebook.</li>\n</ol>\n', "the list's own first number")
        for name, r in zip(("the finding's text", "its first item", "its first two", "a list under an item", "the second of two lists", "es"),
                           (res[0], res[1], res[2], res[4], res[6], res[8])):
            with self.subTest(case=name):
                self.assertNotIn("<ol start", r["html"])

    def test_a_paragraphs_line_that_only_looks_like_an_item_gives_no_number(self):
        """(round 54's fourth review) A paragraph's wrapped line that happens to start with a number and a dot — "Come
        on January 9," and under it "2027. Meeting ID …" — is no list item to Markdown: inside a paragraph only the
        number 1 starts a list. Taken for a first item that went, it handed its number to the list after it: the page
        printed <ol start="2027"> or <ol start="748714">, or no list at all ("2027. Bring a pen." right under the
        paragraph is the paragraph's own line). The list after it keeps its own numbers. Where a number other than 1
        does start a list — after a blank line or a heading, at the margin under a list's or a quote's line, in a
        quote the line itself opens — the first item left still takes the list's first number.
        (round 54's fifth review) Two shapes that guard got wrong for a day: "01." and "001)" are the number 1 to
        Markdown and start a list right under a paragraph's line ("02. A notebook." was left as paragraph text), and
        lines indented four columns after a gap are code, no paragraph (the list under them began one too high)."""
        looks = {
            "a year at a wrapped line's start": (f"Come on January 9,\n2027. {JOIN}\n\n1. Bring a pen.\n2. Paper.",
                                                 "Come on January 9,\n\n1. Bring a pen.\n2. Paper."),
            "…the list right under it": (f"Come on January 9,\n2027. {JOIN}\n1. Bring a pen.\n2. Paper.",
                                         "Come on January 9,\n1. Bring a pen.\n2. Paper."),
            "a passcode at a wrapped line's start": (f"The room is open. Its passcode is\n748714. {ID}.\n\n1. Bring a pen.\n2. Paper.",
                                                     "The room is open.\n\n1. Bring a pen.\n2. Paper."),
            "a 3. in the paragraph, a list from 1 under it": ("Steps:\n3. Passcode 748714.\n1. A notebook.\n2. A pen.",
                                                              "Steps:\n1. A notebook.\n2. A pen."),
            "the paragraph's third line": (f"Come along\non January 9,\n2027. {JOIN}\n\n1. Bring a pen.", "Come along\non January 9,\n\n1. Bring a pen."),
            "in a list item's paragraph": (f"- Come on January 9,\n  2027. {JOIN}\n\n  1. Bring a pen.\n  2. Paper.",
                                           "- Come on January 9,\n\n  1. Bring a pen.\n  2. Paper."),
            "in an item's second paragraph": (f"1. Come.\n\n   On January 9,\n   2027. {JOIN}\n\n   1. Bring a pen.\n   2. Paper.",
                                              "1. Come.\n\n   On January 9,\n\n   1. Bring a pen.\n   2. Paper."),
        }
        res = self.check(looks)
        for name, r in zip(looks, res):
            with self.subTest(case=name):
                self.assertRegex(r["html"], r"<ol>\n<li>(?:Bring a pen|A notebook)\.</li>", "its list, from 1")
                self.assertNotIn("<ol start", r["html"])
        self.assertEqual(res[0]["html"], "<p>Come on January 9,</p>\n<ol>\n<li>Bring a pen.</li>\n<li>Paper.</li>\n</ol>\n")
        self.assertEqual(res[1]["html"], res[0]["html"])
        self.assertEqual(res[2]["html"], "<p>The room is open.</p>\n<ol>\n<li>Bring a pen.</li>\n<li>Paper.</li>\n</ol>\n")
        self.assertEqual(res[3]["html"], "<p>Steps:</p>\n<ol>\n<li>A notebook.</li>\n<li>A pen.</li>\n</ol>\n")
        # a real list's first item, each right under a line that is not blank: the list's own first number stays
        real = {
            "1. right under a paragraph starts a list": ("Steps:\n1. Passcode 748714.\n2. A notebook.\n3. A pen.", "Steps:\n1. A notebook.\n3. A pen."),
            "after a blank line": (f"Come along.\n\n2. {JOIN}\n3. Bring a pen.", "Come along.\n\n2. Bring a pen."),
            "under a heading": ("## Bring\n3. Passcode 748714.\n4. A pen.", "## Bring\n3. A pen."),
            "under a bullet's line, at the margin": ("- A bullet,\n2. Passcode 748714.\n3. A pen.", "- A bullet,\n2. A pen."),
            "…and under the bullet's own second line": ("- A bullet,\ncarried on,\n2. Passcode 748714.\n3. A pen.", "- A bullet,\ncarried on,\n2. A pen."),
            "under a quote's line, outside the quote": (f"> Come on January 9,\n2. {JOIN}\n3. Bring a pen.", "> Come on January 9,\n2. Bring a pen."),
            "in a quote the line opens": (f"Come on January 9,\n> 2. {JOIN}\n> 3. Bring a pen.", "Come on January 9,\n> 2. Bring a pen."),
            # (round 54's fifth review)
            "01. is the number 1 to Markdown": ("Steps:\n01. Passcode 748714.\n02. A notebook.\n03. A pen.", "Steps:\n01. A notebook.\n03. A pen."),
            "…and so is 001)": ("Steps:\n001) Passcode 748714.\n002) A notebook.", "Steps:\n001) A notebook."),
            "under an indented code block": ("Text.\n\n    code line\n3. Passcode 748714.\n4. A pen.", "Text.\n\n    code line\n3. A pen."),
        }
        res = self.check(real)
        self.assertEqual(res[0]["html"], "<p>Steps:</p>\n<ol>\n<li>A notebook.</li>\n<li>A pen.</li>\n</ol>\n")
        for name, r, start in zip(list(real)[1:7], res[1:7], (2, 3, 2, 2, 2, 2)):
            with self.subTest(case=name):
                self.assertIn(f'<ol start="{start}">\n<li>', r["html"], "where the list starts in the text as written")
        self.assertEqual(res[7]["html"], "<p>Steps:</p>\n<ol>\n<li>A notebook.</li>\n<li>A pen.</li>\n</ol>\n", "a list, from 1")
        self.assertEqual(res[8]["html"], "<p>Steps:</p>\n<ol>\n<li>A notebook.</li>\n</ol>\n")
        self.assertEqual(res[9]["html"], '<p>Text.</p>\n<pre><code>code line\n</code></pre>\n<ol start="3">\n<li>A pen.</li>\n</ol>\n')

    def test_a_label_over_a_list_that_goes_whole_stays(self):
        """What the reader does NOT tidy (content/events/README.md says so: the join sentence in a paragraph of its
        own, not a list): a line that heads a list is no heading to Markdown, and taking it out by rule could drop a
        label that still heads other lines. Said here so that a change to it is a decision."""
        res = self.check({
            "a label and its list": (f"To join on Zoom:\n\n- {ID}\n- Passcode 748714\n\nBilingual.", "To join on Zoom:\n\nBilingual."),
            "a label that still heads a line": (f"To join on Zoom:\n\n- {ID}\n- Come ten minutes early\n\nBilingual.",
                                                "To join on Zoom:\n\n- Come ten minutes early\n\nBilingual."),
        })
        self.assertEqual(res[0]["html"], "<p>To join on Zoom:</p>\n<p>Bilingual.</p>\n")

    def test_links_and_line_breaks_stay_whole(self):
        res = self.check({
            "a link beside it": (f"See the [agenda]({AGENDA}). {JOIN}", f"See the [agenda]({AGENDA})."),
            "a link that is the way in": ("Come along. [Join on Zoom](https://us02web.zoom.us/j/85886119524?pwd=abc). See you.", "Come along. See you."),
            "a sentence end inside a link's words": (f"[Questions? Write to us](mailto:a@b.org). {ID}.", "[Questions? Write to us](mailto:a@b.org)."),
            "an address written out": ("Come along. Join at https://us02web.zoom.us/j/1?pwd=a_b. See you.", "Come along. See you."),
            "a picture": (f"![Flyer](flyer.jpg)\n\n{ID}.", "![Flyer](flyer.jpg)"),
            "lines of one paragraph": (f"First line\n{ID}\nPasscode 748714\nLast line", "First line\nLast line"),
            "a line's own two spaces": (f"Line one.  \n{ID}.  \nLine three.", "Line one.  \nLine three."),
            "a blank line too many goes with it, others stay": (f"A.\n\n\nB.\n\n{ID}.\n\n\nC.", "A.\n\n\nB.\n\nC."),
            "a heading with nothing left under it goes too": (f"## How to join\n\n{JOIN}\n\n## What to bring\n\nA pen.", "## What to bring\n\nA pen."),
            "a heading keeps what is left": (f"## How to come\n\n### Online\n\n{ID}.\n\n### In person\n\nThe hall.", "## How to come\n\n### In person\n\nThe hall."),
            "a heading that is itself how to join": (f"{ID}\n---\n\nText stays.", "Text stays."),
            "a rule is no heading": (f"Intro.\n\n{ID}.\n\n---\n\nMore.", "Intro.\n\n---\n\nMore."),
            "an abbreviation ends no sentence": (f"The P.I. & C.P.C. Working Group meets at 12 p. m. on Zoom. {JOIN}",
                                                 "The P.I. & C.P.C. Working Group meets at 12 p. m. on Zoom."),
            "a place's": (f"We meet at St. Paul's Hall. {ID}. See you there.", "We meet at St. Paul's Hall. See you there."),
            "a quote ends a sentence": (f'He said "come along." {ID}.', 'He said "come along."'),
            "in brackets, the sentence goes": ("Come in person, or join on Zoom (meeting ID 123 456 7890, passcode zz65). Bring a pen.", "Bring a pen."),
            "bold": (f"**{ID}. Passcode 748714.** Bring a friend.", "Bring a friend."),
            "a phone's line": (f"Join Zoom Meeting\n\n{ID}\nPasscode: 748714\n\nOne tap mobile\n+13462487799,,85886119524#,,,,*748714# US", "Join Zoom Meeting"),
            "the spaces between its sentences as written": (f"Abre a las 12:45\u00a0p.\u00a0m. hoy. {JOIN_ES} Bilingüe,\u00a0con interpretación.",
                                                            "Abre a las 12:45\u00a0p.\u00a0m. hoy. Bilingüe,\u00a0con interpretación."),
        })
        self.assertIn(f'<a href="{AGENDA}">agenda</a>', res[0]["html"])
        self.assertEqual(res[2]["html"], '<p><a href="mailto:a@b.org">Questions? Write to us</a>.</p>\n')
        self.assertEqual(res[5]["html"], "<p>First line<br>\nLast line</p>\n")
        self.assertEqual(res[8]["html"], "<h3>What to bring</h3>\n<p>A pen.</p>\n")

    def test_a_line_that_cannot_lose_a_sentence_safely_stays_as_written(self):
        """A meeting ID said twice does no harm; half a "**" on the page, or a sentence of the event's own lost, does."""
        same = lambda md: (md, md)  # noqa: E731
        self.check({
            "an emphasis would be left open": same(f"**Join us. {ID}.**"),
            "…over two lines: the paragraph stays": same(f"**Note:\n{ID}.**\n\nEnd."),
            "a bracket would be left open": same(f"(Come along. {ID}.) Bring a pen."),
            "two sentences at an abbreviation's dot, one of them how to join": same(f"Zoom opens at 7:00 p. m. {ID}."),
            "…or one sentence that goes on after it": same(f"Zoom meeting ID 858 8611 9524 at 12 p. m. Central time. Bring a pen."),
            "a fenced block": same(f"```\n{ID}\nkeep\n```"),
            "a table's row": same(f"| What | Value |\n|---|---|\n| Meeting ID | 858 8611 9524 |\n| Room | B |"),
            "a link's definition": same("[Join][z] or come in person.\n\n[z]: https://us02web.zoom.us/j/85886119524"),
        })
        # … but the same words with a small letter after the dot are one sentence: it goes whole
        self.check({"one sentence": (f"Únete por Zoom (ID de reunión 858 8611 9524) a las 12:45 p. m. para el compañerismo. Bilingüe.", "Bilingüe.")})

    def test_a_text_with_nothing_to_take_out_comes_back_to_the_character(self):
        texts = ["", "Hello **world**.  \nA [link](https://x.org/a_b). End\n\n\n- item\n", "Line one\r\nLine two\r\n\r\n- a\r\n- b",
                 "Come in person or join on Zoom, which opens at 12:45 PM for fellowship.", "   indented\n\n\n\n> quote\n",
                 "The meeting is on Zoom. Write to zz@example.org for the link.", HYBRID_EN_ABOUT, HYBRID_ES_ABOUT, ONLINE_EN_ABOUT]
        for md, r in zip(texts, self.got(*texts)):
            with self.subTest(md=md):
                self.assertEqual(r["got"], md)

    def test_the_calendars_plain_reader_is_what_it_was(self):
        """withoutJoinDetails — the calendar text of an event that is over or cancelled, a cancelled event's notice, the
        search — is not this function and did not change: its answers of before round 54."""
        res = self.got(f"Learn to write your story. Join on Zoom (meeting ID 987 654 3210, passcode zz65).",
                       f"Learn to write your story. Bring a pen and paper. Zoom meeting ID 987 654 3210, passcode zz65.",
                       HYBRID_EN, f"- Zoom: {JOIN} It opens at 12:45.\n- A pen.", f"1. Come early.\n2. {JOIN}\n3. Bring a pen.")
        self.assertEqual([r["plain"] for r in res],
                         ["Learn to write your story.", "Learn to write your story. Bring a pen and paper.", HYBRID_EN_ABOUT,
                          "It opens at 12:45.\n- A pen.", "1. Come early.\n2.\n3. Bring a pen."])


# ------------------------------------------------------------------------------------------------- the model
MODEL_JS = r"""
const M = await imp("eleventy/event-page-model.js");
const site = { ...input.site, built: input.now };
const full = { db: { events: { items: input.items, cancelled: input.cancelled }, drive: { items: [] }, pdfs: { items: [] },
                     announcements: { items: [] }, audio_project: {}, articles: { items: [], issues: [] } },
               site, languages: ["en", "es"], presentations: { decks: [], problems: [] }, orientation: { lessons: [] },
               carry: {}, monthlyKeys: [] };
const d = M.eventPageData(full);
const of = (lang) => Object.fromEntries(d.pages.filter((p) => p.lang === lang).map((p) => [p.anchor, {
  past: !!p.ev.past, join: p.m.facts.find((f) => f.k === "join") || null, about: p.m.about, summary: p.m.summary,
  body: p.ev.body, evSummary: p.ev.summary, keys: Object.keys(p.m) }]));
out({ en: of("en"), es: of("es") });
"""
MSITE = {**SPINE_SITE, "url": BASE, "committee_es": "Comité de Prueba", "contact_email": "committee@example.org"}


class TheModel(unittest.TestCase):
    """event-page-model.js on the made-up events: the Details' join row and the text beside it."""
    r: dict = {}

    def setUp(self):
        if not TheModel.r:
            items, cancelled = made_up_events()
            TheModel.r = run_js(self, MODEL_JS, now=NOW, data={"items": items, "cancelled": cancelled, "site": MSITE, "now": NOW})

    def page(self, lang: str, slug: str) -> dict:
        return TheModel.r[lang][slug]

    def test_the_row_shows_the_passcode_with_a_link_or_a_meeting_id(self):
        for lang in ("en", "es"):
            for slug, href, mid in (("pc-hybrid", "https://us02web.zoom.us/j/9876543210?pwd=zzz", "987 654 3210"),
                                    ("pc-online", "https://us02web.zoom.us/j/5554443333?pwd=zzz", "555 444 3333"),
                                    ("pc-link", "https://us02web.zoom.us/j/2223334444?pwd=zzz", ""),
                                    ("pc-id", "", "333 444 5555"), ("pc-bare", "", "444 555 6666"),
                                    ("pc-only", "https://us02web.zoom.us/j/6667778888?pwd=zzz", "666 777 8888"),
                                    ("pc-plain", "https://us02web.zoom.us/j/8889990000?pwd=zzz", "888 999 0000")):
                with self.subTest(lang=lang, slug=slug):
                    j = self.page(lang, slug)["join"]
                    self.assertIsNotNone(j)
                    self.assertEqual((j["href"], j["id"], j["passcode"]), (href, mid, PC[slug[3:]]))
        # held at a place too, the row says where it is held online ("-": no platform named — "Online")
        self.assertEqual([self.page("en", s)["join"]["platform"] for s in ("pc-hybrid", "pc-online", "pc-id", "pc-bare")],
                         ["Zoom", "", "", "-"])

    def test_never_alone_never_once_it_is_over(self):
        for lang in ("en", "es"):
            # the link is shared on request: no link, no meeting ID — the row asks for the link and shows no passcode
            ask = self.page(lang, "pc-ask")
            self.assertEqual((ask["join"]["passcode"], ask["join"]["href"], ask["join"]["id"]), ("", "", ""))
            self.assertIsNotNone(ask["join"]["ask"])
            self.assertIsNone(ask["about"])
            # over: no row at all, no `about` — its summary without how to join, as before
            past = self.page(lang, "pc-past")
            self.assertTrue(past["past"])
            self.assertEqual((past["join"], past["about"]), (None, None))
            self.assertEqual(past["summary"], "A talk on Zoom.", "what its page prints: no meeting ID, no passcode")
        # a cancelled event has no page in the plan: its notice is another template (ThePages)
        self.assertNotIn("pc-off", TheModel.r["en"])
        self.assertNotIn(PC["off"], json.dumps(TheModel.r))
        # in the whole model: a passcode only as a join row's own, each one once in a language
        for lang in ("en", "es"):
            rows = [p["join"]["passcode"] for p in TheModel.r[lang].values() if p["join"] and p["join"]["passcode"]]
            self.assertEqual(sorted(rows), sorted(PC[k] for k in ("hybrid", "online", "link", "id", "bare", "only", "plain")))

    def test_the_text_without_how_to_join_only_beside_a_complete_row(self):
        en, es = self.page("en", "pc-hybrid"), self.page("es", "pc-hybrid")
        self.assertEqual((en["about"]["body"], es["about"]["body"]), (HYBRID_EN_ABOUT, HYBRID_ES_ABOUT))
        self.assertEqual((en["body"], es["body"]), (HYBRID_EN, HYBRID_ES), "the event's own text is untouched")
        self.assertEqual(self.page("en", "pc-online")["about"]["body"], ONLINE_EN_ABOUT)
        self.assertEqual(self.page("en", "pc-link")["about"]["body"], "A talk on Zoom. Bring a friend.")
        self.assertEqual(self.page("en", "pc-id")["about"]["body"], "A talk on Zoom.")
        self.assertEqual(self.page("en", "pc-bare")["about"]["body"], "A talk at the hall, and on Zoom too.")
        # its whole text said how to join: nothing is left (the page then prints no text)
        self.assertEqual(self.page("en", "pc-only")["about"], {"body": "", "summary": ""})
        # a record with a summary and no text of its own: the summary, the same way — in each language
        self.assertEqual(self.page("en", "pc-plain")["about"], {"body": "", "summary": "A talk on Zoom. Bring a friend."})
        self.assertEqual(self.page("es", "pc-plain")["about"], {"body": "", "summary": "Una charla por Zoom. Trae a alguien."})
        for lang in ("en", "es"):
            for slug in ("pc-hybrid", "pc-online", "pc-link", "pc-id", "pc-bare", "pc-only", "pc-plain"):
                with self.subTest(lang=lang, slug=slug):
                    about = self.page(lang, slug)["about"]
                    self.assertNotIn(PC[slug[3:]], about["body"] + about["summary"])
                    self.assertNotRegex(about["body"] + about["summary"], r"(?i)meeting id|id de reuni[oó]n|passcode|c[oó]digo de acceso")

    def test_an_event_without_the_line_is_as_it_was(self):
        for lang in ("en", "es"):
            p = self.page(lang, "pc-none")
            self.assertEqual((p["join"]["passcode"], p["join"]["id"]), ("", "777 888 9999"))
            self.assertIsNone(p["about"], "the page prints its text as it is written")
            self.assertIn(f"passcode {PC['none']}.", p["body"])
            self.assertIn("about", p["keys"])


# ------------------------------------------------------------------------------------------------- the pages
BUILD_JS = r"""
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r54-pc-"));
try {
  const elev = new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js" });
  const pages = await elev.toJSON();
  out(Object.fromEntries(pages.filter((p) => p.url).map((p) => [p.url, p.content])));
} finally { fs.rmSync(dir, { recursive: true, force: true }); }
"""


def build(case: unittest.TestCase, items: list[dict], cancelled: list[dict]) -> dict:
    """The WHOLE site (no ONLY) built from these events alone (SITE_DATA: never the day's data; What's New and the
    feeds list them too) at NOW → {address: what the build writes there} — every page, calendar file, feed, index."""
    tmp = Path(tempfile.mkdtemp(prefix="gv-r54-pc-data-"))
    try:
        (tmp / "events.json").write_text(json.dumps({"updated": NOW, "items": items, "cancelled": cancelled}), encoding="utf-8")
        (tmp / "whatsnew.json").write_text(json.dumps({"updated": NOW, "fixture": False, "items": [
            {**i, "wn_date": i.get("first_seen") or NOW} for i in items]}), encoding="utf-8")
        return run_js(case, BUILD_JS, timeout=900, now=NOW,
                      env={"SITE_DATA": str(tmp), "CONTENT_EVENTS": str(tmp / "none"), "SITE_URL": BASE, "STRICT_BUILD": "",
                           "LASTMOD": "", "I18N_STRICT": "1", "ONLY": ""})
    finally:
        shutil.rmtree(tmp, True)


def main_of(page: str) -> str:
    return page[page.index('<main id="main"'):page.index("</main>")]


def plain(fragment: str) -> str:
    t = re.sub(r"<(script|style|template)\b.*?</\1>|<svg\b.*?</svg>", " ", fragment, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


def join_row(page: str) -> str:
    facts = page[page.index('aria-labelledby="evp-facts-h"'):]
    facts = facts[:facts.index("</section>")]
    m = re.search(r'<div class="evp-fact-join">.*?</dd>', facts, re.S)
    return m.group(0) if m else ""


ABOUT_TEXT = re.compile(r'<(div|p) class="evp-text[^"]*"[^>]*>.*?</\1>', re.S)
CODE_SPAN = ('<span class="evp-fact-code">{label} <span class="inline-block whitespace-nowrap font-mono font-medium text-ink" '
             'translate="no" data-nosnippet>{code}</span></span>')
LABELS = {"": ("Passcode", "Meeting ID"), "/es": ("Código de acceso", "ID de reunión")}


class Seen(HTMLParser):
    """Each piece of text people read on a page → (the text, inside an element with data-nosnippet?) — never a
    script's, a style's or a template's."""

    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, bool]] = []
        self.nodes: list[tuple[str, bool]] = []

    def handle_starttag(self, tag, attrs):
        if tag in self.VOID:
            return
        inside = bool(self.stack and self.stack[-1][1]) or any(k == "data-nosnippet" for k, _ in attrs)
        self.stack.append((tag, inside))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if any(t in ("script", "style", "template") for t, _ in self.stack):
            return
        self.nodes.append((data, bool(self.stack and self.stack[-1][1])))


def seen(page: str) -> list[tuple[str, bool]]:
    p = Seen()
    p.feed(page)
    return p.nodes


class ThePages(unittest.TestCase):
    """The whole site from the made-up events, with their `passcode` and without it: what the line changes."""
    a: dict = {}
    b: dict = {}
    # the pages of the events to come whose Details' row is complete — their own pages, in both languages
    OWN = ("pc-hybrid", "pc-online", "pc-link", "pc-id", "pc-bare", "pc-only", "pc-plain")

    def setUp(self):
        if not ThePages.a:
            items, cancelled = made_up_events()
            ThePages.a = build(self, items, cancelled)
            ThePages.b = build(self, without_the_field(items), without_the_field(cancelled))

    def own(self) -> list[str]:
        return [f"{pre}/events/{slug}/" for slug in self.OWN for pre in ("", "/es")]

    def test_the_build_is_whole(self):
        a = ThePages.a
        for url in ("/", "/es/", "/events/", "/es/events/", "/events.ics", "/es/events.ics", "/search-index.json",
                    "/es/search-index.json", "/llms.txt", "/es/llms.txt", "/feed.xml", "/es/feed.xml", "/sitemap.xml",
                    "/whats-new/", "/status/", "/meetings/", "/monthly/", "/events/pc-past/", "/events/pc-off/", "/es/events/pc-off/",
                    "/events/pc-none/", "/events/pc-ask/", *self.own()):
            with self.subTest(url=url):
                self.assertIn(url, a)
        self.assertGreater(len(a), 150, "every template of the site, not a few of them")
        # the made-up events are everywhere events go: the list, the calendars, What's New, the feeds, the search
        for url in ("/events/", "/events.ics", "/whats-new/", "/feed.xml", "/search-index.json", "/sitemap.xml"):
            with self.subTest(lists=url):
                self.assertIn("pc-hybrid", a[url])

    def test_only_the_events_own_pages_differ(self):
        """The same site with the line and without it, output by output: every calendar file, list, card, feed, index
        and text file is the same to the byte — the passcode is in no place where it was not before."""
        a, b = ThePages.a, ThePages.b
        self.assertEqual(sorted(a), sorted(b))
        self.assertEqual(sorted(u for u in a if a[u] != b[u]), sorted(self.own()))

    def test_on_its_own_page_the_line_and_the_text_and_nothing_else(self):
        a, b = ThePages.a, ThePages.b
        for slug in self.OWN:
            code = PC[slug[3:]]
            for pre in ("", "/es"):
                url = f"{pre}/events/{slug}/"
                with self.subTest(url=url):
                    span = CODE_SPAN.format(label=LABELS[pre][0], code=html.escape(code))
                    # one more line in the Details' "Join online" row, after the link and the meeting ID
                    row = join_row(a[url])
                    self.assertTrue(row.endswith(span + "      </dd>"), row[-400:])
                    self.assertEqual(a[url].count(span), 1)
                    # (what the line adds to the page: itself — or, for the file that gives a meeting ID and its
                    # passcode and no more, the whole row: without the passcode such a page had none)
                    added = span
                    if slug == "pc-bare":
                        self.assertEqual(join_row(b[url]), "")
                        added = re.search(r'    <div class="evp-fact-join">.*?</dd>\n    </div>', a[url], re.S).group(0)
                        self.assertIn(CODE_SPAN.format(label=LABELS[pre][1], code="444 555 6666") + span, added)
                    else:
                        self.assertEqual(join_row(b[url]), row.replace(span, ""), "the row as before, plus its last line")
                    self.assertEqual(a[url].count(added), 1)
                    # its head (title, description, share card, structured data) and its hero (Join, the calendar
                    # links and the calendar file's text) are the same, byte for byte
                    head = lambda p: p[:p.index("</head>")]  # noqa: E731
                    hero = lambda p: p[p.index('<main id="main"'):p.index('<nav class="evp-crumbs"')]  # noqa: E731
                    self.assertEqual((head(a[url]), hero(a[url])), (head(b[url]), hero(b[url])))
                    if slug == "pc-only":
                        # (its whole text said how to join: the page has no "About" card any more)
                        self.assertNotIn('id="evp-about-h"', a[url])
                        self.assertIn('id="evp-about-h"', b[url])
                        continue
                    # the page with what the line adds taken out and both "About" texts set aside is the page of
                    # before, byte for byte: every other row of Details, Share, the cards under it, the foot
                    self.assertEqual(len(ABOUT_TEXT.findall(a[url])), 1)
                    self.assertEqual(ABOUT_TEXT.sub("<ABOUT>", a[url].replace(added, "")), ABOUT_TEXT.sub("<ABOUT>", b[url]))
                    # "About this event": the sentence that says how to join is gone — it was there before
                    text_a, text_b = plain(ABOUT_TEXT.search(a[url]).group(0)), plain(ABOUT_TEXT.search(b[url]).group(0))
                    self.assertIn(code, text_b)
                    self.assertNotIn(code, text_a)
                    self.assertNotRegex(text_a, r"(?i)meeting id|id de reuni[oó]n|passcode|c[oó]digo de acceso")
        # the texts themselves
        en = plain(ABOUT_TEXT.search(a["/events/pc-hybrid/"]).group(0))
        self.assertEqual(en, plain(re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", HYBRID_EN_ABOUT)))
        self.assertIn("or join on Zoom, which opens at 12:45 PM for fellowship.", en)
        es = plain(ABOUT_TEXT.search(a["/es/events/pc-hybrid/"]).group(0))
        self.assertIn("o únete por Zoom, que abre a las 12:45 p. m. para el compañerismo. Bilingüe, con interpretación", es)
        about = ABOUT_TEXT.search(a["/events/pc-online/"]).group(0)
        self.assertEqual(re.findall(r"<li>(.*?)</li>", about), ["A pen.", "It opens ten minutes early.", "This month's issue."])
        self.assertRegex(about, r"11\sAM Central<br>\s*10\sAM Mountain")
        self.assertIn(f'<a href="{AGENDA}"', ABOUT_TEXT.search(a["/events/pc-hybrid/"]).group(0))
        self.assertEqual(plain(ABOUT_TEXT.search(a["/events/pc-plain/"]).group(0)), "A talk on Zoom. Bring a friend.")
        self.assertEqual(plain(ABOUT_TEXT.search(a["/es/events/pc-plain/"]).group(0)), "Una charla por Zoom. Trae a alguien.")

    def test_never_quoted_never_translated_and_on_paper_as_the_meeting_id(self):
        a = ThePages.a
        for slug in self.OWN:
            code = PC[slug[3:]]
            for pre in ("", "/es"):
                url = f"{pre}/events/{slug}/"
                with self.subTest(url=url):
                    # what people read of it on the page: once, in Details, inside data-nosnippet
                    said = [(t, quiet) for t, quiet in seen(a[url]) if code in t]
                    self.assertEqual(said, [(code, True)])
                    row = join_row(a[url])
                    spans = re.findall(r'<span class="evp-fact-code">([^<]*)<span class="([^"]*)" translate="no" data-nosnippet>([^<]*)</span></span>', row)
                    self.assertEqual(spans[-1][0].strip(), LABELS[pre][0])
                    if len(spans) == 2:
                        # (the meeting ID's line and the passcode's are one markup: on the screen and on paper alike)
                        self.assertEqual(spans[0][0].strip(), LABELS[pre][1])
                        self.assertEqual(spans[0][1], spans[1][1])
                    for cls in ("print:hidden", "sr-only", "hidden"):
                        self.assertNotIn(cls, spans[-1][1].split())
                    # every data-nosnippet of the page is on a span (Google honours it on span, div and section)
                    self.assertEqual(set(re.findall(r"<(\w+)\b[^>]*\sdata-nosnippet", main_of(a[url]))) - {"span", "a", "div"}, set())

    def test_no_machine_copy_has_it(self):
        """The head of every page, every structured-data block, the search index, llms.txt, the feeds and the sitemap:
        none of the passcodes, with the line or without it (they never had the text's sentence either)."""
        for name, r in (("with the line", ThePages.a), ("without", ThePages.b)):
            for url, content in r.items():
                copies = [content] if re.search(r"(search-index\.json|llms\.txt|feed\.xml|sitemap\.xml|opensearch\.xml|\.webmanifest|build\.json)$", url) else []
                if content.lstrip()[:15].lower().startswith(("<!doctype html", "<html")):
                    copies.append(content.split("</head>", 1)[0])
                    copies += re.findall(r'<script type="application/ld\+json">(.*?)</script>', content, re.S)
                    copies += re.findall(r'data-share-(?:text|title)="([^"]*)"', content)
                for code in PC.values():
                    for c in copies:
                        self.assertNotIn(code, c, f"{name}: {url}")
                        self.assertNotIn(html.escape(code), c, f"{name}: {url}")

    def test_the_calendars_keep_the_texts_sentence_and_get_no_line_of_their_own(self):
        a, b = ThePages.a, ThePages.b
        ics = [u for u in a if u.endswith(".ics")]
        self.assertGreaterEqual(len(ics), 4)
        for url in ics:
            self.assertEqual(a[url], b[url], url)
        en = a["/events.ics"].replace("\r\n ", "")
        # the sentence of the text, as before — "Meeting ID …, passcode …." — once for each event to come
        for slug in ("hybrid", "id", "bare", "only", "none"):
            with self.subTest(slug=slug):
                self.assertEqual(en.count(PC[slug]), 1)
                self.assertRegex(en, r"passcode " + re.escape(PC[slug]) + r"\.")
        # … and no line of its own in the entry of any of the made-up events, in either language (the committee
        # meeting's own entries may have one, from the settings — its own, older wiring: not read here)
        for url in ("/events.ics", "/es/events.ics"):
            mine = [blk for blk in a[url].replace("\r\n ", "").split("BEGIN:VEVENT")[1:] if "UID:ev-manual-pc-" in blk]
            self.assertGreaterEqual(len(mine), 9, url)
            for blk in mine:
                with self.subTest(calendar=url, entry=re.search(r"UID:(\S+)", blk).group(1)):
                    self.assertNotRegex(blk, r"(?:Passcode|Código de acceso): ")
        # (the Google and Outlook links and the .ics download of its own page: the same text — in both builds alike)
        page = a["/events/pc-hybrid/"]
        self.assertIn(f"passcode {PC['hybrid']}.", html.unescape(re.search(r'data-cm-ics="([^"]*)"', page).group(1)))
        self.assertEqual(re.findall(r'data-cm-ics="[^"]*"|href="https://(?:calendar\.google\.com|outlook\.live\.com)[^"]*"', page),
                         re.findall(r'data-cm-ics="[^"]*"|href="https://(?:calendar\.google\.com|outlook\.live\.com)[^"]*"', b["/events/pc-hybrid/"]))

    def test_not_once_it_is_over_not_on_a_cancelled_notice_not_alone(self):
        a, b = ThePages.a, ThePages.b
        for pre in ("", "/es"):
            with self.subTest(lang=pre or "/en"):
                # over: no "Join online" row, no passcode anywhere on the page
                past = a[f"{pre}/events/pc-past/"]
                self.assertEqual(join_row(past), "")
                self.assertNotIn(PC["past"], past)
                self.assertNotIn("111 222 3333", plain(main_of(past)))
                self.assertIn("evp-banner is-past", past)
                # cancelled: its notice, as before — no Details, no passcode
                off = a[f"{pre}/events/pc-off/"]
                self.assertNotIn(PC["off"], off)
                self.assertNotIn("evp-fact-code", off)
                self.assertNotIn("evp-facts-h", off)
                # its link shared on request: the row asks for it by e-mail, and shows no passcode
                ask = a[f"{pre}/events/pc-ask/"]
                self.assertIn("data-ev-ask", join_row(ask))
                self.assertNotIn(PC["ask"], ask)
                # an event without the line: its page as before round 54 — the text's own sentence, kept out of
                # search snippets, and no passcode line in Details
                none = a[f"{pre}/events/pc-none/"]
                self.assertNotIn(LABELS[pre][0] + " <span", join_row(none))
                self.assertIn(f"<span data-nosnippet>{PC['none']}</span>", ABOUT_TEXT.search(none).group(0))
                for url in (f"{pre}/events/pc-past/", f"{pre}/events/pc-off/", f"{pre}/events/pc-ask/", f"{pre}/events/pc-none/"):
                    self.assertEqual(a[url], b[url], url)
        # and in the whole build: the passcodes of the cancelled event and of the one whose link is on request are in
        # no output at all (a cancelled event's calendar entry says no way to join; the other's text says none) —
        # and the one of the event that is over only where its text's own sentence already was without the line
        # (never its page, never a calendar file)
        where = lambda r, code: sorted(u for u, c in r.items() if code in c or html.escape(code) in c)  # noqa: E731
        for code in (PC["off"], PC["ask"]):
            self.assertEqual(where(a, code), [], code)
        self.assertEqual(where(a, PC["past"]), where(b, PC["past"]))
        self.assertEqual([u for u in where(a, PC["past"]) if u.endswith(".ics") or "/events/" in u], [])


# ------------------------------------------------------------------------------------------------- the committee's files
FOUR = sorted(FOLDER.glob("2027-01-09-pi-cpc-technology-and-grapevine.md")) \
    + sorted(FOLDER.glob("2027-01-*-neta65-gsr-dcm-orientation-*.md"))
# the sentence as content/events/README.md writes it: "… passcode 012345." / "… código de acceso 012345."
SAID = {"en": re.compile(r"\bpasscode (\S+?)\.(?=\s|$)"), "es": re.compile(r"\bcódigo de acceso (\S+?)\.(?=\s|$)")}
LANGUAGE = {"en": "English", "es": "Spanish"}
# What a failure tells the committee to do — never with a passcode in it: the Code check's log is public
SAME = ("write the same passcode in the file's `passcode:` line and in the sentence of its text that says it, in "
        'English and in Spanish (content/events/README.md, "Online events": "Keep the sentence in the text")')
KEEP = ("keep the sentence that says the passcode in the file's text, in English and in Spanish, with the passcode of "
        "its `passcode:` line — in a long text before what matters less: Add to calendar and the calendar feeds take "
        'the passcode from the text\'s first 400 characters (content/events/README.md, "Online events": "Keep the '
        'sentence in the text")')


def texts_without(it: dict, code: str) -> list[str]:
    """The texts of an event (event_texts) that do not say `code` at all, by the words a failure names them by."""
    return [where for where, text in event_texts(it).items() if code not in text]


def event_texts(it: dict) -> dict[str, str]:
    """An event's texts as the sync reads its file (announcements.parse_event), each under the words a failure names
    it by: the description and its start that the calendars get — the first 400 characters, as plain words —, in the
    file's language and, where the file writes it (`summary_es:` / `summary_en:`), in the other."""
    own = it["extra"].get("own_i18n") or {}
    out = {}
    for lang in ("en", "es"):
        mine = lang == it["lang"]
        body = it["extra"]["body_md"] if mine else (own.get("body_md") or {}).get(lang)
        teaser = it["summary"] if mine else (own.get("summary") or {}).get(lang)
        if body:
            out[f"its {LANGUAGE[lang]} text"] = body
        if teaser:
            out[f"the first 400 characters of its {LANGUAGE[lang]} text (what the calendars get)"] = teaser
    return out


def says_another_passcode(text: str, code: str) -> bool:
    """A text says a passcode that is not `code`. "Says a passcode":
      * as scripts/sync/weekly_open.py reads one from a page (PASS_RE: "passcode", "pass code", "password",
        "contraseña", "código de acceso", then "is" / ":" or nothing, then a run of Zoom's alphabet) — a run that
        holds a digit, as Zoom's own codes do ("the passcode is sent by e-mail" says none); the sentence's full stop
        and an emphasis's ** or _ around the run are not part of it — ONE full stop, never another character:
        "Passcode: 2468137" on a line of its own is not the line's "246813" (round 54's fifth review: any one more
        character was forgiven, a digit too) —, and the `pwd=` of a meeting link is no passcode;
      * in the README's own sentence ("… passcode X." / "… código de acceso X.": SAID) any X, with a digit or not —
        but the words that end such a sentence without being a code ("Use the passcode below.": weekly_open.py
        PASS_WORDS)."""
    def other(run: str) -> bool:      # (a run of characters after the word: not `code`, however it is set off)
        return code not in (run, run[:-1] if run.endswith(".") else run, run.rstrip("."), run.strip("*_"), run.strip("*_."))

    text = text or ""
    for m in W.PASS_RE.finditer(text):
        if not m.group(0).lower().startswith("pwd") and any(c.isdigit() for c in m["code"]) and other(m["code"]):
            return True
    return any(other(x) and x.strip("*_").lower() not in W.PASS_WORDS for said in SAID.values() for x in said.findall(text))


class TheFiles(unittest.TestCase):
    """The four files of January 2027, every file with the line, and the folder."""

    def test_the_four_files_have_the_line_and_the_sentence(self):
        """The four files of January 2027 — found by their names (FOUR) —: each has the line, in quotes, right under
        `meeting_id:`, beside its link and its meeting ID, and the sentence that says the passcode is still in its
        text — once in English, once in Spanish, and within the calendars' first 400 characters. (That the sentence
        says the LINE's passcode is asked of every file with the line: the check below.) The files go one by one —
        the Status page offers a file for deletion once its event ended more than 90 days ago: the P.I./C.P.C. one
        first, in April 2027, the last orientation in May — and a passcode may change, in the line and in the
        sentences together (content/events/README.md): neither turns this check red. A failure names the file and
        says what to do, and prints no passcode."""
        if not FOUR:
            self.skipTest("the four files of January 2027 are gone (the Status page offers a file for deletion once "
                          "its event ended more than 90 days ago)")
        for f in FOUR:
            name = f"content/events/{f.name}"
            head = A.read_text(f).split("\n---\n", 1)[0]
            lines = head.split("\n")
            it = A.parse_event(f, CHI)
            x = it["extra"]
            with self.subTest(file=f.name):
                # in quotes, right under meeting_id:
                at = next(i for i, ln in enumerate(lines) if ln.startswith("meeting_id:"))
                m = re.fullmatch(r'passcode: "([A-Za-z0-9@*_.\-]{1,10})"', lines[at + 1])
                self.assertIsNotNone(m, f"{name}: the line right under `meeting_id:` must be the passcode, in quotes — "
                                        'passcode: "012345" (content/events/README.md, "Online events")')
                self.assertEqual(x.get("passcode"), m.group(1))
                self.assertNotIn("line_problems", x)
                self.assertTrue(x.get("online_url") and x.get("meeting_id"))
                # the sentence is still in the text, once, in both languages — and within the calendars' first 400
                # characters
                texts = {"en": (x["body_md"], it["summary"]), "es": (x["own_i18n"]["body_md"]["es"], x["own_i18n"]["summary"]["es"])}
                keep = ('content/events/README.md, "Online events": "Keep the sentence in the text" (the calendars '
                        "take the passcode from there)")
                for lang, (body, teaser) in texts.items():
                    said = len(SAID[lang].findall(body))
                    self.assertEqual(said, 1, f"{name}: its {LANGUAGE[lang]} text must say the passcode once, in a "
                                              'sentence of the form "Meeting ID 987 654 3210, passcode 012345." / "ID de '
                                              f'reunión 987 654 3210, código de acceso 012345." — it does so {said} times: {keep}')
                    said = len(SAID[lang].findall(teaser))
                    self.assertEqual(said, 1, f"{name}: the first 400 characters of its {LANGUAGE[lang]} text (what the "
                                              f"calendars get) must say the passcode once — they do so {said} times: put "
                                              f"how to join before what matters less; {keep}")

    def test_no_file_says_another_passcode_than_its_line(self):
        """content/events/README.md: "If the passcode changes, change it in the line and in the sentence, in both
        languages: the Code check compares each file's line with its own text." EVERY file of the folder that has the
        line — the next Zoom event's too, not the four of January 2027 alone (round 54's fourth review: a new file
        whose line said one passcode and whose text another passed) —: wherever its text says a passcode, in English
        or in Spanish, in the description or in its start that the calendars get, it is the line's. And each of
        those texts SAYS the line's passcode ("Keep the sentence in the text": the calendars take the passcode from
        there — round 54's fifth review: a file with the line whose Spanish text, or whose whole text, left the
        sentence out passed, its page showing the passcode and its calendar entries none). A text the file does not
        write (no `summary_es:`) is not asked for. A failure names the file, says where its text says another, or
        none, and what to do, and prints no passcode."""
        seen = 0
        for f in A.content_files(FOLDER):
            try:
                it = A.parse_event(f, CHI)
            except ValueError:
                continue                      # (tests/test_content_events.py names such a file)
            code = it["extra"].get("passcode")
            if not code:
                continue
            seen += 1
            with self.subTest(file=f.name):
                other = [where for where, text in event_texts(it).items() if says_another_passcode(text, code)]
                self.assertEqual(other, [], f"content/events/{f.name} says another passcode than its `passcode:` line "
                                            f"there — {SAME}")
                self.assertEqual(texts_without(it, code), [], f"content/events/{f.name} does not say the passcode of "
                                                              f"its `passcode:` line there — {KEEP}")
        if not seen:
            self.skipTest("no content/events file has a `passcode:` line")

    def test_the_check_of_every_file_on_files_of_its_own(self):
        """says_another_passcode, texts_without and event_texts on made-up files, so that the check above cannot go
        blind: a passcode that differs in English only, in Spanish only, or only where Markdown hides it from the
        description's own words (the calendars' plain words show it), is seen; the line's own passcode is not, however
        it is written — with ONE full stop after it, never with another character more or less. A text that leaves the
        sentence out, or says it after the calendars' first 400 characters, is named; a file with no Spanish text of
        its own is asked for its English text alone."""
        es = "summary_es: |\n  Un evento.\n\n  ID de reunión 987 654 3210, código de acceso {}.\n"
        en = "An event.\n\nMeeting ID 987 654 3210, passcode {}."
        head = 'lang: en\n' + ROOM + 'passcode: "zq65x9"\n'

        def where(body: str, spanish: str = "") -> list[str]:
            it = parse(head + spanish, body)
            self.assertEqual(it["extra"].get("passcode"), "zq65x9")
            return [w for w, text in event_texts(it).items() if says_another_passcode(text, "zq65x9")]

        english = ["its English text", "the first 400 characters of its English text (what the calendars get)"]
        spanish = ["its Spanish text", "the first 400 characters of its Spanish text (what the calendars get)"]
        self.assertEqual(where(en.format("zq65x9"), es.format("zq65x9")), [])
        self.assertEqual(where(en.format("zq65x8"), es.format("zq65x9")), english)
        self.assertEqual(where(en.format("zq65x9"), es.format("zq65x8")), spanish)
        self.assertEqual(where(en.format("zq65x8"), es.format("zq65x8")), english + spanish)
        self.assertEqual(where("An event.\n\nMeeting ID 987 654 3210, **passcode** zq65x8."), english[1:], "in the calendars' words only")
        self.assertEqual(where("An event. " + "More about it. " * 30 + "Passcode: zq65x8"), english[:1], "after the calendars' cut")

        # a text that does not say the line's passcode at all
        def silent(body: str, spanish: str = "") -> list[str]:
            return texts_without(parse(head + spanish, body), "zq65x9")

        self.assertEqual(silent(en.format("zq65x9"), es.format("zq65x9")), [])
        self.assertEqual(silent(en.format("zq65x9")), [], "a file with no Spanish text of its own")
        self.assertEqual(silent(en.format("zq65x9"), "summary_es: |\n  Un evento.\n"), spanish)
        self.assertEqual(silent("An event.", "summary_es: |\n  Un evento.\n"), english + spanish)
        self.assertEqual(silent("An event. " + "More about it. " * 30 + "\n\nMeeting ID 987 654 3210, passcode zq65x9.",
                                es.format("zq65x9")), english[1:], "after the calendars' cut")
        # the line's own passcode, as a text may write it — and words that are no passcode
        for said in ("Passcode: zq65x9", "the passcode is zq65x9.", "passcode **zq65x9**.", "**Meeting ID 987 654 3210, passcode zq65x9.**",
                     "(pass code zq65x9)", "Use the passcode below.", "Passcode: see the flyer.", "The password is sent by e-mail.",
                     "[Join](https://us02web.zoom.us/j/9876543210?pwd=Ab12cd34) with passcode zq65x9."):
            with self.subTest(said=said):
                self.assertFalse(says_another_passcode(said, "zq65x9"))
        for said in ("Passcode: zq65x8", "the passcode is 748715.", "Contraseña: zq65x8", "código de acceso zq65x8.", "passcode zq65x99.",
                     "Meeting ID 987 654 3210, passcode serenity.", "ID de reunión 987 654 3210, código de acceso serenidad.",
                     # one character more, or one less, where no full stop follows (round 54's fifth review)
                     "Passcode: zq65x97", "Passcode: zq65x97\n\nMore.", "Contraseña: zq65x97, y más.", "(passcode zq65x97)",
                     "Passcode: zq65x", "Contraseña: zq65x", "the passcode is zq65x9a"):
            with self.subTest(said=said):
                self.assertTrue(says_another_passcode(said, "zq65x9"))
        self.assertFalse(says_another_passcode("passcode ab12.. More.", "ab12."), "a passcode that ends in a full stop of its own")

    def test_the_town_hall_that_is_over_has_none(self):
        f = FOLDER / "2026-11-10-neta65-delegate-town-hall.md"
        if not f.exists():
            self.skipTest("the town hall's file is gone")
        self.assertNotIn("passcode", A.read_front_matter(f)[0])
        self.assertNotIn("passcode", A.parse_event(f, CHI)["extra"])

    def test_no_file_has_a_passcode_line_the_site_cannot_use(self):
        """A `passcode:` written without its quotes, with a character or a length no Zoom passcode has, or in a file
        with no link and no meeting ID is left out of the site (and listed on /status/): said here the moment the file
        is saved."""
        bad = {}
        for f in A.content_files(FOLDER):
            try:
                meta, _body = A.read_front_matter(f)
            except ValueError:
                continue                      # (tests/test_content_events.py names such a file)
            online = A.clean_text(meta.get("online_url") or meta.get("zoom"))
            _code, problem = A.event_passcode(meta, bool(online or A.clean_text(meta.get("meeting_id"))))
            if problem:
                bad[f"content/events/{f.name}"] = problem
        self.assertEqual(bad, {}, "fix these content/events files (content/events/README.md, \"Online events\")")


class TheGuides(unittest.TestCase):
    """The guides say the line: when to add it, that it needs quotes, what the page does with it, that the sentence
    stays in the text for the calendars."""

    def test_the_guides_say_the_line(self):
        readme = (FOLDER / "README.md").read_text(encoding="utf-8")
        howto = (ROOT / "how-to" / "flyers-and-events.md").read_text(encoding="utf-8")
        schema = (ROOT / "docs" / "DATA_SCHEMA.md").read_text(encoding="utf-8")
        for name, text in (("content/events/README.md", readme), ("how-to/flyers-and-events.md", howto)):
            with self.subTest(guide=name):
                self.assertRegex(text, r'passcode: "\d+"')
                self.assertRegex(text, r"(?i)in quotes")
                self.assertRegex(text, r"(?i)Details")
                self.assertRegex(text, r"(?i)calendars")
        self.assertIn("`passcode`", schema)
        self.assertRegex(readme, r"## Online events: `online_url`, `meeting_id` and `passcode`")
        self.assertRegex(howto, r"\| `passcode` \(since round 54\)")
        # no guide still says an event file has no line for it, or that the line does nothing
        for name, text in (("content/events/README.md", readme), ("how-to/flyers-and-events.md", howto)):
            with self.subTest(guide=name):
                self.assertNotIn("an event file has no line for it", text)
                self.assertNotRegex(text, r"These are silently ignored:[^.]*`passcode:`")


if __name__ == "__main__":
    unittest.main()
