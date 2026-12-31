"""Round 46 · the Area's e-mails on /bulletin/ (scripts/sync/area_emails.py → build_data → data/site/area_emails.json →
src/pages/bulletin.njk #area-emails, with config/site.yml sources.area_emails). The owner, December 10, 2026: "build a
section to view past area email notifications on bulletin page which can capture automatically on regular basis the
links to view those emails … as well place a link along with them which allows users to subscribe to those emails".

The fixture tests/fixtures/area_emails/archive.html is a trimmed copy of NETA 65's Mailchimp "Email Campaign Archive" page
as read on 2026-12-10 (10 of its 20 rows, as the page writes them). No test asks the network for anything.

  * Parser      — the rows in the page's order: the day (MM/DD/YYYY, the US order: never a date in the subject), the
                  subject (entities read, curly quotes kept), the link (https, its trailing "/" left out, a
                  campaign-archive link's ?u=…&id=… kept); a row linking anywhere but Mailchimp — a look-alike host
                  too — left out and named; a row without a day kept, undated; a link listed twice once
  * Keeping     — it accumulates: a later run adds the new e-mails and keeps every one the page no longer lists (its
                  first_seen and its place among the e-mails of its day too); the page's subject wins for one it
                  lists; at most KEEP_MAX, the oldest dropped (and said)
  * Failures    — a failed request, a page that lists nothing, an answer that is not the archive page: nothing is
                  deleted, ok=false with the reason, the last read's notes kept — but never a switched-off run's
                  "archive_url is empty" once the reading is on again; an empty archive_url reads nothing
                  (stats.disabled)
  * Request     — ONE request a run: no retry, the committee bot's User-Agent, an answer that is too big refused
  * SiteFile    — build_data: newest first (the day, then first_seen, then the archive's order), "New" for 7 days
                  (Central), an undated e-mail by its first_seen day, a link that is not Mailchimp's left out and noted,
                  the status row, the file kept from the last build when its builder fails
  * Wiring      — run_all (the nightly update and the midday and evening refreshes, never the morning or a plain
                  quick run), push_modules, db.js, the status icon, the search's section line — its entry only while
                  the page shows the section
  * Filter      — committee.js cmAreaEmails: `show` (default 10; "5" in quotes counts), the two links checked (one
                  pasted without https:// gets it), `shown`
  * Pages       — the built Bulletin page (EN + ES) from data of the test's own, judged against what cmAreaEmails
                  makes of the committee's settings (never the settings themselves: these tests run before
                  publishing): the section after the posts and before "For committee members", the hero's button
                  that jumps to it, the Subscribe button, N rows then "Show all N" (a <details>), the subjects
                  lang="en" on /es/ with one line saying they are in English (and the newsletter's name marked
                  English), "New", the archive link (its arrow glued to the last word) — and with no e-mails one
                  line, the button and the link; Stay updated's sign-up card (its head naming both lists; on /es/
                  "en inglés")
  * Docs        — config/site.yml has the three settings, how-to/settings.md and docs/DATA_SCHEMA.md say what they do
                  (the committee's files and the documentation: scripts/ops/gate_tests.py CONTENT_TESTS)

    python -m unittest tests.test_r46_mail -v
"""
from __future__ import annotations

import html as htmlmod
import json
import re
import shutil
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from scripts.sync import area_emails as A  # noqa: E402
from scripts.sync import build_data as B  # noqa: E402
from scripts.sync import common, run_all  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "area_emails"
PAGE_URL = "https://us20.campaign-archive.com/home/?u=1934c8a49913df6c549d88bf7&id=c7b789efa3"
SUBSCRIBE = "https://neta65.us20.list-manage.com/subscribe?u=1934c8a49913df6c549d88bf7&id=c7b789efa3"
I18N = {k: v for f in ("committee.json", "common.json", "stay.json")
        for k, v in json.loads((ROOT / "src" / "_i18n" / f).read_text(encoding="utf-8")).items()}


def page() -> str:
    return (FIX / "archive.html").read_text(encoding="utf-8")


def row(day: str, href: str, title: str) -> str:
    return f'<li class="campaign">{day} - <a href="{href}" title="{title}" target="_blank">{title}</a></li>'


def with_rows(*rows: str, keep: bool = True) -> str:
    """The fixture page with these rows first (keep=False: instead of its own)."""
    html = page()
    start = html.index('<div class="display_archive">') + len('<div class="display_archive">')
    end = html.index("</div>\n</ul>")
    return html[:start] + "".join(rows) + (html[start:end] if keep else "") + html[end:]


def t(key: str, lang: str, **kw) -> str:
    s = I18N[key][lang]
    for k, v in kw.items():
        s = s.replace("{" + k + "}", str(v))
    return s


