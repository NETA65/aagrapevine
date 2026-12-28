"""Round 37 · every event's own page, every monthly series' page — built at every build from the data alone
(eleventy/event-pages.js eventPagePlan: which page, its tier, its address; eleventy/event-page-model.js eventPageData:
what it says; the templates src/pages/event-share-leaf.njk and event-share-series.njk (/events/series/<key>/);
src/_includes/partials/event-page.njk). A build of those templates and the sitemap (ONLY=event-share,sitemap) from a
fixture (SITE_DATA: never the day's data) at a fixed moment in 2099:

  * Tiers        — since round 43 every event's page (a series' date, an outside calendar's, one that is over too) and
                   every series' page is indexable — its own canonical, its twin by hreflang, the site's graph — and
                   the sitemap's event addresses are exactly those; no two pages of a language share a <title>, a
                   description or an h1 (a date's h1 names its day); every description ≤ 160 characters; the [seo] check
                   finds nothing; no page forwards (no location.replace).
  * Each kind    — (round 54: the page reworked, then amended — the owner's round-37 list is back inside the new
                   layout) Details is the ONE complete block (what, when, where with a map, how to join with a real
                   link — the link, the meeting ID and the passcode of its file's own line, each in data-nosnippet +
                   translate="no"; the passcode nowhere else in the build —, language, cost, who,
                   organizer, questions, "Part of"), first in the page; the lede one sentence without the day or the
                   place; "About this event" the text, the outside page named for what it is (never "Organizer's
                   page", never offered twice) and Share; the flyer large (its own, never another event's); "Useful
                   links": the rows of its KIND in the kind's order — a workshop's presentation first, with "Start
                   the presentation" (/orientation/?present=<deck> and its card), the booth display with "Start the
                   display" (/about/#booth, /about/?booth=start — never `bs`, which would replace that device's booth
                   settings), its Bingo cards filled in (lang, magazine, occasion, title, day), then its guides; a
                   GSR/DCM orientation and an assembly: the Bingo cards (the committee brings a table), the Area's
                   pages — no booth display; an event held online only: no Bingo, no booth tool; a workshop's
                   "Similar events" — past ones of its kind as cards with their flyers, then the flyers of OTHER
                   similar events, nothing twice, never its own; "More events" ONE section with ONE "See all
                   events", the next of its kind first; a series' page: ONE dates section — its next date as a card,
                   every date a chip to its page; a date's page: the dates around its own as chips.
  * Privacy      — an event that is over shows no way to join (no meeting ID, no online link, no calendar menu, never its
                   body — its summary without how to join), and (round 54) no action in its hero, no cost, who can
                   come, questions or map in its Details, no Bingo cards, "This event took place on <day>" with the
                   next one of its kind — its presentation, the booth display and its guides stay; no ld+json or meta
                   description gives a meeting link, ID or code; only a "leaf" carries its Event; an online meeting's
                   share picture is never its flyer, which prints how to join (round 43).
  * Lastmod      — the blocks that change with OTHER events and the months ("More events" — the next of its kind
                   first —, "Similar events", the magazines, a date's chips) are data-lastmod="skip"
                   (eleventy/lastmod.js leaves them out of the page's date); a series' list of its dates is its own
                   content.
  * Magazines    — the magazines of an event's month only when an issue of that month is out (round 54: never two
                   "Coming soon" tiles), never once it is over; on EVERY date of the Grapevine Meeting and on its
                   series' page Grapevine's issue — its month's when that one is out, else the newest one under its
                   own name (a second build, with one Grapevine issue).
  * Automation   — that second build has one more event file (a GVR/RLV orientation, a kind the first data lacks) and
                   one more dated Drive flyer: both get their pages, in the sitemap, with their kind's sections — no
                   template, no list written by hand.
  * Parity       — the content/events `type:` values the sync accepts (scripts/sync/announcements.py EVENT_TYPES) are
                   exactly the page kinds (eleventy/event-pages.js EVENT_KINDS).
  * Every kind   — the model alone (eventPageData) on a settings fixture: each kind's rows, a subsequence of the ONE
                   list (EVENT_KINDS resources: an event's agenda first), the Bingo row by kind and only at a place, a
                   GVR / RLV 101 lesson's own summary, the workshop guides (the Spanish one first on an event held in
                   Spanish, another language marked), an event's outside pages named for what they are (a site's home
                   page "Website: …", a magazine's listing, a Drive / Docs file, never a meeting's room or its own
                   flyer), Details' rows by kind (how to join, the passcode, "Part of", "Moved from <day>", none once
                   over but when, where, language, organizer and its series), "More events" (the next of its kind,
                   then the events nearest to ITS day — one-off events too), "Similar events" (never its own flyer,
                   a cancelled event's, one of its own series, or one shown as a card), a tentative event's banner
                   saying WHAT is open, our committee's name in Spanish, no language guessed. (round 54's second
                   review) An event over several days WITH clock times keeps its hours (hero, "When", share text, its
                   small card); a past date of a series that goes on keeps its organizer's label in the present, as
                   its lede; a series' lede names its next date's time apart (the page keeps it on one line); a past
                   flyer's picture is the 320px one whatever its record's own; and — records the lists do not have
                   today, on a small list of their own — a bare listing of a magazine's calendar titled as a workshop
                   or a GSR/DCM orientation keeps its listing once over and never says "Who can come", and an
                   event's own outside page may be http://.

The settings: the build reads config/site.yml, config/presentations and config/orientation.yml as the committee keeps
them (a gated test — scripts/ops/gate_tests.py: the committee's edits may never stop the publishing), so what these
pages show from them FOLLOWS them here: the monthly series' dates are the ones config/site.yml's rules give (the
series' checks only for a series that is on), a presentation's or a lesson's link only when it is there, the links
config/site.yml gives. "Every kind" builds nothing and reads none of them (its own settings, decks and lessons).

Runs Eleventy with Node.js (tests/nodejs.py); skipped without Node.js / the npm packages.

    python -m unittest tests.test_r37_event_pages -v
"""
from __future__ import annotations

import html
import json
import re
import shutil
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import run_js  # noqa: E402
from test_r37_spine import CW, GVM, LVW, TALK, CW_PLACE, SAT, WED, at, item, nth_weekday, place, series_date  # noqa: E402
from test_r37_spine import SITE as SPINE_SITE  # noqa: E402

NOW = "2099-01-10T18:00:00Z"
BASE = "https://x.test"
OWN = "1OwnFlyerAbCdEfGhIjKlMnOpQr"
OTHER = "1OtherFlyerAbCdEfGhIjKlMnOp"
PAST_FLYER = "1PastFlyerAbCdEfGhIjKlMnOpQ"
NEW_FLYER = "1NewDatedFlyerAbCdEfGhIjKl"
TYLER = place("Grupo Uno", "100 Main St", "Tyler", "75702")
PLANO = place("Hall Dos", "2 Elm St", "Plano", "75074")
LONGVIEW = place("Grupo Tres", "3 Oak St", "Longview", "75601")
PAST_SUMMARY = "Learn to write your story. Join on Zoom (meeting ID 987 654 3210, passcode zz65)."
PAST_BODY = "Learn to write your story. Bring a pen and paper. Zoom meeting ID 987 654 3210, passcode zz65."
SVG_FLYER = "https://www.aalavina.org/sites/default/files/flyer.svg"
JPG_FLYER = "https://www.aagrapevine.org/sites/default/files/flyer.jpg"

WS = "2099-02-06-lv-writing-workshop-tyler"
PAST = "2098-12-05-gv-writing-workshop-plano"
ASM = "2099-03-20-test-spring-assembly"
GSR = "2099-01-24-gsr-dcm-orientation-west"
ONLINE = "2099-02-20-lv-information-workshop-online"
ONLINE_CODE = "pc55x7"                  # (its passcode, a line of its file: round 54)
CAL = "ev-lv-calendar-lvcal1"
SVG = "ev-lv-calendar-svgflyer"
JPG = "ev-gv-calendar-jpgflyer"
# the monthly series the event pages are checked on — their dates are config/site.yml's (settings(), below)
SERIES = ("citywide-dallas", "grapevine-meeting")
cw = [nth_weekday(2099, m, SAT, 2) for m in (1, 2, 3)]
gvm = [nth_weekday(2099, m, WED, 1) for m in (2, 3)]
CW_DATES = [f"ev-recurring-citywide-dallas-{d.isoformat()}" for d in cw]   # (Every kind's own settings: SPINE_SITE)

EVENTS = [
    # a district's La Viña writing workshop with its flyer: a leaf
    item(WS, "La Viña Writing Workshop — Tyler", at(date(2099, 2, 6), "19:00"), at(date(2099, 2, 6), "21:00"),
         title_es="Taller de Escritura de La Viña — Tyler", tags=["workshop", "la-vina"],
         flyer_url=f"https://drive.google.com/file/d/{OWN}/view", organizer="District 99 La Viña Committee", **TYLER),
    # one that is over, hybrid: its summary and body give its Zoom room — and (round 54) its file gave the passcode
    # in a line of its own too (`passcode:`): no page shows it once the event is over
    item(PAST, "Grapevine Writing Workshop — Plano", at(date(2098, 12, 5), "14:00"), at(date(2098, 12, 5), "17:00"),
         tags=["workshop", "grapevine"], summary=PAST_SUMMARY, body_md=PAST_BODY, past=True,
         flyer_url=f"https://drive.google.com/file/d/{PAST_FLYER}/view",
         online_url="https://us02web.zoom.us/j/9876543210?pwd=zzz", meeting_id="987 654 3210", passcode="zz65", platform="Zoom", **PLANO),
    # the Area's assembly with its page on the Area's site: a leaf too (round 43; its page there is sameAs)
    item(ASM, "Test Spring Assembly", "2099-03-20", "2099-03-22", url="https://neta65.org/event/test-assembly/",
         tags=["neta65", "assembly"], **PLANO),
    # the Area's GSR/DCM orientation: a leaf
    item(GSR, "GSR/DCM Orientation — West", at(date(2099, 1, 24), "13:00"), at(date(2099, 1, 24), "17:30"),
         tags=["neta65", "gsr-dcm-orientation"], **TYLER),
    # an online-only information workshop: no Event markup — its file gives the passcode too (round 54: `passcode:`)
    item(ONLINE, "La Viña Information Workshop (online)", at(date(2099, 2, 20), "10:00"), at(date(2099, 2, 20), "12:00"),
         tags=["workshop", "la-vina"], online_url="https://us02web.zoom.us/j/5555555555", platform="Zoom",
         meeting_id="555 555 5555", passcode=ONLINE_CODE),
    # La Viña's own calendar, at a street address
    item("lvcal1", "Reunión de Prueba", "2099-02-28", "2099-02-28", category="lv-calendar", source="calendar",
         url="https://www.aalavina.org/get-involved/events/2099-02-28/prueba", location="Salón Uno, 1 Main St, Dallas, TX 75201"),
    # the magazines' calendars with a flyer each: an SVG (no picture the previews show: the committee's share card)
    # and a JPEG (itself) — their heads as rendered
    item("svgflyer", "Reunión del Volante SVG", at(date(2099, 6, 1), "14:00"), at(date(2099, 6, 1), "15:00"),
         category="lv-calendar", source="calendar", flyer_url=SVG_FLYER, flyer_thumb=SVG_FLYER),
    # (… which names the event's own website, its address more than its bare host)
    item("jpgflyer", "Grapevine JPEG Flyer Gathering", at(date(2099, 7, 1), "14:00"), at(date(2099, 7, 1), "15:00"),
         category="gv-calendar", source="calendar", flyer_url=JPG_FLYER, flyer_thumb=JPG_FLYER,
         website="https://www.jamboree.example.org/home"),
    # (+ the CityWide booth's and the Grapevine Meeting's next dates as config/site.yml gives them: events(), below —
    # a page each, and each series' own page)
]
DRIVE = [
    {"id": f"drive:{fid}", "source": "drive", "kind": "photo", "url": f"https://drive.google.com/file/d/{fid}/view",
     "title": title, "lang": "es", "date": "2098-12-01", "category": "flyers", "status": "ok", "tags": [],
     "extra": {"file_id": fid, "view_url": f"https://drive.google.com/file/d/{fid}/view"}}
    for fid, title in ((OWN, "Taller de Escritura de La Viña - Grupo Uno, Tyler"),
                       (OTHER, "Taller de Escritura de La Viña - Grupo Dos, Plano"),
                       # (the flyer of the workshop that is over: a similar event's — shown with its card, never twice)
                       (PAST_FLYER, "Grapevine Writing Workshop - Hall Dos, Plano"))
]
# The second build's Grapevine issue (data/site/articles.json: an issue record and one of its stories): February 2099
# is out — the month of the Grapevine Meeting's first date and of the writing workshop —, no other month is
ISSUE_URL = "https://www.aagrapevine.org/magazine/2099/feb"
ARTICLES = {"updated": "2099-01-10T18:00:00Z",
            "issues": [{"id": "gv:2099-02", "publication": "gv", "key": "2099-02", "label": "February 2099", "url": ISSUE_URL,
                        "cover": "/assets/cache/articles/zz-feb-2099.webp", "theme": "Test Theme"}],
            "items": [{"id": "gv:story-1", "source": "grapevine", "kind": "article", "status": "ok", "title": "A Test Story",
                       "lang": "en", "url": ISSUE_URL + "/a-test-story", "date": "2099-02-01", "category": "gv",
                       "extra": {"publication": "gv", "issue_key": "2099-02", "issue_url": ISSUE_URL}}]}
# the second build's additions: an event file of a kind the first data lacks, and a dated Drive flyer's event
NEW = "2099-02-13-gvr-rlv-orientation-longview"
NEW_EVENTS = [
    item(NEW, "GVR/RLV Orientation Workshop — Longview", at(date(2099, 2, 13), "10:00"), at(date(2099, 2, 13), "13:00"),
         title_es="Taller de orientación para RLV y GVR — Longview", tags=["workshop"], **LONGVIEW),
    {**item(f"flyer-{NEW_FLYER}", "Grapevine Writing Workshop - Grupo Cuatro, Paris", at(date(2099, 3, 6), "15:00"),
            at(date(2099, 3, 6), "17:00"), category="flyer", source="drive", ident=f"ev:flyer:{NEW_FLYER}",
            url=f"https://drive.google.com/file/d/{NEW_FLYER}/view", drive_id=NEW_FLYER,
            **place("Grupo Cuatro", "4 Pine St", "Paris", "75460")), "tags": []},
]

# What the build reads from the committee's settings, as they are today (see the module's docstring): each series' next
# 6 dates after NOW as config/site.yml's rule gives them (seriesNext — the records build_data writes for them, its
# page's title words, its kind, how to join it), the presentations and the GVR / RLV 101 lessons there are, whether
# the committee meeting has a date to come, config/site.yml's links and the committee's names.
SETTINGS_JS = r"""
const C = await imp("eleventy/filters/committee.js");
const P = await imp("eleventy/event-pages.js");
const val = async (m) => { const d = (await imp(m)).default; return typeof d === "function" ? await d() : d; };
const site = { ...(await val("src/_data/site.js")), built: input.now, url: input.base };
const now = new Date(input.now);
const series = {};
for (const key of input.keys) {
  const s = C.seriesNext(site, key, "en", [], { now, n: 6 });
  if (!s) continue;
  const k = P.eventKind(s.next, site);
  series[key] = { title: s.title, recurrenceDay: s.recurrenceDay, items: s.dates.map((d) => d.item),
    anchors: s.dates.map((d) => d.anchor), meetingId: (s.join && s.join.id) || "", online: (s.join && s.join.url) || "",
    kind: k.kind, deck: k.deck, link: s.next.linkExternal ? String(s.next.link || "") : "" };
}
out({ series, decks: ((await val("src/_data/presentations.js")).decks || []).map((d) => d.id),
      lessons: ((await val("src/_data/orientation.js")).lessons || []).map((l) => l.id),
      meeting: !!C.normalizeEvents([], site, "en", { monthsBack: 0, monthsAhead: 14, now }).find((e) => e.committee && !e.past),
      gvrRegister: (site.links || {}).gvr_register || "", committee: site.committee || "",
      committeeEs: site.committee_es || site.committee || "", area: site.area || "", areaEs: site.area_es || site.area || "" });
"""
_settings: dict | None = None


def settings(case: unittest.TestCase) -> dict:
    global _settings
    if _settings is None:
        _settings = run_js(case, SETTINGS_JS, data={"keys": list(SERIES), "now": NOW, "base": BASE}, now=NOW)
    return _settings


def events(case: unittest.TestCase) -> list:
    """The fixture's events, with each series' next dates as the settings give them."""
    return EVENTS + [it for s in settings(case)["series"].values() for it in s["items"]]


def join_words(case: unittest.TestCase) -> tuple:
    """The ways in no machine copy may give: the fixture's, and the settings' series' (their codes, their links)."""
    s = settings(case)["series"].values()
    return JOIN + tuple(w for x in s for w in (x["meetingId"], re.sub(r"^https?://(?:www\.)?", "", x["online"])) if w)


BUILD_JS = r"""
// (and the deadlines' calendar: an event page links it in its language, /es/deadlines.ics)
process.env.ONLY = "event-share,sitemap,deadlines-ics";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const C = await imp("eleventy/seo-check.js");
const LM = await imp("eleventy/lastmod.js");
const K = await imp("eleventy/filters/committee.js");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r37-evp-"));
try {
  const elev = new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js" });
  const pages = await elev.toJSON();
  const site = (await imp("src/_data/site.js")).default();
  const want = {};
  for (const lang of ["en", "es"]) {
    const evs = filters.cmCollapseRecurring(filters.cmEvents(input.items, { ...site, built: input.now }, lang)).filter((e) => !e.past);
    want[lang] = K.eventLd(evs, site, lang, site.url + (lang === "es" ? "/es" : "") + "/events/");
  }
  const ev = pages.filter((p) => /\/events\/./.test(p.url || "") || p.url === "/sitemap.xml");
  out({ pages: Object.fromEntries(ev.map((p) => [p.url, p.content])), outputs: pages.map((p) => p.outputPath),
        problems: C.seoProblems(pages, C.siteAddress()), want,
        dated: Object.fromEntries(ev.filter((p) => /\/events\//.test(p.url)).map((p) => [p.url, LM.dropSkipped(p.content)])) });
} finally { fs.rmSync(dir, { recursive: true, force: true }); }
"""

JOIN = ("meet.google.com", "zoom.us", "rva-tmst-vdb", "987 654 3210", "9876543210", "555 555 5555", "zz65", ONLINE_CODE)


def build(case: unittest.TestCase, items: list, drive: list, articles: dict | None = None) -> dict:
    tmp = Path(tempfile.mkdtemp(prefix="gv-r37-evp-data-"))
    try:
        (tmp / "events.json").write_text(json.dumps({"updated": NOW, "items": items, "cancelled": []}), encoding="utf-8")
        (tmp / "drive.json").write_text(json.dumps({"updated": NOW, "items": drive}), encoding="utf-8")
        if articles:
            (tmp / "articles.json").write_text(json.dumps(articles), encoding="utf-8")
        return run_js(case, BUILD_JS, data={"items": items, "now": NOW}, timeout=900, now=NOW,
                      env={"SITE_DATA": str(tmp), "CONTENT_EVENTS": str(tmp / "none"), "SITE_URL": BASE,
                           "PATH_PREFIX": "/", "STRICT_BUILD": "", "LASTMOD": ""})
    finally:
        shutil.rmtree(tmp, True)


def head_of(page: str) -> str:
    return page.split("</head>", 1)[0]


def main_of(page: str) -> str:
    return page[page.index('<main id="main"'):page.index("</main>")]


def text_of(fragment: str) -> str:
    t = re.sub(r"<script\b.*?</script>|<svg\b.*?</svg>", " ", fragment, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


def body_ld(page: str) -> list:
    return [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>',
                                              page[page.index("<body"):], re.S)]


def section(page: str, h_id: str) -> str:
    """The <section> (or the block) labelled by `h_id`, with its opening tag."""
    at_ = page.index(f'aria-labelledby="{h_id}"')
    start = page.rindex("<", 0, at_)
    return page[start:page.index("</section>", at_)]


def hero_of(main: str) -> str:
    """An event page's hero: from the start of its <main> to the breadcrumb under it."""
    return main[:main.index('<nav class="evp-crumbs"')]


def hero_actions(main: str) -> list[str]:
    """The hero's own actions, in order: a button's class, "menu" for the calendar menu (its links are the menu's)."""
    top = re.sub(r'<div class="cm-menu-panel">.*?</div>', "", hero_of(main), flags=re.S)
    return [m.group(1) or "menu" for m in re.finditer(r'<a class="(btn-[a-z-]+)"|<summary\b', top)]


def rows(main: str) -> list[dict]:
    """The rows of a page's "Useful links" (macros/event-page.njk useful), in order: each its title's link (href), its
    words (title), its action — a button — (act, act_text), the links under it (subs) and whether it is the Bingo row."""
    if 'aria-labelledby="evp-prep-h"' not in main:
        return []
    out = []
    for chunk in re.split(r'(?=<li class="evp-row\b)', section(main, "evp-prep-h"))[1:]:
        cls = re.match(r'<li class="([^"]+)"', chunk).group(1).split()
        title = re.search(r'<h3 class="evp-res-h">(?:<a class="evp-res-link" href="([^"]*)"([^>]*)>)?(.*?)</h3>', chunk, re.S)
        act = re.search(r'<a class="btn-secondary btn-sm evp-row-act" href="([^"]+)">(.*?)</a>', chunk, re.S)
        out.append({"href": html.unescape(title.group(1) or ""), "title": text_of(title.group(3)),
                    "bingo": "evp-bingo" in cls and "data-evp-bingo" in (title.group(2) or ""),
                    "act": html.unescape(act.group(1)) if act else "", "act_text": text_of(act.group(2)) if act else "",
                    "subs": [html.unescape(h) for h in re.findall(r'<li><a class="link tap-link" href="([^"]+)"', chunk)]})
    return out


def cards(fragment: str) -> list[tuple[str, str]]:
    """The small cards of a block ("More events", "Similar events"): (its page, its tag's words or "")."""
    out = []
    for m in re.finditer(r'<a href="([^"]+)" class="card card-link cm-mini-card.*?</a>', fragment, re.S):
        tag = re.search(r'<span(?: id="evp-next-h")? class="evp-mini-tag[^"]*">(.*?)</span>', m.group(0), re.S)
        out.append((m.group(1), text_of(tag.group(1)) if tag else ""))
    return out


def noindex(page: str) -> bool:
    return '<meta name="robots" content="noindex">' in head_of(page)


def metas(page: str) -> dict[str, str]:
    """The head's <meta property|name=… content=…> (the first of each)."""
    out: dict[str, str] = {}
    for k, v in re.findall(r'<meta (?:property|name)="([^"]+)" content="([^"]*)"', head_of(page)):
        out.setdefault(k, html.unescape(v))
    return out


