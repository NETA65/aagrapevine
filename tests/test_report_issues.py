"""scripts/ops/report_issues.py — the issues Website update's "report" job keeps (.github/workflows/update.yml):

  * MorningVerdicts — each morning of status.json quote_days judged as /status/ judges it (freshness.js
                      quoteMorning): met (both quotes in by the goal), missed (the goal passed without both),
                      pending (the goal still ahead); the missed mornings in a row up to the newest decided one.
  * MorningIssue    — "The daily quote missed the morning goal": only while the outside morning alarm is set up
                      (config/site.yml site.morning_alarm), two missed mornings in a row (after it was switched
                      on: status.json morning_alarm_since) open it, a further one
                      edits it silently, the same mornings again change nothing, the first morning on time closes
                      it with a note.
  * MorningWiring   — the step in update.yml (after the sync's `health`, never failing the run, standard library
                      only after a credential-less sparse checkout of scripts/) and the `health` it reads.
  * CoverIssue      — (round 49) "A magazine cover is missing": a new issue's cover Drive misses on a run that read
                      Drive in full, once it has been online for a day, or a cover the website could not read itself
                      (whatever Drive did) opens it with the exact file name, the Drive folder (and the year folder to
                      create), the publisher's full-size picture and the editor's letter; a change edits it silently,
                      a new cover adds a comment, the same covers again change nothing; it closes when nothing is due
                      — after a partial Drive read only once every Drive cover it lists was found.
  * CoverWiring     — its step in update.yml and the `covers` of the `health` it reads.
"""
from __future__ import annotations

import ast
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.ops import report_issues as R  # noqa: E402

WF = ROOT / ".github" / "workflows"


def day(ymd: str, gv: str | None, lv: str | None, goal: str = "11:30") -> dict:
    """One quote_days row: the goal and the quotes as UTC clock times of that day (None = not in)."""
    at = lambda hm: f"{ymd}T{hm}:00Z" if hm else None  # noqa: E731
    return {"day": ymd, "goal_at": at(goal), "gv": at(gv), "lv": at(lv)}


