"""Assemble the site data — data/site/*.json, the ONLY files the templates read — from the raw
source files (data/raw/*.json). Adds English ⇄ Spanish translations, "new" flags, the events
calendar, What's New, the published-writers spotlight (spotlight.json: where each
Grapevine / La Viña writer is from, Area 65 first), the Texas writers archive (writers_archive.json:
the owner's archive files + every captured Texas story), the booth display's Drive files (booth.json —
and in no other file) and the /status/ page (with reminders of dated settings that run out soon).
Contract: docs/DATA_SCHEMA.md §3 + §5.

    python -m scripts.sync.build_data                    # normal daily run
    python -m scripts.sync.build_data --out .tmp/site    # write somewhere else (testing)
    python -m scripts.sync.build_data --no-translate     # only cached translations (fast)

Robust by design: a bad item is logged and skipped, never fatal; a raw file that exists but cannot be
read — or is missing although the last build had items from it (also once a failed update wrote it again
with nothing in it) — keeps what the last build made of it (carry_unreadable — never an empty section) and
shows as failed on /status/ (a missing file of a source that never had items: "not run yet"). Output is
deterministic (stable sort, no run timestamps inside items, no `last_seen`; a file whose content did not
change keeps its `updated` — stamped) so daily git diffs stay small.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import re
import time
import unicodedata
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable
from urllib.parse import unquote, urlsplit
from zoneinfo import ZoneInfo

import yaml

from . import booth_names as BOOTH
from . import cover_watch as COVERS
from . import meetings as MTG
from . import pdf_curate as PDF
from . import price_changes as PC
from . import quote as QUOTE
from . import translate as T
from . import writers_archive as WA
from .common import (EMAIL_ADDRESS, RAW_DIR, ROOT, SITE_DIR, STATE_DIR, as_json, challenge_answer, clean_text,
                     event_host, get_logger, load_config, now_iso, parse_iso, read_capped, read_json, short_hash, site_tz,
                     slugify, strip_html, to_iso, truncate, unreadable_message, with_run_stamps, write_json,
                     zone_or_central)
# the magazine covers' labels, written by rule in both languages (drive.cover_of reads the covers' names)
from .drive import COVER_MAG, cover_album, cover_label, cover_title
from .events_external import platform_of
from .geo import SCOPES, UNKNOWN, best_of, classify_location, fold
from .geo import city_state as geo_city_state
from .meeting import (SPEAKER_CONFIRM_DAYS, MonthlyRule, check_cancelled_dates, check_skip_dates, check_starts,
                      events_until, meeting_rule,
                      meeting_skip_notes, meeting_speakers, nth_weekday, overnight, parse_hhmm, speaker_until,
                      upcoming_rule_dates, week_of_month_value, weekday_index, window_dates, window_meetings,
                      window_months, window_notes)
from .run_all import FULL_ONLY

log = get_logger("build_data")

NEW_DAYS = 14                 # "New" badge
# A magazine cover (drive.py extra.cover) is "New" only when its issue began at most this many days before the site
# first had it (or later): the issue that just came out, never the back catalogue the owner uploads (2015 …).
COVER_ISSUE_DAYS = 62
WHATSNEW_MAX = 150
PAST_EVENTS_KEEP = 12
RECENT_EVENT_DAYS = 30        # events announced within N days appear in What's New
LANGS = ("en", "es")
# Published-writers spotlight defaults (config/site.yml `spotlight:` overrides them)
SPOTLIGHT_HOME_DAYS = 60
SPOTLIGHT_LIST_DAYS = (60, 90)
SPOTLIGHT_SCOPES = ("neta65", "texas", "all")
_EVERY_ISSUE = re.compile(r"(?i)in every issue|en cada (?:edici[oó]n|n[uú]mero)")
NEVER_NEW_KINDS = ("topic", "meeting")   # editorial themes (date = a deadline) and the Weekly Open
# Events computed from config/site.yml (the monthly committee meeting, `recurring_events:`): a date that
# comes round every month is never "new", never in What's New and never in the "past events" list.
SCHEDULED_EVENT_CATEGORIES = ("committee", "recurring")
# A committee meeting's `url`: its own section of the Meetings page — the weekly open meetings come first there, so
# a plain /meetings/ would open on someone else's meeting (eleventy/filters/committee.js COMMITTEE_MEETING_PATH;
# the pages add /es/ and the site's address)
COMMITTEE_MEETING_PATH = "/meetings/#committee-meeting"
# recurring_events: (config/site.yml)
# Upcoming dates listed per event (`months_ahead`, 1–24, default 6): without `events_until` exactly that many; with
# it (round 30: "2028-12-31") every date through events_until's month — at least this month and the 12 after it,
# meeting.window_months — and never fewer than `months_ahead` (whichever list is longer: recurring_events)
RECURRING_AHEAD = 6
RECURRING_AHEAD_MAX = 24
RECURRING_KEEP_PAST_DAYS = 90  # dates of the last 90 days stay in events.json (past: true) so calendar
                               # subscribers keep them, like the committee meetings in the .ics feed
RECURRING_KEY_MAX = 32        # "ev-recurring-<key>-<date>" anchors stay within committee.js slugify()'s 60 characters
# A cancelled event (since round 37: content/events `cancelled: true` → extra.cancelled) that is over stays in
# events.json `cancelled` this many days — the calendar feeds keep its STATUS:CANCELLED entry as long as they keep
# any event that is over (src/pages/events-ics.11ty.js KEEP_PAST_DAYS) — and never takes a PAST_EVENTS_KEEP place.
CANCELLED_KEEP_PAST_DAYS = 90

# raw source → labels on the /status/ page (order = order shown)
SOURCES: list[tuple[str, str, str]] = [
    ("drive", "Google Drive (committee uploads)", "Google Drive (archivos del comité)"),
    ("announcements", "Bulletin (content/bulletin)", "Boletín (content/bulletin)"),
    ("manual_events", "Events (content/events)", "Eventos (content/events)"),
    ("articles", "Grapevine & La Viña articles", "Artículos de Grapevine y La Viña"),
    ("writers_archive", "Texas writers archive (content/archive)", "Archivo de escritores de Texas (content/archive)"),
    ("editorial", "Editorial themes (upcoming issues)", "Temas editoriales (próximos números)"),
    ("pdfs", "Document library (Grapevine, La Viña and AA)", "Biblioteca de documentos (La Viña, Grapevine y AA)"),
    ("youtube", "YouTube videos", "Videos de YouTube"),
    ("podcasts", "Podcasts", "Pódcasts"),
    ("instagram", "Instagram posts", "Publicaciones de Instagram"),
    ("weekly_open", "Grapevine Weekly Open meeting", "Reunión Grapevine Weekly Open"),
    ("events_external", "GV/LV event calendars", "Calendarios de eventos de GV/LV"),
    ("area_emails", "The Area's e-mails (NETA 65's Mailchimp archive)", "Correos del Área (archivo de Mailchimp de NETA 65)"),
    ("group_emails", "The committee's e-mails (Google Group)", "Correos del comité (grupo de Google)"),
    ("shop", "Book of the Month, prices, books & specialty items",
     "Libro del mes, precios, libros y artículos especiales"),
    ("audio_project", "Record your story by phone (Grapevine & La Viña)",
     "Graba tu historia por teléfono (La Viña y Grapevine)"),
    ("meetings", "Grapevine meetings (our Area and nearby)", "Reuniones de Grapevine (nuestra Área y cercanas)"),
    ("quote", "Daily quote", "Cita del día"),
]

# Canonical key order of a site item. `last_seen` is deliberately NOT here: it only serves the sync
# modules (gone-detection) and would make every item change in git once a week.
ITEM_KEYS = ("id", "source", "kind", "url", "title", "summary", "lang", "date", "first_seen",
             "image", "tags", "category", "status", "extra")
DROP_KEYS = ("last_seen",)

# Fixed (human) Spanish for the default meeting note in config/site.yml → no machine translation.
DEFAULT_NOTE_ES = {
    "All AA members are welcome to attend. No registration required.":
        "Todos los miembros de AA son bienvenidos. No se requiere inscripción.",
}

MONTHS_EN = ("January", "February", "March", "April", "May", "June", "July", "August", "September",
             "October", "November", "December")
MONTHS_ES = ("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre",
             "Octubre", "Noviembre", "Diciembre")
_MONTH_WORDS = {m.lower() for m in MONTHS_EN + MONTHS_ES} | {"setiembre"}

WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
WEEKDAYS_EN = ("Mondays", "Tuesdays", "Wednesdays", "Thursdays", "Fridays", "Saturdays", "Sundays")
WEEKDAYS_ES = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábados", "Domingos")
TZ_NAMES = {   # IANA zone → (English, Spanish)
    "America/New_York": ("Eastern", "hora del Este"), "America/Chicago": ("Central", "hora del Centro"),
    "America/Denver": ("Mountain", "hora de la Montaña"), "America/Phoenix": ("Mountain", "hora de la Montaña"),
    "America/Los_Angeles": ("Pacific", "hora del Pacífico"),
}

# "#alcoholicsanonymous #aa #twelvesteps …" walls at the end of podcast/video descriptions
_HASHTAG_WALL = re.compile(r"(?:(?<=\s)|^)#\w+(?:[\s,]+#\w+){2,}\s*(?:…|\.\.\.)?")


# =========================================================================== small helpers
def ts(v: Any) -> float | None:
    """ISO date/datetime → POSIX seconds (date-only = noon UTC, like the templates)."""
    if not v:
        return None
    s = str(v).strip()
    if re.fullmatch(r"\d{4}-\d{2}", s):
        s += "-01"
    d = parse_iso(s)
    if d is None:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.timestamp()


def fix_title(s: Any) -> str:
    """Decode leftover %XX escapes from file names ('La-Vin%CC%83a' → 'La-Viña'), NFC-normalize."""
    t = str(s or "")
    if re.search(r"%[0-9A-Fa-f]{2}", t):
        try:
            t = unquote(t)
        except Exception:
            pass
    return clean_text(unicodedata.normalize("NFC", t))


def strip_hashtag_wall(s: str) -> str:
    """Remove runs of 3+ hashtags (SEO lists in podcast/video descriptions) from a teaser."""
    if "#" not in (s or ""):
        return s or ""
    out = clean_text(_HASHTAG_WALL.sub(" ", s))
    return re.sub(r"\s+([.,;:!?…])", r"\1", out)


def prep(raw_item: dict) -> dict:
    """Copy a raw item into canonical key order (+ light clean-up); never mutates the raw data."""
    it = copy.deepcopy(raw_item)
    out = {k: it.get(k) for k in ITEM_KEYS}
    for k, v in it.items():            # keep any extra top-level fields a module added
        if k not in out and k not in DROP_KEYS:
            out[k] = v
    out["lang"] = out.get("lang") or "und"
    out["title"] = T.fix_season_episode(fix_title(out.get("title")), "es" if out["lang"] == "es" else "en")
    out["summary"] = strip_hashtag_wall(clean_text(out.get("summary") or ""))
    out["tags"] = list(out.get("tags") or [])
    out["status"] = out.get("status") or "ok"
    out["extra"] = out.get("extra") if isinstance(out.get("extra"), dict) else {}
    return out


def live(items: Iterable[dict]) -> list[dict]:
    return [i for i in items if isinstance(i, dict) and i.get("id") and i.get("status", "ok") != "gone"]


def is_cover(it: dict) -> bool:
    """A magazine's front cover from the committee's Drive (drive.cover_of → extra.cover {pub, year, month, issue,
    months, key}). Its title and album are written by rule in both languages (local_fields — never machine-translated),
    it is "New" only as a recent issue (Ctx.is_new), What's New lists the covers of a magazine added on one day as ONE
    entry (plan_whatsnew → cover_news). The same test as community.js isCover and send_digest.is_cover."""
    c = (it.get("extra") or {}).get("cover")
    return it.get("source") == "drive" and isinstance(c, dict) and c.get("pub") in COVER_MAG


def committee_photo(it: dict) -> bool:
    """A photo or video of the committee's own albums on Drive (photos/ — a loose file in other/ too: the photos
    committee.js isPhotoItem shows on /photos/), not a magazine cover. Its title is the file's name and its album the
    Drive folder's: the committee's own names, never machine-translated (a model turned "International-Equivalent"
    into "International-Equivallent" and "2026 Displays" into "2026 Pantallas", shown unmarked on /es/photos/ as
    alt text and album names) — name_fields. A flyer's or a document's title is still translated."""
    return (it.get("source") == "drive" and it.get("kind") in ("photo", "video_file")
            and it.get("category") in ("photos", "other", None, "") and not is_cover(it))


def sort_newest(items: list[dict]) -> list[dict]:
    return sorted(items, key=lambda i: (ts(i.get("date")) or ts(i.get("first_seen")) or 0.0, i["id"]), reverse=True)


def sort_episodes(items: list[dict], cfg: dict) -> list[dict]:
    """Podcast episodes newest first (sort_newest), and episodes that came out at the same moment in the order of
    config sources.podcasts — so far AA Grapevine's Podcast and La Viña's open meeting both came out on Mondays at
    00:15 Eastern: the first show (Home's featured one) comes first, not whichever show's id sorts last. (The pages then
    put the page's language first among one day's episodes: eleventy/filters/media.js episodeOrder.)"""
    shows = [s for s in ((cfg.get("sources") or {}).get("podcasts") or []) if isinstance(s, dict)]
    rank = {str(s.get("key")): n for n, s in enumerate(shows)}

    def show_rank(i: dict) -> int:
        return rank.get(str(i.get("category") or (i.get("extra") or {}).get("show") or ""), len(rank))
    # (a stable sort: episodes of one show at the same moment keep sort_newest's order)
    return sorted(sort_newest(items),
                  key=lambda i: (-(ts(i.get("date")) or ts(i.get("first_seen")) or 0.0), show_rank(i)))


def city_state(location: str | None) -> tuple[str | None, str | None]:
    """A place's city and state as written (geo.city_state: the last "City, ST" at its end — since round 39 the same
    reader as the content/events files')."""
    return geo_city_state(location)


def safe_each(items: Iterable[dict], fn: Callable[[dict], Any], what: str) -> list:
    """Apply fn to every item; one bad item is logged and skipped, never fatal."""
    out = []
    for it in items:
        try:
            r = fn(it)
        except Exception as e:
            log.warning("skipped %s %s: %s: %s", what, (it or {}).get("id"), type(e).__name__, e)
            continue
        if r is not None:
            out.append(r)
    return out


def issue_label(pub: str | None, key: str | None, raw_label: str | None = None) -> dict | None:
    """Magazine issue label in both languages, written locally (never machine-translated):
    Grapevine is monthly ("October 2026" / "Octubre 2026"); La Viña is bimonthly with the first
    month as key ("2026-09" → "September / October 2026" / "Septiembre / Octubre 2026")."""
    m = re.fullmatch(r"(\d{4})-(\d{2})", str(key or ""))
    if not m or not 1 <= int(m.group(2)) <= 12:
        return None
    y, mo = int(m.group(1)), int(m.group(2))
    named = [w for w in re.findall(r"[^\W\d_]+", (raw_label or "").lower()) if w in _MONTH_WORDS]
    bimonthly = len(named) >= 2 or (len(named) != 1 and pub == "lv" and mo % 2 == 1)
    if bimonthly and mo < 12:
        return {"en": f"{MONTHS_EN[mo - 1]} / {MONTHS_EN[mo]} {y}", "es": f"{MONTHS_ES[mo - 1]} / {MONTHS_ES[mo]} {y}"}
    return {"en": f"{MONTHS_EN[mo - 1]} {y}", "es": f"{MONTHS_ES[mo - 1]} {y}"}


class Ctx:
    """Everything one build needs (clock, config, raw data)."""

    def __init__(self, offline: bool = False):
        self.cfg = load_config()
        self.raw_problems: dict[str, str] = {}
        # config site.timezone — Central when it is missing or not a time zone (common.zone_or_central): a typo
        # there must not stop the daily update (it is a Settings problem in the run summary)
        site = self.cfg.get("site") if isinstance(self.cfg.get("site"), dict) else {}
        tz_name = site.get("timezone")
        self.tz = zone_or_central(tz_name)
        if tz_name not in (None, "") and str(tz_name) != self.tz.key:
            log.error("config/site.yml site.timezone “%s” is not a time zone — Central time is used", tz_name)
            self.raw_problems["timezone"] = (f"config/site.yml site.timezone: “{clean_text(str(tz_name))[:60]}” is not "
                                             "a time zone like \"America/Chicago\" — Central time is used")
        self.now = datetime.now(timezone.utc).replace(microsecond=0)
        self.now_ts = self.now.timestamp()
        self.today_local = self.now.astimezone(self.tz).date()
        self.offline = offline
        self.raw: dict[str, dict] = {}
        # raw items (and events) this build left out because they are not in a form it can read — source (or
        # "events": an event made from the settings) → what was left out (note_item: the log, the source's notes on
        # /status/, status.json problems.items → the run summary's "Items left out")
        self.item_notes: dict[str, list[str]] = {}
        # the site files whose builder failed this build → what happened (kept_site_file: the last build's file is
        # kept; build_status fails their source's row)
        self.site_file_errors: dict[str, str] = {}
        # raw files that exist but could not be read — or that are missing while the last build had items from
        # them (raw_missing): the site keeps what the last build made of them (carry_unreadable) and their row on
        # /status/ says so (build_status)
        self.unreadable: set[str] = set()
        self.raw_missing: set[str] = set()
        # … of those, the ones whose file a FAILED update wrote again with nothing in it (no success since it went
        # missing): source → that update's error
        self.missing_failed: dict[str, str] = {}
        self.births: dict[str, float] = {}
        # "gv:2026-10" — magazine issues seen on a hub (current issues): the articles `issues` entries with a `hub`.
        # Since round 49 that map also holds issues known only from the archive ("source": "archive" — newer than the
        # hub's issue, so the site can show their cover): those are not counted here, their stories stay back catalogue
        self.hub_issues: set[str] = set()
        self.feeds: list[dict] = []            # health of each sources.ics_feeds entry (→ status.json `feeds`)
        self.feed_requests = 0                 # requests made to .ics feeds this run (one per feed at most)
        # bulletin posts whose `publish` day is still to come (build_announcements → status.json `scheduled`)
        self.scheduled: list[dict] = []
        # the usable config/site.yml `recurring_events:` entries (recurring_specs, set by recurring_events):
        # build_events matches dated Drive flyers and outside calendars' listings to their dates
        self.series: list[dict] = []

    # ---------------------------------------------------------------- raw loading
    def load_raw(self, previous: Any = None) -> None:
        """Read every source's raw file. `previous` = the last build's status.json: a raw file that is missing
        although that build had items from the source (a merge or a clean-up deleted it, or a person did to read
        the source again from scratch) keeps the last build's items too, until the source's next update writes the
        file again with items — a FAILED update that writes it with nothing in it (common.run_module's failure mark,
        or a module's ok=false save, with no earlier file to start from) changes nothing; a source with nothing
        before (a new one) starts empty, "not run yet"."""
        had = {r.get("source"): r for r in ((previous or {}).get("sources") or []) if isinstance(r, dict)} \
            if isinstance(previous, dict) and previous.get("fixture") is not True else {}
        for name, *_ in SOURCES:
            p = RAW_DIR / f"{name}.json"
            env = {"source": name, "updated": None, "ok": False, "error": None, "stats": {}, "items": []}
            count = (had.get(name) or {}).get("count")
            had_items = isinstance(count, int) and not isinstance(count, bool) and count > 0
            if not p.exists():
                if had_items:
                    self.raw_problems[name] = f"missing: data/raw/{name}.json (the last build had {count} item(s))"
                    self.unreadable.add(name)
                    self.raw_missing.add(name)
                    log.error("raw file %s is missing — the site keeps the last build's %d item(s) of it", p.name,
                              count)
                else:
                    self.raw_problems[name] = "missing"
            else:
                try:
                    with open(p, encoding="utf-8") as f:
                        data = json.load(f)
                    if not isinstance(data, dict) or not isinstance(data.get("items", []), list):
                        raise ValueError("not a raw envelope")
                    env.update(data)
                    env["items"] = [i for i in data.get("items", []) if isinstance(i, dict) and i.get("id")]
                    # an item whose details (`extra`) are not a mapping — no module writes one, so a bad hand edit
                    # or merge: left out and named, never a crash of the whole build (review N2-8)
                    odd = [str(i["id"]) for i in env["items"] if not isinstance(i.get("extra"), (dict, type(None)))]
                    if odd:
                        env["items"] = [i for i in env["items"] if isinstance(i.get("extra"), (dict, type(None)))]
                        self.note_item(name, f"data/raw/{name}.json: {len(odd)} item(s) left out — their details "
                                             f"(extra) are not a mapping: {', '.join(odd[:5])}"
                                             f"{', …' if len(odd) > 5 else ''}")
                    if had_items and env.get("ok") is not True and not env.get("updated") and not live(env["items"]):
                        # never a success and nothing in it, while the last build had items: the file went missing and
                        # the update since did not work — still missing its data (the last build's items stay)
                        self.raw_problems[name] = (f"missing: data/raw/{name}.json holds nothing since it went missing "
                                                   f"(the last build had {count} item(s))")
                        self.unreadable.add(name)
                        self.raw_missing.add(name)
                        self.missing_failed[name] = clean_text(str(env.get("error") or "")) or "failed"
                        log.error("raw file %s holds nothing since it went missing (its update failed: %s) — the site "
                                  "keeps the last build's %d item(s) of it", p.name, self.missing_failed[name], count)
                        env = {"source": name, "updated": None, "ok": False, "error": None, "stats": {}, "items": []}
                    else:
                        # The run's times: a raw file whose content did not change is not written again
                        # (common.save_raw), so its `attempted` — and, once it has worked, its `updated` — come from this
                        # run (common.RUN_STAMPS) or the last status.json, whichever is newest: status.json keeps them
                        # from run to run.
                        last_row = had.get(name) or {}
                        times = {"attempted": last_row.get("attempted"),
                                 "updated": last_row.get("updated") if env.get("updated") else None}
                        env = with_run_stamps(p, env, times)
                except Exception as e:
                    self.raw_problems[name] = f"unreadable: {type(e).__name__}: {e}"[:200]
                    self.unreadable.add(name)
                    log.error("raw file %s is unreadable (%s) — the site keeps the last build's data for it",
                              p.name, e)
            self.raw[name] = env
            # The source's first harvest: the stable `first_harvest` stamp (common.save_raw); older
            # envelopes without it fall back to the oldest first_seen.
            firsts = [t for t in (ts(i.get("first_seen")) for i in env["items"]) if t]
            fh = ts(env.get("first_harvest"))
            cands = ([fh] if fh else []) + firsts
            if cands:
                self.births[name] = min(cands)
        iss = (self.raw.get("articles") or {}).get("issues")
        rows = iss.values() if isinstance(iss, dict) else iss if isinstance(iss, list) else []
        # only the entries a hub listed (`hub` — articles.py): an archive-only entry (round 49) must not turn its
        # stories into news (back_catalog)
        self.hub_issues = {f"{r.get('publication')}:{r.get('key')}" for r in rows
                           if isinstance(r, dict) and r.get("publication") and r.get("key") and r.get("hub")}
        loaded = {k: len(v["items"]) for k, v in self.raw.items() if v["items"]}
        log.info("raw items: %s%s", loaded, f"  (problems: {self.raw_problems})" if self.raw_problems else "")

    def note_item(self, source: str, text: str) -> None:
        """An item (or event) this build left out because it is not in a form it can read: logged, and listed
        (item_notes → the source's notes on /status/, status.json problems.items → the run summary)."""
        log.warning("%s", text)
        notes = self.item_notes.setdefault(source, [])
        if text not in notes and len(notes) < 20:
            notes.append(text[:300])

    def items(self, name: str) -> list[dict]:
        """The live items of a raw source. "drive" leaves out the booth folder's files (category "booth"): they
        belong to the booth display alone (booth_items → build_booth → booth.json) and so never reach another
        site file — the Documents page (drive.json), the bulletin, the events and a series' flyers, the photo albums,
        What's New, the monthly digest, the search."""
        items = live(self.raw.get(name, {}).get("items", []))
        if name == "drive":
            return [i for i in items if i.get("category") != BOOTH.BOOTH_CATEGORY]
        return items

    def booth_items(self) -> list[dict]:
        """The live Drive files of the booth folder (drive.py: category "booth", `extra.booth`)."""
        return [i for i in live(self.raw.get("drive", {}).get("items", []))
                if i.get("category") == BOOTH.BOOTH_CATEGORY]

    # ---------------------------------------------------------------- dates
    def effective_ts(self, it: dict, source: str | None = None) -> float | None:
        """The date an item became news: its publish date; for future-dated items (next month's
        magazine issue) and undated items the day we found it — but only if found after the
        source's first harvest (so launch day isn't 3,000 "new" items). The crawler already dates
        PDFs it saw appear on a known page, so an undated PDF is never news by itself.
        A bulletin post scheduled for a later day (`extra.publish`: content/bulletin `publish:`, Drive
        "(from …)") is news from the start of that day (Central) at the earliest — What's New, the feed,
        the "New" badge and the monthly digest all count it then, whatever its `date` says."""
        d = ts(it.get("date"))
        if d is not None and d <= self.now_ts + 86400:
            base = d
        elif source == "pdfs":
            return None
        else:
            base = self.found_ts(it, source)
        publish = (it.get("extra") or {}).get("publish") if it.get("kind") == "announcement" else None
        start = self.day_start_ts(publish) if publish else None
        if start is None:
            return base
        return start if base is None else max(base, start)

    def day_start_ts(self, ymd: Any) -> float | None:
        """00:00 in the site's time zone (Central) on a 'YYYY-MM-DD' day, as POSIX seconds; None otherwise."""
        try:
            d = date.fromisoformat(str(ymd)[:10])
        except ValueError:
            return None
        return datetime(d.year, d.month, d.day, tzinfo=self.tz).timestamp()

    def found_ts(self, it: dict, source: str | None = None) -> float | None:
        """first_seen, but only when the item appeared AFTER its source's first harvest (the very
        first sync finds everything at once — that is not news). Committee-written items always count."""
        fs = ts(it.get("first_seen"))
        if not fs:
            return None
        birth = self.births.get(source or "")
        if it.get("source") == "committee" or birth is None or fs > birth + 2 * 86400:
            return min(fs, self.now_ts)
        return None

    def back_catalog(self, it: dict) -> bool:
        """A magazine story of an issue that articles.py found only in the site's archive
        (its issue was never the current one on a hub while we watched). Real stories, shown on
        /read/ and in the spotlight — but not "news": they stay out of What's New and get no
        "New" badge, so the first archive backfill does not flood the feed with months of stories.
        That holds for a NEWER issue the archive shows before the hub does too (round 49: January 2027
        on December 7): its archive-only `issues` entry carries no `hub`, so it is not in hub_issues
        and its stories become news only once a hub lists the issue."""
        if it.get("kind") != "article" or not self.hub_issues:
            return False
        ex = it.get("extra") or {}
        pub, key = ex.get("publication") or it.get("category"), ex.get("issue_key")
        return bool(pub and key) and f"{pub}:{key}" not in self.hub_issues

    def is_new(self, it: dict, source: str | None = None) -> bool:
        if it.get("kind") in NEVER_NEW_KINDS or self.back_catalog(it):
            return False
        if it.get("kind") == "email":
            # one of the Area's e-mails (since round 51 in What's New too) or of the committee's (round 64): sent today or
            # in the 6 days before, Central time — /bulletin/'s rule (area_email_new), so area_emails.json,
            # group_emails.json and whatsnew.json say the same
            return area_email_new(self, it)
        if is_cover(it):
            # a magazine cover: "New" while the site has had it for less than NEW_DAYS (found_ts: never the first
            # harvest) AND it is a recent issue — its issue began at most COVER_ISSUE_DAYS before that day, or later.
            # The back catalogue (the 2015 … covers the owner uploads with it) is never new; a cover whose month is
            # unknown neither.
            f = self.found_ts(it, source)
            key = str(it["extra"]["cover"].get("key") or "")
            issue = ts(f"{key}-01") if re.fullmatch(r"\d{4}-\d{2}", key) else None
            return bool(f is not None and issue is not None and self.now_ts - f < NEW_DAYS * 86400
                        and issue >= f - COVER_ISSUE_DAYS * 86400)
        if it.get("kind") == "event":               # "new" = newly announced, not "happening soon"
            if it.get("category") in SCHEDULED_EVENT_CATEGORIES or (it.get("extra") or {}).get("past"):
                return False
            f = self.found_ts(it, source)
            return bool(f and self.now_ts - f < NEW_DAYS * 86400)
        e = self.effective_ts(it, source)
        return bool(e is not None and self.now_ts - e < NEW_DAYS * 86400 and e <= self.now_ts + 86400)


# =========================================================================== collections
def simple(ctx: Ctx, source: str, kinds: tuple[str, ...] | None = None, exclude: tuple[str, ...] = (),
           skip: Callable[[dict], bool] | None = None) -> list[dict]:
    items = [i for i in ctx.items(source) if (not kinds or i.get("kind") in kinds) and i.get("kind") not in exclude]
    if skip is not None:
        before = len(items)
        items = [i for i in items if not skip(i)]
        if before != len(items):
            log.info("%s: %d item(s) left out on purpose", source, before - len(items))
    items = safe_each(items, prep, source)
    dropped = [i["id"] for i in items if not i["title"]]
    if dropped:
        log.warning("%s: %d item(s) without a title skipped: %s", source, len(dropped), dropped[:5])
    return sort_newest([i for i in items if i["title"]])


def closed_form(it: dict) -> bool:
    """A Google Form that no longer accepts answers — never promote a closed sign-up."""
    return it.get("kind") == "form" and (it.get("extra") or {}).get("form_closed") is True


SCHEDULED_MAX = 20           # scheduled bulletin posts listed in status.json (soonest first)


def build_announcements(ctx: Ctx) -> list[dict]:
    """The bulletin (content/bulletin + the Drive "bulletin" folder): pinned first, then newest. A post
    past its `expires` day is left out; so is one whose `publish` day (content/bulletin `publish:`, Drive
    "(from …)") has not come yet in Central time — it never reaches the site data before that day (not
    the bulletin, What's New, the feed or the search); it is listed in ctx.scheduled (status.json
    `scheduled`, the run summary) instead, and appears with the first update of its day (the morning
    refresh). A published post keeps `extra.publish`: Ctx.effective_ts dates its news from that day."""
    raw = [i for i in ctx.items("announcements") if i.get("kind") == "announcement"]
    raw += [i for i in ctx.items("drive") if i.get("kind") == "announcement"]
    items = safe_each(raw, prep, "announcement")
    today = ctx.today_local.isoformat()
    kept = []
    for it in items:
        exp = it["extra"].get("expires")
        if exp and str(exp)[:10] < today:
            continue
        publish = str(it["extra"].get("publish") or "")[:10]
        if publish and publish > today:
            ex = it["extra"]
            ctx.scheduled.append({"publish": publish, "title": it.get("title") or "", "source": it.get("source"),
                                  "file": ex.get("file") or ex.get("name") or ""})
            continue
        it["extra"].setdefault("body_md", it.get("summary") or "")
        it["extra"]["pinned"] = bool(it["extra"].get("pinned"))
        kept.append(it)
    kept.sort(key=bulletin_order)
    return kept


def bulletin_order(it: dict) -> tuple:
    """The bulletin's order: pinned first, then newest."""
    return (0 if (it.get("extra") or {}).get("pinned") else 1,
            -(ts(it.get("date")) or ts(it.get("first_seen")) or 0.0), str(it.get("id")))


# --------------------------------------------------------------------------- events
def _local_iso(day: str, hhmm: str | None, tz: ZoneInfo) -> str | None:
    try:
        h, m = (int(x) for x in str(hhmm).split(":")[:2])
        d = date.fromisoformat(day[:10])
        return to_iso(datetime(d.year, d.month, d.day, h, m, tzinfo=tz))
    except Exception:
        return None


# A committee meeting with a guest speaker (config/site.yml `meeting: speakers:`): its summary names the speaker and
# the topic, and says until when the speaker talks — the words of the web pages' calendar text (src/_i18n/
# committee.json committee.meeting.speaker / speaker_until; a unit test keeps the two in step).
_SPEAKER = {"en": "Guest speaker: {name}", "es": "Orador(a) invitado(a): {name}"}
_SPEAKER_UNTIL = {"en": "The guest speaker's part ends by {until}; then coming events, workshop requests, special offers, "
                        "magazine topics and GVR and RLV sharing until {end}.",
                  "es": "La charla de la persona invitada termina a más tardar a las {until}; luego, hasta las {end}, "
                        "eventos próximos, solicitudes de talleres, ofertas especiales, temas de las revistas y lo que "
                        "comparten los RLV y GVR."}


def _meeting_clock(hm: tuple[int, int], lang: str) -> str:
    """(19, 30) → "7:30 PM" / "7:30 p. m." (the summary's own words: plain spaces, as clean_text leaves them)."""
    h, m = hm
    half = ("AM", "PM") if lang == "en" else ("a. m.", "p. m.")
    return f"{(h % 12) or 12}:{m:02d} {half[h >= 12]}"


def speaker_sentences(speaker: dict | None, until: tuple[int, int] | None, end: tuple[int, int], lang: str) -> str:
    """A committee meeting's guest speaker in a sentence or two (its summary), "" without one: "Guest speaker: Rick
    W. — “From NETA 65 to the Conference table: …”. The guest speaker's part ends by 7:30 PM; then coming events,
    workshop requests, special offers, magazine topics and GVR and RLV sharing until 8:00 PM."
    The name and the topic only — the service position is in extra.speaker. (A name alone gets no period of its
    own: it ends in its initial's — "Guest speaker: Rick W.")"""
    if not speaker:
        return ""
    topic = speaker["topic"][lang]
    out = _SPEAKER[lang].format(name=speaker["name"]) + (f" — “{topic}”." if topic else "")
    if until:
        out += " " + _SPEAKER_UNTIL[lang].format(until=_meeting_clock(until, lang), end=_meeting_clock(end, lang))
    return out


def committee_meetings(ctx: Ctx, months_ahead: int | None = None) -> list[dict]:
    """The monthly committee meeting on every date the web pages list — this month and the months after it through
    config/site.yml `events_until`'s month (at least the 12 after it), not over yet (meeting.window_meetings with
    months_ahead None: meeting.window_months on the build's clock and settings — the months of committee.js
    normalizeEvents, whose meetingMonthsAhead works out the same number; on Nov 13, 2026 with "2028-12-31": 26
    dates, Nov 18, 2026 … Dec 20, 2028. The pages take each date's flyer from here, so a date they list but this
    left out would show none) — fixed human text in both languages. How to join is the settings' (`online_url` —
    an older `zoom_url` still counts —, `meeting_id`, `passcode`); a date with a guest speaker (meeting_speakers)
    names them in its summary and in extra.speaker {name, position, topic} (both languages; never `confirmed`); its
    flyer is the newest committee Drive flyer `flyer_match` finds for that date (pick_flyer: one named with the
    meeting's month — "January 2027 Committee Meeting - guest speaker" — else the undated one), from the flyers/
    folder only (the meeting's slides in slides/ are no flyer)."""
    site, mt = ctx.cfg.get("site", {}) or {}, ctx.cfg.get("meeting", {}) or {}
    platform = clean_text(mt.get("platform")) or "Zoom"
    committee = site.get("committee") or "Grapevine / La Viña Committee"
    committee_es = site.get("committee_es") or "Comité de Grapevine / La Viña"
    note = clean_text(mt.get("note"))
    note_es = clean_text(mt.get("note_es")) or DEFAULT_NOTE_ES.get(note, "")
    machine: list[str] = []
    if note and not note_es:   # the committee changed the note but gave no Spanish → translate it
        r = T.get_translator().translate([note], "en", "es")[0]
        note_es, machine = (r[0], ["es"]) if r[0] and r[1] else (note, [])
    title = {"en": f"{committee} Meeting", "es": f"Reunión del {committee_es}"}
    summary = {"en": clean_text(f"Our monthly committee meeting on {platform}. {note}"),
               "es": clean_text(f"Nuestra reunión mensual del comité por {platform}. {note_es}")}
    speakers, _notes = meeting_speakers(mt)                  # (the notes: build_events → problems.meeting)
    until, _notes = speaker_until(mt)
    end = meeting_rule(mt).span()[1]
    flyer_re, _note = _flyer_pattern(mt.get("flyer_match"))
    flyers = series_flyers(ctx, flyer_re, category="flyers")
    out = []
    for m in window_meetings(now=ctx.now, cfg=ctx.cfg, months_ahead=months_ahead):   # the build's clock and settings
        sp = speakers.get(m["ymd"])
        text = {lang: clean_text(f"{summary[lang]} {speaker_sentences(sp, until, end, lang)}") for lang in LANGS}
        fly = pick_flyer(flyers, m["ymd"])
        out.append({
            "id": f"ev:committee:{m['ymd']}", "source": "committee", "kind": "event", "url": COMMITTEE_MEETING_PATH,
            "title": title["en"], "summary": text["en"], "lang": "en", "date": m["start"],
            "first_seen": None, "image": None, "tags": ["committee"],
            "category": "committee", "status": "ok",
            "extra": {"start": m["start"], "end": m["end"], "all_day": False, "location": platform,
                      "online_url": mt.get("online_url") or mt.get("zoom_url") or None,
                      "meeting_id": mt.get("meeting_id"), "passcode": mt.get("passcode") or None,
                      "flyer_url": fly["url"] if fly else None,
                      "flyer_thumb": fly["thumb"] if fly else None, "city": None, "state": None, "recurring": True,
                      **({"speaker": {k: sp[k] for k in ("name", "position", "topic")}} if sp else {})},
            "i18n": {"title": dict(title), "summary": text},
            "machine": list(machine), "is_new": False, "_fixed_i18n": True,
        })
    return out


# --------------------------------------------------------------------------- recurring events (config)
# The repeat line uses the SAME words as the committee meeting's line ("Every third Wednesday of the
# month"): src/_i18n/committee.json `committee.rule` and `committee.ord.*` (a unit test keeps the two
# in step). The web pages build the line themselves from `extra.rule`, with those strings and the
# browser's clock format (eleventy/filters/committee.js recurrenceText); this copy is the fallback.
_RULE = {"en": "Every {ord} {weekday} of the month", "es": "Cada {ord} {weekday} del mes"}
_ORD_WORDS = {"en": {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", -1: "last"},
              "es": {1: "primer", 2: "segundo", 3: "tercer", 4: "cuarto", 5: "quinto", -1: "último"}}
_DAY_NAMES = {"en": ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"),
              "es": ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")}
_NB = "\u00a0"      # Spanish "8:00 p. m.": no-break spaces (esMeridiem in eleventy.config.js)
_THIN = "\u2009"    # "7:00 – 8:00 PM": the browser's time ranges put thin spaces around the dash


def clock_range(start: tuple[int, int], end: tuple[int, int], lang: str) -> str:
    """The time range as the site's pages write it (Intl formatRange, en-US / es-US):
    (17, 0), (20, 0) → "5:00 – 8:00 PM" / "5:00–8:00 p. m."; when the half of the day changes,
    "11:00 AM – 1:00 PM" / "11:00 a. m. – 1:00 p. m." (thin spaces around the dash)."""
    def hm(h: int, m: int) -> str:
        return f"{(h % 12) or 12}:{m:02d}"

    dash = f"{_THIN}–{_THIN}"
    if lang == "es":
        a, b = (f"a.{_NB}m." if h < 12 else f"p.{_NB}m." for h in (start[0], end[0]))
        return f"{hm(*start)}–{hm(*end)}{_NB}{b}" if a == b else f"{hm(*start)}{_NB}{a}{dash}{hm(*end)}{_NB}{b}"
    a, b = ("AM" if h < 12 else "PM" for h in (start[0], end[0]))
    return f"{hm(*start)}{dash}{hm(*end)} {b}" if a == b else f"{hm(*start)} {a}{dash}{hm(*end)} {b}"


def recurrence_label(rule: MonthlyRule) -> dict[str, str]:
    """Hand-written, both languages (never machine-translated), worded like the committee meeting's line:
    "Every second Saturday of the month · 5:00 – 8:00 PM" / "Cada segundo sábado del mes · 5:00–8:00 p. m."."""
    start, end = rule.span()
    n, wd = rule.week_of_month, rule.weekday
    return {lang: _RULE[lang].format(ord=_ORD_WORDS[lang][n], weekday=_DAY_NAMES[lang][wd])
            + f" · {clock_range(start, end, lang)}" for lang in ("en", "es")}


def rule_fields(rule: MonthlyRule) -> dict[str, Any]:
    """`extra.rule` of a recurring event: the rule in the shape of config/site.yml `meeting:` (week_of_month,
    English weekday, start / end as "HH:MM" — the end as actually used), so the web pages write the repeat
    line with the committee meeting's own helpers (eleventy/filters/committee.js recurrenceText)."""
    (sh, sm), (eh, em) = rule.span()
    return {"week_of_month": rule.week_of_month, "weekday": WEEKDAYS[rule.weekday],
            "start": f"{sh:02d}:{sm:02d}", "end": f"{eh:02d}:{em:02d}"}


def _bilingual(en: str, es: str, title: bool = False) -> tuple[dict[str, str], list[str]]:
    """The committee's own words in both languages. When only one language was written, the other is
    machine-translated (→ its language in `machine`); if that is not possible right now, the original
    shows in both (and the next run tries again)."""
    if en and es or not (en or es):
        return {"en": en, "es": es}, []
    src, tgt = ("en", "es") if en else ("es", "en")
    text = en or es
    out, machine = text, []
    try:
        r = T.get_translator().translate([text], src, tgt)[0]
        if r[0]:
            out = T.title_case_en(r[0]) if (title and tgt == "en" and r[1]) else r[0]
            machine = [tgt] if r[1] and r[0] != text else []
    except Exception as e:           # translation trouble never stops the calendar
        log.warning("recurring event text not translated (%s: %s) — shown as written", type(e).__name__, e)
    return {src: text, tgt: out}, machine


def _recurring_url(v: Any, site_path: bool = False) -> str | None:
    """A web address from the settings ("www.…" gets its https://), else None. `site_path`: a page of this site
    counts too ("/meetings/#grapevine-meeting" — the pages give it the language and the site's address)."""
    s = clean_text(v)
    if not s:
        return None
    if site_path and re.match(r"^/(?![/\\])\S*$", s):
        return s
    if re.match(r"(?i)^www\.", s):
        s = "https://" + s
    return s if re.match(r"(?i)^https?://[^\s/]+\.[^\s]+$", s) else None


# `meeting_id:` — what people type into the Zoom app (or a phone): "815 9593 1777", "815-9593-1777", a Google Meet
# code "abc-defg-hij". Letters, digits, spaces, dots and dashes; anything else is left out (and noted).
_MEETING_ID = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9 .-]{1,38})[A-Za-z0-9]")


def _flyer_pattern(v: Any) -> tuple[re.Pattern | None, str | None]:
    """`flyer_match:` → (the compiled pattern, None) or (None, a note for the chair). A regular expression,
    capitals ignored, like lavina_weekly_open.flyer_match (a list of them counts too: any one matches). A
    pattern Python cannot read is noted, never a crash; one that matches an empty name (".*", "x?") would
    take any file on the Drive, so it is refused too."""
    if isinstance(v, (list, tuple)):
        v = "|".join(f"(?:{x})" for x in v if clean_text(x))
    if v in (None, ""):
        return None, None
    text = unicodedata.normalize("NFC", str(v))
    try:
        pattern = re.compile(text, re.IGNORECASE)
    except re.error as err:
        return None, f"flyer_match “{text}” is not a pattern the site can read ({err}) — no flyer"
    if pattern.search(""):
        return None, f"flyer_match “{text}” would match every file on the Drive — no flyer"
    return pattern, None


def recurring_specs(ctx: Ctx) -> tuple[list[dict], list[str]]:
    """config/site.yml `recurring_events:` → (valid event settings, problems). Hand-edited settings: an
    entry with a real mistake (no title, a weekday or week that cannot be understood, no start time …)
    is SKIPPED and named in the problems; small slips (an end time that cannot be read, a skip date that
    is not a date or not one of the event's days, a first date — `starts` — that is not a date or not one
    of its days, a link that is not a web address or a page of the site, a `host` that is not neta / lv /
    gv, a `meeting_id` that is not one, a `contact` that is not an e-mail address, a `flyer_match` that
    cannot be read, a cancelled date — `cancelled_dates`, since round 39 — that is not one of its days) are noted but
    the event still shows."""
    raw = ctx.cfg.get("recurring_events")
    if raw is None or raw == "" or raw == []:
        return [], []
    if isinstance(raw, dict):              # a single event written without the leading "- "
        raw = [raw]
    if not isinstance(raw, list):
        return [], ["recurring_events: not understood — it must be a list, each event starting with “- key:”"]
    specs: list[dict] = []
    problems: list[str] = []
    seen: set[str] = set()
    for n, e in enumerate(raw, 1):
        if not isinstance(e, dict):
            problems.append(f"recurring_events entry {n}: not understood (its settings must be indented under "
                            f"“- key:”) — skipped")
            continue
        title_en, title_es = clean_text(e.get("title")), clean_text(e.get("title_es"))
        key = slugify(str(e.get("key") or ""), RECURRING_KEY_MAX).strip("-") if clean_text(e.get("key")) else ""
        if not key and (title_en or title_es):
            key = slugify(title_en or title_es, RECURRING_KEY_MAX).strip("-")
        name = f"recurring_events entry {n} ({key or title_en or title_es or 'no name'})"
        errors: list[str] = []
        notes: list[str] = []
        if not (title_en or title_es):
            errors.append("it needs a title")
        if key in seen:
            errors.append(f"the key “{key}” is used twice (each event needs its own)")
        def given(k: str) -> bool:
            return e.get(k) not in (None, "")

        wom = week_of_month_value(e.get("week_of_month"))
        if wom is None:
            errors.append(f"week_of_month “{e.get('week_of_month')}” must be 1, 2, 3, 4, 5 or -1 (the last one)"
                          if given("week_of_month") else "it needs week_of_month (1–5, or -1 for the last one)")
        wd = weekday_index(e.get("weekday"))
        if wd is None:
            errors.append(f"weekday “{e.get('weekday')}” is not a day of the week" if given("weekday")
                          else "it needs a weekday (like \"saturday\")")
        start = parse_hhmm(e.get("start"), (-1, -1))
        if start == (-1, -1):
            errors.append(f"start time “{e.get('start')}” is not a time like \"17:00\"" if given("start")
                          else "it needs a start time (like \"17:00\")")
        end = parse_hhmm(e.get("end"), (-1, -1))
        if given("end") and end == (-1, -1):
            notes.append(f"end time “{e.get('end')}” is not a time like \"20:00\" — shown as one hour long")
        elif end != (-1, -1) and start != (-1, -1) and end <= start and not overnight(start, end):
            notes.append(f"end time “{e.get('end')}” is not after the start — shown as one hour long")
        if errors:
            problems.append(f"{name}: " + "; ".join(errors) + " — skipped")
            continue
        seen.add(key)
        # A slip like the Sunday, the 1st Saturday or the wrong month would skip nothing: say so
        # (the same check as the committee meeting's own skip_dates — meeting.check_skip_dates).
        skip, skip_notes = check_skip_dates(e.get("skip_dates"), wd, wom)
        notes += skip_notes
        # One date that will not take place (since round 39, review N2-5): `cancelled_dates` — a date of the rule,
        # made as usual and marked cancelled (a notice at its address, "Cancelled" in subscribed calendars), never a
        # skip date as well (it would say "Not held on" too: the cancellation wins)
        cancelled, cancel_notes = check_cancelled_dates(e.get("cancelled_dates"), wd, wom)
        notes += cancel_notes
        both = sorted(set(cancelled) & skip)
        if both:
            notes.append(f"{', '.join(both)} {'is' if len(both) == 1 else 'are'} in skip_dates and in cancelled_dates — "
                         "shown as cancelled (delete it from skip_dates)")
            skip -= set(both)
        # The first date (a series that begins later — the Grapevine Meeting from 2027-01-06): no date before it, not
        # even among the past 90 days the calendar files keep
        starts, starts_notes = check_starts(e.get("starts"), wd, wom)
        notes += starts_notes
        ahead = RECURRING_AHEAD
        if e.get("months_ahead") not in (None, ""):
            try:
                ahead = int(e.get("months_ahead"))
                if not 1 <= ahead <= RECURRING_AHEAD_MAX:
                    raise ValueError
            except (TypeError, ValueError):
                ahead = RECURRING_AHEAD
                notes.append(f"months_ahead “{e.get('months_ahead')}” must be a number from 1 to "
                             f"{RECURRING_AHEAD_MAX} — {RECURRING_AHEAD} used")
        url = _recurring_url(e.get("url"), site_path=True)
        if e.get("url") and not url:
            notes.append(f"url “{e.get('url')}” is not a web address (https://…) or a page of the site (/…) — left out")
        online = _recurring_url(e.get("online_url"))
        if e.get("online_url") and not online:
            notes.append(f"online_url “{e.get('online_url')}” is not a web address (https://…) — left out")
        # Who holds it: our committee (the default), or La Viña / Grapevine themselves (their own event)
        host = event_host(e.get("host"))
        if host is None:
            notes.append(f"host “{e.get('host')}” must be \"neta\" (our committee), \"lv\" (La Viña) or \"gv\" "
                         "(Grapevine) — \"neta\" used")
            host = "neta"
        # The meeting ID people type into the Zoom app — and, when online_url is a Zoom link, the same meeting
        meeting_id = clean_text(e.get("meeting_id"))
        if meeting_id and not _MEETING_ID.fullmatch(meeting_id):
            notes.append(f"meeting_id “{meeting_id}” is not a meeting ID like \"815 9593 1777\" — left out")
            meeting_id = ""
        room = online_room(online)
        digits = re.sub(r"[\s.-]", "", meeting_id)
        if digits.isdigit() and room and re.fullmatch(r"zoom:\d+", room) and room != f"zoom:{digits}":
            notes.append(f"meeting_id “{meeting_id}” is not the meeting online_url opens (Zoom meeting "
                         f"{room[5:]}) — check which one is right")
        # Who to write to about it (an e-mail address: La Viña's workshop → lveditorial@aagrapevine.org) — a line of
        # its own on the card, so it never hides in the three lines of the summary the card shows. A plain e-mail
        # address only: the pages make it a mailto: link, so nothing else gets through (common.EMAIL_ADDRESS — a
        # content/events file's `contact:` takes the same shape, and committee.js checks it too).
        contact = clean_text(e.get("contact")).removeprefix("mailto:")
        if contact and not EMAIL_ADDRESS.fullmatch(contact):
            notes.append(f"contact “{contact}” is not an e-mail address like \"name@example.org\" — left out")
            contact = ""
        flyer_re, flyer_note = _flyer_pattern(e.get("flyer_match"))
        if flyer_note:
            notes.append(flyer_note)
        if notes:
            problems.append(f"{name}: " + "; ".join(notes))
        location = clean_text(e.get("location"))
        city, state = city_state(location)
        specs.append({
            "key": key, "name": name, "title": (title_en, title_es),
            "summary": (clean_text(e.get("summary")), clean_text(e.get("summary_es"))),
            "rule": MonthlyRule(week_of_month=wom, weekday=wd, start=start, end=end if end != (-1, -1) else start,
                                skip=frozenset(skip), starts=starts),
            "ahead": ahead, "location": location or None, "url": url, "online_url": online,
            "platform": platform_of(online), "meeting_id": meeting_id or None, "contact": contact or None,
            "host": host, "flyer_re": flyer_re, "cancelled": cancelled,
            "city": clean_text(e.get("city")) or city, "state": clean_text(e.get("state")) or state,
        })
    return specs, problems


def series_flyers(ctx: Ctx, pattern: re.Pattern | None, category: str = "") -> list[dict]:
    """A recurring event's flyers (`flyer_match:`): the committee's Drive files whose title or file name matches
    the pattern (capitals ignored; also tried without accents, so "vi[nñ]a" finds "Viña" and "Vina" alike) —
    found by the pattern, never by the exact name, so a renamed flyer is still found. Newest first, each with its
    reach: "day" (a name that starts with a date — that date's own flyer; drive.py makes it a dated event too),
    "month" (a name with only a month) or "all" (no date in the name: the flyer of every date). Bulletin posts
    are never flyers. `category`: only the files of that Drive folder ("flyers" — the committee meeting's, whose
    slides in slides/ carry the meeting's name too); "" any folder. No pattern, or no match: [] (the dates show
    without a flyer)."""
    if pattern is None:
        return []
    found = []
    for d in ctx.items("drive"):
        ex = d.get("extra") or {}
        url = ex.get("view_url") or d.get("url")
        if d.get("kind") == "announcement" or not url or (category and d.get("category") != category) \
                or not _flyer_matches(pattern, d):
            continue
        reach = (("day", str(ex["event_date"])[:10]) if ex.get("event_date")
                 else ("month", str(ex["event_month"])[:7]) if ex.get("event_month") else ("all", ""))
        found.append({"id": d["id"], "url": url, "thumb": ex.get("thumb_url") or d.get("image"), "reach": reach,
                      "when": ts(d.get("date")) or ts(d.get("first_seen")) or 0.0})
    found.sort(key=lambda f: (f["when"], f["id"]), reverse=True)
    return found


def _flyer_matches(pattern: re.Pattern, d: dict) -> bool:
    """Does a Drive item's title or file name match a `flyer_match` pattern (as written, or without accents)?"""
    for raw in (d.get("title"), (d.get("extra") or {}).get("name")):
        text = fix_title(raw)
        if text and (pattern.search(text) or pattern.search(fold(text))):
            return True
    return False


def pick_flyer(flyers: list[dict], ymd: str, regular: bool = True) -> dict | None:
    """The flyer of one date of a series: a file dated that very day, else one for its month, else the series'
    own (undated) flyer — the newest of each (series_flyers lists them newest first). `regular` False: never that
    undated flyer — a date the host moved to another weekday or time (series_moved_dates, _keeps_rule_time), which
    the regular flyer's "jueves, 3 p. m." would contradict (since round 50: La Viña's Wednesday, Dec 16, 2026 workshop
    carried the Thursday flyer)."""
    for reach in (("day", ymd), ("month", ymd[:7])):
        f = next((f for f in flyers if f["reach"] == reach), None)
        if f:
            return f
    return next((f for f in flyers if f["reach"][0] == "all"), None) if regular else None


def _keeps_rule_time(ctx: Ctx, ev: dict, rule: MonthlyRule) -> bool:
    """Does a calendar's listing keep the series' weekday and its usual start time (the site's time zone)? A listing
    of the day only ("Time not listed": La Viña's calendar gives no times) on the series' weekday does — nothing
    says its time changed (La Viña's Thursday, Nov 19, 2026, the week before Thanksgiving); one on another weekday,
    or at another time, does not: its date takes no regular flyer (pick_flyer regular=False)."""
    day = _event_day(ctx, ev)
    if not day or date.fromisoformat(day).weekday() != rule.weekday:
        return False
    if _is_all_day(ev):
        return True
    t = ts((ev.get("extra") or {}).get("start") or ev.get("date"))
    if t is None:
        return True
    d = datetime.fromtimestamp(t, ctx.tz)
    return (d.hour, d.minute) == rule.span()[0]


def recurring_events(ctx: Ctx) -> list[dict]:
    """Every entry of config/site.yml `recurring_events:` (e.g. the GV/LV booth at CityWide Dallas on the
    2nd Saturday, 17:30–19:30 Central) → one event per date: the dates still to come — with `events_until`
    (round 30: "2028-12-31") every date from this month through that day's month, as the committee meeting
    (meeting.window_dates over meeting.window_months: at least this month and the 12 after it; on Nov 13, 2026
    the booth's 26 dates, Nov 14, 2026 … Dec 9, 2028), or the next `months_ahead` dates when that list is longer;
    without it (or with one that is not a date, which is ignored) the next `months_ahead` dates, as before
    — plus the dates of the last RECURRING_KEEP_PAST_DAYS days (build_events marks them past; the web pages never
    list them, the calendar feed keeps them for subscribers) — none before the entry's first date
    (`starts`: the Grapevine Meeting's 2027-01-06), none on a skip date. An `events_until` that is not a date, or
    more than 60 months away, is noted in problems.recurring_events (meeting.window_notes). Titles and summaries
    are the committee's own words in both languages (fixed i18n); the recurrence line is written by rule. An entry
    with a mistake is skipped and reported (log + status.json `problems.recurring_events`), never fatal.
    Each date also carries who holds the event (`host`: "neta" — ours —, or "lv" / "gv": La Viña's or
    Grapevine's own, shown with their calendars and in their colour), how to join online (`online_url`,
    `online`, `platform`, `meeting_id` — an online-only event has no `location`), who to write to (`contact`)
    and its flyer (`flyer_match`: the newest matching committee Drive file — pick_flyer; none matching: no
    flyer)."""
    specs, problems = recurring_specs(ctx)
    ctx.series = specs
    # How far ahead (config/site.yml events_until): its slips first — "config/site.yml events_until …" in the summary
    problems = window_notes(ctx.cfg, ctx.now) + problems
    for p in problems:
        log.warning("config/site.yml %s", p)
    if problems:
        ctx.raw_problems["recurring_events"] = ("config/site.yml " + " / ".join(problems))[:2000]
    until = events_until(ctx.cfg)[0]
    months = window_months(ctx.cfg, ctx.now)
    out: list[dict] = []
    for sp in specs:
        rule = sp["rule"]
        recent = [d for d in upcoming_rule_dates(rule, 12, ctx.tz, ctx.now, include_recent_days=RECURRING_KEEP_PAST_DAYS)
                  if (ts(d["end"]) or 0) < ctx.now_ts]
        ahead = upcoming_rule_dates(rule, sp["ahead"], ctx.tz, ctx.now)
        if until:       # every date of the window, or the `months_ahead` dates when they reach further (both start
            # with the same next date, so the longer list holds the shorter one)
            window = window_dates(rule, ctx.tz, ctx.now, months)
            ahead = window if len(window) > len(ahead) else ahead
        dates = recent + ahead
        if not dates:
            continue
        title, m1 = _bilingual(*sp["title"], title=True)
        summary, m2 = _bilingual(*sp["summary"])
        label = recurrence_label(rule)
        lang = "en" if sp["title"][0] else "es"
        machine = sorted(set(m1) | set(m2))
        flyers = series_flyers(ctx, sp["flyer_re"])
        for d in dates:
            fly = pick_flyer(flyers, d["ymd"])
            out.append({
                "id": f"ev:recurring:{sp['key']}:{d['ymd']}", "source": "committee", "kind": "event",
                "url": sp["url"] or "/events/",
                "title": title[lang], "summary": summary[lang], "lang": lang, "date": d["start"],
                "first_seen": None, "image": None, "tags": ["recurring"],
                "category": "recurring", "status": "ok",
                "extra": {"start": d["start"], "end": d["end"], "all_day": False, "location": sp["location"],
                          "online_url": sp["online_url"], "flyer_url": fly["url"] if fly else None,
                          "flyer_thumb": fly["thumb"] if fly else None,
                          "city": sp["city"], "state": sp["state"], "recurring": True, "series": sp["key"],
                          "rule": rule_fields(rule), "recurrence_label": label["en"],
                          "host": sp["host"], "online": bool(sp["online_url"]), "platform": sp["platform"],
                          "meeting_id": sp["meeting_id"], "contact": sp["contact"]},
                "i18n": {"title": dict(title), "summary": dict(summary), "recurrence_label": dict(label)},
                "machine": list(machine), "is_new": False, "_fixed_i18n": True,
            })
            if d["ymd"] in sp.get("cancelled", {}):     # `cancelled_dates`: this date will not take place
                out[-1]["extra"]["cancelled"] = True
                if sp["cancelled"][d["ymd"]]:
                    out[-1]["extra"]["cancelled_note"] = dict(sp["cancelled"][d["ymd"]])
    return out


def flyer_events(ctx: Ctx) -> list[dict]:
    """Drive flyers whose file name starts with a date (drive.py sets extra.event_date). The time is
    Central unless the name gives its zone (extra.event_tz); an end not after the start ("8pm-1am") is
    the next morning, and an end equal to it ("7pm-7pm") is no end. A range of days in the name ("Assembly
    March 14 - 16, 2027": extra.event_end_date) spans its days: all day to its last day, or from the start time
    to the end time on the last day (to the end of that day without one)."""
    out = []
    for d in ctx.items("drive"):
        try:
            ex = d.get("extra") or {}
            day = ex.get("event_date")
            if not day or d.get("kind") == "announcement":
                continue
            try:        # the flyer's own time zone ("12 p. m. (hora del Este)"), else Central
                tz = ZoneInfo(ex["event_tz"]) if ex.get("event_tz") else ctx.tz
            except Exception:
                tz = ctx.tz
            start = _local_iso(day, ex.get("event_time"), tz) if ex.get("event_time") else str(day)[:10]
            end = _local_iso(day, ex.get("event_end_time"), tz) if ex.get("event_end_time") else None
            if end and start and end == start:
                end = None                                                  # "7pm-7pm": no end
            elif end and "T" in start and end < start:                      # "8pm-1am": the next morning
                nxt = (date.fromisoformat(str(day)[:10]) + timedelta(days=1)).isoformat()
                end = _local_iso(nxt, ex.get("event_end_time"), tz)
            last = str(ex.get("event_end_date") or "")[:10]
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", last) and last > str(day)[:10]:
                # several days: the last day (inclusive) — at its end time when the name gives one
                end = _local_iso(last, ex["event_end_time"], tz) if ex.get("event_time") and ex.get("event_end_time") else last
            loc = ex.get("event_location")
            city, state = city_state(loc)
            it = prep(d)
            it.update({
                "id": f"ev:flyer:{ex.get('file_id') or short_hash(d['id'])}", "kind": "event", "category": "flyer",
                "title": fix_title(ex.get("event_title") or d.get("title")), "date": start,
                "image": ex.get("thumb_url") or d.get("image"),
            })
            it["extra"] = {"start": start, "end": end, "all_day": not ex.get("event_time"), "location": loc,
                           "online_url": None, "flyer_url": ex.get("view_url") or d.get("url"),
                           "flyer_thumb": ex.get("thumb_url"), "city": city, "state": state,
                           "drive_id": d["id"], "is_pdf": ex.get("is_pdf"), "is_image": ex.get("is_image")}
            if ex.get("event_cancelled"):       # "… CANCELLED" / "… CANCELADO" in its name (drive.py, round 39)
                it["extra"]["cancelled"] = True
            out.append(it)
        except Exception as e:
            log.warning("flyer %s skipped: %s", d.get("id"), e)
    return out


# --------------------------------------------------------------------------- outside calendars (.ics)
# config/site.yml `sources.ics_feeds:` — public calendar files (.ics) whose events are merged into Events.
# They are EXTRAS: a feed that cannot be read never stops the update and never counts as a content source
# that "stopped updating" (status.json keeps their health apart, under `feeds`). Politeness: ONE plain
# request per feed per run with the committee robot's own User-Agent (sources.crawler.user_agent), no
# retries, and a feed is asked again only ICS_RETRY_HOURS_* later — about once a day whether it worked
# or not (so reruns and the quick runs after a push never pile up requests; the /status/ page and the
# README promise the Area webmaster "at most once a day").
# The last good copy of each feed is kept in data/state/ics_feeds.json and used until a new one arrives.
ICS_STATE_FILE = "ics_feeds.json"
ICS_TIMEOUT = 25                        # seconds for the one request
ICS_RETRY_HOURS_AFTER_FAILURE = 20      # blocked / failing feed: at most one request a day
ICS_RETRY_HOURS_AFTER_SUCCESS = 20      # working feed: likewise (the saved copy is used in between)
# A feed marked `paused:` in config (a site known to block automated readers, e.g. neta65.org's bot check): asked
# only once a week — to notice when it works again — and shown as "paused" (on purpose), never as a problem.
ICS_RETRY_HOURS_WHEN_PAUSED = 7 * 24
ICS_PAUSED_REASON = "the site blocks automated readers"
ICS_MAX_BYTES = 3_000_000
# Feed categories the site knows (config `category:`) → the group each one is shown with on /events/.
ICS_CATEGORIES = {"neta65": "neta", "ics": "neta", "gv-calendar": "calendar", "lv-calendar": "calendar"}
# A place that is not known yet: never shown as an address (no map pin, no LOCATION in the calendar file).
_LOCATION_TBA = re.compile(
    r"(?i)^\s*(?:(?:venue|location|place|site|lugar|sede|sitio|local)\b\s*(?:(?:is|will\s+be|ser[áa])\s+)?[:\-–—]?\s*)?"
    r"(?:to\s+be\s+(?:announced|determined|confirmed)|tba|tbd|tbc|por\s+(?:anunciar(?:se)?|confirmar|definir|"
    r"determinar)|a\s+confirmar|pendiente|(?:se\s+)?anunciar[áa]\s+(?:pronto|m[áa]s\s+adelante))\s*[.!]?\s*$")
TBA_LOCATION = {"en": "Venue to be announced", "es": "Lugar por anunciarse"}


def location_is_tba(v: Any) -> bool:
    """'Venue to be announced' / 'Lugar por anunciarse' / 'TBA' …: a place that is not known yet."""
    return bool(clean_text(v)) and bool(_LOCATION_TBA.match(clean_text(v)))


def paused_reason(v: Any) -> str:
    """A feed's config `paused:` → why it is paused ("" = not paused): a text is the reason, `true` (or "yes")
    the usual one (ICS_PAUSED_REASON); false, "no", "" or nothing = not paused."""
    if isinstance(v, bool):
        return ICS_PAUSED_REASON if v else ""
    s = clean_text(v)
    if s.lower() in ("", "no", "false", "off", "0"):
        return ""
    return ICS_PAUSED_REASON if s.lower() in ("yes", "true", "on", "1") else s


def feed_specs(ctx: Ctx) -> list[dict]:
    """config/site.yml `sources.ics_feeds:` → [{key, url, label, label_es, category, group, host, paused}]. A plain
    address (`- "https://…"`) works too; webcal:// is read as https://. An entry that cannot be used is
    skipped and named in status.json problems.ics_feeds (→ the Actions run summary). `paused` = why the
    feed is known not to work (paused_reason; "" = not paused)."""
    sources = ctx.cfg.get("sources") if isinstance(ctx.cfg.get("sources"), dict) else {}
    raw = sources.get("ics_feeds")
    if raw in (None, "", []):
        return []
    if isinstance(raw, (str, dict)):
        raw = [raw]
    if not isinstance(raw, list):
        ctx.raw_problems["ics_feeds"] = "config/site.yml sources.ics_feeds: not understood — it must be a list"
        return []
    out: list[dict] = []
    notes: list[str] = []
    keys: set[str] = set()
    for n, f in enumerate(raw, 1):
        spec = f if isinstance(f, dict) else {"url": f}
        url = re.sub(r"(?i)^webcal://", "https://", clean_text(spec.get("url")))
        if not re.match(r"(?i)^https?://[^\s/]+\.[^\s]+$", url):
            notes.append(f"ics_feeds entry {n}: “{spec.get('url')}” is not a calendar address (https://…) — skipped")
            continue
        host = (urlsplit(url).hostname or "").lower().removeprefix("www.")
        label = clean_text(spec.get("label") or spec.get("name")) or host
        key = slugify(clean_text(spec.get("key")) or label, 40).strip("-") or short_hash(url, 8)
        while key in keys:
            key += "-2"
        keys.add(key)
        category = clean_text(spec.get("category")).lower() or "ics"
        if category not in ICS_CATEGORIES:
            notes.append(f"ics_feeds entry {n} ({label}): category “{spec.get('category')}” is not one of "
                         f"{', '.join(sorted(ICS_CATEGORIES))} — “ics” used")
            category = "ics"
        out.append({"key": key, "url": url, "label": label, "label_es": clean_text(spec.get("label_es")) or label,
                    "category": category, "group": ICS_CATEGORIES[category], "host": host,
                    "paused": paused_reason(spec.get("paused"))})
    if notes:
        for m in notes:
            log.warning("config/site.yml %s", m)
        ctx.raw_problems["ics_feeds"] = ("config/site.yml sources." + " / ".join(notes))[:2000]
    return out


def _challenge_page(resp: Any, head: str) -> bool:
    """A bot check instead of the calendar file (asked only when the answer is not one): what common.challenge_answer
    knows — HTTP 202 (SiteGround's sgcaptcha page, Amazon's WAF), Amazon's x-amzn-waf-action header (its CAPTCHA
    answers 405), Cloudflare's cf-mitigated header and the walls' own marks — or Cloudflare's "Just a moment…" check
    anywhere in the page."""
    h = {str(k).lower(): str(v).lower() for k, v in (getattr(resp, "headers", None) or {}).items()}
    return (challenge_answer(getattr(resp, "status_code", None), h, head) or "just a moment" in head.lower()
            or "challenges.cloudflare.com" in head or "cf-chl" in head or "_cf_chl" in head)


def _response_text(resp: Any, body: bytes) -> str:
    """The answer (`body`, its bytes) as text. A calendar file is UTF-8 unless the server names another charset
    (RFC 5545); `requests` would read a "text/…" answer without a charset as ISO-8859-1 ("La ViÃ±a")."""
    headers = {str(k).lower(): str(v) for k, v in (getattr(resp, "headers", None) or {}).items()}
    m = re.search(r"charset=[\"']?([\w.:-]+)", headers.get("content-type", ""), re.I)
    if m:
        try:
            return body.decode(m.group(1), "replace")
        except LookupError:      # a charset Python does not know: UTF-8, as without one
            pass
    return body.decode("utf-8-sig", "replace")


def fetch_feed(url: str, user_agent: str) -> dict:
    """ONE plain request (no retries) → {"state": "ok" | "blocked" | "error", "http_status", "error", "text"}.
    "blocked" = the site's bot protection answered instead of the file (Cloudflare's "Just a moment…" check, or
    HTTP 401 / 403 / 429) — said plainly, as meetings.py and youtube.py say it: "neta65.org answered with a bot
    check (HTTP 403) — nothing is wrong on our side" (ics_events adds whether a good copy is kept); "error" =
    anything else (no answer, 404, 500, not a calendar file). The answer is read no further than ICS_MAX_BYTES
    (streamed: a bigger file is never downloaded whole)."""
    import requests
    try:
        r = requests.get(url, timeout=ICS_TIMEOUT, allow_redirects=True, stream=True, headers={
            "User-Agent": user_agent, "Accept": "text/calendar, text/plain;q=0.8, */*;q=0.1"})
    except Exception as e:      # no answer (timeout, DNS, TLS …) — never fatal, never retried this run
        return {"state": "error", "http_status": None, "error": f"no answer ({type(e).__name__})", "text": None}
    try:
        body, cut = read_capped(r, ICS_MAX_BYTES)
    except Exception as e:      # the connection broke while reading
        return {"state": "error", "http_status": r.status_code, "error": f"no answer ({type(e).__name__})",
                "text": None}
    finally:
        try:
            r.close()
        except Exception:  # noqa: BLE001 — closing never matters
            pass
    text = "" if cut else _response_text(r, body)
    head = text[:4000]
    if r.status_code == 200 and "BEGIN:VCALENDAR" in head[:2000]:
        return {"state": "ok", "http_status": 200, "error": None, "text": text}
    host = (urlsplit(url).hostname or "the site").lower().removeprefix("www.")
    fine = "nothing is wrong on our side"
    if _challenge_page(r, head):
        return {"state": "blocked", "http_status": r.status_code, "text": None,
                "error": f"{host} answered with a bot check (HTTP {r.status_code}) — {fine}"}
    if r.status_code == 429:
        return {"state": "blocked", "http_status": 429, "text": None,
                "error": f"{host} asked for fewer requests (HTTP 429) — {fine}"}
    if r.status_code in (401, 403):
        return {"state": "blocked", "http_status": r.status_code, "text": None,
                "error": f"{host} refused the request (HTTP {r.status_code}), as its bot protection does — {fine}"}
    if r.status_code != 200:
        return {"state": "error", "http_status": r.status_code, "text": None, "error": f"HTTP {r.status_code}"}
    return {"state": "error", "http_status": 200, "text": None,
            "error": "the answer is not a calendar file (.ics)" if text else "the calendar file is too large"}


def _feed_due(st: dict, now: datetime, paused: bool = False) -> bool:
    """May the feed be asked again? About once a day (ICS_RETRY_HOURS_*), whether it worked or not; a paused feed
    that did not work the last time only once a week (ICS_RETRY_HOURS_WHEN_PAUSED)."""
    last = parse_iso(st.get("attempted")) if st.get("attempted") else None
    if last is None:
        return True
    if last.tzinfo is None:
        last = last.replace(tzinfo=timezone.utc)
    wait = (ICS_RETRY_HOURS_AFTER_SUCCESS if st.get("state") == "ok"
            else ICS_RETRY_HOURS_WHEN_PAUSED if paused else ICS_RETRY_HOURS_AFTER_FAILURE)
    return (now - last).total_seconds() >= wait * 3600 - 300      # (5 min slack: the daily run drifts)


def ics_events(ctx: Ctx) -> list[dict]:
    """Events of the optional .ics feeds (config sources.ics_feeds) + each feed's health in ctx.feeds
    (→ status.json `feeds`, the /status/ page and the Actions run summary). A feed marked `paused:` in config that
    does not answer with a calendar has the state "paused" (with `paused`, the reason) instead of "blocked" /
    "error": known, on purpose — /status/ says so and counts it as no problem; it is asked once a week."""
    specs = feed_specs(ctx)
    ctx.feeds = []
    if not specs:
        return []
    state_path = STATE_DIR / ICS_STATE_FILE
    state = read_json(state_path, {}) or {}
    if not isinstance(state, dict):
        state = {}
    ua = str(((ctx.cfg.get("sources") or {}).get("crawler") or {}).get("user_agent")
             or "NETA65-GrapevineCommitteeBot/2.0")
    out: list[dict] = []
    changed = False
    for spec in specs:
        url = spec["url"]
        st = dict(state.get(url)) if isinstance(state.get(url), dict) else {}
        health = {"key": spec["key"], "url": url, "label": spec["label"], "label_es": spec["label_es"],
                  "category": spec["category"], "group": spec["group"],
                  "state": st.get("state") or ("ok" if st.get("ics") else "never"),
                  "http_status": st.get("http_status"), "error": st.get("error"),
                  "last_success": st.get("fetched"), "last_attempt": st.get("attempted"),
                  "checked_this_run": False, "from_copy": False, "events_count": 0, "duplicates": 0, "notes": [],
                  "paused": spec.get("paused") or None}
        fresh = None
        if ctx.offline:
            log.info("ics feed %s: offline run — not asked (last copy used)", spec["key"])
        elif not _feed_due(st, ctx.now, paused=bool(spec.get("paused"))):
            log.info("ics feed %s: asked at %s (%s) — not again yet", spec["key"], st.get("attempted"), st.get("state"))
        else:
            res = fetch_feed(url, ua)
            ctx.feed_requests += 1
            st.update({"attempted": to_iso(ctx.now), "state": res["state"], "http_status": res["http_status"],
                       "error": res["error"]})
            if res["state"] == "blocked":       # what the site shows meanwhile
                st["error"] += "; the last good copy is kept" if st.get("ics") else "; there is no good copy of it yet"
            if res["state"] == "ok":
                try:          # a copy is only kept when it can be read
                    fresh = _parse_ics(ctx, {"_ics": res["text"], "_spec": spec})
                    st.update({"fetched": st["attempted"], "ics": res["text"]})
                except Exception as e:
                    st.update({"state": "error", "error": f"the calendar file could not be read ({type(e).__name__})"})
            level = log.info if st["state"] == "ok" or spec.get("paused") else log.warning
            level("ics feed %s -> %s%s%s", spec["key"], st["state"], f" ({st['error']})" if st.get("error") else "",
                  f" — paused in config: {spec['paused']}" if spec.get("paused") else "")
            state[url] = st
            changed = True
            health.update({"state": st["state"], "http_status": st["http_status"], "error": st["error"],
                           "last_success": st.get("fetched"), "last_attempt": st["attempted"], "checked_this_run": True})
        if spec.get("paused") and health["state"] != "ok":
            health["state"] = "paused"          # known not to work (config `paused:`): no problem, said so
        evs = fresh
        if evs is None and st.get("ics"):
            try:
                evs = _parse_ics(ctx, {"_ics": st["ics"], "_spec": spec})
                health["from_copy"] = True
            except Exception as e:  # a broken copy never blocks the build
                log.warning("ics feed %s: the saved copy could not be read: %s", spec["key"], e)
        health["events_count"] = len(evs or [])
        out += evs or []
        ctx.feeds.append(health)
    if changed and not ctx.offline:
        try:
            write_json(state_path, state)
        except Exception as e:
            log.warning("could not save ics state: %s", e)
    return out


def _ics_text(v: Any) -> str:
    """An iCalendar value (vText, a list of them, CATEGORIES, bytes …) → plain text."""
    if v is None:
        return ""
    if isinstance(v, (list, tuple)):
        return ", ".join(t for t in (_ics_text(x) for x in v) if t)
    cats = getattr(v, "cats", None)                  # CATEGORIES
    if cats is not None:
        return ", ".join(str(c) for c in cats)
    if isinstance(v, bytes):
        v = v.decode("utf-8", "replace")
    return clean_text(str(v))


def _ics_list(v: Any) -> list:
    return list(v) if isinstance(v, (list, tuple)) else [] if v is None else [v]


def _ics_occurrence(v: Any, tz: ZoneInfo) -> str:
    """One date of a recurring VEVENT, comparable across RRULE / EXDATE / RECURRENCE-ID whatever form each
    one is written in: a day ('2026-10-21') or the UTC instant of a time ('2026-10-22T00:00:00Z'; a floating
    time is in the site's zone)."""
    if isinstance(v, datetime):
        return to_iso(v if v.tzinfo else v.replace(tzinfo=tz)) or ""
    return v.isoformat() if isinstance(v, date) else str(v)


def _parse_ics(ctx: Ctx, x: dict) -> list[dict]:
    """The events of one .ics text (The Events Calendar's export on neta65.org, Google Calendar …) in the
    site's event shape. Recurring events (RRULE) are expanded, without the dates the series deletes (EXDATE)
    or replaces one by one (RECURRENCE-ID: a moved date is listed once, at its new time); CANCELLED events
    are left out (a cancelled single date too); STATUS: TENTATIVE → extra.tentative; URL → the event's page;
    ATTACH → its flyer; CATEGORIES → tags."""
    from icalendar import Calendar
    from dateutil.rrule import rrulestr

    spec = x["_spec"]
    cal = Calendar.from_ical(x["_ics"])
    horizon_lo = ctx.now - timedelta(days=60)
    horizon_hi = ctx.now + timedelta(days=366)
    # Dates of a series moved, changed or cancelled one by one (Google Calendar's "this event" edits: a VEVENT
    # of its own with the series' UID and RECURRENCE-ID = the date it replaces): the series must not list them
    # again at their old time (the replacement is listed as it is — a CANCELLED one not at all).
    replaced: dict[str, set[str]] = {}
    for comp in cal.walk("VEVENT"):
        if comp.get("RECURRENCE-ID") is not None:
            try:
                replaced.setdefault(str(comp.get("UID") or ""), set()).add(
                    _ics_occurrence(comp.decoded("RECURRENCE-ID"), ctx.tz))
            except Exception:  # noqa: BLE001 — an unreadable RECURRENCE-ID only loses this filter
                pass
    out = []
    for comp in cal.walk("VEVENT"):
        try:
            title = _ics_text(comp.get("SUMMARY"))
            status = _ics_text(comp.get("STATUS")).upper()
            if not title or status == "CANCELLED":
                continue
            start = comp.decoded("DTSTART")
            end = comp.decoded("DTEND") if comp.get("DTEND") else None
            all_day = not isinstance(start, datetime)
            desc = strip_html(_ics_text(comp.get("DESCRIPTION")))
            loc = re.sub(r"(?i),?\s*(?:united states(?: of america)?|usa|u\.s\.a?\.?|estados unidos)\s*$", "",
                         _ics_text(comp.get("LOCATION"))).strip(" ,")
            link = _ics_text(comp.get("URL"))
            link = link if re.match(r"(?i)^https?://", link) else (spec.get("link") or "/events/")
            online = next(iter(re.findall(r"https?://[^\s<>\"]*(?:zoom\.us|meet\.google|teams\.microsoft)[^\s<>\"]*",
                                          f"{loc} {desc}")), None)
            flyer = thumb = None
            for a in _ics_list(comp.get("ATTACH")):
                href = clean_text(str(a))
                if not re.match(r"(?i)^https?://", href):
                    continue
                kind = str(getattr(a, "params", {}).get("FMTTYPE") or "").lower()
                flyer = flyer or href
                if not thumb and (kind.startswith("image/") or re.search(r"(?i)\.(?:jpe?g|png|webp|gif)(?:\?|$)", href)):
                    thumb = href
            cats = [c for c in re.split(r"\s*,\s*", _ics_text(comp.get("CATEGORIES"))) if c]
            starts = [start]
            uid = str(comp.get("UID") or title)
            skip: set[str] = set()
            if comp.get("RRULE") and comp.get("RECURRENCE-ID") is None:
                rr = comp.get("RRULE")
                # UNTIL is applied here, in DTSTART's own form (a day, UTC or local time): dateutil refuses an
                # UNTIL in UTC after an all-day or floating DTSTART — Google writes UNTIL=…Z on every series —
                # and the whole series was lost
                until = (rr.get("UNTIL") or [None])[0]
                rule = ";".join(p for p in rr.to_ical().decode().split(";") if p and not p.upper().startswith("UNTIL="))
                base = start if isinstance(start, datetime) else datetime(start.year, start.month, start.day)
                naive = base.tzinfo is None
                lo = horizon_lo.replace(tzinfo=None) if naive else horizon_lo
                hi = horizon_hi.replace(tzinfo=None) if naive else horizon_hi
                if until is not None:
                    u = until if isinstance(until, datetime) else datetime(until.year, until.month, until.day, 23, 59, 59)
                    if naive:
                        u = u.astimezone(ctx.tz).replace(tzinfo=None) if u.tzinfo else u
                    else:
                        u = u if u.tzinfo else u.replace(tzinfo=base.tzinfo)
                    hi = min(hi, u)
                starts = list(rrulestr(rule, dtstart=base).between(lo, hi, inc=True))[:60] if lo <= hi else []
                if all_day:
                    starts = [s.date() for s in starts]
                # the dates the series leaves out: replaced one by one (RECURRENCE-ID, above) or deleted (EXDATE)
                skip = set(replaced.get(uid, ()))
                for exd in _ics_list(comp.get("EXDATE")):
                    for d in getattr(exd, "dts", None) or []:
                        skip.add(_ics_occurrence(d.dt, ctx.tz))
            dur = (end - start) if end is not None else None
            for s in starts:
                if skip and _ics_occurrence(s, ctx.tz) in skip:
                    continue
                sdt = s if isinstance(s, datetime) else datetime(s.year, s.month, s.day, tzinfo=timezone.utc)
                if sdt.tzinfo is None:
                    sdt = sdt.replace(tzinfo=ctx.tz)
                if not (horizon_lo <= sdt <= horizon_hi):
                    continue
                s_iso = s.isoformat() if all_day else to_iso(s if s.tzinfo else s.replace(tzinfo=ctx.tz))
                e = (s + dur) if dur is not None else None
                if e is not None and all_day:
                    e = max(e - timedelta(days=1), s)        # DTEND of all-day events is exclusive
                e_iso = (e.isoformat() if all_day else to_iso(e if e.tzinfo else e.replace(tzinfo=ctx.tz))) if e else None
                city, state = city_state(loc)
                ex = {"start": s_iso, "end": e_iso, "all_day": all_day, "location": loc or None,
                      "online_url": online, "flyer_url": flyer, "flyer_thumb": thumb,
                      "city": city, "state": state, "feed": spec.get("key") or spec.get("url"), "uid": uid}
                if status == "TENTATIVE":
                    ex["tentative"] = True
                out.append({
                    "id": f"ev:ics:{short_hash(uid + '|' + s_iso)}", "source": "calendar", "kind": "event",
                    "url": link, "title": title, "summary": truncate(desc, 400),
                    "lang": T.detect_language(f"{title}. {desc}", "en"), "date": s_iso,
                    "first_seen": None, "image": thumb, "tags": [slugify(c, 40) for c in cats][:6],
                    "category": spec.get("category") or "ics", "status": "ok", "extra": ex,
                })
        except Exception as e:
            log.warning("ics event skipped: %s", e)
    return out


# --------------------------------------------------------------------------- one event, several sources
# The same real event can come from a feed AND from content/events, a dated Drive flyer or the committee's
# own events (the monthly meeting, config `recurring_events:` such as the CityWide Dallas booth): the
# neta65.org workshop feed lists the very workshops the chair wrote in content/events, and La Viña's own
# calendar (events_external) lists each date of its monthly workshop (`lv-monthly-workshop`) as an all-day
# "Taller Mensual" whose place is the Zoom link. It is shown ONCE.
# Two events are the same only when they START THE SAME LOCAL DAY and either
#   * link the same event page (normalized URL: scheme, "www.", trailing slash, ?query and #fragment
#     ignored — neta65.org/event/<slug>), or
#   * meet in the same online room (the same Zoom meeting ID, Google Meet code …, whatever the address's
#     server or passcode — online_room), unless both give a time and start more than TITLE_MATCH_MAX_GAP_H
#     hours apart (two meetings in one room) or one runs over several days (a convention on Zoom); a listing
#     that gives only the day counts only against a date of a monthly series or the host's own event (`host:
#     lv` / `gv`) — our workshop at a one-day virtual assembly shares the assembly's room and stays apart, or
#   * have the same shape (both all-day, or both at a time of day starting at most TITLE_MATCH_MAX_GAP_H
#     hours apart; never one over several days against one on a single day), are not in two different
#     cities, and have titles that name the same event (similar_titles — word for word when a city is not
#     known). So a workshop or a booth AT an assembly, on its first day, is never merged into the assembly.
# The hand-written event wins (it keeps its own Spanish); the feed only fills what it leaves out. Where
# the feed knows something the file does not say — the same event page on another date, another start
# time, the venue of an event whose file still says "Venue to be announced" — the chair gets a note
# (status.json feeds[].notes → the Actions run summary) to update the file.
_TITLE_STOP = {"the", "a", "an", "of", "and", "in", "at", "for", "on", "to", "with", "de", "la", "el", "los", "las",
               "del", "en", "y", "con", "para", "por", "un", "una", "al", "spanish", "espanol", "english", "ingles"}
_TITLE_ABBR = {"lv": ("la", "vina"), "gv": ("grapevine",), "gvlv": ("grapevine", "la", "vina"),
               "neta65": ("neta", "65")}
TITLE_MATCH_MAX_GAP_H = 2          # title route: two timed events start at most 2 hours apart
MULTI_DAY_MIN_H = 18               # a timed event is "over several days" only past 18 hours (as on the pages)
GENERATED_EVENTS = ("committee", "recurring")    # built from config/site.yml: a feed never changes them


def event_url_key(url: Any) -> str | None:
    """'https://www.neta65.org/event/lv-writing-workshop/?ical=1#x' → 'neta65.org/event/lv-writing-workshop'.
    None for an address that is not an event's own page (no path: a site's home page)."""
    s = clean_text(url)
    if not re.match(r"(?i)^(?:https?|webcal)://", s):
        return None
    p = urlsplit(s)
    host = (p.hostname or "").lower().removeprefix("www.")
    path = re.sub(r"/{2,}", "/", unquote(p.path or "")).rstrip("/").lower()
    if not host or not path.strip("/"):
        return None
    return host + path


def online_room(url: Any) -> str | None:
    """The online meeting room an address opens, so two listings of one meeting are recognized whatever form
    each link takes: 'https://us06web.zoom.us/j/81595931777?pwd=…' (or /w/…, /s/…, /wc/join/…, any Zoom server)
    → 'zoom:81595931777'; 'https://meet.google.com/abc-defg-hij' → 'meet:abc-defg-hij'; any other address →
    its host + path (no query). None for no web address, or a site's home page (no room of its own)."""
    s = clean_text(url)
    if not re.match(r"(?i)^https?://", s):
        return None
    p = urlsplit(s)
    host = (p.hostname or "").lower().removeprefix("www.")
    path = re.sub(r"/{2,}", "/", unquote(p.path or "")).rstrip("/")
    if host == "zoom.us" or host.endswith(".zoom.us"):
        m = re.match(r"(?i)^/(?:j|w|s|wc(?:/join)?)/(\d{9,12})(?:/|$)", path + "/")
        if m:
            return f"zoom:{m[1]}"
        m = re.match(r"(?i)^/my/([\w.-]+)$", path)
        if m:
            return f"zoom:my/{m[1].lower()}"
    if host == "meet.google.com" and path.strip("/"):
        return f"meet:{path.strip('/').lower()}"
    return f"{host}{path.lower()}" if host and path.strip("/") else None


def event_rooms(ev: dict) -> set[str]:
    """Every online room an event names: its online link (online_room) and its Zoom meeting ID (`meeting_id`:
    "815 9593 1777" → 'zoom:81595931777' — a number only, when there is no link or the link is a Zoom one)."""
    ex = ev.get("extra") or {}
    rooms = {r for r in (online_room(ex.get("online_url")),) if r}
    digits = re.sub(r"[\s.-]", "", str(ex.get("meeting_id") or ""))
    if digits.isdigit() and 9 <= len(digits) <= 12 and (not rooms or any(r.startswith("zoom:") for r in rooms)):
        rooms.add(f"zoom:{digits}")
    return rooms


def _room_owner(ev: dict) -> bool:
    """A date of a monthly series (`recurring_events:`) or an event its host holds themselves (`host: lv` / `gv`:
    a moved date of La Viña's workshop, written by hand or on a dated flyer) — whose online room is its own."""
    return ev.get("category") == "recurring" or (ev.get("extra") or {}).get("host") in ("lv", "gv")


def _same_room(ctx: Ctx, a: dict, b: dict) -> bool:
    """One meeting in one online room (both already start the same local day): the same room, and either both
    start at most TITLE_MATCH_MAX_GAP_H apart (a room used twice that day is two meetings), or one lists only
    the day (La Viña's calendar gives no time) and one of the two is the room's own series or host (_room_owner).
    An event over several days on Zoom (a convention) is only the same as one of the same shape."""
    if not (event_rooms(a) & event_rooms(b)):
        return False
    if _multi_day(ctx, a) or _multi_day(ctx, b):
        return _same_shape(ctx, a, b)
    if _is_all_day(a) or _is_all_day(b):
        # A listing that gives only the day is the same meeting as a date of La Viña's monthly workshop (its
        # "Taller Mensual" in the workshop's Zoom room) — not as ANY event that shares the link: our workshop at
        # a one-day virtual assembly uses the assembly's Zoom room and is still its own event (the title route
        # decides those, as for an assembly in a building).
        return _room_owner(a) or _room_owner(b)
    return abs(event_start_ts(a) - event_start_ts(b)) <= TITLE_MATCH_MAX_GAP_H * 3600


def title_tokens(s: Any) -> set[str]:
    """'LV Writing Workshop' → {'vina', 'writing', 'workshop'} (accents, case, little words ignored)."""
    words = re.findall(r"[a-z0-9]+", fold(clean_text(s)).replace("&", " and "))
    out: list[str] = []
    for w in words:
        out += _TITLE_ABBR.get(w, (w,))
    return {w for w in out if w not in _TITLE_STOP}


# Words every GV/LV event title shares — they say nothing about WHICH event it is. The KIND of event
# ("workshop", "booth", "assembly", "meeting") is NOT one of them: "GV/LV Booth at the Fall Assembly" is
# not the Fall Assembly.
_TITLE_GENERIC = {"grapevine", "vina", "neta", "65", "aa", "event", "evento", "area", "committee", "comite"}


def similar_titles(a: Any, b: Any, ignore: set[str] | frozenset[str] = frozenset(), exact: bool = False) -> bool:
    """Two titles of the same event, in any wording: the words that tell events apart ("writing workshop",
    "fall assembly", "taller de escritura") are the same, or nearly all shared (shared / all ≥ 0.75).
    `ignore`: words that say nothing here (the city both events are in, the year); `exact`: the telling
    words must be the same (used when a city is not known). 'LV Writing Workshop' ~ 'La Viña Writing
    Workshop (in Spanish) — Fort Worth' (city ignored); not ~ 'LV Recording Workshop'; 'Grapevine Workshop
    at the Spring Assembly' is not ~ 'NETA 65 Spring Assembly 2027'. Titles made only of common words
    must match word for word."""
    ta, tb = title_tokens(a) - set(ignore), title_tokens(b) - set(ignore)
    if not ta or not tb:
        return False
    da, db = ta - _TITLE_GENERIC, tb - _TITLE_GENERIC
    if not da or not db:
        return ta == tb
    if exact:
        return da == db
    return len(da & db) / len(da | db) >= 0.75


def _event_titles(ev: dict) -> list[str]:
    """The titles an event may be listed under elsewhere (same_event's title route, _names_series): its own, the
    other language's as a content/events file wrote it (`own_i18n`), and — for the committee's own words in both
    languages (`_fixed_i18n`: a committee meeting, a recurring date, a date a host moved that took its series'
    words, _take_series_words) — both of those too: a feed or calendar listing of La Viña's moved workshop under
    "Taller Mensual y Virtual de La Viña", with no Zoom link to match the room by, is still that day's card, not a
    second one. Machine translations never count (only `_fixed_i18n` words)."""
    own = own_words(ev).get("title") or {}
    fixed = ((ev.get("i18n") or {}).get("title") or {}) if ev.get("_fixed_i18n") else {}
    out: list[str] = []
    for t in [ev.get("title"), *own.values(), *fixed.values()]:
        if clean_text(t) and t not in out:
            out.append(t)
    return out


def _event_day(ctx: Ctx, ev: dict) -> str | None:
    return local_day(ctx, (ev.get("extra") or {}).get("start") or ev.get("date"))


def _event_city(ev: dict) -> str:
    ex = ev.get("extra") or {}
    if location_is_tba(ex.get("location")):
        return ""
    return fold(clean_text(ex.get("city") or city_state(ex.get("location"))[0] or ""))


def _is_all_day(ev: dict) -> bool:
    ex = ev.get("extra") or {}
    s = str(ex.get("start") or ev.get("date") or "").strip()
    return bool(ex.get("all_day")) or bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", s))


def _event_last_day(ctx: Ctx, ev: dict) -> str | None:
    """The local day an event ends on (an end at midnight belongs to the day before); None without an end."""
    end = str((ev.get("extra") or {}).get("end") or "").strip()
    if not end:
        return None
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", end):
        last = end
    else:
        t = ts(end)
        if t is None:
            return None
        last = datetime.fromtimestamp(t - 1, ctx.tz).date().isoformat()
    first = _event_day(ctx, ev)
    return max(last, first) if first else last


def _multi_day(ctx: Ctx, ev: dict) -> bool | None:
    """Over several days (an Area assembly)? None when the event gives no end."""
    first, last = _event_day(ctx, ev), _event_last_day(ctx, ev)
    if not first or not last:
        return None
    if last <= first:
        return False
    if _is_all_day(ev):
        return True
    ex = ev.get("extra") or {}
    s, e = ts(ex.get("start") or ev.get("date")), ts(ex.get("end"))
    return s is not None and e is not None and e - s > MULTI_DAY_MIN_H * 3600


def _same_shape(ctx: Ctx, keep: dict, other: dict) -> bool:
    """Both all-day or both timed (starting at most TITLE_MATCH_MAX_GAP_H apart); not one over several days
    and the other on one day (a file without an end may take the feed's end)."""
    if _is_all_day(keep) != _is_all_day(other):
        return False
    km, om = _multi_day(ctx, keep), _multi_day(ctx, other)
    if km and om is None:
        return False
    if km is not None and om is not None:
        if km != om or (km and _event_last_day(ctx, keep) != _event_last_day(ctx, other)):
            return False
    if not _is_all_day(keep):
        a = ts((keep.get("extra") or {}).get("start") or keep.get("date"))
        b = ts((other.get("extra") or {}).get("start") or other.get("date"))
        if a is None or b is None or abs(a - b) > TITLE_MATCH_MAX_GAP_H * 3600:
            return False
    return True


def same_event(ctx: Ctx, keep: dict, other: dict) -> str | None:
    """How `other` (a feed event, a GV/LV calendar listing) is the same real event as `keep`: "url", "online",
    "title" or None. Both must start the same local day: an event page shared by two different dates is two
    dates (a series listed under one page, a page used again for a new workshop, or a date that changed —
    merge_feed_duplicates tells the chair about the last)."""
    kd, od = _event_day(ctx, keep), _event_day(ctx, other)
    if not kd or kd != od:
        return None
    ku, ou = event_url_key(keep.get("url")), event_url_key(other.get("url"))
    if ku and ku == ou:
        return "url"
    if _same_room(ctx, keep, other):
        return "online"
    if not _same_shape(ctx, keep, other):
        return None
    kc, oc = _event_city(keep), _event_city(other)
    if kc and oc and kc != oc:
        return None
    ignore = {kd[:4]} | title_tokens(kc) | title_tokens(oc)
    exact = not (kc and oc)
    if any(similar_titles(a, b, ignore, exact) for a in _event_titles(keep) for b in _event_titles(other)):
        return "title"
    return None


def _written_in(ev: dict) -> str:
    """Where the chair wrote an event: 'content/events/<file>.md', or the Drive flyer's name."""
    ex = ev.get("extra") or {}
    if ex.get("file"):
        return str(ex["file"])
    if ev.get("category") == "flyer":
        return f"Drive flyer “{clean_text(ev.get('title'))}”"
    return f"“{clean_text(ev.get('title'))}”"


def _event_where(ev: dict) -> str:
    """_written_in for an event that may be in any form (a log line about it must not fail too)."""
    try:
        return _written_in(ev)
    except Exception:  # noqa: BLE001
        return "its details cannot be read"


def _feed_name(ctx: Ctx, key: Any) -> str:
    label = next((h.get("label") for h in ctx.feeds if h.get("key") == key and h.get("label")), None)
    return f"the “{label}” calendar" if label else "the calendar"


def _local_clock(ctx: Ctx, v: Any) -> str:
    t = ts(v)
    if t is None:
        return str(v)
    d = datetime.fromtimestamp(t, ctx.tz)
    return f"{(d.hour % 12) or 12}:{d.minute:02d} {'AM' if d.hour < 12 else 'PM'}"


def is_confirmed(ev: dict) -> bool:
    """A content/events file with `confirmed: true`: the committee checked its date, time and place, and
    they win over any calendar feed for good (see merge_feed_duplicates)."""
    return (ev.get("extra") or {}).get("confirmed") is True and ev.get("category") not in GENERATED_EVENTS


def merge_feed_duplicates(ctx: Ctx, primary: list[dict], feed: list[dict]) -> list[dict]:
    """→ the feed events that are NOT on the calendar yet. A feed event that is the same real event as one
    already there (content/events, a dated Drive flyer, the committee meeting, a `recurring_events:` date)
    is dropped and only fills what a hand-written event leaves out; the same event in a second feed is
    dropped too. ctx.feeds gets the duplicates and the notes for the chair (`notes`: what the feed says
    that the file does not — see fill_from_feed — and an event page listed on another date).

    A file marked `confirmed: true` wins for good: a feed event with the same event page (url:) is never
    shown, whatever its date (not as a second event, not as a changed date), the file keeps its own
    date, time and place, and what the feed says otherwise is only an info line in the log (no note for
    the chair: the committee already checked)."""
    kept: list[dict] = []
    dups: dict[str, int] = {}
    notes: dict[str, list[str]] = {}
    infos: list[str] = []
    held: dict[str, dict] = {}              # event page → the confirmed file that owns it
    for p in primary:
        key = event_url_key(p.get("url"))
        if key and is_confirmed(p):
            held.setdefault(key, p)

    def note(ev: dict, msg: str) -> None:
        key = (ev.get("extra") or {}).get("feed") or ""
        if msg not in notes.setdefault(key, []):
            notes[key].append(msg)

    def info(msg: str) -> None:
        if msg not in infos:
            infos.append(msg)

    def count(ev: dict) -> None:
        feed_key = ev["extra"].get("feed") or ""
        dups[feed_key] = dups.get(feed_key, 0) + 1

    for ev in feed:
        match = next(((p, how) for p in primary if (how := same_event(ctx, p, ev))), None)
        if match:
            for msg in fill_from_feed(ctx, match[0], match[1], ev):
                if is_confirmed(match[0]):
                    info(msg)
                else:
                    note(ev, msg)
            count(ev)
            continue
        owner = held.get(event_url_key(ev.get("url")) or "")
        if owner is not None:                # the page of a confirmed file, listed on another date
            info(f"{_written_in(owner)} is confirmed (confirmed: true): {_feed_name(ctx, ev['extra'].get('feed'))} "
                 f"lists its event page ({owner.get('url')}) on {_event_day(ctx, ev)}; the file's "
                 f"{_event_day(ctx, owner)} is kept and the calendar's date is not shown.")
            count(ev)
            continue
        if any(same_event(ctx, k, ev) == "url"
               or (k["extra"].get("uid") == ev["extra"].get("uid") and k["extra"].get("start") == ev["extra"].get("start"))
               for k in kept):
            continue                     # the same event in two feeds
        kept.append(ev)
    # The event page of an upcoming hand-written event, listed in a feed on OTHER dates only: a date that
    # changed on neta65.org (or a page used again for another workshop). Nothing is merged; the chair checks.
    for p in primary:
        key = event_url_key(p.get("url"))
        if not key or p.get("category") in GENERATED_EVENTS or is_confirmed(p) or event_end_ts(ctx, p) < ctx.now_ts:
            continue
        day = _event_day(ctx, p)
        on_page = [ev for ev in feed if event_url_key(ev.get("url")) == key]
        if not on_page or any(_event_day(ctx, ev) == day for ev in on_page):
            continue
        later = [ev for ev in on_page if event_end_ts(ctx, ev) >= ctx.now_ts]
        if later:
            days = ", ".join(sorted({d for d in (_event_day(ctx, ev) for ev in later) if d})[:3])
            shown = any(ev is k for ev in later for k in kept)
            note(later[0], f"{_written_in(p)}: {_feed_name(ctx, later[0]['extra'].get('feed'))} lists its event page "
                           f"({p.get('url')}) on {days}, but the file says {day}"
                           + (" (the calendar's date is on the Events page too)" if shown else "")
                           + ". If the date changed, correct start: and end: in the file; if it is another "
                             "event, give the file its own url:.")
    for h in ctx.feeds:
        h["duplicates"] = dups.get(h.get("key"), 0)
        h["notes"] = notes.get(h.get("key"), [])
    if dups:
        log.info("ics feeds: %d event(s) already on the calendar (content/events, a flyer, the committee's own "
                 "events) — shown once", sum(dups.values()))
    for msg in infos:
        log.info("ics feeds: %s", msg)
    for msg in (m for ms in notes.values() for m in ms):
        log.warning("ics feeds: check %s", msg)
    return kept


def fill_from_feed(ctx: Ctx, keep: dict, how: str, dup: dict) -> list[str]:
    """The hand-written event wins; the feed only fills what it leaves out → notes for the chair where the
    feed says something the file does not. The event-page link, the flyer and the online link are copied
    only on a sure match (the same event page, the same online room, or the same start) — the feed's flyer
    picture only with the feed's flyer, never beside the file's own `flyer:`; a place the file
    gives as "Venue to be announced" is replaced by the feed's real venue on a sure match too (the chair is
    told to update the file). Nothing is copied onto the committee's own events (the meeting,
    `recurring_events:`).
    A file marked `confirmed: true` keeps its own date, time and place (no end, venue or time is taken
    from the feed); what the feed says otherwise comes back as info lines, not as notes for the chair."""
    kx, dx = keep.setdefault("extra", {}), dup.get("extra") or {}
    kx["also_in_feed"] = dx.get("feed")
    kx["feed_match"] = how
    if keep.get("category") in GENERATED_EVENTS:
        return []
    notes: list[str] = []
    cal = _feed_name(ctx, dx.get("feed"))
    same_start = _same_start(kx.get("start"), dx.get("start"))
    sure = how in ("url", "online") or same_start
    if sure:
        # A flyer and its picture go together: the feed's picture only with the feed's flyer. A file that links
        # its own flyer (`flyer:` — a Drive copy, whose picture /events/ takes from the Drive: committee.js
        # normalizeEvents) never gets the feed's picture of the neta65.org copy, which other sites cannot show.
        own_flyer = bool(kx.get("flyer_url"))
        for k in ("flyer_url", "online_url") + (() if own_flyer else ("flyer_thumb",)):
            if not kx.get(k) and dx.get(k):
                kx[k] = dx[k]
        if not re.match(r"(?i)^https?://", str(keep.get("url") or "")) and re.match(r"(?i)^https?://", str(dup.get("url") or "")):
            keep["url"] = dup["url"]
    feed_loc = clean_text(dx.get("location"))
    mine = clean_text(kx.get("location"))
    if is_confirmed(keep):
        said = f"{_written_in(keep)} is confirmed (confirmed: true)"
        if not same_start and not _is_all_day(keep) and not _is_all_day(dup):
            notes.append(f"{said}: {cal} says it starts at {_local_clock(ctx, dx.get('start'))}; the file's "
                         f"{_local_clock(ctx, kx.get('start'))} (Central time) is kept.")
        if feed_loc and not location_is_tba(feed_loc) and not _same_place(feed_loc, mine):
            notes.append(f"{said}: {cal} gives the place “{feed_loc}”; the file's "
                         f"“{mine or 'no place'}” is kept.")
        return notes
    if feed_loc and not location_is_tba(feed_loc):
        if not mine:
            kx["location"] = feed_loc
            kx["city"], kx["state"] = kx.get("city") or dx.get("city"), kx.get("state") or dx.get("state")
        elif location_is_tba(mine) and sure:
            kx["location"], kx["city"], kx["state"] = feed_loc, dx.get("city"), dx.get("state")
            own = kx.get("own_i18n") if isinstance(kx.get("own_i18n"), dict) else {}
            own_loc = {lang: v for lang, v in (own.get("location") or {}).items() if not location_is_tba(v)}
            if own_loc:
                own["location"] = own_loc
            else:
                own.pop("location", None)
            notes.append(f"{_written_in(keep)}: the file says the venue is not known yet; {cal} gives “{feed_loc}”, "
                         "which the site shows now. Put it in location: (and delete location_es:).")
        elif location_is_tba(mine):
            notes.append(f"{_written_in(keep)}: the file says the venue is not known yet; {cal} gives “{feed_loc}”. "
                         "If that is the venue, put it in location: (and delete location_es:).")
    if not kx.get("end") and dx.get("end") and bool(kx.get("all_day")) == bool(dx.get("all_day")) and same_start:
        kx["end"] = dx["end"]
    if not same_start and not _is_all_day(keep) and not _is_all_day(dup):
        notes.append(f"{_written_in(keep)}: {cal} says it starts at {_local_clock(ctx, dx.get('start'))}, "
                     f"the file says {_local_clock(ctx, kx.get('start'))} (Central time). If the time changed, "
                     "correct start: and end: in the file.")
    return notes


def _same_place(a: Any, b: Any) -> bool:
    """'Grupo X, 1 Main St, Tyler, TX, 75702, United States' ~ 'Grupo X, 1 Main St, Tyler, TX 75702' (commas,
    spaces, accents and the country left out)."""
    def norm(v: Any) -> str:
        return re.sub(r"(unitedstates|usa)$", "", re.sub(r"[^a-z0-9]+", "", fold(clean_text(v))))
    na, nb = norm(a), norm(b)
    return bool(na) and bool(nb) and (na == nb or na.startswith(nb) or nb.startswith(na))


def _same_start(a: Any, b: Any) -> bool:
    return bool(a) and (a == b or (ts(a) is not None and ts(a) == ts(b)))


def event_end_ts(ctx: Ctx, ev: dict) -> float:
    ex = ev.get("extra") or {}
    v = ex.get("end") or ex.get("start") or ev.get("date")
    s = str(v or "")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):          # all-day: until the end of that local day
        d = date.fromisoformat(s)
        return datetime(d.year, d.month, d.day, 23, 59, tzinfo=ctx.tz).timestamp()
    return ts(s) or 0.0


