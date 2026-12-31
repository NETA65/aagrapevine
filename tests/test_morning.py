"""The Morning check — the new day and both daily quotes on the site by 5:30 AM Central (config
site.morning_goal) every day, while GitHub starts its own schedules hours late:

  * RunBash          — the helper that runs the workflows' scripts here: a Python it starts writes UTF-8, on
                       Windows too;
  * MorningWorkflow  — .github/workflows/morning.yml: a plain-UTC schedule (no `timezone:`, never on the
                       hour, 19–11 UTC; firings on time and 4–6 hours late from 2 AM, when the magazines are
                       first asked, to 5 AM Central, and every evening hour from 8:15 PM gets one 4 to 8 hours
                       late), the one input, one check at a time, least privilege, the job names the script and
                       the tidy job rely on, the packages it installs;
  * FastPathParity   — its first job's bash + curl + jq test of the live build.json says "done" exactly
                       when morning_check.is_done() does (skipped without bash, curl and jq);
  * Tidy             — its "tidy" job deletes only its own green no-op runs older than a day, at most 50
                       (run against a stand-in for `gh`; skipped without bash and jq);
  * UpdateWorkflow   — update.yml: the three schedules (only the nightly one full, and it keeps clear of the
                       4:30 AM alarm in summer and in winter), the `morning` input and title, the plan step's
                       modes, budgets and a push's extra sources — each run's title says what the plan does —,
                       the commit the full-update sources ran with, the sync flags, the commit messages (the
                       morning refresh's names the days of the quotes it brings), the run summary (the sources
                       not checked for days, the writers archive, the reminders), the booth media's cache key;
  * RunAllMorning    — run_all --morning: the quick sources, plus the monthly ones on the 1st and the 15th;
  * Guard            — scripts/ops/morning_check.py against a stand-in GitHub, site, clock and magazines:
                       what it starts, follows, waits for and reports, and its exit codes;
  * GuardAtMidnight  — a check still running at midnight Central works for the new day, and no branch
                       starts more than MAX_RUNS morning refreshes;
  * GuardBehindARunningUpdate — a Website update run already running (the full update, a long search) is
                       followed before any refresh, which would only wait in the queue behind it;
  * FullRun          — when it also starts the full daily update (the 1st; a skipped day);
  * BuildInfo        — /build.json (src/pages/build-info.11ty.js), run in Node.js;
  * QuoteDays        — status.json quote_days (build_data) and the /status/ view of it (freshness.js);
  * AlarmDocs, ScheduleDocs — the documentation (CONTENT_TESTS, never in the publish gate): how to set up the
                       morning alarm later; the timetables and the Disable / Enable steps name every timed workflow
                       and its cron lines as the workflow files have them.

    python -m unittest tests.test_morning -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import ast
import copy
import http.server
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stdout
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from nodejs import run_js  # noqa: E402
from test_run_names import inside, title, update_cases  # noqa: E402
from scripts.ops import morning_check as MC  # noqa: E402
from scripts.sync import build_data as B  # noqa: E402
from scripts.sync import run_all  # noqa: E402
from workflow_steps import step_code  # noqa: E402

WF = ROOT / ".github" / "workflows"
CHICAGO = ZoneInfo("America/Chicago")
FIX = Path(__file__).parent / "fixtures" / "quote"


def load_wf(name: str) -> tuple[dict, dict]:
    doc = yaml.safe_load((WF / name).read_text(encoding="utf-8"))
    return doc, doc.get("on", doc.get(True))          # PyYAML reads the key `on:` as True


def step_run(job: dict, name: str) -> str:
    found = [s for s in job.get("steps", []) if s.get("name") == name]
    assert len(found) == 1, f"one step named {name!r}"
    return found[0].get("run") or ""


def step_of(job: dict, name: str) -> dict:
    return next(s for s in job.get("steps", []) if s.get("name") == name)


def expand(field: str, lo: int, hi: int) -> set[int]:
    """One cron field ("25", "1-11", "*/2", "7,19") → the values it fires on."""
    out: set[int] = set()
    for part in field.split(","):
        rng, _, every = part.partition("/")
        a, b = (lo, hi) if rng == "*" else tuple(map(int, rng.split("-"))) if "-" in rng else (int(rng), int(rng))
        out.update(range(a, b + 1, int(every or 1)))
    return out


def iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def bash_path() -> str | None:
    """A bash that runs the workflows' scripts here: Linux / macOS bash, or Git Bash on Windows — never
    WSL's launcher in System32 (another file system)."""
    b = shutil.which("bash")
    if b and not (os.name == "nt" and "\\windows\\" in b.lower()):
        return b
    if os.name == "nt":
        for cand in (r"C:\Program Files\Git\usr\bin\bash.exe", r"C:\Program Files\Git\bin\bash.exe"):
            if Path(cand).exists():
                return cand
    return None


def tz_prefix(bash: str) -> str | None:
    """How a script here names Central time: "America/Chicago" when the system knows it (Linux, macOS);
    Git Bash on Windows has no time zone files, so the tzdata package's own copy (":<path>") instead."""
    r = subprocess.run([bash, "-c", "TZ=America/Chicago date +%Z"], capture_output=True, text=True)
    if r.stdout.strip() in ("CDT", "CST"):
        return "America/Chicago"
    import importlib.util
    spec = importlib.util.find_spec("tzdata")               # the zoneinfo data Python uses on Windows
    if spec is None or not spec.origin:
        return None
    f = Path(spec.origin).parent / "zoneinfo" / "America" / "Chicago"
    if not f.exists():
        return None
    p = f.as_posix()
    if re.match(r"^[A-Za-z]:/", p):
        p = "/" + p[0].lower() + p[2:]                 # C:/… → /c/… (Git Bash)
    r = subprocess.run([bash, "-c", f"TZ=':{p}' date +%Z"], capture_output=True, text=True)
    return f":{p}" if r.stdout.strip() in ("CDT", "CST") else None


def run_bash(bash: str, script: str, env: dict, cwd: Path | None = None) -> subprocess.CompletedProcess:
    full = {**os.environ, **env}
    # python and the tools found next to it (the venv's) first; the repository's scripts importable from any folder
    # (a step runs `python -m scripts.ops.…` from the checkout's root; a test may run it elsewhere)
    full["PATH"] = os.pathsep.join([str(Path(sys.executable).parent), full.get("PATH", "")])
    full["PYTHONPATH"] = os.pathsep.join(p for p in (str(ROOT), full.get("PYTHONPATH", "")) if p)
    # a Python the script starts writes UTF-8, as on GitHub's runner (Linux, a UTF-8 locale): on Windows it would write
    # its output in the ANSI code page ("—" as the byte 0x97 of cp1252), which is read back here as UTF-8 — so the
    # tests failed on a Windows PC unless the shell had PYTHONUTF8=1 (November 2026). Only on Windows, and only when
    # the caller set no PYTHONUTF8 of its own: on Linux nothing changes
    if os.name == "nt":
        full.setdefault("PYTHONUTF8", "1")
    # as GitHub runs a step's script (`bash --noprofile --norc -eo pipefail {0}`): a command that fails stops it. From a
    # file, as there — not `-c`: Git Bash on Windows cuts a command line off at about 8,000 characters, so a long step
    # (the Morning check's "Read the live site's build.json") reached bash cut short and failed to parse (November 2026)
    fd, name = tempfile.mkstemp(prefix="gv-step-", suffix=".sh")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(script)
        return subprocess.run([bash, "--noprofile", "--norc", "-eo", "pipefail", Path(name).as_posix()], cwd=cwd or ROOT,
                              env=full, capture_output=True, text=True, encoding="utf-8", timeout=120)
    finally:
        try:
            os.unlink(name)
        except OSError:
            pass


def shim_bin(tmp: Path) -> Path:
    """A folder to put first on PATH: on Windows a `jq` that writes plain LF line ends (jq.exe writes CRLF,
    which bash keeps in a list of ids), so the workflows' scripts run here as on the GitHub runner."""
    d = tmp / "shim"
    d.mkdir(exist_ok=True)
    jq = shutil.which("jq")
    if os.name == "nt" and jq:
        (d / "jq").write_text(f'#!/usr/bin/env bash\nexec "{Path(jq).as_posix()}" -b "$@"\n', encoding="utf-8", newline="\n")
    return d


def outputs(path: Path) -> dict[str, str]:
    """A $GITHUB_OUTPUT file → {name: value} (the last value wins)."""
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            out[k] = v
    return out


class RunBash(unittest.TestCase):
    def test_a_python_it_starts_writes_utf8(self):
        # the workflows' scripts print "—", "≤", "✅" … through Python: read back as UTF-8 on any PC, whatever the
        # shell that runs the tests sets (on Windows, a Python started without PYTHONUTF8 writes the ANSI code page)
        b = bash_path()
        if not b:
            self.skipTest("needs bash")
        with mock.patch.dict(os.environ):
            for k in ("PYTHONUTF8", "PYTHONIOENCODING"):
                os.environ.pop(k, None)
            r = run_bash(b, "python -c 'print(\"\\u2014 \\u2264 \\u2705\")'", {})
        self.assertEqual((r.returncode, r.stdout), (0, "\u2014 \u2264 \u2705\n"), r.stderr)


# --------------------------------------------------------------------------- morning.yml
class MorningWorkflow(unittest.TestCase):
    def setUp(self):
        self.wf, self.on = load_wf("morning.yml")
        self.jobs = self.wf["jobs"]

    def test_schedule_is_plain_utc_off_the_hour_through_the_night(self):
        firings = set()
        for s in self.on["schedule"]:
            self.assertEqual(set(s), {"cron"}, "plain UTC: no timezone key")
            minute, hour, dom, mon, dow = s["cron"].split()
            self.assertNotEqual(minute, "*")
            mins, hours = expand(minute, 0, 59), expand(hour, 0, 23)
            self.assertNotIn(0, mins, "never on the hour (GitHub's busiest minute)")
            self.assertEqual((dom, mon, dow), ("*", "*", "*"))
            firings |= {(h, m) for h in hours for m in mins}
        self.assertGreaterEqual(len(firings), 2)
        self.assertLessEqual(set(range(0, 12)) | {21, 22, 23}, {h for h, _m in firings}, "firings from 21 to 11 UTC")
        self.assertEqual([s["cron"] for s in self.on["schedule"]], ["25 0-11,19-23 * * *"])
        # the early morning in Central time, summer (UTC−5) and winter (UTC−6): every hour from 2 AM (when the check
        # starts asking the magazines for a late quote — WINDOW_BEFORE before the goal) to 5 AM is covered both by
        # firings that run on time and by the ones GitHub starts 4 to 6 hours late (it begins 4 hours early)
        goal_h, goal_m = MC.GOAL
        opens = datetime(2026, 9, 29, goal_h, goal_m) - MC.WINDOW_BEFORE
        self.assertEqual((opens.hour, opens.minute), (2, 0))
        for offset in (5, 6):
            for late in (0, 4, 5, 6):
                self.assertLessEqual({2, 3, 4, 5}, {(h + late - offset) % 24 for h, _m in firings}, (offset, late))

    def test_an_evening_firing_is_enough_for_the_next_morning(self):
        # While no morning alarm is set up, GitHub's schedule is the main way: it starts runs 4 to 8 hours late and
        # drops most of them, so a scheduled run that comes up to WAIT_MAX before the window (2:00 AM Central) waits
        # for it (job "wait"). Every evening hour from WAIT_MAX before the window gets a firing 4 to 8 hours late, in
        # summer (UTC−5) and in winter (UTC−6) — any one of them makes the morning.
        look = step_of(self.jobs["look"], "Read the live site's build.json")
        wait_max = timedelta(seconds=int(look["env"]["WAIT_MAX"]))
        opens = datetime.strptime(look["env"]["WINDOW_OPENS"], "%H:%M")
        firings = {(h, m) for s in self.on["schedule"] for h in expand(s["cron"].split()[1], 0, 23)
                   for m in expand(s["cron"].split()[0], 0, 59)}
        for offset in (5, 6):
            day0 = datetime(2026, 11, 25, opens.hour, opens.minute) - wait_max      # the earliest moment that waits
            first = day0.replace(minute=0) + timedelta(hours=1)
            window = datetime(2026, 11, 25, opens.hour, opens.minute)
            for k in range(int((window - first).total_seconds() // 3600)):         # each hour from then to the window
                hour = (first + timedelta(hours=k)).hour                              # an evening hour, Central
                late_ok = any((h + late - offset) % 24 == hour for h, _m in firings for late in (4, 5, 6, 7, 8))
                self.assertTrue(late_ok, (offset, hour))

    def test_the_wait_job(self):
        wait = self.jobs["wait"]
        self.assertEqual(wait["needs"], "look")
        self.assertEqual(wait["if"], "${{ needs.look.outputs.wait != '' }}")
        self.assertEqual(wait["permissions"], {}, "it only sleeps")
        self.assertFalse(any("uses" in s for s in wait["steps"]), "no checkout")
        st = step_of(wait, "Wait until the magazines may be asked")
        self.assertEqual(st["env"]["WAIT"], "${{ needs.look.outputs.wait }}")
        self.assertIn('sleep "$left"', st["run"])
        # the longest wait fits in the job, and the job in GitHub's 6 hours
        look = step_of(self.jobs["look"], "Read the live site's build.json")
        self.assertLess(int(look["env"]["WAIT_MAX"]) / 60 + 5, wait["timeout-minutes"])
        self.assertLessEqual(wait["timeout-minutes"], 360)
        # the window it waits for is the one the check asks the magazines in: goal − WINDOW_BEFORE
        opens = datetime(2026, 11, 26, *MC.GOAL) - MC.WINDOW_BEFORE
        self.assertEqual(look["env"]["WINDOW_OPENS"], f"{opens.hour:02d}:{opens.minute:02d}")
        self.assertEqual(look["env"]["EVENT"], "${{ github.event_name }}")
        # the update job runs after it (the new day, read from the live site again) — right after "look" when it
        # was skipped; never a cancelled run
        self.assertIn("needs.wait.result == 'success'", self.jobs["update"]["if"])
        self.assertIn("needs.wait.result == 'failure'", self.jobs["update"]["if"], "a lost runner: the check decides")
        # it sleeps until the moment itself (a job GitHub started late sleeps less), and holds nobody up: only the
        # update jobs take turns
        self.assertEqual(st["env"]["UNTIL"], "${{ needs.look.outputs.until }}")
        self.assertIn('left=$((UNTIL - $(date -u +%s)))', st["run"])
        self.assertNotIn("concurrency", wait)

    def test_a_place_for_the_morning_alarm(self):
        # the alarm, to add later, presses Run workflow — the trigger stays, with no input needed, and the docs say
        # how to set it up
        self.assertIn("workflow_dispatch", self.on)
        text = (WF / "morning.yml").read_text(encoding="utf-8")
        self.assertIn("https://api.github.com/repos/NETA65/aagrapevine/actions/workflows/morning.yml/dispatches", text)
        # (the docs' own section is checked in AlarmDocs below: it judges the documentation, not the code)

    def test_the_only_input_is_check_only(self):
        inputs = self.on["workflow_dispatch"]["inputs"]
        self.assertEqual(list(inputs), ["check_only"])
        self.assertEqual((inputs["check_only"]["type"], inputs["check_only"]["default"]), ("boolean", False))
        self.assertNotIn("push", self.on)

    def test_one_check_at_a_time(self):
        # only the update jobs take turns — a run sleeping in job "wait" for hours must hold up neither a person's
        # Run workflow nor the morning alarm (with a workflow-wide group they waited behind it, and GitHub cancelled
        # them when a later firing queued)
        self.assertNotIn("concurrency", self.wf)
        self.assertEqual(self.jobs["update"]["concurrency"], {"group": "morning-check", "cancel-in-progress": False})
        for name in ("look", "wait", "tidy"):
            self.assertNotIn("concurrency", self.jobs[name], name)
        # a check whose turn comes late re-reads the live site first and does only what is still missing
        src = (ROOT / "scripts" / "ops" / "morning_check.py").read_text(encoding="utf-8")
        main = src[src.index("def main("):]
        self.assertLess(main.index("live = read_live(site, get, clock)"), main.index("start_and_follow("))
        self.assertIn("if is_done(live, today):\n        return success(live, \"It was already there", main)

    def test_least_privilege(self):
        self.assertEqual(self.wf["permissions"], {"contents": "read"})
        self.assertEqual(self.jobs["look"]["permissions"], {"pages": "read", "actions": "read"})
        self.assertEqual(self.jobs["update"]["permissions"], {"actions": "write", "contents": "read"})
        self.assertEqual(self.jobs["tidy"]["permissions"], {"actions": "write"})
        text = (WF / "morning.yml").read_text(encoding="utf-8")
        self.assertNotIn("secrets.", text, "only the built-in github.token")
        self.assertEqual(set(re.findall(r"\$\{\{\s*github\.token\s*\}\}", text)), {"${{ github.token }}"})

    def test_every_checkout_in_every_workflow_keeps_no_credentials(self):
        for f in sorted(WF.glob("*.yml")):
            doc = yaml.safe_load(f.read_text(encoding="utf-8"))
            for jname, job in doc["jobs"].items():
                for s in job.get("steps", []):
                    if str(s.get("uses", "")).startswith("actions/checkout@"):
                        with self.subTest(workflow=f.name, job=jname):
                            self.assertIs((s.get("with") or {}).get("persist-credentials"), False)

    def test_update_job(self):
        job = self.jobs["update"]
        self.assertEqual(job["name"], MC.UPDATE_JOB)
        self.assertEqual(job["needs"], ["look", "wait"])
        # it runs when the site lacks today's update, when it has it but the full update is due, and after the wait —
        # never when "look" said skip (another run sleeps in "wait" and this job would only say "too early")
        self.assertEqual(job["if"], "${{ !cancelled() && needs.look.outputs.skip != 'true' && (needs.look.outputs.done != 'true' "
                                    "|| needs.look.outputs.full != '' "
                                    "|| needs.wait.result == 'success' || needs.wait.result == 'failure') }}")
        self.assertEqual(job["timeout-minutes"], 240)
        run = step_run(job, "Start the morning update, follow it, check the live site")
        self.assertIn('python -m scripts.ops.morning_check "${args[@]}"', run)
        self.assertIn('if [ "${CHECK_ONLY:-false}" = "true" ]; then args+=(--check-only); fi', run)
        st = step_of(job, "Start the morning update, follow it, check the live site")
        self.assertEqual(st["id"], "check")
        env = st["env"]
        self.assertEqual(env["GH_TOKEN"], "${{ github.token }}")
        self.assertEqual(env["SITE_URL"], "${{ needs.look.outputs.site }}")
        self.assertEqual(env["CHECK_ONLY"], "${{ inputs.check_only }}")
        # The guard's own time limits fit in the job's: its last refresh may start at GUARD_MAX and take
        # FOLLOW_MAX + LIVE_MAX (never a sleep after it: the window is over) — plus 10 minutes for the
        # job's setup (checkout, Python, five packages) and GitHub answering slowly.
        worst = MC.GUARD_MAX + MC.FOLLOW_MAX + MC.LIVE_MAX + timedelta(minutes=10)
        self.assertLessEqual(worst, timedelta(minutes=job["timeout-minutes"]))
        # a check that did nothing ends at a step of its own, by which "tidy" deletes the run later
        idle = step_of(job, "Nothing to do (deleted a day later)")
        self.assertEqual(idle["if"], "${{ steps.check.outputs.idle == 'true' }}")

    def test_its_own_pip_cache(self):
        # five packages only: its cache must never stand in for the full one under requirements.txt's key
        py = step_of(self.jobs["update"], "Set up Python")["with"]
        self.assertEqual(py["cache"], "pip")
        self.assertEqual(py["cache-dependency-path"].split(), ["requirements.txt", ".github/workflows/morning.yml"])
        for f in sorted(WF.glob("*.yml")):
            if f.name == "morning.yml":
                continue
            doc = yaml.safe_load(f.read_text(encoding="utf-8"))
            for job in doc["jobs"].values():
                for s in job.get("steps", []):
                    if str(s.get("uses", "")).startswith("actions/setup-python@") and (s.get("with") or {}).get("cache"):
                        with self.subTest(workflow=f.name):
                            self.assertNotIn("morning.yml", str(s["with"].get("cache-dependency-path")))

    def test_look_job(self):
        job = self.jobs["look"]
        self.assertEqual(job["outputs"], {"done": "${{ steps.live.outputs.done }}", "full": "${{ steps.live.outputs.full }}",
                                          "site": "${{ steps.site.outputs.url }}", "wait": "${{ steps.live.outputs.wait }}",
                                          "until": "${{ steps.live.outputs.until }}", "skip": "${{ steps.live.outputs.skip }}"})
        self.assertFalse(any("uses" in s for s in job["steps"]), "no checkout: a few seconds")
        run = step_run(job, "Read the live site's build.json")
        self.assertIn('"${SITE}/build.json?check=$(date +%s)"', run)
        self.assertIn("is_done() in scripts/ops/morning_check.py", run)
        self.assertIn("full_run_reason() there", run)

    def test_tidy_job(self):
        job = self.jobs["tidy"]
        self.assertEqual(job["needs"], "look")
        self.assertEqual(job["if"], "${{ always() }}")
        self.assertFalse(any("uses" in s for s in job["steps"]), "no checkout")
        st = step_of(job, "Delete this workflow's no-op runs older than a day")
        self.assertEqual(st["env"]["UPDATE_JOB"], MC.UPDATE_JOB)
        self.assertEqual(st["env"]["WORKFLOW_FILE"], "morning.yml")
        self.assertEqual(st["env"]["MAX_DELETE"], "50")
        # the update job's "nothing to do" step, found by its name
        self.assertEqual(st["env"]["IDLE_STEP"], step_of(self.jobs["update"], st["env"]["IDLE_STEP"])["name"])
        run = st["run"]
        for bit in ("date -u -d '24 hours ago'", "status=success", '.conclusion == "success"', "::notice title=Tidy::",
                    "gh api -X DELETE", '.[0].conclusion == "skipped"', "select(.name == $idle and .conclusion == \"success\")"):
            self.assertIn(bit, run)
        self.assertNotRegex(run, r"(?m)^\s*set -e", "a problem is a notice, never a failed run")

    def test_packages_it_installs_are_the_ones_it_imports(self):
        run = step_run(self.jobs["update"], "Install Python packages (the polite session and the quote reader)")
        pat = re.search(r"grep -iE '([^']+)' requirements\.txt", run).group(1)
        req = (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
        picked = {re.split(r"[<>=!~ ]", ln, maxsplit=1)[0].lower() for ln in req if re.search(pat, ln, re.I)}
        self.assertEqual(picked, {"requests", "beautifulsoup4", "lxml", "protego", "pyyaml"})
        # every outside package the Morning check's modules import (lxml is BeautifulSoup's parser, by name)
        pkg = {"requests": "requests", "bs4": "beautifulsoup4", "yaml": "pyyaml", "protego": "protego", "lxml": "lxml"}
        used = set()
        for f in ("scripts/ops/morning_check.py", "scripts/sync/quote.py", "scripts/sync/common.py",
                  "scripts/sync/meeting.py"):
            for node in ast.walk(ast.parse((ROOT / f).read_text(encoding="utf-8"))):
                names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                         else [node.module] if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module else [])
                for n in names:
                    top = n.split(".")[0]
                    if top != "scripts" and top not in sys.stdlib_module_names and top != "__future__":
                        used.add(top)
        self.assertLessEqual({pkg.get(u, u) for u in used}, picked, used)

    def test_run_names(self):
        # (worked out by the evaluator of tests/test_run_names.py)
        name = self.wf["run-name"]
        self.assertEqual(title(name, "schedule", schedule=self.on["schedule"][0]["cron"]), "Morning check (GitHub schedule)")
        self.assertEqual(title(name, "workflow_dispatch", {"check_only": True}), "Morning check (look only)")
        self.assertEqual(title(name, "workflow_dispatch", {"check_only": False}, actor="NETA65"),
                         "Morning check (started by NETA65)")
        self.assertNotIn(MC.MORNING_TITLE, name, "that title is Website update's morning refresh only")


# --------------------------------------------------------------------------- the fast path (bash)
class _Serve:
    """build.json from a local web server: `body` None = 404; /old/… forwards (301) to the same path without
    /old, as GitHub Pages forwards the github.io address to the custom domain."""

    def __init__(self):
        self.body: str | None = None
        owner = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                if self.path.startswith("/old/"):
                    self.send_response(301)
                    self.send_header("Location", self.path[len("/old"):])
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                if urlsplit(self.path).path != "/build.json" or owner.body is None:
                    self.send_response(404)
                    self.end_headers()
                    return
                data = owner.body.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *a):
                pass

        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}"

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