class EventPages(unittest.TestCase):
    r: dict | None = None

    def built(self) -> dict:
        if EventPages.r is None:
            EventPages.r = build(self, events(self), DRIVE)
        return EventPages.r

    def page(self, path: str) -> str:
        return self.built()["pages"][path]

    def event_pages(self) -> dict:
        return {u: p for u, p in self.built()["pages"].items() if re.fullmatch(r"(/es)?/events/.+/", u)}

    def series(self, key: str) -> dict | None:
        """A series as config/site.yml gives it (None: it is off, or has no date to come — its checks are left out)."""
        return settings(self)["series"].get(key)

    def test_tiers_and_the_sitemap(self):
        r = self.built()
        pages = self.event_pages()
        sm = r["pages"]["/sitemap.xml"]
        locs = {loc[len(BASE):] for loc in re.findall(r"<loc>([^<]*)</loc>", sm)}
        self.assertEqual([u for u, p in pages.items() if noindex(p)], [])
        self.assertEqual({u for u in locs if "/events/" in u}, set(pages))
        series = settings(self)["series"]
        want = {f"{pre}/events/{a}/" for a in (WS, ASM, GSR, ONLINE, PAST, CAL, SVG, JPG, *(a for s in series.values() for a in s["anchors"]))
                for pre in ("", "/es")} | {f"{pre}/events/series/{k}/" for k in series for pre in ("", "/es")}
        self.assertEqual(set(pages), want)
        for u, p in pages.items():
            with self.subTest(page=u):
                en = u[3:] if u.startswith("/es/") else u
                self.assertIn(f'<link rel="canonical" href="{BASE}{u}">', p)
                for hl, href in (("en", en), ("es", "/es" + en), ("x-default", en)):
                    self.assertIn(f'<link rel="alternate" hreflang="{hl}" href="{BASE}{href}">', p)
                self.assertIn('<meta name="robots" content="max-image-preview:large', p)
                self.assertIn('"@type":"BreadcrumbList"', head_of(p))
                self.assertIn('<main id="main"', p)                      # a full page, never a forwarding stub
        # no committee meeting has a page (its page is /meetings/); each address written once
        self.assertFalse([u for u in pages if "ev-committee" in u])
        self.assertEqual(len(r["outputs"]), len(set(r["outputs"])))
        titles, descs, h1s = {}, {}, {}
        for u, p in pages.items():
            with self.subTest(page=u):
                lang = "es" if u.startswith("/es/") else "en"
                twin = u[3:] if lang == "es" else "/es" + u
                self.assertIn(twin, pages, "every page has its twin")
                title = html.unescape(re.search(r"<title>(.*?)</title>", p).group(1))
                self.assertNotIn((lang, title), titles, f"the same title as {titles.get((lang, title))}")
                titles[(lang, title)] = u
                # (round 43) the h1 names the page too: an event's with its day, as its title before the " · " and the
                # visible breadcrumb's last step do; a series' its title
                h1 = re.findall(r"<h1\b.*?</h1>", p, re.S)
                self.assertEqual(len(h1), 1)
                h1 = text_of(h1[0])
                self.assertNotIn((lang, h1), h1s, f"the same h1 as {h1s.get((lang, h1))}")
                h1s[(lang, h1)] = u
                crumb = text_of(re.search(r'<span aria-current="page">(.*?)</span>', p, re.S).group(1))
                tab = re.sub(r"\s+", " ", title.split(" · ")[0])
                # the site graph's breadcrumb is the visible one
                graph = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', head_of(p), re.S).group(1))["@graph"]
                ld = next(g for g in graph if g["@type"] == "BreadcrumbList")["itemListElement"]
                nav = p[p.index('<nav class="evp-crumbs"'):]
                nav = nav[:nav.index("</nav>")]
                names = [re.sub(r"\s+", " ", i["name"]) for i in ld]
                steps = [text_of(li) for li in re.findall(r"<li\b[^>]*>(.*?)</li>", nav, re.S)]
                # (round 54) ONE line: the page itself is the last step, marked for the styles that cut it with "…"
                self.assertEqual(len(re.findall(r'<li class="evp-crumb-here"><span aria-current="page">', nav)), 1)
                self.assertEqual(steps[-1], crumb)
                if "/series/" not in u:
                    self.assertEqual(crumb, tab)
                    self.assertEqual(h1, crumb)
                    self.assertEqual(names, steps)
                else:
                    # (round 54) a series' page: the visible last step is the series' title alone — its h1 —; the tab
                    # and the site's graph keep the page's whole title, with its rule when it fits (round 50's
                    # acceptance: committee.js seriesHeadTitle)
                    self.assertEqual(crumb, h1)
                    self.assertTrue(tab == crumb or tab.startswith(crumb + " — "), (crumb, tab))
                    self.assertEqual(names[:-1], steps[:-1])
                    self.assertTrue(names[-1] == crumb or names[-1].startswith(crumb + " — "), (names[-1], crumb))
                # (round 54) "See all events" ONCE on a page — the heading of "More events" —, never in the hero
                m = main_of(p)
                self.assertEqual(text_of(m).count({"en": "See all events", "es": "Ver todos los eventos"}[lang]),
                                 1 if 'aria-labelledby="evp-coming-h"' in m else 0)
                self.assertNotIn("evp-hero-all", m)
                self.assertEqual(len(re.findall(r'<a class="[^"]*\bevp-back\b', m)), 1, "one way back, at its foot")
                # (round 54) Details — the one complete block — comes first in the page, before "About this event"
                self.assertEqual(m.count('id="evp-facts-h"'), 1)
                if 'id="evp-about-h"' in m:
                    self.assertLess(m.index('id="evp-facts-h"'), m.index('id="evp-about-h"'))
                # "Useful links": rows, never a row twice — and never a section or a mark the rework took out
                hrefs_ = [r_["href"] for r_ in rows(m) if r_["href"]]
                self.assertEqual(len(hrefs_), len(set(hrefs_)), "no row twice")
                for gone in ("evp-past-h", "evp-flyers-h", "evp-all-h", "evp-deck", "cm-flyer-thumb", "is-series", "evp-res "):
                    self.assertNotIn(gone, m)
                # the hero: at most three actions — an event's page and a series' page alike (a series' "Subscribe to
                # every date" is its third: held online AND at a street address, it has no "Directions" beside Join —
                # Templates.test_the_hero_has_no_fourth_action) —, none once it is over
                self.assertLessEqual(len(hero_actions(m)), 3, hero_actions(m))
                self.assertEqual("hero-actions" in m, "evp-banner is-past" not in m)
                # how to join is never quoted by a search engine, never "translated": a link to a room, a code
                for a in re.findall(r'<a class="[^"]*\bevp-join\b[^"]*" href="https?://[^>]*>', m):
                    self.assertIn(' data-nosnippet translate="no"', a)
                for code in re.findall(r'<span class="evp-fact-code">.*?</span></span>', m, re.S):
                    self.assertIn('translate="no" data-nosnippet>', code)
                self.assertEqual([i["item"] for i in ld[:-1]], [BASE + h for h in re.findall(r'<a class="link tap-link" href="([^"]+)"', nav)])
                desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', p).group(1))
                self.assertTrue(0 < len(desc) <= 160, desc)
                self.assertNotIn((lang, desc), descs, f"the same description as {descs.get((lang, desc))}")
                descs[(lang, desc)] = u
                self.assertNotIn("location.replace", p)
                self.assertNotIn("evpage.", text_of(p), "every key translated")
                self.assertLess(len(p.encode("utf-8")), 200_000)
        self.assertEqual(r["problems"], [])

    def test_the_structured_data_and_the_head(self):
        r = self.built()
        for u, p in self.event_pages().items():
            with self.subTest(page=u):
                blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', p, re.S)
                descs = re.findall(r'<meta (?:name|property)="(?:description|og:description|twitter:description)" content="([^"]*)"', p)
                for word in join_words(self):
                    self.assertFalse([b for b in blocks + descs if word in b], word)
        # only a leaf carries its Event (eventLd's) — since round 43 the assembly with a page elsewhere and the event from
        # La Viña's own calendar, held at a street address, too
        for a in (WS, GSR, ASM, CAL):
            for lang, pre in (("en", ""), ("es", "/es")):
                ld = body_ld(self.page(f"{pre}/events/{a}/"))
                self.assertEqual(len(ld), 1)
                ld[0].pop("@context")
                url = f"{BASE}{pre}/events/{a}/"
                self.assertEqual([e for e in r["want"][lang] if e["url"] == url], ld)
                self.assertEqual((ld[0]["@id"], ld[0]["mainEntityOfPage"]), (url + "#event", {"@id": url + "#webpage"}))
                # the page's own node names it
                graph = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', head_of(self.page(f"{pre}/events/{a}/")), re.S).group(1))["@graph"]
                self.assertEqual(next(g for g in graph if g["@id"] == url + "#webpage")["mainEntity"], {"@id": url + "#event"})
        self.assertEqual(body_ld(self.page(f"/events/{ASM}/"))[0]["sameAs"], "https://neta65.org/event/test-assembly/")
        # online only, over, or with no place: no Event
        for a in (ONLINE, PAST, SVG):
            self.assertEqual(body_ld(self.page(f"/events/{a}/")), [])
            self.assertNotIn('"mainEntity"', head_of(self.page(f"/events/{a}/")))
        # a series' dates: each its Event on its own page when it is held at a place (the CityWide booth's Saturdays) …
        for key, s in settings(self)["series"].items():
            for a in s["anchors"]:
                with self.subTest(series_date=a):
                    ld = body_ld(self.page(f"/es/events/{a}/"))
                    self.assertEqual([e["startDate"][:10] for e in ld], [a[-10:]] if not s["online"] else [])
                    # … and never the flyer of an online meeting, which prints how to join, as its share picture
                    if s["online"]:
                        self.assertIn("/og-default-es.png", metas(self.page(f"/es/events/{a}/"))["og:image"])
        # a series' page: no Event; its twin; its title says how often (its words and its rule: config/site.yml)
        for key, s in settings(self)["series"].items():
            with self.subTest(series=key):
                hub = self.page(f"/events/series/{key}/")
                self.assertEqual(body_ld(hub), [])
                self.assertIn(f'<link rel="alternate" hreflang="es" href="{BASE}/es/events/series/{key}/">', hub)
                # (its tail: "AA events — NETA 65", "AA events" alone after a title over 60 characters — round 43; since
                # round 50 when the whole tab title with the full tail would be over 65)
                # (round 50's acceptance) its name alone in the tab when its title, rule and tail are over 65 characters
                # (committee.js seriesHeadTitle), and "— NETA 65" kept by a title that names none of ours
                ours = lambda n: re.search(r"Grapevine|La Vi[ñn]a|GV/LV", n)  # noqa: E731
                tail_of = lambda n: ("AA events" if re.search(r"\bNETA\s*65\b", n) or (ours(n) and len(f"{n} · AA events — NETA 65") > 65)  # noqa: E731
                                     else "AA events — NETA 65")
                name = f"{s['title']} — {s['recurrenceDay']}".replace(" · ", " — ")
                if len(f"{name} · {tail_of(name)}") > 65:
                    name = s["title"]
                self.assertEqual(html.unescape(re.search(r"<title>(.*?)</title>", hub).group(1)), f"{name} · {tail_of(name)}")
                # the visible breadcrumb of one of its dates: Home › Events › its series › the page
                if len(s["anchors"]) > 1:
                    date_page = main_of(self.page(f"/events/{s['anchors'][1]}/"))
                    nav = date_page[date_page.index('<nav class="evp-crumbs"'):date_page.index("</nav>")]
                    self.assertEqual(re.findall(r'<a class="link tap-link" href="([^"]+)"', nav),
                                     ["/", "/events/", f"/events/series/{key}/"])
                    self.assertIn('aria-current="page"', nav)
        # an outside calendar's event's head as rendered (its own address, its language, its share picture): a flyer the previews
        # cannot show (an SVG) → the committee's share card; a JPEG → itself, with its words in the page's language
        for pre, locale, alt, card in (("", "en_US", "Flyer", "og-default.png"), ("/es", "es_US", "Volante", "og-default-es.png")):
            with self.subTest(head=pre or "en"):
                svg, jpg = self.page(f"{pre}/events/{SVG}/"), self.page(f"{pre}/events/{JPG}/")
                self.assertIn(f'<html lang="{pre[1:] or "en"}"', svg)
                m = metas(svg)
                self.assertEqual(m["og:image"], f"{BASE}/assets/img/{card}?v=3")
                self.assertEqual(m["og:url"], f"{BASE}{pre}/events/{SVG}/")
                self.assertEqual(m["og:locale"], locale)
                self.assertTrue(m["og:title"].startswith("Reunión del Volante SVG"), m["og:title"])
                self.assertIn(f'<link rel="canonical" href="{BASE}{pre}/events/{SVG}/">', svg)
                m = metas(jpg)
                self.assertEqual(m["og:image"], JPG_FLYER)
                self.assertEqual(m["twitter:image"], JPG_FLYER)
                self.assertEqual(m["og:image:alt"], f"{alt}: Grapevine JPEG Flyer Gathering")
                self.assertEqual(m["og:locale"], locale)

    def test_a_writing_workshop(self):
        """The owner's list for a workshop's page (round 37, back inside round 54's layout): the workshop's
        presentation, the booth's, the Bingo game, similar events and their flyers — then its guides."""
        s = settings(self)
        # La Viña's workshop is held in Spanish: it links the Spanish deck while the site has it, else the English one
        deck_id = "taller-de-escritura" if "taller-de-escritura" in s["decks"] else "writing-workshop"
        for lang, pre in (("en", ""), ("es", "/es")):
            p = main_of(self.page(f"{pre}/events/{WS}/"))
            with self.subTest(lang=lang):
                hrefs = [html.unescape(h) for h in re.findall(r'href="([^"]+)"', p)]
                # the way back to its card, the one line to the calendar subscription, the committee's meeting of its month
                for want in (f"{pre}/events/#{WS}", f"{pre}/events/#subscribe"):
                    self.assertIn(want, hrefs)
                if s["meeting"]:
                    self.assertTrue([h for h in hrefs if h.startswith(f"{pre}/events/series/committee-meeting/#ev-committee-2099-02-")
                                     or h == f"{pre}/meetings/#committee-meeting"], "the committee's meeting of its month")
                self.assertFalse([h for h in hrefs if "bs=" in h], "never a booth link that replaces its settings")
                # "Useful links": its kind's rows in the kind's order — its presentation (when the site has it), the
                # booth display, its Bingo cards, then its guides (the workshop guides' PDFs: none in this data)
                got = rows(p)
                bingo = ("#lang=es&mag=lv&where=workshop&event=Taller%20de%20Escritura%20de%20La%20Vi%C3%B1a"
                         "%20%E2%80%94%20Tyler&date=2099-02-06")
                want = [*((f"{pre}/orientation/#pres-{deck_id}",) if deck_id in s["decks"] else ()), f"{pre}/about/#booth",
                        f"{pre}/games/bingo/{bingo}", f"{pre}/contribute/#workshop", f"{pre}/contribute/#tips",
                        f"{pre}/contribute/#submit", f"{pre}/contribute/#deadlines", f"{pre}/contribute/#record",
                        f"{pre}/published/?scope=neta65&pub=lv",
                        *((f"{pre}/orientation/stories/",) if "stories" in s["lessons"] else ())]
                self.assertEqual([r["href"] for r in got], want)
                by = {r["href"]: r for r in got}
                # 1 · the workshop's presentation: its title its card on /orientation/, its action starts it
                if deck_id in s["decks"]:
                    deck = by[f"{pre}/orientation/#pres-{deck_id}"]
                    self.assertEqual(deck["act"], f"{pre}/orientation/?present={deck_id}")
                    # (round 37's fixer; round 54: on its button) a deck written in another language than the page's
                    # says so: the Spanish deck "(in Spanish)" on the English page, the English one "(en inglés)" on /es/
                    spanish = deck_id == "taller-de-escritura"
                    self.assertTrue(deck["act_text"].startswith({"en": "Start the presentation", "es": "Iniciar la presentación"}[lang]))
                    self.assertEqual("(en inglés)" in deck["act_text"], lang == "es" and not spanish)
                    self.assertEqual("(in Spanish)" in deck["act_text"], lang == "en" and spanish)
                    self.assertNotIn("(in English)", deck["act_text"])
                    self.assertNotIn("(en español)", deck["act_text"])
                    # (round 54's second review) the row's title says what it is to who hears the link alone — "… —
                    # presentation", hidden words inside the link (a presentation named as its meeting is — "Grapevine
                    # Meeting" — was a third link of that name, to another place); the button keeps the bare title
                    tail = {"en": " — presentation", "es": " — presentación"}[lang]
                    self.assertTrue(deck["title"].endswith(tail), deck["title"])
                    bare = deck["title"][:-len(tail)]
                    self.assertTrue(deck["act_text"].endswith("— " + bare), "the button says what it starts")
                    self.assertRegex(p, rf'<a class="evp-res-link" href="{re.escape(pre)}/orientation/#pres-{deck_id}">{re.escape(html.escape(bare))}'
                                        rf'<span class="sr-only">{re.escape(tail)}</span></a>', "hidden words, no attribute on the link")
                    self.assertEqual([r["href"] for r in got if r["title"].endswith(tail)], [deck["href"]], "the deck's row only")
                # 2 · the booth's presentation: the display, started with the settings that device has (never `bs`)
                booth = by[f"{pre}/about/#booth"]
                self.assertEqual((booth["act"], booth["act_text"].split(" — ")[0]),
                                 (f"{pre}/about/?booth=start", {"en": "Start the display", "es": "Iniciar la pantalla"}[lang]))
                # 3 · the Bingo game made for it: in Spanish (held in Spanish), La Viña, a workshop, its title and day
                game = by[f"{pre}/games/bingo/{bingo}"]
                self.assertTrue(game["bingo"])
                self.assertEqual([r["bingo"] for r in got].count(True), 1)
                self.assertEqual(len(re.findall(r"data-evp-bingo", p)), 1)
                # … then its guides: the deadlines' calendar is a file of the page's language
                self.assertEqual(by[f"{pre}/contribute/#deadlines"]["subs"], [f"{pre}/deadlines.ics"])
                self.assertEqual([r["act"] for r in got if r["act"]], [r["act"] for r in (by.get(f"{pre}/orientation/#pres-{deck_id}"), booth) if r],
                                 "two actions: the presentation's and the display's")
                # 4 · similar events and their flyers — ONE section, out of the page's date: the workshop that is over as
                # a card with its flyer's thumbnail, then the flyers of OTHER similar events; nothing twice, never its own
                sim = section(p, "evp-similar-h")
                self.assertIn('data-lastmod="skip"', sim[:sim.index(">")])
                self.assertEqual(cards(sim), [(f"{pre}/events/{PAST}/", {"en": "Past event", "es": "Ya pasó"}[lang])])
                self.assertRegex(sim, rf'<img class="evp-mini-thumb" src="https://lh3\.googleusercontent\.com/d/{PAST_FLYER}=[^"]*"')
                tiles = re.findall(r'<a class="evp-flyer" href="https://drive\.google\.com/file/d/([\w-]+)/view"', sim)
                self.assertEqual(tiles, [OTHER], "the other one — never its own, never the flyer of an event shown as a card")
                # (round 54's second review) over ONE tile its heading is for one ("Flyers of other similar events"
                # stood over a single flyer); its title breaks as the page's own does — the long dash with the word
                # before it (cmGlueRange) —, the text itself escaped by the filter
                self.assertEqual(text_of(re.search(r'<h3 class="evp-similar-sub">(.*?)</h3>', sim, re.S).group(1)),
                                 {"en": "Flyer of another similar event", "es": "Volante de otro evento parecido"}[lang])
                self.assertRegex(sim, r'<span class="evp-flyer-title"[^>]*>Taller de Escritura de La Viña - Grupo Dos, Plano</span>')
                self.assertRegex(sim, rf'data-cm-preview="https://drive\.google\.com/file/d/{OTHER}/preview"')
                self.assertNotIn(OWN, sim)
                self.assertIn(f'<a href="{pre}/documents/?cat=flyer"', sim)
                self.assertEqual(p.count('aria-labelledby="evp-similar-h"'), 1)
                # 5 · when the next event of its kind is: none later in this data — no card tagged (Automation: the
                # second build has one)
                more = section(p, "evp-coming-h")
                self.assertTrue(cards(more))
                self.assertLessEqual(len(cards(more)), 3)
                self.assertEqual({tag for _, tag in cards(more)}, {""})
                # its own flyer, large enough to read: once, opened in the viewer — never another event's, and no second
                # button for the same file
                flyer = section(p, "evp-flyer-h")
                big = re.findall(r'<a class="evp-flyer-big" href="([^"]+)"[^>]*data-cm-preview="([^"]+)"', flyer)
                self.assertEqual([h for h, _ in big], [f"https://drive.google.com/file/d/{OWN}/view"])
                self.assertIn(OWN, big[0][1])
                self.assertRegex(flyer, rf'<img src="https://lh3\.googleusercontent\.com/d/{OWN}=w1000[^"]*"')
                self.assertNotIn(OTHER, flyer)
                self.assertEqual(len(re.findall(rf'<a class="[^"]*" href="https://drive\.google\.com/file/d/{OWN}/view"', p)), 1)
                # the lede — ONE sentence on what it is and who organizes it: never its day or its place again —
                # and Details, written in the page
                words = text_of(p)
                lede = {"en": "La Viña Writing Workshop — Tyler is an AA writing workshop. It is held in Spanish. "
                              "It is organized by the District 99 La Viña Committee.",
                        "es": "Taller de Escritura de La Viña — Tyler es un taller de escritura de AA. Es en español. "
                              "Organiza: District 99 La Viña Committee."}[lang]
                self.assertEqual(text_of(re.search(r'<p class="evp-lede">(.*?)</p>', p, re.S).group(1)), lede)
                self.assertNotIn("Lo organiza", words)
                facts = section(p, "evp-facts-h")
                self.assertIn("https://www.google.com/maps/search/?api=1&amp;query=Grupo%20Uno%2C%20100%20Main%20St", facts)
                self.assertEqual(re.findall(r"<dt>(.*?)</dt>", facts),
                                 {"en": ["What", "When", "Where", "Language", "Who can come", "Organized by"],
                                  "es": ["Qué", "Cuándo", "Dónde", "Idioma", "Quién puede asistir", "Organiza"]}[lang],
                                 "another group's workshop: no cost, no address of ours to write to; held at a place: no way to join")
                self.assertIn({"en": "Spanish", "es": "Español"}[lang], text_of(facts))
                # the card: its text, Share — its place, its day and its flyer's thumbnail are Details' and the flyer's
                card = re.search(r'<article class="card card-pad evp-card\b.*?</article>', p, re.S).group(0)
                for gone in ("cm-date-tile", "cm-ev-actions", "100 Main St", "badge"):
                    self.assertNotIn(gone, card)
                self.assertIn("data-share=", card)
                # the hero: Add to calendar and Directions (a street address) — nothing to join
                self.assertEqual(hero_actions(p), ["menu", "btn-on-dark"])
                self.assertIn("https://www.google.com/maps/search/?api=1&amp;query=Grupo%20Uno", hero_of(p))

    def test_a_long_list_of_useful_links_is_folded(self):
        """(round 54's review, amendment A6) "Useful links" shows its first FIVE rows; with MORE THAN SIX rows the rest
        are in ONE native <details class="evp-rows-more">, closed, right under the list — "More resources (N)" /
        "Más recursos (N)", N the rows inside —, the same rows in the kind's order: nothing removed, no script needed.
        Six rows or fewer: no fold (never one that would hold a single row)."""
        folded, plain = 0, 0
        for u, page in self.event_pages().items():
            m = main_of(page)
            got = rows(m)
            if not got:
                self.assertNotIn("evp-rows-more", m, u)
                continue
            with self.subTest(page=u):
                sec = section(m, "evp-prep-h")
                self.assertEqual(sec.count('<ul class="evp-rows" role="list">'), 2 if len(got) > 6 else 1)
                self.assertEqual(sec.count("<details"), 1 if len(got) > 6 else 0)
                if len(got) <= 6:
                    plain += 1
                    self.assertNotIn("evp-rows-more", m)
                    continue
                folded += 1
                # five rows before the fold, the rest inside it — in order, each row once
                fold = re.search(r'<details class="evp-rows-more">\s*<summary>(.*?)</summary>(.*?)</details>', sec, re.S)
                self.assertIsNotNone(fold, "a native <details>, closed (no open attribute)")
                before = sec[:fold.start()]
                self.assertEqual(len(re.findall(r'<li class="evp-row\b', before)), 5)
                inside = len(re.findall(r'<li class="evp-row\b', fold.group(2)))
                self.assertEqual(inside, len(got) - 5)
                self.assertGreaterEqual(inside, 2, "never a fold for one row")
                self.assertEqual(sec[fold.end():].count('<li class="evp-row'), 0, "nothing after the fold")
                lang = "es" if u.startswith("/es/") else "en"
                self.assertEqual(text_of(fold.group(1)), {"en": f"More resources ({inside})", "es": f"Más recursos ({inside})"}[lang])
                # the rows as the page lists them are the kind's, in its order: the fold moves none (the row checks of
                # each kind read them through it — rows())
                self.assertEqual([r_["href"] for r_ in rows(before + "</section>")] + [r_["href"] for r_ in rows('<x aria-labelledby="evp-prep-h">' + fold.group(2) + "</section>")],
                                 [r_["href"] for r_ in got])
        self.assertGreater(folded, 0, "no page with more than six rows in this build (a writing workshop's has ten)")
        self.assertGreater(plain, 0, "no page with six rows or fewer")
        # a writing workshop's page still to come: ten rows — five and five — in English and in Spanish
        for pre in ("", "/es"):
            ws = section(main_of(self.page(f"{pre}/events/{WS}/")), "evp-prep-h")
            self.assertGreater(len(rows(main_of(self.page(f"{pre}/events/{WS}/")))), 6)
            self.assertEqual(len(re.findall(r'<li class="evp-row\b', ws[:ws.index("<details")])), 5)
        # an Area orientation's (three rows) and an event held online only (five or six): no fold
        for a in (GSR, ONLINE):
            self.assertNotIn("<details", section(main_of(self.page(f"/events/{a}/")), "evp-prep-h"), a)

    def test_the_areas_events(self):
        hrefs = lambda path: [html.unescape(h) for h in re.findall(r'href="([^"]+)"', main_of(self.page(path)))]  # noqa: E731
        dts = lambda m: re.findall(r"<dt>(.*?)</dt>", section(m, "evp-facts-h"))  # noqa: E731
        # (round 54) an assembly with its page on the Area's site: that page ONCE, in its card, named for what it is
        # ("Event page on neta65.org" — until then "Organizer's page", and again as an "Official page" card); the
        # Area's site is its Details' "Organized by"
        asm_page = main_of(self.page(f"/events/{ASM}/"))
        asm = hrefs(f"/events/{ASM}/")
        self.assertEqual(asm.count("https://neta65.org/event/test-assembly/"), 1)
        btn = re.search(r'<a class="btn-secondary btn-sm ev-org-btn" href="https://neta65\.org/event/test-assembly/" target="_blank" rel="noopener">(.*?)</a>', asm_page, re.S)
        self.assertEqual(text_of(btn.group(1)), "Event page on neta65.org ↗ (opens a new tab)")
        self.assertIn(btn.group(0), re.search(r'<article class="card card-pad evp-card\b.*?</article>', asm_page, re.S).group(0))
        for pre in ("", "/es"):
            words = text_of(main_of(self.page(f"{pre}/events/{ASM}/")))
            for gone in ("Organizer's page", "Página del organizador", "Official page", "Página oficial"):
                self.assertNotIn(gone, words)
        # (round 54, amended) the committee brings a table to an assembly: its Bingo cards, made for it — all its kind
        # lists (its official page is the card's button, the Area's site its organizer's link); the booth display and
        # the literature table's lesson stay on the booth's and the workshops' pages.
        # (round 54's review) The Bingo cards ALONE are no "Useful links" card: one quiet line in the page's foot,
        # beside the calendar's — the same link, the builder filled in
        self.assertEqual(rows(asm_page), [])
        self.assertNotIn('aria-labelledby="evp-prep-h"', asm_page)
        for pre, words in (("", "Make Grapevine &amp; La Viña Bingo cards for this event"),
                           ("/es", "Haz tarjetas de Bingo de La Viña y Grapevine para este evento")):
            page_ = main_of(self.page(f"{pre}/events/{ASM}/"))
            foot = page_[page_.index('<div id="subscribe" class="evp-foot">'):]
            foot = foot[:foot.index("</div>")]
            line_ = re.findall(r'<a class="tap-link evp-foot-bingo [^"]*" href="([^"]+)" data-evp-bingo>(.*?)</a>', foot, re.S)
            self.assertEqual([html.unescape(h) for h, _ in line_],
                             [f"{pre}/games/bingo/#lang={'es' if pre else 'en'}&mag=both&where=assembly&event="
                              f"{'Test%20Spring%20Assembly'}&date=2099-03-20"])
            self.assertIn(words, line_[0][1])
            self.assertEqual(len(re.findall(r"data-evp-bingo", page_)), 1, "once on the page")
            self.assertIn(f'href="{pre}/events/#subscribe"', foot, "beside the calendar's line")
        for gone in ("/about/#booth", "/about/?booth=start", "/orientation/literature-table/", "/shop/"):
            self.assertNotIn(gone, asm)
        # over several days: its days of the week under the title (the title has the dates), ONE way of writing them
        self.assertIn("Friday – Sunday", text_of(hero_of(asm_page)))
        self.assertEqual(text_of(re.search(r"<dt>When</dt>\s*<dd>(.*?)</dd>", asm_page, re.S).group(1)), "Friday – Sunday, March 20 – 22, 2099")
        self.assertEqual(text_of(re.search(r"<dt>Cuándo</dt>\s*<dd>(.*?)</dd>", main_of(self.page(f"/es/events/{ASM}/")), re.S).group(1)),
                         "Viernes a domingo, 20–22 de marzo de 2099")
        # a GSR/DCM orientation: its Bingo cards, GVR / RLV 101's lesson and the GVR corner's #job (the Area's site: its
        # organizer's link in Details), who it is for — and no booth tools
        gsr = hrefs(f"/events/{GSR}/")
        gsr_page = main_of(self.page(f"/events/{GSR}/"))
        self.assertEqual([r["href"] for r in rows(gsr_page)],
                         ["/games/bingo/#lang=en&mag=both&where=assembly&event=GSR%2FDCM%20Orientation%20%E2%80%94%20West&date=2099-01-24",
                          *(("/orientation/role/",) if "role" in settings(self)["lessons"] else ()), "/gvr/#job"])
        self.assertTrue(rows(gsr_page)[0]["bingo"])
        self.assertEqual(dts(gsr_page), ["What", "When", "Where", "Who can come", "Organized by"])
        self.assertNotIn("/about/#booth", gsr)
        self.assertFalse([h for h in gsr if h.startswith("/gvr/#steps")])
        # an event held at a place has no "Join online" row
        self.assertNotIn("evp-fact-join", asm_page + gsr_page)
        s = settings(self)
        for pre in ("", "/es"):
            self.assertNotRegex(text_of(main_of(self.page(f"{pre}/events/{ASM}/"))), r"It is held in English|Es en inglés")
        # (round 37's fixer) the Area organizes its assembly: by its name — with its article in Spanish ("Organiza: el
        # Área 65 …", never "Organiza: Área 65 …"; round 54: no "Lo organiza" after a feminine subject)
        for pre, lede in (("", f"It is organized by {s['area']}."), ("/es", f"Organiza: el {s['areaEs']}.")):
            with self.subTest(area=pre or "en"):
                self.assertIn(lede, text_of(main_of(self.page(f"{pre}/events/{ASM}/"))))

    def test_an_event_held_online_only(self):
        hrefs = [html.unescape(h) for h in re.findall(r'href="([^"]+)"', main_of(self.page(f"/events/{ONLINE}/")))]
        online = main_of(self.page(f"/events/{ONLINE}/"))
        s = settings(self)
        # an information workshop held online only: its presentation first, then its guides — the lessons about the
        # magazines, the prices, the podcasts, the videos —, and (round 54) no Bingo cards and no booth tool: nothing to
        # print and bring, no table to set (the same kind at a place has them: Every kind)
        self.assertEqual([r["href"] for r in rows(online)],
                         [*(("/orientation/#pres-information-workshop",) if "information-workshop" in s["decks"] else ()),
                          *(("/orientation/magazines/",) if "magazines" in s["lessons"] else ()),
                          *(("/orientation/subscriptions/",) if "subscriptions" in s["lessons"] else ()),
                          "/shop/#magazines", "/listen/?show=lvo", "/watch/"])
        self.assertIn("/shop/#mag-lv", hrefs)
        if "information-workshop" in s["decks"]:
            self.assertEqual(rows(online)[0]["act"], "/orientation/?present=information-workshop")
        for gone in ("/games/bingo/", "data-evp-bingo", "/about/#booth", "/about/?booth=start", "/orientation/literature-table/"):
            self.assertNotIn(gone, online)
        # (round 54) Details has how to join: "Online on Zoom" where it is held, a REAL link and the meeting ID — each
        # kept out of search snippets and untranslated —, and the committee's own event is free, with its address
        dts = lambda m: re.findall(r"<dt>(.*?)</dt>", section(m, "evp-facts-h"))  # noqa: E731
        self.assertEqual(dts(online), ["What", "When", "Where", "Join online", "Language", "Cost", "Who can come",
                                       "Organized by", "Questions"])
        # (round 54's review: the Spanish row says what it is for — "Cómo entrar"; "En línea" under "Dónde: En línea por
        # Zoom" said nothing)
        self.assertEqual(dts(main_of(self.page(f"/es/events/{ONLINE}/"))),
                         ["Qué", "Cuándo", "Dónde", "Cómo entrar", "Idioma", "Costo", "Quién puede asistir", "Organiza", "Preguntas"])
        facts = section(online, "evp-facts-h")
        join = re.search(r'<div class="evp-fact-join">.*?</dd>', facts, re.S).group(0)
        self.assertIn('<a class="btn-primary btn-sm evp-join" href="https://us02web.zoom.us/j/5555555555" target="_blank" '
                      'rel="noopener" data-nosnippet translate="no">', join)
        self.assertIn('translate="no" data-nosnippet>555 555 5555</span>', join)
        # (round 54) … and the passcode its file gives (`passcode:`), under the meeting ID: the same markup, kept out of
        # search snippets and untranslated — the ONE place of the page (and of the site) that prints it
        self.assertIn('<span class="evp-fact-code">Passcode <span class="inline-block whitespace-nowrap font-mono font-medium text-ink" '
                      f'translate="no" data-nosnippet>{ONLINE_CODE}</span></span>', join)
        self.assertEqual(self.page(f"/events/{ONLINE}/").count(ONLINE_CODE), 1)
        self.assertIn(f'<span class="evp-fact-code">Código de acceso <span class="inline-block whitespace-nowrap font-mono font-medium text-ink" '
                      f'translate="no" data-nosnippet>{ONLINE_CODE}</span></span>', main_of(self.page(f"/es/events/{ONLINE}/")))
        self.assertEqual([u for u, p in self.built()["pages"].items() if ONLINE_CODE in p], [f"/events/{ONLINE}/", f"/es/events/{ONLINE}/"])
        # (on paper the button is left off the sheet: its address in a print-only line, out of snippets too)
        self.assertRegex(join, r'<span class="evp-fact-paper hidden print:block" data-nosnippet>[^<]*<span class="break-all" translate="no">'
                               r'us02web\.zoom\.us/j/5555555555</span></span>')
        seen = re.sub(r'<span class="evp-fact-paper.*?</span></span>', "", join, flags=re.S)
        # (round 54's review) ONE wording for the way in: the Details' button says what the hero's says, "Join on Zoom"
        self.assertEqual(text_of(seen), f"Join online Join on Zoom (opens a new tab) Meeting ID 555 555 5555 Passcode {ONLINE_CODE}")
        self.assertRegex(join, r'<span class="evp-fact-paper hidden print:block" data-nosnippet>Join on Zoom: ')
        for pre, words in (("", "Join on Zoom"), ("/es", "Entrar por Zoom")):
            m_ = main_of(self.page(f"{pre}/events/{ONLINE}/"))
            self.assertIn(f"{words} (", text_of(re.search(r'<a class="btn-light" href="https://us02web\.zoom\.us/j/5555555555".*?</a>', hero_of(m_), re.S).group(0)))
            self.assertIn(f"{words} (", text_of(re.search(r'<a class="btn-primary btn-sm evp-join".*?</a>', m_, re.S).group(0)))
            self.assertNotRegex(text_of(m_), r"Join the meeting|Entrar a la reunión|Conectarse en línea")
        self.assertEqual(text_of(online).count("555 555 5555"), 1, "its meeting ID once: in Details")
        self.assertEqual(text_of(re.search(r"<dt>Where</dt>\s*<dd>(.*?)</dd>", facts, re.S).group(1)), "Online on Zoom")
        # (its hero: Join online first, then Add to calendar — no Directions for an online event)
        self.assertEqual(hero_actions(online), ["btn-light", "menu"])
        self.assertRegex(hero_of(online), r'<a class="btn-light" href="https://us02web\.zoom\.us/j/5555555555"')
        self.assertNotIn("google.com/maps", hero_of(online))
        # our committee's own event: its name in the page's language (config/site.yml committee / committee_es), in the
        # lede and the Details; its language said only when the data says Spanish (La Viña's: in Spanish)
        for pre, lede in (("", f"It is organized by the {s['committee']}."), ("/es", f"Organiza: el {s['committeeEs']}.")):
            with self.subTest(organizer=pre or "en"):
                m = main_of(self.page(f"{pre}/events/{ONLINE}/"))
                self.assertIn(lede, text_of(m))
                self.assertIn({"": s["committee"], "/es": s["committeeEs"]}[pre], text_of(section(m, "evp-facts-h")))
                if s["committeeEs"] != s["committee"] and pre:
                    self.assertNotIn(s["committee"], text_of(m))

    def test_a_magazine_calendars_listing(self):
        # an outside calendar's event: La Viña's listing of it, ONCE, named for what it is; no "What: Event" and no
        # "EVENT" over its title (the kind is named one way on a page — here not at all), no organizer guessed, no
        # row of "Useful links", no list of the calendars again
        for pre, words in (("", "La Viña's calendar listing ↗"), ("/es", "Anuncio en el calendario de La Viña ↗")):
            with self.subTest(lang=pre or "en"):
                cal_page = main_of(self.page(f"{pre}/events/{CAL}/"))
                cal = [html.unescape(h) for h in re.findall(r'href="([^"]+)"', cal_page)]
                self.assertEqual(cal.count("https://www.aalavina.org/get-involved/events/2099-02-28/prueba"), 1)
                self.assertIn(words, text_of(cal_page))
                self.assertNotIn(f"{pre}/events/?kind=calendar", cal)
                self.assertEqual(re.findall(r"<dt>(.*?)</dt>", section(cal_page, "evp-facts-h")),
                                 ["When", "Where", "Language"] if not pre else ["Cuándo", "Dónde", "Idioma"])
                self.assertNotIn("gv-hero-eyebrow", hero_of(cal_page))
                self.assertEqual(rows(cal_page), [])
                self.assertNotIn('aria-labelledby="evp-prep-h"', cal_page)
                self.assertNotIn("/games/bingo/", cal_page)
                self.assertNotIn('aria-labelledby="evp-similar-h"', cal_page)
        # a workshop's own page says its kind twice — over its title and in its Details' "What" —, in the same words
        ws = main_of(self.page(f"/events/{WS}/"))
        eyebrow = text_of(re.search(r'<p class="gv-hero-eyebrow">(.*?)</p>', ws, re.S).group(1))
        self.assertEqual(eyebrow, text_of(re.search(r"<dt>What</dt>\s*<dd>(.*?)</dd>", ws, re.S).group(1)))
        # a listing with a flyer and no text of its own to speak of: its flyer large, its address on paper
        jpg = main_of(self.page(f"/events/{JPG}/"))
        self.assertIn(f'<a class="evp-flyer-big" href="{JPG_FLYER}"', jpg)
        self.assertEqual(jpg.count('class="evp-paper-links hidden print:block'), 1)
        # (round 54's second review) … and the event's own website, which the listing names (an address longer than its
        # host): its button says the host; on paper the line never says the host twice — the name's words, then the
        # address in the host's place ("Event website: aaelpaso.org: aaelpaso.org/home" until then), still in its span
        for pre, name in (("", "Event website: "), ("/es", "Sitio del evento: ")):
            with self.subTest(event_website=pre or "en"):
                j = main_of(self.page(f"{pre}/events/{JPG}/"))
                btn = re.search(r'<a class="btn-secondary btn-sm ev-org-btn" href="https://www\.jamboree\.example\.org/home"[^>]*>(.*?)</a>', j, re.S).group(1)
                self.assertTrue(text_of(btn).startswith(f"{name}jamboree.example.org ↗"), text_of(btn))
                paper = re.search(r'<p class="evp-paper-links hidden print:block[^"]*">(.*?)</p>', j, re.S).group(1)
                self.assertIn(f'<span class="block">{name}<span class="break-all" translate="no">jamboree.example.org/home</span></span>', paper)
                self.assertEqual(text_of(paper).count("jamboree.example.org"), 1, text_of(paper))
                self.assertNotRegex(text_of(paper), r"example\.org ?: ")
        # (a name that does not end with its host keeps ": <address>" — an assembly's page on the Area's site)
        asm = main_of(self.page(f"/events/{ASM}/"))
        self.assertIn('<span class="block">Event page on neta65.org: <span class="break-all" translate="no">neta65.org/event/test-assembly/</span></span>', asm)

    def test_a_series_page_and_its_dates(self):
        # a series' page: ONE dates section — its next date as a card, every date a chip to its own page (its list is
        # its own content: not skipped)
        cws = self.series("citywide-dallas")
        if not cws:
            self.skipTest("the CityWide booth is off in config/site.yml")
        s = settings(self)
        hub = main_of(self.page("/events/series/citywide-dallas/"))
        # (round 54's second review) its intro: the next date's time, its zone and the sentence's full stop in ONE box
        # that moves to the next line whole ("5:30 – 7:30" | "PM CST." on a phone) — and not one character of the
        # sentence changed: the box is only added round its end
        for pre, word in (("", "Next: "), ("/es", "Próxima fecha: ")):
            with self.subTest(intro=pre or "en"):
                lede = re.search(r'<p class="evp-lede">(.*?)</p>', main_of(self.page(f"{pre}/events/series/citywide-dallas/")), re.S).group(1)
                box = re.findall(r'<span class="inline-block">([^<]*)</span>', lede)
                self.assertEqual(len(box), 1, lede)
                # (its hours as the settings give them today: "5:30 – 7:30 PM CST.", "11:00 AM – 1:00 PM CDT.", a start alone)
                self.assertRegex(html.unescape(box[0]), r"^\d{1,2}:\d{2}.*\b(?:[AP]M|[ap]\.\sm\.)\sC[SD]T\.$")
                self.assertTrue(lede.endswith(f'<span class="inline-block">{box[0]}</span>'), "the sentence's last words")
                plain = html.unescape(re.sub(r"<[^>]+>", "", lede))
                self.assertRegex(plain, re.escape(word) + r"\S[^.]*\b\d{4}, " + re.escape(html.unescape(box[0])) + "$")
                self.assertNotIn("  ", plain)
        dates = section(hub, "evp-dates-h")
        self.assertIn('id="evp-all-dates"', dates[:dates.index(">")])
        self.assertNotIn('data-lastmod="skip"', dates[:dates.index(">")])
        self.assertEqual(hub.count('aria-labelledby="evp-dates-h"'), 1)
        self.assertEqual(cards(dates), [(f"/events/{cws['anchors'][0]}/", "Next date")],
                         "its next date: one card (until round 54 six cards, then the same six as chips)")
        self.assertEqual(re.findall(r'<a class="ev-series-date" href="([^"]+)"', dates), [f"/events/{a}/" for a in cws["anchors"]])
        # every date says which one it is also to who hears only the link's words
        for a in cws["anchors"]:
            m = re.search(rf'<a class="ev-series-date" href="/events/{a}/">(.*?)</a>', dates, re.S)
            self.assertIn(f", {a[-10:-6]} — {cws['title']}", text_of(m.group(1)))
            self.assertIn(f'<time datetime="{a[-10:]}', m.group(1))
        # (round 37's fixer; round 54: in its card, named for what it is) the series' own site (its `url:`): the
        # one page search engines may list for the series links it — once
        if cws["link"]:
            card = re.search(r'<article class="card card-pad evp-card evp-series-card\b.*?</article>', hub, re.S).group(0)
            self.assertEqual([html.unescape(h) for h in re.findall(r'<a class="btn-secondary btn-sm ev-org-btn" href="([^"]+)"', card)], [cws["link"]])
            self.assertEqual(hub.count(f'href="{html.escape(cws["link"])}"'), 1)
            self.assertNotIn("The organizers' website", text_of(hub))
        # its hero: Add the next date, Directions, Subscribe to every date (→ the full card at its foot)
        hero = hero_of(hub)
        self.assertIn("Add the next date to calendar", text_of(hero))
        self.assertIn('<a class="btn-on-dark" href="#subscribe">', hero)
        self.assertRegex(hub, r'<div id="subscribe" class="evp-sub">')
        self.assertIn("https://x.test/events.ics", text_of(hub[hub.index('<div id="subscribe"'):]))
        # the committee's own booth, its kind's rows in order: the booth display with "Start the display" (never with
        # `bs`), its Bingo cards made for its NEXT date, then the booth's tools (our displays' photos: no album here)
        booth_rows = lambda day: ["/about/#booth", f"/games/bingo/#lang=en&mag=both&where=booth&event={BOOTH_EVENT}&date={day}",  # noqa: E731
                                  *(("/orientation/literature-table/",) if "literature-table" in s["lessons"] else ()),
                                  "/shop/", "/shop/#magazines", "/bulletin/"]
        BOOTH_EVENT = re.search(r"&event=([^&]+)&", html.unescape(re.search(r'href="([^"]+)"[^>]*data-evp-bingo', hub).group(1))).group(1)
        self.assertEqual(unquote(BOOTH_EVENT), cws["title"])
        self.assertEqual([r["href"] for r in rows(hub)], booth_rows(cws["anchors"][0][-10:]))
        self.assertEqual((rows(hub)[0]["act"], rows(hub)[1]["bingo"]), ("/about/?booth=start", True))
        self.assertNotIn("bs=", hub)
        self.assertNotIn('aria-labelledby="evp-similar-h"', hub, "a series' other flyers are its own dates'")
        # a date's page: the dates around its own as chips (its own marked, not a link), "All dates" to its
        # series' page; its series in Details ("Part of": its page, its rule, all its dates) and the breadcrumb
        for i, a in enumerate(cws["anchors"]):
            d = main_of(self.page(f"/events/{a}/"))
            with self.subTest(date=a):
                block = section(d, "evp-dates-h")
                self.assertIn('data-lastmod="skip"', block[:block.index(">")])
                self.assertEqual(re.findall(r'<span class="ev-series-date" aria-current="date"><time datetime="([^"T]+)', block), [a[-10:]])
                chips = re.findall(r'<a class="ev-series-date" href="([^"]+)"', block)
                self.assertNotIn(f"/events/{a}/", chips)
                self.assertEqual(chips, [f"/events/{x}/" for x in (cws["anchors"][max(0, i - 1):i] + cws["anchors"][i + 1:i + 4])],
                                 "the date before it and the three after it")
                self.assertIn('href="/events/series/citywide-dallas/#evp-all-dates"', block)
                self.assertNotIn("cm-mini-card", block, "chips, not six cards")
                part = re.search(r"<dt>Part of</dt>\s*<dd>(.*?)</dd>", d, re.S).group(1)
                self.assertIn('<a class="link tap-link font-semibold" href="/events/series/citywide-dallas/">', part)
                self.assertIn('href="/events/series/citywide-dallas/#evp-all-dates"', part)
                self.assertIn(cws["recurrenceDay"].split(" · ")[0], text_of(part))
                self.assertNotIn("Repeats", text_of(d))
                self.assertNotIn("/events/series/", hero_of(d), "the hero has no \"All dates\" button any more")
                self.assertEqual(text_of(hero_of(d)).count("Directions"), 1)
                # (round 54, amended) EVERY date of the booth has its kind's rows — a date months ahead too: the booth
                # display and the Bingo cards filled in for THAT date
                self.assertEqual([r["href"] for r in rows(d)], booth_rows(a[-10:]), a)
                self.assertEqual(len(re.findall(r"data-evp-bingo", d)), 1)
                # the one line to the calendar: its series' page's own subscription
                self.assertIn('href="/events/series/citywide-dallas/#subscribe"', d[d.index('<div id="subscribe"'):])
                # (no issue of any month in this data: no magazines — Magazines, the second build)
                self.assertNotIn('aria-labelledby="evp-month-h"', d)

    def test_the_grapevine_meeting(self):
        # the Grapevine Meeting: its presentation first, with its Start action, then what happens at it (/meetings/);
        # how to join in Details (a real Join link, its code kept out of snippets)
        gms = self.series("grapevine-meeting")
        if not gms:
            self.skipTest("the Grapevine Meeting is off in config/site.yml")
        s = settings(self)
        deck = gms["deck"] if gms["deck"] and gms["deck"] in s["decks"] else ""
        for path in ("/events/series/grapevine-meeting/", *(f"/events/{a}/" for a in gms["anchors"])):
            for pre in ("", "/es"):
                gm = main_of(self.page(pre + path))
                with self.subTest(page=pre + path):
                    got = rows(gm)
                    if gms["kind"] == "online-meeting":
                        self.assertEqual([r["href"] for r in got], [*((f"{pre}/orientation/#pres-{deck}",) if deck else ()),
                                                                    f"{pre}/meetings/#grapevine-meeting", f"{pre}/meetings/#weekly-open"])
                        if deck:
                            self.assertEqual(got[0]["act"], f"{pre}/orientation/?present={deck}")
                        self.assertIn({"": "What happens at the meeting", "/es": "Qué pasa en la reunión"}[pre],
                                      [r["title"] for r in got])
                    if gms["meetingId"]:
                        self.assertIn(f'translate="no" data-nosnippet>{html.escape(gms["meetingId"])}</span>', gm)
                        self.assertEqual(text_of(gm).count(gms["meetingId"]), 1 + bool(gms["online"] and gms["meetingId"] in gms["online"]),
                                         "its code once on screen: in Details (no \"How to join\" card too) — and in its "
                                         "link's address, the print-only line")
                    if gms["online"]:
                        self.assertIn(f'<a class="btn-primary btn-sm evp-join" href="{html.escape(gms["online"])}" target="_blank" '
                                      'rel="noopener" data-nosnippet translate="no">', section(gm, "evp-facts-h"))
                        self.assertEqual(hero_actions(gm)[0], "btn-light", "Join first")
                    # (round 54) no Bingo on an online meeting: its series' page and each of its dates' pages; nor the
                    # booth's tools
                    for gone in ("data-evp-bingo", "/games/bingo/", "/about/#booth", "/about/?booth=start"):
                        self.assertNotIn(gone, gm)
                    # (no issue of Grapevine in this data: nothing to show — Magazines, the second build)
                    self.assertNotIn('aria-labelledby="evp-month-h"', gm)

    def test_an_event_that_is_over(self):
        s = settings(self)
        for pre in ("", "/es"):
            p = self.page(f"{pre}/events/{PAST}/")
            m = main_of(p)
            with self.subTest(lang=pre or "en"):
                for word in ("987 654 3210", "9876543210", "zoom.us", "zz65", "Bring a pen", "data-cm-ics", "cm-menu"):
                    self.assertNotIn(word, m)
                self.assertIn({"": "Learn to write your story.", "/es": "Learn to write your story."}[pre], text_of(m))
                # (round 54) its banner: the day it took place and the next one of its kind — no "This event is over …
                # Its page stays here for a while"
                banner = re.search(r'<p class="evp-banner is-past">(.*?)</p>', m, re.S).group(1)
                self.assertEqual(text_of(banner), {
                    "": "This event took place on Friday, December 5, 2098. The next one: La Viña Writing Workshop — Tyler",
                    "/es": "Este evento se realizó el viernes, 5 de diciembre de 2098. El siguiente: Taller de Escritura de La Viña — Tyler"}[pre])
                self.assertIn(f'href="{pre}/events/{WS}/"', banner)
                for gone in ("This event is over", "Este evento ya pasó", "stays here", "sigue aquí"):
                    self.assertNotIn(gone, text_of(m))
                # (round 54's review) "This event took place on <day>." is the page's own content; the way on — which
                # names ANOTHER event — is ONE span, out of the page's sitemap date and off paper
                own, on = re.fullmatch(r'.*?<span><strong>(.*?)</strong>\s*<span class="evp-banner-on print:hidden" data-lastmod="skip">(.*)</span></span>',
                                       banner, re.S).groups()
                self.assertEqual(text_of(own), {"": "This event took place on Friday, December 5, 2098.",
                                                "/es": "Este evento se realizó el viernes, 5 de diciembre de 2098."}[pre])
                self.assertIn(f'href="{pre}/events/{WS}/"', on)
                dated = self.built()["dated"][f"{pre}/events/{PAST}/"]
                dated = dated[dated.index("<main"):]
                self.assertIn(text_of(own), text_of(dated), "the day it took place: its own content")
                for other in ({"": "La Viña Writing Workshop — Tyler", "/es": "Taller de Escritura de La Viña — Tyler"}[pre],
                              {"": "The next one", "/es": "El siguiente"}[pre], f"/events/{WS}/"):
                    self.assertNotIn(other, dated, "the next event is not this page's content: its date moves with that event")
                # no action in its hero; Details keep when, where, language and organizer — no cost, who can come,
                # questions, map or way to join (the committee's own event still to come has "Cost: Free" and its address)
                self.assertNotIn("hero-actions", m)
                self.assertEqual(hero_actions(m), [])
                facts = section(m, "evp-facts-h")
                # (round 54's review: in Spanish its organizer's label is in the past too — "Organizó", under a lede that
                # says "Organizó: …")
                self.assertEqual(re.findall(r"<dt>(.*?)</dt>", facts),
                                 {"": ["When", "Where", "Language", "Organized by"], "/es": ["Cuándo", "Dónde", "Idioma", "Organizó"]}[pre])
                for gone in ("google.com/maps", "evp-join", "evp-fact-join", "mailto:", "evp-map"):
                    self.assertNotIn(gone, facts)
                self.assertIn({"": "It was organized by the", "/es": "Organizó: el"}[pre], text_of(m))
                # ONE "More events": the next of its kind, tagged, alone (its past ones are its "Similar events"); no
                # magazines, no full subscribe card
                more = section(m, "evp-coming-h")
                self.assertEqual(cards(more), [(f"{pre}/events/{WS}/", {"": "Next of this kind", "/es": "Próximo evento de este tipo"}[pre])])
                self.assertIn('<span id="evp-next-h" class="evp-mini-tag is-next">', more)
                self.assertNotIn('aria-labelledby="evp-month-h"', m)
                self.assertNotIn("events.ics", text_of(m))
                # (round 54, amended) a workshop that is over keeps its presentation — with its Start action —, the
                # booth display and its guides; no Bingo cards for a day that is over
                self.assertNotIn("data-evp-bingo", m, "no bingo card for a day that is over")
                self.assertNotIn("/games/bingo/", m)
                want = [*((f"{pre}/orientation/#pres-writing-workshop",) if "writing-workshop" in s["decks"] else ()),
                        f"{pre}/about/#booth", f"{pre}/contribute/#workshop", f"{pre}/contribute/#tips", f"{pre}/contribute/#submit",
                        f"{pre}/contribute/#deadlines", f"{pre}/contribute/#record", f"{pre}/published/?scope=neta65&pub=gv",
                        *((f"{pre}/orientation/stories/",) if "stories" in s["lessons"] else ())]
                self.assertEqual([r["href"] for r in rows(m)], want)
                if "writing-workshop" in s["decks"]:
                    self.assertEqual(rows(m)[0]["act"], f"{pre}/orientation/?present=writing-workshop")
                # (round 54's review — a privacy ruling) its own flyer stays, SMALL: the card's 320px picture in a tile
                # that opens the viewer, "View flyer" beside it — never large enough to read in place once the day is
                # over (a flyer may print a meeting's ID and passcode, a member's phone: this one's event gave its Zoom
                # room); an event still to come shows it large (test_a_writing_workshop)
                flyer = section(m, "evp-flyer-h")
                self.assertNotIn("evp-flyer-big", m)
                small = re.findall(r'<a class="evp-flyer-small" href="([^"]+)"[^>]*data-cm-preview="([^"]+)"', flyer)
                self.assertEqual(small, [(f"https://drive.google.com/file/d/{PAST_FLYER}/view", f"https://drive.google.com/file/d/{PAST_FLYER}/preview")])
                self.assertRegex(flyer, rf'<img src="https://lh3\.googleusercontent\.com/d/{PAST_FLYER}=w320" alt="[^"]+" width="240" height="320" loading="lazy"')
                self.assertNotIn("=w1000", flyer)
                self.assertRegex(flyer, rf'<a class="btn-secondary btn-sm" href="https://drive\.google\.com/file/d/{PAST_FLYER}/view" target="_blank" rel="noopener" '
                                        rf'data-cm-preview="https://drive\.google\.com/file/d/{PAST_FLYER}/preview"')
                self.assertIn({"": "View flyer", "/es": "Ver volante"}[pre], text_of(flyer))
                self.assertEqual(m.count('class="evp-paper-links hidden print:block'), 1, "on paper its address, as before")
                # its "Similar events": the flyers of other similar events — never its own, never the flyer of the next
                # one, which the page shows as a card
                sim = section(m, "evp-similar-h")
                self.assertEqual(cards(sim), [], "no other workshop that is over")
                self.assertEqual(re.findall(r'<a class="evp-flyer" href="https://drive\.google\.com/file/d/([\w-]+)/view"', sim), [OTHER])
                # the one line to the calendar and the way back
                self.assertEqual(len(re.findall(r'<div id="subscribe" class="evp-foot">', m)), 1)

    def test_the_blocks_that_change_with_other_events(self):
        p = main_of(self.page(f"/events/{WS}/"))
        for h in ("evp-coming-h", "evp-similar-h", "evp-month-h"):
            if f'aria-labelledby="{h}"' not in p:
                continue
            with self.subTest(block=h):
                # the block itself, or the block around it, says data-lastmod="skip"
                at_ = p.index(f'aria-labelledby="{h}"')
                opening = p[p.rindex("<", 0, at_):p.index(">", at_)]
                around = p[:at_].rsplit('data-lastmod="skip"', 1)
                self.assertTrue('data-lastmod="skip"' in opening or len(around) == 2)
        self.assertIn('aria-labelledby="evp-coming-h"', p)
        self.assertIn('aria-labelledby="evp-similar-h"', p)
        # (round 54) the next event of its kind is a card of "More events" — inside the skipped block —, tagged, on
        # every page that has one (test_an_event_that_is_over: the first card)
        for u, page in self.event_pages().items():
            page = main_of(page)
            self.assertLessEqual(page.count('id="evp-next-h"'), 1, u)
            if 'id="evp-next-h"' in page:
                more = page[page.index('<div class="evp-more" data-lastmod="skip">'):]
                self.assertIn('id="evp-next-h"', more[:more.index("</section>")], u)
            # every block of other events is skipped, wherever it is
            for sec in re.findall(r'<section class="evp-(?:similar|month|chips)"[^>]*>|<section class="card card-pad evp-chips"[^>]*>', page):
                self.assertIn('data-lastmod="skip"', sec, u)
        # (round 54) the magazines of its month only when an issue of that month is out — this data has none: no
        # section (until then two "Coming soon" tiles on every page)
        for u, page in self.event_pages().items():
            self.assertNotIn('aria-labelledby="evp-month-h"', page, u)
            self.assertNotRegex(text_of(main_of(page)), r"Coming soon|Próximamente", u)
        dated = self.built()["dated"][f"/events/{WS}/"]
        words = text_of(dated[dated.index("<main"):])
        self.assertNotIn("GSR/DCM Orientation — West", words, "another event's card is not this page's content")
        self.assertNotIn("Grapevine Writing Workshop — Plano", words, "nor a similar event's")
        self.assertNotIn(OTHER, dated[dated.index("<main"):], "nor a similar event's flyer")
        self.assertIn("La Viña Writing Workshop — Tyler is an AA writing workshop", text_of(dated))
        self.assertIn(OWN, dated, "its own flyer is its content")
        # the flyer viewer's own words: never in search snippets
        self.assertRegex(self.page(f"/events/{WS}/"), r'<div data-nosnippet>\s*<dialog id="cm-preview"')