def event_start_ts(ev: dict) -> float:
    return ts((ev.get("extra") or {}).get("start") or ev.get("date")) or 0.0


def merge_calendar_duplicates(ctx: Ctx, primary: list[dict], listings: list[dict]) -> list[dict]:
    """→ the events of Grapevine's and La Viña's own calendars (events_external: aagrapevine.org /
    aalavina.org) that are NOT on the calendar yet. A listing that is the same real event as one already there
    — a content/events file, a dated Drive flyer, the committee meeting or a `recurring_events:` date (La Viña
    lists each date of its monthly workshop as an all-day "Taller Mensual" whose place is the Zoom link) — is
    left out: ours wins, with its own time, words, links and flyer, and nothing is copied from the listing
    (those pages give little more than the day). The same test as the .ics feeds (same_event); the event kept
    is named in extra.also_on_calendar (the listing's category, "lv-calendar" / "gv-calendar") and
    extra.calendar_match ("url" / "online" / "title"), and (round 50) the listings' ids in extra.calendar_ids: the
    addresses a listing had on this site before it was written up by hand (its "ev-lvcal-…" one, and its readable one
    when the file's name is another — pin_event_slugs) send people on to the file's page (eleventy/event-redirects.js)."""
    kept: list[dict] = []
    dups = 0
    for ev in listings:
        match = next(((p, how) for p in primary if (how := same_event(ctx, p, ev))), None)
        if match is None:
            kept.append(ev)
            continue
        px = match[0].setdefault("extra", {})
        px.setdefault("also_on_calendar", ev.get("category"))
        px.setdefault("calendar_match", match[1])
        if match[0].get("category") == "manual" and ev.get("id") and ev["id"] not in px.setdefault("calendar_ids", []):
            px["calendar_ids"].append(str(ev["id"]))
        dups += 1
    if dups:
        log.info("GV/LV calendars: %d event(s) already on the calendar (content/events, a flyer, the committee's "
                 "own events) — shown once", dups)
    return kept


