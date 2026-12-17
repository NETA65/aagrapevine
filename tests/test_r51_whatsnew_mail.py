"""Round 51 · the Area's e-mails on What's New. The owner, December 16, 2026: "the mailchimp new email didnt show up on
whats new. so we need to fix that as well." (NETA 65's "Notes and Notables 75-45", sent December 15, was on
/bulletin/#area-emails only: What's New drew from every other news kind but never from data/site/area_emails.json.)

  * Plan       — build_data.plan_whatsnew with area_emails.json's rows (email_news): one entry per e-mail — id, source
                 "neta65", kind "email", its Mailchimp link, the subject as written in BOTH languages (`machine` []:
                 never translated), lang "en"; a row without a link or a subject is left out
  * NewsDate   — build_data.email_news_ts: the day it was sent (Central), whenever the site found it — found that
                 day, at that moment; found on a later day, the day's last second (11:59:59 PM Central); never before
                 noon UTC of the day nor after now; an undated one from the moment the site had it — never one of the
                 first harvest; a day too far ahead: when it was found; among the newest WHATSNEW_MAX like any entry
  * DayTop     — the owner's bug made robust: on a day with more timed entries than What's New shows (6, then
                 "Show N more"), the e-mail found after them or on a later day is the day's first entry — in the
                 plan, and on the page (community.js: its Central day's group, rank 0, no time printed); found the
                 same day, it ranks by the find: below only what appeared after it (the rule's limit, the owner's call)
  * NewBadge   — Ctx.is_new of an e-mail is /bulletin/'s rule (sent today or in the 6 days before, Central):
                 area_emails.json and whatsnew.json never disagree
  * Sources    — raw_source → "area_emails": while data/raw/area_emails.json cannot be read, the last whatsnew.json's
                 e-mail entries are kept (carry_unreadable); nothing to translate
  * WholeBuild — build_data.main on a data/raw of the test's own: the entries in whatsnew.json, nothing asked of the
                 translator, the entries kept through an unreadable raw file
  * Groups     — community.js: the Bulletin's group (chip), the envelope icon in the page's sprite, an external link,
                 _titleLang "en"; send_digest.py group_of the twin
  * Feed       — /feed.xml and /es/feed.xml (feed.11ty.js render): the item, "Area e-mail" / "Correo del Área",
                 "Correo en inglés" and <dc:language>en</dc:language> on the Spanish feed
  * Pages      — /whats-new/, /es/whats-new/ and the search's "Just added" built from a whatsnew.json of the test's own
                 (ONLY + SITE_DATA): the entry under the day it was sent with no time, its link (a new tab), lang="en"
                 and the "EN" pill on /es/
  * RealData   — the day's data/raw/area_emails.json through the same code (a test of the code: skipped when the data
                 has no e-mail; never a fixed expectation of the data — its newest WHATSNEW_MAX rows, all What's New
                 can hold)

Every clock is fixed (Ctx's, run_js now=…) except the WholeBuild's and RealData's, whose answers do not depend on the day.

    python -m unittest tests.test_r51_whatsnew_mail -v
"""
from __future__ import annotations

import html as htmlmod
import json
import re
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from scripts.notify import send_digest as D  # noqa: E402
from scripts.sync import area_emails as A  # noqa: E402
from scripts.sync import build_data as B  # noqa: E402
from scripts.sync import common  # noqa: E402

I18N = {k: v for f in ("common.json", "community.json", "committee.json")
        for k, v in json.loads((ROOT / "src" / "_i18n" / f).read_text(encoding="utf-8")).items()}
FIRST_HARVEST = "2026-12-10T21:58:00Z"          # area_emails' first read (as on the site)
NOW = "2026-12-16T15:00:00Z"


def t(key: str, lang: str) -> str:
    return I18N[key][lang]


def raw_item(n: int, date: str | None, first_seen: str = FIRST_HARVEST, title: str | None = None,
             url: str | None = None, pos: int = 0) -> dict:
    it = A.to_item({"date": date, "title": title if title is not None else f"E-mail {n}",
                    "url": url or f"https://eepurl.com/e{n}", "position": pos})
    it["first_seen"] = first_seen
    return it


def ctx_at(items: list[dict], now: str = NOW, birth: str | None = FIRST_HARVEST) -> B.Ctx:
    """A Ctx at `now` whose data/raw/area_emails.json holds `items`, first harvested at `birth`."""
    ctx = B.Ctx(offline=True)
    at = datetime.fromisoformat(now.replace("Z", "+00:00"))
    ctx.now, ctx.now_ts, ctx.today_local = at, at.timestamp(), at.astimezone(ctx.tz).date()
    ctx.raw = {"area_emails": {"updated": now, "ok": True, "items": items, "first_harvest": birth}}
    if birth:
        ctx.births["area_emails"] = B.ts(birth)
    return ctx


def plan_of(ctx: B.Ctx, cols: dict | None = None) -> list[tuple[float, dict]]:
    return B.plan_whatsnew(ctx, cols or {}, B.build_area_emails(ctx)["items"])


# The real newest e-mail of December 15, 2026 and an older one (as data/raw/area_emails.json has them)
NOTES = raw_item(0, "2026-12-15", "2026-12-16T03:08:04Z", "Notes and Notables 75-45", "https://eepurl.com/DZ2kE6YDML")
ORIENT = raw_item(1, "2026-12-03", FIRST_HARVEST,
                  "2027 Winter Orientations for new GSRs, DCMs, and Trusted Servants", "https://eepurl.com/NjLS4iIvO3")


