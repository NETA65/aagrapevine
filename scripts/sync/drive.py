"""Google Drive → data/raw/drive.json  (the committee's upload area).

How the committee uses it (see config/site.yml → drive):

    A65_GV/                              ← drive.root_folder_id ("Anyone with the link")
      2027-2028_Panel77_GVLV/            ← a PANEL folder (name matches "Panel 77")
        reports/   notes/   slides/      ← category folders (English or Spanish names)
        flyers/    workshops/   bulletin/   forms/
        77gsc/                           ← one General Service Conference's documents (its number in the name)
        photos/Spring Assembly/          ← each sub-folder of photos = an album
        booth/Spring Assembly 2027/      ← the booth display (About page); each sub-folder = a collection
      2029-2030_Panel79_GVLV/            ← picked up automatically (panel >= min_panel)
      flyers/ notes/ …                   ← "loose" folders outside a panel: ignored unless
                                           drive.include_loose_folders is true

Every file becomes one Item (docs/DATA_SCHEMA.md, source "drive"):
  kind  photo | video_file | form | slides | document | announcement (a bulletin post)
  category  reports notes slides flyers photos workshops announcements (the bulletin) forms booth gsc other

Naming conventions the committee can use (all optional):
  * gsc/ (round 46 — any name for one General Service Conference: "77gsc", "77 GSC", "77th GSC", "GSC 77", "General
    Service Conference", "77.ª Conferencia de Servicios Generales", "CSG"): its files carry the Conference's number,
    `extra.gsc` = 77 (gsc_number: the number beside the name, else its one year — "GSC 2027" is the 77th —, else none),
    and the Documents page lists them under that Conference's own type, "77th General Service Conference"
    (eleventy/conference.js). Pictures and videos there are Documents-page files too (as in reports/), never an album.
  * A date anywhere in the name sets the item date: "2027-03-14 Spring Assembly.pdf".
  * flyers/: a dated flyer becomes an event ("2027-03-14 Spring Assembly GV booth 9am @ Tyler TX.pdf").
  * bulletin/ (boletín; the older "announcements" / "anuncios" folder names work too): a Google Doc,
    .txt, .md or .docx becomes a post on /bulletin/; the file name is the headline and the
    text is the body. Add "(pinned)" / "(fijado)" to pin it, "(until 2027-02-01)" /
    "(hasta 2027-02-01)" to hide it after that date, and "(from 2027-02-01)" / "(desde 2027-02-01)"
    (also "publish" / "publicar") to keep it off the site until that day (`extra.publish`: build_data
    leaves it out until then and it appears with that morning's update). Only a real date is taken
    out of the headline — "(from the Chair)" or "(until further notice)" stays as written (so does
    a date without its year, "(hasta el 1 de febrero)": the post does not expire). An undated post
    is dated its "(from …)" day. A numbers-only date after a Spanish word ("(hasta 05-11-2026)",
    "(desde …)", "(vence …)", "(publicar …)") is read day first, like a Spanish name's own date.
  * photos/ … covers folders (round 29: photos/AAGrapevine_covers/<YYYY>/GV_2026-11_November.jpg,
    photos/AALavina_covers/<YYYY>/LaVina_2026-06_Noviembre-Diciembre.jpg): the magazines' front covers. Each is
    a photo with `extra.cover` (magazine, year, month or La Viña's bimonthly issue — cover_of), dated by its
    issue (never by Drive's listing), titled and filed in a canonical album ("Grapevine covers 2026") by rule
    in both languages (nothing about a cover is machine-translated). The _index.csv lists next to them are the
    owner's own: never published (.csv files never are), never downloaded, never named.
  * booth/ (also mesa, kiosk / kiosko / kiosco, display / pantalla, stand, exhibit / exhibición): the
    pictures, videos, sound files and short texts of the booth display that plays at our table at
    assemblies (/about/#booth). The name says how each one is shown —
    "[order] [GV|LV|GVLV] [EN|ES|BI] Title (option) (option).ext", e.g.
    "GV EN Welcome to our table (first) (15s).png" or "LV ES Testimonio (0:05-1:45).mp4"; the whole table
    of options is in scripts/sync/booth_names.py, which reads it into `extra.booth`. A sub-folder is a
    collection the player can switch off. A .txt / .md / Google Doc / .docx becomes a message slide whose
    text is fetched like a bulletin post's body (fill_booth_texts). A booth file is ONLY in
    data/site/booth.json: never a bulletin post, a flyer's event, a photo album or a Documents page file.

No API key needed: folders are read from Drive's public "embedded folder view"
(scripts/sync/drive_listing.py). If the GOOGLE_API_KEY secret exists, the Drive API is
used instead for exact dates/sizes (falls back to the HTML view on any error).

Drive is the source of truth: a file deleted/moved out of the tree disappears from the
site — but only when its folder was actually read successfully this run (a network
error or a folder that suddenly isn't public never deletes anything). A folder that suddenly
LOOKS EMPTY although it held files is believed only when the next update finds it empty too
(its id waits in drive.json `empty_folders`; its files show as held on /status/ meanwhile),
and a sudden drop of most files is held back for one run as well (common.save_raw).

Not published = not named: what is left out (loose entries outside the panel folders, older
panels, folders too deep or unreadable, excluded files, a file that could not be read) is only
COUNTED in data/raw/drive.json, status.json AND the run log — all public (the repository and its
Actions logs). An unreadable folder or a failed file is logged by its Drive address (an id) and
the folder above it, so it can still be found.

Run:  python -m scripts.sync.drive [--include-loose] [--root ID] [--dry-run] [--no-api]
"""
from __future__ import annotations

import argparse
import codecs
import html
import io
import json
import re
import time
import unicodedata
import zipfile
from collections import Counter, deque
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Any

from .announcements import markdown_to_text
from .common import (
    HOLD_CONFIRM_HOURS, MONTHS, date_from_text, date_has_day, date_range_from_text, get_logger, load_config, load_raw,
    now_iso, parse_iso, read_capped, run_module, save_raw, site_day, make_item, sort_items, take_date_notes, truncate,
)
# The language of a file's name or a doc's text, with the names of the magazines and of AA left out first (the
# glossary's keep list): "Grapevine & La Viña Pricing Update" is English — "La Viña" alone made it Spanish, and
# its hand-written Spanish title (data/translations/overrides.yml) was never used.
from .translate import detect_language
from .drive_listing import SHORTCUT_MIME, DriveLister, Entry, local_today

SOURCE = "drive"
log = get_logger(SOURCE)

MAX_BODY_CHARS = 12_000        # announcement body cap
MAX_TEXT_DOWNLOAD = 3_000_000  # bytes — announcement source files (.txt/.md/.docx): the download stops here
MAX_DOCX_UNZIPPED = 25_000_000  # bytes — a .docx's parts unpacked, all together (zip-bomb guard: docx_to_text)
MAX_DOCX_ENTRIES = 500         # parts inside a .docx (a Word file has a few dozen)
MAX_ANNOUNCEMENT_FETCHES = 40  # per run (bodies are reused while a file is unchanged)
# A file that left the site (deleted, moved out of the tree, a folder confirmed empty) is remembered this many days
# (data/raw/drive.json `removed`: its id → when the site first had it, its date, the day it left — no name): one that
# comes back meanwhile keeps them, so it is not "New" again on the site and in What's New (review N2-4).
REMOVED_KEEP_DAYS = 30
BIG_FOLDER_WARN = 500          # the HTML view may not list more than this many files

# --------------------------------------------------------------------------- categories
# First folder under the panel root → category. Matching is accent/case-insensitive and
# on whole words, so "Meeting Notes", "Fotos 2027" or "Informes-Reports" work too.
CATEGORY_SYNONYMS: dict[str, list[str]] = {
    "reports": ["report", "reports", "informe", "informes", "reporte", "reportes"],
    "notes": ["note", "notes", "nota", "notas", "minutes", "minuta", "minutas", "acta", "actas"],
    "slides": ["slide", "slides", "presentation", "presentations", "presentacion", "presentaciones",
               "diapositiva", "diapositivas", "powerpoint", "deck", "decks"],
    "flyers": ["flyer", "flyers", "flier", "fliers", "volante", "volantes", "folleto", "folletos"],
    "photos": ["photo", "photos", "foto", "fotos", "picture", "pictures", "pics", "image", "images",
               "imagen", "imagenes", "gallery", "galeria"],
    "workshops": ["workshop", "workshops", "taller", "talleres"],
    # the bulletin (/bulletin/; called "announcements" until 2026-09, so those names still work)
    "announcements": ["bulletin", "bulletins", "bulletin board", "boletin", "boletines", "announcement",
                      "announcements", "anuncio", "anuncios", "aviso", "avisos", "news", "noticias"],
    "forms": ["form", "forms", "formulario", "formularios", "sign up", "sign ups", "signup", "signups",
              "inscripcion", "inscripciones"],
    # the booth display (About page — scripts/sync/booth_names.py reads these files' names). Last, so a tie
    # never changes what an older folder name meant; the FIRST word that names a category still decides:
    # "Booth photos" → booth, "photos/Booth at CityWide" → photos (an album).
    "booth": ["booth", "booths", "mesa", "mesas", "kiosk", "kiosko", "kiosco", "display", "displays", "pantalla",
              "pantallas", "stand", "stands", "exhibit", "exhibits", "exhibicion", "exhibiciones"],
    # (round 46) the General Service Conference: one Conference's documents — its agenda, the status of its proposed
    # agenda items … —, the Documents page's type "77th General Service Conference" (eleventy/conference.js): "77gsc",
    # "77 GSC", "77th GSC", "GSC 77", "General Service Conference", "77.ª Conferencia de Servicios Generales", "CSG" (the
    # Spanish abbreviation). Last, as the booth's, so a tie never changes what an older folder name meant. The
    # abbreviations may have the Conference's number glued to them ("77gsc", "gsc77": _GLUED); gsc_number reads it.
    "gsc": ["gsc", "csg", "general service conference", "conferencia de servicios generales"],
}
# Words that may have a number glued to them, before or after: "77gsc", "77thgsc", "gsc77", "csg2027" — never a word that
# only contains them ("bgsc", "gscs", "msgsc" stay what they were).
_GLUED = {"gsc", "csg"}
_SPANISH_HINTS = {"informe", "informes", "reporte", "reportes", "nota", "notas", "minuta", "minutas", "acta",
                  "actas", "presentacion", "presentaciones", "diapositiva", "diapositivas", "volante", "volantes",
                  "folleto", "folletos", "foto", "fotos", "imagen", "imagenes", "galeria", "taller", "talleres",
                  "boletin", "boletines", "anuncio", "anuncios", "aviso", "avisos", "noticias", "formulario", "formularios",
                  "inscripcion", "inscripciones", "mesa", "mesas", "kiosko", "kiosco", "pantalla", "pantallas",
                  "exhibicion", "exhibiciones", "calendario", "calendarios", "csg", "conferencia de servicios generales",
                  "la vina", "lavina", "espanol"}

# Never published, whatever the config says: spreadsheets (form responses = personal
# data), scripts, and junk files that sync clients leave behind.
_ALWAYS_EXCLUDE_MIME = ("spreadsheet", "ms-excel", "text/csv", "tab-separated-values",
                        "google-apps.script", "google-apps.site", "google-apps.fusiontable")
_ALWAYS_EXCLUDE_NAME = re.compile(
    r"(?i)(\.(xlsx?|xlsm|csv|tsv|ods|numbers|tmp|lnk|ini|db|ds_store)$|^~\$|^\.|^thumbs\.db$|^desktop\.ini$)")

