"""Magazine articles from AA Grapevine (English) and La Viña (Spanish) → data/raw/articles.json

How it works (every day, politely — both sites ask for 5 s between requests):

1. HUBS. Fetch each magazine's "current issue" page (config sources.<pub>.magazine_hub):
       https://www.aagrapevine.org/magazine      (monthly; article URLs /magazine/2026/oct/<slug>)
       https://www.aalavina.org/la-revista       (bimonthly; /revista/septiembre-octubre-2026/<slug>, and since
                                                  January–February 2027 glued: /revista/enerofebrero-2027/<slug>)
   La Viña's issue is keyed by its first month ("2027-01"); the glued form is read only from two FULL month
   names, the second the month after the first (_glued_pair, round 49).
   The hub's table of contents already shows, for each story: title, "By: Jake B. | Cheyenne,
   Wyoming", a one/two-sentence public teaser and a 600×400 card image. The hub header gives the
   issue label ("October 2026"), the issue theme ("Loneliness"), its blurb and a wide 3:2 hero banner
   (the issue's `image` — not its cover: §3, COVERS). The
   "In Every Issue" box links the departments (Letter from the Editor, Dear Grapevine, …).
   If a hub fails or shows no articles, the home page (and /revista-2 for La Viña) is tried.

2. ARCHIVE. Both sites list every story newest first, 10 per page, with the issue label, topic,
   byline ("By: Jake B. | Cheyenne, Wyoming" / "Por: Victor R. | Grand Prairie, Texas") and subtitle:
       https://www.aagrapevine.org/archive?page=N      https://www.aalavina.org/archivo?page=N
   The FIRST run walks back until a page's oldest story is older than today − --backfill-days
   (default 120) or --archive-pages (default 20 per publication) is reached; an interrupted backfill
   resumes where it stopped (envelope `archive_state`). After that a daily run reads until it is past
   the newest issue AND the one before it (a row of an older issue appears) and then stops at the first
   page whose stories were all known before this run — about 4-7 requests per publication. The archive
   is sorted by publish date and the next issue carries a future date (October stories are dated
   Oct 1 but go online mid-September), so an Online Exclusive posted after the next issue went online
   is listed BELOW that issue's whole block; stopping at the first known page would never reach it.
   If the site's page links
   break (a page offering "Next" lists only stories already read earlier in the same run) the walk stops
   with an error instead of reading the same page 20 times, and a backfill that would have to resume
   deeper than backfill_page_limit() (6 pages per month of --backfill-days) is given up. This fills the 60/90-day
   "published writers" spotlight (build_data.py → data/site/spotlight.json) with the issues before
   the current one. Stories older than the backfill window are not added. Back-catalog issues are
   not "news" (build_data keeps them out of What's New) and get no local thumbnail unless the writer
   is from Texas (spotlight card) — the repository stays small.
   An issue that is not out yet prints NO issue label — not in the archive (" |  Nuevos"), not on its pages
   (" |  Nuevos | En cada edición") — so its stories' issue comes from their address alone. A page whose
   stories are listed but whose addresses name no readable issue is reported as such (round 49: La Viña's
   glued "/revista/enerofebrero-2027/…" read as "lists no stories (layout changed?)" from December 9, 2026).
   The next issue's stories go online in the archive days before the hub lists them (Grapevine's January 2027
   from December 8, 2026, while the hub still showed December). Each issue newer than the magazine's newest
   hub issue (at most two issues ahead) gets an `issues` entry of its own, {key, publication, label,
   source: "archive"} (archive_issues — after the archive step, also under --no-archive), only so its cover
   is read (§3, COVERS); its stories stay back catalog (not news, no local thumbnails but Texas writers')
   until a hub lists the issue — that day the entry becomes a hub entry, keeping its cover.

3. DETAILS. Each article page is fetched ONCE (cap --max-details, default 40/run, so a new issue is
   complete within a day or two) to read: the "October 2026 | Loneliness | Our Personal Stories"
   line (issue / topic / section), author, subtitle (editor's one-line summary), whether the full
   text is public (paywalled pages show "WANT TO CONTINUE READING? You must have an active online …
   subscription" / "¿desea continuar leyendo?") and an "Online Exclusive" marker. Pages that were
   fetched but are missing fields are retried at most 3 times, a week apart. An article counts as
   removed ("gone") only after two 404/410 answers at least a week apart, and never while the
   current issue hub (or the archive) still lists it.
   Stories inside the backfill window whose listing showed no author or no place (La Viña's listing
   sometimes has no byline) are fetched FIRST, under their own cap (--max-byline-details, default
   60/run), so the spotlight knows where every writer is from; a page that simply has no place
   ("By: Anonymous") is not asked again. Of the rest, stories by Texas writers come first (their
   spotlight cards want the section and thumbnail), then the newest issues.

   COVERS. Neither magazine shows its portrait front cover anywhere a logged-out visitor can see it
   except on the editor's letter ("Letter from the Editor" /magazine/2026/nov/letter-editor-november-2026,
   "Carta de Bienvenida" /revista/noviembre-diciembre-2026/carta-de-bienvenida): its page picture is the
   full-size cover (2000 × ~2860 px). The hub's issue picture is a wide 3:2 hero banner, the issue page
   (/magazine-issue/…, /edicion-de-revista/…) is behind the log-in, and og:image is the site logo —
   none of them is a cover. So the editor's letter of every issue in `issues` (seen on a hub, or newer and
   known from the archive — §2) that has no cover yet is
   read before any other story page, outside --max-details (the day both magazines put up a new issue,
   ~60 new stories arrive at once, and the letter — linked from the "In Every Issue" box, after the story
   cards — waited behind the 40-page cap: La Viña's November–December 2026 had no cover after the run of
   October 16, 2026). Its picture becomes the issue's `cover` (a ≤ 480 px local WebP,
   like the story thumbnails) only when it is portrait — taller than COVER_MIN_RATIO × its width, as
   the page declares it and as downloaded — so a banner is never taken for a cover. A letter page
   without a portrait picture is asked again once a day (COVER_RETRY_HOURS), at most COVER_TRIES times
   per issue; each retry downloads the page picture afresh, even when the letter's earlier landscape
   picture is stored as its card thumbnail under the cover's file name (the cover then takes that
   file's place). A letter whose own thumbnail is already a portrait picture costs no request
   (adopt_covers). Once the cover is found, cover_tries / cover_checked are dropped (set_cover).
   A cover taken from the letter page also keeps the publisher's full-size picture: cover_src (its absolute
   https address) and cover_size ([width, height] as the page declares it, when it does) — round 49: the
   "A magazine cover is missing" issue names that picture for the committee's Drive covers archive. A cover
   adopted from the letter's own thumbnail keeps neither. An archive entry that becomes a hub entry without a
   cover starts its tries afresh (they may have run out before the issue was out).
   --no-details reads no letter either.

COPYRIGHT: we NEVER store article body text — only the title, the publisher's own public teaser /
subtitle, author byline and links back to the official page. Card images are hot-linked from the
official site (not copied); only when an article has no card-size image, and for each issue's front
cover, is a small local WebP thumbnail (≤ 480 px) made in src/assets/cache/articles/, with its 256 px list copy
"<name>.sm.webp" next to it (the lists show it small — local_thumb, small_copies).

Item (docs/DATA_SCHEMA.md): source grapevine|lavina, kind article, category gv|lv, id
"<pub>:<issue_key>:<slug>" (department slugs like "discussion-topic" repeat every month).
    extra = publication, issue_label, issue_key, issue_date, issue_theme, issue_url, topic, section,
            author, author_location, subtitle, teaser, free, online_exclusive, department
`date` = first day of the issue month — except that magazines go online BEFORE their cover month
(the October issue is online mid-September), so a future issue date is replaced by the day we first
saw the article (the best-known online publish date; its day in Central time, the site's). extra.issue_date
always holds the cover date.

The envelope also carries `issues`: {"gv:2026-10": {label, theme, description, image, url, …}} so the
site can show the current covers/themes (issues seen on a hub — `hub`, `seen` —, and the newer issues known
only from the archive — `source: "archive"`, §2; older back-catalog issues found in the archive have no entry),
`detail_state` (retry bookkeeping) and `archive_state` (docs/DATA_SCHEMA.md).

Run:  python -m scripts.sync.articles [--max-details 40] [--max-byline-details 60] [--max-seconds 480]
                                      [--archive-pages 20] [--backfill-days 120] [--no-archive]
                                      [--no-details] [--only gv|lv] [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import math
import re
import time
from datetime import datetime, timedelta, timezone
from io import BytesIO
from urllib.parse import parse_qs, urljoin, urlparse

from bs4 import BeautifulSoup

from .common import (CACHE_ASSETS, MONTHS, body_capped, clean_text, close_quietly, detect_lang, get_logger, load_config,
                     load_raw, make_item, merge_items, now_iso, response_text, run_module, save_raw, shared_session,
                     short_hash, site_day, truncate)
from .geo import classify_location
from .instagram import ensure_small_copy, save_small_copy, small_copy_path

SOURCE = "articles"
log = get_logger(SOURCE)

PUBS = {
    "gv": {"source": "grapevine", "lang": "en", "cfg": "grapevine", "base": "https://www.aagrapevine.org",
           "hub": "/magazine", "fallbacks": ["/"]},
    "lv": {"source": "lavina", "lang": "es", "cfg": "lavina", "base": "https://www.aalavina.org",
           "hub": "/la-revista", "fallbacks": ["/revista-2", "/"]},
}
EN_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
             "October", "November", "December"]
ES_MONTHS = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre",
             "Octubre", "Noviembre", "Diciembre"]
# (round 49) Full month names only — the halves of a glued pair ("enerofebrero", _glued_pair). Never the
# abbreviations of common.MONTHS ("ene", "dic", "mar" …): they hide inside ordinary words.
_FULL_MONTHS = {**{m.lower(): i + 1 for i, m in enumerate(EN_MONTHS)},
                **{m.lower(): i + 1 for i, m in enumerate(ES_MONTHS)}, "setiembre": 9}

GV_PATH_RE = re.compile(r"^/magazine/(20\d\d)/([a-z]{3,9})/([a-z0-9][a-z0-9_-]*)$", re.I)
LV_PATH_RE = re.compile(r"^/revista/([a-z0-9-]*20\d\d[a-z0-9-]*)/([a-z0-9][a-z0-9_-]*)$", re.I)
GENERIC_IMAGE_RE = re.compile(r"(?i)Grapevine_Logo|LaVina_Logo|aa-logo-clipart|/logo[^/]*\.(png|jpe?g|svg)")
PAYWALL_RE = re.compile(r"(?i)want to continue reading|must have an active online|desea continuar leyendo|"
                        r"debes tener una suscripci")
EXCLUSIVE_RE = re.compile(r"(?i)online[\s-]+exclusive|web[\s-]+exclusive|exclusiv[oa]\s+(?:en\s+l[ií]nea|web|digital)")
BYLINE_PREFIX_RE = re.compile(r"(?i)^\s*(?:by|por|par)\s*:?\s*")
THUMB_DIR = CACHE_ASSETS / "articles"
THUMB_QUALITY = 70           # WebP quality of the thumbnails and of their small list copies
THUMB_MAX_BYTES = 15 * 1024 * 1024   # a picture bigger than this gets no thumbnail (read no further: body_capped)
MAX_DETAIL_TRIES = 3
RETRY_DAYS = 7

# Archive listings (newest first, 10 stories per page; ?page=0 is the plain path).
ARCHIVE_PATHS = {"gv": "/archive", "lv": "/archivo"}
BACKFILL_DAYS = 120          # first run: walk back this far (covers the 60/90-day spotlight + a margin)
ARCHIVE_PAGES = 20           # max archive pages per publication per run
BYLINE_DETAILS = 60          # max article pages fetched per run only to learn a missing author/place
# "In Every Issue" departments by slug ("letter-editor-october-2026", "cartas-del-lector") — the archive
# has no "In Every Issue" box, so a new back-catalog record is flagged by its slug until its page is read.
DEPARTMENT_SLUG_RE = re.compile(
    r"^(?:letter-editor|letter-from-the-editor|dear-grapevine|aa-news|discussion-topic|at-wits-end|wits-end|"
    r"carta-de-bienvenida|cartas-del-lector|noticias|tema-de-discusion(?:-para-reuniones)?|humor|"
    r"acerca-del-alcoholismo|alcoholism-(?:at-)?large)(?:-[a-z]+(?:-[a-z]+)?-20\d\d)?(?:-\d+)?$")
EVERY_ISSUE_RE = re.compile(r"(?i)in every issue|en cada (?:edici[oó]n|n[uú]mero)")
# The editor's letter of an issue — the one page that shows the portrait front cover (docstring §3, COVERS):
# "letter-editor-november-2026", "letter-editor", "carta-de-bienvenida", "carta-de-bienvenida-julioagosto-2026"
# by its address, or "Letter from the Editor" / "Carta de Bienvenida" (the hub's box says just "Bienvenida") by its title.
EDITOR_LETTER_SLUG_RE = re.compile(
    r"^(?:letter-editor|letter-from-the-editor|carta-de-bienvenida)(?:-[a-z]+(?:-[a-z]+)?-20\d\d)?(?:-\d+)?$")
EDITOR_LETTER_TITLE_RE = re.compile(r"(?i)^\s*(?:(?:letter from the editor|carta de bienvenida)\b|bienvenida\s*$)")
COVER_MIN_RATIO = 1.2        # a cover is portrait (2000 × 2857 → 1.43); the hub's hero banner is 3:2 landscape
COVER_RETRY_HOURS = 20       # a letter page without a portrait picture: asked again the next day …
COVER_TRIES = 7              # … at most this many times per issue


# --------------------------------------------------------------------------- small helpers
def _pub_base(pub: str) -> str:
    cfg = (load_config().get("sources", {}) or {}).get(PUBS[pub]["cfg"], {}) or {}
    return (cfg.get("base") or PUBS[pub]["base"]).rstrip("/")


def _hub_paths(pub: str) -> list[str]:
    cfg = (load_config().get("sources", {}) or {}).get(PUBS[pub]["cfg"], {}) or {}
    first = cfg.get("magazine_hub") or PUBS[pub]["hub"]
    return [first] + [p for p in PUBS[pub]["fallbacks"] if p != first]


def canonical(url: str) -> str:
    """https, lower-case host, no query/fragment/trailing slash."""
    p = urlparse(url.strip())
    host = p.netloc.lower()
    path = re.sub(r"/{2,}", "/", p.path).rstrip("/") or "/"
    return f"https://{host}{path}"


def pub_of_url(url: str) -> str | None:
    host = urlparse(url).netloc.lower()
    if host.endswith("aagrapevine.org"):
        return "gv"
    if host.endswith("aalavina.org"):
        return "lv"
    return None


def issue_from_url(url: str) -> tuple[str | None, str | None, str | None]:
    """→ (pub, issue_key 'YYYY-MM', slug) for article URLs; (None, None, None) otherwise. La Viña's issue is
    read from its address in both forms: "/revista/septiembre-octubre-2026/<slug>" and, since January–February
    2027, glued "/revista/enerofebrero-2027/<slug>" (issue_key_from_label) — the key of an issue that is not
    out yet comes from its address alone: its pages print no issue label (docstring §2). → the pub, a key
    (None when the address names no issue) and the slug."""
    pub = pub_of_url(url)
    path = urlparse(url).path.rstrip("/")
    if pub == "gv":
        m = GV_PATH_RE.match(path)
        if m:
            mo = MONTHS.get(m[2].lower())
            return "gv", (f"{m[1]}-{mo:02d}" if mo else None), m[3].lower()
    elif pub == "lv":
        m = LV_PATH_RE.match(path)
        if m:
            return "lv", issue_key_from_label(m[1].replace("-", " ")), m[2].lower()
    return None, None, None


def _glued_pair(word: str | None) -> int | None:
    """(round 49) La Viña glues the two month names of an issue in its addresses since January–February 2027
    ("/revista/enerofebrero-2027/…"; "julioagosto" and "noviembrediciembre" appeared in slugs before). → where the
    second name starts when the WHOLE word (any case) is two full month names, the second the month after the
    first ("enerofebrero" → 5, "setiembreoctubre" → 9), else None — never abbreviations ("decjan", "eneabr"),
    a pair that skips a month or wraps the year ("eneromarzo", "diciembreenero"), or an ordinary word that
    starts with a month ("Mayor", "Augustine", "julios")."""
    w = (word or "").lower()
    for i in range(3, len(w) - 2):            # both halves at least 3 letters ("may")
        first, second = _FULL_MONTHS.get(w[:i]), _FULL_MONTHS.get(w[i:])
        if first and second and second == first + 1:
            return i
    return None


def issue_key_from_label(label: str | None) -> str | None:
    """'October 2026' → '2026-10'; 'Septiembre / Octubre 2026' / 'septiembre octubre 2026' → '2026-09';
    La Viña's glued 'enerofebrero 2027' (also 'enerofebrero2027', any case) → '2027-01' — read only when no
    plain month name is there (round 49, _glued_pair), so every label read before keeps its key. The key is the
    FIRST month (La Viña is keyed by its first month); no year → None."""
    if not label:
        return None
    words = re.findall(r"[a-záéíóúñ]+|\d{4}", label.lower())
    months = [MONTHS[w] for w in words if w in MONTHS]
    if not months:
        months = [_FULL_MONTHS[w[:i]] for w in words if (i := _glued_pair(w))]
    years = [int(w) for w in words if w.isdigit() and 2000 <= int(w) <= 2100]
    if months and years:
        return f"{years[0]:04d}-{months[0]:02d}"
    return None


def label_from_key(pub: str, key: str | None) -> str | None:
    if not key:
        return None
    y, m = map(int, key.split("-"))
    if pub == "gv":
        return f"{EN_MONTHS[m - 1]} {y}"
    # La Viña is bimonthly (Jan/Feb, Mar/Apr, …): "Septiembre / Octubre 2026"
    if m % 2 == 1 and m < 12:
        return f"{ES_MONTHS[m - 1]} / {ES_MONTHS[m]} {y}"
    return f"{ES_MONTHS[m - 1]} {y}"


def _tidy_word(w: str) -> str:
    """One word of tidy_label: a lower-case month name capitalized, a glued pair split (round 49), else as printed."""
    if w.islower() and w in MONTHS:
        return w.capitalize()
    i = _glued_pair(w)
    return f"{w[:i].capitalize()} / {w[i:].capitalize()}" if i else w


def tidy_label(label: str | None) -> str | None:
    """Capitalize lower-case month names in a printed issue label — the archive listing sometimes prints
    "june 2026" where the magazine says "June 2026" ("septiembre / octubre 2026" → "Septiembre /
    Octubre 2026") — and split La Viña's glued pair the way the magazine prints it ("enerofebrero 2027" →
    "Enero / Febrero 2027", round 49). Everything else is kept exactly as printed. (A copy is in
    writers_archive.tidy_label: change both.)"""
    if not label:
        return label
    return re.sub(r"[^\W\d_]+", lambda m: _tidy_word(m.group(0)), label)


def _add_months(key: str, n: int) -> str:
    y, m = map(int, key.split("-"))
    m += n
    y += (m - 1) // 12
    return f"{y:04d}-{(m - 1) % 12 + 1:02d}"


def title_from_slug(slug: str) -> str:
    return re.sub(r"[-_]+", " ", slug).strip().capitalize()


def inline_text(el) -> str:
    """Text with inline elements glued ("<span>E</span>n" → "En") and blocks/<br> as spaces."""
    if el is None:
        return ""
    for br in el.find_all("br"):
        br.replace_with(" ")
    for b in el.find_all(["p", "li", "div", "h1", "h2", "h3", "h4", "blockquote"]):
        b.insert_after(" ")
    return clean_text(el.get_text(""))


# A word that ends small (or a "!", "?", "…") with a capital right after it: "espiritualHouston", "man!A" — but not a
# name written that way (McKinney, DeSoto, YouTube).
_GLUED_HEADING = re.compile(r"^(.{0,60}?[a-zà-öø-ÿ!?…])(?=[A-ZÀ-ÖØ-Þ¿¡])", re.S)
_CAMEL_NAME = re.compile(r"(?:^|[^\w])(?:Mc|Mac|De|La|Le|Du|Di|Van|You|Whats|Face|Pod|i|e)$")


def unglue_heading(text: str | None) -> str:
    """A department page's description ("Cartas del lector", "At Wit's End") starts with its first piece's heading,
    and both magazines' own pages run it into the words that follow it ("Hermandad espiritualHouston, Texas", "Drink
    specialA grasshopper walks into a bar."): their <meta> description drops the line break between the two. The
    heading gets its full stop back ("Hermandad espiritual. Houston, Texas"; after "!", "?" or "…" a space alone).
    Only the first place within 60 characters, never inside a name ("McKinney")."""
    t = clean_text(text)
    m = _GLUED_HEADING.match(t)
    if not m or _CAMEL_NAME.search(m.group(1)):
        return t
    head = m.group(1)
    return head + (" " if head[-1] in "!?…" else ". ") + t[len(head):]


def public_teaser(text: str, limit: int = 300) -> str:
    """The publisher's own public teaser, trimmed to whole sentences (≤ limit chars)."""
    t = clean_text(text)
    if not t:
        return ""
    if len(t) <= limit and re.search(r"[.!?…\"”’)]$", t):
        return t
    cut = t[:limit]
    ends = [m.end() for m in re.finditer(r"[.!?…][\"”’)]?(?=\s|$)", cut)]
    ends = [e for e in ends if e >= 40]
    if ends:
        return cut[:ends[-1]]
    # Drupal cut the teaser mid-word ("…going home to an empt"): drop the partial word, add "…".
    return truncate(t, min(limit, max(40, len(t) - 1)))