class FastPathParity(unittest.TestCase):
    """morning.yml's first job decides "done" with bash + curl + jq; the script with is_done(). Same answer."""

    def setUp(self):
        self.bash = bash_path()
        if not self.bash or not shutil.which("curl") or not shutil.which("jq"):
            self.skipTest("needs bash, curl and jq (the GitHub runner has them)")
        self.tz = tz_prefix(self.bash)
        if not self.tz:
            self.skipTest("this bash does not know Central time")
        wf, _on = load_wf("morning.yml")
        self.script = step_run(wf["jobs"]["look"], "Read the live site's build.json").replace("TZ=America/Chicago", f"TZ='{self.tz}'")
        self.tmp = Path(tempfile.mkdtemp(prefix="gv-look-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.server = _Serve()
        self.addCleanup(self.server.close)

    def look_at(self, site: str, env: dict | None = None, first: list[str] | None = None) -> tuple[dict, str, str]:
        """Runs the step → ($GITHUB_OUTPUT as a dict, the summary, what it printed). `first`: folders put
        before everything else on PATH (a stand-in `date`)."""
        out, summary = self.tmp / "out.txt", self.tmp / "summary.md"
        out.write_text("", encoding="utf-8")
        summary.write_text("", encoding="utf-8")
        path = os.pathsep.join([*(first or []), str(shim_bin(self.tmp)), os.environ.get("PATH", "")])
        r = run_bash(self.bash, self.script, {"SITE": site, "GITHUB_OUTPUT": str(out), "GITHUB_STEP_SUMMARY": str(summary),
                                              "PATH": path, **(env or {})})
        self.assertEqual(r.returncode, 0, r.stderr)
        return outputs(out), summary.read_text(encoding="utf-8"), r.stdout

    def look(self, site: str) -> tuple[str, str, str]:
        got, summary, log = self.look_at(site)
        return got.get("done", ""), summary, log

    def test_same_answer_as_is_done(self):
        now = datetime.now(timezone.utc)
        t = now.astimezone(CHICAGO).date()
        today, yesterday = t.isoformat(), (t - timedelta(days=1)).isoformat()
        built = iso(now - timedelta(minutes=3))
        variants = {
            "done": {"v": 1, "built": built, "day": today, "tz": "America/Chicago", "quotes": {"gv": today, "lv": today}},
            "yesterday": {"v": 1, "built": built, "day": yesterday, "quotes": {"gv": yesterday, "lv": yesterday}},
            "old La Viña quote": {"v": 1, "built": built, "day": today, "quotes": {"gv": today, "lv": yesterday}},
            "no quotes": {"v": 1, "built": built, "day": today, "quotes": {}},
            "old day, new quotes": {"v": 1, "built": built, "day": yesterday, "quotes": {"gv": today, "lv": today}},
            "missing": None,
            "garbage": "{ not json",
            "a list": "[1, 2]",
        }
        for name, v in variants.items():
            with self.subTest(variant=name):
                self.server.body = v if v is None or isinstance(v, str) else json.dumps(v)
                done, summary, _log = self.look(self.server.url)
                parsed = v if isinstance(v, dict) else None
                self.assertIn(done, ("true", "false"))
                self.assertEqual(done == "true", MC.is_done(parsed, today))
                if done == "true":
                    self.assertRegex(summary, r"Nothing to do: today's update \(built \d{1,2}:\d\d [AP]M C[DS]T, with today's "
                                              r"Grapevine and La Viña quotes\) is on the site\.")
                else:
                    self.assertEqual(summary, "")
        self.assertEqual(self.look("")[0], "false", "no site address: the next job looks closer")
        # an address that forwards (github.io → the custom domain, http:// → https://) is followed
        self.server.body = json.dumps(variants["done"])
        self.assertEqual(self.look(self.server.url + "/old")[0], "true")

    def test_the_full_update_rule_is_full_run_reason(self):
        # The same build.json at fixed moments (a stand-in `date` answers FAKE_NOW unless it is asked about
        # another time): "full" says what full_run_reason() says — the 1st of the month before any full
        # update that day (in daylight saving time and in winter), 30 hours without one, and nothing when
        # the time is not known or not a time.
        real = subprocess.run([self.bash, "-c", "command -v date"], capture_output=True, text=True).stdout.strip()
        fake = self.tmp / "fake"
        fake.mkdir()
        (fake / "date").write_text('#!/usr/bin/env bash\n'
                                   'for a in "$@"; do case "$a" in -d|--date|--date=*) exec "$REAL_DATE" "$@";; esac; done\n'
                                   'exec "$REAL_DATE" -d "@${FAKE_NOW}" "$@"\n', encoding="utf-8", newline="\n")
        (fake / "date").chmod(0o755)
        first, oct3 = datetime(2026, 10, 1, 9, 30, tzinfo=timezone.utc), datetime(2026, 10, 3, 9, 30, tzinfo=timezone.utc)
        nov1, dec1 = datetime(2026, 11, 1, 6, 30, tzinfo=timezone.utc), datetime(2026, 12, 1, 11, 0, tzinfo=timezone.utc)
        cases = [
            (first, "2026-09-30T19:00:00Z", "the 1st of the month"),       # 4:30 AM CDT; the last one yesterday
            (first, "2026-10-01T06:00:00Z", ""),                           # … 1 AM that day: done
            (oct3, "2026-10-01T17:30:00Z", "no full update for 40 hours"),
            (oct3, "2026-10-02T23:30:00Z", ""),                            # 10 hours
            (nov1, "2026-11-01T04:30:00Z", "the 1st of the month"),       # 1:30 AM CDT, the night daylight saving ends
            (nov1, "2026-11-01T05:30:00Z", ""),                            # 12:30 AM CDT that day
            (dec1, "2026-12-01T05:30:00Z", "the 1st of the month"),       # 5 AM CST; 11:30 PM CST the day before
            (dec1, "2026-12-01T06:30:00Z", ""),                            # 12:30 AM CST that day
            (oct3, None, ""),                                              # not known
            (first, "soon", ""),                                           # not a time
        ]
        for now, full, want in cases:
            with self.subTest(now=iso(now), full=full):
                t = now.astimezone(CHICAGO).date().isoformat()
                doc = {"v": 1, "built": iso(now - timedelta(minutes=5)), "day": t, "quotes": {"gv": t, "lv": t}}
                if full is not None:
                    doc["full"] = full
                self.server.body = json.dumps(doc)
                got, summary, _log = self.look_at(self.server.url, {"FAKE_NOW": str(int(now.timestamp())), "REAL_DATE": real},
                                                  [str(fake)])
                self.assertEqual(MC.full_run_reason(MC.parse_time(full), now, CHICAGO), want)
                self.assertEqual((got.get("done"), got.get("full")), ("true", want))
                if want:
                    self.assertIn(f"is on the site; the full daily update is due ({want}) — the next job starts it.", summary)
                else:
                    self.assertIn("Nothing to do: today's update", summary)


    def test_the_wait_for_the_morning_window(self):
        # A scheduled run up to WAIT_MAX (5 h 45 min) before 2:00 AM Central waits until then; at fixed moments (the
        # stand-in `date`), in winter (CST) and summer (CDT).
        real = subprocess.run([self.bash, "-c", "command -v date"], capture_output=True, text=True).stdout.strip()
        fake = self.tmp / "fake"
        fake.mkdir(exist_ok=True)
        (fake / "date").write_text('#!/usr/bin/env bash\n'
                                   'for a in "$@"; do case "$a" in -d|--date|--date=*) exec "$REAL_DATE" "$@";; esac; done\n'
                                   'exec "$REAL_DATE" -d "@${FAKE_NOW}" "$@"\n', encoding="utf-8", newline="\n")
        (fake / "date").chmod(0o755)
        u = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))  # noqa: E731
        cases = [
            # (now, event, the live site's day/quotes are today's, the wait in seconds or "")
            (u("2026-11-26T03:38:00Z"), "schedule", True, 4 * 3600 + 22 * 60),    # 9:38 PM CST → 2:00 AM CST
            (u("2026-11-26T02:10:00Z"), "schedule", True, ""),                     # 8:10 PM CST: more than 5 h 45 min
            (u("2026-11-26T02:15:00Z"), "schedule", True, 20700),                  # 8:15 PM CST: just 5 h 45 min
            (u("2026-11-26T02:30:00Z"), "schedule", True, 5 * 3600 + 30 * 60),     # 8:30 PM CST
            (u("2026-11-24T06:58:00Z"), "schedule", False, 62 * 60),               # 12:58 AM CST, new day not up yet
            (u("2026-11-24T06:58:00Z"), "schedule", True, ""),                     # … but already done (quote out early)
            (u("2026-11-26T08:00:00Z"), "schedule", False, ""),                    # 2:00 AM CST: the window is open
            (u("2026-11-26T15:00:00Z"), "schedule", True, ""),                     # 9 AM CST: tomorrow's is 17 h away
            (u("2026-11-26T03:38:00Z"), "workflow_dispatch", True, ""),            # Run workflow (a person, the alarm)
            (u("2026-07-02T03:00:00Z"), "schedule", True, 4 * 3600),               # 10 PM CDT → 2:00 AM CDT
            # the day clocks spring forward (2027-03-14) has no 2:00 AM in Central time: its window opens at 08:00
            # UTC (3:00 AM CDT), as morning_check.py's does — and the step never fails (it runs under bash -e)
            (u("2027-03-13T09:00:00Z"), "schedule", False, ""),                    # 3 AM CST on the 13th: 23 h ahead
            (u("2027-03-14T03:00:00Z"), "schedule", True, 5 * 3600),               # 9 PM CST on the 13th → 08:00 UTC
            (u("2027-03-14T07:00:00Z"), "schedule", False, 3600),                  # 1 AM CST on the 14th → 08:00 UTC
            (u("2027-03-14T09:00:00Z"), "schedule", False, ""),                    # 4 AM CDT: open
            (u("2027-03-13T03:00:00Z"), "schedule", True, 5 * 3600),               # the night before: 08:00 UTC too
            # the day clocks fall back (2026-11-01): 2:00 AM CST comes once, after 1 AM has come twice
            (u("2026-11-01T03:00:00Z"), "schedule", True, 5 * 3600),               # 10 PM CDT on Oct 31 → 08:00 UTC
        ]
        for now, event, done, want in cases:
            with self.subTest(now=iso(now), event=event, done=done):
                t = now.astimezone(CHICAGO).date().isoformat()
                q = t if done else (now.astimezone(CHICAGO).date() - timedelta(days=1)).isoformat()
                self.server.body = json.dumps({"v": 1, "built": iso(now - timedelta(minutes=5)), "day": q,
                                               "quotes": {"gv": q, "lv": q}, "full": iso(now - timedelta(hours=3))})
                got, summary, _log = self.look_at(self.server.url, {"FAKE_NOW": str(int(now.timestamp())), "REAL_DATE": real,
                                                                    "EVENT": event, "WINDOW_OPENS": "02:00",
                                                                    "WAIT_MAX": "20700", "GH_TOKEN": ""}, [str(fake)])
                self.assertEqual(got.get("wait"), str(want))
                if want:
                    until = datetime.fromtimestamp(int(got["until"]), timezone.utc)
                    self.assertEqual(until, now + timedelta(seconds=want))
                    # the very moment the Morning check starts asking the magazines (its window, WINDOW_BEFORE)
                    day = until.astimezone(CHICAGO).date()
                    goal_at = datetime(day.year, day.month, day.day, *MC.GOAL, tzinfo=CHICAGO)
                    self.assertEqual(until, (goal_at - MC.WINDOW_BEFORE).astimezone(timezone.utc))
                    self.assertIn('A scheduled run before the morning: job "wait" waits', summary)
                    self.assertRegex(summary, r"until [23]:00 AM C[DS]T")
                else:
                    self.assertEqual(got.get("until"), "")
                    self.assertNotIn('job "wait"', summary)

    def test_no_wait_when_the_full_update_is_due(self):
        # the next job starts the full daily update now (in the evening of the 1st, or after 30 hours without one):
        # never a wait into the next day, where the rule would no longer say "the 1st of the month" (the waits after
        # midnight, for 2 AM that same day: test_a_wait_after_midnight_when_the_full_update_is_due)
        real = subprocess.run([self.bash, "-c", "command -v date"], capture_output=True, text=True).stdout.strip()
        fake = self.tmp / "fake"
        fake.mkdir(exist_ok=True)
        (fake / "date").write_text('#!/usr/bin/env bash\n'
                                   'for a in "$@"; do case "$a" in -d|--date|--date=*) exec "$REAL_DATE" "$@";; esac; done\n'
                                   'exec "$REAL_DATE" -d "@${FAKE_NOW}" "$@"\n', encoding="utf-8", newline="\n")
        (fake / "date").chmod(0o755)
        for now, full in ((datetime(2026, 12, 2, 3, 30, tzinfo=timezone.utc), "2026-11-30T20:00:00Z"),   # 9:30 PM CST Dec 1
                          (datetime(2026, 11, 26, 3, 38, tzinfo=timezone.utc), "2026-11-24T12:00:00Z")):  # 40 hours ago
            with self.subTest(now=iso(now)):
                d = now.astimezone(CHICAGO).date().isoformat()
                self.server.body = json.dumps({"v": 1, "built": iso(now - timedelta(minutes=5)), "day": d,
                                               "quotes": {"gv": d, "lv": d}, "full": full})
                got, _summary, _log = self.look_at(self.server.url, {"FAKE_NOW": str(int(now.timestamp())), "REAL_DATE": real,
                                                                     "EVENT": "schedule", "WINDOW_OPENS": "02:00",
                                                                     "WAIT_MAX": "20700", "GH_TOKEN": ""}, [str(fake)])
                self.assertNotEqual(got.get("full"), "")
                self.assertEqual((got.get("wait"), got.get("until")), ("", ""))

    def test_a_wait_after_midnight_when_the_full_update_is_due(self):
        # After midnight on the 1st (or 30 hours without a full update) a scheduled run before 2 AM still waits for 2 AM
        # that SAME day: the check then finds the full update still due (full_run_reason) and starts it after the
        # morning's work. Before, such a run neither waited nor started it (too early to ask the magazines).
        real = subprocess.run([self.bash, "-c", "command -v date"], capture_output=True, text=True).stdout.strip()
        fake = self.tmp / "fake"
        fake.mkdir(exist_ok=True)
        (fake / "date").write_text('#!/usr/bin/env bash\n'
                                   'for a in "$@"; do case "$a" in -d|--date|--date=*) exec "$REAL_DATE" "$@";; esac; done\n'
                                   'exec "$REAL_DATE" -d "@${FAKE_NOW}" "$@"\n', encoding="utf-8", newline="\n")
        (fake / "date").chmod(0o755)
        u = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))  # noqa: E731
        cases = [
            # (now, the last full update, the live site's day, its quotes' day, the wait in seconds or "")
            (u("2027-01-01T06:15:00Z"), "2026-12-31T08:00:00Z", "2026-12-31", "2026-12-31", 105 * 60),  # 12:15 AM CST
            (u("2027-01-01T07:25:00Z"), "2026-12-31T08:00:00Z", "2026-12-31", "2026-12-31", 35 * 60),   # 1:25 AM CST
            (u("2027-01-01T07:25:00Z"), "2026-12-31T08:00:00Z", "2027-01-01", "2026-12-31", 35 * 60),   # the new day up
            (u("2026-11-26T06:30:00Z"), "2026-11-24T14:00:00Z", "2026-11-25", "2026-11-25", 90 * 60),   # 40 hours
            # today's update already there (a quote out before 2 AM): no wait — the next job starts it now
            (u("2027-01-01T07:25:00Z"), "2026-12-31T08:00:00Z", "2027-01-01", "2027-01-01", ""),
        ]
        for now, full, day, quotes, want in cases:
            with self.subTest(now=iso(now), day=day, quotes=quotes):
                self.server.body = json.dumps({"v": 1, "built": iso(now - timedelta(minutes=5)), "day": day,
                                               "quotes": {"gv": quotes, "lv": quotes}, "full": full})
                got, summary, _log = self.look_at(self.server.url, {"FAKE_NOW": str(int(now.timestamp())), "REAL_DATE": real,
                                                                    "EVENT": "schedule", "WINDOW_OPENS": "02:00",
                                                                    "WAIT_MAX": "20700", "GH_TOKEN": ""}, [str(fake)])
                why = MC.full_run_reason(MC.parse_time(full), now, CHICAGO)
                self.assertNotEqual(why, "")
                self.assertEqual(got.get("full"), why)
                self.assertEqual(got.get("wait"), str(want))
                if want:
                    until = datetime.fromtimestamp(int(got["until"]), timezone.utc)
                    self.assertEqual(until, now + timedelta(seconds=want))
                    self.assertEqual(until.astimezone(CHICAGO).date(), now.astimezone(CHICAGO).date(), "the same day")
                    # when the wait ends, the check still finds the full update due, and starts it
                    self.assertNotEqual(MC.full_run_reason(MC.parse_time(full), until + timedelta(minutes=1), CHICAGO), "")
                    self.assertIn(f"then the next job does the morning's work and starts the full daily update ({why}).",
                                  summary)
                else:
                    self.assertEqual(got.get("until"), "")
                    self.assertIn(f"the full daily update is due ({why}) — the next job starts it.", summary)

    def test_one_run_waits_for_the_morning(self):
        # another run of this workflow already sleeping in job "wait" brings the morning: this one does not wait too
        # (the runs listed with a stand-in `gh`); when they cannot be listed, it waits as before
        real = subprocess.run([self.bash, "-c", "command -v date"], capture_output=True, text=True).stdout.strip()
        fake = self.tmp / "fake"
        fake.mkdir(exist_ok=True)
        (fake / "date").write_text('#!/usr/bin/env bash\n'
                                   'for a in "$@"; do case "$a" in -d|--date|--date=*) exec "$REAL_DATE" "$@";; esac; done\n'
                                   'exec "$REAL_DATE" -d "@${FAKE_NOW}" "$@"\n', encoding="utf-8", newline="\n")
        (fake / "date").chmod(0o755)
        wf, _on = load_wf("morning.yml")
        wait_job = step_of(wf["jobs"]["look"], "Read the live site's build.json")["env"]["WAIT_JOB"]
        self.assertEqual(wait_job, wf["jobs"]["wait"]["name"])
        (fake / "gh.py").write_text(
            "import json, os, sys\n"
            "path = sys.argv[2]\n"
            "if os.environ.get('FAKE_GH_FAIL'):\n    sys.exit(1)\n"
            "if 'workflows/morning.yml/runs' in path:\n"
            "    print(json.dumps({'workflow_runs': [{'id': 7}, {'id': 99}]}))\n"
            "elif 'runs/7/jobs' in path:\n"
            "    print(json.dumps({'jobs': [{'name': 'Is today', 'status': 'completed'},\n"
            "                               {'name': os.environ['WAIT_JOB'], 'status': os.environ['FAKE_STATUS']}]}))\n"
            "else:\n    sys.exit(3)\n", encoding="utf-8")
        (fake / "gh").write_text(f'#!/usr/bin/env bash\nexec "{Path(sys.executable).as_posix()}" "{(fake / "gh.py").as_posix()}" "$@"\n',
                                 encoding="utf-8", newline="\n")
        (fake / "gh").chmod(0o755)
        now = datetime(2026, 11, 26, 3, 38, tzinfo=timezone.utc)
        d = now.astimezone(CHICAGO).date().isoformat()
        self.server.body = json.dumps({"v": 1, "built": iso(now - timedelta(minutes=5)), "day": d,
                                       "quotes": {"gv": d, "lv": d}, "full": iso(now - timedelta(hours=3))})
        base = {"FAKE_NOW": str(int(now.timestamp())), "REAL_DATE": real, "EVENT": "schedule", "WINDOW_OPENS": "02:00",
                "WAIT_MAX": "20700", "GH_TOKEN": "x", "GITHUB_REPOSITORY": "o/r", "GITHUB_RUN_ID": "99",
                "GITHUB_SERVER_URL": "https://github.com", "WAIT_JOB": wait_job}
        got, summary, _log = self.look_at(self.server.url, {**base, "FAKE_STATUS": "in_progress"}, [str(fake)])
        self.assertEqual((got.get("wait"), got.get("until")), ("", ""))
        self.assertIn("Another scheduled run (https://github.com/o/r/actions/runs/7) is already waiting for the morning", summary)
        self.assertEqual(got.get("skip"), "", "today's update is all there: nothing to skip")
        for extra in ({"FAKE_STATUS": "completed"}, {"FAKE_STATUS": "in_progress", "FAKE_GH_FAIL": "1"}):
            with self.subTest(**extra):
                got, _summary, _log = self.look_at(self.server.url, {**base, **extra}, [str(fake)])
                self.assertEqual(got.get("wait"), str(4 * 3600 + 22 * 60))
                self.assertEqual(got.get("skip"), "")
        # Before 2 AM with today's build live but a quote not today's yet, while another run sleeps: job "update"
        # would only say "too early to ask" (morning_check.py) — skip=true skips it. Not when the live build is still
        # yesterday's (the update job puts the new day up now), not when the full update is due (it starts it), not
        # when no run sleeps (this one waits), and never for Run workflow (a person, the alarm).
        u = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))  # noqa: E731
        early = u("2026-11-28T07:10:00Z")                                   # 1:10 AM CST
        today, yday = "2026-11-28", "2026-11-27"
        cases = [
            # (event, the live day, its quotes, the last full update, sleeping, wait, skip)
            ("schedule", today, yday, iso(early - timedelta(hours=3)), "in_progress", "", "true"),
            ("schedule", yday, yday, iso(early - timedelta(hours=3)), "in_progress", "", ""),
            ("schedule", today, yday, iso(early - timedelta(hours=40)), "in_progress", "", ""),
            ("schedule", today, yday, iso(early - timedelta(hours=3)), "completed", str(50 * 60), ""),
            ("workflow_dispatch", today, yday, iso(early - timedelta(hours=3)), "in_progress", "", ""),
        ]
        for event, day, quotes, full, status, want_wait, want_skip in cases:
            with self.subTest(event=event, day=day, full=full, status=status):
                self.server.body = json.dumps({"v": 1, "built": iso(early - timedelta(minutes=5)), "day": day,
                                               "quotes": {"gv": quotes, "lv": today}, "full": full})
                got, summary, _log = self.look_at(self.server.url, {**base, "EVENT": event, "FAKE_NOW": str(int(early.timestamp())),
                                                                    "FAKE_STATUS": status}, [str(fake)])
                self.assertEqual((got.get("done"), got.get("wait"), got.get("skip")), ("false", want_wait, want_skip))
                if want_skip:
                    self.assertIn("it is too early to ask the magazines for the quote: that run asks them from 2:00 AM CST", summary)
                    self.assertTrue(MC.is_done({"day": day, "quotes": {"gv": quotes, "lv": today}}, today) is False)


