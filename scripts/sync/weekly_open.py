"""Grapevine Weekly Open AA Meeting (Zoom) → data/raw/weekly_open.json

Source page: https://www.aagrapevine.org/grapevine-weekly-open  (config: sources.grapevine.weekly_open)

The page currently says, in one sentence:
    "To join the meeting live on Wednesdays at Noon Eastern, use Zoom code 871 2036 8287
     with password 238047"
We extract the Zoom meeting ID, passcode, weekday and time *as written on the page*, and also
compute the Central-time equivalent (NETA 65 is in Central time) plus the next occurrence.

Output: Items of kind "meeting" — see docs/DATA_SCHEMA.md:
  1. id "weekly_open": the Grapevine Weekly Open (from the page above; always FIRST — templates read
     db.weekly_open.items[0]):
       extra = zoom_id, passcode, day, time, url  (+ weekday, time_central, start_local, timezone,
               next_start, zoom_url, player_url, sentence)
  2. id "weekly_open_lv": La Viña's weekly open meeting in Spanish, from config/site.yml
     `lavina_weekly_open` (an official La Viña flyer; its page, config `url`, is linked, never read). Same extra fields
     (no player_url / sentence), plus `starts` (first meeting); next_start is never before `starts`.
     Written on every run, also when the Grapevine page cannot be read.

Each meeting's join link (extra.zoom_url: the "Join on Zoom" buttons, the calendar entries) is the FULL link of its
settings — config/site.yml `grapevine_weekly_open.zoom_url` / `lavina_weekly_open.zoom_url`, with its "?pwd=…" (no
passcode to type) — when that link is a Zoom join link of the meeting's own Zoom ID (join_link); otherwise
https://zoom.us/j/<the ID>, and stats.warnings (the Status page) says why.

If the page can't be fetched or parsed, the previous Grapevine item is kept and the envelope gets ok=false. A join
detail missing from today's page keeps yesterday's (stats.kept_from_previous); for the passcode — read with Zoom's
characters, never a word of the sentence ("Passcode provided on request": find_passcode) — stats.warnings (/status/)
also says so, quoting the page's words, with the day since when the older one is shown (stats.passcode_kept_since).

Run:  python -m scripts.sync.weekly_open [--dry-run] [--html FILE]
"""
from __future__ import annotations

import argparse
import re
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from .common import (clean_text, get_logger, load_config, load_raw, make_item, merge_items, run_module,
                     save_raw, shared_session, site_day, site_tz, to_iso, truncate)
from .meeting import parse_hhmm, ymd_text

SOURCE = "weekly_open"
ITEM_ID = "weekly_open"
LV_ITEM_ID = "weekly_open_lv"      # La Viña's weekly open meeting (config/site.yml lavina_weekly_open)
log = get_logger(SOURCE)

DEFAULT_URL = "https://www.aagrapevine.org/grapevine-weekly-open"

WEEKDAYS = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6}
# First three letters → weekday number (English and Spanish, in case the page is ever in Spanish).
WEEKDAY_PREFIX = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6,
                  "lun": 0, "mar": 1, "mié": 2, "mie": 2, "jue": 3, "vie": 4, "sáb": 5, "sab": 5, "dom": 6}

ZONES = {
    "eastern": "America/New_York", "et": "America/New_York", "est": "America/New_York", "edt": "America/New_York",
    "central": "America/Chicago", "ct": "America/Chicago", "cst": "America/Chicago", "cdt": "America/Chicago",
    "mountain": "America/Denver", "mt": "America/Denver", "mst": "America/Denver", "mdt": "America/Denver",
    "pacific": "America/Los_Angeles", "pt": "America/Los_Angeles", "pst": "America/Los_Angeles",
    "pdt": "America/Los_Angeles",
    "este": "America/New_York", "centro": "America/Chicago", "pacífico": "America/Los_Angeles",
}
_ZONE_WORDS = "|".join(sorted(ZONES, key=len, reverse=True))

DAY_RE = re.compile(r"(?i)\b(mondays?|tuesdays?|wednesdays?|thursdays?|fridays?|saturdays?|sundays?|"
                    r"lunes|martes|mi[ée]rcoles|jueves|viernes|s[áa]bados?|domingos?)\b")
