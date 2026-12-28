"""Committee-written content that lives in the repository (edited on github.com):

  content/bulletin/*.md       → data/raw/announcements.json   (kind "announcement": the /bulletin/ page)
  content/events/*.md         → data/raw/manual_events.json   (kind "event")

(The bulletin was called "Announcements" until 2026-09: the data file, the kind and the item ids
"ann:…" kept that name, so nothing already on the site changes identity. A post saved in the old
content/announcements/ folder still shows; /status/ asks for it to be moved to content/bulletin/.)

Each file is Markdown with a small YAML header ("front matter"), e.g.

    ---
    title: Welcome, new GVRs and RLVs!
    date: 2027-01-10
    publish: 2027-01-10     # optional — not on the site before this day (it appears with that morning's update)
    expires: 2027-03-31     # optional — hidden after this date
    pinned: false           # optional — keep at the top
    ---
    Write in English **or** Spanish — the site translates automatically.

A bulletin post needs no header at all: without `title:` the title is the first line when it is a
heading ("# Welcome"), else the first "# " heading, else the file name ("welcome-new-GVRs.md" →
"Welcome new GVRs"); without `date:` the date is the one the file name starts with
("2027-01-10-welcome.md"), else its `publish:` day, else the day the post first appeared on the site.
`publish:` schedules a post (`extra.publish`): build_data leaves it out of the site data until that day
in Central time and lists it in status.json `scheduled` meanwhile — timing, not secrecy: the file itself
is public in the repository from the moment it is saved. Simple HTML is turned
into Markdown (<b>, <i>, <a href>, <br>, <img>, headings, lists) and the rest of it is taken out —
scripts and styles with everything inside them. Pictures and documents (.jpg .jpeg .png .gif .webp
.pdf) saved next to the posts are published at /bulletin/files/ (eleventy.config.js), and a post's
links to them — ![Flyer](flyer.jpg), [the form](Sign-up form.pdf), `image: flyer.jpg` — are pointed
there.

Events use `title, start, end, location, url` (+ optional `online_url`, `meeting_id`, `passcode`, `online`, `contact`,
`flyer`, `image`).
`start:` / `end:` must be whole dates: one without its year ("January 10" — it would land in THIS year, maybe
already past; "3/14/27": a year in two digits), without its day, or a time alone (an unquoted "start: 19:00" is
the number 1140 to YAML) leaves the event out and is listed on /status/ (as_when). A range of days in start:
("March 19 - 21, 2027", "del 19 al 21 de marzo de 2027") is those days: its last day is the end when end: is not
written (parse_event); since round 39 a time range there ("March 14, 2027, 7-9 PM", "de 7 a 9 p. m.", "2027-03-14
19:00-21:00") gives the time it starts, and the time it ends is the end when end: is not written (_time_range: in
the time zone written right after it, "7-9 PM ET", else Central; "2027-03-14 19:00-07:00", a range that would end
before it starts, is a UTC offset — _ISO_OFFSET); an end: that is not after the start in another form (a date before a timed start's Central day, a timed end at the
start's very moment) is listed on /status/ like one before it (event_end). A time written with a UTC offset that is not Central time's on that day
("2027-01-10T19:00:00-05:00": January is -06:00) still shows, at the moment it names, and is listed too
(offset_note). tests/test_content_events.py checks every file of the folder the same way (the Code check).
Both may add the other language by hand — `title_es` / `summary_es` for a file written in English
(`title_en` / `summary_en` for one written in Spanish): build_data shows those words instead of a
machine translation (`extra.own_i18n`; the summary also stands in for the text below the header).
An event's place in the other language is `location_es` (`location_en`) — `own_i18n.location`; a
place is never machine-translated. `tentative: true` (also yes / sí) marks an event whose details
are not final yet (`extra.tentative`: a "Details to be confirmed" badge, STATUS:TENTATIVE in the
calendar feeds). `host: lv` / `host: gv` (also "La Viña" / "Grapevine") marks an event La Viña or Grapevine
holds themselves — a date of La Viña's monthly workshop that moved, say (`extra.host`: shown with the
Grapevine / La Viña calendars, in that magazine's colour); `neta` or no line: ours; any other value is
listed on /status/ and the event still shows, as ours. Since round 35 `organizer:` names the committee or
group that organizes an event when it is not us ("District 87 La Viña Committee" — never a person's name)
and `organizer_url:` its https:// page (`extra.organizer` / `extra.organizer_url`, event_organizer): who
search engines are told holds it; nothing else changes on the page. A line that cannot be used (an
address in the name, a page that is not https://) is left out and listed on /status/.
Since round 37 `cancelled: true` (also `canceled:` / `cancelado:` / `cancelada:`, or `status: cancelled`) marks an
event that will not take place (`extra.cancelled`, event_cancelled; an optional `cancelled_note:` /
`cancelled_note_es:` says more — `extra.cancelled_note`): keep the file; build_data lists it in events.json
`cancelled`, never among the events, its address shows a "Cancelled" notice until its day is over and the calendar
feeds mark it cancelled. `type:` (also `tipo:` / `kind:`) names the event's kind when the site's own guess is wrong
(`extra.type`, one of EVENT_TYPES; any other value is listed on /status/ and left out — event_type).
Since round 46 `online: zoom` (or another platform's name, or `yes`) marks an event held online whose link is
not published (`extra.online`, `extra.platform` — event_online: "Online on Zoom" on its card, no place, no map), and
`contact:` gives the e-mail address to write to (`extra.contact` — event_contact: a mailto: line on the card and the
page and in the calendars; with `online:` and no `online_url:` also an "Ask by e-mail for the Zoom link" button). A
value either line cannot use is left out and listed on /status/.
Since round 54 `passcode: "…"` — in quotes — gives a Zoom meeting's passcode (`extra.passcode` — event_passcode): one
more line of the "Join online" row in the event page's Details, and nowhere else (the calendars and the cards keep
the text's own sentence). Written without quotes (YAML then reads a number), with a character or a length no Zoom
passcode has, or in a file with no `online_url:` and no `meeting_id:`, it is left out and listed on /status/ — in
words that never repeat the value.
Files whose name starts with "_" or "README" are ignored; other files that do not end in .md
(any capitalization) are skipped and listed on /status/ — except a bulletin post's pictures and
documents. The folder is the source of truth:
deleting a file removes the item, and deleting a header line removes that value. A file with a
formatting mistake is reported on the /status/ page instead of breaking the daily update; if it
was already on the site, its last good version stays there until the mistake is fixed.

    python -m scripts.sync.announcements [--dry-run]
"""
from __future__ import annotations

import argparse
import html
import json
import re
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import quote, unquote
from zoneinfo import ZoneInfo

import yaml

from .common import (CONTENT_DIR, EMAIL_ADDRESS, MONTHS, clean_text, date_from_text, date_has_day, date_range_from_text,
                     event_host, get_logger, load_config, load_raw, make_item, merge_items, run_module, save_raw, site_day,
                     slugify, sort_items, to_iso, truncate)
from .geo import city_state as geo_city_state
from .meeting import parse_hhmm
from .translate import detect_language
from .weekly_open import PASS_CHARS, PASS_MAX

log = get_logger("announcements")

ANN_DIR = CONTENT_DIR / "bulletin"
# the folder's name until 2026-09: a post saved there by habit still shows, and /status/ asks for it
# to be moved (its pictures are published too: eleventy.config.js)
LEGACY_ANN_DIR = CONTENT_DIR / "announcements"
EVENTS_DIR = CONTENT_DIR / "events"
# The bulletin's own page, and where the pictures and documents saved next to its posts are
# published (eleventy.config.js copies content/bulletin/*.<ATTACH_EXT> there).
BULLETIN_URL = "/bulletin/"
ATTACH_URL = "/bulletin/files/"
ATTACH_EXT = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".pdf")
# The header lines are optional ("---\n---\nbody" is a file with an empty header).
_FM = re.compile(r"\A\ufeff?---[ \t]*\r?\n(?:(.*?)\r?\n)?---[ \t]*(?:\r?\n|\Z)(.*)\Z", re.S)
_FM_OPEN = re.compile(r"\A\ufeff?---[ \t]*(?:\r?\n|\Z)")
_KEY_LINE = re.compile(r"^([A-Za-z_][\w-]*)[ \t]*:(?:[ \t]+(.*?))?[ \t]*$")
_QUOTE_HINT = ('if a value contains ": " (for example a title like "Reminder: Assembly"), '
               'put the whole value in quotes: title: "Reminder: Assembly"')


# --------------------------------------------------------------------------- parsing helpers
MD_SUFFIXES = (".md", ".markdown")


def _skipped_name(name: str) -> bool:
    """Help files and hidden files are never content: _template.md, README.md, .gitkeep …"""
    return name.startswith(("_", ".")) or name.upper().startswith("README")


def content_files(folder: Path) -> list[Path]:
    """The Markdown files of a content folder. The extension is matched case-insensitively
    ('Spring.MD' works) — the same on Windows and on the Linux machine of the daily update."""
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.iterdir()
                  if p.is_file() and p.suffix.lower() in MD_SUFFIXES and not _skipped_name(p.name))


def ignored_files(folder: Path, keep: tuple[str, ...] = ()) -> list[Path]:
    """Other files in a content folder (e.g. 'Assembly.txt'): not read, reported on /status/.
    `keep`: extensions that belong there all the same (the bulletin's pictures and documents)."""
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.iterdir()
                  if p.is_file() and p.suffix.lower() not in MD_SUFFIXES + keep and not _skipped_name(p.name))


def read_text(path: Path) -> str:
    """A file's text. UTF-8 (with or without a BOM); a file saved by an old Windows editor
    (Windows-1252: "Viña" as one byte) is read too, instead of being turned away."""
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")
        log.info("%s: not saved as UTF-8 — read as Windows-1252", path.name)
    return text.replace("\r\n", "\n").replace("\r", "\n")


def read_front_matter(path: Path) -> tuple[dict, str]:
    """Return (front matter dict, Markdown body). Raises ValueError with a friendly message."""
    text = read_text(path)
    m = _FM.match(text)
    if not m:
        if _FM_OPEN.match(text):
            raise ValueError("the header has no closing --- line (add a line with just --- below the header)")
        return {}, text.strip()
    header = m.group(1) or ""
    try:
        meta = yaml.safe_load(header) or {}
    except yaml.YAMLError as e:
        meta = lenient_header(header)
        if meta is None:
            mark = getattr(e, "problem_mark", None)
            where = f" (line {mark.line + 2})" if mark else ""
            raise ValueError(f"the header between the --- lines is not valid{where}: "
                             f"{header_problem(e)} — {_QUOTE_HINT}")
        log.info("%s: header read line by line (a value contains ': ')", path.name)
    except Exception as e:  # noqa: BLE001 — not YAML's own error: what the reader of a date, a number or a !!kind raises
        raise ValueError(value_problem(e)) from None
    if not isinstance(meta, dict):
        raise ValueError("the header between the --- lines must be 'name: value' lines")
    return meta, m.group(2).strip()