def parse_byline(text: str) -> tuple[str | None, str | None]:
    """'By: Jake B. | Cheyenne, Wyoming' → ('Jake B.', 'Cheyenne, Wyoming'); 'By: Anonymous' → ('Anonymous', None)."""
    t = BYLINE_PREFIX_RE.sub("", clean_text(text))
    if not t:
        return None, None
    parts = [clean_text(p) for p in t.split("|")]
    author = parts[0] or None
    loc = ", ".join(p for p in parts[1:] if p) or None
    return author, loc


def _meta(soup: BeautifulSoup, key: str) -> str:
    tag = soup.find("meta", attrs={"property": key}) or soup.find("meta", attrs={"name": key})
    return clean_text(tag.get("content")) if tag and tag.get("content") else ""


def _img_src(img, page_url: str) -> str | None:
    if img is None:
        return None
    src = img.get("src") or img.get("data-src") or ""
    if not src and img.get("srcset"):
        src = img["srcset"].split(",")[0].split()[0]
    if not src or src.startswith("data:"):
        return None
    url = urljoin(page_url, src)
    return None if GENERIC_IMAGE_RE.search(url) else url


# --------------------------------------------------------------------------- hub parsing
def parse_hub(html: str, page_url: str, pub: str) -> tuple[dict, list[dict]]:
    """→ (issue_info, cards). Each card: url, title, author, author_location, teaser, image, department."""
    soup = BeautifulSoup(html, "lxml")
    issue: dict = {}
    eyebrow = soup.select_one(".large-eyebrow")
    if eyebrow:
        issue["label"] = tidy_label(clean_text(eyebrow.get_text(" ")))     # (a glued "Enerofebrero 2027" split)
        region = eyebrow.find_parent(class_="main-region") or eyebrow.parent
        t = region.select_one(".field--name-field-issue-title") or region.find("h1")
        if t:
            issue["theme"] = clean_text(t.get_text(" "))
        for p in region.select("p.subcopy"):
            if p.find("a", href=re.compile(r"login|inicio-sesion")):
                a = p.find("a", href=True)
                dest = parse_qs(urlparse(a["href"]).query).get("destination", [None])[0]
                if dest:
                    issue["url"] = canonical(urljoin(page_url, dest))
                continue
            txt = clean_text(p.get_text(" "))
            if txt and "description" not in issue:
                issue["description"] = truncate(txt, 500)
        block = region.find_parent(class_=re.compile(r"taxonomy-term|views-row")) or region.parent
        img = block.select_one(".image-region img") if block else None
        if img is not None:
            issue["image"] = urljoin(page_url, img.get("src", "")) or None
    issue["key"] = issue_key_from_label(issue.get("label"))

    cards: dict[str, dict] = {}

    def add(card: dict) -> None:
        """Teaser cards are added first and win; later plain links only fill gaps."""
        u = card["url"]
        old = cards.get(u)
        if not old:
            cards[u] = card
            return
        for k, v in card.items():
            if v and not old.get(k):
                old[k] = v

    # 1) teaser cards in the table of contents
    for node in soup.select(".node--type-article.view-mode-teaser, .layout--article-teaser"):
        link = node.select_one(".read-more a[href]") or node.select_one("h3 a[href], h2 a[href]") \
            or node.find("a", href=True)
        if not link:
            continue
        url = canonical(urljoin(page_url, link["href"]))
        if pub_of_url(url) != pub or re.search(r"/(user|usuario|store|tienda|cart)\b", url):
            continue
        h = node.find(["h3", "h2", "h4"])
        author, loc = parse_byline(node.select_one(".author").get_text(" ")) if node.select_one(".author") else (None, None)
        body = node.select_one(".field--name-body")
        add({
            "url": url,
            "title": clean_text(h.get_text(" ")) if h else "",
            "author": author, "author_location": loc,
            "teaser": public_teaser(inline_text(body)) if body else "",
            "image": _img_src(node.select_one(".image-region img, img"), page_url),
            "department": False,
        })
    # 2) any other article links (the "In Every Issue" departments, home-page promos, …).
    #    Links into much older issues (e.g. La Viña's 2020 "historia modelo" sample) are not news.
    if issue.get("key"):
        oldest = _add_months(issue["key"], -6)
    else:  # fallback pages (home) have no issue header — use the calendar
        oldest = _add_months(datetime.now(timezone.utc).strftime("%Y-%m"), -8)
    for a in soup.find_all("a", href=True):
        url = canonical(urljoin(page_url, a["href"]))
        p, key, slug = issue_from_url(url)
        if p != pub or not key or (oldest and key < oldest):
            continue
        text = clean_text(a.get_text(" "))
        in_every = bool(a.find_parent(class_=re.compile(r"in[-_]every[-_]issue")))
        add({"url": url, "title": "" if text.lower() in ("read", "leer", "") else text,
             "department": in_every})
    return issue, list(cards.values())