TIME_RE = re.compile(
    rf"(?i)\b(noon|midnight|mediod[ií]a|\d{{1,2}}(?::\d{{2}})?\s*(?:a\.?\s?m\.?|p\.?\s?m\.?)|\d{{1,2}}:\d{{2}})"
    rf"(?:\s*\(?\s*(?:(?:hora\s+del?\s+)?({_ZONE_WORDS})\b(?:\s+time)?)\)?)?")
# "Zoom code 871 2036 8287", "Meeting ID: 871 2036 8287", "zoom.us/j/87120368287"
ZOOM_ID_RE = re.compile(r"(?i)(?:zoom|meeting\s*id|id\s+de\s+(?:la\s+)?reuni[óo]n)\D{0,30}?"
                        r"(\d{3}[\s.-]?\d{3,4}[\s.-]?\d{3,5})(?!\d)")
ZOOM_URL_RE = re.compile(r"(?i)https?://[\w.-]*zoom\.us/j/(\d{9,11})(?:\?pwd=[\w.-]+)?")
PASS_KEY = r"(?i)\b(?:password|passcode|pass\s*code|pwd|contraseña|c[óo]digo\s+de\s+acceso)\b"
PASS_KEY_RE = re.compile(PASS_KEY)
# The keyword, then "is" / ":" / "#" / "=" (`sep`), then a run of Zoom's passcode alphabet (`code`): letters, digits
# and @ * _ - . ("Gv@2026", "open-24", "1A2b.3"). find_passcode decides whether that run is the code.
# (PASS_CHARS: that alphabet, as the inside of a character class — named since round 54, when a content/events file
# got its own `passcode:` line: scripts/sync/announcements.py event_passcode checks a value with the same alphabet and
# PASS_MAX. The pattern below is, character for character, what it was.)
PASS_CHARS = r"A-Za-z0-9@*_.\-"
PASS_RE = re.compile(PASS_KEY + r"(?P<sep>\s*(?:is|es)?\s*[:#=-]?\s*)(?P<code>[" + PASS_CHARS + r"]{3,30})")
PASS_MAX = 10                       # Zoom: a passcode has at most 10 characters
# Words that follow "password" / "passcode" in a sentence without being the code: "This meeting is password
# protected; the passcode is 238047", "Passcode provided on request", "Contraseña disponible por correo",
# "Passcode: see the flyer", a menu's "password reset", and the stand-ins of a page that has no passcode yet
# ("Passcode: TBA", "Contraseña: pronto") (find_passcode).
PASS_WORDS = {"protected", "required", "needed", "below", "above", "here", "the", "for", "and", "will", "sent",
              "upon", "via", "not", "only", "may", "provided", "available", "given", "shared", "see", "ask", "asking",
              "request", "requested", "email", "mail", "contact", "call", "check", "flyer", "host", "none", "unknown",
              "reset", "forgot", "forgotten", "recovery", "change", "changes", "changed", "changing", "manager",
              "tba", "tbd", "tbc", "pending", "soon", "later", "coming", "upcoming", "announced", "posted",
              "protegida", "protegido", "requerida", "requerido", "necesaria", "necesario", "abajo", "arriba", "aqui",
              "aquí", "para", "por", "del", "sera", "será", "enviada", "enviado", "disponible", "ver", "vea", "pida",
              "pidala", "pídala", "solicitud", "solicitar", "pedido", "correo", "volante", "anfitrion", "anfitrión",
              "ninguna", "ninguno", "olvidada", "olvidado", "cambio", "cambia", "pendiente", "pronto", "proximamente",
              "próximamente", "luego", "despues", "después", "anunciada", "anunciado"}
# What may come right after a code of letters only (find_passcode): the end of the text or of its clause
_CLAUSE_END = re.compile(r"\s*(?:$|[.,;!?)\]\"'»”])")
# A Zoom join link as Zoom gives it (config zoom_url): https://zoom.us/j/<ID> or https://<server>.zoom.us/j/<ID>,
# optionally with its "?pwd=<token>" (the passcode built into the link). Nothing else after it.
JOIN_LINK_RE = re.compile(r"https://(?:[a-z0-9-]+\.)*zoom\.us/j/(\d{9,11})(?:\?pwd=[\w.~%-]+)?", re.I | re.A)