# Every kind's settings, decks, lessons, guides and Drive flyers of its own (never the committee's files):
# test_r37_spine's settings with the links a page reads, and the model alone, as the templates' pagination calls it.
KSITE = {**SPINE_SITE, "committee_es": "Comité de Prueba", "contact_email": "committee@example.org",
         "links": {**SPINE_SITE["links"], "lv_share_story": "https://lv.example.org/share",
                   "gvr_register": "https://gv.example.org/register", "rlv_register": "https://lv.example.org/register"},
         # (the typed series — an information workshop every month — has its own flyers' pattern, as La Viña's has)
         "recurring_events": [{**e, "flyer_match": "charla mensual de prueba"} if e.get("key") == "typed-series" else e
                              for e in SPINE_SITE["recurring_events"]]}


def _both(en: str, es: str) -> dict:
    return {"en": en, "es": es}


def _view(fid: str) -> str:
    return f"https://drive.google.com/file/d/{fid}/view"


def _flyer(fid: str, title: str, day: str, lang: str = "en") -> dict:
    return {"id": f"drive:{fid}", "source": "drive", "kind": "photo", "url": _view(fid), "title": title, "lang": lang, "date": day,
            "category": "flyers", "status": "ok", "tags": [], "extra": {"file_id": fid, "view_url": _view(fid)}}