def header_problem(e: Exception) -> str:
    """What is wrong with a header that is not valid YAML, for the line on /status/: YAML's own words — except where
    they REPEAT WHAT WAS WRITTEN. A value that starts with * is an "alias" to YAML and one that starts with ! a
    "tag": `passcode: *748714` gave "found undefined alias '748714'", and that line goes to /status/, the run summary
    and data/site/status.json, which are public (round 54's third review: a passcode written without its quotes —
    * is a character Zoom's passcodes have — was printed there, minus its star, from a file whose header holds a value
    over several lines, as every Zoom event's does: `summary_es: |`). So the five messages of YAML that quote a piece
    of the header say what to do instead, with a made-up value: an alias nobody defined, a tag YAML cannot read
    ("could not determine a constructor for the tag …"), a tag's handle nobody defined (`passcode: !748!714`: "found
    undefined tag handle '!748!'" — round 54's fourth review), a %TAG line written twice, and a % escape that is no
    UTF-8 in a value that starts with ! or in a %TAG line (`passcode: !%e9%f1x`: YAML passes Python's words on,
    "'utf-8' codec can't decode byte 0xe9 …", which name the byte — two characters of the header: round 54's fifth
    review). Every other message of YAML names a kind of token ("expected <block end>, but found '<scalar>'") or ONE
    character of the header ("found character '@' that cannot start any token"; `passcode: |5113` gives "expected
    chomping or indentation indicators, but found '1'"): one character of a value can come back, never two in a row.
    (The name of an anchor written twice is in YAML's `context`, which is never printed: its message here is "second
    occurrence".)
    What is not a yaml.YAMLError at all — a value's own reader refused it: value_problem, below."""
    problem = str(getattr(e, "problem", None) or e)
    if problem.startswith("found undefined alias"):
        return 'a value starts with * — put that value in quotes (passcode: "*012345")'
    if problem.startswith(("could not determine a constructor for the tag", "found undefined tag handle")):
        return 'a value starts with ! — put that value in quotes (title: "!Hola")'
    if problem.startswith(("duplicate tag handle", "duplicate tag directive")):
        return "two lines that start with %TAG name the same handle — a header has only 'name: value' lines: delete them"
    if "codec can't decode byte" in problem:       # (a %XX escape that is no UTF-8: in a tag, or in a %TAG line)
        if "directive" in str(getattr(e, "context", None) or ""):
            return "a line that starts with %TAG cannot be read — a header has only 'name: value' lines: delete it"
        return 'a value starts with ! — put that value in quotes (title: "!Hola")'
    return problem


# What Python says of a date or a time that does not exist — its words up to Python 3.13 (the workflows run 3.12): no
# character of the value written. Python 3.14 adds the numbers ("month must be in 1..12, not 13", "day 30 must be in
# range 1..28 for month 2 in year 2027"): those are not in this list, so they are not printed (value_problem).
_NO_SUCH_DATE = frozenset({"month must be in 1..12", "day is out of range for month", "hour must be in 0..23",
                           "minute must be in 0..59", "second must be in 0..59"})


def value_problem(e: Exception) -> str:
    """What is wrong with a header whose YAML is valid, but one of whose values its own reader refused — yaml.safe_load
    then raises no yaml.YAMLError but Python's ValueError, KeyError or AttributeError: a date or a time that does not
    exist (`expires: 2027-02-30`), a number with nothing after its mark (`0x_`), a `!!` kind with a value that is none
    (`passcode: !!int Gv@2026xq`). Python's words often REPEAT THE VALUE — "invalid literal for int() with base 10:
    'Gv@2026xq'", "could not convert string to float: 'zq65x9'", and for `!!bool 748714` nothing but "'748714'" —, and
    they went to /status/, the run summary and data/site/status.json as they were, which are public (round 54's
    fourth review). So they are printed only where they are one of the fixed sentences about a date or a time
    (_NO_SUCH_DATE: "day is out of range for month", as how-to/bulletin.md lists it); anything else gets one sentence
    of our own, which names no value."""
    words = str(e)
    if isinstance(e, ValueError) and words in _NO_SUCH_DATE:
        return words
    return ("a value cannot be read as it is written — a date or a time that does not exist, or a value YAML takes "
            "for a number or for a mark of its own: correct it, or put it in quotes")


def lenient_header(header: str) -> dict | None:
    """Read a header that is not valid YAML only because a value contains ': '
    ('title: Reminder: Assembly Saturday'). Every line must be 'name: value' (or a comment),
    otherwise None. A value is read like YAML when that gives a plain value (a date,
    true/false, a number, a [list]); anything else is kept exactly as written."""
    meta: dict = {}
    for line in header.split("\n"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        km = _KEY_LINE.match(line)
        if not km:
            return None
        key, raw = km.group(1), (km.group(2) or "")
        if raw[:1] in ("\"", "'"):
            if len(raw) < 2 or raw[-1] != raw[0]:
                return None                          # an opening quote that is never closed
            meta[key] = raw[1:-1]
            continue
        raw = re.sub(r"\s+#.*$", "", raw).strip()   # a trailing '# comment', as in YAML
        try:
            val = yaml.safe_load(raw) if raw else None
        except yaml.YAMLError:
            val = raw
        except Exception as e:  # noqa: BLE001 — the value's own reader refused it: never its words as they are
            raise ValueError(value_problem(e)) from None
        meta[key] = raw if isinstance(val, dict) else val
    return meta


# A heading's own end mark (its last character, before any closing ** _ ` ~~): "¿Por qué importa?", "Prices:"
_ENDS_SENTENCE = re.compile(r"[.!?:;…][*_`~]*$")


def _heading_sentence(m: re.Match) -> str:
    """A heading with text after it ends a sentence in the teaser: "# Why it matters" → "Why it matters." (every
    block runs into one line: "…learn from it. Why it matters A meeting in print…" read as one sentence)."""
    words = m[1].rstrip()
    return words if _ENDS_SENTENCE.search(words) else words + "."


def markdown_to_text(md: str) -> str:
    """Plain-text teaser from Markdown (links → their label, formatting marks removed; a heading ends with a
    period when it has none of its own and text follows it — one alone, a title's, stays as it is)."""
    t = re.sub(r"```.*?```", " ", md or "", flags=re.S)
    t = re.sub(r"(?m)^\s*\|.*$", " ", t)                            # tables (a teaser is prose)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)                     # images
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)                  # links → label
    t = re.sub(r"<(https?://[^>]+)>", r"\1", t)
    t = re.sub(r"(?m)^[ \t]*#{1,6}[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$(?=\s*\S)", _heading_sentence, t)  # "Heading."
    t = re.sub(r"(?m)^\s*(#{1,6}|>|[-*+]|\d+[.)])\s+", "", t)       # headings, quotes, bullets (nested too)
    t = re.sub(r"(?m)^\s*(?:[-*_]\s*){3,}$", " ", t)                # --- / *** lines
    t = re.sub(r"(\*\*|__|\*|_|~~|`)(?=\S)(.+?)(?<=\S)\1", r"\2", t)
    t = re.sub(r"<[^>]+>", " ", t)
    return clean_text(t)


def as_date(v, notes: list[str] | None = None, lang: str | None = None) -> str | None:
    """YAML date / 'YYYY-MM-DD' / 'March 5, 2027' → 'YYYY-MM-DD'. `notes` / `lang`: common.date_from_text's (a
    numbers-only date that could be read two ways)."""
    if v is None or v == "":
        return None
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    s = str(v).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        try:
            return date.fromisoformat(s).isoformat()
        except ValueError:
            return None
    d, _ = date_from_text(s, lang, notes)
    return d


# A start / end is a whole date: a year outside these is a slip (unquoted "start: 19:00" is the number 1140)
FIRST_YEAR, LAST_YEAR = 2000, 2099
# "05/10/2026 7 PM": numbers only — read day or month first as common.date_from_text does (by the file's language)
_NUMERIC_DATE = re.compile(r"(?<!\d)\d{1,2}[-/.]\d{1,2}[-/.]20\d{2}(?!\d)")
_MONTH_WORDS = "|".join(sorted(MONTHS, key=len, reverse=True))
# a day and a month without a year: "10 de enero", "enero 10", "January 10th"
_YEARLESS = re.compile(rf"(?i)\b(?:\d{{1,2}}\s+(?:de\s+)?(?:{_MONTH_WORDS})|(?:{_MONTH_WORDS})\.?\s+\d{{1,2}}(?!\d))\b")
_EXAMPLE = "2027-03-14T19:00:00-05:00"


def _zone_name(tz: ZoneInfo) -> str:
    return "Central time" if getattr(tz, "key", "") == "America/Chicago" else str(getattr(tz, "key", tz))


def _offset_text(off: timedelta) -> str:
    """timedelta(hours=-5) → '-05:00'."""
    total = int(off.total_seconds()) // 60
    return f"{'-' if total < 0 else '+'}{abs(total) // 60:02d}:{abs(total) % 60:02d}"


def _clock(dt: datetime) -> str:
    return f"{dt.hour % 12 or 12}:{dt.minute:02d} {'AM' if dt.hour < 12 else 'PM'}"


def offset_note(field: str, v, dt: datetime, tz: ZoneInfo) -> str | None:
    """A time written with a UTC offset that is not the site's time zone's (Central) at that moment —
    "2027-01-10T19:00:00-05:00" (January is -06:00) — is shown at the moment it names (6:00 PM Central), which is
    rarely what the chair meant: a line saying so, with the Central spelling of the time as written."""
    off = dt.utcoffset()
    if off is None:
        return None
    local = dt.astimezone(tz)
    if local.utcoffset() == off:
        return None
    wall = dt.replace(tzinfo=None)
    meant = wall.replace(tzinfo=tz).utcoffset()
    zone = _zone_name(tz)
    return (f"{field}: {v.isoformat() if isinstance(v, datetime) else v} — {_offset_text(off)} is not {zone}'s UTC "
            f"offset on {local.date().isoformat()} ({_offset_text(local.utcoffset())}), so the event shows at "
            f"{_clock(local)} {zone}. If {wall:%H:%M} is {zone}, write {field}: {wall.isoformat()}"
            f"{_offset_text(meant)}")


def _whole(field: str, v, d: date) -> None:
    """Raise for a year no event has (FIRST_YEAR–LAST_YEAR)."""
    if not FIRST_YEAR <= d.year <= LAST_YEAR:
        raise ValueError(f"{field}: {v} is not a date — write it as {field}: 2027-03-14 (or {field}: {_EXAMPLE})")


def _example_day(month: int, day: int, tz: ZoneInfo) -> str:
    """The next such day from today (Central) — "January 10" written in October 2026 → '2027-01-10'."""
    today = datetime.now(tz).date()
    for y in (today.year, today.year + 1, today.year + 4):
        try:
            d = date(y, month, day)
        except ValueError:
            continue
        if d >= today:
            return d.isoformat()
    return f"YYYY-{month:02d}-{day:02d}"