# --------------------------------------------------------------------------- parsing helpers
def _format_zoom_id(raw: str) -> str:
    """'87120368287' → '871 2036 8287' (Zoom's own grouping); keeps other lengths readable."""
    d = re.sub(r"\D", "", raw)
    if len(d) == 11:
        return f"{d[:3]} {d[3:7]} {d[7:]}"
    if len(d) == 10:
        return f"{d[:3]} {d[3:6]} {d[6:]}"
    if len(d) == 9:
        return f"{d[:3]} {d[3:6]} {d[6:]}"
    return d


def join_link(configured, zoom_id, setting: str, notes: list[str] | None = None) -> str | None:
    """A weekly open meeting's join link: the settings' full link (`configured`, e.g.
    "https://us02web.zoom.us/j/87120368287?pwd=…", kept exactly as written) when it is a Zoom join link
    (JOIN_LINK_RE) whose meeting number is this meeting's `zoom_id` ("871 2036 8287"); else the plain
    https://zoom.us/j/<zoom_id> (None without a usable ID). A link that is set but not used is logged and added to
    `notes` (→ the source's stats.warnings, shown on /status/), the link cut at its first "?", "#" or "&" (a note
    never shows the passcode part). A join link with more after its meeting ID or its "?pwd=…" (Zoom's "&omn=…",
    Google Calendar's "&from=addon", a "#…") gets its own note: keep only https://….zoom.us/j/<ID>?pwd=… and delete
    the rest.
    `setting` names its block in config/site.yml ("grapevine_weekly_open")."""
    digits = re.sub(r"\D", "", str(zoom_id or ""))
    plain = f"https://zoom.us/j/{digits}" if 9 <= len(digits) <= 11 else None
    link = configured.strip() if isinstance(configured, str) else ""
    if not link:
        return plain
    m = JOIN_LINK_RE.fullmatch(link)
    shown = re.split(r"[?#&]", link, maxsplit=1)[0][:120]
    head = None if m else JOIN_LINK_RE.match(link)
    if head and link[head.end():head.end() + 1] in ("?", "#", "&"):
        why = (f"{setting}: zoom_url has more after its meeting ID or its ?pwd=… part (such as &omn=… or &from=addon). Keep only "
               "https://….zoom.us/j/<meeting ID>?pwd=… and delete the rest. The plain link is used.")
    elif not m:
        why = (f"{setting}: zoom_url {shown!r} is not a Zoom join link (https://….zoom.us/j/<meeting ID>?pwd=…) — "
               "the plain link is used")
    elif not plain:
        why = f"{setting}: zoom_url not used — the meeting's Zoom ID is not known"
    elif m[1] != digits:
        why = (f"{setting}: zoom_url is for Zoom meeting {_format_zoom_id(m[1])}, not this meeting's "
               f"{_format_zoom_id(digits)} — the plain link is used (zoom_url and the meeting ID must be the same Zoom meeting)")
    else:
        return link
    log.warning(why)
    if notes is not None:
        notes.append(why)
    return plain


def find_passcode(*texts: str) -> str | None:
    """The meeting's passcode, read with Zoom's alphabet (letters, digits and @ * _ - ., at most PASS_MAX
    characters; a sentence's full stop after it is not part of it): the first run after "password" / "passcode" /
    "contraseña" / "código de acceso" (PASS_RE) that holds a digit — Zoom's codes do ("238047", "Gv@2026",
    "open-24"), the sentence's own words do not: "…password protected; the passcode is 238047" → 238047, never
    "protected". A code without a digit ("Serenity", "GV*open") is taken only when nothing better is there, with
    nothing after it in its clause — "Passcode: Serenity", "the passcode is Serenity", or the page's own "…use Zoom
    code 871 2036 8287 with password Serenity" — when none of its words is one of the sentence's or a stand-in
    (PASS_WORDS), and when it is not a run of x's: "Passcode provided on request", "Passcode: see the flyer",
    "Contraseña disponible a pedido", a menu's "password reset", "Passcode: TBA", "Passcode: XXXXXX" → None (main()
    then says so on /status/). A run longer than Zoom allows is no code either. `texts` are searched in order (the
    join sentence, then the page's lines, then the whole page)."""
    with_digit, letters = [], []
    for t in texts:
        for m in PASS_RE.finditer(t or ""):
            code = m["code"].rstrip(".")
            if not (3 <= len(code) <= PASS_MAX) or not any(c.isalnum() for c in code):
                continue
            if any(c.isdigit() for c in code):
                with_digit.append(code)
                continue
            words = [w for w in re.split(r"[^a-zà-ÿ]+", code.lower()) if w]
            if (_CLAUSE_END.match(t, m.start("code") + len(code)) and set(code.lower()) - set("x-")
                    and code.lower().replace("-", "") not in PASS_WORDS and not any(w in PASS_WORDS for w in words)):
                letters.append(code)
    return next(iter(with_digit), None) or next(iter(letters), None)