# --------------------------------------------------------------------------- archive listing
def archive_url(base: str, pub: str, page: int) -> str:
    return f"{base}{ARCHIVE_PATHS[pub]}" + (f"?page={page}" if page else "")


def parse_archive(html: str, page_url: str, pub: str, skipped: list | None = None) -> tuple[list[dict], bool]:
    """One archive page → (rows, has_next_page). Row: url, slug, title, issue_key, issue_label (only
    when it agrees with the key), topic, author, author_location, subtitle, online_exclusive,
    department (slug looks like an "In Every Issue" department and there is no byline).
    The key comes from the story's address, else from the printed issue label — an issue that is not out yet
    prints none (" |  Nuevos"), so its stories have only their address. A story whose issue neither tells is
    left out; `skipped` (a list), when given, collects their addresses, so walk_archive can say that the
    stories ARE listed but their address cannot be read (round 49: La Viña's glued "/revista/enerofebrero-2027/…"
    read as "the archive page lists no stories (layout changed?)" for four days)."""
    soup = BeautifulSoup(html, "lxml")
    rows: list[dict] = []
    seen: set[str] = set()
    for node in soup.select(".views-row"):
        card = node.select_one("[class*='node--type-']") or node
        link = card.select_one("h3 a[href], h2 a[href]") or card.find("a", href=True)
        if not link:
            continue
        url = canonical(urljoin(page_url, link["href"]))
        if pub_of_url(url) != pub or url in seen:
            continue
        _p, key, slug = issue_from_url(url)
        label, topic, exclusive = None, None, False
        line = card.select_one(".article-publication-date")
        if line:
            rest = []
            for part in (clean_text(x) for x in line.get_text(" ").split("|")):
                if not part:
                    continue
                if EXCLUSIVE_RE.search(part):
                    exclusive = True
                elif label is None and issue_key_from_label(part):
                    label = tidy_label(part)
                else:
                    rest.append(part)
            topic = rest[0] if rest else None
        if not key and label:          # a story URL outside /magazine/<y>/<m>/ — trust the printed issue
            key = issue_key_from_label(label)
            slug = urlparse(url).path.rstrip("/").rsplit("/", 1)[-1].lower()
        if not key or not slug:
            if skipped is not None and url not in skipped:
                skipped.append(url)
            continue
        by = card.select_one(".article-author, .author")
        author, loc = parse_byline(by.get_text(" ")) if by else (None, None)
        sub = card.select_one(".article-subtitle")
        seen.add(url)
        rows.append({
            "url": url, "slug": slug, "title": clean_text(link.get_text(" ")),
            "issue_key": key, "issue_label": label if label and issue_key_from_label(label) == key else None,
            "topic": topic, "author": author, "author_location": loc,
            "subtitle": inline_text(sub) if sub else "", "online_exclusive": exclusive,
            "department": bool(DEPARTMENT_SLUG_RE.match(slug)) and not author,
        })
    has_next = soup.select_one("a[rel='next'], .pager__item--next a[href]") is not None
    return rows, has_next


