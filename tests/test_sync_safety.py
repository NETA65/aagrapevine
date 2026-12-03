"""A bad day at a source must not wipe or hide content (offline: data/raw, data/site, data/state and the
translation cache are temporary folders; Drive, the downloads and the model server are fakes).

  * MassDropGuard   — common.save_raw: a source that says "ok" but suddenly lists far fewer items (zero, or more
                      than half of DROP_GUARD_MIN or more) keeps them for one run, marked `held`; the next run that
                      still misses those same items accepts it, once each was first missed 12 hours ago (items that
                      vanish only then are held in turn, those that join a young hold wait their own 12 hours); a
                      recovery clears it; new items still come in; "gone" items count and are put back once; failed
                      runs keep the mark and remove none of the held items; every held id is stored; exempt sources
                      (DROP_GUARD_EXEMPT, drop_guard=, a source switched off) are not held; `changes` = this run's
                      {"added", "removed", "held"}.
  * GuardChoices    — every source that writes a raw file is guarded or exempt on purpose (the table and its
                      reasons).
  * DriveEmptyFolders — drive_listing + drive.main: a folder (or the whole tree) that suddenly looks empty keeps
                      its files (held, `empty_folders`) until an update at least 12 hours later finds it empty
                      too; then they go, not held again.
  * DrivePrivateNames — data/raw/drive.json counts what is not published, never names it.
  * DriveDownloads  — downloads stop at their byte cap (Drive texts, an .ics feed); a .docx is unzipped with a
                      size and a part-count cap (zip-bomb safe).
  * TranslationSafety — an unreadable cache.json is moved aside and reported, never silently replaced (nor
                      overwritten when it cannot be moved); a model whose checksum is not the pinned one is not
                      installed — that direction is not translated, the run goes on, the reason is reported.
  * WholeBuilds     — build_data.main: an unreadable raw file — or a missing one whose source had items — keeps the
                      last build's data for its source (never an empty section) and marks it failed on /status/;
                      status.json carries `changes` and `held`; files whose content did not change keep their
                      `updated`; the cache is pruned while a settings note is open, not while a raw file cannot be
                      read; a site-file builder that fails keeps the last build's file and fails its source's row.
  * UnreadableRawFiles — nothing is written over a raw file that cannot be read, and run_all does not run its source
                      (no rebuild from scratch, no Instagram picture clean-up).
  * StatusPage      — /status/ and /es/status/ show a source on hold, a source's notes and translation problems.

    python -m unittest tests.test_sync_safety -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import io
import json
import re
import shutil
import sys
import tempfile
import unittest
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.sync import build_data as B  # noqa: E402
from scripts.sync import common  # noqa: E402
from scripts.sync import drive as D  # noqa: E402
from scripts.sync import translate as T  # noqa: E402
from scripts.sync.drive_listing import FOLDER_MIME, DriveLister, Entry, Listing  # noqa: E402

T0 = "2026-10-06T12:00:00Z"


def items(n: int, prefix: str = "x", start: int = 1, **kw) -> list[dict]:
    return [{"id": f"{prefix}:{i}", "title": f"Item {i}", "first_seen": "2026-01-01T00:00:00Z", **kw}
            for i in range(start, start + n)]


class TempRaw(unittest.TestCase):
    """data/raw of its own for each test (load_raw / save_raw read common.RAW_DIR when called)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gv-safety-"))
        self.raw = self.tmp / "raw"
        self.raw.mkdir()
        for p in (mock.patch.object(common, "RAW_DIR", self.raw), mock.patch.object(B, "RAW_DIR", self.raw)):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def env(self, source: str) -> dict:
        return json.loads((self.raw / f"{source}.json").read_text(encoding="utf-8"))

    def save(self, source: str, its: list[dict], at: str = T0, **kw) -> dict:
        with mock.patch.object(common, "now_iso", return_value=at):
            common.save_raw(source, its, **kw)
        return self.env(source)

    @staticmethod
    def ids(env: dict, live_only: bool = True) -> list[str]:
        return sorted(i["id"] for i in env["items"] if not live_only or i.get("status", "ok") != "gone")