def passcode_phrase(*texts: str) -> str | None:
    """The page's words about the passcode, from "password" / "passcode" … to the end of that sentence (at most 80
    characters) — quoted on /status/ when no code could be read from them (main). None without such a word."""
    for t in texts:
        m = PASS_KEY_RE.search(t or "")
        if m:
            tail = t[m.start():]
            end = re.search(r"[.!?](?=\s|$)", tail)
            return truncate(tail[:end.end()] if end else tail, 80)
    return None


def _parse_clock(txt: str) -> tuple[int, int] | None:
    """'Noon' → (12,0); '11 AM' → (11,0); '7:30 p.m.' → (19,30); '19:00' → (19,0)."""
    t = txt.lower().replace(".", "").replace(" ", "")
    if t in ("noon", "mediodía", "mediodia"):
        return 12, 0
    if t == "midnight":
        return 0, 0
    m = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?(am|pm)?", t)
    if not m:
        return None
    h, mi, ap = int(m[1]), int(m[2] or 0), m[3]
    if ap == "pm" and h < 12:
        h += 12
    if ap == "am" and h == 12:
        h = 0
    if not (0 <= h < 24 and 0 <= mi < 60):
        return None
    return h, mi


def _fmt_clock(h: int, m: int) -> str:
    """(11, 0) → '11 AM'; (19, 30) → '7:30 PM'."""
    suffix = "AM" if h < 12 else "PM"
    h12 = h % 12 or 12
    return f"{h12} {suffix}" if m == 0 else f"{h12}:{m:02d} {suffix}"


def _next_occurrence(weekday: int, hh: int, mm: int, tz: ZoneInfo, now: datetime | None = None) -> datetime:
    now = (now or datetime.now(timezone.utc)).astimezone(tz)
    days = (weekday - now.weekday()) % 7
    cand = (now + timedelta(days=days)).replace(hour=hh, minute=mm, second=0, microsecond=0)
    if cand <= now:
        cand += timedelta(days=7)
    return cand


def _block_lines(el) -> list[str]:
    """Text of `el` split on block elements and <br>, with inline elements kept together."""
    for br in el.find_all("br"):
        br.replace_with("\n")
    for b in el.find_all(["p", "li", "div", "blockquote", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "section"]):
        b.insert_before("\n")
        b.insert_after("\n")
    return [ln for ln in (clean_text(x) for x in el.get_text("").split("\n")) if ln]


