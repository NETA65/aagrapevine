"""The committee's e-mails (its Google Group) → data/raw/group_emails.json

Source page: the group's own page (config: links.google_group — the ONE address of the group, which the pages link too),
e.g.  https://groups.google.com/g/grapevine_neta65
Anyone can read it without signing in; only the committee posts there. It lists the newest 30 conversations, newest
first, the pinned ones above them. As read in December 2026 (this group's page, and a dozen other public groups' to
see full pages, pinned posts and replies) it says each conversation TWICE, and this module reads both:
  * its data    a script of its own per block, AF_initDataCallback({key: 'ds:7', hash: '9', data: […], sideChannel: {}});
                — a JavaScript literal, read by read_js (never run). The blocks' names ("ds:7") are not relied on: a
                list of conversations is a block of the form
                    [[<group's number>, "<group's e-mail address>"], <how many the group has>, [<row>, …], "<more>"]
                (the last two only when there are any). There are two of them: the ordinary list, and the pinned posts
                (no rows in it: none is pinned). A row is
                    [[<group's number>, "<conversation id>", "<subject>", "<snippet>", [<seconds>, <nanoseconds>],
                      [<seconds>], <messages>, <1 = pinned>, …, <the senders>, …], […]]
                the first time = the newest message's, as Google shows it (what the list is sorted by).
  * its rows    <div role="row" data-rowid="<conversation id>"> … <a href="./g/<group>/c/<conversation id>">

PRIVACY: the site's data is public. Of a conversation only its id, its subject, its time and whether it is pinned are
ever taken out of the page (read_row): never the sender's name, picture or account number, never the snippet, never an
e-mail address (one written in a subject is replaced by "…") — not in the raw file, not in a log line, not in an error.

What this keeps — it ACCUMULATES like the Area's e-mails (area_emails.py): an e-mail older than the page's oldest row
stays. At most KEEP_MAX (300), the oldest dropped first. One item per conversation (kind "email", source "committee",
lang "en"):
  id       "gmail-group:<group>/<conversation id>" ("gmail-group:<domain>/<group>/…" for a Google Workspace group)
  url      https://groups.google.com/g/<group>/c/<conversation id> — the page's own link, made whole
  title    the subject as written (plain text in the page's data: "&" is "&"), spaces tidied — never translated
  date     the day it was sent, "YYYY-MM-DD", in the site's time zone (Central)
  extra.sent   when it was sent, ISO, UTC. An e-mail already kept keeps its date and its time: a reply moves the
           conversation's time in Google's list, never ours

DELETED in the group = gone from the site: a kept e-mail that is not on a good page although the page reaches back to
it — it lists every conversation the group has, or its oldest ordinary row is not newer than the e-mail (stats.deleted).
And when the group's address changed, the old group's e-mails go with the first good read of the new one (their links are
dead; stats.other_group).

NOTHING is deleted — the kept e-mails stay, the envelope says ok=false with the reason ("The committee's e-mails" on
/status/) — when the request fails, when the answer is not this group's page (a sign-in or consent page, a group closed
to visitors, another group's list), when a row is not in the form above, and when the data and the rows do not name the
same conversations: a changed page is never half believed. A good page that lists NONE while the site has some (the
only e-mail deleted? a bad moment at Google?) deletes nothing either, until a read at least HOLD_CONFIRM_HOURS (12)
later says the same (`empty_since` in the envelope): then they go. A sudden drop from a longer list is held back by
common.save_raw's own guard in the same way. A group that is really empty on the first read is fine.

ONE request a run for the page (no retry, a 20-second timeout, the answer read up to MAX_BYTES), robots.txt respected
(it allows /g/), in the nightly full update and the midday and evening refreshes (run_all REFRESH_ALSO) — and in a push's
quick run that changed links.google_group, sources.group_emails.read or this file (scripts/ops/push_modules.py). It never
opens a conversation. An empty links.google_group, or sources.group_emails.read: false, switches the reading off
(stats.disabled; the e-mails found before stay on the page). build_data.py → data/site/group_emails.json →
/bulletin/#committee-emails (contract: docs/DATA_SCHEMA.md → "group_emails.json"), and one What's New entry per e-mail.

Run:  python -m scripts.sync.group_emails [--dry-run] [--html FILE]
"""
from __future__ import annotations