def _pdf(slug: str, title: str, lang: str, host: str = "www.aagrapevine.org") -> dict:
    return {"id": f"pdf:{slug}", "source": "crawl", "kind": "pdf", "status": "ok", "title": title, "lang": lang, "date": "2098-01-01",
            "url": f"https://{host}/sites/default/files/{slug}.pdf", "tags": [], "extra": {}}


KDECKS = [{"id": i, "title": _both(t, t), "card": {"title": _both(t, t), "summary": _both("About it.", "Sobre ella.")},
           "minutes": 60, **({"lang": "es"} if i == "taller-de-escritura" else {})}
          for i, t in (("writing-workshop", "Test writing deck"), ("taller-de-escritura", "Taller de prueba"),
                       ("recording-workshop", "Test recording deck"), ("information-workshop", "Test info deck"),
                       ("orientation-workshop", "Test orientation deck"), ("grapevine-meeting", "Test GV deck"))]
LITTABLE = _both("Set up a test table people stop at.", "Arma una mesa de prueba.")
KLESSONS = [{"id": "magazines", "title": _both("The magazines", "Las revistas"), "summary": _both("What they are.", "Qué son.")},
            {"id": "subscriptions", "title": _both("Subscriptions", "Suscripciones"), "summary": _both("How.", "Cómo.")},
            {"id": "role", "title": _both("The role", "El servicio"), "summary": _both("What a rep does.", "Qué hace.")},
            {"id": "literature-table", "title": _both("Your literature table", "Tu mesa de literatura"), "summary": LITTABLE},
            {"id": "stories", "title": _both("Stories", "Historias")}]          # (no summary of its own)
# the workshop guides (data/site/pdfs.json: eleventy/filters/read.js writerKit) — two in English, one in Spanish
KPDFS = [_pdf("writing-workshop-guide", "Grapevine Writing Workshop Guide", "en"),
         _pdf("guidelines-for-contributing", "Guidelines for Contributing to Grapevine", "en"),
         _pdf("pautas-para-colaborar", "Pautas para colaborar con La Viña", "es", "www.aalavina.org")]
GUIDES = [p["url"] for p in KPDFS]
# the Drive's flyers: the writing workshop's own, three past workshops', one of no event of the lists, a cancelled
# workshop's, an assembly's (no workshop's pattern), and the information workshops' — a date's of the monthly talk, one
# the talk's own flyer_match finds, one from elsewhere
K_OWN, K_P1, K_P2, K_P4, K_X1, K_OFF, K_ASM = ("1KindOwnFlyerAbCdEfGh", "1KindPastOneAbCdEfGhI", "1KindPastTwoAbCdEfGhI",
                                               "1KindPastFourAbCdEfGh", "1KindOtherAbCdEfGhIjK", "1KindCancelledAbCdEfG",
                                               "1KindAssemblyAbCdEfGh")
K_TALK2, K_TALKM, K_INFO, K_DOCF = "1KindTalkTwoAbCdEfGhI", "1KindTalkMatchAbCdEfG", "1KindInfoElsewhereAbC", "1KindDocFlyerAbCdEfGh"
KDRIVE = [
    _flyer(K_OWN, "Writing Workshop - Hall Dos, Plano", "2099-01-05"),
    _flyer(K_P1, "Writing Workshop - December", "2098-11-20"),
    _flyer(K_P2, "Taller de Escritura - noviembre", "2098-10-20", "es"),
    _flyer(K_P4, "Writing Workshop - September", "2098-08-20"),
    _flyer(K_X1, "Taller de Escritura de La Viña - Grupo Nueve", "2098-07-01", "es"),
    _flyer(K_OFF, "Writing Workshop - the cancelled one", "2099-01-02"),
    _flyer(K_ASM, "Spring Assembly flyer", "2099-01-03"),
    _flyer(K_TALK2, "Information Workshop - Charla mensual, March", "2099-01-04"),
    _flyer(K_TALKM, "Information Workshop - charla mensual de prueba (general)", "2098-12-20"),
    _flyer(K_INFO, "Information Workshop - Elsewhere", "2098-12-10"),
]
AGENDA = "https://docs.google.com/document/d/1KindAgendaAbCdEfGhIjKl/edit"
FORM = "https://docs.google.com/forms/d/1KindFormAbCdEfGhIjKlMn/viewform"

KINDS_JS = r"""
const M = await imp("eleventy/event-page-model.js");
const P = await imp("eleventy/event-pages.js");
const site = { ...input.site, built: input.now };
const full = { db: { events: { items: input.items, cancelled: input.cancelled }, drive: { items: input.drive }, pdfs: { items: input.pdfs },
                     announcements: { items: input.ann }, audio_project: input.audio, articles: input.articles || { items: [], issues: [] } },
               site, languages: ["en", "es"], presentations: { decks: input.decks, problems: [] },
               orientation: { lessons: input.lessons }, carry: {}, monthlyKeys: [] };
const d = M.eventPageData(full);
// a page's model, as the tests read it: its rows (the model's `useful`), its Details, its share text (`when`), its
// outside pages, the other events ("More events": [page, tag, has a thumbnail]) and its similar events
const model = (p) => ({ kind: p.kind.kind, past: !!(p.ev && p.ev.past), eyebrow: p.m.eyebrow || "", hero: p.m.hero, when: p.m.when, lede: p.m.lede,
  facts: p.m.facts, banners: p.m.banners, directions: p.m.directions || "", links: p.m.links, latest: p.m.latest,
  rows: p.m.useful.map((r) => r.id), useful: p.m.useful, bingo: p.m.bingo || "", flyer: p.m.flyer || null, chips: p.m.chips || [],
  hrefs: p.m.useful.flatMap((r) => [r.href, ...(r.act ? [r.act.href] : []), ...r.links.map((l) => l.href)]),
  more: p.m.more.map((x) => [x.href, x.tag, !!x.thumb]),
  // (a small card's day line — "More events" and "Similar events" —: its event's page → its words)
  moreWhen: Object.fromEntries([...p.m.more, ...(p.m.similar ? p.m.similar.events : [])].map((x) => [x.href, x.when])),
  // (the magazines of its month: null, or its tiles — each "Coming soon" or not)
  month: p.m.month ? { key: p.m.month.key, gv: p.m.month.gv ? p.m.month.gv.soon : null, lv: p.m.month.lv ? p.m.month.lv.soon : null } : null,
  // (a small card's "Details to be confirmed": the key of its badge's words, "" for none — and its place line)
  moreOpen: Object.fromEntries(p.m.more.map((x) => [x.href, [x.tentative, x.locationTba ? x.location : ""]])),
  similar: p.m.similar ? { events: p.m.similar.events.map((x) => [x.href, x.tag, x.thumb]), flyers: p.m.similar.flyers } : null });
const of = (list, lang, key) => Object.fromEntries(list.filter((p) => p.lang === lang).map((p) => [p[key], model(p)]));
out({ en: of(d.pages, "en", "anchor"), es: of(d.pages, "es", "anchor"), hubs: of(d.hubs, "en", "key"), hubs_es: of(d.hubs, "es", "key"),
      table: JSON.parse(JSON.stringify(P.EVENT_KINDS)) });
"""