def _no_year(field: str, s: str, tz: ZoneInfo, month: int | None = None, day: int | None = None) -> ValueError:
    example = _example_day(month, day, tz) if month and day else "2027-03-14"
    return ValueError(f"{field}: “{s}” has no year — the event is left out until it does: write the whole date "
                      f"({field}: {example})")


def _from_words(s: str, tz: ZoneInfo, notes: list[str] | None, lang: str | None,
                field: str) -> tuple[str | None, bool]:
    """A date the text gives in words or numbers (common.date_from_text: "14 de marzo de 2027", "05/10/2026",
    "1° de marzo de 2027"), with the time written with it kept. A day and a month without a year raise (_no_year),
    and so does a month and a year without the day ("marzo de 2027" — as "March 2027" does on dateutil's way)."""
    d, rest = date_from_text(s, lang, notes)
    if not d:
        m = _YEARLESS.search(s)
        if m and not re.search(r"(?<!\d)(?:19|20)\d\d(?!\d)", s):
            month = next((MONTHS[w] for w in re.findall(r"[^\W\d_]+", m[0].lower()) if w in MONTHS), None)
            raise _no_year(field, s, tz, month, int(re.search(r"\d{1,2}", m[0])[0]))
        return None, False
    if date_has_day(s, lang) is False:
        raise ValueError(f"{field}: “{s}” has no day — write the whole date ({field}: {d[:7]}-DD)")
    _whole(field, s, date.fromisoformat(d))
    if re.search(r"(?i)\d\s*(?:[ap]\.?\s*m\b\.?)?\s*(?:[-–—]|\b(?:a|to|hasta)\b)\s*\d", rest):
        # a time range that _time_range cannot read (no AM / PM: "7-9", "de 7 a 9"): all day — and said (N5-10)
        if notes is not None:
            note = (f"{field}: “{s}” has a time range without AM or PM — the event shows as all day. Write {field}: "
                    f"{d}T19:00:00{_offset_text(datetime(*map(int, d.split('-')), 12, tzinfo=tz).utcoffset())} "
                    "with the time it starts (and end: with the time it ends)")
            if note not in notes:
                notes.append(note)
        return d, True
    m = re.search(r"(?i)(?<![\d:])(\d{1,2})(?::(\d{2}))?\s*([ap])\.?\s*m\b\.?"
                  r"|(?<![\d:])([01]?\d|2[0-3]):([0-5]\d)(?!\d)", rest)
    if not m:
        return d, True
    h, mi = (int(m[1]), int(m[2] or 0)) if m[1] else (int(m[4]), int(m[5]))
    if m[3]:
        if not 1 <= h <= 12:
            return d, True
        h = h % 12 + (12 if m[3].lower() == "p" else 0)
    if not (0 <= h <= 23 and 0 <= mi <= 59):
        return d, True
    y, mo, dd = (int(x) for x in d.split("-"))
    return to_iso(datetime(y, mo, dd, h, mi, tzinfo=tz)), False


# "2027-03-14T19:00-05:00", "2027-03-14 19:00:00-05:00": a full ISO time (a "T" or the seconds) and its UTC offset —
# never a time range. Without them ("2027-03-14 19:00-21:00", "2027-03-14 07:00-09:00") "-HH:MM" is a range's end,
# unless it is one of Central time's own offsets (-05:00, -06:00), or an offset of the Americas (-03:00 to -10:00, on
# the hour or the half hour) that would end the range before it starts: "2027-03-14 19:00-07:00" is 7 PM at UTC-07:00
# (9 PM Central, with offset_note's line), not 7 PM to 7 AM — as before round 39. "22:00-01:00" stays a late range.
_ISO_OFFSET = re.compile(r"\s*\d{4}-\d{2}-\d{2}([T ])(\d{1,2}):(\d{2})(:\d{2}(?:\.\d+)?)?\s*"
                         r"(?:Z|([+-])(\d{2}):?(\d{2}))\s*")
_CENTRAL_OFFSET_AFTER_TIME = re.compile(r"\d{1,2}:\d{2}(?::\d{2})?-0[56]:?00(?!\d)")


def _is_utc_offset(iso: re.Match | None) -> bool:
    """Whether an _ISO_OFFSET match is a time with its UTC offset, not a time range (see _ISO_OFFSET)."""
    if not iso:
        return False
    if iso[5] is None:
        return True                                                    # "…T19:00:00Z"
    oh, om = int(iso[6]), int(iso[7])
    if oh <= 14 and (iso[1] == "T" or iso[4] or iso[5] == "+"):
        return True
    return iso[5] == "-" and 3 <= oh <= 10 and om in (0, 30) and (oh, om) <= (int(iso[2]), int(iso[3]))


def _time_range(s: str, tz: ZoneInfo, lang: str | None, notes: list[str] | None) -> tuple[str, str] | None:
    """A day and a time range written in start: (round 39, N5-10) → (start, end), both ISO UTC: "March 14, 2027, 7-9
    PM", "March 14, 2027 7:00-9:00 PM", "14 de marzo de 2027 de 7 a 9 p. m.", "Saturday, March 14, 2027 from 7 to 9
    PM", "2027-03-14 19:00-21:00" (an end not after the start is the next day's). Read with drive.py's time reader
    (extract_time_zone — the flyers' names), the day with date_from_text; times in the site's time zone (Central), as
    a single time in start: is — unless a time zone is written right after the range, as a flyer's name may give it
    ("7-9 PM ET", "de 7 a 9 p. m. (hora del Este)": Eastern time, 6 to 8 PM Central). None when the text has no such
    range, no whole day, or is an ISO time with its UTC offset (_ISO_OFFSET: dateutil read "7:00-9:00 PM" as 7:00 at
    UTC-9 — 11 PM Central —, "19:00-21:00" as the next day's 11 AM)."""
    if _is_utc_offset(_ISO_OFFSET.fullmatch(s)) or _CENTRAL_OFFSET_AFTER_TIME.search(s):
        return None
    from .drive import extract_time_zone        # (drive imports this module: imported when first needed)
    t0, t1, rest, zone_name = extract_time_zone(s)
    if not (t0 and t1):
        return None
    day, _rest = date_from_text(rest, lang, notes)
    if not day or date_has_day(rest, lang) is False:
        return None
    y, mo, dd = (int(x) for x in day.split("-"))
    if not FIRST_YEAR <= y <= LAST_YEAR:
        return None
    try:
        zone = ZoneInfo(zone_name) if zone_name else tz
    except Exception:  # noqa: BLE001 — a zone this computer does not know: the site's own, as without one
        zone = tz
    first = datetime(y, mo, dd, *map(int, t0.split(":")), tzinfo=zone)
    last = datetime(y, mo, dd, *map(int, t1.split(":")), tzinfo=zone)
    if last <= first:
        last = (first.replace(tzinfo=None) + timedelta(days=1)).replace(hour=last.hour, minute=last.minute, tzinfo=zone)
    return to_iso(first), to_iso(last)


def as_when(v, tz: ZoneInfo, notes: list[str] | None = None, lang: str | None = None,
            field: str = "start") -> tuple[str | None, bool]:
    """Event start/end → (ISO UTC datetime 'Z' or 'YYYY-MM-DD', all_day); (None, False) for text that holds no
    date ("to be announced").

    A range of days ("March 14 - 16, 2027") gives its first day, all day. A day and a time range ("March 14, 2027,
    7-9 PM", "14 de marzo de 2027 de 7 a 9 p. m.", "2027-03-14 19:00-21:00") gives the time it starts (since round 39:
    _time_range — it was all day, or, written with colons, another time or day); a time range without AM or PM ("7-9")
    stays all day, with a note.
    A date must be whole: one without its year ("January 10", "10 de enero", "3/14" — a reader would put it in
    THIS year, often already past — or "3/14/27", the year in two digits), without its day ("March 2027", "marzo de
    2027"; "1° de marzo de 2027" is the 1st), a time
    alone ("19:00"; unquoted, YAML gives the number 1140) or a year outside FIRST_YEAR–LAST_YEAR raises ValueError
    (the file is reported on /status/, its last good version stays). `notes` gets a line for a written UTC offset
    that is not Central time's at that moment (offset_note) and for a numbers-only date that could be read two
    ways; `lang`: the file's language (numbers-only dates are read day first in Spanish). `field`: the header
    line, for the messages."""
    if v is None or v == "" or isinstance(v, bool):
        return None, False
    if isinstance(v, (int, float)):
        # unquoted 19:00 → 1140 (minutes), 19:00:00 → 68400 (seconds), 19.30 → 19.3 — and 2027 is a year
        hm = parse_hhmm(v, (-1, -1)) if not 1900 <= v <= 2100 else (-1, -1)
        if hm != (-1, -1):
            raise ValueError(f"{field}: {hm[0]:02d}:{hm[1]:02d} is a time of day without its date — write both: "
                             f"{field}: 2027-03-14T{hm[0]:02d}:{hm[1]:02d}:00-05:00")
        raise ValueError(f"{field}: {v} is a number, not a date — write it as {field}: 2027-03-14 "
                         f"(or {field}: {_EXAMPLE})")
    if isinstance(v, datetime):
        _whole(field, v, v)
        if v.tzinfo and notes is not None and (note := offset_note(field, v, v, tz)):
            notes.append(note)
        return to_iso(v if v.tzinfo else v.replace(tzinfo=tz)), False
    if isinstance(v, date):
        _whole(field, v, v)
        return v.isoformat(), True
    s = str(v).strip()
    said: list[str] = []
    first, last, _rest = date_range_from_text(s, lang, said)
    if last:
        # a range of days ("March 14 - 16, 2027", "del 14 al 16 de marzo de 2027"): its first day, all day — never
        # dateutil, which reads "March 14 - 16, 2027" as 8:27 PM in 2016 (parse_event takes the last day as the end)
        _whole(field, s, date.fromisoformat(first))
        if notes is not None:
            notes += [n for n in said if n not in notes]
        return first, True
    timed = _time_range(s, tz, lang, notes)
    if timed:
        _whole(field, s, date.fromisoformat(timed[0][:10]))
        return timed[0], False
    if _NUMERIC_DATE.search(s):
        return _from_words(s, tz, notes, lang, field)
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
            d = date.fromisoformat(s)
            _whole(field, s, d)
            return d.isoformat(), True
        dt = datetime.fromisoformat(s.replace("Z", "+00:00").replace(" ", "T", 1))
    except ValueError:
        dt = None
    if dt is not None:
        _whole(field, s, dt)
        if dt.tzinfo and notes is not None and (note := offset_note(field, s, dt, tz)):
            notes.append(note)
        return to_iso(dt if dt.tzinfo else dt.replace(tzinfo=tz)), False
    try:  # "March 14, 2027 9:00 AM" — or only a date: "March 14, 2027", "Sat March 14 2027"
        from dateutil import parser as dparser
        base = datetime.now(tz).replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=None)
        dt = dparser.parse(s, default=base)
        # what the text gives itself: read again with two other defaults, a part that changes was not written
        # (2000 and 2004 are leap years: "February 29" stays a day)
        a, b = dparser.parse(s, default=datetime(2000, 1, 1)), dparser.parse(s, default=datetime(2004, 2, 2, 13))
    except Exception:
        # "14 de marzo de 2027 19:00" / "sábado 14 de marzo de 2027, 7:00 p. m.": dateutil reads no Spanish
        # month names — the date is found here, and the time written with it is kept (a range with AM / PM is
        # _time_range's, above; one without, "de 7 a 9", is not guessed at: all-day, with a note)
        return _from_words(s, tz, notes, lang, field)
    if a.year == b.year:
        _whole(field, s, a)
    if a.year == b.year and not re.search(r"(?<!\d)20\d\d(?!\d)", s):
        # a short number taken for the year: "March 14 - 16" is 2016 to dateutil, "3/14/27" 2027
        raise ValueError(f"{field}: “{s}” has no year written in full — the event is left out until it does: write "
                         f"the whole date ({field}: {_example_day(a.month, a.day, tz)})")
    if a.year != b.year and (a.month != b.month or a.day != b.day):
        raise ValueError(f"{field}: “{s}” has no date — write the day too ({field}: 2027-03-14, or {_EXAMPLE} "
                         "with its time)")
    if a.year != b.year:
        raise _no_year(field, s, tz, a.month, a.day)
    if a.month != b.month or a.day != b.day:
        raise ValueError(f"{field}: “{s}” has no day — write the whole date ({field}: "
                         f"{a.year:04d}-{f'{a.month:02d}' if a.month == b.month else 'MM'}-DD)")
    if a.hour != b.hour:
        return dt.date().isoformat(), True       # no time was written → an all-day event
    if dt.tzinfo and notes is not None and (note := offset_note(field, s, dt, tz)):
        notes.append(note)
    return to_iso(dt if dt.tzinfo else dt.replace(tzinfo=tz)), False