import argparse
import re
from datetime import datetime, timedelta, timezone
from typing import Any, NamedTuple
from urllib.parse import unquote, urljoin, urlsplit

from bs4 import BeautifulSoup

from .area_emails import carried_stats
from .common import (EMAIL_ADDRESS, HOLD_CONFIRM_HOURS, PoliteSession, body_capped, clean_text, close_quietly, get_logger,
                     held_long_enough, load_config, load_raw, make_item, merge_items, now_iso, parse_iso, run_module,
                     save_raw, site_day, to_iso)

SOURCE = "group_emails"
log = get_logger(SOURCE)

KEEP_MAX = 300                 # e-mails kept (the oldest dropped first), as the Area's
MAX_BYTES = 5_000_000          # the page was 976 KB with one conversation, 1.1 MB with 30 (December 2026)
TIMEOUT = 20
HOST = "groups.google.com"
BASE = f"https://{HOST}/"
ID_PREFIX = "gmail-group:"


# --------------------------------------------------------------------------- the group's address
class Group(NamedTuple):
    name: str                  # in lower case (Google opens a group by any mix of capitals)
    domain: str = ""           # a Google Workspace group's domain; "" = a googlegroups.com one

    @property
    def key(self) -> str:
        return f"{self.domain}/{self.name}" if self.domain else self.name

    @property
    def url(self) -> str:
        return f"{BASE}{f'a/{self.domain}/' if self.domain else ''}g/{self.name}"

    @property
    def address(self) -> str:
        """The group's e-mail address, as the page's data names the group (to compare — never kept nor printed)."""
        return f"{self.name}@{self.domain or 'googlegroups.com'}"


# /g/<group>, /a/<domain>/g/<group> — with or without the "/u/1" a browser signed in to several accounts adds
_PATH = re.compile(r"/(?:u/\d+/)?(?:a/(?P<domain>[a-z0-9-]+(?:\.[a-z0-9-]+)+)/)?(?:u/\d+/)?"
                   r"g/(?P<name>[a-z0-9][a-z0-9._+-]*)(?:/(?P<rest>.*))?", re.I)
_CONVERSATION_ID = re.compile(r"[A-Za-z0-9_-]{5,64}")


def _read_address(url: str) -> tuple[Group, str] | None:
    """(the group, what follows it in the path) of a groups.google.com address; None for any other."""
    try:
        p = urlsplit(url)
        host, port = (p.hostname or "").lower().rstrip("."), p.port
    except ValueError:                       # (a broken address: "http://[::1")
        return None
    if p.scheme.lower() not in ("http", "https") or host != HOST or port not in (None, 80, 443):
        return None
    m = _PATH.fullmatch(unquote(p.path))
    return (Group(m["name"].lower(), (m["domain"] or "").lower()), m["rest"] or "") if m else None


def group_of(url: Any) -> Group | None:
    """The group of the address in the settings ("https://groups.google.com/g/grapevine_neta65", also pasted without its
    https://, or with "/about" or "?hl=en" after it) — None when it is not a Google Groups one."""
    s = clean_text(url)
    if s.lower().startswith(HOST + "/"):
        s = "https://" + s
    got = _read_address(s)
    return got[0] if got else None


def conversation_of(href: Any) -> tuple[Group, str] | None:
    """(the group, the conversation's id) of a link to a conversation ("./g/<group>/c/<id>" as the page writes it, or
    whole); None for any other link."""
    if not isinstance(href, str) or not href.strip():
        return None
    try:
        got = _read_address(urljoin(BASE, href.strip()))
    except ValueError:
        return None
    m = re.fullmatch(r"c/([^/]+)/?", got[1]) if got else None
    return (got[0], m[1]) if got and m and _CONVERSATION_ID.fullmatch(m[1]) else None


