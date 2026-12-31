"""Round 64 · the committee's e-mails on /bulletin/, the data part (scripts/sync/group_emails.py → build_data →
data/site/group_emails.json, with config/site.yml links.google_group and sources.group_emails). The owner, December 31,
2026: "similar to areas email on bulletin page, can you do commitee mails from google groups?" (The pages:
tests/test_r64_group_mail_pages.py.)

The fixture tests/fixtures/group_emails/group.html is a MADE-UP page in the form of a public Google Group's page as read
on 2026-12-31: the group, the people, the addresses, the subjects and the ids are invented (a real page is never saved
here: it names people). `page()` writes others of the same form. No test asks the network for anything.

  * Address     — the group of the settings' address (/g/…, a Google Workspace group's /a/<domain>/g/…, "/u/1", capitals,
                  pasted without https://), and the only links an e-mail may have: a conversation of a Google Group
  * Literal     — read_js reads a JavaScript literal (both quotes, every escape, emoji halves, empty places, unquoted
                  names) and never anything that would have to be run
  * Page        — the fixture: the ordinary list and the pinned posts; quotes, "&", "<", emoji and line breaks in a
                  subject; more fields are fine; the day is the Central one (11:30 PM; both clock changes)
  * NotBelieved — what is not the group's page: a sign-in page, a closed group, another group's list, a row in another
                  form, the data and the rows not naming the same conversations, a count without a list; a block of
                  data written into a subject or a description is never read
  * Keeping     — it accumulates; an e-mail kept keeps its first_seen, its day and its time though a reply moves
                  Google's; deleted in the group = gone (the page lists all, or reaches back to it), older than the
                  page = stays, a pinned post never makes the page look longer; the group's address changed; the cap
  * Emptied     — a good page that lists none: nothing goes until a read 12 hours later says the same; a sudden drop
                  from a long list is held back by common.save_raw's guard; an empty group on the first read is fine
  * Failures    — a failed request, a page not believed, a wrong address: nothing is deleted, ok=false with the reason
  * SwitchedOff — no address, or read: false: no request, the e-mails found before stay
  * Request     — ONE request, robots.txt respected, no retry, the bot's User-Agent; where the answer came from
  * Privacy     — the sender's name, picture and account, the snippet and every e-mail address: in no file, no log line,
                  no dry run, no error — of a good page and of one not believed; an "@" alone ("Tonight @ 7:30 PM") is a
                  subject's own and stays
  * SiteFile    — build_data: newest first by the time sent, "New" for 7 days (Central), a link that is not a Google
                  Group's left out and noted; the registers
  * WhatsNew    — one entry per e-mail: source "committee", never translated, its news time the time it was sent (never
                  after now); kept while the raw file cannot be read
  * WholeBuild  — build_data.main on a data/raw of the test's own: the file, its count, its /status/ row, What's New;
                  the last build's file kept when the builder fails
  * Wiring      — run_all (its --help too), push_modules, the issue's advice (the group closed, the page changed, or Google
                  refusing the robot)
  * Docs        — config/site.yml's settings, and the guides: what the settings do, the source and its file, the owner's
                  questions in plain words (how to take one off, one waiting under Pending, how to stop it), the numbers
                  of sources and data files they give (the committee's file and documentation: scripts/ops/gate_tests.py
                  CONTENT_TESTS)

    python -m unittest tests.test_r64_group_mail -v
"""
from __future__ import annotations

import html as htmlmod
import io
import json
import logging
import os
import re
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from scripts.sync import build_data as B  # noqa: E402
from scripts.sync import common, run_all  # noqa: E402
from scripts.sync import group_emails as G  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "group_emails" / "group.html"
NAME = "harbor-lights.news_test"
URL = f"https://groups.google.com/g/{NAME}"
GROUP = G.Group(NAME)
AT = "2026-12-31T09:00:00Z"
# what the fixture page holds that must never leave it (PRIVACY)
SECRETS = ("Marisol", "Fixture-", "pictures.example", "PICTURE", "20000000000000000000", "snippet", "@", "Read this first",
           "Harbor Lights desk")


def fixture() -> str:
    return FIXTURE.read_text(encoding="utf-8")


def secs(iso: str) -> int:
    return int(datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp())


def mail(cid: str, subject: str = "", sent: str = "2026-12-20T18:00:00Z", pinned: bool = False, messages: int = 1,
         href: str | None = None, tail: tuple = ()) -> dict:
    """One made-up conversation for page()."""
    return {"id": cid, "subject": subject or f"E-mail {cid}", "sent": sent, "pinned": pinned, "messages": messages,
            "href": href, "tail": tail}


def many(n: int, last: str = "2026-12-20T18:00:00Z", first: int = 0) -> list[dict]:
    """n e-mails, one a day, the newest (`last`) first: ids mail-000 … — `first`: the number of the newest one."""
    top = datetime.fromisoformat(last.replace("Z", "+00:00"))
    return [mail(f"mail-{first + k:03d}", sent=common.to_iso(top - timedelta(days=k))) for k in range(n)]


def js(v) -> str:
    """A value as Google writes it in its data blocks."""
    s = json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    for c, e in (("&", "\\u0026"), ("<", "\\u003c"), (">", "\\u003e"), ("=", "\\u003d")):
        s = s.replace(c, e)
    return s


def data_row(m: dict, key: str) -> list:
    at = secs(m["sent"])
    return [[key, m["id"], m["subject"], "a snippet", [at, 354000000], [at - 140], m["messages"], int(m["pinned"]), 0,
             [[["Marisol Fixture-7", "//pictures.example/a-/PICTURE7", None, "200000000000000000007"]], 1], 1, 0, 2,
             *m["tail"]], [key, m["id"], 0, 0, 0]]


def html_row(m: dict, group: str) -> str:
    href = m["href"] or f"./{group}/c/{m['id']}"
    e = htmlmod.escape
    return (f'<div role="row" data-rowid="{m["id"]}"><div data-rowid="{m["id"]}"><a href="{href}"><span>Marisol Fixture-7</span></a>'
            f'<a href="{href}"><span>{e(m["subject"])}</span><div>a snippet</div></a></div></div>')


def lists(*docs: tuple[str, str]) -> str:
    return "\n".join(f"<script class=\"{k}\">AF_initDataCallback({{key: '{k}', hash: '9', data:{d}, sideChannel: {{}}}});</script>"
                     for k, d in docs)


def page(mails: list[dict], total: int | None = None, more: str | None = None, shown: list[dict] | None = None,
         address: str = f"{NAME}@googlegroups.com", group: str = f"g/{NAME}", scripts: str | None = None) -> str:
    """The fixture page with these conversations instead of its own: `total` = how many the group says it has (those
    given), `more` = the next page's mark, `shown` = the rows drawn in the HTML (the same ones, the pinned first)."""
    key = "100000000000000000001"
    total = len(mails) if total is None else total
    pinned, ordinary = [m for m in mails if m["pinned"]], [m for m in mails if not m["pinned"]]

    def doc(rows: list[dict], mark: str | None = None) -> str:
        return js([[key, address], total, *([[data_row(m, key) for m in rows]] if rows else []), *([mark] if mark else [])])
    if scripts is None:
        scripts = lists(("ds:8", doc(pinned)), ("ds:7", doc(ordinary, more)))
    out = re.sub(r"(?s)(<!-- rows -->).*(<!-- /rows -->)",
                 lambda m: m[1] + "".join(html_row(x, group) for x in (pinned + ordinary if shown is None else shown)) + m[2], fixture())
    return re.sub(r"(?s)(<!-- lists -->).*(<!-- /lists -->)", lambda m: m[1] + scripts + m[2], out)


def parse(html: str | None, group: G.Group = GROUP, now: str = AT) -> dict:
    return G.parse_group(html, group, common.parse_iso(now))


def subjects(doc: dict) -> list[str]:
    return [i["title"] for i in doc["items"]]