def _central_day(v: str, tz: ZoneInfo) -> str:
    """'2027-03-14' → itself; '2027-03-15T00:00:00Z' → its day in the site's time zone ('2027-03-14')."""
    return v if len(v) == 10 else datetime.fromisoformat(v.replace("Z", "+00:00")).astimezone(tz).date().isoformat()


def event_end(v, start: str | None, all_day: bool, tz: ZoneInfo, notes: list[str] | None = None,
              lang: str | None = None) -> str | None:
    """`end:` → ISO. A clock time alone ("end: 21:00" — YAML reads it unquoted as the number 1260 —,
    "21:00", "9 PM") is that time on the start's day (the next morning when it is not after the start);
    an end before the start, a clock time after a start without one, or a date that is not whole (as_when:
    no year …) is a mistake reported on /status/ (the last good version stays). Since round 39 (N5-9) also an end
    with a time that is not after a start with one (the same moment too), and an end before the start's day when
    one has a time and the other not ("start: 2027-03-14T19:00:00-05:00" + "end: 2027-03-13") — the days compared
    in Central time, as the Code check (tests/test_content_events.py) compares them."""
    if v not in (None, "") and not isinstance(v, (date, datetime)):
        hm = parse_hhmm(v, (-1, -1))
        if hm != (-1, -1):
            if not start or all_day:
                raise ValueError(f"end: {hm[0]:02d}:{hm[1]:02d} is a time of day, but start: has no time — "
                                 "write start: with its time (start: 2027-03-14T19:00:00-05:00) or leave end: out")
            s = datetime.fromisoformat(start.replace("Z", "+00:00")).astimezone(tz)
            e = s.replace(hour=hm[0], minute=hm[1], second=0, microsecond=0)
            if e <= s:
                e += timedelta(days=1)
            return to_iso(e)
    end, _ = as_when(v, tz, notes, lang, field="end")
    if end and start:
        shown = v.isoformat() if isinstance(v, (date, datetime)) else v
        how = "write end: like start: (e.g. 'end: 2027-03-14T21:00:00-05:00', or 'end: 2027-03-16' for the last day)"
        if len(end) > 10 and len(start) > 10 and end <= start:
            raise ValueError(f"the end '{shown}' is not after the start — {how}")
        if (end < start) if len(end) == len(start) else (_central_day(end, tz) < _central_day(start, tz)):
            raise ValueError(f"the end '{shown}' is before the start — {how}")
    return end


def as_bool(v) -> bool:
    if isinstance(v, bool):
        return v
    return str(v or "").strip().lower() in ("1", "true", "yes", "y", "si", "sí", "on")


# The header lines that say which language a file is WRITTEN in: `lang:` (a bulletin post's `language:` too). An event
# file's `language:` is the language the event is HELD in (event_language) — never its words' or its dates' language:
# parse_event reads only `lang:` (EVENT_LANG_KEYS).
FILE_LANG_KEYS = ("lang", "language")
EVENT_LANG_KEYS = ("lang",)


def written_lang(meta: dict, keys: tuple[str, ...] = FILE_LANG_KEYS) -> str:
    """The language a file's header says it is written in ("en" / "es"), else "": the first of `keys` it has."""
    raw = next((meta.get(k) for k in keys if meta.get(k)), "")
    return str(raw or "").strip().lower()[:2]


def pick_lang(meta: dict, text: str, keys: tuple[str, ...] = FILE_LANG_KEYS) -> str:
    lang = written_lang(meta, keys)
    return lang if lang in ("en", "es") else detect_language(text, "en")


def date_lang(meta: dict, text: str, keys: tuple[str, ...] = FILE_LANG_KEYS) -> str | None:
    """The language a file's numbers-only dates are read in (common.date_from_text: "05/10/2026" is 5 October in
    Spanish): its `lang:`, else its words' when they tell (None: the words around each date decide)."""
    lang = written_lang(meta, keys)
    if lang in ("en", "es"):
        return lang
    found = detect_language(text)
    return found if found in ("en", "es") else None


def as_tags(v) -> list[str]:
    if not v:
        return []
    if isinstance(v, str):
        v = re.split(r"[,;]", v)
    return [clean_text(t) for t in v if clean_text(t)]


def own_translations(meta: dict) -> dict[str, dict[str, str]]:
    """The author's own words in the other language → `extra.own_i18n` {field: {lang: text}}:
    `title_es` / `summary_es` (`title_en` / `summary_en` for a file written in Spanish). build_data uses
    them instead of a machine translation. The pages show the text below the header (`body_md`), not
    the summary, so the hand-written summary is that language's text as well. A value in the file's
    own language is ignored there (the header's `title` and the text are the originals).
    A summary written over several lines (`summary_es: |` and the text indented below it) is that language's
    whole text with its paragraphs and lists: the text below the header keeps its lines, and the teaser is its
    words without the Markdown marks — as for the text in the file's own language. A one-line summary is used
    as written, as before."""
    out: dict[str, dict[str, str]] = {}
    for lang in ("en", "es"):
        raw = meta.get(f"summary_{lang}")
        title, summary = clean_text(meta.get(f"title_{lang}")), clean_text(raw)
        if title:
            out.setdefault("title", {})[lang] = title
        if summary:
            block = isinstance(raw, str) and "\n" in raw.strip()
            text = "\n".join(line.rstrip() for line in raw.replace("\r\n", "\n").replace("\r", "\n").strip().split("\n")) \
                if block else summary
            out.setdefault("summary", {})[lang] = truncate(markdown_to_text(text) if block else summary, 400)
            out.setdefault("body_md", {})[lang] = text
    return out


def city_state(location: str) -> tuple[str | None, str | None]:
    """An event's city and state from its `location:` (geo.city_state: the last "City, ST" at its end)."""
    return geo_city_state(location)


ORGANIZER_MAX = 100      # characters: a committee's or a group's name
_ORGANIZER_NOT_A_NAME = re.compile(r"(?i)\bhttps?://|\bwww\.|@|[<>]")
_HTTPS_PAGE = re.compile(r"(?i)^https://[^\s/?#]+\.[^\s/?#]+(?:[/?#]\S*)?$")


def event_organizer(name, url) -> tuple[str | None, str | None, str | None]:
    """An event file's `organizer:` and `organizer_url:` (since round 35) → (organizer, organizer_url, problem).
    `organizer:` is plain text: the name of the committee or group that organizes the event when it is not us
    ("District 87 La Viña Committee") — never a person's name (the site names it to search engines: eventLd) —, at
    most ORGANIZER_MAX characters, with no web or e-mail address in it. `organizer_url:` is its web page, an https://
    address, and only goes with an `organizer:`. A line that cannot be used is left out and `problem` says why and
    what to write (collect lists it: /status/); the event still shows, and search engines are told what they were
    before (the Area for its own events, else the committee)."""
    problems: list[str] = []
    org = ""
    if name not in (None, ""):
        org = clean_text(name) if isinstance(name, str) else ""
        if not org:
            problems.append(f"organizer: “{clean_text(name)}” is not a name — write the committee's or group's name; "
                            "the line is left out")
        elif _ORGANIZER_NOT_A_NAME.search(org):
            problems.append(f"organizer: “{org}” holds a web or e-mail address — write only the committee's or group's "
                            "name (its web page goes in organizer_url:); the line is left out")
            org = ""
        elif len(org) > ORGANIZER_MAX:
            problems.append(f"organizer: is {len(org)} characters long — write only the committee's or group's name "
                            f"(at most {ORGANIZER_MAX}); the line is left out")
            org = ""
    link = ""
    if url not in (None, ""):
        link = clean_text(url) if isinstance(url, str) else ""
        if not org:
            problems.append(f"organizer_url: “{clean_text(url)}” goes with an organizer: line (the committee's or "
                            "group's name) — left out")
            link = ""
        elif not _HTTPS_PAGE.match(link):
            problems.append(f"organizer_url: “{clean_text(url)}” must be a web address that starts with https:// — "
                            "left out")
            link = ""
        else:
            link = "https://" + link[len("https://"):]      # (an "HTTPS://" written in capitals: as browsers write it)
    return org or None, link or None, "; ".join(problems) or None


# Since round 37: an event that will not take place — `cancelled: true` (also `canceled:`, `cancelado:`,
# `cancelada:`, each with true / yes / sí …, as_bool), or `status: cancelled` (canceled / cancelado / cancelada).
# The file stays: the sync marks the event (extra.cancelled) and build_data writes it to events.json's own
# `cancelled` list, never among the events (`items`), so no page lists it any more; its address keeps a "Cancelled"
# notice until its day is over (src/pages/event-share-cancelled.njk) and the calendar feeds mark it cancelled
# (STATUS:CANCELLED) for 90 days. The build reads the same line straight from the file too (src/_data/db.js), so a
# build made before the sync already hides the event.
CANCELLED_KEYS = ("cancelled", "canceled", "cancelado", "cancelada")
CANCELLED_NOTE_MAX = 300        # characters: one or two sentences ("Moved to January 9 — see the new date.")