# =========================================================================== the parser
class Parser(unittest.TestCase):
    def test_the_real_page(self):
        found = A.parse_archive(page(), PAGE_URL)
        rows = found["rows"]
        self.assertEqual(len(rows), 10)
        self.assertEqual((found["foreign"], found["undated"], found["is_archive"]), ([], [], True))
        self.assertEqual(rows[0], {"date": "2026-12-03", "url": "https://eepurl.com/MR2TxRrJNu", "position": 0,
                                   "title": "(Corrected times) 2027 Winter Orientations for new GSRs, DCMs, and Trusted Servants"})
        self.assertEqual([r["position"] for r in rows], list(range(10)), "in the page's order: newest first")
        self.assertEqual([r["date"] for r in rows][:5], ["2026-12-03", "2026-12-03", "2026-12-01", "2026-11-16", "2026-11-07"])
        by_title = {r["title"]: r for r in rows}
        # entities read ("&amp;"), curly quotes and dashes kept as written
        self.assertIn("2026 Q3 GSB Board & Committee Meeting Reports (August 3, 2026)", by_title)
        self.assertIn("2nd Quarterly Financial Report – Alcoholics Anonymous (“AA”)", by_title)
        # a date in the subject is never the row's day
        self.assertEqual(by_title["2026 Q3 GSB Board & Committee Meeting Reports (August 3, 2026)"]["date"], "2026-08-21")
        # http → https, the trailing "/" left out (both open the same e-mail)
        self.assertEqual(by_title["Committee Chair Selection Process and Interest Form"]["url"], "https://eepurl.com/ehbOUbnuS-")
        self.assertTrue(all(r["url"].startswith("https://eepurl.com/") for r in rows))

    def test_the_day_is_read_month_first(self):
        rows = A.parse_archive(with_rows(row("01/02/2027", "http://eepurl.com/a", "January"),
                                         row("1/9/2027", "http://eepurl.com/b", "Short form"), keep=False))["rows"]
        self.assertEqual([r["date"] for r in rows], ["2027-01-02", "2027-01-09"], "January 2 and 9, never February 1")

    def test_a_row_without_a_day_is_kept_undated(self):
        found = A.parse_archive(with_rows(row("13/40/2026", "http://eepurl.com/a", "Not a day"),
                                          row("", "http://eepurl.com/b", "Report of 08/03/2026"), keep=False))
        self.assertEqual([(r["title"], r["date"]) for r in found["rows"]],
                         [("Not a day", None), ("Report of 08/03/2026", None)], "never a day from the subject")
        self.assertEqual(found["undated"], ["Not a day", "Report of 08/03/2026"])

    def test_only_mailchimps_links(self):
        found = A.parse_archive(with_rows(
            row("12/05/2026", "https://example.org/phish", "Elsewhere"),
            row("12/05/2026", "https://eepurl.com.example.org/x", "A look-alike"),
            row("12/05/2026", "https://notmailchi.mp/x", "Another look-alike"),
            row("12/05/2026", "javascript:alert(1)", "A script"),
            row("12/05/2026", "http://us20.campaign-archive.com/?u=1934c&amp;id=de62fae134", "Archive link"),
            row("12/05/2026", "https://mailchi.mp/neta65/notes", "Hosted page"),
            row("12/05/2026", "https://neta65.us20.list-manage.com/track/x?u=1", "List address"),
            keep=False), PAGE_URL)
        self.assertEqual([(r["title"], r["url"]) for r in found["rows"]], [
            ("Archive link", "https://us20.campaign-archive.com/?u=1934c&id=de62fae134"),
            ("Hosted page", "https://mailchi.mp/neta65/notes"),
            ("List address", "https://neta65.us20.list-manage.com/track/x?u=1")])
        self.assertEqual(found["foreign"][:3], ["example.org", "eepurl.com.example.org", "notmailchi.mp"])
        self.assertEqual(len(found["foreign"]), 4)

    def test_a_link_listed_twice_counts_once(self):
        rows = A.parse_archive(with_rows(row("12/05/2026", "http://eepurl.com/MR2TxRrJNu/", "Again")))["rows"]
        self.assertEqual(len(rows), 10)
        self.assertEqual(rows[0]["title"], "Again", "the first row of a link wins")

    def test_the_helpers(self):
        self.assertEqual(A.email_url("http://EEPURL.com/Ab-/"), "https://eepurl.com/Ab-")
        self.assertEqual(A.email_url("https://us20.campaign-archive.com/?u=1&id=2#top"), "https://us20.campaign-archive.com/?u=1&id=2")
        self.assertEqual(A.email_url("https://us5.campaign-archive2.com/?u=1"), "https://us5.campaign-archive2.com/?u=1")
        for bad in ("", None, "ftp://eepurl.com/x", "https://campaign-archive.com.evil.org/", "//", "http://[::1"):
            self.assertIsNone(A.email_url(bad), bad)
        self.assertEqual(A.email_id("https://eepurl.com/MR2TxRrJNu"), "mail:eepurl.com/MR2TxRrJNu")
        self.assertEqual((A.us_date("12/03/2026 - "), A.us_date("02/30/2026"), A.us_date("no day")), ("2026-12-03", None, None))
        self.assertEqual(A.tidy_title("  Notes and  Notables&nbsp;75-44 ​"), "Notes and Notables 75-44")


# =========================================================================== keeping them
class TempRaw(unittest.TestCase):
    """A data/raw of the test's own and the settings given (archive_url: the fixture's address)."""

    archive_url = PAGE_URL

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gv-r46-mail-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        (self.tmp / "raw").mkdir()
        self.cfg = cfg = {"sources": {"area_emails": {"archive_url": self.archive_url}, "crawler": {"user_agent": "TestBot/1.0"}}}
        for p in (mock.patch.object(common, "RAW_DIR", self.tmp / "raw"), mock.patch.object(A, "load_config", lambda: cfg)):
            p.start()
            self.addCleanup(p.stop)
        self.fetched: list[str] = []

    def run_with(self, html: str | None, at: str = "2026-12-10T14:00:00Z", why: str = "no answer from x") -> dict:
        def fetch(url, ua):
            self.fetched.append(url)
            self.assertEqual(ua, "TestBot/1.0", "the committee bot's own User-Agent")
            return (html, None) if html is not None else (None, why)
        with mock.patch.object(A, "fetch", fetch), mock.patch.object(common, "now_iso", return_value=at):
            A.main([])
        return json.loads((self.tmp / "raw" / "area_emails.json").read_text(encoding="utf-8"))


