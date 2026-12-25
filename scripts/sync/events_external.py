"""Texas + online Spanish-language events from the Grapevine / La Viña event calendars
→ data/raw/events_external.json

Where the events come from
--------------------------
AA Grapevine, Inc. runs one event calendar for both sites. Every event has a public page whose URL
carries its start date:
    https://www.aagrapevine.org/get-involved/events/2026-11-20/37th-mchenrys-soberfest
    https://www.aalavina.org/get-involved/events/2026-09-24/taller-mensual
All of them (~3,000, back to 2011) are listed in https://www.aagrapevine.org/sitemap.xml (an index of
sitemap.xml?page=1, ?page=2). Each event page has JSON-LD (name, startDate, endDate, location) plus
Drupal fields for the date range, location text, website URL and a free-text description.

What this module does (politely — 5 s between requests, see common.shared_session)
-----------------------------------------------------------------------------------
1. Read the sitemap index; re-download a sitemap page only when its <lastmod> changed. If the
   sitemap is unavailable, fall back to the two calendar pages (their embedded FullCalendar JSON).
   On such a partial day, upcoming events already known from the cache stay listed — only a
   complete sitemap can tell that an event was removed.
2. Keep event URLs dated from today-2 days to +18 months — and, once known, an event that started up
   to a month ago (LONG_EVENT_DAYS) while it is still running: a five-day convention stays listed
   until its last day. Since round 39 "started" is read from the event's own start too: an event
   moved to a later day keeps its page's address and old date ("/events/2026-09-12/…" now says
   February 12, 2027) and stays — in the discovery, the cache and the list — until it is over.
3. Fetch each event page we have never seen (cap --max-fetch, default 60/run, time-boxed) and cache
   the parsed result per URL in the envelope (`cache`), so a page is fetched once; upcoming events
   are re-checked every 14 days (a few per run) to catch changes/cancellations. A page the calendar
   still lists that answers 404 / 410 is only missing at first (`missing_since`; its event stays and it
   is asked again the next night); a second 404 / 410 a week later makes it `gone` (since round 39 —
   one 404 removed it for good), and a gone page still listed is asked again every 3 days.
4. Output only events that are
     * in Texas                                                                 → extra.scope "texas"
     * or online/virtual AND Spanish-language (La Viña calendar or Spanish text) → extra.scope "online"
   "In Texas" is read with the magazine bylines' own curated rules (scripts/sync/geo.py,
   texas_decision): a state written in the location wins ("Gainesville, FL" is Florida); then
   "Texas" / "Tejas" / "TX" in the location or title (not a street's or a group's name: "Texas Ave", "Grupo
   Tejas"); another state, province or country named there ("Florida State Convention", "Santiago, Chile",
   "Colorado Area 10" — but not in a group's or a venue's name: "Grupo Chihuahua") is not Texas; last, a city alone counts only when
   geo.py's short list of unambiguous Texas cities has it (Dallas, Houston … — not Gainesville,
   Midland or San Antonio, which exist elsewhere too).
   Past events are dropped from the output (the cache remembers them until they age out).

Items: kind "event", source "calendar", category "gv-calendar" | "lv-calendar" (by site), id
"ev:gvcal:<hash>" / "ev:lvcal:<hash>". extra = start, end, all_day, location, city, state, country,
online_url, website, organizer, flyer_url, flyer_thumb, scope, platform, site.
All-day events use dates ("2026-11-20"; `end` is the inclusive last day, null for one-day events) —
also an event page that gives its days without a time (a date-only startDate, or midnight with
no clock time on the page); timed events use UTC datetimes.

PRIVACY: event descriptions often hold personal names/phones/e-mails of contacts. We keep only a
short description with e-mails, phone numbers and URLs removed; people can click through to the
official event page for contact details.

Run:  python -m scripts.sync.events_external [--max-fetch 60] [--max-seconds 480] [--dry-run]
"""
from __future__ import annotations

import argparse
import html as htmllib
import json
import re
import time
import unicodedata
from datetime import date, datetime, timedelta, timezone
from difflib import SequenceMatcher
from functools import lru_cache
from urllib.parse import urljoin, urlparse
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from . import geo
from .common import (clean_text, date_from_text, date_range_from_text, detect_lang, get_logger, load_config, load_raw,
                     make_item, merge_items, now_iso, response_text, run_module, save_raw, shared_session, short_hash,
                     site_tz, to_iso, truncate)

SOURCE = "events_external"
log = get_logger(SOURCE)

EVENT_URL_RE = re.compile(
    r"^https?://(?:www\.)?(aagrapevine|aalavina)\.org/get-involved/events/(\d{4}-\d{2}-\d{2})/([^/?#\s]+)/?$", re.I)
WINDOW_PAST_DAYS = 2
WINDOW_FUTURE_DAYS = 548            # ~18 months
LONG_EVENT_DAYS = 31                # a known event that started up to this long ago stays while it runs
REFRESH_DAYS = 14                   # re-check a cached upcoming event this often
REFRESH_PER_RUN = 10
MAX_FAIL_TRIES = 5
# A page that answers 404 / 410 while the calendar still lists it is only MISSING at first (round 39, N2-6: a page
# being edited, a deploy in progress, a sitemap that lists a page a moment before it answers): its event stays
# listed and the page is asked again after MISSING_RECHECK_HOURS; only a second 404 / 410 at least GONE_AFTER_DAYS
# after the first makes it "gone" (its event leaves the list). A 200 in between ends it. A gone page the calendar
# still lists is asked again every GONE_RECHECK_DAYS (it may come back). An event removed from a complete sitemap
# still leaves at once.
MISSING_RECHECK_HOURS = 20          # (the next nightly run)
GONE_AFTER_DAYS = 7
GONE_RECHECK_DAYS = 3
CACHE_KEEP_PAST_DAYS = 7            # forget cache entries for events older than this (unless still running)

# --------------------------------------------------------------------------- geography
US_STATES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
    "CT": "Connecticut", "DE": "Delaware", "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho",
    "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana",
    "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota",
    "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
    "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York", "NC": "North Carolina",
    "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania",
    "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas",
    "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington", "WV": "West Virginia",
    "WI": "Wisconsin", "WY": "Wyoming", "DC": "District of Columbia", "PR": "Puerto Rico",
}
_STATE_ALIASES = {
    "tejas": "TX", "tex": "TX", "tex.": "TX", "nuevo mexico": "NM", "nueva york": "NY", "nueva jersey": "NJ",
    "carolina del norte": "NC", "carolina del sur": "SC", "dakota del norte": "ND", "dakota del sur": "SD",
    "luisiana": "LA", "pensilvania": "PA", "misuri": "MO", "misisipi": "MS", "hawai": "HI",
    "virginia occidental": "WV", "oregon": "OR", "michigan": "MI", "washington dc": "DC", "d.c.": "DC",
}
CA_PROVINCES = {"british columbia", "bc", "alberta", "ab", "saskatchewan", "manitoba", "ontario", "on", "quebec",
                "qc", "nova scotia", "new brunswick", "prince edward island", "newfoundland", "yukon",
                "northwest territories", "nunavut", "colombia britanica"}
COUNTRIES = {
    "usa", "united states", "estados unidos", "eeuu", "ee.uu.", "canada", "mexico", "guatemala", "el salvador",
    "honduras", "nicaragua", "costa rica", "panama", "colombia", "venezuela", "ecuador", "peru", "bolivia",
    "chile", "argentina", "uruguay", "paraguay", "brasil", "brazil", "cuba", "republica dominicana",
    "dominican republic", "puerto rico", "espana", "spain", "portugal", "france", "francia", "italy", "italia",
    "germany", "alemania", "ireland", "irlanda", "england", "inglaterra", "scotland", "wales", "united kingdom",
    "uk", "reino unido", "australia", "new zealand", "nueva zelanda", "japan", "japon", "thailand", "tailandia",
    "india", "philippines", "filipinas", "south africa", "israel", "netherlands", "belgium", "sweden", "norway",
    "denmark", "finland", "iceland", "poland", "russia", "china", "korea", "singapore", "bahamas", "jamaica",
    "bermuda", "belize", "cdmx", "ciudad de mexico",
}
MX_STATES = {"chihuahua", "coahuila", "nuevo leon", "tamaulipas", "sonora", "baja california", "jalisco",
             "michoacan", "guanajuato", "queretaro", "puebla", "veracruz", "oaxaca", "guerrero", "morelos",
             "hidalgo", "zacatecas", "durango", "sinaloa", "nayarit", "yucatan", "quintana roo", "chiapas",
             "tabasco", "campeche", "san luis potosi", "aguascalientes", "colima", "tlaxcala", "estado de mexico"}
