"""The presentations (config/presentations/<id>.yml → /orientation/, "Presentations": the workshops, the committee
meeting, our Grapevine Meeting, the welcome for Panel 77, the booth or group visit and getting ready for the
Conference): every deck file stays complete, safe and in line with AA's principles and the
site's wording rules.

The site build (src/_data/presentations.js, I18N_STRICT=1) stops on the same problems; these tests name the deck
and the slide without running the build. One file at a time (what the people writing a deck run):

    .venv\\Scripts\\python.exe tests\\test_presentations.py config\\presentations\\writing-workshop.yml
    python -m unittest tests.test_presentations -v              (every deck)

A `video` or `audio` slide plays a key of config/site.yml site.media; PRESENTATIONS_MEDIA=<a YAML file of the same
shape> checks against that file instead (tests/fixtures/presentations-media.yml: the tests' own, which the sample
decks and the checker's samples here play — so nothing the committee changes in site.media breaks a test of the code).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "config" / "presentations"
DECKS = ("orientation-workshop", "information-workshop", "writing-workshop", "committee-meeting", "grapevine-meeting",
         "welcome-panel-77", "booth-visit", "conference-prep", "recording-workshop",
         # La Viña's, in Spanish (lang: "es")
         "taller-de-escritura", "orientacion-rlv",
         # the history of the two magazines (round 39): in English, and its Spanish twin written by hand
         "history-grapevine-la-vina", "historia-grapevine-la-vina",
         # the chairing workshop (round 52): how to chair a meeting with Grapevine or La Viña, and its Spanish twin
         # written by hand for La Viña
         "chairing-workshop", "taller-de-coordinacion")
# The phone numbers the site itself publishes (published_phones): a deck may show them
SITE_YML = ROOT / "config" / "site.yml"
# The tests' own videos and recordings (site.media's shape, keys and Drive ids of their own): media_deck's, the sample
# decks' (tests/fixtures/presentations)
MEDIA_FIXTURE = ROOT / "tests" / "fixtures" / "presentations-media.yml"
AUDIO_PROJECT = ROOT / "data" / "site" / "audio_project.json"
# The AA Grapevine Statement of Purpose on the Grapevine Meeting's four slides: the SHA-256 of its four paragraphs
# joined by a blank line, exactly as https://www.aagrapevine.org/about-us gave them on November 28, 2026 (checked
# character by character: straight quotes, ". . ." as the page prints it; 1,646 characters), and its credit line
SOP_SHA256 = "8a80c7d6a6587029efa7b1ac9b8473452070860448a87d9f1192955d5bd09606"
SOP_CREDIT = "AA Grapevine Statement of Purpose · aagrapevine.org/about-us · © AA Grapevine, Inc.; reprinted with permission"

ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
KEY = re.compile(r"^[a-z][a-z0-9_]*$")
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TONES = {"gv", "lv", "vine", "grape"}
ACCENTS = {"gv", "lv", "vine", "grape", "navy"}
LANGS = {"en", "es"}
LIVE_KEYS = {
    "site", "site_url", "email", "panel", "as_of", "month", "year",
    "meeting_next", "meeting_day", "meeting_after", "meeting_month", "meeting_rule", "meeting_time", "meeting_platform",
    "meeting_link", "meeting_url", "meeting_code", "meeting_zoom_id", "meeting_passcode", "meeting_phone", "meeting_phone_passcode",
    "speaker_name", "speaker_position", "speaker_topic", "speaker_line", "speaker_note", "speaker_after", "speaker_slides",
    "grapevine_meeting_next", "grapevine_meeting_day", "grapevine_meeting_after", "grapevine_meeting_time",
    "grapevine_meeting_link", "lv_workshop_next", "lv_workshop_time", "lv_workshop_zoom_id",
    "price_gv_print", "price_gv_digital", "price_lv_print", "price_lv_digital", "price_change_note", "price_change_date",
    "gv_issue", "lv_issue", "gv_next_issue", "lv_next_issue", "gv_theme", "lv_theme", "next_deadline_gv", "next_deadline_lv",
    "botm", "botm_lv", "store_offers", "gv_audio_phone", "lv_audio_phone",
    "assembly_next", "gv_open_meeting", "lv_open_meeting", "open_meeting_zoom",
}
LIVE_KINDS = {
    "deadlines": {"pub", "limit", "limit_each"}, "events": {"limit", "filter", "series"}, "prices": {"pub"}, "meeting": {"limit"},
    "lv-workshop": {"limit"}, "issues": set(), "monthly": {"limit"}, "botm": set(), "bulletin": {"limit"},
    "qr": {"url", "caption"},
}
EVENT_FILTERS = ("all", "workshops", "neta", "calendar", "assemblies")
COMMON = {"id", "layout", "title", "eyebrow", "notes", "minutes", "optional", "starts_off", "facilitator", "handout",
          "accent", "source", "takeaway", "version_notes", "version_minutes", "version_fields", "show_from", "show_until",
          "when", "lang", "print", "allow_words"}
# The layouts with a `style`, and the styles each takes: columns as panels, cards or plain; a text slide as a
# read-aloud announcement card ("script") or a centred pause ("break").
STYLES = {"columns": ("panels", "cards", "plain"), "text": ("script", "break")}
# How a handout page prints (landscape unless it says portrait)
PRINTS = ("portrait", "landscape")
# {ui:<key>}: a control of the player, named in the page's language (Customize → Your details …)
UI_KEYS = ("customize", "version", "slides", "edit", "add", "your_details", "prepare", "save_share", "notes",
           "overview", "presenter_view", "print", "full_screen", "black_screen", "paperwork")
# What a version may NOT give its own value (version_fields): the build makes the slide's data from them, once for
# every version
# (a video or audio slide's media and the part it plays, and a slide's cover, too)
VERSION_FIXED = {"kind", "options", "qr", "media", "start", "end", "cut", "cover"}
# `cover:` — the newest issue's cover beside a slide's content (Grapevine's, La Viña's or both), on the layouts that
# list it below (bullets, columns, table, text, quote, live)
COVERS = ("gv", "lv", "both")
LAYOUTS = {   # layout → (required fields, optional fields)
    "title": (set(), {"subtitle", "lines"}),
    "section": ({"number"}, {"subtitle"}),
    "bullets": ({"items"}, {"numbered", "checklist", "cover"}),
    # checklist: tick boxes in place of the columns' bullets (a printed checklist in two languages …)
    "columns": ({"columns"}, {"style", "checklist", "cover"}),
    "table": ({"rows"}, {"header", "widths", "first_col_bold", "cover"}),
    "agenda": ({"items"}, set()),
    "quote": ({"quote", "credit"}, {"cover"}),
    "activity": ({"steps", "duration"}, {"materials", "numbered"}),
    "qa": (set(), {"prompts", "note"}),
    "resources": ({"links"}, set()),
    "credits": ({"sources"}, {"disclaimer", "note"}),
    "closing": (set(), {"message", "lines", "qr"}),
    "text": ({"body"}, {"style", "cover"}),
    "flow": ({"steps"}, set()),
    "live": ({"kind"}, {"intro", "options", "cover"}),
    # the committee's own video or recording (config/site.yml site.media, kind video / audio), streamed from its
    # Drive: the whole of it, or the part from `start` to `end` (seconds)
    "video": ({"media"}, {"intro", "start", "end", "cut", "caption"}),
    "audio": ({"media"}, {"intro", "start", "end", "cut", "caption"}),
}
# A site.media entry eleventy/site-media.js can play: a Drive id (the long part of its Drive link) and a kind
DRIVE_ID = re.compile(r"^[A-Za-z0-9_-]{20,}$")
MEDIA_KINDS = ("video", "audio")
# The line every deck keeps ("Not an official AA Grapevine, Inc. presentation"), or in a Spanish deck its Spanish
# words ("No es una presentación oficial de AA Grapevine, Inc.")
DISCLAIMER = re.compile(r"not an official aa grapevine|no es una presentaci[oó]n oficial de aa grapevine", re.I)
# Visitor-facing wording rules (slides AND notes — anyone can open the notes). AA shares experience rather than
# teaching; GVR / RLV service is a "position"; the site never talks about how its data is gathered.
BANNED = re.compile(
    r"\b(pdfs?|crawl\w*|scrap(?:e|es|ed|ing|er|ers)|robots?|bots?|automatically|autom[aá]ticamente|lessons?|"
    r"lecci[oó]n(?:es)?|trainers?|training|quiz\w*|courses?|curso|curriculum|class(?:es)?|clases?|teach\w*|taught|"
    r"enseñ\w*|capacitaci[oó]n|jobs?)\b", re.I)
# Attraction rather than promotion: describe, never sell.
PUSHY = re.compile(r"(before (?:the )?prices? (?:go up|goes up|rise|rises|increase|increases|change|changes)|"
                   r"subscribe (?:now|today)|\bhurry\b|last chance|don'?t miss out|limited[- ]time|act now)", re.I)
PHONE = re.compile(r"(?<!\d)(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]?\d{3}[ .-]\d{4}(?!\d)")
PHONE_OK = re.compile(r"^(?:\+?1[ .-]?)?\(?(?:800|888|877|866|855|844|833|212)\)?")   # toll-free; AA's New York offices
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
EMAIL_OK = re.compile(r"@(?:aagrapevine\.org|aalavina\.org|aa\.org|neta65\.org)$", re.I)
TOKEN = re.compile(r"\{(fill|live|slide):([^}]*)\}")
BRACE = re.compile(r"\{[a-z_]+(?::[^}]*)?\}")
# Every token a text may hold: the three above, a span in another language {lang:es}…{/lang}, a control's name
# {ui:customize}, and — at the start of a line of the notes — the versions it is for {only:short} / {not:short}
TOKEN_KNOWN = re.compile(r"\{(?:fill|live|slide|lang|ui|only|not):[^}]*\}")
CLOSE_TAG = re.compile(r"\{/[a-z_]*\}")
LANG_TAG = re.compile(r"\{lang:([^}]*)\}|\{/lang\}")
UI_TAG = re.compile(r"\{ui:([^}]*)\}")
VERSION_TAG = re.compile(r"\{(only|not):([^}]*)\}")
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
HTML = re.compile(r"<[A-Za-z/!]")
# The chair's paperwork (a deck's `paperwork:` block — the committee meeting's Customize → Agenda & notes): its
# texts (plain text), their own facts {paper:…} (the meeting a text is for — its guest speaker too — …) and "Start
# next month" (numbered rows of blanks: <row>_what / _who / _when for an action item, <row>_item / _status for old
# business)
PAPER_KEYS = ("meeting", "month", "after", "agenda", "meeting_es", "time_es", "committee_es", "speaker", "speaker_position",
              "speaker_topic", "speaker_es", "speaker_topic_es")
PAPER_TEXTS = ("agenda", "reminder", "minutes")
PAPER_ROWS = {"actions": ("what", "who", "when"), "old_business": ("item", "status")}
PAPER_TAG = re.compile(r"\{paper:([^}]*)\}")
PAPER_KNOWN = re.compile(r"\{(?:fill|live|paper|lang):[^}]*\}")


def url_ok(u: str) -> bool:
    return bool(re.match(r"^https://[^\s]+$", u) or re.match(r"^/(?!/)[^\s]*$", u) or EMAIL.fullmatch(u)
                or re.match(r"^mailto:[^\s]+$", u))


def is_int(v) -> bool:
    """A whole number — never true / false (YAML's yes / no), which Python counts as 1 / 0."""
    return isinstance(v, int) and not isinstance(v, bool)


def is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def minutes_ok(v) -> bool:
    """A slide's minutes: "about N minutes" as a number (0.25 … 30; 1¼ → 1.25, 30 seconds → 0.5)."""
    return is_num(v) and 0 < v <= 30


def phone_digits(s: str) -> str:
    """A U.S. number's ten digits, however it is written: "+1 346 248 7799" and "(346) 248-7799" → "3462487799"."""
    d = re.sub(r"\D", "", s)
    return d[1:] if len(d) == 11 and d.startswith("1") else d


_PUBLISHED: set[str] | None = None
_SITE_CFG: dict = {}


def site_config():
    """config/site.yml (None when it cannot be read) — read once."""
    if "cfg" not in _SITE_CFG:
        try:
            _SITE_CFG["cfg"] = yaml.safe_load(SITE_YML.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError):
            _SITE_CFG["cfg"] = None
    return _SITE_CFG["cfg"]


def read_media(path: Path) -> dict:
    """A registry of videos and recordings in its own YAML file (site.media's shape) — {} when it cannot be read."""
    try:
        m = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return {}
    return m if isinstance(m, dict) else {}


def media_registry() -> dict:
    """The committee's videos and recordings a `video` or `audio` slide may play: config/site.yml site.media ({}
    without any) — or, with PRESENTATIONS_MEDIA set, the registry in that file (the tests' own) —
    eleventy/filters/presentations.js mediaRegistry."""
    if os.environ.get("PRESENTATIONS_MEDIA"):
        return read_media(ROOT / os.environ["PRESENTATIONS_MEDIA"])
    cfg = site_config()
    site = cfg.get("site") if isinstance(cfg, dict) else None
    media = site.get("media") if isinstance(site, dict) else None
    return media if isinstance(media, dict) else {}


def fixture_media() -> dict:
    """The tests' own registry (tests/fixtures/presentations-media.yml)."""
    return read_media(MEDIA_FIXTURE)


def site_media(key, reg: dict | None = None) -> dict | None:
    """One entry of a registry (`reg`, else media_registry()) as eleventy/site-media.js siteMedia takes it: {kind,
    seconds} — None for a key that is not there, or an entry without a usable Drive id or kind."""
    reg = media_registry() if reg is None else reg
    m = reg.get(key) if isinstance(key, str) else None
    if not isinstance(m, dict):
        return None
    drive, kind = str(m.get("drive") or "").strip(), str(m.get("kind") or "").strip()
    if not DRIVE_ID.match(drive) or kind not in MEDIA_KINDS:
        return None
    sec = m.get("seconds")
    return {"kind": kind, "seconds": sec if is_num(sec) and sec > 0 else 0}


def clock(sec) -> str:
    """A length in seconds as a clock ("5:16", "1:02:03"), rounded to the second (half up, as the build's twin)."""
    n = max(0, math.floor(float(sec) + 0.5))
    h, m, x = n // 3600, (n % 3600) // 60, n % 60
    return (f"{h}:{m:02d}" if h else str(m)) + f":{x:02d}"


def media_part(s: dict, length) -> float | None:
    """The part a video or audio slide plays, in seconds: from `start` (0) to `end` (the media's length) — None when
    it cannot be told (a start or end that is not one, no length and no end, nothing to play)."""
    start = s.get("start", 0)
    if not (is_num(start) and start >= 0):
        return None
    end = s.get("end", length)
    if not (is_num(end) and end > start) or (length and (start >= length or end > length)):
        return None
    return end - start


def media_problems(s: dict, layout: str, w: str, reg: dict) -> list[str]:
    """A `video` / `audio` slide's media (`layout` its kind): a key of config/site.yml site.media (`reg`, check_deck's
    registry) whose entry eleventy/site-media.js can play (a Drive id and a kind), of the slide's kind, and the part it
    plays — `start` and `end` in seconds, within the media's length (its `seconds`)."""
    out: list[str] = []
    key = s.get("media")
    m = None
    if not isinstance(key, str) or key not in reg:
        out.append(f"{w}: media {key!r} — a video or recording of config/site.yml site.media: {sorted(reg)}")
    else:
        m = site_media(key, reg)
        if m is None:
            out.append(f"{w}: media {key!r} — its entry in config/site.yml site.media needs its Drive id (drive) and its "
                       f"kind (video or audio)")
        elif m["kind"] != layout:
            what = "a recording (kind: audio)" if m["kind"] == "audio" else "a video (kind: video)"
            plays = "a recording" if layout == "audio" else "a video"
            out.append(f"{w}: media {key!r} is {what} — {'an' if layout == 'audio' else 'a'} {layout!r} slide plays {plays}")
    length = m["seconds"] if m else 0
    noun = "recording" if layout == "audio" else "video"
    long = f" (the {noun} is {clock(length)} long)" if length else ""
    start, end = s.get("start"), s.get("end")
    if "start" in s:
        if not (is_num(start) and start >= 0):
            out.append(f"{w}: start — the second it starts at (0 or more)")
        elif length and start >= length:
            out.append(f"{w}: start is past the end{long}")
    if "end" in s:
        if not (is_num(end) and end > 0):
            out.append(f"{w}: end — the second it stops at (more than 0)")
        elif length and end > length:
            out.append(f"{w}: end is past the end{long}")
        elif is_num(start) and start >= 0 and end <= start:
            out.append(f"{w}: end must come after start")
    # `cut`: Google Drive's player taken away by itself then (counted from when Drive's page has loaded) — after the part's end, within the
    # media, never on a recording's part that starts later (dragged there from 0:00, it could be ahead of the count)
    if "cut" in s:
        cut = s.get("cut")
        if not (is_num(cut) and cut > 0):
            out.append(f"{w}: cut — the second by which the room screen takes Google Drive's player away by itself (more than 0)")
        elif not ("end" in s and is_num(end) and end > 0):
            out.append(f"{w}: cut needs an end (where the presenter pauses it)")
        elif cut <= end:
            out.append(f"{w}: cut must come after end")
        elif length and cut > length:
            out.append(f"{w}: cut is past the end{long}")
        elif layout == "audio" and is_num(start) and start > 0:
            out.append(f"{w}: cut — not on a recording's part that starts later (Google Drive's audio player starts at "
                       f"0:00 and is dragged to start)")
    return out


def published_phones() -> set[str]:
    """The phone numbers the site itself publishes — every number in config/site.yml (Zoom's dial-in numbers, AA
    Grapevine's customer service …) and the magazines' story lines (data/site/audio_project.json gv / lv `phone`) —
    as ten digits. Nobody's personal number: a deck may show them (better: {live:meeting_phone},
    {live:gv_audio_phone}, {live:lv_audio_phone}, which follow the site when a number changes)."""
    global _PUBLISHED
    if _PUBLISHED is None:
        found: set[str] = set()
        try:
            cfg = yaml.safe_load(SITE_YML.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError):
            cfg = None
        for _, text in strings(cfg):
            found.update(phone_digits(m.group(0)) for m in PHONE.finditer(text))
        try:
            audio = json.loads(AUDIO_PROJECT.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            audio = None
        for pub in ("gv", "lv"):
            line = audio.get(pub) if isinstance(audio, dict) else None
            phone = line.get("phone") if isinstance(line, dict) else None
            if isinstance(phone, str) and len(phone_digits(phone)) == 10:
                found.add(phone_digits(phone))
        _PUBLISHED = found
    return _PUBLISHED


def slide_minutes(s: dict, version) -> float:
    """A slide's minutes in a version: its `version_minutes` for that version, else its `minutes` (0 without either)."""
    vm = s.get("version_minutes")
    for v in (vm.get(version) if isinstance(vm, dict) and isinstance(version, str) else None, s.get("minutes")):
        if is_num(v):
            return float(v)
    return 0.0


def pair(v, where: str, out: list[str]) -> None:
    if not isinstance(v, dict) or not all(isinstance(v.get(k), str) and v[k].strip() for k in ("en", "es")):
        out.append(f"{where}: needs an English AND a Spanish text {{en: …, es: …}}")


def strings(node, path: str = ""):
    """(path, text) for every string under a node."""
    if isinstance(node, str):
        yield path, node
    elif isinstance(node, dict):
        for k, v in node.items():
            yield from strings(v, f"{path}.{k}" if path else str(k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from strings(v, f"{path}[{i}]")


def check_items(items, where: str, out: list[str], depth: int = 0) -> None:
    if not isinstance(items, list) or not items:
        out.append(f"{where}: needs a list with at least one item")
        return
    for i, it in enumerate(items):
        if isinstance(it, str):
            if not it.strip():
                out.append(f"{where}[{i}]: empty item")
        elif isinstance(it, dict) and depth == 0:
            if set(it) - {"text", "items"} or not isinstance(it.get("text"), str) or not it["text"].strip():
                out.append(f"{where}[{i}]: an item is a string or {{text: …, items: […]}}")
            if "items" in it:
                check_items(it["items"], f"{where}[{i}].items", out, depth + 1)
        else:
            out.append(f"{where}[{i}]: an item is a string" + (" (one level of sub-items only)" if depth else ""))


def changeable_fields(layout) -> set[str]:
    """The fields a version may give its own value on a slide of `layout` (version_fields): its title, eyebrow, source
    and takeaway, and the layout's own fields — not the ones the build makes the slide's data from."""
    req, opt = LAYOUTS.get(layout, (set(), set()))
    return ({"title", "eyebrow", "source", "takeaway"} | req | opt) - VERSION_FIXED


def lang_problems(text: str, pre: str, out: list[str]) -> None:
    """{lang:es}…{/lang} spans of one text (`pre` names it): "en" or "es", opened and closed on the same line, one at
    a time — the player marks each span with its language (a notes line, a paragraph or a few words)."""
    for line in text.split("\n"):
        open_ = None
        for m in LANG_TAG.finditer(line):
            if m.group(0) == "{/lang}":
                if open_ is None:
                    out.append(f"{pre}: {{/lang}} without its {{lang:…}}")
                open_ = None
                continue
            if m.group(1) not in LANGS:
                out.append(f'{pre}: {{lang:{m.group(1)}}} — the language is "en" or "es"')
            if open_ is not None:
                out.append(f"{pre}: a {{lang:…}} inside another one (close the first with {{/lang}})")
            open_ = m.group(1)
        if open_ is not None:
            out.append(f"{pre}: {{lang:{open_}}} without its {{/lang}} on the same line")


def field_problems(s: dict, layout: str, w: str, idset: set, reg: dict | None = None) -> list[str]:
    """The rules of a slide's own fields — its title, its texts, its layout's fields — as lines that start with `w`
    ("slide 12 (agenda)"). Run on the slide, and on the slide as each version shows it (version_fields)."""
    out: list[str] = []
    if not isinstance(s.get("title"), str) or not s["title"].strip():
        out.append(f"{w}: title required")
    for k in ("eyebrow", "source", "takeaway", "subtitle", "quote", "credit", "note", "message", "body", "intro", "caption"):
        if k in s and (not isinstance(s[k], str) or not s[k].strip()):
            out.append(f"{w}: {k} must be a non-empty string")
    if layout in STYLES and "style" in s and s["style"] not in STYLES[layout]:
        out.append(f"{w}: style {' | '.join(STYLES[layout])}")
    if layout == "title" and "lines" in s and (not isinstance(s["lines"], list)
                                                or not all(isinstance(x, str) for x in s["lines"])):
        out.append(f"{w}: lines — a list of strings")
    if layout == "section" and not (is_int(s.get("number")) or isinstance(s.get("number"), str)):
        out.append(f"{w}: number")
    if layout == "bullets":
        check_items(s.get("items"), f"{w}.items", out)
    if layout == "columns":
        cols = s.get("columns")
        if not isinstance(cols, list) or not 2 <= len(cols) <= 4:
            out.append(f"{w}: columns — 2 to 4")
        else:
            for j, c in enumerate(cols):
                if not isinstance(c, dict) or set(c) - {"heading", "gloss", "text", "items", "accent", "link"}:
                    out.append(f"{w}.columns[{j}]: {{heading, gloss, text | items, accent}}")
                    continue
                if ("text" in c) == ("items" in c):
                    out.append(f"{w}.columns[{j}]: text OR items")
                if "items" in c:
                    check_items(c["items"], f"{w}.columns[{j}].items", out)
                if "accent" in c and c["accent"] not in ACCENTS:
                    out.append(f"{w}.columns[{j}]: accent one of {sorted(ACCENTS)}")
    if layout == "table":
        rows, header = s.get("rows"), s.get("header")
        if not isinstance(rows, list) or not rows or not all(isinstance(r, list) and r for r in rows):
            out.append(f"{w}: rows — a list of rows (lists)")
        else:
            n = len(header) if isinstance(header, list) else len(rows[0])
            if header is not None and (not isinstance(header, list) or not all(isinstance(x, str) for x in header)):
                out.append(f"{w}: header — a list of strings")
            for j, r in enumerate(rows):
                if len(r) != n or not all(isinstance(x, (str, int, float)) for x in r):
                    out.append(f"{w}.rows[{j}]: {n} cells (text)")
            if "widths" in s and (not isinstance(s["widths"], list) or len(s["widths"]) != n
                                  or not all(isinstance(x, (int, float)) and x > 0 for x in s["widths"])):
                out.append(f"{w}: widths — {n} positive numbers")
    if layout == "agenda":
        items = s.get("items")
        if not isinstance(items, list) or not items:
            out.append(f"{w}: items")
        else:
            for j, it in enumerate(items):
                if not isinstance(it, dict) or set(it) - {"time", "title", "detail", "from"} \
                        or not isinstance(it.get("title"), str) or not isinstance(it.get("time"), str):
                    out.append(f"{w}.items[{j}]: {{time: \"0:08\", title, detail, from}}")
                elif "from" in it and it["from"] not in idset:
                    out.append(f"{w}.items[{j}]: from — no slide {it['from']!r}")
    if layout == "activity":
        check_items(s.get("steps"), f"{w}.steps", out)
        dur = s.get("duration")
        if not isinstance(dur, (int, float)) or isinstance(dur, bool) or dur <= 0:
            out.append(f"{w}: duration (the time card's minutes)")
        mat = s.get("materials")
        if mat is not None and not (isinstance(mat, str) or (isinstance(mat, list) and all(isinstance(x, str) for x in mat))):
            out.append(f"{w}: materials — text or a list")
    if layout == "qa" and "prompts" in s:
        check_items(s["prompts"], f"{w}.prompts", out)
    if layout == "resources":
        links = s.get("links")
        if not isinstance(links, list) or not links:
            out.append(f"{w}: links")
        else:
            for j, k in enumerate(links):
                if not isinstance(k, dict) or set(k) - {"label", "url", "note"} or not isinstance(k.get("label"), str):
                    out.append(f"{w}.links[{j}]: {{label, url, note}}")
                elif not isinstance(k.get("url"), str) or not url_ok(k["url"]):
                    out.append(f"{w}.links[{j}]: url {k.get('url')!r} — https://…, a site path /… or an e-mail")
    if layout == "credits":
        src = s.get("sources")
        if not isinstance(src, list) or not src or not all(isinstance(x, str) and x.strip() for x in src):
            out.append(f"{w}: sources — a list of strings")
    if layout == "closing":
        if "lines" in s and (not isinstance(s["lines"], list) or not all(isinstance(x, str) for x in s["lines"])):
            out.append(f"{w}: lines — a list of strings")
        if "qr" in s and (not isinstance(s["qr"], str) or not url_ok(s["qr"]) or EMAIL.fullmatch(s["qr"])):
            out.append(f"{w}: qr — a site path or an https:// address")
    if layout == "flow":
        steps = s.get("steps")
        if not isinstance(steps, list) or not 2 <= len(steps) <= 6:
            out.append(f"{w}: steps — 2 to 6")
        else:
            for j, st in enumerate(steps):
                if not isinstance(st, dict) or set(st) - {"title", "text"} or not isinstance(st.get("title"), str):
                    out.append(f"{w}.steps[{j}]: {{title, text}}")
    if layout == "live":
        kind = s.get("kind")
        if kind not in LIVE_KINDS:
            out.append(f"{w}: kind one of {sorted(LIVE_KINDS)}")
        else:
            opts = s.get("options", {})
            if not isinstance(opts, dict):
                out.append(f"{w}: options — a mapping")
            else:
                for k in opts:
                    if k not in LIVE_KINDS[kind]:
                        out.append(f"{w}: option {k!r} is not used by {kind!r} ({sorted(LIVE_KINDS[kind])})")
                if "limit" in opts and (not is_int(opts["limit"]) or not 1 <= opts["limit"] <= 24):
                    out.append(f"{w}: options.limit 1–24")
                # deadlines of both magazines: this many of EACH (3 + 3), within `limit`
                if "limit_each" in opts and (not is_int(opts["limit_each"]) or not 1 <= opts["limit_each"] <= 12):
                    out.append(f"{w}: options.limit_each 1–12 (rows of each magazine)")
                if "pub" in opts and opts["pub"] not in ("gv", "lv", "both"):
                    out.append(f"{w}: options.pub gv | lv | both")
                if "filter" in opts and opts["filter"] not in EVENT_FILTERS:
                    out.append(f"{w}: options.filter {' | '.join(EVENT_FILTERS)}")
                if "series" in opts and opts["series"] != "all":
                    out.append(f'{w}: options.series "all" (every date of a monthly series; default: once)')
                if kind == "qr" and (not isinstance(opts.get("url"), str) or not url_ok(opts["url"])):
                    out.append(f"{w}: options.url (a site path or https://) for the QR code")
    if layout in MEDIA_KINDS:
        out.extend(media_problems(s, layout, w, media_registry() if reg is None else reg))
    # the newest issue's cover beside the slide's content (the layouts that take one: LAYOUTS)
    if "cover" in s and s["cover"] not in COVERS:
        out.append(f'{w}: cover "gv" | "lv" | "both" (the newest issue\'s cover, as Home shows it)')
    return out


def paperwork_problems(d: dict, fill_keys: dict, idset: set, by_id: dict) -> list[str]:
    """The rules of a deck's `paperwork:` block (the committee meeting's agenda e-mail, reminder, draft notes and
    "Start next month") as lines that start with "paperwork". Its texts keep the slides' wording and privacy rules —
    they go out by e-mail and into minutes that may be posted — and are plain text: blanks ({fill:…}, never a
    notes_only one), facts ({live:…}), its own facts ({paper:…}) and Spanish spans. `fill_keys`: key → notes_only."""
    out: list[str] = []
    if "paperwork" not in d:
        return out
    pw = d["paperwork"]
    if not isinstance(pw, dict):
        return ["paperwork: a mapping"]
    for k in pw:
        if k not in ("agenda_slide", "speaker_slide", *PAPER_TEXTS, "next_month"):
            out.append(f"paperwork: unknown field {k!r}")
    if not any(k in pw for k in PAPER_TEXTS):
        out.append(f"paperwork: at least one text ({', '.join(PAPER_TEXTS)})")
    if "agenda_slide" in pw:
        a = pw["agenda_slide"]
        if not isinstance(a, str) or a not in idset:
            out.append(f"paperwork.agenda_slide: no slide {a!r}")
        elif not isinstance(by_id.get(a), dict) or by_id[a].get("layout") != "agenda":
            out.append(f"paperwork.agenda_slide: {a!r} is not an agenda slide")
    # the guest speaker's slide: a version that leaves it out (no guest speaker tonight) has no speaker lines either
    if "speaker_slide" in pw and (not isinstance(pw["speaker_slide"], str) or pw["speaker_slide"] not in idset):
        out.append(f"paperwork.speaker_slide: no slide {pw['speaker_slide']!r}")
    fills = d.get("fillins") if isinstance(d.get("fillins"), list) else []
    shared = {f["key"] for f in fills if isinstance(f, dict) and f.get("shared") is True and isinstance(f.get("key"), str)}
    for name in PAPER_TEXTS:
        if name not in pw:
            continue
        t = pw[name]
        w = f"paperwork.{name}"
        if not isinstance(t, dict):
            out.append(f"{w}: {{subject, body}}")
            continue
        for k in t:
            if k not in ("subject", "body"):
                out.append(f"{w}: unknown field {k!r}")
        for k in ("subject", "body"):
            text = t.get(k)
            pre = f"{w}.{k}"
            if not isinstance(text, str) or not text.strip():
                out.append(f"{pre}: a non-empty string")
                continue
            if k == "subject" and "\n" in text.strip():
                out.append(f"{pre}: one line")
            for m in TOKEN.finditer(text):
                kind, key = m.group(1), m.group(2)
                if kind == "fill":
                    if key not in fill_keys:
                        out.append(f"{pre}: {{fill:{key}}} is not in fillins")
                    elif fill_keys[key]:
                        out.append(f"{pre}: {{fill:{key}}} is notes_only (never in the paperwork)")
                elif kind == "live" and key not in LIVE_KEYS:
                    out.append(f"{pre}: unknown {{live:{key}}}")
            for m in PAPER_TAG.finditer(text):
                if m.group(1) not in PAPER_KEYS:
                    out.append(f"{pre}: unknown {{paper:{m.group(1)}}}")
            # the agenda's rows, one per line: a line of their own in a body
            if any("{paper:agenda}" in line and (k == "subject" or line.strip() != "{paper:agenda}") for line in text.split("\n")):
                out.append(f"{pre}: {{paper:agenda}} goes on a line of its own (in a body)")
            for m in BRACE.finditer(text):
                if not PAPER_KNOWN.fullmatch(m.group(0)):
                    out.append(f"{pre}: unknown placeholder {m.group(0)}")
            for m in CLOSE_TAG.finditer(text):
                if m.group(0) != "{/lang}":
                    out.append(f"{pre}: unknown placeholder {m.group(0)}")
            lang_problems(text, pre, out)
            if LINK.search(text):
                out.append(f"{pre}: plain text — write an address as it is, not [label](url)")
            if HTML.search(text):
                out.append(f"{pre}: no HTML (the paperwork is plain text)")
            for m in BANNED.finditer(text):
                out.append(f"{pre}: the word {m.group(0)!r} breaks the site's wording rules "
                           f"(…{text[max(0, m.start() - 40):m.end() + 40]}…)")
            if PUSHY.search(text):
                out.append(f"{pre}: sounds like selling ({PUSHY.search(text).group(0)!r}) — describe, never sell")
            for m in PHONE.finditer(text):
                if not PHONE_OK.match(m.group(0)) and phone_digits(m.group(0)) not in published_phones():
                    out.append(f"{pre}: a personal-looking phone number {m.group(0)!r} (write {{live:meeting_phone}} "
                               f"or {{live:meeting_zoom_id}})")
            for m in EMAIL.finditer(text):
                if not EMAIL_OK.search(m.group(0)):
                    out.append(f"{pre}: e-mail {m.group(0)!r} — only service addresses (aagrapevine.org, aalavina.org, "
                               f"aa.org, neta65.org)")
    if "next_month" in pw:
        nm = pw["next_month"]
        w = "paperwork.next_month"
        if not isinstance(nm, dict):
            out.append(f"{w}: a mapping")
        else:
            for k in nm:
                if k not in ("actions", "old_business", "minutes_month", "clear", "untick"):
                    out.append(f"{w}: unknown field {k!r}")
            for k, parts in PAPER_ROWS.items():
                if k not in nm:
                    continue
                rows = nm[k]
                if not isinstance(rows, list) or not rows or not all(isinstance(r, str) for r in rows):
                    out.append(f"{w}.{k}: a list of rows (the blanks' names without {' / '.join('_' + p for p in parts)})")
                    continue
                for r in rows:
                    for p in parts:
                        if f"{r}_{p}" not in fill_keys:
                            out.append(f"{w}.{k}: no blank {f'{r}_{p}'!r}")
            if ("actions" in nm) != ("old_business" in nm):
                out.append(f"{w}: actions AND old_business (open action items become next month's old business)")
            if "minutes_month" in nm and (not isinstance(nm["minutes_month"], str) or nm["minutes_month"] not in fill_keys):
                out.append(f"{w}.minutes_month: no blank {nm['minutes_month']!r}")
            if "clear" in nm:
                if not isinstance(nm["clear"], list) or not all(isinstance(x, str) for x in nm["clear"]):
                    out.append(f'{w}.clear: a list of blanks ("chair_*": every blank whose name starts with "chair_")')
                else:
                    for pat in nm["clear"]:
                        hits = [k for k in fill_keys if (k.startswith(pat[:-1]) if pat.endswith("*") else k == pat)]
                        if not hits:
                            out.append(f"{w}.clear: {pat!r} names no blank")
                        for k in hits:
                            if k in shared:
                                out.append(f"{w}.clear: {k!r} is shared by every presentation (never cleared)")
            if "untick" in nm:
                if not isinstance(nm["untick"], list) or not all(isinstance(x, str) for x in nm["untick"]):
                    out.append(f"{w}.untick: a list of slide ids")
                else:
                    for sid in nm["untick"]:
                        if sid not in idset:
                            out.append(f"{w}.untick: no slide {sid!r}")
                        elif not (isinstance(by_id.get(sid), dict) and by_id[sid].get("checklist") is True):
                            out.append(f"{w}.untick: {sid!r} is not a checklist")
    return out


def check_deck(path: Path, media: dict | None = None) -> list[str]:
    """Every problem in one deck file, as readable lines (empty = fine). `media`: the registry its video and audio
    slides may play (media_registry() — config/site.yml site.media — when left out)."""
    out: list[str] = []
    reg = media_registry() if media is None else media
    try:
        d = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        return [f"{path.name}: not valid YAML: {e}"]
    if not isinstance(d, dict):
        return [f"{path.name}: the file must be a mapping"]
    allowed_top = {"id", "order", "lang", "title", "short", "eyebrow", "footer", "minutes", "icon", "tone",
                   "drive_title", "card", "presets", "fillins", "slides", "paperwork"}
    for k in d:
        if k not in allowed_top:
            out.append(f"unknown top-level field {k!r}")
    if d.get("id") != path.stem:
        out.append(f"id {d.get('id')!r} must be the file name {path.stem!r}")
    if not is_int(d.get("order")) or not 1 <= d["order"] <= 99:
        out.append("order: a whole number 1–99")
    if d.get("lang") not in LANGS:
        out.append('lang: "en" or "es" (the language the presentation is written in)')
    for k in ("title", "short", "eyebrow", "footer", "icon"):
        if not isinstance(d.get(k), str) or not d[k].strip():
            out.append(f"{k}: a non-empty string")
    if not is_int(d.get("minutes")) or not 5 <= d["minutes"] <= 240:
        out.append("minutes: a whole number 5–240")
    if d.get("tone") not in TONES:
        out.append(f"tone: one of {sorted(TONES)}")
    if "drive_title" in d and (not isinstance(d["drive_title"], str) or not d["drive_title"].strip()):
        out.append("drive_title: a string")
    icon = d.get("icon")
    if isinstance(icon, str) and (ROOT / "node_modules" / "lucide-static").exists():
        if not ((ROOT / "node_modules" / "lucide-static" / "icons" / f"{icon}.svg").exists()
                or (ROOT / "src" / "_includes" / "icons" / f"{icon}.svg").exists()):
            out.append(f"icon {icon!r}: no such lucide icon")
    card = d.get("card") if isinstance(d.get("card"), dict) else {}
    for k in ("title", "summary", "audience"):
        pair(card.get(k), f"card.{k}", out)

    slides = d.get("slides")
    if not isinstance(slides, list) or len(slides) < 5:
        return out + ["slides: a list of at least 5 slides"]
    ids: list[str] = []
    for i, s in enumerate(slides):
        sid = s.get("id") if isinstance(s, dict) else None
        if not isinstance(sid, str) or not ID.match(sid):
            out.append(f"slide {i + 1}: id {sid!r} must be lowercase letters, digits and dashes")
        elif sid in ids:
            out.append(f"slide {i + 1}: duplicate id {sid!r}")
        ids.append(sid if isinstance(sid, str) else f"#{i + 1}")
    idset = set(ids)
    by_id = {s.get("id"): s for s in slides if isinstance(s, dict)}

    # presenter blanks
    fill_keys: dict[str, bool] = {}
    fills = d.get("fillins") if isinstance(d.get("fillins"), list) else []
    if "fillins" in d and not isinstance(d["fillins"], list):
        out.append("fillins: a list")
    for j, f in enumerate(fills):
        w = f"fillins[{j}]"
        if not isinstance(f, dict):
            out.append(f"{w}: a mapping")
            continue
        for k in f:
            if k not in {"key", "label", "hint", "default", "shared", "notes_only"}:
                out.append(f"{w}: unknown field {k!r}")
        key = f.get("key")
        if not isinstance(key, str) or not KEY.match(key):
            out.append(f"{w}: key {key!r} must be lowercase letters, digits and _")
        elif key in fill_keys:
            out.append(f"{w}: duplicate key {key!r}")
        else:
            fill_keys[key] = bool(f.get("notes_only"))
        pair(f.get("label"), f"{w}.label", out)
        if not isinstance(f.get("hint"), str) or not f["hint"].strip():
            out.append(f"{w}: hint (what an empty blank shows) is required")
        for k in ("default",):
            if k in f and not isinstance(f[k], str):
                out.append(f"{w}.{k}: a string")
        for k in ("shared", "notes_only"):
            if k in f and not isinstance(f[k], bool):
                out.append(f"{w}.{k}: true or false")

    # versions
    presets = d.get("presets")
    preset_ids: list[str] = []
    if not isinstance(presets, list) or not presets:
        out.append("presets: at least one (the first is the full version)")
        presets = []
    for j, p in enumerate(presets):
        w = f"presets[{j}]"
        if not isinstance(p, dict):
            out.append(f"{w}: a mapping")
            continue
        for k in p:
            if k not in {"id", "label", "minutes", "hide", "only", "note"}:
                out.append(f"{w}: unknown field {k!r}")
        pid = p.get("id")
        if not isinstance(pid, str) or not ID.match(pid) or pid in preset_ids:
            out.append(f"{w}: id {pid!r} must be unique, lowercase letters, digits and dashes")
        preset_ids.append(pid)
        pair(p.get("label"), f"{w}.label", out)
        if "note" in p:
            pair(p.get("note"), f"{w}.note", out)
        if not is_int(p.get("minutes")) or not 1 <= p["minutes"] <= 240:
            out.append(f"{w}: minutes, a whole number")
        if "hide" in p and "only" in p:
            out.append(f"{w}: hide OR only, not both")
        if j == 0 and ("hide" in p or "only" in p):
            out.append(f"{w}: the first version is the full one (no hide / only)")
        for k in ("hide", "only"):
            if k in p:
                if not isinstance(p[k], list) or not p[k]:
                    out.append(f"{w}.{k}: a list of slide ids")
                    continue
                for x in p[k]:
                    if x not in idset:
                        out.append(f"{w}.{k}: no slide {x!r}")
                    elif by_id[x].get("facilitator"):
                        out.append(f"{w}.{k}: {x!r} is a facilitator slide (never in the show)")

    # slides
    has_disclaimer = False
    for i, s in enumerate(slides):
        if not isinstance(s, dict):
            out.append(f"slide {i + 1}: a mapping")
            continue
        sid = s.get("id")
        w = f"slide {i + 1} ({sid})"
        layout = s.get("layout")
        if layout not in LAYOUTS:
            out.append(f"{w}: layout {layout!r} is not one of {sorted(LAYOUTS)}")
            continue
        req, opt = LAYOUTS[layout]
        for k in s:
            if k not in COMMON | req | opt:
                out.append(f"{w}: unknown field {k!r} for layout {layout!r}")
        for k in req:
            if k not in s:
                out.append(f"{w}: {layout!r} needs {k!r}")
        fac = s.get("facilitator") is True
        for k in ("optional", "starts_off", "facilitator", "handout", "numbered", "checklist", "first_col_bold",
                  "disclaimer"):
            if k in s and not isinstance(s[k], bool):
                out.append(f"{w}: {k} must be true or false")
        # (`handout`: printed for the participants — a facilitator page, or a slide that is shown AND printed)
        if fac and (s.get("optional") or s.get("starts_off")):
            out.append(f"{w}: a facilitator slide is never in the show (no optional / starts_off)")
        notes = s.get("notes")
        if not isinstance(notes, str) or not notes.strip():
            out.append(f"{w}: notes required")
        else:
            if not fac and len(notes.split()) < 25:
                out.append(f"{w}: notes look thin (< 25 words): say what to SAY, DO and ASK")
            if re.search(r"(?m)^\s*(?:TIME|TIEMPO):", notes):  # (a Spanish deck's "TIEMPO:" too)
                out.append(f"{w}: no TIME: line in the notes — give `minutes:` (the player writes the TIME line)")
            if re.search(r"(?i)\b(right-click|hide slide|this file|powerpoint|\.pptx)\b", notes) and not fac:
                out.append(f"{w}: notes still talk about PowerPoint (hidden slides, this file …) — say what to do "
                           f"in the web player (Customize → …)")
        m = s.get("minutes")
        if fac:
            if m not in (None, 0):
                out.append(f"{w}: a facilitator slide has no minutes")
        elif not minutes_ok(m):
            out.append(f"{w}: minutes (0.25–30) required")
        # a video or recording takes at least the part it plays (less half a minute: the words around it are in the
        # slide before and the one after) — in every version
        if not fac and layout in MEDIA_KINDS:
            mm = site_media(s.get("media"), reg)
            part = media_part(s, mm["seconds"]) if mm and mm["kind"] == layout else None
            if part:
                need = part / 60 - 0.5
                say = f"the part it plays is {clock(part)} long: give it at least that, less half a minute"
                if minutes_ok(m) and m < need:
                    out.append(f"{w}: minutes — {say}")
                if isinstance(s.get("version_minutes"), dict):
                    for k, v in s["version_minutes"].items():
                        if minutes_ok(v) and v < need:
                            out.append(f"{w}: version_minutes.{k} — {say}")
        # any slide: on a section slide the colour of its part (the slides after it take it), else this slide's own
        if "accent" in s and s["accent"] not in ACCENTS:
            out.append(f"{w}: accent one of {sorted(ACCENTS)}")
        # a slide written in Spanish (a handout, an announcement to read): the player marks it lang="es"
        if "lang" in s and s["lang"] not in LANGS:
            out.append(f'{w}: lang is "en" or "es" (the language the slide is written in)')
        # a handout page prints landscape, unless it says portrait
        if "print" in s:
            if s["print"] not in PRINTS:
                out.append(f'{w}: print is "portrait" or "landscape"')
            elif s.get("handout") is not True:
                out.append(f"{w}: print is for a handout page (handout: true)")
        if "version_notes" in s:
            vn = s["version_notes"]
            if not isinstance(vn, dict) or not vn:
                out.append(f"{w}: version_notes {{<version id>: text}}")
            else:
                for k, v in vn.items():
                    if k not in preset_ids:
                        out.append(f"{w}: version_notes for an unknown version {k!r}")
                    if not isinstance(v, str) or not v.strip():
                        out.append(f"{w}: version_notes.{k} must be text")
        # this slide's minutes in a version (its schedule, TIME lines and the sums below use them)
        if "version_minutes" in s:
            vm = s["version_minutes"]
            if not isinstance(vm, dict) or not vm:
                out.append(f"{w}: version_minutes {{<version id>: minutes}}")
            else:
                for k, v in vm.items():
                    if k not in preset_ids:
                        out.append(f"{w}: version_minutes for an unknown version {k!r}")
                    if not minutes_ok(v):
                        out.append(f"{w}: version_minutes.{k} must be minutes (0.25–30)")
        for k in ("show_from", "show_until"):
            if k in s and (not isinstance(s[k], str) or not DAY.match(s[k])):
                out.append(f'{w}: {k} must be a quoted "YYYY-MM-DD"')
        if isinstance(s.get("show_from"), str) and isinstance(s.get("show_until"), str) and s["show_from"] > s["show_until"]:
            out.append(f"{w}: show_from is after show_until")
        if "when" in s and s["when"] != "price_notice":
            out.append(f'{w}: when: "price_notice" is the only condition')

        # the slide's own fields (its title, its texts, its layout's fields)
        own = field_problems(s, layout, w, idset, reg)
        out.extend(own)
        # a version's own value for some of them (an agenda's title, an activity's duration …): only a field of the
        # layout, and the slide as that version shows it keeps every rule (only what is new there is named)
        if "version_fields" in s:
            vf = s["version_fields"]
            if not isinstance(vf, dict) or not vf:
                out.append(f"{w}: version_fields {{<version id>: {{<field>: value}}}}")
            else:
                changeable = changeable_fields(layout)
                seen = set(own)
                for k, v in vf.items():
                    if k not in preset_ids:
                        out.append(f"{w}: version_fields for an unknown version {k!r}")
                    if not isinstance(v, dict) or not v:
                        out.append(f"{w}: version_fields.{k} {{<field>: value}}")
                        continue
                    for f in v:
                        if f not in changeable:
                            out.append(f"{w}: version_fields.{k}: {f!r} is not a field a version can change on a {layout!r} slide")
                    pre = f"{w} version_fields.{k}"
                    shown = {**s, **{f: x for f, x in v.items() if f in changeable}}
                    for line in field_problems(shown, layout, pre, idset, reg):
                        if w + line[len(pre):] not in seen:
                            out.append(line)

        # every text of the slide: tokens, links, wording, privacy
        allow = s.get("allow_words") or []
        if not isinstance(allow, list) or not all(isinstance(x, str) for x in allow):
            out.append(f"{w}: allow_words — a list of words")
            allow = []
        allow_l = {x.lower() for x in allow}
        used_allow: set[str] = set()
        # (not the names: a slide's media key, its cover's magazine)
        for where, text in strings({k: v for k, v in s.items() if k not in ("id", "layout", "accent", "when", "lang", "print",
                                                                           "show_from", "show_until", "allow_words", "media",
                                                                           "cover")}):
            if DISCLAIMER.search(text):
                has_disclaimer = True
            # (a version's own quote or sources are as verbatim as the slide's: "version_fields.short.quote" → "quote")
            field = ".".join(where.split(".")[2:]) if where.startswith("version_fields.") else where
            exempt = (layout == "quote" and field == "quote") or (layout == "credits" and field.startswith("sources"))
            for m in TOKEN.finditer(text):
                kind, key = m.group(1), m.group(2)
                if kind == "fill":
                    if key not in fill_keys:
                        out.append(f"{w} {where}: {{fill:{key}}} is not in fillins")
                    elif fill_keys[key] and not where.startswith(("notes", "version_notes")):
                        out.append(f"{w} {where}: {{fill:{key}}} is notes_only (never on a slide)")
                elif kind == "live" and key not in LIVE_KEYS:
                    out.append(f"{w} {where}: unknown {{live:{key}}}")
                elif kind == "slide" and key not in idset:
                    out.append(f"{w} {where}: {{slide:{key}}} — no such slide")
            for m in BRACE.finditer(text):
                if not TOKEN_KNOWN.fullmatch(m.group(0)):
                    out.append(f"{w} {where}: unknown placeholder {m.group(0)}")
            for m in CLOSE_TAG.finditer(text):
                if m.group(0) != "{/lang}":
                    out.append(f"{w} {where}: unknown placeholder {m.group(0)}")
            lang_problems(text, f"{w} {where}", out)
            for m in UI_TAG.finditer(text):
                if m.group(1) not in UI_KEYS:
                    out.append(f"{w} {where}: unknown {{ui:{m.group(1)}}} — a control of the player: {', '.join(UI_KEYS)}")
            # {only:short,visit} / {not:short}: a line of the notes for some versions only (a TRANSITION to a slide
            # another version leaves out …) — at the start of the line, naming versions of the deck
            for m in VERSION_TAG.finditer(text):
                tag, kind, ids = m.group(0), m.group(1), [x.strip() for x in m.group(2).split(",")]
                if where != "notes" or text[text.rfind("\n", 0, m.start()) + 1:m.start()].strip():
                    out.append(f"{w} {where}: {{{kind}:…}} goes at the start of a line of the notes")
                    continue
                if not any(ids):
                    out.append(f"{w} {where}: {tag} names no version")
                for x in ids:
                    if x and x not in preset_ids:
                        out.append(f"{w} {where}: {tag} — no version {x!r}")
            for m in LINK.finditer(text):
                if not url_ok(m.group(2)):
                    out.append(f"{w} {where}: link {m.group(2)!r} — https://…, a site path or an e-mail")
            if HTML.search(text):
                out.append(f"{w} {where}: no HTML in the text (use **bold**, _italic_, [label](url))")
            if not exempt:
                for m in BANNED.finditer(text):
                    word = m.group(0).lower()
                    if word in allow_l:
                        used_allow.add(word)
                        continue
                    out.append(f"{w} {where}: the word {m.group(0)!r} breaks the site's wording rules "
                               f"(…{text[max(0, m.start() - 40):m.end() + 40]}…)")
                if PUSHY.search(text):
                    out.append(f"{w} {where}: sounds like selling ({PUSHY.search(text).group(0)!r}) — describe, never sell")
            for m in PHONE.finditer(text):
                if not PHONE_OK.match(m.group(0)) and phone_digits(m.group(0)) not in published_phones():
                    out.append(f"{w} {where}: a personal-looking phone number {m.group(0)!r} (a Zoom meeting ID? "
                               f"write {{live:meeting_zoom_id}} / {{live:lv_workshop_zoom_id}}; the site's own numbers: "
                               f"{{live:meeting_phone}}, {{live:gv_audio_phone}}, {{live:lv_audio_phone}})")
            for m in EMAIL.finditer(text):
                if not EMAIL_OK.search(m.group(0)):
                    out.append(f"{w} {where}: e-mail {m.group(0)!r} — only service addresses (aagrapevine.org, "
                               f"aalavina.org, aa.org, neta65.org)")
        for word in allow_l - used_allow:
            out.append(f"{w}: allow_words {word!r} is not used on this slide (remove it)")
        if layout == "quote" and isinstance(s.get("credit"), str) and not s["credit"].strip():
            out.append(f"{w}: a quote needs its credit line")

    # the chair's paperwork (Customize → Agenda & notes)
    out.extend(paperwork_problems(d, fill_keys, idset, by_id))

    if not has_disclaimer:
        out.append('no slide says "Not an official AA Grapevine, Inc. presentation" (keep it, as in the deck)')

    # lengths: the full version ≈ the deck's minutes, each version ≈ its own — a slide counts with its
    # version_minutes for that version, else its minutes; a version's `only` shows its slides even when they
    # start off. (Sums are rounded half up, as the build's twin does.)
    def total(shown: list[dict], version) -> float:
        return sum(slide_minutes(x, version) for x in shown)
    full = presets[0].get("id") if presets and isinstance(presets[0], dict) else None
    base = [x for x in slides if isinstance(x, dict) and not x.get("facilitator") and not x.get("starts_off")]
    if is_int(d.get("minutes")) and base:
        t = total(base, full)
        if not 0.75 * d["minutes"] <= t <= 1.25 * d["minutes"]:
            out.append(f"the slides' minutes add up to {math.floor(t + 0.5)}, the deck says {d['minutes']}")
    for p in presets:
        if not isinstance(p, dict) or not is_int(p.get("minutes")):
            continue
        if "only" in p and isinstance(p["only"], list):
            shown = [by_id[x] for x in p["only"] if isinstance(x, str) and x in by_id]
        else:
            hide = {x for x in p["hide"] if isinstance(x, str)} if isinstance(p.get("hide"), list) else set()
            shown = [x for x in base if x.get("id") not in hide]
        t = total(shown, p.get("id"))
        if shown and not 0.7 * p["minutes"] <= t <= 1.3 * p["minutes"]:
            out.append(f"version {p.get('id')!r}: its slides add up to {math.floor(t + 0.5)} minutes, it says {p['minutes']}")
    return out


def update_two_deck() -> dict:
    """A deck of the rules added on 2026-10-02 (SPEC "UPDATE 2"), right and wrong: version_minutes (and the sums that
    use them), a slide's lang, a handout that is also shown, a non-section accent, a version's `only` naming a slide
    that starts off, the phone numbers the site publishes. PresentationFiles names what the checker says of it; the
    build's twin must say the same (tests/test_presentations_build.py)."""
    # the site's own numbers, as it publishes them today (Zoom's first dial-in number, AA Grapevine's customer
    # service abroad, the two story lines)
    cfg = yaml.safe_load(SITE_YML.read_text(encoding="utf-8")) or {}
    dial = (((cfg.get("phone_access") or {}).get("numbers") or [{}])[0] or {}).get("number") or ""
    intl = (cfg.get("links") or {}).get("support_phone_intl") or ""
    try:
        audio = json.loads(AUDIO_PROJECT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        audio = {}
    story = [str(((audio or {}).get(p) or {}).get("phone") or "") for p in ("gv", "lv")]
    notes = "SAY: " + " ".join(["word"] * 30)

    def s(i: str, layout: str = "bullets", **kw) -> dict:
        out = {"id": i, "layout": layout, "title": f"Slide {i}", "notes": notes, "minutes": 1}
        if layout == "bullets":
            out["items"] = ["An item"]
        out.update(kw)
        return out
    return {
        "id": "update-two", "order": 1, "lang": "en", "title": "T", "short": "S", "eyebrow": "E", "footer": "F",
        "minutes": 20, "icon": "book-open", "tone": "gv",
        "card": {k: {"en": "a", "es": "b"} for k in ("title", "summary", "audience")},
        "presets": [
            {"id": "full", "label": {"en": "Full", "es": "Completo"}, "minutes": 20},
            # right only with vm-ok's version_minutes (1 minute instead of 8)
            {"id": "short", "label": {"en": "Short", "es": "Breve"}, "minutes": 10, "hide": ["phones", "bad-lang"]},
            # wrong only because of them (30 minutes instead of 8)
            {"id": "long", "label": {"en": "Long", "es": "Larga"}, "minutes": 18, "hide": ["phones"]},
            # the slide that starts off counts: 1 + 3 + 1
            {"id": "visit", "label": {"en": "Visit", "es": "Visita"}, "minutes": 5, "only": ["title", "off-in-visit", "credits"]},
            # 2.5 minutes: "3" in both checkers (rounded half up)
            {"id": "half", "label": {"en": "Half", "es": "Media"}, "minutes": 10, "only": ["vm-ok"]},
        ],
        "slides": [
            s("title", "title"),
            s("handout-shown", handout=True, minutes=2),
            s("own-accent", accent="lv"),
            s("spanish", "text", lang="es", title="Comparte tu historia",
              body="Escribe a manuscritoslv@aagrapevine.org o graba tu historia por teléfono."),
            s("bad-lang", lang="fr"),
            s("phones", items=[f"By phone: {dial} (Houston)", f"Story lines: {story[0]} · {story[1]}",
                               f"AA Grapevine customer service: {intl}", "A member's cell: 214-555-0142"]),
            s("vm-ok", minutes=8, version_minutes={"short": 1, "long": 30, "half": 2.5}),
            s("vm-unknown", version_minutes={"nope": 2}),
            s("vm-bad", version_minutes={"short": "two"}),
            s("vm-empty", version_minutes={}),
            s("off-in-visit", starts_off=True, optional=True, minutes=3),
            s("credits", "credits", sources=["Not an official AA Grapevine, Inc. presentation."]),
        ],
    }


UPDATE_TWO_PROBLEMS = [
    'slide 5 (bad-lang): lang is "en" or "es" (the language the slide is written in)',
    "slide 6 (phones) items[3]: a personal-looking phone number '214-555-0142' (a Zoom meeting ID? write "
    "{live:meeting_zoom_id} / {live:lv_workshop_zoom_id}; the site's own numbers: {live:meeting_phone}, "
    "{live:gv_audio_phone}, {live:lv_audio_phone})",
    "slide 8 (vm-unknown): version_minutes for an unknown version 'nope'",
    "slide 9 (vm-bad): version_minutes.short must be minutes (0.25–30)",
    "slide 10 (vm-empty): version_minutes {<version id>: minutes}",
    "version 'long': its slides add up to 40 minutes, it says 18",
    "version 'half': its slides add up to 3 minutes, it says 10",
]


def update_three_deck() -> dict:
    """A deck of the rules added on 2026-10-02 after the review (SPEC "UPDATE 3"), right and wrong: version_fields,
    notes lines for some versions only ({only:…} / {not:…}), {lang:es}…{/lang} spans, {ui:…} control names, the text
    styles "script" and "break", `print` on handout pages, the deadlines' limit_each, the events' "assemblies" filter,
    the new {live:…} keys and "taught" among the classroom words — and, from the fix round, `checklist` on columns
    and {live:meeting_day}. PresentationFiles names what the checker says of it; the build's twin must say the same
    (tests/test_presentations_build.py)."""
    notes = "SAY: " + " ".join(["word"] * 30)

    def s(i: str, layout: str = "bullets", **kw) -> dict:
        out = {"id": i, "layout": layout, "title": f"Slide {i}", "notes": notes, "minutes": 1}
        if layout == "bullets":
            out["items"] = ["An item"]
        out.update(kw)
        return out
    return {
        "id": "update-three", "order": 1, "lang": "en", "title": "T", "short": "S", "eyebrow": "E", "footer": "F",
        "minutes": 30, "icon": "book-open", "tone": "gv",
        "card": {k: {"en": "a", "es": "b"} for k in ("title", "summary", "audience")},
        "presets": [
            {"id": "full", "label": {"en": "Full", "es": "Completo"}, "minutes": 30},
            {"id": "short", "label": {"en": "Short", "es": "Breve"}, "minutes": 25, "hide": ["break"]},
            {"id": "visit", "label": {"en": "Visit", "es": "Visita"}, "minutes": 3, "only": ["title", "agenda", "credits"]},
        ],
        "slides": [
            # right: per-version text, notes lines for some versions, spans in Spanish, control names, the new keys
            s("title", "title", notes=notes + "\n{only:short} TRANSITION: the short version goes straight to the agenda."
              "\n{not:visit, short}TRANSITION: the full version stops for a break first."
              "\nDO: open {ui:customize} → {ui:your_details}, then {ui:prepare} and {ui:print}."),
            s("agenda", "agenda", items=[{"time": "0:00", "title": "Welcome", "from": "title"}],
              version_fields={"short": {"title": "Today's plan (about 25 minutes)"}, "visit": {"items": [{"time": "0:00", "title": "Hello"}]}}),
            s("activity", "activity", steps=["Write", "Share"], duration=10,
              version_fields={"short": {"duration": 5, "steps": ["Write three lines"], "takeaway": "Short and sweet"}}),
            s("break", "text", style="break", body="A ten-minute break"),
            s("script", "text", style="script", lang="es", body="Anuncio: ‹fecha› en ‹lugar›.",
              notes=notes + "\n{lang:es}EN ESPAÑOL: léelo despacio.{/lang}\nSAY: then {lang:es}gracias{/lang} in Spanish."),
            s("spans", items=["We say {lang:es}bienvenidos{/lang} and {lang:en}welcome{/lang}"]),
            s("new-keys", items=["{live:meeting_month} meeting, {live:meeting_day} · next assembly {live:assembly_next}",
                                 "{live:gv_open_meeting} · {live:lv_open_meeting} · {live:open_meeting_zoom}",
                                 "Themes: {live:gv_theme} · {live:lv_theme}"]),
            s("deadlines", "live", kind="deadlines", options={"pub": "both", "limit": 6, "limit_each": 3}),
            s("assemblies", "live", kind="events", options={"filter": "assemblies", "limit": 3}),
            s("handout-portrait", "text", facilitator=True, handout=True, print="portrait", minutes=None, body="A handout"),
            s("handout-landscape", handout=True, print="landscape"),
            s("quote", "quote", quote="We teach", credit="X", version_fields={"short": {"quote": "We taught"}}),
            # wrong
            s("notes-versions", notes=notes + "\n{only:nope} TRANSITION: x\n{not:} TRANSITION: y"
              "\nSAY: in the middle {only:short} of a line"),
            s("only-on-slide", items=["{only:short} An item"]),
            s("lang-bad", items=["{lang:fr}Bonjour{/lang}", "{lang:es}abierto", "cerrado{/lang}", "{lang:es}a {lang:en}b{/lang}"],
              takeaway="{lang:es}line one\nline two{/lang}"),
            s("tags-bad", items=["{ui:settings}", "{/bold}", "{lang}"]),
            s("styles-bad", "text", style="panels", body="x"),
            s("columns-style", "columns", style="script", columns=[{"heading": "A", "text": "a"}, {"heading": "B", "text": "b"}]),
            s("print-not-handout", print="portrait"),
            s("print-bad", handout=True, print="sideways"),
            s("vf-unknown", version_fields={"nope": {"title": "x"}}),
            s("vf-fields", version_fields={"short": {"minutes": 3, "notes": "x", "items": ["ok"]}}),
            s("vf-live", "live", kind="deadlines", version_fields={"short": {"options": {"limit": 2}, "intro": "Due soon"}}),
            s("vf-values", "activity", steps=["a"], duration=3, version_fields={"short": {"duration": 0, "steps": [], "title": ""}}),
            s("vf-shape", version_fields={"short": "text"}),
            s("vf-empty", version_fields={}),
            s("vf-words", version_fields={"short": {"title": "Our training"}}),
            s("limit-each-bad", "live", kind="deadlines", options={"limit_each": 0}),
            s("limit-each-events", "live", kind="events", options={"limit_each": 2}),
            s("sponsor-words", items=["What my sponsor taught me"]),
            # the fix round: tick boxes in columns (a printed checklist in English and in Spanish) — and not "yes"
            s("columns-checklist", "columns", checklist=True, facilitator=True, handout=True, minutes=None,
              columns=[{"heading": "Revision checklist", "items": ["Is it true?"]},
                       {"heading": "Lista de revisión", "items": ["¿Es verdad?"]}]),
            s("columns-checklist-bad", "columns", checklist="yes", columns=[{"heading": "A", "text": "a"}, {"heading": "B", "text": "b"}]),
            s("credits", "credits", sources=["Not an official AA Grapevine, Inc. presentation."]),
        ],
    }


UPDATE_THREE_PROBLEMS = [
    "slide 13 (notes-versions) notes: {only:nope} — no version 'nope'",
    "slide 13 (notes-versions) notes: {not:} names no version",
    "slide 13 (notes-versions) notes: {only:…} goes at the start of a line of the notes",
    "slide 14 (only-on-slide) items[0]: {only:…} goes at the start of a line of the notes",
    'slide 15 (lang-bad) items[0]: {lang:fr} — the language is "en" or "es"',
    "slide 15 (lang-bad) items[1]: {lang:es} without its {/lang} on the same line",
    "slide 15 (lang-bad) items[2]: {/lang} without its {lang:…}",
    "slide 15 (lang-bad) items[3]: a {lang:…} inside another one (close the first with {/lang})",
    "slide 15 (lang-bad) takeaway: {lang:es} without its {/lang} on the same line",
    "slide 15 (lang-bad) takeaway: {/lang} without its {lang:…}",
    "slide 16 (tags-bad) items[0]: unknown {ui:settings} — a control of the player: customize, version, slides, edit, "
    "add, your_details, prepare, save_share, notes, overview, presenter_view, print, full_screen, black_screen, paperwork",
    "slide 16 (tags-bad) items[1]: unknown placeholder {/bold}",
    "slide 16 (tags-bad) items[2]: unknown placeholder {lang}",
    "slide 17 (styles-bad): style script | break",
    "slide 18 (columns-style): style panels | cards | plain",
    "slide 19 (print-not-handout): print is for a handout page (handout: true)",
    'slide 20 (print-bad): print is "portrait" or "landscape"',
    "slide 21 (vf-unknown): version_fields for an unknown version 'nope'",
    "slide 22 (vf-fields): version_fields.short: 'minutes' is not a field a version can change on a 'bullets' slide",
    "slide 22 (vf-fields): version_fields.short: 'notes' is not a field a version can change on a 'bullets' slide",
    "slide 23 (vf-live): version_fields.short: 'options' is not a field a version can change on a 'live' slide",
    "slide 24 (vf-values) version_fields.short: title required",
    "slide 24 (vf-values) version_fields.short.steps: needs a list with at least one item",
    "slide 24 (vf-values) version_fields.short: duration (the time card's minutes)",
    "slide 25 (vf-shape): version_fields.short {<field>: value}",
    "slide 26 (vf-empty): version_fields {<version id>: {<field>: value}}",
    "slide 27 (vf-words) version_fields.short.title: the word 'training' breaks the site's wording rules (…Our training…)",
    "slide 28 (limit-each-bad): options.limit_each 1–12 (rows of each magazine)",
    "slide 29 (limit-each-events): option 'limit_each' is not used by 'events' (['filter', 'limit', 'series'])",
    "slide 30 (sponsor-words) items[0]: the word 'taught' breaks the site's wording rules (…What my sponsor taught me…)",
    "slide 32 (columns-checklist-bad): checklist must be true or false",
]


def media_deck() -> dict:
    """A deck of the rules added in round 39 (November 2026), right and wrong: `video` and `audio` slides — a key of
    config/site.yml site.media of the slide's kind, `start` / `end` within its length, minutes at least the part it
    plays less half a minute (in every version), `intro` and `caption` — and `cover` ("gv", "lv" or "both") on the
    layouts that take one. PresentationFiles names what the checker says of it; the build's twin must say the same
    (tests/test_presentations_build.py). Its videos and recordings are the tests' own (tests/fixtures/
    presentations-media.yml, check_deck's `media`: fixture_media()) — never the keys of config/site.yml site.media,
    which the committee may rename, replace or remove."""
    notes = "SAY: " + " ".join(["word"] * 30)
    reg = fixture_media()
    video, whole, audio = (site_media(k, reg)["seconds"] for k in ("sample-video", "sample-video-es", "sample-audio"))
    enough = lambda sec: min(30, math.ceil(sec / 60 * 4) / 4)  # noqa: E731 — the whole of it, in quarter minutes

    def s(i: str, layout: str = "bullets", **kw) -> dict:
        out = {"id": i, "layout": layout, "title": f"Slide {i}", "notes": notes, "minutes": 1}
        if layout == "bullets":
            out["items"] = ["An item"]
        out.update(kw)
        return out
    cols = [{"heading": "A", "text": "a"}, {"heading": "B", "text": "b"}]
    slides = [
        s("title", "title"),
        # right: a part of a video (2:00 → 1.5 minutes at least), a whole one, a recording, and the newest issue's
        # cover beside the content of each layout that takes one
        s("video-part", "video", media="sample-video", start=30, end=150, intro="A part of it",
          caption="From AA Grapevine's video", minutes=1.5, version_minutes={"short": 2}),
        s("video-whole", "video", media="sample-video-es", minutes=enough(whole)),
        s("audio", "audio", media="sample-audio", minutes=enough(audio), intro="A story", caption="In Spanish"),
        s("audio-tail", "audio", media="sample-audio", start=audio - 60, minutes=1),
        s("cover-gv", cover="gv"),
        s("cover-both", "columns", cover="both", columns=cols),
        s("cover-live", "live", kind="issues", cover="lv"),
        s("cover-table", "table", rows=[["a"]], cover="lv"),
        s("cover-text", "text", body="x", cover="gv"),
        s("cover-quote", "quote", quote="q", credit="c", cover="both"),
        s("video-version", "video", media="sample-video", end=60, version_fields={"short": {"intro": "Short", "caption": "c"}}),
        # wrong
        s("no-media", "video"),
        s("unknown-media", "video", media="nope"),
        s("audio-plays-video", "audio", media="sample-video", minutes=6),
        s("video-plays-audio", "video", media="sample-audio", minutes=5),
        s("bad-start-end", "video", media="sample-video", start=-1, end="two"),
        s("past-the-end", "video", media="sample-video", start=video, end=video + 84),
        s("end-before-start", "video", media="sample-video", start=60, end=30),
        s("too-short", "video", media="sample-video", start=0, end=240, minutes=3, version_minutes={"short": 2}),
        s("too-short-audio", "audio", media="sample-audio", minutes=0.25),
        s("empty-caption", "audio", media="sample-audio", caption="", minutes=enough(audio)),
        s("bad-cover", cover="all"),
        s("cover-elsewhere", "flow", steps=[{"title": "a"}, {"title": "b"}], cover="gv"),
        s("video-items", "video", media="sample-video", end=30, items=["x"]),
        s("version-media", "video", media="sample-video", end=30,
          version_fields={"short": {"media": "sample-video-es", "start": 3, "cover": "gv", "cut": 40}}),
        # a cut (the room screen takes Drive's player away by itself): right, on a video's later part and on a
        # recording from its start — and wrong
        s("video-cut", "video", media="sample-video", start=30, end=150, cut=152.5, minutes=1.5),
        s("audio-cut", "audio", media="sample-audio", end=50, cut=52, minutes=1),
        s("bad-cut", "video", media="sample-video", end=60, cut="soon"),
        s("cut-no-end", "video", media="sample-video", start=video - 60, cut=video - 5),
        s("cut-before-end", "video", media="sample-video", end=60, cut=60),
        s("cut-past-the-end", "video", media="sample-video", start=video - 60, end=video - 10, cut=video + 5),
        s("audio-cut-late", "audio", media="sample-audio", start=10, end=40, cut=45),
        s("credits", "credits", sources=["Not an official AA Grapevine, Inc. presentation."]),
    ]
    full = round(sum(x["minutes"] for x in slides))
    short = round(full - enough(whole) + 0.5 - 1)          # (video-whole left out; two version_minutes)
    return {
        "id": "media", "order": 1, "lang": "en", "title": "T", "short": "S", "eyebrow": "E", "footer": "F",
        "minutes": full, "icon": "book-open", "tone": "gv",
        "card": {k: {"en": "a", "es": "b"} for k in ("title", "summary", "audience")},
        "presets": [
            {"id": "full", "label": {"en": "Full", "es": "Completo"}, "minutes": full},
            {"id": "short", "label": {"en": "Short", "es": "Breve"}, "minutes": short, "hide": ["video-whole"]},
        ],
        "slides": slides,
    }


def media_problems_expected() -> list[str]:
    """What the checker says of media_deck() with the tests' own registry (fixture_media()), in its words (its keys,
    its lengths)."""
    reg = fixture_media()
    keys = sorted(reg)
    video, audio = clock(site_media("sample-video", reg)["seconds"]), clock(site_media("sample-audio", reg)["seconds"])
    short = "give it at least that, less half a minute"
    return [
        "slide 13 (no-media): 'video' needs 'media'",
        f"slide 13 (no-media): media None — a video or recording of config/site.yml site.media: {keys}",
        f"slide 14 (unknown-media): media 'nope' — a video or recording of config/site.yml site.media: {keys}",
        "slide 15 (audio-plays-video): media 'sample-video' is a video (kind: video) — an 'audio' slide plays a recording",
        "slide 16 (video-plays-audio): media 'sample-audio' is a recording (kind: audio) — a 'video' slide plays a video",
        "slide 17 (bad-start-end): start — the second it starts at (0 or more)",
        "slide 17 (bad-start-end): end — the second it stops at (more than 0)",
        f"slide 18 (past-the-end): start is past the end (the video is {video} long)",
        f"slide 18 (past-the-end): end is past the end (the video is {video} long)",
        "slide 19 (end-before-start): end must come after start",
        f"slide 20 (too-short): minutes — the part it plays is 4:00 long: {short}",
        f"slide 20 (too-short): version_minutes.short — the part it plays is 4:00 long: {short}",
        f"slide 21 (too-short-audio): minutes — the part it plays is {audio} long: {short}",
        "slide 22 (empty-caption): caption must be a non-empty string",
        'slide 23 (bad-cover): cover "gv" | "lv" | "both" (the newest issue\'s cover, as Home shows it)',
        "slide 24 (cover-elsewhere): unknown field 'cover' for layout 'flow'",
        "slide 25 (video-items): unknown field 'items' for layout 'video'",
        "slide 26 (version-media): version_fields.short: 'media' is not a field a version can change on a 'video' slide",
        "slide 26 (version-media): version_fields.short: 'start' is not a field a version can change on a 'video' slide",
        "slide 26 (version-media): version_fields.short: 'cover' is not a field a version can change on a 'video' slide",
        "slide 26 (version-media): version_fields.short: 'cut' is not a field a version can change on a 'video' slide",
        "slide 29 (bad-cut): cut — the second by which the room screen takes Google Drive's player away by itself (more than 0)",
        "slide 30 (cut-no-end): cut needs an end (where the presenter pauses it)",
        "slide 31 (cut-before-end): cut must come after end",
        f"slide 32 (cut-past-the-end): cut is past the end (the video is {video} long)",
        "slide 33 (audio-cut-late): cut — not on a recording's part that starts later (Google Drive's audio player starts "
        "at 0:00 and is dragged to start)",
    ]


class PresentationFiles(unittest.TestCase):
    def test_every_deck(self):
        files = sorted(FOLDER.glob("*.yml")) if FOLDER.exists() else []
        for f in files:
            with self.subTest(deck=f.name):
                problems = check_deck(f)
                self.assertEqual(problems, [], "\n" + "\n".join(problems[:60]))

    def test_the_decks(self):
        if not FOLDER.exists():
            self.skipTest("config/presentations/ not there yet")
        self.assertEqual(sorted(p.stem for p in FOLDER.glob("*.yml")), sorted(DECKS))
        orders = [yaml.safe_load((FOLDER / f"{d}.yml").read_text(encoding="utf-8")).get("order") for d in DECKS]
        self.assertEqual(len(set(orders)), len(DECKS), "each deck has its own order")

    def test_the_grapevine_meeting_shows_the_statement_of_purpose_word_for_word(self):
        """Our Grapevine Meeting (grapevine-meeting.yml) reads the AA Grapevine Statement of Purpose in place of the
        Preamble, on the screen word for word (the owner's decision of November 28, 2026: "so anyone can read directly
        from the slide"): four `quote` slides in a row, one paragraph each, exactly as aagrapevine.org/about-us gave it
        that day (SOP_SHA256), each with the same credit line, "reprinted with permission" (the committee holds AA Grapevine's
        written permission: the owner, November 28, 2026) — and the 2½ minutes the single slide had. Nothing else of AA Grapevine's is
        quoted, and no story text is on a slide; and no deck calls a meeting "Grapevine meetings" (the list of AA groups
        on /meetings/#grapevine-meetings)."""
        if not (FOLDER / "grapevine-meeting.yml").exists():
            self.skipTest("config/presentations/grapevine-meeting.yml not there")
        deck = yaml.safe_load((FOLDER / "grapevine-meeting.yml").read_text(encoding="utf-8"))
        slides = {s["id"]: s for s in deck["slides"]}
        ids = [s["id"] for s in deck["slides"]]
        sop_ids = ["statement-of-purpose", "statement-of-purpose-2", "statement-of-purpose-3", "statement-of-purpose-4"]
        first = ids.index("statement-of-purpose")
        self.assertEqual(ids[first:first + 4], sop_ids, "four slides in a row, in the paragraphs' order")
        sops = [slides[i] for i in sop_ids]
        text = "\n\n".join(s["quote"] for s in sops)
        self.assertEqual(hashlib.sha256(text.encode("utf-8")).hexdigest(), SOP_SHA256,
                         "word for word, as aagrapevine.org/about-us gives it (never retyped)")
        self.assertTrue(text.startswith("The AA Grapevine is the international journal of Alcoholics Anonymous."))
        for s in sops:
            with self.subTest(slide=s["id"]):
                self.assertEqual(s["layout"], "quote")
                self.assertIn("Statement of Purpose", s["title"])
                self.assertNotIn("\n", s["quote"], "one paragraph a slide")
                self.assertEqual(LINK.sub(r"\1", s["credit"]), SOP_CREDIT)
                self.assertIn("(https://www.aagrapevine.org/about-us)", s["credit"])
                self.assertTrue(s["credit"].endswith("; reprinted with permission"), s["credit"])
                self.assertNotIn("cover", s, "the words only")
        self.assertEqual(sum(s["minutes"] for s in sops), 2.5, "the meeting's timing as it was")
        self.assertNotIn("preamble", slides, "the Statement of Purpose takes the Preamble's place")
        quotes = [s for s in deck["slides"] if s["layout"] == "quote"]
        self.assertEqual({s["id"] for s in quotes}, {"serenity-prayer", "responsibility", *sop_ids},
                         "nothing else of AA Grapevine's quoted")
        self.assertTrue(all("{fill:story_" in json.dumps(slides[i]) for i in ("tonights-story", "reading")), "the story by its title only")
        # "we listen to a story and its discussion topic", never "we read a story" (the owner, December 27, 2026):
        # in every deck, wherever it speaks of our Grapevine Meeting
        for i in ("how-it-works", "tonights-story", "reading"):
            self.assertRegex(json.dumps(slides[i], ensure_ascii=False), r"(?i)we listen\b", i)
            self.assertIn("discussion topic", json.dumps(slides[i], ensure_ascii=False).lower(), i)
        self.assertNotRegex(json.dumps(deck, ensure_ascii=False), r"(?i)\bwe read (?:a|the|tonight's) story|\bwe read from\b|then starts the sharing")
        for f in sorted(FOLDER.glob("*.yml")):
            texts = [line for line in f.read_text(encoding="utf-8").splitlines() if not line.lstrip().startswith("#")]
            with self.subTest(deck=f.name):
                self.assertEqual([t for t in texts if "grapevine meetings" in t.lower()], [], "never 'Grapevine meetings'")
                self.assertEqual([t for t in texts if re.search(r"(?i)\bshar(?:e|ing) on its topic\b|\breads a story from AA Grapevine\b"
                                                                r"|\blee (?:en voz alta )?una historia del Grapevine\b", t)], [],
                                 "our Grapevine Meeting: we listen to a story and its discussion topic")

    def test_the_newest_covers_are_on_the_slides_about_the_newest_issue(self):
        """Round 39 (the owner's decision of November 28, 2026): the newest issue's cover, the one Home shows
        (`cover:`), beside the slides that talk about the issue to hold up — the committee meeting's magazine topics,
        the one-minute announcement of both orientations, the welcome's first month — and on no other slide of these
        seven decks (the workshops' and the booth visit's are other units'). On any deck's cover slide, nothing the
        room sees (its title, eyebrow, intro, body, steps, columns, takeaway, captions: every text but the presenter's
        notes, which say why) calls the cover this month's issue or the current one: it is the newest issue, often
        next month's."""
        want = {
            "committee-meeting": {"this-month": "both"},
            "orientation-workshop": {"announcement": "both"},
            "orientacion-rlv": {"announcement": "lv"},
            "welcome-panel-77": {"first-month": "both"},
            "grapevine-meeting": {}, "conference-prep": {}, "recording-workshop": {},
        }
        for name, covers in want.items():
            deck = yaml.safe_load((FOLDER / f"{name}.yml").read_text(encoding="utf-8"))
            with self.subTest(deck=name):
                self.assertEqual({s["id"]: s["cover"] for s in deck["slides"] if "cover" in s}, covers)
        wrong = re.compile(r"(?i)this month[’']s (?:issues?|covers?|grapevine|la viña)|current (?:issue|cover)"
                           r"|edici[oó]n actual|portada actual|(?:la|portada|edici[oó]n) de este mes")

        def texts(value):                   # every string in a slide's value, however deep (items, columns, rows)
            if isinstance(value, str):
                yield value
            elif isinstance(value, dict):
                for v in value.values():
                    yield from texts(v)
            elif isinstance(value, list):
                for v in value:
                    yield from texts(v)

        for bad in ("This month's issues, dates and ideas", "this month’s issue", "this month's cover",
                    "la portada de este mes", "la edición actual", "the current issue"):
            self.assertRegex(bad, wrong)
        self.assertNotRegex("Hold up the newest issue, like the ones on the screen", wrong)
        for f in sorted(FOLDER.glob("*.yml")):
            for s in yaml.safe_load(f.read_text(encoding="utf-8"))["slides"]:
                if "cover" not in s:
                    continue
                shown = [x for k, v in s.items() if k != "notes" for x in texts(v)]
                with self.subTest(deck=f.stem, slide=s["id"]):
                    self.assertEqual([x for x in shown if wrong.search(x)], [], "the newest issue, not this month's")

    def test_la_vinas_mailing_address_is_the_sites(self):
        """N4-17: where these decks give La Viña's mailing address, it is config/site.yml links.lv_mail's, as the Share
        your story pages show it (no suite number: aalavina.org/guia-para-contribuciones gives none). (The two writing
        workshops are the workshops unit's.)"""
        site = yaml.safe_load(SITE_YML.read_text(encoding="utf-8")) or {}
        lv_mail = site["links"]["lv_mail"]
        self.assertEqual(lv_mail, "La Viña, 475 Riverside Drive, New York, NY 10115")
        for name in ("orientation-workshop", "orientacion-rlv"):
            text = (FOLDER / f"{name}.yml").read_text(encoding="utf-8")
            with self.subTest(deck=name):
                self.assertNotIn("Suite 1100", text)
                self.assertIn(lv_mail, text)
        for f in sorted(FOLDER.glob("*.yml")):          # and no deck of the folder gives the old suite number
            with self.subTest(deck=f.stem):
                self.assertNotIn("Suite 1100", f.read_text(encoding="utf-8"))

    def test_checker_catches_problems(self):
        """The checker itself: a broken deck is reported, line by line."""
        import tempfile
        bad = {
            "id": "sample", "order": 1, "lang": "en", "title": "T", "short": "S", "eyebrow": "E", "footer": "F",
            "minutes": 10, "icon": "book-open", "tone": "gv",
            "card": {"title": {"en": "a", "es": "b"}, "summary": {"en": "a"}, "audience": {"en": "a", "es": "b"}},
            "presets": [{"id": "full", "label": {"en": "Full", "es": "Completo"}, "minutes": 10}],
            "fillins": [{"key": "first_name", "label": {"en": "a", "es": "b"}, "hint": "first name", "notes_only": True}],
            "slides": [{"id": f"s{i}", "layout": "bullets", "title": "Hi", "items": ["Subscribe now before prices go up"],
                        "notes": "SAY: " + "word " * 30 + "{fill:first_name} {live:nope}", "minutes": 2} for i in range(5)]
                      + [{"id": "q", "layout": "quote", "title": "Q", "quote": "We teach", "credit": "X",
                          "notes": "SAY: " + "word " * 30 + "\nTIME: about 2 minutes", "minutes": 1,
                          "eyebrow": "{fill:first_name}"}],
        }
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "sample.yml"
            p.write_text(yaml.safe_dump(bad, allow_unicode=True), encoding="utf-8")
            problems = "\n".join(check_deck(p))
        for expect in ("card.summary", "sounds like selling", "unknown {live:nope}", "no TIME: line",
                       "is notes_only", "Not an official AA Grapevine"):
            self.assertIn(expect, problems)
        self.assertNotIn("'teach'", problems, "a verbatim quote is exempt from the wording rules")

    def test_update_two_rules(self):
        """version_minutes (an unknown version, a value that is not minutes) and the sums that use them; lang;
        handout on a shown slide, accent on any slide, `only` naming a slide that starts off and the site's own phone
        numbers are fine — exactly these lines, nothing more."""
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "update-two.yml"
            p.write_text(yaml.safe_dump(update_two_deck(), allow_unicode=True), encoding="utf-8")
            self.assertEqual(sorted(check_deck(p)), sorted(UPDATE_TWO_PROBLEMS))

    def test_update_three_rules(self):
        """version_fields (a version of the deck, a field the layout has and a version may change, and the slide as
        that version shows it keeps every rule), {only:…} / {not:…} at the start of a notes line naming versions of
        the deck, {lang:…}…{/lang} in "en" or "es" closed on the same line, {ui:…} naming a control of the player, the
        text styles, `print` on a handout page, limit_each, the "assemblies" filter, the new {live:…} keys, "taught"
        and tick boxes in columns (true or false) — exactly these lines, nothing more."""
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "update-three.yml"
            p.write_text(yaml.safe_dump(update_three_deck(), allow_unicode=True), encoding="utf-8")
            self.assertEqual(sorted(check_deck(p)), sorted(UPDATE_THREE_PROBLEMS))

    def test_video_audio_and_cover_rules(self):
        """Round 39: a video or audio slide plays a key of config/site.yml site.media of its kind, the part from
        `start` to `end` within its length, with minutes (and each version's) at least that part less half a
        minute; `cover` is "gv", "lv" or "both", on bullets, columns, table, text, quote and live slides; a version
        never changes the media, the part or the cover — exactly these lines, nothing more. With the tests' own
        registry (tests/fixtures/presentations-media.yml): the checks of the site's own entries are
        tests/test_presentations_media.py's."""
        import tempfile
        from unittest import mock
        reg = fixture_media()
        self.assertEqual({k: site_media(k, reg)["kind"] for k in reg},
                         {"sample-video": "video", "sample-video-es": "video", "sample-audio": "audio"})
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "media.yml"
            p.write_text(yaml.safe_dump(media_deck(), allow_unicode=True), encoding="utf-8")
            self.assertEqual(sorted(check_deck(p, media=reg)), sorted(media_problems_expected()))
            # PRESENTATIONS_MEDIA: the same registry from its file (what the build of the sample decks reads)
            with mock.patch.dict(os.environ, {"PRESENTATIONS_MEDIA": str(MEDIA_FIXTURE.relative_to(ROOT))}):
                self.assertEqual(media_registry(), reg)
                self.assertEqual(sorted(check_deck(p)), sorted(media_problems_expected()))
            # an empty registry: every video and audio slide names its key as unknown, nothing breaks
            empty = check_deck(p, media={})
            self.assertIn("slide 2 (video-part): media 'sample-video' — a video or recording of config/site.yml site.media: []", empty)
        self.assertIsNone(site_media("nope", reg))
        self.assertIsNone(site_media("sample-video", {"sample-video": {"kind": "video", "drive": "short"}}), "no usable Drive id")
        self.assertEqual([clock(316), clock(292), clock(59.5), clock(3723)], ["5:16", "4:52", "1:00", "1:02:03"])

    def test_taught_is_a_classroom_word(self):
        # "teach" in every form, the irregular past too ("what my sponsor taught me": shared with me, showed me)
        for text in ("taught", "Taught", "We teach", "teaching", "teacher", "enseñó"):
            self.assertRegex(text, BANNED)
        for text in ("thought", "shared with me", "showed me"):
            self.assertNotRegex(text, BANNED)

    def test_the_numbers_the_site_publishes(self):
        nums = published_phones()
        cfg = yaml.safe_load(SITE_YML.read_text(encoding="utf-8")) or {}
        for n in (cfg.get("phone_access") or {}).get("numbers") or []:
            if PHONE.fullmatch(str(n["number"]).strip()):         # (a U.S. number: what a deck could write)
                self.assertIn(phone_digits(n["number"]), nums, "Zoom's dial-in numbers")
        intl = (cfg.get("links") or {}).get("support_phone_intl")
        if intl:
            self.assertIn(phone_digits(intl), nums, "anywhere in config/site.yml")
        if AUDIO_PROJECT.exists():
            audio = json.loads(AUDIO_PROJECT.read_text(encoding="utf-8"))
            for pub in ("gv", "lv"):
                if (audio.get(pub) or {}).get("phone"):
                    self.assertIn(phone_digits(audio[pub]["phone"]), nums, f"the {pub} story line")
        self.assertEqual(phone_digits("+1 (346) 248-7799"), phone_digits("346.248.7799"))
        self.assertNotIn(phone_digits("214-555-0142"), nums)

    def test_la_vinas_monthly_workshop_is_never_an_information_workshop(self):
        # P7-6: one name for La Viña's monthly Zoom workshop, "Taller Mensual y Virtual de La Viña" (La Viña's monthly
        # virtual workshop) — "an information workshop" is the committee's own workshop (information-workshop.yml)
        said = re.compile(r"(?i)La Viña(?:'s)?(?: office)? (?:holds|hosts|has) an? information workshop")
        for f in sorted(FOLDER.glob("*.yml")):
            with self.subTest(deck=f.name):
                self.assertNotRegex(f.read_text(encoding="utf-8"), said)
        deck = yaml.safe_load((FOLDER / "orientation-workshop.yml").read_text(encoding="utf-8"))
        glance = next(s for s in deck["slides"] if s.get("id") == "month-at-a-glance")
        self.assertIn("its monthly virtual workshop in Spanish on Zoom, the {lang:es}Taller Mensual y Virtual de La Viña{/lang}",
                      glance["notes"])


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].endswith(".yml"):
        found = 0
        for arg in sys.argv[1:]:
            probs = check_deck(Path(arg))
            found += len(probs)
            print(f"{arg}: {'OK' if not probs else str(len(probs)) + ' problem(s)'}")
            for line in probs:
                print("  - " + line)
        sys.exit(1 if found else 0)
    unittest.main()