class Keeping(TempRaw):
    def test_it_accumulates(self):
        one = self.run_with(page())
        self.assertTrue(one["ok"])
        self.assertEqual(len(one["items"]), 10)
        self.assertEqual(one["stats"], {"listed": 10, "new": 10, "kept": 10})
        it = one["items"][0]
        self.assertEqual({k: it[k] for k in ("id", "source", "kind", "lang", "date", "first_seen", "status")},
                         {"id": "mail:eepurl.com/MR2TxRrJNu", "source": "neta65", "kind": "email", "lang": "en",
                          "date": "2026-12-03", "first_seen": "2026-12-10T14:00:00Z", "status": "ok"})
        # a week later the page lists two new e-mails and no longer the three oldest (it shows 20 at most): all kept
        html = page()
        for href in ("http://eepurl.com/nKca8RlY43", "http://eepurl.com/UYbRkNVXfU", "http://eepurl.com/ehbOUbnuS-/"):
            html = re.sub(r'<li class="campaign">[^<]*<a href="' + re.escape(href) + '".*?</li>', "", html, count=1)
        html = with_rows(row("12/15/2026", "http://eepurl.com/new2", "Notes and Notables 75-45"),
                         row("12/15/2026", "http://eepurl.com/new1", "Holiday schedule"), keep=False).replace(
            "</div>\n</ul>", html[html.index('<li class="campaign">'):html.index("</div>\n</ul>")] + "</div>\n</ul>")
        two = self.run_with(html, at="2026-12-17T14:00:00Z")
        self.assertEqual(len(two["items"]), 12)
        self.assertEqual(two["stats"], {"listed": 9, "new": 2, "kept": 12})
        self.assertEqual([i["title"] for i in two["items"][:2]], ["Notes and Notables 75-45", "Holiday schedule"],
                         "newest first; one day's e-mails in the archive's order")
        old = {i["id"]: i for i in two["items"]}
        self.assertEqual(old["mail:eepurl.com/ehbOUbnuS-"]["first_seen"], "2026-12-10T14:00:00Z", "kept, as first seen")
        self.assertEqual(old["mail:eepurl.com/MR2TxRrJNu"]["first_seen"], "2026-12-10T14:00:00Z")
        self.assertEqual(old["mail:eepurl.com/MR2TxRrJNu"]["extra"]["position"], 0, "its first place is kept")
        self.assertEqual(two["changes"], {"added": 2, "removed": 0, "held": 0})

    def test_the_pages_subject_wins(self):
        self.run_with(page())
        env = self.run_with(page().replace(">Notes and Notables 75-44<", ">Notes and Notables 75-44 (corrected)<"))
        self.assertIn("Notes and Notables 75-44 (corrected)", [i["title"] for i in env["items"]])
        self.assertEqual(len(env["items"]), 10)

    def test_the_cap(self):
        # (one a day from January 1, 2020: old0 the oldest)
        prev = [A.to_item({"date": (date(2020, 1, 1) + timedelta(days=n)).isoformat(), "title": f"Old {n}",
                           "url": f"https://eepurl.com/old{n}", "position": 0}) for n in range(A.KEEP_MAX)]
        for p in prev:
            p["first_seen"] = "2026-01-01T00:00:00Z"
        rows = A.parse_archive(page())["rows"]
        items, added, dropped = A.keep(prev, rows)
        self.assertEqual((len(items), added, dropped), (A.KEEP_MAX, 10, 10))
        self.assertEqual(items[0]["id"], "mail:eepurl.com/MR2TxRrJNu", "the newest stay")
        kept = {i["id"] for i in items}
        self.assertFalse({f"mail:eepurl.com/old{n}" for n in range(10)} & kept, "the 10 oldest go")
        self.assertIn("mail:eepurl.com/old10", kept)
        # (main says so on /status/)
        common.save_raw("area_emails", prev, ok=True)
        env = self.run_with(page())
        self.assertEqual(len(env["items"]), A.KEEP_MAX)
        self.assertIn(f"10 oldest e-mail(s) left out — the site keeps the newest {A.KEEP_MAX}", env["stats"]["warnings"])

    def test_notes_for_status(self):
        env = self.run_with(with_rows(row("12/05/2026", "https://example.org/x", "Elsewhere"),
                                      row("", "http://eepurl.com/nodate", "No date")))
        self.assertEqual(len(env["items"]), 11)
        notes = env["stats"]["warnings"]
        self.assertIn("1 row(s) of the archive page link somewhere that is not Mailchimp (example.org) — left out", notes)
        self.assertTrue(any(n.startswith("1 e-mail(s) without a date") and n.endswith("No date") for n in notes), notes)
        undated = next(i for i in env["items"] if i["title"] == "No date")
        self.assertIsNone(undated["date"])


class Failures(TempRaw):
    def kept(self) -> dict:
        return self.run_with(page())

    def test_a_failed_request_deletes_nothing(self):
        self.kept()
        env = self.run_with(None, why="us20.campaign-archive.com answered HTTP 503")
        self.assertFalse(env["ok"])
        self.assertEqual(env["error"], "fetch failed: us20.campaign-archive.com answered HTTP 503")
        self.assertEqual(len(env["items"]), 10)

    def test_a_page_that_lists_nothing_deletes_nothing(self):
        self.kept()
        env = self.run_with(with_rows(keep=False))
        self.assertFalse(env["ok"])
        self.assertIn("the archive page lists no e-mails", env["error"])
        self.assertEqual(len(env["items"]), 10, "every e-mail found before stays")
        self.assertNotIn("held", env, "nothing was dropped to hold back")

    def test_an_answer_that_is_not_the_archive(self):
        self.kept()
        env = self.run_with("<html><body><h1>Sign in</h1></body></html>")
        self.assertFalse(env["ok"])
        self.assertIn("not the Area's e-mail archive page", env["error"])
        self.assertEqual(len(env["items"]), 10)

    def test_a_first_run_that_fails(self):
        env = self.run_with(None)
        self.assertEqual((env["ok"], env["items"]), (False, []))

    def test_a_failed_run_keeps_the_last_notes(self):
        self.run_with(with_rows(row("12/09/2026", "https://example.org/x", "Elsewhere")))
        for html in (None, with_rows(keep=False)):
            with self.subTest(html="a failed request" if html is None else "a page that lists nothing"):
                env = self.run_with(html)
                self.assertFalse(env["ok"])
                self.assertEqual(env["stats"]["kept"], 10)
                self.assertIn("example.org", " ".join(env["stats"]["warnings"]), "the last read's notes stay")

    def test_switched_on_again_then_a_failure(self):
        """Read, then switched off (archive_url ""), then on again and the first read fails: /status/ says why it
        failed — never that archive_url is empty (the switched-off run's note)."""
        self.kept()
        self.cfg["sources"]["area_emails"]["archive_url"] = ""
        self.assertTrue(self.run_with(page())["stats"]["disabled"])
        self.cfg["sources"]["area_emails"]["archive_url"] = PAGE_URL
        for html, why in ((None, "fetch failed: us20.campaign-archive.com answered HTTP 503"),
                          (with_rows(keep=False), "the archive page lists no e-mails")):
            with self.subTest(why=why):
                env = self.run_with(html, why="us20.campaign-archive.com answered HTTP 503")
                self.assertFalse(env["ok"])
                self.assertIn(why, env["error"])
                self.assertNotIn("disabled", env["stats"])
                self.assertNotIn("warnings", env["stats"], "no note that archive_url is empty")
                self.assertEqual(env["stats"]["kept"], 10)
                self.assertEqual(len(env["items"]), 10)

    def test_carried_stats(self):
        self.assertIsNone(A.carried_stats({}))
        self.assertIsNone(A.carried_stats({"stats": "oops"}))
        self.assertIsNone(A.carried_stats({"stats": {"disabled": True, "warnings": ["off"]}}))
        self.assertEqual(A.carried_stats({"stats": {"disabled": True, "kept": 3, "warnings": ["off"]}}), {"kept": 3})
        self.assertEqual(A.carried_stats({"stats": {"listed": 20, "warnings": ["a note"]}}),
                         {"listed": 20, "warnings": ["a note"]})