def event_cancelled(meta: dict) -> bool:
    """Does a content/events file's header say the event is cancelled (CANCELLED_KEYS, or `status:` one of them)?"""
    if any(as_bool(meta.get(k)) for k in CANCELLED_KEYS):
        return True
    status = meta.get("status")
    return isinstance(status, str) and clean_text(status).lower() in CANCELLED_KEYS


def cancelled_note(meta: dict, lang: str) -> dict[str, str]:
    """A cancelled event's optional note for people — `cancelled_note:` in the file's language, `cancelled_note_es:` /
    `cancelled_note_en:` in the other one (also spelled `canceled_note…`) → {lang: text} (extra.cancelled_note): the
    first line of its calendar entry and of its notice page, instead of the plain "Cancelled" words. Never
    machine-translated (a note in one language shows in both)."""
    out: dict[str, str] = {}
    for prefix in ("cancelled_note", "canceled_note"):
        for key, where in ((prefix, lang), (f"{prefix}_en", "en"), (f"{prefix}_es", "es")):
            text = clean_text(meta.get(key)) if isinstance(meta.get(key), str) else ""
            if text and where not in out:
                out[where] = truncate(text, CANCELLED_NOTE_MAX)
    return out


# Since round 37: the kinds of event the site knows (eleventy/event-pages.js EVENT_KINDS — the same names: a test
# checks both lists). The site works an event's kind out from its title, tags and settings; a file names it itself
# with `type:` (also `tipo:` / `kind:`) only when that guess is wrong. Written as here, or with spaces or capitals
# ("Writing workshop" → writing-workshop); any other value is left out and listed on /status/ (event_type).
# (Since round 46 also "service-meeting": AA Grapevine's meetings for Area Grapevine chairs — a kind only `type:` gives.)
EVENT_TYPES = ("writing-workshop", "recording-workshop", "information-workshop", "gvr-orientation",
               "gsr-dcm-orientation", "assembly", "acm", "town-hall", "intergroup", "booth", "online-meeting",
               "magazine-workshop", "service-meeting", "calendar", "committee-meeting", "other")


def event_type(meta: dict) -> tuple[str | None, str | None]:
    """A content/events file's `type:` (else `tipo:`, else `kind:`) → (one of EVENT_TYPES, problem): (None, None) when
    the file names none; (None, a line for /status/) for a value the site does not know — the line is left out and
    the site works the kind out itself, as without it."""
    raw = next((meta.get(k) for k in ("type", "tipo", "kind") if meta.get(k) not in (None, "")), None)
    if raw is None:
        return None, None
    text = clean_text(raw) if isinstance(raw, str) else ""
    slug = slugify(text) if text else ""
    if slug in EVENT_TYPES:
        return slug, None
    return None, (f"type: “{clean_text(raw)[:40]}” is not a kind the site knows, left out — write one of "
                  f"{', '.join(EVENT_TYPES)}, or delete the line")


# Since the events list's redesign (November 2026): the district that holds an event — `district: 87` (also "District
# 87", "Distrito 87", "D87") → extra.district "87": shown on the event's card and page, and a filter of /events/
# (eleventy/filters/event-list.js). Only a district's number: any other value is left out and listed on /status/. Never
# guessed: a file without the line has no district.
_DISTRICT = re.compile(r"(?i)^(?:district|distrito|dist\.?|d)?\s*#?\s*(\d{1,3})$")


def event_district(meta: dict) -> tuple[str | None, str | None]:
    """A content/events file's `district:` (else `distrito:`) → (its number as text, problem): (None, None) without the
    line; (None, a line for /status/) for a value that is not a district's number."""
    raw = next((meta.get(k) for k in ("district", "distrito") if meta.get(k) not in (None, "")), None)
    if raw is None:
        return None, None
    text = str(raw) if isinstance(raw, int) and not isinstance(raw, bool) else clean_text(raw) if isinstance(raw, str) else ""
    m = _DISTRICT.match(text.strip())
    if m and int(m.group(1)) > 0:
        return str(int(m.group(1))), None
    return None, (f"district: “{clean_text(str(raw))[:40]}” is not a district number, left out — write the number "
                  "only (district: 87), or delete the line")


def event_old_names(meta: dict, slug: str) -> tuple[list[str], str | None]:
    """(round 60) A content/events file's `moved_from:` → (the names the file had before, as its addresses; problem): an
    event that moved to another day, whose file got a new name (the address holds the day). One name or several (commas
    or a list), with or without ".md", or its old link; never the file's own (`slug`). A value that is no file's name —
    the old day alone, `yes` — is left out and listed on /status/."""
    raw = meta.get("moved_from")
    if raw in (None, ""):
        return [], None
    names, bad = [], []
    for v in raw if isinstance(raw, list) else [raw]:
        for part in re.split(r"[,;]", v) if isinstance(v, str) else [v]:
            text = clean_text(str(part))
            name = re.split(r"[/#]", text.rstrip("/"))[-1] if isinstance(part, str) else ""
            name = slugify(re.sub(r"\.md$", "", name, flags=re.I)) if name else ""
            if re.search(r"[a-z]", name):
                names.append(name)
            elif text:
                bad.append(text[:40])
    problem = (f"moved_from: “{', '.join(bad)}” is not a file's name, left out — write the name the file had before "
               "(moved_from: 2027-01-30-writing-workshop), or delete the line") if bad else None
    return [n for n in dict.fromkeys(names) if n != slug], problem


# The language an event is held in — `language: es` (also English / Spanish / inglés / español, and `both` /
# bilingual / bilingüe) → extra.language "en" | "es" | "both": the /events/ language filter (event-list.js heldIn).
# Without the line the site works it out (La Viña's events, "(in Spanish)" in the title …); any other value is left
# out and listed on /status/.
EVENT_LANGUAGES = {"en": "en", "english": "en", "ingles": "en", "es": "es", "spanish": "es", "espanol": "es",
                   "both": "both", "bilingual": "both", "bilingue": "both", "en-es": "both", "es-en": "both"}


def event_language(meta: dict) -> tuple[str | None, str | None]:
    """A content/events file's `language:` (else `idioma:`) → ("en" | "es" | "both", problem) — (None, None) without
    the line."""
    raw = next((meta.get(k) for k in ("language", "idioma") if meta.get(k) not in (None, "")), None)
    if raw is None:
        return None, None
    key = slugify(clean_text(raw)) if isinstance(raw, str) else ""
    if key in EVENT_LANGUAGES:
        return EVENT_LANGUAGES[key], None
    return None, (f"language: “{clean_text(str(raw))[:40]}” is not a language the site knows, left out — write en "
                  "(English), es (Spanish) or both, or delete the line")


# Since round 46 (December 2026): an event held online whose link is NOT published — people who want to come write to
# ask for it (the four Grapevine Area Chairs Service Meetings of 2027: "write to grapevine@neta65.org for the Zoom
# link"). `online: zoom` (or another platform's name — Google Meet, Teams, Webex …; `online: yes` when the platform
# does not matter) says it is held online without an `online_url:` → extra.online (True) and extra.platform ("Zoom"):
# the card says "Online on Zoom" — never "place to be announced", no map. `contact:` (also `contacto:`) is the e-mail
# address to write to → extra.contact: a line of its own on the card and the page (a mailto: link) and in the calendars'
# text; an online event with a contact and no link also gets an "Ask by e-mail for the Zoom link" button that writes to
# it (eleventy/filters/committee.js shapeEvent askLink). With an `online_url:` the link decides, as before: `online:` adds
# nothing. A value the site cannot use is left out and listed on /status/; the event still shows.
ONLINE_PLATFORMS = {"zoom": "Zoom", "googlemeet": "Google Meet", "meet": "Google Meet",
                    "microsoftteams": "Microsoft Teams", "teams": "Microsoft Teams", "msteams": "Microsoft Teams",
                    "webex": "Webex", "ciscowebex": "Webex", "gotomeeting": "GoToMeeting", "skype": "Skype",
                    "whereby": "Whereby", "jitsi": "Jitsi", "jitsimeet": "Jitsi"}
# (the platform's name does not matter: "Online" alone)
ONLINE_PLAIN = ("online", "virtual", "enlinea")
ONLINE_NO = ("no", "false", "off", "0")


def event_online(meta: dict, online_url: str | None) -> tuple[bool, str | None, str | None]:
    """A content/events file's `online:` → (held online, its platform's name or None, problem). (False, None, None)
    without the line, or with `online: no`; a platform's name (ONLINE_PLATFORMS: capitals, spaces and accents do not
    matter — "Google Meet", "MS Teams") → (True, "Google Meet", None); yes / true / sí, "online", "virtual", "en línea"
    → (True, None, None): "Online" alone. With an `online_url:` the link names the platform (build_data platform_of):
    no platform here. Anything else — a link (it goes in online_url:, to be shown), a word the site does not know — is
    a slip: still online ("Online"), and the line is listed (collect → /status/)."""
    raw = meta.get("online")
    if raw in (None, ""):
        return False, None, None
    if isinstance(raw, bool):
        return raw, None, None
    text = clean_text(str(raw))
    key = re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower())
    if key in ONLINE_NO:
        return False, None, None
    if key in ONLINE_PLATFORMS:
        return True, (None if online_url else ONLINE_PLATFORMS[key]), None
    if key in ONLINE_PLAIN or as_bool(text):
        return True, None, None
    if re.match(r"(?i)^(?:https?://|www\.)", text):
        return True, None, ("online: holds a link — it is not shown there: a link people may join with goes in "
                            "online_url:; for an event whose link is shared on request write online: zoom (or the "
                            "platform's name) and contact: the e-mail address to ask")
    return True, None, (f"online: “{text[:40]}” is not a platform the site knows — shown as “Online”; write zoom, "
                        "google meet, teams or webex (or yes), or delete the line")


def event_contact(meta: dict) -> tuple[str | None, str | None]:
    """A content/events file's `contact:` (else `contacto:`) → (an e-mail address, problem): (None, None) without the
    line. A plain address only ("grapevine@neta65.org"; a "mailto:" before it is dropped) — the pages make it a mailto:
    link (common.EMAIL_ADDRESS, the shape a recurring_events entry's `contact:` takes); anything else is left out and
    listed. Write an address people may write to — the committee's, or the organizer's own office —, never a person's
    private one."""
    raw = next((meta.get(k) for k in ("contact", "contacto") if meta.get(k) not in (None, "")), None)
    if raw is None:
        return None, None
    text = clean_text(raw) if isinstance(raw, str) else ""
    text = re.sub(r"(?i)^mailto:", "", text).strip()
    if EMAIL_ADDRESS.fullmatch(text):
        return text, None
    return None, (f"contact: “{clean_text(str(raw))[:60]}” is not an e-mail address like name@example.org — left "
                  "out; write one address, or delete the line")


