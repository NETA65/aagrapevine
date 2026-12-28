"""Pages built for one browser check, from the site's real templates with settings or data of the check's own, and
served in place of the built ones while the check runs — for a check whose case the day's build may no longer have
(round 39, N1-10): the Shop with a store offer and its banners (OfferBannerGone, tests/browser/test_r12_u7_shop.py: the
offers of config/site.yml end on December 31, 2026), the committee meeting's deck with a meeting ahead that has no
guest speaker (tests/browser/test_r12_u9_meeting_browser.py, test_deck_default_version.py: the last one is December 16,
2026). Before, such a check skipped itself once the calendar moved on — a regression then passed the Code check unseen.
Since round 44 also the games' pages with config/site.yml games.contact_optional the other way round (optional_games:
the round-43 checks that turn the Meetings & contact switch off, while the site's own setting requires the strip); since
round 46 an event's own page from site data of the check's own (build_pages `site_data`: tests/browser/test_r46_events.py,
an online event whose link is shared on request, when the day's build has none still to come); since round 54 a
cancelled event's notice the same way (tests/browser/test_r54_event_pages.py Notice: a made-up workshop a month ahead,
cancelled, with two more like it to come — the day's build has a notice only until a cancelled event's day is over).

    from browser.fixture_pages import build_pages, serving, forced
    pages = build_pages(case, "shop", ["/shop/", "/es/shop/"], site={"store_offers": [...]}, drive=[...])
    with serving(pages):            # the site server answers these addresses with the fixture pages
        ...

build_pages runs one Eleventy build of the src/pages files whose names start with `only` (eleventy.config.js ONLY), for
the site server's path prefix, in memory (toJSON: nothing is written to the checkout), with `site` merged over
config/site.yml's site settings (`meeting` merged over meeting:), `drive` added to the Drive's files, `games` merged
over the `games` global (src/_data/games.js) and `db` (round 46: {file name: its data}, e.g. {"area_emails": {…}})
in place of those data files — and writes the pages asked for into the module's temporary folder. serving() lists them in the site server's overrides file
(scripts/ops/serve_site.mjs --overrides: {"files": {address: file}}), and puts back what was there when it ends.

A check uses the day's build when it has the case, else these pages; GV_BROWSER_FIXTURES=1 makes every such check use
the pages (to try that way on any day: forced()).
"""
from __future__ import annotations

import contextlib
import json
import os
import re
import unittest
from datetime import datetime, timezone
from pathlib import Path

from nodejs import run_js

from .test_site_in_browser import S

BUILD_JS = r"""
process.env.ONLY = input.only;
process.env.PATH_PREFIX = input.prefix;
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-fixture-pages-"));
try {
  const elev = new Eleventy("src", dir, {
    quietMode: true, configPath: "eleventy.config.js",
    config(cfg) {
      cfg.addGlobalData("eleventyComputed", {
        site: (data) => ({ ...data.site, ...(input.site || {}),
          ...(input.meeting ? { meeting: { ...(data.site.meeting || {}), ...input.meeting } } : {}) }),
        ...(input.drive || input.db ? { db: (data) => ({ ...data.db, ...(input.db || {}),
          ...(input.drive ? { drive: { ...(data.db.drive || {}),
            items: [...input.drive, ...(((data.db || {}).drive || {}).items || [])] } } : {}) }) } : {}),
        ...(input.games ? { games: (data) => ({ ...data.games, ...input.games }) } : {}),
      });
    },
  });
  const pages = await elev.toJSON();
  out(Object.fromEntries(pages.filter((p) => p.url && input.want.includes(p.url)).map((p) => [p.url, p.content])));
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""


def forced() -> bool:
    """GV_BROWSER_FIXTURES=1: every check that can use fixture pages uses them, whatever the day's build has."""
    return os.environ.get("GV_BROWSER_FIXTURES", "").strip() == "1"


def build_pages(case: unittest.TestCase, only: str, want: list[str], site: dict | None = None,
                meeting: dict | None = None, drive: list | None = None, games: dict | None = None,
                folder: str = "", db: dict | None = None, site_data: Path | None = None) -> dict[str, Path]:
    """The pages `want` (their addresses without the path prefix: "/shop/", "/orientation/presentations/x.json") built
    as above → {the address as the browser asks for it (with the prefix): the file in the module's temporary folder — in
    its own sub-folder `folder`, for two sets of the same pages}. Every page asked for must be built (a template that no
    longer makes it fails the check, never skips it). `site_data` (since round 46): a folder of site data of the check's
    own read in place of data/site (SITE_DATA, src/_data/db.js) — an events.json with an event of its own: the events'
    pages are planned from the global data, which `drive`-like merges never reach."""
    prefix = S["server"].prefix
    got = run_js(case, BUILD_JS, data={"only": only, "prefix": prefix, "want": want, "site": site, "meeting": meeting,
                                       "drive": drive, "games": games, "db": db}, timeout=600,
                 env={"SITE_DATA": str(site_data)} if site_data else None)
    missing = [w for w in want if w not in got]
    if missing:
        raise AssertionError(f"the fixture build made no {missing} (ONLY={only})")
    base = S["tmp"] / "fixture-pages" / folder if folder else S["tmp"] / "fixture-pages"
    out = {}
    for u, content in got.items():
        f = base / re.sub(r"[^A-Za-z0-9.-]+", "_", u.strip("/") or "home")
        f = f.with_name(f.name + ("" if f.suffix else ".html"))
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(content, encoding="utf-8", newline="\n")
        out[prefix.rstrip("/") + u] = f
    return out