# =========================================================================== the plan
class Plan(unittest.TestCase):
    def test_one_entry_per_email(self):
        ctx = ctx_at([NOTES, ORIENT])
        plan = plan_of(ctx)
        self.assertEqual([it["id"] for _, it in plan], ["mail:eepurl.com/DZ2kE6YDML", "mail:eepurl.com/NjLS4iIvO3"])
        self.assertEqual(plan[0][1], {
            "id": "mail:eepurl.com/DZ2kE6YDML", "source": "neta65", "kind": "email", "url": "https://eepurl.com/DZ2kE6YDML",
            "title": "Notes and Notables 75-45", "summary": "", "lang": "en", "date": "2026-12-15",
            "first_seen": "2026-12-16T03:08:04Z", "image": None, "tags": [], "category": None, "status": "ok", "extra": {},
            "i18n": {"title": {"en": "Notes and Notables 75-45", "es": "Notes and Notables 75-45"},
                     "summary": {"en": "", "es": ""}},
            "machine": []})
        # the keys a site item has, in their order (build_data ITEM_KEYS), then i18n and machine
        self.assertEqual(list(plan[0][1])[:len(B.ITEM_KEYS)], list(B.ITEM_KEYS))

    def test_the_rows_bulletin_shows(self):
        """The entries are made from area_emails.json's rows (build_area_emails): a link that is not Mailchimp's and a
        subject left empty stay out of What's New as they stay out of /bulletin/."""
        items = [NOTES, raw_item(2, "2026-12-14", url="https://example.org/x"), raw_item(3, "2026-12-14", title=" ")]
        self.assertEqual([it["id"] for _, it in plan_of(ctx_at(items))], ["mail:eepurl.com/DZ2kE6YDML"])
        # a kept area_emails.json a person edited: a row without an id, a link or a subject, or not a row at all
        rows = [{"id": "", "url": "https://eepurl.com/a", "title": "A"}, {"id": "mail:b", "url": "", "title": "B"},
                {"id": "mail:c", "url": "https://eepurl.com/c", "title": "  "}, "mail:d", None,
                {"id": "mail:e", "url": "https://eepurl.com/e", "title": "E", "date": "2026-12-14"}]
        self.assertEqual([it["id"] for _, it in B.plan_whatsnew(ctx_at([]), {}, rows)], ["mail:e"])

    def test_without_emails_nothing_changes(self):
        ctx = ctx_at([NOTES])
        self.assertEqual(B.plan_whatsnew(ctx, {}), [], "plan_whatsnew(ctx, cols) as before: no e-mail")
        self.assertEqual(B.plan_whatsnew(ctx, {}, None), [])
        self.assertEqual(B.plan_whatsnew(ctx, {}, []), [])

    def test_never_translated(self):
        """Their two languages are the subject itself and nothing is machine-made. (What guards "no translation job" is
        WholeBuild.test_the_entries: build_data.main hands no subject to the translator and leaves no translation
        pending — the entries are in no `cols` list, the only lists plan_translations reads.)"""
        for _, it in plan_of(ctx_at([NOTES, ORIENT])):
            self.assertEqual(it["i18n"]["title"], {"en": it["title"], "es": it["title"]})
            self.assertEqual(it["machine"], [])


