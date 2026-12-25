"""Round 46 — our listing in the meeting directory of the Online Intergroup of Alcoholics Anonymous (OIAA,
aa-intergroup.org) on /meetings/ and /es/meetings/: ONE listing for our two monthly online meetings, which share one
room — the committee meeting (3rd Wednesday) and the Grapevine Meeting (1st Wednesday). config/site.yml
`meeting: oiaa_listing`; eleventy/filters/committee.js oiaaListing (the cmOiaa filter); src/pages/meetings.njk oiaaLine,
at the foot of each meeting's "How to join":

  * the setting   — oiaaListing gives the listing's https address ("www.…" gets its https://), or "" for nothing, an
                    empty setting, an http:// address, a page of this site, a script address or a value that is not one
                    address (then no OIAA line);
  * the words     — written in both languages: OIAA by its own full names (English: "Online Intergroup of Alcoholics
                    Anonymous", as aa-intergroup.org writes it; Spanish: "Intergrupo en Línea de Alcohólicos Anónimos",
                    as its Spanish pages do, "OIAA, por sus siglas en inglés"), never "A.A." (the site writes AA); each
                    sentence names the meetings it is about — never a bare "our two meetings" (a visitor who lands on
                    one card has not read the hero; a count would be wrong the day one meeting ends): the committee
                    meeting's "This meeting and our Grapevine Meeting", "This meeting" alone, the Grapevine Meeting's
                    "This meeting and our committee meeting"; the Spanish link says the listing is in English; the
                    Meetings page's search words find it ("oiaa");
  * the pages     — one build of /meetings/ in both languages with settings of the test's own (a listing address of its
                    own: never the committee's file): the line in BOTH meetings' "How to join" cards — under the
                    committee meeting's tips, at the foot of the Grapevine Meeting's card after "The same Google Meet
                    room" — each naming the other meeting; a plain text link (never a button: never as loud as Join)
                    in a block of its own (its focus ring clear of the sentence: the browser half measures it), a new
                    tab with rel="noopener", "opens a new tab" for screen readers, hreflang="en" on /es/, its ↗ glued
                    to the last word, and its address on its own line on paper only, in pieces that each end at a "/"
                    (a printed line never breaks at one of the address's own hyphens); a build without the Grapevine
                    Meeting (its series turned off) names the committee meeting alone; a build with the setting empty
                    has no OIAA line, word or address at all, and the rest of both cards as before;
  * RealSettings  — the committee's own config/site.yml has our listing's address exactly, and how-to/settings.md
                    documents the setting (a content test: scripts/ops/gate_tests.py CONTENT_TESTS).

The browser half (keyboard, 320 px at 150 % text, print): tests/browser/test_r46_oiaa.py.

    python -m unittest tests.test_r46_oiaa -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import html
import json
import re
import sys
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import run_js  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
NOW = "2026-12-10T18:00:00Z"        # a fixed clock: before the Grapevine Meeting's first date (Jan 6, 2027)
LISTING = "https://aa-intergroup.org/meetings/neta-65-grapevine-la-via-committee/"     # the committee's (RealSettings)
TEST_LISTING = "https://directory.example.org/meetings/our-test-group/"                  # the pages' tests' own
ROOM = "https://meet.google.com/abc-defg-hij"


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


COMMITTEE = json.loads(read("src", "_i18n", "committee.json"))
COMMON = json.loads(read("src", "_i18n", "common.json"))
LIBRARY = json.loads(read("src", "_i18n", "library.json"))


# ------------------------------------------------------------------------------------------------ the setting
HELPER_JS = r"""
const C = await imp("eleventy/filters/committee.js");
out(input.values.map((v) => [C.oiaaListing({ oiaa_listing: v }), filters.cmOiaa({ oiaa_listing: v })])
    .concat([[C.oiaaListing(null), filters.cmOiaa(undefined)], [C.oiaaListing({}), filters.cmOiaa("x")]]));