# =========================================================================== the group's address
class Address(unittest.TestCase):
    def test_the_group_of_the_settings_address(self):
        for url in (URL, URL + "/", URL + "/about", URL + "?hl=es", "http://groups.google.com/g/" + NAME, f"  {URL} ",
                    "groups.google.com/g/" + NAME, URL.replace("harbor", "Harbor").replace("test", "TEST"),
                    f"https://groups.google.com/u/1/g/{NAME}", f"{URL}/c/aB3-dEf_Gh1"):
            with self.subTest(url=url):
                self.assertEqual(G.group_of(url), GROUP)
        self.assertEqual((GROUP.key, GROUP.url, GROUP.address), (NAME, URL, f"{NAME}@googlegroups.com"))
        work = G.group_of("https://groups.google.com/a/Example.ORG/g/News")
        self.assertEqual((work.key, work.url, work.address), ("example.org/news", "https://groups.google.com/a/example.org/g/news",
                                                              "news@example.org"))
        self.assertEqual(G.group_of("https://groups.google.com/u/2/a/example.org/g/news"), work)
        self.assertEqual(G.email_id(work, "aB3-dEf_Gh1"), "gmail-group:example.org/news/aB3-dEf_Gh1")

    def test_what_is_no_group(self):
        for url in (None, "", " ", "/g/news", "https://groups.google.com/", "https://groups.google.com/g/", "http://[::1",
                    "https://groups.google.com.example.org/g/news", "https://groups.io/g/news", "ftp://groups.google.com/g/news",
                    "https://groups.google.com:8443/g/news", f"{NAME}@googlegroups.com", "https://groups.google.com/g/<b>",
                    "https://groups.google.com/forum/#!forum/news", 65):
            with self.subTest(url=url):
                self.assertIsNone(G.group_of(url))

    def test_the_link_of_an_email(self):
        want = f"{URL}/c/aB3-dEf_Gh1"
        for href in (f"./g/{NAME}/c/aB3-dEf_Gh1", want, f"/g/{NAME.upper()}/c/aB3-dEf_Gh1", want + "?utm=1#top", want + "/"):
            self.assertEqual(G.email_url(href), want, href)
        self.assertEqual(G.email_url("https://groups.google.com/a/example.org/g/news/c/aB3-dEf_Gh1"),
                         "https://groups.google.com/a/example.org/g/news/c/aB3-dEf_Gh1")
        for href in (None, "", URL, URL + "/about", "https://example.org/g/news/c/aB3-dEf_Gh1", "javascript:alert(1)",
                     f"{URL}/c/", f"{URL}/c/aB3-dEf_Gh1/m/xyz", f"{URL}/c/<b>", "http://[::1"):
            self.assertIsNone(G.email_url(href), href)


# =========================================================================== a JavaScript literal
class Literal(unittest.TestCase):
    def read(self, text: str):
        return G.read_js(text)[0]

    def test_values(self):
        for text, want in (("[1,-2.5,3e2]", [1, -2.5, 300.0]), ("[null,true,false,undefined]", [None, True, False, None]),
                           ("[,1,,2,]", [None, 1, None, 2]), ("[]", []), (" [ [ ] , { } ] ", [[], {}]),
                           ("{key: 'ds:7', hash: '9', data:[7],errorHasStatus: true,}",
                            {"key": "ds:7", "hash": "9", "data": [7], "errorHasStatus": True}),
                           ("{\"a b\": 1, 2: 'x'}", {"a b": 1, "2": "x"})):
            with self.subTest(text=text):
                self.assertEqual(self.read(text), want)

    def test_text(self):
        for text, want in ((r'"Dates \u0026 Updates \x3c2027\x3e"', "Dates & Updates <2027>"),
                           (r'"\ud83c\udf47 and \u{1F347}"', "🍇 and 🍇"), (r'"half \ud83c only"', "half \ufffd only"),
                           (r'"say \"hi\" \\ it\'s"', 'say "hi" \\ it\'s'), (r"'it\'s \"so\"'", "it's \"so\""),
                           (r'"a\nb\tc\/d\0"', "a\nb\tc/d\0"), ('"a\\\nb"', "ab"), ('"Viña 🍇"', "Viña 🍇"),
                           ('"], sideChannel: {}});"', "], sideChannel: {}});")):
            with self.subTest(text=text):
                self.assertEqual(self.read(text), want)

    def test_where_it_ends(self):
        text = "x([1,[2]], {a: 1})"
        self.assertEqual(G.read_js(text, 2), ([1, [2]], 9))

    def test_nothing_is_run(self):
        for text in ("alert(1)", "[alert(1)]", "function(){return [1]}", "[1", "{a: 1", "[1 2]", "{a 1}", "{[1]: 2}", '"open', "",
                     "[new Date()]", "`x`", "[" * 200 + "]" * 200, r'"\u{110000}"'):
            with self.subTest(text=text[:30]), self.assertRaises(ValueError):
                self.read(text)


# =========================================================================== the page
class Page(unittest.TestCase):
    def test_the_fixture(self):
        found = parse(fixture())
        self.assertIsNone(found["problem"])
        self.assertEqual(found["rows"], [
            {"id": "PiNnEd_2026", "title": "Welcome: how this list works", "sent": "2026-01-06T18:00:00Z", "pinned": True},
            {"id": "aB3-dEf_Gh1", "title": 'Harbor Lights: "January" Dates & Updates <2027>', "sent": "2026-12-30T19:59:20Z",
             "pinned": False},
            {"id": "nIgHt11Pm30", "title": "Late news 🍇", "sent": "2026-12-23T05:30:00Z", "pinned": False},
            {"id": "rEpLiEd_0nE", "title": "Re-opening of the reading room", "sent": "2026-12-01T20:00:00Z", "pinned": False}],
            "the page's order, the pinned post first")
        self.assertEqual((found["total"], found["complete"], found["reach"]), (4, True, "2026-12-01T20:00:00Z"))

    def test_only_four_things_are_taken(self):
        for r in parse(fixture())["rows"]:
            self.assertEqual(set(r), {"id", "title", "sent", "pinned"})

    def test_page_writes_the_same_form(self):
        """This file's page() and the fixture agree: the fixture's own conversations, written by page()."""
        rows = [mail(r["id"], r["title"], r["sent"], r["pinned"]) for r in parse(fixture())["rows"]]
        self.assertEqual(parse(page(rows)), parse(fixture()))

    def test_subjects_as_written(self):
        for subject, want in (('Say "yes" & <b>come</b> – it\'s free', 'Say "yes" & <b>come</b> – it\'s free'),
                              ("Two\nlines\tand  spaces\u00a0here ", "Two lines and spaces here"),
                              ("Dates &notes &amp; &copy", "Dates &notes &amp; &copy"),            # (plain text: no entity)
                              ("Family 👨‍👩‍👧 and 🍇", "Family 👨‍👩‍👧 and 🍇"),                          # (joined emoji stay joined)
                              ("\u202eback\u202c zero\u200bwidth\u0007", "back zerowidth"),
                              ("¿Preguntas? La Viña", "¿Preguntas? La Viña"),
                              ("Write to desk@harbor-lights.example today", "Write to … today"),
                              ("Meeting tonight @ 7:30 PM, follow @harborlights", "Meeting tonight @ 7:30 PM, follow @harborlights"),
                              ("</script><script>alert(1)</script>", "</script><script>alert(1)</script>"),
                              (r"C:\new \u0041", r"C:\new \u0041")):
            with self.subTest(subject=subject):
                found = parse(page([mail("aB3-dEf_Gh1", subject)]))
                self.assertIsNone(found["problem"])
                self.assertEqual(found["rows"][0]["title"], want)

    def test_the_central_day(self):
        for sent, day in (("2026-12-31T05:30:00Z", "2026-12-30"),       # 11:30 PM CST
                          ("2026-12-31T06:00:00Z", "2026-12-31"),       # midnight
                          ("2026-07-02T04:30:00Z", "2026-07-01"),       # 11:30 PM CDT
                          ("2026-03-08T05:59:59Z", "2026-03-07"),       # the night the clocks go forward: 11:59:59 PM CST
                          ("2026-03-09T04:59:59Z", "2026-03-08"),       # … and that day's own end, CDT
                          ("2026-11-01T04:30:00Z", "2026-10-31"),       # the night they go back: 11:30 PM CDT
                          ("2026-11-02T05:30:00Z", "2026-11-01")):      # … and that day's own 11:30 PM, CST
            with self.subTest(sent=sent):
                row = parse(page([mail("aB3-dEf_Gh1", sent=sent)]))["rows"][0]
                it = G.to_item(row, GROUP)
                self.assertEqual((it["date"], it["extra"]), (day, {"sent": sent}))

    def test_the_kept_title_is_the_subject_as_written(self):
        """to_item keeps the subject tidy_title gave: make_item reads entities in a title ("&notes" would be "¬es")."""
        for subject in ("&notes for Sunday", "Dates &amp; Updates", "&lt;b&gt; &copy; 2027"):
            with self.subTest(subject=subject):
                row = parse(page([mail("aB3-dEf_Gh1", subject)]))["rows"][0]
                self.assertEqual(G.to_item(row, GROUP)["title"], subject)

    def test_more_fields_are_fine(self):
        found = parse(page([mail("aB3-dEf_Gh1", tail=([[0], 0, [2], [0]], None, "x", "", {"new": 1}, [[], []]))]))
        self.assertEqual([r["id"] for r in found["rows"]], ["aB3-dEf_Gh1"])
        # … and a row as short as what is read
        short = lists(("ds:21", js([["1", GROUP.address], 1, [[["1", "aB3-dEf_Gh1", "Short", None, [secs(AT)]]]]])))
        found = parse(page([mail("aB3-dEf_Gh1")], scripts=short))
        self.assertEqual((found["problem"], found["rows"][0]["title"], found["rows"][0]["pinned"]), (None, "Short", False),
                         "whatever the block is called")

    def test_a_full_page(self):
        found = parse(page([mail("PiNnEd_2026", sent="2026-01-06T18:00:00Z", pinned=True), *many(30)], total=57, more="CNeLzKek/x"))
        self.assertEqual((len(found["rows"]), found["total"], found["complete"]), (31, 57, False))
        self.assertEqual(found["reach"], "2026-11-21T18:00:00Z", "the oldest ORDINARY row: 29 days before the newest")
        # the list ends exactly at 30 / a count that lags behind a deletion
        self.assertTrue(parse(page(many(30)))["complete"])
        self.assertFalse(parse(page(many(30), more="x"))["complete"])
        self.assertFalse(parse(page(many(3), total=4))["complete"])

    def test_a_pinned_post_listed_twice_counts_once(self):
        pin = mail("PiNnEd_2026", sent="2026-12-19T18:00:00Z", pinned=True)
        both = lists(("ds:8", js([["1", GROUP.address], 2, [data_row(pin, "1")]])),
                     ("ds:7", js([["1", GROUP.address], 2, [data_row(mail("mail-000"), "1"), data_row({**pin, "pinned": False}, "1")]])))
        found = parse(page([], shown=[pin, mail("mail-000"), pin], scripts=both))
        self.assertEqual([(r["id"], r["pinned"]) for r in found["rows"]], [("PiNnEd_2026", True), ("mail-000", False)])
        self.assertTrue(found["complete"])

    def test_an_order_that_says_nothing(self):
        found = parse(page([mail("mail-old", sent="2026-02-01T12:00:00Z"), *many(29)], total=80, more="x"))
        self.assertIsNone(found["reach"], "not newest first (a pinned post not marked as one?): how far back it goes is not known")

    def test_a_workspace_group(self):
        work = G.Group("news", "example.org")
        html = page([mail("aB3-dEf_Gh1")], address="News@Example.org", group="a/example.org/g/news")
        self.assertEqual([r["id"] for r in parse(html, work)["rows"]], ["aB3-dEf_Gh1"])
        self.assertIn("another group", parse(html, G.Group("news"))["problem"])

    def test_an_empty_group(self):
        for scripts in (None, lists(("ds:7", js([["1", GROUP.address], 0, []]))), lists(("ds:7", js([["1", GROUP.address], 0, None])))):
            found = parse(page([], scripts=scripts))
            self.assertEqual((found["problem"], found["rows"], found["total"], found["complete"]), (None, [], 0, True))


