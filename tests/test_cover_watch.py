"""The magazine cover watch (round 49) — scripts/sync/cover_watch.py and status.json `covers_watch` (build_data). No
network: the raw envelopes are plain dicts here, and data/raw is a temporary folder for the build_data tests.

  * Window      — the issues of the last WINDOW_MONTHS and the next AHEAD_MONTHS only: the back catalogue's gaps
                  (Grapevine 1948-09, La Viña's 2016 issues) are never reported.
  * Rows        — found / missing in Drive, newest first (Grapevine before La Viña), at most MAX_ROWS; La Viña's key
                  taken to the issue's first month; only a magazine with a cover in Drive is watched.
  * Ready       — a missing cover is told 24 h after its editor's letter was first seen, or (no letter) once the
                  issue's month has begun and its first story is 24 h old.
  * DriveRead   — drive_complete: false after a failed read, one stopped early, an unreadable or unconfirmed folder.
  * WhereToSave — the file name, the year folder as the committee sees it (the panel folder first), its link (the year
                  folder when a cover sits in it, else the covers folder), the publisher's picture, the letter.
  * SiteGap     — only the newest issue, with its reason, and only once the articles update ran after the grace.
  * OddData     — empty and malformed envelopes never raise.
  * BuildData   — Ctx.hub_issues ignores an archive-only issue entry (its stories stay out of What's New);
                  covers_watch is null when Drive's or the articles' raw file is missing or unreadable (not when the
                  articles update merely failed); build_status carries it and survives a watch that raises.

    python -m unittest tests.test_cover_watch -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.sync import build_data as B  # noqa: E402
from scripts.sync import common  # noqa: E402
from scripts.sync import cover_watch as CW  # noqa: E402
from scripts.sync import drive as D  # noqa: E402

NOW = datetime(2026, 12, 13, 22, 0, tzinfo=timezone.utc)
TODAY = date(2026, 12, 13)
PANEL_NAME = "2027-2028_Panel77_GVLV"
COVERS_ID = {"gv": "GV-COVERS", "lv": "LV-COVERS"}
FOLDER = "https://drive.google.com/drive/folders/"


def iso(t: datetime) -> str:
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ago(hours: float) -> str:
    return iso(NOW - timedelta(hours=hours))


def story(pub: str, key: str, slug: str = "a-story", seen: str | None = None, title: str = "A story",
          status: str = "ok") -> dict:
    """A raw articles item (articles.py): its address ends in its slug."""
    site = "https://www.aagrapevine.org/magazine" if pub == "gv" else "https://www.aalavina.org/revista"
    return {"id": f"{pub}:{key}:{slug}", "kind": "article", "source": "grapevine" if pub == "gv" else "lavina",
            "url": f"{site}/{key}/{slug}", "title": title, "first_seen": seen or ago(24 * 6), "status": status,
            "category": pub, "extra": {"publication": pub, "issue_key": key}}


def letter(pub: str, key: str, seen: str, slug: str | None = None, **kw) -> dict:
    return story(pub, key, slug or ("letter-editor" if pub == "gv" else "carta-de-bienvenida"), seen, **kw)


def cover(pub: str, key: str, *, year_folder: str | None = None, path: list[str] | None = None,
          chain: list[str] | None = None, status: str = "ok", panel=77, seen: str = "2026-11-16T21:58:02Z") -> dict:
    """A raw Drive cover item (drive.build_item): extra.cover, its folders below the panel and their ids
    (folder_chain = root, panel, one id per folder of path)."""
    y = year_folder or key[:4]
    if path is None:
        path = ["photos", "AAGrapevine_covers" if pub == "gv" else "AALavina_covers", y]
    if chain is None:
        chain = ["ROOT", "P77", "PHOTOS", COVERS_ID[pub], f"{pub.upper()}-{y}"][:2 + len(path)]
    return {"id": f"drive:{pub}-{key}-{y}", "source": "drive", "kind": "photo", "category": "photos", "status": status,
            "first_seen": seen, "extra": {"cover": D.cover_ref(pub, key), "path": path, "folder_chain": chain,
                                          "panel": panel}}


def drive_env(items: list[dict], ok: bool = True, attempted: str = "2026-12-13T21:30:00Z", **stats) -> dict:
    return {"source": "drive", "ok": ok, "updated": attempted, "attempted": attempted,
            "stats": {"panel_folders": [{"panel": 77, "label": "Panel 77 (2027–2028)", "name": PANEL_NAME, "id": "P77"}],
                      "truncated": False, "unreadable_folders": 0, "unconfirmed_folders": 0, "covers_unrecognized": 0,
                      **stats},
            "items": items}


def articles_env(items: list[dict], issues: dict | None = None, attempted: str = "2026-12-13T21:00:00Z",
                 ok: bool = True) -> dict:
    return {"source": "articles", "ok": ok, "updated": attempted, "attempted": attempted, "items": items,
            "issues": issues or {}}


def hub_entry(pub: str, key: str, **kw) -> dict:
    return {"label": key, "key": key, "publication": pub, "hub": "https://www.aagrapevine.org/magazine",
            "seen": ago(1), **kw}


def archive_entry(pub: str, key: str, **kw) -> dict:
    """contract C1: an issue known only from the archive (articles.py, round 49)."""
    return {"key": key, "publication": pub, "label": key, "source": "archive", **kw}


def watch(arts: dict, drv: dict, now: datetime = NOW, today: date = TODAY) -> dict:
    out = CW.watch(arts, drv, now, today)
    assert out is not None
    return out


def rows(out: dict) -> dict[str, dict]:
    return {r["id"]: r for r in out["issues"]}


# =========================================================================== the window
class Window(unittest.TestCase):
    def test_twelve_months_back_and_four_ahead(self):
        keys = ["2025-11", "2025-12", "2026-06", "2027-04", "2027-05"]
        out = watch(articles_env([story("gv", k) for k in keys]), drive_env([cover("gv", "2026-06")]))
        self.assertEqual([r["id"] for r in out["issues"]], ["gv:2027-04", "gv:2026-06", "gv:2025-12"])

    def test_the_back_catalogues_gaps_are_never_reported(self):
        # Drive's own gaps (Grapevine 1948-09, La Viña 2016-05): nothing the site knows of those issues — and even an
        # issue entry of one is far outside the window
        drv = drive_env([cover("gv", "1948-08"), cover("gv", "1948-10"), cover("gv", "2026-12"),
                         cover("lv", "2016-03"), cover("lv", "2016-09"), cover("lv", "2026-11")])
        arts = articles_env([story("gv", "2026-12"), story("lv", "2026-11")],
                            {"gv:1948-09": hub_entry("gv", "1948-09"), "lv:2016-05": hub_entry("lv", "2016-05")})
        out = watch(arts, drv)
        self.assertEqual([(r["id"], r["drive"]) for r in out["issues"]], [("gv:2026-12", "found"), ("lv:2026-11", "found")])


# =========================================================================== the rows
class Rows(unittest.TestCase):
    def test_found_and_missing(self):
        drv = drive_env([cover("gv", "2026-12"), cover("lv", "2026-11")])
        arts = articles_env([story("gv", "2026-12"), story("gv", "2027-01"), story("lv", "2026-11")])
        r = rows(watch(arts, drv))
        self.assertEqual({k: v["drive"] for k, v in r.items()},
                         {"gv:2027-01": "missing", "gv:2026-12": "found", "lv:2026-11": "found"})
        self.assertEqual((r["gv:2027-01"]["magazine"], r["gv:2027-01"]["label"], r["gv:2027-01"]["label_es"]),
                         ("Grapevine", "January 2027", "Enero 2027"))
        self.assertEqual(sorted(r["gv:2027-01"]),
                         sorted(["id", "pub", "key", "magazine", "label", "label_es", "drive", "ready", "file", "folder",
                                 "folder_url", "year_folder", "picture", "picture_size", "letter", "online",
                                 "letter_seen", "site_cover", "site_gap", "site_reason"]))   # exactly contract C2

    def test_a_cover_that_left_drive_or_an_issue_entry_without_stories(self):
        drv = drive_env([cover("gv", "2026-11"), cover("gv", "2026-12", status="gone")])
        arts = articles_env([story("gv", "2026-11")], {"gv:2026-12": hub_entry("gv", "2026-12"),
                                                       "gv:2027-01": archive_entry("gv", "2027-01")})
        r = rows(watch(arts, drv))
        self.assertEqual(r["gv:2026-12"]["drive"], "missing", "a cover that left Drive is not there")
        self.assertEqual(r["gv:2027-01"]["drive"], "missing", "the issues map counts, an archive-only entry too")
        self.assertFalse(r["gv:2027-01"]["ready"], "no story, no letter: nothing says the cover is online yet")

    def test_la_vinas_key_is_its_issues_first_month(self):
        drv = drive_env([cover("lv", "2026-11")])
        arts = articles_env([story("lv", "2026-12"), story("lv", "2027-02", "x"), letter("lv", "2027-01", ago(30))],
                            {"lv:2026-12": hub_entry("lv", "2026-12", cover="/assets/cache/articles/a.webp")})
        r = rows(watch(arts, drv))
        self.assertEqual(list(r), ["lv:2027-01", "lv:2026-11"])
        self.assertEqual(r["lv:2026-11"]["drive"], "found")
        self.assertTrue(r["lv:2026-11"]["site_cover"])
        jan = r["lv:2027-01"]
        self.assertEqual((jan["drive"], jan["file"], jan["label"], jan["label_es"]),
                         ("missing", "LaVina_2027-01_Enero-Febrero.jpg", "January–February 2027", "Enero–Febrero 2027"))

    def test_newest_first_grapevine_first_at_most_sixteen(self):
        keys = [f"{y}-{m:02d}" for y, m in [(2025, 12)] + [(2026, m) for m in range(1, 13)] + [(2027, m) for m in range(1, 5)]]
        arts = articles_env([story("gv", k) for k in keys] + [story("lv", k) for k in keys if int(k[5:]) % 2])
        out = watch(arts, drive_env([cover("gv", "2026-01"), cover("lv", "2026-01")]))
        ids = [r["id"] for r in out["issues"]]
        self.assertEqual(len(ids), CW.MAX_ROWS)
        self.assertEqual(ids[:5], ["gv:2027-04", "gv:2027-03", "lv:2027-03", "gv:2027-02", "gv:2027-01"])

    def test_only_a_magazine_with_a_cover_in_drive_is_watched(self):
        arts = articles_env([story("gv", "2027-01"), story("lv", "2027-01")])
        self.assertEqual([r["id"] for r in watch(arts, drive_env([cover("gv", "2026-12")]))["issues"]], ["gv:2027-01"])
        # no magazine with a live cover (none, a gone one, one whose name could not be read): cannot be judged
        unread = cover("gv", "2026-12")
        unread["extra"]["cover"] = {"pub": "gv", "year": 2026, "month": None, "issue": None, "months": [], "key": ""}
        for items in ([], [cover("gv", "2026-12", status="gone")], [unread]):
            with self.subTest(items=len(items)):
                self.assertIsNone(CW.watch(arts, drive_env(items, covers_unrecognized=len(items)), NOW, TODAY))

    def test_the_run_times_and_the_unrecognized_count(self):
        out = watch(articles_env([story("gv", "2027-01")], attempted="2026-12-13T21:00:00+00:00"),
                    drive_env([cover("gv", "2026-12")], covers_unrecognized=2))
        self.assertEqual((out["drive_attempted"], out["articles_attempted"], out["unrecognized"]),
                         ("2026-12-13T21:30:00Z", "2026-12-13T21:00:00Z", 2))
        self.assertEqual(sorted(out), ["articles_attempted", "drive_attempted", "drive_complete", "issues", "unrecognized"])


# =========================================================================== ready
class Ready(unittest.TestCase):
    drv = staticmethod(lambda: drive_env([cover("gv", "2026-11")]))

    def row(self, items: list[dict], now: datetime = NOW, today: date = TODAY, key: str = "2027-01") -> dict:
        return rows(watch(articles_env(items), self.drv(), now, today))[f"gv:{key}"]

    def test_the_letter_settles_for_a_day(self):
        self.assertFalse(self.row([story("gv", "2027-01"), letter("gv", "2027-01", ago(23))])["ready"])
        self.assertTrue(self.row([story("gv", "2027-01"), letter("gv", "2027-01", ago(24))])["ready"])
        # the letter by its title ("Carta de Bienvenida", any address) or by an address with the month in it
        self.assertTrue(self.row([letter("gv", "2027-01", ago(25), slug="x", title="Letter from the Editor")])["ready"])
        self.assertTrue(self.row([letter("gv", "2027-01", ago(25), slug="letter-editor-january-2027")])["ready"])

    def test_no_letter_the_month_has_begun_and_the_first_story_is_a_day_old(self):
        # January's stories online for days, but no letter yet and January has not begun: not yet
        self.assertFalse(self.row([story("gv", "2027-01", seen=ago(24 * 5))])["ready"])
        jan2 = datetime(2027, 1, 2, 12, 0, tzinfo=timezone.utc)
        self.assertTrue(self.row([story("gv", "2027-01", seen=iso(jan2 - timedelta(hours=24)))], jan2, jan2.date())["ready"])
        self.assertFalse(self.row([story("gv", "2027-01", seen=iso(jan2 - timedelta(hours=2)))], jan2, jan2.date())["ready"])

    def test_a_found_cover_is_never_ready(self):
        self.assertFalse(self.row([letter("gv", "2026-11", ago(24 * 30))], key="2026-11")["ready"])

    def test_a_gone_letter_does_not_count(self):
        r = self.row([story("gv", "2027-01", seen=ago(24 * 5)), letter("gv", "2027-01", ago(48), status="gone")])
        self.assertEqual((r["ready"], r["letter"], r["letter_seen"]), (False, "", None))


# =========================================================================== a complete Drive read
class DriveRead(unittest.TestCase):
    def test_only_a_whole_read_can_say_a_cover_is_not_there(self):
        arts = articles_env([story("gv", "2027-01")])
        self.assertTrue(watch(arts, drive_env([cover("gv", "2026-12")]))["drive_complete"])
        for change in ({"ok": False}, {"truncated": True}, {"unreadable_folders": 1}, {"unconfirmed_folders": 2},
                       {"unreadable_folders": "x"}):
            with self.subTest(change=change):
                drv = drive_env([cover("gv", "2026-12")], ok=change.pop("ok", True), **change)
                out = watch(arts, drv)
                self.assertFalse(out["drive_complete"])
                self.assertEqual(rows(out)["gv:2027-01"]["drive"], "missing")    # the row says what Drive held

    def test_an_older_envelope_without_the_folder_counts(self):
        drv = drive_env([cover("gv", "2026-12")])
        for k in ("truncated", "unreadable_folders", "unconfirmed_folders"):
            del drv["stats"][k]
        self.assertTrue(watch(articles_env([story("gv", "2027-01")]), drv)["drive_complete"])


# =========================================================================== where to save it
class WhereToSave(unittest.TestCase):
    def test_a_year_with_a_cover_and_a_new_year(self):
        drv = drive_env([cover("gv", "2026-10"), cover("gv", "2026-12")])
        arts = articles_env([story("gv", "2026-11"), story("gv", "2027-01")])
        r = rows(watch(arts, drv))
        nov, jan = r["gv:2026-11"], r["gv:2027-01"]
        self.assertEqual((nov["file"], nov["folder"], nov["folder_url"], nov["year_folder"]),
                         ("GV_2026-11_November.jpg", f"{PANEL_NAME}/photos/AAGrapevine_covers/2026", FOLDER + "GV-2026",
                          True))
        # no cover in 2027 yet: the person makes the "2027" folder inside the covers folder (its link)
        self.assertEqual((jan["file"], jan["folder"], jan["folder_url"], jan["year_folder"]),
                         ("GV_2027-01_January.jpg", f"{PANEL_NAME}/photos/AAGrapevine_covers/2027", FOLDER + "GV-COVERS",
                          False))

    def test_the_year_folder_is_the_folders_never_the_names(self):
        # "GV_2025-12_December.jpg" filed in the 2026 folder (drive.cover_of: the name's year wins): 2025 has no folder
        drv = drive_env([cover("gv", "2025-12", year_folder="2026"), cover("gv", "2026-12")])
        r = rows(watch(articles_env([story("gv", "2025-12")]), drv))
        self.assertEqual((r["gv:2025-12"]["drive"], r["gv:2025-12"]["year_folder"], r["gv:2025-12"]["folder_url"]),
                         ("found", False, FOLDER + "GV-COVERS"))

    def test_an_unknown_panel_and_covers_outside_a_covers_folder(self):
        # the panel's Drive name not in stats: the path below the panel only
        drv = drive_env([cover("gv", "2026-12", panel=79)])
        self.assertEqual(rows(watch(articles_env([story("gv", "2027-01")]), drv))["gv:2027-01"]["folder"],
                         "photos/AAGrapevine_covers/2027")
        # every cover of the magazine outside a covers folder (drive.cover_of rule b): the owner's covers folder by
        # name, with no link
        drv = drive_env([cover("lv", "2026-11", path=["photos", "Fall Assembly 2026"])])
        jan = rows(watch(articles_env([story("lv", "2027-01")]), drv))["lv:2027-01"]
        self.assertEqual((jan["folder"], jan["folder_url"], jan["year_folder"]),
                         (f"{PANEL_NAME}/photos/AALavina_covers/2027", "", False))

    def test_the_newest_covers_folder_is_the_home(self):
        # an older cover in a differently named covers folder: the newest cover's folder wins
        old = cover("gv", "2019-05", path=["photos", "Old covers", "2019"], chain=["ROOT", "P77", "PHOTOS", "OLD", "OLD-2019"])
        drv = drive_env([old, cover("gv", "2026-12")])
        jan = rows(watch(articles_env([story("gv", "2027-01")]), drv))["gv:2027-01"]
        self.assertEqual((jan["folder"], jan["folder_url"]),
                         (f"{PANEL_NAME}/photos/AAGrapevine_covers/2027", FOLDER + "GV-COVERS"))

    def test_a_shared_covers_folder_with_a_folder_per_magazine(self):
        # (review of round 49) "photos/Covers/Grapevine/2026" — drive.cover_of reads that layout too: the magazine's
        # own folder below the shared covers folder is its home, and its year folders are found
        gv = cover("gv", "2026-12", path=["photos", "Covers", "Grapevine", "2026"],
                   chain=["ROOT", "P77", "PHOTOS", "COVERS", "C-GV", "C-GV-2026"])
        lv = cover("lv", "2026-11", path=["photos", "Covers", "La Viña", "2026"],
                   chain=["ROOT", "P77", "PHOTOS", "COVERS", "C-LV", "C-LV-2026"])
        out = rows(watch(articles_env([story("gv", "2026-11"), story("gv", "2027-01"), story("lv", "2026-11")]),
                         drive_env([gv, lv])))
        self.assertEqual((out["gv:2026-11"]["folder"], out["gv:2026-11"]["folder_url"], out["gv:2026-11"]["year_folder"]),
                         (f"{PANEL_NAME}/photos/Covers/Grapevine/2026", FOLDER + "C-GV-2026", True))
        self.assertEqual((out["gv:2027-01"]["folder"], out["gv:2027-01"]["folder_url"], out["gv:2027-01"]["year_folder"]),
                         (f"{PANEL_NAME}/photos/Covers/Grapevine/2027", FOLDER + "C-GV", False))
        self.assertEqual(out["lv:2026-11"]["drive"], "found")

    def test_year_folders_belong_to_the_newest_covers_folder(self):
        # (review of round 49) two panels with their own "AAGrapevine_covers/2026": the link must open the folder
        # the text names (the newest cover's), never the other panel's year folder of the same name
        p77 = cover("gv", "2026-12")
        p76 = cover("gv", "2026-05", panel=76, chain=["ROOT", "P76", "PHOTOS-76", "GV-COVERS-76", "GV-2026-76"])
        for items in ([p77, p76], [p76, p77]):
            with self.subTest(order=[i["extra"]["panel"] for i in items]):
                nov = rows(watch(articles_env([story("gv", "2026-11")]), drive_env(items)))["gv:2026-11"]
                self.assertEqual((nov["folder"], nov["folder_url"]),
                                 (f"{PANEL_NAME}/photos/AAGrapevine_covers/2026", FOLDER + "GV-2026"))

    def test_the_publishers_picture_and_the_letter(self):
        src = "https://www.aagrapevine.org/sites/default/files/2026-12/GV%20JANUARY%2027.jpg"
        arts = articles_env([story("gv", "2027-01", seen="2026-12-07T20:57:39Z"),
                             letter("gv", "2027-01", "2026-12-08T19:43:29Z")],
                            {"gv:2027-01": archive_entry("gv", "2027-01", cover_src=src, cover_size=[2000, 2857])})
        jan = rows(watch(arts, drive_env([cover("gv", "2026-12")])))["gv:2027-01"]
        self.assertEqual((jan["picture"], jan["picture_size"]), (src, [2000, 2857]))
        self.assertEqual((jan["letter"], jan["online"], jan["letter_seen"]),
                         ("https://www.aagrapevine.org/magazine/2027-01/letter-editor", "2026-12-07T20:57:39Z",
                          "2026-12-08T19:43:29Z"))
        # a size the page did not declare, or not a picture's address: left out
        for entry, want in ((archive_entry("gv", "2027-01", cover_src=src), (src, None)),
                            (archive_entry("gv", "2027-01", cover_src=src, cover_size=[0, 10]), (src, None)),
                            (archive_entry("gv", "2027-01", cover_src=src, cover_size="2000x2857"), (src, None)),
                            (archive_entry("gv", "2027-01", cover_src="/assets/x.webp", cover_size=[2, 3]), ("", [2, 3])),
                            (archive_entry("gv", "2027-01"), ("", None))):
            with self.subTest(entry=entry):
                arts["issues"] = {"gv:2027-01": entry}
                jan = rows(watch(arts, drive_env([cover("gv", "2026-12")])))["gv:2027-01"]
                self.assertEqual((jan["picture"], jan["picture_size"]), want)


# =========================================================================== the site's own cover
class SiteGap(unittest.TestCase):
    def out(self, items, issues=None, attempted=ago(0.5)) -> dict:
        return rows(watch(articles_env(items, issues, attempted=attempted), drive_env([cover("gv", "2026-12")])))

    @staticmethod
    def asked(at: str, key: str = "2027-01") -> dict:
        """The issue's entry after the articles update asked its letter at `at` (articles.py stamps cover_checked)."""
        return {f"gv:{key}": archive_entry("gv", key, cover_tries=1, cover_checked=at)}

    def test_the_newest_issue_whose_letter_gave_no_cover(self):
        r = self.out([letter("gv", "2026-12", ago(24 * 30)), story("gv", "2027-01", seen=ago(24 * 6)),
                      letter("gv", "2027-01", ago(49))], self.asked(ago(0.5)))
        self.assertEqual((r["gv:2027-01"]["site_gap"], r["gv:2027-01"]["site_reason"]), (True, "no-portrait"))
        self.assertEqual((r["gv:2026-12"]["site_gap"], r["gv:2026-12"]["site_reason"]), (False, ""),
                         "only the newest issue — /read/ shows that one")

    def test_only_a_letter_asked_after_the_grace(self):
        items = [letter("gv", "2027-01", ago(47))]
        self.assertFalse(self.out(items, self.asked(ago(0.5)))["gv:2027-01"]["site_gap"], "the letter is not 48 h old")
        items = [letter("gv", "2027-01", ago(50))]
        # asked before the grace was over (the publisher may add the cover later): not yet
        self.assertFalse(self.out(items, self.asked(ago(3)))["gv:2027-01"]["site_gap"])
        self.assertTrue(self.out(items, self.asked(ago(1)))["gv:2027-01"]["site_gap"])
        # tried seven times, the last after the grace: still a gap (articles.py keeps the last cover_checked)
        tired = {"gv:2027-01": archive_entry("gv", "2027-01", cover_tries=7, cover_checked=ago(1))}
        self.assertTrue(self.out(items, tired)["gv:2027-01"]["site_gap"])

    def test_a_letter_never_asked_is_no_gap(self):
        # (review of round 49) the shape of December 13, 2026, the day round 49 went live: the old code had made no
        # entry for January 2027, so its letter was never read — the first run after the push must not say "could
        # not read the cover"; nor does an entry whose letter was not asked yet
        items = [story("gv", "2027-01", seen="2026-12-07T20:57:39Z"), letter("gv", "2027-01", "2026-12-08T19:43:29Z")]
        r = self.out(items, attempted="2026-12-12T23:17:14Z")["gv:2027-01"]
        self.assertEqual((r["site_cover"], r["site_gap"], r["site_reason"]), (False, False, ""))
        r = self.out(items, {"gv:2027-01": archive_entry("gv", "2027-01")})["gv:2027-01"]
        self.assertFalse(r["site_gap"])

    def test_no_letter_found(self):
        hub = {"gv:2026-12": hub_entry("gv", "2026-12")}
        self.assertFalse(self.out([story("gv", "2026-12", seen=ago(71))], hub)["gv:2026-12"]["site_gap"])
        r = self.out([story("gv", "2026-12", seen=ago(73))], hub)["gv:2026-12"]
        self.assertEqual((r["site_gap"], r["site_reason"]), (True, "no-letter"))
        # the update has not run since the grace was over
        self.assertFalse(self.out([story("gv", "2026-12", seen=ago(73))], hub, attempted=ago(2))["gv:2026-12"]["site_gap"])
        # no entry: no letter is ever read for it — nothing to judge by
        self.assertFalse(self.out([story("gv", "2026-12", seen=ago(73))])["gv:2026-12"]["site_gap"])

    def test_no_letter_yet_for_an_issue_whose_month_is_ahead(self):
        # (review of round 49) a future issue's stories can come weeks before its letter: no "renamed letter" alarm
        # before its month begins
        r = self.out([story("gv", "2027-02", seen=ago(24 * 10))],
                     {"gv:2027-02": archive_entry("gv", "2027-02")})["gv:2027-02"]
        self.assertEqual((r["site_gap"], r["site_reason"]), (False, ""))

    def test_a_cover_on_the_site_is_no_gap(self):
        r = self.out([letter("gv", "2027-01", ago(24 * 5))],
                     {"gv:2027-01": archive_entry("gv", "2027-01", cover="/assets/cache/articles/a.webp")})["gv:2027-01"]
        self.assertEqual((r["site_cover"], r["site_gap"], r["site_reason"]), (True, False, ""))

    def test_the_newest_counts_the_issue_entries_too(self):
        # an issue entry newer than every story is the newest (eleventy/latest-issue.js): the older issue is no gap
        r = self.out([letter("gv", "2026-12", ago(24 * 30))], {"gv:2027-01": archive_entry("gv", "2027-01")})
        self.assertFalse(r["gv:2026-12"]["site_gap"])
        self.assertFalse(r["gv:2027-01"]["site_gap"], "no story, no letter: nothing to judge by")