"""


class Setting(unittest.TestCase):
    CASES = [
        (TEST_LISTING, TEST_LISTING),
        ("  " + TEST_LISTING + "\n", TEST_LISTING),                        # spaces and a line end around it
        ("www.example.org/meetings/ours/", "https://www.example.org/meetings/ours/"),
        ("https://example.org", "https://example.org"),
        ("https://example.org?id=1", "https://example.org?id=1"),
        ("", ""), (None, ""), (False, ""), (True, ""), (["https://example.org/"], ""), ({"url": "https://example.org/"}, ""),
        ("http://aa-intergroup.org/meetings/x/", ""),                      # not https: never linked
        ("/meetings/#grapevine-meeting", ""), ("aa-intergroup.org/meetings/x/", ""),
        ("javascript:alert(1)", ""), ("https://", ""), ("https://localhost/x", ""),
        ("https://example.org/meetings/ours/ and more words", ""),         # not one address
        ('https://example.org/"><script>', "https://example.org/\"><script>"),   # one address (the page escapes it)
    ]

    def test_only_an_https_address(self):
        got = run_js(self, HELPER_JS, data={"values": [c[0] for c in self.CASES]})
        for (value, want), (helper, flt) in zip(self.CASES, got):
            with self.subTest(value=value):
                self.assertEqual(helper, want)
                self.assertEqual(flt, want, "the filter is the helper")
        self.assertEqual(got[-2:], [["", ""], ["", ""]])                    # no meeting: settings at all


# ------------------------------------------------------------------------------------------------ the words
class Words(unittest.TestCase):
    def test_both_languages(self):
        text, link = COMMITTEE["committee.meeting.oiaa_text"], COMMITTEE["committee.meeting.oiaa_link"]
        for k, v in (("oiaa_text", text), ("oiaa_link", link)):
            with self.subTest(key=k):
                self.assertTrue(v["en"].strip() and v["es"].strip())
                self.assertNotEqual(v["en"], v["es"])
                for lang in ("en", "es"):
                    self.assertNotIn("A.A.", v[lang], "the site writes AA")
                    self.assertIn("OIAA", v[lang])
        # OIAA by its own names: aa-intergroup.org's English, and its Spanish pages' (OIAA stays its English initials)
        self.assertIn("the Online Intergroup of Alcoholics Anonymous (OIAA)", text["en"])
        self.assertIn("del Intergrupo en Línea de Alcohólicos Anónimos (OIAA, por sus siglas en inglés)", text["es"])
        # each card's sentence names the meetings it is about (its one listing covers both): never "our two" — a
        # visitor who lands on one card has not read the hero, and a count would be wrong the day one meeting ends
        for key, en, es in (
                ("committee.meeting.oiaa_text", "This meeting is also listed in the meeting directory",
                 "Esta reunión también aparece en el directorio de reuniones"),
                ("committee.meeting.oiaa_text_both", "This meeting and our Grapevine Meeting are also listed in",
                 "Esta reunión y nuestra Reunión de Grapevine también aparecen en"),
                ("committee.gvmeeting.oiaa_text", "This meeting and our committee meeting are also listed in",
                 "Esta reunión y nuestra reunión del comité también aparecen en")):
            with self.subTest(key=key):
                v = COMMITTEE[key]
                self.assertTrue(v["en"].startswith(en), v["en"])
                self.assertTrue(v["es"].startswith(es), v["es"])
                # the rest is the same in all three: OIAA by its own names, what its directory is
                self.assertEqual(v["en"].split(" in ", 1)[1], text["en"].split(" in ", 1)[1])
                self.assertEqual(v["es"].split(" en el ", 1)[1], text["es"].split(" en el ", 1)[1])
                for lang in ("en", "es"):
                    self.assertNotIn("A.A.", v[lang])
                    self.assertNotRegex(v[lang], r"(?i)\b(two|dos)\b")
        self.assertEqual(link["en"], "See our listing on OIAA")
        self.assertEqual(link["es"], "Ver nuestra página en OIAA (en inglés)")      # the listing is in English
        self.assertNotIn("usted", (text["es"] + link["es"]).lower())

    def test_the_meetings_page_is_found_by_oiaa(self):
        kw = LIBRARY["search.kw.meetings"]
        for w in ("oiaa", "online intergroup", "aa-intergroup"):
            self.assertIn(w, kw["en"])
        for w in ("oiaa", "intergrupo en línea", "aa-intergroup"):
            self.assertIn(w, kw["es"])


# ------------------------------------------------------------------------------------------------ the pages
# The settings these builds give the pages (over the committee's file, whose every other `meeting:` key is set to
# nothing): our two meetings in one Google Meet room and a listing address of the tests' own
MEETING = {"week_of_month": 3, "weekday": "wednesday", "start": "19:00", "end": "20:00", "platform": "Google Meet",
           "online_url": ROOM, "meeting_id": "abc-defg-hij", "chair_email": "chair@example.org",
           "oiaa_listing": TEST_LISTING}
SERIES = [{"key": "grapevine-meeting", "title": "Grapevine Meeting", "title_es": "Reunión de Grapevine (en inglés)",
           "summary": "Online AA meeting in English.", "summary_es": "Reunión de AA en línea, en inglés.",
           "week_of_month": 1, "weekday": "wednesday", "start": "19:00", "end": "20:00", "starts": "2027-01-06",
           "online_url": ROOM, "meeting_id": "abc-defg-hij", "contact": "chair@example.org",
           "url": "/meetings/#grapevine-meeting", "months_ahead": 6, "skip_dates": []}]
PAGES_JS = r"""
process.env.ONLY = "meetings.njk";
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r46-oiaa-"));
try {
  const elev = new Eleventy("src", dir, {
    quietMode: true, configPath: "eleventy.config.js",
    config(c) {
      const none = (o) => Object.fromEntries(Object.keys(o || {}).map((k) => [k, null]));
      c.addGlobalData("eleventyComputed", {
        db: (data) => ({ ...data.db, events: { updated: null, items: [], cancelled: [] } }),
        site: (data) => ({ ...data.site, meeting: { ...none(data.site.meeting), ...input.meeting },
                           recurring_events: input.series }),
      });
    },
  });
  const pages = await elev.toJSON();
  out(Object.fromEntries(pages.filter((p) => p.url === "/meetings/" || p.url === "/es/meetings/").map((p) => [p.url, p.content])));
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""


def card(page: str, cls: str) -> str:
    """The "How to join" card <div class="cls …">…</div> (its own nested divs counted)."""
    i = page.index(f'<div class="{cls} ')
    depth, j = 0, i
    for m in re.finditer(r"<(/?)div\b[^>]*>", page[i:]):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            j = i + m.end()
            break
    return page[i:j]


def links_to(fragment: str, href: str) -> list[dict]:
    out = []
    for m in re.finditer(r"<a\b([^>]*)>(.*?)</a>", fragment, re.S):
        attrs = {k: html.unescape(v) for k, v in re.findall(r'([\w-]+)="([^"]*)"', m.group(1))}
        if attrs.get("href") == href:
            out.append({**attrs, "_html": m.group(2)})
    return out


def words(fragment: str) -> str:
    t = re.sub(r"<svg.*?</svg>", " ", fragment, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)).replace("\u2060", "")).strip()     # (no word joiner)