def parse_page(html: str, page_url: str) -> dict:
    """Return a dict of whatever could be found (keys may be missing)."""
    soup = BeautifulSoup(html, "lxml")
    out: dict = {}

    og_title = soup.find("meta", attrs={"property": "og:title"})
    if og_title and og_title.get("content"):
        out["title"] = clean_text(og_title["content"])
    elif soup.title:
        out["title"] = clean_text(soup.title.get_text()).split(" | ")[0]

    main = soup.find("main") or soup.body or soup
    for t in main.find_all(["script", "style", "noscript", "svg", "nav", "form"]):
        t.decompose()

    # Captivate (podcast) player embedded on the page — handy for the site's "listen" button.
    for fr in main.find_all("iframe", src=True):
        if "captivate" in fr["src"] or "podcast" in fr["src"]:
            out["player_url"] = fr["src"]
            break

    lines = _block_lines(main)
    text = " ".join(lines)

    # The sentence that carries the join details (fallback: whole page text).
    sentence = next((ln for ln in lines if re.search(r"(?i)zoom", ln) and re.search(r"\d{3}", ln)), "")
    hay = sentence or text
    if sentence:
        out["sentence"] = truncate(sentence, 300)

    m = ZOOM_URL_RE.search(html)
    if m:
        out["zoom_id"] = _format_zoom_id(m[1])
        out["zoom_url"] = f"https://zoom.us/j/{m[1]}"
    m = ZOOM_ID_RE.search(hay) or ZOOM_ID_RE.search(text)
    if m:
        digits = re.sub(r"\D", "", m[1])
        if 9 <= len(digits) <= 11:
            out["zoom_id"] = _format_zoom_id(digits)
            out.setdefault("zoom_url", f"https://zoom.us/j/{digits}")
    # the page's lines too: a code of letters only must end its line ("Passcode: Serenity" on a line of its own)
    code = find_passcode(hay, *lines, text)
    if code:
        out["passcode"] = code
    elif passcode_phrase(hay, text):
        out["passcode_phrase"] = passcode_phrase(hay, text)       # quoted on /status/ (main), never published

    day_m = DAY_RE.search(hay)
    if day_m:
        wd = WEEKDAY_PREFIX.get(day_m[1].lower()[:3])
        if wd is not None:
            out["weekday_num"] = wd
            out["weekday"] = list(WEEKDAYS)[wd]
            out["day"] = day_m[1][:1].upper() + day_m[1][1:]        # as written: "Wednesdays"
    # Prefer a time that follows the weekday ("Wednesdays at Noon Eastern").
    time_m = (TIME_RE.search(hay, day_m.end()) if day_m else None) or TIME_RE.search(hay)
    if time_m:
        clock = _parse_clock(time_m[1])
        zone_word = (time_m[2] or "").lower()
        out["time"] = clean_text(time_m[0]).strip("() ")          # as written: "Noon Eastern"
        if clock:
            out["clock"] = clock
            # Grapevine is based in New York; if the page omits the zone, assume Eastern.
            out["timezone"] = ZONES.get(zone_word, "America/New_York")

    # Short description: first substantial paragraph that is not the join sentence.
    for ln in lines:
        if len(ln) >= 60 and ln != sentence and not re.search(r"(?i)zoom code|password|@", ln):
            sents = re.split(r"(?<=[.!?])\s+", ln)
            out["summary"] = truncate(" ".join(sents[:2]), 300)
            break
    out["url"] = page_url
    return out


def build_item(p: dict, page_url: str) -> dict:
    extra: dict = {
        "zoom_id": p.get("zoom_id"),
        "passcode": p.get("passcode"),
        "day": p.get("day"),
        "time": p.get("time"),
        "url": page_url,
        "weekday": p.get("weekday"),
        "zoom_url": p.get("zoom_url"),
        "player_url": p.get("player_url"),
        "sentence": p.get("sentence"),
    }
    clock, wd, tzname = p.get("clock"), p.get("weekday_num"), p.get("timezone")
    if clock and tzname:
        hh, mm = clock
        extra["start_local"] = f"{hh:02d}:{mm:02d}"
        extra["timezone"] = tzname
        if wd is not None:
            nxt = _next_occurrence(wd, hh, mm, ZoneInfo(tzname))
            central = nxt.astimezone(site_tz())              # (the site's zone: config/site.yml site.timezone)
            extra["time_central"] = f"{_fmt_clock(central.hour, central.minute)} Central"
            extra["next_start"] = to_iso(nxt)          # UTC, computed at sync time (templates may recompute)
    return make_item(
        id=ITEM_ID, source="grapevine", kind="meeting", url=page_url,
        title=p.get("title") or "Grapevine Weekly Open AA Meeting",
        summary=p.get("summary") or "", lang="en", date=None, category=None,
        extra={k: v for k, v in extra.items() if v not in (None, "")},
    )