# =========================================================================== odd data
class OddData(unittest.TestCase):
    def test_empty_and_malformed_envelopes_never_raise(self):
        good = drive_env([cover("gv", "2026-12")])
        for arts, drv in ((None, None), ({}, {}), ([], good), (articles_env([]), None), ({}, good),
                          ({"items": "x", "issues": 5}, good), ({"items": [1, None, "x"], "issues": [1, {"key": 3}]}, good)):
            with self.subTest(arts=arts, drv=drv):
                CW.watch(arts, drv, NOW, TODAY)
        self.assertIsNone(CW.watch(None, good, NOW, TODAY))
        self.assertEqual(CW.watch({}, good, NOW, TODAY)["issues"], [])
        odd_items = [
            {"id": "a", "kind": "article", "extra": "not a mapping"},
            {"id": "b", "kind": "article", "extra": {"publication": ["gv"], "issue_key": {"x": 1}}},
            {"id": "c", "kind": "article", "first_seen": "yesterday", "url": 5, "title": None,
             "extra": {"publication": "gv", "issue_key": "2027-01"}},
            {"id": "d", "kind": "article", "url": "http://[bad", "extra": {"publication": "lv", "issue_key": "2027-13"}},
        ]
        odd_drive = [
            {"id": "e", "status": "ok", "extra": {"cover": "x"}},
            {"id": "f", "status": "ok", "extra": {"cover": {"pub": "gv", "key": "2026-12"}, "path": None,
                                                  "folder_chain": None, "panel": [77]}},
            {"id": "g", "extra": {"cover": {"pub": "lv", "key": "2026-11"}, "path": ["photos", "AALavina_covers", "2026"],
                                  "folder_chain": ["only-one"], "panel": {"x": 1}}},
            "not an item",
        ]
        drv = {"ok": True, "attempted": 12, "stats": {"panel_folders": [{"panel": [1]}, "x"], "covers_unrecognized": "2"},
               "items": odd_drive}
        out = CW.watch({"items": odd_items, "issues": {"gv:2027-01": "x", "lv:2027-01": {"cover_src": 5}},
                        "attempted": "?"}, drv, "2026-12-13T22:00:00Z", "2026-12-13")
        self.assertEqual([r["id"] for r in out["issues"]], ["gv:2027-01", "lv:2027-01"])
        self.assertEqual((out["drive_attempted"], out["articles_attempted"], out["unrecognized"]), (None, None, 0))
        lv = rows(out)["lv:2027-01"]
        self.assertEqual((lv["folder"], lv["folder_url"], lv["year_folder"]), ("photos/AALavina_covers/2027", "", False))