# Native Google types: url segment + export suffix for a downloadable copy.
_NATIVE = {
    "application/vnd.google-apps.document": ("document", "export?format=pdf", "Google Doc"),
    "application/vnd.google-apps.presentation": ("presentation", "export/pdf", "Google Slides"),
    "application/vnd.google-apps.drawing": ("drawings", "export/png", "Google Drawing"),
    "application/vnd.google-apps.form": ("forms", None, "Google Form"),
}
_KNOWN_EXT = ("pdf|docx?|pptx?|ppsx?|odp|odt|rtf|txt|md|key|pages|jpe?g|png|gif|webp|heic|heif|tiff?|bmp|svg|"
              "mp4|m4v|mov|avi|wmv|webm|mkv|3gp|mp3|m4a|wav|ogg|zip|epub")
_EXT_RE = re.compile(rf"(?i)\.({_KNOWN_EXT})$")


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def _word_re(word: str) -> str:
    """A folder word (as _norm writes it) as a whole word of a _norm'ed name — for a _GLUED one with a number (and its
    ordinal ending) glued on as part of it: "77gsc", "77thgsc", "gsc77", "77csg". category_for and lang_prior both read
    names with it, so "77csg" is a Conference folder AND a Spanish one."""
    w = re.escape(word)
    if word in _GLUED:
        w = rf"(?:\d{{1,4}}(?:st|nd|rd|th)?)?{w}(?:\d{{1,4}})?"
    return rf"(?<![a-z0-9]){w}(?![a-z0-9])"


def category_for(folder_name: str) -> str | None:
    """'Meeting Notes' → notes, 'Fotos 2027' → photos, '77gsc' → gsc, 'Misc' → None."""
    n = f" {_norm(folder_name)} "
    best: tuple[int, int, str] | None = None
    for order, (cat, syns) in enumerate(CATEGORY_SYNONYMS.items()):
        for syn in syns:
            m = re.search(_word_re(syn), n)
            if m and (best is None or (m.start(), order) < best[:2]):
                best = (m.start(), order, cat)
    return best[2] if best else None


_GSC_WORDS = "|".join(re.escape(w) for w in CATEGORY_SYNONYMS["gsc"])
_GSC_NUMBER_BEFORE = re.compile(rf"(?<![a-z0-9])(\d{{1,3}})\s*(?:st|nd|rd|th|a|o)?\s*(?:{_GSC_WORDS})(?![a-z])")
_GSC_NUMBER_AFTER = re.compile(rf"(?<![a-z0-9])(?:{_GSC_WORDS})\s*(?:no|n|num|number|numero)?\s*(\d{{1,3}})(?![0-9])")
_YEAR = re.compile(r"(?<![0-9])(19[5-9]\d|2[01]\d\d)(?![0-9])")
FIRST_GSC_YEAR = 1951   # the 1st General Service Conference; the 77th meets in 2027


def gsc_number(folder_name: str) -> int | None:
    """The General Service Conference a "gsc" folder is about (category_for): the number written beside its name —
    "77gsc", "77 GSC", "77th GSC", "GSC 77", "77th General Service Conference", "77.ª Conferencia de Servicios
    Generales" → 77 —, else its one year — "GSC 2027" → 77 (the Conference that meets that year) —, else None
    ("GSC", "General Service Conference", "GSC 2027-2028": two years, no one Conference). The item's extra.gsc."""
    n = _norm(folder_name)
    m = _GSC_NUMBER_BEFORE.search(n) or _GSC_NUMBER_AFTER.search(n)
    if m and 1 <= int(m.group(1)) <= 199:
        return int(m.group(1))
    years = {int(y) for y in _YEAR.findall(n)}
    if len(years) == 1 and (year := years.pop()) >= FIRST_GSC_YEAR:
        return year - FIRST_GSC_YEAR + 1
    return None


def kind_for(mime: str, name: str) -> str:
    m = (mime or "").lower()
    if m.startswith("image/"):
        return "photo"
    if m.startswith("video/"):
        return "video_file"
    if m == "application/vnd.google-apps.form":
        return "form"
    if any(s in m for s in ("presentation", "powerpoint", "keynote")) or re.search(r"(?i)\.(pptx?|ppsx?|odp|key)$", name):
        return "slides"
    return "document"


def exclusion_reason(e: Entry, cfg: dict) -> str | None:
    mime = (e.mime or "").lower()
    for s in list(cfg.get("exclude_mime_contains") or []) + list(_ALWAYS_EXCLUDE_MIME):
        if s and str(s).lower() in mime:
            return f"type {mime}"
    low = (e.name or "").lower()
    for s in cfg.get("exclude_name_contains") or []:
        if s and str(s).lower() in low:
            return f"name contains {s!r}"
    if not e.is_folder and _ALWAYS_EXCLUDE_NAME.search(e.name or ""):
        return "file type never published"
    return None


# --------------------------------------------------------------------------- titles & dates
_COPY_SUFFIX = re.compile(r"(?i)\s*(\(\d+\)|\bcopy\b|\bcopia\b)\s*$")
_COPY_PREFIX = re.compile(r"(?i)^(copy of|copia de)\s+")
_PINNED = re.compile(r"(?i)\s*[\[(](pinned|fijado|fijo|pin)[\])]\s*|📌")
# A dated flyer whose event is called off (since round 39, review N2-5): "CANCELLED" / "CANCELED" / "CANCELADO" /
# "CANCELADA" anywhere in its name, alone or in brackets ("2026-12-12 Workshop - CANCELLED.pdf", "… (cancelado).jpg").
# Its event stays, marked cancelled (a notice at its address, "Cancelled" in subscribed calendars) — the word is
# not part of the event's title. Moving the flyer into `private` instead makes the event vanish without a word.
_CANCELLED_MARK = re.compile(r"(?i)\s*[-–—:]?\s*[\[(]?\b(?:cancell?ed|cancelad[oa]s?)\b[\])]?\s*[-–—:]?\s*")
_UNTIL = re.compile(r"(?i)\s*[\[(]\s*(until|expires?|hasta|vence)\s*:?\s*([^)\]]+)[\])]\s*")
# A bulletin post scheduled for a later day: "(from 2027-02-01)" / "(desde 2027-02-01)" (or "publish" /
# "publicar"). Taken out of the headline only when it holds a date: "(from the Chair)" is a title.
_FROM = re.compile(r"(?i)\s*[\[(]\s*(from|publish|desde|publicar)\s*:?\s*([^)\]]+)[\])]\s*")
# The word before an "(until …)" / "(from …)" date tells its language: a Spanish one ("(hasta 05-11-2026)") reads a
# numbers-only date day first, like the rest of a Spanish name (common._numeric); an English one leaves it to the
# date itself (month first, with a note when it could be read two ways).
_SPANISH_DATE_WORDS = ("hasta", "vence", "desde", "publicar", "a partir de", "a partir del")


def keyword_lang(word: str) -> str | None:
    """"es" for a Spanish "(hasta …)" / "(desde …)" word, else None."""
    return "es" if " ".join(str(word or "").lower().split()) in _SPANISH_DATE_WORDS else None


def strip_ext(name: str) -> str:
    return _EXT_RE.sub("", name or "").strip()


def tidy(text: str) -> str:
    """Underscores/%20 → spaces, 'GV_LV' → 'GV/LV', collapse spaces, trim separators."""
    t = text.replace("%20", " ")
    t = re.sub(r"(?i)\bGV[\s_-]+LV\b", "GV/LV", t)
    t = re.sub(r"_+", " ", t)
    t = re.sub(r"\s{2,}", " ", t)
    return t.strip(" -–—_.,·|:;")


def name_date_range(text: str, lang: str | None = None) -> tuple[str | None, str | None, str, bool]:
    """(iso_date, last_day, text_without_the_dates, has_explicit_day): last_day is the end of a range of days
    written in the name ("Assembly March 14 - 16, 2027" → '2027-03-16'; common.date_range_from_text), else None.
    'March 2026 …' → ('2026-03-01', None, '…', False) — a month alone (common.date_has_day; "1° de marzo de
    2027" names its day). `lang`: the language when the caller knows it (common.date_range_from_text)."""
    iso, end, rest = date_range_from_text(text, lang)
    if not iso:
        return None, None, text, False
    return iso, end, rest, date_has_day(text, lang) is not False


def name_date(text: str, lang: str | None = None) -> tuple[str | None, str, bool]:
    """(iso_date, text_without_date, has_explicit_day). 'March 2026 …' → ('2026-03-01', '…', False). A range of
    days gives its first day (name_date_range: its last one too)."""
    iso, _end, rest, explicit = name_date_range(text, lang)
    return iso, rest, explicit


# Photo/video names that say nothing ("IMG_1234", "WhatsApp Image … at 6.33.16 PM", uuids).
_GENERIC_WORDS = {"img", "image", "images", "imagen", "dsc", "dscn", "dscf", "pxl", "mvimg", "vid", "video", "pano",
                  "screenshot", "screen", "shot", "captura", "de", "pantalla", "whatsapp", "photo", "foto", "picture",
                  "pic", "scan", "wa", "copy", "of", "pm", "am", "at", "a", "las", "edited", "burst", "cover",
                  "portrait", "hdr", "original", "camera", "snapchat", "signal", "telegram", "fb", "received",
                  "inbound", "unnamed", "download", "file"}


def is_generic_media_name(stem: str) -> bool:
    words = _norm(stem).split()
    # numbers, WhatsApp/camera counters and hex/uuid chunks ("85fadc60 22cf 4c00 …") carry no meaning
    rest = [w for w in words if not re.fullmatch(r"\d+|(?=[a-f]*\d)[0-9a-f]{4,}|wa\d+|img\d+|dsc[nf]?\d+|pxl\d*|p\d{6,}", w)]
    return all(w in _GENERIC_WORDS for w in rest)


def _drop_repeated_year(title: str) -> str:
    """'March 2026 Committee Meeting 2026' → 'March 2026 Committee Meeting'."""
    m = re.search(r"\s(20\d{2})$", title)
    return title[: m.start()].rstrip(" -–_.,") if m and m[1] in title[: m.start()] else title


# What Drive's listing says about WHEN a file was made or changed — the folder view's "last modified" day, the API's
# createdTime / modifiedTime and a photo's taken time — is believed only between 2000-01-01 and a day after today
# (Central). Anything else is no date at all (None): the folder view shows "12/31/79" for a file that carries the
# zip / FAT "no date" stamp (every magazine cover uploaded out of a zip in November 2026), and a camera whose clock
# was never set writes 1970, 2000 or 2080. Such a file is then dated as if Drive had said nothing: the date in its
# name, else (merge) its last known plausible date or the day the site first had it. For EVERY Drive file.
EARLIEST_LISTING_DAY = "2000-01-01"
_ISO_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")


def plausible_day(v: str | None, today: date | None = None) -> str | None:
    """`v` (an ISO date or date-time from the listing) when it can be one — not before EARLIEST_LISTING_DAY and not
    more than a day after `today` (default: today in Central time) —, else None. A value that is not an ISO date
    at all is returned as it is (it is not this check's business)."""
    s = str(v or "").strip()
    if not s:
        return None
    if not _ISO_DAY.match(s):
        return v
    day = s[:10]
    latest = ((today or local_today()) + timedelta(days=1)).isoformat()
    return v if EARLIEST_LISTING_DAY <= day <= latest else None