def merge_listing(rec: dict, row: dict, new: bool) -> bool:
    """Fold an archive row into a record. Known records only get their GAPS filled (the hub card and
    the article page are richer); a new record takes everything. → True if the record changed."""
    changed = False
    for k in ("title", "author", "author_location", "subtitle", "topic", "issue_label"):
        v = row.get(k)
        if v and not rec.get(k):
            rec[k] = v
            changed = True
    if row.get("online_exclusive") and not rec.get("online_exclusive"):
        rec["online_exclusive"] = True
        changed = True
    if new:
        rec.update({"issue_key": row["issue_key"], "slug": row["slug"], "department": row.get("department", False)})
        changed = True
    return changed


def _lacks_byline(rec: dict) -> bool:
    """A story (not a department) whose author or place we do not know yet."""
    if rec.get("department") or EVERY_ISSUE_RE.search(str(rec.get("section") or "")):
        return False
    return not rec.get("author") or not rec.get("author_location")


def _texas_writer(rec: dict) -> bool:
    """The writer's place is in Texas (Area 65 or elsewhere) — a card in the published-writers spotlight."""
    return classify_location(rec.get("author_location")).get("scope") in ("neta65", "texas")


def _wants_thumb(rec: dict, issues: dict) -> bool:
    """Local thumbnails (≈20 KB each, committed to git) for stories of issues seen on a hub — as
    before — but for back-catalog stories from the archive only when the writer is from Texas (they
    appear as cards in the spotlight); the other ~25 stories per old issue are text-only links.
    An issue known only from the archive (round 49, archive_issues: source "archive") is no hub issue here: its
    ~25-30 stories get the hub's hot-linked card pictures the day a hub lists them, and a thumbnail made before
    would stay in git unused. (Its editor's letter still gives the cover: cover_from_letter.)"""
    iss = issues.get(f"{rec.get('publication')}:{rec.get('issue_key')}")
    if iss is not None and not (isinstance(iss, dict) and iss.get("source") == "archive"):
        return True
    return _texas_writer(rec)


def _issue_day(rec: dict) -> str:
    key = rec.get("issue_key") or ""
    return f"{key}-01" if re.fullmatch(r"\d{4}-\d{2}", key) else ""


def _needs_byline(state: dict | None, rec: dict, window_day: str) -> bool:
    """Fetch the article page once to learn a missing author/place — only inside the backfill window
    (the spotlight shows at most 90 days), and never again after a successful read."""
    if not _lacks_byline(rec) or not _issue_day(rec) or _issue_day(rec) < window_day:
        return False
    if not state:
        return True
    if state.get("gone") or state.get("ok") or state.get("byline_at"):
        return False
    if state.get("tries", 0) >= MAX_DETAIL_TRIES:
        return False
    return _days_since(state.get("at"), datetime.now(timezone.utc)) >= RETRY_DAYS


def backfill_page_limit(args) -> int:
    """The deepest archive page an unfinished backfill may resume at before it is given up. The live
    archives hold 10 stories a page and at most ~40 new stories a month (Grapevine; La Viña fewer), so
    6 pages per month of --backfill-days is a wide margin (120 days → 24; GV needed 17, LV 7) — and
    never less than two runs' worth of --archive-pages."""
    return max(2 * int(args.archive_pages), math.ceil(int(args.backfill_days) / 30 * 6))


ISSUE_MONTHS = {"gv": 1, "lv": 2}   # Grapevine is monthly, La Viña bimonthly


def walk_archive(http, pub: str, recs: dict, url_to_id: dict, touched: set, listed: set, state: dict,
                 args, t0: float, errors: list, known: set | None = None) -> dict:
    """Read the archive of one publication (see module docstring §2). Mutates recs/url_to_id/touched/
    listed; returns the new archive_state entry for `pub`.
    Safety stops for a site whose pager stops working (it ignores ?page= and always shows the same
    stories with a "Next" link): a page whose stories were ALL listed on earlier pages of this same run
    ends the walk with an error (≈2 requests a day instead of the page cap), and a backfill that would
    have to resume deeper than backfill_page_limit() is given up (marked done, with an error) so it
    stops costing requests; delete archive_state or raise --backfill-days to try again.
    A page 0 without a story is an error: "lists no stories (layout changed?)" — or, when it lists stories whose
    address names no issue that can be read (parse_archive `skipped`), it says so and names one (round 49).
    `known`: ids known BEFORE this run (before the hub step added today's stories). A daily walk
    counts "new" against it, so the day a new issue appears its stories do not look already known."""
    st = dict(state or {})
    st.pop("error", None)
    today = datetime.now(timezone.utc).date()
    cutoff = (today - timedelta(days=args.backfill_days)).isoformat()
    initial = not st.get("backfilled") or int(st.get("backfill_days") or 0) < args.backfill_days
    page = int(st.get("resume_page") or 0) if initial else 0
    limit = backfill_page_limit(args)
    base = _pub_base(pub)
    fetched = new = filled = 0
    done = False                # reached the window's end, the archive's end or (daily) known stories
    gave_up = False             # (backfill) resumed too deep — the pager is most likely broken
    oldest = None
    seen_run: set[str] = set()  # story URLs listed on the pages read in THIS run
    known_ids = set(recs) if known is None else known
    newest_key = None           # (daily) newest issue on page 0
    while True:
        if initial and page >= limit:
            gave_up = True
            st["error"] = (f"backfill given up at page {page} (limit {limit} for {args.backfill_days} days) — "
                           f"the archive's pager may be broken")
            errors.append(f"{pub}: archive backfill given up at page {page} — the site's page links may be broken")
            log.warning("%s archive: %s", pub, st["error"])
            break
        if fetched >= args.archive_pages:
            log.info("%s archive: page cap (%d) reached — continuing next run at page %d", pub, fetched, page)
            break
        if time.monotonic() - t0 > args.max_seconds:
            log.info("%s archive: time budget reached — continuing next run at page %d", pub, page)
            break
        url = archive_url(base, pub, page)
        html = http.get_text(url)
        fetched += 1
        if not html:
            st["error"] = f"page {page}: no answer"
            log.warning("%s archive unavailable: %s", pub, url)
            break
        skipped: list[str] = []     # stories listed whose issue cannot be read (parse_archive)
        try:
            rows, has_next = parse_archive(html, url, pub, skipped=skipped)
        except Exception as e:
            log.exception("%s archive parse failed (%s)", pub, url)
            st["error"] = f"page {page}: parse error {type(e).__name__}"
            break
        if skipped:
            log.warning("%s archive page %d: %d stor%s without a readable issue, e.g. %s", pub, page, len(skipped),
                        "y" if len(skipped) == 1 else "ies", skipped[0])
        if not rows:
            if page == 0 and skipped:
                # (round 49) the stories ARE there — say so, not "layout changed": their address changed form
                eg = urlparse(skipped[0]).path
                errors.append(f"{pub}: the archive page lists {len(skipped)} stor{'y' if len(skipped) == 1 else 'ies'} "
                              f"but no issue can be read from their address (e.g. {eg}) — the address format changed?")
                st["error"] = f"page 0: {len(skipped)} stories but no issue readable from their address (e.g. {eg})"
            elif page == 0:
                errors.append(f"{pub}: the archive page lists no stories (layout changed?)")
                st["error"] = "page 0: no stories found"
            else:
                done = True             # past the last page
            break
        page_urls = {r["url"] for r in rows}
        if seen_run and page_urls <= seen_run:
            if not has_next:
                done = True             # a last page holding only stories pushed down by a new one
                break
            # every story on this page was already on an earlier page of this run and the page still
            # offers "Next": the site ignores ?page= (or loops) — stop instead of reading the same page
            # up to the page cap; an unfinished backfill retries from this page next run
            st["error"] = f"page {page} repeats stories of earlier pages (pager broken?)"
            errors.append(f"{pub}: archive page {page} repeats earlier pages — the site's page links may be broken")
            log.warning("%s archive: %s — stopped", pub, st["error"])
            break
        seen_run |= page_urls
        page_new = 0                # records this page created
        page_unknown = 0            # stories not known before this run (the hub may have added them today)
        for row in rows:
            day = f"{row['issue_key']}-01"
            oldest = min(oldest or day, day)
            iid = url_to_id.get(row["url"]) or f"{pub}:{row['issue_key']}:{row['slug']}"
            is_new = iid not in recs          # no record yet → the row fills every field
            if is_new and day < cutoff:
                continue                # older than the backfill window
            rec = recs.setdefault(iid, {"id": iid, "url": row["url"], "publication": pub})
            changed = merge_listing(rec, row, is_new)
            url_to_id[row["url"]] = iid
            listed.add(iid)
            if rec.get("status") == "gone":        # the archive lists it again → it exists
                rec["status"] = "ok"
                changed = True
            if iid not in known_ids:
                page_unknown += 1
            if is_new:
                page_new += 1
            elif changed:
                filled += 1
            if changed:
                touched.add(iid)
        new += page_new
        if min(f"{r['issue_key']}-01" for r in rows) < cutoff or not has_next:
            done = True
            break
        if not initial:
            newest_key = newest_key or max(r["issue_key"] for r in rows)
            floor = _add_months(newest_key, -ISSUE_MONTHS.get(pub, 1))   # the issue before the newest
            if page_unknown == 0 and any(r["issue_key"] < floor for r in rows):
                done = True             # daily run: past the two newest issues and nothing new here
                break
        page += 1
    st.update({"last_run": now_iso(), "pages_last_run": fetched, "new_last_run": new})
    if oldest:
        st["oldest_seen"] = oldest[:7]
    if initial:
        if done or gave_up:
            st.update({"backfilled": now_iso(), "backfill_days": args.backfill_days})
            st.pop("resume_page", None)
            if gave_up:
                st["backfill_stopped_at"] = page
            else:
                st.pop("backfill_stopped_at", None)
        else:
            st["resume_page"] = page
    log.info("%s archive: %d page(s), %d new stor%s, %d gap(s) filled%s", pub, fetched, new,
             "y" if new == 1 else "ies", filled, " (initial backfill)" if initial else "")
    return st