# =========================================================================== build_data
class BuildData(unittest.TestCase):
    """data/raw of its own for each test (Ctx.load_raw reads build_data.RAW_DIR)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gv-covers-"))
        self.raw = self.tmp / "raw"
        self.raw.mkdir()
        for p in (mock.patch.object(common, "RAW_DIR", self.raw), mock.patch.object(B, "RAW_DIR", self.raw)):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def write(self, name: str, env: dict | str) -> None:
        (self.raw / f"{name}.json").write_text(env if isinstance(env, str) else json.dumps(env), encoding="utf-8")

    def ctx(self, previous: dict | None = None) -> B.Ctx:
        c = B.Ctx(offline=True)
        c.load_raw(previous)
        c.now, c.today_local = NOW, TODAY
        c.now_ts = NOW.timestamp()
        return c

    def sources(self, articles_ok: bool = True) -> None:
        arts = articles_env([story("gv", "2026-12", "dec", seen="2026-11-14T14:19:30Z"),
                             story("gv", "2027-01", "jan", seen="2026-12-07T20:57:39Z"),
                             letter("gv", "2027-01", "2026-12-08T19:43:29Z")],
                            {"gv:2026-12": hub_entry("gv", "2026-12", cover="/assets/cache/articles/d.webp"),
                             "gv:2027-01": archive_entry("gv", "2027-01")}, ok=articles_ok)
        arts["first_harvest"] = "2026-09-23T16:34:47Z"
        self.write("articles", arts)
        self.write("drive", drive_env([cover("gv", "2026-12")]))

    def test_an_archive_only_issue_is_not_a_hub_issue(self):
        self.sources()
        c = self.ctx()
        self.assertEqual(c.hub_issues, {"gv:2026-12"})
        dec = B.prep(story("gv", "2026-12", "dec", seen="2026-11-14T14:19:30Z"))
        dec["date"] = "2026-12-01"
        jan = B.prep(story("gv", "2027-01", "jan", seen="2026-12-07T20:57:39Z"))
        jan["date"] = "2027-01-01"
        self.assertFalse(c.back_catalog(dec))
        self.assertTrue(c.back_catalog(jan))
        self.assertFalse(c.is_new(jan, "articles"))
        self.assertEqual([it["id"] for _, it in B.plan_whatsnew(c, {"articles": [dec, jan]})], ["gv:2026-12:dec"])
        # the same entry counted as a hub's (before round 49): January's stories would have been news on December 7
        c.hub_issues.add("gv:2027-01")
        self.assertIn("gv:2027-01:jan", [it["id"] for _, it in B.plan_whatsnew(c, {"articles": [dec, jan]})])

    def test_covers_watch_on_readable_raw_files(self):
        self.sources(articles_ok=False)      # a failed articles update (La Viña's archive) hides no Grapevine cover
        out = B.covers_watch(self.ctx())
        jan = rows(out)["gv:2027-01"]
        # (its archive entry's letter was not asked yet: no site gap — test_a_letter_never_asked_is_no_gap)
        self.assertEqual((jan["drive"], jan["ready"], jan["site_gap"], jan["site_reason"]),
                         ("missing", True, False, ""))

    def test_null_when_a_raw_file_is_missing_or_unreadable(self):
        self.sources()
        (self.raw / "drive.json").unlink()                  # never ran (no earlier build had its items)
        self.assertIsNone(B.covers_watch(self.ctx()))
        # missing while the last build had its items
        self.assertIsNone(B.covers_watch(self.ctx({"sources": [{"source": "drive", "count": 1200}]})))
        self.write("drive", "{broken")                      # unreadable
        self.assertIsNone(B.covers_watch(self.ctx()))
        self.sources()
        self.write("articles", "{broken")
        self.assertIsNone(B.covers_watch(self.ctx()))
        (self.raw / "articles.json").unlink()
        self.assertIsNone(B.covers_watch(self.ctx()))
        # a Ctx that read nothing (the tests that build status.json from a bare Ctx)
        self.assertIsNone(B.covers_watch(B.Ctx(offline=True)))

    def test_status_json_carries_it_and_survives_a_watch_that_raises(self):
        self.sources()
        c = self.ctx()
        status = B.build_status(c, None, B.I18n(None), {}, False, 0.0)
        self.assertEqual([r["id"] for r in status["covers_watch"]["issues"]], ["gv:2027-01", "gv:2026-12"])
        with mock.patch.object(B.COVERS, "watch", side_effect=RuntimeError("boom")), \
                self.assertLogs("build_data", level="WARNING") as logs:
            status = B.build_status(c, None, B.I18n(None), {}, False, 0.0)
        self.assertIsNone(status["covers_watch"])
        self.assertIn("covers_watch could not be built (RuntimeError: boom)", "\n".join(logs.output))
        self.assertIsNone(B.build_status(B.Ctx(offline=True), None, B.I18n(None), {}, False, 0.0)["covers_watch"])


if __name__ == "__main__":
    unittest.main()