# --------------------------------------------------------------------------- magazine covers
# The owner keeps the magazines' front covers in two folders of photos/ and adds new ones from time to time
# (round 29, November 2026 — 131 Grapevine covers 2015–2026, 61 La Viña covers 2016–2026):
#
#   photos/AAGrapevine_covers/<YYYY>/GV_<YYYY>-<MM>_<EnglishMonth>.jpg      Grapevine: monthly, MM = the month
#   photos/AALavina_covers/<YYYY>/LaVina_<YYYY>-<NN>_<Mes>-<Mes>.jpg       La Viña: bimonthly, NN = the ISSUE 01–06
#        (01 Enero-Febrero, 02 Marzo-Abril, 03 Mayo-Junio, 04 Julio-Agosto, 05 Septiembre-Octubre,
#         06 Noviembre-Diciembre) — "LaVina_2026-06" is November–December, never June
#
# plus one _index.csv in each covers folder: the owner's checklist of what is there and what is missing — never
# published (a .csv never is: _ALWAYS_EXCLUDE_*), never downloaded, never named (only counted, like every
# excluded file). Every sync reads the whole tree, so a new cover (or a new year folder) is on the site at the
# next update with nothing to configure.
#
# A Drive PHOTO (an image) in photos/ is a cover when
#   (a) one of its folders below photos/ is a covers folder — a name with a word "cover(s)" / "portada(s)", alone or
#       glued to the magazine ("AAGrapevine_covers", "GV covers", "Portadas La Viña"; never "Recovery …") — the
#       magazine from that folder's name ("grapevine" in it or starting "gv" → gv; "vina"/"viña" or "lv" → lv; one
#       that names neither: another folder of the path that names one; else the file name's), or
#   (b) its NAME is a cover's name and nothing else (_COVER_NAME, with nothing after the number but month words:
#       "GV_2026-11_November.jpg", "LaVina_2026-06_Noviembre-Diciembre.jpg", "GV 2026-11.jpg") — then it is one
#       wherever it sits under photos/. A day or any other words after the number ("GV_2026-11-28_workshop.jpg",
#       "LV 2026-12-12 Fort Worth taller.jpg", "Grapevine 2026 10 booth table.jpg") is an event's photo named by
#       its date: it stays in its album (_plain_cover_tail). Inside a covers folder the reading stays tolerant.
# Its `extra.cover` (docs/DATA_SCHEMA.md): {pub "gv" | "lv", year (int | null), month (GV 1–12 | null), issue
# (La Viña 1–6 | null), months [11] | [11, 12] ([] when unknown), key "YYYY-MM" of the issue's FIRST month ("" when
# unknown)}. Its date = key + "-01" (no month: January 1 of its year; no year: the listing's rules) — never the
# listing date, which says when the scan was made, not the issue. lang "en" (Grapevine) / "es" (La Viña). Its title
# and album are written by rule in both languages (cover_title / cover_album; build_data.local_fields gives them to
# the pages, and nothing about a cover is ever machine-translated): "Grapevine — November 2026" / "Grapevine —
# Noviembre 2026", "La Viña — November–December 2026" / "La Viña — Noviembre–Diciembre 2026"; album "Grapevine
# covers 2026" / "Portadas de Grapevine 2026" — the same whatever the Drive folders are called.
#
# Reading is tolerant and never fails a file: "_", "-" or spaces between the parts, any case, .jpg/.jpeg/.png/.webp/
# .gif/.heic; Grapevine's month word is checked against MM (they disagree → MM wins); La Viña's month words decide the
# issue when NN is not 1–6 ("LaVina_2026-11_Noviembre-Diciembre" → issue 6), and without words an NN of 7–12 is read
# as a month (issue = NN / 2, rounded up). Each such correction is counted (stats covers_fixed), and so is a name
# whose year is not its year folder's ("LaVina_2020-03_…" in "2019/": the name's year wins); a file in a covers
# folder whose name cannot be read is still a cover of that folder's magazine — its year from the nearest year folder
# ("2026"), else from a year in its name — with no month, titled after its name (covers_unrecognized). Two files of
# the same issue (a re-upload's "GV_2026-11_November (1).jpg") both show: counted (covers_duplicate). Counted, never
# named: the run log is public.
COVER_PUBS = ("gv", "lv")
COVER_MAG = {"gv": "Grapevine", "lv": "La Viña"}
# The month names of the covers' labels: build_data.MONTHS_EN / MONTHS_ES (issue_label — the site's capitalization:
# "Noviembre 2026"); tests/test_drive_covers.py keeps the two the same.
COVER_MONTHS = {
    "en": ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
           "November", "December"),
    "es": ("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre",
           "Noviembre", "Diciembre"),
}
FIRST_COVER_YEAR = 1940          # a year in a cover's name before this (or after next year) is a typo: not read
_COVER_NAME = re.compile(
    r"(?i)^(GV|Grapevine|La[ _-]?Vi[nñ]a|LV)[_ -](\d{4})[-_ ](\d{1,2})(?:[_ -](.+?))?\.(jpe?g|png|webp|gif|heic)$")
# a word of a folder name that makes it a covers folder: "covers", "portadas", or glued to the magazine's name
_COVER_WORD = re.compile(r"(?:aa)?(?:grapevine|gv|la ?vina|vina|lv)?(?:covers?|portadas?)")
_YEAR = re.compile(r"(?<!\d)((?:19|20)\d{2})(?!\d)")


def _mag_of(text: str, *, prefix_ok: bool = True) -> str | None:
    """'gv' / 'lv' when a folder's name says which magazine ("AAGrapevine_covers", "GV covers", "AALavina_covers",
    "Portadas La Viña"), None when it names neither or both."""
    flat = _norm(text).replace(" ", "")
    gv = "grapevine" in flat or (prefix_ok and flat.startswith(("gv", "aagv")))
    lv = "vina" in flat or (prefix_ok and flat.startswith(("lv", "aalv")))
    return "gv" if gv and not lv else "lv" if lv and not gv else None


def is_covers_folder(name: str) -> bool:
    """A folder of covers: "AAGrapevine_covers", "AALavina_covers", "Covers", "Portadas de La Viña" — a whole
    word "cover(s)" / "portada(s)", alone or glued to the magazine's name ("Recovery Workshop" is not one)."""
    n = _norm(name)
    return any(_COVER_WORD.fullmatch(w) for w in n.split()) or bool(_COVER_WORD.fullmatch(n.replace(" ", "")))


def _cover_year(y: int | None) -> int | None:
    return y if y is not None and FIRST_COVER_YEAR <= y <= local_today().year + 1 else None


def _month_words(text: str | None) -> list[int]:
    """The months the words of a cover's name give, in order ("Noviembre-Diciembre" → [11, 12]; "Nov" → [11])."""
    return [MONTHS[w] for w in _norm(text or "").split() if w in MONTHS]


def _plain_cover_tail(text: str | None) -> bool:
    """True when what follows a cover name's number is nothing or month words only ("November", "Noviembre-
    Diciembre") — no further digit ("-28", "(1)", "2026") and no other word ("workshop", "booth table"). Outside a
    covers folder only such a name is a cover (rule b)."""
    s = str(text or "")
    return not re.search(r"\d", s) and all(w in MONTHS for w in _norm(s).split())


def _year_folder(folders: list[str]) -> int | None:
    """The nearest folder named just a year ("2026"), or None."""
    return next((int(f.strip()) for f in reversed(folders) if re.fullmatch(r"\s*\d{4}\s*", f)), None)


def cover_of(category: str | None, kind: str, path: list[str], name: str) -> tuple[dict | None, str | None]:
    """(extra.cover, note) of a Drive file — (None, None) when it is not a magazine cover (the rules above). note:
    None (read as named), "fixed" (read with a correction: the magazine of its name ≠ its folder's, a month word ≠
    the number, La Viña's issue read from its words or from a month number, the name's year ≠ its year folder's) or
    "unrecognized" (a file of a covers folder whose name gives no month / issue). Outside a covers folder a name is
    a cover's only when nothing but month words follows its number (_plain_cover_tail). Never raises for an odd
    name."""
    if category != "photos" or kind != "photo":
        return None, None
    nm = unicodedata.normalize("NFC", str(name or "")).strip()
    folders = [str(p) for p in (path or [])[1:]]
    in_folder, folder_pub = False, None
    for folder in reversed(folders):                 # the nearest covers folder that names its magazine
        if is_covers_folder(folder):
            in_folder = True
            folder_pub = _mag_of(folder)
            if folder_pub:
                break
    if in_folder and not folder_pub:                 # "photos/Covers/Grapevine/2026": another folder names it
        folder_pub = next((p for p in (_mag_of(f, prefix_ok=False) for f in reversed(folders)) if p), None)
    m = _COVER_NAME.match(nm)
    if m and not in_folder and not _plain_cover_tail(m[4]):
        m = None                                     # "GV 2026-10-17 literature table.jpg": an event's photo
    if not m and not in_folder:
        return None, None
    note = None
    name_pub = None
    if m:
        name_pub = "gv" if _norm(m[1]).replace(" ", "") in ("gv", "grapevine") else "lv"
        if folder_pub and folder_pub != name_pub:
            note = "fixed"                           # the file's own name says the other magazine: it wins
    pub = name_pub or folder_pub
    if pub not in COVER_PUBS:
        return None, None                            # a covers folder that names no magazine, a name that neither
    year = _cover_year(int(m[2])) if m else None
    yf = _cover_year(_year_folder(folders))
    if year is not None and yf is not None and yf != year:
        note = "fixed"                               # "LaVina_2020-03_…" in the "2019" folder: the name's year wins
    month = issue = None
    months: list[int] = []
    if m and year is not None:
        num, named = int(m[3]), _month_words(m[4])
        if pub == "gv":
            if 1 <= num <= 12:
                month = num
                if named and num not in named:
                    note = "fixed"                   # "GV_2026-11_October": the number wins
            elif named:
                month, note = named[0], "fixed"
        else:
            pair = (named[0] + 1) // 2 if len(named) >= 2 and named[0] % 2 == 1 and named[1] == named[0] + 1 else None
            single = (named[0] + 1) // 2 if len(named) == 1 else None
            if 1 <= num <= 6:
                issue = num
                if (pair or single) and (pair or single) != num:
                    note = "fixed"                   # "LaVina_2026-06_Julio-Agosto": the issue number wins
            elif pair:
                issue, note = pair, "fixed"          # "LaVina_2026-11_Noviembre-Diciembre" → issue 6
            elif 7 <= num <= 12:
                issue, note = (num + 1) // 2, "fixed"   # "LaVina_2026-11" → a month: issue 6
            elif single:
                issue, note = single, "fixed"
        months = [month] if month else [2 * issue - 1, 2 * issue] if issue else []
    if not months:
        note = "unrecognized"
        if year is None:                             # the nearest year folder ("2026"), else a year in the name
            years = [y for f in reversed(folders) for y in _YEAR.findall(f)] + _YEAR.findall(nm)
            year = next((y for y in (_cover_year(int(v)) for v in years) if y is not None), None)
    return {"pub": pub, "year": year, "month": month, "issue": issue, "months": months,
            "key": f"{year}-{months[0]:02d}" if months and year else ""}, note


def duplicate_covers(items: list[dict]) -> int:
    """How many issues (a magazine and its issue key) more than one live cover file is of — a re-upload's
    "GV_2026-11_November (1).jpg" next to the first: both show on /photos/. Counted, never named."""
    seen = Counter((c["pub"], c["key"]) for i in items if i.get("status", "ok") == "ok"
                   and isinstance(c := (i.get("extra") or {}).get("cover"), dict) and c.get("key"))
    return sum(1 for n in seen.values() if n > 1)


def cover_label(cover: dict | None, lang: str) -> str:
    """The issue a cover is of, in `lang`: "November 2026" / "Noviembre 2026", La Viña's "November–December 2026" /
    "Noviembre–Diciembre 2026" (build_data.issue_label's capitalization); "" when its month is not known."""
    c = cover or {}
    names = COVER_MONTHS["es" if lang == "es" else "en"]
    months = [m for m in (c.get("months") or []) if isinstance(m, int) and 1 <= m <= 12]
    if not months or not isinstance(c.get("year"), int):
        return ""
    return "–".join(names[m - 1] for m in months) + f" {c['year']}"


def cover_title(cover: dict | None, lang: str) -> str:
    """A cover's title: "Grapevine — November 2026" / "Grapevine — Noviembre 2026"; "" when its month is unknown
    (the file's tidied name is its title then)."""
    label = cover_label(cover, lang)
    pub = (cover or {}).get("pub")
    return f"{COVER_MAG[pub]} — {label}" if label and pub in COVER_MAG else ""