def _take_series_words(ev: dict, rec: dict) -> None:
    """Give an event the words of a `recurring_events:` series, taken from `rec` (one of the series' dates, as
    recurring_events made it): its title and summary in both languages exactly as config/site.yml writes them, in
    the series' language (`lang`: English when it has an English title) with its `machine` list (only a language
    the settings left out, translated once by recurring_events) — fixed i18n (`_fixed_i18n`), so the translation
    step never translates them again: the visitor never sees "Monthly Workshop" machine-translated from "Taller
    Mensual", nor a language pill on the committee's own words. Used for a date the host moved — the host's calendar
    listing of a skipped month (series_moved_dates) and a dated Drive flyer of the series on another day
    (series_dated_flyers) — so that day reads like every other date of the series."""
    ev.update(title=rec["title"], summary=rec["summary"], lang=rec["lang"], machine=list(rec.get("machine") or []),
              i18n={"title": dict(rec["i18n"]["title"]), "summary": dict(rec["i18n"]["summary"])},
              _fixed_i18n=True)


def series_dated_flyers(ctx: Ctx, flyers: list[dict], recurring: list[dict], committee: list[dict] = ()) -> list[dict]:
    """Dated Drive flyers ("2026-10-22 Taller Mensual … .png") of a recurring event — their title or file name
    matches its `flyer_match`. On one of the series' dates the flyer is that date's own (recurring_events gave
    it to the date already): the one-off event is left out, so the date shows once. On another day it is a date
    the host moved ("2026-11-18 Taller Mensual y Virtual de La Viña 2pm-3pm.jpeg": La Viña's workshop the week
    before Thanksgiving, whose 4th Thursday is in skip_dates) and becomes that day's card of the series, the way
    series_moved_dates takes in the host's calendar listing of a skipped month: it keeps its own day, time, link
    and flyer, and takes the series' words in both languages (title and summary as config/site.yml writes them,
    never machine-translated: _take_series_words), `extra.series_of` (the series' key — /events/ shows the
    committee's own words without a language pill, eleventy/filters/committee.js ownLangs, and the decks count
    the day among the series' dates), who holds it (`host`) and what it does not say itself: the online link and
    its platform, the meeting ID and the contact — so it is grouped and coloured like the series, has its "Join
    online" button, and the host's own calendar listing of that day is matched to it (by the online room). The
    flyer's name names the series, so this holds in any month (unlike a calendar listing, found only by its room,
    which may be another session: series_moved_dates takes in only a skipped month's). When recurring_events gave
    no date of the series (its settings could not be read), the flyer keeps its own words and takes only the host
    and the room, as before. Likewise a dated flyer of the committee meeting (`meeting: flyer_match`) on one of its
    dates (`committee`) is that meeting's flyer (committee_meetings gave it to the date), not a second event; on
    another day it stays one, with its own words. Its name saying CANCELLED (extra.cancelled) does not call the
    meeting off — only `meeting.skip_dates` does —: the chair gets a Settings problem (problems.meeting) naming the
    flyer and the date. A dated flyer that matches no series is left as it is."""
    specs = [sp for sp in ctx.series if sp.get("flyer_re") is not None]
    mt = ctx.cfg.get("meeting") if isinstance(ctx.cfg.get("meeting"), dict) else {}
    meeting_re = _flyer_pattern(mt.get("flyer_match"))[0]
    if not (specs or meeting_re) or not flyers:
        return flyers
    drive = {d["id"]: d for d in ctx.items("drive")}
    dates = {(e["extra"].get("series"), _event_day(ctx, e)) for e in recurring}
    # each series' words, from its first date (every date carries the same ones)
    words: dict[str, dict] = {}
    for e in recurring:
        words.setdefault((e.get("extra") or {}).get("series"), e)
    meeting_days = {_event_day(ctx, e) for e in committee}
    kept: list[dict] = []
    for fe in flyers:
        fx = fe.get("extra") or {}
        d = drive.get(fx.get("drive_id"))
        if meeting_re is not None and d is not None and d.get("category") == "flyers" \
                and _flyer_matches(meeting_re, d) and _event_day(ctx, fe) in meeting_days:
            log.info("flyer %s is the committee meeting's flyer on %s — not a separate event",
                     fe.get("id"), _event_day(ctx, fe))
            if fx.get("cancelled"):     # its name says CANCELLED: a flyer never calls the committee meeting off —
                # only `meeting.skip_dates` does (round 39) — so the chair is told (status.json problems.meeting)
                day = _event_day(ctx, fe)
                name = clean_text((d.get("extra") or {}).get("name") or d.get("title"))[:120]
                note = (f"the flyer “{name}” says CANCELLED, but a committee meeting is called off only with "
                        f"meeting.skip_dates — add \"{day}\" there (the meeting of {day} still shows)")
                log.warning("config/site.yml meeting: %s", note)
                before = ctx.raw_problems.get("meeting")
                ctx.raw_problems["meeting"] = (f"{before}; {note}" if before else f"config/site.yml meeting: {note}")[:2000]
            continue
        sp = next((s for s in specs if d is not None and _flyer_matches(s["flyer_re"], d)), None)
        if sp is None:
            kept.append(fe)
            continue
        if (sp["key"], _event_day(ctx, fe)) in dates:
            log.info("flyer %s is the flyer of recurring event %s on %s — not a separate event",
                     fe.get("id"), sp["key"], _event_day(ctx, fe))
            if fx.get("cancelled"):     # its name says CANCELLED / CANCELADO: that date of the series is cancelled
                for e in recurring:
                    if (e.get("extra") or {}).get("series") == sp["key"] and _event_day(ctx, e) == _event_day(ctx, fe):
                        e["extra"]["cancelled"] = True
            continue
        rec = words.get(sp["key"])
        if rec is not None:         # the series' words and key: that day's card of the series
            _take_series_words(fe, rec)
            fx["series_of"] = sp["key"]
            log.info("flyer %s is recurring event %s on %s, a date the host moved — shown as the series' date",
                     fe.get("id"), sp["key"], _event_day(ctx, fe))
        fx["host"] = sp["host"]
        if not fx.get("online_url") and sp["online_url"]:
            fx.update({"online_url": sp["online_url"], "online": True, "platform": sp["platform"]})
        for k in ("meeting_id", "contact"):
            if not fx.get(k) and sp[k]:
                fx[k] = sp[k]
        kept.append(fe)
    return kept