# =========================================================================== the news date
class NewsDate(unittest.TestCase):
    def wn(self, items: list[dict], **kw) -> dict[str, str]:
        ctx = ctx_at(items, **kw)
        return {it["id"]: it["wn_date"] for it in B.materialize_whatsnew(plan_of(ctx))}

    def central_day(self, wn_date: str) -> str:
        return B.local_day(ctx_at([]), wn_date)

    def test_the_day_it_was_sent(self):
        got = self.wn([NOTES, ORIENT])
        self.assertEqual(got, {
            # found that evening (9:08 PM Central on the 15th): when the site found it
            "mail:eepurl.com/DZ2kE6YDML": "2026-12-16T03:08:04Z",
            # found by the first harvest a week later: the last second of its day (11:59:59 PM Central, December 3)
            "mail:eepurl.com/NjLS4iIvO3": "2026-12-04T05:59:59Z"},
            "a dated e-mail is news on its day — the first harvest's too (its date is when it was sent)")
        self.assertEqual({k: self.central_day(v) for k, v in got.items()},
                         {"mail:eepurl.com/DZ2kE6YDML": "2026-12-15", "mail:eepurl.com/NjLS4iIvO3": "2026-12-03"},
                         "What's New's Central-time day headings: the day it was sent")

    def test_its_time_within_the_day(self):
        cases = [
            # (date, first_seen, now) → wn_date
            ("2026-12-14", "2026-12-14T08:00:00Z", NOW, "2026-12-14T12:00:00Z"),    # found at 2 AM: never before noon UTC
            ("2026-12-14", "2026-12-14T22:15:00Z", NOW, "2026-12-14T22:15:00Z"),    # 4:15 PM: as found
            ("2026-12-14", "2026-12-15T05:59:59Z", NOW, "2026-12-15T05:59:59Z"),    # 11:59:59 PM: still that day
            ("2026-12-14", "2026-12-15T06:00:00Z", NOW, "2026-12-15T05:59:59Z"),    # midnight: the day before's end
            ("2026-12-14", "2026-12-01T10:00:00Z", NOW, "2026-12-14T12:00:00Z"),    # "found" before it was sent: noon
            ("2026-12-14", None, NOW, "2026-12-15T05:59:59Z"),                      # no first_seen: now, so its day's end
            ("2026-12-16", None, NOW, NOW),                                        # … of today: now
            ("2026-12-16", "2026-12-20T10:00:00Z", NOW, NOW),                      # a first_seen ahead: never after now
            ("2026-12-16", "2026-12-16T09:00:00Z", "2026-12-16T10:00:00Z",          # today, read at 4 AM Central: noon
             "2026-12-16T12:00:00Z"),                                              # UTC, as before (6 AM CST, that day)
            ("2026-08-14", "2026-08-20T10:00:00Z", NOW, "2026-08-15T04:59:59Z"),    # summer: 11:59:59 PM CDT (UTC-5)
            ("2026-11-01", "2026-11-03T10:00:00Z", NOW, "2026-11-02T05:59:59Z"),    # the day clocks go back: 25 hours
        ]
        for day, first_seen, now, want in cases:
            with self.subTest(day=day, first_seen=first_seen, now=now):
                it = raw_item(1, day)
                it["first_seen"] = first_seen
                got = self.wn([it], now=now, birth=None)["mail:eepurl.com/e1"]
                self.assertEqual(got, want)
                self.assertEqual(self.central_day(got), day, "its Central day never moves")

    def test_an_undated_email_counts_from_when_the_site_had_it(self):
        items = [raw_item(1, None, FIRST_HARVEST), raw_item(2, None, "2026-12-11T09:00:00Z"),
                 raw_item(3, None, "2026-12-14T16:30:00Z")]
        self.assertEqual(self.wn(items), {"mail:eepurl.com/e3": "2026-12-14T16:30:00Z"},
                         "never one of the first harvest (nor within 2 days of it): that is not news")

    def test_a_source_without_a_first_harvest(self):
        self.assertEqual(self.wn([raw_item(1, None, "2026-12-14T16:30:00Z")], birth=None),
                         {"mail:eepurl.com/e1": "2026-12-14T16:30:00Z"})

    def test_a_day_ahead(self):
        # a day more than one day ahead (a hand edit): when the site first had it
        got = self.wn([raw_item(1, "2026-12-25", "2026-12-14T16:30:00Z"), raw_item(2, "2026-12-17", "2026-12-14T16:30:00Z")])
        self.assertEqual(got, {"mail:eepurl.com/e1": "2026-12-14T16:30:00Z", "mail:eepurl.com/e2": "2026-12-17T12:00:00Z"})

    def test_among_the_newest_like_any_entry(self):
        ctx = ctx_at([NOTES, ORIENT])
        posts = [{"id": f"ig:p{n:03d}", "source": "instagram", "kind": "post", "date": f"2026-12-{5 + n % 10:02d}T18:00:00Z",
                  "first_seen": f"2026-12-{5 + n % 10:02d}T18:10:00Z", "extra": {}} for n in range(B.WHATSNEW_MAX)]
        plan = plan_of(ctx, {"instagram": posts})
        ids = [it["id"] for _, it in plan]
        self.assertEqual(len(ids), B.WHATSNEW_MAX)
        self.assertIn("mail:eepurl.com/DZ2kE6YDML", ids)
        self.assertNotIn("mail:eepurl.com/NjLS4iIvO3", ids, "December 3 is older than the newest 150")
        at = ids.index("mail:eepurl.com/DZ2kE6YDML")
        self.assertTrue(all(wn >= plan[at][0] for wn, _ in plan[:at]) and all(wn <= plan[at][0] for wn, _ in plan[at:]),
                        "in the order of the news dates")


# =========================================================================== first of its day
# entries What's New shows per day before "Show N more" (the page's own setting)
CAP = int(re.search(r"set CAP = (\d+)", (ROOT / "src" / "pages" / "whats-new.njk").read_text(encoding="utf-8")).group(1))

DAY_JS = r"""
out(input.map((items) => filters.cmWnDays(filters.cmWnPrepare(items), "en").map((d) => ({
  ymd: d.ymd, items: d.items.map((i) => ({ id: i.id, rank: i._rankAll, hasTime: i._hasTime })) }))));
"""


def timed_posts(n: int, first: str, last: str) -> list[dict]:
    """n Instagram posts with a time, from `first` to `last` (UTC), as instagram.json has them."""
    a, b = (datetime.fromisoformat(v.replace("Z", "+00:00")) for v in (first, last))
    posts = []
    for k in range(n):
        at = B.to_iso(a + (b - a) * k / (n - 1))
        posts.append({"id": f"ig:Day{k:02d}", "source": "instagram", "kind": "post",
                      "url": f"https://www.instagram.com/p/Day{k:02d}/", "title": f"Post {k}", "summary": "", "lang": "en",
                      "date": at, "first_seen": at, "category": "gv", "status": "ok", "tags": [], "image": None,
                      "extra": {"shortcode": f"Day{k:02d}", "account": "gv"},
                      "i18n": {"title": {"en": f"Post {k}", "es": f"Publicación {k}"}, "summary": {"en": "", "es": ""}},
                      "machine": ["es"]})
    return posts


