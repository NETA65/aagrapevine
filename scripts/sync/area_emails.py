"""The Area's e-mails (NETA 65's Mailchimp list) → data/raw/area_emails.json

Source page: the list's public "Email Campaign Archive" (config: sources.area_emails.archive_url), e.g.
    https://us20.campaign-archive.com/home/?u=1934c8a49913df6c549d88bf7&id=c7b789efa3
It lists the newest e-mails (20 when it was first read, December 2026), newest first, one row each:
    <li class="campaign">12/03/2026 - <a href="http://eepurl.com/MR2TxRrJNu" title="…" target="_blank">Title</a></li>
— the day it was sent (MM/DD/YYYY, the US order), and the e-mail's own link with its subject. No more pages: an
older e-mail falls off the list when a new one comes. (The list's RSS feed has only the newest 10, with each
e-mail's whole text — almost 2 MB: not used.)

What this keeps — it ACCUMULATES: every e-mail ever seen stays (keyed by its link), so the site's list grows past
the page's 20; an e-mail that leaves the page stays too (it still opens at its link). At most KEEP_MAX (300) are
kept, the oldest dropped first. One item per e-mail (kind "email", lang "en" — the Area writes them in English):
  id       "mail:" + the link without its scheme ("mail:eepurl.com/MR2TxRrJNu")
  url      the link as the page gives it, made https, a trailing "/" left out ("http://eepurl.com/ehbOUbnuS-/" →
           "https://eepurl.com/ehbOUbnuS-": both open the same e-mail). Only Mailchimp's addresses are taken —
           eepurl.com, <server>.campaign-archive.com, mailchi.mp, <list>.list-manage.com (MAILCHIMP_HOSTS); a row
           that links anywhere else is left out, and stats.warnings (/status/) names its host
  title    the subject as written (HTML entities read, spaces tidied) — never translated: the pages show it in
           English on /es/ too, marked lang="en"
  date     the day it was sent, "YYYY-MM-DD" (null when the row's date cannot be read — noted in stats.warnings)
  extra.position  where the row was on the page when it was first seen (0 = the top): the e-mails of one day keep
           the archive's order (newest first) — build_data sorts by date, then first_seen, then this
first_seen is when the site first had it (common.merge_items).

A failed request, an answer that is not the archive page, or a page that suddenly lists nothing never deletes
anything: the kept e-mails stay and the envelope says ok=false with the reason ("The Area's e-mails" on /status/).
An empty archive_url switches the reading off (stats.disabled; the e-mails found before stay on /bulletin/). A
request that fails or a page without e-mails keeps the last run's stats (its counts and notes) — but not a
switched-off run's note: once archive_url is set again, a first read that fails must not tell /status/ that the
setting is empty (carried_stats).

ONE request a run (no retry, a 20-second timeout, the answer read up to MAX_BYTES), in the nightly full update and
the midday and evening refreshes (run_all REFRESH_ALSO) — and in a push's quick run that changed archive_url or this
file (scripts/ops/push_modules.py). build_data.py → data/site/area_emails.json → /bulletin/#area-emails
(src/pages/bulletin.njk; contract: docs/DATA_SCHEMA.md → "area_emails.json") — and, since round 51, one What's New
entry per e-mail (build_data.email_news → whatsnew.json → /whats-new/ and the RSS feeds).

A NOTE ON MAILCHIMP'S ROBOTS.TXT
  campaign-archive.com/robots.txt asks every robot but the social networks' link previews to stay away ("Disallow:
  /"): it keeps search engines from crawling the e-mails. This module does not crawl: it asks for the ONE public
  archive page of the Area's own list, as the owner asked (round 46), once per run, with the committee bot's honest
  User-Agent (sources.crawler.user_agent), and never opens an e-mail — the site shows each e-mail's date and subject
  and links to it on Mailchimp. To stop it, set sources.area_emails.archive_url to "" in config/site.yml.

Run:  python -m scripts.sync.area_emails [--dry-run] [--html FILE]
"""
from __future__ import annotations

import argparse
import re
from datetime import date
from urllib.parse import urljoin, urlsplit, urlunsplit