def _listed_by(ctx: Ctx, ev: dict) -> str:
    """Who lists an outside event, for a note: an .ics feed by name, or La Viña's / Grapevine's own calendar."""
    feed = (ev.get("extra") or {}).get("feed")
    if feed:
        return _feed_name(ctx, feed)
    return {"lv-calendar": "La Viña's calendar (aalavina.org)",
            "gv-calendar": "Grapevine's calendar (aagrapevine.org)"}.get(ev.get("category"), "a calendar")


def _series_rooms(sp: dict) -> set[str]:
    """The online room(s) of a `recurring_events:` entry (its online_url and meeting_id) — empty for an event in a
    building, like the CityWide booth."""
    return event_rooms({"extra": {"online_url": sp["online_url"], "meeting_id": sp["meeting_id"]}})


def _our_rooms(ctx: Ctx) -> list[tuple[str, set[str], MonthlyRule]]:
    """The online rooms of our own monthly meetings, each with its key and rule: the committee meeting's ("" —
    config/site.yml `meeting:` online_url / zoom_url and meeting_id) and every `recurring_events:` entry's."""
    mt = ctx.cfg.get("meeting") if isinstance(ctx.cfg.get("meeting"), dict) else {}
    out = [("", event_rooms({"extra": {"online_url": mt.get("online_url") or mt.get("zoom_url", ""),
                                       "meeting_id": mt.get("meeting_id", "")}}), meeting_rule(mt))] if mt else []
    out += [(sp["key"], _series_rooms(sp), sp["rule"]) for sp in ctx.series]
    return [(key, rooms, rule) for key, rooms, rule in out if rooms]


_ONLINE_WORDS = {"online", "linea", "virtual"}


def _names_series(sp: dict, ev: dict) -> bool:
    """A listing's title names the series: nearly the same words as its title in either language (shared / all ≥
    0.75; "(online)" / "(en línea)" aside, and "(en inglés)": title_tokens drops the language words). Every word
    counts here, "Grapevine" and "committee" too: "Grapevine Meeting" is the Grapevine Meeting, the "Grapevine & La
    Viña Committee Meeting" is not."""
    for a in sp["title"]:
        ta = title_tokens(a) - _ONLINE_WORDS
        for b in _event_titles(ev):
            tb = title_tokens(b) - _ONLINE_WORDS
            if ta and tb and len(ta & tb) / len(ta | tb) >= 0.75:
                return True
    return False


def _lists_series(ctx: Ctx, sp: dict, ev: dict, day: str, ours: list[tuple[str, set[str], MonthlyRule]]) -> bool:
    """Is an outside calendar's listing on `day` one of series `sp`'s? It is in one of the series' online rooms — and
    when another meeting of ours uses that room too (the committee meeting and the Grapevine Meeting share one Google
    Meet room, rva-tmst-vdb), only when its title names the series (_names_series) on a day that is none of the
    other meeting's: the committee meeting as neta65.org lists it, or a workshop the chair holds in the room, is
    never a moved Grapevine Meeting."""
    common = event_rooms(ev) & _series_rooms(sp)
    if not common:
        return False
    others = [rule for key, rooms, rule in ours if key != sp["key"] and rooms & common]
    if not others:
        return True
    d = date.fromisoformat(day)
    if any(nth_weekday(d.year, d.month, r.weekday, r.week_of_month) == d for r in others):
        return False
    return _names_series(sp, ev)


def series_listing_notes(ctx: Ctx, listings: list[dict], recurring: list[dict] = ()) -> list[str]:
    """Notes for the chair: an outside calendar (La Viña's or Grapevine's own, an .ics feed) lists a recurring
    event — the same online room as the series — on ANOTHER day of a month for which the rule gives an upcoming
    date. The host may have moved that month's date (La Viña has held its monthly workshop on the Thursday before
    Thanksgiving and Christmas). Nothing is changed: the calendar's listing is shown (not ours to hide) and so is
    the rule's date until the chair adds it to skip_dates. A month whose rule date is already in skip_dates is
    left to the host's calendar (series_moved_dates): no note. Nor is there one for a month whose rule date a
    calendar lists itself (`recurring`: the dates merge_calendar_duplicates / merge_feed_duplicates matched) —
    the date did not move; the other listing in that room is another session. Nor for a month before the series'
    first date (`starts`), or a listing of another meeting of ours in a shared room (_lists_series)."""
    notes: list[str] = []
    today = ctx.today_local.isoformat()
    listed = {(e["extra"].get("series"), _event_day(ctx, e)) for e in recurring
              if e["extra"].get("also_on_calendar") or e["extra"].get("also_in_feed")}
    ours_rooms = _our_rooms(ctx)
    for sp in ctx.series:
        rooms = _series_rooms(sp)
        if not rooms:
            continue
        rule = sp["rule"]
        for ev in listings:
            day = _event_day(ctx, ev)
            if not day or day < today or not _lists_series(ctx, sp, ev, day, ours_rooms):
                continue
            ours = nth_weekday(int(day[:4]), int(day[5:7]), rule.weekday, rule.week_of_month)
            if ours is None or ours.isoformat() in (day, *rule.skip) or ours.isoformat() < today \
                    or (rule.starts and ours.isoformat() < rule.starts):
                continue
            if (sp["key"], ours.isoformat()) in listed:
                continue
            msg = (f"{sp['name']}: {_listed_by(ctx, ev)} lists it on {day} ({ev.get('url')}), but the rule gives "
                   f"{ours.isoformat()} — if that month's date moved, add \"{ours.isoformat()}\" to its skip_dates "
                   "(the calendar's own listing stays on the Events page)")
            if msg not in notes:
                notes.append(msg)
    return notes


def series_moved_dates(ctx: Ctx, listings: list[dict], recurring: list[dict]) -> int:
    """A month the rule leaves out (`skip_dates`) is left to the host's own calendar — and the date it lists there
    IS that month's date of the series (La Viña's "Taller Mensual" on Thursday, Nov 19: the workshop the week
    before Thanksgiving). Such a listing — in the series' online room, on one day of a month whose rule date is
    skipped — stays the calendar's event (its own day, its link, "Time not listed", as La Viña gives no time),
    but takes the series' words in both languages (title and summary, as written in config/site.yml — never
    "Monthly Workshop" machine-translated from "Taller Mensual": _take_series_words), who holds it (`host`), the
    meeting ID, the contact, the platform and the date's flyer (one dated that day or month; the series' undated
    flyer only when the date keeps the series' weekday and time, a day-only listing on that weekday included —
    _keeps_rule_time). `extra.series_of` names the series, so /events/ shows the day as that month's card of the
    series (every date is a card of its own since round 30), and the visitor sees ONE workshop with a moved date,
    not two events with different schedules. (A dated Drive flyer of
    the series on another day is taken in the same way, earlier: series_dated_flyers — and the host's listing of
    that day is then matched to it, merge_calendar_duplicates, and never reaches this step.) A month whose rule
    date is not skipped is the chair's to settle
    (series_listing_notes): left as it is; so is a listing of another meeting of ours in a shared room (the
    committee meeting in the Grapevine Meeting's Google Meet room: _lists_series). → how many listings were taken
    in."""
    taken = 0
    ours_rooms = _our_rooms(ctx)
    for sp in ctx.series:
        rooms = _series_rooms(sp)
        rule = sp["rule"]
        rec = next((e for e in recurring if (e.get("extra") or {}).get("series") == sp["key"]), None)
        if not rooms or not rule.skip or rec is None:
            continue
        flyers = None
        for ev in listings:
            day = _event_day(ctx, ev)
            if not day or _multi_day(ctx, ev) or not _lists_series(ctx, sp, ev, day, ours_rooms):
                continue                # (a convention over several days in that room is something else)
            ours = nth_weekday(int(day[:4]), int(day[5:7]), rule.weekday, rule.week_of_month)
            if ours is None or ours.isoformat() == day or ours.isoformat() not in rule.skip:
                continue
            if flyers is None:
                flyers = series_flyers(ctx, sp["flyer_re"])
            _take_series_words(ev, rec)
            ex = ev.setdefault("extra", {})
            ex.update(host=sp["host"], series_of=sp["key"], online=True)
            for k in ("online_url", "platform", "meeting_id", "contact"):
                if sp[k] and not ex.get(k):
                    ex[k] = sp[k]
            fly = pick_flyer(flyers, day, regular=_keeps_rule_time(ctx, ev, rule))
            if fly and not ex.get("flyer_url"):
                ex.update(flyer_url=fly["url"], flyer_thumb=fly["thumb"])
            log.info("%s: %s lists it on %s, a month its rule skips — shown as that month's date",
                     sp["key"], _listed_by(ctx, ev), day)
            taken += 1
    return taken


def meeting_notes(mt: dict) -> list[str]:
    """Notes for the chair about config/site.yml `meeting:` (status.json problems.meeting → a Settings problem in the
    run summary): skip dates that are no meeting day, guest speakers left out (or without a topic), a speaker_until
    or a flyer_match that cannot be used. The rest of the meeting still shows."""
    notes = meeting_skip_notes(mt) + meeting_speakers(mt)[1] + speaker_until(mt)[1]
    flyer_note = _flyer_pattern(mt.get("flyer_match"))[1]
    return notes + ([flyer_note] if flyer_note else [])


def build_events(ctx: Ctx) -> list[dict]:
    evs: dict[str, dict] = {}
    try:        # `meeting:` skip dates that are not a meeting day, speakers left out …: ignored, and the chair is told
        notes = meeting_notes(ctx.cfg.get("meeting") if isinstance(ctx.cfg.get("meeting"), dict) else {})
    except Exception as e:
        notes = [f"the settings could not be read ({type(e).__name__})"]
    if notes:
        log.warning("config/site.yml meeting: %s", "; ".join(notes))
        ctx.raw_problems["meeting"] = ("config/site.yml meeting: " + "; ".join(notes))[:2000]
    try:
        committee = committee_meetings(ctx)
    except Exception as e:  # a bad `meeting:` edit in config/site.yml must not stop the daily update
        log.error("committee meetings skipped — config/site.yml `meeting:` problem: %s: %s", type(e).__name__, e)
        ctx.raw_problems["meeting"] = f"config/site.yml meeting: {type(e).__name__}: {e}"[:200]
        committee = []
    try:
        recurring = recurring_events(ctx)
    except Exception as e:  # likewise for `recurring_events:` (recurring_events() already skips bad entries)
        log.error("recurring events skipped — config/site.yml `recurring_events:` problem: %s: %s", type(e).__name__, e)
        ctx.raw_problems["recurring_events"] = f"config/site.yml recurring_events: {type(e).__name__}: {e}"[:200]
        recurring = []
    flyers: list[dict] = []
    seen_flyers: set[tuple] = set()
    # The same flyer uploaded twice (a PDF and a picture of it, "X.pdf" + "X (1).jpg") is ONE event, the
    # PDF's: same title, start, end and place. Two different flyers of one day (a GV and an LV workshop at
    # the same place and time) stay two events.
    for fe in sorted(flyer_events(ctx), key=lambda e: (not e["extra"].get("is_pdf"), e["id"])):
        fx = fe["extra"]
        key = (fold(clean_text(fe.get("title"))), fx.get("start"), fx.get("end"), fold(clean_text(fx.get("location"))))
        if key not in seen_flyers:
            seen_flyers.add(key)
            flyers.append(fe)
    try:        # a recurring event's (or the committee meeting's) dated flyers: that date's flyer (one card), or a
        # moved date of the series (that day's card of the series, with the series' words)
        flyers = series_dated_flyers(ctx, flyers, recurring, committee)
    except Exception as e:
        log.error("recurring events' dated flyers not checked: %s: %s", type(e).__name__, e)
    manual = safe_each([i for i in ctx.items("manual_events") if i.get("kind") == "event"], prep, "event")
    ours = manual + flyers + recurring + committee
    try:        # optional outside calendars: never allowed to stop the update
        feed = ics_events(ctx)
        # The same real event in a feed and on the calendar already (content/events, a dated flyer, the
        # committee meeting, a recurring_events date) is shown once: the hand-written one wins, the feed
        # only fills what it leaves out (never on the committee's own events).
        feed = merge_feed_duplicates(ctx, ours, feed)
    except Exception as e:
        log.error("ics feeds skipped: %s: %s", type(e).__name__, e)
        feed = []
    external = safe_each([i for i in ctx.items("events_external") if i.get("kind") == "event"], prep, "event")
    try:        # Grapevine's / La Viña's own calendars: a date we already show (La Viña's "Taller Mensual" on a
        # date of its monthly workshop) is shown once — ours
        external = merge_calendar_duplicates(ctx, ours, external)
    except Exception as e:
        log.error("GV/LV calendar duplicates not checked: %s: %s", type(e).__name__, e)
    try:        # a recurring event that a calendar lists on another day of the month: the chair is told
        listed = series_listing_notes(ctx, external + feed, recurring)
    except Exception as e:
        log.error("recurring events' calendar dates not checked: %s: %s", type(e).__name__, e)
        listed = []
    try:        # …unless the rule skips that month: then the calendar's day is the series' date of that month
        series_moved_dates(ctx, external + feed, recurring)
    except Exception as e:
        log.error("recurring events' moved dates not checked: %s: %s", type(e).__name__, e)
    if listed:              # (status.json problems.recurring_events → a Settings problem in the run summary)
        for m in listed:
            log.warning("config/site.yml %s", m)
        before, text = ctx.raw_problems.get("recurring_events"), " / ".join(listed)
        ctx.raw_problems["recurring_events"] = (f"{before} / {text}" if before else f"config/site.yml {text}")[:2000]
    groups = [("committee", committee), ("recurring", recurring), ("flyer", flyers),
              ("external", external), ("manual", manual), ("ics", feed)]
    file_notes: list[str] = []          # slips in content/events files (→ status.json problems.content_events)
    for _label, items in groups:
        for ev in items:
            # (one event in a form this cannot read — its details not a mapping, an own_i18n that is a list — is left
            # out and named, never a crash of the whole build: review N2-8)
            try:
                ev.setdefault("extra", {})
                ex = ev["extra"]
                if not ex.get("start"):
                    ex["start"] = ev.get("date")
                if not ex.get("start"):
                    continue
                # extra.tentative: present (true) only on an event whose details are not final yet
                if ex.get("tentative") is True or (ex.get("tentative") and str(ex["tentative"]).strip().lower()
                                                   in ("1", "true", "yes", "y", "si", "sí", "on")):
                    ex["tentative"] = True
                else:
                    ex.pop("tentative", None)
                # extra.cancelled (since round 37): present (true) only on an event that will not take place — it stays
                # among the others through every step here (a feed's copy of it is still recognised: never shown as a new
                # event) and leaves them only when events.json is written (split_cancelled)
                if ex.get("cancelled") is True or (ex.get("cancelled") and str(ex["cancelled"]).strip().lower()
                                                   in ("1", "true", "yes", "y", "si", "sí", "on")):
                    ex["cancelled"] = True
                else:
                    ex.pop("cancelled", None)
                    ex.pop("cancelled_note", None)
                # a place that is not known yet ("Venue to be announced"): never shown as an address. The
                # file's own `location` decides; `location_es` / `location_en` only when there is no location.
                base_loc = clean_text(ex.get("location"))
                own_loc = dict(own_words(ev).get("location") or {})
                if location_is_tba(base_loc) or (not base_loc and own_loc
                                                 and all(location_is_tba(v) for v in own_loc.values())):
                    ex["location_tba"] = True
                else:
                    ex.pop("location_tba", None)
                if _label == "manual" and base_loc:
                    stale = [f"location_{lang}" for lang, v in own_loc.items() if location_is_tba(v)]
                    if stale and not location_is_tba(base_loc):
                        file_notes.append(f"{_written_in(ev)}: {' / '.join(stale)} says the venue is not known yet, but "
                                          f"location: gives “{base_loc}” — that place is shown in both languages. "
                                          f"Delete the {' / '.join(stale)} line.")
                    real = [f"location_{lang}" for lang, v in own_loc.items() if not location_is_tba(v)]
                    if real and location_is_tba(base_loc):
                        file_notes.append(f"{_written_in(ev)}: location: says the venue is not known yet, but "
                                          f"{' / '.join(real)} gives a place — put the place in location: too.")
                # A content/events file gives only the online link (`online_url:`, or one a calendar filled in): its
                # platform comes from that link, as for `recurring_events:` and the calendars' events — so the card says
                # "Online on Zoom" / "En línea por Zoom" (content/events/README.md), not just "Online".
                if _label == "manual" and not ex.get("platform") and (platform := platform_of(ex.get("online_url"))):
                    ex["platform"] = platform
                evs.setdefault(ev["id"], ev)
            except Exception as e:  # noqa: BLE001
                ctx.note_item(site_source(ev) or "events", f"event {ev.get('id')} ({_event_where(ev)}) left out — "
                                                           f"{type(e).__name__}: {e}")
    if file_notes:
        for m in file_notes:
            log.warning("content/events: %s", m)
        ctx.raw_problems["content_events"] = " / ".join(file_notes)[:2000]
    return order_events(ctx, evs.values())


def is_cancelled(ev: dict) -> bool:
    """An event that will not take place (since round 37: content/events `cancelled: true`, announcements.py
    event_cancelled → extra.cancelled, made exactly True by build_events)."""
    return (ev.get("extra") or {}).get("cancelled") is True


def split_cancelled(events: Iterable[dict]) -> tuple[list[dict], list[dict]]:
    """events.json's two lists (since round 37), each in the order given: (`items` — every event the pages list —,
    `cancelled` — the cancelled ones, which no page lists: their address shows a "Cancelled" notice until their day
    is over, src/pages/event-share-cancelled.njk, and the calendar feeds mark them cancelled). Split when the file is
    written — after the translations (a notice page in Spanish uses the event's Spanish words) and order_events (the
    same keep rules) — so a cancelled event stays among the others through every step before: a calendar feed's or
    La Viña's calendar's copy of it (merge_feed_duplicates, merge_calendar_duplicates) is still recognised as the
    same event and never shows up as a new one."""
    items: list[dict] = []
    cancelled: list[dict] = []
    for ev in events:
        (cancelled if is_cancelled(ev) else items).append(ev)
    return items, cancelled


# A Drive file's id in a link to it: "…/file/d/<id>/view", "…open?id=<id>", "…uc?id=<id>", Google's picture of it
# ("lh3.googleusercontent.com/d/<id>=w600")
_DRIVE_FILE_ID = re.compile(r"(?:drive\.google\.com/(?:file/d/|open\?(?:[^#]*&)?id=|uc\?(?:[^#]*&)?id=)"
                            r"|googleusercontent\.com/d/)([\w-]{10,})")


def _event_drive_ids(ev: dict) -> set[str]:
    ex = ev.get("extra") or {}
    out = {m.group(1) for v in (ex.get("flyer_url"), ex.get("flyer_thumb"), ev.get("image"))
           if isinstance(v, str) and (m := _DRIVE_FILE_ID.search(v))}
    if ex.get("drive_id"):
        out.add(str(ex["drive_id"]))
    return out


def cancelled_flyer_ids(events: Iterable[dict]) -> set[str]:
    """The Drive files that are the flyer of a cancelled event and of no other event (since round 37): What's New
    leaves them out (plan_whatsnew), and so do the site's flyer lists — the Documents page, What's New, the search: the
    build leaves them out of drive.json's and whatsnew.json's items too (src/_data/db.js) — so a cancelled event's
    flyer is never offered to share, even before it is moved out of the flyers folder on the Drive."""
    evs = list(events)
    gone = {fid for ev in evs if is_cancelled(ev) for fid in _event_drive_ids(ev)}
    kept = {fid for ev in evs if not is_cancelled(ev) for fid in _event_drive_ids(ev)}
    return gone - kept


def drive_file_id(it: dict) -> str:
    """A drive.json item's Drive file id (extra.file_id, else its id after "drive:")."""
    return str((it.get("extra") or {}).get("file_id") or str(it.get("id") or "").removeprefix("drive:"))


def order_events(ctx: Ctx, events: Iterable[dict]) -> list[dict]:
    """events.json's list: the upcoming events (soonest first, extra.past false), then the past ones kept (newest
    first, extra.past true). Also used for the events a build carries over from the last one (carry_unreadable).
    A cancelled event that is over is kept CANCELLED_KEEP_PAST_DAYS days, outside the PAST_EVENTS_KEEP places (the
    file's `cancelled` list holds it: split_cancelled)."""
    evs = list(events)
    cutoff = ctx.now_ts - 86400
    upcoming = [e for e in evs if event_end_ts(ctx, e) >= cutoff]
    over = [e for e in evs if event_end_ts(ctx, e) < cutoff and e.get("category") != "committee"]
    gone = ctx.now_ts - CANCELLED_KEEP_PAST_DAYS * 86400
    called_off = [e for e in over if is_cancelled(e) and event_end_ts(ctx, e) >= gone]
    over = [e for e in over if not is_cancelled(e)]
    # Past dates of a recurring event (the last RECURRING_KEEP_PAST_DAYS days) are kept for the calendar
    # feed only — they do not use up the PAST_EVENTS_KEEP places of real past events.
    past = [e for e in over if e.get("category") != "recurring"]
    upcoming.sort(key=lambda e: (event_start_ts(e), e["id"]))
    past.sort(key=lambda e: (-event_start_ts(e), e["id"]))
    kept = past[:PAST_EVENTS_KEEP] + [e for e in over if e.get("category") == "recurring"] + called_off
    kept.sort(key=lambda e: (-event_start_ts(e), e["id"]))
    for e in upcoming:
        e["extra"]["past"] = False
    for e in kept:
        e["extra"]["past"] = True
    return upcoming + kept


# Readable addresses (since the events list's redesign, November 2026): an event made from a dated Drive flyer or
# taken from an outside calendar gets `extra.slug` — its day and its title, "2026-10-31-grapevine-committee-crash" —
# so its page is /events/2026-10-31-grapevine-committee-crash/ instead of /events/ev-flyer-1cijzw73s0hbgb4wr6qosuit…/
# (eleventy/filters/committee.js eventAnchor takes extra.slug as a content/events file's name). The address must not
# move with every daily update, so a slug is PINNED: made once, the first time the event is seen, and kept from the
# last events.json by the event's id (a flyer's Drive file, a calendar listing's own id) — a title the flyer's name or
# the calendar changes later leaves it as it is. Only a new DAY makes a new slug (an address that names the wrong day
# would mislead): the old one goes to `extra.slug_aliases` (the last READABLE_ALIASES_KEEP), and the site writes a
# page at each old address — and at the event's old "ev-…" address — that sends the visitor on
# (src/pages/event-share-redirect.njk). Two events of one day and one title: the later one ends in "-2", "-3" ….
# A hand-written event (content/events: its file's name already), a monthly date and a committee meeting keep theirs.
# (round 38) A listing of Grapevine's or La Viña's own calendar that the magazine moves to another day usually gets a
# new page there too — its address holds the day, /get-involved/events/2027-01-08/64th-seta-convention —, so a new id
# here (scripts/sync/events_external.py: a hash of that address). It is taken for the same event when a listing of the
# same calendar that the last file had still to come is gone, and the new one has the same name there (its address's
# last part, else its title) within CALENDAR_MOVE_DAYS days of it: the new one keeps the old one's addresses as its
# aliases — its readable one and its "ev-gvcal-…" one —, so they send people on too. A listing renamed AND moved is a
# new event: its old addresses lead nowhere (as before the readable addresses).
READABLE_SLUG_TITLE_MAX = 60
READABLE_ALIASES_KEEP = 5
CALENDAR_MOVE_DAYS = 62
_OWN_ADDRESS = ("manual", "recurring", "committee")
_CALENDARS = ("gv-calendar", "lv-calendar")
# (round 38) little words a title cut at READABLE_SLUG_TITLE_MAX does not end on ("…-un-camino-a-la" → "…-un-camino")
_SLUG_TAIL_WORDS = frozenset("a an and at de del el en for in la las los of on or the to un una y".split())
# (round 43) how to join an online meeting in a title ("Open meeting Zoom ID 823 4567 8901 Passcode: 12345", "… https://
# us02web.zoom.us/j/…?pwd=…"): an address, a passcode after its word, a Google Meet code after "Meet" or "code", a number
# as long as a meeting ID or a phone number — and, from a title that had one of these, a short code after its word
_SLUG_JOIN_RE = re.compile(
    r"https?://\S+|\b(?:[a-z0-9-]+\.)+[a-z]{2,}/\S*"
    r"|\b(?:pass\s*code|password|pwd|contrase[ñn]a|c[oó]digo de acceso)\b\s*(?:(?:is|es)\s+)?(?:[:#=]\s*\S+|\S*\d\S*)"
    r"|\b(?:meet|code|c[oó]digo)\b[\s:#(-]*[a-z]{3}-[a-z]{4}-[a-z]{3}\b"
    r"|(?<!\w)(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3,4}[\s.-]?\d{3,4}(?!\d)", re.I)
_SLUG_JOIN_TOO_RE = re.compile(r"\b(?:ids?|code|c[oó]digo|clave|pin)\b\s*(?:[:#=]\s*)?(?=\S*\d)\S{3,}", re.I)


def readable_slug(day: str, title: str) -> str:
    """An event's readable slug: its day ("YYYY-MM-DD") and its title in a few words — cut at a word, at most
    READABLE_SLUG_TITLE_MAX characters, never ending on a little word such as "a", "la", "de", "the"
    ("2027-01-29-xlii-reunion-de-a-a-zona-norte-de-texas-a-a-un-camino"). Since round 43 never a meeting ID, a passcode, a
    code or a link a title gives: the address is the most public copy of it (the page's own title leaves them out too:
    eleventy/filters/committee.js tidyBrackets)."""
    text = clean_text(title)
    said = _SLUG_JOIN_RE.sub(" ", text)
    if said != text:
        text = clean_text(_SLUG_JOIN_TOO_RE.sub(" ", said))
    words = slugify(text or "event", 200)
    if len(words) > READABLE_SLUG_TITLE_MAX:
        cut = words[:READABLE_SLUG_TITLE_MAX + 1]
        words = cut.rsplit("-", 1)[0] if "-" in cut else words[:READABLE_SLUG_TITLE_MAX]
        parts = words.split("-")
        while len(parts) > 1 and parts[-1] in _SLUG_TAIL_WORDS:
            parts.pop()
        words = "-".join(parts)
    return f"{day}-{words.strip('-') or 'event'}"


def _listing_name(it: dict) -> str:
    """A calendar listing's own name on the magazine's site: the last part of its page's address
    ("64th-seta-convention"), else its title — folded as a slug."""
    path = urlsplit(str(it.get("url") or "")).path.rstrip("/")
    last = unquote(path.rsplit("/", 1)[-1]) if path else ""
    if last and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", last):
        return slugify(last, 200)
    return slugify(clean_text(it.get("title") or ""), 200)


def _legacy_anchor(eid: str) -> str:
    """An event's address before it had a readable one: "ev-" and its id ("ev:gvcal:10b73392e7d8" →
    "ev-gvcal-10b73392e7d8" — eleventy/event-redirects.js oldAnchors' "legacy" one)."""
    return "ev-" + slugify(re.sub(r"^ev:", "", eid), 200)


def _moved_listings(ctx: Ctx, events: list[dict], prev_items: list[dict]) -> dict[str, dict]:
    """The calendar listings of this update that are a listing of the last file moved to another day (see above) →
    {new id: the old record}. Each old one at most once, to the new one nearest its day."""
    ids = {str(ev.get("id")) for ev in events}
    known = {str(it.get("id")) for it in prev_items}
    gone = [it for it in prev_items if it.get("category") in _CALENDARS and str(it.get("id")) not in ids
            and not (it.get("extra") or {}).get("past")]
    out: dict[str, dict] = {}
    for ev in events:
        eid = str(ev.get("id"))
        if ev.get("category") not in _CALENDARS or eid in known or not gone:
            continue
        day = _event_day(ctx, ev)
        if not day:
            continue
        name = _listing_name(ev)
        best, gap = None, None
        for it in gone:
            old_day = _event_day(ctx, it)
            if it.get("category") != ev.get("category") or not old_day or _listing_name(it) != name:
                continue
            d = abs((date.fromisoformat(day) - date.fromisoformat(old_day)).days)
            if d <= CALENDAR_MOVE_DAYS and (gap is None or d < gap):
                best, gap = it, d
        if best is not None:
            out[eid] = best
            gone.remove(best)
    return out


def pin_event_slugs(ctx: Ctx, events: list[dict], previous: Any) -> list[dict]:
    """Give each event made from a flyer or an outside calendar its readable slug (see above), the last events.json's
    one when it has one for that id and day (`previous`: that file, items and cancelled). → `events`, changed in
    place. Every slug an event keeps is reserved BEFORE any new one is made — and so is every old one it sends people
    on from (its aliases) —, so a new event of the same day and title never takes an address another event already
    has, whatever the list's order: the new one is the one that ends in "-2" (and so is an event that moves onto a day
    where another one holds the plain slug)."""
    prev_doc = previous if isinstance(previous, dict) else {}
    before: dict[str, dict] = {}
    prev_items: list[dict] = []
    for it in [*(prev_doc.get("items") or []), *(prev_doc.get("cancelled") or [])]:
        if isinstance(it, dict) and it.get("id") and isinstance(it.get("extra"), dict):
            before.setdefault(str(it["id"]), it["extra"])
            prev_items.append(it)
    # (a calendar listing the magazine moved to another day: its old addresses, as aliases — see above)
    moved = _moved_listings(ctx, events, prev_items)
    # who holds each address: "" for a content/events file, a monthly date, a committee meeting (their own names)
    owner: dict[str, str] = {str((ev.get("extra") or {}).get("slug")): "" for ev in events
                             if ev.get("category") in _OWN_ADDRESS and (ev.get("extra") or {}).get("slug")}
    # …and the address each flyer's or listing's event keeps today: never a file's old one (round 60)
    held = {str(before[eid].get("slug")) for ev in events if ev.get("category") not in _OWN_ADDRESS
            and (eid := str(ev.get("id"))) in before and (day := _event_day(ctx, ev))
            and str(before[eid].get("slug") or "").startswith(day + "-")}
    plans: list[list] = []                  # [event, its id, its day, the slug it keeps ("" none), its aliases]
    for ev in events:
        ev.setdefault("extra", {})
        if ev.get("category") in _OWN_ADDRESS:
            # (round 50) a content/events file written up for a calendar listing (merge_calendar_duplicates: its
            # calendar_ids) keeps its file's name as its address; the listing's readable address of the last file, when
            # it is another, sends people on to it (its aliases, as a moved listing's), and so does its "ev-…" one
            # (eleventy/event-redirects.js oldAnchors reads calendar_ids)
            ex = ev["extra"]
            own = str(ex.get("slug") or "")
            # (and what the last file gave this event: once merged away, its listing is in no later file — and the
            # magazine may drop the listing —, so its old addresses come from the event's own last record, every
            # sync after the first; the last READABLE_ALIASES_KEEP of each)
            mine = before.get(str(ev.get("id")), {}) if ev.get("id") else {}
            ids = [str(i) for i in [*(mine.get("calendar_ids") or []), *(ex.get("calendar_ids") or [])] if i]
            ids = list(dict.fromkeys(ids))[-READABLE_ALIASES_KEEP:]
            if ids:
                ex["calendar_ids"] = ids
            # (round 60) the names its file had before (`moved_from:`) are the file's to say, each sync anew — one that
            # is another event's address is left out
            said = {*(mine.get("moved_from") or [])}
            kept = [a for a in [*(mine.get("slug_aliases") or []), *(ex.get("slug_aliases") or [])]
                    if isinstance(a, str) and a and a not in said]
            for lid in ids:
                gx = before.get(lid, {})
                kept += [a for a in [*(gx.get("slug_aliases") or []), gx.get("slug")] if isinstance(a, str) and a]
            kept += [a for a in ex.get("moved_from") or [] if a not in owner and a not in held]
            kept = [a for a in dict.fromkeys(kept) if a != own][-READABLE_ALIASES_KEEP:]
            if kept:
                ex["slug_aliases"] = kept
                for a in kept:                  # (reserved: a new event of that day and title ends in "-2")
                    owner.setdefault(a, "")
            continue
        day = _event_day(ctx, ev)
        if not day:
            continue
        eid = str(ev.get("id"))
        old = before.get(eid, {})
        slug = str(old.get("slug") or "")
        aliases = [a for a in (old.get("slug_aliases") or []) if isinstance(a, str) and a]
        if eid in moved:                                # its listing moved: the old one's addresses send people on
            gone = moved[eid]
            gx = gone.get("extra") or {}
            aliases = [*[a for a in (gx.get("slug_aliases") or []) if isinstance(a, str) and a],
                       *([str(gx["slug"])] if gx.get("slug") else []), _legacy_anchor(str(gone["id"])), *aliases]
        if slug and not slug.startswith(day + "-"):     # its day changed: a new address, the old one sends people on
            aliases.append(slug)
            slug = ""
        plans.append([ev, eid, day, slug, aliases])
    # 1) the slugs kept, first (a slug two events claim — a hand-edited file — stays with the first)
    for plan in plans:
        if plan[3] and plan[3] not in owner:
            owner[plan[3]] = plan[1]
        else:
            plan[3] = ""
    # …and the old addresses, each for the event that had it (it may come back to it)
    alias_of = {a: plan[1] for plan in plans for a in plan[4] if a not in owner}
    # 2) the new ones
    for plan in plans:
        ev, eid, day, slug, aliases = plan
        if not slug:
            base = readable_slug(day, ev.get("title") or "")
            slug, n = base, 2
            while slug in owner or alias_of.get(slug, eid) != eid:
                slug, n = f"{base}-{n}", n + 1
            owner[slug] = eid
        ex = ev["extra"]
        ex["slug"] = slug
        aliases = [a for a in dict.fromkeys(aliases) if a != slug][-READABLE_ALIASES_KEEP:]
        if aliases:
            ex["slug_aliases"] = aliases
        else:
            ex.pop("slug_aliases", None)
    return events


# =========================================================================== translation
def other(lang: str) -> str:
    return "es" if lang == "en" else "en"


_PAREN_TAIL_RE = re.compile(r"^(?P<main>.*\S)\s*\((?P<tail>[^()]+)\)\s*$", re.S)