# Texas city names, used ONLY to pick the city's name out of an address line for display ("… 1321 Commerce
# St Dallas" → Dallas). Whether an event is in Texas is never read from this list: texas_decision asks
# geo.py (its short list of unambiguous Texas cities — Gainesville, Greenville, Midland, Odessa, Denton or
# San Antonio alone may well be elsewhere).
TX_CITIES = {
    "dallas", "fort worth", "ft worth", "ft. worth", "houston", "san antonio", "el paso", "corpus christi",
    "laredo", "lubbock", "amarillo", "brownsville", "mcallen", "killeen", "waco", "beaumont", "abilene",
    "odessa", "midland", "round rock", "college station", "galveston", "harlingen", "edinburg", "pharr",
    "san marcos", "new braunfels", "temple", "pearland", "sugar land", "conroe", "the woodlands", "katy",
    "league city", "baytown", "wichita falls", "san angelo", "cedar park", "pflugerville", "del rio",
    "eagle pass", "weslaco", "port arthur", "texas city", "south padre island", "kerrville", "fredericksburg",
    "granbury", "weatherford", "burleson", "mansfield", "cleburne", "stephenville", "plano", "irving",
    "grand prairie", "mesquite", "mckinney", "frisco", "denton", "lewisville", "richardson", "rowlett",
    "rockwall", "wylie", "sachse", "garland", "carrollton", "duncanville", "desoto", "cedar hill",
    "lancaster tx", "grapevine tx", "southlake", "keller", "euless", "bedford", "hurst", "north richland hills",
    "haltom city", "coppell", "flower mound", "the colony", "little elm", "prosper", "celina", "midlothian",
    "waxahachie", "ennis", "corsicana", "terrell", "forney", "kaufman", "royse city", "greenville",
    "sulphur springs", "mount pleasant", "mt pleasant", "texarkana", "tyler", "longview", "kilgore",
    "nacogdoches", "lufkin", "sherman", "denison", "bonham", "gainesville", "mineola", "lindale",
    "whitehouse", "gladewater", "gilmer", "daingerfield", "pittsburg tx", "jefferson tx", "canton tx",
    "athens tx", "palestine tx", "paris tx", "marshall tx", "henderson tx", "jacksonville tx", "huntsville tx",
    "arlington tx", "pasadena tx", "addison tx", "allen", "balch springs", "seagoville", "red oak",
    "heath", "fate", "quinlan", "emory", "commerce tx", "farmersville", "princeton tx", "anna tx",
    "van alstyne", "howe", "whitesboro", "decatur tx", "bridgeport tx", "mineral wells", "brownwood",
    "big spring", "alice", "kingsville", "victoria tx", "bay city", "lake jackson", "angleton", "friendswood",
    "missouri city", "richmond tx", "rosenberg", "spring tx", "humble", "kingwood", "tomball", "cypress tx",
    "copperas cove", "harker heights", "belton", "georgetown tx", "leander", "kyle", "buda", "lockhart",
    "seguin", "boerne", "uvalde", "hondo", "rio grande city", "mission tx", "san benito", "mercedes tx",
}
# Place names that are also everyday words, first names or surnames — or the names of Texas places ("Sierra
# Nevada", "montaña", "Juan Guerrero", "Hidalgo County", "Colorado City", "Sonora", "Jamaica Beach",
# "Victoria", "Washington Ave"): never proof on their own that an event is outside Texas. Florida, Georgia,
# Chile … are not on it: a title like "Florida State Convention" names another place.
_NOT_PROOF = {"montana", "nevada", "colorado", "guerrero", "hidalgo", "morelos", "victoria", "virginia",
              "washington", "jamaica", "israel", "durango", "colima", "sonora"}
# A place name that is part of a street name ("Florida Ave", "Calle Chile") is no proof either.
_STREET_WORDS = (r"st|street|ave|avenue|av|blvd|boulevard|rd|road|dr|drive|ln|lane|way|pkwy|parkway|hwy|highway|"
                 r"ct|court|pl|place|cir|circle|trl|trail|fwy|freeway|expy|expressway|ter|terrace|sq|square")
TEXAS_RE = re.compile(r"(?i)\b(?:texas|tejas)\b|\bTX\b|\bTex\.")
# "Texas" / "Tejas" as a street's or a group's name says nothing about where an event is (round 39, N5-6: "1234
# Texas Ave, Shreveport", "Calle Texas 45, Monterrey", "Grupo Tejas, Oklahoma City"): texas_decision reads the
# location and the title without them (the city then decides — "1234 Texas Ave, Houston" is Houston).
_TEXAS_AS_A_NAME = re.compile(
    rf"(?i)(\b(?:calle|avenida|av\.?|grupo|group)\s+(?:de\s+)?)(?:texas|tejas)\b"
    rf"|\b(?:texas|tejas)(?=\s+(?:{_STREET_WORDS})\b)")


def _without_texas_names(text: str) -> str:
    """`text` without a "Texas" / "Tejas" that names a street or a group (_TEXAS_AS_A_NAME)."""
    return _TEXAS_AS_A_NAME.sub(lambda m: m[1] or "", text or "")


# A group's or a venue's own name, written after its kind ("Grupo Chihuahua", "Salón Jalisco", "Aniversario del Grupo
# Nuevo León", "Grupo Guatemala"): a Mexican state or a country there is the group's name, not where the event is
# (round 39, N5-5) — texas_decision's step 4 reads the location and the title without them. Only the words after the
# kind that start with a capital (and the little words between them) are the name; a title naming another place as
# its subject ("Arkansas State Convention", "Convención de Chile") is no such name and still says "not Texas".
_NAME_LINKS = r"(?:de|del|la|las|los|el|y)"
_NAME_WORD = r"[A-ZÁÉÍÓÚÑÜ][\w'’.]*"
_GROUP_OR_VENUE_NAME = re.compile(
    rf"\b(?i:grupo|group|sal[oó]n|iglesia|parroquia|capilla|templo|club|restaurante?)\s+"
    rf"(?:{_NAME_LINKS}\s+)*{_NAME_WORD}(?:\s+(?:{_NAME_LINKS}\s+)*{_NAME_WORD})*")
ONLINE_WORD_RE = re.compile(
    r"(?i)\b(zoom|virtual|online|on-line|en\s+l[ií]nea|google\s+meet|meet\.google|microsoft\s+teams|webex|"
    r"skype|facebook\s+live|youtube\s+live|livestream|webinar|teleconferencia|videollamada)\b")
PLATFORM_HOSTS = {"zoom.us": "Zoom", "meet.google.com": "Google Meet", "teams.microsoft.com": "Microsoft Teams",
                  "teams.live.com": "Microsoft Teams", "webex.com": "Webex", "gotomeeting.com": "GoToMeeting",
                  "skype.com": "Skype", "whereby.com": "Whereby", "jitsi": "Jitsi"}
