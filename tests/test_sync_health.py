"""Website update's run summary ("Write run summary", .github/workflows/update.yml, sync job) — what a source that
loses items, the document search's main pages and the translation set-up look like there, run on stand-in
data/site/status.json and data/raw/pdfs.json files:

  * SyncHealth          — per source, what THIS run added and removed (status.json sources[].changes — common.save_raw,
                          copied by build_data) and the items the mass-drop guard holds back (sources[].held), only
                          rows with something to say; a source this run did not read shows no counts (its row is the
                          last run's), while a hold still shows. A held drop is a warning on the run page.
  * HubPages            — the document search's hub / kit pages that did not load (data/raw/pdfs.json
                          `hub_problems`), only from a search THIS run made that ended normally (a crashed one keeps
                          the last run's list); then the same line is not repeated under "Notes".
  * Notes               — the bulletin's and the events' own warnings are not repeated under "Notes" (they are
                          listed as "… files to fix"), like the writers archive's.
  * TranslationProblems — a translation model that could not be installed (download, checksum) or an unreadable
                          cache: a heading and advice of their own, not "Settings problems … fix the file".
  * BuildProblems       — items build_data left out ("Items left out"), a site file whose builder failed (its
                          source's row), a time zone that is not one (a Settings problem).
  * CoverWatch          — (round 49) status.json covers_watch → `health` covers only from a status.json THIS run
                          rebuilt (generated not older than STARTED), "checked" only when this run read Drive in full
                          (drive_complete, drive_attempted not older than STARTED).

    python -m unittest tests.test_sync_health -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml
from workflow_steps import step_code  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows"
NOW = datetime.now(timezone.utc).replace(microsecond=0)
STARTED = NOW - timedelta(minutes=30)          # this run started to sync half an hour ago


def iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def src(name: str, label: str, ran: bool = True, changes: dict | None = None, held: dict | None = None,
        ok: bool = True, warnings: list | None = None, **extra) -> dict:
    """A status.json sources[] row; `ran`: this run read it (attempted after STARTED), else yesterday."""
    at = iso(NOW - timedelta(minutes=5) if ran else NOW - timedelta(days=1))
    return {"source": name, "label": label, "ok": ok, "updated": at, "attempted": at, "count": 50, "new_7d": 0,
            "error": None if ok else "boom", "stats": {"warnings": warnings} if warnings else {},
            "changes": changes, "held": held, **extra}


class RunSummary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        wf = yaml.safe_load((WF / "update.yml").read_text(encoding="utf-8"))
        step = next(s for s in wf["jobs"]["sync"]["steps"] if s.get("name") == "Write run summary")
        cls.code = step_code(step["run"])

    def summary(self, status: dict, pdfs: dict | None = None, started: datetime | None = STARTED) -> tuple[str, str]:
        """Runs the step's script on this status.json (and data/raw/pdfs.json) → (the summary, what it printed)."""
        tmp = Path(tempfile.mkdtemp(prefix="gv-health-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "data" / "site").mkdir(parents=True)
        (tmp / "data" / "raw").mkdir(parents=True)
        (tmp / "data" / "site" / "status.json").write_text(json.dumps({"fixture": False, **status}), encoding="utf-8")
        if pdfs is not None:
            (tmp / "data" / "raw" / "pdfs.json").write_text(json.dumps(pdfs), encoding="utf-8")
        (tmp / "script.py").write_text(self.code, encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k not in ("ALSO", "ALSO_WHY", "DAILY_MINUTES", "STARTED")}
        env.update(GITHUB_STEP_SUMMARY=str(tmp / "summary.md"), GITHUB_OUTPUT=str(tmp / "out.txt"),
                   PYTHONIOENCODING="utf-8", PYTHONPATH=str(ROOT), DAILY_MINUTES="40")
        if started:
            env["STARTED"] = iso(started)
        r = subprocess.run([sys.executable, str(tmp / "script.py")], cwd=tmp, env=env, capture_output=True, text=True,
                           encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        # the `health` it hands the report job
        self.health = json.loads((tmp / "out.txt").read_text(encoding="utf-8").split("health=", 1)[1])
        return (tmp / "summary.md").read_text(encoding="utf-8"), r.stdout


class SyncHealth(RunSummary):
    def test_what_each_source_added_and_removed_in_this_run(self):
        status = {"sources": [
            src("youtube", "YouTube videos", changes={"added": 3, "removed": 1, "held": 0}),
            src("podcasts", "Podcasts", changes={"added": 0, "removed": 0, "held": 0}),           # nothing to say
            src("articles", "Magazine stories", ran=False, changes={"added": 9, "removed": 2, "held": 0}),  # last run's
            src("shop", "Store", changes=None)]}
        summary, log = self.summary(status)
        self.assertIn("**Sync health** (what each source added and removed in this run", summary)
        health = summary.split("**Sync health**", 1)[1]
        self.assertIn("| Source | Added | Removed | Held back |\n|---|---:|---:|---|\n| YouTube videos | 3 | 1 |  |\n", health)
        for quiet in ("| Podcasts |", "| Magazine stories |", "| Store |"):
            self.assertNotIn(quiet, health)
        self.assertNotIn("::warning", log)
        # nothing changed anywhere: no section at all
        summary, _log = self.summary({"sources": [src("podcasts", "Podcasts", changes={"added": 0, "removed": 0, "held": 0})]})
        self.assertNotIn("Sync health", summary)
        # without the run's start time (the plan step did not run) no count can be called this run's
        summary, _log = self.summary(status, started=None)
        self.assertNotIn("Sync health", summary)

    def test_items_held_back_after_a_sudden_drop(self):
        since = iso(NOW - timedelta(minutes=4))
        held = {"since": since, "kept": 40, "previous": 100, "found": 60, "drop": True,
                "examples": ["Sobriety at work", "  A new   way  ", "Third | story", "Fourth"]}
        status = {"sources": [
            src("articles", "Magazine stories", changes={"added": 2, "removed": 0, "held": 40}, held=held),
            # Drive kept a folder's files itself (it looked empty): kept, removed only when a run 12 hours on confirms
            src("drive", "Google Drive", changes={"added": 0, "removed": 0, "held": 3},
                held={"since": since, "kept": 3, "previous": 35, "found": 32, "drop": False, "examples": ["Flyer"]}),
            # a hold from the last run of a source this run did not read: still there, no counts
            src("pdfs", "Documents", ran=False, changes={"added": 1, "removed": 0, "held": 7},
                held={"since": iso(NOW - timedelta(days=1)), "kept": 7, "previous": 140, "found": 133, "drop": True}),
            src("shop", "Book of the Month, prices & specialty items", changes={"added": 0, "removed": 0, "held": 30},
                held={"since": since, "kept": 30, "previous": 62, "found": 32, "drop": True})]}
        summary, log = self.summary(status)
        when = (NOW - timedelta(minutes=4)).strftime("%Y-%m-%d %H:%M")
        self.assertIn(f"| Magazine stories | 2 | 0 | **40 held back** since {when} UTC (found 60 of 100): they stay on "
                      "the site until a run at least 12 hours later finds the same — e.g. “Sobriety at work”; “A new way”; “Third / story” |",
                      summary)
        self.assertIn(f"| Google Drive | 0 | 0 | **3 kept** since {when} UTC (found 32 of 35): removed only when a run at "
                      "least 12 hours later confirms they are gone — e.g. “Flyer” |", summary)
        self.assertRegex(summary, r"\| Documents \| — \| — \| \*\*7 held back\*\* since [\d-]+ [\d:]+ UTC \(found 133 of 140\)")
        # a warning on the run page, its title escaped (GitHub cuts a title at a comma)
        self.assertIn("::warning title=Magazine stories%3A items held back::40 of 100 item(s) kept on the site although "
                      "this run did not find them", log)
        self.assertIn("::warning title=Documents%3A items held back::7 of 140 item(s) kept on the site although its last "
                      "run did not find them", log)
        self.assertIn("::warning title=Book of the Month%2C prices & specialty items%3A items held back::30 of 62", log)
        self.assertIn("| Book of the Month, prices & specialty items | 0 | 0 | **30 held back**", summary)

    def test_a_removal_the_next_run_confirmed(self):
        status = {"sources": [src("articles", "Magazine stories", changes={
            "added": 0, "removed": 40, "held": 0, "confirmed": iso(NOW - timedelta(days=1))})]}
        summary, log = self.summary(status)
        self.assertRegex(summary, r"\| Magazine stories \| 0 \| 40 \| removal confirmed \(held back since [\d-]+ [\d:]+ UTC\) \|")
        self.assertNotIn("::warning", log)


class HubPages(RunSummary):
    HUBS = [{"url": "https://www.aagrapevine.org/gvr-resources", "status": 404, "since": iso(NOW - timedelta(hours=26))},
            {"url": "https://www.aalavina.org/recursos", "status": "no-response", "since": iso(NOW - timedelta(minutes=9))}]
    NOTE = "2 main page(s) of the magazine sites did not load: aagrapevine.org/gvr-resources (404 since …) — checked again every day"

    def status(self, ok: bool = True, ran: bool = True) -> dict:
        return {"sources": [src("pdfs", "Documents", ok=ok, ran=ran, warnings=[
            self.NOTE, "robots.txt of www.aalavina.org did not answer properly (no answer): its pages were left for the next run"])]}

    def pdfs(self, attempted: datetime, ok: bool = True) -> dict:
        return {"source": "pdfs", "ok": ok, "attempted": iso(attempted), "updated": iso(attempted), "items": [],
                "hub_problems": self.HUBS}

    def test_this_runs_search(self):
        summary, log = self.summary(self.status(), self.pdfs(NOW - timedelta(minutes=3)))
        since = (NOW - timedelta(hours=26)).strftime("%Y-%m-%d %H:%M")
        self.assertIn("**Main pages of the magazine sites that did not load** (this run's document search; the documents "
                      "they list stay on the site, and each page is tried again every day):\n"
                      f"- aagrapevine.org/gvr-resources — 404 since {since} UTC\n- aalavina.org/recursos — no-response since",
                      summary)
        self.assertIn("::warning title=Document search::2 main page(s) of the magazine sites did not load", log)
        # the same line is not repeated in the notes; the search's other note is
        self.assertNotIn("main page(s) of the magazine sites did not load: aagrapevine.org", summary)
        self.assertIn("- Documents: robots.txt of www.aalavina.org did not answer properly", summary)

    def test_a_search_that_found_the_same_pages_again(self):
        # this run's search found the same pages failing as the last one: data/raw/pdfs.json was not written again
        # (common.save_raw: only its times would change), so its `attempted` is the last search's — status.json's
        # pdfs row has this run's (build_data, common.RUN_STAMPS), and the list is shown
        summary, log = self.summary(self.status(), self.pdfs(NOW - timedelta(hours=20)))
        self.assertIn("**Main pages of the magazine sites that did not load**", summary)
        self.assertIn("title=Document search::2 main page(s)", log)

    def test_never_an_older_list(self):
        # a search an earlier run made (this one did not search: status.json's pdfs row says so too), a crashed search
        # (it keeps the last run's list), no start time: no list — the search's own note stays in the notes
        for what, status, pdfs, started in (
                ("an earlier run's", self.status(ran=False), self.pdfs(NOW - timedelta(hours=20)), STARTED),
                ("a crashed search", self.status(ok=True), self.pdfs(NOW - timedelta(minutes=3), ok=False), STARTED),
                ("no start time", self.status(), self.pdfs(NOW - timedelta(minutes=3)), None),
                ("no file", self.status(), None, STARTED)):
            with self.subTest(what):
                summary, log = self.summary(status, pdfs, started)
                self.assertNotIn("Main pages of the magazine sites", summary)
                self.assertNotIn("title=Document search", log)
                self.assertIn("- Documents: " + self.NOTE, summary)


class Notes(RunSummary):
    def test_the_bulletin_and_event_files_are_not_repeated(self):
        bad = "bulletin/p1.md: the publish date 'soon' is not a date (use YYYY-MM-DD)"
        bad_ev = "events/2027-03-14-a.md: it has no start date (add a line 'start: 2027-03-14')"
        status = {"sources": [
            {**src("announcements", "Bulletin (content/bulletin)"), "stats": {"errors": [bad], "warnings": [bad]}},
            {**src("manual_events", "Events (content/events)"), "stats": {"errors": [bad_ev], "warnings": [bad_ev]}},
            src("meetings", "Meeting lists", warnings=["Fort Worth Central Office: feed answered HTTP 503"])]}
        summary, _log = self.summary(status)
        self.assertEqual(summary.count(bad), 1, "under Bulletin files to fix only")
        self.assertEqual(summary.count(bad_ev), 1, "under Event files to fix only")
        self.assertIn("**Bulletin files to fix**", summary)
        self.assertIn("**Notes** (these sources still updated; only look into a note that repeats for a week):\n"
                      "- Meeting lists: Fort Worth Central Office: feed answered HTTP 503", summary)


class TranslationProblems(RunSummary):
    MODEL = ("translation model en_es could not be installed — ModelMismatch: the downloaded package's sha256 "
             "0123456789abcdef… is not the pinned d698d0ef87ad70d5… (MODEL_SHA256 in scripts/sync/translate.py) — not "
             "installed; this direction is not translated until the package is checked and its checksum updated")
    NET = "translation model es_en could not be installed — ConnectionError: argos-net.com did not answer"
    GLOSSARY = ("data/translations/glossary.yml could not be read (YAMLError: bad indent) — new texts stay untranslated "
                "until it is fixed")

    def status(self, file_errors: bool) -> dict:
        tr = [self.MODEL, self.NET]
        return {"sources": [], "translations": {"cached": 3800, "translated_this_run": 0, "pending": 0, "problems": tr},
                "problems": {"translations": " / ".join([*([self.GLOSSARY] if file_errors else []), *tr])}}

    def test_a_model_that_could_not_be_installed_is_no_settings_problem(self):
        summary, log = self.summary(self.status(file_errors=False))
        self.assertNotIn("Settings problems", summary)
        self.assertNotIn("title=Settings problem", log)
        self.assertIn("**Translation problems** (the rest of the site still updated; new titles may stay in their "
                      "original language meanwhile — a model download that failed is simply tried again by the next run, "
                      "a checksum that does not match needs a person to check the new package first):\n"
                      f"- {self.MODEL}\n- {self.NET}\n", summary)
        self.assertIn(f"::warning title=Translation problem::{self.MODEL}", log)
        self.assertIn(f"::warning title=Translation problem::{self.NET}", log)

    def test_next_to_a_glossary_typo(self):
        summary, log = self.summary(self.status(file_errors=True))
        self.assertIn("**Settings problems** (the rest of the site still updated — fix the file and save it again):\n"
                      f"- {self.GLOSSARY}\n", summary, "the typo alone")
        self.assertIn(f"::warning title=Settings problem (translations)::{self.GLOSSARY}\n", log)
        settings = summary.split("**Settings problems**", 1)[1].split("\n\n", 1)[0]
        self.assertNotIn("translation model", settings)
        self.assertIn(f"- {self.MODEL}\n", summary.split("**Translation problems**", 1)[1])
        # an unreadable cache, moved aside: its own line says how to restore it
        cache = ("data/translations/cache.json could not be read (JSONDecodeError: x); it was saved as "
                 "cache.json.bad-20261006T120000Z and the translations are being redone — restore the file from the "
                 "git history to keep them")
        summary, _log = self.summary({"sources": [], "translations": {"problems": [cache]},
                                      "problems": {"translations": cache}})
        self.assertNotIn("Settings problems", summary)
        self.assertIn(f"**Translation problems**", summary)
        self.assertIn(f"- {cache}\n", summary)



class BuildProblems(RunSummary):
    """Round 39 (reviews N2-3, N2-8): what build_data could not make — an item it left out (status.json problems.items),
    a site file whose builder failed (the source's row is failed: PROBLEM and a warning), a time zone that is not one
    (a Settings problem)."""

    def test_items_left_out_and_a_site_file_that_could_not_be_built(self):
        left = ("data/raw/drive.json: 1 item(s) left out — their details (extra) are not a mapping: drive:odd / event "
                "ev:manual:x (content/events/x.md) left out — ValueError: cannot read this place")
        kept = "data/site/meetings.json could not be built (RuntimeError: boom) — the last build's is kept"
        tz = "config/site.yml site.timezone: “Mars/Base” is not a time zone like \"America/Chicago\" — Central time is used"
        status = {"sources": [{**src("meetings", "Meeting lists"), "ok": False, "error": kept}],
                  "problems": {"items": left, "site_files": kept, "timezone": tz}}
        summary, log = self.summary(status)
        self.assertIn("**Items left out** (the rest of the site still updated — the data or the code needs a look):\n"
                      "- data/raw/drive.json: 1 item(s) left out — their details (extra) are not a mapping: drive:odd\n"
                      "- event ev:manual:x (content/events/x.md) left out — ValueError: cannot read this place", summary)
        self.assertIn(f"::warning title=Items left out::{left}", log)
        self.assertIn(f"| Meeting lists | **PROBLEM** |", summary)
        self.assertIn(f"::warning title=Meeting lists::{kept} (previous items kept)", log)
        self.assertEqual(summary.count("could not be built"), 1, "the site file once, on its source's row")
        self.assertIn(f"- {tz}", summary.split("**Settings problems**", 1)[1])
        self.assertIn("::warning title=Settings problem (timezone)::", log)
        summary, log = self.summary({"sources": [], "problems": {}})
        self.assertNotIn("Items left out", summary + log)


class CoverWatch(RunSummary):
    """Round 49: the cover check reaches the issue "A magazine cover is missing" only as this run saw it."""
    ROW = {"id": "gv:2027-01", "pub": "gv", "key": "2027-01", "magazine": "Grapevine", "label": "January 2027",
           "drive": "missing", "ready": True, "file": "GV_2027-01_January.jpg",
           "folder": "2027-2028_Panel77_GVLV/photos/AAGrapevine_covers/2027", "year_folder": False,
           "picture": "https://www.aagrapevine.org/sites/default/files/2026-12/GV%20JANUARY%2027.jpg",
           "site_gap": False, "site_reason": ""}

    def status(self, generated: datetime = NOW, drive_attempted: datetime | None = NOW - timedelta(minutes=20),
               complete: bool = True) -> dict:
        return {"generated": iso(generated), "sources": [], "covers_watch": {
            "drive_complete": complete, "drive_attempted": iso(drive_attempted) if drive_attempted else None,
            "articles_attempted": iso(NOW - timedelta(hours=10)), "unrecognized": 1, "issues": [self.ROW]}}

    def test_this_runs_check(self):
        summary, log = self.summary(self.status())
        self.assertEqual(self.health["covers"], {"checked": True, "unrecognized": 1, "issues": [self.ROW]})
        self.assertIn("- Grapevine — January 2027: not in the committee's Drive yet — save it as GV_2027-01_January.jpg "
                      "in 2027-2028_Panel77_GVLV/photos/AAGrapevine_covers/2027", summary)
        self.assertEqual(log.count("::notice title=Magazine cover missing::"), 1)
        # (the keys the issue about missed mornings reads are still there, after it)
        self.assertEqual(list(self.health), ["stale", "site", "days", "covers", "quote_days", "tz", "alarm", "alarm_since"])

    def test_a_drive_read_not_this_runs_or_not_complete_checks_nothing(self):
        # Drive was read by an earlier run (a sync that stopped before it), or this run's read was cut short / failed
        for what, status in (("an earlier read", self.status(drive_attempted=STARTED - timedelta(hours=5))),
                             ("no read known", self.status(drive_attempted=None)),
                             ("a partial read", self.status(complete=False))):
            with self.subTest(what):
                summary, log = self.summary(status)
                self.assertIs(self.health["covers"]["checked"], False)
                self.assertEqual(self.health["covers"]["issues"], [self.ROW], "the rows as they are")
                self.assertIn("- (Drive was not read in full by this run: the covers in Drive were not checked)", summary)
                self.assertNotIn("save it as", summary)
                self.assertNotIn("::notice title=Magazine cover missing", log)

    def test_a_status_json_this_run_did_not_build_hands_on_nothing(self):
        # the sync failed before build_data (this step runs `always()`: status.json is the last run's), or the run's
        # start is not known — no cover check at all, and no line about it
        for what, status, started in (("the last run's status.json", self.status(generated=STARTED - timedelta(hours=8)), STARTED),
                                      ("no start time", self.status(), None),
                                      ("no covers_watch", {"generated": iso(NOW), "sources": []}, STARTED),
                                      ("an odd covers_watch", {**self.status(), "covers_watch": ["x"]}, STARTED)):
            with self.subTest(what):
                summary, log = self.summary(status, started=started)
                self.assertIsNone(self.health["covers"])
                self.assertNotIn("Magazine covers", summary)
                self.assertNotIn("Magazine cover", log)


if __name__ == "__main__":
    unittest.main()