def email_url(href: Any) -> str | None:
    """The link of a conversation as kept; None for a link that is not a Google Groups conversation's."""
    got = conversation_of(href)
    return f"{got[0].url}/c/{got[1]}" if got else None


def email_id(group: Group, conversation: str) -> str:
    return f"{ID_PREFIX}{group.key}/{conversation}"


def _split_id(iid: Any) -> tuple[str, str]:
    """"gmail-group:<key>/<conversation>" → (key, conversation)."""
    key, _, conversation = str(iid or "").removeprefix(ID_PREFIX).rpartition("/")
    return key, conversation


# --------------------------------------------------------------------------- a JavaScript literal, read (never run)
_TOKEN = re.compile(r"""\s*(?:(?P<mark>[\[\]{}:,])
                          |(?P<text>"[^"\\]*(?:\\.[^"\\]*)*"|'[^'\\]*(?:\\.[^'\\]*)*')
                          |(?P<number>-?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)
                          |(?P<word>[A-Za-z_$][\w$]*))""", re.X | re.S)
_WORDS = {"null": None, "undefined": None, "true": True, "false": False}
_ESCAPE = re.compile(r"\\(?:u\{([0-9a-fA-F]{1,6})\}|u([0-9a-fA-F]{4})|x([0-9a-fA-F]{2})|(\r\n|.))", re.S)
_ESCAPED = {"n": "\n", "r": "\r", "t": "\t", "b": "\b", "f": "\f", "v": "\v", "0": "\0",
            "\n": "", "\r": "", "\r\n": "", "\u2028": "", "\u2029": ""}         # (a backslash at a line's end: nothing)
_MAX_DEPTH = 60


def _js_text(token: str) -> str:
    def one(m: re.Match) -> str:
        code = m[1] or m[2] or m[3]
        return chr(int(code, 16)) if code else _ESCAPED.get(m[4], m[4])
    s = _ESCAPE.sub(one, token[1:-1])
    # (an emoji written as its two halves, "\ud83c\udf47", becomes one character; half a one alone, "�")
    return s.encode("utf-16", "surrogatepass").decode("utf-16", "replace")


def read_js(text: str, pos: int = 0, _depth: int = 0) -> tuple[Any, int]:
    """The value of the JavaScript literal at `pos` → (the value, where it ends): arrays (an empty place is None),
    objects (their names quoted or not), strings in either quote with every escape, numbers, true / false / null /
    undefined. Anything else — a call, a function, a name — raises ValueError: nothing is ever evaluated."""
    def token(at: int) -> re.Match:
        m = _TOKEN.match(text, at)
        if m is None:
            raise ValueError("not a JavaScript literal")
        return m

    if _depth > _MAX_DEPTH:
        raise ValueError("nested too deep")
    m = token(pos)
    kind, raw, pos = m.lastgroup, m[m.lastgroup], m.end()
    if kind == "text":
        return _js_text(raw), pos
    if kind == "number":
        return (float(raw) if re.search(r"[.eE]", raw) else int(raw)), pos
    if kind == "word" and raw in _WORDS:
        return _WORDS[raw], pos
    if raw == "[":
        out: list[Any] = []
        while True:
            m = token(pos)
            if m["mark"] == "]":
                return out, m.end()
            if m["mark"] == ",":
                out.append(None)
                pos = m.end()
                continue
            value, pos = read_js(text, pos, _depth + 1)
            out.append(value)
            m = token(pos)
            if m["mark"] not in (",", "]"):
                raise ValueError("not a JavaScript literal")
            pos = m.end() if m["mark"] == "," else pos
    if raw == "{":
        doc: dict[str, Any] = {}
        while True:
            m = token(pos)
            if m["mark"] == "}":
                return doc, m.end()
            if m["mark"]:
                raise ValueError("not a JavaScript literal")
            name = _js_text(m["text"]) if m["text"] else m[m.lastgroup]
            m = token(m.end())
            if m["mark"] != ":":
                raise ValueError("not a JavaScript literal")
            doc[name], pos = read_js(text, m.end(), _depth + 1)
            m = token(pos)
            if m["mark"] not in (",", "}"):
                raise ValueError("not a JavaScript literal")
            pos = m.end() if m["mark"] == "," else pos
    raise ValueError("not a JavaScript literal")