DECK_JSON = "/orientation/presentations/committee-meeting.json"
# a speaker of the test's own: never a real member's name (a first name and a last initial, as the site requires)
TEST_SPEAKER = {"name": "Pat T.", "position": "A service position of the test's own",
                "position_es": "Un cargo de servicio de la prueba", "topic": "A topic of the test's own",
                "topic_es": "Un tema de la prueba"}


def meeting_pages(case: unittest.TestCase) -> dict[str, Path]:
    """The committee meeting's deck (its JSON) and /orientation/ (its card), English and Spanish, built with a guest
    speaker list of the test's own: one speaker (TEST_SPEAKER) at the second meeting ahead — a date the day's deck
    lists (the rule's own, skipped dates left out) —, so the next meeting has NO guest speaker (the list covers its
    month) and the one after it has one: the deck opens on "No guest speaker" until midnight after the next meeting,
    then on its first version, and the card on /orientation/ has its two states (presentations.js cardStates: one
    switch ahead). → build_pages' {address: file}."""
    deck = json.loads((S["site"] / DECK_JSON.lstrip("/")).read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    # a meeting is the deck's own until the midnight after it ("over": tonight's "No guest speaker" stays until then),
    # not only until it starts: from 7 PM to midnight on a meeting night its start is past, yet it is still the next
    # one the card and the deck go by (by start, the speaker landed a meeting late: a card of one state)
    ahead = [r for r in deck["paperwork"]["meetings"] if r["over"] > now]
    if len(ahead) < 2:
        raise AssertionError(f"the built deck lists {len(ahead)} meeting(s) ahead: too few for the test's own speaker")
    host = ahead[1]
    return build_pages(case, "presentations-json,orientation.", [DECK_JSON, "/orientation/", "/es/orientation/"],
                       meeting={"speakers": [{"date": host["ymd"], **TEST_SPEAKER}]})


@contextlib.contextmanager
def serving(pages: dict[str, Path]):
    """While it lasts the site server answers these addresses with these files (S["overrides"] → files); then the
    overrides file is as it was."""
    path: Path = S["overrides"]
    before = path.read_text(encoding="utf-8") if path.exists() else None
    try:
        doc = json.loads(before) if before else {}
    except ValueError:
        doc = {}
    doc = doc if isinstance(doc, dict) else {}
    doc["files"] = {**(doc.get("files") or {}), **{u: str(f) for u, f in pages.items()}}
    path.write_text(json.dumps(doc), encoding="utf-8")
    try:
        yield pages
    finally:
        if before is None:
            path.unlink(missing_ok=True)
        else:
            path.write_text(before, encoding="utf-8")


GAME_PAGES = [("/es" if L == "es" else "") + f"/games/{s}/" for L in ("en", "es")
              for s in ("bingo", "word-search", "crossword", "missing-titles", "prize-wheel", "raffle", "tic-tac-toe")]
_GAMES: dict[tuple, dict[str, str]] = {}


def optional_games(case: unittest.TestCase, contact_optional: bool = True) -> dict[str, Path]:
    """(Round 44) The six games' pages, English and Spanish, built with games.contactOptional = contact_optional — True:
    the round-43 switch a visitor may turn off (config/site.yml games.contact_optional: true); False: the strip required,
    the switch greyed out —, whatever the site's own setting says: build_pages' {address: file}. Built once a run for each
    value (every module's checks share them: each module's temporary folder gets the files again)."""
    want = bool(contact_optional)
    key, sub = (S["server"].prefix, want), "games-optional" if want else "games-required"
    if key not in _GAMES:
        files = build_pages(case, "games", GAME_PAGES, games={"contactOptional": want}, folder=sub)
        _GAMES[key] = {u: f.read_text(encoding="utf-8") for u, f in files.items()}
    out = {}
    for u, html in _GAMES[key].items():
        f = S["tmp"] / "fixture-pages" / sub / (re.sub(r"[^A-Za-z0-9.-]+", "_", u.strip("/")) + ".html")
        if not f.is_file():
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(html, encoding="utf-8", newline="\n")
        out[u] = f
    return out