def cover_album(cover: dict | None, lang: str) -> str:
    """A cover's album — one per magazine and year, whatever its Drive folders are called: "Grapevine covers 2026" /
    "Portadas de Grapevine 2026", "La Viña covers 2026" / "Portadas de La Viña 2026" (no year: "Grapevine covers" /
    "Portadas de Grapevine"). extra.album is the English one."""
    c = cover or {}
    mag = COVER_MAG.get(c.get("pub"), "")
    base = f"Portadas de {mag}" if lang == "es" else f"{mag} covers"
    return f"{base} {c['year']}" if isinstance(c.get("year"), int) else base


# The other way round (round 49): from a magazine and an issue key to the cover a person should save. The cover watch
# (scripts/sync/cover_watch.py → status.json covers_watch → the "A magazine cover is missing" GitHub issue) names the
# exact file to put in the covers archive for an issue that has no file yet, and labels that issue like a real cover.
_ISSUE_KEY = re.compile(r"(\d{4})-(\d{2})")


def cover_ref(pub: str | None, key: str | None) -> dict | None:
    """The extra.cover a cover file of this issue would have (cover_of's contract: {pub, year, month, issue, months,
    key}), for an issue that has no file yet — so cover_label / cover_title read it like a real cover's. La Viña's
    key may name either month of its issue ("2027-02" is issue 1, key "2027-01"). None for a magazine that is not one
    of COVER_PUBS or a key that is not "YYYY-MM"."""
    m = _ISSUE_KEY.fullmatch(str(key or "").strip())
    if pub not in COVER_PUBS or not m or not 1 <= int(m[2]) <= 12 or int(m[1]) < FIRST_COVER_YEAR:
        return None
    year, month = int(m[1]), int(m[2])
    if pub == "gv":
        return {"pub": pub, "year": year, "month": month, "issue": None, "months": [month], "key": f"{year}-{month:02d}"}
    issue = (month + 1) // 2
    first = 2 * issue - 1
    return {"pub": pub, "year": year, "month": None, "issue": issue, "months": [first, first + 1],
            "key": f"{year}-{first:02d}"}


def cover_file_name(pub: str | None, key: str | None) -> str:
    """The owner's name for an issue's cover file — what cover_of reads back as this very issue with no note:
    Grapevine "2027-01" → "GV_2027-01_January.jpg"; La Viña's ISSUE number (01–06) and its two months in Spanish,
    "2027-01" → "LaVina_2027-01_Enero-Febrero.jpg", "2026-11" → "LaVina_2026-06_Noviembre-Diciembre.jpg". "" for a
    magazine or key cover_ref does not take."""
    c = cover_ref(pub, key)
    if not c:
        return ""
    if c["pub"] == "gv":
        return f"GV_{c['year']}-{c['month']:02d}_{COVER_MONTHS['en'][c['month'] - 1]}.jpg"
    first, second = (COVER_MONTHS["es"][m - 1] for m in c["months"])
    return f"LaVina_{c['year']}-{c['issue']:02d}_{first}-{second}.jpg"


# --------------------------------------------------------------------------- flyer events
# "9-11am", "9am-12pm", "7pm-9pm", "9 am to 3 pm", "9:30am - 11:30am", "9 a.m. - 1 p.m.", "7 a 9 pm".
# Groups: 1 h1, 2 m1, 3 am/pm of the start (optional), 4 h2, 5 m2, 6 am/pm of the end.
_TIME_RANGE = re.compile(
    r"(?i)(?<![\d:.])(\d{1,2})(?:[:.](\d{2}))?\s*(?:([ap])\.?\s*m\.?(?![a-z]))?\s*(?:[-–—]|(?<![a-z])(?:to|a|hasta)(?![a-z]))\s*"
    r"(\d{1,2})(?:[:.](\d{2}))?\s*([ap])\.?\s*m\.?(?![a-z])")
_TIME_12 = re.compile(r"(?i)(?<![\d:.])(\d{1,2})(?:[:.](\d{2}))?\s*([ap])\.?\s*m\.?(?![a-z])")
# "10:00-12:00", "18h00 a 20h00" (24-hour clock).
_TIME_24_RANGE = re.compile(
    r"(?i)(?<![\d:.])([01]?\d|2[0-3])[:h]([0-5]\d)\s*(?:hrs?\b|h\b)?\s*(?:[-–—]|(?<![a-z])(?:to|a|hasta)(?![a-z]))\s*"
    r"([01]?\d|2[0-3])[:h]([0-5]\d)(?!\d)(?:\s*(?:hrs?|h)\b)?")
_TIME_24 = re.compile(r"(?<![\d:.])([01]?\d|2[0-3])[:h]([0-5]\d)(?!\d)(?:\s*(?:hrs?|h)\b)?")
_PLACE = re.compile(
    r"(?i)\b(tx|texas|church|iglesia|hall|cent(?:er|re)|centro|club|clubhouse|room|hotel|inn|library|biblioteca|"
    r"park|parque|school|escuela|zoom|google meet|online|virtual|en l[ií]nea|sal[oó]n|capilla|chapel|street|st|avenue|ave|"
    r"road|rd|blvd|boulevard|hwy|highway|suite|ste|building|auditorium|convention|fellowship|alano|campus|"
    r"ranch|lodge|pavilion|pabell[oó]n|casa|district|distrito)\b")


def _hhmm(h: int, m: int, ap: str | None) -> str | None:
    if ap:
        if not 1 <= h <= 12:
            return None
        h = h % 12 + (12 if ap.lower() == "p" else 0)
    if not (0 <= h <= 23 and 0 <= m <= 59):
        return None
    return f"{h:02d}:{m:02d}"


_TIME_LEAD = re.compile(r"(?i)\s*(?<![\w])(?:from|at|de|desde|a\s+las?)\s*$")
# "noon" / "mediodía" (12 p.m.) and "midnight" / "medianoche" (12 a.m.) written as a clock time, so the
# patterns above read them — only where it IS a time: "12 noon", the start of a range ("noon-2pm",
# "mediodía a 2pm") or its end right after a time ("11am-noon", "10 a mediodía", "8pm-midnight").
# "Noon Group", "High Noon", "7pm - Noon Group" (a place after " - ") stay as written.
_NOON_WORD = r"(?:noon|mediod[ií]a|midnight|medianoche)"
_NOON = re.compile(
    rf"(?i)(?<![\w:])12(?::00)?\s*(?P<a>{_NOON_WORD})(?!\w)"
    rf"|(?<![\w:])(?P<b>{_NOON_WORD})(?=\s*(?:[-–—]|(?:to|a|hasta)\s)\s*\d)"
    rf"|(?P<pre>(?<![\d:.])\d{{1,2}}(?:[:.]\d{{2}})?\s*(?:[ap]\.?\s*m\.?)?(?:[-–—]|\s*(?<![a-z])(?:to|a|hasta)\s+))"
    rf"(?P<c>{_NOON_WORD})(?!\w)")


def _noon_as_clock(m: re.Match) -> str:
    word = (m["a"] or m["b"] or m["c"]).lower()
    return (m["pre"] or "") + ("12am" if word in ("midnight", "medianoche") else "12pm")


# A time zone written right after the time, only in a form that cannot be a place: "12 p. m. (hora del
# Este)", "7pm ET" / "EST" / "CDT", "12pm Eastern Time", "7pm (Eastern)". "10am Mountain Creek Church" or
# "10am Pacific Ave" is a place, not a zone.
_ZONE_AFTER = re.compile(
    r"\s*(?:\(\s*)?(?:(?i:hora\s+(?:del?|de\s+la)\s+)(?P<es>(?i:este|centro|monta[ñn]a|pac[ií]fico))(?!\w)"
    r"|(?P<en>(?i:eastern|central|mountain|pacific))\s+(?i:time)(?!\w)"
    r"|(?<=\()\s*(?P<en2>(?i:eastern|central|mountain|pacific))(?=\s*\))"
    r"|(?P<ab>E[SD]?T|C[SD]?T|M[SD]T|P[SD]?T)(?!\w))(?:\s*\))?")
_ZONES = {"este": "America/New_York", "eastern": "America/New_York", "e": "America/New_York",
          "centro": "America/Chicago", "central": "America/Chicago", "c": "America/Chicago",
          "montaña": "America/Denver", "montana": "America/Denver", "mountain": "America/Denver", "m": "America/Denver",
          "pacífico": "America/Los_Angeles", "pacifico": "America/Los_Angeles", "pacific": "America/Los_Angeles",
          "p": "America/Los_Angeles"}


def _cut(text: str, m: re.Match, end: int | None = None) -> str:
    """Text with the matched time removed (up to `end`: its time zone too), and a dangling 'from' / 'de' /
    'a las' before it."""
    return _TIME_LEAD.sub("", text[: m.start()]) + " " + text[m.end() if end is None else end:]


def _zone_after(text: str, pos: int) -> tuple[str | None, int]:
    """(the IANA time zone written at `pos`, right after a time — None: none, the site's own —, where it ends)."""
    z = _ZONE_AFTER.match(text, pos)
    if not z:
        return None, pos
    return _ZONES.get((z["es"] or z["en"] or z["en2"] or z["ab"][0]).lower()), z.end()


def extract_time_zone(text: str) -> tuple[str | None, str | None, str, str | None]:
    """extract_time + the time zone written right after the time: (start, end, text_without_time, zone) —
    zone an IANA name ("12 p. m. (hora del Este)" → 'America/New_York'), None when none is written."""
    text = _NOON.sub(_noon_as_clock, text)
    m = _TIME_RANGE.search(text)
    if m:
        ap_start, ap_end = m[3], m[6]
        start = _hhmm(int(m[1]), int(m[2] or 0), ap_start or ap_end)
        end = _hhmm(int(m[4]), int(m[5] or 0), ap_end)
        if not ap_start and start and end and start > end:
            start = _hhmm(int(m[1]), int(m[2] or 0), "a")
        if start:
            zone, zend = _zone_after(text, m.end())
            return start, end, _cut(text, m, zend), zone
    m = _TIME_24_RANGE.search(text)
    if m:
        start, end = _hhmm(int(m[1]), int(m[2]), None), _hhmm(int(m[3]), int(m[4]), None)
        if start:
            zone, zend = _zone_after(text, m.end())
            return start, end, _cut(text, m, zend), zone
    m = _TIME_12.search(text)
    if m:
        start = _hhmm(int(m[1]), int(m[2] or 0), m[3])
        if start:
            zone, zend = _zone_after(text, m.end())
            return start, None, _cut(text, m, zend), zone
    m = _TIME_24.search(text)
    if m:
        start = _hhmm(int(m[1]), int(m[2]), None)
        if start:
            zone, zend = _zone_after(text, m.end())
            return start, None, _cut(text, m, zend), zone
    return None, None, text, None


def extract_time(text: str) -> tuple[str | None, str | None, str]:
    """'Assembly 9-11am' → ('09:00', '11:00', 'Assembly'). Returns (start, end, text_without_time).

    Each side of a range may carry its own am/pm ('9am-12pm'); without one the start takes
    the end's ('9-11am'), and '10-2pm' starts in the morning. "noon" / "mediodía" / "midnight" count
    where they are a time ("noon-2pm", "11am-noon", "12 noon"); a time zone after the time is taken out
    with it (extract_time_zone gives it)."""
    start, end, rest, _zone = extract_time_zone(text)
    return start, end, rest


def extract_location(text: str) -> tuple[str | None, str]:
    """'Booth @ Tyler Civic Center' / 'Assembly - Tyler, TX' → (location, rest). Best effort."""
    if "@" in text:
        before, after = text.split("@", 1)
        loc = tidy(after)
        if loc:
            return loc, before
    parts = re.split(r"\s+[-–—]\s+", text)
    if len(parts) >= 2:
        last = parts[-1].strip()
        if _PLACE.search(last) or re.match(r"^\d{2,6}\s+[A-Za-z]", last):
            return tidy(last), " - ".join(parts[:-1])
    return None, text