class SwitchedOff(TempRaw):
    archive_url = ""

    def test_an_empty_archive_url_reads_nothing(self):
        common.save_raw("area_emails", A.keep([], A.parse_archive(page())["rows"])[0], ok=True)
        env = self.run_with(page())
        self.assertEqual(self.fetched, [], "no request")
        self.assertTrue(env["ok"])
        self.assertEqual(len(env["items"]), 10, "the e-mails found before stay")
        self.assertTrue(env["stats"]["disabled"])
        self.assertIn("archive_url is empty", env["stats"]["warnings"][0])

    def test_the_setting_is_read_as_written(self):
        self.assertEqual(A.settings({"sources": {"area_emails": {"archive_url": f"  {PAGE_URL} "}}}), {"archive_url": PAGE_URL})
        self.assertEqual(A.settings({}), {"archive_url": ""})
        self.assertEqual(A.settings({"sources": {"area_emails": "oops"}}), {"archive_url": ""})


# =========================================================================== one polite request
class FakeAnswer:
    def __init__(self, status: int, body: bytes, ctype: str = "text/html; charset=UTF-8", length: int | None = None):
        self.status_code, self.body = status, body
        self.headers = {"Content-Type": ctype, **({"Content-Length": str(length)} if length is not None else {})}
        self.closed = False

    def iter_content(self, chunk_size=1):
        yield self.body

    def close(self):
        self.closed = True


class Request(unittest.TestCase):
    def fetch(self, answer):
        made: list[dict] = []

        class Session:
            def __init__(self, **kw):
                made.append(kw)
                self.calls = 0

            def get(self, url, **kw):
                made.append({"get": url, **kw})
                return answer
        with mock.patch.object(A, "PoliteSession", Session):
            got = A.fetch(PAGE_URL, "TestBot/1.0")
        return got, made

    def test_one_request_no_retry(self):
        (text, why), made = self.fetch(FakeAnswer(200, page().encode("utf-8")))
        self.assertIsNone(why)
        self.assertIn("Northeast Texas Area 65", text)
        self.assertEqual(made[0], {"user_agent": "TestBot/1.0", "min_delay": 0.0, "respect_robots": False,
                                   "timeout": A.TIMEOUT, "retries": 1})
        self.assertEqual(made[1], {"get": PAGE_URL, "stream": True})
        self.assertEqual(len(made), 2, "one session, one request")

    def test_what_is_not_the_page(self):
        (text, why), _ = self.fetch(FakeAnswer(503, b"busy"))
        self.assertEqual((text, why), (None, "us20.campaign-archive.com answered HTTP 503"))
        (text, why), _ = self.fetch(None)
        self.assertEqual((text, why), (None, "no answer from us20.campaign-archive.com"))
        (text, why), _ = self.fetch(FakeAnswer(200, b"x", length=A.MAX_BYTES + 1))
        self.assertIsNone(text)
        self.assertIn("bigger than", why)

    def test_its_charset(self):
        (text, _), _ = self.fetch(FakeAnswer(200, "Viña".encode("utf-8"), ctype="text/html"))
        self.assertEqual(text, "Viña", "UTF-8 when the answer names no charset")
        (text, _), _ = self.fetch(FakeAnswer(200, "Viña".encode("latin-1"), ctype="text/html; charset=ISO-8859-1"))
        self.assertEqual(text, "Viña")

    def test_the_module_never_asks_mailchimp_with_the_magazines_session(self):
        src = (ROOT / "scripts" / "sync" / "area_emails.py").read_text(encoding="utf-8")
        self.assertNotIn("shared_session", src)
        self.assertNotIn("/feed?", src.replace("RSS feed", ""), "never the 1.9 MB feed")


# =========================================================================== build_data
def raw_item(n: int, date: str | None, first_seen: str = "2026-12-01T12:00:00Z", pos: int = 0, url: str | None = None,
             title: str | None = None) -> dict:
    it = A.to_item({"date": date, "title": title if title is not None else f"E-mail {n}",
                    "url": url or f"https://eepurl.com/e{n}", "position": pos})
    it["first_seen"] = first_seen
    return it


class SiteFile(unittest.TestCase):
    def ctx(self, items: list[dict], today: str = "2026-12-10T18:00:00Z") -> B.Ctx:
        ctx = B.Ctx(offline=True)
        now = datetime.fromisoformat(today.replace("Z", "+00:00"))
        ctx.now, ctx.now_ts, ctx.today_local = now, now.timestamp(), now.astimezone(ctx.tz).date()
        ctx.raw = {"area_emails": {"updated": "2026-12-10T14:00:00Z", "ok": True, "items": items}}
        return ctx

    def test_the_site_file(self):
        items = [raw_item(1, "2026-12-03", pos=1), raw_item(2, "2026-12-03", pos=0), raw_item(3, "2026-12-04"),
                 raw_item(4, "2026-11-01"), raw_item(5, None, first_seen="2026-12-08T15:00:00Z"),
                 raw_item(6, "2026-12-03", first_seen="2026-12-05T12:00:00Z", pos=9)]
        ctx = self.ctx(items)
        doc = B.build_area_emails(ctx)
        self.assertEqual((doc["updated"], doc["fixture"]), ("2026-12-10T14:00:00Z", False))
        self.assertEqual([i["title"] for i in doc["items"]],
                         ["E-mail 5", "E-mail 3", "E-mail 6", "E-mail 2", "E-mail 1", "E-mail 4"],
                         "the day (an undated one: its first_seen's), then first_seen, then the archive's order")
        self.assertEqual(set(doc["items"][0]), {"id", "date", "title", "url", "first_seen", "is_new"})
        new = {i["title"]: i["is_new"] for i in doc["items"]}
        self.assertEqual(new, {"E-mail 5": True, "E-mail 3": True, "E-mail 6": False, "E-mail 2": False,
                               "E-mail 1": False, "E-mail 4": False}, "sent today or in the 6 days before")
        self.assertIsNone(doc["items"][0]["date"])

    def test_new_by_the_central_day(self):
        items = [raw_item(1, "2026-12-04")]
        # 2026-12-10 23:30 Central is 05:30 UTC on the 11th: still the 10th on the site — Dec 4 is 6 days before
        self.assertTrue(B.build_area_emails(self.ctx(items, "2026-12-11T05:30:00Z"))["items"][0]["is_new"])
        self.assertFalse(B.build_area_emails(self.ctx(items, "2026-12-11T06:30:00Z"))["items"][0]["is_new"])

    def test_a_link_that_is_not_mailchimps_is_left_out(self):
        items = [raw_item(1, "2026-12-03"), raw_item(2, "2026-12-03", url="https://example.org/x"),
                 raw_item(3, "2026-12-03", title=" "), raw_item(4, "2026-12-03", url="http://eepurl.com/e4/")]
        ctx = self.ctx(items)
        doc = B.build_area_emails(ctx)
        self.assertEqual([i["url"] for i in doc["items"]], ["https://eepurl.com/e1", "https://eepurl.com/e4"],
                         "a hand-edited link is made right; another site's left out")
        self.assertEqual(ctx.item_notes["area_emails"], [
            "data/raw/area_emails.json: mail:example.org/x left out — its link is not a Mailchimp address",
            "data/raw/area_emails.json: mail:eepurl.com/e3 left out — it has no subject"])

    def test_registered_like_the_other_files_of_their_own(self):
        self.assertIn(("area_emails", "The Area's e-mails (NETA 65's Mailchimp archive)",
                       "Correos del Área (archivo de Mailchimp de NETA 65)"), B.SOURCES)
        self.assertEqual(B.SITE_FILE_SOURCE["area_emails"], "area_emails")
        self.assertEqual(B.WHOLE_FILE_SOURCES["area_emails"], ("area_emails",))
        self.assertNotIn("area_emails", common.DROP_GUARD_EXEMPT, "it only grows: a sudden drop is held back")