# --------------------------------------------------------------------------- issues known only from the archive
ARCHIVE_ISSUES_AHEAD = 2     # issues past the newest hub issue (Grapevine 2 months, La Viña 4) …
ARCHIVE_ISSUES_MONTHS = 3    # … and never more than this many months past the current month


def archive_issues(recs: dict, issues: dict, pubs, month: str | None = None) -> tuple[list[str], list[str]]:
    """(round 49) An `issues` entry for each issue NEWER than its magazine's newest hub issue that is known only
    from the archive (or from records an earlier run kept — this works under --no-archive too), so its cover is
    read from its editor's letter (cover_letters, docstring §3) the week it goes online, not the day the hub
    finally lists it: Grapevine's January 2027 stories were all online from December 8, 2026 while the hub still
    showed December, and /read/ showed "Current issue January 2027" with the drawn cover.
    An entry is {key, publication, label, source: "archive"} (+ the cover fields the cover step adds) — no hub,
    seen, url, image, description or theme: nothing the site shows needs them, and build_data counts only
    entries with `hub` as hub issues, so its stories stay back catalog (not news) until a hub lists the issue.
    For each publication of `pubs` with at least one hub entry (newest = its newest hub key): every issue of
    its live records (status not "gone", a YYYY-MM key) with newest < key <= newest + ARCHIVE_ISSUES_AHEAD
    issues and key <= `month` (the current month, Central) + ARCHIVE_ISSUES_MONTHS gets one, made or refreshed:
    label = the records' most common printed issue label (tidied), else label_from_key. An entry with `hub` is
    never touched, nor any entry's cover fields; an archive entry whose issue has no live record left is
    removed. The hub merge in _run turns an archive entry into a hub entry. → (keys made or refreshed, keys
    removed)."""
    month = month or site_day()[:7]
    made: list[str] = []
    removed: list[str] = []
    for pub in pubs:
        live: dict[str, list[dict]] = {}
        for r in recs.values():
            key = str(r.get("issue_key") or "")
            if r.get("publication") == pub and r.get("status") != "gone" and re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", key):
                live.setdefault(key, []).append(r)
        for ik in [k for k, iss in issues.items() if isinstance(iss, dict) and iss.get("source") == "archive"
                   and not iss.get("hub") and iss.get("publication") == pub and iss.get("key") not in live]:
            del issues[ik]                     # its stories are gone (or it was never one): no empty "current" issue
            removed.append(ik)
        hub_keys = [str(iss.get("key") or "") for iss in issues.values()
                    if isinstance(iss, dict) and iss.get("hub") and iss.get("publication") == pub]
        hub_keys = [k for k in hub_keys if re.fullmatch(r"\d{4}-\d{2}", k)]
        if not hub_keys:
            continue                           # no hub issue to be newer than: nothing is "newer" yet
        newest = max(hub_keys)
        upper = min(_add_months(newest, ARCHIVE_ISSUES_AHEAD * ISSUE_MONTHS.get(pub, 1)),
                    _add_months(month, ARCHIVE_ISSUES_MONTHS))
        for key in sorted(k for k in live if newest < k <= upper):
            ik = f"{pub}:{key}"
            old = issues.get(ik)
            if isinstance(old, dict) and old.get("hub"):
                continue
            printed = [tidy_label(r["issue_label"]) for r in live[key]
                       if r.get("issue_label") and issue_key_from_label(r["issue_label"]) == key]
            label = max(sorted(set(printed)), key=printed.count) if printed else label_from_key(pub, key)
            issues[ik] = {**(old if isinstance(old, dict) else {}), "key": key, "publication": pub, "label": label,
                          "source": "archive"}
            made.append(ik)
    return made, removed


# --------------------------------------------------------------------------- article page parsing
def parse_article(html: str, page_url: str) -> dict:
    """Metadata only — never the body text."""
    soup = BeautifulSoup(html, "lxml")
    art = soup.select_one("article.node--type-article") or soup.find("article") or soup.find("main") or soup
    d: dict = {}
    h1 = art.find("h1")
    d["title"] = clean_text(h1.get_text(" ")) if h1 else _meta(soup, "og:title")
    line = art.select_one(".article-publication-date")
    if line:
        parts = [clean_text(x) for x in line.get_text(" ").split("|")]
        parts = [p for p in parts if p]
        rest = []
        for p in parts:
            if EXCLUSIVE_RE.search(p):
                d["online_exclusive"] = True
            elif issue_key_from_label(p) and "issue_label" not in d:
                d["issue_label"] = p
            else:
                rest.append(p)
        if rest:
            d["topic"] = rest[0]
        if len(rest) > 1:
            d["section"] = rest[1]
    by = art.select_one(".article-author, .author")
    if by:
        d["author"], d["author_location"] = parse_byline(by.get_text(" "))
    sub = art.select_one(".article-subtitle")
    if sub:
        d["subtitle"] = clean_text(sub.get_text(" "))
    desc = _meta(soup, "og:description") or _meta(soup, "description")
    if desc:
        d["teaser"] = public_teaser(desc)
    main_img = soup.select_one(".article-main-container .field--name-field-image img, "
                               "article .field--name-field-image img")
    image = _img_src(main_img, page_url)
    if image:
        # the size the page declares (width="2000" height="2863" on an editor's letter: the portrait cover) —
        # cover_from_letter() downloads no picture the page itself says is landscape
        try:
            w, h = int(main_img.get("width") or 0), int(main_img.get("height") or 0)
        except ValueError:
            w = h = 0
        if w > 0 and h > 0:
            d["image_size"] = [w, h]
    if not image:
        og = _meta(soup, "og:image")
        if og and not GENERIC_IMAGE_RE.search(og):
            image = urljoin(page_url, og)
    d["image"] = image
    # Paywall: logged-out visitors see the first paragraph, then a "want to continue reading?" block.
    # Count story paragraphs (not those inside site blocks such as that notice or customer service).
    # We only COUNT them — the text itself is never kept.
    wall = soup.select_one("#block-wanttocontinuereading") is not None or bool(PAYWALL_RE.search(soup.get_text(" ")))
    body_paras = sum(
        1 for p in art.find_all("p")
        if len(clean_text(p.get_text(" "))) > 40
        and not p.find_parent(class_=re.compile(r"block-block-content|article-publication-date|article-author|author"))
    )
    if wall:
        d["free"] = body_paras >= 4       # a free story would show many paragraphs despite the notice
    elif body_paras:
        d["free"] = True
    if EXCLUSIVE_RE.search(" ".join(clean_text(x.get_text(" ")) for x in art.select(
            ".article-publication-date, .breadcrumb, h1, .article-subtitle, .field--name-field-tags"))):
        d["online_exclusive"] = True
    return {k: v for k, v in d.items() if v not in (None, "")}


# --------------------------------------------------------------------------- thumbnails
def local_thumb(http, img_url: str, key: str) -> tuple[str, int, int] | None:
    """Download an image once and store a ≤480 px wide WebP in src/assets/cache/articles/ (only for
    articles that have no card-size image on the hub, and for each issue's front cover — cover_from_letter),
    with its 256 px list copy "<key>.sm.webp" next to it (instagram.save_small_copy; small_copies backfills).
    A file already stored under `key` is returned as it is, without a request. Returns (site_path, width,
    height) or None."""
    try:
        from PIL import Image
    except Exception:
        return None
    THUMB_DIR.mkdir(parents=True, exist_ok=True)
    dest = THUMB_DIR / f"{key}.webp"
    site_path = f"/assets/cache/articles/{dest.name}"
    if dest.exists():
        try:
            with Image.open(dest) as im:
                return site_path, im.width, im.height
        except Exception:
            _drop_thumb(dest)
    r = http.get(img_url, stream=True)
    if r is None or r.status_code != 200 or not r.headers.get("Content-Type", "").startswith("image/"):
        close_quietly(r)
        return None
    data = body_capped(r, THUMB_MAX_BYTES)                     # read no further than the cap
    if data is None:
        return None
    try:
        im = Image.open(BytesIO(data))
        im = im.convert("RGB")
        im.thumbnail((480, 480 * 3))
        im.save(dest, "WEBP", quality=THUMB_QUALITY, method=6)
        save_small_copy(im, dest, THUMB_QUALITY)      # never fails the thumbnail
        return site_path, im.width, im.height
    except Exception as e:
        log.debug("thumbnail failed for %s: %s", img_url, e)
        return None