class EveryKind(unittest.TestCase):
    """Each kind's page as the model gives it (eleventy/event-page-model.js, from the ONE list of a kind's links —
    eleventy/event-pages.js EVENT_KINDS resources): its rows in order — a row the data cannot give (no display album,
    no official page) left out —, the Bingo row by kind and only at a place, its outside pages, its Details, the other
    events and a workshop's similar events. And the words the model gives: a lesson's own summary, the guides'
    languages, our committee's name in Spanish, an online event over several days, no language guessed."""
    r: dict | None = None
    LVW_DAY = nth_weekday(2099, 1, 3, 4)
    LVW_MOVED = date(2099, 2, 18)                # (February's fourth Thursday, the 26th, is in the series' skip_dates)
    TALK_DAYS = [nth_weekday(2099, m, SAT, 1) for m in (2, 3)]
    GVM_FAR, GVM_OVER = nth_weekday(2099, 12, WED, 1), nth_weekday(2098, 12, WED, 1)

    def got(self) -> dict:
        if EveryKind.r is None:
            d = lambda m, day: date(2099, m, day)  # noqa: E731
            ev = lambda slug, title, day, **kw: item(slug, title, at(day, "10:00"), at(day, "12:00"), **kw)  # noqa: E731
            over = lambda slug, title, day, **kw: ev(slug, title, day, past=True, **kw)  # noqa: E731
            zoom = lambda n: {"online_url": f"https://us02web.zoom.us/j/{n * 10}", "platform": "Zoom",  # noqa: E731
                              "meeting_id": f"{n:03d} {n:03d} {n:03d}{n % 10}"}
            # (its Spanish title names its language, as the committee's own does: config/site.yml title_es)
            gv = {"rule": GVM, "host": "neta", "online_url": "https://meet.google.com/abc-defg-hij", "platform": "Google Meet",
                  "meeting_id": "abc-defg-hij", "online": True, "title_es": "Reunión de Grapevine (en inglés)"}
            lv = {"host": "lv", "online_url": "https://us06web.zoom.us/j/12345678901", "platform": "Zoom", "online": True}
            items = [
                ev("rec", "La Viña Recording Workshop — Duncanville", d(2, 7), tags=["workshop", "la-vina"], **TYLER),
                ev("acm", "Test Winter ACM", d(2, 21), tags=["neta65", "acm"], **PLANO),
                ev("th", "Delegate — Conference Connect Town Hall", d(2, 22), tags=["neta65", "town-hall"], **PLANO),
                ev("ig", "La Viña Intergroup Meeting — Fort Worth", d(2, 23), tags=["intergroup", "la-vina"], **TYLER),
                ev("pic", "Test Picnic", d(2, 24), **TYLER),
                ev("ww", "Test Writing Workshop — Plano", d(2, 25), tags=["workshop"], flyer_url=_view(K_OWN), district="87",
                   cost="$10 at the door", **PLANO),
                # another group's workshop held in Spanish; an information workshop and an orientation at a place
                ev("lvww", "La Viña Writing Workshop — Tyler", d(5, 2), tags=["workshop", "la-vina"],
                   organizer="District 99 La Viña Committee", **TYLER),
                ev("info", "Test Information Workshop — Tyler", d(3, 28), tags=["workshop"], **TYLER),
                ev("gvro", "GVR/RLV Orientation Workshop — Longview", d(4, 4), tags=["workshop"], **LONGVIEW),
                # the Area's own: an orientation whose text names its agenda, an assembly, ACMs
                ev("gsr", "GSR/DCM Orientation — East", d(1, 31), tags=["neta65", "gsr-dcm-orientation"],
                   body_md=f"An orientation for the Area's new servants.\n\n[Agenda for the day]({AGENDA})", **TYLER),
                item("asm", "Test Spring Assembly", "2099-03-20", "2099-03-22", tags=["neta65", "assembly"], **PLANO),
                # "its own page elsewhere" only — not the Area's home page, a page of our own site or a meeting's room
                ev("acm-home", "Test Spring ACM", d(4, 17), tags=["neta65", "acm"], url="https://area.example.org/", **PLANO),
                ev("acm-ours", "Test Summer ACM", d(7, 17), tags=["neta65", "acm"], url=f"{BASE}/about/", **PLANO),
                ev("th-room", "Test Town Hall Online", d(5, 1), tags=["neta65", "town-hall"],
                   url="https://meet.google.com/abc-defg-hij", **PLANO),
                ev("acm-page", "Test Fall ACM", d(10, 16), tags=["neta65", "acm"],
                   url="https://area.example.org/events/fall-acm/", **PLANO),
                # tentative: its place open; its times open; both; neither said
                ev("tbc-place", "Test Winter ACM 2100", d(12, 19), tags=["neta65", "acm"], location="Venue to be announced",
                   location_tba=True, tentative=True),
                item("tbc-times", "Test Fall Assembly", "2099-09-18", "2099-09-20", tags=["neta65", "assembly"], tentative=True, **PLANO),
                item("tbc-both", "Test Summer Assembly", "2099-06-26", "2099-06-28", tags=["neta65", "assembly"], tentative=True,
                     location="Venue to be announced", location_tba=True),
                ev("tbc-plain", "Test Fall Town Hall", d(11, 7), tags=["neta65", "town-hall"], tentative=True, **PLANO),
                # a long title with brackets: its Bingo card's name is never cut inside them
                item("asm-long", "XLII Reunión de A.A. Zona Norte de Texas (A.A. Un camino a la libertad)", "2099-08-07",
                     "2099-08-09", tags=["neta65", "assembly"], **PLANO),
                # online over three days; a workshop held online only (its passcode a field); one at a place AND online
                item("rng", "Online Writing Retreat", at(d(2, 5), "18:00"), at(d(2, 7), "12:00"), **zoom(444)),
                ev("ww-online", "Online Writing Workshop", d(6, 6), tags=["workshop"], passcode="zz77", **zoom(777)),
                ev("hyb", "Hybrid Writing Workshop — Tyler", d(6, 20), tags=["workshop"], **zoom(888), **TYLER),
                # a service meeting whose link is shared on request
                ev("svc", "Test Area Chairs Service Meeting", d(5, 12), host="gv", type="service-meeting", online=True,
                   platform="Zoom", contact="chairs@example.org", tags=["grapevine"]),
                # the magazines' calendars: La Viña's listing; Grapevine's, which names the event's own website
                item("zona", "Reunión de Prueba de la Zona Norte", "2099-03-07", "2099-03-07", category="lv-calendar",
                     source="calendar", url="https://www.aalavina.org/get-involved/events/2099-03-07/zona-norte"),
                item("seta", "64th Test Convention", "2099-01-29", "2099-01-31", category="gv-calendar", source="calendar",
                     url="https://www.aagrapevine.org/events/test-convention", website="https://convention.example.org/2099",
                     location="Hotel Uno, Houston, TX"),
                # one named after the group that holds it
                ev("round-up", "7th Annual Test Round-Up", d(8, 22), organizer="Test Round-Up", **TYLER),
                # an event whose `url:` is a Google Form (and a flyer of its own); one whose `url:` is its own flyer
                ev("doc", "Test Open House", d(8, 1), url=FORM, flyer_url=_view(K_DOCF), **TYLER),
                ev("own-flyer", "Test Speaker Night", d(8, 15), url=_view(K_DOCF) + "?usp=sharing", flyer_url=_view(K_DOCF), **TYLER),
                # the monthly series: a date each — the Grapevine Meeting's next, a far one and one that is over; La
                # Viña's workshop and its February date, which the host moved; the monthly talk's two dates
                series_date("citywide-dallas", cw[1], "17:30", "19:30", "GV/LV booth at CityWide Test", rule=CW,
                            location=CW_PLACE, host="neta"),
                series_date("lv-monthly-workshop", self.LVW_DAY, "14:00", "15:00",
                            "La Viña Monthly Virtual Workshop (in Spanish)", rule=LVW, **lv),
                item("x", "La Viña Monthly Virtual Workshop (in Spanish)", at(self.LVW_MOVED, "14:00"), at(self.LVW_MOVED, "15:00"),
                     category="flyer", source="drive", ident="ev:flyer:lvflyerfeb7654", series_of="lv-monthly-workshop", **lv),
                series_date("grapevine-meeting", gvm[0], "19:00", "20:00", "Grapevine Meeting", **gv),
                series_date("grapevine-meeting", self.GVM_FAR, "19:00", "20:00", "Grapevine Meeting", **gv),
                series_date("grapevine-meeting", self.GVM_OVER, "19:00", "20:00", "Grapevine Meeting", past=True, **gv),
                *[series_date("typed-series", t, "10:00", "11:00", "Test Monthly Talk", rule=TALK, location=CW_PLACE, host="neta",
                              **({"flyer_url": _view(K_TALK2)} if i else {})) for i, t in enumerate(self.TALK_DAYS)],
                # over: four writing workshops (three with a flyer) and two ACMs
                over("wwp1", "Old Writing Workshop — December", date(2098, 12, 6), tags=["workshop"], flyer_url=_view(K_P1), **TYLER),
                over("wwp2", "Old Writing Workshop — November", date(2098, 11, 1), tags=["workshop"], flyer_url=_view(K_P2), **TYLER),
                # (La Viña's, with its page on the Area's site: a workshop of ours that is over links it no more)
                over("wwp3", "Old Writing Workshop — October", date(2098, 10, 4), tags=["workshop", "la-vina"],
                     url="https://area.example.org/events/old-workshop/", **TYLER),
                over("wwp4", "Old Writing Workshop — September", date(2098, 9, 6), tags=["workshop"], flyer_url=_view(K_P4), **TYLER),
                # (its record gives its flyer's picture 600px wide, as a Drive flyer's own event does)
                over("acmp1", "Old Fall ACM", date(2098, 10, 18), tags=["neta65", "acm"], flyer_url=_view(K_ASM),
                     flyer_thumb=f"https://lh3.googleusercontent.com/d/{K_ASM}=w600", **PLANO),
                # (an Area event that is over keeps its page on the Area's site; a sign-up form is dropped with the day)
                over("acmp2", "Old Summer ACM", date(2098, 7, 19), tags=["neta65", "acm"],
                     url="https://area.example.org/events/summer-acm/", **PLANO),
                over("docp", "Old Open House", date(2098, 6, 6), url=FORM, **TYLER),
            ]
            cancelled = [ev("ww-off", "Cancelled Writing Workshop", d(3, 14), tags=["workshop"], cancelled=True,
                            flyer_url=_view(K_OFF), **TYLER)]
            ann = [{"id": "ann:x", "source": "committee", "kind": "announcement", "title": "Offers", "lang": "en",
                    "date": "2099-01-01", "status": "ok", "extra": {"slug": "2099-01-01-offers", "pinned": True}}]
            audio = {"gv": {"phone": "(555) 010-0001", "tel": "+15550100001"}, "lv": {"phone": "(555) 010-0002", "tel": "+15550100002"}}
            EveryKind.r = run_js(self, KINDS_JS, now=NOW, data={
                "items": items, "cancelled": cancelled, "drive": KDRIVE, "pdfs": KPDFS, "ann": ann, "audio": audio, "now": NOW,
                "site": KSITE, "decks": KDECKS, "lessons": KLESSONS})
        return EveryKind.r

    # (round 54's second review) Records the lists do not have today, on a small list of their own (the list above
    # stays as its checks pin it): bare listings of the magazines' calendars whose TITLE gives them a kind of ours — a
    # writing workshop that is over, another Area's GSR/DCM orientation and a writing workshop to come —, the
    # committee's own events of those kinds beside them, and outside pages that are not https.
    odd: dict | None = None

    def got_odd(self) -> dict:
        if EveryKind.odd is None:
            ev = lambda slug, title, day, **kw: item(slug, title, at(day, "10:00"), at(day, "12:00"), **kw)  # noqa: E731
            listing = lambda slug, title, day, cat, **kw: item(slug, title, day, day, category=cat, source="calendar", **kw)  # noqa: E731
            items = [
                # over: La Viña's listing of someone's writing workshop; a listing of no kind of ours, which names the
                # event's own website (the control); the committee's own workshop, with its page on the Area's site
                listing("lv-taller", "Taller de Escritura de La Viña — Houston", "2098-11-14", "lv-calendar", past=True,
                        url="https://www.aalavina.org/get-involved/events/2098-11-14/taller-de-escritura"),
                listing("gv-roundup", "Test Roundup", "2098-11-21", "gv-calendar", past=True,
                        url="https://www.aagrapevine.org/events/test-roundup", website="https://roundup.example.org/"),
                ev("own-ww", "Old Writing Workshop — Tyler", date(2098, 10, 4), tags=["workshop"], past=True,
                   url="https://area.example.org/events/old-workshop/", **TYLER),
                # to come: Grapevine's listings of another Area's orientation and of a writing workshop; ours
                listing("seta-orient", "SETA GSR/DCM Orientation", "2099-03-07", "gv-calendar",
                        url="https://www.aagrapevine.org/events/seta-orientation", location="Hotel Uno, Houston, TX"),
                listing("gv-ww", "Writing Workshop — Houston", "2099-03-14", "gv-calendar",
                        url="https://www.aagrapevine.org/events/writing-workshop-houston"),
                # (… and of another Area's assembly, which names no page of its own: its kind's "official page" row
                # would fall back on OUR Area's website)
                listing("seta-assembly", "SETA Spring Assembly", "2099-03-21", "gv-calendar", location="Hotel Uno, Houston, TX"),
                ev("our-orient", "GSR/DCM Orientation — East", date(2099, 1, 31), tags=["neta65", "gsr-dcm-orientation"], **TYLER),
                ev("our-ww", "Test Writing Workshop — Tyler", date(2099, 2, 25), tags=["workshop"], **TYLER),
                # an outside page that is not https: an event's own `url:`, its https twin, a website a listing names
                ev("http-url", "Test Anniversary", date(2099, 4, 11), url="http://oldgroup.example.org/anniversary", **TYLER),
                ev("https-url", "Test Birthday", date(2099, 4, 18), url="https://oldgroup.example.org/birthday", **TYLER),
                listing("http-site", "Test Convention", "2099-05-08", "gv-calendar",
                        url="https://www.aagrapevine.org/events/test-convention-2", website="http://convention.example.org/2099"),
            ]
            EveryKind.odd = run_js(self, KINDS_JS, now=NOW, data={
                "items": items, "cancelled": [], "drive": [], "pdfs": KPDFS, "ann": [], "audio": {}, "now": NOW,
                "site": KSITE, "decks": KDECKS, "lessons": KLESSONS})
        return EveryKind.odd

    # the pages' anchors
    A_LVW = f"ev-recurring-lv-monthly-workshop-{LVW_DAY.isoformat()}"
    A_MOVED = "ev-flyer-lvflyerfeb7654"
    A_GVM0 = f"ev-recurring-grapevine-meeting-{gvm[0].isoformat()}"
    A_FAR = f"ev-recurring-grapevine-meeting-{GVM_FAR.isoformat()}"
    A_OVER = f"ev-recurring-grapevine-meeting-{GVM_OVER.isoformat()}"
    A_TALKS = [f"ev-recurring-typed-series-{t.isoformat()}" for t in TALK_DAYS]

    def test_the_kinds(self):
        g = self.got()
        r, table = g["en"], g["table"]
        ww = ["deck", "booth", "bingo", "contribute", "kit", "tips", "submit", "deadlines", "record", "published", "stories"]
        info = ["deck", "booth", "bingo", "omag", "osubs", "mags", "listen", "watch", "littable"]
        booth = ["booth", "bingo", "littable", "offers", "mags", "bulletin"]          # (no album of our displays here)
        want = {
            # the four workshops: the presentation, the booth display, the Bingo cards — then every guide of the kind
            "ww": ("writing-workshop", ww), "lvww": ("writing-workshop", ww), "hyb": ("writing-workshop", ww),
            "rec": ("recording-workshop", ["deck", "booth", "bingo", "record", "kit", "listen", "published", "tips"]),
            "info": ("information-workshop", info), self.A_TALKS[0]: ("information-workshop", info),
            "gvro": ("gvr-orientation", ["deck", "booth", "bingo", "sessions", "gvr", "register", "role"]),
            # the Area's in-person events: the Bingo cards (its agenda first; the Area's own site is its organizer's
            # link in Details, so no row repeats it) — a town hall: none. (round 54's review) An assembly's and an
            # ACM's list comes down to the Bingo cards ALONE: no row, no card — the foot's one line (FOOT, below)
            "gsr": ("gsr-dcm-orientation", ["agenda", "bingo", "role", "gvr"]),
            "asm": ("assembly", []), "acm": ("acm", []), "acm-home": ("acm", []),
            "acm-ours": ("acm", []), "acm-page": ("acm", []), "tbc-place": ("acm", []),
            "th": ("town-hall", []), "th-room": ("town-hall", []),
            # someone else's, held online, or one the rules cannot place: no Bingo, no booth tools
            "ig": ("intergroup", []), "pic": ("other", []), "rng": ("other", []), "svc": ("service-meeting", []),
            "ev-lv-calendar-zona": ("calendar", []), "ev-gv-calendar-seta": ("calendar", []),
            # a workshop held online only: its presentation and its guides — no table to set, nothing to print
            "ww-online": ("writing-workshop", [x for x in ww if x not in ("booth", "bingo")]),
            # our monthly series
            CW_DATES[1]: ("booth", booth), self.A_LVW: ("magazine-workshop", ["lvshare", "record", "listen"]),
            self.A_MOVED: ("magazine-workshop", ["lvshare", "record", "listen"]),
            self.A_GVM0: ("online-meeting", ["deck", "gvm", "weekly"]), self.A_FAR: ("online-meeting", ["deck", "gvm", "weekly"]),
            # once it is over: no agenda, no Bingo, no outside page — its presentation, the display and its guides stay
            "wwp1": ("writing-workshop", [x for x in ww if x != "bingo"]), "acmp1": ("acm", []),
            self.A_OVER: ("online-meeting", ["deck", "gvm", "weekly"]),
        }
        for anchor, (kind, rows_) in want.items():
            with self.subTest(anchor=anchor):
                self.assertEqual((r[anchor]["kind"], r[anchor]["rows"]), (kind, rows_))
        # the pages whose Bingo cards are the foot's line: the assemblies and the ACMs still to come — no other page
        # (an assembly the Area does not organize — "asm-long", the zone's gathering — lists the Area's site too: a row)
        FOOT = {"asm", "acm", "acm-home", "acm-ours", "acm-page", "tbc-place", "tbc-times", "tbc-both"}
        self.assertEqual(r["asm-long"]["rows"], ["bingo", "area"])
        self.assertEqual({a for a, p in r.items() if p["bingo"]}, FOOT)
        self.assertEqual({a for a, p in g["es"].items() if p["bingo"]}, FOOT)
        self.assertEqual([k for k, h in g["hubs"].items() if h["bingo"]], [], "a series' page with other rows keeps its row")
        # the Bingo cards' address, wherever the page has them: their row's, or the foot's line
        bingo_of = lambda page: page["bingo"] or next(x["href"] for x in page["useful"] if x["id"] == "bingo")  # noqa: E731
        self.assertEqual(g["hubs"]["citywide-dallas"]["rows"], booth)
        self.assertEqual(g["hubs"]["grapevine-meeting"]["rows"], ["deck", "gvm", "weekly"])
        self.assertEqual(g["hubs"]["lv-monthly-workshop"]["rows"], ["lvshare", "record", "listen"])
        # ONE list of a kind's links: every page's rows are its kind's (EVENT_KINDS resources), in that order, its own
        # agenda first — in both languages, on the series' pages too; never a row twice
        for lang in ("en", "es", "hubs"):
            for anchor, p in g[lang].items():
                with self.subTest(one_list=f"{lang}:{anchor}"):
                    # (a row the data cannot give may leave its place to the kind's fallback: an assembly without a page
                    # of its own elsewhere → the Area's site, "official" → "area")
                    kind_ = table[p["kind"]]
                    order = ["agenda", *(x for i in kind_["resources"] for x in (i, kind_["resourceFallback"].get(i)) if x)]
                    self.assertEqual(p["rows"], [x for x in order if x in p["rows"]])
                    self.assertFalse(set(p["rows"]) - set(order))
                    self.assertEqual(len(p["rows"]), len(set(p["rows"])))
                    # the Bingo row: only for a kind that has one, never once it is over, never held online only
                    bingo = [u for u in p["useful"] if u["bingo"]]
                    self.assertEqual([u["id"] for u in bingo], ["bingo"] if "bingo" in p["rows"] else [])
                    self.assertFalse((bingo or p["bingo"]) and (p["past"] or not table[p["kind"]]["bingo"]))
                    # … a row among other rows, or the foot's line when it would be the only row — never both
                    self.assertFalse(p["bingo"] and p["rows"], "the foot's line only when the page lists nothing else")
                    self.assertFalse(len(p["rows"]) == 1 and bingo, "the Bingo cards alone are no card")
                    if p["bingo"]:
                        self.assertRegex(p["bingo"], r"^(?:/es)?/games/bingo/#lang=")
                    self.assertFalse([h for h in p["hrefs"] if "bs=" in h], "never a booth link that replaces its settings")
        self.assertEqual(g["es"]["ww"]["rows"], r["ww"]["rows"])
        # the rows' links
        row = lambda page, i: next(x for x in page["useful"] if x["id"] == i)  # noqa: E731
        self.assertEqual((row(r["ww"], "deck")["href"], row(r["ww"], "deck")["act"]),
                         ("/orientation/#pres-writing-workshop", {"href": "/orientation/?present=writing-workshop", "labelKey": "evpage.cta.start", "note": ""}))
        self.assertEqual(row(r["ww"], "deck")["textKey"], "evpage.res.deck_t", "its own presentation, not the closest one")
        self.assertEqual((row(r["ww"], "booth")["href"], row(r["ww"], "booth")["act"]),
                         ("/about/#booth", {"href": "/about/?booth=start", "labelKey": "evpage.res.booth_start", "note": ""}))
        self.assertEqual([u["id"] for u in r["ww"]["useful"] if u["act"]], ["deck", "booth"], "the two with an action")
        # a workshop held in Spanish: the Spanish deck, said on the English page; an English deck on the Spanish page
        self.assertEqual(row(r["lvww"], "deck")["act"], {"href": "/orientation/?present=taller-de-escritura", "labelKey": "evpage.cta.start",
                                                         "note": "evpage.res.in_spanish"})
        self.assertEqual(row(g["es"]["lvww"], "deck")["act"]["note"], "")
        self.assertEqual(row(g["es"]["ww"], "deck")["act"], {"href": "/es/orientation/?present=writing-workshop",
                                                             "labelKey": "evpage.cta.start", "note": "evpage.res.in_english"})
        # the Bingo cards, filled in: the occasion of the kind, the magazine, the language it is held in, its day
        for anchor, card in {"ww": "#lang=en&mag=both&where=workshop&event=Test%20Writing%20Workshop%20%E2%80%94%20Plano&date=2099-02-25",
                             "rec": "#lang=es&mag=lv&where=workshop&event=La%20Vi%C3%B1a%20Recording%20Workshop%20%E2%80%94%20Duncanville&date=2099-02-07",
                             "gsr": "#lang=en&mag=both&where=assembly&event=GSR%2FDCM%20Orientation%20%E2%80%94%20East&date=2099-01-31",
                             "asm": "#lang=en&mag=both&where=assembly&event=Test%20Spring%20Assembly&date=2099-03-20",
                             "acm": "#lang=en&mag=both&where=acm&event=Test%20Winter%20ACM&date=2099-02-21",
                             CW_DATES[1]: f"#lang=en&mag=both&where=booth&event=GV%2FLV%20booth%20at%20CityWide%20Test&date={cw[1].isoformat()}"}.items():
            with self.subTest(bingo=anchor):
                self.assertEqual(bingo_of(r[anchor]), "/games/bingo/" + card)
                if not r[anchor]["bingo"]:
                    self.assertEqual((row(r[anchor], "bingo")["labelKey"], row(r[anchor], "bingo")["textKey"]), ("evpage.sec.bingo", "evpage.sec.bingo_text"))
        # a place to be announced is still a place to bring them to; a card's name is cut at a word, never inside its brackets
        self.assertIn("where=acm&", bingo_of(r["tbc-place"]))
        event = unquote(re.search(r"&event=([^&]+)", bingo_of(r["asm-long"])).group(1))
        self.assertEqual(event, "XLII Reunión de A.A. Zona Norte de Texas")
        # its agenda: the link its own text names, first
        self.assertEqual((r["gsr"]["useful"][0]["href"], r["gsr"]["useful"][0]["label"], r["gsr"]["useful"][0]["ext"]),
                         (AGENDA, "Agenda for the day", True))
        self.assertIn("tel:+15550100002", r["rec"]["hrefs"], "La Viña's record-your-story line")
        self.assertIn("/listen/?show=lvo", r["rec"]["hrefs"])
        # (round 43: the bulletin's page, never the pinned post's anchor — it would date every booth page again; the
        # Shop itself, never its #offers section, which comes and goes)
        self.assertIn("/bulletin/", r[CW_DATES[1]]["hrefs"])
        self.assertIn("/shop/", r[CW_DATES[1]]["hrefs"])
        self.assertFalse([h for h in r[CW_DATES[1]]["hrefs"] if "2099-01-01-offers" in h or "#offers" in h])
        self.assertIn("https://lv.example.org/share", r[self.A_LVW]["hrefs"])
        self.assertEqual([l["href"] for l in row(r["gvro"], "register")["links"]],
                         ["https://gv.example.org/register", "https://lv.example.org/register"])
        self.assertEqual([l["href"] for l in row(r["gvro"], "gvr")["links"]], ["/gvr/#job", "/gvr/#steps", "/gvr/#kits"])
        self.assertEqual((row(r["gsr"], "gvr")["href"], row(r["gsr"], "gvr")["links"]), ("/gvr/#job", []), "the job alone")
        # never a row for a link the page gives already (its outside page's button, its organizer's own site), a page of
        # our own site or a meeting's room
        for a in ("acm", "acm-home", "acm-ours", "acm-page", "th", "th-room"):
            with self.subTest(no_official=a):
                self.assertFalse([h for h in r[a]["hrefs"] if "meet.google.com" in h or h.startswith(BASE) or "area.example.org" in h])

    def test_the_words(self):
        g = self.got()
        en, es = g["en"], g["es"]
        res = lambda page, i: next(x for x in page["useful"] if x["id"] == i)  # noqa: E731
        # a GVR / RLV 101 lesson's row: its own summary (config/orientation.yml), else the one shared line
        self.assertEqual((res(en[CW_DATES[1]], "littable")["text"], res(en[CW_DATES[1]], "littable")["textKey"]), (LITTABLE["en"], ""))
        self.assertEqual(res(es[CW_DATES[1]], "littable")["text"], LITTABLE["es"])
        self.assertEqual((res(en["ww"], "stories")["text"], res(en["ww"], "stories")["textKey"]), ("", "evpage.res.lesson_t"))
        # the deadlines' calendar: a file the template puts in the page's language (/es/deadlines.ics)
        self.assertEqual([(x["href"], x.get("file")) for x in res(es["ww"], "deadlines")["links"]], [("/deadlines.ics", True)])
        # (round 54) the workshop guides: as the Library lists them; on an event held in Spanish the Spanish one first;
        # a guide in another language than the page's is marked — "(in Spanish)", "(en inglés)"
        kit = lambda page: [(x["href"], x["note"], x["lang"]) for x in res(page, "kit")["links"]]  # noqa: E731
        self.assertEqual(kit(en["ww"]), [(GUIDES[0], "", ""), (GUIDES[1], "", ""), (GUIDES[2], "evpage.res.in_spanish", "es")])
        self.assertEqual(kit(en["lvww"]), [(GUIDES[2], "evpage.res.in_spanish", "es"), (GUIDES[0], "", ""), (GUIDES[1], "", "")])
        self.assertEqual(kit(es["lvww"]), [(GUIDES[2], "", ""), (GUIDES[0], "evpage.res.in_english", "en"), (GUIDES[1], "evpage.res.in_english", "en")])
        # the Grapevine Meeting's own page: "What happens at the meeting", not its own name under its own deck
        self.assertEqual(res(en[self.A_GVM0], "gvm")["labelKey"], "evpage.res.gvm_more")
        # our committee: its name in the page's language, "the" before it; in the Details too
        for page, name in ((en["info"], "Test Committee"), (es["info"], "Comité de Prueba")):
            with self.subTest(organizer=name):
                self.assertEqual((page["lede"]["org"], page["lede"]["orgKey"]), (name, "evpage.lede.org_ours"))
                self.assertEqual([f["v"] for f in page["facts"] if f["k"] == "organizer"], [name])
        # the Area (round 37's fixer): its own name — with its article in Spanish, "Organiza: el Área 65 …"
        self.assertEqual((es["acm"]["lede"]["orgKey"], en["acm"]["lede"]["orgKey"]), ("evpage.lede.org_area", "evpage.lede.org_area"))
        # (round 54) another group's name takes "the" in an English sentence; once it is over: "It was organized by …"
        self.assertEqual((en["lvww"]["lede"]["org"], en["lvww"]["lede"]["orgKey"]), ("the District 99 La Viña Committee", "evpage.lede.org"))
        self.assertEqual((en["wwp1"]["lede"]["key"], en["wwp1"]["lede"]["orgKey"]), ("evpage.lede.was", "evpage.lede.org_ours_past"))
        # (round 55) an event named after its organizer: the sentence does not say that name twice; Details names it
        for page in (en["round-up"], es["round-up"]):
            self.assertEqual((page["lede"]["title"], page["lede"]["org"]), ("7th Annual Test Round-Up", ""))
            self.assertEqual([f["v"] for f in page["facts"] if f["k"] == "organizer"], ["Test Round-Up"])
        # the lede: ONE sentence on what it is — its title, never its day or its place
        for a in ("ww", "rng", "asm", "ev-gv-calendar-seta"):
            self.assertEqual(sorted(en[a]["lede"]), ["cal", "held", "key", "next", "nextTime", "org", "orgKey", "title"], a)
        self.assertEqual((en["ww"]["lede"]["key"], en["ww"]["lede"]["title"]), ("evpage.lede.is", "Test Writing Workshop — Plano"))
        self.assertEqual(en[self.A_LVW]["lede"]["title"], "La Viña Monthly Virtual Workshop", "without \"(in Spanish)\": said once")
        # (round 54's review) … ONCE, and not zero times: the words taken out of the title are said by the sentence
        # after it, in both directions — "It is held in Spanish." on the English page of La Viña's workshop, "Es en
        # inglés." on the Spanish page of the Grapevine Meeting, whose English title names no language (none guessed)
        self.assertEqual((en[self.A_LVW]["lede"]["held"], en[self.A_MOVED]["lede"]["held"]), ("evpage.lede.es", "evpage.lede.es"))
        self.assertEqual((es[self.A_GVM0]["lede"]["title"], es[self.A_GVM0]["lede"]["held"], en[self.A_GVM0]["lede"]["held"]),
                         ("Reunión de Grapevine", "evpage.lede.en", ""))
        self.assertEqual((es[self.A_LVW]["lede"]["held"], es[self.A_OVER]["lede"]["held"]), ("evpage.lede.es", "evpage.lede.en"))
        hubs_es = self.got()["hubs_es"]
        self.assertEqual((g["hubs"]["lv-monthly-workshop"]["lede"]["held"], hubs_es["grapevine-meeting"]["lede"]["held"],
                          g["hubs"]["grapevine-meeting"]["lede"]["held"], g["hubs"]["citywide-dallas"]["lede"]["held"]),
                         ("evpage.lede.es", "evpage.lede.en", "", ""))
        # a series' page: what it is, then its language, then its next date — "Next: …", the sentence's last words
        hub_lede = g["hubs"]["lv-monthly-workshop"]["lede"]
        self.assertEqual((hub_lede["key"], hub_lede["title"], hub_lede["org"], hub_lede["cal"]), ("evpage.lede.is", "La Viña Monthly Virtual Workshop", "", ""))
        self.assertTrue(hub_lede["next"].startswith("Thursday, January "), hub_lede["next"])
        self.assertEqual((en["ww"]["lede"]["next"], en["ww"]["lede"]["nextTime"]), ("", ""), "an event's page names no next date")
        # (round 54's second review) … and the model says which of those words are the date's TIME — the sentence's
        # last ones —, so that the page keeps them, their zone and the full stop on one line on a phone ("7:00 – 8:00"
        # | "PM CST." until then) without guessing where a time starts
        self.assertEqual((hub_lede["nextTime"], hubs_es["lv-monthly-workshop"]["lede"]["nextTime"]), ("2:00 – 3:00 PM CST", "2:00–3:00 p. m. CST"))
        for hubs_ in (g["hubs"], hubs_es):
            for key, hub in hubs_.items():
                with self.subTest(next_time=key):
                    words_, time_ = hub["lede"]["next"], hub["lede"]["nextTime"]
                    self.assertRegex(time_, r"^\d{1,2}:\d{2}.*\b(?:[AP]M|[ap]\. m\.) C[SD]T$", "a date of one day with its hours")
                    self.assertTrue(words_.endswith(", " + time_), (words_, time_))
        for lang_ in ("en", "es"):
            self.assertEqual({p["lede"]["nextTime"] for p in g[lang_].values()}, {""}, "an event's page: none")
        strings = json.loads((ROOT / "src" / "_i18n" / "evpage.json").read_text(encoding="utf-8"))
        self.assertEqual(strings["evpage.lede.next"], {"en": "Next: {next}.", "es": "Próxima fecha: {next}."})
        self.assertEqual((strings["evpage.lede.en"], strings["evpage.lede.en_past"]),
                         ({"en": "It is held in English.", "es": "Es en inglés."}, {"en": "It was held in English.", "es": "Fue en inglés."}))
        self.assertNotIn("evpage.lede.series", strings)
        # its language: only when the data says Spanish (never "held in English" guessed)
        self.assertEqual((es["ww"]["lede"]["held"], es["acm"]["lede"]["held"], en["ww"]["lede"]["held"]), ("", "", ""))
        self.assertEqual((es["ig"]["lede"]["held"], en["rec"]["lede"]["held"]), ("evpage.lede.es", "evpage.lede.es"))
        # (round 54's review) a date of a series that goes on, once it is over: what the series IS stays in the present
        # tense — its banner says that THIS date took place ("GV/LV booth … was our literature table" read as if the
        # booth had ended); an event of no series that is over is in the past
        over_ = en[self.A_OVER]["lede"]
        self.assertEqual((over_["key"], over_["orgKey"]), ("evpage.lede.is", "evpage.lede.org_ours"))
        self.assertEqual(es[self.A_OVER]["lede"]["key"], "evpage.lede.is")
        # (round 39, N4-9) the Details' "Language" too: only what the data says (La Viña's: Spanish; a title that says
        # "(in Spanish)"; a Grapevine event of ours: English) — none for the GV/LV booth (both languages), an ACM, a town
        # hall, a picnic, our writing workshop that says nothing, nor (round 54) a bare listing of Grapevine's calendar
        lang_of = lambda page: [f["vKey"] for f in page["facts"] if f["k"] == "language"]  # noqa: E731
        for name, page in (("en", en), ("es", es)):
            with self.subTest(language_fact=name):
                self.assertEqual({a: lang_of(page[a]) for a in ("rec", "ig", self.A_LVW, self.A_GVM0, "svc", "ev-lv-calendar-zona", "acm",
                                                               "th", "pic", "ww", CW_DATES[1], "ev-gv-calendar-seta")},
                                 {"rec": ["evpage.lang_es"], "ig": ["evpage.lang_es"], self.A_LVW: ["evpage.lang_es"],
                                  self.A_GVM0: ["evpage.lang_en"], "svc": ["evpage.lang_en"], "ev-lv-calendar-zona": ["evpage.lang_es"],
                                  "acm": [], "th": [], "pic": [], "ww": [], CW_DATES[1]: [], "ev-gv-calendar-seta": []})
        # over several days, given as DAYS (an assembly: every such event of the lists), ONE way of writing them: its
        # days of the week under its title (the title has the dates), both in its Details and in its share text, its
        # dates on its small card on another event's page
        when = lambda page: next(f["v"] for f in page["facts"] if f["k"] == "when")  # noqa: E731
        # (the Spanish line under its title too: until round 54's second review it was read on another event's page,
        # and that check went with it — the third review put it back)
        self.assertEqual((en["asm"]["hero"], es["asm"]["hero"], when(es["asm"])),
                         ("Friday – Sunday", "Viernes a domingo", "Viernes a domingo, 20–22 de marzo de 2099"))
        self.assertEqual((when(en["asm"]), en["asm"]["when"], es["asm"]["when"]),
                         ("Friday – Sunday, March 20 – 22, 2099", "Friday – Sunday, March 20 – 22, 2099", "Viernes a domingo, 20–22 de marzo de 2099"))
        self.assertEqual((en["info"]["moreWhen"]["/events/asm/"], es["info"]["moreWhen"]["/es/events/asm/"]),
                         ("March 20 – 22, 2099", "20–22 de marzo de 2099"))
        # (round 54's second review) …and one over several days WITH clock times (Thursday 6 PM to Saturday noon: a file
        # whose `start:` and `end:` are times on different days, a calendar's listing with its hours) keeps its
        # times in all four places — the hero's line, the Details' "When", the share text and its small card: the whole
        # range, as its card on /events/ writes it. The days of the week alone ("Thursday – Saturday") left its own
        # page without its hours.
        timed = {"en": "Thu, Feb 5, 6:00 PM CST – Sat, Feb 7, 12:00 PM CST", "es": "Jue, 5 de feb, 6:00 p. m. CST – sáb, 7 de feb, 12:00 p. m. CST"}
        for lang_, pages_ in (("en", en), ("es", es)):
            with self.subTest(several_days_with_times=lang_):
                rng = pages_["rng"]
                self.assertEqual((rng["hero"], when(rng), rng["when"]), (timed[lang_],) * 3)
                self.assertEqual(pages_["rec"]["moreWhen"][("/es" if lang_ == "es" else "") + "/events/rng/"], timed[lang_])
        # no kind over its title, and no "What", for an event the rules cannot place and for a magazine's listing ("Event")
        for a in ("pic", "rng", "ev-lv-calendar-zona", "ev-gv-calendar-seta"):
            with self.subTest(no_kind=a):
                self.assertEqual((en[a]["eyebrow"], [f for f in en[a]["facts"] if f["k"] == "what"]), ("", []))
        self.assertEqual((en["ww"]["eyebrow"], en["ww"]["facts"][0]), ("evkind.writing-workshop.label", {"k": "what", "vKey": "evkind.writing-workshop.label"}))
        # a tentative event's banner says WHAT is open, as far as the data knows: its place, its times, both — else the
        # general sentence; nothing once nothing is open
        self.assertEqual({a: en[a]["banners"]["tentative"] for a in ("tbc-place", "tbc-times", "tbc-both", "tbc-plain", "acm")},
                         {"tbc-place": "evpage.status.tbc_place", "tbc-times": "evpage.status.tbc_times", "tbc-both": "evpage.status.tbc_both",
                          "tbc-plain": "committee.events.tentative_help", "acm": ""})
        # (round 54's second review) …and the two sentences about its times stay true when SOME hours are known (an
        # assembly whose first day has its hours: "The times have not been announced yet" was false beside them): the
        # FULL schedule is what is open. The words themselves — the keys' names alone would let the old ones back.
        self.assertEqual((strings["evpage.status.tbc_times"], strings["evpage.status.tbc_both"]), (
            {"en": "The full schedule has not been announced yet. Check again closer to the day.",
             "es": "El horario completo todavía no se ha anunciado. Vuelve a revisar unos días antes."},
            {"en": "The place and the full schedule have not been announced yet. Check again closer to the day.",
             "es": "El lugar y el horario completo todavía no se han anunciado. Vuelve a revisar unos días antes."}))
        # (the same review) the booth display's row in Spanish: a screen FOR the table ("Pantalla de la mesa" read as
        # the table's own screen)
        self.assertEqual(strings["evpage.res.booth"], {"en": "Booth display", "es": "Pantalla para la mesa"})
        # an event that is over: the day it took place and the way on (round 54's review), in this order —
        # the next one of its kind, by its title;
        self.assertEqual(en["wwp1"]["banners"]["past"], {"key": "evpage.status.took", "day": "Saturday, December 6, 2098",
                                                         "next": {"href": "/events/ww/", "title": "Test Writing Workshop — Plano"},
                                                         "lone": False, "all": "/events/"})
        self.assertEqual(es["wwp1"]["banners"]["past"]["day"], "sábado, 6 de diciembre de 2098")
        # a date of a series that goes on: the series' NEXT date, by its day (every date shares the title), to that
        # date's page — until then the whole list, its own next date two cards below;
        nxt = gvm[0]
        self.assertEqual(en[self.A_OVER]["banners"]["past"]["next"], {"href": f"/events/{self.A_GVM0}/", "title": f"Wednesday, February {nxt.day}, 2099"})
        self.assertEqual(es[self.A_OVER]["banners"]["past"]["next"], {"href": f"/es/events/{self.A_GVM0}/", "title": f"miércoles, {nxt.day} de febrero de 2099"})
        # a kind with none to come: what is coming up — and, a workshop's: "No other workshop of this kind …" (lone)
        self.assertEqual((en["acmp1"]["banners"]["past"]["next"]["href"], en["acmp1"]["banners"]["past"]["lone"]), ("/events/acm/", False))
        self.assertEqual((en["docp"]["banners"]["past"]["next"], en["docp"]["banners"]["past"]["lone"], en["docp"]["banners"]["past"]["all"]), (None, False, "/events/"))
        self.assertEqual(strings["evpage.status.no_other_workshop"]["en"], "No other workshop of this kind is on the calendar yet.")
        self.assertEqual(strings["evpage.status.no_other_workshop"]["es"], "Todavía no hay otro taller de este tipo en el calendario.")
        self.assertIsNone(en["ww"]["banners"]["past"])

    def test_details(self):
        """Details — the ONE complete block: its rows by kind, each only when the data has it; how to join only while
        the event is to come; once it is over when, where, language, organizer and its series only."""
        g = self.got()
        en, es = g["en"], g["es"]
        keys = lambda page: [f["k"] for f in page["facts"]]  # noqa: E731
        fact = lambda page, k: next(f for f in page["facts"] if f["k"] == k)  # noqa: E731
        want = {
            # our own workshop at a place: its district (a file's `district:`), its cost as written, who to write to
            "ww": ["what", "when", "where", "district", "cost", "who", "organizer", "contact"],
            "info": ["what", "when", "where", "cost", "who", "organizer", "contact"],
            # another group's: no cost of ours, no address of ours
            "lvww": ["what", "when", "where", "language", "who", "organizer"],
            # held online only / at a place and online: how to join
            "ww-online": ["what", "when", "where", "join", "cost", "who", "organizer", "contact"],
            "hyb": ["what", "when", "where", "join", "cost", "who", "organizer", "contact"],
            # (round 54's review: no "Questions" row with the very address its "Ask by e-mail for the link" row shows)
            "svc": ["what", "when", "where", "join", "language", "organizer"],
            # the Area's; a magazine's bare listing (no kind, no organizer guessed); an event the rules cannot place
            "gsr": ["what", "when", "where", "who", "organizer"], "acm": ["what", "when", "where", "organizer"],
            "tbc-place": ["what", "when", "where", "organizer"],
            "ev-gv-calendar-seta": ["when", "where"], "ev-lv-calendar-zona": ["when", "language"],
            "pic": ["when", "where", "cost", "organizer", "contact"],
            # a series' date: "Part of" last
            self.A_GVM0: ["what", "when", "where", "join", "language", "cost", "organizer", "contact", "series"],
            CW_DATES[1]: ["what", "when", "where", "cost", "organizer", "contact", "series"],
            # once it is over
            "wwp1": ["when", "where", "organizer"], "acmp1": ["when", "where", "organizer"],
            self.A_OVER: ["when", "where", "language", "organizer", "series"],
        }
        for anchor, rows_ in want.items():
            with self.subTest(anchor=anchor):
                self.assertEqual(keys(en[anchor]), rows_)
                self.assertEqual(keys(es[anchor]), rows_)
        # where: the venue with a map (an event to come at a real address), "To be announced", or the platform alone
        self.assertEqual((fact(en["ww"], "where")["v"], fact(en["ww"], "where")["map"]),
                         ("Hall Dos, 2 Elm St, Plano, TX 75074", "https://www.google.com/maps/search/?api=1&query=Hall%20Dos%2C%202%20Elm%20St%2C%20Plano%2C%20TX%2075074"))
        self.assertEqual(fact(en["tbc-place"], "where"), {"k": "where", "vKey": "evpage.where_tba"})
        self.assertEqual(fact(en["ww-online"], "where"), {"k": "where", "v": "", "vOnline": "Zoom", "map": ""})
        self.assertEqual((fact(en["wwp1"], "where")["map"], en["wwp1"]["directions"]), ("", ""), "over: no map")
        # the hero's Directions: a real street address — not a place to be announced, not an event held online
        self.assertEqual(en["ww"]["directions"], fact(en["ww"], "where")["map"])
        self.assertEqual((en["tbc-place"]["directions"], en["ww-online"]["directions"]), ("", ""))
        self.assertEqual((fact(en["ww"], "district")["v"], fact(en["ww"], "cost")), ("87", {"k": "cost", "v": "$10 at the door"}))
        self.assertEqual(fact(en["info"], "cost"), {"k": "cost", "vKey": "evpage.free"})
        self.assertEqual(fact(en["ww"], "contact"), {"k": "contact", "v": "committee@example.org", "mail": True})
        # (the event's own contact — an event whose link is shared on request: the address its "Ask …" row writes to and
        # shows as words, once; any other event's contact is its "Questions" row: La Viña's workshop)
        self.assertEqual(fact(en["svc"], "join")["ask"]["mail"], "chairs@example.org")
        self.assertEqual(fact(es["svc"], "join")["ask"]["mail"], "chairs@example.org")
        # how to join: the link, the meeting ID and the passcode (a field of its file) — the platform only when "Where"
        # is a place; or "Ask by e-mail for the Zoom link"
        # (`on`: the platform's name for the button's words — "Join on Zoom", the hero's own)
        self.assertEqual(fact(en["ww-online"], "join"), {"k": "join", "platform": "", "on": "Zoom", "href": "https://us02web.zoom.us/j/7770",
                                                         "id": "777 777 7777", "idKey": "committee.meeting.id", "passcode": "zz77", "ask": None})
        self.assertEqual((fact(en["hyb"], "join")["on"], fact(en[self.A_GVM0], "join")["on"], fact(en["svc"], "join")["on"]), ("Zoom", "Google Meet", "Zoom"))
        self.assertEqual((fact(en["hyb"], "join")["platform"], fact(en["hyb"], "where")["v"], fact(en["hyb"], "where")["vOnline"]),
                         ("Zoom", "Grupo Uno, 100 Main St, Tyler, TX 75702", ""))
        ask = fact(en["svc"], "join")
        self.assertEqual((ask["href"], ask["id"], ask["ask"]["label"]), ("", "", "Ask by e-mail for the Zoom link"))
        self.assertEqual(sorted(ask["ask"]), ["href", "label", "mail"])
        self.assertTrue(ask["ask"]["href"].startswith("mailto:chairs@example.org?subject="))
        self.assertEqual(fact(en[self.A_GVM0], "join")["idKey"], "committee.meeting.code", "Google Meet: a code")
        # organized by: our committee → About; the Area → its own site, outside
        self.assertEqual((fact(en["info"], "organizer")["href"], fact(es["info"], "organizer")["href"], fact(en["info"], "organizer")["ext"]),
                         ("/about/", "/es/about/", False))
        self.assertEqual((fact(en["acm"], "organizer")["href"], fact(en["acm"], "organizer")["ext"]), ("https://area.example.org", True))
        # (round 54's review) once it is over its label is in the past too ("Organizó" under "Organizó: …"; the English
        # "Organized by" reads both ways) — a row's own label, only then. (round 54's second review) …and only where
        # the lede is in the past too: a date of a series that goes on (A_OVER) keeps the present label, as its lede
        # keeps "Organiza: …" — the Spanish page said who organizes it in two tenses on one screen
        self.assertEqual({a: fact(en[a], "organizer").get("labelKey") for a in ("wwp1", "acmp1", self.A_OVER, "ww", "acm", self.A_GVM0)},
                         {"wwp1": "evpage.facts.organizer_past", "acmp1": "evpage.facts.organizer_past", self.A_OVER: None,
                          "ww": None, "acm": None, self.A_GVM0: None})
        for lang_ in ("en", "es"):
            # the label and the lede agree on every page that is over, in both languages
            for a, p in g[lang_].items():
                org = next((f for f in p["facts"] if f["k"] == "organizer"), None)
                if p["past"] and org and p["lede"]["org"]:
                    self.assertEqual(org.get("labelKey") == "evpage.facts.organizer_past", p["lede"]["orgKey"].endswith("_past"), f"{lang_}:{a}")
        words = json.loads((ROOT / "src" / "_i18n" / "evpage.json").read_text(encoding="utf-8"))
        self.assertEqual((words["evpage.facts.organizer"]["es"], words["evpage.facts.organizer_past"]), ("Organiza", {"en": "Organized by", "es": "Organizó"}))
        self.assertEqual(words["evpage.facts.join"], {"en": "Join online", "es": "Cómo entrar"})
        # (round 54's second review) "Who can come" is the committee's sentence about ITS events ("All AA members of NETA
        # 65 — GSRs and DCMs above all."): never on a bare listing of a magazine's calendar, whose kind is only its
        # title's — another Area's orientation, someone's writing workshop —, in either language; ours keep it
        odd = self.got_odd()
        for lang_ in ("en", "es"):
            with self.subTest(who_can_come=lang_):
                who = {a: [f["vKey"] for f in p["facts"] if f["k"] == "who"] for a, p in odd[lang_].items()}
                self.assertEqual((odd[lang_]["ev-gv-calendar-seta-orient"]["kind"], odd[lang_]["ev-gv-calendar-gv-ww"]["kind"]),
                                 ("gsr-dcm-orientation", "writing-workshop"), "their titles' kinds")
                self.assertEqual((who["ev-gv-calendar-seta-orient"], who["ev-gv-calendar-gv-ww"]), ([], []))
                self.assertEqual((who["our-orient"], who["our-ww"]), (["evkind.gsr-dcm-orientation.who"], ["evkind.writing-workshop.who"]))
                self.assertEqual(keys(odd[lang_]["ev-gv-calendar-seta-orient"]), ["what", "when", "where"])
            # (round 54's third review) …nor the row "Our Area's website" among its "Useful links" — its kind's own row
            # (a GSR/DCM orientation's) or the fallback of a kind's "official page" (an assembly's): the Area whose
            # event a bare listing is, is not ours. The kind's guides stay; an event of ours keeps the row where no
            # link of the page gives the Area's site already (the long assembly: test_the_kinds)
            with self.subTest(our_areas_website=lang_):
                seta, asm = odd[lang_]["ev-gv-calendar-seta-orient"], odd[lang_]["ev-gv-calendar-seta-assembly"]
                self.assertEqual((seta["rows"], asm["kind"], asm["rows"]), (["role", "gvr"], "assembly", []))
                for page in (seta, asm):
                    self.assertNotIn(KSITE["area_website"].rstrip("/"), [h.rstrip("/") for h in page["hrefs"] if h])
                self.assertEqual(odd[lang_]["our-orient"]["rows"], ["bingo", "role", "gvr"])
        # "Part of": its series' page, its rule and all its dates — a date the host moved says the day it stands in for
        part = fact(en[self.A_GVM0], "series")
        self.assertEqual((part["v"], part["href"], part["all"], part["moved"]),
                         ("Grapevine Meeting", "/events/series/grapevine-meeting/", "/events/series/grapevine-meeting/#evp-all-dates", ""))
        self.assertTrue(part["rule"].startswith("Every first Wednesday of the month"), part["rule"])
        moved = fact(en[self.A_MOVED], "series")
        self.assertEqual((moved["moved"], moved["rule"], moved["href"]), ("Thursday, February 26", "", "/events/series/lv-monthly-workshop/"))
        self.assertEqual(fact(es[self.A_MOVED], "series")["moved"], "jueves, 26 de febrero")
        self.assertEqual(fact(en[self.A_LVW], "series")["moved"], "")

    def test_outside_pages(self):
        """An event's outside pages, each named for what it IS — never "Organizer's page" for a page that is not the
        organizer's, never its own flyer or a meeting's room. Once it is over (round 54's review): none for the
        committee's own workshops; an event the committee does not organize keeps its information page, labelled as
        before its day — never a sign-up form."""
        en = self.got()["en"]
        links = lambda a: [(x["key"], x["href"], x["host"], x["main"]) for x in en[a]["links"]]  # noqa: E731
        self.assertEqual(links("ev-gv-calendar-seta"),
                         [("evpage.link.event_site", "https://convention.example.org/2099", "convention.example.org", True),
                          ("evpage.link.listing_gv", "https://www.aagrapevine.org/events/test-convention", "aagrapevine.org", False)])
        self.assertEqual(links("ev-lv-calendar-zona"),
                         [("evpage.link.listing_lv", "https://www.aalavina.org/get-involved/events/2099-03-07/zona-norte", "aalavina.org", True)])
        self.assertEqual(links("acm-page"), [("evpage.link.on_host", "https://area.example.org/events/fall-acm/", "area.example.org", True)])
        self.assertEqual(links("acm-home"), [("evpage.link.website", "https://area.example.org/", "area.example.org", True)])
        # a file on Google Drive / Docs that its `url:` gives — a sign-up form —: offered, as /events/' card offers it
        self.assertEqual(links("doc"), [("evpage.link.gfile", FORM, "docs.google.com", True)])
        # its own flyer under another address of the same Drive file: the page shows it large — no button too
        self.assertEqual((links("own-flyer"), en["own-flyer"]["rows"]), ([], []))
        for a in ("th-room", "ww", "acm", "wwp1", "acmp1"):
            with self.subTest(none=a):
                self.assertEqual(links(a), [])
        # once it is over: a workshop of ours links its page on the Area's site no more (its calendar entry there); an
        # ACM keeps its own, named as before its day; a Google Form to sign up by is gone with the day
        self.assertEqual(links("wwp3"), [])
        self.assertEqual(links("acmp2"), [("evpage.link.on_host", "https://area.example.org/events/summer-acm/", "area.example.org", True)])
        self.assertEqual((links("docp"), links("doc")), ([], [("evpage.link.gfile", FORM, "docs.google.com", True)]))
        es = self.got()["es"]
        self.assertEqual([x["href"] for x in es["acmp2"]["links"]], ["https://area.example.org/events/summer-acm/"])
        # (round 54's second review) … "the committee's own workshops" is not "every event titled as a workshop": a
        # bare listing of a magazine's calendar keeps its listing once over WHATEVER its title — La Viña's listing of
        # a "Taller de Escritura" has a workshop's kind and is someone else's event (it lost its link with its day,
        # and its page and its small card then said "Time not announced yet" about a day that was over)
        odd = self.got_odd()
        olinks = lambda lang_, a: [(x["key"], x["href"]) for x in odd[lang_][a]["links"]]  # noqa: E731
        owhen = lambda p: next(f["v"] for f in p["facts"] if f["k"] == "when")  # noqa: E731
        taller = "https://www.aalavina.org/get-involved/events/2098-11-14/taller-de-escritura"
        for lang_, pre, see, never in (("en", "", "Time not listed — see La Viña's calendar listing", "Time not announced yet"),
                                       ("es", "/es", "Hora no indicada — consulta el anuncio en el calendario de La Viña", "Hora aún no anunciada")):
            with self.subTest(a_listing_titled_as_a_workshop=lang_):
                page = odd[lang_]["ev-lv-calendar-lv-taller"]
                self.assertEqual((page["kind"], page["past"]), ("writing-workshop", True))
                self.assertEqual(olinks(lang_, "ev-lv-calendar-lv-taller"), [("evpage.link.listing_lv", taller)])
                self.assertTrue(owhen(page).endswith(" · " + see) and page["hero"].endswith(" · " + see), (owhen(page), page["hero"]))
                # … on its small card on another workshop's page too ("Similar events")
                card = odd[lang_]["our-ww"]["moreWhen"][f"{pre}/events/ev-lv-calendar-lv-taller/"]
                self.assertTrue(card.endswith(" · " + see), card)
                for p in odd[lang_].values():
                    self.assertNotIn(never, " ".join([p["hero"], owhen(p), *p["moreWhen"].values()]))
                # the control — a past listing of no kind of ours — and the rule's own case — the committee's workshop
                self.assertEqual([k for k, _ in olinks(lang_, "ev-gv-calendar-gv-roundup")], ["evpage.link.event_site", "evpage.link.listing_gv"])
                self.assertEqual((odd[lang_]["own-ww"]["kind"], olinks(lang_, "own-ww")), ("writing-workshop", []))
        # (round 54's second review) An event's OWN outside page may be http:// (the sync asks https of `organizer_url:`
        # only; until round 54 the page showed its button for any outside link — an http `url:` was dropped without a
        # word); the website a magazine's listing names stays https only
        self.assertEqual(olinks("en", "http-url"), [("evpage.link.on_host", "http://oldgroup.example.org/anniversary")])
        self.assertEqual(olinks("es", "http-url"), olinks("en", "http-url"))
        self.assertEqual(olinks("en", "https-url"), [("evpage.link.on_host", "https://oldgroup.example.org/birthday")])
        self.assertEqual(olinks("en", "ev-gv-calendar-http-site"), [("evpage.link.listing_gv", "https://www.aagrapevine.org/events/test-convention-2")])
        # … and nothing of a page that is over is a way to join, to register or to add it to a calendar
        for lang in ("en", "es"):
            for a, p in self.got()[lang].items():
                if p["past"]:
                    self.assertEqual([f for f in p["facts"] if f["k"] in ("join", "contact", "cost", "who")], [], a)
                    self.assertFalse([x for x in p["links"] if re.search(r"zoom\.us|meet\.google|docs\.google|drive\.google|forms", x["href"])], a)
                    self.assertEqual((p["directions"], p["bingo"]), ("", ""), a)
        strings = json.loads((ROOT / "src" / "_i18n" / "evpage.json").read_text(encoding="utf-8"))
        for key in ("event_site", "listing_gv", "listing_lv", "on_host", "website", "gfile"):
            self.assertTrue(strings[f"evpage.link.{key}"]["en"] and strings[f"evpage.link.{key}"]["es"], key)
        # (round 54's review) A day a calendar gives without its time: the page's sentence names what the page really
        # offers — the event's own website when the listing names one, else that magazine's listing — in the Details'
        # "When" and in the hero's line; never "the organizer's page", a name no button of the page carries any more
        when = lambda p: next(f["v"] for f in p["facts"] if f["k"] == "when")  # noqa: E731
        for lang, site_, lv_, old in (
                ("en", "Time not listed — see the event website", "Time not listed — see La Viña's calendar listing", "organizer's page"),
                ("es", "Hora no indicada — consulta el sitio del evento", "Hora no indicada — consulta el anuncio en el calendario de La Viña",
                 "página del organizador")):
            page = self.got()[lang]
            with self.subTest(time_not_listed=lang):
                self.assertTrue(when(page["ev-gv-calendar-seta"]).endswith(" · " + site_), when(page["ev-gv-calendar-seta"]))
                self.assertTrue(when(page["ev-lv-calendar-zona"]).endswith(" · " + lv_), when(page["ev-lv-calendar-zona"]))
                self.assertTrue(page["ev-lv-calendar-zona"]["hero"].endswith(" · " + lv_), page["ev-lv-calendar-zona"]["hero"])
                for a, p in page.items():
                    self.assertNotIn(old, p["hero"] + " " + when(p), a)

    def test_more_events(self):
        """ "More events" — ONE list: the next of its kind first, then the events nearest to ITS day."""
        g = self.got()
        en = g["en"]
        hrefs = lambda a: [x[0] for x in en[a]["more"]]  # noqa: E731
        # a workshop still to come: the next writing workshop (tagged), then the two events nearest to its own day —
        # one-off events among them (the first rework listed the monthly series' dates alone), in date order
        self.assertEqual(en["ww"]["more"], [["/events/lvww/", "next", False], ["/events/ig/", "", False], ["/events/pic/", "", False]])
        # an event the rules cannot place: no "next of its kind" ("Next event" said nothing) — the three nearest
        self.assertEqual(en["pic"]["more"], [["/events/th/", "", False], ["/events/ig/", "", False], ["/events/ww/", "", False]])
        # the next of its kind is AFTER the page's own event (round 50), never an earlier one
        self.assertEqual((en["acm"]["more"][0], en["acm-home"]["more"][0]), (["/events/acm-home/", "next", False], ["/events/acm-ours/", "next", False]))
        # none of its kind after it: no card tagged — and only what is within a month of its own day (the Grapevine
        # Meeting's December date), never the nearest events of another season
        self.assertEqual(en["tbc-place"]["more"], [[f"/events/{self.A_FAR}/", "", False]])
        self.assertEqual(en[self.A_FAR]["more"], [["/events/tbc-plain/", "", False], ["/events/tbc-place/", "", False]],
                         "before and after its day, in date order")
        # once it is over — a kind with no "Similar events": the next of its kind, then past ones like it with their
        # flyers as thumbnails; a workshop: the next one alone (its past ones are its "Similar events")
        self.assertEqual(en["acmp2"]["more"], [["/events/acm/", "next", False], ["/events/acmp1/", "past", True]])
        self.assertEqual(en["acmp1"]["more"], [["/events/acm/", "next", False], ["/events/acmp2/", "past", False]])
        self.assertEqual(en["wwp1"]["more"], [["/events/ww/", "next", False]])
        # … and with none of either, what is coming up: the lists' next three
        self.assertEqual([x[1] for x in en[self.A_OVER]["more"]], ["", "", ""])
        for lang in ("en", "es"):
            for anchor, p in g[lang].items():
                with self.subTest(page=f"{lang}:{anchor}"):
                    more = [x[0] for x in p["more"]]
                    self.assertLessEqual(len(more), 4)
                    self.assertLessEqual(len(more), 3 if not p["past"] else 4)
                    self.assertEqual(len(more), len(set(more)), "no event twice")
                    self.assertNotIn(f"{'/es' if lang == 'es' else ''}/events/{anchor}/", more, "never itself")
                    self.assertLessEqual([x[1] for x in p["more"]].count("next"), 1)
                    if "next" in [x[1] for x in p["more"]]:
                        self.assertEqual(p["more"][0][1], "next", "first")
                    self.assertTrue(all(h.startswith("/es/events/") == (lang == "es") for h in more))
        # one date of another series at most: the Grapevine Meeting has two dates to come
        for anchor, p in en.items():
            self.assertLessEqual(len([h for h in hrefs(anchor) if "ev-recurring-grapevine-meeting-" in h]), 1, anchor)

    def test_a_tentative_events_small_card(self):
        """(round 54's review) The small card of a tentative event on another event's page: its badge "Details to be
        confirmed" carries WHAT is open (its tooltip, its words for who listens) — as the event's own banner, never the
        retired general sentence when the data knows better — and the open place is said ONCE: a card whose own line
        reads "Venue to be announced" has no badge for the place (none at all when the place is all that is open, the
        times alone when both are)."""
        g = self.got()
        seen = {}
        for lang, pre in (("en", ""), ("es", "/es")):
            for p in g[lang].values():
                for href, (key, tba) in p["moreOpen"].items():
                    if "/tbc-" in href:
                        seen[(lang, href.removeprefix(pre))] = (key, bool(tba))
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                self.assertEqual(seen[(lang, "/events/tbc-place/")], ("", True), "its line says the venue is to be announced: no badge")
                self.assertEqual(seen[(lang, "/events/tbc-both/")], ("evpage.status.tbc_times", True), "the place once: the badge for the times")
                self.assertEqual(seen[(lang, "/events/tbc-times/")], ("evpage.status.tbc_times", False))
                self.assertEqual(seen[(lang, "/events/tbc-plain/")], ("committee.events.tentative_help", False), "nothing known: the general words")
        # an event that is not tentative has none
        self.assertEqual({key for p in g["en"].values() for h, (key, _) in p["moreOpen"].items() if "/tbc-" not in h}, {""})
        # …and the template hands the badge those words (its tooltip and its hidden text: macros/ui.njk tentativeBadge)
        self.assertIn("{% if r.tentative %}<span class=\"mt-1.5 block\">{{ ui.tentativeBadge(lang, r.tentative) }}</span>{% endif %}",
                      (ROOT / "src" / "_includes" / "macros" / "event-page.njk").read_text(encoding="utf-8"))
        ui = (ROOT / "src" / "_includes" / "macros" / "ui.njk").read_text(encoding="utf-8")
        self.assertIn('{% macro tentativeBadge(lang, help="committee.events.tentative_help") %}', ui)
        self.assertIn('<span class="badge-tbc" title="{{ help | t(lang) }}">', ui)
        self.assertIn('<span class="sr-only">: {{ help | t(lang) }}</span>', ui)

    def test_similar_events(self):
        """A workshop's "Similar events" (the owner's list: "similar events, their flyers"), to come or over: past events
        of its kind as cards with their flyers' thumbnails, then the Drive flyers of OTHER similar events — nothing
        twice; never its own flyer, a cancelled event's, a date's of its own series, nor one of an event shown as a card."""
        g = self.got()
        en, es = g["en"], g["es"]
        ids = lambda p: [re.search(r"/d/([\w-]+)/", f["view"]).group(1) for f in p["similar"]["flyers"]]  # noqa: E731
        ww = en["ww"]["similar"]
        # the three newest writing workshops that are over, newest first, each with its flyer's thumbnail when it has one
        self.assertEqual([(h, tag, bool(thumb)) for h, tag, thumb in ww["events"]],
                         [("/events/wwp1/", "past", True), ("/events/wwp2/", "past", True), ("/events/wwp3/", "past", False)])
        self.assertIn(K_P1, ww["events"][0][2])
        # then the flyers of other similar events: the fourth past workshop's — named as its event is, with its day —
        # and a flyer of no event of the lists, by its Drive title (marked when its language is not the page's)
        self.assertEqual([(f["title"], f["when"], f["titleLang"]) for f in ww["flyers"]],
                         [("Old Writing Workshop — September", "Sat, Sep 6, 2098", ""),
                          ("Taller de Escritura de La Viña - Grupo Nueve", "", "es")])
        self.assertEqual(ids(en["ww"]), [K_P4, K_X1])
        for f in ww["flyers"]:
            self.assertTrue(f["view"].startswith("https://drive.google.com/file/d/") and f["preview"].endswith("/preview") and f["thumb"], f)
        self.assertEqual([f["titleLang"] for f in es["ww"]["similar"]["flyers"]], ["", ""], "a Spanish title on a Spanish page")
        self.assertEqual([h for h, _, _ in es["ww"]["similar"]["events"]], ["/es/events/wwp1/", "/es/events/wwp2/", "/es/events/wwp3/"])
        # another workshop's page: the first one's flyer is a similar event's there (an event still to come too)
        self.assertEqual(ids(en["lvww"]), [K_OWN, K_P4, K_X1])
        self.assertEqual([(f["title"], f["when"]) for f in en["lvww"]["similar"]["flyers"]][0], ("Test Writing Workshop — Plano", "Wed, Feb 25, 2099"))
        # a workshop that is over: the other past ones, and never the flyer of the next one — its "More events" card
        self.assertEqual([h for h, _, _ in en["wwp1"]["similar"]["events"]], ["/events/wwp2/", "/events/wwp3/", "/events/wwp4/"])
        self.assertEqual(ids(en["wwp1"]), [K_X1])
        self.assertEqual(ids(en["wwp4"]), [K_X1])
        # nothing twice, never its own, never a cancelled event's — on every page that has the section
        shown = {"ww": K_OWN, "wwp1": K_P1, "wwp2": K_P2, "wwp4": K_P4, self.A_TALKS[1]: K_TALK2}
        seen = 0
        for lang in ("en", "es"):
            for anchor, p in g[lang].items():
                if not p["similar"]:
                    continue
                seen += 1
                with self.subTest(page=f"{lang}:{anchor}"):
                    tiles = ids(p)
                    on_cards = [re.search(r"/d/([\w-]+)=", thumb).group(1) for _, _, thumb in p["similar"]["events"] if thumb]
                    self.assertEqual(len(tiles), len(set(tiles)))
                    self.assertFalse(set(tiles) & set(on_cards), "a flyer shown with its event's card is no tile too")
                    self.assertNotIn(K_OFF, tiles, "a cancelled event's flyer is off the site")
                    self.assertNotIn(K_ASM, tiles, "an assembly's flyer is no workshop's")
                    self.assertNotIn(shown.get(anchor, "-"), tiles, "never its own")
                    self.assertLessEqual(len(tiles), 4)
                    self.assertLessEqual(len(p["similar"]["events"]), 3)
                    self.assertEqual({tag for _, tag, _ in p["similar"]["events"]} - {"past"}, set())
                    self.assertFalse({h for h, _, _ in p["similar"]["events"]} & {x[0] for x in p["more"]}, "no event in both lists")
        self.assertGreater(seen, 10)
        # (round 54's review — the owner's list holds for EVERY workshop's page) A workshop kind with fewer past events
        # of its own than the section shows is topped up with past events of the OTHER workshop kinds — those of its
        # magazine first, each group newest first —, and its tiles are the flyers the workshop kinds' patterns find
        # together. A recording workshop alone among writing workshops (La Viña's: the past La Viña workshop first):
        self.assertEqual([(h, tag, bool(thumb)) for h, tag, thumb in en["rec"]["similar"]["events"]],
                         [("/events/wwp3/", "past", False), ("/events/wwp1/", "past", True), ("/events/wwp2/", "past", True)])
        self.assertEqual([h for h, _, _ in es["rec"]["similar"]["events"]], ["/es/events/wwp3/", "/es/events/wwp1/", "/es/events/wwp2/"])
        self.assertEqual(ids(en["rec"]), [K_OWN, K_TALK2, K_TALKM, K_INFO], "the newest four of every workshop kind's flyers — not a card's")
        # an information workshop and a GVR/RLV orientation of no magazine: the past workshops of no magazine first
        for a in ("info", "gvro"):
            with self.subTest(topped_up=a):
                self.assertEqual([h for h, _, _ in en[a]["similar"]["events"]], ["/events/wwp1/", "/events/wwp2/", "/events/wwp4/"])
                self.assertEqual(ids(en[a]), [K_OWN, K_TALK2, K_TALKM, K_INFO])
        # a kind with enough past events of its own takes none of another kind, and keeps its own pattern
        self.assertEqual({re.sub(r"\d", "", h) for a in ("ww", "lvww", "hyb", "wwp1") for h, _, _ in en[a]["similar"]["events"]}, {"/events/wwp/"})
        self.assertFalse({K_TALK2, K_TALKM, K_INFO} & set(ids(en["ww"]) + ids(en["lvww"]) + ids(en["wwp1"])))
        # a date of a monthly workshop: never a flyer of another date of its own series, nor what the series' own
        # flyer_match finds (until round 54 La Viña's workshop of one month was a "similar event" on every other
        # month's) — topped up or not
        # (K_OWN, the writing workshop's of February 25, is a similar event's flyer — but no tile where that workshop is
        # one of the page's "More events" cards: nothing twice)
        shows_ww = []
        for page in (en[self.A_TALKS[0]], en[self.A_TALKS[1]], g["hubs"]["typed-series"]):
            as_card = "/events/ww/" in [x[0] for x in page["more"]]
            shows_ww.append(as_card)
            self.assertEqual(ids(page), [K_INFO, K_X1] if as_card else [K_OWN, K_INFO, K_X1])
            self.assertEqual([h for h, _, _ in page["similar"]["events"]], ["/events/wwp1/", "/events/wwp2/", "/events/wwp4/"])
        self.assertEqual(sorted(set(shows_ww)), [False, True], "both cases looked at")
        # … which ARE similar events' on the page of another information workshop
        self.assertEqual((en["info"]["similar"]["flyers"][1]["title"], en["info"]["similar"]["flyers"][1]["when"]),
                         ("Test Monthly Talk", f"Sat, {self.TALK_DAYS[1]:%b} {self.TALK_DAYS[1].day}, 2099"))
        # (round 54's second review) … its day as a chip writes a date — the ONE short form with its year, on a series'
        # page, a date's page and under a flyer's tile ("Sáb, 26 de sept de 2026" under a tile was a third way in
        # Spanish): the past date of the series' page, with a capital
        es_tile = g["es"]["info"]["similar"]["flyers"][1]["when"]
        self.assertEqual(es_tile, f"Sáb, {self.TALK_DAYS[1].day} mar de 2099")
        self.assertNotRegex(es_tile, r"\d de [a-z]", "never \"7 de mar de 2099\"")
        # no section for a kind without a flyers' pattern — an ACM, the booth, the Grapevine Meeting, La Viña's own
        # monthly workshop (its other flyers are its own dates'), a listing — nor on their series' pages
        for a in ("acm", "acmp1", "gsr", "pic", CW_DATES[1], self.A_GVM0, self.A_LVW, self.A_MOVED, "ev-gv-calendar-seta"):
            with self.subTest(none=a):
                self.assertIsNone(en[a]["similar"])
        self.assertEqual([k for k, h in g["hubs"].items() if h["similar"]], ["typed-series"])

    def test_the_flyer_large_to_come_small_once_over(self):
        """(round 54's review — a privacy ruling) An event's flyer is large enough to read only while the event is to
        come (Google's picture of it, 1000px wide); once it is over it is SMALL again — its card's own 320px picture,
        `small` — and one tap opens the viewer. Several flyers print a meeting's ID with its passcode, or a member's
        first name and phone number, which the page's words never give."""
        g = self.got()
        for lang in ("en", "es"):
            page = g[lang]
            with self.subTest(lang=lang):
                self.assertEqual(page["ww"]["flyer"], {"view": _view(K_OWN), "preview": f"https://drive.google.com/file/d/{K_OWN}/preview", "small": False,
                                                       "thumb": f"https://lh3.googleusercontent.com/d/{K_OWN}=w1000"})
                self.assertEqual(page["wwp1"]["flyer"], {"view": _view(K_P1), "preview": f"https://drive.google.com/file/d/{K_P1}/preview", "small": True,
                                                         "thumb": f"https://lh3.googleusercontent.com/d/{K_P1}=w320"})
                self.assertEqual(page["acmp1"]["flyer"]["small"], True, "any kind, once it is over")
                # (round 54's second review) … and SMALL is Google's picture 320px wide whatever its record's own is: a
                # Drive flyer's event gives it 600px wide (four past pages drew that in the 120px tile — readable by a
                # pinch, which the ruling set out to end)
                self.assertEqual(page["acmp1"]["flyer"]["thumb"], f"https://lh3.googleusercontent.com/d/{K_ASM}=w320")
                self.assertIsNone(page["wwp3"]["flyer"])
                for a, p in page.items():
                    if p["flyer"]:
                        self.assertEqual(p["flyer"]["small"], p["past"], a)
                        self.assertEqual("=w1000" in p["flyer"]["thumb"], not p["past"], a)
                        self.assertRegex(p["flyer"]["thumb"], r"=w320$" if p["past"] else r"=w1000$", a)
        # a series' page shows its next date's flyer — a date to come: large
        self.assertFalse([k for k, h in g["hubs"].items() if h["flyer"] and h["flyer"].get("small")])

    def test_a_moved_date_is_new_only_while_it_is_to_come(self):
        """(round 54's review) A chip's "new date" marks a date the host moved that is still to come — never one that
        is over ("Nov 18, 2026 NEW DATE" beside the January date read as a date rescheduled, a month after it)."""
        en = self.got()["en"]
        moved = {a: [(c["label"], c["moved"], c["current"]) for c in p["chips"]] for a, p in en.items() if p["chips"]}
        # the February date the host moved (to come): marked on its own page and on its neighbours'
        self.assertEqual([m for label, m, cur in moved[self.A_MOVED] if cur], [True])
        self.assertIn(True, [m for label, m, cur in moved[self.A_LVW] if not cur], "the next date of January's page: the moved one")
        r = run_js(self, KINDS_JS, now="2099-03-01T18:00:00Z", data={
            "items": [series_date("lv-monthly-workshop", nth_weekday(2099, 3, 3, 4), "14:00", "15:00", "La Viña Monthly Virtual Workshop (in Spanish)",
                                  rule=LVW, host="lv", online_url="https://us06web.zoom.us/j/12345678901", platform="Zoom", online=True),
                      item("x", "La Viña Monthly Virtual Workshop (in Spanish)", at(self.LVW_MOVED, "14:00"), at(self.LVW_MOVED, "15:00"), past=True,
                           category="flyer", source="drive", ident="ev:flyer:lvflyerfeb7654", series_of="lv-monthly-workshop", host="lv",
                           online_url="https://us06web.zoom.us/j/12345678901", platform="Zoom", online=True)],
            "cancelled": [], "drive": [], "pdfs": [], "ann": [], "audio": {}, "now": "2099-03-01T18:00:00Z", "site": {**KSITE, "built": "2099-03-01T18:00:00Z"},
            "decks": [], "lessons": []})
        march = r["en"][f"ev-recurring-lv-monthly-workshop-{nth_weekday(2099, 3, 3, 4).isoformat()}"]
        self.assertEqual([(c["label"], c["moved"], c["current"]) for c in march["chips"]][:2],
                         [("Feb 18", False, False), (f"Mar {nth_weekday(2099, 3, 3, 4).day}", False, True)],
                         "the moved date, a month over: its chip without the mark")
        # … and on the page of that date itself, once over: its own chip unmarked, its banner the series' next date
        feb = r["en"][self.A_MOVED]
        self.assertEqual([(c["moved"], c["current"]) for c in feb["chips"]][0], (False, True))
        self.assertEqual(feb["banners"]["past"]["next"]["href"], f"/events/ev-recurring-lv-monthly-workshop-{nth_weekday(2099, 3, 3, 4).isoformat()}/")
        self.assertEqual((feb["lede"]["key"], feb["lede"]["held"]), ("evpage.lede.is", "evpage.lede.es"))

    def test_a_workshop_with_none_to_come(self):
        """(round 54's review) A workshop that is over, with no workshop of its kind on the calendar: its banner says
        so — "No other workshop of this kind is on the calendar yet." — before "See what is coming up" (`lone`); any
        other kind with none to come has the link alone."""
        day = date(2098, 12, 6)
        r = run_js(self, KINDS_JS, now=NOW, data={
            "items": [item("recp", "Old Recording Workshop — Tyler", at(day, "10:00"), at(day, "12:00"), past=True, tags=["workshop"], **TYLER),
                      item("thp", "Old Town Hall", at(day, "14:00"), at(day, "15:00"), past=True, tags=["neta65", "town-hall"],
                           url="https://area.example.org/events/town-hall/", **PLANO),
                      item("pic", "Test Picnic", at(date(2099, 2, 24), "10:00"), at(date(2099, 2, 24), "12:00"), **TYLER)],
            "cancelled": [], "drive": [], "pdfs": [], "ann": [], "audio": {}, "now": NOW, "site": KSITE, "decks": KDECKS, "lessons": KLESSONS})
        for lang, pre in (("en", ""), ("es", "/es")):
            with self.subTest(lang=lang):
                past = r[lang]["recp"]["banners"]["past"]
                self.assertEqual((past["next"], past["lone"], past["all"]), (None, True, f"{pre}/events/"))
                hall = r[lang]["thp"]["banners"]["past"]
                self.assertEqual((hall["next"], hall["lone"], hall["all"]), (None, False, f"{pre}/events/"))
                # (a town hall that is over keeps its page on the Area's site: the committee does not organize it)
                self.assertEqual([x["key"] for x in r[lang]["thp"]["links"]], ["evpage.link.on_host"])
                self.assertEqual(r[lang]["recp"]["lede"]["key"], "evpage.lede.was")

    def test_a_month_of_coming_soon_tiles_is_no_block(self):
        """(round 54's review) "The magazines in <month>" shows only when an issue of that month is OUT — a tile that
        is not "Coming soon". A rule on the data, whatever the event's kind and however far ahead its day. An issue's
        cover captured ahead of the issue (its record with a picture and a theme, no page of its own and no story yet)
        does not make it out: until then such a month showed a block of "Coming soon" alone."""
        day = date(2099, 3, 14)
        ahead = {"id": "gv:2099-03", "publication": "gv", "key": "2099-03", "label": "March 2099", "url": None,
                 "cover": "/assets/cache/articles/zz-mar-2099.webp", "theme": "A Theme Ahead"}
        story = {"id": "gv:story-9", "source": "grapevine", "kind": "article", "status": "ok", "title": "A Test Story", "lang": "en",
                 "url": "https://www.aagrapevine.org/magazine/2099/mar/a-test-story", "date": "2099-03-01", "category": "gv",
                 "extra": {"publication": "gv", "issue_key": "2099-03", "issue_url": ""}}

        def pages(articles):
            return run_js(self, KINDS_JS, now=NOW, data={
                "items": [item("pic", "Test Picnic", at(day, "10:00"), at(day, "12:00"), **TYLER),
                          item("asm", "Test Spring Assembly", "2099-03-20", "2099-03-22", tags=["neta65", "assembly"], **PLANO)],
                "cancelled": [], "drive": [], "pdfs": [], "ann": [], "audio": {}, "now": NOW, "site": KSITE, "decks": [], "lessons": [],
                "articles": articles})
        soon = pages({"items": [], "issues": [ahead]})
        out = pages({"items": [story], "issues": [ahead]})
        for lang in ("en", "es"):
            for a in ("pic", "asm"):
                with self.subTest(lang=lang, page=a):
                    self.assertIsNone(soon[lang][a]["month"], "its cover and its theme, and not out: no block of \"Coming soon\" alone")
                    self.assertEqual(out[lang][a]["month"], {"key": "2099-03", "gv": False, "lv": None}, "its stories are on the site: it is out")
        # the day's fixture has no issue at all: no page has the block
        self.assertEqual({a for a, p in self.got()["en"].items() if p["month"]}, set())

    def test_the_grapevine_issue(self):
        """The Grapevine Meeting's pages show Grapevine's issue (we listen to a story from it): `latest` on its series' page
        and on EVERY date of it still to come, however far ahead — on no other page, and not once the date is over."""
        g = self.got()
        self.assertEqual({a for a, p in g["en"].items() if p["latest"]}, {self.A_GVM0, self.A_FAR})
        self.assertEqual({p["latest"] for p in (g["en"][self.A_GVM0], g["es"][self.A_FAR], g["hubs"]["grapevine-meeting"])}, {"gv"})
        self.assertEqual(g["en"][self.A_OVER]["latest"], "")
        self.assertEqual({k for k, h in g["hubs"].items() if h["latest"]}, {"grapevine-meeting"})