class DayTop(unittest.TestCase):
    """The owner's bug made robust ("the mailchimp new email didnt show up on whats new"): the archive gives the day
    only, so at noon UTC (6 AM CST / 7 AM CDT) an e-mail sat below every timed entry of its day — on a busy day behind
    "Show N more". Found after the day's other entries, or on a later day, it is now the day's first entry; found the
    same day, it ranks by when the site found it (build_data.email_news_ts — the same-day limit is pinned below)."""

    CASES = (
        # (the e-mail, its day, its posts: CAP + 1 with a time, from 8 AM Central to …)
        (ORIENT, "2026-12-03", "2026-12-03T14:00:00Z", "2026-12-04T05:30:00Z"),   # … 11:30 PM; found a week later
        (NOTES, "2026-12-15", "2026-12-15T14:00:00Z", "2026-12-16T02:30:00Z"),    # … 8:30 PM; found at 9:08 PM
    )

    def plan(self, mail: dict, first: str, last: str) -> list[tuple[float, dict]]:
        return plan_of(ctx_at([mail]), {"instagram": timed_posts(CAP + 1, first, last)})

    def test_first_of_its_day_in_the_plan(self):
        ctx = ctx_at([])
        for mail, day, first, last in self.CASES:
            with self.subTest(day=day):
                plan = self.plan(mail, first, last)
                of_day = [it["id"] for wn, it in plan
                          if B.local_day(ctx, B.to_iso(datetime.fromtimestamp(wn, timezone.utc))) == day]
                self.assertEqual(len(of_day), CAP + 2, "all on the e-mail's Central day")
                self.assertEqual(of_day[0], mail["id"],
                                 f"the e-mail first of its day — at noon UTC it was the last (the {CAP + 2}th: folded)")

    def test_first_of_its_day_on_the_page(self):
        from nodejs import run_js
        plans = [B.materialize_whatsnew(self.plan(mail, first, last)) for mail, _, first, last in self.CASES]
        got = run_js(self, DAY_JS, data=plans, now=NOW)
        for (mail, day, _, _), days in zip(self.CASES, got):
            with self.subTest(day=day):
                self.assertEqual([d["ymd"] for d in days], [day], "one day heading: the day it was sent (Central)")
                items = days[0]["items"]
                self.assertEqual(items[0], {"id": mail["id"], "rank": 0, "hasTime": False},
                                 "shown first (data-rank-all 0 < CAP), with no time: its date has none (no \"11:59 PM\")")
                self.assertTrue(all(i["hasTime"] for i in items[1:]), "the posts keep their times")
                self.assertEqual([i["rank"] for i in items], list(range(CAP + 2)))

    def test_found_the_same_day_ranks_by_the_find(self):
        """The rule's limit, as the task set it: an e-mail found on the day it was sent keeps the moment of the find, so
        what appeared after it sits above it — 6 or more of those (a morning e-mail found by update.yml's midday run on
        a busy day) and it is still behind "Show N more". Making it first of its day whatever came later is the owner's
        decision, not this rule (docs/DATA_SCHEMA.md, the e-mails' news date)."""
        ctx = ctx_at([])
        found = "2026-12-14T20:00:00Z"                                  # 2 PM Central on the 14th, the day sent
        mail, mail_id = raw_item(1, "2026-12-14", found), "mail:eepurl.com/e1"
        posts = timed_posts(CAP + 1, "2026-12-14T14:00:00Z", "2026-12-15T04:00:00Z")    # 8 AM to 10 PM Central
        plan = plan_of(ctx_at([mail]), {"instagram": posts})
        of_day = [it["id"] for wn, it in plan
                  if B.local_day(ctx, B.to_iso(datetime.fromtimestamp(wn, timezone.utc))) == "2026-12-14"]
        later = [p["id"] for p in posts if B.ts(p["date"]) > B.ts(found)]
        self.assertEqual(len(of_day), CAP + 2, "all on the e-mail's Central day")
        self.assertEqual(of_day.index(mail_id), len(later),
                         "below what appeared after the find, above what was there before it")
        self.assertEqual(of_day[:len(later)], sorted(later, reverse=True))
        self.assertTrue(0 < len(later) < CAP + 1 and of_day[-1] != mail_id)


# =========================================================================== "New"
class NewBadge(unittest.TestCase):
    def test_bulletins_rule(self):
        items = [raw_item(1, "2026-12-04")]
        for now, new in (("2026-12-11T05:30:00Z", True), ("2026-12-11T06:30:00Z", False)):
            with self.subTest(now=now):
                ctx = ctx_at(items, now=now)
                row = B.build_area_emails(ctx)["items"][0]
                entry = B.materialize_whatsnew(plan_of(ctx))[0]
                self.assertEqual(row["is_new"], new, "Dec 4 is 6 days before Dec 10 (Central) — not Dec 11")
                self.assertEqual(ctx.is_new(entry, B.raw_source(entry)), new, "What's New says the same")
                self.assertEqual(B.area_email_new(ctx, entry), new)

    def test_not_ctxs_14_days(self):
        ctx = ctx_at([ORIENT])                   # sent Dec 3, today Dec 16: 13 days — "New" for a story, not an e-mail
        entry = B.materialize_whatsnew(plan_of(ctx))[0]
        self.assertFalse(ctx.is_new(entry, "area_emails"))
        self.assertTrue(ctx.is_new({**entry, "kind": "article", "source": "grapevine"}, "articles"))

    def test_an_undated_one_by_the_day_the_site_had_it(self):
        ctx = ctx_at([raw_item(1, None, "2026-12-14T16:30:00Z")])
        self.assertTrue(ctx.is_new(B.materialize_whatsnew(plan_of(ctx))[0], "area_emails"))