# --------------------------------------------------------------------------- reading the page
_CALL = re.compile(r"\s*AF_initDataCallback\(\s*(?=\{)")
# characters nobody sees: controls, zero-width ones and marks that turn the text's direction (never U+200D: it joins the
# parts of an emoji)
_INVISIBLE = re.compile(r"[\x00-\x08\x0e-\x1b\x7f-\x9f\u00ad\u200b\u200e\u200f\u202a-\u202e\u2060-\u2069\ufeff]")


def tidy_title(s: Any) -> str:
    """The subject as written, on one line, its spaces tidied. It is plain text already ("Dates & Updates"), so no entity
    is read in it: "Dates &notes" stays as it is. An e-mail address in it is left out ("…"): the site keeps none."""
    s = _INVISIBLE.sub("", s if isinstance(s, str) else "")
    return re.sub(r"\s+", " ", EMAIL_ADDRESS.sub("…", s)).strip()


def data_blocks(soup: BeautifulSoup) -> list[Any]:
    """The `data` of each AF_initDataCallback({…}) script of the page. Each block is a script of its own: one that does
    not BEGIN with the call is not read, so nothing written in a subject or a description can pass for a block."""
    out = []
    for script in soup.find_all("script"):
        text = script.string or ""
        m = _CALL.match(text)
        if not m:
            continue
        try:
            block, _end = read_js(text, m.end())
        except ValueError:                   # (a block in another form: the check against the rows tells if it matters)
            continue
        if isinstance(block, dict):
            out.append(block.get("data"))
    return out


def _is_list_of_conversations(d: Any) -> bool:
    """[[number, address], how many, [rows]?, …] — the form of the page's two lists, and of no other block."""
    return (isinstance(d, list) and len(d) >= 2 and isinstance(d[0], list) and len(d[0]) >= 2
            and all(isinstance(x, str) for x in d[0][:2]) and "@" in d[0][1]
            and type(d[1]) is int and d[1] >= 0 and (len(d) == 2 or d[2] is None or isinstance(d[2], list)))


def read_row(entry: Any, latest: datetime) -> dict | None:
    """One row of a list → {id, title, sent, pinned} — all this module ever takes from a conversation (PRIVACY) — or
    None when it is not in the form the page had (more fields after them never matter): its id, its subject (Google
    gives "" for none), its snippet, its time — which is not later than `latest`."""
    row = entry[0] if isinstance(entry, list) and entry and isinstance(entry[0], list) else entry
    if not isinstance(row, list) or len(row) < 5 or not isinstance(row[1], str) or not _CONVERSATION_ID.fullmatch(row[1]) \
            or not all(v is None or isinstance(v, str) for v in row[2:4]):
        return None
    when = row[4]
    if not (isinstance(when, list) and when and type(when[0]) is int and 0 < when[0] <= latest.timestamp()):
        return None
    return {"id": row[1], "title": tidy_title(row[2]), "sent": to_iso(datetime.fromtimestamp(when[0], timezone.utc)),
            "pinned": len(row) > 7 and row[7] == 1}