# Since round 54 (December 2026): `passcode:` — what people type after the meeting ID to get into a Zoom meeting →
# extra.passcode: one more line of the "Join online" row in the event page's Details, under its link and its meeting
# ID, so that row says everything about how to join (until then the passcode was only a sentence of the text, where
# the page said the meeting ID a second time). It is shown NOWHERE else — the calendars, the /events/ card and the
# search keep the text's own sentence, as before, so that sentence stays in the file —, never to search engines
# (data-nosnippet) and never once the event is over (eleventy/event-page-model.js facts).
# It must be written IN QUOTES: YAML reads a code written without them as a number — `passcode: 012345` arrives as
# 5349 (a leading zero means "octal"), `passcode: 748714` as the number 748714 —, and nobody can tell afterwards what
# was written. So a value that does not arrive as text is refused; so is one that is not a Zoom passcode (the alphabet
# and the length scripts/sync/weekly_open.py reads the weekly open meetings' with: PASS_CHARS — letters, digits and
# @ * _ - . —, at most PASS_MAX characters), and one in a file that gives no `online_url:` and no `meeting_id:` (a
# passcode alone opens nothing). A refused line is left out and listed on /status/ (parse_event → line_problems →
# collect); the event still shows, as without the line. The lines for /status/ NEVER repeat the value written — that
# page is public, and a passcode belongs on its event's own page only —: they say what to write, with a made-up code.
# (Nor does the line about a header that cannot be read at all — `passcode: *012345` without quotes, in a header with
# a value over several lines —: header_problem, above; nor the line about a value its own reader refused — `passcode:
# !!int …` —: value_problem, above. What can still come back is ONE character: YAML's "… but found '1'".)
_PASSCODE = re.compile(rf"[{PASS_CHARS}]{{1,{PASS_MAX}}}")


def event_passcode(meta: dict, has_room: bool) -> tuple[str | None, str | None]:
    """A content/events file's `passcode:` → (the passcode as written, problem): (None, None) without the line (or with
    an empty one). `has_room`: the file gives an `online_url:` or a `meeting_id:`. A value YAML did not read as text
    (written without quotes: a number, a date, yes / no), one with a character no Zoom passcode has (a space too), one
    longer than PASS_MAX, and one in a file without a link or a meeting ID → (None, a line for /status/ that says what
    to write and never the value)."""
    raw = meta.get("passcode")
    if raw is None or raw == "":
        return None, None
    if not isinstance(raw, str):
        return None, ('passcode: write it in quotes — passcode: "012345" (without them a code is read as a number, '
                      "and a zero at its start is lost) — the line is left out")
    code = raw.strip()
    if not code:
        return None, None
    if len(code) > PASS_MAX:
        return None, (f"passcode: is {len(code)} characters long — a Zoom passcode has at most {PASS_MAX}; the line is "
                      'left out. Write the passcode as Zoom gives it, in quotes (passcode: "012345")')
    if not _PASSCODE.fullmatch(code):
        return None, ("passcode: holds a character no Zoom passcode has — letters, digits and @ * _ - . only, no "
                      'spaces; the line is left out. Write the passcode as Zoom gives it, in quotes (passcode: "012345")')
    if not has_room:
        return None, ("passcode: goes with an online_url: or a meeting_id: line in the same file (the meeting it "
                      "opens) — left out")
    return code, None


# --------------------------------------------------------------------------- bulletin posts
# A post is whatever Markdown the chair drops in the folder — often pasted from somewhere else, with
# or without a header. These helpers make any such file read well on the page (the page shows the
# title as a heading of its own and renders the text with markdown-it, raw HTML shown as text).

_ATX = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$")
_ATX_H1 = re.compile(r"^ {0,3}#[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$")
_SETEXT = re.compile(r"^ {0,3}(?:=+|-+)[ \t]*$")
_FENCE = re.compile(r"^ {0,3}(```|~~~)")


def _heading_text(s: str) -> str:
    return clean_text(markdown_to_text(s))


def title_from_body(body: str) -> tuple[str, str]:
    """(title, the text without it) for a post without `title:`: its first line when that is a
    heading ("# Welcome", "### Welcome", or "Welcome" underlined with === / ---), else its first
    "# " heading (a flyer picture may come first) — ("", body) when it has neither."""
    lines = body.split("\n")
    first = next((k for k, line in enumerate(lines) if line.strip()), None)
    if first is None:
        return "", body
    m = _ATX.match(lines[first])
    if m:
        return _heading_text(m.group(2)), "\n".join(lines[:first] + lines[first + 1:]).strip()
    if (first + 1 < len(lines) and _SETEXT.match(lines[first + 1])
            and not re.match(r"^\s*([-*+>|]|\d+[.)])", lines[first])):
        return _heading_text(lines[first]), "\n".join(lines[:first] + lines[first + 2:]).strip()
    in_code = False
    for k, line in enumerate(lines):
        if _FENCE.match(line):
            in_code = not in_code
        elif not in_code and (m := _ATX_H1.match(line)):
            return _heading_text(m.group(1)), "\n".join(lines[:k] + lines[k + 1:]).strip()
    return "", body


def title_from_name(rest: str) -> str:
    """'welcome-new-GVRs' → 'Welcome new GVRs' (only the first letter is raised: GVR stays GVR)."""
    t = clean_text(re.sub(r"[-_]+", " ", rest))
    return t[:1].upper() + t[1:]


# HTML: markdown-it shows raw HTML as text (never a way to put a script on the page), so a post
# pasted from an e-mail or a web page would show its tags. The common ones become Markdown, the
# rest are taken out (their text stays), and scripts, styles and embeds go with all they hold.
# Only real HTML element names count: "<Panel 77>" or <https://…> stay as they were written, and so
# does anything inside `code`.
_HTML_NAMES = ("a|abbr|address|article|aside|audio|b|big|blockquote|body|br|button|caption|center|cite|code|col|"
               "colgroup|dd|del|details|dfn|div|dl|dt|em|embed|figcaption|figure|font|footer|form|h[1-6]|head|"
               "header|hr|html|i|iframe|img|input|ins|kbd|label|li|link|main|mark|meta|nav|noscript|object|ol|"
               "option|p|picture|pre|q|s|samp|script|section|select|small|source|span|strike|strong|style|sub|"
               "summary|sup|svg|table|tbody|td|template|textarea|tfoot|th|thead|title|tr|tt|u|ul|var|video")
_HTML_TAG = re.compile(rf"</?(?:{_HTML_NAMES})(?=[\s/>])[^<>]*>", re.I)
_HTML_HINT = re.compile(rf"<(?:!--|/?(?:{_HTML_NAMES})(?=[\s/>]))", re.I)
_HTML_DROP = re.compile(r"<(script|style|noscript|iframe|object|embed|svg|template|head|title|select|textarea|button)"
                        r"\b[^>]*>.*?</\1\s*>", re.I | re.S)


def _attr(tag: str, name: str) -> str:
    m = re.search(rf"""\b{name}\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""", tag, re.I)
    return html.unescape(next((g for g in m.groups() if g is not None), "")).strip() if m else ""


def _web_or_site(url: str) -> bool:
    """A web address (https://…, //…) or a page / file of the site (/events/)."""
    return bool(re.match(r"(?i)^(?:https?:)?//|^/(?![/\\])", url))


def _html_img(tag: str, dropped: list[str] | None) -> str:
    """<img> → ![alt](src) when the picture can show: a web address, a site path, or a picture or
    document saved next to the post (link_attachments points it there, or reports it missing).
    Anything else — an e-mail's inline picture (cid:…), data:, a bare "x" — never becomes a broken
    picture: its description stays in italics, and the update's report names it (status.json)."""
    src, alt = _attr(tag, "src"), clean_text(_attr(tag, "alt"))
    if not src:
        return ""
    if _web_or_site(src) or (not re.match(r"(?i)^[a-z][a-z0-9+.-]*:", src) and unquote(src.split("?")[0]).lower().endswith(ATTACH_EXT)):
        return f"![{alt}]({src})"
    if dropped is not None:
        name = re.sub(r"(?i)^cid:", "", src).split("@")[0].strip()
        dropped.append((name or src)[:80])
    return f"*{alt}*" if alt else ""


def _html_chunk(t: str, dropped: list[str] | None = None) -> str:
    """One stretch of a post outside code blocks (see tidy_html)."""
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    t = _HTML_DROP.sub("", t)
    t = re.sub(r"<img\b[^>]*>", lambda m: _html_img(m.group(0), dropped), t, flags=re.I)

    def link(m: re.Match) -> str:
        # a link keeps its address only when it is one a reader can follow (web, mail, phone, a page of
        # the site, an anchor, a file saved next to the post); "javascript:" and the like: the words only
        href, label = _attr(m.group(1), "href"), clean_text(m.group(2))
        if href and re.match(r"(?i)^[a-z][a-z0-9+.-]*:", href) and not re.match(r"(?i)^(?:https?|mailto|tel):", href):
            href = ""
        return f"[{label or href}]({href})" if href else label
    t = re.sub(r"(<a\b[^>]*>)(.*?)</a\s*>", link, t, flags=re.I | re.S)
    for tags, mark in (("b|strong", "**"), ("i|em", "*"), ("s|strike|del", "~~"), ("code|tt|kbd", "`")):
        t = re.sub(rf"<({tags})\b[^>]*>(.*?)</\1\s*>",
                   lambda m, k=mark: f"{k}{m.group(2).strip()}{k}" if m.group(2).strip() else "", t, flags=re.I | re.S)
    t = re.sub(r"<h([1-6])\b[^>]*>(.*?)</h\1\s*>", lambda m: f"\n\n{'#' * int(m.group(1))} {clean_text(m.group(2))}\n\n",
               t, flags=re.I | re.S)
    # a line break inside a table row would end the row: there it is a space
    t = "\n".join(re.sub(r"<br\s*/?>", " " if line.lstrip().startswith("|") else "\n", line, flags=re.I)
                  for line in t.split("\n"))
    t = re.sub(r"<hr\b[^>]*>", "\n\n***\n\n", t, flags=re.I)
    t = re.sub(r"<li\b[^>]*>", "\n- ", t, flags=re.I)
    t = re.sub(r"</?(?:ul|ol|p|div|section|article|header|footer|main|nav|aside|blockquote|figure|figcaption|"
               r"table|thead|tbody|tfoot|tr|center|details|summary|dl|pre)\b[^>]*>", "\n\n", t, flags=re.I)
    t = re.sub(r"</?(?:td|th|dt|dd|caption)\b[^>]*>", " ", t, flags=re.I)
    return _HTML_TAG.sub("", t)