URL_IN_TEXT_RE = re.compile(r"https?://[^\s<>\"')]+", re.I)
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+|\[email(?:&#160;|\s| )?protected\]", re.I)
PHONE_RE = re.compile(r"(?<![\w/])\+?\(?\d[\d\s().-]{6,}\d(?![\w/])")
# A day or a span of years that PHONE_RE also matches ("2026-11-20", "Panel 77 (2027-2028)"): kept in a summary
# (round 39, N5-8 — they were cut out: "Join us through for speakers", "Convención del Panel )"); every other run
# of digits PHONE_RE matches is still removed (_without_phones).
_DATE_SHAPE = re.compile(r"(?<!\d)(?:(?:19|20)\d{2}[-.](?:0?[1-9]|1[0-2])[-.](?:0?[1-9]|[12]\d|3[01])"
                         r"|((?:19|20)\d{2})\s?-\s?((?:19|20)\d{2}|\d{2}))(?!\d)")
ORGANIZER_RE = re.compile(
    r"(?i)\b(?:hosted by|host(?:ed)? by|organized by|presented by|sponsored by|organizad[oa] por|"
    r"auspiciad[oa] por|patrocinad[oa] por|anfitri[oó]n(?:es)?\s*:)\s*:?\s*([^.\n|;]{3,90})")
GENERIC_IMAGE_RE = re.compile(r"(?i)aa-logo-clipart|Grapevine_Logo|LaVina_Logo")
# Link labels that event submitters paste into descriptions.
BOILERPLATE_RE = re.compile(
    r"(?i)\bback to (?:the )?events? calendar\b|\bclick here\b|\bhaga clic aqu[ií]\b|\bclic aqu[ií]\b|"
    r"\bregresar al calendario\b|\bmore info(?:rmation)? here\b|\bm[aá]s informaci[oó]n aqu[ií]\b|\bread more\b")


# --------------------------------------------------------------------------- small helpers
def _fold(s: str) -> str:
    """lower-case, accents removed, single spaces — for matching place names."""
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9.\s]", " ", s.lower())).strip()


def _today() -> date:
    tz = load_config().get("site", {}).get("timezone", "America/Chicago")
    return datetime.now(ZoneInfo(tz)).date()


def _now() -> datetime:
    """This moment (UTC) — when a page was asked for (the cache's `at`, `missing_since`)."""
    return datetime.now(timezone.utc).replace(microsecond=0)


def _since(stamp, now: datetime) -> timedelta | None:
    """How long ago an ISO time of the cache was (None when it is not one)."""
    try:
        t = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    except ValueError:
        return None
    return now - (t if t.tzinfo else t.replace(tzinfo=timezone.utc))


def norm_event_url(u: str) -> str | None:
    """Canonical https://www.<site>.org/get-involved/events/<date>/<slug> or None."""
    u = htmllib.unescape((u or "").strip())
    m = EVENT_URL_RE.match(u)
    if not m:
        return None
    return f"https://www.{m[1].lower()}.org/get-involved/events/{m[2]}/{m[3]}"


def url_date(u: str) -> date | None:
    m = EVENT_URL_RE.match(u)
    try:
        return date.fromisoformat(m[2]) if m else None
    except ValueError:
        return None


def site_of(u: str) -> str:
    return "lavina" if "aalavina.org" in u else "grapevine"


def _parse_ld_dt(s: str | None) -> datetime | None:
    """'2026-11-20T06:00:00-0600' → aware datetime."""
    if not s:
        return None
    s = s.strip()
    s = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", s).replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=site_tz())          # (a time without a zone: the site's)


def _date_only(s: str | None) -> bool:
    """'2026-11-20' (a day, no time) — not '2026-11-20T06:00:00-0600'."""
    return bool(re.fullmatch(r"\s*\d{4}-\d{2}-\d{2}\s*", str(s or "")))


def _last_day(ed: datetime | None, raw: str | None) -> date | None:
    """The inclusive last day of an all-day event from its endDate: a day as written ('2026-11-22'), the day
    of a Drupal 12:00 UTC value, or — for an end at midnight as written (the moment the event is over) —
    the day before it. The day is read in the offset the page wrote ('…T00:00:00-0500' is the 22nd's
    midnight wherever that is), not converted to Central time."""
    if ed is None:
        return None
    if _date_only(raw):
        return ed.date()
    return ed.date() - timedelta(days=1) if ed.strftime("%H:%M") == "00:00" else ed.date()


def platform_of(url: str | None) -> str | None:
    if not url:
        return None
    host = urlparse(url).netloc.lower()
    for h, name in PLATFORM_HOSTS.items():
        if h in host:
            return name
    return None


def _is_date_shape(m: re.Match) -> bool:
    """A _DATE_SHAPE match that is a day ("2026-11-20") or a span of a few years ("2027-2028", "2027-28")."""
    if not m[1]:
        return True
    first, second = int(m[1]), int(m[2]) if len(m[2]) == 4 else int(m[1][:2] + m[2])
    return 0 < second - first <= 5


def _without_phones(m: re.Match) -> str:
    """A PHONE_RE match with its phone numbers removed: the days and spans of years in it stay (_DATE_SHAPE); each
    piece around them with 7 digits or more goes (a phone number), a shorter one stays ("77 (" of "Panel 77
    (2027-2028)")."""
    text, out, pos = m[0], [], 0
    for d in _DATE_SHAPE.finditer(text):
        if _is_date_shape(d):
            out += [text[pos:d.start()], d[0]]
            pos = d.end()
    if not out:
        return " "
    out.append(text[pos:])
    return "".join(piece if i % 2 or len(re.findall(r"\d", piece)) < 7 else " " for i, piece in enumerate(out))


def _scrub(text: str) -> str:
    """Remove e-mails, URLs, phone numbers (and the labels that introduced them) and markdown stars — not a day or a
    span of years ("2026-11-20", "2027-2028": _without_phones)."""
    t = EMAIL_RE.sub(" ", text or "")
    t = URL_IN_TEXT_RE.sub(" ", t)
    t = PHONE_RE.sub(_without_phones, t)
    t = re.sub(r"(?i)\b(?:tel|tel[ée]fono|phone|cel|cell|email|e-mail|correo|contact(?:o)?|whatsapp)\s*[:.]?\s*(?=[\s,;|]|$)",
               " ", t)
    t = BOILERPLATE_RE.sub(" ", t)
    t = re.sub(r"[*_]{2,}|(?<!\w)\*|\*(?!\w)", " ", t)
    t = re.sub(r"\s*[|•·]\s*", " · ", t)
    return clean_text(re.sub(r"(\s*·\s*){2,}", " · ", t)).strip(" ·,;:-")


def safe_summary(text: str) -> str:
    """Description without e-mails, phone numbers or URLs; empty if little is left."""
    t = _scrub(text)
    if len(re.findall(r"[A-Za-zÀ-ÿ]{3,}", t)) < 5:   # e.g. just a contact's name — not a description
        return ""
    return truncate(t, 300)


# --------------------------------------------------------------------------- location
# Place names with a capital inside that no rule gives ("DESOTO" → "DeSoto"); every "Mc…" has one by rule
# ("MCKINNEY" → "McKinney", "MCALLEN" → "McAllen", "MCLENDON-CHISHOLM" → "McLendon-Chisholm"). geo's table: since round
# 38b the bylines' reader (geo._pretty_city) writes them so too.
_INNER_CAPITALS = geo.INNER_CAPITALS


def _title(s: str) -> str:
    """"FORT WORTH" → "Fort Worth" (a capital after a space or a hyphen: eventPlace's titleCase), for a name written
    all in capitals or all in lower case — or, through _as_written, a Texas place with a word in lower case ("Fort
    worth") —: "MCKINNEY" → "McKinney", "DESOTO" → "DeSoto"; an acronym of two or three letters with no vowel stays
    as it is ("DFW")."""
    out = []
    for w in re.split(r"([\s-]+)", s):
        lw = w.lower()
        if not w or re.fullmatch(r"[\s-]+", w):
            out.append(w)
        elif lw in _INNER_CAPITALS:
            out.append(_INNER_CAPITALS[lw])
        elif re.fullmatch(r"[B-DF-HJ-NP-TV-XZ]{2,3}", w) and lw not in _PLACE_FIRST:
            out.append(w)
        elif re.match(r"mc[a-z]", lw):
            out.append("Mc" + lw[2].upper() + lw[3:])
        else:
            out.append(lw[:1].upper() + lw[1:])
    return "".join(out)


# The first word of a place name in capitals that is no acronym ("LAS VEGAS", "EL PASO", "SAN JUAN"): a run of words
# in capitals that starts with one is the city as a whole
_PLACE_FIRST = {"el", "la", "las", "los", "san", "santa", "new", "fort", "ft", "mount", "mt", "port", "saint", "st",
                "north", "south", "east", "west", "lake"}

# The little words a place's name writes in lower case ("Villa del Sol", "Isle of Palms")
_LOWER_WORDS = {"de", "del", "la", "las", "los", "el", "y", "of", "the", "on", "and"}


def _as_written(name: str) -> str:
    """A place's name as `name` writes it when its capitals are a name's — every word but a little one (_LOWER_WORDS)
    starts with one: "McKinney", "DeSoto", "Ft. Worth", "Villa del Sol" stay as they are —; else as a name (_title):
    "MCKINNEY" → "McKinney", "fort worth" → "Fort Worth" and, since round 38b, "Fort worth" → "Fort Worth" (a name in
    mixed case was kept whatever its capitals). For a Texas place only (the readers below)."""
    words = [w for w in re.split(r"[\s-]+", name) if w]
    mixed = any(ch.isupper() for ch in name) and any(ch.islower() for ch in name)
    if mixed and all(w[:1].isupper() or not w[:1].isalpha() or w.lower() in _LOWER_WORDS for w in words):
        return name
    return _title(name)


def _tx_city_at_end(part: str) -> str | None:
    """The longest well-known Texas city that ends `part` ("2010 Main St Tyler", "First UMC GARLAND" → "Garland"),
    spelled as `part` writes it ("Iglesia Cristiana DeSoto" → "DeSoto", "McKinney" stays "McKinney"); written all in
    capitals or all in lower case — or, since round 38b, with a word in lower case: "Fort worth" —, as a name
    (_as_written: "MCKINNEY" → "McKinney", "Fort worth" → "Fort Worth"). A longer Texas place that ends with it
    (data/geo/texas_places.json: "Lake Dallas", "South Houston", "West Odessa") is that place, not the city. A city at
    the end of a venue's name is read as the city ("Joe Allen TX" → "Allen", as "Hotel Adolphus Dallas TX" →
    "Dallas"): with no comma, nothing tells a venue named after someone from a venue in that city."""
    fc = _fold(part)
    for c in sorted(TX_CITIES, key=len, reverse=True):
        c0 = re.sub(r" tx$", "", c)
        if fc.endswith(" " + c0) or fc == c0:
            words = part.split()
            n = len(c0.split())
            tail = " ".join(words[-n:])
            if _fold(tail) != c0:
                return _title(c0)
            for k in (n + 2, n + 1):
                if k <= len(words) and geo.normalize_place(" ".join(words[-k:])) in geo.gazetteer():
                    tail = " ".join(words[-k:])
                    break
            return _as_written(tail)
    return None


def _inline_city(part: str, state: str | None) -> str | None:
    """The city in the words right before a state written with no comma ("… center LONGVIEW TX 75604"): a venue's
    name and the city run together, so only what can only be the city — never a venue's words ("GRUPO NUEVA VIDA
    GARLAND", "Sheraton DALLAS HOTEL"):
      · in Texas, the longest well-known Texas city at their end ("Garland", "Dallas", "Longview");
      · words all in capitals: one or two of them as a whole ("TULSA", "LAS VEGAS"), never more;
      · a venue's name in lower case and then words in capitals: the one word in capitals at its end, after any
        acronym of two or three letters ("Club AA TOPEKA" → "Topeka"; "First UMC" is no city), or a place name that
        starts with "Las", "El", "San" … ("Caesars Palace LAS VEGAS"); two other words ("DALLAS HOTEL"): none;
      · else, in lower case, the part as a whole when it is short enough to be a place ("Las Vegas", "Hall B").
    No street numbers: None."""
    if state == "TX":
        tx = _tx_city_at_end(part)
        if tx:
            return tx
    if re.search(r"\d", part):
        return None
    words = part.split()
    if not any(ch.islower() for ch in part):
        return _title(part) if 1 <= len(words) <= 2 and re.search(r"\w{2}", part) else None
    n = 0
    while n < min(3, len(words) - 1) and len(words[-1 - n]) >= 2 and re.fullmatch(r"[^\W\d_]+", words[-1 - n]) \
            and words[-1 - n].isupper():
        n += 1
    if not n:
        return part if len(words) <= 4 else None
    run = words[-n:]
    if len(run) >= 2 and _fold(run[0]) in _PLACE_FIRST:
        return _title(" ".join(run))
    while len(run) > 1 and len(run[0]) <= 3:
        run = run[1:]
    return _title(run[0]) if len(run) == 1 else None


# (round 50) Words La Viña's calendar writes half in Spanish, half in English, or cut short — fixed in a place's venue
# when its display is tidied (_tidy_venue): "Convenció center" → "Convention Center" (the XLII Reunión's Maude Cobb
# Convention Center in Longview). Only words, never an address: nothing here adds a street.
_VENUE_WORDS = [(re.compile(r"(?i)\bconvenci[oó]n?\s+center\b"), "Convention Center")]
# (round 50 review) the words that only END a venue's name: a part after a lone dot that starts with one is the rest of
# that name ("Maude Cobb . Convention Center"); any other part is the next part of the place ("Iglesia San Juan . Salon
# 2" → "Iglesia San Juan, Salon 2" — La Viña writes the dot as a separator)
_NAME_ENDS = re.compile(r"(?i)^(?:convention\s+)?(?:center|centre|hall|auditorium|arena|pavilion|coliseum|building)\b")


def _tidy_venue(s: str) -> str:
    """A venue's words as people read them: _VENUE_WORDS fixed ("Convenció center" → "Convention Center"), and each
    lone dot between words a comma — or a space before the words that end a name (_NAME_ENDS: "Maude Cobb . Convention
    Center" → "Maude Cobb Convention Center")."""
    for rx, rep in _VENUE_WORDS:
        s = rx.sub(rep, s)
    parts = [x for x in (p.strip(" ,") for p in re.split(r"\s+[.·]\s+", s.strip(" .,·"))) if x]
    out = parts[:1]
    for part in parts[1:]:
        out[-1] += (" " if _NAME_ENDS.match(part) else ", ") + part
    return out[0] if out else ""


def parse_location(loc: str, title: str = "", website: str | None = None) -> dict:
    """→ {display, city, state, country, online_url, platform}. `state` is a 2-letter US code. Since round 50 a place
    written with no comma before its state, its city run into the venue's name ("Maude Cobb . Convenció center
    LONGVIEW TX 75604") is displayed as "<venue>, <City>, <ST> <ZIP>" ("Maude Cobb Convention Center, Longview, TX
    75604": _tidy_venue) — the words that were read, nothing added; any other place as written."""
    loc = clean_text(re.sub(r"[*_]{1,3}", " ", loc or ""))      # "*Zoom ID: …*" markdown leftovers
    out: dict = {"display": loc or None, "city": None, "state": None, "country": None,
                 "online_url": None, "platform": None}
    urls = URL_IN_TEXT_RE.findall(loc)
    for u in urls + ([website] if website else []):
        if platform_of(u):
            out["online_url"] = u.rstrip(".,;")
            out["platform"] = platform_of(u)
            break
    if urls and not URL_IN_TEXT_RE.sub("", loc).strip(" ,;*"):
        # the location is only a link (typical for Zoom events)
        out["display"] = out["platform"] or "Online"
        if not out["online_url"]:
            out["online_url"] = urls[0]
        return out
    if not out["platform"] and re.search(r"(?i)\bzoom\b", loc):
        out["platform"] = "Zoom"
    text = URL_IN_TEXT_RE.sub(" ", loc).strip()
    # "Dallas TX 75247" (no comma) → "Dallas, TX 75247" — also after a city in capitals ("Maude Cobb . Convenció
    # center LONGVIEW TX 75604", "DALLAS TX"). After a capital, only a US state's code with its ZIP after it, or TX
    # alone: the last word of a text in capitals may be any two letters ("SALON AB", "COME ON IN")
    inline = re.sub(r"(?<=[A-Za-z.])\s+([A-Z]{2})(\s+\d{5}(?:-\d{4})?)?$",
                    lambda m: f", {m[1]}{m[2] or ''}" if not m.string[m.start() - 1].isupper()
                    or (m[1] in US_STATES and (m[2] or m[1] == "TX")) else m[0], text)
    inline, text = inline != text, inline       # (the state came right after the city, with no comma)
    parts = [p.strip(" *") for p in re.split(r"[,\n]| - ", text) if p.strip(" *")]
    state_idx = None
    for i in range(len(parts) - 1, -1, -1):
        raw = parts[i]
        f = _fold(re.sub(r"\b\d{5}(?:-\d{4})?\b", "", raw))
        m = re.fullmatch(r"([A-Za-z]{2})\.?", re.sub(r"\s*\d{5}(?:-\d{4})?\s*$", "", raw).strip())
        if m and m[1].upper() in US_STATES and (m[1].isupper() or m[1].upper() == "TX"):
            out["state"], state_idx = m[1].upper(), i
            break
        code = next((k for k, v in US_STATES.items() if _fold(v) == f), None) or _STATE_ALIASES.get(f)
        if code:
            out["state"], state_idx = code, i
            break
        if f in COUNTRIES or f in CA_PROVINCES or f in MX_STATES:
            if f in ("usa", "united states", "estados unidos", "eeuu", "ee.uu."):
                out["country"] = "USA"
                continue           # keep looking for the state before the country
            out["country"] = "Mexico" if f in MX_STATES else "Canada" if f in CA_PROVINCES else raw.strip()
            if f in MX_STATES or f in CA_PROVINCES:
                out["region"] = raw.strip()
            elif i > 0 and _fold(parts[i - 1]) in (CA_PROVINCES | MX_STATES):
                out["region"] = parts[i - 1]     # "Powell River, British Columbia, Canada"
                i -= 1
            state_idx = i          # the city (if any) sits just before it
            break
    if out["state"]:
        out["country"] = "USA"
    # City: the part just before the state, if it looks like a place (no street numbers); a city in capitals as a
    # name ("DALLAS, TX" → "Dallas"), and since round 38b a Texas place in mixed case too ("Fort worth, TX" → "Fort
    # Worth": _as_written — a place elsewhere stays as written). With no comma before the state, a venue's name and
    # the city run together: only what can only be the city (_inline_city: "Maude Cobb . Convenció center LONGVIEW" →
    # "Longview", never "GRUPO NUEVA VIDA GARLAND" as a whole). Else a well-known Texas city at its end ("2010 Main St,
    # Tyler").
    if state_idx is not None and state_idx > 0:
        cand = parts[state_idx - 1]
        if inline:
            out["city"] = _inline_city(cand, out["state"])
            # (round 50) the display: the venue, the city as a name, then the state and ZIP code as written — the city
            # only when it ends the venue's part (what _inline_city read), else the place stays as written
            city = out["city"]
            words, n = cand.split(), len(city.split()) if city else 0
            if city and len(words) >= n and _fold(" ".join(words[-n:])) == _fold(city):
                venue = _tidy_venue(" ".join(words[:-n]))
                out["display"] = ", ".join(parts[:state_idx - 1] + ([venue] if venue else []) + [city] + parts[state_idx:])
        elif not re.search(r"\d", cand) and len(cand.split()) <= 4:
            if cand.isupper() and re.search(r"\w{2}", cand):
                out["city"] = _title(cand)
            elif out["state"] == "TX" and geo.normalize_place(cand) in geo.gazetteer():
                out["city"] = _as_written(cand)
            else:
                out["city"] = cand
        else:
            out["city"] = _tx_city_at_end(cand)
    elif len(parts) == 1 and not re.search(r"\d", parts[0]) and len(parts[0].split()) <= 4 \
            and not out["country"] and not ONLINE_WORD_RE.search(parts[0]):
        out["city"] = parts[0]
    elif len(parts) > 1 and not out["country"]:
        # "Iglesia San Juan Diego, Houston" / "Hotel Adolphus, 1321 Commerce St, Dallas": no state
        # written, but one part is exactly a well-known Texas city (ambiguous names such as Paris
        # or Athens are not in TX_CITIES, so they never match here) — as a name (_as_written, since round 38b:
        # "2010 Main St, MCKINNEY" → "McKinney"; it stayed "MCKINNEY").
        for cand in reversed(parts):
            if _fold(cand) in TX_CITIES:
                out["city"] = _as_written(cand)
                break
    return out


def _location_parts(loc_text: str) -> list[str]:
    """'Hotel X, 1321 Commerce St, Dallas, TX 75201' → its comma / line / " - " separated parts (no links)."""
    text = URL_IN_TEXT_RE.sub(" ", clean_text(re.sub(r"[*_]{1,3}", " ", loc_text or "")))
    return [p.strip(" *.") for p in re.split(r"[,\n;|]| - ", text) if p.strip(" *.")]


def _bare_texas_city(part: str) -> bool:
    k = geo.normalize_place(part)
    return k in geo.NETA65_BARE or k in geo.TEXAS_BARE


def geo_place(loc_text: str) -> dict | None:
    """The state or country an event's location names, read by geo.classify_location (the magazine bylines'
    rules: "Gainesville, FL 32607" → Florida, "Monterrey, N.L." → Mexico, "Dallas TX" → Texas). The last
    parts of the address are its "City, State[, Country]": three parts are tried, then two, then one (geo
    reads at most 80 characters, and gives up on a part with a year-like street number). None when no
    reading names a state or a country — a city alone ("Dallas") is not read here (texas_decision's last
    step)."""
    parts = _location_parts(loc_text)
    for n in (3, 2, 1):
        if len(parts) < n or (n == 1 and _bare_texas_city(parts[-1])):
            continue
        tail = ", ".join(parts[-n:])
        if len(tail) > 80:
            tail = tail[-80:].split(" ", 1)[-1]          # keep whole words, the state is at the end
        g = geo.classify_location(tail)
        if g.get("state") or g.get("country"):
            return g
    return None


@lru_cache(maxsize=1)
def _elsewhere_re() -> re.Pattern:
    """The names of every place that is not Texas in geo.py's curated lists — US states, Canadian provinces,
    Mexican states, countries, in English and Spanish — and this module's COUNTRIES (minus _NOT_PROOF)."""
    names: set[str] = set(MX_STATES) | set(geo.MX_STATES) | set(CA_PROVINCES)
    for code, (en, es) in geo.US_STATES.items():
        if code != "TX":
            names |= {en, es}
    for en, es in geo.CA_PROVINCES.values():
        names |= {en, es}
    for code, en, es in geo.COUNTRIES.values():
        if code != "US":
            names |= {en, es}
    names |= {c for c in COUNTRIES if c not in ("usa", "united states", "estados unidos", "eeuu", "ee.uu.")}
    folded = {re.sub(r"[.\s]+", " ", _fold(n)).strip() for n in names}
    folded = {n for n in folded if len(n) > 2 and n not in _NOT_PROOF}
    alts = "|".join(re.escape(n) for n in sorted(folded, key=len, reverse=True))
    return re.compile(rf"(?<!\bcalle )(?<!\bavenida )(?<!\bav )\b(?:{alts})\b(?!\s+(?:{_STREET_WORDS})\b)")


# The states among _NOT_PROOF (US and Mexican): no proof alone ("Sierra Nevada", "Colorado City", "Hidalgo County"),
# but proof where they can only be the state (round 39, P2-7): "Colorado State Convention", "Colorado Area 10 Fall
# Assembly", "Area 72 Washington", "Convención Hispana de Colorado", "Convención Estatal de Hidalgo". The Texas
# places that carry these names never come with "State …", "Area NN" or "estado de" ("Colorado City", "Colorado
# County", "Washington Ave", "Hidalgo, TX"), and a word after the name that makes it a city, a county, a river or a
# street keeps it no proof ("Area 66 Colorado City").
_US_NOT_PROOF = ("montana", "nevada", "colorado", "virginia", "washington")
_MX_NOT_PROOF = ("guerrero", "hidalgo", "morelos", "durango", "colima", "sonora")
_EVENT_WORDS = r"convention|conference|assembly|roundup|round up|gathering|general service|ypaa"
_NOT_THE_STATE = rf"(?!\s+(?:city|county|condado|river|rio|springs|{_STREET_WORDS})\b)"
_STATE_CONTEXT_RE = re.compile(
    rf"\b({'|'.join(_US_NOT_PROOF + _MX_NOT_PROOF)})\s+(?:state|statewide)\s+(?:{_EVENT_WORDS})\b"
    rf"|\b({'|'.join(_US_NOT_PROOF)})\s+area\s+\d{{1,2}}\b"
    rf"|\barea\s+\d{{1,2}}\s+(?:of\s+|de\s+|del\s+)?(?:(?:north|south|east|west)(?:ern)?\s+)?({'|'.join(_US_NOT_PROOF)})\b"
    rf"{_NOT_THE_STATE}"
    rf"|\b(?:convencion|asamblea|conferencia|congreso)\s+(?:(?:hispana|estatal|del estado)\s+)*de\s+"
    rf"({'|'.join(_US_NOT_PROOF)})\b{_NOT_THE_STATE}"
    rf"|\b(?:estado|estatal)\s+(?:de\s+)?({'|'.join(_US_NOT_PROOF + _MX_NOT_PROOF)})\b{_NOT_THE_STATE}")


def names_elsewhere(text: str) -> str | None:
    """The first state, province or country other than Texas that `text` names ("Florida State Convention"
    → "florida"), or None. Street names ("Florida Ave") and _NOT_PROOF words do not count — but a _NOT_PROOF state
    where it can only be the state does ("Colorado Area 10 Fall Assembly" → "colorado": _STATE_CONTEXT_RE)."""
    t = re.sub(r"[.\s]+", " ", _fold(text))
    m = _elsewhere_re().search(t)
    if m:
        return m[0]
    m = _STATE_CONTEXT_RE.search(t)
    return next((g for g in m.groups() if g), None) if m else None


def texas_decision(loc: dict, title: str) -> bool:
    """True when the event is in Texas — read with geo.py's curated lists, as the magazine bylines are:
      1. a state the location names wins (geo_place, else parse_location's): "…, Gainesville, FL 32607" → no;
      2. a country other than the USA → no ("Chiang Mai, Thailand");
      3. "Texas" / "Tejas" / "TX" in the location or the title → yes ("Zona Norte de Texas") — never a street's or a
         group's name (since round 39: "1234 Texas Ave", "Calle Texas", "Grupo Tejas" are read as if not written,
         in steps 1 and 5 too: _without_texas_names);
      4. another state, province or country named in the location or title → no ("Hilton University of
         Florida Conference Center, Gainesville" + "Florida State Convention"; since round 39 a _NOT_PROOF state
         where it can only be the state too: "Frisco" + "Colorado Area 10 Fall Assembly") — never in a group's or a
         venue's own name (since round 39: "Grupo Chihuahua, Fort Worth", "Salón Jalisco, Dallas" —
         _GROUP_OR_VENUE_NAME);
      5. a part of the location that is one of geo.py's unambiguous Texas cities ("Iglesia San Juan Diego,
         Houston") → yes; any other city alone → no (Gainesville, Midland, San Antonio … exist elsewhere)."""
    display = _without_texas_names(loc.get("display") or "")
    g = geo_place(display)
    state = (g or {}).get("state") or loc.get("state")
    country = (g or {}).get("country") or ("US" if loc.get("state") else None)
    if state and (not country or country == "US"):
        return state == "TX"
    if (g and country and country != "US") or (loc.get("country") and _fold(loc["country"]) != "usa"):
        return False
    hay = f"{display} | {_without_texas_names(title)}"
    if TEXAS_RE.search(hay):
        return True
    if names_elsewhere(_GROUP_OR_VENUE_NAME.sub(" ", hay)):
        return False
    parts = [p for p in _location_parts(display) if re.sub(r"[^a-z]", "", geo.fold(p)) not in geo.COUNTRIES]
    return any(_bare_texas_city(p) for p in parts)


# --------------------------------------------------------------------------- event page parsing
def _ld_event(soup: BeautifulSoup) -> dict:
    for sc in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(sc.string or sc.get_text() or "{}")
        except Exception:
            continue
        nodes = data.get("@graph", [data]) if isinstance(data, dict) else data if isinstance(data, list) else []
        for n in nodes:
            if isinstance(n, dict) and "Event" in str(n.get("@type", "")):
                return n
    return {}


def _field(soup: BeautifulSoup, name: str):
    return soup.select_one(f".field--name-{name} .field__item") or soup.select_one(f".field--name-{name}")


def parse_event(html: str, url: str, notes: list[str] | None = None) -> dict:
    """An event page → its fields (decide() adds the place). `notes` gets a line, with the page's address, for a
    date the page writes that could be read two ways (common.date_range_from_text) — main → stats["warnings"]."""
    soup = BeautifulSoup(html, "lxml")
    ld = _ld_event(soup)
    ev: dict = {}
    title = clean_text(ld.get("name") or "")
    if not title:
        h1 = soup.find("h1")
        og = soup.find("meta", attrs={"property": "og:title"})
        title = clean_text(h1.get_text(" ") if h1 else (og.get("content") if og else ""))
        if not title and soup.title:
            title = clean_text(soup.title.get_text()).split(" | ")[0]
    ev["title"] = title

    # dates -------------------------------------------------------------
    sd, ed = _parse_ld_dt(ld.get("startDate")), _parse_ld_dt(ld.get("endDate"))
    date_el = _field(soup, "field-daterange")
    date_text = clean_text(date_el.get_text(" ")) if date_el else ""
    ev["date_text"] = date_text or None
    has_clock = bool(re.search(r"\d{1,2}:\d{2}|\b\d{1,2}\s*[ap]\.?m\b", date_text, re.I))
    if sd:
        # A day without a time is an all-day event, not one that starts at midnight: Drupal stores date-only
        # ranges at 12:00 UTC, other pages give just the date ("2026-11-20") or midnight in the offset they
        # write. A time the page writes out ("7:00 PM") always makes it a timed event. The day is the one
        # written (12:00 UTC is the same day from UTC−11 to UTC+11).
        all_day = not has_clock and (_date_only(ld.get("startDate"))
                                     or sd.astimezone(timezone.utc).strftime("%H:%M") == "12:00"
                                     or sd.strftime("%H:%M") == "00:00")
        if all_day:
            first = sd.date()
            ev["start"] = first.isoformat()
            last = _last_day(ed, ld.get("endDate"))
            if last and last > first:
                ev["end"] = last.isoformat()
        else:
            ev["start"] = to_iso(sd)
            if ed and ed > sd:
                ev["end"] = to_iso(ed)
        ev["all_day"] = all_day
    else:
        # No JSON-LD: the written dates — a range too ("October 2 - 4, 2026", "del 2 al 4 de octubre de 2026"),
        # numbers day first on La Viña's Spanish pages. A numbers-only date that could be read two ways is read
        # the way that gives the first day in the page's own address (/events/2026-10-02/…): then nothing needs
        # saying. When the range reader finds no end (a time between the days, a weekday before the second), the
        # last piece after a dash that holds a whole day is the end: "Thu, 10/01/2026 - 12:00 - Sun, 10/04/2026 - 12:00".
        lang = "es" if site_of(url) == "lavina" else None
        d0 = url_date(url)
        said: list[str] = []
        s_iso, e_iso, _rest = date_range_from_text(date_text, lang, said) if date_text else (None, None, "")
        if d0 and s_iso:
            readings = {}
            for order in ([lang] if lang else []) + ["en", "es"]:      # "en": month first, "es": day first
                s2, e2, _rest = date_range_from_text(date_text, order, [])
                readings[order] = s2
                if s2 == d0.isoformat():
                    s_iso, e_iso, lang, said = s2, e2, order, []
                    break
            else:
                if readings["en"] != readings["es"] and not said:
                    # neither reading of a date that could be read two ways gives the day in the page's address (an
                    # event moved, its address kept): the site's own order stands (La Viña: day first) — and is said
                    said.append(f"“{date_text}” could be read two ways and neither gives the date in the page's "
                                f"address ({d0.isoformat()}) — read as {s_iso}. Check the event's date")
        pieces = re.split(r"\s+[-–]\s+", date_text) if date_text else []
        if s_iso and not e_iso:
            for piece in reversed(pieces[1:]):
                e_iso = date_from_text(piece, lang, said)[0]
                if e_iso:
                    break
        if notes is not None:
            where = urlparse(url).path.rstrip("/").rsplit("/", 1)[-1] or url
            notes += [line for n in said if (line := f"{site_of(url)} event {where}: {n}") not in notes]
        ev["start"] = s_iso or (d0.isoformat() if d0 else None)
        if e_iso and ev["start"] and e_iso > ev["start"]:
            ev["end"] = e_iso
        ev["all_day"] = True

    # location / links --------------------------------------------------
    loc_el = _field(soup, "field-event-location")
    loc_text = clean_text(loc_el.get_text(" ")) if loc_el else ""
    if not loc_text:
        ln = (ld.get("location") or {}).get("name") if isinstance(ld.get("location"), dict) else None
        loc_text = ", ".join(ln) if isinstance(ln, list) else clean_text(ln or "")
    web_el = _field(soup, "field-website-url")
    website = None
    if web_el is not None:
        a = web_el.find("a", href=True) if hasattr(web_el, "find") else None
        website = (a["href"] if a else clean_text(web_el.get_text(" "))) or None
        if website and not website.lower().startswith("http"):
            website = None
    ev["location_raw"] = loc_text or None
    ev["website"] = website
    body_el = _field(soup, "body")
    body = ""
    if body_el is not None:
        for br in body_el.find_all("br"):
            br.replace_with("\n")
        body = clean_text(body_el.get_text(" "))
    if not body:
        body = clean_text(ld.get("description") or "")
    # online links sometimes only appear in the description
    if not website:
        for u in URL_IN_TEXT_RE.findall(body):
            if platform_of(u):
                website = u
                break
    ev["summary"] = safe_summary(body)
    om = ORGANIZER_RE.search(body)
    if om:
        org = _scrub(om[1])
        if len(org) >= 3:
            ev["organizer"] = truncate(org, 90)
    img = soup.select_one(".image-region img[src], .field--name-field-image img[src]")
    if img is not None:
        src = urljoin(url, img["src"])
        if not GENERIC_IMAGE_RE.search(src):
            ev["image"] = src
    ev = decide(ev)
    ev["lang"] = event_lang(url, ev)
    return ev


def event_lang(url: str, ev: dict) -> str:
    """The language of an event's words (its title and summary), its own city aside: a name is no language — the "El" of
    "65th El Paso Jamboree" made it Spanish ("Originally in Spanish" on its page) until round 43. Words that do not tell
    are in the language of the magazine whose calendar lists it. Worked out at every run, as decide()'s fields are."""
    words = f"{ev.get('title') or ''} {ev.get('summary') or ''}"
    if ev.get("city"):
        words = re.sub(rf"(?<!\w){re.escape(ev['city'])}(?!\w)", " ", words, flags=re.I)
    return detect_lang(words, prior="es" if site_of(url) == "lavina" else "en")


def decide(ev: dict) -> dict:
    """(Re)compute location fields + Texas/online flags from the raw page fields kept in the cache.
    Run on every build, so improvements to these rules apply to cached events without refetching."""
    title, loc_text, website = ev.get("title") or "", ev.get("location_raw") or "", ev.get("website")
    loc = parse_location(loc_text, title, website)
    ev = dict(ev)
    ev.update({"location": loc["display"], "city": loc["city"], "state": loc["state"], "country": loc["country"],
               "region": loc.get("region"),
               "online_url": loc["online_url"] or (website if platform_of(website) else None),
               "platform": loc["platform"] or platform_of(website)})
    ev["online"] = bool(ev["online_url"] or ONLINE_WORD_RE.search(f"{loc_text} {title}"))
    ev["texas"] = texas_decision(loc, title)
    return {k: v for k, v in ev.items() if v not in (None, "")}


# --------------------------------------------------------------------------- discovery
def _sitemap_entries(xml: str) -> tuple[str, list[tuple[str, str | None]]]:
    """→ ('index'|'urlset', [(loc, lastmod)])."""
    kind = "index" if re.search(r"<sitemapindex\b", xml) else "urlset"
    tag = "sitemap" if kind == "index" else "url"
    out = []
    for block in re.findall(rf"<{tag}\b.*?</{tag}>", xml, re.S):
        loc = re.search(r"<loc>\s*(.*?)\s*</loc>", block, re.S)
        lm = re.search(r"<lastmod>\s*(.*?)\s*</lastmod>", block, re.S)
        if loc:
            out.append((htmllib.unescape(loc[1]), lm[1] if lm else None))
    return kind, out


def discover_from_sitemap(http, base: str, sm_state: dict, keep_from: date,
                          keep: frozenset[str] | set[str] = frozenset()) -> tuple[set[str] | None, str | None]:
    """Event URLs (dated >= keep_from) from the sitemap — and those of `keep` it lists whatever their date (the cache's
    upcoming events: an event moved to a later day keeps its address's old date, round 39 N5-12). Returns (urls,
    error) — urls None on failure."""

    def kept(u: str) -> bool:
        return (url_date(u) or date.min) >= keep_from or u in keep

    idx_url = base.rstrip("/") + "/sitemap.xml"
    xml = http.get_text(idx_url)
    if not xml or not re.search(r"<(?:sitemapindex|urlset)\b", xml):
        return None, f"sitemap unavailable or not XML ({idx_url})"
    kind, entries = _sitemap_entries(xml)
    pages = entries if kind == "index" else [(idx_url, None)]
    if not pages:
        return None, "sitemap index lists no pages"
    urls: set[str] = set()
    failed = 0
    events_total = 0          # all event URLs (any date) — 0 means something is wrong, not "no events"
    pages_state = sm_state.setdefault("pages", {})
    for loc, lastmod in pages[:20]:
        cached = pages_state.get(loc)
        if kind == "index" and cached and lastmod and cached.get("lastmod") == lastmod:
            urls |= {u for u in cached.get("events", []) if kept(u)}
            events_total += cached.get("events_total", len(cached.get("events", [])))
            continue
        body = xml if kind == "urlset" else http.get_text(loc)
        if not body or not re.search(r"<urlset\b", body):
            failed += 1
            if cached:  # use yesterday's list for this page
                urls |= {u for u in cached.get("events", []) if kept(u)}
                events_total += cached.get("events_total", 0)
            continue
        _, locs = _sitemap_entries(body)
        all_events = [n for n in (norm_event_url(u) for u, _ in locs) if n]
        evs = sorted({n for n in all_events if kept(n)})
        pages_state[loc] = {"lastmod": lastmod, "events": evs, "fetched": now_iso(), "urls_total": len(locs),
                            "events_total": len(all_events)}
        events_total += len(all_events)
        urls |= set(evs)
    # forget pages that are no longer in the index
    for k in list(pages_state):
        if k not in {p for p, _ in pages}:
            pages_state.pop(k, None)
    if events_total == 0:
        # The calendar has thousands of (past) events; an empty list means a broken sitemap.
        return None, "sitemap has no event URLs" + (f" ({failed} page(s) failed)" if failed else "")
    return urls, (f"{failed} sitemap page(s) failed" if failed else None)


def discover_from_calendars(http, keep_from: date,
                            keep: frozenset[str] | set[str] = frozenset()) -> tuple[set[str] | None, str | None]:
    """Fallback: the FullCalendar JSON embedded in the two calendar pages (dated >= keep_from, or in `keep`)."""
    cfg = load_config().get("sources", {}) or {}
    pages = [(cfg.get("grapevine", {}).get("base") or "https://www.aagrapevine.org") + "/get-involved/calendar",
             (cfg.get("lavina", {}).get("base") or "https://www.aalavina.org") + "/calendario-de-eventos"]
    urls: set[str] = set()
    ok = 0
    for page in pages:
        html = http.get_text(page)
        if not html:
            continue
        m = re.search(r'data-drupal-selector="drupal-settings-json"[^>]*>(.*?)</script>', html, re.S)
        if not m:
            continue
        try:
            settings = json.loads(m[1])
            for view in settings.get("fullCalendarView", []) or []:
                opts = json.loads(view.get("calendar_options") or "{}")
                for e in opts.get("events", []) or []:
                    n = norm_event_url(urljoin(page, e.get("url", "")))
                    if n and ((url_date(n) or date.min) >= keep_from or n in keep):
                        urls.add(n)
            ok += 1
        except Exception as e:
            log.warning("calendar JSON parse failed on %s: %s", page, e)
    return (urls if ok else None), (None if ok else "calendar pages unavailable")


# --------------------------------------------------------------------------- items
def build_item(url: str, ev: dict) -> dict:
    site = site_of(url)
    scope = "texas" if ev.get("texas") else "online"
    start = ev.get("start")
    extra = {
        "start": start,
        "end": ev.get("end"),
        "all_day": ev.get("all_day", True),
        "location": ev.get("location"),
        "city": ev.get("city"),
        "state": ev.get("state"),
        "country": ev.get("country"),
        "region": ev.get("region"),
        "online_url": ev.get("online_url"),
        "platform": ev.get("platform"),
        "website": ev.get("website"),
        "organizer": ev.get("organizer"),
        "flyer_url": ev.get("image"),
        "flyer_thumb": None,
        "scope": scope,
        "online": bool(ev.get("online")),
        "site": site,
        "date_text": ev.get("date_text"),
    }
    return make_item(
        id=f"ev:{'lvcal' if site == 'lavina' else 'gvcal'}:{short_hash(urlparse(url).path, 12)}",
        source="calendar", kind="event", url=url, title=ev.get("title") or "Event",
        summary=ev.get("summary") or "", lang=ev.get("lang") or ("es" if site == "lavina" else "en"),
        date=start, image=ev.get("image"), category="lv-calendar" if site == "lavina" else "gv-calendar",
        tags=[scope], extra=extra,
    )


def relevant(url: str, ev: dict) -> bool:
    """Texas events (any language) + online events in Spanish (La Viña calendar or Spanish text)."""
    if ev.get("texas"):
        return True
    return bool(ev.get("online")) and (site_of(url) == "lavina" or ev.get("lang") == "es")


def _central_day(v) -> date | None:
    """'2026-11-20' → that day; '2026-11-21T01:00:00Z' → its day in Central time; None when it is not a date."""
    if not v or not isinstance(v, str):
        return None
    try:
        if "T" in v:
            return datetime.fromisoformat(v.replace("Z", "+00:00")).astimezone(site_tz()).date()
        return date.fromisoformat(v[:10])
    except ValueError:
        return None


def not_past(ev: dict, today: date) -> bool:
    d = _central_day(ev.get("end") or ev.get("start"))
    return d is not None and d >= today


def dedupe(items: list[dict]) -> list[dict]:
    """The same event is sometimes posted twice (e.g. once per site, or re-submitted). Same start date
    + very similar title → keep the entry with the most information."""
    def key_title(t: str) -> str:
        return re.sub(r"\b(the|de|del|la|el|los|las|aa|of|and|y)\b", " ", _fold(t)).strip()

    def richness(i: dict) -> int:
        return sum(1 for v in (i.get("extra") or {}).values() if v not in (None, "", False)) + len(i.get("summary") or "") // 50

    kept: list[dict] = []
    for it in sorted(items, key=richness, reverse=True):
        s = str((it.get("extra") or {}).get("start") or "")[:10]
        kt = key_title(it.get("title") or "")
        dup = next((k for k in kept if str(k["extra"].get("start") or "")[:10] == s
                    and SequenceMatcher(None, kt, key_title(k.get("title") or "")).ratio() >= 0.85), None)
        if dup is None:
            kept.append(it)
    return kept


# --------------------------------------------------------------------------- main
def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Texas / online-Spanish events from the GV & LV calendars")
    ap.add_argument("--max-fetch", type=int, default=60, help="max event pages to fetch this run (default 60)")
    ap.add_argument("--max-seconds", type=int, default=480, help="stop fetching after N seconds (default 480)")
    ap.add_argument("--dry-run", action="store_true", help="do not write data/raw/events_external.json")
    args = ap.parse_args(argv)

    prev = load_raw(SOURCE)
    cache: dict = dict(prev.get("cache") or {})
    sm_state: dict = dict(prev.get("sitemap") or {})
    try:
        _run(args, prev, cache, sm_state)
    except Exception as e:
        # Never lose the per-URL cache because of a surprise: save yesterday's items (minus past ones).
        log.exception("events_external failed")
        today = _today()
        items = [i for i in prev.get("items", []) if not_past(i.get("extra") or {}, today)]
        if not args.dry_run:
            save_raw(SOURCE, items, ok=False, error=f"{type(e).__name__}: {e}"[:300], stats=prev.get("stats"),
                     extra={"cache": cache, "sitemap": sm_state})


def _run(args, prev: dict, cache: dict, sm_state: dict) -> None:
    t0 = time.monotonic()
    http = shared_session()
    today = _today()
    win_from = today - timedelta(days=WINDOW_PAST_DAYS)
    win_to = today + timedelta(days=WINDOW_FUTURE_DAYS)
    cfg = load_config().get("sources", {}) or {}
    base = (cfg.get("grapevine", {}).get("base") or "https://www.aagrapevine.org")
    errors: list[str] = []
    # URLs carry the START date: a long event that began before win_from is still wanted while it runs
    # (a five-day convention must not vanish on its third day) — once its page is known (cached).
    long_from = today - timedelta(days=LONG_EVENT_DAYS)

    # An event's page known with an event still to come is wanted when the event itself started at most
    # LONG_EVENT_DAYS ago — by its address's date or by its own (round 39, N5-12): an event moved to a later day keeps
    # its address ("/events/2026-09-12/…" now says February 12, 2027), and was dropped once that date was a month
    # old, while it was still to come.
    def recent(u: str, ev: dict) -> bool:
        return max(url_date(u) or date.min, _central_day(ev.get("start")) or date.min) >= long_from

    upcoming = frozenset(u for u, e in cache.items()
                         if (e or {}).get("ev") and not_past(e["ev"], today) and recent(u, e["ev"]))

    def wanted(u: str) -> bool:
        d = url_date(u) or date.min
        if win_from <= d <= win_to:
            return True
        return u in upcoming

    # ---- 1. discover
    urls, err = discover_from_sitemap(http, base, sm_state, long_from, upcoming)
    discovery = "sitemap"
    # A sitemap read without errors lists every event → an event missing from it was removed.
    discovery_complete = urls is not None and not err
    if urls is None:
        errors.append(err or "sitemap failed")
        urls, err2 = discover_from_calendars(http, long_from, upcoming)
        discovery = "calendar"
        if urls is None:
            errors.append(err2 or "calendar failed")
    elif err:
        log.warning(err)
    if urls is None:
        # Nothing discovered today: keep yesterday's upcoming items, keep the cache.
        items = [i for i in prev.get("items", []) if not_past(i.get("extra") or {}, today)]
        if not args.dry_run:
            save_raw(SOURCE, items, ok=False, error="; ".join(errors), stats=prev.get("stats"),
                     extra={"cache": cache, "sitemap": sm_state})
        log.warning("no discovery source worked: %s", errors)
        return
    candidates = sorted((u for u in urls if wanted(u)), key=lambda u: (url_date(u), u))
    log.info("%d event URLs dated %s … %s or still running (discovery: %s)", len(candidates), win_from, win_to,
             discovery)

    # ---- 2. fetch new pages first (soonest first), then the missing ones, a gone one still listed, a few stale ones
    now = _now()

    def older(entry: dict, hours: float) -> bool:
        age = _since(entry.get("at"), now)
        return age is None or age >= timedelta(hours=hours)

    def missing_due(entry: dict) -> bool:
        return bool(entry.get("missing_since")) and older(entry, MISSING_RECHECK_HOURS)

    new_urls = [u for u in candidates if u not in cache or
                (not cache[u].get("ev") and not cache[u].get("gone") and cache[u].get("fails", 0) < MAX_FAIL_TRIES
                 and (not cache[u].get("missing_since") or missing_due(cache[u])))]
    missing = [u for u in candidates if u in cache and cache[u].get("ev") and missing_due(cache[u])]
    back = [u for u in candidates if u in cache and cache[u].get("gone") and older(cache[u], GONE_RECHECK_DAYS * 24)]
    refresh = [u for u in candidates if u in cache and cache[u].get("ev") and not cache[u].get("missing_since")
               and older(cache[u], REFRESH_DAYS * 24)][:REFRESH_PER_RUN]
    fetched = refreshed = failed = 0
    date_notes: list[str] = []         # dates a page writes that could be read two ways → stats["warnings"]
    for u in new_urls + missing + back + refresh:
        if fetched + refreshed + failed >= args.max_fetch or time.monotonic() - t0 > args.max_seconds:
            break
        r = http.get(u)
        entry = dict(cache.get(u) or {})
        entry["at"] = to_iso(now)
        if r is None or r.status_code != 200:
            code = r.status_code if r is not None else None
            if code in (404, 410):
                # missing at first, its event kept; gone after a second 404 / 410 GONE_AFTER_DAYS later (N2-6)
                age = _since(entry.get("missing_since"), now)
                if entry.get("gone") or (age is not None and age >= timedelta(days=GONE_AFTER_DAYS)):
                    entry.update(gone=True, http=code)
                    entry.pop("ev", None)
                    entry.pop("missing_since", None)
                else:
                    entry.setdefault("missing_since", entry["at"])
                    entry["http"] = code
            else:
                entry["fails"] = entry.get("fails", 0) + 1
                entry["http"] = code
            cache[u] = entry
            failed += 1
            continue
        try:
            ev = parse_event(response_text(r), u, date_notes)       # (UTF-8 unless it names a charset: N5-7)
        except Exception as e:
            log.warning("parse failed %s: %s", u, e)
            entry["fails"] = entry.get("fails", 0) + 1
            cache[u] = entry
            failed += 1
            continue
        was_known = bool(entry.get("ev"))
        entry.update(ev=ev, http=200, fails=0)
        entry.pop("gone", None)
        entry.pop("missing_since", None)
        cache[u] = entry
        if was_known:
            refreshed += 1
        else:
            fetched += 1
    pending = sum(1 for u in candidates if u not in cache or
                  (not cache[u].get("ev") and not cache[u].get("gone") and cache[u].get("fails", 0) < MAX_FAIL_TRIES))

    # ---- 3. build output
    pool = list(candidates)
    kept_known = 0
    if not discovery_complete:
        # Partial discovery today (calendar fallback, or a sitemap page failed with no saved copy):
        # events we already know stay listed; only past ones and pages confirmed deleted (404/410,
        # cache "gone") drop out. Otherwise they would vanish today and return as "new" tomorrow.
        listed = set(candidates)
        known = sorted(u for u, e in cache.items()
                       if u not in listed and (e or {}).get("ev") and not (e or {}).get("gone") and wanted(u))
        pool += known
        kept_known = len(known)
    new_items = []
    for u in pool:
        ev = (cache.get(u) or {}).get("ev")
        if not ev:
            continue
        ev = decide(ev)
        ev["lang"] = event_lang(u, ev)
        if not not_past(ev, today) or not relevant(u, ev):
            continue
        try:
            new_items.append(build_item(u, ev))
        except Exception as e:
            log.warning("skipping %s: %s", u, e)
    new_items = dedupe(new_items)
    # Events that vanished from the calendar or are now past are dropped (drop_missing); first_seen kept.
    # Items are rebuilt from the per-URL cache every day, so the cache is the whole truth: a value the
    # event page no longer has (e.g. an online link) must disappear too (authoritative).
    merged, added = merge_items(prev.get("items", []), new_items, drop_missing=True, authoritative=True)

    # ---- 4. prune cache: keep entries for events not older than a week, and long events still running — by the
    # event's own start too (an event moved to a later day: N5-12)
    cutoff = today - timedelta(days=CACHE_KEEP_PAST_DAYS)
    cache = {u: v for u, v in cache.items()
             if (url_date(u) or date.min) >= cutoff or (v.get("ev") and not_past(v["ev"], today) and recent(u, v["ev"]))}

    stats = {
        "discovery": discovery,
        "discovery_complete": discovery_complete,
        "upcoming_urls": len(candidates),
        "kept_from_cache": kept_known,
        "fetched": fetched, "refreshed": refreshed, "failed": failed, "pending": pending,
        "missing": sum(1 for u in candidates if (cache.get(u) or {}).get("missing_since")),
        "cached": len(cache),
        "texas": sum(1 for i in merged if i["extra"].get("scope") == "texas"),
        "online_es": sum(1 for i in merged if i["extra"].get("scope") == "online"),
        "items": len(merged), "new": added, "requests": http.requests_made,
    }
    if date_notes:
        stats["warnings"] = date_notes[:10]
    log.info("events: %s", stats)
    if args.dry_run:
        print(json.dumps({"stats": stats, "items": merged}, ensure_ascii=False, indent=1))
        return
    save_raw(SOURCE, merged, ok=not errors, error="; ".join(errors) if errors else None, stats=stats,
             extra={"cache": cache, "sitemap": sm_state})


if __name__ == "__main__":
    raise SystemExit(run_module(SOURCE, main))