def parse_group(html: str | None, group: Group, now: datetime | None = None) -> dict:
    """The group's page → {"problem": why it is not believed, or None, "rows": [{id, title, sent, pinned}] in the page's
    order, "total": how many conversations the group has, "complete": the page lists them all, "reach": the time of its
    oldest ordinary row (None when its order says nothing)}. A page with a problem gives no rows."""
    def no(why: str) -> dict:
        return {"problem": why, "rows": [], "total": None, "complete": False, "reach": None}

    now = now or datetime.now(timezone.utc)
    soup = BeautifulSoup(html or "", "lxml")
    lists = [d for d in data_blocks(soup) if _is_list_of_conversations(d)]
    ours = [d for d in lists if d[0][1].strip().lower() == group.address]
    if not ours:
        return no("the page lists the conversations of another group" if lists else
                  "the answer does not show the group's conversations (a sign-in or consent page, a group closed to "
                  "visitors, or a changed page?)")
    found: dict[str, dict] = {}
    for d in ours:
        for entry in (d[2] if len(d) > 2 and d[2] else []):
            r = read_row(entry, now + timedelta(days=1))
            if r is None:
                return no("a conversation on the group's page is not in the form the site can read (a changed page?)")
            found[r["id"]] = {**r, "pinned": r["pinned"] or found.get(r["id"], {}).get("pinned", False)}
    # the second witness: the rows the page shows, each with its own link to that conversation of this group
    order: list[str] = []
    linked: set[str] = set()
    for el in soup.find_all(attrs={"data-rowid": True}):
        cid = str(el["data-rowid"]).strip()
        if cid not in order:
            order.append(cid)
        if any(conversation_of(a["href"]) == (group, cid) for a in el.find_all("a", href=True)):
            linked.add(cid)
    if not set(order) == set(found) == linked:
        return no(f"the group's page does not agree with itself: {len(found)} conversation(s) in its data, {len(order)} "
                  f"row(s), {len(linked)} with their link (a changed page?)")
    total = max(d[1] for d in ours)
    if not found and total:
        return no(f"the group's page says it has {total} conversation(s) but lists none (a changed page?)")
    rows = [found[cid] for cid in order]
    more = any(len(d) > 3 and d[3] for d in ours)            # the list goes on (the next page's mark)
    times = [r["sent"] for r in rows if not r["pinned"]]     # (a pinned post sits on top, however old it is)
    newest_first = all(a >= b for a, b in zip(times, times[1:]))
    return {"problem": None, "rows": rows, "total": total, "complete": not more and len(rows) >= total,
            "reach": times[-1] if times and newest_first else None}


# --------------------------------------------------------------------------- keeping them
def to_item(row: dict, group: Group) -> dict:
    it = make_item(id=email_id(group, row["id"]), source="committee", kind="email", url=f"{group.url}/c/{row['id']}",
                   title=row["title"], lang="en", date=site_day(row["sent"]), extra={"sent": row["sent"]})
    return {**it, "title": row["title"]}     # (make_item reads entities in a title; a subject has none — tidy_title)


def sent_of(it: dict) -> str | None:
    """When a kept e-mail was sent (extra.sent), ISO, UTC; None when it is not a time (a hand-edited file)."""
    sent = (it.get("extra") or {}).get("sent")
    return to_iso(parse_iso(sent)) if isinstance(sent, str) and "T" in sent else None


def sort_key(it: dict) -> tuple:
    """Newest first (reverse=True): when it was sent, else its day, else when the site first had it."""
    return (sent_of(it) or str(it.get("date") or it.get("first_seen") or ""), str(it.get("first_seen") or ""),
            str(it.get("id")))


def deleted_in_group(it: dict, found: dict) -> bool:
    """Is a kept e-mail that a good page does not list deleted in the group? Yes when the page reaches back to it: it
    lists all there are, or its oldest ordinary row is not newer than the e-mail."""
    sent = sent_of(it)
    return found["complete"] or bool(found["reach"] and sent and sent >= found["reach"])