# --------------------------------------------------------------------------- the tidy job (bash + a stand-in gh)
FAKE_GH = """
import json, os, sys
world = json.load(open(os.environ["FAKE_GH_WORLD"], encoding="utf-8"))
args = sys.argv[1:]
with open(os.environ["FAKE_GH_LOG"], "a", encoding="utf-8") as log:
    log.write(json.dumps(args) + "\\n")
if args[:1] != ["api"]:
    sys.exit(2)
method = args[args.index("-X") + 1] if "-X" in args else "GET"
path = [a for a in args[1:] if a.startswith("repos/")][0]
if method == "DELETE":
    rid = int(path.rsplit("/", 1)[1])
    if rid in world.get("fail_delete", []):
        sys.stderr.write("HTTP 403: Resource not accessible\\n")
        sys.exit(1)
    sys.exit(0)
if "/actions/workflows/" in path:
    if world.get("fail_list"):
        sys.stderr.write("HTTP 500: Server Error\\n")
        sys.exit(1)
    print(json.dumps({"total_count": len(world["runs"]), "workflow_runs": world["runs"]}))
    sys.exit(0)
if path.split("?")[0].endswith("/jobs"):
    rid = path.split("/actions/runs/")[1].split("/")[0]
    if int(rid) in world.get("fail_jobs", []):
        sys.stderr.write("HTTP 502: Bad Gateway\\n")
        sys.exit(1)
    print(json.dumps({"jobs": world["jobs"].get(rid, [])}))
    sys.exit(0)
sys.exit(3)
"""