# =========================================================================== its raw source
class Sources(unittest.TestCase):
    def test_raw_source(self):
        self.assertEqual(B.raw_source({"kind": "email", "source": "neta65"}), "area_emails")
        self.assertEqual(B.site_source({"kind": "email", "source": "neta65"}), "area_emails")
        # (the others as before)
        self.assertEqual(B.raw_source({"kind": "announcement", "source": "committee"}), "announcements")
        self.assertEqual(B.raw_source({"kind": "post", "source": "instagram"}), "instagram")

    def test_kept_while_the_raw_file_cannot_be_read(self):
        ctx = ctx_at([])
        ctx.unreadable = {"area_emails"}
        mail = {**B.email_news({"id": "mail:eepurl.com/x", "url": "https://eepurl.com/x", "title": "X", "date": "2026-12-15"}),
                "wn_date": "2026-12-16T05:59:59Z", "is_new": True}
        old_post = {"id": "ig:old", "source": "instagram", "kind": "post", "wn_date": "2026-12-14T12:00:00Z"}
        new_post = {"id": "ig:new", "source": "instagram", "kind": "post", "wn_date": "2026-12-16T12:00:00Z"}
        doc = B.carry_unreadable(ctx, "whatsnew", {"updated": NOW, "items": [new_post]},
                                 {"updated": "x", "items": [mail, old_post]})
        self.assertEqual([i["id"] for i in doc["items"]], ["ig:new", "mail:eepurl.com/x"],
                         "the e-mail's entry of the last build back, in its place; the other sources' as they are now")