def lavina_item(cfg: dict | None, now: datetime | None = None, notes: list[str] | None = None) -> dict | None:
    """La Viña's weekly open meeting from config/site.yml `lavina_weekly_open` → an Item shaped like the
    Grapevine one (lang "es"), or None when the block is missing, disabled or incomplete. Its join link: the
    block's full `zoom_url` when it is this meeting's (join_link; why it is not → `notes`)."""
    c = cfg if isinstance(cfg, dict) else {}
    if not c or c.get("enabled") is False:
        return None
    wd = WEEKDAY_PREFIX.get(str(c.get("day") or "").strip().lower()[:3])
    # "12:00" / "12 p. m." / "Noon" — and an UNQUOTED 12:00, which the YAML reader turns into 720 (like
    # `meeting:` and `recurring_events:`, which read it with the same parse_hhmm)
    clock = _parse_clock(c["time"]) if isinstance(c.get("time"), str) else None
    if not clock:
        hm = parse_hhmm(c.get("time"), (-1, -1))
        clock = None if hm == (-1, -1) else hm
    tzname = str(c.get("timezone") or "America/New_York")
    try:
        tz = ZoneInfo(tzname)
    except Exception:
        log.warning("lavina_weekly_open: unknown timezone %r — item left out", tzname)
        return None
    if wd is None or not clock:
        log.warning("lavina_weekly_open: day %r / time %r not understood — item left out", c.get("day"), c.get("time"))
        return None
    hh, mm = clock
    # "2026-11-05" (or an unquoted YAML date). A day that does not exist ("2026-11-31") or any other text is left
    # out, with a note on /status/: the card then shows the next meeting day (it never stops the update — N2-9)
    raw_starts = c.get("starts")
    starts = ymd_text(raw_starts) or ""
    if not starts and str(raw_starts or "").strip():
        why = (f'lavina_weekly_open: starts "{str(raw_starts).strip()[:40]}" is not a date — ignored (the card shows '
               'the next meeting day). Write the first meeting as "YYYY-MM-DD", for example "2026-11-05".')
        log.warning(why)
        if notes is not None:
            notes.append(why)
    now = (now or datetime.now(timezone.utc)).astimezone(tz)
    ref = now
    if starts:
        first = datetime.fromisoformat(starts).replace(tzinfo=tz)       # midnight local on the first day
        if first > now:
            ref = first - timedelta(seconds=1)                          # → the first meeting itself
    nxt = _next_occurrence(wd, hh, mm, tz, ref)
    if starts and datetime.fromisoformat(starts).weekday() != wd:
        # A start date on another weekday: the first meeting shown is the first real occurrence
        log.warning("lavina_weekly_open: starts %s is not a %s — using %s", starts, list(WEEKDAYS)[wd],
                    nxt.date().isoformat())
        starts = nxt.date().isoformat()
    central = nxt.astimezone(site_tz())
    digits = re.sub(r"\D", "", str(c.get("zoom_id") or ""))
    weekday = list(WEEKDAYS)[wd]
    day_es = {"monday": "Lunes", "tuesday": "Martes", "wednesday": "Miércoles", "thursday": "Jueves",
              "friday": "Viernes", "saturday": "Sábados", "sunday": "Domingos"}[weekday]
    zone_es = {"America/New_York": "hora del Este", "America/Chicago": "hora del Centro",
               "America/Denver": "hora de la Montaña", "America/Los_Angeles": "hora del Pacífico"}.get(tzname, tzname)
    time_es = ("12 p. m." if (hh, mm) == (12, 0) else
               f"{hh % 12 or 12}{f':{mm:02d}' if mm else ''} {'a. m.' if hh < 12 else 'p. m.'}")
    title_es = clean_text(c.get("title_es")) or "Reunión Abierta de La Viña"
    title_en = clean_text(c.get("title_en"))
    summary_es, summary_en = clean_text(c.get("summary_es")), clean_text(c.get("summary_en"))
    own = {"title": {"es": title_es, **({"en": title_en} if title_en else {})},
           "summary": {**({"es": summary_es} if summary_es else {}), **({"en": summary_en} if summary_en else {})}}
    extra = {
        "zoom_id": _format_zoom_id(digits) if 9 <= len(digits) <= 11 else None,
        "passcode": clean_text(c.get("passcode")) or None,
        "day": day_es,                                   # as on the flyer ("Día: jueves")
        "time": f"{time_es} ({zone_es})",                # as on the flyer ("12 p. m. (hora del Este)")
        "weekday": weekday,
        "start_local": f"{hh:02d}:{mm:02d}",
        "timezone": tzname,
        "time_central": f"{_fmt_clock(central.hour, central.minute)} Central",
        "next_start": to_iso(nxt),
        "zoom_url": join_link(c.get("zoom_url"), digits, "lavina_weekly_open", notes),
        "starts": starts or None,
        "url": clean_text(c.get("url")) or None,
        "source_note": clean_text(c.get("source")) or None,
        "own_i18n": {k: v for k, v in own.items() if v},
    }
    return make_item(
        id=LV_ITEM_ID, source="lavina", kind="meeting", url=clean_text(c.get("url")),
        title=title_es, summary=summary_es, lang="es", date=None, category=None,
        extra={k: v for k, v in extra.items() if v not in (None, "", {})},
    )