class Tidy(unittest.TestCase):
    """morning.yml's "tidy" job against a stand-in `gh` that serves a list of runs and records every call."""

    def setUp(self):
        self.bash = bash_path()
        if not self.bash or not shutil.which("jq"):
            self.skipTest("needs bash and jq (the GitHub runner has them)")
        wf, _on = load_wf("morning.yml")
        self.step = step_of(wf["jobs"]["tidy"], "Delete this workflow's no-op runs older than a day")
        self.tmp = Path(tempfile.mkdtemp(prefix="gv-tidy-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        (self.tmp / "fake_gh.py").write_text(FAKE_GH, encoding="utf-8")
        gh = self.tmp / "bin" / "gh"
        gh.parent.mkdir()
        gh.write_text(f'#!/usr/bin/env bash\nexec "{Path(sys.executable).as_posix()}" "{(self.tmp / "fake_gh.py").as_posix()}" "$@"\n',
                      encoding="utf-8", newline="\n")
        gh.chmod(0o755)
        self.now = datetime.now(timezone.utc)

    def run_tidy(self, world: dict) -> tuple[list[int], str, list[list[str]]]:
        (self.tmp / "world.json").write_text(json.dumps(world), encoding="utf-8")
        (self.tmp / "log.txt").write_text("", encoding="utf-8")
        env = {k: str(v) for k, v in self.step["env"].items() if k != "GH_TOKEN"}
        env.update(GH_TOKEN="x", GITHUB_REPOSITORY="o/r", RUNNER_TEMP=str(self.tmp),
                   FAKE_GH_WORLD=str(self.tmp / "world.json"), FAKE_GH_LOG=str(self.tmp / "log.txt"),
                   PATH=os.pathsep.join([str(self.tmp / "bin"), str(shim_bin(self.tmp)), os.environ.get("PATH", "")]))
        r = subprocess.run([self.bash, "--noprofile", "--norc", "-eo", "pipefail", "-c", self.step["run"]], cwd=self.tmp,
                           env={**os.environ, **env},
                           capture_output=True, text=True, encoding="utf-8", timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        calls = [json.loads(ln) for ln in (self.tmp / "log.txt").read_text(encoding="utf-8").splitlines() if ln.strip()]
        deleted = [int(c[-1].rsplit("/", 1)[1]) for c in calls if "-X" in c and c[c.index("-X") + 1] == "DELETE"]
        return deleted, r.stdout, calls

    def run_(self, rid: int, hours_ago: float, conclusion: str | None = "success", status: str = "completed") -> dict:
        return {"id": rid, "status": status, "conclusion": conclusion, "created_at": iso(self.now - timedelta(hours=hours_ago))}

    def jobs(self, update: str | None, idle: str | None = None) -> list[dict]:
        """A run's jobs: the update job's conclusion (None: no such job), and — when it ran — how its step
        "Nothing to do" ended (success: the check did nothing; skipped: it did something)."""
        out = [{"name": "Is today's update already on the site?", "conclusion": "success", "steps": []},
               {"name": "Tidy up old runs that had nothing to do", "conclusion": "success", "steps": []}]
        if update is not None:
            steps = [{"name": "Set up job", "conclusion": "success"},
                     {"name": "Start the morning update, follow it, check the live site", "conclusion": "success"}]
            if idle is not None:
                steps.append({"name": self.step["env"]["IDLE_STEP"], "conclusion": idle})
            out.insert(1, {"name": MC.UPDATE_JOB, "conclusion": update, "steps": steps})
        return out

    def test_only_old_green_runs_that_did_nothing(self):
        runs = [self.run_(1, 30), self.run_(2, 30), self.run_(3, 30, "failure"), self.run_(4, 2), self.run_(5, 50),
                self.run_(6, 30), self.run_(7, 30, "cancelled"), self.run_(8, 30, None, "in_progress")]
        jobs = {"1": self.jobs("skipped"), "2": self.jobs("success"), "3": self.jobs("skipped"), "4": self.jobs("skipped"),
                "5": self.jobs("skipped"), "6": self.jobs(None), "7": self.jobs("skipped"), "8": self.jobs("skipped")}
        deleted, log, calls = self.run_tidy({"runs": runs, "jobs": jobs})
        self.assertEqual(sorted(deleted), [1, 5])
        self.assertIn("Deleted 2 Morning check run(s)", log)
        listing = [c for c in calls if any("/actions/workflows/morning.yml/runs?" in a for a in c)]
        self.assertEqual(len(listing), 1)
        self.assertIn("status=success", listing[0][-1])
        self.assertFalse(any("update.yml" in a for c in calls for a in c), "never another workflow's runs")

    def test_checks_that_did_nothing_go_too(self):
        # the update job ran and ended at "Nothing to do" (the update was already there — the full update
        # was due, but another run had it — or it was too early to ask): deleted; the same step skipped (it
        # started, followed or asked something): kept
        runs = [self.run_(1, 30), self.run_(2, 30), self.run_(3, 2)]
        jobs = {"1": self.jobs("success", idle="success"), "2": self.jobs("success", idle="skipped"),
                "3": self.jobs("success", idle="success")}
        deleted, log, _calls = self.run_tidy({"runs": runs, "jobs": jobs})
        self.assertEqual(deleted, [1])
        self.assertIn("Deleted 1 Morning check run(s)", log)

    def test_at_most_fifty(self):
        runs = [self.run_(100 + n, 30 + n / 10) for n in range(55)]
        deleted, log, _calls = self.run_tidy({"runs": runs, "jobs": {str(r["id"]): self.jobs("skipped") for r in runs}})
        self.assertEqual(len(deleted), 50)
        self.assertIn("Deleted 50 Morning check run(s)", log)

    def test_problems_are_only_notices(self):
        deleted, log, _calls = self.run_tidy({"runs": [], "jobs": {}, "fail_list": True})
        self.assertEqual(deleted, [])
        self.assertIn("::notice title=Tidy::Could not list the Morning check's runs, so none were deleted: HTTP 500", log)
        runs = [self.run_(1, 30), self.run_(2, 30)]
        deleted, log, _calls = self.run_tidy({"runs": runs, "jobs": {"1": self.jobs("skipped"), "2": self.jobs("skipped")},
                                              "fail_delete": [1]})
        self.assertIn("::notice title=Tidy::Could not delete run 1 — it stays.", log)
        self.assertIn("Deleted 1 Morning check run(s)", log)
        # a run whose jobs cannot be listed stays — and says so
        deleted, log, _calls = self.run_tidy({"runs": runs, "jobs": {"1": self.jobs("skipped"), "2": self.jobs("skipped")},
                                              "fail_jobs": [2]})
        self.assertEqual(deleted, [1])
        self.assertIn("::notice title=Tidy::Could not look at run 2, so it stays: HTTP 502: Bad Gateway", log)


# --------------------------------------------------------------------------- update.yml
class UpdateWorkflow(unittest.TestCase):
    def setUp(self):
        self.text = (WF / "update.yml").read_text(encoding="utf-8")
        self.wf, self.on = load_wf("update.yml")
        self.sync = self.wf["jobs"]["sync"]

    def bash(self) -> str:
        b = bash_path()
        if not b:
            self.skipTest("needs bash")
        return b

    def test_the_three_schedules_4_hours_early(self):
        # each about 4 hours before the time it is meant for — set for GitHub starting them 4 to 6 hours late (in
        # November 2026 it was 4 to 12; the morning no longer depends on these): the nightly full update (about 5
        # to 8 AM Central), the midday refresh (about noon), the evening one (7 to 9 PM)
        self.assertEqual(self.on["schedule"], [{"cron": "17 7 * * *"}, {"cron": "7 12 * * *"}, {"cron": "7 20 * * *"}])
        for cron in ("17 7 * * *", "7 12 * * *", "7 20 * * *"):
            self.assertIn(f'    - cron: "{cron}"\n', self.text)
        self.assertEqual(len(re.findall(r"(?m)^\s*- cron:", self.text)), 3, "no other cron line")
        for s, (lo, hi) in zip(self.on["schedule"], ((5, 8), (10, 13), (18, 21))):
            minute, hour = s["cron"].split()[:2]
            self.assertNotEqual(minute, "0", "never on the hour (GitHub's busiest minute)")
            for offset in (5, 6):                                 # CDT, CST
                for late in (4, 6):
                    self.assertTrue(lo <= int(hour) + late - offset <= hi, (s["cron"], offset, late))

    def test_the_nightly_full_update_keeps_clear_of_the_morning_alarm(self):
        # The morning alarm starts the morning refresh at 4:30 AM Central; a full update RUNNING then would keep it
        # waiting (one Website update at a time), past the 5:30 goal. In summer (CDT) and in winter (CST — from
        # November 1, 2026): 4 to 6 hours late (8 at worst; in November 2026 GitHub was 8 to 12 hours late, later
        # still — the model below keeps the delay the schedule was set for), the nightly starts after the morning
        # refresh is live (about 4:35); on time, even a long run — the whole 40-minute document search and 40
        # minutes of translation, about 2 hours with setup, tests and publishing (most take 12 to 25 minutes) —
        # ends before 4:30.
        minute, hour = (int(x) for x in self.on["schedule"][0]["cron"].split()[:2])
        longest = timedelta(hours=2)
        for day in (date(2026, 10, 6), date(2027, 1, 12)):                   # CDT, CST
            at = datetime(day.year, day.month, day.day, hour, minute, tzinfo=timezone.utc)
            alarm = datetime(day.year, day.month, day.day, 4, 30, tzinfo=CHICAGO)
            with self.subTest(zone=alarm.tzname()):
                self.assertLess(at + longest, alarm, "on time: done before the alarm")
                for late in (4, 5, 6, 8):
                    start = (at + timedelta(hours=late)).astimezone(CHICAGO)
                    self.assertGreaterEqual(start, alarm + timedelta(minutes=30), (late, start))
                    self.assertLess(start.hour, 11, "and well before the midday refresh")
        # the old time, 06:17 UTC, started at 4:17 AM CST when GitHub was 4 hours late — on top of the alarm
        old = datetime(2027, 1, 12, 6, 17, tzinfo=timezone.utc) + timedelta(hours=4)
        self.assertEqual(old.astimezone(CHICAGO).strftime("%H:%M %Z"), "04:17 CST")

    def test_morning_input_and_run_name(self):
        inputs = self.on["workflow_dispatch"]["inputs"]
        self.assertEqual(list(inputs), ["crawl_minutes", "skip_crawl", "morning"])
        self.assertEqual((inputs["morning"]["type"], inputs["morning"]["default"]), ("boolean", False))
        self.assertIn("Overrides the two fields above", inputs["morning"]["description"])
        # The first branch is the morning refresh's: the check finds the run it started by that title — whoever
        # ticked "morning", whatever else the form says. (tests/test_run_names.py works out every run's title.)
        self.assertTrue(inside(self.wf["run-name"]).strip().startswith(f"inputs.morning && '{MC.MORNING_TITLE}'"))
        for actor, morning in (("github-actions[bot]", "true"), ("a-volunteer", True)):
            self.assertEqual(title(self.wf["run-name"], "workflow_dispatch",
                                   {"crawl_minutes": "120", "skip_crawl": True, "morning": morning}, actor=actor),
                             MC.MORNING_TITLE)

    def plan(self, **env) -> dict:
        """Runs "Decide what to sync" → its outputs (what it printed: self.log). No push payload unless given (and
        never the one of the CI run the tests run in, nor its commit)."""
        tmp = Path(tempfile.mkdtemp(prefix="gv-plan-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        out = tmp / "out.txt"
        out.write_text("", encoding="utf-8")
        # (and never this checkout's own data/state/sources-seen.json: the bot commits one — git would fetch from it)
        base = {"EVENT": "workflow_dispatch", "SCHEDULE": "", "INPUT_MINUTES": "", "INPUT_SKIP": "", "INPUT_MORNING": "",
                "GITHUB_OUTPUT": str(out), "RUNNER_TEMP": str(tmp), "GITHUB_EVENT_PATH": "", "GITHUB_SHA": "",
                "GV_SOURCES_SEEN": str(tmp / "sources-seen.json")}
        r = run_bash(self.bash(), step_run(self.sync, "Decide what to sync"), {**base, **env})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.log = r.stdout
        return outputs(out)

    def test_plan_step(self):
        from scripts.sync.common import load_config
        v = ((load_config().get("sources") or {}).get("crawler") or {}).get("minutes_per_run")
        daily = 40 if v in (None, "") else max(0, int(float(v)))
        translate = min(40, max(10, 345 - daily - 35))

        def core(**env) -> dict:
            t0 = datetime.now(timezone.utc).replace(microsecond=0)
            got = self.plan(**env)
            # every run says the daily search setting (the run summary's), and only a push adds sources (or has a
            # commit to record)
            self.assertEqual((got.pop("daily_minutes"), got.pop("also"), got.pop("also_why"), got.pop("processed")),
                             (str(daily), "", "", ""))
            # … and when it started to sync, written like common.now_iso() (the writers archive's imported_at)
            started = got.pop("started")
            self.assertRegex(started, r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
            self.assertTrue(t0 <= datetime.fromisoformat(started.replace("Z", "+00:00")) <= datetime.now(timezone.utc))
            return got
        quick = {"mode": "quick", "minutes": "0", "translate": "40", "budget": "90"}
        self.assertEqual(core(INPUT_MORNING="true"), {"mode": "morning", "minutes": "0", "translate": "5", "budget": "20"})
        # "morning" wins over the two other fields
        self.assertEqual(core(INPUT_MORNING="true", INPUT_SKIP="true", INPUT_MINUTES="120")["mode"], "morning")
        # only the nightly schedule is a full run: the midday and evening ones — and any other — are quick
        self.assertEqual(core(EVENT="schedule", SCHEDULE="17 7 * * *"),
                         {"mode": "crawl", "minutes": str(daily), "translate": str(translate),
                          "budget": str(min(345, daily + 30 + translate + 20))})
        for cron in ("7 12 * * *", "7 20 * * *", "5 3 * * *", "17 6 * * *", ""):
            with self.subTest(schedule=cron):
                self.assertEqual(core(EVENT="schedule", SCHEDULE=cron), quick)
        self.assertIn("Sync plan: event=schedule mode=quick", self.log)
        self.assertEqual(core(EVENT="push"), quick)
        self.assertEqual(core(INPUT_SKIP="true"), quick)
        self.assertEqual(core(INPUT_MINUTES="25")["minutes"], "25")
        self.assertEqual(core(INPUT_MORNING="false")["mode"], "crawl")
        self.assertEqual(core(INPUT_MINUTES="0")["minutes"], "0")

    def test_a_push_also_runs_the_sources_whose_input_it_changed(self):
        # scripts/ops/push_modules.py (tests/test_push_modules.py) finds the push's files — from git, the payload's own
        # lists when git cannot say —; the plan passes its answer on. No commit before the push here (000…0, a new
        # branch): git is not asked, offline
        tmp = Path(tempfile.mkdtemp(prefix="gv-push-plan-"))
        self.addCleanup(shutil.rmtree, tmp, True)

        def payload(name: str, *files: str) -> str:
            (tmp / name).write_text(json.dumps({"before": "0" * 40, "commits": [
                {"added": [], "removed": [], "modified": list(files)}]}), encoding="utf-8")
            return str(tmp / name)
        both = payload("both.json", "content/instagram.yml", "data/geo/texas_places.json", "src/pages/index.njk")
        got = self.plan(EVENT="push", GITHUB_EVENT_PATH=both)
        self.assertEqual((got["mode"], got["also"]), ("quick", "instagram,meetings"))
        self.assertEqual(got["also_why"], "instagram (content/instagram.yml); meetings (data/geo/texas_places.json)")
        self.assertIn("Also run for this push: instagram (content/instagram.yml); meetings", self.log)
        self.assertIn("mode=quick crawl=0 min, translation ≤ 40 min, step budget 90 min, also instagram,meetings", self.log)
        self.assertIn("::notice title=Push run::Could not compare this push in git — there is no commit before it "
                      "(a new branch) —, so the files its event file lists were used.", self.log)
        self.assertEqual(got["processed"], "", "git did not say: no commit to record")
        # GitHub's own event file for a run names no files per commit: without git's answer, nothing — and a notice
        (tmp / "actions.json").write_text(json.dumps({"before": "0" * 40, "after": "c" * 40, "commits": [
            {"id": "c" * 40, "message": "Edit content/instagram.yml", "distinct": True}]}), encoding="utf-8")
        got = self.plan(EVENT="push", GITHUB_EVENT_PATH=str(tmp / "actions.json"))
        self.assertEqual((got["mode"], got["also"], got["also_why"]), ("quick", "", ""))
        self.assertIn("::notice title=Push run::Could not tell which files this push changed — there is no commit "
                      "before it (a new branch) —, so no other source was added for it", self.log)
        # config/site.yml, but no earlier copy to compare with (no commit before the push): a notice, nothing added
        got = self.plan(EVENT="push", GITHUB_EVENT_PATH=payload("config.json", "config/site.yml"))
        self.assertEqual((got["mode"], got["also"], got["also_why"]), ("quick", "", ""))
        self.assertIn("::notice title=Push run::config/site.yml changed, but its copy from before the push could not "
                      "be read", self.log)
        # a push that changes nothing they read, and any run that is not a push (no SEEN here: nothing owed)
        self.assertEqual(self.plan(EVENT="push", GITHUB_EVENT_PATH=payload("site.json", "src/pages/index.njk"))["also"], "")
        for env in ({"EVENT": "schedule", "SCHEDULE": "7 12 * * *"}, {"INPUT_SKIP": "true"}, {"INPUT_MORNING": "true"}, {}):
            with self.subTest(**env):
                self.assertEqual(self.plan(GITHUB_EVENT_PATH=both, **env)["also"], "")
        # (round 39, P6-4) the other QUICK runs — midday, evening, a quick refresh by hand — ask what is owed since SEEN
        # (--since-seen: tests/test_push_modules.py Owed), never the push's event file; the morning refresh and a full
        # update never ask
        for env, asks in (({"EVENT": "schedule", "SCHEDULE": "7 12 * * *"}, True), ({"EVENT": "schedule", "SCHEDULE": "7 20 * * *"}, True),
                          ({"INPUT_SKIP": "true"}, True), ({"INPUT_MORNING": "true"}, False), ({}, False),
                          ({"EVENT": "schedule", "SCHEDULE": "17 7 * * *"}, False)):
            with self.subTest(asks=asks, **env):
                self.plan(GITHUB_EVENT_PATH=both, **env)
                self.assertEqual("ran with is known yet" in self.log, asks, self.log)
        run = step_run(self.sync, "Decide what to sync")
        self.assertIn('elif [ "$mode" = "quick" ]; then\n  python -m scripts.ops.push_modules --since-seen '
                      '--output "$push_out"', run)
        if shutil.which("git"):
            head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
            if head:
                # SEEN is this checkout's own commit: nothing owed (git compares nothing, fetches nothing)
                seen = tmp / "seen-head.json"
                seen.write_text(json.dumps({"commit": head, "by": "push", "recorded": "2026-11-28T00:00:00Z"}), encoding="utf-8")
                got = self.plan(EVENT="schedule", SCHEDULE="7 20 * * *", GV_SOURCES_SEEN=str(seen))
                self.assertEqual((got["mode"], got["also"], got["processed"]), ("quick", "", ""))
                self.assertIn(f"have run with this commit ({head[:7]}): none is owed", self.log)

    def test_the_commit_the_full_update_sources_ran_with_is_recorded(self):
        # data/state/sources-seen.json (scripts/ops/push_modules.py SEEN): after a full update its checkout, after a
        # push run the push's last commit (the plan's `processed`), since round 39 after a midday / evening / quick
        # refresh that ran sources it owed its own commit — only when the sync step ended well, never after the morning
        # refresh or a refresh that owed nothing (`processed` empty). Committed with the data.
        st = step_of(self.sync, "Remember the commit the full-update sources ran with")
        self.assertEqual(st["if"], "${{ steps.sync.outcome == 'success' && (steps.plan.outputs.mode == 'crawl' || "
                                   "steps.plan.outputs.processed != '') }}")
        self.assertEqual(st["env"], {"MODE": "${{ steps.plan.outputs.mode }}", "PROCESSED": "${{ steps.plan.outputs.processed }}",
                                     "EVENT": "${{ github.event_name }}"})
        names = [s.get("name") for s in self.sync["steps"]]
        self.assertEqual(names.index(st["name"]), names.index("Sync sources and translate") + 1)
        self.assertLess(names.index(st["name"]), names.index("Commit refreshed data"))
        self.assertIn("data/state", step_run(self.sync, "Commit refreshed data"), "committed with the data")
        self.assertIn('echo "processed=$processed"', step_run(self.sync, "Decide what to sync"))
        if not shutil.which("git"):
            self.skipTest("needs git")
        tmp = Path(tempfile.mkdtemp(prefix="gv-seen-step-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        seen = tmp / "sources-seen.json"
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
        if head.returncode != 0:
            self.skipTest("not a git checkout")
        for mode, event, processed, want, by in (("crawl", "schedule", "", head.stdout.strip(), "full update"),
                                                 ("quick", "push", "c" * 40, "c" * 40, "push"),
                                                 ("quick", "schedule", "d" * 40, "d" * 40, "quick refresh")):
            with self.subTest(mode=mode, event=event):
                r = run_bash(self.bash(), st["run"], {"MODE": mode, "EVENT": event, "PROCESSED": processed,
                                                      "GV_SOURCES_SEEN": str(seen)})
                self.assertEqual(r.returncode, 0, r.stderr)
                doc = json.loads(seen.read_text(encoding="utf-8"))
                self.assertEqual((doc["commit"], doc["by"]), (want, by))

    def test_each_kind_of_run_does_what_its_title_says(self):
        # the run-name (worked out by tests/test_run_names.py) and "Decide what to sync" see the same run: a full
        # update's title ↔ mode crawl (no search when it says so), a refresh's ↔ quick, the morning title ↔ morning
        for what, run, want in update_cases(*[s["cron"] for s in self.on["schedule"]]):
            with self.subTest(run=what):
                self.assertEqual(title(self.wf["run-name"], **run), want)
                inputs = run.get("inputs") or {}
                got = self.plan(EVENT=run["event"], SCHEDULE=run.get("schedule") or "",
                                INPUT_MINUTES=str(inputs.get("crawl_minutes") or ""),
                                INPUT_SKIP=str(inputs.get("skip_crawl", "")).lower(),
                                INPUT_MORNING=str(inputs.get("morning", "")).lower())
                self.assertEqual(got["mode"], "morning" if want == MC.MORNING_TITLE else "crawl" if MC.is_full_title(want)
                                 else "quick")
                if "without the document search" in want:
                    self.assertEqual(got["minutes"], "0")

    def test_sync_step_flags(self):
        st = step_of(self.sync, "Sync sources and translate")
        self.assertEqual(st["id"], "sync")
        self.assertEqual(st["env"]["ALSO"], "${{ steps.plan.outputs.also }}")
        block = re.search(r'(case "\$MODE" in\n.*?\nesac\n.*?args\+=\(--also "\$ALSO"\); fi\n)', st["run"], re.S).group(1)
        for mode, also, want in (("morning", "", "--morning"), ("quick", "", "--quick"), ("crawl", "", "--crawl-minutes 40"),
                                 ("quick", "instagram,meetings", "--quick --also instagram,meetings"),
                                 ("crawl", "instagram", "--crawl-minutes 40"), ("morning", "instagram", "--morning")):
            r = run_bash(self.bash(), block + 'echo "${args[*]}"\n', {"MODE": mode, "MINUTES": "40", "ALSO": also})
            self.assertEqual(r.stdout.strip(), want, (mode, also))

    def test_commit_messages(self):
        run = step_run(self.sync, "Commit refreshed data")
        block = re.search(r'(archive=""\n.*?)\ngit commit -q -m "\$msg"', run, re.S).group(1)
        self.assertIn('"${SCHEDULE:-}" = "7 20 * * *"', block)
        tmp = Path(tempfile.mkdtemp(prefix="gv-commit-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        raw = tmp / "data" / "raw" / "writers_archive.json"
        raw.parent.mkdir(parents=True)

        def msg(archive: dict | str | None = None, **env) -> str:
            if archive is None:
                raw.unlink(missing_ok=True)
            else:
                raw.write_text(archive if isinstance(archive, str) else json.dumps(archive), encoding="utf-8")
            base = {"EVENT": "", "SCHEDULE": "", "MODE": "", "STARTED": ""}
            r = run_bash(self.bash(), block + '\necho "$msg"\n', {**base, **env}, cwd=tmp)
            self.assertEqual(r.returncode, 0, r.stderr)
            out = r.stdout.strip()
            self.assertRegex(out, r" \d{4}-\d{2}-\d{2} \[skip ci\]$")
            return re.sub(r" \d{4}-\d{2}-\d{2} \[skip ci\]$", "", out)
        self.assertEqual(msg(EVENT="push", MODE="quick"), "chore(data): content sync after settings/content change")
        # (no data/site/quote.json here: no quote to name — tests below)
        self.assertEqual(msg(EVENT="workflow_dispatch", MODE="morning"), "chore(data): morning refresh")
        self.assertEqual(msg(EVENT="schedule", SCHEDULE="7 12 * * *", MODE="quick"), "chore(data): midday refresh")
        self.assertEqual(msg(EVENT="schedule", SCHEDULE="5 3 * * *", MODE="quick"), "chore(data): midday refresh")
        self.assertEqual(msg(EVENT="schedule", SCHEDULE="7 20 * * *", MODE="quick"), "chore(data): evening refresh")
        self.assertEqual(msg(EVENT="schedule", SCHEDULE="17 7 * * *", MODE="crawl"), "chore(data): daily content sync")
        self.assertEqual(msg(EVENT="workflow_dispatch", MODE="crawl"), "chore(data): daily content sync")
        self.assertEqual(msg(EVENT="workflow_dispatch", MODE="quick"), "chore(data): quick refresh")
        # A new file of the writers archive taken in by THIS run (its imported_at not older than the run's start,
        # STARTED): said before the date — whatever `ok` says, as one magazine's file can be turned down while the
        # other's is taken in; never for a file taken in by an earlier run.
        start, earlier, now = "2026-11-05T12:00:00Z", "2026-11-04T12:07:41Z", "2026-11-05T12:03:10Z"

        def archive(ok: bool, changed: bool, *imported: str) -> dict:
            files = {pub: {"name": f"{pub}.csv", "imported_at": at} for pub, at in zip(("gv", "lv"), imported)}
            return {"ok": ok, "stats": {"changed": changed}, "files": files}
        new = archive(True, True, now, earlier)
        self.assertEqual(msg(new, EVENT="push", MODE="quick", STARTED=start),
                         "chore(data): content sync after settings/content change + writers archive")
        self.assertEqual(msg(new, EVENT="schedule", SCHEDULE="17 7 * * *", MODE="crawl", STARTED=start),
                         "chore(data): daily content sync + writers archive")
        self.assertEqual(msg(new, EVENT="workflow_dispatch", MODE="morning", STARTED=start),
                         "chore(data): morning refresh + writers archive")
        for what, taken in (("the Grapevine file turned down (cut off), La Viña's new one taken in",
                             archive(False, True, earlier, now)),
                            ("a time written without its zone (UTC)", archive(True, True, "2026-11-05T12:03:10"))):
            with self.subTest(what):
                self.assertEqual(msg(taken, EVENT="push", MODE="quick", STARTED=start),
                                 "chore(data): content sync after settings/content change + writers archive")
        for what, same, started in (
                ("the same files", archive(True, False, earlier, earlier), start),
                ("the source crashed: the last run's stats are kept", archive(False, True, earlier), start),
                ("a run stopped before the archive: the last run's file", archive(True, True, earlier), start),
                ("no start time (the plan step did not finish)", new, ""),
                ("no file named", {"ok": True, "stats": {"changed": True}}, start),
                ("an imported_at that is not a time", archive(True, True, "soon"), start),
                ("not JSON", "{ not json", start), ("no data/raw file", None, start)):
            with self.subTest(what):
                self.assertEqual(msg(same, EVENT="schedule", SCHEDULE="7 20 * * *", MODE="quick", STARTED=started),
                                 "chore(data): evening refresh")
        env = step_of(self.sync, "Commit refreshed data")["env"]
        self.assertEqual(env["MODE"], "${{ steps.plan.outputs.mode }}")
        self.assertEqual(env["STARTED"], "${{ steps.plan.outputs.started }}")

    def test_the_morning_commit_names_the_days_of_its_quotes(self):
        # The morning refresh's commit says the day of each daily quote it brings — a magazine whose quote in
        # data/site/quote.json has another day than in the last commit —, never the run's day as if it were the
        # quotes' (on October 5 a title said "with the daily quote 2026-10-05" for the quotes of October 4); no new
        # quote: just "morning refresh". The run's own date stays the message's end, as in every data commit.
        if not shutil.which("git"):
            self.skipTest("needs git")
        run = step_run(self.sync, "Commit refreshed data")
        block = re.search(r'(archive=""\n.*?)\ngit commit -q -m "\$msg"', run, re.S).group(1)
        tmp = Path(tempfile.mkdtemp(prefix="gv-quote-commit-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "no-settings").write_text("", encoding="utf-8")
        repo = tmp / "repo"
        quote = repo / "data" / "site" / "quote.json"
        quote.parent.mkdir(parents=True)
        git_env = {"GIT_CONFIG_GLOBAL": str(tmp / "no-settings"), "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0",
                   "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.org", "GIT_COMMITTER_NAME": "Test",
                   "GIT_COMMITTER_EMAIL": "test@example.org", "PYTHONIOENCODING": "utf-8"}

        def git(*args: str) -> None:
            r = subprocess.run(["git", *args], cwd=repo, env={**os.environ, **git_env}, capture_output=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)

        def quotes(gv: str | None, lv: str | None) -> str:
            return json.dumps({"items": [{"pub": p, "date": d, "text": "…"} for p, d in (("gv", gv), ("lv", lv)) if d]})

        def msg(text: str | None, mode: str = "morning", event: str = "workflow_dispatch") -> str:
            if text is None:
                quote.unlink(missing_ok=True)
            else:
                quote.write_text(text, encoding="utf-8")
            env = {"EVENT": event, "SCHEDULE": "7 20 * * *" if event == "schedule" else "", "MODE": mode, "STARTED": "",
                   **git_env}
            r = run_bash(self.bash(), block + '\necho "$msg"\n', env, cwd=repo)
            self.assertEqual(r.returncode, 0, r.stderr)
            out = r.stdout.strip()
            self.assertRegex(out, r" \d{4}-\d{2}-\d{2} \[skip ci\]$", "the run's date stays the end")
            return re.sub(r" \d{4}-\d{2}-\d{2} \[skip ci\]$", "", out)

        git("init", "-q")
        quote.write_text(quotes("2026-10-04", "2026-10-04"), encoding="utf-8")
        git("add", "-A")
        git("commit", "-q", "-m", "the data of October 4")
        for (gv, lv), want in (
                (("2026-10-04", "2026-10-04"), "chore(data): morning refresh"),        # still October 4's: none new
                (("2026-10-05", "2026-10-05"), "chore(data): morning refresh with the daily quotes of Oct 5"),
                (("2026-10-05", "2026-10-04"), "chore(data): morning refresh with the Grapevine quote of Oct 5"),
                (("2026-10-04", "2026-10-05"), "chore(data): morning refresh with the La Viña quote of Oct 5"),
                (("2026-10-06", "2026-10-05"),
                 "chore(data): morning refresh with the Grapevine quote of Oct 6 and the La Viña quote of Oct 5"),
                (("2026-10-04", None), "chore(data): morning refresh"),                  # a quote gone: nothing new
                ((None, "2026-11-01"), "chore(data): morning refresh with the La Viña quote of Nov 1")):
            with self.subTest(gv=gv, lv=lv):
                self.assertEqual(msg(quotes(gv, lv)), want)
        for what, text in (("no quote file", None), ("not JSON", "{ not json"), ("no items", '{"items": null}'),
                           ("a date that is not one", quotes("soon", "2026-10-04"))):
            with self.subTest(what):
                self.assertEqual(msg(text), "chore(data): morning refresh")
        # only the morning refresh names them
        self.assertEqual(msg(quotes("2026-10-05", "2026-10-05"), "quick", "schedule"), "chore(data): evening refresh")
        # the last commit has no quote file (a new repository): every quote there is counts as new
        git("rm", "-q", "--cached", "data/site/quote.json")
        git("commit", "-q", "-m", "no quotes")
        self.assertEqual(msg(quotes("2026-10-05", "2026-10-05")), "chore(data): morning refresh with the daily quotes of Oct 5")

    def test_build_json_is_checked(self):
        run = step_run(self.wf["jobs"]["build-deploy"], "Check the build")
        self.assertIn('test -s _site/build.json || echo "::warning::build.json is missing — the Morning check cannot see this build."', run)
        check, check_on = load_wf("check.yml")
        self.assertRegex(step_run(check["jobs"]["build"], "Check the build"),
                         r'test -s _site/build\.json \|\| \{ echo "::error::[^"]+"; exit 1; \}')
        self.assertIn(".github/workflows/**", check_on["push"]["paths"])

    def summary(self, status: dict, quote: dict | None, env: dict | None = None) -> tuple[str, str]:
        """Runs "Write run summary" on this status.json (and quote.json) → (the summary, what it printed); the
        `health` it hands the report job → self.health. `env`: the plan step's values (ALSO, …)."""
        step = next(s for s in self.sync["steps"] if s.get("name") == "Write run summary")
        code = step_code(step["run"])
        tmp = Path(tempfile.mkdtemp(prefix="gv-summary-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "data" / "site").mkdir(parents=True)
        (tmp / "data" / "site" / "status.json").write_text(json.dumps(status), encoding="utf-8")
        if quote is not None:
            (tmp / "data" / "site" / "quote.json").write_text(json.dumps(quote), encoding="utf-8")
        (tmp / "script.py").write_text(code, encoding="utf-8")
        full = {k: v for k, v in os.environ.items() if k not in ("ALSO", "ALSO_WHY", "DAILY_MINUTES", "STARTED")}
        full.update(GITHUB_STEP_SUMMARY=str(tmp / "summary.md"), GITHUB_OUTPUT=str(tmp / "out.txt"),
                    PYTHONIOENCODING="utf-8", PYTHONPATH=str(ROOT), **(env or {}))
        r = subprocess.run([sys.executable, str(tmp / "script.py")], cwd=tmp, env=full, capture_output=True, text=True,
                           encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.health = json.loads((tmp / "out.txt").read_text(encoding="utf-8").split("health=", 1)[1])
        return (tmp / "summary.md").read_text(encoding="utf-8"), r.stdout

    def test_run_summary_lists_files_to_fix_scheduled_posts_and_the_quote(self):
        ok = iso(datetime.now(timezone.utc) - timedelta(hours=1))
        bad = [f"bulletin/p{n}.md: the publish date 'soon' is not a date (use YYYY-MM-DD)" for n in range(12)]
        status = {"fixture": False, "sources": [
            {"source": "announcements", "label": "Bulletin (content/bulletin)", "ok": True, "updated": ok, "count": 1,
             "stats": {"errors": bad}},
            {"source": "manual_events", "label": "Events (content/events)", "ok": True, "updated": ok, "count": 2,
             "stats": {"errors": ["events/2027-03-14-a.md: it has no start date (add a line 'start: 2027-03-14')"]}}],
            "scheduled": [{"publish": "2027-02-01", "title": "Spring Assembly sign-ups", "source": "committee",
                           "file": "content/bulletin/spring.md"},
                          {"publish": "2027-02-10", "title": "Inscripciones", "source": "drive",
                           "file": "Inscripciones (desde 2027-02-10)"}]}
        quote = {"items": [{"pub": "gv", "date": "2026-09-29"}, {"pub": "lv", "date": "2026-09-28"}]}
        summary, log = self.summary(status, quote)
        self.assertIn("**Daily quote:** Grapevine Sep 29 · La Viña Sep 28", summary)
        self.assertIn("**Bulletin files to fix** (the rest of the site still updated — fix the file and save it again):", summary)
        self.assertEqual(summary.count("- bulletin/p"), 10, "at most 10 listed")
        self.assertIn("**Event files to fix**", summary)
        self.assertIn("- events/2027-03-14-a.md: it has no start date (add a line 'start: 2027-03-14')", summary)
        self.assertIn("**Scheduled bulletin posts** (not on the site yet):", summary)
        self.assertIn("- 2027-02-01 — Spring Assembly sign-ups (content/bulletin/spring.md)", summary)
        self.assertIn("- 2027-02-10 — Inscripciones (Google Drive: Inscripciones (desde 2027-02-10))", summary)
        self.assertIn("::warning title=Bulletin files to fix::bulletin/p0.md: the publish date 'soon' is not a date", log)
        self.assertIn("::warning title=Event files to fix::events/2027-03-14-a.md", log)
        self.assertIn("::notice title=Scheduled bulletin posts::2 post(s) will appear by themselves on their day — the "
                      "first on 2027-02-01", log)
        # nothing of the kind: none of those lines
        summary, log = self.summary({"fixture": False, "sources": []}, None)
        for bit in ("Daily quote", "files to fix", "Scheduled bulletin posts", "Writers archive", "Reminders", "Also run"):
            self.assertNotIn(bit, summary)
        self.assertNotIn("::warning", log)
        self.assertEqual(self.health["stale"], [])

    def test_a_source_not_checked_for_days(self):
        # A source that still works but that no run has TRIED for 3 days (the nightly update stops before it, or no
        # longer runs it): a warning; for a week: the report issue too. Not a source left alone on purpose — the PDF
        # search while the daily setting is 0 —, one that never ran, or one whose status.json has no `attempted`.
        now = datetime.now(timezone.utc)

        def src(name: str, days: float, ok: bool | None = True, updated: float | None = None) -> dict:
            at = iso(now - timedelta(days=days))
            return {"source": name, "label": name.title(), "ok": ok, "count": 3, "new_7d": 0, "attempted": at,
                    "updated": iso(now - timedelta(days=updated)) if updated is not None else at}
        status = {"fixture": False, "sources": [
            src("youtube", 4.1), src("meetings", 8.2, updated=12), src("quote", 0.1), src("events_external", 2.9),
            src("pdfs", 9), src("drive", 9, ok=False),
            {"source": "writers_archive", "label": "Archive", "ok": None, "updated": None, "attempted": None},
            {"source": "editorial", "label": "Editorial", "ok": True, "updated": iso(now - timedelta(days=30)), "count": 1}]}
        summary, log = self.summary(status, None, {"DAILY_MINUTES": "40"})
        self.assertIn("| Youtube | **NOT CHECKED** | 3 | 0 |", summary)
        self.assertRegex(summary, r"\| Youtube \| \*\*NOT CHECKED\*\* \| 3 \| 0 \| [\d-]+ [\d:]+ \| not checked for 4 days \|")
        self.assertIn("::warning title=Youtube::not checked for 4 days — no run has got to it since", log)
        unchecked = sorted(ln.split("::")[1] for ln in log.splitlines() if "::not checked for" in ln)
        self.assertEqual(unchecked, ["warning title=Meetings", "warning title=Pdfs", "warning title=Youtube"])
        self.assertIn("::warning title=Drive::failed (previous items kept) — no successful update for 9 days", log)
        self.assertIn("| Quote | OK |", summary)
        self.assertIn("| Events_External | OK |", summary)
        stale = {x["source"]: x for x in self.health["stale"]}
        self.assertEqual(sorted(stale), ["drive", "meetings", "pdfs"], "a week or more: reported")
        self.assertEqual((stale["meetings"]["error"], stale["meetings"]["unchecked"], stale["meetings"]["days"]),
                         ("not checked for 8 days", 8, 12), "days: since the last success (the issue's column)")
        self.assertNotIn("unchecked", stale["drive"], "a failing source: the usual report")
        self.assertIn("**Not updating for 7+ days:** Meetings, Pdfs, Drive", summary)
        # the PDF search paused on purpose (sources.crawler.minutes_per_run: 0)
        summary, log = self.summary(status, None, {"DAILY_MINUTES": "0"})
        self.assertIn("| Pdfs | OK |", summary)
        self.assertNotIn("title=Pdfs", log)
        self.assertEqual(sorted(x["source"] for x in self.health["stale"]), ["drive", "meetings"])
        # without the plan step's value (a run whose plan failed): counted like every other source
        self.summary(status, None)
        self.assertIn("pdfs", [x["source"] for x in self.health["stale"]])

    def test_the_writers_archive(self):
        now = datetime.now(timezone.utc)
        ok = iso(now - timedelta(hours=1))
        gv_note = "New archive file used: aagrapevine_archive_2026-11-05.csv (36,120 rows, 822 Texas writers)"
        src = {"source": "writers_archive", "label": "Texas writers archive (content/archive)", "ok": True, "updated": ok,
               "attempted": ok, "count": 1290, "stats": {
                   "files": "aagrapevine_archive_2026-11-05.csv, aalavina_archive_2026-10-04.csv", "rows": 39727,
                   "texas": 1266, "neta65": 378, "changed": True, "notes": [gv_note],
                   "warnings": ["older archive file still in content/archive (it is not used and may be deleted): "
                                "aagrapevine_archive_2026-10-04.csv"]}}
        status = {"fixture": False, "sources": [src], "writers_archive": {
            "files": {"gv": {"name": "aagrapevine_archive_2026-11-05.csv", "name_date": "2026-11-05", "rows": 36120,
                             "texas_rows": 822, "imported_at": ok},
                      "lv": {"name": "aalavina_archive_2026-10-04.csv", "name_date": "2026-10-04", "rows": 3607,
                             "texas_rows": 444, "imported_at": "2026-10-04T18:00:00Z"}},
            "items": 1290, "neta65": 380, "texas": 1290, "csv_only": 1240, "capture_only": 27, "both": 23}}
        # this run (it started to sync two hours ago — STARTED, from the plan step) took in the new Grapevine file
        summary, log = self.summary(status, None, {"STARTED": iso(now - timedelta(hours=2))})
        self.assertIn("**Writers archive** (content/archive → /published/#archive): 1,290 stories by Texas writers on the "
                      "site, 380 of them by Area 65 writers", summary)
        self.assertIn("- Grapevine: aagrapevine_archive_2026-11-05.csv — 36,120 rows, 822 by Texas writers", summary)
        self.assertIn("- La Viña: aalavina_archive_2026-10-04.csv — 3,607 rows, 444 by Texas writers", summary)
        self.assertIn(f"- {gv_note}", summary)
        self.assertIn("::notice title=Writers archive::New archive file used: aagrapevine_archive_2026-11-05.csv", log)
        self.assertIn("- older archive file still in content/archive (it is not used and may be deleted): "
                      "aagrapevine_archive_2026-10-04.csv", summary)
        self.assertNotIn("**Notes**", summary, "its warnings are in its own lines")
        self.assertNotIn("::warning", log)
        # the next run: the same file
        src["stats"]["changed"] = False
        summary, log = self.summary(status, None, {"STARTED": iso(now)})
        self.assertNotIn("New archive file used", summary + log)
        self.assertIn("- older archive file still in content/archive", summary)
        # a file that cannot be used: the line to fix
        src.update(ok=False, error="aagrapevine_archive_2026-12-01.csv has 120 rows, the file used before had 36,120 — "
                                   "it looks cut off, so the older data stays.", stats={**src["stats"], "notes": []})
        summary, log = self.summary(status, None, {"STARTED": iso(now)})
        self.assertIn("- **CSV file to fix** (the older rows stay on the site): "
                      "aagrapevine_archive_2026-12-01.csv has 120 rows", summary)
        self.assertNotIn("New archive file used", summary + log)
        self.assertIn("::warning title=Texas writers archive (content/archive)::aagrapevine_archive_2026-12-01.csv has 120 "
                      "rows", log)
        # … while the same run took in La Viña's new file: that is said too, whatever `ok` says
        lv_note = "New archive file used: aalavina_archive_2026-12-01.csv (3,608 rows, 445 Texas writers)"
        src["stats"] = {**src["stats"], "changed": True, "notes": [lv_note]}
        status["writers_archive"]["files"]["lv"] = {
            "name": "aalavina_archive_2026-12-01.csv", "name_date": "2026-12-01", "rows": 3608, "texas_rows": 445,
            "imported_at": iso(now - timedelta(minutes=5))}
        summary, log = self.summary(status, None, {"STARTED": iso(now - timedelta(minutes=10))})
        self.assertIn("- La Viña: aalavina_archive_2026-12-01.csv — 3,608 rows, 445 by Texas writers", summary)
        self.assertIn(f"- {lv_note}", summary)
        self.assertIn(f"::notice title=Writers archive::{lv_note}", log)
        self.assertIn("- **CSV file to fix** (the older rows stay on the site): aagrapevine_archive_2026-12-01.csv",
                      summary)
        # but never a file an earlier run took in: the source crashed (a crash keeps the last run's stats), the run
        # stopped before the site data were rebuilt (status.json is the last run's), or its start is not known
        later = {"STARTED": iso(now)}
        for what, source, env in (("a crash", {**src, "error": "RuntimeError: boom"}, later),
                                  ("the last run's status.json", {**src, "ok": True, "error": None}, later),
                                  ("no start time", {**src, "ok": True, "error": None}, {})):
            with self.subTest(what):
                summary, log = self.summary({**status, "sources": [source]}, None, env)
                self.assertNotIn("New archive file used", summary + log)
        self.assertIn("- **CSV file to fix** (the older rows stay on the site): RuntimeError: boom",
                      self.summary({**status, "sources": [{**src, "error": "RuntimeError: boom"}]}, None)[0])
        # only the source (a status.json without the archive's block): its lines, without the counts
        summary, _log = self.summary({"fixture": False, "sources": [{**src, "ok": True, "error": None}]}, None)
        self.assertIn("**Writers archive** (content/archive → /published/#archive)\n", summary)

    def test_reminders(self):
        status = {"fixture": False, "sources": [], "reminders": [
            {"id": "carry-tips", "file": "config/carry.yml", "due": "2028-01",
             "message": "config/carry.yml has monthly tips only through 2027-12; the /monthly/ pages look 12 months "
                        "ahead — add tips for the next months."},
            {"id": "assemblies", "file": "content/events", "due": "2027-09-17", "message": "add the next NETA 65 assemblies"},
            {"id": "broken"}]}
        summary, log = self.summary(status, None)
        self.assertIn("**Reminders** (dates in the settings that need a look soon — the site still works):", summary)
        self.assertIn("- config/carry.yml has monthly tips only through 2027-12; the /monthly/ pages look 12 months ahead "
                      "— add tips for the next months. — due 2028-01\n", summary)
        self.assertIn("- add the next NETA 65 assemblies (content/events) — due 2027-09-17\n", summary)
        self.assertIn("::notice title=Reminders::2 dated fact(s)", log)
        summary, log = self.summary({**status, "reminders": []}, None)
        self.assertNotIn("Reminders", summary + log)

    def test_magazine_covers(self):
        # (round 49) status.json covers_watch, rebuilt by this run, which read Drive in full: what a person must do
        # for each cover, one notice (a to-do, not a warning), and the rows handed on to the issue as they are
        now = datetime.now(timezone.utc)
        gv = {"id": "gv:2027-01", "pub": "gv", "key": "2027-01", "magazine": "Grapevine", "label": "January 2027",
              "drive": "missing", "ready": True, "file": "GV_2027-01_January.jpg",
              "folder": "2027-2028_Panel77_GVLV/photos/AAGrapevine_covers/2027", "year_folder": False,
              "picture": "https://www.aagrapevine.org/sites/default/files/2026-12/GV%20JANUARY%2027.jpg",
              "site_gap": False}
        lv = {"id": "lv:2027-01", "pub": "lv", "key": "2027-01", "magazine": "La Viña", "label": "January–February 2027",
              "drive": "found", "ready": True, "file": "LaVina_2027-01_Enero-Febrero.jpg", "site_gap": True,
              "site_reason": "no-portrait", "letter": "https://www.aalavina.org/revista/enerofebrero-2027/del-editor"}
        dec = {**gv, "id": "gv:2026-12", "key": "2026-12", "label": "December 2026", "drive": "found"}
        status = {"fixture": False, "sources": [], "generated": iso(now), "covers_watch": {
            "drive_complete": True, "drive_attempted": iso(now - timedelta(minutes=10)), "unrecognized": 0,
            "issues": [gv, lv, dec]}}
        summary, log = self.summary(status, None, {"STARTED": iso(now - timedelta(minutes=30))})
        self.assertIn("**Magazine covers** (recent issues whose cover is missing from the committee's Drive or from the "
                      "website — the issue *\"A magazine cover is missing\"* says what to do):\n"
                      "- Grapevine — January 2027: not in the committee's Drive yet — save it as GV_2027-01_January.jpg "
                      "in 2027-2028_Panel77_GVLV/photos/AAGrapevine_covers/2027 (create the folder 2027 first) — "
                      "full-size picture: https://www.aagrapevine.org/sites/default/files/2026-12/GV%20JANUARY%2027.jpg\n"
                      "- La Viña — January–February 2027: the website could not read the cover from the editor's letter "
                      "(https://www.aalavina.org/revista/enerofebrero-2027/del-editor)\n", summary)
        self.assertNotIn("December 2026", summary)
        self.assertEqual([ln for ln in log.splitlines() if ln.startswith("::notice title=Magazine cover")],
                         ["::notice title=Magazine cover missing::2 magazine cover(s) need a person — see the run summary "
                          "(the issue \"A magazine cover is missing\" says what to do)."])
        self.assertNotIn("::warning", log)
        self.assertEqual(self.health["covers"], {"checked": True, "unrecognized": 0, "issues": [gv, lv, dec]})
        # just out (less than a day): said, but no notice yet; a year folder already there: nothing to create
        fresh = {**gv, "ready": False, "year_folder": True, "picture": ""}
        summary, log = self.summary({**status, "covers_watch": {**status["covers_watch"], "issues": [fresh, dec]}}, None,
                                    {"STARTED": iso(now - timedelta(minutes=30))})
        self.assertIn("- Grapevine — January 2027: not in the committee's Drive yet — just out (the issue opens if it is "
                      "still missing after a day): save it as GV_2027-01_January.jpg in "
                      "2027-2028_Panel77_GVLV/photos/AAGrapevine_covers/2027 — the magazine's website does not show the "
                      "cover yet\n", summary)
        self.assertNotIn("Magazine cover missing", log)
        # every cover there: one quiet line
        summary, log = self.summary({**status, "covers_watch": {**status["covers_watch"], "issues": [dec]}}, None,
                                    {"STARTED": iso(now - timedelta(minutes=30))})
        self.assertIn("**Magazine covers:** every recent issue's cover is in the committee's Drive (1 checked).", summary)
        self.assertNotIn("Magazine cover missing", log)

    def test_a_pushs_extra_sources(self):
        why = "instagram (content/instagram.yml); weekly_open (config/site.yml: lavina_weekly_open)"
        summary, _log = self.summary({"fixture": False, "sources": []}, None, {"ALSO": "instagram,weekly_open", "ALSO_WHY": why})
        self.assertIn("**Also run for this push** (sources the nightly update reads, whose input this push changed): "
                      + why, summary)
        summary, _log = self.summary({"fixture": False, "sources": []}, None, {"ALSO": "", "ALSO_WHY": ""})
        self.assertNotIn("Also run", summary)
        self.assertEqual(step_of(self.sync, "Write run summary")["env"], {
            "ALSO": "${{ steps.plan.outputs.also }}", "ALSO_WHY": "${{ steps.plan.outputs.also_why }}",
            "DAILY_MINUTES": "${{ steps.plan.outputs.daily_minutes }}", "STARTED": "${{ steps.plan.outputs.started }}",
            "EVENT": "${{ github.event_name }}"})
        # (round 39) the sources a midday / evening / quick refresh owed: said so, not "this push"
        summary, _log = self.summary({"fixture": False, "sources": []}, None,
                                     {"ALSO": "instagram", "ALSO_WHY": "instagram (content/instagram.yml)", "EVENT": "schedule"})
        self.assertIn("**Also run, owed by an earlier change** (sources the nightly update reads, whose input changed "
                      "since they last ran — a push whose own run this one replaced): instagram (content/instagram.yml)", summary)
        self.assertNotIn("for this push", summary)

    def report(self, health: dict) -> list[list[str]]:
        """The report job's script with a stand-in `gh` (no open issue yet) → every gh call it made."""
        code = step_run(self.wf["jobs"]["report"], "Open, update or close the report issue")
        code = step_code(code)
        calls: list[list[str]] = []

        def gh(args, **_kw):
            calls.append(list(args))
            return subprocess.CompletedProcess(args, 0, stdout="[]" if args[1:3] == ["issue", "list"] else "", stderr="")
        env = {"HEALTH": json.dumps(health), "RUN_URL": "https://github.com/o/r/actions/runs/1",
               "REPO_URL": "https://github.com/o/r"}
        with mock.patch.dict(os.environ, env), mock.patch("subprocess.run", gh), redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit):
                exec(compile(code, "report", "exec"), {"__name__": "__main__"})  # noqa: S102 — the workflow's own script
        return calls

    def test_the_report_issue_says_what_to_do(self):
        stale = [{"source": "meetings", "label": "Grapevine meetings", "days": 9, "updated": "2026-09-25T06:00:00Z",
                  "error": "not checked for 9 days", "unchecked": 9},
                 {"source": "writers_archive", "label": "Texas writers archive (content/archive)", "days": 8,
                  "updated": "2026-09-26T06:00:00Z", "error": "aagrapevine_archive_2026-12-01.csv: Title, Year missing"},
                 {"source": "youtube", "label": "YouTube videos", "days": None, "updated": None, "error": "boom"}]
        calls = self.report({"stale": stale, "site": "https://example.org/site", "days": 7})
        create = next(c for c in calls if c[1:3] == ["issue", "create"])
        body = create[create.index("--body") + 1]
        self.assertIn("| Grapevine meetings | 2026-09-25 (9 days ago) | `not checked for 9 days` |", body)
        self.assertIn("- **Grapevine meetings:** no run has got to it for 9 days: the update stops before it", body)
        self.assertIn("- **Texas writers archive (content/archive):** check the newest file in content/archive: it must "
                      "keep the archive's columns", body)
        self.assertIn("- **YouTube videos:** the other website may have changed or be down.", body)
        self.assertIn("<!-- failing-sources: meetings,writers_archive,youtube -->", body)

    def test_the_booth_medias_cache_key_reads_only_the_booth_settings(self):
        job = self.wf["jobs"]["build-deploy"]
        names = [s.get("name") for s in job["steps"]]
        fp = step_of(job, "Work out the booth display's settings fingerprint")
        restore = step_of(job, "Restore the booth display's media (saved between runs)")
        self.assertEqual(fp["id"], "boothfp")
        self.assertLess(names.index("Install site tools (Eleventy, Tailwind, …)"), names.index(fp["name"]), "js-yaml is there")
        self.assertEqual(names.index(fp["name"]) + 1, names.index(restore["name"]))
        self.assertEqual(restore["with"]["key"], "booth-media-v2-${{ steps.boothfp.outputs.fp }}")
        self.assertEqual(restore["with"]["restore-keys"], "booth-media-v2-${{ steps.boothfp.outputs.fp }}-\nbooth-media-v2-\n")
        self.assertEqual(step_of(job, "Work out the booth display's media cache key")["env"],
                         {"BOOTH_KEY": "${{ steps.boothfp.outputs.fp }}"})
        self.assertNotIn("'config/site.yml')", self.text, "the whole settings file is in no key")
        # the step itself: Node.js with the site's js-yaml, in a folder of its own
        lib = ROOT / "node_modules" / "js-yaml" / "dist" / "js-yaml.mjs"
        if not shutil.which("node") or not lib.exists():
            self.skipTest("needs Node.js and the site's packages (npm ci)")
        bash = self.bash()
        script = fp["run"].replace('"js-yaml"', json.dumps(lib.as_uri()))
        tmp = Path(tempfile.mkdtemp(prefix="gv-booth-fp-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "config").mkdir()
        (tmp / "data" / "site").mkdir(parents=True)

        def key(site: str, booth: str = '{"items": []}') -> str:
            (tmp / "config" / "site.yml").write_text(site, encoding="utf-8")
            (tmp / "data" / "site" / "booth.json").write_text(booth, encoding="utf-8")
            out = tmp / "out.txt"
            out.write_text("", encoding="utf-8")
            r = run_bash(bash, script, {"GITHUB_OUTPUT": str(out)}, cwd=tmp)
            self.assertEqual(r.returncode, 0, r.stderr)
            got = outputs(out)["fp"]
            self.assertRegex(got, r"^[0-9a-f]{64}$")
            return got
        site = "sources:\n  youtube: {}\nbooth:\n  max_file_mb: 95\n  max_total_mb: 400\n  defaults: {sound: false}\n"
        first = key(site)
        for other in (site.replace("youtube: {}", "youtube: {channels: []}"), site + "# a note\nmeetings: {enabled: true}\n",
                      "booth:\n  defaults: {sound: false}\n  max_total_mb: 400   # the same, in another order\n"
                      "  max_file_mb: 95\nsources: {}\n"):
            with self.subTest(settings=other):
                self.assertEqual(key(other), first, "another part of the settings: the same key")
        self.assertNotEqual(key(site.replace("max_total_mb: 400", "max_total_mb: 300")), first, "the booth's limits")
        self.assertNotEqual(key(site.replace("sound: false", "sound: true")), first, "anything in booth:")
        self.assertNotEqual(key(site, '{"items": [{"id": "x"}]}'), first, "another booth.json")
        self.assertNotEqual(key("booth: [not closed\n"), first, "not YAML: the whole file")
        # Node.js cannot read them at all (js-yaml missing): both files whole — a key all the same, never a failed step
        import hashlib
        script = fp["run"].replace('"js-yaml"', '"./no-such-module.mjs"')
        got = key(site)
        both = (tmp / "data" / "site" / "booth.json").read_bytes() + (tmp / "config" / "site.yml").read_bytes()
        self.assertEqual(got, hashlib.sha256(both).hexdigest())

    def test_a_fix_of_the_texas_places_list_rebuilds_and_is_tested(self):
        def included(patterns: list[str], path: str) -> bool:
            # GitHub's path filters: the last pattern that matches decides; ** = any folders, * = within one
            def rx(p: str) -> str:
                out = re.escape(p).replace(r"\*\*/", "(?:.*/)?").replace(r"\*\*", ".*").replace(r"\*", "[^/]*")
                return out + "$"
            got = False
            for p in patterns:
                neg = p.startswith("!")
                if re.match(rx(p[1:] if neg else p), path):
                    got = not neg
            return got
        paths = self.on["push"]["paths"]
        for f, want in (("data/geo/texas_places.json", True), ("data/geo/README.md", False), ("data/raw/meetings.json", False),
                        ("data/site/status.json", False), ("data/translations/overrides.yml", True),
                        ("data/translations/cache.json", False), ("content/archive/aagrapevine_archive_2026-11-05.csv", True),
                        ("content/archive/README.md", False), ("content/instagram.yml", True), ("config/site.yml", True),
                        ("docs/OPERATIONS.md", False), (".github/workflows/update.yml", True)):
            with self.subTest(file=f):
                self.assertEqual(included(paths, f), want)
        _check, check_on = load_wf("check.yml")
        self.assertTrue(included(check_on["push"]["paths"], "data/geo/texas_places.json"), "its tests run too")


# --------------------------------------------------------------------------- run_all --morning
class RunAllMorning(unittest.TestCase):
    def run_all(self, day: date, *flags: str, attempted: dict | None = None) -> tuple[list[str], dict[str, list[str]], str]:
        """run_all.main with stand-in modules on `day` (Central) → (the modules run, in order; their
        arguments; the run summary). `attempted`: {raw file name: when it was last read or tried}."""
        calls: list[tuple[str, list[str]]] = []

        def fake(name, args):
            calls.append((name, list(args)))
            return {"module": name, "status": "ok", "seconds": 0.0, "items": 0, "new": 0, "note": ""}

        def raw(name):
            return {"source": name, "attempted": (attempted or {}).get(name), "items": []}
        tmp = Path(tempfile.mkdtemp(prefix="gv-runall-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        summary = tmp / "summary.md"
        summary.write_text("", encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k != "GV_CRAWL_MINUTES"}
        env["GITHUB_STEP_SUMMARY"] = str(summary)
        with mock.patch.object(run_all, "run_source", fake), mock.patch.object(run_all, "load_raw", raw), \
                mock.patch("scripts.sync.quote.local_today", return_value=day), \
                mock.patch.dict(os.environ, env, clear=True), redirect_stdout(io.StringIO()):
            self.assertEqual(run_all.main([*flags, "--no-build"]), 0)
        return [n for n, _a in calls], dict(calls), summary.read_text(encoding="utf-8")

    def test_a_normal_morning(self):
        order, args, summary = self.run_all(date(2026, 9, 29), "--morning")
        # the quick sources — the daily quote, the reason for the run, right after the bulletin
        self.assertEqual(order, ["drive", "announcements", "quote", "podcasts", "writers_archive"])
        self.assertEqual(set(order), set(run_all.QUICK_MODULES))
        self.assertEqual(args["drive"], ["--max-minutes", "5"])
        self.assertEqual(args["podcasts"], ["--no-discover"])
        self.assertIn("### Morning refresh", summary)
        self.assertRegex(summary, r"\| crawl \| ⏭️ skipped \| [\d.]+ \|  \|  \| --morning \|")
        self.assertRegex(summary, r"\| youtube \| ⏭️ skipped \| [\d.]+ \|  \|  \| --morning \|")

    def test_the_first_of_the_month(self):
        # the monthly sources come after the quote: a slow magazine server never keeps the quote out
        order, args, _s = self.run_all(date(2026, 10, 1), "--morning")
        self.assertEqual(order, ["drive", "announcements", "quote", "podcasts", "articles", "shop", "writers_archive"])
        self.assertEqual(args["articles"], ["--no-details", "--no-archive"])
        self.assertEqual(args["shop"], [])

    def test_the_fifteenth(self):
        order, _args, _s = self.run_all(date(2026, 10, 15), "--morning")
        self.assertEqual(order, ["drive", "announcements", "quote", "podcasts", "shop", "writers_archive"])

    def test_the_monthly_sources_once_a_day(self):
        # a later morning refresh that day (the Morning check waited for a late quote) — or one after the
        # full update — does not read them again; yesterday's reading does not count (Central days)
        order, _args, summary = self.run_all(date(2026, 10, 1), "--morning", attempted={
            "shop": "2026-10-01T09:31:00Z",                  # 4:31 AM CDT today
            "articles": "2026-10-01T04:50:00Z"})             # 11:50 PM CDT on September 30
        self.assertEqual(order, ["drive", "announcements", "quote", "podcasts", "articles", "writers_archive"])
        self.assertRegex(summary, r"\| shop \| ⏭️ skipped \| [\d.]+ \|  \|  \| --morning \(read today already\) \|")
        order, _args, _s = self.run_all(date(2026, 10, 15), "--morning", attempted={"shop": "2026-10-15T15:02:00Z"})
        self.assertEqual(order, ["drive", "announcements", "quote", "podcasts", "writers_archive"])
        # --quick never reads them, whatever the day
        order, _args, _s = self.run_all(date(2026, 10, 1), "--quick")
        self.assertEqual(order, list(run_all.QUICK_MODULES))

    def test_the_sources_only_the_full_update_reads(self):
        # status.json full_update (the newest `attempted` of these) is "when the last full update ran"
        self.assertEqual(set(run_all.FULL_ONLY), {"youtube", "instagram", "editorial", "weekly_open", "audio_project",
                                                  "meetings", "events_external", "area_emails", "group_emails"})
        lean = set(run_all.QUICK_MODULES) | {m for mods in run_all.MORNING_EXTRA.values() for m in mods}
        self.assertFalse(set(run_all.FULL_ONLY) & lean)
        self.assertEqual(set(run_all.FULL_ONLY) | lean | {"crawl"}, set(run_all.MODULES))
        self.assertLessEqual(set(run_all.FULL_ONLY), {name for name, *_ in B.SOURCES}, "each one is on /status/")

    def test_quick_is_unchanged(self):
        order, args, summary = self.run_all(date(2026, 10, 1), "--quick")
        self.assertEqual(order, list(run_all.QUICK_MODULES))
        self.assertEqual(args["drive"], [])
        self.assertIn("### Quick refresh", summary)

    def test_every_flag_is_one_the_module_has(self):
        import importlib
        flags: dict[str, list[str]] = {}
        for table in (run_all.QUICK_ARGS, run_all.MORNING_ARGS):
            for name, fl in table.items():
                flags.setdefault(name, []).extend(f for f in fl if f.startswith("--"))
        self.assertTrue(set(run_all.MORNING_EXTRA[1]) | set(run_all.MORNING_EXTRA[15]) <= set(run_all.MODULES))
        for name, fl in flags.items():
            mod = importlib.import_module(f"scripts.sync.{name}")
            for f in fl:
                with self.subTest(module=name, flag=f):
                    self.assertTrue(run_all._supports(mod, f))

    def test_a_flag_the_module_lacks_goes_with_its_value(self):
        got = []

        class Mod:
            @staticmethod
            def main(argv):
                got.append(list(argv))
        with mock.patch.object(run_all.importlib, "import_module", return_value=Mod), \
                mock.patch.object(run_all, "_supports", lambda mod, flag: flag == "--keep"), \
                mock.patch.object(run_all, "run_module", lambda name, fn: fn()), \
                mock.patch.object(run_all, "_raw_summary", lambda name: {"ok": True, "items": 0, "new": 0, "error": None, "exists": True}), \
                self.assertLogs("run_all", "WARNING") as logs:
            row = run_all.run_source("drive", ["--max-minutes", "5", "--keep", "--gone", "--x", "3"])
        self.assertEqual(got, [["--keep"]])
        self.assertEqual(row["status"], "ok")
        self.assertIn("['--max-minutes', '5', '--gone', '--x', '3']", logs.output[0])


# --------------------------------------------------------------------------- the guard: a stand-in world
T0 = datetime(2026, 9, 29, 9, 30, tzinfo=timezone.utc)          # 4:30 AM CDT, Tuesday September 29 — the alarm
TODAY, YESTERDAY = "2026-09-29", "2026-09-28"
CFG = {"site": {"timezone": "America/Chicago", "morning_goal": "05:30", "url": "https://example.org/gvlv"},
       "sources": {"grapevine": {"base": "https://www.aagrapevine.org"}, "lavina": {"base": "https://www.aalavina.org"}}}
MONTHS_EN = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
             "November", "December")
MONTHS_ES = ("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre",
             "Noviembre", "Diciembre")
OLD = {"v": 1, "built": "2026-09-28T17:40:00Z", "day": YESTERDAY, "tz": "America/Chicago",
       "quotes": {"gv": YESTERDAY, "lv": YESTERDAY}, "run": "4000"}


def magazine_page(pub: str, day: str) -> str:
    """A magazine's home page (the fixture) showing the quote of `day`."""
    d = date.fromisoformat(day)
    if pub == "gv":
        return (FIX / "gv_home.html").read_text(encoding="utf-8").replace("September 25", f"{MONTHS_EN[d.month - 1]} {d.day}")
    return (FIX / "lv_home.html").read_text(encoding="utf-8").replace("Septiembre 25", f"{MONTHS_ES[d.month - 1]} {d.day}")


class FakeClock:
    def __init__(self, t: datetime):
        self.t = t

    def now(self) -> datetime:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += timedelta(seconds=seconds)


class World:
    """Website update's runs on GitHub, the live site's build.json and the two magazines' home pages, on one
    fake clock. A run that ends well is on the site DEPLOY seconds later; it carries today's quote of each
    magazine that had published it by the moment the run read the pages (`reads`; by default its end) —
    `published` —, unless that magazine is in `misses`, and — a full update (dispatched with no inputs) — its
    end as `full`. With `queue`, a dispatched run starts only once the run in progress has ended (update.yml's
    concurrency group: one run at a time). `today` / `yesterday`: the days the magazines' pages show."""
    PLAN = {"start": 5, "end": 160, "conclusion": "success"}     # seconds after a dispatch
    DEPLOY = 20

    def __init__(self, now: datetime = T0, live: dict | None = None, published: dict | None = None):
        self.clock = FakeClock(now)
        self.live = copy.deepcopy(live)
        self.full = (live or {}).get("full") if isinstance(live, dict) else None
        self.site_down = False
        long_ago = now - timedelta(hours=5)
        self.published = dict(published or {"gv": long_ago, "lv": long_ago})
        self.misses: set[str] = set()
        self.runs: list[dict] = []
        self.posts: list[tuple[str, dict, dict]] = []
        self.fetches: list[tuple[datetime, str]] = []
        self.dispatch_mode = "details"
        self.plans: list[dict] = []
        self.api_down_after: datetime | None = None        # from then on GitHub answers 502
        self.queue = False
        self.today, self.yesterday = TODAY, YESTERDAY
        self._id = 5000

    # ---- GitHub
    # update.yml's run-names: a schedule's run is the nightly full update unless a title says otherwise, a run
    # started by hand a full update, a push's run carries the commit's subject
    TITLES = {"schedule": "Nightly full update (GitHub schedule)", "workflow_dispatch": "Full update (started by hand)"}

    def add_run(self, created: datetime, start: float | None = 5, end: float | None = 160, conclusion: str = "success",
                title: str | None = None, event: str = "schedule", cancel: float | None = None,
                full: bool = False, reads: float | None = None) -> dict:
        self._id += 1
        title = title or self.TITLES.get(event, "Change the meeting time")
        at = lambda s: None if s is None else created + timedelta(seconds=s)  # noqa: E731
        r = {"id": self._id, "created": created, "start": at(start), "end": at(end), "cancel": at(cancel),
             "conclusion": conclusion, "title": title, "event": event, "full": full, "reads": at(reads)}
        self.runs.append(r)
        return r

    def view(self, r: dict) -> dict:
        now = self.clock.now()
        if r["cancel"] and now >= r["cancel"]:
            status, concl = "completed", "cancelled"
        elif r["start"] is None or now < r["start"]:
            status, concl = "queued", None
        elif r["end"] is None or now < r["end"]:
            status, concl = "in_progress", None
        else:
            status, concl = "completed", r["conclusion"]
        started = r["start"] is not None and now >= r["start"] and status != "queued"
        return {"id": r["id"], "status": status, "conclusion": concl, "created_at": iso(r["created"]),
                "run_started_at": iso(r["start"]) if started else None,
                "updated_at": iso(min(now, r["end"]) if r["end"] else now), "display_title": r["title"],
                "event": r["event"], "html_url": f"https://github.com/o/r/actions/runs/{r['id']}"}

    def send(self, method: str, url: str, headers: dict, body: bytes | None, timeout: float) -> tuple[int, bytes]:
        parts = urlsplit(url)
        assert parts.path.startswith("/repos/o/r/"), url
        if self.api_down_after and self.clock.now() >= self.api_down_after:
            return 502, b'{"message": "Server Error"}'
        if method == "POST":
            doc = json.loads(body.decode("utf-8"))
            self.posts.append((url, dict(headers), doc))
            return self.dispatch(doc)
        m = re.search(r"/actions/runs/(\d+)$", parts.path)
        if m:
            r = next((x for x in self.runs if x["id"] == int(m.group(1))), None)
            return (200, json.dumps(self.view(r)).encode()) if r else (404, b'{"message": "Not Found"}')
        if parts.path.endswith("/actions/workflows/update.yml/runs"):
            event = parse_qs(parts.query).get("event", [""])[0]
            runs = [self.view(r) for r in sorted(self.runs, key=lambda x: x["created"], reverse=True)
                    if r["created"] <= self.clock.now() and (not event or r["event"] == event)]
            return 200, json.dumps({"total_count": len(runs), "workflow_runs": runs}).encode()
        return 404, b'{"message": "Not Found"}'

    def dispatch(self, doc: dict) -> tuple[int, bytes]:
        if self.dispatch_mode == "403":
            return 403, b'{"message": "Resource not accessible by integration"}'
        if self.dispatch_mode == "422" and "return_run_details" in doc:
            return 422, json.dumps({"message": 'Invalid request.\n\n"return_run_details" is not a permitted key.'}).encode()
        plan = {**self.PLAN, **(self.plans.pop(0) if self.plans else {})}
        now = self.clock.now()
        busy = [r["end"] for r in self.runs if self.queue and r["start"] and r["end"] and r["start"] <= now < r["end"]
                and not r["cancel"]]
        if busy and plan["start"] is not None:              # it waits in the queue until the running one ends
            shift = (max(busy) - now).total_seconds() + 5 - plan["start"]
            if shift > 0:
                plan = {**plan, "start": plan["start"] + shift, "end": plan["end"] + shift if plan["end"] is not None else None}
        morning = (doc.get("inputs") or {}).get("morning") == "true"
        r = self.add_run(self.clock.now(), plan["start"], plan["end"], plan["conclusion"],
                         MC.MORNING_TITLE if morning else "Full update (started by the Morning check)", "workflow_dispatch",
                         plan.get("cancel"), full=not morning)
        if "replaced_by" in plan:                     # someone's run takes its place in the queue
            rb = plan["replaced_by"]
            self.add_run(self.clock.now() + timedelta(seconds=rb["after"]), rb["start"] - rb["after"], rb["end"] - rb["after"],
                         "success", None, "push")
        if self.dispatch_mode == "details" and doc.get("return_run_details"):
            return 200, json.dumps({"workflow_run_id": r["id"], "run_url": f"https://api.github.com/repos/o/r/actions/runs/{r['id']}",
                                    "html_url": f"https://github.com/o/r/actions/runs/{r['id']}"}).encode()
        return 204, b""

    # ---- our site
    def build(self):
        now = self.clock.now()
        done = sorted((r for r in self.runs if r["conclusion"] == "success" and r["end"] and r["start"]
                       and not (r["cancel"] and r["cancel"] <= r["end"]) and r["end"] + timedelta(seconds=self.DEPLOY) <= now),
                      key=lambda r: r["end"])
        if not done:
            return self.live
        quotes = dict((self.live or {}).get("quotes") or {}) if isinstance(self.live, dict) else {}
        full = self.full
        for r in done:
            day = r["end"].astimezone(CHICAGO).date().isoformat()
            for p in ("gv", "lv"):
                t = self.published.get(p)
                if t and t <= (r["reads"] or r["end"]) and p not in self.misses:
                    quotes[p] = day
            if r["full"]:                                 # a full update: when the last one ran
                full = iso(r["end"])
        r = done[-1]
        return {"v": 1, "built": iso(r["end"]), "day": r["end"].astimezone(CHICAGO).date().isoformat(),
                "tz": "America/Chicago", "quotes": quotes, "data": iso(r["end"]), "full": full, "run": str(r["id"]),
                "version": "x", "commit": "y"}

    def get(self, url: str) -> str | None:
        assert url.startswith("https://example.org/gvlv/build.json?check="), url
        if self.site_down:
            return None
        b = self.build()
        return None if b is None else (b if isinstance(b, str) else json.dumps(b))

    # ---- the magazines
    def fetch(self, url: str) -> str | None:
        self.fetches.append((self.clock.now(), url))
        pub = "gv" if "aagrapevine" in url else "lv"
        t = self.published.get(pub)
        return magazine_page(pub, self.today if t and t <= self.clock.now() else self.yesterday)

    # ---- one Morning check
    def check(self, *argv: str, status: dict | None = None, token: bool = True, env: dict | None = None) -> tuple[int, str, str]:
        """→ (exit code, what it printed, the run summary); its $GITHUB_OUTPUT lands in self.outputs."""
        tmp = Path(tempfile.mkdtemp(prefix="gv-morning-"))
        try:
            summary, output = tmp / "summary.md", tmp / "output.txt"
            keep = {k: v for k, v in os.environ.items() if k not in (
                "GH_TOKEN", "GITHUB_TOKEN", "GITHUB_REPOSITORY", "SITE_URL", "CHECK_ONLY", "SCHEDULE", "GITHUB_REF_NAME",
                "GITHUB_EVENT_NAME", "GITHUB_STEP_SUMMARY", "GITHUB_OUTPUT")}
            keep.update({"GITHUB_STEP_SUMMARY": str(summary), "GITHUB_OUTPUT": str(output), "GITHUB_EVENT_NAME": "workflow_dispatch",
                         "GITHUB_SERVER_URL": "https://github.com", **(env or {})})
            gh = MC.GitHub("o/r", "tok", send=self.send, clock=self.clock) if token else None
            out = io.StringIO()
            with mock.patch.dict(os.environ, keep, clear=True), redirect_stdout(out):
                rc = MC.main(list(argv), clock=self.clock, gh=gh, get=self.get, fetch=self.fetch, cfg=CFG,
                             status=status if status is not None else {})
            self.outputs = outputs(output) if output.exists() else {}
            return rc, out.getvalue(), summary.read_text(encoding="utf-8") if summary.exists() else ""
        finally:
            shutil.rmtree(tmp, True)


def live_today(built: str = "2026-09-29T05:40:00Z", gv: str = TODAY, lv: str = TODAY) -> dict:
    return {"v": 1, "built": built, "day": TODAY, "tz": "America/Chicago", "quotes": {"gv": gv, "lv": lv}, "run": "4999"}


class Guard(unittest.TestCase):
    def test_is_done(self):
        self.assertTrue(MC.is_done(live_today(), TODAY))
        self.assertTrue(MC.is_done(live_today(), date(2026, 9, 29)))
        self.assertFalse(MC.is_done(live_today(lv=YESTERDAY), TODAY))
        self.assertFalse(MC.is_done(OLD, TODAY))
        for odd in (None, {}, {"day": TODAY}, {"day": TODAY, "quotes": [TODAY, TODAY]}, "x"):
            self.assertFalse(MC.is_done(odd, TODAY))

    def test_the_day_turns_at_midnight_central_across_daylight_saving(self):
        live = {"v": 1, "built": "2026-11-01T04:40:00Z", "day": "2026-10-31", "quotes": {"gv": "2026-10-31", "lv": "2026-10-31"}}
        rc, _log, summary = World(datetime(2026, 11, 1, 4, 59, tzinfo=timezone.utc), live).check("--check-only")
        self.assertEqual(rc, 0)
        self.assertIn("## Morning check — Saturday, October 31 (Central time)", summary)
        self.assertIn("It was already there", summary)            # 11:59 PM CDT: still October 31
        rc, _log, summary = World(datetime(2026, 11, 1, 5, 30, tzinfo=timezone.utc), live).check("--check-only")
        self.assertIn("## Morning check — Sunday, November 1 (Central time)", summary)
        self.assertIn("| Would | start the morning refresh (the live site is not today's build) |", summary)

    def test_already_on_the_site(self):
        w = World(live=live_today("2026-09-29T09:25:00Z"))
        rc, log, summary = w.check()
        self.assertEqual((rc, w.posts, w.fetches), (0, [], []))
        self.assertIn("✅ Today's update is on the site — the latest build is from **4:25 AM CDT**.", summary)
        self.assertIn("| How | It was already there — no morning refresh needed. |", summary)
        self.assertNotIn("::warning", log)
        self.assertEqual(w.outputs, {"idle": "true"}, "nothing started, followed or asked: tidied away a day later")

    def test_already_there_is_only_the_latest_build(self):
        # 2 PM: the live build is the 1 PM one (a push, the midday refresh) — not when today's update went live,
        # so no "since" and no "after the goal"
        w = World(datetime(2026, 9, 29, 19, 0, tzinfo=timezone.utc), live_today(built="2026-09-29T18:00:00Z"))
        for argv in ((), ("--check-only",)):
            rc, log, summary = w.check(*argv)
            self.assertEqual(rc, 0)
            self.assertIn("✅ Today's update is on the site — the latest build is from **1:00 PM CDT**.", summary)
            self.assertNotIn("since", summary)
            self.assertNotIn("goal", summary)
            self.assertNotIn("After the goal", log)
        self.assertEqual(w.outputs, {"idle": "false"}, "a look-only run is somebody's question: kept")

    def test_a_console_that_cannot_show_the_symbols(self):
        # a Windows console (cp1252) has no ✅ / 🔎: a "?" instead — never a crash (exit 1)
        raw = io.BytesIO()
        console = io.TextIOWrapper(raw, encoding="cp1252", errors="strict", newline="\n")
        w = World(live=OLD)
        with mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": "", "GITHUB_OUTPUT": "", "GITHUB_EVENT_NAME": ""}), \
                mock.patch.object(sys, "stdout", console):
            rc = MC.main(["--check-only"], clock=w.clock, gh=None, get=w.get, fetch=w.fetch, cfg=CFG, status={})
            console.flush()
        self.assertEqual(rc, 0)
        text = raw.getvalue().decode("cp1252")
        self.assertIn("? Look only — nothing was started.", text)
        self.assertIn("| Would | start the morning refresh (the live site is not today's build) |", text)

    def test_an_old_build_starts_one_morning_refresh(self):
        w = World(live=OLD)
        rc, log, summary = w.check()
        self.assertEqual(rc, 0, log)
        self.assertEqual(len(w.posts), 1)
        url, headers, body = w.posts[0]
        self.assertEqual(url, "https://api.github.com/repos/o/r/actions/workflows/update.yml/dispatches")
        self.assertEqual(body, {"ref": "main", "inputs": {"morning": "true"}, "return_run_details": True})
        self.assertEqual(headers["Authorization"], "Bearer tok")
        self.assertEqual(headers["X-GitHub-Api-Version"], "2022-11-28")
        self.assertEqual(headers["Accept"], "application/vnd.github+json")
        self.assertIn("## Morning check — Tuesday, September 29 (Central time)", summary)
        self.assertIn("✅ Today's update is on the site since **4:32 AM CDT** — goal 5:30 AM.", summary)
        self.assertIn("| Website update | [run 5001](https://github.com/o/r/actions/runs/5001) — 2 min 35 s |", summary)
        self.assertIn("| Started by | Run workflow (the morning alarm or a person) |", summary)
        self.assertIn("| How | Started the morning refresh. |", summary)
        self.assertEqual(w.fetches, [], "the magazines are not asked: the refresh reads them itself")
        self.assertNotIn("::warning", log)

    def test_a_waiting_run_is_followed_and_never_replaced(self):
        w = World(live=OLD)
        w.add_run(T0 - timedelta(seconds=60), start=90, end=240, event="push")
        rc, log, summary = w.check()
        self.assertEqual((rc, w.posts), (0, []))
        self.assertIn("Followed the Website update run that was already waiting.", summary)
        self.assertIn("[run 5001]", summary)

    def test_an_answer_without_the_run_id_is_found_by_listing(self):
        w = World(live=OLD)
        w.dispatch_mode = "204"
        rc, log, summary = w.check()
        self.assertEqual((rc, len(w.posts)), (0, 1), log)
        self.assertTrue(w.posts[0][2]["return_run_details"])
        self.assertIn("[run 5001]", summary)

    def test_a_refused_field_is_sent_again_without_it(self):
        w = World(live=OLD)
        w.dispatch_mode = "422"
        rc, log, _summary = w.check()
        self.assertEqual(rc, 0, log)
        self.assertEqual([("return_run_details" in b) for _u, _h, b in w.posts], [True, False])
        self.assertEqual(w.posts[1][2], {"ref": "main", "inputs": {"morning": "true"}})

    def test_a_replaced_run_is_followed_to_its_replacement(self):
        w = World(live=OLD)
        w.plans = [{"start": None, "end": None, "cancel": 10, "replaced_by": {"after": 8, "start": 12, "end": 200}}]
        rc, log, summary = w.check()
        self.assertEqual((rc, len(w.posts)), (0, 1), log)
        self.assertIn("[run 5002]", summary)

    def test_a_failed_update_is_a_red_x(self):
        w = World(live=OLD)
        w.plans = [{"conclusion": "failure"}]
        rc, log, summary = w.check()
        self.assertEqual(rc, 1)
        self.assertIn('::error title=Morning update failed::the Website update run ended "failure" — '
                      "[run 5001](https://github.com/o/r/actions/runs/5001).", log)
        self.assertIn("❌ Today's update did not reach the site.", summary)

    def test_a_run_that_never_starts_is_a_red_x(self):
        w = World(live=OLD)
        w.plans = [{"start": 50 * 60, "end": 55 * 60}]
        rc, log, _summary = w.check()
        self.assertEqual(rc, 1)
        self.assertIn("still waiting to start after 45 minutes", log)
        self.assertLessEqual(w.clock.now() - T0, timedelta(minutes=46))

    def test_github_stops_answering_is_a_red_x(self):
        w = World(live=OLD)
        w.api_down_after = T0 + timedelta(seconds=30)
        rc, log, summary = w.check()
        self.assertEqual((rc, len(w.posts)), (1, 1))
        self.assertIn("::error title=Morning update failed::GitHub did not answer: GET actions/runs/5001: HTTP 502", log)
        self.assertIn("❌ Today's update did not reach the site.", summary)

    def test_update_switched_off(self):
        w = World(live=OLD)
        w.dispatch_mode = "403"
        rc, log, _summary = w.check()
        self.assertEqual(rc, 1)
        self.assertIn("Enable workflow", log)

    def test_an_unreadable_site_starts_the_refresh_then_warns(self):
        w = World(live=OLD)
        w.site_down = True
        rc, log, _summary = w.check()
        self.assertEqual((rc, len(w.posts)), (0, 1))
        self.assertIn("::warning title=Cannot confirm::The Website update run finished, but the site's build.json could not "
                      "be read after 5 minutes", log)

    def test_a_site_that_does_not_show_a_finished_run_is_never_a_reason_for_another(self):
        # the waiting run is followed and ends well, but GitHub Pages keeps the old build: a yellow note,
        # no dispatch — the same for a refresh the check started
        w = World(live=OLD)
        w.add_run(T0 - timedelta(seconds=60), start=90, end=240, event="push")
        w.DEPLOY = 3600                                   # the deploy "never" shows
        rc, log, summary = w.check()
        self.assertEqual((rc, w.posts), (0, []))
        self.assertIn("⚠️ The update finished, but the live site does not show it yet.", summary)
        self.assertIn("still shows the build of 12:40 PM CDT (2026-09-28)", log)
        w = World(live=OLD)
        w.DEPLOY = 3600
        rc, log, _summary = w.check()
        self.assertEqual((rc, len(w.posts)), (0, 1))
        self.assertIn("::warning title=Cannot confirm::", log)
        self.assertEqual(w.outputs, {"idle": "false"})

    def test_after_the_goal_is_a_yellow_note(self):
        w = World(datetime(2026, 9, 29, 10, 40, tzinfo=timezone.utc), OLD)           # 5:40 AM CDT
        rc, log, summary = w.check()
        self.assertEqual(rc, 0)
        self.assertIn("since **5:42 AM CDT** — goal 5:30 AM.", summary)
        self.assertIn("::warning title=After the goal::Today's update went live at 5:42 AM CDT — after the 5:30 AM goal.", log)

    def test_look_only_starts_nothing(self):
        w = World(live=OLD)
        rc, _log, summary = w.check("--check-only")
        self.assertEqual((rc, w.posts), (0, []))
        self.assertIn("🔎 Look only — nothing was started.", summary)
        self.assertIn("| Would | start the morning refresh (the live site is not today's build) |", summary)
        w.add_run(T0 - timedelta(seconds=60), start=900, end=1000)
        _rc, _log, summary = w.check("--check-only")
        self.assertIn("| Would | follow the waiting Website update run 5001 (a new run would replace it) |", summary)
        self.assertEqual(w.posts, [])
        # CHECK_ONLY from morning.yml's input does the same
        rc, _log, summary = World(live=OLD).check(env={"CHECK_ONLY": "true"})
        self.assertIn("🔎 Look only", summary)

    def test_without_a_token_only_look_only_works(self):
        rc, log, _summary = World(live=OLD).check(token=False)
        self.assertEqual(rc, 2)
        self.assertIn("::error title=No GitHub access::", log)
        rc, _log, summary = World(live=OLD).check("--check-only", token=False)
        self.assertEqual(rc, 0)
        self.assertIn("| Website update runs | not looked at (no token) |", summary)


class GuardLateMagazine(unittest.TestCase):
    """Today's build is up, La Viña's quote is not out yet: the magazine is asked every 10 minutes."""

    def test_asked_every_ten_minutes_then_one_refresh(self):
        w = World(live=live_today(lv=YESTERDAY), published={"gv": T0 - timedelta(hours=5), "lv": T0 + timedelta(minutes=25)})
        rc, log, summary = w.check()
        self.assertEqual(rc, 0, log)
        self.assertEqual(len(w.posts), 1)
        self.assertTrue(all("aalavina.org" in u for _t, u in w.fetches), "only the late magazine is asked")
        times = [t for t, _u in w.fetches]
        self.assertEqual(len(times), 4)                           # 4:30, 4:40, 4:50: not yet · 5:00: out
        self.assertTrue(all(b - a == MC.POLL_EVERY for a, b in zip(times, times[1:])), times)
        self.assertEqual(w.runs[-1]["created"], T0 + timedelta(minutes=30))
        self.assertIn("since **5:02 AM CDT** — goal 5:30 AM.", summary)
        self.assertIn("Waited for the La Viña quote, then started the morning refresh.", summary)

    def test_too_early_to_ask(self):
        w = World(datetime(2026, 9, 29, 6, 30, tzinfo=timezone.utc), live_today(lv=YESTERDAY))      # 1:30 AM CDT
        rc, _log, summary = w.check()
        self.assertEqual((rc, w.fetches, w.posts), (0, [], []))
        self.assertIn("The magazines are asked from 2:00 AM CDT", summary)
        self.assertEqual(w.outputs, {"idle": "true"}, "nothing started, followed or asked: tidied away a day later")

    def test_asked_from_2_am(self):
        # The magazines usually publish the new day's quote about 2 AM Central: a check at 2:25 AM (a schedule GitHub
        # starts on time) asks then — every 10 minutes — and the quote out at 2:41 is on the site before 3 AM, not
        # after the 4:30 alarm. In winter (CST) too.
        for start, zone in ((datetime(2026, 9, 29, 7, 25, tzinfo=timezone.utc), "CDT"),
                            (datetime(2027, 1, 12, 8, 25, tzinfo=timezone.utc), "CST")):
            with self.subTest(zone=zone):
                day = start.astimezone(CHICAGO).date().isoformat()
                live = {**live_today(built=iso(start - timedelta(hours=2)), lv=YESTERDAY), "day": day,
                        "quotes": {"gv": day, "lv": YESTERDAY}}
                w = World(start, live, published={"gv": start - timedelta(hours=1), "lv": start + timedelta(minutes=16)})
                w.today = day
                rc, log, summary = w.check()
                self.assertEqual(rc, 0, log)
                times = [MC.clock_label(t, CHICAGO) for t, _u in w.fetches]
                self.assertEqual(times, [f"2:25 AM {zone}", f"2:35 AM {zone}", f"2:45 AM {zone}"])
                self.assertEqual(len(w.posts), 1)
                self.assertIn(f"since **2:47 AM {zone}** — goal 5:30 AM.", summary)
                self.assertNotIn("After the goal", log)

    def test_after_the_window_it_asks_once(self):
        # 7:10 AM (a late schedule, or someone pressing Run workflow): one question, and a note that says
        # when the magazine was asked — never a claim about a time nobody asked
        w = World(datetime(2026, 9, 29, 12, 10, tzinfo=timezone.utc), live_today(lv=YESTERDAY),       # 7:10 AM CDT
                  published={"gv": T0, "lv": None})
        rc, log, _summary = w.check()
        self.assertEqual((rc, w.posts), (0, []))
        self.assertEqual(w.fetches, [(datetime(2026, 9, 29, 12, 10, tzinfo=timezone.utc), "https://www.aalavina.org/")])
        self.assertIn("::warning title=A daily quote is late at the source::La Viña had not published today's quote when "
                      "last asked, at 7:10 AM CDT; the site shows the last one, labelled \"Yesterday\", until an update "
                      "brings the new one", log)
        self.assertEqual(w.outputs, {"idle": "false"}, "it asked a magazine: kept")

    def test_after_the_window_a_quote_that_is_out_comes_in(self):
        # 8:00 AM, La Viña published at 7:05: Run workflow brings it (one question, one morning refresh)
        at = datetime(2026, 9, 29, 13, 0, tzinfo=timezone.utc)
        pub = {"gv": T0 - timedelta(hours=1), "lv": at - timedelta(minutes=55)}
        w = World(at, live_today(lv=YESTERDAY), published=pub)
        rc, log, summary = w.check()
        self.assertEqual(rc, 0, log)
        self.assertEqual([b["inputs"] for _u, _h, b in w.posts], [{"morning": "true"}])
        self.assertEqual(len(w.fetches), 1)
        self.assertIn("✅ Today's update is on the site since **8:02 AM CDT** — goal 5:30 AM.", summary)
        self.assertIn("| How | Found the La Viña quote out, then started the morning refresh. |", summary)
        self.assertIn("::warning title=After the goal::Today's update went live at 8:02 AM CDT", log)
        # the same, only looking: it says what it would do (one question)
        w = World(at, live_today(lv=YESTERDAY), published=pub)
        _rc, _log, summary = w.check("--check-only")
        self.assertEqual((len(w.fetches), w.posts), (1, []))
        self.assertIn("| Would | start the morning refresh: today's La Viña quote is out |", summary)
        w = World(at, live_today(lv=YESTERDAY), published={"gv": pub["gv"], "lv": None})
        _rc, _log, summary = w.check("--check-only")
        self.assertIn("| Would | a yellow note: the La Viña quote is not out yet (after 7:00 AM CDT each check asks once; "
                      "the next update brings it) |", summary)

    def test_never_asked_again_right_after_a_refresh(self):
        # 4:30 AM, yesterday's build, La Viña publishes at 4:55: the new-day refresh reads both pages itself
        # (4:30–4:33), so the first question comes POLL_EVERY after it — never at once
        w = World(live=OLD, published={"gv": T0 - timedelta(hours=5), "lv": T0 + timedelta(minutes=25)})
        rc, log, summary = w.check()
        self.assertEqual(rc, 0, log)
        refresh_end = w.runs[0]["end"]
        self.assertGreaterEqual(w.fetches[0][0] - refresh_end, MC.POLL_EVERY)
        self.assertTrue(all(b - a >= MC.POLL_EVERY for (a, _u), (b, _v) in zip(w.fetches, w.fetches[1:])))
        self.assertTrue(all("aalavina.org" in u for _t, u in w.fetches), "only the late magazine")
        self.assertEqual([b["inputs"] for _u, _h, b in w.posts], [{"morning": "true"}, {"morning": "true"}])
        self.assertIn("| How | Waited for the La Viña quote, then started the morning refresh. |", summary)

    def test_the_worst_case_fits_in_the_job(self):
        # A check that begins at 4:00 AM (a late schedule) asks until 6:50 (GUARD_MAX); the quote is out at
        # 6:49; the refresh takes 44 minutes and does not bring it: the check ends right after it, with the
        # note — inside GUARD_MAX + FOLLOW_MAX + LIVE_MAX, never a sleep after it
        start = datetime(2026, 9, 29, 9, 0, tzinfo=timezone.utc)                    # 4:00 AM CDT
        w = World(start, live_today(lv=YESTERDAY),
                  published={"gv": start - timedelta(hours=5), "lv": start + timedelta(minutes=169)})
        w.misses = {"lv"}
        w.plans = [{"start": 5, "end": 44 * 60}] * 3
        rc, log, _summary = w.check(env={"GITHUB_EVENT_NAME": "schedule"})
        self.assertEqual(rc, 0, log)
        self.assertEqual(len(w.posts), 1)
        self.assertEqual(w.fetches[-1][0], start + MC.GUARD_MAX)                    # 6:50: its last question
        self.assertIn("::warning title=A daily quote could not be read::", log)
        self.assertLessEqual(w.clock.now() - start, MC.GUARD_MAX + MC.FOLLOW_MAX + MC.LIVE_MAX)

    def test_never_more_than_three_refreshes(self):
        w = World(live=live_today(lv=YESTERDAY))
        w.misses = {"lv"}                                       # the page shows it; the update never gets it
        rc, log, _summary = w.check()
        self.assertEqual(rc, 0)
        self.assertEqual(len(w.posts), MC.MAX_RUNS)
        self.assertIn("::warning title=A daily quote could not be read::", log)
        times = [r["created"] for r in w.runs]
        self.assertTrue(all(b - a >= MC.POLL_EVERY for a, b in zip(times, times[1:])), "never one right after another")


class GuardAtMidnight(unittest.TestCase):
    """A check still running at midnight Central (a late evening firing of the hourly schedule, a run that
    waited in the queue) works for the NEW day from then on: the new day's build is today's build, and the
    new day's asking window applies. Before, its day check kept the start's day: every look started another
    refresh until GUARD_MAX (54 and 45 of them in the two cases below) and it ended with a false red ✗.
    And no branch starts more than MAX_RUNS morning refreshes."""
    EVENING = datetime(2026, 9, 30, 4, 58, 30, tzinfo=timezone.utc)      # 11:58:30 PM CDT, Tuesday September 29
    NEW_DAY = "2026-09-30"

    def test_an_old_build_just_before_midnight(self):
        # the refresh ends at 12:01 AM: the new day's build is today's — one refresh, green
        w = World(self.EVENING, OLD, published={"gv": self.EVENING - timedelta(hours=20), "lv": self.EVENING - timedelta(hours=20)})
        rc, log, summary = w.check()
        self.assertEqual((rc, len(w.posts)), (0, 1), log)
        self.assertNotIn("::error", log)
        self.assertIn("## Morning check — Wednesday, September 30 (Central time)", summary)
        self.assertIn("✅ Today's update is on the site since **12:01 AM CDT** — goal 5:30 AM.", summary)
        self.assertIn("| Began | Tuesday, September 29, 11:58 PM CDT — the day turned at midnight while it ran |", summary)
        self.assertNotIn("After the goal", log)
        self.assertLess(w.clock.now() - self.EVENING, timedelta(minutes=10))

    def test_the_new_days_quote_is_not_out_after_midnight(self):
        # La Viña has not published the new day's quote: the new day's build goes up, and the magazine is left
        # for the morning's checks (asked from 2:00 AM) — no second refresh, no question at 12:01 AM
        w = World(self.EVENING, OLD, published={"gv": self.EVENING - timedelta(hours=20), "lv": None})
        rc, log, summary = w.check()
        self.assertEqual((rc, len(w.posts), w.fetches), (0, 1, []), log)
        self.assertIn("⏳ Today's build is on the site; the La Viña quote is not out yet. The magazines are asked from "
                      "2:00 AM CDT — a later check looks again.", summary)
        self.assertIn(f"| New day | ✅ built 12:01 AM CDT ({self.NEW_DAY}) |", summary)
        self.assertEqual(w.outputs, {"idle": "false"}, "it started a refresh: kept")

    def test_a_waiting_run_that_ends_after_midnight(self):
        # 11:40 PM: today's build, La Viña's quote never came; a push run waits in the queue and ends at
        # 12:10 AM with the new day's build — followed, then too early to ask: no dispatch at all
        at = datetime(2026, 9, 30, 4, 40, tzinfo=timezone.utc)
        w = World(at, live_today(built="2026-09-29T22:00:00Z", lv=YESTERDAY), published={"gv": at - timedelta(hours=18), "lv": None})
        w.add_run(at - timedelta(minutes=5), start=15 * 60, end=35 * 60, event="push")
        rc, log, summary = w.check()
        self.assertEqual((rc, w.posts, w.fetches), (0, [], []), log)
        self.assertIn("## Morning check — Wednesday, September 30 (Central time)", summary)
        self.assertIn("⏳ Today's build is on the site; the La Viña quote is not out yet.", summary)
        self.assertIn("| Website update | [run 5001](https://github.com/o/r/actions/runs/5001) |", summary)
        self.assertIn("| Began | Tuesday, September 29, 11:40 PM CDT — the day turned at midnight while it ran |", summary)

    def test_a_quote_refresh_that_ends_after_midnight(self):
        # 11:58 PM: La Viña's quote came out at 11:57 PM; the one question after the window finds it, and the
        # refresh ends after midnight with the new day's build — green, never "the update did not get it"
        at = datetime(2026, 9, 30, 4, 58, tzinfo=timezone.utc)
        w = World(at, live_today(built="2026-09-29T22:00:00Z", lv=YESTERDAY),
                  published={"gv": at - timedelta(hours=18), "lv": at - timedelta(minutes=1)})
        rc, log, summary = w.check()
        self.assertEqual((rc, len(w.posts), len(w.fetches)), (0, 1, 1), log)
        self.assertNotIn("could not be read", log)
        self.assertIn("✅ Today's update is on the site since **12:00 AM CDT** — goal 5:30 AM.", summary)
        self.assertIn("| How | Found the La Viña quote out, then started the morning refresh. |", summary)

    def test_a_refresh_that_ends_just_before_midnight(self):
        # the refresh's build is from 11:59 PM, read at 12:00 AM: the new day needs its own build — one more
        # refresh, POLL_EVERY after the first one read the magazines' pages
        at = datetime(2026, 9, 30, 4, 57, tzinfo=timezone.utc)                  # 11:57 PM CDT
        w = World(at, OLD, published={"gv": at - timedelta(hours=20), "lv": at - timedelta(hours=20)})
        rc, log, summary = w.check()
        self.assertEqual((rc, len(w.posts)), (0, 2), log)
        self.assertEqual(w.runs[0]["end"].astimezone(CHICAGO).date().isoformat(), TODAY)
        self.assertGreaterEqual(w.runs[1]["created"] - w.runs[0]["end"], MC.POLL_EVERY)
        self.assertIn("✅ Today's update is on the site since **12:12 AM CDT** — goal 5:30 AM.", summary)

    def test_every_refresh_counts(self):
        # a site whose build.json keeps another day (a time-zone slip in the build): every refresh ends well
        # and names its run, but the day is never today's — MAX_RUNS refreshes, POLL_EVERY apart, then a red ✗
        class StuckDay(World):
            def build(self):
                b = super().build()
                return {**b, "day": YESTERDAY} if isinstance(b, dict) else b

        w = StuckDay(live=OLD)
        rc, log, summary = w.check()
        self.assertEqual((rc, len(w.posts)), (1, MC.MAX_RUNS), log)
        times = [r["created"] for r in w.runs]
        self.assertTrue(all(b - a >= MC.POLL_EVERY for a, b in zip(times, times[1:])), times)
        self.assertIn(f"::error title=Morning update failed::today's build was still not on the site after {MC.MAX_RUNS} "
                      "morning refreshes", log)
        self.assertIn("❌ Today's update did not reach the site.", summary)
        self.assertLess(w.clock.now() - T0, MC.GUARD_MAX)


class GuardBehindARunningUpdate(unittest.TestCase):
    """A Website update run is already RUNNING when the check would start a morning refresh — the full daily
    update (on the 1st the check starts it at the end of the asking window), a long search of the magazines,
    a push's: update.yml's concurrency group runs one at a time, so the refresh would only wait in the queue
    behind it, longer than FOLLOW_MAX — and the check ended with a false red ✗ while today's update was on its
    way (the World here keeps that queue). The check follows the running one instead, then decides again."""
    FIRST = datetime(2026, 10, 1, 12, 40, tzinfo=timezone.utc)          # 7:40 AM CDT, Thursday October 1

    def first_of_the_month(self, reads_min: float) -> tuple[World, dict]:
        # The 7:00 check ended with the note (La Viña late) and started the full update ("the 1st of the month");
        # it runs 2 hours and reads the magazines' pages `reads_min` minutes in. La Viña publishes at 7:30; at
        # 7:40 the chair presses Morning check (new day by 5:30 AM) → Run workflow.
        live = {"v": 1, "built": "2026-10-01T09:35:00Z", "day": "2026-10-01", "tz": "America/Chicago",
                "quotes": {"gv": "2026-10-01", "lv": "2026-09-30"}, "run": "4999", "full": "2026-09-30T19:00:00Z"}
        w = World(self.FIRST, live, published={"gv": self.FIRST - timedelta(hours=4), "lv": self.FIRST - timedelta(minutes=10)})
        w.queue, w.today, w.yesterday = True, "2026-10-01", "2026-09-30"
        full = w.add_run(self.FIRST - timedelta(minutes=40), start=5, end=120 * 60, event="workflow_dispatch", full=True,
                         reads=reads_min * 60)
        return w, full

    def test_the_first_of_the_month_after_the_note(self):
        # the full update read the pages before La Viña published: the refresh starts once it has ended — green
        w, full = self.first_of_the_month(5)
        rc, log, summary = w.check()
        self.assertEqual(rc, 0, log)
        self.assertNotIn("::error", log)
        self.assertEqual([b["inputs"] for _u, _h, b in w.posts], [{"morning": "true"}], "one refresh, and no full update")
        self.assertGreaterEqual(w.runs[-1]["created"], full["end"], "never dispatched behind the running update")
        self.assertEqual(len(w.fetches), 1, "one question: the page showed it")
        self.assertIn("✅ Today's update is on the site since **9:03 AM CDT** — goal 5:30 AM.", summary)
        self.assertIn("| How | Found the La Viña quote out, waited for the Website update run that was running, then "
                      "started the morning refresh. |", summary)

    def test_the_running_update_brings_it(self):
        # the full update reads the pages after La Viña published: nothing to start
        w, _full = self.first_of_the_month(45)
        rc, log, summary = w.check()
        self.assertEqual((rc, w.posts), (0, []), log)
        self.assertIn("✅ Today's update is on the site since **9:00 AM CDT** — goal 5:30 AM.", summary)
        self.assertIn("| Website update | [run 5001](https://github.com/o/r/actions/runs/5001) — 119 min 55 s |", summary)
        self.assertIn("| How | Followed the Website update run that was already running. |", summary)

    def test_the_new_day_comes_with_the_running_update(self):
        # 4:30 AM, yesterday's build, a full update running since 4:00 that ends at 4:50: no refresh behind it
        w = World(live=OLD)
        w.queue = True
        w.add_run(T0 - timedelta(minutes=30), start=5, end=50 * 60, event="workflow_dispatch", full=True)
        rc, log, summary = w.check()
        self.assertEqual((rc, w.posts), (0, []), log)
        self.assertIn("✅ Today's update is on the site since **4:50 AM CDT** — goal 5:30 AM.", summary)
        self.assertIn("| How | Followed the Website update run that was already running. |", summary)

    def test_a_waiting_run_behind_a_running_one(self):
        # a push waits behind a full update that runs until 5:30: following the push alone ended red after 45
        # minutes; the running one is followed first, and it brings the new day
        w = World(live=OLD)
        w.queue = True
        w.add_run(T0 - timedelta(minutes=30), start=5, end=60 * 60, event="workflow_dispatch", full=True)
        w.add_run(T0 - timedelta(minutes=10), start=40 * 60 + 5, end=42 * 60, event="push")
        rc, log, summary = w.check()
        self.assertEqual((rc, w.posts), (0, []), log)
        self.assertNotIn("::error", log)
        self.assertIn("| How | Followed the Website update run that was already running. |", summary)

    def test_a_running_update_that_fails(self):
        # someone else's run that fails is no reason for a red ✗: the check starts its own refresh after it
        w = World(live=OLD)
        w.queue = True
        w.add_run(T0 - timedelta(minutes=5), start=5, end=10 * 60, conclusion="failure", event="push")
        rc, log, summary = w.check()
        self.assertEqual(rc, 0, log)
        self.assertEqual([b["inputs"] for _u, _h, b in w.posts], [{"morning": "true"}])
        self.assertIn('| Waited for | [run 5001](https://github.com/o/r/actions/runs/5001) — it ended "failure" |', summary)
        self.assertIn("| How | Started the morning refresh. |", summary)
        # its look at the magazines' pages counts from when it started: the refresh POLL_EVERY after that
        self.assertGreaterEqual(w.runs[-1]["created"], w.runs[0]["start"] + MC.POLL_EVERY)

    def test_still_running_when_the_time_is_up(self):
        # a 300-minute search started at 2 AM runs until 8 AM. Today's build not there: a red ✗ that says why —
        # and no refresh queued behind it
        w = World(live=OLD)
        w.queue = True
        w.add_run(T0 - timedelta(minutes=150), start=5, end=360 * 60, event="workflow_dispatch", full=True)
        rc, log, summary = w.check()
        self.assertEqual((rc, w.posts), (1, []), log)
        self.assertIn("::error title=Morning update failed::a Website update run this check did not start (running since "
                      "2:00 AM CDT) was still running when this check's 170 minutes were over — a morning refresh cannot "
                      "start before it ends — [run 5001](https://github.com/o/r/actions/runs/5001).", log)
        self.assertLessEqual(w.clock.now() - T0, MC.GUARD_MAX + MC.FOLLOW_EVERY)
        # today's build there, La Viña's quote out at 4:40 but the search read the pages at 2 AM: a yellow note
        w = World(live=live_today(built="2026-09-29T09:05:00Z", lv=YESTERDAY),
                  published={"gv": T0 - timedelta(hours=5), "lv": T0 + timedelta(minutes=10)})
        w.queue = True
        w.add_run(T0 - timedelta(minutes=150), start=5, end=360 * 60, event="workflow_dispatch", full=True, reads=5 * 60)
        rc, log, summary = w.check()
        self.assertEqual((rc, w.posts), (0, []), log)
        self.assertEqual(len(w.fetches), 2, "asked at 4:30 (not yet) and 4:40 (out)")
        self.assertIn("⚠️ Today's build is on the site; the La Viña quote is not on it yet — an update is still running.", summary)
        self.assertIn("::warning title=An update is still running::The La Viña page shows today's quote, but a Website "
                      "update run this check did not start (running since 2:00 AM CDT) was still running when this check's "
                      "170 minutes were over, and a morning refresh would only wait behind it.", log)
        # a push waits behind the same search (it was a red ✗ after 45 minutes): no question asked, so the note
        # never says the page shows the quote
        w = World(live=live_today(built="2026-09-29T09:05:00Z", lv=YESTERDAY),
                  published={"gv": T0 - timedelta(hours=5), "lv": None})
        w.queue = True
        w.add_run(T0 - timedelta(minutes=150), start=5, end=360 * 60, event="workflow_dispatch", full=True)
        w.add_run(T0 - timedelta(minutes=20), start=210 * 60 + 5, end=212 * 60, event="push")
        rc, log, _summary = w.check()
        self.assertEqual((rc, w.posts, w.fetches), (0, [], []), log)
        self.assertIn("::warning title=An update is still running::The La Viña quote is not on the site yet, and a "
                      "Website update run this check did not start (running since 2:00 AM CDT) was still running", log)

    def test_look_only_says_so(self):
        w = World(live=OLD)
        w.add_run(T0 - timedelta(minutes=10), start=5, end=60 * 60, event="workflow_dispatch", full=True)
        _rc, _log, summary = w.check("--check-only")
        self.assertEqual(w.posts, [])
        self.assertIn("| Would | follow the running Website update run 5001 (a morning refresh would wait behind it), then "
                      "start the morning refresh if the site is still not today's build |", summary)


class FullRun(unittest.TestCase):
    """The full daily update on the 1st, and after a skipped day — also when today's update was already
    there (morning.yml's first job then runs the check for it: FastPathParity has the same rule in bash).
    "The last full update" is the live build.json `full` (status.json full_update)."""
    FIRST = datetime(2026, 10, 1, 9, 30, tzinfo=timezone.utc)          # 4:30 AM CDT, October 1

    def done_on(self, now: datetime, full: str | None) -> dict:
        d = now.astimezone(CHICAGO).date().isoformat()
        return {"v": 1, "built": iso(now - timedelta(minutes=20)), "day": d, "quotes": {"gv": d, "lv": d}, "run": "4999",
                "full": full}

    def test_the_first_of_the_month(self):
        w = World(self.FIRST, self.done_on(self.FIRST, "2026-09-30T19:00:00Z"))
        rc, _log, summary = w.check()
        self.assertEqual(rc, 0)
        self.assertEqual([b for _u, _h, b in w.posts], [{"ref": "main", "inputs": {}, "return_run_details": True}])
        self.assertIn("| Full daily update | started (the 1st of the month) — [run 5001]", summary)
        self.assertEqual(w.outputs, {"idle": "false"}, "it started the full update: kept")
        # already after midnight: nothing more
        w = World(self.FIRST, self.done_on(self.FIRST, "2026-10-01T06:00:00Z"))
        w.check()
        self.assertEqual(w.posts, [])
        self.assertEqual(w.outputs, {"idle": "true"})

    def test_after_a_skipped_day(self):
        now = datetime(2026, 10, 3, 9, 30, tzinfo=timezone.utc)
        w = World(now, self.done_on(now, "2026-10-01T17:30:00Z"))
        _rc, _log, summary = w.check()
        self.assertEqual([b["inputs"] for _u, _h, b in w.posts], [{}])
        self.assertIn("started (no full update for 40 hours)", summary)
        w = World(now, self.done_on(now, "2026-10-02T23:30:00Z"))           # 10 hours: fine
        w.check()
        self.assertEqual(w.posts, [])
        w = World(now, self.done_on(now, None))                             # nothing known: nothing started
        w.check(status={"sources": []})
        self.assertEqual(w.posts, [])

    def test_the_checkouts_status_json_only_when_the_site_cannot_say(self):
        # a live build.json without `full` (built before it existed): data/site/status.json full_update
        now = datetime(2026, 10, 3, 9, 30, tzinfo=timezone.utc)
        w = World(now, self.done_on(now, None))
        w.check(status={"full_update": "2026-10-01T17:30:00Z"})
        self.assertEqual([b["inputs"] for _u, _h, b in w.posts], [{}])
        # the live value wins over the checkout's
        w = World(now, self.done_on(now, "2026-10-02T23:30:00Z"))
        w.check(status={"full_update": "2026-10-01T17:30:00Z"})
        self.assertEqual(w.posts, [])

    def test_never_while_another_run_waits_or_a_full_one_runs(self):
        w = World(self.FIRST, self.done_on(self.FIRST, "2026-09-30T19:00:00Z"))
        w.add_run(self.FIRST - timedelta(minutes=1), start=600, end=900, event="push")       # waiting
        _rc, _log, summary = w.check()
        self.assertEqual(w.posts, [])
        self.assertIn("not started (the 1st of the month): another Website update run is waiting or running", summary)
        w = World(self.FIRST, self.done_on(self.FIRST, "2026-09-30T19:00:00Z"))
        w.add_run(self.FIRST - timedelta(minutes=5), start=0, end=3600)                          # a full run going on
        w.check()
        self.assertEqual(w.posts, [])
        self.assertEqual(w.outputs, {"idle": "true"}, "another run has it: nothing done here")
        # whatever runs — a quick refresh too: while a run goes on, its title is not trusted (it waits its turn)
        w = World(self.FIRST, self.done_on(self.FIRST, "2026-09-30T19:00:00Z"))
        w.add_run(self.FIRST - timedelta(minutes=5), start=0, end=3600, event="workflow_dispatch",
                  title="Quick refresh (started by hand)")
        _rc, _log, summary = w.check()
        self.assertEqual(w.posts, [])
        self.assertIn("another Website update run is waiting or running", summary)

    def test_one_that_was_started_is_not_started_again_for_twelve_hours(self):
        # an hourly check after the one that started it (it failed, or its build is not live yet): not again —
        # the next morning, if it is still due
        w = World(self.FIRST, self.done_on(self.FIRST, "2026-09-30T19:00:00Z"))
        w.add_run(self.FIRST - timedelta(hours=2), start=5, end=1800, conclusion="failure", event="workflow_dispatch")
        _rc, _log, summary = w.check()
        self.assertEqual(w.posts, [])
        self.assertIn("| Full daily update | not started (the 1st of the month): one was started at 2:30 AM CDT — "
                      "[run 5001](https://github.com/o/r/actions/runs/5001); the next try is 12 hours after it |", summary)
        w = World(self.FIRST, self.done_on(self.FIRST, "2026-09-30T19:00:00Z"))
        w.add_run(self.FIRST - timedelta(hours=13), start=5, end=1800, conclusion="failure", event="workflow_dispatch")
        w.check()
        self.assertEqual([b["inputs"] for _u, _h, b in w.posts], [{}], "13 hours ago: tried again")

    def test_only_a_full_update_counts_as_one_started(self):
        # update.yml's run-name says what a run was: a quick refresh or a morning refresh started two hours ago is
        # no full update — one is started now; a full update (by hand, by an earlier check, without the search) is:
        # not again for twelve hours
        for t, started in (("Quick refresh (started by hand)", True), (MC.MORNING_TITLE, True),
                           ("Full update (started by hand)", False), ("Full update (started by the Morning check)", False),
                           ("Full update without the document search (started by hand)", False)):
            with self.subTest(title=t):
                w = World(self.FIRST, self.done_on(self.FIRST, "2026-09-30T19:00:00Z"))
                w.add_run(self.FIRST - timedelta(hours=2), start=5, end=1800, conclusion="failure",
                          event="workflow_dispatch", title=t)
                _rc, _log, summary = w.check()
                self.assertEqual([b["inputs"] for _u, _h, b in w.posts], [{}] if started else [])
                if not started:
                    self.assertIn("| Full daily update | not started (the 1st of the month): one was started at 2:30 AM CDT",
                                  summary)

    def test_after_its_own_morning_refresh(self):
        old = {**OLD, "day": "2026-09-30", "quotes": {"gv": "2026-09-30", "lv": "2026-09-30"}, "full": "2026-09-30T19:00:00Z"}
        w = World(self.FIRST, old)
        rc, log, _summary = w.check()
        self.assertEqual(rc, 0, log)
        self.assertEqual([b["inputs"] for _u, _h, b in w.posts], [{"morning": "true"}, {}])

    def test_look_only_says_so(self):
        w = World(self.FIRST, self.done_on(self.FIRST, "2026-09-30T19:00:00Z"))
        _rc, _log, summary = w.check("--check-only")
        self.assertEqual(w.posts, [])
        self.assertIn("| Full daily update | would be started (the 1st of the month) |", summary)


# --------------------------------------------------------------------------- /build.json
class BuildInfo(unittest.TestCase):
    def test_the_note_about_this_build(self):
        r = run_js(self, """
          const m = await imp("src/pages/build-info.11ty.js");
          const at = (built) => JSON.parse(m.render({
            site: { built, timezone: "America/Chicago" },
            db: { quote: { items: [{ pub: "gv", date: "2026-10-31" }, { pub: "lv", date: "2026-10-30T12:00:00Z" }, { pub: "", date: "x" }, null] },
                  status: { generated: "2026-10-31T09:00:00Z", full_update: "2026-10-30T17:05:00Z" } },
            build: { version: "c3f09a1b2d", commit: "9b44e62" },
          }));
          out({ data: m.data, a: at("2026-11-01T04:59:00Z"), b: at("2026-11-01T05:30:00Z"), c: at("2026-12-15T05:59:00Z"),
                empty: JSON.parse(m.render({})), raw: m.render({ site: { built: "2026-09-29T09:33:41.780Z" } }) });
        """, needs_modules=False, env={"GITHUB_RUN_ID": "98765"})
        self.assertEqual(r["data"], {"permalink": "/build.json", "eleventyExcludeFromCollections": True, "layout": False})
        a = r["a"]
        self.assertEqual(set(a), {"v", "built", "day", "tz", "quotes", "data", "full", "run", "version", "commit"})
        self.assertEqual((a["v"], a["tz"], a["run"], a["version"], a["commit"], a["data"], a["full"]),
                         (1, "America/Chicago", "98765", "c3f09a1b2d", "9b44e62", "2026-10-31T09:00:00Z", "2026-10-30T17:05:00Z"))
        self.assertEqual(a["quotes"], {"gv": "2026-10-31", "lv": "2026-10-30"})
        # the build's day in Central time, across the end of daylight saving
        self.assertEqual((a["day"], r["b"]["day"], r["c"]["day"]), ("2026-10-31", "2026-11-01", "2026-12-14"))
        self.assertEqual((r["empty"]["quotes"], r["empty"]["data"], r["empty"]["full"], r["empty"]["tz"]),
                         ({}, None, None, "America/Chicago"))
        self.assertTrue(r["raw"].endswith("}\n"))
        self.assertTrue(MC.is_done(r["b"] | {"quotes": {"gv": "2026-11-01", "lv": "2026-11-01"}}, "2026-11-01"))


# --------------------------------------------------------------------------- status.json quote_days + /status/
class QuoteDays(unittest.TestCase):
    def ctx(self, now: datetime, goal=..., hist: dict | None = None) -> B.Ctx:
        c = B.Ctx(offline=True)
        c.cfg = copy.deepcopy(c.cfg)                     # (the loaded config is shared: never change it in place)
        site = c.cfg.setdefault("site", {})
        site.pop("morning_goal", None)
        if goal is not ...:
            site["morning_goal"] = goal
        c.now, c.now_ts = now, now.timestamp()
        c.today_local = now.astimezone(c.tz).date()
        c.raw = {"quote": {"history": hist or {}}}
        return c

    def hist(self, days: list[str], at: str = "10:05") -> dict:
        return {p: [{"date": d, "text": "x", "seen": f"{d}T{at}:00Z"} for d in reversed(sorted(days))] for p in ("gv", "lv")}

    def test_seven_mornings_newest_first_against_the_goal(self):
        now = datetime(2026, 11, 3, 15, 0, tzinfo=timezone.utc)
        days = [(date(2026, 10, 25) + timedelta(days=n)).isoformat() for n in range(10)]
        qd = B.quote_days(self.ctx(now, hist=self.hist(days)))
        self.assertEqual(qd["goal"], "05:30")
        self.assertEqual([r["day"] for r in qd["days"]], ["2026-11-03", "2026-11-02", "2026-11-01", "2026-10-31", "2026-10-30",
                                                          "2026-10-29", "2026-10-28"])
        by = {r["day"]: r for r in qd["days"]}
        self.assertEqual(by["2026-11-03"]["goal_at"], "2026-11-03T11:30:00Z")        # CST
        self.assertEqual(by["2026-11-01"]["goal_at"], "2026-11-01T11:30:00Z")        # the day daylight saving ends
        self.assertEqual(by["2026-10-31"]["goal_at"], "2026-10-31T10:30:00Z")        # CDT
        self.assertEqual((by["2026-10-31"]["gv"], by["2026-10-31"]["lv"]), ("2026-10-31T10:05:00Z", "2026-10-31T10:05:00Z"))
        self.assertEqual(set(by["2026-10-31"]), {"day", "goal_at", "gv", "lv"})

    def test_the_goal_setting(self):
        now = datetime(2026, 9, 29, 15, 0, tzinfo=timezone.utc)
        qd = B.quote_days(self.ctx(now, "6:00", self.hist(["2026-09-29"])))
        self.assertEqual((qd["goal"], qd["days"][0]["goal_at"]), ("06:00", "2026-09-29T11:00:00Z"))
        for bad in ("soon", "", None, "25:99", True):
            with self.subTest(goal=bad):
                qd = B.quote_days(self.ctx(now, bad, self.hist(["2026-09-29"])))
                self.assertEqual((qd["goal"], qd["days"][0]["goal_at"]), ("05:30", "2026-09-29T10:30:00Z"))

    def test_a_missing_quote_and_the_first_week(self):
        now = datetime(2026, 9, 29, 15, 0, tzinfo=timezone.utc)
        hist = self.hist(["2026-09-27", "2026-09-29"])
        hist["lv"] = [h for h in hist["lv"] if h["date"] != "2026-09-29"]       # La Viña: not in yet today
        hist["gv"].append({"date": "2026-09-20", "text": "x"})                # older than the times: no `seen`
        qd = B.quote_days(self.ctx(now, hist=hist))
        self.assertEqual([(r["day"], bool(r["gv"]), bool(r["lv"])) for r in qd["days"]],
                         [("2026-09-29", True, False), ("2026-09-28", False, False), ("2026-09-27", True, True)])
        # nothing recorded yet: today only (never "did not come in" for days nobody watched)
        qd = B.quote_days(self.ctx(now, hist={"gv": [{"date": "2026-09-28", "text": "x"}]}))
        self.assertEqual([(r["day"], r["gv"], r["lv"]) for r in qd["days"]], [("2026-09-29", None, None)])

    def test_a_day_whose_quote_came_in_at_an_unknown_time_is_left_out(self):
        # The day this comes in: today's quotes are already in the history, written before the times were
        # kept (quote.py never stamps them later). Their time is not known: no row — /status/ shows no
        # line rather than an invented time, or "not come in yet" for quotes that are on the site.
        now = datetime(2026, 9, 29, 20, 0, tzinfo=timezone.utc)
        legacy = {p: [{"date": "2026-09-29", "text": "x"}, {"date": "2026-09-28", "text": "x"}] for p in ("gv", "lv")}
        self.assertEqual(B.quote_days(self.ctx(now, hist=legacy))["days"], [])
        # one magazine's quote of that day known, the other's not: still left out
        mixed = copy.deepcopy(legacy)
        mixed["lv"][0]["seen"] = "2026-09-29T19:05:00Z"
        self.assertEqual(B.quote_days(self.ctx(now, hist=mixed))["days"], [])
        # the next day: that day's quotes are timed, the day before stays out
        nxt = datetime(2026, 9, 30, 15, 0, tzinfo=timezone.utc)
        for p in ("gv", "lv"):
            legacy[p].insert(0, {"date": "2026-09-30", "text": "x", "seen": "2026-09-30T09:31:00Z"})
        qd = B.quote_days(self.ctx(nxt, hist=legacy))
        self.assertEqual([(r["day"], r["gv"], r["lv"]) for r in qd["days"]],
                         [("2026-09-30", "2026-09-30T09:31:00Z", "2026-09-30T09:31:00Z")])
        # no rows: /status/ shows neither the line nor the table (freshness.js)
        self.assertIsNone(run_js(self, """out(filters.fsQuoteMornings({ quote_days: { goal: "05:30", days: [] } }, Date.now()));"""))

    def test_in_status_json(self):
        now = datetime(2026, 9, 29, 15, 0, tzinfo=timezone.utc)
        st = B.build_status(self.ctx(now, hist=self.hist(["2026-09-29"])), None, B.I18n(None), {}, False, 0.0)
        self.assertEqual(st["quote_days"]["days"][0]["day"], "2026-09-29")
        self.assertEqual(st["scheduled"], [])
        self.assertIn("full_update", st)

    def test_when_the_morning_alarm_was_switched_on(self):
        # status.json morning_alarm_since: the first build that sees site.morning_alarm on stamps its time; later builds
        # keep it while it stays on; off → None (switched on again later: a new time). The missed-mornings issue counts
        # only the mornings after it (tests/test_report_issues.py).
        now = datetime(2026, 11, 26, 21, 0, tzinfo=timezone.utc)
        c = self.ctx(now)
        c.cfg["site"]["morning_alarm"] = False          # (never the committee's own setting: config/site.yml)
        self.assertIsNone(B.build_status(c, None, B.I18n(None), {}, False, 0.0)["morning_alarm_since"], "off")
        for on in (True, "true", "yes", "on"):
            with self.subTest(on=on):
                c.cfg["site"]["morning_alarm"] = on
                self.assertEqual(B.morning_alarm_since(c, None), "2026-11-26T21:00:00Z")
        later = self.ctx(now + timedelta(days=3))
        later.cfg["site"]["morning_alarm"] = True
        st = B.build_status(later, None, B.I18n(None), {}, False, 0.0, previous={"morning_alarm_since": "2026-11-26T21:00:00Z"})
        self.assertEqual(st["morning_alarm_since"], "2026-11-26T21:00:00Z", "kept while it stays on")
        for prev in (None, {}, {"morning_alarm_since": None}, {"morning_alarm_since": "soon"}):
            with self.subTest(previous=prev):
                self.assertEqual(B.morning_alarm_since(later, prev), "2026-11-29T21:00:00Z", "not known before: now")
        for off in (False, "false", "no", None, ""):
            with self.subTest(off=off):
                later.cfg["site"]["morning_alarm"] = off
                self.assertIsNone(B.morning_alarm_since(later, {"morning_alarm_since": "2026-11-26T21:00:00Z"}))

    def test_when_the_last_full_update_ran(self):
        # status.json full_update: the newest `attempted` of the sources only the full update reads
        # (run_all.FULL_ONLY) — the quick ones, read by every refresh, never count; a source that is off or
        # never ran does not hold it back
        rows = [{"source": "youtube", "attempted": "2026-09-28T16:02:11Z"},
                {"source": "meetings", "attempted": "2026-09-28T16:40:00Z"},
                {"source": "instagram", "attempted": None},
                {"source": "quote", "attempted": "2026-09-29T09:31:00Z"},
                {"source": "drive", "attempted": "2026-09-29T09:30:40Z"},
                {"source": "shop", "attempted": "2026-09-29T09:32:00Z"}]
        self.assertEqual(B.full_update(rows), "2026-09-28T16:40:00Z")
        self.assertIsNone(B.full_update([r for r in rows if r["source"] not in run_all.FULL_ONLY]))
        self.assertIsNone(B.full_update([]))

    def test_the_status_page_view(self):
        r = run_js(self, """
          const f = filters.fsQuoteMornings;
          const st = { quote_days: { goal: "05:30", days: [
            { day: "2026-09-29", goal_at: "2026-09-29T10:30:00Z", gv: "2026-09-29T10:30:00Z", lv: "2026-09-29T09:31:00Z" },
            { day: "2026-09-28", goal_at: "2026-09-28T10:30:00Z", gv: "2026-09-28T10:30:01Z", lv: "2026-09-28T09:00:00Z" },
            { day: "2026-09-27", goal_at: "2026-09-27T10:30:00Z", gv: null, lv: "2026-09-27T09:00:00Z" },
          ] } };
          const now = Date.parse("2026-09-29T15:00:00Z");
          const today = { quote_days: { goal: "05:30", days: [{ day: "2026-09-29", goal_at: "2026-09-29T10:30:00Z", gv: null, lv: null }] } };
          out({ a: f(st, now), none: f({}, now), nothing: f(null, now), empty: f({ quote_days: { days: [] } }, now), today: f(today, now) });
        """)
        a = r["a"]
        self.assertEqual(a["goal"], "05:30")
        d0, d1, d2 = a["days"]
        self.assertEqual(a["today"], d0)
        self.assertEqual((d0["both"], d0["onTime"], d0["gvState"], d0["lvState"]), ("2026-09-29T10:30:00Z", True, "on_time", "on_time"))
        self.assertEqual((d1["both"], d1["onTime"], d1["gvState"], d1["lvState"]), ("2026-09-28T10:30:01Z", False, "late", "on_time"))
        self.assertEqual((d2["both"], d2["onTime"], d2["gvState"], d2["lvState"], d2["gvOnTime"], d2["lvOnTime"]),
                         (None, False, "none", "on_time", False, True))
        self.assertEqual((r["none"], r["nothing"], r["empty"]), (None, None, None))
        t = r["today"]["today"]
        self.assertEqual((t["both"], t["one"], t["gvState"], t["lvState"]), (None, None, "waiting", "waiting"))
        # exactly one in: named, with its time (the line then says which one has not come in)
        self.assertEqual((d0["one"], d2["one"]), (None, {"pub": "lv", "at": "2026-09-27T09:00:00Z", "other": "gv"}))

    def test_the_short_labels_of_the_seven_mornings(self):
        r = run_js(self, """
          const day = filters.fsShortDay, clock = filters.fsClock;
          out({ days: ["2026-09-29", "2026-11-01", "2027-01-01"].map((d) => [day(d, "en"), day(d, "es")]),
                clocks: ["2026-09-29T10:52:00Z", "2026-12-01T19:05:00Z", "2026-11-01T06:30:00Z"].map((t) => [clock(t, "en"), clock(t, "es")]),
                junk: [day("2026-02-30", "en"), day("soon", "es"), day(null, "en"), clock("soon", "en"), clock(null, "es"), clock(5, "en")] });
        """)
        self.assertEqual(r["days"], [["Tue, Sep 29", "Mar, 29 de sept"], ["Sun, Nov 1", "Dom, 1 de nov"],
                                     ["Fri, Jan 1", "Vie, 1 de ene"]])
        # Central time, without the zone (the subtitle says it once); the site's Spanish "a. m." (no-break spaces)
        self.assertEqual(r["clocks"], [["5:52 AM", "5:52 a. m."], ["1:05 PM", "1:05 p. m."],
                                       ["1:30 AM", "1:30 a. m."]])
        self.assertEqual(r["junk"], [""] * 6)


class AlarmDocs(unittest.TestCase):
    """docs/OPERATIONS.md says how to set up the morning alarm later (it judges the documentation: listed in
    scripts/ops/gate_tests.py CONTENT_TESTS, so the publish gate does not run it)."""

    def test_the_docs_say_how_to_set_up_the_alarm(self):
        ops = (ROOT / "docs" / "OPERATIONS.md").read_text(encoding="utf-8")
        self.assertIn("### Set up the cron-job.org alarm later", ops)


class ScheduleDocs(unittest.TestCase):
    """The guides give every timed workflow (a `schedule:` in .github/workflows/) and its timetable as the workflow
    files have them: how-to/automation-and-troubleshooting.md §4.1 (the timetable, with the on-time hours in summer
    and in winter) and §13.1 (where each `cron:` line is), docs/OPERATIONS.md's architecture diagram (the Morning
    check's UTC hours), and every place that tells whoever should get the timed runs' failure e-mails to Disable,
    then Enable, each of them. It judges the documentation: listed in scripts/ops/gate_tests.py CONTENT_TESTS, so
    the publish gate does not run it."""

    # (file, the passage's first words, the words just after it — line breaks, the quote marks ">" and the bold or
    # italic stars do not count): each names every timed workflow
    STEPS = (
        ("README.md", "- **E-mail when a run fails:**", "- **An issue when a source stops updating:**"),
        ("README.md", "- [ ] **Failure e-mails:**", "- [ ] **The morning alarm**"),
        ("README.md", "- **The 60-day rule.**", "- **Dependabot pull requests.**"),
        ("README.md", "- **Who gets the failure e-mails.**", "- **Repository size**"),
        ("docs/SETUP-GITHUB.md", "3. **Make the daily run's e-mails come to you.**", "4. On the repository page"),
        ("docs/SETUP-GITHUB.md", "**New owner or new chair:**", "(Step 9)."),
        ("docs/OPERATIONS.md", "GitHub's failure e-mails for the *scheduled* runs", "The runs the morning alarm starts"),
        ("how-to/email-and-alerts.md", "5. **Make the failure e-mails come to NETA65.**", "6. **Done.**"),
        ("how-to/email-and-alerts.md", "**timed** workflows are", "**The owner step**"),
        ("how-to/email-and-alerts.md", "**The owner step**", "4. Repeat steps 2 and 3"),
        ("how-to/automation-and-troubleshooting.md", "**Owner step still open", "A green run with yellow"),
        ("how-to/automation-and-troubleshooting.md", "### 14.8 Nothing runs on schedule", "- GitHub skipped a firing"),
    )

    @classmethod
    def setUpClass(cls):
        cls.timed: dict[str, list[str]] = {}            # workflow name → its cron lines
        for f in sorted(WF.glob("*.yml")):
            wf, on = load_wf(f.name)
            if (on or {}).get("schedule"):
                cls.timed[wf["name"]] = [s["cron"] for s in on["schedule"]]
        cls.howto = (ROOT / "how-to" / "automation-and-troubleshooting.md").read_text(encoding="utf-8")

    def section(self, heading: str) -> str:
        at = self.howto.index(heading)
        end = self.howto.find("\n### ", at + len(heading))
        return self.howto[at:end if end > 0 else None]

    @staticmethod
    def on_time(cron: str, utc_offset: int) -> list[int]:
        """The minutes of the Central day a cron line fires at, on time (UTC + utc_offset hours), in order."""
        minute, hour = cron.split()[:2]
        return sorted({((h + utc_offset) * 60 + m) % 1440 for h in expand(hour, 0, 23) for m in expand(minute, 0, 59)})

    @staticmethod
    def clock(m: int) -> str:
        h = m // 60
        return f"{(h - 1) % 12 + 1}:{m % 60:02d} {'AM' if h < 12 else 'PM'}"

    @staticmethod
    def span_of(fires: list[int]) -> tuple[int, int]:
        """A span runs from the first firing after the longest pause to the last one before it."""
        gaps = [((fires[(i + 1) % len(fires)] - fires[i]) % 1440, i) for i in range(len(fires))]
        _gap, i = max(gaps)
        return fires[(i + 1) % len(fires)], fires[i]

    def test_the_timetable_has_every_schedule_at_its_hours(self):
        rows = [[c.strip() for c in line.strip().strip("|").split("|")]
                for line in self.section("### 4.1 ").splitlines() if line.startswith("| `")]
        crons = {c: name for name, cs in self.timed.items() for c in cs}
        self.assertEqual(sorted(r[0].strip("`") for r in rows), sorted(crons), "one row per cron line, no other")
        for cron, what, summer, winter, *_ in ((r[0].strip("`"), *r[1:]) for r in rows):
            with self.subTest(cron=cron):
                self.assertTrue(what.startswith(crons[cron]), f"the row of {cron} names {crons[cron]}")
                for cell, offset in ((summer, -5), (winter, -6)):
                    fires = self.on_time(cron, offset)
                    times = re.findall(r"\b\d{1,2}:\d{2} [AP]M\b", cell)
                    self.assertTrue(times, cell)
                    self.assertLessEqual(set(times), {self.clock(m) for m in fires}, (offset, cell))
                    span = re.search(r"(\d{1,2}:\d{2} [AP]M)–(\d{1,2}:\d{2} [AP]M)", cell)
                    if len(fires) > 1:
                        self.assertTrue(span, cell)
                        self.assertEqual(span.groups(), tuple(map(self.clock, self.span_of(fires))), (offset, cell))

    def test_the_operations_diagram_gives_the_morning_check_hours(self):
        # docs/OPERATIONS.md → Architecture: "morning.yml's own schedule (hourly, 19–11 UTC)"
        text = (ROOT / "docs" / "OPERATIONS.md").read_text(encoding="utf-8")
        said = re.findall(r"morning\.yml's own schedule \(hourly, (\d{1,2})–(\d{1,2}) UTC\)", text)
        (cron,) = [c for name, cs in self.timed.items() if name.startswith("Morning check") for c in cs]
        first, last = self.span_of(self.on_time(cron, 0))
        self.assertEqual(said, [(str(first // 60), str(last // 60))], cron)

    def test_where_each_timetable_is(self):
        table = self.section("### 13.1 ")
        found = re.findall(r'^\| ([^|]+?) \| [^|]*?`[^`|]*?- cron: "([^"]+)"', table, re.M)
        crons = {c: name for name, cs in self.timed.items() for c in cs}
        self.assertEqual(sorted(c for _w, c in found), sorted(crons), "one row per cron line, no other")
        for workflow, cron in found:
            self.assertTrue(workflow.startswith(crons[cron]), (workflow, cron))

    def test_the_disable_enable_steps_name_every_timed_workflow(self):
        # the guides say "five" (E-mail and alerts §3.16, OPERATIONS.md item 7): a new timed workflow changes them too
        self.assertEqual(len(self.timed), 5, sorted(self.timed))
        def plain(s: str) -> str:
            return re.sub(r"\s+", " ", re.sub(r"\n[ \t]*>", "\n", s)).replace("*", "")
        for name, start, end in self.STEPS:
            text, start, end = plain((ROOT / name).read_text(encoding="utf-8")), plain(start), plain(end)
            with self.subTest(file=name, passage=start):
                self.assertEqual(text.count(start), 1, "the passage's first words, once")
                at = text.index(start) + len(start)
                self.assertIn(end, text[at:], "the words just after the passage")
                passage = text[at - len(start):text.index(end, at)]
                missing = [w for w in self.timed if w not in passage]
                self.assertEqual(missing, [], passage[:300])