def tidy_html(md: str, dropped: list[str] | None = None) -> str:
    """A post's HTML → Markdown (see above). Fenced code blocks and `code` are left alone; a post
    with no HTML comes back exactly as it was. `dropped` collects the pictures that could not be kept
    (an e-mail's inline picture …: _html_img)."""
    if not _HTML_HINT.search(md or ""):
        return md or ""
    out, chunk, in_code = [], [], False

    def flush() -> None:
        if chunk:
            keep: list[str] = []
            text = re.sub(r"`[^`\n]+`", lambda m: f"\x00{keep.append(m.group(0)) or len(keep) - 1}\x00", "\n".join(chunk))
            text = re.sub("\x00(\\d+)\x00", lambda m: keep[int(m.group(1))], _html_chunk(text, dropped))
            out.append(text)
            chunk.clear()
    for line in md.split("\n"):
        if _FENCE.match(line):
            if not in_code:
                flush()
            in_code = not in_code
            out.append(line)
        elif in_code:
            out.append(line)
        else:
            chunk.append(line)
    flush()
    text = "\n".join(out)
    text = re.sub(r"(?m)^[ \t]+$", "", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


# Links to the pictures and documents saved next to the posts: ![Flyer](flyer.jpg),
# [the form](<Sign-up form.pdf>), [x][ref] … [ref]: flyer.pdf — any "](target)" or reference line.
_MD_TARGET = re.compile(r"\]\(\s*(<[^>\n]+>|[^)\n]*?)(\s+(?:\"[^\"\n]*\"|'[^'\n]*'))?\s*\)")
_MD_REFDEF = re.compile(r"(?m)^( {0,3}\[[^\]\n]+\]:[ \t]*)(<[^>\n]+>|\S+)")
# a whole picture (its words: group 1) or link (group 2), its target: group 3
_MD_IMG_LINK = re.compile(r"(?:!\[([^\]\n]*)\]|(?<!!)\[([^\]\n]+)\])\(\s*(<[^>\n]+>|[^)\n]*?)"
                          r"(?:\s+(?:\"[^\"\n]*\"|'[^'\n]*'))?\s*\)")


def attachment_url(target: str, folder: Path) -> tuple[str | None, str | None]:
    """(site address, None) for a file of `folder` named by a relative link ('flyer.jpg',
    './Spring%20flyer.JPG'); (None, name) when it names a picture or document that is not there;
    (None, None) for anything else (a web address, a page of the site, an anchor)."""
    t = (target or "").strip()
    if t.startswith("<") and t.endswith(">"):
        t = t[1:-1].strip()
    if not t or re.match(r"(?i)^(?:[a-z][a-z0-9+.-]*:|/|#|www\.)", t):
        return None, None
    name = re.sub(r"^(?:\./)+", "", unquote(re.split(r"[?#]", t)[0]).replace("\\", "/"))
    if "/" in name or not name.lower().endswith(ATTACH_EXT):
        return None, None
    for p in (folder.iterdir() if folder.is_dir() else ()):
        if p.is_file() and p.name.lower() == name.lower():
            return ATTACH_URL + quote(p.name), None
    return None, name


def link_attachments(body: str, folder: Path) -> tuple[str, list[str]]:
    """(the text with its links to files of `folder` pointed at ATTACH_URL, names it links to that are
    not in the folder). A picture or link whose file is missing becomes its own words (never a broken
    picture on the page); collect() reports the name (status.json). Code is left alone."""
    missing: list[str] = []

    def drop(m: re.Match) -> str:
        miss = attachment_url(m.group(3), folder)[1]
        if not miss:
            return m.group(0)
        missing.append(miss)
        if m.group(1) is not None:                      # a picture: its description, in italics
            return f"*{m.group(1).strip()}*" if m.group(1).strip() else ""
        return m.group(2)

    def fix(m: re.Match, g: int) -> str:
        url, miss = attachment_url(m.group(g), folder)
        if miss:
            missing.append(miss)
        return m.group(0) if not url else m.group(0)[:m.start(g) - m.start(0)] + url + m.group(0)[m.end(g) - m.start(0):]
    out, in_code = [], False
    for line in body.split("\n"):
        if _FENCE.match(line):
            in_code = not in_code
        elif not in_code and ("](" in line or _MD_REFDEF.match(line)):
            line = _MD_TARGET.sub(lambda m: fix(m, 1), _MD_IMG_LINK.sub(drop, line))
            line = _MD_REFDEF.sub(lambda m: fix(m, 2), line)
        out.append(line)
    return "\n".join(out), sorted(set(missing))


# --------------------------------------------------------------------------- builders
def parse_announcement(path: Path) -> dict:
    """A bulletin post (content/bulletin/<name>.md). The header is optional: see the module notes."""
    meta, body = read_front_matter(path)
    dropped: list[str] = []
    body = tidy_html(body, dropped)
    stem = path.stem
    notes: list[str] = []                # dates that could be read two ways (→ collect → /status/)
    dlang = date_lang(meta, f"{clean_text(meta.get('title'))}. {markdown_to_text(body)}")
    name_notes: list[str] = []           # (said only when the name's date is the one used)
    file_date, rest = date_from_text(stem, dlang, name_notes)
    title = clean_text(meta.get("title"))
    if _HTML_HINT.search(title):
        # a title pasted with its tags ("<b>Assembly</b>"): the page shows it as text, so the words only
        title = clean_text(markdown_to_text(tidy_html(title)))
    if title:
        # the text repeats the header's title as its first heading: shown once
        head, without = title_from_body(body)
        if head and head.casefold() == title.casefold() and _ATX.match(body.lstrip().split("\n", 1)[0]):
            body = without
    else:
        title, body = title_from_body(body)
        title = title or title_from_name(rest or stem)
    if not title:
        raise ValueError("it has no title (add a line 'title: …' to the header)")
    if meta.get("date") and not as_date(meta.get("date"), notes, dlang):
        raise ValueError(f"the date '{meta.get('date')}' is not a date (use YYYY-MM-DD)")
    expires = as_date(meta.get("expires"), notes, dlang)
    if meta.get("expires") and not expires:
        raise ValueError(f"the expires date '{meta.get('expires')}' is not a date (use YYYY-MM-DD)")
    publish = as_date(meta.get("publish"), notes, dlang)
    if meta.get("publish") and not publish:
        raise ValueError(f"the publish date '{meta.get('publish')}' is not a date (use YYYY-MM-DD)")
    if publish and expires and publish > expires:
        raise ValueError("publish: is after expires: — the post would never show")
    when = as_date(meta.get("date"), notes, dlang)
    if not when and file_date:
        when = file_date
        notes += name_notes
    when = when or publish
    body, missing = link_attachments(body, path.parent)
    missing += dropped
    slug = slugify(stem)
    text = markdown_to_text(body)
    summary = clean_text(meta.get("summary")) or text
    image = clean_text(meta.get("image")) or None
    if image:
        url, miss = attachment_url(image, path.parent)
        image = url or image
        missing += [miss] if miss else []
    link = clean_text(meta.get("url") or meta.get("link")) or None
    if link:
        url, miss = attachment_url(link, path.parent)
        link = url or link
        missing += [miss] if miss else []
    # the item's own address: its `url:`, unless that is a file saved next to it (then the post itself,
    # and the file is its "More information" button)
    item_url = link if link and not link.startswith(ATTACH_URL) else f"{BULLETIN_URL}#{slug}"
    extra = {"body_md": body, "expires": expires, "pinned": as_bool(meta.get("pinned")), "slug": slug,
             "file": f"content/{path.parent.name}/{path.name}", "link": link}
    if publish:
        extra["publish"] = publish      # scheduled: not on the site before this day (build_data)
    if missing:
        extra["missing_files"] = sorted(set(missing))   # reported by collect() (status.json); the post still shows
    if notes:
        extra["date_notes"] = notes     # reported by collect() (status.json); the post still shows
    own = own_translations(meta)
    if own:
        extra["own_i18n"] = own
    return make_item(
        id=f"ann:{slug}", source="committee", kind="announcement", url=item_url,
        title=title, summary=truncate(summary, 400), lang=pick_lang(meta, f"{title}. {text}"), date=when,
        image=image, tags=as_tags(meta.get("tags")), category="manual", extra=extra,
    )


def parse_event(path: Path, tz: ZoneInfo) -> dict:
    """An event (content/events/<name>.md). Its `start:` (else `date:`, else the date its name starts with)
    must be a whole date (as_when: a start or end without its year is a ValueError, so the file is reported
    instead of shown). When `end:` is not written, the last day of a range there is the end ("start: March 19 -
    21, 2027", "2027-03-19 - 2027-03-21 Assembly.md"). Lines about its dates that the chair should check — a UTC
    offset that is not Central time's, a numbers-only date that could be read two ways (the name's only when its
    date is the one used) — go to extra["date_notes"] (→ collect)."""
    meta, body = read_front_matter(path)
    stem = path.stem
    text = markdown_to_text(body)
    notes: list[str] = []
    dlang = date_lang(meta, f"{clean_text(meta.get('title'))}. {text}", EVENT_LANG_KEYS)
    name_notes: list[str] = []           # (said only when the name's date is the one used)
    file_date, file_end, rest = date_range_from_text(stem, dlang, name_notes)
    title = clean_text(meta.get("title")) or clean_text(re.sub(r"[-_]+", " ", rest or stem)).capitalize()
    written = meta.get("start") if meta.get("start") not in (None, "") else meta.get("date")
    start, all_day = as_when(written, tz, notes, dlang)
    from_name = not start and bool(file_date)
    if from_name:
        start, all_day = file_date, True
        notes += name_notes
    if not start:
        raise ValueError("it has no start date (add a line 'start: 2027-03-14' or "
                         "'start: 2027-03-14T09:00:00-05:00' to the header)")
    end = event_end(meta.get("end"), start, all_day, tz, notes, dlang)
    if end is None and from_name:
        end = file_end
    elif end is None and isinstance(written, str):
        # a range written in start: ("start: March 19 - 21, 2027" — as_when gave its first day): its last day; a
        # time range ("start: March 14, 2027, 7-9 PM" — as_when gave the time it starts): the time it ends (N5-10)
        first, last, _rest = date_range_from_text(written, dlang, [])
        end = last if first == start else None
        if end is None and not all_day:
            timed = _time_range(written, tz, dlang, [])
            end = timed[1] if timed and timed[0] == start else None
    location = clean_text(meta.get("location"))
    city, state = city_state(location)
    slug = slugify(stem)
    online = clean_text(meta.get("online_url") or meta.get("zoom")) or None
    flyer = clean_text(meta.get("flyer") or meta.get("flyer_url")) or None
    image = clean_text(meta.get("image") or meta.get("flyer_thumb")) or None
    extra = {"start": start, "end": end, "all_day": all_day, "location": location or None, "online_url": online,
             "flyer_url": flyer, "flyer_thumb": image, "city": city, "state": state, "body_md": body,
             "slug": slug, "file": f"content/events/{path.name}"}
    old_names, old_name_problem = event_old_names(meta, slug)
    if old_names:
        extra["moved_from"] = old_names  # its old addresses send people on (build_data pin_event_slugs → slug_aliases)
    if as_bool(meta.get("tentative")):
        extra["tentative"] = True        # details not final yet: "Details to be confirmed", STATUS:TENTATIVE
    if as_bool(meta.get("confirmed")):
        extra["confirmed"] = True        # the committee checked date, time and place: no calendar feed changes them
    file_lang = pick_lang(meta, f"{title}. {text}", EVENT_LANG_KEYS)        # (never `language:`: where it is held)
    if event_cancelled(meta):
        # it will not take place (since round 37): events.json `cancelled`, a "Cancelled" notice at its address,
        # STATUS:CANCELLED in the calendar feeds — never listed as an event (event_cancelled)
        extra["cancelled"] = True
        note = cancelled_note(meta, file_lang)
        if note:
            extra["cancelled_note"] = note
    kind, type_problem = event_type(meta)
    if kind:
        extra["type"] = kind             # its kind, when the site's own guess is wrong (event_type; since round 37)
    if type_problem:
        extra["type_problem"] = type_problem
    # the district that holds it and the language it is held in (event_district / event_language): the /events/ filters
    district, district_problem = event_district(meta)
    if district:
        extra["district"] = district
    language, language_problem = event_language(meta)
    if language:
        extra["language"] = language
    # (round 46) held online with no link to publish (`online: zoom`) and whom to write to (`contact:`): event_online,
    # event_contact — "Online on Zoom" and an "Ask by e-mail for the Zoom link" button on the card and the page
    held_online, platform, online_problem = event_online(meta, online)
    if held_online:
        extra["online"] = True
    if platform:
        extra["platform"] = platform     # (without online_url only: a link names its own platform — build_data)
    contact, contact_problem = event_contact(meta)
    if contact:
        extra["contact"] = contact
    problems = [p for p in (district_problem, language_problem, online_problem, contact_problem, old_name_problem) if p]
    if problems:
        extra["line_problems"] = problems
    host = event_host(meta.get("host"))
    if host is None:
        # A slip, not a reason to hide the event: "host: District 91" or "host: Grupo Libro Grande" (the group that
        # hosts it, as every file's description says) is easy to write. Shown as ours; collect() lists the line.
        extra["host_problem"] = (f"host: “{clean_text(meta.get('host'))}” must be neta (our committee), lv (La Viña) "
                                 "or gv (Grapevine) — shown as ours (NETA 65); the group that hosts it goes in the "
                                 "description")
    elif host != "neta":
        extra["host"] = host             # La Viña's / Grapevine's own event: with their calendars, in their colour
    # Who organizes it, for search engines (since round 35): a committee's or a group's name — "District 87 La Viña
    # Committee" — when it is not us; never a person's. The site names it as the event's organizer in its structured
    # data (eleventy/filters/committee.js eventLd), and its page, `organizer_url:`, when given. A slip is listed
    # (collect → /status/) and that line left out; the event still shows.
    organizer, organizer_url, problem = event_organizer(meta.get("organizer"), meta.get("organizer_url"))
    if organizer:
        extra["organizer"] = organizer
    if organizer_url:
        extra["organizer_url"] = organizer_url
    if problem:
        extra["organizer_problem"] = problem
    meeting_id = clean_text(meta.get("meeting_id"))
    if meeting_id:
        extra["meeting_id"] = meeting_id[:40]   # the Zoom meeting ID: a line on the card and in the calendars
    # (round 54) the passcode people type with it — written in quotes, a Zoom passcode, in a file that gives a link
    # or a meeting ID (event_passcode): one more line of the event page's Details, and nowhere else. A value that
    # cannot be used is left out and listed with the file's other lines (line_problems → collect → /status/).
    passcode, passcode_problem = event_passcode(meta, bool(online or meeting_id))
    if passcode:
        extra["passcode"] = passcode
    if passcode_problem:
        extra.setdefault("line_problems", []).append(passcode_problem)
    own = own_translations(meta)
    for lang in ("en", "es"):            # the place in the other language (never machine-translated)
        loc = clean_text(meta.get(f"location_{lang}"))
        if loc:
            own.setdefault("location", {})[lang] = loc
    if own:
        extra["own_i18n"] = own
    if notes:
        extra["date_notes"] = notes      # the event shows; collect() lists the lines (status.json)
    return make_item(
        id=f"ev:manual:{slug}", source="committee", kind="event",
        url=clean_text(meta.get("url")) or f"/events/#{slug}", title=title, summary=truncate(text, 400),
        lang=file_lang, date=start, image=image, tags=as_tags(meta.get("tags")),
        category="manual", extra=extra,
    )


def collect(folder: Path, parser, label: str, keep: tuple[str, ...] = ()
            ) -> tuple[list[dict], list[str], set[str]]:
    """(items, problems, files that could not be read). The last are 'content/<folder>/<name>'
    paths, so finalize() can keep the version that was already on the site. `keep`: extensions of
    the other files that belong in the folder (the bulletin's pictures and documents)."""
    items, errors = [], []
    failed: set[str] = set()
    seen: set[str] = set()
    for path in content_files(folder):
        try:
            it = parser(path)
        except Exception as e:  # one bad file never blocks the others
            msg = f"{folder.name}/{path.name}: {e}"
            log.warning("skipped %s", msg)
            errors.append(msg[:400])
            failed.add(f"content/{folder.name}/{path.name}")
            continue
        if it["id"] in seen:
            errors.append(f"{folder.name}/{path.name}: duplicate name")
            continue
        seen.add(it["id"])
        items.append(it)
        # a link to a picture or document that is not in the folder: the post shows, the link is listed
        for name in (it.get("extra") or {}).pop("missing_files", None) or ():
            errors.append(f"{folder.name}/{path.name}: links to “{name}”, which is not in the folder "
                          f"(save it next to the post, with exactly that name)"[:400])
        # an event's `host:` the site does not know: the event shows (as ours), the line is listed
        host_problem = (it.get("extra") or {}).pop("host_problem", None)
        if host_problem:
            errors.append(f"{folder.name}/{path.name}: {host_problem}"[:400])
        # an `organizer:` / `organizer_url:` that cannot be used (event_organizer): the event shows, the line is listed
        organizer_problem = (it.get("extra") or {}).pop("organizer_problem", None)
        if organizer_problem:
            errors.append(f"{folder.name}/{path.name}: {organizer_problem}"[:400])
        # a `type:` the site does not know (event_type): the event shows, its kind worked out as without the line
        type_problem = (it.get("extra") or {}).pop("type_problem", None)
        if type_problem:
            errors.append(f"{folder.name}/{path.name}: {type_problem}"[:400])
        # a `district:`, `language:`, `online:`, `contact:` or `passcode:` that cannot be used (event_district,
        # event_language, event_online, event_contact, event_passcode): the event shows, the line is listed
        for line_problem in (it.get("extra") or {}).pop("line_problems", None) or ():
            errors.append(f"{folder.name}/{path.name}: {line_problem}"[:400])
        # a date to check (a UTC offset that is not Central time's, "05-10-2026"): the item shows, the line is listed
        for note in (it.get("extra") or {}).pop("date_notes", None) or ():
            errors.append(f"{folder.name}/{path.name}: {note}"[:400])
    for path in ignored_files(folder, keep):
        msg = (f"{folder.name}/{path.name}: ignored — only files ending in .md are read (rename it to end in .md)"
               + (f"; pictures and documents ({', '.join(keep)}) are published for the posts to link to" if keep else ""))
        log.warning("%s", msg)
        errors.append(msg[:240])
    log.info("%s: %d file(s), %d problem(s)", label, len(items), len(errors))
    return items, errors, failed


def finalize(prev: list[dict], new: list[dict], failed_files: set[str] | frozenset = frozenset()
             ) -> tuple[list[dict], int]:
    """The folder is the source of truth → drop items whose file was deleted, and take every field
    from today's file (a line removed from the header really disappears — authoritative merge; only
    first_seen is remembered). Items without a date get the day they first appeared on the site.

    A file that is still there but has a formatting mistake today keeps its last good version
    (and its first_seen) until it is fixed — a typo never makes a live announcement vanish.
    The day an item first appeared is its day in Central time (first_seen is UTC: a post saved at 8 PM Central
    is that day's, not tomorrow's)."""
    merged, added = merge_items(prev, new, drop_missing=True, authoritative=True)
    have = {i["id"] for i in merged}
    for p in prev:
        if p.get("id") and p["id"] not in have and (p.get("extra") or {}).get("file") in failed_files:
            merged.append(p)
            have.add(p["id"])
    merged = sort_items(merged)
    for it in merged:
        if not it.get("date") and it.get("first_seen"):
            it["date"] = site_day(it["first_seen"])
    return merged, added


# --------------------------------------------------------------------------- main
def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="print the items, do not write data/raw")
    a = ap.parse_args(argv)
    tz = ZoneInfo(load_config().get("site", {}).get("timezone", "America/Chicago"))

    anns, ann_err, ann_failed = collect(ANN_DIR, parse_announcement, "bulletin", keep=ATTACH_EXT)
    old, old_err, old_failed = collect(LEGACY_ANN_DIR, parse_announcement, "bulletin (old folder)", keep=ATTACH_EXT)
    have = {i["id"] for i in anns}
    for it in old:
        name = it["extra"]["file"].rsplit("/", 1)[-1]
        if it["id"] in have:
            ann_err.append(f"{LEGACY_ANN_DIR.name}/{name}: a post of the same name is in content/bulletin/ — this copy is left out")
            continue
        anns.append(it)
        ann_err.append(f"{LEGACY_ANN_DIR.name}/{name}: the folder is now content/bulletin/ — the post shows, but move it there")
    ann_err += old_err
    ann_failed |= old_failed
    events, ev_err, ev_failed = collect(EVENTS_DIR, lambda p: parse_event(p, tz), "events")

    if a.dry_run:
        print(json.dumps({"announcements": anns, "events": events, "errors": ann_err + ev_err},
                         ensure_ascii=False, indent=1, default=str))
        return

    # the site's calendar day (Central), as build_data counts expired and scheduled posts
    today = datetime.now(tz).date().isoformat()
    ann_items, ann_new = finalize(load_raw("announcements").get("items", []), anns, ann_failed)

    def active(it: dict) -> bool:
        ex = it.get("extra") or {}
        return not (ex.get("expires") and ex["expires"] < today) and not (ex.get("publish") and ex["publish"] > today)
    # stats["errors"]: every file to fix (the Actions run summary lists them); stats["warnings"]: the same lines
    # for /status/ — a file left out (a start without its year …) and a date to check (a UTC offset that is not
    # Central time's) alike. The run itself stays ok: the rest of the folder is on the site.
    save_raw("announcements", ann_items, ok=True, stats={
        "files": len(anns), "new": ann_new, "problems": len(ann_err), "errors": ann_err,
        "active": sum(1 for i in ann_items if active(i)), **({"warnings": list(ann_err)} if ann_err else {}),
    })
    ev_items, ev_new = finalize(load_raw("manual_events").get("items", []), events, ev_failed)
    save_raw("manual_events", ev_items, ok=True, stats={
        "files": len(events), "new": ev_new, "problems": len(ev_err), "errors": ev_err,
        **({"warnings": list(ev_err)} if ev_err else {}),
    })


if __name__ == "__main__":
    raise SystemExit(run_module("announcements", main))