def keep(prev_items: list[dict], found: dict, group: Group, cap: int = KEEP_MAX) -> dict:
    """The kept e-mails after a good read → {"items" (newest first, at most `cap`), "new", "deleted" (kept before,
    deleted in the group since), "other_group" (ids: of the group the settings named before), "capped", "untitled"}."""
    prev = [i for i in prev_items if isinstance(i, dict) and i.get("id")]
    listed = {r["id"] for r in found["rows"]}
    stay, other_group, deleted = [], [], 0
    for it in prev:
        key, cid = _split_id(it["id"])
        if key != group.key:
            other_group.append(it["id"])
        elif cid not in listed and deleted_in_group(it, found):
            deleted += 1
        else:
            stay.append(it)
    had = {i["id"]: i for i in stay}
    rows = [r for r in found["rows"] if r["title"]]
    new_items = []
    for r in rows:
        it = to_item(r, group)
        old = had.get(it["id"])
        if old and sent_of(old):             # (a reply moves the conversation's time in Google's list, never ours)
            it["date"], it["extra"] = old.get("date") or site_day(sent_of(old)), {"sent": sent_of(old)}
        new_items.append(it)
    merged, added = merge_items(stay, new_items, authoritative=True)
    merged = sorted(({**i, "status": "ok"} for i in merged), key=sort_key, reverse=True)
    return {"items": merged[:cap], "new": added, "deleted": deleted, "other_group": other_group,
            "capped": max(0, len(merged) - cap), "untitled": len(found["rows"]) - len(rows)}


# --------------------------------------------------------------------------- the settings and the request
def settings(cfg: dict | None = None) -> dict:
    """config/site.yml → {"url": links.google_group as written, "group": its Group (None: not a Google Groups address),
    "read": sources.group_emails.read — on unless it says false}."""
    cfg = load_config() if cfg is None else cfg
    links, sources = cfg.get("links"), cfg.get("sources")
    block = sources.get("group_emails") if isinstance(sources, dict) else None
    read = block.get("read") if isinstance(block, dict) else None
    url = clean_text(links.get("google_group")) if isinstance(links, dict) else ""
    return {"url": url, "group": group_of(url), "read": str(read).strip().lower() not in ("false", "no", "off", "0")}


def fetch(url: str, user_agent: str) -> tuple[str | None, str | None]:
    """ONE request for the group's page (robots.txt first) → (its text, None) or (None, why not)."""
    http = PoliteSession(user_agent=user_agent, min_delay=0.0, respect_robots=True, timeout=TIMEOUT, retries=1)
    r = http.get(url, stream=True)
    if r is None:
        why = getattr(http, "last_failure", None)
        return None, (f"the robots.txt of {HOST} does not allow it" if why == "robots" else
                      f"the robots.txt of {HOST} could not be read" if str(why).startswith("robots") else
                      f"no answer from {HOST}")
    if r.status_code != 200:
        close_quietly(r)
        return None, f"{HOST} answered HTTP {r.status_code}"
    at = urlsplit(str(getattr(r, "url", None) or url))       # (where Google sent us)
    host = (at.hostname or "").lower()
    if host != HOST or at.path.startswith("/access-error"):
        close_quietly(r)
        return None, ("Google does not open this group to visitors (a private or deleted group, or a wrong address in "
                      "links.google_group?)" if host == HOST else f"the answer came from {host}, not from the group's page")
    body = body_capped(r, MAX_BYTES)
    if body is None:
        return None, f"the answer is bigger than {MAX_BYTES // 1_000_000} MB — not the group's page"
    return body.decode("utf-8", errors="replace"), None