class NotBelieved(unittest.TestCase):
    def problem(self, html: str | None, group: G.Group = GROUP) -> str:
        found = parse(html, group)
        self.assertEqual((found["rows"], found["complete"], found["reach"]), ([], False, None), "no row of a page not believed")
        self.assertIsNotNone(found["problem"])
        return found["problem"]

    def test_not_the_groups_page(self):
        for html in (None, "", "<html><body><h1>Sign in</h1></body></html>", "{}", page([], scripts=""),
                     page([], scripts="<script>AF_initDataCallback({key: 'ds:7',  data:[7],errorHasStatus: true,});</script>")):
            self.assertIn("does not show the group's conversations", self.problem(html))
        self.assertIn("another group", self.problem(fixture(), G.Group("another-group")))
        self.assertIn("another group", self.problem(fixture(), G.Group(NAME, "example.org")))

    def test_the_data_and_the_rows_must_agree(self):
        two = many(2)
        for html, what in ((page(two, shown=two[:1]), "a row missing"), (page(two[:1], shown=two), "a row too many"),
                           (page(two, shown=[]), "no rows"), (page([], shown=two), "rows without data"),
                           (page([mail("mail-000", href=f"./g/{NAME}/t/mail-000")]), "its link in another form"),
                           (page([mail("mail-000", href="./g/other/c/mail-000")]), "a link to another group"),
                           (page([mail("mail-000", href=f"./g/{NAME}/c/mail-999")]), "a link to another conversation")):
            with self.subTest(what=what):
                self.assertIn("does not agree with itself", self.problem(html))

    def test_a_row_in_another_form(self):
        good = data_row(mail("aB3-dEf_Gh1"), "1")
        for at, value in ((1, None), (1, "a b"), (1, 7), (2, ["x"]), (3, 5), (4, None), (4, secs(AT)), (4, []), (4, ["1798660760"]),
                          (4, [secs(AT) * 1000]), (4, [0]), (4, [True]), (4, [secs("2027-01-02T09:00:00Z")])):
            row = [list(good[0]), good[1]]
            row[0][at] = value
            with self.subTest(at=at, value=value):
                html = page([mail("aB3-dEf_Gh1")], scripts=lists(("ds:7", js([["1", GROUP.address], 1, [row]]))))
                self.assertIn("not in the form the site can read", self.problem(html))
        # a field put in before the subject: the sender's name can never pass for a subject
        moved = [[*good[0][:2], "Marisol Fixture-7", *good[0][2:]], good[1]]
        self.assertIn("not in the form", self.problem(page([mail("aB3-dEf_Gh1")], scripts=lists(("ds:7", js([["1", GROUP.address], 1, [moved]]))))))
        for entry in (None, "x", [], [[]], 5):
            self.problem(page([mail("aB3-dEf_Gh1")], scripts=lists(("ds:7", js([["1", GROUP.address], 1, [entry]])))))

    def test_a_count_without_a_list(self):
        self.assertIn("has 12 conversation(s) but lists none", self.problem(page([], total=12)))

    def test_a_block_written_in_a_text_is_never_read(self):
        """Google's scripts begin with the call; a subject or a description that quotes one is only text."""
        fake = ("AF_initDataCallback({key: 'ds:7', data:[[\"1\",\"" + GROUP.address + "\"],1,[[[\"1\",\"fAkE_eMaIl1\",\"Fake\",\"\","
                + f"[{secs(AT)}]]]]]}});")
        found = parse(page([mail("aB3-dEf_Gh1", fake)]))
        self.assertEqual([r["id"] for r in found["rows"]], ["aB3-dEf_Gh1"])
        self.assertIn("fAkE_eMaIl1", found["rows"][0]["title"])
        self.assertIn("does not show", self.problem(page([], scripts=f"<script>var a = 1; {fake}</script><pre>{fake}</pre>")))