# =========================================================================== build_data.main
class WholeBuild(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gv-r51-build-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.raw, self.out = self.tmp / "raw", self.tmp / "site"
        self.raw.mkdir()
        for p in (mock.patch.object(common, "RAW_DIR", self.raw), mock.patch.object(B, "RAW_DIR", self.raw)):
            p.start()
            self.addCleanup(p.stop)
        env = {"source": "area_emails", "updated": "2026-12-10T14:00:00Z", "attempted": "2026-12-10T14:00:00Z",
               "ok": True, "error": None, "stats": {"listed": 2}, "first_harvest": FIRST_HARVEST,
               "items": [NOTES, ORIENT, raw_item(5, None, FIRST_HARVEST)]}
        (self.raw / "area_emails.json").write_text(json.dumps(env), encoding="utf-8")
        (self.tmp / "g.yml").write_text("keep: []\n", encoding="utf-8")
        (self.tmp / "o.yml").write_text("{}\n", encoding="utf-8")
        self.cfg = {**common.load_config(), "recurring_events": [], "meeting": {}}
        self.cfg["sources"] = {**(self.cfg.get("sources") or {}), "ics_feeds": []}
        self.asked: list[str] = []

    def build(self) -> dict:
        real = B.T.Translator
        asked = self.asked

        class Counting(real):
            """Every text I18n.run hands the translator (each job, cached or not)."""
            def translate(self, texts, *a, **kw):
                asked.extend(texts)
                return super().translate(texts, *a, **kw)

            def translate_markdown(self, md, *a, **kw):
                asked.append(md)
                return super().translate_markdown(md, *a, **kw)

        with mock.patch.object(B, "load_config", lambda: self.cfg), mock.patch.object(B, "STATE_DIR", self.tmp / "state"), \
                mock.patch.object(B.T, "Translator", lambda **kw: Counting(cache_path=self.tmp / "cache.json", use_model=False,
                                                                           glossary_path=self.tmp / "g.yml",
                                                                           overrides_path=self.tmp / "o.yml",
                                                                           models_dir=self.tmp / "models", download=False)), \
                mock.patch.object(B.T, "_DEFAULT", None):
            self.assertEqual(B.main(["--out", str(self.out), "--offline", "--no-translate"]), 0)
        return {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in self.out.glob("*.json")}

    def test_the_entries(self):
        got = self.build()
        mails = [i for i in got["whatsnew"]["items"] if i["kind"] == "email"]
        self.assertEqual([(i["id"], i["wn_date"]) for i in mails], [("mail:eepurl.com/DZ2kE6YDML", "2026-12-16T03:08:04Z"),
                                                                     ("mail:eepurl.com/NjLS4iIvO3", "2026-12-04T05:59:59Z")],
                         "on the day each was sent (Central): when the site found it that evening, the day's end when "
                         "found later; the undated e-mail of the first harvest is not news")
        rows = {r["id"]: r for r in got["area_emails"]["items"]}
        self.assertEqual(len(rows), 3, "/bulletin/ lists all three")
        for i in mails:
            with self.subTest(id=i["id"]):
                self.assertEqual((i["title"], i["url"], i["date"], i["is_new"]),
                                 (rows[i["id"]]["title"], rows[i["id"]]["url"], rows[i["id"]]["date"], rows[i["id"]]["is_new"]))
                self.assertEqual((i["source"], i["lang"], i["machine"]), ("neta65", "en", []))
                self.assertEqual(i["i18n"]["title"], {"en": i["title"], "es": i["title"]})
        self.assertEqual(got["status"]["translations"]["pending"], 0)
        subjects = {i["title"] for i in got["area_emails"]["items"]}
        self.assertEqual(subjects & set(self.asked), set(), "no subject is ever given to the translator")
        self.assertEqual(got["status"]["counts"]["whatsnew"], len(got["whatsnew"]["items"]))

    def test_kept_while_the_raw_file_cannot_be_read(self):
        first = self.build()
        (self.raw / "area_emails.json").write_text("{ not json", encoding="utf-8")
        got = self.build()
        self.assertEqual([i for i in got["whatsnew"]["items"] if i["kind"] == "email"],
                         [i for i in first["whatsnew"]["items"] if i["kind"] == "email"],
                         "the last build's e-mail entries, as /bulletin/ keeps its list (carry_unreadable)")
        self.assertEqual(got["area_emails"], first["area_emails"])


# =========================================================================== the pages' helpers
GROUPS_JS = r"""
const C = await imp("eleventy/filters/community.js");
const items = input;
const prepared = filters.cmWnPrepare(items);
const mail = prepared.find((i) => i.kind === "email");
out({
  group: C.groupOf(items[0]),
  mail: { group: mail._group, icon: mail._icon, tone: mail._tone, ext: mail._ext, titleLang: mail._titleLang,
          docLang: mail._docLang, href: C.hrefOf(mail, "es") },
  others: prepared.filter((i) => i.kind !== "email").map((i) => [i.id, i._titleLang]),
  chips: filters.cmWnChips(prepared),
  icons: C.WN_ICONS.includes("mail"),
  sprite: filters.cmIconSprite(C.WN_ICONS).includes('id="cmi-mail"'),
});
"""


def wn_mail(n: int, title: str, day: str, first_seen: str, is_new: bool = False) -> dict:
    """A whatsnew.json entry of one of the Area's e-mails, as build_data writes it on NOW (its news date: email_news_ts)."""
    it = B.email_news({"id": f"mail:eepurl.com/m{n}", "url": f"https://eepurl.com/m{n}", "title": title, "date": day,
                       "first_seen": first_seen})
    return B.materialize_whatsnew([(B.email_news_ts(ctx_at([]), it), {**it, "is_new": is_new})])[0]


WN_ITEMS = [
    wn_mail(1, "Notes and Notables 75-45", "2026-12-15", "2026-12-16T03:08:04Z", True),
    {"id": "ig:Wn51Post0001", "source": "instagram", "kind": "post", "url": "https://www.instagram.com/p/Wn51Post0001/",
     "title": "Gratitude is an action word", "summary": "", "lang": "en", "date": "2026-12-14T12:30:15Z",
     "first_seen": "2026-12-14T17:34:34Z", "category": "gv", "status": "ok", "tags": [], "image": None,
     "extra": {"shortcode": "Wn51Post0001", "account": "gv"}, "wn_date": "2026-12-14T12:30:15Z", "is_new": True,
     "i18n": {"title": {"en": "Gratitude is an action word", "es": "La gratitud es una palabra de acción"},
              "summary": {"en": "", "es": ""}}, "machine": ["es"]},
    {"id": "ann:wn51-workshop", "source": "committee", "kind": "announcement", "url": "/bulletin/#wn51-workshop",
     "title": "Workshop on Saturday", "summary": "", "lang": "en", "date": "2026-12-13", "first_seen": "2026-12-13T16:00:00Z",
     "category": "manual", "status": "ok", "tags": [], "image": None, "extra": {"slug": "wn51-workshop"},
     "wn_date": "2026-12-13T12:00:00Z", "is_new": True,
     "i18n": {"title": {"en": "Workshop on Saturday", "es": "Taller el sábado"}, "summary": {"en": "", "es": ""}},
     "machine": []},
    # a subject with a "/" and an "&": escaped, a line break allowed after the "/" — inside the lang="en" span
    wn_mail(2, "Agenda Items & Updates 12/2026", "2026-12-12", "2026-12-12T20:00:00Z"),
]


class Groups(unittest.TestCase):
    def test_the_bulletins_group(self):
        from nodejs import run_js
        r = run_js(self, GROUPS_JS, data=WN_ITEMS, now=NOW)
        self.assertEqual(r["group"], "announcement")
        self.assertEqual(r["mail"], {"group": "announcement", "icon": "mail", "tone": "vine", "ext": True,
                                     "titleLang": "en", "docLang": "en", "href": "https://eepurl.com/m1"})
        self.assertEqual(r["others"], [["ig:Wn51Post0001", ""], ["ann:wn51-workshop", ""]],
                         "only a title no page translates gets a language of its own")
        self.assertIn({"key": "announcement", "count": 3, "icon": "megaphone"}, r["chips"],
                      "no chip of its own: the Bulletin's counts its two e-mails and its post")
        self.assertNotIn("email", [c["key"] for c in r["chips"]])
        self.assertTrue(r["icons"] and r["sprite"], "the envelope is in What's New's icon sprite")

    def test_the_digests_twin(self):
        self.assertEqual(D.group_of({"kind": "email", "source": "neta65"}), "announcement")
        self.assertNotIn("area_emails", D.NEWS_SOURCES, "the digest reads no file with the e-mails: never twice")


# =========================================================================== the RSS feeds
FEED_JS = r"""
const feed = await imp("src/pages/feed.11ty.js");
const site = { url: "https://example.org", built: "2026-12-16T15:00:00Z" };
const res = {};
for (const lang of ["en", "es"]) {
  res[lang] = feed.render.call({ t: (k, l, v) => filters.t(k, l, v), fmtDate: () => "" },
                               { site, db: { whatsnew: { items: input.items } }, lang, languages: ["en", "es"] });
}
out(res);
"""


class Feed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = None

    def setUp(self):
        if Feed.r is None:
            from nodejs import run_js
            Feed.r = run_js(self, FEED_JS, data={"items": WN_ITEMS}, now=NOW)

    def item(self, lang: str, guid: str) -> str:
        items = re.findall(r"<item>.*?</item>", Feed.r[lang], re.S)
        found = [it for it in items if f'<guid isPermaLink="false">{guid}</guid>' in it]
        self.assertEqual(len(found), 1, guid)
        return found[0]

    def test_the_item(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                it = self.item(lang, "mail:eepurl.com/m1")
                kind = t("kind.email", lang)
                self.assertIn("<title>Notes and Notables 75-45</title>", it, "the subject as written, in both feeds")
                self.assertIn("<link>https://eepurl.com/m1</link>", it, "the e-mail itself")
                # when the site found it, 9:08 PM Central on the 15th, the day it was sent (email_news_ts)
                self.assertIn("<pubDate>Wed, 16 Dec 2026 03:08:04 GMT</pubDate>", it)
                self.assertEqual(re.findall(r"<category>(.*?)</category>", it), [kind, "NETA 65"])
                desc = htmlmod.unescape(re.search(r"<description>(.*?)</description>", it, re.S).group(1))
                want = f"NETA 65 · {kind}" + (" · " + t("community.wn.mail_en", "es") if lang == "es" else "")
                self.assertEqual(desc, f"<p><em>{want}</em></p>")
                self.assertNotIn(t("common.auto_translated", lang), desc)
                self.assertEqual(it.count("<dc:language>en</dc:language>"), 1 if lang == "es" else 0,
                                 "the Spanish feed says the item is in English")

    def test_the_other_items_unchanged(self):
        for lang in ("en", "es"):
            post = self.item(lang, "ig:Wn51Post0001")
            self.assertNotIn("dc:language", post)
            self.assertIn(f"<category>{t('community.group.post', lang)}</category>", post)
        # (the escaped "&" of the second e-mail's subject)
        self.assertIn("<title>Agenda Items &amp; Updates 12/2026</title>", self.item("es", "mail:eepurl.com/m2"))


# =========================================================================== the built pages
PAGES_JS = r"""
process.env.ONLY = "whats-new.njk,search.njk";
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r51-wn-"));
try {
  const elev = new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js" });
  const pages = await elev.toJSON();
  out(Object.fromEntries(pages.filter((p) => ["/whats-new/", "/es/whats-new/", "/search/", "/es/search/"].includes(p.url))
    .map((p) => [p.url, p.content])));
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""


def words(s: str) -> str:
    return re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


class Pages(unittest.TestCase):
    """/whats-new/, /es/whats-new/ and the search's "Just added" (/search/, /es/search/) built from a whatsnew.json of
    the test's own (SITE_DATA: every other file is missing — empty lists, as db.js reads a missing file)."""
    built: dict | None = None

    def setUp(self):
        if Pages.built is None:
            from nodejs import run_js
            with tempfile.TemporaryDirectory(prefix="gv-r51-data-") as folder:
                Path(folder, "whatsnew.json").write_text(json.dumps({"updated": NOW, "fixture": False, "items": WN_ITEMS}),
                                                         encoding="utf-8")
                Pages.built = run_js(self, PAGES_JS, now=NOW, timeout=900,
                                     env={"SITE_DATA": folder, "WRITERS_ARCHIVE": "", "STRICT_BUILD": "", "ONLY": ""})
        self.assertEqual(set(Pages.built), {"/whats-new/", "/es/whats-new/", "/search/", "/es/search/"})

    def entry(self, url: str, href: str) -> str:
        pg = Pages.built[url]
        at = pg.index(f'href="{href}"')
        start = pg.rindex('<li class="cm-entry', 0, at)
        return pg[start:pg.index("</li>", at) + 5]

    def test_the_entry(self):
        for url, lang in (("/whats-new/", "en"), ("/es/whats-new/", "es")):
            with self.subTest(url=url):
                li = self.entry(url, "https://eepurl.com/m1")
                self.assertIn('data-kind="announcement"', li, "the Bulletin chip shows it")
                self.assertIn('<use href="#cmi-mail"/>', li, "an envelope")
                self.assertIn("NETA 65</span>", li)
                self.assertRegex(li, r'<span class="min-w-0 whitespace-normal!">' + re.escape(t("kind.email", lang)) + "</span>")
                link = re.search(r'<a href="https://eepurl.com/m1" class="cm-entry-link[^"]*"([^>]*)>(.*?)</a>', li, re.S)
                self.assertEqual(link.group(1).strip(), 'target="_blank" rel="noopener"', "the e-mail on Mailchimp: a new tab")
                subject = "Notes and Notables 75-45"
                self.assertEqual(link.group(2), (f'<span lang="en">{subject}</span>' if lang == "es" else subject)
                                 + f'<span class="sr-only"> {t("community.new_tab", lang)}</span>')
                self.assertNotIn(t("common.auto_translated", lang), li, "nothing was translated")
                # under the day it was sent (Central — found at 9:08 PM that day: wn_date 03:08 UTC on the 16th), with
                # no time of day: the archive gives the day only
                pg = Pages.built[url]
                day = re.findall(r'<li class="cm-day" data-day="([\d-]+)"', pg[:pg.index('href="https://eepurl.com/m1"')])
                self.assertEqual(day[-1:], ["2026-12-15"])
                self.assertNotIn("<time", li)
                pill = re.findall(r'<span class="badge-muted uppercase" title="([^"]*)"><span aria-hidden="true">(\w+)</span>', li)
                self.assertEqual(pill, [(t("community.wn.mail_en", "es"), "en")] if lang == "es" else [],
                                 "on /es/: an \"EN\" pill — Correo en inglés")
                self.assertIn('id="cmi-mail"', Pages.built[url], "the page's sprite has the envelope")

    def test_a_subject_with_a_slash_and_an_ampersand(self):
        li = self.entry("/es/whats-new/", "https://eepurl.com/m2")
        self.assertIn('<span lang="en">Agenda Items &amp; Updates 12/<wbr>2026</span>', li)
        self.assertIn("Agenda Items &amp; Updates 12/<wbr>2026<span", self.entry("/whats-new/", "https://eepurl.com/m2"))

    def test_the_other_entries_have_no_language_of_their_own(self):
        for url in ("/whats-new/", "/es/whats-new/"):
            for href in ("https://www.instagram.com/p/Wn51Post0001/", "/es/bulletin/#wn51-workshop" if url.startswith("/es/")
                         else "/bulletin/#wn51-workshop"):
                with self.subTest(url=url, href=href):
                    self.assertNotIn('<span lang="', re.search(r"<h3.*?</h3>", self.entry(url, href), re.S).group(0))

    def test_the_bulletin_chip_counts_them(self):
        for url, lang in (("/whats-new/", "en"), ("/es/whats-new/", "es")):
            with self.subTest(url=url):
                chip = re.search(r"@click=\"setFilter\('announcement'\)\">(.*?)</button>", Pages.built[url], re.S)
                self.assertEqual(words(chip.group(1)), f"{t('community.group.announcement', lang)} 3")
                self.assertNotIn("setFilter('email')", Pages.built[url])

    def test_just_added_on_the_search_page(self):
        for url, lang, day in (("/search/", "en", "Dec 15, 2026"), ("/es/search/", "es", "15 dic 2026")):
            with self.subTest(url=url):
                pg = Pages.built[url]
                link = re.search(r'<a class="hero-aside-link" href="https://eepurl.com/m1"([^>]*)>(.*?)</a>', pg, re.S)
                self.assertIsNotNone(link, "the newest entry of its kind")
                self.assertEqual(link.group(1).strip(), 'target="_blank" rel="noopener"')
                label = '<span class="hero-aside-link-label"' + (' lang="en"' if lang == "es" else "") + \
                        ">Notes and Notables 75-45</span>"
                self.assertIn(label, link.group(2))
                text = re.search(r'<span class="hero-aside-link-text">(.*?)</span>', link.group(2)).group(1)
                self.assertEqual(text.replace(" ", " "), f"{t('kind.email', lang)} · {day}")


# =========================================================================== the day's data, through the code
class RealData(unittest.TestCase):
    """The day's data/raw/area_emails.json through the code (whatever it holds: no fixed expectation of the data)."""

    def test_every_email_of_the_day_becomes_an_entry(self):
        raw = common.read_json(B.RAW_DIR / "area_emails.json") or {}
        if not B.live(raw.get("items") or []):
            self.skipTest("the day's data has no Area e-mail")
        ctx = B.Ctx(offline=True)
        ctx.load_raw()
        if "area_emails" in ctx.unreadable:
            self.skipTest("data/raw/area_emails.json cannot be read today")
        every = B.build_area_emails(ctx)["items"]            # newest first (area_emails.sort_key)
        # its newest WHATSNEW_MAX rows: all What's New can hold, so the plan cuts none of them (the raw file keeps up to
        # area_emails.KEEP_MAX — 300 — and passes 150 in about two years); the cut itself, at the newest WHATSNEW_MAX
        # entries of every kind, is NewsDate.test_among_the_newest_like_any_entry's
        rows = every[:B.WHATSNEW_MAX]
        plan = B.plan_whatsnew(ctx, {}, rows)
        entries = {it["id"]: (wn, it) for wn, it in plan}
        self.assertEqual(len(entries), len(plan), "each once")

        def day_of(v: float) -> str:
            return datetime.fromtimestamp(v, ctx.tz).date().isoformat()

        for row in rows:
            with self.subTest(id=row["id"]):
                sent = B.ts(row["date"]) if row.get("date") else None
                if sent is not None and sent <= ctx.now_ts + 86400:
                    self.assertIn(row["id"], entries, "a dated e-mail is news on its day")
                    wn = entries[row["id"]][0]
                    self.assertEqual(day_of(wn), row["date"], "on the day it was sent (Central)")
                    self.assertGreaterEqual(wn, sent, "never before noon UTC of that day")
                    self.assertLessEqual(wn, max(sent, ctx.now_ts), "never after now")
                    found = B.ts(row.get("first_seen"))
                    if found is not None and found <= ctx.now_ts and day_of(found) == row["date"]:
                        self.assertEqual(wn, max(sent, found), "found that day: when the site found it")
                    elif found is not None and found <= ctx.now_ts and day_of(found) > row["date"]:
                        self.assertEqual(datetime.fromtimestamp(wn, ctx.tz).strftime("%H:%M:%S"), "23:59:59",
                                         "found on a later day: the top of its day")
                if row["id"] in entries:
                    it = entries[row["id"]][1]
                    self.assertEqual((it["title"], it["url"], it["kind"], it["lang"], it["machine"]),
                                     (row["title"], row["url"], "email", "en", []))
                    self.assertEqual(it["i18n"]["title"], {"en": row["title"], "es": row["title"]})
                    self.assertEqual(ctx.is_new(it, B.raw_source(it)), row["is_new"], "/bulletin/'s New")


if __name__ == "__main__":
    unittest.main()