def with_lavina(items: list[dict], prev_items: list[dict], cfg: dict | None,
                notes: list[str] | None = None) -> list[dict]:
    """`items` (the Grapevine item(s)) + La Viña's item from config, merged with its previous copy. A setting that
    trips lavina_item never stops the update: Grapevine's item is still saved, La Viña's previous one is kept and
    `notes` (→ /status/) says so."""
    rest = [i for i in items if i.get("id") != LV_ITEM_ID]
    try:
        lv = lavina_item(cfg, notes=notes)
    except Exception as e:  # noqa: BLE001 — a settings surprise must never cost Grapevine's update
        why = f"lavina_weekly_open: not understood ({type(e).__name__}: {str(e)[:120]}) — yesterday's card is kept"
        log.warning(why)
        if notes is not None:
            notes.append(why)
        return rest + [i for i in prev_items if i.get("id") == LV_ITEM_ID]
    if lv is None:
        return rest
    lv_merged, _ = merge_items([i for i in prev_items if i.get("id") == LV_ITEM_ID], [lv], authoritative=True)
    return rest + lv_merged


# Join details and the fields derived from them. When one is missing today (a partial parse after a
# layout change is likelier than the meeting losing its Zoom ID), yesterday's group is kept.
JOIN_GROUPS = {
    "zoom_id": ("zoom_id",),
    "passcode": ("passcode",),
    "day": ("day", "weekday"),
    "time": ("time", "start_local", "timezone", "time_central", "next_start"),
}


def carry_join_details(item: dict, prev_items: list[dict]) -> list[str]:
    """Fill missing join details of `item` from the previous item (in place); returns the names kept."""
    prev = next((i for i in prev_items if i.get("id") == item.get("id")), None)
    if not prev:
        return []
    pe, ne = prev.get("extra") or {}, item.setdefault("extra", {})
    carried = []
    for name, keys in JOIN_GROUPS.items():
        if not ne.get(name) and pe.get(name):
            for k in keys:
                if pe.get(k) not in (None, ""):
                    ne[k] = pe[k]
            carried.append(name)
    return carried


def with_join_link(items: list[dict], cfg: dict | None, notes: list[str] | None = None) -> list[dict]:
    """The Grapevine item(s) with their join link (in place): config/site.yml `grapevine_weekly_open.zoom_url`
    when it is a link to the Zoom ID the item has — read from aagrapevine.org that day, or kept from the day
    before (carry_join_details) — else the plain link of that ID (join_link). Also on the previous day's item
    when the page cannot be read today, so a changed setting shows in that run too."""
    link = (cfg if isinstance(cfg, dict) else {}).get("zoom_url")
    for it in items:
        ex = it.setdefault("extra", {})
        url = join_link(link, ex.get("zoom_id"), "grapevine_weekly_open", notes)
        if url:
            ex["zoom_url"] = url
        else:
            ex.pop("zoom_url", None)
    return items


def passcode_note(parsed: dict, kept: bool, prev: dict, page_url: str, notes: list[str]) -> str | None:
    """No passcode read from today's page: a note for /status/ (`notes`) — quoting the page's words about it when
    it has some ("…with password provided on request"), so a sentence word is never published as the passcode
    unnoticed — and, when yesterday's passcode is kept (`kept`), the day the site began showing it unread →
    stats.passcode_kept_since (the same day on every run until a code is read again, so the note does not change
    every day)."""
    phrase = parsed.get("passcode_phrase")
    said = (f'the page writes "{phrase}", but no passcode could be read from it' if phrase
            else "the page shows no passcode today")
    if not kept:
        notes.append(f"Grapevine Weekly Open: {said}, and there is no earlier one — the site shows none. Check {page_url}")
        return None
    pst = prev.get("stats") or {}
    since = (pst.get("passcode_kept_since") if "passcode" in (pst.get("kept_from_previous") or []) else None) or site_day()
    notes.append(f"Grapevine Weekly Open: {said} — the site still shows the passcode read on an earlier day (since "
                 f"{since}). Check {page_url}")
    return since