# =========================================================================== the mass-drop guard
class MassDropGuard(TempRaw):
    def test_a_drop_to_zero_is_held_once_then_accepted(self):
        self.save("podcasts", items(4))
        env = self.save("podcasts", [], at="2026-10-06T18:00:00Z")
        self.assertTrue(env["ok"])
        self.assertEqual(self.ids(env), ["x:1", "x:2", "x:3", "x:4"], "the items stay on the site")
        self.assertEqual(env["held"], {"since": "2026-10-06T18:00:00Z", "kept": 4, "previous": 4, "found": 0,
                                       "drop": True, "examples": ["Item 1", "Item 2", "Item 3", "Item 4"],
                                       "ids": ["x:1", "x:2", "x:3", "x:4"]})
        self.assertEqual(env["changes"], {"added": 0, "removed": 0, "held": 4})
        env = self.save("podcasts", [], at="2026-10-07T06:00:00Z")      # the next run sees the same drop
        self.assertEqual(env["items"], [])
        self.assertNotIn("held", env)
        self.assertEqual(env["changes"], {"added": 0, "removed": 4, "held": 0, "confirmed": "2026-10-06T18:00:00Z"})

    def test_more_than_half_of_a_big_list(self):
        self.save("youtube", items(20))
        env = self.save("youtube", items(9))            # 11 of 20 gone: more than half
        self.assertEqual(len(self.ids(env)), 20)
        self.assertEqual((env["held"]["kept"], env["held"]["previous"], env["held"]["found"]), (11, 20, 9))
        env = self.save("youtube", items(20))           # back the next run: nothing to confirm
        self.assertNotIn("held", env)
        self.assertEqual(env["changes"], {"added": 0, "removed": 0, "held": 0})
        env = self.save("youtube", items(10))           # exactly half: an ordinary run
        self.assertNotIn("held", env)
        self.assertEqual(env["changes"]["removed"], 10)

    def test_small_lists_only_for_a_drop_to_zero(self):
        small = common.DROP_GUARD_MIN - 1
        self.save("weekly_open", items(small))
        env = self.save("weekly_open", items(1))        # 8 of 9 gone, but 9 is below DROP_GUARD_MIN
        self.assertEqual((len(env["items"]), "held" in env, env["changes"]["removed"]), (1, False, small - 1))
        self.assertTrue(common.is_mass_drop(2, 0))
        self.assertFalse(common.is_mass_drop(0, 0), "nothing before: nothing dropped")
        self.assertTrue(common.is_mass_drop(10, 4))
        self.assertFalse(common.is_mass_drop(10, 5))

    def test_new_items_of_a_held_run_still_come_in(self):
        self.save("shop", items(12))
        env = self.save("shop", items(2, start=50))
        self.assertEqual(len(env["items"]), 14)
        self.assertEqual(env["changes"], {"added": 2, "removed": 0, "held": 12})

    def test_items_marked_gone_count_and_come_back_live(self):
        self.save("articles", items(12))
        marked = items(12)
        for it in marked[:8]:
            it["status"] = "gone"
        env = self.save("articles", marked)
        self.assertEqual(len(self.ids(env)), 12, "the 8 'gone' ones are put back as they were")
        self.assertEqual(self.ids(env, live_only=False), self.ids(env), "each item once (the 'gone' copy replaced)")
        self.assertEqual(env["held"]["kept"], 8)

    def test_only_the_same_drop_is_accepted(self):
        self.save("pdfs", items(20))
        env = self.save("pdfs", items(8), at="2026-10-06T18:00:00Z")               # 12 of 20 missing: held
        self.assertEqual((env["held"]["kept"], len(env["held"]["ids"])), (12, 12))
        # the next run finds nothing at all: the 12 still missing go (the drop is confirmed), but the 8 found last
        # time and missing only now are a new drop of their own — held back in turn
        env = self.save("pdfs", [], at="2026-10-07T06:00:00Z")
        self.assertEqual(self.ids(env), sorted(f"x:{i}" for i in range(1, 9)))
        self.assertEqual(env["changes"], {"added": 0, "removed": 12, "held": 8, "confirmed": "2026-10-06T18:00:00Z"})
        self.assertEqual((env["held"]["since"], env["held"]["previous"], env["held"]["found"]),
                         ("2026-10-07T06:00:00Z", 8, 0))
        env = self.save("pdfs", [], at="2026-10-07T12:00:00Z")                     # still nothing, 6 hours later:
        self.assertEqual(len(env["items"]), 8, "too soon to confirm (HOLD_CONFIRM_HOURS): still held")
        self.assertEqual(env["held"]["since"], "2026-10-07T06:00:00Z")
        env = self.save("pdfs", [], at="2026-10-07T18:00:00Z")                     # 12 hours on: now they go
        self.assertEqual((env["items"], "held" in env), ([], False))
        self.assertEqual(env["changes"], {"added": 0, "removed": 8, "held": 0, "confirmed": "2026-10-07T06:00:00Z"})
        # held items still missing while new ones arrive (no mass drop any more): kept while the hold is young,
        # then their removal is confirmed too
        self.save("pdfs", items(20, "y"))
        self.save("pdfs", items(8, "y"), at="2026-10-08T06:00:00Z")
        env = self.save("pdfs", [*items(8, "y"), *items(5, "z")], at="2026-10-08T12:00:00Z")
        self.assertEqual((len(env["items"]), env["held"]["kept"], env["held"]["since"]), (25, 12, "2026-10-08T06:00:00Z"))
        env = self.save("pdfs", [*items(8, "y"), *items(5, "z")], at="2026-10-08T18:00:00Z")
        self.assertEqual((len(env["items"]), "held" in env), (13, False))
        self.assertEqual(env["changes"], {"added": 0, "removed": 12, "held": 0, "confirmed": "2026-10-08T06:00:00Z"})

    def test_a_hold_seen_again_minutes_later_is_still_held(self):
        """Review N2-4: the next run accepted a held drop even when it came minutes later (a push, "Run workflow", the
        quick runs) — two looks at a site having a bad moment see the same moment. Now a hold is confirmed only by a
        run at least HOLD_CONFIRM_HOURS after it began; a failed run in between changes nothing."""
        self.assertEqual(common.HOLD_CONFIRM_HOURS, 12)
        self.save("podcasts", items(4))
        self.save("podcasts", [], at="2026-10-06T18:00:00Z")                       # held
        for at in ("2026-10-06T18:10:00Z", "2026-10-07T01:00:00Z", "2026-10-07T05:59:00Z"):
            env = self.save("podcasts", [], at=at)
            self.assertEqual(self.ids(env), ["x:1", "x:2", "x:3", "x:4"], at)
            self.assertEqual((env["held"]["since"], env["held"]["kept"]), ("2026-10-06T18:00:00Z", 4), at)
            self.assertEqual(env["changes"], {"added": 0, "removed": 0, "held": 4}, at)
        env = self.save("podcasts", [], at="2026-10-07T06:00:00Z")                 # 12 hours on: confirmed
        self.assertEqual((env["items"], "held" in env), ([], False))
        self.assertEqual(env["changes"]["confirmed"], "2026-10-06T18:00:00Z")
        # an envelope whose `since` is not a time (written by hand): confirmed as before, by the next run
        self.save("podcasts", items(4))
        env = self.save("podcasts", [], at="2026-10-08T06:00:00Z")
        env["held"]["since"] = "soon"
        (self.raw / "podcasts.json").write_text(json.dumps(env), encoding="utf-8")
        self.assertEqual(self.save("podcasts", [], at="2026-10-08T06:05:00Z")["items"], [])
        self.assertTrue(common.held_long_enough(None))
        self.assertFalse(common.held_long_enough("2026-10-08T06:00:00Z", "2026-10-08T17:59:59Z"))
        self.assertTrue(common.held_long_enough("2026-10-08T06:00:00Z", "2026-10-08T18:00:00Z"))

    def test_items_that_join_a_young_hold_wait_their_own_12_hours(self):
        """Review of round 39 (N2-4 repair): items that went missing while a hold was still young joined it with the
        hold's first `since`, so the run 12 hours after the first drop removed them too — after two looks about an
        hour apart. Now each held item waits HOLD_CONFIRM_HOURS from when IT was first missed (`held.later`)."""
        self.save("pdfs", items(20))
        env = self.save("pdfs", items(8), at="2026-10-06T06:00:00Z")               # 12 of 20 missing: held
        self.assertEqual((env["held"]["kept"], env["held"]["since"]), (12, "2026-10-06T06:00:00Z"))
        self.assertNotIn("later", env["held"])
        env = self.save("pdfs", items(2), at="2026-10-06T17:00:00Z")               # 11 hours on, 6 more go
        self.assertEqual(len(self.ids(env)), 20, "all 18 held")
        self.assertEqual(env["held"]["since"], "2026-10-06T06:00:00Z", "the hold began at 06:00")
        self.assertEqual(env["held"]["later"], {f"x:{i}": "2026-10-06T17:00:00Z" for i in range(3, 9)})
        self.assertEqual(env["changes"], {"added": 0, "removed": 0, "held": 18})
        env = self.save("pdfs", items(2), at="2026-10-06T18:05:00Z")               # 12 hours after the first drop
        self.assertEqual(self.ids(env), sorted(f"x:{i}" for i in range(1, 9)),
                         "the 12 first missed at 06:00 go; the 6 first missed at 17:00 stay held")
        self.assertEqual(env["changes"], {"added": 0, "removed": 12, "held": 6, "confirmed": "2026-10-06T06:00:00Z"})
        self.assertEqual((env["held"]["since"], env["held"]["kept"], env["held"]["ids"]),
                         ("2026-10-06T17:00:00Z", 6, sorted(f"x:{i}" for i in range(3, 9))))
        self.assertNotIn("later", env["held"], "every item left in the hold was first missed at its `since`")
        env = self.save("pdfs", items(2), at="2026-10-07T04:59:00Z")
        self.assertEqual((len(self.ids(env)), env["held"]["since"]), (8, "2026-10-06T17:00:00Z"), "still too soon")
        env = self.save("pdfs", items(2), at="2026-10-07T05:00:00Z")               # 12 hours after 17:00
        self.assertEqual((self.ids(env), "held" in env), (["x:1", "x:2"], False))
        self.assertEqual(env["changes"], {"added": 0, "removed": 6, "held": 0, "confirmed": "2026-10-06T17:00:00Z"})
        # an item of the hold found again while others join: it leaves the hold; a failed run keeps `later` as it was
        self.save("pdfs", items(20), at="2026-10-08T00:00:00Z")
        self.save("pdfs", items(8), at="2026-10-08T06:00:00Z")
        self.save("pdfs", [*items(2), *items(1, start=15)], at="2026-10-08T10:00:00Z")
        env = self.save("pdfs", [], ok=False, error="site down", at="2026-10-08T11:00:00Z")
        self.assertEqual(env["held"]["later"], {f"x:{i}": "2026-10-08T10:00:00Z" for i in range(3, 9)})
        self.assertNotIn("x:15", env["held"]["ids"])

    def test_a_big_hold_stores_every_id(self):
        # every held id is stored (review of round 7: a list cut at 50 could never tell which missing items were new)
        self.save("youtube", items(200))
        env = self.save("youtube", items(20), at="2026-10-06T18:00:00Z")          # 180 of 200 missing: held
        self.assertEqual(len(self.ids(env)), 200)
        self.assertEqual(env["held"]["kept"], 180)
        self.assertEqual(env["held"]["ids"], sorted(f"x:{i}" for i in range(21, 201)))
        self.assertNotIn("ids_total", env["held"])
        # the same drop again: all 180 go
        env = self.save("youtube", items(20), at="2026-10-07T06:00:00Z")
        self.assertEqual((len(env["items"]), "held" in env), (20, False))
        self.assertEqual(env["changes"], {"added": 0, "removed": 180, "held": 0, "confirmed": "2026-10-06T18:00:00Z"})
        # the held ones still missing go, and the 20 found last time and missing only now are a new drop, held in turn
        self.save("youtube", items(200), at="2026-10-08T06:00:00Z")
        self.save("youtube", items(20), at="2026-10-08T12:00:00Z")
        env = self.save("youtube", [], at="2026-10-09T06:00:00Z")
        self.assertEqual(self.ids(env), sorted(f"x:{i}" for i in range(1, 21)))
        self.assertEqual(env["changes"], {"added": 0, "removed": 180, "held": 20, "confirmed": "2026-10-08T12:00:00Z"})
        self.assertEqual((env["held"]["since"], env["held"]["previous"]), ("2026-10-09T06:00:00Z", 20))
        # a held item is back: only the others still missing go
        self.save("youtube", items(200), at="2026-10-10T06:00:00Z")
        self.save("youtube", items(20), at="2026-10-10T12:00:00Z")
        env = self.save("youtube", [*items(20), *items(1, start=100)], at="2026-10-11T06:00:00Z")
        self.assertEqual(len(self.ids(env)), 21)
        self.assertEqual(env["changes"], {"added": 0, "removed": 179, "held": 0, "confirmed": "2026-10-10T12:00:00Z"})

    def test_a_big_hold_that_loses_a_few_more_each_run(self):
        """Review of round 7: with more than 50 held, a source that kept losing a few items a night was never
        confirmed — every run held the whole drop again (the PDF library after a site restructure). Now the held
        ones still missing are removed the next run, and each run's new losses are judged on their own."""
        self.save("pdfs", items(142))
        env = self.save("pdfs", items(62), at="2026-10-06T06:00:00Z")              # 80 of 142 gone: held
        self.assertEqual((env["held"]["kept"], len(env["held"]["ids"])), (80, 80))
        env = self.save("pdfs", items(59), at="2026-10-07T06:00:00Z")              # … and 3 more the next night
        self.assertEqual(len(self.ids(env)), 59)
        self.assertNotIn("held", env, "3 of 62 is no mass drop")
        self.assertEqual(env["changes"], {"added": 0, "removed": 83, "held": 0, "confirmed": "2026-10-06T06:00:00Z"})
        env = self.save("pdfs", items(57), at="2026-10-08T06:00:00Z")
        self.assertEqual(env["changes"], {"added": 0, "removed": 2, "held": 0})

    def test_a_failed_run_during_a_hold_removes_nothing(self):
        """Review of round 7: crawl.py writes its list on a failed run too (the held documents marked gone, as its
        state still says); the held items left the site without the confirming run, while the envelope still said
        they were held. A failed run now puts them back; the next run that works confirms the removal."""
        self.save("pdfs", items(100))
        marked = items(100)
        for it in marked[40:]:
            it["status"] = "gone"
        env = self.save("pdfs", marked, at="2026-10-06T06:00:00Z")                 # 60 marked gone: held
        self.assertEqual((env["held"]["kept"], len(self.ids(env))), (60, 100))
        env = self.save("pdfs", marked, ok=False, error="no page could be fetched — site down?",
                        at="2026-10-07T06:00:00Z")                                  # the site is down
        self.assertEqual(len(self.ids(env)), 100, "still on the site")
        self.assertEqual(self.ids(env, live_only=False), self.ids(env), "each item once")
        self.assertEqual(env["changes"], {"added": 0, "removed": 0, "held": 60})
        self.assertEqual((env["held"]["since"], env["held"]["kept"]), ("2026-10-06T06:00:00Z", 60))
        self.assertEqual(env["updated"], "2026-10-06T06:00:00Z", "the last success stays")
        env = self.save("pdfs", marked, at="2026-10-08T06:00:00Z")                  # a run that works: confirmed
        self.assertEqual((len(self.ids(env)), "held" in env), (40, False))
        self.assertEqual(env["changes"], {"added": 0, "removed": 60, "held": 0, "confirmed": "2026-10-06T06:00:00Z"})

    def test_a_failed_run_during_a_hold_written_before_every_id_was_stored(self):
        # an envelope of the last version: the first 50 ids and `ids_total` — the failed run puts back every item it
        # misses; the next run that works accepts the 50 named ones and judges the others on their own
        self.save("pdfs", items(100))
        env = self.save("pdfs", items(40), at="2026-10-06T06:00:00Z")
        env["held"]["ids"], env["held"]["ids_total"] = env["held"]["ids"][:50], 60
        (self.raw / "pdfs.json").write_text(json.dumps(env), encoding="utf-8")
        env = self.save("pdfs", items(30), ok=False, error="site down?", at="2026-10-07T06:00:00Z")
        self.assertEqual((len(self.ids(env)), env["changes"]["removed"]), (100, 0))
        env = self.save("pdfs", items(40), at="2026-10-08T06:00:00Z")
        self.assertEqual(len(self.ids(env)), 40)
        self.assertEqual(env["changes"]["confirmed"], "2026-10-06T06:00:00Z")

    def test_a_failed_run_keeps_the_mark_and_extras_never_override_it(self):
        self.save("shop", items(3))
        self.save("shop", [], at="2026-10-06T18:00:00Z")
        env = self.save("shop", [], ok=False, error="site down", at="2026-10-06T20:00:00Z",
                        extra={"held": None, "changes": {"added": 99}, "listings": [1]})
        self.assertFalse(env["ok"])
        self.assertEqual(env["held"]["since"], "2026-10-06T18:00:00Z", "a failed run saw nothing: still held")
        self.assertEqual(env["changes"], {"added": 0, "removed": 0, "held": 3})
        self.assertEqual(env["listings"], [1])
        env = self.save("shop", [], at="2026-10-07T06:00:00Z")           # the next run that sees it accepts it
        self.assertEqual((env["items"], env["changes"]["confirmed"]), ([], "2026-10-06T18:00:00Z"))

    def test_exempt_sources_and_the_switches(self):
        for source in common.DROP_GUARD_EXEMPT:
            with self.subTest(source=source):
                self.save(source, items(12))
                env = self.save(source, [])
                self.assertEqual((env["items"], "held" in env, env["changes"]["removed"]), ([], False, 12))
        self.save("youtube", items(12))
        self.assertEqual(self.save("youtube", [], drop_guard=False)["items"], [], "drop_guard=False")
        self.save("events_external", items(12))
        self.assertEqual(len(self.save("events_external", [], drop_guard=True)["items"]), 12, "drop_guard=True")
        self.save("meetings", items(12))
        env = self.save("meetings", [], stats={"disabled": True})        # meetings.enabled: false
        self.assertEqual((env["items"], "held" in env), ([], False))

    def test_a_module_held_list_and_its_confirmation(self):
        self.save("drive", items(6))
        env = self.save("drive", items(6), unconfirmed=["x:5", "x:6", "nope"])
        self.assertEqual((env["held"]["kept"], env["held"]["drop"], env["held"]["found"]), (2, False, 4))
        self.assertEqual(env["held"]["examples"], ["Item 5", "Item 6"])
        env = self.save("drive", items(4), confirmed=["x:5", "x:6"])
        self.assertNotIn("held", env)
        self.assertEqual(env["changes"], {"added": 0, "removed": 2, "held": 0, "confirmed": T0})
        # confirmed removals never count as a suspicious drop
        self.save("drive", items(12))
        env = self.save("drive", items(2), confirmed=[f"x:{i}" for i in range(3, 13)])
        self.assertEqual((len(env["items"]), "held" in env), (2, False))

    def test_changes_of_an_ordinary_run(self):
        env = self.save("podcasts", items(3))
        self.assertEqual(env["changes"], {"added": 3, "removed": 0, "held": 0})
        env = self.save("podcasts", items(3, start=2))
        self.assertEqual(env["changes"], {"added": 1, "removed": 1, "held": 0})
        self.assertEqual(list(env)[:7], ["source", "updated", "attempted", "ok", "error", "changes", "stats"])