# --------------------------------------------------------------------------- crawl
@dataclass
class Panel:
    number: int | None      # None = loose folder outside any panel
    label: str | None
    folder_id: str | None
    folder_name: str | None


LOOSE = Panel(None, None, None, None)


@dataclass
class Found:
    entry: Entry
    panel: Panel
    path: list[str]          # folder names below the panel root (loose: incl. the top folder)
    chain: list[str]         # folder ids from the root down to the parent folder
    seq: int = 0             # 1-based position among media files in the same folder


@dataclass
class Crawl:
    root_ok: bool = False
    root_error: str | None = None
    root_title: str | None = None
    found: list[Found] = field(default_factory=list)
    listed_ok: set[str] = field(default_factory=set)
    empty_listed: set[str] = field(default_factory=set)   # read fine, with nothing in them
    uncertain: set[str] = field(default_factory=set)   # folders we could not (fully) read
    # Folders and files that are NOT published are counted — in data/raw/drive.json, status.json AND the run
    # log (public too: an Actions log of a public repository) —, never named: a name may carry a member's name
    # ("PRIVATE …", a sign-up form). The REASON is kept for excluded files; an unreadable folder is logged by its
    # Drive id and the folder above it (crawl), so it can still be found and its sharing fixed.
    unreadable: list[str] = field(default_factory=list)      # folder ids
    unconfirmed: dict[str, int] = field(default_factory=dict)   # folder id → files: looked empty (DriveLister)
    panels: list[dict] = field(default_factory=list)
    skipped_panels: list[int] = field(default_factory=list)   # older panels' numbers (below min_panel)
    loose_skipped: int = 0                                     # root entries outside the panel folders
    excluded: list[str] = field(default_factory=list)         # the reasons (never the names)
    depth_limited: int = 0                                     # folders deeper than max_depth (not read)
    warnings: list[str] = field(default_factory=list)
    truncated: bool = False


def panel_label(folder_name: str, number: int) -> str:
    """'2027-2028_Panel77_GVLV' → 'Panel 77 (2027–2028)'. AA panel N serves (1950+N)–(1951+N)."""
    m = re.search(r"(20\d{2})\s*[-–_/ ]\s*(20\d{2})", folder_name)
    y1, y2 = (int(m[1]), int(m[2])) if m else (1950 + number, 1951 + number)
    return f"Panel {number} ({y1}–{y2})"


def crawl(lister: DriveLister, dcfg: dict, *, root_id: str, include_loose: bool, max_depth: int,
          deadline: float, max_folders: int) -> Crawl:
    c = Crawl()
    pat = re.compile(str(dcfg.get("panel_folder_pattern") or r"Panel\s*(\d+)"), re.I)
    min_panel = int(dcfg.get("min_panel") or 0)

    root = lister.list(root_id)
    c.root_title = root.title
    if root.unconfirmed:
        # the whole tree looked empty although it held files on the last update: nothing is removed this run
        # (every file is kept, as below an unreadable folder) — the next update decides
        c.root_ok = True
        c.uncertain.add(root_id)
        c.unconfirmed[root_id] = root.unconfirmed
        return c
    if not root.ok:
        c.root_error = root.error
        return c
    c.root_ok = True
    c.listed_ok.add(root_id)
    if not root.entries:
        c.empty_listed.add(root_id)

    queue: deque[tuple[str, list[str], Panel, list[str]]] = deque()
    root_files: list[Entry] = []
    for e in root.entries:
        why = exclusion_reason(e, dcfg)
        if why:
            c.excluded.append(why)
            continue
        if e.is_folder:
            m = pat.search(e.name)
            if m and m.groups() and m.group(1) and m.group(1).isdigit():
                n = int(m.group(1))
                if n >= min_panel:
                    p = Panel(n, panel_label(e.name, n), e.id, e.name)
                    c.panels.append({"panel": n, "label": p.label, "name": e.name, "id": e.id})
                    queue.append((e.id, [], p, [root_id, e.id]))
                else:
                    c.skipped_panels.append(n)
                continue
            if include_loose:
                queue.append((e.id, [e.name], LOOSE, [root_id, e.id]))
            else:
                c.loose_skipped += 1
        elif include_loose:
            root_files.append(e)
        else:
            c.loose_skipped += 1
    _add_files(c, root_files, LOOSE, [], [root_id])

    visited = {root_id}
    t_listed = 0
    while queue:
        if time.monotonic() > deadline or t_listed >= max_folders:
            c.truncated = True
            c.uncertain.update(q[0] for q in queue)
            c.warnings.append(f"stopped early (time/folder budget); {len(queue)} folder(s) left for the next run")
            break
        fid, path, panel, chain = queue.popleft()
        if fid in visited:               # shortcut loops / the same folder linked twice
            continue
        visited.add(fid)
        where = "/".join(([panel.folder_name] if panel.folder_name else []) + path) or fid
        res = lister.list(fid)
        t_listed += 1
        if not res.ok:
            c.uncertain.add(fid)
            if res.unconfirmed:          # looked empty, held files last time: kept until an update 12 h on agrees
                c.unconfirmed[fid] = res.unconfirmed
                log.warning("folder %s looks empty (%d file(s) last time) — kept for now", where, res.unconfirmed)
            else:
                # not named (nothing of it is published): the folder above it, and its id to open it by
                above = "/".join(([panel.folder_name] if panel.folder_name else []) + path[:-1]) or "the root folder"
                c.unreadable.append(fid)
                log.warning("a folder in %s could not be read (https://drive.google.com/drive/folders/%s): %s",
                            above, fid, res.error)
            continue
        c.listed_ok.add(fid)
        if not res.entries:
            c.empty_listed.add(fid)
        if len(res.entries) >= BIG_FOLDER_WARN and lister.mode == "html":
            c.warnings.append(f"{where} has {len(res.entries)} entries — add a GOOGLE_API_KEY secret "
                              "(or split the folder) so none are missed")
        files: list[Entry] = []
        for e in res.entries:
            why = exclusion_reason(e, dcfg)
            if why:
                c.excluded.append(why)
                continue
            if e.is_folder:
                if len(path) + 1 > max_depth:
                    c.depth_limited += 1
                    continue
                if e.id not in visited and e.id not in chain:
                    queue.append((e.id, path + [e.name], panel, chain + [e.id]))
            else:
                files.append(e)
        _add_files(c, files, panel, path, chain)
    return c


def _add_files(c: Crawl, files: list[Entry], panel: Panel, path: list[str], chain: list[str]) -> None:
    media = sorted((e for e in files if kind_for(e.mime, e.name) in ("photo", "video_file")),
                   key=lambda e: (e.name.lower(), e.id))
    seq = {e.id: i for i, e in enumerate(media, 1)}
    for e in files:
        c.found.append(Found(e, panel, list(path), list(chain), seq.get(e.id, 0)))


# --------------------------------------------------------------------------- items
def urls_for(fid: str, mime: str, *, has_thumb: bool = True) -> dict:
    native = _NATIVE.get(mime)
    if native:
        seg, export, _ = native
        base = f"https://docs.google.com/{seg}/d/{fid}"
        if seg == "forms":
            view = f"{base}/viewform"
            urls = {"view_url": view, "preview_url": f"{view}?embedded=true", "download_url": None}
        else:
            urls = {"view_url": f"{base}/edit?usp=sharing", "preview_url": f"{base}/preview",
                    "download_url": f"{base}/{export}"}
    else:
        urls = {"view_url": f"https://drive.google.com/file/d/{fid}/view",
                "preview_url": f"https://drive.google.com/file/d/{fid}/preview",
                "download_url": f"https://drive.google.com/uc?export=download&id={fid}"}
    urls["thumb_url"] = f"https://lh3.googleusercontent.com/d/{fid}=w600" if has_thumb else None
    urls["image_url"] = f"https://lh3.googleusercontent.com/d/{fid}=w1600" if (has_thumb and mime.startswith("image/")) else None
    return urls


def file_type_label(mime: str, name: str) -> str:
    if mime in _NATIVE:
        return _NATIVE[mime][2]
    m = re.search(r"\.([A-Za-z0-9]{2,5})$", name or "")
    if m:
        return m.group(1).upper().replace("JPG", "JPEG")
    if mime == SHORTCUT_MIME:
        return "Shortcut"
    return (mime.split("/")[-1].split(".")[-1] or "File").upper()[:12]


# A.A.W.S.'s own number of a pamphlet's Spanish edition ("SP-52" of P-52): the file is in Spanish whatever language
# the rest of its name is in ("SP-52_AA_Grapevine_Meeting_in_Print_ONLINE.pdf") — extra.doc_lang says so, and the
# title keeps its own language, so it is still given in both.
_SPANISH_ITEM_RE = re.compile(r"^\s*SP[-_ ]?\d{1,3}(?![0-9A-Za-z])")
_SPANISH_HINT_RE = re.compile("|".join(_word_re(h) for h in sorted(_SPANISH_HINTS, key=len, reverse=True)))


def lang_prior(path: list[str], name: str) -> str:
    """The language a file's title probably has: Spanish ("es") when a folder or the file's name has a Spanish folder
    word (_SPANISH_HINTS, whole words as category_for reads them: "77csg" and "csg77" too, round 46), else English
    ("en") — the guess each title's own language check starts from."""
    return "es" if _SPANISH_HINT_RE.search(_norm(" ".join(path + [name]))) else "en"