def email_copy(site_path: str) -> str | None:
    """A JPEG copy of a cover thumbnail we made (/assets/cache/articles/<key>.webp → <key>.jpg, 128 px
    wide: shown at 64 px in the monthly e-mail, sharp on 2x screens). Classic Outlook for Windows
    can't show WebP, so scripts/notify/send_digest.py sends this copy instead. Made once; returns its
    site path, or None (not one of our thumbnails, or no Pillow)."""
    if not (isinstance(site_path, str) and site_path.startswith("/assets/cache/articles/") and site_path.endswith(".webp")):
        return None
    src = THUMB_DIR / site_path.rsplit("/", 1)[-1]
    dest = src.with_suffix(".jpg")
    out = site_path[: -len(".webp")] + ".jpg"
    if dest.exists():
        return out
    try:
        from PIL import Image
        with Image.open(src) as im:
            rgb = im.convert("RGB")
        rgb.thumbnail((128, 128 * 3))
        rgb.save(dest, "JPEG", quality=82, optimize=True, progressive=True)
        return out
    except Exception as e:
        log.debug("e-mail copy failed for %s: %s", site_path, e)
        return None


def thumb_size(site_path: str) -> tuple[int, int] | None:
    """(width, height) of a thumbnail we made earlier, or None."""
    try:
        from PIL import Image
        with Image.open(THUMB_DIR / site_path.rsplit("/", 1)[-1]) as im:
            return im.width, im.height
    except Exception:
        return None


# --------------------------------------------------------------------------- issue covers (docstring §3, COVERS)
def _is_editor_letter(rec: dict) -> bool:
    """The issue's "Letter from the Editor" / "Carta de Bienvenida" — by its address or its title."""
    return bool(EDITOR_LETTER_SLUG_RE.match(str(rec.get("slug") or ""))
                or EDITOR_LETTER_TITLE_RE.match(str(rec.get("title") or "")))


def _portrait(w, h) -> bool:
    """Shaped like a magazine cover: clearly taller than wide (a 3:2 banner or a square cartoon is not)."""
    try:
        return float(w) > 0 and float(h) > float(w) * COVER_MIN_RATIO
    except (TypeError, ValueError):
        return False


def _local_portrait(site_path) -> bool:
    """One of our thumbnails (/assets/cache/articles/…) that is portrait."""
    if not (isinstance(site_path, str) and site_path.startswith("/assets/cache/articles/")):
        return False
    dims = thumb_size(site_path)
    return bool(dims) and _portrait(*dims)


def set_cover(iss: dict, cover: str, src: str | None = None, size=None) -> None:
    """The issue's front cover is found: keep it, and drop the retry bookkeeping (cover_tries / cover_checked).
    (round 49) `src`: the publisher's full-size picture the letter page shows (an absolute https address) and
    `size`: [width, height] as the page declares it — kept as cover_src / cover_size, so the "A magazine cover
    is missing" issue (scripts/ops/report_issues.py) can name the picture a person saves into the committee's
    Drive covers archive. Without them (adopt_covers) neither is kept."""
    iss["cover"] = cover
    for k in ("cover_tries", "cover_checked", "cover_src", "cover_size"):
        iss.pop(k, None)
    src = re.sub(r"^http://", "https://", src or "")
    if src.startswith("https://"):
        iss["cover_src"] = src
    try:
        w, h = (int(v) for v in size or ())
    except (TypeError, ValueError):
        w = h = 0
    if w > 0 and h > 0:
        iss["cover_size"] = [w, h]


def adopt_covers(recs: dict, issues: dict) -> int:
    """No request: an issue without a cover (one seen on a hub, or a newer issue known from the archive —
    archive_issues) takes its editor's letter's own thumbnail when that is portrait (made by an earlier run, or
    by this run's story-page step). Only the letter — another department's portrait picture (a cartoon, say) is
    not the cover. No cover_src is kept (set_cover). → how many issues got one."""
    n = 0
    for r in recs.values():
        ik = f"{r.get('publication')}:{r.get('issue_key')}"
        if ik in issues and not issues[ik].get("cover") and _is_editor_letter(r) and _local_portrait(r.get("image")):
            set_cover(issues[ik], r["image"])
            n += 1
    return n


def cover_letters(recs, issues: dict, now: datetime, prefer: set | frozenset = frozenset()) -> list[dict]:
    """The editor's letter to read for each issue in `issues` (issues seen on a hub, or newer issues known from
    the archive — archive_issues) that has no cover yet — one per issue, those listed on a hub or the archive
    today (`prefer`) first — unless its letter was asked within COVER_RETRY_HOURS or COVER_TRIES times already
    (issue fields cover_checked / cover_tries)."""
    out = []
    for ik, iss in issues.items():
        if iss.get("cover") or int(iss.get("cover_tries") or 0) >= COVER_TRIES:
            continue
        if _days_since(iss.get("cover_checked"), now) * 24 < COVER_RETRY_HOURS:
            continue
        letters = [r for r in recs if f"{r.get('publication')}:{r.get('issue_key')}" == ik
                   and r.get("status") != "gone" and _is_editor_letter(r)]
        if letters:
            out.append(min(letters, key=lambda r: (r["id"] not in prefer, r["id"])))
    return out


def cover_from_letter(http, rec: dict, page: dict, fresh: bool = False) -> str | None:
    """The issue's front cover from its editor's letter page (`page` = parse_article: image, image_size) as a
    ≤ 480 px local WebP — only a portrait picture, never a banner. → its site path, or None.
    The letter's own thumbnail (made by the story-page step when the hub gave it no picture) is used as it is when
    it is portrait; otherwise the page picture is downloaded (under the file name a thumbnail of the letter has)
    unless the page declares it landscape. A landscape download that is not the letter's own thumbnail is deleted.
    When the letter's earlier picture (a banner, a placeholder) is stored under that name already, the retry
    downloads the page picture afresh under a temporary name, and it takes the old file's place only when it is
    portrait — so the cover is found the day it appears, and a failed or landscape download keeps the letter's
    card picture. `fresh`: the story-page step has just made the letter's thumbnail from this very page picture
    (this run, this page) — no second download of it.
    Each file's small list copy ("<name>.sm.webp", local_thumb) is deleted, or takes the old one's place, with it."""
    mine = rec.get("image") or ""
    if _local_portrait(mine):
        return mine
    url, size = page.get("image"), page.get("image_size")
    if not url or (size and not _portrait(*size)):
        return None
    key = short_hash(rec["id"], 16)
    dest = THUMB_DIR / f"{key}.webp"
    own = f"/assets/cache/articles/{dest.name}"
    if fresh and mine == own:
        return None                       # just downloaded from this page, and landscape
    if not dest.exists():
        thumb = local_thumb(http, url, key)
        if not thumb:
            return None
        if _portrait(thumb[1], thumb[2]):
            return thumb[0]
        if thumb[0] != mine:
            _drop_thumb(dest)
        return None
    if _local_portrait(own):              # made by an earlier run while the letter showed the hub's card picture
        return own
    # A landscape picture is stored under the cover's name: never take it back from the cache — fetch afresh.
    tmp = THUMB_DIR / f"{key}-new.webp"
    _drop_thumb(tmp)                      # a leftover of an interrupted run
    thumb = local_thumb(http, url, f"{key}-new")
    if thumb and _portrait(thumb[1], thumb[2]):
        tmp.replace(dest)                 # the letter's picture and the cover share the path
        if small_copy_path(tmp).exists():                     # … and so do their small list copies
            small_copy_path(tmp).replace(small_copy_path(dest))
        else:
            small_copy_path(dest).unlink(missing_ok=True)      # the old picture's copy (small_copies makes a new one)
        dest.with_suffix(".jpg").unlink(missing_ok=True)      # an e-mail copy of the old picture, if any
        return own
    _drop_thumb(tmp)
    if own != mine:
        _drop_thumb(dest)                 # a stale landscape file that no card shows
    return None


def _drop_thumb(p) -> None:
    """Delete one of our thumbnails together with its small list copy."""
    p.unlink(missing_ok=True)
    small_copy_path(p).unlink(missing_ok=True)


def small_copies(items: list[dict], issues: dict) -> int:
    """The small list copy ("<name>.sm.webp") of each of our thumbnails that an article or an issue's cover shows and
    that has none yet, made from the local file — no request (thumbnails made before the copies existed, or whose
    copy failed). → how many were made."""
    prefix = "/assets/cache/articles/"
    refs = [i.get("image") for i in items] + [iss.get("cover") for iss in issues.values() if isinstance(iss, dict)]
    paths = {THUMB_DIR / r[len(prefix):] for r in refs
             if isinstance(r, str) and r.startswith(prefix) and r.endswith(".webp") and "/" not in r[len(prefix):]}
    return sum(1 for p in sorted(paths) if ensure_small_copy(p, THUMB_QUALITY))