def given_translation(text: str, src: str) -> tuple[str, str] | None:
    """A text that ends with its own translation in parentheses — La Viña's podcast's description "Cada semana
    grabamos nuestra reunión abierta en línea y creamos este pódcast. (Each week we record our online open meeting
    and create this podcast.)" → (the text in `src`, its writer's translation into the other language); None for
    any other text. Only a parenthesis about as long as the text before it, in the other language, counts — so
    "… (en español)" or "(Season 2)" is never taken for one."""
    m = _PAREN_TAIL_RE.match(text or "")
    if not m or src not in LANGS:
        return None
    main, tail = m["main"].strip(), m["tail"].strip()
    if len(tail) < 20 or not 0.5 <= len(tail) / max(1, len(main)) <= 2:
        return None
    if T.detect_language(tail, src) != other(src) or T.detect_language(main, other(src)) != src:
        return None
    return main, tail


# Short labels inside `extra` that get their own i18n entry (item kind → extra keys).
LABEL_FIELDS = {"article": ("section", "topic", "issue_theme", "department")}
# Fields that are titles: their machine English (from Spanish) is written in Title Case, like the
# Grapevine's own titles ("Atados por la misma enfermedad" → "Bound by the Same Illness").
TITLE_FIELDS = ("title", "section", "topic", "issue_theme", "department", "album", "theme")


def en_title_case(pair: dict, src: str | None) -> dict:
    """Title Case for the machine-translated English of a Spanish title (in place)."""
    if src == "es" and isinstance(pair.get("en"), str):
        pair["en"] = T.title_case_en(pair["en"])
    return pair


def text_fields(it: dict) -> list[tuple[str, str, bool, str | None]]:
    """(field, original text, is_markdown, source language or None = the item's) that get an
    i18n entry by machine translation."""
    ex = it.get("extra") or {}
    kind = it.get("kind")
    # a magazine cover's title and album are written by rule in both languages (local_fields), a committee photo's are
    # its own names (name_fields): never asked of the translator
    cover = is_cover(it)
    named = committee_photo(it)
    fields: list[tuple[str, str, bool, str | None]] = [
        *([] if cover or named else [("title", it.get("title") or "", False, None)]),
        ("summary", it.get("summary") or "", False, None)]
    if kind == "announcement" or (kind == "event" and ex.get("body_md")):
        fields.append(("body_md", str(ex.get("body_md") or ""), True, None))
    for k in LABEL_FIELDS.get(kind or "", ()):
        v = ex.get(k)
        if isinstance(v, str) and clean_text(v):          # (articles' "department" is sometimes a bool)
            fields.append((k, clean_text(v), False, None))
    album = ex.get("album")
    if it.get("source") == "drive" and isinstance(album, str) and clean_text(album) and not cover and not named:
        a = clean_text(album)
        fields.append(("album", a, False, T.detect_language(a, it.get("lang") if it.get("lang") in LANGS else "en")))
    if kind == "meeting" and not weekly_open_labels(it):  # structured fields missing → translate the text
        fields += [(k, clean_text(ex.get(k)), False, None) for k in ("day", "time", "time_central", "sentence")
                   if isinstance(ex.get(k), str) and ex.get(k)]
    if kind == "topic" and clean_text(ex.get("theme")) and clean_text(ex.get("theme")) != it.get("title"):
        fields.append(("theme", clean_text(ex.get("theme")), False, None))
    return fields


def name_fields(it: dict) -> list[tuple[str, str, str | None]]:
    """(field, text, source language or None = the item's) of a committee photo's own names (committee_photo): its
    title (the file's name) and album (the Drive folder's) — in both languages as the committee wrote them, or in the
    other language as overrides.yml writes them by hand (I18n.name_pair). Never machine-translated, never "machine".
    The album's language comes from the folder's name alone ("en" when it can't tell), as finish_group decides it:
    every photo of an album gets the same names, whatever the language of the photo's own file name (Colombia's
    "AA-El-Mensaje" in International-Equivalent got the folder's English name on /es/photos/, Belgium's the
    hand-written Spanish one)."""
    if not committee_photo(it):
        return []
    out: list[tuple[str, str, str | None]] = [("title", it.get("title") or "", None)]
    album = (it.get("extra") or {}).get("album")
    if isinstance(album, str) and clean_text(album):
        a = clean_text(album)
        out.append(("album", a, T.detect_language(a, "en")))
    return out


def own_words(it: dict) -> dict[str, dict[str, str]]:
    """The author's own translations of a hand-written item (content/events, content/bulletin:
    `title_es`, `summary_es` … → announcements.py → `extra.own_i18n`): {field: {lang: text}}. They are
    used instead of a machine translation, and only a language left out is machine-translated."""
    own = (it.get("extra") or {}).get("own_i18n")
    if not isinstance(own, dict):
        return {}
    out: dict[str, dict[str, str]] = {}
    for field, texts in own.items():
        if isinstance(texts, dict):
            kept = {lang: v.strip() if field == "body_md" else clean_text(v)
                    for lang, v in texts.items() if lang in LANGS and isinstance(v, str) and v.strip()}
            if kept:
                out[str(field)] = kept
    return out


def location_pair(it: dict, own: dict[str, dict[str, str]], src: str | None) -> dict[str, str] | None:
    """An event's place in both languages (`i18n.location`) — never machine-translated (addresses and
    group names stay as written). The file's own `location` is its language's text; `location_es`
    (`location_en` in a Spanish file) the other one (`extra.own_i18n.location`). A place that is not known
    yet ("Venue to be announced", "TBA") without the other language written gets the site's own words
    ("Lugar por anunciarse"). None when there is nothing language-specific: the pages then show
    `extra.location` as it is. The file's `location` decides whether the place is known: a
    `location_es: "Lugar por anunciarse"` left behind after the venue was confirmed never hides it
    (build_events notes the slip in problems.content_events)."""
    if it.get("kind") != "event":
        return None
    base = clean_text((it.get("extra") or {}).get("location"))
    mine = dict(own.get("location") or {})
    if base and not location_is_tba(base):
        mine = {lang: v for lang, v in mine.items() if not location_is_tba(v)}
    tba = location_is_tba(base) or (not base and bool(mine) and all(location_is_tba(v) for v in mine.values()))
    if not mine and not tba:
        return None
    lang0 = src if src in LANGS else "en"
    pair: dict[str, str] = {}
    for lang in LANGS:
        if lang == lang0 and base:
            pair[lang] = base
        elif mine.get(lang):
            pair[lang] = mine[lang]
        elif tba:
            pair[lang] = TBA_LOCATION[lang]
        else:
            pair[lang] = base or next(iter(mine.values()), "")
    return pair


def local_fields(it: dict) -> dict[str, dict]:
    """i18n entries written by rules (never machine-translated): issue labels, Weekly Open times,
    the writer's place ("Nueva Jersey" → "New Jersey"; from extra.geo, see scripts/sync/geo.py), a magazine
    cover's title and album (drive.cover_title / cover_album: "Grapevine — November 2026" / "Grapevine — Noviembre
    2026", "Grapevine covers 2026" / "Portadas de Grapevine 2026"; a cover whose month is unknown keeps its file
    name's title in both)."""
    ex = it.get("extra") or {}
    out: dict[str, dict] = {}
    if is_cover(it):
        c, own = ex["cover"], clean_text(it.get("title"))
        out["title"] = {lang: cover_title(c, lang) or own for lang in LANGS}
        out["album"] = {lang: cover_album(c, lang) for lang in LANGS}
    if it.get("kind") in ("article", "topic") and (ex.get("issue_key") or ex.get("issue_label")):
        lab = issue_label(ex.get("publication") or it.get("category"), ex.get("issue_key"), ex.get("issue_label"))
        if lab:
            out["issue_label"] = lab
        elif ex.get("issue_label"):
            out["issue_label"] = {"en": clean_text(ex["issue_label"]), "es": clean_text(ex["issue_label"])}
    geo = ex.get("geo")
    if it.get("kind") == "article" and isinstance(geo, dict) and geo.get("label_en"):
        out["author_location"] = {"en": geo["label_en"], "es": geo.get("label_es") or geo["label_en"]}
    if it.get("kind") == "meeting":
        out.update(weekly_open_labels(it))
    return out


def _clock(h: int, m: int, lang: str) -> str:
    if (h, m) == (12, 0):
        return "Noon" if lang == "en" else "mediodía"
    if lang == "en":
        return f"{(h % 12) or 12}:{m:02d} {'AM' if h < 12 else 'PM'}"
    return f"{(h % 12) or 12}:{m:02d} {'a. m.' if h < 12 else 'p. m.'}"


def weekly_open_labels(it: dict) -> dict[str, dict]:
    """Hand-written bilingual day/time strings for the Grapevine Weekly Open meeting, built from
    the structured fields weekly_open.py extracts (weekday, start_local, timezone, next_start)."""
    ex = it.get("extra") or {}
    wd = str(ex.get("weekday") or "").lower()
    if wd not in WEEKDAYS or not re.fullmatch(r"\d{1,2}:\d{2}", str(ex.get("start_local") or "")):
        return {}
    tzname = str(ex.get("timezone") or "America/New_York")
    try:
        # (the site's zone: config/site.yml site.timezone — Central —, its words from TZ_NAMES)
        own_tz, central = ZoneInfo(tzname), site_tz()
    except Exception:
        return {}
    site_en, site_es = TZ_NAMES.get(central.key, ("Central", "hora del Centro"))
    h, m = (int(x) for x in str(ex["start_local"]).split(":"))
    ref = parse_iso(ex.get("next_start")) if ex.get("next_start") else None
    if ref is None:
        today = datetime.now(own_tz).date()
        ref = datetime(today.year, today.month, today.day, h, m, tzinfo=own_tz)
    c = ref.astimezone(central)
    i = WEEKDAYS.index(wd)
    ci = WEEKDAYS.index(WEEKDAYS[c.weekday()])        # (a meeting near midnight can change day)
    tz_en, tz_es = TZ_NAMES.get(tzname, (tzname.split("/")[-1].replace("_", " "), tzname.split("/")[-1].replace("_", " ")))
    own = {"en": f"{_clock(h, m, 'en')} {tz_en}", "es": f"{_clock(h, m, 'es')} ({tz_es})"}
    cen = {"en": f"{_clock(c.hour, c.minute, 'en')} {site_en}", "es": f"{_clock(c.hour, c.minute, 'es')} ({site_es})"}
    at_es = "al" if (c.hour, c.minute) == (12, 0) else "a las" if c.hour % 12 != 1 else "a la"
    # Spanish schedules take the article and the plural ("los miércoles", "los sábados"); the line
    # starts with a capital because the pages show it on a line of its own. A sentence that puts it
    # after other words lower-cases the first letter (send_digest, the district report).
    when = {"en": f"{WEEKDAYS_EN[ci]} at {cen['en']}", "es": f"Los {WEEKDAYS_ES[ci].lower()} {at_es} {cen['es']}"}
    zid, pw = clean_text(ex.get("zoom_id")), clean_text(ex.get("passcode"))
    same_tz = tzname == central.key
    en = f"Join live on {WEEKDAYS_EN[ci]} at {cen['en']}" + ("" if same_tz else f" ({own['en']})")
    es = f"Únete en vivo los {WEEKDAYS_ES[ci].lower()} {at_es} {cen['es'].replace(f' ({site_es})', '')}, {site_es}" + \
         ("" if same_tz else f" ({_clock(h, m, 'es')}, {tz_es})")
    if zid:
        en += f" on Zoom — meeting ID {zid}" + (f", passcode {pw}" if pw else "")
        es += f", por Zoom: ID de reunión {zid}" + (f", código de acceso {pw}" if pw else "")
    return {
        "day": {"en": WEEKDAYS_EN[i], "es": WEEKDAYS_ES[i]},
        "time": own,
        "time_central": cen, "when": when,
        "sentence": {"en": en + ".", "es": es + "."},
    }


def source_lang(it: dict) -> str | None:
    """Language to translate FROM (None = keep the original in both languages)."""
    lang = it.get("lang")
    if lang in LANGS:
        return lang
    if lang in (None, "", "und"):
        det = T.detect_language(f"{it.get('title') or ''}. {it.get('summary') or ''}", None)
        if det in LANGS:
            it["lang"] = det
            return det
    return None


def _letters_key(s: str) -> str:
    """'UN DIA A LA VEZ' and 'Un día a la vez' → the same key (accents, case and spacing ignored)."""
    return re.sub(r"\s+", " ", T.fold(unicodedata.normalize("NFC", str(s)))).strip().lower()


class I18n:
    """Collects every text to translate, runs the translator in priority order (so a time-boxed
    first run translates the newest/most visible things first), then fills i18n/machine."""

    def __init__(self, translator: T.Translator | None):
        self.tr = translator
        self.jobs: dict[tuple, tuple] = {}
        self.done: dict[tuple, tuple] = {}
        self.pending = 0
        self.seconds = 0.0

    def want(self, text: str, src: str | None, prio: tuple, md: bool = False) -> None:
        if not text or src not in LANGS:
            return
        key = (src, other(src), md, text)
        if key not in self.jobs or prio < self.jobs[key]:
            self.jobs[key] = prio

    def run(self, chunk: int = 200) -> None:
        t0 = time.monotonic()
        order = sorted(self.jobs, key=lambda k: (self.jobs[k], k))
        if self.tr is not None:
            for i in range(0, len(order), chunk):
                groups: dict[tuple, list] = {}
                for k in order[i:i + chunk]:
                    groups.setdefault(k[:3], []).append(k)
                for (src, tgt, md), keys in sorted(groups.items()):
                    try:
                        if md:
                            for k in keys:
                                self.done[k] = self.tr.translate_markdown(k[3], src, tgt)
                        else:
                            for k, r in zip(keys, self.tr.translate([k[3] for k in keys], src, tgt)):
                                self.done[k] = r
                    except Exception as e:     # translation trouble never breaks the build
                        log.error("translation batch failed (%s: %s) — keeping originals", type(e).__name__, e)
                done = min(i + chunk, len(order))
                if done % 1000 < chunk and done < len(order):
                    log.info("translated %d/%d texts (%.0fs)", done, len(order), time.monotonic() - t0)
        self.pending = sum(1 for k in self.jobs if self.done.get(k, (None,))[0] is None)
        self.seconds = time.monotonic() - t0

    def get(self, text: str, src: str, md: bool = False) -> tuple[str | None, bool]:
        return self.done.get((src, other(src), md, text), (None, False))

    def respell(self, text: str, src: str) -> str:
        """The text as shown in its OWN language. overrides.yml may give an entry in the text's own
        language to restore what the source lost — accents and capitals only ("UN DIA A LA VEZ":
        { es: "Un día a la vez" }). Any other same-language change is ignored: the original wording
        is never rewritten."""
        overrides = getattr(self.tr, "overrides", None)
        ov = overrides.get(text, src) if overrides is not None else None
        if ov and _letters_key(ov) == _letters_key(text) and ov != text:
            return ov
        return text

    def name_pair(self, text: str, src: str | None) -> dict:
        """A name the committee wrote — a Drive folder's, a photo's file name (name_fields, finish_group) — in both
        languages: as written (its capitals and accents as overrides.yml restores them: respell), and in the other
        language overrides.yml's hand-written words for it ("Historical Archive": { es: "Archivo histórico" }), else
        the same name. Never asked of the translator: no machine translation, nothing to mark."""
        if src not in LANGS or not text:
            return {"en": text, "es": text}
        overrides = getattr(self.tr, "overrides", None)
        own = overrides.get(text, other(src)) if overrides is not None else None
        if not own and overrides is not None:
            # an entry written the other way round says the name's language itself: "Talleres 2027": { en: … }
            # is a Spanish name, whatever a short name's guess said (detect_language reads "Talleres 2027" as
            # English when it can't tell — name_fields, finish_group)
            # (never one that only restores the name's own accents and capitals: respell)
            theirs = overrides.get(text, src)
            if theirs and _letters_key(theirs) != _letters_key(text):
                src, own = other(src), theirs
        shown = self.respell(text, src)
        val = {src: shown, other(src): own or shown}
        return {"en": val["en"], "es": val["es"]}

    def pair(self, text: str, src: str | None, md: bool = False) -> tuple[dict, bool]:
        """→ ({'en': …, 'es': …}, machine_translated?)"""
        if src not in LANGS or not text:
            return {"en": text, "es": text}, False
        out, machine = self.get(text, src, md)
        tgt = other(src)
        shown = text if md else self.respell(text, src)
        val = {src: shown, tgt: out if out is not None else shown}
        return {"en": val["en"], "es": val["es"]}, bool(out is not None and machine and out != text)

    def apply(self, it: dict) -> None:
        if it.pop("_fixed_i18n", False):
            return
        src = source_lang(it)
        i18n, machine = {}, set()
        own = own_words(it)
        for field, text, md, fsrc in text_fields(it):
            s = fsrc or src
            i18n[field], m = self.pair(text, s, md)
            mine = {lang: v for lang, v in (own.get(field) or {}).items() if lang != s}
            if mine:               # the author's own words in the other language: never "auto-translated"
                i18n[field].update(mine)
                m = False
            if m:
                machine.add(other(s))  # type: ignore[arg-type]
                if field in TITLE_FIELDS and it.get("kind") != "post":    # (Instagram "titles" are captions)
                    en_title_case(i18n[field], s)
        for field in ("body_md",):          # a hand-written description where the file itself has no text
            if field in own and field not in i18n:
                base = str((it.get("extra") or {}).get(field) or "")
                i18n[field] = {lang: own[field].get(lang) or base for lang in LANGS}
        loc = location_pair(it, own, src)
        if loc:
            i18n["location"] = loc
        i18n.update(local_fields(it))
        for field, text, fsrc in name_fields(it):
            i18n[field] = self.name_pair(text, fsrc or src)
        it["i18n"] = i18n
        it["machine"] = sorted(machine)


def plan_translations(ctx: Ctx, cols: dict[str, list[dict]], wn_refs: set[int], i18n: I18n,
                      archive: Iterable[dict] = ()) -> None:
    small = {"announcements", "events", "weekly_open", "editorial"}
    for name, items in cols.items():
        for it in items:
            if it.get("_fixed_i18n"):
                continue
            src = source_lang(it)
            when = -(ctx.effective_ts(it, raw_source(it)) or ts(it.get("date")) or ts(it.get("first_seen")) or 0.0)
            own = own_words(it)
            for field, text, md, fsrc in text_fields(it):
                s = fsrc or src
                if s in LANGS and other(s) in (own.get(field) or {}):  # type: ignore[arg-type]
                    continue                   # written by hand in the other language: nothing to translate
                if name in small:
                    tier = 0
                elif id(it) in wn_refs:
                    tier = 1 if field == "title" else 2
                elif field not in ("summary", "body_md"):
                    tier = 3               # titles and short labels
                else:
                    tier = 4
                i18n.want(text, fsrc or src, (tier, when), md)
    # The Texas writers archive (plan_writers_archive → writers_archive.json): after everything above — titles,
    # then the publisher's subtitles, newest issue first — so a run short of time leaves it for the next one.
    # Asked for on every run (the cache drops what no run asks for). A story the daily capture also holds
    # shows the capture's title, translated with the articles above: only the archive's own texts are asked for.
    for it in archive:
        t = ts(f"{it['issue_key']}-01") if it.get("issue_key") else None
        when = -t if t is not None else float("inf")          # an undated story last
        cap = it.get("_cap")
        if not cap or it.get("title") != cap.get("title"):
            i18n.want(it.get("title") or "", it.get("lang"), (WA_TITLE_TIER, when))
        if it.get("summary") and (not cap or it["summary"] != cap.get("summary")):
            i18n.want(it["summary"], it.get("lang"), (WA_SUMMARY_TIER, when))


def raw_source(it: dict) -> str:
    """The raw file an item comes from. (Since round 51) one of the Area's e-mails (kind "email", source "neta65" —
    What's New lists them: email_news) is data/raw/area_emails.json's: its first harvest (Ctx.births) and, when that
    file cannot be read, carry_unreadable keeping the last whatsnew.json's e-mail entries go by it. (Round 64) one of the
    committee's own (kind "email", source "committee": group_email_news) is data/raw/group_emails.json's."""
    s, k = it.get("source"), it.get("kind")
    return {"youtube": "youtube", "podcast": "podcasts", "instagram": "instagram", "crawl": "pdfs",
            "drive": "drive", "calendar": "events_external"}.get(s) or (
        ("group_emails" if s == "committee" else "area_emails") if k == "email" else
        "editorial" if k == "topic" else "weekly_open" if k == "meeting" else
        "articles" if s in ("grapevine", "lavina") else
        "manual_events" if (s == "committee" and k == "event") else "announcements")


# =========================================================================== envelope metadata
def _pub_lang(pub: str | None, text: str) -> str:
    return "es" if pub == "lv" else "en" if pub == "gv" else T.detect_language(text, "en")


def build_meta(ctx: Ctx, i18n: I18n) -> tuple[dict[str, dict], list[tuple[dict, str, str, str]]]:
    """Top-level keys (besides items) of the site files, from the raw envelopes:
    instagram.profiles, videos.playlists, episodes.shows, articles.issues."""
    meta: dict[str, dict] = {"instagram": {}, "videos": {}, "episodes": {}, "articles": {}}
    wanted: list[tuple[dict, str, str, str]] = []           # (target dict, field, text, src)

    # Instagram account profiles (followers, avatar …): names are brand names → no translation.
    prof = (ctx.raw.get("instagram") or {}).get("profiles")
    if isinstance(prof, dict):
        order = [a.get("key") for a in ((ctx.cfg.get("sources") or {}).get("instagram") or {}).get("accounts") or []
                 if isinstance(a, dict)]
        keys = sorted(prof, key=lambda k: (order.index(k) if k in order else 99, str(k)))
        meta["instagram"]["profiles"] = {k: {kk: vv for kk, vv in prof[k].items() if not str(kk).startswith("_")}
                                         for k in keys if isinstance(prof[k], dict)}

    # YouTube playlists: [{id, title, lang, count, url, i18n.title}]
    pls = (ctx.raw.get("youtube") or {}).get("playlists")
    if isinstance(pls, list):
        rows = []
        for p in pls:
            if not isinstance(p, dict) or not clean_text(p.get("title")):
                continue
            r = {k: v for k, v in p.items() if not str(k).startswith("_")}
            r["title"] = clean_text(p["title"])
            src = p.get("lang") if p.get("lang") in LANGS else T.detect_language(r["title"], "en")
            r["_src"] = src if src in LANGS else "en"
            wanted.append((r, "title", r["title"], r["_src"]))
            rows.append(r)
        meta["videos"]["playlists"] = rows

    # Podcast shows: [{key, name, title, description, image, language, web, apple, spotify, amazon, episodes}]
    shows = (ctx.raw.get("podcasts") or {}).get("shows")
    if isinstance(shows, list):
        cfg_shows = [s for s in ((ctx.cfg.get("sources") or {}).get("podcasts") or []) if isinstance(s, dict)]
        order = [s.get("key") for s in cfg_shows]
        # a show's language: its config `lang` first (La Viña's Spanish feed says <language>en</language>)
        cfg_lang = {s.get("key"): str(s.get("lang") or "")[:2].lower() for s in cfg_shows}
        rows = []
        for s in shows:
            if not isinstance(s, dict) or not s.get("key"):
                continue
            r = {k: v for k, v in s.items() if not str(k).startswith("_")}
            r["title"] = clean_text(s.get("title") or s.get("name"))
            r["description"] = clean_text(strip_html(s.get("description") or ""))
            lang = cfg_lang.get(s["key"]) or str(s.get("language") or "")[:2].lower()
            r["_src"] = lang if lang in LANGS else T.detect_language(f"{r['title']}. {r['description']}", "en")
            # a description that carries its own translation in parentheses (La Viña's) is shown in each language
            # as its writer gave it — not with the other language's sentence on the page — and is not machine-made
            given = given_translation(r["description"], r["_src"])
            if given:
                r["description"] = given[0]
                r["i18n"] = {"description": {r["_src"]: given[0], other(r["_src"]): given[1]}}
            for f in ("title",) if given else ("title", "description"):
                wanted.append((r, f, r[f], r["_src"]))
            rows.append(r)
        rows.sort(key=lambda r: (order.index(r["key"]) if r["key"] in order else 99, str(r["key"])))
        meta["episodes"]["shows"] = rows

    # Magazine issues: {"gv:2026-10": {...}} or [...] → newest first, with local month labels
    iss = (ctx.raw.get("articles") or {}).get("issues")
    rows_in = list(iss.values()) if isinstance(iss, dict) else list(iss) if isinstance(iss, list) else []
    rows = []
    for s in rows_in:
        if not isinstance(s, dict):
            continue
        pub, key = s.get("publication"), str(s.get("key") or "")
        if not pub or not re.fullmatch(r"\d{4}-\d{2}", key):
            continue
        r = {"id": f"{pub}:{key}", "publication": pub, "key": key,
             "label": clean_text(s.get("label")), "theme": clean_text(s.get("theme")),
             "description": clean_text(s.get("description")), "url": s.get("url"), "image": s.get("image"),
             "cover": s.get("cover"), "hub": s.get("hub")}
        r["_src"] = _pub_lang(pub, f"{r['theme']}. {r['description']}")
        for f in ("theme", "description"):
            if r[f]:
                wanted.append((r, f, r[f], r["_src"]))
        rows.append(r)
    rows.sort(key=lambda r: (r["key"], r["publication"]), reverse=True)
    meta["articles"]["issues"] = rows

    for _r, _f, text, src in wanted:
        i18n.want(text, src, (0, 0.0))
    return meta, wanted


def finish_meta(meta: dict[str, dict], wanted: list[tuple[dict, str, str, str]], i18n: I18n) -> None:
    for r, field, text, src in wanted:
        pair, machine = i18n.pair(text, src)
        r.setdefault("i18n", {})[field] = pair
        r.setdefault("machine", set())
        if machine:
            r["machine"].add(other(src))
            if field in TITLE_FIELDS:
                en_title_case(pair, src)
    for r in meta["articles"].get("issues", []):
        lab = issue_label(r["publication"], r["key"], r.get("label"))
        r.setdefault("i18n", {})["label"] = lab or {"en": r["label"], "es": r["label"]}
        r.setdefault("machine", set())
    for rows in (meta["videos"].get("playlists", []), meta["episodes"].get("shows", []),
                 meta["articles"].get("issues", [])):
        for r in rows:
            r["lang"] = r.get("lang") if r.get("lang") in LANGS else r.pop("_src", "en")
            r.pop("_src", None)
            r["machine"] = sorted(r.get("machine") or [])


# =========================================================================== What's New
# Ids the site already uses on its pages (mirror of RESERVED_IDS in eleventy/filters/committee.js). "series" since
# round 37: /events/series/<key>/ is a monthly series' own page, so no anchor of the site is "series" — an album
# named "Series" has no anchor on /photos/ either, and What's New links to /photos/ itself.
_RESERVED_ANCHORS = {"main", "mobile-drawer", "subscribe", "how-docs", "how-to-post", "share-photos", "albums",
                     "ev-upcoming-title", "ev-next-title", "cm-preview", "cm-preview-title", "cm-lb-i18n", "item",
                     "series"}


def album_slug(album: str | None) -> str | None:
    """The anchor the /photos/ page gives an album — the same computation as
    itemAnchor(slugify(album, 80), "") in eleventy/filters/committee.js — or None if it has none."""
    s = unicodedata.normalize("NFKD", str(album or ""))
    s = re.sub(r"[̀-ͯ]", "", s).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:80].rstrip("-") or "item"
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,99}", s) or s in _RESERVED_ANCHORS \
            or re.match(r"(?:month-|docs-|cm-)", s):
        return None
    return s


def plan_whatsnew(ctx: Ctx, cols: dict[str, list[dict]], emails: Iterable[dict] | None = None,
                  group_emails: Iterable[dict] | None = None) -> list[tuple[float, dict]]:
    """[(news timestamp, item)] — originals by reference (copied after translation); photo
    groups are new dicts ('N new photos in <album>'). Editorial themes and the Weekly Open
    meeting are never "news" (their date is a deadline or nothing), nor (since round 37) a cancelled event or a Drive
    flyer that only a cancelled event uses (cancelled_flyer_ids).
    What's New's sources: the magazine stories, the official documents, the videos, the podcast episodes, the
    Instagram posts, the bulletin's posts (cols, by Ctx.effective_ts), the committee's Drive files (photos one group
    per album and day, the magazine covers one entry per magazine and day), the events announced in the last
    RECENT_EVENT_DAYS days — and (since round 51) the Area's e-mails: `emails` = area_emails.json's rows
    (build_area_emails), one new dict each (email_news), news on the day it was sent, at the top of that day when the
    site found it on a later day (email_news_ts; an undated one from the first harvest is never news); and (since round
    64) the committee's own e-mails: `group_emails` = group_emails.json's rows (build_group_emails), one new dict each
    (group_email_news), news at the very time each was sent (group_email_news_ts)."""
    out: list[tuple[float, dict]] = []
    called_off = cancelled_flyer_ids(cols.get("events", []))
    for name in ("articles", "pdfs", "videos", "episodes", "instagram", "announcements"):
        for it in cols.get(name, []):
            if it.get("kind") in NEVER_NEW_KINDS or ctx.back_catalog(it):
                continue
            wn = ctx.effective_ts(it, raw_source(it))
            if wn is not None:
                out.append((wn, it))
    for row in emails or ():
        it = email_news(row) if isinstance(row, dict) else None
        wn = email_news_ts(ctx, it) if it else None
        if wn is not None:
            out.append((wn, it))
    for row in group_emails or ():
        it = group_email_news(row) if isinstance(row, dict) else None
        wn = group_email_news_ts(ctx, it, row) if it else None
        if wn is not None:
            out.append((wn, it))
    groups: dict[tuple[str, str], list[tuple[float, dict]]] = {}
    covers: dict[tuple[str, str], list[tuple[float, dict]]] = {}
    for it in cols.get("drive", []):
        if called_off and drive_file_id(it) in called_off:
            continue
        if is_cover(it):
            # The magazine covers are news when the site first had them (found_ts — never on the first harvest),
            # whatever issue they are of: ONE entry per magazine per day (Central) — "131 Grapevine covers added" —
            # never one per album (the owner's first upload of 192 covers in 23 year folders is 2 entries).
            f = ctx.found_ts(it, "drive")
            if f is not None:
                covers.setdefault((it["extra"]["cover"]["pub"], datetime.fromtimestamp(f, ctx.tz).date().isoformat()),
                                  []).append((f, it))
            continue
        wn = ctx.effective_ts(it, "drive")
        if wn is None:
            continue
        # Only what /photos/ shows as an album photo is grouped (isPhotoItem in eleventy/filters/committee.js:
        # a photo in "photos", "other" or no category). An image in another folder — a flyer in "flyers" —
        # is a file of the Documents page: listed on its own, like a document (a group would link to an album
        # anchor that /photos/ does not have).
        if it.get("kind") != "photo" or it.get("category") not in (None, "", "photos", "other"):
            if not it["extra"].get("event_date"):     # dated flyers appear as their event instead
                out.append((wn, it))
            continue
        ex = it["extra"]
        album = clean_text(ex.get("album") or " / ".join(ex.get("path") or [])) or "Photos"
        day = datetime.fromtimestamp(wn, ctx.tz).date().isoformat()
        groups.setdefault((album, day), []).append((wn, it))
    for (album, day), members in sorted(groups.items()):
        members.sort(key=lambda x: (-x[0], x[1]["id"]))
        if len(members) == 1:
            out.append(members[0])
            continue
        first = members[0][1]
        n = len(members)
        fx = first["extra"]
        slug = album_slug(fx.get("album") or " / ".join(fx.get("path") or []))
        g = {
            "id": f"drive:album:{short_hash(album + '|' + day)}", "source": "drive", "kind": "photo",
            # /photos/ gives every album an anchor with this slug (photoAlbums() in committee.js)
            "url": f"/photos/#{slug}" if slug else "/photos/",
            "title": f"{n} new photos in {album}", "summary": "", "lang": "en", "date": day,
            "first_seen": min((m[1].get("first_seen") or "") for m in members) or None,
            "image": first.get("image"), "tags": ["album"], "category": "photos", "status": "ok",
            "extra": {"album": album, "count": n, "is_group": True, "photo_ids": [m[1]["id"] for m in members][:24],
                      "thumbs": [m[1].get("image") or m[1]["extra"].get("thumb_url") for m in members[:4]],
                      "panel": first["extra"].get("panel"), "panel_label": first["extra"].get("panel_label"),
                      "album_slug": slug or slugify(album)},
            "_album": album,
        }
        out.append((max(m[0] for m in members), g))
    for (pub, day), members in sorted(covers.items()):
        out.append((max(m[0] for m in members), cover_news(pub, day, [m[1] for m in members])))
    for it in cols.get("events", []):
        if it.get("category") in SCHEDULED_EVENT_CATEGORIES or it["extra"].get("past") or is_cancelled(it):
            continue
        f = ctx.found_ts(it, raw_source(it) if it.get("category") != "flyer" else "drive")
        if f and ctx.now_ts - f <= RECENT_EVENT_DAYS * 86400:
            out.append((f, it))
    out.sort(key=lambda x: (-x[0], x[1]["id"]))
    seen, uniq = set(), []
    for wn, it in out:
        if it["id"] not in seen:
            seen.add(it["id"])
            uniq.append((wn, it))
    return uniq[:WHATSNEW_MAX]


def cover_sort_key(it: dict) -> tuple[str, str]:
    """Newest issue first (reverse=True): a cover's issue key, then its date (a cover whose month is unknown: its
    year's January 1, or the day it was added)."""
    c = (it.get("extra") or {}).get("cover") or {}
    return str(c.get("key") or ""), str(it.get("date") or "")


# What's New's words for the covers of one magazine added on one day (cover_news) — written here, never translated
COVER_NEWS = {"en": ("{n} {mag} covers added", "1 {mag} cover added"),
              "es": ("Se agregaron {n} portadas de {mag}", "Se agregó 1 portada de {mag}")}


def cover_news(pub: str, day: str, members: list[dict]) -> dict:
    """What's New's ONE entry for the covers of magazine `pub` the site first had on `day` (Central): "131 Grapevine
    covers added" / "Se agregaron 131 portadas de Grapevine"; one cover names its issue — "1 Grapevine cover added
    (November 2026)" / "Se agregó 1 portada de Grapevine (Noviembre 2026)". Its link is the magazine's covers on
    /photos/ (the pages add /es/: community.js hrefOf → langPath), its picture the newest issue's cover. Its words are
    written by rule in both languages (`i18n` here, `machine` []): nothing about a cover is translated.
    extra: covers (the magazine), count, cover_ids (the first 24, newest issue first), cover_key (the newest issue)."""
    members = sorted(sorted(members, key=lambda i: str(i.get("id"))), key=cover_sort_key, reverse=True)
    newest = members[0]
    c = newest["extra"]["cover"]
    n = len(members)
    mag = COVER_MAG[pub]
    title = {}
    for lang in LANGS:
        many, one = COVER_NEWS[lang]
        label = cover_label(c, lang)
        title[lang] = many.format(n=n, mag=mag) if n > 1 else one.format(mag=mag) + (f" ({label})" if label else "")
    lang = "en" if pub == "gv" else "es"            # the magazine's language, as its covers' (drive.py)
    thumb = newest.get("image") or newest["extra"].get("thumb_url")
    return {
        "id": f"drive:covers:{pub}:{day}", "source": "drive", "kind": "photo", "url": f"/photos/?mag={pub}#covers",
        "title": title[lang], "summary": "", "lang": lang, "date": day,
        "first_seen": min((m.get("first_seen") or "") for m in members) or None,
        "image": thumb, "tags": ["covers"], "category": "photos", "status": "ok",
        "extra": {"covers": pub, "count": n, "cover_ids": [m["id"] for m in members][:24], "cover_key": c.get("key") or ""},
        "i18n": {"title": title, "summary": {"en": "", "es": ""}}, "machine": [], "is_new": True,
    }


def finish_group(ctx: Ctx, g: dict, i18n: I18n) -> None:
    """A What's New photo group's words: "29 new photos in International-Equivalent" / "29 fotos nuevas en
    International-Equivalent" — the album's name is the committee's Drive folder's (or overrides.yml's hand-written
    words for it: I18n.name_pair), never a machine translation (round 39: "… en International-Equivallent")."""
    album = g.pop("_album")
    names = i18n.name_pair(album, T.detect_language(album, "en"))
    n = g["extra"]["count"]
    g["i18n"] = {"title": {"en": f"{n} new photos in {names['en']}", "es": f"{n} fotos nuevas en {names['es']}"},
                 "summary": {"en": "", "es": ""}, "album": names}
    g["machine"] = []


def materialize_whatsnew(plan: list[tuple[float, dict]]) -> list[dict]:
    items = []
    for wn, it in plan:
        c = dict(it)
        c["wn_date"] = to_iso(datetime.fromtimestamp(wn, timezone.utc))
        items.append(c)
    return items


# =========================================================================== published-writers spotlight
def local_day(ctx: Ctx, v: Any) -> str | None:
    """ISO datetime/date → 'YYYY-MM-DD' in the site's time zone (a bare date is kept as is)."""
    s = str(v or "").strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return s
    d = parse_iso(s) if s else None
    if d is None:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(ctx.tz).date().isoformat()


def article_pub_date(ctx: Ctx, it: dict) -> str:
    """The day a magazine story counts as published, for the 60/90-day windows and the monthly digest:
    the EARLIER of the first day of its issue (La Viña's bimonthly "Septiembre / Octubre" issue →
    September 1) and the day we first saw it online (`first_seen`, site time zone) — never after today.
    It does not move: the October issue seen online on September 16 counts from September 16, also
    after October 1 (so the digest does not list it twice); a back-catalog story found by the archive
    backfill counts from its issue's first day (its first_seen is the later backfill day)."""
    ex = it.get("extra") or {}
    today = ctx.today_local.isoformat()
    key = str(ex.get("issue_key") or "")
    if re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", key):
        start = f"{key}-01"
    else:
        start = local_day(ctx, ex.get("issue_date")) or local_day(ctx, it.get("date"))
    seen = local_day(ctx, it.get("first_seen"))
    days = [d for d in (start, seen) if d]
    return min(min(days), today) if days else today