def build_item(f: Found, dcfg: dict) -> dict:
    e, panel, path = f.entry, f.panel, f.path
    kind = kind_for(e.mime, e.name)
    first = path[0] if path else None
    category = category_for(first) if first else None
    if category is None:
        if first:
            category = "other"
        else:  # file sitting directly in the panel (or root) folder
            category = {"form": "forms", "photo": "photos", "video_file": "photos", "slides": "slides"}.get(kind, "other")
    if category == "announcements":
        kind = "announcement"
    album = " / ".join(path[1:]) if (category == "photos" and len(path) > 1) else None

    # ---- title / date from the file name
    stem = _COPY_PREFIX.sub("", strip_ext(e.name))
    stem = _COPY_SUFFIX.sub("", stem)
    pinned = bool(_PINNED.search(stem))
    stem = _PINNED.sub(" ", stem)
    expires = None
    for mu in _UNTIL.finditer(stem):
        expires = date_from_text(mu.group(2), keyword_lang(mu.group(1)))[0]
        # a bulletin post keeps an undated "(until further notice)" / "(hasta 20 personas)" in its headline; any
        # other file drops it as before (a flyer's "(until 5pm)" must not become the event's start time)
        if expires or kind != "announcement":
            stem = stem[: mu.start()] + " " + stem[mu.end():]
            break
    publish = None
    if kind == "announcement":
        for mf in _FROM.finditer(stem):
            publish = date_from_text(mf.group(2), keyword_lang(mf.group(1)))[0]
            if publish:                  # "(from 2027-02-01)" — never "(from the Chair)"
                stem = stem[: mf.start()] + " " + stem[mf.end():]
                break
    ndate, nend, rest, explicit_day = name_date_range(stem)
    if ndate and not explicit_day:
        # Only "Month YYYY" — that IS the distinguishing part ("March 2026 Committee Meeting",
        # "November December 2025"), so it stays in the title; the date still sorts the item.
        title = _drop_repeated_year(tidy(stem))
    else:
        title = tidy(rest) or tidy(stem)

    # a magazine's front cover (cover_of — the rules above it): its own title and album, by rule, in both languages
    cover, cover_note = cover_of(category, kind, path, e.name)
    generic = not cover and kind in ("photo", "video_file") and is_generic_media_name(rest)
    if generic:
        label = album or (path[-1] if path else None) or ("Video" if kind == "video_file" else "Photo")
        label = label[:1].upper() + label[1:]
        title = f"{label} #{f.seq}" if f.seq else label
    if cover:
        cover_lang = "en" if cover["pub"] == "gv" else "es"
        album = cover_album(cover, "en")
        title = cover_title(cover, cover_lang) or tidy(stem) or tidy(strip_ext(e.name)) or e.name

    booth = None
    if category == "booth":
        # A file of the booth display: its name says how it is shown (scripts/sync/booth_names.py — imported here,
        # not at the top, because it reuses this module's name helpers). build_data puts it in data/site/booth.json
        # and in no other site file; nothing above made it a bulletin post, an album or a flyer's event.
        from .booth_names import parse_booth_name
        booth = parse_booth_name(e.name, e.mime, path)
        title = booth["title"] or tidy(_COPY_PREFIX.sub("", strip_ext(e.name))) or e.name

    extra: dict = {
        "file_id": e.id, "mime": e.mime, "name": e.name,
        "panel": panel.number, "panel_label": panel.label,
        "path": list(path), "album": album,
        **urls_for(e.id, e.mime, has_thumb=not e.unresolved_shortcut),
        "is_image": e.mime.startswith("image/"), "is_video": e.mime.startswith("video/"),
        "is_pdf": e.mime == "application/pdf" or e.name.lower().endswith(".pdf"),
        "file_type": file_type_label(e.mime, e.name),
        "folder_id": f.chain[-1] if f.chain else None,
        "folder_url": f"https://drive.google.com/drive/folders/{f.chain[-1]}" if f.chain else None,
        "folder_chain": list(f.chain),
        "modified_text": e.modified_text,
        "size_bytes": e.size, "duration_sec": e.duration_sec,
        "shortcut_id": e.shortcut_id, "generic_name": generic or None,
        "cover": cover,
        # a General Service Conference folder's file: its Conference's number ("77gsc" → 77; none without one —
        # gsc_number): the Documents page's type "gsc-77" (round 46)
        "gsc": gsc_number(first) if category == "gsc" and first else None,
    }

    # ---- date: name date > photo taken time > created (API) > modified (listing) > first_seen (merge) — what the
    # listing says only when it can be true (plausible_day: "12/31/79", a camera's 1970 is no date)
    today = local_today()
    created, modified, taken = (plausible_day(v, today) for v in (e.created, e.modified, e.taken))
    listing_date = created or modified
    if cover and cover["year"]:
        # a magazine cover: the first day of its issue ("GV_2026-11" → 2026-11-01, La Viña's issue 06 → 2026-11-01),
        # or January 1 of its year when its month is unknown — never when the scan was uploaded or changed
        date = f"{cover['key']}-01" if cover["key"] else f"{cover['year']}-01-01"
    elif category == "flyers":
        date = listing_date or None     # a flyer's name date is the EVENT date, not when it was posted
        # a camera / WhatsApp / screenshot name ("WhatsApp Image 2026-10-17 at 6.33.16 PM", "IMG_20261017_183316"):
        # its date is when the picture was taken, not the event's — no event (the file stays on the Documents page).
        # A date written FIRST ("2026-10-17 IMG_1234", "October 17, 2026 7 PM", "17 de octubre de 2026 a las 7 pm" —
        # any form date_from_text reads) was put there on purpose; a camera's own "20261017_183316" was not.
        dated_first = _norm(stem).endswith(_norm(rest)) and not re.match(r"\s*\d{8}(?!\d)", stem)
        capture_name = bool(_norm(rest)) and is_generic_media_name(rest) and not dated_first
        if ndate and explicit_day and not capture_name:
            called_off = bool(_CANCELLED_MARK.search(rest))
            t_start, t_end, no_time, t_zone = extract_time_zone(_CANCELLED_MARK.sub(" ", rest) if called_off else rest)
            loc, no_loc = extract_location(no_time)
            if called_off:
                extra["event_cancelled"] = True
            extra.update({
                "event_date": ndate, "event_title": tidy(no_loc) or title,
                # a range of days in the name ("Assembly March 14 - 16, 2027"): its last day (build_data.flyer_events)
                "event_end_date": nend if nend and nend > ndate else None,
                "event_time": t_start, "event_end_time": t_end, "event_location": loc,
                # the time's own zone ("12 p. m. (hora del Este)"); without one the time is Central
                "event_tz": t_zone if t_start else None,
            })
        elif ndate and not capture_name:
            extra["event_month"] = ndate[:7]
    elif kind == "photo":
        date = ndate or (taken[:10] if taken else None) or listing_date
    else:
        # a scheduled bulletin post without a date in its name is dated the day it goes up
        date = ndate or publish or listing_date

    if kind == "announcement":
        extra.update({"body_md": "", "expires": expires, "pinned": pinned, "publish": publish})
    elif pinned:
        extra["pinned"] = True
    if booth is not None:
        # + when Drive last saw it changed (an exact time with GOOGLE_API_KEY, else the day): with its size, the
        # stamp of data/site/booth.json that tells the build's media copy a new version from the one it has
        extra.update({"booth": booth, "modified": modified})

    if _SPANISH_ITEM_RE.match(e.name):
        extra["doc_lang"] = "es"

    tags = []
    if panel.number:
        tags.append(f"panel-{panel.number}")
    tags.append(re.sub(r"[^a-z0-9]+", "-", extra["file_type"].lower()).strip("-"))

    url = extra["view_url"]
    image = extra["thumb_url"]
    if kind == "announcement" and not (extra["is_image"] or extra["is_pdf"]):
        image = None  # text announcements: a screenshot of a doc page is not a useful picture
    prior = lang_prior(path, e.name)
    item = make_item(
        id=f"drive:{e.id}", source=SOURCE, kind=kind, url=url, title=title,
        # a cover is in its magazine's language (Grapevine English, La Viña Spanish) — never guessed from its name
        lang=cover_lang if cover else detect_language(title, prior) if not generic else prior,
        date=date, image=image, tags=tags, category=category,
        extra={k: v for k, v in extra.items() if v is not None or k in (
            "panel", "panel_label", "album", "download_url", "thumb_url", "image_url")},
    )
    if cover_note:
        # a cover read with a correction / not read: counted in stats (main takes it off — never stored, never named)
        item["_cover_note"] = cover_note
    return item


# --------------------------------------------------------------------------- announcement bodies
def _decode(data: bytes, cut: bool = False) -> str:
    """Bytes of a .txt/.md upload → str (UTF-8 with/without BOM, UTF-16 with BOM, or Windows-1252).
    cut = the download stopped at its cap: a UTF-8 character split there is left out (the text is not read
    as Windows-1252 because of it)."""
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", "replace")
    try:
        if cut:
            return codecs.getincrementaldecoder("utf-8-sig")().decode(data, final=False)
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", "replace")


def docx_to_text(data: bytes) -> str:
    """Tiny .docx reader (paragraph text only) — no extra dependency. Zip-bomb safe: a file with more than
    MAX_DOCX_ENTRIES parts, or whose parts would unpack to more than MAX_DOCX_UNZIPPED bytes, is refused
    (ValueError) before anything is unpacked, and the text part is read no further than that."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        parts = z.infolist()
        if len(parts) > MAX_DOCX_ENTRIES:
            raise ValueError(f"{len(parts)} parts inside (at most {MAX_DOCX_ENTRIES})")
        if sum(max(0, p.file_size) for p in parts) > MAX_DOCX_UNZIPPED:
            raise ValueError(f"it would unpack to more than {MAX_DOCX_UNZIPPED // 1_000_000} MB")
        with z.open("word/document.xml") as f:
            raw = f.read(MAX_DOCX_UNZIPPED + 1)
        if len(raw) > MAX_DOCX_UNZIPPED:
            raise ValueError(f"its text part unpacks to more than {MAX_DOCX_UNZIPPED // 1_000_000} MB")
        xml = raw.decode("utf-8", "replace")
    paras = []
    for p in re.findall(r"(?s)<w:p[ >].*?</w:p>", xml):
        p = re.sub(r"<w:tab/>", "\t", p)
        p = re.sub(r"<w:br[^>]*/>", "\n", p)
        bullet = "* " if "<w:numPr>" in p else ""
        text = html.unescape("".join(re.findall(r"(?s)<w:t(?:\s[^>]*)?>(.*?)</w:t>", p)))
        paras.append(bullet + text if text.strip() else "")
    return "\n\n".join(paras)


def normalize_body(text: str, title: str) -> str:
    """Plain text → tidy Markdown-ish body: no BOM, LF newlines, ≤1 blank line between paragraphs."""
    t = (text or "").lstrip("﻿").replace("\r\n", "\n").replace("\r", "\n").replace(" ", " ")
    t = t.replace("​", "")
    lines = [re.sub(r"[ \t]+$", "", ln) for ln in t.split("\n")]
    out: list[str] = []
    for ln in lines:
        if not ln.strip():
            if out and out[-1] != "":
                out.append("")
            continue
        out.append(re.sub(r"(?<=\S)[ \t]{2,}", " ", ln))
    while out and out[-1] == "":
        out.pop()
    # Google Docs bodies often repeat the headline as the first line.
    if out and _norm(out[0].lstrip("# ")) == _norm(title):
        out = out[1:]
        while out and out[0] == "":
            out.pop(0)
    body = "\n".join(out).strip()
    if len(body) > MAX_BODY_CHARS:
        body = body[:MAX_BODY_CHARS].rsplit("\n", 1)[0] + "\n\n…"
    return body


def body_url(fid: str, mime: str, name: str) -> str | None:
    """Where to download an announcement's text; None for PDFs/images (the file itself is the message)."""
    low = name.lower()
    if mime == "application/vnd.google-apps.document":
        return f"https://docs.google.com/document/d/{fid}/export?format=txt"
    if mime.startswith("text/") or low.endswith((".txt", ".md", ".markdown", ".docx")) or "wordprocessingml" in mime:
        return f"https://drive.google.com/uc?export=download&id={fid}"
    return None