# =========================================================================== keeping them
class TempRaw(unittest.TestCase):
    """A data/raw of the test's own and the settings given."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gv-r64-mail-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        (self.tmp / "raw").mkdir()
        self.cfg = {"links": {"google_group": URL}, "sources": {"group_emails": {"read": True, "show": 10},
                                                                "crawler": {"user_agent": "TestBot/1.0"}}}
        for p in (mock.patch.object(common, "RAW_DIR", self.tmp / "raw"), mock.patch.object(G, "load_config", lambda: self.cfg)):
            p.start()
            self.addCleanup(p.stop)
        self.fetched: list[str] = []

    def run_with(self, html: str | None, at: str = AT, why: str = "no answer from groups.google.com") -> dict:
        def fetch(url, ua):
            self.fetched.append(url)
            self.assertEqual(ua, "TestBot/1.0", "the committee bot's own User-Agent")
            return (html, None) if html is not None else (None, why)
        with mock.patch.object(G, "fetch", fetch), mock.patch.object(common, "now_iso", return_value=at), \
                mock.patch.object(G, "now_iso", return_value=at):
            G.main([])
        return json.loads((self.tmp / "raw" / "group_emails.json").read_text(encoding="utf-8"))

    def ids(self, env: dict) -> list[str]:
        return [i["id"].rsplit("/", 1)[1] for i in env["items"]]


class Keeping(TempRaw):
    def test_the_first_read(self):
        env = self.run_with(fixture())
        self.assertEqual(self.fetched, [URL], "the group's own page, once")
        self.assertTrue(env["ok"])
        self.assertEqual(env["stats"], {"listed": 4, "new": 4, "deleted": 0, "kept": 4})
        self.assertEqual(self.ids(env), ["aB3-dEf_Gh1", "nIgHt11Pm30", "rEpLiEd_0nE", "PiNnEd_2026"], "newest first")
        it = env["items"][1]
        self.assertEqual({k: v for k, v in it.items() if k != "last_seen"}, {
            "id": f"gmail-group:{NAME}/nIgHt11Pm30", "source": "committee", "kind": "email", "url": f"{URL}/c/nIgHt11Pm30",
            "title": "Late news 🍇", "summary": "", "lang": "en", "date": "2026-12-22", "first_seen": AT, "image": None, "tags": [],
            "category": None, "status": "ok", "extra": {"sent": "2026-12-23T05:30:00Z"}}, "11:30 PM on December 22, Central")

    def test_it_accumulates(self):
        self.run_with(page(many(30), total=30))
        # ten more e-mails since: the page lists the newest 30 of 40, the ten oldest are beyond it
        new = many(10, last="2026-12-30T18:00:00Z", first=100)
        env = self.run_with(page([*new, *many(20)], total=40, more="x"), at="2026-12-31T21:00:00Z")
        self.assertEqual(env["stats"], {"listed": 30, "new": 10, "deleted": 0, "kept": 40})
        self.assertEqual(self.ids(env), [m["id"] for m in [*new, *many(30)]])
        self.assertEqual({i["first_seen"] for i in env["items"][:10]}, {"2026-12-31T21:00:00Z"})
        self.assertEqual({i["first_seen"] for i in env["items"][10:]}, {AT})

    def test_a_reply_moves_googles_time_not_ours(self):
        self.run_with(page(many(3)))
        moved = mail("mail-002", sent="2026-12-29T15:00:00Z", messages=2)
        env = self.run_with(page([moved, *many(2)]), at="2026-12-31T21:00:00Z")
        old = next(i for i in env["items"] if i["id"].endswith("/mail-002"))
        self.assertEqual((old["date"], old["extra"], old["first_seen"]), ("2026-12-18", {"sent": "2026-12-18T18:00:00Z"}, AT))
        self.assertEqual(self.ids(env), ["mail-000", "mail-001", "mail-002"], "in its own place")

    def test_a_hand_edit_without_the_time_gets_it_back(self):
        env = self.run_with(page(many(1)))
        env["items"][0].update({"extra": {"sent": "yesterday"}, "date": None})
        (self.tmp / "raw" / "group_emails.json").write_text(json.dumps(env), encoding="utf-8")
        it = self.run_with(page(many(1)))["items"][0]
        self.assertEqual((it["date"], it["extra"]), ("2026-12-20", {"sent": "2026-12-20T18:00:00Z"}))

    def test_deleted_in_the_group(self):
        self.run_with(page(many(4)))
        env = self.run_with(page([m for m in many(4) if m["id"] not in ("mail-001", "mail-003")]), at="2026-12-31T21:00:00Z")
        self.assertTrue(env["ok"])
        self.assertEqual(self.ids(env), ["mail-000", "mail-002"], "gone at once — the page lists every one there is")
        self.assertEqual(env["stats"], {"listed": 2, "new": 0, "deleted": 2, "kept": 2})
        self.assertEqual(env["changes"], {"added": 0, "removed": 2, "held": 0})

    def test_the_page_reaches_back_to_it_or_not(self):
        """A page that does not list all (30 of 40): one missing between its rows is deleted, one older than them stays."""
        self.run_with(page(many(40), total=40))
        rows = [m for m in many(31) if m["id"] != "mail-007"]
        env = self.run_with(page(rows, total=39, more="x"), at="2026-12-31T21:00:00Z")
        self.assertEqual(env["stats"], {"listed": 30, "new": 0, "deleted": 1, "kept": 39})
        self.assertNotIn("mail-007", self.ids(env))
        self.assertEqual(self.ids(env)[-9:], [f"mail-{n:03d}" for n in range(31, 40)], "older than the page's oldest row")
        # the oldest of the page deleted: the next row comes up in its place, so the page reaches back beyond it
        rows = [m for m in many(32) if m["id"] not in ("mail-007", "mail-030")]
        env = self.run_with(page(rows, total=38, more="x"), at="2026-12-31T22:00:00Z")
        self.assertEqual((env["stats"]["deleted"], "mail-030" in self.ids(env)), (1, False))

    def test_a_pinned_post_does_not_reach_back(self):
        self.run_with(page(many(40), total=40))
        pin = mail("mail-039", sent=many(40)[-1]["sent"], pinned=True)
        env = self.run_with(page([pin, *many(30)], total=40, more="x"), at="2026-12-31T21:00:00Z")
        self.assertEqual((env["stats"]["deleted"], len(env["items"])), (0, 40),
                         "the oldest e-mail pinned on top: those between it and the page's rows are not deleted")

    def test_a_page_that_is_not_newest_first(self):
        self.run_with(page(many(40), total=40))
        rows = [many(40)[39], *many(30)[1:]]                    # (an old one on top without a pin's mark, mail-000 missing)
        env = self.run_with(page(rows, total=39, more="x"), at="2026-12-31T21:00:00Z")
        self.assertEqual((env["ok"], len(env["items"]), env["stats"]["deleted"]), (True, 40, 0))
        self.assertIn("could not tell whether one was deleted", env["stats"]["warnings"][0])

    def test_the_groups_address_changed(self):
        self.run_with(page(many(12)))
        new = "https://groups.google.com/g/new-harbor"
        self.cfg["links"]["google_group"] = new
        # … nothing goes while the new group cannot be read
        env = self.run_with(None, at="2026-12-31T10:00:00Z")
        self.assertEqual((env["ok"], len(env["items"])), (False, 12))
        html = page([mail("nEw_gRoUp_1")], address="new-harbor@googlegroups.com", group="g/new-harbor")
        env = self.run_with(html, at="2026-12-31T21:00:00Z")
        self.assertEqual([i["url"] for i in env["items"]], [f"{new}/c/nEw_gRoUp_1"], "the old group's e-mails go: their links are dead")
        self.assertEqual(env["stats"], {"listed": 1, "new": 1, "deleted": 0, "kept": 1, "other_group": 12})
        self.assertNotIn("held", env, "on purpose: not held back as a sudden drop")
        # the same group in capitals, or with "/about" after it, is the same group
        self.cfg["links"]["google_group"] = "https://groups.google.com/g/New-Harbor/about"
        env = self.run_with(html, at="2026-12-31T22:00:00Z")
        self.assertEqual((env["stats"]["new"], len(env["items"]), self.fetched[-1]), (0, 1, new))

    def test_a_new_group_that_is_still_empty(self):
        self.run_with(page(many(3)))
        self.cfg["links"]["google_group"] = "https://groups.google.com/a/example.org/g/news"
        env = self.run_with(page([], address="news@example.org"), at="2026-12-31T21:00:00Z")
        self.assertEqual((env["ok"], env["items"], env["stats"]["other_group"]), (True, [], 3))

    def test_the_cap(self):
        top = datetime(2026, 6, 1, tzinfo=timezone.utc)
        prev = [{**G.to_item({"id": f"old-{n:04d}", "title": f"Old {n}", "sent": common.to_iso(top - timedelta(days=n))}, GROUP),
                 "first_seen": "2026-06-01T00:00:00Z"} for n in range(G.KEEP_MAX)]
        common.save_raw("group_emails", prev, ok=True)
        env = self.run_with(page(many(30), total=330, more="x"))
        self.assertEqual((len(env["items"]), env["stats"]["new"], env["stats"]["deleted"]), (G.KEEP_MAX, 30, 0))
        self.assertEqual(env["stats"]["warnings"], [f"30 oldest e-mail(s) left out — the site keeps the newest {G.KEEP_MAX}"])
        self.assertEqual((self.ids(env)[0], self.ids(env)[-1]), ("mail-000", "old-0269"))

    def test_an_email_without_a_subject(self):
        rows = many(2)
        rows[1]["subject"] = " \n"
        env = self.run_with(page(rows))
        self.assertEqual((self.ids(env), env["stats"]["listed"]), (["mail-000"], 2))
        self.assertEqual(env["stats"]["warnings"], ["1 e-mail(s) of the group without a subject — left out"])


class Emptied(TempRaw):
    def test_an_empty_group_on_the_first_read(self):
        env = self.run_with(page([]))
        self.assertEqual((env["ok"], env["items"], env["stats"]), (True, [], {"listed": 0, "new": 0, "deleted": 0, "kept": 0}))
        self.assertNotIn("empty_since", env)
        self.assertEqual(self.ids(self.run_with(page(many(1)), at="2027-01-01T09:00:00Z")), ["mail-000"])

    def test_the_only_email_deleted(self):
        self.run_with(page(many(1)))
        first = self.run_with(page([]), at="2026-12-31T18:00:00Z")
        self.assertEqual((first["ok"], len(first["items"]), first["empty_since"]), (False, 1, "2026-12-31T18:00:00Z"))
        self.assertIn("lists no e-mails, but the site has 1", first["error"])
        # the evening refresh, 5 hours later: too soon — and a request that fails in between changes nothing
        for html, at in ((page([]), "2026-12-31T23:00:00Z"), (None, "2027-01-01T01:00:00Z"), ("<html></html>", "2027-01-01T02:00:00Z")):
            env = self.run_with(html, at=at)
            self.assertEqual((env["ok"], len(env["items"]), env["empty_since"]), (False, 1, "2026-12-31T18:00:00Z"), at)
        env = self.run_with(page([]), at="2027-01-01T07:30:00Z")             # the nightly update
        self.assertEqual((env["ok"], env["items"], env["error"]), (True, [], None))
        self.assertEqual(env["stats"], {"listed": 0, "new": 0, "deleted": 1, "kept": 0})
        self.assertNotIn("empty_since", env)
        self.assertNotIn("held", env)

    def test_a_bad_moment_at_google(self):
        self.run_with(page(many(3)))
        self.run_with(page([]), at="2026-12-31T18:00:00Z")
        env = self.run_with(page(many(3)), at="2027-01-01T07:30:00Z")
        self.assertEqual((env["ok"], len(env["items"]), env["stats"]["deleted"]), (True, 3, 0))
        self.assertNotIn("empty_since", env, "forgotten: the next empty page starts its own 12 hours")
        self.assertFalse(self.run_with(page([]), at="2027-01-02T07:30:00Z")["ok"])

    def test_the_last_one_deleted_while_a_new_one_came(self):
        self.run_with(page(many(1)))
        env = self.run_with(page([mail("nEw_eMaIl_1", sent="2026-12-30T18:00:00Z")]), at="2026-12-31T18:00:00Z")
        self.assertEqual((env["ok"], self.ids(env), env["stats"]["deleted"]), (True, ["nEw_eMaIl_1"], 1))

    def test_a_sudden_drop_is_held_back(self):
        """Twelve e-mails, then a good page that says the group has two: common.save_raw's guard waits for a second look
        at least 12 hours later (a list of fewer than DROP_GUARD_MIN is small enough to lose some at once)."""
        self.run_with(page(many(12)))
        env = self.run_with(page(many(2)), at="2026-12-31T18:00:00Z")
        self.assertEqual((len(env["items"]), env["held"]["kept"], env["held"]["drop"]), (12, 10, True))
        env = self.run_with(page(many(2)), at="2027-01-01T07:30:00Z")
        self.assertEqual((self.ids(env), env["changes"]["removed"]), (["mail-000", "mail-001"], 10))
        self.assertNotIn("group_emails", common.DROP_GUARD_EXEMPT)


class Failures(TempRaw):
    def test_nothing_is_deleted(self):
        self.run_with(page(many(3)))
        for html, why in ((None, "fetch failed: no answer from groups.google.com"), ("<html><h1>Sign in</h1></html>", "does not show"),
                          (page(many(3), address="other@googlegroups.com"), "another group"),
                          (page(many(3), shown=many(1)), "does not agree with itself"), (page([], total=3), "lists none")):
            with self.subTest(why=why):
                env = self.run_with(html, at="2026-12-31T18:00:00Z")
                self.assertFalse(env["ok"])
                self.assertIn(why, env["error"])
                self.assertEqual((len(env["items"]), env["updated"], env["attempted"]), (3, AT, "2026-12-31T18:00:00Z"))
                self.assertEqual(env["stats"]["kept"], 3, "the last good read's figures")
                self.assertNotIn("held", env)
                self.assertNotIn("empty_since", env)

    def test_a_first_run_that_fails(self):
        env = self.run_with(None)
        self.assertEqual((env["ok"], env["items"]), (False, []))

    def test_an_address_that_is_no_group(self):
        self.run_with(page(many(3)))
        self.cfg["links"]["google_group"] = "https://groups.io/g/news"
        env = self.run_with(page(many(3)))
        self.assertEqual((env["ok"], len(env["items"]), len(self.fetched)), (False, 3, 1), "not asked, nothing lost")
        self.assertIn("links.google_group in config/site.yml is not the address of a Google Group", env["error"])

    def test_a_surprise_in_the_page(self):
        self.run_with(page(many(3)))
        with mock.patch.object(G, "parse_group", side_effect=RuntimeError("Marisol Fixture-7 <desk@harbor-lights.example>")):
            env = self.run_with(page(many(3)))
        self.assertEqual((env["ok"], len(env["items"]), env["error"]), (False, 3, "the group's page could not be read (RuntimeError)"),
                         "the kind of error only: its text could quote the page")

    def test_a_raw_file_that_cannot_be_read_is_left_alone(self):
        p = self.tmp / "raw" / "group_emails.json"
        p.write_text("{ not json", encoding="utf-8")
        with self.assertRaises(common.UnreadableRaw):
            self.run_with(page(many(3)))
        self.assertEqual((p.read_text(encoding="utf-8"), self.fetched), ("{ not json", []))


class SwitchedOff(TempRaw):
    def test_nothing_is_asked(self):
        self.run_with(page(many(3)))
        for change, why in (({"links": {"google_group": ""}}, "links.google_group is empty"), ({"links": {}}, "links.google_group is empty"),
                            ({"links": None}, "links.google_group is empty"),
                            ({"sources": {"group_emails": {"read": False}}}, "sources.group_emails.read is false")):
            with self.subTest(change=change), mock.patch.dict(self.cfg, change):
                env = self.run_with(page([]), at="2026-12-31T18:00:00Z")
                self.assertEqual((env["ok"], len(env["items"]), env["stats"]["disabled"]), (True, 3, True))
                self.assertIn(why + " in config/site.yml", env["stats"]["warnings"][0])
        self.assertEqual(len(self.fetched), 1, "no request but the first")
        # on again, and the first read fails: its own reason, never "is empty"
        env = self.run_with(None, at="2026-12-31T19:00:00Z")
        self.assertEqual((env["ok"], env["stats"]), (False, {"kept": 3}))

    def test_the_settings_as_written(self):
        def st(links, sources):
            got = G.settings({"links": links, "sources": sources})
            return got["group"], got["read"]
        self.assertEqual(st({"google_group": f" {URL} "}, {}), (GROUP, True), "read unless it says no")
        for v, want in ((True, True), (None, True), ("yes", True), (False, False), ("false", False), ("No", False), (0, False), ("off", False)):
            self.assertEqual(st({"google_group": URL}, {"group_emails": {"read": v}})[1], want, repr(v))
        self.assertEqual(st({"google_group": URL}, {"group_emails": "oops"}), (GROUP, True))
        self.assertEqual(st(None, None), (None, True))
        self.assertEqual(G.settings({})["url"], "")


# =========================================================================== one polite request
class FakeAnswer:
    def __init__(self, status: int, body: bytes, url: str = URL, length: int | None = None):
        self.status_code, self.body, self.url = status, body, url
        self.headers = {"Content-Type": "text/html; charset=utf-8", **({"Content-Length": str(length)} if length is not None else {})}
        self.closed = False

    def iter_content(self, chunk_size=1):
        yield self.body

    def close(self):
        self.closed = True


class Request(unittest.TestCase):
    def fetch(self, answer, failure: str | None = None):
        made: list[dict] = []

        class Session:
            last_failure = failure

            def __init__(self, **kw):
                made.append(kw)

            def get(self, url, **kw):
                made.append({"get": url, **kw})
                return answer
        with mock.patch.object(G, "PoliteSession", Session):
            return G.fetch(URL, "TestBot/1.0"), made

    def test_one_request_no_retry(self):
        (text, why), made = self.fetch(FakeAnswer(200, "Viña 🍇".encode()))
        self.assertEqual((text, why), ("Viña 🍇", None))
        self.assertEqual(made, [{"user_agent": "TestBot/1.0", "min_delay": 0.0, "respect_robots": True, "timeout": G.TIMEOUT, "retries": 1},
                                {"get": URL, "stream": True}], "one session, one request, robots.txt respected")

    def test_what_is_not_the_page(self):
        for answer, failure, want in (
                (FakeAnswer(503, b"busy"), None, "groups.google.com answered HTTP 503"),
                (None, "unreachable", "no answer from groups.google.com"),
                (None, "robots", "the robots.txt of groups.google.com does not allow it"),
                (None, "robots-unreachable", "the robots.txt of groups.google.com could not be read"),
                (FakeAnswer(200, b"x", length=G.MAX_BYTES + 1), None, "bigger than 5 MB"),
                (FakeAnswer(200, b"x", url="https://accounts.google.com/v3/signin?continue=x"), None, "the answer came from accounts.google.com"),
                (FakeAnswer(200, b"x", url="https://consent.google.com/ml?continue=x"), None, "the answer came from consent.google.com"),
                (FakeAnswer(200, b"x", url="https://groups.google.com/access-error?continue=x"), None, "does not open this group to visitors")):
            with self.subTest(want=want):
                (text, why), _ = self.fetch(answer, failure)
                self.assertIsNone(text)
                self.assertIn(want, why)
                self.assertTrue(answer is None or answer.closed, "its connection given back")

    def test_never_the_magazines_session(self):
        src = (ROOT / "scripts" / "sync" / "group_emails.py").read_text(encoding="utf-8")
        self.assertNotIn("shared_session", src)
        self.assertNotRegex(src, r"\beval\(|\bexec\(", "the page's scripts are read, never run")


# =========================================================================== privacy
class Privacy(TempRaw):
    """The hard rule: only the subject, the day and time, and the link of an e-mail ever leave the page."""

    def quiet(self, text: str, where: str) -> None:
        for s in SECRETS:
            self.assertNotIn(s, text, where)

    def logged(self, run) -> str:
        """What `run` writes to the module's and the pipeline's loggers — their quietest lines too —, and prints."""
        out = io.StringIO()
        h = logging.StreamHandler(out)
        names = [logging.getLogger(n) for n in ("group_emails", "common", "http", "build_data")]
        levels = [lg.level for lg in names]
        for lg in names:
            lg.addHandler(h)
            lg.setLevel(logging.DEBUG)
        try:
            with redirect_stdout(out):
                run()
        finally:
            for lg, level in zip(names, levels):
                lg.removeHandler(h)
                lg.setLevel(level)
        return out.getvalue()

    def test_the_fixture_has_what_must_stay_out(self):
        for s in SECRETS:
            self.assertIn(s, fixture(), "else these tests prove nothing")

    def test_the_raw_file_and_the_log(self):
        log = self.logged(lambda: self.run_with(fixture()))
        self.assertIn("the committee's e-mails: 4 on the group's page, 4 new", log)
        self.quiet(log, "the log")
        raw = (self.tmp / "raw" / "group_emails.json").read_text(encoding="utf-8")
        self.assertIn("Late news", raw)
        self.quiet(raw, "data/raw/group_emails.json")

    def test_a_page_not_believed(self):
        broken = fixture().replace('data-rowid="nIgHt11Pm30"', 'data-rowid="oThEr_iD_99"')
        moved = fixture().replace('"nIgHt11Pm30","Late news', '"nIgHt11Pm30","Marisol Fixture-2","Late news')
        for html in (broken, moved, fixture().replace("harbor-lights.news_test@", "other@")):
            log = self.logged(lambda h=html: self.run_with(h))
            env = json.loads((self.tmp / "raw" / "group_emails.json").read_text(encoding="utf-8"))
            self.assertEqual((env["ok"], env["items"]), (False, []))
            self.assertIn(env["error"], log)
            self.quiet(log + json.dumps(env, ensure_ascii=False), "a page not believed")

    def test_a_dry_run(self):
        saved = self.tmp / "page.html"
        saved.write_text(fixture(), encoding="utf-8")
        log = self.logged(lambda: G.main(["--dry-run", "--html", str(saved)]))
        self.assertIn("Late news", log)
        self.quiet(log, "--dry-run")
        self.assertFalse((self.tmp / "raw" / "group_emails.json").exists(), "nothing written")

    def test_an_address_in_a_subject(self):
        env = self.run_with(page([mail("aB3-dEf_Gh1", "Questions? desk@harbor-lights.example answers")]))
        self.assertEqual(subjects(env), ["Questions? … answers"])

    def nothing_private(self, doc: dict, where: str) -> None:
        """What is true of the site's two files (data/raw, data/site) whatever subjects the committee writes: no e-mail
        address (by the module's own rule, common.EMAIL_ADDRESS — never the bare sign "@"), and of an e-mail no snippet,
        no more than its time and no picture."""
        # (assertFalse: a failure never prints the address it found)
        self.assertFalse(common.EMAIL_ADDRESS.search(json.dumps(doc, ensure_ascii=False)), f"an e-mail address in {where}")
        for it in doc.get("items") or []:
            self.assertFalse(it.get("summary"), "never the snippet")
            self.assertLessEqual(set(it.get("extra") or {}), {"sent"})
            self.assertNotIn("googleusercontent", json.dumps({**it, "title": ""}), "never the sender's picture")

    def test_an_at_sign_alone_is_no_address(self):
        """"Committee Crash @ Grand Prairie Group" is a subject like any other: kept as written, and right for the check
        of the day's files below — these tests run before publishing (scripts/ops/gate_tests.py), so one that such a
        subject fails would hold back the next change of the code."""
        told = ["Grapevine Meeting tonight @ 7:30 PM Central", "Committee Crash @ Grand Prairie Group", "Follow @harborlights on Instagram",
                "Pictures: https://lh3.googleusercontent.com/x"]
        env = self.run_with(page([mail(f"mail-{n:03d}", s, f"2026-12-{20 - n}T18:00:00Z") for n, s in enumerate(told)]))
        site = B.build_group_emails(ctx_at(env["items"]))
        for doc, where in ((env, "the raw file"), (site, "the site file")):
            self.assertEqual(subjects(doc), told, where)
            self.nothing_private(doc, where)
        # … and the check does see what must not be there
        it = env["items"][0]
        for bad in ({**it, "title": "Write to desk@harbor-lights.example"}, {**it, "summary": "a snippet"},
                    {**it, "extra": {**it["extra"], "from": "Marisol"}}, {**it, "image": "https://lh3.googleusercontent.com/a-/x"}):
            with self.assertRaises(AssertionError):
                self.nothing_private({**env, "items": [bad]}, "a leak")

    def test_the_committed_files(self):
        """The site's own two files, as they are today: whatever the group's page says, the code above lets no address,
        name, picture or snippet through (a file that is missing or cannot be read is the build's to handle)."""
        for folder in ("raw", "site"):
            doc = common.read_json(ROOT / "data" / folder / "group_emails.json")
            if isinstance(doc, dict):
                self.nothing_private(doc, f"data/{folder}/group_emails.json")


# =========================================================================== build_data
def raw_item(n: int, sent: str | None, first_seen: str = AT, title: str | None = None, url: str | None = None) -> dict:
    it = G.to_item({"id": f"mail-{n:03d}", "title": title if title is not None else f"E-mail {n}", "sent": sent or "2026-01-01T12:00:00Z"}, GROUP)
    if sent is None:
        it.update({"date": None, "extra": {}})
    return {**it, "first_seen": first_seen, **({"url": url} if url else {})}


def ctx_at(items: list[dict], now: str = AT, birth: str | None = AT) -> B.Ctx:
    ctx = B.Ctx(offline=True)
    at = common.parse_iso(now)
    ctx.now, ctx.now_ts, ctx.today_local = at, at.timestamp(), at.astimezone(ctx.tz).date()
    ctx.raw = {"group_emails": {"updated": now, "ok": True, "items": items, "first_harvest": birth}}
    if birth:
        ctx.births["group_emails"] = B.ts(birth)
    return ctx


class SiteFile(unittest.TestCase):
    def test_the_site_file(self):
        items = [raw_item(1, "2026-12-24T15:00:00Z"), raw_item(2, "2026-12-30T19:59:20Z"), raw_item(3, "2026-12-30T14:00:00Z"),
                 raw_item(4, "2026-12-25T15:00:00Z"), raw_item(5, None, first_seen="2026-12-28T15:00:00Z")]
        doc = B.build_group_emails(ctx_at(items))
        self.assertEqual((doc["updated"], doc["fixture"]), (AT, False))
        self.assertEqual(subjects(doc), ["E-mail 2", "E-mail 3", "E-mail 5", "E-mail 4", "E-mail 1"], "newest first, by the time sent")
        self.assertEqual(doc["items"][0], {"id": f"gmail-group:{NAME}/mail-002", "date": "2026-12-30", "sent": "2026-12-30T19:59:20Z",
                                           "title": "E-mail 2", "url": f"{URL}/c/mail-002", "first_seen": AT, "is_new": True})
        self.assertEqual({i["title"]: i["is_new"] for i in doc["items"]},
                         {"E-mail 2": True, "E-mail 3": True, "E-mail 5": True, "E-mail 4": True, "E-mail 1": False},
                         "sent today or in the 6 days before — the Area's rule (December 31: from the 25th)")
        self.assertEqual((doc["items"][2]["date"], doc["items"][2]["sent"]), (None, None))

    def test_new_by_the_central_day(self):
        items = [raw_item(1, "2026-12-25T05:30:00Z")]                         # 11:30 PM on the 24th
        for now, new in (("2026-12-31T05:30:00Z", True), ("2026-12-31T06:30:00Z", False)):
            self.assertEqual(B.build_group_emails(ctx_at(items, now))["items"][0]["is_new"], new, now)

    def test_a_hand_edit(self):
        items = [raw_item(1, "2026-12-30T19:00:00Z"), raw_item(2, "2026-12-30T18:00:00Z", url="https://example.org/x"),
                 raw_item(3, "2026-12-30T17:00:00Z", title=" "),
                 {**raw_item(4, "2026-12-31T05:30:00Z"), "date": "someday", "url": f"http://groups.google.com/g/{NAME.upper()}/c/mail-004?x=1"}]
        ctx = ctx_at(items)
        doc = B.build_group_emails(ctx)
        self.assertEqual([(i["url"], i["date"]) for i in doc["items"]],
                         [(f"{URL}/c/mail-004", "2026-12-30"), (f"{URL}/c/mail-001", "2026-12-30")], "made right, its day from its time")
        self.assertEqual(ctx.item_notes["group_emails"], [
            f"data/raw/group_emails.json: gmail-group:{NAME}/mail-002 left out — its link is not a Google Groups one",
            f"data/raw/group_emails.json: gmail-group:{NAME}/mail-003 left out — it has no subject"])

    def test_no_raw_file_yet(self):
        ctx = ctx_at([])
        ctx.raw = {}
        self.assertEqual(B.build_group_emails(ctx), {"updated": None, "fixture": False, "items": []})

    def test_registered_like_the_areas(self):
        self.assertIn(("group_emails", "The committee's e-mails (Google Group)", "Correos del comité (grupo de Google)"), B.SOURCES)
        self.assertEqual(B.SITE_FILE_SOURCE["group_emails"], "group_emails")
        self.assertEqual(B.WHOLE_FILE_SOURCES["group_emails"], ("group_emails",))


class WhatsNew(unittest.TestCase):
    def plan(self, ctx: B.Ctx, cols: dict | None = None) -> list[tuple[float, dict]]:
        return B.plan_whatsnew(ctx, cols or {}, None, B.build_group_emails(ctx)["items"])

    def test_one_entry_per_email(self):
        ctx = ctx_at([raw_item(1, "2026-12-30T19:59:20Z", title="Along the Vines & more"), raw_item(2, "2026-12-23T05:30:00Z")])
        plan = self.plan(ctx)
        self.assertEqual(plan[0][1], {
            "id": f"gmail-group:{NAME}/mail-001", "source": "committee", "kind": "email", "url": f"{URL}/c/mail-001",
            "title": "Along the Vines & more", "summary": "", "lang": "en", "date": "2026-12-30", "first_seen": AT, "image": None,
            "tags": [], "category": None, "status": "ok", "extra": {},
            "i18n": {"title": {"en": "Along the Vines & more", "es": "Along the Vines & more"}, "summary": {"en": "", "es": ""}},
            "machine": []})
        got = B.materialize_whatsnew(plan)
        self.assertEqual([i["wn_date"] for i in got], ["2026-12-30T19:59:20Z", "2026-12-23T05:30:00Z"],
                         "the time each was sent — whenever the site found it")
        self.assertEqual([i["date"] for i in got], ["2026-12-30", "2026-12-22"], "the bare Central day: the page prints no time")
        self.assertEqual([ctx.is_new(i, B.raw_source(i)) for i in got], [True, False], "/bulletin/'s rule")

    def test_its_news_time(self):
        def wn(item: dict, now: str = AT, birth: str | None = AT) -> str | None:
            got = B.materialize_whatsnew(self.plan(ctx_at([item], now, birth)))
            return got[0]["wn_date"] if got else None
        self.assertEqual(wn(raw_item(1, "2026-12-31T09:20:00Z")), AT, "never after now (Google's clock a little ahead)")
        self.assertEqual(wn({**raw_item(1, None), "date": "2026-12-20"}), "2026-12-21T05:59:59Z",
                         "a hand edit without the time: the Area's rule on its day")
        self.assertEqual(wn(raw_item(1, None, first_seen="2026-12-30T10:00:00Z")), "2026-12-30T10:00:00Z", "without a day: when found")

    def test_beside_the_areas(self):
        ctx = ctx_at([raw_item(1, "2026-12-15T18:00:00Z")])
        area = {"id": "mail:eepurl.com/x", "date": "2026-12-15", "title": "Notes", "url": "https://eepurl.com/x", "first_seen": "2026-12-15T20:00:00Z"}
        plan = B.plan_whatsnew(ctx, {}, [area], B.build_group_emails(ctx)["items"])
        self.assertEqual([(i["source"], B.raw_source(i), B.site_source(i)) for _, i in plan],
                         [("neta65", "area_emails", "area_emails"), ("committee", "group_emails", "group_emails")])
        self.assertEqual(B.plan_whatsnew(ctx, {}, None, [None, "x", {"id": "a"}, {"id": "a", "url": "", "title": "A"}]), [])

    def test_kept_while_the_raw_file_cannot_be_read(self):
        ctx = ctx_at([])
        ctx.unreadable = {"group_emails"}
        rows = B.build_group_emails(ctx_at([raw_item(1, "2026-12-30T19:59:20Z")]))["items"]
        old = {**B.group_email_news(rows[0]), "wn_date": rows[0]["sent"], "is_new": True}
        area = {**B.email_news({**rows[0], "id": "mail:x"}), "wn_date": rows[0]["sent"], "is_new": True}
        doc = B.carry_unreadable(ctx, "whatsnew", {"updated": AT, "items": []}, {"updated": "x", "items": [old, area]})
        self.assertEqual([i["id"] for i in doc["items"]], [old["id"]], "the committee's back, not the Area's (its file was read)")


class WholeBuild(TempRaw):
    """build_data.main on a data/raw of the test's own, made by the module from the fixture page."""

    def setUp(self):
        super().setUp()
        self.out = self.tmp / "site"
        p = mock.patch.object(B, "RAW_DIR", self.tmp / "raw")
        p.start()
        self.addCleanup(p.stop)
        (self.tmp / "g.yml").write_text("keep: []\n", encoding="utf-8")
        (self.tmp / "o.yml").write_text("{}\n", encoding="utf-8")
        self.site_cfg = {**common.load_config(), "recurring_events": [], "meeting": {}}
        self.site_cfg["sources"] = {**(self.site_cfg.get("sources") or {}), "ics_feeds": []}
        self.run_with(fixture())
        self.asked: list[str] = []

    def build(self) -> dict:
        real, asked = B.T.Translator, self.asked

        class Counting(real):
            def translate(self, texts, *a, **kw):
                asked.extend(texts)
                return super().translate(texts, *a, **kw)
        with mock.patch.object(B, "load_config", lambda: self.site_cfg), mock.patch.object(B, "STATE_DIR", self.tmp / "state"), \
                mock.patch.object(B.T, "Translator", lambda **kw: Counting(cache_path=self.tmp / "cache.json", use_model=False,
                                                                           glossary_path=self.tmp / "g.yml",
                                                                           overrides_path=self.tmp / "o.yml",
                                                                           models_dir=self.tmp / "models", download=False)), \
                mock.patch.object(B.T, "_DEFAULT", None):
            self.assertEqual(B.main(["--out", str(self.out), "--offline", "--no-translate"]), 0)
        return {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in self.out.glob("*.json")}

    def test_the_files(self):
        got = self.build()
        doc = got["group_emails"]
        self.assertEqual((doc["updated"], doc["fixture"], len(doc["items"])), (AT, False, 4))
        self.assertEqual(set(doc["items"][0]), {"id", "date", "sent", "title", "url", "first_seen", "is_new"})
        self.assertEqual(got["status"]["counts"]["group_emails"], 4)
        row = next(r for r in got["status"]["sources"] if r["source"] == "group_emails")
        self.assertEqual((row["ok"], row["count"], row["label"], row["label_es"]),
                         (True, 4, "The committee's e-mails (Google Group)", "Correos del comité (grupo de Google)"))
        news = [i for i in got["whatsnew"]["items"] if i["kind"] == "email"]
        self.assertEqual([(i["id"], i["title"], i["url"], i["wn_date"]) for i in news],
                         [(i["id"], i["title"], i["url"], i["sent"]) for i in doc["items"]], "the same e-mails, at their own times")
        self.assertEqual({i["source"] for i in news}, {"committee"})
        self.assertEqual({i["title"] for i in news} & set(self.asked), set(), "no subject is ever given to the translator")
        self.assertEqual(got["status"]["translations"]["pending"], 0)
        for name in ("group_emails", "whatsnew", "status"):
            text = (self.out / f"{name}.json").read_text(encoding="utf-8")
            for s in SECRETS:
                if (name, s) != ("status", "@"):              # (status.json names other sources' accounts)
                    self.assertNotIn(s, text, name)

    def test_a_builder_that_fails_keeps_the_last_file(self):
        first = self.build()
        with mock.patch.object(B, "build_group_emails", side_effect=RuntimeError("boom")):
            got = self.build()
        self.assertEqual(got["group_emails"], first["group_emails"], "the last build's file")
        row = next(r for r in got["status"]["sources"] if r["source"] == "group_emails")
        self.assertFalse(row["ok"])
        self.assertIn("data/site/group_emails.json could not be built (RuntimeError: boom)", row["error"])

    def test_kept_while_the_raw_file_cannot_be_read(self):
        first = self.build()
        (self.tmp / "raw" / "group_emails.json").write_text("{ not json", encoding="utf-8")
        got = self.build()
        self.assertEqual(got["group_emails"], first["group_emails"])
        self.assertEqual([i for i in got["whatsnew"]["items"] if i["kind"] == "email"],
                         [i for i in first["whatsnew"]["items"] if i["kind"] == "email"])


# =========================================================================== wiring
class Wiring(unittest.TestCase):
    def test_when_it_runs(self):
        self.assertEqual(run_all.MODULES[run_all.MODULES.index("area_emails") + 1], "group_emails", "right after the Area's")
        self.assertIn("group_emails", run_all.REFRESH_ALSO, "the midday and evening refreshes")
        self.assertIn("group_emails", run_all.FULL_ONLY, "the nightly full update; never the morning refresh")
        self.assertNotIn("group_emails", run_all.QUICK_MODULES)

    def test_the_help_says_what_a_refresh_asks(self):
        out = io.StringIO()
        # (a wide window: argparse may end a line inside "e-mails")
        with mock.patch.dict(os.environ, {"COLUMNS": "2000"}), redirect_stdout(out), self.assertRaises(SystemExit):
            run_all.main(["--help"])
        self.assertIn("(Instagram: a part of its removal re-check; the Area's and the committee's e-mails: one request each)",
                      re.sub(r"\s+", " ", out.getvalue()))

    def test_a_save_reads_the_group_only_when_its_part_changed(self):
        from scripts.ops import push_modules as P
        self.assertEqual(P.SETTINGS["group_emails"], ("links.google_group", "sources.group_emails.read"))
        old = f'links:\n  google_group: "{URL}"\n  lv_whatsapp: "https://a.example"\nsources:\n  group_emails:\n    read: true\n    show: 10\n'
        for new, want in ((old.replace("show: 10", "show: 5"), []), (old.replace("a.example", "b.example"), []),
                          (old.replace("harbor", "new-harbor"), ["group_emails"]), (old.replace("read: true", "read: false"), ["group_emails"])):
            self.assertEqual(P.decide(["config/site.yml"], old, new)[0], want)
        self.assertEqual(P.decide(["scripts/sync/group_emails.py"], old, old)[0], ["group_emails"])

    def test_the_issues_advice(self):
        """The issue the owner gets when the group could not be read for a week: what was reported, and what to do — a group
        that opens in a browser may be a changed page or Google refusing the robot, told apart by the HTTP code."""
        from scripts.ops import report_issues as R
        said: list[list[str]] = []

        def gh(cmd, **kw):
            said.append(cmd)
            return mock.Mock(returncode=0, stdout="[]", stderr="")
        health = {"days": 7, "stale": [{"source": "group_emails", "label": "The committee's e-mails (Google Group)", "days": 8,
                                        "updated": "2026-12-23T09:09:07Z", "error": "fetch failed: groups.google.com answered HTTP 429"}]}
        env = {"HEALTH": json.dumps(health), "RUN_URL": "https://example.org/run", "REPO_URL": "https://example.org/repo", "SITE_URL": ""}
        with mock.patch.dict(os.environ, env), mock.patch("subprocess.run", gh), redirect_stdout(io.StringIO()), \
                self.assertRaises(SystemExit):
            R.report_sources()
        body = next(c[c.index("--body") + 1] for c in said if "create" in c)
        self.assertIn("`fetch failed: groups.google.com answered HTTP 429`", body)
        for words in ("open the committee's Google Group (config/site.yml → links → google_group) in a private browser window",
                      "Google changed the page or refuses the site's robot", "HTTP 403 or 429", "read: false stops the reading"):
            self.assertIn(words, body)


# =========================================================================== the settings
class Docs(unittest.TestCase):
    def test_the_settings(self):
        cfg = yaml.safe_load((ROOT / "config" / "site.yml").read_text(encoding="utf-8"))
        block = cfg["sources"]["group_emails"]
        self.assertEqual(set(block), {"read", "show"}, "the group's address is links.google_group alone")
        self.assertIsInstance(block["read"], bool)
        self.assertRegex(str(block["show"]).strip(), r"^[1-9]\d*$", "a number of 1 or more")
        url = cfg["links"]["google_group"]
        self.assertTrue(url == "" or G.group_of(url), "a Google Group's address, or off")
        self.assertEqual(list(cfg["sources"])[list(cfg["sources"]).index("area_emails") + 1], "group_emails", "right after the Area's")

    def guide(self, *path: str) -> str:
        """A guide's text, its line breaks as spaces (a sentence may be wrapped anywhere)."""
        return re.sub(r"\s+", " ", ROOT.joinpath(*path).read_text(encoding="utf-8"))

    def test_the_guides_say_it(self):
        settings = self.guide("how-to", "settings.md")
        for word in ("**The committee's e-mails (`group_emails`", "| `read` |", "| `show` |", "links: google_group", "#committee-emails"):
            self.assertIn(word, settings, "config/site.yml's comment sends the reader there")
        schema = self.guide("docs", "DATA_SCHEMA.md")
        for word in ("### group_emails.json", "`group_emails.json`", "`empty_since`", *B.build_group_emails(ctx_at([raw_item(1, AT)]))["items"][0]):
            self.assertIn(word, schema)
        for path in (("how-to", "automatic-sources.md"), ("docs", "OPERATIONS.md")):
            self.assertIn("`group_emails.py`", self.guide(*path), path[-1])
        # a week without the group: the two causes when it opens in a browser, as the issue says them
        for path in (("how-to", "automatic-sources.md"), ("how-to", "email-and-alerts.md")):
            text = self.guide(*path)
            for words in ("Google changed the page", "refuses the site's robot", "HTTP 403 or 429"):
                self.assertIn(words, text, path[-1])

    def test_the_owners_questions(self):
        """Where the list is, how to take one e-mail off, what happens to one that waits for approval, how to stop it: in
        the README and in the Bulletin's guide."""
        for path in (("README.md",), ("how-to", "bulletin.md")):
            text = self.guide(*path)
            for word in ("`/bulletin/#committee-emails`", "delete the conversation in the Google Group", "Pending", "`read: false`"):
                self.assertIn(word, text, path[-1])

    def test_the_numbers_they_give(self):
        """A new source or data file changes these: how-to/automation-and-troubleshooting.md and automatic-sources.md."""
        n, guide = len(B.SOURCES), self.guide("how-to", "automation-and-troubleshooting.md")
        for text in (f"**{n}/{n} sources up to date**", f"*{n}/{n} fuentes al día*", f"the {n} sources: Status", f"N/{n} sources had a problem",
                     f"the {len(run_all.MODULES) - 1} sync modules plus the PDF search"):
            self.assertIn(text, guide)
        # (the table of what each run_all form runs: every source but the PDF crawl, which has its own words)
        self.assertEqual(set(re.findall(r"`run_all [^`|]*` \| all (\d+) sources", guide)), {str(len(run_all.MODULES) - 1)})
        self.assertIn(f"N/{n} sources delayed or on hold", self.guide("how-to", "automatic-sources.md"))
        raw = {run_all.RAW_NAME.get(m, m) for m in run_all.MODULES} | {x for also in run_all.RAW_ALSO.values() for x in also}
        site = {p.stem for p in (ROOT / "data" / "site").glob("*.json")}
        for folder, names in (("`data/raw/<source>.json`", raw), ("`data/site/*.json`", site)):
            self.assertIn(f"{folder} ({len(names)} files: {', '.join(sorted(names))})", guide)


if __name__ == "__main__":
    unittest.main()