def _stats(stats: dict | None, notes: list[str]) -> dict:
    """The envelope's stats with this run's notes on the settings (stats.warnings → /status/), never an earlier
    run's."""
    out = {k: v for k, v in (stats or {}).items() if k != "warnings"}
    if notes:
        out["warnings"] = notes
    return out


# --------------------------------------------------------------------------- main
def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="print the item, do not write data/raw")
    ap.add_argument("--html", help="parse a saved HTML file instead of fetching (testing)")
    args = ap.parse_args(argv)

    full_cfg = load_config()
    cfg = full_cfg.get("sources", {}).get("grapevine", {}) or {}
    lv_cfg = full_cfg.get("lavina_weekly_open")
    gv_cfg = full_cfg.get("grapevine_weekly_open")     # its full join link (zoom_url); its flyer is the page's
    notes: list[str] = []
    page_url = (cfg.get("base") or "https://www.aagrapevine.org").rstrip("/") + (cfg.get("weekly_open") or "/grapevine-weekly-open")
    prev = load_raw(SOURCE)
    prev_items = prev.get("items", [])
    prev_gv = [i for i in prev_items if i.get("id") != LV_ITEM_ID]

    if args.html:
        with open(args.html, encoding="utf-8") as f:
            html = f.read()
    else:
        html = shared_session().get_text(page_url)
    if not html:
        log.warning("could not fetch %s — keeping previous item", page_url)
        if not args.dry_run:
            items = with_lavina(with_join_link(prev_gv, gv_cfg, notes), prev_items, lv_cfg, notes)
            save_raw(SOURCE, items, ok=False, error=f"fetch failed: {page_url}", stats=_stats(prev.get("stats"), notes))
        return

    try:
        parsed = parse_page(html, page_url)
    except Exception as e:  # layout surprises must never crash the pipeline
        log.exception("parse error")
        parsed, err = {}, f"parse error: {type(e).__name__}: {e}"
    else:
        err = None

    found = [k for k in ("zoom_id", "passcode", "day", "time") if parsed.get(k)]
    missing = [k for k in ("zoom_id", "passcode", "day", "time") if not parsed.get(k)]
    log.info("found %s; missing %s", found, missing or "nothing")

    if not parsed.get("zoom_id") and not parsed.get("day"):
        # Nothing useful — the page layout probably changed. Keep yesterday's item.
        err = err or "could not find the Zoom ID or meeting day on the page (layout changed?)"
        log.warning(err)
        if not args.dry_run:
            items = with_lavina(with_join_link(prev_gv, gv_cfg, notes), prev_items, lv_cfg, notes)
            save_raw(SOURCE, items, ok=False, error=err, stats=_stats({"missing": missing}, notes))
        return

    item = build_item(parsed, page_url)
    if args.dry_run:
        import json
        print(json.dumps([with_join_link([item], gv_cfg)[0], lavina_item(lv_cfg)], ensure_ascii=False, indent=1))
        return
    # Today's page is the truth (a link or note the page dropped disappears), except for the join
    # details: if the parser missed one today, yesterday's value is kept and listed in stats.
    carried = carry_join_details(item, prev_items)
    with_join_link([item], gv_cfg, notes)                   # the settings' full link, for that Zoom ID
    merged, _ = merge_items(prev_gv, [item], drop_missing=True, authoritative=True)
    merged = with_lavina(merged, prev_items, lv_cfg, notes)  # Grapevine first, then La Viña
    stats = {"found": found, "missing": missing}
    if carried:
        stats["kept_from_previous"] = carried
    if "passcode" in missing:
        since = passcode_note(parsed, "passcode" in carried, prev, page_url, notes)
        if since:
            stats["passcode_kept_since"] = since
    save_raw(SOURCE, merged, ok=True, stats=_stats(stats, notes))
    log.info("weekly open: %s %s, Zoom %s", item["extra"].get("day"), item["extra"].get("time"),
             item["extra"].get("zoom_id"))


if __name__ == "__main__":
    raise SystemExit(run_module(SOURCE, main))