def fetch_body(http, fid: str, mime: str, name: str, what: str = "announcement") -> str | None:
    """Text of an announcement file (or a booth message: `what` names it in the log), or None when it cannot be
    read (then the old body is kept)."""
    url = body_url(fid, mime, name)
    if url is None:
        return ""
    low = name.lower()
    docx = "wordprocessingml" in mime or low.endswith(".docx")
    r = http.get(url, stream=True)        # streamed: the download stops at MAX_TEXT_DOWNLOAD (read_capped)
    try:
        if r is None or r.status_code != 200:
            log.warning("%s %r: could not download text (%s)", what, name, getattr(r, "status_code", "no response"))
            return None
        ctype = r.headers.get("Content-Type", "")
        if "text/html" in ctype and not mime.startswith("text/html"):
            # A sign-in / virus-scan page instead of the file.
            log.warning("%s %r: Drive returned an HTML page instead of the file", what, name)
            return None
        data, cut = read_capped(r, MAX_TEXT_DOWNLOAD)
    except Exception as ex:  # the connection broke mid-download
        log.warning("%s %r: could not download text: %s: %s", what, name, type(ex).__name__, ex)
        return None
    finally:
        if r is not None:
            try:
                r.close()
            except Exception:  # noqa: BLE001 — closing never matters
                pass
    if cut and docx:      # a cut-off .docx cannot be unzipped (a cut-off .txt / .md is read up to the cap)
        log.warning("%s %r: larger than %d MB — not read", what, name, MAX_TEXT_DOWNLOAD // 1_000_000)
        return None
    try:
        if docx:
            return docx_to_text(data)
        return _decode(data, cut)
    except Exception as ex:
        log.warning("%s %r: could not read text: %s", what, name, ex)
        return None


def fill_announcements(items: list[dict], prev_by_id: dict[str, dict], http) -> dict:
    """Download bodies for announcement items (reusing unchanged ones from the previous run)."""
    stats = Counter()
    for it in items:
        if it["kind"] != "announcement":
            continue
        ex = it["extra"]
        old = (prev_by_id.get(it["id"]) or {}).get("extra") or {}
        unchanged = old.get("body_md") and old.get("modified_text") and old.get("modified_text") == ex.get("modified_text")
        if body_url(ex["file_id"], ex.get("mime", ""), ex.get("name", "")) is None:
            ex["body_md"] = ""
            stats["file_only"] += 1
        elif unchanged:
            ex["body_md"] = old["body_md"]
            stats["reused"] += 1
        elif stats["fetched"] + stats["failed"] >= MAX_ANNOUNCEMENT_FETCHES:
            ex["body_md"] = old.get("body_md") or ""
            stats["deferred"] += 1
        else:
            text = fetch_body(http, ex["file_id"], ex.get("mime", ""), ex.get("name", ""))
            if text is None:
                ex["body_md"] = old.get("body_md") or ""
                stats["failed"] += 1
            else:
                ex["body_md"] = normalize_body(text, it["title"])
                stats["fetched"] += 1
        if ex["body_md"]:
            # the teaser rule of content/bulletin posts: links → their label, no # - ** __ ` ~~ marks (the home
            # page card and the feed show the summary as plain text)
            plain = markdown_to_text(ex["body_md"])
            it["summary"] = truncate(plain, 400)
            it["lang"] = detect_language(it["title"] + " " + plain[:600], it["lang"] if it["lang"] != "und" else "en")
    return dict(stats)


def fill_booth_texts(items: list[dict], prev_by_id: dict[str, dict], http,
                     budget: int = MAX_ANNOUNCEMENT_FETCHES) -> dict:
    """The text of the booth display's MESSAGE files (a .txt, .md, Google Doc or .docx in the booth folder) —
    fetched exactly like a bulletin post's body: the same download (fetch_body), the same tidying
    (normalize_body → extra.body_md) and the same reuse while a file is unchanged (its listing's
    modified_text), within what the bulletin posts left of the run's MAX_ANNOUNCEMENT_FETCHES (`budget`). A
    body that cannot be fetched keeps the last good one. extra.booth.text = the Markdown-light text the player
    shows (booth_names.message_text, at most 1200 characters; null when there is none — build_data then lists
    the file as a problem). A message whose name gives no language is shown in the language(s) of its text
    (text_langs). Messages switched off ("(off)", "_name") are not fetched."""
    from .booth_names import message_text   # here, not at the top: see build_item
    stats = Counter()
    for it in items:
        ex = it.get("extra") or {}
        booth = ex.get("booth")
        if it.get("category") != "booth" or not isinstance(booth, dict) or booth.get("kind") != "message" \
                or booth.get("off"):
            continue
        old = (prev_by_id.get(it["id"]) or {}).get("extra") or {}
        unchanged = old.get("body_md") and old.get("modified_text") and old.get("modified_text") == ex.get("modified_text")
        if unchanged:
            ex["body_md"] = old["body_md"]
            stats["reused"] += 1
        elif stats["fetched"] + stats["failed"] >= budget:
            ex["body_md"] = old.get("body_md") or ""
            stats["deferred"] += 1
        else:
            text = fetch_body(http, ex["file_id"], ex.get("mime", ""), ex.get("name", ""), what="booth message")
            if text is None:
                ex["body_md"] = old.get("body_md") or ""
                stats["failed"] += 1
            else:
                ex["body_md"] = normalize_body(text, it["title"])
                stats["fetched"] += 1
        booth["text"] = message_text(ex["body_md"]) or None
        if booth["text"] and not booth.get("langs"):
            booth["langs"] = text_langs(booth["text"], booth.get("title") or "")
    return dict(stats)


def text_langs(text: str, title: str = "") -> list[str]:
    """The language(s) a booth message is written in, for one whose name gives none: each paragraph with a few
    words is read on its own (translate.detect_language) — ["en"], ["es"], or ["en", "es"] for a message with a
    paragraph in each; the heading only when the text tells nothing; [] when nothing can be told (the message
    then shows in every language mode, like a picture)."""
    found: set[str] = set()
    for parts in (re.split(r"\n\s*\n", text or ""), [title]):
        for part in parts:
            plain = markdown_to_text(part)
            if len(re.findall(r"[^\W\d_]", plain)) < 12:      # too few words to tell
                continue
            lang = detect_language(plain, "und")
            if lang in ("en", "es"):
                found.add(lang)
        if found:
            break
    return [lang for lang in ("en", "es") if lang in found]


def check_forms(items: list[dict], http) -> dict:
    """Mark Google Forms that stopped accepting responses (extra.form_closed = True), so the site
    does not advertise a closed sign-up. One HEAD per form: Google redirects closed forms to
    /closedform and members-only forms to a sign-in page. (A form in the booth folder is never shown
    there — no request.)"""
    stats = Counter()
    for it in items:
        if it["kind"] != "form" or it.get("category") == "booth":
            continue
        r = http.head(it["url"], allow_redirects=False)
        loc = (r.headers.get("Location") or "") if r is not None else ""
        if r is None:
            stats["unknown"] += 1
            continue
        if "closedform" in loc:
            it["extra"]["form_closed"] = True
            stats["closed"] += 1
        elif "accounts.google." in loc or "ServiceLogin" in loc:
            it["extra"]["form_closed"] = False
            it["extra"]["form_signin_required"] = True
            stats["signin_required"] += 1
        elif r.status_code == 200 or "viewform" in loc:
            it["extra"]["form_closed"] = False
            stats["open"] += 1
        else:
            stats["unknown"] += 1
    return dict(stats)


# --------------------------------------------------------------------------- merge
def kept_date(p: dict, today: date, now: str) -> str | None:
    """The date of a row merge keeps without reading it again (its folder could not be read this run): its own,
    unless that cannot be a listing's day (plausible_day — the 2079-12-31 a run before the "12/31/79" fix stored)
    and its year is not written in its file name either; then the day the site first had it. A magazine cover's
    date is its issue's: kept as it is."""
    d = p.get("date")
    ex = p.get("extra") or {}
    if not d or ex.get("cover") or plausible_day(d, today):
        return d
    if str(d)[:4] in str(ex.get("name") or p.get("title") or ""):
        return d                                     # "1995 Assembly minutes.pdf", "2027-03-14 agenda.pdf": its name's
    return (p.get("first_seen") or now)[:10]


def merge(prev_items: list[dict], new_items: list[dict], uncertain: set[str],
          removed: dict | None = None) -> tuple[list[dict], dict]:
    """Drive is the source of truth: keep only what we saw, except items whose folder (or an
    ancestor folder) could not be read this run — those are kept untouched. A file that comes back within
    REMOVED_KEEP_DAYS of leaving (`removed`: drive.json's memory, removed_memory) keeps the `first_seen` and date
    it had — it is not new ("returned" in the stats)."""
    now = now_iso()
    today_d = local_today()
    today = today_d.isoformat()
    old = {i["id"]: i for i in prev_items if i.get("id")}
    gone_before = removed if isinstance(removed, dict) else {}
    out: dict[str, dict] = {}
    added = returned = 0
    for it in new_items:
        p = old.get(it["id"])
        if p:
            it["first_seen"] = p.get("first_seen") or now
            if not it.get("date"):
                # the last run's date — unless it cannot be one (plausible_day): a run before the "12/31/79" fix
                # stored 2079-12-31 for a file whose listing date is now rightly unknown; such a file gets the day
                # the site first had it. (A date the new run found — a cover's issue, a name's date — always wins.)
                it["date"] = plausible_day(p.get("date"), today_d) or it["first_seen"][:10]
            pe, ne = p.get("extra") or {}, it["extra"]
            for k in ("size_bytes", "duration_sec"):     # exact values known from an API run
                if ne.get(k) is None and pe.get(k) is not None:
                    ne[k] = pe[k]
            # A form whose check could not decide today (network hiccup) keeps yesterday's answer,
            # so a closed sign-up is not advertised again for a day.
            if it.get("kind") == "form" and "form_closed" not in ne and "form_closed" in pe:
                for k in ("form_closed", "form_signin_required"):
                    if k in pe:
                        ne[k] = pe[k]
        elif isinstance(gone_before.get(it["id"]), dict) and parse_iso(str(gone_before[it["id"]].get("first_seen"))):
            back = gone_before[it["id"]]                # back after it left: what the site had for it
            it["first_seen"] = str(back["first_seen"])
            it["date"] = it.get("date") or plausible_day(back.get("date"), today_d) or it["first_seen"][:10]
            returned += 1
        else:
            it["first_seen"] = now
            it["date"] = it.get("date") or today
            added += 1
        # Refresh last_seen at most weekly (like merge_items) so unchanged files don't churn git.
        prev_seen = parse_iso(p.get("last_seen")) if p else None
        fresh_seen = prev_seen is not None and datetime.now(timezone.utc) - prev_seen < timedelta(days=7)
        it["last_seen"] = p["last_seen"] if fresh_seen else now
        it["status"] = "ok"
        out[it["id"]] = it
    kept = dropped = 0
    for iid, p in old.items():
        if iid in out:
            continue
        chain = (p.get("extra") or {}).get("folder_chain") or []
        if any(fid in uncertain for fid in chain):
            # its folder could not be read → cannot tell if it was deleted: kept as it was — but with a day it can
            # have (kept_date: not the 2079-12-31 a run before the "12/31/79" fix stored)
            d = kept_date(p, today_d, now)
            out[iid] = p if d == p.get("date") else {**p, "date": d}
            kept += 1
        else:
            dropped += 1
    return sort_items(list(out.values())), {"new": added, "returned": returned, "removed": dropped,
                                            "kept_unverified": kept}


def removed_memory(prev_removed: Any, prev_items: list[dict], items: list[dict], today: date) -> dict:
    """data/raw/drive.json `removed` after this run: {id: {"first_seen", "date", "removed": day}} — every file of the
    last run that this run's list leaves out, and the ones remembered before that have not come back, for
    REMOVED_KEEP_DAYS after the day they left. Ids and dates only: nothing that names a file."""
    now_ids = {i["id"] for i in items if isinstance(i, dict) and i.get("id")}
    out: dict[str, dict] = {}
    for iid, r in (prev_removed.items() if isinstance(prev_removed, dict) else ()):
        try:
            left = date.fromisoformat(str((r or {}).get("removed"))[:10])
        except (AttributeError, ValueError):
            continue
        if iid not in now_ids and (today - left).days <= REMOVED_KEEP_DAYS:
            out[str(iid)] = {k: r.get(k) for k in ("first_seen", "date", "removed")}
    for p in prev_items:
        if isinstance(p, dict) and p.get("id") and p["id"] not in now_ids and p.get("first_seen"):
            out[p["id"]] = {"first_seen": p["first_seen"], "date": p.get("date"), "removed": today.isoformat()}
    return dict(sorted(out.items()))


# --------------------------------------------------------------------------- main
def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="python -m scripts.sync.drive", description=__doc__.split("\n")[0])
    ap.add_argument("--include-loose", action="store_true",
                    help="also include folders/files directly in the root (outside Panel folders)")
    ap.add_argument("--root", help="root folder id (default: config drive.root_folder_id)")
    ap.add_argument("--max-depth", type=int, default=6, help="sub-folder depth below a panel (default 6)")
    ap.add_argument("--max-minutes", type=float, default=15.0, help="time budget for listing folders")
    ap.add_argument("--max-folders", type=int, default=800, help="max folders listed per run")
    ap.add_argument("--no-api", action="store_true", help="ignore GOOGLE_API_KEY, use the public HTML view")
    ap.add_argument("--dry-run", action="store_true", help="print a summary, do not write data/raw/drive.json")
    args = ap.parse_args(argv)

    dcfg = load_config().get("drive") or {}
    root_id = (args.root or str(dcfg.get("root_folder_id") or "")).strip()
    include_loose = bool(args.include_loose or dcfg.get("include_loose_folders"))
    prev = load_raw(SOURCE)
    prev_items = prev.get("items") or []
    prev_by_id = {i["id"]: i for i in prev_items if i.get("id")}
    # Folders that looked empty on the last update although they held files (drive.json `empty_folders`:
    # folder id → since when; ids only, never names): looking empty again this run confirms it.
    empty_before = {str(k): str(v) for k, v in (prev.get("empty_folders") or {}).items()} \
        if isinstance(prev.get("empty_folders"), dict) else {}
    # the files that left the site in the last REMOVED_KEEP_DAYS (drive.json `removed`: ids and dates only)
    gone_before = prev.get("removed") if isinstance(prev.get("removed"), dict) else {}
    keep_state = {k: v for k, v in (("empty_folders", empty_before), ("removed", gone_before)) if v} or None

    if not root_id:
        save_raw(SOURCE, prev_items, ok=False, error="drive.root_folder_id is not set in config/site.yml",
                 stats=prev.get("stats"), extra=keep_state)
        return

    # Shortcut ids really resolved last time → no extra request needed. A shortcut that could not
    # be resolved is stored with file_id == shortcut_id; it is NOT cached, so it is retried.
    sc_cache = {}
    for i in prev_items:
        ex = i.get("extra") or {}
        sid, fid = ex.get("shortcut_id"), ex.get("file_id")
        if sid and fid and fid != sid:
            sc_cache[sid] = fid
    # each folder's files on the last update, at any depth below it (its id is in their folder_chain)
    had_files = Counter(f for i in prev_items if i.get("id")
                        for f in set((i.get("extra") or {}).get("folder_chain") or []))
    lister = DriveLister(use_api=not args.no_api, shortcut_cache=sc_cache, had_files=dict(had_files),
                         empty_before=empty_before, now=now_iso())
    log.info("listing Drive folder %s via %s (include_loose=%s)", root_id, lister.mode, include_loose)

    c = crawl(lister, dcfg, root_id=root_id, include_loose=include_loose, max_depth=args.max_depth,
              deadline=time.monotonic() + args.max_minutes * 60, max_folders=args.max_folders)

    if not c.root_ok:
        err = f"root folder unreadable: {c.root_error} — is it shared as 'Anyone with the link'?"
        log.error(err)
        if args.dry_run:
            print(err)
            return
        save_raw(SOURCE, prev_items, ok=False, error=err[:300],
                 stats={**(prev.get("stats") or {}), "requests": lister.requests_made}, extra=keep_state)
        return
    # What was not published: counted, never named — the run log of a public repository is public too
    if c.loose_skipped:
        log.info("%d entr%s outside the panel folders (not published)", c.loose_skipped,
                 "y" if c.loose_skipped == 1 else "ies")
    if c.depth_limited:
        log.info("%d folder(s) deeper than %d levels (not read — move their files up)", c.depth_limited, args.max_depth)

    items: list[dict] = []
    seen: dict[str, int] = {}
    take_date_notes()       # names of an earlier module of this run are not this source's
    date_notes: list[str] = []
    cover_notes: Counter = Counter()        # magazine covers read with a correction / not read (counted, never named)
    for f in c.found:
        it = None
        note = None
        try:
            it = build_item(f, dcfg)
            note = it.pop("_cover_note", None)
        except Exception as ex:  # one odd file must not break the run
            # not published, so not named (its message could quote the name): its folder and its id
            above = "/".join(([f.panel.folder_name] if f.panel.folder_name else []) + f.path) or "the root folder"
            log.warning("skipping a file in %s (https://drive.google.com/file/d/%s/view): %s", above, f.entry.id,
                        type(ex).__name__)
            continue
        finally:
            # a name whose numbers-only date could be read two ways ("Report 05-10-2026": read as May 10 —
            # common.py), said with the file's folders and name ("(until 05-10-2026)" quotes only the date) —
            # only for a file that is published (the notes of one that failed are dropped with it)
            notes = take_date_notes()
            if it is not None:
                where = "/".join(([f.panel.folder_name] if f.panel.folder_name else []) + f.path + [f.entry.name])
                date_notes += [line for n in notes if (line := f"{where}: {n}") not in date_notes]
        if it["id"] in seen:  # same file reachable twice (e.g. original + shortcut) → keep the original
            j = seen[it["id"]]
            if items[j]["extra"].get("shortcut_id") and not it["extra"].get("shortcut_id"):
                items[j] = it
            continue
        seen[it["id"]] = len(items)
        items.append(it)
        if note:
            cover_notes[note] += 1

    ann_stats = fill_announcements(items, prev_by_id, lister.http)
    # the booth display's messages share the bulletin's per-run download budget (bulletin posts first)
    booth_stats = fill_booth_texts(items, prev_by_id, lister.http, budget=MAX_ANNOUNCEMENT_FETCHES
                                   - ann_stats.get("fetched", 0) - ann_stats.get("failed", 0))
    form_stats = check_forms(items, lister.http)
    merged, mstats = merge(prev_items, items, c.uncertain, gone_before)

    # Folders that looked empty: their files are kept this run (merge: below an uncertain folder) and marked held
    # (save_raw `unconfirmed`); the folders that looked empty last time too and were read as empty again are
    # confirmed: their files go now (save_raw `confirmed` — not a suspicious drop). An entry of the last run that
    # this run could not look at stays until a run does — while files of it are still kept (a folder deleted
    # from the tree is forgotten).
    def below(fids) -> set[str]:
        return {i["id"] for i in merged if set((i.get("extra") or {}).get("folder_chain") or []) & set(fids)}
    confirmed_empty = {f for f in empty_before if f in c.empty_listed}
    gone_ids = {i["id"] for i in prev_items if i.get("id")} - {i["id"] for i in merged}
    confirmed_ids = {i["id"] for i in prev_items if i.get("id") in gone_ids
                     and set((i.get("extra") or {}).get("folder_chain") or []) & confirmed_empty}
    unconfirmed_ids = below(c.unconfirmed)
    now = now_iso()
    empty_folders = {f: empty_before.get(f) or now for f in c.unconfirmed}
    empty_folders.update({f: s for f, s in empty_before.items()
                          if f not in c.listed_ok and f not in c.unconfirmed and below([f])})

    live = [i for i in merged if i.get("status") == "ok"]
    albums = Counter(i["extra"].get("album") for i in live if i["extra"].get("album"))
    warnings = list(c.warnings) + date_notes
    if c.unreadable:
        warnings.append(f"{len(c.unreadable)} folder(s) could not be read — check their sharing settings")
    if c.unconfirmed:
        warnings.append(f"{len(c.unconfirmed)} folder(s) looked empty although they held files on the last update — "
                        f"their {len(unconfirmed_ids)} file(s) stay on the site until an update at least "
                        f"{HOLD_CONFIRM_HOURS} hours later confirms it")
    if confirmed_ids:
        warnings.append(f"{len(confirmed_empty)} folder(s) looked empty again — their {len(confirmed_ids)} file(s) "
                        "were removed")
    if not c.panels and root_id not in c.unconfirmed:
        warnings.append(f"no Panel folder >= {dcfg.get('min_panel')} found in the root folder")
    if lister.api_error:
        warnings.append(f"Drive API error (used the public view instead): {lister.api_error}")
    # the booth folder's files the booth display can never show: one note, so the Actions run summary lists them
    # (data/site/booth.json `problems` says why for each — build_data)
    from .booth_names import problem_of      # here, not at the top: see build_item
    cannot = sorted((i["extra"].get("name") or i["title"] for i in live
                     if i.get("category") == "booth" and problem_of(i["extra"].get("booth") or {})), key=str.casefold)
    if cannot:
        warnings.append(f"booth folder: {len(cannot)} file(s) the booth display cannot show — "
                        f"{', '.join(cannot[:4])}{', …' if len(cannot) > 4 else ''} "
                        "(data/site/booth.json → problems says why)")
    # magazine covers whose name was read with a correction, or could not be read: counted, never named (the
    # owner finds them on /photos/ — a cover without its month is titled after its file name)
    if cover_notes["unrecognized"]:
        warnings.append(f"magazine covers: {cover_notes['unrecognized']} file(s) whose name does not follow the pattern "
                        "GV_2027-01_January.jpg / LaVina_2027-01_Enero-Febrero.jpg — shown without their month")
    if cover_notes["fixed"]:
        warnings.append(f"magazine covers: {cover_notes['fixed']} file name(s) read with a correction (the number and "
                        "the month words disagree, the other magazine's name, a month number for La Viña's issue, or "
                        "a year that is not its year folder's)")
    covers_duplicate = duplicate_covers(live)
    if covers_duplicate:
        warnings.append(f"magazine covers: {covers_duplicate} issue(s) with more than one file (the same magazine and "
                        "month twice, e.g. a re-upload's \"(1)\") — each shows twice on /photos/")
    stats = {
        "mode": lister.mode if not lister.api_error else "html (api failed)",
        "root": c.root_title,
        "panels": [p["label"] for p in c.panels],
        "panel_folders": c.panels,
        "include_loose": include_loose,
        # what is NOT published is counted, never named (in the run log neither)
        "loose_skipped": c.loose_skipped,
        "skipped_panels": sorted(set(c.skipped_panels)),
        "folders": len(c.listed_ok),
        "files": len(live),
        "fetched": len(items),
        **mstats,
        "by_category": dict(Counter(i.get("category") for i in live).most_common()),
        "by_kind": dict(Counter(i.get("kind") for i in live).most_common()),
        "albums": dict(albums.most_common(40)),
        # the magazines' front covers (cover_of): how many are on the site, and of this run's, how many names were
        # read with a correction / could not be read, and how many issues have more than one file
        "covers": sum(1 for i in live if i["extra"].get("cover")),
        "covers_unrecognized": cover_notes["unrecognized"],
        "covers_fixed": cover_notes["fixed"],
        "covers_duplicate": covers_duplicate,
        "events_from_flyers": sum(1 for i in live if i["extra"].get("event_date")),
        "excluded": len(c.excluded),
        "excluded_by_reason": dict(Counter(c.excluded).most_common()),
        "unreadable_folders": len(c.unreadable),
        "unconfirmed_folders": len(c.unconfirmed),
        "depth_limited": c.depth_limited,
        "shortcuts_resolved": lister.html.shortcuts_resolved,
        "announcements": ann_stats,
        "forms": form_stats,
        "requests": lister.requests_made,
        "truncated": c.truncated,
        "warnings": warnings,
    }
    if booth_stats:      # only when the booth folder holds messages: {"fetched", "reused", "failed", "deferred"}
        stats["booth_texts"] = booth_stats
    if root_id in c.unconfirmed:
        # the whole tree looked empty (nothing was read): the panel folders are the last update's, so the site's
        # "Open Drive folder" buttons (status.json → driveInfo) keep pointing at the panel meanwhile
        old = prev.get("stats") or {}
        stats.update({k: old[k] for k in ("panels", "panel_folders") if k in old})
    log.info("drive: %d items (%d new, %d back after they left, %d removed, %d kept from unreadable folders) from %d "
             "folders; %s", len(live), mstats["new"], mstats["returned"], mstats["removed"], mstats["kept_unverified"],
             len(c.listed_ok), stats["by_category"])
    for w in warnings:
        log.warning(w)

    if args.dry_run:
        print(json.dumps(stats, ensure_ascii=False, indent=1))
        for it in merged[:3]:
            print(json.dumps(it, ensure_ascii=False, indent=1))
        return
    removed = removed_memory(gone_before, prev_items, merged, date.fromisoformat(site_day(now)))   # (Central)
    save_raw(SOURCE, merged, ok=True, stats=stats, unconfirmed=unconfirmed_ids, confirmed=confirmed_ids,
             extra={k: v for k, v in (("empty_folders", empty_folders), ("removed", removed)) if v} or None)


if __name__ == "__main__":
    raise SystemExit(run_module(SOURCE, main))