class SecondBuild(unittest.TestCase):
    """A second build: one event file more, one dated Drive flyer more, and one Grapevine issue (February 2099)."""
    r: dict | None = None

    def built(self) -> dict:
        if SecondBuild.r is None:
            SecondBuild.r = build(self, events(self) + NEW_EVENTS, DRIVE, ARTICLES)
        return SecondBuild.r

    def main(self, path: str) -> str:
        return main_of(self.built()["pages"][path])


class Automation(SecondBuild):
    """One event file more and one dated Drive flyer more: their pages appear at the next build, with their kind's
    sections — nothing else changes in the code or the settings."""

    def test_a_new_event_gets_its_page(self):
        s = settings(self)
        r = self.built()
        sm = r["pages"]["/sitemap.xml"]
        flyer_anchor = f"ev-flyer-{NEW_FLYER.lower()}"
        for pre in ("", "/es"):
            for a in (NEW, flyer_anchor):
                with self.subTest(page=f"{pre}/events/{a}/"):
                    self.assertIn(f"<loc>{BASE}{pre}/events/{a}/</loc>", sm)
            p = self.main(f"{pre}/events/{NEW}/")
            hrefs = [html.unescape(h) for h in re.findall(r'href="([^"]+)"', p)]
            # a GVR/RLV orientation's rows, in its kind's order (and what the settings have: its presentation, GVR /
            # RLV 101's lesson, the sign-up link): the presentation, the booth display, its Bingo cards, then its guides
            got = [x["href"] for x in rows(p)]
            want = [*((f"{pre}/orientation/#pres-orientation-workshop",) if "orientation-workshop" in s["decks"] else ()),
                    f"{pre}/about/#booth", "BINGO", f"{pre}/orientation/#sessions", f"{pre}/gvr/#job"]
            self.assertEqual([("BINGO" if "/games/bingo/" in h else h) for h in got][:len(want)], want)
            for more in (*((f"{pre}/orientation/?present=orientation-workshop",) if "orientation-workshop" in s["decks"] else ()),
                         *((f"{pre}/orientation/role/",) if "role" in s["lessons"] else ()),
                         *((s["gvrRegister"],) if s["gvrRegister"] else ())):
                self.assertIn(more, hrefs)
            self.assertIn("where=workshop", " ".join(hrefs))
            self.assertIn({"": "GVR/RLV orientation", "/es": "Orientación para RLV y GVR"}[pre], text_of(p))
            # a dated Drive flyer's event: a writing workshop by its name — its presentation, Share your story
            f = self.main(f"{pre}/events/{flyer_anchor}/")
            self.assertIn(f"{pre}/contribute/#workshop", f)
            if "writing-workshop" in s["decks"]:
                self.assertIn(f"{pre}/orientation/?present=writing-workshop", f)
            # … and it is the NEXT writing workshop on the first one's page: the first card of "More events", tagged
            # (the owner's list: "when the next event is"), and at most three cards in all
            more = cards(section(self.main(f"{pre}/events/{WS}/"), "evp-coming-h"))
            self.assertEqual(more[0], (f"{pre}/events/{flyer_anchor}/", {"": "Next of this kind", "/es": "Próximo evento de este tipo"}[pre]))
            self.assertEqual([tag for _, tag in more[1:]], [""] * (len(more) - 1))
            self.assertLessEqual(len(more), 3)
        self.assertEqual(r["problems"], [])