class GuardChoices(unittest.TestCase):
    """Every module that writes a raw file was looked at: guarded unless its list shrinks on purpose."""

    def test_the_exempt_sources(self):
        self.assertEqual(set(common.DROP_GUARD_EXEMPT),
                         {"announcements", "manual_events", "events_external", "editorial", "writers_archive",
                          "instagram"})
        names = {n for n, *_ in B.SOURCES}
        for source, why in common.DROP_GUARD_EXEMPT.items():
            self.assertIn(source, names)
            self.assertGreater(len(why), 30, source)

    def test_every_writer_of_a_raw_file_is_a_known_source(self):
        names = {n for n, *_ in B.SOURCES}
        for path in sorted((ROOT / "scripts" / "sync").glob("*.py")):
            text = path.read_text(encoding="utf-8")
            for m in re.finditer(r'\bSOURCE\s*=\s*"([a-z_]+)"', text):
                self.assertIn(m.group(1), names, path.name)
            for m in re.finditer(r'save_raw\("([a-z_]+)"', text):
                self.assertIn(m.group(1), names, path.name)


# =========================================================================== Drive: a folder that looks empty
def file(fid: str, name: str, mime: str = "application/pdf") -> Entry:
    return Entry(fid, name, mime)


def folder(fid: str, name: str) -> Entry:
    return Entry(fid, name, FOLDER_MIME, is_folder=True)


def tree() -> dict[str, list[Entry] | None]:
    return {
        "ROOT": [folder("P77", "2027-2028_Panel77_GVLV"), folder("P75", "2025-2026_Panel75_GVLV"),
                 folder("LOOSE", "flyers"), file("form1", "40th Annual Secret Gathering Signup",
                                                 "application/vnd.google-apps.form")],
        "P77": [folder("NOTES", "notes"), folder("FLY", "flyers"), folder("PRIV", "Private planning")],
        "NOTES": [file(f"n{i}", f"2027-01-{10 + i} Minutes {i}.pdf") for i in range(1, 7)]
        + [folder("DEEP", "Sub Secret Drafts")],
        "FLY": [file(f"f{i}", f"Flyer {i}.pdf") for i in range(1, 4)],
        "PRIV": None,                                   # not shared publicly
        "DEEP": [file("d1", "Hidden.pdf")],
    }


class DriveTempRaw(TempRaw):
    def run_drive(self, t: dict, at: str = T0) -> dict:
        class TreeLister(DriveLister):
            def __init__(self, **kw):
                kw.pop("use_api", None)
                super().__init__(use_api=False, **kw)

            def _list(self, fid):
                entries = t.get(fid)
                if entries is None:
                    return Listing(False, error="not found or not shared publicly (HTTP 404)")
                return Listing(True, [Entry(**vars(e)) for e in entries], title=fid)

        cfg = {"drive": {"root_folder_id": "ROOT", "min_panel": 77}}
        with mock.patch.object(D, "DriveLister", TreeLister), mock.patch.object(D, "load_config", lambda: cfg), \
                mock.patch.object(D, "now_iso", return_value=at), mock.patch.object(common, "now_iso", return_value=at):
            D.main(["--max-depth", "1"])
        return self.env("drive")


class DriveEmptyFolders(DriveTempRaw):
    def test_a_folder_that_looks_empty(self):
        t = tree()
        first = self.run_drive(t)
        self.assertEqual(len(first["items"]), 9)
        t["FLY"] = []
        env = self.run_drive(t, "2026-10-06T18:00:00Z")
        self.assertEqual(len(env["items"]), 9, "the three flyers stay")
        self.assertEqual((env["held"]["kept"], env["held"]["drop"]), (3, False))
        self.assertEqual(env["empty_folders"], {"FLY": "2026-10-06T18:00:00Z"})
        self.assertEqual(env["stats"]["unconfirmed_folders"], 1)
        self.assertIn("1 folder(s) looked empty although they held files on the last update — their 3 file(s) stay "
                      "on the site until an update at least 12 hours later confirms it", env["stats"]["warnings"])
        env = self.run_drive(t, "2026-10-07T06:00:00Z")                 # still empty: they go
        self.assertEqual(len(env["items"]), 6)
        self.assertNotIn("held", env)
        self.assertNotIn("empty_folders", env)
        self.assertEqual(env["changes"], {"added": 0, "removed": 3, "held": 0, "confirmed": "2026-10-06T18:00:00Z"})

    def test_a_folder_empty_twice_within_an_hour_keeps_its_files(self):
        """Review N2-4: the very next run confirmed an empty-looking folder, even minutes later (Drive is read by
        every quick, morning and push run). Now only a run at least HOLD_CONFIRM_HOURS after it first looked empty."""
        t = tree()
        self.run_drive(t)
        t["FLY"] = []
        self.run_drive(t, "2026-10-06T18:00:00Z")
        for at in ("2026-10-06T18:10:00Z", "2026-10-06T19:00:00Z", "2026-10-07T05:30:00Z"):
            env = self.run_drive(t, at)
            self.assertEqual(len(env["items"]), 9, f"{at}: the three flyers stay")
            self.assertEqual(env["empty_folders"], {"FLY": "2026-10-06T18:00:00Z"}, "since its first look")
            self.assertEqual((env["held"]["kept"], env["held"]["since"]), (3, "2026-10-06T18:00:00Z"))
            self.assertNotIn("confirmed", env["changes"])
        env = self.run_drive(t, "2026-10-07T06:00:00Z")                 # 12 hours on, still empty: they go
        self.assertEqual(len(env["items"]), 6)
        self.assertNotIn("empty_folders", env)
        self.assertEqual(env["changes"], {"added": 0, "removed": 3, "held": 0, "confirmed": "2026-10-06T18:00:00Z"})

    def test_a_file_that_comes_back_is_not_new(self):
        """Review N2-4: a file that left the site and came back (a folder confirmed empty, then filled again; a file
        moved out and back) was "New" again — first_seen of its return. Now it keeps what the site had for it for
        REMOVED_KEEP_DAYS (drive.json `removed`: ids and dates only)."""
        t = tree()
        first = self.run_drive(t)
        seen = {i["id"]: (i["first_seen"], i["date"]) for i in first["items"]}
        t["FLY"] = []
        self.run_drive(t, "2026-10-06T18:00:00Z")
        env = self.run_drive(t, "2026-10-07T06:00:00Z")                 # confirmed: they left
        self.assertEqual(sorted(env["removed"]), ["drive:f1", "drive:f2", "drive:f3"])
        self.assertEqual(env["removed"]["drive:f1"], {"first_seen": T0, "date": seen["drive:f1"][1], "removed": "2026-10-07"})
        self.assertNotIn("Flyer", json.dumps(env["removed"]), "no names")
        env = self.run_drive(tree(), "2026-10-09T06:00:00Z")            # back two days later
        back = {i["id"]: (i["first_seen"], i["date"]) for i in env["items"] if i["id"] in ("drive:f1", "drive:f2", "drive:f3")}
        self.assertEqual(back, {k: seen[k] for k in ("drive:f1", "drive:f2", "drive:f3")})
        self.assertEqual((env["stats"]["new"], env["stats"]["returned"]), (0, 3))
        self.assertNotIn("removed", env, "nothing left out now: the memory is empty")
        # after REMOVED_KEEP_DAYS a file that comes back is new again (and the memory forgets it)
        t["FLY"] = []
        self.run_drive(t, "2026-10-10T06:00:00Z")
        self.run_drive(t, "2026-10-10T18:00:00Z")
        env = self.run_drive(t, "2026-11-20T06:00:00Z")
        self.assertNotIn("removed", env)
        env = self.run_drive(tree(), "2026-11-21T06:00:00Z")
        self.assertEqual({i["first_seen"] for i in env["items"] if i["id"] in ("drive:f1", "drive:f2", "drive:f3")},
                         {"2026-11-21T06:00:00Z"})

    def test_a_folder_that_comes_back(self):
        t = tree()
        self.run_drive(t)
        t["FLY"] = []
        self.run_drive(t, "2026-10-06T18:00:00Z")
        env = self.run_drive(tree(), "2026-10-07T06:00:00Z")
        self.assertEqual(len(env["items"]), 9)
        self.assertNotIn("held", env)
        self.assertNotIn("empty_folders", env)

    def test_a_folder_deleted_after_it_looked_empty_is_forgotten(self):
        t = tree()
        self.run_drive(t)
        t["FLY"] = []
        self.run_drive(t, "2026-10-06T18:00:00Z")
        t["P77"] = [e for e in t["P77"] if e.id != "FLY"]                 # the folder itself is gone now
        env = self.run_drive(t, "2026-10-07T06:00:00Z")
        self.assertEqual(len(env["items"]), 6)
        self.assertNotIn("empty_folders", env)

    def test_the_whole_tree_looks_empty(self):
        t = tree()
        first = self.run_drive(t)
        t["ROOT"] = []
        env = self.run_drive(t, "2026-10-06T18:00:00Z")
        self.assertTrue(env["ok"])
        self.assertEqual((len(env["items"]), env["held"]["kept"]), (9, 9))
        self.assertEqual(env["empty_folders"], {"ROOT": "2026-10-06T18:00:00Z"})
        self.assertFalse(any("no Panel folder" in w for w in env["stats"]["warnings"]))
        self.assertEqual(env["stats"]["panel_folders"], first["stats"]["panel_folders"],
                         "nothing was read: the site still links the panel folder")
        env = self.run_drive(t, "2026-10-07T06:00:00Z")
        self.assertEqual(env["items"], [], "confirmed: removed now, not held a second time")
        self.assertNotIn("held", env)
        self.assertEqual(env["changes"]["removed"], 9)

    def test_the_listers_decision(self):
        lister = DriveLister(use_api=False, had_files={"A": 3, "B": 2}, empty_before={"B"})
        lister._list = lambda fid: Listing(True, [])
        a, b, c = lister.list("A"), lister.list("B"), lister.list("C")
        self.assertEqual((a.ok, a.unconfirmed), (False, 3))
        self.assertIn("held 3 file(s)", a.error)
        self.assertEqual((b.ok, b.unconfirmed, lister.confirmed_empty), (True, 0, {"B"}))
        self.assertEqual((c.ok, c.unconfirmed), (True, 0), "a folder that was empty before stays an ordinary one")
        lister._list = lambda fid: Listing(True, [file("x", "x.pdf")])
        self.assertTrue(lister.list("A").ok)
        lister._list = lambda fid: Listing(False, error="HTTP 500")
        self.assertEqual((lister.list("A").ok, lister.list("A").unconfirmed), (False, 0))