def byline_lang(it: dict) -> str | None:
    """The language the byline's place is written in: La Viña prints Spanish bylines ("Monterrey, N.L."
    is Nuevo León there), the Grapevine English ones — whatever language the title was detected in."""
    pub = (it.get("extra") or {}).get("publication") or it.get("category")
    return "es" if pub == "lv" else "en" if pub == "gv" else it.get("lang")


def enrich_articles(ctx: Ctx, items: list[dict]) -> None:
    """extra.geo (where the writer is from — scripts/sync/geo.py) and extra.pub_date on every story."""
    for it in items:
        ex = it.setdefault("extra", {})
        if ex.get("department") is not True and _EVERY_ISSUE.search(str(ex.get("section") or "")):
            ex["department"] = True     # the page prints "In Every Issue" / "En cada edición"
        try:
            ex["geo"] = classify_location(ex.get("author_location"), byline_lang(it))
            ex["pub_date"] = article_pub_date(ctx, it)
        except Exception as e:      # never fatal: the story simply stays out of the spotlight
            log.warning("spotlight fields for %s skipped: %s: %s", it.get("id"), type(e).__name__, e)
            ex.setdefault("geo", classify_location(None))
            ex.setdefault("pub_date", None)


def spotlight_settings(ctx: Ctx) -> tuple[int, list[int], str]:
    """(home_days, list_days, default_scope) from config/site.yml `spotlight:`, sanity-checked."""
    sp = ctx.cfg.get("spotlight") if isinstance(ctx.cfg.get("spotlight"), dict) else {}

    def days(v: Any) -> int | None:
        try:
            n = int(v)
        except (TypeError, ValueError):
            return None
        return n if 1 <= n <= 366 else None

    home = days(sp.get("home_days")) or SPOTLIGHT_HOME_DAYS
    raw = sp.get("list_days") if isinstance(sp.get("list_days"), list) else list(SPOTLIGHT_LIST_DAYS)
    lst: list[int] = []
    for v in raw:
        n = days(v)
        if n and n not in lst:
            lst.append(n)
    lst = lst or list(SPOTLIGHT_LIST_DAYS)
    scope = str(sp.get("default_scope") or "neta65").strip().lower()
    return home, lst, scope if scope in SPOTLIGHT_SCOPES else "neta65"


def spotlight_candidate(it: dict) -> bool:
    """A story with a byline — not an "In Every Issue" department (Letter from the Editor, Dear
    Grapevine, Cartas del lector …), which has no single writer."""
    ex = it.get("extra") or {}
    if it.get("kind") != "article" or ex.get("department") is True or _EVERY_ISSUE.search(str(ex.get("section") or "")):
        return False
    return bool(clean_text(ex.get("author")) or clean_text(ex.get("author_location")))


def spotlight_scope(it: dict) -> str:
    s = ((it.get("extra") or {}).get("geo") or {}).get("scope")
    return s if s in SCOPES else "unknown"


def plan_spotlight(ctx: Ctx, articles: list[dict]) -> tuple[list[dict], dict]:
    """→ (the stories of the longest window, sorted: Area 65, rest of Texas, elsewhere, unknown; then
    newest pub_date first; then title) and the counts per window {"60": {"neta65", "texas", "all"}}
    ("texas" includes Area 65). Items are the article dicts themselves (copied when written)."""
    home, lst, _scope = spotlight_settings(ctx)
    windows = sorted(set(lst) | {home})
    today = ctx.today_local
    starts = {d: (today - timedelta(days=d)).isoformat() for d in windows}
    end = today.isoformat()
    cands = [it for it in articles if spotlight_candidate(it) and (it.get("extra") or {}).get("pub_date")]
    counts: dict[str, dict[str, int]] = {}
    for d in windows:
        inside = [it for it in cands if starts[d] <= it["extra"]["pub_date"] <= end]
        scopes = [spotlight_scope(it) for it in inside]
        counts[str(d)] = {"neta65": scopes.count("neta65"),
                          "texas": scopes.count("neta65") + scopes.count("texas"), "all": len(inside)}
    longest = max(windows)
    items = [it for it in cands if starts[longest] <= it["extra"]["pub_date"] <= end]
    items.sort(key=lambda it: (SCOPES.index(spotlight_scope(it)),
                               -date.fromisoformat(it["extra"]["pub_date"]).toordinal(),
                               fold(it.get("title")), it["id"]))
    return items, counts


def build_spotlight(ctx: Ctx, items: list[dict], counts: dict, now: str) -> dict:
    home, lst, scope = spotlight_settings(ctx)
    return {"updated": now, "fixture": False, "today": ctx.today_local.isoformat(),
            "home_days": home, "list_days": lst, "default_scope": scope, "counts": counts,
            "items": [clean_private(copy.deepcopy(i)) for i in items]}


# =========================================================================== Texas writers archive
# The owner's archive files (data/raw/writers_archive.json — scripts/sync/writers_archive.py, Texas writers only)
# joined with every Texas story the daily capture holds → data/site/writers_archive.json, the "Texas writers
# since 1944" archive on /published/. Contract: docs/DATA_SCHEMA.md → "writers_archive.json". Its stories never
# go into spotlight.json or articles.json (the 60/90-day lists, the digest, the report, the search keep theirs).
WA_SCOPES = ("neta65", "texas")
WA_GEO_KEYS = ("scope", "city", "county", "counties", "state", "label_en", "label_es")
WA_TITLE_TIER, WA_SUMMARY_TIER = 5, 6      # plan_translations: after every other text
WA_FILE_KEYS = ("name", "name_date", "rows", "texas_rows", "imported_at")


def _wa_writer(name: Any, place: Any, g: dict) -> dict:
    name = clean_text(name) or None
    return {"name": name, "anonymous": WA.is_anonymous(name), "place": clean_text(place) or None,
            "geo": {k: list(g.get(k) or []) if k == "counties" else g.get(k) for k in WA_GEO_KEYS}}


def _wa_issue(pub: str, key: Any, label: Any) -> tuple[str | None, str | None]:
    """A captured story's issue (extra.issue_key / issue_label) → (key, label as printed, tidied)."""
    key = str(key or "")
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", key):
        return None, None
    return key, WA.tidy_label(clean_text(label)) or WA.label_from_key(pub, key)


def _wa_item(*, iid: str, key: str, url: str, pub: str, lang: Any, title: str, summary: Any, issue: tuple,
             year: Any, theme: Any, writers: list[dict], audio: Any, exclusive: Any, column: Any, origin: str,
             cap: dict | None) -> dict:
    """One archive story (site shape, before translation). Its scope and county are its best writer's — a row the
    file's "Texas Author?" kept without a Texas place is "texas"."""
    g = best_of(*[w["geo"] for w in writers]) if writers else dict(UNKNOWN)
    texas = g.get("scope") in WA_SCOPES
    year = year if isinstance(year, int) else None
    return {"id": iid, "key": key, "url": url, "pub": pub, "lang": lang or WA.PUB_LANG.get(pub, "und"),
            "title": title, "summary": clean_text(summary) or None, "issue_key": issue[0], "issue_label": issue[1],
            "year": year, "decade": year // 10 * 10 if year else None, "theme": clean_text(theme) or None,
            "writers": writers, "scope": g["scope"] if texas else "texas", "county": g.get("county") if texas else None,
            "audio": bool(audio), "online_exclusive": bool(exclusive), "column": bool(column), "from": origin,
            "_cap": cap}


def _wa_from_row(r: dict, cap: dict | None) -> dict:
    """A row of the archive files; `cap` = the same story in the daily capture (or None). The capture wins for the
    title (and so its translation), the byline and the subtitle; the file fills the theme, the audio version,
    the column mark and the issue when the capture lacks them. A letters column keeps the file's writers."""
    pub = r["pub"]
    writers = [w for w in r.get("writers") or [] if isinstance(w, dict)]
    geos = [WA.writer_geo(w, pub) for w in writers]
    issue = (r.get("issue_key"), r.get("issue_label"))
    if cap is None:
        return _wa_item(iid=r.get("id") or f"wa:{short_hash(r['key'], 12)}", key=r["key"], url=r.get("url") or r["key"],
                        pub=pub, lang=r.get("lang"), title=clean_text(r.get("title")), summary=r.get("subtitle"),
                        issue=issue, year=r.get("year"), theme=r.get("theme"),
                        writers=[_wa_writer(w.get("name"), w.get("place"), g) for w, g in zip(writers, geos)],
                        audio=r.get("audio"), exclusive=r.get("online_exclusive"), column=r.get("column"),
                        origin="csv", cap=None)
    ex = cap.get("extra") or {}
    if len(writers) > 1:
        out = [_wa_writer(w.get("name"), w.get("place"), g) for w, g in zip(writers, geos)]
    else:
        w0, g0 = (writers[0], geos[0]) if writers else ({}, dict(UNKNOWN))
        g_cap = ex.get("geo") if isinstance(ex.get("geo"), dict) else classify_location(ex.get("author_location"),
                                                                                         byline_lang(cap))
        out = [_wa_writer(clean_text(ex.get("author")) or w0.get("name"),
                          clean_text(ex.get("author_location")) or w0.get("place"), best_of(g_cap, g0))]
    cap_issue = _wa_issue(pub, ex.get("issue_key"), ex.get("issue_label"))
    if cap_issue[0]:
        issue = cap_issue
    return _wa_item(iid=r.get("id") or f"wa:{short_hash(r['key'], 12)}", key=r["key"], url=r.get("url") or r["key"],
                    pub=pub, lang=cap.get("lang") if cap.get("title") else r.get("lang"),
                    title=cap.get("title") or clean_text(r.get("title")),
                    summary=truncate(clean_text(ex.get("subtitle")), WA.BRIEF_MAX) or r.get("subtitle"), issue=issue,
                    year=int(issue[0][:4]) if issue[0] else r.get("year"),
                    theme=clean_text(ex.get("topic")) or clean_text(ex.get("issue_theme")) or r.get("theme"),
                    writers=out, audio=r.get("audio"), exclusive=r.get("online_exclusive") or ex.get("online_exclusive"),
                    column=r.get("column"), origin="both", cap=cap)


def _wa_from_capture(key: str, cap: dict) -> dict:
    """A Texas story only the daily capture has (it came out after the archive files' date)."""
    ex = cap.get("extra") or {}
    pub = ex.get("publication") or cap.get("category")
    g = ex.get("geo") if isinstance(ex.get("geo"), dict) else classify_location(ex.get("author_location"),
                                                                                 byline_lang(cap))
    issue = _wa_issue(pub, ex.get("issue_key"), ex.get("issue_label"))
    return _wa_item(iid=f"wa:{short_hash(key, 12)}", key=key, url=cap.get("url") or key, pub=pub, lang=cap.get("lang"),
                    title=cap.get("title") or "", summary=truncate(clean_text(ex.get("subtitle")), WA.BRIEF_MAX),
                    issue=issue, year=int(issue[0][:4]) if issue[0] else None,
                    theme=clean_text(ex.get("topic")) or clean_text(ex.get("issue_theme")),
                    writers=[_wa_writer(ex.get("author"), ex.get("author_location"), g)], audio=False,
                    exclusive=ex.get("online_exclusive"), column=WA.is_column(cap.get("title")), origin="capture",
                    cap=cap)


def plan_writers_archive(ctx: Ctx, articles: list[dict]) -> list[dict]:
    """The archive's stories: every row of the archive files (data/raw/writers_archive.json) and every Texas story
    of the daily capture (`articles`: live, with a byline — spotlight_candidate —, ANY age: data/raw/articles.json
    is never pruned, so stories that come out after the files' date join the list), matched by the address
    (writers_archive.url_key). Where each writer is from is worked out again on every run — the best reading of
    the printed place, the file's City / State and the captured byline (geo.best_of) —, so a change of the Area 65
    county list shows at once. Sorted newest issue first (undated last), then by title, then by address. Items
    keep a private `_cap` (the captured story) for plan_translations; build_writers_archive drops it."""
    captured: dict[str, dict] = {}
    for it in articles:
        if spotlight_candidate(it) and it.get("url"):
            captured.setdefault(WA.url_key(it["url"]), it)
    out: list[dict] = []
    seen: set[str] = set()
    for r in live(ctx.raw.get("writers_archive", {}).get("items", [])):
        if not r.get("key") or r.get("pub") not in WA.PUBS or r["key"] in seen:
            continue
        seen.add(r["key"])
        out.append(_wa_from_row(r, captured.get(r["key"])))
    for key, cap in captured.items():
        if key not in seen and spotlight_scope(cap) in WA_SCOPES:
            out.append(_wa_from_capture(key, cap))
    out = WA.drop_content_duplicates(out)
    out.sort(key=lambda i: (fold(i["title"]), i["key"]))
    out.sort(key=lambda i: i["issue_key"] or (f"{i['year']:04d}" if i["year"] else ""), reverse=True)
    return out


def _wa_i18n(it: dict, i18n: I18n) -> dict:
    """{"i18n": {…}, "machine": […]} of an archive story — the same words and rules as every site item
    (I18n.apply), but only the fields that have a translation; {} while none has one (the pages show the
    original, in its language). A captured story's title gives exactly the capture's own translation."""
    probe = {"kind": "archive_story", "lang": it.get("lang"), "title": it.get("title") or "",
             "summary": it.get("summary") or ""}
    i18n.apply(probe)
    tr = {f: p for f, p in (probe.get("i18n") or {}).items()
          if f in ("title", "summary") and isinstance(p, dict) and p.get("en") != p.get("es")}
    return {"i18n": tr, "machine": probe.get("machine") or []} if tr else {}


def empty_writers_archive(now: str) -> dict:
    zero = {"all": 0, **{p: 0 for p in WA.PUBS}}
    return {"updated": now, "fixture": False, "files": {}, "since": {p: None for p in WA.PUBS},
            "counts": {"neta65": dict(zero), "texas": dict(zero)}, "items": []}


def build_writers_archive(ctx: Ctx, items: list[dict], i18n: I18n, now: str) -> dict:
    """data/site/writers_archive.json from plan_writers_archive's items (after the translation step)."""
    raw_files = (ctx.raw.get("writers_archive") or {}).get("files")
    raw_files = raw_files if isinstance(raw_files, dict) else {}
    doc = empty_writers_archive(now)
    doc["files"] = {p: {k: f.get(k) for k in WA_FILE_KEYS} for p, f in raw_files.items()
                    if p in WA.PUBS and isinstance(f, dict)}
    for p in WA.PUBS:      # the archive's first year (the whole file, not only Texas rows): "since 1944"
        first = (raw_files.get(p) or {}).get("first_year") if isinstance(raw_files.get(p), dict) else None
        years = [i["year"] for i in items if i["pub"] == p and i.get("year")]
        doc["since"][p] = first if isinstance(first, int) else (min(years) if years else None)
    for it in items:
        row = {k: v for k, v in it.items() if not k.startswith("_")}
        tr = _wa_i18n(it, i18n)
        head = list(row)[:list(row).index("summary") + 1]
        doc["items"].append({**{k: row[k] for k in head}, **tr, **{k: v for k, v in row.items() if k not in head}})
        for scope in ("neta65", "texas"):
            if scope == "texas" or row["scope"] == "neta65":
                doc["counts"][scope]["all"] += 1
                if row["pub"] in WA.PUBS:
                    doc["counts"][scope][row["pub"]] += 1
    return doc


def writers_archive_status(doc: dict) -> dict:
    """status.json `writers_archive`: the files in use and how the list was made."""
    origins = [i.get("from") for i in doc.get("items") or []]
    return {"files": doc.get("files") or {}, "items": len(origins), "neta65": doc["counts"]["neta65"]["all"],
            "texas": doc["counts"]["texas"]["all"], "csv_only": origins.count("csv"),
            "capture_only": origins.count("capture"), "both": origins.count("both")}


# =========================================================================== shop (official store data)
# data/raw/shop.json (scripts/sync/shop.py) → data/site/shop.json: the Book of the Month offers, the
# bulk-book discount tiers, the subscription prices per publication × region, short descriptions of
# the subscription types and the specialty items (greeting cards, pocket planner, wall calendar, holiday cards).
# Contract: docs/DATA_SCHEMA.md → "shop.json". Prices and dates always come from the synced data
# (never written into a template); purchases link to the official stores.
SHOP_PUBS = ("gv", "lv")
SHOP_REGIONS = ("us", "ca", "intl")
SHOP_TYPES = ("print", "digital", "complete")
SHOP_SPECIALTY = ("cards", "planner", "calendar", "holiday")
# The holiday cards are sold in season only. When a store stops showing them, shop.py keeps the last good item
# with extra.missing_since; it stays on /shop/ for this many days (a store page that is down for a day or two never
# removes it), then it is left out until the store sells them again — so the page never sends anyone to a
# product page that has been gone for months. (The raw file keeps the item meanwhile.)
SHOP_SEASONAL_GRACE_DAYS = 14


def _num(v: Any) -> float | None:
    try:
        return None if v is None or isinstance(v, bool) else round(float(v), 2)
    except (TypeError, ValueError):
        return None


def _int_or_none(v: Any) -> int | None:
    try:
        return None if v is None or isinstance(v, bool) else int(v)
    except (TypeError, ValueError):
        return None


def _day_or_none(v: Any) -> date | None:
    """'2027-01-08' (or a longer ISO time) → that day; anything else → None."""
    try:
        return date.fromisoformat(str(v)[:10]) if v else None
    except ValueError:
        return None


def empty_shop(updated: str | None = None) -> dict:
    return {"updated": updated, "fixture": False, "botm": [],
            "bulk_discounts": {"source_url": None, "tiers": []}, "subscriptions": [], "types": {}, "specialty": [],
            "books": [], "price_changes": []}


# ---- books (the stores' books listings: shop.py collect_books → shop.json `books`) ----
# One row per product of the two listings (Grapevine's first, each in its store's order): /shop/#books and the
# Missing Titles game (/games/missing-titles/), which shows each `art` (the cover's artwork, square) once per
# `group` and asks for its `short` title. Contract: docs/DATA_SCHEMA.md → "shop.json" → books.
SHOP_BOOK_TYPES = ("book", "set", "other")
SHOP_BOOK_EDITIONS = ("", "large-print", "hardcover", "softcover", "convention", "trilingual")
# Two art crops whose signatures (shop.py art_signature: their colours on an 8 × 8 grid) differ by at most this much on
# average (of 255) are the same artwork: the La Viña edition of a Grapevine book — one group. (November 30, 2026: the
# seven such pairs ≤ 10.2, any two other covers ≥ 28.6.)
SHOP_ART_SAME_DIFF = 16.0
_LEADING_ARTICLE = re.compile(r"^(?:the|a|an|el|la|los|las|lo|un|una)\s+", re.I)


def shop_asset(path: Any) -> str | None:
    """A cached store picture the site can show: '/assets/cache/shop/…' whose file is in src/ — else None (a picture
    the sync named but did not keep is never linked: no broken image on /shop/ or in the game)."""
    p = str(path or "")
    if not p.startswith("/assets/cache/shop/") or ".." in p:
        return None
    return p if (ROOT / "src" / p.lstrip("/")).is_file() else None


def _book_key(short: str) -> str:
    """'The Language of the Heart' and 'Language of the Heart' → 'language-of-the-heart' (one title, written either
    way)."""
    return slugify(_LEADING_ARTICLE.sub("", clean_text(short)), 60)