# --------------------------------------------------------------------------- item assembly
def build_item(rec: dict, first_seen: str | None, issues: dict) -> dict:
    """rec = combined knowledge about one article (previous extra + hub card + detail page)."""
    pub = rec["publication"]
    key = rec.get("issue_key")
    issue = issues.get(f"{pub}:{key}", {}) if key else {}
    label = tidy_label(rec.get("issue_label") or issue.get("label")) or label_from_key(pub, key)
    issue_date = f"{key}-01" if key else None
    seen_day = site_day(first_seen)      # its Central day: a story first seen at 8 PM is that day's, not tomorrow's
    date = issue_date if issue_date and issue_date <= seen_day else seen_day
    title = rec.get("title") or title_from_slug(rec.get("slug") or "")
    # (a department's description runs its first heading into the text: the stored ones are put right here too)
    teaser = unglue_heading(rec.get("teaser")) if rec.get("department") else rec.get("teaser")
    summary = rec.get("subtitle") or teaser or ""
    lang = detect_lang(f"{title} {summary}", prior=PUBS[pub]["lang"])
    if lang not in ("en", "es", "fr"):
        lang = PUBS[pub]["lang"]
    extra = {
        "publication": pub,
        "issue_label": label,
        "issue_key": key,
        "issue_date": issue_date,
        "issue_theme": rec.get("issue_theme") or issue.get("theme"),
        "issue_url": issue.get("url"),
        "topic": rec.get("topic"),
        "section": rec.get("section"),
        "author": rec.get("author"),
        "author_location": rec.get("author_location"),
        "subtitle": rec.get("subtitle"),
        "teaser": teaser,
        "free": rec.get("free"),
        "online_exclusive": bool(rec.get("online_exclusive")),
        "department": bool(rec.get("department")),
    }
    return make_item(
        id=rec["id"], source=PUBS[pub]["source"], kind="article", url=rec["url"], title=title,
        summary=summary, lang=lang, date=date, image=rec.get("image"), category=pub,
        extra=extra, status=rec.get("status") or "ok",
    )


def _is_complete(rec: dict) -> bool:
    """Everything the article page can tell us is known. Grapevine "Online Exclusive" pages print no
    section ("August 2026 | Online Exclusive | Topic"), so for them title + paywall flag is complete —
    otherwise each one would be fetched again after 7 and 14 days for a section that never comes.
    (`free` is only ever set from the article page, so an exclusive listed in the archive but never
    read is still incomplete.)"""
    if not rec.get("title") or rec.get("free") is None:
        return False
    return bool(rec.get("section") or rec.get("online_exclusive"))


def _days_since(iso: str | None, now: datetime) -> float:
    try:
        return (now - datetime.fromisoformat(str(iso).replace("Z", "+00:00"))).total_seconds() / 86400
    except Exception:
        return float("inf")


def _needs_detail(state: dict | None, rec: dict, now: datetime) -> bool:
    """Fetch an article page once; retry (max 3×, a week apart) only while fields are missing.
    A page that answered 404/410 once is asked again after RETRY_DAYS before the article counts as
    gone. detail_state only keeps entries for incomplete/missing/gone records, so "no state" +
    complete = done."""
    if not state:
        return not _is_complete(rec)
    if state.get("gone"):
        return False
    if state.get("missing_since"):
        return _days_since(state.get("at"), now) >= RETRY_DAYS
    if state.get("ok") and _is_complete(rec):
        return False
    if state.get("tries", 0) >= MAX_DETAIL_TRIES:
        return False
    return _days_since(state.get("at"), now) >= RETRY_DAYS


# --------------------------------------------------------------------------- main
def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Grapevine / La Viña magazine articles")
    ap.add_argument("--max-details", type=int, default=40,
                    help="max article pages to fetch this run (default 40; the editor's letter of an issue "
                         "without a cover is read outside this cap)")
    ap.add_argument("--max-byline-details", type=int, default=BYLINE_DETAILS,
                    help=f"extra article pages fetched only to learn a missing author/place (default {BYLINE_DETAILS})")
    ap.add_argument("--max-seconds", type=int, default=480, help="stop fetching after N seconds")
    ap.add_argument("--archive-pages", type=int, default=ARCHIVE_PAGES,
                    help=f"max archive pages per publication this run (default {ARCHIVE_PAGES})")
    ap.add_argument("--backfill-days", type=int, default=BACKFILL_DAYS,
                    help=f"how far back the archive is read (default {BACKFILL_DAYS} days)")
    ap.add_argument("--no-archive", action="store_true", help="skip the archive listing (hubs only)")
    ap.add_argument("--no-details", action="store_true", help="hubs + archive listing only (no article pages)")
    ap.add_argument("--only", choices=["gv", "lv"], help="process only one publication")
    ap.add_argument("--dry-run", action="store_true", help="do not write data/raw/articles.json")
    args = ap.parse_args(argv)
    try:
        _run(args)
    except Exception as e:
        # Keep yesterday's items AND the envelope extras (issues map, retry/archive state) on any surprise.
        log.exception("articles failed")
        if not args.dry_run:
            prev = load_raw(SOURCE)
            save_raw(SOURCE, prev.get("items", []), ok=False, error=f"{type(e).__name__}: {e}"[:300],
                     stats=prev.get("stats"),
                     extra={"issues": prev.get("issues") or {}, "detail_state": prev.get("detail_state") or {},
                            "archive_state": prev.get("archive_state") or {}})