def utc(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


# the week of the review (November 2026, CST = UTC−6: the 5:30 AM goal is 11:30 UTC) — Nov 24 and 25 late
WEEK = {"goal": "05:30", "days": [
    day("2026-11-25", "14:06", "14:07"),
    day("2026-11-24", "15:22", "15:22"),
    day("2026-11-23", "10:57", "10:57"),
    day("2026-11-22", "09:57", "09:57"),
]}
NOW = utc("2026-11-26T02:46:00Z")       # the evening refresh of Nov 25 (Central)


class FakeGh:
    """A stand-in `gh`: the open issues it lists; every call kept."""

    def __init__(self, issues: list[dict] | None = None):
        self.issues = issues or []
        self.calls: list[tuple[str, ...]] = []

    def __call__(self, *args: str) -> str:
        self.calls.append(args)
        if args[:2] == ("issue", "list"):
            return json.dumps(self.issues)
        return ""

    def made(self, what: str) -> list[tuple[str, ...]]:
        return [c for c in self.calls if c[:2] == ("issue", what)]

    @staticmethod
    def arg(call: tuple[str, ...], flag: str) -> str:
        return call[call.index(flag) + 1]


class MorningVerdicts(unittest.TestCase):
    def test_the_week_of_the_review(self):
        v = R.morning_verdicts(WEEK, NOW)
        self.assertEqual([(x["day"], x["state"]) for x in v],
                         [("2026-11-25", "missed"), ("2026-11-24", "missed"), ("2026-11-23", "met"), ("2026-11-22", "met")])
        streak, newest = R.missed_streak(v)
        self.assertEqual([x["day"] for x in streak], ["2026-11-25", "2026-11-24"])
        self.assertEqual(newest["day"], "2026-11-25")

    def test_the_rule_of_the_status_page(self):
        # both by the goal (the later one counts; exactly at the goal is on time) — met
        self.assertEqual(R.morning_verdicts({"days": [day("2026-11-26", "10:00", "11:30")]}, NOW)[0]["state"], "met")
        # one late, or one not in once the goal has passed — missed
        later = utc("2026-11-26T12:00:00Z")
        for gv, lv in (("10:00", "11:31"), ("10:00", None), (None, None)):
            with self.subTest(gv=gv, lv=lv):
                self.assertEqual(R.morning_verdicts({"days": [day("2026-11-26", gv, lv)]}, later)[0]["state"], "missed")
        # before the goal, not both in yet — pending, and skipped by the streak
        early = utc("2026-11-26T09:00:00Z")
        rows = {"days": [day("2026-11-26", "08:50", None), *WEEK["days"]]}
        v = R.morning_verdicts(rows, early)
        self.assertEqual(v[0]["state"], "pending")
        self.assertEqual([x["day"] for x in R.missed_streak(v)[0]], ["2026-11-25", "2026-11-24"])

    def test_odd_input_is_left_out(self):
        for bad in (None, {}, {"days": None}, {"days": "x"}, {"days": [None, {"day": "Nov 25"}, {"day": "2026-11-25"}]}):
            with self.subTest(bad=bad):
                self.assertEqual(R.morning_verdicts(bad, NOW), [])
        self.assertEqual(R.missed_streak([]), ([], None))


class MorningIssue(unittest.TestCase):
    URLS = dict(repo_url="https://github.com/o/r", run_url="https://github.com/o/r/actions/runs/1")

    def report(self, quote_days: dict, issues: list[dict] | None = None, now: datetime = NOW, alarm: bool = True,
               since: str | None = None):
        gh = FakeGh(issues)
        health = {"quote_days": quote_days, "tz": "America/Chicago", "site": "https://example.org", "alarm": alarm}
        if since is not None:
            health["alarm_since"] = since
        msg = R.report_mornings(health, gh, now, **self.URLS)
        return gh, msg

    def test_two_missed_mornings_in_a_row_open_it(self):
        gh, msg = self.report(WEEK)
        create = gh.made("create")
        self.assertEqual(len(create), 1, gh.calls)
        self.assertEqual(gh.arg(create[0], "--title"), R.MORNING_TITLE)
        body = gh.arg(create[0], "--body")
        self.assertIn("**The daily quotes were not on the website by the 5:30 AM goal on 2 mornings in a row** "
                      "(the last: Wed, Nov 25).", body)
        # the mornings, in Central time
        self.assertIn("| Wed, Nov 25 | 5:30 AM CST | 8:06 AM CST | 8:07 AM CST |", body)
        self.assertIn("| Tue, Nov 24 | 5:30 AM CST | 9:22 AM CST | 9:22 AM CST |", body)
        # what to do: the alarm first, the runs, a magazine late at the source
        self.assertIn("**Check the morning alarm** at cron-job.org (README → 10 d", body)
        self.assertIn("**401** means its GitHub key has expired", body)
        self.assertIn("(https://github.com/o/r/actions/workflows/morning.yml)", body)
        self.assertIn("[Status page](https://example.org/status/)", body)
        self.assertTrue(body.endswith("<!-- missed-mornings: 2026-11-24,2026-11-25 -->"))
        self.assertIn("Opened the issue", msg)
        self.assertEqual(gh.made("comment") + gh.made("edit") + gh.made("close"), [])

    def test_no_issue_while_no_morning_alarm_is_set_up(self):
        # config/site.yml site.morning_alarm: false — GitHub's own schedule alone can run late: never an issue
        for rows in (WEEK, {"days": [day("2026-11-26", None, None), *WEEK["days"]]}):
            gh, msg = self.report(rows, alarm=False, now=utc("2026-11-26T20:00:00Z"))
            self.assertEqual([c[:2] for c in gh.calls], [("issue", "list")])
            self.assertIn("no outside morning alarm is set up (config/site.yml site.morning_alarm: false)", msg)
        # an issue left open (the alarm was switched off since) still closes after a good morning
        issue = {"number": 9, "title": R.MORNING_TITLE, "body": "<!-- missed-mornings: 2026-11-24,2026-11-25 -->"}
        gh, _msg = self.report({"days": [day("2026-11-26", "10:31", "10:32"), *WEEK["days"]]}, [issue], alarm=False,
                               now=utc("2026-11-26T12:00:00Z"))
        self.assertEqual(len(gh.made("close")), 1)
        # HEALTH from an older sync, without `alarm`: as without the alarm
        gh = FakeGh()
        R.report_mornings({"quote_days": WEEK}, gh, NOW, **self.URLS)
        self.assertEqual(gh.made("create"), [])

    def test_mornings_before_the_alarm_was_switched_on_do_not_count(self):
        # The chair switches morning_alarm on in the afternoon of Nov 25 (status.json morning_alarm_since: the first
        # build that saw it); Nov 24 and 25 were missed before: no issue at once — those mornings blame no alarm.
        week = {"days": [day("2026-11-26", "14:03", "14:03"), *WEEK["days"]]}
        gh, msg = self.report(WEEK, since="2026-11-25T21:00:00Z")
        self.assertEqual([c[:2] for c in gh.calls], [("issue", "list")])
        self.assertIn("but none of them since the morning alarm was switched on", msg)
        self.assertIn("first seen 2026-11-25 21:00 UTC", msg)
        # the first morning with the alarm is missed too: one is not yet an issue
        gh, msg = self.report(week, since="2026-11-25T21:00:00Z", now=utc("2026-11-26T20:00:00Z"))
        self.assertEqual(gh.made("create"), [])
        self.assertIn("but only 1 of them since the morning alarm was switched on", msg)
        # the second one opens it, with only the mornings after the switch
        week2 = {"days": [day("2026-11-27", None, None), *week["days"]]}
        gh, msg = self.report(week2, since="2026-11-25T21:00:00Z", now=utc("2026-11-27T20:00:00Z"))
        create = gh.made("create")
        self.assertEqual(len(create), 1, gh.calls)
        body = gh.arg(create[0], "--body")
        self.assertIn("on 2 mornings in a row** (the last: Fri, Nov 27)", body)
        self.assertNotIn("Nov 25", body)
        self.assertTrue(body.endswith("<!-- missed-mornings: 2026-11-26,2026-11-27 -->"))
        # switched on long before: every missed morning counts, as without the date
        gh, _msg = self.report(WEEK, since="2026-11-01T21:00:00Z")
        self.assertEqual(len(gh.made("create")), 1)
        self.assertTrue(gh.arg(gh.made("create")[0], "--body").endswith("<!-- missed-mornings: 2026-11-24,2026-11-25 -->"))
        # an issue already open is kept up to date with every missed morning, and a good morning closes it
        issue = {"number": 9, "title": R.MORNING_TITLE, "body": "<!-- missed-mornings: 2026-11-26,2026-11-27 -->"}
        gh, _msg = self.report({"days": [day("2026-11-28", None, None), *week2["days"]]}, [issue],
                               since="2026-11-25T21:00:00Z", now=utc("2026-11-28T20:00:00Z"))
        self.assertEqual(len(gh.made("edit")), 1)
        self.assertTrue(gh.arg(gh.made("edit")[0], "--body").endswith(
            "<!-- missed-mornings: 2026-11-26,2026-11-27,2026-11-28 -->"), "only the mornings with the alarm on")

    def test_one_missed_morning_is_not_yet_an_issue(self):
        rows = {"days": [WEEK["days"][0], *WEEK["days"][2:]]}
        gh, msg = self.report(rows)
        self.assertEqual(gh.made("create"), [])
        self.assertIn("no issue yet", msg)

    def test_a_further_missed_morning_edits_it_silently(self):
        issue = {"number": 9, "title": R.MORNING_TITLE, "body": "x <!-- missed-mornings: 2026-11-24,2026-11-25 -->"}
        rows = {"days": [day("2026-11-26", None, None), *WEEK["days"]]}
        gh, msg = self.report(rows, [issue], now=utc("2026-11-26T20:00:00Z"))
        edit = gh.made("edit")
        self.assertEqual(len(edit), 1)
        self.assertEqual(edit[0][2], "9")
        self.assertIn("on 3 mornings in a row", gh.arg(edit[0], "--body"))
        self.assertIn("| Thu, Nov 26 | 5:30 AM CST | not yet | not yet |", gh.arg(edit[0], "--body"))
        self.assertEqual(gh.made("create") + gh.made("comment"), [], "no new issue, no e-mail")
        self.assertIn("Updated issue #9", msg)
        # the same mornings again (the next run of the day): nothing changes
        gh, msg = self.report(WEEK, [issue])
        self.assertEqual(gh.made("edit"), [])
        self.assertIn("already lists these mornings", msg)
        # an open issue stays open (and up to date) after one miss: only a good morning closes it
        gh, _msg = self.report({"days": [WEEK["days"][0], *WEEK["days"][2:]]}, [issue])
        self.assertEqual(len(gh.made("edit")), 1)
        self.assertEqual(gh.made("close"), [])

    def test_the_first_morning_on_time_closes_it(self):
        issue = {"number": 9, "title": R.MORNING_TITLE, "body": "<!-- missed-mornings: 2026-11-24,2026-11-25 -->"}
        rows = {"days": [day("2026-11-26", "10:31", "10:32"), *WEEK["days"]]}
        gh, msg = self.report(rows, [issue], now=utc("2026-11-26T12:00:00Z"))
        close = gh.made("close")
        self.assertEqual(len(close), 1)
        self.assertEqual(close[0][2], "9")
        self.assertEqual(gh.arg(close[0], "--comment"),
                         "The daily quotes of Thu, Nov 26 came in by the goal (4:32 AM CST). Closing automatically "
                         "(https://github.com/o/r/actions/runs/1).")
        self.assertIn("Closed issue #9", msg)
        # nothing open and a good morning: nothing to do
        gh, msg = self.report(rows, now=utc("2026-11-26T12:00:00Z"))
        self.assertEqual([c[:2] for c in gh.calls], [("issue", "list")])
        # the morning still ahead does not close it yet (it is not decided)
        gh, _msg = self.report({"days": [day("2026-11-26", "10:31", None), *WEEK["days"]]}, [issue],
                               now=utc("2026-11-26T11:00:00Z"))
        self.assertEqual(gh.made("close"), [])

    def test_summer_time(self):
        # CDT (UTC−5): the 5:30 AM goal is 10:30 UTC
        rows = {"days": [day("2026-07-02", "12:00", "12:00", goal="10:30"), day("2026-07-01", None, "10:00", goal="10:30")]}
        gh, _msg = self.report(rows, now=utc("2026-07-02T20:00:00Z"))
        body = gh.arg(gh.made("create")[0], "--body")
        self.assertIn("| Thu, Jul 2 | 5:30 AM CDT | 7:00 AM CDT | 7:00 AM CDT |", body)
        self.assertIn("| Wed, Jul 1 | 5:30 AM CDT | not yet | 5:00 AM CDT |", body)

    def test_the_command_line(self):
        gh = FakeGh()
        health = {"quote_days": WEEK, "tz": "America/Chicago", "site": "", "alarm": True}
        env = {"HEALTH": json.dumps(health), "REPO_URL": "https://github.com/o/r", "RUN_URL": "u", "SITE_URL": ""}
        out = io.StringIO()
        with mock.patch.dict("os.environ", env), redirect_stdout(out):
            self.assertEqual(R.main(["mornings"], gh=gh, now=NOW), 0)
        self.assertEqual(len(gh.made("create")), 1)
        self.assertNotIn("[Status page]", gh.arg(gh.made("create")[0], "--body"), "no address: no link")
        # broken or missing HEALTH: a message, never a failure
        for bad in ("{", "", "[]"):
            with self.subTest(health=bad), mock.patch.dict("os.environ", {"HEALTH": bad}), redirect_stdout(io.StringIO()):
                self.assertEqual(R.main(["mornings"], gh=FakeGh(), now=NOW), 0)
        with redirect_stdout(io.StringIO()), mock.patch("sys.stderr", io.StringIO()):
            self.assertEqual(R.main(["nothing"], gh=FakeGh(), now=NOW), 2)

    def test_gh_failure_stops_the_step_with_its_message(self):
        failed = mock.Mock(returncode=1, stdout="", stderr="HTTP 403: Resource not accessible")
        with mock.patch("subprocess.run", return_value=failed):
            with self.assertRaises(SystemExit) as cm:
                R.run_gh("issue", "list")
        self.assertIn("'gh issue list' failed: HTTP 403", str(cm.exception.code))


class MorningWiring(unittest.TestCase):
    def setUp(self):
        self.wf = yaml.safe_load((WF / "update.yml").read_text(encoding="utf-8"))
        self.job = self.wf["jobs"]["report"]

    def step(self, name: str) -> dict:
        return next(s for s in self.job["steps"] if s.get("name") == name)

    def test_the_step(self):
        st = self.step("Open, update or close the issue about missed mornings")
        self.assertEqual(st["run"].strip(), "python3 -m scripts.ops.report_issues mornings")
        self.assertEqual(st["if"], "${{ needs.sync.outputs.health != '' }}")
        self.assertTrue(st["continue-on-error"], "it never fails the run")
        self.assertEqual(st["env"]["HEALTH"], "${{ needs.sync.outputs.health }}")
        self.assertEqual(st["env"]["GH_TOKEN"], "${{ github.token }}")
        # the scripts, without credentials (only the job's token, for gh, in the step's env)
        co = self.step("Check out the report scripts")
        self.assertTrue(co["uses"].startswith("actions/checkout@"))
        self.assertIs(co["with"]["persist-credentials"], False)
        self.assertEqual(co["with"]["sparse-checkout"], "scripts")
        self.assertTrue(co["continue-on-error"])
        self.assertLess(self.job["steps"].index(co), self.job["steps"].index(st))
        self.assertEqual(self.job["permissions"]["contents"], "read")

    def test_standard_library_only(self):
        # the report job installs nothing: the runner's python3 runs the module
        tree = ast.parse((ROOT / "scripts" / "ops" / "report_issues.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                     else [node.module] if isinstance(node, ast.ImportFrom) and node.module else [])
            for n in names:
                top = n.split(".")[0]
                with self.subTest(module=n):
                    self.assertTrue(top in sys.stdlib_module_names or top == "__future__", n)

    def test_the_health_it_reads(self):
        sync = self.wf["jobs"]["sync"]
        self.assertEqual(next(s for s in sync["steps"] if s.get("name") == "Write run summary")["run"].strip(),
                         "python -m scripts.ops.run_summary")
        run = (ROOT / "scripts" / "ops" / "run_summary.py").read_text(encoding="utf-8")
        self.assertIn('"quote_days": s.get("quote_days"), "tz": tz, "alarm": alarm,', run)
        self.assertIn('"alarm_since": s.get("morning_alarm_since")}', run)
        self.assertIn('alarm = site_cfg.get("morning_alarm") is True', run)
        self.assertEqual(sync["outputs"]["health"], "${{ steps.summary.outputs.health }}")


# --------------------------------------------------------------------------- covers (round 49)
# status.json covers_watch rows (build_data) as the sync's `health` hands them on — the January 2027 issues of Dec 2026:
# Grapevine's came through the archive on Dec 8 (its letter's picture is the 2000 × 2857 cover), no 2027 folder in Drive
GV_JAN = {"id": "gv:2027-01", "pub": "gv", "key": "2027-01", "magazine": "Grapevine", "label": "January 2027",
          "label_es": "Enero 2027", "drive": "missing", "ready": True, "file": "GV_2027-01_January.jpg",
          "folder": "2027-2028_Panel77_GVLV/photos/AAGrapevine_covers/2027",
          "folder_url": "https://drive.google.com/drive/folders/1FlDqaHaXh8YHIA9weWkRdGeIoMYIMeFI", "year_folder": False,
          "picture": "https://www.aagrapevine.org/sites/default/files/2026-12/GV%20JANUARY%2027.jpg",
          "picture_size": [2000, 2857], "letter": "https://www.aagrapevine.org/magazine/2027/jan/letter-editor",
          "online": "2026-12-08T19:43:29Z", "letter_seen": "2026-12-08T19:43:29Z", "site_cover": False,
          "site_gap": False, "site_reason": ""}
LV_JAN = {"id": "lv:2027-01", "pub": "lv", "key": "2027-01", "magazine": "La Viña", "label": "January–February 2027",
          "label_es": "Enero–Febrero 2027", "drive": "missing", "ready": True, "file": "LaVina_2027-01_Enero-Febrero.jpg",
          "folder": "2027-2028_Panel77_GVLV/photos/AALavina_covers/2027",
          "folder_url": "https://drive.google.com/drive/folders/1ml51MymMlvCoversFolder", "year_folder": False,
          "picture": "", "picture_size": None, "letter": "https://www.aalavina.org/revista/enerofebrero-2027/del-editor",
          "online": "2026-12-09T13:10:00Z", "letter_seen": "2026-12-09T13:10:00Z", "site_cover": False,
          "site_gap": False, "site_reason": ""}
GV_DEC = {**GV_JAN, "id": "gv:2026-12", "key": "2026-12", "label": "December 2026", "label_es": "Diciembre 2026",
          "drive": "found", "file": "GV_2026-12_December.jpg", "folder": "2027-2028_Panel77_GVLV/photos/AAGrapevine_covers/2026",
          "folder_url": "https://drive.google.com/drive/folders/1q-ruYear2026", "year_folder": True, "picture": "",
          "picture_size": None, "letter": "https://www.aagrapevine.org/magazine/2026/dec/letter-editor",
          "online": "2026-11-10T12:00:00Z", "site_cover": True}
NOW_C = utc("2026-12-13T20:00:00Z")
RUN = "https://github.com/o/r/actions/runs/7"


def row(base: dict, **change) -> dict:
    return {**base, **change}


def listing(*entries: str, pictures: str = "") -> dict:
    """An open covers issue whose markers list these entries ("drive:gv:2027-01"); `pictures`: "p"/"-" per entry."""
    flags = pictures or "-" * len(entries)
    detail = ",".join(f"{e}:{f}" for e, f in zip(entries, flags))
    return {"number": 12, "title": R.COVERS_TITLE,
            "body": f"text\n<!-- missing-covers: {','.join(entries)} -->\n<!-- covers-detail: {detail} -->"}


class CoverIssue(unittest.TestCase):
    URLS = dict(repo_url="https://github.com/o/r", run_url=RUN, site_url="https://grapevine.neta65.org/")

    def report(self, rows: list[dict], checked: bool = True, issues: list[dict] | None = None, unrecognized: int = 0,
               run_url: str = RUN) -> tuple[FakeGh, str]:
        gh = FakeGh(issues)
        health = {"covers": {"checked": checked, "unrecognized": unrecognized, "issues": rows},
                  "tz": "America/Chicago", "site": "https://neta65.github.io/aagrapevine"}
        msg = R.report_covers(health, gh, NOW_C, **{**self.URLS, "run_url": run_url})
        return gh, msg

    def opened(self, gh: FakeGh) -> str:
        create = gh.made("create")
        self.assertEqual(len(create), 1, gh.calls)
        self.assertEqual(gh.arg(create[0], "--title"), "A magazine cover is missing")
        self.assertEqual(gh.made("edit") + gh.made("comment") + gh.made("close"), [])
        return gh.arg(create[0], "--body")

    def test_a_cover_missing_from_drive_opens_it(self):
        gh, msg = self.report([GV_JAN, GV_DEC])
        body = self.opened(gh)
        self.assertTrue(body.startswith("**The new Grapevine issue (January 2027) is online, but its cover is not in "
                                        "the committee's Drive yet.**\n"), body)
        self.assertIn("\n### Grapevine — January 2027\n\n"
                      "- **Save it as:** `GV_2027-01_January.jpg` (exactly this name)\n"
                      "- **In this Drive folder:** [2027-2028_Panel77_GVLV › photos › AAGrapevine_covers › 2027]"
                      "(https://drive.google.com/drive/folders/1FlDqaHaXh8YHIA9weWkRdGeIoMYIMeFI) — the link opens "
                      "AAGrapevine_covers: create a folder named just 2027 there first, then save the cover in it\n"
                      "- **The cover, full size:** [GV JANUARY 27.jpg (2000 × 2857)]"
                      "(https://www.aagrapevine.org/sites/default/files/2026-12/GV%20JANUARY%2027.jpg) — open it, then "
                      "right-click → Save image as…\n"
                      "- **Where the magazine shows it:** [the editor's letter]"
                      "(https://www.aagrapevine.org/magazine/2027/jan/letter-editor) · online since Dec 8, 2026\n", body)
        self.assertIn("**What to do**", body)
        self.assertIn("[Grapevine covers on the site](https://grapevine.neta65.org/photos/?mag=gv#covers) · "
                      f"[Latest run]({RUN})", body)
        self.assertIn("*This issue is updated after every Website update run and closes by itself once every cover "
                      "listed here is in Drive and shown on the site.*", body)
        self.assertTrue(body.endswith("<!-- missing-covers: drive:gv:2027-01 -->\n"
                                      "<!-- covers-detail: drive:gv:2027-01:p -->"), body[-200:])
        self.assertNotIn("December 2026", body, "a cover in Drive is not listed")
        self.assertNotIn("cannot read", body, "no unrecognized names: no note")
        self.assertIn("Opened the issue: drive:gv:2027-01.", msg)
        # a year folder that is there already: the link opens it, nothing to create
        body = self.opened(self.report([row(GV_JAN, year_folder=True,
                                            folder_url="https://drive.google.com/drive/folders/1Year2027")])[0])
        self.assertIn("[2027-2028_Panel77_GVLV › photos › AAGrapevine_covers › 2027]"
                      "(https://drive.google.com/drive/folders/1Year2027)\n", body)
        self.assertNotIn("create a folder", body)
        # no covers folder known at all: the path alone, still with the folder to create
        body = self.opened(self.report([row(GV_JAN, folder="photos/AAGrapevine_covers/2027", folder_url="")])[0])
        self.assertIn("- **In this Drive folder:** photos › AAGrapevine_covers › 2027 — create a folder named just 2027 "
                      "there first\n", body)

    def test_two_covers_and_a_picture_not_known_yet(self):
        gh, _msg = self.report([GV_JAN, LV_JAN, GV_DEC], unrecognized=2)
        body = self.opened(gh)
        self.assertTrue(body.startswith("**2 new magazine covers need attention.**\n"))
        self.assertIn("### La Viña — January–February 2027\n\n- **Save it as:** `LaVina_2027-01_Enero-Febrero.jpg` "
                      "(exactly this name)\n", body)
        self.assertIn("- **The cover, full size:** the magazine's website does not show it yet (this issue adds the link "
                      "once it does)\n", body)
        self.assertIn("No link yet? This issue adds it once the magazine's website shows the cover", body)
        self.assertIn("- **Note:** 2 file(s) in the covers folders have a name the site cannot read — rename them like "
                      "the name above", body)
        self.assertIn("[Grapevine covers on the site](https://grapevine.neta65.org/photos/?mag=gv#covers) · "
                      "[La Viña covers on the site](https://grapevine.neta65.org/photos/?mag=lv#covers) · ", body)
        self.assertLess(body.index("### Grapevine"), body.index("### La Viña"), "in the rows' order")
        self.assertTrue(body.endswith("<!-- missing-covers: drive:gv:2027-01,drive:lv:2027-01 -->\n"
                                      "<!-- covers-detail: drive:gv:2027-01:p,drive:lv:2027-01:- -->"))

    def test_never_from_a_partial_drive_read(self):
        # the morning refresh's five-minute Drive read was cut short, Drive failed, or status.json is not this run's:
        # a cover Drive did not see may well be there
        gh, msg = self.report([GV_JAN, LV_JAN], checked=False)
        self.assertEqual([c[:2] for c in gh.calls], [("issue", "list")])
        self.assertIn("Drive was not read in full by this run", msg)

    def test_not_ready_is_not_yet_an_issue(self):
        # the letter came in less than a day ago: the owner may be saving it already
        gh, msg = self.report([row(GV_JAN, ready=False), GV_DEC])
        self.assertEqual([c[:2] for c in gh.calls], [("issue", "list")])
        self.assertIn("out for less than a day: Grapevine — January 2027", msg)
        # every cover there: nothing at all
        gh, msg = self.report([row(GV_JAN, drive="found"), GV_DEC])
        self.assertEqual([c[:2] for c in gh.calls], [("issue", "list")])
        self.assertIn("is in the committee's Drive and on the site", msg)

    def test_a_cover_the_website_could_not_read_opens_it_whatever_drive_did(self):
        lv = row(LV_JAN, drive="found", site_gap=True, site_reason="no-portrait")
        for checked in (True, False):
            with self.subTest(checked=checked):
                body = self.opened(self.report([lv], checked=checked)[0])
                self.assertTrue(body.startswith("**The website could not read the cover of the new La Viña issue "
                                                "(January–February 2027) from the magazine's site.**\n"), body)
                self.assertIn("### The website's cover of La Viña — January–February 2027\n\n"
                              "- [The Read page](https://grapevine.neta65.org/read/) shows a drawn placeholder for this "
                              "issue: the website could not read the cover from [the editor's letter]"
                              "(https://www.aalavina.org/revista/enerofebrero-2027/del-editor) — the letter shows no "
                              "portrait picture yet", body)
                self.assertIn("It tries again once a day for about a week (seven tries)", body)
                self.assertIn("a developer should look at `scripts/sync/articles.py`", body)
                self.assertNotIn("Save it as", body)
                self.assertNotIn("**What to do**", body, "nothing for Drive")
                self.assertIn(f"[The Read page](https://grapevine.neta65.org/read/) · [Latest run]({RUN})", body)
                self.assertTrue(body.endswith("<!-- missing-covers: site:lv:2027-01 -->\n"
                                              "<!-- covers-detail: site:lv:2027-01:- -->"))
        # no editor's letter found at all: the magazine may have renamed it
        body = self.opened(self.report([row(lv, site_reason="no-letter", letter="")])[0])
        self.assertIn("the website found no editor's letter for it", body)
        self.assertIn("The magazine may have renamed it.", body)
        # missing in Drive AND not read by the website: both, under one lead
        gh, _msg = self.report([row(GV_JAN, site_gap=True, site_reason="no-portrait")])
        body = self.opened(gh)
        self.assertTrue(body.startswith("**The new Grapevine issue (January 2027) is online, but its cover is not in the "
                                        "committee's Drive yet, and the website could not read it from the magazine's "
                                        "site either.**"))
        self.assertIn("<!-- missing-covers: drive:gv:2027-01,site:gv:2027-01 -->", body)

    def test_a_change_edits_it_silently_and_a_new_cover_comments(self):
        # the issue listed January without its picture; the magazine's site shows it now: a silent edit
        gh, msg = self.report([GV_JAN, GV_DEC], issues=[listing("drive:gv:2027-01", pictures="-")])
        self.assertEqual(len(gh.made("edit")), 1)
        self.assertEqual(gh.made("edit")[0][2], "12")
        self.assertIn("<!-- covers-detail: drive:gv:2027-01:p -->", gh.arg(gh.made("edit")[0], "--body"))
        self.assertEqual(gh.made("create") + gh.made("comment") + gh.made("close"), [], "no e-mail")
        self.assertIn("Updated issue #12: drive:gv:2027-01.", msg)
        # the same covers again (a later run: another run link, the same markers): nothing changes
        gh, msg = self.report([GV_JAN, GV_DEC], issues=[listing("drive:gv:2027-01", pictures="p")],
                              run_url="https://github.com/o/r/actions/runs/8")
        self.assertEqual([c[:2] for c in gh.calls], [("issue", "list")])
        self.assertIn("Issue #12 already lists these covers.", msg)
        # La Viña's joins: an edit and ONE comment, naming only the new cover
        gh, msg = self.report([GV_JAN, LV_JAN], issues=[listing("drive:gv:2027-01", pictures="p")])
        self.assertEqual(len(gh.made("edit")), 1)
        comment = gh.made("comment")
        self.assertEqual(len(comment), 1)
        self.assertEqual(gh.arg(comment[0], "--body"),
                         "Now also: La Viña — January–February 2027 is not in the committee's Drive yet (save it as "
                         f"`LaVina_2027-01_Enero-Febrero.jpg`). See the updated description above ({RUN}).")
        self.assertIn("(new: drive:lv:2027-01)", msg)
        # Grapevine's is saved, La Viña's not yet: an edit, no comment, the issue stays open
        gh, _msg = self.report([row(GV_JAN, drive="found"), LV_JAN],
                               issues=[listing("drive:gv:2027-01", "drive:lv:2027-01", pictures="p-")])
        self.assertEqual(len(gh.made("edit")), 1)
        self.assertTrue(gh.arg(gh.made("edit")[0], "--body").endswith(
            "<!-- missing-covers: drive:lv:2027-01 -->\n<!-- covers-detail: drive:lv:2027-01:- -->"))
        self.assertEqual(gh.made("comment") + gh.made("close"), [])
        # a cover the issue lists stays listed while Drive misses it, whatever its `ready` says
        gh, _msg = self.report([row(GV_JAN, ready=False)], issues=[listing("drive:gv:2027-01", pictures="p")])
        self.assertEqual(gh.made("close") + gh.made("edit"), [])

    def test_it_closes_once_nothing_is_due(self):
        gh, msg = self.report([row(GV_JAN, drive="found"), GV_DEC], issues=[listing("drive:gv:2027-01")])
        close = gh.made("close")
        self.assertEqual(len(close), 1)
        self.assertEqual(close[0][2], "12")
        self.assertEqual(gh.arg(close[0], "--comment"),
                         "Every magazine cover listed here is in place: Grapevine — January 2027 is in the committee's "
                         f"Drive now (`GV_2027-01_January.jpg`). Closing automatically ({RUN}).")
        self.assertIn("Closed issue #12", msg)
        self.assertEqual(gh.made("edit") + gh.made("comment"), [])
        # the website reads the cover now; a listed cover no longer checked at all (out of the watched months)
        lv = row(LV_JAN, drive="found", site_cover=True)
        gh, _msg = self.report([lv], issues=[listing("site:lv:2027-01", "drive:gv:2025-11")])
        self.assertEqual(gh.arg(gh.made("close")[0], "--comment"),
                         "Every magazine cover listed here is in place: the website shows the cover of La Viña — "
                         "January–February 2027 now; Grapevine — 2025-11 is no longer checked. Closing automatically "
                         f"({RUN}).")

    def test_a_partial_drive_read_closes_only_on_what_it_found(self):
        listed = [listing("drive:gv:2027-01", pictures="p")]
        # Drive still misses it as far as this run saw: the issue is left as it is
        gh, msg = self.report([GV_JAN], checked=False, issues=listed)
        self.assertEqual([c[:2] for c in gh.calls], [("issue", "list")])
        self.assertIn("already lists these covers", msg)
        # … also when the cover dropped out of the rows (it cannot say why): no edit, no close
        gh, msg = self.report([GV_DEC], checked=False, issues=listed)
        self.assertEqual([c[:2] for c in gh.calls], [("issue", "list")])
        self.assertIn("left as it is", msg)
        # a new cover Drive misses is never added by a partial read
        gh, _msg = self.report([GV_JAN, LV_JAN], checked=False, issues=listed)
        self.assertEqual([c[:2] for c in gh.calls], [("issue", "list")])
        # found is found: it closes
        gh, _msg = self.report([row(GV_JAN, drive="found")], checked=False, issues=listed)
        self.assertEqual(len(gh.made("close")), 1)
        # … unless the website misses a cover: then it stays open, with that one only (a comment: it is new)
        gh, _msg = self.report([row(GV_JAN, drive="found"), row(LV_JAN, drive="found", site_gap=True)],
                               checked=False, issues=listed)
        self.assertEqual(gh.made("close"), [])
        self.assertTrue(gh.arg(gh.made("edit")[0], "--body").endswith("<!-- missing-covers: site:lv:2027-01 -->\n"
                                                                     "<!-- covers-detail: site:lv:2027-01:- -->"))
        self.assertEqual(len(gh.made("comment")), 1)

    def test_a_cover_the_site_shows_points_to_its_letter(self):
        # (review of round 49) a cover the website took before round 49 keeps no address of the full-size picture, and
        # the letter is not read again: the issue says the cover is the picture on the letter — no "link coming"
        dec = row(GV_DEC, drive="missing", ready=True)
        body = self.opened(self.report([dec])[0])
        self.assertIn("- **The cover, full size:** it is the picture on [the editor's letter]"
                      "(https://www.aagrapevine.org/magazine/2026/dec/letter-editor) — open the letter, then right-click "
                      "the cover → Save image as…\n", body)
        self.assertNotIn("does not show it yet", body)
        self.assertNotIn("No link yet?", body)

    def test_markers_a_person_changed(self):
        # (review of round 49) the hidden markers show in GitHub's editor: a damaged one never crashes the step …
        for marker in ("drive:gv:2027-01,junk", "drive:gv", "drive:gv:2027-01, drive:lv:"):
            with self.subTest(marker=marker):
                issue = {"number": 12, "title": R.COVERS_TITLE, "body": f"text\n<!-- missing-covers: {marker} -->"}
                gh, msg = self.report([row(GV_JAN, drive="found", ready=False), GV_DEC], issues=[issue])
                self.assertEqual(len(gh.made("close")), 1, msg)
        # … and one removed altogether: a partial Drive read leaves the issue alone, a complete one rewrites it
        bare = {"number": 12, "title": R.COVERS_TITLE, "body": "We saved it! (markers deleted)"}
        gh, msg = self.report([GV_JAN, GV_DEC], checked=False, issues=[bare])
        self.assertEqual(gh.made("close") + gh.made("edit") + gh.made("comment") + gh.made("create"), [], msg)
        self.assertIn("left as it is", msg)
        gh, msg = self.report([GV_JAN, GV_DEC], issues=[bare])
        self.assertEqual((len(gh.made("edit")), gh.made("comment"), gh.made("close")), (1, [], []), msg)
        self.assertIn("<!-- missing-covers: drive:gv:2027-01 -->", gh.arg(gh.made("edit")[0], "--body"))

    def test_no_cover_check_no_call(self):
        # status.json not rebuilt by this run (or an older sync): HEALTH covers null or missing
        for health in ({"covers": None}, {}, {"covers": "x"}):
            with self.subTest(health=health):
                gh = FakeGh([listing("drive:gv:2027-01")])
                msg = R.report_covers(health, gh, NOW_C, **self.URLS)
                self.assertEqual(gh.calls, [])
                self.assertIn("No cover check in this run", msg)

    def test_text_from_the_data_cannot_break_the_issue(self):
        odd = row(GV_JAN, picture="https://www.aagrapevine.org/files/cover (final) @someone.jpg",
                  folder="Panel [77] @team/photos/AAGrapevine_covers/2027", letter="javascript:alert(1)",
                  picture_size=[2000, True])
        body = self.opened(self.report([odd, {"id": "nonsense"}, "x"])[0])
        self.assertIn("[cover (final) @​someone.jpg](https://www.aagrapevine.org/files/cover%20%28final%29%20"
                      "@someone.jpg)", body)
        self.assertIn("[Panel \\[77\\] @​team › photos › AAGrapevine_covers › 2027](", body)
        self.assertNotIn("javascript", body)
        self.assertIn("- **Online since:** Dec 8, 2026", body)

    def test_the_command_line(self):
        gh = FakeGh()
        health = {"covers": {"checked": True, "unrecognized": 0, "issues": [GV_JAN]}, "tz": "America/Chicago", "site": ""}
        env = {"HEALTH": json.dumps(health), "REPO_URL": "https://github.com/o/r", "RUN_URL": RUN, "SITE_URL": ""}
        with mock.patch.dict("os.environ", env), redirect_stdout(io.StringIO()):
            self.assertEqual(R.main(["covers"], gh=gh, now=NOW_C), 0)
        body = gh.arg(gh.made("create")[0], "--body")
        self.assertNotIn("covers on the site", body, "no address: no link")
        self.assertIn(f"[Latest run]({RUN})", body)
        # broken or missing HEALTH: a message, never a failure, no gh call
        for bad in ("{", "", "[]", "null"):
            with self.subTest(health=bad):
                gh, out = FakeGh(), io.StringIO()
                with mock.patch.dict("os.environ", {"HEALTH": bad}), redirect_stdout(out):
                    self.assertEqual(R.main(["covers"], gh=gh, now=NOW_C), 0)
                self.assertEqual(gh.calls, [])
        err = io.StringIO()
        with redirect_stdout(io.StringIO()), mock.patch("sys.stderr", err):
            self.assertEqual(R.main(["nothing"], gh=FakeGh(), now=NOW_C), 2)
        self.assertIn("sources|updates|mornings|covers", err.getvalue())


class CoverWiring(unittest.TestCase):
    NAME = "Open, update or close the issue about missing magazine covers"

    def setUp(self):
        self.wf = yaml.safe_load((WF / "update.yml").read_text(encoding="utf-8"))
        self.job = self.wf["jobs"]["report"]

    def test_the_step(self):
        names = [s.get("name") for s in self.job["steps"]]
        st = self.job["steps"][names.index(self.NAME)]
        self.assertEqual(st["run"].strip(), "python3 -m scripts.ops.report_issues covers")
        self.assertEqual(st["if"], "${{ needs.sync.outputs.health != '' }}")
        self.assertTrue(st["continue-on-error"], "it never fails the run")
        self.assertEqual(st["env"], {
            "GH_TOKEN": "${{ github.token }}", "GH_REPO": "${{ github.repository }}",
            "HEALTH": "${{ needs.sync.outputs.health }}", "SITE_URL": "${{ needs.build-deploy.outputs.site }}",
            "RUN_URL": "${{ github.server_url }}/${{ github.repository }}/actions/runs/${{ github.run_id }}",
            "REPO_URL": "${{ github.server_url }}/${{ github.repository }}"})
        # after the scripts' checkout and the other issues; the job as it was (name, rights)
        self.assertLess(names.index("Check out the report scripts"), names.index(self.NAME))
        self.assertEqual(names.index("Open, update or close the issue about missed mornings") + 1, names.index(self.NAME))
        self.assertEqual(self.job["name"], "Report sources that stopped updating, and updates that keep failing")
        self.assertEqual(self.job["permissions"], {"contents": "read", "issues": "write", "actions": "read"})

    def test_the_health_it_reads(self):
        run = (ROOT / "scripts" / "ops" / "run_summary.py").read_text(encoding="utf-8")
        self.assertIn('"days": STALE_DAYS, "covers": covers,\n', run)
        self.assertIn('cw = s.get("covers_watch")', run)


if __name__ == "__main__":
    unittest.main()