def book_groups(rows: list[dict], sigs: dict[str, str]) -> None:
    """Each book row's `group` (in place): the books that share their artwork — the same picture file, the same
    short title in one store (a large print, a hardcover, a convention edition), or art crops whose signatures differ
    by at most SHOP_ART_SAME_DIFF (`sigs`: row id → art_sig; a La Viña edition of a Grapevine book) — share one group,
    named after its first book's short title (rows in the page's order: Grapevine first)."""
    parent = list(range(len(rows)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i: int, j: int) -> None:
        a, b = find(i), find(j)
        if a != b:
            parent[max(a, b)] = min(a, b)
    first: dict[tuple, int] = {}
    for i, r in enumerate(rows):
        for key in ((("img", r["image"]),) if r.get("image") else ()) + ((("t", r["pub"], _book_key(r["short"])),)):
            if key in first:
                union(first[key], i)
            else:
                first[key] = i
    size = 3 * 8 * 8
    hs = [(i, bytes.fromhex(sigs[r["id"]])) for i, r in enumerate(rows)
          if re.fullmatch(rf"[0-9a-f]{{{2 * size}}}", sigs.get(r["id"]) or "")]
    for x, (i, si) in enumerate(hs):
        for j, sj in hs[x + 1:]:
            if sum(abs(a - b) for a, b in zip(si, sj)) / size <= SHOP_ART_SAME_DIFF:
                union(i, j)
    names: dict[int, str] = {}
    used: set[str] = set()
    for i, r in enumerate(rows):
        root = find(i)
        if root not in names:
            base = _book_key(rows[root]["short"]) or "book"
            name, n = base, 2
            while name in used:
                name, n = f"{base}-{n}", n + 1
            used.add(name)
            names[root] = name
        r["group"] = names[root]


def build_books(ctx: Ctx, items: list[dict], botm_rows: list[dict], changes: list[dict], memory: Any,
                wanted: list[tuple[dict, str, str, str]]) -> list[dict]:
    """shop.json `books` (without title_tr: finish_shop) — the books, sets and journals of the two listings, Grapevine
    first, each store in its own order. A book the store stopped listing (extra.missing_since) stays
    SHOP_SEASONAL_GRACE_DAYS, then is left out. Each row's title in both languages (`title_tr`) is asked of the
    translator — its own clean title, translated as the Book of the Month's titles are — unless the same artwork has
    an edition in the other language (book_groups): that edition's own title is the translation."""
    rows: list[dict] = []
    sigs: dict[str, str] = {}
    books = [i for i in items if i.get("kind") == "book" and (i.get("extra") or {}).get("pub") in SHOP_PUBS]
    books.sort(key=lambda i: (SHOP_PUBS.index(i["extra"]["pub"]), _int_or_none(i["extra"].get("position")) or 0, i["id"]))
    offers = {(b["pub"], str(b.get("sku") or "").upper()) for b in botm_rows if b.get("sku")}
    for it in books:
        ex = it["extra"]
        pub = ex["pub"]
        lang = it.get("lang") if it.get("lang") in LANGS else ("es" if pub == "lv" else "en")
        title = fix_title(it.get("title"))
        if not title or not it.get("url"):
            continue
        gone = _day_or_none(ex.get("missing_since"))
        if gone and (ctx.today_local - gone).days > SHOP_SEASONAL_GRACE_DAYS:
            log.info("shop: %s has not been on its store's books listing since %s — left out", it["id"], gone)
            continue
        read = _day_or_none(ex.get("read"))
        clean = fix_title(ex.get("title_clean")) or title
        price = _num(ex.get("price"))
        sku = clean_text(ex.get("sku")) or None
        kind = ex.get("type") if ex.get("type") in SHOP_BOOK_TYPES else "book"
        row = {"id": it["id"], "pub": pub, "lang": lang, "title": title,
               "short": fix_title(ex.get("short")) or clean, "title_tr": {"en": clean, "es": clean},
               "url": it["url"], "image": shop_asset(it.get("image")), "art": shop_asset(ex.get("art")),
               "price": price, "currency": ex.get("currency") or "USD", "sku": sku,
               "kind": kind,
               "edition": ex.get("edition") if ex.get("edition") in SHOP_BOOK_EDITIONS else "",
               "group": "", "position": len(rows),
               # this month's Book of the Month (the offer is still on: botm rows past their end are left out)
               "botm": (pub, (sku or "").upper()) in offers,
               # the day the price was read, and whether it is still one read before an announced book price change
               # (eleventy/filters/shop.js botmPriceState, as for the Book of the Month; a journal or an agenda is no
               # book — books_more does not name it —, and after the change's notice the store's price is the price)
               "read": read.isoformat() if read else None,
               "price_stale": kind != "other" and PC.book_stale(changes, it["id"], sku, price, read, memory,
                                                                ctx.today_local),
               "machine": []}
        if row["art"] and ex.get("art_sig"):
            sigs[row["id"]] = str(ex["art_sig"])
        rows.append(row)
    book_groups(rows, sigs)
    for row in rows:
        # the other language's edition of the same artwork (the first one): its own title is the translation — never
        # asked of the translator ("book_twin": finish_shop writes both titles as overrides.yml spells them)
        twin = next((r for r in rows if r["group"] == row["group"] and r["lang"] != row["lang"] and r["kind"] == row["kind"]), None)
        clean = row["title_tr"][row["lang"]]
        if twin:
            row["title_tr"][twin["lang"]] = twin["title_tr"][twin["lang"]]
            wanted.append((row, "book_twin", clean, row["lang"]))
        else:
            wanted.append((row, "book_title", clean, row["lang"]))
    return rows


# ---- price changes AA Grapevine announced (config/site.yml price_changes; scripts/sync/price_changes.py) ----
# Each affected 1-year plan gets `change` {key, new, stale} (the next change still to come, else the latest one in
# effect), each Book of the Month `price_stale` (read after a book price change took effect but still at its old
# regular price), and shop.json `price_changes` holds each change's days, the moments the pages switch (00:00
# Central) and the notice's rows. The pages show both states and switch in the browser at those moments (app.js
# GV.expire), so a page built — or saved for offline use — before the day is right on the day.
def price_change_specs(ctx: Ctx) -> list[dict]:
    """The checked settings; a change with a mistake is skipped or corrected and reported (log + status.json
    `problems.price_changes` → "Settings problem" in the Actions run summary), never fatal."""
    try:
        changes, problems = PC.specs(ctx.cfg)
    except Exception as e:  # specs() reports its own problems; even a bug in it never stops the build
        changes, problems = [], [f"price_changes: not understood ({type(e).__name__}: {e})"]
    for p in problems:
        log.warning("config/site.yml %s", p)
    if problems:
        ctx.raw_problems["price_changes"] = ("config/site.yml " + " / ".join(problems))[:2000]
    return changes


def plan_change(changes: list[dict], pub: str, ex: dict, item_id: str, price: float | None, memory: Any,
                today: date, last_read: str | None) -> tuple[dict, float, bool] | None:
    """(the change, its new price, stale) for a plan one of the changes affects, else None. The next change still to
    come wins over one already in effect (the site shows one switch at a time). `last_read`: the day the store was
    last read (Central) — a read before the effective day means its prices are the old ones."""
    hits = [(c, n) for c in changes if (n := PC.new_price(c, pub, ex.get("type"), ex.get("term_months"))) is not None]
    if not hits:
        return None
    ahead = [h for h in hits if h[0]["effective"] > today]
    c, new = ahead[0] if ahead else hits[-1]          # (specs are sorted by effective day)
    read_before = bool(last_read) and str(last_read) < c["effective"].isoformat()
    _shown, stale = PC.resolve(c, new, item_id, price, memory, today, read_before)
    return c, new, stale


def price_changes_doc(ctx: Ctx, changes: list[dict], affected: list[tuple[dict, dict, dict, bool]]) -> list[dict]:
    """shop.json `price_changes`: one entry per change — its days, the moments the pages switch, where it was
    announced, the pattern that finds AA Grapevine's notice on Drive, books_more and the notice's rows: each 1-year
    plan it changes with the store's price today (`now`, the U.S. listing first; null when the stores list none)
    and what the plan shows from the effective day (`after`: the new price while the store data still has the old
    one, else the store's)."""
    out = []
    order = {r: i for i, r in enumerate(SHOP_REGIONS)}
    for c in changes:
        rows = []
        for (pub, typ), new in sorted(c["yearly"].items(), key=lambda kv: (SHOP_PUBS.index(kv[0][0]), SHOP_TYPES.index(kv[0][1]))):
            mine = sorted(((sub, plan, stale) for (cc, sub, plan, stale) in affected
                           if cc is c and sub["pub"] == pub and plan["type"] == typ),
                          key=lambda x: order.get(x[0]["region"], 9))
            sub, plan, stale = mine[0] if mine else (None, None, True)
            now = plan["price"] if plan else None
            rows.append({"pub": pub, "type": typ, "new": new, "now": now,
                         "after": new if (stale or now is None) else now})
        en, es = c["source"]
        why_en, why_es = c.get("why") or ("", "")
        out.append({
            "key": c["key"], "announced": c["announced"].isoformat(), "effective": c["effective"].isoformat(),
            "notice_until": c["notice_until"].isoformat(),
            # 00:00 Central on those days (the notice's last day ends at the next midnight)
            "at": {"announced": PC.day_start(c["announced"], ctx.tz), "effective": PC.day_start(c["effective"], ctx.tz),
                   "notice_end": PC.day_start(c["notice_until"] + timedelta(days=1), ctx.tz)},
            # the committee's own words; one language only: shown as written on both pages (source_lang)
            "source": {"en": en or es, "es": es or en}, "source_lang": {"en": "en" if en else "es", "es": "es" if es else "en"},
            # AA Grapevine's reason, as the block gives it (`why` / `why_es`; null: none — the notice gives no reason,
            # never another change's), shown like the source
            "why": {"en": why_en or why_es, "es": why_es or why_en} if (why_en or why_es) else None,
            "why_lang": {"en": "en" if why_en else "es", "es": "es" if why_es else "en"} if (why_en or why_es) else None,
            "doc_match": c["doc_match"], "books_more": c["books_more"], "yearly": rows,
        })
    return out


def build_shop(ctx: Ctx, i18n: I18n) -> tuple[dict, list[tuple[dict, str, str, str]]]:
    """shop.json without its translations (→ finish_shop); the texts to translate are registered
    with `i18n` (Book of the Month titles and blurbs, type descriptions, the bulk-discount note).
    An offer whose end date has passed is left out (the official page may still show it).
    The price changes AA Grapevine announced (config/site.yml price_changes) mark the 1-year plans they affect
    and are listed in `price_changes` (price_changes_doc)."""
    env = ctx.raw.get("shop") or {}
    items = ctx.items("shop")
    today = ctx.today_local.isoformat()
    doc = empty_shop(env.get("updated"))
    wanted: list[tuple[dict, str, str, str]] = []
    changes = price_change_specs(ctx)
    memory = env.get("price_memory") if isinstance(env.get("price_memory"), dict) else {}
    last_read = local_day(ctx, env.get("attempted") or env.get("updated"))
    affected: list[tuple[dict, dict, dict, bool]] = []

    for pub in SHOP_PUBS:
        it = next((i for i in items if i.get("id") == f"botm:{pub}" and i.get("kind") == "botm"), None)
        if not it:
            continue
        ex = it.get("extra") or {}
        if ex.get("ends") and str(ex["ends"]) < today:
            log.info("shop: the %s Book of the Month offer ended %s — left out", pub, ex["ends"])
            continue
        lang = it.get("lang") if it.get("lang") in LANGS else ("es" if pub == "lv" else "en")
        title, blurb = fix_title(it.get("title")), clean_text(it.get("summary"))
        if not title or not it.get("url"):
            continue
        read = _day_or_none(ex.get("read"))
        row = {"id": it["id"], "pub": pub, "lang": lang, "title": title, "url": it["url"],
               "page_url": ex.get("page_url"), "image": it.get("image") or None,
               "price": _num(ex.get("price")), "sale_price": _num(ex.get("sale_price")),
               "discount_pct": ex.get("discount_pct"), "currency": ex.get("currency") or "USD",
               "sku": ex.get("sku"), "starts": ex.get("starts"), "ends": ex.get("ends"),
               "month_label": ex.get("month_label"), "blurb": blurb,
               # the day the prices were read: from an announced book price change on, an older read's prices
               # are not shown (eleventy/filters/shop.js)
               "read": read.isoformat() if read else None,
               # …nor those of a read on or after that day that still shows the regular price read before it
               # (the store's page not updated yet: price_changes.book_stale against the price memory)
               "price_stale": PC.book_stale(changes, it["id"], ex.get("sku"), ex.get("price"), read, memory,
                                            ctx.today_local),
               "i18n": {}, "machine": set()}
        for f in ("title", "blurb"):
            if row[f]:
                wanted.append((row, f, row[f], lang))
        month = _int_or_none(ex.get("month"))
        if month and 1 <= month <= 12:          # written by rule, never machine-translated
            row["i18n"]["month_label"] = {"en": MONTHS_EN[month - 1], "es": MONTHS_ES[month - 1]}
        elif row["month_label"]:
            wanted.append((row, "month_label", row["month_label"], lang))
        doc["botm"].append(row)

    by_key: dict[tuple[str, str], list[dict]] = {}
    for it in items:
        ex = it.get("extra") or {}
        if it.get("kind") == "subscription" and ex.get("pub") in SHOP_PUBS and ex.get("region") in SHOP_REGIONS:
            by_key.setdefault((ex["pub"], ex["region"]), []).append(it)
    listings = [x for x in (env.get("listings") or []) if isinstance(x, dict)]
    for pub in SHOP_PUBS:
        for region in SHOP_REGIONS:
            plans = sorted(by_key.get((pub, region), []),
                           key=lambda i: (_int_or_none((i.get("extra") or {}).get("position")) or 0, i["id"]))
            if not plans:
                continue
            url = next((x.get("url") for x in listings if x.get("pub") == pub and x.get("region") == region), None)
            sub = {"pub": pub, "region": region, "url": url or (plans[0].get("extra") or {}).get("listing_url"), "plans": []}
            for i in plans:
                ex = i.get("extra") or {}
                row = {
                    "type": ex.get("type") if ex.get("type") in (*SHOP_TYPES, "other") else "other",
                    "term_months": _int_or_none(ex.get("term_months")), "title": clean_text(i.get("title")),
                    "price": _num(ex.get("price")), "currency": ex.get("currency") or "USD", "sku": ex.get("sku"),
                    "url": i.get("url"), "image": i.get("image") or None,
                    "volume": [{"min": _int_or_none(v.get("min")), "max": _int_or_none(v.get("max")),
                                "price": _num(v.get("price"))}
                               for v in (ex.get("volume") or []) if isinstance(v, dict)],
                }
                # a 1-year plan an announced price change affects: the change, its new price and whether the
                # store price here is still the old one (then the new one shows from the effective day)
                hit = plan_change(changes, pub, ex, i["id"], row["price"], memory, ctx.today_local, last_read)
                if hit:
                    c, new, stale = hit
                    row["change"] = {"key": c["key"], "new": new, "stale": stale}
                    affected.append((c, sub, row, stale))
                sub["plans"].append(row)
            doc["subscriptions"].append(sub)

    bulk = env.get("bulk_discounts") if isinstance(env.get("bulk_discounts"), dict) else {}
    tiers = [{"min": _int_or_none(t.get("min")), "max": _int_or_none(t.get("max")), "off": _num(t.get("off")) or 0.0}
             for t in (bulk.get("tiers") or []) if isinstance(t, dict) and _int_or_none(t.get("min")) is not None]
    doc["bulk_discounts"] = {"source_url": bulk.get("source_url"), "tiers": tiers}
    note = {k: clean_text(v) for k, v in (bulk.get("note") or {}).items() if k in LANGS and clean_text(v)}
    if note:
        cell = dict(note)
        doc["bulk_discounts"]["note"] = cell
        if len(note) == 1:                    # only one store printed it: translate it
            src, text = next(iter(note.items()))
            wanted.append((cell, "", text, src))

    raw_types = env.get("types") if isinstance(env.get("types"), dict) else {}
    for pub in SHOP_PUBS:
        for typ in SHOP_TYPES:
            t = (raw_types.get(pub) or {}).get(typ)
            text = clean_text(t.get("text")) if isinstance(t, dict) else ""
            if text:
                src = t.get("lang") if t.get("lang") in LANGS else ("es" if pub == "lv" else "en")
                cell = doc["types"].setdefault(pub, {}).setdefault(typ, {src: text})
                wanted.append((cell, "", text, src))

    # Specialty items: each store's own product (title, price, picture, its short description in the store's
    # language — never machine-translated: the other-language page uses the site's own line instead).
    specials = [i for i in items if i.get("kind") == "specialty" and (i.get("extra") or {}).get("pub") in SHOP_PUBS]
    specials.sort(key=lambda i: (SHOP_PUBS.index(i["extra"]["pub"]), _int_or_none(i["extra"].get("position")) or 0, i["id"]))
    for it in specials:
        ex = it["extra"]
        pub = ex["pub"]
        lang = it.get("lang") if it.get("lang") in LANGS else ("es" if pub == "lv" else "en")
        title = clean_text(it.get("title"))
        if not title or not it.get("url") or _num(ex.get("price")) is None:
            continue
        gone = _day_or_none(ex.get("missing_since"))
        if gone and (ctx.today_local - gone).days > SHOP_SEASONAL_GRACE_DAYS:
            log.info("shop: %s has not been on the store since %s (out of season) — left out", it["id"], gone)
            continue
        row = {"id": it["id"], "pub": pub, "lang": lang, "type": ex.get("type") if ex.get("type") in SHOP_SPECIALTY else "other",
               "title": title, "url": it["url"], "image": it.get("image") or None, "price": _num(ex.get("price")),
               "currency": ex.get("currency") or "USD", "sku": ex.get("sku"),
               "volume": [{"min": _int_or_none(v.get("min")), "max": _int_or_none(v.get("max")), "price": _num(v.get("price"))}
                          for v in (ex.get("volume") or []) if isinstance(v, dict) and _num(v.get("price")) is not None],
               "trilingual": bool(ex.get("trilingual")), "pack": _int_or_none(ex.get("pack")),
               "text": clean_text(it.get("summary")), "page_url": ex.get("page_url")}
        doc["specialty"].append(row)

    # Books (the two listings): after the Book of the Month rows (a book on offer is marked `botm`)
    doc["books"] = build_books(ctx, items, doc["botm"], changes, memory, wanted)

    doc["price_changes"] = price_changes_doc(ctx, changes, affected)
    for _t, _f, text, src in wanted:
        if _f != "book_twin":                 # (a book with an edition in the other language: nothing to translate)
            i18n.want(text, src, (0, 0.0))
    return doc, wanted


def finish_shop(doc: dict, wanted: list[tuple[dict, str, str, str]], i18n: I18n) -> None:
    for target, field, text, src in wanted:
        pair, machine = i18n.pair(text, src)
        if not field:                         # a plain {en, es} cell (type description, bulk note)
            target.update(pair)
            continue
        if field == "book_title":             # a book's title in both languages (build_books): title_tr
            if machine:
                en_title_case(pair, src)
            target["title_tr"] = pair
            target["machine"] = [other(src)] if machine else []
            continue
        if field == "book_twin":              # …and one whose other-language edition gives it (book_groups)
            respell = getattr(i18n, "respell", lambda t, _l: t)
            target["title_tr"] = {lang: respell(target["title_tr"][lang], lang) for lang in LANGS}
            target["machine"] = []
            continue
        if machine and field in TITLE_FIELDS:
            en_title_case(pair, src)
        target["i18n"][field] = pair
        if machine:
            target["machine"].add(other(src))
    for row in doc["botm"]:
        row["i18n"] = {k: row["i18n"][k] for k in ("title", "blurb", "month_label") if k in row["i18n"]}
        row["machine"] = sorted(row.get("machine") or [])


def shop_count(doc: dict) -> int:
    return (len(doc.get("botm") or []) + sum(len(s.get("plans") or []) for s in doc.get("subscriptions") or [])
            + len(doc.get("specialty") or []) + len(doc.get("books") or []))


# =========================================================================== audio project (stories by phone)
# data/raw/audio_project.json (scripts/sync/audio_project.py) → data/site/audio_project.json: the phone
# lines, keys to press, e-mail addresses and links of Grapevine's Audio Project and La Viña's "Graba tu
# historia", as the official pages give them. Nothing is translated: /contribute/ words the steps itself
# (community.rec.*, hand-written) around these values. Contract: docs/DATA_SCHEMA.md → "audio_project.json".
AUDIO_FIELDS = {
    "gv": ("page_url", "phone", "tel", "minutes_min", "minutes_max", "keys", "email", "formats", "no_speakers",
           "channel_url", "playlists", "checked"),
    "lv": ("page_url", "instructions_url", "tips_url", "topics_url", "sample_url", "phone", "tel", "minutes_max",
           "keys", "permission_text", "long_distance", "email", "formats", "no_speakers", "checked"),
}
_AUDIO_TEL = re.compile(r"^\+1\d{10}$")
_AUDIO_KEY = re.compile(r"^[0-9#*]$")
_AUDIO_EMAIL = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")


def us_phone(tel: str) -> str:
    """"+15597261216" → "(559) 726-1216": both story lines in one style (the site's, like the customer
    service numbers in config/site.yml), whatever way each official page writes its number."""
    d = str(tel)[2:]
    return f"({d[:3]}) {d[3:6]}-{d[6:]}"


def empty_audio_project(updated: str | None = None) -> dict:
    return {"updated": updated, "fixture": False, "checked": None, "gv": None, "lv": None}


def build_audio_project(ctx: Ctx) -> dict:
    """{gv, lv, checked}: one entry per publication whose phone line is known (else null), with only the
    fields the page uses, each checked again (a number the page can dial, keys that are one digit / # / *,
    a real e-mail address). `checked` = the older of the two parts' last good reading."""
    env = ctx.raw.get("audio_project") or {}
    doc = empty_audio_project(env.get("updated"))
    by_id = {i.get("id"): i for i in ctx.items("audio_project")}
    checked = []
    for pub, fields in AUDIO_FIELDS.items():
        ex = (by_id.get(f"audio:{pub}") or {}).get("extra") or {}
        if not ex.get("phone") or not _AUDIO_TEL.match(str(ex.get("tel") or "")):
            continue
        row = {k: ex.get(k) for k in fields}
        row["phone"] = us_phone(ex["tel"])        # shown; `tel` is dialled
        row["keys"] = {k: str(v) for k, v in (ex.get("keys") or {}).items() if _AUDIO_KEY.match(str(v))}
        row["email"] = ex.get("email") if _AUDIO_EMAIL.match(str(ex.get("email") or "")) else None
        row["formats"] = [str(f) for f in (ex.get("formats") or []) if re.fullmatch(r"[A-Z0-9]{2,5}", str(f))]
        for k in ("minutes_min", "minutes_max"):
            if k in row:
                row[k] = _int_or_none(row[k])
        for k in ("no_speakers", "long_distance"):
            if k in row:
                row[k] = bool(row[k])
        if pub == "gv":
            row["playlists"] = [{"title": clean_text(p.get("title")), "url": p.get("url")}
                                for p in (ex.get("playlists") or [])
                                if isinstance(p, dict) and clean_text(p.get("title")) and p.get("url")]
        else:
            row["permission_text"] = clean_text(ex.get("permission_text")) or None
        doc[pub] = row
        if row.get("checked"):
            checked.append(str(row["checked"]))
    doc["checked"] = min(checked) if checked else None
    return doc


# =========================================================================== the Area's e-mails (round 46)
# NETA 65's e-mails to its members, as its Mailchimp archive page lists them (scripts/sync/area_emails.py: every one
# ever seen is kept, up to 300) → data/site/area_emails.json → /bulletin/#area-emails (src/pages/bulletin.njk, through
# eleventy/filters/committee.js cmAreaEmails) — and, since round 51 (the owner: "the mailchimp new email didnt show up
# on whats new"), What's New and its RSS feeds: one entry per e-mail (email_news, planned by plan_whatsnew from this
# file's rows). Nothing is translated: a subject is the Area's own words, in English (the Spanish pages mark it
# lang="en"). Contract: docs/DATA_SCHEMA.md → "area_emails.json".
AREA_EMAIL_NEW_DAYS = 7       # "New" on /bulletin/: an e-mail sent today or in the 6 days before (Central time)


def empty_area_emails(updated: str | None = None) -> dict:
    return {"updated": updated, "fixture": False, "items": []}


def area_email_new(ctx: Ctx, it: dict) -> bool:
    """Is one of the Area's e-mails (a raw item, an area_emails.json row or its What's New entry) "New"? Sent within
    AREA_EMAIL_NEW_DAYS of today, Central time — an undated one by the day the site first had it. The one rule of
    /bulletin/ and What's New (Ctx.is_new asks this for every item of kind "email": the committee's own too)."""
    sent = _day_or_none(it.get("date"))
    day = sent or _day_or_none(local_day(ctx, it.get("first_seen")))
    return bool(day and 0 <= (ctx.today_local - day).days < AREA_EMAIL_NEW_DAYS)


def build_area_emails(ctx: Ctx) -> dict:
    """{updated, items: [{id, date, title, url, first_seen, is_new}]}, newest first (the day sent, then first_seen,
    then the archive's own order — area_emails.sort_key). Each link is checked again (https, a Mailchimp host —
    area_emails.email_url: a hand-edited raw file's other link is left out and noted on /status/); an e-mail
    without a title is left out too. `is_new`: sent within AREA_EMAIL_NEW_DAYS of today (Central — area_email_new).
    These rows are also what What's New lists (plan_whatsnew → email_news): the two never disagree."""
    from . import area_emails as AE
    env = ctx.raw.get("area_emails") or {}
    rows = []
    for it in sorted(ctx.items("area_emails"), key=AE.sort_key, reverse=True):
        url, title = AE.email_url(it.get("url")), AE.tidy_title(it.get("title"))
        if not url or not title:
            ctx.note_item("area_emails", f"data/raw/area_emails.json: {it.get('id')} left out — "
                                         + ("it has no subject" if url else "its link is not a Mailchimp address"))
            continue
        sent = _day_or_none(it.get("date"))
        rows.append({"id": it["id"], "date": sent.isoformat() if sent else None, "title": title, "url": url,
                     "first_seen": it.get("first_seen"), "is_new": ctx.is_new({**it, "kind": "email"}, "area_emails")})
    return {**empty_area_emails(env.get("updated")), "items": rows}


def email_news(row: dict) -> dict | None:
    """What's New's entry for one of the Area's e-mails (round 51), from its area_emails.json row (build_area_emails:
    its link already checked, its subject tidied) — None for a row without an id, a link or a subject (a kept file a
    person edited). A site item like every other:
      id "mail:eepurl.com/…" (the row's), source "neta65", kind "email", url the e-mail on Mailchimp (the pages open it
      in a new tab), title the subject, summary "", lang "en", date the day sent (or null), first_seen, image null,
      tags [], category null, status "ok", extra {}
    Its words are the Area's own, never translated: `i18n` gives the subject as written in BOTH languages and `machine`
    is [] (cover_news's way), so no translation job is ever queued for it and no page says "Auto-translated"; the
    Spanish pages mark it lang="en" (community.js prep `_titleLang`). `is_new` is /bulletin/'s rule (Ctx.is_new →
    area_email_new), set by the build (main). Its news date — plan_whatsnew — is email_news_ts: the day it was sent
    (Central), at the moment the site found it that day or at the top of the day when it found it later; an undated
    one the moment the site first had it, never one of the first harvest."""
    iid, url, title = (str(row.get(k) or "").strip() for k in ("id", "url", "title"))
    if not iid or not url or not title:
        return None
    sent = _day_or_none(row.get("date"))
    return {"id": iid, "source": "neta65", "kind": "email", "url": url, "title": title, "summary": "", "lang": "en",
            "date": sent.isoformat() if sent else None, "first_seen": row.get("first_seen"), "image": None, "tags": [],
            "category": None, "status": "ok", "extra": {},
            "i18n": {"title": {"en": title, "es": title}, "summary": {"en": "", "es": ""}}, "machine": []}


def email_news_ts(ctx: Ctx, it: dict) -> float | None:
    """The news time of one of the Area's e-mails on What's New (an email_news entry; plan_whatsnew), or None.
    Its DAY is Ctx.effective_ts's on area_emails' own first harvest: the day it was sent (ts reads the bare date as noon
    UTC — 6 AM CST / 7 AM CDT, that Central day), whenever the site found it (the first harvest's dated e-mails too:
    they were sent then); an undated one — or a day more than one day ahead, a hand edit — the moment the site first
    had it, never one of the first harvest. Those are unchanged here.
    Its TIME within the day sent (round 51, the owner: "the mailchimp new email didnt show up on whats new"): the
    archive gives the day only, and the site finds an e-mail hours after it went out — at noon UTC it sat below every
    entry of its day that has a time, so on a busy day it was folded behind "Show N more" (the page shows 6 a day:
    whats-new.njk CAP). So it is the moment the site found it (`first_seen`; now when there is none), but at the latest
    the last second of the day sent (11:59:59 PM, site time zone — Central) and never after now, and at the earliest
    noon UTC as before: found the same day, its real time ("Notes and Notables 75-45", sent December 15, found 03:08 UTC
    on the 16th = 9:08 PM Central on the 15th); found on a later day (the first harvest's December 3 e-mails, read
    December 10), the top of its day. So an e-mail found on a later day is the first entry of its day, and one found the
    same day ranks by when the site found it: only what appeared after that sits above it — on a day with 6 or more
    entries newer than the find (update.yml's midday run finds a morning e-mail) it is still behind "Show N more".
    Its Central day never moves — the page's day headings, the RSS pubDate (within that day), the "N updates since the
    1st" counts; the page prints no time for it (its `date` has none: community.js prep `_hasTime`). Only noon itself
    can lie ahead of now, as before (an e-mail of today read before noon UTC)."""
    wn = ctx.effective_ts(it, raw_source(it))
    sent = _day_or_none(it.get("date"))
    if wn is None or sent is None or wn != ts(it.get("date")):
        return wn                          # undated, or a day too far ahead: when the site first had it
    day_end = ctx.day_start_ts((sent + timedelta(days=1)).isoformat())
    if day_end is None:
        return wn
    found = ts(it.get("first_seen")) or ctx.now_ts
    return max(wn, min(found, day_end - 1, ctx.now_ts))


# =========================================================================== the committee's e-mails (round 64)
# The owner, December 31, 2026: "similar to areas email on bulletin page, can you do commitee mails from google groups?".
# What the committee sends to its own Google Group (config links.google_group), as the group's public page lists it
# (scripts/sync/group_emails.py: every e-mail ever seen is kept, up to 300 — one deleted in the group leaves the site)
# → data/site/group_emails.json → /bulletin/#committee-emails, right above the Area's (src/pages/bulletin.njk, through
# eleventy/filters/committee.js cmGroupEmails), and one What's New entry per e-mail (group_email_news). A subject is
# the committee's own words: nothing is translated. The sender's name, the snippet and every e-mail address of that page
# stay out of the site's data (group_emails.py, PRIVACY). Contract: docs/DATA_SCHEMA.md → "group_emails.json".
def empty_group_emails(updated: str | None = None) -> dict:
    return {"updated": updated, "fixture": False, "items": []}


def build_group_emails(ctx: Ctx) -> dict:
    """{updated, items: [{id, date, sent, title, url, first_seen, is_new}]}, newest first by the time it was sent
    (group_emails.sort_key). Each link is checked again (a conversation of a Google Group — group_emails.email_url: a
    hand-edited raw file's other link is left out and noted on /status/); an e-mail without a subject is left out too.
    `sent` is the time (ISO, UTC), `date` its Central day; null for one a hand edit left without them. `is_new`: the
    Area's rule (area_email_new). These rows are also what What's New lists (plan_whatsnew → group_email_news)."""
    from . import group_emails as GE
    env = ctx.raw.get("group_emails") or {}
    rows = []
    for it in sorted(ctx.items("group_emails"), key=GE.sort_key, reverse=True):
        url, title = GE.email_url(it.get("url")), GE.tidy_title(it.get("title"))
        if not url or not title:
            ctx.note_item("group_emails", f"data/raw/group_emails.json: {it.get('id')} left out — "
                                          + ("it has no subject" if url else "its link is not a Google Groups one"))
            continue
        sent = GE.sent_of(it)
        day = _day_or_none(it.get("date")) or _day_or_none(local_day(ctx, sent))
        row = {"id": it["id"], "date": day.isoformat() if day else None, "sent": sent, "title": title, "url": url,
               "first_seen": it.get("first_seen")}
        rows.append({**row, "is_new": ctx.is_new({**row, "kind": "email"}, "group_emails")})
    return {**empty_group_emails(env.get("updated")), "items": rows}


def group_email_news(row: dict) -> dict | None:
    """What's New's entry for one of the committee's e-mails (round 64), from its group_emails.json row: an Area e-mail's
    entry (email_news: the subject in both languages, `machine` [], lang "en", its `date` the bare day — the page prints
    no time), but the committee's own: source "committee", url the conversation in the Google Group."""
    it = email_news(row)
    return {**it, "source": "committee"} if it else None


def group_email_news_ts(ctx: Ctx, it: dict, row: dict) -> float | None:
    """The news time of one of the committee's e-mails: the time it was sent (Google gives it, to the second) — never after
    now. One without it (a hand-edited raw file): the Area's rule on its day (email_news_ts)."""
    sent = ts(row.get("sent"))
    return min(sent, ctx.now_ts) if sent is not None else email_news_ts(ctx, it)


# =========================================================================== the booth display (Drive booth folder)
# The files of the committee's Drive booth folder (data/raw/drive.json, category "booth": drive.py read each name
# into extra.booth with scripts/sync/booth_names.py) → data/site/booth.json, which the booth display's build reads
# (src/_data/booth.js; scripts/build/booth-media.mjs copies the pictures, videos and sound files for offline use).
# Ctx.items("drive") leaves these files out, so none of them ever reaches another site file. Nothing is
# translated: a title is the caption the committee wrote, in the file's own language(s).
# Contract: docs/DATA_SCHEMA.md → "booth.json".
BOOTH_IMAGE = "https://lh3.googleusercontent.com/d/{id}=s1920"     # Drive's picture: the photo, page 1, a frame
BOOTH_THUMB = "https://lh3.googleusercontent.com/d/{id}=w600"
BOOTH_DOWNLOAD = "https://drive.usercontent.google.com/download?id={id}&export=download&confirm=t"
_DRIVE_CLOCK = re.compile(r"(?i)\d{1,2}:\d{2}\s*(?:[ap]\.?\s*m\.?)?")   # "7:49 am": changed in the last 24 hours


def empty_booth() -> dict:
    return {"updated": None, "fixture": False, "collections": [], "items": [], "problems": []}


def _natural(s: str) -> tuple:
    """'IMG_2' before 'IMG_10': the numbers in a file name compared as numbers."""
    return tuple((0, int(p), "") if p.isdigit() else (1, 0, p) for p in re.split(r"(\d+)", (s or "").casefold()) if p)


_BARE_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
_STAMP = re.compile(r"[0-9a-f]{10}")                       # what booth_stamp makes (short_hash, 10 characters)


def booth_stamp(ex: dict, prev: dict | None = None) -> str:
    """A short hash of a file's id, change time and size: the name of the build's media copy
    (scripts/build/booth-media.mjs: "<stamp>-<words>.<ext>"), which changes with every new version of the file —
    and ONLY then: a new name makes the build download the file again, and every booth device that saved the show
    for offline use save it again (a whole video, over the hall's Wi-Fi, on the morning of an event).

    With GOOGLE_API_KEY, `modified` is the exact time of the change: the hash of it is all it takes. Without the
    key Drive gives only the DAY a file changed (and no size), plus its clock time while the change is less than
    24 hours old ("7:49 am" — Pacific time; parse_modified_text dates it in Central time): that clock time counts
    too, so a file replaced on the day it was added gets a new stamp. The next day the listing shows only the day
    ("Oct 2" — Drive's own Pacific day, so one day earlier for a change made between 10 pm and midnight Pacific),
    and the file is still the same version: then the stamp of the last booth.json (`prev`, that file's row there)
    is kept, when that row has the same size and a day of its own (never an exact API time) that is the listed day
    or the day after it. A day later than the last one is a new version (a fresh stamp), and so is a new clock
    time. (A file replaced AGAIN later on the same day and listed by no sync until its clock time is gone keeps
    the earlier stamp: the sync runs several times a day, so a change is seen while its clock time shows.)"""
    fid = ex.get("file_id")
    day = str(ex.get("modified") or "")
    size = ex.get("size_bytes") or ""
    clock = str(ex.get("modified_text") or "").strip()
    if _DRIVE_CLOCK.fullmatch(clock):
        return short_hash(f"{fid}|{day}|{size}|{clock}", 10)
    if isinstance(prev, dict):
        stamp, prev_day = str(prev.get("stamp") or ""), str(prev.get("modified") or "")
        if (_STAMP.fullmatch(stamp) and _BARE_DAY.fullmatch(day) and _BARE_DAY.fullmatch(prev_day)
                and (prev.get("size_bytes") or "") == size):
            try:
                if 0 <= (date.fromisoformat(prev_day) - date.fromisoformat(day)).days <= 1:
                    return stamp
            except ValueError:          # "2026-02-30": not a day — a fresh stamp
                pass
    return short_hash(f"{fid}|{day}|{size}|", 10)


def booth_item(it: dict, prev: dict | None = None) -> dict:
    """One file of booth.json `items`: its parsed name (extra.booth) + where to get it. Pictures, posters and
    videos: `image_url` (Drive's picture, 1920 px: the photo — a HEIC one converted —, a document's first page,
    a video's frame) and `thumb_url`; every file but a native Google one (a Doc, a Slides deck, a Drawing):
    `download_url` (the file itself — what the build copies of a video or sound file). `duration_sec`: a video's
    length, when Drive gave it (GOOGLE_API_KEY runs only: videoMediaMetadata; else null) — how long the booth holds
    a started Google Drive player's slide (eleventy/filters/booth.js driveItems). `prev`: the file's row in the last
    booth.json, whose stamp an unchanged file keeps (booth_stamp)."""
    ex = it.get("extra") or {}
    b = ex["booth"]
    fid = ex.get("file_id") or it["id"].split(":", 1)[-1]
    kind = b.get("kind")
    picture = kind in ("photo", "poster", "video")
    native = str(ex.get("mime") or "").startswith("application/vnd.google-apps.")
    dur = ex.get("duration_sec")
    return {
        "id": it["id"], "file_id": fid, "name": ex.get("name") or it.get("title") or "", "mime": ex.get("mime") or "",
        "size_bytes": ex.get("size_bytes"),
        "duration_sec": dur if type(dur) is int and dur > 0 else None,
        "modified": ex.get("modified"),
        "title": b.get("title") or "", "kind": kind, "pub": b.get("pub") or "both",
        "langs": [lang for lang in b.get("langs") or [] if lang in LANGS],
        "caption": bool(b.get("caption")), "order": b.get("order"), "seconds": b.get("seconds"),
        "start": b.get("start"), "end": b.get("end"), "muted": bool(b.get("muted")),
        "weight": b.get("weight") or 1, "first": bool(b.get("first")), "from": b.get("from"), "until": b.get("until"),
        "fit": b.get("fit"), "collection": b.get("collection") or BOOTH.MAIN,
        "text": b.get("text") if kind == "message" else None,
        "image_url": BOOTH_IMAGE.format(id=fid) if picture else None,
        "thumb_url": (ex.get("thumb_url") or BOOTH_THUMB.format(id=fid)) if picture else None,
        "download_url": None if native else BOOTH_DOWNLOAD.format(id=fid),
        "view_url": ex.get("view_url") or f"https://drive.google.com/file/d/{fid}/view",
        "stamp": booth_stamp({**ex, "file_id": fid}, prev),
    }


def build_booth(ctx: Ctx, prev_doc: dict | None = None) -> dict:
    """data/site/booth.json — the booth display's Drive files: {updated, fixture, collections, items, problems}.
    `prev_doc`: the booth.json of the last run (main reads it before writing the new one), so an unchanged file
    keeps its stamp — the name of its media copy (booth_stamp); none, an unreadable one or sample data (fixture):
    no earlier stamps.

    * items: every file that can be shown (booth_item), in the player's "In order" order — the "(first)" ones,
      then by order number (files without one after), then by name (numbers as numbers). A file switched off
      ("(off)", a name starting with "_" or "~") is left out silently; so is one whose "(until …)" day has
      passed (Central time): it can never show again, and the build need not copy it for offline use.
    * problems: the files that can never be shown, and why — {file: "<folders>/<name>", problem (English),
      problem_es, code} (booth_names.problem_of / PROBLEMS: a type the booth cannot show, a message without text,
      "(from …)" after "(until …)"), sorted by file, for the player's Items list (drive.py names the same files in
      a note the Actions run summary shows).
    * collections: [{id, label, count}] of the items: the files directly in the booth folder ("main", "Booth
      folder") first, then each sub-folder by name; one without a file to show is not listed.
    * updated: when the booth folder last changed — the newest first_seen / modified of the files listed (not
      the run's time, so the file, and the build's media cache key, change only when the booth content does);
      null without files."""
    today = ctx.today_local.isoformat()
    items: list[dict] = []
    problems: list[dict] = []
    seen: list[float] = []
    labels: dict[str, str] = {}
    expired = 0
    last = prev_doc if isinstance(prev_doc, dict) and prev_doc.get("fixture") is not True else {}
    prev = {str(r["file_id"]): r for r in (last.get("items") if isinstance(last.get("items"), list) else [])
            if isinstance(r, dict) and r.get("file_id")}
    for it in ctx.booth_items():
        ex = it.get("extra") or {}
        b = ex.get("booth")
        if not isinstance(b, dict):         # a raw file written before drive.py read booth names: read it now
            b = BOOTH.parse_booth_name(ex.get("name") or it.get("title") or "", ex.get("mime"), ex.get("path"))
            ex = {**ex, "booth": b}
        if b.get("off"):
            continue
        problem = BOOTH.problem_of(b)
        if not problem and b.get("until") and str(b["until"])[:10] < today:
            expired += 1
            continue
        seen += [t for t in (ts(it.get("first_seen")), ts(ex.get("modified"))) if t]
        if problem:
            where = "/".join([*(str(p) for p in ex.get("path") or []), ex.get("name") or it.get("title") or it["id"]])
            code = BOOTH.PROBLEM_CODES.get(problem, "other")
            problems.append({"file": where, "problem": problem,
                             "problem_es": BOOTH.PROBLEMS[code][1] if code in BOOTH.PROBLEMS else problem,
                             "code": code})
            continue
        row = booth_item({**it, "extra": ex}, prev.get(str(ex.get("file_id") or it["id"].split(":", 1)[-1])))
        labels.setdefault(row["collection"], b.get("collection_label") or row["collection"])
        items.append(row)
    items.sort(key=lambda r: (not r["first"], r["order"] is None, r["order"] or 0, _natural(r["name"]), r["id"]))
    problems.sort(key=lambda p: (p["file"].casefold(), p["file"]))
    counts: dict[str, int] = {}
    for r in items:
        counts[r["collection"]] = counts.get(r["collection"], 0) + 1
    collections = [{"id": c, "label": labels[c], "count": counts[c]}
                   for c in sorted(counts, key=lambda c: (c != BOOTH.MAIN, labels[c].casefold(), c))]
    if items or problems or expired:
        log.info("booth: %d file(s) to show in %d collection(s), %d problem(s), %d past their (until …) day",
                 len(items), len(collections), len(problems), expired)
    for p in problems:
        log.warning("booth: %s — %s", p["file"], p["problem"])
    return {"updated": to_iso(datetime.fromtimestamp(max(seen), timezone.utc)) if seen else None,
            "fixture": False, "collections": collections, "items": items, "problems": problems}


# Weekly Open meetings: the Grapevine one (Wednesdays) first — templates read db.weekly_open.items[0] —
# then La Viña's (Thursdays, config/site.yml `lavina_weekly_open`).
WEEKLY_OPEN_ORDER = ("weekly_open", "weekly_open_lv")


def weekly_open_items(ctx: Ctx) -> list[dict]:
    items = simple(ctx, "weekly_open")
    n = len(WEEKLY_OPEN_ORDER)
    return sorted(items, key=lambda i: WEEKLY_OPEN_ORDER.index(i["id"]) if i["id"] in WEEKLY_OPEN_ORDER else n)


# =========================================================================== status
CRAWL_KEYS = ("known_pages", "crawled_pages", "never_crawled", "never_crawled_events", "queue_remaining",
              "est_days_to_full", "last_run_pages", "pdfs", "pdfs_gone", "pdfs_with_details", "pdfs_with_thumbs",
              "page_errors", "new")


def crawl_summary(ctx: Ctx) -> dict:
    env = ctx.raw.get("pdfs") or {}
    stats = env.get("stats") or {}
    crawl = dict(env.get("crawl") or {})
    for k in CRAWL_KEYS:
        if k in stats and stats[k] is not None:
            crawl[k] = stats[k]                   # the newest stats win over the summary block
    if not crawl.get("known_pages"):
        st = read_json(STATE_DIR / "crawl-state.json", {}) or {}
        pages = st.get("pages") if isinstance(st.get("pages"), dict) else {}
        crawl.setdefault("known_pages", len(pages))
        crawl.setdefault("crawled_pages", sum(1 for p in pages.values() if isinstance(p, dict) and p.get("crawled_at")))
    crawl["pdfs"] = len([i for i in ctx.items("pdfs") if i.get("kind") == "pdf"])
    crawl["pdfs_gone"] = crawl.get("pdfs_gone", sum(1 for i in env.get("items", []) if i.get("status") == "gone"))
    crawl["updated"] = env.get("updated")
    crawl["attempted"] = env.get("attempted")
    return {k: crawl[k] for k in sorted(crawl)}


MORNING_GOAL = (5, 30)        # config site.morning_goal when missing or unreadable ("05:30", Central)


def quote_days(ctx: Ctx, days: int = 7) -> dict:
    """status.json → quote_days = {"goal": "HH:MM", "days": [{day, goal_at, gv, lv}]}, newest first: when
    the Grapevine and La Viña quotes of each of the last `days` days (Central) first came in —
    data/raw/quote.json history[].seen (quote.py: the UTC time the sync first read that day's quote; None
    = it has not come in) — and that day's goal as an instant: config site.morning_goal ("05:30" when
    missing or unreadable, `meeting.parse_hhmm`) in site.timezone, the time the Morning check
    (.github/workflows/morning.yml) puts the new day and the quote on the site by. /status/ shows each
    morning against it (eleventy/filters/freshness.js). The history did not keep these times before, so
    days before the first recorded `seen` are left out — the list fills up over its first week instead of
    saying those quotes never came in — and so is a day whose quote IS in the history without a time (an
    entry from before, today's on the day this came in included): its time is not known, and /status/
    never shows an invented one."""
    goal = parse_hhmm((ctx.cfg.get("site") or {}).get("morning_goal"), MORNING_GOAL)
    hist = (ctx.raw.get("quote") or {}).get("history")
    hist = hist if isinstance(hist, dict) else {}
    seen: dict[tuple[str, str], str] = {}
    unknown: set[str] = set()                     # days with a quote in, at a time not recorded
    for pub in QUOTE.PUB_ORDER:
        for h in hist.get(pub) or []:
            if not isinstance(h, dict) or not h.get("date"):
                continue
            if h.get("seen"):
                seen[(pub, str(h["date"])[:10])] = str(h["seen"])
            else:
                unknown.add(str(h["date"])[:10])
    first = min((d for _p, d in seen), default=None)
    rows = []
    for i in range(max(1, days)):
        d = ctx.today_local - timedelta(days=i)
        if i and (first is None or d.isoformat() < first):
            break
        if d.isoformat() in unknown:
            continue
        rows.append({"day": d.isoformat(),
                     "goal_at": to_iso(datetime(d.year, d.month, d.day, goal[0], goal[1], tzinfo=ctx.tz)),
                     **{p: seen.get((p, d.isoformat())) for p in QUOTE.PUB_ORDER}})
    return {"goal": f"{goal[0]:02d}:{goal[1]:02d}", "days": rows}


def covers_watch(ctx: Ctx) -> dict | None:
    """status.json → covers_watch (round 49): each recent magazine issue against the committee's Drive covers archive
    and the site's own cover (scripts/sync/cover_watch.py — the rules and why). None when it cannot be judged: Drive's
    or the articles' raw file is missing, unreadable or was never written (Ctx.load_raw then hands over no items — an
    empty Drive list would call every cover missing, an empty articles list would close a true issue). NOT when the
    articles update merely failed (ok false): its items are kept, and a La Viña archive error must not hide a
    Grapevine cover."""
    for name in ("drive", "articles"):
        if (name in getattr(ctx, "unreadable", ()) or name in getattr(ctx, "raw_missing", ())
                or getattr(ctx, "raw_problems", {}).get(name) == "missing"):
            return None
    raw = getattr(ctx, "raw", {}) or {}
    arts, drv = raw.get("articles"), raw.get("drive")
    if not isinstance(arts, dict) or not isinstance(drv, dict):
        return None
    return COVERS.watch(arts, drv, ctx.now, ctx.today_local)


def full_update(sources: list[dict]) -> str | None:
    """status.json → full_update: when the last FULL daily update ran — the newest `attempted` of the
    sources only it reads (run_all.FULL_ONLY; a source that is switched off or broken does not hold it
    back), or None when none of them ever ran. The build copies it into /build.json `full`, from which the
    Morning check starts the full update on the 1st of the month and after a day GitHub skipped."""
    times = [t for t in (ts(s.get("attempted")) for s in sources if s.get("source") in FULL_ONLY) if t is not None]
    return to_iso(datetime.fromtimestamp(max(times), timezone.utc)) if times else None


def morning_alarm_on(v: Any) -> bool:
    """config site.morning_alarm → is the outside morning alarm set up? (true, "true", "yes", "on")"""
    return v is True or str(v).strip().lower() in ("true", "yes", "on")


def morning_alarm_since(ctx: Ctx, previous: dict | None) -> str | None:
    """status.json → morning_alarm_since: when a build first saw config site.morning_alarm switched on — the last
    build's value while it stays on, this build's time when it was off (or not known) before; None while it is off.
    The issue about missed mornings (scripts/ops/report_issues.py mornings) counts only the mornings after it: the
    mornings before the alarm was set up blame no alarm."""
    if not morning_alarm_on((ctx.cfg.get("site") or {}).get("morning_alarm")):
        return None
    prev = (previous or {}).get("morning_alarm_since") if isinstance(previous, dict) else None
    return prev if isinstance(prev, str) and ts(prev) is not None else to_iso(ctx.now)


def kept_full_update(previous_status: Path, computed: str | None) -> str | None:
    """full_update for a quick or morning run (run_all passes --keep-full-update): the value of the last build's
    status.json, so only a full update moves it. A push run can also read a full-update-only source whose own input
    it changed (run_all --also: content/instagram.yml → instagram, …); its fresh `attempted` must not make the
    Morning check believe the full update ran — it would skip the 1st of the month's or delay its catch-up. No
    earlier value (a first build, an unreadable file) → the computed one."""
    try:
        prev = json.loads(previous_status.read_text(encoding="utf-8")).get("full_update")
    except (OSError, ValueError, AttributeError):
        prev = None
    return prev if isinstance(prev, str) and ts(prev) is not None else computed


def build_status(ctx: Ctx, translator: T.Translator | None, i18n: I18n, counts: dict[str, int],
                 translation_enabled: bool, tr_seconds: float, previous: dict | None = None) -> dict:
    """status.json. `previous` = the last build's status.json: a source whose raw file cannot be read — or is
    missing although the last build had items from it (ctx.unreadable, ctx.raw_missing, ctx.missing_failed) — keeps
    that build's row — its count, dates and stats, as the site keeps its items (carry_unreadable) — with ok false
    and the reason (a missing file of a source that had nothing: ok null, "not run yet"). Each row also carries the
    raw envelope's `changes` (this run's {"added", "removed", "held"[, "confirmed"]} — common.save_raw) and `held`
    (items held back after a sudden drop, without their ids and their own times — `ids`, `later` — or null)."""
    week_ago = ctx.now_ts - 7 * 86400
    before = {r.get("source"): r for r in ((previous or {}).get("sources") or []) if isinstance(r, dict)}
    sources = []
    for name, label, label_es in SOURCES:
        env = ctx.raw.get(name) or {}
        items = live(env.get("items", []))          # every file a source holds (the Drive booth folder's too)
        problem = ctx.raw_problems.get(name)
        never_ran = problem == "missing"
        err = env.get("error") or (("not run yet" if never_ran else problem) if problem else None)
        row = {
            "source": name, "label": label, "label_es": label_es,
            # ok: true = last run fine · false = last run failed (older data kept) · null = never ran
            "ok": None if never_ran else (bool(env.get("ok")) and not problem),
            "updated": env.get("updated"), "attempted": env.get("attempted") or env.get("updated"),
            "count": len(items),
            "new_7d": sum(1 for i in items if (ts(i.get("first_seen")) or 0) >= week_ago),
            "error": err, "stats": env.get("stats") or {},
            "changes": env.get("changes") if isinstance(env.get("changes"), dict) else None,
            "held": ({k: v for k, v in env["held"].items() if k not in ("ids", "later")}
                     if isinstance(env.get("held"), dict) else None),
        }
        if name in ctx.unreadable:
            old = before.get(name) or {}
            row.update({k: old.get(k) for k in ("updated", "attempted", "count", "new_7d", "stats") if k in old})
            if name in ctx.missing_failed:
                err = (f"data/raw/{name}.json went missing and this source's update since did not work "
                       f"({ctx.missing_failed[name][:120]}) — the site keeps the last build's items until one works "
                       "(or restore the file from git)")
            elif name in ctx.raw_missing:
                err = (f"data/raw/{name}.json is missing — the site keeps the last build's items until an update of "
                       "this source works (or restore the file from git)")
            else:   # (the line common.unreadable_message gives the run summary too)
                err = unreadable_message(name, problem.split(": ", 1)[-1])
            row.update({"ok": False, "stats": row["stats"] or {}, "changes": None, "held": None, "error": err[:300]})
        # items of this source the build left out (Ctx.note_item): the row's notes (shown on /status/)
        left_out = getattr(ctx, "item_notes", {}).get(name)
        if left_out and name not in ctx.unreadable:
            warns = row["stats"].get("warnings") if isinstance(row["stats"], dict) else None
            row["stats"] = {**(row["stats"] if isinstance(row["stats"], dict) else {}),
                            "warnings": [*(warns if isinstance(warns, list) else []), *left_out]}
        # a site file made from this source that its builder could not make (kept_site_file: the last build's is
        # kept): the row is failed with the reason — never "up to date" over a file this build could not make
        built = [msg for f, msg in sorted(getattr(ctx, "site_file_errors", {}).items())
                 if SITE_FILE_SOURCE.get(f) == name]
        if built:
            before_err = row["error"] if row["ok"] is False and row["error"] else None
            row.update({"ok": False, "error": " / ".join([*([before_err] if before_err else []), *built])[:300]})
        sources.append(row)
    tr = translator.summary() if translator else {}
    n_tr = tr.get("translated", 0)
    try:
        qdays = quote_days(ctx)
    except Exception as e:  # a status detail never breaks the build
        log.warning("quote_days could not be built (%s: %s)", type(e).__name__, e)
        qdays = None
    try:
        cwatch = covers_watch(ctx)
    except Exception as e:  # a status detail never breaks the build
        log.warning("covers_watch could not be built (%s: %s)", type(e).__name__, e)
        cwatch = None
    return {
        "generated": now_iso(), "updated": now_iso(), "fixture": False,
        "sources": sources,
        # Bulletin posts whose `publish` day is still to come (build_announcements): soonest first, for the
        # Actions run summary ("Scheduled bulletin posts") — they are not on the site yet.
        "scheduled": sorted(ctx.scheduled, key=lambda s: (s["publish"], s["title"], s["file"]))[:SCHEDULED_MAX],
        # When each of the last 7 mornings' daily quotes came in, against the goal (quote_days → /status/).
        "quote_days": qdays,
        # When the last full daily update ran (→ /build.json `full` → the Morning check).
        "full_update": full_update(sources),
        # When a build first saw config site.morning_alarm on (None: off) — the missed-mornings issue counts only
        # the mornings after it (scripts/ops/run_summary.py → report_issues.py mornings).
        "morning_alarm_since": morning_alarm_since(ctx, previous),
        # Each recent magazine issue: is its front cover in the Drive covers archive, and does the site show it?
        # (covers_watch → scripts/ops/run_summary.py health `covers` → report_issues.py covers, the GitHub issue "A
        # magazine cover is missing"; null when it cannot be judged)
        "covers_watch": cwatch,
        "crawl": crawl_summary(ctx),
        "translations": {"cached": tr.get("cached", 0), "engine": T.ENGINE_VERSION,
                         "model_enabled": translation_enabled, "translated_this_run": n_tr,
                         "from_cache": tr.get("cache_hits", 0), "pending": i18n.pending,
                         "rejected_by_guard": tr.get("rejected", 0),
                         "seconds": round(tr_seconds, 1), "model_seconds": tr.get("model_seconds", 0),
                         "texts_per_second": round(n_tr / tr_seconds, 1) if n_tr and tr_seconds else None,
                         "glossary_entries": (len(translator.glossary.keep) + len(translator.glossary.terms))
                         if translator else 0,
                         # what kept translation from working fully (an unreadable cache.json moved aside, a model
                         # not installed — translate.Translator.problems): plain English, shown on /status/
                         "problems": list(getattr(translator, "problems", None) or []),
                         # entries of glossary.yml / overrides.yml left out, in the wrong form (Translator.file_notes):
                         # the rest of the file still works — a calm line on /status/ (since round 39)
                         "file_notes": list(getattr(translator, "file_notes", None) or []),
                         # texts the site shows whose translation kept their original text (the guard refused the
                         # model's version, or the model gave it back unchanged) — tried again weekly; each with a
                         # ready overrides.yml line (translate.Translator.kept_original → /status/; since round 39)
                         "kept_original": translator.kept_original() if translator else []},
        "counts": counts,
        "problems": dict(sorted(ctx.raw_problems.items())),
        # Optional outside calendars (config sources.ics_feeds): kept apart from `sources` on purpose —
        # a feed that a site's bot protection blocks is an extra that did not work, not a content source
        # that "stopped updating" (no weekly GitHub issue about it). Shown on /status/ in plain words.
        "feeds": [feed_status(h) for h in ctx.feeds],
        "items": [],
    }


def feed_status(h: dict) -> dict:
    """One feed's health for status.json: state ok | blocked | error | never, the HTTP status of the last
    request, when it last worked, how many events it gave (and how many of them were already on the
    calendar — content/events, a flyer, the committee's own events — shown once), and `notes`: what the
    feed says that a content/events file does not (another date or time, a venue now known), for the
    chair to check (merge_feed_duplicates → the Actions run summary). `paused` = config's reason for a feed marked
    `paused:` (None when not paused) — kept also once the feed works again, so the run summary can say to delete
    the line."""
    keys = ("key", "url", "label", "label_es", "category", "group", "state", "paused", "http_status", "error",
            "last_success", "last_attempt", "checked_this_run", "from_copy", "events_count", "duplicates")
    out = {k: h.get(k) for k in keys}
    out["notes"] = [str(n) for n in (h.get("notes") or [])]
    return out


# =========================================================================== reminders
# Dated facts the committee writes by hand run out quietly (a month without tips, an orientation panel that ended,
# last year's skip dates): status.json `reminders` → the Actions run summary ("Reminders") a while before they do.
# English, for whoever keeps the site's settings; nothing on the pages. (The Tracker's service panels need none:
# expenses-core.js servicePanels works them out by rule, and config/expenses.yml `panels` only override.)
CARRY_AHEAD_MONTHS = 12        # /monthly/ shows this month and the next 12 (eleventy/filters/monthly.js WINDOW)
PANEL_MONTHS = 24              # a service panel lasts two years (config/orientation.yml panel.starts)
SKIP_DATES_REMINDER_DAYS = 90  # config/site.yml recurring_events: the last skip date is within …
EVENTS_UNTIL_REMINDER_DAYS = 90  # config/site.yml events_until (the last day our monthly dates are listed) is within …
ASSEMBLY_REMINDER_DAYS = 60    # content/events: the last NETA 65 assembly is within …


def _a_day(v: Any) -> date | None:
    """A day from a settings file: a YAML date or datetime, or "2027-01-01" (also "2027-01-01T09:00…")."""
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    m = re.match(r"\s*(\d{4}-\d{2}-\d{2})", str(v or ""))
    try:
        return date.fromisoformat(m.group(1)) if m else None
    except ValueError:
        return None


def _month_plus(ym: str, n: int) -> str:
    y, m = map(int, ym.split("-"))
    m += n
    return f"{y + (m - 1) // 12:04d}-{(m - 1) % 12 + 1:02d}"


def _yaml_file(path: Path) -> Any:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _reminder(rid: str, file: str, message: str, due: str) -> dict:
    return {"id": rid, "file": file, "message": message, "due": due}


def _carry_reminders(ctx: Ctx, root: Path, today: date) -> list[dict]:
    doc = _yaml_file(root / "config" / "carry.yml")
    tips = doc.get("tips") if isinstance(doc, dict) and isinstance(doc.get("tips"), dict) else {}
    months = sorted(str(k) for k, v in tips.items() if re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", str(k)) and v)
    this = f"{today.year:04d}-{today.month:02d}"
    last = months[-1] if months else None
    if last and last >= _month_plus(this, CARRY_AHEAD_MONTHS):
        return []
    said = f"has monthly tips only through {last}" if last else "has no monthly tips"
    return [_reminder("carry-tips", "config/carry.yml",
                      f"config/carry.yml {said}; the /monthly/ pages look {CARRY_AHEAD_MONTHS} months ahead — add tips "
                      f"for the next months.", _month_plus(last, 1) if last else this)]


def _orientation_reminders(ctx: Ctx, root: Path, today: date) -> list[dict]:
    doc = _yaml_file(root / "config" / "orientation.yml")
    panel = doc.get("panel") if isinstance(doc, dict) and isinstance(doc.get("panel"), dict) else None
    if not panel:
        return []
    starts = clean_text(panel.get("starts"))
    end = _a_day(panel.get("ends"))
    m = re.match(r"(\d{4})-(\d{1,2})", starts)
    if end is None and m and 1 <= int(m.group(2)) <= 12:
        end = date.fromisoformat(_month_plus(f"{m.group(1)}-{int(m.group(2)):02d}", PANEL_MONTHS) + "-01") - timedelta(days=1)
    if end is None or end >= today:
        return []
    return [_reminder("orientation-panel", "config/orientation.yml",
                      f"config/orientation.yml still names Panel {clean_text(panel.get('number')) or '?'} (from "
                      f"{starts or '?'}), which ended {end.isoformat()} — update the panel.", end.isoformat())]


def _skip_dates_reminders(ctx: Ctx, root: Path, today: date) -> list[dict]:
    out = []
    events = ctx.cfg.get("recurring_events")
    for e in events if isinstance(events, list) else []:
        if not isinstance(e, dict):
            continue
        raw = e.get("skip_dates")
        days = [d for d in (_a_day(x) for x in (raw if isinstance(raw, list) else [raw])) if d]
        if not days:
            continue
        last = max(days)
        if (last - today).days > SKIP_DATES_REMINDER_DAYS:
            continue
        key = clean_text(e.get("key")) or clean_text(e.get("title")) or "?"
        out.append(_reminder(f"skip-dates:{key}", "config/site.yml",
                             f"config/site.yml recurring_events: the last skip date of “{key}” is {last.isoformat()} "
                             f"— add next year's skip dates for {key}.", last.isoformat()))
    return out


def _events_until_reminders(ctx: Ctx, root: Path, today: date) -> list[dict]:
    """config/site.yml `events_until` (the last day the Events page and the calendar files list the committee meeting
    and each monthly event — "2028-12-31", the end of Panel 77) is within EVENTS_UNTIL_REMINDER_DAYS (90) days, or
    past: the lists then keep only this month and the 12 after it (meeting.window_months), so the next panel's last
    day — two years later (PANEL_MONTHS) — is due. Nothing without the setting, or with one that is not a date (that
    one is a problem of its own: meeting.window_notes → problems.recurring_events)."""
    ymd = events_until(ctx.cfg)[0]
    if not ymd or (date.fromisoformat(ymd) - today).days > EVENTS_UNTIL_REMINDER_DAYS:
        return []
    nxt = _month_plus(ymd[:7], PANEL_MONTHS)
    last = (date.fromisoformat(_month_plus(nxt, 1) + "-01") - timedelta(days=1)).isoformat()
    return [_reminder("events-until", "config/site.yml",
                      f"config/site.yml events_until is {ymd} — the Events page and the calendar files list our "
                      f"monthly dates through that month, then only 12 months ahead: set the next panel's last day "
                      f"(events_until: \"{last}\").", ymd)]


def _assembly_reminders(ctx: Ctx, root: Path, today: date) -> list[dict]:
    from .announcements import content_files, event_cancelled, read_front_matter
    days = []
    for p in content_files(root / "content" / "events"):
        try:
            fm, _body = read_front_matter(p)
        except Exception:    # a file with a mistake: announcements.py lists it on /status/
            continue
        if event_cancelled(fm):     # (since round 37) a cancelled assembly is no assembly to come
            continue
        tags = fm.get("tags")
        words = " ".join(str(fm.get(k) or "") for k in ("title", "title_es", "kind", "type", "tipo")) + " " + \
            " ".join(str(t) for t in (tags if isinstance(tags, list) else [tags or ""]))
        d = _a_day(fm.get("start"))
        if d and re.search(r"(?i)assembl|asamblea", words):
            days.append(d)
    if not days or (max(days) - today).days > ASSEMBLY_REMINDER_DAYS:
        return []
    last = max(days)
    return [_reminder("neta65-assemblies", "content/events/",
                      f"content/events: the last NETA 65 assembly listed is on {last.isoformat()} — add the next NETA 65 "
                      f"assemblies.", last.isoformat())]


def _speaker_reminders(ctx: Ctx, root: Path, today: date) -> list[dict]:
    """A guest speaker of the next SPEAKER_CONFIRM_DAYS days (config/site.yml `meeting: speakers:`) who is not
    `confirmed: true` yet — for the chair only: the site shows every speaker and never says which are confirmed."""
    mt = ctx.cfg.get("meeting") if isinstance(ctx.cfg.get("meeting"), dict) else {}
    speakers, _notes = meeting_speakers(mt)          # (the notes are problems.meeting's: build_events)
    return [_reminder(f"speaker:{ymd}", "config/site.yml",
                      f"config/site.yml meeting: the guest speaker for {ymd} ({sp['name']}) is not confirmed yet — once "
                      f"they say yes, set confirmed: true (or change the speaker).", ymd)
            for ymd, sp in speakers.items()
            if not sp["confirmed"] and 0 <= (date.fromisoformat(ymd) - today).days <= SPEAKER_CONFIRM_DAYS]


def _price_change_reminders(ctx: Ctx, root: Path, today: date) -> list[dict]:
    """A finished price_changes block — not while an order form or a catalog with the prices of before it is still
    listed (data/site/pdfs.json extra.old_prices_on, as the last build wrote it): /shop/ marks those by that block."""
    changes, _problems = PC.specs(ctx.cfg)          # (the problems are reported by price_change_specs)
    try:
        listed = json.loads((root / "data" / "site" / "pdfs.json").read_text(encoding="utf-8")).get("items") or []
    except (OSError, ValueError):
        listed = []
    old = {(i.get("extra") or {}).get("old_prices_on") for i in listed if isinstance(i, dict)}
    return [_reminder(f"price-change:{c['key']}", "config/site.yml",
                      f"config/site.yml: the price_changes block for {c['key']} can be removed — its notice ended "
                      f"{c['notice_until'].isoformat()} (keep it until the stores show the new prices).",
                      c["notice_until"].isoformat())
            for c in changes if c["notice_until"] < today and c["effective"].isoformat() not in old]


REMINDER_CHECKS = (_carry_reminders, _orientation_reminders, _skip_dates_reminders, _events_until_reminders,
                   _assembly_reminders, _price_change_reminders, _speaker_reminders)


def reminders(ctx: Ctx, root: Path | None = None) -> list[dict]:
    """status.json `reminders`: [{id, file, message, due}] for the dated facts that run out soon (or did), checked
    against the site's calendar day (Central); [] when nothing is due. Each check reads its own file and never
    stops the build — a file that cannot be read is simply not checked this run."""
    root = root or ROOT
    out: list[dict] = []
    for check in REMINDER_CHECKS:
        try:
            out += check(ctx, root, ctx.today_local)
        except Exception as e:  # noqa: BLE001 — a reminder never breaks the build
            log.warning("reminder %s skipped: %s: %s", check.__name__, type(e).__name__, e)
    return out


# =========================================================================== main
SITE_FILES = ("videos", "episodes", "instagram", "articles", "pdfs", "drive", "editorial", "weekly_open",
              "announcements", "events")
SINGLE_SOURCE = {"videos": "youtube", "episodes": "podcasts", "instagram": "instagram", "articles": "articles",
                 "pdfs": "pdfs", "drive": "drive", "editorial": "editorial", "weekly_open": "weekly_open"}


def clean_private(it: dict) -> dict:
    for k in [k for k in it if k.startswith("_") or k in DROP_KEYS]:
        it.pop(k, None)
    return it


# ---------------------------------------------------------------------------- a site file whose builder failed
# The site files made by a builder of their own (the store, the Grapevine meetings, the story phone lines, the daily
# quote, the booth display, the writers archive) never stop the build when their builder fails (a bug, raw data in
# a form it does not expect): the LAST build's file is kept — an empty one only when there is no usable last file —
# and the failure is said, never hidden: its source's row on /status/ is failed with the reason (build_status, the
# booth display's under the Drive), status.json `problems.site_files` names it, and the Actions run summary shows the
# row as a PROBLEM with a yellow warning. A kept quote.json keeps its days, so the Morning check still sees that
# today's quote is not there. (Review N2-3: each wrote an empty file while /status/ said OK.)
SITE_FILE_SOURCE = {"shop": "shop", "meetings": "meetings", "audio_project": "audio_project", "quote": "quote",
                    "booth": "drive", "writers_archive": "writers_archive", "area_emails": "area_emails",
                    "group_emails": "group_emails"}


def _site_file_count(name: str, doc: dict) -> int:
    """How much a site file of SITE_FILE_SOURCE holds — the build's own counts (status.json `counts`); raises when
    the file is not in the form the rest of the build reads."""
    if name == "shop":
        return shop_count(doc)
    if name == "audio_project":
        return sum(1 for p in AUDIO_FIELDS if doc.get(p))
    if name == "writers_archive":
        _ = (doc["counts"]["neta65"]["all"], doc["counts"]["texas"]["all"])     # (writers_archive_status reads them)
    items = doc["items"]
    if not isinstance(items, list):
        raise TypeError("items is not a list")
    return len(items)


def kept_site_file(ctx: Ctx, name: str, error: Exception, prev: Any, empty: dict) -> tuple[dict, bool]:
    """data/site/<name>.json when its builder raised `error` → (the doc to write, kept): the last build's file
    (`prev`, as read) when it holds something — never a fixture's —, else `empty`. Either way the failure is noted
    in ctx.site_file_errors (→ /status/, status.json problems.site_files, the run summary)."""
    why = f"{type(error).__name__}: {error}"[:160]
    usable = False
    if isinstance(prev, dict) and prev.get("fixture") is not True:
        try:
            usable = _site_file_count(name, prev) > 0
        except Exception:  # noqa: BLE001 — a last file in another form is not used
            usable = False
    if usable:
        log.error("%s.json could not be built (%s) — the last build's is kept", name, why)
        ctx.site_file_errors[name] = f"data/site/{name}.json could not be built ({why}) — the last build's is kept"
        return prev, True
    log.error("%s.json could not be built (%s) — writing an empty one (no last build's file to keep)", name, why)
    ctx.site_file_errors[name] = (f"data/site/{name}.json could not be built ({why}) — it is empty until a build "
                                  "works (there was no last build's file to keep)")
    return empty, False


# ---------------------------------------------------------------------------- a raw file that cannot be read
# A raw file that exists but cannot be read (a bad hand edit, a broken merge — Ctx.unreadable) must not deploy
# an empty section: every site file made from it keeps what the last build wrote (data/site, read before it is
# written again), and its /status/ row says why (build_status). Nothing rebuilds such a file: its module is not run
# (run_all; common.load_raw raises UnreadableRaw), so this lasts until a person restores the file from git. A raw
# file that is missing while the last build had items from it (Ctx.raw_missing) is kept the same way, until an
# update of the source works (a failed one that writes the file with nothing in it: Ctx.missing_failed). The whole
# file is kept when it comes from such a source alone:
WHOLE_FILE_SOURCES: dict[str, tuple[str, ...]] = {
    **{name: (src,) for name, src in SINGLE_SOURCE.items()},
    "shop": ("shop",), "meetings": ("meetings",), "audio_project": ("audio_project",), "quote": ("quote",),
    "booth": ("drive",), "spotlight": ("articles",), "writers_archive": ("writers_archive", "articles"),
    "area_emails": ("area_emails",), "group_emails": ("group_emails",),
}
# …and these mix several sources: only that source's items of the last build are put back.
MIXED_FILES = ("announcements", "events", "whatsnew")
# event ids → the raw source they come from (the committee meetings, the recurring series and the .ics feeds are
# made from the settings on every build)
_EVENT_SOURCES = (("ev:flyer:", "drive"), ("ev:gvcal:", "events_external"), ("ev:lvcal:", "events_external"),
                  ("ev:manual:", "manual_events"))


def site_source(it: dict) -> str | None:
    """The raw source a site item was made from (None: made from the settings)."""
    if it.get("kind") == "event":
        iid = str(it.get("id") or "")
        return next((src for prefix, src in _EVENT_SOURCES if iid.startswith(prefix)), None)
    return raw_source(it)


def carry_unreadable(ctx: Ctx, name: str, doc: dict, prev: Any) -> dict:
    """data/site/<name>.json for this build when a raw file it is made from could not be read: the last build's
    file (`prev`) as it was — or, for a file of several sources, the new one plus that source's items of the last
    one (in the file's own order; a bulletin post past its `expires` day stays out). Unchanged otherwise, and when
    there is no usable last file (then the section is as empty as the source)."""
    lost = ctx.unreadable
    if not lost or not isinstance(prev, dict) or not isinstance(prev.get("items", []), list):
        return doc
    whole = set(WHOLE_FILE_SOURCES.get(name, ())) & lost
    if whole:
        log.error("%s.json: kept from the last build — data/raw/%s.json could not be read (or is missing)", name,
                  ".json, data/raw/".join(sorted(whole)))
        return prev
    if name not in MIXED_FILES:
        return doc
    # (events.json: its cancelled events too — since round 37 its `cancelled` list, split_cancelled — so an event
    # cancelled in this build never comes back among the events from the last one, and the last one's cancelled
    # events of the unreadable source stay cancelled)
    have = {i.get("id") for key in ("items", "cancelled") for i in doc.get(key) or [] if isinstance(i, dict)}
    olds = [*(prev.get("items") or []), *((prev.get("cancelled") or []) if name == "events" else [])]
    back = [i for i in olds if isinstance(i, dict) and i.get("id") not in have and site_source(i) in lost]
    if name == "announcements":
        today = ctx.today_local.isoformat()
        back = [i for i in back if not (str((i.get("extra") or {}).get("expires") or "9999")[:10] < today)]
    if not back:
        return doc
    log.error("%s.json: %d item(s) of the last build kept — data/raw/%s.json could not be read (or is missing)", name,
              len(back), ".json, data/raw/".join(sorted({site_source(i) for i in back})))
    items = [*doc.get("items", []), *back]
    if name == "events":
        items, cancelled = split_cancelled(order_events(ctx, [*items, *(doc.get("cancelled") or [])]))
        return {**doc, "items": items, "cancelled": cancelled}
    elif name == "announcements":
        items.sort(key=bulletin_order)
    else:   # whatsnew: newest first, at most WHATSNEW_MAX
        items = sorted(items, key=lambda i: (-(ts(i.get("wn_date")) or 0.0), str(i.get("id"))))[:WHATSNEW_MAX]
    return {**doc, "items": items}


# ---------------------------------------------------------------------------- content-based stamps
def stamped(prev: Any, doc: dict, now: str) -> dict:
    """`doc` with its `updated` set: the last build's (`prev`, that file as read) when nothing else in it changed,
    else `now`. A build that changed nothing in a file writes it again byte for byte, so the data commit does not
    show five files whose only change is the time (announcements, events, whatsnew, spotlight, writers_archive —
    and shop, meetings, audio_project, quote before their source first worked). Nothing reads these stamps as
    "when the update ran": the freshness lines use status.json `generated` or a source's own `updated` (the last
    time it was read), the Morning check build.json `day` and the quotes' days."""
    if isinstance(prev, dict) and isinstance(prev.get("updated"), str) and prev["updated"]:
        if {k: v for k, v in prev.items() if k != "updated"} == as_json({k: v for k, v in doc.items() if k != "updated"}):
            return {**doc, "updated": prev["updated"]}
    return {**doc, "updated": now}


# ---------------------------------------------------------------------------- translation-cache pruning
# Pruning drops the cache entries this build did not use. It needs a complete build with nothing left to translate
# (i18n.pending 0) — and a build that asked for every text the site has: not while a raw file cannot be read (its
# source's texts are not asked for: the site keeps the last build's items, carry_unreadable) nor while glossary.yml
# or overrides.yml cannot be read (the cache is used as it is). A settings note (status.json `problems` meeting /
# recurring_events / ics_feeds / price_changes / content_events: one entry skipped or corrected) leaves out a few
# texts at most — they are translated again once it is fixed — so it no longer stops the pruning: while one stayed
# open the cache grew without end.
def prune_blockers(ctx: Ctx, translator: Any) -> list[str]:
    """Why the translation cache must not be pruned after this build ([] = it may be)."""
    out = [f"data/raw/{n}.json " + ("holds nothing since it went missing" if n in ctx.missing_failed
                                    else "is missing" if n in ctx.raw_missing else "could not be read")
           for n in sorted(ctx.unreadable)]
    if getattr(translator, "file_errors", None):
        out.append("data/translations/" + " / ".join(f"{n}.yml" for n in sorted(translator.file_errors))
                   + " could not be read")
    # a site file with texts to translate that its builder could not make (kept_site_file): its texts were not asked
    # for this build, and the kept file still shows their translations
    out += [f"data/site/{n}.json could not be built" for n in sorted(getattr(ctx, "site_file_errors", {}))
            if n in ("shop", "writers_archive")]
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m scripts.sync.build_data", description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=str(SITE_DIR), help="output folder (default data/site)")
    ap.add_argument("--no-translate", action="store_true",
                    help="do not run the translation model (cached translations are still used)")
    ap.add_argument("--translate-minutes", type=float,
                    default=float(os.environ.get("GV_TRANSLATE_MINUTES") or 40),
                    help="time budget for NEW translations; the rest is done on the next run (default 40)")
    ap.add_argument("--offline", action="store_true", help="no network (skip .ics feeds; use last copy)")
    ap.add_argument("--no-prune", action="store_true", help="keep unused translation-cache entries")
    ap.add_argument("--keep-full-update", action="store_true",
                    help="keep status.json full_update from the last build (run_all's quick and morning runs: only a "
                         "full update moves it — see kept_full_update)")
    a = ap.parse_args(argv)
    t0 = time.monotonic()
    out_dir = Path(a.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    ctx = Ctx(offline=a.offline)
    ctx.load_raw(read_json(out_dir / "status.json"))     # (the last build's rows: a missing raw file keeps its items)
    translator = T.Translator(budget_seconds=max(a.translate_minutes, 0.1) * 60, use_model=not a.no_translate)
    T._DEFAULT = translator          # committee_meetings() etc. share the same cache
    if translator.file_errors:      # a YAML typo in glossary.yml / overrides.yml: the cache is kept as is
        # (status.json problems.translations → a Settings problem in the run summary; while a file is broken the
        # cache is also not pruned — prune_blockers)
        ctx.raw_problems["translations"] = " / ".join(
            f"data/translations/{n}.yml could not be read ({e}) — new texts stay untranslated until it is fixed"
            for n, e in translator.file_errors.items())[:2000]
    if getattr(translator, "file_notes", None):     # entries of those files in the wrong form: left out (the rest
        # works) — a Settings problem too, and a line on /status/ (status.json translations.file_notes)
        ctx.raw_problems["translations"] = " / ".join(
            [p for p in (ctx.raw_problems.get("translations"), *translator.file_notes) if p])[:2000]
    i18n = I18n(translator)
    # The last build's files, read before any of them is written again: a file whose content did not change keeps
    # its `updated` (stamped), a source whose raw file cannot be read keeps what they had (carry_unreadable), and so
    # does a site file whose builder fails (kept_site_file).
    last = {n: read_json(out_dir / f"{n}.json") for n in (*SITE_FILES, "whatsnew", "spotlight", "writers_archive",
                                                          "shop", "meetings", "audio_project", "quote", "booth",
                                                          "area_emails", "group_emails", "status")}
    completed = False
    try:
        cols: dict[str, list[dict]] = {
            "videos": simple(ctx, "youtube", ("video",)),
            "episodes": sort_episodes(simple(ctx, "podcasts", ("episode",)), ctx.cfg),
            "instagram": simple(ctx, "instagram", ("post",)),
            "articles": simple(ctx, "articles", ("article",)),
            # official AA sources only (config library.official_hosts) — see pdf_curate.py
            "pdfs": PDF.official_only(simple(ctx, "pdfs", ("pdf",)), PDF.official_hosts(ctx.cfg)),
            "drive": simple(ctx, "drive", exclude=("announcement",), skip=closed_form),
            "editorial": simple(ctx, "editorial"),
            "weekly_open": weekly_open_items(ctx),
            "announcements": build_announcements(ctx),
            # (an event made from a flyer or an outside calendar with its readable address, pinned from the last
            # events.json: pin_event_slugs)
            "events": pin_event_slugs(ctx, build_events(ctx), read_json(out_dir / "events.json")),
        }
        enrich_articles(ctx, cols["articles"])
        meta, meta_wanted = build_meta(ctx, i18n)
        # (a builder that fails never breaks the build: the last build's file is kept, and /status/ says so —
        # kept_site_file)
        shop_kept = False
        try:
            shop, shop_wanted = build_shop(ctx, i18n)
        except Exception as e:  # the store data never breaks the build
            (shop, shop_kept), shop_wanted = kept_site_file(ctx, "shop", e, last.get("shop"), empty_shop()), []
        try:   # Grapevine meetings (scripts/sync/meetings.py → build_site): proper names, nothing to translate
            meetings = MTG.build_site(ctx.raw.get("meetings") or {}, ctx.cfg)
        except Exception as e:  # never breaks the build
            meetings, _ = kept_site_file(ctx, "meetings", e, last.get("meetings"), MTG.empty_site())
        try:   # record-your-story phone lines (scripts/sync/audio_project.py): nothing to translate
            audio = build_audio_project(ctx)
        except Exception as e:  # never breaks the build
            audio, _ = kept_site_file(ctx, "audio_project", e, last.get("audio_project"), empty_audio_project())
        try:   # the Grapevine / La Viña daily quote (scripts/sync/quote.py): shown as published, never translated
            quote = QUOTE.build_site(ctx.raw.get("quote") or {})
        except Exception as e:  # never breaks the build (a kept quote keeps its days: not today's for the Morning check)
            quote, _ = kept_site_file(ctx, "quote", e, last.get("quote"), QUOTE.empty_site())
        try:   # the Area's e-mails (scripts/sync/area_emails.py): the Area's own subjects, never translated
            emails = build_area_emails(ctx)
        except Exception as e:  # never breaks the build
            emails, _ = kept_site_file(ctx, "area_emails", e, last.get("area_emails"), empty_area_emails())
        try:   # the committee's own e-mails (scripts/sync/group_emails.py: its Google Group), never translated
            group_emails = build_group_emails(ctx)
        except Exception as e:  # never breaks the build
            group_emails, _ = kept_site_file(ctx, "group_emails", e, last.get("group_emails"), empty_group_emails())
        try:   # the booth display's Drive files (in booth.json alone — Ctx.items leaves them out): nothing to translate
            # (the last booth.json: an unchanged file keeps its stamp)
            booth = build_booth(ctx, last.get("booth") if isinstance(last.get("booth"), dict) else {})
        except Exception as e:  # never breaks the build
            booth, _ = kept_site_file(ctx, "booth", e, last.get("booth"), empty_booth())
        # (since round 51 the Area's e-mails too: the rows /bulletin/ lists — the last build's when their builder failed,
        # none while their raw file cannot be read: then carry_unreadable keeps the last whatsnew.json's e-mail entries)
        # (since round 64 the committee's own e-mails, group_emails.json's rows, the same way)
        mail_rows, group_rows = (d["items"] if isinstance(d, dict) and isinstance(d.get("items"), list) else None
                                 for d in (emails, group_emails))
        wn_plan = plan_whatsnew(ctx, cols, mail_rows, group_rows)
        spot_items, spot_counts = plan_spotlight(ctx, cols["articles"])
        try:   # the Texas writers archive: only to plan its translations here (built again below)
            archive = plan_writers_archive(ctx, cols["articles"])
        except Exception as e:  # never breaks the build
            log.error("writers archive could not be planned (%s: %s)", type(e).__name__, e)
            archive = []
        # What's New and the spotlight (home page) are translated first, the writers archive last
        plan_translations(ctx, cols, {id(it) for _, it in wn_plan} | {id(it) for it in spot_items}, i18n, archive)
        # (a What's New photo group's album name is the committee's own: finish_group, never translated; the subject of
        # an e-mail, the Area's or the committee's, neither — email_news wrote both languages, and it is in no `cols` list)
        log.info("translation: %d texts needed (model %s, budget %.0f min)", len(i18n.jobs),
                 "off" if a.no_translate else "on", a.translate_minutes)
        i18n.run()

        for name, items in cols.items():
            kept = []
            for it in items:
                try:
                    i18n.apply(it)
                    it["is_new"] = ctx.is_new(it, raw_source(it))
                    kept.append(it)
                except Exception as e:
                    log.warning("skipped %s: %s: %s", it.get("id"), type(e).__name__, e)
            cols[name] = kept
        # The Documents page's official documents: each once (same file / superseded / language editions → one entry);
        # What's New follows (an entry of a merged document points at the entry that took it over). Since round 50 the
        # price sheets older than the newest announced price change carry extra.old_prices (rule e: the settings'
        # price_changes, checked — their problems are reported by price_change_specs —, on the build's own day).
        cols["pdfs"], pdf_swaps = PDF.curate(cols["pdfs"], price_changes=PC.specs(ctx.cfg)[0],
                                             today=ctx.today_local.isoformat())
        wn_plan = PDF.remap_plan(wn_plan, pdf_swaps)
        finish_meta(meta, meta_wanted, i18n)
        if not shop_kept:       # (a kept shop.json is the last build's, already finished)
            finish_shop(shop, shop_wanted, i18n)
        for _, it in wn_plan:
            if "_album" in it:
                finish_group(ctx, it, i18n)
                it["is_new"] = True
        whatsnew = materialize_whatsnew([(wn, it) for wn, it in wn_plan])
        for it in whatsnew:
            it.setdefault("is_new", ctx.is_new(it, raw_source(it)))

        now = now_iso()

        def write(name: str, doc: dict, own_stamp: bool = True) -> dict:
            """Write data/site/<name>.json → what was written. own_stamp=False: the doc has no time of its own
            (its `updated` is this build's) → content-based (stamped)."""
            doc = carry_unreadable(ctx, name, doc, last.get(name))
            if not own_stamp and doc is not last.get(name):
                doc = stamped(last.get(name), doc, now)
            write_json(out_dir / f"{name}.json", doc)
            return doc

        counts: dict[str, int] = {}
        docs: dict[str, dict] = {}
        for name in SITE_FILES:
            src = SINGLE_SOURCE.get(name)
            updated = (ctx.raw.get(src) or {}).get("updated") if src else None
            doc = {"updated": updated or now, "fixture": False}
            doc.update(meta.get(name) or {})
            doc["items"] = [clean_private(i) for i in cols[name]]
            if name == "events":
                # (since round 37) the cancelled events in a list of their own, after the translations and the keep
                # rules (split_cancelled): no page lists them; their notice pages and the calendar feeds read them
                doc["items"], doc["cancelled"] = split_cancelled(doc["items"])
            docs[name] = write(name, doc, own_stamp=bool(updated))
            counts[name] = len(docs[name].get("items") or [])
        wn_doc = write("whatsnew", {"updated": now, "fixture": False, "items": [clean_private(i) for i in whatsnew]},
                       own_stamp=False)
        counts.update({"whatsnew": len(wn_doc.get("items") or []), "shop": 0})       # (shop: counted below)
        spot_items, spot_counts = plan_spotlight(ctx, cols["articles"])     # again: translated + kept items
        spotlight = write("spotlight", build_spotlight(ctx, spot_items, spot_counts, now), own_stamp=False)
        try:   # again too: the captured stories now carry their translations
            writers = build_writers_archive(ctx, plan_writers_archive(ctx, cols["articles"]), i18n, now)
        except Exception as e:  # never breaks the build
            writers, _ = kept_site_file(ctx, "writers_archive", e, last.get("writers_archive"),
                                        empty_writers_archive(now))
        writers = write("writers_archive", writers, own_stamp=False)
        counts["writers_archive"] = len(writers.get("items") or [])
        shop = write("shop", {**shop, "updated": shop.get("updated") or now}, own_stamp=bool(shop.get("updated")))
        counts["shop"] = shop_count(shop)
        meetings = write("meetings", {**meetings, "updated": meetings.get("updated") or now},
                         own_stamp=bool(meetings.get("updated")))
        counts["meetings"] = len(meetings.get("items") or [])
        audio = write("audio_project", {**audio, "updated": audio.get("updated") or now},
                      own_stamp=bool(audio.get("updated")))
        counts["audio_project"] = sum(1 for p in AUDIO_FIELDS if audio.get(p))
        quote = write("quote", {**quote, "updated": quote.get("updated") or now}, own_stamp=bool(quote.get("updated")))
        counts["quote"] = len(quote.get("items") or [])
        emails = write("area_emails", {**emails, "updated": emails.get("updated") or now},
                       own_stamp=bool(emails.get("updated")))
        counts["area_emails"] = len(emails.get("items") or [])
        group_emails = write("group_emails", {**group_emails, "updated": group_emails.get("updated") or now},
                             own_stamp=bool(group_emails.get("updated")))
        counts["group_emails"] = len(group_emails.get("items") or [])
        booth = write("booth", booth)       # `updated` = when the booth folder last changed (build_booth)
        counts["booth"] = len(booth.get("items") or [])
        if ctx.item_notes:      # (the run summary's "Items left out"; each source's are its notes on /status/ too)
            ctx.raw_problems["items"] = " / ".join(n for k in sorted(ctx.item_notes) for n in ctx.item_notes[k])[:2000]
        if ctx.site_file_errors:    # (each is also its source's row on /status/: build_status)
            ctx.raw_problems["site_files"] = " / ".join(ctx.site_file_errors[n]
                                                        for n in sorted(ctx.site_file_errors))[:2000]
        # translation problems (an unreadable cache.json moved aside, a model not installed): a Settings problem
        # in the run summary too, next to a glossary / overrides typo
        if translator.problems:
            ctx.raw_problems["translations"] = " / ".join(
                [p for p in (ctx.raw_problems.get("translations"), *translator.problems) if p])[:2000]
        status = build_status(ctx, translator, i18n, counts, translator.use_model, i18n.seconds,
                              previous=last.get("status"))
        library = docs["pdfs"].get("items") or []
        for s in status["sources"]:     # the document library's count: official documents, each once (pdf_curate.py)
            if s["source"] == "pdfs" and "pdfs" not in ctx.unreadable:
                s["count"] = counts["pdfs"]
                s["new_7d"] = sum(1 for i in library if (ts(i.get("first_seen")) or 0) >= ctx.now_ts - 7 * 86400)
        # the Status page's library panel counts the same curated entries (not the files before merging)
        status["crawl"]["pdfs"] = counts["pdfs"]
        status["crawl"]["pdfs_with_thumbs"] = sum(1 for i in library if (i.get("extra") or {}).get("thumb"))
        status["spotlight"] = {"today": spotlight["today"], "home_days": spotlight["home_days"],
                               "list_days": spotlight["list_days"], "counts": spotlight["counts"],
                               "items": len(spotlight["items"])}
        status["writers_archive"] = writers_archive_status(writers)
        status["reminders"] = reminders(ctx)
        if a.keep_full_update:
            status["full_update"] = kept_full_update(out_dir / "status.json", status["full_update"])
        write_json(out_dir / "status.json", status)
        completed = True
    finally:
        # Always keep the translations done this run (they took minutes of model time), even when a
        # later step failed. Prune unused entries only after a complete build that asked for every text
        # (prune_blockers — a settings note no longer stops it).
        blockers = prune_blockers(ctx, translator)
        prune = completed and not a.no_prune and not a.no_translate and i18n.pending == 0 and not blockers
        if blockers and completed and not a.no_prune:
            log.info("translation cache not pruned: %s", "; ".join(blockers))
        try:
            translator.save(prune_unused=prune)
        except Exception as e:
            if completed:
                raise
            log.error("could not save the translation cache: %s: %s", type(e).__name__, e)
    log.info("wrote %s -> %s", counts, out_dir)
    log.info("translations: %s", {k: v for k, v in status["translations"].items()})
    log.info("build_data finished in %.1fs", time.monotonic() - t0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