class Magazines(SecondBuild):
    """The magazines on an event's page, with ONE Grapevine issue in the data (February 2099, out)."""

    def block(self, path: str) -> str:
        m = self.main(path)
        return section(m, "evp-month-h") if 'aria-labelledby="evp-month-h"' in m else ""

    def test_the_grapevine_meetings_issue(self):
        """(the owner, round 37: "grapevine meeting → current month issue"; round 54, amended) EVERY date of the
        Grapevine Meeting still to come, whatever its month, and its series' page show Grapevine's issue: its month's
        when that one is out, else the newest one under its own name — once, never a "Coming soon" tile."""
        gms = settings(self)["series"].get("grapevine-meeting")
        if not gms or gms["kind"] != "online-meeting":
            self.skipTest("the Grapevine Meeting is off in config/site.yml")
        feb = [a for a in gms["anchors"] if a[-10:-3] == "2099-02"]
        later = [a for a in gms["anchors"] if a[-10:-3] > "2099-02"]
        # (round 54's second review) The dates are the ones config/site.yml's rule gives after the fixture's clock
        # (January 10, 2099, noon Central): with today's rule — the first Wednesday — the next one is February's. This
        # is a gated test: it FOLLOWS the rule (the series moved to another week must not stop the publishing), so
        # the series' page takes its month's assertions only when its next date is February's, and February's own
        # date is looked at only when the rule gives one.
        self.assertTrue(later, gms["anchors"])
        hub = "/events/series/grapevine-meeting/"
        hub_feb = gms["anchors"][0][-10:-3] == "2099-02"      # (the series' page shows the month of ITS next date)
        words = {"": ("The magazines in February 2099", "The newest Grapevine issue", "The newest issue · Grapevine", "February 2099", "See this issue"),
                 "/es": ("Las revistas de febrero de 2099", "La edición más reciente de Grapevine", "La edición más reciente · Grapevine",
                         "Febrero de 2099", "Ver esta edición")}
        for pre, (month_h, newest_h, eyebrow, label, read) in words.items():
            # the series' page (when its next date is February's) and February's date: the issue of that month
            for path in ([hub] if hub_feb else []) + [f"/events/{a}/" for a in feb[:1]]:
                with self.subTest(month=pre + path):
                    b = self.block(pre + path)
                    self.assertIn('data-lastmod="skip"', b[:b.index(">")])
                    self.assertEqual(text_of(re.search(r'<h2 id="evp-month-h"[^>]*>(.*?)</h2>', b, re.S).group(1)), month_h)
                    self.assertEqual(len(re.findall(r'<article class="card evp-issue\b', b)), 1, "once: its month's issue IS the newest")
                    self.assertEqual(text_of(re.search(r'<p class="eyebrow">(.*?)</p>', b, re.S).group(1)), "Grapevine")
                    self.assertEqual(text_of(re.search(r'<h3 class="h-card mt-1">(.*?)</h3>', b, re.S).group(1)), label)
                    self.assertRegex(b, rf'<a class="[^"]*" href="{re.escape(ISSUE_URL)}" target="_blank" rel="noopener">{read}')
                    # (round 54's second review) … and WHICH issue, to who hears the link alone: hidden words right
                    # after the visible ones, before "(opens a new tab)" — two tiles had two links of one name
                    link = re.search(rf'<a class="[^"]*" href="{re.escape(ISSUE_URL)}" target="_blank" rel="noopener">(.*?)</a>', b, re.S).group(1)
                    self.assertTrue(link.startswith(f'{read}<span class="sr-only">: Grapevine, '), link)
                    self.assertRegex(text_of(link), rf"^{read} : Grapevine, (?i:{label[0]}){label[1:]} \((?:opens a new tab|abre una pestaña nueva)\)$")
            # every later date — March, and the last one the data lists, months ahead — and the series' page when its
            # next date is not February's: the newest issue, named as that
            for path in ([] if hub_feb else [hub]) + [f"/events/{a}/" for a in dict.fromkeys((later[0], later[-1]))]:
                with self.subTest(newest=pre + path):
                    b = self.block(pre + path)
                    self.assertTrue(b, "no issue of its month is out: the newest one all the same")
                    self.assertIn('data-lastmod="skip"', b[:b.index(">")])
                    self.assertEqual(text_of(re.search(r'<h2 id="evp-month-h"[^>]*>(.*?)</h2>', b, re.S).group(1)), newest_h)
                    self.assertEqual(len(re.findall(r'<article class="card evp-issue\b', b)), 1)
                    self.assertEqual(text_of(re.search(r'<p class="eyebrow">(.*?)</p>', b, re.S).group(1)), eyebrow)
                    self.assertEqual(text_of(re.search(r'<h3 class="h-card mt-1">(.*?)</h3>', b, re.S).group(1)), label)
                    self.assertIn(f'href="{ISSUE_URL}"', b)
        for u, page in self.built()["pages"].items():
            if u.endswith("/"):
                self.assertNotRegex(text_of(main_of(page)), r"Coming soon|Próximamente", u)
                self.assertLessEqual(page.count('aria-labelledby="evp-month-h"'), 1, u)

    def test_the_magazines_of_an_events_month(self):
        """Any other event: the magazines of ITS month only when an issue of that month is out — February's events
        here —, never once it is over, and never Grapevine's newest issue in its place."""
        cws = settings(self)["series"].get("citywide-dallas")
        for pre in ("", "/es"):
            with self.subTest(lang=pre or "en"):
                for a in (WS, ONLINE, NEW, CAL):                                  # (events of February 2099)
                    b = self.block(f"{pre}/events/{a}/")
                    self.assertTrue(b, a)
                    self.assertIn({"": "The magazines in February 2099", "/es": "Las revistas de febrero de 2099"}[pre], text_of(b))
                    self.assertEqual(len(re.findall(r'<article class="card evp-issue\b', b)), 1, "Grapevine's; La Viña has none out: no tile")
                    self.assertIn('data-lastmod="skip"', b[:b.index(">")])
                for a in (GSR, ASM, SVG, JPG, PAST):                              # (January, March, June, July — and one over)
                    self.assertEqual(self.block(f"{pre}/events/{a}/"), "", a)
                if cws:
                    for a in cws["anchors"]:
                        self.assertEqual(bool(self.block(f"{pre}/events/{a}/")), a[-10:-3] == "2099-02", a)
                    # (its series' page: the month of ITS next date, as the rule gives it — January's with today's
                    # second Saturday evening, so no block; February's had the committee moved it a week earlier)
                    self.assertEqual(bool(self.block(f"{pre}/events/series/citywide-dallas/")), cws["anchors"][0][-10:-3] == "2099-02",
                                     "the month of its next date")