from bs4 import BeautifulSoup, NavigableString

from .common import (PoliteSession, body_capped, clean_text, close_quietly, get_logger, load_config, load_raw,
                     make_item, merge_items, run_module, save_raw)

SOURCE = "area_emails"
log = get_logger(SOURCE)

KEEP_MAX = 300                 # e-mails kept (the oldest dropped first): at the Area's pace, about 5 a month, 5 years
MAX_BYTES = 2_000_000          # the archive page was 44 KB (December 2026): a bigger answer is not the archive page
TIMEOUT = 20
# Mailchimp's own addresses, the only ones an e-mail's link may have (a host or any of its sub-hosts):
#   eepurl.com                 the short links the archive page gives (they forward to campaign-archive.com)
#   campaign-archive.com       the e-mails themselves (us20.campaign-archive.com/?u=…&id=…); older accounts'
#                              campaign-archive1.com / campaign-archive2.com too
#   mailchi.mp                 Mailchimp's hosted pages (mailchi.mp/<account>/<page>)
#   list-manage.com            the list's own address (neta65.us20.list-manage.com: sign-up, preferences)
MAILCHIMP_HOSTS = re.compile(r"(?:^|\.)(?:eepurl\.com|campaign-archive\d*\.com|mailchi\.mp|list-manage\.com)$")
DATE_RE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")


# --------------------------------------------------------------------------- reading the page
def mailchimp_host(host: str | None) -> bool:
    """Is `host` one of Mailchimp's (MAILCHIMP_HOSTS)?"""
    return bool(MAILCHIMP_HOSTS.search((host or "").lower().rstrip(".")))


def email_url(href: str | None, base: str = "") -> str | None:
    """An e-mail's link as kept: https, the host in lower case, no "#…", a trailing "/" left out of a path longer
    than "/" — or None for a link that is not http(s) or not on a Mailchimp host."""
    if not href or not str(href).strip():
        return None
    try:
        p = urlsplit(urljoin(base, str(href).strip()))
        host = (p.hostname or "").lower().rstrip(".")
        port = p.port
    except ValueError:                       # (a broken address: "http://[::1")
        return None
    if p.scheme.lower() not in ("http", "https") or not mailchimp_host(host):
        return None
    path = p.path or "/"
    if len(path) > 1:
        path = path.rstrip("/") or "/"
    netloc = host + (f":{port}" if port and port != 443 and port != 80 else "")
    return urlunsplit(("https", netloc, path, p.query, ""))


def email_id(url: str) -> str:
    """"https://eepurl.com/MR2TxRrJNu" → "mail:eepurl.com/MR2TxRrJNu" (the link without its scheme)."""
    return "mail:" + re.sub(r"^https://", "", url)


def us_date(text: str | None) -> str | None:
    """The first "MM/DD/YYYY" in `text` (the US order: month first) → "YYYY-MM-DD"; None when there is none or it is
    not a real day ("13/03/2026", "02/30/2026")."""
    m = DATE_RE.search(text or "")
    if not m:
        return None
    try:
        return date(int(m[3]), int(m[1]), int(m[2])).isoformat()
    except ValueError:
        return None


def tidy_title(s: str | None) -> str:
    """The subject as written: entities read, spaces (and no-break or zero-width ones) tidied."""
    return clean_text(s).strip(" -–—")