# the address printed under the link (oiaaLine): on paper only, its https:// left out, in pieces that each end at a "/"
PRINTED = re.compile(r'<span class="([^"]*\bprint:block\b[^"]*)" translate="no">((?:<span class="[^"]*">[^<]*</span>)+)</span>')
PIECE = re.compile(r'<span class="([^"]*)">([^<]*)</span>')


def without_printed(fragment: str) -> str:
    return PRINTED.sub("", fragment)


class Pages(unittest.TestCase):
    built: dict = {}

    def pages(self, listing: str = TEST_LISTING, series: bool = True) -> dict:
        """/meetings/ and /es/meetings/ with this listing; series=False: the Grapevine Meeting turned off."""
        if (listing, series) not in Pages.built:
            Pages.built[(listing, series)] = run_js(self, PAGES_JS, data={
                "meeting": {**MEETING, "oiaa_listing": listing},
                "series": SERIES if series else [{**SERIES[0], "enabled": False}]}, timeout=900, now=NOW)
        return Pages.built[(listing, series)]

    def test_in_both_meetings_how_to_join(self):
        p = self.pages()
        for url, lang in (("/meetings/", "en"), ("/es/meetings/", "es")):
            page = p[url]
            with self.subTest(url=url):
                self.assertEqual(len(links_to(page, TEST_LISTING)), 2, "once in each meeting's section")
                committee, series = card(page, "cm-join card"), card(page, "cm-series-join card")
                label = COMMITTEE["committee.meeting.oiaa_link"][lang]
                # each names the other meeting: the committee meeting's card the Grapevine Meeting, and back
                for name, c, key in (("committee meeting", committee, "committee.meeting.oiaa_text_both"),
                                     ("Grapevine Meeting", series, "committee.gvmeeting.oiaa_text")):
                    with self.subTest(card=name):
                        (a,) = links_to(c, TEST_LISTING)
                        self.assertIn(COMMITTEE[key][lang], words(c))
                        others = {"committee.meeting.oiaa_text", "committee.meeting.oiaa_text_both",
                                  "committee.gvmeeting.oiaa_text"} - {key}
                        for k in others:
                            self.assertNotIn(COMMITTEE[k][lang], words(c), k)
                        self.assertEqual((a.get("target"), a.get("rel")), ("_blank", "noopener"))
                        self.assertEqual(a.get("hreflang"), "en" if lang == "es" else None)
                        # a text link, never a button: Join stays the loud one
                        self.assertIn("link", a["class"].split())
                        self.assertNotRegex(a["class"], r"\bbtn")
                        self.assertEqual(words(a["_html"]), f'{label} ({COMMON["common.external"][lang]})')
                        self.assertIn(f'<span class="sr-only"> ({COMMON["common.external"][lang]})</span>', a["_html"])
                        # the ↗ glued to the last word (a word joiner, U+2060, then the icon), both out of the link's
                        # name (aria-hidden: screen readers and voice control get its words alone)
                        self.assertRegex(a["_html"], r'\S<span aria-hidden="true">&#8288;<svg class="icon [^"]*"[^>]*>'
                                                     r'<use href="#i-arrow-up-right"/></svg></span>')
                        # the link alone in a block with a margin above (with a mouse the link is inline: a margin
                        # on the link itself would do nothing, and its focus ring would cross the sentence)
                        at = c.index(f'href="{TEST_LISTING}"')
                        self.assertRegex(c[:at], r'<span class="mt-2 block"><a class="[^"]*"\s*$')
                        tail = c[c.index("</a>", at):]
                        self.assertTrue(tail.startswith("</a></span>"), tail[:80])
                        # on paper only: the address on its own line under the link (a block, hidden on screen), its
                        # https:// left out, in pieces that each end at a "/" — a printed line never breaks at one of
                        # its own hyphens ("our-test-" / "group/")
                        m = PRINTED.match(tail[len("</a></span>"):].lstrip())
                        self.assertIsNotNone(m, tail[:300])
                        self.assertIn("hidden", m.group(1).split())
                        pieces = PIECE.findall(m.group(2))
                        self.assertEqual([t for _, t in pieces], ["directory.example.org/", "meetings/", "our-test-group/"])
                        for cls, _ in pieces:
                            self.assertIn("inline-block", cls.split())
                        self.assertEqual(len(PRINTED.findall(c)), 1)
                # where in each card: under the committee meeting's tips; at the Grapevine Meeting's foot, after "The
                # same Google Meet room"
                self.assertLess(committee.index(COMMITTEE["committee.meeting.tip_lang"][lang]), committee.index(TEST_LISTING))
                same = COMMITTEE["committee.gvmeeting.same_room"][lang].replace("{platform}", "Google Meet")
                self.assertLess(series.index(same), series.index(TEST_LISTING))
                # each in its own section
                c_at, g_at = page.index('id="committee-meeting"'), page.index('id="grapevine-meeting"')
                first, second = [m.start() for m in re.finditer(re.escape(f'href="{TEST_LISTING}"'), page)]
                self.assertTrue(c_at < first < g_at < second)

    def test_without_the_grapevine_meeting_one_meeting(self):
        """The Grapevine Meeting turned off (enabled: false — or gone, or no date to come): no section of its own, and
        the committee meeting's card says "This meeting is also listed …", never a Grapevine Meeting the page lacks."""
        p = self.pages(series=False)
        for url, lang in (("/meetings/", "en"), ("/es/meetings/", "es")):
            page = p[url]
            with self.subTest(url=url):
                self.assertNotIn('id="grapevine-meeting"', page)
                self.assertNotIn("cm-series-join", page)
                (a,) = links_to(page, TEST_LISTING)
                shown = words(card(page, "cm-join card"))
                self.assertIn(COMMITTEE["committee.meeting.oiaa_text"][lang], shown)
                self.assertNotIn(COMMITTEE["committee.meeting.oiaa_text_both"][lang], shown)
                self.assertNotIn(COMMITTEE["committee.gvmeeting.oiaa_text"][lang], page)

    def test_no_listing_no_line(self):
        p = self.pages("")
        with_it = self.pages()
        for url, lang in (("/meetings/", "en"), ("/es/meetings/", "es")):
            page = p[url]
            with self.subTest(url=url):
                self.assertNotIn("OIAA", page)
                self.assertNotIn("directory.example.org", page)
                for k in ("committee.meeting.oiaa_text", "committee.meeting.oiaa_text_both", "committee.gvmeeting.oiaa_text"):
                    self.assertNotIn(COMMITTEE[k][lang], page)
                # the rest of both cards as with it
                for cls, key in (("cm-join card", "committee.meeting.oiaa_text_both"),
                                 ("cm-series-join card", "committee.gvmeeting.oiaa_text")):
                    shown = words(without_printed(card(with_it[url], cls)))
                    for s in (COMMITTEE[key][lang], COMMITTEE["committee.meeting.oiaa_link"][lang],
                              f'({COMMON["common.external"][lang]})'):
                        shown = shown.replace(s, "")
                    self.assertEqual(re.sub(r"\s+", " ", shown).strip(), words(card(page, cls)))


# ------------------------------------------------------------------------------------------------ the committee's file
class RealSettings(unittest.TestCase):
    """The committee's config/site.yml and its guide as they are — left to the Code check (scripts/ops/gate_tests.py
    CONTENT_TESTS): the tests above never read them."""

    def test_our_listing(self):
        m = yaml.safe_load(read("config", "site.yml"))["meeting"]
        self.assertEqual(m["oiaa_listing"], LISTING)
        self.assertEqual(run_js(self, "out(filters.cmOiaa(input))", data=m), LISTING, "used as it is written")

    def test_the_guide_documents_it(self):
        guide = read("how-to", "settings.md")
        row = next((ln for ln in guide.splitlines() if ln.startswith("| `oiaa_listing`")), "")
        self.assertIn(LISTING, row)
        self.assertIn("/meetings/", row)
        self.assertIn("OIAA", row)