class LoneWorkshop(unittest.TestCase):
    """(round 54's review, ruling 5; its second review) A workshop that is over with none of its kind to come: the
    banner on the BUILT page says so before "See what is coming up". The model's flag and the two strings were
    tested; the template's line that prints the sentence could be taken out with every test still passing. A build of
    its own (two events), so the first fixture's lists stay as they are."""

    def test_the_banner_says_no_other_workshop_is_listed(self):
        slug, day = "2098-12-06-lv-recording-workshop-tyler", date(2098, 12, 6)
        r = build(self, [item(slug, "La Viña Recording Workshop — Tyler", at(day, "10:00"), at(day, "12:00"), tags=["workshop", "la-vina"], past=True, **TYLER),
                         item("2099-02-24-test-picnic", "Test Picnic", at(date(2099, 2, 24), "10:00"), at(date(2099, 2, 24), "12:00"), **PLANO)], [])
        want = {"": ("This event took place on Saturday, December 6, 2098. No other workshop of this kind is on the calendar yet. See what is coming up", "/events/"),
                "/es": ("Este evento se realizó el sábado, 6 de diciembre de 2098. Todavía no hay otro taller de este tipo en el calendario. Mira lo que viene", "/es/events/")}
        for pre, (words, href) in want.items():
            with self.subTest(lang=pre or "en"):
                banner = re.search(r'<p class="evp-banner is-past">(.*?)</p>', main_of(r["pages"][f"{pre}/events/{slug}/"]), re.S).group(1)
                self.assertEqual(text_of(banner), words)
                # the way on — the sentence and its link — is ONE span, out of the page's sitemap date and off paper
                on = re.search(r'<span class="evp-banner-on print:hidden" data-lastmod="skip">(.*)</span></span>', banner, re.S).group(1)
                self.assertTrue(text_of(on).startswith(words.split(". ", 1)[1].rsplit(". ", 1)[0]), on)
                self.assertRegex(on, rf'<a class="[^"]*" href="{re.escape(href)}">')


CM_JS = r"""
const M = await imp("eleventy/event-page-model.js");
const C = await imp("eleventy/filters/committee.js");
const site = { ...input.site, built: input.now };
const full = { db: { events: { items: input.items, cancelled: [] } }, site, languages: ["en", "es"] };
const page = C.committeeDatesPage(input.items, site, "en");
// (with the site's presentations: the meeting's own deck is its page's one useful link)
const decked = { ...full, presentations: { decks: input.decks, problems: [] } };
out({ en: M.committeePageModel(full, "en"), es: M.committeePageModel(full, "es"), none: [M.committeePageModel({}, "en"), M.committeePageModel(null)],
      decked: { en: M.committeePageModel(decked, "en").useful, es: M.committeePageModel(decked, "es").useful },
      dates: page.dates.map((d) => [d.anchor, d.speaker ? d.speaker.name : ""]) });
"""


class CommitteeDates(unittest.TestCase):
    """(round 54) The committee meeting's dates page, /events/series/committee-meeting/ (src/pages/events-committee.njk —
    a template of its own: the meeting is no recurring_events series), of one family with a series' page: Details with
    how to join, what the meeting is, ONE dates section. A FULL card only for a date with a guest speaker or a flyer
    of its own (event-page-model.js committeePageModel), every other date a short row — until then 24 full cards,
    twelve of them alike but for their day."""

    def test_which_dates_get_a_full_card(self):
        site = {**KSITE, "meeting": {**KSITE["meeting"], "speakers": [
            {"date": "2099-01-21", "name": "Rick W.", "position": "Past delegate", "topic": "Service"},
            {"date": "2099-03-18", "name": "Ana G.", "position": "RLV", "topic": "La Viña"}]}}
        items = [item("ww", "Test Writing Workshop — Plano", at(date(2099, 2, 25), "10:00"), at(date(2099, 2, 25), "12:00"),
                      tags=["workshop"], **PLANO)]
        decks = [*KDECKS, {"id": "committee-meeting", "title": _both("Test committee deck", "Presentación de prueba"),
                           "card": {"title": _both("Test committee deck", "Presentación de prueba")}, "minutes": 60}]
        r = run_js(self, CM_JS, data={"items": items, "site": site, "now": NOW, "decks": decks}, now=NOW)
        dates = dict(r["dates"])
        self.assertGreater(len(dates), 6)
        self.assertEqual([a for a, name in dates.items() if name], ["ev-committee-2099-01-21", "ev-committee-2099-03-18"])
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                m = r[lang]
                self.assertEqual(m["full"], ["ev-committee-2099-01-21", "ev-committee-2099-03-18"], "the dates with a guest speaker")
                self.assertIsNone(m["flyer"], "no flyer in this data: no picture")
                # "More events": the lists' next events as small cards — never a committee meeting
                pre = "/es" if lang == "es" else ""
                self.assertEqual([(x["href"], x["tag"], x["thumb"]) for x in m["more"]], [(f"{pre}/events/ww/", "", "")])
                self.assertEqual(m["more"][0]["tile"]["wd"], "" if lang == "es" else "Wed", "no day of the week in a Spanish tile")
                # (round 54's review) its "Useful links": the meeting's own presentation, as every other kind that has
                # one — its title its card on /orientation/, its action starts it (an English deck says so on the
                # Spanish page's button); none while the site has no such deck
                self.assertEqual(m["useful"], [], "no presentation in this data: no row")
                self.assertEqual([(u["id"], u["href"], u["act"], u["label"], u["textKey"], u["bingo"]) for u in r["decked"][lang]],
                                 [("deck", f"{pre}/orientation/#pres-committee-meeting",
                                   {"href": f"{pre}/orientation/?present=committee-meeting", "labelKey": "evpage.cta.start",
                                    "note": "evpage.res.in_english" if lang == "es" else ""},
                                   "Presentación de prueba" if lang == "es" else "Test committee deck", "evpage.res.deck_t", False)])
        # no page's data: nothing
        empty = {"full": [], "flyer": None, "useful": [], "more": []}
        self.assertEqual(r["none"], [empty, empty])

    def test_the_page_keeps_every_dates_anchor_and_says_how_to_join(self):
        page = (ROOT / "src" / "pages" / "events-committee.njk").read_text(encoding="utf-8")
        code = re.sub(r"\{#.*?#\}", "", page, flags=re.S)
        self.assertIn("cm: (data) => committeePageModel(data, data.lang),", code)
        self.assertIn("{% if ev.anchor in cm.full %}", code)
        # EVERY date — a full card or a row — keeps its anchor and its expiry on its <li>: its Share link and an old
        # /events/#ev-committee-… link land on it, and a date over between two builds goes by itself
        self.assertEqual(len(re.findall(r'<li id="\{\{ ev\.anchor \}\}" data-cm-expire="\{\{ ev\.expireIso \}\}"', code)), 2)
        self.assertEqual(code.count('data-share="{{ shareUrl }}"'), 3, "Share on a card (a phone's and the wide one) and on a row")
        self.assertEqual(code.count("{{ evm.calMenu(ev) }}"), 2, "Add to calendar on a card and on a row")
        self.assertIn('<section id="evp-all-dates" class="card card-pad evp-dates cm-cv-all" data-cm-cv-settle aria-labelledby="cm-dates-h"', code)
        # Details, with how to join: a real link and the meeting's code — out of search snippets, untranslated (the
        # shared macro) —; on paper the room's address once, in the page's own line; no Language row (its languages
        # are a sentence: who is welcome, not what it is held in)
        self.assertIn("{{ evp.facts(cmFacts) }}", code)
        # (`on`: the platform's name — the button says what the hero's says, "Join on Google Meet")
        self.assertIn('{ k: "join", platform: "", on: cd.platform, href: next.online, id: join.id, idKey: join.idKey, paper: false }', code)
        self.assertIn('{{ "committee.meeting.join" | t(lang, pf) }}', code, "the hero's own button: Join on <the platform>")
        self.assertNotIn('k: "language"', code)
        self.assertRegex(code, r'<p class="evp-paper-join hidden print:block[^"]*" data-nosnippet>')
        macro = (ROOT / "src" / "_includes" / "macros" / "event-page.njk").read_text(encoding="utf-8")
        self.assertIn('<a class="btn-primary btn-sm evp-join" href="{{ f.href }}" target="_blank" rel="noopener" data-nosnippet translate="no">', macro)
        self.assertIn('{%- if f.paper != false %}<span class="evp-fact-paper hidden print:block" data-nosnippet>', macro)
        self.assertEqual(macro.count('translate="no" data-nosnippet>{{ f.id }}</span>') + macro.count('translate="no" data-nosnippet>{{ f.passcode }}</span>'), 2)
        # a guest speaker's service position is on the page (as /meetings/ has it) — and the page carries no structured
        # data of its own at all (no Event for a monthly meeting online; never a person's name for machines)
        self.assertIn("{% if ev.speaker.position %}", code)
        self.assertNotIn("ld+json", code)
        self.assertNotIn("cmEventPageLd", code)
        # the same family as a series' page: the compact hero, Details first, ONE flyer large, the full subscription
        self.assertIn('{ class: "evp-hero" }) %}', code)
        self.assertLess(code.index("{{ evp.facts(cmFacts) }}"), code.index('<article class="card card-pad evp-card evp-series-card'))
        self.assertEqual(code.count("evp.flyerBig("), 1)
        self.assertIn('<div id="subscribe" class="evp-sub">{% cmSubscribe lang, site %}</div>', code)
        self.assertNotIn("evp-hero-all", code)
        # (round 54's review) its Details stay in view by the site's own rule for a side column (main.css sticky-aside);
        # "Useful links" — the meeting's presentation — under the dates; and the next date is marked on its card or
        # its row, as a series' page marks its own
        self.assertIn('<div class="evp-top-facts sticky-aside">{{ evp.facts(cmFacts) }}</div>', code)
        self.assertEqual(code.count("{{ evp.useful(cm.useful) }}"), 1)
        self.assertLess(code.index('<section id="evp-all-dates"'), code.index("{{ evp.useful(cm.useful) }}"))
        self.assertLess(code.index("{{ evp.useful(cm.useful) }}"), code.index('<div class="evp-more" data-lastmod="skip">'))
        self.assertEqual(len(re.findall(r'\{% if ev\.anchor == next\.anchor %\}(?:<span class="block basis-full">)?<span class="evp-mini-tag is-next">'
                                        r'\{\{ "evpage\.sec\.next_date" \| t\(lang\) \}\}</span>', code)), 2, "on a full card and on a row")
        # (round 54's second review) a row's two buttons are held by a <div>: the calendar menu is a <details>, which
        # a <span> may not hold (24 cases of invalid nesting on the two pages)
        self.assertRegex(code, r'<div class="evp-cm-acts">\s*\{\{ evm\.calMenu\(ev\) \}\}')
        self.assertNotIn('<span class="evp-cm-acts">', code)
        # … the room's address and the code of the print-only line are each in a <span data-nosnippet> (Google honours
        # the attribute on span, div and section: the <p> alone left both open to a snippet)
        paper = re.search(r'<p class="evp-paper-join hidden print:block[^>]*>(.*?)</p>', code, re.S).group(1)
        self.assertEqual(re.findall(r'<span translate="no" data-nosnippet>\{\{ ([^}]+?) \}\}</span>', paper), ["next.online | paperUrl(site)", "join.id"])
        self.assertEqual(paper.count("<span"), 2)
        # … each "View flyer" says its date to who hears the link alone (a card's: its day; a year's rows share one
        # flyer: their year), as the Share button beside it — twelve links named "View flyer" opened twelve flyers
        self.assertIn('{{ ui.flyerButton(ev.flyer, ev.title + " — " + ev.dateLabel, lang, "btn-secondary btn-sm", ev.dateLabel) }}', code)
        self.assertIn('{{ ui.flyerButton(rows[0].flyer, next.title, lang, "link tap-link evp-cm-flyer", y.year) }}', code)
        ui = (ROOT / "src" / "_includes" / "macros" / "ui.njk").read_text(encoding="utf-8")
        self.assertIn('{% macro flyerButton(flyer, title, lang, cls="btn-secondary btn-sm", tail="") %}', ui)
        self.assertIn('{{ "committee.events.view_flyer" | t(lang) }}{% if tail %}<span class="sr-only">: {{ tail }}</span>{% endif %}</a>', ui)
        # … and its intro ends at the guest speaker: who is welcome is the committee's own note (config/site.yml
        # meeting.note, which may change), the first words of the card under it — the intro said it a second time
        lede = json.loads((ROOT / "src" / "_i18n" / "evlist.json").read_text(encoding="utf-8"))["evlist.cm_dates_lede"]
        self.assertEqual(lede, {"en": "Our committee meets online on {platform} once a month. Most meetings open with a guest speaker.",
                                "es": "Nuestro comité se reúne en línea por {platform} una vez al mes. Casi todas las reuniones empiezan con un(a) orador(a) invitado(a)."})
        self.assertIn('{% if mNote %}{{ mNote }} {% endif %}', code, "the card says who is welcome: the committee's note")


class Parity(unittest.TestCase):
    def test_the_sync_takes_the_page_kinds(self):
        from scripts.sync.announcements import EVENT_TYPES
        kinds = run_js(self, 'out((await imp("eleventy/event-pages.js")).EVENT_KIND_KEYS);')
        self.assertEqual(sorted(EVENT_TYPES), sorted(kinds))


class Templates(unittest.TestCase):
    """One plan, two templates (plus the cancelled notices'): no address is written twice; the old forwarding stubs and
    (since round 43) the noindex pages' template are gone."""

    def test_the_paginations(self):
        pages = ROOT / "src" / "pages"
        self.assertFalse((pages / "event-share.11ty.js").exists())
        self.assertFalse((pages / "event-share-date.njk").exists())
        leaf, series = ((pages / f"event-share-{n}.njk").read_text(encoding="utf-8") for n in ("leaf", "series"))
        self.assertIn("before: (items, full) => eventPageData(full).pages,", leaf)
        self.assertIn("eventPageData(full).hubs", series)
        for t in (leaf, series):
            self.assertIn('const layout = "layouts/base.njk";', t)
            self.assertIn('{% include "partials/event-page.njk" %}', t)
            for flag in ("const noindex", "const sitemap", "eleventyExcludeFromCollections"):
                self.assertNotIn(flag, t)

    def test_the_hero_has_no_fourth_action(self):
        """(round 54) Three actions at most in the hero, whatever the data: Join online or "Ask by e-mail for the
        link" (one of the two), the calendar menu, Directions — and on a series' page "Subscribe to every date". A
        series held online AND at a street address (none in the lists today: the built pages cannot say) would have
        had four: its "Directions" is left to its Details' "Map" link. (What the browser draws, on every page of the
        day's build: tests/browser/test_r54_event_pages.py Everywhere.)"""
        partial = (ROOT / "src" / "_includes" / "partials" / "event-page.njk").read_text(encoding="utf-8")
        hero = partial[partial.index('<div class="hero-actions evp-hero-actions">'):partial.index("{% endcall %}")]
        code = re.sub(r"\{#.*?#\}", "", hero, flags=re.S)
        self.assertIn("{%- if ev.online %}", code)
        self.assertIn("{%- elif ev.askLink %}", code, "Join or ask: one of the two")
        self.assertEqual(code.count('<details class="cm-menu">'), 1)
        self.assertIn("{%- if m.directions and not (series and ev.online) %}", code)
        self.assertEqual(len(re.findall(r'<a class="btn-(?:light|on-dark)"', code)), 4, "Join, Ask, Directions, Subscribe — and no other")
        self.assertRegex(code, r'\{%- if series %\}\s*<a class="btn-on-dark" href="#subscribe">')


if __name__ == "__main__":
    unittest.main()