def parse_archive(html: str, page_url: str = "") -> dict:
    """The archive page → {"rows": [{date, title, url, position}], "foreign": [hosts of rows left out], "undated":
    [titles of rows without a readable date], "is_archive": the page has the archive's list}. Rows in the page's
    order (newest first); a link listed twice counts once."""
    soup = BeautifulSoup(html or "", "lxml")
    rows: list[dict] = []
    foreign: list[str] = []
    undated: list[str] = []
    seen: set[str] = set()
    # (the page wraps its rows in a <div> inside the <ul id="archive-list">: the rows are found wherever they are)
    for li in soup.find_all("li", class_="campaign"):
        a = li.find("a", href=True)
        if a is None:
            continue
        title = tidy_title(a.get_text(" ")) or tidy_title(a.get("title"))
        url = email_url(a["href"], page_url)
        if not url:
            try:
                host = (urlsplit(urljoin(page_url, a["href"].strip())).hostname or "").lower()
            except ValueError:
                host = ""
            foreign.append(host or clean_text(a["href"])[:60])
            continue
        if not title or url in seen:
            continue
        seen.add(url)
        # the day: the row's own words before the link ("12/03/2026 - "), never a date in the subject
        lead = []
        for node in li.descendants:
            if node is a:
                break
            if isinstance(node, NavigableString):
                lead.append(str(node))
        day = us_date("".join(lead))
        if not day:
            undated.append(title)
        rows.append({"date": day, "title": title, "url": url, "position": len(rows)})
    return {"rows": rows, "foreign": foreign, "undated": undated,
            "is_archive": bool(soup.find(id="archive-list") or rows)}


# --------------------------------------------------------------------------- keeping them
def to_item(row: dict) -> dict:
    return make_item(id=email_id(row["url"]), source="neta65", kind="email", url=row["url"], title=row["title"],
                     lang="en", date=row.get("date"), extra={"position": row.get("position", 0)})


def sort_key(it: dict) -> tuple:
    """Newest first: the day sent (an undated e-mail by the day the site first had it), then first_seen (an e-mail
    seen later is newer), then the archive's own order (extra.position, the top first)."""
    day = str(it.get("date") or it.get("first_seen") or "")[:10]
    pos = (it.get("extra") or {}).get("position")
    return (day, str(it.get("first_seen") or ""), -(pos if isinstance(pos, int) else 0))


def keep(prev_items: list[dict], rows: list[dict], cap: int = KEEP_MAX) -> tuple[list[dict], int, int]:
    """The kept e-mails after a good read: every one seen before, plus today's rows (an e-mail already kept takes
    today's subject and date — the page is the truth for what it lists — but keeps its first_seen and its
    position), newest first, at most `cap` (the oldest dropped). → (items, new, dropped by the cap)."""
    prev = [i for i in prev_items if isinstance(i, dict) and i.get("id")]
    old_pos = {i["id"]: (i.get("extra") or {}).get("position") for i in prev}
    new_items = []
    for r in rows:
        it = to_item(r)
        if isinstance(old_pos.get(it["id"]), int):
            it["extra"]["position"] = old_pos[it["id"]]
        new_items.append(it)
    merged, added = merge_items(prev, new_items, authoritative=True)
    merged = [{**i, "status": "ok"} for i in merged]          # (an e-mail is never "gone": it opens at its link)
    merged.sort(key=sort_key, reverse=True)
    return merged[:cap], added, max(0, len(merged) - cap)


def settings(cfg: dict | None = None) -> dict:
    """config/site.yml sources.area_emails → {"archive_url"} ("" = switched off)."""
    cfg = load_config() if cfg is None else cfg
    block = ((cfg.get("sources") or {}).get("area_emails") or {})
    block = block if isinstance(block, dict) else {}
    return {"archive_url": clean_text(block.get("archive_url"))}


def fetch(url: str, user_agent: str) -> tuple[str | None, str | None]:
    """ONE request for the archive page → (its text, None) or (None, why not)."""
    host = urlsplit(url).hostname or url
    http = PoliteSession(user_agent=user_agent, min_delay=0.0, respect_robots=False, timeout=TIMEOUT, retries=1)
    r = http.get(url, stream=True)
    if r is None:
        return None, f"no answer from {host}"
    if r.status_code != 200:
        close_quietly(r)
        return None, f"{host} answered HTTP {r.status_code}"
    body = body_capped(r, MAX_BYTES)
    if body is None:
        return None, f"the answer is bigger than {MAX_BYTES // 1_000_000} MB — not the archive page"
    # in the charset the answer names, else UTF-8 (as common.response_text: never ISO-8859-1 by default)
    m = re.search(r"charset=([\w.-]+)", str((r.headers or {}).get("Content-Type") or ""), re.I)
    try:
        return body.decode(m[1] if m else "utf-8", errors="replace"), None
    except LookupError:                        # (a charset Python does not know)
        return body.decode("utf-8", errors="replace"), None