class WholeBuild(unittest.TestCase):
    """build_data.main on a data/raw of the test's own: data/site/area_emails.json, its count, its /status/ row — and,
    when its builder fails, the last build's file kept and the row failed."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gv-r46-build-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.raw, self.out = self.tmp / "raw", self.tmp / "site"
        self.raw.mkdir()
        for p in (mock.patch.object(common, "RAW_DIR", self.raw), mock.patch.object(B, "RAW_DIR", self.raw)):
            p.start()
            self.addCleanup(p.stop)
        env = {"source": "area_emails", "updated": "2026-12-10T14:00:00Z", "attempted": "2026-12-10T14:00:00Z",
               "ok": True, "error": None, "stats": {"listed": 2},
               "items": [raw_item(1, "2026-12-03", first_seen="2026-12-10T14:00:00Z"),
                         raw_item(2, "2026-12-01", first_seen="2026-12-10T14:00:00Z")]}
        (self.raw / "area_emails.json").write_text(json.dumps(env), encoding="utf-8")
        (self.tmp / "g.yml").write_text("keep: []\n", encoding="utf-8")
        (self.tmp / "o.yml").write_text("{}\n", encoding="utf-8")
        self.cfg = {**common.load_config(), "recurring_events": [], "meeting": {}}
        self.cfg["sources"] = {**(self.cfg.get("sources") or {}), "ics_feeds": []}

    def build(self) -> dict:
        real = B.T.Translator
        with mock.patch.object(B, "load_config", lambda: self.cfg), mock.patch.object(B, "STATE_DIR", self.tmp / "state"), \
                mock.patch.object(B.T, "Translator", lambda **kw: real(cache_path=self.tmp / "cache.json", use_model=False,
                                                                       glossary_path=self.tmp / "g.yml",
                                                                       overrides_path=self.tmp / "o.yml",
                                                                       models_dir=self.tmp / "models", download=False)), \
                mock.patch.object(B.T, "_DEFAULT", None):
            self.assertEqual(B.main(["--out", str(self.out), "--offline", "--no-translate"]), 0)
        return {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in self.out.glob("*.json")}

    def test_the_file_and_its_status_row(self):
        got = self.build()
        self.assertEqual([i["id"] for i in got["area_emails"]["items"]], ["mail:eepurl.com/e1", "mail:eepurl.com/e2"])
        self.assertEqual(got["area_emails"]["updated"], "2026-12-10T14:00:00Z", "the source's own time")
        self.assertEqual(got["status"]["counts"]["area_emails"], 2)
        row = next(r for r in got["status"]["sources"] if r["source"] == "area_emails")
        self.assertEqual((row["ok"], row["count"], row["label"]), (True, 2, "The Area's e-mails (NETA 65's Mailchimp archive)"))
        self.assertNotIn("area_emails", got["whatsnew"].get("counts", {}))
        # (round 51, the owner: "the mailchimp new email didnt show up on whats new") — each e-mail is a What's New
        # entry now, on the day it was sent — found on a later day, at the top of that day: 11:59:59 PM Central
        # (build_data.email_news_ts) —, saying "New" as /bulletin/ does (tests/test_r51_whatsnew_mail.py)
        mails = [i for i in got["whatsnew"]["items"] if str(i.get("id", "")).startswith("mail:")]
        self.assertEqual([(i["id"], i["wn_date"]) for i in mails], [("mail:eepurl.com/e1", "2026-12-04T05:59:59Z"),
                                                                     ("mail:eepurl.com/e2", "2026-12-02T05:59:59Z")])
        rows = {r["id"]: r for r in got["area_emails"]["items"]}
        for i in mails:
            self.assertEqual((i["title"], i["url"], i["is_new"]), (rows[i["id"]]["title"], rows[i["id"]]["url"],
                                                                   rows[i["id"]]["is_new"]))

    def test_a_builder_that_fails_keeps_the_last_file(self):
        self.build()
        with mock.patch.object(B, "build_area_emails", side_effect=RuntimeError("boom")):
            got = self.build()
        self.assertEqual(len(got["area_emails"]["items"]), 2, "the last build's file")
        row = next(r for r in got["status"]["sources"] if r["source"] == "area_emails")
        self.assertFalse(row["ok"])
        self.assertIn("data/site/area_emails.json could not be built (RuntimeError: boom)", row["error"])


# =========================================================================== wiring
class Wiring(unittest.TestCase):
    def test_when_it_runs(self):
        self.assertIn("area_emails", run_all.MODULES)
        self.assertIn("area_emails", run_all.REFRESH_ALSO, "the midday and evening refreshes")
        self.assertIn("area_emails", run_all.FULL_ONLY, "the nightly full update; never the morning refresh")
        self.assertNotIn("area_emails", run_all.QUICK_MODULES)
        self.assertNotIn("area_emails", {m for mods in run_all.MORNING_EXTRA.values() for m in mods})
        from scripts.ops import push_modules as P
        self.assertEqual(P.SETTINGS["area_emails"], ("sources.area_emails.archive_url",))
        self.assertEqual(P.FILES["scripts/sync/area_emails.py"], "area_emails")

    def test_a_save_reads_the_archive_only_when_its_address_changed(self):
        from scripts.ops import push_modules as P
        old = ('sources:\n  area_emails:\n    archive_url: "https://us20.campaign-archive.com/home/?u=1&id=2"\n'
               '    subscribe_url: "https://x.list-manage.com/s"\n    show: 10\n')
        self.assertEqual(P.decide(["config/site.yml"], old, old.replace("show: 10", "show: 5"))[0], [], "a rebuild is enough")
        self.assertEqual(P.decide(["config/site.yml"], old, old.replace('/s"', '/t"'))[0], [])
        self.assertEqual(P.decide(["config/site.yml"], old, old.replace("id=2", "id=3"))[0], ["area_emails"])
        self.assertEqual(P.decide(["scripts/sync/area_emails.py"], old, old)[0], ["area_emails"])

    def test_the_pages_read_it(self):
        db = (ROOT / "src" / "_data" / "db.js").read_text(encoding="utf-8")
        self.assertRegex(db, r'const FILES = \[[^\]]*"area_emails",[^\]]*\];')
        status = (ROOT / "src" / "pages" / "status.njk").read_text(encoding="utf-8")
        self.assertIn('area_emails: "mail"', status, "its icon on /status/")
        from nodejs import run_js
        got = run_js(self, '''const m = await imp("eleventy/search-sections.js");
          const s = m.SEARCH_SECTIONS.find((x) => x.id === "bulletin-area-emails");
          out({ line: s, vars: s.subVars({}), off: s.shown({ mail: { shown: false } }), on: s.shown({ mail: { shown: true } }),
                unknown: s.shown({}) });''', needs_modules=False)
        self.assertEqual(got["line"], {"id": "bulletin-area-emails", "page": "/bulletin/", "anchor": "area-emails-title",
                                       "title": "committee.mail.title", "sub": "committee.mail.sub",
                                       "x": "search.sec.bulletin-area-emails.x", "icon": "mail"})
        self.assertEqual(got["vars"], {"nn": "Notes and Notables"}, "the snippet names the newsletter")
        self.assertEqual((got["off"], got["on"], got["unknown"]), (False, True, True),
                         "no entry when the page leaves the section out")

    def test_the_search_finds_the_section_only_when_it_is_there(self):
        """library.js searchIndex: the section's entry follows what bulletin.njk shows (cmAreaEmails `shown`) — with no
        e-mail, no Subscribe button and no archive link the page has no section, and the index no entry pointing at
        a heading that is not there (the [search] check would say so)."""
        from nodejs import run_js
        # (one process per settings: the filter keeps one index per language for the build — searchIndexJson's cache)
        js = r'''
          const db = (await imp("src/_data/db.js")).default();
          const site = (await imp("src/_data/site.js")).default();
          const nav = (await imp("src/_data/nav.js")).default;
          const presentations = (await imp("src/_data/presentations.js")).default();
          const s = { ...site, sources: { ...site.sources, area_emails: input.cfg } };
          const entry = (lang) => JSON.parse(filters.searchIndexJson({ ...db, area_emails: null }, nav, lang, s, presentations)).items
            .find((i) => i.id === "section:bulletin-area-emails") || null;
          out({ en: entry("en"), es: entry("es") });'''
        off = run_js(self, js, data={"cfg": {"archive_url": "", "subscribe_url": "", "show": 10}}, timeout=300)
        button = run_js(self, js, data={"cfg": {"subscribe_url": SUBSCRIBE}}, timeout=300)
        got = {"off": off["en"], "off_es": off["es"], "button": button["en"], "es": button["es"]}
        self.assertEqual((got["off"], got["off_es"]), (None, None), "nothing to show: no entry")
        self.assertEqual(got["button"]["u"], "/bulletin/#area-emails-title")
        self.assertEqual(got["button"]["t"], t("committee.mail.title", "en"))
        self.assertIn("Notes and Notables", got["button"]["s"], "the snippet, its placeholder filled")
        self.assertNotIn("{nn}", got["button"]["s"] + got["es"]["s"])
        self.assertNotIn("<span", got["button"]["s"] + got["es"]["s"], "plain words in the index")
        self.assertEqual(got["es"]["t"], t("committee.mail.title", "es"))


# =========================================================================== the filter
class Filter(unittest.TestCase):
    def run_filter(self, data, cfg) -> dict:
        from nodejs import run_js
        return run_js(self, "out(filters.cmAreaEmails(input.data, input.site));",
                      data={"data": data, "site": {"sources": {"area_emails": cfg}} if cfg is not None else {}})

    def items(self, n: int) -> dict:
        return {"items": [{"id": f"mail:{i}", "title": f"E-mail {i}", "url": f"https://eepurl.com/e{i}",
                           "date": "2026-12-03", "is_new": i == 0} for i in range(n)]}

    def test_show(self):
        got = self.run_filter(self.items(13), {"archive_url": PAGE_URL, "subscribe_url": SUBSCRIBE})
        self.assertEqual((len(got["list"]), len(got["more"]), got["total"], got["shown"]), (10, 3, 13, True))
        self.assertEqual(got["list"][0], {"id": "mail:0", "title": "E-mail 0", "url": "https://eepurl.com/e0",
                                          "date": "2026-12-03", "isNew": True})
        self.assertEqual((got["subscribeUrl"], got["archiveUrl"]), (SUBSCRIBE, PAGE_URL))
        for show, n in ((3, 3), ("5", 5), (0, 10), ("lots", 10), (None, 10), (-2, 10)):
            with self.subTest(show=show):
                self.assertEqual(len(self.run_filter(self.items(13), {"show": show})["list"]), n)

    def test_the_links_and_shown(self):
        got = self.run_filter({"items": []}, {"archive_url": "javascript:alert(1)", "subscribe_url": "/subscribe/"})
        self.assertEqual((got["subscribeUrl"], got["archiveUrl"], got["shown"]), ("", "", False), "nothing to show")
        got = self.run_filter(None, {"subscribe_url": SUBSCRIBE})
        self.assertEqual((got["total"], got["shown"], got["archiveUrl"]), (0, True, ""), "the button alone")
        got = self.run_filter(None, {"subscribe_url": SUBSCRIBE.removeprefix("https://"), "archive_url": " " + PAGE_URL})
        self.assertEqual((got["subscribeUrl"], got["archiveUrl"]), (SUBSCRIBE, PAGE_URL),
                         "pasted without https:// (safeUrl adds it), or with a space")
        got = self.run_filter({"items": [{"id": "x", "title": " ", "url": "https://eepurl.com/x"},
                                         {"id": "y", "title": "Y", "url": ""},
                                         {"id": "z", "title": "Z", "url": "https://eepurl.com/z", "date": "12/03/2026"}]}, None)
        self.assertEqual([(m["id"], m["date"]) for m in got["list"]], [("z", None)])


# =========================================================================== the built pages
PAGES_JS = r"""
process.env.ONLY = "bulletin.njk,stay-updated.njk";
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r46-mail-"));
try {
  const elev = new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js" });
  const pages = await elev.toJSON();
  // what the section should show: the filter on the same data and the committee's settings as they are today (the
  // tests judge the page against them, never the settings themselves: a slip there is the filter's to handle)
  const db = (await imp("src/_data/db.js")).default();
  const site = (await imp("src/_data/site.js")).default();
  out({ pages: Object.fromEntries(pages.filter((p) => ["/bulletin/", "/es/bulletin/", "/stay-updated/", "/es/stay-updated/"]
    .includes(p.url)).map((p) => [p.url, p.content])), ae: filters.cmAreaEmails(db.area_emails, site) });
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""

EMAILS = {"updated": "2026-12-10T14:00:00Z", "fixture": False, "items": [
    {"id": f"mail:eepurl.com/e{i}", "date": f"2026-{12 - i // 3:02d}-{28 - i:02d}" if i != 4 else None,
     "title": "Notes & Notables “75-44” <b>" if i == 0 else f"E-mail number {i}", "url": f"https://eepurl.com/e{i}",
     "first_seen": "2026-12-10T14:00:00Z", "is_new": i == 1} for i in range(13)]}


def text(s: str) -> str:
    return re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def section(page: str) -> str:
    at = page.index('<section id="area-emails"')
    return page[at:page.index("</section>", at)]


class Pages(unittest.TestCase):
    """The pages built with the committee's own config/site.yml sources.area_emails. What they should show is worked
    out by committee.js cmAreaEmails from those settings (Pages.ae), as the page itself does — never read from the
    settings here: these tests run before publishing (scripts/ops/gate_tests.py), and a setting the filter takes in
    its stride (an address pasted without https://, `show: "5"`) must not fail them. The filter's rules: Filter."""
    built: dict | None = None
    ae: dict | None = None

    def setUp(self):
        if Pages.built is None:
            from nodejs import run_js
            out, ae = {}, {}
            for case, data in (("emails", EMAILS), ("none", None)):
                with tempfile.TemporaryDirectory(prefix="gv-r46-data-") as folder:
                    if data:
                        Path(folder, "area_emails.json").write_text(json.dumps(data), encoding="utf-8")
                    got = run_js(self, PAGES_JS, now="2026-12-10T18:00:00Z", timeout=900,
                                 env={"SITE_DATA": folder, "WRITERS_ARCHIVE": ""})
                    out[case], ae[case] = got["pages"], got["ae"]
            Pages.built, Pages.ae = out, ae
        self.want = Pages.ae["emails"]

    def each(self, case: str = "emails"):
        for url, lang in (("/bulletin/", "en"), ("/es/bulletin/", "es")):
            with self.subTest(url=url, case=case):
                yield Pages.built[case][url], lang

    def test_where_it_is(self):
        for pg, lang in self.each():
            at = pg.index('<section id="area-emails"')
            self.assertLess(pg.index('class="cm-ann-empty'), at, "after the posts (and their empty card)")
            self.assertLess(at, pg.index('id="how-to-post"'), "before For committee members · Post to the bulletin")
            self.assertEqual(pg.count('id="area-emails"'), 1)
            sec = section(pg)
            self.assertIn('aria-labelledby="area-emails-title"', pg[at:at + 200])
            h2 = re.search(r'<h2 id="area-emails-title"[^>]*>(.*?)</h2>', sec, re.S)
            self.assertEqual(text(h2.group(1)), t("committee.mail.title", lang))
            sub = t("committee.mail.sub", lang, nn="Notes and Notables") + \
                ("" if lang == "en" else " " + t("committee.mail.in_english", lang))
            self.assertIn(sub, text(sec).replace(" ,", ","), "on /es/ it says once that they are in English")
            self.assertEqual(text(sec).count(t("committee.mail.in_english", "es")), 0 if lang == "en" else 1)
            head = sec[:sec.index('class="card cm-mail-card"')]
            self.assertEqual(head.count('<span lang="en">Notes and Notables</span>'), 0 if lang == "en" else 1,
                             "the newsletter's English name marked on /es/")

    def test_the_hero_jumps_there(self):
        """The section comes after every post (thousands of pixels down on a phone): a button of the hero's jumps to it —
        only while there is a section to jump to."""
        for case in ("emails", "none"):
            for pg, lang in self.each(case):
                hero = pg[pg.index('class="hero-actions"'):]
                hero = hero[:hero.index("</div>")]
                jumps = re.findall(r'<a class="btn-on-dark" href="#area-emails">(.*?)</a>', hero, re.S)
                self.assertEqual(len(jumps), 1 if Pages.ae[case]["shown"] else 0)
                if jumps:
                    self.assertEqual(text(jumps[0]), t("committee.mail.title", lang))
                    self.assertIn('id="area-emails"', pg)

    def test_the_subscribe_button(self):
        want = self.want["subscribeUrl"]
        for pg, lang in self.each():
            sec = section(pg)
            links = re.findall(r'<a class="btn-primary cm-mail-sub" href="([^"]+)" target="_blank" rel="noopener">(.*?)</a>', sec, re.S)
            if not want:
                self.assertEqual(links, [], "no subscribe_url: no button")
                continue
            self.assertEqual(len(links), 1)
            self.assertEqual(htmlmod.unescape(links[0][0]), want)
            self.assertEqual(text(links[0][1]), f'{t("committee.mail.subscribe", lang)} ({t("common.external", lang)})')

    def test_the_rows_and_show_all(self):
        show = len(self.want["list"])
        self.assertEqual((self.want["total"], show + len(self.want["more"])), (13, 13))
        self.assertGreaterEqual(show, 1)
        for pg, lang in self.each():
            sec = section(pg)
            first, _, rest = sec.partition("<details")
            rows = re.findall(r'<li class="cm-mail-row">(.*?)</li>', first, re.S)
            more = re.findall(r'<li class="cm-mail-row">(.*?)</li>', rest, re.S)
            self.assertEqual((len(rows), len(more)), (show, 13 - show))
            if more:
                summary = re.search(r'<summary class="cm-mail-toggle">(.*?)</summary>', rest, re.S).group(1)
                self.assertIn(t("committee.mail.show_all", lang, n=13), text(summary))
                self.assertIn('class="cm-mail-more group/mail"', sec)
            one = rows[0]
            a = re.search(r'<a class="cm-mail-link" href="([^"]+)" target="_blank" rel="noopener">(.*?)</a>', one, re.S)
            self.assertEqual(a.group(1), "https://eepurl.com/e0")
            self.assertEqual(text(a.group(2)), f'Notes & Notables “75-44” <b> ({t("common.external", lang)})',
                             "the Area's words, escaped")
            self.assertIn("Notes &amp; Notables “75-44” &lt;b&gt;", a.group(2))
            self.assertIn('<span lang="en">' if lang == "es" else "<span>Notes", a.group(2))
            self.assertIn('<time class="cm-mail-date" datetime="2026-12-28">', one)
            self.assertIn("Dec 28, 2026" if lang == "en" else "28 dic 2026", text(one))
            self.assertIn(f'<span class="badge-new">{t("common.new", lang)}</span>', (rows + more)[1])
            self.assertEqual(sum("badge-new" in r for r in rows + more), 1)
            undated = next(r for r in rows + more if "E-mail number 4" in r)
            self.assertNotIn("<time", undated)
            spans = re.findall(r'<span lang="en">', sec[sec.index('class="card cm-mail-card"'):])
            self.assertEqual(len(spans), 13 if lang == "es" else 0, "every subject lang=\"en\" on /es/")

    def test_the_archive_link(self):
        want = self.want["archiveUrl"]
        for pg, lang in self.each():
            links = re.findall(r'<p class="cm-mail-foot print:hidden"><a [^>]*href="([^"]+)" target="_blank" rel="noopener">(.*?)</a>', section(pg), re.S)
            if not want:
                self.assertEqual(links, [])
                continue
            self.assertEqual(htmlmod.unescape(links[0][0]), want)
            self.assertEqual(text(links[0][1]), f'{t("committee.mail.archive", lang)} ({t("common.external", lang)})')
            # (its arrow glued to the last word: never alone on a line of its own)
            last = t("committee.mail.archive", lang).split(" ")[-1]
            self.assertRegex(links[0][1], r'<span class="cm-mail-glue">' + re.escape(htmlmod.escape(last)) +
                             r'<svg class="icon[^"]*"[^>]*><use href="#i-arrow-up-right"')

    def test_on_paper_the_sections_own_address(self):
        """On paper a link cannot be followed and the Area's archive's address is too long to type (round 46's final
        review, UX-6): the archive link stays on the screen, and paper gets the section's own short address — the
        page's, "#area-emails" — after the words to read them all (and sign up, while the button is there)."""
        for case in ("emails", "none"):
            ae = Pages.ae[case]
            for pg, lang in self.each(case):
                if not ae["shown"]:
                    continue
                sec = section(pg)
                paper = re.findall(r'<p class="cm-mail-foot cm-mail-paper hidden print:block">(.*?)</p>', sec, re.S)
                self.assertEqual(len(paper), 1)
                words = t("committee.mail.paper_sub" if ae["subscribeUrl"] else "committee.mail.paper", lang)
                addr = ("es/" if lang == "es" else "") + "bulletin/#area-emails"
                self.assertRegex(paper[0], "^" + re.escape(htmlmod.escape(words)) +
                                 r' <span class="font-semibold" translate="no">[a-z0-9.-]+\.[a-z]+/(?:[\w-]+/)?' + re.escape(addr) + "</span>$")
                self.assertNotIn("://", paper[0])
                self.assertNotIn("<a ", paper[0])
                if ae["archiveUrl"]:
                    self.assertIn('<p class="cm-mail-foot print:hidden"><a ', sec, "the archive link: the screen's only")

    def test_without_emails(self):
        self.assertEqual(Pages.ae["none"]["total"], 0)
        for pg, lang in self.each("none"):
            if not Pages.ae["none"]["shown"]:
                self.assertNotIn('id="area-emails"', pg, "nothing to show: no section")
                continue
            sec = section(pg)
            self.assertIn(f'<p class="cm-mail-none">{t("committee.mail.none", lang)}</p>', sec)
            self.assertNotIn("cm-mail-row", sec)
            self.assertNotIn("<details", sec)

    def test_stay_updated_offers_the_sign_up(self):
        want = self.want["subscribeUrl"]
        for url, lang in (("/stay-updated/", "en"), ("/es/stay-updated/", "es")):
            with self.subTest(url=url):
                pg = Pages.built["emails"][url]
                main = pg[pg.index('<section id="email"'):pg.index('<section id="calendar"')]
                head = main[:main.index('<div class="grid')]
                area = t("stay.area_text", lang, nn="Notes and Notables")
                if not want:
                    self.assertNotIn(area, text(main).replace(" ,", ","))
                    self.assertIn(t("stay.email_sub", lang), text(head), "the digest's own head")
                    continue
                self.assertIn(area, text(main).replace(" ,", ","))
                self.assertIn(f'href="{htmlmod.escape(want)}" target="_blank" rel="noopener"', main)
                past = ("/es" if lang == "es" else "") + "/bulletin/#area-emails"
                self.assertIn(f'href="{past}"', main)
                # the head names both lists (not "Monthly digest" over the Area's card too): since round 51 "Also by
                # e-mail: …" below a group to join, "Two lists: …" as the page's first section — the committee may
                # empty both groups' links (config/site.yml links.google_group / lv_whatsapp), so the words are
                # followed from the page, never from the settings (tests/test_r51_connect.py EmptySettings: each case)
                both = "stay.email_sub_both" if '<section id="groups"' in pg else "stay.email_sub_two"
                self.assertIn(t("stay.email_eyebrow_both", lang), text(head))
                self.assertIn(t(both, lang), text(head))
                self.assertNotIn(t("stay.email_sub", lang), text(head))
                if lang == "es":
                    self.assertIn("en inglés", area, "the Spanish card says the e-mails are in English")
                    self.assertIn("en inglés", t(both, lang))
                    self.assertEqual(main.count('<span lang="en">Notes and Notables</span>'), 1)


# =========================================================================== the settings and the guides
class Docs(unittest.TestCase):
    def test_the_settings(self):
        cfg = yaml.safe_load((ROOT / "config" / "site.yml").read_text(encoding="utf-8"))
        block = cfg["sources"]["area_emails"]
        self.assertEqual(set(block), {"archive_url", "subscribe_url", "show"})
        self.assertTrue(block["archive_url"] == "" or A.email_url(block["archive_url"]), "a Mailchimp page, or off")
        # (with or without quotes, as how-to/settings.md says: `5` or `"5"` — committee.js areaEmails reads both)
        self.assertRegex(str(block["show"]).strip(), r"^[1-9]\d*$", "a number of 1 or more")

    def test_the_guides_say_it(self):
        settings = (ROOT / "how-to" / "settings.md").read_text(encoding="utf-8")
        for word in ("area_emails", "archive_url", "subscribe_url", "show", "#area-emails"):
            self.assertIn(word, settings)
        schema = (ROOT / "docs" / "DATA_SCHEMA.md").read_text(encoding="utf-8")
        self.assertIn("### area_emails.json", schema)
        self.assertIn("`area_emails.json`", schema)
        sources = (ROOT / "how-to" / "automatic-sources.md").read_text(encoding="utf-8")
        self.assertIn("area_emails.py", sources)


if __name__ == "__main__":
    unittest.main()
