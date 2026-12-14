"""The magazine cover watch (round 49): is the front cover of every new Grapevine / La Viña issue in the committee's
Drive covers archive, and does the site show it?

Why. January 2027's Grapevine stories came in through the magazine's ARCHIVE on December 7–8, while its hub still
showed December. The site reads an issue's cover from its editor's letter only for issues it knows from a hub, so
/read/ said "Current issue January 2027" over the drawn placeholder, and nobody knew. Separately, the covers archive
on Drive — photos/AAGrapevine_covers/YYYY/GV_YYYY-MM_Month.jpg and
photos/AALavina_covers/YYYY/LaVina_YYYY-NN_Mes-Mes.jpg (drive.cover_of) — can only be filled by a person: the update
reads Drive with an API key and never writes to it. The owner chose a GitHub issue ("A magazine cover is missing")
that opens when a new issue is out but its cover is not in that archive (or the site itself could not read the
cover), names the exact file to save, where, and the publisher's full-size picture, and closes itself once it is
fixed.

The chain: build_data.covers_watch hands this module the raw envelopes (data/raw/articles.json, data/raw/drive.json)
and the clock, and writes what `watch` gives back as status.json `covers_watch`; scripts/ops/run_summary.py passes it
on as the run's health `covers`; scripts/ops/report_issues.py covers opens, edits and closes the issue. Pure: no
network and no file here — that keeps every rule below testable with plain dicts.

What is watched. Only a magazine that has at least one live cover in Drive (the archive is that magazine's — a
magazine with none is not being collected). Its expected issues are the issue keys the site knows from the magazines
themselves: the live stories' `extra.issue_key` and the articles envelope's `issues` map (hub entries and, since
round 49, archive-only entries). La Viña's keys are taken to the issue's first (odd) month, the key every La Viña
cover in Drive has. Each issue from WINDOW_MONTHS before this month to AHEAD_MONTHS after it is one row, newest
first, at most MAX_ROWS: "found" when a live Drive cover of it exists, else "missing".

The guards against a false alert (a wrong e-mail to the committee is worse than a late one):
  * the window — the back catalogue's known gaps (Grapevine 1948-09, La Viña's 2016 / 2017 / 2023 issues) are never
    expected: the site's stories start in 2026, and an issue older than WINDOW_MONTHS drops out by itself;
  * `ready` — a missing cover is worth telling only once the publisher has had time to put it online: its editor's
    letter (the page that shows the cover) first seen SETTLE_HOURS ago, or — no letter known — the issue's month has
    begun and its first story was first seen SETTLE_HOURS ago (Grapevine put January's letter up about 23 hours after
    its first stories);
  * `drive_complete` — a Drive read that stopped early, or that could not read or confirm a folder, cannot say a file
    is not there (a cover saved into a folder it did not reach would look missing): report_issues acts on "missing"
    only after a complete read made by the same run;
  * `site_gap` — only the magazine's newest issue (the one /read/ and Home show as current), only one the articles
    update reads letters for (it has an `issues` entry), and only on proof: "no-portrait" once the update ASKED its
    letter after SITE_GRACE_HOURS since the letter was first seen (the entry's cover_checked) and got no portrait
    picture; "no-letter" when no letter is known, the issue's month has begun, NO_LETTER_HOURS have passed since its
    first story and the update has run since.
build_data does not call this at all when either raw file is missing or unreadable (an empty Drive list would make
every issue "missing", an empty articles list would close a true issue).
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlsplit

from .articles import EDITOR_LETTER_SLUG_RE, EDITOR_LETTER_TITLE_RE
from .drive import COVER_MAG, COVER_PUBS, _mag_of, cover_file_name, cover_label, cover_ref, is_covers_folder

WINDOW_MONTHS = 12        # issues from this many months before this month …
AHEAD_MONTHS = 4          # … to this many after it (the stories of next month's issue come out weeks before)
SETTLE_HOURS = 24         # a missing cover is told once its letter (or first story) has been online this long
SITE_GRACE_HOURS = 48     # the site's own cover: a letter known this long without a portrait picture is a gap …
NO_LETTER_HOURS = 72      # … and so is a newest issue online this long whose letter was never found
MAX_ROWS = 16             # status.json stays small; the newest issues are the ones that matter

# The covers folder of each magazine when no cover of it sits in a covers folder yet (drive.py's naming comment)
_COVERS_FOLDER = {"gv": "AAGrapevine_covers", "lv": "AALavina_covers"}
_YEAR_FOLDER = re.compile(r"\s*(\d{4})\s*")
_DRIVE_FOLDER = "https://drive.google.com/drive/folders/"


# --------------------------------------------------------------------------- small, never-raising readers
def _dict(v) -> dict:
    return v if isinstance(v, dict) else {}


def _list(v) -> list:
    return v if isinstance(v, list) else []


def _when(v) -> datetime | None:
    """An ISO time ("2026-12-08T19:43:29Z") or an aware datetime as an aware UTC datetime; None for anything else."""
    if isinstance(v, datetime):
        t = v
    elif isinstance(v, str) and v.strip():
        try:
            t = datetime.fromisoformat(v.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)


def _iso(t: datetime | None) -> str | None:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ") if t else None


def _day(v, now: datetime) -> date:
    """`today` as a date: a date, a datetime's day, an ISO day; else `now`'s day (UTC)."""
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v)[:10])
    except ValueError:
        return now.date()


def _count(v) -> int:
    return v if isinstance(v, int) and not isinstance(v, bool) else 0


def issue_key(pub, key) -> str | None:
    """The key the covers archive files an issue under: Grapevine's month, La Viña's FIRST (odd) month ("2027-02" →
    "2027-01"); None for a magazine or key that cannot be one (drive.cover_ref)."""
    ref = cover_ref(pub, key)
    return ref["key"] if ref else None


def _month_index(key: str) -> int:
    y, m = key.split("-")
    return int(y) * 12 + int(m) - 1


def is_editor_letter(item: dict) -> bool:
    """An issue's "Letter from the Editor" / "Carta de Bienvenida" — the page that shows its cover — by the last
    part of its address or by its title (articles.py's own two patterns; a raw record keeps no slug of its own)."""
    try:
        slug = urlsplit(str(item.get("url") or "")).path.rstrip("/").rsplit("/", 1)[-1]
    except ValueError:
        slug = ""
    return bool(EDITOR_LETTER_SLUG_RE.match(slug) or EDITOR_LETTER_TITLE_RE.match(str(item.get("title") or "")))


def drive_complete(drive_env: dict | None) -> bool:
    """True when the Drive read behind this envelope saw the whole tree: it worked (ok), was not stopped early
    (stats.truncated) and could read and confirm every folder (stats.unreadable_folders / unconfirmed_folders 0). Only
    such a read can say a cover is NOT there."""
    env = _dict(drive_env)
    stats = _dict(env.get("stats"))
    return (env.get("ok") is True and not stats.get("truncated")
            and all(stats.get(k) in (None, 0) for k in ("unreadable_folders", "unconfirmed_folders")))


# --------------------------------------------------------------------------- what the magazines say
def expected_issues(articles_env: dict | None) -> dict[tuple[str, str], dict]:
    """(pub, key) → what the articles envelope knows of each issue: {online: the earliest first_seen of its live
    stories, letter: its editor's letter record's URL ("" — none), letter_seen: that record's first_seen, entries: its
    `issues` map entries}. Keys are drive-style (issue_key); an item or entry that is not readable is skipped."""
    env = _dict(articles_env)
    out: dict[tuple[str, str], dict] = {}

    def slot(pub, key) -> dict | None:
        k = issue_key(pub, key)
        if not k:
            return None
        return out.setdefault((pub, k), {"online": None, "letters": [], "entries": []})

    for it in _list(env.get("items")):
        if not isinstance(it, dict) or it.get("status") == "gone" or it.get("kind") != "article":
            continue
        ex = _dict(it.get("extra"))
        info = slot(ex.get("publication"), ex.get("issue_key"))
        if info is None:
            continue
        seen = _when(it.get("first_seen"))
        if seen and (info["online"] is None or seen < info["online"]):
            info["online"] = seen
        if is_editor_letter(it):
            info["letters"].append((seen, str(it.get("id") or ""), str(it.get("url") or "")))
    issues = env.get("issues")
    pairs = issues.items() if isinstance(issues, dict) else enumerate(_list(issues))
    for map_key, entry in pairs:
        if not isinstance(entry, dict):
            continue
        hint = str(map_key).split(":", 1) if isinstance(map_key, str) else []
        pub = entry.get("publication") or (hint[0] if len(hint) == 2 else None)
        info = slot(pub, entry.get("key") or (hint[1] if len(hint) == 2 else None))
        if info is not None:
            info["entries"].append(entry)
    for info in out.values():
        # the first letter seen (a second "letter-editor-2" record of the same issue is the same page moved)
        latest = datetime.max.replace(tzinfo=timezone.utc)
        letters = sorted(info.pop("letters"), key=lambda r: (r[0] is None, r[0] or latest, r[1]))
        info["letter"] = letters[0][2] if letters else ""
        info["letter_seen"] = letters[0][0] if letters else None
    return out


# --------------------------------------------------------------------------- what the covers archive holds
def drive_covers(drive_env: dict | None) -> tuple[set[tuple[str, str]], dict[str, dict]]:
    """(found, homes) from the Drive envelope's live cover items (extra.cover with a key — the same covers
    drive.duplicate_covers counts). found = every (pub, key) a cover file exists for. homes = pub → where that
    magazine's covers live, from its newest cover that sits in a covers folder: {covers: the covers folder's path
    below the panel (["photos", "AAGrapevine_covers"]), covers_id, panel: the panel folder's Drive name ("" unknown),
    years: {year: its year folder's id ("" unknown)} — the year folders a cover sits in}. A magazine whose covers
    all sit outside a covers folder (drive.cover_of rule b) has a home without ids."""
    env = _dict(drive_env)
    stats = _dict(env.get("stats"))
    panels = {n: str(_dict(p).get("name") or "") for p in _list(stats.get("panel_folders"))
              if isinstance(n := _dict(p).get("panel"), (int, str))}
    found: set[tuple[str, str]] = set()
    best: dict[str, tuple] = {}
    years: dict[tuple, dict[int, str]] = {}          # (pub, covers folder id — or path) → {year: id}
    loose: dict[str, str] = {}                       # pub → a panel name, for a magazine with no covers folder
    for it in _list(env.get("items")):
        if not isinstance(it, dict) or it.get("status", "ok") != "ok":
            continue
        ex = _dict(it.get("extra"))
        c = _dict(ex.get("cover"))
        pub = c.get("pub")
        key = issue_key(pub, c.get("key")) if c.get("key") else None
        if pub not in COVER_PUBS or not key:
            continue
        found.add((pub, key))
        panel = panels.get(ex.get("panel"), "") if isinstance(ex.get("panel"), (int, str)) else ""
        loose.setdefault(pub, panel)
        path = [str(p) for p in _list(ex.get("path"))]
        chain = [str(f) for f in _list(ex.get("folder_chain"))]
        ci = next((i for i in range(len(path) - 1, -1, -1) if is_covers_folder(path[i])), None)
        if ci is None:
            continue
        if ci + 1 < len(path) and _mag_of(path[ci + 1], prefix_ok=False) == pub:
            ci += 1                                  # "photos/Covers/Grapevine/2026" (drive.cover_of reads it): the
                                                     # magazine's own folder below a shared covers folder is its home
        off = len(chain) - len(path)                 # folder_chain = [root, panel, …one id per folder of path]
        covers = tuple(path[:ci + 1])
        covers_id = chain[off + ci] if off >= 0 else ""
        home = (pub, covers_id or covers)            # by the folder's id: two panels' "AAGrapevine_covers" are two homes
        y = _YEAR_FOLDER.fullmatch(path[ci + 1]) if ci + 1 < len(path) else None
        if y:
            years.setdefault(home, {})[int(y[1])] = chain[off + ci + 1] if off >= 0 else ""
        rank = (key, str(it.get("first_seen") or ""), str(it.get("id") or ""))
        if pub not in best or rank > best[pub][0]:
            best[pub] = (rank, covers, covers_id, panel)
    homes = {}
    for pub in {p for p, _k in found}:
        if pub in best:
            _r, covers, covers_id, panel = best[pub]
            homes[pub] = {"covers": list(covers), "covers_id": covers_id, "panel": panel,
                          "years": years.get((pub, covers_id or covers), {})}
        else:
            homes[pub] = {"covers": ["photos", _COVERS_FOLDER[pub]], "covers_id": "", "panel": loose.get(pub, ""),
                          "years": {}}
    return found, homes


# --------------------------------------------------------------------------- the watch
def watch(articles_env: dict | None, drive_env: dict | None, now, today) -> dict | None:
    """status.json `covers_watch` (docs/DATA_SCHEMA.md): {drive_complete, drive_attempted, articles_attempted,
    unrecognized, issues: [one row per watched issue]} — or None when it cannot be judged: an envelope that is not
    one, or no magazine with a live cover in Drive. `now` = this build's time (UTC), `today` = its day in Central
    time. Never raises on odd data: what cannot be read is left out."""
    if not isinstance(articles_env, dict) or not isinstance(drive_env, dict):
        return None
    now = _when(now) or datetime.now(timezone.utc)
    today = _day(today, now)
    found, homes = drive_covers(drive_env)
    if not homes:
        return None
    known = expected_issues(articles_env)
    stats = _dict(drive_env.get("stats"))
    articles_at = _when(articles_env.get("attempted") or articles_env.get("updated"))
    this_month = today.year * 12 + today.month - 1
    low, high = this_month - WINDOW_MONTHS, this_month + AHEAD_MONTHS
    # each magazine's newest issue: the one /read/ and Home show as current (eleventy/latest-issue.js — the newest
    # key over its stories and issue records)
    newest = {pub: max((k for p, k in known if p == pub), default="") for pub in COVER_PUBS}
    settle, grace, no_letter = (timedelta(hours=h) for h in (SETTLE_HOURS, SITE_GRACE_HOURS, NO_LETTER_HOURS))
    rows = []
    for (pub, key), info in known.items():
        if pub not in homes or not low <= _month_index(key) <= high:
            continue
        home = homes[pub]
        entries = info["entries"]
        online, letter_seen = info["online"], info["letter_seen"]
        missing = (pub, key) not in found
        # missing long enough to tell a person: the letter (the cover's own page) online SETTLE_HOURS, or — no letter
        # known — the issue's month has begun and its first story is online SETTLE_HOURS
        since = letter_seen if letter_seen else online if online and today >= date.fromisoformat(f"{key}-01") else None
        ready = bool(missing and since and now - since >= settle)
        site_cover = any(e.get("cover") for e in entries)
        gap, reason = False, ""
        # Only an issue the articles update reads letters for (an `issues` entry: a hub's, or archive_issues') can be
        # a gap — an issue the old code never even tried (the day round 49 went live, January 2027 had no entry) is
        # not "could not read" (review of round 49).
        if key == newest[pub] and entries and not site_cover:
            if letter_seen:
                # the letter was ASKED after the grace (articles.py stamps cover_checked at every try, and keeps the
                # last one when the tries run out) and gave no portrait picture
                due = letter_seen + grace
                asked = any((t := _when(e.get("cover_checked"))) is not None and t >= due for e in entries)
                if now >= due and asked:
                    gap, reason = True, "no-portrait"
            elif online and today >= date.fromisoformat(f"{key}-01"):
                # no letter at all, although the issue's month has begun (a future issue's stories can come weeks
                # before its letter) and the update has run since the grace
                due = online + no_letter
                if now >= due and articles_at and articles_at > due:
                    gap, reason = True, "no-letter"
        picture = next((s for e in entries if isinstance(s := e.get("cover_src"), str)
                        and s.startswith(("https://", "http://"))), "")
        size = next((s for e in entries if isinstance(s := e.get("cover_size"), list) and len(s) == 2
                     and all(_count(v) > 0 for v in s)), None)
        year = int(key[:4])
        year_id = home["years"].get(year)
        folder_id = year_id or home["covers_id"]
        ref = cover_ref(pub, key)
        rows.append({
            "id": f"{pub}:{key}", "pub": pub, "key": key, "magazine": COVER_MAG[pub],
            "label": cover_label(ref, "en"), "label_es": cover_label(ref, "es"),
            "drive": "missing" if missing else "found",
            "ready": ready,
            "file": cover_file_name(pub, key),
            # the year folder to save into, as the committee sees it in Drive (the panel folder first)
            "folder": "/".join([*([home["panel"]] if home["panel"] else []), *home["covers"], str(year)]),
            "folder_url": f"{_DRIVE_FOLDER}{folder_id}" if folder_id else "",
            "year_folder": year_id is not None,     # False: the person makes a folder named just the year first
            "picture": picture, "picture_size": list(size) if size else None,
            "letter": info["letter"],
            "online": _iso(online), "letter_seen": _iso(letter_seen),
            "site_cover": site_cover,
            "site_gap": gap, "site_reason": reason,
        })
    rows.sort(key=lambda r: (-_month_index(r["key"]), COVER_PUBS.index(r["pub"])))
    return {
        "drive_complete": drive_complete(drive_env),
        "drive_attempted": _iso(_when(drive_env.get("attempted") or drive_env.get("updated"))),
        "articles_attempted": _iso(articles_at),
        "unrecognized": _count(stats.get("covers_unrecognized")),
        "issues": rows[:MAX_ROWS],
    }