# --------------------------------------------------------------------------- main
def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="print what was found; do not write data/raw")
    ap.add_argument("--html", help="read a saved copy of the group's page instead of asking for it (testing)")
    args = ap.parse_args(argv)

    cfg = load_config()
    st = settings(cfg)
    group = st["group"]
    prev = load_raw(SOURCE)
    prev_items = [i for i in prev.get("items") or [] if isinstance(i, dict) and i.get("id")]

    def failed(why: str, empty_since: str | None = prev.get("empty_since")) -> None:
        """Nothing is deleted: the e-mails found before stay, and the envelope says why (`empty_since` stays too)."""
        log.warning("%s — the %d e-mail(s) found before stay", why, len(prev_items))
        if not args.dry_run:
            save_raw(SOURCE, prev_items, ok=False, error=why[:300], stats=carried_stats(prev),
                     extra={"empty_since": empty_since} if empty_since else None)

    if not st["url"] or not st["read"]:
        why = ("links.google_group is empty" if not st["url"] else
               "sources.group_emails.read is false") + " in config/site.yml"
        log.info("%s — the committee's e-mails are not read", why)
        if not args.dry_run:
            save_raw(SOURCE, prev_items, ok=True, stats={
                "disabled": True, "kept": len(prev_items),
                "warnings": [f"{why}: the committee's e-mails are not read (the ones found before stay on the Bulletin "
                             "page)"]})
        return
    if group is None:
        failed(f"links.google_group in config/site.yml is not the address of a Google Group ({BASE}g/…)")
        return

    if args.html:
        with open(args.html, encoding="utf-8") as f:
            html = f.read()
    else:
        ua = ((cfg.get("sources") or {}).get("crawler") or {}).get("user_agent") or "NETA65-GrapevineCommitteeBot/2.0"
        html, why = fetch(group.url, ua)
        if html is None:
            failed(f"fetch failed: {why}")
            return
    try:
        found = parse_group(html, group, parse_iso(now_iso()))
    except Exception as e:  # noqa: BLE001 — a page surprise never costs the e-mails kept
        # (only the kind of error is said: its text could quote the page — PRIVACY)
        found = {"problem": f"the group's page could not be read ({type(e).__name__})", "rows": []}
    if args.dry_run:
        import json
        print(json.dumps(found, ensure_ascii=False, indent=1))
        return
    if found["problem"]:
        failed(found["problem"])
        return

    mine = [i["id"] for i in prev_items if _split_id(i["id"])[0] == group.key]
    gone: list[str] = []
    if mine and not found["rows"]:
        since = str(prev.get("empty_since") or now_iso())
        if not held_long_enough(since, now_iso()):
            failed(f"the group's page lists no e-mails, but the site has {len(mine)} — they stay until a read at least "
                   f"{HOLD_CONFIRM_HOURS} hours after the first one that said so ({since}) says the same", since)
            return
        log.warning("the group's page has listed no e-mails since %s — the %d kept go", since, len(mine))
        gone = mine

    got = keep(prev_items, found, group)
    items = got["items"]
    notes: list[str] = []
    if got["untitled"]:
        notes.append(f"{got['untitled']} e-mail(s) of the group without a subject — left out")
    if got["capped"]:
        notes.append(f"{got['capped']} oldest e-mail(s) left out — the site keeps the newest {KEEP_MAX}")
    if found["rows"] and not found["complete"] and not found["reach"]:
        notes.append("the group's page did not list its e-mails newest first: this time the site could not tell whether "
                     "one was deleted there")
    stats = {"listed": len(found["rows"]), "new": got["new"], "deleted": got["deleted"], "kept": len(items)}
    if got["other_group"]:
        stats["other_group"] = len(got["other_group"])
    if notes:
        stats["warnings"] = notes
    # (`confirmed`: gone on purpose — the group's address changed, or it has been empty for 12 hours —, so save_raw's
    # guard does not hold them back; any other sudden drop it does)
    save_raw(SOURCE, items, ok=True, stats=stats, confirmed=[*got["other_group"], *gone])
    log.info("the committee's e-mails: %d on the group's page, %d new, %d deleted there, %d kept", len(found["rows"]),
             got["new"], got["deleted"], len(items))


if __name__ == "__main__":
    raise SystemExit(run_module(SOURCE, main))