def carried_stats(prev: dict) -> dict | None:
    """The stats a failed run keeps: the last run's (its counts, and its notes for /status/) — but a switched-off
    run's say only that archive_url is empty (stats.disabled + that one note), which is no longer true once the
    reading runs again: those are dropped, the counts kept."""
    stats = prev.get("stats")
    if not isinstance(stats, dict):
        return None
    if stats.get("disabled"):
        stats = {k: v for k, v in stats.items() if k not in ("disabled", "warnings")}
    return stats or None


# --------------------------------------------------------------------------- main
def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="print what was found; do not write data/raw")
    ap.add_argument("--html", help="read a saved copy of the archive page instead of asking for it (testing)")
    args = ap.parse_args(argv)

    cfg = load_config()
    st = settings(cfg)
    prev = load_raw(SOURCE)
    prev_items = [i for i in prev.get("items") or [] if isinstance(i, dict) and i.get("id")]
    url = st["archive_url"]
    if not url and not args.html:
        log.info("sources.area_emails.archive_url is empty — the Area's e-mails are not read")
        if not args.dry_run:
            save_raw(SOURCE, prev_items, ok=True, stats={
                "disabled": True, "kept": len(prev_items),
                "warnings": ["sources.area_emails.archive_url is empty in config/site.yml: the Area's e-mails are not "
                             "read (the ones found before stay on the Bulletin page)"]})
        return

    if args.html:
        with open(args.html, encoding="utf-8") as f:
            html, why = f.read(), None
    else:
        ua = ((cfg.get("sources") or {}).get("crawler") or {}).get("user_agent") or "NETA65-GrapevineCommitteeBot/2.0"
        html, why = fetch(url, ua)
    if html is None:
        log.warning("could not read the archive page (%s) — the %d e-mail(s) found before are kept", why,
                    len(prev_items))
        if not args.dry_run:
            save_raw(SOURCE, prev_items, ok=False, error=f"fetch failed: {why}"[:300], stats=carried_stats(prev))
        return

    try:
        found = parse_archive(html, url)
    except Exception as e:  # noqa: BLE001 — a page surprise never costs the e-mails kept
        log.exception("parse error")
        found, why = {"rows": [], "foreign": [], "undated": [], "is_archive": False}, f"{type(e).__name__}: {e}"
    rows = found["rows"]
    if args.dry_run:
        import json
        print(json.dumps(found, ensure_ascii=False, indent=1))
        return
    if not rows:
        # a page that lists nothing — a changed layout, an error page, another page at the address: nothing is deleted
        err = (f"parse error: {why}" if why else
               "the archive page lists no e-mails (a changed page, or not the archive page?) — the e-mails found "
               "before stay" if found["is_archive"] else
               "the answer is not the Area's e-mail archive page (no list of e-mails on it) — the e-mails found "
               "before stay")
        log.warning(err)
        save_raw(SOURCE, prev_items, ok=False, error=err[:300], stats=carried_stats(prev))
        return

    items, added, capped = keep(prev_items, rows)
    notes: list[str] = []
    if found["foreign"]:
        hosts = sorted(set(found["foreign"]))
        notes.append(f"{len(found['foreign'])} row(s) of the archive page link somewhere that is not Mailchimp "
                     f"({', '.join(hosts[:5])}{', …' if len(hosts) > 5 else ''}) — left out")
    if found["undated"]:
        notes.append(f"{len(found['undated'])} e-mail(s) without a date the site can read (MM/DD/YYYY), listed by the "
                     f"day the site first had them: {', '.join(found['undated'][:3])}")
    if capped:
        notes.append(f"{capped} oldest e-mail(s) left out — the site keeps the newest {KEEP_MAX}")
    stats = {"listed": len(rows), "new": added, "kept": len(items)}
    if notes:
        stats["warnings"] = notes
    save_raw(SOURCE, items, ok=True, stats=stats)
    log.info("the Area's e-mails: %d on the archive page, %d new, %d kept", len(rows), added, len(items))


if __name__ == "__main__":
    raise SystemExit(run_module(SOURCE, main))