class DrivePrivateNames(DriveTempRaw):
    def test_what_is_not_published_is_counted_never_named(self):
        # …in data/raw AND in the run log (an Actions log of a public repository is public): loose root entries,
        # a folder deeper than --max-depth, an unreadable folder, a file whose build fails (and its date note)
        t = tree()
        t["NOTES"].append(file("bad1", "Secret Budget 05-10-2026.pdf"))
        real = D.build_item

        def build_item(f, cfg):
            it = real(f, cfg)                           # (its name's date note is taken first, as for any file)
            if f.entry.id == "bad1":
                raise ValueError(f"cannot build {f.entry.name}")
            return it

        with mock.patch.object(D, "build_item", build_item), self.assertLogs("drive", "DEBUG") as logs:
            env = self.run_drive(t)
        text = (self.raw / "drive.json").read_text(encoding="utf-8")
        said = "\n".join(logs.output)
        for name in ("Secret", "40th Annual", "Panel75_GVLV", "Private planning", "Hidden", "Budget"):
            self.assertNotIn(name, text)
        for name in ("Secret", "40th Annual", "Private planning", "Hidden", "Budget", "Sub Secret Drafts"):
            self.assertNotIn(name, said)
        st = env["stats"]
        self.assertEqual((st["loose_skipped"], st["skipped_panels"], st["unreadable_folders"], st["depth_limited"]),
                         (2, [75], 1, 1))
        self.assertTrue(any("could not be read" in w for w in st["warnings"]))
        self.assertIn("Panel 77 (2027–2028)", st["panels"], "the published panel is still named")
        # what the maintainer needs is still said: how many, and where (the published folder above, the id)
        self.assertIn("2 entries outside the panel folders (not published)", said)
        self.assertIn("1 folder(s) deeper than 1 levels (not read", said)
        self.assertIn("a folder in 2027-2028_Panel77_GVLV could not be read "
                      "(https://drive.google.com/drive/folders/PRIV)", said)
        self.assertIn("skipping a file in 2027-2028_Panel77_GVLV/notes (https://drive.google.com/file/d/bad1/view): "
                      "ValueError", said)
        self.assertFalse([w for w in st["warnings"] if "05-10-2026" in w], "the failed file's date note goes with it")

    def test_an_unresolved_shortcut_is_logged_by_its_id(self):
        from scripts.sync.drive_listing import HtmlLister

        class NoAnswer:
            def head(self, url, **kw):
                return None

        lister = HtmlLister(NoAnswer())
        e = Entry("SC1", "Secret shortcut name.pdf", "application/vnd.google-apps.shortcut")
        with self.assertLogs("drive", "DEBUG") as logs:
            lister._resolve_shortcut(e)
        self.assertTrue(e.unresolved_shortcut)
        self.assertNotIn("Secret", "\n".join(logs.output))
        self.assertIn("SC1", "\n".join(logs.output))


# =========================================================================== byte caps
class Stream:
    """A streamed answer: `size` bytes in 64 KB chunks; counts the chunks read."""

    def __init__(self, size: int, ctype: str = "text/plain", status: int = 200, body: bytes | None = None):
        self.status_code, self.headers = status, {"Content-Type": ctype}
        self.body = body if body is not None else b"a" * size
        self.read = 0
        self.closed = False

    def iter_content(self, chunk_size=65536):
        for i in range(0, len(self.body), chunk_size):
            self.read += 1
            yield self.body[i:i + chunk_size]

    def close(self):
        self.closed = True


DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def docx(text: str = "Hello from the committee.", extra_parts: int = 0, pad: int = 0) -> bytes:
    """A small .docx; `pad` spaces after its text part (they deflate to almost nothing)."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("word/document.xml", f"<w:document><w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p>"
                                        f"</w:body></w:document>" + " " * pad)
        for i in range(extra_parts):
            z.writestr(f"word/media/p{i}.xml", "x")
    return buf.getvalue()


class DriveDownloads(unittest.TestCase):
    def fetch(self, resp: Stream, name: str, mime: str = "text/plain") -> str | None:
        class Http:
            def __init__(self):
                self.kw = None

            def get(self, url, **kw):
                self.kw = kw
                return resp
        http = Http()
        out = D.fetch_body(http, "fid", mime, name)
        self.assertEqual(http.kw.get("stream"), True)
        self.assertTrue(resp.closed)
        return out

    def test_the_download_stops_at_the_cap(self):
        big = Stream(10 * D.MAX_TEXT_DOWNLOAD)
        text = self.fetch(big, "notes.txt")
        self.assertEqual(len(text), D.MAX_TEXT_DOWNLOAD, "a text file is read up to the cap")
        self.assertLessEqual(big.read, D.MAX_TEXT_DOWNLOAD // 65536 + 1, "the rest is never downloaded")
        big = Stream(2 * D.MAX_TEXT_DOWNLOAD, "application/octet-stream")
        self.assertIsNone(self.fetch(big, "post.docx", DOCX_MIME), "a cut-off .docx is not read")
        self.assertIsNone(self.fetch(Stream(10, "text/html"), "post.txt"), "a sign-in page instead of the file")
        self.assertEqual(self.fetch(Stream(0, body=docx("Hola")), "post.docx", DOCX_MIME), "Hola")
        # a character split by the cap is left out; the rest is still read as UTF-8, not Windows-1252
        body = ("a" * (D.MAX_TEXT_DOWNLOAD - 1) + "ñ La Viña").encode()
        self.assertEqual(self.fetch(Stream(0, body=body), "notes.txt"), "a" * (D.MAX_TEXT_DOWNLOAD - 1))
        self.assertEqual(self.fetch(Stream(0, body="Café ñ".encode("cp1252")), "notes.txt"), "Café ñ")

    def test_docx_caps(self):
        self.assertEqual(D.docx_to_text(docx("Welcome")), "Welcome")
        with self.assertRaisesRegex(ValueError, "parts inside"):
            D.docx_to_text(docx(extra_parts=D.MAX_DOCX_ENTRIES))
        bomb = docx(pad=D.MAX_DOCX_UNZIPPED + 1)               # a few KB that would unpack to more than the cap
        self.assertLess(len(bomb), 200_000)
        with self.assertRaisesRegex(ValueError, "unpack"):
            D.docx_to_text(bomb)
        self.assertIsNone(self.fetch(Stream(0, body=bomb), "bomb.docx", DOCX_MIME), "never a crash of the run")

    def test_an_ics_feed_stops_at_its_cap(self):
        big = Stream(4 * B.ICS_MAX_BYTES, "text/calendar", body=b"BEGIN:VCALENDAR\r\n" + b"x" * (4 * B.ICS_MAX_BYTES))
        with mock.patch("requests.get", lambda url, **kw: big if kw.get("stream") else None):
            res = B.fetch_feed("https://example.org/cal.ics", "test")
        self.assertEqual((res["state"], res["error"]), ("error", "the calendar file is too large"))
        self.assertLessEqual(big.read, B.ICS_MAX_BYTES // 65536 + 1)
        self.assertTrue(big.closed)
        small = Stream(0, "text/calendar; charset=UTF-8", body="BEGIN:VCALENDAR\r\nX-WR-CALNAME:La Viña\r\n".encode())
        with mock.patch("requests.get", lambda url, **kw: small):
            res = B.fetch_feed("https://example.org/cal.ics", "test")
        self.assertEqual(res["state"], "ok")
        self.assertIn("La Viña", res["text"])


class SourceDownloadCaps(unittest.TestCase):
    """P2-11: the store's, the articles' and the podcasts' pictures — like the meeting lists and Instagram's pictures
    (tests/test_meetings.py SizeCap, tests/test_instagram.py PictureSizeCap) — are read no further than their cap,
    and not at all when the Content-Length is already bigger (common.body_capped); the answer is always closed."""

    class Http:
        def __init__(self, resp):
            self.resp, self.kw = resp, None

        def get(self, url, **kw):
            self.kw = kw
            return self.resp

    def test_body_capped(self):
        self.assertEqual(common.body_capped(Stream(10), 100), b"a" * 10)
        big = Stream(10 * 65536)
        self.assertIsNone(common.body_capped(big, 100_000))
        self.assertLessEqual(big.read, 2, "the rest is never downloaded")
        self.assertTrue(big.closed)
        declared = Stream(10 * 65536)
        declared.headers["Content-Length"] = str(10 * 65536)
        self.assertIsNone(common.body_capped(declared, 100_000))
        self.assertEqual((declared.read, declared.closed), (0, True), "a Content-Length past the cap: nothing read")
        self.assertEqual(common.declared_size(Stream(1)), None)

    def image(self) -> bytes:
        from PIL import Image
        buf = io.BytesIO()
        Image.new("RGB", (40, 30), "white").save(buf, "JPEG")
        return buf.getvalue()

    def test_the_stores_pictures(self):
        from scripts.sync import shop as S
        with tempfile.TemporaryDirectory() as tmp:
            big = Stream(40 * 65536, "image/jpeg")
            http = self.Http(big)
            cache = S.ImageCache(http, folder=Path(tmp))
            with mock.patch.object(S.ImageCache, "MAX_BYTES", 100_000):
                self.assertIsNone(cache("https://www.aagrapevine.org/sites/default/files/big.jpg"))
            self.assertEqual(http.kw.get("stream"), True)
            self.assertLessEqual(big.read, 2)
            self.assertTrue(big.closed)
            ok = S.ImageCache(self.Http(Stream(0, "image/jpeg", body=self.image())), folder=Path(tmp))
            self.assertTrue(ok("https://www.aagrapevine.org/sites/default/files/small.jpg"))

    def test_the_articles_thumbnails(self):
        from scripts.sync import articles as AR
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(AR, "THUMB_DIR", Path(tmp)):
            big = Stream(40 * 65536, "image/jpeg")
            with mock.patch.object(AR, "THUMB_MAX_BYTES", 100_000):
                self.assertIsNone(AR.local_thumb(self.Http(big), "https://www.aagrapevine.org/x.jpg", "k1"))
            self.assertLessEqual(big.read, 2)
            self.assertTrue(big.closed)
            page = Stream(10, "text/html")
            self.assertIsNone(AR.local_thumb(self.Http(page), "https://www.aagrapevine.org/x.jpg", "k2"))
            self.assertEqual((page.read, page.closed), (0, True), "not a picture: never read")
            got = AR.local_thumb(self.Http(Stream(0, "image/jpeg", body=self.image())), "https://www.aagrapevine.org/y.jpg", "k3")
            self.assertEqual(got[1:], (40, 30))

    def test_the_podcasts_artwork(self):
        from scripts.sync import podcasts as PO
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(PO, "ART_DIR", Path(tmp)):
            big = Stream(40 * 65536, "application/octet-stream")
            http = self.Http(big)
            with mock.patch.object(PO, "ART_MAX_BYTES", 100_000):
                self.assertIsNone(PO.local_art(http, "https://img.example/art.jpg", {}))
            self.assertEqual(http.kw.get("stream"), True)
            self.assertLessEqual(big.read, 2)
            self.assertTrue(big.closed)
            self.assertTrue(PO.local_art(self.Http(Stream(0, "image/jpeg", body=self.image())), "https://img.example/ok.jpg", {}))


# =========================================================================== translation cache and models
class TranslationSafety(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gv-tr-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.path = self.tmp / "cache.json"

    def test_an_unreadable_cache_is_moved_aside_and_reported(self):
        for bad in ('{"_meta": {}, "abc": {"s": "x", "t"', "[1, 2, 3]"):
            with self.subTest(bad=bad):
                for f in self.tmp.glob("cache.json*"):
                    f.unlink()
                self.path.write_text(bad, encoding="utf-8")
                c = T.TranslationCache(self.path)
                self.assertEqual(c.entries, {})
                backups = list(self.tmp.glob("cache.json.bad-*"))
                self.assertEqual(len(backups), 1)
                self.assertEqual(backups[0].read_text(encoding="utf-8"), bad, "kept as it was")
                self.assertIn("could not be read", c.problem)
                self.assertIn(backups[0].name, c.problem)
                c.put("en", "es", "Hello", "Hola")
                c.save()
                self.assertIn("Hola", self.path.read_text(encoding="utf-8"))

    def test_a_cache_that_cannot_be_moved_is_never_overwritten(self):
        self.path.write_text("{broken", encoding="utf-8")
        with mock.patch.object(T.os, "replace", side_effect=PermissionError("in use")):
            tr = T.Translator(cache_path=self.path, glossary_path=self.tmp / "g.yml",
                              overrides_path=self.tmp / "o.yml", models_dir=self.tmp / "models", download=False)
        self.assertTrue(tr.cache.locked)
        self.assertFalse(tr.use_model, "nothing new could be saved: the model is not run")
        tr.cache.put("en", "es", "Hello", "Hola")
        tr.save(prune_unused=True)
        self.assertEqual(self.path.read_text(encoding="utf-8"), "{broken")
        self.assertIn("nor moved aside", tr.problems[0])

    def test_a_model_whose_checksum_is_not_the_pinned_one(self):
        class Download:
            status_code = 200

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def raise_for_status(self):
                pass

            def iter_content(self, n):
                for _ in range(21):
                    yield b"\0" * (1 << 20)
        models = self.tmp / "models"
        with mock.patch("requests.get", lambda *a, **kw: Download()):
            why: dict[str, str] = {}
            self.assertEqual(T.ensure_models(["en_es"], models, errors=why), {"en_es": False})
            self.assertIn("sha256", why["en_es"])
            self.assertFalse((models / "en_es").exists(), "never installed")
            tr = T.Translator(cache_path=self.path, glossary_path=self.tmp / "g.yml",
                              overrides_path=self.tmp / "o.yml", models_dir=models)
            out = tr.translate(["The committee meets on Wednesday evenings."], "en", "es")
        self.assertEqual(out, [(None, False)], "not translated — and no crash")
        self.assertEqual(len(tr.problems), 1)
        self.assertIn("translation model en_es could not be installed", tr.problems[0])
        self.assertIn("MODEL_SHA256", tr.problems[0])


# =========================================================================== whole builds
class WholeBuilds(TempRaw):
    def setUp(self):
        super().setUp()
        self.out = self.tmp / "site"
        self.cache = self.tmp / "cache.json"
        self.cfg = {**common.load_config(), "recurring_events": [], "meeting": {}}
        self.cfg["sources"] = {**(self.cfg.get("sources") or {}), "ics_feeds": []}
        # the test's own glossary and overrides (data/translations' are the committee's: a typo there pauses the
        # translations of a real run, which must not decide these tests)
        self.glossary, self.overrides = self.tmp / "glossary.yml", self.tmp / "overrides.yml"
        self.glossary.write_text("keep:\n  - AA Grapevine\n  - Grapevine\n  - La Viña\n", encoding="utf-8")
        self.overrides.write_text("{}\n", encoding="utf-8")

    def build(self, *flags: str, at: str = T0, cfg: dict | None = None) -> dict:
        real = B.T.Translator
        conf = cfg or self.cfg
        with mock.patch.object(B, "load_config", lambda: conf), mock.patch.object(B, "STATE_DIR", self.tmp / "state"), \
                mock.patch.object(B.T, "Translator", lambda **kw: real(cache_path=self.cache, use_model=False,
                                                                       glossary_path=self.glossary,
                                                                       overrides_path=self.overrides,
                                                                       models_dir=self.tmp / "models", download=False)), \
                mock.patch.object(B.T, "_DEFAULT", None), mock.patch.object(B, "now_iso", return_value=at):
            self.assertEqual(B.main(["--out", str(self.out), "--offline", *flags]), 0)
        return {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in self.out.glob("*.json")}

    def raw_file(self, source: str, its: list[dict], **extra) -> None:
        env = {"source": source, "updated": "2026-10-06T06:00:00Z", "attempted": "2026-10-06T06:00:00Z", "ok": True,
               "error": None, "stats": {}, "items": its, **extra}
        (self.raw / f"{source}.json").write_text(json.dumps(env), encoding="utf-8")

    def sources(self) -> None:
        recent = (datetime.now(timezone.utc) - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
        soon = (datetime.now(timezone.utc) + timedelta(days=20)).strftime("%Y-%m-%d")
        vids = [{"id": f"yt:{i}", "source": "youtube", "kind": "video", "url": f"https://youtube.com/watch?v={i}",
                 "title": f"Video {i}", "lang": "en", "date": recent, "first_seen": recent, "category": "gv",
                 "extra": {}} for i in range(1, 3)]
        self.raw_file("youtube", vids, first_harvest="2026-01-01T00:00:00Z")
        post = {"id": "drive:post", "source": "drive", "kind": "announcement", "url": "https://drive.google.com/x",
                "title": "Welcome GVRs", "lang": "en", "date": recent, "first_seen": recent,
                "category": "announcements", "extra": {"body_md": "Hi", "file_id": "post"}}
        flyer = {"id": "drive:fly", "source": "drive", "kind": "document", "url": "https://drive.google.com/f",
                 "title": "Fall Workshop", "lang": "en", "date": recent, "first_seen": recent, "category": "flyers",
                 "extra": {"file_id": "fly", "event_date": soon, "event_title": "Fall Workshop",
                           "view_url": "https://drive.google.com/f"}}
        self.raw_file("drive", [post, flyer], first_harvest="2026-01-01T00:00:00Z")

    def test_an_unreadable_raw_file_keeps_the_last_builds_data(self):
        self.sources()
        one = self.build()
        self.assertEqual(len(one["videos"]["items"]), 2)
        self.assertIn("drive:post", [i["id"] for i in one["announcements"]["items"]])
        self.assertIn("ev:flyer:fly", [i["id"] for i in one["events"]["items"]])
        wn = {i["id"] for i in one["whatsnew"]["items"]}
        self.assertTrue({"yt:1", "yt:2"} <= wn)
        for source in ("youtube", "drive"):
            (self.raw / f"{source}.json").write_text('{"source": "x", "items": [', encoding="utf-8")
        two = self.build(at="2026-10-06T18:00:00Z")
        self.assertEqual(two["videos"], one["videos"], "the whole file of a single source")
        self.assertEqual(two["drive"], one["drive"])
        self.assertIn("drive:post", [i["id"] for i in two["announcements"]["items"]])
        self.assertIn("ev:flyer:fly", [i["id"] for i in two["events"]["items"]])
        self.assertTrue({"yt:1", "yt:2"} <= {i["id"] for i in two["whatsnew"]["items"]})
        rows = {r["source"]: r for r in two["status"]["sources"]}
        for source, count in (("youtube", 2), ("drive", 2)):
            r = rows[source]
            self.assertFalse(r["ok"], source)
            self.assertEqual(r["count"], count, source)
            self.assertEqual(r["updated"], "2026-10-06T06:00:00Z", "the last success it had")
            self.assertRegex(r["error"], rf"^data/raw/{source}\.json cannot be read \(JSONDecodeError: .+\) — restore it "
                                         r"from git; the site keeps the last build's items$")
        self.assertEqual(two["status"]["counts"]["videos"], 2)

    def test_a_run_over_unreadable_raw_files_rebuilds_nothing(self):
        """Review of round 7: the nightly run moved an unreadable raw file aside and rebuilt the source from scratch
        — from today's listing only, or, when the source failed that night, empty, deployed as an empty section.
        Now the module is not run, the file stays as it is, and every build keeps the last build's items."""
        from scripts.sync import run_all as R
        self.sources()
        recent = (datetime.now(timezone.utc) - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.raw_file("instagram", [{"id": "ig:DeCVK7TktaJ", "source": "instagram", "kind": "post", "category": "gv",
                                     "url": "https://www.instagram.com/p/DeCVK7TktaJ/", "title": "A post", "lang": "en",
                                     "date": recent, "first_seen": recent, "extra": {"shortcode": "DeCVK7TktaJ"}}])
        self.raw_file("articles", [{"id": "art:gv:1", "source": "articles", "kind": "article", "category": "gv",
                                    "url": "https://www.aagrapevine.org/magazine/2026/oct/a-story", "title": "A story",
                                    "lang": "en", "date": recent, "first_seen": recent, "extra": {}}])
        one = self.build()
        self.assertEqual((len(one["instagram"]["items"]), len(one["articles"]["items"])), (1, 1))
        bad = '<<<<<<< HEAD\n{"source": "youtube", "items": []}\n=======\n'
        for source in ("youtube", "instagram", "articles"):
            (self.raw / f"{source}.json").write_text(bad, encoding="utf-8")
        started = []
        fake = mock.Mock(main=lambda argv: started.append(argv))
        for source in ("youtube", "instagram", "articles"):
            with mock.patch.object(R.importlib, "import_module", return_value=fake):
                row = R.run_source(source, [])
            self.assertEqual(row["status"], "failed")
            self.assertTrue(row["note"].startswith(f"data/raw/{source}.json cannot be read (JSONDecodeError"), row)
            self.assertEqual((self.raw / f"{source}.json").read_text(encoding="utf-8"), bad, "left exactly as it was")
        self.assertEqual(started, [], "no module is run")
        self.assertEqual(list(self.raw.glob("*.corrupt-*")), [])
        two = self.build(at="2026-10-07T06:00:00Z")
        for name in ("videos", "instagram", "articles", "spotlight", "writers_archive"):
            self.assertEqual(two[name], one[name], name)
        rows = {r["source"]: r for r in two["status"]["sources"]}
        self.assertEqual((rows["youtube"]["ok"], rows["youtube"]["count"], rows["youtube"]["updated"]),
                         (False, 2, "2026-10-06T06:00:00Z"))
        self.assertEqual((rows["instagram"]["ok"], rows["articles"]["ok"]), (False, False))
        # restored from git: the next run reads it again
        self.sources()
        with mock.patch.object(R.importlib, "import_module", return_value=fake):
            R.run_source("youtube", [])
        self.assertEqual(len(started), 1)

    def test_a_missing_raw_file_keeps_the_last_builds_items(self):
        """Review of round 7: a raw file deleted by a merge or a clean-up deployed an empty section, did not stop the
        cache pruning, and /status/ said "not run yet". The last build's items stay until an update of the source
        works; a source that never had items starts empty, as before."""
        self.sources()
        one = self.build()
        (self.raw / "youtube.json").unlink()
        self.cache_with_unused_entry()
        two = self.build(at="2026-10-06T18:00:00Z")
        self.assertEqual(two["videos"], one["videos"])
        self.assertTrue({"yt:1", "yt:2"} <= {i["id"] for i in two["whatsnew"]["items"]})
        rows = {r["source"]: r for r in two["status"]["sources"]}
        self.assertEqual((rows["youtube"]["ok"], rows["youtube"]["count"], rows["youtube"]["updated"]),
                         (False, 2, "2026-10-06T06:00:00Z"))
        self.assertEqual(rows["youtube"]["error"], "data/raw/youtube.json is missing — the site keeps the last build's "
                                                   "items until an update of this source works (or restore the file "
                                                   "from git)")
        self.assertEqual((rows["podcasts"]["ok"], rows["podcasts"]["error"]), (None, "not run yet"), "never had items")
        self.assertEqual(self.cached(), 1, "the cache is not pruned while a source's texts are not asked for")
        ctx = B.Ctx(offline=True)
        ctx.load_raw(two["status"])
        self.assertEqual(B.prune_blockers(ctx, None), ["data/raw/youtube.json is missing"])
        three = self.build(at="2026-10-07T06:00:00Z")           # still missing: still kept
        self.assertEqual(three["videos"], one["videos"])
        # the source's next update writes the file again (here: with one video)
        video = one["videos"]["items"][0]
        self.raw_file("youtube", [video], first_harvest="2026-01-01T00:00:00Z")
        four = self.build(at="2026-10-07T12:00:00Z")
        self.assertEqual([i["id"] for i in four["videos"]["items"]], [video["id"]])
        self.assertTrue(next(r for r in four["status"]["sources"] if r["source"] == "youtube")["ok"])

    def test_a_missing_raw_file_whose_next_update_fails_keeps_the_last_builds_items(self):
        """Check of the round-7 fix: the source's next update after the file went missing FAILED and wrote the file
        again with nothing in it (run_module's failure mark, or the module's own ok=false save) — the section went
        empty after all, and /status/ lost the last success. Still missing its data: the last build's items stay
        until an update works."""
        from scripts.sync import run_all as R
        self.sources()
        one = self.build()
        (self.raw / "youtube.json").unlink()
        self.build(at="2026-10-06T18:00:00Z")
        crash = mock.Mock(main=mock.Mock(side_effect=RuntimeError("YouTube answered nothing")))
        with mock.patch.object(R.importlib, "import_module", return_value=crash):
            row = R.run_source("youtube", [])
        self.assertEqual(row["status"], "failed")
        self.assertEqual((self.env("youtube")["items"], self.env("youtube")["updated"]), ([], None))
        self.cache_with_unused_entry()
        two = self.build(at="2026-10-07T06:00:00Z")
        self.assertEqual(two["videos"], one["videos"])
        self.assertTrue({"yt:1", "yt:2"} <= {i["id"] for i in two["whatsnew"]["items"]})
        r = next(r for r in two["status"]["sources"] if r["source"] == "youtube")
        self.assertEqual((r["ok"], r["count"], r["updated"]), (False, 2, "2026-10-06T06:00:00Z"))
        self.assertEqual(r["error"], "data/raw/youtube.json went missing and this source's update since did not work "
                                     "(RuntimeError: YouTube answered nothing) — the site keeps the last build's items "
                                     "until one works (or restore the file from git)")
        self.assertEqual(self.cached(), 1, "not pruned")
        ctx = B.Ctx(offline=True)
        ctx.load_raw(two["status"])
        self.assertEqual(B.prune_blockers(ctx, None), ["data/raw/youtube.json holds nothing since it went missing"])
        # the module's own failed save with nothing (RSS and yt-dlp both failed): the same
        self.save("youtube", [], ok=False, error="no feed answered", at="2026-10-07T07:00:00Z")
        three = self.build(at="2026-10-07T12:00:00Z")
        self.assertEqual(three["videos"], one["videos"])
        r = next(r for r in three["status"]["sources"] if r["source"] == "youtube")
        self.assertEqual((r["ok"], r["count"], r["updated"]), (False, 2, "2026-10-06T06:00:00Z"))
        self.assertIn("(no feed answered)", r["error"])
        # an update that works — even one that finds nothing (a reset of a source that has nothing now) — decides
        self.save("youtube", [], at="2026-10-08T06:00:00Z")
        four = self.build(at="2026-10-08T07:00:00Z")
        self.assertEqual(four["videos"]["items"], [])
        r = next(r for r in four["status"]["sources"] if r["source"] == "youtube")
        self.assertEqual((r["ok"], r["count"], r["error"]), (True, 0, None))
        # a source that never had items and fails on its first update: failed, nothing kept, its own error (as before)
        self.save("podcasts", [], ok=False, error="no feed configured")
        five = self.build(at="2026-10-08T08:00:00Z")
        r = next(r for r in five["status"]["sources"] if r["source"] == "podcasts")
        self.assertEqual((r["ok"], r["count"], r["error"]), (False, 0, "no feed configured"))

    def test_sample_data_is_not_kept_for_a_missing_file(self):
        self.out.mkdir(parents=True)
        (self.out / "status.json").write_text(json.dumps({"fixture": True, "sources": [
            {"source": "youtube", "ok": True, "count": 9}]}), encoding="utf-8")
        ctx = B.Ctx(offline=True)
        ctx.load_raw(json.loads((self.out / "status.json").read_text(encoding="utf-8")))
        self.assertEqual((ctx.unreadable, ctx.raw_problems.get("youtube")), (set(), "missing"))

    def test_changes_and_held_reach_status_json(self):
        with mock.patch.object(common, "now_iso", return_value="2026-10-06T06:00:00Z"):
            common.save_raw("podcasts", items(3, "pod"))
            common.save_raw("podcasts", [])
            common.save_raw("articles", items(20, "art"))
            common.save_raw("articles", items(8, "art"))
        with mock.patch.object(common, "now_iso", return_value="2026-10-06T08:00:00Z"):
            common.save_raw("articles", items(2, "art"))            # 6 more join the young hold
        st = self.build()["status"]
        row = next(r for r in st["sources"] if r["source"] == "podcasts")
        self.assertEqual(row["changes"], {"added": 0, "removed": 0, "held": 3})
        self.assertEqual((row["held"]["kept"], row["held"]["since"]), (3, "2026-10-06T06:00:00Z"))
        self.assertNotIn("ids", row["held"], "the ids stay in data/raw")
        row = next(r for r in st["sources"] if r["source"] == "articles")
        self.assertEqual((row["held"]["kept"], row["held"]["since"]), (18, "2026-10-06T06:00:00Z"))
        self.assertIn("later", self.env("articles")["held"])
        self.assertFalse({"ids", "later"} & set(row["held"]), "the ids (and their own times) stay in data/raw")
        other = next(r for r in st["sources"] if r["source"] == "youtube")
        self.assertEqual((other["changes"], other["held"]), (None, None), "never ran")

    def test_unchanged_files_keep_their_stamp(self):
        self.sources()
        files = ("announcements", "events", "whatsnew", "spotlight", "writers_archive", "shop", "meetings",
                 "audio_project", "quote")
        self.build(at="2026-10-06T12:00:00Z")
        before = {n: (self.out / f"{n}.json").read_bytes() for n in files}
        two = self.build(at="2026-10-06T18:00:00Z")
        for n in files:
            self.assertEqual((self.out / f"{n}.json").read_bytes(), before[n], n)
            self.assertEqual(two[n]["updated"], "2026-10-06T12:00:00Z", n)
        self.assertEqual(two["status"]["generated"], "2026-10-06T18:00:00Z", "/status/ still says when data was made")
        self.assertEqual(two["videos"]["updated"], "2026-10-06T06:00:00Z", "a source's own time: its last read")
        env = json.loads((self.raw / "drive.json").read_text(encoding="utf-8"))
        env["items"][0]["title"] = "Welcome new GVRs"
        (self.raw / "drive.json").write_text(json.dumps(env), encoding="utf-8")
        three = self.build(at="2026-10-07T06:00:00Z")
        self.assertEqual(three["announcements"]["updated"], "2026-10-07T06:00:00Z", "its content changed")
        self.assertEqual(three["events"]["updated"], "2026-10-06T12:00:00Z")

    def cache_with_unused_entry(self) -> None:
        c = T.TranslationCache(self.cache)
        c.put("en", "es", "An old title nobody needs", "Un título viejo")
        c.save()

    def cached(self) -> int:
        return len(T.TranslationCache(self.cache).entries)

    def test_pruning_goes_on_while_a_settings_note_is_open(self):
        self.cache_with_unused_entry()
        cfg = {**self.cfg, "recurring_events": ["not an event"]}
        st = self.build(cfg=cfg)["status"]
        self.assertIn("recurring_events", st["problems"])
        self.assertEqual(st["translations"]["pending"], 0)
        self.assertEqual(self.cached(), 0, "pruned although a settings note is open")

    def test_no_pruning_while_a_raw_file_cannot_be_read(self):
        self.cache_with_unused_entry()
        (self.raw / "youtube.json").write_text("{broken", encoding="utf-8")
        self.build()
        self.assertEqual(self.cached(), 1)
        ctx = B.Ctx(offline=True)
        ctx.load_raw()
        self.assertEqual(B.prune_blockers(ctx, None), ["data/raw/youtube.json could not be read"])
        self.assertEqual(B.prune_blockers(ctx, mock.Mock(file_errors={"glossary": "bad"}))[-1],
                         "data/translations/glossary.yml could not be read")

    def test_a_builder_that_fails_keeps_the_last_builds_file_and_says_so(self):
        """Review N2-3: a site-file builder that raised wrote an EMPTY meetings / quote / shop / booth / writers
        archive file while /status/ said OK. Now the last build's file is kept (empty only when there is none),
        the source's row is failed with the reason, status.json problems.site_files names it, and a kept quote
        keeps its own day — so the Morning check still sees that today's quote is not there."""
        self.sources()
        self.out.mkdir(parents=True)
        last_meetings = {**B.MTG.empty_site("2026-10-05T06:00:00Z"), "items": [{"id": "mtg:1", "title": "Home Group"}]}
        last_quote = {"updated": "2026-10-05T06:00:00Z", "fixture": False, "items": [
            {"id": "quote:gv:2026-10-05", "pub": "gv", "date": "2026-10-05", "url": "https://www.aagrapevine.org/",
             "text": "Yesterday's quote"}]}
        for name, doc in (("meetings", last_meetings), ("quote", last_quote)):
            (self.out / f"{name}.json").write_text(json.dumps(doc), encoding="utf-8")
        self.cache_with_unused_entry()
        boom = RuntimeError("boom")
        with mock.patch.object(B.MTG, "build_site", side_effect=boom), \
                mock.patch.object(B.QUOTE, "build_site", side_effect=boom), \
                mock.patch.object(B, "build_shop", side_effect=KeyError("plans")), \
                self.assertLogs("build_data", "ERROR") as logs:
            one = self.build()
        self.assertEqual(one["meetings"], last_meetings, "the last build's file, as it was")
        self.assertEqual(one["quote"], last_quote)
        self.assertEqual([i["date"] for i in one["quote"]["items"]], ["2026-10-05"], "not today's quote")
        self.assertEqual(one["shop"]["botm"], [], "no last shop.json: an empty one")
        rows = {r["source"]: r for r in one["status"]["sources"]}
        self.assertEqual((rows["meetings"]["ok"], rows["meetings"]["error"]),
                         (False, "data/site/meetings.json could not be built (RuntimeError: boom) — the last build's "
                                 "is kept"))
        self.assertFalse(rows["quote"]["ok"])
        self.assertEqual(rows["shop"]["error"], "data/site/shop.json could not be built (KeyError: 'plans') — it is "
                                                "empty until a build works (there was no last build's file to keep)")
        self.assertIsNone(rows["youtube"]["error"], "the other sources as they are")
        self.assertEqual(one["status"]["problems"]["site_files"],
                         " / ".join(rows[s]["error"] for s in ("meetings", "quote", "shop")))
        self.assertEqual((one["status"]["counts"]["meetings"], one["status"]["counts"]["quote"]), (1, 1))
        self.assertTrue(any("meetings.json could not be built (RuntimeError: boom) — the last build's is kept" in m
                            for m in logs.output))
        self.assertEqual(self.cached(), 1, "the store's texts were not asked for: the cache is not pruned")
        # the booth display's file: under the Drive's row
        with mock.patch.object(B, "build_booth", side_effect=ValueError("odd file")):
            two = self.build(at="2026-10-06T18:00:00Z")
        drive = next(r for r in two["status"]["sources"] if r["source"] == "drive")
        self.assertEqual((drive["ok"], drive["error"]), (False, "data/site/booth.json could not be built (ValueError: "
                                                               "odd file) — it is empty until a build works (there was "
                                                               "no last build's file to keep)"))
        # the builders work again: the rows are fine, nothing is named
        three = self.build(at="2026-10-07T06:00:00Z")
        self.assertNotIn("site_files", three["status"]["problems"])
        self.assertTrue(next(r for r in three["status"]["sources"] if r["source"] == "drive")["ok"])

    def test_one_item_in_a_form_the_build_cannot_read_is_left_out_and_named(self):
        """Review N2-8: one Drive item whose details (extra) were a string, or a content/events event whose own
        translations were a list, stopped the WHOLE build (AttributeError). Now such a raw item is left out and the
        own translations in another form are not used (the event still shows); an event that fails in any other way
        is left out alone. The others stay, and what was left out is named — in the log, under its source's notes on
        /status/ and in status.json problems.items (the run summary's "Items left out")."""
        self.sources()
        env = self.env("drive")
        env["items"].append({**env["items"][1], "id": "drive:odd", "title": "Odd flyer", "extra": "oops"})
        (self.raw / "drive.json").write_text(json.dumps(env), encoding="utf-8")
        soon = (datetime.now(timezone.utc) + timedelta(days=10)).strftime("%Y-%m-%d")
        manual = [{"id": f"ev:manual:{n}", "source": "committee", "kind": "event", "url": "", "title": title,
                   "lang": "en", "date": soon, "first_seen": "2026-10-01T00:00:00Z", "category": "neta65",
                   "extra": {"start": soon, "file": f"content/events/{n}.md", **extra}}
                  for n, title, extra in (("good", "Fall Workshop at the office", {}),
                                          ("odd", "Spring Assembly", {"location": "Tyler, TX",
                                                                      "own_i18n": ["Asamblea de Primavera"]}),
                                          ("broken", "Summer Picnic", {"location": "Broken Place"}))]
        self.raw_file("manual_events", manual)
        real_tba = B.location_is_tba

        def location_is_tba(v):         # a bug that one event meets
            if v == "Broken Place":
                raise ValueError("cannot read this place")
            return real_tba(v)
        with mock.patch.object(B, "location_is_tba", location_is_tba),                 self.assertLogs("build_data", "WARNING") as logs:
            one = self.build()
        ids = [i["id"] for i in one["events"]["items"]]
        self.assertIn("ev:flyer:fly", ids, "the other Drive flyer is still an event")
        self.assertIn("ev:manual:good", ids)
        self.assertIn("ev:manual:odd", ids, "own translations in another form are not used; the event shows")
        self.assertNotIn("ev:manual:broken", ids)
        self.assertNotIn("drive:odd", [i["id"] for i in one["drive"]["items"]])
        rows = {r["source"]: r for r in one["status"]["sources"]}
        self.assertTrue(rows["drive"]["ok"], "one odd item does not fail the source")
        drive_note = "data/raw/drive.json: 1 item(s) left out — their details (extra) are not a mapping: drive:odd"
        self.assertIn(drive_note, rows["drive"]["stats"]["warnings"])
        self.assertEqual(rows["manual_events"]["stats"]["warnings"],
                         ["event ev:manual:broken (content/events/broken.md) left out — ValueError: cannot read this "
                          "place"])
        self.assertEqual(one["status"]["problems"]["items"],
                         f"{drive_note} / {rows['manual_events']['stats']['warnings'][0]}")
        self.assertTrue(any("ev:manual:broken" in m for m in logs.output))
        # (the run summary lists them under "Items left out" — tests/test_ops_scripts.py)

    def test_a_time_zone_that_is_not_one_falls_back_to_central(self):
        cfg = {**self.cfg, "site": {**(self.cfg.get("site") or {}), "timezone": "Mars/Base"}}
        with mock.patch.object(B, "load_config", lambda: cfg):
            ctx = B.Ctx(offline=True)
        self.assertEqual(ctx.tz.key, "America/Chicago")
        self.assertIn("“Mars/Base” is not a time zone", ctx.raw_problems["timezone"])
        with mock.patch.object(B, "load_config", lambda: self.cfg):
            self.assertNotIn("timezone", B.Ctx(offline=True).raw_problems)
        st = self.build(cfg=cfg)["status"]
        self.assertIn("timezone", st["problems"])
        self.assertEqual(common.zone_or_central("Mars/Base").key, "America/Chicago")
        self.assertEqual(common.zone_or_central("America/Denver").key, "America/Denver")

    def test_a_glossary_in_the_wrong_form_reaches_status_json(self):
        # review N4-23: a whole file in the wrong form is a file error (a Settings problem; the cache is kept); one
        # line in the wrong form is left out and named (a Settings problem too, and translations.file_notes →
        # /status/)
        self.glossary.write_text("keep:\n  - AA Grapevine\n  - [La Viña]\n", encoding="utf-8")
        st = self.build()["status"]
        note = "data/translations/glossary.yml: keep: entry 2 is a list, not a name — left out"
        self.assertEqual((st["translations"]["file_notes"], st["translations"]["problems"]), ([note], []))
        self.assertEqual(st["problems"]["translations"], note)
        self.glossary.write_text("keep: AA Grapevine\n", encoding="utf-8")
        st = self.build(at="2026-10-06T18:00:00Z")["status"]
        self.assertEqual(st["problems"]["translations"],
                         "data/translations/glossary.yml could not be read (ValueError: keep: must be a list (each "
                         "entry on its own line starting with “- ”), but it is a single text) — new texts stay "
                         "untranslated until it is fixed")
        self.assertEqual(st["translations"]["file_notes"], [])

    def test_texts_still_in_their_original_language_reach_status_json(self):
        # review N4-24: a cached translation that kept its original text (cache "k") and that the site uses is listed
        # with a ready overrides.yml line (status.json translations.kept_original → /status/)
        es = "La Viña esta presente este fin de semana en la convención de nuestra área"
        recent = (datetime.now(timezone.utc) - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.raw_file("youtube", [{"id": "yt:es", "source": "youtube", "kind": "video", "category": "lv",
                                   "url": "https://youtube.com/watch?v=es", "title": es, "lang": "es", "date": recent,
                                   "first_seen": recent, "extra": {}}], first_harvest="2026-01-01T00:00:00Z")
        c = T.TranslationCache(self.cache)
        c.put("es", "en", es, es, kept=True)
        c.meta["kept_checked"] = T.KEPT_CHECKED
        c.save()
        st = self.build()["status"]
        kept = st["translations"]["kept_original"]
        self.assertIn({"text": es, "from": "es", "to": "en", "since": T._utc_day(), "line": f'"{es}": {{ en: "" }}'},
                      kept)

    def test_translation_problems_reach_status_json(self):
        self.cache.write_text("{broken", encoding="utf-8")
        st = self.build()["status"]
        self.assertEqual(len(st["translations"]["problems"]), 1)
        self.assertIn("cache.json could not be read", st["translations"]["problems"][0])
        self.assertIn("cache.json could not be read", st["problems"]["translations"], "a Settings problem too")
        self.assertEqual(len(list(self.tmp.glob("cache.json.bad-*"))), 1)


# =========================================================================== a raw file that cannot be read
class UnreadableRawFiles(TempRaw):
    """Review of round 7: a raw file that cannot be read is never rebuilt from scratch over — not by load_raw (it
    raises, the file stays), not by save_raw, not by run_module's failure mark — and run_all does not run its source:
    Instagram's clean-up would otherwise delete the pictures of every older post, and the articles would lose their
    archive."""

    BAD = '{"source": "x", "items": [ {"id": "a"'

    def test_nothing_is_written_over_it(self):
        p = self.raw / "demo.json"
        p.write_text(self.BAD, encoding="utf-8")
        with self.assertRaises(common.UnreadableRaw) as cm:
            common.load_raw("demo")
        self.assertRegex(str(cm.exception), r"^data/raw/demo\.json cannot be read \(JSONDecodeError: .+\) — restore it "
                                            r"from git; the site keeps the last build's items$")
        with self.assertRaises(common.UnreadableRaw):
            common.save_raw("demo", [{"id": "y", "title": "Y"}], ok=True)
        with self.assertRaises(common.UnreadableRaw):
            common.save_raw("demo", [], ok=False, error="site down")
        self.assertEqual(common.run_module("demo", lambda: 1 / 0), 0)                   # a crash: no failure mark
        self.assertEqual(common.run_module("demo", lambda: common.save_raw("demo", [], ok=False)), 0)
        self.assertEqual(p.read_text(encoding="utf-8"), self.BAD)
        self.assertEqual(list(self.raw.glob("demo.json*")), [p])
        self.assertIsNotNone(common.raw_unreadable("demo"))
        self.assertIsNone(common.raw_unreadable("nothing-yet"))
        self.assertEqual(common.load_raw("nothing-yet")["items"], [], "a missing file: a new source")

    def test_instagram_is_not_run_and_keeps_its_pictures(self):
        from scripts.sync import instagram as I
        from scripts.sync import run_all as R
        thumbs = self.tmp / "ig"
        thumbs.mkdir()
        (thumbs / "DcAAAATktaA.webp").write_bytes(b"webp")
        (self.raw / "instagram.json").write_text(self.BAD, encoding="utf-8")

        def no_network(**kw):
            raise AssertionError("no request may be made")
        with mock.patch.object(I, "THUMB_DIR", thumbs), mock.patch.object(I, "PoliteSession", no_network):
            row = R.run_source("instagram", [])
            self.assertEqual(common.run_module("instagram", lambda: I.main(["--no-enrich"])), 0)   # run by hand
        self.assertEqual(row["status"], "failed")
        self.assertIn("data/raw/instagram.json cannot be read", row["note"])
        self.assertTrue((thumbs / "DcAAAATktaA.webp").exists())
        self.assertEqual((self.raw / "instagram.json").read_text(encoding="utf-8"), self.BAD)

    def test_the_articles_and_the_crawl_are_not_run(self):
        from scripts.sync import run_all as R
        for module, raw in (("articles", "articles"), ("crawl", "pdfs")):
            (self.raw / f"{raw}.json").write_text(self.BAD, encoding="utf-8")
            with mock.patch.object(R.importlib, "import_module", side_effect=AssertionError("not imported")):
                row = R.run_source(module, [])
            self.assertEqual(row["status"], "failed", module)
            self.assertIn(f"data/raw/{raw}.json cannot be read", row["note"])
            self.assertEqual((self.raw / f"{raw}.json").read_text(encoding="utf-8"), self.BAD)

    def test_the_bulletin_still_updates_when_only_the_events_file_cannot_be_read(self):
        from scripts.sync import announcements as A
        from scripts.sync import run_all as R
        for d in ("bulletin", "events"):
            (self.tmp / d).mkdir()
        (self.tmp / "bulletin" / "2026-10-01-welcome.md").write_text("---\ntitle: Welcome\n---\nHi.\n", encoding="utf-8")
        (self.raw / "manual_events.json").write_text(self.BAD, encoding="utf-8")
        with mock.patch.object(A, "ANN_DIR", self.tmp / "bulletin"), mock.patch.object(A, "EVENTS_DIR", self.tmp / "events"), \
                mock.patch.object(A, "LEGACY_ANN_DIR", self.tmp / "none"):
            row = R.run_source("announcements", [])
        self.assertEqual([i["title"] for i in self.env("announcements")["items"]], ["Welcome"])
        self.assertTrue(self.env("announcements")["ok"])
        self.assertEqual((self.raw / "manual_events.json").read_text(encoding="utf-8"), self.BAD)
        self.assertEqual(row["status"], "failed")
        self.assertIn("data/raw/manual_events.json cannot be read", row["note"])


# =========================================================================== the /status/ page
STATUS_PAGE_JS = r"""
process.env.ONLY = "status.njk";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-status-page-"));
try {
  const elev = new Eleventy("src", dir, {
    quietMode: true, configPath: "eleventy.config.js",
    config(cfg) { cfg.addGlobalData("eleventyComputed", { db: (data) => ({ ...data.db, status: input.status }) }); },
  });
  const pages = (await elev.toJSON()).filter((p) => /\/status\/$/.test(p.url));
  out(Object.fromEntries(pages.map((p) => [p.url.includes("/es/") ? "es" : "en", p.content])));
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""


class StatusPage(unittest.TestCase):
    def test_every_english_message_says_so(self):
        # the update's own messages are English on /es/status/ too: each block is lang="en", under a caption that
        # says so in Spanish (the failed source's <pre>s are checked by tests/test_accessibility.py)
        page = (ROOT / "src" / "pages" / "status.njk").read_text(encoding="utf-8")
        lists = [m.start() for m in re.finditer(r'<ul lang="en"', page)]
        self.assertEqual(len(lists), 2, "a source's notes, translation problems")
        for at in lists:
            self.assertIn('"community.status.notes_caption" | t(lang)', page[at - 200:at])
        strings = json.loads((ROOT / "src" / "_i18n" / "community.json").read_text(encoding="utf-8"))
        self.assertIn("(en inglés)", strings["community.status.notes_caption"]["es"])

    def test_on_hold_notes_and_translation_problems(self):
        if str(Path(__file__).resolve().parent) not in sys.path:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
        from nodejs import run_js
        status = json.loads((ROOT / "data" / "site" / "status.json").read_text(encoding="utf-8"))
        for row in status["sources"]:
            row["held"], row["stats"] = None, {k: v for k, v in (row.get("stats") or {}).items() if k != "warnings"}
            if row["source"] == "drive":
                row["held"] = {"since": "2026-10-06T18:00:00Z", "kept": 3, "previous": 35, "found": 32, "drop": False,
                               "examples": ["Flyer 1"]}
            if row["source"] == "meetings":
                row["stats"]["warnings"] = ["Northwest Texas Area 66: feed answered HTTP 202 <b>bold</b>"]
            if row["source"] == "podcasts":
                row["held"] = {"since": "2026-10-06T18:00:00Z", "kept": 1, "previous": 300, "found": 299, "drop": True}
        status["translations"]["problems"] = ["data/translations/cache.json could not be read (JSONDecodeError)"]
        # (round 39, review N4-23) a glossary line in the wrong form, left out: its own calm line, in the same list
        status["translations"]["file_notes"] = ["data/translations/glossary.yml: keep: entry 2 is a list, not a name — "
                                                "left out"]
        # (round 39, review N4-24) a text still in its original language, with its ready overrides.yml line
        status["translations"]["kept_original"] = [{"text": "La Viña está presente", "from": "es", "to": "en",
                                                    "since": "2026-11-28", "line": '"La Viña está presente": { en: "" }'}]
        pages = run_js(self, STATUS_PAGE_JS, data={"status": status})
        words = {"en": ("On hold", "did not find 3 items that were here before", "did not find 1 item that was",
                        "On hold since", "Notes from the last update (1)", "could not translate everything",
                        "A few lines of the translation glossary", "keep: entry 2 is a list, not a name",
                        "Texts still in their original language: 1", "between the empty quotes"),
                 "es": ("En espera", "no encontró 3 elementos que antes estaban aquí", "no encontró 1 elemento",
                        "En espera desde", "Notas de la última actualización (1)", "no pudo traducir todo",
                        "algunas líneas del glosario", "keep: entry 2 is a list, not a name",
                        "Textos que siguen en su idioma original: 1", "entre las comillas vacías")}
        for lang, html in pages.items():
            with self.subTest(lang=lang):
                text = re.sub(r"\s+", " ", html)
                for w in words[lang]:
                    self.assertIn(w, text)
                self.assertIn("feed answered HTTP 202 &lt;b&gt;bold&lt;/b&gt;", text, "raw text, escaped")
                self.assertIn("cache.json could not be read (JSONDecodeError)", text)
                self.assertIn('<code class="block whitespace-pre-wrap font-mono" lang="es">&quot;La Viña está presente&quot;: '
                              '{ en: &quot;&quot; }</code>', text, "the line as code, in its text's language")
                self.assertNotIn("undefined", text)
                self.assertNotIn("[object Object]", text)
        self.assertEqual(set(pages), {"en", "es"})


if __name__ == "__main__":
    unittest.main()