def _run(args) -> None:
    t0 = time.monotonic()
    http = shared_session()
    prev = load_raw(SOURCE)
    prev_items = prev.get("items", [])
    prev_by_id = {i["id"]: i for i in prev_items if i.get("id")}
    detail_state: dict = dict(prev.get("detail_state") or {})
    issues: dict = dict(prev.get("issues") or {})
    archive_state: dict = dict(prev.get("archive_state") or {})
    errors: list[str] = []
    stats: dict = {"hub_articles": 0, "details_fetched": 0, "details_failed": 0, "thumbs": 0}

    # working records keyed by id, seeded from what we already know
    recs: dict[str, dict] = {}
    touched: set[str] = set()
    for it in prev_items:
        ex = it.get("extra") or {}
        pub = ex.get("publication") or it.get("category")
        if pub not in PUBS:
            continue
        rec = {k: v for k, v in ex.items() if v is not None}
        rec.update({"id": it["id"], "url": it["url"], "title": it.get("title"), "image": it.get("image"),
                    "publication": pub, "status": it.get("status")})
        if rec.get("issue_label") and tidy_label(rec["issue_label"]) != rec["issue_label"]:
            rec["issue_label"] = tidy_label(rec["issue_label"])     # "june 2026" saved by an earlier run
            touched.add(it["id"])
        if not rec.get("department") and EVERY_ISSUE_RE.search(str(rec.get("section") or "")):
            rec["department"] = True                                # section read by an earlier run
            touched.add(it["id"])
        recs[it["id"]] = rec
    on_hub: set[str] = set()        # listed on a magazine hub or the archive today → certainly not deleted
    url_to_id = {r["url"]: i for i, r in recs.items()}

    # ---- 1. hubs
    for pub in PUBS:
        if args.only and args.only != pub:
            continue
        base = _pub_base(pub)
        got = 0
        for path in _hub_paths(pub):
            hub_url = base + path
            html = http.get_text(hub_url)
            if not html:
                log.warning("%s hub unavailable: %s", pub, hub_url)
                continue
            try:
                issue, cards = parse_hub(html, hub_url, pub)
            except Exception as e:
                log.exception("%s hub parse failed", pub)
                errors.append(f"{pub}: hub parse error {type(e).__name__}")
                continue
            if issue.get("key"):
                ik = f"{pub}:{issue['key']}"
                old = issues.get(ik) or {}
                # (round 49) an issue known only from the archive (archive_issues) is a hub issue from today: it
                # keeps its cover (cover, cover_src, cover_size) and loses `source`; one whose cover was never
                # found starts its letter tries afresh (they may have run out before the issue was out)
                fresh_tries = old.get("source") == "archive" and not old.get("cover")
                old = {k: v for k, v in old.items()
                       if k != "source" and not (fresh_tries and k in ("cover_tries", "cover_checked"))}
                issues[ik] = {**old, **{k: v for k, v in issue.items() if v},
                              "publication": pub, "hub": hub_url, "seen": now_iso()}
            for c in cards:
                p, key, slug = issue_from_url(c["url"])
                if not key and issue.get("key") and not c.get("department"):
                    key, slug = issue["key"], urlparse(c["url"]).path.rstrip("/").rsplit("/", 1)[-1]
                if not key:
                    continue
                iid = url_to_id.get(c["url"]) or f"{pub}:{key}:{slug}"
                rec = recs.setdefault(iid, {"id": iid, "url": c["url"], "publication": pub})
                have_page = _is_complete(rec)   # the article page's own title beats hub link text
                rec.update({k: v for k, v in c.items()
                            if v not in (None, "", False) and k != "url" and not (k == "title" and have_page)})
                rec.update({"issue_key": rec.get("issue_key") or key, "slug": slug, "publication": pub})
                if key == issue.get("key") and issue.get("theme"):
                    rec.setdefault("issue_theme", issue["theme"])
                url_to_id[c["url"]] = iid
                touched.add(iid)
                on_hub.add(iid)
                if rec.get("status") == "gone":     # the hub links it again → it exists
                    rec["status"] = "ok"
                if (detail_state.get(iid) or {}).get("gone"):
                    detail_state[iid] = {k: v for k, v in detail_state[iid].items() if k != "gone"}
                got += 1
            if got:
                log.info("%s: %d articles on %s (issue %s — %s)", pub, got, hub_url, issue.get("label"), issue.get("theme"))
                break
            log.warning("%s: no articles found on %s (layout changed?)", pub, hub_url)
        if not got:
            errors.append(f"{pub}: no articles found on the magazine hub (site down or layout changed)")
        stats["hub_articles"] += got

    # ---- 2. archive listing (backfill once, then only what is new)
    if not args.no_archive:
        stats.update({"archive_pages": 0, "archive_new": 0})
        for pub in PUBS:
            if args.only and args.only != pub:
                continue
            try:
                archive_state[pub] = walk_archive(http, pub, recs, url_to_id, touched, on_hub,
                                                  archive_state.get(pub) or {}, args, t0, errors,
                                                  known=set(prev_by_id))
            except Exception as e:    # the archive is extra — never lose the hub results over it
                log.exception("%s archive failed", pub)
                archive_state[pub] = {**(archive_state.get(pub) or {}), "error": f"{type(e).__name__}: {e}"[:200]}
                continue
            stats["archive_pages"] += archive_state[pub].get("pages_last_run", 0)
            stats["archive_new"] += archive_state[pub].get("new_last_run", 0)

    # ---- 2b. issues newer than the hub's, known only from the archive (or from records kept earlier — also under
    #          --no-archive): an `issues` entry each, so step 3 reads their editor's letter for the cover (round 49)
    made, dropped = archive_issues(recs, issues, [p for p in PUBS if not args.only or args.only == p])
    if made or dropped:
        log.info("issues known only from the archive: %s%s", ", ".join(made) or "none",
                 f" (removed: {', '.join(dropped)})" if dropped else "")

    # ---- 3. article details: the editor's letter of each issue without a cover first (its picture is the
    #         cover — docstring §3, COVERS; outside the caps), then missing bylines inside the window, then
    #         Texas writers (their cards lead the published-writers spotlight and want their section +
    #         thumbnail), then newest issues
    window_day = (datetime.now(timezone.utc).date() - timedelta(days=args.backfill_days)).isoformat()
    stats["covers"] = adopt_covers(recs, issues)      # letters whose thumbnail already is the cover: no request
    if not args.no_details:
        now = datetime.now(timezone.utc)
        mine = [r for r in recs.values() if not args.only or r["publication"] == args.only]
        covers = cover_letters(mine, issues, now, prefer=on_hub)
        cover_ids = {r["id"] for r in covers}
        by_line = [r for r in mine if r["id"] not in cover_ids and _needs_byline(detail_state.get(r["id"]), r, window_day)]
        ids = {r["id"] for r in by_line}
        rest = [r for r in mine if r["id"] not in ids and r["id"] not in cover_ids
                and _needs_detail(detail_state.get(r["id"]), r, now)]
        by_line.sort(key=lambda r: (r.get("issue_key") or ""), reverse=True)
        rest.sort(key=lambda r: (_texas_writer(r), r.get("issue_key") or ""), reverse=True)
        todo = covers + by_line + rest
        stats["details_pending"] = len(todo)
        stats["byline_pending"] = len(by_line)
        used = {"cover": 0, "byline": 0, "detail": 0}
        caps = {"cover": len(covers), "byline": args.max_byline_details, "detail": args.max_details}
        for r in todo:
            kind = "cover" if r["id"] in cover_ids else "byline" if r["id"] in ids else "detail"
            if used[kind] >= caps[kind]:
                continue
            if time.monotonic() - t0 > args.max_seconds:
                log.info("time budget reached; %d article pages left for tomorrow",
                         len(todo) - stats["details_fetched"] - stats["details_failed"])
                break
            used[kind] += 1
            if kind == "cover":                   # counted before the request: a failed page waits a day too
                iss = issues[f"{r['publication']}:{r.get('issue_key')}"]
                iss.update(cover_tries=int(iss.get("cover_tries") or 0) + 1, cover_checked=now_iso())
            prev_st = detail_state.get(r["id"], {})
            st = {"tries": prev_st.get("tries", 0) + 1, "at": now_iso()}
            resp = http.get(r["url"])
            if resp is None or resp.status_code != 200:
                code = resp.status_code if resp is not None else None
                first_missing = prev_st.get("missing_since")
                if code in (404, 410) and r["id"] not in on_hub:
                    # Gone only after two "not found" answers at least RETRY_DAYS apart: one 404
                    # during a site deploy must not hide an article for good.
                    if first_missing and _days_since(first_missing, now) >= RETRY_DAYS:
                        st["gone"] = True
                        r["status"] = "gone"
                        touched.add(r["id"])
                    else:
                        st["missing_since"] = first_missing or st["at"]
                elif first_missing and code not in (404, 410):
                    st["missing_since"] = first_missing      # still unconfirmed (timeout, 5xx …)
                st["ok"] = False
                st["error"] = f"HTTP {code}" if code else "fetch failed"
                detail_state[r["id"]] = st
                stats["details_failed"] += 1
                continue
            try:
                d = parse_article(response_text(resp), r["url"])   # (UTF-8 unless it names a charset: N5-7)
            except Exception as e:
                log.warning("article parse failed %s: %s", r["url"], e)
                st.update(ok=False, error=f"parse {type(e).__name__}")
                detail_state[r["id"]] = st
                stats["details_failed"] += 1
                continue
            # The detail page is authoritative for the issue label/key it prints.
            if d.get("issue_label"):
                k2 = issue_key_from_label(d["issue_label"])
                if k2 and k2 == r.get("issue_key"):
                    r["issue_label"] = tidy_label(d["issue_label"])
            for k in ("title", "topic", "section", "author", "author_location", "subtitle", "free", "online_exclusive"):
                if d.get(k) is not None and d.get(k) != "":
                    r[k] = d[k]
            if d.get("teaser") and not r.get("teaser"):
                r["teaser"] = d["teaser"]
            if EVERY_ISSUE_RE.search(str(d.get("section") or "")):
                r["department"] = True           # the page itself says "In Every Issue"
            fresh = False                         # a thumbnail downloaded from this page just now
            if not r.get("image") and d.get("image") and _wants_thumb(r, issues):
                key = short_hash(r["id"], 16)
                stored = (THUMB_DIR / f"{key}.webp").exists()
                thumb = local_thumb(http, d["image"], key)
                if thumb:
                    r["image"] = thumb[0]
                    fresh = not stored
                    stats["thumbs"] += 1
            if kind == "cover":
                ik = f"{r['publication']}:{r.get('issue_key')}"
                cover = cover_from_letter(http, r, d, fresh=fresh)
                if cover:
                    # the publisher's full-size picture and its declared size go with it (set_cover, round 49) —
                    # unless the page now declares a landscape picture (the cover is the letter's older thumbnail)
                    size = d.get("image_size")
                    taken = not size or _portrait(*size)
                    set_cover(issues[ik], cover, src=d.get("image") if taken else None, size=size if taken else None)
                    stats["covers"] += 1
                    log.info("%s: front cover from the editor's letter (%s)", ik, cover)
                else:
                    log.info("%s: the editor's letter shows no portrait cover yet (%s)", ik, r["url"])
            st["ok"] = True
            if _lacks_byline(r):
                st["byline_at"] = st["at"]      # the page has no more to tell — do not ask again
            detail_state[r["id"]] = st
            touched.add(r["id"])
            stats["details_fetched"] += 1
        stats["details_left"] = max(0, len(todo) - stats["details_fetched"] - stats["details_failed"])

    # ---- 4. assemble + save
    # The editor's letter ("Letter from the Editor" / "Carta de Bienvenida") carries the portrait magazine
    # cover as its picture: a letter thumbnail the story-page step made counts as the issue's cover too.
    stats["covers"] += adopt_covers(recs, issues)
    # a department an earlier run stored with its heading run into the text (unglue_heading) is put right once, here:
    # an older issue's pages are not asked again
    touched |= {i for i, r in recs.items()
                if r.get("department") and unglue_heading(r.get("teaser")) != clean_text(r.get("teaser"))}
    new_items = []
    for iid in touched:
        r = recs[iid]
        prev_it = prev_by_id.get(iid)
        try:
            new_items.append(build_item(r, prev_it.get("first_seen") if prev_it else None, issues))
        except Exception as e:  # one odd record must not sink the run
            log.warning("skipping %s: %s", iid, e)
    merged, added = merge_items(prev_items, new_items)
    stats["new"] = added
    stats["total"] = len(merged)
    stats["requests"] = http.requests_made
    # keep the issues map small: the 24 most recent
    issues = dict(sorted(issues.items(), key=lambda kv: kv[0].split(":", 1)[1], reverse=True)[:24])
    # Keep detail state only where it still matters (incomplete or gone records that still exist, and
    # "no byline on the page" marks inside the backfill window), so the envelope doesn't grow by ~50
    # entries a month forever.
    by_id = {i["id"]: i for i in merged}

    def _rec_of(k: str) -> dict:
        return {**(by_id[k].get("extra") or {}), "title": by_id[k].get("title")}

    detail_state = {k: v for k, v in detail_state.items()
                    if k in by_id and (v.get("gone") or v.get("missing_since") or not _is_complete(_rec_of(k))
                                       or (v.get("byline_at") and _issue_day(_rec_of(k)) >= window_day))}

    if args.dry_run:
        print(json.dumps({"stats": stats, "errors": errors, "issues": issues, "archive_state": archive_state,
                          "sample": [i for i in merged if i["id"] in touched][:5]}, ensure_ascii=False, indent=1))
        return
    # The monthly e-mail shows the covers too: a small JPEG copy of each (email_copy).
    for iss in issues.values():
        email_copy(iss.get("cover"))
    # The site's lists show the thumbnails small: each one's 256 px list copy, from the local file (small_copies).
    made = small_copies(merged, issues)
    if made:
        log.info("made %d small list copies of earlier thumbnails", made)
    ok = not errors
    save_raw(SOURCE, merged, ok=ok, error="; ".join(errors) if errors else None, stats=stats,
             extra={"issues": issues, "detail_state": detail_state, "archive_state": archive_state})
    log.info("articles: %d total, %d new, %d details fetched%s", len(merged), added, stats["details_fetched"],
             f" — errors: {errors}" if errors else "")


if __name__ == "__main__":
    raise SystemExit(run_module(SOURCE, main))
